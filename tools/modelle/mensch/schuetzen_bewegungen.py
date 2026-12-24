"""Bewegungen von Musketier und Kanonier. Muskete und Ladestock folgen der rechten Hand, Stützgabel und Luntenstock der linken.
Alle Punkte in Figur-Achsen: x zu seiner Linken, −y nach vorn, z nach oben, Figur 1 hoch."""
import os
import numpy as np
import bewegungen as be
from lib import bewegung as bw
from lib.bewegung import dreh, verlauf
from bewegungen import beine, e, freibahn, gang, griffe, rahmen, um_achse

HIER = os.path.dirname(os.path.abspath(__file__))
plus = lambda d, **w: {k: tuple(np.add(d[k], w.get(k, (0, 0, 0)))) for k in d}  # noqa: E731
oben = lambda p: [round(float(p[0]), 4), round(float(p[2]), 4), round(float(-p[1]), 4)]  # noqa: E731      Achsen der fertigen Datei


class Bew(be.Bew):
    """Zusätzlich: welt = {knochen: f(phase, D, H) → (Drehung, Ort) oder None} – ein Knochen löst sich vom Körper (Hut fällt herunter)."""
    welt = {}
    pol_anfang = {}

    def werkzeug(self, seite, schluessel, **kw):
        if self.schleife:      # Phase 1 ist wieder Phase 0
            schluessel = {p: v for p, v in schluessel.items() if p < 1}
        return super().werkzeug(seite, schluessel, **kw)

    def _loese_arm(self, ph, R, D, H, h):
        """Der Unterarm nimmt einen Teil der Handdrehung mit. Dreht die Hand über 180° hinaus, bleibt er auf seinem Weg, statt umzuklappen."""
        if h[0] == 'W' and h[1] in self.pol_anfang:      # Ellbogenrichtung wandert von der Ausgangshaltung zur neuen
            a, bis = self.pol_anfang[h[1]]
            k = be.bw_weich(ph, 0.0, bis)
            h = (*h[:3], np.asarray(a, float) * [1 if h[1] == 'l' else -1, 1, 1] * (1 - k) + h[3] * k, *h[4:])
        super()._loese_arm(ph, R, D, H, h)
        if h[0] != 'W':
            return
        s, w = h[1], self.protokoll[-1][2]
        vor = self.__dict__.setdefault('_armweg', {}).get(s)
        if vor is not None and vor[0] < ph:
            um = 360 * round((vor[1] - w) / 360)
            if um:
                r, u, k = self.rig, self.rig.nr[f'unterarm_{s}'], self.rig.nr[f'hand_{s}']
                Dk, b0 = D[k].copy(), r.kopf[k] - r.kopf[u]
                self._setze(R, D, u, D[u] @ um_achse(b0, np.radians(um * h[6])))
                self._setze(R, D, k, Dk)
                w += um
        self._armweg[s] = (ph, w)

    def rechne(self):
        aus = super().rechne()
        r = self.rig
        for j, (R, t) in enumerate(aus):
            for k, f in self.welt.items():
                D, H = r.rechne(R, t)
                z = f(j / self.bilder, D, H)
                if z is None:
                    continue
                i, el = r.nr[k], r.eltern[r.nr[k]]
                R[i] = D[el].T @ z[0]
                t[i] = D[el].T @ (np.asarray(z[1]) - H[el]) - (r.kopf[i] - r.kopf[el])
        return aus


def neu(G):
    def f(*a, **k):
        b = Bew(*a, **k)
        b.griffe = G
        b.welt = {}
        return b
    return f


def ort(b, ph, knochen):
    """Lage eines Knochens zu einer Phase (für Mündung und Glut)."""
    R, t = b.rechne()[round(ph * b.bilder)]
    D, H = b.rig.rechne(R, t)
    return H[b.rig.nr[knochen]]


def wege(rig, seite, tritte, hub=0.045):
    """Freie Schritte: tritte = [(phase_auf, phase_ab, dx, dy, grad)] nacheinander; davor und dazwischen steht der Fuß fest.
    Der erste Eintrag ist der Ausgangsstand (0, 0, dx, dy, grad)."""
    fu, ze = f'fuss_{seite}', f'zehen_{seite}'
    kn = rig.kopf[rig.nr[ze]]

    def bahn(ph):
        ph = float(np.clip(ph, 0, 1))
        jetzt = tritte[0]
        for tr in tritte[1:]:
            if ph >= tr[1]:
                jetzt = tr
            elif ph > tr[0]:
                u = (ph - tr[0]) / (tr[1] - tr[0])
                w = u * u * (3 - 2 * u)
                a = np.array(jetzt[2:4]) * (1 - w) + np.array(tr[2:4]) * w
                g = jetzt[4] * (1 - w) + tr[4] * w
                vor = 1 if tr[3] < jetzt[3] else -0.7
                # Ferse löst sich zuerst, die Spitze setzt fast flach auf
                kipp = vor * (26 * np.exp(-((u - 0.16) / 0.15) ** 2) - 12 * np.exp(-((u - 0.80) / 0.16) ** 2))
                h = hub * np.sin(np.pi * u) ** 0.6 + abs(kipp) * 0.0015
                Z = dreh(0, g, 0)
                return {fu: Z @ dreh(kipp), ze: Z @ dreh(kipp)}, ze, kn, kn + [a[0], a[1], h]
        Z = dreh(0, jetzt[4], 0)
        return {fu: Z, ze: Z}, ze, kn, kn + [jetzt[2], jetzt[3], 0]
    return bahn


def huelle(kz, teile):
    """Punkte des Rumpfs mit Gewichten: sie dürfen beim Sturz nicht in den Boden sinken."""
    from stoffe import holen, szene
    from lib import skelett
    L = holen(f'{kz}_leicht_nah')
    sk2 = L['skelett']
    N = skelett.namen(sk2)
    P, W = [], []
    for n, o in L.items():
        if n.split('_nah')[0] in teile:
            p, w = szene.punkte(o), skelett.lesen(o, sk2)
            q = w[:, [N.index(k) for k in ('huefte', 'bauch', 'brust', 'hals', 'kopf')]].sum(1) > 0.7
            P.append(p[q])
            W.append(w[q])
    for o in L.values():
        szene.loeschen(o)
    return np.concatenate(P), np.concatenate(W)


def stab(tip, hand_xy, laenge):
    """Aufgestellter Stab: Spitze am Boden (oder leicht darüber), Hand über hand_xy → (Griffpunkt, Richtung nach oben)."""
    d = np.array(hand_xy, float) - tip[:2]
    z = tip[2] + np.sqrt(laenge ** 2 - d @ d)
    p = np.array([*hand_xy, z])
    return p, (p - tip) / laenge


