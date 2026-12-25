"""Werkstätten und Badehaus: Werkzeugschmiede, Schwertschmiede, Büchsenmacher, Schneiderei, Goldschmied, Rumbrennerei, Badehaus.

Gleiche Regeln wie modelle.py (Vorderseite −y, Boden z = 0, ein Feld = 1). Jedes Haus hat eine eigene Umrissform und Dachfarbe:
offene Steinhalle mit Holzschindeln · Backsteingiebel mit dunklen Ziegeln · langes Haus mit Krüppelwalm · schmales hohes Fachwerkhaus ·
Steinhaus mit Treppengiebel und Schiefer · niedriges Pflanzerhaus mit Walm und rundem Schlot · Hof mit Becken und Kupferkuppel.
"""
import numpy as np
from .baukasten import Werk, ton, einheit, metallton
from .modelle import MODELLE, FELDER, KALK, OCKER, NUSS, SALBEI, LEINEN, ROSE, ring, ballen, garnstrang, boden, krug

V3 = np.array
STAHL, KUPFER, GOLD, MESSING, GUSS = ton('#a3a9ad'), ton('#a05a35'), ton('#e8b23c'), ton('#cda04e'), ton('#4a4a4c')
SCHIEFER = V3([0.50, 0.60, 0.80])
BLEI = V3([0.150, 0.160, 0.180])
GLUT = lambda c: ton(c) + 4  # noqa: E731  (leuchtet, siehe bauen.py)


# ---------------------------------------------------------------------------------------------------- Hausteile
def mauer(b, R, z0, z1, oeff=None, streifen='bruchstein', farbe=1.0, ecken=True, laibung='quader', seiten=(0, 1, 2, 3), welle=0.006, steinfarbe=1.0, eckfarbe=1.0):
    """Vier Mauern um R = (x0, x1, y0, y1). oeff[Seite] = Liste aus dicts:
    art 'fenster' | 'tuer' | 'bogen' (Fenster), 'bogentuer', 'loch'; x, b, z, h; bild, laden, kasten, dunkel …"""
    for i, (p, q) in enumerate(ring(b, *R)):
        if i not in seiten:
            continue
        with b.seite(p, q) as l:
            O = (oeff or {}).get(i, [])
            boegen = [(o['x'], o['b'], o['z'], o['z'] + o['h'] - o.get('stich', o['b'] / 2), o.get('stich', o['b'] / 2)) for o in O if o['art'].startswith('bogen')]
            gerade = [(o['x'] - o['b'] / 2, o['x'] + o['b'] / 2, o['z'], o['z'] + o['h']) for o in O if not o['art'].startswith('bogen')]
            b.bogenwand(0, l, z0, z1, boegen, streifen, farbe, gerade, tief=0.05, laibung=laibung, welle=welle, steinfarbe=steinfarbe)
            for o in O:
                oeffnung(b, o)
    if ecken:
        x0, x1, y0, y1 = R
        for k, (x, y, w) in enumerate(((x0, y0, 0), (x1, y0, 90), (x1, y1, 180), (x0, y1, 270))):
            if ecken is True or k in ecken:
                b.ecke(x, y, -0.02, z1, winkel=w, farbe=eckfarbe)


def oeffnung(b, o):
    a, x, w, z, h = o['art'], o['x'], o['b'], o['z'], o['h']
    if a == 'fenster':
        b.fenster(x, z, w, h, o.get('bild', 1), 0.036, rahmen=0.016, bank=o.get('bank', 'quader'), sturz=o.get('sturz', True), laden=o.get('laden'), kasten=o.get('kasten'))
    elif a == 'tuer':
        b.tuer(x, z, w - 0.05, h - 0.045, o.get('bild', 0), 0.034, pfosten=0.03, stufe=o.get('stufe', True))
    elif a == 'bogen':
        b.fenster(x, z, w, h, o.get('bild', 1), 0.040, rahmen=0, bank=o.get('bank', 'quader'))
    elif a == 'bogentuer':
        k = h - o.get('stich', w / 2)
        b.tuer(x, z, w - 0.01, k, o.get('bild', 1), 0.036, pfosten=0, stufe=o.get('stufe', True))
        b.fenster(x, z + k, w, h - k, 1, 0.034, rahmen=0, bank=None)
        b.balken((x - w / 2, 0.022, z + k), (x + w / 2, 0.022, z + k), 0.03, 0.028, 1.1, enden=False)
    elif a == 'loch':
        b.viereck((x - w / 2, 0.05, z), (x + w / 2, 0.05, z), (x + w / 2, 0.05, z + h), (x - w / 2, 0.05, z + h), 'balken', (0, w), (0.1, 0.9), 0.10)


def fachwerkstock(b, R, z0, z1, fenster=None, holzfarbe=1.0, fuell='putz', farbe=KALK, balkenkopf=True, feld=0.22, streben='ecke', seiten=(0, 1, 2, 3), breit=0.044, bild=0, laden=None, kasten=None):
    """Fachwerkgeschoss rundum: Ständer gleichmäßig verteilt, neben jedem Fenster einer. fenster[Seite] = [(Mitte, Breite, Höhe, Brüstung über z0)].
    streben: 'ecke' Eckstreben, 'kreuz' Andreaskreuze unter den Fenstern, 'fuss' kurze Fußstreben überall."""
    for i, (p, q) in enumerate(ring(b, *R)):
        if i not in seiten:
            continue
        with b.seite(p, q) as l:
            fe = [(m - w / 2, m + w / 2, z0 + br, z0 + br + h) for m, w, h, br in (fenster or {}).get(i, [])]
            st = {0.022, l - 0.022}
            for a, c, *_ in fe:
                st |= {a - 0.022, c + 0.022}
            st = sorted(s for s in st if 0.02 < s < l - 0.02)
            voll = [st[0]]
            for s in st[1:]:
                m = (voll[-1] + s) / 2
                frei = not any(a < m < c for a, c, *_ in fe)
                n = max(1, int(round((s - voll[-1]) / feld))) if frei else 1
                voll += list(np.linspace(voll[-1], s, n + 1)[1:])
            ri, sb = [], []
            zm = (z0 + z1) / 2
            for a, c in zip(voll[:-1], voll[1:]):
                m = (a + c) / 2
                o = next((o for o in fe if o[0] < m < o[1]), None)
                if o:
                    ri += [(a, c, o[2] - 0.016), (a, c, o[3] + 0.018)]
                    if streben == 'kreuz' and o[2] - z0 > 0.09:
                        sb += [((a + .01, z0 + 0.04), (c - .01, o[2] - 0.03)), ((c - .01, z0 + 0.04), (a + .01, o[2] - 0.03))]
                elif streben == 'fuss':
                    ri.append((a, c, zm)); sb.append(((a, zm - 0.02), (c, z0 + 0.03)) if m < l / 2 else ((c, zm - 0.02), (a, z0 + 0.03)))
                elif a == voll[0] or c == voll[-1]:
                    sb.append(((a, z0 + 0.03), (c, z1 - 0.03)) if a == voll[0] else ((c, z0 + 0.03), (a, z1 - 0.03)))
                    if streben == 'kreuz':
                        sb.append(((c, z0 + 0.03), (a, z1 - 0.03)) if a == voll[0] else ((a, z0 + 0.03), (c, z1 - 0.03)))
                else:
                    ri.append((a, c, zm))
            b.fachwerk(0, l, z0, z1, voll, ri, sb, breit, 0.016, fuell, farbe, fe, holzfarbe=holzfarbe)
            for a, c, u, o in fe:
                b.fenster((a + c) / 2, u, c - a, o - u, bild, 0.02, rahmen=0.018, laden=laden if i != 2 else None, kasten=kasten if i == 0 else None)
            if balkenkopf:
                for x in np.arange(0.06, l, 0.135):
                    b.balken((x, 0.10, z0 - 0.018), (x, -0.014, z0 - 0.018), 0.034, 0.036, 0.95 * np.asarray(holzfarbe))


def fachwerkgiebel(b, R, seite, z, zf, fuell='putz', farbe=KALK, holzfarbe=1.0, muster='bund', fenster=None, kappe=1.0):
    """Giebeldreieck mit Balken. zf = Firsthöhe des Dachs. fenster = (Breite, Höhe). kappe < 1: nur der untere Teil steht (Krüppelwalm darüber)."""
    p, q = ring(b, *R)[seite]
    with b.seite(p, q) as l:
        h = zf - z - 0.03
        if kappe < 1:
            t = np.linspace(0, kappe, 4)
            P = np.stack([np.stack([np.linspace(l / 2 * a, l - l / 2 * a, 5), np.zeros(5), np.full(5, z + h * a)], -1) for a in t])
            b.gitter(P, P[..., 0] + 0.3, (t * h / b.bild.hoehe(fuell))[:, None], fuell, farbe, normal=(0, -1, 0))
        else:
            b.giebel(0, l, z, h, fuell, farbe)
        m = l / 2
        hoch = lambda x: z + h * (1 - abs(x - m) / m)  # noqa: E731
        weit = lambda zz: m * (1 - (zz - z) / h)  # noqa: E731
        lagen = [z + h * min(0.40, kappe - .03), z + h * 0.70]
        for zz in lagen[:2 if kappe == 1 else 1]:
            b.holz((m - weit(zz), zz), (m + weit(zz), zz), 0.042, 0.016, 0, holzfarbe)
        for s in (-1, 1):
            b.holz((m + s * 0.115, z), (m + s * 0.115, min(hoch(m + 0.115) - 0.03, z + h * kappe)), 0.040, 0.015, 0, holzfarbe)
            if muster == 'bund':
                b.holz((m + s * weit(lagen[0]) * 0.98, z + 0.02), (m + s * 0.13, lagen[0]), 0.034, 0.013, 0, holzfarbe)
            else:       # Rauten
                x0, x1 = m + s * 0.135, m + s * weit(lagen[0])
                b.holz((x0, z + 0.03), (x1, lagen[0] - 0.02), 0.032, 0.013, 0, holzfarbe)
                b.holz((x1, z + 0.03), (x0, lagen[0] - 0.02), 0.032, 0.012, 0, holzfarbe)
            b.holz((m + s * (m - 0.01), z), (m + s * (m - 0.01) * (1 - kappe) + s * 0.01 * kappe, z + (h - 0.005) * kappe), 0.05, 0.020, 0, holzfarbe)
        if kappe == 1:
            b.holz((m, lagen[1]), (m, z + h - 0.03), 0.036, 0.014, 0, holzfarbe)
        if fenster:
            b.fenster(m, z + 0.05, *fenster, 0, rahmen=0.018, bank='balken')


def busch_kugel(b, x, y, z, r, n=22):
    """Geschnittener Buchs: Kugel aus vielen kleinen Laubpolstern."""
    b.kugel((x, y, z), r * 0.88, 'laub', 0.5, 8, 5)
    for i in range(n):
        h = 1 - 2 * (i + 0.5) / n
        a, q = i * 2.399963, np.sqrt(1 - h * h)
        b.kugel((x + np.cos(a) * q * r * .78, y + np.sin(a) * q * r * .78, z + h * r * .78), r * b.r.uniform(0.30, 0.40), 'laub', b.r.uniform(0.62, 1.0), 6, 3, unruhe=0.14)


def hecke(b, x0, x1, y0, y1, z, h):
    """Geschnittene Hecke: belaubter Block mit weichen Kanten."""
    for (p, q) in ring(b, x0, x1, y0, y1):
        with b.seite(p, q) as l:
            b.wand(0, l, z - 0.02, z + h, 'laub', 0.80, raster=0.08, welle=0.006)
    for i in range(int((x1 - x0) / 0.09) + 1):
        x = min(x0 + i * 0.09, x1)
        x_ = min(x + 0.09, x1)
        if x_ - x > 0.005:
            b.viereck((x, y0, z + h), (x_, y0, z + h), (x_, y1, z + h), (x, y1, z + h), 'laub', (x, x_), (0.02, 0.98), 1.0)
    for i in range(int((x1 - x0) / 0.050)):
        x = x0 + 0.050 * (i + 0.5)
        y = (y0 + 0.012, y1 - 0.012, (y0 + y1) / 2)[i % 3]
        b.kugel((x, y, z + h - 0.006 + b.r.uniform(-.006, .008)), b.r.uniform(0.024, 0.034), 'laub', b.r.uniform(0.8, 1.05), 6, 3, (1.2, 0.9, 0.8), 0.15)


def rundmauer(b, x, y, z0, z1, r0, r1, streifen='backstein', farbe=1.0, seiten=14):
    """Runder Schlot oder Turm: das Mauerbild wiederholt sich nach oben, nichts wird gestreckt. Oben rußig, wenn farbe eine Funktion von 0 … 1 ist."""
    h = b.bild.hoehe(streifen)
    um = max(1, round(2 * np.pi * r0 / 0.25)) * 0.25
    w = np.linspace(0, 2 * np.pi, seiten + 1)
    z = z0
    while z < z1 - 1e-4:
        o = min(z + h, z1)
        Z = V3([z, o])
        R = r0 + (r1 - r0) * (Z - z0) / (z1 - z0)
        P = np.stack([x + R[:, None] * np.cos(w), y + R[:, None] * np.sin(w), Z[:, None] * np.ones_like(w)], -1)
        c = V3([farbe((q - z0) / (z1 - z0)) for q in Z])[:, None] * np.ones_like(w) if callable(farbe) else farbe
        b.gitter(P, (w / (2 * np.pi) * um)[None], (Z[:, None] - z) / h, streifen, c, normal=np.broadcast_to(np.c_[np.cos(w), np.sin(w), w * 0 + (r0 - r1) / (z1 - z0)], P.shape))
        z = o


def ausleger(b, x, y, z, winkel=0.0, lang=0.24):
    """Eiserner Arm für das Zunftzeichen, steht aus der Wand (nach −y)."""
    with b.an(x, y, z, winkel):
        b.rohr([(0, 0, 0), (0, -lang, 0)], 0.007, 'eisen', 5, 1, 1.2, v=(.2, .8), deckel=False)
        b.rohr([(0, 0, -0.11), (0, -lang * 0.40, -0.075), (0, -lang * 0.72, -0.005)], 0.005, 'eisen', 5, 4, 1.2, v=(.2, .8), deckel=False)
        w = np.linspace(0, 4.4, 9)
        b.rohr(np.c_[w * 0, -lang - 0.018 * np.sin(w), 0.018 - 0.018 * np.cos(w)], 0.0045, 'eisen', 4, 8, 1.2, v=(.2, .8), deckel=False)


def tisch(b, x, y, l=0.36, t=0.18, h=0.20, winkel=0.0, farbe=1.35):
    with b.an(x, y, 0, winkel):
        for i in range(3):
            yy = -t / 2 + t * (i + 0.5) / 3
            b.brettle((-l / 2, yy, h), (l / 2, yy, h), t / 3 * 0.97, 0.020, farbe=farbe)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.balken((sx * (l / 2 - 0.03), sy * (t / 2 - 0.025), 0), (sx * (l / 2 - 0.03), sy * (t / 2 - 0.025), h - 0.02), 0.024, farbe=farbe)
            b.balken((sx * (l / 2 - 0.03), -t / 2 + .02, 0.06), (sx * (l / 2 - 0.03), t / 2 - .02, 0.06), 0.018, farbe=farbe)


# ---------------------------------------------------------------------------------------------------- Werkzeug
def amboss(b, x, y, winkel=0.0, m=1.0, klotz=0.15):
    """Amboss mit Horn auf einem beschlagenen Eichenklotz."""
    with b.an(x, y, 0, winkel, mass=m):
        b.stamm((0, 0, -0.04), (0, 0, klotz), 0.105, 1.0, 12, duenn=0.97, enden=(False, True))
        b.dreh((0, 0, klotz - 0.05), [(0.107, 0), (0.107, 0.022)], 'eisen', 12, 1.3, v=(.3, .6))
        # Fuß, Taille, Bahn: Querschnitte von unten nach oben
        lag = [(0.082, 0.058, 0), (0.080, 0.054, 0.018), (0.050, 0.030, 0.036), (0.048, 0.028, 0.062), (0.085, 0.036, 0.086), (0.088, 0.037, 0.114)]
        K = V3([[(-a, -t, h), (a, -t, h), (a, t, h), (-a, t, h), (-a, -t, h)] for a, t, h in lag]) + [0, 0, klotz]
        for i in range(4):
            n = [(0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)][i]
            b.gitter(K[:, i:i + 2], V3([[0.1, 0.3]]), np.linspace(.1, .9, len(lag))[:, None], 'glatt', metallton(GUSS * 1.5, V3([-.2, .5, .3, .1, -.5, .1]), 0.75)[:, None], normal=n)
        b.viereck(K[-1, 0], K[-1, 1], K[-1, 2], K[-1, 3], 'glatt', (0, .2), (.2, .7), STAHL * 0.95)
        h = klotz
        P = [V3([0.085 + 0.115 * s, 0, h + 0.098 + 0.012 * s * s]) for s in np.linspace(0, 1, 5)]
        b.rohr(P, (0.030, 0.027, 0.021, 0.012, 0.002), 'glatt', 8, 6, STAHL * 0.62, v=(.2, .8), deckel=False)
        b.quader(-0.135, -0.026, h + 0.086, 0.05, 0.052, 0.027, 'glatt', GUSS * 1.8, fase=0.004)


def hammer(b, p, q, kopf=0.075, farbe=1.9, dick=0.012):
    """Hammer: Stiel p → q, Kopf bei q."""
    p, q = V3(p, float), V3(q, float)
    b.rohr([p, q], dick * 0.62, 'balken', 5, 1, farbe, v=(.1, .4))
    t = einheit(q - p)
    s = einheit(np.cross(t, [0.2, 0.3, 1.0] if abs(t[2]) < .9 else [0.3, 1, 0]))
    b.balken(q - s * kopf / 2, q + s * kopf / 2, dick * 2.6, dick * 2.6, STAHL * 0.6, hoch=t, streifen='glatt', enden=False)
    for e in (-1, 1):
        b.scheibe(q + s * e * kopf / 2, dick * 1.45, STAHL * 0.75, 'glatt', 6, s * e)


def zange(b, x, z, lang=0.17, y=-0.012, winkel=0):
    with b.an(x, y, z, 0, neig=winkel):
        for s in (-1, 1):
            b.rohr([(s * 0.022, 0, -lang), (s * 0.012, 0, -lang * 0.55), (0, 0, -0.045), (-s * 0.018, 0, -0.022), (-s * 0.006, 0, 0.004)], 0.0048, 'eisen', 5, 7, 1.5, v=(.2, .8), deckel=False)


def saege(b, x, z, lang=0.26, y=-0.012, winkel=0):
    """Handsäge an der Wand: gezahntes Blatt, Holzgriff."""
    with b.an(x, y, z, 0, neig=winkel):
        n = 12
        un = [(lang * i / n, -0.052 + 0.024 * i / n - (0.008 if i % 2 else 0)) for i in range(n + 1)]
        b.umriss(un + [(lang, 0.0), (0, 0.0)], 0.004, 'glatt', STAHL * 0.85)
        b.umriss([(-0.055, -0.045), (0.012, -0.055), (0.018, 0.005), (-0.02, 0.015), (-0.06, -0.005)], 0.013, 'balken', 1.9)


def schaufel(b, p, q, art='schaufel'):
    """Stiel p (unten) → q (Blatt oben): Schaufel, Hacke oder Rechen."""
    p, q = V3(p, float), V3(q, float)
    t = einheit(q - p)
    b.rohr([p, q], 0.0075, 'balken', 5, 1, 2.0, v=(.1, .4))
    w = np.degrees(np.arctan2(t[0], t[2]))
    if art == 'schaufel':
        with b.an(*q, 0, neig=w):
            b.umriss([(-0.036, 0.0), (-0.016, -0.018), (0.016, -0.018), (0.036, 0.0), (0.036, 0.065), (0.0, 0.10), (-0.036, 0.065)], 0.005, 'glatt', STAHL * 0.8)
    elif art == 'rechen':
        with b.an(*q, 0, neig=w):
            b.balken((-0.07, 0, 0), (0.07, 0, 0), 0.016, farbe=1.8)
            for x in np.linspace(-0.062, 0.062, 6):
                b.rohr([(x, 0, 0), (x, -0.035, 0.0)], 0.0035, 'glatt', 4, 1, STAHL * 0.7, deckel=False, v=(.2, .8))
    else:
        s = V3([0.35, -0.93, 0])
        b.rohr([q - s * 0.085 - t * 0.022, q, q + s * 0.085 - t * 0.022], (0.003, 0.011, 0.003), 'glatt', 5, 4, STAHL * 0.75, v=(.2, .8), deckel=False)


