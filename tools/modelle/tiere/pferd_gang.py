"""Bewegungen des Pferds: stehen, gehen, traben, galoppieren, angreifen, aufbaeumen, fallen – und die Bahn des Sattels."""
from pferd_leicht import *
from gangwerk import *
from pferd_leicht import t as T_

STAND = dict(hals=(-2, 0, 0), hals2=(1, 0, 0), kopf=(3, 0, 0), schwanz1=(0, 0, 0), schwanz2=(0, 0, 0), schwanz3=(0, 0, 0), huefte=(0, 0, 0), ruecken=(0, 0, 0), brust=(0, 0, 0), schulterblatt_vl=(0, 0, 0), schulterblatt_vr=(0, 0, 0))
# Grundstellung: nicht wie ein Tisch – ein Bein etwas vor, eins etwas zurück (cm), Röhren entsprechend schräg (Grad)
SV = dict(vl=(0.6, -5.0, 0), vr=(0, 3.0, 0), hl=(0, 9.0, 0), hr=(-0.4, -6.0, 0))
SR = dict(vl=-3.0, vr=1.5, hl=5.0, hr=-3.5)


def stehen(G):
    d = 8.0
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'stehen', d)
    g.pose(0.0, {'huefte': cm(0, 0, 0)}, **STAND)
    g.pose(p(1.4), {'huefte': cm(1.6, 0.4, -0.5)}, huefte=(0.2, 0.5, 1.8), brust=(0, -0.3, -1.2), hals=(-3, 3, 0), hals2=(0, 6, 1), kopf=(4, 7, 2))
    g.pose(p(3.0), {'huefte': cm(2.0, 0.5, -0.8)}, huefte=(0.3, 0.6, 2.4), brust=(0, -0.4, -1.6), hals=(-3, 4, 0), hals2=(-1, 8, 1), kopf=(5, 9, 3))
    g.pose(p(4.2), {'huefte': cm(0.2, 0.0, -0.1)}, huefte=(0.1, 0, 0.2), brust=(0, 0, 0), hals=(4, 1, 0), hals2=(4, 0, 0), kopf=(0, -1, 0))
    g.pose(p(5.0), {'huefte': cm(-0.9, 0, -0.3)}, huefte=(0.1, -0.3, -1.1), brust=(0, 0.2, 0.8), hals=(8, -1, 0), hals2=(6, -2, 0), kopf=(-3, -3, -1))
    g.pose(p(6.4), {'huefte': cm(-1.5, 0, -0.5)}, huefte=(0.1, -0.5, -1.8), brust=(0, 0.3, 1.2), hals=(-1, -3, 0), hals2=(0, -6, -1), kopf=(3, -5, -2))
    # Hinten rechts entlastet es kurz: Huf auf die Spitze gestellt, dann wieder ab
    e = lauf({0: 0, p(1.6): 0, p(2.1): 1, p(3.6): 1, p(4.1): 0, 1: 0})
    for k in BEINE:
        a = np.array(SV[k], float)
        if k == 'hr':
            G.bein(g, k, lambda ph: SR['hr'] - 6 * e(ph)[0], huf=lambda ph: 16 * e(ph)[0], versatz=lambda ph: a + G.spitze('hr', 16 * e(ph)[0]))
        else:
            G.bein(g, k, SR[k], versatz=a)
    G.leben(g, 2, ohren=(('l', p(0.8), p(1.7), 38), ('r', p(3.4), p(4.4), 42), ('l', p(5.6), p(6.4), 30)), schweif=((p(1.0), p(3.4), 15, 0.95), (p(5.0), p(7.6), 13, 0.85)), kauen=((p(4.4), p(6.2), 3),), blinzeln=(p(1.3), p(3.9), p(4.3), p(6.9)), kau=(1.6, 1.4))
    _atem(G, g, 2)
    return g


def _atem(G, g, zuege, stark=1.0):
    n = G.rig.nr

    def z(ph, R, t):
        a = 0.5 - 0.5 * np.cos(2 * np.pi * zuege * ph)
        R[n['brust']] = R[n['brust']] @ dreh(-0.35 * a * stark, 0, 0)
        t[n['huefte']] = t[n['huefte']] + np.array([0, 0, 0.18 * a * stark]) * CM
    g.zusatz.append(z)


