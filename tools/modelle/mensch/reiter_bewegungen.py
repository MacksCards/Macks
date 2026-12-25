"""Bewegungen des Reiters. Zu jeder Bewegung von pferd.glb gibt es eine mit gleichem Namen, gleicher Länge und gleicher Bildzahl.
Der Sattel des Pferdes ist fest eingerechnet: Reiter und Pferd stehen am selben Ort, laufen gleichzeitig und passen zusammen.
Alle Haltungen sind zum Sattel angegeben (Mensch-Achsen: x zu seiner Linken, −y nach vorn, z nach oben)."""
import json
import os
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation, RotationSpline
import bewegungen as be
import schuetzen_bewegungen as sb
from lib import bewegung as bw
from lib.bewegung import dreh, verlauf
from bewegungen import bw_weich, e, griffe

HIER = os.path.dirname(os.path.abspath(__file__))
PFERD = os.environ.get('PFERD_JSON') or os.path.join(HIER, '..', '..', '..', 'public', 'models', 'figuren', 'pferd.json')
SITZ = 0.072            # so hoch liegt die Beckenmitte über dem Sitzpunkt des Sattels
C = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])          # Achsen der fertigen Datei → Achsen beim Bauen
rauf = lambda p: np.asarray(p, float) @ C.T  # noqa: E731
_J = []


def pferd():
    if not _J:
        _J.append(json.load(open(PFERD)))
    return _J[0]


