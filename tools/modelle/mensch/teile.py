"""Woraus jede Figur besteht: Ausgangsform, feine Vorlage zum Backen, Dreiecke, Bildfläche, Knochen."""
from stoffe import *
from lib import netz

KUERZEL = dict(arbeiter='a', soldat='s')
EXTRA = dict(arbeiter=dict(axt=44, last=56, hut=72), soldat=dict(schwert=64, schild=60, schildfeld=16, schaerpe=32, busch=46, helm=80))
FORM = dict(schildfeld='schild')          # Fern-Form liegt im Lager eines anderen Teils
FERN = dict(arbeiter=1010, soldat=866)
BACKEN = dict(ao_weite=0.12, ao_in_farbe=0.20, strahlen_ao=16)


def kurz(n):
    return n.split('.')[0].rsplit('_nah', 1)[0].rsplit('_fern', 1)[0]


def _x(P):
    return P * np.where(P[:, :1] < 0, [[-1, 1, 1]], [[1, 1, 1]])


def kopf_form(unten):
    def f(haut, aus):
        """Kopf mit Bart und Haar, Hals und Ausschnitt."""
        o = szene.kopie(haut, 'kopfform')
        P = szene.punkte(o)
        return schneiden(o, np.where((np.abs(P[:, 0]) < 0.10) & (P[:, 1] < 0.09), P[:, 2] - unten - 0.30 * np.clip(P[:, 1] + 0.05, 0, 1), -1), 'kopf')
    return f


def groesstes(o):
    """Nur das größte zusammenhängende Stück behalten."""
    nr, K_ = np.arange(len(o.data.vertices)), szene.kanten(o)
    while True:
        alt = nr.copy()
        np.minimum.at(nr, K_[:, 0], nr[K_[:, 1]])
        np.minimum.at(nr, K_[:, 1], nr[K_[:, 0]])
        if (alt == nr).all():
            break
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[int(i)] for i in np.nonzero(nr != np.bincount(nr).argmax())[0]], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    return o


def hand_form(s, ab, dick=0.0):
    def f(haut, aus):
        k = aus('koerper', 'koerper')
        o = szene.kopie(k, 'handform')
        o.modifiers.clear()
        P = szene.punkte(o)
        t, _ = armlage(P, g_(), s)
        o = schneiden(o, np.where((P[:, 0] * (1 if s == 'l' else -1) > 0.1) & (P[:, 2] > 0.30), t - ab, -1), f'hand_{s}')
        o = groesstes(o)      # ein Stück Oberschenkel liegt im selben Bereich – nur die Hand behalten
        szene.unterteilen(o, 1)
        if dick:
            sk.verschieben(o, np.full(len(o.data.vertices), dick))
        return o
    return f


def kopf_wichtig(P):
    X = _x(P)
    return 0.30 * sk.maske_kugel(X, (0, -0.075, 0.885), (0.075, 0.075, 0.060), 0.6) + 0.15 + 0.55 * np.clip(sk.maske_kugel(X, (0, -0.105, 0.925), (0.055, 0.06, 0.050), 0.5) + sk.maske_kugel(X, (0, -0.105, 0.905), (0.022, 0.05, 0.035), 0.4), 0, 1) - 0.25 * sk.weich(P[:, 2], 0.83, 0.80)


def kopf_gewichte(P, W, namen):
    """Bart und Haar gehören zum Kopf, auch wo sie über Hals und Brust liegen."""
    k = sk.weich(P[:, 2], 0.835, 0.865) + (P[:, 1] < -0.055) * sk.weich(P[:, 2], 0.815, 0.835)
    k = np.clip(np.maximum(k, sk.weich(P[:, 1], 0.045, 0.06) * sk.weich(P[:, 2], 0.80, 0.82)), 0, 1)[:, None]
    Z = np.zeros_like(W)
    Z[:, namen.index('kopf')] = 1
    return W * (1 - k) + Z * k


def kopf_schnitt(o):
    """Abwicklung des Kopfes: das ganze Gesicht ist ein einziges Stück, Nähte liegen seitlich am Haar und unter dem Kinn."""
    P, T_ = szene.punkte(o), szene.dreiecke(o)
    X = P[T_]
    c = X.mean(1)
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    vorn = (c[:, 1] < -0.022) & (c[:, 2] > 0.845) & (n @ np.array([0, -0.75, 0.25]) > -0.12) & (n[:, 1] < 0.25)
    lab = np.zeros(len(T_), int)
    lab[~vorn] = 1 + netz.stuecke_auto(o, 6, nur=~vorn)
    return netz.raender_glaetten(o, lab, 12)


def unter_hut(c):
    """Alles, was im Hut steckt, fällt in der leichten Fassung weg."""
    m = K.kopfmass()[0]([0, -0.026, 0.9605])
    q = (c - m) @ (formen.drehung('x', -8) @ formen.drehung('y', 4))
    return q[:, 2] > -0.003


def unter_helm(c):
    m = K.kopfmass()[0]([0, -0.022, 0.9585])
    q = (c - m) @ formen.drehung('x', -4)
    return q[:, 2] > 0.002


