"""Musketier: Filzhut mit einseitig aufgeschlagener Krempe und Straußenfeder, Wollwams mit Knopfreihe, Schulterriemen mit
Pulverfläschchen, Pluderhose und Leibbinde in der Besitzerfarbe, Luntenmuskete und Stützgabel. Gebaut von schuetzen.py."""
from schuetzen_kleider import *
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, gaussian_filter1d, maximum_filter
import bpy
import teile as T

KZ = 'm'
FARBE = dict(wams='#74573a', filz='#40352c', strumpf='#cfc4aa', riemen='#5e3a20', flasche=('#7a4a28', '#5c3721', '#8a5a33'))
# Die Haube des Huts sitzt wie beim Holzfäller, aber schräger; so liegen auch die Haare darunter.
HUT_R = formen.drehung('x', -7) @ formen.drehung('y', -7)
KX, KY = 0.0580, 0.0705
BUND = np.array([0.112, -0.012, 0.0])      # linke Seite: dort ist die Krempe hochgeschlagen


def _hut_c():
    return K.kopfmass()[0]([0, -0.025, 0.9600])


def unterm_hut():
    tab = ([-0.030, -0.006, 0.013, 0.036, 0.060], [1.30, 0.95, 0.89, 0.82, 0.70])
    return HUT_R, _hut_c(), lambda z, y: np.where(z > tab[0][0], np.interp(z, *tab), 9.0), 0.055


def _aufsetzen(*obs):
    c = _hut_c()
    for o in obs:
        szene.setze_punkte(o, szene.punkte(o) * K.KOPF @ HUT_R.T + c)


def hut():
    n = 240
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)          # 0 = vorn, π/2 = seine linke Seite
    prof = [(0.02, 0.0900), (0.30, 0.0893), (0.52, 0.0865), (0.68, 0.0800), (0.78, 0.0680), (0.86, 0.0480), (0.94, 0.0220), (1.00, 0.0060), (1.045, 0.0010), (1.11, -0.0005)]
    kr = formen.kurve([(a, h, 0) for a, h in prof], 120)
    ringe = [np.stack([KX * a * np.sin(w), -KY * a * np.cos(w), np.full(n, h)], 1) for a, h, _ in kr]
    rx, ry = KX * 1.11, KY * 1.11
    BR = 0.078 * (1.0 + 0.05 * np.cos(w) - 0.10 * np.exp(-((w - 1.45) / 0.8) ** 2))
    hoch = np.exp(-(np.abs(w - 1.50) / 0.80) ** 2.0)          # links aufgeschlagen, mit weichem Übergang (keine Ecke vorn)
    m = 46
    t = np.linspace(0, 1, m)
    phi = np.radians(-9 + 6 * np.cos(2 * w + 0.4) + 7 * np.sin(3 * w + 0.6))[None] * t[:, None] ** 0.8 * (1 - hoch) + hoch * np.radians(94) * sk.weich(t, 0.02, 0.42)[:, None]
    phi = phi + np.radians(12) * (t[:, None] - 0.6).clip(0) * np.sin(5 * w + 1) * (1 - hoch)
    dr = np.r_[np.zeros((1, n)), np.cumsum((np.cos(phi[1:]) + np.cos(phi[:-1])) / 2, 0)] / (m - 1) * BR
    dz = np.r_[np.zeros((1, n)), np.cumsum((np.sin(phi[1:]) + np.sin(phi[:-1])) / 2, 0)] / (m - 1) * BR
    f = lambda r, z: np.stack([(rx + r) * np.sin(w), -(ry + r) * np.cos(w), -0.0005 + z], 1)  # noqa: E731
    d = 0.0038
    for j in range(1, m):
        ringe.append(f(dr[j], dz[j]))
    nr, nz = np.sin(phi), -np.cos(phi)       # Richtung zur Unterseite
    ringe.append(f(dr[-1] + 0.0016 * np.cos(phi[-1]) + nr[-1] * d * 0.3, dz[-1] + 0.0016 * np.sin(phi[-1]) + nz[-1] * d * 0.3))
    ringe.append(f(dr[-1] + 0.0016 * np.cos(phi[-1]) + nr[-1] * d * 0.8, dz[-1] + 0.0016 * np.sin(phi[-1]) + nz[-1] * d * 0.8))
    for j in range(m - 1, 0, -1):
        ringe.append(f(dr[j] + nr[j] * d, dz[j] + nz[j] * d))
    for a, h in ((1.04, -0.003), (0.97, 0.004), (0.94, 0.010), (0.90, 0.016)):
        ringe.append(np.stack([KX * a * np.sin(w), -KY * a * np.cos(w), np.full(n, h)], 1))
    o = formen.aussen_richten(formen.ringe('hut', ringe, False, True))
    P = szene.punkte(o)
    ob_ = sk.weich(P[:, 2], 0.030, 0.062) * (np.hypot(P[:, 0] / KX, P[:, 1] / KY) < 1.04) * (np.arange(len(P)) < 120 * n)
    P[:, 2] -= ob_ * 0.012 * np.exp(-((P[:, 0] + 0.25 * P[:, 1]) / 0.020) ** 2) * sk.weich(P[:, 1], 0.060, 0.010)          # Kniff
    for m_, r_, v_ in (((0.036, -0.042, 0.066), (0.024, 0.026, 0.024), (-0.0070, 0.0045, -0.002)), ((-0.034, -0.044, 0.068), (0.024, 0.026, 0.024), (0.0062, 0.0050, -0.001)), ((-0.050, 0.030, 0.046), (0.024, 0.035, 0.022), (0.0060, -0.002, 0))):
        P += (sk.maske_kugel(P, m_, r_) * ob_)[:, None] * np.array(v_)
    P += ob_[:, None] * 0.0032 * np.stack([sk.rauschen(P, 22, 2, i) for i in (4, 5, 6)], 1)
    szene.setze_punkte(o, P)
    ring = lambda z, k: P[z * n + np.linspace(0, n, k, endpoint=False).astype(int)]  # noqa: E731
    u0 = 120 + m + 1
    form = ringnetz([ring(3, 8), *[ring(z, 24) for z in (30, 48, 66, 90, 119)], ring(119 + 10, 30), ring(119 + 22, 36), ring(119 + 45, 40), ring(u0, 40)], (True, False), 'hut')
    fern = raster(o, n, [0, 62, 119, 119 + 20, u0], np.linspace(0, n, 12, endpoint=False).astype(int), (True, False), 'hut_fern')
    fein(o, 1)
    P = szene.punkte(o)
    r = np.hypot(P[:, 0] / (rx + 0.08), P[:, 1] / (ry + 0.08))
    sk.verschieben(o, 0.0012 * sk.rauschen(P, 48, 3, 2) + 0.0012 * sk.rauschen(P, 12, 2, 5) * sk.weich(r, 0.55, 0.9))
    szene.merkmal(o, 'fleck', 0.30 * sk.maske_band(P[:, 2], 0.004, 0.022, 0.006) * sk.rauschen(P, 30, 2).clip(0, 1) + 0.14 * sk.weich(r, 0.8, 1.0))
    material.zuweisen(o, material.filz(FARBE['filz'], 'hutfilz', schmutz=0.10))
    # Kordel um die Haube, Agraffe (Schließe) an der aufgeschlagenen Seite, daraus kommt die Feder
    band = []
    for z_, a in ((0.0060, 1.035), (0.0108, 1.020)):
        q = np.linspace(0, 2 * np.pi, 260)
        L = np.stack([KX * a * 1.02 * np.sin(q), -KY * a * 1.02 * np.cos(q), z_ + 0.0012 * np.sin(2 * q)], 1)
        band.append(seil(L, 0.0030, 0.010, 'kordel'))
    ba = zusammen('kordel', *band)
    material.zuweisen(ba, material.wolle('#b08a4a', 'kordel', schmutz=0.1))
    s0 = 1.55
    ag = np.array([KX * 1.02 * np.sin(s0), -KY * 1.02 * np.cos(s0), 0.021])
    nn = np.array([np.sin(s0), -np.cos(s0), 0.15])
    schliesse = zusammen('schliesse', knopf(ag, nn, 0.0085, 0.0030), knopf(ag + nn * 0.0024, nn, 0.0042, 0.0024))
    material.zuweisen(schliesse, material.messing('#a78546', 'agraffe'))
    _aufsetzen(form, fern, o, ba, schliesse)
    sichern('m_hut_form', form, fern)
    sichern('m_hut', o, ba, schliesse)


