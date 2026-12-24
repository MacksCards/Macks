"""Schwerer Reiter um 1640: Sturmhaube mit Augenschirm, Naseneisen, Wangenklappen und Nackenschirm aus Folgen, zwei Federn, Ringkragen,
heller Lederkoller mit Borten, Leibbinde und Federn in der Besitzerfarbe, hohe Stulpenstiefel mit Sporen, Säbel. Gebaut von schuetzen.py.
Er sitzt auf dem Pferd: gleicher Ursprung, gleiche Bewegungsnamen und -längen wie pferd.glb (siehe reiter_bewegungen.py)."""
from schuetzen_kleider import *
from schuetzen_kleider import seil
import alltag_kleider as kl
from scipy.ndimage import gaussian_filter1d, maximum_filter
import teile as T

KZ = 'r'
FARBE = dict(koller='#c09a5e', borte=(0.50, 0.42, 0.40), hose='#4b3a2b', stiefel='#33211a', handschuh='#8a6238', stahl='#8d887f', riemen='#4a2d1a')
HELM_R = formen.drehung('x', -3)
KX, KY = 0.0600, 0.0725


def _helm_c():
    return K.kopfmass()[0]([0, -0.022, 0.9585])


def unterm_hut():
    tab = ([-0.040, -0.012, 0.0, 0.020, 0.045, 0.070], [1.12, 0.98, 0.92, 0.88, 0.76, 0.50])
    return HELM_R, _helm_c(), lambda z, y: np.where(z > tab[0][0], np.interp(z, *tab), 9.0), 0.070


def _auf(*obs):
    c = _helm_c()
    for o in obs:
        szene.setze_punkte(o, szene.punkte(o) * K.KOPF @ HELM_R.T + c)


def _richt(o, soll):
    """Offene Fläche so drehen, dass sie nach „soll“ zeigt."""
    if (szene.normalen(o) @ np.asarray(soll, float)).mean() < 0:
        o.data.flip_normals()
    return o


def _blech(G, zeilen, spalten, soll, name, rand=0.0030, d=0.0022):
    """Getriebenes Blech aus einem Punktgitter: feines Netz mit umgebördelter Kante und leichte Form mit umgelegtem Rand."""
    G = np.asarray(G, float)
    m, n = G.shape[:2]
    o = _richt(formen.ringe(name, G, um=False), soll)
    N = szene.normalen(o).reshape(m, n, 3)
    X, Y = G[np.ix_(zeilen, spalten)], N[np.ix_(zeilen, spalten)]
    a, b = len(zeilen), len(spalten)
    Q = [X.reshape(-1, 3)]
    F = [[i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j] for i in range(a - 1) for j in range(b - 1)]
    w = [j for j in range(b)] + [i * b + b - 1 for i in range(1, a)] + [(a - 1) * b + j for j in range(b - 2, -1, -1)] + [i * b for i in range(a - 2, 0, -1)]
    Q.append(X.reshape(-1, 3)[w] - Y.reshape(-1, 3)[w] * 0.0036)
    k = a * b
    F += [[w[(j + 1) % len(w)], w[j], k + j, k + (j + 1) % len(w)] for j in range(len(w))]
    form = szene.netz(name, np.concatenate(Q), F)
    if (szene.normalen(form)[:k] * Y.reshape(-1, 3)).sum() < 0:
        form.data.flip_normals()
    fein(o, 1)
    rd = rand_abstand(o)
    P = szene.punkte(o)
    sk.verschieben(o, 0.0004 * sk.rauschen(P, 42, 2, 5) + 0.0016 * sk.weich(rd, rand + 0.0010, rand - 0.0008) - 0.0007 * np.exp(-((rd - rand - 0.0032) / 0.0008) ** 2))
    szene.merkmal(o, 'tonung', np.ones((len(P), 3)) * (1 - 0.30 * np.exp(-((rd - rand - 0.0026) / 0.0026) ** 2))[:, None])
    sk.dicke(o, d, nach_aussen=-1)
    return o, form