def aermel_ansatz(P, teile, s, n=16):
    """Die ersten beiden Ringe des Ärmels sitzen genau im Armloch der fertigen Weste: Ring 1 am eingeschlagenen Rand, Ring 0 dahinter."""
    from leicht import randwege
    g, x = g_(), 1 if s == 'l' else -1
    W = szene.punkte(teile['weste'])
    loch = next(q for q in (W[np.array(k)] for k in randwege(teile['weste'])) if (q[:, 0] * x).min() > 0.05)
    a, b = g[f'{s}-shoulder'], g[f'{s}-elbow']
    u = (b - a) / np.linalg.norm(b - a)
    e1 = np.cross(u, [0, 1.0, 0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(u, e1)
    q = loch - a
    w0 = np.arctan2(q @ e2, q @ e1)
    i = np.argsort(w0)
    w = np.arange(n) * 2 * np.pi / n
    R = np.stack([np.interp(w, w0[i], loch[i, k], period=2 * np.pi) for k in range(3)], 1)
    m = R.mean(0)
    P = P.copy()
    P[n:2 * n] = m + (R - m) * 0.975 - [x * 0.0015, 0, 0]
    P[:n] = m + (R - m) * 0.86 - [x * 0.0140, 0, 0]
    return P


def riemen_auf(P, teile, d=0.0030):
    """Der Helmriemen liegt überall sichtbar auf der Wange und taucht nicht in die Haut."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    k = teile['kopf']
    baum = BVHTree.FromPolygons(szene.punkte(k).tolist(), szene.dreiecke(k).tolist())
    P = P.copy()
    for _ in range(3):
        for i, q in enumerate(P):
            ort, nor = baum.find_nearest(Vector(q))[:2]
            a = (Vector(q) - ort).dot(nor)
            if a < d:
                P[i] = q + np.array(nor) * (d - a)
    return P


def koller_taille(P, teile):
    """Am Bund liegt das Leder etwas enger an: beim Drehen bleibt es unter dem Harnischrand."""
    b = sk.weich(P[:, 2], 0.685, 0.655) * (np.abs(P[:, 0]) < 0.14)
    r = P[:, :2] - [0.0, -0.030]
    P[:, :2] -= r / np.linalg.norm(r, axis=1)[:, None] * (0.0065 * b)[:, None]
    return P


def unter_stoff(c):
    """Schultern und Brustseiten sieht man nie: vom Rumpf bleiben nur Hals und Ausschnitt."""
    return (c[:, 2] < 0.845) & ((np.abs(c[:, 0]) > 0.060) | (c[:, 1] > sk.weich(c[:, 2], 0.80, 0.83) * 0.08 - 0.03))


def krempel_gewichte(P, W, namen):
    """Umgekrempelter Ärmel: sitzt fest am Oberarm, nur der untere Rand geht beim Beugen etwas mit."""
    g = g_()
    Z = np.zeros_like(W)
    for s in 'lr':
        t, _ = armlage(P, g, s)
        m = P[:, 0] * (1 if s == 'l' else -1) > 0.02
        u = 0.38 * sk.weich(t, 0.92, 1.12)
        Z[m, namen.index('oberarm_' + s)] = (1 - u)[m]
        Z[m, namen.index('unterarm_' + s)] = u[m]
    return Z


def _mischung(P, namen, liste):
    """Gewichte nur nach Höhe: liste = [(z, knochen), …] von unten nach oben, dazwischen weich."""
    W = np.zeros((len(P), len(namen)))
    zz = np.array([z for z, _ in liste])
    for i, (z, k) in enumerate(liste):
        w = np.interp(P[:, 2], zz, np.eye(len(zz))[i])
        W[:, namen.index(k)] += w
    return W


def platte_gewichte(P, W, namen):
    """Stahl biegt sich nicht: der ganze Harnisch hängt am Brustkorb, nur der untere Rand geht etwas mit dem Bauch."""
    unten = sk.weich(P[:, 2], 0.600, 0.585)[:, None]
    return _mischung(P, namen, [(0.600, 'bauch'), (0.640, 'brust')]) * (1 - unten) + _mischung(P, namen, [(0.5, 'huefte')]) * unten


TAILLE = (('huefte', 0.55), ('bauch', 0.45))


def taille(P, W, namen, z0=0.578, z1=0.628):
    """Alles, was der Gürtel zusammenhält (Weste, Hemd, Hosenbund, Gürtel, Tasche), bewegt sich dort genau gleich."""
    Z = np.zeros_like(W)
    for k, a in TAILLE:
        Z[:, namen.index(k)] = a
    k = sk.maske_band(P[:, 2], z0 - 0.012, z1 + 0.012, 0.012)[:, None]
    return W * (1 - k) + Z * k


def nur_taille(P, W, namen):
    return taille(P, W, namen, -9, 9)


def weste_enger(P):
    """Stoffzipfel am unteren Ende des Armlochs an den Körper legen."""
    P = P.copy()
    x = np.abs(P[:, 0])
    k = sk.weich(P[:, 2], 0.625, 0.650) * sk.weich(P[:, 2], 0.780, 0.750)
    neu = np.where(x > 0.122, 0.122 + 0.010 * (1 - np.exp(-(x - 0.122) / 0.010)), x)
    P[:, 0] = np.sign(P[:, 0]) * (x * (1 - k) + neu * k)
    return P


def unter_weste(c):
    """Hemdstoff am Rücken, an den Seiten und in der Taille liegt ganz unter der Weste und fällt in der leichten Fassung weg (Ärmel sind ein eigenes Teil)."""
    x = np.abs(c[:, 0])
    spalt = np.interp(c[:, 2], [0.48, 0.56, 0.60, 0.68, 0.76, 0.83], [0.040, 0.027, 0.022, 0.026, 0.040, 0.058])
    neben = (x > spalt + 0.020) & (c[:, 1] < 0) & (c[:, 2] < 0.80)      # vorn bleibt nur der sichtbare Streifen mit etwas Rand
    return neben | (x > 0.104) | ((x > 0.080) & (c[:, 2] > 0.70)) | ((c[:, 1] > -0.02) & (c[:, 2] < 0.835)) | ((c[:, 1] > -0.05) & (c[:, 2] < 0.70))


def nur_arm(P, W, namen, staerke=None):
    """Ärmel hängen nur am Arm, auch wenn sie dicht am Rumpf liegen. Am Ellenbogen gehen sie weich in den Unterarm über."""
    g = g_()
    Z = np.zeros_like(W)
    for s in 'lr':
        t, _ = armlage(P, g, s)
        m = P[:, 0] * (1 if s == 'l' else -1) > 0.02
        u = 0.5 * sk.weich(t, 0.80, 1.00) + 0.5 * sk.weich(t, 1.00, 1.20)
        Z[m, namen.index('oberarm_' + s)] = (1 - u)[m]
        Z[m, namen.index('unterarm_' + s)] = u[m]
    k = np.ones(len(P)) if staerke is None else staerke
    return W * (1 - k[:, None]) + Z * k[:, None]


def hemd_gewichte(P, W, namen):
    """Hemdbrust: vorn folgt sie dem Körper, zu den Seiten hin nur dem Rumpf und nie dem Arm."""
    Z = weste_gewichte(P, W, namen)      # genau wie die Weste darüber – so sticht beim Bücken nichts durch
    k = np.maximum(sk.weich(P[:, 2], 0.835, 0.805), sk.weich(np.abs(P[:, 0]), 0.050, 0.075))
    return taille(P, W * (1 - k[:, None]) + Z * k[:, None], namen)


def aermel_gewichte(P, W, namen, n=16):
    """Der Ärmel folgt dem Arm; sein Ansatz im Armloch bewegt sich genau wie die Weste daneben, damit dort keine Lücke aufgeht."""
    A = krempel_gewichte(P, W, namen)
    Z = weste_gewichte(P, W, namen)
    ST = np.array([-0.1, 0.0, 0.10, 0.24, 0.40, 0.56, 0.72, 0.86, 1.0])      # Ringe wie in arbeiter.aermel
    k = sk.weich(np.repeat(ST, n), 0.02, 0.42)[:, None]
    return A * k + Z * (1 - k)


def weste_gewichte(P, W, namen):
    """Die Weste hat keine Ärmel: sie hängt am Brustkorb, auf der Schulter geht sie weich mit dem Schlüsselbein mit, am Rand des Armlochs ein wenig mit dem Oberarm."""
    Z = _mischung(P, namen, [(0.600, 'bauch'), (0.660, 'brust')])
    for s in 'lr':
        x = P[:, 0] * (1 if s == 'l' else -1)
        k = 0.60 * sk.weich(x, 0.045, 0.110) * sk.weich(P[:, 2], 0.735, 0.815)
        Z *= (1 - k)[:, None]
        Z[:, namen.index('schulter_' + s)] += k
        # Rand des Armlochs: der Stoff wird vom Arm ein Stück mitgenommen, sonst schneidet er beim Heben in den Ärmel
        k = 0.30 * sk.weich(x, 0.088, 0.122) * sk.weich(P[:, 2], 0.70, 0.76)
        Z *= (1 - k)[:, None]
        Z[:, namen.index('oberarm_' + s)] += k
    unten = sk.weich(P[:, 2], 0.590, 0.570)[:, None]           # der Schoß unter dem Gürtel folgt Hüfte und Schenkeln
    return taille(P, Z * (1 - unten) + W * unten, namen)


def kragen_gewichte(P, W, namen):
    """Hemdkragen: am Hals geht er mit dem Hals, sein äußerer Rand liegt auf der Weste und bewegt sich mit ihr."""
    k = sk.weich(np.hypot(P[:, 0], P[:, 1] + 0.004), 0.048, 0.070)[:, None]
    return W * (1 - k) + weste_gewichte(P, W, namen) * k


def koller_gewichte(P, W, namen):
    """Koller: unter dem Harnisch genau wie der Stahl, ab der Schulter wie der Arm."""
    g = g_()
    u = sk.weich(P[:, 2], 0.645, 0.612)[:, None]          # am Bund wie Gürtel und Schöße
    Z = platte_gewichte(P, W, namen) * (1 - u) + nur_huefte(P, W, namen) * u
    k = np.zeros(len(P))
    for s in 'lr':
        t, _ = armlage(P, g, s)
        k = np.where(P[:, 0] * (1 if s == 'l' else -1) > 0.02, sk.weich(t, 0.02, 0.30), k)
    k = np.maximum(k, sk.weich(P[:, 2], 0.815, 0.835))[:, None]
    return W * k + Z * (1 - k)


def hosenbund_gewichte(P, W, namen):
    return taille(P, W, namen)


def nur_rumpf(P, W, namen):
    return _mischung(P, namen, [(0.840, 'brust'), (0.870, 'hals')])


def nur_huefte(P, W, namen):
    return _mischung(P, namen, [(0.5, 'huefte')])


def _schwung(P):
    return 0.94 * sk.weich(P[:, 2], 0.600, 0.500)


def hose_gewichte(P, W, namen):
    """Unter den Schößen darf die Hose nicht stärker mit dem Schenkel gehen als der Schoß darüber – sonst sticht sie durch."""
    s = [namen.index('oberschenkel_l'), namen.index('oberschenkel_r')]
    ist = W[:, s].sum(1)
    soll = np.where(P[:, 2] > 0.515, np.minimum(ist, 0.95 * _schwung(P)), ist)
    W = W.copy()
    W[:, s] *= (soll / np.maximum(ist, 1e-6))[:, None]
    W[:, namen.index('huefte')] += ist - soll
    # Rund ums Knie zählt nur die Höhe: Der Saum beugt sich als ganzer Ring mit, sonst knüllt er sich beim Fallen zu Zacken
    for s, seite in (('l', P[:, 0] > 0), ('r', P[:, 0] <= 0)):
        o, u = namen.index('oberschenkel_' + s), namen.index('unterschenkel_' + s)
        k = seite & (P[:, 2] < 0.40)
        bein = W[k][:, [o, u]].sum(1)
        t = KNIE_SAUM * sk.weich(-P[k, 2], -0.36, -0.235)
        tief = P[k, 2] < 0.275                  # der Trichter innen im Saum steckt im Stiefel und geht ganz mit dem Unterschenkel
        if tief.sum() > 6:
            Q = P[k, :2][tief]
            r = np.linalg.norm(P[k, :2] - (Q.min(0) + Q.max(0)) / 2, axis=1)
            innen = sk.weich(-r, -0.80 * np.percentile(r[tief], 85), -0.66 * np.percentile(r[tief], 85)) * tief
            t = t * (1 - innen) + innen
        W[k, u], W[k, o] = bein * t, bein * (1 - t)
    return W


KNIE_SAUM = 0.30


def hose_schmal(P):
    """Unter den Schößen liegt die Hose etwas enger an, damit keine Falte durch den Seitenschlitz sticht."""
    P = P.copy()
    k = 0.15 * sk.weich(P[:, 2], 0.345, 0.480) + 0.10 * sk.weich(P[:, 2], 0.470, 0.525)
    P[:, 0] *= 1 - k
    P[:, 1] = -0.012 + (P[:, 1] + 0.012) * (1 - k)
    return P


def hemd_schmal(P, teile, name='hemd'):
    """Wo die Weste über dem Hemd liegt, schaut kein Hemdstoff durch: ganze Dreiecke unter die Weste drücken."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    w, h = teile['weste'], teile[name]
    for m in (w.data, h.data):
        m.calc_loop_triangles()
    Dw = [tuple(t.vertices) for t in w.data.loop_triangles]
    D = np.array([t.vertices for t in h.data.loop_triangles])
    baum = BVHTree.FromPolygons([tuple(p) for p in szene.punkte(w)], Dw)
    n = 6
    B = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)]) / n
    P = P.copy()
    for runde in range(1, 7):
        schub = np.zeros_like(P)
        for d in D:
            for q in B @ P[d]:
                ort, nor = baum.find_nearest(Vector(q), 0.02)[:2]
                if ort is None:
                    continue
                v = q - np.array(ort)
                nor = np.array(nor)
                s = v @ nor
                if s > -0.003 and np.linalg.norm(v - nor * s) < 0.0015:
                    k = np.linalg.norm(schub[d], axis=1) < s + 0.004
                    schub[d[k]] = -nor * (s + 0.004)
        if not schub.any():
            break
        P += schub
        zu = P - szene.punkte(h)          # höchstens so weit, dass der Stoff nicht in den Körper gerät
        l = np.linalg.norm(zu, axis=1)
        P -= zu * (1 - 0.022 / np.maximum(l, 0.022))[:, None]
    print(name, 'unter der Weste: Runden', runde, 'verschoben höchstens', round(float(np.linalg.norm(P - szene.punkte(h), axis=1).max()), 4))
    return P


