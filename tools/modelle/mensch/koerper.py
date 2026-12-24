"""Schritt 1: Aus dem neutralen Grundkörper wird ein kräftiger Mann – Körperbau, Gesicht, halb geschlossene Hände, Skelett."""
from werk import *
from lib import mensch, skelett


# --- Gesicht: mit den Fingern in Ton gedacht, Maße in den Koordinaten des Grundkörpers (Kopf etwa 0,14 hoch) ---
def gesicht(ob, alt=1.0, hager=1.0):
    z = lambda m, r, v, kern=0.0: sk.ziehen(ob, m, r, v, kern, spiegeln=abs(m[0]) > 1e-6)  # noqa: E731
    # Schädel: Kiefer breit, Stirn etwas zurück
    sk.dehnen(ob, (0, -0.035, 0.885), (0.075, 0.075, 0.05), (1.14, 1.0, 1.0))
    z((0.030, -0.045, 0.874), (0.026, 0.034, 0.020), (0.0045, -0.001, -0.0018))         # Kieferwinkel
    z((0.0, -0.088, 0.866), (0.026, 0.024, 0.018), (0, -0.0045, -0.0030))              # Kinn vor und tiefer
    z((0.013, -0.086, 0.867), 0.015, (0.003, -0.0012, 0))                             # Kinn eckig
    z((0.018, -0.092, 0.9440), (0.024, 0.020, 0.0125), (0.0004, -0.0032, -0.0008))     # Brauenwulst, weich auslaufend
    z((0.0, -0.092, 0.942), (0.012, 0.016, 0.011), (0, -0.0022, -0.0004))               # über der Nasenwurzel
    z((0.029, -0.080, 0.9420), (0.014, 0.016, 0.011), (0.0, -0.0014, -0.0018))          # Brauen außen, hängen übers Lid
    z((0.0, -0.086, 0.966), (0.045, 0.024, 0.022), (0, 0.0022, 0))                      # Stirn weicht zurück
    # Nase: kräftig, leichter Höcker, breite Flügel
    z((0.0, -0.098, 0.9235), (0.0085, 0.014, 0.012), (0, -0.0036, 0.0))
    z((0.0, -0.105, 0.908), (0.013, 0.020, 0.013), (0, -0.0034, -0.0010))
    z((0.0, -0.100, 0.9040), (0.009, 0.012, 0.007), (0, 0.0, 0.0012))
    z((0.0085, -0.093, 0.9060), (0.0085, 0.013, 0.0085), (0.0030, -0.0012, 0.0004))
    z((0.0055, -0.096, 0.917), (0.007, 0.012, 0.014), (0.0020, -0.0008, 0))
    # Wangen: Jochbein vor, darunter leicht hohl
    z((0.034, -0.070, 0.9170), (0.018, 0.024, 0.012), (0.0022, -0.0024, 0.0004))
    z((0.034, -0.062, 0.8965), (0.018, 0.028, 0.016), (-0.0018 * hager, 0.0012 * hager, 0))
    z((0.040, -0.055, 0.942), (0.014, 0.024, 0.016), (-0.0014, 0, 0))                    # Schläfe
    # Mund: schmaler, breiter Strich
    z((0.0, -0.094, 0.8840), (0.020, 0.014, 0.0055), (0, 0.0018, 0.0004))
    z((0.0, -0.095, 0.8925), (0.018, 0.012, 0.0045), (0, 0.0012, -0.0006))
    z((0.017, -0.085, 0.8875), (0.009, 0.012, 0.008), (0.0020, 0.0004, -0.0008))
    # Lider: etwas müde, Tränensäcke
    z((0.019, -0.0955, 0.9350), (0.013, 0.010, 0.0042), (0, -0.0010, -0.0024))
    z((0.0195, -0.0935, 0.9238), (0.012, 0.010, 0.0034), (0, -0.0006, 0.0010))          # Unterlid etwas hoch: gegen die Sonne zusammengekniffen
    z((0.019, -0.092, 0.9180), (0.012, 0.010, 0.0055), (0, -0.0014 * alt, -0.0004))
    # Ohren größer
    P = szene.punkte(ob)
    for s in (1, -1):
        m = np.array([s * 0.046, -0.014, 0.916])
        o = sk.maske_kugel(P, (s * 0.053, -0.010, 0.916), (0.012, 0.020, 0.026), 0.5)
        P = P + o[:, None] * (P - m) * [0.10, 0.22, 0.24]
    szene.setze_punkte(ob, P)
    z((0.0, -0.045, 0.846), (0.008, 0.010, 0.009), (0, -0.0045, 0))                     # Kehlkopf


