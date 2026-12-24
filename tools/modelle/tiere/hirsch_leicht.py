"""Leichte Fassung des Rotwilds: Haut, Augen, Schwanz, Geweih (eigenes Teil) – mit Gewichten."""
from hirsch import *
from leichtbau import *
import sys as _sys
import leichtbau as _lb
t = _sys.modules[__name__]
OHR_OFFEN = (0.30, -0.90, 0.10)
KIEFER = ((0, 6.0, -7.5), (0, 32.0, -9.8))
ACHSE = dict(hals=(-0.70, 0.70), hals2=(-0.55, 0.83))
WEICH = dict(ruecken=13.0, brust=12.0, hals=10.0, hals2=9.0, kopf=6.0, kopf_u=(-6.0, 2.5), kopf_tief=(-30.0, -18.0))
BEIN_V = dict(seite=(2.5, 8.5), stark=(0.80, 0.85), weit=(15.0, 13.0), grenze=((-34.5, 70.0), (0.0, -1.0), 7.0), dick=13.0, gelenk=(5.0, 3.6, 2.6))
BEIN_H = dict(seite=(1.2, 8.0), stark=(0.86,), weit=(35.0,), innen=0.12, grenze=((41.0, 77.0), (0.30, -0.95), 9.0), dick=11.5, bauch=(3.0, 26.0, 13.0, 31.0), gelenk=(7.0, 4.6, 2.6))
HUF_LANG = 9.0
LEICHT = dict(
    schnitt_v=((9.9, -36.5, 58.0), (0, 0, 1)), schnitt_h=((10.8, 46.5, 65.0), (0, -0.70, 0.71)), fest=(5.0, 7.5), kopf_ab=-1.0, schaerfe_kopf=1.6, schaerfe_bein=1.1,
    ringe_v=[(-42.0, 0.0, 0, 6.6), (-39.4, 4.2, 12, 5.6), (-38.8, 5.8, 12, 5), (-37.6, 9.5, 12, 4.6), (-36.6, 14.8, 0, 5), (-37.4, 18.5, 0, 4.2), (-37.8, 30.0, 0, 4.2), (-37.8, 39.0, 0, 4.6), (-37.9, 43.5, 0, 5.5), (-37.6, 48.5, 0, 6), (-37.0, 54.0, 0, 7)],
    ringe_h=[(49.5, 0.0, 0, 6.6), (52.2, 4.2, 12, 5.6), (52.8, 5.8, 12, 5), (53.6, 9.5, 12, 4.6), (54.4, 15.0, 0, 5), (54.0, 19.0, 0, 4.2), (55.8, 33.0, 0, 4.2), (57.6, 44.5, -4, 5.2), (58.2, 50.0, -14, 6), (58.4, 54.2, -28, 7.4), (56.0, 58.0, -38, 8.4), (51.8, 61.6, -42, 9)])


def wichtig(P):
    q = K.lokal(P)
    kopf = weich(q[:, 1], -4, 5) * (P[:, 1] < -66)
    a = weich(np.linalg.norm((q - AUGE) / [1, 1.3, 1], axis=1), 5.6, 3.0) * (q[:, 0] > 1.5)
    m = weich(q[:, 1], 30, 34) * kopf
    be = np.maximum(weich(np.linalg.norm((P - [10, -35, 70]) / [10, 15, 12], axis=1), 1.2, 0.4), weich(np.linalg.norm((P - [10, 40, 74]) / [12, 19, 15], axis=1), 1.2, 0.4))
    return np.maximum.reduce([0.55 * kopf, 0.90 * a * kopf, 0.90 * m, 0.38 * be, 0.15 * weich(P[:, 1], -40, -52)])


def kiefer_gewicht(q):
    li = np.interp(q[:, 1], [6, 16, 25, 31, 37], [-15, -11.6, -8.6, -9.0, -9.3])
    return weich(q[:, 2] - li, 0.4, -0.6) * weich(q[:, 1], 9, 22) * weich(q[:, 1], 40, 38)


NAH = dict(grob=0.45, rumpf=930, auge=(4, 4), ohr=(6, 8), ecken=7, stuecke=7, mitte=1.0)
FERN = dict(grob=0.7, rumpf=260, ohr=(3, 6), ecken=4, stuecke=3, mitte=2.0, nur_v=[0, 1, 4, 6, 8, 10], nur_h=[0, 1, 4, 6, 8, 9, 11], ruhe=0)
BACKEN = dict(haut_leicht=(['haut_fein', 'kopf_fein', 'huf_fein', 'ohr_l'], 1.0), auge_leicht=(['auge_l'], 0.4), schwanz_leicht=(['schwanz_fein'], 0.8), geweih_leicht=(['geweih_fein'], 0.7), klaue_leicht=(['huf_fein'], 1.2))
HAAR = ()
FERN_STATT = {}


def _rohr(name, C, r, ecken, faktor=1.0, spitze=True):
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    n, R = v3(1, 0, 0.2), []
    for i in range(len(C)):
        n = n - T[i] * (n @ T[i])
        n /= np.linalg.norm(n)
        w = np.arange(ecken) * 2 * np.pi / ecken
        R.append(C[i] + r[i] * (np.cos(w)[:, None] * n + np.sin(w)[:, None] * np.cross(T[i], n)))
    return massstab(rohr(name, np.array(R)[:, ::-1], deckel_a=False), faktor)


