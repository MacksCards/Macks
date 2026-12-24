"""Bewegungen des Rotwilds: stehen (sichert), aesen, gehen, fliehen (hohe Sprünge), fallen."""
from hirsch_leicht import *
from gangwerk import *
from hirsch_leicht import t as T_

STAND = dict(hals=(0, 0, 0), hals2=(0, 0, 0), kopf=(0, 0, 0), huefte=(0, 0, 0), ruecken=(0, 0, 0), brust=(0, 0, 0), schulterblatt_vl=(0, 0, 0), schulterblatt_vr=(0, 0, 0))
SV = dict(vl=(0.4, -3.2, 0), vr=(0, 2.2, 0), hl=(0, 6.0, 0), hr=(-0.2, -4.0, 0))
SR = dict(vl=-3.0, vr=1.5, hl=5.0, hr=-3.5)
MUFFEL_U = K.welt((0, 36.5, -9.6))


def _ohren(G, g, wert):
    """Lauscherstellung über die Zeit: wert(phase, seite ±1) → (nicken, drehen)."""
    n = G.rig.nr

    def z(ph, R, t):
        for q, s in ((1, 'l'), (-1, 'r')):
            a, b = wert(ph, q)
            R[n[f'ohr_{s}']] = R[n[f'ohr_{s}']] @ dreh(a, q * b, 0)
    g.zusatz.append(z)


def stehen(G):
    """Sichert: Kopf ruckt herum, verharrt, die Lauscher spielen einzeln."""
    d = 8.0
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'stehen', d, weich=False)
    A = dict(hals=(-3, 2, 0), hals2=(-3, 3, 0), kopf=(3, 3, 0))
    B = dict(hals=(-4, 11, 0), hals2=(-4, 16, 1), kopf=(3, 20, 3))
    C = dict(hals=(-1, -9, 0), hals2=(-2, -13, -1), kopf=(3, -17, -3))
    for s, w, l, h in ((0.0, A, (0, 0, 0), 0), (0.7, A, (0.2, 0, -0.1), 0.3), (1.05, B, (0.5, 0.1, -0.2), 0.8), (3.1, B, (0.7, 0.2, -0.3), 1.1), (3.45, mehr(A, hals=(-1, 0, 0)), (0.2, 0, -0.1), 0.2), (4.4, mehr(A, hals=(-1, 0, 0)), (-0.3, 0, -0.1), -0.4),
                       (4.8, C, (-0.6, 0, -0.2), -0.9), (6.6, C, (-0.7, 0, -0.3), -1.1), (7.1, A, (-0.2, 0, -0.1), -0.3)):
        g.pose(p(s), {'huefte': cm(*l)}, **mehr(STAND, **w, huefte=(0.1 * abs(h), 0.4 * h, h), brust=(0, 0, -0.7 * h)))
    for k in BEINE:
        G.bein(g, k, SR[k], versatz=SV[k])
    G.leben(g, 3, tiefe=0.4, ohren=(('l', p(1.5), p(2.3), 26), ('r', p(2.4), p(3.0), 30), ('r', p(3.6), p(4.2), 24), ('l', p(5.2), p(6.0), 32)), schweif=((p(1.6), p(2.6), 22, 3.2), (p(5.0), p(6.2), 20, 3.0)),
            kauen=((p(3.5), p(4.6), 3),), blinzeln=(p(0.9), p(3.3), p(4.6), p(6.9)), kau=(2.6, 3.0))
    v = bw.verlauf({0: (0, 0), p(1.0): (0, 0), p(1.5): (6, 16), p(3.0): (6, 14), p(3.6): (0, -4), p(4.7): (0, 0), p(5.2): (-4, 14), p(6.4): (-4, 10), p(7.2): (0, 0)}, weich=False)
    _ohren(G, g, lambda ph, q: v(ph) * [1, 1 if q > 0 else -0.6])
    return g


