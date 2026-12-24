"""Feldgeschütz bauen:  bauen.py [fein] [leicht] [backen] [figur]   (ohne Angabe: alles)

fein   – Einzelteile in voller Feinheit (form.py)          leicht – sparsame Fassungen (nah und fern) mit Abwicklung
backen – Farbe, Relief, Glanz der feinen Teile übertragen  figur  – Skelett, Bewegungen, GLB und JSON schreiben
Umgebung: FIGUREN_LAGER = Zwischenlager, ZIEL = Ordner der fertigen Dateien, KERNE.
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from form import (FELGE, GRIFF, KALIBER, MUENDUNG, NABE, RAD_R, ROHR, ROHR_Z, SPEICHEN, SPUR, STURZ, WAND, WAND_DICK, ZAPFEN_Y, alle, griffstange, lathe, wand_x, wischer_linie)  # noqa: E402
from lib import ausgabe, backen, bewegung as bw, formen, netz, skelett, skulptur as sk, szene  # noqa: E402
import bpy  # noqa: E402

LAGER = os.environ.get('FIGUREN_LAGER', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.zwischen', 'kanone'))
ZIEL = os.environ.get('ZIEL', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'models', 'figuren'))
ausgabe.RELIEF_SAUBER = True
backen.RAND_SAUBER = True
WEITWEG = np.array([4.0, 0, 0])   # beim Backen stehen die Räder abseits: sie drehen sich, also kein fester Schatten der Lafette


def _rohr(L, r, ecken, name, deckel=True):
    """Röhre entlang einer Linie aus wenigen Punkten."""
    L = np.asarray(L, float)
    r = np.ones(len(L)) * r
    T = np.gradient(L, axis=0)
    K = [formen.ring(p, q, q, ecken, t, (0, 0.1, 1) if abs(t[2]) < 0.9 * np.linalg.norm(t) else (0, 1, 0)) for p, q, t in zip(L, r, T)]
    return formen.aussen_richten(formen.ringe(name, K, deckel, deckel))


def _umriss(U, x, halb, fase, name):
    """Brett mit freiem Umriss, Kanten gebrochen (fase = 0: ohne)."""
    U = np.asarray(U, float)
    if fase:
        v, n = U - np.roll(U, 1, 0), np.roll(U, -1, 0) - U
        nn = [np.stack([-q[:, 1], q[:, 0]], 1) / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None] for q in (v, n)]
        m = nn[0] + nn[1]
        m /= np.maximum((m * nn[0]).sum(1), 0.5)[:, None] * 1.0
        fl = 0.5 * np.sum(U[:, 0] * np.roll(U[:, 1], -1) - np.roll(U[:, 0], -1) * U[:, 1])
        I = U + m * fase * (1 if fl > 0 else -1)
        S = [(I, -halb), (U, -halb + fase), (U, halb - fase), (I, halb)]
    else:
        S = [(U, -halb), (U, halb)]
    K = [np.stack([x(q[:, 0]) + h, q[:, 0], q[:, 1]], 1) for q, h in S]
    return formen.aussen_richten(formen.ringe(name, K, True, True))


def _kasten(c, h, fase, name, laengs=0):
    """Balken mit gebrochenen Kanten; laengs = Achse."""
    a, b = [i for i in range(3) if i != laengs]
    E = [(sa * (h[a] - i * fase), sb * (h[b] - (1 - i) * fase)) for sa in (-1, 1) for sb in (-1, 1) for i in ((0, 1) if fase else (0,))]
    E = [(x, y if fase else np.sign(y) * h[b]) for x, y in E]
    E = sorted(E, key=lambda p: np.arctan2(p[1] / h[b], p[0] / h[a]))
    K = np.zeros((2, len(E), 3))
    for i, s in enumerate((-1, 1)):
        K[i, :, laengs] = c[laengs] + s * h[laengs]
        K[i, :, a] = [c[a] + e[0] for e in E]
        K[i, :, b] = [c[b] + e[1] for e in E]
    return formen.aussen_richten(formen.ringe(name, K, True, True))


def leicht(nah):
    """Leichte Fassung: Wörterbuch Name → (Objekt, feine Vorlagen, Knochen, Suchweite, Stücke, Bildanteil)."""
    LT = {}

    def dazu(name, ob, fein, knochen, weit=0.010, stuecke=6, anteil=1.0):
        LT[name] = (ob, fein, knochen, weit, stuecke, anteil)
    HE = ['lafette', 'eisen']
    # Rohr
    if nah:
        nr = [1, 2, 3, 4, 6, 8, 9, 11, 12, 13, 14, 16, 17, 18, 19, 21, 22, 24, 25, 26, 27, 28, 29, 31, 32, 33, 34, 35, 36, 38, 39, 40, 41, 43, 44, 45, 46]
        Q = [ROHR[i] for i in nr] + [(-0.500, KALIBER * 0.98), (-0.452, 0.0002)]          # Seele hinten geschlossen, sonst sieht man durchs Rohr
        r = lathe(Q, 22, 'y', (0, 0, ROHR_Z), 'rohr')
    else:
        Q = [(0.350, 0.004), (0.336, 0.019), (0.310, 0.011), (0.292, 0.056), (0.275, 0.067), (0.200, 0.059), (0.090, 0.058), (0.083, 0.053), (-0.130, 0.048), (-0.460, 0.037), (-0.505, 0.037), (-0.574, 0.048), (-0.590, 0.040), (-0.590, 0.022), (-0.585, 0.003)]
        r = lathe(Q, 9, 'y', (0, 0, ROHR_Z), 'rohr')
    dazu('rohr', r, ['rohr'], 'rohr', 0.012, 7, 1.0)
    if nah:
        zu = []
        for s in (1, -1):
            zu.append(_rohr([(s * 0.052, ZAPFEN_Y, ROHR_Z - 0.004), (s * 0.106, ZAPFEN_Y, ROHR_Z - 0.004)], 0.0205, 10, 'zapfen'))
            L = [(s * 0.021, 0.041, ROHR_Z + 0.044), (s * 0.026, 0.033, ROHR_Z + 0.064), (s * 0.030, 0.006, ROHR_Z + 0.080), (s * 0.030, -0.030, ROHR_Z + 0.080), (s * 0.027, -0.066, ROHR_Z + 0.067), (s * 0.020, -0.088, ROHR_Z + 0.040)]
            zu.append(_rohr(L, [0.0088, 0.0082, 0.0075, 0.0070, 0.0098, 0.0092], 6, 'delphin', False))
        dazu('zapfen', szene.verbinden(zu, 'zapfen'), ['rohr'], 'rohr', 0.008, 6, 0.8)
    # Lafettenwände
    U = WAND if nah else WAND[[0, 1, 3, 5, 7, 9, 11, 13, 15, 17, 20, 22, 23]]
    if not nah:
        U = WAND[[1, 5, 7, 8, 10, 13, 16, 18, 21, 23]]
    for s, n in ((1, 'wand_l'), (-1, 'wand_r')):
        dazu(n, _umriss(U, lambda y: wand_x(y) * s, WAND_DICK + 0.0015, 0.0035 if nah else 0, n), HE, 'lafette', 0.012, 5, 1.0 if nah else 0.8)
    if nah:
        klein = []
        for c, h in (((0, -0.165, 0.392), (0.068, 0.022, 0.030)), ((0, 0.235, 0.345), (0.068, 0.026, 0.028)), ((0, 0.500, 0.225), (0.058, 0.024, 0.026)), ((0, 0.878, 0.050), (0.040, 0.070, 0.035))):
            klein.append(_kasten(c, h, 0, 'riegel'))
        klein.append(_umriss([(0.150, 0.372), (0.310, 0.372), (0.310, 0.399), (0.150, 0.384)], lambda y: 0 * y, 0.032, 0, 'keil'))
        klein.append(_rohr([(0, 0.308, 0.386), (0, 0.330, 0.386), (0, 0.352, 0.387), (0, 0.372, 0.387)], [0.0075, 0.0062, 0.0095, 0.0050], 6, 'keilgriff'))
        dazu('riegel', szene.verbinden(klein, 'riegel'), HE, 'lafette', 0.010, 14, 0.5)
    ach = [_kasten((0, 0, 0.330), (0.243, 0.0385, 0.0385), 0.007 if nah else 0, 'achse')]
    if nah:
        ach += [_rohr([(s * 0.355, 0, 0.340), (s * 0.394, 0, 0.340)], 0.0165, 8, 'schenkel') for s in (1, -1)]
        ach += [_rohr([(s * 0.381, 0, 0.314), (s * 0.381, 0, 0.372)], 0.0052, 4, 'stecker') for s in (1, -1)]
    dazu('achse', szene.verbinden(ach, 'achse'), HE, 'lafette', 0.010, 6 if nah else 4, 0.6)
    gr = [_rohr(formen.kurve(griffstange(s), 8 if nah else 4), np.interp(np.linspace(0, 1, 8 if nah else 4), [0, 0.6, 0.85, 1], [0.0160, 0.0150, 0.0130, 0.0140]), 7 if nah else 3, 'griff') for s in (1, -1)]
    dazu('griffe', szene.verbinden(gr, 'griffe'), HE, 'lafette', 0.008, 2, 0.9)
    if nah:
        ei = []
        for s in (1, -1):
            w = np.radians(np.linspace(-75, 75, 7))
            y = np.r_[-0.106, -0.064, ZAPFEN_Y + np.sin(w) * 0.0245, 0.004, 0.046]
            z = np.maximum(np.r_[0.464, 0.465, ROHR_Z - 0.004 + np.cos(w) * 0.0245, 0.465, 0.464], 0.464)
            L = np.stack([np.full(len(y), 0.0835 * s), y, z], 1)
            T = np.gradient(L, axis=0)
            N = np.stack([0 * y, -T[:, 2], T[:, 1]], 1)
            N /= np.linalg.norm(N, axis=1, keepdims=True)
            K = np.stack([L + [a * 0.0165, 0, 0] + N * h for a, h in ((-1, -0.004), (-1, 0.0048), (1, 0.0048), (1, -0.004))], 1)
            ei.append(formen.aussen_richten(formen.ringe('deckel', K, True, True)))
            for yb in (-0.088, 0.030):
                ei.append(_rohr([(0.0835 * s, yb, 0.466), (0.0835 * s, yb, 0.4815)], [0.0088, 0.0062], 6, 'bolzen'))
            for yh, zo in ((0.180, 0.4128), (0.470, 0.2912)):
                x = wand_x(yh) + WAND_DICK
                ei.append(_rohr([(s * x, yh, zo - 0.040), (s * (x + 0.020), yh, zo - 0.054), (s * (x + 0.026), yh, zo - 0.050), (s * (x + 0.026), yh, zo - 0.030)], 0.0050, 4, 'haken'))
        ei.append(sk.wulst(formen.ring((0, 0.905, 0.102), 0.026, 0.026, 12, (0, 1, 0.25), (0, 0, 1)), 0.0066, True, 'ring', ecken=5))
        ei.append(_rohr([(0, 0.905, 0.080), (0, 0.905, 0.100)], [0.012, 0.008], 6, 'oese'))
        dazu('eisen', szene.verbinden(ei, 'eisenteile'), ['eisen'], 'lafette', 0.008, 26, 0.55)
    # Zubehör
    a, b = wischer_linie()
    d = (b - a) / np.linalg.norm(b - a)
    zu = [_rohr([a, b], 0.0088, 5 if nah else 3, 'stange', False)]
    zu.append(_rohr([b - d * 0.032, b - d * 0.018, b + d * 0.066, b + d * 0.078], [0.012, 0.0215, 0.0215, 0.012], 8, 'wischer') if nah else _rohr([b - d * 0.03, b + d * 0.075], 0.020, 4, 'wischer'))
    if nah:
        zu.append(_rohr([a - d * 0.034, a + d * 0.014], 0.0190, 8, 'setzer'))
    c = np.array([0.0, 0.150, 0.170])
    E = [(-0.0455, 0.0445), (0.0490, 0.0530), (0.0490, 0.0465), (0.0290, 0.0445), (0.0289, 0.002)] if nah else [(-0.0455, 0.0445), (0.0490, 0.0530), (0.040, 0.002)]
    n = 14 if nah else 6
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    zu.append(formen.aussen_richten(formen.ringe('eimer', [np.stack([np.sin(w) * q, c[1] + np.cos(w) * q, np.full(n, c[2] + h)], 1) for h, q in E], True, True)))
    if nah:
        t = [c + [0.049, 0, 0.036], c + [0.047, -0.030, 0.090], c + [0.0, -0.062, 0.135], c + [-0.047, -0.030, 0.090], c + [-0.049, 0, 0.036]]
        zu.append(_rohr(formen.kurve(t, 9), 0.0040, 4, 'buegel', False))
    m = np.array([wand_x(0.18) + WAND_DICK + 0.020, 0.186, 0.330])
    k = 14 if nah else 6
    w = np.linspace(0, 2 * np.pi, k, endpoint=False)
    zu.append(sk.wulst(m + np.stack([0 * w, np.sin(w) * 0.032, np.cos(w) * 0.054], 1), 0.0150, True, 'seil', ecken=6 if nah else 3))
    dazu('zubehoer', szene.verbinden(zu, 'zubehoer_l'), ['zubehoer'], 'lafette', 0.012, 16 if nah else 9, 0.7)
    # Rad (links); das rechte ist nach dem Backen sein Spiegelbild
    seg = 36 if nah else 28
    F = [(-0.0215, 0.2718), (0.0215, 0.2718), (0.0240, 0.3310), (0.0245, 0.3375), (0.0205, 0.3412), (-0.0205, 0.3412), (-0.0245, 0.3375), (-0.0240, 0.3310), (-0.0215, 0.2718)] if nah else \
        [(-0.0225, 0.272), (0.0225, 0.272), (0.0245, 0.342), (-0.0245, 0.342), (-0.0225, 0.272)]
    zu = [lathe(F, seg, 'x', (STURZ, 0, 0), 'felge')]
    # Naht des Profils schließen
    szene.anwenden(zu[0], 'WELD', merge_threshold=1e-5)
    for i in range(SPEICHEN):
        al = 2 * np.pi * (i + 0.5) / SPEICHEN
        e = np.array([0, np.sin(al), np.cos(al)])
        q = np.array([0, np.cos(al), -np.sin(al)])
        R = [0.040, 0.090, 0.275] if nah else [0.035, 0.275]
        m_ = 6 if nah else 3
        v = np.linspace(0, 2 * np.pi, m_, endpoint=False) + (np.pi / m_)
        K = [np.array([np.interp(r_, [0.04, 0.285], [0, STURZ]), 0, 0]) + e * r_ + np.outer(np.cos(v), [1, 0, 0]) * np.interp(r_, [0.04, 0.09, 0.28], [0.0155, 0.0138, 0.0116])
             + np.outer(np.sin(v), q) * np.interp(r_, [0.04, 0.09, 0.28], [0.0190, 0.0152, 0.0118]) for r_ in R]
        zu.append(formen.aussen_richten(formen.ringe('speiche', K)))
    N = [(-0.063, 0.017), (-0.063, 0.039), (-0.045, 0.043), (-0.032, 0.048), (-0.018, 0.0525), (0.018, 0.0525), (0.031, 0.049), (0.047, 0.040), (0.070, 0.0375), (0.071, 0.017)] if nah else [(-0.060, 0.041), (0, 0.052), (0.070, 0.036)]
    zu.append(lathe(N, 12 if nah else 6, 'x', name='nabe', deckel=not nah))
    ra = szene.verbinden(zu, 'rad_l')
    szene.setze_punkte(ra, szene.punkte(ra) + [SPUR, 0, RAD_R])
    dazu('rad', ra, ['rad_holz', 'rad_eisen'], 'rad_l', 0.009, 18 + 10 if nah else 16, 0.95)
    return LT


def _stuecke_rad(ob):
    """Felge außen/innen/seitlich, jede Speiche und die Nabe als eigene Stücke."""
    P, T = szene.punkte(ob) - [SPUR, 0, RAD_R], szene.dreiecke(ob)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    k = np.r_[T[:, [0, 1]], T[:, [1, 2]]]
    lab = connected_components(coo_matrix((np.ones(len(k)), (k[:, 0], k[:, 1])), (len(P),) * 2), directed=False)[1][T[:, 0]]
    C = P[T].mean(1)
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    felge = lab == lab[np.argmax(np.hypot(C[:, 1], C[:, 2]))]
    r = np.hypot(C[:, 1], C[:, 2])
    w = np.floor((np.arctan2(C[:, 1], C[:, 2]) / (2 * np.pi) % 1) * 4).astype(int)
    art = np.where(np.abs(n[:, 0]) > 0.75, np.where(n[:, 0] > 0, 0, 1), np.where(r > 0.31, 2, 3))
    return np.where(felge, 1000 + art * 10 + w, lab)


def stufe_leicht(nur=None):
    for nah in (True, False):
        if nur and ('nah' if nah else 'fern') not in nur:
            continue
        szene.leeren()
        T = leicht(nah)
        info = {}
        for n, (ob, fein, kn, weit, st, anteil) in T.items():
            szene.anwenden(ob, 'TRIANGULATE', min_vertices=4)
            if n == 'rad':
                s = _stuecke_rad(ob)
                s = np.unique(s, return_inverse=True)[1]
            else:
                s = None
            ob.data.set_sharp_from_angle(angle=np.radians(50))
            netz.abwickeln(ob, s, teile=st, gewicht=np.full(netz.anzahl_dreiecke(ob), anteil))
            ob.name = n
            info[n] = netz.anzahl_dreiecke(ob)
        netz.packen([t[0] for t in T.values()], 5 if nah else 2, 1024 if nah else 256)
        print('nah' if nah else 'fern', info, 'gesamt', sum(info.values()) + info['rad'], flush=True)
        szene.speichern(f'{LAGER}/g_{"nah" if nah else "fern"}.blend')


def _dazu(pfad):
    with bpy.data.libraries.load(pfad) as (a, b):
        b.objects = a.objects
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
    return {o.name: o for o in b.objects}


def stufe_backen(ueber=2, nur=None):
    for nah in (True, False):
        art = 'nah' if nah else 'fern'
        if nur and art not in nur:
            continue
        szene.leeren()
        L = _dazu(f'{LAGER}/g_{art}.blend')
        for o in L.values():
            o.name = 'l_' + o.name
        L = {o.name[2:]: o for o in L.values()}
        F = _dazu(f'{LAGER}/g_fein.blend')
        for o in (L['rad'], F['rad_holz'], F['rad_eisen']):
            szene.setze_punkte(o, szene.punkte(o) + WEITWEG)
        V = {n: t[1:4] for n, t in _vorlagen(nah).items()}
        P = [(o, [F[f] for f in V[n][0]], V[n][2] if nah else V[n][2] * 1.6) for n, o in L.items()]
        backen.backen(P, LAGER, f'g-{art}', groesse=1024 if nah else 256, ueber=ueber if nah else 4, strahlen_ao=20 if nah else 10, ao_weite=0.10, ao_in_farbe=0.40, hell=0.92, satt=1.08)


def _vorlagen(nah):
    """Zuordnung leicht → fein, ohne die Netze zu behalten."""
    vorher = set(bpy.data.objects)
    T = {n: (None, *t[1:]) for n, t in leicht(nah).items()}
    for o in set(bpy.data.objects) - vorher:
        bpy.data.objects.remove(o)
    return T


def knochen():
    a = np.array
    return [('wurzel', None, a([0, 0, 0.0]), a([0, 0, 0.1])), ('lafette', 'wurzel', a([0, 0, RAD_R]), a([0, 0.15, RAD_R])),
            ('rohr', 'lafette', a([0, ZAPFEN_Y, ROHR_Z - 0.004]), a([0, ZAPFEN_Y - 0.15, ROHR_Z - 0.004])), ('muendung', 'rohr', a(MUENDUNG), a(MUENDUNG) + [0, -0.05, 0]),
            ('deichsel', 'lafette', a([0, GRIFF[1], GRIFF[2]]), a([0, GRIFF[1] + 0.05, GRIFF[2]])),
            ('rad_l', 'wurzel', a([SPUR, 0, RAD_R]), a([SPUR + 0.05, 0, RAD_R])), ('rad_r', 'wurzel', a([-SPUR, 0, RAD_R]), a([-SPUR - 0.05, 0, RAD_R]))]


HEBEN = 16.0          # so viele Grad ist der Schwanz beim Schieben angehoben
TREFFER = 0.50
TAKT = 4.5
RUECKLAUF = 0.125


def rueckstoss_weg(t):
    """Wie weit das Geschütz nach dem Schuss zurückgerollt ist (t = Sekunden ab dem Schuss): Ruck, Stillstand, langsam in die Kuhle zurück."""
    from scipy.interpolate import PchipInterpolator
    w = PchipInterpolator([-1, 0, 0.034, 0.10, 0.20, 0.34, 0.60, 0.95, 1.35, 1.62, 1.85, 2.1, 9], [0, 0, 0.42, 0.80, 0.97, 1.0, 0.94, 0.60, 0.15, -0.045, 0.018, 0, 0])
    return RUECKLAUF * w(t)


def bewegungen(rig):
    nr = rig.nr
    umfang = 2 * np.pi * RAD_R
    st = bw.Bewegung(rig, 'stehen', 1.0)
    st.pose(0, lafette=(0, 0, 0), rohr=(0, 0, 0))
    st.pose(0.5, rohr=(0.03, 0, 0))      # unsichtbar klein: ganz ohne Regung wäre die Bewegung in der Datei leer
    ro = bw.Bewegung(rig, 'rollen', 2.0, weg=umfang, luft=True)      # luft: Räder drehen sich, der Schwanz ist angehoben (Hinweis für den Prüfer)
    ro.pose(0, lafette=(HEBEN, 0, 0))

    def rollen(ph, R, t):
        w = 2 * np.pi * ph
        R[nr['rad_l']] = R[nr['rad_r']] = bw.dreh(360 * ph)
        # Stöße vom unebenen Boden: das ganze Geschütz schaukelt leicht, der Schwanz federt in den Händen
        R[nr['lafette']] = bw.dreh(HEBEN + 0.45 * np.sin(3 * w + 0.4) + 0.25 * np.sin(5 * w), 0.35 * np.sin(2 * w), 0)
        R[nr['wurzel']] = bw.dreh(0, 0.25 * np.sin(w + 1), 0.55 * np.sin(2 * w + 0.7) + 0.3 * np.sin(3 * w))
        t[nr['wurzel']] = [0, 0, 0.0016 * (1 + np.sin(4 * w))]
    ro.zusatz.append(rollen)
    ru = bw.Bewegung(rig, 'rueckstoss', TAKT, schleife=False, treffer=TREFFER, luft=True)
    ru.pose(0, lafette=(0, 0, 0))
    fest = np.array([0, 0.95, 0.0])

    def stoss(ph, R, t):
        s = ph * TAKT - TREFFER
        d = float(rueckstoss_weg(s))
        auf = 1.7 * np.exp(-max(s, 0) / 0.13) * np.sin(min(max(s, 0) / 0.30, 1) * np.pi) * 1.6 if s > 0 else 0.0
        R[nr['wurzel']] = bw.dreh(-auf)
        t[nr['wurzel']] = fest - R[nr['wurzel']] @ fest + [0, d, 0]
        R[nr['rad_l']] = R[nr['rad_r']] = bw.dreh(-np.degrees(d / RAD_R)) @ bw.dreh(auf)
        # Bodenstück hüpft auf dem Richtkeil
        if s > 0:
            R[nr['rohr']] = bw.dreh(2.6 * np.exp(-s / 0.16) * abs(np.sin(s * 2 * np.pi / 0.36)))
            R[nr['lafette']] = bw.dreh(-0.25 * np.exp(-s / 0.25) * np.sin(s * 2 * np.pi / 0.16))
    ru.zusatz.append(stoss)
    return [st, ro, ru]


def stufe_figur():
    from lib import pruefer
    for nah in (False, True):
        art = 'nah' if nah else 'fern'
        szene.leeren()
        V = _vorlagen(nah)
        L = _dazu(f'{LAGER}/g_{art}.blend')
        bi = {k: f'{LAGER}/g-{art}-{k}.png' for k in ('farbe', 'normal', 'orm')}
        m = ausgabe.material_mit_bildern(f'kanone-{art}', bi, doppelseitig=False)
        r = szene.kopie(L['rad'], 'rad_r')
        szene.setze_punkte(r, szene.punkte(r) * [-1, 1, 1])
        r.data.flip_normals()
        L['rad_r'] = r
        sk_ = skelett.bauen(knochen())
        for n, o in L.items():
            o.data.materials.clear()
            o.data.materials.append(m)
            skelett.starr(o, sk_, {'rad': 'rad_l', 'rad_r': 'rad_r'}.get(n) or V[n][2])
        rig = bw.Rig(sk_)
        B = bewegungen(rig)
        obs = list(L.values())
        id_ = 'kanone' if nah else 'kanone-fern'
        akt = [b.backen() for b in B] if nah else None
        ausgabe.glb(f'{ZIEL}/{id_}.glb', obs, sk_, akt)
        if nah:
            um = lambda p: [round(float(p[0]), 4), round(float(p[2]), 4), round(float(-p[1]), 4)]  # noqa: E731
            hb = bw.dreh(HEBEN)
            ax = np.array([0, 0, RAD_R])
            gr = [ax + hb @ (np.array([s * GRIFF[0], GRIFF[1], GRIFF[2]]) - ax) for s in (1, -1)]
            ausgabe.meta(f'{ZIEL}/kanone.json', 'kanone', B, hoehe=0.70, massstab=0.5, muendung=um(MUENDUNG), zuendloch=um((0, 0.205, ROHR_Z + 0.062)), anker=['muendung', 'deichsel'],
                         griffe=dict(stehen=[um((s * GRIFF[0], GRIFF[1], GRIFF[2])) for s in (1, -1)], rollen=[um(p) for p in gr]), radhalbmesser=RAD_R)
    pruefer.pruefe(f'{ZIEL}/kanone.glb')
    pruefer.pruefe(f'{ZIEL}/kanone-fern.glb')


if __name__ == '__main__':
    was = sys.argv[1:] or ['fein', 'leicht', 'backen', 'figur']
    os.makedirs(LAGER, exist_ok=True)
    if 'fein' in was:
        szene.leeren()
        alle()
        szene.speichern(f'{LAGER}/g_fein.blend')
    nur = next((w[4:].split('+') for w in was if w.startswith('nur=')), None)      # nur=fern: nur diese Fassung neu
    if 'leicht' in was:
        stufe_leicht(nur)
    if 'backen' in was:
        stufe_backen(1 if 'probe' in was else 2, nur)
    if 'figur' in was:
        stufe_figur()
