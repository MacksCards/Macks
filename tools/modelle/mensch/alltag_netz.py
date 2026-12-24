"""Netze, Leinen und Fische – für den Fischer und sein Boot. Jede Funktion liefert feine Netze zum Backen und leichte fürs Spiel."""
from alltag_kleider import *
from lib import netz

GARN = '#a8946a'


def fisch(ort, richtung, oben=(0, 0, 1), laenge=0.115, saat=0, biegung=0.0, fein_=True, dicke=1.0):
    """Ein Hering: dunkler Rücken, silberne Flanke, heller Bauch, Kiemendeckel, Auge, Flossen."""
    f = np.asarray(richtung, float) / np.linalg.norm(richtung)
    o = np.asarray(oben, float)
    o = o - f * (o @ f)
    o /= np.linalg.norm(o)
    s = np.cross(f, o)
    m, n = (46, 24) if fein_ else (6, 5)
    t = np.linspace(0, 1, m) if fein_ else np.array([0.0, 0.16, 0.42, 0.70, 0.86, 1.0])
    h = np.interp(t, [0, 0.04, 0.12, 0.25, 0.42, 0.60, 0.76, 0.84, 0.90, 1.0], [0.004, 0.030, 0.066, 0.098, 0.108, 0.090, 0.050, 0.030, 0.045, 0.100])
    b = np.interp(t, [0, 0.05, 0.15, 0.35, 0.60, 0.80, 0.88, 1.0], [0.004, 0.026, 0.050, 0.062, 0.044, 0.014, 0.005, 0.0025])
    if fein_:
        h, b = gaussian_filter1d(h, 1.2), gaussian_filter1d(b, 1.2)
    w = np.linspace(0, 2 * np.pi, n, endpoint=False) + (0 if fein_ else np.pi / 2)
    G = []
    for i in range(m):
        c = np.asarray(ort, float) + f * (0.5 - t[i]) * laenge + s * biegung * laenge * np.sin(np.pi * t[i] * 1.1)
        G.append(c + laenge * dicke * (np.outer(np.cos(w) * b[i], s) + np.outer(np.sin(w) * h[i] * (1.0 if fein_ else 1.04), o)))
    q = formen.aussen_richten(formen.ringe('fisch', np.array(G), True, True))
    if not fein_:
        q.data.shade_smooth()
        return q
    P = szene.punkte(q)
    d = P - np.asarray(ort, float)
    tt = 0.5 - d @ f / laenge
    hh = (d @ o) / laenge / np.maximum(np.interp(tt, t, h), 0.01)
    rng = np.random.default_rng(saat)
    ru = sk.weich(hh, 0.10, 0.55)[:, None]
    ton = np.array([1.0, 1.0, 1.0]) * (1 - ru) + ru * np.array([0.20, 0.27, 0.33])
    ton = ton * (0.85 + 0.30 * sk.weich(-hh, 0.1, 0.8)[:, None]) * rng.uniform(0.85, 1.1)
    sch = np.sin((tt * 95 + hh * 4)) * np.sin((tt * 95 - hh * 4))
    ton = ton * (1 - 0.14 * (sch > 0.3) * (tt > 0.24) * (tt < 0.84))[:, None]
    ki = np.exp(-((tt - 0.205 - 0.030 * (1 - hh ** 2)) / 0.007) ** 2) * (np.abs(hh) < 0.85)
    ton *= (1 - 0.5 * ki)[:, None]
    au = (tt - 0.085) ** 2 + (hh * 0.05 - 0.012) ** 2
    ton = np.where((au < 0.017 ** 2)[:, None], np.array([0.75, 0.68, 0.45]), ton)
    ton = np.where((au < 0.010 ** 2)[:, None], np.array([0.03, 0.03, 0.03]), ton)
    ton = np.where((tt > 0.87)[:, None], np.array([0.40, 0.42, 0.42]), ton)
    szene.merkmal(q, 'tonung', ton)
    material.zuweisen(q, material.schlicht('#c4c9c8', 0.27, 0.25, 'fischhaut'))
    return q


def rauten(punkt, reihen, spalten, radius=0.0011, um=True, ecken=5):
    """Rautennetz aus Garn auf einer Fläche. punkt(u, v) → Punkte (u quer 0..1, v längs 0..1)."""
    a, b = [], []
    for v0 in range(reihen):
        for u0 in range(spalten if um else spalten - 1):
            ver = 0.5 * (v0 % 2)
            for d in (0.5, -0.5):
                a.append(((u0 + ver) / spalten, v0 / reihen))
                b.append(((u0 + ver + d) / spalten, (v0 + 1) / reihen))
    a, b = np.array(a), np.array(b)
    t = np.linspace(0, 1, 5)[None, :, None]
    S = a[:, None] * (1 - t) + b[:, None] * t
    X = punkt(S[..., 0].ravel(), S[..., 1].ravel()).reshape(len(a), 5, 3)
    return roehren(X, np.full(len(a), radius), np.random.default_rng(1), ecken, 1.0, 'garn')