def _unten(G, lage, z, dr=0.0, nick=0.0):
    """Hals fast senkrecht hinab, der Kopf steht aufrecht vor den Vorderläufen, das Maul im Gras. → (Winkel, Lage)"""
    pose = dict(huefte=(8, 0, 0), ruecken=(2.5, 0, 0), brust=(14, 0, 0), schulterblatt_vl=(-12, 0, 0), schulterblatt_vr=(-6, 0, 0))
    w, d = G.tief(pose, lage, 'kopf', MUFFEL_U, z, lambda k: dict(hals=(66 * k, dr * 0.35, 0), hals2=(48 * k, dr * 0.4, 0), kopf=(-78 * k + nick, dr * 0.4, 0)), (0.3, 1.25),
                  dehnen=lambda k: dict(hals2=(0, -2.0 * k, 3.0 * k), kopf=(0, -1.5 * k, 3.4 * k)))
    return w, {'huefte': cm(*lage), **d}


def aesen(G):
    d = 9.0
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'aesen', d, weich=False, unten_von=0.0, unten_bis=round(6.6 / d, 4))
    L = (0, -2.0, -5.5)

    def setze(s, z=1.0, dr=0.0, nick=0.0):
        w, l = _unten(G, L, z, dr, nick)
        g.pose(p(s), l, **w)
    seite = 0
    for i, (s, neu) in enumerate(((0.0, 6), (0.95, 10), (1.9, 2), (2.85, -6), (3.8, -11), (4.75, -4), (5.7, 0))):     # rupfen: fassen, Ruck, neu ansetzen
        setze(s, 1.4, seite)
        setze(s + 0.30, 0.9, seite, 3)
        setze(s + 0.48, 4.6, seite - 2, -6)
        setze(s + 0.70, 3.0, (seite + neu) / 2, 0)
        seite = neu
    # kurz aufwerfen und sichern, kauen, wieder hinunter
    H = mehr(STAND, huefte=(1.5, 0, 0), brust=(2, 0, 0), hals=(34, 5, 0), hals2=(8, 8, 0), kopf=(-16, 10, 2))
    oben = {'huefte': cm(0, -0.8, -1.6), 'hals2': cm(0, 0, 0), 'kopf': cm(0, 0, 0)}
    setze(6.6, 2.0)
    g.pose(p(7.15), oben, **H)
    g.pose(p(8.2), oben, **mehr(H, hals=(33, 6, 0), kopf=(-15, 12, 2)))
    for k in BEINE:
        G.bein(g, k, SR[k] + dict(vl=-14, vr=10).get(k, 1), versatz=np.array(SV[k]) + [dict(vl=1.5, vr=-1.5).get(k, 0), dict(vl=-20, vr=10).get(k, 0), 0])
    G.leben(g, 3, tiefe=0.4, ohren=(('l', p(1.2), p(1.9), 26), ('r', p(3.1), p(3.8), 28), ('l', p(7.1), p(7.7), 30), ('r', p(7.5), p(8.1), 26)), schweif=((p(0.6), p(2.0), 22, 3.0), (p(4.4), p(6.0), 20, 2.8)),
            kauen=((p(0.3), p(6.3), 8), (p(7.1), p(8.6), 4)), blinzeln=(p(0.8), p(3.4), p(5.6), p(7.4)), kau=(3.0, 3.4))
    return g


SCHRITT = 128.0