def helm():
    n = 240
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)          # 0 = vorn, π/2 = seine linke Seite
    prof = formen.kurve([(1.045, -0.0150, 0), (1.035, 0.000, 0), (1.010, 0.020, 0), (0.93, 0.0420, 0), (0.78, 0.0620, 0), (0.56, 0.0765, 0), (0.30, 0.0850, 0), (0.10, 0.0880, 0), (0.05, 0.0885, 0)], 90)
    rippe = lambda a, h: 1 + 0.020 * np.abs(np.cos(3 * w)) ** 9 * sk.weich(h, 0.006, 0.026) * sk.weich(a, 0.10, 0.34)  # noqa: E731      sechs Grate laufen zum Scheitel
    ringe = [np.stack([KX * a * rippe(a, h) * np.sin(w), -KY * a * rippe(a, h) * np.cos(w), np.full(n, h)], 1) for a, h, _ in prof]
    ringe = [ringe[0] * [0.955, 0.955, 1], *ringe]
    o = formen.aussen_richten(formen.ringe('haube', ringe, False, True))
    Pf = szene.punkte(o)[:len(ringe) * n].reshape(len(ringe), n, 3)
    st12, st18 = np.linspace(0, n, 12, endpoint=False).astype(int), np.linspace(0, n, 18, endpoint=False).astype(int)
    st24 = np.linspace(0, n, 24, endpoint=False).astype(int)                # trifft jeden Grat genau
    fo = [ringnetz([Pf[z_][s_] for z_, s_ in ((1, st24), (16, st24), (32, st24), (46, st24), (60, st12), (76, st12))] + [Pf[90][np.linspace(0, n, 6, endpoint=False).astype(int)]], (False, True), 'haube')]
    fernh = ringnetz([Pf[z_][st12[::2] if z_ > 60 else st12] for z_ in (1, 34, 66)] + [Pf[90][np.linspace(0, n, 3, endpoint=False).astype(int)]], (False, True), 'haube')
    fein(o, 1)
    P = szene.punkte(o)
    ringfuge = np.exp(-((P[:, 2] - 0.0085) / 0.0010) ** 2)
    sk.verschieben(o, 0.0005 * sk.rauschen(P, 40, 2, 5) - 0.0011 * sk.maske_kugel(P, (0.046, -0.036, 0.050), 0.016) - 0.0010 * ringfuge)
    szene.merkmal(o, 'tonung', np.ones((len(P), 3)) * (1 - 0.35 * ringfuge)[:, None])
    # Knauf auf dem Scheitel
    kn = dreh_z([(0.0860, 0.0100), (0.0885, 0.0095), (0.0900, 0.0050), (0.0930, 0.0046), (0.0965, 0.0072), (0.1000, 0.0074), (0.1035, 0.0050), (0.1060, 0.0016)], 28, name='knauf')
    fo.append(dreh_z([(0.0870, 0.0092), (0.0915, 0.0046), (0.0985, 0.0078), (0.1060, 0.0012)], 6, name='knauf', deckel=False))
    stahl_, dunkel = [o, kn], []
    # Augenschirm
    u, v = np.linspace(-1, 1, 61), np.linspace(0, 1, 26)
    wi = u * np.radians(74)
    lang = 0.049 * (1 - np.abs(u) ** 2.6) ** 0.75 + 0.003
    G = []
    for q in v:
        r = q * lang
        G.append(np.stack([(KX * 1.035 + r * 0.86) * np.sin(wi), -(KY * 1.035 + r) * np.cos(wi) , 0.0015 - 0.24 * r - 0.0030 * np.sin(np.pi * q) + 0.0 * wi], 1))
    a, f_ = _blech(G, (0, 13, 25), (0, 7, 15, 23, 30, 37, 45, 53, 60), (0, -0.2, 1), 'schirm')
    stahl_.append(a)
    fo.append(f_)
    fernf = [fernh, raster(formen.ringe('schirm', np.array(G), um=False), 61, (0, 25), (0, 15, 30, 45, 60), name='schirm', offen=True)]
    # Nackenschirm: vier Folgen, jede liegt unter der vorigen
    wi = np.radians(np.linspace(98, 262, 81))
    lamen = []
    for i, (z0, z1, r0, r1) in enumerate(((0.0040, -0.0165, 0.0050, 0.0080), (-0.0125, -0.0300, 0.0060, 0.0115), (-0.0260, -0.0430, 0.0095, 0.0175), (-0.0390, -0.0640, 0.0150, 0.0330))):
        G = []
        for q in np.linspace(0, 1, 16):
            seite = np.abs(np.linspace(-1, 1, 81)) ** 4
            r = (r0 + (r1 - r0) * q ** 1.3) * (1 - 0.30 * seite) + 0.0012 * np.sin(np.pi * q)
            z = z0 + (z1 - z0) * q + 0.006 * seite * q * (i + 1) / 2
            G.append(np.stack([(KX * 1.035 + r) * np.sin(wi), -(KY * 1.035 + r) * np.cos(wi), z * np.ones(81)], 1))
        a, f_ = _blech(G, (0, 15), (0, 13, 27, 40, 53, 67, 80), (0, 1, 0.1), 'folge', 0.0020)
        stahl_.append(a)
        fo.append(f_)
        lamen.append(G)
        for q in (0.10, 0.30, 0.70, 0.90):       # Niete der Folgen
            j = int(q * 80)
            p = np.array(G[4][j])
            nn = np.array([np.sin(wi[j]), -np.cos(wi[j]), 0.1])
            dunkel.append(knopf(p + nn * 0.0008, nn, 0.0022, 0.0016, 'niet'))
    G = np.array([lamen[0][0], lamen[2][8], lamen[3][15]])
    fernf.append(_richt(formen.ringe('nacken', G[:, np.linspace(0, 80, 5).astype(int)], um=False), (0, 1, 0.1)))
    # Wangenklappen: am Haubenrand eingehängt, unten rund auslaufend, an der Backe entlang
    kopf_ = holen('koerper')
    haut = kopf_['koerper']
    haut.modifiers.clear()
    szene.setze_punkte(haut, (szene.punkte(haut) - _helm_c()) @ HELM_R / K.KOPF)
    le, wf = [], []
    for x in (1, -1):
        G = []
        for q in np.linspace(0, 1, 34):
            breit = 0.0215 * np.sqrt(max(1 - (max(q - 0.55, 0) / 0.46) ** 2, 0.02)) * (1 - 0.10 * q)
            m = np.array([x * (0.0655 - 0.0150 * q ** 1.6), -0.0080 - 0.0150 * q, 0.0010 - 0.0640 * q])
            b = np.linspace(-1, 1, 25)
            G.append(np.stack([m[0] - x * 0.0065 * b ** 2, m[1] + b * breit, np.full(25, m[2])], 1))
        G = np.array(G)
        h = _richt(formen.ringe('klappe', G, um=False), (x, 0, 0))
        sk.anlegen(h, haut, 0.0060)
        sk.glaetten(h, 6, 0.5)
        G = szene.punkte(h).reshape(34, 25, 3)
        a, f_ = _blech(G, (0, 12, 22, 29, 33), (0, 8, 16, 24), (x, 0, 0), 'klappe')
        stahl_.append(a)
        wf.append(f_)
        fernf.append(_richt(formen.ringe('klappe', G[np.ix_((0, 20, 33), (0, 12, 24))], um=False), (x, 0, 0)))
        for i in (4, 12, 20, 27):
            p = G[i, 12]
            dunkel.append(knopf(p + [x * 0.0008, 0, 0], (x, 0, 0), 0.0026, 0.0018, 'niet'))
        # Kinnriemen
        A = G[31, 12]
        L = formen.kurve([A, A * [0.86, 1, 1] + [0, -0.010, -0.013], [x * 0.020, A[1] - 0.030, A[2] - 0.026], [0, A[1] - 0.036, A[2] - 0.029]], 24)
        from mathutils.bvhtree import BVHTree
        baum = BVHTree.FromPolygons(szene.punkte(haut).tolist(), szene.dreiecke(haut).tolist())
        NN = []
        for i in range(24):
            q_, n_ = baum.find_nearest(L[i])[:2]
            NN.append(np.array(n_))
            if i > 3:
                L[i] = np.array(q_) + np.array(n_) * 0.0056
        L = gaussian_filter1d(L, 1.5, axis=0, mode='nearest')
        NN = gaussian_filter1d(np.array(NN), 3, axis=0, mode='nearest')
        le.append(riemen(L, NN, 0.0085, 0.0024, 'kinnriemen', 0.2, 7))
        wf.append(_richt(raster(riemen(L + NN * 0.0006, NN, 0.0090, 0.0024, 'kinnriemen', 0.2, 7), 14, (0, 8, 16, 23), (0, 6), name='kinnriemen', offen=True), NN.mean(0)))
    szene.loeschen(haut)
    # Naseneisen: Stange durch den Schirm, unten blattförmig, oben Flügelschraube
    yn = -(KY + 0.0305)
    stange = [(0.0310, 0.0030, 0.0018, 0.004), (0.0300, 0.0036, 0.0022, 0.003), (0.0050, 0.0034, 0.0022, 0.0), (-0.0200, 0.0036, 0.0022, 0.0), (-0.0330, 0.0062, 0.0022, 0.0004), (-0.0410, 0.0078, 0.0020, 0.0008), (-0.0480, 0.0050, 0.0018, 0.0012), (-0.0510, 0.0010, 0.0010, 0.0014)]
    sp = formen.kurve(np.array([(z, b, d) for z, b, d, _ in stange]), 60)
    na = formen.aussen_richten(formen.ringe('naseneisen', [formen.ring((0, yn + 0.010 * max(z, 0) / 0.03, z), max(b, 0.0006), max(d, 0.0006), 20, (0, 0, 1), (0, -1, 0), 3.0) for z, b, d in sp], True, True))
    stahl_.append(na)
    fo.append(formen.aussen_richten(formen.ringe('naseneisen', [formen.ring((0, yn + 0.010 * max(z, 0) / 0.03, z), b, d, 4, (0, 0, 1), (0, -1, 0)) for z, b, d in ((0.0310, 0.0042, 0.0030), (-0.0230, 0.0048, 0.0032), (-0.0400, 0.0098, 0.0030), (-0.0510, 0.0016, 0.0016))], True, True)))
    schr = formen.kurve(np.array([(-0.0095, yn - 0.004, 0.0080), (-0.004, yn - 0.005, 0.0050), (0.004, yn - 0.005, 0.0050), (0.0095, yn - 0.004, 0.0080)]), 20)
    dunkel.append(sk.wulst(schr, 0.0018, False, 'schraube', 1, None, 8))
    # Federhülse hinten links
    p0, ri = np.array([0.020, KY * 1.00, 0.0060]), np.array([0.05, 0.30, 1.0])
    ri /= np.linalg.norm(ri)
    hu = formen.aussen_richten(formen.ringe('huelse', [formen.ring(p0 + ri * z, r, r * 0.8, 24, ri) for z, r in ((0, 0.0052), (0.003, 0.0060), (0.022, 0.0062), (0.024, 0.0075), (0.0255, 0.0060))], True, True))
    dunkel.append(hu)
    fo.append(formen.aussen_richten(formen.ringe('huelse', [formen.ring(p0 + ri * z, r, r * 0.85, 5, ri) for z, r in ((-0.002, 0.0066), (0.0262, 0.0082))], False, True)))
    st = material.stahl(FARBE['stahl'], 'haubenstahl', rost=0.30)
    ms = material.messing('#b48d4c', 'haubenniete')
    for q in stahl_:
        material.zuweisen(q, st)
    for q in dunkel:
        material.zuweisen(q, ms)
    kl_ = material.leder('#3a2013', 'kinnleder', schmutz=0.15)
    for q in le:
        material.zuweisen(q, kl_)
    s_, d_, l_ = zusammen('haube', *stahl_), zusammen('niete', *dunkel), zusammen('kinnriemen', *le)
    form, fern = zusammen('helm', *fo, *wf), zusammen('helm_fern', *fernf)
    _auf(s_, d_, l_, form, fern)
    sichern('r_helm_form', form, fern)
    sichern('r_helm', s_, d_, l_, ansatz=(p0 + ri * 0.024) * K.KOPF @ HELM_R.T + _helm_c())


