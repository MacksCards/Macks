"""Das Landschwein: hochbeinig, langer Rüssel, Hängeohren, Borstenkamm (Rücken etwa 82 cm hoch), Maße in cm."""
from formbau import *
from paarhufer import *

VORN = [v3(6.5, -25.0, 74.0), v3(13.5, -44.0, 50.0), v3(12.0, -30.0, 38.0), v3(11.0, -34.5, 21.0), v3(11.0, -34.0, 9.6), v3(11.0, -40.5, 0.3)]
HINTEN = [v3(9.0, 36.0, 64.0), v3(14.5, 27.5, 42.0), v3(11.6, 50.5, 25.5), v3(11.4, 49.0, 9.8), v3(11.4, 42.5, 0.3)]
MITTE = dict(huefte=(36.0, 66.0), ruecken=(13.0, 68.0), brust=(-20.0, 64.0), hals=(-41.0, 62.0), hals2=(-52.0, 63.0), kopf=(-60.0, 66.0), maul=(-90.0, 38.0))
SCHWANZ = [(58.0, 64.5), (66.0, 52.0)]
FLANKE = ((20.0, 6.0, 48.0), (26.0, 17.0))

K = Kopf((0, -58.0, 74.0), 40)
AUGE = v3(6.35, 16.4, -4.6)
AUGE_R = 1.75

LEIB = [
    (60.0, 63.0, 58.5, 52.0, 8.4, 0.52, 2.2, 2.0),
    (55.0, 70.5, 55.0, 44.5, 15.2, 0.52, 2.2, 2.0),
    (46.0, 76.5, 47.0, 37.5, 20.3, 0.54, 2.42, 2.1),
    (33.0, 80.5, 34.0, 33.0, 21.8, 0.52, 2.37, 2.2),
    (18.0, 82.3, 18.0, 28.5, 23.4, 0.46, 2.32, 2.3),
    (3.0, 82.0, 3.0, 26.8, 24.3, 0.43, 2.32, 2.35),
    (-12.0, 80.6, -12.0, 28.0, 23.5, 0.43, 2.27, 2.3),
    (-25.0, 79.6, -26.0, 31.0, 21.8, 0.44, 2.22, 2.2),
    (-37.0, 78.6, -39.0, 34.0, 19.3, 0.45, 2.22, 2.1),
    (-47.0, 77.2, -50.5, 40.5, 17.4, 0.47, 2.05, 2.1),
    (-56.0, 75.6, -61.0, 46.5, 15.1, 0.5, 2.15, 2.1),
    (-63.0, 73.6, -69.0, 50.0, 13.0, 0.5, 2.2, 2.0)]

MUSKELN = [
    strang([(-22, 73), (-33, 62), (-42, 49)], (9, 11, 9), 1.5),                         # Schulter
    strang([(-22, 57), (-30, 47)], (8, 8), 1.2),                                         # Oberarm
    strang([(-14, 70), (-19, 56), (-20, 42)], (4.6, 5.5, 4.6), -0.7),                    # hinter der Schulter
    strang([(26, 74), (40, 68), (50, 58)], (8, 11, 9), 1.2),                             # Schinken
    strang([(46, 60), (46, 48), (38, 38)], (8, 9, 8), 1.2),
    strang([(22, 60), (21, 48), (20, 38)], (5.5, 7.0, 5.5), -0.9),                       # Flanke
    strang([(-50, 71), (-54, 60), (-54, 48)], (1.9, 2.4, 1.6), -0.55),                    # Halsfalten
    strang([(-44, 66), (-45, 57), (-49, 49)], (1.5, 2.0, 1.2), -0.32),
    strang([(-30, 34), (-42, 38), (-54, 45)], (4, 5, 4), 0.4),                           # Wamme
]


