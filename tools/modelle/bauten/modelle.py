"""Die Gebäude selbst. Vorderseite (Eingang) = −y, Grundfläche 2 × 2 (Markt 3 × 3), Mitte = Nullpunkt, Boden z = 0.

Unter dem Boden geht jeder Sockel tiefer (Hang). Keine festen roten oder blauen Fahnen und Tücher: das sind Spielerfarben."""
import numpy as np
from .baukasten import Werk, ton, einheit

V3 = np.array
KALK = (0.99, 0.98, 0.95)
# Pflanzenfarben: Ocker (Wau), Nussbraun, Salbei, Naturleinen, Krapp stark verblichen (Rosenholz)
OCKER, NUSS, SALBEI, LEINEN, ROSE = ton('#c99a45'), ton('#8a6446'), ton('#8d9a72'), ton('#efe6d0'), ton('#bf8f78')


def ring(b, x0, x1, y0, y1):
    """Vier Hauswände gegen den Uhrzeigersinn: vorne, rechts, hinten, links."""
    return (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))


def garnstrang(b, x, y, z, lang, farbe, r=0.02):
    """Hängender Garnstrang: gedrehte Schlaufe."""
    b.dreh((x, y, z - lang), [(0.004, 0), (r * 1.1, lang * 0.12), (r * 1.25, lang * 0.4), (r * 0.8, lang * 0.8), (r * 0.35, lang)], 'garn', 7, farbe, v=(0.05, 0.95), unruhe=0.05)


def ballen(b, a, c, r, farbe):
    """Stoffballen: aufgerolltes Tuch mit sichtbarer Spirale am Ende."""
    a, c = V3(a, float), V3(c, float)
    b.rohr([a, c], r, 'tuch', 9, 1, farbe, v=(0.1, 0.8), deckel=False, unruhe=0.02)
    t = einheit(c - a)
    for e, n in ((a, -t), (c, t)):
        b.scheibe(e, r * 0.98, np.asarray(farbe) * 0.75, 'tuch', 9, n)
        b.scheibe(e + n * 0.001, r * 0.30, np.asarray(farbe) * 0.35, 'tuch', 6, n)


def webstuhl(b, x, y, winkel, farbe):
    """Webstuhl: Gestell, Kettbaum, gespannte Fäden, halb fertiges Tuch, Lade und Tritte."""
    with b.an(x, y, 0, winkel):
        w, l, h = 0.40, 0.42, 0.44
        for s in (-1, 1):
            for yy in (-l / 2, l / 2):
                b.balken((s * w / 2, yy, 0), (s * w / 2, yy, h), 0.032, farbe=1.5)
            for z in (0.10, 0.23, h - 0.01):
                b.balken((s * w / 2, -l / 2 - 0.02, z), (s * w / 2, l / 2 + 0.02, z), 0.026, farbe=1.5)
        for yy, z in ((-l / 2, h - 0.01), (l / 2, h - 0.01), (l / 2, 0.10)):
            b.balken((-w / 2, yy, z), (w / 2, yy, z), 0.026, farbe=1.5)
        q = w / 2 - 0.03
        b.rohr([(-w / 2 - .03, l / 2 - 0.03, 0.25), (w / 2 + .03, l / 2 - 0.03, 0.25)], 0.024, 'garn', 8, farbe=LEINEN, v=(0.2, 0.8))
        b.rohr([(-w / 2 - .03, -l / 2 + 0.02, 0.215), (w / 2 + .03, -l / 2 + 0.02, 0.215)], 0.028, 'tuch', 8, farbe=farbe, v=(0.2, 0.8))
        b.viereck((-q, -l / 2 + 0.03, 0.243), (q, -l / 2 + 0.03, 0.243), (q, 0.0, 0.25), (-q, 0.0, 0.25), 'tuch', (0, 2 * q), (0.05, 0.95), farbe, beidseitig=True)
        b.viereck((-q, 0.0, 0.25), (q, 0.0, 0.25), (q, l / 2 - 0.03, 0.273), (-q, l / 2 - 0.03, 0.273), 'garn', (0, 2 * q), (0.05, 0.95), LEINEN, beidseitig=True)
        # Lade und Schäfte hängen am oberen Querholz
        b.balken((-w / 2, 0.0, h - 0.015), (w / 2, 0.0, h - 0.015), 0.024, farbe=1.5)
        b.balken((-q, 0.0, 0.285), (q, 0.0, 0.285), 0.022, 0.03, farbe=1.7)
        for yy in (0.05, 0.085):
            b.viereck((-q, yy, 0.21), (q, yy, 0.21), (q, yy, 0.35), (-q, yy, 0.35), 'garn', (0, 2 * q * 1.7), (0.05, 0.95), 0.75, beidseitig=True)
            for z in (0.205, 0.355):
                b.balken((-q, yy, z), (q, yy, z), 0.013, farbe=1.6, enden=False)
        for s in (-1, 1):
            b.seil((s * q * 0.8, 0.0, 0.29), (s * q * 0.8, 0.0, h - .02), 0.003, teile=1)
        # Bank
        b.balken((-w / 2, -l / 2 - 0.13, 0.15), (w / 2, -l / 2 - 0.13, 0.15), 0.09, 0.022, 1.4)
        for s in (-1, 1):
            b.balken((s * w * 0.4, -l / 2 - 0.13, 0), (s * w * 0.4, -l / 2 - 0.13, 0.15), 0.025, farbe=1.3)


def weberei():
    b = Werk(11)
    x0, x1, y0, y1 = -0.90, 0.36, 0.02, 0.84
    h1, h2, hf = 0.46, 0.84, 1.40
    # ---- Erdgeschoss: Bruchstein mit zwei großen Werkstattfenstern ----
    gf = [(0.10, 0.43, 0.13, 0.38), (0.80, 1.13, 0.13, 0.38)]
    tf = (0.505, 0.725, 0.03, 0.43)
    for i, (p, q) in enumerate(ring(b, x0, x1, y0, y1)):
        with b.seite(p, q) as l:
            offen = gf + [tf] if i == 0 else [(0.28, 0.52, 0.16, 0.36)] if i == 3 else [(0.3, 0.5, 0.17, 0.35), (0.8, 1.0, 0.17, 0.35)] if i == 2 else []
            b.wand(0, l, -0.45, h1, 'bruchstein', 1.0, offen, laibung='quader', welle=0.006)
            for o in offen:
                if o is tf:
                    b.tuer((o[0] + o[1]) / 2, o[2], o[1] - o[0] - 0.05, o[3] - o[2] - 0.045, 0, 0.032, y=0.0, pfosten=0.03)
                    continue
                b.fenster((o[0] + o[1]) / 2, o[2], o[1] - o[0], o[3] - o[2], 1 if i == 0 else 0, 0.036, rahmen=0.018, bank='quader', sturz=True)
    for x, y, w in ((x0, y0, 0), (x1, y0, 90), (x1, y1, 180), (x0, y1, 270)):
        b.ecke(x, y, -0.02, h1, winkel=w)
    # ---- Obergeschoss: Fachwerk, steht etwas vor ----
    v = 0.028
    X0, X1, Y0, Y1 = x0 - v, x1 + v, y0 - v, y1 + v
    for i, (p, q) in enumerate(ring(b, X0, X1, Y0, Y1)):
        with b.seite(p, q) as l:
            lang = i in (0, 2)
            st = [0.025, 0.22, 0.42, 0.90, 1.10, l - 0.025] if lang else [0.025, 0.24, 0.44, 0.64, l - 0.025]
            fe = []
            if lang:
                fe = [(0.245, 0.395, h1 + 0.11, h1 + 0.29), (0.925, 1.075, h1 + 0.11, h1 + 0.29)]
            else:
                fe = [(0.465, 0.615, h1 + 0.11, h1 + 0.29)] if i == 3 else []
            zm = h1 + 0.19
            ri = [(a, c, zm) for a, c in zip(st[:-1], st[1:]) if not any(a < (o[0] + o[1]) / 2 < c for o in fe)]
            sb = [((st[0], h1 + 0.04), (st[1], h2 - 0.03)), ((st[-1], h1 + 0.04), (st[-2], h2 - 0.03))]
            b.fachwerk(0, l, h1, h2, st, ri, sb, 0.046, 0.016, 'putz', KALK, fe)
            for o in fe:
                b.fenster((o[0] + o[1]) / 2, o[2], o[1] - o[0], o[3] - o[2], 0, 0.02, rahmen=0.02, laden=True if i != 2 else None, bank='balken')
            # Balkenköpfe unter dem Vorsprung
            for x in np.arange(0.06, l, 0.135):
                b.balken((x, 0.10, h1 - 0.018), (x, -0.014, h1 - 0.018), 0.034, 0.036, 0.95)
    # Giebel
    for i in (1, 3):
        p, q = ring(b, X0, X1, Y0, Y1)[i]
        with b.seite(p, q) as l:
            hg = hf - h2 - 0.03
            b.giebel(0, l, h2, hg, 'putz', KALK)
            dach = lambda x: h2 + hg * (1 - abs(x - l / 2) / (l / 2))  # noqa: E731,B023
            b.holz((l / 2, h2), (l / 2, h2 + hg - 0.04), 0.046)
            b.holz((l * 0.20, h2 + 0.17), (l * 0.80, h2 + 0.17), 0.042)
            for s in (-1, 1):
                b.holz((l / 2 + s * 0.20, h2), (l / 2 + s * 0.20, dach(l / 2 + 0.20) - 0.02), 0.04)
                b.holz((l / 2 + s * 0.36, h2 + 0.01), (l / 2 + s * 0.21, h2 + 0.17), 0.036)
                b.holz((l / 2 + s * (l / 2 - 0.01), h2 + 0.0), (l / 2 + s * 0.01, h2 + hg - 0.005), 0.05, 0.02)
            b.fenster(l / 2 - 0.10, h2 + 0.03, 0.12, 0.12, 0, rahmen=0.016, bank=None)
            b.fenster(l / 2 + 0.10, h2 + 0.03, 0.12, 0.12, 0, rahmen=0.016, bank=None)
    # ---- Ladegaube in der Mitte mit Aufzugsbalken ----
    gx, gb, gy = -0.27, 0.42, Y0 - 0.03
    zg, zf = h2 + 0.24, h2 + 0.46
    steig = (hf - h2) / ((Y1 - Y0) / 2)
    dz = lambda y: h2 + (y - Y0) * steig  # noqa: E731
    in_gaube = lambda x, y, z: abs(x - gx) < gb / 2 - 0.02 and y < Y0 + 0.36 and z < zg + 0.05  # noqa: E731
    with b.an(gx - gb / 2, gy, 0):
        b.fachwerk(0, gb, h2 - 0.03, zg, [0.022, 0.12, gb - 0.12, gb - 0.022], [], [], 0.042, 0.016, 'putz', KALK)
        b.tuer(gb / 2, h2 + 0.02, 0.15, 0.20, 1, 0.0 - 0.004, pfosten=0, stufe=False, sturz=False)
        b.giebel(0, gb, zg, zf - zg, 'putz', KALK, teile=4)
        b.holz((gb / 2, zg), (gb / 2, zf - 0.02), 0.036)
        for s in (0, 1):
            b.holz((s * gb, zg), (gb / 2, zf - 0.005), 0.04, 0.018)
    for s in (-1, 1):       # Wangen der Gaube
        x = gx + s * gb / 2
        P = [V3([x, gy, h2 - 0.03]), V3([x, Y0 + (zg - h2) / steig + 0.02, zg]), V3([x, gy, zg])]
        n = V3([[s, 0, 0]] * 3, float)
        b.gitter(np.stack([np.stack([P[0], P[1]]), np.stack([P[2], P[1]])]), V3([[0.1, 0.4], [0.1, 0.4]]), V3([[0.0, 0.5], [0.5, 0.5]]), 'putz', KALK, normal=n[0])
        b.balken(P[2] + [0, 0, -0.02], P[1] + [0, 0, -0.02], 0.04)
    yb = Y0 + (zf - h2) / steig
    b.satteldach(gx - gb / 2, gx + gb / 2, gy, yb, zg + 0.025, zf + 0.02, achse='y', ueber=0.045, giebel=0.05, sparren=False, durch=0.0, moos=0.25)
    b.balken((gx, gy - 0.20, zf - 0.055), (gx, gy + 0.05, zf - 0.055), 0.036, 0.045)
    b.rad(gx, gy - 0.16, zf - 0.10, 0.026, 'x', 0.016, 4)
    b.seil((gx, gy - 0.16, zf - 0.11), (gx, gy - 0.16, 0.76), 0.005, teile=1)
    b.sack(gx, gy - 0.16, 0.585, 0.075, 0.18, (0.86, 0.78, 0.62))
    # ---- Dach ----
    b.satteldach(X0, X1, Y0, Y1, h2 + 0.035, hf + 0.02, ausschnitt=in_gaube, ueber=0.075)
    b.schornstein(-0.62, 0.60, 1.0, 1.50, 0.15, 0.13, rauch=False)
    # ---- Offener Webschuppen rechts ----
    sx0, sx1, sy0, sy1 = x1 + 0.02, 0.92, 0.10, 0.84
    b.quader(sx0, sy0, -0.45, sx1 - sx0, sy1 - sy0, 0.475, 'bruchstein', 0.95)
    for i in range(8):
        y = sy0 + (sy1 - sy0) * (i + 0.5) / 8
        b.brettle((sx0, y, 0.040), (sx1 + 0.01, y, 0.040), (sy1 - sy0) / 8 * 0.97, 0.016)
    for y in (sy0 + 0.03, (sy0 + sy1) / 2, sy1 - 0.03):
        b.balken((sx1 - 0.03, y, 0.04), (sx1 - 0.03, y, 0.56), 0.042)
        b.balken((sx1 - 0.03, y, 0.42), (sx1 - 0.15, y, 0.585), 0.028)
    b.balken((sx1 - 0.03, sy0 - 0.04, 0.575), (sx1 - 0.03, sy1 + 0.04, 0.575), 0.045)
    for y in (sy0 + 0.03, sy1 - 0.03):
        b.balken((sx0, y, 0.60), (sx1, y, 0.585), 0.035)
        b.balken((sx0 + .02, y, 0.04), (sx0 + .02, y, 0.75), 0.04)
    with b.seite((sx1 - 0.03, sy1 - 0.03), (sx0, sy1 - 0.03)) as l:
        b.bretterwand(0, l, 0.04, 0.60)
    with b.an(0, 0, 0, 90):       # fällt nach +x ab
        b.pultdach(sy0, sy1, -(sx0 - 0.03), -(sx1 + 0.07), 0.80, 0.585, moos=0.5)
    webstuhl(b, 0.63, 0.46, 0, OCKER)
    for i, c in enumerate((OCKER, LEINEN, SALBEI, NUSS, LEINEN)):
        garnstrang(b, sx1 - 0.03, sy0 + 0.09 + i * 0.065, 0.555, 0.15, c)
    # ---- Trockengestelle mit langen Tuchbahnen vor dem Haus ----
    for y, xa, xe, bahnen in ((-0.50, -0.90, 0.10, (OCKER, LEINEN, SALBEI)), (-0.80, -0.78, 0.22, (LEINEN, ROSE, NUSS))):
        for x in np.linspace(xa, xe, 4):
            b.balken((x, y, -0.2), (x, y, 0.60), 0.034, farbe=1.35)
        b.balken((xa - 0.05, y, 0.585), (xe + 0.05, y, 0.585), 0.03, farbe=1.4)
        for s in (0, 3):
            x = np.linspace(xa, xe, 4)[s]
            b.balken((x, y + 0.13, -0.05), (x, y, 0.40), 0.024, farbe=1.3)
        for i, c in enumerate(bahnen):
            p = np.linspace(xa, xe, 4)
            b.tuchbahn((p[i] + 0.035, y - 0.004, 0.602), (p[i + 1] - 0.035, y - 0.004, 0.602), 0.47 + 0.03 * (i % 2), c, 3.0, 0.011, unten=0.03, blaeh=0.02)
            b.tuchbahn((p[i + 1] - 0.035, y + 0.018, 0.602), (p[i] + 0.035, y + 0.018, 0.602), 0.20, c, 3.0, 0.006, teile=(10, 2))
    # ---- Färbekessel, Körbe, Wolle, Ballen ----
    with b.an(0.62, -0.42):
        for i in range(9):
            a = i / 9 * 2 * np.pi
            b.brocken(np.cos(a) * 0.15, np.sin(a) * 0.15, 0.035, 0.062, 'fels', 0.85, seiten=5, ringe=3)
        b.dreh((0, 0, 0.05), [(0.09, 0.0), (0.145, 0.05), (0.155, 0.13), (0.145, 0.17), (0.165, 0.185), (0.150, 0.187), (0.138, 0.15)], 'eisen', 14, ton('#b9785a') * 1.6, v=(0.1, 0.9))
        b.scheibe((0, 0, 0.205), 0.142, ton('#b9832b'), 'glatt', 14)
        b.rohr([(0.05, 0.03, 0.12), (-0.10, -0.06, 0.44)], 0.011, 'balken', 6, farbe=1.6)
    b.korb(0.36, -0.40, 0, 0.10, 0.10)
    b.haufen(0.36, -0.40, 0.085, 0.075, 0.05, 9, 'fell', [(1, 0.98, 0.93), (0.9, 0.86, 0.8)], 0.036, unruhe=0.1)
    b.korb(0.45, -0.66, 0, 0.085, 0.09)
    b.haufen(0.45, -0.66, 0.08, 0.06, 0.035, 7, 'garn', [OCKER, SALBEI, LEINEN, NUSS], 0.030)
    b.sack(0.80, -0.10, 0, 0.09, 0.20, (0.88, 0.80, 0.64), ('fell', (1, 0.98, 0.93)))
    b.sack(0.63, -0.05, 0, 0.085, 0.19, (0.80, 0.72, 0.56))
    b.sack(0.86, -0.27, 0, 0.085, 0.18, (0.84, 0.77, 0.6), winkel=40)
    # Tisch mit Stoffballen neben der Tür
    b.balken((0.03, -0.09, 0.19), (0.33, -0.09, 0.19), 0.15, 0.022, 1.3)
    for x in (0.06, 0.30):
        for y in (-0.14, -0.04):
            b.balken((x, y, 0), (x, y, 0.18), 0.022, farbe=1.2)
    for i, (y, z, c) in enumerate(((-0.13, 0.226, OCKER), (-0.075, 0.226, SALBEI), (-0.10, 0.272, LEINEN))):
        ballen(b, (0.05 + 0.01 * i, y, z), (0.31 - 0.01 * i, y, z), 0.026, c)
    b.fahne = b.ort(0, 0, 0)
    b.wimpelmast(X1 + 0.02, (Y0 + Y1) / 2, hf - 0.05, hf + 0.24, 0.007)
    return b