def garn(q, farbe=GARN):
    material.zuweisen(q, material.leinen(farbe, 'netzgarn', muster=0.6, schmutz=0.3))
    return q


# --- Wurfnetz: offene, flache Glocke aus Garnmaschen mit Bleischnur ---
RAD, SPITZE = 0.46, 0.13


def _glocke(u, v):
    w = 2 * np.pi * u
    r = RAD * np.asarray(v) ** 0.92 * (1 + 0.035 * np.sin(5 * w + 1) * v)
    z = SPITZE * (1 - np.asarray(v) ** 1.5) - 0.020 * np.sin(4 * w) * v ** 2
    return np.stack([r * np.sin(w), r * np.cos(w), z], -1)


def wurfnetz():
    """Leicht: schmale Streifen je Garn (Maschen bleiben offen, der Boden scheint durch)."""
    R, S = 7, 16
    Q, F = [], []

    def streifen(p, q, b, n):
        d = q - p
        s = np.cross(d, n)
        s *= b / 2 / np.linalg.norm(s)
        k = len(Q)
        Q.extend([p - s, p + s, q + s, q - s])
        F.append((k, k + 1, k + 2, k + 3))
    for i in range(R):
        for j in range(S):
            for d in (0.5, -0.5):
                p, q = _glocke((j + 0.5 * (i % 2)) / S, (i + 0.02) / R), _glocke((j + 0.5 * (i % 2) + d) / S, (i + 1) / R)
                streifen(p, q, 0.0050 if i > 1 else 0.0035, np.array([0, 0, 1.0]))
    for j in range(S * 2):
        p, q = _glocke(j / S / 2, 1.0), _glocke((j + 1) / S / 2, 1.0)
        streifen(p, q, 0.012, np.array([0, 0, 1.0]))
    form = szene.netz('wurfnetz', np.array(Q), F)
    fe = [f for i, f in enumerate(F) if i >= R * S * 2 or (i // (2 * S)) % 2 == 1]
    fern = szene.netz('wurfnetz_fern', np.array(Q), fe[::2])
    # fein: volle Garne, Knoten, Bleikugeln
    g = rauten(_glocke, R, S, 0.0026, True, 6)
    # die feinen Garne müssen genau in den Streifen liegen: gleiche Reihen und Spalten
    garn(g)
    w = np.linspace(0, 1, 200)
    l = seil(_glocke(w, np.ones(200)), 0.0042)
    garn(l, '#8a744c')
    bl = []
    for j in range(S * 2):
        p = _glocke((j + 0.5) / S / 2, 1.0)
        bl.append(formen.aussen_richten(formen.ringe('blei', np.array([p + np.array([[np.cos(a) * r, np.sin(a) * r, z] for a in np.linspace(0, 2 * np.pi, 10, endpoint=False)]) for r, z in ((0.0005, -0.0068), (0.0056, -0.003), (0.0062, 0.0), (0.0056, 0.003), (0.0005, 0.0068))]))))
    k = zusammen('blei', *bl)
    material.zuweisen(k, material.schlicht('#55575a', 0.6, 0.5, 'blei'))
    return zusammen('wurfnetz', g, l, k), form, fern


# --- Beutel mit Fang, gefaltetes Netz, Haufen ---
def beutel(mitte=(0, 0, 0), saat=3):
    """Prall gefülltes Netz: oben zusammengerafft, die Fische drücken sich durch die Maschen."""
    M = np.asarray(mitte, float)
    vv = np.linspace(0, 1, 80)
    k = formen.kurve(np.array([(0.004, 0.150, 0), (0.012, 0.142, 0), (0.0135, 0.118, 0), (0.017, 0.100, 0), (0.040, 0.076, 0), (0.078, 0.034, 0), (0.096, -0.020, 0), (0.086, -0.068, 0), (0.050, -0.100, 0), (0.002, -0.110, 0)]), 80)
    r_, z_ = k[:, 0], k[:, 1]

    def flaeche(u, v, mehr=0.0):
        w = 2 * np.pi * np.asarray(u)
        r = np.interp(v, vv, r_) + mehr
        z = np.interp(v, vv, z_)
        r = r * (1 + 0.05 * np.sin(3 * w + 1) + 0.10 * np.sin(9 * w) * sk.weich(v, 0.42, 0.30))
        return M + np.stack([r * np.sin(w), -r * np.cos(w) * 0.92, z + 0.010 * np.sin(2 * w) * (v > 0.4)], -1)
    w = np.linspace(0, 1, 160, endpoint=False)
    U, V = np.meshgrid(w, np.linspace(0, 1, 90))
    X = flaeche(U.ravel(), V.ravel(), -0.0075).reshape(90, 160, 3)
    innen = formen.aussen_richten(formen.ringe('innen', X))
    material.zuweisen(innen, material.schlicht('#3a4246', 0.5, 0.1, 'nass'))
    rng = np.random.default_rng(saat)
    fi = []
    for i in range(34):
        u, v = rng.uniform(), 0.40 + 0.55 * rng.uniform() ** 0.8
        p = flaeche(np.array([u]), np.array([v]), -0.0100)[0]
        n = p - (M + [0, 0, -0.02])
        n /= np.linalg.norm(n)
        d = np.cross(n, rng.normal(size=3))
        fi.append(fisch(p, d, np.cross(d, n), 0.105 * rng.uniform(0.8, 1.15), i, rng.uniform(-0.05, 0.05)))
    g = garn(rauten(lambda u, v: flaeche(u, 0.02 + 0.96 * v, 0.0010), 17, 22, 0.0013))
    wk = np.linspace(0, 4 * np.pi, 70)
    s = garn(seil(M + np.c_[0.0165 * np.sin(wk), -0.0155 * np.cos(wk), 0.110 + 0.0006 * wk], 0.0032), '#8a744c')
    sp = np.linspace(0, 1, 12, endpoint=False)
    form = ringnetz([flaeche(sp[::2], np.full(6, 0.03), 0.002), flaeche(sp[::2], np.full(6, 0.25), 0.002), *[flaeche(sp, np.full(12, v), 0.002) for v in (0.36, 0.47, 0.60, 0.73, 0.85)], flaeche(sp[::2], np.full(6, 0.95), 0.002)], (True, True), 'fang')
    fern = ringnetz([flaeche(sp[::3], np.full(4, v), 0.003) for v in (0.10, 0.34)] + [flaeche(sp[::2], np.full(6, v), 0.003) for v in (0.55, 0.80)], (True, True), 'fang_fern')
    return zusammen('fang', innen, *fi, g, s), form, fern


def buendel():
    """Zum Wurf zusammengelegtes Netz: hängt in Schlaufen aus der Hand (eigene Koordinaten: oben = Griff, hängt nach −z)."""
    n = 26
    rng = np.random.default_rng(6)
    teile_ = []
    huelle_ = lambda a, z: np.stack([np.sin(a) * (0.012 + 0.036 * np.sin(np.pi * np.clip(-z / 0.30, 0, 1)) ** 0.7), -np.cos(a) * (0.012 + 0.026 * np.sin(np.pi * np.clip(-z / 0.30, 0, 1)) ** 0.7), z], -1)  # noqa: E731
    kern = formen.aussen_richten(formen.ringe('kern', np.array([huelle_(np.linspace(0, 2 * np.pi, 60, endpoint=False), np.full(60, z)) * [0.86, 0.86, 1] for z in np.linspace(0.012, -0.292, 50)]), True, True))
    material.zuweisen(kern, material.leinen('#6d5e41', 'netzkern', muster=0.5, schmutz=0.3))
    for i in range(n):                                        # hängende Garnschlaufen
        a = i / n * 2 * np.pi
        z = np.linspace(0.010, -0.285 + rng.uniform(-0.015, 0.02), 40)
        L = huelle_(a + 0.9 * np.sin(z * 14 + i) * 0.3 + 0.12 * np.sin(z * 60 + i * 2), z)
        teile_.append(sk.wulst(L, 0.0017, False, 'garn', 1, None, 5))
    ra = rauten(lambda u, v: huelle_(2 * np.pi * u + 0.25 * np.sin(v * 9), 0.008 - 0.285 * v) * [1.05, 1.05, 1], 20, 20, 0.0012)
    bl = []
    for i in range(12):
        a = i / 12 * 2 * np.pi
        p = huelle_(np.array([a]), np.array([-0.268 - 0.018 * (i % 3)]))[0] * [1.1, 1.1, 1]
        bl.append(formen.ellipsoid(p, (0.0058, 0.0058, 0.0080)).netz('blei', 0.0024))
    b = zusammen('blei', *bl)
    material.zuweisen(b, material.schlicht('#55575a', 0.6, 0.5, 'blei'))
    g = garn(zusammen('garn', ra, *teile_))
    sp = np.linspace(0, 2 * np.pi, 9, endpoint=False)
    form = ringnetz([huelle_(sp, np.full(9, z)) * [1.10, 1.10, 1] for z in (0.012, -0.03, -0.09, -0.16, -0.23, -0.285)] + [huelle_(sp[::3], np.full(3, -0.302))], (True, True), 'buendel')
    fern = ringnetz([huelle_(sp[::3], np.full(3, z)) * [1.15, 1.15, 1] for z in (0.010, -0.14, -0.30)], (True, True), 'buendel_fern')
    return zusammen('buendel', kern, g, b), form, fern


def leine(von, nach, r=0.0036):
    L = np.linspace(0, 1, 60)[:, None] * (np.asarray(nach, float) - von) + von
    return garn(seil(L, r), '#9a8252'), sk.wulst(np.array([von, nach], float), r * 1.15, False, 'leine', 1, None, 4), sk.wulst(np.array([von, nach], float), r * 1.4, False, 'leine_fern', 1, None, 3)