def rumpf(ob):
    """Männlicher Oberkörper (auch für die Hilfshaut): flache Brust, kräftiger Nacken, kleiner Bauch."""
    z = lambda m, r, v, kern=0.0: sk.ziehen(ob, m, r, v, kern, spiegeln=abs(m[0]) > 1e-6)  # noqa: E731
    z((0.040, -0.100, 0.697), (0.048, 0.045, 0.045), (0, 0.023, 0.0), 0.1)
    z((0.045, -0.080, 0.757), (0.055, 0.045, 0.040), (0, -0.006, 0))
    z((0.0, -0.090, 0.640), (0.085, 0.055, 0.095), (0, -0.009, 0))
    z((0.050, 0.000, 0.826), (0.045, 0.035, 0.028), (0, 0.002, 0.009))
    z((0.060, 0.035, 0.770), (0.060, 0.040, 0.060), (0.002, 0.006, 0))


def gesicht_fein(ob, alt=1.0):
    """Falten und Poren auf dem stark unterteilten Kopf (Grundkörper-Koordinaten)."""
    P = szene.punkte(ob)
    vorn = sk.weich(P[:, 1], -0.03, -0.06)
    h = np.zeros(len(P))
    A = P * [1, 1, 1]
    A[:, 0] = np.abs(A[:, 0])
    uneben = 0.0010 * sk.rauschen(P, 60, 2, 3)

    def furche(punkte, breite, tiefe):
        L = formen.kurve(np.array(punkte, float), 24)
        d, s = sk.linie_abstand(A + np.c_[uneben, uneben, -uneben], L)
        lg = np.linalg.norm(np.diff(L, axis=0), axis=1).sum()
        t = np.clip(s / lg, 0, 1)
        aus = np.sin(np.pi * np.clip(t * 0.9 + 0.05, 0, 1)) ** 0.7
        return tiefe * aus * (-np.exp(-(d / breite) ** 2) + 0.35 * np.exp(-((d - 2.1 * breite) / breite) ** 2))
    # Stirnfalten, Zornesfalten, Nase-Mund-Falte, Krähenfüße, unter den Augen
    for z0, t in ((0.9545, 0.8), (0.9610, 1.0), (0.9680, 0.7)):
        h += furche([(0, -0.094, z0), (0.012, -0.092, z0 + 0.0012), (0.026, -0.083, z0 + 0.0005), (0.034, -0.073, z0 - 0.003)], 0.0011, 0.0010 * t * alt)
    h += furche([(0.0042, -0.098, 0.9385), (0.0038, -0.098, 0.944), (0.0052, -0.096, 0.950)], 0.0010, 0.0007 * alt)
    h += furche([(0.0115, -0.098, 0.9085), (0.0175, -0.093, 0.9010), (0.0215, -0.088, 0.8920), (0.0225, -0.083, 0.8830)], 0.0016, 0.0024 * alt)
    for dz, l in ((-0.0050, 0.9), (-0.0018, 1.0), (0.0016, 1.0), (0.0048, 0.8)):      # Krähenfüße
        h += furche([(0.0300, -0.080, 0.9272 + dz * 0.35), (0.0350, -0.074, 0.9268 + dz), (0.0350 + 0.0060 * l, -0.0650, 0.9258 + dz * 1.9)], 0.0008, 0.0010 * alt)
    h += furche([(0.0090, -0.0930, 0.9318), (0.0135, -0.0965, 0.9348), (0.0200, -0.0965, 0.9352), (0.0265, -0.0900, 0.9330), (0.0300, -0.0830, 0.9290)], 0.0008, 0.0016)      # Falte über dem Oberlid
    h += furche([(0.0100, -0.092, 0.9215), (0.017, -0.093, 0.9165), (0.026, -0.086, 0.9185)], 0.0010, 0.0010 * alt)
    h += furche([(0.0135, -0.091, 0.9150), (0.021, -0.088, 0.9115), (0.029, -0.081, 0.9130)], 0.0012, 0.0010 * alt)
    h += furche([(0.0290, -0.0800, 0.9060), (0.0325, -0.0730, 0.8960), (0.0310, -0.0720, 0.8850), (0.0270, -0.0760, 0.8770)], 0.0017, 0.0019 * alt)      # Wangenfurche
    h += furche([(0.0345, -0.0700, 0.9040), (0.0385, -0.0620, 0.8950), (0.0375, -0.0600, 0.8850)], 0.0013, 0.0011 * alt)
    kerben = h * vorn
    # Jochbein, Brauenwulst und Unterkiefer deutlicher
    h += 0.0018 * alt * sk.maske_kugel(A, (0.032, -0.074, 0.9165), (0.015, 0.02, 0.0085)) - 0.0016 * alt * sk.maske_kugel(A, (0.036, -0.062, 0.9010), (0.014, 0.022, 0.012))
    h += 0.0014 * sk.maske_kugel(A, (0.020, -0.094, 0.9425), (0.018, 0.02, 0.0065)) - 0.0012 * sk.maske_kugel(A, (0.043, -0.055, 0.9400), (0.013, 0.024, 0.014))
    # Backenknochen-Unruhe, Poren
    h += 0.00045 * sk.rauschen(P, 95, 3, 1) + 0.00022 * sk.rauschen(P, 260, 2, 2)
    kopf = sk.weich(P[:, 2], 0.845, 0.865)
    sk.verschieben(ob, h * vorn * kopf)
    return kerben * kopf      # Tiefe der Falten: dort wird die Haut auch dunkler gemalt


