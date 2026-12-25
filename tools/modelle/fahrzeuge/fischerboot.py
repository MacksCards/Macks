"""Fischerboot: geklinkertes Ruderboot (überlappende Planken) mit Spiegelheck, Riemen, Netz und Fischkörben.
Aufruf: python fischerboot.py [bild=…] [leicht=…] [nurbild] [probe] [ziel=ordner]. Achsen: Bug = −y, Kielunterkante = 0."""
from holzbau import *                                 # noqa: F401,F403
from holzbau import raster                            # noqa: F401
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import masse
from masse import PLANKE, WASSER, SITZ_Y, STAND_Y, SITZHOEHE, DOLLE, INNEN, riemen, RUDERN
import alltag_netz as an
from alltag_kleider import seil, ringnetz, auf_flaeche, straehnen      # noqa: F401

Y0, Y1 = -1.16, 1.20
T_ = 0.0080                                           # Dicke einer Planke
KANTEN = [0.0, 0.22, 0.40, 0.56, 0.71, 0.855, 1.0]
_w = PchipInterpolator([0, 0.03, 0.09, 0.20, 0.35, 0.50, 0.62, 0.80, 1.0], [0.012, 0.062, 0.152, 0.275, 0.378, 0.424, 0.432, 0.392, 0.292])
_k = PchipInterpolator([0, 0.05, 0.12, 0.25, 0.50, 0.75, 0.90, 1.0], [0.135, 0.076, 0.047, 0.034, 0.028, 0.034, 0.050, 0.068])
_s = PchipInterpolator([0, 0.15, 0.35, 0.60, 0.80, 1.0], [0.530, 0.455, 0.396, 0.372, 0.386, 0.425])
_a = PchipInterpolator([0, 0.20, 0.50, 0.80, 1.0], [1.20, 0.92, 0.60, 0.70, 0.88])


def rumpf(s, q, aus=0.0, seite=1):
    """Punkt der Außenhaut: s längs (0 Bug … 1 Heck), q quer (0 Kiel … 1 Dollbord), aus = nach außen versetzt."""
    s, q = np.broadcast_arrays(np.asarray(s, float), np.asarray(q, float))
    th = q * np.pi / 2
    aus = aus * np.clip(0.45 + s / 0.06, 0, 1)         # am Bug laufen die Planken dünn in den Steven
    f = lambda t: (_w(s) * np.sin(np.maximum(t, 1e-4)) ** _a(s), _k(s) + (_s(s) - _k(s)) * (1 - np.cos(t)) ** 0.92)  # noqa: E731
    x, z = f(th)
    x1, z1 = f(th + 0.02)
    dx, dz = x1 - x, z1 - z
    l = np.hypot(dx, dz)
    nx, nz = dz / l, -dx / l
    x, z = np.maximum(x + 0.012 * sk.weich(s, -0.02, 0.05) + nx * aus, 0.004), z + nz * aus
    rel = np.clip((z - _k(s)) / (_s(s) - _k(s)), 0, 1.2)
    y = Y0 + (Y1 - Y0) * s - 0.110 * (1 - s) ** 5 * rel ** 0.8 + 0.055 * s ** 6 * rel
    return np.stack([seite * x, y, z], -1)


def s_bei(y):
    return (y - Y0) / (Y1 - Y0)


def halbbreite(s, z):
    q = np.linspace(0.02, 1, 200)
    P = rumpf(np.full(200, s), q, 0.0)
    return float(np.interp(z, P[:, 2], P[:, 0]))


HOLZ = lambda: material.holz('#7d6549', 'planken', schmutz=0.45)              # noqa: E731
INNENHOLZ = lambda: material.holz('#8a7355', 'innenholz', schmutz=0.40)       # noqa: E731
TEER = lambda: material.holz('#2f2822', 'teerholz', schmutz=0.35)             # noqa: E731
FARBE_ = lambda: material.holz('#3c5c62', 'bootsfarbe', schmutz=0.40)         # noqa: E731
EISEN = lambda: material.stahl('#4b4440', 'bootseisen', rost=0.6)             # noqa: E731