def vorderbein(einfach=False):
    e, s = f.ellipsoid, f.schlauch
    o, b, el, ka, fe, sp = VORN
    h = s([el + [0.4, -5.0, 9.0], el + [0.2, -3.0, 0.0], el + [-0.2, -3.6, -7.0], ka + [0, -0.4, 3.2]], [8.6, 7.0, 5.2, 3.5])
    h = h.plus(s([el + [-0.4, 3.0, 3.0], el + [-0.4, 1.5, -5.0], ka + [0, 1.6, 4.0]], [4.8, 3.9, 2.3]), 2.5)
    h = h.plus(e(el + [0.3, 4.2, 1.5], (2.4, 2.6, 3.0)), 2.2)                            # Ellenbogen
    h = h.plus(e(ka + [0, -0.4, 0.4], (3.5, 3.3, 3.9)), 1.4).plus(e(ka + [0.3, 2.4, 0.8], (1.7, 1.5, 2.4)), 1.0)
    m = (ka + fe) / 2
    h = h.plus(s([ka + [0, -0.3, -2.0], m + [0, -0.2, 0], fe], [2.9, 2.6, 2.8]), 1.2)
    h = h.plus(s([ka + [0, 1.8, -2.0], m + [0, 1.7, 0], fe + [0, 1.4, 1]], [1.6, 1.4, 1.6]), 0.7)
    g, hu = fuss(fe, sp, 2.75, 8.0, 7.2, 4.3, after=0 if einfach else 0.8)
    return h.plus(g, 1.4), hu


def hinterbein(einfach=False):
    e, s = f.ellipsoid, f.schlauch
    hu_, kn, sg, fe, sp = HINTEN
    fer = sg + [0, 4.3, 3.4]
    h = s([hu_ + [2.0, 2, -4], (hu_ + kn) / 2 + [1.0, 5, -3], kn + [-1.2, 6, -1]], [12.5, 11.5, 8.0])
    h = h.plus(s([(10.8, 53, 56), (11.6, 50, 45), (11.8, 47, 36)], [6.5, 6.6, 4.8]), 4)
    h = h.plus(e(kn + [-0.6, 0.5, 0], (5.0, 5.0, 6.2)), 4)
    h = h.plus(s([kn + [-1.5, 6, -4], (kn + sg) / 2 + [-0.6, 0.5, 1.5], sg + [0, -1.4, 3.4]], [7.4, 5.4, 3.6]), 4)
    h = h.plus(s([(11.8, 47.5, 39), (11.7, 52.0, 33.5), fer + [0, 0, 0.5]], [3.4, 2.0, 1.6]), 2)
    h = h.plus(s([(11.8, 45, 37), (11.7, 49.5, 31.5), sg + [0, 1.6, 2.6]], [3.6, 2.4, 2.0]), 2)
    h = h.plus(s([fer, sg + [0, 2.9, 0], sg + [0, 1.8, -3.2]], [1.7, 2.1, 1.9]), 1.2)
    h = h.plus(e(sg + [0, -0.4, 0.2], (3.4, 3.3, 3.8)), 1.4)
    m = (sg + fe) / 2
    h = h.plus(s([sg + [0, 0, -2.5], m + [0, -0.1, 0], fe], [2.9, 2.6, 2.8]), 1.2)
    h = h.plus(s([sg + [0, 2.4, -2.5], m + [0, 1.9, 0], fe + [0, 1.4, 1]], [1.6, 1.4, 1.6]), 0.7)
    g, hu = fuss(fe, sp, 2.75, 8.0, 7.2, 4.3, after=0 if einfach else 0.8)
    return h.plus(g, 1.4), hu


KURZ = 0.80                                         # die Schnauze ist kürzer als zuerst gezeichnet: alle Maße vor u = 13 werden gestaucht


def ku(u):
    return np.where(np.asarray(u, float) > 13, 13 + (np.asarray(u, float) - 13) * KURZ, u)


def lang(u):
    """Umkehrung: vom wirklichen Maß zurück zum gezeichneten."""
    return np.where(np.asarray(u, float) > 13, 13 + (np.asarray(u, float) - 13) / KURZ, u)


SCHAEDEL = [
    # oben u, w,  unten u, w,  Breite, Lage, oben, unten
    (-5.0, -1.0, -4.0, -20.0, 10.5, .50, 2.0, 2.0),
    (1.0, 0.8, 2.0, -24.0, 11.8, .46, 2.1, 2.1),
    (7.0, 1.3, 8.5, -25.0, 11.8, .46, 2.2, 2.1),
    (13.0, 0.4, 15.0, -23.4, 10.6, .47, 2.3, 2.1),
    (19.0, -2.2, 21.0, -21.0, 8.9, .48, 2.4, 2.1),
    (25.0, -4.4, 26.5, -18.6, 7.4, .49, 2.4, 2.1),
    (31.0, -5.0, 32.0, -16.9, 6.3, .49, 2.4, 2.2),
    (37.0, -4.8, 37.0, -15.6, 5.7, .50, 2.3, 2.2),
    (42.5, -4.0, 41.5, -14.4, 5.4, .50, 2.2, 2.2),
    (46.0, -4.0, 44.6, -13.4, 5.2, .50, 2.1, 2.1)]
