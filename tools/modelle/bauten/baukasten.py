"""Bausteine für Gebäude: Mauer, Fachwerk, Ziegel- und Schindeldach (jeder Ziegel einzeln), Holz, Türen, Fenster, Schornstein, Fels, Waren.

Achsen beim Bauen: oben = +z, Vorderseite = −y, 1 = 1 Feld (ein Mensch ist 0,5 hoch), Mitte der Grundfläche = Nullpunkt, Boden z = 0.
An einer Wand (with w.seite(a, b)) gilt: x läuft an der Wand entlang, −y zeigt nach außen, z nach oben. Wände gegen den
Uhrzeigersinn um das Haus angeben (vorne von links nach rechts), dann stimmt außen.
Alles liegt auf dem gemeinsamen Oberflächenbild (oberflaechen.py); Farbe je Punkt tönt es, Schatten kommen am Schluss dazu.
"""
import os
import sys
from contextlib import contextmanager
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from dorf.netzbau import Bau, einheit, kurve  # noqa: E402,F401
from bauten import oberflaechen as ofl  # noqa: E402

V3 = np.array


def stuecke(a, b, weite):
    return max(1, int(np.ceil(abs(b - a) / weite - 1e-6)))


def ton(hexfarbe):
    """Tönung (0 … 1 je Farbe, linear) aus einer Bildschirmfarbe."""
    return ofl.lin(hexfarbe)