def feder():
    """Zwei Straußenfedern: aus der Schließe links, über die Haube nach hinten, Spitzen hängen über die Krempe."""
    fu = np.array([0.061, 0.000, 0.016])
    kiele = [[(0, 0, 0), (0.004, 0.012, 0.030), (-0.006, 0.040, 0.060), (-0.022, 0.082, 0.068), (-0.038, 0.122, 0.046), (-0.048, 0.146, 0.010)],
             [(0, 0, 0), (0.001, 0.016, 0.024), (-0.004, 0.044, 0.044), (-0.012, 0.082, 0.042), (-0.020, 0.112, 0.016)]]
    o, form = straussenfedern(kiele, fu, 3, 5600, 1.10)
    fernk = formen.kurve(np.array(kiele[0]) + fu, 60)
    ks = []
    for a, b, h in ((2, 0.010, 0.008), (16, 0.026, 0.014), (30, 0.036, 0.018), (45, 0.036, 0.018), (58, 0.018, 0.010)):
        p, x = fernk[a] - [0, 0, 0.006], np.array([1.0, 0.3, 0]) / 1.044
        T_ = fernk[min(a + 1, 59)] - fernk[a - 1]
        ob_ = np.cross(x, T_ / np.linalg.norm(T_))
        ob_ *= np.sign(ob_[2] + 1e-6)
        ks.append([p + x * b, p + x * b * 0.45 + ob_ * h, p - x * b * 0.45 + ob_ * h, p - x * b, p - ob_ * h * 0.8])
    fern = formen.aussen_richten(formen.ringe('feder', np.array(ks), True, True))
    for x_ in (o, form, fern):         # an der hochgeschlagenen Krempe liegen die Fahnen an, statt durch den Filz zu stechen
        P = szene.punkte(x_)
        wand = 0.0660 + 0.030 * sk.weich(np.abs(P[:, 1]), 0.055, 0.110)
        P[:, 0] = np.where(P[:, 0] > wand, wand + 0.12 * (P[:, 0] - wand), P[:, 0])
        szene.setze_punkte(x_, P)
    material.zuweisen(o, material.haar('#ffffff', 'federn', relief=0.45))
    _aufsetzen(o, form, fern)
    form.name = 'feder'
    fern.name = 'feder_fern'
    sichern('m_feder_form', form, fern)
    o.name = 'feder'
    sichern('m_feder', o)


def hose():
    """Weite Hose des Schwertkämpfers, hier in heller Wolle (bekommt im Spiel die Besitzerfarbe)."""
    o = holen('s_hose')['hose']
    material.zuweisen(o, material.wolle(BUNT, 'pluderhose', schmutz=0.14))
    sichern('m_hose', o)


def _vorn(ziel, x, z):
    p, nn = strahl_punkt(ziel, [x, -0.4, z], [0, 1.0, 0])
    return p, nn


def wams():
    """Wollwams: Schnitt des Lederkollers, mit Knopfleiste, abgesteppten Nähten und Zinnknöpfen."""
    o = holen('s_koller')['koller']
    P = szene.punkte(o)
    N = szene.normalen(o)
    vorn = (P[:, 1] < -0.02) * sk.weich(-N[:, 1], 0.1, 0.4) * (np.abs(P[:, 0]) < 0.10)
    h = 0.0016 * sk.maske_band(P[:, 0], -0.013, 0.013, 0.0012) * vorn
    for x in (-0.0100, 0.0100):
        h -= 0.0009 * np.exp(-((P[:, 0] - x) / 0.0009) ** 2) * vorn
    for s in (1, -1):         # Brustnähte, laufen zur Taille zusammen
        x0 = s * np.interp(P[:, 2], [0.60, 0.72, 0.82], [0.040, 0.062, 0.082])
        h -= 0.0011 * np.exp(-((P[:, 0] - x0) / 0.0011) ** 2) * vorn - 0.0008 * np.exp(-((np.abs(P[:, 0] - x0) - 0.0034) / 0.0014) ** 2) * vorn
    sk.verschieben(o, h)
    tuch = material.wolle(FARBE['wams'], 'wamstuch', schmutz=0.22)
    material.zuweisen(o, tuch)
    szene.merkmal(o, 'tonung', np.ones((len(P), 3)) * (0.92 + 0.10 * sk.rauschen(P, 7, 2, 3))[:, None])
    kn = []
    ko = holen('s_koller_roh')['koller']
    for z in np.linspace(0.622, 0.806, 12):
        p, nn = _vorn(ko, 0.0, z)
        kn.append(knopf(p + nn * 0.0040, nn, 0.0050, 0.0040))
    kn = zusammen('knoepfe', *kn)
    material.zuweisen(kn, material.stahl('#a79f90', 'zinn', rost=0.05))
    szene.loeschen(ko)
    sichern('m_wams', o, kn)
    sc = holen('s_schoesse')['schoesse']
    material.zuweisen(sc, tuch if tuch.name in bpy.data.materials else material.wolle(FARBE['wams'], 'wamstuch', schmutz=0.22))
    sichern('m_schoesse', sc)


def fluegel():
    """Schulterwülste: gefüllte, eingekerbte Rollen über der Ärmelnaht."""
    from soldat import ARM_SPALTEN
    aus, fo = [], []
    L = holen('s_kollerarm_form')
    for s, x in (('l', 1), ('r', -1)):
        A = szene.punkte(L[f'kollerarm_{s}']).reshape(-1, ARM_SPALTEN, 3)
        q = A[1:3].mean(0)
        t = np.linspace(0, 1, ARM_SPALTEN + 1)
        R = CubicSpline(t, np.vstack([q, q[:1]]), bc_type='periodic')(np.linspace(0, 1, 260, endpoint=False))
        m = R.mean(0)
        oben = sk.weich(R[:, 2], m[2] - 0.050, m[2] + 0.015)          # unter der Achsel dünn
        r = 0.0030 + 0.0095 * oben
        R = R + (R - m) * 0.02 + np.array([x * 0.004, 0, 0]) * oben[:, None]
        o = sk.wulst(R, r, True, 'fluegel', 0.8, None, 20)
        P = szene.punkte(o)
        k = np.repeat(np.arange(260), 20) if len(P) == 5200 else np.argmin(np.linalg.norm(P[:, None] - R[None], axis=2), 1)
        ker = np.abs(np.sin(k / 260 * np.pi * 15))
        sk.verschieben(o, -0.0032 * np.exp(-(ker / 0.16) ** 2) * oben[k] + 0.0005 * sk.rauschen(P, 70, 2, 3))
        szene.merkmal(o, 'tonung', np.ones((len(P), 3)) * (1 - 0.45 * np.exp(-(ker / 0.12) ** 2))[:, None])
        fein(o, 1)
        aus.append(o)
        i = np.linspace(0, 260, 12, endpoint=False).astype(int)
        f = sk.wulst(R[i], r[i] * 1.06, True, f'fluegel_{s}', 0.85, None, 6)
        fo.append(f)
    ganz = zusammen('fluegel', *aus)
    material.zuweisen(ganz, material.wolle(FARBE['wams'], 'wamstuch', schmutz=0.2))
    sichern('m_fluegel_form', *fo)
    sichern('m_fluegel', ganz)


