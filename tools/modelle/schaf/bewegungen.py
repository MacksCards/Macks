"""Bewegungen des Schafs: stehen, gehen, grasen, hinlegen, ruhen, aufstehen.

Maße in cm (werden mit CM umgerechnet). Vorzeichen siehe lib/bewegung.py: nicken + heißt bei Hals und Kopf „senken“,
bei herabhängenden Beinteilen „nach hinten“.
"""
from koerper import *
from lib import bewegung as bw
from haut import LID_HUB, LID_WINKEL

BEINE = ('vl', 'vr', 'hl', 'hr')
STAND = dict(hals=(-7, 0, 0), hals2=(-5, 0, 0), kopf=(5, 0, 0))
# Grundstellung: Kein Schaf steht wie ein Tisch – links vorn etwas vor, links hinten etwas zurück (cm), Röhren entsprechend schräg (Grad)
SV = dict(vl=(0.4, -3.4, 0), vr=(0, 1.3, 0), hl=(0.5, 3.8, 0), hr=(0, -1.9, 0))
SR = dict(vl=-6.0, vr=2.0, hl=5.0, hr=-2.5)
LIEG = dict(huefte=(-1.0, 0, 6.5), brust=(-2, 0, -2.5), hals=(-10, -3, 0), hals2=(-8, -5, 0), kopf=(9, -4, 0), schwanz=(-7, 0, 5), schulterblatt_vl=(8, 0, 0), schulterblatt_vr=(8, 0, 0))
TIEF = 26.4        # so weit sinkt der Rumpf beim Liegen
LIEG_T = (1.0, 3.0, -TIEF)


def _lauf(schluessel, weich=False):
    """Verlauf ohne Schleife; Werte Zahl oder Tupel."""
    f_ = bw.verlauf(schluessel, schleife=False, weich=weich)
    return lambda x: f_(x)


def _knoten(k):
    return dict(v=('oberarm', 'unterarm', v3(0, 1, 0)), h=('oberschenkel', 'unterschenkel', v3(0, -1, 0)))[k[0]]


def _gelenke(k):
    s = v3(1 if k[1] == 'l' else -1, 1, 1)
    Q = VORN if k[0] == 'v' else HINTEN
    return Q[-3] * s, Q[-2] * s, Q[-1] * s


def _um(w):
    """Drehung aus (nicken, drehen, neigen, rollen); rollen = um die eigene Längsachse (+ = Spitze zur rechten Körperseite)."""
    w = (list(w) + [0, 0, 0])[:4]
    return bw.dreh(*w[:3]) @ bw.dreh(0, -w[3], 0)


def beinplan(rig, bew, k, roehre=0.0, huf=0.0, frei=0.0, ort=None, versatz=(0, 0, 0), pol=None, luft=0.0):
    """Ein Bein führen. Solange frei = 0, steht der Huf fest (um „versatz“ verschoben) und flach; bei frei = 1 liegt das
    Fußwurzel- bzw. Sprunggelenk am „ort“ (cm). roehre/huf: Winkel gegen die Ruhelage (nicken). Alles Zahl oder Funktion.
    luft: so hoch (cm) bleibt der Huf mindestens über dem Boden – beim Umsetzen > 0, damit er nicht schleift."""
    C, F, S = _gelenke(k)
    fn = lambda q: q if callable(q) else (lambda ph: np.atleast_1d(np.asarray(q, float)))  # noqa: E731
    l_ = fn(luft)
    r_, h_, w_, o_, v_ = fn(roehre), fn(huf), fn(frei), fn(C if ort is None else ort), fn(versatz)
    rn, hn = f'roehre_{k}', f'huf_{k}'
    hc = rig.kopf[rig.nr[rn]]
    ob, un, p = _knoten(k)
    knie = np.array(p if pol is None else pol(0.0) if callable(pol) else pol, float)      # Knierichtung; darf sich im Lauf ändern

    def bahn(ph):
        if callable(pol):
            knie[:] = pol(ph)
        w = float(np.clip(w_(ph)[0], 0, 1))
        a = np.atleast_1d(r_(ph))
        Dr = _um(a)
        b = np.atleast_1d(h_(ph)) * 1.0
        Dh = _um(b)
        steht = F + v_(ph) - Dr @ (F - C)
        z = steht * (1 - w) + np.asarray(o_(ph)) * w
        # Hufspitze und Ballen nie unter den Boden
        fe = z + Dr @ (F - C)
        tief = min((fe + Dh @ (S * [1, 1, 0] + v3(0, q, zz) - F))[2] for q, zz in ((-0.3, 0), (5.8, 0), (1.0, 3.4), (6.2, 3.4)))
        li = float(l_(ph)[0])
        if tief < li:
            z = z + [0, 0, li - tief]
        return {rn: Dr, hn: Dh}, rn, hc, z * CM
    bew.fuss(f'{ob}_{k}', f'{un}_{k}', [rn, hn], bahn, knie)