def planke(b, i, seite):
    """Eine Planke: überlappt die untere, ist dort mit Kupfernieten vernietet; unter der Wasserlinie geteert."""
    q0, q1 = KANTEN[i] - (0.030 if i else 0.0), KANTEN[i + 1]
    m, n = 420, 14
    s = np.linspace(0, 1, m)
    v = np.linspace(0, 1, n)
    aus = lambda v: T_ + T_ * (1 - v) * (i > 0)       # noqa: E731
    R = []
    for vv in v:
        R.append(rumpf(s, q0 + (q1 - q0) * vv, aus(vv), seite))
    I = [rumpf(s, q0 + (q1 - q0) * vv, aus(vv) - T_, seite) for vv in v[::-1]]
    ab = [R[0] * 0.75 + I[-1] * 0.25, R[0] * 0.25 + I[-1] * 0.75]
    au = [R[-1] * 0.75 + I[0] * 0.25, R[-1] * 0.25 + I[0] * 0.75]
    U = [*R, *au, *I, *ab[::-1]]
    G = np.stack(U, 1)                                 # m × Umfang
    o = formen.aussen_richten(formen.ringe('planke', G, True, True))
    P = szene.punkte(o)
    nu = G.shape[1]
    S_ = np.repeat(s, nu)
    lang = S_ * (Y1 - Y0)
    um_ = np.r_[v, 1.05, 1.1, 1.2 + v, 2.25, 2.3] * 0.08
    F = np.c_[np.tile(um_, m), np.full(m * nu, 0.013 * i + (0.5 if seite > 0 else 0)), lang + i * 0.7]
    szene.merkmal(o, 'faser', F)
    rng = np.random.default_rng(50 + i * 2 + (seite > 0))
    # Stoß: zwei Bretter je Planke
    st = rng.uniform(0.35, 0.65)
    fug = np.exp(-(((S_ - st) * (Y1 - Y0) + 0.0 * P[:, 2]) / 0.0016) ** 2)
    sk.verschieben(o, 0.0008 * sk.rauschen(P, 18, 3, i) + 0.0006 * sk.rauschen(F * [1, 1, 0.08], 230, 2, i + 3) - 0.0018 * fug)
    to = np.where(S_ < st, rng.uniform(0.88, 1.12), rng.uniform(0.88, 1.12)) * (1 - 0.5 * fug)
    aussen_ = np.tile(np.arange(nu) < n + 1, m)
    nass = sk.weich(P[:, 2] + 0.012 * sk.rauschen(P * [1, 1, 0.3], 16, 2, 9), WASSER + 0.055, WASSER + 0.015)
    alg = nass * np.clip(sk.rauschen(P, 10, 3, 14) + 0.3, 0, 1) * aussen_
    ton = to[:, None] * (1 - 0.32 * nass[:, None] * aussen_[:, None] * (1 - np.array([0.0, 0.05, 0.10])))
    ton *= 1 - alg[:, None] * np.array([0.30, 0.12, 0.35])
    # abgeriebene Farbe an Kanten und oben
    szene.merkmal(o, 'tonung', ton)
    szene.merkmal(o, 'fleck', np.clip(0.5 * nass + 0.35 * (0.5 + sk.rauschen(P, 9, 2, 5)), 0, 1) * np.where(aussen_, 1, 0.6))
    material.zuweisen(o, TEER() if i < 2 else FARBE_() if i == 5 else HOLZ())
    f = [o]
    if i:                                              # Nieten entlang der Überlappung
        ku = material.schlicht('#75603f' if i >= 2 else '#4a3f34', 0.65, 0.35, 'niete' if i >= 2 else 'niete_u')      # angelaufen, fast holzfarben
        versatz = rng.uniform(0, 0.021)                # jede Planke beginnt woanders – keine senkrechten Reihen
        for a in np.arange(0.012 + versatz, 0.985, 0.021):
            if rng.uniform() < 0.22:                   # manche sind überstrichen oder zugekittet
                continue
            a = a + rng.uniform(-0.006, 0.006)
            qq = KANTEN[i] - 0.012 + rng.uniform(-0.0035, 0.0035)
            p, p2 = rumpf(a, qq, 2 * T_, seite), rumpf(a, qq, 2 * T_ + 0.01, seite)
            k = nagel(p, p2 - p, rng.uniform(0.0017, 0.0023), 0.0008, False, int(a * 1000))
            material.zuweisen(k, ku)
            f.append(k)
    # leicht: Außenfläche und die untere Kante, die über die nächste Planke greift
    sl = np.array([0, 0.05, 0.11, 0.18, 0.27, 0.37, 0.48, 0.60, 0.71, 0.82, 0.91, 1.0])
    zeilen = [rumpf(sl, q0, 0.2 * T_, seite)] if i else []
    zeilen += [rumpf(sl, q0, aus(0) + 0.0003, seite), rumpf(sl, q1 + 0.004, aus(1) + 0.0003, seite)]
    if i < 2:
        zeilen.insert(-1, rumpf(sl, (q0 + q1) / 2, aus(0.5) + 0.0006, seite))
    le = flaeche(zeilen, seite < 0)
    fe = flaeche([rumpf(sl, q, 1.6 * T_, seite) for q in (KANTEN[i], KANTEN[i + 1])], seite < 0)
    b.dazu(le, f, 'boot', muster=lambda o: np.zeros(len(szene.dreiecke(o)), int), kaefig=0.0115, fern=fe)       # die feine Planke wölbt sich bis 9 mm vor die leichte: kleiner, und die Spanten dahinter scheinen durch


def flaeche(zeilen, drehen=False, name='haut'):
    """Offene leichte Fläche aus Punktreihen; Normalen folgen den großen Flächen."""
    G = np.array(zeilen)
    m, n = G.shape[:2]
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]
    o = szene.netz(name, G.reshape(-1, 3), [f[::-1] for f in F] if drehen else F)
    flaechen_normalen(o)
    return o


def innenhaut(b, seite):
    sl = np.array([0.02, 0.07, 0.14, 0.24, 0.37, 0.50, 0.64, 0.80, 0.90, 1.0])
    z = []
    for q in (0.08, 0.30, 0.45, 0.62, 0.80, 1.0):
        z.append(rumpf(sl, q, -0.0006, seite))
    le = flaeche(z, seite > 0)
    le.data.shade_smooth()
    fe = flaeche([rumpf(sl, q, 0.0, seite) for q in (0.36, 0.66, 1.0)], seite > 0)
    b.dazu(le, [], 'boot', muster=lambda o: np.zeros(len(szene.dreiecke(o)), int), kaefig=0.0061, fern=fe, bild=0.75)


