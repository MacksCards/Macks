"""Schnelles Rechnen großer Formen: gleiche Ergebnisse wie lib/formen, aber nur dort genau, wo die Oberfläche liegt,
und Teilformen, die zu weit weg sind, werden übersprungen. Einfach importieren – ersetzt vereinen/minus/netz."""
import numpy as np
from lib import formen as f, szene


def _abst(P, g):
    """Mindestabstand des Punktehaufens P zum Kasten der Form g."""
    lo, hi = P.min(0), P.max(0)
    return float(np.linalg.norm(np.maximum(np.maximum(g.unten - hi, lo - g.oben), 0)))


def vereinen(*formen, weich=0.0):
    fs = [q for q in formen if q is not None]

    def g(P):
        ab = [_abst(P, q) for q in fs]
        d = None
        for i in np.argsort(ab):
            if d is not None and ab[i] > d.max() + weich:
                break
            w = fs[i].f(P)
            d = w if d is None else f._weich_min(d, w, weich)
        return d
    return f.Form(g, np.min([q.unten for q in fs], 0) - weich, np.max([q.oben for q in fs], 0) + weich)


def minus(self, b, weich=0.01):
    def g(P):
        a = self.f(P)
        if _abst(P, b) > (-a).max() + weich:
            return a
        return -f._weich_min(-a, b.f(P), weich)
    return f.Form(g, self.unten, self.oben)


def _werte(form, P, stueck=1500):
    """Punkte räumlich sortiert in kleinen Haufen rechnen (dann greift das Überspringen)."""
    if len(P) == 0:
        return np.zeros(0, np.float32)
    k = np.floor((P - P.min(0)) / (np.ptp(P, axis=0).max() / 40 + 1e-9)).astype(np.int64)
    folge = np.lexsort((k[:, 2], k[:, 1], k[:, 0]))
    # Haufen: Kästen der Größe 1/40, große weiter teilen
    s = k[folge]
    grenz = np.r_[0, np.nonzero(np.any(np.diff(s, axis=0), axis=1))[0] + 1, len(P)]
    aus = np.empty(len(P), np.float32)
    a = 0
    for i in range(1, len(grenz)):
        if grenz[i] - grenz[a] >= stueck or i == len(grenz) - 1 or np.any(s[grenz[i]][:2] != s[grenz[a]][:2]):
            q = folge[grenz[a]:grenz[i]]
            for j in range(0, len(q), 20000):
                aus[q[j:j + 20000]] = form.f(P[q[j:j + 20000]])
            a = i
    return aus


def zu_netz(form, name='form', feinheit=0.004, material=None, rand=3, symm=False):
    """symm = links und rechts gleich: nur eine Hälfte rechnen."""
    from skimage.measure import marching_cubes
    h, S = feinheit, 5
    H = h * S
    lo = form.unten - rand * h - H
    n = np.ceil((form.oben + rand * h + H - lo) / H).astype(int) + 1
    if symm:
        lo[0] = 0.0
        n[0] = int(np.ceil((form.oben[0] + rand * h + H) / H)) + 1
    ax = [lo[i] + np.arange(n[i]) * H for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    grob = _werte(form, G).reshape(tuple(n))
    # nur Zellen, die nahe genug liegen, fein füllen
    m = (n - 1) * S + 1
    V = np.empty(tuple(m), np.float32)
    # lineares Auffüllen Achse für Achse
    q = grob
    for a in range(3):
        t = np.arange(m[a]) / S
        i = np.minimum(t.astype(int), n[a] - 2)
        w = (t - i).astype(np.float32).reshape([-1 if b == a else 1 for b in range(3)])
        q = np.take(q, i, a) * (1 - w) + np.take(q, i + 1, a) * w
    V[:] = q
    nah = np.abs(V) < 2.2 * h + 0.35 * H
    idx = np.argwhere(nah)
    V[nah] = _werte(form, lo + idx * h)
    if symm:
        V = np.concatenate([V[:0:-1], V])
        lo = lo - [(m[0] - 1) * h, 0, 0]
    v, t, _, _ = marching_cubes(V, 0.0)
    ob = szene.netz(name, v * h + lo, t[:, ::-1].copy(), material=material)
    return f.aussen_richten(ob)


f.vereinen = vereinen
f.zu_netz = zu_netz
f.Form.minus = minus