MODELLE = dict(weberei=weberei)


# ---------------------------------------------------------------------------------------------------- Fleischerei
def schinken(b, x, y, z, m=1.0, winkel=0.0):
    """Hängender Schinken am Seil (z = Haken)."""
    with b.an(x, y, z, winkel, mass=m):
        b.seil((0, 0, 0), (0, 0, -0.035), 0.0035, teile=1)
        P = [(0.007, -0.03), (0.016, -0.05), (0.030, -0.085), (0.040, -0.125), (0.034, -0.16), (0.016, -0.178), (0.001, -0.18)]
        w = np.linspace(0, 2 * np.pi, 10)
        p = V3(P)[::-1]
        G = np.stack([p[:, :1] * np.cos(w) * 1.15, p[:, :1] * np.sin(w) * 0.72, np.broadcast_to(p[:, 1:], (7, 10))], -1)
        b.gitter(G, 1.05 + 0.38 * np.linspace(0, 1, 10)[None], np.linspace(0.05, 0.95, 7)[:, None], 'fleisch', 1.0, um=True)


def wurstkette(b, x0, x1, y, z, n=5, durch=0.05):
    """Wurstkette, zwischen zwei Haken durchhängend."""
    s = np.linspace(0, 1, n + 1)
    P = np.c_[x0 + (x1 - x0) * s, np.full(n + 1, y), z - 4 * durch * s * (1 - s)]
    for p, q in zip(P[:-1], P[1:]):
        m = (p + q) / 2 - V3([0, 0, 0.012])
        b.rohr([p * 0.94 + q * 0.06, m, q * 0.94 + p * 0.06], (0.006, 0.0145, 0.0145, 0.006), 'fleisch', 6, 3, 1.0, v=(0.1, 0.9), um_u=1.52, deckel=False)


def haelfte(b, x, y, z, winkel=0.0, m=1.0):
    """Schweinehälfte am Haken: außen Schwarte, innen Rippen und Speck."""
    with b.an(x, y, z, winkel, mass=m):
        b.rohr([(0, 0, 0.0), (0, 0, -0.03)], 0.004, 'eisen', 5, deckel=False, v=(0.2, 0.8))
        # Umriss (Mitte x, halbe Breite) von oben (Hinterbein) nach unten (Schulter, Vorderbein)
        q = V3([(0.012, 0.010, 0.0), (0.012, 0.014, 0.05), (0.004, 0.036, 0.09), (0.0, 0.056, 0.14), (0.006, 0.050, 0.20), (0.010, 0.050, 0.26), (0.004, 0.058, 0.32), (-0.004, 0.052, 0.37), (-0.022, 0.026, 0.41)])
        s = np.linspace(-1, 1, 5)
        X = q[:, :1] + q[:, 1:2] * s
        d = np.sqrt(np.clip(1 - s ** 2 * 0.96, 0, 1)) * np.minimum(q[:, 1:2] * 0.75, 0.034)
        Z = -0.03 - q[:, 2:] * np.ones_like(s)
        a = np.stack([X, d, Z], -1)[::-1]                    # Schwarte, zeigt nach +y
        i = np.stack([X, -0.18 * d + 0.004, Z], -1)[::-1]    # Innenseite, zeigt nach −y
        t = np.linspace(0, 1, 9)[:, None]
        b.gitter(a[:, ::-1], 0.1 + 0.1 * s[None], t * 0.5 + 0.2, 'glatt', ton('#d9a893'))
        b.gitter(i, 0.3 + (s[None] + 1) * 0.06 * 1.4, t * 0.96 + 0.02, 'fleisch', 1.0)


