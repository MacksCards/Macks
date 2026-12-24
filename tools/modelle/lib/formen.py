"""Glatte Freiform-Körper: Formen als Abstandsfunktion, weich verschmolzen, dann als feines Netz.

Eine Form ist hier „wie Ton“: man legt Rohlinge (Ellipsoide, Knochen mit zwei Radien, Schläuche) hin, verschmilzt
sie weich, zieht andere ab und lässt daraus mit netz() eine geschlossene Oberfläche rechnen.
Abstandsfunktion = für jeden Punkt im Raum: wie weit weg von der Oberfläche (innen negativ).
"""
import numpy as np
from . import szene


class Form:
    def __init__(self, f, unten, oben):
        self.f = f
        self.unten = np.asarray(unten, float)
        self.oben = np.asarray(oben, float)

    def __call__(self, P):
        return self.f(P)

    # --- verschmelzen, abziehen, schneiden ---
    def __or__(self, b):
        return vereinen(self, b)

    def plus(self, b, weich=0.02):
        return vereinen(self, b, weich=weich)

    def minus(self, b, weich=0.01):
        """b aus dieser Form herausschneiden (Kante um „weich“ gerundet)."""
        return Form(lambda P: -_weich_min(-self.f(P), b.f(P), weich), self.unten, self.oben)

    def schnitt(self, b, weich=0.01):
        return Form(lambda P: -_weich_min(-self.f(P), -b.f(P), weich), np.maximum(self.unten, b.unten), np.minimum(self.oben, b.oben))

    # --- verändern ---
    def dicker(self, d):
        return Form(lambda P: self.f(P) - d, self.unten - d, self.oben + d)

    def schale(self, d):
        """Hohle Schale der Dicke 2·d."""
        return Form(lambda P: np.abs(self.f(P)) - d, self.unten - d, self.oben + d)

    def verschoben(self, v):
        v = np.asarray(v, float)
        return Form(lambda P: self.f(P - v), self.unten + v, self.oben + v)

    def gedreht(self, achse, grad, um=(0, 0, 0)):
        R = drehung(achse, grad)
        um = np.asarray(um, float)
        ecken = np.array([[x, y, z] for x in (self.unten[0], self.oben[0]) for y in (self.unten[1], self.oben[1]) for z in (self.unten[2], self.oben[2])])
        e = (ecken - um) @ R.T + um
        return Form(lambda P: self.f((P - um) @ R + um), e.min(0), e.max(0))

    def gespiegelt(self, weich=0.0):
        """Form und ihr Spiegelbild links/rechts (x)."""
        s = np.array([-1.0, 1, 1])
        m = Form(lambda P: self.f(P * s), np.minimum(self.unten, self.oben * s), np.maximum(self.oben, self.unten * s))
        return vereinen(self, m, weich=weich)

    def versetzt(self, h, spiel):
        """Oberfläche um h(P) nach außen drücken (h: Punkte → Werte, |h| <= spiel)."""
        return Form(lambda P: self.f(P) - h(P), self.unten - spiel, self.oben + spiel)

    def netz(self, name='form', feinheit=0.004, material=None):
        return zu_netz(self, name, feinheit, material)


def _weich_min(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * h * k / 6.0


def drehung(achse, grad):
    """Drehmatrix; achse 'x', 'y', 'z' oder Vektor."""
    a = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}.get(achse, achse) if isinstance(achse, str) else achse
    a = np.asarray(a, float)
    a = a / np.linalg.norm(a)
    w = np.radians(grad)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(w) * K + (1 - np.cos(w)) * K @ K


def vereinen(*formen, weich=0.0):
    fs = [f for f in formen if f is not None]

    def f(P):
        d = fs[0].f(P)
        for g in fs[1:]:
            d = _weich_min(d, g.f(P), weich)
        return d
    return Form(f, np.min([g.unten for g in fs], 0) - weich, np.max([g.oben for g in fs], 0) + weich)


