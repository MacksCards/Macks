"""Die Bauten und der Hausrat des Piratennests – eigene, erfundene Bauweise.

Leitgedanke: Hier wohnt, wer Schiffe ausschlachtet. Alles ist aus Wrackteilen, Treibholz und altem Segeltuch zusammengenagelt.

  haupt      Piratenkontor: das Heck eines alten Schiffs auf einem Pfahlrost, dahinter ein Haus aus Treibholz; Mast mit Ausguck
  turm       Wachturm auf schrägen Stämmen, Brustwehr aus Planken, kleine Kanone
  huette_a   Bretterhütte mit Vordach aus Segeltuch
  huette_b   umgedrehtes Boot auf niedrigen Bretterwänden
  huette_c   Zelt aus einem Segel über Spieren
  teile      Feuerstelle, Palisade (zwei Stücke) und Tor, Steg, Wrack, zwei Vorratsstapel, Kanone in Schanze, Ruderboot
"""
import numpy as np
from dorf.netzbau import kurve, einheit
from dorf.modelle import steine, holzstapel
from .teile import NestBau, rumpfform


# ---------- kleine Teile ----------
def pfahl(b, x, y, z0, z1, r=0.035, neig=(0, 0), farbe=None, seiten=8, spitz=1.0, tau=False, unruhe=0.05):
    a, e = np.array([x, y, z0]), np.array([x + neig[0], y + neig[1], z1])
    f = b.r.uniform(0.75, 1.0) if farbe is None else farbe
    b.rohr([a, (a + e) / 2 + b.r.normal(0, r * 0.25, 3) * (1, 1, 0), e], [r * 1.12, r, r * 0.9 * spitz], 'stamm', seiten, teile=3, unruhe=unruhe, farbe=f)
    if tau:
        d = einheit(e - a)
        p = e - d * 0.06
        b.wicklung(p - d * 0.022, p + d * 0.022, r * 1.10, seiten, 0.85)


def balken(b, a, c, r=0.028, farbe=None, seiten=7):
    a, c = np.asarray(a, float), np.asarray(c, float)
    b.rohr([a, (a + c) / 2 + b.r.normal(0, r * 0.3, 3), c], [r * b.r.uniform(0.95, 1.1), r, r * b.r.uniform(0.85, 1.0)], 'stamm', seiten, teile=2, unruhe=0.04, farbe=b.r.uniform(0.75, 1.0) if farbe is None else farbe)


def knoten(b, p, achse, r):
    d = einheit(achse) * 0.020
    p = np.asarray(p, float)
    b.wicklung(p - d, p + d, r, 8, 0.85)


def bretterboden(b, x0, x1, y0, y1, z, breit=0.105, dick=0.026, farbe=(0.72, 1.0), stoss=True, ragt=0.03, mix=0.12, quer=False):
    """Boden aus Brettern entlang x (quer=True: entlang y), Enden unregelmäßig, manche Reihe gestoßen."""
    if quer:
        x0, x1, y0, y1 = y0, y1, x0, x1
    n = max(1, int(round((y1 - y0) / breit)))
    d = (y1 - y0) / n
    p = (lambda x, y, zz: (y, x, zz)) if quer else (lambda x, y, zz: (x, y, zz))
    for i in range(n):
        y = y0 + (i + 0.5) * d
        teile = [(x0 - b.r.uniform(0, ragt), x1 + b.r.uniform(0, ragt))]
        if stoss and x1 - x0 > 1.2:
            m = x0 + (x1 - x0) * b.r.uniform(0.3, 0.7)
            teile = [(teile[0][0], m - 0.004), (m + 0.004, teile[0][1])]
        for a, c in teile:
            zz = z + b.r.normal(0, 0.003)
            b.planke(p(a, y, zz), p(c, y, zz + b.r.normal(0, 0.003)), d * b.r.uniform(0.90, 0.96), dick, streifen='planken' if b.r.random() < mix else 'bohlen', farbe=b.r.uniform(*farbe), n=2, krumm=0.002, schief=0.25)


def anker(b, ort, grad=0.0, kipp=(0, 0), g=1.0):
    """Stockanker, Länge etwa 0,5: Schaft entlang z, Arme unten."""
    with b.an(ort, grad, kipp, g):
        b.rohr([(0, 0, 0.02), (0, 0, 0.46)], [0.019, 0.013], 'eisen', 6, um_u=1.2, farbe=0.8)
        W = np.radians(np.linspace(-62, 62, 9))
        b.rohr(np.stack([np.sin(W) * 0.21, np.zeros(9), 0.21 - np.cos(W) * 0.21], -1), np.r_[0.010, np.linspace(0.013, 0.021, 4), np.linspace(0.018, 0.010, 4)], 'eisen', 6, teile=8, um_u=1.1, farbe=0.8)
        for s in (-1, 1):
            p = np.array([s * 0.18, 0, 0.115])
            b.brett(p + (s * 0.012, 0, 0.055), p + (-s * 0.030, 0, -0.035), 0.075, 0.012, (s * 0.8, 0, 0.5), 'eisen', 0.75, v=(0.2, 0.8), u0=1.2)
        b.planke((0, -0.17, 0.40), (0, 0.17, 0.40), 0.040, 0.034, (1, 0, 0), farbe=0.75)
        b.rohr([(np.cos(a) * 0.034, 0, 0.49 + np.sin(a) * 0.034) for a in np.linspace(0, 2 * np.pi, 9)], 0.007, 'eisen', 4, teile=8, um_u=1.3, deckel=False)


def leiter(b, a, c, breit=0.17, n=7, r=0.013):
    a, c = np.asarray(a, float), np.asarray(c, float)
    s = einheit(np.cross(c - a, (0, 0, 1.0)))
    for q in (-1, 1):
        balken(b, a + s * q * breit / 2, c + s * q * breit / 2, r * 1.2, seiten=6)
    for i in range(n):
        p = a + (c - a) * (i + 0.7) / (n + 0.4)
        b.rohr([p - s * (breit / 2 + 0.018), p + s * (breit / 2 + 0.018)], r * 0.85, 'stamm', 5, farbe=b.r.uniform(0.7, 1.0))


def fenster(b, m, nr, breit, h, rahmen=0.022, laden=False):
    """Fenster mit Bleiglas auf einer Wand: m = Mitte, nr = Richtung nach außen."""
    m, nr = np.asarray(m, float), einheit(nr)
    s = einheit(np.cross((0, 0, 1.0), nr))
    H = np.array([0, 0, 1.0])
    e = lambda x, z, t=0.0: m + s * x * breit / 2 + H * z * h / 2 + nr * t  # noqa: E731
    b.flicken('fenster', e(-1, -1), e(1, -1), e(1, 1), e(-1, 1), 1.0, ganz=min(1.0, breit / 0.21))
    for x in (-1, 1):
        b.brett(e(x, -1.12, 0.016), e(x, 1.12, 0.016), rahmen, 0.022, nr, 'bohlen', 0.62)
    b.brett(e(-1.2, 1, 0.018), e(1.2, 1, 0.018), rahmen, 0.024, nr, 'bohlen', 0.66)
    b.brett(e(-1.35, -1, 0.034), e(1.35, -1, 0.034), rahmen * 1.1, 0.040, nr, 'bohlen', 0.72)
    if laden:
        for x in (-1, 1):
            for k in range(2):
                q = x * (1.30 + k * 0.42)
                b.planke(e(q, -1.0, 0.020), e(q, 1.0, 0.020), breit * 0.19, 0.012, nr, 'planken', b.r.uniform(0.8, 1.0), n=1, schief=0.15)
            b.brett(e(x * 1.12, 0.55, 0.030), e(x * 1.92, 0.55 + b.r.normal(0, 0.05), 0.030), 0.022, 0.010, nr, 'bohlen', 0.7)


def tuer(b, m, nr, breit, h, offen=False):
    """Brettertür mit Rahmen und Eisenbändern; m = Mitte der Schwelle."""
    m, nr = np.asarray(m, float), einheit(nr)
    s = einheit(np.cross((0, 0, 1.0), nr))
    H = np.array([0, 0, 1.0])
    e = lambda x, z, t=0.0: m + s * x * breit / 2 + H * z * h + nr * t  # noqa: E731
    b.tafel(e(-1, 0, -0.05), e(1, 0, -0.05), e(1, 1, -0.05), e(-1, 1, -0.05), 'schindel', (0, breit), (0.1, 0.9), 0.10)
    for x in (-1, 1):
        b.planke(e(x * 1.10, 0, 0.022), e(x * 1.10, 1.06, 0.022), 0.034, 0.05, nr, 'bohlen', 0.70, n=1, schief=0.0)
    b.planke(e(-1.35, 1.05, 0.028), e(1.35, 1.05, 0.028), 0.045, 0.05, nr, 'bohlen', 0.72, n=1, schief=0.1)
    # Türblatt (offen: nach innen gedreht, man sieht einen dunklen Spalt)
    d = einheit(s * (0.55 if offen else 1.0) - nr * (0.83 if offen else 0.0))
    dn = einheit(np.cross(d, H))
    k = 4
    a = e(-1, 0, 0.0)
    for i in range(k):
        p = a + d * breit * (i + 0.5) / k + H * 0.012
        b.planke(p, p + H * (h - 0.02), breit / k - 0.003, 0.014, dn if dn @ nr > 0 else -dn, 'planken' if i % 2 else 'bohlen', b.r.uniform(0.7, 0.95), n=1, schief=0.03)
    q = (dn if dn @ nr > 0 else -dn) * 0.006
    for z in (0.22, 0.78):
        b.brett(a + H * h * z + q, a + d * breit * 0.92 + H * h * z + q, 0.022, 0.006, q, 'eisen', 0.9, v=(0.3, 0.5), u0=1.1)
    b.kugel(a + d * breit * 0.85 + H * h * 0.5 + q * 1.5, 0.010, 5)


def netzbahn(b, P, farbe=0.9):
    """Fischernetz über eine Fläche gehängt."""
    P = np.asarray(P, float)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[0], axis=0), axis=1))]
    b.gitter(P, (l * 1.4)[None], np.linspace(0, 1, P.shape[0])[:, None], 'netz', farbe)


def rauchfang(b, x, y, z0, z1, r=0.12):
    """Schornstein aus Feldsteinen: Schicht auf Schicht, jeder Stein einzeln."""
    z, k = z0, 0
    b.dreh((x, y, 0), [(r * 0.90, z0), (r * 0.70, z1 + 0.05)], 'stein', 10, 0.45, v=(0.1, 0.9))
    while z < z1:
        q = r * (1 - 0.22 * (z - z0) / (z1 - z0))
        n = 6
        for i in range(n):
            a = (i + 0.5 * (k % 2)) / n * 2 * np.pi + b.r.normal(0, 0.05)
            s = 2 * np.pi * q / n * 0.56
            hh, br = 0.101, s * 0.97 / q
            A, H_ = np.meshgrid(np.array([-1, -0.72, 0.72, 1]) * br + a, np.array([-0.5, -0.34, 0.34, 0.5]) * hh)
            R = q * (0.86 + b.r.uniform(0.10, 0.20) * np.outer([0, 1, 1, 0], [0, 1, 1, 0]))      # nur die Außenseite, gewölbt
            P = np.stack([x + np.cos(A) * R, y + np.sin(A) * R, z + H_ + hh / 2 + b.r.normal(0, 0.003)], -1)
            b.gitter(P, A * q + b.r.uniform(0, 2), 0.15 + H_ / hh * 0.2 + b.r.uniform(0.1, 0.6), 'stein', b.r.uniform(0.66, 1.0))
        z += 0.101; k += 1
    b.dreh((x, y, 0), [(r * 0.55, z1 + 0.03), (r * 0.5, z1 - 0.03), (0, z1 - 0.04)], 'eisen', 8, 0.25, v=(0.3, 0.5, 0.6))
    return z


