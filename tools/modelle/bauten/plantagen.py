"""Pflanzer-Höfe (3 × 3): Gewürz-, Kakao- und Baumwollplantage. Die Felder selbst liegen im Spiel ringsum, hier steht nur der Hof.

Gleiche Regeln wie modelle.py (Vorderseite −y, Boden z = 0, ein Feld = 1). Haus hinten links, Scheune hinten rechts, vorne der Arbeitshof:
ockergelbes Steinhaus mit Bogengang und Trockenmatten · Pfahlhaus mit Strohdach und Trockenboden unter dem Schiebedach · weißes Bretterhaus mit
Säulenvorbau, Baumwollpresse und Ballen.
"""
import numpy as np
from .baukasten import ton, einheit, Werk
from .modelle import MODELLE, FELDER, OCKER, NUSS, SALBEI, LEINEN, ring, boden, krug
from .werkstaetten import mauer, oeffnung, tisch, liegefass, rundmauer, STAHL, MESSING, KUPFER

V3 = np.array
HOLZ = 1.0


# ---------------------------------------------------------------------------------------------------- Pflanzen
def blatt(b, p, d, lang, breit, farbe, haeng=0.35, teile=2, falz=0.20, spitz=0.8, kipp=0.0):
    """Gewölbtes Blatt mit Mittelfalz, von beiden Seiten sichtbar; d = Richtung am Stiel, haeng = wie stark es sich neigt."""
    p, d = V3(p, float), einheit(V3(d, float))
    s = np.linspace(0, 1, teile + 1)
    M = p + d * (lang * s)[:, None] - V3([0, 0, 1.0]) * (haeng * lang * s * s)[:, None]
    t = einheit(np.gradient(M, axis=0))
    q = np.cross(t, [0, 0, 1.0]); q = einheit(q + 1e-6) + V3([0, 0, 1.0]) * kipp
    n = einheit(np.cross(q, t))
    w = breit / 2 * np.sin(np.pi * np.clip(0.10 + 0.90 * s, 0, 1) ** spitz)
    c = np.asarray(farbe, float) * np.ones(3)
    P = np.stack([M - q * w[:, None] + n * (falz * w)[:, None], M, M + q * w[:, None] + n * (falz * w)[:, None]])
    C = np.stack([c * 1.0, c * 0.78, c * 1.0])[:, None] * np.ones((1, teile + 1, 1)) * np.linspace(0.8, 1.05, teile + 1)[None, :, None]
    N = np.broadcast_to(n, P.shape)
    b.gitter(P, (s * lang)[None], V3([[.1], [.5], [.9]]), 'glatt', C, normal=N * 0.8 + [0, 0, 0.35])
    b.gitter(P - n * 0.0012, (s * lang)[None], V3([[.1], [.5], [.9]]), 'glatt', C * 0.72, normal=-N)


def palme(b, x, y, h=1.35, neig=(0.12, -0.05), wedel=11, m=1.0, nuesse=True):
    """Kokospalme: geringelter Stamm, Wedel aus einzelnen Fiedern."""
    P = [V3([x + neig[0] * s ** 1.6, y + neig[1] * s ** 1.6, -0.05 + (h + 0.05) * s]) for s in np.linspace(0, 1, 6)]
    b.rohr(P, (0.050 * m, 0.036 * m, 0.030 * m, 0.027 * m, 0.026 * m), 'rinde', 8, 13, (0.95, 0.90, 0.80), v=(.05, .9), deckel=False, unruhe=0.045)
    o = P[-1]
    b.kugel(o, 0.042 * m, 'rinde', 0.75, 7, 4)
    for i in range(wedel):
        a = i * 2.399963 + 0.4
        hoch = 0.95 - 1.15 * (i / wedel)
        d = einheit(V3([np.cos(a), np.sin(a), hoch]))
        l, hh = (0.52 + 0.08 * b.r.random()) * m, 0.62 + 0.35 * b.r.random()
        s = np.linspace(0, 1, 13)
        M = o + d * (l * s)[:, None] - V3([0, 0, 1.0]) * (hh * l * s ** 2)[:, None]
        t = einheit(np.gradient(M, axis=0)); q = einheit(np.cross(t, [0, 0, 1.0])); n = np.cross(q, t)
        c = ton(('#6f8b3c', '#5c7a34', '#7f9440', '#667f38')[i % 4]) * b.r.uniform(0.85, 1.1)
        if i >= wedel - 2:
            c = ton('#a08a52')
        b.rohr(M[::3], (0.008 * m, 0.003 * m), 'glatt', 4, 4, c * 0.9, v=(.2, .8), deckel=False)
        K, N = [], []
        for k in range(1, 13):
            br = 0.165 * m * np.sin(np.pi * (0.16 + 0.80 * s[k])) ** 0.8
            for sg in (-1, 1):
                e = M[k] + q[k] * sg * br + t[k] * br * 0.55 - V3([0, 0, 1.0]) * br * (0.30 + 0.3 * b.r.random())
                f0, f1 = M[k] - t[k] * 0.017 * m, M[k] + t[k] * 0.017 * m
                for fl in (1, -1):
                    K.append([[f0, f1], [e - t[k] * .005, e + t[k] * .005]]); N.append(n[k] * fl + [0, 0, 0.3])
        K = V3(K); nn = V3(N)[:, None, None]
        b.viele(K, V3([[[0, .02], [0, .02]]] * len(K)), V3([[[.3, .3], [.6, .6]]] * len(K)), 'glatt', np.clip(c * V3([1.0, 0.72])[np.arange(len(K)) % 2][:, None], 0, 1), N=np.broadcast_to(nn, K.shape))
    if nuesse:
        for i in range(5):
            a = i * 1.26 + .3
            b.kugel(o + V3([np.cos(a) * 0.05, np.sin(a) * 0.05, -0.045]) * m, 0.027 * m, 'glatt', ton(('#7d8a3a', '#8a6a35')[i % 2]), 6, 4, (1, 1, 1.15))


def banane(b, x, y, m=1.0, n=8, frucht=True):
    """Bananenstaude: Scheinstamm, große überhängende Blätter, Fruchtstand."""
    b.rohr([(x, y, -0.03), (x + .01 * m, y, 0.16 * m), (x + 0.015 * m, y + .005, 0.34 * m)], (0.036 * m, 0.029 * m, 0.018 * m), 'glatt', 7, 4, ton('#8f9a55'), v=(.1, .9), deckel=False, unruhe=0.05)
    for i in range(n):
        a = i * 2.399963 + x * 7
        hoch = 1.7 - 1.35 * i / n
        blatt(b, (x + 0.015 * m, y, (0.33 - 0.010 * i) * m), (np.cos(a), np.sin(a), hoch), (0.40 + 0.06 * b.r.random()) * m, 0.150 * m, ton(('#7fa03f', '#6c9038', '#8dab4a')[i % 3]) * b.r.uniform(.85, 1.05), 0.55 + 0.35 * i / n, 6, 0.25, 0.62)
    if frucht:
        for k in range(3):
            for i in range(6):
                a = i / 6 * 6.28 + k * .5
                p = V3([x + 0.09 * m, y - 0.05 * m, (0.27 - 0.032 * k) * m])
                d = V3([np.cos(a), np.sin(a), 0.5])
                b.rohr([p + d * 0.012 * m, p + d * V3([1, 1, 1.2]) * 0.030 * m, p + d * V3([.9, .9, 2.4]) * 0.036 * m], (0.008 * m, 0.009 * m, 0.003 * m), 'glatt', 4, 2, ton(('#c9b33e', '#a3a83c', '#94a03a')[k]), v=(.2, .8), deckel=False)
        b.rohr([(x + .02 * m, y, 0.34 * m), (x + 0.075 * m, y - 0.04 * m, 0.33 * m), (x + 0.09 * m, y - 0.05 * m, 0.17 * m)], 0.008 * m, 'glatt', 5, 5, ton('#7c8a44'), v=(.2, .8), deckel=False)
        b.kugel((x + 0.09 * m, y - 0.05 * m, 0.155 * m), 0.017 * m, 'glatt', ton('#6b2f3a'), 6, 4, (1, 1, 1.7))


def kakaobaum(b, x, y, h=0.62, r=0.24, blaetter=95, fruechte=9):
    """Kakaobaum: krummer Stamm, hängende lange Blätter, Schoten direkt an Stamm und Ästen."""
    top = V3([x + 0.02, y - 0.015, h * 0.55])
    b.rohr([(x, y, -0.04), (x + 0.018, y + 0.01, h * 0.3), top], (0.034, 0.026, 0.022), 'rinde', 7, 4, (0.92, 0.85, 0.78), v=(.05, .9), deckel=False, unruhe=0.05)
    aeste = []
    for i in range(5):
        a = i * 1.257 + x * 3
        e = top + V3([np.cos(a) * r * 0.62, np.sin(a) * r * 0.62, h * 0.30 + 0.05 * (i % 2)])
        b.rohr([top, (top + e) / 2 + [0, 0, 0.02], e], (0.017, 0.007), 'rinde', 5, 3, (0.9, 0.82, 0.74), v=(.05, .8), deckel=False)
        aeste.append((top, e))
    m = top + V3([0, 0, h * 0.26])
    for i in range(7):
        a = i * 0.9
        b.kugel(m + V3([np.cos(a) * r * .42, np.sin(a) * r * .42, (.18 if i % 2 else -.12) * r]) * (i > 0), r * .52, 'laub', b.r.uniform(.50, .66), 7, 4, (1, 1, .85), .10)
    for i in range(blaetter):
        z = 1 - 1.55 * (i + 0.5) / blaetter
        a, q = i * 2.399963, np.sqrt(max(0, 1 - z * z))
        d = V3([np.cos(a) * q, np.sin(a) * q, z])
        p = m + d * V3([r, r, r * 0.80]) * b.r.uniform(0.62, 0.95)
        c = ton(('#5c7a38', '#6b8a40', '#77934a', '#526f34', '#947a42')[i % 5 if i % 11 else 4]) * (0.72 + 0.34 * (z + 0.55) / 1.55) * b.r.uniform(.88, 1.1)
        blatt(b, p, d * V3([1, 1, .55]) + V3([0, 0, 0.10]), b.r.uniform(0.095, 0.125), b.r.uniform(0.036, 0.046), c, 0.75, 2, 0.28)
    for i in range(fruechte):
        if i < 4:
            s = 0.25 + 0.20 * i
            a = i * 2.1 + 3.6
            p = V3([x + 0.015 * s, y, h * 0.55 * s]) + V3([np.cos(a), np.sin(a), 0]) * 0.036
        else:
            t, e = aeste[i % 5]
            p = t * 0.35 + e * 0.65 - V3([0, 0, 0.055])
        kakaoschote(b, p, (0.1 * np.cos(i), 0.1 * np.sin(i), 1), i, 0.95)


