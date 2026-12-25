"""Bewegungen des Schweins: stehen, gehen, wuehlen, hinlegen, liegen, aufstehen."""
from schwein_leicht import *
from gangwerk import *
from schwein_leicht import t as T_

STAND = dict(hals=(1, 0, 0), hals2=(1, 0, 0), kopf=(3, 0, 0), huefte=(0, 0, 0), ruecken=(0, 0, 0), brust=(0, 0, 0), schulterblatt_vl=(0, 0, 0), schulterblatt_vr=(0, 0, 0))
SV = dict(vl=(0.3, -2.2, 0), vr=(0, 1.6, 0), hl=(0, 3.6, 0), hr=(-0.2, -2.6, 0))
SR = dict(vl=-3.0, vr=1.5, hl=4.0, hr=-3.0)
RUESSEL_U = K.welt((0, float(RUESSEL[1]) + 0.6, -13.6))                    # Unterkante der Rüsselscheibe


def stehen(G):
    d = 7.0
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'stehen', d)
    g.pose(0.0, {'huefte': cm(0, 0, 0)}, **STAND)
    g.pose(p(1.2), {'huefte': cm(0.5, 0.2, -0.3)}, huefte=(0.2, 0.5, 1.0), brust=(0, 0, -0.8), hals=(-2, 5, 0), hals2=(-1, 5, 1), kopf=(1, 7, 3))
    g.pose(p(2.6), {'huefte': cm(0.7, 0.3, -0.4)}, huefte=(0.3, 0.6, 1.3), brust=(0, 0, -1.0), hals=(-3, 7, 0), hals2=(-2, 7, 1), kopf=(0, 9, 4))
    g.pose(p(3.6), {'huefte': cm(0.0, 0.0, -0.1)}, huefte=(0.2, 0, 0), brust=(0, 0, 0), hals=(5, 1, 0), hals2=(5, 0, 0), kopf=(7, 0, 0))
    g.pose(p(4.6), {'huefte': cm(-0.5, 0, -0.2)}, huefte=(0.2, -0.3, -0.8), brust=(0, 0, 0.6), hals=(7, -4, 0), hals2=(6, -4, 0), kopf=(8, -5, -2))
    g.pose(p(5.8), {'huefte': cm(-0.6, 0, -0.3)}, huefte=(0.1, -0.4, -1.0), brust=(0, 0, 0.8), hals=(1, -5, 0), hals2=(0, -5, 0), kopf=(3, -6, -2))
    for k in BEINE:
        G.bein(g, k, SR[k], versatz=SV[k])
    G.leben(g, 3, tiefe=0.6, ohren=(('l', p(0.6), p(1.3), 20), ('r', p(2.4), p(3.1), 24), ('l', p(4.9), p(5.5), 18), ('r', p(5.2), p(5.8), 16)), schweif=((p(0.3), p(2.6), 26, 1.7), (p(3.8), p(6.4), 24, 1.5)),
            kauen=((p(3.1), p(5.2), 5),), blinzeln=(p(1.0), p(3.3), p(5.6)), kau=(3.5, 2.5))
    return g


WEG = 70.0