def schaerpe_gewichte(P, W, namen):
    """Oben liegt die Feldbinde am Harnisch, ihre hängenden Enden gehen mit dem linken Schoß mit."""
    k = (_schwung(P) * (P[:, 2] < 0.585))[:, None]
    Z = np.zeros_like(W)
    Z[:, namen.index('oberschenkel_l')] = 1
    return platte_gewichte(P, W, namen) * (1 - k) + Z * k


def schoss_gewichte(P, W, namen):
    """Schöße: oben fest an der Hüfte, unten schwingen sie mit den Oberschenkeln."""
    k = _schwung(P)
    l = sk.weich(P[:, 0], -0.030, 0.030)
    Z = np.zeros_like(W)
    Z[:, namen.index('huefte')] = 1 - k
    Z[:, namen.index('oberschenkel_l')] = k * l
    Z[:, namen.index('oberschenkel_r')] = k * (1 - l)
    return Z


def nur_schienbein(P, W, namen):
    Z = np.zeros_like(W)
    Z[:, namen.index('unterschenkel_l')] = P[:, 0] > 0
    Z[:, namen.index('unterschenkel_r')] = P[:, 0] <= 0
    return Z


def kollerarm_gewichte(P, W, namen):
    """Jeder Ring des Ärmels ist als Ganzes gewichtet: Brust → Schulterblatt → Oberarm → Unterarm, in kleinen Schritten."""
    from soldat import ARM_RINGE, ARM_SPALTEN
    s = 'l' if P[0, 0] > 0 else 'r'
    #        Brust  Schulter Oberarm Unterarm
    R = ((1.00, 0.00, 0.00, 0), (0.62, 0.30, 0.08, 0), (0.30, 0.40, 0.30, 0), (0.08, 0.30, 0.62, 0), (0, 0.06, 0.94, 0), (0, 0, 1, 0), (0, 0, 0.84, 0.16), (0, 0, 0.5, 0.5), (0, 0, 0.15, 0.85), (0, 0, 0, 1), (0, 0, 0, 1))
    assert len(R) == len(ARM_RINGE) and len(P) == len(R) * ARM_SPALTEN
    Z = np.zeros_like(W)
    Q = np.repeat(np.array(R, float), ARM_SPALTEN, 0)
    Z[:, namen.index('oberarm_' + s)] = Q[:, 2]
    Z[:, namen.index('unterarm_' + s)] = Q[:, 3]
    Z[:, namen.index('schulter_' + s)] = Q[:, 1]
    Z += platte_gewichte(P, W, namen) * Q[:, :1]
    return Z


