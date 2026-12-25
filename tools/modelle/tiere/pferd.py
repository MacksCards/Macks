"""Das Pferd: kräftiges Reitpferd (Widerrist 1,55 m) – Form nach dem wirklichen Tier, Maße in cm."""
from formbau import *

# --- Gelenke der linken Seite (oben → unten) ---
VORN = [v3(9.0, -42.0, 146.0), v3(16.0, -76.0, 110.0), v3(13.5, -50.0, 92.0), v3(12.4, -54.5, 48.5), v3(12.2, -54.0, 21.0), v3(12.2, -70.0, 0.4)]
HINTEN = [v3(12.5, 45.0, 126.0), v3(16.5, 27.0, 97.0), v3(13.4, 66.5, 57.5), v3(13.2, 64.5, 22.0), v3(13.2, 49.0, 0.4)]
MITTE = dict(huefte=(44.0, 134.0), ruecken=(16.0, 134.0), brust=(-34.0, 128.0), hals=(-62.0, 134.0), hals2=(-88.0, 157.0), kopf=(-111.0, 180.0), maul=(-155.0, 147.0))
SCHWANZ = [(74.0, 140.0), (86.0, 124.0), (88.0, 98.0), (87.0, 62.0)]     # Schweifrübe und Haar: drei Knochen

K = Kopf((0, -119.0, 190.0), 50)
AUGE = v3(8.7, 19.0, -4.6)
AUGE_R = 2.35

LEIB = [
    # oben y, z,    unten y, z,    Breite, Lage, oben, unten
    (79.0, 130.0, 80.0, 114.0, 9.0, .50, 2.0, 2.0),
    (72.5, 141.0, 73.0, 107.0, 16.5, .50, 2.0, 2.1),
    (61.0, 149.0, 63.0, 101.0, 22.5, .52, 2.0, 2.1),
    (48.0, 152.4, 49.0, 95.0, 26.5, .56, 2.05, 2.2),
    (34.0, 151.6, 36.0, 88.0, 27.5, .55, 2.05, 2.2),
    (20.0, 148.6, 22.0, 80.5, 28.5, .50, 2.05, 2.3),
    (5.0, 146.4, 6.0, 76.5, 29.5, .46, 2.1, 2.3),
    (-10.0, 146.2, -10.0, 75.0, 29.0, .45, 2.05, 2.3),
    (-25.0, 149.3, -26.0, 76.0, 26.8, .45, 1.85, 2.3),
    (-38.0, 153.9, -41.0, 78.5, 24.2, .42, 1.65, 2.3),
    (-48.0, 156.4, -57.0, 82.0, 22.8, .40, 1.6, 2.2),
    (-58.0, 161.4, -70.0, 88.5, 21.2, .42, 1.6, 2.1),
    (-69.0, 169.0, -79.5, 100.0, 18.2, .45, 1.65, 2.1),
    (-79.0, 176.6, -84.0, 113.0, 14.8, .45, 1.7, 2.1),
    (-89.0, 183.6, -88.5, 126.0, 12.2, .45, 1.75, 2.1),
    (-99.0, 189.4, -93.5, 138.5, 10.4, .47, 1.85, 2.1),
    (-109.0, 192.6, -99.0, 149.0, 9.3, .50, 1.95, 2.1),
    (-117.0, 192.4, -104.5, 158.5, 8.2, .50, 2.0, 2.0)]