def feder():
    """Zwei kurze Straußenfedern aus der Hülse, nach hinten überhängend."""
    fu = np.zeros(3)
    kiele = [[(0, 0, 0), (0.003, 0.014, 0.040), (0.002, 0.044, 0.066), (-0.004, 0.082, 0.062), (-0.010, 0.112, 0.034), (-0.014, 0.124, 0.002)],
             [(0, 0, 0), (0.014, 0.010, 0.030), (0.028, 0.034, 0.046), (0.038, 0.064, 0.038), (0.044, 0.086, 0.010)]]
    o, form = straussenfedern(kiele, fu, 11, 5200, 1.05)
    L = formen.kurve(np.array(kiele[0]), 60)
    ks = []
    for a, b, h in ((2, 0.010, 0.008), (16, 0.028, 0.014), (30, 0.040, 0.018), (45, 0.040, 0.018), (58, 0.018, 0.010)):
        p, x = L[a] - [-0.008, 0, 0.006], np.array([1.0, 0, 0])
        t = L[min(a + 1, 59)] - L[a - 1]
        ob_ = np.cross(x, t / np.linalg.norm(t))
        ob_ *= np.sign(ob_[2] + 1e-6)
        ks.append([p + x * b, p + x * b * 0.45 + ob_ * h, p - x * b * 0.45 + ob_ * h, p - x * b, p - ob_ * h * 0.8])
    fern = formen.aussen_richten(formen.ringe('feder', np.array(ks), True, True))
    c = zahlen('r_helm')['ansatz']
    for q in (o, form, fern):
        szene.setze_punkte(q, szene.punkte(q) + c)
    material.zuweisen(o, material.haar('#ffffff', 'federn', relief=0.45))
    form.name, fern.name, o.name = 'feder', 'feder_fern', 'feder'
    sichern('r_feder_form', form, fern)
    sichern('r_feder', o)


def koller():
    """Koller aus dickem hellem Leder: Haken vorn, breite Borten an Vorderkante und Ärmeln."""
    o = holen('s_koller')['koller']
    g = g_()
    P, N = szene.punkte(o), szene.normalen(o)
    vorn = (P[:, 1] < -0.02) * sk.weich(-N[:, 1], 0.1, 0.4) * (np.abs(P[:, 0]) < 0.10)
    h = 0.0018 * sk.maske_band(P[:, 0], -0.004, 0.030, 0.0012) * vorn                                   # Vorderkante liegt über
    bo = vorn * np.maximum(sk.maske_band(P[:, 0], 0.0005, 0.0130, 0.0008), sk.maske_band(P[:, 0], -0.0190, -0.0065, 0.0008))
    for s, x in (('l', 1), ('r', -1)):                 # vier Borten den Ärmel entlang
        S, E, H = g[f'{s}-shoulder'], g[f'{s}-elbow'], g[f'{s}-hand']
        m = P[:, 0] * x > 0.125
        for v in ((0.02, -0.030, 0.012), (0.026, 0.030, 0.012), (0.034, -0.012, 0.024)):
            L = formen.kurve([S + np.array([x * v[0], v[1], v[2]]), E + np.array([x * (v[0] + 0.012), v[1], v[2]]), H + np.array([x * v[0], v[1], v[2]])], 80)
            L, _ = linie_auf(o, L, 80)
            d, _ = sk.linie_abstand(P, L)
            bo = np.maximum(bo, m * sk.weich(np.abs(d), 0.0050, 0.0040))
    web = 0.75 + 0.25 * np.sin(P[:, 2] * 1500) * np.sin((P[:, 0] + P[:, 1]) * 1500)
    sk.verschieben(o, h + 0.0011 * bo * web)
    F = np.ones((len(P), 3)) * (0.95 + 0.10 * sk.rauschen(P, 8, 2, 3))[:, None]
    szene.merkmal(o, 'tonung', F * (1 - bo[:, None]) + bo[:, None] * np.array(FARBE['borte']) * (0.8 + 0.4 * web)[:, None])
    le = material.leder(FARBE['koller'], 'elchleder', schmutz=0.30, glanz=0.30)
    material.zuweisen(o, le)
    roh = holen('s_koller_roh')['koller']
    kn = []
    for z in np.linspace(0.630, 0.800, 9):
        for x in (0.0165, -0.0225):
            p, nn = strahl_punkt(roh, [x, -0.4, z], [0, 1.0, 0])
            kn.append(knopf(p + nn * (0.0040 if x > 0 else 0.0024), nn, 0.0042, 0.0030))
    kn = zusammen('haken', *kn)
    material.zuweisen(kn, material.messing('#a98a50', 'kollerhaken'))
    szene.loeschen(roh)
    sichern('r_koller', o, kn)
    sc = holen('s_schoesse')['schoesse']
    P = szene.punkte(sc)
    rd = rand_abstand(sc) if len(sk.randschleifen(sc)) else None
    if rd is not None:
        bo = sk.maske_band(rd, 0.004, 0.0135, 0.0008)
        szene.merkmal(sc, 'tonung', np.ones((len(P), 3)) * (1 - bo[:, None]) + bo[:, None] * np.array(FARBE['borte']))
    material.zuweisen(sc, material.leder(FARBE['koller'], 'elchleder', schmutz=0.30, glanz=0.30))
    sichern('r_schoesse', sc)


