"""Gemeinsames Oberflächenbild aller selbst gebauten Gebäude: jedes Material ist ein waagerechter Streifen in EINEM Bild (1024 × 4096).

Jeder Streifen ist 2 Felder lang und läuft links/rechts nahtlos weiter; 512 Bildpunkte = 1 Feld. Flächige Materialien
(FLAECHIG: Mauer, Putz, Pflaster, Fels …) laufen auch oben/unten nahtlos weiter, damit Wände höher sein dürfen als ihr Streifen.
Alles ist gerechnet: feines Höhenfeld (Steine, Fugen, Fasern, Meißelspuren) + Farbe → Farbbild, Relief, Glanz und Ecken-Schatten.

  $BLENDER_PY tools/modelle/bauten/oberflaechen.py <arbeitsordner> [nur=bruchstein,ziegel]
Ergebnis im Ordner: bau-farbe.png, bau-normal.png, bau-orm.png, bau-streifen.npz (fertige Streifen, nur= rechnet einzelne neu)
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

B, H, DICHTE, LANG = 1024, 4096, 512, 2.0
RAND = 8
STREIFEN = [('bruchstein', 352), ('quader', 112), ('putz', 224), ('backstein', 144), ('balken', 96), ('bretter', 160), ('ziegel', 192), ('schindel', 176),
            ('pflaster', 320), ('fels', 384), ('werkstein', 128), ('schotter', 128), ('tuch', 104), ('seil', 40), ('eisen', 64), ('fell', 128), ('stroh', 64),
            ('garn', 64), ('korb', 88), ('rinde', 80), ('stirn', 80), ('fleisch', 96), ('fisch', 56), ('brot', 64), ('erz', 96), ('gold', 96), ('wasser', 64),
            ('fenster', 160), ('tuer', 224), ('laub', 64), ('glatt', 48)]
FLAECHIG = {'bruchstein', 'putz', 'backstein', 'pflaster', 'fels', 'werkstein', 'schotter', 'tuch', 'fell', 'erz', 'gold', 'wasser', 'stroh', 'rinde', 'laub', 'brot', 'glatt', 'garn'}
assert sum(h for _, h in STREIFEN) == H, sum(h for _, h in STREIFEN)
LAGE = {}
_y = 0
for _n, _h in STREIFEN:
    LAGE[_n] = (_y, _h)
    _y += _h


def uv(name, u, v):
    """u in Feldern entlang des Streifens, v 0 (unten) … 1 (oben) → Bildkoordinaten (v nach oben)."""
    y, h = LAGE[name]
    return np.asarray(u, float) / LANG, 1 - (y + RAND + (1 - np.asarray(v, float)) * (h - 2 * RAND)) / H


def hoehe(name):
    """Höhe des Streifens in Feldern."""
    return (LAGE[name][1] - 2 * RAND) / DICHTE


# ---------- Werkzeug ----------
def lin(h):
    h = h.lstrip('#')
    v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def rausch(h, lx, ly, saat, stufen=3, w=B):
    """Weiches Rauschen um 0,5 (0 … 1), in beide Richtungen nahtlos; lx/ly = Größe der Flecken in Bildpunkten."""
    r = np.random.default_rng(saat)
    aus, g = np.zeros((h, w)), 1.0
    for s in range(stufen):
        a = np.fft.rfft2(r.standard_normal((h, w)))
        sy, sx = max(ly / 2 ** s, 0.35), max(lx / 2 ** s, 0.35)
        fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
        a *= np.exp(-2 * np.pi ** 2 * ((fy * sy) ** 2 + (fx * sx) ** 2))
        a = np.fft.irfft2(a, (h, w))
        aus += g * (a - a.mean()) / (a.std() + 1e-9)
        g *= 0.55
    return 0.5 + 0.5 * np.clip(aus / 3.0, -1, 1)


def stufe(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mische(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 else t
    return a * (1 - t) + b * t


def feld(hoch, farbe, rau, staerke=1.0, metall=0.0, tief=5, dunkel=0.45, um=True):
    """Höhenfeld (Bildpunkte) → Farbe, Relief, Ecken-Schatten, Rauheit."""
    h = hoch
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * staerke
    dy = ((np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 if um else np.gradient(h, axis=0)) * staerke
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ao = 1.0
    for s in (1.5, tief, tief * 3):
        t = ndimage.gaussian_filter(h, s, mode=('wrap' if um else 'nearest', 'wrap')) - h
        ao = ao * np.clip(1 - np.maximum(t, 0) / (s * 1.1) * 0.85, 0.25, 1)
    f = np.broadcast_to(farbe, h.shape + (3,)) * (1 - dunkel + dunkel * ao[..., None])
    return dict(farbe=f, normal=n, ao=ao, rau=np.broadcast_to(rau, h.shape).copy(), metall=np.broadcast_to(metall, h.shape).copy())


def xy(h):
    y, x = np.mgrid[0:h, 0:B].astype(float)
    return x + 0.5, y + 0.5


def steine(h, reihen, breite, streu, saat, fuge=2.0, rund=6.0, krumm=4.0, teilen=0.0, w=B):
    """Mauerverband aus einzelnen Steinen, in beide Richtungen nahtlos.
    → Nummer je Bildpunkt, Abstand zur Fuge (Bildpunkte, innen positiv), Lage im Stein (−1 … 1, x und y)."""
    r = np.random.default_rng(saat)
    x, y = xy(h)
    x = x + (rausch(h, 16, 16, saat + 1, 2) - 0.5) * 2 * krumm
    y = y + (rausch(h, 18, 16, saat + 2, 2) - 0.5) * 2 * krumm
    x, y = x % w, y % h
    if np.ndim(reihen) == 0:
        g = np.cumsum(r.uniform(1 - streu, 1 + streu, reihen))
        grenzen = np.r_[0, g / g[-1] * h]
    else:
        grenzen = np.r_[0, np.cumsum(reihen) / np.sum(reihen) * h]
    nr, ab, lx, ly = np.zeros((h, w), int), np.full((h, w), -9.0), np.zeros((h, w)), np.zeros((h, w))
    z = 0
    for j in range(len(grenzen) - 1):
        y0, y1 = grenzen[j], grenzen[j + 1]
        n = max(2, int(round(w / breite)))
        b = np.cumsum(r.uniform(1 - streu, 1 + streu, n))
        b = b / b[-1] * w
        ver = r.uniform(0, w)
        band = (y >= y0) & (y < y1)
        xs = (x - ver) % w
        i = np.searchsorted(b, xs).clip(0, n - 1)
        b0 = np.r_[0, b][i]
        b1 = b[i]
        ya, yb = np.full(n, y0), np.full(n, y1)
        tl = r.random(n) < teilen
        mitte = y0 + (y1 - y0) * r.uniform(0.35, 0.65, n)
        oben = y < mitte[i]
        yo = np.where(tl[i] & ~oben, mitte[i], ya[i])
        yu = np.where(tl[i] & oben, mitte[i], yb[i])
        num = z + i * 2 + (tl[i] & ~oben)
        cx, cy, hx, hy = (b0 + b1) / 2, (yo + yu) / 2, (b1 - b0) / 2, (yu - yo) / 2
        rr = np.minimum(rund, np.minimum(hx, hy) * 0.9)
        qx, qy = np.abs(xs - cx) - (hx - fuge / 2 - rr), np.abs(y - cy) - (hy - fuge / 2 - rr)
        d = -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr)
        nr = np.where(band, num, nr); ab = np.where(band, d, ab)
        lx = np.where(band, (xs - cx) / hx, lx); ly = np.where(band, (y - cy) / hy, ly)
        z += 2 * n
    return nr, ab, lx, ly


def je_stein(nr, saat, a=0.0, b=1.0):
    return np.random.default_rng(saat).uniform(a, b, nr.max() + 1)[nr]


def farbwahl(nr, saat, farben, gewicht=None):
    p = None if gewicht is None else np.asarray(gewicht, float) / np.sum(gewicht)
    i = np.random.default_rng(saat).choice(len(farben), nr.max() + 1, p=p)
    return np.array([lin(f) for f in farben])[i][nr]


# ---------- Materialien ----------
def bruchstein(h):
    nr, ab, lx, ly = steine(h, 9, 66, 0.42, 101, fuge=3.2, rund=11, krumm=7, teilen=0.28)
    k = stufe(ab, -0.5, 7.0)
    buckel = np.sqrt(np.clip(1 - 0.75 * (np.abs(lx) ** 2.6 + np.abs(ly) ** 2.6), 0, 1))
    narbe, korn, brocken = rausch(h, 13, 9, 103, 4), rausch(h, 1.5, 1.5, 104, 2), rausch(h, 26, 20, 105)
    neig = lx * je_stein(nr, 106, -1.6, 1.6) + ly * je_stein(nr, 107, -1.6, 1.6)
    stein = 8 + 5 * buckel + (narbe - 0.5) * 9 + (korn - 0.5) * 2.2 + neig + je_stein(nr, 108, -2.0, 2.0)
    moertel = 4.2 + (rausch(h, 3, 3, 109, 3) - 0.5) * 4
    hoch = moertel * (1 - k) + stein * k
    c = farbwahl(nr, 110, ['#97907f', '#a69a82', '#857f73', '#b0a48a', '#8f8674', '#a08b6c', '#77736b'], [4, 4, 3, 2, 3, 2, 1.5])
    c = c * (0.72 + 0.56 * narbe)[..., None] * je_stein(nr, 111, 0.84, 1.14)[..., None]
    c = mische(c, lin('#6d6a4c'), stufe(brocken, 0.62, 0.85) * stufe(narbe, 0.55, 0.3) * 0.5)
    m = mische(lin('#a3967c'), lin('#c2b699'), rausch(h, 5, 5, 112))
    return feld(hoch, mische(m, c, stufe(ab, 0.2, 2.8)), 0.92 - 0.05 * k, 0.85)


def quader(h):
    """Eine Reihe großer behauener Steine (Ecken, Stufen, Einfassungen): 8 Steine zu je 0,25 Feld."""
    x, y = xy(h)
    p = B / 8
    i = (x // p).astype(int) + 1
    lx, ly = (x % p) - p / 2, y - h / 2
    wx, wy = (rausch(h, 9, 9, 121) - 0.5) * 5, (rausch(h, 9, 9, 122) - 0.5) * 5
    d = np.minimum(p / 2 - np.abs(lx + wx), h / 2 - np.abs(ly + wy) + 2)
    k = stufe(d, 0.2, 6)
    schlag = np.sin((x * np.where(i % 2, 0.8, -0.8) + y * 0.75 + rausch(h, 14, 14, 123) * 16) * 0.55) * 0.5 + 0.5
    narbe, korn = rausch(h, 11, 9, 124, 4), rausch(h, 1.3, 1.3, 125, 2)
    rand = stufe(d, 11, 13)
    hoch = 6 * k + narbe * 4 + korn * 1.4 + schlag * 1.3 * rand + rand * 0.8
    c = farbwahl(i, 126, ['#a89c82', '#9a8f79', '#b3a78c', '#a19680', '#91866f'])
    c = c * (0.78 + 0.4 * narbe + 0.08 * korn)[..., None]
    c = mische(c, lin('#6f6a5c'), (1 - stufe(d, 0, 5)) * 0.55)
    return feld(hoch, c, 0.88, 0.8)


def putz(h):
    """Alter Kalkputz: wellig aufgezogen, feine Risse, abgeblätterte Stellen und Regenläufer."""
    gross, kelle, korn = rausch(h, 60, 44, 131, 3), rausch(h, 16, 7, 132, 3), rausch(h, 1.2, 1.2, 133, 2)
    riss = stufe(np.abs(rausch(h, 40, 34, 134, 4) - 0.5), 0.006, 0.0) * stufe(rausch(h, 60, 50, 135), 0.5, 0.65)
    ab = stufe(rausch(h, 15, 11, 136, 4), 0.835, 0.865)
    hoch = gross * 5 + kelle * 4.5 + korn * 1.3 - riss * 2.0 - ab * 4.5
    c = mische(lin('#d5c8ab'), lin('#ece2ca'), gross * 0.55 + kelle * 0.45)
    c = mische(c, lin('#b7a582'), stufe(rausch(h, 9, 60, 137), 0.56, 0.86) * 0.42)      # Regenläufer
    c = mische(c, lin('#8d7857'), riss * 0.45)
    c = mische(c, lin('#a98f69') * (0.8 + 0.4 * korn[..., None]), ab * 0.9)
    return feld(hoch, c, 0.93, 0.7, dunkel=0.35)


def backstein(h):
    nr, ab, lx, ly = steine(h, [1.0] * 8, 46, 0.10, 141, fuge=2.6, rund=2.4, krumm=1.6)
    k = stufe(ab, -0.2, 2.6)
    narbe, korn = rausch(h, 7, 5, 143, 4), rausch(h, 1.3, 1.3, 144, 2)
    hoch = 5.5 * k + narbe * 2.6 * k + korn * 1.4 + je_stein(nr, 145, -0.9, 0.9) * k
    c = farbwahl(nr, 146, ['#96583f', '#a36549', '#834c3a', '#ab7054', '#77463a', '#a26d57', '#5d4038'], [4, 4, 3, 2, 2, 2, 0.8])
    c = c * (0.74 + 0.5 * narbe)[..., None]
    c = mische(c, lin('#c3b59a'), stufe(rausch(h, 24, 18, 147), 0.60, 0.85) * 0.35)     # Kalkschleier
    c = mische(lin('#a79a81') * (0.8 + 0.4 * korn[..., None]), c, stufe(ab, 0.0, 1.6))
    return feld(hoch, c, 0.9, 0.8)


def _holz(h, saat, lang=95, fein=0.9):
    x, y = xy(h)
    faser, grob = rausch(h, lang, fein, saat, 3), rausch(h, 70, 11, saat + 1)
    riss = stufe(rausch(h, 60, 1.2, saat + 2, 2), 0.30, 0.18)
    ast = np.zeros((h, B))
    r = np.random.default_rng(saat + 3)
    for _ in range(int(h / 9)):
        ax, ay = r.uniform(0, B), r.uniform(0, h)
        dx, dy = ((x - ax + B / 2) % B) - B / 2, y - ay
        ast = np.maximum(ast, np.exp(-((dx / 2.0) ** 2 + dy ** 2) / 11) * r.uniform(0.5, 1))
    return faser, grob, riss, ast


def balken(h):
    """Dunkles, mit dem Beil behauenes Eichenholz."""
    x, y = xy(h)
    faser, grob, riss, ast = _holz(h, 151)
    beil = np.abs(((x + (rausch(h, 40, 14, 155) - 0.5) * 60 + np.sin(y / h * 6.3) * 6) % 41) / 41 - 0.5) * 2
    hoch = faser * 2.6 + grob * 4 - riss * 3.4 + ast * 2 + beil * 1.8
    c = mische(lin('#33241a'), lin('#63492f'), faser * 0.75 + beil * 0.2)
    c = mische(c, lin('#7a6d5c'), stufe(grob, 0.5, 0.88) * 0.42)
    return feld(hoch, mische(c, lin('#150e09'), np.clip(riss * 0.8 + ast * 0.45, 0, 1)), 0.84 + 0.08 * faser, 0.9)


def bretter(h):
    """Vier Bretter übereinander, unterschiedlich verwittert, mit Nägeln."""
    x, y = xy(h)
    n, bh = 4, h / 4
    nr = np.minimum((y / bh).astype(int), n - 1)
    q = np.abs(y / bh - nr - 0.5) * bh
    kante = stufe(bh / 2 - q + (rausch(h, 30, 3, 161) - 0.5) * 2.4, 0.5, 3.2)
    faser, grob, riss, ast = _holz(h, 162, 110, 0.8)
    wj = np.abs(((y - nr * bh - bh * 0.5) + 14 * np.sin(x / B * 2 * np.pi * (nr + 1) + nr)) % 9 - 4.5) / 4.5     # Jahresringe
    hoch = kante * 6 + faser * 1.7 + wj * 0.9 - riss * 2.6 + ast * 1.6 + np.array([0, 1.4, 0.5, 1.8])[nr]
    c = mische(lin('#6f553b'), lin('#a58963'), faser * 0.65 + wj * 0.35) * np.array([0.88, 1.06, 0.96, 1.12])[nr][..., None]
    c = mische(c, lin('#8f897c'), stufe(grob, 0.42, 0.8) * np.array([0.55, 0.25, 0.7, 0.35])[nr])
    c = mische(c, lin('#2c1f14'), np.clip(riss * 0.75 + ast * 0.5, 0, 1))
    c = mische(lin('#140d08'), c, kante)
    for x0 in (120, 632):
        d = np.hypot(((x - x0 + B / 2) % B) - B / 2, q - bh * 0.24)
        nag = stufe(d, 2.6, 1.6)
        c = mische(c, lin('#2b2623'), nag); c = mische(c, lin('#4a3226'), stufe(d, 7, 2) * (1 - nag) * 0.5)
        hoch = hoch + nag * 1.5
    return feld(hoch, c, 0.86, 0.9, um=False)


def ziegel(h):
    """2 Reihen zu 16 einzelnen Dachziegeln (64 × halbe Höhe): gebrannter Ton, jeder anders – Brandflecken, Flechten, Kanten ausgeschlagen."""
    x, y = xy(h)
    pw, ph = 64, h / 2
    i, j = (x // pw).astype(int), (y // ph).astype(int)
    nr = i + 16 * j
    lx, ly = x % pw - pw / 2, y % ph                       # ly = 0 oben (First), ph unten
    zack = (rausch(h, 4, 4, 171, 3) - 0.5) * 7
    d = np.minimum(pw / 2 - np.abs(lx) + zack * 0.25, ph - ly - 2 + zack * 0.6)
    k = stufe(d, 0, 4.5)
    korn, fleck, wisch = rausch(h, 1.4, 1.4, 172, 2), rausch(h, 12, 12, 173, 4), rausch(h, 2.0, 40, 174, 3)
    hoch = 5 * k + wisch * 2.6 + korn * 1.8 + fleck * 3
    c = farbwahl(nr, 175, ['#a45a3f', '#b0694b', '#95503a', '#b97a58', '#874a39', '#a96d55', '#9d6049', '#74473a'], [5, 5, 4, 3, 2.5, 3, 3, 1])
    c = c * (0.80 + 0.42 * fleck)[..., None] * (0.90 + 0.2 * wisch)[..., None]
    c = mische(c, lin('#4d3a31'), stufe(ly, ph * 0.72, ph) * 0.22 + (1 - k) * 0.35)      # untere Kante nachgedunkelt
    c = mische(c, lin('#9a9478'), stufe(rausch(h, 5, 5, 176, 3), 0.72, 0.80) * je_stein(nr, 177) * 0.8)   # Flechten
    c = mische(c, lin('#59613a'), stufe(rausch(h, 9, 7, 178, 3), 0.70, 0.86) * (je_stein(nr, 179) > 0.55) * 0.6)
    c = mische(c, lin('#3e3029'), stufe(ly, ph * 0.40, ph * 0.05) * 0.35)
    return feld(hoch, c, 0.84 + 0.08 * korn, 0.8, um=False)


def schindel(h):
    """2 Reihen zu 16 gespaltenen Holzschindeln, silbergrau verwittert, unten dunkler."""
    x, y = xy(h)
    pw, ph = 64, h / 2
    nr = (x // pw).astype(int) + 16 * (y // ph).astype(int)
    lx, ly = x % pw - pw / 2, y % ph
    zack = (rausch(h, 2.4, 6, 181, 3) - 0.5) * 9
    d = np.minimum(pw / 2 - np.abs(lx) + 1.0, ph - ly - 3 + zack)
    k = stufe(d, 0, 3.5)
    faser, grob = rausch(h, 0.9, 60, 182, 3), rausch(h, 10, 26, 183)
    riss = stufe(rausch(h, 1.1, 50, 184, 2), 0.27, 0.17)
    hoch = 5 * k + faser * 3.4 + grob * 2.5 - riss * 3
    c = farbwahl(nr, 185, ['#8d8373', '#7a6d5b', '#9b8f7c', '#6d5e4b', '#857663', '#8f7a5e'], [4, 3, 3, 2, 3, 1.5])
    c = c * (0.66 + 0.62 * faser)[..., None]
    c = mische(c, lin('#2a2018'), np.clip(riss * 0.7 + (1 - k) * 0.6 + stufe(ly, ph * 0.35, 0) * 0.45, 0, 1))
    c = mische(c, lin('#66713d'), stufe(rausch(h, 9, 9, 186, 3), 0.66, 0.84) * (je_stein(nr, 187) > 0.5) * 0.7)
    return feld(hoch, c, 0.92, 0.9, um=False)


def pflaster(h):
    """Rundes Kopfsteinpflaster in krummen Reihen: 10 Reihen, jeder Stein gewölbt und blank getreten."""
    nr, ab, lx, ly = steine(h, 9, 38, 0.24, 191, fuge=3.4, rund=11, krumm=3.4)
    rund = np.sqrt(np.clip(1 - 0.62 * (np.abs(lx) ** 2.4 + np.abs(ly) ** 2.4), 0, 1))
    k = stufe(ab, -1, 5)
    narbe, korn = rausch(h, 7, 6, 193, 3), rausch(h, 1.3, 1.3, 194, 2)
    hoch = k * (5 + 7 * rund + je_stein(nr, 195, -1.4, 1.4)) + (narbe - 0.5) * 3.2 * k + korn * 1.3
    c = farbwahl(nr, 196, ['#8c857a', '#9a9285', '#7c766d', '#a39a8a', '#8e8270', '#6f6b66', '#978872'], [4, 4, 3, 2, 3, 2, 2])
    c = c * (0.82 + 0.36 * narbe)[..., None] * (0.86 + 0.18 * rund)[..., None]
    f = mische(lin('#5b4d3a'), lin('#7a694f'), rausch(h, 3, 3, 197))
    f = mische(f, lin('#566036'), stufe(rausch(h, 26, 22, 198), 0.6, 0.8) * 0.6)
    return feld(hoch, mische(f, c, stufe(ab, 0.2, 2.6)), 0.86 - 0.14 * k * rund, 0.8)


def zellen(h, n, saat, streck=1.0, krumm=6.0, w=B):
    """Kantige Bruchstücke (nächster von n Zufallspunkten), nahtlos → Nummer, Abstand zur Kluft, Lage im Stück (Bildpunkte)."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(saat)
    p = np.c_[r.uniform(0, w, n), r.uniform(0, h, n) * streck]
    x, y = xy(h)
    x = x + (rausch(h, 22, 14, saat + 1, 3) - 0.5) * 2 * krumm
    y = (y + (rausch(h, 22, 14, saat + 2, 3) - 0.5) * 2 * krumm) * streck
    baum = cKDTree(p % (w, h * streck), boxsize=(w, h * streck))
    d, i = baum.query(np.stack([x % w, y % (h * streck)], -1).reshape(-1, 2), k=2)
    i, d = i.reshape(h, w, 2), d.reshape(h, w, 2)
    dx = (x - p[i[..., 0], 0] + w / 2) % w - w / 2
    dy = (y - p[i[..., 0], 1] + h * streck / 2) % (h * streck) - h * streck / 2
    return i[..., 0], (d[..., 1] - d[..., 0]) / 2, dx, dy