# Schichten von außen nach innen: das untere Teil wird überall ein Stück unter das obere gedrückt (oben, unten, Abstand)
SCHICHT = dict(arbeiter=[('guertel', 'weste', 0.0012), ('weste', 'hemd', 0.003), ('weste', 'hose', 0.006), ('guertel', 'hemd', 0.002), ('guertel', 'hose', 0.002), ('krempel_l', 'aermel_l', 0.0025), ('krempel_r', 'aermel_r', 0.0025),
                         ('hose', 'struempfe', 0.004), ('schuhe', 'struempfe', 0.003), ('hemd', 'kopf', 0.004), ('kragen', 'kopf', 0.003), ('krempel_l', 'hand_l', 0.002), ('krempel_r', 'hand_r', 0.002)],
               soldat=[('schaerpe', 'guertel', 0.003), ('schaerpe', 'harnisch', 0.003), ('schaerpe', 'schoesse', 0.004), ('kragen', 'schaerpe', 0.003), ('guertel', 'schoesse', 0.002), ('guertel', 'harnisch', 0.001), ('harnisch', 'koller', 0.007), ('harnisch', 'kollerarm_l', 0.005), ('harnisch', 'kollerarm_r', 0.005), ('schulterriemen', 'kollerarm_l', 0.003), ('schulterriemen', 'kollerarm_r', 0.003), ('kollerarm_l', 'koller', 0.004), ('kollerarm_r', 'koller', 0.004), ('harnisch', 'kopf', 0.005), ('kragen', 'kopf', 0.003),
                       ('schoesse', 'hose', 0.005), ('stulpen', 'hose', 0.003), ('hose', 'stiefel', 0.004), ('handstulpe_l', 'kollerarm_l', 0.003), ('handstulpe_r', 'kollerarm_r', 0.003), ('handstulpe_l', 'handschuh_l', 0.002), ('handstulpe_r', 'handschuh_r', 0.002)])