def kragen():
    """Ringkragen aus Stahl über den Schultern, darüber der kleine weiße Hemdkragen."""
    roh = holen('s_koller_roh')['koller']
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    n, m = 200, 34
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)          # 0 = vorn
    M = np.array([0, -0.004, 0.0])
    ri = np.stack([np.sin(w), -np.cos(w), 0 * w], 1)
    vo = np.clip(np.cos(w), 0, 1)
    hi = np.clip(-np.cos(w), 0, 1)
    zh = 0.866 - 0.010 * vo ** 1.5 + 0.004 * hi
    r0 = 0.2 - strahl(ko, M + ri * 0.2 + np.c_[0 * w, 0 * w, zh], -ri, 0.2)
    r0 = gaussian_filter1d(np.where(np.isnan(r0), 0.055, r0), 7, mode='wrap') + 0.0075
    B = 0.050 + 0.020 * vo ** 1.6 + 0.004 * hi
    tief = 0.018 + 0.052 * vo ** 1.4 + 0.026 * hi ** 1.4
    G = []
    for q in np.linspace(0, 1, m):
        z = zh - 0.004 - tief * sk.weich(q, 0.12, 1.0) * (0.35 + 0.65 * q) + 0.004 * (1 - q) ** 6
        p = M + ri * (r0 + B * q ** 1.15)[:, None]
        p[:, 2] = z
        G.append(p)
    o = formen.aussen_richten(formen.ringe('ringkragen', np.array(G)))
    if szene.normalen(o)[:, 2].mean() < 0:
        o.data.flip_normals()
    for _ in range(3):
        sk.anlegen(o, roh, 0.0046)
        sk.glaetten(o, 3, 0.5)
    sk.anlegen(o, roh, 0.0042)
    # vorn läuft er in einer stumpfen Spitze aus
    s16 = np.linspace(0, n, 18, endpoint=False).astype(int)
    P = szene.punkte(o)
    X = P.reshape(m, n, 3)
    N = szene.normalen(o).reshape(m, n, 3)
    fr = np.concatenate([X[[0, 12, 23, 33]], (X - N * 0.0045)[33:]], 0)
    form = _richt(formen.ringe('ringkragen', fr[:, s16]), (0, 0, 1))
    fein(o, 1)
    P = szene.punkte(o)
    rd = rand_abstand(o)
    aussen = np.hypot(P[:, 0], P[:, 1] + 0.004) > 0.075
    h = 0.0005 * sk.rauschen(P, 36, 2, 9) + aussen * (0.0020 * sk.weich(rd, 0.0042, 0.0022) - 0.0009 * np.exp(-((rd - 0.0075) / 0.0009) ** 2) - 0.0009 * np.exp(-((rd - 0.0102) / 0.0009) ** 2))
    sk.verschieben(o, h)
    szene.merkmal(o, 'tonung', np.ones((len(P), 3)) * (1 - 0.34 * aussen * np.exp(-((rd - 0.0085) / 0.0034) ** 2))[:, None])
    sk.dicke(o, 0.0022, nach_aussen=-1)
    material.zuweisen(o, material.stahl(FARBE['stahl'], 'kragenstahl', rost=0.28))
    nie = []
    for i in range(0, n, 10):
        p, nn = X[30, i], N[30, i]
        nie.append(knopf(p + nn * 0.0012, nn, 0.0026, 0.0018, 'niet'))
    nie = zusammen('kragenniete', *nie)
    material.zuweisen(nie, material.messing('#b48d4c', 'kragenniete'))
    # Hemdkragen: umgelegtes weißes Band
    rh = r0 - 0.0045
    pr = formen.kurve([(-0.001, -0.014, 0), (0.000, 0.004, 0), (0.0020, 0.0115, 0), (0.0068, 0.0130, 0), (0.0118, 0.0080, 0), (0.0165, 0.0010, 0), (0.0200, -0.0045, 0)], 24)
    G = []
    for i, (a, b, _) in enumerate(pr):
        q = i / 23
        p = M + ri * (rh + a * (1 + 0.10 * np.sin(5 * w) * q))[:, None]
        p[:, 2] = zh + b + 0.0014 * np.sin(7 * w + 1) * q ** 2
        spalt = np.exp(-(np.angle(np.exp(1j * w)) / 0.16) ** 2)            # vorn offen
        p[:, 2] -= 0.006 * spalt * q
        G.append(p)
    hk = formen.aussen_richten(formen.ringe('hemdkragen', np.array(G)))
    f2 = _richt(raster(hk, n, (2, 11, 16, 23), s16, name='hemdkragen'), (0, 0, 1))
    fein(hk, 1)
    P = szene.punkte(hk)
    sk.verschieben(hk, sk.knitter(P, 26, 0.0010, 8) + saumkante(rand_abstand(hk), 0.0030, 0.0008, 0.0004))
    sk.dicke(hk, 0.0014)
    material.zuweisen(hk, material.leinen('#d8d0be', 'hemdkragen', schmutz=0.18, muster=0.6))
    sichern('r_kragen_form', zusammen('kragen', form, f2))
    sichern('r_kragen', o, nie, hk)


def bandelier():
    """Breiter Riemen von der linken Schulter zur rechten Hüfte (für den Karabiner), mit Messingschnalle."""
    L = holen('m_bandelier')
    o = L['bandelier']
    material.zuweisen(o, material.leder(FARBE['riemen'], 'riemenleder', schmutz=0.2))
    sichern('r_bandelier', o, L['nieten'])


def binde():
    leibbinde('r', [rumpf(), holen('s_schoesse')['schoesse'], holen('m_bandelier')['bandelier']], 0.604, -1.25, 0.060, ((0.165, 0.058, -0.012, -0.25), (0.130, 0.050, 0.026, 0.30)))


def hose():
    kl.hose_schmaler('s_hose_roh', 'r_hose_roh', 0.16, 0.50, 0.250)
    kl.hose_schmaler('s_hose', 'r_hose', 0.16, 0.50, 0.250)
    kl.umfaerben('r_hose', 'r_hose', {'hose': material.wolle(FARBE['hose'], 'reithose', schmutz=0.35)})
    # Unter den Schößen bleibt die Hose überall innen
    sc = holen('r_schoesse')['schoesse']
    for n in ('r_hose', 'r_hose_roh'):
        L = holen(n)
        for o in L.values():
            P = szene.punkte(o)
            i = np.where(P[:, 2] > 0.44)[0]
            m = np.array([0, -0.010, 0])
            v = (P[i] - m) * [1, 1, 0]
            r = np.linalg.norm(v, axis=1)
            v /= np.maximum(r, 1e-6)[:, None]
            d = strahl(sc, P[i] * [0, 0, 1] + m + v * 0.4, -v, 0.4)
            innen = np.where(np.isnan(d), 9.0, 0.4 - d - 0.010)
            P[i] -= v * np.maximum(r - innen, 0)[:, None]
            szene.setze_punkte(o, P)
        sichern(n, *L.values())