def fels(h):
    """Gewachsener Fels: kantig gebrochene, flach liegende Bänke, kleinere Splitter darin, Klüfte und etwas Flechte."""
    n1, a1, x1, y1 = zellen(h, 40, 201, 1.7, 5)
    n2, a2, x2, y2 = zellen(h, 300, 205, 1.5, 4)
    k1 = lambda s, a: je_stein(n1, s, -a, a)  # noqa: E731
    k2 = lambda s, a: je_stein(n2, s, -a, a)  # noqa: E731
    gross, narbe, korn = rausch(h, 40, 16, 209, 4), rausch(h, 7, 4, 210, 4), rausch(h, 1.4, 1.4, 211, 2)
    schicht = rausch(h, 60, 5, 212, 3)
    hoch = k1(213, 6) + x1 * k1(214, 0.13) + y1 * k1(215, 0.16) + k2(216, 2.2) + x2 * k2(217, 0.22) + y2 * k2(218, 0.26)
    hoch = ndimage.gaussian_filter(hoch, 0.7, mode='wrap') + narbe * 4 + korn * 1.8 + schicht * 1.2 + gross * 5
    kluft = stufe(a1, 1.8, 0.2) * stufe(rausch(h, 26, 26, 219), 0.52, 0.68)
    hoch = hoch - kluft * 5
    c = mische(lin('#7d766b'), lin('#aca291'), np.clip(narbe * 0.5 + gross * 0.3 + korn * 0.2 + k2(220, 0.16), 0, 1)) * (1 + k1(221, 0.13))[..., None]
    c = mische(c, lin('#96805f'), stufe(gross, 0.56, 0.82) * 0.4)
    c = mische(c, lin('#615c54'), stufe(schicht, 0.36, 0.22) * 0.25)
    c = mische(c, lin('#3b362f'), kluft * 0.7)
    c = mische(c, lin('#83885c'), stufe(rausch(h, 9, 7, 222), 0.74, 0.86) * 0.35)
    return feld(hoch, c, 0.93, 0.75)