def sturz(rig, so, Neu, G, anfang, fuss, liegen, rechts, links, pole, spiegel=False, name='fallen'):
    """Getroffen: taumelt zurück, die Knie geben nach, sitzt auf, rollt auf den Rücken und bleibt liegen. spiegel = dreht sich zur anderen Seite."""
    m = -1 if spiegel else 1
    n_ = lambda *w: (w[0], m * w[1], m * w[2])  # noqa: E731
    b = Neu(rig, name, 1.7, schleife=False)
    b.weich = False
    b.absenken = False
    b.extra = dict(luft=True)        # Sturz: die Füße verlassen ihren Platz (Hinweis für den Prüfer)
    b.liegen = (*liegen, 0.50)
    b.federn = verlauf({0.0: 0.0, 0.44: 0.0, 0.53: 0.030, 0.60: 0.022, 0.69: 0.004, 0.745: 0.010, 0.80: 0.0, 1.0: 0.0}, False, False)
    HY = 0.150
    b.pose(0.00, {'huefte': anfang[0]}, **anfang[1])
    b.pose(0.09, {'huefte': (m * 0.010, 0.048, -0.040)}, huefte=n_(-8, -12, 0), bauch=n_(-7, 0, 0), brust=n_(-13, 14, 2), hals=n_(6, 0, 0), kopf=n_(16, 6, 0), schulter_r=(0, 0, 8), schulter_l=(0, 0, -8))
    b.pose(0.26, {'huefte': (0.000, 0.105, -0.150)}, huefte=n_(-10, -10, -2), bauch=n_(5, 0, -2), brust=n_(10, 6, -2), hals=n_(10, 2, 0), kopf=n_(16, 6, 0))
    b.pose(0.44, {'huefte': (m * -0.006, HY - 0.012, -0.360)}, huefte=n_(-26, -10, -3), bauch=n_(10, 0, -2), brust=n_(14, 2, -2), hals=n_(12, 0, 0), kopf=n_(16, 0, 0))
    b.pose(0.58, {'huefte': (m * -0.010, HY, -0.450)}, huefte=n_(-64, -10, -2), bauch=n_(6, 0, -1), brust=n_(10, 0, -2), hals=n_(12, 0, 0), kopf=n_(16, 6, 0))
    ENDE = dict(huefte=n_(-86, -10, 0), bauch=n_(-1, 0, -2), brust=n_(-1, 3, -3), schulter_r=(0, 0, 0), schulter_l=(0, 0, 0))
    L = {'huefte': (m * -0.010, HY, -0.455)}
    b.pose(0.70, L, **ENDE, hals=n_(4, 6, 0), kopf=n_(3, 12, 0))
    b.pose(0.76, L, **plus(ENDE, brust=(4, 0, 0)), hals=n_(6, 12, 0), kopf=n_(7, 22, 0))
    b.pose(0.84, L, **ENDE, hals=n_(2, 15, 0), kopf=n_(1, 32, 0))
    b.pose(1.00, L, **ENDE, hals=n_(2, 16, 0), kopf=n_(0, 35, 0))
    b.pol_anfang = dict(r=(pole[0], 0.36), l=(pole[1], 0.36))
    b.werkzeug('r', rechts, pol=(0.7, -0.1, -0.7), ruhe=G['r'])
    b.werkzeug('l', links, pol=(0.7, -0.1, -0.7), ruhe=G['l'])
    # ein Bein bleibt angewinkelt stehen, das andere rutscht nach vorn und liegt gestreckt
    st, li = ('l', 'r') if m == 1 else ('r', 'l')
    x = lambda v: np.array([m * v[0], v[1], v[2]], float)  # noqa: E731
    fs, fl = rig.kopf[rig.nr['fuss_' + st]], rig.kopf[rig.nr['fuss_' + li]]
    zs, zl = rig.kopf[rig.nr['zehen_' + st]], rig.kopf[rig.nr['zehen_' + li]]

    def knoechel(f0, z0, f):          # Knöchel, wenn der Fuß wie in „stehen“ um die Zehen gedreht steht
        R = dreh(0, f[2], 0)
        return z0 + [f[0], f[1], 0] + R @ (f0 - z0), R
    ks, Rs = knoechel(fs, zs, fuss[st])
    kl, Rl = knoechel(fl, zl, fuss[li])
    k2 = np.array([ks[0] + m * 0.030, -0.150, fs[2]])
    Rz = lambda g: dreh(0, m * g, 0)  # noqa: E731
    b.fuss(f'oberschenkel_{st}', f'unterschenkel_{st}', [f'fuss_{st}', f'zehen_{st}'], freibahn(rig, st, {
        0.0: (ks, Rs, 0), 0.10: (ks, Rs, 0), 0.20: ((ks + k2) / 2 + [0, 0, 0.030], Rs @ dreh(-14), 0), 0.30: (k2, Rz(12), 0), 0.60: (k2, Rz(12), 0), 0.70: (k2 + [0, 0, 0.012], Rz(14) @ dreh(-9), 0), 0.78: (k2, Rz(16), 0), 1.0: (k2, Rz(16), 0)}), (m * 0.10, -1, 0.6))
    LR = Rz(-38) @ dreh(-74)
    ke = x((-0.128, -0.322, 0.047))
    b.fuss(f'oberschenkel_{li}', f'unterschenkel_{li}', [f'fuss_{li}', f'zehen_{li}'], freibahn(rig, li, {
        0.0: (kl, Rl, 0), 0.08: (kl, Rl, 0), 0.20: (kl + x((-0.012, -0.040, 0.030)), Rl @ dreh(16), -16), 0.32: (x((-0.118, -0.050, fl[2])), Rz(-30), 0), 0.44: (x((-0.120, -0.120, fl[2] + 0.008)), Rz(-30) @ dreh(-20), 0),
        0.58: (x((-0.126, -0.255, 0.052)), Rz(-34) @ dreh(-52), 0), 0.70: (ke + [0, 0.004, 0.022], LR, 0), 0.78: (ke, LR, 0), 1.0: (ke, LR, 0)}), (m * -0.10, -1, 0.6))
    B_ = dreh(*n_(-86, -10, 0)).T
    p1, p2 = B_ @ e(x((0.22, -0.3, 1.0))), B_ @ e(x((-0.35, -0.2, 1.0)))
    b.pol_bahn = {f'oberschenkel_{st}': verlauf({0.0: x((0.15, -1, 0)), 0.30: x((0.15, -1, 0)), 0.62: p1, 1.0: p1}, False, False),
                  f'oberschenkel_{li}': verlauf({0.0: x((-0.15, -1, 0)), 0.30: x((-0.15, -1, 0)), 0.62: p2, 1.0: p2}, False, False)}
    return b


# ---------------------------------------------------------------- Musketier
SCHULTER = ((-0.092, -0.140, 0.735), (-0.27, 0.61, 0.745), (0.33, -0.70, 0.62))      # Muskete liegt auf der rechten Schulter, Lauf schräg nach außen (an der Krempe vorbei)
GABEL = 0.660
SPITZE = np.array([0.232, -0.205, 0.0])
G_V = (0.45, -0.89, 0.0)