# Muskeln und Rinnen (Seitenansicht y, z)
MUSKELN = [
    strang([(-40, 150), (-55, 131), (-71, 110)], (11, 14, 11), 2.03),                     # Schulterblatt
    strang([(-43, 149), (-57, 130), (-70, 114)], (3.0, 3.2, 2.8), 0.54),                 # Schulterblattgräte
    strang([(-34, 134), (-46, 116), (-52, 101)], (12, 14, 11), 2.70),                     # dreiköpfiger Oberarm
    strang([(-26, 142), (-34, 122), (-40, 102)], (4.5, 5.0, 4.5), -1.01),                # Rinne hinter der Schulter
    strang([(-66, 118), (-60, 104)], (6.0, 6.5), 1.08),                                   # Buggelenk
    strang([(-61, 128), (-67, 121), (-72, 114)], (3.2, 3.4, 3.0), -0.61),
    strang([(-58, 153), (-80, 154), (-102, 165)], (9, 9, 7), 1.08),                       # Halsmuskel oben
    strang([(-70, 126), (-86, 143), (-101, 161)], (5.0, 4.8, 4.2), 1.22),                 # Arm-Kopf-Muskel
    strang([(-79, 113), (-89, 131), (-101, 152)], (2.8, 2.6, 2.4), -1.49),                # Drosselrinne
    strang([(-62, 143), (-82, 158), (-100, 170)], (3.2, 3.2, 2.6), -0.54),
    strang([(25, 141), (29, 133)], (6.0, 6.5), 1.76),                                     # Hüfthöcker
    strang([(32, 147), (48, 141), (63, 130)], (10, 14, 12), 1.76),                        # Kruppenmuskel
    strang([(62, 137), (66, 116), (50, 92)], (10, 12, 11), 2.16),                         # Hosenmuskel
    strang([(55, 138), (58, 118), (46, 100)], (3.2, 3.6, 3.2), -1.01),
    strang([(71, 132), (72, 112), (62, 92)], (2.8, 3.2, 2.8), -0.81),
    strang([(30, 126), (28, 108)], (8, 9.5), 1.76),                                       # Kniefaltenmuskel
    strang([(15, 131), (19, 114), (17, 99)], (8, 10, 8), -2.29),                          # Flankengrube
    strang([(-24, 91), (-4, 84), (14, 86)], (3.0, 3.2, 2.6), -0.34),                     # Sporader
]


def _rippen(Y):
    """Die Rippen ahnt man nur."""
    y, z = Y[:, 0], Y[:, 1]
    s = np.sin((y + 0.32 * (z - 110)) * 2 * np.pi / 6.6)
    return 0.05 * s * weich(y, -22, -4) * weich(y, 16, 2) * weich(z, 84, 96) * weich(z, 134, 118)


def _adern(Y):
    return sum(q(Y) for q in ADERN)


ADERN = [strang([(-26, 93), (-8, 88), (8, 90), (18, 94)], (0.7, 0.7, 0.6, 0.4), 0.28), strang([(-58, 88), (-57, 74), (-54, 60)], (0.6, 0.6, 0.4), 0.25), strang([(46, 92), (55, 80), (61, 68)], (0.6, 0.6, 0.4), 0.25),
         strang([(-72, 128), (-84, 139), (-96, 156)], (0.9, 0.8, 0.6), 0.25)]


def _huf(x, spitze_y, hoehe=8.6):
    """Runder Huf: Vorderwand etwa 50 Grad, steilere Trachten, unten am breitesten."""
    L, B = 14.0, 6.35

    def g(P):
        z = np.clip(P[:, 2], 0, hoehe + 1)
        vorn, hinten = spitze_y + 0.80 * z, spitze_y + L + 0.32 * z
        c, l = (vorn + hinten) / 2, (hinten - vorn) / 2
        b = B - 0.17 * z
        y = (P[:, 1] - c) / l
        n = np.where(y > 0, 2.7, 2.05)
        k = (np.abs(P[:, 0] - x) ** n / b ** n + np.abs(y) ** n) ** (1 / n)
        d = (k - 1) * np.minimum(b, l)
        oben = P[:, 2] - (hoehe - 0.24 * (P[:, 1] - spitze_y - 7.0))           # Kronrand fällt nach hinten ab
        return -f._weich_min(f._weich_min(-d, -oben, 0.8), P[:, 2], 0.25)
    return f.Form(g, (x - B - 0.5, spitze_y - 0.5, -0.1), (x + B + 0.5, spitze_y + L + 4.5, hoehe + 2.5))


def _fuss(fe, sp, einfach):
    """Fesselgelenk, Fesselbeuge, Kronrand und Huf."""
    k, e, s = f.knochen, f.ellipsoid, f.schlauch
    x, y, z = fe
    kr = v3(x, sp[1] + 8.4, 9.4)                                                # Mitte des Kronrands
    g = e((x, y - 0.2, z), (3.55, 3.9, 3.7)).plus(e((x, y + 2.5, z - 0.4), (2.9, 2.3, 2.8)), 1.6)
    g = g.plus(s([(x, y - 0.6, z - 1.5), ((x, (y + kr[1]) / 2 - 0.5, (z + kr[2]) / 2 - 0.2)), kr + [0, 0.2, 0.4]], [3.1, 2.75, 3.7]), 1.6)
    g = g.plus(s([(x, y + 2.4, z - 2.5), kr + [0, 5.0, 0.2]], [1.8, 2.3]), 1.4)
    g = g.plus(e(kr + [0, 1.0, -0.6], (5.0, 5.6, 1.5), [('x', -10)]), 1.2)          # Kronwulst
    return g, _huf(x, sp[1])


