"""Leichte Fassung des Schweins: Haut, Augen, Borstenkamm, Kringelschwanz – mit Gewichten."""
from schwein import *
from leichtbau import *
import sys as _sys
t = _sys.modules[__name__]
OHR_OFFEN = (-0.30, 0.10, -0.95)
KIEFER = ((0, 9.0, -11.0), (0, 32.0, -15.2))
ACHSE = dict(hals=(-1.0, 0.05), hals2=(-0.98, 0.1))
WEICH = dict(ruecken=11.0, brust=10.0, hals=8.0, hals2=7.0, kopf=6.0, kopf_u=(-8.0, 3.0), kopf_tief=(-32.0, -20.0))
BEIN_V = dict(seite=(3.0, 9.0), stark=(0.75, 0.80), weit=(13.0, 11.0), grenze=((-30.0, 34.0), (0.0, -1.0), 5.0), dick=11.0, gelenk=(3.6, 3.0, 2.2))
BEIN_H = dict(seite=(1.5, 8.0), stark=(0.90,), weit=(22.0,), grenze=((36.0, 41.0), (0.35, -0.94), 6.0), dick=14.0, gelenk=(4.6, 3.4, 2.2))
HUF_LANG = 8.0
LEICHT = dict(
    schnitt_v=((11.4, -31.5, 29.5), (0, 0, 1)), schnitt_h=((11.6, 44.5, 33.0), (0, -0.64, 0.77)), fest=(4.0, 6.0), kopf_ab=-1.0, schaerfe_kopf=1.55, schaerfe_bein=1.1, umkreis=14.5,                             # der Bauch hängt tiefer als der Schnitt am Vorderbein
    ringe_v=[(-36.5, 0.0, 0, 6.2), (-34.6, 3.6, 10, 5.4), (-34.0, 5.0, 10, 5), (-33.2, 7.3, 6, 5), (-33.2, 9.8, 0, 5), (-34.0, 12.5, 0, 4.5), (-34.2, 17.0, 0, 5), (-34.4, 21.0, 0, 6), (-33.6, 25.0, 0, 7)],
    ringe_h=[(46.5, 0.0, 0, 6.2), (48.4, 3.6, 10, 5.4), (49.0, 5.0, 10, 5), (49.8, 7.5, 6, 5), (49.8, 10.0, 0, 5), (49.4, 13.0, 0, 4.5), (50.2, 19.0, 0, 5), (51.2, 23.0, -8, 6), (51.4, 26.5, -22, 7), (48.4, 30.0, -34, 8)])


def wichtig(P):
    q = K.lokal(P)
    kopf = weich(q[:, 1], -4, 6) * (P[:, 1] < -56)
    a = weich(np.linalg.norm((q - AUGE) / [1, 1.3, 1], axis=1), 6.0, 3.2) * (q[:, 0] > 2)
    m = weich(lang(q[:, 1]), 39, 42) * kopf
    be = np.maximum(weich(np.linalg.norm((P - [11, -31, 36]) / [10, 13, 10], axis=1), 1.2, 0.4), weich(np.linalg.norm((P - [11, 36, 40]) / [11, 15, 12], axis=1), 1.2, 0.4))
    return np.maximum.reduce([0.42 * kopf, 0.85 * a * kopf, 0.95 * m, 0.40 * be])


def kiefer_gewicht(q):
    u = lang(q[:, 1])
    li = np.interp(u, [8, 20, 28, 37, 42], [-21, -16.5, -14.4, -14.3, -14.6])
    return weich(q[:, 2] - li, 0.6, -0.8) * weich(u, 11, 26) * weich(u, 44.4, 42.8)


NAH = dict(grob=0.45, rumpf=1248, auge=(4, 4), ohr=(10, 10), ecken=8, stuecke=7, mitte=1.0)
FERN = dict(grob=0.7, rumpf=330, ohr=(3, 6), ecken=5, stuecke=3, mitte=2.2, nur_v=[0, 1, 3, 5, 7], nur_h=[0, 1, 3, 5, 7, 8], ruhe=0)
BACKEN = dict(haut_leicht=(['haut_fein', 'kopf_fein', 'huf_fein', 'ohr_l'], 1.1), auge_leicht=(['auge_l'], 0.4), kamm_leicht=(['kamm_fein'], 1.6), schwanz_leicht=(['schwanz_fein'], 0.8), klaue_leicht=(['huf_fein'], 1.2))
OHNE_SCHATTEN = ('kamm_fein', 'ohr_l', 'ohr_r')
OHR_REIHEN, OHR_SPITZE = 0.68, 58                     # mehr Ringe zur Spitze hin: runder Ohrrand
OHR_EIGEN = True                                     # die Hängeohren liegen dicht über dem Auge: getrennt backen, sonst klebt ihr Bild im Gesicht
HAAR = ('kamm_leicht',)
NORMALEN = dict(kamm_leicht=lambda P: np.stack([0.3 * np.sign(P[:, 0]), 0 * P[:, 0], 1 + 0 * P[:, 0]], 1))
FERN_STATT = {}