def stiefel():
    """Hohe Reitstiefel: Schaft bis unters Knie, weit ausgestellte Becherstulpe, Sporenleder und Sporen."""
    g = g_()
    kl.stiefel(KZ, FARBE['stiefel'], 0.222, 0.9)
    L = holen('r_stiefel')
    le = L['stiefel_l'].data.materials[0]
    innen = material.leder('#6d4a2c', 'stulpeninnen', schmutz=0.3, glanz=0.2)
    alle, form, sf, spo, fernf = [], [], [], [], []
    for s, x in (('l', 1), ('r', -1)):
        szene.loeschen(L.pop(f'stulpe_{s}'))
        o = L[f'stiefel_{s}']
        kn, kne = g[f'{s}-ankle'], g[f'{s}-knee']
        u = (kne - kn) / np.linalg.norm(kne - kn)
        a = (g[f'{s}-toe-2-4'] - kn) * [1, 1, 0]
        a /= np.linalg.norm(a)
        q = np.array([-a[1], a[0], 0])
        M = kn + u * ((0.214 - kn[2]) / u[2])
        N1 = 120
        wi = np.linspace(0, 2 * np.pi, N1, endpoint=False)
        e1 = a - u * (a @ u)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        ri = np.outer(np.cos(wi), e1) + np.outer(np.sin(wi), e2)
        d = strahl(o, M + u * 0.004 + ri * 0.12, -ri, 0.12)
        r0 = gaussian_filter1d(np.where(np.isnan(d), 0.05, 0.12 - d), 5, mode='wrap')
        # von außen nach innen: Ansatz, Becher weitet sich, gerollter Rand, innen wieder hinab
        pr = formen.kurve([(-0.012, -0.002, 0), (0.002, 0.0030, 0), (0.020, 0.0090, 0), (0.040, 0.0190, 0), (0.058, 0.0290, 0), (0.0630, 0.0325, 0), (0.0640, 0.0300, 0), (0.0560, 0.0245, 0), (0.040, 0.0140, 0), (0.024, 0.0060, 0)], 54)
        ks = []
        for i, (hh, dr, _) in enumerate(pr):
            v = sk.weich(hh, 0.0, 0.06)
            r_ = r0 * (1 - 0.10 * v) + dr + v * (0.0035 * np.sin(3 * wi + 1 + x) + 0.0024 * np.sin(5 * wi + 2))
            hoch = (0.016 * np.cos(wi) - 0.006) * v                      # vorn höher, in der Kniekehle ausgeschnitten
            ks.append(M + u * (hh + hoch)[:, None] + ri * r_[:, None])
        stu = formen.ringe(f'stulpe_{s}', np.array(ks))
        sp = np.linspace(0, N1, 14, endpoint=False).astype(int)
        form.append(raster(stu, N1, (3, 14, 24, 31, 40, 52), sp, name='stulpe'))
        fein(stu, 1)
        P = szene.punkte(stu)
        sk.verschieben(stu, 0.0011 * sk.rauschen(P, 22, 3, 7) + sk.knitter(P, 13, 0.0016, 3) + 0.0007 * np.exp(-(((P - M) @ u - 0.052) / 0.0012) ** 2))
        sk.dicke(stu, 0.0020)
        material.zuweisen(stu, le)
        # Sporenleder: Schmetterling über dem Spann, Riemen um die Ferse
        teile_ = []
        vo = a + [0, 0, 0.62]
        vo /= np.linalg.norm(vo)
        qu = np.cross(vo, q)
        qu *= np.sign(qu[2])                                               # quer zum Riemen
        A0 = kn + a * 0.006 + [0, 0, 0.004]
        tt, uu = np.radians(np.linspace(-108, 108, 73)), np.linspace(-1, 1, 15)
        halb = 0.0058 + 0.0085 * np.exp(-(tt / 0.55) ** 4)                 # über dem Spann breit, zur Ferse schmal
        ri_ = np.outer(np.cos(tt), vo) + np.outer(np.sin(tt), q)
        an = A0 + (uu[None] * halb[:, None])[..., None] * qu + ri_[:, None] * 0.09
        dd = strahl(o, an.reshape(-1, 3), -np.repeat(ri_, 15, 0), 0.09).reshape(73, 15)
        ra = 0.09 - np.where(np.isnan(dd), 0.05, dd)
        ra = gaussian_filter1d(gaussian_filter1d(maximum_filter(ra, (9, 7), mode='nearest'), 4, axis=0, mode='nearest'), 3, axis=1, mode='nearest')      # Leder überspannt die Falten
        Pl = A0 + (uu[None] * halb[:, None])[..., None] * qu + ri_[:, None] * (ra + 0.0026)[..., None]
        nr = np.arange(73 * 15).reshape(73, 15)
        sl = szene.netz('sporenleder', Pl.reshape(-1, 3), np.stack([nr[:-1, :-1], nr[1:, :-1], nr[1:, 1:], nr[:-1, 1:]], -1).reshape(-1, 4))
        if np.cross(Pl[37, 7] - Pl[36, 7], Pl[36, 8] - Pl[36, 7]) @ vo < 0:
            sl.data.flip_normals()
        sk.dicke(sl, 0.0024)
        teile_.append(sl)
        for t in teile_:
            material.zuweisen(t, le)
        alle += [zusammen(f'stiefel_{s}', o, *teile_), L[f'sohle_{s}'], stu]
        # Sporn: Bügel um die Ferse, Hals, Rad
        zs = kn[2] - 0.004
        O_ = np.array([kn[0], kn[1], zs])
        bw_ = np.radians(np.linspace(-112, 112, 41))
        L_ = []
        for t in bw_:
            r_ = -a * np.cos(t) + q * np.sin(t)
            hit = strahl(o, (O_ + r_ * 0.12)[None], -r_[None], 0.12)[0]
            L_.append(O_ + r_ * ((0.12 - hit if np.isfinite(hit) else 0.030) + 0.0030) + [0, 0, 0.006 * (1 - np.cos(t))])
        L_ = gaussian_filter1d(np.array(L_), 2, axis=0, mode='nearest')
        bue = sk.wulst(L_, 0.0028, False, 'buegel', 0.7, None, 10)
        h0 = L_[20]
        hals = formen.kurve(np.array([h0, h0 - a * 0.010 + [0, 0, 0.002], h0 - a * 0.022 + [0, 0, -0.002]]), 20)
        ha = sk.wulst(hals, np.linspace(0.0030, 0.0022, 20), False, 'hals', 1, None, 10)
        c = hals[-1] - a * 0.003
        stern = []
        for z_ in (-0.0008, 0.0008):
            tt = np.linspace(0, 2 * np.pi, 64, endpoint=False)
            r_ = 0.0050 + 0.0060 * np.abs(np.cos(4 * tt)) ** 1.5
            stern.append(c + q * z_ + np.outer(np.cos(tt) * r_, a) + np.outer(np.sin(tt) * r_, [0, 0, 1.0]))
        rad = formen.aussen_richten(formen.ringe('rad', stern, True, True))
        spo += [bue, ha, rad]
        rl = roehre(L_[[4, 13, 20, 27, 36]], 0.0036, 3, 'buegel', False)
        hl = roehre(np.array([h0 + a * 0.002, c]), 0.0030, 3, 'hals', False)
        t8 = np.arange(8) * np.pi / 4
        rr = c + np.outer(np.cos(t8) * np.where(np.arange(8) % 2, 0.0060, 0.0112), a) + np.outer(np.sin(t8) * np.where(np.arange(8) % 2, 0.0060, 0.0112), [0, 0, 1.0])
        sc = szene.netz('rad', np.concatenate([rr + q * 0.0006, rr - q * 0.0006]), [list(range(8)), list(range(15, 7, -1))])
        sf += [rl, hl, sc]
    spo = zusammen('sporen', *spo)
    material.zuweisen(spo, material.stahl('#a39c8e', 'sporenstahl', rost=0.2))
    sichern('r_stiefel_form', zusammen('stulpen', *form), zusammen('sporen', *sf))
    sichern('r_stiefel', *alle, spo)


