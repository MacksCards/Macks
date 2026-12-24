"""Materialien, die man erkennt: Leinen, Wolle, Leder, Filz, Haut, Haar, Holz, Stahl, Messing, Vlies.

Alles gerechnet (keine Fotos). Die Muster liegen im Raum (Modell-Koordinaten), brauchen also keine Abwicklung.
Das Relief wird beim Backen in das Normalenbild übernommen. Gemeinsame Angaben:
  farbe     '#rrggbb' oder (r, g, b) linear        muster   Größe des Gewebes/der Narbung (1 = passend zu 1024er-Bildern)
  schmutz   0..1 Staub und Erde, unten mehr         relief   Stärke der feinen Unebenheit
Besondere Punktwerte am feinen Netz (szene.merkmal): 'tonung' (Farbe, wird malgenommen), 'fleck' (0..1 zusätzlicher
Schmutz), 'roete' (0..1, Haut), 'faser' (3 Werte: eigene Koordinaten für Haar/Holz/Leder; z = längs).
"""
import bpy

FARBEN = dict(leinen='#cdbf9f', wolle='#6a4a34', leder='#5b3820', filz='#3a2f27', haut='#bd8660', haar='#3d2817', holz='#8a6238', stahl='#9a9c9e', messing='#b08d50', vlies='#e2d8c0')


def linear(farbe):
    if isinstance(farbe, str):
        h = farbe.lstrip('#')
        v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)
    return tuple(farbe)[:3]


class _W:
    """Ein Wert im Materialnetz, mit dem man rechnen kann."""

    def __init__(self, b, s):
        self.b, self.s = b, s

    def _m(self, op, *o):
        return self.b.rechne(op, self, *o)

    def __add__(self, o): return self._m('ADD', o)
    __radd__ = __add__
    def __mul__(self, o): return self._m('MULTIPLY', o)
    __rmul__ = __mul__
    def __sub__(self, o): return self._m('SUBTRACT', o)
    def __rsub__(self, o): return self.b.rechne('SUBTRACT', o, self)
    def hoch(self, o): return self._m('POWER', o)
    def bereich(self, a, b): return self.b.rampe(self, a, b)