def kamm_leicht(leib, nah=True):
    """Kurze Haarbüschel, versetzt in mehreren Reihen auf dem Rücken: vorn und hinten laufen sie auf null aus, der Rand franst durchsichtig."""
    if not nah:
        G = [[(0.02, a - 0.4, oben_auf(leib, 0.0, a, 95, 40) - 1.7), (0.02, a + 0.7 * float(kamm_hoehe(a)), oben_auf(leib, 0.0, a, 95, 40) + 0.85 * float(kamm_hoehe(a)))] for a in np.linspace(-61, 45, 5)]
        o = flaeche('kamm_leicht', np.array(G))
        return massstab(o, 1.5)
    rng = np.random.default_rng(8)
    aus = []
    for i in range(15):
        m = -56 + i * 6.7 + rng.uniform(-1.5, 1.5)
        x = (-1.9, 0.7, -0.6, 2.0)[i % 4] + rng.uniform(-0.3, 0.3)
        l = rng.uniform(8.5, 11.5)
        G = []
        for q, h in ((-1, 0.0), (-0.45, 0.85), (0.35, 1.0), (1, 0.0)):
            a, b = m + q * l, x * (1 + 0.12 * q)
            z = oben_auf(leib, b, a, 95, 40)
            h = h * float(kamm_hoehe(a)) * 0.95
            n = 1 if x > 0 else -1                       # die Büschel fallen nach links und rechts auseinander, sonst sieht man von oben nur Striche
            R = [(b - 0.3 * n, a - 0.3, z - 0.8), (b + n * (0.15 + 0.85 * h), a + h * 0.95, z + h * 0.52 - (0.4 if h == 0 else 0))]
            G.append(R[::-1] if x > 0 else R)
        aus.append(flaeche(f'kamm{i}', np.array(G)))
    o = szene.verbinden(aus, 'kamm_leicht')
    o.name = 'kamm_leicht'
    return massstab(o, 1.5)


def schwanz_leicht(nah=True):
    from malen import schlauch_netz
    q = np.linspace(0, 1, 13 if nah else 5) if nah else np.array([0, 0.25, 0.5, 0.8, 1.0])
    C, r = schwanz_mitte(q), schwanz_dick(q) * (1.06 if nah else 1.3)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    n, R, m = v3(1, 0, 0), [], 5 if nah else 3
    for i in range(len(C)):
        n = n - T[i] * (n @ T[i])
        n /= np.linalg.norm(n)
        w = np.arange(m) * 2 * np.pi / m
        R.append(C[i] + r[i] * (np.cos(w)[:, None] * n + np.sin(w)[:, None] * np.cross(T[i], n)))
    return massstab(rohr('schwanz_leicht', np.array(R)[:, ::-1]), 1.1)


def bauen(L, nah=True, sag=print):
    leib = gitter(haut_form(True)[0])
    h = haut_leicht(t, L)
    if nah:                                              # Rumpf rechts mit eigenem Bild, sonst wären die Flecken gespiegelt
        eigenes_bild(h, lambda P: (P[:, 1] > -48) & (P[:, 2] > 30))
    aus = [h]
    if nah:
        aus.append(spiegeln(massstab(augapfel(t), 2.2)))
        aus.append(afterklauen(t, 2.75, 0.8))
    aus += [kamm_leicht(leib, nah), schwanz_leicht(nah)]
    for o in aus:
        sag(o.name, len(szene.dreiecke(o)))
    return aus


def gewichte(arm, O):
    gewichte_haut(t, O['haut_leicht'], arm)
    if 'auge_leicht' in O:
        skelett.starr(O['auge_leicht'], arm, 'kopf')
    if 'klaue_leicht' in O:
        gewichte_afterklauen(t, O['klaue_leicht'], arm)
    # Kamm: Fuß und Spitze gehen mit der Haut an derselben Stelle
    N = skelett.namen(arm)
    o = O['kamm_leicht']
    P = szene.punkte(o) / CM
    skelett.setzen(o, arm, gewichte_punkte(t, P, N, beine=False))
    o = O['schwanz_leicht']
    P = szene.punkte(o) / CM
    G = np.zeros((len(P), len(N)))
    w = weich(P[:, 1], 58.5, 62.0)
    G[:, N.index('schwanz1')], G[:, N.index('huefte')] = w, 1 - w
    skelett.setzen(o, arm, G)


def flecken(P):
    """0 = Fleck, 1 = Grundfarbe (große, unregelmäßige Flecken, links und rechts verschieden)."""
    r = sk.rauschen(P, (0.034, 0.030, 0.034), 2, 77) + 0.22 * sk.rauschen(P, 0.12, 2, 78) + 0.05 * sk.rauschen(P, 0.8, 2, 79)
    return np.maximum(weich(r, 0.16, 0.12), np.maximum(weich(P[:, 2], 24, 18), weich(lang(K.lokal(P)[:, 1]), 40, 43) * (P[:, 1] < -70)))


AUSGABEN = [dict(id='schwein', extra=())]
VARIANTEN = [
    dict(name='rosa', fell='#ffffff', lang='#ffffff', fleck='#ffffff', haeufig=0.40),
    dict(name='gefleckt', fell='#fff4ea', lang='#fff4ea', fleck='#4a3f3a', haeufig=0.35),
    dict(name='dunkel', fell='#5e4a40', lang='#5e4a40', fleck='#4a3a33', haeufig=0.25),
]
ANGABEN = dict(hoehe=round(82.5 * CM, 3), besitzerfarbe=False, grenze_dreiecke=4000, massstab=0.5, varianten=VARIANTEN, farbkanaele='tier')


def maske(name, P):
    M = np.zeros((len(P), 4))
    M[:, 1] = name != 'auge_leicht'
    M[:, 3] = 1
    return M