# --- Hände halb schließen: so liegt später ein Stiel glaubhaft darin ---
def haende_schliessen(P, g, A=None, beuge=dict(r=(34, 66, 48), l=(25, 52, 38)), daumen=dict(r=(10, 26, 38), l=(8, 20, 28))):
    """P: Punkte des Körpers; g: Gelenke. Finger werden an ihren drei Gelenken gebeugt (rechts fester: dort liegt das Werkzeug)."""
    P = P.copy()
    g = dict(g)
    for s, f in (('l', 1), ('r', -1)):
        q = lambda k: g[f'{s}-finger-{k}']  # noqa: E731,B023
        ketten = {i: np.array([q(f'{i}-{j}') for j in (1, 2, 3, 4)]) for i in (1, 2, 3, 4, 5)}
        flach = _handflaeche(g, s)     # vor dem Beugen messen
        hand = np.linalg.norm(P - g[f'{s}-hand'], axis=1) < 0.13
        hand &= (P[:, 0] * f > 0.2) & (P[:, 2] < g[f'{s}-hand'][2] + 0.03)
        # zu welchem Finger gehört ein Punkt?
        D = np.full((len(P), 6), 9.0)
        for i, K in ketten.items():
            D[hand, i] = sk.linie_abstand(P[hand], np.vstack([K, K[3] + (K[3] - K[2]) * 0.5]))[0]
        wer = D.argmin(1)
        nahe = sk.weich(D.min(1), 0.030, 0.014)
        alt = P.copy()
        quer = q('5-1') - q('2-1')
        quer /= np.linalg.norm(quer)
        for i, K in ketten.items():
            m = hand & (wer == i)
            w0 = daumen[s] if i == 1 else beuge[s]
            K = K.copy()
            for j in range(3):
                u = K[j + 1] - K[j]
                l = np.linalg.norm(u)
                u /= l
                if i == 1:  # Daumen: zur Handfläche hin
                    fl = np.cross(quer, ketten[3][1] - ketten[3][0])
                    a = np.cross(u, fl / np.linalg.norm(fl) * f)
                    a = np.cross(ketten[2][1] - K[3], u)
                    a = -a
                else:
                    a = quer - u * (quer @ u)
                    a = a * f
                a = a / np.linalg.norm(a)
                # Beugerichtung prüfen: Fingerspitze soll zur Handwurzel/Daumenseite wandern
                t = (P - K[j]) @ u
                a_ = sk.weich(t, -0.30 * l, 0.30 * l) * m * (nahe if j == 0 else 1)
                win = np.radians(w0[j] * (1.0 if i == 1 else (0.85 + 0.08 * (i - 2))))
                if j == 0:       # Drehsinn am ersten Gelenk festlegen (danach zeigt der Finger schon woanders hin)
                    richt = -1.0 if i != 1 and np.cross(a, u) @ flach < 0 else 1.0
                R = lambda w: _um(a, w * richt)  # noqa: E731,B023
                k = np.nonzero(a_ > 0)[0]
                for st in np.unique(np.round(a_[k] * 40)):
                    kk = k[np.round(a_[k] * 40) == st]
                    P[kk] = (P[kk] - K[j]) @ R(win * st / 40).T + K[j]
                K[j + 1:] = (K[j + 1:] - K[j]) @ R(win).T + K[j]
            for j in (1, 2, 3, 4):
                g[f'{s}-finger-{i}-{j}'] = K[j - 1]
        # Zwischen den Fingern ausgleichen, damit nichts reißt
        if A is not None:
            v = P - alt
            rand = hand & (nahe > 0.02)
            w = np.zeros(len(P))
            w[hand] = sk.weich(D[hand].min(1), 0.006, 0.013)
            for _ in range(30):
                v = v + 0.5 * w[:, None] * (A @ v - v)
            P = alt + v
    return P, g


