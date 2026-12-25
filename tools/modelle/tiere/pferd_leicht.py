"""Leichte Fassung des Pferds: Haut, Sattelzeug, Zügel, Mähne, Schopf, Schweif – mit Gewichten."""
from pferd import *
from leichtbau import *
import sys as _sys
t = _sys.modules[__name__]
# --- Angaben für die leichte Fassung und die Gewichte ---
OHR_OFFEN = (0.50, -0.86, 0.05)
KIEFER = ((0, 8.0, -9.0), (0, 50.0, -11.6))
ACHSE = dict(hals=(-0.90, 0.44), hals2=(-0.80, 0.60))
WEICH = dict(ruecken=16.0, brust=15.0, hals=13.0, hals_ab=3.0, hals2=13.0, kopf=8.0, kopf_u=(-7.0, 3.5))
BEIN_V = dict(ab=(-33.0, -43.0), seite=(3.0, 12.0), stark=(0.80, 0.85), weit=(20.0, 17.0), grenze=((-50.0, 84.0), (0.0, -1.0), 9.0), dick=17.0, gelenk=(6.0, 4.5, 3.6))
BEIN_H = dict(ab=(22.0, 40.0), seite=(1.5, 11.0), stark=(0.92,), weit=(34.0,), grenze=((50.0, 92.0), (0.30, -0.95), 11.0), dick=21.0, gelenk=(9.0, 6.0, 3.6))
LEICHT = dict(
    schnitt_v=((13.0, -52.5, 70.0), (0, 0, 1)), schnitt_h=((14.5, 53.0, 75.0), (0, -0.707, 0.707)), fest=(8.0, 11.0), kopf_ab=-1.0, schaerfe_kopf=1.55, schaerfe_bein=1.15,
    ringe_v=[(-63.0, 0.0, 0, 9), (-58.9, 8.0, 14, 8), (-58.6, 9.8, 12, 7.5), (-57.6, 13.0, 14, 6), (-55.0, 17.5, 8, 6), (-53.6, 21.5, 0, 7), (-54.0, 25.5, 0, 6), (-54.2, 35.0, 0, 6), (-54.2, 43.5, 0, 6.5),
             (-54.4, 48.0, 0, 8), (-54.8, 53.0, 0, 8), (-54.4, 60.0, 0, 9, 12.7)],
    ringe_h=[(56.0, 0.0, 0, 9), (60.1, 8.0, 14, 8), (60.4, 9.8, 12, 7.5), (61.3, 13.0, 14, 6), (63.6, 17.5, 8, 6), (64.9, 21.8, 0, 7), (64.6, 26.0, 0, 6), (65.6, 38.0, 0, 6), (67.0, 49.5, -4, 7.5), (67.6, 55.5, -14, 8),
             (68.2, 60.5, -26, 10), (66.0, 65.2, -36, 11.5), (60.5, 69.8, -42, 12)])


def lid_mitte(P):
    return np.linalg.norm((P - AUGE) / [1, 1.3, 1], axis=1)


def wichtig(P):
    """Wo das Netz dichter bleiben muss (0..1): Augen, Maul, Ganaschen, Kopf insgesamt, Ellenbogen und Leisten."""
    q = K.lokal(P)
    kopf = weich(q[:, 1], -4, 6) * (P[:, 1] < -108)
    a = weich(lid_mitte(q), 7.5, 4.0) * (q[:, 0] > 2)
    m = weich(q[:, 1], 48, 53) * kopf
    w = np.maximum.reduce([0.42 * kopf, 0.85 * a * kopf, 0.80 * m])
    be = np.maximum(weich(np.linalg.norm((P - [13, -50, 82]) / [14, 20, 16], axis=1), 1.2, 0.4), weich(np.linalg.norm((P - [13, 48, 88]) / [16, 26, 20], axis=1), 1.2, 0.4))
    return np.maximum(w, 0.38 * be)


def kiefer_gewicht(q):
    """Unterlippe, Kinn und Kieferäste (Kopf-Achsen)."""
    li = np.interp(q[:, 1], [10, 24, 40, 50, 57], [-22, -17.5, -13, -11.2, -11.2])
    return weich(q[:, 2] - li, 0.7, -0.9) * weich(q[:, 1], 14, 34)


