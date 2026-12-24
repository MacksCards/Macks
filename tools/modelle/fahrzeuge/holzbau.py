"""Bauhilfen für Karren und Boot: behauene Balken, Bretter, Nägel, Bänder – jedes Teil fein (zum Backen) und leicht (fürs Spiel).
Am Ende baut Bau.fertig() daraus ein GLB mit eigenem kleinen Skelett, eine Fern-Fassung und die Meta-Datei."""
import json
import os
import sys
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, '..'))
sys.path.insert(0, os.path.join(HIER, '..', 'mensch'))
from werk import *                                    # noqa: E402,F403
from werk import raster                                # noqa: E402,F401
from lib import material, netz, skelett, backen, ausgabe, pruefer, bewegung as bw, bild      # noqa: E402,F401

backen.RAND_SAUBER = True


def einheit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def zusammen(name, *obs):
    o = szene.verbinden([x for x in obs if x], name)
    o.name = o.data.name = name
    return o


def rahmen(L, oben):
    """Längs-, Seiten- und Hochrichtung an jedem Punkt einer Linie."""
    L = np.asarray(L, float)
    T = einheit(np.gradient(L, axis=0)) if len(L) > 2 else np.tile(einheit(L[1] - L[0]), (2, 1))
    O = np.broadcast_to(np.asarray(oben, float), L.shape)
    S = einheit(np.cross(T, O))
    return T, S, np.cross(S, T)