def gehen(G):
    g = bw.Bewegung(G.rig, 'gehen', 1.1333, SCHRITT * CM)
    st = 21 / 34
    g.halbschritt(0.00, {'huefte': cm(0.8, 0.0, -1.5)}, huefte=(0.6, 1.8, -1.5), ruecken=(0, -1.3, 0.6), brust=(-0.3, -1.3, 1.1), hals=(6.5, 0.6, 0), hals2=(3.5, 0.6, 0), kopf=(-5.5, 0.3, 0))
    g.halbschritt(0.125, {'huefte': cm(1.0, 0.3, -0.8)}, huefte=(0.2, 1.1, -1.8), ruecken=(0, -0.8, 0.8), brust=(0.2, -0.6, 1.3), hals=(3.5, 0.3, 0), hals2=(2.8, 0.3, 0), kopf=(-3.5, 0.2, 0))
    g.halbschritt(0.25, {'huefte': cm(0.6, 0.0, -1.2)}, huefte=(-0.5, 0.0, -0.9), ruecken=(0, 0.2, 0.3), brust=(0.5, 0.7, 0.5), hals=(0.5, -0.3, 0), hals2=(0.5, -0.5, 0), kopf=(-0.5, -0.2, 0))
    g.halbschritt(0.375, {'huefte': cm(0.1, -0.3, -1.0)}, huefte=(-0.1, -1.0, 0.6), ruecken=(0, 0.8, -0.3), brust=(0.0, 1.3, -0.4), hals=(3.0, -0.6, 0), hals2=(1.6, -0.6, 0), kopf=(-2.5, -0.3, 0))
    for k, b in (('hl', 0.0), ('vl', 8 / 34), ('hr', 0.5), ('vr', 0.5 + 8 / 34)):
        if k[0] == 'v':
            w = {0.0: -20, 0.10: -14, 0.32: 3, 0.45: 14, 0.55: 21, 0.62: 28, 0.73: 48, 0.84: 14, 0.94: -17}
            G.tritt(g, k, SCHRITT, b, st, 8.5, -5, w, 46, 1.5, frei=1.4)
            for x, a in ((0.0, -8), (0.32, 0), (0.62, 8), (0.82, 1)):
                g.pose((x + b) % 1, **{f'schulterblatt_{k}': (a, 0, 0)})
        else:
            w = {0.0: -12, 0.12: -8, 0.35: 4, 0.55: 22, 0.62: 34, 0.74: 42, 0.86: 12, 0.95: -8}
            G.tritt(g, k, SCHRITT, b, st, 7.5, -3, w, 50, 1.5, frei=1.4)
    G.leben(g, 1, tiefe=0.3, blinzeln=(0.36,))
    _ohren(G, g, lambda ph, q: (3.5 * np.sin(4 * np.pi * ph - 0.6), 5 + 4 * np.sin(2 * np.pi * ph + q)))
    return g


SPRUNG = 350.0


def fliehen(G):
    """Gestreckte, hohe Fluchten: Hinterläufe drücken fast zusammen ab, langes Schweben, Kopf hoch, Wedel aufgestellt."""
    g = bw.Bewegung(G.rig, 'fliehen', 0.6, SPRUNG * CM, schwebephase=True)
    st = 3 / 18
    P = lambda ph, z, y, hu, ru, br, ha, h2, ko: g.pose(ph, {'huefte': cm(0, y, z)}, huefte=(hu, 0, 0), ruecken=(ru, 0, 0), brust=(br, 0, 0), hals=(ha, 0, 0), hals2=(h2, 0, 0), kopf=(ko, 0, 0), schwanz1=(62 + 6 * np.sin(6.28 * ph), 0, 0))  # noqa: E731
    P(0.00, -5.0, -4, 1.5, 5.0, 3.0, 0, 1, 0)
    P(0.14, -8.5, -2, -2.0, 2.0, 0.5, 2, 2, -1)
    P(0.28, -5.5, 3, -4.0, -3.0, -2.0, 6, 3, -3)
    P(0.44, -2.0, 4, -0.5, -3.0, -1.5, 7, 4, -6)
    P(0.60, -5.0, 2, 5.0, -1.0, 0.0, 5, 3, -7)
    P(0.74, -7.0, 0, 7.5, 2.0, 1.0, 1, 0, -4)
    P(0.88, -3.0, -3, 5.0, 5.0, 3.0, -2, -1, -2)
    for k, b in (('hl', 0.0), ('hr', 1 / 18), ('vl', 10 / 18), ('vr', 12 / 18)):
        if k[0] == 'v':
            w = {0.0: -26, 0.08: -3, 0.167: 26, 0.38: 92, 0.55: 108, 0.72: 58, 0.86: -10, 0.95: -36}
            G.tritt(g, k, SPRUNG, b, st, 30, -1, w, 74, 1.5, frei=5.5, rasch=0.16)
            for x, a in ((0.0, -13), (0.08, 0), (0.167, 11), (0.55, 6), (0.80, -13)):
                g.pose((x + b) % 1, **{f'schulterblatt_{k}': (a, 0, 0)})
        else:
            w = {0.0: -24, 0.08: 0, 0.167: 34, 0.40: 80, 0.58: 76, 0.74: 46, 0.87: 2, 0.95: -24}
            G.tritt(g, k, SPRUNG, b, st, 15, -8, w, 66, 1.0, frei=5.5, rasch=0.16)
    G.leben(g, 1, tiefe=0.2)
    _ohren(G, g, lambda ph, q: (-14 + 4 * np.sin(4 * np.pi * ph), -16))
    return g


