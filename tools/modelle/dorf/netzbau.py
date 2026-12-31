"""Leichte Modelle des Dorfs aus Flächenstücken, die alle auf dem gemeinsamen Oberflächenbild (streifen.py) liegen.

Achsen beim Bauen: oben = +z, Vorderseite = −y (wie überall in der Werkbank). Maß: 1 = 1 Feld im Spiel (ein Mensch ist 0,5 hoch).
Schatten in Ecken steckt als Farbe je Punkt im Netz (verschatten), Schmutz und Alterung ebenso.
"""
import json
import os
import struct
import sys
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from dorf import streifen as dorfbild  # noqa: E402
from dorf.streifen import LANG  # noqa: E402


def einheit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def dreh_z(P, grad, um=(0, 0)):
    a = np.radians(grad)
    c, s = np.cos(a), np.sin(a)
    P = np.asarray(P, float).copy()
    x, y = P[..., 0] - um[0], P[..., 1] - um[1]
    P[..., 0], P[..., 1] = x * c - y * s + um[0], x * s + y * c + um[1]
    return P


def kurve(punkte, n):
    from scipy.interpolate import CubicSpline
    P = np.asarray(punkte, float)
    if len(P) == 2:
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return CubicSpline(d, P)(np.linspace(0, d[-1], n))