def werkstein(h):
    """Frisch gebrochener, heller Stein mit Spalt- und Meißelspuren."""
    x, y = xy(h)
    narbe, korn, gross = rausch(h, 9, 7, 211, 4), rausch(h, 1.4, 1.4, 212, 2), rausch(h, 40, 30, 213)
    keil = stufe(np.abs((x % 64) - 32), 3.6, 2.2) * stufe(rausch(h, 60, 20, 214), 0.45, 0.6)
    schlag = np.sin((x * 0.5 + y * 0.9 + rausch(h, 18, 18, 215) * 26) * 0.6) * 0.5 + 0.5
    hoch = narbe * 8 + korn * 2 + gross * 6 - keil * 3 + schlag * 1.6
    c = mische(lin('#a89f8d'), lin('#d0c7b3'), narbe * 0.55 + gross * 0.3 + korn * 0.15)
    c = mische(c, lin('#b09a77'), stufe(gross, 0.55, 0.85) * 0.4)
    return feld(hoch, mische(c, lin('#7b7364'), keil * 0.5), 0.92, 0.7)


def schotter(h):
    """Festgetretener Grund mit Steinsplittern."""
    d = np.full((h, B), 99.0); ident = np.zeros((h, B), int)
    r = np.random.default_rng(221)
    x, y = xy(h)
    n = 900
    px, py, pr = r.uniform(0, B, n), r.uniform(0, h, n), r.uniform(1.6, 5.8, n) ** 1.0
    a, st = r.uniform(0, np.pi, n), r.uniform(0.55, 0.95, n)
    for i in range(n):
        R = int(pr[i] * 1.6 + 2)
        yy = (np.arange(int(py[i]) - R, int(py[i]) + R + 1)) % h
        xx = (np.arange(int(px[i]) - R, int(px[i]) + R + 1)) % B
        gy, gx = np.meshgrid(np.arange(-R, R + 1), np.arange(-R, R + 1), indexing='ij')
        u, v = gx * np.cos(a[i]) + gy * np.sin(a[i]), (-gx * np.sin(a[i]) + gy * np.cos(a[i])) / st[i]
        q = np.maximum(np.abs(u) * 0.8 + np.abs(v) * 0.5, np.abs(v) * 0.95) - pr[i]
        t = np.ix_(yy, xx)
        w = q < d[t]
        d[t] = np.where(w, q, d[t]); ident[t] = np.where(w, i + 1, ident[t])
    k = stufe(d, 0.7, -1.2)
    erde, korn = rausch(h, 30, 22, 222, 4), rausch(h, 1.5, 1.5, 223, 2)
    hoch = erde * 5 + korn * 2.4 + k * (2.4 + je_stein(ident, 224, 0, 2.2))
    c = mische(lin('#7d6c54'), lin('#a3927a'), erde * 0.6 + korn * 0.4)
    s = farbwahl(ident, 225, ['#a69d8d', '#8d8577', '#bcb3a0', '#79736a', '#9c8b72']) * (0.8 + 0.3 * korn)[..., None]
    return feld(hoch, mische(c, s, k), 0.95, 0.8)