def fallen(G):
    """Blattschuss: Ruck, ein paar Schritte weit sackt es vorn ein und fällt auf die linke Seite; der Kopf schlägt nach."""
    d = 2.4
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'fallen', d, schleife=False, weich=False, luft=True)
    g.absenken = False
    P = lambda s, l, hu, ru, br, ha, h2, ko: g.pose(p(s), {'huefte': cm(*l)}, huefte=hu, ruecken=ru, brust=br, hals=ha, hals2=h2, kopf=ko)  # noqa: E731
    P(0.00, (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (-3, 2, 0), (-3, 3, 0), (3, 3, 0))
    P(0.16, (0.8, 2, -5), (-5, 1, 1), (3, 0, 0), (2, 0, 1), (-14, 4, 2), (-10, 5, 0), (10, 4, 4))
    P(0.48, (2.5, -3, -11), (9, 1, 5), (1, 0, 1), (3, 0, 2), (8, 6, 2), (6, 5, 0), (6, 5, 6))
    P(0.82, (6, -11, -30), (16, 2, 13), (2, 1, 1), (2, 1, 2), (-10, 6, 4), (-6, 6, 0), (6, 6, 6))
    P(1.08, (12, -14, -56), (8, 3, 38), (1, 2, 3), (1, 2, 3), (0, 4, 6), (2, 2, 3), (4, 2, 4))
    P(1.32, (20, -14, -79.5), (0, 3, 78), (0, 1, 4), (0, 1, 4), (18, -4, 2), (10, -4, 0), (0, -2, -4))
    P(1.48, (22, -14, -82.5), (0, 3, 86), (0, 0, 2), (0, 1, 2), (25, 5, 0), (12, 5, -3), (0, 0, -14))
    P(1.64, (22, -14, -81.2), (0, 3, 84), (0, 0, 1), (0, 1, 1), (27, 4, 0), (13, 4, -3), (-1, -2, -18))
    P(1.86, (22, -14, -82.2), (0, 3, 85), (0, 0, 1), (0, 1, 1), (26, 7.5, 0), (12, 7.5, -4), (0, 3.5, -15.5))
    P(2.40, (22, -14, -82.4), (0, 3, 85), (0, 0, 1), (0, 1, 1), (26, 8, 0), (12, 8, -4), (0, 4, -15))
    for k in ('vl', 'vr'):
        C, _, _ = G.gelenke(k)
        l = k == 'vl'
        z = 0.05 * (not l)
        G.bein(g, k, lauf({0: SR[k], p(0.20 + z): SR[k], p(0.48 + z): 48, p(0.76 + z): 92, 1: 92}), huf=lauf({0: 0, p(0.20 + z): 0, p(0.48 + z): 80, p(0.76 + z): 135, 1: 135}),
               versatz=SV[k], frei=lauf({0: 0, p(0.22 + z): 0, p(0.44 + z): 1, 1: 1}), ort=lauf({0: tuple(C), p(0.22 + z): (C[0], C[1] - 3, C[2]), p(0.52 + z): (C[0] + 1, C[1] - 9, 22), p(0.78 + z): (C[0] + 3, C[1] - 10, 5.5), 1: (C[0] + 5, C[1] - 10, 5.5)}),
               leib=lauf({0: 0, p(0.92): 0, p(1.30): 1, 1: 1}), leib_ort=lauf({0: (0, 0, 0), p(0.92): (0, -8, 20), p(1.32): (0, -15, 13), p(1.6): (5 if l else 11, -10, 3), p(1.95): (6 if l else 14, -8, 1), 1: (6 if l else 14.5, -8, 1)}),
               leib_roehre=lauf({0: (0, 0, 0), p(0.92): (80, 0, 0), p(1.32): (60, 0, 0), p(1.6): (24 if l else 38, 0, 0), p(1.95): (28 if l else 44, 0, 4), 1: (29 if l else 45, 0, 4)}),
               leib_huf=lauf({0: (0, 0, 0), p(0.92): (110, 0, 0), p(1.32): (80, 0, 0), p(1.6): (40 if l else 58, 0, 0), 1: (46 if l else 62, 0, 0)}))
    for k in ('hl', 'hr'):
        l = k == 'hl'
        G.bein(g, k, lauf({0: SR[k], p(0.3): SR[k] + 4, p(0.64): 16, p(1.0): 40, 1: 40}), versatz=SV[k], leib=lauf({0: 0, p(0.76): 0, p(1.22): 1, 1: 1}),
               leib_ort=lauf({0: (0, 0, 0), p(0.82): (0, -11, 20), p(1.28): (0, -16, 12), p(1.56): (5 if l else 9, -8, 3), p(1.95): (6 if l else 12, -6, 2), 1: (6 if l else 12, -6, 2)}),
               leib_roehre=lauf({0: (0, 0, 0), p(0.82): (30, 0, 0), p(1.28): (24, 0, 0), p(1.6): (6 if l else 14, 0, 0), 1: (8 if l else 17, 0, 3)}), leib_huf=lauf({0: (0, 0, 0), p(0.82): (40, 0, 0), p(1.28): (30, 0, 0), 1: (20 if l else 30, 0, 0)}))
    n = G.rig.nr
    zu = lauf({0: 0, p(1.7): 0, p(2.0): 0.7, 1: 0.65})
    a_ = v3(0, np.cos(LID_NEIG), -np.sin(LID_NEIG)) @ K.M
    k_ = np.array([[0, -a_[2], a_[1]], [a_[2], 0, -a_[0]], [-a_[1], a_[0], 0]])
    G.leben(g, 0, blinzeln=(p(0.4),))

    def zz(ph, R, t):
        w = float(zu(ph)[0])
        for s, q in (('l', 1), ('r', -1)):
            if w > 0:
                x = np.radians(-q * 60 * w)
                R[n[f'lid_{s}']] = np.eye(3) + np.sin(x) * k_ + (1 - np.cos(x)) * k_ @ k_
        R[n['kiefer']] = dreh(4 * w, 0, 0)
    g.zusatz.append(zz)
    o = lauf({0: 0, p(0.2): -24, p(1.4): -14, 1: -10})
    _ohren(G, g, lambda ph, q: (float(o(ph)[0]), -8))
    return g


def alle(rig, id_):
    G = Gangwerk(T_, rig)
    nur = os.environ.get('GANG')
    return [f_(G) for f_ in (stehen, aesen, gehen, fliehen, fallen) if not nur or f_.__name__ in nur.split(',')]
