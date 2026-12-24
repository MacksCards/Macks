"""Das Schaf unter der Wolle: Maße und Hautform nach dem wirklichen Tier (Landschaf, Widerrist etwa 66 cm).

Alles hier ist in ZENTIMETERN gedacht (x = links, y = hinten, z = oben, Boden z = 0) und wird erst am Ende mit CM in
Modelleinheiten umgerechnet. So lassen sich die Maße mit echten Tieren vergleichen.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from lib import formen as f, szene
import schnell  # noqa: F401  (macht das Rechnen der Formen schneller)

CM = 0.0060          # 1 cm = 0,006 Modelleinheiten (Mensch 1,0 = 1,75 m; das Schaf ist einen Hauch größer als echt)
v3 = lambda *a: np.array(a, float)  # noqa: E731

# --- Gelenke (linke Seite) ---
VORN = [v3(4.6, -15.5, 62.0), v3(8.6, -31.0, 45.0), v3(7.6, -19.5, 37.0), v3(7.2, -21.8, 20.6), v3(7.2, -20.6, 8.6), v3(7.2, -26.6, 0.4)]
HINTEN = [v3(7.6, 20.5, 51.0), v3(10.0, 12.5, 38.0), v3(7.4, 30.4, 23.4), v3(7.4, 28.6, 8.8), v3(7.4, 22.6, 0.4)]
MITTE = dict(huefte=(22.0, 56.0), ruecken=(8.0, 57.5), brust=(-10.0, 57.0), hals=(-23.5, 51.0), hals2=(-36.0, 62.0), kopf=(-49.0, 73.0), maul=(-66.0, 56.5), schwanz=(37.0, 59.5), schwanzspitze=(43.0, 35.0))

# --- Kopf: eigene Achsen. u = vom Genick zur Nase, w = nach oben aus der Stirn heraus, x = links ---
KOPF0 = v3(0, -50.0, 74.5)
NEIG = np.radians(47)
KU = v3(0, -np.cos(NEIG), -np.sin(NEIG))
KW = v3(0, -np.sin(NEIG), np.cos(NEIG))
KM = np.stack([v3(1, 0, 0), KU, KW])      # Zeilen: x, u, w


def kopf_zu_welt(q):
    return KOPF0 + np.asarray(q, float) @ KM


def welt_zu_kopf(P):
    return (P - KOPF0) @ KM.T


AUGE = v3(4.32, 9.5, 0.55)     # Mitte des Augapfels (Kopf-Achsen)
AUGE_R = 1.7
OHR = v3(4.6, 3.2, 0.3)       # Ansatz des Ohrs


def _spiegel(form, weich=0.0):
    return form.gespiegelt(weich)


def _ebenen(mitte, liste, rund):
    """Körper aus weich geschnittenen Ebenen: liste = (Punkt, Richtung nach außen)."""
    L = [(np.asarray(p, float), np.asarray(n, float) / np.linalg.norm(n)) for p, n in liste]

    def g(P):
        d = np.full(len(P), -1e3)
        for p, n in L:
            d = -f._weich_min(-d, -((P - p) @ n), rund)
        return d
    c = np.asarray(mitte, float)
    return f.Form(g, c - 7, c + 7)


def kopf_form(einfach=False):
    """einfach = Grundlage der leichten Fassung: ohne feine Schlitze, mit eingebautem Augapfel.
    Schädel mit Ramsnase, Kaumuskel, Augenbogen, Maul und Nüstern (in Kopf-Achsen). Ohren und Augäpfel extra."""
    k, e, s = f.knochen, f.ellipsoid, f.schlauch
    # Hirnschädel, Stirn und der gewölbte Nasenrücken
    h = e((0, 4.2, -1.9), (4.6, 5.6, 4.6))
    h = h.plus(e((0, 8.2, 0.1), (3.9, 4.6, 2.9)), 3.0)
    nase = s([(0, 6.5, -0.4), (0, 11.5, 0.15), (0, 16.0, -0.5), (0, 19.8, -1.95), (0, 22.4, -3.4)], [2.6, 2.4, 2.15, 1.95, 1.75])
    h = h.plus(nase, 2.6)
    # Oberkiefer: seitlich flach abfallend, zum Maul schmaler
    h = h.plus(_spiegel(s([(2.0, 8.5, -4.0), (2.0, 13.5, -4.0), (1.5, 18.0, -4.3), (1.15, 21.6, -4.8)], [2.3, 2.05, 1.9, 1.8]), 1.0), 2.4)
    # Kaumuskel und Kieferwinkel, Wange bis zum Maulwinkel (kein Loch zwischen Ober- und Unterkiefer)
    h = h.plus(_spiegel(e((2.75, 6.6, -5.6), (1.65, 4.3, 4.0), [('x', 14)])), 2.2)
    h = h.plus(_spiegel(s([(1.7, 7.5, -6.4), (1.75, 12.5, -6.5), (1.35, 17.5, -6.2)], [2.3, 2.0, 1.6])), 1.4)
    uk = s([(0, 6.5, -8.6), (0, 12.0, -8.5), (0, 17.0, -7.8), (0, 21.6, -7.1)], [1.8, 1.65, 1.45, 1.3])
    uk = uk.plus(_spiegel(s([(2.5, 5.0, -8.2), (1.9, 11.0, -8.1), (1.0, 17.5, -7.5)], [1.35, 1.15, 1.05])), 1.2)
    h = h.plus(uk, 2.0)
    # Maul: Oberlippe mit Spalt, Unterlippe, Kinn
    h = h.plus(_spiegel(e((1.05, 22.7, -4.45), (1.65, 2.15, 1.75))), 1.4)
    h = h.plus(_spiegel(e((0.7, 21.9, -6.95), (1.35, 1.9, 1.0))), 1.3)
    h = h.plus(e((0, 19.6, -7.8), (1.5, 2.0, 1.05)), 1.6)
    # Jochbogen und Augenbogen
    h = h.plus(_spiegel(s([(2.5, 16.5, -3.2), (3.5, 13.4, -2.5), (4.1, 10.8, -1.8), (4.4, 7.6, -1.8), (4.5, 4.6, -2.3)], [0.35, 0.75, 0.95, 0.95, 0.8])), 1.3)
    h = h.plus(_spiegel(s([(3.1, 11.8, 1.25), (3.65, 10.0, 1.95), (3.9, 7.8, 1.85), (3.8, 6.0, 0.7)], [0.4, 0.68, 0.74, 0.7])), 1.4)
    # Übergang vom Auge zur Nase: Tränenbein füllt die Stufe vor der Augenhöhle, läuft sanft in den Nasenrücken aus
    h = h.plus(_spiegel(s([(3.0, 9.0, 0.3), (2.85, 12.2, -0.55), (2.35, 15.5, -1.5), (1.7, 18.8, -2.6)], [1.55, 1.5, 1.4, 1.25])), 2.2)
    # Augenhöhle: erst Lidwulst um den Augapfel, dann Spalt hineinschneiden
    a = AUGE
    h = h.plus(_spiegel(e(a, (AUGE_R + 0.30, AUGE_R + 0.60, AUGE_R + 0.36))), 1.0)
    h = h.plus(_spiegel(e(a, AUGE_R)), 0.15) if einfach else h.minus(_spiegel(_lidspalt()), 0.16)
    # Mulde an der Schläfe, Ohrwurzel
    h = h.minus(_spiegel(e((5.7, 5.2, 0.9), (1.1, 1.6, 1.0))), 1.6)
    h = h.plus(_spiegel(k((3.3, 3.5, -0.4), OHR + [0.75, -0.05, 0.1], 1.75, 1.15)), 1.1)
    # Tränengrube vor dem inneren Augenwinkel und Mulde unter dem Jochbogen
    h = h.minus(_spiegel(s([(4.2, 12.4, -0.9), (3.85, 14.4, -1.5)], [0.25, 0.12])), 1.4)
    h = h.minus(_spiegel(s([(4.75, 11.5, -4.6), (4.45, 14.5, -4.9), (3.9, 17.0, -5.0)], [0.35, 0.4, 0.15])), 1.7)
    # Rinne zwischen Nasenbein und Oberkiefer
    h = h.minus(_spiegel(s([(4.25, 14.5, -2.6), (3.75, 17.2, -3.0), (3.3, 19.6, -3.3)], [0.12, 0.2, 0.1])), 1.7)
    if einfach:
        return h.plus(_spiegel(s([(0.85, 23.9, -3.2), (1.6, 23.3, -2.75), (2.05, 22.0, -2.7)], [0.45, 0.55, 0.35])), 1.3)
    # Maulspalte: läuft vom Lippenrand schräg nach hinten oben
    ohne = h
    lin = [(0.0, 25.5, -5.95), (1.2, 24.6, -6.0), (9, 23.2, -5.98), (9, 21.8, -5.85), (9, 20.2, -5.62), (9, 18.6, -5.25)]
    lin = [p if p[0] < 9 else (_seite(ohne, p[1], p[2]) - 0.05, p[1], p[2]) for p in lin]
    h = h.minus(_spiegel(s(lin, [0.2, 0.2, 0.2, 0.18, 0.15, 0.05])), 0.4)
    # Nüstern: weicher Wulst, darin ein kommaförmiger Schlitz
    h = h.plus(_spiegel(s([(0.85, 23.9, -3.2), (1.6, 23.3, -2.75), (2.05, 22.0, -2.7)], [0.5, 0.62, 0.4])), 1.3)
    h = h.minus(_spiegel(s([(0.62, 24.95, -3.75), (1.25, 24.55, -3.25), (1.95, 23.6, -2.9), (2.5, 22.3, -2.95)], [0.30, 0.50, 0.40, 0.12])), 0.35)
    # Spalt in der Oberlippe
    h = h.minus(s([(0, 25.35, -3.9), (0, 25.1, -5.5)], [0.14, 0.2]), 0.5)
    return h


def _seite(form, u, w):
    """Wie weit außen (x) liegt die Oberfläche an dieser Stelle?"""
    x = np.linspace(0.2, 7, 400)
    d = form.f(np.stack([x, np.full(400, u), np.full(400, w)], 1))
    return float(x[np.nonzero(d < 0)[0].max()])


LID_NEIG = np.radians(-7)          # Längsachse der Lidspalte gegen die Kopfachse (vorn etwas tiefer)
LID_ACHSE = v3(0, np.cos(LID_NEIG), -np.sin(LID_NEIG))       # um diese Achse (Kopf-Achsen) dreht sich das Oberlid
LID_O, LID_U = (-0.10, -1.24, 2.24), (0.05, 1.06, 2.06)      # Kreise für Ober- und Unterkante: Mitte p, q und Halbmesser


def lidabstand(P):
    """Abstand zur Lidkante in der Seitenansicht (cm, Kopf-Achsen): innen (Auge sichtbar) negativ."""
    u, w = P[:, 1] - AUGE[1], P[:, 2] - AUGE[2]
    p, q = np.cos(LID_NEIG) * u - np.sin(LID_NEIG) * w, np.sin(LID_NEIG) * u + np.cos(LID_NEIG) * w
    return np.maximum(*[np.hypot(p - k[0], q - k[1]) - k[2] for k in (LID_O, LID_U)])


def lidkante(oben, unten):
    """Punkte (u, w) der Lidkante, vom hinteren Winkel über oben zum vorderen und unten zurück."""
    p = np.linspace(-3, 3, 2001)
    o = LID_O[1] + np.sqrt(np.maximum(LID_O[2] ** 2 - (p - LID_O[0]) ** 2, 0))
    n = LID_U[1] - np.sqrt(np.maximum(LID_U[2] ** 2 - (p - LID_U[0]) ** 2, 0))
    i = np.nonzero(o > n)[0]
    a, b = p[i[0]], p[i[-1]]
    s = lambda n_: (1 - np.cos(np.linspace(0, np.pi, n_ + 2))) / 2  # noqa: E731
    P = np.concatenate([a + (b - a) * s(oben)[:-1], b + (a - b) * s(unten)[:-1]])
    Q = np.concatenate([np.interp(P[:oben + 1], p, o), np.interp(P[oben + 1:], p, n)])
    c, d = np.cos(LID_NEIG), np.sin(LID_NEIG)
    return np.stack([c * P + d * Q + AUGE[1], -d * P + c * Q + AUGE[2]], 1)


def _lidspalt():
    """Mandelförmige Öffnung der Lider: Schnittmenge aus zwei großen Kugeln, längs leicht schräg nach vorn unten."""
    a = AUGE
    aussen = f.Form(lambda P: (a[0] + 0.55) - P[:, 0], a - 3, a + 3)
    s = f.Form(lidabstand, a - 3, a + 3)
    return f.Form(lambda P: np.maximum(s.f(P), aussen.f(P)), a - 3, a + 3)


def _hals():
    k = f.schlauch
    h = k([(0, -19.0, 50.0), (0, -28.5, 56.5), (0, -39.0, 64.5), (0, -47.0, 70.5)], [10.0, 7.8, 6.0, 5.1])
    # Hals ist höher als breit: Ober- und Unterseite betonen
    h = h.plus(k([(0, -21.0, 60.5), (0, -33.0, 66.3), (0, -45.5, 73.0)], [4.5, 3.7, 3.4]), 3.0)
    return h.plus(k([(0, -30.5, 47.5), (0, -39.0, 54.5), (0, -48.0, 63.0)], [5.0, 3.9, 3.2]), 3.0)


def rumpf_form():
    """Brustkorb, Bauch, Kruppe (hinten leicht höher), Vorbrust und Hals – ohne Beine."""
    from scipy.interpolate import PchipInterpolator as Pc
    #         y      halbe Breite, oben, unten, Lage der dicksten Stelle (0 unten .. 1 oben), Kantigkeit
    T = np.array([
        [-34, 7.0, 57.0, 41.0, 0.45, 2.2],
        [-28, 9.4, 61.5, 37.5, 0.45, 2.2],
        [-18, 10.6, 65.5, 34.0, 0.45, 2.2],
        [-8, 12.2, 64.2, 32.5, 0.45, 2.2],
        [4, 13.6, 63.0, 31.0, 0.42, 2.3],
        [15, 13.0, 63.6, 33.0, 0.47, 2.3],
        [24, 11.4, 64.0, 38.0, 0.52, 2.3],
        [32, 9.4, 61.0, 43.0, 0.52, 2.2],
        [38, 7.0, 56.5, 46.0, 0.5, 2.1]])
    F = [Pc(T[:, 0], T[:, i]) for i in range(1, 6)]

    def g(P):
        y = np.clip(P[:, 1], -34, 38)
        b, o, u, m, n = (q(y) for q in F)
        c = u + (o - u) * m
        h = np.where(P[:, 2] > c, o - c, c - u)
        k = ((np.abs(P[:, 0]) / b) ** n + (np.abs(P[:, 2] - c) / h) ** n) ** (1 / n)
        d = (k - 1) * np.minimum(b, h)
        e = np.maximum(P[:, 1] - 33.0, -30.0 - P[:, 1])
        return -f._weich_min(-d, -e, 9.0)
    r = f.Form(g, (-15, -36, 28), (15, 40, 68))
    return r.plus(f.ellipsoid((0, -29, 46), (8.0, 7.5, 9.5)), 5).plus(_hals(), 7)


def _klaue(x0, y0, z0, s, laenge=1.0):
    """Eine Klaue (halber Paarhuf). s = +1 außen, −1 innen; x0/y0 = Mitte des Hufs, z0 = Boden."""
    b = 1.95
    innen, aussen = x0 + s * 0.16, x0 + s * (0.16 + b)
    vorn, hinten = y0 - 3.1 * laenge, y0 + 2.9
    p = [((0, 0, z0), (0, 0, -1)),
         ((innen, y0, z0), (-s, -0.05, 0.02)),
         ((aussen, y0, z0), (s, 0.0, 0.16)),
         ((aussen, y0 - 0.9, z0), (s, -0.75, 0.2)),
         ((x0 + s * 0.6, vorn, z0), (0.10 * s, -1, 0.92)),
         ((x0, hinten, z0), (0, 1, 0.05)),
         ((x0, y0 - 1.2, z0 + 3.9), (0, 0.42, 1))]
    return _ebenen((x0 + s, y0, z0 + 2), p, 0.55)


def _fuss(einfach, fessel, spitze):
    """Fessel, zwei Zehen, Paarhuf und Afterklauen an die Röhre setzen. fessel = Gelenk, spitze = Hufspitze."""
    k, e = f.knochen, f.ellipsoid
    x, y, z = fessel
    hy = spitze[1] + 3.0
    g = e((x, y + 0.1, z), (1.85, 1.95, 1.7))
    haut = None
    for s in (1, -1):
        zeh = f.schlauch([(x + s * 0.72, y - 0.2, z - 0.6), (x + s * 0.98, (y + hy) / 2 + 0.3, z * 0.60), (x + s * 1.12, hy + 0.15, 3.7)], [1.12, 0.90, 0.98])
        haut = zeh if haut is None else haut.plus(zeh, 0.35)
        haut = haut.plus(e((x + s * 1.05, hy + 1.6, 2.9), (0.95, 1.1, 1.3)), 0.8)  # weicher Ballen
    g = g.plus(haut, 1.0)
    # Kronrand: kleiner Wulst über dem Horn
    for s in (1, -1):
        g = g.plus(e((x + s * 1.12, hy + 0.1, 3.75), (0.98, 1.6, 0.5), [('x', -18)]), 0.7)
        if not einfach:
            g = g.plus(k((x + s * 0.85, y + 1.9, z - 0.8), (x + s * 0.95, y + 2.05, z - 1.6), 0.62, 0.5), 0.35)  # Afterklaue
    huf = f.vereinen(_klaue(x, hy, 0.0, 1), _klaue(x, hy, 0.0, -1))
    if einfach:  # Spalt füllen: er kommt später als Bild auf die leichte Fassung
        huf = huf.plus(f.quader((x, hy + 0.3, 1.7), (0.5, 2.6, 1.5), 0.3).minus(f.halbraum((x, hy - 1.6, 0.4), (0, -1, 0.9), 50), 0.1), 0.3)
        g = g.plus(k((x, y - 0.3, z - 1), (x, hy + 0.5, 3.4), 1.2, 1.1), 0.6)
    else:       # Grund des Zehenspalts, etwas zurückgesetzt
        huf = huf.plus(f.quader((x, hy + 0.6, 1.6), (0.3, 2.3, 1.5), 0.2), 0.05)
    return g, huf


def vorderbein(einfach=False):
    """Linkes Vorderbein ab Schulter. Liefert (Haut, Huf)."""
    k, e, s = f.knochen, f.ellipsoid, f.schlauch
    o, b, el, ka, fe, sp = VORN
    h = k(o, b, 4.0, 4.2).plus(k(b, el, 4.4, 4.0), 3)
    h = h.plus(e(el + [0.0, 1.8, 0.3], (1.5, 1.7, 2.1)), 1.5)                                   # Ellenbogenhöcker
    # Unterarm: kräftiger Strecker vorn außen, Beuger hinten, zur Fußwurzel sehnig
    h = h.plus(s([el + [0.2, -0.6, 0], el + [0.35, -1.6, -5], el + [0.0, -1.7, -10.5], ka + [0, 0.1, 1.5]], [3.3, 2.65, 1.75, 1.6]), 2.0)
    h = h.plus(s([el + [-0.4, 1.0, -1.5], el + [-0.35, 0.8, -7], ka + [0, 1.0, 2.2]], [2.2, 1.7, 0.9]), 1.2)
    # Vorderfußwurzel: kastig, vorn flach, hinten das Erbsenbein
    h = h.plus(e(ka + [0, -0.25, 0.7], (2.3, 1.95, 2.2)), 0.7).plus(e(ka + [0, -0.1, -1.0], (1.95, 1.75, 1.3)), 0.7)
    h = h.plus(e(ka + [0.2, 2.0, 0.8], (0.8, 0.95, 1.3)), 0.6)
    # Röhre mit Beugesehne dahinter (Rinne dazwischen)
    h = h.plus(s([ka + [0, -0.45, -1.5], (ka + fe) / 2 + [0, -0.55, 0], fe + [0, -0.3, 1.2]], [1.25, 0.95, 1.3]), 0.6)
    h = h.plus(s([ka + [0, 1.45, -0.8], (ka + fe) / 2 + [0, 1.25, 0], fe + [0, 1.35, 1.0]], [0.75, 0.56, 0.95]), 0.22)
    h = h.plus(s([ka + [0, 0.5, -1.2], (ka + fe) / 2 + [0, 0.45, 0], fe + [0, 0.5, 1.2]], [0.72, 0.52, 0.7]), 0.35)       # Fesselträger dazwischen
    g, huf = _fuss(einfach, fe, sp)
    return h.plus(g, 0.9).dicker(0.14), huf


def hinterbein(einfach=False):
    """Linkes Hinterbein ab Hüfte. Liefert (Haut, Huf)."""
    k, e, s = f.knochen, f.ellipsoid, f.schlauch
    hu, kn, sg, fe, sp = HINTEN
    h = k(hu + [0, 1, 0], kn + [0, 1.5, 1.5], 8.0, 5.0)                                          # Oberschenkel
    h = h.plus(s([hu + [-0.5, 9.0, -1], hu + [0.4, 9.0, -9], (kn + sg) / 2 + [0, 2.5, 2.5]], [6.0, 5.0, 2.6]), 4)  # Hose (Keulenmuskel)
    h = h.plus(e(kn + [0, -0.6, 0.6], (2.9, 2.8, 3.3)), 2.0)                                      # Knie
    # Unterschenkel: oben fleischig, unten schmal
    h = h.plus(s([kn + [0, 1.0, -1.0], kn + [-0.8, 8.0, -5.6], sg + [0, -3.2, 3.4], sg + [0, -0.7, 0.9]], [4.1, 3.0, 1.75, 1.65]), 2.0)
    ferse = sg + [0, 2.8, 3.1]
    h = h.plus(s([kn + [-0.6, 13.0, -2.6], ferse + [0, -3.6, 4.2], ferse + [0, -0.1, 0.3]], [2.0, 0.85, 0.72]), 0.8)   # Achillessehne
    h = h.plus(s([kn + [-0.5, 11.0, -4.6], sg + [0, -0.4, 4.6], sg + [0, 0.9, 1.8]], [1.9, 0.75, 0.8]), 0.9)      # Haut zwischen Sehne und Schienbein
    # Sprunggelenk mit Fersenhöcker
    h = h.plus(s([ferse + [0, 0.25, 0.15], sg + [0, 1.7, 0.4], sg + [0, 0.8, -1.8]], [1.12, 1.4, 1.25]), 0.7)
    h = h.plus(e(sg + [0, -0.5, 0.1], (2.1, 1.85, 2.1)), 0.8)
    h = h.plus(s([sg + [0, 0.0, -1.8], (sg + fe) / 2 + [0, -0.5, 0], fe + [0, -0.3, 1.2]], [1.3, 0.98, 1.32]), 0.7)
    h = h.plus(s([sg + [0, 2.1, -1.0], (sg + fe) / 2 + [0, 1.4, 0], fe + [0, 1.35, 1.0]], [0.85, 0.58, 0.95]), 0.25)
    h = h.plus(s([sg + [0, 0.9, -1.4], (sg + fe) / 2 + [0, 0.55, 0], fe + [0, 0.5, 1.2]], [0.8, 0.54, 0.7]), 0.35)
    g, huf = _fuss(einfach, fe, sp)
    return h.plus(g, 0.9).dicker(0.14), huf


# Wollschwanz: Mittellinie (y, z), halbe Breite und halbe Dicke samt Wolle – hängt vor der Kruppe bis kurz über das Sprunggelenk
SCHWANZ = np.array([[32.5, 54.5, 2.4, 1.6], [38.0, 56.2, 3.5, 1.9], [42.0, 53.0, 4.9, 3.0], [42.8, 47.0, 5.2, 3.0], [42.4, 41.0, 4.8, 2.7], [41.4, 35.5, 3.7, 2.1], [40.4, 31.5, 2.1, 1.3]])


def schwanz_rohr(ringe, ecken, dick=1.0, bis=1.0, von=0.0):
    """Punktgitter der Schwanzoberfläche in cm: (ringe × ecken × 3). Die Naht liegt vorn, zum Körper hin."""
    K = f.kurve(np.c_[SCHWANZ[:, 0] * 0, SCHWANZ[:, :2]], 200)
    l = np.linspace(0, 1, 200)
    lk = np.linspace(0, 1, len(SCHWANZ))
    s = np.linspace(von, bis, ringe) if ringe > 4 else np.interp(np.arange(ringe), range(4), [von, 0.50, 0.78, bis])
    M = np.stack([np.interp(s, l, K[:, i]) for i in range(3)], 1)
    T = np.gradient(K, axis=0)
    T = np.stack([np.interp(s, l, T[:, i]) for i in range(3)], 1)
    T /= np.linalg.norm(T, axis=1)[:, None]
    q = np.cross(T, v3(1, 0, 0))                                          # quer zur Mittellinie, zeigt nach hinten
    q *= np.sign(q[:, 1:2] + 1e-9)
    w = np.arange(ecken) * 2 * np.pi / ecken - np.pi / 2
    a, b = np.interp(s, lk, SCHWANZ[:, 2]) * dick, np.interp(s, lk, SCHWANZ[:, 3]) * dick
    return M[:, None] + (a[:, None] * np.cos(w))[..., None] * v3(1, 0, 0) + (b[:, None] * np.sin(w))[..., None] * q[:, None]


# --- Ohr: gewölbtes Blatt als eigenes Netz mit Dicke ---
def ohr_punkte(nl, nb, dick=0.34, seite=1):
    """Ring-Netz des linken Ohrs in Kopf-Achsen: nl Ringe vom Ansatz zur Spitze, nb Punkte je Ring (oben rum, unten zurück).
    Das Ohr steht waagrecht zur Seite, leicht nach hinten und unten, die Öffnung zeigt nach vorn-unten."""
    t = np.linspace(0, 1, nl)
    L = 11.0
    # Mittellinie: zur Seite, in Welt-Achsen waagrecht, mit leichtem Hängen zur Spitze
    welt = np.stack([t * L * 0.97, 1.6 * t - 1.1 * t * t, 0.7 * t - 2.6 * t ** 2.2], 1)      # (links, hinten, oben)
    mitte = OHR + welt @ KM.T
    from scipy.interpolate import PchipInterpolator as Pc
    breit = Pc([0, 0.12, 0.3, 0.5, 0.72, 0.88, 0.96, 1], [1.15, 1.35, 2.1, 2.5, 2.05, 1.2, 0.6, 0.14])(t)
    woelb = Pc([0, 0.15, 0.4, 0.7, 1], [2.35, 1.9, 1.25, 0.85, 0.5])(t)                  # Halbwinkel der Rolle in rad
    vorn_unten = v3(0.10, -0.80, -0.59)                                                      # Richtung der Öffnung (Welt)
    d = np.gradient(welt, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    ringe = []
    for i in range(nl):
        n = vorn_unten - d[i] * (vorn_unten @ d[i])
        n /= np.linalg.norm(n)
        q = np.cross(d[i], n)                                                                 # quer über das Blatt
        a = np.linspace(-1, 1, nb // 2)
        w = woelb[i]
        r = breit[i] / max(np.sin(min(w, 1.5)), 0.3) if w < 1.5 else breit[i] * 1.05
        dk = dick * (0.55 + 0.45 * np.cos(a * 1.5)) * min(1, breit[i] / 0.8 + 0.12)
        bog = lambda rr: (np.sin(a * w) * rr)[:, None] * q + ((np.cos(w * 0.0) - np.cos(a * w)) * rr)[:, None] * n  # noqa: E731
        innen, aussen = bog(r - dk / 2), bog(r + dk / 2)
        # außen liegt der Ohrrücken (gegen die Öffnung)
        innen = innen + n * (dk / 2)[:, None]
        aussen = aussen - n * (dk / 2)[:, None]
        ringe.append(np.concatenate([aussen, innen[::-1]]) @ KM.T + mitte[i])
    R = np.array(ringe)
    if seite < 0:
        R = R * [-1, 1, 1]
    return R


def ohr_netz(name, nl=60, nb=64, seite=1):
    R = kopf_zu_welt(ohr_punkte(nl, nb, seite=seite).reshape(-1, 3)).reshape(nl, nb, 3) * CM
    ob = f.ringe(name, R, geschlossen_oben=True, geschlossen_unten=True)
    return f.aussen_richten(ob)


def in_welt(form):
    """Form aus Kopf-Achsen in Welt-Zentimeter drehen."""
    e = np.array([[x, y, z] for x in (form.unten[0], form.oben[0]) for y in (form.unten[1], form.oben[1]) for z in (form.unten[2], form.oben[2])])
    E = kopf_zu_welt(e)
    return f.Form(lambda P: form.f(welt_zu_kopf(P)), E.min(0), E.max(0))


def netz_cm(form, name, fein, symm=False):
    """Netz rechnen (fein in cm) und in Modelleinheiten umrechnen."""
    ob = f.zu_netz(form, name, fein, symm=symm)
    szene.setze_punkte(ob, szene.punkte(ob) * CM)
    return ob


def knochen_liste():
    """32 Knochen: Rumpf, zweigeteilter Hals, Kopf, Kiefer, Ohren, Schwanz, Flanken (Atmen) und vier Beine."""
    from lib import skelett
    m = {k: v for k, v in MITTE.items()}
    p = lambda k: v3(0, *m[k])  # noqa: E731
    K = [('huefte', None, p('huefte'), p('ruecken')),
         ('ruecken', 'huefte', p('ruecken'), p('brust')),
         ('brust', 'ruecken', p('brust'), p('hals')),
         ('hals', 'brust', p('hals'), p('hals2')),
         ('hals2', 'hals', p('hals2'), p('kopf')),
         ('kopf', 'hals2', p('kopf'), p('maul')),
         ('kiefer', 'kopf', kopf_zu_welt((0, 4.5, -5.5)), kopf_zu_welt((0, 22, -7.4))),
         ('schwanz', 'huefte', p('schwanz'), p('schwanzspitze'))]
    for s, x in (('l', 1), ('r', -1)):
        g = v3(x, 1, 1)
        a, b = kopf_zu_welt(OHR) * g, kopf_zu_welt(ohr_punkte(9, 16)[-1].mean(0)) * g
        K += [(f'lid_{s}', 'kopf', kopf_zu_welt(AUGE) * g, kopf_zu_welt(AUGE + [0, 3.0, 0]) * g), (f'ohr_{s}', 'kopf', a, b), (f'flanke_{s}', 'ruecken', v3(6, 2, 48) * g, v3(13, 2, 46) * g)]
        for namen, Q, w, e in ((('schulterblatt', 'oberarm', 'unterarm', 'roehre', 'huf'), VORN, 'brust', 'v'), (('oberschenkel', 'unterschenkel', 'roehre', 'huf'), HINTEN, 'huefte', 'h')):
            for i, n in enumerate(namen):
                K.append((f'{n}_{e}{s}', w, Q[i] * g, Q[i + 1] * g))
                w = f'{n}_{e}{s}'
    return [(n, e, a * CM, b * CM) for n, e, a, b in K]
