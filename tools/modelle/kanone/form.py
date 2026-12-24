"""Feldgeschütz, Teil 1: die feinen Einzelteile (Bronzerohr, Holzlafette, Speichenräder, Eisenbeschläge, Zubehör).

Achsen wie bei den Figuren: oben = +z, vorn (Mündung) = −y, links = +x; Mensch = 1,0 hoch. Nullpunkt: unter der Radachse, am Boden.
Der Lafettenschwanz liegt hinten auf dem Boden; an zwei Griffstangen hebt und schiebt der Kanonier das Geschütz.
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lib import formen, material, skulptur as sk, szene  # noqa: E402

RAD_R = 0.340          # Halbmesser des Rads mit Eisenreifen
SPUR = 0.305           # Radmitte links/rechts
ROHR_Z = 0.462         # Höhe der Rohrachse
ZAPFEN_Y = -0.030      # Schildzapfen (dort dreht sich das Rohr)
SPEICHEN = 12
MUENDUNG = (0.0, -0.590, ROHR_Z)
ZUENDLOCH = (0.0, 0.205, ROHR_Z + 0.060)
GRIFF = (0.150, 1.035, 0.215)      # Griffstange links, dort packt die Hand
KALIBER = 0.0235

# Umriss einer Lafettenwand (y, z), im Uhrzeigersinn
WAND = np.array([(-0.215, 0.362), (-0.208, 0.428), (-0.150, 0.452), (-0.075, 0.462), (0.020, 0.462), (0.070, 0.452), (0.105, 0.424), (0.250, 0.402),
                 (0.330, 0.372), (0.520, 0.262), (0.700, 0.166), (0.850, 0.098), (0.945, 0.078), (0.978, 0.052), (0.975, 0.020), (0.940, 0.002), (0.870, 0.000),
                 (0.780, 0.028), (0.620, 0.110), (0.430, 0.212), (0.290, 0.286), (0.170, 0.322), (0.060, 0.330), (-0.150, 0.332)])
WAND_DICK = 0.0185     # halbe Dicke

# Rohr: (y, Halbmesser) von der Traube hinten bis zur Mündung
ROHR = [(0.352, 0.000), (0.351, 0.010), (0.345, 0.0165), (0.336, 0.0190), (0.326, 0.0170), (0.319, 0.0120), (0.313, 0.0105), (0.306, 0.0125), (0.301, 0.0230),
        (0.296, 0.0420), (0.291, 0.0560), (0.287, 0.0605), (0.283, 0.0665), (0.274, 0.0675), (0.266, 0.0660), (0.262, 0.0610), (0.256, 0.0605), (0.226, 0.0592),
        (0.222, 0.0622), (0.214, 0.0628), (0.208, 0.0618), (0.204, 0.0582), (0.120, 0.0560), (0.112, 0.0555), (0.108, 0.0592), (0.098, 0.0602), (0.088, 0.0588),
        (0.084, 0.0530), (0.010, 0.0508), (-0.120, 0.0472), (-0.126, 0.0502), (-0.134, 0.0510), (-0.142, 0.0498), (-0.147, 0.0452), (-0.300, 0.0406),
        (-0.440, 0.0368), (-0.446, 0.0395), (-0.452, 0.0400), (-0.458, 0.0392), (-0.463, 0.0360), (-0.500, 0.0362), (-0.530, 0.0392), (-0.552, 0.0440),
        (-0.566, 0.0478), (-0.574, 0.0484), (-0.580, 0.0462), (-0.586, 0.0440), (-0.590, 0.0400), (-0.590, 0.0270), (-0.586, KALIBER)]


def wand_x(y):
    """Abstand der Lafettenwand von der Mitte: hinten laufen die Wände zusammen."""
    return np.interp(y, [0.28, 0.97], [0.0835, 0.0480])


def lathe(profil, seg, achse, mitte=(0, 0, 0), name='dreh', deckel=False):
    """Drehteil: profil = [(Lage auf der Achse, Halbmesser)…] um die Achse 'x' oder 'y'."""
    Q = np.asarray(profil, float)
    w = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    c, s = np.cos(w), np.sin(w)
    K = np.zeros((len(Q), seg, 3))
    a, b = (0, 1) if achse == 'x' else (1, 0)
    K[..., a] = Q[:, None, 0]
    K[..., b] = Q[:, 1:2] * s
    K[..., 2] = Q[:, 1:2] * c
    return formen.aussen_richten(formen.ringe(name, K + np.asarray(mitte, float), deckel, deckel))


def dicht(profil, schritt=0.0012, rund=1):
    """Profil fein abtasten; Ecken bleiben als kleine Rundung."""
    Q = np.asarray(profil, float)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = np.linspace(0, l[-1], int(l[-1] / schritt) + 2)
    R = np.stack([np.interp(t, l, Q[:, i]) for i in range(2)], 1)
    for _ in range(rund):
        R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
    return R


def vieleck(U):
    """Abstand zu einem Vieleck in der Ebene (innen negativ)."""
    U = np.asarray(U, float)

    def f(q):
        d = np.full(len(q), np.inf)
        innen = np.zeros(len(q), bool)
        for a, b in zip(U, np.roll(U, -1, 0)):
            e, w = b - a, q - a
            t = np.clip(w @ e / (e @ e), 0, 1)
            d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1))
            c = ((a[1] > q[:, 1]) != (b[1] > q[:, 1]))
            if c.any():
                x = a[0] + (q[:, 1] - a[1]) * e[0] / (e[1] if abs(e[1]) > 1e-12 else 1e-12)
                innen ^= c & (q[:, 0] < x)
        return np.sqrt(d) * np.where(innen, -1, 1)
    return f


def brett(umriss, mitte_x, halb, rund=0.004, spiel=0.0015):
    """Brett mit freiem Umriss (y, z); mitte_x(y) = Lage quer, halb = halbe Dicke. Kanten gerundet und abgestoßen."""
    v = vieleck(umriss)
    U = np.asarray(umriss)
    m = max(abs(mitte_x(U[:, 0])))

    def f(P):
        q = P[:, 1:3]
        x = np.abs(P[:, 0] - mitte_x(P[:, 1])) - halb + rund
        d = v(q) + rund + sk.rauschen(P, 26, 2, 3) * 0.0012
        return np.minimum(np.maximum(x, d), 0) + np.hypot(np.maximum(x, 0), np.maximum(d, 0)) - rund + sk.rauschen(P, 60, 2, 8) * 0.0005
    return formen.Form(f, [-m - halb - spiel, U[:, 0].min() - spiel, U[:, 1].min() - spiel], [m + halb + spiel, U[:, 0].max() + spiel, U[:, 1].max() + spiel])


def faser(ob, laengs=(0, 1, 0), quer=(1, 0, 0), saat=0):
    P = szene.punkte(ob)
    l, q = np.asarray(laengs, float), np.asarray(quer, float)
    l, q = l / np.linalg.norm(l), q / np.linalg.norm(q)
    d = np.cross(l, q)
    szene.merkmal(ob, 'faser', np.stack([P @ q + saat * 0.37, P @ d + saat * 0.21, P @ l], 1))
    return ob


def tonung(ob, f):
    szene.merkmal(ob, 'tonung', np.clip(f, 0, 1)[:, None] * np.ones(3))
    return ob


def nagel(p, n, r=0.006, hoch=0.0035, name='nagel'):
    """Geschmiedeter Nagelkopf auf einer Fläche."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    a = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0))
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    w = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    k = 1 + 0.06 * np.sin(4 * w + r * 900)
    K = [np.asarray(p) + n * h + (np.outer(np.cos(w), a) + np.outer(np.sin(w), b)) * (k * q)[:, None] * r for h, q in
         [(-0.002, 1.0), (hoch * 0.35, 1.0), (hoch * 0.8, 0.72), (hoch, 0.35), (hoch * 1.02, 0.02)]]
    return formen.aussen_richten(formen.ringe(name, K, True, True))