def gehen(G):
    g = bw.Bewegung(G.rig, 'gehen', 0.9333, WEG * CM)
    st = 18 / 28
    g.halbschritt(0.00, {'huefte': cm(0.7, 0.0, -1.7)}, huefte=(0.5, 2.2, -1.8), ruecken=(0, -1.6, 0.8), brust=(-0.3, -1.6, 1.2), hals=(2.2, 0.8, 0), hals2=(1.6, 0.8, 0), kopf=(3.0, 0.4, 0))
    g.halbschritt(0.125, {'huefte': cm(0.9, 0.2, -1.2)}, huefte=(0.2, 1.2, -2.2), ruecken=(0, -0.9, 0.9), brust=(0.2, -0.7, 1.5), hals=(0.6, 0.4, 0), hals2=(0.8, 0.4, 0), kopf=(3.6, 0.2, 0))
    g.halbschritt(0.25, {'huefte': cm(0.5, 0.0, -1.5)}, huefte=(-0.4, 0.0, -1.0), ruecken=(0, 0.2, 0.3), brust=(0.5, 0.8, 0.6), hals=(-1.6, -0.4, 0), hals2=(-0.8, -0.6, 0), kopf=(5.0, -0.2, 0))
    g.halbschritt(0.375, {'huefte': cm(0.1, -0.2, -1.4)}, huefte=(-0.1, -1.2, 0.8), ruecken=(0, 0.9, -0.4), brust=(0.0, 1.5, -0.5), hals=(0.1, -0.7, 0), hals2=(0.1, -0.8, 0), kopf=(4.0, -0.4, 0))
    for k, b in (('hl', 0.0), ('vl', 7 / 28), ('hr', 0.5), ('vr', 0.5 + 7 / 28)):
        if k[0] == 'v':
            w = {0.0: -20, 0.10: -14, 0.32: 3, 0.45: 14, 0.55: 21, 0.64: 28, 0.74: 32, 0.85: 6, 0.94: -16}
            G.tritt(g, k, WEG, b, st, 4.0, -2.5, w, 33, 1.0, frei=0.9)
            for x, a in ((0.0, -8), (0.32, 0), (0.64, 8), (0.82, 1)):
                g.pose((x + b) % 1, **{f'schulterblatt_{k}': (a, 0, 0)})
        else:
            w = {0.0: -10, 0.12: -7, 0.35: 5, 0.55: 23, 0.64: 34, 0.75: 38, 0.87: 12, 0.95: -6}
            G.tritt(g, k, WEG, b, st, 4.0, -2.0, w, 35, 1.0, frei=0.9)
    G.leben(g, 1, tiefe=0.35, blinzeln=(0.36,))
    n = G.rig.nr

    def wippen(ph, R, t):                                                   # Hängeohren und Schwanz wippen im Takt nach
        w = np.sin(4 * np.pi * ph - 0.9)
        for q, s in ((1, 'l'), (-1, 'r')):
            R[n[f'ohr_{s}']] = dreh(4.5 * w, 0, q * 3.5 * w)
        R[n['schwanz1']] = dreh(5 * w, 0, 9 * np.sin(2 * np.pi * ph - 0.4))
    g.zusatz.append(wippen)
    return g


def _nase(G, lage, z, dreh_=0.0, nick=0.0, seit=0.0):
    """Kopfhaltung mit der Rüsselscheibe auf Höhe z (cm)."""
    pose = dict(huefte=(6, 0, 0), ruecken=(2.0, 0, 0), brust=(7, dreh_ * 0.15, 0), schulterblatt_vl=(-9, 0, 0), schulterblatt_vr=(-9, 0, 0))
    return G.tief(pose, lage, 'kopf', RUESSEL_U, z, lambda k: dict(hals=(24 * k, dreh_ * 0.3, 0), hals2=(16 * k, dreh_ * 0.3, 0), kopf=(-5 * k + nick, dreh_ * 0.4, seit)), (0.0, 2.4))