def geweih_leicht(nah=True):
    """Stange und Sprossen als schlanke, spitze Rohre (die Ansätze stecken ineinander); links gebaut, rechts gespiegelt."""
    aus = []
    for i, (L, r) in enumerate(GEWEIH):
        if not nah and i == 2:
            continue
        n = (10 if i == 0 else 4) if nah else (5 if i == 0 else 2)
        s = np.linspace(0, 1, n)
        if i == 0:                                       # Rosenstock steckt im Schädel, darüber der Kranz der Rose
            s = np.array([0, 0.03, 0.05, 0.08, 0.22, 0.38, 0.54, 0.70, 0.86, 1.0] if nah else [0, 0.05, 0.35, 0.68, 1.0])
        if nah and i:
            s = np.array([0, 0.36, 0.72, 1.0])
        C = f.kurve(L, 101)[np.round(s * 100).astype(int)]
        q = np.interp(s, np.linspace(0, 1, len(r)), r) * (1.12 if nah else 1.3)
        q[-1] = q[-1] if i == 0 else 0.12
        if i == 0:
            q[1 if not nah else slice(1, 3)] *= 1.28
        aus.append(_rohr(f'geweih{i}', C, q, (5 if i == 0 else 4) if nah else 3, 1.25))
    o = szene.verbinden(aus, 'geweih_leicht')
    for a in list(o.data.attributes):
        if a.name == 'gespiegelt':
            o.data.attributes.remove(a)
    return spiegeln(o)


def bauen(L, nah=True, sag=print):
    aus = [haut_leicht(t, L)]
    if nah:
        aus.append(spiegeln(massstab(augapfel(t), 2.2)))
        aus.append(afterklauen(t, 2.15))
    q = np.array([0, 0.3, 0.6, 0.85, 1.0]) if nah else np.array([0, 0.5, 1.0])
    aus.append(_rohr('schwanz_leicht', schwanz_mitte(q), schwanz_dick(q) * 1.05, 6 if nah else 4, 1.0))
    aus.append(geweih_leicht(nah))
    for o in aus:
        sag(o.name, len(szene.dreiecke(o)))
    return aus


def gewichte(arm, O):
    gewichte_haut(t, O['haut_leicht'], arm)
    for n in ('auge_leicht', 'geweih_leicht'):
        if n in O:
            skelett.starr(O[n], arm, 'kopf')
    if 'klaue_leicht' in O:
        gewichte_afterklauen(t, O['klaue_leicht'], arm)
    N = skelett.namen(arm)
    o = O['schwanz_leicht']
    P = szene.punkte(o) / CM
    G = np.zeros((len(P), len(N)))
    w = weich(P[:, 1], 56.5, 60.0)
    G[:, N.index('schwanz1')], G[:, N.index('huefte')] = w, 1 - w
    skelett.setzen(o, arm, G)


def form(name, P, art):
    """Hirschkuh: schlanker Hals ohne Mähne, zierlicherer Kopf, weniger Brust. P in cm."""
    if art != 'kuh' or name == 'geweih_leicht':
        return P
    a, b, c = (np.array(MITTE[k]) for k in ('hals', 'hals2', 'kopf'))
    d1, s1 = _lb._strecke(P[:, 1:], a, b)
    d2, s2 = _lb._strecke(P[:, 1:], b, c)
    s = np.where(d1 < d2, s1 * 0.5, 0.5 + s2 * 0.5)
    m = np.where((d1 < d2)[:, None], a + s1[:, None] * (b - a), b + s2[:, None] * (c - b))
    w = np.interp(s, [0, 0.35, 0.75, 1.0], [0.75, 1.0, 0.85, 0.0]) * weich(P[:, 2], 72, 92) * weich(P[:, 1], -32, -47) * (1 - _lb._am_kopf(t, K.lokal(P), P))
    q = P.copy()
    q[:, 0] *= 1 - 0.22 * w
    q[:, 1:] = m + (P[:, 1:] - m) * (1 - 0.28 * w)[:, None]
    br = weich(np.linalg.norm((P - [0, -56, 86]) / [30, 17, 20], axis=1), 1.0, 0.1)
    q[:, 1] += 4.0 * br
    return q


_farben = lambda a, b: [dict(name='rotbraun', fell=a, lang=a, haeufig=0.6), dict(name='graubraun', fell=b, lang=b, haeufig=0.4)]  # noqa: E731
_alle = ['stehen', 'aesen', 'gehen', 'fliehen', 'fallen']
AUSGABEN = [dict(id='hirsch', extra=(('geweih_leicht', 'kopf'),), angaben=dict(teile=dict(geweih=_alle), hoehe=round(218 * CM, 3))), dict(id='hirschkuh', ohne=('geweih_leicht',), form='kuh', angaben=dict(massstab=0.465, varianten=_farben('#fffaf0', '#e8e4da')))]
VARIANTEN = _farben('#f6e2cf', '#d2cfc8')
ANGABEN = dict(hoehe=round(165 * CM, 3), besitzerfarbe=False, grenze_dreiecke=4000, massstab=0.5, varianten=VARIANTEN, farbkanaele='tier')


def maske(name, P):
    M = np.zeros((len(P), 4))
    M[:, 1] = name in ('haut_leicht', 'schwanz_leicht')
    M[:, 3] = 1
    return M
