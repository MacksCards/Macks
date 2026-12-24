"""Körperbau der Tiere: Werkzeug für alle Arten (Pferd, Schwein, Hirsch).

Alles in ZENTIMETERN (x = links, y = hinten, z = oben, Boden z = 0); erst das fertige Netz wird mit CM umgerechnet.
Der Leib entsteht aus „Spanten“ wie ein Schiffsrumpf: je Spant ein Punkt der Rückenlinie, ein Punkt der Bauchlinie, die Breite und
die Rundung. So liegen Umriss und Haltung genau fest. Muskeln und Rinnen werden danach als sanftes Relief aufgetragen (relief).
"""
import importlib.util
import os
import sys
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, '..'))
import numpy as np
from lib import formen as f, skulptur as sk, szene

_s = importlib.util.spec_from_file_location('schnell', os.path.join(HIER, '..', 'schaf', 'schnell.py'))
schnell = importlib.util.module_from_spec(_s)          # macht das Rechnen der Formen schneller (ersetzt vereinen/minus)
_s.loader.exec_module(schnell)

CM = 1 / 175.0                                         # Mensch 1,0 = 1,75 m; Tiere im selben Maßstab
v3 = lambda *a: np.array(a, float)  # noqa: E731
weich = sk.weich


class Kopf:
    """Eigene Achsen am Kopf: u = vom Genick zur Nase, w = aus der Stirn heraus, x = links."""

    def __init__(self, ursprung, neigung):
        n = np.radians(neigung)
        self.o = np.asarray(ursprung, float)
        self.U = v3(0, -np.cos(n), -np.sin(n))
        self.W = v3(0, -np.sin(n), np.cos(n))
        self.M = np.stack([v3(1, 0, 0), self.U, self.W])

    def welt(self, q):
        return self.o + np.asarray(q, float) @ self.M

    def lokal(self, P):
        return (np.asarray(P, float) - self.o) @ self.M.T

    def in_welt(self, form):
        e = np.array([[x, y, z] for x in (form.unten[0], form.oben[0]) for y in (form.unten[1], form.oben[1]) for z in (form.unten[2], form.oben[2])])
        E = self.welt(e)
        return f.Form(lambda P: form.f(self.lokal(P)), E.min(0), E.max(0))


def spanten(S, achsen=(1, 2), fein=110, rund=5.0):
    """Leib aus Spanten. S: Zeilen (oben_a, oben_b, unten_a, unten_b, halbe Breite, Lage der größten Breite 0 unten..1 oben,
    Rundung oben, Rundung unten); a/b = die beiden Achsen der Mittelebene. Rundung 2 = Ellipse, kleiner = spitzer, größer = kastig."""
    from scipy.interpolate import PchipInterpolator, CubicSpline
    S = np.asarray(S, float)
    m = (S[:, :2] + S[:, 2:4]) / 2
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1) + 0.25 * np.linalg.norm(np.diff(S[:, :2] - S[:, 2:4], axis=0), axis=1))]
    q = np.linspace(0, t[-1], fein)
    L = np.c_[CubicSpline(t, S[:, :4], bc_type='natural')(q), PchipInterpolator(t, S[:, 4:])(q)]
    A, B = L[:, :2], L[:, 2:4]
    H = np.linalg.norm(A - B, axis=1)
    E = (A - B) / H[:, None]                            # nach oben
    N = np.stack([E[:, 1], -E[:, 0]], 1)                 # entlang des Leibs (Vorzeichen: in Laufrichtung der Spanten)
    N *= np.sign(((np.gradient((A + B) / 2, axis=0)) * N).sum(1))[:, None]
    C = (A + B) / 2
    i0, i1 = achsen
    werte = np.c_[H, L[:, 4:]]

    def d(P):
        X = P[:, [i0, i1]]
        r = X[:, None] - C[None]
        T = np.einsum('ijk,jk->ij', r, N)
        V = np.einsum('ijk,jk->ij', r, E)
        i = np.argmin(np.abs(T) + 0.6 * np.maximum(np.abs(V) - H * 0.65 - 4, 0), 1)
        z = np.arange(len(P))
        ti = T[z, i]
        j = np.clip(i + np.sign(ti).astype(int), 0, fein - 1)
        tj = T[z, j]
        g = np.where(i == j, 0, np.clip(ti / np.where(np.abs(ti - tj) < 1e-9, 1, ti - tj), 0, 1))
        w = werte[i] * (1 - g)[:, None] + werte[j] * g[:, None]
        v = V[z, i] * (1 - g) + V[z, j] * g
        h, b, mm, no, nu = w.T
        c = (mm - 0.5) * h
        oben = v > c
        hh = np.where(oben, (1 - mm) * h, mm * h)
        n = np.where(oben, no, nu)
        qx, qv = np.abs(P[:, 0]) / b + 1e-9, np.abs(v - c) / hh + 1e-9
        k = (qx ** n + qv ** n) ** (1 / n)
        gr = k ** (1 - n) * np.hypot(qx ** (n - 1) / b, qv ** (n - 1) / hh)
        e = (k - 1) / np.maximum(gr, 1 / (1.6 * np.maximum(b, hh)))
        ende = np.maximum(np.where(i < 0.15 * fein, -T[:, 0], -99.0), np.where(i > 0.85 * fein, T[:, -1], -99.0))
        return -f._weich_min(-e, -ende, rund)
    lo, hi = np.zeros(3), np.zeros(3)
    X = np.r_[A, B]
    lo[0], hi[0] = -S[:, 4].max() - 1, S[:, 4].max() + 1
    lo[[i0, i1]], hi[[i0, i1]] = X.min(0) - 2, X.max(0) + 2
    return f.Form(d, lo, hi)