def tuch(h):
    """Leinen, hell und neutral (die Farbe kommt aus dem Modell): Köperbindung, weiche Falten, etwas verschossen."""
    x, y = xy(h)
    web = np.sin((x + y) * np.pi / 2) * 0.5 + np.sin((x - y) * np.pi / 4) * 0.3
    falte, fleck, garn_ = rausch(h, 9, 70, 231, 2), rausch(h, 50, 40, 232), rausch(h, 1.0, 26, 233, 2) + rausch(h, 26, 1.0, 234, 2)
    hoch = web * 0.7 + falte * 9 + garn_ * 1.6
    c = lin('#e6dfcf') * (0.80 + 0.16 * garn_ * 0.5 + 0.12 * fleck + 0.10 * falte + 0.05 * web)[..., None]
    return feld(hoch, mische(c, lin('#a89776'), stufe(fleck, 0.62, 0.95) * 0.3), 0.96, 0.6)


def seil(h):
    x, y = xy(h)
    q = (y / h) - 0.5
    rund = np.sqrt(np.clip(1 - (q * 1.9) ** 2, 0, 1))
    dreh = np.abs(np.sin(x * np.pi / 16 + q * 3.0))
    faser = rausch(h, 4, 1.2, 241, 2)
    c = mische(lin('#6f5636'), lin('#b89c6c'), faser * 0.55 + dreh * 0.45) * (0.5 + 0.5 * rund)[..., None]
    return feld(rund * 5 + rund * dreh * 3 + faser, c, 0.94, tief=3, um=False)


def eisen(h):
    """Geschmiedetes Eisen: Hammerspuren, an den Rändern Rost."""
    beule, korn, rost = rausch(h, 7, 7, 251, 2), rausch(h, 1.3, 1.3, 252, 2), stufe(rausch(h, 20, 12, 253, 4), 0.52, 0.72)
    c = mische(lin('#37352f') * (0.8 + 0.5 * beule[..., None]), lin('#5b4132') * (0.7 + 0.6 * korn[..., None]), rost * 0.7)
    return feld(beule * 4 + korn * (0.8 + rost), c, 0.52 + 0.38 * rost, 0.7, metall=0.75 * (1 - rost))


def fell(h):
    """Tierfell, hellbraun und neutral genug zum Einfärben: Haarstrich nach unten, Wirbel, heller Grund."""
    strich, fein, fleck = rausch(h, 1.6, 6, 261, 3), rausch(h, 0.8, 2.6, 262, 2), rausch(h, 14, 12, 263)
    c = mische(lin('#a08366'), lin('#d3bb9c'), np.clip(strich * 0.4 + fein * 0.35 + fleck * 0.35 - 0.05, 0, 1))
    return feld(strich * 3 + fein * 2.5 + fleck * 4, c, 0.97, 0.7)


def stroh(h):
    a, b, c_ = rausch(h, 26, 1.0, 271, 2), rausch(h, 9, 1.3, 272, 2), rausch(h, 40, 16, 273)
    c = mische(lin('#80623a'), lin('#d8b77c'), np.clip(a * 0.7 + b * 0.5 - 0.1, 0, 1)) * (0.8 + 0.3 * c_)[..., None]
    return feld(a * 7 + b * 4, c, 0.95, 0.8)


def garn(h):
    """Aufgewickelter Faden (Garnstränge, Kettfäden), hell – Farbe aus dem Modell. Fäden laufen nach oben."""
    x, y = xy(h)
    q = x + (rausch(h, 9, 40, 281, 2) - 0.5) * 10
    f = np.abs(np.sin(q * np.pi / 8))
    fein = rausch(h, 1.0, 9, 282, 2)
    c = lin('#ece3d0') * (0.42 + 0.42 * f + 0.22 * fein)[..., None]
    return feld(f * 4 + fein * 1.4, c, 0.96, 0.8, tief=3)


def korb(h):
    """Weidenkorb: Ruten um Staken geflochten."""
    x, y = xy(h)
    n, p = 9, B / 40
    rh = h / n
    j = (y / rh).astype(int)
    rund = np.sqrt(np.clip(1 - (((y / rh) % 1 - 0.5) * 2) ** 2, 0, 1))
    vor = np.cos(x / p * np.pi + (j % 2) * np.pi)
    faser = rausch(h, 9, 1.1, 291, 2)
    ton = np.random.default_rng(292).uniform(0.78, 1.12, n + 1)[j]
    c = mische(lin('#6e4f2e'), lin('#b48f59'), faser * 0.6 + rund * 0.4) * (ton * (0.55 + 0.45 * rund) * (0.72 + 0.28 * vor))[..., None]
    return feld(rund * 4 + vor * 3.2 + faser, c, 0.9, 0.8, tief=3, um=False)


def rinde(h):
    x, y = xy(h)
    lang, furche, korn = rausch(h, 34, 5, 301, 4), rausch(h, 46, 4.0, 302, 2), rausch(h, 1.6, 1.4, 303, 2)
    f = stufe(np.abs(furche - 0.5), 0.0, 0.12)
    c = mische(lin('#3a2c20'), lin('#866c50'), f * 0.6 + lang * 0.4) * (0.8 + 0.35 * korn)[..., None]
    c = mische(c, lin('#7e8167'), stufe(rausch(h, 18, 10, 304), 0.64, 0.85) * 0.5)
    return feld(f * 9 + lang * 5 + korn * 1.5, c, 0.96, 0.8)