def handschuhe():
    L = holen('s_handschuhe')
    le = material.leder(FARBE['handschuh'], 'reithandschuh', schmutz=0.32)
    for o in L.values():
        if o.type == 'MESH':
            material.zuweisen(o, le)
    sichern('r_handschuhe', *[o for o in L.values() if o.type == 'MESH'])


KLINGE = 0.500                # Klingenspitze über dem Griff
KRUMM = 0.060                 # so weit biegt sich die Spitze nach hinten


def _bogen(z):
    """Krümmung der Klinge: Versatz zur Rückenseite (+y) und Neigung."""
    t = np.clip((z - 0.045) / (KLINGE - 0.045), 0, 1.2)
    return KRUMM * t ** 1.8, KRUMM * 1.8 * t ** 0.8 / (KLINGE - 0.045)


def saebel():
    """Säbel: gekrümmte Klinge mit Hohlkehle, breiter Rücken, Bügelgefäß mit Kreuzstange, Griff mit Drahtwicklung und Kappe."""
    n = 40
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    zz = np.concatenate([np.linspace(0.043, 0.430, 60), np.linspace(0.436, KLINGE, 16)])
    ks = []
    for z in zz:
        t = (z - 0.043) / (KLINGE - 0.043)
        dy, st_ = _bogen(z)
        b = 0.0128 * (1 - 0.22 * t) * (1 if t < 0.84 else np.sqrt(max(1 - ((t - 0.84) / 0.162) ** 1.9, 0.0006)))
        d = 0.0032 * (1 - 0.40 * t)
        y, xx = np.cos(w), np.sin(w)              # y = +1: Rücken, −1: Schneide
        prof = d * np.where(y > 0, (1 - np.abs(y) ** 5) ** 0.6, (1 - np.abs(y) ** 1.1) ** 0.9)
        kehle = 0.0012 * np.exp(-((y - 0.25) / 0.28) ** 4) * sk.weich(t, 0.80, 0.70)
        q = np.stack([np.sign(xx) * np.maximum(prof - kehle, 0.00015), 0 * y, 0 * y], 1)
        quer = np.array([0, 1.0, -st_]) / np.hypot(1, st_)
        spitz = b * 0.55 * sk.weich(t, 0.84, 1.0)         # die Spitze liegt am Rücken
        ks.append(np.array([0, dy, z]) + q + np.outer(y * b + spitz, quer))
    kl_ = formen.aussen_richten(formen.ringe('klinge', ks, True, True))
    f1 = [raster(kl_, n, (0, 22, 42, 60, 70, 75), (0, 10, 20, 30), (True, True), 'klinge'), raster(kl_, n, (0, 40, 64, 75), (0, 10, 20, 30), (True, True), 'klinge')]
    P = szene.punkte(kl_)
    schn = np.tile(sk.weich(-np.cos(w), 0.60, 0.75), len(zz))
    schn = np.r_[schn, np.zeros(len(P) - len(schn))]
    fein(kl_, 1)
    P2 = szene.punkte(kl_)
    from scipy.spatial import cKDTree
    schn = schn[cKDTree(P).query(P2)[1]]
    szene.merkmal(kl_, 'tonung', np.ones((len(P2), 3)) * (0.84 + 0.18 * schn)[:, None])
    # Griff, leicht nach vorn gebogen, mit Kappe
    ks, hg = [], lambda z: -0.0040 * ((z - 0.0) / 0.045) ** 2  # noqa: E731
    for z in np.linspace(-0.046, 0.040, 220):
        t = (z + 0.046) / 0.086
        r = 0.0094 + 0.0014 * np.sin(np.pi * t) + 0.0007 * np.cos(z * 1900)
        ks.append(formen.ring((0, hg(z), z), r * 0.78, r, 32))
    gr = formen.aussen_richten(formen.ringe('griff', ks, True, True))
    fg = raster(gr, 32, (0, 110, 219), range(0, 32, 6), name='griff')
    kap = formen.aussen_richten(formen.ringe('kappe', [formen.ring((0, hg(z) + a, z), r * 0.86, r, 36) for z, r, a in ((-0.042, 0.0112, 0), (-0.044, 0.0122, 0), (-0.054, 0.0130, -0.001), (-0.060, 0.0110, -0.003), (-0.065, 0.0060, -0.005), (-0.0665, 0.0015, -0.006))], True, True))
    fk = raster(kap, 36, (0, 2, 3, 5), range(0, 36, 6), (False, True), 'kappe')
    teile_, fb = [], []
    bog = lambda pk, r, na, fl=0.55: sk.wulst(formen.kurve(np.array(pk), 60), r, False, na, fl, None, 12)  # noqa: E731
    haupt = [(0, -0.010, 0.043), (0, -0.038, 0.042), (0, -0.054, 0.022), (0, -0.054, -0.014), (0, -0.040, -0.042), (0, -0.012, -0.055)]
    ast = [(0.004, -0.030, 0.043), (0.021, -0.036, 0.030), (0.024, -0.046, 0.006), (0.012, -0.050, -0.020), (0.001, -0.048, -0.028)]
    for pk, r in ((haupt, 0.0036), (ast, 0.0026)):
        teile_.append(bog(pk, r, 'buegel'))
        k_ = formen.kurve(np.array(pk), 60)
        fb.append(sk.wulst(k_[[0, 14, 30, 46, 59]] if r > 0.003 else k_[[0, 30, 59]], r * 1.25, False, 'buegelform', 0.9, None, 3))
    teile_.append(bog([(0, 0.004, 0.043), (0, 0.030, 0.042), (0, 0.046, 0.034)], np.linspace(0.0036, 0.0050, 60), 'parier', 0.8))
    fb.append(sk.wulst(np.array([(0, 0.004, 0.043), (0, 0.030, 0.042), (0, 0.047, 0.034)]), 0.0050, False, 'parier', 1, None, 3))
    for sg in (1, -1):              # Mittellappen über der Klingenwurzel
        L = formen.kurve(np.array([(sg * 0.0060, 0, 0.026), (sg * 0.0085, 0, 0.044), (sg * 0.0050, 0, 0.066)]), 24)
        teile_.append(riemen(L, np.tile([sg, 0, 0.1], (24, 1)), 0.016, 0.0022, 'lappen', 0.4, 9, 0.010))
    st, ko = material.stahl('#bdb6a8', 'saebelstahl', rost=0.07), material.messing('#a58447', 'gefaess')
    material.zuweisen(kl_, st)
    material.zuweisen(gr, material.leder('#2c1a12', 'griffhaut', schmutz=0.1, glanz=0.6))
    for t in teile_ + [kap]:
        material.zuweisen(t, ko)
    fernf = zusammen('saebel_fern', f1[1], sk.wulst(formen.kurve(np.array(haupt), 60)[[0, 20, 40, 59]], 0.0055, False, 'b', 1, None, 3))
    nahf = zusammen('saebel_nah', f1[0], fg, fk, *fb)
    ganz = zusammen('saebel', kl_, gr, kap, *teile_)
    R, p = in_die_hand([nahf, fernf, ganz], 'r')
    sichern('r_saebel_form', nahf, fernf)
    sichern('r_saebel', ganz, R=R, p=p)