def _ohren_fest(G, g, wert):
    """Ohren halten eine Stellung: wert(phase) in Grad, + = nach hinten gelegt."""
    n = G.rig.nr

    def z(ph, R, t):
        w = float(np.ravel(wert(ph) if callable(wert) else wert)[0])
        for q, s in ((1, 'l'), (-1, 'r')):
            R[n[f'ohr_{s}']] = R[n[f'ohr_{s}']] @ dreh(-w, -q * w * 0.5, 0)
    g.zusatz.append(z)


SCHRITT = 172.0


def gehen(G):
    g = bw.Bewegung(G.rig, 'gehen', 1.1333, SCHRITT * CM)
    st = 21 / 34
    g.halbschritt(0.00, {'huefte': cm(1.2, 0.0, -2.0)}, huefte=(0.6, 1.8, -1.6), ruecken=(0, -1.4, 0.6), brust=(-0.3, -1.4, 1.2), hals=(3.2, 0.5, 0), hals2=(1.8, 0.6, 0), kopf=(-2.2, 0.3, 0), schwanz1=(2, 0, 4), schwanz2=(2, 0, 3), schwanz3=(0, 0, 0))
    g.halbschritt(0.125, {'huefte': cm(1.5, 0.3, -1.2)}, huefte=(0.2, 1.1, -2.0), ruecken=(0, -0.8, 0.8), brust=(0.2, -0.6, 1.4), hals=(0.4, 0.3, 0), hals2=(1.0, 0.3, 0), kopf=(-0.6, 0.2, 0), schwanz1=(1, 0, 3), schwanz2=(0, 0, 4), schwanz3=(1, 0, 4))
    g.halbschritt(0.25, {'huefte': cm(0.9, 0.0, -1.7)}, huefte=(-0.5, 0.0, -1.0), ruecken=(0, 0.2, 0.3), brust=(0.5, 0.7, 0.6), hals=(-3.0, -0.3, 0), hals2=(-1.8, -0.5, 0), kopf=(2.2, -0.2, 0), schwanz1=(-2, 0, 0), schwanz2=(-1, 0, 2), schwanz3=(1, 0, 4))
    g.halbschritt(0.375, {'huefte': cm(0.1, -0.3, -1.4)}, huefte=(-0.1, -1.0, 0.6), ruecken=(0, 0.8, -0.3), brust=(0.0, 1.4, -0.4), hals=(-0.4, -0.5, 0), hals2=(-0.9, -0.6, 0), kopf=(0.7, -0.3, 0), schwanz1=(0, 0, -3), schwanz2=(1, 0, -1), schwanz3=(0, 0, 2))
    for k, b in (('hl', 0.0), ('vl', 8 / 34), ('hr', 0.5), ('vr', 0.5 + 8 / 34)):
        if k[0] == 'v':
            w = {0.0: -19, 0.10: -13, 0.32: 3, 0.45: 13, 0.55: 20, 0.62: 27, 0.73: 44, 0.84: 12, 0.94: -16}
            G.tritt(g, k, SCHRITT, b, st, 9, -7, w, 40, 2.0, frei=1.6)
            for x, a in ((0.0, -8), (0.32, 0), (0.62, 8), (0.82, 1)):
                g.pose((x + b) % 1, **{f'schulterblatt_{k}': (a, 0, 0)})
        else:
            w = {0.0: -12, 0.12: -8, 0.35: 4, 0.55: 22, 0.62: 33, 0.74: 38, 0.86: 10, 0.95: -8}
            G.tritt(g, k, SCHRITT, b, st, 8, -4, w, 46, 2.0, frei=1.6)
    G.leben(g, 1, blinzeln=(0.36,))
    _ohren_wippen(G, g, 4)
    return g


def _ohren_wippen(G, g, st, hinten=0.0):
    n = G.rig.nr

    def z(ph, R, t):
        w = np.sin(4 * np.pi * ph - 0.6)
        for q, s in ((1, 'l'), (-1, 'r')):
            R[n[f'ohr_{s}']] = R[n[f'ohr_{s}']] @ dreh(-hinten - st * 0.6 * w, q * (3 - hinten * 0.4), 0)
    g.zusatz.append(z)


TRAB = 260.0