def musketier(arm, so):
    rig = bw.Rig(arm)
    G = griffe(rig)
    Neu = neu(G)
    B = []
    H0 = {'huefte': (-0.012, 0.004, -0.014)}
    RUMPF = dict(huefte=(1, -6, 2.4), bauch=(1, -1, -1.6), brust=(0.5, 0, -1.8), hals=(0, 3, 0), kopf=(1, 5, 1), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    FU = dict(l=(0.030, -0.040, 12), r=(-0.026, 0.020, -16))
    stehend = lambda: (wege(rig, 'l', [(0, 0, *FU['l'])]), wege(rig, 'r', [(0, 0, *FU['r'])]))  # noqa: E731

    def g_(tip, hand, dz=0.0):
        p, u = stab(np.array(tip, float) + [0, 0, dz], hand, GABEL)
        return tuple(p), tuple(u), G_V
    WACHE_G = g_(SPITZE, (0.214, -0.158))

    # --- stehen: Muskete geschultert, die Gabel wie einen Stock aufgesetzt; Gewicht wandert, Blick geht in die Runde ---
    b = Neu(rig, 'stehen', 6.0)
    b.pose(0.00, H0, **RUMPF)
    b.pose(0.16, {'huefte': (-0.016, 0.005, -0.0135)}, **plus(RUMPF, brust=(-2.4, 1, 0), hals=(0, 4, 0), kopf=(-2, 11, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.0)))
    b.pose(0.32, {'huefte': (-0.014, 0.004, -0.0145)}, **plus(RUMPF, brust=(0.8, 2, 0), hals=(0, 6, 0), kopf=(1, 16, 0)))
    b.pose(0.50, {'huefte': (0.004, 0.000, -0.0140)}, **plus(RUMPF, huefte=(0, 2, -2.6), bauch=(0, 0, 1.8), brust=(-2.0, -1, 2.0), hals=(0, -4, 0), kopf=(0, -9, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.0)))
    b.pose(0.66, {'huefte': (0.010, -0.001, -0.0150)}, **plus(RUMPF, huefte=(0, 3, -3.4), bauch=(0, 0, 2.4), brust=(1.0, -2, 2.4), hals=(0, -9, 0), kopf=(2, -20, 1)))
    b.pose(0.84, {'huefte': (0.000, 0.002, -0.0140)}, **plus(RUMPF, huefte=(0, 1, -1.6), bauch=(0, 0, 1.0), brust=(-1.8, -1, 1.2), hals=(0, -4, 0), kopf=(0, -9, 0), schulter_l=(0, 0, -2.0), schulter_r=(0, 0, 1.6)))
    b.werkzeug('r', {0.0: SCHULTER}, pol=(0.35, 0.3, -1), an='brust', ruhe=G['r'])
    b.werkzeug('l', {0.0: WACHE_G, 0.32: g_(SPITZE, (0.206, -0.166)), 0.66: g_(SPITZE, (0.222, -0.156))}, pol=(0.8, 0.6, -0.5), ruhe=G['l'])
    b.pose(0.0, feder=(0, 0, 0))
    b.pose(0.35, feder=(3, 0, 1.5))
    b.pose(0.7, feder=(-2, 0, -1.5))
    beine(b, rig, *stehend())
    B.append(b)

    # --- gehen: Marsch, die Gabel wird bei jedem zweiten Schritt aufgesetzt und schiebt mit ---
    W = 0.80
    b = Neu(rig, 'gehen', 1.06, W)
    b.halbschritt(0.0, {'huefte': (0, 0, -0.016)}, huefte=(3, -6, 1.0), bauch=(1, 3, 0), brust=(1, 6, -1), hals=(-1, -2, 0), kopf=(-2, -2, 0))
    b.halbschritt(0.14, {'huefte': (0.007, 0, -0.012)}, huefte=(4, -3, -2.7), bauch=(1, 2, 1.7), brust=(2, 4, 1), hals=(-2, -2, 0.5), kopf=(-2, -1, 0))
    b.halbschritt(0.30, {'huefte': (0.010, 0, 0.004)}, huefte=(3, 2, -2.2), bauch=(1, -1, 1.7), brust=(1, -2, 1), hals=(-1, 1, 0), kopf=(-2, 0.5, 0))
    b.pose(0.10, feder=(-7, 0, 0))
    b.pose(0.35, feder=(5, 0, 2))
    b.pose(0.60, feder=(-7, 0, 0))
    b.pose(0.85, feder=(5, 0, -2))
    b.werkzeug('r', {0.0: SCHULTER}, pol=(0.35, 0.3, -1), an='brust', ruhe=G['r'])
    AUF, AB = 0.46, 0.92          # Gabel steht (mit dem rechten Fuß), dazwischen schwingt sie nach vorn
    y0 = -0.335
    K = {}
    for ph in np.linspace(0, 1, 25)[:-1]:
        x = (ph - AUF) % 1.0
        d = AB - AUF
        hand_y = -0.165 - 0.060 * np.cos(2 * np.pi * (ph - AUF - 0.02))
        if x <= d:
            tip = (0.205, y0 + W * x, 0.0)
        else:
            u = (x - d) / (1 - d)
            w = u * u * (3 - 2 * u)
            tip = (0.205 + 0.045 * np.sin(np.pi * u), y0 + W * d * (1 - w), 0.075 * np.sin(np.pi * u) ** 0.7)
        K[float(ph)] = g_(tip[:2] + (0.0,), (0.212, hand_y), tip[2])
    b.werkzeug('l', K, pol=(0.8, 0.6, -0.5), ruhe=G['l'])
    gang(b, rig, so, W, spur=0.046, stand=0.61, hub=0.046)
    B.append(b)

    # --- laufen: Sturmschritt, Muskete schräg vor dem Leib in der rechten Hand, Gabel in der linken mitgetragen ---
    W = 1.52
    b = Neu(rig, 'laufen', 0.76, W, luft=True)      # Flugphase: kurz sind beide Füße in der Luft
    b.halbschritt(0.0, {'huefte': (0, -0.02, -0.030)}, huefte=(9, -11, 0.5), bauch=(3, 5, 0), brust=(5, 10, -1), hals=(-6, -3, 0), kopf=(-8, -2, 0))
    b.halbschritt(0.12, {'huefte': (0.006, -0.02, -0.046)}, huefte=(11, -7, -3.0), bauch=(4, 4, 2), brust=(6, 7, 1), hals=(-7, -2, 0.5), kopf=(-9, -2, 0))
    b.halbschritt(0.30, {'huefte': (0.004, -0.02, 0.004)}, huefte=(8, 5, -1.0), bauch=(3, -1, 1), brust=(4, -3, 1), hals=(-5, 0, 0), kopf=(-7, 0, 0))
    b.halbschritt(0.42, {'huefte': (0.000, -0.02, 0.012)}, huefte=(8, 0, 0), bauch=(3, 0, 0), brust=(4, 2, 0), hals=(-5, 0, 0), kopf=(-7, 0, 0))
    for ph, w in ((0.05, -10), (0.30, 9), (0.55, -10), (0.80, 9)):
        b.pose(ph, feder=(w, 0, 0))
    q = lambda dy, dz: ((-0.205, -0.075 + dy, 0.575 + dz), (0.20, -0.72, 0.66), (0.05, -0.66, -0.75))  # noqa: E731
    b.werkzeug('r', {0.0: q(-0.050, 0.030), 0.25: q(0.0, -0.005), 0.5: q(0.055, 0.012), 0.75: q(0.0, -0.005)}, pol=(0.45, 1.0, -0.3), ruhe=G['r'])
    q2 = lambda dy, dz: ((0.225, -0.080 + dy, 0.590 + dz), (0.05, -0.86, 0.50), (0.05, -0.50, -0.86))  # noqa: E731
    b.werkzeug('l', {0.0: q2(0.070, 0.012), 0.25: q2(0.0, -0.005), 0.5: q2(-0.075, 0.040), 0.75: q2(0.0, -0.005)}, pol=(0.45, 1.0, -0.3), ruhe=G['l'])
    gang(b, rig, so, W, spur=0.036, stand=0.36, hub=0.105, auftritt=-8, abdruck=52, mitte=-0.02)
    B.append(b)

    # --- schiessen: Gabel vor, Muskete auflegen, zielen, Schuss, Rückstoß, absetzen, Ladung einrütteln, schultern ---
    D = 2.0
    TR = 0.95 / D
    b = Neu(rig, 'schiessen', D)
    b.weich = False
    b.pose(0.00, H0, **RUMPF)
    b.pose(0.13, {'huefte': (-0.006, 0.000, -0.026)}, **plus(RUMPF, huefte=(2, -12, -1), brust=(3, -8, 0), hals=(0, 6, 0), kopf=(3, 9, 0)))
    ZIEL = dict(huefte=(5, -30, 0), bauch=(4, -7, 0), brust=(8, -9, 1.0), hals=(5, 20, -3), kopf=(3, 23, -9), schulter_l=(0, -16, 0), schulter_r=(0, -6, 7))
    b.pose(0.29, {'huefte': (0.000, -0.034, -0.040)}, **plus(ZIEL, kopf=(-3, -2, 5), brust=(-2, 0, 0)))
    b.pose(0.38, {'huefte': (0.000, -0.040, -0.042)}, **ZIEL)
    b.pose(TR, {'huefte': (0.000, -0.041, -0.042)}, **plus(ZIEL, brust=(0.8, 0, 0)))
    b.pose(TR + 0.030, {'huefte': (-0.004, -0.018, -0.044)}, **plus(ZIEL, huefte=(-4, -5, 0), bauch=(-3, -2, 0), brust=(-9, -6, -1), hals=(-2, 3, 0), kopf=(-6, 5, 2), schulter_r=(0, -10, 5)))
    b.pose(TR + 0.075, {'huefte': (-0.003, -0.020, -0.042)}, **plus(ZIEL, huefte=(-3, -4, 0), bauch=(-2, -1, 0), brust=(-6, -4, -1), hals=(-2, 3, 0), kopf=(-4, 5, 3), schulter_r=(0, -6, 3)))
    b.pose(0.615, {'huefte': (0.000, -0.024, -0.034)}, huefte=(3, -22, 0), bauch=(3, -4, 0), brust=(5, -6, 0), hals=(4, 9, 0), kopf=(8, 8, -1), schulter_l=(0, -8, 0), schulter_r=(0, 4, 0))
    b.pose(0.70, {'huefte': (-0.004, -0.012, -0.030)}, huefte=(3, -14, 1), bauch=(4, -3, -1), brust=(8, -5, -1), hals=(7, 4, 0), kopf=(13, 0, 0), schulter_l=(0, -5, 0), schulter_r=(0, 5, 0))
    b.pose(0.80, {'huefte': (-0.008, -0.004, -0.028)}, huefte=(2, -10, 2), bauch=(3, -2, -1), brust=(6, -3, -1), hals=(5, 4, 0), kopf=(9, 2, 0), schulter_l=(0, -2, 0), schulter_r=(0, 3, 2))
    b.pose(0.92, {'huefte': (-0.012, 0.003, -0.016)}, **plus(RUMPF, brust=(-1.5, 0, 0)))
    vr = (0.0, -0.02, -1.0)
    ANL = np.array([-0.082, -0.205, 0.800])
    rauf = ((-0.215, -0.225, 0.720), (-0.12, -0.10, 0.98), (0.25, -0.96, 0.0))        # fast senkrecht vor der rechten Schulter
    port = lambda dz, n=0.0: ((-0.150, -0.232, 0.645 + dz), (0.16, -0.10 - n, 0.98), (0.10, -0.99, 0.0))  # noqa: E731
    # Schulterlage in Figur-Achsen umrechnen: Brust in der Ausgangspose
    Dq = dreh(*RUMPF['huefte']) @ dreh(*RUMPF['bauch']) @ dreh(*RUMPF['brust'])
    t0 = Neu(rig, 'hilfe', 0.1)
    t0.pose(0, H0, **RUMPF)
    R_, t_ = t0.rechne()[0]
    D_, H_ = rig.rechne(R_, t_)
    s0 = (tuple(rig.punkt(D_, H_, 'brust', SCHULTER[0])), tuple(Dq @ e(SCHULTER[1])), tuple(Dq @ e(SCHULTER[2])))
    b.werkzeug('r', {
        0.00: s0,
        0.10: ((-0.165, -0.190, 0.745), (-0.24, 0.22, 0.95), (0.35, -0.92, 0.25)),
        0.19: ((-0.140, -0.235, 0.775), (-0.10, -0.55, 0.83), (0.10, -0.80, -0.55)),
        0.29: (tuple(ANL + [0, -0.010, 0.004]), (-0.01, -0.995, 0.06), (0.02, -0.06, -1.0)),
        0.36: (tuple(ANL), (0.0, -1.0, 0.012), vr),
        TR: (tuple(ANL), (0.0, -1.0, 0.012), vr),
        TR + 0.022: (tuple(ANL + [-0.004, 0.036, 0.010]), (-0.01, -0.985, 0.150), (0.0, -0.15, -0.985)),
        TR + 0.060: (tuple(ANL + [-0.003, 0.026, 0.006]), (-0.01, -0.990, 0.105), (0.0, -0.10, -0.99)),
        TR + 0.105: (tuple(ANL + [0.0, 0.010, -0.004]), (0.0, -0.998, 0.040), vr),
        0.655: ((-0.140, -0.240, 0.700), (0.10, -0.62, 0.78), (0.05, -0.78, -0.62)),
        0.715: port(0.012),
        0.748: port(-0.030, 0.02),
        0.775: port(0.010),
        0.800: port(-0.022, 0.02),
        0.830: port(0.030),
        0.900: ((-0.150, -0.200, 0.735), (-0.18, 0.14, 0.97), (0.33, -0.92, 0.18)),
        0.970: s0, 1.0: s0}, pol=(0.95, 0.25, -0.75), ruhe=G['r'],
               spin={0.0: 0, 0.10: 15, 0.19: 65, 0.29: 118, TR: 120, TR + 0.105: 120, 0.655: 50, 0.715: 8, 0.80: 0, 0.97: 0})      # die Hand greift um: beim Zielen von rechts unten, Ellenbogen gesenkt
    # Gabel: aufheben, vor sich setzen; Auflage genau unter dem Lauf
    S1 = np.array([-0.020, -0.470, 0.0])
    auflage = ANL + np.array([0, -1.0, 0.012]) * 0.155 + [0, 0, -0.012]
    u1 = e(auflage - S1)
    vor = (tuple(auflage - u1 * 0.128), tuple(u1), (0.10, -0.95, -0.2))
    l1 = np.linalg.norm(auflage - S1)
    GABEL_PASST.append(round(float(l1), 4))
    nach = lambda dy, dz: (tuple(np.array(vor[0]) + [0, dy, dz]), vor[1], vor[2])  # noqa: E731
    b.werkzeug('l', {
        0.00: WACHE_G,
        0.12: ((0.165, -0.255, 0.700), (0.02, 0.02, 1.0), (0.35, -0.93, 0.0)),
        0.21: ((0.045, -0.330, 0.705), (-0.02, 0.16, 0.985), (0.18, -0.97, 0.1)),
        0.27: vor, TR: vor, TR + 0.022: nach(0.012, 0.0), TR + 0.075: vor, 0.575: vor,
        0.66: ((0.080, -0.320, 0.695), (0.05, 0.10, 0.99), (0.25, -0.96, 0.0)),
        0.78: ((0.190, -0.215, 0.678), (0.00, 0.02, 1.0), (0.42, -0.90, 0.0)),
        0.88: WACHE_G, 1.0: WACHE_G}, pol=(0.55, 0.5, -0.8), ruhe=G['l'])
    b.pose(0.0, feder=(0, 0, 0))
    b.pose(TR, feder=(0, 0, 0))
    b.pose(TR + 0.03, feder=(14, 0, 0))
    b.pose(TR + 0.10, feder=(-9, 0, 0))
    b.pose(TR + 0.18, feder=(4, 0, 0))
    b.pose(0.80, feder=(0, 0, 0))
    l0, r0 = FU['l'], FU['r']
    beine(b, rig, wege(rig, 'l', [(0, 0, *l0), (0.09, 0.205, -0.006, -0.170, -6), (0.62, 0.745, *l0)]), wege(rig, 'r', [(0, 0, *r0), (0.205, 0.31, -0.012, 0.075, -48), (0.755, 0.875, *r0)], hub=0.03), (0.15, -1, 0), (-0.35, -1, 0))
    b.extra = dict(treffer=round(TR * D, 3))
    M = ort(b, TR, 'muendung')
    b.extra['muendung'] = oben(M)
    B.append(b)

    # --- fallen ---
    LIEGT = ((-0.352, 0.335, 0.044), (-0.36, 0.93, -0.050), (-0.93, -0.37, 0.0))
    LIEGT_G = ((0.345, 0.300, 0.036), (0.16, 0.985, -0.006), (0.98, -0.16, 0.05))
    b = sturz(rig, so, Neu, G, (H0['huefte'], RUMPF), FU, huelle('m', ('kopf', 'kragen', 'koller', 'schoesse')), {
        0.00: s0,
        0.12: ((-0.262, -0.095, 0.732), (-0.30, 0.10, 0.95), (-0.10, -0.98, 0.08)),
        0.30: ((-0.325, 0.020, 0.600), (-0.38, 0.12, 0.92), (-0.70, -0.60, -0.10)),
        0.50: ((-0.350, 0.200, 0.360), (-0.38, 0.40, 0.84), (-0.85, -0.40, -0.10)),
        0.64: ((-0.345, 0.325, 0.150), (-0.37, 0.72, 0.58), (-0.90, -0.40, 0.0)),
        0.71: (LIEGT[0], (-0.36, 0.90, 0.16), LIEGT[2]), 0.76: (LIEGT[0], (-0.36, 0.92, 0.05), LIEGT[2]), 0.82: LIEGT, 1.0: LIEGT}, {
        0.00: WACHE_G,
        0.12: ((0.268, -0.140, 0.725), (0.30, -0.10, 0.95), (0.60, -0.80, 0.0)),
        0.30: ((0.345, 0.000, 0.640), (0.55, 0.25, 0.80), (0.80, -0.55, 0.0)),
        0.50: ((0.360, 0.170, 0.420), (0.45, 0.75, 0.49), (0.86, -0.50, 0.0)),
        0.64: ((0.350, 0.290, 0.180), (0.28, 0.93, 0.22), (0.96, -0.27, 0.05)),
        0.72: ((0.345, 0.300, 0.048), (0.18, 0.98, 0.04), LIEGT_G[2]), 0.80: LIEGT_G, 1.0: LIEGT_G}, ((0.35, 0.3, -1), (0.8, 0.6, -0.5)))
    b.pose(0.0, feder=(0, 0, 0))
    hut_faellt(b)
    B.append(b)
    return B


GABEL_PASST = []


def hut_faellt(b):
    """Der Hut fliegt beim Taumeln vom Kopf, überschlägt sich und bleibt neben der linken Schulter auf der Krempe liegen."""
    from scipy.spatial.transform import Rotation, Slerp
    r = b.rig
    i = r.nr['hut']
    AB, AN, RUHE = 0.20, 0.60, 0.72
    ENDE_P, ENDE_D = np.array([0.235, 0.640, 0.0525]), dreh(0, 60, 0) @ dreh(7, 0, 0) @ dreh(0, 0, 7)
    start = {}

    def f(ph, D, H):
        if ph <= AB:
            return None
        if not start:
            start['D'], start['P'] = D[i].copy(), H[i].copy()
        u = (ph - AB) / (AN - AB)
        D0, P0 = start['D'], start['P']
        if u < 1:
            p = P0 + (ENDE_P - P0) * [u, u, 0]
            p[2] = P0[2] + 0.36 * u - (P0[2] + 0.36 - ENDE_P[2] - 0.004) * u * u      # Wurfbahn
            ueber = Slerp([0, 0.35, 0.72, 1.0], Rotation.from_matrix([D0, D0 @ dreh(-75, 20, 0), D0 @ dreh(-170, 40, 10), ENDE_D @ dreh(-26, 0, 0)]))
            return ueber(min(u, 1)).as_matrix(), p
        v = np.clip((ph - AN) / (RUHE - AN), 0, 1)
        k = -26 * np.exp(-3.2 * v) * np.cos(v * 9.5) * (1 - v)
        return ENDE_D @ dreh(k, 0, 0), ENDE_P + [0, 0, 0.07 * abs(np.sin(np.radians(k)))]
    b.welt = {'hut': f}


def meta_musketier():
    return dict(teile=dict(muskete=['stehen', 'gehen', 'laufen', 'schiessen', 'fallen'], gabel=['stehen', 'gehen', 'laufen', 'schiessen', 'fallen']), anker=['muendung'])


# ---------------------------------------------------------------- Kanonier
KANONE = dict(stehen=(0.56, -0.10), schieben=1.285)      # Radachse des Geschützes, vom Kanonier aus (links, vorn) bzw. Abstand nach vorn beim Schieben
ROHR_Z, MUND_Y, LOCH = 0.462, -0.590, (0.0, 0.205, 0.530)


def griffe_kanone(heben):
    """Griffpunkte der Schubstangen am Geschütz bei angehobenem Schwanz, vom Kanonier aus (links, rechts) und Richtung der Stange."""
    import sys
    sys.path.insert(0, os.path.join(HIER, '..', 'kanone'))
    from form import GRIFF, RAD_R
    R = dreh(heben)
    ax = np.array([0, 0, RAD_R])
    p = ax + R @ (np.array(GRIFF) - ax) + [0, -KANONE['schieben'], 0]
    return p, R @ np.array([0, -1.0, 0])


HEBEN = 16.0          # wie in kanone/bauen.py


def kanonier(arm, so):
    rig = bw.Rig(arm)
    G = griffe(rig)
    Neu = neu(G)
    B = []
    H0 = {'huefte': (0.010, 0.004, -0.016)}
    RUMPF = dict(huefte=(2, 4, -2.0), bauch=(1, 1, 1.4), brust=(1.5, 2, 1.6), hals=(0, 2, 0), kopf=(1, 6, -1), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    FU = dict(l=(0.034, -0.030, 14), r=(-0.040, 0.010, -14))
    STAB = 0.640
    TIP = np.array([-0.235, -0.150, 0.0])
    V_ST = (-0.45, -0.89, 0.0)

    def st(tip, hand, dz=0.0):
        p, u = stab(np.array(tip, float) + [0, 0, dz], hand, STAB)
        return tuple(p), tuple(u), V_ST
    WACHE = st(TIP, (-0.222, -0.140))
    LUNTE = ((0.235, -0.150, 0.590), (0.10, -0.42, 0.90), (0.15, -0.90, -0.42))

    # --- stehen: Ladestock aufgesetzt, Luntenstock locker in der Linken ---
    b = Neu(rig, 'stehen', 6.4)
    b.pose(0.00, H0, **RUMPF)
    b.pose(0.15, {'huefte': (0.014, 0.005, -0.0155)}, **plus(RUMPF, brust=(-2.4, 1, 0), hals=(0, 5, 0), kopf=(0, 15, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5)))
    b.pose(0.30, {'huefte': (0.012, 0.004, -0.0165)}, **plus(RUMPF, brust=(1.0, 2, 0), hals=(0, 8, 0), kopf=(3, 22, 0)))
    b.pose(0.48, {'huefte': (-0.006, 0.001, -0.0160)}, **plus(RUMPF, huefte=(0, -2, 2.6), bauch=(0, 0, -1.8), brust=(-2.2, -2, -2.0), hals=(0, -3, 0), kopf=(0, -8, 1), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5)))
    b.pose(0.64, {'huefte': (-0.012, 0.000, -0.0168)}, **plus(RUMPF, huefte=(0, -4, 3.6), bauch=(0, 0, -2.4), brust=(1.0, -3, -2.6), hals=(0, -8, 0), kopf=(2, -22, 2)))
    b.pose(0.82, {'huefte': (0.000, 0.002, -0.0160)}, **plus(RUMPF, huefte=(0, -1, 1.6), bauch=(0, 0, -1.0), brust=(-1.8, -1, -1.2), hals=(0, -3, 0), kopf=(6, -4, 0), schulter_l=(0, 0, -2.0), schulter_r=(0, 0, 2.0)))
    b.werkzeug('r', {0.0: WACHE, 0.30: st(TIP, (-0.216, -0.148)), 0.64: st(TIP, (-0.232, -0.138))}, pol=(0.8, 0.6, -0.5), ruhe=G['r'])
    b.werkzeug('l', {0.0: LUNTE, 0.15: ((0.236, -0.152, 0.596), (0.10, -0.40, 0.91), LUNTE[2]), 0.30: ((0.238, -0.156, 0.588), (0.12, -0.44, 0.89), LUNTE[2]), 0.64: ((0.226, -0.150, 0.590), (0.06, -0.38, 0.92), LUNTE[2])}, pol=(0.7, 0.8, -0.4), ruhe=G['l'])
    beine(b, rig, wege(rig, 'l', [(0, 0, *FU['l'])]), wege(rig, 'r', [(0, 0, *FU['r'])]))
    B.append(b)

    # --- gehen: schiebt das Geschütz an den beiden Schubgriffen; Arme fast gestreckt, der Leib liegt im Schub ---
    P, ri = griffe_kanone(HEBEN)

    def schieben(b, wackeln):
        for s, x in (('l', 1), ('r', -1)):
            p = P * [x, 1, 1]
            b.werkzeug(s, {0.0: (p, ri, (x * 0.10, -0.10, -1)), 0.25: (p + [0, 0, wackeln], ri, (x * 0.10, -0.10, -1)), 0.5: (p, ri, (x * 0.10, -0.10, -1)), 0.75: (p + [0, 0, wackeln], ri, (x * 0.10, -0.10, -1))}, pol=(0.50, 1.0, -0.2), ruhe=G[s])
        return b
    W = 0.66
    b = Neu(rig, 'gehen', 1.24, W)
    b.halbschritt(0.00, {'huefte': (0.000, 0.030, -0.050)}, huefte=(17, -6, 1.0), bauch=(8, 3, 0), brust=(8, 5, -1), hals=(-10, -2, 0), kopf=(-14, -1, 0), schulter_l=(0, -5, 0), schulter_r=(0, 5, 0))
    b.halbschritt(0.14, {'huefte': (0.010, 0.036, -0.058)}, huefte=(19, -4, -3.0), bauch=(9, 2, 2), brust=(9, 3, 1), hals=(-11, -1, 0), kopf=(-15, -1, 0), schulter_l=(0, -6, 0), schulter_r=(0, 6, 0))
    b.halbschritt(0.32, {'huefte': (0.013, 0.024, -0.034)}, huefte=(16, 2, -2.4), bauch=(8, -1, 2), brust=(7, -2, 1), hals=(-9, 1, 0), kopf=(-13, 0, 0), schulter_l=(0, -4, 0), schulter_r=(0, 4, 0))
    schieben(b, 0.0025)
    gang(b, rig, so, W, spur=0.052, stand=0.65, hub=0.036, mitte=0.075, auftritt=-9, abdruck=48)
    B.append(b)
    # --- laufen: im Trab schieben (so schnell rückt das Geschütz im Gefecht vor) ---
    W = 1.02
    b = Neu(rig, 'laufen', 0.84, W, luft=True)
    b.halbschritt(0.00, {'huefte': (0.000, 0.026, -0.052)}, huefte=(20, -8, 0.6), bauch=(9, 4, 0), brust=(8, 6, -1), hals=(-11, -2, 0), kopf=(-16, -1, 0), schulter_l=(0, -5, 0), schulter_r=(0, 5, 0))
    b.halbschritt(0.12, {'huefte': (0.008, 0.032, -0.064)}, huefte=(22, -5, -3.0), bauch=(10, 3, 2), brust=(9, 4, 1), hals=(-12, -1, 0), kopf=(-17, -1, 0), schulter_l=(0, -6, 0), schulter_r=(0, 6, 0))
    b.halbschritt(0.32, {'huefte': (0.010, 0.020, -0.026)}, huefte=(18, 3, -2.0), bauch=(9, -1, 1.6), brust=(7, -2, 1), hals=(-10, 1, 0), kopf=(-15, 0, 0), schulter_l=(0, -4, 0), schulter_r=(0, 4, 0))
    schieben(b, 0.004)
    gang(b, rig, so, W, spur=0.044, stand=0.48, hub=0.066, mitte=0.085, auftritt=-8, abdruck=52)
    B.append(b)

    # --- laden_feuern: Lunte ans Zündloch, Schuss, vor zur Mündung, auswischen und stopfen, zurück ---
    T = 4.5
    s = lambda t: t / T  # noqa: E731
    b = Neu(rig, 'laden_feuern', T)
    b.weich = False
    GX, GY = KANONE['stehen']
    vent = np.array([GX, GY, 0]) + LOCH
    gl = rig.kopf[rig.nr['glut']]
    pl, ul, vl = G['l']
    rL = rahmen(ul, vl)
    lok = rL.T @ (gl - pl)           # Glut in Stab-Achsen (längs, Schneide, quer)

    def zuenden(hand, v):
        """Griffpunkt so, dass die Glut genau am Zündloch sitzt; hand = ungefähre Richtung vom Zündloch zur Hand."""
        u = e(-np.asarray(hand, float))
        return tuple(vent - rahmen(u, v) @ lok), tuple(u), v
    ROLL = -30

    def roll(u, v, grad):
        """Stab in der Hand um seine Länge drehen, damit das Handgelenk nicht überdreht."""
        u, v = e(np.array(u, float)), np.array(v, float)
        q = np.cross(u, v)
        w = np.radians(grad)
        return tuple(v * np.cos(w) + q * np.sin(w) + u * (u @ v) * (1 - np.cos(w)))
    ZU = zuenden((-0.80, -0.22, 0.56), roll((0.80, 0.22, -0.56), (0.35, -0.90, -0.1), ROLL))
    ZU2 = (tuple(np.array(ZU[0]) + [-0.006, 0, 0.050]), tuple(e(np.array(ZU[1]) + [0, 0, 0.10])), ZU[2])
    HB = plus(RUMPF, huefte=(1, 20, 0), bauch=(1, 6, 1), brust=(3, 10, 3), hals=(0, 4, 0), kopf=(3, 6, 0), schulter_l=(0, 0, -6))
    b.pose(0.0, H0, **RUMPF)
    b.pose(s(0.26), {'huefte': (0.034, 0.000, -0.024)}, **plus(HB, kopf=(-1, 0, 0)))
    b.pose(s(0.44), {'huefte': (0.040, 0.000, -0.028)}, **HB)
    b.pose(s(0.50), {'huefte': (0.040, 0.000, -0.030)}, **HB)
    b.pose(s(0.68), {'huefte': (0.010, 0.010, -0.040)}, **plus(RUMPF, huefte=(3, -4, 1), bauch=(3, -3, 0), brust=(6, -7, -2), hals=(4, -14, 2), kopf=(8, -24, 4), schulter_l=(0, 0, -12), schulter_r=(0, 0, 10)))       # duckt sich weg
    b.pose(s(0.92), {'huefte': (0.000, -0.010, -0.034)}, **plus(RUMPF, huefte=(3, 0, 0), brust=(3, 0, 0), kopf=(3, 0, 0)))
    b.pose(s(1.18), {'huefte': (-0.012, -0.300, -0.030)}, huefte=(7, 8, -1), bauch=(3, -2, 0), brust=(4, -6, 0), hals=(0, 6, 0), kopf=(2, 12, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(s(1.46), {'huefte': (0.040, -0.680, -0.036)}, huefte=(8, 30, 0), bauch=(4, 4, 0), brust=(6, 4, 0), hals=(0, 8, 0), kopf=(3, 14, 0))
    RAM = lambda n, w, y, x=0.0: ({'huefte': (0.215 + x, y, -0.078)}, dict(huefte=(15 + n, 62 + w, 0), bauch=(11, 8 + w, 0), brust=(13, 8 + w, 0), hals=(-4, 2 - w, 0), kopf=(-3, 6 - 2 * w, 0), schulter_l=(0, 0, 0), schulter_r=(0, 16, -4)))  # noqa: E731
    for t, n, w, y in ((1.80, 0, -6, -1.000), (2.16, 4, 13, -0.915), (2.26, 4, 14, -0.912), (2.52, 0, -5, -0.978), (2.86, 5, 14, -0.912), (2.96, 5, 14, -0.910), (3.22, 0, 0, -0.960)):
        l_, k_ = RAM(n, w, y)
        b.pose(s(t), l_, **k_)
    b.pose(s(3.52), {'huefte': (0.050, -0.640, -0.034)}, huefte=(4, 26, 0), bauch=(3, 4, 0), brust=(4, 4, 0), hals=(0, 6, 0), kopf=(4, 14, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(s(3.86), {'huefte': (0.000, -0.260, -0.030)}, huefte=(1, 10, -1), bauch=(1, 2, 0), brust=(2, 2, 0), hals=(0, 4, 0), kopf=(2, 14, 0))
    b.pose(s(4.18), {'huefte': (0.006, -0.030, -0.022)}, **plus(RUMPF, brust=(1, 0, 0), kopf=(1, 5, 0)))
    b.pose(s(4.36), H0, **RUMPF)
    # Rohrachse in Figur-Achsen; das untere Ende des Ladestocks (Wischer) fährt in die Mündung
    def rohr(tief, neig=0.0):
        spitze = np.array([GX, GY + MUND_Y + tief, ROHR_Z])
        u = e([0.0 - neig, -1.0, neig * 0.5])
        return tuple(spitze + u * STAB), tuple(u), (0.55, 0.0, -0.83)
    frei = lambda x, y, z, u, v=V_ST: ((x, y, z), u, v)  # noqa: E731
    b.werkzeug('r', {
        0.0: WACHE, s(0.46): st(TIP, (-0.215, -0.125)), s(0.66): st(TIP, (-0.224, -0.118)), s(0.80): st(TIP, (-0.225, -0.140)),
        s(0.98): frei(-0.225, -0.240, 0.660, (0.05, -0.20, 0.98)),
        s(1.24): frei(-0.225, -0.560, 0.650, (-0.05, -0.55, 0.83)),
        s(1.50): frei(-0.080, -1.060, 0.640, (-0.30, -0.80, 0.52), (0.1, -0.4, -0.9)),
        s(1.70): (tuple(np.array(rohr(-0.06, 0.18)[0]) + [-0.02, 0, 0.05]), rohr(0, 0.22)[1], rohr(0)[2]),
        s(1.84): rohr(0.07), s(2.16): rohr(0.330), s(2.26): rohr(0.335), s(2.52): rohr(0.110), s(2.86): rohr(0.350), s(2.96): rohr(0.355), s(3.16): rohr(0.07),
        s(3.28): (tuple(np.array(rohr(-0.07, 0.18)[0]) + [-0.02, 0, 0.05]), rohr(0, 0.22)[1], rohr(0)[2]),
        s(3.50): frei(-0.070, -0.960, 0.660, (-0.30, -0.70, 0.65), (0.1, -0.5, -0.85)),
        s(3.80): frei(-0.215, -0.470, 0.660, (-0.05, -0.30, 0.95)),
        s(4.10): frei(-0.225, -0.200, 0.672, (0.02, 0.00, 1.0)), s(4.28): WACHE, 1.0: WACHE}, pol=(0.75, 0.6, -0.6), ruhe=G['r'])
    seit = lambda x, y, z, u=(0.10, -0.42, 0.90), v=(0.15, -0.90, -0.42): ((x, y, z), u, v)  # noqa: E731
    b.werkzeug('l', {
        0.0: LUNTE, s(0.20): ((0.262, -0.060, 0.760), tuple(e([0.75, 0.15, 0.62])), roll((0.75, 0.15, 0.62), (0.45, -0.85, -0.3), ROLL)), s(0.38): ZU2, s(0.47): ZU, s(0.52): ZU,
        s(0.64): ((0.285, -0.150, 0.690), tuple(e([0.55, -0.20, 0.80])), roll((0.55, -0.20, 0.80), (0.45, -0.85, -0.3), ROLL)), s(0.90): seit(0.240, -0.160, 0.620),
        s(1.22): seit(0.215, -0.480, 0.610), s(1.50): seit(0.300, -0.760, 0.640, (0.45, 0.25, 0.86), (0.85, -0.10, -0.42)),
        s(1.84): seit(0.320, -0.750, 0.585, (0.15, 0.62, 0.77), (0.90, 0.20, -0.33)), s(2.20): seit(0.300, -0.640, 0.560, (0.10, 0.66, 0.75), (0.90, 0.20, -0.33)), s(2.52): seit(0.320, -0.750, 0.585, (0.15, 0.62, 0.77), (0.90, 0.20, -0.33)),
        s(2.90): seit(0.300, -0.640, 0.560, (0.10, 0.66, 0.75), (0.90, 0.20, -0.33)), s(3.22): seit(0.320, -0.690, 0.580, (0.25, 0.50, 0.82), (0.90, 0.10, -0.35)),
        s(3.52): seit(0.275, -0.620, 0.620, (0.30, 0.0, 0.95), (0.60, -0.70, -0.20)), s(3.86): seit(0.230, -0.380, 0.610), s(4.20): LUNTE, 1.0: LUNTE}, pol=(0.75, 0.6, -0.4), ruhe=G['l'])
    lf, rf = FU['l'], FU['r']
    beine(b, rig,
          wege(rig, 'l', [(0, 0, *lf), (s(1.09), s(1.33), 0.010, -0.640, 26), (s(1.59), s(1.84), 0.175, -0.800, 58), (s(3.18), s(3.42), 0.040, -0.500, 30), (s(3.74), s(3.97), *lf)], 0.055),
          wege(rig, 'r', [(0, 0, *rf), (s(0.82), s(1.07), -0.050, -0.300, 0), (s(1.35), s(1.57), 0.210, -1.010, 52), (s(3.44), s(3.72), -0.040, -0.230, 4), (s(3.99), s(4.24), *rf)], 0.055), (0.20, -1, 0), (-0.20, -1, 0))
    b.extra = dict(treffer=0.5)
    B.append(b)

    # --- fallen ---
    LI_R = ((-0.352, 0.300, 0.028), (-0.10, 0.993, 0.0), (-0.99, -0.10, 0.05))
    LI_L = ((0.350, 0.320, 0.028), (0.42, 0.905, 0.0), (0.90, -0.42, 0.05))
    b = sturz(rig, so, Neu, G, (H0['huefte'], RUMPF), FU, huelle('n', ('kopf', 'kopftuch', 'kragen', 'hemd', 'weste')), {
        0.00: WACHE,
        0.12: ((-0.290, -0.130, 0.740), (-0.25, -0.05, 0.97), (-0.60, -0.80, 0.0)),
        0.30: ((-0.345, 0.010, 0.640), (-0.45, 0.30, 0.84), (-0.80, -0.55, 0.0)),
        0.50: ((-0.360, 0.170, 0.420), (-0.35, 0.80, 0.49), (-0.86, -0.50, 0.0)),
        0.64: ((-0.352, 0.285, 0.180), (-0.20, 0.96, 0.20), (-0.96, -0.27, 0.05)),
        0.72: ((-0.352, 0.300, 0.042), (-0.12, 0.99, 0.03), LI_R[2]), 0.80: LI_R, 1.0: LI_R}, {
        0.00: LUNTE,
        0.12: ((0.272, -0.095, 0.732), (0.25, -0.30, 0.92), (0.45, -0.85, -0.2)),
        0.30: ((0.335, 0.020, 0.620), (0.40, 0.10, 0.91), (0.70, -0.60, -0.10)),
        0.50: ((0.352, 0.200, 0.380), (0.42, 0.45, 0.79), (0.85, -0.40, -0.10)),
        0.64: ((0.350, 0.310, 0.160), (0.42, 0.78, 0.46), (0.90, -0.40, 0.0)),
        0.71: ((0.350, 0.320, 0.040), (0.42, 0.90, 0.10), LI_L[2]), 0.80: LI_L, 1.0: LI_L}, ((0.8, 0.6, -0.5), (0.7, 0.8, -0.4)), spiegel=True)
    B.append(b)
    return B


def meta_kanonier():
    mit = ['stehen', 'laden_feuern', 'fallen']
    a, c = KANONE['stehen'], KANONE['schieben']
    st = [a[0], 0.0, -a[1]]
    sch = [0.0, 0.0, c]
    return dict(teile=dict(ladestock=mit, lunte=mit), anker=['glut'], geschuetz=dict(datei='kanone.glb', stehen=st, gehen=sch, laufen=sch, laden_feuern=st, passend=dict(gehen='rollen', laufen='rollen', laden_feuern='rueckstoss', stehen='stehen')))