def schwert(b, p, q, breit=0.024, flach=(0, 1, 0), griff=MESSING, leder='#5a3a26'):
    """Schwert vom Knauf p zur Spitze q; flach = Richtung, in die die Breitseite zeigt."""
    p, q = V3(p, float), V3(q, float)
    l = np.linalg.norm(q - p)
    t = einheit(q - p)
    n = V3(flach, float); n = einheit(n - t * (n @ t))
    s = np.cross(t, n)
    g = 0.24 * l if l < .5 else 0.12
    k = p + t * g
    w = breit / 2
    for e in (-1, 1):
        for a, hell in ((-1, 0.62), (1, 1.0)):
            K = V3([[k + s * a * w, k + n * e * w * 0.28], [k + t * (l - g) * 0.86 + s * a * w * 0.82, k + t * (l - g) * 0.86 + n * e * w * 0.22], [q, q]])
            b.gitter(K, V3([[.1, .2]]), V3([[.1], [.7], [.9]]), 'glatt', np.minimum(STAHL * hell, 1), normal=n * e + s * a * 0.5)
    b.balken(k - s * breit * 1.9, k + s * breit * 1.9, breit * 0.42, breit * 0.5, np.minimum(griff * 1.1, 1), hoch=t, streifen='glatt', enden=False)
    b.rohr([p + t * 0.012, k], breit * 0.24, 'glatt', 6, 1, ton(leder), v=(.1, .8), deckel=False)
    b.kugel(p + t * 0.006, breit * 0.44, 'glatt', griff, 7, 4)