def traben(G):
    """Zweitakt über Kreuz mit kurzem Schweben, Hals ruhig getragen."""
    g = bw.Bewegung(G.rig, 'traben', 0.6667, TRAB * CM, schwebephase=True)
    st = 8 / 20
    g.halbschritt(0.0, {'huefte': cm(0.4, 0, -1.0)}, huefte=(0.6, 0.8, -0.8), ruecken=(0, -0.6, 0.4), brust=(0, -0.6, 0.6), hals=(-8, 0.3, 0), hals2=(-3, 0, 0), kopf=(9, 0, 0), schwanz1=(8, 0, 2), schwanz2=(4, 0, 2), schwanz3=(-4, 0, 2))
    g.halbschritt(0.2, {'huefte': cm(0.6, 0, -5.0)}, huefte=(0.2, 0.2, -1.0), ruecken=(0, 0, 0.3), brust=(0.4, 0.2, 0.6), hals=(-5.5, 0, 0), hals2=(-2, 0, 0), kopf=(7, 0, 0), schwanz1=(11, 0, 0), schwanz2=(7, 0, 0), schwanz3=(3, 0, 1))
    g.halbschritt(0.4, {'huefte': cm(0.1, 0, -0.5)}, huefte=(-0.6, -0.8, 0.2), ruecken=(0, 0.6, 0), brust=(-0.2, 0.6, -0.2), hals=(-8.5, -0.3, 0), hals2=(-4, 0, 0), kopf=(10, 0, 0), schwanz1=(5, 0, -2), schwanz2=(1, 0, -1), schwanz3=(-6, 0, 0))
    for k, b in (('hl', 0.0), ('vr', 0.0), ('hr', 0.5), ('vl', 0.5)):
        if k[0] == 'v':
            w = {0.0: -23, 0.20: 0, 0.40: 25, 0.52: 72, 0.64: 78, 0.80: 14, 0.93: -26}
            G.tritt(g, k, TRAB, b, st, 24, -4, w, 62, 2.5, frei=2.2, rasch=0.22)
            for x, a in ((0.0, -10), (0.2, 0), (0.40, 9), (0.7, -4)):
                g.pose((x + b) % 1, **{f'schulterblatt_{k}': (a, 0, 0)})
        else:
            w = {0.0: -16, 0.20: 2, 0.40: 32, 0.52: 50, 0.66: 46, 0.82: 4, 0.94: -18}
            G.tritt(g, k, TRAB, b, st, 17, -2, w, 58, 2.5, frei=2.2, rasch=0.22)
    G.leben(g, 1)
    _ohren_wippen(G, g, 5)
    return g


GALOPP = 448.0        # 0,5333 s je Sprung: bei Maßstab 0,5 genau 2,4 Felder je Sekunde


def galoppieren(G):
    """Gestreckter Rechtsgalopp: hinten links, hinten rechts, vorn links, vorn rechts, dann Schweben mit gesammelten Beinen."""
    g = bw.Bewegung(G.rig, 'galoppieren', 0.53334, GALOPP * CM, schwebephase=True)
    st = 4 / 16
    P = lambda ph, z, y, hu, ru, br, ha, h2, ko, s1, s2, s3: g.pose(ph, {'huefte': cm(0, y, z)}, huefte=(hu, 0, 0), ruecken=(ru, 0, 0), brust=(br, 0, 0), hals=(ha, 0, 0), hals2=(h2, 0, 0), kopf=(ko, 0, 0), schwanz1=(s1, 0, 0), schwanz2=(s2, 0, 0), schwanz3=(s3, 0, 1.5 * np.sin(6.28 * ph)))  # noqa: E731
    P(0.00, -3.0, -3, -3.5, 3.0, 2.0, 0, 0, 4, 34, 14, 2)
    P(0.16, -9.0, 0, -6.5, 1.0, 0.0, 4, 2, 0, 38, 20, 8)
    P(0.34, -7.0, 3, -3.0, -2.5, -1.5, 9, 4, -5, 33, 20, 12)
    P(0.52, -4.5, 3, 3.0, -2.5, -1.0, 12, 5, -7, 26, 12, 4)
    P(0.68, -2.5, 1, 5.5, -0.5, 0.5, 9, 3, -4, 22, 4, -8)
    P(0.84, 0.0, -2, 2.0, 2.5, 2.0, 3, 1, 1, 26, 6, -8)
    for k, b in (('hl', 0.0), ('hr', 2 / 16), ('vl', 6 / 16), ('vr', 8 / 16)):
        if k[0] == 'v':
            w = {0.0: -31, 0.12: -3, 0.25: 32, 0.40: 90, 0.56: 98, 0.74: 50, 0.87: -12, 0.95: -34}
            G.tritt(g, k, GALOPP, b, st, 36, -6, w, 70, 2.0, frei=5.5, rasch=0.16)
            for x, a in ((0.0, -17), (0.16, 0), (0.25, 14), (0.55, 6), (0.80, -14)):
                g.pose((x + b) % 1, **{f'schulterblatt_{k}': (a, 0, 0)})
        else:
            w = {0.0: -30, 0.12: 0, 0.25: 40, 0.40: 78, 0.58: 72, 0.74: 24, 0.87: -20, 0.95: -34}
            G.tritt(g, k, GALOPP, b, st, 26, -12, w, 62, 1.5, frei=5.5, rasch=0.16)
    G.leben(g, 1)
    _ohren_wippen(G, g, 4, hinten=22)
    return g