def vorderbein(einfach=False):
    k, e, s = f.knochen, f.ellipsoid, f.schlauch
    o, b, el, ka, fe, sp = VORN
    h = s([el + [0.8, -6.0, 12.0], el + [0.6, -3.0, 0.0], el + [0.5, -4.2, -13], el + [-0.2, -5.4, -27], ka + [0, -0.8, 4.0]], [10.5, 9.0, 7.1, 5.0, 4.0])
    h = h.plus(s([el + [-0.6, 4.5, 6], el + [-0.4, 3.0, -8], el + [-0.6, 0.0, -22], ka + [0, 3.0, 5.5]], [6.0, 5.2, 3.7, 2.2]), 3.0)
    h = h.plus(e(el + [0.6, 7.0, 3.0], (3.2, 3.4, 4.2)), 3.0)                       # Ellenbogenhöcker
    h = h.plus(s([el + [4.6, -4.5, -2], el + [3.6, -6.2, -16], ka + [2.3, -1.6, 7]], [3.2, 2.6, 1.3]), 1.6)          # Zehenstrecker außen
    h = h.plus(s([el + [-3.6, -4.5, -2], el + [-3.6, -4.5, -18], ka + [-2.2, -1.0, 7]], [3.4, 2.5, 1.3]), 2.0)       # innen
    # Vorderfußwurzel: breit, vorn flach, hinten das Erbsenbein
    h = h.plus(e(ka + [0, -0.6, 1.6], (4.5, 3.9, 4.4)), 1.6).plus(e(ka + [0, -0.4, -2.6], (4.0, 3.4, 3.0)), 1.4)
    h = h.plus(e(ka + [0.4, 4.0, 2.0], (1.7, 1.9, 3.0)), 1.2)
    m = (ka + fe) / 2
    h = h.plus(s([ka + [0, -0.9, -3.5], m + [0, -0.9, 0], fe + [0, -0.6, 2.5]], [2.75, 2.3, 2.7]), 1.3)              # Röhrbein
    h = h.plus(s([ka + [0, 3.4, -2.0], m + [0, 3.1, 0], fe + [0, 2.9, 2.6]], [1.75, 1.45, 1.9]), 0.45)               # Beugesehnen
    h = h.plus(s([ka + [0, 1.2, -2.5], m + [0, 1.2, 0], fe + [0, 1.2, 2.6]], [1.7, 1.35, 1.7]), 0.7)
    g, huf = _fuss(fe, sp, einfach)
    return h.plus(g, 1.8).dicker(0.22), huf


def hinterbein(einfach=False):
    k, e, s = f.knochen, f.ellipsoid, f.schlauch
    hu, kn, sg, fe, sp = HINTEN
    fer = sg + [0, 7.4, 5.2]                                                       # Fersenhöcker
    h = s([hu + [1.5, 4, 0], (hu + kn) / 2 + [1.0, 6, -2], kn + [-0.5, 7, -2]], [16.0, 14.5, 10.5])
    h = h.plus(s([(12.5, 71, 122), (13.4, 70.5, 107), (13.8, 65, 93), (13.8, 61.5, 80)], [9.5, 10.0, 8.6, 5.4]), 6)             # Hosen
    h = h.plus(e(kn + [0.6, -0.5, 1.5], (6.6, 6.2, 7.6)), 5)                        # Knie
    h = h.plus(s([kn + [0, 3.5, -4], kn + [-1.0, 15.5, -13.5], sg + [0.4, -7.2, 12.0], sg + [0, -2.4, 4.5]], [9.6, 9.0, 5.6, 4.2]), 5)
    h = h.plus(s([(14.0, 45, 100), (14.2, 52, 89)], [11.5, 9.6]), 6)   # Unterschenkel
    h = h.plus(s([(13.9, 63, 86), (13.8, 69, 75), fer + [0, -0.6, 2.0]], [4.8, 2.4, 1.8]), 2.5)                        # Achillessehne
    h = h.plus(s([(13.9, 54, 80), (13.7, 64, 70), sg + [0, 3.0, 6.0]], [4.5, 1.9, 1.7]), 2.0)
    h = h.plus(s([(13.9, 57, 84), (13.7, 64, 73.5), sg + [0, 1.8, 8.0]], [4.6, 2.8, 2.4]), 2.5)                             # Haut vor der Sehne
    # Sprunggelenk
    h = h.plus(s([fer + [0, 0, 0.4], sg + [0, 5.0, 1.0], sg + [0, 3.4, -4.5]], [2.1, 2.7, 2.5]), 1.5)
    h = h.plus(e(sg + [0, -0.8, 0.5], (4.6, 4.2, 5.0)), 1.8).plus(e(sg + [0, 0.4, -4.0], (4.0, 3.7, 3.4)), 1.6)
    m = (sg + fe) / 2
    h = h.plus(s([sg + [0, -0.4, -5.0], m + [0, -0.8, 0], fe + [0, -0.6, 2.6]], [2.9, 2.45, 2.8]), 1.3)
    h = h.plus(s([sg + [0, 4.4, -4.0], m + [0, 3.3, 0], fe + [0, 2.9, 2.6]], [1.9, 1.5, 1.95]), 0.45)
    h = h.plus(s([sg + [0, 2.0, -4.5], m + [0, 1.3, 0], fe + [0, 1.2, 2.6]], [1.8, 1.4, 1.75]), 0.7)
    g, huf = _fuss(fe, sp, einfach)
    return h.plus(g, 1.8).dicker(0.22), huf


