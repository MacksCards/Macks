"""Bewegungen beider Figuren. Zusätzlich zur Werkbank: Hände folgen einem Werkzeug (Griffpunkt, Richtung des Stiels, Richtung der
Schneide), und die Drehung des Handgelenks verteilt sich auf den Unterarm (sonst sieht der Arm wie ausgewrungen aus)."""
import numpy as np
from lib import bewegung as bw
from lib.bewegung import dreh, zweigelenk, _rahmen, verlauf
import koerper as K

e = lambda v: np.asarray(v, float) / np.linalg.norm(v)  # noqa: E731


def rahmen(u, v):
    """Drehlage aus zwei Richtungen: u genau, v ungefähr."""
    u = e(u)
    v = np.asarray(v, float)
    v = e(v - u * (v @ u))
    return np.stack([u, v, np.cross(u, v)], 1)


def drehwinkel(R, achse):
    """Anteil einer Drehung um eine Achse (Grad im Bogenmaß)."""
    s = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    return np.arctan2(s @ achse, (np.trace(R) - 1) / 2)


def um_achse(a, w):
    a = e(a)
    X = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(w) * X + (1 - np.cos(w)) * X @ X


def bw_weich(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Bew(bw.Bewegung):
    """werkzeug('r', …): Hand r hält das Werkzeug. griff(p, u, v): Punkt, Stielrichtung, Schneide – je Phase Schlüssel."""

    def werkzeug(self, seite, schluessel, pol=(0.6, 0.5, -0.7), ruhe=None, an=None, verteilt=0.55, spin=None):
        """schluessel: {phase: (punkt, richtung, schneide)}; ruhe = (punkt, u, v) des Werkzeugs in Ruhelage;
        an = Knochen, an dem die Angaben kleben (Ruhelage-Koordinaten) – sonst Figur-Achsen.
        spin = {phase: grad}: die Hand greift um den Stiel herum nach (das Werkzeug selbst bleibt, wie es ist)."""
        fs = [verlauf({p: np.asarray(k[i], float) for p, k in schluessel.items()}, self.schleife, self.weich) for i in range(3)]
        self.haende.append(('W', seite, fs, np.asarray(pol, float) * [1 if seite == 'l' else -1, 1, 1], ruhe, an, verteilt, verlauf(spin, self.schleife, self.weich) if spin else None))
        return self

    def faust(self, seite, finger, daumen=None):
        """Finger öffnen (+) oder weiter schließen (−) in Grad, um die Knöchel-Linie gedreht. finger/daumen: {phase: grad}."""
        p, u, v = self.griffe[seite]
        s = -1 if seite == 'r' else 1
        for kn, w in ((f'finger_{seite}', finger), (f'daumen_{seite}', daumen)):
            if w:
                f = verlauf(w, self.schleife, False)
                self.zusatz.append(lambda ph, R, t, i=self.rig.nr[kn], f=f: R.__setitem__(i, um_achse(u, s * np.radians(float(f(ph)[0])))))
        return self

    def schildarm(self, schluessel):
        """Linker Arm mit Schild. {phase: (Richtung Oberarm, Richtung Unterarm, Blickrichtung des Schilds)} in Figur-Achsen.
        Die Faust bleibt fest am Griff, Hand und Unterarm bewegen sich als ein Stück."""
        fs = [verlauf({p: np.asarray(k[i], float) for p, k in schluessel.items()}, self.schleife, self.weich) for i in range(3)]
        self.haende.append(('S', fs))
        return self

    def rechne(self):
        aus = super().rechne()
        if not getattr(self, 'liegen', None):
            return aus
        # Sturz: das Becken jedes Bildes so hoch setzen, dass der tiefste Punkt des Rumpfs genau aufliegt; dann Beine und Arme neu lösen
        P, W, ab = self.liegen
        r, ih, n = self.rig, self.rig.nr['huefte'], self.bilder
        tief = np.zeros(n + 1)
        roh = [self._roh(j / n) for j in range(n + 1)]
        for j, (R, t) in enumerate(roh):
            D, H = r.rechne(R, t)
            tief[j] = min((sum(W[:, i:i + 1] * ((P - r.kopf[i]) @ D[i].T + H[i]) for i in range(len(H)) if W[:, i].any()))[:, 2])
        aus = []
        for j, (R, t) in enumerate(roh):
            ph = j / n
            k = bw_weich(ph, ab - 0.06, ab + 0.02)
            t[ih] = t[ih] + [0, 0, -tief[j] * k + max(0, -tief[j]) * (1 - k) + float(np.ravel(self.federn(ph))[0])]
            D, H = r.rechne(R, t)
            for f in self.fuesse:
                self._loese_bein(ph, R, D, H, f)
            D, H = r.rechne(R, t)
            for h in self.haende:
                self._loese_arm(ph, R, D, H, h)
                D, H = r.rechne(R, t)
            aus.append((R, t))
        return aus

    def _loese_bein(self, ph, R, D, H, f):
        q = getattr(self, 'pol_bahn', {}).get(f[0])      # Knierichtung darf sich über die Zeit ändern (Sturz)
        super()._loese_bein(ph, R, D, H, (*f[:4], np.asarray(q(ph), float)) if q else f)

    def _loese_arm(self, ph, R, D, H, h):
        if h[0] == 'S':
            r = self.rig
            from stoffe import zahlen
            z = zahlen('s_schild')
            d, X, Z = (e(f(ph)) for f in h[1])
            o, u, k = (r.nr[n] for n in ('oberarm_l', 'unterarm_l', 'hand_l'))
            Du = rahmen(X, Z) @ rahmen(z['u'], z['n']).T
            a0, b0 = r.kopf[u] - r.kopf[o], r.kopf[k] - r.kopf[u]
            self._setze(R, D, o, _rahmen(d, np.cross(d, Du @ b0)) @ _rahmen(a0, np.cross(a0, b0)).T)
            self._setze(R, D, u, Du)
            self._setze(R, D, k, Du)
            return
        if h[0] != 'W':
            return super()._loese_arm(ph, R, D, H, h)
        r = self.rig
        _, seite, fs, pol, ruhe, an, verteilt, spin = h
        o, u, k = r.nr[f'oberarm_{seite}'], r.nr[f'unterarm_{seite}'], r.nr[f'hand_{seite}']
        p, ri, sch = (f(ph) for f in fs)
        soll = rahmen(ri, sch)
        if an:
            p = r.punkt(D, H, an, p)
            soll = D[r.nr[an]] @ soll
        p0, u0, v0 = ruhe
        if spin:
            w = np.radians(float(np.ravel(spin(ph))[0]))
            soll = um_achse(soll[:, 0], w) @ soll
            if seite == 'r':
                R[r.nr['werkzeug_r']] = um_achse(u0, -w)
        Dk = soll @ rahmen(u0, v0).T          # Drehung der Hand gegen Ruhelage
        hg = p - Dk @ (p0 - r.kopf[k])        # Handgelenk
        a0, b0 = r.kopf[u] - r.kopf[o], r.kopf[k] - r.kopf[u]
        po = D[r.nr['brust']] @ pol
        lin = e(a0 + b0)
        q0 = a0 - lin * (a0 @ lin)
        M, C = zweigelenk(H[o], hg, np.linalg.norm(a0), np.linalg.norm(b0), po)
        self.handfehler = max(getattr(self, 'handfehler', 0), float(np.linalg.norm(C - hg)))
        n, n0 = np.cross(C - H[o], po), np.cross(a0 + b0, q0)
        self._setze(R, D, o, _rahmen(M - H[o], n) @ _rahmen(a0, n0).T)
        Du = _rahmen(C - M, n) @ _rahmen(b0, n0).T
        w = drehwinkel(Du.T @ Dk, e(b0))
        if seite in getattr(self, 'drehmitte', {}):      # Verdrehung um einen Mittelwert (Grad) zählen, damit sie bei ±180° nicht umspringt
            m = np.radians(self.drehmitte[seite])
            w = (w - m + np.pi) % (2 * np.pi) - np.pi + m
        rest = um_achse(b0, w).T @ (Du.T @ Dk)
        knick = np.degrees(np.arccos(np.clip((np.trace(rest) - 1) / 2, -1, 1)))
        self.protokoll = getattr(self, 'protokoll', []) + [(round(ph, 3), seite, round(np.degrees(w)), round(knick), round(float(np.linalg.norm(C - hg)), 3))]
        self.verdreht = max(getattr(self, 'verdreht', 0), abs(np.degrees(w)))
        Du = Du @ um_achse(b0, w * verteilt)
        self._setze(R, D, u, Du)
        self._setze(R, D, k, Dk)


def neu(G):
    def f(*a, **k):
        b = Bew(*a, **k)
        b.griffe = G
        return b
    return f


def griffe(rig):
    """Lage des Werkzeugs in Ruhelage (rechte und linke Hand): Punkt, Richtung, Schneide."""
    from stoffe import g_
    g = g_()
    aus = {}
    for s in 'rl':
        b = rig.ob.data.bones[f'werkzeug_{s}']
        p, u = np.array(b.head_local), e(np.array(b.tail_local) - np.array(b.head_local))
        v = np.cross(u, K._handflaeche(g, s))
        if v @ (g[f'{s}-finger-3-2'] - g[f'{s}-hand']) < 0:
            v = -v
        aus[s] = (p, u, e(v - u * (v @ u)))
    return aus


def treffpunkt(b, ph, r=0.316, s=0.073):
    """Wo trifft die Schneide? Ergebnis in den Achsen der fertigen Datei (x links, y oben, z vorn), Figur 1 hoch."""
    R, t = b.rechne()[round(ph * b.bilder)]
    D, H = b.rig.rechne(R, t)
    p, u, v = b.griffe['r']
    q = b.rig.punkt(D, H, 'hand_r', p + u * r + v * s)
    return [round(float(q[0]), 3), round(float(q[2]), 3), round(float(-q[1]), 3)]


def beine(b, rig, l, r, pol_l=(0.25, -1, 0), pol_r=(-0.25, -1, 0)):
    b.fuss('oberschenkel_l', 'unterschenkel_l', ['fuss_l', 'zehen_l'], l, pol_l)
    b.fuss('oberschenkel_r', 'unterschenkel_r', ['fuss_r', 'zehen_r'], r, pol_r)
    return b


def _heben(bahn, beginn, stand, auf=0.016, ab=0.014):
    """Fuß in der Luft: zügig abheben und erst im letzten Moment aufsetzen – sonst streift die Sohle über den Boden."""
    def f(ph):
        D, k, p, q = bahn(ph)
        x = (ph - beginn) % 1.0
        if x >= stand:
            u = (x - stand) / (1 - stand)
            h = auf * min(1, (1 - u) / 0.30) ** 0.55 + ab * min(1, u / 0.20) ** 0.55
            q = q + np.array([0, 0, h * (1 - 0.5 * np.sin(np.pi * u))])
        return D, k, p, q
    f.stand = bahn.stand
    return f


def gang(b, rig, so, weg, spur=0.046, stand=0.61, hub=0.045, **kw):
    for s, a in (('l', 0.0), ('r', 0.5)):
        b.fuss(f'oberschenkel_{s}', f'unterschenkel_{s}', [f'fuss_{s}', f'zehen_{s}'], _heben(bw.gehbahn(rig, s, weg, so[s], beginn=a, stand=stand, spur=spur, hub=hub, **{**dict(auftritt=-16, abdruck=44, zehen_max=44), **kw}), a, stand), (0.12 if s == 'l' else -0.12, -1, 0))
    return b


SCHULTER_AXT = ((-0.112, -0.133, 0.744), (0.02, 0.66, 0.75), (0.33, -0.70, 0.62))   # Axt liegt auf der rechten Schulter

HUEFTHAND = ((0.135, -0.022, 0.603), (-0.08, -0.93, 0.35), (-0.25, -0.32, -0.91))      # Griffpunkt, Richtung zum Zeigefinger, Richtung der Finger
STAMM_ACHSE = np.array([-0.143, -0.167, 0.892])


def arbeiter(arm, so):
    rig = bw.Rig(arm)
    G = griffe(rig)
    Neu = neu(G)
    ax = dict(ruhe=G['r'])
    faust = dict(finger_r=(0, 0, 0), daumen_r=(0, 0, 0))
    B = []
    # --- gehen: ruhiger, schwerer Schritt, Axt geschultert, linker Arm pendelt ---
    W = 0.78
    b = Neu(rig, 'gehen', 1.10, W)
    b.halbschritt(0.0, {'huefte': (0, 0, -0.016)}, huefte=(5, -6, 1.0), bauch=(1, 3, 0), brust=(3, 8, -1), hals=(-3, -3, 0), kopf=(-3, -2.5, 0))
    b.halbschritt(0.14, {'huefte': (0.008, 0, -0.012)}, huefte=(6, -3, -3.0), bauch=(1, 2, 2), brust=(4, 5, 1), hals=(-4, -2, 0.5), kopf=(-3, -1.5, 0))
    b.halbschritt(0.30, {'huefte': (0.012, 0, 0.004)}, huefte=(4, 2, -2.5), bauch=(1, -1, 2), brust=(2, -2, 1.5), hals=(-2, 1, 0), kopf=(-3, 0.5, 0))
    b.pose(0.0, oberarm_l=(24, 0, 33), unterarm_l=(16, 0, 0), hand_l=(8, 0, 0), schulter_l=(0, -4, 0))
    b.pose(0.25, oberarm_l=(4, 0, 35), unterarm_l=(6, 0, 0), hand_l=(4, 0, 0), schulter_l=(0, 0, 0))
    b.pose(0.5, oberarm_l=(-17, 0, 33), unterarm_l=(-16, 0, 0), hand_l=(-6, 0, 0), schulter_l=(0, 4, 0))
    b.pose(0.75, oberarm_l=(4, 0, 35), unterarm_l=(-8, 0, 0), hand_l=(-4, 0, 0), schulter_l=(0, 0, 0))
    b.werkzeug('r', {0.0: SCHULTER_AXT}, pol=(0.2, 0.3, -1), an='brust', **ax)
    gang(b, rig, so, W)
    B.append(b)
    # --- stehen: Gewicht auf dem rechten Bein, Daumen im Gürtel, atmen, umschauen ---
    b = Neu(rig, 'stehen', 6.0)
    b.pose(0.00, {'huefte': (-0.030, 0.004, -0.010)}, huefte=(1, -5, 5), bauch=(1, 1, -3.5), brust=(0.5, 3, -4), hals=(0, 2, 0), kopf=(2, 5, 1.5), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.14, {'huefte': (-0.032, 0.005, -0.0095)}, huefte=(1, -5, 5.2), bauch=(0, 1, -3.6), brust=(-2.2, 4, -4), hals=(0, 8, 0), kopf=(0, 17, 1), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.30, {'huefte': (-0.028, 0.004, -0.0105)}, huefte=(1, -5, 4.6), bauch=(1, 2, -3.2), brust=(1.0, 5, -3.6), hals=(0, 11, 0), kopf=(3, 22, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.46, {'huefte': (-0.012, 0.001, -0.0095)}, huefte=(1, -2, 1.6), bauch=(0, 0, -1.2), brust=(-1.8, 1, -1.6), hals=(-1, 1, 0), kopf=(1, 0, 1), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.62, {'huefte': (0.000, 0.000, -0.0110)}, huefte=(1, 0, -0.6), bauch=(1, -1, 0.4), brust=(1.0, -1, 0.2), hals=(0, -8, 0), kopf=(3, -17, 1.5), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.76, {'huefte': (-0.004, 0.001, -0.0100)}, huefte=(1, -1, 0.4), bauch=(0, 0, -0.4), brust=(-1.8, 0, -0.6), hals=(0, -7, 0), kopf=(1, -14, 2), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.90, {'huefte': (-0.022, 0.003, -0.0105)}, huefte=(1, -4, 3.6), bauch=(0, 1, -2.6), brust=(0.4, 2, -3), hals=(0, -1, 0), kopf=(2, -1, 2), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.werkzeug('r', {0.0: SCHULTER_AXT}, pol=(0.2, 0.3, -1), an='brust', **ax)
    # linke Hand auf die Hüfte gestemmt: Handfläche liegt an, Finger nach vorn, Daumen hinten, Ellenbogen nach außen
    b.werkzeug('l', {0.0: HUEFTHAND}, pol=(1.0, 0.8, 0.0), ruhe=G['l'], an='huefte')
    b.faust('l', {0.0: 20})
    beine(b, rig, bw.standbahn(rig, 'l', dx=-0.030, dy=-0.045, aussen=16), bw.standbahn(rig, 'r', dx=-0.068, dy=0.015, aussen=8))
    B.append(b)
    # --- tragen: Stamm auf der rechten Schulter, Arm darüber, Oberkörper hält dagegen ---
    W = 0.70
    b = Neu(rig, 'tragen', 1.20, W)
    b.halbschritt(0.0, {'huefte': (0, 0, -0.024)}, huefte=(6, -5, 1.0), bauch=(3, 2.5, 0), brust=(4, 5, 0), hals=(-4, -2, 0), kopf=(-4, -1, 0))
    b.halbschritt(0.14, {'huefte': (0.010, 0, -0.024)}, huefte=(8, -3, -3.0), bauch=(3, 2, 2), brust=(5, 3, 1), hals=(-5, -1, 0), kopf=(-5, -1, 0))
    b.halbschritt(0.30, {'huefte': (0.014, 0, -0.004)}, huefte=(5, 1.5, -2.5), bauch=(3, -1, 2), brust=(4, -1, 1), hals=(-4, 0, 0), kopf=(-4, 0, 0))

    def last(ph, R, t):   # dauernd leicht nach links gelehnt, Kopf weicht dem Stamm aus
        for k, w in (('bauch', (0, 0, 3)), ('brust', (0, 0, 3)), ('hals', (0, 4, 7)), ('kopf', (0, 5, 7)), ('schulter_r', (0, 0, 7))):
            R[rig.nr[k]] = R[rig.nr[k]] @ dreh(*w)
    b.zusatz.append(last)
    b.pose(0.0, oberarm_l=(20, 0, 28), unterarm_l=(6, 0, 0), hand_l=(6, 0, 0))
    b.pose(0.5, oberarm_l=(-14, 0, 27), unterarm_l=(-14, 0, 0), hand_l=(-6, 0, 0))
    # rechte Hand hält den Stamm: Handfläche von außen unten, Finger liegen geöffnet um die Rundung, Daumen gegenüber
    um = um_achse([0.10, 0.99, -0.07], np.radians(48))
    fl = um @ e([0.86, 0.0, 0.50])
    b.werkzeug('r', {0.0: (STAMM_ACHSE - fl * 0.037, (0.10, 0.99, -0.07), tuple(um @ [-0.50, 0.0, 0.86]))}, pol=(0.60, -0.5, -1.0), an='brust', **ax)
    b.faust('r', {0.0: 34}, {0.0: 26})
    gang(b, rig, so, W, spur=0.052, stand=0.64, hub=0.036)
    B.append(b)
    # --- hacken: ausholen über die rechte Schulter, Hieb aus Hüfte und Schultern, Klinge steckt, wieder lösen ---
    TREFFER = 0.52
    b = Neu(rig, 'hacken', 1.8, treffer=None)
    b.extra = dict(treffer=round(TREFFER * b.dauer, 3))
    # Schräger Hieb gegen einen stehenden Stamm: die Axt läuft in einer Ebene von rechts oben hinten nach links vorn unten,
    # die Schneide zeigt immer in Schwungrichtung und trifft seitlich in den Stamm (zwischen Knie und Hüfte).
    u1 = e([0.13, -0.95, -0.28])
    t1 = np.array([0.90, 0.0, -0.44])
    t1 = e(t1 - u1 * (t1 @ u1))

    def axt(p, w):
        c, s_ = np.cos(np.radians(w)), np.sin(np.radians(w))
        return p, tuple(u1 * c - t1 * s_), tuple(u1 * s_ + t1 * c)
    T = {
        0.00: axt((-0.045, -0.318, 0.575), 26),
        0.12: axt((-0.112, -0.262, 0.672), 62),
        0.26: axt((-0.170, -0.150, 0.838), 116),
        0.37: axt((-0.182, -0.078, 0.880), 146),
        0.43: axt((-0.165, -0.165, 0.850), 122),
        0.475: axt((-0.095, -0.305, 0.705), 64),
        TREFFER: axt((-0.012, -0.348, 0.520), 0),
        0.55: axt((-0.012, -0.347, 0.518), -1),
        0.66: axt((-0.014, -0.342, 0.526), 1),
        0.72: axt((-0.024, -0.334, 0.534), 6),
        0.84: axt((-0.038, -0.320, 0.555), 18),
    }
    b.weich = False
    b.pose(0.00, {'huefte': (-0.002, 0.004, -0.030)}, huefte=(8, -4, 0), bauch=(6, -2, 0), brust=(8, -3, 0), hals=(-4, 3, 0), kopf=(-2, 4, 0), schulter_l=(0, -8, 0), schulter_r=(0, 12, 0))
    b.pose(0.14, {'huefte': (-0.012, 0.012, -0.024)}, huefte=(4, -12, 1), bauch=(3, -6, 0), brust=(3, -9, 0), hals=(-1, 11, 0), kopf=(2, 13, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 4))
    b.pose(0.28, {'huefte': (-0.022, 0.024, -0.016)}, huefte=(-2, -20, 2), bauch=(-4, -9, -1), brust=(-7, -14, -2), hals=(4, 19, 0), kopf=(7, 20, 0), schulter_l=(0, -10, -10), schulter_r=(0, 0, 12))
    b.pose(0.38, {'huefte': (-0.026, 0.028, -0.014)}, huefte=(-4, -24, 2), bauch=(-6, -10, -1), brust=(-9, -17, -2), hals=(5, 22, 0), kopf=(8, 23, 0), schulter_l=(0, -14, -14), schulter_r=(0, 0, 14))
    b.pose(0.44, {'huefte': (-0.012, 0.012, -0.018)}, huefte=(3, -8, 1), bauch=(-1, -7, 0), brust=(-5, -14, 0), hals=(3, 13, 0), kopf=(5, 13, 0), schulter_l=(0, -10, -10), schulter_r=(0, 0, 12))
    b.pose(TREFFER, {'huefte': (0.010, -0.020, -0.050)}, huefte=(14, 5, -1), bauch=(9, 3, 0), brust=(10, 3, 0), hals=(-5, -4, 0), kopf=(-4, -5, 0), schulter_l=(0, -18, 2), schulter_r=(0, 8, -4))
    b.pose(0.56, {'huefte': (0.011, -0.021, -0.053)}, huefte=(15, 6, -1), bauch=(10, 3, 0), brust=(12, 4, 0), hals=(-4, -4, 0), kopf=(-2, -5, 0), schulter_l=(0, -18, 2), schulter_r=(0, 8, -4))
    b.pose(0.68, {'huefte': (0.008, -0.016, -0.046)}, huefte=(13, 4, -1), bauch=(8, 2, 0), brust=(10, 3, 0), hals=(-5, -3, 0), kopf=(-4, -4, 0), schulter_l=(0, -16, 2), schulter_r=(0, 6, -3))
    b.werkzeug('r', T, pol=(0.55, 0.5, -0.75), verteilt=0.7, spin={0.0: -8, 0.12: 12, 0.25: 30, 0.36: 40, 0.44: 38, 0.50: 10, 0.55: 0, 0.88: 0}, **ax)
    # linke Hand hält das Stielende (unterhalb der rechten)
    p, u, v = G['r']
    b.werkzeug('l', {0.0: (p - u * 0.066, u, um_achse(u, np.radians(-82)) @ v)}, pol=(1.0, 0.1, -0.55), ruhe=G['l'], an='werkzeug_r', verteilt=0.7,
               spin={0.0: -42, 0.11: -22, 0.17: -8, 0.22: 20, 0.28: 50, 0.35: 70, 0.39: 60, 0.44: 20, 0.50: -40, 0.56: -60, 0.72: -60, 0.86: -50})
    ferse = verlauf({0.0: 4.0, 0.28: 0.0, 0.40: 6.0, 0.52: 22.0, 0.68: 20.0, 0.85: 8.0}, True, False)
    beine(b, rig, bw.standbahn(rig, 'l', dx=-0.045, dy=-0.095, aussen=6), bw.standbahn(rig, 'r', dx=-0.035, dy=0.085, aussen=24, hebe=lambda ph: float(ferse(ph)[0])))
    b.extra['trefferpunkt'] = treffpunkt(b, TREFFER)
    B.append(b)
    return B


def teile_arbeiter():
    """Welche Zusatzteile in welcher Bewegung sichtbar sind (steht in der Meta-Datei)."""
    return dict(axt=['stehen', 'gehen', 'hacken'], last=['tragen'])


def schrittbahn(rig, seite, strecke, dx=0.0, aussen=8, hub=0.040):
    """Fuß steht, hebt ab, setzt woanders auf, steht wieder. strecke = [(phase, dy), …]; zwischen gleichen Werten steht er."""
    fu, ze = f'fuss_{seite}', f'zehen_{seite}'
    s = 1 if seite == 'l' else -1
    Z = dreh(0, s * aussen, 0)
    kn = rig.kopf[rig.nr[ze]]
    p = sorted(strecke)

    def bahn(ph):
        ph = ph % 1.0
        i = max(k for k in range(len(p)) if p[k][0] <= ph + 1e-9)
        (a, y0), (b, y1) = p[i], p[i + 1] if i + 1 < len(p) else (1.0, p[0][1])
        u = np.clip((ph - a) / max(b - a, 1e-6), 0, 1)
        if abs(y1 - y0) < 1e-6 or u <= 0 or u >= 1:
            return {fu: Z, ze: Z}, ze, kn, kn + [s * dx, y0 if u < 1 else y1, 0]
        w = u * u * (3 - 2 * u)
        h = hub * np.sin(np.pi * u) ** 0.55
        kipp = -11 * np.sin(np.pi * u) * (1 if y1 < y0 else -0.8)      # nach vorn: Spitze hoch, zurück: Ferse hoch
        return {fu: Z @ dreh(kipp), ze: Z @ dreh(kipp)}, ze, kn, kn + [s * dx, y0 + (y1 - y0) * w, h + abs(kipp) * 0.0012]
    return bahn


def freibahn(rig, seite, schluessel):
    """Fuß frei im Raum (Sturz). schluessel: {phase: (Knöchelpunkt, Drehlage 3×3, Zehen-Knick in Grad)}, dazwischen weich."""
    from scipy.spatial.transform import Rotation, Slerp
    fu, ze = f'fuss_{seite}', f'zehen_{seite}'
    ph = np.array(sorted(schluessel), float)
    P = np.array([schluessel[p][0] for p in ph], float)
    S = Slerp(ph, Rotation.from_matrix(np.array([schluessel[p][1] for p in ph])))
    lage = verlauf({p: P[i] for i, p in enumerate(ph)}, False, False)
    knick = verlauf({p: schluessel[p][2] for p in ph}, False, False)
    mitte = verlauf({p: p for p in ph}, False, False)

    def bahn(x):
        x = float(np.clip(x, 0, 1))
        D = S(x).as_matrix()
        return {fu: D, ze: D @ dreh(float(knick(x)[0]))}, fu, rig.kopf[rig.nr[fu]], lage(x)
    return bahn


# Schildarm: Richtung Oberarm, Richtung Unterarm, Blickrichtung des Schilds (Figur-Achsen)
SCHILD_WACHE = ((0.42, -0.24, -0.88), (-0.18, -0.70, -0.69), (0.76, -0.58, 0.30))
SCHILD_GANG = ((0.34, 0.02, -0.94), (0.02, -0.66, -0.75), (0.985, -0.10, 0.14))

SCHILD_LIEGT = ((0.80, -0.52, -0.075), (0.62, -0.78, -0.235), (0.25, 0.20, 1.0))      # Rand und Faust ruhen am Boden, der Ellbogen bleibt unter dem Schild
KLINGE_LIEGT = ((-0.352, 0.345, 0.040), (-0.36, 0.93, -0.055), (-0.93, -0.37, 0.0))


def liegepunkte(arm):
    """Punkte von Rumpf, Schößen, Harnisch und Helm mit Gewichten – sie dürfen beim Sturz nicht in den Boden sinken."""
    from stoffe import holen, szene
    from lib import skelett
    L = holen('s_leicht_nah')
    sk2 = L['skelett']
    P, W = [], []
    for n, o in L.items():
        if n.split('_nah')[0] in ('kopf', 'helm', 'kragen', 'koller', 'harnisch', 'guertel'):
            p, w = szene.punkte(o), skelett.lesen(o, sk2)
            N = skelett.namen(sk2)
            rumpf = w[:, [N.index(k) for k in ('huefte', 'bauch', 'brust', 'hals', 'kopf')]].sum(1) > 0.7
            P.append(p[rumpf])
            W.append(w[rumpf])
    for o in L.values():
        szene.loeschen(o)
    return np.concatenate(P), np.concatenate(W)


def soldat(arm, so):
    rig = bw.Rig(arm)
    G = griffe(rig)
    Neu = neu(G)
    sw = dict(ruhe=G['r'])
    B = []
    # --- stehen: wachsam, Schild links vor dem Leib, Klinge halb hoch; Gewicht wandert, Blick streift langsam umher ---
    WACHE = ((-0.200, -0.165, 0.575), (0.14, -0.50, 0.85), (0.10, -0.85, -0.51))
    H0 = {'huefte': (0.004, 0.006, -0.028)}
    RUMPF = dict(huefte=(3, -14, 0), bauch=(1, -3, 0), brust=(2, -6, 0), hals=(-1, 9, 0), kopf=(-3, 13, 0))

    def plus(d, **w):
        return {k: tuple(np.add(d[k], w.get(k, (0, 0, 0)))) for k in d}

    def arm_(s, d=(0, 0, 0), x=(0, 0, 0), z=(0, 0, 0)):
        return tuple(tuple(np.add(a, b)) for a, b in zip(s, (d, x, z)))
    b = Neu(rig, 'stehen', 5.0)
    b.pose(0.00, H0, **RUMPF, schulter_r=(0, 0, 0), schulter_l=(0, 0, 0))
    b.pose(0.20, {'huefte': (0.018, 0.000, -0.026)}, **plus(RUMPF, huefte=(0, 3, -1.5), brust=(-2.4, 3, 1), kopf=(1, 13, 0), hals=(0, 6, 0)), schulter_r=(0, 0, 2.5), schulter_l=(0, 0, -2.5))
    b.pose(0.38, {'huefte': (0.020, -0.002, -0.030)}, **plus(RUMPF, huefte=(0, 4, -1.8), brust=(0.8, 4, 1), kopf=(1, 17, 0), hals=(0, 8, 0)), schulter_r=(0, 0, 0), schulter_l=(0, 0, 0))
    b.pose(0.58, {'huefte': (-0.004, 0.008, -0.026)}, **plus(RUMPF, huefte=(0, 0, 0.6), brust=(-2.2, -1, -0.5), kopf=(0, -8, 0), hals=(0, -3, 0)), schulter_r=(0, 0, 2.5), schulter_l=(0, 0, -2.5))
    b.pose(0.76, {'huefte': (-0.014, 0.012, -0.030)}, **plus(RUMPF, huefte=(0, -3, 1.6), brust=(0.8, -3, -1), kopf=(1, -20, 0), hals=(0, -7, 0)), schulter_r=(0, 0, 0), schulter_l=(0, 0, 0))
    b.schildarm({0.0: SCHILD_WACHE, 0.38: arm_(SCHILD_WACHE, (0.05, 0.02, 0), (0.05, 0, 0.05), (0.05, 0.08, 0.02)), 0.76: arm_(SCHILD_WACHE, (-0.06, -0.06, 0), (-0.06, -0.02, 0.09), (-0.05, -0.10, 0.0))})
    b.werkzeug('r', {0.0: WACHE, 0.20: ((-0.194, -0.172, 0.580), (0.16, -0.46, 0.87), (0.10, -0.87, -0.48)), 0.38: ((-0.190, -0.176, 0.572), (0.17, -0.55, 0.82), (0.08, -0.82, -0.56)), 0.76: ((-0.208, -0.160, 0.578), (0.09, -0.46, 0.88), (0.14, -0.87, -0.47))}, pol=(0.8, 0.7, -0.6), **sw)
    fl, fr = dict(dx=-0.030, aussen=4), dict(dx=-0.032, aussen=30)
    beine(b, rig, bw.standbahn(rig, 'l', dy=-0.060, **fl), bw.standbahn(rig, 'r', dy=0.080, **fr))
    B.append(b)
    # --- gehen: Marsch, Schwert aufrecht an der Schulter, Schild an der Seite ---
    W = 0.78
    b = Neu(rig, 'gehen', 1.0, W)
    b.halbschritt(0.0, {'huefte': (0, 0, -0.016)}, huefte=(3, -6, 1.0), bauch=(0, 3, 0), brust=(0, 7, -1), hals=(0, -2, 0), kopf=(-2, -2, 0))
    b.halbschritt(0.14, {'huefte': (0.006, 0, -0.012)}, huefte=(4, -3, -2.5), bauch=(0, 2, 1.5), brust=(1, 4, 1), hals=(-1, -2, 0.5), kopf=(-2, -1, 0))
    b.halbschritt(0.30, {'huefte': (0.009, 0, 0.004)}, huefte=(3, 2, -2.0), bauch=(0, -1, 1.5), brust=(0, -2, 1), hals=(0, 1, 0), kopf=(-2, 0.5, 0))
    b.schildarm({0.0: arm_(SCHILD_GANG, (0, 0.12, 0), (0, 0.05, 0)), 0.5: arm_(SCHILD_GANG, (0, -0.16, 0), (0, -0.08, 0.08))})
    b.werkzeug('r', {0.0: ((-0.175, -0.164, 0.692), (0.15, 0.05, 0.99), (0.24, -0.97, 0.01)), 0.5: ((-0.177, -0.174, 0.701), (0.15, 0.07, 0.99), (0.27, -0.96, 0.02))}, pol=(0.7, 1.0, -0.4), **sw)
    gang(b, rig, so, W, spur=0.044, stand=0.60, hub=0.050)
    B.append(b)
    # --- laufen: Sturmlauf, Schild schützend vor dem Leib, Klinge schräg nach vorn; so schnell rücken die Trupps auf der Karte vor ---
    W = 1.70
    b = Neu(rig, 'laufen', 0.76, W, luft=True)      # Flugphase: kurz sind beide Füße in der Luft
    b.halbschritt(0.0, {'huefte': (0, -0.02, -0.030)}, huefte=(10, -11, 0.5), bauch=(3, 5, 0), brust=(5, 10, -1), hals=(-6, -3, 0), kopf=(-8, -2, 0))
    b.halbschritt(0.12, {'huefte': (0.006, -0.02, -0.046)}, huefte=(12, -7, -3.0), bauch=(4, 4, 2), brust=(6, 7, 1), hals=(-7, -2, 0.5), kopf=(-9, -2, 0))
    b.halbschritt(0.30, {'huefte': (0.004, -0.02, 0.004)}, huefte=(9, 5, -1.0), bauch=(3, -1, 1), brust=(4, -3, 1), hals=(-5, 0, 0), kopf=(-8, 0, 0))
    b.halbschritt(0.42, {'huefte': (0.000, -0.02, 0.012)}, huefte=(9, 0, 0), bauch=(3, 0, 0), brust=(4, 2, 0), hals=(-5, 0, 0), kopf=(-8, 0, 0))
    b.schildarm({0.0: arm_(SCHILD_WACHE, (0.05, 0.10, -0.06), (0.05, 0.05, 0)), 0.5: arm_(SCHILD_WACHE, (0.02, -0.12, 0.02), (0.02, -0.06, 0.06))})
    q = lambda dy, dz: ((-0.208, -0.200 + dy, 0.590 + dz), (0.12, -0.42, 0.90), (0.10, -0.90, -0.42))  # noqa: E731
    b.werkzeug('r', {0.0: q(-0.045, 0.030), 0.25: q(0.0, -0.005), 0.5: q(0.045, 0.005), 0.75: q(0.0, -0.005)}, pol=(0.8, 0.7, -0.6), **sw)
    gang(b, rig, so, W, spur=0.038, stand=0.36, hub=0.105, auftritt=-8, abdruck=52, mitte=-0.02)
    B.append(b)
    # --- angreifen: ausholen, Ausfallschritt rechts, Hieb von rechts oben nach links unten, zurück in die Wache ---
    TR = 18 / 42
    b = Neu(rig, 'angreifen', 1.4)
    b.extra = dict(treffer=round(TR * b.dauer, 3))
    b.weich = False
    b.pose(0.00, H0, **RUMPF, schulter_r=(0, 0, 0), schulter_l=(0, 0, 0))
    b.pose(0.16, {'huefte': (-0.012, 0.026, -0.034)}, huefte=(-1, -26, 1), bauch=(-2, -8, 0), brust=(-5, -15, -3), hals=(2, 20, 0), kopf=(1, 24, 0), schulter_r=(0, -8, 19), schulter_l=(0, -8, 0))
    b.pose(0.28, {'huefte': (-0.008, 0.020, -0.034)}, huefte=(1, -28, 1), bauch=(-3, -10, 0), brust=(-8, -19, -4), hals=(3, 23, 0), kopf=(3, 28, 0), schulter_r=(0, -8, 25), schulter_l=(0, -8, 0))
    b.pose(TR, {'huefte': (0.004, -0.108, -0.082)}, huefte=(11, 14, 0), bauch=(6, 6, 0), brust=(9, 14, 2), hals=(-3, -14, 0), kopf=(-4, -16, 0), schulter_r=(0, 12, -4), schulter_l=(0, 4, 0))
    b.pose(0.50, {'huefte': (0.010, -0.120, -0.090)}, huefte=(13, 28, 0), bauch=(9, 12, 0), brust=(12, 26, 4), hals=(-4, -26, 0), kopf=(-5, -28, 0), schulter_r=(0, 18, -6), schulter_l=(0, 10, 0))
    b.pose(0.56, {'huefte': (0.012, -0.121, -0.092)}, huefte=(14, 32, 0), bauch=(9, 14, 0), brust=(12, 30, 4), hals=(-4, -29, 0), kopf=(-5, -32, 0), schulter_r=(0, 20, -6), schulter_l=(0, 12, 0))
    b.pose(0.64, {'huefte': (0.008, -0.104, -0.080)}, huefte=(11, 22, 0), bauch=(6, 9, 0), brust=(8, 19, 2), hals=(-3, -18, 0), kopf=(-4, -20, 0), schulter_r=(0, 12, -4), schulter_l=(0, 6, 0))
    b.pose(0.84, {'huefte': (0.004, -0.010, -0.036)}, **plus(RUMPF, brust=(1, 2, 0)), schulter_r=(0, 0, 0), schulter_l=(0, 0, 0))
    b.schildarm({0.0: SCHILD_WACHE, 0.16: ((0.30, -0.50, -0.80), (-0.50, -0.72, -0.40), (0.52, -0.82, 0.18)), 0.28: ((0.30, -0.56, -0.77), (-0.52, -0.74, -0.34), (0.48, -0.85, 0.18)),
                 TR: ((0.62, 0.06, -0.78), (0.10, -0.80, -0.58), (0.94, -0.10, 0.32)), 0.55: ((0.62, 0.34, -0.70), (0.32, -0.72, -0.60), (0.90, 0.28, 0.26)), 0.66: ((0.56, 0.16, -0.80), (0.10, -0.74, -0.64), (0.93, 0.00, 0.28)), 0.86: SCHILD_WACHE})
    b.werkzeug('r', {
        0.00: WACHE,
        0.16: ((-0.247, -0.065, 0.783), (0.11, 0.04, 0.99), (-0.42, -0.90, 0.09)),
        0.28: ((-0.194, -0.010, 0.908), (0.34, 0.63, 0.70), (-0.12, -0.70, 0.70)),
        0.36: ((-0.188, -0.235, 0.855), (-0.03, 0.09, 1.00), (0.39, -0.92, 0.09)),
        TR: ((-0.062, -0.471, 0.630), (0.06, -0.80, 0.60), (0.62, -0.42, -0.66)),
        0.470: ((0.010, -0.474, 0.530), (0.52, -0.80, 0.26), (0.52, 0.05, -0.85)),
        0.51: ((0.078, -0.428, 0.450), (0.90, -0.42, -0.10), (0.20, 0.55, -0.80)),
        0.56: ((0.098, -0.392, 0.420), (0.96, -0.12, -0.24), (0.00, 0.80, -0.60)),
        0.64: ((0.070, -0.392, 0.440), (0.88, -0.42, -0.12), (0.22, 0.55, -0.78)),
        0.74: ((-0.080, -0.310, 0.500), (0.52, -0.76, 0.36), (0.25, -0.30, -0.90)),
        0.86: ((-0.185, -0.185, 0.570), (0.20, -0.56, 0.80), (0.04, -0.82, -0.57)),
    }, pol=(0.8, 0.7, -0.6), **sw)
    ferse = verlauf({0.0: 0.0, 0.30: 0.0, 0.44: 26.0, 0.60: 26.0, 0.80: 0.0}, True, False)
    b.fuss('oberschenkel_l', 'unterschenkel_l', ['fuss_l', 'zehen_l'], bw.standbahn(rig, 'l', dy=-0.060, hebe=lambda ph: float(ferse(ph)[0]), **fl), (0.25, -1, 0))
    b.fuss('oberschenkel_r', 'unterschenkel_r', ['fuss_r', 'zehen_r'], schrittbahn(rig, 'r', [(0.0, 0.080), (0.27, 0.080), (0.43, -0.215), (0.62, -0.215), (0.80, 0.080)], **fr), (-0.25, -1, 0))
    B.append(b)
    b.extra['trefferpunkt'] = treffpunkt(b, TR, 0.36, 0.0)
    # --- fallen: getroffen, taumelt zurück, Knie geben nach, sitzt auf, rollt auf den Rücken und bleibt liegen ---
    b = Neu(rig, 'fallen', 1.7, schleife=False)
    b.weich = False
    b.absenken = False
    b.extra = dict(luft=True)        # Sturz: die Füße verlassen ihren Platz (Hinweis für den Prüfer)
    P, W_ = liegepunkte(arm)
    b.liegen = (P, W_, 0.50)
    b.federn = verlauf({0.0: 0.0, 0.44: 0.0, 0.53: 0.030, 0.60: 0.022, 0.69: 0.004, 0.745: 0.010, 0.80: 0.0, 1.0: 0.0}, False, False)      # kurzes Nachfedern beim Aufschlag
    HY = 0.150
    b.pose(0.00, H0, **RUMPF, schulter_r=(0, 0, 0), schulter_l=(0, 0, 0), gehaenge=(0, 0, 0))
    b.pose(0.10, {'huefte': (0.006, 0.050, -0.040)}, huefte=(-8, -10, 0), bauch=(-6, 0, 0), brust=(-12, 8, 2), hals=(4, 0, 0), kopf=(12, 4, 0), schulter_r=(0, 0, 8), gehaenge=(0, -18, -8))
    b.pose(0.26, {'huefte': (0.000, 0.105, -0.150)}, huefte=(-10, -10, -2), bauch=(4, 0, -2), brust=(8, 4, -2), hals=(8, 2, 0), kopf=(14, 4, 0), gehaenge=(0, -75, -28))      # die Scheide dreht sich zur Seite, statt in den Boden zu stoßen
    b.pose(0.44, {'huefte': (-0.006, HY - 0.012, -0.360)}, huefte=(-26, -10, -3), bauch=(10, 0, -2), brust=(14, 2, -2), hals=(12, 0, 0), kopf=(16, 0, 0), gehaenge=(0, -90, -30))
    b.pose(0.58, {'huefte': (-0.010, HY, -0.450)}, huefte=(-64, -10, -2), bauch=(6, 0, -1), brust=(10, 0, -2), hals=(12, 0, 0), kopf=(16, 6, 0), gehaenge=(0, -92, -13))
    ENDE = dict(huefte=(-86, -10, 0), bauch=(-1, 0, -2), brust=(-1, 3, -3), schulter_r=(0, 0, 0), schulter_l=(0, 0, 0), gehaenge=(7, -100, 21))
    b.pose(0.70, {'huefte': (-0.010, HY, -0.455)}, **ENDE, hals=(4, 6, 0), kopf=(3, 12, 0))
    b.pose(0.76, {'huefte': (-0.010, HY, -0.455)}, **plus(ENDE, brust=(4, 0, 0)), hals=(6, 14, 0), kopf=(7, 28, 0))
    b.pose(0.84, {'huefte': (-0.010, HY, -0.455)}, **ENDE, hals=(2, 19, 0), kopf=(1, 41, 0))
    b.pose(1.00, {'huefte': (-0.010, HY, -0.455)}, **ENDE, hals=(2, 20, 0), kopf=(0, 45, 0))
    # Schildarm: fliegt zur Seite, der Schild landet flach neben dem Leib
    b.schildarm({0.0: SCHILD_WACHE, 0.12: ((0.66, -0.24, -0.70), (0.10, -0.86, -0.48), (0.90, 0.0, 0.42)), 0.30: ((0.78, -0.24, -0.56), (0.30, -0.90, -0.30), (0.72, 0.05, 0.68)),
                 0.52: ((0.84, -0.30, -0.36), (0.50, -0.80, -0.42), (0.46, 0.0, 0.88)), 0.70: ((0.80, -0.53, -0.08), (0.62, -0.78, -0.28), (0.24, 0.16, 1.0)), 0.76: ((0.80, -0.53, -0.04), (0.62, -0.78, -0.18), (0.20, 0.20, 1.0)), 0.84: SCHILD_LIEGT, 1.0: SCHILD_LIEGT})
    # Schwertarm: reißt hoch, fällt gestreckt zur Seite; die Klinge klappt zuletzt flach auf den Boden
    b.werkzeug('r', {
        0.00: WACHE,
        0.12: ((-0.270, -0.120, 0.720), (-0.10, -0.30, 0.95), (-0.30, -0.90, -0.30)),
        0.30: ((-0.330, 0.020, 0.600), (-0.30, 0.10, 0.95), (-0.70, -0.60, -0.10)),
        0.50: ((-0.350, 0.200, 0.360), (-0.35, 0.40, 0.85), (-0.85, -0.40, -0.10)),
        0.64: ((-0.345, 0.330, 0.150), (-0.36, 0.72, 0.60), (-0.90, -0.40, 0.0)),
        0.71: (KLINGE_LIEGT[0], (-0.36, 0.90, 0.16), (-0.93, -0.37, 0.0)),
        0.76: (KLINGE_LIEGT[0], (-0.36, 0.92, 0.06), (-0.93, -0.37, 0.0)),
        0.82: KLINGE_LIEGT, 1.00: KLINGE_LIEGT}, pol=(0.6, -0.2, -0.75), **sw)
    # linker Fuß bleibt stehen (Knie angewinkelt), rechtes Bein rutscht nach vorn und liegt gestreckt
    fl_, fr_ = rig.kopf[rig.nr['fuss_l']], rig.kopf[rig.nr['fuss_r']]
    Rl, Rr = dreh(0, 4, 0), dreh(0, -30, 0)
    kl, kr = fl_ + [-0.030, -0.060, 0], fr_ + [0.032, 0.080, 0]
    kl2 = np.array([kl[0] + 0.030, -0.150, kl[2]])
    b.fuss('oberschenkel_l', 'unterschenkel_l', ['fuss_l', 'zehen_l'], freibahn(rig, 'l', {
        0.0: (kl, Rl, 0), 0.10: (kl, Rl, 0), 0.20: ((kl + kl2) / 2 + [0, 0, 0.030], Rl @ dreh(-14), 0), 0.30: (kl2, Rl @ dreh(0, 8, 0), 0), 0.60: (kl2, Rl @ dreh(0, 8, 0), 0), 0.70: (kl2 + [0, 0, 0.012], Rl @ dreh(-9, 10, 0), 0), 0.78: (kl2, Rl @ dreh(0, 12, 0), 0), 1.0: (kl2, Rl @ dreh(0, 12, 0), 0)}), (0.10, -1, 0.6))
    LR = dreh(0, -38, 0) @ dreh(-74)
    kr2 = np.array([-0.128, -0.322, 0.047])
    b.fuss('oberschenkel_r', 'unterschenkel_r', ['fuss_r', 'zehen_r'], freibahn(rig, 'r', {
        0.0: (kr, Rr, 0), 0.08: (kr, Rr, 0), 0.20: (kr + [-0.012, -0.040, 0.030], Rr @ dreh(16), -16), 0.32: (np.array([-0.118, -0.050, kr[2]]), Rr, 0), 0.44: (np.array([-0.120, -0.120, kr[2] + 0.008]), Rr @ dreh(-20), 0),
        0.58: (np.array([-0.126, -0.255, 0.052]), dreh(0, -34, 0) @ dreh(-52), 0), 0.70: (kr2 + [0, 0.004, 0.022], LR, 0), 0.78: (kr2, LR, 0), 1.0: (kr2, LR, 0)}), (-0.10, -1, 0.6))
    B_ = dreh(-86, -10, 0).T
    b.pol_bahn = {'oberschenkel_l': verlauf({0.0: (0.15, -1, 0), 0.30: (0.15, -1, 0), 0.62: B_ @ e([0.22, -0.3, 1.0]), 1.0: B_ @ e([0.22, -0.3, 1.0])}, False, False),
                  'oberschenkel_r': verlauf({0.0: (-0.15, -1, 0), 0.30: (-0.15, -1, 0), 0.62: B_ @ e([-0.35, -0.2, 1.0]), 1.0: B_ @ e([-0.35, -0.2, 1.0])}, False, False)}
    B.append(b)
    return B