def verdeckt(P):
    """Haut unter der Schabracke (mit Rand, damit beim Bewegen nichts aufklafft)."""
    return decke_rand(np.abs(P[:, :1]) * [1, 0, 0] + P * [0, 1, 1]) < -7.0


NAH = dict(grob=0.6, rumpf=1290, auge=(4, 4), ohr=(6, 8), ecken=8, stuecke=7, mitte=1.4)
FERN = dict(grob=0.9, rumpf=290, ohr=(3, 6), ecken=5, stuecke=3, mitte=3.0, nur_v=[0, 1, 3, 6, 10], nur_h=[0, 1, 3, 6, 9, 12], ruhe=0)
# Vorlagen zum Backen: leichtes Teil → feine Teile, Suchabstand (cm)
BACKEN = dict(haut_leicht=(['haut_fein', 'kopf_fein', 'huf_fein', 'ohr_l', 'zaum_fein', 'ring_fein'], 1.3), auge_leicht=(['auge_l'], 0.5), decke_leicht=(['decke_fein'], 1.3),
              sattel_leicht=(['sattel_fein', 'naegel_fein'], 1.4), blatt_leicht=(['blatt_fein'], 1.0), gurt_leicht=(['gurt_fein'], 1.0), riemen_leicht=(['riemen_fein'], 0.35), buegel_leicht=(['buegel_fein'], 0.9),
              zuegel_leicht=(['zuegel_fein'], 0.35), maehne_leicht=(['maehne_fein'], 3.0), schopf_leicht=(['schopf_fein'], 2.4), schweif_leicht=(['schweif_fein'], 2.0))
HAAR_WEIT = dict(schweif_leicht=2.6)                                           # so tief (mal Suchabstand) wird nach Haaren gesucht: Lücken bleiben Lücken
OHNE_SCHATTEN = ('zuegel_fein', 'buegel_fein', 'riemen_fein')
HAAR = ('maehne_leicht', 'schopf_leicht', 'schweif_leicht')                   # mit durchsichtigem Rand


def decke_leicht(leib, spalten, reihen, dick=1.45):
    """Halbe Schabracke als Gitter vom Rückgrat bis zum Saum, Rand nach innen geschlagen."""
    yy = np.interp(np.linspace(0, 1, spalten), [0, 0.06, 0.94, 1], [-42.4, -39.0, 27.0, 30.4])
    G = []
    for y in yy:
        z0 = oben_auf(leib, 0.0, y, 175, 120)
        zz = np.linspace(160, 101, 400)
        zb = zz[np.nonzero(decke_rand(np.stack([zz * 0, zz * 0 + y, zz], 1)) < 0.0)[0].max()]
        z = z0 - (z0 - zb) * np.linspace(0, 1, 60) ** 1.8
        x = aussen(leib, z * 0 + y, z - 0.01)
        x[0] = 0
        L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
        s = np.interp(np.linspace(0, 1, reihen), [0, 1], [0, L[-1]])
        G.append(np.stack([np.interp(s, L, x), s * 0 + y, np.interp(s, L, z)], 1))
    G = np.array(G)
    e = 0.5
    N = np.stack([(leib.f(G.reshape(-1, 3) + d) - leib.f(G.reshape(-1, 3) - d)) for d in np.eye(3) * e], 1)
    N /= np.linalg.norm(N, axis=1)[:, None]
    N = N.reshape(G.shape)
    N[:, 0] = (0, 0, 1)
    A = G + N * (dick + 1.1 * weich(np.hypot((G[:, :, 1] - 22) / 9, (G[:, :, 2] - 143) / 11), 1.3, 0.4))[:, :, None]     # hinten oben wölbt sich beim Gehen die Kruppe
    B = G + N * 0.0
    A[:, 0, 0] = 0
    # Rand: eine Reihe außen herum, die in der Haut verschwindet
    k = np.pad(A, ((1, 1), (0, 1), (0, 0)), mode='edge')
    k[0, :-1], k[-1, :-1], k[1:-1, -1] = B[0], B[-1], B[:, -1]
    k[0, -1], k[-1, -1] = B[0, -1], B[-1, -1]
    o = flaeche('decke_leicht', k)
    P, T, U = szene.punkte(o), szene.dreiecke(o), uv(o)
    x = P[T]
    fl = np.linalg.norm(np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), axis=1) > 1e-9
    neu(o, P, T[fl], U[fl])
    nach_aussen(o, (0, -6, 120))
    return verschweissen(massstab(o, 1.05))