def _eckig(n, b, h, r):
    """n Punkte auf einem Rechteck mit runden Kanten; dazu der Abstand zur nächsten Kante (für Abnutzung)."""
    r = min(r, b / 2 * 0.98, h / 2 * 0.98)
    w = np.linspace(0, np.pi / 2, 9)
    q = []
    for sx, sy, a in ((1, 1, 0), (-1, 1, np.pi / 2), (-1, -1, np.pi), (1, -1, 1.5 * np.pi)):
        q.append(np.c_[sx * (b / 2 - r) + r * np.cos(w + a), sy * (h / 2 - r) + r * np.sin(w + a)])
    q = np.concatenate(q)
    q = np.vstack([q, q[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    t = np.arange(n) / n * s[-1]
    return np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]


class Balken:
    """Ein Stück Holz entlang einer Linie. breite/hoehe: Zahl oder Verlauf (Funktion 0..1). Liefert .fein und .leicht."""

    def __init__(self, linie, breite, hoehe, oben=(0, 0, 1), kante=0.0022, name='balken', saat=0, mat=None, uneben=0.0007, risse=1.0, schritt=0.0040, stuecke=1, rund=False, enden=(True, True), abgenutzt=0.0, ecken=8, ton=0.10, dreh=0.0):
        L = np.asarray(linie, float)
        lang = np.linalg.norm(np.diff(L, axis=0), axis=1).sum()
        fb = breite if callable(breite) else (lambda t, b=breite: np.full(np.shape(t), b, float))
        fh = hoehe if callable(hoehe) else (lambda t, h=hoehe: np.full(np.shape(t), h, float))
        self.fb, self.fh, self.kante, self.rund = fb, fh, kante, rund
        m = max(8, int(lang / schritt))
        D = formen.kurve(L, m + 1) if len(L) > 2 else L[0] + (L[1] - L[0]) * np.linspace(0, 1, m + 1)[:, None]
        t = np.linspace(0, 1, m + 1)
        T, S, O = rahmen(D, oben)
        rng = np.random.default_rng(saat)
        umf = 2 * (float(np.max(fb(t))) + float(np.max(fh(t))))
        n = int(np.clip(umf / 0.0016, 28, 90))
        ks, fa = [], []
        vor = rng.uniform(-1, 1, 3) * 3
        for i in range(m + 1):
            b, h = float(fb(t[i])), float(fh(t[i]))
            q = _eckig(n, b, h, min(b, h) / 2 if rund else kante)
            ks.append(D[i] + q[:, :1] * S[i] + q[:, 1:] * O[i])
            fa.append(np.c_[q + vor[:2], np.full(n, t[i] * lang + vor[2])])
        # runde Stirnkanten
        for e, i in ((0, 0), (1, -1)):
            if enden[e]:
                c = D[i]
                z = [c + (ks[i] - c) * k + T[i] * d * (-1 if e == 0 else 1) for k, d in ((0.985, kante * 0.7), (0.93, kante * 1.0))]
                if e == 0:
                    ks, fa = [z[1], z[0]] + ks, [fa[0], fa[0]] + fa
                else:
                    ks, fa = ks + z, fa + [fa[-1], fa[-1]]
        o = formen.aussen_richten(formen.ringe(name, np.array(ks), enden[1], enden[0]))
        P, F = szene.punkte(o), np.concatenate(fa)
        W = F * [1, 1, 0.10]
        h = uneben * sk.rauschen(P, 26, 3, saat) + uneben * 0.55 * sk.rauschen(W, 240, 2, saat + 3)
        ri = sk.weich(sk.grate(F * [1, 1, 0.055], 95, 2, saat + 5), 0.90, 0.985) * sk.weich(sk.rauschen(F * [1, 1, 0.4], 16, 2, saat + 7), 0.05, 0.30) * risse
        h -= 0.0016 * ri
        # abgestoßene Kanten
        K_ = np.concatenate([_eckig(n, 1, 1, 0.02)] * 1)
        eck = np.tile(np.minimum(np.abs(K_[:, 0]), np.abs(K_[:, 1])) > 0.46, len(ks))
        h -= np.where(eck, 1, 0) * np.clip(sk.rauschen(P, 60, 2, saat + 9) - 0.25, 0, 1) * 0.0030 * (not rund)
        sk.verschieben(o, h)
        szene.merkmal(o, 'faser', F)
        to = np.full((len(P), 3), 1 + rng.uniform(-ton, ton)) * (1 + np.array([0.5, 0.0, -0.7]) * rng.uniform(-ton, ton) * 0.4)
        to *= (1 - 0.55 * ri)[:, None]
        ende = np.zeros(len(P))
        if enden[0]:
            ende[:2 * n] = 1
        if enden[1]:
            ende[-2 * n:] = 1
        to *= 1 - 0.25 * ende[:, None]
        szene.merkmal(o, 'tonung', to)
        if abgenutzt:
            szene.merkmal(o, 'fleck', np.clip(abgenutzt * (0.5 + sk.rauschen(P, 14, 2, saat + 11)), 0, 1))
        if mat:
            material.zuweisen(o, mat)
        self.fein, self.D, self.T, self.S, self.O, self.t, self.lang, self.name = o, D, T, S, O, t, lang, name
        self.leicht = self.form(stuecke, ecken, enden)

    def form(self, stuecke=1, ecken=8, enden=(True, True), dicker=0.0003):
        """Leichte Fassung: Achteck (gefaste Kanten) oder Viereck; Normalen folgen den großen Flächen."""
        q = np.linspace(0, 1, stuecke + 1) if np.isscalar(stuecke) else np.asarray(stuecke, float)
        ks = []
        for a in q:
            c = np.array([np.interp(a, self.t, self.D[:, i]) for i in range(3)])
            i = int(round(a * (len(self.t) - 1)))
            b, h = float(self.fb(a)) / 2 + dicker, float(self.fh(a)) / 2 + dicker
            if self.rund:
                w = np.arange(ecken) / ecken * 2 * np.pi
                z = np.c_[np.cos(w) * b, np.sin(w) * h] * 1.02
            elif ecken == 8:
                k = self.kante * 0.75
                z = np.array([(b, -h + k), (b, h - k), (b - k, h), (-b + k, h), (-b, h - k), (-b, -h + k), (-b + k, -h), (b - k, -h)])
            else:
                z = np.array([(b, -h), (b, h), (-b, h), (-b, -h)])
            ks.append(c + z[:, :1] * self.S[i] + z[:, 1:] * self.O[i])
        o = formen.aussen_richten(formen.ringe(self.name + '_l', np.array(ks), enden[1], enden[0]))
        n = len(ks[0])
        flaechen_normalen(o)
        # eigene Abwicklung: je Balken zwei Streifen (oben+Seite, unten+Seite) und die Stirnseiten
        w = n // 2
        o['streifen'] = [w, n, len(ks)]
        return o


def flaechen_normalen(o):
    o.data.shade_smooth()
    szene.anwenden(o, 'WEIGHTED_NORMAL', weight=100, keep_sharp=False)


def streifen(o):
    """Schnittmuster für einen leichten Balken: Nummer je Dreieck."""
    w, n, m = o['streifen']
    T = szene.dreiecke(o)
    P = szene.punkte(o)
    lab = np.zeros(len(T), int)
    for i, t in enumerate(T):
        r = t // n
        s = np.sort(t % n)
        if (r == r[0]).all():
            lab[i] = 2 if r[0] == 0 else 3
        else:
            s0 = int(s[0]) if not (s[-1] == n - 1 and s[0] == 0) else n - 1
            lab[i] = 0 if s0 < w else 1
    return lab


def nagel(p, n, r=0.0030, h=0.0014, eckig=False, saat=0):
    """Geschmiedeter Nagelkopf (fein)."""
    n = einheit(n)
    a = einheit(np.cross(n, [0.31, 0.5, 0.8]))
    b = np.cross(n, a)
    w = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    rng = np.random.default_rng(saat)
    f = 1 + 0.10 * np.cos(4 * w) * eckig + rng.uniform(-0.06, 0.06, 16)
    ks = [p + n * z + r * k * f[:, None] * (np.outer(np.cos(w), a) + np.outer(np.sin(w), b)) for k, z in ((1.0, -0.001), (1.0, h * 0.35), (0.80, h * 0.8), (0.40, h), (0.03, h * 1.02))]
    return formen.aussen_richten(formen.ringe('nagel', np.array(ks), True, False))


def band(kreis, breite, dicke, achse, name='band', saat=0, n=None):
    """Eisenband auf einer geschlossenen Linie (Reifen, Fassreifen): flach, mit Hammerspuren."""
    L = np.asarray(kreis, float)
    a = einheit(achse)
    m = L.mean(0)
    r = L - m
    r = einheit(r - np.outer(r @ a, a))
    prof = [(-1, 0), (-1, 0.7), (-0.85, 1.0), (-0.4, 1.02), (0.4, 1.02), (0.85, 1.0), (1, 0.7), (1, 0)]
    ks = np.array([L + a * x * breite / 2 + r * y * dicke for x, y in prof])
    o = formen.aussen_richten(formen.ringe(name, ks))
    P = szene.punkte(o)
    sk.verschieben(o, 0.0005 * sk.rauschen(P, 60, 2, saat))
    return o


class Bau:
    """Sammelt die Teile eines Fahrzeugs. gruppe = ein- und ausschaltbares Teil oder None (gehört immer dazu)."""

    def __init__(self, id_, kz):
        self.id, self.kz, self.teile, self.nr = id_, kz, [], 0
        szene.leeren()

    def dazu(self, leicht, fein, knochen, gruppe=None, muster=None, wie=None, bild=1.0, kaefig=0.0045, stuecke=4, fern=True, schatten=True):
        """leicht: leichtes Netz; fein: Liste feiner Netze. wie: Name eines gleichen Teils, dessen Bild mitbenutzt wird.
        fern: True = leichte Fassung auch in der Ferne, False = dort weglassen, sonst eigenes Netz."""
        self.nr += 1
        n = f'{gruppe or "haupt"}-{knochen}-{self.nr:03d}'
        leicht.name = n
        fein = [f for f in (fein if isinstance(fein, (list, tuple)) else [fein]) if f] if fein else []
        self.teile.append(dict(name=n, leicht=leicht, fein=fein, knochen=knochen, gruppe=gruppe, muster=muster, wie=wie, bild=bild, kaefig=kaefig, stuecke=stuecke, fern=fern, schatten=schatten))
        return n

    def balken(self, b, knochen, gruppe=None, **kw):
        return self.dazu(b.leicht, [b.fein], knochen, gruppe, muster=streifen, **kw)

    def feine(self, gruppen=None):
        return [f for t in self.teile for f in t['fein'] if gruppen is None or t['gruppe'] in gruppen]

    def leichte(self):
        return [t['leicht'] for t in self.teile]

    def zahl(self):
        z = {}
        for t in self.teile:
            z[t['gruppe']] = z.get(t['gruppe'], 0) + netz.anzahl_dreiecke(t['leicht'])
        return sum(z.values()), z

    # --- Bilder ---
    def _masstab(self, o, g):
        from leicht import masstab
        masstab(o, np.full(len(szene.dreiecke(o)), g, float))

    def abwickeln(self, groesse=1024):
        eigen = [t for t in self.teile if not t['wie']]
        for t in eigen:
            o = t['leicht']
            hat = o.data.has_custom_normals
            szene.anwenden(o, 'TRIANGULATE', min_vertices=4, keep_custom_normals=True)
            netz.abwickeln(o, t['muster'](o) if t['muster'] else None, t['stuecke'])
            self._masstab(o, t['bild'])
            if hat:
                flaechen_normalen(o)
        melde('belegt', round(netz.packen([t['leicht'] for t in eigen], bild=groesse, rand=5), 2))
        nach = {t['name']: t['leicht'] for t in self.teile}
        for t in self.teile:
            if t['wie']:
                o, v = t['leicht'], nach[t['wie']]
                szene.anwenden(o, 'TRIANGULATE', min_vertices=4, keep_custom_normals=True)
                if len(o.data.loops) != len(v.data.loops):
                    raise ValueError(f"{t['name']} passt nicht zu {t['wie']}")
                if not o.data.uv_layers:
                    o.data.uv_layers.new(name='UV')
                o.data.uv_layers.active.name = v.data.uv_layers.active.name
                U = np.zeros(len(v.data.loops) * 2, np.float32)
                v.data.uv_layers.active.uv.foreach_get('vector', U)
                o.data.uv_layers.active.uv.foreach_set('vector', U)

    def backen(self, groesse=1024, ueber=2, ao=16, weite=0.10):
        """Alle Teile gleicher Gruppe und gleichen Suchabstands zusammen backen, dann in ein Bild legen."""
        bpy.context.scene.cycles.device = 'CPU'
        paare = {}
        for t in self.teile:
            if not t['wie']:
                paare.setdefault((t['gruppe'], t['knochen'], t['kaefig']), []).append(t)
        from PIL import Image, ImageDraw
        from scipy import ndimage
        summe = {k: np.zeros((groesse, groesse, 3), np.uint8) for k in ('farbe', 'normal', 'orm')}
        nr = np.zeros((groesse, groesse), int)
        gr = list(paare)
        fein = {q: list(dict.fromkeys(f for t in paare[q] for f in t['fein'])) for q in gr}
        oft = [f for q in gr for f in fein[q]]
        for q in gr:                             # viele einzelne Teile backen quälend langsam: je Gruppe zu einem Stück verbinden
            F = [f for f in fein[q] if oft.count(f) == 1]
            if len(F) > 1:
                rest = [f for f in fein[q] if f not in F]
                v = szene.verbinden(F)
                fein[q] = [v, *rest]
                erst = True
                for t in self.teile:
                    if any(f in F for f in t['fein']):
                        t['fein'] = [f for f in t['fein'] if f not in F] + ([v] if erst else [])
                        erst = False
        for q in gr:                             # Teile, die ihr Bild von den Nachbarn mitnehmen
            if not fein[q]:
                melde('ohne eigene Feinfassung:', q, [t['name'] for t in paare[q]])
                fein[q] = [f for p in gr if p[:2] == q[:2] for f in fein[p]] or [f for p in gr if p[1] == q[1] for f in fein[p]]
        for i, (g, k, kf) in enumerate(gr):
            T_ = paare[(g, k, kf)]
            L = szene.verbinden([szene.kopie(t['leicht'], 'backteil') for t in T_])
            m = Image.new('L', (groesse * 2, groesse * 2), 0)
            d = ImageDraw.Draw(m)
            for t in netz._uv(L.data).reshape(-1, 3, 2):
                d.polygon([(x * groesse * 2, (1 - y) * groesse * 2) for x, y in t], fill=255)
            nr[np.asarray(m.resize((groesse, groesse), Image.BOX)) > 0] = i + 1
            F = fein[(g, k, kf)]
            um = [f for t in self.teile for f in t['fein'] if t['gruppe'] is None and t['schatten'] and f not in F and (t['knochen'] == k or g is not None)]
            backen.backen([(L, F, kf)], LAGER, f'{self.kz}-teil', groesse=groesse, ueber=ueber, umgebung=um, protokoll=False, ao_weite=weite, ao_in_farbe=0.22, strahlen_ao=ao)
            for a in summe:
                B = np.asarray(Image.open(os.path.join(LAGER, f'{self.kz}-teil-{a}.png')))
                summe[a][nr == i + 1] = B[nr == i + 1]
            szene.loeschen(L)
            melde('gebacken', g, k, kf, len(T_), 'Teile')
        _, (iy, ix) = ndimage.distance_transform_edt(nr == 0, return_indices=True)
        for a in summe:
            S = summe[a][iy, ix]
            if a == 'orm':
                S = S.copy()
                S[..., 0] = np.clip(90 + S[..., 0] * (165 / 255), 0, 255)
            if a == 'normal':
                v = S[nr > 0][:, 2]
                melde('Relief nach innen', round(float((v < 127).mean() * 100), 2), 'Prozent')
                S = S.copy()
                S[S[..., 2] < 140] = (128, 128, 255)
            Image.fromarray(S).save(os.path.join(LAGER, f'{self.kz}-nah-{a}.png'))

    def bilder(self, art='nah'):
        return {k: os.path.join(LAGER, f'{self.kz}-{art}-{k}.png') for k in ('farbe', 'normal', 'orm')}

    # --- Ausgabe ---
    def fertig(self, knochen, bewegungen, ziel=None, groesse=1024, **mehr):
        """knochen: Liste (name, eltern, kopf, ende); bewegungen(rig) → Liste. mehr: weitere Angaben für die Meta-Datei (teile = in welcher Bewegung ein Teil zu sehen ist). Schreibt nah, fern und Meta-Datei."""
        ziel = ziel or ausgabe.ZIEL
        os.makedirs(ziel, exist_ok=True)
        from PIL import Image
        ausgabe.RELIEF_SAUBER = True
        arm = skelett.bauen(knochen)
        gruppen = [g for g in dict.fromkeys(t['gruppe'] for t in self.teile) if g]
        fe = {g: [] for g in [None, *gruppen]}
        # Fern-Fassung: eigene, noch leichtere Netze; ihr Bild wird von der Nah-Fassung abgenommen
        for t in self.teile:
            o = szene.kopie(t['leicht'], 'f') if t['fern'] is True else t['fern']
            if o:
                fe[t['gruppe']].append((o, t))
        for t in self.teile:
            for f in t['fein']:
                szene.loeschen(f)
            t['fein'] = []
        m = ausgabe.material_mit_bildern(f'{self.id}-nah', self.bilder(), True)
        nah = {g: [] for g in [None, *gruppen]}
        for t in self.teile:
            material.zuweisen(t['leicht'], m)
            nah[t['gruppe']].append((t['leicht'], t['knochen']))

        def binden(liste, name):
            obs = []
            for o, k in liste:
                o.vertex_groups.clear()
                W = np.zeros((len(o.data.vertices), len(skelett.namen(arm))))
                W[:, skelett.namen(arm).index(k)] = 1
                skelett.setzen(o, arm, W)
                obs.append(o)
            q = szene.verbinden(obs, name)
            q.name = q.data.name = name
            return q
        an = {g: next(t['knochen'] for t in self.teile if t['gruppe'] == g) for g in gruppen}
        # fern backen, solange die Nah-Teile noch einzeln da sind
        fern = {}
        for g, l in fe.items():
            if not l:
                continue
            for o, t in l:
                if t['fern'] is not True:
                    szene.anwenden(o, 'TRIANGULATE', min_vertices=4)
                    o.data.shade_smooth()
                    netz.abwickeln(o, None, t['stuecke'])
                    self._masstab(o, t['bild'])
            for i, (o, _) in enumerate(l):       # jedes Teil an einen eigenen Platz, sonst gelten gleiche Stellen beim Packen als ein Stück
                d = o.data.uv_layers.active.data
                U = np.zeros(len(d) * 2, np.float32)
                d.foreach_get('uv', U)
                U = U.reshape(-1, 2)
                d.foreach_set('uv', (U - U.min(0) + [4.0 * i, 0]).astype(np.float32).ravel())
            fern[g] = binden([(o, t['knochen']) for o, t in l], g or self.id)
        netz.packen(list(fern.values()), bild=256, rand=2)
        paare = [(fern[g], [o for o, _ in nah[g]], 0.012) for g in fern]
        # Zusatzteile (Ladungen) liegen alle am selben Platz: Auf jedes darf nur das Fahrzeug Schatten werfen, nicht die anderen Ladungen
        haupt_fein = [o for o, _ in nah[None]]
        q = backen.backen(paare, LAGER, f'{self.kz}-fern', groesse=256, ueber=2, protokoll=False, ao_in_farbe=0.0, hell=1.0, satt=1.0, strahlen_ao=16, ao_weite=0.10, schatten_von=[haupt_fein if g else [] for g in fern])
        S = np.asarray(Image.open(q['orm'])).copy()  # Schatten aufhellen wie bei der Nah-Fassung (siehe backen) – sonst springt die Helligkeit beim Umschalten
        S[..., 0] = np.clip(90 + S[..., 0] * (165 / 255), 0, 255)
        Image.fromarray(S).save(q['orm'])
        melde('Schatten im Bild der Fern-Fassung: Mittel', round(float(S[..., 0].mean() / 255), 2))
        for g, o in fern.items():                # Namen freihalten: in jeder Datei heißen die Teile gleich
            o.name = o.data.name = f'{g or self.id}_fern'
        haupt = binden(nah[None], self.id)
        extra = [(binden(nah[g], g), an[g]) for g in gruppen]
        rig = bw.Rig(arm)
        B = bewegungen(rig)
        akt = [b.backen() for b in B]
        p = os.path.join(ziel, self.id + '.glb')
        ausgabe.meta(p[:-4] + '.json', self.id, B, besitzerfarbe=False, massstab=0.5, **mehr)
        for o in fern.values():
            o.hide_set(True)
        ausgabe.glb(p, [haupt], arm, akt, extra=extra)
        ok1, _ = pruefer.pruefe(p)
        szene.loeschen(haupt, *[o for o, _ in extra])
        mf = ausgabe.material_mit_bildern(f'{self.id}-fern', self.bilder('fern'), True)
        for g, o in fern.items():
            o.name = o.data.name = g or self.id
            o.hide_set(False)
            material.zuweisen(o, mf)
        p = p.replace('.glb', '-fern.glb')
        ausgabe.glb(p, [fern.pop(None)], arm, None, extra=[(o, an[g]) for g, o in fern.items()])
        ok2, _ = pruefer.pruefe(p)
        return ok1 and ok2


def schau(pfad, obs, winkel=(35, 125, 215, 305), ziel=(0, 0, 0.3), abstand=1.6, groesse=(760, 620), strahlen=16, hoehe=None, spalten=2):
    bild.buehne()
    kw = dict(hoehe=hoehe) if hoehe is not None else {}
    bild.bogen(pfad, winkel, spalten=spalten, strahlen=strahlen, nur=obs, ziel=ziel, abstand=abstand, groesse=groesse, **kw)
    melde('Bild', pfad)