GESICHT = lambda c: 0.75 + 7.5 * sk.maske_kugel(c, (0, -0.10, 0.925), (0.060, 0.075, 0.062), 0.75)  # noqa: E731


def am_guertel(P, rd=None):
    """Unter dem Gürtel etwas nach innen, damit der Gürtel überall oben liegt."""
    k = sk.maske_band(P[:, 2], 0.582, 0.617, 0.006)
    d = P[:, :2] - [0, -0.012]
    r = np.linalg.norm(d, axis=1)
    P[:, :2] -= d * (0.0025 * k / np.maximum(r, 1e-6))[:, None]
    return P


def hose_mit_futter(haut, aus):
    """Weite Hose des Soldaten: unten zieht sich der Stoff nach innen in den Stiefel – so klafft beim Knien nichts."""
    from leicht import randwege
    o = szene.kopie(aus('s_hose_roh', 'hose'), 'q')
    o.modifiers.clear()
    P, F, n = [szene.punkte(o)], szene.dreiecke(o).tolist(), len(o.data.vertices)
    for w in randwege(o):
        k = np.array(w[:-1])
        if w[0] != w[-1] or len(k) < 20 or P[0][k][:, 2].mean() > 0.35:
            continue
        Q = P[0][k]
        m = Q.mean(0)
        for i, (enger, z) in enumerate(((0.90, -0.007), (0.62, -0.010), (0.55, -0.045))):
            R = m + (Q - m) * [enger, enger, 0.4 if i else 0.8] + [0, 0, z]
            P.append(R)
            alt = k if i == 0 else np.arange(n - len(k), n)
            neu = np.arange(n, n + len(k))
            for a in range(len(k)):
                b = (a + 1) % len(k)
                F += [[alt[b], alt[a], neu[a]], [alt[b], neu[a], neu[b]]]
            n += len(k)
    return szene.netz('hose', np.concatenate(P), F)