KAKAO = [ton('#c9882c'), ton('#a84e2c'), ton('#dba93a'), ton('#8f3b22'), ton('#c8742a'), ton('#9aa03a')]


def kakaoschote(b, p, achse=(1, 0, 0), i=0, m=1.0, seiten=6):
    """Gerippte Schote, etwa 0,075 lang."""
    a = einheit(V3(achse, float))
    l = 0.040 * m
    b.rohr([V3(p) - a * l, V3(p) - a * l * 0.55, V3(p), V3(p) + a * l * 0.6, V3(p) + a * l * 1.1], (0.005 * m, 0.017 * m, 0.0215 * m, 0.016 * m, 0.003 * m), 'glatt', seiten, 4, KAKAO[i % 6] * b.r.uniform(0.85, 1.1), v=(.1, .9), deckel=False, unruhe=0.05)


def schote(b, p, d, l=0.034, r=0.0065, farbe=ton('#b23218')):
    """Kleine spitze Pfefferschote."""
    p, d = V3(p, float), einheit(V3(d, float))
    b.rohr([p, p + d * l * .5, p + d * l + V3([0, 0, -.004])], (r * .8, r, r * .15), 'glatt', 3, 2, farbe, v=(.2, .8), deckel=False)


SCHOTEN = [ton('#a5341a'), ton('#b8481f'), ton('#8c2a16'), ton('#c4662a')]


def schotenschnur(b, x, y, z, lang=0.24, n=17, r=0.026):
    """Aufgefädelte Schoten, hängt von oben herab."""
    b.rohr([(x, y, z + 0.012), (x, y, z - lang)], 0.003, 'seil', 4, 1, 0.8, v=(.2, .8), deckel=False)
    for i in range(n):
        a = i * 2.399963 + x * 31
        zz = z - 0.012 - lang * (i / n)
        d = V3([np.cos(a), np.sin(a), -0.75])
        schote(b, (x + np.cos(a) * r * .25, y + np.sin(a) * r * .25, zz), d, b.r.uniform(0.040, 0.052), 0.0115, SCHOTEN[i % 4] * b.r.uniform(.85, 1.1))