def angreifen(G):
    """Auf der Stelle: Hinterhand senkt sich, Vorhand hebt sich halb, stampft beim Hieb des Reiters nieder (gleicher Takt wie der Fußsoldat)."""
    d = 1.4
    g = bw.Bewegung(G.rig, 'angreifen', d, weich=True, treffer=0.60)
    a = dict(hals=(-12, 0, 0), hals2=(2, 0, 0), kopf=(16, 0, 0), schwanz1=(14, 0, 0), schwanz2=(8, 0, 0), schwanz3=(0, 0, 0))
    g.pose(0.0, {'huefte': cm(0, 4, -4)}, huefte=(0, 0, 0), ruecken=(1, 0, 0), brust=(0, 0, 0), **a)
    g.pose(0.14, {'huefte': cm(0, 8, -9)}, huefte=(-3, 0, 0), ruecken=(1, 0, 0), brust=(0, 0, 0), **mehr(a, hals=(-8, 2, 0), kopf=(20, 2, 0), schwanz1=(20, 0, 5)))
    g.pose(0.38, {'huefte': cm(0, 13, -12)}, huefte=(-17, 0, 0), ruecken=(-3, 0, 0), brust=(-2, 0, 0), **mehr(a, hals=(-4, -3, 0), hals2=(8, -3, 0), kopf=(22, -4, 0), schwanz1=(30, 0, -4), schwanz2=(12, 0, 0)))
    g.pose(0.50, {'huefte': cm(0, 10, -10)}, huefte=(-13, 0, 0), ruecken=(-2, 0, 0), brust=(-1, 0, 0), **mehr(a, hals=(2, 2, 0), hals2=(6, 2, 0), kopf=(14, 3, 0), schwanz1=(24, 0, -6)))
    g.pose(0.63, {'huefte': cm(0, 3, -6)}, huefte=(1.5, 0, 0), ruecken=(1, 0, 0), brust=(2, 0, 0), **mehr(a, hals=(6, 4, 0), hals2=(5, 3, 0), kopf=(6, 3, 0), schwanz1=(8, 0, 0), schwanz2=(2, 0, 0)))
    g.pose(0.80, {'huefte': cm(0, 2, -5)}, huefte=(1.0, 0, 0), ruecken=(1, 0, 0), brust=(1, 0, 0), **mehr(a, hals=(-5, 1, 0), kopf=(14, 0, 0)))
    f0, f1 = np.array((0.4, -2, 0)), np.array((-0.4, 4, 0))
    hoch = lauf({0: 0, 0.17: 0, 0.24: 0.35, 0.38: 1, 0.46: 0.9, 0.565: 0.0, 1: 0})
    for k, s, r in (('vl', f0, 1.0), ('vr', f1, 0.8)):
        C, F_, S = G.gelenke(k)
        x = C[0]
        vor = 1.0 if k == 'vl' else 0.75
        ziel = lauf({0: (x, C[1] + s[1], C[2]), 0.17: (x, C[1] + s[1], C[2]), 0.28: (x, C[1] - 4, C[2] + 14), 0.40: (x, C[1] - 14 * vor, C[2] + 32 * vor), 0.48: (x, C[1] - 14 * vor, C[2] + 24 * vor), 0.565: (x, C[1] + s[1], C[2]), 1: (x, C[1] + s[1], C[2])})
        G.bein(g, k, lauf({0: 0, 0.17: 0, 0.28: 48 * r, 0.40: 72 * r, 0.48: 26 * r, 0.565: 0, 1: 0}), huf=lauf({0: 0, 0.17: 0, 0.28: 70 * r, 0.40: 95 * r, 0.48: 34 * r, 0.565: 0, 1: 0}),
               frei=lauf({0: 0, 0.165: 0, 0.25: 1, 0.49: 1, 0.565: 0, 1: 0}), ort=ziel, versatz=s, luft=lauf({0: 0, 0.17: 0, 0.22: 2, 0.52: 2, 0.565: 0, 1: 0}))
    del hoch
    for k in ('hl', 'hr'):
        G.bein(g, k, lauf({0: 4, 0.14: 9, 0.38: 14, 0.5: 12, 0.63: 4, 0.8: 3, 1: 4}), versatz=(0, 3 if k == 'hl' else -5, 0))
    G.leben(g, 1, schweif=((0.55, 1.0, 14, 1.6),), blinzeln=(0.62,))
    _ohren_fest(G, g, 30)
    return g


