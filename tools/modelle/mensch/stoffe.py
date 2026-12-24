"""Gemeinsame Handgriffe beim Schneidern (beide Figuren): Zuschnitt aus der Hilfshaut, Hängen, Bänder um Glieder, Säume."""
from werk import *  # noqa
from lib import netz, material, skelett
import koerper as K


def g_():
    return K.gelenke()


def armlage(P, g, s):
    """Lage entlang des Arms: 0 = Schulter, 1 = Ellenbogen, 2 = Handgelenk; und Abstand zur Achse. Nur für Punkte dieser Seite."""
    f = 1 if s == 'l' else -1
    L = np.array([g[f'{s}-shoulder'], g[f'{s}-elbow'], g[f'{s}-hand']])
    d, l = sk.linie_abstand(P, L)
    a, b = np.linalg.norm(L[1] - L[0]), np.linalg.norm(L[2] - L[1])
    t = np.where(l < a, l / a, 1 + (l - a) / b)
    # vor der Schulter zählt die Verlängerung nach innen (negativ)
    u = (L[1] - L[0]) / a
    v = (P - L[0]) @ u / a
    t = np.where(t <= 1e-6, v, t)
    return np.where(P[:, 0] * f > 0.02, t, -9.0), d


def beinlage(P, g, s):
    """0 = Hüfte, 1 = Knie, 2 = Knöchel."""
    f = 1 if s == 'l' else -1
    L = np.array([g[f'{s}-upper-leg'], g[f'{s}-knee'], g[f'{s}-ankle']])
    d, l = sk.linie_abstand(P, L)
    a, b = np.linalg.norm(L[1] - L[0]), np.linalg.norm(L[2] - L[1])
    t = np.where(l < a, l / a, 1 + (l - a) / b)
    return np.where(P[:, 0] * f > 0, t, -9.0), d


def zuschnitt(f, name, stufen=2, basis=None):
    """Stück aus der Hilfshaut schneiden: f(P) > 0 bleibt. Vorher fein unterteilt."""
    b = basis or holen('koerper')['hilfshaut']
    q = szene.kopie(b, name)
    q.modifiers.clear()
    q.vertex_groups.clear()
    q.parent = None
    szene.unterteilen(q, stufen)
    o = schneiden(q, f(szene.punkte(q)), name)
    szene.loeschen(q)
    return o


def aufblasen(ob, weite, glatt=3):
    """Stoff mit Abstand zum Körper: jeder Punkt um „weite“ nach außen."""
    sk.verschieben(ob, weite)
    if glatt:
        sk.glaetten(ob, glatt, 0.5)
    return ob


def haengen(ob, mitte, oben, unten, spiel=0.0, winkel=72, stark=1.0, weit=0.0):
    """Stoff fällt gerade nach unten, statt sich unter Bauch und Po wieder anzulegen: der Abstand zur Achse wird nach
    unten nie kleiner. weit: zusätzlich nach unten ausgestellt."""
    from scipy.ndimage import gaussian_filter1d
    P = szene.punkte(ob)
    d = P[:, :2] - mitte
    r, w = np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], d[:, 0])
    nz = 40
    zz = np.linspace(oben, P[:, 2].min(), nz)
    R = np.zeros((nz, winkel))
    iw = ((w + np.pi) / (2 * np.pi) * winkel).astype(int) % winkel
    iz = np.clip(np.round((oben - P[:, 2]) / (oben - zz[-1]) * (nz - 1)).astype(int), 0, nz - 1)
    innen = P[:, 2] <= oben + 1e-6
    np.maximum.at(R, (iz[innen], iw[innen]), r[innen])
    for i in range(1, nz):
        R[i] = np.maximum(R[i], R[i - 1] - spiel / nz)
    R = gaussian_filter1d(R, 1.5, axis=1, mode='wrap')
    R = gaussian_filter1d(R, 1.2, axis=0, mode='nearest')
    from scipy.interpolate import RegularGridInterpolator
    f = RegularGridInterpolator((-zz, np.arange(winkel + 1)), np.c_[R, R[:, :1]], bounds_error=False, fill_value=None)
    x = (w + np.pi) / (2 * np.pi) * winkel - 0.5
    ziel = f(np.c_[np.clip(-P[:, 2], -zz[0], -zz[-1]), x % winkel])
    a = sk.weich(P[:, 2], oben, oben - 0.05) * stark
    t = np.clip((oben - P[:, 2]) / max(oben - unten, 1e-6), 0, 1.3)
    neu = r + a * (np.maximum(ziel, r) - r) + weit * t ** 1.5 * a
    P[:, :2] = mitte + d * (neu / np.maximum(r, 1e-6))[:, None]
    szene.setze_punkte(ob, P)
    return ob