def rundschild(b, x, y, z, r, winkel, neig, farben, kreuz=True):
    """Runder Holzschild mit Eisenrand, Buckel und zweifarbiger Bemalung (nach −y)."""
    with b.an(x, y, z, winkel, kipp=neig):
        n = 16
        w = np.linspace(0, 2 * np.pi, n + 1)
        R = V3([0.0, 0.3, 0.75, 0.94]) * r
        tief = V3([0.030, 0.028, 0.016, 0.004]) * r / 0.12
        P = np.stack([np.outer(R, np.cos(w)), -np.repeat(tief[:, None], n + 1, 1), np.outer(R, np.sin(w))], -1)
        for i in range(n):
            f = farben[(i // (n // 4)) % 2 if kreuz else 0]
            b.gitter(P[:, i:i + 2], P[:, i:i + 2, 0] + 0.5, np.clip(0.5 + P[:, i:i + 2, 2] / 0.3, 0.02, 0.98), 'bretter', np.asarray(f) * 1.15, normal=(0, -1, 0))
        ra = V3([(r * 0.92, -0.010), (r * 1.0, -0.012), (r * 1.02, -0.002), (r * 1.0, 0.008)])
        P = np.stack([np.outer(ra[:, 0], np.cos(w)), np.repeat(ra[:, 1:], n + 1, 1), np.outer(ra[:, 0], np.sin(w))], -1)
        b.gitter(P, (w * r)[None], np.linspace(.2, .8, 4)[:, None], 'glatt', STAHL * 0.55, normal=np.stack([np.cos(w) * .4, w * 0 - 1, np.sin(w) * .4], -1)[None])
        with b.an(0, -tief[0] + 0.002, 0, kipp=90):
            b.blank((0, 0, 0), [(r * 0.27, 0), (r * 0.26, 0.01), (r * 0.18, 0.024), (0.001, 0.032)], STAHL * 0.9, 10)
        b.scheibe((0, 0.004, 0), r * 0.98, 0.6, 'bretter', n, (0, 1, 0))


def muskete(b, p, q, dick=0.012, farbe=1.0, oben=(0, 0, 1)):
    """Steinschlossmuskete: Kolben bei p, Mündung bei q."""
    p, q = V3(p, float), V3(q, float)
    l = np.linalg.norm(q - p)
    t = einheit(q - p)
    h = V3(oben, float); h = einheit(h - t * (h @ t))
    c = np.asarray(farbe) * ton('#8a5430') * 1.5
    # Schaft und Kolben aus Querschnitten (Lage längs, Mitte tiefer, Höhe, Dicke)
    q_ = [(0.0, -2.6, 4.6, 1.5), (0.08, -2.1, 4.0, 1.7), (0.17, -1.4, 2.4, 1.4), (0.23, -0.9, 1.7, 1.2), (0.30, -0.5, 2.0, 1.5), (0.45, -0.5, 1.7, 1.3), (0.82, -0.35, 1.2, 1.0)]
    s = np.cross(t, h)
    w = np.linspace(0, 2 * np.pi, 9)
    P = V3([p + t * l * a + h * dick * m + dick * (np.outer(np.cos(w), s) * d + np.outer(np.sin(w), h) * hh) * 0.62 for a, m, hh, d in q_])
    b.gitter(P, V3([[a * l] for a, *_ in q_]) + b.r.uniform(0, 2), (0.1 + 0.35 * np.abs(np.linspace(-1, 1, 9)))[None], 'bretter', c * 1.4, um=True)
    b.scheibe(p + h * dick * -2.6, dick * 2.2, STAHL * 0.6, 'glatt', 8, -t)
    b.rohr([p + t * l * 0.27 + h * dick * 0.55, q + h * dick * 0.35], (dick * 0.62, dick * 0.46), 'glatt', 7, 2, STAHL * 0.62, v=(.2, .8), deckel=False)
    b.scheibe(q + h * dick * 0.35, dick * 0.44, 0.03, 'glatt', 7, t)
    for a in (0.55, 0.76):
        m = p + t * l * a
        b.rohr([m, m + t * dick * 0.9], dick * 0.95, 'glatt', 7, 1, MESSING, v=(.2, .8), deckel=False)
    # Schloss: Platte, Hahn, Abzugbügel
    m = p + t * l * 0.27 + s * dick * 0.95
    b.balken(m - t * dick * 2.2, m + t * dick * 2.2, dick * 1.1, dick * 0.4, STAHL * 0.8, hoch=s, streifen='glatt', enden=False)
    b.rohr([m - t * dick * 0.5, m - t * dick * 1.3 + h * dick * 1.6, m - t * dick * 0.3 + h * dick * 2.3], dick * 0.28, 'glatt', 4, 3, STAHL * 0.7, v=(.2, .8), deckel=False)
    m = p + t * l * 0.245 - h * dick * 1.4
    b.rohr([m - t * dick * 1.8, m - h * dick * 1.3, m + t * dick * 1.8], dick * 0.22, 'glatt', 4, 4, MESSING, v=(.2, .8), deckel=False)


def lauf(b, p, q, r=0.010, farbe=0.7):
    b.rohr([p, q], (r, r * 0.8), 'glatt', 7, 1, STAHL * farbe, v=(.2, .8), deckel=False)
    d = einheit(V3(q, float) - V3(p, float))
    for e, n, rr in ((p, -d, r), (q, d, r * .8)):
        b.scheibe(e, rr, STAHL * farbe * 0.8, 'glatt', 7, n); b.scheibe(V3(e) + n * 0.0008, rr * 0.45, 0.02, 'glatt', 5, n)


def kohlen(b, x, y, z, r, h, n=26, glut=0.0, gross=0.030, tief=1.0):
    """Kohlehaufen; glut 0 … 1 = Anteil glühender Stücke."""
    b.kugel((x, y, z - 0.004), r * 1.02, 'glatt', GLUT('#c8340a') if glut > .6 else 0.05, 10, 3, (1, tief, h / r * 0.9), 0.06, halb=True)
    for i in range(n):
        a, q = i * 2.399963, np.sqrt((i + 0.3) / n)
        c = 0.045 * b.r.uniform(0.6, 1.5) * np.ones(3)
        if b.r.random() < glut:
            c = GLUT(['#ff7a1c', '#ffb347', '#f2500e', '#ff9a2a'][b.r.integers(0, 4)])
        b.kugel((x + np.cos(a) * q * r, y + np.sin(a) * q * r * tief, z + h * (1 - q * q) * 0.95), gross * b.r.uniform(.6, 1.1), 'glatt', c, 5, 3, (1.1, 0.9, 0.7), 0.22)


def holzstoss(b, x0, x1, y0, y1, lagen=4, d=0.062, z=0.0, farbe=1.0):
    """Gestapelte Scheite, Stirnseiten nach −y."""
    n = max(1, int((x1 - x0) / d))
    for j in range(lagen):
        for i in range(n - (j % 2)):
            x = x0 + (i + 0.5 + 0.5 * (j % 2)) * (x1 - x0) / n
            zz = z + d * 0.48 + j * d * 0.87
            b.stamm((x, y0 + b.r.uniform(-.012, .012), zz), (x, y1, zz), d * b.r.uniform(0.44, 0.52), farbe * b.r.uniform(0.9, 1.2), 7)


def liegefass(b, x, y, z, r=0.085, h=0.21, winkel=0.0, farbe=1.0, zapfen=False):
    """Liegendes Fass, Boden zeigt nach −y (winkel dreht); z = Unterkante."""
    with b.an(x, y, z + r, winkel):
        with b.an(0, h / 2, 0, kipp=90):
            b.fass(0, 0, 0, r, h, farbe=farbe)
        if zapfen:
            b.rohr([(0, -h / 2 + 0.01, -r * 0.45), (0, -h / 2 - 0.035, -r * 0.45)], 0.007, 'balken', 5, 1, 1.8, v=(.1, .5))
            b.rohr([(0, -h / 2 - 0.025, -r * 0.45), (0, -h / 2 - 0.025, -r * 0.45 + 0.028)], 0.004, 'balken', 4, 1, 1.8, v=(.1, .5))


def flasche(b, x, y, z, h=0.08, farbe='#4f5a32', m=1.0):
    r = h * 0.24 * m
    b.blank((x, y, z), [(r * 0.9, 0), (r, h * 0.08), (r, h * 0.50), (r * 0.42, h * 0.68), (r * 0.36, h * 0.95), (r * 0.45, h * 0.97), (r * 0.4, h)], ton(farbe) * 1.1, 8, glanz=0.45)


# ---------------------------------------------------------------------------------------------------- Werkzeugschmiede
def schmiede():
    b = Werk(101)
    boden(b, -0.97, 0.97, -0.97, 0.45, 'schotter', (0.62, 0.58, 0.55), saat=5)
    # ---- Wohnteil links: niedriger Bruchstein, Dach tief heruntergezogen ----
    H = (-0.94, 0.02, 0.06, 0.92)
    zt, zf = 0.50, 1.10
    mauer(b, H, -0.45, zt, {0: [dict(art='tuer', x=0.74, b=0.26, z=0.03, h=0.43, bild=0)],
                            3: [dict(art='fenster', x=0.43, b=0.20, z=0.18, h=0.20, bild=2)], 2: [dict(art='fenster', x=0.5, b=0.20, z=0.18, h=0.20, bild=2)]}, welle=0.008)
    p, q = ring(b, *H)[3]
    with b.seite(p, q) as l:       # Giebel links mit senkrechten Brettern
        b.giebel(0, l, zt, zf - zt - 0.03, 'balken', 0.35, y=0.004)
        b.bretterwand(0, l, zt - 0.01, 0, 0.07, 1.0, oben=lambda x: zt + (zf - zt - 0.035) * (1 - abs(x - l / 2) / (l / 2)))
        b.holz((-0.02, zt), (l + 0.02, zt), 0.055, 0.03)
        b.tuer(l / 2, zt + 0.10, 0.17, 0.22, 1, 0, y=-0.014, pfosten=0.024, stufe=False)
    # ---- Schmiedehalle rechts: offener Giebel nach vorn, Bruchsteinmauer hinten und rechts, Pfosten vorn ----
    sx0, sx1, sy0, sy1 = 0.02, 0.92, -0.26, 0.92
    hz, hf = 0.66, 1.26
    M = (sx0, sx1, sy0, sy1)
    b.quader(sx0, sy0, -0.45, sx1 - sx0, sy1 - sy0, 0.468, 'bruchstein', 0.6)
    pr, qr = (sx1, 0.16), (sx1, sy1)
    for (p, q) in ((pr, qr), ((sx1, sy1), (sx0, sy1))):
        with b.seite(p, q) as l:
            b.wand(0, l, -0.45, hz, 'bruchstein', 0.96, [], welle=0.008)
            b.viereck((l, 0.075, 0), (0, 0.075, 0), (0, 0.075, hz), (l, 0.075, hz), 'bruchstein', (0, l), (0, 1), 0.5, teile=(3, 3))
    b.quader(sx1 - 0.075, 0.155, -0.45, 0.080, 0.02, hz + 0.45, 'quader', 0.9)
    b.quader(sx1 - 0.08, sy0, -0.45, 0.085, 0.42, 0.45 + 0.20, 'bruchstein', 0.95); b.quader(sx1 - 0.095, sy0 - 0.02, 0.20, 0.115, 0.44, 0.035, 'quader', 0.95, fase=0.008)
    b.ecke(sx1, sy1, -0.02, hz, winkel=180)
    # innen links: Hauswand, sichtbar vom Hof
    with b.seite((sx0 - 0.0, sy1), (sx0, sy0 + 0.32)) as l:
        b.viereck((0, 0.0, 0), (l, 0.0, 0), (l, 0.0, hz + 0.2), (0, 0.0, hz + 0.2), 'bruchstein', (0, l), (0, 1), 0.62, teile=(4, 4), beidseitig=True)
    for x, y in ((sx0 + 0.035, sy0 + 0.03), (sx1 - 0.035, sy0 + 0.03)):
        b.quader(x - 0.05, y - 0.05, -0.1, 0.10, 0.10, 0.14 if x < 0.5 else 0.34, 'quader', 0.95, fase=0.01)
        b.balken((x, y, 0.03), (x, y, hz + 0.02), 0.072, farbe=1.15)
    for s, x in ((1, sx0 + 0.035), (-1, sx1 - 0.035)):
        b.balken((x, sy0 + 0.03, hz - 0.20), (x + s * 0.17, sy0 + 0.03, hz), 0.045, farbe=1.1)
    b.balken((sx0 - 0.04, sy0 + 0.03, hz + 0.01), (sx1 + 0.04, sy0 + 0.03, hz + 0.01), 0.075, 0.08, 1.15)
    for x in (sx0 + 0.03, sx1 - 0.03):
        b.balken((x, sy0, hz + 0.01), (x, sy1, hz + 0.01), 0.055, 0.06, 1.0)
    # Hängewerk im Giebel
    m = (sx0 + sx1) / 2
    b.balken((m, sy0 + 0.03, hz), (m, sy0 + 0.03, hf - 0.05), 0.055, farbe=1.15)
    b.balken((m - 0.27, sy0 + 0.03, hz + 0.24), (m + 0.27, sy0 + 0.03, hz + 0.24), 0.045, farbe=1.1)
    for s in (-1, 1):
        b.balken((m + s * 0.02, sy0 + 0.03, hz + 0.06), (m + s * 0.24, sy0 + 0.03, hz + 0.22), 0.036, farbe=1.1)
        b.balken((m + s * 0.45, sy0 + 0.03, hz - 0.02), (m, sy0 + 0.03, hf - 0.085), 0.045, 0.05, 1.1)
    with b.seite((sx1, sy1), (sx0, sy1)) as l:
        b.giebel(0, l, hz, hf - hz - 0.03, 'bruchstein', 0.95)
    # Dächer: graubraune Holzschindeln, moosig
    dach = dict(art='schindel', farbe=(0.98, 0.93, 0.88), breite=0.075, reihe=0.080, moos=0.55, wirr=1.3, durch=0.028)
    steig = (hf - hz) / ((sx1 - sx0) / 2)
    in_halle = lambda x, y, z: x > sx0 - 0.02 and z < hz + (x - sx0) * steig - 0.02  # noqa: E731
    b.satteldach(sx0, sx1, sy0 + 0.02, sy1, hz + 0.035, hf + 0.02, achse='y', ueber=0.08, giebel=0.10, **dach)
    b.satteldach(H[0], sx0 + 0.30, H[2], H[3], zt + 0.03, zf + 0.02, ueber=0.09, ausschnitt=in_halle, ortgang=(1, 0), **dach)
    # ---- Esse: gemauerter Herd mit Haube, mächtiger Kamin aus Bruchstein ----
    ex0, ex1, ey0, ey1 = 0.36, 0.86, 0.02, 0.50
    b.quader(ex0, ey0, 0, ex1 - ex0, ey1 - ey0, 0.20, 'backstein', 0.95); b.quader(ex0 - 0.02, ey0 - 0.02, 0.20, ex1 - ex0 + 0.04, ey1 - ey0 + 0.02, 0.035, 'quader', 0.85, fase=0.006)
    kohlen(b, 0.58, 0.14, 0.235, 0.17, 0.06, 44, 0.85, 0.034, 0.65)
    hu, hv = V3([[ex0 + 0.02, ey0 + 0.10], [ex1 - 0.02, ey0 + 0.10], [ex1 - 0.02, ey1], [ex0 + 0.02, ey1]]), V3([[0.52, 0.22], [0.84, 0.22], [0.84, 0.46], [0.52, 0.46]])
    for i in range(4):
        k = (i + 1) % 4
        b.viereck((*hu[i], 0.54), (*hu[k], 0.54), (*hv[k], 0.92), (*hv[i], 0.92), 'backstein', (0, .5), (0, 1), 0.85, teile=(3, 2))
    b.balken((ex0, ey0 + 0.09, 0.53), (ex1, ey0 + 0.09, 0.53), 0.045, 0.05, 1.1)
    kx, ky = 0.69, 0.36
    for z0, z1, w in ((0.5, 1.02, 0.36), (1.02, 1.34, 0.31), (1.34, 1.58, 0.265)):
        for i, (p, q) in enumerate(ring(b, kx - w / 2, kx + w / 2, ky - w / 2, ky + w / 2)):
            with b.seite(p, q) as l:
                b.wand(0, l, z0, z1, 'bruchstein', 0.98 if z1 < 1.4 else 0.82, raster=0.1, welle=0.008)
        for x, y, g in ((kx - w / 2, ky - w / 2, 0), (kx + w / 2, ky - w / 2, 90), (kx + w / 2, ky + w / 2, 180), (kx - w / 2, ky + w / 2, 270)):
            b.ecke(x, y, z0, z1, 0.065, 0.008, winkel=g)
        b.quader(kx - w / 2 - 0.018, ky - w / 2 - 0.018, z1 - 0.018, w + 0.036, w + 0.036, 0.036, 'quader', 0.92, fase=0.01)
    b.quader(kx - 0.155, ky - 0.155, 1.61, 0.31, 0.31, 0.04, 'quader', 0.9, fase=0.01)
    b.tafel((kx - .09, ky - .09, 1.652), (kx + .09, ky - .09, 1.652), (kx + .09, ky + .09, 1.652), (kx - .09, ky + .09, 1.652), 'glatt', (0, .1), (.4, .6), 0.02)
    b.rauch.append(b.ort(kx, ky, 1.68))
    # Blasebalg an der Esse
    with b.an(0.235, 0.24, 0.27, -90, kipp=0):
        um = [(0.12, -0.012), (0.12, 0.012), (0.03, 0.03), (-0.07, 0.085), (-0.15, 0.085), (-0.17, 0.0), (-0.15, -0.085), (-0.07, -0.085), (0.03, -0.03)]
        for zz, k in ((-0.075, 6), (0.075, -6)):
            with b.an(0, 0, zz, 0, kipp=90, neig=0):
                b.umriss([(-x, z) for x, z in um][::-1], 0.016, 'bretter', 1.3)
        for i in range(5):
            zz = -0.06 + 0.03 * i
            b.dreh((0.085, 0, zz - 0.012), [(0.062, 0), (0.088, 0.013), (0.062, 0.026)], 'glatt', 9, ton('#5b3a26'), v=(.2, .8), oval=1.0)
    # ---- Amboss, Löschtrog, glühendes Eisen ----
    amboss(b, 0.42, -0.52, -20, 1.12)
    b.rohr([(0.28, -0.46, 0.302), (0.40, -0.52, 0.302)], 0.010, 'eisen', 6, 1, 1.4, v=(.2, .8), deckel=False)
    b.rohr([(0.40, -0.52, 0.302), (0.47, -0.553, 0.302)], 0.0115, 'glatt', 6, 1, GLUT('#ff8a24'), v=(.2, .8))
    hammer(b, (0.50, -0.68, 0.18), (0.43, -0.57, 0.33), 0.085)
    with b.an(0.76, -0.50, 0, 78):       # Trog aus einem halben Baumstamm
        w = np.linspace(np.pi, 2 * np.pi, 9)
        for r, f, st in ((0.095, 1.1, 'rinde'), (0.075, 0.55, 'bretter')):
            P = np.stack([np.stack([np.full(9, x), np.cos(w) * r, 0.125 + np.sin(w) * r], -1) for x in (-0.19, 0.0, 0.19)])
            b.gitter(P, V3([[0], [.19], [.38]]), np.linspace(.1, .9, 9)[None], st, f, normal=np.stack([w * 0, np.cos(w), np.sin(w)], -1)[None] * (1 if r > .09 else -1))
        for s in (-1, 1):
            b.scheibe((s * 0.19, 0, 0.115), 0.085, 1.0, 'stirn', 10, (s, 0, 0))
            b.balken((s * 0.12, -0.10, 0.03), (s * 0.12, 0.10, 0.03), 0.04, 0.06, 1.0)
            b.balken((-0.19, s * 0.085, 0.127), (0.19, s * 0.085, 0.127), 0.024, 0.012, 1.4)
        b.viereck((-0.185, -0.07, 0.108), (0.185, -0.07, 0.108), (0.185, 0.07, 0.108), (-0.185, 0.07, 0.108), 'wasser', (0, .4), (.1, .9), 1.0)
    # ---- Werkzeugwand neben der Haustür: fertige Ware an der Bretterwand ----
    with b.seite((H[0], H[2]), (H[1], H[2])) as l:
        for z in (0.20, 0.29, 0.38, 0.46):
            b.balken((0.05, -0.016, z), (0.57, -0.016, z), 0.022, 0.018, 1.4, hoch=(0, 0, 1))
        for x in (0.07, 0.31, 0.55):
            b.balken((x, -0.022, 0.14), (x, -0.022, 0.49), 0.026, 0.014, 1.2, hoch=(0, 1, 0))
        saege(b, 0.13, 0.475, 0.22, -0.036, 0)
        saege(b, 0.13, 0.385, 0.18, -0.036, 0)
        for i, x in enumerate((0.40, 0.45, 0.50)):
            with b.an(x, -0.04, 0.455, 0):
                hammer(b, (0, 0, -0.14), (0, 0, 0), 0.055 + 0.01 * (i % 2), dick=0.010)
        zange(b, 0.36, 0.45, 0.15, -0.036); zange(b, 0.12, 0.30, 0.15, -0.036)
        for x in (0.19, 0.245, 0.30):       # Hufeisen
            w = np.linspace(-2.4, 2.4, 9)
            b.rohr(np.c_[x + 0.021 * np.sin(w), np.full(9, -0.036), 0.265 + 0.025 * np.cos(w)], 0.0055, 'glatt', 5, 8, STAHL * 0.55, v=(.2, .8), deckel=False)
    # Verkaufsbank mit Beilen und Hämmern, Fass voller Schaufeln und Rechen
    tisch(b, -0.66, -0.22, 0.46, 0.20, 0.19)
    for i, x in enumerate((-0.82, -0.73, -0.64)):
        b.rohr([(x, -0.29, 0.20), (x + 0.03, -0.14, 0.20)], 0.007, 'balken', 5, 1, 2.0, v=(.1, .4))
        with b.an(x + 0.028, -0.15, 0.202, 78, kipp=90):
            b.umriss([(-0.012, -0.016), (0.045, -0.032), (0.052, 0.0), (0.045, 0.032), (-0.012, 0.016)], 0.012, 'glatt', STAHL * 0.8)
    b.kiste(-0.50, -0.22, 0.19, 0.13, 0.12, 0.05, 10, offen=True)
    b.haufen(-0.50, -0.22, 0.215, 0.045, 0.012, 14, 'glatt', [STAHL * .6, STAHL * .8], 0.012)
    b.fass(-0.88, -0.48, 0, 0.095, 0.20, offen=True)
    for i, (dx, dy, a) in enumerate(((-0.10, 0.02, 'schaufel'), (0.10, 0.03, 'schaufel'), (0.03, -0.07, 'rechen'), (-0.02, 0.10, 'hacke'), (0.13, -0.05, 'hacke'))):
        schaufel(b, (-0.88 - dx * 0.2, -0.48 - dy * 0.2, 0.05), (-0.88 + dx, -0.48 + dy, 0.45 + 0.03 * (i % 3)), a)
    # Kohlenverschlag vorn links, Eisenstangen, Wagenrad mit Reifen
    for (x0, y0), (x1, y1) in (((-0.92, -0.66), (-0.92, -0.95)), ((-0.92, -0.66), (-0.52, -0.66)), ((-0.52, -0.66), (-0.52, -0.92))):
        for z in (0.05, 0.115, 0.18):
            b.brettle((x0, y0, z), (x1, y1, z), 0.060, 0.014, einheit([y0 - y1, x1 - x0, 0]), 0.95)
        b.balken((x0, y0, -0.1), (x0, y0, 0.24), 0.034); b.balken((x1, y1, -0.1), (x1, y1, 0.22), 0.034)
    kohlen(b, -0.72, -0.80, 0, 0.16, 0.14, 46, 0, 0.034, 0.75)
    for i in range(7):
        y = -0.93 + i * 0.022 + (i % 2) * .004
        b.balken((-0.38, y, 0.045 + (i % 2) * 0.016), (0.20, y + b.r.uniform(-.01, .01), 0.045 + (i % 2) * 0.016), 0.016, 0.012, 1.5, streifen='eisen')
    for x in (-0.30, 0.10):
        b.balken((x, -0.96, 0.018), (x, -0.76, 0.018), 0.035, 0.036)
    with b.an(-0.20, -0.62, 0.065, 0, kipp=-78):
        b.rad(0, 0, 0, 0.15, 'y', 0.026, 10, 1.25)
    # Zunftzeichen: Hammer und Zange groß am Giebelbalken
    with b.an(m, sy0 - 0.03, hz + 0.12, 0):
        b.umriss([(-0.115, -0.115), (0.115, -0.115), (0.135, 0.0), (0.115, 0.115), (-0.115, 0.115), (-0.135, 0.0)][::1], 0.020, 'balken', 1.7)
        for s in (-1, 1):
            hammer(b, (-s * 0.07, -0.022, -0.085), (s * 0.055, -0.022, 0.06), 0.075, 2.2, 0.013)
    b.wimpelmast(H[0] - 0.0, (H[2] + H[3]) / 2, zf - 0.05, zf + 0.24, 0.007)
    return b


MODELLE['schmiede'] = schmiede


# ---------------------------------------------------------------------------------------------------- Schwertschmiede
def schwertschmiede():
    b = Werk(113)
    boden(b, -0.97, 0.97, -0.97, 0.30, 'schotter', (0.78, 0.72, 0.66), saat=9)
    # ---- Haupthaus: Giebel zur Straße, unten Backstein mit Rundbogentor, oben Fachwerk mit Backsteinfüllung ----
    H = (-0.42, 0.46, -0.16, 0.92)
    h1, h2, hf = 0.56, 0.90, 1.56
    mauer(b, H, -0.45, 0.12, {0: [dict(art='loch', x=0.44, b=0.38, z=0.03, h=0.09)]}, ecken=False)
    mauer(b, H, 0.12, h1, {0: [dict(art='bogen', x=0.44, b=0.38, z=0.12, h=0.38, stich=0.17, bild=1, bank=None)],
                           1: [dict(art='bogen', x=0.30, b=0.18, z=0.2, h=0.25)], 2: [dict(art='fenster', x=0.26, b=0.18, z=0.2, h=0.2), dict(art='fenster', x=0.62, b=0.18, z=0.2, h=0.2)]}, 'backstein', 1.0, laibung='backstein')
    with b.seite((H[0], H[2]), (H[1], H[2])):      # zweiflügliges Tor im Bogen
        b.viereck((0.25, 0.030, 0.03), (0.63, 0.030, 0.03), (0.63, 0.030, 0.5), (0.25, 0.030, 0.5), 'balken', (0, .4), (.1, .9), 0.25)
        b.tuer(0.44, 0.03, 0.37, 0.33, 2, 0.022, pfosten=0, sturz=False)
        b.fenster(0.44, 0.36, 0.38, 0.14, 1, 0.020, rahmen=0, bank=None)
        b.balken((0.25, 0.012, 0.36), (0.63, 0.012, 0.36), 0.03, 0.028, 1.2, enden=False)
    v = 0.03
    G = (H[0] - v, H[1] + v, H[2] - v * 1.4, H[3] + v)
    fachwerkstock(b, G, h1, h2, {0: [(0.27, 0.15, 0.18, 0.10), (0.67, 0.15, 0.18, 0.10)], 2: [(0.47, 0.15, 0.18, 0.10)], 1: [(0.35, 0.15, 0.18, 0.10), (0.80, 0.15, 0.18, 0.10)], 3: [(0.35, 0.15, 0.18, 0.10), (0.80, 0.15, 0.18, 0.10)]},
                  fuell='backstein', farbe=(0.98, 0.92, 0.88), holzfarbe=0.85, streben='fuss', bild=1)
    for i in (0, 2):
        fachwerkgiebel(b, G, i, h2, hf, 'backstein', (0.98, 0.92, 0.88), 0.85, 'raute', (0.12, 0.13) if i == 2 else None)
    dach = dict(art='ziegel', farbe=(0.42, 0.50, 0.62), moos=0.25)
    b.satteldach(G[0], G[1], G[2], G[3], h2 + 0.035, hf + 0.02, achse='y', ueber=0.07, giebel=0.08, durch=0.012, **dach)
    # ---- Zunftzeichen: zwei gekreuzte Schwerter auf Schild am Giebel ----
    m, gy = (G[0] + G[1]) / 2, G[2]
    rundschild(b, m, gy - 0.045, h2 + 0.255, 0.115, 0, 0, (ton('#cdbb8f'), ton('#5f6b46')))
    for s in (-1, 1):
        schwert(b, (m - s * 0.155, gy - 0.085 - 0.008 * s, h2 + 0.065), (m + s * 0.165, gy - 0.085 - 0.008 * s, h2 + 0.475), 0.034)
    # ---- Schmiedeflügel rechts: Backstein, Pultdach, offene Front mit glühender Esse, zwei runde Schlote ----
    x0, x1, y0, y1 = H[1] + 0.02, 0.94, 0.06, 0.88
    b.quader(x0, y0, -0.45, x1 - x0, y1 - y0, 0.47, 'bruchstein', 0.7)
    for (p, q), zo in ((((x1, y0 + 0.02), (x1, y1)), 0.52), (((x1, y1), (x0, y1)), 0.60)):
        with b.seite(p, q) as l:
            b.wand(0, l, -0.45, zo, 'backstein', 0.97, [], welle=0.004)
            b.viereck((l, 0.07, 0), (0, 0.07, 0), (0, 0.07, zo), (l, 0.07, zo), 'backstein', (0, l), (0, 1), 0.5, teile=(3, 3))
    with b.seite((x1, y1), (x0, y1)) as l:
        P = np.stack([np.stack([V3([x, 0, 0.52]) for x in np.linspace(0, l, 4)]), np.stack([V3([x, 0, 0.52 + 0.24 * x / l]) for x in np.linspace(0, l, 4)])])
        b.gitter(P, np.linspace(0, l, 4)[None], V3([[0.0] * 4, np.linspace(0, .9, 4)]), 'backstein', 0.97, normal=(0, -1, 0))
    b.quader(x1 - 0.085, y0 - 0.02, -0.45, 0.095, 0.10, 0.45 + 0.53, 'backstein', 1.0)
    b.balken((x0 - 0.01, y0 + 0.02, 0.545), (x1 + 0.03, y0 + 0.02, 0.545), 0.06, 0.07, 1.1)
    b.balken((x0 + 0.03, y0 + 0.02, 0.0), (x0 + 0.03, y0 + 0.02, 0.70), 0.05, farbe=1.0)
    b.quader(x0 + 0.05, y0 + 0.20, 0, x1 - x0 - 0.12, 0.34, 0.20, 'backstein', 0.9)
    b.quader(x0 + 0.04, y0 + 0.18, 0.20, x1 - x0 - 0.10, 0.36, 0.028, 'quader', 0.8, fase=0.005)
    kohlen(b, (x0 + x1) / 2 - 0.02, y0 + 0.30, 0.225, 0.13, 0.05, 34, 0.9, 0.030, 0.7)
    with b.an(0, 0, 0, 90):
        b.pultdach(y0 - 0.04, y1 + 0.02, -(x0 - 0.03), -(x1 + 0.06), 0.80, 0.555, moos=0.3, art='ziegel', farbe=dach['farbe'])
    for x, y, z1, r in ((0.80, 0.52, 1.42, 0.085), (0.62, 0.66, 1.30, 0.075)):
        b.quader(x - r * 1.25, y - r * 1.25, 0.5, r * 2.5, r * 2.5, 0.32, 'backstein', 0.95)
        rundmauer(b, x, y, 0.82, z1 - 0.06, r * 1.04, r * 0.92, 'backstein')
        b.dreh((x, y, 0.82), [(r * 1.24, 0), (r * 1.24, 0.02), (r * 1.04, 0.05)], 'backstein', 14, 0.9, v=(0.1, 0.5))
        b.dreh((x, y, z1 - 0.08), [(r * 0.94, 0), (r * 1.18, 0.02), (r * 1.20, 0.05), (r * 1.08, 0.065), (r * 0.78, 0.07), (r * 0.7, 0.0)], 'backstein', 14, 0.62, v=(0.1, 0.5))
        b.scheibe((x, y, z1 - 0.045), r * 0.78, 0.02)
        b.rauch.append(b.ort(x, y, z1 + 0.02))
    # ---- Schleifstein links unter kleinem Dach: großes Rad im Trog, Kurbel, Wasserrinne ----
    gx, gy2 = -0.72, 0.18
    for x in (gx - 0.20, gx + 0.20):
        for y in (gy2 - 0.26, gy2 + 0.30):
            b.balken((x, y, -0.15), (x, y, 0.60 if x > gx else 0.52), 0.04, farbe=1.1)
        b.balken((x, gy2 - 0.32, 0.60 if x > gx else 0.52), (x, gy2 + 0.36, 0.60 if x > gx else 0.52), 0.042, farbe=1.1)
    with b.an(0, 0, 0, -90):
        b.pultdach(-(gy2 + 0.40), -(gy2 - 0.38), gx + 0.27, gx - 0.25, 0.68, 0.545, moos=0.35, art='ziegel', farbe=dach['farbe'])
    for s in (-1, 1):
        b.balken((gx + s * 0.075, gy2 - 0.24, 0.20), (gx + s * 0.075, gy2 + 0.24, 0.20), 0.035, 0.05, 1.4)
        for y in (-0.20, 0.20):
            b.balken((gx + s * 0.075, gy2 + y, 0), (gx + s * 0.075, gy2 + y, 0.2), 0.034, farbe=1.4)
    SX, SY = gx, -0.44        # Der große Schleifstein steht davor im Hof
    for s in (-1, 1):
        b.balken((SX + s * 0.085, SY - 0.24, 0.17), (SX + s * 0.085, SY + 0.26, 0.17), 0.034, 0.045, 1.45)
        for y in (-0.20, 0.22):
            b.balken((SX + s * 0.10, SY + y * 1.15, 0), (SX + s * 0.080, SY + y, 0.17), 0.032, farbe=1.4)
    b.quader(SX - 0.055, SY - 0.20, 0.03, 0.11, 0.40, 0.10, 'bretter', 1.0); b.viereck((SX - .045, SY - .19, .125), (SX + .045, SY - .19, .125), (SX + .045, SY + .19, .125), (SX - .045, SY + .19, .125), 'wasser', (0, .1), (.1, .9))
    with b.an(SX, SY, 0.20, 90, kipp=90):
        n = 24
        w = np.linspace(0, 2 * np.pi, n + 1)
        for r_, z0, z1 in ((0.17, -0.032, 0.032),):
            P = np.stack([np.c_[np.cos(w) * r_, np.sin(w) * r_, w * 0 + z0], np.c_[np.cos(w) * r_, np.sin(w) * r_, w * 0 + z1]])
            b.gitter(P, (w * r_)[None], V3([[.2], [.45]]), 'werkstein', (1.0, 0.93, 0.80), normal=np.broadcast_to(np.c_[np.cos(w), np.sin(w), w * 0], P.shape))
            for s in (-1, 1):
                b.scheibe((0, 0, s * 0.032), r_, (0.92, 0.85, 0.72), 'werkstein', n, (0, 0, s))
                b.quader(-0.028, -0.028, 0.032 if s > 0 else -0.040, 0.056, 0.056, 0.008, 'eisen', 1.2)
        b.rohr([(0, 0, -0.16), (0, 0, 0.13)], 0.010, 'eisen', 6, 1, 1.3, v=(.2, .8), deckel=False)
        b.rohr([(0, 0, -0.16), (0.08, 0.02, -0.16), (0.08, 0.02, -0.22)], 0.008, 'eisen', 5, 2, 1.3, v=(.2, .8), deckel=False)
    schwert(b, (SX - 0.03, SY - 0.42, 0.30), (SX + 0.01, SY + 0.03, 0.392), 0.030, (0, -0.2, 1))
    b.balken((SX - 0.13, SY - 0.34, 0.14), (SX + 0.13, SY - 0.34, 0.14), 0.10, 0.022, 1.4)     # Schleiferbank
    for s in (-1, 1):
        b.balken((SX + s * 0.10, SY - 0.34, 0), (SX + s * 0.10, SY - 0.34, 0.13), 0.024, farbe=1.3)
    # Klingenrohlinge unter dem Schleppdach, in Reihe an die Wand gelehnt
    for i in range(6):
        y = gy2 - 0.18 + i * 0.075
        b.balken((H[0] - 0.12, y, 0.02), (H[0] - 0.03, y + .01, 0.44), 0.022, 0.007, STAHL * (0.55 + 0.1 * (i % 3)), hoch=(1, 0, 0), streifen='glatt', enden=False)
    # ---- Schwertgestell vor dem Haus ----
    gx0, gx1, y = -0.34, 0.36, -0.50
    for x in (gx0, gx1):
        b.balken((x, y - 0.10, 0), (x, y + 0.03, 0.44), 0.034, farbe=1.35); b.balken((x, y + 0.16, 0), (x, y + 0.03, 0.40), 0.030, farbe=1.3)
    for z, yy in ((0.13, y - 0.062), (0.36, y + 0.006)):
        b.balken((gx0 - 0.04, yy, z), (gx1 + 0.04, yy, z), 0.030, 0.038, 1.45)
    for i, x in enumerate(np.linspace(gx0 + 0.07, gx1 - 0.07, 6)):
        c = (MESSING, STAHL * .7, GOLD, MESSING, STAHL * .7, MESSING)[i]
        schwert(b, (x, y - 0.018, 0.515), (x, y - 0.115, 0.045), 0.036, (0, -1, -0.2), c, ('#5a3a26', '#2f2a26', '#5a3a26')[i % 3])
    # Schilde an der Hauswand, Übungspuppe, Fass mit Spießen
    for x, f in ((H[0] + 0.12, (ton('#cdbb8f'), ton('#6a4a30'))), (H[1] - 0.115, (ton('#5f6b46'), ton('#cdbb8f')))):
        rundschild(b, x, H[2] - 0.028, 0.32, 0.088, 0, -6, f)
    px, py = 0.76, -0.50
    b.balken((px, py, -0.1), (px, py, 0.40), 0.036, farbe=1.2); b.balken((px - 0.12, py, 0.02), (px + 0.12, py, 0.02), 0.04, farbe=1.2); b.balken((px, py - 0.12, 0.02), (px, py + 0.12, 0.02), 0.04, farbe=1.2)
    b.dreh((px, py, 0.17), [(0.045, 0), (0.062, 0.03), (0.055, 0.09), (0.070, 0.16), (0.066, 0.20), (0.030, 0.22)], 'stroh', 11, 1.0, v=(0.0, 1.0), oval=0.8, unruhe=0.04)
    b.rohr([(px - 0.16, py, 0.345), (px + 0.16, py, 0.345)], (0.020, 0.028, 0.030, 0.028, 0.020), 'stroh', 7, 4, 0.95, v=(.1, .9), unruhe=0.05)
    b.blank((px, py, 0.18), [(0.068, 0), (0.064, 0.04), (0.077, 0.115), (0.080, 0.15), (0.060, 0.19), (0.034, 0.20)], STAHL * 0.85, 14, 0.82)   # Brustpanzer
    b.kugel((px, py, 0.425), 0.034, 'stroh', 0.95, 8, 5)
    b.blank((px, py, 0.428), [(0.052, 0), (0.054, 0.004), (0.039, 0.008), (0.037, 0.028), (0.022, 0.046), (0.001, 0.054)], STAHL * 0.9, 12)
    rundschild(b, px - 0.16, py - 0.035, 0.30, 0.078, 0, 0, (ton('#6a4a30'), ton('#cdbb8f')))
    schwert(b, (px + 0.155, py - 0.03, 0.30), (px + 0.19, py - 0.05, 0.60), 0.028, (0, -1, 0))
    b.fass(0.50, -0.26, 0, 0.075, 0.17, offen=True)
    for i, (dx, dy) in enumerate(((-.03, .02), (.03, .03), (0, -.03), (.035, -.02))):
        p, q = V3([0.50 + dx, -0.26 + dy, 0.03]), V3([0.50 + dx * 2.6, -0.26 + dy * 2.6, 0.60 + 0.03 * (i % 2)])
        b.rohr([p, q], 0.0065, 'balken', 5, 1, 1.9, v=(.1, .4), deckel=False)
        t = einheit(q - p)
        for a in (0, np.pi / 2):
            s = V3([np.cos(a), np.sin(a), 0]) * 0.013
            b.gitter(V3([[q - s, q + s], [q + t * 0.03 - s * 1.3, q + t * 0.03 + s * 1.3], [q + t * 0.085, q + t * 0.085]]), V3([[.1, .2]]), V3([[.1], [.4], [.8]]), 'glatt', STAHL, normal=(np.sin(a), -np.cos(a), 0))
            b.gitter(V3([[q + s, q - s], [q + t * 0.03 + s * 1.3, q + t * 0.03 - s * 1.3], [q + t * 0.085, q + t * 0.085]]), V3([[.1, .2]]), V3([[.1], [.4], [.8]]), 'glatt', STAHL * .8, normal=(-np.sin(a), np.cos(a), 0))
    amboss(b, 0.42, -0.80, 12, 0.92)
    b.kiste(-0.20, -0.84, 0, 0.30, 0.15, 0.10, 6, offen=True)
    for i in range(4):
        with b.an(-0.20, -0.84, 0.095 + 0.006 * i, 6 + 4 * (i - 1.5)):
            schwert(b, (-0.19, 0.05 - i * 0.032, 0.0), (0.18, 0.05 - i * 0.032, 0.012), 0.026, (0, 0, 1), MESSING if i % 2 else STAHL * .7)
    b.wimpelmast(m, H[3] + 0.04, hf - 0.05, hf + 0.24, 0.007)
    return b


MODELLE['schwertschmiede'] = schwertschmiede


# ---------------------------------------------------------------------------------------------------- Büchsenmacher
def buechsenmacher():
    b = Werk(127)
    boden(b, -0.97, 0.97, -0.97, 0.20, 'schotter', (1.0, 0.94, 0.82), saat=13)
    # ---- Langes Haus, ockerfarbener Putz, Werksteinsockel, drei große Rundbogenfenster, Krüppelwalm ----
    H = (-0.92, 0.70, 0.10, 0.90)
    zs, zt, zf = 0.14, 0.70, 1.36
    putz = (1.0, 0.80, 0.50)
    tuer = dict(art='loch', x=0.81, b=0.25, z=0.03, h=0.11)
    mauer(b, H, -0.45, zs, {0: [tuer]}, 'quader', 0.95, ecken=False, welle=0)
    F = lambda x, w=0.27: dict(art='bogen', x=x, b=w, z=0.19, h=0.36, stich=0.13, bild=1)  # noqa: E731
    mauer(b, H, zs, zt, {0: [F(0.34, 0.30), dict(art='bogentuer', x=0.81, b=0.25, z=zs, h=0.38, stich=0.11, stufe=False, bild=1), F(1.28, 0.30)],
                         1: [dict(art='bogen', x=0.26, b=0.2, z=0.2, h=0.28), dict(art='bogen', x=0.56, b=0.2, z=0.2, h=0.28)],
                         3: [dict(art='bogen', x=0.26, b=0.2, z=0.2, h=0.28), dict(art='bogen', x=0.56, b=0.2, z=0.2, h=0.28)],
                         2: [dict(art='fenster', x=x, b=0.18, z=0.22, h=0.22) for x in (0.3, 0.8, 1.3)]}, 'putz', putz, laibung='quader', steinfarbe=1.05)
    with b.seite((H[0], H[2]), (H[1], H[2])):
        b.tuer(0.81, 0.03, 0.24, 0.36, 1, 0.030, pfosten=0)
        b.fenster(0.81, 0.39, 0.25, 0.115, 1, 0.028, rahmen=0, bank=None)
    for x, y, w in ((H[0], H[2], 0), (H[1], H[2], 90), (H[1], H[3], 180), (H[0], H[3], 270)):
        b.ecke(x, y, zs, zt, winkel=w, farbe=1.05)
    # Gesims unter der Traufe
    for (p, q) in ring(b, *H):
        with b.seite(p, q) as l:
            b.quader(-0.02, -0.026, zt - 0.035, l + 0.04, 0.03, 0.035, 'quader', 1.0, fase=0.008)
    # Giebel (untere Hälfte steht, oben Walm)
    for i in (1, 3):
        p, q = ring(b, *H)[i]
        with b.seite(p, q) as l:
            h = zf - zt
            t = np.linspace(0, 0.56, 4)
            P = np.stack([np.stack([np.linspace(l / 2 * a, l - l / 2 * a, 5), np.zeros(5), np.full(5, zt + h * a - 0.02)], -1) for a in t])
            b.gitter(P, P[..., 0] + 0.3, (t * h / b.bild.hoehe('putz'))[:, None], 'putz', putz, normal=(0, -1, 0))
            for s in (-1, 1):
                b.fenster(l / 2 + s * 0.11, zt + 0.07, 0.13, 0.17, 0, rahmen=0.018, bank='balken')
            b.holz((l * 0.05, zt + 0.02), (l * 0.95, zt + 0.02), 0.045, 0.016)
    dach = dict(farbe=(0.86, 0.80, 0.66), moos=0.6)
    b.walmdach(*H, zt + 0.02, zf + 0.02, 0.20, 'ziegel', 0.075, krueppel=0.52, **dach)
    # Dachgaube mit rundem Ladeluken-Giebel: zwei Schleppgauben
    st = (zf - zt) / 0.40
    for gx in (-0.55, 0.33):
        z0 = zt + 0.02 + 0.16 * st - 0.02
        with b.an(gx, H[2] + 0.13, 0):
            b.wand(-0.11, 0.11, z0 - 0.02, z0 + 0.17, 'bretter', 1.0, raster=0.3)
            b.fenster(0, z0 + 0.03, 0.15, 0.12, 1, 0, rahmen=0.02, bank='balken')
        for s in (-1, 1):
            x = gx + s * 0.11
            P0, P1, P2 = V3([x, H[2] + 0.13, z0 - 0.02]), V3([x, H[2] + 0.13, z0 + 0.17]), V3([x, H[2] + 0.13 + 0.19 / st + 0.06, z0 + 0.19])
            b.gitter(V3([[P0, P2], [P1, P2]]), V3([[0, .2], [0, .2]]), V3([[.05, .2], [.2, .2]]), 'bretter', 0.9, normal=(s, 0, 0))
        b.pultdach(gx - 0.11, gx + 0.11, H[2] + 0.36, H[2] + 0.08, z0 + 0.245, z0 + 0.165, 'ziegel', 0.035, durch=0, **dach)
    # zwei Backsteinkamine, einer breit mit drei Röhren
    b.schornstein(-0.62, 0.62, 0.95, 1.56, 0.26, 0.16, toepfe=2)
    b.schornstein(0.44, 0.60, 1.0, 1.46, 0.15, 0.15, toepfe=1, rauch=False)
    # ---- Zunftzeichen: große Muskete quer über der Tür ----
    with b.an(H[0] + 0.81, H[2] - 0.125, 0.705):
        for s in (-1, 1):
            b.rohr([(s * 0.16, 0.12, -0.05), (s * 0.16, -0.02, -0.03), (s * 0.16, -0.02, 0.02)], 0.007, 'eisen', 5, 2, 1.1, v=(.2, .8), deckel=False)
        muskete(b, (-0.37, -0.02, 0.0), (0.39, -0.02, 0.035), 0.026, 1.05)
    # ---- Bohrschuppen rechts: Schleppdach, Bohrbank mit Schwungrad, Läufe ----
    x0, x1, y0, y1 = H[1] + 0.02, 0.95, 0.16, 0.86
    for y in (y0 + .02, y1 - .02):
        b.balken((x1 - .02, y, -0.2), (x1 - .02, y, 0.44), 0.042, farbe=1.15)
    b.balken((x1 - .02, y0 - .04, 0.45), (x1 - .02, y1 + .04, 0.45), 0.045, farbe=1.15)
    with b.an(0, 0, 0, 90):
        b.pultdach(y0, y1, -(x0 - 0.02), -(x1 + 0.045), 0.60, 0.465, 'ziegel', durch=0, **dach)
    holzstoss(b, x0 + 0.01, x1 - 0.05, y0 + 0.06, y1 - 0.06, 4, 0.058, 0, 1.15)
    # ---- Bohrbank im Hof: langer Bock, Lauf in der Zange, Schwungrad mit Kurbel ----
    BX, BY = 0.42, -0.24
    for s in (-1, 1):
        b.balken((BX - 0.42, BY + s * 0.05, 0.20), (BX + 0.42, BY + s * 0.05, 0.20), 0.036, 0.045, 1.4)
    for x in (-0.36, 0.0, 0.36):
        for s in (-1, 1):
            b.balken((BX + x, BY + s * 0.10, 0), (BX + x, BY + s * 0.05, 0.19), 0.030, farbe=1.3)
    for x in (-0.22, 0.10):
        b.quader(BX + x - 0.025, BY - 0.045, 0.222, 0.05, 0.09, 0.055, 'balken', 1.7, fase=0.006)
    lauf(b, (BX - 0.33, BY, 0.262), (BX + 0.13, BY, 0.262), 0.018, 0.75)
    b.rohr([(BX + 0.10, BY, 0.262), (BX + 0.44, BY, 0.262)], 0.008, 'glatt', 6, 1, STAHL * 0.9, v=(.2, .8), deckel=False)
    b.rad(BX + 0.42, BY, 0.262, 0.17, 'x', 0.028, 8, 1.35)
    b.rohr([(BX + 0.45, BY, 0.262), (BX + 0.47, BY - 0.05, 0.33), (BX + 0.52, BY - 0.05, 0.33)], 0.008, 'eisen', 5, 2, 1.3, v=(.2, .8), deckel=False)
    # ---- Gewehrständer: sieben Musketen aufrecht, dahinter ein Brett ----
    RX, RY = -0.50, -0.28
    for s in (-1, 1):
        b.balken((RX + s * 0.31, RY - 0.02, 0), (RX + s * 0.31, RY + 0.06, 0.44), 0.034, farbe=1.35); b.balken((RX + s * 0.31, RY - 0.08, 0.02), (RX + s * 0.31, RY + 0.14, 0.02), 0.036, farbe=1.3)
    b.balken((RX - 0.34, RY + 0.045, 0.36), (RX + 0.34, RY + 0.045, 0.36), 0.032, 0.05, 1.45)
    b.balken((RX - 0.34, RY - 0.05, 0.035), (RX + 0.34, RY - 0.05, 0.035), 0.07, 0.03, 1.4)
    for i, x in enumerate(np.linspace(-0.25, 0.25, 6)):
        muskete(b, (RX + x, RY - 0.065, 0.06), (RX + x, RY + 0.035, 0.60), 0.0165, 0.8 + 0.12 * (i % 3), (0, -1, 0.1))
    # ---- Schießstand vorn: Auflage mit Gewehr, Pulverfässchen, Zielscheibe mit Einschüssen ----
    tisch(b, -0.66, -0.72, 0.30, 0.20, 0.20, 90)
    b.balken((-0.55, -0.72, 0.20), (-0.55, -0.72, 0.255), 0.03, farbe=1.5)
    muskete(b, (-0.82, -0.72, 0.262), (-0.32, -0.72, 0.275), 0.0165, 1.0)
    with b.an(0.80, -0.72, 0, -78, kipp=-8):
        for s in (-1, 1):
            b.balken((s * 0.13, 0.03, -0.05), (s * 0.13, 0.03, 0.50), 0.032, farbe=1.3); b.balken((s * 0.13, 0.20, -0.03), (s * 0.13, 0.03, 0.36), 0.024, farbe=1.2)
        for i in range(6):
            b.brettle((-0.19, 0.005, 0.12 + i * 0.066), (0.19, 0.005, 0.12 + i * 0.066), 0.064, 0.016, (0, -1, 0), 1.35)
        with b.an(0, 0.0, 0.29, kipp=90):
            for j, (r, c) in enumerate(((0.155, (.96, .92, .82)), (0.118, 0.06), (0.080, (.96, .92, .82)), (0.042, 0.06), (0.016, (.96, .92, .82)))):
                b.scheibe((0, 0, 0.004 + j * 0.0012), r, c, 'glatt', 18)
            for x, z in ((0.03, 0.02), (-0.05, 0.03), (0.01, -0.06), (0.075, -0.03), (-0.02, 0.09), (-0.09, -0.06), (0.12, 0.08)):
                b.scheibe((x, z, 0.0112), 0.0075, 0.42 if abs(x) < .06 else 0.02, 'glatt', 6)
    for x, y, z, r, w in ((-0.86, -0.42, 0, 0.055, 20), (-0.90, -0.54, 0, 0.055, -30), (-0.885, -0.48, 0.115, 0.050, 0)):
        b.fass(x, y, z, r, 0.115)
    liegefass(b, -0.66, -0.88, 0, 0.05, 0.11, 60)
    # Tisch mit Pistolen, Schlössern und Pulverhorn neben der Tür; Schaftrohlinge aus Nussbaum
    tisch(b, 0.10, -0.66, 0.40, 0.19, 0.20, 0)
    for x, w in ((0.0, 12), (0.13, -8)):
        with b.an(x, -0.66, 0.212, w):
            muskete(b, (-0.075, -0.02, 0), (0.085, 0.01, 0), 0.0105, 1.1, (0, 1, 0))
    b.rohr([(0.20, -0.62, 0.215), (0.225, -0.66, 0.222), (0.215, -0.715, 0.215)], (0.019, 0.014, 0.004), 'glatt', 7, 5, ton('#d9c39a'), v=(.2, .8), deckel=False)
    b.kiste(-0.06, -0.735 + .02, 0.20, 0.07, 0.06, 0.035, 15, offen=True)
    for i in range(6):
        with b.an(0.16 + 0.055 * (i % 3), -0.88 + 0.02 * (i % 3), 0.02 + 0.03 * (i // 3), 6 - 4 * (i % 2)):
            b.balken((-0.24, 0, 0), (0.20, 0.0, 0), 0.05, 0.026, 1.9)
    b.wimpelmast(H[1] - 0.24, (H[2] + H[3]) / 2, zf - 0.02, zf + 0.28, 0.007)
    return b


MODELLE['buechsenmacher'] = buechsenmacher


# ---------------------------------------------------------------------------------------------------- Schneiderei
def kleiderpuppe(b, x, y, z, winkel, art, farbe, zier=LEINEN, m=1.0):
    """Schneiderpuppe auf Holzfuß: 'kleid' mit weitem Rock, 'mantel' mit Knöpfen, Kragen und Ärmeln."""
    f, g = np.asarray(farbe), np.asarray(zier)
    with b.an(x, y, z, winkel, mass=m):
        b.rohr([(0, 0, 0), (0, 0, 0.12)], 0.010, 'balken', 6, 1, 1.6, v=(.1, .5), deckel=False)
        for a in (0, 120, 240):
            c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
            b.rohr([(0, 0, 0.035), (c * 0.05, s * 0.05, 0.02), (c * 0.075, s * 0.075, 0.004)], 0.007, 'balken', 5, 2, 1.6, v=(.1, .5), deckel=False)
        n = 28
        w = np.linspace(0, 2 * np.pi, n + 1)
        fal = np.cos(w * 9 + 1.0) * 0.5 + np.cos(w * 14) * 0.3
        if art == 'kleid':
            prof = [(0.128, 0.03, 1.0), (0.122, 0.09, 0.9), (0.105, 0.16, 0.7), (0.078, 0.225, 0.4), (0.042, 0.262, 0.05)]
        else:
            prof = [(0.082, 0.085, 0.7), (0.076, 0.15, 0.6), (0.062, 0.22, 0.35), (0.047, 0.262, 0.05)]
        P = np.stack([np.stack([np.cos(w) * r * (1 + 0.10 * k * fal), np.sin(w) * r * 0.86 * (1 + 0.10 * k * fal), w * 0 + h], -1) for r, h, k in prof])
        C = f[None, None] * (0.84 + 0.20 * fal[None] * V3([k for *_, k in prof])[:, None])[..., None]
        vorn = np.exp(-(((w - 1.5 * np.pi) / 0.42) ** 2))[None, :, None] if art == 'kleid' else 0
        C = C * (1 - vorn) + g * vorn * (0.88 + 0.12 * fal[None, :, None])
        b.gitter(P, (w * 0.11)[None], np.linspace(.05, .95, len(prof))[:, None], 'tuch', np.clip(C, 0, 1), um=True)
        # Leib, Schultern, Hals
        b.dreh((0, 0, 0.26), [(0.042, 0), (0.040, 0.02), (0.052, 0.065), (0.056, 0.095), (0.046, 0.122), (0.020, 0.135)], 'tuch', 12, f, v=(.1, .9), oval=0.72)
        b.dreh((0, 0, 0.385), [(0.024, 0), (0.017, 0.012), (0.016, 0.034), (0.020, 0.040), (0.010, 0.052), (0.001, 0.055)], 'balken', 8, 1.9, v=(.1, .6))
        b.dreh((0, 0, 0.376), [(0.036, 0), (0.040, 0.014), (0.024, 0.017)], 'tuch', 12, g, v=(.1, .9), oval=0.8)
        for s in (-1, 1):
            b.rohr([(s * 0.046, 0, 0.365), (s * 0.070, -0.006, 0.31), (s * 0.074, -0.026, 0.235)], (0.021, 0.023, 0.020), 'tuch', 7, 3, f * 0.92, v=(.1, .9))
            b.dreh((s * 0.074, -0.028, 0.222), [(0.022, 0), (0.024, 0.010), (0.021, 0.020)], 'tuch', 8, g, v=(.1, .5))
        b.dreh((0, 0, 0.256), [(0.0445, 0), (0.0455, 0.008), (0.0435, 0.016)], 'tuch', 12, g * (0.55 if art == 'mantel' else 1), v=(.1, .5), oval=0.86)
        if art == 'mantel':
            for i in range(7):
                h = 0.10 + i * 0.036
                r = np.interp(h, [0.085, .15, .22, .262, .325, .36], [0.082, 0.076, 0.062, 0.047, 0.052, 0.054])
                b.kugel((0.008, -r * (0.86 if h < .26 else 0.74) - 0.002, h), 0.0058, 'glatt', GOLD, 5, 3)
        else:
            b.kugel((0, -0.040, 0.352), 0.008, 'glatt', GOLD, 6, 3)


def hut(b, x, y, z, farbe, band=OCKER, r=0.058, feder=True):
    b.dreh((x, y, z), [(r * 0.6, 0), (r, 0.006), (r * 1.02, 0.010), (r * 0.56, 0.010), (r * 0.52, 0.036), (r * 0.34, 0.044), (0.001, 0.044)], 'tuch', 14, farbe, v=(.1, .9))
    b.dreh((x, y, z), [(r * 0.575, 0.011), (r * 0.56, 0.021)], 'tuch', 14, band, v=(.2, .4))
    if feder:
        b.rohr([(x + r * .5, y, z + 0.018), (x + r * .3, y - r * .3, z + 0.055), (x - r * .4, y - r * .5, z + 0.060)], (0.004, 0.010, 0.002), 'garn', 5, 4, LEINEN, v=(.1, .9), deckel=False)


def hemd(b, x, y, z, breit, farbe, winkel=0.0, art='hemd'):
    """Kleidungsstück an der Leine (oben z), vom Wind leicht gebläht."""
    f = np.asarray(farbe)
    with b.an(x, y, z, winkel):
        if art == 'hose':
            for s in (-1, 1):
                b.tuchbahn((s * breit * 0.27 - breit * .24, 0, 0), (s * breit * 0.27 + breit * .24, 0, 0), breit * 1.5, f, 1.0, 0.007, (5, 4), blaeh=0.02)
        else:
            b.tuchbahn((-breit * .36, 0, 0), (breit * .36, 0, 0), breit * (1.15 if art == 'hemd' else 2.0), f, 1.6, 0.009, (8, 5), blaeh=0.025)
            for s in (-1, 1):
                b.tuchbahn((s * breit * .36 if s > 0 else -breit * .66, 0, -0.008), (breit * .66 if s > 0 else -breit * .36, 0, -0.008), breit * 0.62, f * 0.95, 0.8, 0.006, (4, 3), blaeh=0.012)
        for s in (-1, 1):
            b.quader(s * breit * .30 - .003, -0.006, -0.014, 0.006, 0.012, 0.026, 'balken', 2.2)


def schere(b, m=1.0, farbe=STAHL, ring_=MESSING, auf=24):
    """Große Schere, senkrecht in der Ebene x/z, Spitzen nach unten, Mitte = Niete."""
    for s in (-1, 1):
        with b.an(0, -0.006 * s, 0, 0, neig=s * auf / 2, mass=m):
            b.umriss([(-0.020, 0.03), (-0.012, -0.10), (0.004, -0.23), (0.012, -0.10), (0.018, 0.03)] if s > 0 else [(-0.018, 0.03), (-0.012, -0.10), (-0.004, -0.23), (0.012, -0.10), (0.020, 0.03)], 0.010, 'glatt', farbe * (1.0 if s > 0 else 0.8))
            b.rohr([(0, 0, 0.02), (s * 0.004, 0, 0.10)], 0.013, 'glatt', 7, 1, ring_, v=(.2, .8), deckel=False)
            w = np.linspace(0, 2 * np.pi, 15)
            b.rohr(np.c_[s * 0.022 + 0.045 * np.cos(w), w * 0, 0.155 + 0.060 * np.sin(w)], 0.0115, 'glatt', 7, 14, ring_, v=(.2, .8), deckel=False)
    b.rohr([(0, -0.024 * m, 0), (0, 0.024 * m, 0)], 0.013 * m, 'glatt', 8, 1, GOLD, v=(.2, .8))


def schneiderei():
    b = Werk(139)
    boden(b, -0.96, 0.96, -0.96, 0.10, 'schotter', (1.02, 0.97, 0.88), saat=21)
    # ---- Schmales, hohes Bürgerhaus: Laden unten, zwei vorkragende Fachwerkgeschosse, steiler Giebel nach vorn ----
    H = (-0.74, 0.18, -0.10, 0.90)
    h1, h2, h3, hf = 0.52, 0.86, 1.15, 1.74
    farbe, holz = (0.98, 0.66, 0.53), 0.72
    mauer(b, H, -0.45, h1, {0: [dict(art='loch', x=0.30, b=0.46, z=0.13, h=0.30), dict(art='loch', x=0.76, b=0.23, z=0.03, h=0.42)],
                            1: [dict(art='fenster', x=x, b=0.2, z=0.18, h=0.24) for x in (0.3, 0.7)], 3: [dict(art='fenster', x=x, b=0.2, z=0.18, h=0.24) for x in (0.3, 0.7)],
                            2: [dict(art='tuer', x=0.46, b=0.25, z=0.03, h=0.42)]}, 'putz', (0.98, 0.93, 0.84))
    with b.seite((H[0], H[2]), (H[1], H[2])):
        b.tuer(0.76, 0.03, 0.18, 0.375, 1, 0.034, pfosten=0.03)
        # Schaufenster: drei schmale Flügel, dahinter Stoffe, davor ein Brett
        for i in range(3):
            b.fenster(0.30 + (i - 1) * 0.153, 0.13, 0.150, 0.30, 1, 0.030, rahmen=0.014, bank=None)
        b.balken((0.05, -0.024, 0.122), (0.55, -0.024, 0.122), 0.085, 0.024, 1.3)
        for x in (0.09, 0.51):
            b.balken((x, 0, 0.03), (x, -0.05, 0.112), 0.022, farbe=1.2)
        for i, c in enumerate((OCKER, SALBEI, LEINEN, NUSS)):
            ballen(b, (0.10 + i * 0.105, -0.050, 0.152), (0.185 + i * 0.105, -0.050, 0.152), 0.020, c)
    v = 0.035
    A = (H[0] - v, H[1] + v, H[2] - 0.06, H[3] + v)
    B2 = (A[0] - v, A[1] + v, A[2] - 0.06, A[3] + v * .8)
    fachwerkstock(b, A, h1, h2, {0: [(0.24, 0.17, 0.19, 0.10), (0.495, 0.17, 0.19, 0.10), (0.75, 0.17, 0.19, 0.10)], 1: [(0.30, 0.16, 0.19, 0.1), (0.80, 0.16, 0.19, 0.1)], 3: [(0.30, 0.16, 0.19, 0.1), (0.80, 0.16, 0.19, 0.1)], 2: [(0.5, 0.16, 0.19, 0.1)]},
                  farbe=farbe, holzfarbe=holz, streben='kreuz', bild=0, kasten=ton('#e8c25a'))
    fachwerkstock(b, B2, h2, h3, {0: [(0.33, 0.16, 0.155, 0.085), (0.73, 0.16, 0.155, 0.085)], 1: [(0.55, 0.16, 0.155, 0.085)], 3: [(0.55, 0.16, 0.155, 0.085)]},
                  farbe=farbe, holzfarbe=holz, streben='kreuz', bild=0, laden=True)
    for i in (0, 2):
        fachwerkgiebel(b, B2, i, h3, hf, 'putz', farbe, holz, 'raute', (0.13, 0.14))
    b.satteldach(*B2, h3 + 0.035, hf + 0.02, achse='y', ueber=0.06, giebel=0.075, durch=0.010, moos=0.12, farbe=(1.0, 0.92, 0.88))
    b.schornstein(-0.50, 0.62, 1.35, 1.74, 0.15, 0.15, toepfe=2, rauch=False)
    # ---- Markise über dem Laden, Ausleger mit goldener Schere ----
    yv = H[2] - 0.004
    b.plane((H[0] + 0.03, yv, 0.500), (H[0] + 0.60, yv, 0.500), (H[0] + 0.62, yv - 0.27, 0.385), (H[0] + 0.01, yv - 0.27, 0.385), (ROSE, LEINEN), 8, 0.012, saum=0.045)
    for x in (H[0] + 0.03, H[0] + 0.60):
        b.rohr([(x, yv, 0.30), (x, yv - 0.255, 0.384)], 0.007, 'eisen', 5, 1, 1.2, v=(.2, .8), deckel=False)
    ausleger(b, A[1] - 0.05, A[2] - 0.01, 0.80, 0, 0.30)
    with b.an(A[1] - 0.05, A[2] - 0.20, 0.62, 90):
        schere(b, 0.98, STAHL, GOLD, 26)
    for s in (0.17, 0.23):
        b.seil((A[1] - 0.05, A[2] - s, 0.80), (A[1] - 0.05, A[2] - s, 0.775), 0.004, teile=1)
    # ---- Nähstube rechts: niedriger Anbau mit großem Fensterband und Schleppdach ----
    x0, x1, y0, y1 = H[1] + 0.02, 0.86, 0.26, 0.86
    N = (x0, x1, y0, y1)
    mauer(b, N, -0.45, 0.10, {}, ecken=False, seiten=(0, 1, 2))
    fachwerkstock(b, N, 0.10, 0.50, {0: [(0.17, 0.19, 0.24, 0.10), (0.40, 0.19, 0.24, 0.10)], 1: [(0.18, 0.18, 0.24, 0.10), (0.42, 0.18, 0.24, 0.10)]}, farbe=farbe, holzfarbe=holz, balkenkopf=False, seiten=(0, 1, 2), bild=1)
    for i, (a, c) in ((0, (0.24, 0.0)), (2, (0.0, 0.24))):
        with b.seite(*ring(b, *N)[i]) as l:
            X = np.linspace(0, l, 5)
            b.gitter(np.stack([np.c_[X, X * 0, X * 0 + 0.5], np.c_[X, X * 0, 0.5 + a + (c - a) * X / l]]), X[None], V3([X * 0, (a + (c - a) * X / l) / 0.45]), 'putz', farbe, normal=(0, -1, 0))
    with b.an(0, 0, 0, 90):
        b.pultdach(y0, y1, -(x0 - 0.02), -(x1 + 0.07), 0.79, 0.50, moos=0.2, farbe=(1.0, 0.92, 0.88))
    # ---- Podest mit drei Kleiderpuppen vor dem Haus ----
    for i in range(4):
        b.brettle((0.26, -0.69 - i * 0.072, 0.052), (0.92, -0.69 - i * 0.072, 0.052), 0.070, 0.018, farbe=1.35)
    for x in (0.30, 0.59, 0.88):
        b.balken((x, -0.65, 0.018), (x, -0.95, 0.018), 0.04, 0.034)
    kleiderpuppe(b, 0.36, -0.79, 0.052, 8, 'kleid', ton('#66784f'), LEINEN, 1.12)
    kleiderpuppe(b, 0.60, -0.82, 0.052, -6, 'mantel', ton('#7a4a2c'), OCKER, 1.12)
    kleiderpuppe(b, 0.83, -0.78, 0.052, -14, 'kleid', ton('#c08f32'), (0.98, 0.95, 0.88), 1.12)
    # ---- Zuschneidetisch vorn: Stoffbahn, Schere, Ballen, Garnrollen ----
    tisch(b, -0.42, -0.66, 0.56, 0.26, 0.21, 0, 1.4)
    b.viereck((-0.66, -0.78, 0.2155), (-0.36, -0.78, 0.2155), (-0.36, -0.55, 0.2155), (-0.66, -0.55, 0.2155), 'tuch', (0, .3), (0, 1), ton('#c98f6e'))
    b.tuchbahn((-0.66, -0.795, 0.216), (-0.36, -0.795, 0.216), 0.13, ton('#c98f6e'), 2.2, 0.008, (12, 3), unten=0.05)
    with b.an(-0.28, -0.70, 0.222, 35, kipp=90):
        schere(b, 0.52, STAHL, STAHL * .7, 34)
    for i, c in enumerate((OCKER, SALBEI, LEINEN)):
        ballen(b, (-0.24, -0.58 - 0.0 * i, 0.236 + (i == 2) * 0.040), (-0.24 + 0.09, -0.58, 0.236 + (i == 2) * 0.040), 0.023, c) if i != 1 else ballen(b, (-0.24, -0.63, 0.236), (-0.15, -0.63, 0.236), 0.023, c)
    for i, c in enumerate((OCKER, ROSE, SALBEI)):      # Garnrollen
        x = -0.20 + i * 0.045
        for z, rr, st, f in ((0.212, 0.018, 'balken', 1.9), (0.220, 0.0135, 'garn', c), (0.252, 0.018, 'balken', 1.9)):
            b.dreh((x, -0.75, z), [(0.001, 0), (rr, 0.0), (rr, 0.008 if st == 'balken' else 0.032), (0.001, 0.0085 if st == 'balken' else 0.032)], st, 9, f, v=(.1, .9))
    # Stoffregal am Boden: Ballen im Kasten, Hutständer
    with b.an(-0.77, -0.33, 0, 28):
        for z in (0.03, 0.17, 0.31):
            b.brettle((-0.20, 0, z), (0.20, 0, z), 0.15, 0.016, farbe=1.25)
        for x in (-0.20, 0.20):
            b.brettle((x, 0, 0), (x, 0, 0.42), 0.15, 0.016, (1, 0, 0), 0.85)
        for i in range(12):
            c = (OCKER, SALBEI, LEINEN, NUSS, ROSE, ton('#a9825a'), ton('#6f7f5a'))[(i * 3) % 7]
            x, z = -0.155 + 0.062 * (i % 6), (0.055, 0.195)[i // 6]
            ballen(b, (x, -0.085, z), (x, 0.06, z), 0.024, c)
        for i in range(3):
            hut(b, -0.12 + i * 0.12, 0, 0.312, (NUSS, ton('#4a4038'), ton('#6f7f5a'))[i], (OCKER, LEINEN, OCKER)[i], 0.052)
    # ---- Wäscheleine rechts vorn mit fertigen Kleidungsstücken ----
    lx0, lx1, ly = 0.10, 0.93, -0.34
    for x in (lx0, lx1):
        b.rohr([(x, ly, -0.1), (x, ly, 0.60)], (0.018, 0.014), 'balken', 6, 2, 1.4, v=(.1, .6))
        b.balken((x, ly - 0.05, 0.575), (x, ly + 0.05, 0.575), 0.02, farbe=1.4)
    b.seil((lx0, ly, 0.585), (lx1, ly, 0.585), 0.004, 0.028)
    for i, (art, c, w) in enumerate((('hemd', LEINEN, 0.15), ('mantel', ton('#66784f'), 0.15), ('hose', NUSS, 0.13), ('hemd', ton('#d7b27a'), 0.15), ('mantel', ton('#8d5a48'), 0.145))):
        x = lx0 + 0.11 + i * 0.152
        hemd(b, x, ly, 0.583 - 0.027 * np.sin((x - lx0) / (lx1 - lx0) * np.pi), w, c, 0, art)
    b.korb(0.56, -0.47, 0, 0.075, 0.075); b.haufen(0.56, -0.47, 0.06, 0.05, 0.03, 7, 'tuch', [LEINEN, ROSE, OCKER], 0.034, unruhe=0.12)
    b.wimpelmast((B2[0] + B2[1]) / 2, B2[3] + 0.03, hf - 0.05, hf + 0.24, 0.007)
    return b


MODELLE['schneiderei'] = schneiderei


# ---------------------------------------------------------------------------------------------------- Goldschmied
def pokal(b, x, y, z, h=0.10, farbe=GOLD, seiten=11):
    r = h * 0.30
    b.blank((x, y, z), [(r * 0.85, 0), (r * 0.8, h * 0.05), (r * 0.25, h * 0.14), (r * 0.16, h * 0.30), (r * 0.30, h * 0.36), (r * 0.18, h * 0.42), (r * 0.80, h * 0.56), (r, h * 0.80), (r * 1.08, h), (r * 0.95, h), (r * 0.7, h * 0.7)], farbe, seiten)


def teller(b, x, y, z, r, farbe=GOLD, neig=-70, winkel=0):
    with b.an(x, y, z, winkel, kipp=-neig):
        b.blank((0, 0, 0), [(r, 0.010), (r * 0.98, 0.013), (r * 0.70, 0.004), (r * 0.62, 0.002), (0.001, 0.003)], farbe, 14)


def schmuckring(b, R, farbe=GOLD, stein='#4f9a70', teile=28):
    """Großer Ring mit gefasstem Stein in der Ebene x/z, Stein oben."""
    w = np.linspace(0, 2 * np.pi, teile + 1)
    r = R * 0.15
    q = np.linspace(0, 2 * np.pi, 9)
    P = np.stack([np.stack([(R + r * np.cos(q)) * np.cos(a), r * np.sin(q) * 1.15, (R + r * np.cos(q)) * np.sin(a)], -1) for a in w])
    N = np.stack([np.stack([np.cos(q) * np.cos(a), np.sin(q), np.cos(q) * np.sin(a)], -1) for a in w])
    b.gitter(P, (w * R)[:, None], np.linspace(.1, .9, 9)[None], 'glatt', metallton(farbe, N[..., 2], -N[..., 1] * 0.9 + 0.1), normal=N)
    with b.an(0, 0, R * 1.10):
        b.blank((0, 0, 0), [(R * 0.16, 0), (R * 0.42, R * 0.22), (R * 0.44, R * 0.30), (R * 0.36, R * 0.30)], farbe, 10)
        for i in range(8):       # geschliffener Stein
            a, c = i / 8 * 2 * np.pi, (i + 1) / 8 * 2 * np.pi
            p = lambda t, rr, h: V3([np.cos(t) * rr * R, np.sin(t) * rr * R, h * R])  # noqa: E731
            f = ton(stein) * (0.8 + 0.9 * ((i * 5) % 8) / 8)
            b.viereck(p(a, .40, .28), p(c, .40, .28), p(c, .26, .56), p(a, .26, .56), 'glatt', (0, .1), (.2, .5), np.clip(f, 0, 1))
            b.gitter(V3([[p(a, .26, .56), p(c, .26, .56)], [p(0, 0, .60)] * 2]), V3([[0, .1]]), V3([[.2], [.5]]), 'glatt', np.clip(f * 0.6 + 0.35, 0, 1))


def treppengiebel(b, l, z0, z1, stufen=5, farbe=1.0, streifen='werkstein', vor=0.0, dick=0.10):
    """Giebelwand mit Stufen und Deckplatten, x von 0 bis l; ragt über das Dach."""
    dx, dz = l / 2 / stufen, (z1 - z0) / stufen
    for i in range(stufen):
        a, c = i * dx, l - i * dx
        zu, zo = z0 + i * dz, z0 + (i + 1) * dz
        b.quader(a, -vor, zu, c - a, dick, zo - zu, streifen, farbe)
        b.wand(a, c, zu, zo, streifen, farbe, y=-vor - 0.0015, raster=0.2)
        for x, br in (((a, dx), (c - dx, dx)) if i < stufen - 1 else ((a, c - a),)):
            b.quader(x - 0.016, -vor - 0.016, zo, br + (0.022 if i < stufen - 1 else 0.032), dick + 0.032, 0.026, 'quader', np.asarray(farbe) * 1.02, fase=0.008)


def goldschmied():
    b = Werk(151)
    boden(b, -0.96, 0.96, -0.96, 0.30, 'pflaster', (0.98, 0.95, 0.90), saat=31, rund=0.10)
    # ---- Steinernes Bürgerhaus mit Treppengiebel zur Straße, Schieferdach, runder Eckturm mit Kegeldach ----
    H = (-0.46, 0.58, -0.08, 0.90)
    h1, h2, hf = 0.56, 0.98, 1.52
    hell = (1.0, 0.95, 0.86)
    mauer(b, H, -0.45, h1, {0: [dict(art='bogentuer', x=0.33, b=0.24, z=0.03, h=0.44, bild=1), dict(art='bogen', x=0.75, b=0.34, z=0.16, h=0.32, stich=0.13, bild=1)],
                            1: [dict(art='bogen', x=0.30, b=0.18, z=0.2, h=0.26), dict(art='bogen', x=0.70, b=0.18, z=0.2, h=0.26)],
                            2: [dict(art='fenster', x=x, b=0.17, z=0.2, h=0.22) for x in (0.3, 0.75)]}, 'werkstein', hell)
    o2 = lambda xs: [dict(art='bogen', x=x, b=0.15, z=h1 + 0.09, h=0.24, bild=3) for x in xs]  # noqa: E731
    mauer(b, H, h1, h2, {0: o2((0.24, 0.52, 0.80)), 1: o2((0.28, 0.70)), 2: o2((0.3, 0.75)), 3: o2((0.30,))}, 'werkstein', hell, ecken=False)
    for x, y, w in ((H[1], H[2], 90), (H[1], H[3], 180), (H[0], H[3], 270)):
        b.ecke(x, y, h1, h2, winkel=w)
    for z, d in ((h1 - 0.02, 0.040), (h2 - 0.035, 0.035)):       # Gesimse
        for (p, q) in ring(b, *H):
            with b.seite(p, q) as l:
                b.quader(-0.025, -0.030, z, l + 0.05, 0.035, d, 'quader', 1.03, fase=0.010)
    # Gitter vor den unteren Fenstern
    for i, (xm, w, z0, h) in ((0, (0.75, 0.34, 0.16, 0.32)), (1, (0.30, 0.18, 0.2, 0.26)), (1, (0.70, 0.18, 0.2, 0.26))):
        with b.seite(*ring(b, *H)[i]):
            n = max(3, int(w / 0.055))
            for k in range(n + 1):
                x = xm - w / 2 + 0.01 + (w - 0.02) * k / n
                st = 0.13 if w > .2 else w / 2
                t = np.sqrt(max(0, 1 - ((x - xm) / (w / 2)) ** 2)) * st
                b.rohr([(x, 0.006, z0), (x, 0.006, z0 + h - st + t - 0.005)], 0.0038, 'eisen', 4, 1, 1.0, v=(.2, .8), deckel=False)
            for z in (z0 + h * 0.3, z0 + h * 0.62):
                b.rohr([(xm - w / 2, 0.004, z), (xm + w / 2, 0.004, z)], 0.0038, 'eisen', 4, 1, 1.0, v=(.2, .8), deckel=False)
    dach = dict(art='schindel', farbe=SCHIEFER, breite=0.062, reihe=0.062, moos=0.0, wirr=0.45, durch=0.006)
    with b.seite((H[0], H[2]), (H[1], H[2])) as l:
        treppengiebel(b, l, h2, hf + 0.13, 6, hell, vor=0.0)
        b.fenster(l / 2, h2 + 0.11, 0.15, 0.19, 3, -0.012, rahmen=0.02, bank='quader', sturz=False)
        with b.an(l / 2, -0.022, h2 + 0.425):
            schmuckring(b, 0.068)
            b.quader(-0.02, 0.0, -0.085, 0.04, 0.03, 0.03, 'quader', 1.0, fase=0.005)
    with b.seite((H[1], H[3]), (H[0], H[3])) as l:
        treppengiebel(b, l, h2, hf + 0.13, 6, hell, vor=0.0)
    b.satteldach(H[0], H[1], H[2] + 0.095, H[3] - 0.095, h2 + 0.03, hf + 0.0, achse='y', ueber=0.055, giebel=0.0, firstfarbe=BLEI, ortgang=(0, 0), **dach)
    # Dachgauben rechts und links
    st = (hf - h2) / ((H[1] - H[0]) / 2)
    for s in (1,):
        with b.an(H[1] - 0.12, 0.42, 0, 90):
            z = h2 + 0.03 + 0.12 * st
            b.wand(-0.09, 0.09, z - 0.03, z + 0.17, 'quader', 1.0, raster=0.3); b.fenster(0, z + 0.02, 0.11, 0.12, 1, 0, rahmen=0.016, bank=None)
            b.giebel(-0.09, 0.09, z + 0.17, 0.09, 'werkstein', hell, teile=2)
            for q in (-1, 1):
                b.gitter(V3([[(q * .09, 0, z - .03), (q * .09, 0.24, z + 0.17)], [(q * .09, 0, z + .17), (q * .09, 0.24, z + .17)]]), V3([[0, .2]]), V3([[.1], [.6]]), 'werkstein', 0.9, normal=(q, 0, 0))
            b.satteldach(-0.09, 0.09, 0.0, 0.34, z + 0.185, z + 0.28, achse='y', ueber=0.025, giebel=0.03, sparren=False, firstfarbe=BLEI, **{**dach, 'durch': 0})
    # ---- Eckturm vorn links ----
    tx, ty, tr = H[0] - 0.02, H[2] + 0.08, 0.205
    rundmauer(b, tx, ty, -0.45, h1 - 0.02, tr, tr, 'werkstein', 0.97, 16)
    rundmauer(b, tx, ty, h1, 1.16, tr, tr, 'werkstein', 1.0, 16)
    for z, d in ((h1 - 0.03, 0.05), (0.90, 0.035), (1.145, 0.05)):
        b.dreh((tx, ty, z), [(tr, 0), (tr * 1.12, d * 0.45), (tr * 1.12, d * 0.85), (tr, d)], 'quader', 16, 1.0, v=(.1, .9))
    for z, h, bild in ((0.20, 0.22, 1), (h1 + 0.08, 0.22, 3), (0.965, 0.13, 3)):
        for a in (-135, -80, 170):
            a = np.radians(a)
            with b.an(tx + np.cos(a) * tr, ty + np.sin(a) * tr, 0, np.degrees(a) + 90):
                b.fenster(0, z, 0.105, h, bild, -0.006, rahmen=0.020, bank='quader', vor=0.004)
    b.kegeldach(tx, ty, tr * 1.24, 1.17, 1.72, 16, farbe=SCHIEFER, breite=0.045, reihe=0.050, moos=0.0, wirr=0.4, winkel=11)
    b.blank((tx, ty, 1.70), [(0.022, 0), (0.026, 0.02), (0.010, 0.035), (0.030, 0.062), (0.032, 0.075), (0.012, 0.10), (0.005, 0.12), (0.003, 0.17), (0.001, 0.18)], GOLD, 10)
    # ---- Zunftzeichen: großer goldener Ring mit grünem Stein ----
    ausleger(b, -0.075, H[2] - 0.0, 0.84, 0, 0.27)
    with b.an(-0.075, H[2] - 0.155, 0.605, 90):
        schmuckring(b, 0.090)
        for x in (-0.03, 0.03):
            b.seil((x, 0, 0.16), (x, 0, 0.235), 0.004, teile=1)
    # ---- Werkstatt rechts: Backsteinofen unter Schieferdach mit schlankem Kamin ----
    x0, x1, y0, y1 = H[1] + 0.02, 0.94, 0.20, 0.82
    mauer(b, (x0, x1, y0, y1), -0.45, 0.40, {0: [dict(art='bogen', x=0.17, b=0.22, z=0.03, h=0.30, bild=1, bank=None)]}, 'werkstein', hell, seiten=(0, 1, 2), ecken=(1, 2))
    with b.seite((x0, y0), (x1, y0)):
        b.viereck((0.06, 0.036, 0.03), (0.28, 0.036, 0.03), (0.28, 0.036, 0.33), (0.06, 0.036, 0.33), 'glatt', (0, .3), (.1, .9), 0.02)
        kohlen(b, 0.17, 0.005, 0.045, 0.085, 0.05, 20, 0.95, 0.024, 0.4)
        b.quader(0.03, -0.05, 0.0, 0.28, 0.06, 0.045, 'quader', 0.9, fase=0.006)
    b.dachflaeche((x0 - 0.02, 0.51, 0.66), (x0 - 0.02, 0.51, 0.66), (x0 - 0.02, y0 - 0.05, 0.40), (x1 + 0.06, y0 - 0.05, 0.40), schraeg=True, **dach)
    b.dachflaeche((x0 - 0.02, 0.51, 0.66), (x0 - 0.02, 0.51, 0.66), (x1 + 0.06, y0 - 0.05, 0.40), (x1 + 0.06, y1 + 0.05, 0.40), schraeg=True, **dach)
    b.dachflaeche((x0 - 0.02, 0.51, 0.66), (x0 - 0.02, 0.51, 0.66), (x1 + 0.06, y1 + 0.05, 0.40), (x0 - 0.02, y1 + 0.05, 0.40), schraeg=True, **dach)
    for y in (y0 - 0.05, y1 + 0.05):
        b.firstziegel((x1 + 0.06, y, 0.415), (x0 - 0.02, 0.51, 0.675), 0.03, 'schindel', 0, brettfarbe=BLEI)
    b.schornstein(0.72, 0.52, 0.45, 1.34, 0.14, 0.14, art='backstein', toepfe=1)
    # ---- Auslage unter kleinem Baldachin: Pokale, Teller, Schmuckkasten, Waage ----
    TX, TY = 0.34, -0.52
    tisch(b, TX, TY, 0.62, 0.24, 0.21, 0, 1.3)
    tuch = ton('#4d6b52')
    b.viereck((TX - 0.32, TY - 0.125, 0.216), (TX + 0.32, TY - 0.125, 0.216), (TX + 0.32, TY + 0.125, 0.216), (TX - 0.32, TY + 0.125, 0.216), 'tuch', (0, .6), (0, 1), tuch)
    b.tuchbahn((TX - 0.32, TY - 0.128, 0.217), (TX + 0.32, TY - 0.128, 0.217), 0.11, tuch, 4, 0.006, (20, 2), unten=0.02)
    for x in (-0.33, 0.33):
        b.rohr([(TX + x, TY + 0.14, 0), (TX + x, TY + 0.14, 0.62)], 0.012, 'balken', 6, 1, 1.4, v=(.1, .6)); b.rohr([(TX + x, TY - 0.17, 0), (TX + x, TY - 0.17, 0.53)], 0.012, 'balken', 6, 1, 1.4, v=(.1, .6))
    b.plane((TX - 0.36, TY + 0.15, 0.63), (TX + 0.36, TY + 0.15, 0.63), (TX + 0.36, TY + 0.0, 0.60), (TX - 0.36, TY + 0.0, 0.60), (ton('#5e4632'), ton('#d9b45c')), 8, 0.006, saum=0.05)
    for x in (-0.33, 0.33):
        b.rohr([(TX + x, TY + 0.14, 0.62), (TX + x, TY - 0.17, 0.53)], 0.008, 'balken', 5, 1, 1.4, v=(.1, .6), deckel=False)
    for i, (x, y, h) in enumerate(((-0.27, 0.05, 0.13), (-0.18, -0.03, 0.10), (-0.20, 0.08, 0.15), (0.05, 0.07, 0.12), (0.13, 0.075, 0.14))):
        pokal(b, TX + x, TY + y, 0.217, h, GOLD if i != 3 else STAHL * 1.15)
    for x, r_ in ((-0.06, 0.055), (0.24, 0.05)):
        teller(b, TX + x, TY + 0.085, 0.217 + r_, r_, GOLD, -70)
    b.kiste(TX + 0.02, TY - 0.05, 0.217, 0.12, 0.08, 0.04, 0, offen=True, farbe=1.4)
    b.haufen(TX + 0.02, TY - 0.05, 0.245, 0.038, 0.012, 18, 'glatt', [GOLD, GOLD, ton('#4f9a70'), ton('#e8e2d4'), ton('#7b4b8a')], 0.011)
    wx, wy = TX + 0.19, TY - 0.045           # Goldwaage
    b.blank((wx, wy, 0.217), [(0.030, 0), (0.028, 0.008), (0.006, 0.014), (0.005, 0.12), (0.009, 0.126), (0.001, 0.134)], MESSING, 9)
    b.rohr([(wx - 0.062, wy, 0.330), (wx, wy, 0.338), (wx + 0.062, wy, 0.322)], 0.0035, 'glatt', 5, 2, MESSING, v=(.2, .8), deckel=False)
    for s, z in ((-1, 0.330), (1, 0.322)):
        for a in (0, 2.1, 4.2):
            b.seil((wx + s * 0.062, wy, z), (wx + s * 0.062 + 0.022 * np.cos(a), wy + 0.022 * np.sin(a), z - 0.065), 0.0016, teile=1)
        b.blank((wx + s * 0.062, wy, z - 0.078), [(0.001, 0), (0.020, 0.006), (0.026, 0.014), (0.022, 0.013)], MESSING, 9)
    # ---- Schmelztisch rechts: Tiegel, Gussform mit Barren, kleiner Amboss ----
    tisch(b, 0.80, -0.10, 0.26, 0.18, 0.19, 0, 1.3)
    b.blank((0.74, -0.09, 0.192), [(0.026, 0), (0.038, 0.03), (0.042, 0.062), (0.035, 0.062), (0.030, 0.04)], GUSS * 1.6, 10); b.scheibe((0.74, -0.09, 0.245), 0.034, GLUT('#ffb52e'), 'glatt', 10)
    for i in range(5):
        x, y, z = 0.83 + 0.0 * i, -0.15 + 0.042 * (i % 3) + (0.02 if i > 2 else 0), 0.192 + 0.020 * (i > 2)
        K = [V3([x + sx * 0.032, y + sy * 0.015, z]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; T = [V3([x + sx * 0.026, y + sy * 0.010, z + 0.019]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4):
            b.viereck(K[k], K[(k + 1) % 4], T[(k + 1) % 4], T[k], 'glatt', (0, .1), (.2, .5), GOLD * (0.75, 0.6, 0.55, 0.9)[k])
        b.viereck(*T, 'glatt', (0, .1), (.2, .5), np.minimum(GOLD * 1.15, 1))
    amboss(b, 0.80, -0.36, 30, 0.62, 0.20)
    # ---- eisenbeschlagene Truhe, halb offen, voll Gold ----
    with b.an(-0.30, -0.56, 0, -14):
        w, t, h = 0.27, 0.17, 0.13
        b.quader(-w / 2, -t / 2, 0.01, w, t, h, 'bretter', 1.05, fase=0.004)
        for x in (-0.095, 0.0, 0.095):
            b.quader(x - 0.012, -t / 2 - 0.005, 0.008, 0.024, t + 0.010, h + 0.004, 'eisen', 1.2)
        b.quader(-w / 2 - 0.004, -t / 2 - 0.004, 0.008, w + 0.008, t + 0.008, 0.018, 'eisen', 1.1)
        b.quader(-0.020, -t / 2 - 0.012, h - 0.045, 0.040, 0.010, 0.045, 'glatt', MESSING, fase=0.003)
        b.viereck((-w / 2 + .012, -t / 2 + .012, h + 0.0145), (w / 2 - .012, -t / 2 + .012, h + 0.0145), (w / 2 - .012, t / 2 - .012, h + 0.0145), (-w / 2 + .012, t / 2 - .012, h + 0.0145), 'glatt', (0, .2), (.1, .7), 0.03)
        b.haufen(0, 0, h + 0.004, 0.085, 0.030, 46, 'glatt', [GOLD, GOLD * 0.85, np.minimum(GOLD * 1.15, 1)], 0.0125, (1, 1, 0.45))
        with b.an(0, t / 2, h + 0.012, 0, kipp=-68):     # gewölbter Deckel
            q = np.linspace(0, np.pi, 8)
            P = np.stack([np.stack([np.full(8, x), -t / 2 - np.cos(q) * t / 2 * -1 * -1, np.sin(q) * 0.062 + 0.004], -1) for x in (-w / 2, w / 2)])
            b.gitter(P, V3([[0], [w]]), np.linspace(.05, .95, 8)[None], 'bretter', 1.05, normal=np.stack([q * 0, -np.cos(q), np.sin(q)], -1)[None])
            b.gitter(P - [0, 0, .006], V3([[0], [w]]), np.linspace(.05, .95, 8)[None], 'bretter', 0.5, normal=-np.stack([q * 0, -np.cos(q), np.sin(q)], -1)[None])
            for x in (-0.095, 0.0, 0.095):
                Q = np.stack([np.stack([np.full(8, x + d), -t / 2 - np.cos(q) * (t / 2 + .003), np.sin(q) * 0.066 + 0.005], -1) for d in (-0.012, 0.012)])
                b.gitter(Q, V3([[0], [.02]]), np.linspace(.2, .8, 8)[None], 'eisen', 1.2, normal=np.stack([q * 0, -np.cos(q), np.sin(q)], -1)[None])
            for x, s in ((-w / 2, -1), (w / 2, 1)):
                b.gitter(np.stack([np.c_[np.full(8, x), -t / 2 - np.cos(q) * t / 2, np.sin(q) * 0.062 + .004], np.c_[np.full(8, x), np.full(8, -t / 2), np.full(8, 0.004)]]), V3([[0, .02, .04, .06, .08, .1, .12, .14]]), V3([[.2], [.05]]), 'bretter', 0.9, normal=(s, 0, 0))
    # ---- Eisenzaun mit Steinpfosten vorn, Buchsbäume in Kübeln ----
    for x in (-0.90, -0.42, 0.46, 0.90):
        b.quader(x - 0.045, -0.945, -0.2, 0.09, 0.09, 0.52, 'werkstein', hell); b.quader(x - 0.060, -0.96, 0.32, 0.12, 0.12, 0.03, 'quader', 1.0, fase=0.010)
        b.kugel((x, -0.90, 0.385), 0.040, 'werkstein', hell, 10, 6)
    for x0, x1 in ((-0.86, -0.46), (0.50, 0.86)):
        for z in (0.07, 0.24):
            b.rohr([(x0, -0.90, z), (x1, -0.90, z)], 0.006, 'eisen', 4, 1, 1.0, v=(.2, .8), deckel=False)
        for x in np.linspace(x0, x1, max(2, int(round((x1 - x0) / 0.045))) + 1)[1:-1]:
            b.rohr([(x, -0.90, 0.02), (x, -0.90, 0.27)], 0.0042, 'eisen', 4, 1, 1.0, v=(.2, .8), deckel=False)
            b.kugel((x, -0.90, 0.285), 0.009, 'glatt', GOLD, 5, 3, (0.8, 0.8, 1.9))
    for x, y in ((-0.82, -0.30), (-0.80, -0.70)):
        b.quader(x - 0.06, y - 0.06, 0, 0.12, 0.12, 0.10, 'bretter', 1.1, fase=0.005)
        b.rohr([(x, y, 0.09), (x, y, 0.17)], 0.012, 'rinde', 5, 1, v=(.1, .6), deckel=False)
        for rr, z in ((0.078, 0.205), (0.050, 0.315)):
            busch_kugel(b, x, y, z, rr)
    b.wimpelmast((H[0] + H[1]) / 2, H[3] - 0.05, hf + 0.10, hf + 0.42, 0.007)
    return b


MODELLE['goldschmied'] = goldschmied


# ---------------------------------------------------------------------------------------------------- Rumbrennerei
def zuckerrohr(b, x, y, z, winkel, n=16, lang=0.46, r=0.055, stehend=False):
    """Bündel Zuckerrohr mit Seil: Stangen mit Knoten, oben ein paar Blätter."""
    with b.an(x, y, z, winkel, kipp=-82 if stehend else 0):
        for i in range(n):
            a, q = i * 2.399963, np.sqrt((i + 0.4) / n) * r
            X, Z = np.cos(a) * q, r + np.sin(a) * q * 0.85
            l0, l1 = -lang / 2 + b.r.uniform(-.03, .03), lang / 2 + b.r.uniform(-.04, .04)
            c = (ton('#b9a24e'), ton('#a9a150'), ton('#c4a65c'), ton('#93954a'), ton('#a77f4e'))[i % 5]
            b.rohr([(X, l0, Z), (X * 0.9, (l0 + l1) / 2, Z), (X, l1, Z)], 0.0105, 'glatt', 6, 2, c, v=(.1, .9), deckel=False)
            for t in np.linspace(0.12, 0.9, 5):
                yy = l0 + (l1 - l0) * t
                b.rohr([(X * (1 - .1 * np.sin(np.pi * t)), yy - .003, Z), (X * (1 - .1 * np.sin(np.pi * t)), yy + .003, Z)], 0.0125, 'glatt', 6, 1, c * 0.6, v=(.1, .3), deckel=False)
            b.scheibe((X, l0, Z), 0.0105, ton('#e2d6a4'), 'glatt', 6, (0, -1, 0))
            if i % 2 == 0:
                for k in range(2):
                    d = V3([b.r.uniform(-1, 1) * 0.5, 1.0, b.r.uniform(-0.1, 0.9)])
                    p = V3([X, l1, Z]); m = p + d * 0.07; e = m + d * 0.06 - [0, 0, 0.045]
                    s_ = V3([0.010, 0, 0])
                    for f in (1, -1):
                        b.gitter(V3([[p - s_ * f * .5, p + s_ * f * .5], [m - s_ * f, m + s_ * f], [e, e]]), V3([[0, .02]]), V3([[.1], [.5], [.9]]), 'glatt', ton('#7d8f45') * b.r.uniform(.8, 1.15), normal=(0, -.3, f))
        for yy in (-lang * 0.25, lang * 0.22):
            w = np.linspace(0, 2 * np.pi, 11)
            b.rohr(np.c_[np.cos(w) * r * 1.12, w * 0 + yy, r + np.sin(w) * r * 1.0], 0.006, 'seil', 5, 10, 1.0, v=(.15, .85), deckel=False)


def rumbrennerei():
    b = Werk(163)
    boden(b, -0.97, 0.97, -0.97, 0.35, 'schotter', (1.05, 0.90, 0.68), saat=41)
    # ---- Niedriges Pflanzerhaus: weiß gekalkter Bruchstein, breites Walmdach aus hellen Schindeln, tiefe Veranda ----
    H = (-0.92, 0.50, 0.26, 0.92)
    zt, zf = 0.52, 1.04
    kalk = (1.0, 0.98, 0.93)
    mauer(b, H, -0.45, zt, {0: [dict(art='bogentuer', x=0.71, b=0.28, z=0.05, h=0.42, stich=0.10, bild=2, stufe=False), dict(art='bogen', x=0.24, b=0.20, z=0.19, h=0.25, bild=2), dict(art='bogen', x=1.18, b=0.20, z=0.19, h=0.25, bild=2)],
                            3: [dict(art='bogen', x=0.33, b=0.20, z=0.19, h=0.25, bild=2)], 1: [dict(art='bogen', x=0.33, b=0.20, z=0.19, h=0.25, bild=2)],
                            2: [dict(art='bogen', x=x, b=0.18, z=0.2, h=0.24, bild=2) for x in (0.35, 0.95)]}, 'putz', kalk, ecken=False, laibung='putz', steinfarbe=(1.0, 0.78, 0.62))
    for x in (0.24, 1.18):
        with b.seite((H[0], H[2]), (H[1], H[2])):
            for s in (-1, 1):
                b.tafel((x + s * 0.105 if s > 0 else x - 0.185, -0.012, 0.19), (x + 0.185 if s > 0 else x - 0.105, -0.012, 0.19), (x + 0.185 if s > 0 else x - 0.105, -0.012, 0.40), (x + s * 0.105 if s > 0 else x - 0.185, -0.012, 0.40), 'tuer', (1.006, 1.244), (0.02, 0.98), (1.0, 1.0, 0.95), teile=(1, 2))
    # Veranda: Dielen, Pfosten mit Kopfbändern, Geländer, eigenes flacheres Dach
    vy = -0.10
    b.quader(H[0], vy, -0.45, H[1] - H[0], H[2] - vy, 0.475, 'bruchstein', 0.95)
    for i in range(6):
        y = vy + (H[2] - vy) * (i + 0.5) / 6
        b.brettle((H[0] - .01, y, 0.044), (H[1] + .01, y, 0.044), (H[2] - vy) / 6 * 0.97, 0.018, farbe=1.2)
    px = (H[0] + 0.03, H[0] + 0.40, H[0] + 0.56 + 0.32, H[1] - 0.03)
    for x in px:
        b.balken((x, vy + 0.03, 0.04), (x, vy + 0.03, 0.435), 0.040, farbe=1.7)
        for s in (-1, 1):
            if H[0] < x + s * 0.1 < H[1]:
                b.balken((x, vy + 0.03, 0.34), (x + s * 0.075, vy + 0.03, 0.425), 0.024, farbe=1.7)
    b.balken((H[0] - 0.03, vy + 0.03, 0.445), (H[1] + 0.03, vy + 0.03, 0.445), 0.042, farbe=1.6)
    for xa, xe in ((px[0], px[1]), (px[2], px[3])):
        for z in (0.10, 0.20):
            b.balken((xa, vy + 0.03, z), (xe, vy + 0.03, z), 0.018, farbe=1.8)
        for x in np.linspace(xa, xe, 8)[1:-1]:
            b.balken((x, vy + 0.03, 0.09), (x, vy + 0.03, 0.20), 0.012, farbe=1.8, enden=False)
    dach = dict(art='stroh', farbe=(0.90, 0.86, 0.76), breite=0.075, reihe=0.095, moos=0.0, wirr=1.6, dick=0.026)
    b.walmdach(*H, zt + 0.02, zf, 0.30, ueber=0.05, sparren=False, **dach)
    b.pultdach(H[0], H[1], H[2] + 0.03, vy - 0.06, 0.585, 0.445, rand=0.05, durch=0.008, **dach)
    # Lüfterhaube auf dem First (hier zieht der Dampf ab)
    lx = (H[0] + H[1]) / 2
    ym = (H[2] + H[3]) / 2
    b.quader(lx - 0.14, ym - 0.10, zf - 0.10, 0.28, 0.20, 0.10, 'bretter', 1.1)
    for i in range(4):
        for s in (-1, 1):
            b.brettle((lx - 0.13, ym + s * 0.095, zf + 0.018 + i * 0.026), (lx + 0.13, ym + s * 0.095, zf + 0.018 + i * 0.026), 0.032, 0.008, (0, s * .7, .7), 1.25)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.balken((lx + sx * 0.13, ym + sy * 0.09, zf - 0.05), (lx + sx * 0.13, ym + sy * 0.09, zf + 0.13), 0.026, farbe=1.5)
    b.walmdach(lx - 0.13, lx + 0.13, ym - 0.10, ym + 0.10, zf + 0.13, zf + 0.23, 0.09, ueber=0.035, sparren=False, **{**dach, 'breite': 0.06, 'reihe': 0.05})
    # ---- Runder hoher Schlot aus Backstein, freistehend rechts hinten ----
    cx, cy = 0.76, 0.66
    mauer(b, (cx - 0.17, cx + 0.17, cy - 0.17, cy + 0.17), -0.45, 0.35, None, 'backstein', 0.98, ecken=False); b.quader(cx - 0.19, cy - 0.19, 0.34, 0.38, 0.38, 0.04, 'quader', 0.95, fase=0.010)
    russ = lambda t: 1.0 - 0.45 * max(0, t - 0.6) / 0.4  # noqa: E731
    rundmauer(b, cx, cy, 0.38, 1.66, 0.145, 0.092, 'backstein', russ, 16)
    for z, rr in ((0.38, 0.150), (1.05, 0.121), (1.56, 0.098)):
        b.dreh((cx, cy, z), [(rr, 0), (rr + 0.016, 0.012), (rr + 0.016, 0.034), (rr, 0.046)], 'quader', 16, 0.9, v=(.1, .8))
    b.dreh((cx, cy, 1.65), [(0.092, 0), (0.122, 0.025), (0.124, 0.05), (0.105, 0.065), (0.076, 0.066), (0.068, 0.0)], 'backstein', 16, 0.5, v=(0.1, 0.5))
    b.scheibe((cx, cy, 1.68), 0.076, 0.02)
    b.rauch.append(b.ort(cx, cy, 1.74))
    # ---- Brennblase im Hof: gemauerter Ofen mit Feuer, kupferner Kessel, Helm, Schwanenhals, Kühlfass ----
    kx, ky = 0.36, -0.46
    n = 16
    w = np.linspace(0, 2 * np.pi, n + 1)
    rundmauer(b, kx, ky, -0.1, 0.21, 0.225, 0.215, 'backstein', 0.95, n)
    b.dreh((kx, ky, 0.20), [(0.215, 0), (0.238, 0.006), (0.238, 0.028), (0.18, 0.034)], 'quader', n, 0.9, v=(.1, .9))
    with b.an(kx, ky, 0, 20):        # Feuerloch nach vorn
        b.bogenwand(-0.10, 0.10, 0.0, 0.17, [(0, 0.13, 0.015, 0.075)], 'backstein', 0.95, y=-0.232, tief=0.05, laibung='backstein', steine=0.026, hinten=0.02, raster=0.3)
        b.quader(-0.10, -0.231, 0.17, 0.20, 0.08, 0.018, 'quader', 0.9, fase=0.005)
        for s in (-1, 1):
            b.viereck((s * 0.10, -0.232, 0), (s * 0.10, -0.12, 0), (s * 0.10, -0.12, 0.17), (s * 0.10, -0.232, 0.17), 'backstein', (0, .1), (0, .7), 0.85, beidseitig=True)
        kohlen(b, 0, -0.215, 0.018, 0.058, 0.032, 14, 0.95, 0.020, 0.6)
    b.blank((kx, ky, 0.222), [(0.150, 0), (0.178, 0.03), (0.190, 0.085), (0.182, 0.14), (0.150, 0.185), (0.100, 0.212), (0.074, 0.222), (0.070, 0.245)], KUPFER, 20)
    b.blank((kx, ky, 0.462), [(0.070, 0), (0.082, 0.004), (0.082, 0.016), (0.070, 0.020), (0.092, 0.050), (0.100, 0.082), (0.088, 0.118), (0.056, 0.146), (0.036, 0.165), (0.030, 0.19)], KUPFER, 18)
    for h, rr in ((0.307, 0.191), (0.405, 0.152)):       # Nietreihen
        b.dreh((kx, ky, h), [(rr, 0), (rr + 0.004, 0.004), (rr + 0.004, 0.012), (rr, 0.016)], 'glatt', 20, KUPFER * 0.55, v=(.1, .3))
        for i in range(20):
            a = i / 20 * 2 * np.pi
            b.kugel((kx + np.cos(a) * (rr + .004), ky + np.sin(a) * (rr + .004), h + 0.008), 0.0055, 'glatt', np.minimum(KUPFER * 1.2, 1), 4, 2)
    fx, fy = 0.80, -0.30          # Kühlfass
    P = V3([(kx, ky, 0.64), (kx + 0.02, ky + 0.005, 0.70), (kx + 0.10, ky + 0.03, 0.735), (kx + 0.24, ky + 0.08, 0.69), (kx + 0.38, ky + 0.13, 0.60), (fx, fy, 0.53), (fx, fy, 0.42)])
    from .baukasten import kurve
    K = kurve(P, 17)
    t = einheit(np.gradient(K, axis=0)); q = einheit(np.cross(t, [0, 1.0, 0.001])); o = np.cross(t, q)
    w8 = np.linspace(0, 2 * np.pi, 11)
    R = np.interp(np.linspace(0, 1, 17), [0, .2, .6, 1], [0.031, 0.030, 0.021, 0.016])
    Nn = q[:, None] * np.cos(w8)[None, :, None] + o[:, None] * np.sin(w8)[None, :, None]
    b.gitter(K[:, None] + Nn * R[:, None, None], np.linspace(0, .6, 17)[:, None], np.linspace(.1, .9, 11)[None], 'glatt', metallton(KUPFER, Nn[..., 2], Nn @ einheit([-.5, -.8, .3])), normal=Nn)
    b.fass(fx, fy, 0, 0.135, 0.40, offen=True, inhalt=('wasser', 1.0), seiten=15)
    w = np.linspace(0, 4 * np.pi, 26)
    b.rohr(np.c_[fx + np.cos(w) * 0.075, fy + np.sin(w) * 0.075, 0.375 - w * 0.004], 0.010, 'glatt', 6, 25, KUPFER, v=(.2, .8), deckel=False)
    b.rohr([(fx - 0.02, fy - 0.12, 0.10), (fx - 0.03, fy - 0.18, 0.09), (fx - 0.032, fy - 0.19, 0.06)], 0.010, 'glatt', 6, 3, KUPFER, v=(.2, .8), deckel=False)
    b.fass(fx - 0.035, fy - 0.225, 0, 0.055, 0.075, offen=True, inhalt=('glatt', ton('#a5611f')), seiten=11)
    # ---- Fässer: Pyramide liegender Rumfässer links vorn, stehende an der Veranda ----
    with b.an(-0.62, -0.42, 0, 8):
        for s in (-1, 1):
            b.balken((-0.31, s * 0.065, 0.016), (0.31, s * 0.065, 0.016), 0.03, 0.03, 1.2)
        for j, reihe in enumerate((3, 2, 1)):
            for i in range(reihe):
                liegefass(b, (i - (reihe - 1) / 2) * 0.186, 0.01 * (j % 2), 0.030 + j * 0.158, 0.092, 0.235, 0, 1.05, zapfen=j == 0)
    b.fass(-0.80, 0.08, 0.045, 0.075, 0.17); b.fass(-0.64, 0.10, 0.045, 0.070, 0.16)
    # ---- Zuckerrohr: Bündel vorn, eines angelehnt; Walzenpresse mit Zugbaum ----
    zuckerrohr(b, -0.60, -0.74, 0, 84, 18, 0.50, 0.060); zuckerrohr(b, -0.62, -0.88, 0, 95, 18, 0.50, 0.058); zuckerrohr(b, -0.60, -0.81, 0.10, 90, 15, 0.48, 0.055)
    mx, my = -0.02, -0.68
    for s in (-1, 1):
        b.balken((mx + s * 0.17, my, 0), (mx + s * 0.17, my, 0.40), 0.05, farbe=1.35)
        b.balken((mx + s * 0.17, my - 0.13, 0.025), (mx + s * 0.17, my + 0.13, 0.025), 0.045, 0.05, 1.3)
        for t_ in (-1, 1):
            b.balken((mx + s * 0.17, my + t_ * 0.12, 0.04), (mx + s * 0.17, my, 0.24), 0.026, farbe=1.25)
    b.balken((mx - 0.20, my, 0.385), (mx + 0.20, my, 0.385), 0.055, 0.045, 1.4); b.balken((mx - 0.19, my, 0.115), (mx + 0.19, my, 0.115), 0.12, 0.045, 1.4)
    for i in (-1, 0, 1):
        x = mx + i * 0.088
        b.dreh((x, my, 0.135), [(0.041, 0), (0.041, 0.225)], 'balken', 12, 1.9, v=(0.0, 1.0))
        for z in (0.140, 0.335):
            b.dreh((x, my, z), [(0.043, 0), (0.0435, 0.022)], 'eisen', 12, 1.2, v=(.2, .5))
        for a in range(12):
            a_ = a / 12 * 2 * np.pi
            b.balken((x + np.cos(a_) * 0.042, my + np.sin(a_) * 0.042, 0.300), (x + np.cos(a_) * 0.042, my + np.sin(a_) * 0.042, 0.325), 0.010, farbe=1.6, enden=False)
    b.rohr([(mx, my, 0.36), (mx, my, 0.50)], 0.024, 'balken', 8, 1, 1.5, v=(.1, .9))
    b.balken((mx - 0.07, my + 0.03, 0.485), (mx + 0.36, my - 0.16, 0.455), 0.034, farbe=1.5)
    for i in range(5):       # Rohre stecken in der Presse
        b.rohr([(mx - 0.045 + 0.004 * i, my - 0.21 - .015 * i, 0.19 + i * 0.022), (mx - 0.045, my + 0.05, 0.19 + i * 0.022)], 0.010, 'glatt', 6, 1, ton('#a9a150'), v=(.1, .9))
    b.fass(mx, my + 0.13, 0, 0.055, 0.075, offen=True, inhalt=('glatt', ton('#8f8a3e')), seiten=11)
    # ---- Krüge und Flaschen auf dem Verkaufstisch, Melassetopf, Brennholz ----
    tisch(b, 0.58, -0.82, 0.38, 0.16, 0.18, 6, 1.4)
    for i in range(6):
        flasche(b, 0.44 + i * 0.045, -0.835 + (i % 2) * 0.035, 0.181, 0.085 + 0.012 * (i % 3), ('#4f5a32', '#6b4a24', '#8a5a26')[i % 3])
    krug(b, 0.73, -0.80, 0.181, 0.09, '#9a5c38')
    holzstoss(b, 0.58, 0.95, 0.10, 0.34, 4, 0.058, 0, 1.1)
    b.sack(0.86, -0.60, 0, 0.07, 0.15, (0.84, 0.76, 0.58), ('glatt', ton('#d9b98a')))
    b.wimpelmast(H[0] + 0.30, ym, zf - 0.04, zf + 0.32, 0.007)
    return b


MODELLE['rumbrennerei'] = rumbrennerei


# ---------------------------------------------------------------------------------------------------- Badehaus (3 × 3)
def saeule(b, x, y, z0, z1, r=0.036, streifen='werkstein', farbe=(1.0, 0.96, 0.88)):
    h = z1 - z0
    b.quader(x - r * 1.45, y - r * 1.45, z0, r * 2.9, r * 2.9, 0.030, 'quader', 1.0, fase=0.004)
    b.dreh((x, y, z0 + 0.028), [(r * 1.35, 0), (r * 1.35, 0.012), (r * 1.05, 0.024), (r, 0.04), (r * 1.02, h * 0.4), (r * 0.86, h - 0.085), (r * 0.98, h - 0.080), (r * 0.90, h - 0.070), (r * 1.35, h - 0.045)][:4], streifen, 12, farbe, v=(0.02, 0.3))
    rundmauer(b, x, y, z0 + 0.066, z1 - 0.055, r, r * 0.88, streifen, farbe, 12)
    b.dreh((x, y, z1 - 0.065), [(r * 0.90, 0), (r * 1.0, 0.006), (r * 0.92, 0.014), (r * 1.35, 0.042)], streifen, 12, farbe, v=(0.4, 0.7))
    b.quader(x - r * 1.5, y - r * 1.5, z1 - 0.022, r * 3.0, r * 3.0, 0.022, 'quader', 1.02, fase=0.004)


def zuber(b, x, y, z, r=0.13, h=0.13, winkel=0, himmel=None):
    """Badezuber mit Wasser und Handtuch; himmel = Farbe für einen Stoffhimmel darüber."""
    b.fass(x, y, z, r / 0.94, h, offen=True, inhalt=('wasser', 1.0), seiten=13)
    with b.an(x, y, z, winkel):
        b.tuchbahn((-0.05, -r * 0.92, h + 0.008), (0.05, -r * 0.92, h + 0.008), h * 0.75, (0.98, 0.96, 0.9), 1.2, 0.004, (5, 3))
        for s in (-1, 1):
            b.balken((s * 0.055, -r - 0.10, 0), (s * 0.055, -r - 0.10, 0.055), 0.018, farbe=1.5)
        b.brettle((-0.08, -r - 0.10, 0.062), (0.08, -r - 0.10, 0.062), 0.085, 0.014, farbe=1.5)
        if himmel is not None:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.rohr([(sx * (r + .025), sy * (r + .025), 0), (sx * (r + .025), sy * (r + .025), 0.50)], 0.0085, 'balken', 6, 1, 1.8, v=(.1, .5))
            e = r + .035
            for a in range(4):
                with b.an(0, 0, 0, a * 90):
                    b.plane((0, 0, 0.60), (0, 0, 0.60), (e, -e, 0.505), (-e, -e, 0.505), (himmel, LEINEN), 4, 0.012, saum=0.055, teile=3)
            b.kugel((0, 0, 0.61), 0.014, 'glatt', GOLD, 7, 4)


def badehaus():
    b = Werk(179)
    R = 1.46
    hell, zp = (1.0, 0.95, 0.86), 0.05
    # ---- Hof: helle Platten, Freitreppe vorn ----
    b.quader(-R, -R, -0.45, 2 * R, 2 * R, 0.45 + zp - 0.02, 'quader', 0.88, boden=False)
    nx = 13
    kx = np.linspace(-R, R, nx + 1)
    PX, PY = 0.62, (-0.98, 0.04)        # Becken: |x| < PX, y dazwischen
    for i in range(nx):
        for j in range(nx):
            x0, x1, y0, y1 = kx[i], kx[i + 1], kx[j], kx[j + 1]
            if min(abs(x0), abs(x1)) < PX - .02 and abs((x0 + x1) / 2) < PX and PY[0] < (y0 + y1) / 2 < PY[1]:
                continue
            if y0 > 0.62 or (abs((x0 + x1) / 2) > 0.92 and y0 > -0.95):
                continue
            f = b.r.uniform(0.84, 1.03) * V3((1.0, 0.94, 0.84) if (i + j) % 2 else (0.90, 0.82, 0.70))
            z = zp + b.r.uniform(-.002, .002)
            u = b.r.uniform(0, 1.7)
            b.viereck((x0 + .003, y0 + .003, z), (x1 - .003, y0 + .003, z), (x1 - .003, y1 - .003, z), (x0 + .003, y1 - .003, z), 'werkstein', (u, u + .22), (0.02, 0.98), f)
            b.viereck((x0, y0, z - .004), (x1, y0, z - .004), (x1, y1, z - .004), (x0, y1, z - .004), 'glatt', (0, .1), (.2, .4), 0.18)
    # ---- Becken mit Stufen, Wasser, Randsteinen ----
    zw = 0.055
    for (p, q) in (((-PX, PY[1]), (PX, PY[1])), ((PX, PY[1]), (PX, PY[0])), ((PX, PY[0]), (-PX, PY[0])), ((-PX, PY[0]), (-PX, PY[1]))):
        with b.seite(p, q) as l:       # Innenwände aus Kacheln
            n = int(l / 0.055)
            for i in range(n):
                b.viereck((l * i / n, 0, 0.0), (l * (i + 1) / n, 0, 0.0), (l * (i + 1) / n, 0, 0.085), (l * i / n, 0, 0.085), 'glatt', (0, .05), (.2, .4), (ton('#4f8f8a') if i % 2 else ton('#e6dcc4')) * 0.9)
            x = 0
            while x < l - 0.005:        # Randsteine
                d = min(b.r.uniform(0.15, 0.22), l - x)
                d = l - x if l - x - d < 0.07 else d
                b.quader(x + .002, -0.055, 0.0, d - .004, 0.085, 0.10, 'quader', b.r.uniform(0.95, 1.08), fase=0.012, boden=False)
                x += d
    n1, n2 = 8, 7
    X, Y = np.meshgrid(np.linspace(-PX, PX, n1 + 1), np.linspace(*PY, n2 + 1))
    hw = b.bild.hoehe('wasser')
    for i in range(n2):
        Z = zw + 0.004 * np.sin(X[i:i + 2] * 13 + Y[i:i + 2] * 9)
        tief = 1 - 0.30 * np.exp(-((np.minimum(PX - np.abs(X[i:i + 2]), np.minimum(Y[i:i + 2] - PY[0], PY[1] - Y[i:i + 2]))) / 0.12))
        b.gitter(np.stack([X[i:i + 2], Y[i:i + 2], Z], -1), X[i:i + 2] + 0.31 * i, V3([[0.0], [1.0]]) if i % 2 else V3([[1.0], [0.0]]), 'wasser', np.stack([tief * 0.92, tief, tief], -1), normal=np.stack([-0.05 * np.cos(X[i:i + 2] * 13 + Y[i:i + 2] * 9), 0 * Z, Z * 0 + 1], -1))
    del hw
    for i, (r_, h) in enumerate(((0.42, 0.062), (0.32, 0.068))):         # Einstiegsstufen vorn im Becken
        b.quader(-r_ / 1.3, PY[0] + 0.0, 0.0, 2 * r_ / 1.3, 0.16 - i * 0.075, h, 'quader', 0.86, fase=0.008, boden=False)
    # ---- Haupthalle hinten: Quaderbau mit Portikus, darüber achteckiger Tambour und Kupferkuppel ----
    H = (-0.62, 0.62, 0.46, 1.42)
    h1 = 0.80
    mauer(b, H, zp - 0.02, h1, {0: [dict(art='bogentuer', x=0.62, b=0.30, z=0.07, h=0.52, bild=2, stufe=False), dict(art='bogen', x=0.24, b=0.20, z=0.22, h=0.36, bild=1), dict(art='bogen', x=1.0, b=0.20, z=0.22, h=0.36, bild=1)],
                                2: [dict(art='bogen', x=x, b=0.20, z=0.26, h=0.36, bild=1) for x in (0.24, 0.62, 1.0)]}, 'werkstein', hell)
    for (p, q) in ring(b, *H):
        with b.seite(p, q) as l:
            b.quader(-0.03, -0.040, h1 - 0.01, l + 0.06, 0.06, 0.045, 'quader', 1.04, fase=0.012)
            b.quader(-0.012, -0.020, h1 + 0.03, l + 0.024, 0.06, 0.05, 'werkstein', 0.98, fase=0.006)
    cx, cy = 0.0, (H[2] + H[3]) / 2
    b.walmdach(H[0] + 0.01, H[1] - 0.01, H[2] + 0.01, H[3] - 0.01, h1 + 0.095, h1 + 0.37, 0.44, 'ziegel', 0.025, sparren=False, durch=0.004, moos=0.12, breite=0.095, reihe=0.106, farbe=(1.0, 0.92, 0.86))
    n = 8
    w = np.linspace(0, 2 * np.pi, n + 1) + np.pi / 8
    rt, zt0, zt1 = 0.36, h1 + 0.08, h1 + 0.42
    for i in range(n):           # Tambour mit Fenstern
        p, q = (cx + np.cos(w[i]) * rt, cy + np.sin(w[i]) * rt), (cx + np.cos(w[i + 1]) * rt, cy + np.sin(w[i + 1]) * rt)
        with b.seite(p, q) as l:
            b.bogenwand(0, l, zt0, zt1, [(l / 2, 0.13, zt1 - 0.23, zt1 - 0.10)], 'werkstein', hell, tief=0.03, steine=0.026, raster=0.2)
            b.fenster(l / 2, zt1 - 0.23, 0.13, 0.195, 3, 0.024, rahmen=0, bank=None)
            for x in (0.0, l):
                b.quader(x - 0.016, -0.014, zt0, 0.032, 0.03, zt1 - zt0, 'quader', 1.0, boden=False)
    b.dreh((cx, cy, zt1 - 0.005), [(rt * 0.98, 0), (rt * 1.10, 0.022), (rt * 1.10, 0.045), (rt * 0.99, 0.06)], 'quader', 8, 1.04, v=(.1, .9), winkel=22.5)
    # Kuppel aus Kupferbahnen mit Stehfalzen, grün angelaufen
    rk, zk, hk = 0.362, zt1 + 0.05, 0.34
    ns = 24
    a = np.linspace(0, 2 * np.pi, ns * 2 + 1)
    t = np.linspace(0, np.pi / 2 * 0.93, 9)
    P = np.stack([np.stack([cx + np.cos(a) * rk * np.cos(q), cy + np.sin(a) * rk * np.cos(q), a * 0 + zk + hk * np.sin(q)], -1) for q in t])
    N = np.stack([np.stack([np.cos(a) * np.cos(q), np.sin(a) * np.cos(q), a * 0 + np.sin(q)], -1) for q in t])
    gruen, braun = ton('#7fae97'), ton('#6d6148')
    fl = 0.5 + 0.5 * np.sin(a * 5 + 1)[None] * np.sin(t * 6 + 2)[:, None]
    lauf_ = np.clip(b.r.normal(0.12, 0.16, a.shape), 0, 0.5); lauf_[-1] = lauf_[0]
    C = gruen * (0.86 + 0.20 * fl[..., None]) * (1 - (lauf_[None] * (1 - t[:, None] / 1.6))[..., None]) + braun * (lauf_[None] * (1 - t[:, None] / 1.6))[..., None]
    b.gitter(P, (a * rk)[None], np.linspace(0.02, 0.98, 9)[:, None], 'glatt', np.clip(C, 0, 1), normal=N)
    for i in range(ns):
        q_ = i / ns * 2 * np.pi
        b.rohr([(cx + np.cos(q_) * rk * np.cos(q) * 1.004, cy + np.sin(q_) * rk * np.cos(q) * 1.004, zk + hk * np.sin(q) + .002) for q in t[::2]], 0.0055, 'glatt', 4, 4, gruen * b.r.uniform(0.75, 1.0), v=(.2, .8), deckel=False)
    zl = zk + hk * 0.98           # Laterne: hier zieht der Dampf ab
    b.dreh((cx, cy, zl - 0.02), [(0.085, 0), (0.095, 0.015), (0.09, 0.035)], 'glatt', 12, gruen * 0.9, v=(.2, .8))
    for i in range(6):
        q_ = i / 6 * 2 * np.pi
        b.rohr([(cx + np.cos(q_) * 0.062, cy + np.sin(q_) * 0.062, zl), (cx + np.cos(q_) * 0.062, cy + np.sin(q_) * 0.062, zl + 0.11)], 0.010, 'werkstein', 6, 1, hell, v=(.1, .9), deckel=False)
    b.scheibe((cx, cy, zl + 0.016), 0.06, 0.05)
    b.dreh((cx, cy, zl + 0.105), [(0.085, 0), (0.088, 0.012), (0.066, 0.045), (0.030, 0.070), (0.010, 0.085), (0.001, 0.09)], 'glatt', 12, gruen, v=(.2, .8))
    b.kugel((cx, cy, zl + 0.205), 0.020, 'glatt', GOLD, 9, 6)
    b.rauch.append(b.ort(cx + 0.02, cy - 0.06, zl + 0.09))
    # Portikus vor der Tür
    for x in (-0.24, 0.24):
        saeule(b, x, H[2] - 0.17, zp, 0.62, 0.036)
        b.quader(x - 0.04, H[2] - 0.02, zp, 0.08, 0.03, 0.57, 'quader', 1.0)
    b.quader(-0.32, H[2] - 0.24, 0.62, 0.64, 0.26, 0.055, 'quader', 1.02, fase=0.008)
    with b.an(-0.32, H[2] - 0.235, 0):
        b.giebel(0, 0.64, 0.675, 0.15, 'werkstein', hell, teile=4)
        # Relief: Muschel im Giebelfeld
        for i in range(7):
            q_ = np.pi * (i + 0.5) / 7
            b.rohr([(0.32, -0.006, 0.692), (0.32 + np.cos(q_) * 0.075, -0.010, 0.692 + np.sin(q_) * 0.075)], (0.004, 0.011), 'glatt', 5, 1, ton('#efe4cc'), v=(.2, .8))
    b.satteldach(-0.32, 0.32, H[2] - 0.24, H[2] + 0.05, 0.69, 0.845, achse='y', ueber=0.03, giebel=0.03, sparren=False, durch=0, moos=0.05, farbe=(1.0, 0.92, 0.86))
    # ---- Zwei Seitenflügel mit Arkaden zum Hof ----
    for s in (-1, 1):
        x_i, x_a = 0.94, 1.42           # innen (Arkade), außen
        y0, y1 = -0.92, 1.42
        z1, zf = 0.50, 0.80
        X0, X1 = sorted((s * x_i, s * x_a))
        F = (X0, X1, y0, y1)
        aussen = 1 if s > 0 else 3
        innen = 3 if s > 0 else 1
        mauer(b, F, zp - 0.02, z1, {aussen: [dict(art='bogen', x=x, b=0.18, z=0.18, h=0.24, bild=1) for x in np.linspace(0.3, 2.04, 5)], 0: [dict(art='bogen', x=0.24, b=0.22, z=0.17, h=0.26, bild=1)],
                                    2: [dict(art='bogen', x=0.24, b=0.18, z=0.18, h=0.24, bild=1)]}, 'putz', (1.0, 0.90, 0.74), seiten=(0, 2, aussen), ecken=True)
        p, q = ring(b, *F)[innen]
        with b.seite(p, q) as l:
            # die Arkade steht nur vor dem Hof (y < 0.46), dahinter geschlossene Mauer
            la = 1.38
            von = 0 if s < 0 else l - la
            m = [von + la * (i + 0.5) / 5 for i in range(5)]
            B5 = [(x, 0.205, zp - 0.02, 0.30, 0.085) for x in m]
            b.bogenwand(von, von + la, zp - 0.02, z1, B5, 'putz', (1.0, 0.90, 0.74), tief=0.06, steine=0.030, steinfarbe=1.05)
            b.wand(*((la, l) if s < 0 else (0, l - la)), zp - 0.02, z1, 'putz', (1.0, 0.90, 0.74))
            for x in [von + la * i / 5 for i in range(6)]:
                x = np.clip(x, 0.03, l - 0.03)
                b.quader(x - 0.038, -0.014, zp, 0.076, 0.08, 0.25, 'quader', 1.0, boden=False)
                b.quader(x - 0.046, -0.022, 0.295, 0.092, 0.09, 0.022, 'quader', 1.05, fase=0.005, boden=False)
            # Rückwand im Gang, Bank mit Tüchern
            b.viereck((von, 0.24, zp), (von + la, 0.24, zp), (von + la, 0.24, z1), (von, 0.24, z1), 'putz', (0, la), (0, 1), (0.62, 0.52, 0.42), teile=(5, 2))
            b.viereck((von, 0.0, zp + .001), (von + la, 0.0, zp + .001), (von + la, 0.24, zp + .001), (von, 0.24, zp + .001), 'werkstein', (0, la), (0, 1), (0.70, 0.62, 0.52), teile=(5, 1))
            for i, x in enumerate(m):
                b.balken((x - 0.10, 0.17, 0.155), (x + 0.10, 0.17, 0.155), 0.08, 0.020, 1.4)
                if i % 2 == 0:
                    b.tuchbahn((x - 0.045, 0.105, 0.42), (x + 0.045, 0.105, 0.42), 0.22, (0.98, 0.95, 0.88) if i != 2 else OCKER, 1.4, 0.006, (6, 3))
            b.quader(-0.01, -0.024, z1 - 0.03, l + 0.02, 0.04, 0.036, 'quader', 1.03, fase=0.008)
        for i in (0, 2):
            with b.seite(*ring(b, *F)[i]) as l:
                b.giebel(0, l, z1, zf - z1 - 0.03, 'putz', (1.0, 0.90, 0.74), teile=4)
                with b.an(l / 2, -0.006, z1 + 0.115, kipp=90):
                    b.dreh((0, 0, 0), [(0.052, 0), (0.052, 0.012), (0.036, 0.012)], 'quader', 12, 1.0, v=(.2, .7)); b.scheibe((0, 0, 0.004), 0.038, 0.05, 'glatt', 12)
        b.satteldach(*F, z1 + 0.03, zf + 0.02, achse='y', ueber=0.045, giebel=0.045, durch=0.012, moos=0.18, breite=0.104, reihe=0.118, sparren=False, farbe=(1.0, 0.92, 0.86))
        for y in ((0.80,) if s > 0 else (0.86,)):
            b.schornstein(s * 1.27, y, 0.55, 1.10, 0.17, 0.17, toepfe=1, rauch=s > 0)
        # Gurtbogen zwischen Flügel und Halle
        with b.seite((-0.94, 0.62) if s < 0 else (0.62, 0.62), (-0.62, 0.62) if s < 0 else (0.94, 0.62)) as l:
            b.bogenwand(0, l, zp - 0.02, 0.56, [(l / 2, 0.20, zp + 0.0, 0.33)], 'werkstein', hell, tief=0.05, steine=0.03)
            b.tuer(l / 2, zp, 0.19, 0.28, 1, 0.03, pfosten=0, stufe=False); b.fenster(l / 2, 0.33, 0.20, 0.10, 1, 0.028, rahmen=0, bank=None)
            b.quader(0, -0.02, 0.55, l, 0.5, 0.03, 'quader', 1.0, fase=0.006)
    # ---- Wasserspeier hinten am Becken: Löwenkopf in Steinplatte, Strahl ins Becken ----
    for x in (-0.42, 0.42):
        b.quader(x - 0.10, PY[1] + 0.055, zp, 0.20, 0.09, 0.26, 'quader', 1.0, fase=0.01); b.quader(x - 0.12, PY[1] + 0.045, zp + 0.255, 0.24, 0.11, 0.03, 'quader', 1.05, fase=0.008)
        f = ton('#cdbb98')
        b.kugel((x, PY[1] + 0.052, 0.225), 0.052, 'werkstein', f * 1.2, 11, 6, (1.05, 0.55, 1.0), 0.03)
        for i in range(11):       # Mähne
            q_ = i / 11 * 2 * np.pi
            b.kugel((x + np.cos(q_) * 0.052, PY[1] + 0.058, 0.225 + np.sin(q_) * 0.052), 0.020, 'werkstein', f, 6, 3, (1, .7, 1))
        b.kugel((x, PY[1] + 0.022, 0.215), 0.024, 'werkstein', f * 1.25, 8, 4, (1.1, 0.9, 0.8))
        t_ = np.linspace(0, 1, 7)
        b.rohr([(x, PY[1] + 0.006 - 0.10 * q, 0.200 - 0.14 * q * q) for q in t_], (0.009, 0.008, 0.010, 0.014), 'wasser', 6, 6, 1.0, v=(.1, .9), deckel=False)
        for r_ in (0.030, 0.050):
            b.dreh((x, PY[1] - 0.095, zw + 0.002), [(r_, 0), (r_ + 0.006, 0.005), (r_ + 0.012, 0)], 'wasser', 11, 1.0, v=(.2, .4))
    # ---- Zuber mit Stoffhimmel, Pfosten vorn, Liegen, Handtücher, Krüge, Kübelpflanzen ----
    zuber(b, -0.70, -1.21, zp, 0.125, 0.125, 0, SALBEI)
    zuber(b, 0.70, -1.21, zp, 0.125, 0.125, 0, OCKER)
    for x in (-1.36, -0.36, 0.36, 1.36):
        b.quader(x - 0.055, -1.445, zp - .02, 0.11, 0.11, 0.32, 'werkstein', hell); b.quader(x - 0.07, -1.46, zp + 0.30, 0.14, 0.14, 0.03, 'quader', 1.05, fase=0.010)
        b.dreh((x, -1.39, zp + 0.33), [(0.020, 0), (0.030, 0.012), (0.052, 0.045), (0.055, 0.06), (0.045, 0.062)], 'werkstein', 11, hell, v=(.1, .9))
        b.busch(x, -1.39, zp + 0.40, 0.05, 0.05, 0.05, ton('#e8d9a0'), 7)
    for x0, x1 in ((-1.30, -0.42), (0.42, 1.30)):       # Hecke zwischen den Pfosten
        hecke(b, x0, x1, -1.455, -1.335, zp, 0.17)
    for s in (-1, 1):
        for i in range(2):           # Liegen am Becken
            with b.an(s * 0.775, -0.70 + i * 0.36, zp, 90 * s):
                b.balken((-0.13, 0, 0.055), (0.13, 0, 0.055), 0.11, 0.018, 1.5)
                for x in (-0.11, 0.11):
                    for y in (-0.04, 0.04):
                        b.balken((x, y, 0), (x, y, 0.05), 0.016, farbe=1.4)
                b.viereck((-0.12, -0.045, 0.067), (0.06, -0.045, 0.067), (0.06, 0.045, 0.067), (-0.12, 0.045, 0.067), 'tuch', (0, .2), (.1, .5), (0.98, 0.95, 0.88) if i else SALBEI)
                ballen(b, (0.09, -0.04, 0.083), (0.09, 0.04, 0.083), 0.018, (0.98, 0.95, 0.88))
        krug(b, s * 0.80, -0.16, zp, 0.12, '#b8693f'); krug(b, s * 0.74, -0.10, zp, 0.09, '#c08a5a')
        x, y = s * 0.46, 0.30           # Bäumchen in Töpfen neben dem Eingang
        b.dreh((x, y, zp), [(0.045, 0), (0.062, 0.06), (0.068, 0.10), (0.074, 0.105), (0.072, 0.12), (0.058, 0.11)], 'glatt', 12, ton('#b8693f'), v=(.1, .9))
        b.rohr([(x, y, zp + 0.10), (x, y, zp + 0.26)], 0.011, 'rinde', 6, 1, v=(.1, .6), deckel=False)
        busch_kugel(b, x, y, zp + 0.32, 0.085, 12)
    b.rauch.append(b.ort(-0.20, -0.42, 0.23)); b.rauch.append(b.ort(0.26, -0.62, 0.23))
    b.wimpelmast(-1.18, -0.90, 0.80, 1.10, 0.008)
    return b


MODELLE['badehaus'] = badehaus
FELDER['badehaus'] = 3