SCHAEDEL = [
    # oben u, w,  unten u, w,  Breite, Lage, oben, unten
    (-3.5, -4.0, -1.0, -13.0, 4.5, .55, 2.0, 2.0),
    (0.0, -0.8, 2.0, -17.5, 6.4, .62, 2.0, 2.0),
    (5.0, 1.0, 6.0, -22.5, 7.6, .66, 2.1, 1.9),
    (11.0, 1.7, 11.5, -25.4, 8.7, .68, 2.3, 1.9),
    (17.0, 1.5, 17.5, -24.8, 9.2, .70, 2.6, 1.9),
    (23.0, 0.9, 23.5, -21.6, 8.6, .70, 2.7, 1.9),
    (29.0, 0.3, 29.5, -18.2, 7.2, .64, 2.7, 2.0),
    (35.0, -0.1, 35.5, -15.6, 6.0, .58, 2.6, 2.1),
    (41.0, -0.4, 41.5, -14.4, 5.4, .54, 2.5, 2.2),
    (47.0, -0.8, 47.5, -14.0, 5.4, .52, 2.4, 2.3),
    (52.0, -1.5, 52.5, -13.9, 5.8, .52, 2.3, 2.3),
    (56.0, -2.8, 56.0, -13.4, 5.7, .52, 2.2, 2.3),
    (60.2, -5.4, 59.2, -12.3, 4.4, .52, 2.1, 2.1)]