def aufbaeumen(G):
    """Steigt hoch auf die Hinterbeine, schlägt mit den Vorderhufen, kommt hart wieder auf."""
    d = 2.4
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'aufbaeumen', d, schleife=False, weich=False, treffer=round(1.80 / d, 3))
    g.dehnung = 0.97
    P = lambda s, y, z, hu, ru, br, ha, h2, ko, s1, s2: g.pose(p(s), {'huefte': cm(0, y, z)}, huefte=(hu, 0, 0), ruecken=(ru, 0, 0), brust=(br, 0, 0), hals=(ha, 0, 0), hals2=(h2, 0, 0), kopf=(ko, 0, 0), schwanz1=(s1, 0, 0), schwanz2=(s2, 0, 0), schwanz3=(0, 0, 0))  # noqa: E731
    P(0.00, 0, 0, 0, 0, 0, -2, 1, 3, 0, 0)
    P(0.28, 9, -11, 1, 1, 1, 8, 5, 8, 8, 2)
    P(0.52, 17, -20, -18, -3, -3, -4, 4, 16, 22, 8)
    P(0.80, 22, -22, -42, -5, -4, 12, 12, 20, 36, 18)
    P(1.05, 23, -21, -49, -5, -4, 18, 14, 22, 42, 22)
    P(1.30, 22, -21, -47, -4, -4, 16, 13, 18, 40, 20)
    P(1.52, 18, -19, -31, -2, -2, 14, 10, 6, 32, 12)
    P(1.80, 6, -9, 1, 2, 2, 12, 5, -4, 12, 2)
    P(1.98, 4, -11, 4, 1, 2, 17, 6, -6, 4, 0)
    P(2.20, 1, -2, 0.5, 0, 0, 1, 2, 2, 2, 0)
    P(2.40, 0, 0, 0, 0, 0, -2, 1, 3, 0, 0)
    for k in ('hl', 'hr'):
        G.bein(g, k, lauf({0: SR[k], p(0.28): 10, p(0.6): 24, p(1.05): 26, p(1.5): 20, p(1.8): 6, p(1.98): 6, 1: SR[k]}), versatz=SV[k])
    for k, sp in (('vl', 0.0), ('vr', 0.13)):
        s = np.array(SV[k], float)
        G.bein(g, k, SR[k], versatz=s, leib=lauf({0: 0, p(0.36): 0, p(0.56): 1, p(1.62): 1, p(1.79): 0, 1: 0}),
               leib_ort=lauf({0: (0, 0, 0), p(0.36): (0, 0, 0), p(0.62 + sp): (0, -16, 26), p(0.86 + sp): (0, -34, 36), p(1.04 + sp): (0, -18, 28), p(1.24 + sp): (0, -36, 34), p(1.45): (0, -22, 16), p(1.79): (0, 0, 0), 1: (0, 0, 0)}),
               leib_roehre=lauf({0: (0, 0, 0), p(0.36): 0, p(0.62 + sp): 95, p(0.86 + sp): 28, p(1.04 + sp): 92, p(1.24 + sp): 24, p(1.45): 40, p(1.79): 0, 1: 0}),
               leib_huf=lauf({0: (0, 0, 0), p(0.36): 0, p(0.62 + sp): 125, p(0.86 + sp): 58, p(1.04 + sp): 120, p(1.24 + sp): 40, p(1.45): 60, p(1.79): 0, 1: 0}),
               luft=lauf({0: 0, p(0.34): 0, p(0.44): 2, p(1.7): 2, p(1.79): 0, 1: 0}))
    G.leben(g, 1, schweif=((p(1.7), p(2.4), 10, 1.5),), blinzeln=(p(0.35), p(1.85)))
    _ohren_fest(G, g, lauf({0: 0, p(0.3): 25, p(1.8): 42, 1: 0}))
    return g