def _handflaeche(g, s):
    """Richtung aus der Handfläche heraus (dorthin, wohin sich die Finger schließen)."""
    a = g[f'{s}-finger-5-1'] - g[f'{s}-finger-2-1']
    b = (g[f'{s}-finger-3-1'] - g[f'{s}-hand'])
    n = np.cross(a, b)
    n /= np.linalg.norm(n)
    # gebeugte Finger zeigen zur Handfläche; bei gestreckter Hand entscheidet der Daumen
    q = lambda k: g[f'{s}-finger-{k}']  # noqa: E731
    e = lambda v: v / np.linalg.norm(v)  # noqa: E731
    d = sum(e(q(f'{i}-3') - q(f'{i}-2')) for i in (2, 3, 4))
    if abs(d @ n) < 1.5:
        d = g[f'{s}-finger-1-4'] - g[f'{s}-finger-1-1']
    return n if n @ d > 0 else -n


def _um(a, w):
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(w) * K + (1 - np.cos(w)) * K @ K


# --- Körperbau: jeder Knochen bekommt eigene Maße (quer, tief, lang) ---
MASSE = dict(
    huefte=(0.98, 1.04, 0.955), bauch=(1.12, 1.09, 0.955), brust=(1.18, 1.16, 0.965), hals=(1.17, 1.15, 1.06), kopf=(0.985, 0.975, 0.975),
    schulter=(1.0, 1.22, 1.18), oberarm=(1.25, 1.25, 0.99), unterarm=(1.23, 1.23, 0.99), hand=(1.12, 1.12, 1.05), finger=(1.12, 1.12, 1.05), daumen=(1.12, 1.12, 1.05),
    oberschenkel=(1.07, 1.10, 1.02), unterschenkel=(1.10, 1.12, 1.045), fuss=(0.86, 1.0, 0.92), zehen=(0.86, 1.0, 0.92), wurzel=(1, 1, 1))
KOPF = 0.985 / 1.06      # Hut und Helm sind für einen etwas größeren Kopf gezeichnet