def rankpfahl(b, x, y, h=0.55, n=34):
    """Pfefferranke an einem Pfahl: Blätter ringsum, dazwischen kleine Rispen."""
    b.rohr([(x, y, -0.05), (x, y, h)], (0.015, 0.012), 'rinde', 6, 2, 0.9, v=(.1, .8))
    for i in range(n):
        a, z = i * 2.399963, 0.03 + (h - 0.02) * ((i + .5) / n) ** 0.85
        rr = 0.030 * (1.15 - 0.5 * z / h)
        blatt(b, (x + np.cos(a) * rr * .4, y + np.sin(a) * rr * .4, z), (np.cos(a), np.sin(a), 0.35), b.r.uniform(0.055, 0.080), b.r.uniform(0.044, 0.056), ton(('#5c8237', '#6d9340', '#4b7030')[i % 3]) * b.r.uniform(.85, 1.1), 0.7, 2, 0.2, 0.7)
        if i % 4 == 0:
            e = V3([x + np.cos(a + 1) * rr * 2.0, y + np.sin(a + 1) * rr * 2.0, z])
            b.rohr([e, e - [0, 0, 0.042]], (0.006, 0.003), 'glatt', 4, 1, ton(('#8c3a1c', '#5b6a2c')[i % 8 // 4]), v=(.2, .8), deckel=False)


# ---------------------------------------------------------------------------------------------------- Ware ausbreiten
def ausgebreitet(b, x0, x1, y0, y1, z, h, farbe, streifen='glatt', rillen=0, n=(16, 9), bunt=0.16, huegel=0.5):
    """Dünn ausgelegte Ware (Bohnen, Pulver): flache Häufchen oder Harkspuren, am Rand ungleichmäßig auslaufend, jede kleine Fläche etwas anders hell."""
    s, t = np.linspace(0, 1, n[0] + 1), np.linspace(0, 1, n[1] + 1)
    S, T = np.meshgrid(s, t)
    ph = b.r.uniform(0, 6.28, 6)
    rand = np.clip(np.minimum(np.minimum(S, 1 - S) * n[0], np.minimum(T, 1 - T) * n[1]) * 0.62 + b.r.uniform(-.12, .12, S.shape), 0, 1)
    rand[[0, -1]] = 0; rand[:, [0, -1]] = 0
    w = 0.5 + 0.5 * np.sin(S * rillen * 2 * np.pi) if rillen else 0.5 + 0.5 * np.sin(S * 11 + ph[0] + 1.3 * np.sin(T * 5 + ph[1])) * np.sin(T * 8 + ph[2])
    Z = z + h * rand * (1 - huegel + huegel * w + b.r.uniform(-0.10, 0.10, S.shape))
    j = b.r.uniform(-1, 1, (2,) + S.shape) * 0.28
    j[0][:, [0, -1]] = np.abs(j[0][:, [0, -1]]) * V3([1, -1]) * 1.6; j[1][[0, -1]] = np.abs(j[1][[0, -1]]) * V3([[1], [-1]]) * 1.6
    X = x0 + (S + j[0] / n[0]) * (x1 - x0)
    Y = y0 + (T + j[1] / n[1]) * (y1 - y0)
    c = np.asarray(farbe, float) * np.ones(3)
    C = c * ((0.74 + 0.30 * w) * (0.80 + 0.20 * rand) * (1 + b.r.uniform(-bunt, bunt, S.shape)))[..., None]
    P = np.stack([X, Y, Z], -1)
    N = einheit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); N = np.where(N[..., 2:] < 0, -N, N)
    hs = b.bild.hoehe(streifen)
    v = (Y - y0) / hs
    for i in range(n[1]):
        f = np.floor(v[i:i + 2].min())
        b.gitter(P[i:i + 2], X[i:i + 2] + i * .31, np.clip(v[i:i + 2] - f, 0, 1), streifen, C[i:i + 2], normal=N[i:i + 2])


def matte(b, x, y, l, t, winkel, farbe, h=0.024, bunt=0.16, streifen='glatt', beine=0.0, rillen=0):
    """Geflochtene Trockenmatte (mit beine = Höhe: auf einem niedrigen Holzgestell) mit ausgebreiteter Ware."""
    with b.an(x, y, beine or 0.012, winkel):
        hs = b.bild.hoehe('korb')
        k = max(1, int(np.ceil(t / hs)))
        for i in range(k):
            y0, y1 = -t / 2 + t * i / k, -t / 2 + t * (i + 1) / k
            b.viereck((-l / 2, y0, 0.012), (l / 2, y0, 0.012), (l / 2, y1, 0.012), (-l / 2, y1, 0.012), 'korb', (0, l), (0, t / k / hs), (1.0, 0.95, 0.82))
        for (p, q) in ring(b, -l / 2, l / 2, -t / 2, t / 2):
            b.balken((*p, 0.008), (*q, 0.008), 0.018, 0.022, 1.0, enden=False, streifen='bretter' if beine else 'korb')
        if beine:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.balken((sx * (l / 2 - .02), sy * (t / 2 - .015), -beine), (sx * (l / 2 - .02), sy * (t / 2 - .015), 0.0), 0.018, farbe=1.0)
        ausgebreitet(b, -l / 2 + 0.018, l / 2 - 0.018, -t / 2 + 0.018, t / 2 - 0.018, 0.013, h, farbe, streifen, rillen, (10, 6), bunt)


def kegel(b, x, y, z, r, h, farbe, streifen='glatt'):
    """Spitz aufgeschüttetes Gewürz."""
    b.dreh((x, y, z), [(r, 0), (r * 0.72, h * 0.34), (r * 0.36, h * 0.74), (r * .1, h * .97), (0.001, h)], streifen, 9, np.asarray(farbe), v=(.05, .95), unruhe=0.05)


def offener_sack(b, x, y, farbe, r=0.072, h=0.15, tuch=(0.86, 0.76, 0.58), z=0.0, spitz=0.05):
    b.sack(x, y, z, r, h, tuch, ('glatt', np.asarray(farbe) * .9))
    kegel(b, x, y, z + h * 0.72, r * 0.80, spitz, farbe)


def zaun(b, punkte, h=0.17, farbe=1.0, feld=0.24):
    """Lattenzaun aus runden Pfosten und zwei gespaltenen Riegeln."""
    for p, q in zip(punkte[:-1], punkte[1:]):
        p, q = V3([*p, 0.0]), V3([*q, 0.0])
        n = max(1, int(round(np.linalg.norm(q - p) / feld)))
        for i in range(n + 1):
            m = p + (q - p) * i / n
            if i < n or q is not None:
                hh = h * b.r.uniform(1.0, 1.15)
                b.rohr([m - [0, 0, .06], m + [b.r.normal(0, .006), b.r.normal(0, .006), hh]], (0.016, 0.013), 'rinde', 6, 1, farbe, v=(.1, .8), deckel=False)
                b.scheibe(m + [0, 0, hh], 0.014, 0.8, 'stirn', 6)
            if i < n:
                e = p + (q - p) * (i + 1) / n
                for z in (0.42, 0.85):
                    b.balken(m + [0, 0, h * z + b.r.uniform(-.008, .008)], e + [0, 0, h * z + b.r.uniform(-.008, .008)], 0.013, 0.024, farbe, enden=False, streifen='bretter')


def waage(b, x, y, z, winkel=0, h=0.17, m=1.0):
    """Balkenwaage aus Messing mit zwei Schalen."""
    with b.an(x, y, z, winkel, mass=m):
        b.blank((0, 0, 0), [(0.040, 0), (0.038, 0.008), (0.012, 0.018), (0.007, 0.03), (0.007, h - .02), (0.012, h - .01), (0.002, h + 0.018)], MESSING, 9)
        b.balken((-0.085, 0, h - .008), (0.085, 0, h + .004), 0.007, 0.011, MESSING, streifen='glatt', enden=False)
        for s, zz in ((-1, 0.055), (1, 0.070)):
            for a in (0, 2.1, 4.2):
                b.rohr([(s * 0.083, 0, h), (s * 0.083 + np.cos(a) * .034, np.sin(a) * .034, zz + .008)], 0.0015, 'glatt', 3, 1, MESSING * .8, v=(.2, .8), deckel=False)
            b.blank((s * 0.083, 0, zz), [(0.001, 0), (0.026, 0.002), (0.037, 0.010), (0.034, 0.010)], MESSING, 10)
        kegel(b, -0.083, 0, 0.060, 0.024, 0.018, ton('#c98a24'))


def ladewagen(b, x, y, winkel, l=0.62, br=0.30, rad=0.105):
    """Vierrädriger Leiterwagen, Deichsel nach −y. Ladefläche bei z = 0,17."""
    with b.an(x, y, 0, winkel):
        for i in range(4):
            xx = -br / 2 + br * (i + .5) / 4
            b.brettle((xx, -l / 2, 0.172), (xx, l / 2, 0.172), br / 4 * .96, 0.014, farbe=1.0)
        for yy in (-l * 0.33, l * 0.33):
            b.balken((-br / 2 - .05, yy, rad), (br / 2 + .05, yy, rad), 0.024, farbe=0.8)
            b.balken((-br / 2 + .03, yy, 0.145), (br / 2 - .03, yy, 0.145), 0.03, 0.036, 0.9)
            for s in (-1, 1):
                b.rad(s * (br / 2 + 0.035), yy, rad, rad, 'x', farbe=1.0)
        for s in (-1, 1):       # schräge Leitern als Seiten
            for z in (0.20, 0.33):
                w = 0.05 * (z - .17) / .16
                b.balken((s * (br / 2 + w), -l / 2 - .02, z), (s * (br / 2 + w), l / 2 + .02, z), 0.016, 0.022, 1.0, streifen='bretter')
            for yy in np.linspace(-l / 2 + .03, l / 2 - .03, 6):
                b.balken((s * (br / 2 - .004), yy, 0.165), (s * (br / 2 + 0.055), yy, 0.345), 0.013, farbe=1.0, streifen='bretter', enden=False)
        for yy in (-l / 2 - .01, l / 2 + .01):
            b.brettle((-br / 2, yy, 0.215), (br / 2, yy, 0.215), 0.075, 0.012, (0, np.sign(yy), 0), 1.0)
        b.balken((0, -l * 0.33, 0.12), (0, -l / 2 - 0.36, 0.035), 0.026, farbe=1.0, streifen='bretter')
        b.balken((-0.07, -l / 2 - 0.34, 0.042), (0.07, -l / 2 - 0.34, 0.042), 0.018, farbe=1.0, streifen='bretter')


# ---------------------------------------------------------------------------------------------------- Bauteile
def arkade(b, p, q, z0, z1, boegen, dick=0.07, streifen='putz', farbe=1.0, steine=0.04, steinfarbe=1.0):
    """Freistehende Bogenwand, auch von innen zu sehen. boegen = (Mitte, Breite, Boden, Kämpfer)."""
    with b.seite(p, q) as l:
        b.bogenwand(0, l, z0, z1, boegen, streifen, farbe, tief=dick, laibung=streifen, steine=steine, steinfarbe=steinfarbe)
        with b.an(l, dick, 0, 180):
            b.bogenwand(0, l, max(z0, 0.0), z1, [(l - o[0], *o[1:]) for o in boegen], streifen, np.asarray(farbe) * .8, tief=0.001, laibung=streifen, steine=0)


def gelaender(b, p, q, z, h=0.13, feld=0.055, farbe=1.0, streifen='bretter'):
    """Holzgeländer mit gedrechselten Stäben."""
    p, q = V3([*p, z], float), V3([*q, z], float)
    l = np.linalg.norm(q - p)
    b.balken(p + [0, 0, h], q + [0, 0, h], 0.026, 0.018, farbe, streifen=streifen); b.balken(p + [0, 0, 0.022], q + [0, 0, 0.022], 0.018, 0.016, farbe, streifen=streifen, enden=False)
    n = max(1, int(round(l / feld)))
    for i in range(n + 1):
        m = p + (q - p) * i / n
        dick = i in (0, n)
        b.balken(m, m + [0, 0, h + (.012 if dick else 0)], 0.026 if dick else 0.012, farbe=np.asarray(farbe) * (1 if dick else .92), streifen=streifen, enden=dick)


def treppe(b, x, y0, y1, z, br=0.30, stufen=3, streifen='bretter', wangen=True):
    """Freitreppe von vorn (y0, Boden) nach hinten (y1, Höhe z)."""
    for i in range(stufen):
        zz = z * (i + 1) / (stufen + 1)
        ya = y0 + (y1 - y0) * i / stufen
        if streifen == 'bretter':
            b.brettle((x - br / 2, ya + (y1 - y0) / stufen / 2, zz), (x + br / 2, ya + (y1 - y0) / stufen / 2, zz), (y1 - y0) / stufen * 1.05, 0.020, farbe=1.0)
        else:
            b.quader(x - br / 2, ya, -0.1, br, y1 - ya, zz + 0.1, 'quader', b.r.uniform(.88, 1.0), fase=0.007, boden=False)
    if wangen and streifen == 'bretter':
        for s in (-1, 1):
            b.balken((x + s * br / 2, y0 - .01, 0.0), (x + s * br / 2, y1, z - .03), 0.022, 0.055, 0.9)


def gaube(b, x, y, z, br=0.24, h=0.20, tief=0.30, dach='ziegel', farbe=1.0, wand='putz', wandfarbe=1.0, bild=1, laden=None, dachfarbe=1.0, first=0.11):
    """Dachgaube nach vorn (−y): Front mit Fenster bei y, reicht um tief ins Dach."""
    b.wand(x - br / 2, x + br / 2, z, z + h, wand, wandfarbe, y=y, raster=.3)
    for s in (-1, 1):
        a, c = ((x + br / 2, y), (x + br / 2, y + tief)) if s > 0 else ((x - br / 2, y + tief), (x - br / 2, y))
        with b.seite(a, c) as l:
            b.wand(0, l, z, z + h, wand, np.asarray(wandfarbe) * .95, raster=.3)
    b.giebel(x - br / 2, x + br / 2, z + h, first - .01, wand, wandfarbe, y=y)
    b.fenster(x, z + 0.035, br * 0.56, h * 0.72, bild, 0.0, y=y - .004, rahmen=0.016, laden=laden)
    b.satteldach(x - br / 2, x + br / 2, y, y + tief, z + h + .01, z + h + first + .015, dach, 'y', 0.035, 0.035, dachfarbe, durch=0.002, sparren=False, breite=0.05, reihe=0.06, moos=.2)


# ---------------------------------------------------------------------------------------------------- Gewürzplantage
CURCUMA, PAPRIKA, ZIMT, PFEFFER, KARDAMOM, MUSKAT, SAFRAN = ton('#cf952c'), ton('#a13f1c'), ton('#94613a'), ton('#4a3c33'), ton('#8b9355'), ton('#7a5236'), ton('#bd6a2c')


def gewuerzplantage():
    b = Werk(211)
    boden(b, -1.44, 1.44, -1.44, 0.40, 'schotter', (1.0, 0.86, 0.66), saat=51, n=(14, 14))
    ocker, stein = (1.0, 0.74, 0.40), (1.0, 0.95, 0.86)
    # ---- Haus: unten Bogengang aus ockergelbem Putz, darüber Terrasse mit Holzgeländer und Obergeschoss mit Walmdach ----
    x0, x1, yb, yo, y1 = -1.34, 0.10, 0.02, 0.32, 1.22
    h1, zt, zf = 0.50, 0.90, 1.36
    b.quader(x0 - .02, yb - .02, -0.45, x1 - x0 + .04, y1 - yb + .04, 0.48, 'bruchstein', 1.0)
    l = x1 - x0
    m4 = [(l * (i + .5) / 4, 0.27, 0.03, 0.26) for i in range(4)]
    arkade(b, (x0, yb), (x1, yb), 0.0, h1, m4, 0.07, 'putz', ocker, 0.040, stein)
    for p, q in (((x1, yb), (x1, yo)), ((x0, yo), (x0, yb))):
        arkade(b, p, q, 0.0, h1, [(0.15, 0.19, 0.03, 0.28)], 0.07, 'putz', ocker, 0.036, stein)
    b.viereck((x0, yb, 0.032), (x1, yb, 0.032), (x1, yo, 0.032), (x0, yo, 0.032), 'werkstein', (0, l), (0, .95), 0.80)
    b.viereck((x0, yo, h1 - .01), (x1, yo, h1 - .01), (x1, yb, h1 - .01), (x0, yb, h1 - .01), 'bretter', (0, l), (0.02, .98), 0.5)
    b.tafel((x0, yb, h1), (x1, yb, h1), (x1, yo, h1), (x0, yo, h1), 'werkstein', (0, l), (0, .95), 0.95, teile=(4, 1))
    H = (x0, x1, yo, y1)
    f = lambda x, z, br=.17, h=.23, **k: dict(art='fenster', x=x, b=br, z=z, h=h, bild=2, sturz=False, **k)  # noqa: E731
    mauer(b, H, 0.0, h1, {0: [dict(art='tuer', x=m4[1][0], b=0.27, z=0.032, h=0.38, bild=1, stufe=False), f(m4[0][0], .13), f(m4[2][0], .13), f(m4[3][0], .13)],
                          1: [f(.28, .15), f(.62, .15)], 3: [f(.28, .15), f(.62, .15)], 2: [f(.3, .15), f(.72, .15), dict(art='tuer', x=1.14, b=0.25, z=0.032, h=0.36)]}, 'putz', ocker, ecken=(1, 2, 3, 0), eckfarbe=stein)
    b.quader(x0 - .025, yb - .025, h1 - .012, l + .05, 0.05, 0.034, 'quader', stein, fase=0.007)
    for s, xx in ((-1, x0 - .025), (1, x1 - .025)):
        b.quader(xx, yb + .025, h1 - .012, 0.05, yo - yb, 0.034, 'quader', stein, fase=0.007)
    for (p, q) in ring(b, *H)[1:]:
        with b.seite(p, q) as ll:
            b.quader(-.012, -.014, h1 - .008, ll + .024, 0.02, 0.03, 'quader', stein, fase=0.004)
    # Obergeschoss mit grünen Läden und Terrassentür
    mauer(b, H, h1, zt, {0: [dict(art='tuer', x=.36, b=0.21, z=h1 + .012, h=0.32, bild=0, stufe=False), f(.80, h1 + .10, .16, .20, laden=True), f(1.18, h1 + .10, .16, .20, laden=True)],
                         1: [f(.28, h1 + .1, .16, .2, laden=True), f(.62, h1 + .1, .16, .2, laden=True)], 3: [f(.28, h1 + .1, .16, .2, laden=True), f(.62, h1 + .1, .16, .2, laden=True)],
                         2: [f(x, h1 + .1, .16, .2, laden=True) for x in (.3, .72, 1.14)]}, 'putz', ocker, ecken=(0, 1, 2, 3), eckfarbe=stein)
    gelaender(b, (x0 + .015, yb + .012), (x1 - .015, yb + .012), h1 + .02, 0.125)
    gelaender(b, (x0 + .015, yb + .03), (x0 + .015, yo - .02), h1 + .02, 0.125); gelaender(b, (x1 - .015, yb + .03), (x1 - .015, yo - .02), h1 + .02, 0.125)
    b.walmdach(*H, zt + .03, zf, 0.42, 'ziegel', 0.085, (0.98, 0.86, 0.68), durch=0.010, moos=0.12, breite=0.095, reihe=0.110, sparren=False)
    b.schornstein(-0.98, 0.98, 0.95, 1.38, 0.15, 0.13, 'putz', toepfe=0, farbe=(1.0, .86, .62), rauch=False)
    b.wimpelmast(x0 + l * .60, (yo + y1) / 2, zf - .04, zf + .27, 0.007)
    # Auf der Terrasse: Schalen mit Gewürz und Schnüre am Geländer
    for i, c in enumerate((CURCUMA, SAFRAN, KARDAMOM)):
        b.korb(-0.42 + i * .17, 0.165, h1 + .001, 0.068, 0.035); kegel(b, -0.42 + i * .17, 0.165, h1 + .026, 0.056, 0.034, c)
    for i in range(6):
        schotenschnur(b, x0 + .10 + i * .072, yb - .004, h1 + .135, 0.17, 10, 0.022)
    # ---- Trockenscheune: Pfosten, Strohdach, darunter hängen Schoten und Zimtbündel ----
    S = (0.42, 1.36, 0.16, 1.16)
    zs, zg = 0.60, 1.04
    for x in (S[0] + .03, (S[0] + S[1]) / 2, S[1] - .03):
        for y in (S[2] + .03, S[3] - .03):
            b.quader(x - .04, y - .04, -.2, .08, .08, .235, 'quader', .92, fase=.006)
            b.balken((x, y, .03), (x, y, zs - .015), 0.046, farbe=1.0, streifen='bretter')
            for s in (-1, 1):
                if S[0] < x + s * .12 < S[1]:
                    b.balken((x, y, zs - .14), (x + s * .11, y, zs - .03), 0.026, farbe=1.0, streifen='bretter')
    for y in (S[2] + .03, S[3] - .03):
        b.balken((S[0] - .05, y, zs - .01), (S[1] + .05, y, zs - .01), 0.046, 0.05, 1.0, streifen='bretter')
    for x in (S[0] + .03, S[1] - .03):
        b.balken((x, S[2], zs - .01), (x, S[3], zs - .01), 0.042, 0.046, 1.0, streifen='bretter')
    with b.seite((S[1], S[3]), (S[0], S[3])) as ll:
        b.bretterwand(0, ll, 0.02, zs - .02, .075, 1.0)
        with b.an(ll, 0.012, 0, 180):
            b.bretterwand(0, ll, 0.02, zs - .02, .075, .7)
    for s, (p, q) in ((1, ring(b, *S)[1]), (-1, ring(b, *S)[3])):
        with b.seite(p, q) as ll:
            b.bretterwand(0, ll, zs + .0, zs, .075, .95, oben=lambda x, ll=ll: zs + (zg - zs - .035) * (1 - abs(x - ll / 2) / (ll / 2)))
    b.satteldach(*S, zs + .03, zg, 'stroh', 'x', 0.10, 0.08, (0.95, 0.86, 0.66), sparren=False, breite=0.118, reihe=0.122, moos=0.0, wirr=1.5, dick=0.026)
    for k, y in enumerate((S[2] - .012, S[2] + .24)):
        b.rohr([(S[0] - .02, y, zs - .055), (S[1] + .02, y, zs - .055)], 0.009, 'bretter', 5, 2, 1.0, v=(.1, .2))
        for i in range(11 if k == 0 else 6):
            x = S[0] + .055 + i * (S[1] - S[0] - .11) / (10 if k == 0 else 5)
            if k == 0 and i in (3, 7):      # Zimtstangen
                for j in range(9):
                    a = j * 2.4
                    q = .020 * np.sqrt(j / 9)
                    b.rohr([(x + np.cos(a) * q, y + np.sin(a) * q, zs - .075), (x + np.cos(a) * q * 1.2, y + np.sin(a) * q * 1.2, zs - .27 - .01 * (j % 3))], 0.0075, 'glatt', 5, 1, ZIMT * b.r.uniform(.8, 1.15), v=(.2, .8))
                b.dreh((x, y, zs - .17), [(0.027, 0), (0.030, 0.01), (0.027, 0.02)], 'seil', 7, .9, v=(.1, .9))
                continue
            schotenschnur(b, x, y, zs - .06, 0.25 if k == 0 else .22, 12 if k == 0 else 6, 0.030)
    # Säcke und Fässer in der Scheune
    for i, (x, y) in enumerate(((.56, .98), (.72, 1.02), (.62, .86), (1.22, 1.0), (1.20, .84))):
        b.sack(x, y, .0, .078, .17, (.84, .74, .56) if i % 2 else (.76, .66, .48))
    b.fass(1.02, 1.0, 0, .08, .19); b.fass(.88, .98, 0, .078, .18)
    # ---- Trockenmatten im Hof: jede in einer anderen Farbe ----
    felder = [(0.42, -.30, PAPRIKA), (0.86, -.28, CURCUMA), (1.24, -.32, KARDAMOM), (0.44, -.68, ZIMT), (0.85, -.70, SAFRAN), (1.25, -.71, PFEFFER), (0.43, -1.07, CURCUMA), (0.85, -1.09, PAPRIKA)]
    for i, (x, y, c) in enumerate(felder):
        w = b.r.uniform(-5, 5)
        hoch = .055 if i in (0, 1, 2) else 0.0
        matte(b, x, y, .37 if x < 1.1 else .32, .30, w, c, .028, .17, beine=hoch, rillen=(0, 4, 3, 0, 4, 3, 5, 0)[i])
        if c is PAPRIKA:
            for _ in range(26):
                a = b.r.uniform(0, 6.28)
                schote(b, (x + b.r.uniform(-.15, .15), y + b.r.uniform(-.115, .115), hoch + .036), (np.cos(a), np.sin(a), 0), .038, .0085, SCHOTEN[b.r.integers(0, 4)])
        if c is ZIMT:
            for _ in range(20):
                a = b.r.normal(0, .25)
                p, d = V3([x + b.r.uniform(-.13, .10), y + b.r.uniform(-.11, .11), .036]), V3([np.cos(a), np.sin(a), 0]) * .045
                b.rohr([p - d, p + d], .0085, 'glatt', 5, 1, ZIMT * b.r.uniform(.8, 1.25), v=(.2, .8))
    # Holzrechen auf der Matte, Korb daneben
    b.balken((0.98, -1.02, .03), (1.32, -1.18, .05), .012, farbe=1.0, streifen='bretter'); b.balken((.955, -1.07, .035), (1.005, -.97, .035), .016, farbe=1.0, streifen='bretter')
    b.korb(1.24, -1.06, 0, .085, .09, True); b.haufen(1.24, -1.06, .06, .055, .03, 10, 'glatt', [KARDAMOM, KARDAMOM * .8], .022)
    # ---- Verkaufstisch links vorn: Waage, Schalen, offene Säcke ----
    tisch(b, -0.72, -0.40, .56, .24, .20, 4, 1.0)
    waage(b, -0.88, -0.40, .201, 14, m=1.05)
    for i, c in enumerate((PAPRIKA, CURCUMA, PFEFFER, SAFRAN)):
        x, y = -.70 + (i % 2) * .125 + .02 * (i // 2), -.455 + (i // 2) * .115
        b.dreh((x, y, .201), [(.026, 0), (.044, .014), (.052, .026), (.048, .027), (.038, .016)], 'glatt', 10, ton('#c9b48e'), v=(.1, .9)); kegel(b, x, y, .219, .042, .034, c)
    krug(b, -.485, -.36, .201, .09, '#9a5c38')
    for i, (c, x, y) in enumerate(((CURCUMA, -1.02, -.66), (PAPRIKA, -.84, -.70), (ZIMT, -.66, -.68), (KARDAMOM, -.48, -.71))):
        offener_sack(b, x, y, c, .078, .15, (.88, .78, .60) if i % 2 else (.80, .70, .52))
    # ---- Kollergang: runder Mahltrog mit stehendem Läuferstein ----
    kx, ky = -0.98, -1.06
    b.dreh((kx, ky, -.05), [(.225, 0), (.235, .05), (.230, .145), (.215, .155), (.190, .152), (.182, .115), (.001, .112)], 'werkstein', 18, 0.92, v=(.05, .95))
    b.dreh((kx, ky, .064), [(.180, 0), (.150, .007), (.105, .009), (.06, .0)], 'glatt', 18, ZIMT * 1.1, v=(.2, .8), unruhe=.03)
    b.rohr([(kx, ky, .04), (kx, ky, .36)], .022, 'bretter', 8, 1, .9, v=(.05, .22))
    with b.an(kx, ky, 0, 24):
        b.balken((-.05, 0, .195), (.52, 0, .235), .030, farbe=1.0, streifen='bretter')
        with b.an(.125, 0, .185, 0, neig=90):
            b.dreh((0, 0, -.036), [(.02, 0), (.115, .0), (.122, .010), (.122, .062), (.115, .072), (.02, .072)], 'werkstein', 16, 1.0, v=(.05, .95))
            for zz in (-.037, .037):
                b.scheibe((0, 0, zz), .034, .55, 'bretter', 8, (0, 0, np.sign(zz)))
    # ---- Handkarren mit Säcken, Pfefferranken, Palme, Banane, Zaun ----
    b.handkarren(-0.28, -1.05, 16, .40)
    with b.an(-0.28, -1.05, 0, 16):
        for i, (x, y) in enumerate(((-.055, -.10), (.06, -.06), (-.05, .06), (.055, .10))):
            offener_sack(b, x, y, (SAFRAN, PFEFFER, CURCUMA, PAPRIKA)[i], .058, .115, (.86, .76, .58), .142, .030)
    for i, y in enumerate((-.62, -.34, -.06)):
        rankpfahl(b, -1.33, y, .52 + .04 * (i % 2), 23)
    b.rohr([(-1.33, -.66, .50), (-1.33, -.02, .50)], .008, 'rinde', 5, 2, .9, v=(.1, .8))
    palme(b, 0.27, 1.06, 1.50, (0.22, -0.10), 11, 0.86)
    banane(b, 1.30, -.03, .95)
    zaun(b, [(-1.41, -.86), (-1.41, -1.41), (-.62, -1.41)]); zaun(b, [(.56, -1.41), (1.41, -1.41), (1.41, -.94)])
    for x, y in ((-1.38, 0.0), (-1.36, -.78), (.34, 1.28), (1.40, .10), (.62, -1.36), (.20, -.12)):
        b.gras(x, y, 0, .06, .09, 12)
    return b


MODELLE['gewuerzplantage'] = gewuerzplantage
FELDER['gewuerzplantage'] = 3


# ---------------------------------------------------------------------------------------------------- Kakaoplantage
BOHNE = ton('#8a5c3a')


def schale(b):
    """Halbe Schote, offen nach oben: Außenwand in Fruchtfarbe, heller Rand."""
    l = np.linspace(0, 2 * np.pi, 11)
    c = KAKAO[int(b.r.integers(0, 6))]
    P = np.stack([np.c_[np.cos(l) * a, np.sin(l) * q, np.full_like(l, z)] for a, q, z in ((.018, .008, 0), (.044, .021, .008), (.054, .027, .021), (.043, .020, .022), (.001, .001, .014))])
    C = V3([c * .7, c, c, ton('#e8d3a6'), ton('#c9a878')])[:, None] * np.ones((1, 11, 1))
    b.gitter(P, l[None] * .03, V3([[.1], [.3], [.5], [.7], [.9]]), 'glatt', C, um=True)


def kakaohaelfte(b, x, y, z, winkel, m=1.0):
    """Aufgeschlagene Schote: Schale mit weißen Bohnen im Fruchtfleisch."""
    with b.an(x, y, z, winkel, mass=m):
        schale(b)
        for i in range(6):
            b.kugel(((i % 3 - 1) * 0.021, (i // 3 - .5) * 0.016, 0.020), 0.0095, 'glatt', (0.90, 0.82, 0.68), 5, 2, (1.2, .9, .7))


def bananenblatt(b, x, y, z, winkel, l=0.36, br=0.13, farbe=ton('#7f9a42')):
    a = np.radians(winkel)
    blatt(b, (x - np.cos(a) * l / 2, y - np.sin(a) * l / 2, z), (np.cos(a), np.sin(a), 0.22), l, br, farbe, 0.24, 5, 0.18, 0.7)


def kakaoplantage():
    b = Werk(227)
    boden(b, -1.44, 1.44, -1.44, 0.45, 'schotter', (0.86, 0.68, 0.52), saat=57, n=(14, 14))
    # ---- Pflanzerhaus auf Pfählen: senkrechte Bretter, tiefe Veranda, großes Strohdach mit Walm ----
    x0, x1, yv, y0, y1 = -1.32, 0.04, 0.06, 0.36, 1.20
    zb, zt, zf = 0.24, 0.74, 1.34
    l = x1 - x0
    warm = (1.0, 0.86, 0.68)
    zw = zt - .105         # Wandhöhe: bleibt unter dem tief gezogenen Strohdach
    for x in np.linspace(x0 + .06, x1 - .06, 5):
        for y in (yv + .05, y0 + .05, (y0 + y1) / 2 + .05, y1 - .06):
            b.quader(x - .055, y - .055, -.35, .11, .11, .41, 'bruchstein', .95)
            b.balken((x, y, .05), (x, y, zb - .03), 0.055, farbe=1.0)
    for y in (yv + .05, y1 - .06):
        b.balken((x0 - .02, y, zb - .035), (x1 + .02, y, zb - .035), 0.05, 0.055, 1.0)
    for x in (x0 + .02, x1 - .02):
        b.balken((x, yv, zb - .035), (x, y1, zb - .035), 0.05, 0.055, 1.0)
    b.viereck((x0, y1, zb - .06), (x1, y1, zb - .06), (x1, yv, zb - .06), (x0, yv, zb - .06), 'bretter', (0, l), (0, 1), .4)
    for i in range(6):
        y = yv + (y0 - yv + .02) * (i + .5) / 6
        b.brettle((x0 - .02, y, zb), (x1 + .02, y, zb), (y0 - yv) / 6 * 1.03, .022, farbe=1.0)
    # Vorräte unter dem Haus
    for i, x in enumerate((-1.12, -.86, -.30)):
        b.fass(x, .26 + .05 * i, -.0, .065, .15)
    H = (x0, x1, y0, y1)
    tueren, fens = {0: [(l * .5, .24, .36)]}, {0: [l * .19, l * .81], 1: [.26, .60], 2: [.30, .70, 1.10], 3: [.26, .60]}
    for i, (p, q) in enumerate(ring(b, *H)):
        with b.seite(p, q) as ll:
            b.wand(0, ll, zb - .03, zw, 'balken', .5, raster=.4)
            b.bretterwand(0, ll, zb - .02, zw, .068, warm, y=-.004)
            for x in (.02, ll - .02):
                b.balken((x, -.012, zb - .02), (x, -.012, zw), .044, .04, 1.0)
            for z in (zb + .005, zw - .02):
                b.balken((0, -.014, z), (ll, -.014, z), .04, .034, 1.0, hoch=(0, 0, 1), enden=False)
            for x, br, h in tueren.get(i, []):
                b.tuer(x, zb, br - .04, h - .02, 0, 0, y=-.020, pfosten=.034, stufe=False)
            for x in fens[i]:
                b.fenster(x, zb + .13, .17, .22, 2, 0, y=-.020, rahmen=.022, laden=True)
    # Dach zieht vorne tief über die Veranda
    dach = dict(art='stroh', farbe=(0.80, 0.68, 0.48), breite=0.122, reihe=0.126, moos=0.10, wirr=1.6, dick=0.028)
    b.walmdach(x0, x1, yv, y1, zt - .06, zf, 0.40, ueber=0.10, sparren=False, **dach)
    px = np.linspace(x0 + .03, x1 - .03, 5)
    for i, x in enumerate(px):
        b.rohr([(x, yv + .035, zb), (x + b.r.normal(0, .006), yv + .035, (zb + zt) / 2), (x, yv + .035, zt - .06)], .021, 'rinde', 7, 2, 1.0, v=(.1, .8))
        for s in (-1, 1):
            if x0 < x + s * .1 < x1:
                b.balken((x, yv + .035, zt - .19), (x + s * .085, yv + .035, zt - .075), .022, farbe=1.0, streifen='bretter')
    b.balken((x0 - .03, yv + .035, zt - .058), (x1 + .03, yv + .035, zt - .058), .042, farbe=1.0, streifen='bretter')
    for a, c in ((px[0], px[1]), (px[1], px[2] - .15), (px[2] + .15, px[3]), (px[3], px[4])):
        gelaender(b, (a, yv + .035), (c, yv + .035), zb + .005, .125, .06, warm)
    for x in (x0 + .012, x1 - .012):
        gelaender(b, (x, yv + .05), (x, y0 - .02), zb + .005, .125, .06, warm)
    treppe(b, (x0 + x1) / 2, yv - .30, yv, zb, .30, 4)
    # Hängematte auf der Veranda
    for f in (1, -1):
        s = np.linspace(0, 1, 9)
        X = px[3] + .03 + (px[4] - px[3] - .06) * s
        Z = zb + .235 - .115 * np.sin(np.pi * s)
        br = .012 + .062 * np.sin(np.pi * s) ** .7
        P = np.stack([np.c_[X, y0 - .15 - br, Z + br * .5], np.c_[X, X * 0 + y0 - .15, Z - .004 * f], np.c_[X, y0 - .15 + br, Z + br * .5]])
        b.gitter(P, X[None], V3([[.1], [.5], [.9]]), 'tuch', V3(LEINEN) * (0.98 - .1 * (np.arange(9) % 2))[None, :, None], normal=np.broadcast_to(V3([0, 0, f * 1.0]), P.shape))
    b.wimpelmast(-0.62, (yv + y1) / 2, zf - .03, zf + .27, .007)
    # ---- Trockenboden mit Schiebedach: hinten steht das Dach auf Schienen, vorn liegen die Bohnen in der Sonne ----
    X0, X1, Y0, Y1, zd = 0.40, 1.32, -0.62, 1.20, 0.26
    for y in np.linspace(Y0 + .06, Y1 - .06, 6):
        for x in (X0 + .05, X1 - .05):
            b.quader(x - .05, y - .05, -.35, .10, .10, .39, 'bruchstein', .95)
            b.balken((x, y, .03), (x, y, zd - .04), .05, farbe=1.0)
        b.balken((X0 - .01, y, zd - .045), (X1 + .01, y, zd - .045), .045, .05, 1.0)
    n = 13
    for i in range(n):
        x = X0 + (X1 - X0) * (i + .5) / n
        b.brettle((x, Y0, zd), (x, Y1, zd), (X1 - X0) / n * .98, .020, farbe=(1.0, .92, .80))
    for x in (X0 - .015, X1 + .015):       # Schienen
        b.balken((x, Y0 - .05, zd + .022), (x, Y1 + .02, zd + .022), .035, .055, 1.0, streifen='bretter')
    b.brettle((X0, Y0 + .01, zd + .034), (X1, Y0 + .01, zd + .034), .055, .014, (0, -1, 0), 1.0)
    ausgebreitet(b, X0 + .03, X1 - .03, Y0 + .04, 0.40, zd + .003, .032, BOHNE * 1.7, 'schotter', 9, (40, 8), .16, .70)
    # Harken
    for (p, q) in (((X0 + .20, -.52, zd + .045), (X0 + .52, -.08, zd + .040)), ):
        b.balken(p, q, .012, farbe=1.0, streifen='bretter')
        d = einheit(V3(q) - V3(p)); s = V3([-d[1], d[0], 0])
        b.brettle(V3(q) - s * .085, V3(q) + s * .085, .045, .010, d, 1.0)
    # Schiebedach
    R = (X0 - .02, X1 + .02, .44, 1.22)
    zr, zk = zd + .27, zd + .66
    for x in (R[0], R[1]):
        b.balken((x, R[2], zd + .075), (x, R[3], zd + .075), .040, .05, 1.0, streifen='bretter')
        b.balken((x, R[2] - .02, zr - .02), (x, R[3] + .02, zr - .02), .040, .045, 1.0, streifen='bretter')
        for y in np.linspace(R[2] + .03, R[3] - .03, 4):
            b.balken((x, y, zd + .06), (x, y, zr - .02), .034, farbe=1.0, streifen='bretter')
        for y in (R[2] + .12, R[3] - .12):       # Rollen
            with b.an(x + np.sign(x - .8) * .028, y, zd + .062, 90, kipp=90):
                b.dreh((0, 0, -.009), [(.004, 0), (.036, 0), (.038, .009), (.036, .018), (.004, .018)], 'eisen', 10, 1.0, v=(.2, .6))
    mx = (R[0] + R[1]) / 2
    for y in (R[2] + .02, R[3] - .02):
        b.balken((R[0], y, zr - .02), (R[1], y, zr - .02), .036, .042, 1.0, streifen='bretter')
        b.balken((mx, y, zr), (mx, y, zk - .05), .03, farbe=1.0, streifen='bretter')
        for s in (-1, 1):
            b.balken((mx + s * .30, y, zr), (mx, y, zr + .20), .024, farbe=1.0, streifen='bretter')
    b.satteldach(*R, zr + .01, zk, 'schindel', 'y', .10, .06, (1.0, .92, .80), durch=.008, sparren=False, moos=.25, breite=.100, reihe=.110)
    b.viereck((X0, R[2] + .1, zd + .012), (X1, R[2] + .1, zd + .012), (X1, Y1, zd + .012), (X0, Y1, zd + .012), 'schotter', (0, .9), (0, 1), BOHNE * 1.1)
    treppe(b, X0 + .22, Y0 - .22, Y0 - .01, zd, .24, 3)
    # ---- Gärkästen in Stufen, mit Bananenblättern zugedeckt ----
    for i in range(3):
        h = .34 - .09 * i
        x = -1.20 + i * .27
        with b.an(x, -.42, 0, 0):
            b.kiste(0, 0, 0, .25, .30, h, offen=True)
            b.kugel((0, 0, h - .055), .115, 'glatt', (BOHNE, ton('#a87a5a'), ton('#d9c4a4'))[2 - i], 10, 3, (.95, 1.15, .35), .10, halb=True)
            if i != 1:
                bananenblatt(b, .02, .06, h + .012, 8 + 20 * i, .34, .13); bananenblatt(b, -.01, -.07, h + .012, 172 - 9 * i, .33, .12, ton('#8a9a48'))
            else:
                for k in range(16):
                    b.kugel((b.r.uniform(-.09, .09), b.r.uniform(-.11, .11), h - .018), .012, 'glatt', (ton('#c9a888'), ton('#9a6a48'))[k % 2], 5, 2, (1.3, .9, .7))
    # ---- Schotenberg in der Mitte, Hackklotz, Hälften, Körbe ----
    hx, hy = -.66, -1.02
    for i in range(52):
        a, q = i * 2.399963, np.sqrt((i + .3) / 52)
        z = .020 + .135 * (1 - q ** 1.6)
        w = b.r.uniform(0, 6.28)
        kakaoschote(b, (hx + np.cos(a) * q * .30, hy + np.sin(a) * q * .24, z), (np.cos(w), np.sin(w), b.r.uniform(-.3, .3)), int(b.r.integers(0, 6)), b.r.uniform(1.1, 1.35), 5)
    b.kugel((hx, hy, -.01), .22, 'glatt', KAKAO[3] * .7, 9, 3, (1.15, .95, .48), halb=True)
    b.stamm((-.20, -.72, -.03), (-.20, -.72, .15), .085, 1.0, 11, enden=(False, True))
    kakaohaelfte(b, -.225, -.735, .150, 20, 1.15); kakaohaelfte(b, -.165, -.690, .150, 130, 1.1)
    with b.an(-.145, -.76, .165, 30, neig=-38):      # Haumesser steckt im Klotz
        b.umriss([(0, -.004), (.115, -.012), (.13, .016), (.10, .026), (0, .014)], .004, 'glatt', STAHL * .85); b.balken((.125, 0, .008), (.19, 0, .012), .015, farbe=.9)
    for i in range(9):
        a = i * .7 + 3.4
        kakaohaelfte(b, -.20 + np.cos(a) * b.r.uniform(.13, .20), -.74 + np.sin(a) * b.r.uniform(.13, .19), .010, b.r.uniform(0, 360), 1.0)
    for x, y, r in ((-.24, -1.10, .10), (-.05, -.96, .090)):
        b.korb(x, y, 0, r, r * 1.05, True)
        for i in range(11):
            a, q = i * 2.4, np.sqrt((i + .3) / 11) * r * .72
            w = b.r.uniform(0, 6.28)
            kakaoschote(b, (x + np.cos(a) * q, y + np.sin(a) * q, r * 1.02 + .02 * (1 - q / r)), (np.cos(w), np.sin(w), .3), int(b.r.integers(0, 6)), 1.0, 5)
    # ---- Bohnensäcke, Wagen mit Schoten ----
    for i, (x, y, z) in enumerate(((.60, -.96, 0), (.77, -.98, 0), (.69, -1.12, 0), (.94, -.93, 0))):
        b.sack(x, y, z, .080, .175, (.72, .56, .36) if i % 2 else (.64, .50, .32))
    b.sack(1.10, -.90, 0, .085, .15, (.70, .55, .36), ('schotter', BOHNE * 1.5)); b.sack(.72, -1.02, .155, .078, .15, (.70, .55, .36))
    b.handkarren(.27, -1.12, -12, .40)
    with b.an(.27, -1.12, 0, -12):
        for i in range(28):
            x, y = b.r.uniform(-.085, .085), b.r.uniform(-.16, .16)
            w = b.r.uniform(0, 6.28)
            kakaoschote(b, (x, y, .160 + .045 * (i // 14) + .02 * (1 - abs(y) / .16)), (np.cos(w), np.sin(w), 0), int(b.r.integers(0, 6)), 1.1, 5)
    # ---- Kakaobäume vorn, Bananen als Schattenspender ----
    kakaobaum(b, -1.18, -1.10, .70, .23, 112, 10)
    kakaobaum(b, 1.20, -1.19, .62, .20, 95, 9)
    banane(b, .20, .02, .85); banane(b, -1.38 + .10, -.08, .72, 7, False)
    zaun(b, [(-1.41, -.72), (-1.41, -1.41), (-.92, -1.41)]); zaun(b, [(.86, -1.41), (1.41, -1.41), (1.41, -.86)])
    for x, y in ((-1.38, -.64), (.20, .25), (1.40, -.72), (-.92, -1.36), (.18, 1.22), (.92, -1.34)):
        b.gras(x, y, 0, .06, .09, 12)
    return b


MODELLE['kakaoplantage'] = kakaoplantage
FELDER['kakaoplantage'] = 3


# ---------------------------------------------------------------------------------------------------- Baumwollplantage
def wolke(b, p, r, aussen, hell=1.0, flach=.80, k=7):
    """Baumwollbausch: Halbkugel mit weichem Rand, unten dunkler; die Lichtrichtung folgt dem ganzen Haufen, so wirkt er locker statt kantig."""
    p, aussen = V3(p, float), einheit(V3(aussen, float))
    u = einheit(np.cross(aussen, [0.3, 1, 0.2])); v = np.cross(aussen, u)
    w = np.linspace(-.30, np.pi / 2, 4)
    l = np.linspace(0, 2 * np.pi, k + 1) + b.r.uniform(0, 1)
    R = 1 + b.r.normal(0, .06, (4, k + 1)); R[:, -1] = R[:, 0]; R[-1] = 1
    D = np.cos(w)[:, None, None] * (np.cos(l)[None, :, None] * u + np.sin(l)[None, :, None] * v) + (np.sin(w) * flach)[:, None, None] * aussen
    C = V3([[.70, .665, .59], [.88, .855, .79], [1.0, .985, .94], [1.0, .99, .95]])[:, None] * hell * b.r.uniform(.93, 1.0)
    b.gitter(p + D * R[..., None] * r, (l * r)[None], V3([[.1], [.4], [.7], [.9]]), 'glatt', np.minimum(C * np.ones((4, k + 1, 1)), 1), normal=einheit(D * .55 + aussen * .75))


def flausch(b, x, y, z, r, h, n, gross=.045, hell=1.0, oval=1.0):
    """Haufen loser Baumwolle: viele kleine Bäusche, in den Lücken weicher Schatten."""
    b.kugel((x, y, z - .01), r * .90, 'glatt', V3([.74, .71, .64]) * hell, 11, 4, (1, oval, h / r * .95), .04, halb=True)
    for i in range(n):
        a, q = i * 2.399963, np.sqrt((i + .35) / n)
        zz = max(0, 1 - q ** 2.2) ** .8
        d = V3([np.cos(a) * q, np.sin(a) * q / oval, .25 + zz])
        wolke(b, (x + np.cos(a) * q * r, y + np.sin(a) * q * r * oval, z + h * zz - gross * .3 + b.r.uniform(-.15, .15) * gross), gross * b.r.uniform(.85, 1.3), d + b.r.normal(0, .12, 3), hell)


def wollballen(b, x, y, z, winkel=0, l=.30, t=.19, h=.19):
    """Gepresster Ballen: Sackleinen, von Seilen eingeschnürt, an den Enden quillt es weiß heraus."""
    with b.an(x, y, z, winkel):
        w = np.linspace(0, 2 * np.pi, 13)
        s = V3([-1, -.9, -.62, -.5, -.38, 0, .38, .5, .62, .9, 1])
        fest = 1 - .06 * np.exp(-((np.abs(s) - .5) / .06) ** 2) - .06 * np.exp(-(s / .06) ** 2) - .16 * np.clip(np.abs(s) - .88, 0, 1) / .12
        q = lambda c: np.sign(c) * np.abs(c) ** .42  # noqa: E731
        P = np.stack([np.stack([np.full_like(w, k * l / 2), q(np.cos(w)) * t / 2 * f, h / 2 + q(np.sin(w)) * h / 2 * f], -1) for k, f in zip(s, fest)])
        b.gitter(P, (s * l / 2)[:, None] + b.r.uniform(0, 2), np.abs(np.linspace(-1, 1, len(w)))[None] * .9 + .05, 'tuch', V3([.80, .66, .45]) * b.r.uniform(.9, 1.05), um=True)
        for e in (-1, 1):
            for i in range(5):
                a = i * 2.4
                k = np.sqrt(i / 5) * .36
                wolke(b, (e * (l / 2 - .012), np.cos(a) * t * k, h / 2 + np.sin(a) * h * k), .040, (e, np.cos(a) * .5 * k, np.sin(a) * .5 * k), 1.0, .6)
        for k in (-.5, 0, .5):
            Q = np.stack([np.full_like(w, k * l / 2), q(np.cos(w)) * t / 2 * .955, h / 2 + q(np.sin(w)) * h / 2 * .955], -1)
            b.rohr(Q, .0065, 'seil', 4, len(w) - 1, .85, v=(.15, .85), deckel=False)


def baumwollstrauch(b, x, y, h=.24, n=20):
    """Strauch mit aufgeplatzten Kapseln."""
    for i in range(4):
        a = i * 1.6 + x * 9
        b.rohr([(x, y, -.02), (x + np.cos(a) * h * .28, y + np.sin(a) * h * .28, h * .9)], (.007, .004), 'rinde', 4, 1, .9, v=(.2, .8), deckel=False)
    for i in range(n):
        a, z = i * 2.4, h * (.25 + .7 * (i + .5) / n)
        rr = h * .42 * (1.1 - .55 * z / h)
        p = (x + np.cos(a) * rr * .6, y + np.sin(a) * rr * .6, z)
        blatt(b, p, (np.cos(a), np.sin(a), .3), .070, .062, ton(('#6f8a42', '#5f7d38', '#8a8a48')[i % 3]) * b.r.uniform(.85, 1.1), .5, 2, .2, .7)
        if i % 2:
            wolke(b, (x + np.cos(a + .8) * rr, y + np.sin(a + .8) * rr, z + .025), .021, (np.cos(a + .8) * .6, np.sin(a + .8) * .6, 1), k=6)


def stulpwand(b, l, z0, z1, offen=(), farbe=(.97, .95, .88), reihe=.052, vor=.010):
    """Waagerecht überlappende, weiß gestrichene Bretter; offen = (x0, x1, z0, z1)."""
    n = max(1, int(round((z1 - z0) / reihe)))
    h = (z1 - z0) / n
    grenzen = sorted({0.0, l} | {v for o in offen for v in o[:2]})
    K, C, L = [], [], []
    for i in range(n):
        a, o = z0 + i * h, z0 + (i + 1) * h
        for u, v in zip(grenzen[:-1], grenzen[1:]):
            m = (u + v) / 2
            stuecke = [(a, o)]
            for q in offen:
                if q[0] < m < q[1]:
                    neu = []
                    for s, t in stuecke:
                        if q[3] <= s or q[2] >= t:
                            neu.append((s, t))
                        else:
                            if q[2] > s + .004: neu.append((s, q[2]))
                            if q[3] < t - .004: neu.append((q[3], t))
                    stuecke = neu
            for s, t in stuecke:
                f = np.asarray(farbe) * b.r.uniform(.86, 1.0)
                if b.r.random() < .10:
                    f = f * V3([.86, .82, .76])
                k = lambda z: vor * (1 - (z - a) / h)  # noqa: E731,B023
                K.append([[(u, -k(s), s), (v, -k(s), s)], [(u, -k(t), t), (v, -k(t), t)]]); C.append(f)
                if s == a:
                    L.append([[(u, 0, s), (v, 0, s)], [(u, -vor, s), (v, -vor, s)]])
    K = V3(K)
    U = K[..., 0] * .9 + b.r.uniform(0, 2, len(K))[:, None, None]
    C = V3(C)[:, None, None] * V3([[[1.0], [1.0]], [[.66], [.66]]])      # oben im Schatten des nächsten Bretts
    b.viele(K, U, V3([[[.15, .15], [.85, .85]]] * len(K)), 'glatt', C, N=(0, -1, .18))
    b.viele(L, 0.5, V3([[[.2, .2], [.4, .4]]] * len(L)), 'glatt', .35, N=(0, -.4, -1))


def baumwollplantage():
    b = Werk(239)
    boden(b, -1.44, 1.44, -1.44, 0.42, 'schotter', (1.0, 0.86, 0.68), saat=63, n=(14, 14))
    weiss = V3([.90, .875, .80])
    # ---- Pflanzerhaus: weiße Stülpbretter auf Backsteinsockel, Säulenvorbau, graues Schindeldach mit Gauben ----
    x0, x1, yv, y0, y1 = -1.28, 0.08, 0.06, 0.36, 1.16
    zb, zt, zf = 0.11, 0.70, 1.26
    l = x1 - x0
    H = (x0, x1, y0, y1)
    mauer(b, (x0 - .01, x1 + .01, yv, y1 + .01), -0.45, zb, None, 'backstein', .95, ecken=False)
    for i in range(6):
        y = yv + (y0 - yv + .01) * (i + .5) / 6
        b.brettle((x0 - .03, y, zb + .012), (x1 + .03, y, zb + .012), (y0 - yv) / 6 * 1.03, .024, farbe=1.0)
    f = lambda x, z=.16, br=.145, h=.29: (x, br, z, h)  # noqa: E731
    fen = {0: [f(l * .115), f(l * .315), f(l * .685), f(l * .885)], 1: [f(.24), f(.56)], 2: [f(l * q) for q in (.16, .40, .64, .88)], 3: [f(.24), f(.56)]}
    for i, (p, q) in enumerate(ring(b, *H)):
        with b.seite(p, q) as ll:
            O = [(x - w / 2, x + w / 2, zb + z, zb + z + h) for x, w, z, h in fen[i]]
            if i == 0:
                O.append((l / 2 - .15, l / 2 + .15, zb, zb + .46))
            stulpwand(b, ll, zb, zt, O, weiss)
            for x in (.016, ll - .016):
                b.balken((x, -.010, zb), (x, -.010, zt), .036, .032, weiss, streifen='glatt', enden=False)
            b.balken((0, -.012, zt - .015), (ll, -.012, zt - .015), .03, .045, weiss, streifen='glatt', enden=False)
            for a, c, u, o in O[:len(fen[i])]:
                m = (a + c) / 2
                b.fenster(m, u, c - a, o - u, 1, .006, rahmen=0, bank=None, laden=True)
                for pp, qq in (((a, u), (a, o)), ((c, u), (c, o)), ((a - .012, o), (c + .012, o)), ((a - .012, u), (c + .012, u))):
                    b.holz(pp, qq, .024, .018, 0, weiss, .0, 'glatt')
            if i == 0:
                m = l / 2
                b.tuer(m, zb + .02, .17, .36, 1, .010, pfosten=0, stufe=False)
                for s in (-1, 1):
                    b.fenster(m + s * .1175, zb + .02, .05, .36, 1, .010, rahmen=0, bank=None)
                    b.holz((m + s * .150, zb), (m + s * .150, zb + .46), .026, .022, 0, weiss, 0, 'glatt'); b.holz((m + s * .088, zb), (m + s * .088, zb + .38), .018, .014, 0, weiss, 0, 'glatt')
                b.fenster(m, zb + .385, .28, .070, 1, .010, rahmen=0, bank=None)
                b.holz((m - .165, zb + .465), (m + .165, zb + .465), .034, .028, 0, weiss, 0, 'glatt'); b.holz((m - .15, zb + .382), (m + .15, zb + .382), .016, .016, 0, weiss, 0, 'glatt')
    # Giebel und Dach
    ym = (y0 + y1) / 2
    for i in (1, 3):
        with b.seite(*ring(b, *H)[i]) as ll:
            n = 11
            hg = zf - zt - .03
            for k in range(n):
                a, c = k / n, (k + 1) / n
                xa, xb_ = ll / 2 * a, ll / 2 * c
                fa = weiss * b.r.uniform(.86, 1)
                z, zo = zt + hg * a, zt + hg * c
                b.viele([[[(xa, -.010, z), (ll - xa, -.010, z)], [(xb_, 0, zo), (ll - xb_, 0, zo)]]], V3([[[xa, ll - xa], [xb_, ll - xb_]]]), V3([[[.15, .15], [.85, .85]]]), 'glatt', fa, N=(0, -1, .18))
            b.fenster(ll / 2, zt + .12, .15, .20, 1, 0, y=-.012, rahmen=0, bank=None, laden=True)
            for pp, qq in (((ll / 2 - .075, zt + .12), (ll / 2 - .075, zt + .32)), ((ll / 2 + .075, zt + .12), (ll / 2 + .075, zt + .32)), ((ll / 2 - .09, zt + .32), (ll / 2 + .09, zt + .32)), ((ll / 2 - .09, zt + .12), (ll / 2 + .09, zt + .12))):
                b.holz(pp, qq, .022, .016, -.012, weiss, 0, 'glatt')
    schi = dict(art='schindel', farbe=(1.0, .97, .97), breite=.108, reihe=.124, moos=.12)
    b.satteldach(*H, zt + .065, zf, achse='x', ueber=.08, giebel=.07, durch=.010, sparren=False, **schi)
    zp = .645
    b.pultdach(x0, x1, y0 - .015, yv - .05, zt + .050, zp - .045, rand=.05, durch=.004, **schi)
    # Säulen mit Kopf und Fuß, Gebälk, Geländer
    b.balken((x0 - .02, yv + .035, zp - .062), (x1 + .02, yv + .035, zp - .062), .055, .065, weiss, streifen='glatt')
    for x in (x0 + .01, x1 - .01):
        b.balken((x, yv + .035, zp - .062), (x, y0, zp - .062), .045, .055, weiss, streifen='glatt')
    sx = [x0 + .04, x0 + l * .22, x0 + l * .385, x0 + l * .615, x0 + l * .78, x1 - .04]
    for x in sx:
        b.quader(x - .034, yv + .001, zb + .012, .068, .068, .026, 'glatt', weiss, fase=.004)
        b.dreh((x, yv + .035, zb + .036), [(.030, 0), (.030, .010), (.024, .018), (.0245, .16), (.0195, zp - zb - .150), (.026, zp - zb - .143), (.026, zp - zb - .130)], 'glatt', 12, weiss, v=(.1, .9))
        b.quader(x - .031, yv + .004, zp - .115, .062, .062, .022, 'glatt', weiss, fase=.003)
    for a, c in ((0, 1), (1, 2), (3, 4), (4, 5)):
        gelaender(b, (sx[a] + .02, yv + .035), (sx[c] - .02, yv + .035), zb + .012, .125, .05, weiss, 'glatt')
    treppe(b, (x0 + x1) / 2, yv - .16, yv + .0, zb, .30, 2, 'quader')
    for s, m in ((-1, x0 + l * .27), (1, x0 + l * .73)):
        gaube(b, m, y0 + .10, zt + .13, .23, .17, .34, 'schindel', wand='glatt', wandfarbe=weiss, bild=1, dachfarbe=(1.0, .97, .97), first=.12)
    # Backstein-Schornsteine an beiden Giebeln
    for x in (x0 - .055, x1 + .055):
        mauer(b, (x - .055, x + .055, ym + .06, ym + .28), -.45, .62, None, 'backstein', .95, ecken=False)
        b.schornstein(x, ym + .17, .62, zf + .10, .11, .15, toepfe=0, kopf=.022, rauch=False)
    # Schaukelbank und Krüge auf der Veranda
    b.brettle((x0 + .10, y0 - .06, zb + .10), (x0 + .36, y0 - .06, zb + .10), .09, .014, farbe=.9); b.brettle((x0 + .10, y0 - .022, zb + .17), (x0 + .36, y0 - .022, zb + .17), .08, .012, (0, -1, .2), .9)
    for x in (x0 + .12, x0 + .34):
        b.balken((x, y0 - .10, zb + .01), (x, y0 - .10, zb + .10), .016); b.balken((x, y0 - .03, zb + .01), (x, y0 - .02, zb + .2), .016)
    b.wimpelmast(x0 + l * .5, ym, zf - .03, zf + .27, .007)
    # ---- Lagerscheune: offene Front voller Baumwolle, Kranbalken mit schwebendem Ballen ----
    S = (0.46, 1.38, 0.34, 1.20)
    zs, zg = .56, 1.02
    sl = S[1] - S[0]
    mauer(b, S, -.45, .05, None, 'bruchstein', 1.0, ecken=False)
    for i, (p, q) in enumerate(ring(b, *S)):
        with b.seite(p, q) as ll:
            if i == 0:
                for a, c in ((0, .13), (ll - .13, ll)):
                    b.bretterwand(a, c, .05, zs, .066, 1.0)
                b.wand(0, ll, zs - .07, zs, 'balken', 1.0, raster=.5)
                for x in (.13, ll - .13):
                    b.balken((x, -.012, .04), (x, -.012, zs - .05), .044, farbe=1.0)
                b.balken((0, -.014, zs - .055), (ll, -.014, zs - .055), .045, .05, 1.0)
                b.viereck((.13, .30, .05), (ll - .13, .30, .05), (ll - .13, .30, zs - .06), (.13, .30, zs - .06), 'bretter', (0, .7), (0, 1), .30)
                for s_, x in ((1, .13), (-1, ll - .13)):
                    b.viereck((x, 0 if s_ > 0 else .30, .05), (x, .30 if s_ > 0 else 0, .05), (x, .30 if s_ > 0 else 0, zs - .06), (x, 0 if s_ > 0 else .30, zs - .06), 'bretter', (0, .3), (0, 1), .35)
                b.viereck((.13, 0, .052), (ll - .13, 0, .052), (ll - .13, .30, .052), (.13, .30, .052), 'bretter', (0, .7), (0, 1), .6)
            else:
                b.bretterwand(0, ll, .05, zs, .066, 1.0)
            for x in (.018, ll - .018):
                b.balken((x, -.012, .04), (x, -.012, zs), .040, farbe=1.0)
            if i in (0, 2):
                b.bretterwand(0, ll, zs, zs, .066, 1.0, oben=lambda x, ll=ll: zs + (zg - zs - .03) * (1 - abs(x - ll / 2) / (ll / 2)))
                if i == 0:
                    b.viereck((ll / 2 - .13, -.014, zs + .04), (ll / 2 + .13, -.014, zs + .04), (ll / 2 + .13, -.014, zs + .25), (ll / 2 - .13, -.014, zs + .25), 'balken', (0, .2), (.2, .8), .22)
                    for pp, qq in (((ll / 2 - .13, zs + .03), (ll / 2 - .13, zs + .26)), ((ll / 2 + .13, zs + .03), (ll / 2 + .13, zs + .26)), ((ll / 2 - .15, zs + .26), (ll / 2 + .15, zs + .26)), ((ll / 2 - .15, zs + .03), (ll / 2 + .15, zs + .03))):
                        b.holz(pp, qq, .035, .024, 0, 1.0)
    b.satteldach(*S, zs + .03, zg, achse='y', ueber=.08, giebel=.09, durch=.008, sparren=False, **{**schi, 'farbe': (1.0, .92, .82), 'moos': .3})
    sm = (S[0] + S[1]) / 2
    flausch(b, sm, S[2] + .05, zs + .035, .115, .11, 20, .036)
    flausch(b, sm, S[2] + .10, .05, .29, .30, 31, .066, oval=.62)
    b.balken((sm, S[2] + .10, zg - .075), (sm, S[2] - .30, zg - .075), .040, .05, 1.0)
    b.rohr([(sm, S[2] - .26, zg - .10), (sm, S[2] - .26, zg - .20)], .006, 'seil', 5, 1, .9, v=(.2, .8), deckel=False)
    with b.an(sm, S[2] - .275, zg - .135, 0, kipp=90):
        b.dreh((0, 0, -.012), [(.006, 0), (.032, 0), (.027, .012), (.032, .024), (.006, .024)], 'bretter', 10, .9, v=(.05, .2))
    for s in (-1, 1):
        b.seil((sm, S[2] - .26, zg - .19), (sm + s * .10, S[2] - .26, .545), .0055, teile=1)
    wollballen(b, sm, S[2] - .26, .365, 0, .27, .17, .17)
    # ---- Baumwollpresse: hohes Gestell mit Holzschraube, zwei lange Zugbäume, kleines Schindeldach ----
    px_, py = .72, -.62
    hs_ = .98
    for s in (-1, 1):
        b.balken((px_ + s * .19, py, -.05), (px_ + s * .19, py, hs_), .062, farbe=1.0)
        b.balken((px_ + s * .19, py - .27, .028), (px_ + s * .19, py + .27, .028), .06, .056, 1.0)
        for t in (-1, 1):
            b.balken((px_ + s * .19, py + t * .24, .05), (px_ + s * .19, py, .52), .038, farbe=1.0)
    for z, d in ((hs_ - .035, .075), (.60, .055)):
        b.balken((px_ - .25, py, z), (px_ + .25, py, z), .085, d, 1.0)
    for y in (-.10, .10):       # Presskasten
        with b.an(px_, py + y, 0, 0 if y < 0 else 180):
            for i in range(6):
                b.brettle((-.158, -.004, .085 + i * .055), (.158, -.004, .085 + i * .055), .052, .014, (0, -1, 0), 1.0)
            for x in (-.12, 0, .12):
                b.balken((x, -.018, .05), (x, -.018, .40), .024, farbe=1.0)
    flausch(b, px_, py, .355, .135, .055, 20, .034, oval=.62)
    b.quader(px_ - .14, py - .085, .43, .28, .17, .035, 'bretter', .95)
    z = np.linspace(.46, 1.23, 40)
    b.rohr([(px_, py, .46), (px_, py, 1.24)], .036, 'bretter', 10, 1, 1.0, v=(.02, .22), deckel=False)
    w = (z - .46) * 2 * np.pi / .075
    b.rohr(np.c_[px_ + np.cos(w[0] + (w[-1] - w[0]) * np.linspace(0, 1, 82)) * .040, py + np.sin(w[0] + (w[-1] - w[0]) * np.linspace(0, 1, 82)) * .040, np.linspace(.46, 1.18, 82)], .010, 'bretter', 4, 81, .9, v=(.05, .2), deckel=False)
    a = np.radians(24)
    d = V3([np.cos(a), np.sin(a), 0])
    for s in (-1, 1):
        b.balken(V3([px_, py, 1.225]) - d * s * .10 + [0, 0, .018], V3([px_, py, .17]) + d * s * .66, .036, .044, 1.0)
    b.balken(V3([px_, py, .80]) - d * .27, V3([px_, py, .80]) + d * .27, .028, farbe=1.0)
    b.kegeldach(px_, py, .23, 1.235, 1.42, 8, 'schindel', (1.0, .92, .82), .055, .06)
    b.kugel((px_, py, 1.43), .020, 'glatt', ton('#6b5a48'), 7, 4)
    # ---- Ballen, Körbe, Wagen ----
    for x, y, z_, w_ in ((-.05, -1.10, 0, 4), (.17, -.90, 0, -8), (.03, -1.00, .185, -2)):
        wollballen(b, x, y, z_, w_, .32, .19, .185)
    wollballen(b, 1.18, -1.16, 0, 76, .32, .19, .185); wollballen(b, 1.24, .14, 0, 12, .30, .18, .18)
    for x, y, r in ((-.30, -.52, .125), (-.03, -.42, .115), (.20, -.12, .11)):
        b.korb(x, y, 0, r, r * 1.05); flausch(b, x, y, r * 1.0, r * .78, r * .60, 10, .040)
    ladewagen(b, -.80, -.70, 14, .64, .30, .105)
    with b.an(-.80, -.70, 0, 14):
        flausch(b, 0, 0, .19, .170, .25, 31, .059, oval=1.70)
    for i, (x, y) in enumerate(((-1.28, -.40), (-1.30, -.14), (-1.24, -1.24), (-1.02, -1.30), (.66, -1.30), (.90, -1.32))):
        baumwollstrauch(b, x, y, .22 + .03 * (i % 2), 9)
    zaun(b, [(-1.41, -.84), (-1.41, -1.41), (-.66, -1.41)]); zaun(b, [(.52, -1.41), (1.41, -1.41), (1.41, -.96)])
    for x, y in ((-1.38, .02), (.27, .30), (1.42, .26), (-.55, -1.36), (.30, 1.18)):
        b.gras(x, y, 0, .06, .09, 12)
    return b


MODELLE['baumwollplantage'] = baumwollplantage
FELDER['baumwollplantage'] = 3
