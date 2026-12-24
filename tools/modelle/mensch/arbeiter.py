"""Holzfäller um 1650: alle Teile fein modellieren. Aufruf: python arbeiter.py <teil> [<teil> …]"""
import sys
from stoffe import *
from werk import raster
from mathutils.bvhtree import BVHTree
from mathutils import Vector


def strahl_punkt(ob, von, richtung, weit=1.0):
    b = BVHTree.FromPolygons(szene.punkte(ob).tolist(), szene.dreiecke(ob).tolist())
    t = b.ray_cast(Vector(von), Vector(richtung), weit)
    if t[0] is None:
        return None
    n = np.array(t[1])
    return np.array(t[0]), n if n @ np.asarray(richtung, float) < 0 else -n


def hose():
    """Kniehose aus grober Wolle: weit geschnitten, am Bund und unter dem Knie eingehalten, echter Stofffall."""
    g = g_()
    ZB, KN = 0.612, 1.085   # Bund-Höhe, Ende unter dem Knie

    def f(P):
        a = np.maximum(beinlage(P, g, 'l')[0], beinlage(P, g, 'r')[0])
        return np.minimum(ZB - P[:, 2], (KN - a) * 0.25)
    o = zuschnitt(f, 'hose')
    P = szene.punkte(o)
    a = np.maximum(beinlage(P, g, 'l')[0], beinlage(P, g, 'r')[0])
    weite = 0.005 + 0.013 * sk.weich(P[:, 2], ZB, 0.50) * sk.weich(a, 1.08, 0.85) + 0.005 * sk.weich(a, 0.5, 0.85) * sk.weich(a, 1.08, 0.95)
    aufblasen(o, weite, 6)
    P = szene.punkte(o)
    fest = np.maximum(sk.weich(P[:, 2], ZB - 0.016, ZB - 0.006), sk.weich(a, 1.035, 1.06))
    sk.stoff_fallen(o, puppe(), bilder=36, fest=fest, schrumpf=-0.10, steif=12, biegen=0.9, masse=0.35, abstand=0.004)
    sk.glaetten(o, 2, 0.5)
    sichern('a_hose_roh', o)


def hemd():
    """Weites Leinenhemd: Schlitz am Hals, Ärmel bis über den Ellenbogen (dort hochgekrempelt), im Bund gehalten."""
    g = g_()

    def f(P):
        a = np.maximum(armlage(P, g, 'l')[0], armlage(P, g, 'r')[0])
        hals = 0.858 + 0.30 * (P[:, 1] + 0.01) - P[:, 2]   # vorn tiefer als hinten
        schlitz = np.where((P[:, 1] < 0) & (P[:, 2] > 0.752), np.abs(P[:, 0]) - 0.026 * np.clip((P[:, 2] - 0.752) / 0.08, 0, 1.2) - 0.0005, 1.0)
        return np.minimum.reduce([P[:, 2] - 0.565, (0.93 - a) * 0.2, hals, schlitz])
    o = zuschnitt(f, 'hemd')
    P = szene.punkte(o)
    a = np.maximum(armlage(P, g, 'l')[0], armlage(P, g, 'r')[0])
    rumpf = sk.weich(np.abs(P[:, 0]), 0.16, 0.12)
    weite = 0.006 + 0.010 * rumpf * sk.maske_band(P[:, 2], 0.64, 0.74, 0.03) + 0.024 * sk.weich(a, 0.1, 0.6) * sk.weich(a, 0.94, 0.84)
    aufblasen(o, weite, 6)
    P = szene.punkte(o)
    fest = np.maximum.reduce([sk.maske_band(P[:, 2], 0.52, 0.612, 0.004) * rumpf, sk.weich(a, 0.895, 0.915), sk.weich(rand_abstand(o), 0.012, 0.004) * (P[:, 2] > 0.75) * rumpf])
    sk.stoff_fallen(o, puppe(), bilder=36, fest=fest, schrumpf=-0.15, steif=10, biegen=0.35, masse=0.22, abstand=0.003)
    sk.glaetten(o, 1, 0.5)
    sichern('a_hemd_roh', o)