def wuehlen(G):
    """Rüssel im Boden: ansetzen, schieben und hochwerfen, schnüffeln, ein Stück weiter, Kopf kurz heben und kauen."""
    d = 8.0
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'wuehlen', d, weich=True, unten_von=0.0, unten_bis=1.0)
    L = (0, -2.0, -5.0)

    def setze(s, y=0.0, hoch=0.0, dr=0.0, nick=0.0, seit=0.0, lz=0.0):
        l = (0.15 * dr * 0.3, L[1] - y, L[2] + lz)
        g.pose(p(s), {'huefte': cm(*l)}, **_nase(G, l, -0.8 + hoch, dr, nick, seit))
    # Schub: Kopf tief, Leib schiebt vor, dann hebelt die Nase die Erde hoch
    for s, dr in ((0.0, 5), (1.15, -4), (2.3, 9), (4.9, -9), (6.05, 2), (7.2, 7)):
        setze(s, 0.0, 0.0, dr, 6)
        if s + 0.9 < d:
            setze(s + 0.30, 1.6, -0.2, dr + 1, 2, lz=-0.4)
            setze(s + 0.52, 2.0, 3.0, dr + 3, -8, 5 if dr > 0 else -5)
            setze(s + 0.80, 0.8, 1.6, dr * 0.5, 2)
    setze(3.45, 0.2, 9.0, 4, 4)
    setze(3.95, 0.0, 10.0, -2, 5, -3)
    setze(4.45, 0.2, 7.0, -7, 4)
    for k in BEINE:
        G.bein(g, k, SR[k] + (4 if k[0] == 'v' else 1), versatz=np.array(SV[k]) + [0, 0, 0])
    G.leben(g, 4, tiefe=0.5, ohren=(('l', p(1.4), p(2.0), 16), ('r', p(3.4), p(4.0), 22), ('l', p(3.7), p(4.3), 20), ('r', p(6.4), p(7.0), 14)), schweif=((p(0.2), p(3.3), 28, 2.0), (p(4.6), p(7.8), 26, 1.8)),
            kauen=((p(3.2), p(4.9), 5),), blinzeln=(p(0.5), p(2.8), p(4.1), p(6.6)), kau=(4.0, 3.0))
    n = G.rig.nr

    def ohren(ph, R, t):                                                    # die Ohren baumeln den Kopfstößen nach
        for q, s in ((1, 'l'), (-1, 'r')):
            R[n[f'ohr_{s}']] = R[n[f'ohr_{s}']] @ dreh(-14 + 3 * np.sin(2 * np.pi * 7 * ph + q), 0, 0)
    g.zusatz.append(ohren)
    return g


# --- Liegen: auf der linken Seite, alle viere von sich gestreckt ---
LIEGT = dict(huefte=(0.5, 2, 79), ruecken=(0.5, 0, 1), brust=(0.5, 0, 1), hals=(0, 3, 1), hals2=(1, 4, 0), kopf=(1, 5, 0), schulterblatt_vl=(3, 0, 0), schulterblatt_vr=(4, 0, 0))
LIEGT_L = (11.0, -3.0, -42.6)


def _liegebeine(G, g, um):
    """Ablauf fürs Hinlegen; um(phase) verteilt die Zeit (0 = steht, 1 = liegt)."""
    def L(kl):
        q = lauf(kl)
        return lambda ph: q(um(ph))
    for k in ('vl', 'vr'):
        C, _, _ = G.gelenke(k)
        l = k == 'vl'
        z = 0.04 * (not l)
        G.bein(g, k, L({0: SR[k], 0.04 + z: SR[k], 0.24 + z: 60, 0.36 + z: 96, 1: 96}), luft=L({0: 0, 0.45: 0, 0.75: 1.0, 1: 1.0}), huf=L({0: 0, 0.04 + z: 0, 0.24 + z: 90, 0.36 + z: 140, 1: 140}),
               versatz=SV[k], frei=L({0: 0, 0.06 + z: 0, 0.20 + z: 1, 1: 1}), ort=L({0: tuple(C), 0.06 + z: (C[0], C[1], C[2]), 0.36 + z: (C[0] + 0.6, C[1] + 1, 4.0), 1: (C[0] + 2, C[1] + 1, 4.0)}),
               leib=L({0: 0, 0.52: 0, 0.78: 1, 1: 1}), leib_ort=L({0: (0, 0, 10), 0.55: (0, -2, 12), 0.8: (0 if l else 1, -5, 6), 1: (3 if l else 5.5, -7, 1.5)}),
               leib_roehre=L({0: (90, 0, 0), 0.6: (80, 0, 0), 0.85: (30, 0, 0), 1: (12 if l else -4, 0, 2)}), leib_huf=L({0: (120, 0, 0), 0.6: (110, 0, 0), 0.85: (50, 0, 0), 1: (28 if l else 12, 0, 0)}))
    for k in ('hl', 'hr'):
        l = k == 'hl'
        G.bein(g, k, L({0: SR[k], 0.30: SR[k], 0.48: 30, 1: 46}), versatz=SV[k], luft=L({0: 0, 0.45: 0, 0.75: 1.0, 1: 1.0}), leib=L({0: 0, 0.40: 0, 0.68: 1, 1: 1}),
               leib_ort=L({0: (0, 0, 10), 0.5: (0, -5, 14), 0.75: (0, -8, 9), 1: (3 if l else 4.5, -7, 2)}),
               leib_roehre=L({0: (30, 0, 0), 0.6: (34, 0, 0), 1: (2 if l else -8, 0, 2)}), leib_huf=L({0: (30, 0, 0), 0.6: (34, 0, 0), 1: (22 if l else 8, 0, 0)}))