def geglaettet(quelle, runden=10):
    def f(haut, aus):
        o = szene.kopie(aus(*quelle), 'q')
        o.modifiers.clear()
        sk.glaetten(o, runden, 0.6)
        return o
    return f


def gefuellt(quellen, feinheit=0.0022):
    """Wie dicht(), aber innen ausgefüllt (Schuh, Stiefel, Handschuh): keine unsichtbaren Innenflächen."""
    def f(haut, aus):
        from leicht import huelle
        o = huelle([aus(l, n) for l, n in quellen], feinheit)
        sk.glaetten(o, 3, 0.5)
        sk.verschieben(o, np.full(len(o.data.vertices), -feinheit * 0.6))      # die Hülle ist etwas zu dick
        P = szene.punkte(o)
        P[:, 2] = np.where(P[:, 2] < 0.004, 0.0, P[:, 2])     # flache Sohle genau auf dem Boden
        szene.setze_punkte(o, P)
        return o
    return f


def schuh_wichtig(P):
    """Spitze und Sohlenrand rund halten – das ist der Umriss, den man sieht."""
    return 0.9 * sk.weich(P[:, 1], -0.055, -0.085) + 0.35 * sk.weich(P[:, 2], 0.03, 0.01)


def weste_wichtig(P):
    """Saum, Vorderkanten und Schultern sauber halten."""
    return 0.5 * sk.weich(P[:, 2], 0.53, 0.505) + 0.5 * sk.weich(P[:, 2], 0.79, 0.82)


def dicht(quellen, groesse=0.0020):
    """Mehrere Teile zu einer geschlossenen Haut verschmelzen, bevor verkleinert wird (Schuh mit Sohle und Riemen)."""
    def f(haut, aus):
        o = szene.verbinden([szene.kopie(aus(l, n), 'q') for l, n in quellen])
        netz.voxel(o, groesse)
        return o
    return f