def segelrolle(b, a, c, r, n=12, seile=6, fall=0.0):
    """aufgetuchtes Segel an einer Rah, mit Bändseln."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = np.linspace(0, 1, n)
    K = a + (c - a) * t[:, None] - np.array([0, 0, 1.0]) * (r * 0.8 + fall * np.abs(np.sin(t * np.pi * seile)))[:, None]
    b.rohr(K, r * (0.55 + 0.45 * np.sin(np.pi * np.clip(t * 1.1 - 0.05, 0, 1)) ** 0.5) * (1 + 0.10 * np.sin(t * 40)), 'segel', 8, teile=n - 1, v=(0.35, 0.95), farbe=0.88)
    for i in range(seile + 1):
        p = a + (c - a) * (i / seile * 0.94 + 0.03)
        d = einheit(c - a) * 0.008
        b.wicklung(p - d - (0, 0, r * 0.45), p + d - (0, 0, r * 0.45), r * 1.25, 7, 0.75)


# ---------- Haupthaus ----------
def haupt():
    b = NestBau(71)
    z = 0.16
    # Pfahlrost: vorn stehen die Pfähle im Wasser
    for y in (-1.36, -0.92, -0.45, 0.0, 0.45, 0.90, 1.30):
        for x in ((-1.34, -0.68, 0.0, 0.68, 1.34) if y in (-1.36, 1.30) else (-1.34, 1.34)):
            pfahl(b, x + b.r.normal(0, 0.012), y, -1.3 if y < 0 else -0.6, z - 0.03, 0.046, farbe=b.r.uniform(0.55, 0.8), seiten=7)
    for y in (-1.37, 1.31):
        balken(b, (-1.42, y, z - 0.055), (1.42, y, z - 0.055), 0.036, 0.75)
    for x in (-1.35, 1.35):
        balken(b, (x, -1.41, z - 0.058), (x, 1.36, z - 0.058), 0.036, 0.75)
    for x0 in (-1.34, 0.0, 0.68):      # Kreuzstreben an der Seeseite
        balken(b, (x0, -1.40, -0.42), (x0 + 0.66, -1.40, z - 0.06), 0.022, 0.6)
    bretterboden(b, -1.38, 1.38, -1.41, 0.42, z, mix=0.2)
    bretterboden(b, -1.38, 1.38, 1.18, 1.36, z)
    for x0, x1 in ((-1.38, -1.18), (1.18, 1.38)):
        bretterboden(b, x0, x1, 0.42, 1.18, z, stoss=False)

    # ---- Schiffsheck ----
    cx, ya, l = -0.20, -0.98, 1.62
    W = np.array([0.36, 0.52, 0.605, 0.64, 0.635, 0.61, 0.575, 0.545, 0.525])

    def heck(s, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        w = np.interp(v, np.linspace(0, 1, 9), W) * (0.80 + 0.20 * np.clip(u / 0.55, 0, 1) ** 0.7)
        top = 1.32 + 0.30 * (1 - np.clip(u, 0, 1)) ** 1.7
        y = ya + l * u - 0.13 * v * np.clip(1 - u, 0, 1) ** 3
        return np.stack([cx + s * w, y, 0.13 + v * (top - 0.13)], -1)

    def loch(s, u, v):
        if s > 0 and 0.42 < u < 0.60 and 0.24 < v < 0.50:
            return True
        if s < 0 and 0.62 < u < 0.86 and 0.55 < v < 0.72:
            return True
        return v > 0.92 and (0.30 < u < 0.46 if s > 0 else 0.55 < u < 0.75)
    b.rumpf(heck, 13, 11, dick=0.016, v=(0.0, 1.0), loch=loch, klinker=0.10, innen=0.35, zack=0.03, bild=(0, 2, 0, 2, 0, 3, 3, 1, 2, 0, 2, 1, 0))
    for u in np.linspace(0.06, 0.94, 9):
        b.spant(heck, u, 0.05, 0.97 if b.r.random() < 0.7 else 0.88, 0.020, 0.018, 6, farbe=0.7)
    for s in (-1, 1):      # Barghölzer und Reling, Notflicken über dem Leck
        for v0, r in ((0.40, 0.022), (0.62, 0.017)):
            U = np.linspace(0.0, 0.97, 12)
            b.rohr(heck(s, U, np.full(12, v0)) + np.array([s * 0.014, 0, 0]), r, 'planken', 6, teile=11, v=(0.02, 0.22), farbe=0.72)
        for u0, u1 in (((0.0, 0.29), (0.47, 0.98)) if s > 0 else ((0.0, 0.54), (0.76, 0.98))):
            U = np.linspace(u0, u1, 6)
            b.rohr(heck(s, U, np.full(6, 1.0)) + np.array([0, 0, 0.012]), 0.021, 'stamm', 6, teile=5, farbe=0.8)
    for i, (u0, u1, v0, v1) in enumerate(((0.38, 0.66, 0.28, 0.35), (0.40, 0.63, 0.44, 0.38))):
        p, q = heck(1, np.array([u0, u1]), np.array([v0, v1])) + np.array([0.030, 0, 0])
        b.planke(p, q, 0.085, 0.016, (1, 0, 0.1), 'bohlen', 0.95, n=2, schief=0.6)
    p, q = heck(-1, np.array([0.58, 0.90]), np.array([0.60, 0.67])) + np.array([-0.030, 0, 0])
    b.planke(p, q, 0.09, 0.016, (-1, 0, 0.1), 'bohlen', 0.9, n=2, schief=0.6)
    # Spiegel (Rückwand des Schiffs, zur See)
    n = 13
    for k in range(n):
        v0, v1 = k / n, (k + 1) / n
        if 0.42 < (v0 + v1) / 2 < 0.70:
            continue
        L, R_ = heck(-1, 0.0, (v0 + v1) / 2), heck(1, 0.0, (v0 + v1) / 2)
        hh = heck(1, 0.0, v1)[2] - heck(1, 0.0, v0)[2]
        nr = einheit(np.array([0, -1.0, -0.10]))
        b.planke(L + (0.005, -0.004, 0), R_ + (-0.005, -0.004, 0), hh * 0.97, 0.02, nr, 'planken', b.r.uniform(0.8, 1.0), n=2, schief=0.0, v=(0.25 * (k % 4) + 0.012, 0.25 * (k % 4) + 0.238))
    b.tafel(heck(-1, 0.02, 0.0), heck(1, 0.02, 0.0), heck(1, 0.02, 0.98), heck(-1, 0.02, 0.98), 'bohlen', (0, 1.2), (0.0, 1.0), 0.75)
    # Galerie mit vier Bleiglasfenstern, darunter Konsolen, darüber Gesims und Namensbrett (abgeschabt)
    zg0, zg1, hg = 0.76, 1.12, 0.46
    yg = heck(1, 0.0, 0.42)[1] - 0.115
    ys = yg + 0.13
    for i in range(4):
        x = cx + (i - 1.5) * 0.215
        b.flicken('fenster', (x - 0.088, yg, zg0 + 0.05), (x + 0.088, yg, zg0 + 0.05), (x + 0.088, yg, zg1 - 0.03), (x - 0.088, yg, zg1 - 0.03), b.r.uniform(0.85, 1.0), ganz=0.85, versatz=b.r.uniform(0, 0.15))
        b.brett((x, yg - 0.008, zg0 + 0.05), (x, yg - 0.008, zg1 - 0.03), 0.010, 0.012, (0, -1, 0), 'bohlen', 0.55)
        b.brett((x - 0.09, yg - 0.008, (zg0 + zg1) / 2 + 0.03), (x + 0.09, yg - 0.008, (zg0 + zg1) / 2 + 0.03), 0.010, 0.012, (0, -1, 0), 'bohlen', 0.55)
    for i in range(5):
        x = cx + (i - 2) * 0.215
        b.brett((x, yg - 0.018, zg0), (x, yg - 0.018, zg1), 0.040, 0.05, (0, -1, 0), 'planken', 0.85, v=(0.27, 0.48))
        b.dreh((x, yg - 0.022, zg1 - 0.055), [(0, -0.022), (0.018, -0.014), (0.024, 0), (0.018, 0.014), (0, 0.022)], 'stamm', 7, 0.95, v=(0.3, 0.4, 0.5, 0.6, 0.7))
        b.rohr([(x, yg - 0.004, zg0 - 0.02), (x, yg + 0.03, zg0 - 0.10), (x, yg + 0.135, zg0 - 0.19)], [0.026, 0.022, 0.012], 'stamm', 6, teile=4, farbe=0.8)
    for zz, dd, br in ((zg0, 0.045, 0.045), (zg1, 0.055, 0.05)):
        b.planke((cx - hg - 0.03, yg + 0.05, zz + br / 2), (cx + hg + 0.03, yg + 0.05, zz + br / 2), 0.17, br, (0, 0, 1), 'planken', 0.85, n=2, schief=0.0, v=(0.77, 0.98))
    b.tafel((cx - 0.44, yg + 0.002, zg0 + 0.02), (cx + 0.44, yg + 0.002, zg0 + 0.02), (cx + 0.44, yg + 0.002, zg1), (cx - 0.44, yg + 0.002, zg1), 'planken', (0, 0.9), (0.02, 0.23), 0.5)
    for s in (-1, 1):
        x = cx + s * 0.44
        b.tafel((x, ys if s < 0 else yg, zg0), (x, yg if s < 0 else ys + 0.0, zg0), (x, yg if s < 0 else ys, zg1), (x, ys if s < 0 else yg, zg1), 'planken', (0, 0.14), (0.52, 0.73), 0.8)
    b.planke((cx - 0.40, yg + 0.028, zg1 + 0.12), (cx + 0.40, yg + 0.020, zg1 + 0.115), 0.095, 0.022, (0, -1, -0.12), 'planken', 1.0, n=2, schief=0.1, v=(0.262, 0.488))
    # Heckbord: geschwungener Abschluss mit Laterne
    X = np.linspace(-1, 1, 9)
    top = heck(1, 0.0, 1.0)
    wo = top[0] - cx
    b.rohr(np.stack([cx + X * (wo + 0.02), np.full(9, top[1] - 0.012), top[2] + 0.015 + 0.10 * (1 - X ** 2) ** 1.2], -1), 0.024, 'stamm', 7, teile=12, farbe=0.85)
    P = np.stack([np.stack([cx + X * wo, np.full(9, top[1] + 0.002), np.full(9, top[2] - 0.03)], -1), np.stack([cx + X * wo, np.full(9, top[1] - 0.004), top[2] + 0.015 + 0.10 * (1 - X ** 2) ** 1.2], -1)])
    b.gitter(P, (X * wo + 1)[None], np.array([0.27, 0.48])[:, None], 'planken', 0.9, normal=(0, -1, 0))
    b.rohr([(cx, top[1], top[2] + 0.10), (cx, top[1] - 0.05, top[2] + 0.17), (cx, top[1] - 0.12, top[2] + 0.185)], 0.008, 'eisen', 5, teile=4)
    b.seil([(cx, top[1] - 0.12, top[2] + 0.185), (cx, top[1] - 0.12, top[2] + 0.162)], 0.003, 1)
    b.laterne((cx, top[1] - 0.12, top[2] + 0.045), 1.55)
    # Ruder, halb aus den Angeln
    with b.an((cx, ya - 0.045, 0.10), -14, (0, 3)):
        b.planke((0, -0.055, 0.02), (0, -0.075, 0.66), 0.055, 0.10, (0, -1, 0), 'planken', 0.75, n=1, schief=0.0)
        b.planke((0, -0.10, 0.02), (0, -0.085, 0.42), 0.045, 0.11, (0, -1, 0), 'planken', 0.8, n=1, schief=0.0)
        for zz in (0.14, 0.44):
            b.brett((-0.034, -0.05, zz), (0.034, -0.05, zz), 0.032, 0.16, (0, -1, 0), 'eisen', 0.9, v=(0.3, 0.6), u0=1.2)
    # Deck und Luke
    dz = lambda y: 1.15 + 0.10 * np.clip((0.2 - y) / 1.2, 0, 1) ** 1.5  # noqa: E731
    for i in range(10):
        x = -0.47 + (i + 0.5) * 0.94 / 10
        ye = 0.55
        yb = ya + 0.02 + (0.10 if abs(x) > 0.40 else 0)
        b.planke((cx + x, yb, dz(yb)), (cx + x, ye, dz(ye)), 0.090, 0.02, streifen='bohlen', farbe=b.r.uniform(0.75, 1.0), n=4, schief=0.0, mitte=(cx + x, -0.25, dz(-0.25)))
    b.kiste((cx + 0.20, -0.42, dz(-0.42)), 0.20, 0.20, 0.06, 4)
    b.rolle((cx - 0.26, -0.30, dz(-0.3)), 0.07, 2)
    b.fass((cx + 0.30, -0.10, dz(-0.1)), 0.062, 0.16)
    b.fass((cx - 0.30, 0.02, dz(0.0)), 0.062, 0.16, offen=True)
    with b.an((cx - 0.02, -0.62, dz(-0.62)), 0):     # Drehbasse auf der Heckreling
        b.kanone((0.0, -0.05, 0.0), 0, 0.72, seil=False)

    # ---- Mast mit Ausguck, Rah, Wanten ----
    mx, my = cx, 0.10
    b.rohr([(mx, my, 1.05), (mx + 0.006, my, 2.0), (mx + 0.015, my + 0.02, 3.08)], [0.047, 0.040, 0.020], 'stamm', 10, teile=8, farbe=0.92, unruhe=0.02)
    for zz in (1.45, 1.80, 2.66):
        b.wicklung((mx + 0.004, my, zz), (mx + 0.004, my, zz + 0.05), 0.046 if zz < 2.5 else 0.034, 9, 0.85)
    b.kugel((mx + 0.015, my + 0.02, 3.09), 0.030)
    zk = 2.28
    for a in np.arange(6) * np.pi / 3:
        b.rohr([(mx + np.cos(a) * 0.05, my + np.sin(a) * 0.05, zk - 0.11), (mx + np.cos(a) * 0.17, my + np.sin(a) * 0.17, zk)], 0.011, 'stamm', 5, farbe=0.8)
    w = np.linspace(0, 2 * np.pi, 17)
    K = np.stack([mx + np.cos(w) * 0.20, my + np.sin(w) * 0.20, np.full(17, zk + 0.012)], -1)
    M = K.copy(); M[:, 0], M[:, 1] = mx, my
    for dzz, nn in ((0, (0, 0, 1)), (-0.024, (0, 0, -1))):
        b.gitter(np.stack([M, K]) + (0, 0, dzz), np.stack([np.zeros(17), np.cos(w) * 0.2]) + 0.4, np.stack([np.full(17, 0.5), 0.5 + np.sin(w) * 0.4]), 'bohlen', 0.8, normal=nn)
    b.rohr(K - (0, 0, 0.012), 0.014, 'stamm', 5, teile=16, deckel=False, farbe=0.75)
    b.dreh((mx, my, zk), [(0.155, 0.01), (0.172, 0.07), (0.178, 0.14), (0.174, 0.20)], 'fass', 16, 0.85, u_teile=0.05, v=(0, 0.33, 0.66, 1.0))
    b.dreh((mx, my, zk), [(0.166, 0.20), (0.150, 0.01)], 'fass', 16, 0.45, u_teile=0.05, v=(0, 1))
    b.dreh((mx, my, zk), [(0.174, 0.20), (0.166, 0.204)], 'bohlen', 16, 0.8, v=(0.05, 0.1))
    for q in (0.045, 0.165):
        R = np.interp(q, (0.01, 0.07, 0.14, 0.20), (0.155, 0.172, 0.178, 0.174)) + 0.004
        b.dreh((mx, my, zk), [(R - 0.003, q - 0.012), (R, q - 0.010), (R, q + 0.010), (R - 0.003, q + 0.012)], 'eisen', 16, 0.9, v=(0.3, 0.35, 0.55, 0.6))
    ra, rc = np.array([mx - 0.74, my - 0.055, 2.02]), np.array([mx + 0.72, my - 0.055, 1.90])
    b.rohr([ra, (ra + rc) / 2 + (0, 0, 0.012), rc], [0.015, 0.028, 0.014], 'stamm', 7, teile=6, farbe=0.9)
    b.wicklung(((ra + rc) / 2) + (-0.03, 0.02, 0.0), ((ra + rc) / 2) + (0.03, 0.02, 0.0), 0.052, 8, 0.85)
    segelrolle(b, ra + (rc - ra) * 0.04 - (0, 0.012, 0.0), ra + (rc - ra) * 0.60 - (0, 0.012, 0.0), 0.050, 14, 5, 0.012)
    # loses Ende des Segels hängt zerfetzt herab
    m, k = 6, 9
    s_, t_ = np.meshgrid(np.linspace(0, 1, k), np.linspace(1, 0, m))
    P = (ra + (rc - ra) * 0.58)[None, None] + (rc - ra) * 0.38 * s_[..., None]
    P = P + np.stack([0.03 * np.sin(s_ * 9) * t_, 0.05 * np.sin(s_ * 7 + 1.0) * t_ - 0.02 + 0.05 * t_ ** 2, -t_ * (0.50 - 0.16 * s_) - 0.02], -1)
    b.tuch(P, farbe=0.95)
    for s in (-1, 1):
        fuss = [heck(s, u, 1.0) + np.array([s * 0.015, 0, 0.0]) for u in (0.55, 0.67, 0.79)]
        kopf = np.array([mx + s * 0.03, my, zk - 0.10])
        for p in fuss:
            b.rohr([p, kopf], 0.0055, 'seil', 4, v=(0, 0.2), farbe=0.62, deckel=False)
            b.dreh(p + (0, 0, 0.01), [(0, -0.02), (0.014, -0.012), (0.016, 0), (0.014, 0.012), (0, 0.02)], 'stamm', 6, 0.6, v=(0.3, 0.4, 0.5, 0.6, 0.7))
        for i in range(1, 11):
            q = i / 11.8
            a, c = fuss[0] + (kopf - fuss[0]) * q, fuss[2] + (kopf - fuss[2]) * q
            b.seil([a, (a + c) / 2 - (0, 0, 0.007), c], 0.0035, 2, 0.6, 3)
        b.seil([ra if s < 0 else rc, ((ra if s < 0 else rc) + np.array([mx, my, 2.72])) / 2 - (0, 0, 0.02), (mx, my, 2.72)], 0.004, 5, 0.62, 3)
    b.seil([(mx, my - 0.02, 2.70), (mx + 0.05, -0.5, 2.10), (cx + 0.02, top[1], top[2] + 0.11)], 0.0055, 9, 0.62)
    b.seil([(mx, my + 0.02, 2.70), (mx + 0.03, 0.5, 2.10), (-0.05, 0.82, 1.66)], 0.0055, 7, 0.62)

    # ---- Haus aus Treibholz ----
    hx, h0, h1, first, zf = 1.20, 0.42, 1.18, 0.80, 1.70
    ow = zf - 0.80 * (first - h0) / 0.56 - 0.035
    giebel = lambda q: ow + (zf - 0.045 - ow) * (1 - abs(q - (h1 - h0) / 2) / ((h1 - h0) / 2))  # noqa: E731
    b.wand((-hx, h0), (hx, h0), z, ow, mix=0.35, loch=[(0.13, 0.36, 0.52, 0.76), (1.88, 2.15, z, 0.70)])
    b.wand((hx, h1), (-hx, h1), z, ow, mix=0.30, loch=[(0.40, 0.66, 0.50, 0.74), (1.55, 1.81, 0.50, 0.74)])
    b.wand((hx, h0), (hx, h1), z, giebel, mix=0.35, loch=[(0.28, 0.48, 0.95, 1.17)])
    b.wand((-hx, h1), (-hx, h0), z, giebel, mix=0.35)
    for x in (-hx, hx):
        for y in (h0, h1):
            pfahl(b, x, y, z - 0.03, ow + 0.02, 0.040)
    for x in (-0.55, 0.05, 0.60):
        pfahl(b, x, h1 + 0.015, z - 0.03, ow, 0.028)
    for y in (h0 - 0.01, h1 + 0.01):
        balken(b, (-hx - 0.10, y, ow + 0.02), (hx + 0.10, y, ow + 0.02), 0.032)
    balken(b, (-hx - 0.14, first, zf - 0.06), (hx + 0.14, first, zf - 0.05), 0.034)
    fenster(b, (-hx + 0.245, h0 - 0.028, 0.64), (0, -1, 0), 0.20, 0.21)
    fenster(b, (hx - 0.53, h1 + 0.028, 0.62), (0, 1, 0), 0.22, 0.21, laden=True)
    fenster(b, (hx - 1.68, h1 + 0.028, 0.62), (0, 1, 0), 0.22, 0.21, laden=True)
    fenster(b, (hx + 0.028, h0 + 0.38, 1.06), (1, 0, 0), 0.17, 0.19)
    tuer(b, (-hx + 2.015, h0 - 0.022, z), (0, -1, 0), 0.24, 0.52, offen=True)
    sack = lambda s: -0.045 * np.sin(np.pi * s) + 0.012 * np.sin(s * 9)  # noqa: E731
    vorn = lambda s, t: np.stack([-1.36 + 2.72 * s, first - 0.56 * t, zf + sack(s) - 0.80 * t + 0.03 * np.sin(np.pi * np.clip(t, 0, 1)) * -1], -1)  # noqa: E731
    hint = lambda s, t: np.stack([-1.36 + 2.72 * s, first + 0.58 * t, zf + sack(s) - 0.82 * t - 0.03 * np.sin(np.pi * np.clip(t, 0, 1))], -1)  # noqa: E731
    b.schindeln(vorn, 6, 27, fehlt=0.02)
    b.schindeln(hint, 6, 27, fehlt=0.04)
    for i in range(9):      # Firstbretter, darauf Knüppel mit Seil
        s0, s1 = i / 9, (i + 1.08) / 9
        for sg in (-1, 1):
            p, q = vorn(np.array([s0, min(s1, 1)]), np.array([0.0, 0.0])) + (0, 0, 0.045)
            b.planke(p + (0, sg * 0.040, -0.012), q + (0, sg * 0.040, -0.008), 0.095, 0.014, (0, sg * 0.85, 0.6), farbe=b.r.uniform(0.7, 1.0), n=1)
    # Dachflicken aus Segeltuch, mit Latten und Steinen beschwert
    for f, s0, s1, t0, t1 in ((hint, 0.16, 0.44, 0.10, 0.78), (vorn, 0.74, 0.96, 0.18, 0.70)):
        s_, t_ = np.meshgrid(np.linspace(s0, s1, 8), np.linspace(t1, t0, 6))
        P = f(s_ + 0.004 * np.sin(t_ * 20), t_)
        N = np.array([0, -0.8 if f is vorn else 0.8, 0.57])
        P = P + N * (0.050 + 0.008 * np.sin(s_ * 60 + t_ * 13) + 0.006 * np.sin(t_ * 31))[..., None]
        b.tuch(P, farbe=0.92)
        for t in (t0 + 0.07, (t0 + t1) / 2, t1 - 0.12):
            p, q = f(np.array([s0 - 0.03, s1 + 0.03]), np.array([t, t + 0.02])) + N * 0.068
            b.planke(p, q, 0.040, 0.016, N, farbe=b.r.uniform(0.7, 0.95), n=2, krumm=0.004)
        for s, t in ((s0 + 0.04, t0 + 0.16), (s1 - 0.05, (t0 + t1) / 2 + 0.09)):
            p = f(np.array(s), np.array(t)) + N * 0.075
            steine(b, [(p[0], p[1])], 0.045, p[2] - 0.010, 0.8)
    for x in (-1.36, 1.36):      # Ortbretter
        s = 0.0 if x < 0 else 1.0
        for f in (vorn, hint):
            p, q = f(np.array([s, s]), np.array([0.0, 1.03])) + (np.sign(x) * 0.012, 0, 0.020)
            b.planke(p, q, 0.085, 0.020, (np.sign(x), 0, 0), 'planken', 0.85, n=2, schief=0.3)
    rauchfang(b, -hx - 0.085, 0.80, 0.05, 2.02, 0.125)
    # Vordach vor der Tür: Segel auf Stangen
    pf = [(0.52, -0.16), (1.30, -0.12)]
    for x, y in pf:
        pfahl(b, x, y, z - 0.03, 0.86 if x < 1 else 0.90, 0.022, tau=True, neig=(0.0, -0.02))
    balken(b, (0.44, -0.18, 0.86), (1.36, -0.14, 0.90), 0.016)
    s_, t_ = np.meshgrid(np.linspace(0, 1, 9), np.linspace(1, 0, 7))
    X_ = 0.46 + 0.90 * s_
    P = np.stack([X_, 0.30 - 0.54 * t_, 0.985 - 0.11 * t_ + 0.04 * s_ * t_ - 0.075 * np.sin(np.pi * t_) * (0.6 + 0.4 * np.sin(np.pi * s_)) - 0.10 * np.clip((t_ - 0.88) / 0.12, 0, 1) - 0.012 * np.sin(s_ * 19) * t_], -1)
    b.tuch(P, farbe=0.96)
    b.laterne((0.66, 0.30, 0.66), 1.0); b.seil([(0.66, 0.30, 0.735), (0.66, 0.31, 0.95)], 0.003, 1)
    # ---- Schanze an der Seeseite: zwei Kanonen zwischen Planken ----
    for x0, x1 in ((-1.38, -1.18), (-0.94, -0.62), (0.20, 0.36), (0.98, 1.38)):
        for x in (x0 + 0.02, x1 - 0.02):
            pfahl(b, x, -1.345, z - 0.05, z + b.r.uniform(0.24, 0.32), 0.022)
        for i in range(3):
            b.planke((x0 - b.r.uniform(0.0, 0.03), -1.375, z + 0.045 + i * 0.078), (x1 + b.r.uniform(0.0, 0.03), -1.375, z + 0.045 + i * 0.078 + b.r.normal(0, 0.005)), 0.074, 0.018, (0, -1, 0), 'planken' if b.r.random() < 0.6 else 'bohlen', b.r.uniform(0.8, 1.0), n=1, schief=0.4)
    b.kanone((-1.06, -1.13, z), 2)
    b.kanone((0.84, -1.13, z), -4)
    b.kugeln((-1.24, -0.86, z), 3, 0.025)
    b.kugeln((1.08, -0.98, z), 3, 0.025)
    # ---- Kram auf der Plattform ----
    b.fass((1.22, -0.62, z), 0.085, 0.23)
    b.fass((1.05, -0.56, z), 0.080, 0.21, offen=True)
    b.fass((1.17, -0.43, z), 0.082, 0.22)
    b.fass((1.06, -0.76, z), 0.075, 0.20, liegt=35)
    b.kiste((0.70, -0.62, z), 0.24, 0.17, 0.15, 12)
    b.kiste((0.72, -0.61, z + 0.172), 0.17, 0.14, 0.10, -14, offen=True, inhalt='flaschen')
    b.kiste((0.62, -0.38, z), 0.20, 0.15, 0.12, 78, offen=True, inhalt='gold')
    b.rolle((0.50, -1.10, z), 0.085, 3)
    b.fass((1.27, 0.24, z), 0.075, 0.20)
    b.kiste((-1.20, 0.18, z), 0.19, 0.24, 0.15, 5)
    b.kiste((-1.19, 0.17, z + 0.172), 0.14, 0.15, 0.10, 24)
    b.fass((-1.21, -0.08, z), 0.078, 0.21)
    b.fass((-1.24, -0.52, z), 0.078, 0.21, liegt=88)
    b.fass((-1.05, 0.02, z), 0.070, 0.19)
    anker(b, (0.53, 0.02, z + 0.02), 90, (-13, 0), 1.05)
    # Netz und Tang über der Backbordseite
    U, V = np.meshgrid(np.linspace(0.22, 0.60, 9), np.linspace(0.22, 1.0, 7))
    netzbahn(b, heck(-1, U, V) + np.array([-1.0, 0, 0]) * (0.030 + 0.018 * np.sin(U * 40 + V * 6) * (1 - V))[..., None])
    for x in (-1.2, -0.5, 0.35, 1.05):
        b.flicken('tang', (x - 0.13, -1.425, -0.16), (x + 0.13, -1.425, -0.16), (x + 0.13, -1.412, 0.09), (x - 0.13, -1.412, 0.09), 0.9, ganz=0.5, versatz=b.r.uniform(0, 0.5))
    holzstapel(b, 0.62, 1.275, 0.62, 0, 2, 0.034)
    b.fass((-0.05, 1.27, z), 0.072, 0.20)
    return b


# ---------- Wachturm ----------
def turm():
    b = NestBau(72)
    zp = 1.18
    e = 0.43
    k = 0.27
    ecken = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    top = 1.92
    B_ = lambda i, z: np.array([ecken[i][0] * (e + (k - e) * z / zp), ecken[i][1] * (e + (k - e) * z / zp), z])  # noqa: E731
    for i in range(4):
        a, c = B_(i, -0.6), B_(i, zp)        # reicht tief, falls der Boden zum Wasser hin abfällt
        b.rohr([a, (a + c) / 2 + b.r.normal(0, 0.012, 3) * (1, 1, 0), c + (0, 0, 0.02)], [0.050, 0.043, 0.036], 'stamm', 9, teile=5, unruhe=0.05, farbe=b.r.uniform(0.78, 1.0))
    for i in range(4):       # Riegel und Streben je Seite
        j = (i + 1) % 4
        for zz in (0.50, 1.02):
            p, q = B_(i, zz), B_(j, zz)
            d = einheit(q - p)
            balken(b, p - d * 0.07, q + d * 0.07, 0.024, seiten=6)
            for r_ in (p, q):
                knoten(b, r_, (0, 0, 1), 0.056)
        lo, hi = (0.06, 0.94) if i % 2 else (0.94, 0.06)
        n = einheit(np.array([ecken[i][0] + ecken[j][0], ecken[i][1] + ecken[j][1], 0.0]))
        balken(b, B_(i, lo) + n * 0.045, B_(j, hi) + n * 0.045, 0.020, seiten=6)
    for x in (-0.24, 0.0, 0.24):
        balken(b, (x, -0.44, zp - 0.012), (x, 0.44, zp - 0.012), 0.028)
    bretterboden(b, -0.42, 0.42, -0.42, 0.42, zp + 0.04, 0.095, stoss=False, mix=0.2)
    # Pfosten und Brustwehr aus Planken; vorn eine Scharte für die Kanone, hinten die Luke mit der Leiter
    for i, (sx, sy) in enumerate(ecken):
        pfahl(b, sx * 0.38, sy * 0.38, zp - 0.05, top + (0.10 if sy < 0 else -0.06), 0.027, tau=True)
    zb = zp + 0.04
    seiten_ = [((-0.38, -0.41), (-0.10, -0.41), (0, -1, 0)), ((0.10, -0.41), (0.38, -0.41), (0, -1, 0)), ((0.41, -0.38), (0.41, 0.38), (1, 0, 0)),
               ((0.38, 0.41), (0.12, 0.41), (0, 1, 0)), ((-0.12, 0.41), (-0.38, 0.41), (0, 1, 0)), ((-0.41, 0.38), (-0.41, -0.38), (-1, 0, 0))]
    for a, c, n in seiten_:
        a, c = np.array([*a, 0.0]), np.array([*c, 0.0])
        d = einheit(c - a)
        for q in range(4):
            b.planke(a - d * b.r.uniform(0.01, 0.05) + (0, 0, zb + 0.035 + q * 0.072), c + d * b.r.uniform(0.01, 0.05) + (0, 0, zb + 0.035 + q * 0.072 + b.r.normal(0, 0.006)), 0.068, 0.018, n,
                     'planken' if b.r.random() < 0.65 else 'bohlen', b.r.uniform(0.8, 1.0), n=1, schief=0.5)
        for q in (0.25, 0.75):
            p = a + (c - a) * q - np.asarray(n) * 0.012
            b.planke(p + (0, 0, zb - 0.06), p + (0, 0, zb + b.r.uniform(0.30, 0.37)), 0.05, 0.02, n, 'bohlen', 0.75, n=1, schief=0.3)
    b.kanone((0, -0.17, zb), 0, 0.92, 2)
    b.kiste((0.26, 0.22, zb), 0.16, 0.13, 0.09, 8, offen=True, inhalt='kugeln')
    b.fass((-0.27, 0.20, zb), 0.058, 0.15)
    # Dach: Schindeln, eine Ecke mit Segeltuch geflickt
    dach2 = lambda s, t: np.stack([-0.54 + 1.08 * s, -0.55 + 1.10 * t, top + 0.150 - 0.20 * t - 0.025 * np.sin(np.pi * s)], -1)  # noqa: E731
    for s in (0.04, 0.35, 0.65, 0.96):
        p, q = dach2(np.array([s, s]), np.array([0.0, 1.0])) - (0, 0, 0.022)
        balken(b, p, q, 0.017, seiten=6)
    for y in (-0.38, 0.38):
        balken(b, (-0.50, y, dach2(np.array(0.5), np.array((y + 0.55) / 1.1))[2] - 0.05), (0.50, y, dach2(np.array(0.5), np.array((y + 0.55) / 1.1))[2] - 0.05), 0.022)
    b.schindeln(dach2, 6, 11, dick=0.013, fehlt=0.05, wild=1.3)
    s_, t_ = np.meshgrid(np.linspace(0.55, 1.02, 7), np.linspace(1.06, 0.45, 6))
    P = dach2(s_, t_) + np.stack([0 * s_, 0 * s_, 0.045 + 0.007 * np.sin(s_ * 40 + t_ * 9) - 0.10 * np.clip(t_ - 1.0, 0, 1)], -1)
    b.tuch(P, farbe=0.92)
    for t in (0.55, 0.88):
        p, q = dach2(np.array([0.52, 1.03]), np.array([t, t + 0.02])) + (0, 0, 0.066)
        b.planke(p, q, 0.036, 0.014, farbe=0.8, n=2)
    # Leiter hinten, Laterne, Fahnenstange
    leiter(b, (0.0, 0.76, -0.02), (0.0, 0.47, zp + 0.16), 0.19, 10)
    b.rohr([(0.38, -0.40, 1.78), (0.40, -0.52, 1.83)], 0.007, 'eisen', 5)
    b.laterne((0.40, -0.52, 1.70), 1.15); b.seil([(0.40, -0.52, 1.785), (0.40, -0.52, 1.83)], 0.003, 1)
    b.rohr([(-0.38, -0.34, zp + 0.1), (-0.385, -0.34, 2.60)], [0.019, 0.011], 'stamm', 7, teile=4)
    for zz in (1.45, 1.86):
        b.wicklung((-0.382, -0.358, zz), (-0.382, -0.358, zz + 0.045), 0.044, 8, 0.85)
    b.kugel((-0.385, -0.34, 2.605), 0.018)
    # am Fuß: Kisten, Fass, Tau; Netz an einer Seite
    b.fass((-0.22, 0.10, -0.01), 0.080, 0.215)
    b.fass((0.20, 0.06, -0.01), 0.075, 0.20, liegt=20)
    b.kiste((0.0, 0.26, -0.01), 0.22, 0.17, 0.14, 12)
    b.rolle((0.52, 0.30, 0), 0.07, 2)
    s_, t_ = np.meshgrid(np.linspace(0, 1, 8), np.linspace(0, 1, 6))
    A, C = B_(3, 0.98), B_(0, 0.98)
    P = A + (C - A) * (0.05 + 0.75 * s_[..., None]) + np.stack([-0.045 - 0.12 * (1 - t_) - 0.02 * np.sin(s_ * 17), 0 * s_, -(1 - t_) * (0.62 - 0.22 * s_)], -1)
    netzbahn(b, P)
    return b


# ---------- Hütte A: Bretterhütte mit Segel-Vordach ----------
def huette_a():
    b = NestBau(73)
    z, w, y0, y1 = 0.075, 0.56, -0.18, 0.72
    for x in (-w, w):
        for y in (y0 - 0.02, (y0 + y1) / 2, y1):
            pfahl(b, x, y, -0.35, z + 0.02, 0.040, farbe=0.7)
    bretterboden(b, -w - 0.06, w + 0.06, -0.74, y0 + 0.04, z, stoss=False)
    for x in (-w + 0.02, w - 0.02):
        pfahl(b, x, -0.70, -0.35, z - 0.02, 0.036, farbe=0.7)
    balken(b, (-w - 0.05, -0.70, z - 0.05), (w + 0.05, -0.70, z - 0.05), 0.026, 0.75)
    b.brett((-0.16, -0.83, 0.035), (0.16, -0.83, 0.035), 0.13, 0.05, farbe=0.8)
    oben, zf = 0.66, 1.12
    gi = lambda q: oben + (zf - oben) * (1 - abs(q - w) / w) - 0.02  # noqa: E731
    b.wand((-w, y0), (w, y0), z, gi, mix=0.3, loch=[(0.30, 0.56, z, 0.56), (0.78, 0.96, 0.36, 0.54)])
    b.wand((w, y1), (-w, y1), z, gi, mix=0.25)
    b.wand((w, y0), (w, y1), z, oben, mix=0.35, loch=[(0.36, 0.56, 0.34, 0.52)])
    b.wand((-w, y1), (-w, y0), z, oben, mix=0.35)
    for x in (-w, w):
        for y in (y0, y1):
            pfahl(b, x * 1.01, y, z - 0.02, oben + 0.02, 0.034, tau=True)
    tuer(b, (-w + 0.43, y0 - 0.022, z), (0, -1, 0), 0.23, 0.46)
    fenster(b, (-w + 0.87, y0 - 0.028, 0.45), (0, -1, 0), 0.155, 0.155)
    fenster(b, (w + 0.028, y0 + 0.46, 0.43), (1, 0, 0), 0.17, 0.155, laden=True)
    sack = lambda s: -0.035 * np.sin(np.pi * s)  # noqa: E731
    re = lambda s, t: np.stack([0.72 * t * 1.0 + 0 * s, -0.34 + 1.22 * s, zf + 0.05 + sack(s) - 0.57 * t - 0.02 * np.sin(np.pi * np.clip(t, 0, 1))], -1)  # noqa: E731
    li = lambda s, t: re(s, t) * (-1, 1, 1)  # noqa: E731
    b.schindeln(re, 6, 14, fehlt=0.04, wild=1.2)
    b.schindeln(li, 6, 14, fehlt=0.02, wild=1.2)
    for i in range(4):
        for sg in (-1, 1):
            p, q = re(np.array([i / 4, min(1, (i + 1.1) / 4)]), np.array([0.0, 0.0])) + (sg * 0.038, 0, 0.030)
            b.planke(p, q, 0.09, 0.013, (sg * 0.7, 0, 0.7), farbe=b.r.uniform(0.75, 1.0), n=1)
    for f in (re, li):
        p, q = f(np.array([0.0, 0.0]), np.array([0.0, 1.02])) + (0, -0.014, 0.018)
        b.planke(p, q, 0.075, 0.018, (0, -1, 0), 'planken', 0.85, n=2, schief=0.3)
        p, q = f(np.array([1.0, 1.0]), np.array([0.0, 1.02])) + (0, 0.014, 0.018)
        b.planke(p, q, 0.075, 0.018, (0, 1, 0), 'planken', 0.85, n=2, schief=0.3)
    # Flicken aus Schiffsplanken quer übers Dach
    for i in range(4):
        p, q = re(np.array([0.30 + b.r.normal(0, 0.01), 0.66 + b.r.normal(0, 0.02)]), np.array([0.32 + i * 0.115, 0.34 + i * 0.115])) + (0.03, 0, 0.040)
        b.planke(p, q, 0.075, 0.014, (0.62, 0, 0.78), 'planken', b.r.uniform(0.85, 1.0), n=2)
    # Vordach: Segel
    for x, h in ((-0.60, 0.60), (0.60, 0.66)):
        pfahl(b, x, -0.80, -0.10, h, 0.022, tau=True, neig=(0, -0.03))
        b.seil([(x, -0.83, h - 0.02), (x * 1.18, -1.00, 0.0)], 0.006, 1)
        pfahl(b, x * 1.18, -1.00, -0.05, 0.05, 0.014, seiten=5)
    balken(b, (-0.66, -0.83, 0.605), (0.66, -0.83, 0.665), 0.015)
    s_, t_ = np.meshgrid(np.linspace(0, 1, 9), np.linspace(1, 0, 7))
    P = np.stack([-0.62 + 1.24 * s_, -0.20 - 0.68 * t_, 0.80 - (0.17 - 0.05 * s_) * t_ - 0.07 * np.sin(np.pi * t_) * (0.55 + 0.45 * np.sin(np.pi * s_)) - 0.14 * np.clip((t_ - 0.92) / 0.08, 0, 1) - 0.010 * np.sin(s_ * 23) * t_], -1)
    b.tuch(P, farbe=0.95)
    # Ofenrohr
    b.rohr([(-0.30, 0.40, 0.75), (-0.30, 0.40, 1.24), (-0.30, 0.40, 1.34)], 0.032, 'eisen', 8, teile=2, um_u=1.1, farbe=0.8)
    b.dreh((-0.30, 0.40, 1.36), [(0.058, 0.0), (0.0, 0.045)], 'eisen', 8, 0.8, v=(0.3, 0.7))
    for a in (0.5, 2.6, 4.7):
        b.rohr([(-0.30 + np.cos(a) * 0.03, 0.40 + np.sin(a) * 0.03, 1.32), (-0.30 + np.cos(a) * 0.045, 0.40 + np.sin(a) * 0.045, 1.37)], 0.004, 'eisen', 3)
    # Hausrat
    b.fass((0.46, -0.36, z), 0.075, 0.20)
    b.kiste((0.42, -0.58, z), 0.18, 0.15, 0.11, 20)
    b.flasche((0.40, -0.56, z + 0.13)); b.flasche((0.46, -0.60, z + 0.13), 0.9)
    b.planke((-0.52, -0.32, z + 0.13), (-0.52, -0.66, z + 0.13), 0.11, 0.02, farbe=0.9)
    for y in (-0.38, -0.60):
        b.brett((-0.52, y, z + 0.11), (-0.52, y, z), 0.09, 0.02, (0, 1, 0), farbe=0.75)
    b.laterne((-0.52, -0.50, z + 0.13), 1.0)
    holzstapel(b, -0.72, 0.30, 0.50, 90)
    b.fass((0.73, 0.56, 0), 0.085, 0.23)
    b.fass((0.76, 0.36, 0), 0.075, 0.20, offen=True)
    return b


# ---------- Hütte B: umgedrehtes Boot ----------
def huette_b():
    b = NestBau(74)
    zk, z = 0.94, 0.05
    f = rumpfform(1.70, 1.30, 0.50, bug=0.8, heck=0.80, sprung=0.20, faul=0.50, steven=0.10)
    ob = lambda x, u=0.03: zk - np.interp(np.clip(abs(x), 0, 9), f(1, np.full(40, u), np.linspace(0, 1, 40))[:, 1], f(1, np.full(40, u), np.linspace(0, 1, 40))[:, 2])  # noqa: E731
    with b.an((0, 0.0, zk), 90, (180, 0)):
        def loch(s, u, v):
            return s > 0 and 0.50 < u < 0.62 and 0.55 < v < 0.75
        b.rumpf(f, 9, 14, 0.015, loch=loch, klinker=0.22, innen=0.55, zack=0.02, bild=(0, 2, 0, 3, 3, 2, 1, 1, 0))
        for u in np.linspace(0.06, 0.90, 8):
            b.spant(f, u, 0.02, 1.0, 0.017, 0.016, 7, farbe=0.75)
        U = np.linspace(0, 1, 15)
        K = f(1, U, np.zeros(15)) * (1, 0, 1)
        b.rohr(K - (0, 0, 0.012), 0.026, 'planken', 6, teile=14, v=(0.02, 0.22), farbe=0.75)      # Kiel (jetzt First)
        V = np.linspace(0, 1.03, 7)
        b.rohr(f(1, np.full(7, 1.0), V) * (1, 0, 1) + (0.012, 0, 0), 0.026, 'planken', 6, teile=6, v=(0.02, 0.22), farbe=0.7)
        for s in (-1, 1):
            b.rohr(f(s, U, np.full(15, 1.0)) + (0, s * 0.014, 0), 0.019, 'stamm', 6, teile=14, farbe=0.85)
    # Flicken auf dem Leck
    s_, t_ = np.meshgrid(np.linspace(0.46, 0.68, 6), np.linspace(0.44, 0.86, 5))
    # (Seite +y des Boots liegt nach dem Umdrehen und Drehen bei +x)
    F = f(1, s_, t_)
    P = np.stack([F[..., 1], F[..., 0], zk - F[..., 2]], -1) + np.stack([0.030 + 0.004 * np.sin(s_ * 50), 0 * s_, 0.014 + 0 * s_], -1)
    b.tuch(P[::-1], farbe=0.88)
    # Wände: niedrige Bretter rundum unter der Bordkante, auf Steinen
    r = 0.90
    U = np.linspace(0.02, 0.93, 8)
    kante = {s: f(s, U, np.ones(8)) for s in (-1, 1)}
    for s in (-1, 1):
        q = np.stack([kante[s][:, 1] * r, kante[s][:, 0]], -1)
        h = zk - kante[s][:, 2] + 0.02
        for i in range(7):
            a, c, ha, hc = q[i], q[i + 1], h[i], h[i + 1]
            L = np.linalg.norm(c - a)
            if s > 0:
                b.wand(a, c, z - 0.03, lambda t, ha=ha, hc=hc, L=L: ha + (hc - ha) * t / L, 0.085, 0.018, mix=0.3)
            else:
                b.wand(c, a, z - 0.03, lambda t, ha=ha, hc=hc, L=L: hc + (ha - hc) * t / L, 0.085, 0.018, mix=0.3)
            if i % 2 == 0:
                pfahl(b, a[0] * 1.045, a[1], -0.30, ha + 0.02, 0.030, tau=False)
        steine(b, [(p[0] * 1.03, p[1]) for p in np.stack([np.interp(np.linspace(0, 7, 12), range(8), q[:, 0]), np.interp(np.linspace(0, 7, 12), range(8), q[:, 1])], -1)], 0.050, 0.0, 0.8, 6)
    e = np.stack([kante[-1][-1, [1, 0]] * (r, 1), kante[1][-1, [1, 0]] * (r, 1)])
    b.wand(e[1], e[0], z - 0.03, zk - kante[1][-1, 2] + 0.06, 0.085, 0.018, mix=0.3)
    # Stirnwand mit Tür
    yv = f(1, np.array(0.05), np.array(1.0))[0]
    bw = f(1, np.array(0.05), np.array(1.0))[1] * r
    b.wand((-bw, yv), (bw, yv), z - 0.03, lambda q: ob(q - bw, 0.05) - 0.015, 0.09, 0.018, mix=0.4, loch=[(bw - 0.13, bw + 0.13, z - 0.03, 0.53), (bw + 0.27, bw + 0.43, 0.24, 0.40)])
    tuer(b, (0, yv - 0.02, z - 0.02), (0, -1, 0), 0.24, 0.49, offen=True)
    fenster(b, (0.35, yv - 0.026, 0.32), (0, -1, 0), 0.14, 0.14)
    b.brett((-0.20, yv - 0.11, 0.045), (0.20, yv - 0.11, 0.045), 0.16, 0.05, farbe=0.8)
    # Ofenrohr, Netz über dem Rücken, Riemen (Ruder) angelehnt
    b.rohr([(-0.22, 0.32, 0.70), (-0.22, 0.32, 1.06), (-0.17, 0.32, 1.13), (-0.10, 0.32, 1.15)], 0.030, 'eisen', 8, teile=6, um_u=1.1, farbe=0.8)
    s_, t_ = np.meshgrid(np.linspace(0.14, 0.42, 8), np.linspace(-0.86, 0.72, 13))
    F = np.where(t_[..., None] >= 0, f(1, s_, np.abs(t_)), f(-1, s_, np.abs(t_)))
    P = np.stack([F[..., 1] * 1.055, F[..., 0], zk - F[..., 2] + 0.034 + 0.010 * np.sin(s_ * 60 + t_ * 9)], -1)
    netzbahn(b, P[::-1].transpose(1, 0, 2)[:, :], 0.85)
    for i, (x, y) in enumerate(((0.80, 0.10), (0.83, 0.20))):
        a, c = np.array([x, y, 0.0]), np.array([0.52 - i * 0.02, y + 0.12, 0.86])
        b.rohr([a, c], 0.012, 'stamm', 6, teile=2)
        d = einheit(c - a)
        b.planke(a, a + d * 0.24, 0.065, 0.012, np.cross(d, (0, 1, 0)), farbe=0.9, n=1)
    b.fass((-0.62, -0.72, 0), 0.080, 0.215)
    b.fass((-0.78, -0.62, 0), 0.075, 0.20, liegt=70)
    b.kiste((0.56, -0.80, 0), 0.22, 0.17, 0.14, -16)
    b.kiste((0.55, -0.79, 0.163), 0.15, 0.13, 0.09, 10, offen=True, inhalt='flaschen')
    b.rolle((0.80, -0.56, 0), 0.075, 2)
    # Wäscheleine zwischen Bug und Pfahl
    pfahl(b, -0.84, 0.70, -0.1, 0.62, 0.020, tau=True)
    b.seil([(-0.84, 0.70, 0.60), (-0.60, 0.40, 0.55), (-0.42, 0.10, 0.62)], 0.005, 6)
    for i, (q, fa) in enumerate(((0.30, (0.95, 0.9, 0.8)), (0.62, (0.62, 0.56, 0.46)))):
        p = kurve([(-0.84, 0.70, 0.60), (-0.60, 0.40, 0.55), (-0.42, 0.10, 0.62)], 41)
        a, c = p[int(q * 40) - 4], p[int(q * 40) + 4]
        s_, t_ = np.meshgrid(np.linspace(0, 1, 5), np.linspace(1, 0, 5))
        P = a + (c - a) * s_[..., None] - np.stack([0.015 * np.sin(s_ * 9 + i) * t_, 0 * s_, t_ * 0.20], -1)
        b.tuch(P, farbe=fa)
    return b


# ---------- Hütte C: Zelt aus einem Segel ----------
def huette_c():
    b = NestBau(75)
    y0, y1, h = -0.62, 0.72, 1.06
    # Spieren: zwei Scheren und ein First
    for y in (y0, y1):
        for s in (-1, 1):
            b.rohr([(s * 0.86, y, -0.40), (s * 0.34, y, 0.52), (-s * 0.07, y, h + 0.12)], [0.032, 0.028, 0.020], 'stamm', 7, teile=4, farbe=b.r.uniform(0.8, 1.0))
        b.wicklung((0, y - 0.045, h), (0, y + 0.045, h), 0.050, 8, 0.85)
    b.rohr([(0, y0 - 0.34, h + 0.055), (0, 0.05, h + 0.035), (0, y1 + 0.22, h + 0.06)], [0.022, 0.032, 0.020], 'stamm', 8, teile=6, farbe=0.9)
    m = 11
    for s in (-1, 1):
        s_, t_ = np.meshgrid(np.linspace(0, 1, 19), np.linspace(1, 0, m))
        y = (y0 - 0.12) + (y1 - y0 + 0.18) * s_
        x = 0.035 + 0.76 * t_ ** 1.0 - 0.105 * np.sin(np.pi * t_) * np.sin(np.pi * s_) ** 0.7
        zz = h + 0.075 - (h + 0.075 - 0.03) * t_ ** 0.93 - 0.085 * np.sin(np.pi * t_) * (0.4 + 0.6 * np.sin(np.pi * s_)) - 0.045 * np.sin(np.pi * s_) * (1 - t_)
        # Zugfalten von jedem Pflock und jeder Knotenstelle schräg über das Tuch
        x = x + (0.017 * np.sin(s_ * 31 + t_ * 6) + 0.012 * np.sin(s_ * 17 - t_ * 9 + 1)) * (0.25 + 0.75 * np.sin(np.pi * t_))
        zz = zz + 0.030 * np.abs(np.sin(s_ * np.pi * 5)) * np.clip((t_ - 0.75) / 0.25, 0, 1) + 0.008 * np.sin(s_ * 23 + t_ * 11)
        P = np.stack([s * x, y, zz], -1)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[m // 2], axis=0), axis=1))]
        # das Segel ist länger als der Bildstreifen hoch: zwei Bahnen, überlappend
        k = 5
        u = l[None] + b.r.uniform(0, 2)
        b.tuch(P[:k + 1], u, np.linspace(0, 0.85, k + 1)[:, None], 0.92)
        Q = P[k - 1:] + np.array([s * 0.010, 0, 0.008])
        b.tuch(Q, u + 0.7, np.linspace(0.05, 0.95, m - k + 1)[:, None], 0.98)
        for q in np.linspace(0.02, 0.98, 6):      # Pflöcke und Spannseile
            i = q * 18
            p = np.array([np.interp(i, range(19), P[1, :, j]) for j in range(3)])
            pf = p + np.array([s * 0.14, 0, 0]); pf[2] = 0.0
            b.seil([p, pf + (0, 0, 0.035)], 0.005, 1, 0.8)
            b.rohr([pf + (-s * 0.012, 0, -0.05), pf + (s * 0.012, 0, 0.06)], 0.011, 'stamm', 5, farbe=0.8)
    # Rückwand und halbhohe Seite aus Planken
    b.wand((0.55, y1 - 0.04), (-0.55, y1 - 0.04), 0.0, lambda q: 0.10 + (h - 0.12) * (1 - abs(q - 0.55) / 0.60) * 0.92, mix=0.5, unten=0.40)
    bretterboden(b, -0.50, 0.50, y0 + 0.10, y1 - 0.06, 0.045, stoss=False)
    # innen: Pritsche, Tisch mit Karte und Flasche
    b.planke((-0.32, 0.55, 0.19), (-0.32, -0.12, 0.19), 0.24, 0.02, farbe=0.7, n=1)
    for y in (0.46, -0.04):
        b.brett((-0.32, y, 0.17), (-0.32, y, 0.05), 0.22, 0.02, (0, 1, 0), farbe=0.6)
    b.tuch(np.array([[(-0.44 + 0.24 * i / 4, 0.50 - 0.55 * (1 - j / 3), 0.21 + 0.018 * np.sin(i * 1.6 + j)) for i in range(5)] for j in range(4)]), farbe=(0.72, 0.62, 0.48))
    b.fass((0.24, -0.24, 0.045), 0.085, 0.20)
    b.planke((0.05, -0.24, 0.262), (0.43, -0.24, 0.262), 0.30, 0.018, farbe=0.9, n=1, schief=0.0)
    b.flasche((0.34, -0.17, 0.262)); b.laterne((0.14, -0.20, 0.262), 1.0)
    b.kiste((0.32, 0.36, 0.045), 0.24, 0.19, 0.16, 6)
    # davor: Kisten, Fässer, Bank, Hängematte
    b.kiste((0.80, -0.62, 0), 0.24, 0.18, 0.15, 30)
    b.kiste((0.79, -0.60, 0.172), 0.17, 0.14, 0.10, 4, offen=True, inhalt='kugeln')
    b.fass((-0.76, -0.74, 0), 0.085, 0.23)
    b.fass((-0.60, -0.84, 0), 0.080, 0.21, liegt=-25)
    b.rohr([(-0.30, -0.98, 0.075), (0.05, -1.00, 0.080), (0.36, -0.94, 0.070)], [0.068, 0.062, 0.058], 'stamm', 9, teile=4, unruhe=0.04, farbe=0.9)
    for x in (-0.18, 0.24):
        steine(b, [(x, -1.05), (x + 0.02, -0.89)], 0.035, 0, 0.7, 6)
    return b


# ---------- Einzelteile (stellt das Spiel auf) ----------
def feuer():
    """Lagerfeuer mit Bratspieß, ringsum Balken, Fässer und Kisten zum Sitzen."""
    b = NestBau(81)
    n = 13
    steine(b, [(np.cos(a) * 0.235, np.sin(a) * 0.235) for a in np.linspace(0, 2 * np.pi, n + 1)[:-1]], 0.060, 0.0, 0.85)
    w = np.linspace(0, 2 * np.pi, 17)
    P = np.stack([np.stack([np.cos(w) * r, np.sin(w) * r, np.full(17, h)], -1) for r, h in ((0.24, 0.006), (0.14, 0.022), (0.0, 0.034))])
    b.gitter(P, 0.75 + P[..., 0] * 0.9, np.clip(0.5 + P[..., 1] * 2.0, 0, 1), 'rest', 0.9)
    b.gitter(P * (0.6, 0.6, 1) + (0, 0, 0.012), 0.375 + P[..., 0] * 0.5, np.clip(0.5 + P[..., 1] * 2, 0, 1), 'rest', 1.0)
    for i in range(7):
        a = i * 0.9 + 0.2
        b.rohr([(np.cos(a) * 0.20, np.sin(a) * 0.20, 0.030), (-np.cos(a) * 0.015, -np.sin(a) * 0.015, 0.130)], [0.026, 0.020], 'stamm', 6, farbe=(0.40, 0.36, 0.34), unruhe=0.08)
    # zwei Gabeln, Spieß mit Braten
    for s in (-1, 1):
        b.rohr([(s * 0.34, 0, -0.05), (s * 0.335, 0, 0.36)], [0.017, 0.013], 'stamm', 6)
        for k in (-1, 1):
            b.rohr([(s * 0.335, 0, 0.34), (s * 0.335, k * 0.045, 0.42)], [0.012, 0.008], 'stamm', 5)
    b.rohr([(-0.42, 0, 0.375), (0.46, 0, 0.375)], 0.007, 'eisen', 5, um_u=1.1)
    b.rohr([(-0.16, 0, 0.375), (-0.08, 0, 0.378), (0.03, 0, 0.375), (0.12, 0, 0.372), (0.18, 0, 0.375)], [0.018, 0.055, 0.066, 0.050, 0.016], 'stamm', 9, teile=8, farbe=(0.55, 0.38, 0.27), unruhe=0.05)
    for x, k in ((-0.09, 1), (-0.07, -1), (0.09, 1), (0.11, -1)):
        b.rohr([(x, k * 0.03, 0.36), (x + 0.03, k * 0.07, 0.335), (x + 0.05, k * 0.045, 0.31)], [0.020, 0.014, 0.007], 'stamm', 6, teile=3, farbe=(0.60, 0.36, 0.24))
    # Sitze: Mastreste, Kisten, Fass
    for a, l in ((100, 0.62), (190, 0.52), (335, 0.50)):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        m, t = np.array([c * 0.78, s * 0.78, 0.058]), np.array([-s, c, 0])
        b.rohr([m - t * l / 2, m + np.array([c, s, 0]) * 0.012, m + t * l / 2], [0.062, 0.058, 0.055], 'stamm', 9, teile=4, unruhe=0.03, farbe=b.r.uniform(0.8, 1.0))
        for k in (-1, 1):
            steine(b, [tuple((m + t * l * 0.32 * k + np.array([c, s, 0]) * 0.06)[:2])], 0.034, 0, 0.7, 6)
    b.kiste((0.48, 0.62, 0), 0.20, 0.16, 0.13, 35)
    b.fass((-0.50, -0.62, 0), 0.080, 0.17)
    b.fass((0.14, -0.78, 0), 0.085, 0.23, liegt=12)
    b.kiste((-0.26, -0.80, 0), 0.19, 0.15, 0.10, -12, offen=True, inhalt='flaschen')
    b.flasche((0.43, 0.60, 0.148)); b.flasche((0.60, 0.44, 0.0), 1.0)
    b.flasche((-0.48, -0.60, 0.172))
    return b


def _palisade(saat, art):
    """Ein Stück Palisade, 1 Feld lang (x −0,5 … 0,5), Außenseite −y: angespitzte Stämme, dahinter Riegel, dazwischen Schiffsplanken."""
    b = NestBau(saat)
    x = -0.5
    while x < 0.49:
        r = b.r.uniform(0.032, 0.050)
        if x + 2 * r > 0.515:
            r = max(0.022, (0.505 - x) / 2)
        m = x + r
        x += 2 * r * 0.97
        if art and abs(m - 0.05) < 0.20:
            continue
        h = b.r.uniform(0.60, 0.80) - 0.05 * (art and abs(m) > 0.3)
        nx, ny = b.r.normal(0, 0.012), b.r.normal(0, 0.014)
        a, e = np.array([m, 0, -0.45]), np.array([m + nx, ny, h])
        f = b.r.uniform(0.66, 1.0)
        b.rohr([a, (a + e) / 2 + b.r.normal(0, 0.006, 3) * (1, 1, 0), e], [r * 1.02, r, r * 0.95], 'stamm', 8, teile=2, unruhe=0.05, farbe=f, deckel=False)
        # Spitze mit der Axt zugehauen
        b.rohr([e, e + (nx * 0.2, 0.004, r * b.r.uniform(1.8, 2.8))], [r * 0.95, 0.003], 'stamm', 6, farbe=min(1.0, f * 1.18), unruhe=0.08, deckel=False)
    if art:      # Lücke mit einem Stück Bordwand und Planken geflickt
        for i in range(6):
            b.planke((-0.21 - b.r.uniform(0, 0.05), -0.040, 0.03 + i * 0.103), (0.31 + b.r.uniform(0, 0.05), -0.040, 0.03 + i * 0.103 + b.r.normal(0, 0.012)), 0.098, 0.018, (0, -1, 0), 'planken', b.r.uniform(0.8, 1.0), n=2, schief=0.7, v=(0.25 * (i % 4) + 0.012, 0.25 * (i % 4) + 0.238), krumm=0.01)
        for q in (-0.12, 0.20):
            pfahl(b, q, 0.015, -0.4, 0.66, 0.030)
    for zz in (0.18, 0.50):
        balken(b, (-0.53, 0.066, zz + b.r.normal(0, 0.01)), (0.53, 0.066, zz + b.r.normal(0, 0.01)), 0.024, seiten=6)
        for q in (-0.36, 0.0, 0.38):
            b.wicklung((q - 0.018, 0.045, zz), (q + 0.018, 0.045, zz), 0.052, 7, 0.85)
    pfahl(b, 0.02, 0.36, -0.10, 0.44, 0.024, neig=(0, -0.28), seiten=6)       # Stütze innen
    if art:
        b.fass((-0.34, 0.20, 0), 0.075, 0.20)
    return b


def palisade_a():
    return _palisade(82, 0)


def palisade_b():
    return _palisade(83, 1)


def tor():
    """Torlücke in der Palisade: zwei hohe Pfosten, Querbalken mit Schiffsschild und Laterne, ein Torflügel steht offen."""
    b = NestBau(84)
    for s in (-1, 1):
        pfahl(b, s * 0.45, 0, -0.45, 1.12, 0.052, seiten=10)
        pfahl(b, s * 0.55, 0.02, -0.45, 0.76, 0.040)
        steine(b, [(s * 0.45 + np.cos(a) * 0.09, np.sin(a) * 0.09) for a in np.linspace(0, 6.28, 7)[:-1]], 0.042, 0, 0.8, 6)
        balken(b, (s * 0.45, 0.02, 0.78), (s * 0.20, 0.02, 1.02), 0.020)
    b.rohr([(-0.64, 0, 1.05), (0, 0, 1.075), (0.64, 0, 1.05)], 0.040, 'stamm', 9, teile=4, unruhe=0.03, farbe=0.9)
    for s in (-1, 1):
        knoten(b, (s * 0.45, 0, 1.06), (1, 0, 0), 0.066)
    b.planke((-0.27, -0.055, 0.945), (0.27, -0.050, 0.93), 0.12, 0.022, (0, -1, 0), 'planken', 1.0, n=2, schief=0.3, v=(0.262, 0.488))
    for s in (-1, 1):
        b.seil([(s * 0.20, -0.05, 0.99), (s * 0.20, -0.02, 1.08)], 0.005, 1)
    b.laterne((0.38, -0.10, 0.80), 1.2); b.seil([(0.38, -0.10, 0.89), (0.38, -0.03, 1.05)], 0.003, 1)
    # Torflügel, nach innen geöffnet
    with b.an((-0.40, 0.05, 0.05), 62):
        for i in range(5):
            b.planke((0.06 + i * 0.105, 0, 0), (0.06 + i * 0.105, 0, 0.66 + b.r.uniform(-0.04, 0.05)), 0.10, 0.022, (0, -1, 0), 'planken' if i % 2 else 'bohlen', b.r.uniform(0.8, 1.0), n=1, schief=0.5)
        for zz in (0.14, 0.52):
            b.planke((0.0, 0.030, zz), (0.55, 0.030, zz), 0.060, 0.022, (0, 1, 0), 'bohlen', 0.8, n=1)
        b.planke((0.03, 0.050, 0.16), (0.52, 0.050, 0.50), 0.050, 0.018, (0, 1, 0), 'bohlen', 0.75, n=1)
    return b


def steg():
    """Steg vom Ufer (y = 0) hinaus auf See (y = −2,3); z = 0 ist die Oberkante der Bretter."""
    b = NestBau(85)
    L, w = 2.3, 0.23
    for i, y in enumerate((-0.12, -0.62, -1.14, -1.66, -2.18)):
        for s in (-1, 1):
            hoch = b.r.uniform(0.16, 0.30) if i in (1, 3, 4) else -0.03
            pfahl(b, s * (w + 0.02) + b.r.normal(0, 0.010), y, -1.5, hoch, 0.038, neig=(b.r.normal(0, 0.02), b.r.normal(0, 0.02)), farbe=b.r.uniform(0.6, 0.85))
            if hoch > 0:
                b.wicklung((s * (w + 0.02), y, hoch - 0.10), (s * (w + 0.02), y, hoch - 0.055), 0.052, 8, 0.85)
        balken(b, (-w - 0.09, y, -0.060), (w + 0.09, y, -0.060), 0.030, 0.7)
        if i:
            balken(b, (-w, y, -0.52), (w, y, -0.10), 0.018, 0.55, 6)
    for x in (-0.15, 0.15):
        balken(b, (x, 0.05, -0.040), (x, -L, -0.040), 0.026, 0.7)
    n = 23
    for i in range(n):
        y = 0.04 - (i + 0.5) * (L + 0.04) / n
        if i in (8, 17):       # zwei Bretter sind durchgebrochen, eins ist mit einem kurzen Stück geflickt
            s = -1 if i == 8 else 1
            b.planke((s * (w + 0.04), y, 0.002), (-s * 0.02, y + 0.01, -0.022), 0.092, 0.022, farbe=0.8, n=2, bruch=(0, 1.3))
            b.planke((-s * (w + 0.05), y - 0.005, 0.026), (-s * 0.10, y + 0.05, 0.026), 0.075, 0.018, farbe=0.95, n=1)
            continue
        q = b.r.uniform(0, 0.05, 2)
        b.planke((-w - 0.03 - q[0], y + b.r.normal(0, 0.006), b.r.normal(0, 0.003)), (w + 0.03 + q[1], y + b.r.normal(0, 0.006), b.r.normal(0, 0.003)), 0.092, 0.022, farbe=b.r.uniform(0.7, 1.0), streifen='planken' if b.r.random() < 0.15 else 'bohlen', n=1, krumm=0.0)
    # Ladebaum am Kopf, Fender, Kisten
    m = np.array([w + 0.02, -1.66, 0.0])
    b.rohr([m + (0, 0, -0.05), m + (0.0, 0, 0.92)], [0.032, 0.024], 'stamm', 8, teile=3)
    b.rohr([m + (0, 0, 0.20), m + (0.24, -0.30, 1.02)], [0.024, 0.015], 'stamm', 7, teile=3)
    b.seil([m + (0, 0, 0.90), m + (0.24, -0.30, 1.01)], 0.0055, 1, 0.7)
    b.seil([m + (0.24, -0.30, 1.01), m + (0.24, -0.30, 0.52)], 0.005, 1, 0.7)
    b.dreh(m + (0.24, -0.30, 0.96), [(0, -0.03), (0.016, -0.02), (0.018, 0), (0.016, 0.02), (0, 0.03)], 'stamm', 7, 0.7, v=(0.3, 0.4, 0.5, 0.6, 0.7))
    b.rohr([m + (0.24, -0.30, 0.52), m + (0.24, -0.27, 0.49), m + (0.24, -0.29, 0.465), m + (0.24, -0.32, 0.485)], 0.006, 'eisen', 5, teile=5)
    b.fass((-0.13, -1.98, 0.0), 0.078, 0.21)
    b.kiste((0.05, -2.14, 0.0), 0.20, 0.15, 0.12, 8)
    b.rolle((-0.12, -0.92, 0.0), 0.07, 2)
    for y in (-0.62, -1.66):
        b.seil([(-w - 0.075, y - 0.03, 0.12), (-w - 0.12, y, -0.05), (-w - 0.075, y + 0.03, 0.12)], 0.006, 5)
    for x, y in ((-0.28, -1.16), (0.28, -0.63), (0.02, -2.32)):
        b.flicken('tang', (x - 0.09, y - 0.045, -0.48), (x + 0.09, y - 0.045, -0.48), (x + 0.09, y - 0.045, -0.24), (x - 0.09, y - 0.045, -0.24), 0.8, ganz=0.35, versatz=b.r.uniform(0, 0.6))
    return b


def wrack():
    """Gestrandetes Schiff, auf der Seite im Sand (Länge etwa 3): Bug +x liegt oben am Strand, das Heck ist weggebrochen."""
    b = NestBau(86)
    f = rumpfform(3.0, 1.05, 0.78, bug=0.85, heck=0.80, sprung=0.20, faul=0.46, steven=0.14, kiel=0.10)

    def loch(s, u, v):
        if u < 0.10 + 0.16 * (1 - v) * (0.4 + 0.6 * abs(np.sin(v * 23 + s))) + 0.10 * (v > 0.55) * (1 + np.sin(v * 31 + s * 2)):
            return True
        if s < 0 and ((u - 0.52) / 0.12) ** 2 + ((v - 0.52) / 0.24) ** 2 < 1:
            return True
        if s > 0 and ((u - 0.36) / 0.13) ** 2 + ((v - 0.72) / 0.30) ** 2 < 1:
            return True
        return v > 0.86 and 0.42 < u < (0.70 if s > 0 else 0.60)
    # +y ist nach dem Kippen die obere Seite; gekippt um die Längsachse
    with b.an((0, 0, -0.10), 0, (-26, -2.0)):
        b.rumpf(f, 14, 24, 0.015, loch=loch, klinker=0.06, innen=0.55, zack=0.02, bild=(2, 0, 2, 0, 2, 0, 0, 3, 3, 0, 1, 2, 1, 0))
        for i, u in enumerate(np.linspace(0.05, 0.93, 17)):
            for s in (-1, 1):
                v1 = b.r.uniform(0.92, 1.10) if u > 0.2 else b.r.uniform(0.62, 1.0)
                b.spant(f, u, 0.03, min(v1, 1.06), 0.021, 0.018, 7, (s,), farbe=0.72)
        U = np.linspace(-0.0, 1.0, 13)
        b.rohr(f(1, U, np.zeros(13)) * (1, 0, 1) - (0, 0, 0.020), 0.036, 'planken', 6, teile=12, v=(0.02, 0.22), farbe=0.65)
        V = np.linspace(0, 1.12, 8)
        b.rohr(f(1, np.full(8, 1.0), V) * (1, 0, 1) + (0.016, 0, 0), 0.036, 'planken', 7, teile=7, v=(0.02, 0.22), farbe=0.7)      # Vorsteven
        for s in (-1, 1):
            for v0, r, u0 in ((0.60, 0.020, 0.24), (1.0, 0.024, 0.66)):
                U = np.linspace(u0, 0.99, 10)
                b.rohr(f(s, U, np.full(10, v0)) + (0, s * 0.014, 0), r, 'planken', 6, teile=9, v=(0.02, 0.22), farbe=0.75)
        # Decksbalken und Reste vom Deck
        for u in np.linspace(0.18, 0.86, 9):
            L, R_ = f(-1, np.array(u), np.array(0.80)), f(1, np.array(u), np.array(0.80))
            if u < 0.75 and b.r.random() < 0.25:
                R_ = L + (R_ - L) * b.r.uniform(0.4, 0.7)
            b.planke(L, R_, 0.045, 0.045, farbe=0.75, n=1, bruch=(0, 1.2))
        for i in range(9):
            q = -0.40 + i * 0.10
            u0 = 0.62 + abs(q) * 0.10 + b.r.uniform(-0.10, 0.06)
            u1 = 0.96 - abs(q) * 0.30 - 0.03
            p = lambda u: np.array([f(1, np.array(u), np.array(0.8))[0], q, f(1, np.array(u), np.array(0.80))[2] + 0.022])  # noqa: E731
            b.planke(p(u0), p(u1), 0.092, 0.018, farbe=b.r.uniform(0.75, 1.0), n=3, bruch=(1.3, 0))
        # Maststumpf und Bugspriet
        b.rohr([(0.40, 0, 0.10), (0.38, 0, 1.12)], [0.058, 0.050], 'stamm', 10, teile=4, farbe=0.95)
        for i in range(5):
            a = i * 1.25
            b.rohr([(0.38 + np.cos(a) * 0.028, np.sin(a) * 0.028, 1.08), (0.375 + np.cos(a) * 0.034, np.sin(a) * 0.034, 1.12 + b.r.uniform(0.05, 0.17))], [0.024, 0.004], 'stamm', 5, farbe=1.0)
        b.wicklung((0.385, 0, 0.92), (0.385, 0, 0.98), 0.057, 10, 0.85)
        e = f(1, np.array(1.0), np.array(1.0))
        b.rohr([(e[0] - 0.40, 0, e[2] - 0.02), (e[0] + 0.42, 0, e[2] + 0.22)], [0.040, 0.026], 'stamm', 8, teile=3)
        b.wicklung((e[0] - 0.01, 0, e[2] + 0.075), (e[0] + 0.045, 0, e[2] + 0.095), 0.046, 8, 0.85)
        # Tau vom Bugspriet zum Maststumpf, Fetzen am Tau
        A, C = np.array([e[0] + 0.36, 0, e[2] + 0.21]), np.array([0.385, 0, 0.98])
        b.seil([A, (A + C) / 2 - (0, 0, 0.10), C], 0.0065, 9, 0.75)
        s_, t_ = np.meshgrid(np.linspace(0.25, 0.60, 7), np.linspace(1, 0, 6))
        K = kurve([A, (A + C) / 2 - (0, 0, 0.10), C], 101)
        P = K[(s_ * 100).astype(int)] - np.stack([0 * s_, -0.05 * np.sin(s_ * 21) * t_, t_ * (0.34 - 0.25 * np.abs(s_ - 0.4))], -1)
        b.tuch(P, farbe=0.9)
        for s, u, v, w in ((1, 0.80, 0.55, 0.12), (1, 0.62, 0.58, 0.10), (-1, 0.72, 0.62, 0.12), (-1, 0.34, 0.60, 0.12)):
            p, q = f(s, np.array(u - w / 3), np.array(v)) + (0, s * 0.036, 0), f(s, np.array(u + w / 3), np.array(v)) + (0, s * 0.036, 0)
            un = np.array([0, s * 0.01, -0.20])
            (b.flicken('tang', p + un, q + un, q, p, 0.85, ganz=0.45, versatz=0.1) if s < 0 else b.flicken('tang', q + un, p + un, p, q, 0.85, ganz=0.45, versatz=0.5))
    # abgebrochener Mast liegt daneben im Sand, mit Rah und Segel; Planken, Fässer, Steine
    b.rohr([(-0.70, 0.92, 0.02), (0.30, 0.80, 0.045), (1.15, 0.72, 0.05)], [0.030, 0.046, 0.052], 'stamm', 9, teile=6, farbe=0.95)
    b.rohr([(-0.10, 0.52, 0.06), (0.02, 0.86, 0.095), (0.12, 1.22, 0.02)], [0.018, 0.026, 0.016], 'stamm', 7, teile=4)
    b.wicklung((0.00, 0.80, 0.09), (0.04, 0.87, 0.09), 0.050, 8, 0.85)
    s_, t_ = np.meshgrid(np.linspace(0, 1, 9), np.linspace(1, 0, 7))
    P = np.stack([0.0 + 0.18 * s_ + (0.10 + 0.52 * t_) * (1 - 0.25 * s_), 0.56 + 0.58 * s_ + 0.03 * np.sin(t_ * 8), 0.075 * (1 - t_) + 0.018 + 0.020 * np.abs(np.sin(s_ * 11 + t_ * 7)) * (0.3 + t_)], -1)
    b.tuch(P, farbe=0.86)
    for a, c, br in (((-1.55, 0.55, 0.02), (-1.05, 0.72, 0.03), 0.10), ((-1.30, -0.62, 0.02), (-0.72, -0.78, 0.028), 0.10), ((0.70, 0.98, 0.022), (1.20, 1.10, 0.022), 0.09), ((0.95, -0.72, 0.022), (1.45, -0.60, 0.03), 0.10)):
        b.planke(a, c, br, 0.018, streifen='planken', farbe=0.9, n=2, bruch=(1.0, 1.2), krumm=0.01)
    b.fass((1.42, 0.52, -0.02), 0.085, 0.23, liegt=30)
    b.kiste((1.62, 0.20, -0.02), 0.22, 0.17, 0.14, 25, offen=True)
    steine(b, [(-0.95, -0.55), (-0.60, -0.62), (0.35, -0.70), (1.10, -0.48), (1.25, 0.42)], 0.080, -0.02, 0.6, 8)
    return b


def vorrat_a():
    """Beutestapel: Fässer auf Kufen, Kisten, Ballen unter einem Segel."""
    b = NestBau(87)
    for y in (-0.10, 0.10):
        balken(b, (-0.52, y, 0.022), (0.16, y, 0.022), 0.022)
    for i in range(3):
        b.fass((-0.39 + i * 0.19, 0.0, 0.040), 0.090, 0.26, liegt=90 + b.r.uniform(-3, 3))
    for i in range(2):
        b.fass((-0.295 + i * 0.19, 0.0, 0.198), 0.088, 0.25, liegt=90 + b.r.uniform(-4, 4))
    b.kiste((0.38, 0.04, 0), 0.28, 0.22, 0.18, 5)
    b.kiste((0.37, 0.03, 0.204), 0.20, 0.17, 0.12, -11)
    b.kiste((0.36, -0.26, 0), 0.22, 0.16, 0.13, 18, offen=True, inhalt='gold')
    b.fass((0.10, -0.27, 0), 0.078, 0.21, offen=True)
    b.fass((-0.16, -0.32, 0), 0.075, 0.20)
    # Säcke mit Mehl und Zucker
    for x, y, g in ((-0.42, -0.31, 1.0), (-0.30, -0.25, 0.9), (0.20, 0.30, 1.05), (0.05, 0.31, 0.95), (0.13, 0.42, 0.9)):
        b.sack((x, y, 0), 0.072 * g, 0.165 * g)
    return b


def vorrat_b():
    """Waffenlager: Kanonenrohre auf Hölzern, Kugeln, großer Anker, Riemen und Spieren in einem Bock."""
    b = NestBau(88)
    for x in (-0.36, -0.02):
        balken(b, (x, -0.30, 0.025), (x, 0.16, 0.025), 0.026)
    prof = np.array([(0.0, 0.225), (0.016, 0.215), (0.012, 0.195), (0.050, 0.178), (0.052, 0.155), (0.046, 0.06), (0.050, 0.050), (0.043, 0.035), (0.036, -0.14), (0.040, -0.147), (0.033, -0.155), (0.031, -0.21), (0.041, -0.240), (0.022, -0.250), (0, -0.215)])
    for i in range(3):
        with b.an((-0.19 + b.r.normal(0, 0.01), -0.22 + i * 0.115, 0.098), 90 + b.r.normal(0, 3)):
            w = np.linspace(0, 2 * np.pi, 12)
            P = np.stack([prof[:, :1] * np.cos(w), np.broadcast_to(prof[:, 1:], (15, 12)), prof[:, :1] * np.sin(w)], -1)
            f = np.where(np.arange(15) == 14, 0.15, 1.0)[:, None]
            b.gitter(P, (np.linspace(0, 0.45, 12) + (1.1 if i == 1 else 0.05))[None], np.linspace(0.05, 0.95, 15)[:, None], 'eisen', f, um=True)
            b.rohr([(-0.07, 0, 0), (0.07, 0, 0)], 0.013, 'eisen', 6, um_u=0.4)
    b.kugeln((0.30, -0.24, 0), 4, 0.028)
    b.kiste((0.34, 0.06, 0), 0.24, 0.18, 0.13, -8, offen=True, inhalt='kugeln')
    # Bock mit Spieren und Riemen
    for x in (-0.45, 0.42):
        for s in (-1, 1):
            b.rohr([(x, 0.34 + s * 0.15, -0.04), (x, 0.34 - s * 0.03, 0.44)], 0.018, 'stamm', 6)
        knoten(b, (x, 0.34, 0.375), (0, 0, 1), 0.040)
    for i, (y, zz) in enumerate(((0.315, 0.425), (0.350, 0.430), (0.332, 0.462))):
        b.rohr([(-0.62 + i * 0.03, y, zz), (0.60 - i * 0.04, y, zz + 0.004)], [0.018, 0.014], 'stamm', 6, teile=2, farbe=b.r.uniform(0.8, 1.0))
    anker(b, (0.08, 0.27, 0.0), 6, (-24, 8), 1.15)
    b.rolle((-0.46, -0.10, 0), 0.075, 3)
    b.fass((-0.50, -0.34, 0), 0.080, 0.215)
    return b


def schanze():
    """Kanone hinter einer Brustwehr aus Schanzkörben und Planken; schießt nach −y."""
    b = NestBau(89)
    bretterboden(b, -0.24, 0.24, -0.20, 0.42, 0.035, stoss=False, breit=0.10, mix=0.3)
    for x in (-0.38, -0.19 - 0.02, 0.21, 0.39):
        b.dreh((x, -0.30, 0), [(0.090, -0.06), (0.098, 0.10), (0.096, 0.24), (0.102, 0.30)], 'fass', 12, b.r.uniform(0.7, 0.9), u_teile=0.05, v=(0.0, 0.4, 0.8, 1.0))
        for zz in (0.06, 0.22):
            b.dreh((x, -0.30, 0), [(0.099, zz - 0.014), (0.106, zz), (0.099, zz + 0.014)], 'seil', 12, 0.8, v=(0.1, 0.4, 0.7))
        b.dreh((x, -0.30, 0), [(0.100, 0.285), (0.072, 0.322), (0.0, 0.335)], 'stein', 12, (0.72, 0.60, 0.45), v=(0.2, 0.5, 0.8), unruhe=0.05)
    for s in (-1, 1):
        for i in range(3):
            b.planke((s * 0.50, -0.26, 0.05 + i * 0.09), (s * 0.44, 0.16, 0.05 + i * 0.09), 0.086, 0.02, (s, 0, 0), 'planken', b.r.uniform(0.8, 1.0), n=1, schief=0.5)
        pfahl(b, s * 0.455, -0.06, -0.2, 0.36, 0.028)
        pfahl(b, s * 0.43, 0.14, -0.2, 0.34, 0.026)
    b.kanone((0, -0.06, 0.036), 0, 1.12, 5)
    b.kugeln((0.34, 0.24, 0), 3, 0.027)
    b.fass((-0.36, 0.26, 0), 0.066, 0.17)
    b.rohr([(-0.30, -0.10, 0.0), (-0.38, -0.16, 0.40)], 0.008, 'stamm', 5)
    return b


def boot():
    """Ruderboot auf dem Strand, Länge 1,5 (Bug −x zeigt zum Land)."""
    b = NestBau(90)
    f0 = rumpfform(1.46, 0.56, 0.26, bug=0.80, heck=0.72, sprung=0.35, faul=0.50, steven=0.14)
    f = lambda s, u, v: f0(s, u, v) + (0, 0, 0.045)  # noqa: E731
    with b.an((0, 0, 0), 180, (4, 0)):
        b.rumpf(f, 7, 13, 0.011, klinker=0.22, innen=0.62, zack=0.0, bild=(0, 2, 0, 2, 3, 3, 1))
        for u in np.linspace(0.12, 0.84, 7):
            b.spant(f, u, 0.05, 0.98, 0.010, 0.012, 7, farbe=0.8)
        U = np.linspace(0, 1, 13)
        for s in (-1, 1):
            b.rohr(f(s, U, np.ones(13)) + (0, s * 0.008, 0.004), 0.013, 'stamm', 6, teile=12, farbe=0.9)
        b.rohr(f(1, U, np.zeros(13)) * (1, 0, 1) - (0, 0, 0.012), 0.017, 'planken', 6, teile=12, v=(0.02, 0.22), farbe=0.7)
        b.rohr(f(1, np.full(6, 1.0), np.linspace(0, 1.12, 6)) * (1, 0, 1) + (0.008, 0, 0), 0.018, 'planken', 6, teile=5, v=(0.02, 0.22), farbe=0.75)
        n = 5       # Spiegel
        for k in range(n):
            v = (k + 0.5) / n
            L, R_ = f(-1, np.array(0.0), np.array(v)), f(1, np.array(0.0), np.array(v))
            b.planke(L, R_, 0.058, 0.014, (-1, 0, 0), 'planken', 0.9, n=1, schief=0.0)
        for u, v in ((0.24, 0.66), (0.50, 0.66), (0.72, 0.70)):
            L, R_ = f(-1, np.array(u), np.array(v)), f(1, np.array(u), np.array(v))
            b.planke(L, R_, 0.095, 0.014, farbe=0.9, n=1, schief=0.0)
        for i in range(5):
            y = -0.10 + i * 0.05
            b.planke((-0.50, y, 0.115), (0.42, y, 0.118), 0.046, 0.010, farbe=0.8, n=1)
        for s in (-1, 1):
            a, c = np.array([-0.56, s * 0.07, 0.235]), np.array([0.50, s * 0.12, 0.245])
            b.rohr([a, c], 0.009, 'stamm', 5, farbe=1.0)
            b.planke(a - (0.02, 0, 0), a + (0.22, s * 0.010, 0.002), 0.048, 0.010, farbe=0.95, n=1)
        b.rolle((0.48, 0.0, 0.150), 0.045, 2, 0.008)
    b.seil([(-0.80, 0.0, 0.30), (-0.98, 0.05, 0.02), (-1.12, 0.16, 0.012), (-1.22, 0.10, 0.03)], 0.0065, 12)
    pfahl(b, -1.24, 0.10, -0.1, 0.09, 0.020, neig=(0.02, 0))
    for xx in (-0.36, 0.38):
        b.rohr([(xx, -0.28, 0.010), (xx + 0.02, 0.27, 0.010)], 0.024, 'stamm', 7, farbe=0.8)
    return b


MODELLE = {'haupt': haupt, 'turm': turm, 'huette-a': huette_a, 'huette-b': huette_b, 'huette-c': huette_c}
TEILE = {'feuer': feuer, 'palisade-a': palisade_a, 'palisade-b': palisade_b, 'tor': tor, 'steg': steg, 'wrack': wrack, 'vorrat-a': vorrat_a, 'vorrat-b': vorrat_b, 'schanze': schanze, 'boot': boot}