SCHAEDEL = [(float(ku(r[0])), r[1], float(ku(r[2])), *r[3:]) for r in SCHAEDEL]
RUESSEL = v3(0, float(ku(46.0)), -8.8)                         # Mitte der Rüsselscheibe


_k = lambda L: [(float(ku(a)), b) for a, b in L]  # noqa: E731


def kopf_form(einfach=False):
    e, s = f.ellipsoid, f.schlauch
    h = spanten(SCHAEDEL, rund=1.6)
    h = relief(h, [
        strang(_k([(4, -14), (12, -16), (19, -15)]), (9, 9.5, 7), 2.6),                        # Backe
        strang(_k([(18, -9.6), (25, -9.2), (32, -9.0)]), (1.5, 1.5, 1.2), 0.6),
        strang(_k([(20, -13.5), (30, -12.2), (38, -11.2)]), (1.6, 1.8, 1.3), -0.5),
        strang(_k([(22, -5.0), (31, -6.0), (40, -6.4)]), (1.4, 1.5, 1.2), -0.4),
        strang(_k([(11, 0.5), (15, -9.5), (13, -17)]), (1.1, 1.3, 1.2), -0.45),              # Falten hinter dem Auge
        strang(_k([(21.5, -1.0), (22.5, -6)]), (0.9, 0.9), -0.3),
    ], ab=2.2, spiel=2.5)
    # Unterkiefer kürzer als die Schnauze, Kinnwulst
    h = h.minus(f.quader((0, float(ku(48.6)), -17.6), (7, 6.0, 2.6), 1.0), 1.4)
    h = h.plus(e((0, float(ku(37.0)), -15.4), (3.6, 4.2, 1.9)), 2.2)
    # Rüsselscheibe: flach, kräftiger Rand, zwei runde Löcher
    a = np.radians(8)
    n = v3(0, np.cos(a), np.sin(a))                                                      # Blickrichtung der Scheibe (u, w)

    def scheibe(P):
        q = P - RUESSEL
        t = q @ n
        w = q[:, 2] * np.cos(a) - q[:, 1] * np.sin(a)
        r = np.hypot(q[:, 0] / 5.9, w / 5.1)
        d = (r - 1) * 4.8
        return -f._weich_min(-d, -(np.abs(t + 0.3) - 1.0), 0.55) - 0.22 * weich(np.abs(r - 0.86), 0.16, 0) * (t > 0)
    h = h.plus(f.Form(scheibe, RUESSEL - 6.8, RUESSEL + 6.8), 1.1)
    h = relief(h, [strang(_k([(41.6, -3), (41.2, -9), (40.6, -14)]), (0.8, 0.9, 0.8), -0.45), strang(_k([(38.6, -3), (38.2, -8)]), (0.7, 0.8), -0.28)], ab=0.8, spiel=1)
    ap = AUGE
    h = h.plus(spiegel(s([ap + [-2.3, 3.2, 1.4], ap + [-0.9, 1.4, 2.0], ap + [-0.6, -0.8, 2.2], ap + [-1.0, -2.8, 1.2]], [0.45, 0.62, 0.66, 0.5])), 2.2)
    h = h.plus(spiegel(s([ap + [-0.9, 2.6, -1.9], ap + [-0.3, 0.2, -2.7], ap + [-0.2, -2.6, -1.9]], [0.4, 0.55, 0.45])), 2.0)
    h = h.plus(spiegel(e(ap - [0.15, 0, 0], (AUGE_R + 0.32, AUGE_R + 0.75, AUGE_R + 0.5))), 1.8)
    if einfach:
        h = h.plus(spiegel(e(ap, AUGE_R)), 0.2)
    else:
        h = h.minus(spiegel(_lidspalt()), 0.18)
        h = h.minus(spiegel(nuester()), 0.35)
        lin = [(0.0, float(ku(42.6)), -14.8), (2.8, float(ku(41.6)), -14.7)] + [(float(aussen(h, float(ku(u)), w)[0]) - 0.1, float(ku(u)), w) for u, w in ((38.5, -14.1), (33.0, -13.8), (27.5, -14.0), (23.0, -12.8))]
        h = h.minus(spiegel(s(lin, [0.40, 0.42, 0.40, 0.36, 0.30, 0.12])), 0.6)
    h = h.plus(spiegel(f.knochen((5.2, 5.0, -3.4), (6.6, 4.4, -0.6), 3.2, 2.4)), 2.5)      # Ohrwurzel
    return h