def fallen(G):
    """Getroffen: der Kopf fährt hoch, die Vorhand bricht ein, es stürzt auf die Brust und rollt auf die linke Seite."""
    d = 2.6
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'fallen', d, schleife=False, weich=False, luft=True)
    g.absenken = False
    P = lambda s, l, hu, ru, br, ha, h2, ko, s1=(0, 0, 0): g.pose(p(s), {'huefte': cm(*l)}, huefte=hu, ruecken=ru, brust=br, hals=ha, hals2=h2, kopf=ko, schwanz1=s1)  # noqa: E731
    P(0.00, (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (-2, 0, 0), (1, 0, 0), (3, 0, 0))
    P(0.20, (1, 3, -5), (-3, 1, 1), (0, 0, 0), (-1, 0, 1), (-22, 4, 2), (-10, 5, 0), (4, 4, 6), (10, 0, 0))
    P(0.55, (3, -4, -13), (9, 1, 4), (1, 0, 1), (3, 0, 2), (-8, 6, 2), (2, 5, 0), (10, 5, 8), (16, 0, 5))
    P(0.90, (6, -14, -36), (17, 2, 11), (2, 1, 1), (2, 1, 2), (-20, 6, 4), (-8, 6, 0), (8, 6, 6), (20, 0, 0))
    P(1.18, (12, -18, -66), (9, 3, 34), (1, 2, 3), (1, 2, 3), (-10, 6, 5), (0, 4, 2), (4, 4, 4), (16, 0, -8))
    P(1.45, (22, -18, -94), (1, 3, 74), (0, 2, 5), (0, 2, 4), (4, -4, 4), (4, -4, 0), (4, 0, 2), (6, 0, -12))
    P(1.62, (25, -18, -97.5), (0, 3, 86), (0, 0, 2), (0, 2, 2), (8, 12, 0), (6, 10, 0), (6, 8, 0), (2, 0, 4))
    P(1.80, (25, -18, -96.0), (0, 3, 84), (0, 0, 1), (0, 1, 1), (6, 8, 0), (6, 6, 0), (6, 2, 0), (0, 0, 0))
    P(2.05, (25, -18, -97.0), (0, 3, 85), (0, 0, 1), (0, 1, 1), (4, 13, 0), (5, 9, 0), (6, 5, 0), (0, 0, 2))
    P(2.60, (25, -18, -97.2), (0, 3, 85), (0, 0, 1), (0, 1, 1), (3, 13.5, 0), (4, 9.5, 0), (7, 5, 0), (0, 0, 2))
    for k in ('vl', 'vr'):
        C, _, _ = G.gelenke(k)
        l = k == 'vl'
        z = 0.05 * (not l)
        # erst stehen, dann auf die Fußwurzel fallen, dann am liegenden Rumpf
        G.bein(g, k, lauf({0: SR[k], p(0.24 + z): SR[k], p(0.55 + z): 48, p(0.85 + z): 92, 1: 92}), huf=lauf({0: 0, p(0.24 + z): 0, p(0.55 + z): 80, p(0.85 + z): 135, 1: 135}),
               versatz=SV[k], frei=lauf({0: 0, p(0.26 + z): 0, p(0.50 + z): 1, 1: 1}), ort=lauf({0: tuple(C), p(0.26 + z): (C[0], C[1] - 4, C[2]), p(0.60 + z): (C[0] + 1, C[1] - 12, 26), p(0.86 + z): (C[0] + 3, C[1] - 14, 7), 1: (C[0] + 6, C[1] - 14, 7)}),
               leib=lauf({0: 0, p(1.0): 0, p(1.42): 1, 1: 1}),
               leib_ort=lauf({0: (0, 0, 0), p(1.0): (0, -10, 24), p(1.45): (0, -20, 16), p(1.75): (6 if l else 13, -13, 3), p(2.1): (8 if l else 17, -10, 1), 1: (8 if l else 17.5, -10, 1)}),
               leib_roehre=lauf({0: (0, 0, 0), p(1.0): (80, 0, 0), p(1.45): (60, 0, 0), p(1.75): (26 if l else 40, 0, 0), p(2.1): (30 if l else 46, 0, 4), 1: (31 if l else 47, 0, 4)}),
               leib_huf=lauf({0: (0, 0, 0), p(1.0): (110, 0, 0), p(1.45): (80, 0, 0), p(1.75): (40 if l else 58, 0, 0), 1: (48 if l else 64, 0, 0)}))
    for k in ('hl', 'hr'):
        l = k == 'hl'
        G.bein(g, k, lauf({0: SR[k], p(0.3): SR[k] + 4, p(0.7): 16, p(1.1): 40, 1: 40}), huf=0, versatz=SV[k], leib=lauf({0: 0, p(0.82): 0, p(1.32): 1, 1: 1}),
               leib_ort=lauf({0: (0, 0, 0), p(0.9): (0, -14, 24), p(1.4): (0, -20, 14), p(1.7): (6 if l else 11, -10, 4), p(2.1): (8 if l else 15, -7, 2), 1: (8 if l else 15, -7, 2)}),
               leib_roehre=lauf({0: (0, 0, 0), p(0.9): (30, 0, 0), p(1.4): (24, 0, 0), p(1.75): (6 if l else 14, 0, 0), 1: (8 if l else 17, 0, 3)}),
               leib_huf=lauf({0: (0, 0, 0), p(0.9): (40, 0, 0), p(1.4): (30, 0, 0), 1: (20 if l else 30, 0, 0)}))
    n = G.rig.nr
    zu = lauf({0: 0, p(1.9): 0, p(2.2): 0.85, 1: 0.8})
    G.leben(g, 0, blinzeln=(p(0.5),))

    def z(ph, R, t):                                                        # am Ende fallen die Lider halb zu, der Kiefer hängt etwas
        w = float(zu(ph)[0])
        a_ = v3(0, np.cos(LID_NEIG), -np.sin(LID_NEIG)) @ K.M
        k_ = np.array([[0, -a_[2], a_[1]], [a_[2], 0, -a_[0]], [-a_[1], a_[0], 0]])
        for s, q in (('l', 1), ('r', -1)):
            x = np.radians(-q * 60 * w)
            if w > 0:
                R[n[f'lid_{s}']] = np.eye(3) + np.sin(x) * k_ + (1 - np.cos(x)) * k_ @ k_
        R[n['kiefer']] = dreh(4 * w, 0, 0)
    g.zusatz.append(z)
    _ohren_fest(G, g, lauf({0: 0, p(0.2): 40, p(1.5): 30, 1: 18}))
    return g


def alle(rig, id_):
    G = Gangwerk(T_, rig)
    nur = os.environ.get('GANG')
    return [f_(G) for f_ in (stehen, gehen, traben, galoppieren, angreifen, aufbaeumen, fallen) if not nur or f_.__name__ in nur.split(',')]


def zusatz_angaben(rig, B):
    """Bahn des Sattels je Bild (30/s) in den Achsen der GLB-Datei (x links, y oben, z vorn): Sitzpunkt und Drehung."""
    from mathutils import Matrix
    A = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    gl = lambda q: [round(float(x), 4) for x in A @ q]  # noqa: E731
    i = rig.nr['ruecken']
    bahnen = {}
    for g in B:
        P, Q, N = [], [], []
        for R, t in g.rechne():
            D, H = rig.rechne(R, t)
            P.append(gl(rig.punkt(D, H, 'ruecken', SITZPUNKT * CM)))
            q = Matrix((A @ D[i] @ A.T).tolist()).to_quaternion()
            if Q and sum(a * b for a, b in zip(Q[-1], (q.x, q.y, q.z, q.w))) < 0:
                q.negate()
            Q.append([round(x, 4) for x in (q.x, q.y, q.z, q.w)])
            v = D[i] @ v3(0, -1, 0)
            N.append(round(float(np.degrees(np.arcsin(np.clip(-v[2], -1, 1)))), 2))
        bahnen[g.name] = dict(punkt=P, drehung=Q, neigung=N)
    return dict(sattel=dict(knochen='ruecken', sitz=gl(SITZPUNKT * CM), buegel_links=gl(BUEGEL * CM), buegel_rechts=gl(BUEGEL * [-1, 1, 1] * CM), zuegel=gl(ZUEGEL * CM), bilder_je_sekunde=30, bahnen=bahnen))