def kopf_form(einfach=False):
    """Kopf in Kopf-Achsen: trockener Schädel, große Ganaschen, Jochleiste, weite Nüstern, weiche Lippen."""
    e, s = f.ellipsoid, f.schlauch
    h = spanten(SCHAEDEL, rund=2.5)
    h = relief(h, [
        strang([(8, -9), (13, -15), (15, -20)], (7, 8, 5.5), 1.3),                      # Ganasche (Kaumuskel)
        strang([(19, -9.4), (27, -8.0), (34, -7.4)], (1.4, 1.3, 1.0), 0.95),            # Jochleiste
        strang([(20, -13.5), (30, -11.5), (40, -9.5)], (2.2, 2.4, 1.6), -0.9),          # darunter eingefallen
        strang([(24, -3.0), (33, -3.4), (44, -4.2)], (1.8, 2.0, 1.6), -0.6),            # neben dem Nasenbein
        strang([(14.0, -0.6), (10, -2.6)], (3.6, 3.4), -0.8),                           # Schläfengrube
        strang([(8, -5.0), (15, -7.6), (21, -8.6)], (1.7, 1.6, 1.3), 0.8),              # Jochbogen
        strang([(26, -9.5), (33, -11.5), (40, -10.5)], (0.45, 0.45, 0.35), 0.32),       # Gesichtsader
    ], ab=2.4, spiel=2.5)
    # Maul: Oberlippe, Unterlippe, Kinn
    h = h.plus(spiegel(e((2.3, 56.6, -8.2), (3.4, 4.2, 3.8))), 2.5)
    h = h.plus(spiegel(e((1.6, 55.6, -12.6), (2.8, 3.8, 1.8))), 2.0)
    h = h.plus(e((0, 51.6, -13.8), (3.2, 3.6, 1.8)), 3.0)
    # Augenbogen und Lidwulst
    a = AUGE
    h = h.plus(spiegel(s([(6.6, 22.8, -1.7), (7.9, 20.0, -0.9), (8.2, 17.0, -1.1), (7.6, 14.6, -2.4)], [0.8, 1.25, 1.3, 1.1])), 2.0)
    h = h.plus(spiegel(e(a - [0.15, 0, 0], (AUGE_R + 0.35, AUGE_R + 0.95, AUGE_R + 0.55))), 1.4)
    if einfach:
        h = h.plus(spiegel(e(a, AUGE_R)), 0.2)
    else:
        h = h.minus(spiegel(_lidspalt()), 0.22)
    # Nüstern: großer weicher Rand, kommaförmige Öffnung
    h = h.plus(spiegel(s([(2.3, 57.6, -4.4), (4.3, 56.6, -4.4), (5.5, 54.2, -5.2), (5.5, 52.6, -6.8)], [0.9, 1.05, 1.0, 0.7])), 2.0)
    h = h.plus(spiegel(s([(2.8, 58.0, -7.6), (4.8, 56.4, -8.4), (5.6, 54.0, -8.0)], [0.8, 0.9, 0.6])), 2.0)
    # Ohrwurzel
    h = h.plus(spiegel(f.knochen((3.6, 4.5, -4.0), (4.6, 1.6, 0.6), 3.0, 2.3)), 2.2)
    if not einfach:
        h = h.minus(spiegel(nuester()), 0.5)
        ohne = h
        lin = [(0.0, 61.4, -11.0), (2.2, 60.4, -11.1)] + [(float(aussen(ohne, u, w)[0]) - 0.1, u, w) for u, w in ((57.4, -11.2), (54.4, -11.1), (51.4, -10.7), (48.8, -10.2))]
        h = h.minus(spiegel(s(lin, [0.35, 0.38, 0.36, 0.32, 0.26, 0.10])), 0.6)
    return h


def nuester():
    return f.schlauch([(3.1, 59.8, -6.8), (4.8, 58.2, -5.8), (6.2, 56.1, -5.8), (6.6, 54.3, -6.6)], [0.75, 1.15, 0.95, 0.35])


# Lidspalte: Schnittmenge zweier Kreise in der Seitenansicht (Mitte p, q und Halbmesser), leicht gegen die Kopfachse gedreht
LID_NEIG = np.radians(-6)
LID_O, LID_U = (-0.15, -1.35, 2.75), (0.10, 1.75, 3.05)


def lidabstand(P):
    u, w = P[:, 1] - AUGE[1], P[:, 2] - AUGE[2]
    p, q = np.cos(LID_NEIG) * u - np.sin(LID_NEIG) * w, np.sin(LID_NEIG) * u + np.cos(LID_NEIG) * w
    return np.maximum(*[np.hypot(p - k[0], q - k[1]) - k[2] for k in (LID_O, LID_U)])


def _lidspalt():
    a = AUGE
    s = f.Form(lidabstand, a - 3.5, a + 3.5)
    return f.Form(lambda P: np.maximum(s.f(P), (a[0] + 0.6) - P[:, 0]), a - 3.5, a + 3.5)


def rumpf_form(ohne_relief=False):
    h = spanten(LEIB, rund=7)
    # Brustmuskeln vorn: zwei Wülste mit Furche, Vorbrust
    h = h.plus(spiegel(f.ellipsoid((8.0, -71.5, 104), (9.0, 9.0, 13.5))), 8)
    h = h.plus(spiegel(f.ellipsoid((15.5, -65, 114), (7.0, 9.5, 12.0))), 8)
    return relief(h, MUSKELN if ohne_relief else MUSKELN + [_rippen, _adern], ab=4.0, spiel=4)


def haut_form(einfach=False):
    """Ganze Haut ohne Ohren und Hufe, dazu die Hufe: (Haut, Hufe)."""
    v, hv = vorderbein(einfach)
    h, hh = hinterbein(einfach)
    r = rumpf_form(einfach).plus(spiegel(v), 7).plus(spiegel(h), 9)
    if not einfach:
        r = relief(r, [strang([(23, 104), (27, 100)], (3.5, 4.0), 0.5)], ab=6, spiel=1)
    return r.plus(K.in_welt(kopf_form(einfach)), 4.0), spiegel(f.vereinen(hv, hh))