class _Bau:
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.p = next(n for n in self.nt.nodes if n.type == 'BSDF_PRINCIPLED')
        self.koord = _W(self, self.knoten('ShaderNodeTexCoord').outputs['Object'])

    def knoten(self, art, **w):
        n = self.nt.nodes.new(art)
        for k, v in w.items():
            setattr(n, k, v)
        return n

    def rein(self, sockel, w):
        if isinstance(w, _W):
            self.nt.links.new(w.s, sockel)
        else:
            sockel.default_value = (*w, 1) if isinstance(w, tuple) and len(w) == 3 and sockel.type == 'RGBA' else w

    def rechne(self, op, *a):
        n = self.knoten('ShaderNodeMath', operation=op)
        for i, x in enumerate(a):
            self.rein(n.inputs[i], x)
        return _W(self, n.outputs[0])

    def rampe(self, x, a, b):
        """0 unter a, 1 über b (auch umgekehrt), sanft."""
        n = self.knoten('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        self.rein(n.inputs[0], x)
        lo, hi, ab = (a, b, False) if a < b else (b, a, True)
        n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
        r = _W(self, n.outputs[0])
        return 1.0 - r if ab else r

    def dehne(self, v, s):
        n = self.knoten('ShaderNodeVectorMath', operation='MULTIPLY')
        self.rein(n.inputs[0], v)
        n.inputs[1].default_value = s if isinstance(s, tuple) else (s, s, s)
        return _W(self, n.outputs[0])

    def rausch(self, v, s, detail=2.0, rau=0.5, verzug=0.0):
        """Rauschen 0..1 (Mitte 0,5). s = Zahl oder (x, y, z)."""
        n = self.knoten('ShaderNodeTexNoise')
        self.rein(n.inputs['Vector'], self.dehne(v, s))
        n.inputs['Scale'].default_value = 1
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rau
        n.inputs['Distortion'].default_value = verzug
        return _W(self, n.outputs[0])

    def zellen(self, v, s, art='DISTANCE_TO_EDGE'):
        n = self.knoten('ShaderNodeTexVoronoi', feature=art)
        self.rein(n.inputs['Vector'], self.dehne(v, s))
        n.inputs['Scale'].default_value = 1
        return _W(self, n.outputs[0])

    def welle(self, x, periode):
        return self.rechne('SINE', x * (6.28318 / periode)) * 0.5 + 0.5

    def teile(self, v):
        n = self.knoten('ShaderNodeSeparateXYZ')
        self.rein(n.inputs[0], v)
        return [_W(self, o) for o in n.outputs]

    def mische(self, f, a, b, art='MIX'):
        n = self.knoten('ShaderNodeMix', data_type='RGBA', blend_type=art)
        self.rein(n.inputs[0], f)
        self.rein(n.inputs[6], a)
        self.rein(n.inputs[7], b)
        return _W(self, n.outputs[2])

    def dunkler(self, farbe, w):
        """Farbe mit einem Wert malnehmen."""
        n = self.knoten('ShaderNodeVectorMath', operation='SCALE')
        self.rein(n.inputs[0], farbe)
        self.rein(n.inputs['Scale'], w)
        return _W(self, n.outputs[0])

    def merkmal(self, name, zahl=True):
        n = self.knoten('ShaderNodeAttribute', attribute_name=name)
        return _W(self, n.outputs['Fac' if zahl else 'Color'])

    def faser(self):
        """Koordinaten entlang der Faser, falls das Netz das Merkmal 'faser' hat, sonst Modell-Koordinaten."""
        return self.mische(self.merkmal('hat_faser'), self.koord, self.merkmal('faser', False))

    def kante(self):
        """Spitze Stellen > 0,5, Vertiefungen < 0,5 (nur bei feinen Netzen sinnvoll)."""
        return _W(self, self.knoten('ShaderNodeNewGeometry').outputs['Pointiness'])

    def fertig(self, farbe, rau, hoehe=None, abstand=0.001, relief=1.0, metall=0.0, schmutz=0.0, staub='#6b5638', glanz=0.5):
        # 'tonung' ist umgekehrt gespeichert (siehe szene.merkmal): fehlt das Merkmal, bleibt die Farbe unverändert
        farbe = self.mische(1.0, farbe, self.mische(1.0, (1.0, 1.0, 1.0), self.merkmal('tonung', False), 'SUBTRACT'), 'MULTIPLY')
        # Schmutz: unten am meisten, fleckig, dazu gemalte Stellen
        z = self.teile(self.koord)[2]
        fl = self.merkmal('fleck')
        r = self.rausch(self.koord, 9, 4, 0.6)
        s = self.rechne('MINIMUM', (z.bereich(0.45, 0.0) * 0.8 + 0.12) * r.bereich(0.35, 0.7) * schmutz + fl * r.bereich(0.15, 0.6), 0.92)
        farbe = self.mische(s, farbe, linear(staub))
        self.rein(self.p.inputs['Base Color'], farbe)
        self.rein(self.p.inputs['Roughness'], self.rechne('MAXIMUM', self.rechne('MINIMUM', rau + s * 0.3 if isinstance(rau, _W) else s * 0.3 + rau, 1.0), 0.05))
        self.rein(self.p.inputs['Metallic'], (1.0 - s) * metall if metall else 0.0)
        self.p.inputs['Specular IOR Level'].default_value = glanz
        if hoehe is not None and relief > 0:
            b = self.knoten('ShaderNodeBump')
            b.inputs['Strength'].default_value = 1.0
            b.inputs['Distance'].default_value = abstand * relief
            self.rein(b.inputs['Height'], hoehe)
            self.nt.links.new(b.outputs[0], self.p.inputs['Normal'])
        return self.mat


def leinen(farbe=FARBEN['leinen'], name='leinen', muster=1.0, schmutz=0.15, relief=1.0):
    """Grobes Leinen: sichtbare Fäden kreuz und quer, Knoten im Garn, ungleichmäßig gebleicht."""
    b = _Bau(name)
    p, c = 0.0056 * muster, linear(farbe)
    v = b.koord
    f = 1 / p
    schuss = b.rausch(v, (f * 0.22, f * 0.22, f * 1.5), 1.0, 0.4)   # waagerechte Fäden
    kette = b.rausch(v, (f * 1.5, f * 1.5, f * 0.22), 1.0, 0.4)     # senkrechte Fäden
    knoten = b.rausch(v, (f * 0.20, f * 0.20, f * 1.7), 1.0).bereich(0.64, 0.78)
    faden = schuss.bereich(0.25, 0.75) * 0.5 + kette.bereich(0.25, 0.75) * 0.5
    fleck = b.rausch(v, 26, 3, 0.6)
    gross = b.rausch(v, 7, 4, 0.6)
    k = b.kante()
    hell = faden * 0.24 + knoten * 0.08 + gross * 0.26 + fleck * 0.16 + 0.56
    hell = hell * (k.bereich(0.40, 0.53) * 0.35 + 0.68)
    fa = b.dunkler(b.mische(gross.bereich(0.35, 0.75), c, tuple(x * y for x, y in zip(c, (0.86, 0.78, 0.64)))), hell)
    return b.fertig(fa, 0.9 - faden * 0.06, faden + knoten * 0.5, 0.0010, relief, 0, schmutz, glanz=0.3)


def wolle(farbe=FARBEN['wolle'], name='wolle', muster=1.0, schmutz=0.15, relief=1.0):
    """Gewalkter Wollstoff: meliertes Garn, weiche flauschige Oberfläche, an Kanten abgewetzt heller."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.koord, 1 / muster
    flaus = b.rausch(v, 170 * f, 3, 0.65, 0.6)
    faser = b.rausch(v, (330 * f, 330 * f, 60 * f), 2, 0.5, 1.2)
    diag = b.rausch(v, (60 * f, 60 * f, 420 * f), 1, 0.4)
    mel = b.rausch(v, 240 * f, 2, 0.7)
    gross = b.rausch(v, 6, 4, 0.55)
    k = b.kante()
    hell = mel * 0.75 + diag * 0.25 + gross * 0.35 + 0.33
    fa = b.dunkler(b.mische(faser.bereich(0.55, 0.75) * 0.35, c, tuple(min(1, x * 1.5 + 0.025) for x in c)), hell)
    fa = b.mische(k.bereich(0.525, 0.60) * 0.45, fa, tuple(min(1, x * 1.8 + 0.02) for x in c))   # abgewetzt
    fa = b.dunkler(fa, k.bereich(0.38, 0.50) * 0.4 + 0.6)
    return b.fertig(fa, 0.97 - flaus * 0.05, flaus * 0.6 + faser * 0.25 + diag * 0.3, 0.0022, relief, 0, schmutz, glanz=0.2)


def filz(farbe=FARBEN['filz'], name='filz', muster=1.0, schmutz=0.2, relief=1.0):
    """Filz (Hüte): dicht, matt, wirre kurze Fasern, wolkig, speckig dunkle und verblichene Stellen."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.koord, 1 / muster
    wirr = b.rausch(v, 210 * f, 3, 0.7, 2.2)
    haar = b.rausch(v, (120 * f, 300 * f, 210 * f), 2, 0.6, 3.0)
    gross = b.rausch(v, 11, 4, 0.6, 0.5)
    k = b.kante()
    hell = wirr * 0.45 + haar * 0.3 + gross * 0.7 + 0.28
    fa = b.dunkler(b.mische(gross.bereich(0.5, 0.75) * 0.4, c, tuple(min(1, x * 1.5 + 0.03) for x in c)), hell)
    fa = b.mische(k.bereich(0.53, 0.62) * 0.35, fa, tuple(min(1, x * 1.9 + 0.03) for x in c))
    return b.fertig(fa, 0.98 - gross * 0.08, wirr * 0.6 + haar * 0.4, 0.0016, relief, 0, schmutz, glanz=0.15)


def leder(farbe=FARBEN['leder'], name='leder', muster=1.0, schmutz=0.25, relief=1.0, glanz=0.5):
    """Leder: genarbt, Knitterlinien, an Kanten blank und heller, in Falten dunkel; glänzt fleckig."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.koord, 1 / muster
    w = b.rausch(v, 40 * f, 2)
    narbe = b.rausch(v, 260 * f, 1, 0.5).bereich(0.25, 0.65)
    knick = b.rausch(v, (15 * f, 15 * f, 36 * f), 4, 0.55, 0.8)
    riss = b.rechne('ABSOLUTE', knick - 0.5).bereich(0.0, 0.03)   # weiche Knitterlinien
    gross = b.rausch(v, 8, 5, 0.6, 0.4)
    k = b.kante()
    hell = narbe * 0.14 + riss * 0.10 + gross * 1.0 + w * 0.3 + 0.05
    fa = b.dunkler(c, hell)
    fa = b.mische(k.bereich(0.52, 0.60) * 0.6, fa, tuple(min(1, x * 1.9 + 0.03) for x in c))
    fa = b.dunkler(fa, k.bereich(0.36, 0.50) * 0.5 + 0.5)
    rau = 0.62 - glanz * 0.28 + gross.bereich(0.35, 0.7) * 0.22 - k.bereich(0.52, 0.60) * 0.1
    return b.fertig(fa, rau, narbe * 0.35 + riss * 0.25 + w * 0.8, 0.0008, relief, 0, schmutz)


def haut(farbe=FARBEN['haut'], name='haut', muster=1.0, schmutz=0.05, relief=1.0):
    """Wettergegerbte Haut: rötliche und gelbliche Zonen, Poren, Sommersprossen, leicht glänzend."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.koord, 1 / muster
    gross = b.rausch(v, 26, 4, 0.6)
    fein = b.rausch(v, 190 * f, 3, 0.65)
    poren = b.zellen(v, 260 * f, 'F1').bereich(0.05, 0.5)
    roete = b.merkmal('roete')
    rot = tuple(x * y for x, y in zip(c, (1.02, 0.64, 0.56)))
    gelb = tuple(x * y for x, y in zip(c, (0.88, 0.86, 0.70)))
    fa = b.mische(b.rechne('MINIMUM', roete * 0.75 + gross.bereich(0.45, 0.8) * 0.30, 1.0), b.mische(b.rausch(v, 13, 3).bereich(0.4, 0.7) * 0.6, c, gelb), rot)
    fa = b.mische(b.rausch(v, 120 * f, 1).bereich(0.68, 0.76) * 0.35, fa, tuple(x * 0.45 for x in c))
    k = b.kante()
    fa = b.dunkler(fa, fein * 0.24 + 0.86)
    fa = b.mische(k.bereich(0.50, 0.40) * 0.55, fa, tuple(x * y for x, y in zip(c, (0.42, 0.26, 0.21))))
    return b.fertig(fa, 0.74 - roete * 0.20 + fein * 0.22 - gross * 0.26, poren * 0.45 + fein * 0.6, 0.0005, relief, 0, schmutz, glanz=0.40)


def haar(farbe=FARBEN['haar'], name='haar', muster=1.0, schmutz=0.0, relief=1.0):
    """Haar/Bart/Fell: Strähnen längs der Faser (z bzw. Merkmal 'faser'), hellere und dunklere Haare."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.faser(), 1 / muster
    fein = b.rausch(v, (420 * f, 420 * f, 14 * f), 2, 0.6, 0.4)
    straehne = b.rausch(v, (120 * f, 120 * f, 8 * f), 2, 0.5, 0.5)
    k = b.kante()
    fa = b.mische(fein.bereich(0.45, 0.72) * 0.6, tuple(x * 0.62 for x in c), tuple(min(1, x * 2.1 + 0.015) for x in c))
    fa = b.dunkler(fa, (straehne * 0.9 + 0.55) * (k.bereich(0.38, 0.54) * 0.6 + 0.4))
    return b.fertig(fa, 0.72 - fein * 0.22, fein * 0.5 + straehne * 0.9, 0.0028, relief, 0, schmutz, glanz=0.4)


def holz(farbe=FARBEN['holz'], name='holz', muster=1.0, schmutz=0.15, relief=1.0):
    """Holz mit Maserung längs z (oder Merkmal 'faser'), Poren, nachgedunkelt; an Griffstellen glatter."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.faser(), 1 / muster
    verzug = b.rausch(v, (22 * f, 22 * f, 2.5 * f), 3, 0.5)
    ringe = b.welle(verzug + b.teile(v)[0] * (6 * f), 0.10)
    faser = b.rausch(v, (420 * f, 420 * f, 16 * f), 2, 0.6)
    k = b.kante()
    fa = b.mische(ringe * 0.75, c, tuple(x * y for x, y in zip(c, (0.50, 0.42, 0.34))))
    fa = b.dunkler(fa, faser * 0.65 + 0.66)
    fa = b.mische(k.bereich(0.52, 0.62) * 0.5, fa, tuple(min(1, x * 1.45) for x in c))
    fa = b.dunkler(fa, k.bereich(0.36, 0.49) * 0.45 + 0.55)
    return b.fertig(fa, 0.72 + faser * 0.12 - ringe * 0.08, faser * 0.7 - ringe * 0.3, 0.0016, relief, 0, schmutz)


def stahl(farbe=FARBEN['stahl'], name='stahl', muster=1.0, schmutz=0.0, relief=1.0, rost=0.35):
    """Geschmiedeter Stahl: Hammerspuren, Kratzer, blanke Kanten, in Vertiefungen dunkel mit etwas Rost."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.koord, 1 / muster
    hammer = b.rausch(v, 52 * f, 1, 0.4)
    kratz = b.rausch(v, (70 * f, 50 * f, 520 * f), 2, 0.6, 1.2).bereich(0.58, 0.80)
    kratz2 = b.rausch(v, (420 * f, 260 * f, 70 * f), 2, 0.6, 1.2).bereich(0.58, 0.80)
    wolke = b.rausch(v, 24, 4, 0.65)
    k = b.kante()
    ro = b.rechne('MINIMUM', b.rausch(v, 34, 5, 0.7).bereich(0.56, 0.72) * rost + k.bereich(0.48, 0.38) * rost * 1.6, 1.0)
    fa = b.dunkler(c, wolke * 0.75 + 0.40 + kratz * 0.10)
    fa = b.dunkler(fa, k.bereich(0.36, 0.49) * 0.55 + 0.45)
    fa = b.mische(ro, fa, linear('#5a3722'))
    rau = wolke.bereich(0.3, 0.75) * 0.26 + 0.30 + kratz * 0.10 + kratz2 * 0.08 + ro * 0.4 - k.bereich(0.52, 0.6) * 0.08
    m = b.fertig(fa, rau, hammer * 0.9 - kratz * 0.05 - kratz2 * 0.04, 0.0014, relief, 1.0, schmutz)
    b.rein(b.p.inputs['Metallic'], 1.0 - ro * 0.85)
    return m


def messing(farbe=FARBEN['messing'], name='messing', muster=1.0, schmutz=0.0, relief=0.6):
    """Messing: warm glänzend, in Vertiefungen braun-grün angelaufen."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.koord, 1 / muster
    wolke = b.rausch(v, 45, 4, 0.65)
    kratz = b.rausch(v, (60 * f, 400 * f, 120 * f), 2, 0.6, 1.0).bereich(0.58, 0.8)
    k = b.kante()
    alt = b.rechne('MINIMUM', k.bereich(0.51, 0.42) + wolke.bereich(0.42, 0.72) * 0.6, 1.0)
    fa = b.mische(alt, b.dunkler(c, wolke * 0.4 + 0.75), linear('#4d3f22'))
    return b.fertig(fa, 0.30 + alt * 0.36 + kratz * 0.12, wolke * 0.5 - kratz * 0.2, 0.001, relief, 0.95, schmutz)


def vlies(farbe=FARBEN['vlies'], name='vlies', muster=1.0, schmutz=0.35, relief=1.0):
    """Schafwolle: gekräuselte Löckchen aus vielen Härchen, in der Tiefe dunkler und gelblich-fettig."""
    b = _Bau(name)
    c = linear(farbe)
    v, f = b.koord, 1 / muster
    kraus = b.rausch(v, 95 * f, 3, 0.6, 3.5)
    haar_ = b.rausch(v, 230 * f, 2, 0.65, 5.0)
    gross = b.rausch(v, 10, 4, 0.6)
    k = b.kante()
    tief = b.rechne('MINIMUM', k.bereich(0.52, 0.40) * 0.85 + kraus.bereich(0.5, 0.25) * 0.4, 1.0)
    fa = b.dunkler(b.mische(gross.bereich(0.4, 0.75) * 0.5, c, tuple(x * y for x, y in zip(c, (0.86, 0.76, 0.58)))), haar_ * 0.35 + kraus * 0.3 + 0.68)
    fa = b.mische(tief, fa, tuple(x * y for x, y in zip(c, (0.46, 0.36, 0.24))))
    return b.fertig(fa, 0.97, kraus * 0.8 + haar_ * 0.4, 0.004, relief, 0, schmutz, '#7a6242', glanz=0.2)


def schlicht(farbe='#888888', rau=0.8, metall=0.0, name='schlicht', relief=0.0):
    """Einfaches Material ohne Muster (Augen, Zähne, Knöpfe)."""
    b = _Bau(name)
    return b.fertig(linear(farbe), rau, None, 0, relief, metall)


ALLE = dict(leinen=leinen, wolle=wolle, leder=leder, filz=filz, haut=haut, haar=haar, holz=holz, stahl=stahl, messing=messing, vlies=vlies)


def zuweisen(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob
