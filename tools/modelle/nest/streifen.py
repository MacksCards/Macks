"""Oberflächenbild des Piratennests: alle Materialien als waagerechte Streifen in EINEM Bild (1024 × 2048), wie beim Dorf.

Alles gerechnet (Höhenfeld mit Farbe), nichts fotografiert. Leitfarben: silbergraues Treibholz, dunkel geteerte Schiffsplanken
mit abgeplatzter Farbe, fleckiges Segeltuch, Rost. Jeder Streifen ist 2 Felder lang und läuft seitlich nahtlos weiter.
Aufruf:  $BLENDER_PY tools/modelle/nest/streifen.py <arbeitsordner>   → nest-farbe.png, nest-normal.png, nest-orm.png
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from dorf import streifen as D  # noqa: E402
from dorf.streifen import B, H, DICHTE, LANG, RAND, lin, srgb, rausch, stufe, mische, feld  # noqa: E402

STREIFEN = [('planken', 320), ('bohlen', 256), ('stamm', 112), ('segel', 360), ('schindel', 176), ('eisen', 96), ('seil', 56), ('fass', 112),
            ('netz', 112), ('stein', 104), ('rest', 120), ('flagge', 224)]
assert sum(h for _, h in STREIFEN) == H, sum(h for _, h in STREIFEN)
LAGE = {}
_y = 0
for _n, _h in STREIFEN:
    LAGE[_n] = (_y, _h)
    _y += _h
# Flicken im Streifen „rest“: Name → (u von, u bis) in Feldern
REST = dict(fenster=(0.0, 0.22), glut=(0.25, 0.5), kohle=(0.5, 1.0), tang=(1.0, 1.5), glas=(1.5, 1.75), licht=(1.75, 2.0))
FLAGGE = (0.02, 0.66)      # u-Bereich der großen Flagge im Streifen „flagge“; daneben zweimal ein Wimpel
WIMPEL = (0.72, 1.30)


def uv(name, u, v):
    y, h = LAGE[name]
    return np.asarray(u, float) / LANG, 1 - (y + RAND + (1 - np.asarray(v, float)) * (h - 2 * RAND)) / H


def hoehe(name):
    return (LAGE[name][1] - 2 * RAND) / DICHTE


def gitter(name):
    h = LAGE[name][1]
    y, x = np.mgrid[0:h, 0:B].astype(float)
    return x + 0.5, y + 0.5, h


def holz(x, y, h, saat, aeste=10, riss=0.5):
    """Verwittertes Holz: Jahresringe laufen um die Äste herum, das weiche Holz ist ausgewaschen, lange Risse.
    Rückgabe: Faser 0…1 (1 = hartes, helles Holz), Riss 0…1, Ast 0…1"""
    r = np.random.default_rng(saat)
    yy, ast = y.copy(), np.zeros((h, B))
    for _ in range(aeste):
        ax, ay, s = r.uniform(0, B), r.uniform(8, h - 8), r.uniform(4, 9)
        dx, dy = ((x - ax + B / 2) % B) - B / 2, y - ay
        d = np.hypot(dx / 3.0, dy)
        yy = yy + np.sign(dy) * -np.exp(-(d / (s * 1.7)) ** 2) * s * 0.75
        ast = np.maximum(ast, stufe(np.hypot(dx / 1.8, dy), s * 0.62, s * 0.30))
    welle = (rausch(h, B, 140, 9, saat + 1) - 0.5) * 7
    ring = 0.5 + 0.5 * np.sin((yy + welle) * 1.55 + 2.5 * rausch(h, B, 120, 6, saat + 2))
    fein = rausch(h, B, 70, 0.7, saat + 3, 2)
    faser = np.clip(ring * 0.55 + fein * 0.6 - 0.08, 0, 1)
    ri = stufe(rausch(h, B, 95, 1.3, saat + 4, 2), 0.36, 0.27) * stufe(rausch(h, B, 60, 20, saat + 5), 1 - riss, 1 - riss + 0.2)
    return faser, ri, ast


def nagel(x, y, punkte, r=2.6):
    """Nagelköpfe (rostig, mit Fahne nach unten): Höhe und Rost"""
    k, rost = np.zeros_like(x), np.zeros_like(x)
    for nx, ny in punkte:
        dx, dy = ((x - nx + B / 2) % B) - B / 2, y - ny
        d = np.hypot(dx, dy)
        k = np.maximum(k, stufe(d, r + 0.8, r - 0.4))
        rost = np.maximum(rost, np.maximum(stufe(d, r * 2.8, r * 0.8), np.exp(-(dx / 2.2) ** 2) * stufe(dy, -1, 2) * stufe(dy, 20, 2) * 0.8))
    return k, rost


def planken():
    """Vier Schiffsplanken: geteert, abgeschliffen; eine mit Resten heller, eine mit Resten grüner Farbe."""
    x, y, h = gitter('planken')
    n = 4
    bh = h / n
    nr = np.minimum((y / bh).astype(int), n - 1)
    q = y - nr * bh
    faser, riss, ast = holz(x, y, h, 100, 16, 0.55)
    stoss = np.array([150, 640, 400, 900])[nr]
    dx = np.abs(((x - stoss + B / 2) % B) - B / 2)
    kante = stufe(np.minimum(np.minimum(q, bh - q), dx) + (rausch(h, B, 18, 4, 105) - 0.5) * 3.5, 0.4, 4.0)
    pk = []
    r = np.random.default_rng(9)
    for i in range(n):
        for k in range(8):
            for d in (0.25, 0.75):
                pk.append((k * B / 8 + 18 + r.uniform(-4, 4), (i + d) * bh + r.uniform(-3, 3)))
        s = [150, 640, 400, 900][i]
        for o in (-11, 11):
            for d in (0.22, 0.78):
                pk.append((s + o, (i + d) * bh))
    kopf, rost = nagel(x, y, pk)
    blank = mische(lin('#5b4d3f'), lin('#93836d'), faser)
    teer = mische(lin('#3a2f26'), lin('#66553f'), faser)
    ab = stufe(rausch(h, B, 14, 90, 106, 4) + 0.25 * faser, 0.40, 0.86)            # wo der Teer abgescheuert ist
    c = mische(teer, blank, ab)
    farbe = 0.8 * stufe(rausch(h, B, 9, 40, 107, 4) + (faser - 0.5) * 0.45, 0.46, 0.56)  # abgeplatzte Farbe
    weiss = mische(lin('#7d7462'), lin('#aba188'), faser)
    gruen = mische(lin('#454d3e'), lin('#6c755f'), faser)
    c = np.where((nr == 1)[..., None], mische(c, weiss, farbe), c)
    c = np.where((nr == 3)[..., None], mische(c, gruen, farbe), c)
    alge = stufe(rausch(h, B, 60, 22, 108), 0.56, 0.86)
    c = mische(c, lin('#56603c'), alge * 0.35)
    c = mische(c, lin('#15100c'), np.clip(riss * 0.85 + ast * 0.55, 0, 1))
    c = mische(c, lin('#5e3d28'), rost * 0.45)
    c = mische(lin('#0d0a08'), c, kante)
    hoch = kante * 6.5 + faser * 1.8 - riss * 3 + ast * 1.0 + kopf * 1.6 + farbe * np.isin(nr, (1, 3)) * 0.7
    return feld(hoch, c, 0.80 + 0.12 * faser - 0.12 * (1 - ab) * (~np.isin(nr, (1, 3))))


def bohlen():
    """Vier Treibholzbretter: von Salz und Sonne silbergrau, ausgewaschen, an den Kanten rund."""
    x, y, h = gitter('bohlen')
    n = 4
    bh = h / n
    nr = np.minimum((y / bh).astype(int), n - 1)
    q = y - nr * bh
    faser, riss, ast = holz(x, y, h, 120, 18, 0.72)
    kante = stufe(np.minimum(q, bh - q) + (rausch(h, B, 30, 4, 125) - 0.5) * 5, 0.0, 5.0)
    pk = []
    r = np.random.default_rng(19)
    for i in range(n):
        for k in range(5):
            for d in (0.28, 0.72):
                pk.append((k * B / 5 + 40 * i + r.uniform(-6, 6), (i + d) * bh + r.uniform(-4, 4)))
    kopf, rost = nagel(x, y, pk, 2.2)
    dunkel = np.array([lin('#5a5048'), lin('#6b5a47'), lin('#4f4a44'), lin('#5e4b3a')])[nr]
    hell = np.array([lin('#b8b0a2'), lin('#b7a58c'), lin('#a6a298'), lin('#a88f73')])[nr]
    c = dunkel * (1 - faser[..., None]) + hell * faser[..., None]
    c = mische(c, lin('#7b8a5c'), stufe(rausch(h, B, 26, 12, 126), 0.66, 0.9) * 0.4)
    c = mische(c, lin('#2c241d'), np.clip(riss * 0.9 + ast * 0.6, 0, 1))
    c = mische(c, lin('#5e4030'), rost * 0.45)
    c = mische(lin('#17120e'), c, kante)
    return feld(kante * 6 + faser * 2.4 - riss * 4 + ast * 1.6 + kopf * 1.2, c, 0.90)


def stamm():
    """Treibholzstamm: glatt gewaschen, gedrehte Faser, tiefe Risse."""
    x, y, h = gitter('stamm')
    s = y + 12 * np.sin(x * 2 * np.pi / B)
    faser, riss, ast = holz(x, s, h, 140, 9, 0.75)
    grob = rausch(h, B, 60, 12, 145)
    c = mische(lin('#5b4f43'), lin('#b3a894'), faser * 0.8 + grob * 0.2)
    c = mische(c, lin('#7a5c40'), stufe(grob, 0.55, 0.85) * 0.5)
    c = mische(c, lin('#2a211a'), np.clip(riss * 0.9 + ast * 0.65, 0, 1))
    return feld(grob * 5 + faser * 2.0 - riss * 4.2 + ast * 2.2, c, 0.88)


def segel():
    """Altes Segeltuch: Bahnen mit Nähten, Flicken, Salzränder und Schimmel; die Unterkante ist zerrissen (ausgeschnitten)."""
    x, y, h = gitter('segel')
    r = np.random.default_rng(31)
    weben = 0.5 + 0.25 * np.sin(x * 2 * np.pi / 2.6) + 0.25 * np.sin(y * 2 * np.pi / 2.6)
    knitter = rausch(h, B, 26, 26, 150, 4)
    gross = rausch(h, B, 90, 60, 151, 3)
    c = mische(lin('#8f826b'), lin('#cdc1a5'), knitter * 0.45 + gross * 0.55)
    c = c * (0.90 + 0.16 * weben[..., None])
    # Bahnen (senkrechte Nähte, doppelt gestichelt)
    p = B / 8
    d = np.abs(((x + 3 * np.sin(y / 60)) % p) - p / 2)
    naht = stufe(d, 7.0, 5.5)
    stich = stufe(np.abs(d - 5.5), 1.2, 0.5) * ((y % 7) < 4.2)
    hoch = knitter * 9 + weben * 0.5 + naht * 1.4 + stich * 0.8
    c = mische(c, c * 0.80, naht * 0.6)
    c = mische(c, lin('#4d4334'), stich * 0.75)
    # Flecken: Salz- und Wasserränder, Rost, Stockflecken
    f = rausch(h, B, 40, 40, 152, 3)
    rand = stufe(np.abs(f - 0.60), 0.035, 0.008)
    c = mische(c, lin('#6f6048'), stufe(f, 0.52, 0.72) * 0.45 + rand * 0.30)
    c = mische(c, lin('#4c4a3c'), stufe(rausch(h, B, 7, 7, 153), 0.66, 0.82) * stufe(gross, 0.45, 0.75) * 0.7)
    c = mische(c, lin('#7a5534'), stufe(rausch(h, B, 14, 60, 154), 0.70, 0.95) * 0.5)
    # aufgenähte Flicken
    for _ in range(9):
        fx, fy, fb, fh, dr = r.uniform(0, B), r.uniform(50, h - 110), r.uniform(24, 46), r.uniform(20, 38), r.uniform(-0.35, 0.35)
        dx, dy = ((x - fx + B / 2) % B) - B / 2, y - fy
        a, b = dx * np.cos(dr) + dy * np.sin(dr), -dx * np.sin(dr) + dy * np.cos(dr)
        d = np.minimum(fb - np.abs(a), fh - np.abs(b)) + (rausch(h, B, 9, 9, 155) - 0.5) * 3
        im = stufe(d, 0, 1.5)
        ton = lin(['#7d6c50', '#9a8a6a', '#5f5747', '#a08a62', '#6d6a5c'][r.integers(0, 5)])
        tuch = ton * (0.72 + 0.4 * knitter[..., None] + 0.12 * weben[..., None])
        c = mische(c, tuch, im * 0.92)
        st = stufe(np.abs(d - 4.0), 1.5, 0.6) * (((a + b) % 9) < 5)
        c = mische(c, lin('#2f281e'), st * 0.85)
        hoch = hoch + im * 1.6 - st * 0.8
    # Unterkante: Fetzen; dazu ein paar Löcher
    fetz = 10 + 34 * rausch(h, B, 18, 400, 156, 4) ** 1.5 * 1.6 + 26 * stufe(rausch(h, B, 5, 400, 157, 2), 0.6, 0.9)
    unten = (h - 7) - y
    al = stufe(unten - fetz, -1.0, 1.0)
    faden = stufe(np.abs(((x * 1.0 + 2 * np.sin(y * 0.4)) % 9) - 4.5), 1.0, 0.4) * stufe(unten, 2, fetz.min() + 2)
    al = np.maximum(al, faden * (unten > 4))
    for _ in range(7):
        fx, fy, s = r.uniform(0, B), r.uniform(70, h - 90), r.uniform(4, 9)
        dx, dy = ((x - fx + B / 2) % B) - B / 2, y - fy
        d = np.hypot(dx * 1.5, dy) + (rausch(h, B, 4, 4, 158) - 0.5) * 7
        al = np.minimum(al, stufe(d, s - 1, s + 1))
        c = mische(c, lin('#4a4132'), stufe(d, s * 2.2, s) * 0.5)
    c = mische(c, lin('#5a4c37'), stufe(unten - fetz, 26, 2) * 0.55)
    return feld(hoch, c, 0.95, alpha=al, tief=4)


def schindel():
    """Gespaltenes Holz für Dachschindeln: grob, tiefe Rillen, unterschiedlich vergraut, Moos."""
    x, y, h = gitter('schindel')
    faser, riss, ast = holz(x, y, h, 160, 14, 0.8)
    rille = rausch(h, B, 160, 2.6, 165, 2)
    ton = rausch(h, B, 70, 10, 166)
    c = mische(lin('#4a4037'), lin('#a89c8a'), faser * 0.55 + rille * 0.45)
    c = mische(c, lin('#7c6146'), stufe(ton, 0.5, 0.85) * 0.6)
    c = mische(c, lin('#66703f'), stufe(rausch(h, B, 16, 8, 167, 4), 0.60, 0.80) * 0.6)
    c = mische(c, lin('#211a14'), np.clip(riss * 0.9 + ast * 0.5, 0, 1))
    return feld(faser * 2 + rille * 6 - riss * 4, c, 0.92)


def eisen():
    """Links (0–1 Felder) schwarzes Gusseisen mit Rostanflug, rechts (1–2) stark verrostet."""
    x, y, h = gitter('eisen')
    korn, fleck = rausch(h, B, 1.6, 1.6, 170, 2), rausch(h, B, 16, 12, 171, 4)
    narbe = stufe(rausch(h, B, 4, 4, 172, 2), 0.66, 0.82)
    guss = mische(lin('#1d1d1e'), lin('#3d3b39'), korn * 0.6 + fleck * 0.4)
    guss = mische(guss, lin('#4e382c'), stufe(fleck, 0.55, 0.78) * 0.6)
    rost = mische(lin('#35261e'), lin('#6b4c39'), korn * 0.5 + fleck * 0.5)
    rost = mische(rost, lin('#26201c'), stufe(fleck, 0.45, 0.25) * 0.8)
    w = stufe(np.abs(x - 768), 262, 250)
    c = mische(guss, rost, w)
    rau = 0.55 + 0.3 * stufe(fleck, 0.5, 0.75) + 0.1 * w
    return feld(korn * 0.8 + fleck * 1.5 - narbe * 1.6 * (0.4 + w), c, np.clip(rau, 0, 0.95))


def fass():
    """Fassdauben (stehen senkrecht), alt und fleckig."""
    x, y, h = gitter('fass')
    n = 40
    p = B / n
    q, nr = (x % p), (x / p).astype(int)
    r = np.random.default_rng(41)
    ton = r.uniform(0.72, 1.12, n)[nr]
    kante = stufe(np.minimum(q, p - q), 0.1, 2.0)
    f = ndimage.zoom(r.standard_normal((6, B)), (h / 6, 1), order=1)[:h]
    f = ndimage.gaussian_filter1d(f, 0.6, axis=1, mode='wrap')
    f = np.clip(0.5 + 0.28 * f, 0, 1)
    c = mische(lin('#4d3a2a'), lin('#9c7d5b'), f) * ton[..., None]
    c = mische(c, lin('#8b8478'), stufe(rausch(h, B, 24, 30, 181), 0.45, 0.8) * 0.55)
    c = mische(c, lin('#2b2119'), stufe(rausch(h, B, 9, 26, 182), 0.60, 0.85) * 0.6)
    c = mische(lin('#120d09'), c, kante)
    return feld(kante * 3.5 + f * 1.4 + np.sin(q / p * np.pi) * 1.2, c, 0.84, tief=3)


def rest():
    """Flicken nebeneinander (REST): Bleiglasfenster, Glut, Kohle, Tang (ausgeschnitten), Flaschenglas, Laternenlicht."""
    x, y, h = gitter('rest')
    u = x / DICHTE
    faser, gr = rausch(h, B, 2, 2, 191, 2), rausch(h, B, 12, 9, 192)
    im = lambda n: ((u >= REST[n][0]) & (u < REST[n][1])).astype(float)  # noqa: E731
    # Fenster: Rauten in Blei, dahinter warmes Licht, manche Scheiben blind oder zerbrochen
    p = 22.0
    a, b = (x + y * 0.8) / p, (x - y * 0.8) / p
    blei = np.minimum(np.minimum(a % 1, 1 - a % 1), np.minimum(b % 1, 1 - b % 1))
    blei = stufe(blei, 0.10, 0.05)
    z = np.random.default_rng(193).random((64, 64))[np.floor(a).astype(int) % 64, np.floor(b).astype(int) % 64]
    licht = np.exp(-(((x - 56) / 60) ** 2 + ((y - h * 0.62) / 55) ** 2))
    glas = mische(lin('#6b4a20'), lin('#ffc766'), licht)
    glas = mische(glas, lin('#5d6b5a'), (z > 0.72) * 0.75)
    glas = mische(glas, lin('#16130f'), (z < 0.12) * 0.9)
    fenster = mische(glas * (0.8 + 0.3 * faser[..., None]), lin('#1a1612'), blei)
    zz = ndimage.zoom(np.random.default_rng(93).standard_normal((8, 64)), (h / 8, B / 64), order=3, mode='grid-wrap')[:h, :B]
    br = stufe(np.abs(zz), 0.05, 0.5)
    glut = mische(lin('#ff7a1c'), lin('#2a1a14'), br * 0.85)
    glut = mische(glut, lin('#ffd070'), stufe(br, 0.25, 0.0) * 0.6)
    kohle = mische(lin('#151210'), lin('#47413b'), faser * 0.5 + br * 0.3)
    kohle = mische(kohle, lin('#a39c92'), stufe(gr, 0.5, 0.75) * 0.8)
    # Tang: hängende Bänder, oben zusammen, unten offen
    r = np.random.default_rng(195)
    al, tg = np.zeros((h, B)), np.zeros((h, B))
    for i in range(46):
        x0, br_, ph, l = 512 + r.uniform(8, 248), r.uniform(2.0, 4.6), r.uniform(0, 6), h * r.uniform(0.45, 0.97)
        mx = x0 + (4 + y * 0.09) * np.sin(y / r.uniform(9, 17) + ph)
        w = br_ * (0.7 + 0.5 * np.sin(y / 5 + ph)) * stufe(y, l, l - 16) + 0.3
        m = stufe(np.abs(x - mx), w, w - 1.2) * (y < l)
        tg = np.where(m > 0.4, r.uniform(0.2, 1), tg)
        al = np.maximum(al, m)
    al = np.maximum(al, stufe(y, 9, 6))
    tang = mische(lin('#2c3018'), lin('#74713a'), tg * 0.7 + faser * 0.3)
    flasche = mische(lin('#16261a'), lin('#4a6a46'), gr) * (0.7 + 0.5 * stufe(np.abs(((x - 768) % 32) - 10), 3, 0)[..., None])
    hell = mische(lin('#ff9a35'), lin('#fff0b8'), np.exp(-((y - h / 2) / 26) ** 2))
    c = sum(t * im(n)[..., None] for n, t in dict(fenster=fenster, glut=glut, kohle=kohle, tang=tang, glas=flasche, licht=hell).items())
    c = c + lin('#2a221a') * ((u >= 0.22) & (u < 0.25))[..., None]
    hoch = blei * 3 * im('fenster') + (br * 6 + faser) * (im('glut') + im('kohle')) + al * 3 * im('tang')
    return feld(hoch, c, np.where(im('fenster') + im('glas') > 0, 0.30, 0.92), alpha=np.where(im('tang') > 0, al, 1.0))


def flagge():
    """Die Flagge des Nests, ein eigenes Zeichen: ein dreiarmiger Enterhaken an einer gesprengten Kette.
    Fast schwarzes, ausgebleichtes Tuch mit Flicken, das freie Ende zerfetzt (ausgeschnitten)."""
    x, y, h = gitter('flagge')
    s = 4                       # Zeichen größer malen, dann verkleinern (weiche Kanten)
    bild = Image.new('L', (B * s, h * s), 0)
    z = ImageDraw.Draw(bild)

    def zeichen(cx, cy, g):
        g = g * s
        cx, cy = cx * s, cy * s
        kreis = lambda a, b, r, f: z.ellipse([a - r, b - r, a + r, b + r], fill=f)  # noqa: E731
        ring = lambda a, b, rx, ry, von, bis: z.arc([a - rx, b - ry, a + rx, b + ry], von, bis, fill=255, width=int(0.062 * g))  # noqa: E731
        ring(cx, cy + 0.20 * g, 0.105 * g, 0.165 * g, 0, 360)                                      # Kette: ganzes Glied,
        ring(cx, cy - 0.04 * g, 0.080 * g, 0.150 * g, 0, 360)
        ring(cx, cy - 0.27 * g, 0.120 * g, 0.170 * g, -35, 200)                                    # das oberste ist gesprengt
        for a_, l_ in ((-62, 0.20), (-95, 0.23), (-128, 0.17)):                                    # Splitter
            ca, sa = np.cos(np.radians(a_)), np.sin(np.radians(a_))
            z.line([cx + ca * 0.24 * g, cy - 0.30 * g + sa * 0.24 * g, cx + ca * (0.24 + l_) * g, cy - 0.30 * g + sa * (0.24 + l_) * g], fill=255, width=int(0.045 * g))
        z.rectangle([cx - 0.035 * g, cy + 0.26 * g, cx + 0.035 * g, cy + 0.62 * g], fill=255)     # Schaft
        kreis(cx, cy + 0.40 * g, 0.075 * g, 255); kreis(cx, cy + 0.40 * g, 0.035 * g, 0)          # Öse
        for sg in (-1, 1):                                                                       # zwei Haken links und rechts
            b0 = (cx + sg * 0.19 * g, cy + 0.62 * g)
            z.arc([b0[0] - 0.21 * g, b0[1] - 0.20 * g, b0[0] + 0.21 * g, b0[1] + 0.22 * g], 0, 180, fill=255, width=int(0.075 * g))
            sp = b0[0] + sg * 0.175 * g
            z.polygon([(sp - 0.075 * g, b0[1] + 0.01 * g), (sp + 0.075 * g, b0[1] + 0.01 * g), (sp + sg * 0.03 * g, b0[1] - 0.17 * g)], fill=255)
        z.polygon([(cx - 0.055 * g, cy + 0.60 * g), (cx + 0.055 * g, cy + 0.60 * g), (cx, cy + 0.92 * g)], fill=255)   # mittlerer Dorn
    f0, f1 = FLAGGE[0] * DICHTE, FLAGGE[1] * DICHTE
    zeichen((f0 + f1) / 2 - 16, h * 0.46, 126)
    w0, w1 = WIMPEL[0] * DICHTE, WIMPEL[1] * DICHTE
    zeichen(w0 + 74, h * 0.47, 84)
    m = np.asarray(bild, np.float32).reshape(h, s, B, s).mean((1, 3)) / 255
    knitter, weben = rausch(h, B, 26, 26, 200, 4), 0.5 + 0.25 * np.sin(x * 2.4) + 0.25 * np.sin(y * 2.4)
    c = mische(lin('#17171a'), lin('#3a3836'), knitter * 0.6 + rausch(h, B, 80, 60, 201) * 0.4) * (0.88 + 0.2 * weben[..., None])
    c = mische(c, lin('#4b443a'), stufe(rausch(h, B, 30, 30, 202, 3), 0.62, 0.80) * 0.5)
    ab = stufe(rausch(h, B, 6, 6, 203, 3), 0.24, 0.40)          # Farbe des Zeichens bröckelt
    c = mische(c, mische(lin('#a99f88'), lin('#ddd3b8'), knitter), m * (0.35 + 0.65 * ab))
    naht = stufe(np.abs(np.minimum(y - 7, h - 7 - y) - 7), 1.0, 0.4) * ((x % 8) < 5)
    c = mische(c, lin('#6a6252'), naht * 0.6)
    for fx, fy, a, b in ((f0 + 44, h - 58, 19, 17), (f1 - 70, 48, 15, 20), (w0 + 150, 128, 14, 12)):
        d = np.minimum(a - np.abs(x - fx), b - np.abs(y - fy)) + (knitter - 0.5) * 3
        c = mische(c, lin('#4a4031') * (0.8 + 0.4 * weben[..., None]), stufe(d, 0, 1.2) * 0.9)
        c = mische(c, lin('#8a8068'), stufe(np.abs(d - 3), 1.1, 0.4) * (((x + y) % 7) < 4) * 0.8)
    # Umriss: Flagge mit zerfetztem Ende, Wimpel spitz zulaufend
    riss = 46 * rausch(B, B, 400, 11, 204, 4)[:h, :1] ** 1.2 + 30 * stufe(rausch(B, B, 400, 4, 205, 2)[:h, :1], 0.55, 0.85)
    al = stufe(f1 - 2 - riss - x, -1, 1) * (x > f0 - 6)
    t = np.clip((x - w0) / (w1 - w0), 0, 1)
    halb = (h / 2 - 8) * (1 - 0.80 * t)
    al2 = stufe(halb - np.abs(y - h / 2) + (knitter - 0.5) * 6 * t, -1, 1) * stufe(w1 - 4 - riss * 0.5 - x, -1, 1) * (x > w0 - 6)
    al = np.where(x < (f1 + w0) / 2, al, al2)
    al = np.where(x > w1 + 10, 1, al)
    c = np.where((x > w1 + 10)[..., None], lin('#26241f') * (0.7 + 0.6 * knitter[..., None]), c)      # rechts: dunkles Tuch ohne Zeichen
    return feld(knitter * 6 + m * 0.6 + naht, c, 0.95, alpha=al, tief=3)


def zusammen(ordner):
    F, N, O, A = np.zeros((H, B, 3)), np.zeros((H, B, 3)), np.ones((H, B, 3)), np.ones((H, B))
    fn = dict(planken=planken, bohlen=bohlen, stamm=stamm, segel=segel, schindel=schindel, eisen=eisen, seil=D.seil, fass=fass, netz=D.netz, stein=D.stein, rest=rest, flagge=flagge)
    for n, (y, h) in LAGE.items():
        q = fn[n]()
        s = slice(y, y + h)
        f = q['farbe']
        if n in ('segel', 'flagge', 'netz', 'rest'):      # ausgeschnittene Stellen mit der Nachbarfarbe füllen (kein schwarzer Saum)
            _, (iy, ix) = ndimage.distance_transform_edt(q['alpha'] < 0.35, return_indices=True)
            f = f[iy, ix]
        if n == 'seil':      # altes, ausgeblichenes Tauwerk
            g = f @ np.array([0.2126, 0.7152, 0.0722])
            f = (g[..., None] * np.array([1.05, 1.0, 0.92]) * 0.6 + f * 0.4) * 0.72
        F[s], N[s], A[s] = f, q['normal'], q['alpha']
        O[s] = np.stack([q['ao'], q['rau'], q['metall']], -1)
    gr = F @ np.array([0.2126, 0.7152, 0.0722])
    F = np.clip(gr[..., None] + (F - gr[..., None]) * 1.10, 0, 1) * 0.92      # Spiel-Licht: dort wirkt alles heller und blasser
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    Image.fromarray(np.dstack([b8(srgb(F)), b8(A)])).save(f'{ordner}/nest-farbe.png')
    Image.fromarray(b8(N * 0.5 + 0.5)).save(f'{ordner}/nest-normal.png')
    Image.fromarray(b8(O)).save(f'{ordner}/nest-orm.png')
    grund = np.where(A[..., None] > 0.45, srgb(F), np.array([0.8, 0.2, 0.8]))
    Image.fromarray(b8(grund)).save(f'{ordner}/nest-schau.png')


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    zusammen(sys.argv[1])
    print('fertig', sys.argv[1])