def _klein(form, name, fein, ziel, leib, frei, stuecke, scharf=1.0, halb_=True, wichtig_=None):
    """Aus einer feinen Form eine leichte Schale machen: Rückseite zum Leib hin fällt weg."""
    o = netz_cm(form, name, fein, halb_)
    if halb_:
        saeubern(halb(o))
    P = szene.punkte(o) / CM
    if frei is not None:
        weg(o, leib.f(P) < frei(P))
        groesstes(o)
    P = szene.punkte(o) / CM
    netz.verkleinern(o, ziel, wichtig=None if wichtig_ is None else wichtig_(P), entspannen=0)
    if halb_:
        P = szene.punkte(o)
        P[np.abs(P[:, 0]) < 0.5 * CM, 0] = 0
        szene.setze_punkte(o, P)
    netz.abwickeln(o, np.zeros(len(szene.dreiecke(o)), int) if stuecke == 1 else None, teile=stuecke, versteckt=(-1, 0, -1))
    return massstab(o, scharf)


def _riemen(leib, lose=False):
    R = riemen_weg(leib, lose)[np.linspace(0, 25, 4).astype(int)]
    return np.stack([R + [a, b, 0] for a, b in ((0.35, -1.5), (0.35, 1.5), (-0.35, 1.5), (-0.35, -1.5))], 1)


def vor_ausgabe():
    """Riemen und Bügel gibt es zweimal: „buegel_reiter“ (vom Fuß ausgestellt, wie gebaut) und „buegel“ (ohne Reiter: hängt senkrecht
    herab, der Bügel flach am Leib). Gleiche Bilder, nur umgestellt – im Spiel ist immer nur eins davon zu sehen."""
    if 'riemen_leicht' not in bpy.data.objects:
        return
    leib = gitter(haut_form(True)[0])
    r, b = bpy.data.objects['riemen_leicht'], bpy.data.objects['buegel_leicht']
    r2, b2 = szene.kopie(r, 'riemen_lose'), szene.kopie(b, 'buegel_lose')
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    h = bpy.data.objects['haut_leicht']
    baum = BVHTree.FromPolygons((szene.punkte(h) / CM).tolist(), szene.dreiecke(h).tolist())

    def haut_x(y, z):                                    # äußerste Haut an dieser Stelle (0: da ist keine)
        o = baum.ray_cast(Vector((60.0, float(y), float(z))), Vector((-1.0, 0.0, 0.0)))[0]
        return max(o[0], 0.0) if o is not None else 0.0
    A, B = _riemen(leib), _riemen(leib, True)
    zz = np.linspace(B[1, 0, 2], B[-1, 0, 2], 24)        # frei über Haut und Decke, unten senkrecht
    y = np.interp(zz, B[::-1, :, 2].mean(1), B[::-1, :, 1].mean(1))
    frei_ = np.array([max(haut_x(b, c), haut_x(b + 2, c), haut_x(b - 2, c)) for b, c in zip(y, zz)]) + 1.7
    ist = np.interp(zz, B[::-1, :, 2].mean(1), B[::-1, :, 0].mean(1))
    B[1:, :, 0] += max(0.0, (frei_ - ist).max())
    A, B = A.reshape(-1, 3), B.reshape(-1, 3)
    P = szene.punkte(r2) / CM
    s = np.sign(P[:, :1])
    d = np.linalg.norm((P * np.c_[s, s * 0 + 1, s * 0 + 1])[:, None] - A[None], axis=2)
    if d.min(1).max() > 0.05:
        raise RuntimeError('Riemen passt nicht zur Vorlage')
    szene.setze_punkte(r2, B[d.argmin(1)] * np.c_[s, s * 0 + 1, s * 0 + 1] * CM)
    P = szene.punkte(b2) / CM
    s = np.sign(P[:, :1])
    v = P * np.c_[s, s * 0 + 1, s * 0 + 1] - BUEGEL
    m = v3(B[-4:, 0].mean() - 0.2, BUEGEL[1], BUEGEL[2] + 0.4)
    a = np.radians(82)                                   # der Bügel dreht sich flach an den Leib
    v = np.stack([np.cos(a) * v[:, 0] - np.sin(a) * v[:, 1], np.sin(a) * v[:, 0] + np.cos(a) * v[:, 1], v[:, 2]], 1) + m
    v[:, 0] += max(0.0, max(haut_x(b, c) + 0.8 - x for x, b, c in v)) * 0.8
    szene.setze_punkte(b2, v * np.c_[s, s * 0 + 1, s * 0 + 1] * CM)
    szene.verbinden([r, b], 'buegel_reiter_leicht').name = 'buegel_reiter_leicht'
    szene.verbinden([r2, b2], 'buegel_leicht').name = 'buegel_leicht'


