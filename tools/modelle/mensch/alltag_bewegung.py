"""Zusätze zu bewegungen.py für die Alltagsleute: Teile, die sich frei im Raum bewegen (Bolzen, Wurfnetz, Umhang), wachsen und verschwinden."""
import numpy as np
import bewegungen as be
from lib import bewegung as bw
from lib.bewegung import dreh, verlauf

class Frei(be.Bew):
    """frei(knochen, f): f(phase, D, H, rig) → (Drehlage 3×3, Ort des Knochens) in Figur-Achsen – gerechnet, wenn Rumpf und Arme fertig sind."""

    def frei(self, knochen, f):
        self.__dict__.setdefault('_frei', []).append((knochen, f))
        return self

    def werkzeug(self, seite, schluessel, pol=(0.6, 0.5, -0.7), **kw):
        """Wie be.Bew.werkzeug; pol (Richtung des Ellenbogens) darf auch {phase: richtung} sein."""
        if isinstance(pol, dict):
            f = verlauf({p: np.asarray(v, float) for p, v in pol.items()}, self.schleife, False)
            self.__dict__.setdefault('_pol', {})[seite] = lambda ph: np.asarray(f(ph), float) * [1 if seite == 'l' else -1, 1, 1]
            pol = next(iter(pol.values()))
        return super().werkzeug(seite, schluessel, pol=pol, **kw)

    def _loese_arm(self, ph, R, D, H, h):
        q = getattr(self, '_pol', {}).get(h[1]) if h[0] == 'W' else None
        super()._loese_arm(ph, R, D, H, (*h[:3], q(ph), *h[4:]) if q else h)

    def rechne(self):
        aus = super().rechne()
        r = self.rig
        for j, (R, t) in enumerate(aus[:-1] if self.schleife else aus):
            for k, f in getattr(self, '_frei', []):
                D, H = r.rechne(R, t)
                i = r.nr[k]
                p = r.eltern[i]
                S, X = f(j / self.bilder, D, H, r)
                R[i] = D[p].T @ S
                t[i] = D[p].T @ (np.asarray(X, float) - H[p]) - (r.kopf[i] - r.kopf[p])
        return aus


def unsichtbar(f, von, bis):
    """Zwischen von und bis ist das Teil nicht zu sehen: es wandert ruhig in seine Anfangslage zurück, statt dort umzuspringen."""
    from scipy.spatial.transform import Rotation, Slerp
    merk = {}

    def g(ph, D, H, r):
        S, X = f(ph, D, H, r)
        if ph <= 0:
            merk['an'] = (np.array(S), np.array(X))
        if ph <= von:
            merk['ab'] = (np.array(S), np.array(X))
            return S, X
        q = min((ph - von) / (bis - von), 1.0)
        a, e = merk['ab'], merk['an']
        return Slerp([0, 1], Rotation.from_matrix([a[0], e[0]]))(q).as_matrix(), a[1] * (1 - q) + e[1] * q
    return g


def neu(G):
    def f(*a, **k):
        b = Frei(*a, **k)
        b.griffe = G
        return b
    return f


def stufe(*paare):
    """Größe über die Zeit: Paare (Phase, Wert); dazwischen linear."""
    x, y = np.array(paare, float).T
    return lambda ph: float(np.interp(ph, x, y))


def haengend(anker, an='brust', neigen=0.0, mitdrehen=0.8, ruhe=None):
    """Knochen, an dem etwas Schweres hängt (Umhang): Aufhängung folgt dem Rumpf, das Teil selbst bleibt senkrecht.
    neigen: Grad oder Funktion(phase) – nach hinten ausgeschwungen; darf auch (Grad, seitlich) liefern."""
    anker = np.asarray(anker, float)

    def f(ph, D, H, r):
        a = r.punkt(D, H, an, anker)
        v = D[r.nr[an]] @ np.array([0, -1.0, 0])
        gier = np.degrees(np.arctan2(v[0], -v[1])) * mitdrehen
        n = neigen(ph) if callable(neigen) else neigen
        n, s = n if isinstance(n, tuple) else (n, 0.0)
        S = dreh(0, gier, 0) @ dreh(n, 0, s)
        i = r.nr['gehaenge']
        return S, a + S @ (r.kopf[i] - anker)
    return f