# --- Rohlinge ---
def ellipsoid(mitte, radien, drehen=None):
    """drehen: Liste von (achse, grad)."""
    c = np.asarray(mitte, float)
    r = np.asarray(radien, float) * np.ones(3)

    def f(P):
        q = (P - c) / r
        k0 = np.linalg.norm(q, axis=1)
        k1 = np.linalg.norm(q / r, axis=1)
        return np.where(k0 < 1e-6, -r.min(), k0 * (k0 - 1.0) / np.maximum(k1, 1e-9))
    e = Form(f, c - r, c + r)
    for a, g in (drehen or []):
        e = e.gedreht(a, g, c)
    return e


def knochen(a, b, ra, rb):
    """Rundkegel: Kugel ra bei a, Kugel rb bei b, dazwischen gerade verbunden (Muskeln, Finger, Beine)."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    ba = b - a
    l2 = ba @ ba
    rr = ra - rb
    a2 = l2 - rr * rr
    il2 = 1.0 / l2

    def f(P):
        pa = P - a
        y = pa @ ba
        z = y - l2
        v = pa * l2 - y[:, None] * ba
        x2 = np.einsum('ij,ij->i', v, v)
        y2 = y * y * l2
        z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d = (np.sqrt(x2 * max(a2, 1e-12) * il2) + y * rr) * il2 - ra
        d = np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - ra, d)
        d = np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - rb, d)
        return d
    r = max(ra, rb)
    return Form(f, np.minimum(a, b) - r, np.maximum(a, b) + r)


def schlauch(punkte, radien, weich=0.0, teile=6):
    """Schlauch entlang einer glatten Kurve durch die Punkte; radien je Punkt (oder eine Zahl)."""
    K = kurve(punkte, max(2, teile * (len(punkte) - 1)) + 1)
    r = np.ones(len(punkte)) * radien if np.isscalar(radien) else np.asarray(radien, float)
    R = np.interp(np.linspace(0, 1, len(K)), np.linspace(0, 1, len(r)), r)
    return vereinen(*[knochen(K[i], K[i + 1], R[i], R[i + 1] + 1e-6) for i in range(len(K) - 1)], weich=weich)


def quader(mitte, halb, rund=0.005):
    c = np.asarray(mitte, float)
    h = np.asarray(halb, float) - rund

    def f(P):
        q = np.abs(P - c) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - rund
    return Form(f, c - h - rund, c + h + rund)


def scheibe(mitte, radius, halbe_dicke, achse='z', rund=0.003):
    """Flacher Zylinder mit gerundeter Kante."""
    c = np.asarray(mitte, float)
    i = 'xyz'.index(achse)

    def f(P):
        q = P - c
        h = np.abs(q[:, i]) - (halbe_dicke - rund)
        r = np.linalg.norm(np.delete(q, i, 1), axis=1) - (radius - rund)
        return np.minimum(np.maximum(h, r), 0) + np.hypot(np.maximum(h, 0), np.maximum(r, 0)) - rund
    e = np.full(3, radius)
    e[i] = halbe_dicke
    return Form(f, c - e, c + e)


def halbraum(punkt, richtung, groesse=2.0):
    """Alles auf der Seite entgegen „richtung“ (zum Abschneiden)."""
    n = np.asarray(richtung, float)
    n = n / np.linalg.norm(n)
    p = np.asarray(punkt, float)
    return Form(lambda P: (P - p) @ n, p - groesse, p + groesse)


def kurve(punkte, anzahl):
    """Glatte Kurve durch die Punkte, gleichmäßig nach Länge abgetastet (anzahl × 3)."""
    from scipy.interpolate import CubicSpline
    P = np.asarray(punkte, float)
    if len(P) == 2:
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, anzahl)[:, None]
    t = np.concatenate([[0], np.cumsum(np.sqrt(np.linalg.norm(np.diff(P, axis=0), axis=1)))])  # zentripetal: keine Schlaufen
    s = CubicSpline(t, P, bc_type='natural')
    d = s(np.linspace(0, t[-1], anzahl * 8))
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))])
    q = np.linspace(0, l[-1], anzahl)
    return np.stack([np.interp(q, l, d[:, i]) for i in range(3)], 1)


def zu_netz(form, name='form', feinheit=0.004, material=None, rand=3):
    """Oberfläche ausrechnen. Nur Blöcke nahe der Oberfläche werden fein berechnet (spart viel Zeit)."""
    from skimage.measure import marching_cubes
    h = feinheit
    lo = form.unten - rand * h
    B = 16
    n = np.ceil((form.oben + rand * h - lo) / h).astype(int) + 1
    nb = np.ceil(n / B).astype(int)
    n = nb * B
    V = np.empty(tuple(n), np.float32)
    g = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing='ij'), -1).reshape(-1, 3)
    dm = _teilweise(form, lo + (g * B + (B - 1) / 2) * h)
    halb = B * h * 0.5 * np.sqrt(3) * 1.35 + h
    kern = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3) * h
    nah = np.abs(dm) < halb
    for (i, j, k), d in zip(g[~nah], dm[~nah]):
        V[i * B:i * B + B, j * B:j * B + B, k * B:k * B + B] = d
    gn = g[nah]
    for s in range(0, len(gn), 48):
        q = gn[s:s + 48]
        P = (lo + q[:, None, :] * B * h + kern[None]).reshape(-1, 3)
        d = form(P).reshape(len(q), B, B, B)
        for (i, j, k), w in zip(q, d):
            V[i * B:i * B + B, j * B:j * B + B, k * B:k * B + B] = w
    v, f, _, _ = marching_cubes(V, 0.0)
    ob = szene.netz(name, v * h + lo, f[:, ::-1].copy(), material=material)
    return aussen_richten(ob)


def aussen_richten(ob):
    """Flächen so drehen, dass sie nach außen zeigen (über das Volumen geprüft)."""
    P = szene.punkte(ob)
    T = szene.dreiecke(ob)
    vol = np.einsum('ij,ij->i', P[T[:, 0]], np.cross(P[T[:, 1]], P[T[:, 2]])).sum()
    if vol < 0:
        ob.data.flip_normals()
    return ob


def _teilweise(form, P, stueck=200000):
    return np.concatenate([form(P[i:i + stueck]) for i in range(0, len(P), stueck)])


# --- Flächen aus Ringen (Ärmel, Röcke, Stiefelschäfte, Hüte) ---
def ringe(name, kreise, geschlossen_oben=False, geschlossen_unten=False, material=None, um=True):
    """Fläche durch viele Ringe: kreise = Feld (Ringe × Punkte × 3), jeder Ring gleich viele Punkte.
    um=True: Ring schließt sich; um=False: offene Bahn (z. B. Mantel vorn offen). UV: Umfang × Länge."""
    K = np.asarray(kreise, float)
    a, b, _ = K.shape
    P = K.reshape(-1, 3)
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b if um else b - 1), indexing='ij')
    j2 = (j + 1) % b
    F = np.stack([i * b + j, i * b + j2, (i + 1) * b + j2, (i + 1) * b + j], -1).reshape(-1, 4)
    U = np.stack(np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing='ij'), -1).reshape(-1, 2)[:, ::-1]
    fl = F.tolist()
    if geschlossen_oben:
        fl.append(list(range((a - 1) * b, a * b)))
    if geschlossen_unten:
        fl.append(list(range(b))[::-1])
    return szene.netz(name, P, fl if (geschlossen_oben or geschlossen_unten) else F, uv=U, material=material)


def ring(mitte, rx, ry, punkte=64, achse=(0, 0, 1), vorn=(0, -1, 0), eckig=2.0):
    """Ein Ring (Superellipse; eckig=2 rund, 2,5–3 eher kastig wie ein Brustkorb). Beginnt hinten."""
    c = np.asarray(mitte, float)
    a = np.asarray(achse, float) / np.linalg.norm(achse)
    v = np.asarray(vorn, float)
    v = v - a * (v @ a)
    v /= np.linalg.norm(v)
    s = np.cross(v, a)
    w = np.linspace(0, 2 * np.pi, punkte, endpoint=False) + np.pi
    cs, sn = np.cos(w), np.sin(w)
    k = (np.abs(cs) ** eckig + np.abs(sn) ** eckig) ** (-1 / eckig)
    return c + np.outer(k * cs * ry, v) + np.outer(k * sn * rx, s)