def gurt_leicht(haut, nah):
    """Sattelgurt: liegt genau auf der leichten Haut (nicht auf der feinen Form), die Ränder tauchen in sie ein."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    baum = BVHTree.FromPolygons((szene.punkte(haut) / CM).tolist(), szene.dreiecke(haut).tolist())
    G = []
    for y, ab in ((-33.5, -0.6), (-33.3, 1.3), (-28.5, 1.35), (-23.7, 1.3), (-23.5, -0.6)) if nah else ((-33.4, 2.2), (-23.6, 2.2)):
        w = np.radians(np.linspace(0, 90, 160))
        X, N = [], []
        for a in w:                                      # vom Rumpfinneren nach außen: Treffer auf der Haut
            r = Vector((float(np.cos(a)), 0.0, float(-np.sin(a))))
            o, n, _, _ = baum.ray_cast(Vector((0.0, y, 110.0)), r)
            X.append(o[:])
            N.append(np.array(n) * np.sign(n.dot(r)))
        X, N = np.array(X), np.array(N)
        N[:, 1] = 0
        N = np.stack([np.convolve(np.pad(N[:, k], 8, 'edge'), np.ones(17) / 17, 'valid') for k in range(3)], 1)
        N /= np.linalg.norm(N, axis=1)[:, None]
        N[-1] = (0, 0, -1)
        k = max(0, np.nonzero(decke_rand(X * [0, 1, 1]) < -4.0)[0].max(initial=0))                   # darüber liegt die Decke: nur knapp darunter beginnen
        X, N = X[k:], N[k:]
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
        N = N * np.interp(L, [0, 4], [0.25, 1.0])[:, None]
        s = np.linspace(0, L[-1], 9 if nah else 4)
        Q = np.stack([np.interp(s, L, (X + N * ab)[:, k]) for k in range(3)], 1)
        Q[:, 1], Q[-1, 0] = y, 0
        G.append(Q)
    return massstab(nach_aussen(flaeche('gurt_leicht', np.array(G)), (0, -28, 110)), 0.8)


def zeug_leicht(leib, haut, nah=True):
    aus = [spiegeln(decke_leicht(leib, 8 if nah else 4, 6 if nah else 4, 1.6 if nah else 3.4))]
    sitz, blatt = sattel_form(leib)
    if nah:
        aus.append(spiegeln(_klein(sitz, 'sattel_leicht', 0.5, 190, leib, lambda P: 1.7 + 0 * P[:, 0], 3, 1.25)))
        aus.append(spiegeln(_klein(blatt, 'blatt_leicht', 0.4, 64, leib, lambda P: 1.7 - 1.0 * weich(-blatt_rand(P), 1.4, 0.6), 1, 1.15)))
    else:
        aus.append(spiegeln(_klein(sitz.plus(blatt, 0.5), 'sattel_leicht', 0.8, 52, leib, lambda P: 1.7 + 0 * P[:, 0], 2, 1.2)))
        P = szene.punkte(aus[-1])
        szene.setze_punkte(aus[-1], P * [1.0, 1.0, 1.0] + np.sign(P[:, :1]) * weich(np.abs(P[:, :1]) / CM, 3, 12) * [2.6 * CM, 0, 0])
    aus.append(spiegeln(gurt_leicht(haut, nah)))
    # Bügelriemen (vierkantig), Bügel, Zügel (dreikantig); in der Ferne sieht man Riemen und Bügel nicht
    if nah:
        aus.append(spiegeln(massstab(rohr('riemen_leicht', _riemen(leib), deckel_a=False), 1.0)))
        aus.append(spiegeln(_klein(buegel_form(), 'buegel_leicht', 0.3, 76, leib, None, 3, 0.9, halb_=False)))
    n = 9 if nah else 4
    Z = zuegel_weg(leib, 60)[np.round(np.linspace(0, 1, n) ** 0.92 * 59).astype(int)]
    Z[0] = K.welt(RING + [0.9, -0.8, -1.2])             # der Zügel steckt im Gebissring
    T = np.gradient(Z, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    b = np.cross(T, (1.0, 0, 0))
    b /= np.linalg.norm(b, axis=1)[:, None]
    q = np.cross(b, T)
    aus.append(spiegeln(massstab(rohr('zuegel_leicht', np.stack([Z + b * 1.0 + q * 0.1, Z - q * 0.35, Z - b * 1.0 + q * 0.1, Z + q * 0.42], 1)[:, :3 if not nah else 4]), 0.95)))
    for o in aus:
        for k in list(o.data.attributes):
            pass
    return aus


def haar_leicht(leib, nah=True):
    M = Maehne(leib)
    s = np.linspace(0.025, 1.01, 11 if nah else 6)
    tt = [-0.30, -0.12, 0.0, 0.10, 0.32, 0.64, 1.04] if nah else [-0.24, 0.02, 0.4, 1.02]
    ab = [0.9, 1.0, 1.7, 1.9, 2.0, 2.1, 2.2] if nah else [0.8, 1.8, 2.0, 2.0]
    G = np.stack([M(s, np.full(len(s), a), b) for a, b in zip(tt, ab)])
    m = nach_aussen(flaeche('maehne_leicht', G), (0.0, -85, 160))
    massstab(m, 1.15)
    # Schopf
    kf = gitter(kopf_form(True), 0.45, 'kopf')
    U = np.array([-2.0, 3.5, 10.0, 20.5] if nah else [-2.0, 7.0, 19.0])
    w = np.linspace(4, -6, 400)
    W = []
    for u in U:
        P = np.stack([w * 0, w * 0 + u, w], 1)
        d = np.nonzero(kf.f(P) < 0)[0]
        W.append(w[d[0]] if len(d) else -4)
    W = np.array(W) + [1.6, 2.4, 1.9, 1.5][:len(U)]
    B = np.interp(U, [-2, 4, 12, 20], [2.4, 3.6, 4.8, 4.6])
    G = np.stack([K.welt(np.stack([np.array([-1, 0, 1]) * b, np.full(3, u), ww - np.array([0.9, 0, 0.9])], 1)) for u, ww, b in zip(U, W, B)])
    so = flaeche('schopf_leicht', G)
    if (fl_norm(so) @ K.W).sum() < 0:
        neu(so, szene.punkte(so), szene.dreiecke(so)[:, ::-1], uv(so)[:, ::-1])
    massstab(so, 1.1)
    return [m, so, schweif_leicht(nah)]


def schweif_leicht(nah):
    """Innen ein flachrundes Rohr, darüber gebogene Haarblätter, die verschieden lang in ausgefranste Spitzen auslaufen."""
    T = np.array([0.0, 0.10, 0.19, 0.28, 0.40, 0.56, 0.74] if nah else [0.0, 0.17, 0.28, 0.52, 0.78, 1.04])
    n = 8 if nah else 5
    a = np.arange(n) * 2 * np.pi / n - np.pi / 2
    r = schweif_dick(np.minimum(T, 1)) * (0.96 if nah else 1.08)
    if nah:
        r[-1] *= 0.35

    def ring(T, W, r):
        G = schweif_mitte(T)[:, None] + schweif_quer(T)[:, None] * (0.74 * np.sin(W) * r)[..., None]
        G[..., 0] += np.cos(W) * r
        return G
    aus = [massstab(rohr('schweif_leicht', ring(T, np.repeat(a[None], len(T), 0), np.repeat(r[:, None], n, 1))), 1.0)]
    if not nah:                                          # fern: nur das Rohr, unten offen mit ausgefranstem Rand
        return aus[0]
    rng = np.random.default_rng(6)
    m = 10
    for i in range(m):                                   # abwechselnd innen und weiter außen, leicht schräg: Der Umriss wird ungleichmäßig
        t0, t1 = 0.27 + 0.12 * rng.random(), (1.0 if i % 2 else 1.09) - 0.05 * rng.random()
        t = t0 + (t1 - t0) * np.array([0, 0.16, 0.42, 0.70, 1.0])
        w = (i + 0.5) * 2 * np.pi / m + rng.uniform(-0.30, 0.30) * np.linspace(0, 1, len(t))
        d = np.array([-1, 0, 1]) * (np.pi / m * 1.45)
        rr = schweif_dick(t) * np.array([0.84, 1.03, 1.05, 1.02, 0.84]) * (1 + 0.10 * (i % 2) * np.linspace(0.2, 1, len(t)))
        G = ring(t, w[:, None] + d[None], np.repeat(rr[:, None], len(d), 1))
        o = flaeche(f'blatt{i}', G)
        c = szene.punkte(o).mean(0) / CM
        aus.append(massstab(nach_aussen(o, schweif_mitte(np.array([t.mean()]))[0] * [1, 1, 0] + [0, 0, c[2]]), 1.0))
    o = szene.verbinden(aus, 'schweif_leicht')
    o.name = 'schweif_leicht'
    return o


def _schweif_normal(P):
    t = np.linspace(0, 1.06, 300)
    q, quer = schweif_mitte(t), schweif_quer(t)
    i = np.argmin(np.linalg.norm(P[:, None, 1:] - q[None, :, 1:], axis=2), 1)
    v = P - q[i]
    n = quer[i] * ((v * quer[i]).sum(1) / 0.74)[:, None] + 1e-4
    n[:, 0] = v[:, 0]
    return n / np.linalg.norm(n, axis=1)[:, None] + [0, 0, 0.25]


NORMALEN = dict(schweif_leicht=_schweif_normal)


def bauen(L, nah=True, sag=print):
    leib = gitter(haut_form(True)[0])
    h = haut_leicht(t, L)
    sag('Haut', len(szene.dreiecke(h)))
    aus = [h]
    if nah:
        aus.append(spiegeln(massstab(augapfel(t), 2.2)))
    aus += zeug_leicht(leib, h, nah) + haar_leicht(leib, nah)
    for o in aus:
        sag(o.name, len(szene.dreiecke(o)))
    return aus


def gewichte(arm, O):
    gewichte_haut(t, O['haut_leicht'], arm)
    if 'auge_leicht' in O:
        skelett.starr(O['auge_leicht'], arm, 'kopf')
    for n in ('sattel_leicht', 'blatt_leicht', 'riemen_leicht', 'buegel_leicht'):
        if n in O:
            skelett.starr(O[n], arm, 'ruecken')
    N = skelett.namen(arm)
    # Gurt geht genau mit der Haut darunter; die Decke ist unter dem Sattel fest und geht am Rand mit der Haut
    skelett.uebertragen(O['haut_leicht'], O['gurt_leicht'], arm, glatt=0)
    d = O['decke_leicht']
    P = szene.punkte(d) / CM
    G = skelett.uebertragen(O['haut_leicht'], d, arm, glatt=1)
    q = weich(decke_rand(np.abs(P[:, :1]) * [1, 0, 0] + P * [0, 1, 1]), -16, -9)[:, None]
    F_ = np.zeros_like(G)
    F_[:, N.index('ruecken')] = 1
    skelett.setzen(d, arm, F_ * (1 - q) + G * q)
    nach_ort(t, O['maehne_leicht'], arm)
    skelett.starr(O['schopf_leicht'], arm, 'kopf')
    P = szene.punkte(O['schweif_leicht']) / CM
    q = schweif_mitte(np.linspace(0, 1, 300))
    i = np.argmin(np.linalg.norm(P[:, None, 1:] - q[None, :, 1:], axis=2), 1) / 299
    G = np.zeros((len(P), len(N)))
    a = [np.ones(len(P)), weich(i, 0.02, 0.10), weich(i, 0.18, 0.36), weich(i, 0.45, 0.70)]
    for k, n in enumerate(('huefte', 'schwanz1', 'schwanz2', 'schwanz3')):
        G[:, N.index(n)] = a[k] - (a[k + 1] if k < 3 else 0)
    skelett.setzen(O['schweif_leicht'], arm, G)
    # Zügel: vorn am Gebiss, hinten am Sattel, dazwischen folgt er dem Hals
    z = O['zuegel_leicht']
    P = szene.punkte(z) / CM
    s = np.clip((P[:, 1] + 143) / (143 - 36), 0, 1)
    G = np.zeros((len(P), len(N)))
    a = [np.ones(len(P)), weich(s, 0.03, 0.30), weich(s, 0.30, 0.62), weich(s, 0.60, 0.97)]
    for k, n in enumerate(('kopf', 'hals2', 'hals', 'ruecken')):
        G[:, N.index(n)] = a[k] - (a[k + 1] if k < 3 else 0)
    skelett.setzen(z, arm, G)


# --- Angaben fürs Spiel ---
HUF_LANG = 13.5
FERN_STATT = dict(blatt_leicht=('sattel_leicht',))
_alle = ['stehen', 'gehen', 'traben', 'galoppieren', 'angreifen', 'aufbaeumen', 'fallen']
AUSGABEN = [dict(id='pferd', extra=(('buegel_leicht', 'ruecken'), ('buegel_reiter_leicht', 'ruecken')), angaben=dict(teile=dict(buegel=_alle, buegel_reiter=[]), mit_reiter=dict(zeigen=['buegel_reiter'], ausblenden=['buegel'])))]
# Farben werden mit dem hellen, grauen Fellbild malgenommen: fell = Körper, lang = Mähne, Schweif, Unterbeine, Ohrspitzen.
VARIANTEN = [
    dict(name='brauner', fell='#7f4a28', lang='#2a1d17', haeufig=0.40),
    dict(name='fuchs', fell='#a85c30', lang='#b06a35', haeufig=0.25),
    dict(name='rappe', fell='#3a322e', lang='#28221f', haeufig=0.20),
    dict(name='schimmel', fell='#f4f1ea', lang='#d9d4cb', haeufig=0.15),
]
ANGABEN = dict(hoehe=round(212 * CM, 3), besitzerfarbe=True, grenze_dreiecke=5800, massstab=0.5, varianten=VARIANTEN, farbkanaele='tier')


def nachmalen(farbe, orm, lage):
    """Fern-Fassung: Borte der Schabracke sauber nachziehen (beim Backen wird der schmale Streifen fleckig)."""
    X, da = lage('decke_back')
    r = -decke_rand(X.reshape(-1, 3)).reshape(da.shape)
    b = weich(r, 6.2, 4.6) * da
    innen = da & (r > 7)
    tuch, borte = np.median(farbe[innen], 0), np.array([220, 194, 134.0])
    s = (0.78 + 0.22 * orm[:, :, 0] / 255)[:, :, None]
    neu_ = (tuch * (1 - b[:, :, None]) + borte * b[:, :, None]) * s
    farbe = np.where(da[:, :, None], neu_, farbe)
    orm[:, :, 2] = np.where(da, b * 255, orm[:, :, 2])
    return farbe, orm


def maske(name, P):
    """COLOR_0 je Punkt: Rot = Besitzerfarbe, Grün = Fellfarbe, Blau = Langhaar-Farbe."""
    M = np.zeros((len(P), 4))
    M[:, 3] = 1
    if name == 'decke_leicht':
        M[:, 0] = 1
    elif name in HAAR:
        M[:, 2] = 1
    elif name == 'haut_leicht':
        q = K.lokal(P * np.where(P[:, :1] < 0, -1, 1) ** np.array([1, 0, 0]))
        b = weich(P[:, 2], 64, 46)
        b = np.maximum(b, 0.55 * weich(q[:, 1], 47, 56) * (P[:, 1] < -130))
        b = np.maximum(b, 0.6 * weich(P[:, 2], 199, 209) * (P[:, 1] < -100))
        M[:, 1], M[:, 2] = 1 - b, b
    return M