class Ritt(sb.Bew):
    """Die Hüfte sitzt im Sattel, die Fußballen stehen im Bügel, die Zügelhand am Zügel – alles aus der Sattelbahn des Pferdes."""
    frei = None
    pol_arm = {}
    auf_boden = {}

    def aufsitzen(self, aufrecht=0.75):
        s = pferd()['sattel']
        b = s['bahnen'][self.name]
        self.bahn = rauf(b['punkt']), np.array([C @ Rotation.from_quat(q).as_matrix() @ C.T for q in b['drehung']]), np.array(b['neigung'], float)
        assert len(self.bahn[0]) == self.bilder + 1, (self.name, len(self.bahn[0]), self.bilder)
        self.sitz0 = rauf(s['sitz'])
        self.buegel = dict(l=rauf(s['buegel_links']) - self.sitz0, r=rauf(s['buegel_rechts']) - self.sitz0)
        self.zuegel = rauf(s['zuegel']) - self.sitz0
        self.aufrecht = aufrecht
        self.absenken = False
        return self

    def sattel(self, ph):
        j = int(round(ph * self.bilder))
        return self.bahn[0][j], self.bahn[1][j], self.bahn[2][j]

    def _roh(self, ph):
        R, t = super()._roh(ph)
        r, i = self.rig, self.rig.nr['huefte']
        P, Q, n = self.sattel(ph)
        # Der Rumpf gleicht einen Teil der Neigung des Pferdes aus: Becken wenig, Rücken und Hals mehr
        for k, a in (('huefte', 0.22), ('bauch', 0.24), ('brust', 0.24), ('hals', 0.12), ('kopf', 0.18)):
            R[r.nr[k]] = dreh(-n * a * self.aufrecht) @ R[r.nr[k]]
        o = Q @ (np.array([0, 0, SITZ]) + t[i])
        D, H = Q @ R[i], P + o
        if self.frei:
            k = float(bw_weich(ph, *self.frei['ab']))
            Df, Hf = self.frei['drehung'](ph), self.frei['ort'](ph)
            D = D @ Rotation.from_rotvec(k * Rotation.from_matrix(D.T @ Df).as_rotvec()).as_matrix()
            H = H * (1 - k) + Hf * k
        R[i], t[i] = D, H - r.kopf[i]
        return R, t

    def rechne(self):
        aus = super().rechne()
        r = self.rig
        for kn, (P, W) in self.auf_boden.items():       # Scheide und Feder legen sich auf den Boden, statt darin zu verschwinden
            i = r.nr[kn]
            el = r.eltern[i]
            Pn = P[W[:, i] > 0.5]
            vorher = [R[i].copy() for R, t in aus]
            for lauf in range(3):
                for R, t in aus:
                    for _ in range(12):
                        D, H = r.rechne(R, t)
                        Q = (Pn - r.kopf[i]) @ D[i].T
                        z = Q[:, 2] + H[i][2]
                        j = int(np.argmin(z))
                        if z[j] >= 0.003:
                            break
                        q = Q[j]
                        n = np.linalg.norm(q)
                        w = np.arcsin(np.clip((0.005 - H[i][2]) / n, -1, 1)) - np.arcsin(np.clip(q[2] / n, -1, 1))
                        R[i] = D[el].T @ be.um_achse(e(np.cross(q, [0, 0, 1.0])), min(w, 0.6)) @ D[i]
                if lauf < 2:        # Ausweichen über einige Bilder verteilen, damit nichts zuckt
                    v = np.array([Rotation.from_matrix(a.T @ R[i]).as_rotvec() for a, (R, t) in zip(vorher, aus)])
                    v = gaussian_filter1d(v, 2.2 - lauf, axis=0, mode='nearest')
                    for a, x, (R, t) in zip(vorher, v, aus):
                        R[i] = a @ Rotation.from_rotvec(x).as_matrix()
        return aus

    def _loese_bein(self, ph, R, D, H, f):
        i = self.rig.nr['huefte']
        self._wurzel = D[i].copy(), H[i].copy()
        super()._loese_bein(ph, R, D, H, f)

    def _loese_arm(self, ph, R, D, H, h):
        q = self.pol_arm.get(h[1])       # der Ellbogen darf über die Zeit wandern (Hieb: erst nach außen, dann voraus)
        super()._loese_arm(ph, R, D, H, (*h[:3], e(np.asarray(q(ph), float)), *h[4:]) if q and h[0] == 'W' else h)

    def beine_im_buegel(self, so, aussen=16, ferse=-9, wippen=None, los=None):
        """los = {phase: (Knöchel links, Drehlage links, Knöchel rechts, Drehlage rechts)} zur Hüfte: Beine nach dem Sturz."""
        r = self.rig
        for s, x in (('l', 1), ('r', -1)):
            fu, ze = f'fuss_{s}', f'zehen_{s}'
            kb = so[s]['ballen'] + [0, 0.004, 0]
            kf = r.kopf[r.nr[fu]]
            lf = None
            if los:
                ph_ = sorted(los)
                g = 0 if s == 'l' else 2
                ort_ = verlauf({p: los[p][g] for p in ph_}, False, False)
                lage_ = verlauf({p: los[p][g + 1] for p in ph_}, False, False)
                lf = ort_, lage_

            def bahn(ph, s=s, x=x, fu=fu, ze=ze, kb=kb, kf=kf, lf=lf):
                P, Q, n = self.sattel(ph)
                w = float(np.ravel(wippen(ph))[0]) if wippen else 0.0
                F = Q @ dreh(ferse + w - n * 0.10, x * aussen, 0)
                an = P + Q @ self.buegel[s] + F @ (kf - kb)
                if lf:
                    k = float(bw_weich(ph, *self.frei['fuss_' + s]))
                    if k > 0:
                        Dw, Hw = self._wurzel
                        F2 = Dw @ dreh(*lf[1](ph))
                        a2 = Hw + Dw @ (lf[0](ph) - r.kopf[r.nr['huefte']])
                        an = an * (1 - k) + a2 * k
                        F = F @ Rotation.from_rotvec(k * Rotation.from_matrix(F.T @ F2).as_rotvec()).as_matrix()
                return {fu: F, ze: F}, fu, kf, an
            self.fuss(f'oberschenkel_{s}', f'unterschenkel_{s}', [fu, ze], bahn, (x * 0.55, -1, 0))
        return self

    def am_zuegel(self, schluessel=None, pol=(0.95, 0.75, -0.35)):
        """Linke Faust am Zügel, Daumen oben. Der Punkt klebt am Sattel; schluessel verschiebt ihn {phase: (x, y, z)}."""
        d = verlauf(schluessel or {0.0: (0, 0, 0)}, self.schleife, True)

        class Punkt:
            def __call__(_, ph):
                P, Q, _n = self.sattel(ph)
                return P + Q @ (self.zuegel + [0.004, 0.018, 0.010] + d(ph))
        u = lambda ph: self.sattel(ph)[1] @ e([-0.10, -0.42, 0.90])  # noqa: E731
        v = lambda ph: self.sattel(ph)[1] @ e([-0.62, -0.72, -0.25])  # noqa: E731
        self.haende.append(('W', 'l', [Punkt(), u, v], np.array(pol, float), self.griffe['l'], None, 0.55, None))
        return self