SCHEIDE_AN = np.array([0.142, 0.006, 0.572])
SCHEIDE_R = np.array([0.42, 0.52, -0.75])        # hängt nach außen und hinten, frei vom Pferdeleib


def scheide():
    """Gekrümmte Scheide aus Leder mit Messingbeschlägen, an zwei Riemen unter der Leibbinde."""
    p0, d = SCHEIDE_AN, SCHEIDE_R / np.linalg.norm(SCHEIDE_R)
    hinten = np.cross([1.0, -0.3, 0], d)
    hinten -= d * (hinten @ d)
    hinten /= np.linalg.norm(hinten)
    if hinten[1] < 0:
        hinten = -hinten
    flach = np.cross(d, hinten)
    ks = []
    for t, b, a in ((0.0, 0.0148, 0.0070), (0.002, 0.0162, 0.0084), (0.030, 0.0160, 0.0082), (0.032, 0.0146, 0.0068), (0.110, 0.0142, 0.0064), (0.112, 0.0156, 0.0078), (0.126, 0.0156, 0.0078), (0.128, 0.0140, 0.0064), (0.22, 0.0134, 0.0062), (0.33, 0.0126, 0.0058), (0.332, 0.0142, 0.0072), (0.40, 0.0128, 0.0066), (0.432, 0.0090, 0.0056), (0.440, 0.0040, 0.0040)):
        dy, st_ = _bogen(t + 0.045)
        ks.append((t, p0 + d * t + hinten * dy, b, a, st_))
    kr = [formen.ring(p, a, b, 32, d + hinten * st_, hinten, 2.4) for _, p, b, a, st_ in ks]
    o = formen.aussen_richten(formen.ringe('scheide', kr, True, True))
    fs = raster(o, 32, (1, 4, 9, 11, 13), (0, 8, 16, 24), (True, True), 'scheide')
    szene.unterteilen(o, 2)
    P = szene.punkte(o)
    t = (P - p0) @ d
    me_ = np.maximum.reduce([sk.weich(t, 0.0315, 0.0305), sk.maske_band(t, 0.1115, 0.1265, 0.0006), sk.weich(t, 0.3305, 0.3315)])
    sk.verschieben(o, 0.0005 * sk.rauschen(P, 40, 2, 1))
    me, lt = schneiden(o, me_ - 0.5, 'beschlag'), schneiden(o, 0.5 - me_, 'huelse')
    ms = material.messing('#a58447', 'scheidenmessing')
    material.zuweisen(me, ms)
    material.zuweisen(lt, material.leder('#2b1a12', 'scheidenleder', schmutz=0.15))
    le = material.leder(FARBE['riemen'], 'gehenkleder', schmutz=0.2)
    rie, rf = [], []
    for an, tt in ((np.array([0.118, -0.050, 0.598]), 0.016), (np.array([0.112, 0.050, 0.598]), 0.119)):
        dy = _bogen(tt + 0.045)[0]
        z_ = p0 + d * tt + hinten * dy + flach * np.sign(flach[0]) * -0.002 + hinten * -0.0
        q = formen.kurve([an, (an + z_) / 2 + [0.012, 0, 0.004], z_ + [0.002, 0, 0.012]], 26)
        N_ = np.tile([1.0, 0, 0.25], (26, 1))
        r = riemen(q, N_, 0.0130, 0.0026, 'gehenk', 0.2, 9)
        material.zuweisen(r, le)
        rie.append(r)
        rf.append(raster(r, 18, (0, 13, 25), (0, 8), name='gehenk', offen=True))
        ri = sk.wulst(formen.ring(z_ + [0.0, 0, 0.012], 0.0062, 0.0062, 30, hinten, (0, 0, 1)), 0.0014, True, 'ring')
        material.zuweisen(ri, ms)
        rie.append(ri)
    sichern('r_scheide_form', zusammen('scheide', fs, *rf))
    sichern('r_scheide', zusammen('scheide', me, lt, *rie))


BAUEN = ['helm', 'feder', 'koller', 'kragen', 'bandelier', 'binde', 'hose', 'stiefel', 'handschuhe', 'saebel', 'scheide']


# ---- leichte Fassung ----
EXTRA = dict(saebel=30, helm=80, feder=46, binde=60)
FERN = 860
LOSE = ('saebel',)


def anhaengen(K, arm):
    """Der Riemen endet unter der Leibbinde und bewegt sich dort genau mit ihr."""
    from scipy.spatial import cKDTree
    from lib import skelett
    Q, B = szene.punkte(K['bandelier']), szene.punkte(K['binde'])
    W, WB = skelett.lesen(K['bandelier'], arm), skelett.lesen(K['binde'], arm)
    k = sk.weich(Q[:, 2], 0.650, 0.625)[:, None]
    skelett.setzen(K['bandelier'], arm, W * (1 - k) + WB[cKDTree(B).query(Q)[1]] * k)
    w = np.degrees(np.arctan2(Q[:, 0], -Q[:, 1] - 0.010))       # an der rechten Hüfte wendet er: die obere Kante bleibt unter der Binde
    Q[:, 2] -= 0.030 * np.exp(-((w + 80) / 19) ** 4) * (Q[:, 2] < 0.665) * (Q[:, 2] > 0.615)
    v = (Q - [0, -0.010, 0]) * [1, 1, 0]
    Q = Q - v / np.linalg.norm(v, axis=1)[:, None] * 0.004 * sk.weich(Q[:, 2], 0.622, 0.608)[:, None]
    Q[:, 2] = np.maximum(Q[:, 2], 0.600)
    szene.setze_punkte(K['bandelier'], Q)