def ohr_punkte(nl=60, nb=64):
    """Linkes Ohr in Weltachsen: spitz, aufrecht, Muschel nach vorn-außen."""
    a = K.welt((4.5, 1.9, -1.2))
    return ohr_blatt(a, a + [2.3, -4.2, 18.5], v3(0.50, -0.86, 0.05), [1.7, 2.3, 3.2, 3.5, 2.7, 1.5, 0.75, 0.15], [2.75, 2.2, 1.45, 1.15, 0.8], nl, nb, 0.5, (0.9, 1.0, 0))


# --- Sattel, Decke, Zaumzeug ---
SITZ = [
    # oben y, z,   unten y, z,   Breite, Lage, oben, unten
    (-36.5, 160.0, -34.0, 152.0, 4.5, .5, 2.0, 2.0),
    (-34.6, 164.2, -31.5, 151.5, 6.5, .45, 2.0, 2.0),
    (-30.0, 162.0, -28.0, 150.5, 8.5, .42, 2.0, 2.2),
    (-24.0, 156.6, -23.0, 149.0, 11.0, .42, 2.3, 2.2),
    (-15.0, 153.6, -14.5, 147.5, 14.5, .45, 2.5, 2.2),
    (-5.0, 153.6, -5.0, 147.0, 17.5, .48, 2.5, 2.2),
    (4.0, 156.0, 4.0, 147.5, 18.8, .52, 2.5, 2.2),
    (10.5, 161.0, 11.5, 149.0, 18.6, .55, 2.5, 2.2),
    (15.0, 163.4, 17.0, 150.5, 17.0, .55, 2.3, 2.2),
    (18.6, 160.2, 19.5, 152.5, 13.0, .55, 2.0, 2.0)]
SITZPUNKT = v3(0, -10.0, 153.6)                    # tiefste Stelle des Sitzes: hier sitzt der Reiter
BUEGEL = v3(39.5, -20.0, 76.5)                     # Trittfläche des Steigbügels (links)
ZUEGEL = v3(0, -35.5, 166.0)                       # hier liegen die Zügel über dem Sattelknopf


def _flach(mitte, halb, rund, neig=0.0):
    """Gerundetes Rechteck in der Seitenansicht (y, z), geneigt."""
    c, h = np.asarray(mitte, float), np.asarray(halb, float) - rund
    a = np.radians(neig)

    def g(P):
        d = P[:, 1:] - c
        q = np.abs(np.stack([np.cos(a) * d[:, 0] + np.sin(a) * d[:, 1], -np.sin(a) * d[:, 0] + np.cos(a) * d[:, 1]], 1)) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - rund
    return g


decke_rand = _flach((-6.0, 150.0), (36.5, 48.0), 10.0)
blatt_rand = _flach((-20.5, 128.0), (13.5, 22.5), 8.0, 10)


def _schicht(leib, innen, aussen_, rand, kasten):
    m, h = (innen + aussen_) / 2, (aussen_ - innen) / 2
    lo, hi = np.asarray(kasten[0], float), np.asarray(kasten[1], float)
    return f.Form(lambda P: -f._weich_min(-(np.abs(leib.f(P) - m) - h), -rand(P), 0.5), lo, hi)


def decke_form(leib):
    """Schabracke: liegt auf dem Rücken, unten leicht gewellt, mit Borte."""
    def welle(P):
        return leib.f(P) - 0.55 * np.sin(P[:, 1] * 0.42 + 0.6) * weich(P[:, 2], 128, 104) - 0.22 * weich(-decke_rand(P), 5.0, 4.4) * weich(-decke_rand(P), 0.2, 0.9)
    return _schicht(f.Form(welle, leib.unten, leib.oben), 0.25, 1.35, decke_rand, ((-40, -45, 100), (40, 33, 160)))


def sattel_form(leib):
    """Sattel: hoher Vorder- und Hinterzwiesel, Sitz, Blätter mit Naht, Kissen."""
    sitz = spanten(SITZ, rund=1.5)
    kissen = _schicht(leib, 1.2, 4.6, _flach((-8.5, 158.0), (26.5, 20.0), 8.0), ((-32, -37, 134), (32, 20, 166)))
    blatt = _schicht(leib, 1.3, 2.7, blatt_rand, ((-40, -40, 102), (40, 0, 156)))
    return sitz.plus(kissen, 3.0), blatt