def neu(G):
    def f(*a, **k):
        b = Ritt(*a, **k)
        b.griffe = G
        b.welt = {}
        return b
    return f


def hiebebene(p, w):
    """Säbel in einer fast senkrechten Ebene rechts neben dem Pferd: 0° = nach hinten, 90° = nach oben, 180° = nach vorn, 270° = nach unten.
    Die Schneide zeigt immer in Schwungrichtung."""
    c, s = np.cos(np.radians(w)), np.sin(np.radians(w))
    b, h = np.array([0.10, 1.0, 0.0]), np.array([0.20, 0.0, 1.0])
    return p, tuple(e(b * c + h * s)), tuple(e(h * c - b * s))


SCHULTER = ((-0.172, -0.158, 0.690), (-0.13, 0.36, 0.92), (0.10, -0.93, 0.36))       # Klinge lehnt an der rechten Schulter
VOR = ((-0.236, -0.262, 0.760), (-0.04, -0.68, 0.73), (0.0, -0.73, -0.68))             # Säbel vorgestreckt: Attacke


def spitze(b, ph, r=0.36):
    """Wo trifft die Klinge? In den Achsen der fertigen Datei, Figur 1 hoch."""
    return be.treffpunkt(b, ph, r=r, s=0.0)


def reiter(arm, so):
    rig = bw.Rig(arm)
    G = griffe(rig)
    Neu = neu(G)
    dauer = {b['name']: b for b in pferd()['bewegungen']}
    B = []

    def los(name, aufrecht=0.75, **kw):
        q = dauer[name]
        return Neu(rig, name, q['dauer'], q['weg'], schleife=q['schleife'], **kw).aufsitzen(aufrecht)
    # Grundhaltung: tief im Sattel, Rücken gerade, Schultern zurück
    SITZT = dict(huefte=(-5, 0, 0), bauch=(4, 0, 0), brust=(3, 0, 0), hals=(0, 0, 0), kopf=(-1, 0, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    plus = sb.plus

    # --- stehen: ruhig im Sattel, atmet, schaut in die Runde, nimmt die Zügel nach ---
    b = los('stehen')
    b.pose(0.00, **SITZT)
    b.pose(0.12, **plus(SITZT, brust=(-2, 2, 0), hals=(0, 5, 0), kopf=(-1, 12, 0), schulter_l=(0, 0, -2), schulter_r=(0, 0, 2)))
    b.pose(0.26, {'huefte': (0.004, 0, 0)}, **plus(SITZT, huefte=(0, 0, 1.5), bauch=(1, 2, 0), brust=(0, 5, -1.5), hals=(0, 10, 0), kopf=(1, 24, 1)))
    b.pose(0.42, {'huefte': (0, 0, 0)}, **plus(SITZT, brust=(-2, 1, 0), hals=(0, 3, 0), kopf=(-1, 6, 0), schulter_l=(0, 0, -2), schulter_r=(0, 0, 2)))
    b.pose(0.56, {'huefte': (-0.004, 0, 0)}, **plus(SITZT, huefte=(0, 0, -1.5), bauch=(1, -2, 0), brust=(1, -4, 1.5), hals=(0, -9, 0), kopf=(2, -20, 0)))
    b.pose(0.72, {'huefte': (-0.002, 0, 0)}, **plus(SITZT, brust=(-2, -3, 0.5), hals=(0, -7, 0), kopf=(-1, -14, 1), schulter_l=(0, 0, -2), schulter_r=(0, 0, 2)))
    b.pose(0.88, {'huefte': (0, 0, 0)}, **plus(SITZT, brust=(0.5, -1, 0), hals=(0, -1, 0), kopf=(3, -2, 0)))
    b.pose(0.0, feder=(0, 0, 0))
    b.pose(0.3, feder=(4, 0, 2))
    b.pose(0.7, feder=(-2, 0, -2))
    b.werkzeug('r', {0.0: SCHULTER}, pol=(0.55, 0.6, -0.9), an='brust', ruhe=G['r'])
    b.am_zuegel()
    b.beine_im_buegel(so)
    B.append(b)

    # --- gehen: das Becken schwingt mit dem Pferderücken, der Kopf bleibt ruhig ---
    b = los('gehen')
    for h, x in ((0.0, 1), (0.5, -1)):
        b.pose(h, {'huefte': (0.004 * x, 0.003, 0)}, **plus(SITZT, huefte=(2, 3 * x, 2.0 * x), bauch=(-2.5, -1 * x, -2.0 * x), brust=(-1, -3 * x, -1.0 * x), hals=(1, 1 * x, 0.5 * x), kopf=(1, 0, 0.5 * x)), feder=(3, 0, 2 * x))
        b.pose(h + 0.25, {'huefte': (0, -0.004, 0)}, **plus(SITZT, huefte=(-3, 0, 0), bauch=(3.5, 0, 0), brust=(1.5, 0, 0), hals=(-1, 0, 0), kopf=(-1, 0, 0)), feder=(-3, 0, 0))
    b.werkzeug('r', {0.0: SCHULTER}, pol=(0.55, 0.6, -0.9), an='brust', ruhe=G['r'])
    b.am_zuegel({0.0: (0, 0, 0), 0.25: (0, -0.004, -0.002), 0.5: (0, 0, 0), 0.75: (0, -0.004, -0.002)})
    b.beine_im_buegel(so)
    B.append(b)

    # --- traben: zwei Stöße je Runde, der Rücken federt sie ab ---
    b = los('traben')
    for h, x in ((0.0, 1), (0.5, -1)):
        b.pose(h + 0.02, {'huefte': (0.002 * x, 0, -0.003)}, **plus(SITZT, huefte=(5, 2 * x, 1 * x), bauch=(6, 0, -1 * x), brust=(4, -2 * x, 0), hals=(-4, 0, 0), kopf=(-6, 0, 0), schulter_l=(0, 0, 3), schulter_r=(0, 0, -3)), feder=(-7, 0, 0))
        b.pose(h + 0.27, {'huefte': (0, -0.006, 0.006)}, **plus(SITZT, huefte=(5, 0, 0), bauch=(4, 0, 0), brust=(4, 0, 0), hals=(-3, 0, 0), kopf=(-5, 0, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 2)), feder=(7, 0, 0))
    b.werkzeug('r', {0.0: SCHULTER}, pol=(0.55, 0.6, -0.9), an='brust', ruhe=G['r'])
    b.am_zuegel({0.02: (0, 0, 0), 0.27: (0, 0.002, 0.007), 0.52: (0, 0, 0), 0.77: (0, 0.002, 0.007)})
    b.beine_im_buegel(so, wippen=verlauf({0.02: -3.0, 0.27: 3.0, 0.52: -3.0, 0.77: 3.0}))
    B.append(b)

    # --- galoppieren: Attacke, vorgeneigt über den Hals, Säbel vorgestreckt ---
    b = los('galoppieren', 0.85)
    V = plus(SITZT, huefte=(16, -4, 0), bauch=(6, -2, 0), brust=(6, 2, 0), hals=(-8, 2, 0), kopf=(-12, 2, 0))
    b.pose(0.00, {'huefte': (0, -0.004, 0.002)}, **V, feder=(-6, 0, 0))
    b.pose(0.30, {'huefte': (0, -0.010, 0.010)}, **plus(V, huefte=(3, 0, 0), bauch=(-3, 0, 0), brust=(-2, 0, 0), hals=(1, 0, 0), kopf=(1, 0, 0)), feder=(-12, 0, 0))
    b.pose(0.65, {'huefte': (0, 0.002, 0.002)}, **plus(V, huefte=(-3, 0, 0), bauch=(3, 0, 0), brust=(2, 0, 0), hals=(-1, 0, 0), kopf=(-1, 0, 0)), feder=(4, 0, 0))
    b.werkzeug('r', {0.0: VOR, 0.33: ((-0.238, -0.256, 0.772), (-0.05, -0.65, 0.76), (0.0, -0.76, -0.65)), 0.66: ((-0.234, -0.266, 0.750), (-0.03, -0.71, 0.70), (0.0, -0.70, -0.71))}, pol=(0.8, 0.3, -0.6), an='brust', ruhe=G['r'])
    b.am_zuegel({0.0: (0, -0.010, 0.004), 0.5: (0, -0.022, 0.0)})
    b.beine_im_buegel(so, ferse=-5)
    B.append(b)

    # --- angreifen: ausholen, während sich das Pferd hebt; der Hieb fällt mit dem Pferd zusammen nach vorn rechts ---
    TREFFER = 24 / 42
    b = los('angreifen', 0.9, treffer=None)
    b.weich = False
    b.extra = dict(treffer=round(TREFFER * b.dauer, 3))
    b.pose(0.00, {'huefte': (0, 0, 0)}, **plus(SITZT, huefte=(4, -3, 0), brust=(2, -4, 0), kopf=(-2, 5, 0)), feder=(0, 0, 0))
    b.pose(0.20, {'huefte': (0.004, 0, 0.004)}, **plus(SITZT, huefte=(5, -8, 1), bauch=(0, -5, 1), brust=(-2, -10, 2), hals=(0, 10, 0), kopf=(0, 12, 0), schulter_r=(0, 0, 8)), feder=(5, 0, 0))
    b.pose(0.40, {'huefte': (0.008, 0, 0.012)}, **plus(SITZT, huefte=(6, -12, 2), bauch=(-3, -8, 2), brust=(-6, -15, 3), hals=(3, 16, -2), kopf=(3, 17, -2), schulter_r=(0, 0, 14), schulter_l=(0, 0, 4)), feder=(8, 0, 0))
    b.pose(0.48, {'huefte': (0.004, -0.004, 0.014)}, **plus(SITZT, huefte=(10, -6, 0), bauch=(1, -3, 0), brust=(-1, -5, 0), hals=(1, 8, 0), kopf=(1, 8, 0), schulter_r=(0, 0, 12)), feder=(-4, 0, 0))
    b.pose(TREFFER, {'huefte': (-0.008, -0.012, 0.006)}, **plus(SITZT, huefte=(18, 5, -5), bauch=(10, 6, -5), brust=(10, 10, -6), hals=(-8, -8, 3), kopf=(-9, -10, 3), schulter_r=(0, 12, -4)), feder=(-14, 0, 0))
    b.pose(0.66, {'huefte': (-0.012, -0.010, 0.000)}, **plus(SITZT, huefte=(17, 3, -7), bauch=(11, 4, -7), brust=(11, 6, -8), hals=(-6, -10, 3), kopf=(-7, -14, 3), schulter_r=(0, 4, -8)), feder=(-4, 0, 0))
    b.pose(0.80, {'huefte': (-0.006, -0.004, 0.000)}, **plus(SITZT, huefte=(9, -2, -3), bauch=(5, -1, -3), brust=(5, -4, -3), hals=(-3, 0, 1), kopf=(-3, 0, 1), schulter_r=(0, 0, 0)), feder=(3, 0, 0))
    b.werkzeug('r', {
        0.00: hiebebene((-0.205, -0.170, 0.735), 104),
        0.18: hiebebene((-0.236, -0.060, 0.920), 88),
        0.34: hiebebene((-0.205, 0.000, 1.020), 45),
        0.42: hiebebene((-0.200, 0.000, 1.036), 36),
        0.49: hiebebene((-0.215, -0.110, 1.030), 88),
        TREFFER: hiebebene((-0.285, -0.240, 0.722), 168),
        0.64: hiebebene((-0.305, -0.125, 0.600), 206),
        0.71: hiebebene((-0.305, 0.000, 0.570), 236),
        0.77: hiebebene((-0.305, -0.010, 0.590), 226),
        0.89: hiebebene((-0.260, -0.145, 0.680), 158)}, pol=(0.8, 0.45, -0.5), an='huefte', ruhe=G['r'], verteilt=0.65)
    A, V = (-0.8, 0.45, -0.5), (-0.6, 0.7, -0.05)
    b.pol_arm = dict(r=verlauf({0.0: A, 0.46: A, 0.55: (-0.5, 0.8, 0.0), 0.62: V, 0.80: V, 0.97: A}, True, False))
    b.am_zuegel({0.0: (0, 0, 0), 0.40: (0, 0.010, 0.012), TREFFER: (0, -0.014, 0.004), 0.75: (0, -0.004, 0)})
    b.beine_im_buegel(so, wippen=verlauf({0.0: 0.0, 0.42: 6.0, 0.60: -4.0, 0.80: 0.0}))
    b.extra['trefferpunkt'] = spitze(b, TREFFER)
    B.append(b)

    # --- aufbaeumen: er wirft sich vor an den Hals, steht im Bügel, der Säbel hochgerissen ---
    b = los('aufbaeumen', 1.0)
    b.weich = False
    b.pose(0.00, {'huefte': (0, 0, 0)}, **SITZT, feder=(0, 0, 0))
    b.pose(0.13, {'huefte': (0, -0.006, 0.004)}, **plus(SITZT, huefte=(8, 0, 0), bauch=(3, 0, 0), brust=(2, 0, 0), kopf=(-6, 0, 0)), feder=(4, 0, 0))
    b.pose(0.30, {'huefte': (0, -0.030, 0.026)}, **plus(SITZT, huefte=(16, -4, 0), bauch=(4, -3, 0), brust=(2, -5, 1), hals=(-2, 5, 0), kopf=(-4, 6, 0), schulter_r=(0, 0, 10)), feder=(8, 0, 0))
    b.pose(0.46, {'huefte': (0, -0.036, 0.030)}, **plus(SITZT, huefte=(18, -5, 0), bauch=(4, -4, 0), brust=(0, -7, 2), hals=(0, 7, 0), kopf=(0, 8, 0), schulter_r=(0, 0, 14)), feder=(3, 0, 0))
    b.pose(0.60, {'huefte': (0, -0.026, 0.020)}, **plus(SITZT, huefte=(12, -2, 0), bauch=(3, -2, 0), brust=(2, -3, 0), kopf=(-2, 3, 0), schulter_r=(0, 0, 8)), feder=(6, 0, 0))
    b.pose(0.74, {'huefte': (0, -0.004, 0.000)}, **plus(SITZT, huefte=(6, 0, 0), bauch=(8, 0, 0), brust=(6, 0, 0), hals=(-3, 0, 0), kopf=(-4, 0, 0)), feder=(-10, 0, 0))
    b.pose(0.86, {'huefte': (0, 0, 0.002)}, **plus(SITZT, bauch=(-2, 0, 0), brust=(-1, 0, 0)), feder=(3, 0, 0))
    b.pose(1.00, {'huefte': (0, 0, 0)}, **SITZT, feder=(0, 0, 0))
    b.werkzeug('r', {
        0.00: SCHULTER,
        0.12: ((-0.215, -0.170, 0.760), (-0.10, 0.10, 0.99), (0.0, -0.99, 0.10)),
        0.28: ((-0.232, -0.105, 0.985), (-0.18, -0.10, 0.98), (0.0, -0.99, -0.10)),
        0.46: ((-0.222, -0.095, 1.030), (-0.10, -0.42, 0.90), (0.0, -0.90, -0.42)),
        0.60: ((-0.230, -0.130, 0.960), (-0.12, -0.35, 0.93), (0.0, -0.93, -0.35)),
        0.78: ((-0.205, -0.175, 0.760), (-0.10, 0.05, 0.99), (0.0, -0.99, 0.05)),
        0.92: SCHULTER, 1.00: SCHULTER}, pol=(0.75, 0.5, -0.6), an='brust', ruhe=G['r'])
    b.am_zuegel({0.0: (0, 0, 0), 0.40: (0.012, -0.004, 0.045), 0.62: (0.006, 0.0, 0.020), 0.80: (0, 0, 0), 1.0: (0, 0, 0)})
    b.beine_im_buegel(so, wippen=verlauf({0.0: 0.0, 0.42: 8.0, 0.70: -5.0, 0.90: 0.0, 1.0: 0.0}, False))
    B.append(b)

    # --- fallen: getroffen; das Pferd bricht nach links zusammen und wirft ihn vor sich auf die Schulter, er rollt auf den Rücken ---
    b = los('fallen', 0.5)
    b.weich = False
    b.extra = dict(luft=True)
    b.pose(0.00, {'huefte': (0, 0, 0)}, **SITZT, feder=(0, 0, 0))
    b.pose(0.08, {'huefte': (0, 0.004, 0)}, **plus(SITZT, huefte=(-4, -6, 2), bauch=(-6, -4, 2), brust=(-12, -12, 3), hals=(6, 0, 0), kopf=(16, 4, 0), schulter_r=(0, 0, 8), schulter_l=(0, 0, -8)), feder=(-8, 0, 0))
    b.pose(0.20, {'huefte': (0.004, 0, 0)}, **plus(SITZT, huefte=(4, 0, 4), bauch=(8, 2, 4), brust=(12, 4, 6), hals=(8, 0, 2), kopf=(14, 0, 4)), feder=(6, 0, 0))
    b.pose(0.34, {'huefte': (0.010, 0, 0.004)}, huefte=(0, 0, 0), bauch=(12, 4, 5), brust=(10, 6, 6), hals=(6, 0, -6), kopf=(6, 0, -8), schulter_r=(0, 0, 4), schulter_l=(0, 0, 0), feder=(12, 0, 0))
    b.pose(0.50, huefte=(0, 0, 0), bauch=(12, 0, -5), brust=(10, 0, -6), hals=(10, 0, -8), kopf=(12, 0, -8), schulter_r=(0, 0, 0), schulter_l=(0, 0, 6), feder=(-14, 0, 0))
    b.pose(0.62, huefte=(0, 0, 0), bauch=(4, 0, -3), brust=(4, 0, -3), hals=(8, 0, -2), kopf=(10, 0, 0), schulter_r=(0, 0, 0), schulter_l=(0, 0, 0), feder=(10, 0, 0))
    b.pose(0.72, huefte=(0, 0, 0), bauch=(-2, 0, 1), brust=(0, 3, 1), hals=(2, 8, 0), kopf=(2, 16, 0), feder=(-3, 0, 0))
    b.pose(0.80, huefte=(0, 0, 0), bauch=(-2, 0, 2), brust=(-1, 4, 2), hals=(0, 14, 0), kopf=(-1, 32, 0), feder=(0, 0, 0))
    b.pose(1.00, huefte=(0, 0, 0), bauch=(-2, 0, 2), brust=(-1, 4, 2), hals=(0, 15, 0), kopf=(-2, 36, 0), schulter_r=(0, 0, 0), schulter_l=(0, 0, 0), feder=(0, 0, 0))

    def lage(kopf, vorn):          # Drehlage aus: wohin zeigt der Scheitel, wohin zeigt die Brust
        k = e(kopf)
        y = -np.asarray(vorn, float)
        y = e(y - k * (y @ k))
        return np.stack([np.cross(y, k), y, k], 1)
    HK = e([0.62, -0.78, 0.0])
    ph = [0.20, 0.30, 0.40, 0.49, 0.58, 0.68, 0.74, 1.00]
    DR = [lage((0.10, -0.20, 1), (0.02, -1, -0.2)), lage((0.42, -0.36, 0.85), (0.10, -0.92, -0.40)), lage((0.86, -0.42, 0.28), (0.10, -0.75, -0.65)), lage((0.92, -0.38, -0.10), (-0.40, -0.86, -0.12)),
          lage((0.80, -0.58, 0.02), (-0.38, -0.50, 0.78)), lage(HK, (0.06, 0.04, 1)), lage(HK, (0.02, 0.02, 1)), lage(HK, (0.02, 0.02, 1))]
    S = RotationSpline(ph[:-1], Rotation.from_matrix(np.array(DR[:-1])))
    ort = verlauf({0.20: (0.045, -0.130, 0.800), 0.30: (0.200, -0.180, 0.710), 0.40: (0.440, -0.235, 0.440), 0.49: (0.630, -0.285, 0.170), 0.58: (0.745, -0.330, 0.100), 0.70: (0.800, -0.355, 0.080), 1.0: (0.800, -0.355, 0.080)}, False, False)
    b.frei = dict(ab=(0.23, 0.35), drehung=lambda q: S(np.clip(q, ph[0], ph[-2])).as_matrix(), ort=ort, fuss_l=(0.19, 0.30), fuss_r=(0.24, 0.36))
    b.liegen = (*sb.huelle('r', ('kopf', 'kragen', 'koller', 'schoesse', 'helm')), 0.52)
    b.auf_boden = {k: sb.huelle('r', (t,), (k,)) for k, t in (('gehaenge', 'scheide'), ('feder', 'feder'))}
    b.federn = verlauf({0.0: 0.0, 0.46: 0.0, 0.53: 0.022, 0.60: 0.018, 0.68: 0.002, 0.725: 0.008, 0.78: 0.0, 1.0: 0.0}, False, False)
    b.beine_im_buegel(so, los={
        0.20: ((0.150, -0.120, 0.080), (0, 16, 0), (-0.180, -0.100, 0.090), (0, -16, 0)),
        0.36: ((0.110, 0.090, 0.130), (40, 14, 0), (-0.190, 0.060, 0.170), (30, -16, 0)),
        0.48: ((0.070, 0.060, 0.120), (45, 14, 0), (-0.170, -0.060, 0.150), (20, -16, 0)),
        0.60: ((0.110, -0.110, 0.120), (20, 24, 0), (-0.140, -0.200, 0.160), (-20, -20, 0)),
        0.70: ((0.135, 0.004, 0.062), (18, 34, 0), (-0.120, -0.070, 0.200), (-40, -26, 0)),
        0.78: ((0.135, 0.020, 0.060), (20, 40, 0), (-0.135, 0.012, 0.235), (-46, -34, 0)),
        1.00: ((0.135, 0.020, 0.060), (20, 42, 0), (-0.135, 0.012, 0.235), (-46, -34, 0))})
    p1, p2 = np.array([0.55, -1.0, 0]), np.array([-0.55, -1, 0])
    b.pol_bahn = dict(oberschenkel_l=verlauf({0.0: p1, 0.6: (0.6, -1, 0.1), 1.0: (0.7, -0.8, 0)}, False, False), oberschenkel_r=verlauf({0.0: p2, 0.6: (-0.4, -1, 0.2), 1.0: (-0.35, -1, 0.3)}, False, False))
    b.werkzeug('r', {
        0.00: SCHULTER,
        0.10: ((-0.270, -0.080, 0.790), (-0.40, 0.10, 0.91), (-0.10, -0.99, 0.05)),
        0.24: ((-0.300, -0.060, 0.700), (-0.55, 0.00, 0.83), (-0.30, -0.93, -0.20)),
        0.38: ((-0.330, -0.110, 0.800), (-0.75, -0.10, 0.65), (-0.50, -0.70, -0.50)),
        0.52: ((-0.340, -0.080, 0.760), (-0.62, -0.10, 0.78), (-0.72, -0.35, -0.60)),
        0.66: ((-0.350, 0.020, 0.700), (-0.50, 0.02, 0.86), (-0.86, 0.02, -0.50)),
        0.74: ((-0.350, 0.026, 0.690), (-0.50, 0.03, 0.86), (-0.86, 0.02, -0.50)),
        1.00: ((-0.350, 0.026, 0.690), (-0.50, 0.03, 0.86), (-0.86, 0.02, -0.50))}, pol=(0.7, 0.5, -0.6), an='brust', ruhe=G['r'])
    b.werkzeug('l', {
        0.00: ((0.010, -0.170, 0.640), (-0.10, -0.42, 0.90), (-0.62, -0.72, -0.25)),
        0.10: ((0.120, -0.240, 0.690), (-0.10, -0.42, 0.90), (-0.40, -0.90, 0.0)),
        0.24: ((0.210, -0.230, 0.720), (-0.20, -0.30, 0.93), (0.20, -0.95, -0.20)),
        0.38: ((0.200, -0.180, 0.960), (-0.50, -0.50, 0.70), (0.30, -0.60, 0.75)),
        0.50: ((0.150, -0.230, 0.900), (-0.60, -0.40, 0.68), (0.30, -0.70, 0.60)),
        0.64: ((0.280, -0.100, 0.690), (0.0, -0.60, 0.80), (0.85, -0.40, -0.35)),
        0.74: ((0.330, 0.018, 0.640), (0.40, -0.10, 0.90), (0.88, 0.05, -0.45)),
        1.00: ((0.330, 0.018, 0.640), (0.40, -0.10, 0.90), (0.88, 0.05, -0.45))}, pol=(0.7, 0.5, -0.6), an='brust', ruhe=G['l'])
    A, V, U = (0.7, 0.5, -0.6), (0.0, -0.8, -0.5), (0.9, -0.30, -0.45)      # linker Ellbogen: beim Aufschlag vor der Brust, danach flach am Boden
    b.pol_arm = dict(l=verlauf({0.0: A, 0.28: A, 0.44: V, 0.56: V, 0.72: U, 1.0: U}, False, False), r=verlauf({0.0: (-0.7, 0.5, -0.6), 0.36: (-0.7, 0.5, -0.6), 0.76: (-0.9, -0.15, -0.45), 1.0: (-0.9, -0.15, -0.45)}, False, False))
    b.faust('l', {0.0: 0, 0.08: 10, 0.2: 40, 1.0: 32})
    B.append(b)
    for b in B:                     # er berührt den Boden nicht: Rutschen und Schweben prüft das Pferd
        b.extra = {**(b.extra or {}), 'luft': True}
    return B


def meta_reiter():
    alle = [b['name'] for b in pferd()['bewegungen']]
    return dict(teile=dict(saebel=alle), reittier=dict(datei='pferd.glb', ort=[0.0, 0.0, 0.0], gleiche_bewegung=True, zeigen=['buegel_reiter'], ausblenden=['buegel']))