def fleischerei():
    b = Werk(23)
    # Haus mit Giebel zur Straße, unten verputzter Bruchstein, oben Fachwerk
    x0, x1, y0, y1 = -0.90, 0.16, -0.14, 0.90
    h1, h2, hf = 0.50, 0.80, 1.44
    laden = (0.10, 0.52, 0.17, 0.43)
    tf = (0.70, 0.92, 0.03, 0.44)
    for i, (p, q) in enumerate(ring(b, x0, x1, y0, y1)):
        with b.seite(p, q) as l:
            offen = [laden, tf] if i == 0 else [(0.55, 0.75, 0.2, 0.38)] if i == 1 else [(0.25, 0.45, 0.2, 0.38), (0.65, 0.85, 0.2, 0.38)]
            b.wand(0, l, -0.45, 0.13, 'bruchstein', 1.0, [(o[0], o[1], o[2], 0.13) for o in offen if o[2] < 0.13], laibung='quader', welle=0.005)
            b.wand(0, l, 0.13, h1, 'putz', (0.97, 0.91, 0.80), [(o[0], o[1], max(o[2], 0.13), o[3]) for o in offen], laibung='quader', welle=0.007)
            for o in offen:
                if o is tf:
                    b.tuer((o[0] + o[1]) / 2, o[2], o[1] - o[0] - 0.05, o[3] - o[2] - 0.045, 1, 0.034, pfosten=0.03)
                elif o is laden:       # offene Verkaufstheke: dunkler Raum, Auslagebrett
                    b.viereck((o[0], 0.12, o[2]), (o[1], 0.12, o[2]), (o[1], 0.12, o[3]), (o[0], 0.12, o[3]), 'balken', (0, 0.4), (0.1, 0.9), 0.10)
                    for s, xx in ((1, o[0]), (-1, o[1])):
                        b.viereck((xx, 0.05 if s > 0 else 0.12, o[2]), (xx, 0.12 if s > 0 else 0.05, o[2]), (xx, 0.12 if s > 0 else 0.05, o[3]), (xx, 0.05 if s > 0 else 0.12, o[3]), 'balken', (0, .1), (.1, .9), 0.2)
                    b.balken((o[0] - 0.05, -0.045, o[2] - 0.012), (o[1] + 0.05, -0.045, o[2] - 0.012), 0.16, 0.026, 1.35)
                    for xx in (o[0], o[1]):
                        b.balken((xx, 0, o[2] - 0.12), (xx, -0.10, o[2] - 0.02), 0.024, farbe=1.2)
                    b.balken((o[0] - 0.04, -0.004, o[3] + 0.03), (o[1] + 0.04, -0.004, o[3] + 0.03), 0.03, 0.055, 1.0, enden=False)
                else:
                    b.fenster((o[0] + o[1]) / 2, o[2], o[1] - o[0], o[3] - o[2], 3, 0.036, rahmen=0.016, bank='quader', sturz=True, laden=(0.95, 0.85, 0.8) if i == 1 else None)
    for x, y, w in ((x0, y0, 0), (x1, y0, 90), (x1, y1, 180), (x0, y1, 270)):
        b.ecke(x, y, -0.02, h1, winkel=w)
    v = 0.03
    X0, X1, Y0, Y1 = x0 - v, x1 + v, y0 - v * 1.6, y1 + v
    for i, (p, q) in enumerate(ring(b, X0, X1, Y0, Y1)):
        with b.seite(p, q) as l:
            st = [0.025, 0.30, 0.46, l - 0.46, l - 0.30, l - 0.025] if i in (0, 2) else [0.025, 0.24, 0.52, 0.80, l - 0.025]
            fe = [(0.325, 0.435, h1 + 0.09, h1 + 0.25), (l - 0.435, l - 0.325, h1 + 0.09, h1 + 0.25)] if i == 0 else [(0.55, 0.77, h1 + 0.09, h1 + 0.25)] if i in (1, 3) else []
            sb = [((st[0], h1 + 0.04), (st[1], h2 - 0.03)), ((st[-1], h1 + 0.04), (st[-2], h2 - 0.03))]
            ri = [(st[2], st[3], h1 + 0.15)] if i in (0, 2) else [(st[1], st[2], h1 + 0.15), (st[3], st[4], h1 + 0.15)]
            b.fachwerk(0, l, h1, h2, st, ri, sb, 0.046, 0.016, 'putz', KALK, fe)
            for o in fe:
                b.fenster((o[0] + o[1]) / 2, o[2], o[1] - o[0], o[3] - o[2], 0, 0.02, rahmen=0.02, laden=(0.95, 0.85, 0.8) if i == 0 else None, kasten=ton('#e0b34a') if i == 0 else None)
            for x in np.arange(0.06, l, 0.135):
                b.balken((x, 0.10, h1 - 0.018), (x, -0.014, h1 - 0.018), 0.034, 0.036, 0.95)
    for i in (0, 2):
        p, q = ring(b, X0, X1, Y0, Y1)[i]
        with b.seite(p, q) as l:
            hg = hf - h2 - 0.03
            b.giebel(0, l, h2, hg, 'putz', KALK)
            auf = lambda x: h2 + hg * (1 - abs(x - l / 2) / (l / 2))  # noqa: E731,B023
            b.holz((l * 0.17, h2 + hg * 0.33), (l * 0.83, h2 + hg * 0.33), 0.044)
            b.holz((l * 0.33, h2 + hg * 0.66), (l * 0.67, h2 + hg * 0.66), 0.040)
            b.holz((l / 2, h2 + hg * 0.33), (l / 2, h2 + hg - 0.03), 0.04)
            for s in (-1, 1):
                b.holz((l / 2 + s * 0.13, h2), (l / 2 + s * 0.13, auf(l / 2 + 0.13) - 0.02), 0.042)
                b.holz((l / 2 + s * 0.34, h2), (l / 2 + s * 0.34, h2 + hg * 0.33), 0.04)
                b.holz((l / 2 + s * 0.33, h2 + 0.02), (l / 2 + s * 0.15, h2 + hg * 0.33), 0.034)
                b.holz((l / 2 + s * (l / 2 - 0.01), h2), (l / 2 + s * 0.01, h2 + hg - 0.005), 0.05, 0.02)
            if i == 2:
                b.fenster(l / 2, h2 + 0.03, 0.16, 0.15, 0, rahmen=0.018)
    b.satteldach(X0, X1, Y0, Y1, h2 + 0.035, hf + 0.02, achse='y', ueber=0.075)
    # ---- Räucherkammer rechts: Backstein, breiter Kamin ----
    rx0, rx1, ry0, ry1, rh = x1 + 0.02, 0.86, 0.20, 0.86, 0.52
    for i, (p, q) in enumerate(ring(b, rx0, rx1, ry0, ry1)):
        if i == 3:
            continue
        with b.seite(p, q) as l:
            of = [(0.17, 0.37, 0.05, 0.40)] if i == 0 else []
            b.wand(0, l, -0.45, 0.10, 'bruchstein', 0.95, [(o[0], o[1], o[2], 0.10) for o in of], laibung='quader', welle=0.005)
            b.wand(0, l, 0.10, rh + (0.30 if i in (0, 2) else 0), 'backstein', 1.0, [(o[0], o[1], 0.10, o[3]) for o in of], laibung='backstein', welle=0.004) if i == 1 else None
            if i in (0, 2):
                b.wand(0, l, 0.10, rh, 'backstein', 1.0, [(o[0], o[1], 0.10, o[3]) for o in of], laibung='backstein', welle=0.004)
                # Dreieck unter dem Pultdach
                a, c = (0.26, 0.0) if i == 0 else (0.0, 0.26)
                P = np.stack([np.stack([V3([x, 0, rh]) for x in np.linspace(0, l, 5)]), np.stack([V3([x, 0, rh + a + (c - a) * x / l]) for x in np.linspace(0, l, 5)])])
                b.gitter(P, np.linspace(0, l, 5)[None], V3([0 * np.ones(5), np.clip((a + (c - a) * np.linspace(0, 1, 5)) / 0.25, 0, 1)]), 'backstein', 1.0, normal=(0, -1, 0))
            for o in of:
                b.tuer((o[0] + o[1]) / 2, o[2], 0.15, 0.31, 1, 0.034, pfosten=0.025)
    for x, y, w in ((rx1, ry0, 90), (rx1, ry1, 180)):
        b.ecke(x, y, -0.02, rh, 0.085, winkel=w)
    with b.an(0, 0, 0, 90):
        b.pultdach(ry0, ry1, -(rx0 - 0.02), -(rx1 + 0.06), rh + 0.30, rh + 0.015, moos=0.4)
    b.schornstein(0.58, 0.60, 0.45, 1.24, 0.24, 0.20, toepfe=2)
    # ---- kleines Schutzdach über dem Laden ----
    vy1 = Y0 - 0.005
    b.pultdach(x0 + 0.05, x0 + 0.57, vy1, vy1 - 0.22, 0.60, 0.50, 'schindel', 0.02, breite=0.075, reihe=0.085, durch=0.004, moos=0.3)
    for x in (x0 + 0.07, x0 + 0.55):
        b.balken((x, vy1, 0.40), (x, vy1 - 0.17, 0.505), 0.024, farbe=1.2)
    # ---- Hakengestell im Hof: Schweinehälften, Schinken, Würste ----
    vy = -0.60
    xs = (-0.88, -0.28, 0.32)
    for x in xs:
        b.balken((x, vy, -0.2), (x, vy, 0.62), 0.042, farbe=1.25)
        b.balken((x, vy + 0.17, -0.1), (x, vy, 0.42), 0.028, farbe=1.2)
        b.balken((x, vy - 0.17, -0.1), (x, vy, 0.42), 0.028, farbe=1.2)
    b.balken((xs[0] - 0.05, vy, 0.63), (xs[-1] + 0.05, vy, 0.63), 0.044, 0.05, 1.25)
    haelfte(b, -0.76, vy - 0.03, 0.60, 10, 1.12)
    haelfte(b, -0.60, vy - 0.03, 0.60, -12, 1.08)
    haelfte(b, -0.43, vy - 0.03, 0.60, 6, 1.15)
    for x, m in ((-0.17, 1.3), (-0.06, 1.2)):
        schinken(b, x, vy - 0.03, 0.60, m, b.r.uniform(-30, 30))
    wurstkette(b, 0.03, 0.29, vy - 0.03, 0.60, 7, 0.055)
    wurstkette(b, 0.05, 0.27, vy - 0.045, 0.60, 8, 0.10)
    for i in range(4):
        schinken(b, -0.76 + i * 0.09, vy1 - 0.10, 0.47, 0.7, i * 40)
    # Auslage im Laden
    for i, x in enumerate((-0.76, -0.66, -0.56, -0.45)):
        if i % 2:
            b.kugel((x, -0.20, 0.212), 0.04, 'fleisch', 1.0, 8, 4, (1.2, 0.8, 0.7))
        else:
            for k in range(3):
                b.rohr([(x - 0.035, -0.215 + k * 0.026, 0.19), (x, -0.215 + k * 0.026, 0.186), (x + 0.035, -0.215 + k * 0.026, 0.19)], (0.006, 0.013, 0.006), 'fleisch', 6, 2, 1.0, um_u=1.55, deckel=False)
    # ---- Hackklotz mit Beil, Fässer, Pökelbottich, Handkarren ----
    b.stamm((0.62, -0.62, -0.05), (0.62, -0.62, 0.21), 0.105, 1.0, 12, duenn=1.0, enden=(False, True))
    b.kugel((0.595, -0.65, 0.225), 0.05, 'fleisch', 1.0, 9, 4, (1.1, 0.75, 0.5))
    b.balken((0.68, -0.60, 0.235), (0.76, -0.51, 0.32), 0.016, farbe=1.9)
    b.quader(0.635, -0.635, 0.205, 0.07, 0.008, 0.055, 'eisen', 1.6)
    b.fass(0.78, 0.02, 0, 0.095, 0.24)
    b.fass(0.60, 0.06, 0, 0.09, 0.22)
    b.fass(0.82, -0.20, 0, 0.10, 0.17, offen=True, inhalt=('fleisch', 0.95))
    b.kiste(0.42, 0.08, 0, 0.17, 0.15, 0.13, 8)
    b.sack(0.84, -0.46, 0, 0.075, 0.15, (0.82, 0.74, 0.58), ('glatt', (0.95, 0.93, 0.9)))
    b.sack(0.86, -0.66, 0, 0.075, 0.155, (0.78, 0.68, 0.5))
    # ---- Zunftzeichen am Giebel: ausgesägtes Schwein, darunter ein Tisch mit Fleisch ----
    with b.an((X0 + X1) / 2, Y0 - 0.045, 0.98, mass=0.86):
        b.umriss([(-0.20, 0.10), (-0.215, 0.06), (-0.19, 0.045), (-0.16, 0.04), (-0.13, 0.02), (-0.125, -0.05), (-0.095, -0.05), (-0.085, 0.0), (0.06, -0.005), (0.075, -0.05), (0.105, -0.05), (0.12, 0.01), (0.15, 0.05), (0.158, 0.09),
                  (0.185, 0.10), (0.18, 0.115), (0.15, 0.115), (0.12, 0.15), (0.05, 0.168), (-0.04, 0.165), (-0.10, 0.15), (-0.125, 0.185), (-0.145, 0.15), (-0.17, 0.13)], 0.022, 'glatt', ton('#a3683f'), 0.6)
    b.balken((0.42, -0.30, 0.20), (0.72, -0.30, 0.20), 0.17, 0.024, 1.4)
    for x in (0.45, 0.69):
        for y in (-0.36, -0.24):
            b.balken((x, y, 0), (x, y, 0.19), 0.024, farbe=1.3)
    b.kugel((0.49, -0.31, 0.235), 0.055, 'fleisch', 1.0, 9, 4, (0.9, 1.1, 0.55))
    b.kugel((0.60, -0.28, 0.232), 0.045, 'fleisch', 1.0, 9, 4, (1.2, 0.9, 0.5))
    b.rohr([(0.65, -0.35, 0.226), (0.69, -0.30, 0.226), (0.66, -0.25, 0.226)], (0.008, 0.016, 0.008), 'fleisch', 6, 3, 1.0, um_u=1.55, deckel=False)
    b.wimpelmast((X0 + X1) / 2, Y0 + 0.0, hf - 0.05, hf + 0.24, 0.007)
    return b


MODELLE['fleischerei'] = fleischerei


# ---------------------------------------------------------------------------------------------------- Jagdhütte
def geweih(b, x, y, z, m=1.0, winkel=0.0, neig=0.0):
    """Hirschgeweih auf Holzschild (Schild in der Wandebene, zeigt nach −y)."""
    with b.an(x, y, z, winkel, kipp=neig, mass=m):
        b.umriss([(-0.045, 0.05), (-0.035, -0.02), (0.0, -0.06), (0.035, -0.02), (0.045, 0.05), (0.0, 0.065)], 0.016, 'balken', 1.7)
        b.kugel((0, -0.025, 0.02), 0.022, 'fell', (1, .95, .9), 6, 3)
        for s in (-1, 1):
            st = V3([(s * 0.012, -0.03, 0.035), (s * 0.05, -0.06, 0.075), (s * 0.10, -0.065, 0.13), (s * 0.115, -0.04, 0.20), (s * 0.085, -0.02, 0.265)])
            b.rohr(st, (0.010, 0.009, 0.0075, 0.006, 0.002), 'glatt', 6, 6, ton('#b59a70'), v=(0.2, 0.7), deckel=False)
            for p, d in ((st[0], (s * 0.02, -0.075, 0.045)), (st[1], (s * 0.035, -0.07, 0.05)), (st[2], (s * 0.065, -0.03, 0.055)), (st[3], (s * 0.055, 0.0, 0.05))):
                b.rohr([p, p + V3(d) * 0.55 + [0, 0, -0.006], p + V3(d)], (0.0065, 0.005, 0.0012), 'glatt', 5, 2, ton('#cdb68c'), v=(0.2, 0.7), deckel=False)


def fellrahmen(b, x, y, winkel, farbe, h=0.52, w=0.40, neig=-14):
    """Gespanntes Fell in einem Stangenrahmen, schräg aufgestellt."""
    with b.an(x, y, 0, winkel, kipp=neig):
        for s in (-1, 1):
            b.rohr([(s * w / 2, 0, -0.05), (s * w / 2, 0, h + 0.05)], (0.015, 0.012), 'rinde', 6, 2, v=(0.05, 0.6), unruhe=0.05)
        for z in (0.07, h - 0.01):
            b.rohr([(-w / 2 - 0.05, -0.012, z), (w / 2 + 0.05, -0.012, z)], 0.012, 'rinde', 6, 2, v=(0.05, 0.6), unruhe=0.05)
        # Umriss eines abgezogenen Fells: Hals oben, Beine zu den Ecken
        um = [(0.0, 0.40), (0.045, 0.385), (0.07, 0.34), (0.145, 0.355), (0.15, 0.315), (0.095, 0.27), (0.088, 0.20), (0.098, 0.14), (0.15, 0.085), (0.135, 0.05), (0.07, 0.075), (0.03, 0.055), (0.0, 0.02)]
        um = V3(um + [(-a, c) for a, c in um[-2:0:-1]])
        um = um * [w / 0.40, (h - 0.12) / 0.42] + [0, 0.09]
        um = um + b.r.normal(0, 0.004, um.shape)
        c = np.asarray(farbe)
        mi = V3([0, um[:, 1].mean()])
        n = len(um)
        idx = np.r_[np.arange(n), 0]
        R = V3([mi[None] + (um[idx] - mi) * k for k in (0.0, 0.5, 0.86, 1.0)])
        P = np.stack([R[..., 0], np.full(R.shape[:2], -0.014) + V3([0.012, 0.008, 0.002, 0.0])[:, None], R[..., 1]], -1)
        hs = b.bild.hoehe('fell')
        U, V_ = R[..., 0] + 0.7, np.clip((R[..., 1] - 0.06) / (h - 0.04), 0.02, 0.98)
        del hs
        ruecken = np.exp(-(R[..., 0] / (w * 0.13)) ** 2)
        C = c[None, None] * (V3([0.8, 0.85, 1.0, 1.5])[:, None] * (1 - 0.62 * ruecken * V3([1, 1, 0.8, 0.5])[:, None]))[..., None]
        b.gitter(P, U, V_, 'fell', np.clip(C, 0, 1), normal=(0, -1, 0))
        b.gitter(P + [0, 0.004, 0], U, V_, 'glatt', ton('#d3b592') * 0.9, normal=(0, 1, 0))
        for i in range(0, n, 2):
            p = um[i]
            z = V3([np.clip(p[0] * 9, -1, 1) * w / 2, p[1]]) if abs(p[0]) > 0.06 else V3([p[0], h - 0.01 if p[1] > mi[1] else 0.07])
            b.seil((p[0], -0.014, p[1]), (z[0], -0.012, z[1]), 0.0025, teile=1)


def hase(b, x, y, z, winkel=0.0, farbe=(0.85, 0.80, 0.74)):
    """Feldhase, an den Hinterläufen aufgehängt."""
    f = np.asarray(farbe)
    with b.an(x, y, z, winkel):
        for s in (-1, 1):
            b.rohr([(0, 0, 0), (s * 0.010, 0, -0.05), (s * 0.018, 0.004, -0.09)], (0.004, 0.007, 0.014), 'fell', 5, 2, f, v=(.1, .9), deckel=False)
            b.rohr([(s * 0.012, 0, -0.20), (s * 0.016, -0.008, -0.25)], (0.008, 0.004), 'fell', 5, 1, f, v=(.1, .9), deckel=False)
            b.rohr([(s * 0.006, 0, -0.245), (s * 0.014, 0.004, -0.30)], (0.006, 0.005), 'fell', 5, 1, f * 0.8, v=(.1, .9), deckel=False)
        b.kugel((0, 0, -0.145), 0.033, 'fell', f, 8, 5, (0.9, 0.75, 2.1))
        b.kugel((0, 0, -0.232), 0.018, 'fell', f, 7, 4, (0.9, 0.9, 1.3))