def gurt_form(leib):
    return _schicht(leib, 0.1, 0.95, _flach((-28.5, 90.0), (5.2, 26.0), 1.0), ((-34, -36, 70), (34, -22, 116)))


def riemen_weg(leib, lose=False):
    """Mittellinie des Bügelriemens: liegt auf dem Blatt; mit Reiter unten vom Fuß ausgestellt, ohne (lose) hängt er senkrecht."""
    z = np.linspace(140, 91, 26)
    x = aussen(leib, z * 0 - 18.5, z) + 3.4
    x = np.maximum.accumulate(x)
    if not lose:
        x = np.maximum(x, np.interp(z, [91, 112], [BUEGEL[0], 0]))
    return np.stack([x, np.interp(z, [91, 140], [-20.0, -17.0]), z], 1)


def buegel_form():
    """Steigbügel: Bogen aus Eisen mit breiter Trittfläche."""
    x, y, z = BUEGEL
    b = f.schlauch([(x - 5.8, y, z - 0.6), (x - 6.2, y, z + 4), (x - 4.4, y, z + 10), (x, y, z + 13.4), (x + 4.4, y, z + 10), (x + 6.2, y, z + 4), (x + 5.8, y, z - 0.6)], [0.75, 0.6, 0.55, 0.75, 0.55, 0.6, 0.75], teile=5)
    return b.plus(f.quader((x, y, z - 0.6), (6.0, 2.5, 0.55), 0.45), 0.5).plus(f.quader((x, y, z + 14.6), (1.7, 0.5, 1.1), 0.4), 0.4)


ZAUM = dict(backe=[(1.5, 2.5), (4.0, -3.5), (14.0, -11.2), (27.0, -11.8), (40.0, -10.8), (47.5, -10.6)], stirn=[(5.0, -5.0), (7.5, -1.0), (9.0, 3.0)],
            nase=[(36.0, 2.0), (36.6, -7.0), (37.5, -17.0)], kehle=[(3.0, -4.5), (5.5, -13.0), (11.0, -25.0)])
RING = v3(6.7, 49.4, -10.6)                        # Gebissring am Maulwinkel (Kopf-Achsen)


def zaum_form(kopf):
    """Riemen des Zaumzeugs, eng am Kopf (Kopf-Achsen)."""
    def g(P):
        Y = P[:, 1:]
        d = np.full(len(P), 99.0)
        for n, b in (('backe', 1.05), ('stirn', 1.05), ('nase', 1.15), ('kehle', 0.7)):
            L = f.kurve(np.c_[np.zeros(len(ZAUM[n])), ZAUM[n]], 20)[:, 1:]
            for i in range(19):
                a, e = L[i], L[i + 1]
                t = np.clip((Y - a) @ (e - a) / ((e - a) @ (e - a)), 0, 1)
                d = np.minimum(d, np.linalg.norm(Y - a - t[:, None] * (e - a), axis=1) - b)
        return -f._weich_min(-(np.abs(kopf.f(P) - 0.1) - 0.38), -d, 0.25)
    return f.Form(g, kopf.unten - 1, kopf.oben + 1)


def ring_form():
    a = np.linspace(0, 2 * np.pi, 17)
    r = f.schlauch(np.stack([RING[0] + 0.25 * np.cos(a), RING[1] + 2.9 * np.cos(a), RING[2] + 2.9 * np.sin(a)], 1), 0.42, teile=2)
    return r.plus(f.ellipsoid(RING - [0.4, 0.4, -0.2], (1.0, 1.2, 1.0)), 0.3)


def zuegel_weg(leib, n=40):
    """Mittellinie des linken Zügels: vom Gebissring am Hals entlang zum Sattelknopf, leicht durchhängend."""
    a = K.welt(RING + [0.7, 0.4, -2.2])
    L = f.kurve([a, (12.0, -122.0, 141.0), (15.0, -98.0, 143.5), (17.0, -74.0, 150.0), (11.0, -51.0, 160.5), (3.6, -39.6, 163.4), ZUEGEL + [0, 0.2, -0.8]], n)
    x = aussen(leib, L[:, 1], L[:, 2]) + 1.0
    L[4:-8, 0] = np.maximum(L[4:-8, 0], x[4:-8])
    for _ in range(4):
        L[1:-1] = (L[:-2] + 2 * L[1:-1] + L[2:]) / 4
    return L


