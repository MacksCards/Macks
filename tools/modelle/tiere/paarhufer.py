"""Paarhufer (Schwein, Hirsch): zweigeteilte Klauen, Afterklauen, Fesselgelenk."""
from formbau import *


def klauen(x, spitze_y, lang, breit, hoehe, spalt=0.35, spreiz=7.0, steil=0.75, tracht=0.30):
    """Zwei Klauen nebeneinander: außen gerundet, innen flach, vorn spitz; Sohle auf z = 0."""
    def eine(s):
        a = np.radians(spreiz * s)
        c, d = np.cos(a), np.sin(a)
        mx, my = x + s * (breit * 0.27 + spalt * 0.5), spitze_y + lang * 0.62

        def g(P):
            X, Y = P[:, 0] - mx, P[:, 1] - my
            u, w = (c * X + d * Y) * s, -d * X + c * Y                     # u + = außen, w = nach hinten
            z = np.clip(P[:, 2], 0, hoehe + 1)
            vorn, hinten = -lang * 0.62 + steil * z, lang * 0.38 + tracht * z
            m, l = (vorn + hinten) / 2, (hinten - vorn) / 2
            y = (w - m) / l
            b = np.where(u > 0, breit * 0.30, breit * 0.21) * (1 - 0.18 * z / hoehe)
            n = np.where(y > 0, 2.4, 1.75)
            k = (np.abs(u / b) ** np.where(u > 0, 2.0, 3.0) + np.abs(y) ** n) ** 0.5
            e = (k - 1) * np.minimum(b, l)
            oben = P[:, 2] - (hoehe - 0.22 * (w + lang * 0.2))
            return -f._weich_min(f._weich_min(-e, -oben, 0.4), P[:, 2], 0.15)
        return f.Form(g, (mx - breit, spitze_y - 1.5, -0.1), (mx + breit, spitze_y + lang + hoehe * 0.4 + 1.5, hoehe + 1.5))
    return f.vereinen(eine(1), eine(-1))


def fuss(fe, sp, r, lang, breit, hoehe, after=1.0, **kw):
    """Fesselgelenk, Fessel, Kronrand (Haut) und dazu Klauen mit Afterklauen (Horn). r = Halbmesser der Fessel."""
    e, s = f.ellipsoid, f.schlauch
    x, y, z = fe
    kr = v3(x, sp[1] + lang * 0.66, hoehe * 1.02)
    h = e((x, y, z), (r * 1.18, r * 1.22, r * 1.15)).plus(e((x, y + r * 0.75, z - r * 0.15), (r * 0.98, r * 0.75, r * 0.9)), r * 0.5)
    h = h.plus(s([(x, y - r * 0.1, z - r * 0.4), ((x, (y + kr[1]) / 2, (z + kr[2]) / 2)), kr + [0, 0, 0.3]], [r * 1.02, r * 0.95, r * 1.12]), r * 0.5)
    q = breit * 0.27
    h = h.plus(e(kr + [q, 0, -0.1], (breit * 0.27, lang * 0.40, hoehe * 0.24)), r * 0.4).plus(e(kr + [-q, 0, -0.1], (breit * 0.27, lang * 0.40, hoehe * 0.24)), r * 0.4)
    hu = klauen(x, sp[1], lang, breit, hoehe, **kw)
    if after:
        for t in (1, -1):
            a = v3(x + t * r * 0.62, y + r * 1.05, z - r * 0.30)
            hu = f.vereinen(hu, s([a, a + [t * 0.10 * r, r * 0.42, -r * 0.45], a + [t * 0.12 * r, r * 0.62, -r * 0.95 * after]], [r * 0.40, r * 0.36, r * 0.15]))
    return h, hu