def blockwand(b, l, z0, z1, d=0.062, vor=0.055, offen=(), ueber=(1, 1), seed=0):
    """Wand aus liegenden Rundhölzern, an den Ecken überkreuzt; seed verschiebt um eine halbe Lage."""
    n = int(round((z1 - z0) / d))
    for i in range(n):
        z = z0 + (i + 0.5 + 0.5 * seed) * d
        if z > z1 + 0.01:
            break
        vo = vor if z < z1 - 0.10 else -0.02         # die obersten Stämme enden unter dem Dach
        schn = [(-vo * ueber[0], l + vo * ueber[1])]
        for o in offen:
            if o[2] - 0.01 < z < o[3] + 0.01:
                schn = [t for p, q in schn for t in ((p, min(q, o[0])), (max(p, o[1]), q)) if t[1] - t[0] > 0.02]
        for p, q in schn:
            b.stamm((p, 0, z), (q, 0, z), d * 0.54 * b.r.uniform(0.95, 1.05), b.r.uniform(0.95, 1.25) * V3([1.0, 0.96, 0.9]), 7, duenn=b.r.uniform(0.93, 1.0))


def jagdhuette():
    b = Werk(37)
    x0, x1, y0, y1 = -0.70, 0.42, 0.02, 0.78
    zs, zt, zf = 0.10, 0.54, 1.10
    # Feldsteinsockel
    b.quader(x0 - 0.04, y0 - 0.04, -0.45, x1 - x0 + 0.08, y1 - y0 + 0.08, zs + 0.45, 'bruchstein')
    fe = [(0.12, 0.32, 0.24, 0.42)]
    tf = (0.60, 0.84, zs, 0.50)
    for i, (p, q) in enumerate(ring(b, x0, x1, y0, y1)):
        with b.seite(p, q) as l:
            of = fe + [tf] if i == 0 else [(0.28, 0.48, 0.24, 0.42)] if i == 3 else []
            b.wand(0, l, zs, zt, 'balken', 0.30, [], y=0.012, raster=0.3)
            blockwand(b, l, zs, zt, offen=of, seed=i % 2)
            for o in of:
                if o is tf:
                    b.tuer((o[0] + o[1]) / 2, o[2], o[1] - o[0] - 0.03, o[3] - o[2] - 0.02, 0, 0.0, y=-0.008, pfosten=0.034, stufe=False)
                else:
                    b.fenster((o[0] + o[1]) / 2, o[2], o[1] - o[0], o[3] - o[2], 2, 0.0, y=-0.012, rahmen=0.028, laden=(1, 1, 1), vor=0.012)
    # Giebel aus Brettern
    for i in (1, 3):
        p, q = ring(b, x0, x1, y0, y1)[i]
        with b.seite(p, q) as l:
            b.giebel(0, l, zt, zf - zt - 0.03, 'balken', 0.35, y=0.004)
            b.bretterwand(0.0, l, zt - 0.01, 0, 0.075, 1.05, oben=lambda x: zt + (zf - zt - 0.035) * (1 - abs(x - l / 2) / (l / 2)))  # noqa: B023
            b.holz((-0.02, zt + 0.01), (l + 0.02, zt + 0.01), 0.055, 0.03)
            if i == 1:
                b.fenster(l / 2, zt + 0.12, 0.14, 0.14, 2, y=-0.012, rahmen=0.022, vor=0.01)
    b.satteldach(x0, x1, y0, y1, zt + 0.045, zf, 'schindel', ueber=0.10, giebel=0.10, breite=0.085, reihe=0.088, moos=0.75, durch=0.022)
    # ---- Laube vorne über die ganze Breite ----
    lx0, lx1, ly = x0, 0.10, -0.33
    b.quader(lx0 - 0.02, ly, -0.45, x1 - x0 + 0.04, y0 - ly, 0.45 + zs - 0.026, 'bruchstein')
    for i in range(12):
        x = lx0 - 0.02 + (x1 - x0 + 0.04) * (i + 0.5) / 12
        b.brettle((x, ly - 0.02, zs), (x, y0, zs), (x1 - x0 + 0.04) / 12 * 0.96, 0.024, farbe=1.05)
    b.quader(-0.08, ly - 0.15, -0.1, 0.30, 0.14, 0.15, fase=0.008)
    for x in (lx0 + 0.03, -0.29, lx1 - 0.02):
        b.rohr([(x, ly + 0.04, zs - 0.01), (x, ly + 0.04, 0.47)], (0.024, 0.02), 'rinde', 7, 2, 1.2, v=(0.05, 0.95), unruhe=0.05)
    b.rohr([(lx0 - 0.06, ly + 0.04, 0.485), (lx1 + 0.05, ly + 0.04, 0.485)], 0.022, 'rinde', 7, 2, 1.2, v=(0.05, 0.95), unruhe=0.04)
    b.pultdach(lx0, lx1, y0 - 0.02, ly - 0.05, 0.665, 0.50, 'schindel', 0.05, breite=0.085, reihe=0.085, moos=0.6)
    for a, c in ((lx0 + 0.03, -0.29),):
        for z in (zs + 0.11, zs + 0.20):
            b.rohr([(a, ly + 0.04, z), (c, ly + 0.04, z)], 0.011, 'rinde', 6, 1, 1.25, v=(0.05, 0.6), deckel=False)
    # ---- Kamin aus Feldsteinen an der rechten Giebelseite ----
    cx, cy = x1 + 0.11, 0.42
    b.quader(cx - 0.12, cy - 0.17, -0.45, 0.25, 0.34, 0.92, 'bruchstein', 0.95, fase=0.02)
    b.schornstein(cx + 0.01, cy, 0.40, 1.22, 0.19, 0.19, art='bruchstein', kopf=0.022, toepfe=0, rauch=False)
    # ---- Geweih groß am Giebel vorne auf dem Dachfirst und über der Tür ----
    geweih(b, -0.30, ly + 0.0, 0.47, 1.15, 0, -10)
    geweih(b, x0 - 0.13, 0.40, 0.84, 1.15, -90, -12)
    # ---- Fellrahmen, Wildgestell ----
    fellrahmen(b, -0.72, -0.66, -14, (0.95, 0.86, 0.78))
    fellrahmen(b, -0.22, -0.72, 8, (0.60, 0.50, 0.44), 0.48, 0.36)
    gx, gy = 0.66, -0.30
    for x in (gx - 0.24, gx + 0.24):
        for s in (-1, 1):
            b.rohr([(x, gy + s * 0.13, -0.05), (x, gy - s * 0.02, 0.56)], (0.016, 0.012), 'rinde', 6, 2, 1.2, v=(.05, .7))
    b.rohr([(gx - 0.31, gy, 0.52), (gx + 0.31, gy, 0.52)], 0.015, 'rinde', 6, 2, 1.2, v=(.05, .7), unruhe=0.05)
    hase(b, gx - 0.15, gy - 0.02, 0.51, 15); hase(b, gx - 0.05, gy - 0.02, 0.51, -20, (0.7, 0.62, 0.55))
    # Fasan: langer Schwanz nach oben, bunter Hals
    for x, w in ((gx + 0.06, 0), (gx + 0.16, 30)):
        with b.an(x, gy - 0.02, 0.505, w):
            b.rohr([(0, 0, 0), (0, 0, -0.07)], (0.002, 0.008), 'fell', 5, 1, (0.7, 0.5, 0.35), v=(.1, .9), deckel=False)
            b.kugel((0, 0, -0.115), 0.030, 'fell', ton('#b0713f') * 1.3, 7, 4, (0.95, 0.85, 1.7))
            b.rohr([(0, 0, -0.155), (0.004, -0.006, -0.20)], (0.012, 0.008), 'glatt', 6, 1, ton('#2f5a48'), v=(.1, .9), deckel=False)
            b.kugel((0.005, -0.008, -0.207), 0.011, 'glatt', ton('#8c3b2c'), 6, 3)
            b.rohr([(0.0, 0.01, -0.09), (0.02, 0.03, 0.05)], (0.010, 0.002), 'fell', 4, 1, (0.8, 0.62, 0.42), v=(.1, .9), deckel=False)
    # ---- Brennholz an der Wand, Hackklotz mit Axt, Zielscheibe, Bogen ----
    for j in range(5):
        for i in range(6 - j // 2):
            x = 0.60 + i * 0.066 + (j % 2) * 0.033
            b.stamm((x, -0.02 + b.r.uniform(-.015, .015), 0.03 + j * 0.058), (x, 0.19, 0.03 + j * 0.058), b.r.uniform(0.029, 0.034), b.r.uniform(0.9, 1.2), 7)
    for x in (0.565, 0.99):
        b.rohr([(x, 0.08, -0.05), (x, 0.08, 0.36)], 0.013, 'rinde', 5, 1, v=(.05, .6))
    b.stamm((0.42, -0.72, -0.05), (0.42, -0.72, 0.15), 0.085, 1.0, 11, duenn=1.0, enden=(False, True))
    b.balken((0.44, -0.70, 0.17), (0.56, -0.62, 0.30), 0.015, farbe=1.9)
    b.quader(0.40, -0.725, 0.14, 0.05, 0.010, 0.05, 'eisen', 1.6)
    for i in range(5):
        a = b.r.uniform(0, 180)
        x, y = 0.55 + b.r.uniform(-.08, .1), -0.80 + b.r.uniform(-.06, .08)
        b.stamm((x, y, 0.02), (x + 0.12 * np.cos(np.radians(a)), y + 0.12 * np.sin(np.radians(a)), 0.025), 0.022, 1.0, 5)
    with b.an(0.80, -0.62, 0.0, 25, kipp=-14):
        for s in (-1, 1):
            b.rohr([(s * 0.09, 0.02, -0.05), (s * 0.05, 0.02, 0.44)], 0.012, 'rinde', 5, 1, v=(.05, .6))
        with b.an(0, 0, 0.30, kipp=90):
            b.dreh((0, 0, 0), [(0.13, -0.035), (0.142, 0.0), (0.13, 0.03), (0.095, 0.034), (0.001, 0.036)], 'stroh', 14, 1.0, v=(0.0, 1.0))
            b.scheibe((0, 0, 0.038), 0.09, 0.95, 'tuch', 12); b.scheibe((0, 0, 0.040), 0.058, ton('#4a3a2c'), 'tuch', 12); b.scheibe((0, 0, 0.042), 0.026, ton('#d0a85a'), 'tuch', 9)
            for x, y in ((0.02, 0.03), (-0.03, -0.01)):
                b.rohr([(x, y, 0.03), (x + 0.01, y + 0.015, 0.17)], 0.0035, 'balken', 4, 1, 2.0, v=(.1, .4), deckel=False)
                b.kugel((x + 0.01, y + 0.014, 0.165), 0.010, 'glatt', (0.95, 0.9, 0.8), 4, 2, (0.5, 1, 2))
    b.fass(-0.84, 0.22, 0, 0.085, 0.20, offen=True, inhalt=('wasser', 0.9))
    b.wimpelmast(x0 - 0.05, (y0 + y1) / 2, zf - 0.05, zf + 0.22, 0.007)
    return b


MODELLE['jagdhuette'] = jagdhuette


# ---------------------------------------------------------------------------------------------------- Fels und Bergwerk
def boden(b, x0, x1, y0, y1, streifen='schotter', farbe=1.0, hoch=0.016, saat=1, n=(12, 12), rund=0.16):
    """Festgetretener Platz mit unregelmäßigem Rand, der sanft unter das Gras taucht."""
    r = np.random.default_rng(saat)
    s = np.linspace(-1, 1, n[0] + 1); t = np.linspace(-1, 1, n[1] + 1)
    S, T = np.meshgrid(s, t)
    # Quadrat → abgerundet, am Rand gewellt
    a = np.arctan2(T, S)
    welle = 1 + 0.045 * np.sin(a * 5 + r.uniform(0, 6)) + 0.03 * np.sin(a * 9 + r.uniform(0, 6))
    m = np.maximum(np.abs(S), np.abs(T))
    k = 1 - rund * (np.minimum(np.abs(S), np.abs(T)) ** 2) * m
    X = (x0 + x1) / 2 + S * k * (x1 - x0) / 2 * np.where(m > 0.99, welle / 1.075, 1)
    Y = (y0 + y1) / 2 + T * k * (y1 - y0) / 2 * np.where(m > 0.99, welle / 1.075, 1)
    Z = hoch * np.clip((1 - m) * 7, 0, 1) - 0.03 * (m > 0.99) + r.uniform(-0.004, 0.004, S.shape) * (m < 0.9)
    hs = b.bild.hoehe(streifen)
    P = np.stack([X, Y, Z], -1)
    # je Reihe eigener Bildausschnitt in v
    for j in range(n[1]):
        b.gitter(P[j:j + 2], X[j:j + 2] + 0.37 * j, V3([[0.0], [min(1.0, (y1 - y0) / n[1] / hs)]]) if j % 2 == 0 else V3([[min(1.0, (y1 - y0) / n[1] / hs)], [0.0]]), streifen, farbe, normal=(0, 0, 1))


def profil(tab):
    """Stützstellen (t, Tiefe, Höhe) → Funktion t → (Tiefe, Höhe)."""
    q = V3(tab, float)
    return lambda t: (np.interp(t, q[:, 0], q[:, 1]), np.interp(t, q[:, 0], q[:, 2]))


def spitzhacke(b, p, q, farbe=1.7):
    p, q = V3(p, float), V3(q, float)
    b.rohr([p, q], 0.008, 'balken', 5, 1, farbe, v=(.1, .4))
    t = einheit(q - p)
    s = einheit(np.cross(t, [0.3, 1, 0.2]))
    m = q - t * 0.02
    b.rohr([m - s * 0.075 - t * 0.02, m, m + s * 0.075 - t * 0.02], (0.003, 0.010, 0.003), 'eisen', 5, 4, 1.5, v=(.2, .8), deckel=False)


def tretradkran(b, x, y, winkel, last=(0.0, 0.42), hoch=1.12, aus=0.62):
    """Baukran mit Tretrad: Schwellenkreuz, Mast, Ausleger, Rad mit Welle, Seil über Rollen, Block in der Zange."""
    with b.an(x, y, 0, winkel):
        c = 1.3
        for q in (0, 90):
            with b.an(0, 0, 0, q):
                b.balken((-0.30, 0, 0.03), (0.30, 0, 0.03), 0.055, 0.06, c)
        b.balken((0, 0, 0.03), (0, 0, hoch), 0.062, farbe=c)
        for q in (0, 90, 180, 270):
            with b.an(0, 0, 0, q):
                b.balken((0.26, 0, 0.05), (0.02, 0, 0.42), 0.036, farbe=c)
        # Ausleger nach −y, mit Strebe und Gegenholz
        b.balken((0, 0.20, hoch - 0.10), (0, -aus, hoch + 0.10), 0.05, 0.055, c)
        b.balken((0, -0.01, hoch - 0.42), (0, -aus * 0.62, hoch + 0.0), 0.036, farbe=c)
        b.balken((0, 0.02, hoch + 0.10), (0, -0.02, hoch - 0.02), 0.045, farbe=c)
        for s in (-1, 1):
            b.balken((s * 0.03, 0.18, hoch - 0.10), (s * 0.03, 0.02, hoch - 0.45), 0.022, farbe=c)
        b.rad(0, -aus + 0.01, hoch + 0.075, 0.034, 'x', 0.02, 4)
        # Tretrad
        r, w, zr = 0.235, 0.15, 0.30
        with b.an(0.22, 0.0, zr):
            for s in (-1, 1):
                b.rad(s * w / 2, 0, 0, r, 'x', 0.018, 8, 1.25)
            for i in range(20):
                a = i / 20 * 2 * np.pi
                p = V3([0, np.cos(a) * r * 0.90, np.sin(a) * r * 0.90])
                b.brettle(p - [w / 2, 0, 0], p + [w / 2, 0, 0], 0.062, 0.008, (0, -np.cos(a), -np.sin(a)), 1.1)
            b.rohr([(-0.30, 0, 0), (w / 2 + 0.05, 0, 0)], 0.026, 'balken', 8, 1, 1.3, v=(.1, .9))
            for i in range(5):
                b.rohr([(-0.13 - i * 0.012, 0.029 * np.cos(a), 0.029 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)], 0.006, 'seil', 4, 6, deckel=False, v=(.2, .8))
        for s in (0.22 + w / 2 + 0.035,):
            for yy in (-0.13, 0.13):
                b.balken((s, yy, 0), (s, 0, zr + 0.02), 0.036, farbe=c)
        b.seil((0.05, -0.01, zr + 0.02), (0.012, -0.02, hoch + 0.02), 0.0055, teile=1)
        b.seil((0.0, -0.02, hoch + 0.13), (0, -aus + 0.0, hoch + 0.112), 0.0055, teile=1)
        ly = -aus - 0.022
        b.seil((0, ly, hoch + 0.08), (0, ly, last[1] + 0.15), 0.0055, teile=1)
        # Steinzange und Block
        for s in (-1, 1):
            b.rohr([(0, ly, last[1] + 0.16), (s * 0.065, ly, last[1] + 0.10), (s * 0.075, ly, last[1] + 0.02), (s * 0.055, ly, last[1])], 0.006, 'eisen', 5, 4, 1.1, v=(.2, .8), deckel=False)
        b.steinblock(0, ly, last[1] - 0.10, 0.13, 0.11, 0.13, 12)


def steinbruch():
    b = Werk(41)
    boden(b, -0.92, 0.92, -0.92, 0.55, 'schotter', (0.95, 0.95, 0.93), saat=3)
    # ---- Bruchwand: hufeisenförmig, zwei Stufen, hinten am höchsten ----
    innen = V3([(0.66, -0.20), (0.62, 0.05), (0.55, 0.26), (0.36, 0.38), (0.06, 0.42), (-0.22, 0.38), (-0.44, 0.28), (-0.54, 0.05), (-0.58, -0.22), (-0.66, -0.42)])
    aussen = V3([(0.95, -0.28), (0.96, 0.10), (0.96, 0.62), (0.72, 0.95), (0.12, 0.96), (-0.38, 0.96), (-0.90, 0.78), (-0.96, 0.28), (-0.96, -0.20), (-0.92, -0.52)])
    hoch = V3([0.10, 0.34, 0.62, 0.98, 1.16, 1.10, 0.86, 0.60, 0.34, 0.07])
    sk = np.linspace(0, 1, len(innen))
    glatt = lambda q, s: np.stack([np.interp(s, sk, q[:, i]) for i in range(q.shape[1])], -1) if q.ndim == 2 else np.interp(s, sk, q)  # noqa: E731
    from scipy.interpolate import PchipInterpolator
    fi, fa, fh = PchipInterpolator(sk, innen), PchipInterpolator(sk, aussen), PchipInterpolator(sk, hoch)
    del glatt
    wand = profil([(0, 0.0, -0.06), (0.06, 0.0, 0.0), (0.36, 0.035, 0.44), (0.40, 0.05, 0.47), (0.56, 0.26, 0.49), (0.60, 0.27, 0.52), (0.94, 0.31, 0.96), (1.0, 0.36, 1.0)])

    def ort_w(S, T_):
        d, h = wand(T_)
        P = fi(S) * (1 - d[..., None]) + fa(S) * d[..., None]
        # Abbaukanten: in Stufen versetzte Pfeiler wie nach dem Abkeilen
        stufig = np.round(np.sin(S * 23) * 1.4) * 0.018 * (T_ > 0.05) * (T_ < 0.97)
        n = einheit(fa(S) - fi(S))
        P = P + n * stufig[..., None]
        return np.concatenate([P, (h * fh(S))[..., None]], -1)
    frisch = lambda Q: np.clip(V3([1.0, 0.97, 0.90]) * (0.80 + 0.22 * np.clip(Q[..., 2:] / 0.9, 0, 1)), 0, 1)  # noqa: E731
    b.felswand(lambda S, T_: ort_w(1 - S, T_), 84, 26, 3.2, 1.6, 'werkstein', frisch, 0.022, 0.9, 8, unruhe=0.2, zelle=0.15)

    kuppe = profil([(0, 0.30, 0.965), (0.12, 0.40, 1.02), (0.30, 0.60, 0.96), (0.62, 0.88, 0.50), (0.85, 1.0, 0.05), (1.0, 1.03, -0.42)])

    def ort_a(S, T_):
        d, h = kuppe(T_)
        P = fi(S) * (1 - d[..., None]) + fa(S) * d[..., None]
        z = np.where(h > 0, h * fh(S), h)
        return np.concatenate([P, z[..., None]], -1)
    b.felswand(lambda S, T_: ort_a(1 - S, T_)[:, :], 54, 18, 4.0, 1.5, 'fels', (0.86, 0.84, 0.81), 0.055, 0.38, 9, zelle=0.24, gruen=0.35)
    # Grasnarbe oben auf der Kuppe
    for i in range(34):
        s = b.r.uniform(0.18, 0.85)
        p = ort_a(V3([[s]]), V3([[b.r.uniform(0.08, 0.35)]]))[0, 0]
        b.gras(p[0], p[1], p[2])
    # lose Blöcke auf der Stufe und am Fuß
    for x, y, z, m, w in ((-0.30, 0.52, 0.545, 0.15, 10), (-0.08, 0.56, 0.575, 0.13, -8), (0.20, 0.55, 0.56, 0.16, 5), (0.40, 0.50, 0.44, 0.11, 24)):
        b.steinblock(x, y, z, m * 1.25, m, m * 0.95, w)
    for x, y, m, w in ((-0.28, 0.24, 0.17, 20), (-0.10, 0.27, 0.14, -12), (0.24, 0.24, 0.16, 35), (-0.40, 0.06, 0.15, 70)):
        b.steinblock(x, y, 0.0, m * 1.3, m, m * 0.85, w)
    for i in range(26):
        a = b.r.uniform(0, 1)
        p = fi(a) * b.r.uniform(0.78, 0.96)
        b.brocken(p[0], p[1], 0.02, b.r.uniform(0.018, 0.05), 'werkstein', b.r.uniform(0.8, 1.0), seiten=5, ringe=3)
    # Leitern
    b.leiter((0.02, 0.29, 0.0), (0.05, 0.44, 0.56), 0.10, 7)
    b.leiter((-0.33, 0.56, 0.53), (-0.36, 0.66, 1.03), 0.09, 6)
    # ---- Kran ----
    tretradkran(b, 0.28, -0.12, -38, last=(0, 0.42))
    # ---- fertige Steine vorne links, gestapelt ----
    for z in range(3):
        for i in range(3 - z):
            for j in range(2):
                b.steinblock(-0.74 + i * 0.185 + z * 0.09, -0.66 + j * 0.15, z * 0.115, 0.175, 0.14, 0.112, b.r.uniform(-3, 3))
    # Holzschlitten mit Block
    with b.an(-0.10, -0.60, 0, 8):
        for s in (-1, 1):
            b.balken((s * 0.10, -0.22, 0.025), (s * 0.10, 0.18, 0.025), 0.04, 0.045, 1.3)
            b.balken((s * 0.10, -0.22, 0.025), (s * 0.10, -0.30, 0.075), 0.035, farbe=1.3)
        for y in (-0.15, 0.0, 0.13):
            b.balken((-0.14, y, 0.06), (0.14, y, 0.06), 0.035, 0.025, 1.3)
        b.seil((-0.10, -0.30, 0.075), (0.0, -0.46, 0.02), 0.006, teile=2); b.seil((0.10, -0.30, 0.075), (0.0, -0.46, 0.02), 0.006, teile=2)
    # ---- Schutzdach der Steinmetze vorne rechts ----
    hx, hy = 0.62, -0.66
    for sx in (-1, 1):
        for sy, h in ((-1, 0.40), (1, 0.52)):
            b.rohr([(hx + sx * 0.24, hy + sy * 0.17, -0.1), (hx + sx * 0.24, hy + sy * 0.17, h)], 0.017, 'rinde', 6, 1, 1.25, v=(.05, .8))
    for sy, h in ((-1, 0.41), (1, 0.53)):
        b.balken((hx - 0.28, hy + sy * 0.17, h), (hx + 0.28, hy + sy * 0.17, h), 0.028, farbe=1.2)
    b.pultdach(hx - 0.25, hx + 0.25, hy + 0.22, hy - 0.24, 0.585, 0.42, 'schindel', 0.03, breite=0.08, reihe=0.085, durch=0.008, moos=0.5)
    b.balken((hx - 0.16, hy - 0.02, 0.10), (hx + 0.12, hy - 0.02, 0.10), 0.13, 0.03, 1.3)
    b.stamm((hx - 0.10, hy - 0.02, -.02), (hx - 0.10, hy - 0.02, 0.09), 0.05, 1.0, 7); b.stamm((hx + 0.06, hy - 0.02, -.02), (hx + 0.06, hy - 0.02, 0.09), 0.05, 1.0, 7)
    b.steinblock(hx - 0.03, hy - 0.02, 0.115, 0.16, 0.12, 0.10, 6)
    # Schubkarre mit Schotter, Hacken, Keile
    with b.an(0.30, -0.70, 0, 200):
        b.rad(0, -0.17, 0.06, 0.06, 'x', 0.02, 6, 1.2)
        for s in (-1, 1):
            b.balken((s * 0.035, -0.17, 0.06), (s * 0.085, 0.24, 0.115), 0.018, farbe=1.4)
            b.balken((s * 0.07, 0.09, 0.09), (s * 0.075, 0.11, 0.0), 0.016, farbe=1.4)
            b.brettle((s * 0.075, -0.08, 0.13), (s * 0.095, 0.11, 0.14), 0.07, 0.010, (s, 0, 0.3), 1.1)
        b.brettle((0, -0.09, 0.095), (0, 0.11, 0.105), 0.15, 0.010, farbe=1.1)
        b.haufen(0, 0.01, 0.10, 0.07, 0.045, 10, 'werkstein', [(1, .97, .9), (.8, .78, .74)], 0.03, unruhe=0.15, seiten=5)
    spitzhacke(b, (-0.12, -0.30, 0.0), (-0.22, -0.22, 0.26)); spitzhacke(b, (0.42, 0.10, 0.0), (0.50, 0.17, 0.28))
    b.fass(0.86, -0.42, 0, 0.07, 0.16, offen=True, inhalt=('wasser', 0.9))
    # Fahnenmast am Kran wäre im Weg: eigener Mast auf der Kuppe
    p = ort_a(V3([[0.44]]), V3([[0.12]]))[0, 0]
    b.wimpelmast(p[0], p[1], p[2] - 0.08, p[2] + 0.30, 0.008)
    return b


def mine(art='eisen'):
    """Stollen im Fels. art: eisen | tief (Fördergerüst mit Seilrad) | gold (Quarzadern, Waschrinne)."""
    b = Werk({'eisen': 53, 'tief': 59, 'gold': 61}[art])
    erz = 'gold' if art == 'gold' else 'erz'
    hell = 0.72 if art == 'gold' else 1.0
    boden(b, -0.94, 0.94, -0.94, 0.45, 'schotter', (0.92, 0.86, 0.80) if art != 'gold' else (0.98, 0.95, 0.88), saat=5)
    px = 0.10            # Mitte des Mundlochs
    pw, ph = 0.36, 0.44  # lichte Weite und Höhe
    yf = 0.10            # Felsfläche am Mundloch
    from scipy.interpolate import PchipInterpolator
    xs = V3([-0.95, -0.72, -0.42, -0.12, 0.10, 0.34, 0.62, 0.84, 0.96])
    ys = V3([0.62, 0.36, 0.20, 0.11, yf, 0.12, 0.17, 0.34, 0.66])
    hs = V3([0.16, 0.62, 0.98, 1.10, 1.02, 1.14, 0.90, 0.52, 0.14])
    s0 = np.linspace(0, 1, len(xs))
    fx, fy, fz = (PchipInterpolator(s0, q) for q in (xs, ys, hs))
    prof = profil([(0, -0.03, -0.30), (0.08, 0.0, 0.0), (0.38, 0.05, 0.52), (0.44, 0.11, 0.60), (0.62, 0.22, 0.94), (0.70, 0.36, 1.0), (0.80, 0.62, 0.86), (0.92, 0.92, 0.38), (1.0, 1.0, -0.40)])

    def ort(S, T_):
        d, h = prof(T_)
        y = fy(S) + d * (0.95 - fy(S)) + 0.05 * np.sin(S * 21) * (T_ < 0.6) * (T_ > 0.05) * (np.abs(fx(S) - px) > 0.3)
        return np.stack([fx(S), y, np.where(h > 0, h * fz(S), h)], -1)
    loch = lambda M: (np.abs(M[:, 0] - px) < pw / 2 + 0.05) & (M[:, 2] < ph + 0.05) & (M[:, 1] < 0.40) & (M[:, 2] > -0.05)  # noqa: E731
    farbe = {'eisen': (0.78, 0.70, 0.63), 'tief': (0.62, 0.60, 0.60), 'gold': (0.78, 0.75, 0.70)}[art]

    def rost(Q):
        c = np.broadcast_to(V3(farbe, float), Q.shape).copy()
        if art != 'gold':      # rostige Läufer unter den Adern
            k = np.clip(np.sin(Q[..., 0] * 13 + 1) * np.sin(Q[..., 0] * 5.3 + Q[..., 2] * 2) * 1.8 - 0.5, 0, 1)[..., None] * (Q[..., 1:2] < 0.5)
            c = c * (1 - k * 0.75) + V3([0.72, 0.42, 0.28]) * k * 0.75
        return c
    b.felswand(ort, 66, 44, 2.9, 2.2, 'fels', rost, 0.06, 0.38, {'eisen': 12, 'tief': 21, 'gold': 33}[art], weg=loch, zelle=0.26, gruen=0.7)
    # Büschel und Sträucher auf der Kuppe
    for i in range(30):
        p = ort(V3([[b.r.uniform(0.15, 0.85)]]), V3([[b.r.uniform(0.66, 0.8)]]))[0, 0]
        b.gras(p[0], p[1], p[2] - 0.01)
    # Erz- bzw. Goldadern: Brocken, die aus der Wand schauen
    for i in range(12 if art != 'gold' else 18):
        s = b.r.uniform(0.12, 0.88)
        if abs(fx(s) - px) < 0.26:
            continue
        p = ort(V3([[s]]), V3([[b.r.uniform(0.14, 0.55)]]))[0, 0]
        b.brocken(p[0], p[1] - 0.005, p[2], b.r.uniform(0.04, 0.085), erz, hell, (1.2, 0.8, 0.9), seiten=6, ringe=4)
    # ---- Stollen: Türstöcke hintereinander, nach hinten dunkel ----
    vorn = -0.03
    for k, y in enumerate((vorn, 0.09, 0.22, 0.36)):
        f = (1.25, 0.8, 0.40, 0.16)[k]
        d = 0.075 if k == 0 else 0.05
        for s in (-1, 1):
            b.balken((px + s * (pw / 2 + 0.035), y, -0.10), (px + s * (pw / 2 - 0.005), y, ph), d, farbe=f)
        b.balken((px - pw / 2 - (0.11 if k == 0 else 0.03), y, ph + d * 0.45), (px + pw / 2 + (0.11 if k == 0 else 0.03), y, ph + d * 0.45), d * 1.05, d * 1.15, f)
    dunkel = lambda y0, y1: V3([[0.55], [0.03]])  # noqa: E731
    for s in (-1, 1):       # Seitenbretter
        for i in range(6):
            z = ph * (i + 0.5) / 6
            P = V3([[(px + s * (pw / 2 + 0.03), vorn, z - ph / 12), (px + s * (pw / 2 + 0.03), vorn, z + ph / 12)], [(px + s * (pw / 2 + 0.03), 0.46, z - ph / 12), (px + s * (pw / 2 + 0.03), 0.46, z + ph / 12)]])
            j = b.r.integers(0, 4)
            b.gitter(P, V3([[0, 0], [.5, .5]]) + b.r.uniform(0, 2), V3([[0.25 * j + .02, 0.25 * j + .23]] * 2), 'bretter', np.repeat(dunkel(0, 1), 2, 1), normal=(-s, 0, 0))
    P = V3([[(px - pw / 2 - .03, vorn, ph + .01), (px + pw / 2 + .03, vorn, ph + .01)], [(px - pw / 2 - .03, 0.46, ph + .01), (px + pw / 2 + .03, 0.46, ph + .01)]])
    b.gitter(P, V3([[0, .4], [0, .4]]), V3([[.02, .02], [.9, .9]]), 'bretter', np.repeat(dunkel(0, 1), 2, 1), normal=(0, 0, -1))
    b.viereck((px - pw / 2 - .05, 0.45, -0.1), (px + pw / 2 + .05, 0.45, -0.1), (px + pw / 2 + .05, 0.45, ph + .06), (px - pw / 2 - .05, 0.45, ph + .06), 'glatt', (0, .4), (.2, .8), 0.008)
    b.gitter(V3([[(px - pw / 2 - .03, vorn, 0.012), (px + pw / 2 + .03, vorn, 0.012)], [(px - pw / 2 - .03, 0.46, 0.012), (px + pw / 2 + .03, 0.46, 0.012)]]), V3([[0, .4], [0, .4]]), V3([[.02, .02], [.95, .95]]), 'schotter', np.repeat(dunkel(0, 1), 2, 1), normal=(0, 0, 1))
    # Vordach aus Bohlen über dem Mundloch, mit Steinen beschwert
    b.pultdach(px - pw / 2 - 0.10, px + pw / 2 + 0.10, yf + 0.07, vorn - 0.14, ph + 0.20, ph + 0.10, 'schindel', 0.03, breite=0.085, reihe=0.085, durch=0.006, moos=0.4)
    for s in (-1, 1):
        b.balken((px + s * (pw / 2 + 0.035), vorn - 0.02, ph - 0.10), (px + s * (pw / 2 + 0.035), vorn - 0.13, ph + 0.075), 0.03, farbe=1.2)
        b.brocken(px + s * 0.18, 0.05, ph + 0.215, 0.035, 'fels', 0.95, seiten=5, ringe=3)
    # Laterne am Türstock
    lx = px + pw / 2 + 0.085
    b.rohr([(lx - 0.05, vorn - 0.04, ph - 0.015), (lx + 0.01, vorn - 0.06, ph - 0.015)], 0.005, 'eisen', 4, 1, deckel=False, v=(.2, .8))
    b.quader(lx - 0.012, vorn - 0.082, ph - 0.095, 0.045, 0.045, 0.06, 'glatt', ton('#f0b85a'))
    b.dreh((lx + 0.010, vorn - 0.06, ph - 0.10), [(0.034, 0), (0.034, 0.008), (0.025, 0.009)], 'eisen', 6, 1.0, v=(.2, .6)); b.dreh((lx + 0.010, vorn - 0.06, ph - 0.036), [(0.036, 0), (0.008, 0.024), (0.004, 0.026)], 'eisen', 6, 1.0, v=(.2, .6))
    # ---- Gleis mit Schwellen, Prellbock, Lore ----
    ende = -0.80
    for y in np.arange(ende + 0.04, 0.34, 0.088):
        b.balken((px - 0.125 + b.r.uniform(-.01, .01), y, 0.024), (px + 0.125 + b.r.uniform(-.01, .01), y + b.r.uniform(-.006, .006), 0.024), 0.036, 0.022, 1.15 if y < 0 else 0.4)
    for s in (-1, 1):
        b.balken((px + s * 0.075, ende, 0.045), (px + s * 0.075, 0.34, 0.045), 0.018, 0.024, 1.35, enden=False)
        b.quader(px + s * 0.075 - 0.007, ende, 0.056, 0.014, 0.34 - ende, 0.007, 'eisen', 1.7, boden=False)
        b.balken((px + s * 0.10, ende - 0.02, -0.05), (px + s * 0.10, ende - 0.02, 0.15), 0.04, farbe=1.3)
    b.balken((px - 0.15, ende - 0.02, 0.13), (px + 0.15, ende - 0.02, 0.13), 0.045, farbe=1.3)

    def lore(y, voll=True):
        with b.an(px, y, 0.062):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.rad(sx * 0.075, sy * 0.085, 0.035, 0.036, 'x', 0.016, 5, 1.0)
            for sy in (-1, 1):
                b.balken((-0.09, sy * 0.085, 0.036), (0.09, sy * 0.085, 0.036), 0.014, streifen='eisen', enden=False)
            b.balken((0, -0.17, 0.066), (0, 0.17, 0.066), 0.13, 0.024, 1.1)
            u, o_, l, h, z = 0.080, 0.115, (0.125, 0.15), 0.135, 0.078
            for i in range(4):       # Wände aus Bohlen, oben breiter
                t0, t1 = i / 4, (i + 1) / 4
                tm = (t0 + t1) / 2
                wx, wy = u + (o_ - u) * tm, l[0] + (l[1] - l[0]) * tm
                for s in (-1, 1):
                    b.brettle((s * wx, -wy, z + h * tm), (s * wx, wy, z + h * tm), h / 4 * 1.02, 0.013, (s, 0, -0.25), 1.05)
                    b.brettle((-wx, s * wy, z + h * tm), (wx, s * wy, z + h * tm), h / 4 * 1.02, 0.013, (0, s, -0.18), 1.05)
            for s in (-1, 1):
                for yy in (-0.09, 0.09):
                    b.balken((s * (u + 0.010), yy, z), (s * (o_ + 0.012), yy, z + h + 0.004), 0.018, 0.006, 1.3, streifen='eisen', enden=False)
                b.balken((-o_ - 0.008, s * (l[1] + 0.004), z + h), (o_ + 0.008, s * (l[1] + 0.004), z + h), 0.012, 0.018, 1.2, streifen='eisen', enden=False)
                b.balken((s * (o_ + 0.004), -l[1], z + h), (s * (o_ + 0.004), l[1], z + h), 0.012, 0.018, 1.2, streifen='eisen', enden=False)
            if voll:
                b.kugel((0, 0, z + h * 0.72), 0.12, erz, hell * 0.9, 9, 3, (0.85, 1.15, 0.42), 0.08, halb=True)
                for _ in range(12):
                    b.brocken(b.r.uniform(-.075, .075), b.r.uniform(-.11, .11), z + h + b.r.uniform(-0.005, 0.03), b.r.uniform(0.022, 0.04), erz, hell * b.r.uniform(0.9, 1.0), seiten=5, ringe=3)
    lore(-0.42)
    # ---- Erzhaufen rechts vorne in einer Bohlenbucht ----
    hx, hy = 0.62, -0.52
    for x0_, y0_, x1_, y1_ in ((hx - 0.27, hy + 0.22, hx + 0.29, hy + 0.22), (hx + 0.29, hy + 0.22, hx + 0.29, hy - 0.22)):
        for i in range(4):
            b.brettle((x0_, y0_, 0.035 + i * 0.06), (x1_, y1_, 0.035 + i * 0.06), 0.057, 0.02, (0, -1, 0) if y0_ == y1_ else (-1, 0, 0), 1.0)
        for t in (0.04, 0.5, 0.96):
            x, y = x0_ + (x1_ - x0_) * t, y0_ + (y1_ - y0_) * t
            b.balken((x + (0.02 if x0_ == x1_ else 0), y + (0.02 if y0_ == y1_ else 0), -0.08), (x + (0.02 if x0_ == x1_ else 0), y + (0.02 if y0_ == y1_ else 0), 0.29), 0.032, farbe=1.2)

    def berg(S, T_):
        w = S * 2 * np.pi
        r = (1 - T_) * 1.0
        z = 0.25 * (1 - r ** 1.3)
        return np.stack([hx + 0.02 + np.cos(w) * r * 0.25, hy + 0.02 + np.sin(w) * r * 0.21, z - 0.01], -1)
    b.felswand(berg, 18, 8, 1.6, 0.4, erz, hell, 0.022, 0.85, 4, zelle=0.07)
    for _ in range(34):
        w, r = b.r.uniform(0, 6.28), np.sqrt(b.r.uniform(0, 1)) * 1.05
        b.brocken(hx + 0.02 + np.cos(w) * r * 0.24, hy + 0.02 + np.sin(w) * r * 0.21, 0.25 * (1 - min(r, 1) ** 1.3) + 0.004, b.r.uniform(0.02, 0.045), erz, hell * b.r.uniform(0.85, 1.0), seiten=5, ringe=3)
    # Geleucht, Werkzeug
    spitzhacke(b, (hx - 0.30, hy - 0.05, 0.0), (hx - 0.24, hy + 0.10, 0.29)); spitzhacke(b, (hx - 0.36, hy + 0.05, 0.0), (hx - 0.29, hy + 0.17, 0.28))
    if art == 'eisen':
        # Werkzeughütte links: Bretter, Schindeldach
        x0, x1, y0, y1, zt, zf = -0.88, -0.36, -0.42, 0.02, 0.36, 0.60
        b.quader(x0 - 0.02, y0 - 0.02, -0.45, x1 - x0 + 0.04, y1 - y0 + 0.04, 0.50, 'bruchstein')
        for i, (p, q) in enumerate(ring(b, x0, x1, y0, y1)):
            with b.seite(p, q) as l:
                b.wand(0, l, 0.04, zt, 'balken', 0.3, raster=0.3)
                auf = (lambda x: zt + (zf - zt - 0.03) * (1 - abs(x - l / 2) / (l / 2))) if i in (1, 3) else None  # noqa: B023,E731
                if auf:
                    b.giebel(0, l, zt, zf - zt - 0.03, 'balken', 0.3, y=0.003)
                b.bretterwand(0, l, 0.05, zt, 0.062, 1.05, oben=auf)
                if i == 0:
                    b.tuer(l * 0.32, 0.05, 0.19, 0.29, 0, 0.0, y=-0.014, pfosten=0.026, stufe=False)
                    b.fenster(l * 0.75, 0.16, 0.12, 0.12, 2, y=-0.014, rahmen=0.02)
        b.satteldach(x0, x1, y0, y1, zt + 0.03, zf, 'schindel', ueber=0.06, giebel=0.06, breite=0.08, reihe=0.08, moos=0.6)
        b.fass(-0.30, -0.36, 0, 0.07, 0.17)
        b.handkarren(-0.55, -0.66, 78, 0.36)
        with b.an(-0.55, -0.66, 0, 78):
            b.haufen(0, 0, 0.15, 0.10, 0.05, 12, erz, [(1, 1, 1), (.85, .85, .85)], 0.034, unruhe=0.15, seiten=5)
    elif art == 'tief':
        # Fördergerüst über dem Schacht links vorne
        gx, gy, gh = -0.52, -0.32, 1.22
        for (a, c) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            for i in range(3):
                b.balken((gx + a[0] * 0.20, gy + a[1] * 0.20, 0.03 + i * 0.052), (gx + c[0] * 0.20, gy + c[1] * 0.20, 0.03 + i * 0.052), 0.05, 0.05, 1.15)
        b.viereck((gx - .19, gy - .19, 0.05), (gx + .19, gy - .19, 0.05), (gx + .19, gy + .19, 0.05), (gx - .19, gy + .19, 0.05), 'glatt', (0, .4), (.2, .8), 0.012)
        unten, oben_ = 0.27, 0.10
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.balken((gx + sx * unten, gy + sy * unten, -0.1), (gx + sx * oben_, gy + sy * oben_, gh), 0.05, farbe=1.25)
        for z in (0.34, 0.66, 0.96):
            k = unten + (oben_ - unten) * z / gh
            for a, c in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                b.balken((gx + a[0] * k, gy + a[1] * k, z), (gx + c[0] * k, gy + c[1] * k, z), 0.034, farbe=1.2)
                k2 = unten + (oben_ - unten) * (z + 0.29) / gh
                if z < 0.9:
                    b.balken((gx + a[0] * k, gy + a[1] * k, z + 0.02), (gx + c[0] * k2, gy + c[1] * k2, z + 0.29), 0.024, farbe=1.2)
        for sy in (-1, 1):
            b.balken((gx - 0.16, gy + sy * 0.10, gh + 0.02), (gx + 0.16, gy + sy * 0.10, gh + 0.02), 0.045, farbe=1.25)
        b.rad(gx, gy, gh + 0.10, 0.17, 'y', 0.028, 8, 1.35)
        b.balken((gx, gy - 0.13, gh + 0.10), (gx, gy + 0.13, gh + 0.10), 0.03, streifen='eisen')
        for sy in (-1, 1):
            b.balken((gx, gy + sy * 0.10, gh), (gx, gy + sy * 0.10, gh + 0.12), 0.05, farbe=1.2)
        b.seil((gx - 0.17, gy, gh + 0.10), (gx - 0.02, gy, 0.42), 0.007, teile=1)
        # Förderkübel mit Erz im Seil
        b.fass(gx - 0.02, gy, 0.22, 0.085, 0.16, offen=True, inhalt=(erz, 1.0))
        b.rohr([(gx - 0.09, gy, 0.37), (gx - 0.02, gy, 0.45), (gx + 0.05, gy, 0.37)], 0.005, 'eisen', 4, 4, deckel=False, v=(.2, .8))
        # Haspel (Seilwinde) davor
        wx, wy = -0.36, -0.76
        b.seil((gx + 0.17, gy, gh + 0.10), (wx, wy, 0.24), 0.007, teile=1)
        for s in (-1, 1):
            for d in (-0.09, 0.09):
                b.balken((wx + s * 0.16, wy + d, -0.05), (wx + s * 0.16, wy, 0.25), 0.032, farbe=1.25)
            b.rohr([(wx + s * 0.18, wy, 0.21), (wx + s * 0.22, wy, 0.21), (wx + s * 0.22, wy, 0.30 if s > 0 else 0.12), (wx + s * 0.29, wy, 0.30 if s > 0 else 0.12)], 0.008, 'eisen', 5, 6, 1.2, v=(.2, .8), deckel=False)
        b.rohr([(wx - 0.18, wy, 0.21), (wx + 0.18, wy, 0.21)], 0.045, 'seil', 9, 1, 1.0, v=(0.0, 1.0))
        b.fass(-0.80, -0.70, 0, 0.075, 0.18)
    else:
        # Waschrinne mit Wasser, Schütte und Wasserrad-Zulauf links; Goldpfannen, Truhe
        pts = [(-0.90, -0.02, 0.46), (-0.74, -0.30, 0.33), (-0.60, -0.58, 0.20)]
        for (a, c) in zip(pts[:-1], pts[1:]):
            a, c = V3(a), V3(c)
            t = einheit(c - a); q = einheit(np.cross(t, [0, 0, 1.0])); n = np.cross(q, t)
            b.brett(a, c, 0.15, 0.014, n, 'bretter', 0.9, (0.02, 0.98))
            for s in (-1, 1):
                b.brettle(a + q * s * 0.078 + n * 0.03, c + q * s * 0.078 + n * 0.03, 0.075, 0.013, q * s, 1.1)
            b.gitter(np.stack([np.stack([a - q * 0.07, a + q * 0.07]), np.stack([c - q * 0.07, c + q * 0.07])]) + n * 0.026, V3([[0, .02], [.34, .36]]), V3([[0, 1], [0, 1.0]]), 'wasser', 1.0, normal=n)
            for k in range(4):
                m = a + (c - a) * (k + 0.5) / 4 + n * 0.026
                b.balken(m - q * 0.07, m + q * 0.07, 0.012, 0.014, 1.2, enden=False)
            for m in (a + (c - a) * 0.12, a + (c - a) * 0.88):
                for s in (-1, 1):
                    b.balken((m[0] + q[0] * s * 0.12, m[1] + q[1] * s * 0.12, -0.05), m + q * s * 0.075, 0.026, farbe=1.2)
        b.dreh((-0.55, -0.70, 0), [(0.14, 0.0), (0.16, 0.10), (0.165, 0.115), (0.145, 0.115), (0.14, 0.08)], 'bretter', 14, 0.95, v=(0.02, 0.24))
        b.scheibe((-0.55, -0.70, 0.095), 0.145, 1.0, 'wasser', 14)
        b.dreh((-0.55, -0.70, 0), [(0.162, 0.05), (0.166, 0.07)], 'eisen', 14, 1.0, v=(0.2, 0.4))
        for x, y, w in ((-0.30, -0.70, 0), (-0.28, -0.52, 1)):
            b.dreh((x, y, 0.014), [(0.045, 0), (0.085, 0.022), (0.088, 0.024), (0.045, 0.010)], 'eisen', 12, 1.3, v=(.2, .8))
            b.scheibe((x, y, 0.024), 0.055, 1.0, 'eisen', 10)
            b.haufen(x, y, 0.024, 0.03, 0.008, 8, 'glatt', [ton('#e0a52c'), ton('#c98a1e')], 0.009, seiten=5, ringe=2)
        # Kiste mit Gold auf einem Tisch unter kleinem Dach
        b.kiste(-0.48, -0.16, 0, 0.24, 0.17, 0.15, -20, offen=True)
        with b.an(-0.48, -0.16, 0, -20):
            b.haufen(0, 0, 0.10, 0.085, 0.045, 22, 'glatt', [ton('#e6ad33'), ton('#c98a1e'), ton('#f0c65a')], 0.024, mass=(1.2, 0.8, 0.7), seiten=5, ringe=3)
        b.stamm((-0.84, -0.62, -.02), (-0.84, -0.62, 0.13), 0.07, 1.0, 9, duenn=1.0)
        spitzhacke(b, (-0.80, -0.75, 0.0), (-0.86, -0.66, 0.27))
    p = ort(V3([[0.60]]), V3([[0.68]]))[0, 0]
    b.wimpelmast(p[0], p[1], p[2] - 0.08, p[2] + 0.30, 0.008)
    return b


MODELLE.update(steinbruch=steinbruch, erzmine=lambda: mine('eisen'), tiefeErzmine=lambda: mine('tief'), goldmine=lambda: mine('gold'))


# ---------------------------------------------------------------------------------------------------- Marktplatz
APFEL = [ton('#a8402a'), ton('#b9562c'), ton('#a7a044'), ton('#c08a3a')]
KOHL = [ton('#7d9a4a'), ton('#93a95c'), ton('#6a8a45')]
RUEBE = [ton('#c4692c'), ton('#b85a28'), ton('#cf7a36')]
ZWIEBEL = [ton('#b9813f'), ton('#a66a34'), ton('#c99b5c')]


def fische(b, x, y, z, n=5, l=0.12, winkel=0.0):
    """Fische nebeneinander auf dem Brett."""
    with b.an(x, y, z, winkel):
        for i in range(n):
            xx = (i - (n - 1) / 2) * l * 0.30
            s = b.r.uniform(-0.01, 0.01)
            b.rohr([(xx + s, -l * 0.5, 0.008), (xx + s, -l * 0.25, 0.013), (xx, l * 0.12, 0.012), (xx - s, l * 0.36, 0.006)], (0.006, 0.017, 0.014, 0.004), 'fisch', 6, 3, V3([1.0, 0.94, 0.86]) * b.r.uniform(0.85, 1.05), v=(0.05, 0.95), deckel=False)
            b.viereck((xx - s - 0.003, l * 0.34, 0.008), (xx - s + 0.003, l * 0.34, 0.008), (xx - s + 0.016, l * 0.5, 0.008), (xx - s - 0.016, l * 0.5, 0.008), 'fisch', (0.1, 0.14), (0.1, 0.3), 0.8)


def brote(b, x, y, z, n=6, r=0.07):
    for i in range(n):
        a = i * 2.4
        q = r * np.sqrt((i + 0.3) / n)
        b.kugel((x + np.cos(a) * q, y + np.sin(a) * q, z + 0.012 + 0.016 * (i < n // 3)), 0.036, 'brot', b.r.uniform(1.0, 1.2), 9, 4, (1.35, 0.9, 0.72) if i % 2 else (0.95, 0.95, 0.75))


def krug(b, x, y, z, h=0.10, farbe='#b8693f'):
    r = h * 0.42
    c = ton(farbe) * b.r.uniform(0.9, 1.08)
    b.dreh((x, y, z), [(r * 0.55, 0), (r * 0.95, h * 0.3), (r, h * 0.5), (r * 0.55, h * 0.82), (r * 0.62, h), (r * 0.48, h * 0.99), (r * 0.40, h * 0.8)], 'glatt', 10, c, v=(0.1, 0.9))
    b.rohr([(x + r * 0.58, y, z + h * 0.93), (x + r * 1.25, y, z + h * 0.80), (x + r * 0.98, y, z + h * 0.45)], h * 0.055, 'glatt', 5, 4, c, v=(.2, .8), deckel=False)


def stand(b, x, y, winkel, farben, ware, breit=0.72, tief=0.34, zacken=True):
    """Marktstand: gezimmertes Gestell, Theke mit Bretterfront, durchhängende Plane, Ware in Körben und auf Brettern (Vorderseite −y)."""
    r = b.r
    with b.an(x, y, 0.03, winkel):
        w, h = breit / 2, 0.27
        hv, hh = 0.56, 0.68
        for sx in (-1, 1):
            b.balken((sx * w, -0.20, 0), (sx * w, -0.20, hv), 0.032, farbe=1.3)
            b.balken((sx * w, 0.26, 0), (sx * w, 0.26, hh), 0.032, farbe=1.3)
            b.balken((sx * w, -0.20, hv - 0.13), (sx * w, -0.08, hv + 0.02), 0.02, farbe=1.3)
            b.balken((sx * w, -0.24, hv + 0.0), (sx * w, 0.30, hh + 0.0), 0.026, farbe=1.3)
            b.balken((sx * w, -0.20, h - 0.05), (sx * w, 0.26, h - 0.05), 0.024, farbe=1.2)
        b.balken((-w - 0.03, -0.21, hv + 0.012), (w + 0.03, -0.21, hv + 0.012), 0.026, farbe=1.3)
        b.balken((-w - 0.03, 0.27, hh + 0.012), (w + 0.03, 0.27, hh + 0.012), 0.026, farbe=1.3)
        b.plane((-w - 0.05, 0.30, hh + 0.062), (w + 0.05, 0.30, hh + 0.062), (w + 0.05, -0.29, hv + 0.028), (-w - 0.05, -0.29, hv + 0.028), farben, 8, 0.012, saum=0.055, zacken=zacken)
        # Theke mit Bretterfront, vorne schräges Auslagebrett
        with b.an(0, -0.155, 0):
            with b.seite((-w + 0.02, 0), (w - 0.02, 0)) as l:
                b.bretterwand(0, l, 0.02, h - 0.01, 0.075, 1.15)
        for k in range(3):
            b.brettle((-w, -0.13 + k * 0.09, h), (w, -0.13 + k * 0.09, h), 0.088, 0.018, farbe=1.3)
        b.brettle((-w, 0.21, h + 0.12), (w, 0.21, h + 0.12), 0.09, 0.014, farbe=1.2)     # Regal hinten
        o = h + 0.010
        if ware == 'gemuese':
            for i, (f, g, n) in enumerate(((APFEL, 0.022, 20), (KOHL, 0.042, 7), (RUEBE, 0.020, 20), (ZWIEBEL, 0.022, 18))):
                xx = -w + 0.10 + i * (breit - 0.20) / 3
                b.korb(xx, -0.10, o, 0.080, 0.055)
                b.haufen(xx, -0.10, o + 0.045, 0.062, 0.030, n, 'glatt' if i != 1 else 'laub', f, g, seiten=7, ringe=3)
            for i in range(3):
                b.korb(-0.2 + i * 0.2, 0.05, o, 0.065, 0.05); b.haufen(-0.2 + i * 0.2, 0.05, o + 0.042, 0.05, 0.025, 12, 'glatt', (KOHL, APFEL, RUEBE)[i], 0.02, seiten=6, ringe=3)
        elif ware == 'fisch':
            for i, xx in enumerate((-0.22, 0.0, 0.22)):
                b.quader(xx - 0.095, -0.17, o, 0.19, 0.15, 0.014, 'bretter', 0.9)
                fische(b, xx, -0.095, o + 0.016, 6, 0.13, r.uniform(-8, 8))
            b.fass(-0.20, 0.06, o, 0.05, 0.07, offen=True, inhalt=('fisch', 1.0)); b.fass(0.16, 0.06, o, 0.055, 0.075, offen=True, inhalt=('fisch', 0.9))
            for i in range(5):
                xx = -0.24 + i * 0.12
                b.rohr([(xx, -0.215, hv - 0.02), (xx, -0.215, hv - 0.07), (xx + 0.004, -0.215, hv - 0.13)], (0.003, 0.016, 0.004), 'fisch', 6, 3, (0.9, 0.75, 0.55), v=(.05, .95), deckel=False)
        elif ware == 'tuch':
            for i, c in enumerate((OCKER, LEINEN, SALBEI, ROSE, NUSS)):
                xx = -w + 0.10 + i * (breit - 0.20) / 4
                b.rohr([(xx, -0.16, o + 0.034), (xx, 0.05, o + 0.034)], 0.034, 'tuch', 9, 1, c, v=(0.0, 0.9))
                if i < 4:
                    b.rohr([(xx + 0.065, -0.15, o + 0.090), (xx + 0.065, 0.04, o + 0.090)], 0.031, 'tuch', 9, 1, (NUSS, SALBEI, OCKER, LEINEN)[i], v=(0.0, 0.9))
            b.tuchbahn((-0.30, -0.185, h + 0.012), (-0.10, -0.185, h + 0.012), 0.20, OCKER, 3, 0.008)
            b.tuchbahn((0.04, -0.185, h + 0.012), (0.24, -0.185, h + 0.012), 0.18, ROSE, 3, 0.008)
        elif ware == 'brot':
            for i, xx in enumerate((-0.25, -0.05, 0.16)):
                b.korb(xx, -0.09, o, 0.085, 0.045, oval=0.85); brote(b, xx, -0.09, o + 0.040, 6, 0.055)
            for i in range(3):          # Käselaibe
                b.dreh((-0.22 + i * 0.13, 0.06, o), [(0.001, 0), (0.05, 0.003), (0.053, 0.022), (0.05, 0.042), (0.001, 0.045)], 'glatt', 12, ton(('#d9a948', '#caa05a', '#e0b85c')[i]), v=(.1, .9))
            b.dreh((0.22, 0.06, o), [(0.001, 0), (0.05, 0.003), (0.053, 0.022), (0.05, 0.042), (0.001, 0.045)], 'glatt', 12, ton('#cf9a3c'), v=(.1, .9)); b.dreh((0.22, 0.06, o + 0.046), [(0.001, 0), (0.044, 0.003), (0.046, 0.02), (0.044, 0.038), (0.001, 0.04)], 'glatt', 12, ton('#e0b85c'), v=(.1, .9))
        elif ware == 'topf':
            fs = ('#b8693f', '#a75a35', '#8f8063', '#c08a5a', '#6f7a5c')
            for i in range(7):
                krug(b, -w + 0.07 + i * (breit - 0.14) / 6, -0.12 + 0.02 * (i % 2), o, r.uniform(0.075, 0.115), fs[i % 5])
            for i in range(5):
                xx = -w + 0.12 + i * (breit - 0.22) / 4
                b.dreh((xx, 0.03, o), [(0.022, 0), (0.05, 0.03), (0.054, 0.036), (0.02, 0.008), (0.001, 0.008)], 'glatt', 11, ton(fs[(i * 2 + 1) % 5]), v=(.1, .9))
        for i in range(4):               # Kleinkram auf dem Regal
            xx = -w + 0.11 + i * (breit - 0.22) / 3
            if ware in ('topf', 'fisch'):
                krug(b, xx, 0.21, h + 0.128, r.uniform(0.07, 0.10), ('#8f8063', '#b8693f')[i % 2])
            elif ware == 'tuch':
                b.kugel((xx, 0.21, h + 0.155), 0.034, 'garn', (OCKER, ROSE, SALBEI, LEINEN)[i], 8, 4, unruhe=0.04)
            else:
                b.kiste(xx, 0.21, h + 0.128, 0.11, 0.08, 0.06)


def wagen(b, x, y, winkel):
    b.handkarren(x, y, winkel, 0.34)
    with b.an(x, y, 0, winkel):
        b.sack(-0.09, 0.03, 0.15, 0.06, 0.11, (0.80, 0.70, 0.52), liegt=False); b.sack(0.06, -0.03, 0.15, 0.06, 0.12, (0.74, 0.64, 0.46)); b.sack(0.0, 0.07, 0.15, 0.055, 0.10, (0.84, 0.76, 0.6))


def markt():
    """Marktplatz 3 × 3: Gassen von der Mitte jeder Seite zum Brunnen bleiben frei (mind. 0,9 breit), Stände nur in den Ecken."""
    b = Werk(71)
    R, G = 1.44, 0.47
    zp = 0.03
    hp = b.bild.hoehe('pflaster')
    # ---- Pflaster: vier Eckflächen gerade verlegt, Gassen quer, um den Brunnen in Ringen ----
    ri = 0.80
    n = 32
    w = np.linspace(0, 2 * np.pi, n + 1)
    ringe = np.linspace(0.36, ri, 4)
    aussen = np.stack([np.cos(w), np.sin(w)], -1)
    for a, c in zip(ringe[:-1], ringe[1:]):
        P = np.stack([np.c_[aussen * a, np.full(n + 1, zp + 0.004)], np.c_[aussen * c, np.full(n + 1, zp + 0.002)]])
        b.gitter(P, w[None] * round((a + c) / 2 * 2 * np.pi) / (2 * np.pi), V3([[0.0], [(c - a) / hp]]) + a, 'pflaster', b.r.uniform(0.86, 0.96), normal=(0, 0, 1))
    # Platzfläche: durchlaufendes Muster, Schnitte nur an den Bändern und an den Bildkanten; unter den Ringen ausgespart
    grenzen = lambda extra: np.unique(np.round(np.concatenate([np.linspace(-R, R, 13), [-G, G], extra]), 5))  # noqa: E731
    kx, ky = grenzen([]), grenzen(np.arange(-2, 3) * hp)
    for x0, x1 in zip(kx[:-1], kx[1:]):
        for y0, y1 in zip(ky[:-1], ky[1:]):
            X, Y = np.meshgrid([x0, x1], [y0, y1])
            r = np.hypot(X, Y)
            if r.max() < ri - 0.03:
                continue
            gasse = min(abs(X.mean()), abs(Y.mean())) < G
            feld = (abs(X.mean()) < G) * 0.7 + (Y.mean() > 0) * 0.31
            v0 = np.floor(Y.mean() / hp)
            Z = zp - 0.003 - 0.022 * (r < ri - 0.05) - 0.02 * (np.maximum(np.abs(X), np.abs(Y)) > R - 0.01)
            b.gitter(np.stack([X, Y, Z], -1), X + feld, np.clip(Y / hp - v0, 0, 1), 'pflaster', 0.97 if gasse else 0.88, normal=(0, 0, 1))
    # Fugen-Bänder aus hellen Platten entlang der Gassen (führen das Auge, decken die Kachelnähte)
    for s in (-1, 1):
        for q in range(4):
            with b.an(0, 0, 0, q * 90):
                x = 0.66
                while x < R - 0.06:
                    l = b.r.uniform(0.13, 0.20)
                    l = min(l, R - 0.02 - x)
                    b.quader(x, s * G - 0.032, -0.02, l - 0.006, 0.064, 0.02 + zp + b.r.uniform(0.004, 0.008), 'quader', b.r.uniform(0.80, 0.95), fase=0.006, boden=False)
                    x += l
    # Kranz aus Platten um die Ringe, Randsteine außen (an den Gassen abgesenkt)
    for i in range(26):
        a0, a1 = i / 26 * 2 * np.pi, (i + 0.96) / 26 * 2 * np.pi
        c, s = np.cos([a0, a1]), np.sin([a0, a1])
        u = b.r.integers(0, 8) * 0.25 + 0.02
        ra, rb = ri - 0.045, ri + 0.035
        zz = zp + b.r.uniform(0.006, 0.010)
        b.viereck((ra * c[0], ra * s[0], zz), (rb * c[0], rb * s[0], zz), (rb * c[1], rb * s[1], zz), (ra * c[1], ra * s[1], zz), 'quader', (u, u + 0.2), (0.1, 0.9), b.r.uniform(0.8, 0.96))
    for q in range(4):
        with b.an(0, 0, 0, q * 90):
            x = -R
            while x < R - 0.01:
                l = min(b.r.uniform(0.15, 0.24), R - x)
                tiefer = abs(x + l / 2) < G + 0.03
                b.quader(x + 0.003, -R - 0.035, -0.45 if not tiefer else -0.45, l - 0.006, 0.07, 0.45 + (zp + 0.004 if tiefer else zp + 0.035), 'quader', b.r.uniform(0.78, 0.95), fase=0.009, boden=False)
                x += l
    # ---- Brunnen: achteckiges Becken mit Säule, Schale und vier Wasserstrahlen ----
    def acht(r0, r1, z0, z1, farbe=1.0, streifen='quader'):
        """Achteckiger Mauerring mit Gesims."""
        e = np.linspace(0, 2 * np.pi, 9) + np.pi / 8
        for i in range(8):
            p, q = V3([np.cos(e[i]), np.sin(e[i]), 0]), V3([np.cos(e[i + 1]), np.sin(e[i + 1]), 0])
            u = i * 0.25 + 0.012
            c = farbe * b.r.uniform(0.9, 1.05)
            b.tafel(p * r1 + [0, 0, z0], q * r1 + [0, 0, z0], q * r1 + [0, 0, z1], p * r1 + [0, 0, z1], streifen, (u, u + 0.226), (0.05, 0.95), c)
            b.tafel(q * r0 + [0, 0, z0], p * r0 + [0, 0, z0], p * r0 + [0, 0, z1], q * r0 + [0, 0, z1], streifen, (u, u + 0.2), (0.05, 0.95), c * 0.7)
            b.tafel(p * r1 + [0, 0, z1], q * r1 + [0, 0, z1], q * r0 + [0, 0, z1], p * r0 + [0, 0, z1], streifen, (u, u + 0.226), (0.3, 0.9), min(c * 1.12, 1.1))
    acht(0.335, 0.50, -0.02, 0.045, 0.85, 'werkstein')
    acht(0.335, 0.41, 0.03, 0.20, 0.95)
    acht(0.315, 0.435, 0.20, 0.235, 1.08)
    b.scheibe((0, 0, 0.170), 0.355, 1.0, 'wasser', 16)
    b.dreh((0, 0, 0.04), [(0.10, 0), (0.10, 0.10), (0.075, 0.14), (0.058, 0.18), (0.055, 0.34), (0.075, 0.37), (0.12, 0.40), (0.205, 0.45), (0.215, 0.475), (0.19, 0.475), (0.15, 0.45)], 'werkstein', 16, 0.92, v=(0.05, 0.95))
    b.scheibe((0, 0, 0.503), 0.175, 1.0, 'wasser', 14)
    b.dreh((0, 0, 0.49), [(0.045, 0), (0.04, 0.04), (0.028, 0.09), (0.03, 0.15), (0.055, 0.175), (0.06, 0.19), (0.03, 0.20), (0.035, 0.22), (0.045, 0.245), (0.035, 0.275), (0.012, 0.292), (0.008, 0.32), (0.001, 0.335)], 'werkstein', 12, 0.95, v=(0.05, 0.95))
    for i in range(4):
        a = i * np.pi / 2 + np.pi / 4
        d = V3([np.cos(a), np.sin(a), 0])
        b.quader(*(d * 0.205 + [-0.018, -0.018, 0.475]), 0.036, 0.036, 0.022, 'werkstein', 0.9)
        t = np.linspace(0, 1, 7)
        b.rohr([d * (0.215 + 0.085 * s) + [0, 0, 0.49 - 0.32 * s * s] for s in t], (0.008, 0.007, 0.008, 0.010), 'wasser', 5, 6, (1.0, 1.0, 1.0), v=(.1, .9), deckel=False)
        for r_ in (0.022, 0.034):
            b.dreh(d * 0.30 + [0, 0, 0.170], [(r_, 0), (r_ + 0.004, 0.004), (r_ + 0.008, 0)], 'wasser', 9, 1.0, v=(.2, .4))
    # Eimer am Rand
    b.fass(0.375, -0.10, 0.235, 0.034, 0.055, offen=True, inhalt=('wasser', 1.0))
    # ---- Stände in den Ecken, Theke zum Brunnen bzw. zur Gasse ----
    e = 1.01
    stand(b, -e, -0.90, 90, (OCKER, LEINEN), 'gemuese')               # vorne links, öffnet zur Mittelgasse
    stand(b, e, -0.90, -90, (SALBEI, LEINEN), 'fisch')                # vorne rechts
    stand(b, -0.98, 1.06, 0, (NUSS, LEINEN), 'tuch')                  # hinten links, öffnet nach vorn
    stand(b, 0.90, 1.10, 0, (ROSE, LEINEN), 'brot', 0.66)             # hinten rechts
    # ---- Töpfer ohne Stand: Ware auf Stroh und einem niedrigen Brett, neben der Quergasse ----
    b.kugel((-1.17, 0.64, zp - 0.004), 0.17, 'stroh', 0.95, 12, 3, (1.35, 0.75, 0.14), 0.12, halb=True)
    fs = ('#b8693f', '#a75a35', '#8f8063', '#c08a5a', '#6f7a5c')
    for i, (x, y, h) in enumerate(((-1.33, 0.60, .13), (-1.24, 0.70, .17), (-1.20, 0.58, .11), (-1.10, 0.68, .15), (-1.05, 0.58, .10), (-1.31, 0.72, .10), (-0.99, 0.66, .12))):
        krug(b, x, y, zp + 0.012, h, fs[i % 5])
    # Vorräte hinter den Theken
    b.fass(-1.32, -1.32, zp, 0.075, 0.18); b.fass(1.33, -1.33, zp, 0.075, 0.17, offen=True, inhalt=('fisch', 0.95))
    b.kiste(-0.62, -1.32, zp, 0.15, 0.13, 0.11, 12); b.haufen(-0.62, -1.32, zp + 0.11, 0.05, 0.02, 9, 'glatt', APFEL, 0.022)
    b.kiste(0.62, -1.33, zp, 0.17, 0.13, 0.10, -8)
    b.sack(-0.61, 1.33, zp, 0.07, 0.14); b.sack(-0.72, 1.36, zp, 0.065, 0.13, (0.72, 0.62, 0.46))
    b.korb(-1.36, 1.36, zp, 0.075, 0.09); b.haufen(-1.36, 1.36, zp + 0.07, 0.05, 0.03, 9, 'garn', [OCKER, ROSE, SALBEI, LEINEN], 0.03)
    wagen(b, 1.04, 0.64, 82)
    # Laternenpfahl und Fahnenmast
    b.wimpelmast(1.38, 1.38, 0.0, 1.30, 0.014)
    return b


MODELLE['markt'] = markt

# Kantenlänge der Baugrundstücke in Feldern (sonst 2)
FELDER = dict(markt=3)