def nuester():
    return f.ellipsoid(RUESSEL + [2.1, 1.0, 0.3], (1.05, 2.1, 1.4))


LID_NEIG = np.radians(-10)
LID_O, LID_U = (-0.10, -0.95, 1.90), (0.05, 1.20, 2.05)


def lidabstand(P):
    u, w = P[:, 1] - AUGE[1], P[:, 2] - AUGE[2]
    p, q = np.cos(LID_NEIG) * u - np.sin(LID_NEIG) * w, np.sin(LID_NEIG) * u + np.cos(LID_NEIG) * w
    return np.maximum(*[np.hypot(p - k[0], q - k[1]) - k[2] for k in (LID_O, LID_U)])


def _lidspalt():
    a = AUGE
    return f.Form(lambda P: np.maximum(lidabstand(P), (a[0] + 0.4) - P[:, 0]), a - 3.0, a + 3.0)


def rumpf_form(ohne_relief=False):
    h = spanten(LEIB, rund=6)
    h = h.plus(spiegel(f.ellipsoid((9.0, -41.5, 48), (7.5, 8.0, 9.5))), 6)              # Bug
    return relief(h, MUSKELN, ab=3.0, spiel=4)


def zitzen():
    return spiegel(f.vereinen(*[f.schlauch([(6.2, y, 31.0), (6.6, y, 26.6 + 0.012 * (y - 3) ** 2 * 0.5)], [1.5, 0.75]) for y in (-14, -2, 10, 22)]))


def haut_form(einfach=False):
    v, hv = vorderbein(einfach)
    h, hh = hinterbein(einfach)
    r = rumpf_form(einfach).plus(spiegel(v), 5).plus(spiegel(h), 6)
    if not einfach:
        r = r.plus(zitzen(), 1.6)
    r = r.plus(K.in_welt(kopf_form(einfach)), 5.0)
    return r, spiegel(f.vereinen(hv, hh))


def ohr_punkte(nl=60, nb=64):
    """Linkes Hängeohr: breit, vom Kopf nach vorn über das Auge fallend, Muschel nach unten."""
    a = K.welt((6.2, 3.6, -0.6))
    return ohr_blatt(a, a + [6.6, -13.5, -13.0], v3(-0.30, 0.10, -0.95), [2.9, 4.2, 5.9, 6.6, 5.4, 3.4, 1.7, 0.3], [2.2, 1.35, 0.75, 0.5, 0.35], nl, nb, 0.55, (2.6, -2.6, 3.8))


# --- Schwanz: ein lockerer Kringel ---
def schwanz_mitte(t):
    t = np.asarray(t, float)
    w = 2 * np.pi * 1.15 * np.clip((t - 0.22) / 0.78, 0, 1)
    r = 2.5 * np.clip((t - 0.1) / 0.35, 0, 1)
    b = np.stack([np.interp(t, [0, .25, .6, 1], [0, 0.6, 1.2, 2.2]), np.interp(t, [0, .25, .6, 1], [58.0, 63.0, 64.6, 65.0]), np.interp(t, [0, .25, .6, 1], [64.0, 61.5, 57.5, 53.0])], -1)
    return b + np.stack([r * np.sin(w), r * 0.35 * (1 - np.cos(w)), -r * (1 - np.cos(w)) * 0.8 + 0 * w], -1)


def schwanz_dick(t):
    return np.interp(t, [0, 0.15, 0.4, 0.8, 0.93, 1.0], [2.1, 1.35, 1.0, 0.72, 0.7, 0.35])


# --- Borstenkamm ---
def kamm_hoehe(y):
    return np.interp(y, [-62, -56, -44, -25, 0, 25, 40, 46], [0.8, 2.2, 3.2, 3.2, 2.5, 1.9, 1.3, 0.5])