NACHDRUECKEN = dict(nah=[], fern=[('binde', 'figur', 0.006)])
SCHICHT = [('binde', 'bandelier', 0.004), ('binde', 'schoesse', 0.004), ('binde', 'koller', 0.004), ('kragen', 'bandelier', 0.003), ('kragen', 'koller', 0.004), ('kragen', 'kollerarm_l', 0.004), ('kragen', 'kollerarm_r', 0.004),
           ('bandelier', 'koller', 0.003), ('bandelier', 'schoesse', 0.003), ('kollerarm_l', 'koller', 0.004), ('kollerarm_r', 'koller', 0.004), ('kragen', 'kopf', 0.003), ('koller', 'kopf', 0.004), ('schoesse', 'hose', 0.005), ('stulpen', 'hose', 0.003), ('stulpen', 'stiefel', 0.002),
           ('hose', 'stiefel', 0.004), ('handstulpe_l', 'kollerarm_l', 0.003), ('handstulpe_r', 'kollerarm_r', 0.003), ('handstulpe_l', 'handschuh_l', 0.002), ('handstulpe_r', 'handschuh_r', 0.002)]


def unter_helm(c):
    q = (c - _helm_c()) @ HELM_R / K.KOPF
    return q[:, 2] > 0.002


def binde_gewichte(P, W, namen):
    """Um die Taille fest an der Hüfte, die hängenden Enden liegen auf dem rechten Schenkel."""
    k = (T._schwung(P) * (P[:, 2] < 0.570))[:, None]
    Z = np.zeros_like(W)
    Z[:, namen.index('oberschenkel_r')] = 1
    return T.nur_huefte(P, W, namen) * (1 - k) + Z * k


def scheide_gewichte(P, W, namen):
    """Riemen oben an der Hüfte, die Scheide selbst schwingt am Gehenk."""
    k = sk.weich(P[:, 2], 0.600, 0.585)[:, None]
    Z = np.zeros_like(W)
    Z[:, namen.index('gehaenge')] = 1
    return T.nur_huefte(P, W, namen) * (1 - k) + Z * k


def sporen_gewichte(P, W, namen):
    Z = np.zeros_like(W)
    Z[:, namen.index('fuss_l')] = P[:, 0] > 0
    Z[:, namen.index('fuss_r')] = P[:, 0] <= 0
    return Z


def TEILE():
    A = {t['name']: t for t in T.TEILE['soldat']}
    neu = lambda n, **w: {**A[n], 'umgebung': [], **w}  # noqa: E731
    return [
        neu('kopf', fein=[('r_kopf', n) for n in ('kopf', 'haare', 'brauen', 'augapfel_l', 'augapfel_r')], unter=['koller'], weg=lambda c: unter_helm(c) | T.unter_stoff(c), nah=900, umgebung=['kragen', 'koller']),
        dict(name='helm', fertig=True, form=[('r_helm_form', 'helm')], fein=[('r_helm', n) for n in ('haube', 'niete', 'kinnriemen')], nah=700, stuecke=13, bild=1.3, knochen='kopf', kaefig=0.005, umgebung=[]),
        dict(name='feder', fertig=True, form=[('r_feder_form', 'feder')], fein=[('r_feder', 'feder')], nah=172, stuecke=5, bild=0.8, knochen='feder', kaefig=0.010, umgebung=[]),
        dict(name='kragen', fertig=True, form=[('r_kragen_form', 'kragen')], fein=[('r_kragen', n) for n in ('ringkragen', 'kragenniete', 'hemdkragen')], nah=252, stuecke=4, weit=0.02, gewichte=T.nur_rumpf, kaefig=0.006, umgebung=['kopf']),
        dict(name='koller', form=T.geglaettet(('s_koller_roh', 'koller'), 4), fein=[('r_koller', 'koller'), ('r_koller', 'haken')], nah=360, stuecke=3, weg=lambda c: (np.abs(c[:, 0]) > 0.118) | (c[:, 2] < 0.600), weit=0.02, saum=0.006, gewichte=T.koller_gewichte, umgebung=['kragen', 'bandelier', 'binde']),
        neu('kollerarm_l', fein=[('r_koller', 'koller')]), neu('kollerarm_r', fein=[('r_koller', 'koller')]),
        dict(name='schoesse', fertig=True, form=[('s_schoesse_form', 'schoesse')], fein=[('r_schoesse', 'schoesse')], nah=160, stuecke=5, weit=0.03, kaefig=0.016, gewichte=T.schoss_gewichte, umgebung=['binde']),
        dict(name='bandelier', fertig=True, form=[('m_bandelier_form', 'bandelier')], fein=[('r_bandelier', n) for n in ('bandelier', 'nieten')], nah=104, stuecke=2, gewichte=T.koller_gewichte, kaefig=0.004, umgebung=['kragen']),
        dict(name='binde', fertig=True, form=[('r_binde_form', 'binde')], fein=[('r_binde', 'binde'), ('r_binde', 'fransen')], nah=280, stuecke=6, weit=0.04, gewichte=binde_gewichte, kaefig=0.007, umgebung=[]),
        dict(name='scheide', fertig=True, form=[('r_scheide_form', 'scheide')], fein=[('r_scheide', 'scheide')], nah=50, stuecke=4, gewichte=scheide_gewichte, kaefig=0.006, umgebung=[]),
        neu('hose', form=kl.schmale_hose('r_hose_roh'), fein=[('r_hose', 'hose')], nah=300, umgebung=['schoesse', 'stulpen']),
        neu('stiefel', form=T.gefuellt([('r_stiefel', n) for n in ('stiefel_l', 'sohle_l', 'stiefel_r', 'sohle_r')]), fein=[('r_stiefel', n) for n in ('stiefel_l', 'sohle_l', 'stiefel_r', 'sohle_r')], nah=440, umgebung=['stulpen']),
        neu('stulpen', form=[('r_stiefel_form', 'stulpen')], fein=[('r_stiefel', 'stulpe_l'), ('r_stiefel', 'stulpe_r')], nah=280),
        dict(name='sporen', fertig=True, form=[('r_stiefel_form', 'sporen')], fein=[('r_stiefel', 'sporen')], nah=80, stuecke=8, bild=0.6, gewichte=sporen_gewichte, kaefig=0.004, umgebung=[]),
        neu('handschuh_l', fein=[('r_handschuhe', 'handschuh_l')]), neu('handschuh_r', fein=[('r_handschuhe', 'handschuh_r')]),
        neu('handstulpe_l', fein=[('r_handschuhe', 'handstulpe_l')]), neu('handstulpe_r', fein=[('r_handschuhe', 'handstulpe_r')]),
        dict(name='saebel', fertig=True, form=[('r_saebel_form', 'saebel_nah')], fein=[('r_saebel', 'saebel')], nah=150, stuecke=6, knochen='werkzeug_r', kaefig=0.004, bild=0.9, umgebung=[]),
    ]


BESITZER = ('feder', 'binde')


def bewegungen(arm, so):
    import reiter_bewegungen as B
    return B.reiter(arm, so)


def meta():
    import reiter_bewegungen as B
    return B.meta_reiter()