def ringband(ziel, mitte, achse, vorn, breite, dicke=0.004, abstand=0.001, punkte=160, reihen=9, wulst=0.25, name='band', rmax=0.4, glatt=6.0, kipp=None, neig=None):
    """Band (Gürtel, Strumpfband, Riemen) rund um einen Körperteil, liegt an „ziel“ an. Liefert (Netz, Mittellinie außen, Normale).
    kipp(winkel): Höhenversatz entlang der Achse; neig: Schrägstellung nach dem Verlauf des Körpers."""
    from scipy.ndimage import gaussian_filter1d
    a = np.asarray(achse, float) / np.linalg.norm(achse)
    v = np.asarray(vorn, float)
    v = v - a * (v @ a)
    v /= np.linalg.norm(v)
    s = np.cross(v, a)
    w = np.linspace(0, 2 * np.pi, punkte, endpoint=False)
    Ri = np.outer(np.cos(w), v) + np.outer(np.sin(w), s)
    h = np.zeros(punkte) if kipp is None else kipp(w)
    hoehen = np.linspace(-0.5, 0.5, reihen) * breite
    M = np.asarray(mitte, float)
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    baeume = [BVHTree.FromPolygons(szene.punkte(z).tolist(), szene.dreiecke(z).tolist()) for z in (ziel if isinstance(ziel, (list, tuple)) else [ziel])]
    R = np.full((reihen, punkte), np.nan)
    for i, hh in enumerate(hoehen):
        for j in range(punkte):
            p = M + a * (hh + h[j])
            # von außen nach innen schießen: die äußerste Lage zählt
            best = np.nan
            for b in baeume:
                t = b.ray_cast(Vector(p + Ri[j] * rmax), Vector(-Ri[j]), rmax)
                if t[0] is not None:
                    best = np.nanmax([best, rmax - t[3]])
            R[i, j] = best
    for i in range(reihen):
        k = np.isnan(R[i])
        if k.any():
            R[i][k] = np.interp(np.nonzero(k)[0], np.nonzero(~k)[0], R[i][~k], period=punkte)
    R = np.maximum(gaussian_filter1d(R, glatt, axis=1, mode='wrap'), gaussian_filter1d(R, 1.5, axis=1, mode='wrap') - 0.0015)
    x = hoehen / breite * 2
    c = np.polynomial.polynomial.polyfit(x, R, 1)  # Band ist in sich gerade: nur Abstand und Neigung
    G = c[0] + np.outer(x, c[1])
    G = G + np.maximum(R - G, 0).max(0) * 0.6
    G = gaussian_filter1d(G, 2, axis=1, mode='wrap')
    aussen, innen = [], []
    for i, hh in enumerate(hoehen):
        rund = 1 - np.abs(x[i]) ** 6
        p = M + a * (hh + h)[:, None]
        innen.append(p + Ri * (G[i] + abstand)[:, None])
        aussen.append(p + Ri * (G[i] + abstand + dicke * (0.35 + 0.65 * rund) + dicke * wulst * (1 - x[i] ** 2))[:, None])
    ob = formen.ringe(name, np.array(innen[::-1] + aussen + [innen[-1]]))
    formen.aussen_richten(ob)
    mitte_ = aussen[reihen // 2]
    return ob, mitte_, Ri


def werte_auf(ob, h):
    sk.verschieben(ob, h)
    return ob


def einfarb(ob, name='probe', farbe='#b8b0a4'):
    m = bpy.data.materials.get('_' + name) or material.schlicht(farbe, 0.8, 0, '_' + name)
    return material.zuweisen(ob, m)


def puppe(*namen):
    """Hindernisse beim Stofffall: Hilfshaut und schon fertige Stücke in grober Fassung."""
    aus = []
    h = holen('koerper')['hilfshaut']
    h.modifiers.clear()
    h.parent = None
    aus.append(h)
    for n in namen:
        for o in holen(n).values():
            aus.append(netz.verkleinern(o, 3500, entspannen=0))
    return aus


def aufnaeher(ob, f, abstand=0.0015, d=0.002, name='flicken', saum=0.0):
    """Stück aus einem fertigen Stoff herausschneiden und dünn daraufsetzen (Taschenklappe, Flicken, Knopfleiste)."""
    o = schneiden(ob, f(szene.punkte(ob)), name)
    sk.verschieben(o, np.full(len(o.data.vertices), abstand))
    if saum:
        sk.verschieben(o, saumkante(rand_abstand(o), saum, 0.0009, 0.0006))
    sk.dicke(o, d)
    return o


def linie_auf(ob, punkte, n=60, abstand=0.0):
    """Linienzug auf die Oberfläche legen (Naht, Kordel). → (n×3 Punkte, Normalen)"""
    L = formen.kurve(np.asarray(punkte, float), n)
    O, N, _ = anziehen(ob, L)
    return O + N * abstand, N


def knopf(mitte, normale, r=0.0048, hoch=0.0030, name='knopf'):
    """Gewölbter Knopf mit Rand."""
    n = np.asarray(normale, float) / np.linalg.norm(normale)
    h = np.cross(n, [0.2, 0.1, 0.95])
    prof = [(0.35, 0.0), (0.7, 0.05), (0.98, 0.30), (1.0, 0.45), (0.93, 0.60), (0.84, 0.60), (0.74, 0.75), (0.45, 0.95), (0.1, 1.0)]
    k = [formen.ring(np.asarray(mitte) + n * (hoch * b), r * a, r * a, 18, n, h) for a, b in prof]
    o = formen.ringe(name, k, True, True)
    return formen.aussen_richten(o)


def riemen(linie, normalen, breite, dicke_, name='riemen', wulst=0.2, reihen=9, spitz=0.0):
    """Lederriemen entlang einer Linie; normalen = wohin die Oberseite zeigt. spitz: Länge der spitz zulaufenden Zunge."""
    L, N = np.asarray(linie, float), np.asarray(normalen, float)
    T = np.gradient(L, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    N = N - T * np.einsum('ij,ij->i', N, T)[:, None]
    N /= np.linalg.norm(N, axis=1)[:, None]
    B = np.cross(T, N)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
    br = np.ones(len(L)) * breite / 2
    if spitz:
        r = s[-1] - s
        br = br * np.sqrt(np.clip(r / spitz, 0.02, 1) * (2 - np.clip(r / spitz, 0.02, 1)))
    x = np.linspace(-1, 1, reihen)
    K_ = []
    for xi in x:
        K_.append(L + B * (br * xi)[:, None] + N * (dicke_ * (0.5 + wulst * (1 - xi * xi)) * (1 - abs(xi) ** 10 * 0.5)))
    for xi in x[::-1]:
        K_.append(L + B * (br * xi * 0.97)[:, None] - N * dicke_ * 0.5)
    K_.append(K_[0])
    o = formen.ringe(name, np.array(K_).transpose(1, 0, 2)[:, :-1], True, True)
    return formen.aussen_richten(o)


def fein(ob, stufen=2):
    szene.unterteilen(ob, stufen)
    return ob


def faerben(ob, werte):
    szene.merkmal(ob, 'tonung', werte)


def zusammen(name, *obs):
    o = szene.verbinden([x for x in obs if x is not None], name)
    return o


def ebnen(ob, runden=40):
    """Po-Spalte und Schritt überbrücken – steife Kleidung folgt ihnen nicht."""
    P = szene.punkte(ob)
    m = sk.weich(np.abs(P[:, 0]), 0.075, 0.035) * sk.weich(P[:, 2], 0.64, 0.60)
    sk.glaetten(ob, runden, 0.7, m, formtreu=False)
    return ob


def taille(ob, mitte, z0, breite=0.013, weichheit=0.008, luft=0.0):
    """Unter dem Gürtel liegt der Stoff platt an: Abstand zur Achse rundum ausgleichen."""
    from scipy.ndimage import gaussian_filter1d, median_filter
    P = szene.punkte(ob)
    d = P[:, :2] - mitte
    r, w = np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], d[:, 0])
    m = sk.maske_band(P[:, 2], z0 - breite, z0 + breite, weichheit)
    k = m > 0.5
    n = 90
    x = (w + np.pi) / (2 * np.pi) * n
    R = np.array([np.median(r[k & (np.abs((x - i - 0.5 + n / 2) % n - n / 2) < 1.6)]) if (k & (np.abs((x - i - 0.5 + n / 2) % n - n / 2) < 1.6)).any() else np.nan for i in range(n)])
    q = np.isnan(R)
    R[q] = np.interp(np.nonzero(q)[0], np.nonzero(~q)[0], R[~q], period=n)
    R = gaussian_filter1d(median_filter(R, 5, mode='wrap'), 2.0, mode='wrap')
    ziel = np.interp(x - 0.5, np.arange(n), R, period=n) + luft
    neu = r + (ziel - r) * m
    P[:, :2] = mitte + d * (neu / np.maximum(r, 1e-6))[:, None]
    szene.setze_punkte(ob, P)
    return ob