class Werk(Bau):
    bild = ofl

    def __init__(self, saat=1):
        super().__init__(saat)
        self._stapel = []
        self.rauch, self.fahne = [], None

    # ---------- Lage ----------
    @contextmanager
    def an(self, x=0.0, y=0.0, z=0.0, winkel=0.0, kipp=0.0, neig=0.0, mass=1.0):
        """Alles darin wird verkleinert (mass), gekippt (um x), geneigt (um y), gedreht (um z, Grad) und dann verschoben."""
        w, k, n = np.radians([winkel, kipp, neig])
        Rx = V3([[1, 0, 0], [0, np.cos(k), -np.sin(k)], [0, np.sin(k), np.cos(k)]])
        Ry = V3([[np.cos(n), 0, np.sin(n)], [0, 1, 0], [-np.sin(n), 0, np.cos(n)]])
        Rz = V3([[np.cos(w), -np.sin(w), 0], [np.sin(w), np.cos(w), 0], [0, 0, 1]])
        self._stapel.append((Rz @ Ry @ Rx, V3([x, y, z], float), mass))
        self.lage = self._lage
        try:
            yield self
        finally:
            self._stapel.pop()
            self.lage = self._lage if self._stapel else None

    def _lage(self, P, N):
        for R, t, m in self._stapel[::-1]:
            P, N = P @ R.T * m + t, N @ R.T
        return P, N

    def ort(self, x, y, z):
        """Punkt aus der jetzigen Lage in Modell-Koordinaten."""
        p = V3([[x, y, z]], float)
        return (self._lage(p, p)[0] if self._stapel else p)[0]

    @contextmanager
    def seite(self, a, b, z=0.0):
        d = V3(b, float) - V3(a, float)
        with self.an(a[0], a[1], z, np.degrees(np.arctan2(d[1], d[0]))):
            yield float(np.hypot(*d))

    # ---------- Viele gleiche Flächenstücke auf einmal ----------
    def viele(self, P, U, V, streifen, farbe=1.0, N=None, aussen=None):
        """P (K, m, n, 3), U und V (K, m, n) im Streifen, farbe Zahl | (3,) | (K, 3) | (K, m, n, 3)."""
        P = np.asarray(P, float)
        K, m, n = P.shape[:3]
        if N is None:
            N = einheit(np.cross(np.gradient(P, axis=2), np.gradient(P, axis=1)))
            if aussen is not None:
                N = np.where((N @ V3(aussen, float))[..., None] < 0, -N, N)
        else:
            N = np.broadcast_to(einheit(N), P.shape)
        T = np.stack(self.bild.uv(streifen, np.broadcast_to(U, (K, m, n)), np.broadcast_to(V, (K, m, n))), -1)
        c = np.asarray(farbe, float)
        c = c[:, None, None] if c.ndim == 2 else c
        C = np.broadcast_to(c, P.shape)
        ix = np.arange(K * m * n).reshape(K, m, n) + self.n
        a, b, cc, d = ix[:, :-1, :-1], ix[:, :-1, 1:], ix[:, 1:, 1:], ix[:, 1:, :-1]
        F = np.concatenate([np.stack([a, b, cc], -1).reshape(-1, 3), np.stack([a, cc, d], -1).reshape(-1, 3)])
        self._dazu(P.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 2), C.reshape(-1, 3), F)

    def viereck(self, a, b, c, d, streifen, u, v, farbe=1.0, teile=(1, 1), beidseitig=False):
        """Ebene Tafel a→b unten, d→c oben; u, v = (von, bis)."""
        self.tafel(a, b, c, d, streifen, u, v, farbe, teile)
        if beidseitig:
            self.tafel(b, a, d, c, streifen, u[::-1], v, farbe, teile)

    def rohr(self, punkte, r, streifen='balken', seiten=7, teile=None, farbe=1.0, deckel=True, **kw):
        super().rohr(punkte, r, streifen, seiten, teile, farbe, deckel=False, **kw)
        if deckel:
            K, rr = V3(punkte, float), np.atleast_1d(r)
            for e, n, q in ((K[0], K[0] - K[1], rr[0]), (K[-1], K[-1] - K[-2], rr[-1])):
                self.scheibe(e, q * 0.99, np.minimum(np.asarray(farbe) * 0.9, 1), 'stirn' if streifen in ('balken', 'rinde', 'bretter') else streifen, seiten, n)

    # ---------- Wände ----------
    def wand(self, x0, x1, z0, z1, streifen='bruchstein', farbe=1.0, offen=(), raster=0.15, tief=0.05, u0=None, y=0.0, laibung=None, welle=0.0):
        """Wand von x0 bis x1 (Ebene y, außen −y) mit Öffnungen (x0, x1, z0, z1); die Laibung geht um tief nach innen."""
        hs = self.bild.hoehe(streifen)
        u0 = self.r.uniform(0, 2) if u0 is None else u0
        xs, zs = [x0, x1], [z0, z1]
        for o in offen:
            xs += [o[0], o[1]]; zs += [o[2], o[3]]
        zs += [k * hs for k in range(int(np.floor(z0 / hs)), int(np.ceil(z1 / hs)) + 1) if z0 < k * hs < z1]

        def dicht(q):
            q = np.unique(np.round(q, 5))
            aus = [q[:1]]
            for a, b in zip(q[:-1], q[1:]):
                aus.append(np.linspace(a, b, stuecke(a, b, raster) + 1)[1:])
            return np.concatenate(aus)
        xs, zs = dicht(xs), dicht(zs)
        X, Z = np.meshgrid(xs, zs)
        W = (np.sin(X * 7.1 + z0 * 3) * np.sin(Z * 9.3 + 1.7)) * welle
        Xa, Za = (xs[:-1] + xs[1:]) / 2, (zs[:-1] + zs[1:]) / 2
        P, U, V = [], [], []
        for i, za in enumerate(Za):
            k = np.floor(za / hs)
            for j, xa in enumerate(Xa):
                if any(o[0] < xa < o[1] and o[2] < za < o[3] for o in offen):
                    continue
                ii, jj = np.ix_([i, i + 1], [j, j + 1])
                P.append(np.stack([X[ii, jj], y - W[ii, jj], Z[ii, jj]], -1))
                U.append(X[ii, jj] + u0); V.append(Z[ii, jj] / hs - k)
        self.viele(P, V3(U), V3(V), streifen, farbe, N=(0, -1.0, 0))
        for o in offen:
            a, b, c, d = o[:4]
            s = laibung or streifen
            h2 = self.bild.hoehe(s)
            f = np.asarray(farbe) * 0.92
            va, vb = 0.02, min(0.98, 0.02 + (d - c) / h2)
            self.tafel((a, y, c), (a, y + tief, c), (a, y + tief, d), (a, y, d), s, (0, tief), (va, vb), f)
            self.tafel((b, y + tief, c), (b, y, c), (b, y, d), (b, y + tief, d), s, (0, tief), (va, vb), f)
            self.tafel((a, y + tief, d), (b, y + tief, d), (b, y, d), (a, y, d), s, (0, b - a), (0.02, 0.02 + tief / h2), f)
            self.tafel((a, y, c), (b, y, c), (b, y + tief, c), (a, y + tief, c), s, (0, b - a), (0.02, 0.02 + tief / h2), f)

    def giebel(self, x0, x1, z, h, streifen='putz', farbe=1.0, first=0.5, y=0.0, teile=6, u0=None):
        """Giebeldreieck: unten bei z, Spitze bei Anteil first der Breite, h hoch."""
        hs = self.bild.hoehe(streifen)
        s = np.unique(np.r_[np.linspace(0, 1, teile + 1), first])
        t = np.linspace(0, 1, max(2, stuecke(0, h, 0.15) + 1))[:, None]
        o = np.where(s <= first, s / first, (1 - s) / (1 - first)) * h
        X, Z = np.broadcast_to(x0 + (x1 - x0) * s, (len(t), len(s))), t * o[None]
        u0 = self.r.uniform(0, 2) if u0 is None else u0
        self.gitter(np.stack([X, np.full_like(X, y), z + Z], -1), X + u0, np.clip(Z / hs, 0, 1), streifen, farbe, normal=(0, -1, 0))

    def ecke(self, x, y, z0, z1, breit=0.10, vor=0.012, winkel=0.0, farbe=1.0):
        """Eckquader: abwechselnd lange und kurze behauene Steine um eine Hausecke (Ecke zeigt nach −x, −y bei winkel 0)."""
        n = max(1, int(round((z1 - z0) / 0.085)))
        hh = (z1 - z0) / n
        with self.an(x, y, 0, winkel):
            for i in range(n):
                a, b = (breit * 1.35, breit * 0.8) if i % 2 else (breit * 0.8, breit * 1.35)
                a, b = a * self.r.uniform(0.9, 1.1), b * self.r.uniform(0.9, 1.1)
                v = vor * self.r.uniform(0.6, 1.3)
                self.quader(-v, -v, z0 + i * hh + 0.003, a + v, b + v, hh - 0.006, farbe=np.asarray(farbe) * self.r.uniform(0.86, 1.05), fase=0.006, boden=False)

    def quader(self, x, y, z, dx, dy, dz, streifen='quader', farbe=1.0, fase=0.0, boden=True, u0=None, vv=None):
        """Kasten ab Ecke (x, y, z); mit fase gebrochene Kanten (mehr Licht an den Kanten)."""
        hs = self.bild.hoehe(streifen)
        q = streifen == 'quader'
        u = (self.r.integers(0, 8) * 0.25 + 0.012 if q else self.r.uniform(0, 2)) if u0 is None else u0
        mu = (lambda l: min(l, 0.226)) if q else (lambda l: l)
        v0, v1 = vv or ((0.06, 0.94) if q else (0.02, 0.02 + 0.96 * min(1, dz / hs)))
        vt = (0.06, 0.94) if q else (0.02, 0.02 + 0.96 * min(1, dy / hs))
        f = fase
        A, B_ = V3([x, y, z], float), V3([x + dx, y + dy, z + dz], float)
        x0, y0, z0 = A; x1, y1, z1 = B_
        c = np.asarray(farbe, float)
        t = z1 - f
        self.tafel((x0, y0, z0), (x1, y0, z0), (x1, y0, t), (x0, y0, t), streifen, (u, u + mu(dx)), (v0, v1), c)
        self.tafel((x1, y0, z0), (x1, y1, z0), (x1, y1, t), (x1, y0, t), streifen, (u, u + mu(dy)), (v0, v1), c)
        self.tafel((x1, y1, z0), (x0, y1, z0), (x0, y1, t), (x1, y1, t), streifen, (u, u + mu(dx)), (v0, v1), c)
        self.tafel((x0, y1, z0), (x0, y0, z0), (x0, y0, t), (x0, y1, t), streifen, (u, u + mu(dy)), (v0, v1), c)
        self.tafel((x0 + f, y0 + f, z1), (x1 - f, y0 + f, z1), (x1 - f, y1 - f, z1), (x0 + f, y1 - f, z1), streifen, (u, u + mu(dx)), vt, np.minimum(c * 1.05, 1))
        if f:
            k = np.minimum(c * 1.16, 1)
            for a, b, a2, b2 in (((x0, y0), (x1, y0), (x0 + f, y0 + f), (x1 - f, y0 + f)), ((x1, y0), (x1, y1), (x1 - f, y0 + f), (x1 - f, y1 - f)),
                                 ((x1, y1), (x0, y1), (x1 - f, y1 - f), (x0 + f, y1 - f)), ((x0, y1), (x0, y0), (x0 + f, y1 - f), (x0 + f, y0 + f))):
                self.tafel((*a, t), (*b, t), (*b2, z1), (*a2, z1), streifen, (u, u + 0.2), (v1 - 0.08, v1), k)
        if boden:
            self.tafel((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), streifen, (u, u + mu(dx)), vt, c * 0.8)

    # ---------- Holz ----------
    def holz(self, p, q, breit=0.05, vor=0.016, y=0.0, farbe=1.0, krumm=0.0035, streifen='balken'):
        """Balken in der Wandebene von p = (x, z) nach q, steht um vor heraus, Kanten leicht krumm (behauen)."""
        p, q = V3(p, float), V3(q, float)
        l = np.hypot(*(q - p))
        t = (q - p) / l
        s = V3([-t[1], t[0]])
        n = 2 if l < 0.22 else 3 if l < 0.6 else 4
        w = np.linspace(0, 1, n)
        kr = self.r.normal(0, krumm, (2, n))
        b = breit / 2 * self.r.uniform(0.92, 1.08)
        L, R = p + np.outer(w * l, t) + s * (b + kr[0])[:, None], p + np.outer(w * l, t) - s * (b + kr[1])[:, None]
        v = vor * self.r.uniform(0.85, 1.2)
        f = 0.12 * breit
        L2, R2 = L - s * f, R + s * f
        r3 = lambda Q, yy: np.c_[Q[:, 0], np.full(n, yy), Q[:, 1]]  # noqa: E731
        u = self.r.uniform(0, 2) + w * l
        v0 = self.r.uniform(0.02, 0.45)
        c = np.asarray(farbe) * self.r.uniform(0.86, 1.1)
        P = np.stack([r3(L, y), r3(L, y - v + 0.004), r3(L2, y - v), r3(R2, y - v), r3(R, y - v + 0.004), r3(R, y)])
        V = V3([0.0, 0.10, 0.14, 0.40, 0.44, 0.52]) + v0
        nr = [V3([s[0], 0, s[1]]), V3([s[0] * .5, -1, s[1] * .5]), V3([0, -1.0, 0]), V3([-s[0] * .5, -1, -s[1] * .5]), V3([-s[0], 0, -s[1]])]
        N = np.stack([nr[0], nr[1], nr[2], nr[2], nr[3], nr[4]])
        self.gitter(P, u[None], V[:, None], streifen, c, normal=np.broadcast_to(N[:, None], P.shape))

    def balken(self, a, b, breit=0.05, dick=None, farbe=1.0, hoch=(0, 0, 1), streifen='balken', enden=True):
        """Kantholz frei im Raum, Mittellinie a → b, mit gebrochenen Kanten (8 Seiten)."""
        dick = dick or breit
        a, b = V3(a, float), V3(b, float)
        t = einheit(b - a)
        h = V3(hoch, float)
        if abs(t @ einheit(h)) > 0.95:
            h = V3([0, 1.0, 0])
        s = einheit(np.cross(t, h)); h = np.cross(s, t)
        l = np.linalg.norm(b - a)
        x, y, f = breit / 2, dick / 2, min(breit, dick) * 0.14
        prof = V3([(-x + f, y), (x - f, y), (x, y - f), (x, -y + f), (x - f, -y), (-x + f, -y), (-x, -y + f), (-x, y - f), (-x + f, y)])
        n = 2 if l < 0.4 else 3
        w = np.linspace(0, 1, n)
        K = a + np.outer(w * l, t) + (self.r.normal(0, 0.0025, (n, 3)) if n > 2 else 0)
        P = K[:, None] + prof[None, :, :1] * s + prof[None, :, 1:] * h
        # je Seite ein eigenes Stück, damit die Flächen eben beleuchtet sind
        u = self.r.uniform(0, 2) + w * l
        c = np.asarray(farbe) * self.r.uniform(0.88, 1.08)
        v0 = self.r.uniform(0.02, 0.6, 8)
        Q, U, V = [], [], []
        for i in range(8):
            Q.append(P[:, i:i + 2].transpose(1, 0, 2)); U.append(np.stack([u, u])); V.append(np.stack([np.full(n, v0[i]), np.full(n, v0[i] + (0.35 if i % 2 == 0 else 0.05))]))
        self.viele(Q, V3(U), V3(V), streifen, c, N=np.stack([np.broadcast_to(np.cross(q[1, 0] - q[0, 0], t), q.shape) * (1 if (np.cross(q[1, 0] - q[0, 0], t) @ (q[0, 0] + q[1, 0] - 2 * a)) > 0 else -1) for q in Q]))
        if enden:
            i = self.r.integers(0, 12)
            for e, nn in ((0, -t), (-1, t)):
                m = K[e]
                D = np.stack([np.broadcast_to(m, (9, 3)), P[e]])
                r = prof / max(x, y) * 0.055
                self.gitter(D, (i + 0.5) / 6 + np.stack([np.zeros(9), r[:, 0]]), 0.5 + np.stack([np.zeros(9), r[:, 1]]) / self.bild.hoehe('stirn'), 'stirn', c * 0.5, normal=nn)

    def brettle(self, a, b, breit, dick=0.014, hoch=(0, 0, 1), farbe=1.0):
        """Einzelnes Brett (Streifen „bretter“, je eines der vier Bretter im Bild)."""
        i = self.r.integers(0, 4)
        self.brett(a, b, breit, dick, hoch, 'bretter', np.asarray(farbe) * self.r.uniform(0.85, 1.1), (0.25 * i + 0.02, 0.25 * i + 0.23))

    def bretterwand(self, x0, x1, z0, z1, breit=0.07, farbe=1.0, y=0.0, oben=None):
        """Senkrechte Bretter, ungleich breit und lang; oben = Funktion x → Höhe (Giebel)."""
        n = max(1, int(round((x1 - x0) / breit)))
        g = np.r_[0, np.cumsum(self.r.uniform(0.8, 1.2, n))]
        g = x0 + g / g[-1] * (x1 - x0)
        for a, b in zip(g[:-1], g[1:]):
            m = (a + b) / 2
            o = [z1 if oben is None else oben(q) for q in (a, b)]
            yy = y - self.r.uniform(0.004, 0.011)
            i = self.r.integers(0, 4)
            u = self.r.uniform(0, 2)
            c = np.asarray(farbe) * self.r.uniform(0.8, 1.1)
            un = z0 - self.r.uniform(0, 0.012)
            v = (0.25 * i + 0.02, 0.25 * i + 0.23)
            P = np.stack([V3([(a + .002, yy, un), (a + .002, yy, o[0])]), V3([(b - .002, yy, un), (b - .002, yy, o[1])])])
            self.gitter(P, V3([[u, u + o[0] - un], [u, u + o[1] - un]]), V3([[v[0]] * 2, [v[1]] * 2]), 'bretter', c, normal=(0, -1, 0))
            del m

    def fachwerk(self, x0, x1, z0, z1, staender, riegel=(), streben=(), breit=0.05, vor=0.016, fuell='putz', farbe=(0.99, 0.98, 0.95), offen=(), y=0.0, holzfarbe=1.0):
        """Gefach (Putz oder Backstein) mit Balken davor. staender = x-Stellen, riegel = (x0, x1, z), streben = ((x, z), (x, z)).
        offen = Fenster (x0, x1, z0, z1): bekommen Laibung und Rahmenhölzer."""
        self.wand(x0, x1, z0, z1, fuell, farbe, offen, y=y, tief=0.028, laibung='balken', welle=0.003)
        b = breit
        for p, q in streben:
            self.holz(p, q, b * 0.85, vor * 0.8, y, holzfarbe)
        for (a, c, z) in riegel:
            self.holz((a, z), (c, z), b * 0.8, vor * 0.9, y, holzfarbe)
        for x in staender:
            self.holz((x, z0), (x, z1), b, vor, y, holzfarbe)
        self.holz((x0, z0 + b / 2), (x1, z0 + b / 2), b * 1.1, vor * 1.25, y, holzfarbe)
        self.holz((x0, z1 - b / 2), (x1, z1 - b / 2), b * 1.05, vor * 1.15, y, holzfarbe)
        self.nagel([(x, z) for x in staender for z in (z0 + b / 2, z1 - b / 2)], y - vor * 1.3)

    def nagel(self, orte, y):
        """Holznägel an den Verbindungen: winzige helle Köpfe."""
        if not len(orte):
            return
        P = []
        for x, z in orte:
            r = 0.0055
            P.append([[(x - r, y - .001, z - r), (x + r, y - .001, z - r)], [(x - r, y - .001, z + r), (x + r, y - .001, z + r)]])
        self.viele(P, 0.6, 0.5, 'bretter', 0.9, N=(0, -1, 0))

    # ---------- Fenster und Türen ----------
    def fenster(self, x, z, b=0.2, h=0.24, art=0, tief=0.0, y=0.0, rahmen=0.022, bank='balken', laden=None, offen=1.0, kasten=None, sturz=None, vor=0.0):
        """Fenster mit Mitte x, Unterkante z. art: 0 Rauten, 1 Rechtecke, 2 Holzsprossen, 3 Butzen. tief = wie weit es in der Mauer sitzt.
        laden = Farbe der Klappläden (None = keine), offen 0 … 1, kasten = Blumenkasten (Farbe der Blüten)."""
        yy = y + tief
        u0 = art * 0.5
        # Scheibe samt gemaltem Flügelrahmen
        self.tafel((x - b / 2, yy - 0.004, z), (x + b / 2, yy - 0.004, z), (x + b / 2, yy - 0.004, z + h), (x - b / 2, yy - 0.004, z + h), 'fenster', (u0 + 0.004, u0 + 0.496), (0.0, 1.0), 1.0)
        if rahmen:
            r = rahmen
            for p, q in (((x - b / 2, z - r / 2), (x - b / 2, z + h + r / 2)), ((x + b / 2, z - r / 2), (x + b / 2, z + h + r / 2)), ((x - b / 2 - r / 2, z + h), (x + b / 2 + r / 2, z + h))):
                self.holz(p, q, r, 0.014 + vor, yy, 0.9, 0.001)
        if bank:
            self.balken((x - b / 2 - 0.025, y - 0.012 - vor, z - 0.008), (x + b / 2 + 0.025, y - 0.012 - vor, z - 0.008), 0.045, 0.02, 0.95 if bank == 'balken' else 1.0, streifen=bank, enden=False)
        if sturz:
            self.balken((x - b / 2 - 0.05, y - 0.004, z + h + 0.03), (x + b / 2 + 0.05, y - 0.004, z + h + 0.03), 0.03, 0.055, 1.0, enden=False)
        if laden is not None:
            for s in (-1, 1):
                bl = b * 0.5
                with self.an(x + s * (b / 2 + 0.008), y - 0.012, z, (180 if s < 0 else 0) + s * (0 if offen >= 1 else -(1 - offen) * 100)):
                    f = 1 if s > 0 else -1
                    i = 4 + (0 if laden is True else 1)
                    c = 1.0 if laden is True or np.isscalar(laden) else np.asarray(laden)
                    for yq in (-0.008 * f, 0.008 * f):
                        self.tafel((0, yq, 0), (bl, yq, 0), (bl, yq, h), (0, yq, h), 'tuer', (i * 0.25 + 0.006, i * 0.25 + 0.244), (0.02, 0.98), c, teile=(1, 2))
                    self.tafel((bl, -.008, 0), (bl, .008, 0), (bl, .008, h), (bl, -.008, h), 'balken', (0, h), (0.4, 0.5), 0.9)
        if kasten is not None:
            self.quader(x - b / 2 - 0.005, y - 0.075 - vor, z - 0.055, b + 0.01, 0.05, 0.045, 'balken', 1.1)
            self.busch(x, y - 0.05 - vor, z + 0.005, b * 0.55, 0.035, 0.035, kasten)

    def busch(self, x, y, z, a, b, h, bluete=None, n=9):
        for _ in range(n):
            self.kugel((x + self.r.uniform(-1, 1) * a * 0.85, y + self.r.uniform(-1, 1) * b * 0.6, z + self.r.uniform(0, h) * 0.5), self.r.uniform(0.5, 0.8) * h, 'laub', self.r.uniform(0.7, 1.05), seiten=6, ringe=3, unruhe=0.18)
        if bluete is not None:
            for _ in range(n + 3):
                self.kugel((x + self.r.uniform(-1, 1) * a * 0.9, y + self.r.uniform(-1, 0.6) * b, z + self.r.uniform(0.4, 1.0) * h), h * 0.17, 'glatt', np.asarray(bluete) * self.r.uniform(0.8, 1.1), seiten=5, ringe=2)

    def gras(self, x, y, z, r=0.05, h=0.07, n=14, farbe=ton('#6d8437')):
        """Grasbüschel aus einzelnen Halmen (von beiden Seiten sichtbar)."""
        q = self.r
        w, d, k, l = q.uniform(0, 6.28, n), np.sqrt(q.uniform(0, 1, n)) * r * 0.5, q.uniform(0.25, 0.9, n), h * q.uniform(0.6, 1.15, n)
        aus = np.stack([np.cos(w), np.sin(w), 0 * w], -1)
        quer = np.stack([-np.sin(w), np.cos(w), 0 * w], -1) * (r * 0.11)
        fuss = V3([x, y, z - 0.012]) + aus * d[:, None]
        mitte = fuss + aus * (l * k * 0.35)[:, None] + V3([0, 0, 1]) * (l * 0.62)[:, None]
        spitze = fuss + aus * (l * k)[:, None] + V3([0, 0, 1]) * l[:, None]
        c = np.asarray(farbe) * q.uniform(0.75, 1.2, n)[:, None]
        for a, b in ((fuss, mitte), (mitte, spitze)):
            e = quer if a is fuss else quer * 0.8
            f = quer * 0.8 if a is fuss else quer * 0.08
            for s in (1, -1):
                K = np.stack([np.stack([a - e * s, a + e * s], 1), np.stack([b - f * s, b + f * s], 1)], 1)
                self.viele(K, V3([[[0, .02], [0, .02]]] * n), V3([[[.3, .3], [.6, .6]]] * n), 'glatt', np.minimum(c * (0.8 if a is fuss else 1.15), 1)[:, None, None], N=np.broadcast_to(V3([0, 0, 1.0]), (n, 1, 1, 3)) + aus[:, None, None] * 0.4)

    def tuer(self, x, z, b=0.24, h=0.42, art=0, tief=0.03, y=0.0, pfosten=0.04, stufe=True, sturz=True, bild=None):
        """Tür mit Mitte x, Schwelle z. art: 0 Brettertür, 1 Bohlentür, 2 zweiflügliges Tor."""
        yy = y + tief
        if art == 2:
            for i, (xa, xb) in enumerate(((x - b / 2, x), (x, x + b / 2))):
                self.tafel((xa, yy, z), (xb, yy, z), (xb, yy, z + h), (xa, yy, z + h), 'tuer', (0.505 + 0.25 * i, 0.745 + 0.25 * i), (0.01, 0.99), 1.0, teile=(1, 3))
        else:
            self.tafel((x - b / 2, yy, z), (x + b / 2, yy, z), (x + b / 2, yy, z + h), (x - b / 2, yy, z + h), 'tuer', (0.25 * art + 0.005, 0.25 * art + 0.245), (0.01, 0.99), 1.0, teile=(1, 3))
        if pfosten:
            p = pfosten
            self.holz((x - b / 2 - p / 2, z), (x - b / 2 - p / 2, z + h + p), p, 0.018, y)
            self.holz((x + b / 2 + p / 2, z), (x + b / 2 + p / 2, z + h + p), p, 0.018, y)
            if sturz:
                self.holz((x - b / 2 - p * 1.2, z + h + p / 2), (x + b / 2 + p * 1.2, z + h + p / 2), p * 1.15, 0.024, y)
        if stufe:
            self.quader(x - b / 2 - 0.05, y - 0.13, -0.05, b + 0.10, 0.13 + min(tief, 0.02), z + 0.05 - 0.004, fase=0.008, farbe=0.95)

    # ---------- Dächer ----------
    def dachflaeche(self, fl, fr, tl, tr, art='ziegel', breite=0.064, reihe=0.078, durch=0.018, dick=0.016, farbe=1.0, moos=0.35, wirr=1.0, ausschnitt=None, unten=True, schraeg=None):
        """Dachseite aus einzeln gelegten Ziegeln/Schindeln: fl, fr = First links/rechts, tl, tr = Traufe links/rechts (von außen gesehen).
        durch = Durchhang in der Mitte, ausschnitt(x, y, z) → True lässt Ziegel weg (Gaube, Schornstein).
        schraeg: Trapez oder Dreieck (Walm, Kegel) – die Ziegel behalten ihre Breite und werden an den Graten schräg geschnitten."""
        fl, fr, tl, tr = (V3(p, float) for p in (fl, fr, tl, tr))
        if schraeg:
            q_, w_ = einheit(tr - tl), np.linalg.norm(tr - tl)
            al, ar = (fl - tl) @ q_ / w_, (tr - fr) @ q_ / w_
            fl, fr = fl - q_ * al * w_, fr + q_ * ar * w_
            links, rechts = (lambda t: al * (1 - np.clip(t, 0, 1))), (lambda t: 1 - ar * (1 - np.clip(t, 0, 1)))
        quer = einheit((tr - tl) + (fr - fl))
        ab = ((tl - fl) + (tr - fr)) / 2
        nr = einheit(np.cross(ab, quer))
        nr = nr if nr[2] > 0 else -nr
        l = np.linalg.norm(ab)
        w = max(np.linalg.norm(tr - tl), np.linalg.norm(fr - fl))
        nz, ns = max(2, int(round(l / reihe))), max(2, int(round(w / breite)))
        ph = self.r.uniform(0, 6, 4)

        def ort(s, t):
            """s 0 … 1 links → rechts, t 0 … 1 First → Traufe"""
            s, t = s[..., None], t[..., None]
            P = (fl * (1 - s) + fr * s) * (1 - t) + (tl * (1 - s) + tr * s) * t
            st = np.clip(s[..., 0], 0, 1)
            senk = durch * np.sin(np.pi * st) * (0.55 + 0.45 * np.sin(np.pi * np.clip(t[..., 0], 0, 1))) + 0.005 * np.sin(st * 9 + ph[0]) * np.sin(t[..., 0] * 5 + ph[1])
            return P - nr * senk[..., None]
        ZS, ZT, ist_halb = [], [], []
        ziegel = art == 'ziegel'
        for j in range(nz):
            ver = 0.0 if ziegel else (j % 2) * 0.5
            g = np.arange(ns + (1 if ver else 0)) - ver
            ZS.append(np.stack([np.clip(g / ns, 0, 1), np.clip((g + 1) / ns, 0, 1)], -1)); ZT.append(np.full(len(g), j)); ist_halb.append(np.zeros(len(g)))
        S, J = np.concatenate(ZS), np.concatenate(ZT)
        K = len(S)
        r = self.r
        if not ziegel:       # Schindeln ungleich breit
            pass
        t1 = (J + 1) / nz + r.normal(0, 0.05 * wirr, K) / nz * (1 if ziegel else 1.8)
        rutsch = r.random(K) < (0 if art == 'stroh' else 0.012 * wirr)
        t1 = t1 + rutsch * r.uniform(0.15, 0.4, K) / nz
        t1 = np.where(J == nz - 1, np.maximum(t1, 1.0), t1)
        t0 = np.maximum(t1 - 1.35 / nz, 0.0)
        mitte = ort(S.mean(1), (J + 0.6) / nz)
        weg = np.zeros(K, bool)
        if ausschnitt is not None:
            weg = V3([bool(ausschnitt(*p)) for p in mitte])
        n = 3
        q = np.linspace(0, 1, n)
        dreh = r.normal(0, 0.04 * wirr, K)
        s = S[:, :1] + (S[:, 1:] - S[:, :1]) * (-0.004 + 1.008 * q[None])
        s0, s1 = s, s + ((r.normal(0, 0.06, K) * wirr) / ns)[:, None] * (0 if ziegel else 1)
        tt1 = t1[:, None] + dreh[:, None] * (q[None] - 0.5) * breite / l
        if art == 'stroh':      # Strohbündel greifen seitlich weit übereinander, Spitzen ungleich lang
            s0 = S[:, :1] + (S[:, 1:] - S[:, :1]) * (-0.15 + 1.3 * q[None])
            s1 = S[:, :1] + (S[:, 1:] - S[:, :1]) * (-0.42 + 1.84 * q[None])
            tt1 = tt1 + r.normal(0.02, 0.10, tt1.shape) / nz
            if not schraeg:
                s0, s1 = np.clip(s0, 0, 1), np.clip(s1, -0.008, 1.008)
        if schraeg:
            weg |= (S[:, 1] <= links(t1) + 0.1 / ns) | (S[:, 0] >= rechts(t1) - 0.1 / ns)
            s0, s1 = np.clip(s0, links(t0)[:, None], np.maximum(links(t0), rechts(t0))[:, None]), np.clip(s1, links(t1)[:, None], rechts(t1)[:, None])
        if ziegel:
            bogen = V3([0.0, 0.62, 0.25]) * dick * 0.9
        else:
            bogen = V3([0.0, 0.10, 0.0]) * dick
        kipp = r.normal(0, 0.10 * wirr, K)[:, None] * dick * (q[None] - 0.5) * 2
        heb = dick * (1.0 + np.abs(r.normal(0, 0.18 * wirr, K)))[:, None] + kipp
        A = ort(s0, np.broadcast_to(t0[:, None], s0.shape)) + nr * (0.0015 + bogen * 0.7)[None, :, None]
        E = ort(s1, tt1) + nr * (heb + bogen)[..., None]
        L = ort(s1, tt1) + nr * (heb * 0.10 + (bogen if ziegel else 0) * 0.55 - 0.002)[..., None]
        top = np.stack([A, E], 1)
        lip = np.stack([E, L], 1)
        keep = ~weg
        # Bild: eins von 32 Ziegelbildern
        nr_b = r.integers(0, 32, K)
        px, ph_ = 64, self.bild.LAGE[art][1] / 2
        hh = self.bild.LAGE[art][1] - 2 * self.bild.RAND
        bx = (nr_b % 16) * px
        by = (nr_b // 16) * ph_
        U = (bx[:, None] + 2 + (px - 4) * q[None]) / 512
        vv = lambda y: 1 - (np.clip(y, self.bild.RAND, None) - self.bild.RAND) / hh  # noqa: E731
        va, vb = vv(by + ph_ * 0.06), vv(by + ph_ - 3)
        VV = np.stack([va, vb], -1)[:, :, None]
        UU = np.stack([U, U], 1)
        if art == 'stroh':      # Halme laufen den Hang hinunter: Bild quer gelegt
            hs = self.bild.hoehe('stroh')
            u0, v0, br = r.uniform(0, 2, K), r.uniform(0, 1, K), min(0.95, breite / hs)
            UU = np.stack([np.stack([u0 + d] * n, -1) for d in (0.0, 1.35 * reihe)], 1)
            VV = np.broadcast_to((v0 * (1 - br))[:, None, None] + br * q[None, None], (K, 2, n))
        # Farbe: jeder Ziegel anders, dazu große Flecken; unten und am Rand dunkler, Moos auf der Schattenseite
        fl_ = 0.5 + 0.5 * np.sin(mitte[:, 0] * 3.1 + mitte[:, 1] * 2.3 + ph[2]) * np.sin(mitte[:, 2] * 5 + mitte[:, 0] * 1.7 + ph[3])
        c = np.asarray(farbe, float) * np.ones((K, 3)) * (0.86 + 0.16 * fl_ + r.normal(0, 0.055, K))[:, None]
        mo = np.clip(r.normal(moos * (J + 1) / nz * (0.3 + fl_), 0.12) - 0.18, 0, 0.75)[:, None]
        c = c * (1 - mo) + c * V3([0.66, 0.82, 0.55]) * mo
        flick = r.random(K) < 0.03 * wirr
        c = np.where(flick[:, None], np.minimum(c * 1.22, 1.0), c)
        c = np.clip(c, 0, 1)[keep]
        C = np.stack([c * 0.80, c], 1)[:, :, None] * np.ones((1, 1, n, 1))
        self.viele(top[keep], UU[keep], VV[keep], art, C, aussen=nr)
        N = np.broadcast_to(einheit(ab), lip[keep].shape)
        self.viele(lip[keep], UU[keep] if art == 'stroh' else np.stack([U, U], 1)[keep], VV[keep] if art == 'stroh' else np.stack([vb + 0.03, vb], -1)[keep][:, :, None], art, c * 0.72, N=N)
        # dunkle Lage darunter, damit nirgends Licht durchscheint, und Bretter von unten
        m1, m2 = (13, 7) if ausschnitt is not None else (5, 4)
        gs, gt = np.meshgrid(np.linspace(0, 1, m1), np.linspace(0, 1, m2))
        if schraeg:
            gs = links(gt) + (rechts(gt) - links(gt)) * gs
        G = ort(gs, gt)
        zelle = lambda A: np.stack([np.stack([A[:-1, :-1], A[:-1, 1:]], 2), np.stack([A[1:, :-1], A[1:, 1:]], 2)], 2).reshape((-1, 2, 2) + A.shape[2:])  # noqa: E731
        Z = zelle(G)
        da = np.ones(len(Z), bool)
        if ausschnitt is not None:
            da = V3([not any(ausschnitt(*p) for p in list(z.reshape(-1, 3)) + [z.mean((0, 1))]) for z in Z])
        self.viele((Z - nr * 0.005)[da], zelle(gs * w)[da], 0.5, *(('stroh', 0.45) if art == 'stroh' else ('balken', 0.25)), N=nr)
        if unten:
            self.viele((Z - nr * 0.03)[da], zelle(gt * l)[da], zelle(gs * 0.96 + 0.02)[da], 'bretter', 0.55, N=-nr)
            # Traufbrett
            kanten = [(k / 8, (k + 1) / 8) for k in range(8)] if ausschnitt is not None else [(0.0, 1.0)]
            for (a, b) in kanten:
                a, b = ort(V3([a]), V3([1.0]))[0], ort(V3([b]), V3([1.0]))[0]
                if ausschnitt is not None and (ausschnitt(*a) or ausschnitt(*b)):
                    continue
                self.balken(a - nr * 0.016 - einheit(ab) * 0.012, b - nr * 0.016 - einheit(ab) * 0.012, 0.016, 0.03, 0.9, hoch=nr, enden=False)
        return ort

    def ortgang(self, first, traufe, dick=0.022, hoch=0.05, farbe=1.0, zier=False):
        """Windbrett an der Giebelkante."""
        a, b = V3(first, float), V3(traufe, float)
        self.balken(a, b + (b - a) * 0.02, dick, hoch, farbe, hoch=(0, 0, 1))

    def firstziegel(self, a, b, r=0.036, art='ziegel', durch=0.018, farbe=1.0, lang=0.10, brettfarbe=0.95):
        """Firstziegel: halbrunde Hohlziegel, jeder überdeckt den nächsten (Schindeldach: zwei Bretter)."""
        a, b = V3(a, float), V3(b, float)
        l = np.linalg.norm(b - a)
        t = einheit(b - a)
        q = einheit(np.cross(t, [0, 0, 1.0]))
        senk = lambda s: durch * 0.55 * np.sin(np.pi * np.clip(s, 0, 1))  # noqa: E731
        if art == 'stroh':       # Strohwulst, mit Seilen gebunden
            k = np.linspace(0, 1, 7)
            K = a + (b - a) * k[:, None] - V3([0, 0, 1.0]) * (senk(k) + r * 0.25)[:, None]
            self.rohr(K, r * 1.05, 'stroh', 8, 6, farbe, v=(0.05, 0.95), unruhe=0.05)
            for i in range(1, max(2, int(l / 0.13))):
                m = K[0] + (K[-1] - K[0]) * i / max(2, int(l / 0.13)) - V3([0, 0, senk(i / max(2, int(l / 0.13)))])
                w = np.linspace(-0.3, np.pi + 0.3, 7)
                self.rohr(m + r * 1.12 * (np.cos(w)[:, None] * q + np.sin(w)[:, None] * V3([0, 0, 1.0])), 0.0055, 'seil', 4, 6, 0.9, v=(.15, .85), deckel=False)
            return
        if art != 'ziegel':
            for s in (-1, 1):
                m = (a + b) / 2 - V3([0, 0, senk(0.5)])
                nn = einheit(q * s * 0.62 + V3([0, 0, 1.0]))
                e = q * s * 0.030
                if np.ndim(brettfarbe):       # Bleiblech statt Brettern (Schiefer, Kupfer)
                    self.brett(a + e * 0.8 - [0, 0, .008], b + e * 0.8 - [0, 0, .008], 0.058, 0.010, nn, 'glatt', brettfarbe, (0.1, 0.8))
                    continue
                self.brettle(a + e - [0, 0, .008], m + e - [0, 0, .008], 0.085, 0.014, nn, brettfarbe)
                self.brettle(m + e - [0, 0, .008], b + e - [0, 0, .008], 0.085, 0.014, nn, brettfarbe)
            return
        n = max(2, int(round(l / lang)))
        w = np.linspace(-0.12, np.pi + 0.12, 6)
        hh = self.bild.LAGE[art][1] - 2 * self.bild.RAND
        for i in range(n):
            s0, s1 = i / n, (i + 1.12) / n
            ra, rb = r * 0.90, r * self.r.uniform(1.0, 1.1)
            z = self.r.normal(0, 0.002)
            pa, pb = a + t * l * s0 - V3([0, 0, senk(s0) - z]), a + t * l * min(s1, 1.004) - V3([0, 0, senk(s1) - z])
            ring = lambda p, rr: p + rr * (np.cos(w)[:, None] * q + np.sin(w)[:, None] * V3([0, 0, 1.0]))  # noqa: B023,E731
            P = np.stack([ring(pa, ra), ring(pb, rb), ring(pb, rb * 0.72)])
            k = self.r.integers(0, 16)
            c = np.clip(np.asarray(farbe) * self.r.uniform(0.82, 1.08), 0, 1)
            u = (k * 64 + 3 + 58 * np.linspace(0, 1, 6)) / 512
            v = 1 - (V3([4, 84, 88.0]) / hh)
            nn = np.cos(w)[:, None] * q + np.sin(w)[:, None] * V3([0, 0, 1.0])
            self.gitter(P[:2], u[None], v[:2, None], art, c, normal=np.broadcast_to(nn, (2, 6, 3)))
            self.gitter(P[1:], u[None], v[1:, None], art, c * 0.6, normal=t)

    def satteldach(self, x0, x1, y0, y1, z_traufe, z_first, art='ziegel', achse='x', ueber=0.07, giebel=0.06, farbe=1.0, first=0.5, durch=0.018, ausschnitt=None, sparren=True, moos=0.35, wirr=1.0, seiten=(1, 1), firstfarbe=0.95, ortgang=(1, 1), **kw):
        """Satteldach über dem Rechteck; achse = Richtung des Firsts. z_traufe = Höhe an der Hauswand."""
        if achse == 'y':
            # gedreht bauen: Haus um −90° in ein x-Dach legen
            with self.an(0, 0, 0, 90):
                k = (lambda x, y, z: ausschnitt(-y, x, z)) if ausschnitt else None
                self.satteldach(y0, y1, -x1, -x0, z_traufe, z_first, art, 'x', ueber, giebel, farbe, 1 - first, durch, k, sparren, moos, wirr, seiten[::-1], firstfarbe, ortgang, **kw)
            return
        xa, xb = x0 - giebel, x1 + giebel
        yf = y0 + (y1 - y0) * first
        fa, fb = V3([xa, yf, z_first]), V3([xb, yf, z_first])
        for s, yw, an in ((-1, y0, seiten[0]), (1, y1, seiten[1])):
            if not an:
                continue
            st = (z_first - z_traufe) / abs(yw - yf)
            yt, zt = yw + s * ueber, z_traufe - st * ueber
            tl, tr = V3([xa, yt, zt]), V3([xb, yt, zt])
            if s < 0:
                self.dachflaeche(fa, fb, tl, tr, art, durch=durch, ausschnitt=ausschnitt, farbe=farbe, moos=moos, wirr=wirr, **kw)
            else:
                self.dachflaeche(fb, fa, tr, tl, art, durch=durch, ausschnitt=ausschnitt, farbe=farbe, moos=moos * 1.3, wirr=wirr, **kw)
            for x in [x for x, ja in zip((xa + 0.004, xb - 0.004), ortgang) if ja]:
                self.ortgang((x, yf, z_first - 0.026), (x, yt, zt - 0.022))
            if sparren:
                for x in np.arange(x0 + 0.06, x1, 0.13):
                    e = V3([x, yt - s * 0.02, zt - 0.046 + st * 0.02])
                    if ausschnitt is not None and ausschnitt(x, yt, zt):
                        continue
                    self.balken(e, e + V3([0, -s * 0.13, st * 0.13]), 0.026, 0.034, 0.9)
        self.firstziegel(fa + [0, 0, 0.004], fb + [0, 0, 0.004], art=art, durch=durch, farbe=farbe, brettfarbe=firstfarbe)

    def pultdach(self, x0, x1, y_hoch, y_tief, z_hoch, z_tief, art='ziegel', rand=0.05, **kw):
        """Pultdach, fällt von y_hoch nach y_tief ab."""
        s = np.sign(y_tief - y_hoch)
        a, b = (x0 - rand, x1 + rand) if s < 0 else (x1 + rand, x0 - rand)
        self.dachflaeche((a, y_hoch, z_hoch), (b, y_hoch, z_hoch), (a, y_tief, z_tief), (b, y_tief, z_tief), art, **kw)
        for x in (x0 - rand + 0.004, x1 + rand - 0.004):
            self.ortgang((x, y_hoch, z_hoch - 0.022), (x, y_tief, z_tief - 0.022), hoch=0.04)

    def walmdach(self, x0, x1, y0, y1, z_traufe, z_first, walm=0.3, art='ziegel', ueber=0.07, farbe=1.0, krueppel=0.0, durch=0.010, moos=0.35, wirr=1.0, sparren=True, enden=(1, 1), giebel=0.05, brettfarbe=0.95, **kw):
        """Walmdach, First längs x. walm = wie weit der First hinter der Hauswand endet. krueppel 0 … 1: unterer Teil des Giebels bleibt stehen
        (Krüppelwalm: 0,5 = Walm nur in der oberen Hälfte). enden = an welcher Seite (links, rechts) gewalmt wird, sonst Giebel."""
        ym = (y0 + y1) / 2
        st = (z_first - z_traufe) / ((y1 - y0) / 2)
        yt0, yt1, zt = y0 - ueber, y1 + ueber, z_traufe - st * ueber
        zk = zt + (z_first - zt) * krueppel                  # Höhe der Walmtraufe
        halb = (z_first - zk) / st                            # halbe Breite des Walms dort
        XA, XB = x0 - (giebel if krueppel or not enden[0] else ueber), x1 + (giebel if krueppel or not enden[1] else ueber)
        fa, fb = V3([x0 + walm if enden[0] else XA, ym, z_first]), V3([x1 - walm if enden[1] else XB, ym, z_first])
        n = dict(art=art, farbe=farbe, durch=durch, wirr=wirr, **kw)
        for s in (-1, 1):
            yt = yt0 if s < 0 else yt1
            L, R = (fa, fb) if s < 0 else (fb, fa)
            TL, TR = V3([XA if s < 0 else XB, yt, zt]), V3([XB if s < 0 else XA, yt, zt])
            if krueppel:
                # oberer Teil Trapez, unterer Teil volles Rechteck; Fuge liegt auf einer Ziegelreihe
                yk = ym + s * halb
                ML, MR = V3([TL[0], yk, zk]), V3([TR[0], yk, zk])
                self.dachflaeche(ML, MR, TL, TR, moos=moos * (1 if s < 0 else 1.3), **n)
                self.dachflaeche(L, R, ML - V3([0, -s * 0.012, 0.012 * st]), MR - V3([0, -s * 0.012, 0.012 * st]), moos=moos, schraeg=True, unten=False, **n)
            else:
                self.dachflaeche(L, R, TL, TR, moos=moos * (1 if s < 0 else 1.3), schraeg=True, **n)
            if sparren:
                for x in np.arange(x0 + 0.06, x1, 0.13):
                    e = V3([x, yt - s * 0.02, zt - 0.046 + st * 0.02])
                    self.balken(e, e + V3([0, -s * 0.13, st * 0.13]), 0.026, 0.034, 0.9)
        for s, F, an in ((-1, fa, enden[0]), (1, fb, enden[1])):
            X = XA if s < 0 else XB
            if not an:
                for yt in (yt0, yt1):
                    self.ortgang((X - s * 0.004, ym, z_first - 0.026), (X - s * 0.004, yt, zt - 0.022))
                continue
            A, B_ = V3([X, ym - s * -halb, zk]), V3([X, ym - s * halb, zk])       # von außen gesehen links, rechts
            self.dachflaeche(F, F, A, B_, moos=moos, schraeg=True, unten=not krueppel, **n)
            for p in (A, B_):
                self.firstziegel(p + [0, 0, 0.010], F + [0, 0, 0.004], 0.030, art=art, durch=0, farbe=farbe, brettfarbe=brettfarbe)
            if krueppel:
                for yt, q in ((yt0, ym - halb), (yt1, ym + halb)):
                    self.ortgang((X - s * 0.004, q, zk - 0.024), (X - s * 0.004, yt, zt - 0.022))
        self.firstziegel(fa + [0, 0, 0.006], fb + [0, 0, 0.006], art=art, durch=durch, farbe=farbe, brettfarbe=brettfarbe)

    def kegeldach(self, x, y, r, z0, z1, seiten=10, art='schindel', farbe=1.0, breite=0.055, reihe=0.06, winkel=0.0, **kw):
        """Spitzes Turmdach aus schmalen Dreiecken."""
        w = np.radians(winkel) + np.arange(seiten + 1) / seiten * 2 * np.pi
        for a, c in zip(w[:-1], w[1:]):
            p, q = V3([x + np.cos(a) * r, y + np.sin(a) * r, z0]), V3([x + np.cos(c) * r, y + np.sin(c) * r, z0])
            self.dachflaeche((x, y, z1), (x, y, z1), p, q, art, breite, reihe, durch=0, farbe=farbe, schraeg=True, **kw)

    # ---------- Bögen ----------
    def bogenwand(self, x0, x1, z0, z1, boegen, streifen='bruchstein', farbe=1.0, offen=(), tief=0.05, laibung='quader', steine=0.045, y=0.0, hinten=None, stein='quader', steinfarbe=1.0, **kw):
        """Wand mit Rundbögen: boegen = (Mitte x, Breite, Boden z, Kämpferhöhe z[, Bogenhöhe]); steine = Höhe der Keilsteine (0 = keine).
        hinten = Farbe einer Rückwand in der Öffnung (dunkler Raum)."""
        B_ = [(m, w, a, k, (r[0] if r else w / 2)) for m, w, a, k, *r in boegen]
        self.wand(x0, x1, z0, z1, streifen, farbe, [(m - w / 2, m + w / 2, a, k + h) for m, w, a, k, h in B_] + list(offen), tief=tief, laibung=laibung, y=y, **kw)
        hs = self.bild.hoehe(streifen)
        for m, w, a, k, h in B_:
            t = np.linspace(0, np.pi, 13)
            X, Z = m - np.cos(t) * w / 2, k + np.sin(t) * h
            u0 = self.r.uniform(0, 1)
            P = np.stack([np.c_[X, np.full(13, y), Z], np.c_[X, np.full(13, y), np.full(13, k + h)]])
            self.gitter(P, (X + u0)[None], np.clip(1 - (k + h - P[..., 2]) / hs, 0, 1), streifen, farbe, normal=(0, -1, 0))
            hl = self.bild.hoehe(laibung)
            P = np.stack([np.c_[X, np.full(13, y), Z], np.c_[X, np.full(13, y + tief), Z]])
            N = np.stack([np.c_[np.cos(t), t * 0, -np.sin(t)]] * 2)
            self.gitter(P, (t * w / 2)[None], V3([[0.1], [min(0.9, 0.1 + tief / hl)]]), laibung, np.asarray(farbe) * 0.75, normal=N)
            if hinten is not None:
                self.viereck((m - w / 2, y + tief, a), (m + w / 2, y + tief, a), (m + w / 2, y + tief, k + h), (m - w / 2, y + tief, k + h), 'glatt', (0, 1), (0.1, 0.9), hinten)
            if steine:
                n = max(5, int(round(np.pi * w / 2 / 0.055)) | 1)
                g = np.linspace(0, np.pi, n + 1)
                for i in range(n):
                    a0, a1 = g[i] + 0.02, g[i + 1] - 0.02
                    schl = i == n // 2
                    st_ = steine * (1.25 if schl else self.r.uniform(0.92, 1.08))
                    v = 0.013 * (1.6 if schl else self.r.uniform(0.7, 1.2))
                    e = lambda q, d, yy: V3([m - np.cos(q) * (w / 2 + d), yy, k + np.sin(q) * (h + d)])  # noqa: E731,B023
                    A = [e(a0, 0, y - v), e(a1, 0, y - v), e(a1, st_, y - v), e(a0, st_, y - v)]
                    D = [e(a0, 0, y), e(a1, 0, y), e(a1, st_, y), e(a0, st_, y)]
                    c = np.asarray(steinfarbe) * self.r.uniform(0.84, 1.06)
                    u = self.r.integers(0, 8) * 0.25 + 0.02
                    self.gitter(V3([[A[0], A[1]], [A[3], A[2]]]), V3([[u, u + 0.12], [u, u + 0.12]]), V3([[0.1, 0.1], [0.8, 0.8]]), stein, c, normal=(0, -1, 0))
                    mi = np.mean(A, 0)
                    for p, q in ((0, 1), (1, 2), (2, 3), (3, 0)):
                        nn = (A[p] + A[q]) / 2 - mi
                        self.gitter(V3([[A[p], A[q]], [D[p], D[q]]]), V3([[u, u + 0.1]] * 2), V3([[0.9, 0.9], [0.8, 0.8]]), stein, c * 0.9, normal=nn)

    # ---------- Blankes Metall ----------
    def blank(self, mitte, profil, farbe, seiten=16, oval=1.0, glanz=1.0, von=-120.0):
        """Drehkörper aus poliertem Metall (Kupfer, Gold, Stahl): Himmel oben, dunkler Streifen am Horizont, heller Strich an einer Seite – in die Farbe gemalt."""
        p = V3(profil, float)
        w = np.linspace(0, 2 * np.pi, seiten + 1)
        d = np.gradient(p, axis=0)
        n = einheit(np.c_[d[:, 1], -d[:, 0]] + 1e-9)
        self.dreh(mitte, profil, 'glatt', seiten, metallton(farbe, n[:, 1:] * np.ones_like(w)[None], np.cos(w - np.radians(von))[None] * np.abs(n[:, :1]), glanz), v=(0.1, 0.9), oval=oval)

    # ---------- Schornstein ----------
    def schornstein(self, x, y, z0, z1, b=0.17, t=None, art='backstein', kopf=0.03, toepfe=1, farbe=1.0, rauch=True):
        """Gemauerter Schornstein mit vorkragendem Kopf, Tonröhren; merkt sich die Öffnung für den Rauch."""
        t = t or b
        for a, c in (((x - b / 2, y - t / 2), (x + b / 2, y - t / 2)), ((x + b / 2, y - t / 2), (x + b / 2, y + t / 2)), ((x + b / 2, y + t / 2), (x - b / 2, y + t / 2)), ((x - b / 2, y + t / 2), (x - b / 2, y - t / 2))):
            with self.seite(a, c) as l:
                self.wand(0, l, z0, z1, art, farbe, raster=0.12, welle=0.002)
        k = kopf
        self.quader(x - b / 2 - k * .5, y - t / 2 - k * .5, z1 - 0.075, b + k, t + k, 0.03, art, 0.95)
        self.quader(x - b / 2 - k, y - t / 2 - k, z1 - 0.045, b + 2 * k, t + 2 * k, 0.045, art, np.asarray(farbe) * 0.95)
        self.quader(x - b / 2 - k * .6, y - t / 2 - k * .6, z1, b + 1.2 * k, t + 1.2 * k, 0.016, 'quader', 0.72, fase=0.006)
        oben = z1 + 0.016
        for i in range(toepfe):
            xx = x + (i - (toepfe - 1) / 2) * b * 0.5
            rr = min(b / max(toepfe, 1.4), t) * 0.34
            self.dreh((xx, y, oben), [(rr, 0), (rr * 0.92, 0.055), (rr * 1.08, 0.062), (rr * 1.08, 0.076), (rr * 0.8, 0.077), (rr * 0.7, 0.03)], 'glatt', 9, ton('#a9664a'), v=(0.1, 0.9))
            self.scheibe((xx, y, oben + 0.04), rr * 0.75, 0.03)
            if rauch:
                self.rauch.append(self.ort(xx, y, oben + 0.08))
        if not toepfe:
            self.tafel((x - b * .34, y - t * .34, oben + .001), (x + b * .34, y - t * .34, oben + .001), (x + b * .34, y + t * .34, oben + .001), (x - b * .34, y + t * .34, oben + .001), 'glatt', (0, .1), (.4, .6), 0.02)
            if rauch:
                self.rauch.append(self.ort(x, y, oben + 0.02))

    def scheibe(self, mitte, r, farbe, streifen='glatt', seiten=9, hoch=(0, 0, 1), bild=None):
        m = V3(mitte, float)
        n = einheit(hoch)
        q = einheit(np.cross(n, [0, 1.0, 0] if abs(n[1]) < 0.8 else [1.0, 0, 0]))
        o = np.cross(n, q)
        w = np.linspace(0, 2 * np.pi, seiten + 1)
        rand = m + r * (np.cos(w)[:, None] * q + np.sin(w)[:, None] * o)
        P = np.stack([np.broadcast_to(m, rand.shape), rand])
        if streifen == 'stirn':
            i = self.r.integers(0, 12) if bild is None else bild
            u, v = (i + 0.5) / 6 + np.stack([w * 0, np.cos(w) * 0.066]), 0.5 + np.stack([w * 0, np.sin(w) * 0.066]) / self.bild.hoehe('stirn')
        else:
            hs = self.bild.hoehe(streifen)
            k = min(1.0, 0.48 * hs / r)
            u, v = np.stack([w * 0, np.cos(w) * r * k]) + self.r.uniform(0, 2), 0.5 + np.stack([w * 0, np.sin(w) * r * k]) / hs
        self.gitter(P, u, v, streifen, farbe, normal=n)

    # ---------- Runde Dinge ----------
    def kugel(self, mitte, r, streifen='glatt', farbe=1.0, seiten=8, ringe=4, mass=(1, 1, 1), unruhe=0.0, halb=False):
        w = np.linspace(0 if halb else -np.pi / 2, np.pi / 2, ringe + 1)
        l = np.linspace(0, 2 * np.pi, seiten + 1)
        R = np.ones((ringe + 1, seiten + 1))
        if unruhe:
            R = 1 + self.r.normal(0, unruhe, R.shape); R[:, -1] = R[:, 0]; R[0] = R[0, 0]; R[-1] = R[-1, 0]
        D = np.stack([np.cos(w)[:, None] * np.cos(l), np.cos(w)[:, None] * np.sin(l), np.sin(w)[:, None] * np.ones_like(l)], -1)
        P = V3(mitte, float) + D * R[..., None] * r * V3(mass, float)
        N = einheit(D / V3(mass, float))
        um = 2 * np.pi * r
        self.gitter(P, (l / (2 * np.pi) * um)[None] + self.r.uniform(0, 2), np.clip(0.5 + (w / np.pi * r * 2.4)[:, None] / self.bild.hoehe(streifen), 0.02, 0.98), streifen, farbe, normal=N)

    def stamm(self, a, b, r, farbe=1.0, seiten=8, streifen='rinde', duenn=0.9, enden=(True, True)):
        """Rundholz mit Sägeschnitten an den Enden."""
        a, b = V3(a, float), V3(b, float)
        t = einheit(b - a)
        self.rohr([a, (a + b) / 2 + self.r.normal(0, r * 0.06, 3), b], (r, r * 0.97, r * duenn), streifen, seiten, 2, farbe, v=(0.03, 0.97), deckel=False, unruhe=0.03)
        for an, e, rr, n in ((enden[0], a, r, -t), (enden[1], b, r * duenn, t)):
            if an:
                self.scheibe(e, rr * 1.0, self.r.uniform(0.85, 1.0), 'stirn', seiten, n)

    def fass(self, x, y, z=0.0, r=0.085, h=0.2, offen=False, inhalt=None, farbe=1.0, seiten=12):
        """Fass aus Dauben mit Eisenreifen."""
        z0 = self.n
        prof = [(r * 0.80, 0), (r * 0.94, h * 0.22), (r, h * 0.5), (r * 0.94, h * 0.78), (r * 0.80, h)]
        with self.an(x, y, z, self.r.uniform(0, 360)):
            p = V3(prof)
            w = np.linspace(0, 2 * np.pi, seiten + 1)
            P = np.stack([p[:, :1] * np.cos(w), p[:, :1] * np.sin(w), np.broadcast_to(p[:, 1:], (len(p), seiten + 1))], -1)
            # Dauben: Bretterstreifen steht senkrecht (u läuft hoch), v springt je Daube
            f = np.asarray(farbe) * self.r.uniform(0.85, 1.05)
            K, U, V, C, N = [], [], [], [], []
            for i in range(seiten):
                q = P[:, i:i + 2]
                k = self.r.integers(0, 4)
                K.append(q); U.append(np.broadcast_to(p[:, 1:] + self.r.uniform(0, 2), (5, 2))); V.append(np.broadcast_to(V3([[0.25 * k + 0.02, 0.25 * k + 0.23]]), (5, 2)))
                C.append(np.broadcast_to(f * self.r.uniform(0.82, 1.1), (3,)))
                nn = q * V3([1, 1, 0]); nn = einheit(nn) + V3([0, 0, 1.0]) * ((p[:, 1] / h - 0.5) * 0.5)[:, None, None]
                N.append(nn)
            self.viele(K, V3(U), V3(V), 'bretter', V3(C) * 0.85, N=V3(N))
            for hz in (0.13, 0.30, 0.70, 0.87):
                rr = np.interp(hz * h, p[:, 1], p[:, 0]) + 0.003
                d = h * 0.032
                r1, r2 = np.interp(hz * h - d, p[:, 1], p[:, 0]) + 0.0035, np.interp(hz * h + d, p[:, 1], p[:, 0]) + 0.0035
                self.dreh((0, 0, 0), [(r1, hz * h - d), (r2, hz * h + d)], 'eisen', seiten, 0.95, v=(0.3, 0.5))
                del rr
            if offen:
                self.dreh((0, 0, 0), [(r * 0.80, h), (r * 0.70, h), (r * 0.72, h * 0.8)], 'bretter', seiten, 0.6, v=(0.05, 0.2))
                s, c = inhalt or ('glatt', 0.05)
                self.scheibe((0, 0, h * 0.86), r * 0.74, c, s, seiten)
            else:
                self.scheibe((0, 0, h * 0.955), r * 0.80, 0.9, 'bretter', seiten)
                self.dreh((0, 0, 0), [(r * 0.80, h), (r * 0.72, h), (r * 0.72, h * 0.95)], 'bretter', seiten, 0.8, v=(0.05, 0.2))
        return self.n - z0

    def kiste(self, x, y, z=0.0, b=0.17, t=None, h=None, winkel=0.0, offen=False, farbe=1.0):
        t, h = t or b, h or b * 0.8
        with self.an(x, y, z, winkel):
            for a, c in (((-b / 2, -t / 2), (b / 2, -t / 2)), ((b / 2, -t / 2), (b / 2, t / 2)), ((b / 2, t / 2), (-b / 2, t / 2)), ((-b / 2, t / 2), (-b / 2, -t / 2))):
                with self.seite(a, c) as l:
                    n = max(2, int(round(h / 0.05)))
                    for i in range(n):
                        self.brettle((0, 0, h * (i + 0.5) / n), (l, 0, h * (i + 0.5) / n), h / n * 0.95, 0.008, (0, -1, 0), farbe)
                    for xx in (0.012, l - 0.012):
                        self.brettle((xx, -0.008, 0), (xx, -0.008, h), 0.024, 0.007, (0, -1, 0), np.asarray(farbe) * 0.9)
            if not offen:
                n = max(2, int(round(t / 0.055)))
                for i in range(n):
                    self.brettle((-b / 2 - .006, -t / 2 + t * (i + 0.5) / n, h + 0.008), (b / 2 + .006, -t / 2 + t * (i + 0.5) / n, h + 0.008), t / n * 0.94, 0.009, (0, 0, 1), farbe)
            else:
                self.tafel((-b / 2, -t / 2, h * 0.55), (b / 2, -t / 2, h * 0.55), (b / 2, t / 2, h * 0.55), (-b / 2, t / 2, h * 0.55), 'bretter', (0, b), (0.02, 0.23), 0.35)

    def sack(self, x, y, z=0.0, r=0.075, h=0.16, farbe=(0.80, 0.70, 0.52), offen=None, winkel=None, liegt=False):
        """Gefüllter Sack: unten breit und eingesunken, oben zugebunden; offen = (Streifen, Farbe) zeigt den Inhalt."""
        s = 9
        with self.an(x, y, z, self.r.uniform(0, 360) if winkel is None else winkel, kipp=78 if liegt else 0):
            if offen:
                prof = [(r * 0.86, 0), (r * 1.08, h * 0.14), (r * 1.04, h * 0.42), (r * 0.9, h * 0.72), (r * 0.98, h * 0.80), (r * 0.80, h * 0.80), (r * 0.76, h * 0.70)]
            else:
                prof = [(r * 0.8, 0), (r * 1.10, h * 0.13), (r * 1.08, h * 0.38), (r * 0.84, h * 0.66), (r * 0.36, h * 0.83), (r * 0.24, h * 0.87), (r * 0.42, h * 0.97), (r * 0.30, h * 0.98), (0.001, h * 0.9)]
            self.dreh((0, 0, 0), prof, 'tuch', s, farbe, v=(0.05, 0.95), unruhe=0.045, oval=0.9)
            if offen:
                self.kugel((0, 0, h * 0.68), r * 0.80, offen[0], offen[1], 9, 3, (1, 0.9, 0.42), 0.05, halb=True)
            else:
                self.dreh((0, 0, 0), [(r * 0.27, h * 0.845), (r * 0.31, h * 0.865), (r * 0.27, h * 0.885)], 'seil', s, 0.9, v=(0.1, 0.9), oval=0.9)

    def korb(self, x, y, z=0.0, r=0.08, h=0.08, henkel=False, farbe=1.0, seiten=11, oval=1.0):
        with self.an(x, y, z, self.r.uniform(0, 360)):
            self.dreh((0, 0, 0), [(r * 0.74, 0), (r * 0.9, h * 0.5), (r, h), (r * 1.03, h * 1.06), (r * 0.94, h * 1.08), (r * 0.86, h * 0.66)], 'korb', seiten, farbe, v=(0.04, 0.95), oval=oval)
            self.scheibe((0, 0, h * 0.68), r * 0.88, 0.45, 'korb', seiten)
            if henkel:
                a = np.linspace(0, np.pi, 6)
                self.rohr(np.c_[np.cos(a) * r, np.zeros(6), h + np.sin(a) * r * 1.0], 0.006, 'seil', 5, 5, 0.8, v=(0.2, 0.8), deckel=False)

    def haufen(self, x, y, z, r, h, n, art, farben, gross, mass=(1, 1, 0.9), seiten=6, ringe=3, unruhe=0.0):
        """Lockerer Haufen runder Dinge (Äpfel, Kohl, Wolle, Erz …)."""
        for i in range(n):
            a, q = i * 2.399963, np.sqrt((i + 0.4) / n)
            c = farben[self.r.integers(0, len(farben))]
            hh = h * (1 - q ** 2)
            self.kugel((x + np.cos(a) * q * r, y + np.sin(a) * q * r, z + hh + gross * 0.35), gross * self.r.uniform(0.85, 1.15), art, np.asarray(c) * self.r.uniform(0.85, 1.08), seiten, ringe, mass, unruhe)

    def rad(self, x, y, z, r, achse='y', dick=0.022, speichen=8, farbe=1.0):
        """Wagenrad mit Felge, Eisenreif, Nabe und Speichen; achse = Richtung der Achse."""
        with self.an(x, y, z, 0 if achse == 'y' else 90, kipp=90):
            n = 16
            w = np.linspace(0, 2 * np.pi, n + 1)
            ri = r * 0.80
            for r0, r1, z0, z1, st, nn in ((r, r, -dick / 2, dick / 2, 'eisen', 1), (ri, ri, dick / 2, -dick / 2, 'balken', -1)):
                P = np.stack([np.c_[np.cos(w) * r0, np.sin(w) * r0, np.full(n + 1, z0)], np.c_[np.cos(w) * r1, np.sin(w) * r1, np.full(n + 1, z1)]])
                self.gitter(P, (w * r)[None], V3([[0.3], [0.6]]), st, farbe, normal=np.broadcast_to(np.c_[np.cos(w), np.sin(w), w * 0] * nn, P.shape))
            for s in (-1, 1):
                P = np.stack([np.c_[np.cos(w) * ri, np.sin(w) * ri, np.full(n + 1, s * dick / 2)], np.c_[np.cos(w) * r, np.sin(w) * r, np.full(n + 1, s * dick / 2)]])
                self.gitter(P, (w * r)[None], V3([[0.2], [0.7]]), 'balken', np.asarray(farbe) * 1.15, normal=(0, 0, s))
            for i in range(speichen):
                a = i / speichen * 2 * np.pi
                self.balken((np.cos(a) * r * 0.12, np.sin(a) * r * 0.12, 0), (np.cos(a) * ri, np.sin(a) * ri, 0), 0.10 * r, dick * 0.5, np.asarray(farbe) * 1.2, enden=False)
            self.dreh((0, 0, -dick * 1.1), [(r * 0.10, 0), (r * 0.17, dick * 0.5), (r * 0.17, dick * 1.7), (r * 0.09, dick * 2.2), (0.001, dick * 2.2)], 'balken', 8, np.asarray(farbe), v=(0.1, 0.9))

    def handkarren(self, x, y, winkel, laenge=0.42, farbe=1.0):
        """Zweirädriger Handkarren (leer), Deichseln nach vorne (−y) auf dem Boden. Ladefläche bei z = 0,135."""
        with self.an(x, y, 0, winkel):
            b, l = 0.24, laenge
            for i in range(4):
                xx = -b / 2 + b * (i + 0.5) / 4
                self.brettle((xx, -l / 2, 0.135), (xx, l / 2, 0.135), b / 4 * 0.96, 0.012, farbe=farbe)
            for s in (-1, 1):
                self.brettle((s * b / 2, -l / 2, 0.165), (s * b / 2, l / 2, 0.165), 0.06, 0.012, (s, 0, 0), farbe)
                self.balken((s * b * 0.36, l * 0.45, 0.115), (s * b * 0.36, -l * 0.62, 0.105), 0.022, farbe=farbe)
                self.balken((s * b * 0.36, -l * 0.62, 0.105), (s * b * 0.34, -l * 1.02, 0.02), 0.02, farbe=farbe)
                self.rad(s * (b / 2 + 0.03), 0.02, 0.095, 0.095, 'x', farbe=farbe)
            self.brettle((-b / 2, l / 2, 0.165), (b / 2, l / 2, 0.165), 0.06, 0.012, (0, 1, 0), farbe)
            self.balken((-b / 2 - 0.05, 0.02, 0.095), (b / 2 + 0.05, 0.02, 0.095), 0.018, farbe=0.7)

    def leiter(self, a, b, breit=0.10, sprossen=7, quer=(1, 0, 0)):
        a, b, q = V3(a, float), V3(b, float), einheit(V3(quer, float))
        for s in (-1, 1):
            self.rohr([a + q * s * breit / 2, b + q * s * breit / 2], 0.009, 'balken', 5, farbe=1.5, v=(0.1, 0.5))
        for i in range(sprossen):
            m = a + (b - a) * (i + 0.7) / sprossen
            self.rohr([m - q * breit / 2, m + q * breit / 2], 0.006, 'balken', 5, farbe=1.5, v=(0.1, 0.5), deckel=False)

    def seil(self, a, b, r=0.006, durch=0.0, teile=4, farbe=1.0):
        a, b = V3(a, float), V3(b, float)
        w = np.linspace(0, 1, 5)
        self.rohr(a + (b - a) * w[:, None] - V3([0, 0, 1.0]) * (np.sin(w * np.pi) * durch)[:, None], r, 'seil', 5, teile, farbe, v=(0.15, 0.85), deckel=False)

    def tuchbahn(self, a, b, h, farbe=1.0, falten=5, tief=0.012, teile=(12, 4), streifen='tuch', wurf=0.0, unten=0.0, blaeh=0.0):
        """Hängende Stoffbahn (beidseitig) an der Linie a → b, h lang, mit Falten; blaeh = vom Wind ausgestellt."""
        a, b = V3(a, float), V3(b, float)
        t = einheit(b - a)
        q = einheit(np.cross(t, [0, 0, 1.0]))
        l = np.linalg.norm(b - a)
        s, v = np.linspace(0, 1, teile[0] + 1), np.linspace(0, 1, teile[1] + 1)
        ph = self.r.uniform(0, 6)
        F = np.sin(s * falten * 2 * np.pi + ph)[None] * tief * (0.35 + 0.65 * v[:, None]) + blaeh * np.sin(v * np.pi * 0.62)[:, None]
        durch = wurf * np.sin(s * np.pi)[None]
        lang = h * (1 + unten * np.sin(s * 5 + ph))[None]
        P = a + np.outer(s * l, t)[None] + F[..., None] * q - V3([0, 0, 1.0]) * (v[:, None] * lang + durch)[..., None]
        c = np.asarray(farbe, float) * np.ones(3)
        sch = 0.86 + 0.14 * np.sin(s * falten * 2 * np.pi + ph + 0.8)
        C = c[None, None] * (sch[None] * (1 - 0.10 * v[:, None]))[..., None]
        hs = self.bild.hoehe(streifen)
        U, V_ = (s * l)[None] + self.r.uniform(0, 2), np.clip(1 - v * min(1, h / hs), 0, 1)[:, None]
        self.gitter(P, U, V_, streifen, C)
        N = np.gradient(P, axis=1), np.gradient(P, axis=0)
        n = einheit(np.cross(*N))
        self.gitter(P + n * -0.0015, U, V_, streifen, C * 0.92, normal=-n)

    def plane(self, P0, P1, P2, P3, farben, bahnen=8, durch=0.03, streifen='tuch', saum=0.05, teile=5, zacken=True):
        """Marktstand-Plane: P0→P1 hintere/obere Kante, P3→P2 vordere/untere. Bahnen abwechselnd gefärbt, durchhängend, vorne ein Saum."""
        P0, P1, P2, P3 = (V3(p, float) for p in (P0, P1, P2, P3))
        t = np.linspace(0, 1, teile + 1)
        ph = self.r.uniform(0, 6)

        def ort(s, t):
            s, t = np.asarray(s, float)[..., None], np.asarray(t, float)[..., None]
            P = (P0 * (1 - s) + P1 * s) * (1 - t) + (P3 * (1 - s) + P2 * s) * t
            return P - V3([0, 0, 1.0]) * (durch * np.sin(np.pi * t) * (0.55 + 0.45 * np.sin(np.pi * s)) + durch * 0.35 * np.abs(np.sin(s * np.pi * 2 + ph * 0)) * t + 0.004 * np.sin(s * 31 + ph))
        for i in range(bahnen):
            s = np.linspace(i / bahnen, (i + 1) / bahnen, 3)
            S, T_ = np.meshgrid(s, t)
            P = ort(S, T_)
            c = np.asarray(farben[i % len(farben)]) * self.r.uniform(0.93, 1.04)
            u = self.r.uniform(0, 2)
            br = np.linalg.norm(P[0, -1] - P[0, 0])
            la = np.linalg.norm(P2 - P1)
            vv = np.clip(T_ * min(1, la / self.bild.hoehe(streifen)), 0, 1)
            self.gitter(P[:, ::-1], u + (S - s[0]) * bahnen * br, vv, streifen, c)
            n = einheit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
            n = np.where(n[..., 2:] < 0, -n, n)
            self.gitter(P - n * 0.003, u + (S - s[0]) * bahnen * br, vv, streifen, c * 0.62, normal=-n)
            # Saum vorne (Lappen)
            v = P[-1]
            un = v - V3([0, 0, 1.0]) * (V3([0.55, 1.0, 0.55]) if zacken else np.ones(3))[:, None] * saum * self.r.uniform(0.9, 1.1)
            aus = einheit((P3 - P0) * V3([1, 1, 0]))
            Q = np.stack([v, un + aus * 0.004])
            for f, nn in ((1.0, aus), (0.7, -aus)):
                self.gitter(Q + nn * 0.001, u + (S[:2] - s[0]) * bahnen * br, V3([[0.6], [0.3]]), streifen, c * f * 0.95, normal=nn)

    # ---------- Fels ----------
    def felswand(self, ort, ns, nt, laenge, hoch, streifen='fels', farbe=1.0, rauh=0.05, eckig=0.6, saat=5, weg=None, unruhe=0.32, zelle=0.17, gruen=None):
        """Freie Felsfläche: ort(s, t) → Punkte (…, 3), s, t 0 … 1. Verschiebt die Punkte mit grobem, kantigem Rauschen.
        eckig 0 … 1: wie hart die Flächen gegeneinander stehen. weg(Mitten) → True lässt Flächen weg (Stollen)."""
        S, T_ = np.meshgrid(np.linspace(0, 1, ns + 1), np.linspace(0, 1, nt + 1))
        r = np.random.default_rng(saat)
        S = S + np.where((S > 0) & (S < 1), r.uniform(-unruhe, unruhe, S.shape) / ns, 0)
        T_ = T_ + np.where((T_ > 0) & (T_ < 1), r.uniform(-unruhe, unruhe, S.shape) / nt, 0)
        P = ort(S, T_)
        # nur nach außen/innen versetzen, damit sich das Netz nicht überschlägt
        n0 = einheit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        P = P + n0 * bruch(P, saat, zelle)[..., None] * rauh + kantig(P, saat) * rauh * 0.2
        hs = self.bild.hoehe(streifen)
        # in Dreiecke zerlegen, jede Fläche eigene Normale (gemischt mit der glatten)
        n = einheit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        ix = np.arange(S.size).reshape(S.shape)
        a, b, c, d = ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]
        k = r.random(a.shape) < 0.5
        T3 = np.concatenate([np.where(k[..., None], np.stack([a, b, c], -1), np.stack([a, b, d], -1)).reshape(-1, 3), np.where(k[..., None], np.stack([a, c, d], -1), np.stack([b, c, d], -1)).reshape(-1, 3)])
        if weg is not None:
            T3 = T3[~weg(P.reshape(-1, 3)[T3].mean(1))]
        Q, N = P.reshape(-1, 3)[T3], n.reshape(-1, 3)[T3]
        g = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
        g = einheit(g) * np.where((g * N.sum(1)).sum(1) < 0, -1, 1)[:, None]
        N = einheit(N * (1 - eckig) + g[:, None] * eckig)
        # Bild aus der Lage im Raum (je Fläche die passende Richtung): nichts zieht sich in die Länge
        ax, ay, az = np.abs(g).T
        flach = az > 0.72
        UU = np.where((flach | (ay >= ax))[:, None], Q[..., 0], Q[..., 1] + 0.5) * np.where(flach | (ay >= ax), 1, 1)[:, None] + saat * 0.37 % 2
        VV = (np.where(flach[:, None], Q[..., 1], Q[..., 2]) + 9 + saat * 0.13 % 2) / hs
        VV = VV - np.floor(VV.min(1) + 1e-6)[:, None]
        zu = VV.max(1) > 1.0
        VV = np.where(zu[:, None], VV - (VV.max(1) - 1.0)[:, None], VV)
        c = np.asarray(farbe(Q) if callable(farbe) else farbe, float)
        c = c[:, :, None] if c.ndim == 2 and c.shape == Q.shape[:2] else c
        C = np.broadcast_to(c, Q.shape) if c.ndim else np.full(Q.shape, float(c))
        C = np.clip(C * (0.93 + 0.12 * r.random(len(Q)))[:, None, None], 0, 1)
        if gruen is not None:      # bewachsen, wo es oben flach genug ist: gruen = Höhe, ab der Gras wächst
            k = np.clip((np.abs(N[..., 2]) - 0.62) * 5, 0, 1) * np.clip((Q[..., 2] - gruen) * 8, 0, 1) * r.uniform(0.7, 1.0, len(Q))[:, None]
            C = C * (1 - k[..., None]) + V3([0.50, 0.62, 0.27]) * r.uniform(0.8, 1.1, len(Q))[:, None, None] * k[..., None]
        F = np.arange(len(Q) * 3).reshape(-1, 3) + self.n
        self._dazu(Q.reshape(-1, 3), N.reshape(-1, 3), np.stack(self.bild.uv(streifen, UU.ravel(), VV.ravel()), -1), C.reshape(-1, 3), F)
        return P

    def brocken(self, x, y, z, r, streifen='fels', farbe=1.0, mass=(1, 1, 0.75), saat=None, eckig=0.8, seiten=7, ringe=4):
        """Kantiger Felsbrocken."""
        s = int(self.r.integers(0, 1e6)) if saat is None else saat
        rr = np.random.default_rng(s)
        rich = einheit(rr.normal(0, 1, (9, 3)))
        ab = rr.uniform(0.62, 0.95, 9)

        def ort(S, T_):
            w, l = (T_ - 0.5) * np.pi, S * 2 * np.pi
            D = np.stack([np.cos(w) * np.cos(l), np.cos(w) * np.sin(l), np.sin(w)], -1)
            k = np.min(np.where(D @ rich.T > 0.05, ab / np.maximum(D @ rich.T, 0.05), 9), -1)
            return V3([x, y, z]) + D * np.minimum(k, 1.0)[..., None] * r * V3(mass)
        self.felswand(ort, seiten, ringe, r * 5, r * 3, streifen, farbe, r * 0.05, eckig, s, zelle=r)

    def steinblock(self, x, y, z, a, b, h, winkel=0.0, farbe=1.0):
        """Zugehauener Werkstein mit leicht unregelmäßigen Ecken."""
        with self.an(x, y, z, winkel):
            j = lambda: self.r.uniform(-0.006, 0.006)  # noqa: E731
            E = V3([[(sx * a / 2 + j(), sy * b / 2 + j(), zz + j() * (zz > 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for zz in (0.0, h)])
            f = 0.007
            u = self.r.uniform(0, 2)
            hs = self.bild.hoehe('werkstein')
            c = np.asarray(farbe) * self.r.uniform(0.88, 1.06)
            mi = E.mean((0, 1))
            for i in range(4):
                p, q = E[:, i], E[:, (i + 1) % 4]
                self.tafel(p[0], q[0], q[1] - [0, 0, f], p[1] - [0, 0, f], 'werkstein', (u + i * .3, u + i * .3 + np.linalg.norm(q[0] - p[0])), (0.02, 0.02 + 0.96 * min(1, h / hs)), c)
                pi, qi = p[1] + einheit((mi - p[1]) * V3([1, 1, 0])) * f * 1.4, q[1] + einheit((mi - q[1]) * V3([1, 1, 0])) * f * 1.4
                self.tafel(p[1] - [0, 0, f], q[1] - [0, 0, f], qi, pi, 'werkstein', (u, u + .2), (0.8, 0.88), np.minimum(c * 1.15, 1))
            I = V3([p + einheit((mi - p) * V3([1, 1, 0])) * f * 1.4 for p in E[1]])
            self.tafel(I[0], I[1], I[2], I[3], 'werkstein', (u, u + a), (0.02, 0.02 + 0.96 * min(1, b / hs)), np.minimum(c * 1.06, 1))

    def umriss(self, punkte, dick, streifen='bretter', farbe=1.0, rand=0.7):
        """Ausgesägtes Brett: Umriss in x/z (gegen den Uhrzeigersinn von vorne gesehen), Vorderseite −y."""
        import bpy  # noqa: F401
        from mathutils.geometry import tessellate_polygon
        q = V3(punkte, float)
        T = V3(tessellate_polygon([[(x, z, 0) for x, z in q]]))
        n = len(q)
        hs = self.bild.hoehe(streifen)
        v = np.clip((q[:, 1] - q[:, 1].min()) / hs * 0.9 + 0.03, 0, 0.97)
        for s in (-1, 1):
            P = np.c_[q[:, 0], np.full(n, s * dick / 2), q[:, 1]]
            U = np.stack(self.bild.uv(streifen, q[:, 0] + 1, v), -1)
            self._dazu(P, np.broadcast_to(V3([0, s, 0.0]), P.shape).copy(), U, np.broadcast_to(np.asarray(farbe, float) * np.ones(3), P.shape), T + self.n)
        a, b = q, np.roll(q, -1, 0)
        d = b - a
        N = einheit(np.c_[d[:, 1], d[:, 0] * 0, -d[:, 0]])
        K = np.stack([np.stack([np.c_[a[:, 0], np.full(n, -dick / 2), a[:, 1]], np.c_[b[:, 0], np.full(n, -dick / 2), b[:, 1]]], 1), np.stack([np.c_[a[:, 0], np.full(n, dick / 2), a[:, 1]], np.c_[b[:, 0], np.full(n, dick / 2), b[:, 1]]], 1)], 1)
        self.viele(K, V3([[[0, 0.03], [0, 0.03]]] * n), V3([[[0.1, 0.1], [0.2, 0.2]]] * n), streifen, np.asarray(farbe, float) * rand, N=N[:, None, None])

    def wimpelmast(self, x, y, z0, z1, r=0.011):
        """Schlanker Mast; an seiner Spitze hängt im Spiel die Fahne in Besitzerfarbe."""
        self.rohr([(x, y, z0), (x, y, z1)], (r, r * 0.75), 'balken', 6, 2, 1.3, v=(0.1, 0.6))
        self.kugel((x, y, z1 + r * 0.8), r * 1.5, 'glatt', ton('#b9924a'), 6, 4)
        self.fahne = self.ort(x, y, z1)


def metallton(farbe, oben, licht, glanz=1.0):
    """Gemalter Glanz: oben = Normale nach oben (−1 … 1), licht = wie sehr die Stelle zur hellen Seite zeigt."""
    c = np.asarray(farbe, float)
    k = 0.50 + 0.36 * np.clip(oben, 0, 1) - 0.24 * np.clip(-oben, 0, 1) - 0.24 * np.exp(-((oben + 0.05) / 0.25) ** 2) * (1 - np.clip(licht, 0, 1)) - 0.12 * np.clip(-licht, 0, 1)
    hell = np.clip((licht - 0.66) / 0.34, 0, 1) ** 2.6 * 0.70 * glanz
    k, hell = np.broadcast_arrays(k, hell)
    return np.clip(c * (k[..., None] * 1.35) * (1 - hell[..., None]) + (c * 0.75 + 0.42) * hell[..., None], 0, 1)


def bruch(P, saat, zelle=0.17):
    """Bruchflächen: der Raum zerfällt in Blöcke, jeder steht verschieden weit vor und liegt leicht schräg (…), etwa −1 … 1."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(saat + 11)
    aus = np.zeros(P.shape[:-1])
    for z, g in ((zelle, 1.0), (zelle * 0.45, 0.22)):
        a, b = P.reshape(-1, 3).min(0) - z, P.reshape(-1, 3).max(0) + z
        n = int(np.clip(np.prod((b - a) / z), 8, 6000))
        q = r.uniform(a, b, (n, 3))
        m = V3([1, 1, 1.35])                       # flach liegende Bänke
        i = cKDTree(q * m).query(P.reshape(-1, 3) * m)[1]
        kipp = einheit(r.normal(0, 1, (n, 3))) * 0.6 / z
        w = r.uniform(-1, 1, n)[i] + ((P.reshape(-1, 3) - q[i]) * kipp[i]).sum(1)
        aus += w.reshape(aus.shape) * g
    return aus


def kantig(P, saat):
    """Räumliches Rauschen in Stufen: gerichtete Verschiebung (…, 3), Größe etwa −1 … 1."""
    r = np.random.default_rng(saat + 77)
    aus = np.zeros(P.shape)
    for f, g in ((2.3, 1.0), (4.9, 0.55), (10.0, 0.30)):
        for _ in range(4):
            d = einheit(r.normal(0, 1, 3)) * f * 2.2
            w = np.sin(P @ d + r.uniform(0, 6.28))
            w = np.sign(w) * np.abs(w) ** 0.45      # Stufen statt Wellen
            aus += w[..., None] * einheit(r.normal(0, 1, 3) * V3([1, 1, 0.5])) * g * 0.45
    return aus