def hemd_form():
    """Hemd nach dem Fallen in Form bringen: Ärmel enden im aufgerollten Bund, vorn über dem Gürtel nur ein flacher Bausch."""
    g = g_()
    o = holen('a_hemd_roh')['hemd']
    P = szene.punkte(o)
    grenze = np.interp(P[:, 2], [0.56, 0.60, 0.625, 0.655, 0.70, 0.74], [-0.113, -0.119, -0.137, -0.136, -0.126, -0.119])
    grenze = grenze + 0.9 * np.maximum(np.abs(P[:, 0]) - 0.03, 0) ** 1.5
    k = (np.abs(P[:, 0]) < 0.105) & (P[:, 1] < 0) & (P[:, 2] < 0.74)
    zuviel = np.where(k, np.maximum(grenze - P[:, 1], 0), 0) * sk.weich(np.abs(P[:, 0]), 0.105, 0.085)
    P[:, 1] += 0.75 * zuviel
    kr = holen('a_krempel_roh')
    for s in 'lr':
        a, b = g[f'{s}-shoulder'], g[f'{s}-elbow']
        u = (b - a) / np.linalg.norm(b - a)
        m = a + (b - a) * 0.955
        e1 = np.cross(u, [0, 1.0, 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        rand = szene.punkte(kr[f'krempel_{s}']).reshape(-1, 220, 3)[76] - m   # oberer Rand des Umschlags
        w0 = np.arctan2(rand @ e2, rand @ e1)
        r0 = np.linalg.norm(rand - np.outer(rand @ u, u), axis=1)
        i = np.argsort(w0)
        q = P - m
        v = q @ u
        r = np.linalg.norm(q - np.outer(v, u), axis=1)
        da = (P[:, 0] * (1 if s == 'l' else -1) > 0.150) & (r < 0.095) & (v > -0.075) & (v < 0.05)
        innen = np.interp(np.arctan2(q @ e2, q @ e1), w0[i], r0[i], period=2 * np.pi) - 0.005
        z = sk.weich(v, -0.052, -0.020)       # ab hier wird der Ärmel in den Umschlag gezogen
        z = z * z * (3 - 2 * z)
        rn = r + (np.minimum(r, innen) - r) * z
        vn = np.where(v > -0.035, -0.035 + (v + 0.035) * 0.62, v)
        neu = m + np.outer(vn, u) + (q - np.outer(v, u)) * (rn / np.maximum(r, 1e-6))[:, None]
        P[da] = neu[da]
    szene.setze_punkte(o, P)
    sk.glaetten(o, 2, 0.5)
    sichern('a_hemd_form', o)


def hemd_licht():
    """Leichte Hemdbrust: nur der sichtbare Streifen zwischen den Westenkanten, als sauberes Raster mit Schlitz und eingeschlagenem Rand."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from scipy.ndimage import gaussian_filter
    h = holen('a_hemd_form')['hemd']
    baum = BVHTree.FromPolygons(szene.punkte(h).tolist(), szene.dreiecke(h).tolist())
    zz = np.array([0.5945, 0.603, 0.614, 0.626, 0.645, 0.668, 0.692, 0.716, 0.736, 0.7515, 0.768, 0.785, 0.802, 0.820, 0.836])
    spalt = np.interp(zz, [0.48, 0.56, 0.60, 0.68, 0.76, 0.83], [0.040, 0.027, 0.022, 0.026, 0.040, 0.058])
    offen = 0.026 * np.clip((zz - 0.7515) / 0.08, 0, 1.1)
    k = 5

    def vorn(x, z):
        for dx in (0, 0.004, 0.008, 0.014, 0.020):
            t = baum.ray_cast(Vector((x + np.sign(x) * dx, -0.3, z)), Vector((0, 1, 0)), 0.33)
            if t[0] is not None:
                return t[0][1]
        return np.nan
    we = holen('a_weste_roh')['weste']
    ueber = BVHTree.FromPolygons(szene.punkte(we).tolist(), szene.dreiecke(we).tolist())
    P, F = [], []
    for s in (1, -1):
        u = np.linspace(0, 1, k)
        X = offen[:, None] * (1 - u) + (spalt + 0.050)[:, None] * u ** 1.3
        Y = np.array([[vorn(s * max(x, 0.0004), z) for x in r] for r, z in zip(X, zz)])
        for i in range(len(zz)):       # Lücken aus den Nachbarn füllen
            ok = ~np.isnan(Y[i])
            Y[i] = np.interp(X[i], X[i][ok], Y[i][ok]) if ok.any() else Y[i - 1]
        Y = 0.5 * Y + 0.5 * gaussian_filter(Y, (0.7, 0.7), mode='nearest')
        Y += 0.020 * u ** 2                                  # außen liegt der Stoff sicher unter der Weste
        Y = np.maximum.accumulate(Y, 1)                             # nach außen nie weiter vor als innen (kein Zipfel vor der Weste)
        for i in range(len(zz)):       # unter der Weste mit Abstand
            for j in range(1, k):
                for dz in (-0.008, 0, 0.008):
                    t = ueber.ray_cast(Vector((s * (X[i, j] + 0.002), -0.3, zz[i] + dz)), Vector((0, 1, 0)), 0.33)
                    if t[0] is not None and t[0][1] < 0:
                        Y[i, j] = max(Y[i, j], t[0][1] + 0.009)
        G = np.stack([s * X, Y, np.repeat(zz[:, None], k, 1)], 2)
        n0 = sum(len(p) for p in P)
        P.append(G.reshape(-1, 3))
        for i in range(len(zz) - 1):
            for j in range(k - 1):
                q = [n0 + i * k + j, n0 + i * k + j + 1, n0 + (i + 1) * k + j + 1, n0 + (i + 1) * k + j]
                F.append(q if s > 0 else q[::-1])
        i0 = int(np.argmin(np.abs(zz - 0.7515)))                     # Rand des Schlitzes nach innen schlagen
        n1 = n0 + len(P[-1])
        P.append(G[i0:, 0] + [s * 0.002, 0.006, 0])
        for i in range(len(zz) - i0 - 1):
            q = [n0 + (i0 + i) * k, n0 + (i0 + i + 1) * k, n1 + i + 1, n1 + i]
            F.append(q if s > 0 else q[::-1])
    from werk import _verschmelzen
    o = szene.netz('hemd', np.concatenate(P), F)
    _verschmelzen(o, 0.0002)
    o.data.shade_smooth()
    sichern('a_hemd_licht', o)


def krempel():
    """Aufgerollte Ärmel: drei Lagen Leinen übereinander, unregelmäßig, mit Falten."""
    g = g_()
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    aus = []
    formen_ = []
    for s, saat in (('l', 1), ('r', 5)):
        a, b = g[f'{s}-shoulder'], g[f'{s}-elbow']
        u = (b - a) / np.linalg.norm(b - a)
        m = a + (b - a) * 0.955
        B = 0.044
        o, _, _ = ringband(ko, m, -u, (0, -1, 0), B, 0.0095, 0.004, 220, 41, 0.35, f'krempel_{s}', 0.12, glatt=9)
        P = szene.punkte(o)
        t = (P - m) @ (-u) / B  # -0,5 unten … 0,5 oben
        d = P - m - ((P - m) @ u)[:, None] * u
        r = d / np.linalg.norm(d, axis=1)[:, None]
        aussen = sk.weich(np.linalg.norm(d, axis=1), np.linalg.norm(d, axis=1).min(), np.linalg.norm(d, axis=1).max())
        wob = sk.rauschen(r * 1.3 + saat, 1.6, 2, saat) * 0.10
        h = np.zeros(len(P))
        for k, (st, ti) in enumerate(((-0.16, 0.0026), (0.14, 0.0026))):
            x = t - st - wob * (1 + 0.5 * k)
            h += ti * (sk.weich(x, 0.03, -0.012) - 0.5) - 0.0016 * np.exp(-(x / 0.03) ** 2)
        laengs = sk.rauschen(np.c_[r * 5.0 + saat, t * 0.9], 1.0, 3, saat) if False else sk.rauschen(r * 4.2 + np.outer(t * 0.8, u) + saat, 1.3, 3, saat)
        h += 0.0028 * laengs + sk.knitter(P, 34, 0.0014, saat)
        sk.verschieben(o, h * aussen)
        szene.setze_punkte(o, szene.punkte(o) + u * (0.0022 * sk.rauschen(r * 1.5, 1.4, 2, saat + 2))[:, None])
        aus.append(o)
        formen_.append(raster(o, 220, (1, 80, 66, 52, 41, 38), np.linspace(0, 220, 16, endpoint=False).astype(int), name=f'krempel_{s}'))
        q = szene.punkte(formen_[-1])     # oberen Rand nach innen ziehen: man schaut nicht in den Ärmel hinein
        f_ = 1.0 - 0.45 * (np.arange(len(q)) < 16)
        szene.setze_punkte(formen_[-1], m + (q - m) @ np.outer(u, u) + (q - m) @ (np.eye(3) - np.outer(u, u)) * f_[:, None])
    sichern('a_krempel_form', *formen_)
    sichern('a_krempel_roh', *aus)


def kragen():
    """Weicher, umgelegter Hemdkragen, vorn offen."""
    g = g_()
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    n, m = 181, 33
    w = np.linspace(-1, 1, n) * np.radians(158)   # 0 = hinten im Nacken
    M = np.array([0, -0.004, 0.0])
    ri = np.stack([np.sin(w), np.cos(w), 0 * w], 1)
    z = 0.862 - 0.028 * (np.abs(w) / np.radians(158)) ** 2.2
    von = M + ri * 0.2 + np.c_[0 * w, 0 * w, z]
    r = 0.2 - strahl(ko, von, -ri, 0.2)
    from scipy.ndimage import gaussian_filter1d
    r = gaussian_filter1d(r, 6, mode='nearest') + 0.004
    v = np.linspace(0, 1, m)
    # Querschnitt: steigt am Hals hoch, legt sich um, liegt auf der Schulter
    prof = formen.kurve([(0.000, -0.016, 0), (0.001, 0.000, 0), (0.004, 0.010, 0), (0.0095, 0.0125, 0), (0.0150, 0.006, 0), (0.0195, -0.006, 0), (0.026, -0.019, 0), (0.034, -0.026, 0)], m)[:, :2]
    K_ = []
    ende = np.abs(w) / w.max()
    for i, (a, b) in enumerate(prof):
        lang = 1 + 0.42 * sk.weich(ende, 0.55, 1.0) * v[i] ** 2      # Spitzen vorn länger
        p = M + ri * (r + a * lang)[:, None]
        p[:, 2] += z + np.where(b < 0, b * lang, b)
        K_.append(p)
    o = formen.ringe('kragen', np.array(K_), um=False)
    P = szene.punkte(o)
    sk.verschieben(o, 0.0022 * sk.rauschen(P, 24, 2, 4) * np.repeat(v, n) + sk.knitter(P, 26, 0.0012, 8))
    sk.anlegen(o, holen('a_hemd_roh')['hemd'], 0.004, np.repeat(sk.weich(v, 0.5, 0.8), n))
    sk.glaetten(o, 3, 0.5)
    sichern('a_kragen_roh', o)


def weste():
    """Ärmellose Wollweste, vorn offen, vom Gürtel gehalten; Schöße mit Seitenschlitzen."""
    g = g_()
    TA = 0.603

    def f(P):
        x, y, z = P.T
        hals = np.hypot(x, y + 0.004) - np.where(y < 0, 0.060, 0.052)
        arm = np.where((z < 0.715) & (np.abs(x) < 0.146 - 0.10 * np.clip(0.70 - z, 0, 0.04)), 1.0, 0.128 - 0.10 * np.clip(0.80 - z, 0, 1) - np.abs(x))
        spalt = np.interp(z, [0.48, 0.56, 0.60, 0.68, 0.76, 0.83], [0.040, 0.027, 0.022, 0.026, 0.040, 0.058])
        vorn = np.where(y < 0.0, np.abs(x) - spalt, 1.0)
        seite = np.where((z < 0.545) & (np.abs(x) > 0.05), np.abs(y - 0.006) - 0.010 * np.clip((0.545 - z) / 0.05, 0, 1.2) - 0.0004, 1.0)
        # Schoßecken rund zuschneiden (vorn großzügig, am Seitenschlitz etwas weniger)
        rund = lambda a, b, r: np.minimum(np.minimum(a, b), r - np.hypot(np.maximum(r - a, 0), np.maximum(r - b, 0)))  # noqa: E731
        saum = rund(rund(z - 0.492 - 0.004 * np.cos(np.arctan2(x, y)), vorn, 0.030), seite, 0.007)
        return np.minimum.reduce([saum, arm, np.maximum(hals, (np.where(y < 0, 0.80, 0.838) - z) * 2)])
    o = zuschnitt(f, 'weste', 2)
    he = holen('a_hemd_roh')['hemd']
    Q = szene.punkte(he)
    he = schneiden(he, np.where(Q[:, 2] < 0.70, 0.135, 0.118) - np.abs(Q[:, 0]), 'hemdrumpf')   # Ärmel zählen hier nicht
    lagen = [he, holen('a_hose_roh')['hose'], holen('koerper')['hilfshaut']]
    ebnen(o)
    P = szene.punkte(o)
    achsel = sk.weich(np.abs(P[:, 0]), 0.085, 0.105) * sk.weich(P[:, 2], 0.61, 0.72)
    drueber(o, lagen, 0.004, deckel=0.024 - 0.012 * achsel)
    haengen(o, (0, -0.012), TA - 0.010, 0.49, weit=0.022)
    sk.glaetten(o, 6, 0.5)
    P = szene.punkte(o)
    z = P[:, 2]
    # Falten: unter dem Gürtel fallend, darüber gerafft, an den Armlöchern gezogen
    h = sk.falten_haengen(P, (0, -0.012), 9, 0.0040, TA - 0.005, 0.50, 0.5, 3)
    h += sk.falten_haengen(P * [1, 1, -1], (0, -0.012), 17, 0.0050, -(TA + 0.085), -(TA + 0.008), 0.6, 5) * (z > TA) * sk.weich(np.abs(P[:, 0]), 0.02, 0.05)
    for s in (1, -1):
        h += sk.falten_zug(P, (s * 0.112, -0.055, 0.735), (s * 0.055, -0.115, 0.645), 0.034, 0.0030, 3, 0.8, 4 + s)
        h += sk.falten_zug(P, (s * 0.112, 0.045, 0.745), (s * 0.045, 0.070, 0.660), 0.036, 0.0032, 3, 0.8, 8 + s)
        h += sk.falten_zug(P, (s * 0.100, 0.010, 0.835), (s * 0.055, 0.060, 0.780), 0.030, 0.0025, 2, 0.8, 12 + s)
    h += 0.0022 * sk.rauschen(P, 13, 2, 9)
    sk.verschieben(o, h)
    # vordere Kanten: leicht nach außen gerollt und wellig
    P = szene.punkte(o)
    k = sk.weich(np.abs(P[:, 0]), 0.075, 0.03) * (P[:, 1] < -0.03)
    ab = 1 - sk.maske_band(P[:, 2], TA - 0.012, TA + 0.012, 0.02)
    P[:, 1] -= k * ab * (0.005 + 0.006 * sk.rauschen(np.c_[np.sign(P[:, 0]) * 3, 0 * k, P[:, 2]], (1, 1, 17), 2, 2))
    szene.setze_punkte(o, P)
    taille(o, (0, -0.012), TA - 0.002)
    P = szene.punkte(o)                     # unter der Brust staucht der Schnitt den Stoff zusammen: diese Knitterstelle ausstreichen
    k = np.clip(1.6 * sk.maske_kugel(P * np.where(P[:, :1] < 0, [[-1, 1, 1]], [[1, 1, 1]]), (0.055, -0.118, 0.695), (0.058, 0.050, 0.050), 0.45), 0, 1)[:, None]
    from scipy.spatial import cKDTree
    sk.glaetten(o, 110, 0.6, formtreu=False)
    P[:, 2] = P[:, 2] * (1 - k[:, 0]) + szene.punkte(o)[:, 2] * k[:, 0]      # zuerst die übereinander geschobenen Reihen der Höhe nach verteilen
    for s in (1, -1):                       # dann eine örtliche Ausgleichsebene durch die Nachbarn: glättet auch bis an die Vorderkante, ohne sie zu verziehen
        i = np.nonzero((P[:, 0] * s > 0) & (P[:, 1] < -0.055) & (np.abs(P[:, 2] - 0.70) < 0.11))[0]
        baum = cKDTree(P[i][:, [0, 2]])
        for j in i[k[i, 0] > 0]:
            n = i[baum.query_ball_point(P[j, [0, 2]], 0.030)]
            d = P[n][:, [0, 2]] - P[j, [0, 2]]
            w = np.exp(-(d ** 2).sum(1) / 0.013 ** 2)
            A = np.c_[np.ones(len(n)), d]
            P[j, 1] = P[j, 1] * (1 - k[j, 0]) + k[j, 0] * np.linalg.solve(A.T @ (A * w[:, None]) + np.eye(3) * 1e-9, A.T @ (w * P[n, 1]))[0]
    szene.setze_punkte(o, P)
    sichern('a_weste_roh', o)


TA = 0.600   # Höhe des Gürtels


def guertel():
    """Breiter Ledergürtel mit Eisenschnalle und hängendem Riemenende."""
    we, he = holen('a_weste_roh')['weste'], holen('a_hemd_roh')['hemd']
    ho = holen('a_hose_roh')['hose']
    M = np.array([0, -0.012, TA])
    kipp = lambda w: -0.004 * np.cos(w) + 0.0012 * np.sin(3 * w + 1)  # noqa: E731  vorn etwas tiefer
    o, L, R = ringband([we, he, ho], M, (0, 0, 1), (0, -1, 0), 0.025, 0.0036, 0.0002, 260, 17, 0.12, 'guertel', 0.3, 5.0, kipp)
    sp = np.linspace(0, 260, 22, endpoint=False).astype(int)
    form = zusammen('guertel', raster(o, 260, (18, 32), sp), raster(o, 260, (32, 33, 6), sp))   # Außenseite und Oberkante getrennt (scharfe Kante)
    q = szene.punkte(form) - M
    q[:, :2] *= 1 + 0.0014 / np.linalg.norm(q[:, :2], axis=1)[:, None]
    szene.setze_punkte(form, q + M)
    P = szene.punkte(o)
    mitte = np.vstack([L, L[:1]])
    for dz in (-0.0092, 0.0092):
        sk.verschieben(o, sk.naht(P, mitte + [0, 0, dz], 0.0012, 0.0007, 0.0055))
    # Riemenende: durch die Schlaufe gezogen, hängt vorn herunter
    v = lambda w: np.array([np.interp(w, np.linspace(0, 2 * np.pi, 260, endpoint=False), L[:, i], period=2 * np.pi) for i in range(3)])  # noqa: E731
    r = lambda w: np.array([np.sin(-w), -np.cos(w), 0.0])  # noqa: E731
    # Winkel 0 = vorn; positive Winkel laufen zu seiner rechten Seite (x < 0)
    s = 1 if L[20][0] > 0 else -1
    kn = 0.10
    w = [kn, kn + 0.12, kn + 0.26, kn + 0.36]
    pk, no = [], []
    for i, x in enumerate(w):
        n = L[int(round(x / (2 * np.pi) * 260))] - M
        n[2] = 0
        n /= np.linalg.norm(n)
        pk.append(v(x) + n * (0.0035 + 0.002 * i))
        no.append(n)
    n = no[-1]
    t = np.array([s * 1.0, 0.25, 0.0])
    pk += [pk[-1] + t * 0.008 + n * 0.003 + [0, 0, -0.010], pk[-1] + t * 0.010 + n * 0.004 + [0, 0, -0.030], pk[-1] + t * 0.009 + n * 0.005 + [0, 0, -0.056]]
    no += [n, n, n]
    Li = formen.kurve(np.array(pk), 60)
    Ni = np.stack([np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(no)), np.array(no)[:, i]) for i in range(3)], 1)
    zunge = riemen(Li, Ni, 0.021, 0.0030, 'zunge', 0.15, 13, 0.016)
    zunge_form = raster(zunge, 26, (0, 12, 24, 35, 45, 59), (0, 12, 13, 25), (True, True), 'zunge')
    lz = Li[34:56:7]
    P = szene.punkte(zunge)
    for q in lz:  # Löcher
        sk.verschieben(zunge, -0.0016 * np.exp(-(np.linalg.norm(P - q, axis=1) / 0.0014) ** 2))
    # Schnalle: geschmiedeter Rahmen mit Dorn
    c = v(0.0)
    n = np.array([0, -1.0, 0])
    e = 0.0165
    ra = [(-e * 0.86, -e), (0, -e * 1.06), (e * 0.86, -e), (e * 0.95, 0), (e * 0.86, e), (0, e * 1.06), (-e * 0.86, e), (-e * 0.95, 0)]
    nn = 96
    q = formen.kurve(np.array([(x, 0, z) for x, z in ra + ra[:1]]), nn + 1)[:-1]
    rahmen = sk.wulst(q + c + n * 0.0050, 0.0030, True, 'rahmen', 0.8, None, 12)
    dorn = sk.wulst(formen.kurve(c + np.array([(-e * 0.9, -0.0065, 0), (0, -0.0085, 0.0004), (e * 0.98, -0.0088, 0)]), 20), np.linspace(0.0023, 0.0014, 20), False, 'dorn', 1, None, 10)
    material.zuweisen(o, material.leder('#4a2c18', schmutz=0.15, name='guertelleder'))
    material.zuweisen(zunge, o.data.materials[0])
    st = material.stahl('#8d8b86', rost=0.5, name='schnalle')
    material.zuweisen(rahmen, st)
    material.zuweisen(dorn, st)
    lr = raster(rahmen, 12, np.arange(0, 97, 12), range(0, 12, 4), name='rahmen')
    sichern('a_guertel_form', form, zunge_form, lr)
    sichern('a_guertel', o, zunge, rahmen, dorn)


def tasche():
    """Gürteltasche aus dickem Leder mit Klappe, Naht und Knebel; an der rechten Hüfte. Dazu ein Messer in der Scheide links."""
    gu = holen('a_guertel')['guertel']
    we = holen('a_weste_roh')['weste']
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    baum = BVHTree.FromPolygons(szene.punkte(we).tolist(), szene.dreiecke(we).tolist())

    def ort(winkel, z):
        r = np.array([np.sin(winkel), -np.cos(winkel), 0])
        t = baum.ray_cast(Vector(np.array([0, -0.012, z]) + r * 0.4), Vector(-r), 0.4)
        return np.array(t[0]) if t[0] is not None else np.array([0, -0.012, z]) + r * 0.13, r
    p0, r = ort(-0.95, 0.56)
    p1, _ = ort(-0.95, 0.525)
    x = np.array([-r[1], r[0], 0.0])   # quer
    b, h, t = 0.034, 0.040, 0.017   # halbe Breite, halbe Höhe, halbe Tiefe
    # Beutel: unten bauchig, oben schmaler
    m = np.array([p0[0], p0[1], 0.5555]) + r * (t * 0.8)
    M = np.stack([x, r, [0, 0, 1.0]], 1)

    def f(P):
        q = (P - m) @ M
        zz = q[:, 2] / h
        bb = b * (0.93 + 0.10 * np.clip(-zz, -1, 1)) - 0.010
        tt = t * (0.80 + 0.45 * np.clip(-zz + 0.1, 0, 1)) - 0.008
        d = np.abs(q) - np.c_[bb, tt, np.full(len(q), h - 0.012)]
        return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - 0.010
    beutel = formen.Form(f, m - 0.08, m + 0.08).netz('beutel', 0.0016)
    P = szene.punkte(beutel)
    q = (P - m) @ M
    # Seitennaht rundherum (Keder) und Dellen
    hh = 0.0022 * np.exp(-((q[:, 1] - 0.002) / 0.0018) ** 2) * (np.abs(q[:, 0]) > b * 0.72) + 0.0022 * np.exp(-((q[:, 1] - 0.002) / 0.0018) ** 2) * (q[:, 2] < -h * 0.75)
    hh += 0.0016 * sk.rauschen(P, 38, 2, 3)
    sk.verschieben(beutel, hh)
    # Klappe: Fläche über der Vorderseite
    n1, n2 = 60, 70
    u, v = np.meshgrid(np.linspace(-1, 1, n1), np.linspace(0, 1, n2), indexing='ij')
    prof = formen.kurve([(-0.012, h - 0.004, 0), (-0.006, h + 0.0035, 0), (t * 0.75, h + 0.002, 0), (t * 1.12, h - 0.012, 0), (t * 1.30, h - 0.034, 0), (t * 1.40, h - 0.052, 0)], n2)
    yy, zz = prof[:, 0][None] * np.ones((n1, 1)), prof[:, 1][None] * np.ones((n1, 1))
    rund = 0.020 * np.abs(u) ** 2.6 * sk.weich(v, 0.4, 1.0)
    zz = zz + rund
    xx = u * b * (1.0 + 0.06 * v)
    yy = yy - 0.005 * u ** 2 * v
    G = m + xx[..., None] * x + yy[..., None] * r + zz[..., None] * np.array([0, 0, 1.0])
    klappe = formen.ringe('klappe', G, um=False)
    P = szene.punkte(klappe)
    rand = rand_abstand(klappe)
    sk.verschieben(klappe, -0.0009 * np.exp(-((rand - 0.0042) / 0.0009) ** 2) + 0.0012 * sk.rauschen(P, 30, 2, 5))
    if szene.normalen(klappe)[len(P) // 2 + 30] @ r < 0:
        klappe.data.flip_normals()
    sk.dicke(klappe, 0.0026)
    k = m + r * (t * 1.40 + 0.002) + [0, 0, h - 0.043]
    knebel = sk.wulst(np.array([k - x * 0.009, k, k + x * 0.009]) + r * 0.002, np.array([0.0022, 0.0034, 0.0022]), False, 'knebel', 1, None, 12)
    # Schlaufen über den Gürtel
    teile = [beutel, klappe]
    for sx in (-0.6, 0.6):
        c = m + x * (b * sx)
        o, _, _ = anziehen(gu, np.array([c + [0, 0, 0.045]]))
        yb = (o[0] - c) @ r + 0.0045
        l = formen.kurve([c + r * (t * 0.2) + [0, 0, h - 0.004], c + r * yb + [0, 0, h + 0.002], c + r * (yb + 0.001) + [0, 0, h + 0.012], c + r * yb + [0, 0, h + 0.026], c + r * (yb - 0.010) + [0, 0, h + 0.030]], 40)
        teile.append(riemen(l, np.tile(r, (40, 1)), 0.0095, 0.0024, 'schlaufe', 0.2, 9))
    le = material.leder('#6a4122', schmutz=0.2, name='taschenleder')
    for o in teile:
        material.zuweisen(o, le)
    material.zuweisen(knebel, material.holz('#8c7350', name='knebelholz'))
    ta = zusammen('tasche', *teile, knebel)
    # Messer: Scheide aus dunklem Leder, Holzgriff
    p0, r = ort(1.85, 0.56)
    x = np.array([-r[1], r[0], 0.0])
    d = np.array([0, 0, -1.0]) + x * -0.18
    d /= np.linalg.norm(d)
    o_ = p0 + r * 0.008 + [0, 0, 0.034]
    br = np.cross(r, d)
    ks = []
    for tt, a, c in ((0, 0.0085, 0.0045), (0.004, 0.0095, 0.0052), (0.008, 0.0088, 0.0048), (0.040, 0.0080, 0.0042), (0.070, 0.0062, 0.0036), (0.083, 0.0040, 0.0030), (0.087, 0.0015, 0.0015)):
        ks.append(formen.ring(o_ + d * tt, a, c, 40, d, r, 2.4))
    scheide = formen.aussen_richten(formen.ringe('scheide', ks, True, True))
    szene.unterteilen(scheide, 1)
    gr = []
    for tt, a, c in ((0.0, 0.0050, 0.0040), (0.004, 0.0062, 0.0044), (0.016, 0.0052, 0.0042), (0.030, 0.0058, 0.0044), (0.040, 0.0070, 0.0050), (0.0445, 0.0052, 0.0040), (0.0455, 0.002, 0.002)):
        gr.append(formen.ring(o_ - d * (tt - 0.001), a, c, 36, -d, r))
    griff = formen.aussen_richten(formen.ringe('griff', gr, True, True))
    szene.unterteilen(griff, 1)
    material.zuweisen(scheide, material.leder('#3a2416', name='scheidenleder'))
    material.zuweisen(griff, material.holz('#5d3b20', name='griffholz'))
    me = zusammen('messer', scheide, griff)
    sichern('a_tasche', ta, me)


def struempfe():
    """Gestrickte Wollstrümpfe: feine Rippen, an Knöchel und Wade verrutscht; darüber das Strumpfband."""
    g = g_()

    def f(P):
        a = np.maximum(beinlage(P, g, 'l')[0], beinlage(P, g, 'r')[0])
        return np.minimum((a - 0.95) * 0.24, P[:, 2] - 0.012)
    o = zuschnitt(f, 'strumpf', 3)
    aufblasen(o, np.full(len(o.data.vertices), 0.0035), 3)
    P = szene.punkte(o)
    h = np.zeros(len(P))
    for s, x in (('l', 1), ('r', -1)):
        kn, kn2 = g[f'{s}-knee'], g[f'{s}-ankle']
        u = (kn2 - kn) / np.linalg.norm(kn2 - kn)
        m = P[:, 0] * x > 0
        h += m * sk.falten_stauch(P, kn2 + [0, 0, 0.026], u, 0.050, 0.0058, 5, None, 0.9, 3 + x)
        h += m * sk.falten_stauch(P, kn + u * 0.075, u, 0.045, 0.0030, 4, None, 1.0, 7 + x)
    h += 0.0012 * sk.rauschen(P, 24, 2, 2)
    sk.verschieben(o, h)
    sichern('a_strumpf_roh', o)


def schuhe():
    """Derbe Lederschuhe: stumpfe Kappe, Lasche, Riemen mit Schleife, dicke Sohle mit Absatz."""
    g = g_()
    hs = holen('koerper')['hilfshaut']
    aus = []
    for s, x in (('l', 1), ('r', -1)):
        kn = g[f'{s}-ankle']
        f = lambda P: np.minimum(np.where(P[:, 0] * x > 0, 1.0, -1.0), 0.058 + 0.10 * np.clip(P[:, 1] - 0.0, 0, 1) - 0.12 * np.clip(-P[:, 1] - 0.03, 0, 0.03) - P[:, 2])  # noqa: E731,B023
        o = zuschnitt(f, f'schuh_{s}', 3, hs)
        P = szene.punkte(o)
        # Fußachse
        zeh = g[f'{s}-toe-2-4']
        a = zeh - kn
        a[2] = 0
        a /= np.linalg.norm(a)
        q = np.array([-a[1], a[0], 0])
        l = (P - kn) @ a
        b = (P - kn) @ q
        lmax = l.max()
        # Kappe stumpf und hoch, Spann höher, unten Platz für die Sohle
        vorn = sk.weich(l, lmax - 0.055, lmax - 0.008)
        P = P + q * (b * 0.07 * vorn + 0.0014 * np.sign(b) * vorn)[:, None] + a * (0.0055 * vorn)[:, None]
        P[:, 2] = P[:, 2] + 0.0060 * sk.weich(P[:, 2], 0.0, 0.02) * vorn + 0.005
        szene.setze_punkte(o, P)
        aufblasen(o, np.full(len(P), 0.0042), 12)
        P = szene.punkte(o)
        l, b = (P - kn) @ a, (P - kn) @ q
        lb = 0.055   # Ballen: hier knickt der Schuh
        ball = kn + a * lb
        h = np.zeros(len(P))
        oben = sk.weich(P[:, 2], 0.012, 0.022)
        for i, dl in enumerate((-0.009, -0.001, 0.008)):   # Gehfalten
            wo = l - lb - dl - 0.004 * np.sin(b * 60 + i) - 0.10 * b * b / 0.02
            h += -0.0020 * np.exp(-(wo / 0.0022) ** 2) + 0.0009 * np.exp(-((wo - 0.004) / 0.0022) ** 2)
        h *= oben * sk.weich(np.abs(b), 0.034, 0.015)
        # Kappennaht und Fersennaht
        kap = np.abs(l - (lmax - 0.030 + 0.012 * (np.abs(b) / 0.03) ** 2))
        h += -0.0010 * np.exp(-(kap / 0.0012) ** 2) + 0.0008 * sk.weich(l - (lmax - 0.030 + 0.012 * (np.abs(b) / 0.03) ** 2), -0.0005, 0.0010)
        seite = np.abs(l + 0.012 - 0.55 * (P[:, 2] - 0.02))
        h += oben * (-0.0010 * np.exp(-(seite / 0.0012) ** 2) + 0.0009 * sk.weich(-(l + 0.012 - 0.55 * (P[:, 2] - 0.02)), -0.0005, 0.0010))
        h += 0.0011 * sk.rauschen(P, 30, 3, 3 + x)
        rd = rand_abstand(o)
        h += 0.0016 * np.exp(-((rd - 0.002) / 0.002) ** 2)
        sk.verschieben(o, h)
        sk.dicke(o, 0.0026, nach_aussen=1)
        # Sohle: Umriss von oben, leicht größer, mit Absatz
        P = szene.punkte(o)
        u = P[P[:, 2] < 0.024]
        w = np.arctan2((u - kn) @ q, (u - kn) @ a - 0.031)
        r = np.hypot((u - kn) @ q, (u - kn) @ a - 0.031)
        n = 144
        ww = np.linspace(-np.pi, np.pi, n, endpoint=False)
        R = np.array([r[np.abs((w - t + np.pi) % (2 * np.pi) - np.pi) < 0.06].max() for t in ww])
        from scipy.ndimage import gaussian_filter1d
        R = gaussian_filter1d(R, 1.6, mode='wrap') + 0.0014
        um = kn * [1, 1, 0] + a * 0.031 + np.outer(np.cos(ww) * R, a) + np.outer(np.sin(ww) * R, q)
        L = (um - kn) @ a
        gelenk = 0.0075 * sk.maske_band(L, -0.006, 0.034, 0.005)   # Hohlraum vor dem Absatz
        ks = []
        for z_, e in ((0.0, -0.0010), (0.0008, 0.0), (0.0065, 0.0006), (0.0072, -0.0003), (0.0080, 0.0006), (0.0125, 0.0002), (0.0145, -0.0020), (0.0160, -0.0070)):
            p = um + (um - um.mean(0)) / np.linalg.norm(um - um.mean(0), axis=1)[:, None] * e
            p[:, 2] = np.maximum(z_, gelenk + z_ * 0.55)
            ks.append(p)
        so = formen.aussen_richten(formen.ringe(f'sohle_{s}', ks, True, True))
        af = a * 0.88
        # Lasche und Riemen über dem Spann
        teile = []
        O = lambda pts, ab: linie_auf(o, pts, 40, ab)  # noqa: E731,B023
        sp = kn + af * 0.030 + [0, 0, 0.012]
        n1, n2 = 24, 40
        l0 = formen.kurve([kn + af * 0.050 + [0, 0, 0.02], kn + af * 0.034 + [0, 0, 0.03], kn + af * 0.026 + [0, 0, 0.042], kn + af * 0.030 + [0, 0, 0.056]], n2)
        pl, nl = linie_auf(o, l0, n2, 0.002)
        pl[-14:] = l0[-14:] + af * 0.004
        lasche = riemen(pl, np.tile(a * 0.8 + [0, 0, 0.6], (n2, 1)), 0.030, 0.0026, f'lasche_{s}', 0.1, 15, 0.012)
        teile.append(lasche)
        for sg in (-1, 1):
            pk = [kn + af * -0.006 + q * sg * 0.034 + [0, 0, 0.012], kn + af * 0.012 + q * sg * 0.024 + [0, 0, 0.022], kn + af * 0.030 + q * sg * 0.004 + [0, 0, 0.030]]
            pl, nl = linie_auf(o, pk, 40, 0.0035)
            teile.append(riemen(pl, nl, 0.011, 0.0024, f'riemen_{s}', 0.2, 11, 0.006))
        # Schleife aus Lederband
        c, nn = linie_auf(o, [kn + af * 0.029 + [0, 0, 0.0325], kn + af * 0.030 + [0, 0, 0.0325]], 2, 0.0075)
        c, nn = c[0], (a * 0.75 + np.array([0, 0, 0.65]))
        for sg in (-1, 1):
            schl = formen.kurve([c, c + q * sg * 0.010 + nn * 0.004 + [0, 0, 0.004], c + q * sg * 0.021 + nn * 0.002, c + q * sg * 0.014 - nn * 0.001 + af * 0.004 + [0, 0, -0.005], c + q * sg * 0.002], 26)
            teile.append(sk.wulst(schl, 0.0016, False, 'schleife', 0.6, None, 8))
            ende = formen.kurve([c, c + q * sg * 0.008 + af * 0.008 + [0, 0, -0.004], c + q * sg * 0.013 + af * 0.016 + [0, 0, -0.012]], 16)
            teile.append(sk.wulst(ende, 0.0014, False, 'schleife', 0.6, None, 8))
        teile.append(formen.ellipsoid(c, (0.0035, 0.0030, 0.0030)).netz('knoten', 0.0010))
        ob_, so_ = material.leder('#4b2f1b', schmutz=0.55, name='schuhleder'), material.leder('#2c1d13', schmutz=0.6, name='sohlenleder', glanz=0.1)
        for t in [o] + teile:
            material.zuweisen(t, ob_)
        material.zuweisen(so, so_)
        aus.append(zusammen(f'schuh_{s}', o, *teile))
        aus.append(so)
    sichern('a_schuhe', *aus)


FARBE = dict(hemd='#d9ccab', weste='#64392a', hose='#5d5140', strumpf='#a89c84', band='#6e2f22', knopf='#8f8a80')


def hose_fein():
    """Kniehose fertig nähen: Seitennaht, Hosenlatz mit Knöpfen, Kniebund mit Band, Flicken."""
    g = g_()
    o = holen('a_hose_roh')['hose']
    fein(o, 2)
    P = szene.punkte(o)
    a = np.maximum(beinlage(P, g, 'l')[0], beinlage(P, g, 'r')[0])
    teile = []
    h = sk.knitter(P, 20, 0.0009, 4) + 0.0007 * sk.rauschen(P, 45, 2, 1)
    for s, x in (('l', 1), ('r', -1)):
        k = g[f'{s}-knee']
        L = aussen_linie(o, [k[0], 0.0, 0.59], [k[0], k[1] + 0.005, k[2] - 0.004], (x, 0, 0), 70)
        d, _ = sk.linie_abstand(P, L)
        h += sk.naht(P, L, 0.0022, 0.0013, 0.009) + 0.0007 * sk.weich(P[:, 1] - np.interp(P[:, 2], L[::-1, 2], L[::-1, 1]), 0, 0.0015) * sk.weich(d, 0.008, 0.006)
        # Kniebund
        b = aufnaeher(o, lambda Q: np.minimum(beinlage(Q, g, s)[0] - 1.030, 0.5), 0.0010, 0.0024, f'bund_{s}', 0.0045)  # noqa: B023
        teile.append(b)
        # Band mit Schleife außen
        k2 = g[f'{s}-ankle']
        u = (k2 - k) / np.linalg.norm(k2 - k)
        m = k + (k2 - k) * 0.056
        band, Lb, Rb = ringband(b, m, u, (0, -1, 0), 0.0085, 0.0022, 0.0004, 120, 9, 0.3, f'band_{s}', 0.12, 3)
        i = int(np.argmax(Lb[:, 0] * x - np.abs(Lb[:, 1] - k[1] + 0.02) * 0.8))
        c, n = Lb[i], Rb[i]
        t = np.cross(u, n)
        sch = [band, formen.ellipsoid(c + n * 0.003, (0.0042, 0.0042, 0.0042)).netz('knoten', 0.0012)]
        for sg in (-1, 1):
            q = formen.kurve([c + n * 0.003, c + t * sg * 0.012 + n * 0.006 - u * 0.006, c + t * sg * 0.024 + n * 0.005 - u * 0.002, c + t * sg * 0.018 + n * 0.004 + u * 0.006, c + n * 0.004 + u * 0.001], 30)
            sch.append(riemen(q, np.tile(n * 0.7 + u * 0.7, (30, 1)), 0.0075, 0.0014, 'schlaufe', 0.2, 7))
            q = formen.kurve([c + n * 0.003, c + t * sg * 0.008 + n * 0.006 + u * 0.014, c + t * sg * 0.010 + n * 0.004 + u * 0.034], 20)
            sch.append(riemen(q, np.tile(n, (20, 1)), 0.0080, 0.0012, 'ende', 0.1, 7))
        ba = zusammen(f'bandschleife_{s}', *sch)
        material.zuweisen(ba, material.wolle(FARBE['band'], 'bandstoff'))
        teile.append(ba)
    # Latz vorn mit drei Knöpfen
    latz = aufnaeher(o, lambda Q: np.minimum.reduce([0.012 + 0.10 * np.clip(Q[:, 2] - 0.54, 0, 1) - np.abs(Q[:, 0] + 0.001), np.where(Q[:, 1] < -0.03, 1.0, -1.0), Q[:, 2] - 0.528]), 0.0010, 0.0022, 'latz', 0.0040)
    teile.append(latz)
    P1, N1 = linie_auf(latz, [(-0.001, -0.14, 0.578), (-0.001, -0.14, 0.558), (-0.001, -0.14, 0.540)], 3)
    kn = [knopf(p, [0, -1, 0.05], 0.0046) for p in P1]
    kn = zusammen('hosenknopf', *kn)
    material.zuweisen(kn, material.holz('#7b6446', 'knopfholz'))
    # Flicken am linken Knie, grob angenäht
    kk = g['l-knee']
    fl = aufnaeher(o, lambda Q: np.minimum(np.where(Q[:, 1] < kk[1], 1.0, -1.0), 0.026 - np.max(np.abs((Q - kk - [0.004, 0, 0.036]) @ np.array([[0.96, 0.25], [0, 0], [-0.25, 0.96]]) * [1.0, 0.82]) + 0.0016 * sk.rauschen(Q, 40, 1, 4)[:, None], axis=1)), 0.0010, 0.0018, 'flicken', 0.0030)
    material.zuweisen(fl, material.wolle('#7d6a4a', 'flickenstoff', muster=1.2))
    sk.verschieben(o, h)
    st = material.wolle(FARBE['hose'], 'hosenstoff', schmutz=0.35)
    P = szene.punkte(o)
    a = np.maximum(beinlage(P, g, 'l')[0], beinlage(P, g, 'r')[0])
    szene.merkmal(o, 'fleck', 0.6 * sk.weich(a, 0.82, 1.0) * sk.weich(P[:, 1], 0.0, -0.05) + 0.35 * sk.maske_kugel(P * [1, 1, 1], (0, -0.09, 0.50), 0.05))
    for t in [o, latz] + [t for t in teile if t.name.startswith('bund')]:
        material.zuweisen(t, st)
    sichern('a_hose', o, kn, fl, *teile)


def hemd_fein():
    """Hemd fertig nähen: Knitter, Schulterpasse, Knopfleiste, Schnürung am Hals; Krempel und Kragen aus demselben Leinen."""
    g = g_()
    o = holen('a_hemd_form')['hemd']
    fein(o, 2)
    P = szene.punkte(o)
    h = sk.knitter(P, 26, 0.0011, 4) + 0.0009 * sk.rauschen(P, 38, 2, 1)
    for s, x in (('l', 1), ('r', -1)):
        sh = g[f'{s}-shoulder']
        d = np.abs(P[:, 0] * x - (sh[0] * x + 0.020) - 0.25 * (0.80 - P[:, 2])) + np.where(P[:, 2] < 0.735, 9, 0)
        h += -0.0013 * np.exp(-(d / 0.0014) ** 2) + 0.0008 * np.exp(-((d - 0.003) / 0.0014) ** 2)
    rd = rand_abstand(o)
    vorn = (np.abs(P[:, 0]) < 0.05) & (P[:, 1] < -0.02) & (P[:, 2] > 0.74)
    h += np.where(vorn, saumkante(rd, 0.0060, 0.0011, 0.0010), 0)
    sk.verschieben(o, h)
    # Schnürung: Kordel kreuzweise über den Schlitz
    pk = []
    for i, z in enumerate((0.770, 0.783, 0.796)):
        w = 0.006 + 0.026 * (z - 0.752) / 0.08
        pk.append((z, w))
    schnur = []
    for i in range(2):
        for sg in (-1, 1):
            z0, w0 = pk[i]
            z1, w1 = pk[i + 1]
            p0 = strahl_punkt(o, (sg * (w0 + 0.004), -0.4, z0), (0, 1, 0))[0]
            p1 = strahl_punkt(o, (-sg * (w1 + 0.004), -0.4, z1), (0, 1, 0))[0]
            v = np.array([0, -1.0, 0])
            L = [p0 + v * 0.0004, p0 + (p1 - p0) * 0.15 + v * 0.0026, (p0 + p1) / 2 + v * (0.0030 + 0.0016 * (sg > 0)), p0 + (p1 - p0) * 0.85 + v * 0.0026, p1 + v * 0.0004]
            schnur.append(sk.wulst(formen.kurve(L, 24), 0.00125, False, 'schnur', 1, None, 6))
    for sg in (-1, 1):
        z, w = pk[2]
        L, N = linie_auf(o, [(sg * w, -0.12, z), (sg * (w + 0.002), -0.13, z - 0.012), (sg * (w - 0.004), -0.14, z - 0.036), (sg * (w - 0.002), -0.14, z - 0.062)], 20, 0.0022)
        schnur.append(sk.wulst(formen.kurve(L[::3], 30), 0.00115, False, 'schnur', 1, None, 6))
    schnur = zusammen('schnur', *schnur)
    material.zuweisen(schnur, material.leinen('#9c8a62', 'schnurgarn'))
    sk.dicke(o, 0.0014, nach_aussen=-1)
    kr = holen('a_krempel_roh')
    ka = holen('a_kragen_roh')['kragen']
    we = holen('a_weste_roh')['weste']   # Kragen liegt über der Weste
    n = szene.punkte(ka)
    aussen = sk.weich(np.hypot(n[:, 0], n[:, 1] + 0.004), 0.046, 0.056)
    for _ in range(4):
        sk.anlegen(ka, we, 0.0058, aussen)
        sk.anlegen(ka, o, 0.0050, aussen)
        sk.glaetten(ka, 5, 0.5, formtreu=False)
    sichern('a_kragen_form', szene.kopie(ka, 'kragen'))
    fein(ka, 1)
    P = szene.punkte(ka)
    sk.verschieben(ka, saumkante(rand_abstand(ka), 0.0050, 0.0012, 0.0008) + sk.knitter(P, 40, 0.0006, 2))
    sk.dicke(ka, 0.0020)
    st = material.leinen(FARBE['hemd'], 'hemdleinen', schmutz=0.12)
    for t in [o, ka, *kr.values()]:
        material.zuweisen(t, st)
    P = szene.punkte(o)
    szene.merkmal(o, 'fleck', 0.35 * sk.maske_kugel(np.abs(P), (0.11, 0.0, 0.745), 0.045) + 0.25 * sk.weich(P[:, 2], 0.66, 0.60))
    sichern('a_hemd', o, ka, schnur, *kr.values())


def aermel():
    """Ärmel als eigener Stoffschlauch: Weite und große Falten vom gefallenen Hemd, unter der Achsel enger genäht, innen im Armloch geschlossen."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from scipy.ndimage import gaussian_filter
    from scipy.interpolate import RegularGridInterpolator
    from leicht import randwege
    g = g_()
    h = holen('a_hemd_form')['hemd']
    baum = BVHTree.FromPolygons(szene.punkte(h).tolist(), szene.dreiecke(h).tolist())
    st = material.leinen(FARBE['hemd'], 'hemdleinen', schmutz=0.12)
    nw, nt = 224, 150
    ST, RT = [-1, 0.0, 0.10, 0.24, 0.40, 0.56, 0.72, 0.86, 1.0], 16      # Ringe (0 = Armloch, 1 = im Umschlag) und Teilung der leichten Fassung
    we = holen('a_weste_roh')['weste']
    aus = []
    for s in 'lr':
        a, b = g[f'{s}-shoulder'], g[f'{s}-elbow']
        u = (b - a) / np.linalg.norm(b - a)
        e1 = np.cross(u, [0, 1.0, 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        t = np.linspace(-0.16, 0.95, nt)
        w = np.arange(nw) * 2 * np.pi / nw
        ri = np.cos(w)[:, None] * e1 + np.sin(w)[:, None] * e2
        grenze = np.interp(t, [-0.16, 0.05, 0.35, 0.62, 0.90], [0.052, 0.053, 0.048, 0.043, 0.038])
        r = np.zeros((nt, nw))
        for i in range(nt):
            m = a + (b - a) * t[i]
            for j in range(nw):
                tr = baum.ray_cast(Vector(m), Vector(ri[j]), 0.2)
                r[i, j] = tr[3] if tr[0] is not None else 0.2
            r[i] = np.where(r[i] > grenze[i], grenze[i] + (r[i] - grenze[i]).clip(0, 0.05) * 0.10, r[i])
        r = gaussian_filter(r, (2.5, 3.5), mode=('nearest', 'wrap')) * (1 - 0.14 * sk.weich(t, 0.16, 0.02))[:, None]      # der Ansatz steckt sicher im Armloch

        def schlauch(name, zeilen, spalten, weiter=0.0):
            R = r[np.ix_(zeilen, spalten)] + weiter
            P = (a + (b - a) * t[zeilen][:, None])[:, None] + R[..., None] * ri[spalten][None]
            n, k = len(zeilen), len(spalten)
            ende = a - (b - a) * 0.20
            Q = np.vstack([P.reshape(-1, 3), ende[None]])
            F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
            D = [((j + 1) % k, j, n * k) for j in range(k)]
            o = szene.netz(name, Q, F + D)
            N = szene.normalen(o)[k * (n // 2):k * (n // 2) + k]
            if (N * ri[spalten]).sum() < 0:
                szene.loeschen(o)
                o = szene.netz(name, Q, [f[::-1] for f in F + D])
            o.data.shade_smooth()
            return o
        o = schlauch(f'aermel_{s}', np.arange(nt), np.arange(nw))
        P = szene.punkte(o)
        l = (P - a) @ u / np.linalg.norm(b - a)
        stau = 0.0016 * sk.weich(l, 0.55, 0.80) * np.sin(l * 58 + 2.5 * sk.rauschen(P, 14, 2, 5))    # Stoff staucht sich über dem Umschlag
        sk.verschieben(o, sk.knitter(P, 22, 0.0016, 4) + 0.0008 * sk.rauschen(P, 38, 2, 1) + stau)
        material.zuweisen(o, st)
        szene.merkmal(o, 'fleck', 0.25 * sk.weich(l, 0.70, 0.95))
        # Leichte Fassung: jede Spalte beginnt genau am Armloch der Weste und läuft in gleichen Schritten bis in den Umschlag
        loch = next(q for q in (szene.punkte(we)[np.array(k)] for k in randwege(we)) if (q[:, 0] * (1 if s == 'l' else -1)).min() > 0.05)
        q = loch - a
        l0, w0 = q @ u / np.linalg.norm(b - a), np.arctan2(q @ e2, q @ e1)
        i = np.argsort(w0)
        we_ = np.arange(RT) * 2 * np.pi / RT
        t0 = np.interp(we_, w0[i], l0[i], period=2 * np.pi)
        R_ = RegularGridInterpolator((t, np.r_[w, 2 * np.pi]), np.c_[r, r[:, :1]], bounds_error=False, fill_value=None)
        Q, k_ = [], RT
        for v in ST:
            tt = t0 + (0.93 - t0) * v if v >= 0 else t0 - 0.10
            enger = 1.0
            if v > 0.80:                  # der Stoff bauscht sich über dem Umschlag und verschwindet dann darin – so schneiden sich beide nicht im Zickzack
                tt, enger = np.full(k_, 0.795 if v < 0.9 else 0.90), 0.86 if v < 0.9 else 0.62
            rr = (R_(np.stack([tt, we_], 1)) + 0.0008) * enger
            Q.append(a + (b - a) * tt[:, None] + rr[:, None] * (np.cos(we_)[:, None] * e1 + np.sin(we_)[:, None] * e2))
        k = RT
        F = [(m * k + j, m * k + (j + 1) % k, (m + 1) * k + (j + 1) % k, (m + 1) * k + j) for m in range(len(ST) - 1) for j in range(k)]
        l = szene.netz(f'aermel_{s}', np.concatenate(Q), F)
        if ((szene.normalen(l) * (szene.punkte(l) - a - np.outer((szene.punkte(l) - a) @ u, u))).sum(1)).mean() < 0:
            szene.loeschen(l)
            l = szene.netz(f'aermel_{s}', np.concatenate(Q), [f[::-1] for f in F])
        l.data.shade_smooth()
        aus.append((o, l))
    for (o, _), s in zip(aus, 'lr'):
        o.name = f'aermel_{s}'
    sichern('a_aermel', *[o for o, _ in aus])
    for (o, l), s in zip(aus, 'lr'):
        szene.loeschen(o)
        l.name = f'aermel_{s}'
    sichern('a_aermel_form', *[l for _, l in aus])


def weste_fein():
    """Weste fertig nähen: Nähte, abgesteppte Kanten, Zinnknöpfe, Knopflöcher, Taschenklappen."""
    o = holen('a_weste_roh')['weste']
    fein(o, 2)
    P = szene.punkte(o)
    rd = rand_abstand(o)
    h = 0.0011 * sk.rauschen(P, 34, 3, 6) + saumkante(rd, 0.0075, 0.0011, 0.0008) + sk.knitter(P, 15, 0.0024, 11) * sk.weich(rd, 0.004, 0.02)
    sch = lambda d: -0.0012 * np.exp(-(d / 0.0013) ** 2) + 0.0008 * np.exp(-((d - 0.0028) / 0.0013) ** 2)  # noqa: E731
    h += np.where(P[:, 1] > 0, sch(np.abs(P[:, 0])), 0)                                       # Rückennaht
    h += np.where((np.abs(P[:, 0]) > 0.05) & (P[:, 2] < 0.74), sch(np.abs(P[:, 1] - 0.006)), 0)     # Seitennaht
    h += np.where(P[:, 2] > 0.80, sch(np.abs(P[:, 1] + 0.006)), 0)                                # Schulternaht
    # Knopflöcher (seine linke Seite) und Knöpfe (rechte Seite)
    kn = []
    for i, z in enumerate(np.linspace(0.632, 0.775, 6)):
        spalt = np.interp(z, [0.60, 0.68, 0.76, 0.83], [0.022, 0.026, 0.040, 0.058])
        for weiter in np.arange(0, 0.020, 0.002):      # nicht durch den offenen Spalt auf den Rücken treffen
            c = strahl_punkt(o, (-(spalt + 0.0125 + weiter), -0.4, z), (0, 1, 0))
            if c is not None and c[0][1] < -0.03:
                break
        if c is not None and c[0][1] < -0.03:
            kn.append(knopf(c[0] + c[1] * 0.0003, c[1], 0.0060, 0.0045))
        c = strahl_punkt(o, (spalt + 0.0135, -0.4, z), (0, 1, 0))
        if c is not None:
            q = P - c[0]
            r = np.hypot(q[:, 1] * 0.5, q[:, 2])
            m = (np.abs(q[:, 0]) < 0.0075) & (q[:, 1] > -0.02) & (q[:, 1] < 0.03)
            h += m * (-0.0016 * np.exp(-(r / 0.0007) ** 2) + 0.0010 * np.exp(-((r - 0.0018) / 0.0009) ** 2))
    h *= 1 - 0.9 * sk.maske_band(P[:, 2], TA - 0.013, TA + 0.013, 0.006)   # unter dem Gürtel glatt
    sk.verschieben(o, h)
    klappen = []
    for sg in (1, -1):
        def f(Q):
            w = np.arctan2(Q[:, 0] * sg, -(Q[:, 1] + 0.012))
            x = (w - 1.02) / 0.27
            return np.minimum.reduce([(1 - np.abs(x)) * 0.03, 0.566 - Q[:, 2], Q[:, 2] - (0.546 + 0.004 * np.abs(x) ** 2 - 0.004 * (1 - np.abs(x)))])  # noqa: B023
        k = aufnaeher(o, f, 0.0016, 0.0026, 'klappe_l' if sg > 0 else 'klappe_r', 0.0035)
        klappen.append(k)
    sk.dicke(o, 0.0036, nach_aussen=-1)
    kn = zusammen('zinnknoepfe', *kn)
    material.zuweisen(kn, material.stahl('#a19d92', 'zinn', rost=0.05))
    st = material.wolle(FARBE['weste'], 'westenwolle', schmutz=0.18)
    for t in [o, *klappen]:
        material.zuweisen(t, st)
    sichern('a_weste', o, kn, *klappen)


def struempfe_fein():
    o = holen('a_strumpf_roh')['strumpf']
    g = g_()
    szene.unterteilen(o, 1)
    P = szene.punkte(o)
    h = np.zeros(len(P))
    for s, x in (('l', 1), ('r', -1)):
        a, b = g[f'{s}-knee'], g[f'{s}-ankle']
        u = (b - a) / np.linalg.norm(b - a)
        q = P - a
        q = q - (q @ u)[:, None] * u
        w = np.arctan2(q @ np.cross(u, [0, 1, 0]), q @ [0, 1, 0])
        t = (P - a) @ u
        h += (P[:, 0] * x > 0) * (0.0011 * np.cos(w * 30) + 0.0003 * np.cos(t * 1400))
    sk.verschieben(o, h)
    szene.merkmal(o, 'fleck', 0.5 * sk.weich(P[:, 2], 0.13, 0.05))
    material.zuweisen(o, material.wolle(FARBE['strumpf'], 'strumpfwolle', muster=1.0, schmutz=0.4))
    sichern('a_strumpf', o)


def hut():
    """Breitkrempiger Filzhut: eingedrückte Krone, wellige Krempe, Kordel als Hutband. Sitzt leicht schräg."""
    hin, _ = K.kopfmass()
    c = hin([0, -0.026, 0.9605])
    m, n = 120, 240
    # Querschnitt von der Mitte oben bis zum Krempenrand und auf der Unterseite zurück (Anteil am Radius, Höhe)
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)   # 0 = vorn
    kopf_x, kopf_y = 0.0575, 0.0700
    oben = [(0.02, 0.0760), (0.30, 0.0755), (0.55, 0.0725), (0.74, 0.0655), (0.86, 0.0540), (0.93, 0.0360), (0.98, 0.0130), (1.02, 0.0025), (1.10, -0.0010)]
    kr = formen.kurve([(a, h, 0) for a, h in oben], m)
    aussen = np.linspace(0, 1, 40)[1:]
    ringe = []
    aus_rad = np.array([1.0 + 0.10 * np.cos(2 * w) + 0.05 * np.cos(w)])[0]
    welle = lambda t: t ** 1.5 * (-0.0085 + 0.0060 * np.cos(w - 0.5) + 0.0050 * np.cos(2 * w + 2.2) + 0.0050 * np.sin(3 * w + 1.0) + 0.0022 * np.sin(5 * w))  # noqa: E731
    BR = 0.054
    for a, h, _ in kr:
        x, y = kopf_x * a * np.sin(w), -kopf_y * a * np.cos(w)
        ringe.append(np.stack([x, y, np.full(n, h)], 1))
    rx, ry = kopf_x * 1.10, kopf_y * 1.10
    for t in aussen:
        r = BR * t * aus_rad
        x, y = (rx + r) * np.sin(w), -(ry + r) * np.cos(w)
        ringe.append(np.stack([x, y, -0.001 - 0.004 * np.sin(np.pi * t) + welle(t)], 1))
    # Kante und Unterseite
    letzt = ringe[-1]
    d = 0.0040
    for f_, z in ((0.0022, -0.0010), (0.0022, -0.0030), (-0.0005, -d)):
        r = BR * aus_rad + f_
        ringe.append(np.stack([(rx + r) * np.sin(w), -(ry + r) * np.cos(w), letzt[:, 2] + z], 1))
    for t in aussen[::-1][1:]:
        r = BR * t * aus_rad
        ringe.append(np.stack([(rx + r) * np.sin(w), -(ry + r) * np.cos(w), -0.001 - 0.004 * np.sin(np.pi * t) + welle(t) - d], 1))
    for a, h in ((1.03, -0.002), (0.97, 0.004), (0.94, 0.010), (0.90, 0.016)):
        ringe.append(np.stack([kopf_x * a * np.sin(w), -kopf_y * a * np.cos(w), np.full(n, h)], 1))
    o = formen.aussen_richten(formen.ringe('hut', ringe, False, True))
    P = szene.punkte(o)
    ob_ = sk.weich(P[:, 2], 0.028, 0.055) * (np.hypot(P[:, 0] / kopf_x, P[:, 1] / kopf_y) < 1.05)
    # Kniff oben (längs), zwei Dellen vorn, eine Beule hinten
    # Krone sackt in sich zusammen: eine schräge weiche Mulde, vorn eingegriffen, hinten eine Falte
    P[:, 2] -= ob_ * 0.013 * np.exp(-((P[:, 0] - 0.35 * P[:, 1] + 0.004) / 0.026) ** 2) * sk.weich(P[:, 1], 0.055, 0.0)
    for m_, r_, v_ in (((0.040, -0.040, 0.052), (0.028, 0.026, 0.026), (-0.0075, 0.0060, -0.002)), ((-0.034, -0.050, 0.056), (0.024, 0.024, 0.022), (0.0050, 0.0055, -0.001)), ((-0.050, 0.030, 0.040), (0.024, 0.035, 0.020), (0.0070, -0.002, 0))):
        P += (sk.maske_kugel(P, m_, r_) * ob_)[:, None] * np.array(v_)
    P[:, 1] += ob_ * 0.0045 * np.exp(-((P[:, 2] - 0.036 - 0.10 * P[:, 0]) / 0.006) ** 2) * sk.weich(P[:, 1], -0.01, -0.05)
    P[:, 0] += ob_ * 0.007 * sk.maske_kugel(P, (0.05, 0.03, 0.05), 0.035)
    P += ob_[:, None] * 0.0035 * np.stack([sk.rauschen(P, 22, 2, i) for i in (1, 2, 3)], 1)
    szene.setze_punkte(o, P)
    R = formen.drehung('x', -8) @ formen.drehung('y', 4)
    # Leichte Form: Krone mit Ringen dort, wo sie sich rundet; Krempe außen dichter geteilt, als eine Lage mit dicker Kante
    P = szene.punkte(o)
    ring = lambda z, k: P[z * n + np.linspace(0, n, k, endpoint=False).astype(int)]  # noqa: E731
    form = ringnetz([ring(3, 9), *[ring(z, 28) for z in (26, 44, 56, 68, 84, 102, 119)], ring(137, 28), ring(158, 42), ring(161, 42)], (True, False), 'hut')
    szene.setze_punkte(form, szene.punkte(form) * K.KOPF @ R.T + c)
    fern = raster(o, n, [0, 74, 119, 158, 201], np.linspace(0, n, 12, endpoint=False).astype(int), (True, False), 'hut_fern')
    szene.setze_punkte(fern, szene.punkte(fern) * K.KOPF @ R.T + c)
    sichern('a_hut_form', form, fern)
    fein(o, 1)
    P = szene.punkte(o)
    r = np.hypot(P[:, 0] / (rx + BR * 1.1), P[:, 1] / (ry + BR * 1.1))
    h = 0.0012 * sk.rauschen(P, 48, 3, 2) + 0.0016 * sk.rauschen(P, (12, 12, 12), 2, 5) * sk.weich(r, 0.55, 0.9)
    sk.verschieben(o, h)
    szene.merkmal(o, 'fleck', 0.35 * sk.maske_band(P[:, 2], 0.004, 0.020, 0.006) * sk.rauschen(P, 30, 2).clip(0, 1) + 0.18 * sk.weich(r, 0.8, 1.0))
    # Hutband: gedrehtes, verblichenes Tuch mit Knoten
    ks = []
    for z_, a in ((0.0020, 1.030), (0.0022, 1.062), (0.0050, 1.075), (0.0085, 1.066), (0.0105, 1.050), (0.0110, 1.000)):
        ks.append(np.stack([kopf_x * a * np.sin(w), -kopf_y * a * np.cos(w), z_ + 0.0012 * np.sin(2 * w + 1)], 1))
    ba = formen.ringe('hutband', ks)
    formen.aussen_richten(ba)
    kno = [ba]
    p = np.array([kopf_x * 1.06 * np.sin(1.35), -kopf_y * 1.06 * np.cos(1.35), 0.0095])
    q = np.array([np.sin(1.35), -np.cos(1.35), 0])
    t_ = np.array([-q[1], q[0], 0])
    kno.append(formen.ellipsoid(p + q * 0.002, (0.0065, 0.0065, 0.0070)).netz('k', 0.0014))
    for sg, l in ((1, 0.024), (-1, 0.018)):
        L = formen.kurve([p + q * 0.002, p + q * 0.006 - t_ * 0.010 * sg + [0, 0, -0.001], p + q * (0.007 + l * 0.35) - t_ * l * sg + [0, 0, -0.004]], 20)
        kno.append(riemen(L, np.tile(q + [0, 0, 0.6], (20, 1)), 0.0085, 0.0016, 'e', 0.1, 7))
    ba = zusammen('hutband', *kno)
    fein(ba, 1)
    P_ = szene.punkte(ba)
    w_ = np.arctan2(P_[:, 0] / kopf_x, -P_[:, 1] / kopf_y)
    sk.verschieben(ba, 0.0011 * np.sin(w_ * 34 + P_[:, 2] * 500) + 0.0007 * sk.rauschen(P_, 60, 2, 1))
    material.zuweisen(ba, material.leinen('#8a6f4e', 'hutbandtuch', schmutz=0.3))
    material.zuweisen(o, material.filz('#4a392c', 'hutfilz', schmutz=0.15))
    # aufsetzen: leicht nach hinten und zur Seite gekippt
    for t in (o, ba):
        szene.setze_punkte(t, szene.punkte(t) * K.KOPF @ R.T + c)
    sichern('a_hut', o, ba)


def werkzeug_lage():
    """Griffpunkt, Stielrichtung und Handrichtung der rechten Hand (aus dem Skelett)."""
    a = holen('koerper')['skelett']
    b = a.data.bones['werkzeug_r']
    p, u = np.array(b.head_local), np.array(b.tail_local) - np.array(b.head_local)
    fl = K._handflaeche(g_(), 'r')
    return p, u / np.linalg.norm(u), fl


def axt():
    """Fällaxt: geschmiedetes Blatt mit Bart und Schneide, geschwungener Eschenstiel, Keil im Auge. Eigene Koordinaten:
    Stiel entlang z (Griffpunkt der rechten Hand bei 0, Blatt oben), Schneide zeigt nach −y."""
    # Stiel
    n = 48
    zz = np.linspace(-0.090, 0.345, 70)
    ks = []
    for z in zz:
        t = (z + 0.09) / 0.435
        y = 0.010 * np.sin(t * np.pi * 1.6 + 0.3) - 0.004
        a = 0.0098 + 0.0022 * np.exp(-((t - 0.02) / 0.05) ** 2) + 0.0008 * np.cos(t * 9)
        b = a * (0.70 if t < 0.86 else 0.62)
        ks.append(formen.ring((0, y, z), b, a, n, (0, 0, 1), (0, -1, 0), 2.3))
    ks = [formen.ring((0, 0.0, -0.0935), 0.004, 0.006, n)] + ks + [formen.ring((0, ks[-1][:, 1].mean(), 0.3462), 0.004, 0.007, n)]
    st = formen.aussen_richten(formen.ringe('stiel', ks, True, True))
    lst = [raster(st, 48, z, x, (True, True), 'stiel') for z, x in (((1, 14, 32, 52, 70), range(0, 48, 8)), ((1, 70), range(0, 48, 12)))]
    szene.unterteilen(st, 1)
    P = szene.punkte(st)
    sk.verschieben(st, 0.0005 * sk.rauschen(P, (60, 60, 14), 3, 2))
    szene.merkmal(st, 'fleck', 0.35 * sk.maske_band(P[:, 2], -0.06, 0.06, 0.03) * (0.5 + 0.5 * sk.rauschen(P, 40, 2)).clip(0, 1))
    y0 = 0.010 * np.sin(0.93 * np.pi * 1.6 + 0.3) - 0.004
    # Blatt: Querschnitte von der Nackenseite (hinten) zur Schneide (vorn)
    zb = 0.316
    schnitte = [  # y, unten, oben, halbe Dicke
        (0.0290, -0.0135, 0.0135, 0.0050), (0.0280, -0.0150, 0.0150, 0.0082), (0.0200, -0.0155, 0.0155, 0.0100), (0.0100, -0.0160, 0.0158, 0.0122), (0.0, -0.0170, 0.0160, 0.0130),
        (-0.0100, -0.0170, 0.0158, 0.0112), (-0.0200, -0.0160, 0.0156, 0.0078), (-0.0340, -0.0190, 0.0170, 0.0054), (-0.0480, -0.0290, 0.0205, 0.0038), (-0.0600, -0.0400, 0.0245, 0.0027),
        (-0.0660, -0.0440, 0.0265, 0.0021), (-0.0715, -0.0465, 0.0278, 0.0008), (-0.0730, -0.0470, 0.0280, 0.0002)]
    Y = np.array(schnitte)
    fy = np.linspace(0, 1, 90)
    from scipy.interpolate import PchipInterpolator
    q = PchipInterpolator(np.linspace(0, 1, len(Y)), Y)(fy)
    m = 80
    ks = []
    w = np.linspace(0, 2 * np.pi, m, endpoint=False)
    for y, u, o_, d in q:
        c, s = np.cos(w), np.sin(w)
        k = (np.abs(c) ** 5 + np.abs(s) ** 5) ** (-0.2)
        z = (u + o_) / 2 + (o_ - u) / 2 * s * k
        # Schneide ist gebogen: oben und unten weiter hinten
        rel = (z - 0.5 * (u + o_)) / max((o_ - u) / 2, 1e-6)
        bog = 0.009 * sk.weich(-y, 0.045, 0.073) * rel ** 2
        ks.append(np.stack([d * c * k, np.full(m, y) + bog, z], 1) + [0, y0, zb])
    bl = formen.aussen_richten(formen.ringe('blatt', ks, True, True))
    ecke = [7, 13, 27, 33, 47, 53, 67, 73]
    lbl = [raster(bl, m, z, x, (True, True), 'blatt') for z, x in (((0, 14, 44, 66, 80, 89), ecke), ((0, 54, 89), (10, 30, 50, 70)))]
    P = szene.punkte(bl)
    yy = P[:, 1] - y0
    h = 0.0011 * sk.rauschen(P, 70, 2, 3) * sk.weich(yy, -0.062, -0.045) + 0.0005 * sk.rauschen(P, 160, 2, 5)
    h -= 0.0012 * np.exp(-((yy + 0.0585 + 0.0) / 0.0009) ** 2) * 0.5
    h -= 0.0010 * np.exp(-(np.hypot(yy + 0.034, P[:, 2] - zb - 0.002) / 0.0035 - 1) ** 2 / 0.03) * 0.8   # Schmiedezeichen
    sk.verschieben(bl, h)
    blank = sk.weich(yy + 0.0006 * sk.rauschen(P, 120, 2, 1), -0.0560, -0.0600)
    szene.merkmal(bl, 'tonung', np.ones((len(P), 3)) * (0.42 + 0.68 * blank)[:, None] * [1.0, 0.99, 0.97])
    keil = formen.quader((0, y0, 0.3345), (0.0022, 0.0100, 0.0030), 0.0008).netz('keil', 0.0010)
    material.zuweisen(st, material.holz('#a3794a', 'eschenholz', schmutz=0.1))
    material.zuweisen(bl, material.stahl('#a59d90', 'axtstahl', rost=0.45))
    material.zuweisen(keil, material.stahl('#7d7a75', 'keil', rost=0.6))
    # in die rechte Hand legen: Stiel entlang des Werkzeug-Knochens, Schneide in Richtung der Knöchel (Schlagrichtung)
    p, u, fl = werkzeug_lage()
    vorn = np.cross(u, fl)
    g = g_()
    if vorn @ (g['r-finger-3-2'] - g['r-hand']) < 0:
        vorn = -vorn
    vorn -= u * (vorn @ u)
    vorn /= np.linalg.norm(vorn)
    R = np.stack([np.cross(-vorn, u), -vorn, u], 1)
    if np.linalg.det(R) < 0:
        R[:, 0] *= -1
    for o in (st, bl, keil, *lst, *lbl):
        szene.setze_punkte(o, szene.punkte(o) @ R.T + p)
    sichern('a_axt_form', zusammen('axt_nah', lst[0], lbl[0]), zusammen('axt_fern', lst[1], lbl[1]))
    sichern('a_axt', zusammen('axt', st, bl, keil), R=R, p=p)


def last():
    """Baumstamm für die Schulter: Rinde mit Rissen, Aststümpfe, frische Schnittflächen mit Jahresringen."""
    L, n, m = 0.62, 260, 260
    tt = np.linspace(0, 1, n)
    w = np.linspace(0, 2 * np.pi, m, endpoint=False)
    T, W = np.meshgrid(tt, w, indexing='ij')
    r = 0.043 * (1.04 - 0.10 * T)
    bieg = np.stack([0.006 * np.sin(T * 2.6), (T - 0.46) * L, 0.007 * np.sin(T * 3.4 + 0.5)], -1)
    ri = np.stack([np.cos(W), 0 * W, np.sin(W)], -1)
    P = (bieg + ri * r[..., None]).reshape(-1, 3)
    q = np.stack([np.cos(W) * 0.05, T * L * 0.30, np.sin(W) * 0.05], -1).reshape(-1, 3)
    riss = sk.grate(q + 0.004 * np.stack([sk.rauschen(q, 40, 2, i) for i in (1, 2, 3)], 1), 62, 3, 2)
    h = 0.0036 * (0.55 - riss) + 0.0016 * sk.rauschen(P, 26, 3, 3)
    ri = ri.reshape(-1, 3)
    P = P + ri * h[:, None]
    stamm = formen.ringe('rinde', P.reshape(n, m, 3))
    formen.aussen_richten(stamm)
    szene.merkmal(stamm, 'faser', np.c_[np.stack([np.cos(W), np.sin(W)], -1).reshape(-1, 2) * 0.043, T.ravel() * L])
    t = (0.50 + 0.75 * sk.weich(h, -0.003, 0.0022))
    moos = sk.weich(sk.rauschen(P, 9, 3, 7), 0.15, 0.5) * sk.weich(ri[:, 2], 0.0, 0.8)
    szene.merkmal(stamm, 'tonung', t[:, None] * (1 - moos[:, None] * [0.35, 0.05, 0.45]))
    enden = []
    for i, e in ((0, -1), (n - 1, 1)):
        rand = P.reshape(n, m, 3)[i]
        c = rand.mean(0)
        ks = [c + (rand - c) * a + np.array([0, e * (0.0016 * (1 - a ** 4)), 0]) for a in np.linspace(1.0, 0.02, 60)]
        d = formen.ringe('schnitt', ks, False, True)
        if (szene.normalen(d).mean(0) @ [0, e, 0]) < 0:
            d.data.flip_normals()
        Q = szene.punkte(d)
        rr = np.hypot(Q[:, 0] - c[0], Q[:, 2] - c[2]) / 0.043
        ww = np.arctan2(Q[:, 2] - c[2], Q[:, 0] - c[0])
        ring_ = np.cos(2 * np.pi * 9 * (rr + 0.03 * np.sin(2 * ww + 1) + 0.012 * np.sin(5 * ww)))
        spalt = np.exp(-(np.abs(ww - 0.9) * rr / 0.03) ** 2) * (rr > 0.1) + np.exp(-(np.abs(ww + 1.9) * rr / 0.025) ** 2) * (rr > 0.35)
        sk.verschieben(d, 0.0003 * ring_ - 0.002 * spalt + 0.0004 * sk.rauschen(Q, (30, 30, 200), 2, 1))
        sp = sk.weich(rr, 0.90, 0.94)
        szene.merkmal(d, 'tonung', np.clip((0.86 + 0.14 * ring_)[:, None] * (1 - 0.6 * spalt[:, None]) * (1 - sp[:, None] * [0.62, 0.68, 0.72]) * (1 - 0.25 * sk.weich(rr, 0.55, 0.35)[:, None] * [0.5, 1, 1.4]), 0, 2))
        szene.merkmal(d, 'faser', np.c_[Q[:, 0] * 0.2, Q[:, 2] * 0.2, Q[:, 1]])
        enden.append(d)
    ast, ast_roh = [], []
    for t_, w_, r_, l in ((0.24, 1.1, 0.012, 0.022), (0.66, 2.2, 0.009, 0.016), (0.80, -0.5, 0.010, 0.014)):
        i, j = int(t_ * n), int((w_ % (2 * np.pi)) / (2 * np.pi) * m)
        c, u = P.reshape(n, m, 3)[i, j], ri.reshape(n, m, 3)[i, j]
        u = u + np.array([0, 0.45, 0])
        u /= np.linalg.norm(u)
        a = formen.ringe('ast', [formen.ring(c + u * x, r_ * f, r_ * f, 30, u, (0, 1, 0.1)) for x, f in ((-0.006, 1.9), (0.001, 1.35), (0.005, 1.05), (l, 0.95))], False, False)
        d = formen.ringe('astschnitt', [formen.ring(c + u * (l + 0.0005 * (1 - f)), r_ * 0.95 * f, r_ * 0.95 * f, 30, u, (0, 1, 0.1)) for f in (1.0, 0.7, 0.4, 0.05)], False, True)
        formen.aussen_richten(a)
        if szene.normalen(d).mean(0) @ u < 0:
            d.data.flip_normals()
        ast_roh.append(szene.kopie(a, 'ast'))
        szene.unterteilen(a, 2)
        sk.verschieben(a, 0.0012 * sk.rauschen(szene.punkte(a), 80, 2, 1))
        ast.append(a)
        enden.append(d)
    ri_, ho = material.holz('#5f4c3a', 'rinde', schmutz=0.0, relief=1.6), material.holz('#c79a62', 'schnittholz', relief=0.5)
    for a in [stamm] + ast:
        material.zuweisen(a, ri_)
    for a in enden:
        material.zuweisen(a, ho)
    lei = [raster(stamm, m, z, x, (True, True), 'rinde') for z, x in (((0, 90, 175, n - 1), np.arange(0, m, m // 11)[:11]), ((0, n - 1), np.arange(0, m, m // 7)[:7]))]
    klein = [raster(a, 30, (0, 2, 3), range(0, 30, 6), (False, True), 'ast') for a in ast_roh]
    o = zusammen('last', stamm, *ast, *enden)
    # auf die rechte Schulter
    b = holen('koerper')['skelett'].data.bones['last']
    R = formen.drehung('x', -4) @ formen.drehung('z', -6)
    lei = [zusammen('last_nah', lei[0], *klein), lei[1]]
    lei[1].name = 'last_fern'
    for q in (o, *lei):
        szene.setze_punkte(q, szene.punkte(q) @ R.T + np.array(b.head_local) + [-0.020, -0.02, 0.026])
    sichern('a_last_form', *lei)
    sichern('a_last', o)


if __name__ == '__main__':
    for t in sys.argv[1:]:
        szene.leeren()
        melde('—', t)
        globals()[t]()