def _legen(G, g, zeit):
    """Rumpf beim Hinlegen; zeit(q) = Zeitpunkt (0..1) zum Fortschritt q."""
    P = lambda q, l, **k: g.pose(zeit(q), {'huefte': cm(*l)}, **mehr(STAND, **k))  # noqa: E731
    P(0.0, (0, 0, 0))
    P(0.14, (0, -0.5, -1.5), huefte=(3, 0, 0), brust=(3, 0, 0), hals=(6, 0, 0), kopf=(6, 0, 0))
    P(0.34, (0.3, -2.5, -5.5), huefte=(16, 0, 1), ruecken=(2, 0, 0), brust=(2, 0, 0), hals=(-6, 0, 0), hals2=(-4, 0, 0), kopf=(-2, 0, 0))
    P(0.48, (1.0, -3.0, -12.0), huefte=(17, 0, 4), ruecken=(2, 0, 1), brust=(1, 0, 1), hals=(-8, 0, 0), hals2=(-4, 0, 0), kopf=(-2, 1, 0))
    P(0.66, (3.5, -3.5, -30.0), huefte=(5, 1, 20), ruecken=(1, 0, 2), brust=(1, 0, 2), hals=(-4, 0, -4), hals2=(-2, 0, -2), kopf=(0, 2, -2))
    P(0.84, (8.5, -3.0, -40.0), huefte=(1, 2, 58), ruecken=(0, 0, 3), brust=(0, 0, 3), hals=(-1, -3, -2), hals2=(0, -4, -1), kopf=(2, -2, 0), schulterblatt_vl=(2, 0, 0), schulterblatt_vr=(2, 0, 0))
    g.pose(zeit(1.0), {'huefte': cm(*LIEGT_L)}, **LIEGT)


def hinlegen(G):
    d = 3.2
    g = bw.Bewegung(G.rig, 'hinlegen', d, schleife=False, weich=False, luft=True)
    g.absenken = False
    e = 0.94
    _legen(G, g, lambda q: q * e)
    g.pose(1.0, {'huefte': cm(*LIEGT_L)}, **LIEGT)
    _liegebeine(G, g, lambda ph: min(ph / e, 1.0))
    G.leben(g, 1, breit=lambda ph: stufe(ph, 0.74, 0.95), blinzeln=(0.2, 0.8))
    return g