TEILE = dict(arbeiter=[
    dict(name='kopf', form=kopf_form(0.735), fein=[('a_kopf', 'kopf'), ('a_kopf', 'haare'), ('a_kopf', 'brauen'), ('a_kopf', 'augapfel_l'), ('a_kopf', 'augapfel_r')], nah=1000, schnittmuster=kopf_schnitt, bild=1.3, bildteil=GESICHT,
         unter=['hemd'], weg=lambda c: unter_hut(c) | unter_stoff(c), tiefe=0.03, rand=12, wichtig=kopf_wichtig, gewichte=kopf_gewichte, kaefig=0.013),
    dict(name='hut', fertig=True, form=[('a_hut_form', 'hut')], fein=[('a_hut', 'hut'), ('a_hut', 'hutband')], nah=640, stuecke=5, knochen='kopf', kaefig=0.010),
    dict(name='hand_l', form=hand_form('l', 0.90), fein=[('a_kopf', 'hand_l'), ('a_kopf', 'armhaar_l')], nah=286, stuecke=4, bild=1.1, kaefig=0.006, glatt=0),
    dict(name='hand_r', form=hand_form('r', 0.90), fein=[('a_kopf', 'hand_r'), ('a_kopf', 'armhaar_r')], nah=286, stuecke=4, bild=1.1, kaefig=0.006, glatt=0),
    dict(name='hemd', fertig=True, form=[('a_hemd_licht', 'hemd')], fein=[('a_hemd', 'hemd'), ('a_hemd', 'schnur')], nah=224, stuecke=2, anpassen=am_guertel, weit=0.02, kaefig=0.018, gewichte=hemd_gewichte),
    dict(name='aermel_l', fertig=True, form=[('a_aermel_form', 'aermel_l')], fein=[('a_aermel', 'aermel_l')], nah=256, nachher=lambda P, teile: aermel_ansatz(P, teile, 'l'), stuecke=2, weit=0.03, kaefig=0.018, gewichte=aermel_gewichte),
    dict(name='aermel_r', fertig=True, form=[('a_aermel_form', 'aermel_r')], fein=[('a_aermel', 'aermel_r')], nah=256, nachher=lambda P, teile: aermel_ansatz(P, teile, 'r'), stuecke=2, weit=0.03, kaefig=0.018, gewichte=aermel_gewichte),
    dict(name='krempel_l', fertig=True, form=[('a_krempel_form', 'krempel_l')], fein=[('a_hemd', 'krempel_l')], nah=110, stuecke=2, weit=0.03, gewichte=krempel_gewichte),
    dict(name='krempel_r', fertig=True, form=[('a_krempel_form', 'krempel_r')], fein=[('a_hemd', 'krempel_r')], nah=110, stuecke=2, weit=0.03, gewichte=krempel_gewichte),
    dict(name='kragen', form=[('a_kragen_form', 'kragen')], fein=[('a_hemd', 'kragen')], nah=150, stuecke=2, weit=0.02, gewichte=kragen_gewichte),
    dict(name='weste', form=geglaettet(('a_weste_roh', 'weste'), 30), fein=[('a_weste', 'weste'), ('a_weste', 'zinnknoepfe'), ('a_weste', 'klappe_l'), ('a_weste', 'klappe_r')], nah=548, kante=0.0045, stuecke=3, weit=0.03, anpassen=am_guertel, wichtig=weste_wichtig, gewichte=weste_gewichte, schnitt=weste_enger),
    dict(name='hose', form=[('a_hose_roh', 'hose')], fein=[('a_hose', n) for n in ('hose', 'latz', 'hosenknopf', 'flicken', 'bund_l', 'bund_r', 'bandschleife_l', 'bandschleife_r')], nah=500, saum=0.009, stuecke=5, unter=['weste'], tiefe=0.03, rand=3, weit=0.03, kaefig=0.014, gewichte=hosenbund_gewichte),
    dict(name='struempfe', form=[('a_strumpf_roh', 'strumpf')], fein=[('a_strumpf', 'strumpf')], nah=170, stuecke=4, bild=0.7, unter=['schuhe'], tiefe=0.03, rand=5),
    dict(name='schuhe', form=gefuellt([('a_schuhe', n) for n in ('schuh_l', 'sohle_l', 'schuh_r', 'sohle_r')]), fein=[('a_schuhe', n) for n in ('schuh_l', 'sohle_l', 'schuh_r', 'sohle_r')], nah=466, wichtig=schuh_wichtig, stuecke=8, bild=0.8, kaefig=0.010),
    dict(name='guertel', fertig=True, form=[('a_guertel_form', 'guertel'), ('a_guertel_form', 'zunge'), ('a_guertel_form', 'rahmen')], fein=[('a_guertel', n) for n in ('guertel', 'zunge', 'rahmen', 'dorn')], nah=210, stuecke=4, weit=0.03, kaefig=0.005, gewichte=nur_taille),
    dict(name='tasche', form=[('a_tasche', 'tasche'), ('a_tasche', 'messer')], fein=[('a_tasche', 'tasche'), ('a_tasche', 'messer')], nah=160, stuecke=6, gewichte=nur_taille, kaefig=0.006),
    dict(name='axt', fertig=True, form=[('a_axt_form', 'axt_nah')], fein=[('a_axt', 'axt')], nah=180, stuecke=4, knochen='werkzeug_r', kaefig=0.004, bild=0.8),
    dict(name='last', fertig=True, form=[('a_last_form', 'last_nah')], fein=[('a_last', 'last')], nah=170, stuecke=4, knochen='last', kaefig=0.010, bild=0.4),
], soldat=[
    dict(name='kopf', form=kopf_form(0.735), fein=[('s_kopf', 'kopf'), ('s_kopf', 'haare'), ('s_kopf', 'brauen'), ('s_kopf', 'augapfel_l'), ('s_kopf', 'augapfel_r')], nah=926, schnittmuster=kopf_schnitt, bild=1.3, bildteil=GESICHT,
         unter=['harnisch'], weg=lambda c: unter_helm(c) | unter_stoff(c), tiefe=0.03, rand=12, wichtig=kopf_wichtig, gewichte=kopf_gewichte, kaefig=0.013),
    dict(name='helm', fertig=True, form=[('s_helm_form', 'helm')], fein=[('s_helm', 'helm'), ('s_helm', 'rosetten'), ('s_helm', 'huelse')], nah=650, stuecke=8, bild=1.1, knochen='kopf', kaefig=0.007),
    dict(name='wangen', fertig=True, form=[('s_helm_form', 'wangen')], fein=[('s_helm', 'wangen')], nah=60, stuecke=2, bild=2.0, knochen='kopf', kaefig=0.004, nachher=riemen_auf),
    dict(name='busch', fertig=True, form=[('s_busch_form', 'busch')], fein=[('s_busch', 'busch')], nah=258, stuecke=6, bild=0.8, knochen='feder', kaefig=0.010),
    dict(name='kragen', fertig=True, form=[('s_kragen_form', 'kragen')], fein=[('s_kragen', 'kragen')], nah=160, stuecke=2, weit=0.02, gewichte=nur_rumpf),
    dict(name='koller', form=geglaettet(('s_koller_roh', 'koller'), 4), fein=[('s_koller', 'koller')], nah=106, stuecke=3, unter=['harnisch'], behalten=lambda P: (P[:, 2] < 0.655) & (np.abs(P[:, 0]) < 0.14), weg=lambda c: (np.abs(c[:, 0]) > 0.128) | (c[:, 2] < 0.600), tiefe=0.03, rand=3, weit=0.02, gewichte=koller_gewichte, nachher=koller_taille, umgebung=[]),
    dict(name='kollerarm_l', fertig=True, form=[('s_kollerarm_form', 'kollerarm_l')], fein=[('s_koller', 'koller')], nah=240, stuecke=2, kaefig=0.012, gewichte=kollerarm_gewichte, umgebung=[]),
    dict(name='kollerarm_r', fertig=True, form=[('s_kollerarm_form', 'kollerarm_r')], fein=[('s_koller', 'koller')], nah=240, stuecke=2, kaefig=0.012, gewichte=kollerarm_gewichte, umgebung=[]),
    dict(name='schoesse', fertig=True, form=[('s_schoesse_form', 'schoesse')], fein=[('s_schoesse', 'schoesse')], nah=96, stuecke=5, weit=0.03, gewichte=schoss_gewichte, umgebung=['guertel']),
    dict(name='harnisch', fertig=True, form=[('s_harnisch_licht', n) for n in ('platte_vorn', 'platte_hinten')], fein=[('s_harnisch', n) for n in ('platte_vorn', 'platte_hinten', 'riemen')], nah=440, stuecke=5, bild=1.1, weit=0.03, gewichte=platte_gewichte),
    dict(name='schulterriemen', fertig=True, form=[('s_harnisch_form', 'schulterriemen')], fein=[('s_harnisch', 'riemen')], nah=64, stuecke=2, knochen='brust', kaefig=0.008),
    dict(name='guertel', fertig=True, form=[('s_guertel_form', 'guertel')], fein=[('s_guertel', 'guertel')], nah=180, stuecke=4, weit=0.03, gewichte=nur_huefte, kaefig=0.005),
    dict(name='scheide', fertig=True, form=[('s_guertel_form', 'scheide')], fein=[('s_guertel', 'scheide')], nah=40, stuecke=4, knochen='gehaenge', kaefig=0.006),
    dict(name='schaerpe', fertig=True, form=[('s_schaerpe_form', 'schaerpe')], fein=[('s_schaerpe', 'schaerpe'), ('s_schaerpe', 'fransen')], nah=282, stuecke=6, weit=0.04, gewichte=schaerpe_gewichte, kaefig=0.007),
    dict(name='hose', form=hose_mit_futter, fein=[('s_hose', 'hose')], nah=340, stuecke=5, unter=['schoesse'], weg=lambda c: c[:, 2] > 0.535, umgebung=['schoesse', 'stulpen'], tiefe=0.03, rand=6, weit=0.03, kaefig=0.012, gewichte=hose_gewichte, schnitt=hose_schmal),
    dict(name='stiefel', form=gefuellt([('s_stiefel', n) for n in ('stiefel_l', 'sohle_l', 'stiefel_r', 'sohle_r')]), fein=[('s_stiefel', n) for n in ('stiefel_l', 'sohle_l', 'stiefel_r', 'sohle_r')], nah=392, wichtig=schuh_wichtig, stuecke=8, bild=0.8, kaefig=0.010, weit=0.02),
    dict(name='stulpen', fertig=True, form=[('s_stiefel_form', 'stulpen')], fein=[('s_stiefel', 'stulpe_l'), ('s_stiefel', 'stulpe_r')], nah=208, stuecke=4, bild=0.9, gewichte=nur_schienbein, kaefig=0.006),
    dict(name='handschuh_l', form=hand_form('l', 1.70, 0.0022), fein=[('s_handschuhe', 'handschuh_l')], nah=222, stuecke=4, bild=0.9, kaefig=0.006, glatt=0),
    dict(name='handschuh_r', form=hand_form('r', 1.70, 0.0022), fein=[('s_handschuhe', 'handschuh_r')], nah=222, stuecke=4, bild=0.9, kaefig=0.006, glatt=0),
    dict(name='handstulpe_l', fertig=True, form=[('s_handschuhe_form', 'handstulpe_l')], fein=[('s_handschuhe', 'handstulpe_l')], nah=72, stuecke=2, knochen='unterarm_l', kaefig=0.006),
    dict(name='handstulpe_r', fertig=True, form=[('s_handschuhe_form', 'handstulpe_r')], fein=[('s_handschuhe', 'handstulpe_r')], nah=72, stuecke=2, knochen='unterarm_r', kaefig=0.006),
    dict(name='schwert', fertig=True, form=[('s_schwert_form', 'schwert_nah')], fein=[('s_schwert', 'schwert')], nah=208, stuecke=6, knochen='werkzeug_r', kaefig=0.004, bild=0.9),
    dict(name='schildfeld', fertig=True, form=[('s_schild_form', 'schildfeld')], fein=[('s_schild', 'schildfeld')], nah=64, stuecke=2, knochen='schild_l', kaefig=0.005),
    dict(name='schild', fertig=True, form=[('s_schild_form', 'schild')], fein=[('s_schild', 'schild')], nah=206, stuecke=6, knochen='schild_l', kaefig=0.006, bild=0.8),
])


def besitzer(k, o):
    """Welche Punkte bekommen die Besitzerfarbe? Schärpe und Federbusch ganz, beim Schild zwei von vier Feldern."""
    n = len(o.data.vertices)
    if k in ('schaerpe', 'busch'):
        return np.ones(n)
    if k == 'schildfeld':
        # Felder hängen nicht zusammen: je zusammenhängendem Stück nach der Richtung seiner Mitte entscheiden
        z = zahlen('s_schild')
        P = szene.punkte(o) - z['M']
        quer = np.cross(z['n'], z['u'])
        nr = np.arange(n)
        K_ = szene.kanten(o)
        while True:
            alt = nr.copy()
            np.minimum.at(nr, K_[:, 0], nr[K_[:, 1]])
            np.minimum.at(nr, K_[:, 1], nr[K_[:, 0]])
            if (alt == nr).all():
                break
        w = np.zeros(n)
        for i in np.unique(nr):
            c = P[nr == i].mean(0)
            w[nr == i] = abs(c @ quer) > abs(c @ z['u'])
        return w
    return np.zeros(n)