def kragen():
    """Breiter weicher Leinenkragen, liegt auf dem Wams; vorn mit zwei Kordeln und Quasten gebunden."""
    ziel = zusammen('ziel', holen('s_koller_roh')['koller'], holen('m_bandelier')['bandelier'])
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    n, m = 241, 41
    e = np.radians(171)
    w = np.linspace(-1, 1, n) * e
    M = np.array([0, -0.004, 0.0])
    ri = np.stack([np.sin(w), np.cos(w), 0 * w], 1)
    z = 0.866 - 0.030 * (np.abs(w) / e) ** 2.2
    r = gaussian_filter1d(0.2 - strahl(ko, M + ri * 0.2 + np.c_[0 * w, 0 * w, z], -ri, 0.2), 6, mode='nearest') + 0.004
    prof = formen.kurve([(0.000, -0.016, 0), (0.001, 0.000, 0), (0.004, 0.009, 0), (0.0095, 0.0110, 0), (0.0170, 0.004, 0), (0.0260, -0.009, 0), (0.038, -0.020, 0), (0.054, -0.030, 0)], m)[:, :2]
    v = np.linspace(0, 1, m)
    ende = np.abs(w) / e
    K_ = []
    for i, (a, b) in enumerate(prof):
        lang = 1 + 0.10 * sk.weich(ende, 0.50, 1.0) * v[i] ** 2
        p = M + ri * (r + a * lang)[:, None]
        p[:, 2] += z + np.where(b < 0, b * lang, b)
        K_.append(p)
    o = formen.ringe('kragen', np.array(K_), um=False)
    if szene.normalen(o)[n * (m // 2) + n // 2][2] < 0:
        o.data.flip_normals()
    P = szene.punkte(o)
    vv = np.repeat(v, n)
    sk.verschieben(o, (0.0026 * np.sin(np.tile(w, m) * 7 + 2) + 0.0024 * sk.rauschen(P, 22, 2, 9)) * vv ** 1.5)
    P = szene.punkte(o)
    d = strahl(ziel, P + [0, 0, 0.12], np.tile([0, 0, -1.0], (len(P), 1)), 0.25)
    boden = np.where(np.isnan(d), -9, P[:, 2] + 0.12 - d).reshape(m, n)
    # weicher Stoff: vom Umschlag an fällt er bis auf die Schulter und liegt dort auf
    hoch = np.clip(boden + 0.0065 - P[:, 2].reshape(m, n), 0, 0.04) * sk.weich(v, 0.30, 0.45)[:, None]
    hoch = gaussian_filter(maximum_filter(hoch, (3, 5)), (2, 4), mode='nearest')
    P[:, 2] += hoch.ravel()
    szene.setze_punkte(o, P)
    sk.anlegen(o, ziel, 0.0048)
    form = raster(o, n, (0, 8, 15, 24, 32, 40), np.linspace(0, n - 1, 17).astype(int), name='kragen', offen=True)
    if szene.normalen(form).mean(0)[2] < 0:
        form.data.flip_normals()
    sichern('m_kragen_form', form)
    P0 = szene.punkte(o).reshape(m, n, 3)
    szene.unterteilen(o, 2)
    P = szene.punkte(o)
    rd = rand_abstand(o)
    sk.verschieben(o, sk.knitter(P, 24, 0.0012, 8) + saumkante(rd, 0.0060, 0.0012, 0.0008))
    sk.dicke(o, 0.0012)
    material.zuweisen(o, material.leinen('#d9d1bd', 'kragenleinen', schmutz=0.16, muster=0.6))
    band = []
    for i, x in ((4, -1), (n - 5, 1)):
        a = P0[12, i] + [0, -0.004, 0]
        L = [a, a + [0.004 * x, -0.008, -0.010], a + [0.006 * x, -0.012, -0.030], a + [0.009 * x, -0.016, -0.052]]
        L = formen.kurve(np.array(L), 60)
        Z, Nz, _ = anziehen(ziel, L)
        L[:, 1] = np.minimum(L[:, 1], Z[:, 1] - 0.006)
        band.append(seil(L, 0.0018, 0.008, 'kordel', 10))
        band.append(formen.aussen_richten(formen.ringe('quaste', [formen.ring(L[-1] + [0, 0, -h_], r_, r_, 16) for h_, r_ in ((-0.004, 0.001), (-0.002, 0.0040), (0.002, 0.0045), (0.004, 0.0032), (0.012, 0.0056), (0.020, 0.0060), (0.0205, 0.001))], True, True)))
    b = zusammen('kordeln', *band)
    material.zuweisen(b, material.wolle('#d8cdb4', 'kordelgarn', schmutz=0.1))
    sichern('m_kragen', o, b)


FLASCHEN = 11


def bandelier():
    """Breiter Riemen von der linken Schulter zur rechten Hüfte; daran hängen gedrechselte Pulverfläschchen an Schnüren."""
    ko = rumpf()
    sch = holen('s_schoesse')['schoesse']
    S, H = np.array([0.088, -0.018, 0.850]), np.array([-0.118, -0.030, 0.592])
    a = np.cross([0, 1.0, 0], H - S)
    a /= np.linalg.norm(a)
    if a[2] < 0:
        a = -a
    M = (S + H) / 2 + [0, -0.010, 0]
    n, m, B = 320, 21, 0.031
    o, L, Ri = ringband([ko, sch], M, a, (0, -1, 0), B, 0.0032, 0.0052, n, m, 0.18, 'bandelier', 0.4, 6.0, lambda w: 0.0 * w)
    P = szene.punkte(o)
    mi = np.vstack([L, L[:1]])
    for t in (-1, 1):
        sk.verschieben(o, sk.naht(P, mi + a * t * B * 0.40, 0.0014, 0.0008, 0.0060))
    q = np.linspace(0, n, 26, endpoint=False).astype(int)
    form = [raster(o, n, (m + 1, m + m // 2, 2 * m - 2), q, name='bandelier')]
    fernf = raster(o, n, (m + 1, 2 * m - 2), q[::2], name='bandelier_fern')
    fein(o, 1)
    material.zuweisen(o, material.leder(FARBE['riemen'], 'bandelierleder', schmutz=0.2))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mi, axis=0), axis=1))]
    hoch = L[:, 2]
    # Fläschchen vorn und an den Seiten bis in den Rücken, nicht auf der Schulter
    lage = []
    i0 = int(np.argmin(np.where(L[:, 1] < 0, np.abs(hoch - 0.822), 9)))
    richt = 1 if L[(i0 + 10) % n][2] < L[i0][2] else -1
    # vorn abwärts bis über die Schärpe, die übrigen von der Schulter den Rücken hinunter
    def reihe(j, richt, anzahl):
        aus = []
        while len(aus) < anzahl and hoch[j % n] - B * 0.5 - 0.041 > UNTEN:
            aus.append(j % n)
            weg = 0
            while weg < 0.0335:
                weg += np.linalg.norm(L[(j + richt) % n] - L[j % n])
                j += richt
        return aus
    UNTEN = 0.634
    lage = reihe(i0, richt, FLASCHEN)
    print('Fläschchen vorn', len(lage), flush=True)
    lage += reihe(int(np.argmin(np.where(L[:, 1] > 0, np.abs(hoch - 0.800), 9))), -richt, FLASCHEN - len(lage))
    print('Fläschchen zusammen', len(lage), flush=True)
    holz_ = [material.holz(f, f'flasche{i}', 0.7, schmutz=0.12) for i, f in enumerate(FARBE['flasche'])]
    schnur = material.leinen('#b7a478', 'schnur', 0.5, 0.2)
    kn_ = material.stahl('#a79f90', 'niet', rost=0.1)
    flaschen, schnuere, nieten = [], [], []
    huelle_ = [ko, sch]
    for k, i in enumerate(lage):
        p, ri = L[i], Ri[i]
        fuss = p - a * B * 0.5 * np.sign(a[2])               # Unterkante des Riemens
        oben = p + ri * 0.0035 + [0, 0, 0.001]
        mitte = fuss + ri * 0.0100 + [0, 0, -0.0195]
        Z, Nz, _ = anziehen(ko, mitte[None])
        fehlt = 0.0118 - (mitte - Z[0]) @ Nz[0]
        if fehlt > 0:
            mitte = mitte + Nz[0] * [1, 1, 0] * fehlt
        neig = 0.08 * np.sin(k * 2.3)
        e = np.array([neig, 0.05 * np.cos(k * 1.7), 1.0])
        e /= np.linalg.norm(e)
        pr = [(-0.0215, 0.0005), (-0.0213, 0.0046), (-0.0195, 0.0070), (-0.0165, 0.0080), (0.0020, 0.0088), (0.0085, 0.0084), (0.0105, 0.0066), (0.0112, 0.0060), (0.0116, 0.0078), (0.0170, 0.0080), (0.0200, 0.0068), (0.0215, 0.0040), (0.0235, 0.0034), (0.0250, 0.0040), (0.0262, 0.0026), (0.0265, 0.0004)]
        pr = np.array(pr)
        tt = np.linspace(0, len(pr) - 1, 60)
        pr = np.stack([np.interp(tt, np.arange(len(pr)), pr[:, c]) for c in (0, 1)], 1)
        fl = formen.aussen_richten(formen.ringe('flasche', [formen.ring(mitte + e * h, r, r, 28, e, (0, -1, 0)) for h, r in pr], True, True))
        fein(fl, 1)
        Pf = szene.punkte(fl)
        zf = (Pf - mitte) @ e
        szene.merkmal(fl, 'tonung', np.ones((len(Pf), 3)) * (1 - 0.35 * (np.exp(-((zf + 0.013) / 0.0007) ** 2) + np.exp(-((zf - 0.004) / 0.0007) ** 2) + np.exp(-((zf - 0.0112) / 0.0009) ** 2)))[:, None])
        material.zuweisen(fl, holz_[k % 3])
        flaschen.append(fl)
        q_ = np.cross(e, ri)
        for sg in (1, -1):
            A_ = mitte + e * 0.0135 + q_ * 0.0080 * sg
            schnuere.append(seil(formen.kurve(np.array([A_, A_ + e * 0.010 + ri * 0.001, oben + q_ * 0.0025 * sg + ri * 0.002, oben + q_ * 0.001 * sg]), 26), 0.0011, 0.004, 'schnur', 8))
        schnuere.append(sk.wulst(formen.ring(mitte + e * 0.0135, 0.0082, 0.0082, 30, e, (0, -1, 0)), 0.0011, True, 'schnur'))
        nieten.append(knopf(oben + ri * 0.0008, ri, 0.0034, 0.0022))
        lf = [formen.ring(mitte + e * h, r * 1.05, r * 1.05, 5, e, (0, -1, 0)) for h, r in ((-0.0215, 0.0052), (-0.0165, 0.0090), (0.0175, 0.0092), (0.0275, 0.0030))]
        x = formen.aussen_richten(formen.ringe('flasche', lf, True, False))
        form.append(x)
    fl = zusammen('flaschen', *flaschen)
    sn = zusammen('schnuere', *schnuere)
    material.zuweisen(sn, schnur)
    ni = zusammen('nieten', *nieten)
    material.zuweisen(ni, kn_)
    sichern('m_bandelier_form', form[0], zusammen('flaschen', *form[1:]), fernf)
    sichern('m_bandelier', o, fl, sn, ni)


def tasche():
    """Kugelbeutel aus Leder an der rechten Hüfte und ein kleines Pulverhorn daran."""
    sch, ho = holen('s_schoesse')['schoesse'], holen('s_hose_roh')['hose']
    p, nn = strahl_punkt(sch, [-0.4, -0.022, 0.535], [1.0, 0, 0])
    nn = nn * [1, 1, 0]
    nn /= np.linalg.norm(nn)
    q = np.cross(nn, [0, 0, 1.0])
    A = np.stack([q, nn, [0, 0, 1.0]], 1)          # quer, nach außen, oben
    c = p + nn * 0.0125                                    # liegt am Schoß an
    B_ = formen.vereinen(formen.quader((0, 0, 0), (0.027, 0.0125, 0.029), 0.011), formen.ellipsoid((0, 0.003, -0.012), (0.028, 0.0155, 0.020)), weich=0.012)
    klappe = formen.vereinen(formen.quader((0, 0.0045, 0.010), (0.0285, 0.0118, 0.0215), 0.009), weich=0).minus(formen.quader((0, -0.006, -0.004), (0.05, 0.0165, 0.030), 0.004), 0.003)
    b, k = B_.netz('beutel', 0.0011), klappe.netz('klappe', 0.0011)
    P = szene.punkte(b)
    sk.verschieben(b, 0.0010 * sk.rauschen(P, 60, 3, 2) + 0.0014 * np.sin(P[:, 0] * 420) * sk.weich(P[:, 2], 0.010, 0.022))
    P = szene.punkte(k)
    sk.verschieben(k, 0.0006 * sk.rauschen(P, 60, 3, 4))
    kn = knopf((0, 0.0175, -0.006), (0, 1, 0), 0.0045, 0.0050, 'beutelknopf')
    material.zuweisen(b, material.leder('#6d4526', 'beutelleder', schmutz=0.25))
    material.zuweisen(k, material.leder('#573419', 'klappenleder', schmutz=0.2))
    material.zuweisen(kn, material.messing('#a78546', 'beutelknopf'))
    rie = riemen(formen.kurve(np.array([(0, -0.003, 0.018), (0, 0.004, 0.040), (0, -0.004, 0.068)]), 24), np.tile([0, 1.0, 0.1], (24, 1)), 0.018, 0.0030, 'halter', 0.2, 9)
    material.zuweisen(rie, material.leder(FARBE['riemen'], 'halterleder', schmutz=0.2))
    # Horn: gebogen, mit Holzdeckel und Messingspitze
    H_ = formen.kurve(np.array([(-0.030, 0.012, 0.014), (-0.046, 0.014, -0.006), (-0.050, 0.013, -0.032), (-0.038, 0.010, -0.056), (-0.018, 0.007, -0.068)]), 90)
    rr = np.interp(np.linspace(0, 1, 90), [0, 0.03, 0.06, 0.75, 0.80, 0.82, 1.0], [0.0125, 0.0140, 0.0128, 0.0062, 0.0070, 0.0050, 0.0030])
    ho_ = roehre(H_, rr, 28, 'horn')
    fein(ho_, 1)
    Pn = szene.punkte(ho_)
    tt = np.argmin(((Pn[:, None] - H_[None, ::3]) ** 2).sum(2), 1) / 29
    szene.merkmal(ho_, 'tonung', np.where(tt[:, None] > 0.74, [[0.55, 0.42, 0.22]], np.where(tt[:, None] < 0.06, [[0.35, 0.22, 0.12]], (1 - 0.55 * sk.weich(tt, 0.25, 0.8))[:, None] * np.array([[0.95, 0.88, 0.72]]) + 0.10 * sk.rauschen(Pn, (40, 40, 40), 3, 2)[:, None])))
    material.zuweisen(ho_, material.schlicht('#cdbb94', 0.38, 0, 'horn'))
    # Tragschnur des Horns: von beiden Enden hinauf unter die Leibbinde
    sl = [formen.kurve(np.array(q), 40) for q in ([H_[4] + [0, 0.006, 0.010], (-0.034, 0.012, 0.038), (-0.020, 0.004, 0.056), (-0.014, -0.004, 0.070)], [H_[78] + [0, 0.004, 0.006], (-0.006, 0.0215, -0.030), (0.0065, 0.0225, 0.006), (0.0105, 0.0160, 0.036), (0.0085, 0.002, 0.056), (0.006, -0.004, 0.070)])]
    schn = zusammen('hornschnur', *[seil(q, 0.0019, 0.007, 'hornschnur', 10) for q in sl])
    material.zuweisen(schn, material.leder('#3f2917', 'hornschnur', schmutz=0.2))
    alle = [b, k, kn, rie, ho_, schn]
    lb = formen.aussen_richten(formen.ringe('beutel', [formen.ring((0, y, z), rx, ry, 10, (0, 0, 1), (0, 1, 0), 3.0) for z, rx, ry, y in ((-0.032, 0.018, 0.009, 0.003), (-0.020, 0.0285, 0.0165, 0.003), (0.010, 0.0295, 0.0165, 0.002), (0.031, 0.0270, 0.0100, 0.000))], True, True))
    lr_ = riemen(formen.kurve(np.array([(0, -0.003, 0.018), (0, 0.004, 0.040), (0, -0.004, 0.068)]), 4), np.tile([0, 1.0, 0.1], (4, 1)), 0.018, 0.0036, 'halter', 0.0, 2)
    lh = roehre(H_[[0, 22, 45, 67, 89]], rr[[2, 22, 45, 67, 89]] * 1.05, 6, 'horn')
    form = zusammen('tasche', lb, lr_, lh, roehre(sl[0][[0, 14, 27, 39]], 0.0024, 3, 'schnur', False), roehre(sl[1][[0, 10, 20, 30, 39]], 0.0024, 3, 'schnur', False))
    for o in [*alle, form]:
        szene.setze_punkte(o, szene.punkte(o) @ A.T + c)
    sichern('m_tasche_form', form)
    sichern('m_tasche', *alle)


def binde():
    leibbinde('m', [rumpf(), holen('s_schoesse')['schoesse']], 0.602, 1.00, weiter=[holen('s_hose_roh')['hose']])


def manschetten():
    """Leinenmanschetten, über den Ärmelsaum umgeschlagen."""
    g = g_()
    ko = holen('s_koller_roh')['koller']
    aus, fo = [], []
    n = 150
    for s, x in (('l', 1), ('r', -1)):
        E, H = g[f'{s}-elbow'], g[f'{s}-hand']
        v = (H - E) / np.linalg.norm(H - E)
        ks = []
        hoehen = [(0.99, 0.60), (0.985, 0.85), (0.97, 1.02), (0.90, 1.10), (0.80, 1.16), (0.70, 1.20), (0.62, 1.22)]
        wi = np.linspace(0, 2 * np.pi, n, endpoint=False)
        e1 = np.cross(v, [0, 0, 1.0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(v, e1)
        ri = np.outer(np.cos(wi), e1) + np.outer(np.sin(wi), e2)
        m0 = E + (H - E) * 0.72
        r = gaussian_filter1d(np.nan_to_num(0.08 - strahl(ko, m0 + ri * 0.08, -ri, 0.08), nan=0.026), 5, mode='wrap') + 0.0032
        r = np.clip(r, 0.020, 0.034)
        q = np.array(hoehen)
        tt = np.linspace(0, len(q) - 1, 40)
        for t in tt:
            la, f = np.interp(t, np.arange(len(q)), q[:, 0]), np.interp(t, np.arange(len(q)), q[:, 1])
            ks.append(E + (H - E) * la + ri * (r * f * (1 + 0.02 * np.sin(wi * 5 + t)))[:, None])
        o = formen.aussen_richten(formen.ringe(f'manschette_{s}', np.array(ks)))
        if (szene.normalen(o)[-n:] * ri).sum() < 0:
            o.data.flip_normals()
        fo.append(raster(o, n, (0, 13, 24, 39), np.linspace(0, n, 10, endpoint=False).astype(int), name=f'manschette_{s}'))
        fein(o, 1)
        P = szene.punkte(o)
        sk.verschieben(o, sk.knitter(P, 26, 0.0014, 5) + saumkante(rand_abstand(o), 0.0045, 0.0010, 0.0008))
        aus.append(o)
    m = material.leinen('#d9d1bd', 'manschettenleinen', schmutz=0.18, muster=0.6)
    for o in aus:
        material.zuweisen(o, m)
    sichern('m_manschetten_form', *fo)
    sichern('m_manschetten', *aus)


# ---- Waffen ----
LAUF_Y, LAUF_Z = 0.0280, (0.030, 0.690)
KOLBEN = [(-0.212, -0.070), (-0.216, -0.040), (-0.211, -0.002), (-0.196, 0.006), (-0.130, 0.006), (-0.075, 0.010), (-0.035, 0.015), (0.010, 0.018), (0.035, 0.026), (0.140, 0.030), (0.400, 0.030), (0.560, 0.030), (0.568, 0.022),
          (0.560, 0.012), (0.400, 0.008), (0.180, 0.000), (0.120, -0.008), (0.040, -0.012), (0.000, -0.012), (-0.035, -0.014), (-0.080, -0.026), (-0.140, -0.048), (-0.195, -0.076)]
MUENDUNG = np.array([0.0, LAUF_Y, LAUF_Z[1]])


def muskete():
    """Luntenmuskete: Nussbaumschaft mit breitem Kolben, achtkantiger bis runder Lauf, Luntenschloss mit brennender Schnur, Ladestock."""
    halb = lambda z: np.interp(z, [-0.216, -0.150, -0.070, -0.020, 0.020, 0.050, 0.140, 0.200, 0.560], [0.0155, 0.0165, 0.0135, 0.0125, 0.0135, 0.0165, 0.0165, 0.0135, 0.0112])  # noqa: E731
    f = profil_zy(KOLBEN, halb, 0.0065)
    nut = formen.knochen((0, LAUF_Y + 0.003, 0.02), (0, LAUF_Y + 0.003, 0.60), 0.0118, 0.0100)
    f = f.minus(nut, 0.002)
    daum = formen.ellipsoid((0, 0.020, -0.045), (0.010, 0.006, 0.022))      # Mulde für den Daumen
    schaft = f.minus(daum, 0.006).netz('schaft', 0.0012)
    P = szene.punkte(schaft)
    szene.merkmal(schaft, 'faser', np.stack([P[:, 1] - np.interp(P[:, 2], [-0.21, -0.02, 0.1], [-0.034, 0.0, 0.008]), P[:, 0], P[:, 2]], 1))
    szene.merkmal(schaft, 'tonung', np.ones((len(P), 3)) * (1 - 0.30 * sk.maske_band(P[:, 2], -0.050, 0.020, 0.02) - 0.18 * sk.maske_band(P[:, 2], 0.24, 0.36, 0.04))[:, None])
    material.zuweisen(schaft, material.holz('#6b4022', 'nussbaum', 0.8, schmutz=0.08))
    # Lauf: hinten achtkantig, vorn rund, mit Ring und Korn
    zz = np.concatenate([np.linspace(0.030, 0.234, 70), np.linspace(0.236, 0.246, 14), np.linspace(0.248, 0.690, 120)])
    w = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ks = []
    for z in zz:
        r = np.interp(z, [0.030, 0.240, 0.660, 0.672, 0.690], [0.0128, 0.0108, 0.0088, 0.0098, 0.0100]) + 0.0016 * np.exp(-((z - 0.241) / 0.003) ** 2)
        k = np.interp(z, [0.232, 0.240], [1, 0])
        acht = np.cos(np.pi / 8) / np.cos((w + np.pi / 8) % (np.pi / 4) - np.pi / 8)
        rr = r * (1 + (acht - 1) * k)
        ks.append(np.stack([np.sin(w) * rr, LAUF_Y + np.cos(w) * rr, np.full(48, z)], 1))
    for z, r in ((0.6902, 0.0085), (0.6900, 0.0062), (0.680, 0.0058), (0.640, 0.0056)):
        ks.append(np.stack([np.sin(w) * r, LAUF_Y + np.cos(w) * r, np.full(48, z)], 1))
    lauf = formen.aussen_richten(formen.ringe('lauf', ks, True, True))
    fein(lauf, 1)
    P = szene.punkte(lauf)
    r = np.hypot(P[:, 0], P[:, 1] - LAUF_Y)
    szene.merkmal(lauf, 'tonung', np.ones((len(P), 3)) * np.where(r < 0.0068, 0.08, 1 - 0.45 * sk.weich(P[:, 2], 0.672, 0.690))[:, None])
    st = material.stahl('#77736c', 'laufstahl', rost=0.22)
    material.zuweisen(lauf, st)
    eis = material.stahl('#6a665f', 'schlossstahl', rost=0.35)
    teile = [formen.quader((0, LAUF_Y + 0.0112, 0.662), (0.0014, 0.0030, 0.0055), 0.001).netz('korn', 0.0008), formen.quader((0, LAUF_Y + 0.0135, 0.070), (0.0055, 0.0026, 0.0040), 0.001).netz('kimme', 0.0008)]
    for z, h in ((0.300, 0.006), (0.440, 0.006), (0.548, 0.010)):      # Laufringe
        rx, ry = halb(z) + 0.0018, 0.0195
        R = formen.ring((0, 0.0230, z), rx, ry, 60, (0, 0, 1), (0, 1, 0), 2.3)
        teile.append(formen.aussen_richten(formen.ringe('laufring', [R + [0, 0, -h], (R - [0, 0.023, z]) * [1.06, 1.04, 1] + [0, 0.023, z - h * 0.8], (R - [0, 0.023, z]) * [1.06, 1.04, 1] + [0, 0.023, z + h * 0.8], R + [0, 0, h]])))
    # Schloss auf der rechten Seite
    x0 = -0.0165
    teile.append(profil_zy([(0.020, 0.004), (0.034, 0.014), (0.135, 0.016), (0.158, 0.010), (0.140, -0.004), (0.036, -0.006)], lambda z: 0 * z + 0.0024, 0.0012, 0.0002).verschoben((x0, 0, 0)).netz('schlossblech', 0.0007))
    teile.append(formen.vereinen(formen.quader((x0 - 0.0050, 0.0205, 0.088), (0.0062, 0.0036, 0.0105), 0.002), weich=0).minus(formen.ellipsoid((x0 - 0.0055, 0.0250, 0.088), (0.0042, 0.0040, 0.0078)), 0.001).netz('pfanne', 0.0007))
    H_ = [(x0 - 0.0050, 0.002, 0.128), (x0 - 0.0062, 0.018, 0.136), (x0 - 0.0066, 0.036, 0.130), (x0 - 0.0064, 0.045, 0.114), (x0 - 0.0060, 0.044, 0.100)]
    teile.append(formen.schlauch(H_, [0.0042, 0.0034, 0.0028, 0.0028, 0.0040], 0.002).netz('hahn', 0.0008))
    for z, y in ((0.040, 0.004), (0.128, 0.002), (0.150, 0.008)):
        teile.append(formen.scheibe((x0 - 0.0026, y, z), 0.0034, 0.0016, 'x', 0.0008).netz('schraube', 0.0006))
    teile.append(formen.schlauch([(0, -0.010, 0.052), (0, -0.026, 0.044), (0, -0.034, 0.028), (0, -0.032, 0.008)], [0.0030, 0.0026, 0.0024, 0.0032], 0.001).netz('abzug', 0.0008))
    teile.append(sk.wulst(formen.kurve(np.array([(0, -0.009, 0.092), (0, -0.026, 0.084), (0, -0.044, 0.058), (0, -0.047, 0.026), (0, -0.040, -0.004), (0, -0.018, -0.026)]), 60), 0.0030, False, 'buegel', 0.7, None, 12))
    # Kolbenblech
    teile.append(profil_zy([(-0.2185, -0.071), (-0.2215, -0.040), (-0.2165, -0.001), (-0.2100, 0.003), (-0.2100, -0.072)], lambda z: 0 * z + 0.0160, 0.003, 0.0002).netz('kolbenblech', 0.0010))
    eisen = zusammen('eisen', *teile)
    material.zuweisen(eisen, eis)
    stock = dreh_z([(0.170, 0.0036), (0.560, 0.0036), (0.655, 0.0038), (0.660, 0.0054), (0.672, 0.0056), (0.674, 0.0030)], 20, (0, 0.0060), 'ladestock')
    szene.merkmal(stock, 'faser', szene.punkte(stock))
    material.zuweisen(stock, material.holz('#94683a', 'eschenstock', 0.7))
    # Lunte: im Hahn geklemmt, Schlaufe um den Schaft, Ende glimmt
    L = formen.kurve(np.array([(x0 - 0.0060, 0.0440, 0.092), (x0 - 0.0064, 0.0445, 0.112), (x0 - 0.010, 0.050, 0.135), (x0 - 0.014, 0.034, 0.160), (x0 - 0.010, 0.000, 0.178), (x0 + 0.004, -0.020, 0.170), (0.010, -0.022, 0.150), (0.020, -0.006, 0.146), (0.021, 0.014, 0.160), (0.017, 0.020, 0.200), (0.017, -0.010, 0.215), (0.010, -0.030, 0.190), (0.004, -0.052, 0.165)]), 220)
    lu = seil(L, 0.0031, 0.010, 'lunte', 14)
    P = szene.punkte(lu)
    glut = sk.weich(np.linalg.norm(P - L[0], axis=1), 0.009, 0.001)
    szene.merkmal(lu, 'tonung', np.ones((len(P), 3)) * (1 - glut)[:, None] + glut[:, None] * [1.0, 0.22, 0.05])
    material.zuweisen(lu, material.leinen('#b39a68', 'luntenschnur', 0.5, 0.1))
    # --- leichte Fassungen ---
    U = KOLBEN
    hz = np.array([-0.214, -0.150, -0.075, -0.020, 0.040, 0.130, 0.200, 0.400, 0.566])
    ob_ = np.interp(hz, [q[0] for q in U[2:12]], [q[1] for q in U[2:12]])
    un = np.interp(hz, [q[0] for q in U[12:] + U[:1]][::-1], [q[1] for q in U[12:] + U[:1]][::-1])
    ks = []
    for z, o_, u_ in zip(hz, ob_, un):
        b = float(halb(z))
        o_ = min(o_, 0.028)
        ks.append([(b * 0.55, o_, z), (b, o_ * 0.7 + u_ * 0.3, z), (b, o_ * 0.25 + u_ * 0.75, z), (b * 0.45, u_, z), (-b * 0.45, u_, z), (-b, o_ * 0.25 + u_ * 0.75, z), (-b, o_ * 0.7 + u_ * 0.3, z), (-b * 0.55, o_, z)])
    form = [formen.aussen_richten(formen.ringe('schaft', np.array(ks), True, True))]
    form.append(dreh_z([(0.030, 0.0128), (0.240, 0.0114), (0.660, 0.0089), (0.672, 0.0100), (0.690, 0.0100), (0.6895, 0.0058)], 8, (0, LAUF_Y), 'lauf'))
    form.append(formen.aussen_richten(formen.ringe('schloss', np.array([[(x0 + 0.004, 0.014, z), (x0 - 0.0028, 0.014, z), (x0 - 0.0028, -0.005, z), (x0 + 0.004, -0.005, z)] for z in (0.024, 0.152)]), True, True)))
    form.append(formen.aussen_richten(formen.ringe('pfanne', np.array([[(x0, 0.0245, z), (x0 - 0.0112, 0.0245, z), (x0 - 0.0112, 0.0165, z), (x0, 0.0165, z)] for z in (0.077, 0.099)]), True, True)))
    form.append(roehre(H_, [0.0044, 0.0038, 0.0034, 0.0036, 0.0044], 4, 'hahn'))
    form.append(roehre(L[[0, 22, 44, 62, 80, 100, 124, 150, 180, 200, 219]], 0.0036, 4, 'lunte'))
    form.append(roehre(formen.kurve(np.array([(0, -0.009, 0.092), (0, -0.026, 0.084), (0, -0.044, 0.058), (0, -0.047, 0.026), (0, -0.040, -0.004), (0, -0.018, -0.026)]), 7), 0.0032, 4, 'buegel', False))
    form.append(roehre([(0, 0.0060, 0.555), (0, 0.0060, 0.658), (0, 0.0060, 0.674)], [0.0038, 0.0044, 0.0056], 4, 'stock'))
    form.append(formen.aussen_richten(formen.ringe('korn', np.array([[(0.0018, LAUF_Y + 0.006, z), (0.0018, LAUF_Y + 0.0145, z), (-0.0018, LAUF_Y + 0.0145, z), (-0.0018, LAUF_Y + 0.006, z)] for z in (0.657, 0.667)]), True, True)))
    nah = zusammen('muskete_nah', *form)
    i = [0, 2, 3, 5, 8]
    k4 = [[(b_ * 1.1, o_ + 0.004, z), (b_ * 1.1, u_, z), (-b_ * 1.1, u_, z), (-b_ * 1.1, o_ + 0.004, z)] for z, o_, u_, b_ in ((hz[j], ob_[j], un[j], float(halb(hz[j]))) for j in i)]
    fern = zusammen('muskete_fern', formen.aussen_richten(formen.ringe('schaft', np.array(k4), True, True)), dreh_z([(0.050, 0.0135), (0.690, 0.0110)], 4, (0, LAUF_Y), 'lauf'))
    alle = [schaft, lauf, eisen, stock, lu]
    R, p = in_die_hand([nah, fern, *alle], 'r')
    sichern('m_muskete_form', nah, fern)
    sichern('m_muskete', *alle, R=R, p=p, muendung=MUENDUNG @ R.T + p)


GABEL_OBEN, GABEL_UNTEN = 0.125, -0.660      # Auflage und Spitze, vom Griff aus


def gabel():
    """Stützgabel: Eschenstange, eiserne Gabel zum Auflegen des Laufs, Eisenspitze, Handschlaufe."""
    st = dreh_z([(-0.630, 0.0072), (-0.40, 0.0080), (0.0, 0.0086), (0.070, 0.0080), (0.104, 0.0084)], 40, name='stange')
    fein(st, 2)
    P = szene.punkte(st)
    sk.verschieben(st, 0.0006 * sk.rauschen(P, 40, 2, 3) + 0.0010 * np.exp(-((P[:, 2] + 0.33) / 0.006) ** 2) * sk.weich(P[:, 0], 0, 0.004))
    szene.merkmal(st, 'faser', P)
    szene.merkmal(st, 'tonung', np.ones((len(P), 3)) * (1 - 0.32 * sk.maske_band(P[:, 2], -0.05, 0.06, 0.03))[:, None])
    material.zuweisen(st, material.holz('#8d6a40', 'gabelholz', 0.8, schmutz=0.3))
    ei = [dreh_z([(-0.660, 0.0005), (-0.654, 0.0030), (-0.630, 0.0056), (-0.628, 0.0092), (-0.590, 0.0094), (-0.588, 0.0078)], 32, name='spitze'), dreh_z([(0.064, 0.0088), (0.066, 0.0104), (0.110, 0.0098), (0.120, 0.0050)], 32, name='tuelle')]
    U = -np.array([0, 0, 0.086]) + np.array([(0.030, 0, 0.262), (0.0255, 0, 0.256), (0.0225, 0, 0.240), (0.0170, 0, 0.222), (0.0, 0, 0.212), (-0.0170, 0, 0.222), (-0.0225, 0, 0.240), (-0.0255, 0, 0.256), (-0.030, 0, 0.262)])
    ei.append(formen.schlauch(U, [0.0040, 0.0036, 0.0040, 0.0046, 0.0060, 0.0046, 0.0040, 0.0036, 0.0040], 0.002, 6).netz('gabel', 0.0010))
    e = zusammen('eisen', *ei)
    material.zuweisen(e, material.stahl('#6a665f', 'gabeleisen', rost=0.45, schmutz=0.1))
    L = formen.kurve(np.array([(0.009, 0, 0.056), (0.016, 0.014, 0.040), (0.018, 0.024, 0.000), (0.010, 0.026, -0.040), (0, 0.018, -0.052), (-0.010, 0.022, -0.030), (-0.014, 0.018, 0.020), (-0.009, 0.004, 0.056)]), 160)
    sl = seil(L, 0.0024, 0.009, 'schlaufe', 12)
    wi = sk.wulst(np.stack([np.cos(np.linspace(0, 8 * np.pi, 200)) * 0.0096, np.sin(np.linspace(0, 8 * np.pi, 200)) * 0.0096, np.linspace(0.050, 0.064, 200)], 1), 0.0018, False, 'wicklung')
    s_ = zusammen('schlaufe', sl, wi)
    material.zuweisen(s_, material.leder('#4a2f1c', 'schlaufenleder', schmutz=0.2))
    form = zusammen('gabel_nah', dreh_z([(-0.660, 0.001), (-0.628, 0.0092), (0.0, 0.0088), (0.122, 0.0098)], 6, name='stange', deckel=False), roehre(U[[0, 2, 4, 6, 8]], [0.0044, 0.0044, 0.0062, 0.0044, 0.0044], 5, 'gabel'))
    fern = zusammen('gabel_fern', dreh_z([(-0.660, 0.0110), (0.129, 0.0110)], 3, name='stange', deckel=False), formen.aussen_richten(formen.ringe('gabel', np.array([[(x, -0.006, z), (x, 0.006, z), (x * 0.7, 0.0, z + 0.012)] for x, z in ((-0.028, 0.166), (0.0, 0.122), (0.028, 0.166))]), True, True)))
    alle = [st, e, s_]
    R, p = in_die_hand([form, fern, *alle], 'l')
    sichern('m_gabel_form', form, fern)
    sichern('m_gabel', *alle, R=R, p=p)


BAUEN = ['hut', 'feder', 'hose', 'wams', 'fluegel', 'bandelier', 'kragen', 'manschetten', 'binde', 'tasche', 'muskete', 'gabel']


# ---- leichte Fassung ----
EXTRA = dict(muskete=48, gabel=26, feder=46, hut=72, binde=60)
FERN = 780
LOSE = ('muskete', 'gabel')      # bleiben eigene Teile im Modell; werfen keinen festen Schatten
NACHDRUECKEN = dict(nah=[], fern=[('binde', 'figur', 0.006)])
SCHICHT = [('binde', 'bandelier', 0.004), ('binde', 'schoesse', 0.004), ('binde', 'koller', 0.004), ('kragen', 'bandelier', 0.002), ('kragen', 'koller', 0.004), ('bandelier', 'koller', 0.003), ('bandelier', 'schoesse', 0.003), ('kragen', 'kollerarm_l', 0.004), ('kragen', 'kollerarm_r', 0.004),
           ('fluegel_l', 'kollerarm_l', 0.002), ('fluegel_r', 'kollerarm_r', 0.002), ('kollerarm_l', 'koller', 0.004), ('kollerarm_r', 'koller', 0.004), ('kragen', 'kopf', 0.003), ('koller', 'kopf', 0.004), ('schoesse', 'hose', 0.005), ('hose', 'struempfe', 0.004), ('schuhe', 'struempfe', 0.003),
           ('manschette_l', 'kollerarm_l', 0.002), ('manschette_r', 'kollerarm_r', 0.002), ('manschette_l', 'hand_l', 0.002), ('manschette_r', 'hand_r', 0.002)]


def flaschen_gewichte(P, W, namen):
    return T.platte_gewichte(P, W, namen)


def anhaengen(K, arm):
    """Riemen und Fläschchen bewegen sich genau wie das Wams darunter; jedes Fläschchen als ein festes Stück."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    D = szene.dreiecke(K['koller'])
    P, W = szene.punkte(K['koller']), skelett.lesen(K['koller'], arm)
    G = [(u, v, 1 - u - v) for u in np.arange(0, 1.01, 0.25) for v in np.arange(0, 1.01 - u, 0.25)]
    baum = cKDTree(np.concatenate([sum(P[D[:, i]] * g[i] for i in range(3)) for g in G]))
    WW = np.concatenate([sum(W[D[:, i]] * g[i] for i in range(3)) for g in G])

    def vom_wams(Q):
        d, i = baum.query(Q, k=4)
        g = 1 / (d + 1e-4)
        return (WW[i] * (g / g.sum(1, keepdims=True))[..., None]).sum(1)
    # unter der Leibbinde geht der Riemen genau mit ihr und liegt tief genug, damit er beim Laufen nicht durchsticht
    Q, B, WB = szene.punkte(K['bandelier']), szene.punkte(K['binde']), skelett.lesen(K['binde'], arm)
    k = sk.weich(Q[:, 2], 0.645, 0.622)[:, None]
    skelett.setzen(K['bandelier'], arm, vom_wams(Q) * (1 - k) + WB[cKDTree(B).query(Q)[1]] * k)
    innen = (Q - [0, -0.010, 0]) * [1, 1, 0]
    szene.setze_punkte(K['bandelier'], Q - innen / np.linalg.norm(innen, axis=1)[:, None] * 0.006 * k)
    # Beutel und Horn dicht an den Schoß, der Halter bis an die Leibbinde
    Q = szene.punkte(K['tasche'])
    szene.setze_punkte(K['tasche'], Q + np.outer(0.009 + 0.011 * sk.weich(Q[:, 2], 0.560, 0.600), [1, 0.12, 0]))
    Q, E = szene.punkte(K['flaschen']), szene.kanten(K['flaschen'])
    n, nr = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(Q), len(Q))), False)
    W1 = vom_wams(np.stack([Q[nr == k].mean(0) for k in range(n)]))
    skelett.setzen(K['flaschen'], arm, W1[nr])


def fluegel_gewichte(P, W, namen):
    """Schulterwulst: oben fest an der Schulter, geht beim Heben des Arms halb mit."""
    s = 'l' if P[:, 0].mean() > 0 else 'r'
    Z = np.zeros_like(W)
    for k, a in (('brust', 0.42), ('schulter_' + s, 0.36), ('oberarm_' + s, 0.22)):
        Z[:, namen.index(k)] = a
    return Z


def TEILE():
    return [
        dict(name='kopf', form=T.kopf_form(0.735), fein=[('m_kopf', n) for n in ('kopf', 'haare', 'brauen', 'augapfel_l', 'augapfel_r')], nah=900, schnittmuster=T.kopf_schnitt, bild=1.3, bildteil=T.GESICHT,
             unter=['koller'], weg=T.unter_stoff, tiefe=0.03, rand=12, wichtig=T.kopf_wichtig, gewichte=T.kopf_gewichte, kaefig=0.013, umgebung=['kragen', 'koller']),
        dict(name='hut', fertig=True, form=[('m_hut_form', 'hut')], fein=[('m_hut', n) for n in ('hut', 'kordel', 'schliesse')], nah=640, stuecke=6, knochen='hut', kaefig=0.005, umgebung=[]),
        dict(name='feder', fertig=True, form=[('m_feder_form', 'feder')], fein=[('m_feder', 'feder')], nah=172, stuecke=5, bild=0.8, knochen='feder', kaefig=0.010, umgebung=[]),
        dict(name='kragen', fertig=True, form=[('m_kragen_form', 'kragen')], fein=[('m_kragen', 'kragen'), ('m_kragen', 'kordeln')], nah=160, stuecke=2, weit=0.02, gewichte=T.nur_rumpf, umgebung=['kopf']),
        dict(name='koller', form=T.geglaettet(('s_koller_roh', 'koller'), 4), fein=[('m_wams', 'koller'), ('m_wams', 'knoepfe')], nah=384, stuecke=3, weg=lambda c: (np.abs(c[:, 0]) > 0.118) | (c[:, 2] < 0.600), weit=0.02, saum=0.006, gewichte=T.koller_gewichte, umgebung=['kragen', 'bandelier', 'binde']),
        dict(name='kollerarm_l', fertig=True, form=[('s_kollerarm_form', 'kollerarm_l')], fein=[('m_wams', 'koller')], nah=240, stuecke=2, kaefig=0.012, gewichte=T.kollerarm_gewichte, umgebung=[]),
        dict(name='kollerarm_r', fertig=True, form=[('s_kollerarm_form', 'kollerarm_r')], fein=[('m_wams', 'koller')], nah=240, stuecke=2, kaefig=0.012, gewichte=T.kollerarm_gewichte, umgebung=[]),
        dict(name='fluegel_l', fertig=True, form=[('m_fluegel_form', 'fluegel_l')], fein=[('m_fluegel', 'fluegel')], nah=144, stuecke=2, kaefig=0.006, gewichte=fluegel_gewichte, umgebung=[], bild=0.7),
        dict(name='fluegel_r', fertig=True, form=[('m_fluegel_form', 'fluegel_r')], fein=[('m_fluegel', 'fluegel')], nah=144, stuecke=2, kaefig=0.006, gewichte=fluegel_gewichte, umgebung=[], bild=0.7),
        dict(name='schoesse', fertig=True, form=[('s_schoesse_form', 'schoesse')], fein=[('m_schoesse', 'schoesse')], nah=160, stuecke=5, weit=0.03, kaefig=0.016, gewichte=T.schoss_gewichte, umgebung=['binde']),
        dict(name='bandelier', fertig=True, form=[('m_bandelier_form', 'bandelier')], fein=[('m_bandelier', n) for n in ('bandelier', 'nieten', 'schnuere')], nah=104, stuecke=2, gewichte=T.koller_gewichte, kaefig=0.004, umgebung=['kragen', 'flaschen']),
        dict(name='flaschen', fertig=True, form=[('m_bandelier_form', 'flaschen')], fein=[('m_bandelier', 'flaschen'), ('m_bandelier', 'schnuere')], nah=FLASCHEN * 34, stuecke=FLASCHEN, gewichte=flaschen_gewichte, kaefig=0.004, bild=1.1, glatt=0, umgebung=['koller', 'bandelier']),
        dict(name='binde', fertig=True, form=[('m_binde_form', 'binde')], fein=[('m_binde', 'binde'), ('m_binde', 'fransen')], nah=280, stuecke=6, weit=0.04, gewichte=binde_gewichte, kaefig=0.007, umgebung=[]),
        dict(name='tasche', fertig=True, form=[('m_tasche_form', 'tasche')], fein=[('m_tasche', n) for n in ('beutel', 'klappe', 'beutelknopf', 'halter', 'horn', 'hornschnur')], nah=172, stuecke=10, gewichte=tasche_gewichte, kaefig=0.006, umgebung=[]),
        dict(name='hose', form=T.hose_mit_futter, fein=[('m_hose', 'hose')], nah=300, stuecke=5, unter=['schoesse'], weg=lambda c: c[:, 2] > 0.535, umgebung=['schoesse'], tiefe=0.03, rand=6, weit=0.03, kaefig=0.012, gewichte=T.hose_gewichte, schnitt=T.hose_schmal),
        dict(name='struempfe', form=[('a_strumpf_roh', 'strumpf')], fein=[('m_strumpf', 'strumpf')], nah=132, stuecke=4, bild=0.7, unter=['schuhe'], tiefe=0.03, rand=5),
        dict(name='schuhe', form=T.gefuellt([('a_schuhe', n) for n in ('schuh_l', 'sohle_l', 'schuh_r', 'sohle_r')]), fein=[('a_schuhe', n) for n in ('schuh_l', 'sohle_l', 'schuh_r', 'sohle_r')], nah=360, wichtig=T.schuh_wichtig, stuecke=8, bild=0.8, kaefig=0.010),
        dict(name='manschette_l', fertig=True, form=[('m_manschetten_form', 'manschette_l')], fein=[('m_manschetten', 'manschette_l')], nah=60, stuecke=2, knochen='unterarm_l', kaefig=0.006, umgebung=[]),
        dict(name='manschette_r', fertig=True, form=[('m_manschetten_form', 'manschette_r')], fein=[('m_manschetten', 'manschette_r')], nah=60, stuecke=2, knochen='unterarm_r', kaefig=0.006, umgebung=[]),
        dict(name='hand_l', form=T.hand_form('l', 1.62), fein=[('m_haende', 'hand_l')], nah=220, stuecke=4, bild=1.1, kaefig=0.006, glatt=0, umgebung=[]),
        dict(name='hand_r', form=T.hand_form('r', 1.62), fein=[('m_haende', 'hand_r')], nah=220, stuecke=4, bild=1.1, kaefig=0.006, glatt=0, umgebung=[]),
        dict(name='muskete', fertig=True, form=[('m_muskete_form', 'muskete_nah')], fein=[('m_muskete', n) for n in ('schaft', 'lauf', 'eisen', 'ladestock', 'lunte')], nah=420, stuecke=16, knochen='werkzeug_r', kaefig=0.004, bild=0.9, umgebung=[]),
        dict(name='gabel', fertig=True, form=[('m_gabel_form', 'gabel_nah')], fein=[('m_gabel', n) for n in ('stange', 'eisen', 'schlaufe')], nah=120, stuecke=5, knochen='werkzeug_l', kaefig=0.004, bild=0.7, umgebung=[]),
    ]


def binde_gewichte(P, W, namen):
    """Um die Taille fest an der Hüfte, die hängenden Enden schwingen mit dem linken Schoß."""
    k = (T._schwung(P) * (P[:, 2] < 0.570))[:, None]
    Z = np.zeros_like(W)
    Z[:, namen.index('oberschenkel_l')] = 1
    return T.nur_huefte(P, W, namen) * (1 - k) + Z * k


def tasche_gewichte(P, W, namen):
    """Beutel und Horn liegen auf dem rechten Schoß und gehen als Ganzes genau mit ihm; Halter und Schnur stecken oben fest in der Leibbinde."""
    m = P[P[:, 2] < 0.565].mean(0)[None]
    k = sk.weich(P[:, 2], 0.560, 0.594)[:, None]
    return np.repeat(T.schoss_gewichte(m, np.zeros((1, len(namen))), namen), len(P), 0) * (1 - k) + T.nur_huefte(P, W, namen) * k


BESITZER = ('feder', 'binde', 'hose')


def strumpf():
    o = holen('a_strumpf')['strumpf']
    material.zuweisen(o, material.wolle(FARBE['strumpf'], 'strumpfwolle', schmutz=0.35, muster=0.7))
    sichern('m_strumpf', o)


BAUEN.append('strumpf')


def bewegungen(arm, so):
    import schuetzen_bewegungen as B
    return B.musketier(arm, so)


def meta():
    import schuetzen_bewegungen as B
    return B.meta_musketier()


def stirn_frei(o):
    """Haare, die unter der Krempe in die Stirn hängen, weglassen: aus der Nähe wirken sie sonst wie ein gezackter Rand.
    Der Schnurrbart (weiter unten) gehört zum selben Teil und bleibt."""
    import bmesh
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    P, E = szene.punkte(o), szene.kanten(o)
    _, nr = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(P), len(P))), False)
    vorn = (P[:, 1] < -0.058) & (P[:, 2] > 0.928) & (P[:, 2] < 0.952) & (np.abs(P[:, 0]) < 0.050)
    weg = np.zeros(nr.max() + 1, bool)
    weg[nr[vorn]] = True
    b = bmesh.new()
    b.from_mesh(o.data)
    b.verts.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(weg[nr])], context='VERTS')
    b.to_mesh(o.data)
    b.free()
    print('Stirnhaare weggelassen:', int(weg.sum()), 'von', len(weg), flush=True)


def haare_ordnen(P):
    """Schulterlange Haare fallen schwer an Hals und Kragen herab, statt abzustehen."""
    q = P.copy()
    m = np.array([0, 0.004])
    d = P[:, :2] - m
    r = np.hypot(d[:, 0], d[:, 1])
    w = np.arctan2(d[:, 0], d[:, 1])                  # 0 = Nacken
    grenze = np.interp(P[:, 2], [0.80, 0.845, 0.88, 0.92, 0.95], [0.060, 0.060, 0.064, 0.071, 0.075]) * (1 - 0.08 * np.abs(np.sin(w)))
    f = np.where(r > grenze, (grenze + 0.22 * (r - grenze)) / np.maximum(r, 1e-6), 1)
    k = sk.weich(P[:, 1], -0.060, -0.030)
    q[:, :2] = m + d * (1 + (f - 1) * k)[:, None]
    return q


def scheitel(L):
    """Kopfhaut in Haarfarbe malen, so weit das Haar reicht: Fällt der Hut ab, sieht man zwischen den Strähnen keine nackte Haut."""
    import alltag_kopf as A
    o, a = L['kopf'], A.ART[KZ]
    Q = K.kopfmass()[1](szene.punkte(o))
    x, y, z = np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]
    linie = np.interp(y, [-0.085, -0.055, -0.040, -0.022, 0.004, 0.02, 0.03], [0.972, 0.962, 0.945, 0.925, 0.895, 0.876, 0.872])
    k = sk.weich(z, linie - 0.004, linie + 0.004) * (1 - sk.maske_kugel(np.c_[x, y, z], (0.052, -0.011, 0.916), (0.016, 0.018, 0.024), 0.7))
    # Strähnen als feine Rillen, vom Wirbel nach außen gekämmt
    w = np.arctan2(Q[:, 0], Q[:, 1] - 0.020)
    r = np.hypot(Q[:, 0], Q[:, 1] - 0.020)
    str_ = sk.rauschen(np.c_[np.cos(w) * 0.05, np.sin(w) * 0.05, r * 0.10 + z * 0.10], 420, 3, 4)
    sk.verschieben(o, k * sk.weich(z, 0.945, 0.965) * (0.0010 + 0.0011 * str_))
    k = k[:, None]
    lin = lambda h: (np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2  # noqa: E731
    dunkel = lin(a['haar']) / lin(a['haut']) * (0.70 + 0.55 * str_)[:, None]
    szene.merkmal(o, 'tonung', A._ton(o) * (1 - k) + dunkel * k)
    print('Kopfhaut in Haarfarbe:', round(float((k > 0.5).mean()), 3), flush=True)