# --- Mähne, Schopf, Schweif ---
KAMM = [(-110.0, 193.4), (-101.0, 190.6), (-90.0, 184.6), (-78.0, 176.4), (-66.0, 167.2), (-55.0, 160.2), (-47.0, 157.2)]
MAEHNE_LANG = (17.0, 24.0, 28.0, 28.0, 24.0, 17.0, 9.0)


class Maehne:
    """Fläche der Mähne auf der rechten Halsseite: s = 0..1 vom Genick zum Widerrist, t = 0..1 vom Kamm zur Spitze."""

    def __init__(self, leib):
        from scipy.interpolate import RegularGridInterpolator as G, PchipInterpolator as Pc
        y, z = np.arange(-124, -36, 2.0), np.arange(130, 198, 1.0)
        Y, Z = np.meshgrid(y, z, indexing='ij')
        A = aussen(leib, Y.ravel(), Z.ravel()).reshape(Y.shape)
        self.x = G((y, z), A, bounds_error=False, fill_value=0.0)
        k = f.kurve([(0, *q) for q in KAMM], 200)[:, 1:]
        q = np.linspace(0, 1, 200)
        self.ky, self.kz, self.l = Pc(q, k[:, 0]), Pc(q, k[:, 1]), Pc(np.linspace(0, 1, 7), MAEHNE_LANG)

    def __call__(self, s, t, ab, lang=1.0):
        """Punkt an (s, t) im Abstand ab von der Haut; t < 0 = noch auf der linken Seite des Kamms."""
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        L = self.l(np.clip(s, 0, 1)) * lang
        fall = np.maximum(t, 0) * L
        y = self.ky(s) - 0.10 * fall + 2.0 * np.maximum(t, 0) ** 2 * (s - 0.3)
        z0 = self.kz(s)
        z = z0 - np.maximum(fall - 1.5, 0) - np.abs(np.minimum(t, 0)) * 20
        x = self.x(np.stack([y, np.minimum(z, z0 - 0.8)], -1))
        bogen = np.clip(fall / 3.0, 0, 1)
        x = -(x + ab) * np.sqrt(bogen * (2 - bogen))
        z = z + ab * (1 - bogen) * 0.8
        links = np.clip(-t / 0.08, 0, 1)                                    # links fällt nur der Ansatz über den Kamm
        x = np.where(t < 0, (self.x(np.stack([y, np.minimum(z, z0 - 0.8)], -1)) + ab) * np.sqrt(links * (2 - links)), x)
        return np.stack([x, y, z], -1)


SCHWEIF = [(0, 63.0, 139.5), (0, 72.5, 139.5), (0, 80.5, 133.5), (0, 86.0, 120.0), (0, 88.5, 100.0), (0, 88.0, 72.0), (0, 84.5, 36.0)]


def schweif_mitte(t):
    L = f.kurve(SCHWEIF, 200)
    q = np.asarray(t) * 199
    i = np.clip(q.astype(int), 0, 198)
    return L[i] + (L[i + 1] - L[i]) * (q - i)[..., None]


def schweif_quer(t):
    """Querrichtung des Schweifs (y, z), senkrecht zur Mittellinie: oben nach oben, unten nach hinten."""
    t = np.asarray(t, float)
    d = schweif_mitte(np.clip(t + 0.02, 0, 1.08)) - schweif_mitte(np.clip(t - 0.02, 0, 1.06))
    q = np.stack([0 * t, -d[..., 2], d[..., 1]], -1)
    return q / np.linalg.norm(q, axis=-1)[..., None]


def schweif_dick(t):
    """Halbmesser: schmale Schweifrübe, unten voll."""
    return np.interp(t, [0, 0.10, 0.20, 0.36, 0.54, 0.72, 0.88, 1.0], [3.4, 3.3, 3.8, 5.4, 7.4, 8.4, 7.8, 5.8])


def schweif_locken(n=30):
    """Haarlocken des Schweifs: Winkel, Abstand von der Mitte (0..1), Ende (Anteil der Länge). Ungleich lang, außen kürzer."""
    rng = np.random.default_rng(23)
    w = np.arange(n) * 2.39996 + rng.normal(0, 0.12, n)
    r = np.sqrt(np.linspace(0.06, 0.92, n))
    return w, r, np.clip(rng.uniform(0.84, 1.10, n) - 0.10 * r, 0.76, 1.08)