class Bau:
    """Rechnet Punkte vom Grundkörper auf den kräftigen Körper um (für Haut, Hilfsnetze, Augen und Gelenke gleich)."""

    def __init__(self, arm):
        B = arm.data.bones
        self.n = [b.name for b in B]
        self.K = np.array([b.head_local[:] for b in B])
        S = []
        for b in B:
            q, t, l = MASSE[b.name.split('_')[0]]
            u = np.array(b.tail_local) - np.array(b.head_local)
            u /= np.linalg.norm(u)
            if b.name.split('_')[0] in ('huefte', 'bauch', 'brust', 'hals', 'kopf', 'wurzel', 'fuss', 'zehen'):
                S.append(np.diag([q, t, l] if 'fuss' not in b.name and 'zehen' not in b.name else [q, l, t]))
            else:
                S.append(np.eye(3) * q + (l - q) * np.outer(u, u))
        self.S = np.array(S)
        self.K2 = self.K.copy()
        for i, b in enumerate(B):
            if b.parent:
                e = self.n.index(b.parent.name)
                self.K2[i] = self.K2[e] + self.S[e] @ (self.K[i] - self.K[e])
        self.z0, self.m = 0.0, 1.0

    def __call__(self, P, W):
        Q = np.einsum('nb,bij,nj->ni', W, self.S, P) + W @ (self.K2 - np.einsum('bij,bj->bi', self.S, self.K))
        Q = Q * self.m
        Q[:, 2] -= self.z0
        return Q

    def gelenk(self, p, knochen):
        i = self.n.index(knochen)
        q = (self.K2[i] + self.S[i] @ (np.asarray(p) - self.K[i])) * self.m
        q[2] -= self.z0
        return q


def _wer(k):
    s = k[0]
    if k[1] != '-':
        return {'pelvis': 'huefte', 'spine-3': 'huefte', 'spine-4': 'huefte', 'spine-2': 'bauch', 'spine-1': 'brust', 'neck': 'brust', 'head': 'hals'}.get(k, 'kopf' if k not in ('ground',) else 'wurzel')
    r = k[2:]
    if r.startswith('finger-1'):
        return f'daumen_{s}'
    if r.startswith('finger'):
        return f'finger_{s}' if not r.endswith('-1') else f'hand_{s}'
    if r.startswith('toe'):
        return f'fuss_{s}'
    return {'clavicle': 'brust', 'scapula': 'brust', 'shoulder': f'schulter_{s}', 'elbow': f'oberarm_{s}', 'hand': f'unterarm_{s}', 'hand-2': f'hand_{s}', 'hand-3': f'hand_{s}',
            'upper-leg': 'huefte', 'knee': f'oberschenkel_{s}', 'ankle': f'unterschenkel_{s}', 'foot-1': f'fuss_{s}', 'foot-2': f'fuss_{s}'}.get(r, 'kopf')


def knochenliste(g):
    """Gemeinsames Skelett beider Figuren: Mensch + Werkzeug, Schild, Last, Feder/Hut, Tasche."""
    K = skelett.mensch_knochen(g)
    d = {n: (np.array(k), np.array(s)) for n, _, k, s in K}
    for s, werk in (('r', 'werkzeug_r'), ('l', 'werkzeug_l')):
        # Griff liegt quer in der Hand: von der Kleinfinger- zur Zeigefingerseite, zwischen Handfläche und Fingern
        fl = _handflaeche(g, s)
        a = (g[f'{s}-finger-2-1'] + g[f'{s}-finger-2-2']) / 2
        b = (g[f'{s}-finger-5-1'] + g[f'{s}-finger-5-2']) / 2
        m = (a + b) / 2 + fl * 0.017
        u = (a - b) / np.linalg.norm(a - b)
        K.append((werk, f'hand_{s}', m, m + u * 0.06))
    e, h = d['unterarm_l']
    K.append(('schild_l', 'unterarm_l', e + (h - e) * 0.55, e + (h - e) * 0.55 + [0.04, 0, 0]))
    K.append(('last', 'brust', d['oberarm_r'][0] + [0.01, 0.0, 0.05], d['oberarm_r'][0] + [0.01, 0.0, 0.11]))
    K.append(('feder', 'kopf', d['kopf'][0] + [0, 0.055, 0.055], d['kopf'][0] + [0, 0.10, 0.10]))
    K.append(('gehaenge', 'huefte', np.array([0.125, -0.012, 0.590]), np.array([0.125, 0.030, 0.520])))      # Schwertscheide an der linken Hüfte
    return K


# Der Schwertkämpfer hält links den Schildgriff: gleicher Körper, gleiches Skelett, nur die linke Faust ist geschlossen
FAUST_L = dict(l=(38, 74, 54), r=(34, 66, 48))
DAUMEN_L = dict(l=(12, 28, 40), r=(10, 26, 38))