# --- Relief: Muskeln und Rinnen in der Seitenansicht aufgetragen ---
def strang(linie, breiten, hoch, spitz=2.0):
    """Muskelstrang: linie = Punkte (y, z) in der Seitenansicht, breiten = halbe Breite je Punkt, hoch in cm (− = Rinne)."""
    K = np.asarray(linie, float)
    if len(K) > 2:
        K3 = f.kurve(np.c_[np.zeros(len(K)), K], 6 * (len(K) - 1) + 1)[:, 1:]
        br = np.interp(np.linspace(0, 1, len(K3)), np.linspace(0, 1, len(K)), breiten)
    else:
        K3, br = K, np.asarray(breiten, float)

    n = len(K3) - 1
    rand = 0.28 if len(K) > 2 else 0.0                   # an den Enden läuft der Strang aus

    def h(Y):
        best, wo = np.full(len(Y), 9.0), np.zeros(len(Y))
        for i in range(n):
            a, b = K3[i], K3[i + 1]
            t = np.clip(((Y - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1)
            d = np.linalg.norm(Y - a - t[:, None] * (b - a), axis=1) / (br[i] + (br[i + 1] - br[i]) * t)
            m = d < best
            best[m], wo[m] = d[m], (i + t[m]) / n
        q = np.clip(1 - best ** 2, 0, 1) ** spitz
        return hoch * q * (weich(np.minimum(wo, 1 - wo), -0.12, rand) if rand else 1)
    return h


def relief(form, liste, ab=3.0, spiel=4.0, achsen=(1, 2)):
    """Stränge auf die Flanken einer Form auftragen; nahe der Mitte (|x| < ab) läuft das Relief aus."""
    def h(P):
        Y = P[:, list(achsen)]
        s = np.zeros(len(P))
        for q in liste:
            s += q(Y)
        return s * weich(np.abs(P[:, 0]), ab * 0.4, ab * 1.6)
    return form.versetzt(h, spiel)


def aussen(form, a, b, achsen=(1, 2), bis=60.0):
    """Wie weit außen (x) liegt die Oberfläche an den Stellen (a, b) der Seitenansicht?"""
    a, b = np.atleast_1d(a).astype(float), np.atleast_1d(b).astype(float)
    n = len(a)
    x = np.linspace(0.05, bis, 90)

    def werte(X):                                       # X: n × m
        P = np.zeros((X.size, 3))
        P[:, 0] = X.ravel()
        P[:, achsen[0]] = np.repeat(a, X.shape[1])
        P[:, achsen[1]] = np.repeat(b, X.shape[1])
        return np.concatenate([form.f(q) for q in np.array_split(P, max(1, len(P) // 4000))]).reshape(X.shape)
    W = werte(np.tile(x, (n, 1))) < 0
    j = np.where(W.any(1), 89 - np.argmax(W[:, ::-1], 1), -1)
    lo = np.where(j >= 0, x[j], 0.0)
    hi = np.where(j >= 0, x[np.minimum(j + 1, 89)], 0.0)
    X = lo[:, None] + (hi - lo)[:, None] * np.linspace(0, 1, 24)
    W = werte(X) < 0
    k = 23 - np.argmax(W[:, ::-1], 1)
    return np.where(j >= 0, X[np.arange(n), k], 0.0)


def oben_auf(form, x, y, von=260.0, bis=0.0):
    """Höhe der Oberfläche von oben gesehen."""
    z = np.linspace(von, bis, 1300)
    d = np.nonzero(form.f(np.stack([z * 0 + x, z * 0 + y, z], 1)) < 0)[0]
    return z[d[0]] if len(d) else bis


def ebenen(mitte, liste, rund, weit=12.0):
    """Körper aus weich geschnittenen Ebenen: liste = (Punkt, Richtung nach außen)."""
    L = [(np.asarray(p, float), np.asarray(n, float) / np.linalg.norm(n)) for p, n in liste]

    def g(P):
        d = np.full(len(P), -1e3)
        for p, n in L:
            d = -f._weich_min(-d, -((P - p) @ n), rund)
        return d
    c = np.asarray(mitte, float)
    return f.Form(g, c - weit, c + weit)


LAGER = dict(ordner=None, dateien=())                  # Zwischenlager: unveränderte Formen nicht neu rechnen


def netz_cm(form, name, fein, symm=False, cm=CM):
    p = None
    if LAGER['ordner']:
        import hashlib
        h = hashlib.md5(repr((name, fein, symm, form.unten.round(4).tolist(), form.oben.round(4).tolist())).encode())
        for d in (__file__, *LAGER['dateien']):
            h.update(open(d, 'rb').read())
        os.makedirs(LAGER['ordner'], exist_ok=True)
        p = f"{LAGER['ordner']}/{name}-{h.hexdigest()[:12]}.npz"
        if os.path.exists(p):
            q = np.load(p)
            return szene.netz(name, q['P'], q['T'])
    ob = f.zu_netz(form, name, fein, symm=symm)
    szene.setze_punkte(ob, szene.punkte(ob) * cm)
    if p:
        np.savez(p, P=szene.punkte(ob).astype(np.float32), T=szene.dreiecke(ob))
    return ob


def spiegel(form, w=0.0):
    return form.gespiegelt(w)


# --- Ohr: gewölbtes Blatt mit Dicke ---
def ohr_blatt(ansatz, spitze, oeffnung, breiten, rolle, nl, nb, dick=0.4, biegung=(0, 0, 0)):
    """Ringe (nl × nb × 3) eines Ohrs in Weltachsen. ansatz/spitze: Punkte; oeffnung: Richtung, in die die Muschel offen ist;
    breiten: halbe Breite an 8 Stellen vom Ansatz zur Spitze; rolle: Halbwinkel der Muschel (rad) an 5 Stellen; biegung: Mitte ausgelenkt."""
    from scipy.interpolate import PchipInterpolator as Pc
    a, s = np.asarray(ansatz, float), np.asarray(spitze, float)
    t = np.linspace(0, 1, nl)
    M = a + (s - a) * t[:, None] + np.asarray(biegung, float) * (4 * t * (1 - t))[:, None]
    breit = Pc([0, 0.12, 0.3, 0.5, 0.72, 0.88, 0.96, 1], breiten)(t)
    wo = Pc([0, 0.15, 0.4, 0.7, 1], rolle)(t)
    d = np.gradient(M, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    of = np.asarray(oeffnung, float)
    R = []
    for i in range(nl):
        n = of - d[i] * (of @ d[i])
        n /= np.linalg.norm(n)
        q = np.cross(d[i], n)
        g = np.linspace(-1, 1, nb // 2)
        w = wo[i]
        r = breit[i] / max(np.sin(min(w, 1.5)), 0.3) if w < 1.5 else breit[i] * 1.05
        dk = dick * (0.55 + 0.45 * np.cos(g * 1.5)) * min(1, breit[i] / 0.8 + 0.12)
        bog = lambda rr: (np.sin(g * w) * rr)[:, None] * q + ((1 - np.cos(g * w)) * rr)[:, None] * n  # noqa: E731
        R.append(np.concatenate([bog(r + dk / 2) - n * (dk / 2)[:, None], (bog(r - dk / 2) + n * (dk / 2)[:, None])[::-1]]) + M[i])
    return np.array(R)


def gitter(form, h=1.2, name='leib'):
    """Form als Zahlengitter (links = rechts): viel schneller abzufragen, genau genug für alles, was am Leib anliegt."""
    from scipy.ndimage import map_coordinates
    lo, hi = form.unten - 6, form.oben + 6
    lo[0] = 0.0
    n = np.ceil((hi - lo) / h).astype(int) + 1
    p = None
    if LAGER['ordner']:
        import hashlib
        k = hashlib.md5(repr((name, h, lo.round(3).tolist(), n.tolist())).encode())
        for d in (__file__, *LAGER['dateien']):
            k.update(open(d, 'rb').read())
        os.makedirs(LAGER['ordner'], exist_ok=True)
        p = f"{LAGER['ordner']}/{name}-{k.hexdigest()[:12]}.npy"
    if p and os.path.exists(p):
        V = np.load(p)
    else:
        G = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * h for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
        V = schnell._werte(form, G).reshape(tuple(n))
        if p:
            np.save(p, V)

    def g(P):
        q = (np.abs(P * [1, 0, 0]) + P * [0, 1, 1] - lo) / h
        return map_coordinates(V, q.T, order=1, mode='nearest')
    return f.Form(g, form.unten, form.oben)