# --- kleine Lebenszeichen ---
def _huegel(x, a, b):
    """Sanfter Buckel 0 → 1 → 0 zwischen a und b."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return np.sin(np.pi * t) ** 2


def _weich(ph, a, b):
    u = np.clip((ph - a) / (b - a), 0, 1)
    return float(u * u * (3 - 2 * u))


def zusatz(rig, bew, atem=3, tiefe=0.45, ohren=(), kauen=(), schwanz=(), blinzeln=(), breit=None):
    """atem: Züge je Schleife; ohren: (Seite, Beginn, Ende, Stärke) – Ohr zuckt mehrmals; kauen: (Beginn, Ende, Anzahl);
    schwanz: (Beginn, Ende, Ausschlag); blinzeln: Zeitpunkte; breit: Funktion(Phase) 0..1, wie sehr der liegende Bauch auseinandergeht."""
    n = rig.nr
    a_ = LID_ACHSE @ KM
    k_ = np.array([[0, -a_[2], a_[1]], [a_[2], 0, -a_[0]], [-a_[1], a_[0], 0]])      # Drehung um die Längsachse der Lidspalte

    def z(ph, R, t):
        a = 0.5 - 0.5 * np.cos(2 * np.pi * atem * ph)
        a = a ** 1.2
        for s, q in (('l', 1), ('r', -1)):
            l_ = 0.0 if breit is None else float(np.ravel(breit(ph))[0])
            t[n[f'flanke_{s}']] = np.array([q * (tiefe * a + 3.0 * l_), 0, 0.12 * a + 1.0 * l_]) * CM
            w_ = max([1 - abs((ph - b) * bew.dauer) / 0.115 for b in blinzeln] + [0.0])
            w_ = np.radians(-q * LID_WINKEL * min(1.0, w_ * 1.5))
            t[n[f'lid_{s}']] = np.array([-np.sin(w_) / np.sin(np.radians(LID_WINKEL)) * LID_HUB, 0, 0]) * CM
            R[n[f'lid_{s}']] = np.eye(3) + np.sin(w_) * k_ + (1 - np.cos(w_)) * k_ @ k_
        for s, b, e, st in ohren:
            h = _huegel(ph, b, e)
            w = np.sin((ph - b) * bew.dauer * 2 * np.pi * 3.1)
            q = 1 if s == 'l' else -1
            i = n[f'ohr_{s}']
            R[i] = R[i] @ bw.dreh(0, q * st * h * (0.55 + 0.45 * w), -q * st * 0.45 * h * w)
        for b, e, m in kauen:
            u = (ph - b) / (e - b)
            if 0 < u < 1:
                h = min(1, u * m * 0.8, (1 - u) * m * 0.8)
                p = 2 * np.pi * u * m
                i = n['kiefer']
                R[i] = R[i] @ bw.dreh(h * (3.6 - 3.6 * np.cos(p)), h * 4.2 * np.sin(p + 0.6), 0)
        for b, e, st in schwanz:
            h = _huegel(ph, b, e)
            w = np.sin((ph - b) * bew.dauer * 2 * np.pi * 2.6)
            R[n['schwanz']] = R[n['schwanz']] @ bw.dreh(-6 * h, 0, st * h * w)
    bew.zusatz.append(z)


def _cm(*a):
    return tuple(np.array(a, float) * CM)


def _mehr(basis, **k):
    q = dict(basis)
    q.update(k)
    return q


# --- Bewegungen ---
def stehen(rig):
    g = bw.Bewegung(rig, 'stehen', 8.0)
    g.pose(0.0, {'huefte': _cm(0, 0, 0)}, **_mehr(STAND, huefte=(0, 0, 0), brust=(0, 0, 0), schwanz=(0, 0, 0), schulterblatt_vl=(0, 0, 0), schulterblatt_vr=(0, 0, 0)))
    g.pose(0.18, {'huefte': _cm(1.3, 0.1, -0.35)}, hals=(-8, 3, 0), hals2=(-6, 6, 1), kopf=(5, 7, 2), huefte=(0, 0.6, 2.2), brust=(0, -0.4, -1.8))
    g.pose(0.40, {'huefte': _cm(1.5, 0.0, -0.45)}, hals=(-8, 4, 0), hals2=(-7, 8, 1), kopf=(6, 9, 3), huefte=(0.2, 0.8, 2.6), brust=(0, -0.6, -2.1))
    g.pose(0.55, {'huefte': _cm(-0.4, -0.2, -0.1)}, hals=(-5, 0, 0), hals2=(-3, 0, 0), kopf=(5, -1, 0), huefte=(0.1, 0, -0.3), brust=(0, 0, 0.2))
    g.pose(0.80, {'huefte': _cm(-1.0, 0, -0.3)}, hals=(-6, -3, 0), hals2=(-4, -6, -1), kopf=(4, -5, -2), huefte=(0, -0.4, -1.6), brust=(0, 0.3, 1.2))
    for k in BEINE:
        beinplan(rig, g, k, SR[k], versatz=SV[k])
    zusatz(rig, g, 3, 0.42, ohren=(('l', 0.10, 0.19, 24), ('r', 0.47, 0.56, 26), ('l', 0.70, 0.76, 18)), schwanz=((0.28, 0.44, 20), (0.80, 0.93, 16)), kauen=((0.52, 0.98, 5),), blinzeln=(0.23, 0.49, 0.54, 0.87))
    return g


WEG = 70.0   # cm je Schleife (alle vier Beine einmal)


def _sauberer_tritt(bahn, weg, beginn, stand, mitte):
    """Schwung so führen, dass der Huf beim Abheben und Aufsetzen im Boden wirklich steht (Tempo und Beschleunigung 0)."""
    def b(ph):
        D, huf, p, q = bahn(ph)
        x = (ph - beginn) % 1.0
        if x >= stand:
            u = (x - stand) / (1 - stand)
            q = np.array(q, float)
            q[1] = p[1] + mitte - weg * stand / 2 + weg * x - weg * (u ** 3 * (10 - 15 * u + 6 * u * u))
            q[2] += 0.75 * CM * np.sin(np.pi * u) ** 0.35 * (1 - np.sin(np.pi * u))   # Huf löst sich zügig vom Boden
        return D, huf, p, q
    b.stand = (beginn, stand)
    return b


def gehen(rig):
    g = bw.Bewegung(rig, 'gehen', 1.0667, WEG * CM)
    st = 20 / 32                                                      # 32 Bilder: Auftritt und Abheben genau auf einem Bild
    # Rumpf: zweimal je Schleife leicht auf und ab, Hüfte und Schulter gegeneinander
    g.halbschritt(0.00, {'huefte': _cm(0.55, 0.0, -1.15)}, huefte=(0.7, 2.2, -1.6), ruecken=(0, -1.6, 0.6), brust=(-0.4, -1.8, 1.4), hals=(3.6, 0.6, 0), hals2=(2.0, 0.8, 0), kopf=(-2.6, 0.4, 0), schwanz=(2, 0, 6))
    g.halbschritt(0.125, {'huefte': _cm(0.75, 0.15, -0.75)}, huefte=(0.2, 1.4, -2.0), ruecken=(0, -1.0, 0.8), brust=(0.3, -0.8, 1.6), hals=(0.4, 0.4, 0), hals2=(1.2, 0.4, 0), kopf=(-0.6, 0.2, 0), schwanz=(0, 0, 3))
    g.halbschritt(0.25, {'huefte': _cm(0.45, 0.0, -0.95)}, huefte=(-0.6, 0.0, -1.0), ruecken=(0, 0.2, 0.3), brust=(0.6, 0.9, 0.8), hals=(-3.4, -0.4, 0), hals2=(-2.0, -0.6, 0), kopf=(2.6, -0.2, 0), schwanz=(-2, 0, -2))
    g.halbschritt(0.375, {'huefte': _cm(0.05, -0.15, -0.8)}, huefte=(-0.1, -1.2, 0.6), ruecken=(0, 1.0, -0.3), brust=(0.0, 1.8, -0.4), hals=(-0.2, -0.6, 0), hals2=(-1.0, -0.8, 0), kopf=(0.8, -0.4, 0), schwanz=(0, 0, -5))
    # Fußfolge: hinten links, vorn links, hinten rechts, vorn rechts (Viertakt)
    for k, b in (('hl', 0.0), ('vl', 0.25), ('hr', 0.5), ('vr', 0.75)):
        C, F, S = _gelenke(k)
        rn = [f'roehre_{k}', f'huf_{k}']
        s = 1 if k[1] == 'l' else -1
        sohle = (S * [1, 1, 0] + [0, 2.8, 0]) * CM
        if k[0] == 'v':
            w = {rn[0]: {0.0: -21, 0.10: -14, 0.32: 3, 0.45: 14, 0.55: 21, 0.64: 28, 0.74: 26, 0.85: 3, 0.94: -17}}
            mitte, hub, kn = -4.5, 2.3, 34
        else:
            w = {rn[0]: {0.0: -9, 0.12: -7, 0.35: 5, 0.55: 24, 0.64: 38, 0.76: 40, 0.87: 14, 0.95: -5}}
            mitte, hub, kn = -3.5, 2.9, 46
        ob, un, pol = _knoten(k)
        g.fuss(f'{ob}_{k}', f'{un}_{k}', rn, _sauberer_tritt(bw.trittbahn(rig, rn, sohle, WEG * CM, b, st, hub * CM, mitte=mitte * CM, seitlich=-s * 0.9 * CM, winkel=w, abknicken=kn, huflaenge=6.3 * CM), WEG * CM, b, st, mitte * CM), pol)
        if k[0] == 'v':  # das Schulterblatt schwingt mit: vorn beim Auftritt, hinten beim Abdrücken
            for x, a in ((0.0, -9), (0.32, 0), (0.64, 9), (0.82, 1)):
                g.pose((x + b) % 1, **{f'schulterblatt_{k}': (a, 0, 0)})
    zusatz(rig, g, 1, 0.25, blinzeln=(0.36,))
    n = rig.nr

    def ohren(ph, R, t):
        w = np.sin(4 * np.pi * ph - 0.6)
        for q, s in ((1, 'l'), (-1, 'r')):
            R[n[f'ohr_{s}']] = bw.dreh(0, q * 3, q * (3 + 4.5 * w))
    g.zusatz.append(ohren)
    return g


UNTEN = dict(huefte=(3.2, 0, 0), brust=(8, 0, 0), hals=(50, 0, 0), hals2=(25, 0, 0), kopf=(-57, 0, 0), schulterblatt_vl=(-3, 0, 0), schulterblatt_vr=(-3, 0, 0))


def _unten(dn=0, dd=0, kn=0, kd=0):
    """Grashaltung mit kleiner Abweichung: Hals heben/drehen, Kopf nicken/drehen."""
    q = dict(UNTEN)
    q['hals'] = (50 + dn, dd, 0)
    q['hals2'] = (25 + dn * 0.4, dd * 0.7, 0)
    q['kopf'] = (-57 + kn, kd, 0)
    return q


def grasen(rig):
    """Kopf senken, rupfen, kauen, weiterrupfen, heben. Zwischen „unten_von“ und „unten_bis“ lässt sich beliebig oft wiederholen."""
    d = 11.0
    p = lambda sek: sek / d  # noqa: E731
    g = bw.Bewegung(rig, 'grasen', d, weich=False, unten_von=round(1.8 / d, 4), unten_bis=round(9.0 / d, 4))
    tief = {'huefte': _cm(0, -0.8, -1.6)}
    null = _mehr(STAND, huefte=(0, 0, 0), brust=(0, 0, 0), schulterblatt_vl=(0, 0, 0), schulterblatt_vr=(0, 0, 0))
    g.pose(0.0, {'huefte': _cm(0, 0, 0)}, **null)
    g.pose(p(0.2), {'huefte': _cm(0, 0, 0)}, **null)
    g.pose(p(0.9), {'huefte': _cm(0, -0.5, -0.9)}, huefte=(1.8, 0, 0), brust=(4.5, 0, 0), hals=(20, 1, 0), hals2=(9, 1, 0), kopf=(-14, 0, 0), schulterblatt_vl=(-1.6, 0, 0), schulterblatt_vr=(-1.6, 0, 0))
    g.pose(p(1.8), tief, **_unten(0, 3, 0, 2))
    # Rupfen: Maul fasst zu, kurzer Ruck nach hinten-oben und zur Seite, neu ansetzen
    zeit, seite = 1.8, 3
    for i, neu in enumerate((5, 7, 4, -1, -4)):
        g.pose(p(zeit + 0.22), **_unten(0.6, seite, 3.5, seite * 0.8))
        g.pose(p(zeit + 0.40), **_unten(-3.2, seite - 1.5, -5.5, seite * 0.8 - 3))
        zeit += 0.72
        seite = neu
        g.pose(p(zeit), **_unten(0, seite, 0, seite * 0.8))
    # Kauen mit leicht gehobenem Kopf
    g.pose(p(zeit + 0.45), **_unten(-12, -3, 6, -2))
    g.pose(p(zeit + 1.75), **_unten(-13, -1, 7, 1))
    zeit += 2.25
    seite = 1
    g.pose(p(zeit), **_unten(0, seite, 0, 1))
    for neu in (4, 3):
        g.pose(p(zeit + 0.22), **_unten(0.6, seite, 3.5, seite * 0.8))
        g.pose(p(zeit + 0.40), **_unten(-3.2, seite - 1.5, -5.5, seite * 0.8 - 3))
        zeit = 9.0 - 0.675 if neu == 4 else 9.0
        seite = neu
        g.pose(p(zeit), **_unten(0, seite, 0, seite * 0.8 if neu != 3 else 2))
    g.pose(p(9.0), tief, **_unten(0, 3, 0, 2))
    g.pose(p(9.6), {'huefte': _cm(0, -0.5, -0.9)}, huefte=(1.8, 0, 0), brust=(4.5, 0, 0), hals=(17, 1, 0), hals2=(6, 1, 0), kopf=(-12, 0, 0), schulterblatt_vl=(-1.6, 0, 0), schulterblatt_vr=(-1.6, 0, 0))
    g.pose(p(10.3), {'huefte': _cm(0, 0.1, 0)}, **_mehr(null, hals=(-8.5, 0, 0), hals2=(-6, 0, 0), kopf=(6, 0, 0)))
    # Zwischendurch setzt es ein Vorderbein vor und später wieder zurück, die Hüfte gibt dabei etwas nach
    for t, x, y, z, n in ((1.8, 0, -0.8, -1.6, 0), (3.4, 0.9, -0.9, -1.8, 1.5), (4.1, 1.0, -1.5, -1.9, 2.2), (5.2, -0.5, -2.1, -1.9, -1.2), (7.0, -0.7, -1.9, -1.8, -1.8), (7.9, 0.8, -1.4, -1.8, 1.6), (9.0, 0, -0.8, -1.6, 0)):
        g.lage_k['huefte'][p(t)] = _cm(x, y, z)
        g.dreh_k['huefte'][p(t)] = (3.2, 0, n)
    vor = {'vr': (3.65, 4.05, 8.1, 8.5), 'hl': (4.75, 5.15, 7.35, 7.7)}
    for k in BEINE:
        a = np.array(SV[k], float)
        if k not in vor:
            beinplan(rig, g, k, SR[k], versatz=SV[k])
            continue
        t0, t1, t2, t3 = vor[k]
        b = a + [0, -5.2 if k == 'vr' else -4.4, 0]
        w1, e = SR[k] - (8 if k == 'vr' else 6), 0.07                       # e: erst abheben, dann versetzen, dann absetzen
        kn = (SR[k] + w1) / 2
        beinplan(rig, g, k, _lauf({0: SR[k], p(t0): SR[k], p((t0 + t1) / 2): kn + 15, p(t1): w1, p(t2): w1, p((t2 + t3) / 2): kn + 12, p(t3): SR[k], 1: SR[k]}),
                 huf=_lauf({0: 0, p(t0): 0, p((t0 + t1) / 2): 16, p(t1): 0, p(t2): 0, p((t2 + t3) / 2): 10, p(t3): 0, 1: 0}),
                 versatz=_lauf({0: a, p(t0 + e): a, p((t0 + t1) / 2): (a + b) / 2 + [0, 0, 1.6], p(t1 - e): b, p(t2 + e): b, p((t2 + t3) / 2): (a + b) / 2 + [0, 0, 1.6], p(t3 - e): a, 1: a}),
                 luft=_lauf({0: 0, p(t0): 0, p(t0 + e): 1.2, p(t1 - e): 1.2, p(t1): 0, p(t2): 0, p(t2 + e): 1.2, p(t3 - e): 1.2, p(t3): 0, 1: 0}))
    zusatz(rig, g, 4, 0.40, ohren=(('l', p(2.6), p(3.1), 20), ('r', p(4.6), p(5.2), 24), ('l', p(7.4), p(7.9), 18)), schwanz=((p(3.0), p(4.6), 20), (p(6.6), p(8.0), 17)),
           kauen=((p(1.75), p(5.4), 6), (p(5.5), p(7.5), 4), (p(7.6), p(8.9), 2), (p(9.5), p(10.95), 3)), blinzeln=(p(1.1), p(4.9), p(6.6), p(9.9)))
    return g


def _legeplan(rig, g, um):
    """Gemeinsamer Ablauf fürs Hinlegen; um(phase) verteilt die Zeit (Aufstehen läuft denselben Weg zurück)."""
    def pose(ph, t, **k):
        g.pose(um(ph), {'huefte': _cm(*t)}, **k)
    null = _mehr(STAND, huefte=(0, 0, 0), brust=(0, 0, 0), schwanz=(0, 0, 0), schulterblatt_vl=(0, 0, 0), schulterblatt_vr=(0, 0, 0))
    pose(0.0, (0, 0, 0), **null)
    pose(0.10, (-1.2, 0.6, -0.4), **_mehr(null, huefte=(1.0, 0, -1.2), hals=(8, -2, 0), hals2=(4, 0, 0), kopf=(2, 0, 0)))
    pose(0.22, (-1.0, -0.6, -1.4), **_mehr(null, huefte=(10, 0, -1.5), brust=(2, 0, 0), hals=(8, -2, 0), hals2=(2, 0, 0), kopf=(-4, 0, 0), schulterblatt_vl=(-6, 0, 0), schulterblatt_vr=(0, 0, 0)))
    pose(0.34, (-0.2, -1.8, -2.6), **_mehr(null, huefte=(23.5, 0, -0.5), brust=(1, 0, 0), hals=(-6, 0, 0), hals2=(-6, 0, 0), kopf=(-4, 0, 0), schulterblatt_vl=(-4, 0, 0), schulterblatt_vr=(-5, 0, 0)))
    pose(0.46, (0.2, -1.6, -3.4), **_mehr(null, huefte=(24.0, 0, 0.8), brust=(1, 0, 0), hals=(-8, 0, 0), hals2=(-6, 0, 0), kopf=(-3, 0, 0), schulterblatt_vl=(-3, 0, 0), schulterblatt_vr=(-3, 0, 0)))
    pose(0.64, (0.7, 0.6, -14.0), huefte=(15.5, 0, 2.5), brust=(0, 0, -1), hals=(-9, -1, 0), hals2=(-7, -2, 0), kopf=(3, -2, 0), schwanz=(-6, 0, 3), schulterblatt_vl=(2, 0, 0), schulterblatt_vr=(2, 0, 0))
    pose(0.80, (1.0, 2.8, -TIEF + 0.6), huefte=(1.5, 0, 5.5), brust=(-1.5, 0, -2.5), hals=(-6, -2, 0), hals2=(-5, -4, 0), kopf=(6, -3, 0), schwanz=(-12, 0, 6), schulterblatt_vl=(7, 0, 0), schulterblatt_vr=(7, 0, 0))
    pose(1.0, LIEG_T, **LIEG)
    for k in BEINE:
        _legebein(rig, g, k, um)


KNIE = v3(7.6, -29.0, 2.36)       # Vorderfußwurzel am Boden (Knien)
LUFT_V = -0.25                # der zurückgeklappte Huf ist runder als seine Prüfpunkte – so liegen Knie und Huf wirklich auf
LIEG_V = KNIE                  # beim Liegen: Unterarm waagrecht nach vorn, Röhre zurückgeklappt
# Sprunggelenk am Boden, Röhre nach vorn: links liegt das Bein sichtbar neben dem Bauch, rechts steckt es unter der Wolle
LIEG_POL = dict(hl=(0.35, -1, 0), hr=(0, -1, 0))
LIEG_HL = dict(hl=v3(13.5, 29.5, 2.7), hr=v3(-6.0, 27.5, 3.4))
# Röhre und Huf im Liegen (nicken, drehen, neigen, rollen): links liegt das Bein auf der Innenseite, der Huf flach daneben
LIEG_RH = dict(hl=((-88, -8, 0, 58), (-82, -8, 0, 68)), hr=((-80, 0, 0, 0), (-56, 0, 0, 0)))


def _legebein(rig, g, k, um):
    s = v3(1 if k[1] == 'l' else -1, 1, 1)
    C, F, S = _gelenke(k)
    um_ = lambda d: _lauf({um(p): w for p, w in d.items()})  # noqa: E731
    a, w0 = np.array(SV[k], float), SR[k]
    if k[0] == 'v':
        d = 0.0 if k[1] == 'l' else 0.075                              # links knickt zuerst ein
        beinplan(rig, g, k,
                 roehre=um_({0: w0, 0.12 + d: 2, 0.145 + d: 2.5, 0.21 + d: 55, 0.30 + d: 70, 1: 70}),
                 huf=um_({0: 0, 0.145 + d: 0, 0.185 + d: 48, 0.30 + d: 112, 1: 112}),
                 frei=um_({0: 0, 0.145 + d: 0, 0.20 + d: 1, 1: 1}),
                 luft=um_({0: 0, 0.12 + d: 0, 0.145 + d: 1.1, 0.31 + d: 1.1, 0.35 + d: LUFT_V, 1: LUFT_V}),
                 versatz=tuple(a),
                 ort=um_({0: C + a, 0.13 + d: C + a + [0, -0.6, 0.2], 0.21 + d: v3(C[0], -28.0, 12.5), 0.30 + d: KNIE * s, 0.48: KNIE * s, 0.80: LIEG_V * s, 1: LIEG_V * s}))
    else:
        d = 0.0 if k[1] == 'l' else 0.075
        vor = -7.5
        vier = lambda w: (w, 0, 0, 0)  # noqa: E731
        r1, h1 = (np.array(x, float) for x in LIEG_RH[k])
        schritt = um_({0: a, 0.41 + d: a, 0.445 + d: (0, vor * 0.4, 2.2), 0.48 + d: (0, vor, 0), 1: (0, vor, 0)})
        beinplan(rig, g, k,
                 roehre=um_({0: vier(w0), 0.38 + d: vier(6), 0.48 + d: vier(-8), 0.60: vier(-22), 0.70: vier(-48), 0.80: r1 * 0.96, 0.84: r1, 1: r1}),
                 huf=um_({0: vier(0), 0.62: vier(0), 0.70: vier(-14), 0.80: h1 * 0.93, 0.84: h1, 1: h1}),
                 frei=um_({0: 0, 0.62: 0, 0.78: 1, 1: 1}),
                 ort=um_({0: LIEG_HL[k], 1: LIEG_HL[k]}), versatz=schritt, pol=um_({0: (0, -1, 0), 0.60: (0, -1, 0), 0.80: LIEG_POL[k], 1: LIEG_POL[k]}),
                 luft=um_({0: 0, 0.39 + d: 0, 0.41 + d: 1.2, 0.48 + d: 1.2, 0.50 + d: 0, 0.62: 0, 0.66: 2.6, 0.85: 2.4, 0.90: 0, 1: 0}))


def hinlegen(rig):
    g = bw.Bewegung(rig, 'hinlegen', 3.4, schleife=False, weich=False)
    _legeplan(rig, g, lambda p: p)
    zusatz(rig, g, 1, 0.42, blinzeln=(0.17, 0.72), breit=lambda ph: _weich(ph, 0.62, 0.86))
    return g


def aufstehen(rig):
    """Wie jedes Schaf: mit dem Kopf ausholen, nach vorn unten werfen und mit diesem Schwung die Hinterhand hochreißen,
    kurz auf den Vorderknien verharren, dann vorn hochdrücken, nachfedern und das Vlies ausschütteln."""
    d = 3.8
    p = lambda s: s / d  # noqa: E731
    # derselbe Weg wie beim Hinlegen, aber mit eigenem Takt: hinten schnell, auf den Knien kurz halten, vorn kräftig
    um = _lauf({0.0: p(2.85), 0.10: p(2.55), 0.22: p(2.15), 0.34: p(1.72), 0.46: p(1.20), 0.64: p(0.92), 0.80: p(0.62), 1.0: p(0.18)})
    g = bw.Bewegung(rig, 'aufstehen', d, schleife=False, weich=False)
    _legeplan(rig, g, lambda x: float(um(x)[0]))
    for k in g.dreh_k:                                                      # bis 0,18 s liegt es noch, ab 2,85 s steht es
        g.dreh_k[k] = {**g.dreh_k[k], 0.0: g.dreh_k[k][p(0.18)], 1.0: g.dreh_k[k][p(2.85)]}
    l = g.lage_k['huefte']
    g.lage_k['huefte'] = {**{k: w for k, w in l.items() if k < p(2.8)}, 0.0: l[p(0.18)], p(2.80): _cm(0, 0.4, 0.25), p(3.02): _cm(0, 0.1, -0.75), p(3.25): _cm(0, 0, 0.1), p(3.45): _cm(0, 0, 0), 1.0: _cm(0, 0, 0)}
    a, b, c = (np.array(LIEG[k], float) for k in ('hals', 'hals2', 'kopf'))
    e, f_, h = (np.array(STAND[k], float) for k in ('hals', 'hals2', 'kopf'))
    kopf = {0.0: (a, b, c), 0.18: (a, b, c), 0.48: ((-24, -2, 0), (-15, -3, 0), (15, -2, 0)), 0.82: ((14, 0, 0), (12, 0, 0), (4, 0, 0)), 1.02: ((21, 0, 0), (13, 0, 0), (-10, 0, 0)), 1.30: ((4, 0, 0), (0, 0, 0), (-10, 0, 0)),
            1.70: ((-11, 0, 0), (-8, 0, 0), (-2, 0, 0)), 2.05: ((9, 0, 0), (5, 0, 0), (2, 0, 0)), 2.45: ((-13, 0, 0), (-10, 0, 0), (6, 0, 0)), 2.85: ((-3, 0, 0), (-2, 0, 0), (4, 0, 0)), 3.15: ((-9, 0, 0), (-6, 0, 0), (6, 0, 0)), d: (e, f_, h)}
    for i, n in enumerate(('hals', 'hals2', 'kopf')):
        g.dreh_k[n] = {p(s): tuple(w[i]) for s, w in kopf.items()}
    zusatz(rig, g, 1, 0.42, schwanz=((p(2.7), p(3.75), 22),), blinzeln=(p(0.3), p(1.5)), breit=lambda ph: 1 - _weich(ph, p(0.6), p(1.15)))
    n = rig.nr

    def schuetteln(ph, R, t):
        s = ph * d - 2.95
        w = _huegel(s, 0.0, 0.74)
        if w <= 0:
            return
        for k, st, spaet in (('ruecken', 3.0, 0.0), ('brust', 4.5, 0.03), ('hals', 6.0, 0.06), ('hals2', 7.0, 0.08), ('kopf', 9.0, 0.10), ('schwanz', 8.0, -0.03)):
            R[n[k]] = R[n[k]] @ bw.dreh(0, 0, st * w * np.sin(2 * np.pi * 4.6 * (s - spaet)))
        for q, k in ((1, 'l'), (-1, 'r')):                                  # Ohren schlagen hinterher, die Wolle schwabbelt
            R[n[f'ohr_{k}']] = R[n[f'ohr_{k}']] @ bw.dreh(0, 0, 26 * w * np.sin(2 * np.pi * 4.6 * (s - 0.15)))
            t[n[f'flanke_{k}']] = t[n[f'flanke_{k}']] + np.array([0, 0, q * 0.8 * w * np.sin(2 * np.pi * 4.6 * (s - 0.05))]) * CM
    g.zusatz.append(schuetteln)
    return g


def ruhen(rig):
    g = bw.Bewegung(rig, 'ruhen', 8.0)
    g.pose(0.0, {'huefte': _cm(*LIEG_T)}, **LIEG)
    g.pose(0.35, {'huefte': _cm(*LIEG_T)}, **_mehr(LIEG, hals=(-8, 1, 0), hals2=(-6, 3, 0), kopf=(9, 4, 1)))
    g.pose(0.65, {'huefte': _cm(*LIEG_T)}, **_mehr(LIEG, hals=(-12, 2, 0), hals2=(-9, 4, 0), kopf=(10, 5, 1)))
    s = lambda q: v3(1 if q[1] == 'l' else -1, 1, 1)  # noqa: E731
    for k in BEINE:
        if k[0] == 'v':
            beinplan(rig, g, k, 70, 112, 1, LIEG_V * s(k), luft=LUFT_V)
        else:
            beinplan(rig, g, k, *LIEG_RH[k], 1, LIEG_HL[k], pol=LIEG_POL[k])
    zusatz(rig, g, 3, 0.55, ohren=(('r', 0.22, 0.30, 24), ('l', 0.55, 0.62, 22), ('r', 0.80, 0.85, 16)), kauen=((0.03, 0.44, 5), (0.50, 0.95, 5)), blinzeln=(0.13, 0.39, 0.47, 0.78), breit=lambda ph: 1.0)
    return g


def alle(rig):
    return [stehen(rig), gehen(rig), grasen(rig), hinlegen(rig), ruhen(rig), aufstehen(rig)]