def aussen_linie(ob, von, nach, richtung, n=60, ab=0.0):
    """Linie auf der Außenseite eines Stoffs: von außen auf die Strecke von→nach schießen (Seitennaht)."""
    t = np.linspace(0, 1, n)[:, None]
    P = np.asarray(von, float) * (1 - t) + np.asarray(nach, float) * t
    r = np.asarray(richtung, float) / np.linalg.norm(richtung)
    d = strahl(ob, P + r * 0.3, np.tile(-r, (n, 1)), 0.4)
    k = ~np.isnan(d)
    L = P[k] + r * (0.3 - d[k])[:, None]
    for _ in range(3):
        L[1:-1] = (L[:-2] + 2 * L[1:-1] + L[2:]) / 4
    return L + r * ab


def drueber(ob, lagen, luft=0.004, weit=0.07, glatt=25, tief=0.05, deckel=None):
    """Steifes Kleidungsstück über andere Lagen legen: je Punkt nach außen schauen, wie hoch die Lagen dort auftragen,
    diese Höhe über die Fläche glätten (steifer Stoff überbrückt Mulden) und so weit nach außen gehen."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    P, N = szene.punkte(ob), szene.normalen(ob)
    N = np.stack([sk.werte_glaetten(ob, N[:, i], 6) for i in range(3)], 1)
    N /= np.linalg.norm(N, axis=1)[:, None]
    h = np.zeros(len(P))
    for l in lagen:
        b = BVHTree.FromPolygons(szene.punkte(l).tolist(), szene.dreiecke(l).tolist())
        for i in range(len(P)):
            t = b.ray_cast(Vector(P[i] + N[i] * weit), Vector(-N[i]), weit + tief)
            if t[0] is not None:
                h[i] = max(h[i], weit - t[3])
    if deckel is not None:
        h = np.minimum(h, deckel)
    roh = h.copy()
    s = h
    for _ in range(6):
        s = np.maximum(sk.werte_glaetten(ob, s, glatt // 2), roh * 0.92)
    s = np.maximum(sk.werte_glaetten(ob, s, glatt // 3), roh + 0.001) + luft
    szene.setze_punkte(ob, P + N * s[:, None])
    return ob