def liegen(G):
    """Schläft auf der Seite: der Bauch hebt sich, ein Ohr zuckt, die Augen gehen kurz auf."""
    d = 8.0
    p = lambda s: s / d  # noqa: E731
    g = bw.Bewegung(G.rig, 'liegen', d)
    g.absenken = False
    g.pose(0.0, {'huefte': cm(*LIEGT_L)}, **LIEGT)
    g.pose(p(3.0), {'huefte': cm(*LIEGT_L)}, **LIEGT)
    g.pose(p(4.2), {'huefte': cm(*LIEGT_L)}, **mehr(LIEGT, hals=(0, 1, 1), kopf=(2.5, 2, 1)))
    g.pose(p(5.6), {'huefte': cm(*LIEGT_L)}, **LIEGT)
    _liegebeine(G, g, lambda ph: 1.0)
    n = G.rig.nr
    G.leben(g, 3, tiefe=1.0, breit=lambda ph: 1.0, ohren=(('r', p(1.2), p(2.0), 20), ('r', p(5.2), p(5.8), 14)), schweif=((p(3.6), p(5.4), 18, 1.4),))
    a_ = v3(0, np.cos(LID_NEIG), -np.sin(LID_NEIG)) @ K.M
    k_ = np.array([[0, -a_[2], a_[1]], [a_[2], 0, -a_[0]], [-a_[1], a_[0], 0]])

    def schlaf(ph, R, t):
        w = 1 - 0.75 * huegel(ph, p(3.4), p(6.0))
        for q, s in ((1, 'l'), (-1, 'r')):
            x = np.radians(-q * LID_WINKEL_T * w)
            R[n[f'lid_{s}']] = np.eye(3) + np.sin(x) * k_ + (1 - np.cos(x)) * k_ @ k_
        z = 2.2 * huegel(ph, p(3.9), p(4.7))                                # ein Hinterlauf zuckt im Traum
        R[n['huefte']] = R[n['huefte']] @ dreh(0, 0, 0.15 * z)
    g.zusatz.append(schlaf)
    return g


LID_WINKEL_T = 58


def aufstehen(G):
    """Rollt auf den Bauch, stemmt die Vorderbeine hoch, dann die Hinterhand, schüttelt sich."""
    d = 3.4
    g = bw.Bewegung(G.rig, 'aufstehen', d, schleife=False, weich=False, luft=True)
    g.absenken = False
    e = 0.82
    um = lambda ph: 1 - stufe(ph, -0.02, e) if ph < e else 0.0  # noqa: E731
    # Umkehrung von um() für die Schlüssel des Rumpfs
    x = np.linspace(0, e, 400)
    y = np.array([1 - stufe(q, -0.02, e) for q in x])
    zeit = lambda q: float(np.interp(-q, -y, x)) if q > 0 else e  # noqa: E731
    _legen(G, g, zeit)
    for k in ('hals', 'hals2', 'kopf'):
        g.dreh_k[k][1.0] = STAND[k]
    g.pose(1.0, {'huefte': cm(0, 0, 0)}, **STAND)
    g.dreh_k = {k: {(0.0 if q < 1e-6 else q): w for q, w in v.items()} for k, v in g.dreh_k.items()}
    _liegebeine(G, g, um)
    G.leben(g, 1, breit=lambda ph: 1 - stufe(ph, 0.05, 0.3), blinzeln=(0.1, 0.5))
    n = G.rig.nr

    def schuetteln(ph, R, t):
        s = (ph - 0.83) * d
        w = huegel(s, 0.0, 0.56)
        if w > 0:
            for k, st, spaet in (('ruecken', 2.0, 0.0), ('brust', 2.5, 0.03), ('hals', 4.0, 0.06), ('kopf', 7.0, 0.10)):
                R[n[k]] = R[n[k]] @ dreh(0, 0, st * w * np.sin(2 * np.pi * 4.6 * (s - spaet)))
            for q, k in ((1, 'l'), (-1, 'r')):
                R[n[f'ohr_{k}']] = R[n[f'ohr_{k}']] @ dreh(0, 0, 30 * w * np.sin(2 * np.pi * 4.6 * (s - 0.15)))
    g.zusatz.append(schuetteln)
    return g


def alle(rig, id_):
    G = Gangwerk(T_, rig)
    nur = os.environ.get('GANG')
    return [f_(G) for f_ in (stehen, gehen, wuehlen, hinlegen, liegen, aufstehen) if not nur or f_.__name__ in nur.split(',')]