def bandeisen(linie, normalen, breite, dicke, name='band', quer=None):
    """Flaches Eisenband entlang einer Linie auf einer Oberfläche (Querschnitt gerundet, leicht gehämmert)."""
    L, N = np.asarray(linie, float), np.asarray(normalen, float)
    T = np.gradient(L, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = N / np.linalg.norm(N, axis=1, keepdims=True)
    S = np.cross(T, N) if quer is None else np.asarray(quer, float) * np.ones_like(L)
    q = [(-1, -0.6), (-1, 0.55), (-0.90, 0.92), (-0.5, 1.0), (0, 1.02), (0.5, 1.0), (0.90, 0.92), (1, 0.55), (1, -0.6), (0, -0.6)]
    rau = 1 + 0.05 * sk.rauschen(L, 60, 2, 5)
    K = np.stack([L + S * a * breite / 2 * rau[:, None] + N * h * dicke for a, h in q], 1)
    return formen.aussen_richten(formen.ringe(name, K, True, True))


def ums_brett(y0, z0, y1, z1, seite, breite=0.022, dicke=0.0035, name='band'):
    """Eisenband um eine Lafettenwand: außen quer über die Wand von (y0,z0) nach (y1,z1), oben und unten umgeschlagen."""
    h = WAND_DICK
    a, b = np.array([wand_x(y0) * seite, y0, z0]), np.array([wand_x(y1) * seite, y1, z1])
    u = (b - a) / np.linalg.norm(b - a)
    e = np.array([seite, 0, 0.0])
    ecke = [a - e * h * 0.9, a + e * (h - 0.004), a + e * h + u * 0.004]
    ecke2 = [b + e * h - u * 0.004, b + e * (h - 0.004), b - e * h * 0.9]
    N = [-u, -u * 0.8 + e * 0.4, e, e, u * 0.8 + e * 0.4, u]
    P = np.array(ecke + ecke2)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.linspace(0, t[-1], 60)
    L = np.stack([np.interp(q, t, P[:, i]) for i in range(3)], 1)
    M = np.stack([np.interp(q, t, np.array(N)[:, i]) for i in range(3)], 1)
    for _ in range(2):
        L[1:-1] = (L[:-2] + L[1:-1] * 2 + L[2:]) / 4
        M[1:-1] = (M[:-2] + M[1:-1] * 2 + M[2:]) / 4
    s = np.cross(u, e)
    ob = bandeisen(L, M, breite, dicke, name, quer=s)
    n = [nagel(a + e * h + u * t + e * dicke, e, 0.0055, 0.003) for t in (0.018, np.linalg.norm(b - a) - 0.018)]
    return [ob] + n


# --- die Teile ---
def rohr():
    P = dicht(ROHR + [(-0.50, KALIBER), (-0.45, 0.0)], 0.0011, 2)
    ob = lathe(P, 220, 'y', (0, 0, ROHR_Z), 'rohr')
    Q = szene.punkte(ob)
    r = np.hypot(Q[:, 0], Q[:, 2] - ROHR_Z)
    w = np.arctan2(Q[:, 0], Q[:, 2] - ROHR_Z)
    y = Q[:, 1]
    aussen = r > KALIBER + 0.004
    h = sk.rauschen(Q, 34, 3, 2) * 0.0005 + sk.rauschen(Q, 160, 2, 5) * 0.00015
    # gegossener Zierrat: Blattkranz vor dem Mündungskopf und am Bodenstück, Wappenfeld ohne Zeichen
    def blaetter(y0, y1, n, hoch):
        t = np.clip((y - y0) / (y1 - y0), 0, 1)
        x = (w * n / (2 * np.pi)) % 1 - 0.5
        b = np.sqrt(np.clip(1 - t, 0, 1)) * 0.46
        da = (y > min(y0, y1)) & (y < max(y0, y1))
        k = sk.weich(b - np.abs(x), 0.0, 0.10) * (1 - 0.55 * np.exp(-(x / 0.05) ** 2))
        return np.where(da, k * hoch, 0)
    h += blaetter(0.080, 0.030, 16, 0.0024) + blaetter(-0.150, -0.205, 14, 0.0020) + blaetter(-0.436, -0.390, 12, 0.0018)
    d = np.hypot(w * 0.050 / 0.024, (y + 0.028) / 0.034)
    h += (np.exp(-((d - 1) / 0.13) ** 2) * 0.0022 + sk.weich(d, 0.62, 0.45) * 0.0012) * (np.abs(w) < 1.2)
    sk.verschieben(ob, np.where(aussen, h, 0))
    tonung(ob, np.where(aussen, 1.0 - 0.10 * sk.weich(-y, 0.50, 0.59), 0.25) * (1 - 0.5 * sk.weich(r, KALIBER + 0.012, KALIBER) * (y < -0.55)))
    teile = [ob]
    # Zündloch mit Pfanne und Zündfeld
    z = formen.scheibe((0, ZUENDLOCH[1], ROHR_Z + 0.0592), 0.0095, 0.0032, 'z', 0.0015).minus(formen.scheibe((0, ZUENDLOCH[1], ROHR_Z + 0.064), 0.0045, 0.004, 'z', 0.001), 0.001)
    teile.append(tonung(o := z.netz('zuendloch', 0.0006), np.where(np.hypot(szene.punkte(o)[:, 0], szene.punkte(o)[:, 1] - ZUENDLOCH[1]) < 0.0052, 0.12, 0.9)))
    # Schildzapfen
    zp = formen.vereinen(formen.scheibe((0, ZAPFEN_Y, ROHR_Z - 0.004), 0.0205, 0.106, 'x', 0.003), formen.scheibe((0, ZAPFEN_Y, ROHR_Z - 0.004), 0.029, 0.062, 'x', 0.003), weich=0.004)
    teile.append(zp.netz('zapfen', 0.0013))
    # Delphine: zwei geschwungene Henkel über dem Schwerpunkt
    for s in (1, -1):
        L = [(s * 0.021, 0.040, ROHR_Z + 0.044), (s * 0.026, 0.034, ROHR_Z + 0.063), (s * 0.030, 0.010, ROHR_Z + 0.078), (s * 0.030, -0.030, ROHR_Z + 0.080), (s * 0.028, -0.062, ROHR_Z + 0.070),
             (s * 0.022, -0.080, ROHR_Z + 0.052), (s * 0.020, -0.088, ROHR_Z + 0.040)]
        d = formen.schlauch(L, [0.0085, 0.0078, 0.0068, 0.0066, 0.0074, 0.0088, 0.0092], 0.003, 7)
        d = formen.vereinen(d, formen.ellipsoid((s * 0.0255, -0.076, ROHR_Z + 0.061), (0.009, 0.012, 0.010)), formen.ellipsoid((s * 0.030, -0.006, ROHR_Z + 0.086), (0.0028, 0.014, 0.008)), weich=0.005)
        teile.append(d.versetzt(lambda P: 0.0006 * np.sin(P[:, 1] * 900), 0.001).netz('delphin', 0.0011))
    m = material.messing('#7e623c', 'bronze', 1.0, relief=0.7)
    return szene.verbinden([_stoff(o, m) for o in teile], 'rohr')


def _stoff(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


def lafette():
    """Holzteile der Lafette: zwei Wände, Riegel, Achsstock, Richtkeil, Griffstangen."""
    H = material.holz('#6d5134', 'eiche', 1.0, schmutz=0.55)
    aus = []
    for s in (1, -1):
        ob = brett(WAND, lambda y: wand_x(y) * s, WAND_DICK).netz('wand', 0.0024)
        P = szene.punkte(ob)
        # Fasern folgen der Schweifung der Wand
        zm = np.interp(P[:, 1], [-0.2, 0.1, 0.3, 0.96], [0.395, 0.385, 0.32, 0.035])
        szene.merkmal(ob, 'faser', np.stack([P[:, 2] - zm + s * 0.3, P[:, 0] * 1.0, P[:, 1]], 1))
        sk.verschieben(ob, 0.0012 * (sk.grate(P * [1, 0.10, 1], 60, 2, 3 + s) - 0.4) - 0.0022 * sk.weich(sk.rauschen(P, 17, 2, 9 + s), 0.42, 0.62))
        tonung(ob, 0.86 + 0.14 * sk.rauschen(P, 5, 2, s + 4) - 0.25 * sk.weich(P[:, 2], 0.05, 0.0))
        aus.append(ob)
    riegel = [((0, -0.165, 0.392), (0.070, 0.022, 0.030)), ((0, 0.235, 0.345), (0.070, 0.026, 0.028)), ((0, 0.500, 0.225), (0.060, 0.024, 0.026)), ((0, 0.885, 0.048), (0.042, 0.062, 0.030))]
    for i, (c, h) in enumerate(riegel):
        aus.append(faser(formen.quader(c, h, 0.004).versetzt(lambda P: sk.rauschen(P, 50, 2, 2) * 0.0008, 0.002).netz('riegel', 0.0024), (1, 0, 0), (0, 1, 0), i + 3))
    ach = formen.quader((0, 0, 0.330), (0.241, 0.036, 0.036), 0.007).versetzt(lambda P: sk.rauschen(P, 40, 2, 6) * 0.001, 0.002)
    aus.append(faser(ach.netz('achsstock', 0.0026), (1, 0, 0), (0, 1, 0), 11))
    # Richtkeil auf dem mittleren Riegel, mit Griff nach hinten
    keil = brett([(0.150, 0.372), (0.310, 0.372), (0.310, 0.399), (0.150, 0.384)], lambda y: 0 * y, 0.032, 0.003)
    aus.append(faser(keil.netz('keil', 0.0022), (0, 1, 0), (1, 0, 0), 17))
    aus.append(faser(formen.schlauch([(0, 0.305, 0.386), (0, 0.330, 0.386), (0, 0.352, 0.387), (0, 0.366, 0.387)], [0.0075, 0.0062, 0.0095, 0.0070], 0.003).netz('keilgriff', 0.0015), saat=19))
    for s in (1, -1):
        L = formen.kurve(griffstange(s), 40)
        st = formen.schlauch(L[::4], np.interp(np.linspace(0, 1, len(L[::4])), [0, 0.55, 0.8, 0.93, 1], [0.0150, 0.0145, 0.0125, 0.0125, 0.0140]), 0.0, 3).versetzt(lambda P: sk.rauschen(P, 50, 2, 6 + s) * 0.0007, 0.002)
        ob = faser(st.netz('griffstange', 0.0018), (0, 1, 0), (1, 0, 0), 23 + s)
        P = szene.punkte(ob)
        tonung(ob, 1.0 - 0.28 * sk.weich(P[:, 1], 0.95, 1.0))  # dunkel gegriffen
        aus.append(ob)
    return szene.verbinden([_stoff(o, H) for o in aus], 'lafette')


def griffstange(s):
    return [(s * 0.090, 0.600, 0.246), (s * 0.090, 0.720, 0.200), (s * 0.106, 0.840, 0.176), (s * 0.133, 0.950, 0.190), (s * GRIFF[0], GRIFF[1], GRIFF[2]), (s * 0.155, 1.085, 0.228)]


def eisen_lafette():
    E = material.stahl('#4b4a4a', 'eisen', 1.0, schmutz=0.25, rost=0.55)
    aus = []
    o = lambda y: np.interp(y, WAND[:14, 0], WAND[:14, 1])     # Oberkante der Wand  # noqa: E731
    U = WAND[14:][::-1]
    u = lambda y: np.interp(y, U[:, 0], U[:, 1])                   # Unterkante  # noqa: E731
    for s in (1, -1):
        for y, schraeg in ((-0.135, 0.0), (0.140, 0.012), (0.400, 0.055), (0.645, 0.050), (0.830, 0.035)):
            aus += ums_brett(y + schraeg, o(y + schraeg), y - schraeg, u(y - schraeg), s, 0.024)
        # Beschlag auf der Oberkante, vom Zapfenlager bis zum Schwanz, mit Nägeln
        y = np.linspace(0.115, 0.960, 170)
        L = np.stack([wand_x(y) * s, y, o(y)], 1)
        for _ in range(6):
            L[1:-1, 2] = (L[:-2, 2] + L[1:-1, 2] * 2 + L[2:, 2]) / 4
        T = np.gradient(L, axis=0)
        N = np.stack([0 * y, -T[:, 2], T[:, 1]], 1)
        aus.append(bandeisen(L, N, 0.026, 0.0030, 'kantenband', quer=(1, 0, 0)))
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        aus += [nagel(L[i] + N[i] * 0.0030, N[i], 0.0050, 0.0028) for i in range(8, 168, 16)]
        # Zapfenlager: Deckel über dem Schildzapfen, Bolzen mit Kette
        w = np.radians(np.linspace(-78, 78, 40))
        yy = np.r_[np.linspace(-0.105, -0.058, 10), ZAPFEN_Y + np.sin(w) * 0.0245, np.linspace(-0.002, 0.045, 10)]
        zz = np.r_[np.full(10, 0.4640), ROHR_Z - 0.004 + np.cos(w) * 0.0245, np.full(10, 0.4640)]
        zz = np.maximum(zz, 0.4640)
        L = np.stack([np.full(len(yy), 0.0835 * s), yy, zz], 1)
        for _ in range(4):
            L[1:-1] = (L[:-2] + L[1:-1] * 2 + L[2:]) / 4
        T = np.gradient(L, axis=0)
        aus.append(bandeisen(L, np.stack([0 * yy, -T[:, 2], T[:, 1]], 1), 0.032, 0.0048, 'lagerdeckel', quer=(1, 0, 0)))
        for yb in (-0.088, 0.030):
            aus.append(formen.vereinen(formen.scheibe((0.0835 * s, yb, 0.4735), 0.0060, 0.0080, 'z', 0.0015), formen.scheibe((0.0835 * s, yb, 0.4700), 0.0098, 0.0028, 'z', 0.0012)).netz('bolzen', 0.0011))
        # Achsbügel: Band um den Achsstock
        for x in (0.128, 0.222):
            w = np.linspace(0, 2 * np.pi, 72, endpoint=False)
            k = (np.abs(np.cos(w)) ** 6 + np.abs(np.sin(w)) ** 6) ** (-1 / 6)
            R = np.stack([np.full(72, x * s), np.cos(w) * k * 0.0375, 0.330 + np.sin(w) * k * 0.0375], 1)
            Nn = R - [x * s, 0, 0.330]
            Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
            q = [(-1, -0.5), (-1, 0.6), (-0.8, 1), (0.8, 1), (1, 0.6), (1, -0.5)]
            aus.append(formen.aussen_richten(formen.ringe('achsband', [R + np.array([a * 0.011, 0, 0]) + Nn * h * 0.0035 for a, h in q + q[:1]], False, False)))
        # Schellen der Griffstangen
        for y in (0.655, 0.755):
            K = formen.kurve(griffstange(s), 80)
            i = int(np.argmin(np.abs(K[:, 1] - y)))
            t = K[i + 1] - K[i - 1]
            R = formen.ring(K[i], 0.0185, 0.0185, 40, t, (0, 0, 1))
            aus.append(sk.wulst(R, 0.0048, True, 'schelle', 0.55))
    # Schwanzblech mit Protzring
    y = np.linspace(0.985, 0.840, 30)
    L = np.stack([0 * y, y, np.interp(y, [0.84, 0.95, 0.985], [0.083, 0.081, 0.072])], 1)
    aus.append(bandeisen(L, np.tile([0, 0, 1.0], (30, 1)), 0.100, 0.0035, 'schwanzblech', quer=(1, 0, 0)))
    aus += [nagel((x, yy, 0.0855), (0, 0, 1), 0.0052, 0.003) for x in (-0.040, 0.040) for yy in (0.862, 0.930)]
    R = formen.ring((0, 0.905, 0.102), 0.026, 0.026, 60, (0, 1, 0.25), (0, 0, 1))
    aus.append(sk.wulst(R, 0.0062, True, 'protzring'))
    aus.append(formen.schlauch([(-0.012, 0.905, 0.080), (-0.009, 0.905, 0.092), (0, 0.905, 0.097), (0.009, 0.905, 0.092), (0.012, 0.905, 0.080)], 0.0050, 0.002).netz('oese', 0.0012))
    # Achsschenkel (Eisen) bis in die Nabe, mit Vorstecker
    for s in (1, -1):
        aus.append(formen.scheibe((s * 0.315, 0, 0.340), 0.0165, 0.078, 'x', 0.003).netz('schenkel', 0.0016))
        aus.append(formen.schlauch([(s * 0.381, 0, 0.313), (s * 0.381, 0, 0.360), (s * 0.383, 0, 0.368)], [0.0042, 0.0042, 0.0062], 0.002).netz('vorstecker', 0.0012))
    # Ringe und Haken an der Außenseite (Seil, Wischer)
    for s in (1, -1):
        for y in (0.180, 0.470):
            x = wand_x(y) + WAND_DICK
            z = float(o(y)) - 0.052
            aus.append(formen.schlauch([(s * x, y, z + 0.012), (s * (x + 0.014), y, z + 0.004), (s * (x + 0.024), y, z - 0.004), (s * (x + 0.026), y, z + 0.010), (s * (x + 0.026), y, z + 0.018)], [0.0045] * 5, 0.002).netz('haken', 0.0012))
    return szene.verbinden([_stoff(q, E) for q in aus], 'eisen')


def wischer_linie():
    """Wischer/Ladestock, der rechts an der Lafette in zwei Haken liegt."""
    x = lambda y: -(wand_x(y) + WAND_DICK + 0.020)   # noqa: E731
    a, b = np.array([x(0.18) - 0.002, 0.180, 0.369]), np.array([x(0.47) - 0.002, 0.470, 0.246])
    d = (b - a) / np.linalg.norm(b - a)
    return a - d * 0.155, b + d * 0.150


def zubehoer():
    """Wischer an den Haken, Löscheimer unter der Lafette, Seil."""
    aus = []
    a, b = wischer_linie()
    d = (b - a) / np.linalg.norm(b - a)
    H = material.holz('#8c6b42', 'stange', 1.0, schmutz=0.2)
    st = faser(formen.knochen(a, b, 0.0082, 0.0082).netz('stange', 0.0016), d, (1, 0, 0), 5)
    aus.append(_stoff(st, H))
    F = material.vlies('#b9a988', 'wischerfell', 0.8, 0.55)
    k = formen.knochen(b - d * 0.010, b + d * 0.055, 0.0205, 0.0205).versetzt(lambda P: sk.rauschen(P, 130, 3, 2) * 0.0030, 0.004)
    aus.append(_stoff(k.netz('wischerkopf', 0.0014), F))
    k = formen.knochen(a - d * 0.030, a + d * 0.010, 0.0190, 0.0190).schnitt(formen.halbraum(a - d * 0.034, -d), 0.003).schnitt(formen.halbraum(a + d * 0.014, d), 0.003)
    aus.append(_stoff(faser(k.netz('setzkopf', 0.0014), d, (1, 0, 0), 9), H))
    # Eimer
    E = material.stahl('#4b4a4a', 'reifen', 1.0, schmutz=0.3, rost=0.6)
    c = np.array([0.0, 0.150, 0.170])
    n = 12
    def dauben(P):
        w = np.arctan2(P[:, 0] - c[0], P[:, 1] - c[1])
        x = (w * n / (2 * np.pi)) % 1
        return -0.0014 * np.exp(-(np.minimum(x, 1 - x) / 0.035) ** 2) + sk.rauschen(P, 50, 2, 4) * 0.0005
    prof = [(0.0, 0.0), (0.0, 0.0435), (0.0935, 0.0515), (0.0935, 0.0465), (0.074, 0.0450), (0.074, 0.0)]
    Q = dicht(prof, 0.0014, 1)
    w = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    K = np.stack([c[0] + Q[:, 1:2] * np.sin(w), c[1] + Q[:, 1:2] * np.cos(w), c[2] - 0.045 + Q[:, :1] * np.ones(160)], -1)
    ei = formen.aussen_richten(formen.ringe('eimer', K))
    P = szene.punkte(ei)
    sk.verschieben(ei, dauben(P))
    szene.merkmal(ei, 'faser', np.stack([np.arctan2(P[:, 0], P[:, 1] - c[1]) * 0.05, np.hypot(P[:, 0], P[:, 1] - c[1]), P[:, 2]], 1))
    tief = (np.hypot(P[:, 0], P[:, 1] - c[1]) < 0.0445) & (P[:, 2] > c[2])
    tonung(ei, np.where(tief, 0.18, 0.85))
    aus.append(_stoff(ei, material.holz('#6a5136', 'dauben', 1.0, schmutz=0.4)))
    for z, r in ((-0.030, 0.0452), (0.030, 0.0502)):
        R = formen.ring(c + [0, 0, z], r, r, 80)
        aus.append(_stoff(sk.wulst(R, 0.0055, True, 'eimerreif', 0.35), E))
    # Bügel und Aufhängung am Achsstock
    T = [c + [0.049, 0, 0.040], c + [0.047, -0.030, 0.090], c + [0.0, -0.062, 0.135], c + [-0.047, -0.030, 0.090], c + [-0.049, 0, 0.040]]
    aus.append(_stoff(formen.schlauch(T, 0.0036, 0, 8).netz('buegel', 0.0012), E))
    # aufgerolltes Zugseil am linken Haken
    S = material.leinen('#a08a5e', 'seil', 0.8, 0.4)
    x = wand_x(0.18) + WAND_DICK + 0.020
    m = np.array([x, 0.186, 0.330])
    t = np.linspace(0, 1, 700)
    wi = t * 2 * np.pi * 5
    r = 0.040 + 0.006 * np.sin(wi * 0.37 + 1) + 0.004 * np.sin(wi * 0.21)
    L = m + np.stack([0.010 * np.sin(t * 9.0) * 0.8 + 0.006 * np.cos(wi * 0.5), np.sin(wi) * r * 0.80, np.cos(wi) * r * 1.35], 1)
    aus.append(_stoff(seil(L, 0.0052), S))
    return szene.verbinden(aus, 'zubehoer')


def seil(L, r, drall=0.022, name='seil'):
    """Gedrehtes Seil aus drei Litzen entlang einer Linie."""
    T = np.gradient(L, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = np.cross(T, [1.0, 0.05, 0.02])
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    B = np.cross(T, A)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    w = np.linspace(0, 2 * np.pi, 18, endpoint=False)
    K = []
    for i in range(len(L)):
        q = r * (0.80 + 0.26 * np.abs(np.cos(1.5 * (w - s[i] / drall * 2 * np.pi / 1.0))))
        K.append(L[i] + np.outer(np.cos(w) * q, A[i]) + np.outer(np.sin(w) * q, B[i]))
    return formen.aussen_richten(formen.ringe(name, K, True, True))


FELGE = [(-0.0225, 0.2760), (-0.0205, 0.2725), (0.0205, 0.2725), (0.0225, 0.2760), (0.0225, 0.3290), (0.0205, 0.3325), (-0.0205, 0.3325), (-0.0225, 0.3290), (-0.0225, 0.2760)]
REIFEN = [(-0.0245, 0.3310), (-0.0245, 0.3380), (-0.0220, 0.3400), (0.0220, 0.3400), (0.0245, 0.3380), (0.0245, 0.3310), (-0.0245, 0.3310)]
NABE = [(-0.062, 0.018), (-0.062, 0.036), (-0.058, 0.0385), (-0.044, 0.0395), (-0.030, 0.0455), (-0.018, 0.0500), (0.018, 0.0500), (0.030, 0.0460), (0.046, 0.0385), (0.064, 0.0345), (0.070, 0.0325), (0.070, 0.017)]
STURZ = 0.012   # die Speichen stehen schräg nach außen


def rad():
    """Ein Rad um den Nullpunkt, Achse = x, außen = +x: Nabe, 12 Speichen, 6 Felgenstücke, Eisenreifen mit Nägeln."""
    H = material.holz('#705336', 'radholz', 1.0, schmutz=0.75)
    E = material.stahl('#4b4a4a', 'reifeneisen', 1.0, schmutz=0.55, rost=0.55)
    holz, eisen = [], []
    # Felge
    f = lathe(dicht(FELGE, 0.0016, 2), 520, 'x', (STURZ, 0, 0), 'felge')
    P = szene.punkte(f)
    w = np.arctan2(P[:, 1], P[:, 2])
    r = np.hypot(P[:, 1], P[:, 2])
    x = (w * 6 / (2 * np.pi)) % 1
    fuge = np.exp(-(np.minimum(x, 1 - x) * 2 * np.pi / 6 * r / 0.0016) ** 2)
    stueck = np.floor((w / (2 * np.pi) % 1) * 6)
    sk.verschieben(f, -0.0030 * fuge + sk.rauschen(P, 45, 2, 3) * 0.0007 - 0.002 * sk.weich(sk.rauschen(P, 16, 2, 7), 0.45, 0.65))
    szene.merkmal(f, 'faser', np.stack([r + stueck * 0.31, P[:, 0] + stueck * 0.13, w * 0.30], 1))
    tonung(f, (0.84 + 0.16 * np.sin(stueck * 2.4 + 1)) * (1 - 0.6 * fuge))
    holz.append(f)
    # Speichen
    for i in range(SPEICHEN):
        a = 2 * np.pi * (i + 0.5) / SPEICHEN
        R = np.linspace(0.040, 0.285, 90)
        rx = np.interp(R, [0.04, 0.09, 0.25, 0.285], [0.0135, 0.0120, 0.0098, 0.0108])
        ry = np.interp(R, [0.04, 0.09, 0.25, 0.285], [0.0170, 0.0135, 0.0100, 0.0105])
        xm = np.interp(R, [0.04, 0.285], [0.0, STURZ])
        v = np.linspace(0, 2 * np.pi, 28, endpoint=False)
        k = (np.abs(np.cos(v)) ** 2.7 + np.abs(np.sin(v)) ** 2.7) ** (-1 / 2.7)
        e, q = np.array([0, np.sin(a), np.cos(a)]), np.array([0, np.cos(a), -np.sin(a)])
        K = np.array([[xx, 0, 0] + e * rr + np.outer(np.cos(v) * k * b, [1, 0, 0]) + np.outer(np.sin(v) * k * c, q) for rr, b, c, xx in zip(R, rx, ry, xm)])
        sp = formen.aussen_richten(formen.ringe('speiche', K, True, True))
        P = szene.punkte(sp)
        sk.verschieben(sp, sk.rauschen(P, 48, 2, i) * 0.0009)
        szene.merkmal(sp, 'faser', np.stack([P[:, 0] + i * 0.17, P @ q + i * 0.09, P @ e], 1))
        tonung(sp, np.full(len(P), 0.80 + 0.2 * ((i * 7) % 5) / 4))
        holz.append(sp)
    n = lathe(dicht(NABE, 0.0014, 2), 200, 'x', name='nabe', deckel=True)
    P = szene.punkte(n)
    sk.verschieben(n, sk.rauschen(P * [0.3, 1, 1], 60, 2, 5) * 0.0009)
    szene.merkmal(n, 'faser', np.stack([P[:, 1], P[:, 2], P[:, 0]], 1))
    holz.append(n)
    ri = lathe(dicht(REIFEN, 0.0016, 1), 420, 'x', (STURZ, 0, 0), 'reifen')
    P = szene.punkte(ri)
    sk.verschieben(ri, sk.rauschen(P, 30, 2, 8) * 0.0008)
    eisen.append(ri)
    for i in range(24):
        a = 2 * np.pi * (i + 0.25) / 24
        e = np.array([0, np.sin(a), np.cos(a)])
        eisen.append(nagel(e * 0.3400 + [STURZ + (0.010 if i % 2 else -0.010), 0, 0], e, 0.0062, 0.0022))
    for xx, rr in ((-0.052, 0.0392), (-0.024, 0.0478), (0.024, 0.0488), (0.060, 0.0352)):
        eisen.append(lathe(dicht([(xx - 0.0065, rr - 0.003), (xx - 0.0065, rr + 0.002), (xx - 0.004, rr + 0.0034), (xx + 0.004, rr + 0.0034), (xx + 0.0065, rr + 0.002), (xx + 0.0065, rr - 0.003)], 0.001, 1), 120, 'x', name='nabenring'))
    a = szene.verbinden([_stoff(o, H) for o in holz], 'rad_holz')
    b = szene.verbinden([_stoff(o, E) for o in eisen], 'rad_eisen')
    return a, b


def alle():
    """Alle feinen Teile bauen. Das linke Rad steht an seinem Platz, das rechte ist sein Spiegelbild (teilt sich die Bilder)."""
    teile = dict(rohr=rohr(), lafette=lafette(), eisen=eisen_lafette(), zubehoer=zubehoer())
    a, b = rad()
    for o in (a, b):
        szene.setze_punkte(o, szene.punkte(o) + [SPUR, 0, RAD_R])
    teile.update(rad_holz=a, rad_eisen=b)
    return teile
