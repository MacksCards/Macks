"""Gemeinsames für alle Tierbewegungen: Beine führen (fest am Boden, frei in der Luft, am Leib hängend), Tritte, Lebenszeichen.
Maße in cm. Vorzeichen siehe lib/bewegung.py: nicken + heißt bei Rumpf, Hals und Kopf „vorn senken“, bei hängenden
Beinteilen „nach hinten“; neigen + = Rücken kippt zur linken Körperseite; drehen + = nach links."""
from formbau import *
from lib import bewegung as bw
from lib.bewegung import dreh

BEINE = ('vl', 'vr', 'hl', 'hr')
LID_WINKEL = 60


def cm(*a):
    return tuple(np.array(a, float) * CM)


def lauf(schluessel, weich_=False):
    """Verlauf ohne Schleife; Werte Zahl oder Tupel."""
    if any(np.ndim(w) for w in schluessel.values()):     # einzelne Zahl zwischen Winkeln = nur nicken
        schluessel = {p: w if np.ndim(w) else (w, 0, 0) for p, w in schluessel.items()}
    return bw.verlauf(schluessel, schleife=False, weich=weich_)


def huegel(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return np.sin(np.pi * t) ** 2


def stufe(ph, a, b):
    u = np.clip((ph - a) / (b - a), 0, 1)
    return float(u * u * (3 - 2 * u))


def mehr(basis, **k):
    q = dict(basis)
    q.update(k)
    return q


def _dreh_mischen(A, B, w):
    from mathutils import Matrix
    a, b = Matrix(A.tolist()).to_quaternion(), Matrix(B.tolist()).to_quaternion()
    return np.array(a.slerp(b, w).to_matrix())


class Gangwerk:
    def __init__(self, t, rig):
        self.t, self.rig = t, rig

    def gelenke(self, k):
        s = v3(1 if k[1] == 'l' else -1, 1, 1)
        Q = self.t.VORN if k[0] == 'v' else self.t.HINTEN
        return Q[-3] * s, Q[-2] * s, Q[-1] * s

    @staticmethod
    def knoten(k):
        return dict(v=('oberarm', 'unterarm', v3(0, 1, 0)), h=('oberschenkel', 'unterschenkel', v3(0, -1, 0)))[k[0]]

    def bein(self, bew, k, roehre=0.0, huf=0.0, frei=0.0, ort=None, versatz=(0, 0, 0), luft=0.0, leib=0.0, leib_ort=(0, 0, 0), leib_roehre=0.0, leib_huf=0.0, pol=None, boden=True):
        """Ein Bein führen; alle Angaben Zahl/Tupel oder Funktion(phase).
        frei = 0: der Huf steht fest (um „versatz“ verschoben) und flach; frei = 1: das Fußwurzel-/Sprunggelenk liegt am „ort“ (cm).
        roehre/huf: Winkel gegen die Ruhelage. luft: so hoch bleibt der Huf mindestens über dem Boden.
        leib = 1: das Bein hängt am Rumpf (Gelenk um „leib_ort“ verschoben, Winkel gegen den Rumpf) – fürs Umfallen und Liegen."""
        t, rig = self.t, self.rig
        C, F, S = self.gelenke(k)
        fn = lambda q: q if callable(q) else (lambda ph: np.atleast_1d(np.asarray(q, float)))  # noqa: E731
        g = {n: fn(q) for n, q in dict(r=roehre, h=huf, w=frei, o=C if ort is None else ort, v=versatz, l=luft, b=leib, bo=leib_ort, br=leib_roehre, bh=leib_huf).items()}
        rn, hn = f'roehre_{k}', f'huf_{k}'
        hc = rig.kopf[rig.nr[rn]]
        ob, un, p = self.knoten(k)
        wurzel = rig.nr['brust' if k[0] == 'v' else 'huefte']
        um = lambda w: dreh(*(list(np.atleast_1d(w)) + [0, 0])[:3])  # noqa: E731
        lang = t.HUF_LANG
        merk = {}

        def bahn(ph):
            Dr, Dh = um(g['r'](ph)), um(g['h'](ph))
            w = float(np.clip(g['w'](ph)[0], 0, 1))
            z = (F + g['v'](ph) - Dr @ (F - C)) * (1 - w) + np.asarray(g['o'](ph)) * w
            b = float(np.clip(g['b'](ph)[0], 0, 1))
            if b > 0:
                if ph not in merk:
                    merk[ph] = rig.rechne(*bew._roh(ph))
                D, H = merk[ph]
                Db = D[wurzel]
                zb = (H[wurzel] - rig.kopf[wurzel]) / CM + rig.kopf[wurzel] / CM + Db @ (C + np.asarray(g['bo'](ph)) - rig.kopf[wurzel] / CM)
                z = z * (1 - b) + zb * b
                Dr = _dreh_mischen(Dr, Db @ um(g['br'](ph)), b)
                Dh = _dreh_mischen(Dh, Db @ um(g['bh'](ph)), b)
            if boden:
                fe = z + Dr @ (F - C)
                tief = min((fe + Dh @ (S * [1, 1, 0] + v3(x, y, zz) - F))[2] for x in (-t.HUF_LANG * 0.4 * (b > 0), t.HUF_LANG * 0.4 * (b > 0)) for y, zz in ((0, 0), (lang, 0), (lang * 0.16, lang * 0.5), (lang * 1.08, lang * 0.45)))
                li = float(g['l'](ph)[0])
                if tief < li:
                    z = z + [0, 0, li - tief]
                if b > 0 and z[2] < 5:
                    z = z * [1, 1, 0] + [0, 0, 5]
            return {rn: Dr, hn: Dh}, rn, hc, z * CM
        bew.fuss(f'{ob}_{k}', f'{un}_{k}', [rn, hn], bahn, p if pol is None else np.asarray(pol, float))

    def tritt(self, g, k, weg, beginn, stand, hub, mitte, winkel, knick, seitlich=0.0, frei=0.75, rasch=0.0):
        """Schritt: Huf steht flach und fest, hebt sich zügig, schwingt nach vorn (weg, hub, mitte in cm).
        rasch: > 0 = Huf kommt nach dem Abheben schnell mit (Galopp), Anteil der Beschleunigung am Schwung."""
        rig, t = self.rig, self.t
        C, F, S = self.gelenke(k)
        rn = [f'roehre_{k}', f'huf_{k}']
        s = 1 if k[1] == 'l' else -1
        sohle = (S * [1, 1, 0] + [0, t.HUF_LANG * 0.46, 0]) * CM
        ob, un, pol = self.knoten(k)
        b0 = bw.trittbahn(rig, rn, sohle, weg * CM, beginn, stand, hub * CM, mitte=mitte * CM, seitlich=-s * seitlich * CM, winkel={rn[0]: winkel}, abknicken=knick, huflaenge=t.HUF_LANG * CM * 1.05)
        W, m = weg * CM, mitte * CM

        def vor(u):
            if not rasch:
                return u ** 3 * (10 - 15 * u + 6 * u * u)
            f_ = lambda v: v * v * v / rasch ** 2 * (1 - v / (2 * rasch)) if v < rasch else v - rasch / 2  # noqa: E731
            return (f_(u) if u <= 0.5 else 2 * f_(0.5) - f_(1 - u)) / (2 * f_(0.5))

        def b(ph):
            D, huf, p, q = b0(ph)
            x = (ph - beginn) % 1.0
            if rasch:                                       # schneller Lauf: zwischen zwei Bildern taucht der Huf sonst etwas ein
                q = np.array(q, float) + [0, 0, 0.45 * CM]
            if x >= stand - 1e-9:
                u = min(max((x - stand) / (1 - stand), 0.0), 1.0)
                q = np.array(q, float)
                q[1] = p[1] + m - W * stand / 2 + W * x - W * vor(u)
                if rasch and u < 0.18:                      # der Huf rollt erst über die Spitze ab, wenn er frei ist
                    w = u / 0.18
                    a = np.degrees(np.arctan2(D[rn[1]][2, 1], D[rn[1]][1, 1]))
                    a = a if np.allclose(dreh(a, 0, 0), D[rn[1]], atol=1e-6) else -a
                    D[rn[1]] = dreh(a * w * w * (3 - 2 * w), 0, 0)
                q[2] += frei * CM * np.sin(np.pi * u) ** 0.35 * (1 - np.sin(np.pi * u))
            return D, huf, p, q
        b.stand = (beginn, stand)
        g.fuss(f'{ob}_{k}', f'{un}_{k}', rn, b, pol)

    def spitze(self, k, grad):
        """Verschiebung (cm), damit die Hufspitze stehen bleibt, wenn der Huf um „grad“ nach vorn kippt."""
        _, F, S = self.gelenke(k)
        a = S * [1, 1, 0] - F
        return a - dreh(grad, 0, 0) @ a

    # --- kleine Lebenszeichen ---
    def leben(self, bew, atem=3, tiefe=0.45, ohren=(), kauen=(), schweif=(), blinzeln=(), breit=None, kau=(3.6, 4.2)):
        """atem: Züge je Schleife; ohren: (Seite, Beginn, Ende, Stärke); kauen: (Beginn, Ende, Anzahl); schweif: (Beginn, Ende,
        Ausschlag, Schläge je Sekunde); blinzeln: Zeitpunkte; breit: Funktion 0..1, wie sehr der liegende Bauch auseinandergeht."""
        t_, n = self.t, self.rig.nr
        a_ = v3(0, np.cos(t_.LID_NEIG), -np.sin(t_.LID_NEIG)) @ t_.K.M
        k_ = np.array([[0, -a_[2], a_[1]], [a_[2], 0, -a_[0]], [-a_[1], a_[0], 0]])
        sw = [k for k in ('schwanz1', 'schwanz2', 'schwanz3') if k in n]

        def z(ph, R, t):
            a = (0.5 - 0.5 * np.cos(2 * np.pi * atem * ph)) ** 1.2
            for s, q in (('l', 1), ('r', -1)):
                if f'flanke_{s}' in n:
                    l_ = 0.0 if breit is None else float(np.ravel(breit(ph))[0])
                    t[n[f'flanke_{s}']] = np.array([q * (tiefe * a + 3.0 * l_), 0, 0.12 * a + 0.6 * l_]) * CM
                w_ = max([1 - abs((ph - b) * bew.dauer) / 0.115 for b in blinzeln] + [0.0])
                w_ = np.radians(-q * LID_WINKEL * min(1.0, w_ * 1.5))
                R[n[f'lid_{s}']] = np.eye(3) + np.sin(w_) * k_ + (1 - np.cos(w_)) * k_ @ k_
            for s, b, e, st in ohren:
                h = huegel(ph, b, e)
                w = np.sin((ph - b) * bew.dauer * 2 * np.pi * 2.1)
                q = 1 if s == 'l' else -1
                i = n[f'ohr_{s}']
                R[i] = R[i] @ dreh(0, -q * st * h * (0.70 + 0.30 * w), q * st * 0.12 * h)
            for b, e, m in kauen:
                u = (ph - b) / (e - b)
                if 0 < u < 1:
                    h = min(1, u * m * 0.8, (1 - u) * m * 0.8)
                    p = 2 * np.pi * u * m
                    R[n['kiefer']] = R[n['kiefer']] @ dreh(h * (kau[0] - kau[0] * np.cos(p)), h * kau[1] * np.sin(p + 0.6), 0)
            for b, e, st, hz in schweif:
                h = huegel(ph, b, e)
                for i, s in enumerate(sw):                                 # die Spitze schwingt hinterher
                    w = np.sin((ph - b) * bew.dauer * 2 * np.pi * hz - i * 0.9)
                    R[n[s]] = R[n[s]] @ dreh(4 * h * (i == 0), 0, st * h * w * (0.35 + 0.35 * i))
        bew.zusatz.append(z)

    def tief(self, pose, lage, knochen, punkt, z, stell, spanne=(-1.0, 2.5), dehnen=None):
        """Haltung so beugen, dass „punkt“ (cm, Ruhelage, am Knochen) auf Höhe z (cm) kommt. stell(k) → zusätzliche Winkel je Knochen.
        dehnen(k) → Verschiebung je Knochen (cm; der Hals streckt sich): dann kommt (Winkel, Verschiebungen) zurück."""
        r = self.rig

        def hoehe(k):
            R = np.tile(np.eye(3), (len(r.namen), 1, 1))
            t = np.zeros((len(r.namen), 3))
            for n, w in {**pose, **stell(k)}.items():
                R[r.nr[n]] = dreh(*w)
            t[r.nr['huefte']] = np.asarray(lage, float) * CM
            for n, v in (dehnen(k) if dehnen else {}).items():
                t[r.nr[n]] = np.asarray(v, float) * CM
            return r.punkt(*r.rechne(R, t), knochen, np.asarray(punkt, float) * CM)[2] / CM
        ks = np.linspace(*spanne, 141)
        h = np.array([hoehe(k) for k in ks])
        i = np.nonzero((h[:-1] - z) * (h[1:] - z) <= 0)[0]
        if not len(i):
            k = ks[np.argmin(np.abs(h - z))]
            print(f'Haltung erreicht Höhe {z} nicht, nächste {h.min():.1f}')
        else:
            i = i[np.argmin(np.abs(ks[i]))]
            k = ks[i] + (ks[i + 1] - ks[i]) * (h[i] - z) / (h[i] - h[i + 1] + 1e-12)
        if dehnen:
            return {**pose, **stell(k)}, {n: cm(*v) for n, v in dehnen(k).items()}
        return {**pose, **stell(k)}