class Bau:
    bild = dorfbild       # welches Oberflächenbild gilt (uv, hoehe); die Gebäude der Siedler nehmen bauten/oberflaechen.py

    def __init__(self, saat=1):
        self.P, self.N, self.U, self.C, self.F = [], [], [], [], []
        self.n = 0
        self.r = np.random.default_rng(saat)
        self.lage = None      # Funktion Punkte → Punkte (z. B. ein Boot drehen und hinstellen)

    # ---- Grundstück: Gitterfläche ----
    def gitter(self, P, u, v, streifen, farbe=1.0, um=False, umgekehrt=False, normal=None):
        """P (m, n, 3); u, v (m, n) im Streifen; farbe: Zahl, (3,) oder (m, n[, 3]). um=True: n-Richtung ist geschlossen (nur für die Normalen)."""
        P = np.asarray(P, float)
        m, n = P.shape[:2]
        if normal is None:
            du = np.empty_like(P)
            if um:
                Q = P[:, :-1]
                du[:, :-1] = np.roll(Q, -1, 1) - np.roll(Q, 1, 1)
                du[:, -1] = du[:, 0]
            else:
                du = np.gradient(P, axis=1)
            dv = np.gradient(P, axis=0)
            N = np.cross(du, dv)
            leer = np.linalg.norm(N, axis=-1) < 1e-12
            N = einheit(N)
            if leer.any():      # Spitze (alle Punkte gleich): Normale der Nachbarreihe
                for i in np.unique(np.nonzero(leer)[0]):
                    j = i + 1 if i == 0 else i - 1
                    N[i] = N[j]
            if umgekehrt:
                N = -N
        else:
            N = np.broadcast_to(einheit(normal), P.shape).copy()
        U = np.stack(self.bild.uv(streifen, np.broadcast_to(u, (m, n)), np.broadcast_to(v, (m, n))), -1)
        c = np.asarray(farbe, float)
        if c.ndim == 2:
            c = c[..., None]
        C = np.broadcast_to(c, (m, n, 3))
        ix = np.arange(m * n).reshape(m, n) + self.n
        a, b, cc, d = ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]
        F = np.concatenate([np.stack([a, b, cc], -1).reshape(-1, 3), np.stack([a, cc, d], -1).reshape(-1, 3)])
        if umgekehrt:
            F = F[:, ::-1]
        # leere Dreiecke (Spitzen) weglassen
        Q = P.reshape(-1, 3)
        k = F - self.n
        fl = np.linalg.norm(np.cross(Q[k[:, 1]] - Q[k[:, 0]], Q[k[:, 2]] - Q[k[:, 0]]), axis=1)
        self._dazu(Q, N.reshape(-1, 3), U.reshape(-1, 2), C.reshape(-1, 3), F[fl > 1e-9])

    def _dazu(self, P, N, U, C, F):
        # Umlaufsinn passend zur Normale (das Spiel dreht sonst bei doppelseitigen Flächen das Licht um)
        k = F - self.n
        if len(k):
            g = np.cross(P[k[:, 1]] - P[k[:, 0]], P[k[:, 2]] - P[k[:, 0]])
            falsch = (g * N[k].sum(1)).sum(1) < 0
            F = np.where(falsch[:, None], F[:, ::-1], F)
        if self.lage:
            P, N = self.lage(P, N)
        self.P.append(P); self.N.append(N); self.U.append(U); self.C.append(C); self.F.append(F)
        self.n += len(P)

    # ---- Stangen, Pfosten, Seile ----
    def rohr(self, punkte, r, streifen='stamm', seiten=7, teile=None, farbe=1.0, v=(0.02, 0.98), um_u=None, deckel=True, unruhe=0.0, naht=None, laenge_u=1.0):
        """Rundholz oder Seil entlang einer Kurve. Bild: u läuft längs, v rundherum hin und zurück (keine sichtbare Naht).
        naht = Winkel (Grad), an dem v beginnt; bei 'schnitz' läuft v einmal ganz herum."""
        n = teile + 1 if teile else max(2, len(punkte))
        K = kurve(punkte, n)
        rr = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, np.size(r)), np.atleast_1d(r)) if np.size(r) > 1 else np.full(n, float(np.ravel(r)[0]))
        t = einheit(np.gradient(K, axis=0))
        hilf = np.array([0, 1.0, 0]) if abs(t[:, 1]).mean() < 0.8 else np.array([1.0, 0, 0])
        q = einheit(np.cross(t, hilf))
        o = np.cross(t, q)
        w = np.linspace(0, 2 * np.pi, seiten + 1) + np.radians(naht or 0)
        if unruhe:
            g = 1 + self.r.normal(0, unruhe, (n, seiten))
            g = np.c_[g, g[:, :1]]
        else:
            g = np.ones((n, seiten + 1))
        P = K[:, None] + (rr[:, None] * g)[..., None] * (q[:, None] * np.cos(w)[None, :, None] + o[:, None] * np.sin(w)[None, :, None])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))] * laenge_u + (self.r.uniform(0, LANG) if um_u is None else um_u)
        x = np.linspace(0, 1, seiten + 1)
        vv = x if streifen in ('schnitz',) else 1 - np.abs(2 * x - 1)
        vv = v[0] + (v[1] - v[0]) * vv
        self.gitter(P, s[:, None], vv[None], streifen, farbe, um=True)
        if deckel:
            for e, nr in ((0, -t[0]), (-1, t[-1])):
                m = K[e]
                D = np.stack([np.broadcast_to(m, (seiten + 1, 3)), P[e]])
                self.gitter(D, np.stack([np.full(seiten + 1, 0.7), 0.7 + 0.04 * np.cos(w)]), np.stack([np.full(seiten + 1, 0.5), 0.5 + 0.3 * np.sin(w)]), 'stamm', np.asarray(farbe) * 1.12, normal=nr)

    def wicklung(self, a, b, r, seiten=8, farbe=1.0):
        """Seilwicklung um eine Stange zwischen a und b (die Seile laufen rundherum)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        t = einheit(b - a)
        q = einheit(np.cross(t, [0, 1.0, 0] if abs(t[1]) < 0.8 else [1.0, 0, 0]))
        o = np.cross(t, q)
        w = np.linspace(0, 2 * np.pi, seiten + 1)
        ring = q[None] * np.cos(w)[:, None] + o[None] * np.sin(w)[:, None]
        l = np.linalg.norm(b - a)
        P = np.stack([a + ring * r * 0.85, a + t * l * 0.12 + ring * r * 1.08, b - t * l * 0.12 + ring * r * 1.08, b + ring * r * 0.85])
        v = np.array([0.0, 0.08, 0.92, 1.0]) * min(1, l / self.bild.hoehe('seil'))
        self.gitter(P, (w * r)[None] + self.r.uniform(0, 2), v[:, None], 'seil', farbe, um=True)

    # ---- Drehkörper: Krüge, Körbe, runde Steine ----
    def dreh(self, mitte, profil, streifen, seiten=12, farbe=1.0, v=None, oval=1.0, unruhe=0.0, winkel=0.0, u_teile=None):
        """profil: Liste (Halbmesser, Höhe) von unten nach oben."""
        p = np.asarray(profil, float)
        w = np.linspace(0, 2 * np.pi, seiten + 1) + np.radians(winkel)
        g = np.ones((len(p), seiten + 1))
        if unruhe:
            g = 1 + self.r.normal(0, unruhe, (len(p), seiten + 1))
            g[:, -1] = g[:, 0]
        P = np.stack([p[:, :1] * np.cos(w)[None] * g, p[:, :1] * np.sin(w)[None] * oval * g, np.broadcast_to(p[:, 1:], (len(p), seiten + 1)) * (g if unruhe else 1)], -1) + np.asarray(mitte, float)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        if v is None:
            v = np.clip(l / self.bild.hoehe(streifen), 0, 1)
        else:
            v = np.interp(l / l[-1], np.linspace(0, 1, len(v)), v)
        um = 2 * np.pi * p[:, 0].max()
        if u_teile:      # Muster soll rundherum aufgehen: Umfang auf Vielfaches der Musterbreite bringen
            um = max(1, round(um / u_teile)) * u_teile
        self.gitter(P, (np.linspace(0, 1, seiten + 1) * um)[None] + self.r.integers(0, 8) * 0.25, v[:, None], streifen, farbe, um=True)

    # ---- Kästen: Bohlen, Balken, Bretter ----
    def brett(self, a, b, breit, dick, hoch=(0, 0, 1), streifen='bohlen', farbe=1.0, v=None, u0=None):
        """Brett von a nach b (Mitte der Oberseite läuft auf der Linie); hoch = Richtung der Dicke."""
        a, b, h = np.asarray(a, float), np.asarray(b, float), einheit(hoch)
        t = einheit(b - a)
        s = einheit(np.cross(h, t))
        h = np.cross(t, s)
        l = np.linalg.norm(b - a)
        if v is None:
            i = self.r.integers(0, 4) if streifen == 'bohlen' else 0
            v = (0.25 * i + 0.012, 0.25 * i + 0.238) if streifen == 'bohlen' else (0.02, 0.98)
        u = self.r.uniform(0, LANG) if u0 is None else u0
        hb = breit / 2
        ecken = lambda x, y: np.stack([a + s * x + h * y, b + s * x + h * y])  # noqa: E731
        def flaeche(p0, p1, v0, v1, nn):
            self.gitter(np.stack([p0, p1]), np.array([[u, u + l], [u, u + l]]), np.array([[v0] * 2, [v1] * 2]), streifen, farbe, normal=nn)
        flaeche(ecken(hb, 0), ecken(-hb, 0), v[0], v[1], h)
        flaeche(ecken(-hb, -dick), ecken(hb, -dick), v[0], v[1], -h)
        flaeche(ecken(hb, -dick), ecken(hb, 0), v[0], v[0] + 0.3 * (v[1] - v[0]), s)
        flaeche(ecken(-hb, 0), ecken(-hb, -dick), v[1] - 0.3 * (v[1] - v[0]), v[1], -s)
        for e, nn in ((a, -t), (b, t)):
            Q = np.stack([np.stack([e + s * hb, e + s * hb - h * dick]), np.stack([e - s * hb, e - s * hb - h * dick])])
            self.gitter(Q, np.array([[0.1, 0.1 + dick]] * 2), np.array([[v[0]] * 2, [v[1]] * 2]), streifen, np.asarray(farbe) * 0.85, normal=nn)

    def tafel(self, a, b, c, d, streifen, u, v, farbe=1.0, teile=(1, 1), woelb=0.0):
        """Vierecktafel a→b unten, d→c oben. u, v = (von, bis)."""
        a, b, c, d = (np.asarray(x, float) for x in (a, b, c, d))
        m, n = teile[1] + 1, teile[0] + 1
        s, t = np.linspace(0, 1, n)[None, :, None], np.linspace(0, 1, m)[:, None, None]
        P = (a * (1 - s) + b * s) * (1 - t) + (d * (1 - s) + c * s) * t
        nr = einheit(np.cross(b - a, d - a))
        if woelb:
            P = P + nr * (woelb * np.sin(np.pi * s) * np.sin(np.pi * t))
        self.gitter(P, u[0] + (u[1] - u[0]) * np.linspace(0, 1, n)[None], v[0] + (v[1] - v[0]) * np.linspace(0, 1, m)[:, None], streifen, farbe)

    # ---- Dachlagen aus Stroh ----
    def dachlagen(self, flaeche, lagen, spalten, dicke=0.03, fein=1.35, breite=None, farbe=(1, 1, 1), um=False, franse=0.35, spitz=0.10, alt=0.25, t0=0.0, t1=1.0, ueber=0.35, wirr=0.02, unten_dick=1.6, moos=0.0):
        """flaeche(s, t) → Punkte (…, 3): s läuft am First/Rand entlang (0…1), t vom First (0) zur Traufe (1).
        Jede Lage liegt auf der unteren, ihre Halmspitzen stehen ab (Fransen sind ausgeschnitten)."""
        s = np.linspace(0, 1, spalten + 1)
        for k in range(lagen)[::-1]:
            o = t0 + (t1 - t0) * k / lagen
            un = t0 + (t1 - t0) * (k + 1) / lagen
            h = un - o
            tt = np.array([max(t0, o - h * ueber), o + h * 0.04, (o + un) / 2, un + h * 0.02, un + h * spitz]) if k or True else None
            dk = dicke * (unten_dick if k == lagen - 1 else 1.0)
            ab = np.array([0.0015, 0.30, 0.72, 1.0, 0.92]) * dk
            z = self.r.normal(0, 1, spalten + 1)
            z[1:-1] = (z[:-2] + 2 * z[1:-1] + z[2:]) / 4
            if um:
                z[-1] = z[0]
            S = np.broadcast_to(s, (5, spalten + 1))
            Tt = tt[:, None] + (z * wirr)[None] * np.array([0, 0, 0.4, 1, 1])[:, None]
            P = flaeche(S, Tt)
            e = 1e-3
            du, dv = flaeche(np.clip(S + e, 0, 1), Tt) - flaeche(np.clip(S - e, 0, 1), Tt), flaeche(S, Tt + e) - flaeche(S, Tt - e)
            if um:
                du = flaeche((S + e) % 1.0, Tt) - flaeche((S - e) % 1.0, Tt)
            N = einheit(np.cross(dv, du))
            N = np.where(N[..., 2:] < 0, -N, N)
            P = P + N * ab[:, None, None] * (1 + 0.25 * z[None, :, None] * np.array([0, 0.3, 1, 1, 1])[:, None, None])
            # Bild: Breite in Feldern an der Unterkante dieser Lage
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[3], axis=0), axis=1))]
            wd = l[-1] * fein
            if um:
                wd = max(1, round(wd / LANG)) * LANG
            u = l / l[-1] * wd + self.r.uniform(0, LANG)
            tief = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))]
            v = (tief[-1] - tief) * fein / self.bild.hoehe('dach')
            v = np.clip(v + 0.005, 0, 1)
            fl = 0.93 + self.r.normal(0, 0.055, spalten + 1) + 0.05 * np.sin(np.linspace(0, 2 * np.pi, spalten + 1) * self.r.integers(1, 4) + self.r.uniform(0, 6))
            if um:
                fl[-1] = fl[0]
            grau = np.clip(self.r.normal(alt * (1 - 0.45 * k / max(1, lagen - 1)), 0.10, spalten + 1), 0, 0.8)
            if um:
                grau[-1] = grau[0]
            c = np.asarray(farbe)[None] * (1 - grau[:, None]) + np.array([0.70, 0.74, 0.72])[None] * grau[:, None]
            if moos:     # Moos und Nässe: fleckig, unten mehr
                w = np.linspace(0, 2 * np.pi, spalten + 1)
                f = np.clip(np.sin(w * self.r.integers(1, 4) + self.r.uniform(0, 6)) * 0.7 + np.sin(w * self.r.integers(3, 7) + self.r.uniform(0, 6)) * 0.5, 0, 1) * moos * (0.45 + 0.55 * (k + 1) / lagen)
                c = c * (1 - f[:, None]) + c * np.array([0.62, 0.86, 0.42])[None] * f[:, None]
            c = c[None] * fl[None, :, None] * np.array([0.62, 0.70, 0.95, 1.0, 1.0])[:, None, None]
            self.gitter(P, u[None], v[:, None], 'dach', c, umgekehrt=self._innen(P, N))

    @staticmethod
    def _innen(P, N):
        n = np.cross(P[2, 1:] - P[2, :-1], P[3, :-1] - P[2, :-1])
        return (n * N[2, :-1]).sum() < 0

    def dach_unten(self, flaeche, spalten, t=(0.55, 1.0), tief=0.045, farbe=0.42, fein=1.2, laenge=1.0):
        """Unterseite des Dachs (von schräg unten sichtbar)."""
        s = np.linspace(0, 1, spalten + 1)
        tt = np.linspace(t[0], t[1], 3)
        P = flaeche(np.broadcast_to(s, (3, spalten + 1)), np.broadcast_to(tt[:, None], (3, spalten + 1)))
        P = P - np.array([0, 0, tief])
        l = np.linalg.norm(np.diff(P[-1], axis=0), axis=1).sum()
        n = np.cross(P[1, 1:] - P[1, :-1], P[2, :-1] - P[1, :-1]).sum(0)
        self.gitter(P, (s * l * fein)[None], np.array([0.85, 0.6, 0.3])[:, None], 'dach', farbe, umgekehrt=n[2] > 0)

    def halme(self, punkte, richtung, n, lang=0.1, breit=0.035, farbe=1.0, streu=0.35):
        """Einzelne abstehende Büschel (kleine Fransenblätter) entlang einer Linie."""
        K = kurve(punkte, max(2, n))
        R = np.asarray(richtung, float)
        for i, p in enumerate(K):
            ri = R[i % len(R)] if R.ndim == 2 else R
            d = einheit(ri + self.r.normal(0, streu, 3))
            q = einheit(np.cross(d, self.r.normal(0, 1, 3)))
            l, b = lang * self.r.uniform(0.7, 1.25), breit * self.r.uniform(0.7, 1.3)
            P = np.stack([np.stack([p - q * b * 0.5, p + q * b * 0.5]), np.stack([p + d * l - q * b * 0.7, p + d * l + q * b * 0.7])])
            u = self.r.uniform(0, LANG)
            self.gitter(P, np.array([[u, u + b * 1.6]] * 2), np.array([[0.22] * 2, [0.005] * 2]), 'dach', np.asarray(farbe) * self.r.uniform(0.8, 1.1))

    # ---- Fertig ----
    def felder(self):
        return (np.concatenate(self.P), np.concatenate(self.N), np.concatenate(self.U), np.concatenate(self.C), np.concatenate(self.F))


def verschatten(P, N, F, boden=0.0, strahlen=56, weit=0.55, staerke=0.8, saat=3, doppelt=None):
    """Wie viel Himmel sieht jeder Punkt? (1 = frei, 0 = in der Ecke) – gerechnet mit Strahlen gegen das eigene Modell und den Boden."""
    import bpy  # noqa: F401  (macht mathutils verfügbar)
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    baum = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(map(int, f)) for f in F])
    # gleiche Punkte (Nähte) nur einmal rechnen
    s = np.round(np.c_[P, N * 0.2], 4)
    _, ein, zur = np.unique(s, axis=0, return_index=True, return_inverse=True)
    zur = np.ravel(zur)
    r = np.random.default_rng(saat)
    i = np.arange(strahlen) + 0.5
    ph, zz = np.pi * (1 + 5 ** 0.5) * i, np.sqrt(1 - i / strahlen)        # Kosinus-verteilt
    rr = np.sqrt(1 - zz ** 2)
    loc = np.stack([rr * np.cos(ph), rr * np.sin(ph), zz], 1)
    aus = np.empty(len(ein))
    for a, k in enumerate(ein):
        n = einheit(N[k])
        q = einheit(np.cross(n, [0.31, 0.82, 0.48] + r.normal(0, 0.1, 3)))
        D = loc @ np.stack([q, np.cross(n, q), n])
        p = P[k] + n * 0.012
        zu = 0.0
        vp = Vector(p)
        for d in D:
            t = 1e9
            h = baum.ray_cast(vp, Vector(d), weit)
            if h[0] is not None:
                t = h[3]
            if boden is not None and d[2] < -1e-4:
                t = min(t, max(0.0, (boden - p[2]) / d[2]))
            if t < weit:
                zu += (1 - t / weit) ** 0.5
        aus[a] = zu / strahlen
    return 1 - staerke * aus[zur]


def glb(pfad, teile, bilder, name='dorf', zusatz=None, deckend=False, sparsam=False):
    """Alle Teile als eigene Knoten in EINE Datei, ein gemeinsames Material. teile: {Name: (P, N, U, C, F)} (z oben).
    bilder=None: nur die Form (die Bilder kommen aus einer gemeinsamen zweiten Datei); deckend: einseitig, ohne ausgeschnittene Ränder.
    sparsam = Bildlage auf ganze Bildpunkte und Schatten auf 32 Stufen gerundet: lässt sich viel kleiner packen (Nest)."""
    j = dict(asset=dict(version='2.0', generator='Neue Ufer – Werkbank'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], images=[], textures=[],
             samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=33071)], buffers=[])
    st = []

    def sicht(d, ziel=None):
        v = dict(buffer=0, byteLength=len(d))
        if ziel:
            v['target'] = ziel
        j['bufferViews'].append(v); st.append(d)
        return len(st) - 1

    def zug(a, art, typ, norm=False, grenzen=False, ziel=34962):
        c = {'<f4': 5126, '<u2': 5123, '<u4': 5125, '|u1': 5121, '|i1': 5120}[a.dtype.str]
        d = dict(bufferView=sicht(a.tobytes(), ziel), componentType=c, count=len(a) if art != 'SCALAR' else a.size, type=art)
        if norm:
            d['normalized'] = True
        if grenzen:
            d['min'], d['max'] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        j['accessors'].append(d)
        return len(j['accessors']) - 1
    m = dict(name=name, pbrMetallicRoughness=dict(metallicFactor=0.0, roughnessFactor=1.0))
    if not deckend:
        m.update(doubleSided=True, alphaMode='MASK', alphaCutoff=0.45)
    if bilder:
        for i, k in enumerate(('farbe', 'normal', 'orm')):
            with open(bilder[k], 'rb') as f:
                j['images'].append(dict(bufferView=sicht(f.read()), mimeType='image/webp', name=f'{name}-{k}'))
            j['textures'].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=i))))
        j['extensionsUsed'] = ['EXT_texture_webp']; j['extensionsRequired'] = ['EXT_texture_webp']
        m['pbrMetallicRoughness'].update(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2), metallicFactor=1.0 if deckend else 0.0)
        m.update(normalTexture=dict(index=1), occlusionTexture=dict(index=2, strength=0.8))
    else:
        for k in ('images', 'textures', 'samplers'):
            del j[k]
        j['extensionsUsed'], j['extensionsRequired'] = [], []
    j['materials'] = [m]
    um = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)  # noqa: E731
    for nm, (P, N, U, C, F) in teile.items():
        U = np.stack([U[:, 0], 1 - U[:, 1]], 1)
        if sparsam:
            U, C = np.round(U * (1024, 2048)) / (1024, 2048), np.round(np.clip(C, 0, 1) * 255 / 8) * 8 / 255
        n8 = np.c_[np.round(np.clip(um(N), -1, 1) * 127), np.zeros(len(N))].astype('|i1')
        c8 = np.c_[np.round(np.clip(C, 0, 1) * 255), np.full(len(C), 255)].astype('|u1')
        idx = F.astype('<u2' if len(P) < 65536 else '<u4').ravel()
        # Normalen mit 3 × Byte, auf 4 Byte aufgefüllt
        an = dict(bufferView=sicht(n8.tobytes(), 34962), componentType=5120, normalized=True, count=len(P), type='VEC3')
        j['bufferViews'][-1]['byteStride'] = 4
        at = dict(POSITION=zug(um(P).astype('<f4'), 'VEC3', 'pos', grenzen=True), TEXCOORD_0=zug(U.astype('<f4'), 'VEC2', 'uv'), COLOR_0=zug(c8, 'VEC4', 'farbe', norm=True))
        j['accessors'].append(an); at['NORMAL'] = len(j['accessors']) - 1
        j['meshes'].append(dict(name=nm, primitives=[dict(attributes=at, indices=zug(idx, 'SCALAR', 'i', ziel=34963), material=0)]))
        j['nodes'].append(dict(name=nm, mesh=len(j['meshes']) - 1))
        j['scenes'][0]['nodes'].append(len(j['nodes']) - 1)
    j['extensionsUsed'].append('KHR_mesh_quantization'); j['extensionsRequired'].append('KHR_mesh_quantization')
    aus = bytearray()
    for v, d in zip(j['bufferViews'], st):
        while len(aus) % 4:
            aus.append(0)
        v['byteOffset'] = len(aus)
        aus += d
    while len(aus) % 4:
        aus.append(0)
    j['buffers'] = [dict(byteLength=len(aus))]
    t = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode()
    t += b' ' * (-len(t) % 4)
    with open(pfad, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(t) + 8 + len(aus)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(aus), b'BIN\0') + aus)