def geruest(b):
    """Kiel, Vor- und Achtersteven, Spiegel, Spanten, Dollbord, Bodenbretter, Duchten."""
    ho, inn, te, em = HOLZ(), INNENHOLZ(), TEER(), EISEN()
    s = np.linspace(0.0, 1.0, 40)
    kl = np.stack([0 * s, Y0 + (Y1 - Y0) * s, _k(s) * 0 + np.interp(s, [0, 0.05, 0.10, 0.2, 0.8, 0.9, 1], [0.10, 0.047, 0.027, 0.017, 0.017, 0.022, 0.040])], 1)
    q = Balken(kl[2:], 0.028, lambda t: np.interp(t, [0, 0.75, 1], [0.034, 0.034, 0.070]), kante=0.003, name='kiel', saat=1, mat=te, stuecke=[0, 0.1, 0.7, 1], ecken=4)
    b.balken(q, 'boot')
    # Vorsteven: geschwungen vom Kiel bis über das Dollbord
    zz = np.linspace(0, 1, 40)
    bz = 0.022 + 0.575 * zz
    by = np.interp(bz, [0.02, 0.05, 0.10, 0.20, 0.32, 0.45, 0.60], [Y0 + 0.215, Y0 + 0.120, Y0 + 0.052, Y0 - 0.022, Y0 - 0.075, Y0 - 0.110, Y0 - 0.140])
    vs = formen.kurve(np.c_[0 * bz, gaussian_filter1d(by, 3, mode='nearest') + 0.012, bz][::3], 60)
    q = Balken(vs, lambda t: np.interp(t, [0, 0.3, 0.9, 1], [0.040, 0.062, 0.056, 0.040]), 0.036, oben=(1, 0, 0), kante=0.005, name='steven', saat=2, mat=ho, stuecke=6, abgenutzt=0.3)
    b.balken(q, 'boot')
    rg = [band(vs[52] + np.c_[np.cos(w) * 0.0200, 0 * w, np.sin(w) * 0.029] @ np.array([[1, 0, 0], [0, 1, 0], [0, 0.35, 0.94]]), 0.014, 0.002, (0, -0.94, 0.35), 'beschlag') for w in [np.linspace(0, 2 * np.pi, 40, endpoint=False)]]
    material.zuweisen(rg[0], em)
    b.teile[-1]['fein'] += rg
    # Spiegel (Heckbrett)
    qv = np.linspace(0.04, 1.0, 80)
    n = 60
    X = rumpf(np.full(80, 1.0), qv, T_ * 0.8)
    G = []
    for p in X:
        x = np.linspace(-p[0], p[0], n)
        G.append(np.r_[np.c_[x, np.full(n, p[1] + 0.004), np.full(n, p[2])], np.c_[x[::-1], np.full(n, p[1] - 0.014), np.full(n, p[2])]])
    o = formen.aussen_richten(formen.ringe('spiegel', np.array(G), True, True))
    P = szene.punkte(o)
    szene.merkmal(o, 'faser', P[:, [2, 1, 0]] + np.floor(P[:, 2] / 0.105)[:, None] * [0.3, 0.7, 0.5])
    fu = np.abs((P[:, 2] / 0.105 + 0.5) % 1 - 0.5) * 0.105
    sk.verschieben(o, 0.0008 * sk.rauschen(P, 20, 3, 8) + 0.0006 * sk.rauschen(P * [0.1, 1, 1], 220, 2, 9) - 0.0016 * np.exp(-(fu / 0.0012) ** 2))
    szene.merkmal(o, 'tonung', (1 - 0.5 * np.exp(-(fu / 0.0012) ** 2))[:, None] * np.where(P[:, 2] < WASSER + 0.03, 0.55, 1.0)[:, None] * [1, 1, 1])
    material.zuweisen(o, FARBE_())
    k = [0, 14, 34, 56, 79]
    le = ringnetz([np.array([X[i] * [-1, 1, 1] + [0, 0.0045, 0], X[i] + [0, 0.0045, 0], X[i] - [0, 0.0145, 0], X[i] * [-1, 1, 1] - [0, 0.0145, 0]]) for i in k], (True, True), 'spiegel')
    flaechen_normalen(le)
    b.dazu(le, [o], 'boot', kaefig=0.005, stuecke=4)
    # Achtersteven und Ruderbeschläge
    q = Balken([(0, Y1 + 0.012, 0.022), (0, Y1 + 0.030, 0.20), (0, Y1 + 0.066, 0.415)], 0.024, 0.030, oben=(0, 1, 0), kante=0.003, name='achtersteven', saat=3, mat=ho, stuecke=2, ecken=4)
    b.balken(q, 'boot', fern=False)
    # Dollbord: breite Leiste auf dem Plankenrand, dazu die Scheuerleiste
    sl = np.linspace(0.004, 1, 60)
    for x in (1, -1):
        L = rumpf(sl, 1.0, -0.001, x) + [0, 0, 0.004]
        q = Balken(L, lambda t: np.interp(t, [0, 0.06, 0.2, 1], [0.012, 0.026, 0.034, 0.034]), 0.0165, kante=0.004, name='dollbord', saat=4 + x, mat=inn, stuecke=[0, 0.05, 0.12, 0.2, 0.3, 0.42, 0.55, 0.68, 0.8, 0.9, 1], ecken=8, abgenutzt=0.35)
        b.balken(q, 'boot', kaefig=0.004, fern=q.form([0, 0.12, 0.3, 0.55, 0.8, 1], 4))
        L = rumpf(sl, 0.955, 2 * T_ + 0.004, x)
        q = Balken(L, 0.013, 0.013, kante=0.004, name='scheuerleiste', saat=14 + x, mat=ho, stuecke=[0, 0.06, 0.15, 0.27, 0.42, 0.6, 0.78, 1], ecken=4, abgenutzt=0.5)
        b.balken(q, 'boot', kaefig=0.004, fern=False, bild=0.8)
    # Spanten
    for i, y in enumerate((-0.86, -0.62, -0.38, -0.14, 0.12, 0.36, 0.60, 0.84, 1.04)):
        sp = s_bei(y)
        qq = np.linspace(0.02, 0.985, 60)
        P = rumpf(np.full(60, sp), qq, -0.0110)
        q0 = float(np.interp(PLANKE - 0.012, P[:, 2], qq))
        P = rumpf(np.full(40, sp), np.linspace(q0, 0.985, 40), -0.0110)      # ganz innen: stößt die Rippe durch die Planke, brennt sie außen dunkle Flecken ein
        for x in (1, -1):
            q = Balken(P * [x, 1, 1], 0.0125, 0.0230, oben=(0, 1, 0), kante=0.003, name='spant', saat=30 + i * 2 + x, mat=inn, stuecke=3, ecken=4, ton=0.14)
            b.balken(q, 'boot', kaefig=0.0040, fern=False, bild=0.7)
    # Bodenbretter
    for i, x in enumerate((-0.172, -0.086, 0.0, 0.086, 0.172)):
        yy = [y for y in np.linspace(-0.98, 1.10, 200) if halbbreite(s_bei(y), PLANKE - 0.008) > abs(x) + 0.044]
        q = Balken([(x, yy[0], PLANKE - 0.0065), (x, yy[-1], PLANKE - 0.0065)], 0.0805, 0.0130, kante=0.0022, name='bodenbrett', saat=60 + i, mat=inn, ecken=4, abgenutzt=0.6, risse=1.3, ton=0.14)
        na = []
        for y in np.arange(yy[0] + 0.05, yy[-1], 0.24):
            for dx in (-0.024, 0.024):
                na.append(nagel(np.array([x + dx, y, PLANKE - 0.0002]), (0, 0, 1), 0.0032, 0.0010, True, i))
                material.zuweisen(na[-1], em)
        b.dazu(q.leicht, [q.fein, *na], 'boot', muster=streifen, bild=0.9, fern=q.form(1, 4) if i in (1, 2, 3) else False)
    # Duchten (Sitzbänke): vorn, Mitte (Ruderer), hinten
    oben_ = PLANKE + SITZHOEHE
    for i, (y, br_) in enumerate(((-0.610, 0.115), (SITZ_Y, 0.165), (0.800, 0.150))):
        z = oben_ - 0.0095
        h = halbbreite(s_bei(y), z) - 0.002
        q = Balken([(-h, y, z), (h, y, z)], br_, 0.0190, oben=(0, 0, 1), kante=0.004, name='ducht', saat=80 + i, mat=inn, abgenutzt=0.45, risse=1.2)
        b.balken(q, 'boot', fern=q.form(1, 4))
        for x in (1, -1):                              # Knie
            kn = Balken([(x * (h - 0.090), y, z + 0.016), (x * (h - 0.030), y, z + 0.022), (x * (h + 0.002), y, z + 0.056)], 0.016, lambda t: np.interp(t, [0, 0.5, 1], [0.010, 0.026, 0.014]), oben=(0, 0, 1), kante=0.003, name='knie', saat=90 + i * 2 + x, mat=inn, stuecke=2, ecken=4)
            b.balken(kn, 'boot', fern=False, bild=0.7)
    # Stemmbrett für die Füße des Ruderers
    y = SITZ_Y + 0.500
    q = Balken([(-0.215, y, PLANKE + 0.030), (0.215, y, PLANKE + 0.030)], 0.018, 0.060, oben=(0, -0.5, 1), kante=0.004, name='stemmbrett', saat=99, mat=inn, ecken=4, abgenutzt=0.5)
    b.balken(q, 'boot', fern=False)
    # kleines Vordeck
    sl = np.linspace(0.012, 0.122, 50)
    n = 60
    G = []
    for a in sl:
        p = rumpf(a, 0.985, -T_ * 0.5)
        x = np.linspace(-p[0], p[0], n)
        wo = 0.006 * (1 - (x / max(p[0], 1e-3)) ** 2)
        G.append(np.r_[np.c_[x, np.full(n, p[1]), p[2] - 0.004 + wo], np.c_[x[::-1], np.full(n, p[1]), p[2] - 0.018 + wo]])
    o = formen.aussen_richten(formen.ringe('vordeck', np.array(G), True, True))
    P = szene.punkte(o)
    j = P[:, 0] / 0.052 + 0.5
    fu = np.abs((j + 0.5) % 1 - 0.5) * 0.052
    szene.merkmal(o, 'faser', np.c_[P[:, 0], P[:, 2], P[:, 1]] + np.floor(j)[:, None] * [0.2, 0.6, 0.9])
    szene.merkmal(o, 'tonung', (1 + 0.10 * np.sin(np.floor(j) * 2.3))[:, None] * (1 - 0.6 * np.exp(-(fu / 0.0010) ** 2))[:, None] * [1, 1, 1])
    sk.verschieben(o, 0.0006 * sk.rauschen(P, 30, 2, 3) - 0.0014 * np.exp(-(fu / 0.0011) ** 2))
    material.zuweisen(o, inn)
    le = ringnetz([np.array([G[i][0], G[i][n // 2] * [0, 1, 1], G[i][n - 1], G[i][n], G[i][2 * n - 1]]) + [0, 0, 0.0002] for i in (0, 16, 33, 49)], (True, True), 'vordeck')
    flaechen_normalen(le)
    b.dazu(le, [o], 'boot', kaefig=0.004, stuecke=3)
    # Dollen: Klotz mit zwei Holzpflöcken
    dy, dz = SITZ_Y - DOLLE[1], PLANKE + DOLLE[2]
    for x in (1, -1):
        q = Balken([(x * DOLLE[0], dy - 0.060, dz - 0.022), (x * DOLLE[0], dy + 0.060, dz - 0.022)], 0.036, 0.018, kante=0.004, name='dollklotz', saat=120 + x, mat=inn, abgenutzt=0.4)
        b.balken(q, 'boot', kaefig=0.004, fern=False)
        for d in (-1, 1):
            q = Balken([(x * DOLLE[0], dy + d * 0.024, dz - 0.020), (x * DOLLE[0], dy + d * 0.025, dz + 0.036)], 0.0120, 0.0120, oben=(0, 1, 0), name='dollpflock', saat=124 + x + d, mat=inn, rund=True, ecken=6)
            b.balken(q, 'boot', kaefig=0.004, fern=False)


def ruder(b, seite, wie=None):
    """Riemen aus einem Stück Esche: Griff, runder Schaft mit Ledermanschette, schmales Blatt mit Kupferband. Ruhelage: waagerecht querab."""
    ho = material.holz('#a3855c', 'riemenholz', schmutz=0.3)
    K = np.array([seite * DOLLE[0], SITZ_Y - DOLLE[1], PLANKE + DOLLE[2]])
    a = np.r_[np.linspace(INNEN + 0.050, INNEN + 0.044, 4), np.linspace(INNEN + 0.040, -1.00, 420), np.linspace(-1.003, -1.010, 4)]
    p = lambda x, *w: np.interp(x, *w)                 # noqa: E731
    bz = p(-a, [-0.40, -0.395, -0.385, -0.285, -0.275, -0.10, 0.10, 0.45, 0.60, 0.72, 0.85, 0.98, 1.003, 1.012], [0.003, 0.0085, 0.0100, 0.0100, 0.0135, 0.0150, 0.0145, 0.0125, 0.0135, 0.0250, 0.0310, 0.0330, 0.0310, 0.0230])
    by = p(-a, [-0.40, -0.395, -0.385, -0.285, -0.275, -0.10, 0.10, 0.45, 0.60, 0.72, 0.85, 0.98, 1.003, 1.012], [0.003, 0.0085, 0.0100, 0.0100, 0.0135, 0.0150, 0.0145, 0.0125, 0.0110, 0.0070, 0.0050, 0.0036, 0.0030, 0.0020])
    n = 44
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    G = [K + np.c_[np.full(n, -seite * x), np.cos(w) * y, np.sin(w) * z] for x, y, z in zip(a, by, bz)]
    o = formen.aussen_richten(formen.ringe('riemen', np.array(G), True, True))
    P = szene.punkte(o)
    d = P - K
    F = np.c_[d[:, 1], d[:, 2], d[:, 0]]
    szene.merkmal(o, 'faser', F)
    grat = 0.0016 * np.exp(-(d[:, 2] / 0.006) ** 2) * sk.weich(-d[:, 0] * -seite, 0.60, 0.72) * sk.weich(-d[:, 0] * -seite, 0.98, 0.90)
    sk.verschieben(o, 0.0004 * sk.rauschen(P, 40, 2, 4) + 0.0004 * sk.rauschen(F * [1, 1, 0.08], 260, 2, 5) + grat)
    aussen_ = d[:, 0] * seite
    szene.merkmal(o, 'tonung', (1 - 0.30 * sk.weich(aussen_, 0.70, 0.80) - 0.18 * sk.weich(aussen_, -0.26, -0.30))[:, None] * [1, 0.98, 0.94])
    szene.merkmal(o, 'fleck', np.clip(0.6 * sk.weich(aussen_, 0.72, 0.85) + 0.3 * sk.weich(aussen_, -0.27, -0.30), 0, 1))
    material.zuweisen(o, ho)
    f = [o]
    m = np.linspace(-0.055, 0.075, 60)
    le_ = formen.aussen_richten(formen.ringe('manschette', np.array([K + np.c_[np.full(n, seite * x), np.cos(w) * (0.0172 + 0.0004 * np.sin(x * 900)), np.sin(w) * (0.0172 + 0.0004 * np.sin(x * 900))] for x in m]), True, True))
    sk.verschieben(le_, 0.0006 * sk.rauschen(szene.punkte(le_), 50, 2, 6) - 0.0010 * np.exp(-((np.arctan2(szene.punkte(le_)[:, 2] - K[2], szene.punkte(le_)[:, 1] - K[1]) + 0.6) / 0.05) ** 2))
    material.zuweisen(le_, material.leder('#4a2f1b', 'manschette', schmutz=0.3, glanz=0.4))
    f.append(le_)
    st = seil(K + np.c_[np.linspace(-0.012, 0.012, 80) * 1, np.cos(np.linspace(0, 6 * np.pi, 80)) * 0.0195, np.sin(np.linspace(0, 6 * np.pi, 80)) * 0.0195], 0.0036)
    material.zuweisen(st, material.leinen('#8d7a55', 'dollenstropp', muster=0.7))
    f.append(st)
    kb = [formen.aussen_richten(formen.ringe('kupfer', np.array([K + np.c_[np.full(n, seite * x), np.cos(w) * (p(x, [0.95, 1.0], [0.0044, 0.0036]) + 0.0012), np.sin(w) * 0.0342] for x in (0.952, 0.957, 0.972, 0.977)]), True, True))]
    material.zuweisen(kb[0], material.schlicht('#6b4a33', 0.45, 0.8, 'kupferband'))
    f += kb
    w8 = np.arange(8) / 8 * 2 * np.pi
    ri = lambda x, y, z, w=w8: K + np.c_[np.full(len(w), seite * x), np.cos(w) * y, np.sin(w) * z]  # noqa: E731
    rr = [(-0.394, 0.0095, 0.0095), (-0.280, 0.0110, 0.0110), (-0.058, 0.0170, 0.0170), (0.075, 0.0170, 0.0170), (0.52, 0.0130, 0.0135), (0.70, 0.0085, 0.0240), (0.86, 0.0058, 0.0325), (0.990, 0.0046, 0.0340), (1.010, 0.0030, 0.0250)]
    le = ringnetz([ri(*r) for r in rr], (True, True), 'riemen')
    le.data.shade_smooth()
    w4 = np.arange(4) / 4 * 2 * np.pi
    fe = ringnetz([ri(*r, w4) for r in ((-0.39, 0.011, 0.011), (0.55, 0.016, 0.016), (0.80, 0.007, 0.034), (1.01, 0.006, 0.034))], (True, True), 'riemen_f')
    b.dazu(le, f, f'ruder_{"l" if seite > 0 else "r"}', kaefig=0.006, stuecke=2, fern=fe)


def korb(b, M, r=0.098, h=0.105, saat=0):
    """Weidenkorb: Geflecht über und unter den Staken, gedrehter Rand, zwei Griffe – voller Heringe."""
    M = np.asarray(M, float)
    n, m, K = 420, 90, 27
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ri = np.stack([np.sin(w), -np.cos(w), 0 * w], 1)
    prof = lambda z: r * (0.80 + 0.20 * np.sin(np.clip(z / h, 0, 1) * np.pi / 2) + 0.03 * np.sin(np.pi * np.clip(z / h, 0, 1)))  # noqa: E731
    zz = np.linspace(0, h, m)
    ks = [M + ri * (prof(z)) + [0, 0, z] for z in zz] + [M + ri * (prof(z) - 0.007) + [0, 0, z] for z in zz[::-1]] + [M + ri * k + [0, 0, 0.006] for k in np.linspace(prof(0) - 0.01, 0.001, 12)]
    o = formen.aussen_richten(formen.ringe('korb', np.array(ks), False, True))
    P = szene.punkte(o)
    d = P - M
    a = np.arctan2(d[:, 0], -d[:, 1])
    rh = 0.0068
    lage_ = np.floor(d[:, 2] / rh)
    rund = np.sqrt(np.clip(1 - ((d[:, 2] / rh % 1) * 2 - 1) ** 2, 0, 1))
    flecht = np.cos(a * K / 2 * 2 / 2 + np.pi * lage_)
    sk.verschieben(o, (0.0030 * rund * (0.45 + 0.55 * flecht) - 0.0012))
    rng = np.random.default_rng(saat)
    to = rng.uniform(0.72, 1.18, 64)[(lage_.astype(int) + 7) % 64] * (0.55 + 0.45 * rund) * (0.72 + 0.28 * flecht)
    szene.merkmal(o, 'tonung', to[:, None] * [1, 0.97, 0.90])
    szene.merkmal(o, 'faser', np.c_[d[:, 2], np.zeros(len(P)) + 0.1 * lage_, a * r])
    we = material.holz('#8f6f42', 'weide', schmutz=0.3)
    material.zuweisen(o, we)
    f = [o]
    wr = np.linspace(0, 2 * np.pi, 240)
    L = M + np.stack([np.sin(wr), -np.cos(wr), 0 * wr], 1) * (prof(h) - 0.003) + [0, 0, h + 0.003]
    q = seil(L, 0.0072)
    material.zuweisen(q, material.leinen('#7d6038', 'korbrand', muster=0.5))
    f.append(q)
    griffe = []
    dr = saat * 0.9
    for x in (0, np.pi):
        c, s_ = np.cos(x + dr), np.sin(x + dr)
        B_ = formen.kurve(np.array([M + [c * R_ + -s_ * t, s_ * R_ + c * t, z] for t, z, R_ in ((-0.040, h - 0.012, r), (-0.034, h + 0.030, r + 0.004), (0, h + 0.046, r + 0.006), (0.034, h + 0.030, r + 0.004), (0.040, h - 0.012, r))]), 60)
        q = seil(B_, 0.0052)
        material.zuweisen(q, material.leinen('#7d6038', 'korbgriff', muster=0.5))
        f.append(q)
        griffe.append(sk.wulst(B_[[0, 14, 30, 45, 59]], 0.0058, False, 'griff', 1, None, 4))
    sp = np.linspace(0, n, 14, endpoint=False).astype(int)
    kr = lambda R_, z, sp=sp: M + ri[sp] * R_ + [0, 0, z]  # noqa: E731
    le = ringnetz([kr(prof(0) + 0.002, 0.0), kr(prof(h * 0.5) + 0.002, h * 0.5), kr(prof(h) + 0.0035, h - 0.006), kr(prof(h) + 0.004, h + 0.008), kr(prof(h) - 0.010, h + 0.008), kr(prof(h) - 0.009, h - 0.030)], (False, False), 'korb')
    le.data.shade_smooth()
    fe = ringnetz([kr(prof(0), 0.0, sp[::2]), kr(prof(h) + 0.003, h + 0.006, sp[::2])], (False, True), 'korb_f')
    b.dazu(szene.verbinden([le, *griffe]), f, 'boot', 'koerbe', kaefig=0.007, stuecke=4, fern=fe)
    # Fische: Haufen, einige ragen heraus
    kuppe = lambda R_: h - 0.012 + 0.030 * (1 - (R_ / r) ** 2)  # noqa: E731
    fi = []
    gr = formen.aussen_richten(formen.ringe('grund', np.array([M + ri[::6] * k + [0, 0, kuppe(k) - 0.012] for k in np.linspace(r * 0.93, 0.0005, 30)]), False, True))
    material.zuweisen(gr, material.schlicht('#2f3638', 0.45, 0.1, 'fischgrund'))
    fi.append(gr)
    for i in range(46):
        R_, t = r * 0.80 * np.sqrt(rng.uniform()), rng.uniform(0, 2 * np.pi)
        p = M + [np.cos(t) * R_, np.sin(t) * R_, kuppe(R_) - 0.004 + rng.uniform(-0.004, 0.006)]
        g = rng.uniform(0, 2 * np.pi)
        ri_ = np.array([np.cos(g), np.sin(g), rng.uniform(-0.18, 0.18) - 0.25 * (np.cos(g) * np.cos(t) + np.sin(g) * np.sin(t)) * R_ / r])
        la = 0.100 * rng.uniform(0.75, 1.1)
        aussen = np.linalg.norm((p + ri_ * la / 2 - M)[:2]) > r * 0.96 or np.linalg.norm((p - ri_ * la / 2 - M)[:2]) > r * 0.96
        if aussen:
            ri_[:2] = [-np.sin(t), np.cos(t)]
            la *= 0.9
        fi.append(an.fisch(p, ri_, (rng.normal() * 0.8, rng.normal() * 0.8, 0.55), la, i + saat * 50, rng.uniform(-0.10, 0.10)))
    lf = [ringnetz([kr(R_, kuppe(R_) + 0.003, sp[::k]) for R_, k in ((r * 0.93, 1), (r * 0.62, 1), (r * 0.25, 2))], (False, True), 'kuppe')]
    for i in range(4):                                 # vier Fische liegen obenauf, einer hängt über den Rand
        t = i * 1.7 + saat
        p = M + [np.cos(t) * r * 0.38, np.sin(t) * r * 0.38, kuppe(r * 0.38) + 0.010]
        ri_, ob_ = (np.cos(t + 1.9), np.sin(t + 1.9), 0.10), (np.cos(t) * 0.6, np.sin(t) * 0.6, 0.8)
        if i == 3:
            p, ri_ = M + [np.cos(t) * r * 0.86, np.sin(t) * r * 0.86, h + 0.016], (-np.cos(t), -np.sin(t), 0.45)
        fi.append(an.fisch(p, ri_, ob_, 0.112, 90 + i, 0.06))
        lf.append(an.fisch(p, ri_, ob_, 0.112, 90 + i, 0.06, fein_=False))
    for q in lf[1:]:
        q.data.shade_smooth()
    fe = ringnetz([kr(r * 0.93, h + 0.004, sp[::2]), kr(r * 0.4, h + 0.030, sp[::4])], (False, True), 'fische_f')
    b.dazu(szene.verbinden(lf), fi, 'boot', 'fische', kaefig=0.008, stuecke=8, fern=fe)


def netzhaufen(b):
    """Netz auf der Heckbank: in Falten gelegt, fällt nach vorn herunter; Korkschwimmer an der Leine."""
    n, m = 300, 150
    M = np.array([0.0, 0.985, 0.0])
    z0 = PLANKE + SITZHOEHE - 0.03
    hb = halbbreite(s_bei(0.99), z0)

    def f(u, v, tiefe=0.0):
        """u quer 0..1, v von hinten (0) nach vorn (1)."""
        u, v = np.asarray(u, float), np.asarray(v, float)
        x = (u - 0.5) * 2
        falt = 0.016 * np.sin(v * 34 + 2.2 * np.sin(x * 3 + v * 4)) + 0.010 * np.sin(x * 21 + 3 * np.sin(v * 9)) + 0.006 * np.sin(x * 47 + v * 40)
        lang = np.interp(v, [0, 0.62, 0.80, 1.0], [1.150, 0.820, 0.735, 0.690])
        hoch = np.interp(v, [0, 0.10, 0.35, 0.62, 0.78, 0.92, 1.0], [z0 + 0.005, z0 + 0.060, z0 + 0.105, z0 + 0.085, z0 + 0.010, PLANKE + 0.080, PLANKE + 0.012])
        br = np.interp(v, [0, 0.3, 0.7, 1.0], [hb * 0.86, hb * 0.98, hb * 0.92, hb * 0.98])
        rand = np.clip(1 - np.abs(x) ** 4, 0, 1)
        z = hoch * (0.35 + 0.65 * rand) + (z0 - 0.02) * 0.65 * (1 - rand) + falt * (0.3 + 0.7 * rand) - tiefe
        z = np.maximum(z, np.where(v < 0.70, z0 - 0.004, PLANKE + 0.002))
        return np.stack([M[0] + x * br, lang + 0.4 * falt - tiefe * 0.4 * (v > 0.7), z], -1)
    U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m))
    X = f(U.ravel(), V.ravel(), 0.004).reshape(m, n, 3)
    g = formen.ringe('grundnetz', X, um=False)
    if szene.normalen(g)[:, 2].mean() < 0:
        g.data.flip_normals()
    P = szene.punkte(g)
    ma = np.abs(np.sin(U.ravel() * 130)) * np.abs(np.sin(V.ravel() * 90))
    szene.merkmal(g, 'tonung', (0.55 + 0.45 * ma)[:, None] * [1, 1, 1])
    material.zuweisen(g, material.leinen('#6e5f43', 'netzgrund', muster=0.8, schmutz=0.5))
    fe_ = [g]
    for k, (ti, dr) in enumerate(((0.000, 0), (-0.003, 0.3))):
        fe_.append(an.garn(an.rauten(lambda u, v, ti=ti, dr=dr: f(np.clip(u + 0.02 * np.sin(v * 20 + dr * 9), 0, 1), np.clip(v + 0.012 * np.sin(u * 30 + dr * 7), 0, 1), ti), 46, 40, 0.0013, False), ('#a18d63', '#8c7a56')[k]))
    # Leine mit Korken schlängelt sich über den Haufen
    t = np.linspace(0, 1, 400)
    uu, vv = 0.5 + 0.40 * np.sin(t * 15), 0.12 + 0.80 * t
    L = f(uu, vv, -0.006)
    L = np.stack([gaussian_filter1d(L[:, i], 3) for i in range(3)], 1)
    q = seil(L, 0.0036)
    material.zuweisen(q, material.leinen('#9c8558', 'schwimmleine', muster=0.6))
    fe_.append(q)
    ks, kl = [], []
    for i in range(12, 400, 30):
        ax = einheit(L[min(i + 3, 399)] - L[i - 3])
        s_ = einheit(np.cross(ax, [0.1, 0.2, 1.0]))
        o_ = np.cross(s_, ax)
        for seg, li in ((26, ks), (7, kl)):
            a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
            pr = ((-0.0150, 0.004), (-0.0150, 0.0150), (-0.0125, 0.0172), (0.0125, 0.0172), (0.0150, 0.0150), (0.0150, 0.004)) if seg > 9 else ((-0.0152, 0.0165), (0.0152, 0.0165))
            li.append(formen.aussen_richten(formen.ringe('korken', np.array([L[i] + [0, 0, 0.004] + ax * z + np.outer(np.cos(a) * r_, s_) + np.outer(np.sin(a) * r_, o_) for z, r_ in pr]), True, True)))
    kk = szene.verbinden(ks)
    sk.verschieben(kk, 0.0009 * sk.rauschen(szene.punkte(kk), 120, 3, 5))
    material.zuweisen(kk, material.schlicht('#a07a4c', 0.9, 0.0, 'kork'))
    fe_.append(kk)
    a, c = np.linspace(0, 1, 15), np.linspace(0, 1, 13)
    UU, VV = np.meshgrid(a, c)
    Y = f(UU.ravel(), VV.ravel(), -0.002).reshape(13, 15, 3)
    le = szene.netz('netz', Y.reshape(-1, 3), [(i * 15 + j, i * 15 + j + 1, (i + 1) * 15 + j + 1, (i + 1) * 15 + j) for i in range(12) for j in range(14)])
    if szene.normalen(le)[:, 2].mean() < 0:
        le.data.flip_normals()
    le.data.shade_smooth()
    fe = raster(le, 15, (0, 3, 6, 9, 12), (0, 4, 7, 10, 14), name='netz_f', offen=True)
    if szene.normalen(fe)[:, 2].mean() < 0:
        fe.data.flip_normals()
    b.dazu(szene.verbinden([le, *kl]), fe_, 'boot', 'netz', kaefig=0.016, stuecke=4, fern=fe, bild=0.85)


def kleinkram(b):
    """Tauwerk auf dem Vordeck und Schöpfeimer."""
    M = rumpf(0.085, 0.985)[2] * np.array([0, 0, 1.0]) + [0, rumpf(0.085, 0.985)[1], 0.012]
    t = np.linspace(0, 1, 700)
    w = t * 2 * np.pi * 7
    r = 0.030 + 0.030 * (0.5 + 0.5 * np.cos(t * np.pi * 7))
    L = M + np.stack([np.cos(w) * r, np.sin(w) * r, t * 0.024 + 0.002 * np.sin(w * 2.3)], 1)
    L = np.r_[L, M + formen.kurve(np.array([(0.045, 0.02, 0.026), (0.030, 0.070, 0.016), (-0.010, 0.082, 0.004), (-0.045, 0.080, -0.020)]), 60)]
    q = seil(L, 0.0052)
    material.zuweisen(q, material.leinen('#97825a', 'tau', muster=0.8, schmutz=0.3))
    w10 = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    kr = lambda r_, z: M + np.c_[np.cos(w10) * r_, np.sin(w10) * r_, 0 * w10 + z]  # noqa: E731
    le = ringnetz([kr(0.066, -0.006), kr(0.068, 0.016), kr(0.050, 0.032), kr(0.028, 0.024), kr(0.018, 0.0)], (False, True), 'tau')
    le.data.shade_smooth()
    b.dazu(le, [q], 'boot', kaefig=0.010, stuecke=2, fern=False)
    # Schöpfeimer aus Dauben
    M = np.array([-0.205, 0.265, PLANKE])
    H, r0, r1, D = 0.105, 0.044, 0.056, 11
    n = 200
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ri = np.stack([np.sin(w), -np.cos(w), 0 * w], 1)
    rr = lambda z: r0 + (r1 - r0) * z / H              # noqa: E731
    ks = [M + ri * (rr(z)) + [0, 0, z] for z in np.linspace(0, H, 60)] + [M + ri * (rr(z) - 0.0075) + [0, 0, z] for z in np.linspace(H, 0.010, 40)] + [M + ri * k + [0, 0, 0.010] for k in np.linspace(r0 - 0.009, 0.0005, 20)]
    o = formen.aussen_richten(formen.ringe('eimer', np.array(ks), False, True))
    d = szene.punkte(o) - M
    j = np.arctan2(d[:, 0], -d[:, 1]) / (2 * np.pi) * D
    fu = np.abs((j + 0.5) % 1 - 0.5) / D * 2 * np.pi * 0.05
    szene.merkmal(o, 'faser', np.c_[(j % 1) * 0.03, np.floor(j) * 0.4, d[:, 2]])
    szene.merkmal(o, 'tonung', (1 + 0.12 * np.sin(np.floor(j) * 3.1))[:, None] * (1 - 0.5 * np.exp(-(fu / 0.001) ** 2))[:, None] * [1, 1, 1])
    sk.verschieben(o, -0.0012 * np.exp(-(fu / 0.001) ** 2))
    material.zuweisen(o, material.holz('#7a5f3e', 'eimerholz', schmutz=0.4))
    f = [o]
    for z in (0.018, H - 0.020):
        f.append(band(M + ri * (rr(z) - 0.0003) + [0, 0, z], 0.010, 0.0016, (0, 0, 1), 'reif', 3))
        material.zuweisen(f[-1], EISEN())
    st = M + formen.kurve(np.array([(r1, 0, H - 0.006), (r1 * 0.8, 0.012, H + 0.030), (0, 0.020, H + 0.046), (-r1 * 0.8, 0.012, H + 0.030), (-r1, 0, H - 0.006)]), 60)
    q = seil(st, 0.0038)
    material.zuweisen(q, material.leinen('#8a744d', 'eimerstrick', muster=0.7))
    f.append(q)
    sp = np.linspace(0, n, 12, endpoint=False).astype(int)
    kr = lambda r_, z, sp=sp: M + ri[sp] * r_ + [0, 0, z]  # noqa: E731
    le = ringnetz([kr(rr(0) + 0.0008, 0), kr(rr(H) + 0.0008, H), kr(rr(H) - 0.0075, H), kr(r0 - 0.006, 0.012, sp[::2])], (False, True), 'eimer')
    flaechen_normalen(le)
    b.dazu(szene.verbinden([le, sk.wulst(st[[0, 15, 30, 45, 59]], 0.0042, False, 'strick', 1, None, 3)]), f, 'boot', kaefig=0.006, stuecke=4, fern=False)


# --- Bewegung ---
def _kopf(x):
    return (x * DOLLE[0], SITZ_Y - DOLLE[1], PLANKE + DOLLE[2])


KNOCHEN = [('wurzel', None, (0, 0, 0), (0, 0, 0.1)), ('boot', 'wurzel', (0, 0, WASSER), (0, 0, WASSER + 0.1)),
           ('ruder_l', 'boot', _kopf(1), (_kopf(1)[0] + 0.1, *_kopf(1)[1:])), ('ruder_r', 'boot', _kopf(-1), (_kopf(-1)[0] - 0.1, *_kopf(-1)[1:]))]


def bewegungen(rig):
    def lage(x, ph):
        """Riemen auf der Bootsseite x: gehört zur Hand −x der Figur, die nach achtern schaut."""
        u = masse.riemenlage(ph, -x) * [-1, -1, 1]     # Richtung zum Griff in Bootsachsen
        fl = np.radians(riemen(ph)[2])
        e1 = -u * x                                    # Ruhelage: Griff liegt bei −x
        e2 = einheit(np.cross([0, 0, 1.0], e1))
        e3 = np.cross(e1, e2)
        f = fl * x
        return np.stack([e1, e2 * np.cos(f) + e3 * np.sin(f), e3 * np.cos(f) - e2 * np.sin(f)], 1)
    B = []
    b = bw.Bewegung(rig, 'rudern', RUDERN['dauer'], RUDERN['weg'])
    b.extra = dict(luft=True, schwimmt=True)
    b.zusatz.append(lambda ph, R, t: R.update({rig.nr['ruder_l']: lage(1, ph), rig.nr['ruder_r']: lage(-1, ph)}) if isinstance(R, dict) else [R.__setitem__(rig.nr['ruder_l'], lage(1, ph)), R.__setitem__(rig.nr['ruder_r'], lage(-1, ph))])
    B.append(b)
    # treiben: Riemen eingezogen, liegen längs im Boot auf den Bänken
    b = bw.Bewegung(rig, 'treiben', 1.0, 0.0)
    b.extra = dict(luft=True, schwimmt=True)

    def innen(ph, R, t):
        for x, s in ((1, 'l'), (-1, 'r')):
            g = np.radians(4.5) * x
            e1 = np.array([np.sin(g), np.cos(g), 0.018]) * -1.0 * x
            e1 = einheit(e1)
            e2 = einheit(np.cross([0, 0, 1.0], e1))
            f = np.radians(75) * x
            e3 = np.cross(e1, e2)
            i = rig.nr[f'ruder_{s}']
            R[i] = np.stack([e1, e2 * np.cos(f) + e3 * np.sin(f), e3 * np.cos(f) - e2 * np.sin(f)], 1)
            t[i] = np.array([x * 0.262, 0.330, PLANKE + SITZHOEHE + 0.019]) - rig.kopf[i]
    b.zusatz.append(innen)
    B.append(b)
    return B


if __name__ == '__main__':
    opt = dict(w.split('=', 1) for w in sys.argv[1:] if '=' in w)
    b = Bau('fischerboot', 'boot')
    for x in (1, -1):
        for i in range(6):
            planke(b, i, x)
        innenhaut(b, x)
    geruest(b)
    ruder(b, 1)
    ruder(b, -1)
    kleinkram(b)
    netzhaufen(b)
    korb(b, (0.0, -0.775, next(z for z in np.arange(PLANKE, 0.3, 0.002) if halbbreite(s_bei(-0.80), z) > 0.092)), 0.088, saat=1)
    korb(b, (-0.070, 0.560, PLANKE), saat=2)
    melde('Dreiecke', b.zahl())
    if 'bild' in opt:
        schau(opt['bild'], b.feine(), winkel=(35, 145, 90, 0), strahlen=int(opt.get('strahlen', 8)), ziel=(0, 0, 0.25), abstand=4.2, hoehe=28, groesse=(900, 620))
    if 'leicht' in opt:
        schau(opt['leicht'], b.leichte(), winkel=(35, 145, 90, 0), strahlen=5, ziel=(0, 0, 0.25), abstand=4.2, hoehe=28, groesse=(900, 620))
    if 'nurbild' not in sys.argv:
        b.abwickeln()
        if 'fertig' not in sys.argv:            # „fertig“: vorhandene Bilder aus dem Lager nehmen
            b.backen(ueber=1 if 'probe' in sys.argv else 2, ao=6 if 'probe' in sys.argv else 16, weite=0.14)
        r = lambda *v: [round(float(q), 3) for q in v]  # noqa: E731
        ok = b.fertig(KNOCHEN, bewegungen, opt.get('ziel'), teile={k: ['rudern', 'treiben'] for k in ('netz', 'koerbe', 'fische')}, ladung=['netz', 'koerbe', 'fische'], wasserlinie=WASSER,
                      plaetze=dict(rudern=dict(figur='fischer', versatz=r(0, PLANKE, -SITZ_Y), drehung=180), fischen=dict(figur='fischer', versatz=r(0, PLANKE, -STAND_Y), drehung=90)))
        sys.exit(0 if ok else 1)