def stirn(h):
    """Sägeschnitte (Hirnholz): 12 Scheiben, je so breit wie der Streifen hoch ist + Rand."""
    x, y = xy(h)
    p = B / 12
    i = (x // p).astype(int)
    lx, ly = x % p - p / 2, y - h / 2
    r = np.random.default_rng(311)
    ox, oy = r.uniform(-5, 5, 12)[i], r.uniform(-5, 5, 12)[i]
    rr = np.hypot(lx - ox * 0.4, (ly - oy * 0.4)) + (rausch(h, 12, 12, 312) - 0.5) * 6
    ring = np.sin(rr * 2 * np.pi / 4.2) * 0.5 + 0.5
    a = np.arctan2(ly - oy * 0.4, lx - ox * 0.4)
    sp = stufe(np.abs(np.sin(a * 1.5 + i)) * rr, 1.3, 0.3) * stufe(rr, 26, 8)
    c = mische(lin('#a37f52'), lin('#d3b483'), ring * 0.6 + rausch(h, 5, 5, 313) * 0.4) * r.uniform(0.82, 1.08, 12)[i][..., None]
    c = mische(c, lin('#7d5b38'), stufe(rr, 14, 4) * 0.4)
    c = mische(c, lin('#3b291a'), np.clip(sp + stufe(rr, h / 2 - 7, h / 2 - 2), 0, 1) * 0.8)
    return feld(ring * 1.5 - sp * 3, c, 0.9, 0.8, um=False)


def fleisch(h):
    """0–1 Feld: Schweinehälfte (Rippen, Speck, Schwarte), 1–1,5: Schinken und Rauchfleisch, 1,5–2: Wurst."""
    x, y = xy(h)
    fett, faser, korn = rausch(h, 16, 9, 321, 4), rausch(h, 3, 16, 322, 3), rausch(h, 1.4, 1.4, 323, 2)
    rippe = np.sin(y / h * 2 * np.pi * 7 + np.sin(x / 40) * 0.8) * 0.5 + 0.5
    a = mische(lin('#9c4237'), lin('#d9a890'), np.clip(stufe(fett, 0.40, 0.75) * 0.6 + stufe(rippe, 0.6, 1.0) * 0.28 * stufe(rausch(h, 60, 30, 325), 0.35, 0.6), 0, 1))
    b = mische(lin('#6b2f22'), lin('#a8583a'), fett * 0.6 + faser * 0.4)
    c = mische(lin('#7a3a2b'), lin('#a45a43'), korn * 0.4 + fett * 0.6)
    c = mische(c, lin('#d8b69a'), stufe(rausch(h, 2.2, 2.2, 324, 1), 0.72, 0.8) * 0.6)
    f = np.where((x < 512)[..., None], a, np.where((x < 768)[..., None], b, c))
    return feld(fett * 4 + faser * 2 + rippe * 2.5 * (x < 512), f, 0.5, 0.7, um=False)


def fisch(h):
    x, y = xy(h)
    p = 8.0
    r1 = np.hypot((x % p) - p / 2, (y % p) - p * 0.2)
    r2 = np.hypot(((x + p / 2) % p) - p / 2, ((y + p / 2) % p) - p * 0.2)
    s = np.minimum(r1, r2) / p
    t = y / h
    c = mische(lin('#52616a'), lin('#c9cbc4'), stufe(t, 0.25, 0.7)) * (0.72 + 0.6 * stufe(s, 0.62, 0.15))[..., None]
    return feld(stufe(s, 0.6, 0.1) * 2, c, 0.35, 0.8, metall=0.25, tief=2, um=False)


def brot(h):
    k, r, m = rausch(h, 9, 7, 331, 4), stufe(np.abs(rausch(h, 20, 9, 332, 2) - 0.5), 0.05, 0.0), rausch(h, 1.6, 1.6, 333, 2)
    c = mische(lin('#8a5226'), lin('#d09a55'), k * 0.8 + m * 0.2)
    return feld(k * 6 - r * 4 + m * 1.5, mische(c, lin('#ecd9ae'), r * 0.7 + stufe(m, 0.7, 0.9) * 0.3), 0.85, 0.7)


def erz(h):
    """Eisenerz: dunkle rostige Brocken mit metallisch glänzenden Bruchflächen."""
    nr, ab, lx, ly = steine(h, 4, 24, 0.45, 341, fuge=1.5, rund=6, krumm=7, teilen=0.4)
    neig = lx * je_stein(nr, 342, -5, 5) + ly * je_stein(nr, 343, -5, 5)
    n, korn = rausch(h, 6, 6, 344, 4), rausch(h, 1.3, 1.3, 345, 2)
    glanz = stufe(rausch(h, 4, 4, 346, 3), 0.62, 0.74)
    c = farbwahl(nr, 347, ['#5a3427', '#6f4230', '#46352f', '#7d5238', '#3f3a3a', '#69503f']) * (0.7 + 0.6 * n)[..., None]
    c = mische(c, lin('#8f8a86'), glanz * 0.7)
    return feld(stufe(ab, -1, 5) * 7 + neig + n * 5 + korn * 1.4, c, 0.85 - 0.45 * glanz, 0.9, metall=glanz * 0.6)


def gold(h):
    """Heller Quarz mit Goldadern."""
    n, korn, gross = rausch(h, 7, 6, 351, 4), rausch(h, 1.3, 1.3, 352, 2), rausch(h, 28, 20, 353, 3)
    ader = np.clip(stufe(np.abs(rausch(h, 24, 15, 354, 4) - 0.5), 0.028, 0.008) + stufe(rausch(h, 4, 4, 355, 3), 0.76, 0.82), 0, 1)
    c = mische(lin('#978b7b'), lin('#d9d0c0'), n * 0.6 + gross * 0.4)
    c = mische(c, lin('#8b6a49'), stufe(gross, 0.6, 0.85) * 0.5)
    return feld(n * 7 + gross * 8 + korn * 1.4 + ader * 1.5, mische(c, lin('#dfa32b') * (0.8 + 0.4 * korn[..., None]), ader), 0.8 - 0.5 * ader, 0.8, metall=ader * 0.85)


def wasser(h):
    w = rausch(h, 14, 7, 361, 3)
    w2 = rausch(h, 5, 3, 362, 2)
    c = mische(lin('#2f4a4b'), lin('#6d8f8c'), w * 0.7 + stufe(w2, 0.6, 0.85) * 0.4)
    return feld(w * 4 + w2 * 1.6, c, 0.08, 0.6, dunkel=0.1)


def fenster(h):
    """4 Bilder zu je 0,5 Feld: Rauten in Blei · kleine Rechtecke in Blei · Holzsprossen · Butzenscheiben. Fensterflügel mit Holzrahmen ringsum."""
    x, y = xy(h)
    p = B / 4
    i = (x // p).astype(int)
    lx, ly = x % p, y
    glas_t, wol = rausch(h, 40, 30, 371), rausch(h, 9, 9, 372, 2)
    g = 26.0
    a, b = (lx + ly * 0.72) % g, (lx - ly * 0.72) % g
    raute = np.minimum(np.minimum(a, g - a), np.minimum(b, g - b)) * 0.81
    r26 = np.minimum(np.abs((lx + 0.5) % 32 - 16), np.abs((ly - 2) % 28 - 14))
    r26 = np.minimum(16 - np.abs((lx % 32) - 16), 14 - np.abs(((ly - h / 2) % 28) - 14))
    sprosse = np.minimum(np.abs(lx - p / 2), np.abs(((ly - 8) % ((h - 16) / 3)) - 0) + 0.0)
    sprosse = np.minimum(np.minimum(np.abs(lx - p / 3), np.abs(lx - 2 * p / 3)), np.minimum(np.abs(ly - h / 3), np.abs(ly - 2 * h / 3)))
    q = 29.0
    ro = np.hypot((lx % q) - q / 2, ((ly - 6) % q) - q / 2)
    butze = np.abs(ro - q / 2 + 1.5)
    blei = np.where(i == 0, raute, np.where(i == 1, r26, butze))
    steg = np.where(i == 2, stufe(sprosse, 6.0, 4.6), stufe(blei, 1.9, 1.0))
    rahmen = stufe(np.minimum(np.minimum(lx, p - lx), np.minimum(ly - 2, h - 2 - ly)), 15, 13)
    kampfer = stufe(np.abs(lx - p / 2), 6.5, 5.0) * (i != 2)
    holz = np.clip(rahmen + kampfer + steg * (i == 2), 0, 1)
    ein = np.random.default_rng(373).uniform(0.6, 1.35, 4096)[(np.where(i == 0, (lx + ly * 0.72) // g + 31 * ((lx - ly * 0.72 + 400) // g), lx // 32 + 13 * ((ly - h / 2 + 280) // 28)) % 4096).astype(int)]
    c = mische(lin('#1d2829'), lin('#54686a'), glas_t * 0.7 + wol * 0.3) * ein[..., None]
    c = mische(c, lin('#3b4b45'), stufe(ro, 5, 2) * (i == 3))
    c = mische(c, lin('#24211d'), steg * (i != 2))
    faser = rausch(h, 1.2, 30, 374, 2) * 0.5 + rausch(h, 30, 1.2, 375, 2) * 0.5
    c = mische(c, mische(lin('#3b2a1c'), lin('#6d5238'), faser), holz)
    hoch = holz * 6 + steg * (i != 2) * 2.0 + wol * 1.2 * (1 - holz) + faser * holz * 1.5
    r = feld(hoch, c, 0.16 + 0.68 * np.clip(holz + steg * 0.5, 0, 1), 0.8, um=False)
    return r


def tuer(h):
    """8 Bilder zu je 0,25 Feld: Brettertür · Bohlentür · Tor links · Tor rechts · Laden grün · Laden braun · Luke · Bretterwand."""
    x, y = xy(h)
    p = B / 8
    i = (x // p).astype(int)
    lx = x % p
    n = np.array([5, 4, 5, 5, 4, 4, 4, 6])[i]
    bw = p / n
    q = np.abs((lx % bw) - bw / 2)
    bk = (lx // bw).astype(int) + 10 * i
    kante = stufe(bw / 2 - q, 0.4, 2.6)
    faser, grob = rausch(h, 0.9, 80, 381, 3), rausch(h, 14, 60, 382)
    riss = stufe(rausch(h, 1.0, 60, 383, 2), 0.27, 0.16)
    ton = np.random.default_rng(384).uniform(0.82, 1.14, 100)[bk]
    grund = np.array([lin('#7c5c3d'), lin('#5f4630'), lin('#6e5137'), lin('#6e5137'), lin('#5d6a4e'), lin('#6f4e33'), lin('#69513a'), lin('#80694d')])[i]
    c = grund * (0.6 + 0.75 * faser)[..., None] * ton[..., None]
    c = mische(c, lin('#8d8576'), stufe(grob, 0.52, 0.85) * 0.35)
    c = mische(c, lin('#1c130c'), np.clip(riss * 0.7 + (1 - kante), 0, 1))
    hoch = kante * 5 + faser * 2.2 - riss * 2.5
    # Querleisten an Läden und Luke, Eisenbänder an Türen
    leiste = stufe(np.minimum(np.abs(y - h * 0.2), np.abs(y - h * 0.8)), 10, 8.6) * np.isin(i, [4, 5, 6, 7])
    c = mische(c, grund * (0.75 + 0.5 * rausch(h, 60, 1.0, 385))[..., None] * 0.95, leiste); hoch = hoch * (1 - leiste) + leiste * 9
    by = np.minimum(np.abs(y - h * 0.2), np.abs(y - h * 0.76))
    lang = np.where(i == 3, p - lx, lx)
    breit = 5.6 - 2.4 * lang / p + 3.4 * np.exp(-((lang - p * 0.80) / 6) ** 2)
    band = stufe(by - breit, 0.8, -0.8) * (lang < p * 0.88) * (i < 4)
    nagel = stufe(np.hypot((lx % 21) - 10.5, by), 3.0, 1.8) * band
    ring = stufe(np.abs(np.hypot(np.where(i == 3, lx - 16, lx - (p - 16)), y - h * 0.52) - 7), 2.6, 1.4) * (i < 4)
    m = np.clip(band + ring, 0, 1)
    c = mische(c, lin('#2c2926') * (0.8 + 0.6 * rausch(h, 5, 5, 386)[..., None]), m)
    return feld(hoch + m * 3.0 + nagel * 2.4, c, 0.86 - 0.3 * m, 0.85, metall=m * 0.6, um=False)


def laub(h):
    nr, ab, lx, ly = steine(h, 5, 11, 0.3, 391, fuge=0.8, rund=5, krumm=5)
    n = rausch(h, 5, 5, 392, 3)
    c = mische(lin('#5d7a3a'), lin('#a9bd73'), np.clip(n * 0.7 + je_stein(nr, 393) * 0.4, 0, 1)) * (0.45 + 0.6 * stufe(ab, -0.5, 4))[..., None]
    c = mische(c, lin('#c9d19c'), stufe(np.abs(lx), 0.14, 0.04) * 0.4)
    return feld(stufe(ab, -1, 4) * 5 + n * 3, c, 0.75, 0.9)


def glatt(h):
    """Fast weiß, feine Narbe: für alles, was seine Farbe aus dem Modell bekommt (Obst, Ton, Käse)."""
    n, k = rausch(h, 9, 9, 401, 3), rausch(h, 1.5, 1.5, 402, 2)
    return feld(n * 3 + k * 1.0, lin('#f2ece2') * (0.84 + 0.2 * n)[..., None], 0.62, 0.6, dunkel=0.2)


def rechnen(name):
    h = LAGE[name][1]
    fn = globals()[name]
    if name in FLAECHIG:      # Streifen ohne Rand rechnen, dann oben und unten fortsetzen
        q = fn(h - 2 * RAND)
        return {k: np.concatenate([a[-RAND:], a, a[:RAND]]) for k, a in q.items()}
    return fn(h)


def bild(ordner, nur=None):
    datei = f'{ordner}/bau-streifen.npz'
    alt = {}
    if nur and os.path.exists(datei):
        with np.load(datei) as d:
            alt = {k: d[k] for k in d.files}
    F, N, O = np.zeros((H, B, 3), np.float32), np.zeros((H, B, 3), np.float32), np.zeros((H, B, 3), np.float32)
    if alt:
        F, N, O = alt['F'], alt['N'], alt['O']
    for n, h in STREIFEN:
        if alt and n not in nur:
            continue
        q = rechnen(n)
        s = slice(LAGE[n][0], LAGE[n][0] + h)
        F[s], N[s] = q['farbe'], q['normal']
        O[s] = np.stack([0.3 + 0.7 * q['ao'], np.clip(q['rau'], 0.03, 1), q['metall']], -1)
    np.savez(datei, F=F, N=N, O=O)
    # im Licht des Spiels wirkt alles heller und blasser: etwas satter und dunkler ausgeben
    gr = F @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    f = np.clip(gr[..., None] + (F - gr[..., None]) * 1.10, 0, 1) * 0.90
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    Image.fromarray(b8(srgb(f))).save(f'{ordner}/bau-farbe.png')
    Image.fromarray(b8(N * 0.5 + 0.5)).save(f'{ordner}/bau-normal.png')
    Image.fromarray(b8(O)).save(f'{ordner}/bau-orm.png')


def webp(ordner):
    """Farbe in voller Größe, Relief und Glanz halb so groß."""
    Image.open(f'{ordner}/bau-farbe.png').save(f'{ordner}/farbe.webp', 'WEBP', quality=80, method=6)
    v = np.asarray(Image.open(f'{ordner}/bau-normal.png'), np.float32) / 127.5 - 1
    v = v.reshape(H // 2, 2, B // 2, 2, 3).mean((1, 3))
    v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)
    Image.fromarray(np.uint8(np.clip((v + 1) * 127.5 + 0.5, 0, 255))).save(f'{ordner}/normal.webp', 'WEBP', quality=84, method=6)
    Image.open(f'{ordner}/bau-orm.png').resize((B // 2, H // 2), Image.LANCZOS).save(f'{ordner}/orm.webp', 'WEBP', quality=76, method=6)
    return dict(farbe=f'{ordner}/farbe.webp', normal=f'{ordner}/normal.webp', orm=f'{ordner}/orm.webp')


if __name__ == '__main__':
    o = sys.argv[1]
    os.makedirs(o, exist_ok=True)
    bild(o, next((a[4:].split(',') for a in sys.argv[2:] if a.startswith('nur=')), None))
    d = webp(o)
    print({k: os.path.getsize(v) // 1024 for k, v in d.items()}, 'KB')