def bauen(wer='arbeiter'):
    szene.leeren()
    k0, g0, h0 = mensch.laden(hilfen=['helper-tights', 'helper-l-eye', 'helper-r-eye'])
    # Gewichte am unveränderten Körper bestimmen (die Wärme-Rechnung mag offene Hände)
    arm0 = skelett.bauen(skelett.mensch_knochen(g0), 'skelett0')
    skelett.gewichte_waerme(k0, arm0)
    W = skelett.lesen(k0, arm0)
    bau = Bau(arm0)
    k0.modifiers.clear()
    k0.parent = None
    gesicht(k0)
    rumpf(k0)
    rumpf(h0['helper-tights'])
    P, g1 = haende_schliessen(szene.punkte(k0), g0, sk._mittelmatrix(k0))
    ga = g1                  # Skelett richtet sich immer nach der Hand des Holzfällers
    if wer == 'soldat':
        P, g1 = haende_schliessen(szene.punkte(k0), g0, sk._mittelmatrix(k0), FAUST_L, DAUMEN_L)
    szene.setze_punkte(k0, P)
    # auf Höhe 1,0 bringen, Füße auf 0
    Q = bau(P, W)
    bau.m = 1 / np.ptp(Q[:, 2])
    bau.z0 = (Q[:, 2] * bau.m).min()
    szene.setze_punkte(k0, bau(P, W))
    g = {k: bau.gelenk(p, _wer(k)) for k, p in g1.items() if 'eye-target' not in k}
    arm = skelett.bauen(knochenliste({k: bau.gelenk(p, _wer(k)) for k, p in ga.items() if 'eye-target' not in k}), 'skelett')
    n0, n1 = skelett.namen(arm0), skelett.namen(arm)
    W1 = np.zeros((len(W), len(n1)))
    for i, n in enumerate(n0):
        W1[:, n1.index(n)] = W[:, i]
    tr = h0['helper-tights']
    W1 = skelett.setzen(k0, arm, W1)
    # Hilfshaut (Grundlage für Kleidung): gleiche Umrechnung mit übertragenen Gewichten
    roh = szene.kopie(k0, 'roh')
    roh.modifiers.clear()
    roh.parent = None
    ungeformt, _, _ = mensch.laden('ungeformt')
    rumpf(ungeformt)
    Wt = skelett.uebertragen(ungeformt, tr, arm0, W, glatt=2)
    szene.setze_punkte(tr, bau(szene.punkte(tr), Wt))
    Wt1 = np.zeros((len(Wt), len(n1)))
    for i, n in enumerate(n0):
        Wt1[:, n1.index(n)] = Wt[:, i]
    skelett.setzen(tr, arm, Wt1)
    tr.name = 'hilfshaut'
    We = np.zeros((72, len(n0)))
    We[:, n0.index('kopf')] = 1
    for s in 'lr':
        o = h0[f'helper-{s}-eye']
        o.name = f'auge_{s}'
        szene.setze_punkte(o, bau(szene.punkte(o), We))
    k0.name = 'koerper'
    szene.loeschen(roh, ungeformt, arm0)
    sichern('koerper_s' if wer == 'soldat' else 'koerper', k0, tr, h0['helper-l-eye'], h0['helper-r-eye'], arm, **{'g_' + k: v for k, v in g.items()}, bau_m=bau.m, bau_z0=bau.z0, kopf_K=bau.K[n0.index('kopf')], kopf_K2=bau.K2[n0.index('kopf')], kopf_S=bau.S[n0.index('kopf')])
    return k0


def gelenke():
    return {k[2:]: v for k, v in zahlen('koerper').items() if k.startswith('g_')}


def kopfmass():
    """Umrechnung Grundkörper-Koordinaten (Gesicht) ↔ fertiger Körper, für Punkte am Kopf."""
    z = zahlen('koerper')
    m, z0, K, K2, S = z['bau_m'], z['bau_z0'], z['kopf_K'], z['kopf_K2'], z['kopf_S']

    def hin(P):
        return ((np.asarray(P) - K) @ S.T + K2) * m - [0, 0, z0]

    def her(P):
        return ((np.asarray(P) + [0, 0, z0]) / m - K2) @ np.linalg.inv(S).T + K
    return hin, her


if __name__ == '__main__':
    bauen()
    bauen('soldat')
