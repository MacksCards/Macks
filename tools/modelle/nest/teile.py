"""Bausteine des Piratennests: verzogene Planken, Schiffsrümpfe Planke für Planke, Schindeldächer, Segeltuch, Fässer, Kisten, Kanonen.

Baut auf dorf/netzbau.py auf (Achsen: oben = +z, Vorderseite = −y, 1 = 1 Feld, Mensch 0,5 hoch), nutzt aber das eigene
Oberflächenbild des Nests (streifen.py).
"""
import numpy as np
from dorf.netzbau import Bau, kurve, einheit
from . import streifen
from .streifen import REST, LANG

EISEN = lambda b: b.r.uniform(0.05, 0.6)      # noqa: E731  schwarzes Gusseisen
ROST = lambda b: b.r.uniform(1.05, 1.6)       # noqa: E731


class NestBau(Bau):
    bild = streifen

    # ---- Teile an eine Stelle setzen ----
    def an(self, ort, grad=0.0, kipp=(0.0, 0.0), mass=1.0):
        """with b.an((x, y, z), grad, (um x, um y)): alles darin steht gedreht an dieser Stelle."""
        b = self
        a, kx, ky = np.radians([grad, *kipp])
        Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        Rx = np.array([[1, 0, 0], [0, np.cos(kx), -np.sin(kx)], [0, np.sin(kx), np.cos(kx)]])
        Ry = np.array([[np.cos(ky), 0, np.sin(ky)], [0, 1, 0], [-np.sin(ky), 0, np.cos(ky)]])
        R, t = Rz @ Ry @ Rx, np.asarray(ort, float)

        class An:
            def __enter__(self):
                self.alt = alt = b.lage
                b.lage = lambda P, N: (lambda p, n: alt(p, n) if alt else (p, n))(P * mass @ R.T + t, N @ R.T)

            def __exit__(self, *_):
                b.lage = self.alt
        return An()

    # ---- verzogene Planke ----
    def planke(self, a, c, breit, dick, hoch=(0, 0, 1), streifen='bohlen', farbe=1.0, n=2, krumm=0.0, schief=0.35, spitz=1.0, v=None, u0=None, mitte=None, bruch=(0, 0)):
        """Brett von a nach c mit schief abgesägten Enden, leicht verbogen und verdreht. bruch = abgesplittertes Ende (vorn, hinten)."""
        a, c, h = np.asarray(a, float), np.asarray(c, float), einheit(hoch)
        l = np.linalg.norm(c - a)
        t = (c - a) / l
        s = einheit(np.cross(h, t)); h = np.cross(t, s)
        w = np.linspace(0, 1, n + 1)
        K = a + (c - a) * w[:, None]
        if mitte is not None:
            K = kurve([a, mitte, c], n + 1)
        if krumm:
            K = K + np.sin(np.pi * w)[:, None] * (h * self.r.normal(0, krumm) + s * self.r.normal(0, krumm * 0.6)) * l
        br = breit / 2 * np.linspace(1, spitz, n + 1)
        dr = self.r.normal(0, 0.03) * (w - 0.5)
        S, Hh = s + h * dr[:, None], h - s * dr[:, None]
        e0, e1 = self.r.normal(0, schief * breit, 2) * 0.5
        if n and v is None:
            i = self.r.integers(0, 4)
            v = (0.25 * i + 0.016, 0.25 * i + 0.234) if streifen in ('bohlen', 'planken') else (lambda q: (q, q + min(0.9, breit / self.bild.hoehe(streifen))))(self.r.uniform(0.02, max(0.03, 0.97 - min(0.9, breit / self.bild.hoehe(streifen)))))
        if self.r.random() < 0.5:
            v = (v[1], v[0])
        u = self.r.uniform(0, LANG) if u0 is None else u0
        U = u + w * l
        L, R_ = K - S * br[:, None], K + S * br[:, None]
        z = np.zeros(n + 1); z[0], z[-1] = e0, e1
        b0, b1 = np.zeros((2, 3)), np.zeros((2, 3))
        L, R_ = L + t * z[:, None], R_ - t * z[:, None]
        for q, X in ((bruch[0], 0), (bruch[1], -1)):
            if q:
                L[X] += t * q * (1 if X == 0 else -1) * breit * 0.9
        d = Hh * dick
        o, un = np.stack([R_, L]), np.stack([R_ - d, L - d])
        vv = np.array([v[0], v[1]])[:, None]
        nr = np.broadcast_to(Hh, L.shape)
        self.gitter(o, U[None], vv, streifen, farbe, normal=np.stack([nr, nr]))
        self.gitter(un, U[None], vv, streifen, np.asarray(farbe) * 0.8, normal=-np.stack([nr, nr]))
        dv = (v[1] - v[0]) * min(0.45, dick / breit)
        f = np.asarray(farbe) * 0.9
        self.gitter(np.stack([R_ - d, R_]), U[None], np.array([v[0], v[0] + dv])[:, None], streifen, f, normal=s)
        self.gitter(np.stack([L, L - d]), U[None], np.array([v[1] - dv, v[1]])[:, None], streifen, f, normal=-s)
        for X, nn in ((0, -t), (-1, t)):
            Q = np.stack([np.stack([R_[X], R_[X] - d[X]]), np.stack([L[X], L[X] - d[X]])])
            self.gitter(Q, np.array([[0.1, 0.1 + dick]] * 2), np.array([[v[0]] * 2, [v[1]] * 2]), streifen, f * 0.9, normal=nn)
        del b0, b1

    def wand(self, a, c, z0, oben, breit=0.095, dick=0.022, streifen='bohlen', luecke=0.004, farbe=(0.78, 1.0), innen=True, loch=(), mix=0.0, unten=0.0):
        """Bretterwand mit stehenden Brettern von a nach c (Grundriss); oben = Höhe oder Funktion(Strecke). loch = [(von, bis, z0, z1)] Tür/Fenster.
        Außen ist rechts von a → c (wie überall: Wand vorn läuft von −x nach +x). mix = Anteil alter Schiffsplanken."""
        a, c = np.asarray(a, float), np.asarray(c, float)
        l = np.linalg.norm(c - a)
        t = (c - a) / l
        aussen = np.array([t[1], -t[0], 0.0])
        ob = oben if callable(oben) else (lambda q: oben)
        q = 0.0
        while q < l - 0.02:
            w = min(breit * self.r.uniform(0.72, 1.25), l - q)
            if l - q - w < breit * 0.35:
                w = l - q
            m = q + w / 2
            st = 'planken' if self.r.random() < mix else streifen
            zs = [(z0 - unten * self.r.uniform(0, 1), ob(m) + self.r.uniform(-0.012, 0.006))]
            for (x0, x1, za, zb) in loch:
                if m > x0 and m < x1:
                    zs = [z for z0_, z1_ in zs for z in ((z0_, za), (zb, z1_)) if z[1] - z[0] > 0.02]
            for za, zb in zs:
                p = np.r_[a + t * m, 0] + aussen * (dick + self.r.uniform(0, 0.007))
                self.planke(p + (0, 0, za), p + (0, 0, zb), w - luecke, dick, aussen, st, self.r.uniform(*farbe), n=1, schief=0.12)
            q += w
        if innen:      # dunkle Rückseite schließt die Ritzen
            n = 7
            w = np.linspace(0, l, n)
            for za, zb, x0, x1 in self._felder(l, z0, ob, loch):
                w = np.linspace(x0, x1, n)
                O = np.array([zb if zb is not None else ob(x) - 0.01 for x in w])
                P = np.stack([np.c_[a + t * w[:, None], np.full(n, za)], np.c_[a + t * w[:, None], O]]) + aussen * 0.002
                self.gitter(P, w[None], np.array([0.1, 0.9])[:, None], 'schindel', 0.16, normal=aussen)

    @staticmethod
    def _felder(l, z0, ob, loch):
        if not loch:
            return [(z0, None, 0, l)]
        out, q = [], 0.0
        for x0, x1, za, zb in sorted(loch):
            if x0 > q:
                out.append((z0, None, q, x0))
            if za > z0 + 0.02:
                out.append((z0, za, x0, x1))
            out.append((zb, None, x0, x1))
            q = x1
        if q < l:
            out.append((z0, None, q, l))
        return out

    # ---- Schindeldach ----
    def schindeln(self, f, reihen, spalten, lang=1.5, dick=0.014, farbe=(0.72, 1.0), fehlt=0.03, t0=0.0, t1=1.0, unter=True, streifen='schindel', wild=1.0):
        """f(s, t): s am First entlang, t vom First zur Traufe. Jede Schindel ist ein eigenes, leicht verdrehtes Brettchen."""
        e = 1e-3
        dt = (t1 - t0) / reihen
        for k in range(reihen)[::-1]:
            q = -self.r.uniform(0, 0.5) / spalten
            while q < 1 - 0.15 / spalten:
                w = self.r.uniform(0.65, 1.35) / spalten
                s0, s1 = max(q, 0.0), min(q + w, 1.0)
                q += w
                if s1 - s0 < 0.25 / spalten or self.r.random() < fehlt:
                    continue
                m = (s0 + s1) / 2
                to, tu = t0 + dt * k, t0 + dt * (k + 1) + dt * self.r.uniform(-0.14, 0.12) * wild
                to = max(t0 - 0.01, tu - dt * lang)
                p = lambda s, t: f(np.asarray(s, float), np.asarray(t, float))  # noqa: E731
                N = einheit(np.cross(p(m + e, tu) - p(m - e, tu), p(m, tu) - p(m, to)))
                N = N if N[2] > 0 else -N
                dr = self.r.normal(0, 0.10) * wild * (s1 - s0)
                hu, ho = dick * self.r.uniform(1.9, 2.9) + max(0, self.r.normal(0, 0.006)) * wild, dick * 0.3
                g = 0.03 * (s1 - s0)
                o = np.stack([p(s0 + g, to) + N * ho, p(s1 - g, to) + N * ho])
                u = np.stack([p(s0 + g + dr, tu) + N * (hu + self.r.normal(0, 0.002)), p(s1 - g + dr, tu) + N * (hu + self.r.normal(0, 0.002))])
                md = (o + u) / 2 + N * self.r.uniform(-0.002, 0.006)
                l = np.linalg.norm(u[0] - o[0])
                br = np.linalg.norm(u[1] - u[0])
                vb = min(0.5, br / self.bild.hoehe(streifen)); v0 = self.r.uniform(0.02, 0.96 - vb)
                uu = self.r.uniform(0, LANG) + np.array([0, l / 2, l])[:, None]
                c = self.r.uniform(*farbe) * np.array([1, self.r.uniform(0.95, 1.0), self.r.uniform(0.88, 1.0)])
                G = np.stack([o, md, u])
                C = c * np.array([0.62, 0.92, 1.0])[:, None, None]
                self.gitter(G, uu, np.array([v0, v0 + vb])[None], streifen, np.broadcast_to(C, (3, 2, 3)), normal=N)
                d = N * dick
                self.gitter(np.stack([u, u - d]), np.array([[0, br]]) + uu[0], np.array([v0, v0 + 0.05])[:, None], streifen, c * 0.72, normal=einheit(u[0] - o[0]))
                for i, sg in ((0, -1), (1, 1)):
                    self.gitter(np.stack([G[1:, i], G[1:, i] - d]), uu[1:, 0][None], np.array([v0, v0 + 0.05])[:, None], streifen, c * 0.7, normal=einheit(u[1] - u[0]) * sg)
        if unter:
            s, t = np.meshgrid(np.linspace(0.01, 0.99, 7), np.linspace(t0, t1 - dt * 0.15, 3))
            self.gitter(f(s, t), s * 2, 0.1 + 0.8 * t, 'schindel', 0.22)

    # ---- Segeltuch ----
    def tuch(self, P, u=None, v=None, farbe=1.0, streifen='segel'):
        """P (m, n, 3): Reihe 0 = zerrissene Unterkante. Bild folgt der echten Größe."""
        P = np.asarray(P, float)
        m = P.shape[0]
        if u is None:
            l = np.linalg.norm(np.diff(P[m // 2], axis=0), axis=1)
            u = np.r_[0, np.cumsum(l)][None] + self.r.uniform(0, LANG)
        if v is None:
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P.mean(1), axis=0), axis=1))]
            v = np.clip(l / self.bild.hoehe(streifen), 0, 0.985)[:, None]
        self.gitter(P, u, v, streifen, farbe)

    def flicken(self, name, a, b_, c, d, farbe=1.0, teile=(1, 1), v=(0.02, 0.98), woelb=0.0, ganz=1.0, versatz=0.0):
        u0, u1 = REST[name]
        k = (u1 - u0)
        self.tafel(a, b_, c, d, 'rest', (u0 + 0.004 + versatz * k, u0 + versatz * k + k * ganz - 0.004), v, farbe, teile, woelb)

    # ---- Fässer, Kisten, Seile ----
    def fass(self, ort, r=0.075, h=0.20, liegt=None, deckel=True, farbe=None, offen=False):
        """liegt = Richtung in Grad: das Fass liegt auf der Seite."""
        f = self.r.uniform(0.78, 1.0) if farbe is None else farbe
        x, y, z = ort
        t = np.array([0, 0.20, 0.5, 0.80, 1.0])
        rr = r * (0.80 + 0.20 * np.sin(np.pi * t) ** 0.9)

        def bauen():
            self.dreh((0, 0, 0), np.c_[rr, t * h], 'fass', 12, f, v=t, u_teile=0.05, winkel=self.r.uniform(0, 360))
            for q in (0.07, 0.27, 0.73, 0.93):
                R = np.interp(q, t, rr) + 0.0025
                self.dreh((0, 0, 0), [(R, (q - 0.038) * h), (R, (q + 0.038) * h)], 'eisen', 12, 0.95, v=(0.3, 0.65))
            for q, s in ((1.0, 1), (0.0, -1)):
                if s < 0 and liegt is None:
                    continue
                w = np.linspace(0, 2 * np.pi, 13)
                R = rr[-1] * 0.93
                tief = (0.45 if offen and s > 0 else 0.05) * h
                K = np.stack([np.cos(w) * R, np.sin(w) * R, np.full(13, q * h)], -1)
                U = K - np.array([0, 0, s * tief])
                self.gitter(np.stack([K, U]), w[None] * R, np.array([0.9, 0.8])[:, None], 'fass', 0.5, umgekehrt=s > 0)
                M = U.copy(); M[:, :2] = 0
                if offen and s > 0:
                    self.gitter(np.stack([M, U]), np.stack([np.full(13, 0.75), 0.75 + np.cos(w) * 0.2]), np.stack([np.full(13, 0.5), 0.5 + np.sin(w) * 0.4]), 'rest', 0.35, normal=(0, 0, s))
                elif deckel:
                    self.gitter(np.stack([M, U]), np.stack([np.zeros(13), np.cos(w) * R]) + self.r.uniform(0, 2), np.stack([np.full(13, 0.25), 0.25 + np.sin(w) * 0.23]), 'bohlen', 0.85, normal=(0, 0, s))
        if liegt is None:
            with self.an((x, y, z), self.r.uniform(0, 360)):
                bauen()
        else:
            a = np.radians(liegt)
            R = np.array([[-np.sin(a), 0, np.cos(a)], [np.cos(a), 0, np.sin(a)], [0, 1, 0]])     # Achse z → waagerecht
            alt = self.lage
            self.lage = lambda P, N: (lambda p, n: alt(p, n) if alt else (p, n))((P - (0, 0, h / 2)) @ R.T + np.array([x, y, z + r * 0.985]), N @ R.T)
            bauen()
            self.lage = alt

    def sack(self, ort, r=0.075, h=0.16, farbe=(0.74, 0.64, 0.50)):
        """voller Sack, oben zugebunden"""
        n = 11
        w = np.linspace(0, 2 * np.pi, n)
        prof = np.array([(0.80, 0.0), (1.05, 0.14), (1.06, 0.40), (0.88, 0.66), (0.48, 0.84), (0.20, 0.90), (0.38, 1.02), (0.22, 1.05)])
        d = 1 + 0.06 * np.sin(w * 3 + self.r.uniform(0, 6))
        P = np.stack([prof[:, :1] * np.cos(w) * d * r, prof[:, :1] * np.sin(w) * d * r * 0.84, np.broadcast_to(prof[:, 1:] * h, (8, n))], -1)
        lehne = self.r.normal(0, 0.10, 2)
        P[..., :2] += P[..., 2:] * lehne
        with self.an(ort, self.r.uniform(0, 360)):
            self.gitter(P, (w * r + self.r.uniform(0, 2))[None], np.linspace(0.30, 0.68, 8)[:, None], 'segel', np.broadcast_to(np.asarray(farbe), (8, n, 3)) * self.r.uniform(0.85, 1.05), um=True)
            z = h * 0.90
            self.wicklung((lehne[0] * z, lehne[1] * z, z - 0.006), (lehne[0] * z, lehne[1] * z, z + 0.006), r * 0.27, 7, 0.8)

    def kiste(self, ort, b=0.20, t=0.15, h=0.13, grad=0.0, offen=False, farbe=None, inhalt=None):
        f = self.r.uniform(0.80, 1.0) if farbe is None else farbe
        st = 'bohlen' if self.r.random() < 0.7 else 'planken'
        with self.an(ort, grad):
            d = 0.012
            nh = max(2, int(round(h / 0.062)))
            for i in range(nh):
                zz = (i + 0.5) * h / nh
                for s in (-1, 1):
                    g = f * self.r.uniform(0.86, 1.08)
                    self.brett((-b / 2, s * t / 2, zz), (b / 2, s * t / 2, zz), h / nh - 0.003, d, (0, s, 0), st, g)
                    self.brett((s * b / 2, -t / 2 + d, zz), (s * b / 2, t / 2 - d, zz), h / nh - 0.003, d, (s, 0, 0), st, g)
            for x in (-1, 1):
                for y in (-1, 1):
                    self.brett((x * (b / 2 - 0.018), y * (t / 2 + 0.008), 0), (x * (b / 2 - 0.018), y * (t / 2 + 0.008), h), 0.028, 0.009, (0, y, 0), 'bohlen', f * 0.8)
            if not offen:
                n = max(2, int(round(t / 0.055)))
                for i in range(n):
                    y = -t / 2 + (i + 0.5) * t / n
                    self.brett((-b / 2 - 0.006, y, h + d), (b / 2 + 0.006, y, h + d), t / n - 0.003, d, (0, 0, 1), st, f * self.r.uniform(0.9, 1.1))
                for x in (-1, 1):
                    self.brett((x * b * 0.33, -t / 2, h + d + 0.009), (x * b * 0.33, t / 2, h + d + 0.009), 0.026, 0.009, (0, 0, 1), 'bohlen', f * 0.8)
            else:
                z = h * 0.72
                self.tafel((-b / 2, -t / 2, z), (b / 2, -t / 2, z), (b / 2, t / 2, z), (-b / 2, t / 2, z), 'rest', (0.55, 0.9), (0.1, 0.9), 0.4)
                if inhalt == 'flaschen':
                    for i in range(4):
                        for j in range(3):
                            self.flasche((-b * 0.36 + i * b * 0.24, -t * 0.32 + j * t * 0.32, z - 0.02), 0.62)
                elif inhalt == 'kugeln':
                    for i in range(4):
                        for j in range(3):
                            self.kugel((-b * 0.36 + i * b * 0.24, -t * 0.32 + j * t * 0.32, z), min(b * 0.12, t * 0.16))
                elif inhalt == 'gold':
                    P = np.array([[(-b / 2 + b * i / 6, -t / 2 + t * j / 4, z + 0.045 * np.sin(np.pi * i / 6) * np.sin(np.pi * j / 4) + self.r.uniform(0, 0.008)) for i in range(7)] for j in range(5)])
                    self.gitter(P, 1.78 + 0.2 * (P[..., 0] / b + 0.5), 0.2 + 0.6 * (P[..., 1] / t + 0.5), 'rest', self.r.uniform(0.35, 1.0, (5, 7))[..., None] * np.array([0.74, 0.62, 0.38]))

    def flasche(self, ort, mass=1.0, farbe=1.0):
        p = np.array([(0.021, 0), (0.022, 0.055), (0.008, 0.078), (0.009, 0.108), (0, 0.108)]) * mass
        w = np.linspace(0, 2 * np.pi, 7)
        P = np.stack([p[:, :1] * np.cos(w), p[:, :1] * np.sin(w), np.broadcast_to(p[:, 1:], (5, 7))], -1) + np.asarray(ort, float)
        self.gitter(P, 1.52 + 0.2 * (w / 6.3)[None], np.linspace(0.05, 0.95, 5)[:, None], 'rest', farbe, um=True)

    def kugel(self, ort, r, seiten=6):
        a = np.array([-1.57, -0.5, 0.5, 1.57])
        self.dreh(ort, np.c_[np.cos(a) * r, np.sin(a) * r], 'eisen', seiten, 0.85, v=(0.2, 0.4, 0.6, 0.8))

    def kugeln(self, ort, n=3, r=0.026):
        x, y, z = ort
        for k in range(n):
            for i in range(n - k):
                for j in range(n - k):
                    self.kugel((x + (i - (n - k - 1) / 2) * 2 * r, y + (j - (n - k - 1) / 2) * 2 * r, z + r + k * r * 1.42), r)

    def seil(self, punkte, r=0.007, n=8, farbe=0.9, seiten=4):
        self.rohr(punkte, r, 'seil', seiten, teile=n, farbe=farbe, v=(0.0, 0.2), deckel=False)

    def rolle(self, ort, r=0.075, lagen=3, dick=0.012):
        """aufgeschossenes Tau"""
        x, y, z = ort
        n = 11 * lagen
        w = np.linspace(0, 2 * np.pi * lagen, n + 1)
        P = np.stack([x + np.cos(w) * r * (1 + 0.05 * np.sin(w * 1.3)), y + np.sin(w) * r, z + dick * (1 + 1.75 * w / (2 * np.pi))], -1)
        self.rohr(P, dick, 'seil', 4, teile=n, v=(0.0, 0.4), farbe=0.88)

    def laterne(self, ort, g=1.0):
        """Schiffslaterne (Boden an ort): Eisenrahmen, warmes Licht."""
        x, y, z = ort
        r, h = 0.030 * g, 0.075 * g
        w = np.linspace(0, 2 * np.pi, 7)
        P = np.stack([np.stack([x + np.cos(w) * r * q, y + np.sin(w) * r * q, np.full(7, zz)], -1) for q, zz in ((0.72, z + 0.012 * g), (0.95, z + h))])
        self.gitter(P, 1.77 + 0.2 * (w / 6.3)[None], np.array([0.2, 0.8])[:, None], 'rest', 1.0, um=True)
        for a in w[:-1]:
            self.rohr([(x + np.cos(a) * r * 0.76, y + np.sin(a) * r * 0.76, z), (x + np.cos(a) * r, y + np.sin(a) * r, z + h)], 0.0035 * g, 'eisen', 3, um_u=0.3, deckel=False)
        self.dreh((x, y, z), [(0, 0), (r * 0.85, 0), (r * 0.85, 0.012 * g), (0, 0.012 * g)], 'eisen', 6, 0.8, v=(0.3, 0.5, 0.6, 0.7))
        self.dreh((x, y, z), [(r * 1.2, h), (r * 0.9, h + 0.014 * g), (r * 0.3, h + 0.032 * g), (r * 0.2, h + 0.045 * g), (0, h + 0.048 * g)], 'eisen', 6, 0.85, v=(0.2, 0.3, 0.5, 0.6, 0.7))

    # ---- Kanone ----
    def kanone(self, ort, grad=0.0, g=1.0, steil=4.0, seil=True):
        """Schiffskanone auf Lafette; Mündung zeigt bei 0° nach −y. Standfläche = ort."""
        with self.an(ort, grad, mass=g):
            for s in (-1, 1):       # Wangen in Stufen
                for z0, z1, y0, y1 in ((0.035, 0.085, -0.12, 0.17), (0.085, 0.125, -0.12, 0.08), (0.125, 0.150, -0.12, 0.0)):
                    self.brett((s * 0.052, y0, z1), (s * 0.052, y1, z1), 0.026, z1 - z0, (0, 0, 1), 'planken', 0.75, v=(0.02, 0.22))
                for y in (-0.085, 0.125):
                    r = 0.036
                    W = np.linspace(0, 2 * np.pi, 9)
                    for x0, x1, nn in ((0.066, 0.094, s),):
                        A = np.stack([np.stack([np.full(9, s * x), y + np.cos(W) * r, r + np.sin(W) * r], -1) for x in (x0, x1)])
                        self.gitter(A, (W * r)[None], np.array([0.1, 0.3])[:, None], 'eisen', 0.9, umgekehrt=s < 0)
                        M = A[1].copy(); M[:, 1], M[:, 2] = y, r
                        self.gitter(np.stack([M, A[1]]), np.stack([np.zeros(9), np.cos(W) * r]) + 0.6, np.stack([np.full(9, 0.12), 0.12 + np.sin(W) * 0.10]), 'bohlen', 0.75, normal=(s, 0, 0))
            for y in (-0.085, 0.125):
                self.rohr([(-0.10, y, 0.036), (0.10, y, 0.036)], 0.010, 'eisen', 6, um_u=0.2)
            self.brett((0, -0.11, 0.075), (0, 0.16, 0.075), 0.085, 0.018, (0, 0, 1), 'bohlen', 0.7)
            self.brett((0, 0.08, 0.128), (0, 0.17, 0.108), 0.05, 0.03, (0, 0.2, 1), 'bohlen', 0.75)      # Richtkeil
            prof = [(0.0, 0.225), (0.014, 0.222), (0.017, 0.205), (0.009, 0.192), (0.014, 0.182), (0.050, 0.172), (0.053, 0.160), (0.047, 0.150), (0.046, 0.06), (0.050, 0.055), (0.050, 0.040), (0.043, 0.035),
                    (0.036, -0.13), (0.040, -0.135), (0.040, -0.147), (0.034, -0.152), (0.032, -0.21), (0.041, -0.232), (0.041, -0.248), (0.023, -0.250), (0.020, -0.215), (0, -0.212)]
            p = np.array(prof)
            w = np.linspace(0, 2 * np.pi, 11)
            k = np.radians(steil)
            y, zz = p[:, 1:], p[:, :1] * np.sin(w)
            P = np.stack([p[:, :1] * np.cos(w), y * np.cos(k) + zz * np.sin(k), 0.163 + zz * np.cos(k) - y * np.sin(k)], -1)
            f = np.where(np.arange(len(p)) >= len(p) - 2, 0.15, 1.0)[:, None]
            self.gitter(P, (0.05 + 0.5 * np.linspace(0, 1, 11))[None], np.linspace(0.05, 0.95, len(p))[:, None], 'eisen', f, um=True)
            self.rohr([(-0.075, 0.0, 0.155), (0.075, 0.0, 0.155)], 0.013, 'eisen', 7, um_u=0.4)
            if seil:
                for s in (-1, 1):
                    self.seil([(s * 0.05, 0.19, 0.16), (s * 0.13, 0.14, 0.05), (s * 0.15, -0.02, 0.012)], 0.007, 6)

    # ---- Schiffsrumpf: Planke für Planke ----
    def rumpf(self, f, gaenge, n, dick=0.014, u=(0.0, 1.0), v=(0.0, 1.0), loch=None, farbe=None, streifen='planken', klinker=0.0, innen=0.45, seiten=(-1, 1), bild=None, zack=0.02):
        """f(seite, u, v) → Punkte: u vom Heck zum Bug, v vom Kiel zur Reling. loch(seite, u, v) = True: hier fehlt die Planke."""
        e = 1e-3
        U = np.linspace(*u, n + 1)
        for s in seiten:
            for k in range(gaenge):
                v0, v1 = v[0] + (v[1] - v[0]) * k / gaenge, v[0] + (v[1] - v[0]) * (k + 1) / gaenge
                vm = (v0 + v1) / 2
                da = np.array([not (loch and loch(s, (U[i] + U[i + 1]) / 2, vm)) for i in range(n)])
                i = 0
                st = (self.r.integers(0, 4) if bild is None else bild[k % len(bild)])
                vv = (0.25 * st + 0.012, 0.25 * st + 0.238)
                u0 = self.r.uniform(0, LANG)
                while i < n:
                    if not da[i]:
                        i += 1; continue
                    j = i
                    while j < n and da[j]:
                        j += 1
                    uu = U[i:j + 1].copy()
                    uo = uu.copy()
                    if i > 0:
                        uu[0] += self.r.uniform(-1, 1) * zack; uo[0] += self.r.uniform(-1, 1) * zack
                    if j < n:
                        uu[-1] += self.r.uniform(-1, 1) * zack; uo[-1] += self.r.uniform(-1, 1) * zack
                    g = (v1 - v0) * 0.02
                    A, B_ = f(s, uu, np.full(len(uu), v0 + g)), f(s, uo, np.full(len(uu), v1 - g + klinker * (v1 - v0)))
                    m = (uu + uo) / 2
                    N = einheit(np.cross(f(s, np.clip(m + e, 0, 1), np.full(len(m), vm)) - f(s, np.clip(m - e, 0, 1), np.full(len(m), vm)), f(s, m, np.full(len(m), vm + e)) - f(s, m, np.full(len(m), vm - e))))
                    N = N * (-s)
                    A, B_ = A + N * (dick * klinker), B_
                    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff((A + B_) / 2, axis=0), axis=1))] + u0
                    c = self.r.uniform(0.80, 1.0) if farbe is None else farbe * self.r.uniform(0.9, 1.05)
                    Ai, Bi = A - N * dick, B_ - N * dick
                    nn = np.stack([N, N])
                    self.gitter(np.stack([A, B_]), l[None], np.array(vv)[:, None], streifen, c, normal=nn)
                    if innen:
                        self.gitter(np.stack([Ai, Bi]), l[None], np.array(vv)[:, None], 'bohlen' if innen > 0.5 else streifen, innen, normal=-nn)
                    hv = einheit(B_ - A)
                    self.gitter(np.stack([B_, Bi]), l[None], np.array([vv[1] - 0.03, vv[1]])[:, None], streifen, c * 0.8, normal=np.stack([hv, hv]))
                    self.gitter(np.stack([Ai, A]), l[None], np.array([vv[0], vv[0] + 0.03])[:, None], streifen, c * 0.7, normal=-np.stack([hv, hv]))
                    for X, sg in ((0, -1), (-1, 1)):
                        t = einheit(((A[1] if X == 0 else A[-1]) - (A[0] if X == 0 else A[-2])))
                        self.gitter(np.stack([np.stack([A[X], Ai[X]]), np.stack([B_[X], Bi[X]])]), np.array([[0.1, 0.12]] * 2), np.array([[vv[0]] * 2, [vv[1]] * 2]), 'bohlen', c, normal=t * sg)
                    i = j

    def spant(self, f, u, v0=0.0, v1=1.0, dick=0.022, tief=0.012, n=7, seiten=(-1, 1), farbe=0.8, breit=1.4):
        """Spant (Rippe) innen am Rumpf."""
        for s in seiten:
            w = np.linspace(v0, v1, n)
            P = f(s, np.full(n, u), w)
            m = f(1, np.array([u, u]), np.array([1.0, 1.0]))[0] * (0, 1, 1) + f(-1, np.array([u, u]), np.array([1.0, 1.0]))[0] * (0, 0, 0)
            innen = np.stack([f(-s, np.full(n, u), w)[:, i] for i in range(3)], -1) - P
            q = einheit(innen + np.array([0, 0, 1e-6]))
            hoch = np.zeros_like(q); hoch[:, 2] = np.clip(1 - w * 1.6, 0, 1)
            q = einheit(q + hoch)
            K = P + q * (tief + dick * 0.6)
            del m
            self.rohr(K, dick, 'stamm', 5, teile=n - 1, farbe=farbe * self.r.uniform(0.9, 1.1), naht=45)


def rumpfform(L, br, ti, bug=0.75, heck=0.72, sprung=0.22, faul=0.42, steven=0.16, kiel=0.18):
    """Rumpf entlang x (Bug +x, Heck −x, Kiel z = 0). Rückgabe f(seite, u, v)."""
    def f(s, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        q = 2 * u - 1
        voll = np.where(q > 0, np.clip(1 - np.abs(q) ** (2.2 / bug * 0.9), 0, 1) ** 0.70, 1 - (1 - heck) * np.abs(q) ** 2.4)
        scharf = np.clip((np.abs(q) - 0.35) / 0.65, 0, 1) ** 1.5         # Bug und Heck laufen unten scharf zu
        form = np.sin(np.pi / 2 * np.clip(v, 0, 1)) ** (faul + (1.25 - faul) * scharf)
        y = s * br / 2 * voll * form
        z = kiel * ti * np.clip((np.abs(q) - 0.6) / 0.4, 0, 1) ** 2 + v * ti * (1 + sprung * np.abs(q) ** 2.2)
        x = q * L / 2 + np.where(q > 0, steven, -steven * 0.35) * v * np.abs(q) ** 6 * L / 2
        return np.stack([x, y, z], -1)
    return f
