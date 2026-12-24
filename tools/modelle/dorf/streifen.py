"""Oberflächenbild des Dorfs: alle Materialien als waagerechte Streifen in EINEM Bild (1024 × 2048).

Jeder Streifen ist 2 Felder lang und läuft links/rechts nahtlos weiter; 512 Bildpunkte = 1 Feld.
  Dach, Flechtwand und Rutenwand werden als feine Körper gebaut (Tausende einzelne Halme, Ruten, Streifen) und gebacken;
  Holz, Schnitzwerk, Seil, Korb, Ton, Stein, Matte, Netz entstehen als feines Höhenfeld mit Farbe.
Aufruf:  $BLENDER_PY tools/modelle/dorf/streifen.py <arbeitsordner> [nur=rechnen]
Ergebnis im Ordner: dorf-farbe.png (mit Ausschnitt), dorf-normal.png, dorf-orm.png
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

B, H, DICHTE, LANG = 1024, 2048, 512, 2.0
# Name → Höhe in Bildpunkten (von oben nach unten im Bild); 'dach' und 'netz' haben ausgeschnittene Ränder
STREIFEN = [('dach', 400), ('flecht', 256), ('ruten', 224), ('stamm', 96), ('bohlen', 144), ('schnitz', 160), ('fries', 96), ('seil', 56),
            ('korb', 104), ('ton', 104), ('stein', 104), ('matte', 104), ('netz', 112), ('rest', 88)]
assert sum(h for _, h in STREIFEN) == H, sum(h for _, h in STREIFEN)
RAND = 6
LAGE = {}
_y = 0
for _n, _h in STREIFEN:
    LAGE[_n] = (_y, _h)      # obere Zeile, Höhe (Bild von oben gezählt)
    _y += _h


def uv(name, u, v):
    """u in Feldern entlang des Streifens, v 0 (unten) … 1 (oben) → Bildkoordinaten (v nach oben wie in Blender)."""
    y, h = LAGE[name]
    return np.asarray(u, float) / LANG, 1 - (y + RAND + (1 - np.asarray(v, float)) * (h - 2 * RAND)) / H


def hoehe(name):
    """Höhe des Streifens in Feldern."""
    return (LAGE[name][1] - 2 * RAND) / DICHTE


def lin(h):
    h = h.lstrip('#')
    v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


# ---------- Rechnen auf Höhenfeldern (Zeile 0 = oben) ----------
R = np.random.default_rng(11)


def rausch(h, w, lx, ly, saat, stufen=3):
    """Weiches Rauschen 0..1, waagerecht nahtlos; lx/ly = Größe der Flecken in Bildpunkten."""
    r = np.random.default_rng(saat)
    aus = np.zeros((h, w))
    g = 1.0
    for s in range(stufen):
        a = r.standard_normal((h + 64, w))
        a = ndimage.gaussian_filter(a, (max(ly / 2 ** s, 0.3), max(lx / 2 ** s, 0.3)), mode=('reflect', 'wrap'))[32:32 + h]
        aus += g * (a - a.mean()) / (a.std() + 1e-9)
        g *= 0.55
    return ndimage.uniform_filter(0.5 + 0.5 * np.clip(aus / 3.0, -1, 1), 1)


def stufe(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mische(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 else t
    return a * (1 - t) + b * t


def feld(hoch, farbe, rau, staerke=1.0, alpha=None, metall=0.0, tief=5):
    """Höhenfeld (in Bildpunkten) → Farbe, Normale, Verschattung, Rauheit."""
    h = hoch
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * staerke
    dy = np.gradient(h, axis=0) * staerke
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ao = 1.0
    for s in (1.5, tief, tief * 3):
        t = ndimage.gaussian_filter(h, s, mode=('nearest', 'wrap')) - h
        ao = ao * np.clip(1 - np.maximum(t, 0) / (s * 1.1) * 0.85, 0.25, 1)
    f = farbe * (0.55 + 0.45 * ao[..., None])
    return dict(farbe=f, normal=n, ao=ao, rau=np.broadcast_to(rau, h.shape).copy(), metall=np.full(h.shape, metall), alpha=np.ones_like(h) if alpha is None else alpha)


def netz_xy(name):
    h = LAGE[name][1]
    y, x = np.mgrid[0:h, 0:B].astype(float)
    return x + 0.5, y + 0.5, h


def stamm():
    x, y, h = netz_xy('stamm')
    faser = rausch(h, B, 90, 1.0, 1)
    grob = rausch(h, B, 60, 10, 2)
    riss = stufe(rausch(h, B, 70, 1.4, 3, 2), 0.36, 0.22)
    ast = np.zeros((h, B))
    for i in range(9):
        ax, ay = R.uniform(0, B), R.uniform(12, h - 12)
        d = np.hypot((((x - ax + B / 2) % B) - B / 2) / 2.0, y - ay)
        ast = np.maximum(ast, np.exp(-(d / 4.2) ** 2) * R.uniform(0.6, 1))
    hoch = faser * 2.2 + grob * 5 - riss * 3.2 + ast * 3
    c = mische(lin('#6d5038'), lin('#a08665'), faser)
    c = mische(c, lin('#8d8a7c'), stufe(grob, 0.5, 0.85) * 0.55)     # vergrautes Holz
    c = mische(c, lin('#34261a'), np.clip(riss * 0.85 + ast * 0.7, 0, 1))
    return feld(hoch, c, 0.86 + 0.08 * faser)


def bohlen():
    x, y, h = netz_xy('bohlen')
    n = 4
    bh = h / n
    nr = np.minimum((y / bh).astype(int), n - 1)
    q = (y / bh - nr) - 0.5
    stoss = np.array([170, 610, 380, 890])[nr]
    dx = np.abs(((x - stoss + B / 2) % B) - B / 2)
    fuge = np.minimum((0.5 - np.abs(q)) * bh, dx)
    fuge += (rausch(h, B, 25, 3, 5) - 0.5) * 2.2
    kante = stufe(fuge, 0.6, 3.6)
    faser = rausch(h, B, 110, 0.9, 6)
    # Spuren des Dechsels: flache Mulden quer zur Bohle
    mulde = np.sin((x + 26 * rausch(h, B, 40, 12, 7) + nr * 37) * 2 * np.pi * 32 / B) * 0.5 + 0.5
    hoch = kante * 7 + faser * 1.6 + mulde * 1.6 + np.array([0, 1.2, 0.4, 1.6])[nr]
    ton = np.array([0.86, 1.05, 0.94, 1.12])[nr] * np.where(x > stoss, 1.0, 0.93)
    c = mische(lin('#7a5a3c'), lin('#ad906a'), faser * 0.8 + mulde * 0.2) * ton[..., None]
    c = mische(c, lin('#8f8b7d'), stufe(rausch(h, B, 60, 14, 8), 0.5, 0.8) * 0.45)
    c = mische(lin('#1f150d'), c, kante)
    return feld(hoch, c, 0.84)


def _bemalt(tief, hoch, faser, farbe_tief, x, y, h, saat):
    """geschnitztes Holz: erhabene Teile blankes Holz, Vertiefungen mit Kalk oder Ocker ausgerieben (abgewittert)."""
    holz = mische(lin('#5f3f28'), lin('#93693f'), faser)
    ab = stufe(rausch(h, B, 9, 6, saat), 0.35, 0.62)
    return mische(holz, farbe_tief * (0.8 + 0.3 * faser[..., None]), np.clip(tief * (0.35 + 0.65 * ab), 0, 1))


def schnitz():
    """Schnitzband der Pfosten: laufende Wellen, dazwischen Schuppen – Meer und Fisch, das Zeichen des Dorfs."""
    x, y, h = netz_xy('schnitz')
    p = B / 8
    faser = rausch(h, B, 90, 0.9, 12)
    t = np.zeros((h, B))                      # 1 = tief ausgeschnitten
    kalk = np.zeros((h, B))
    # oberes und unteres Band: laufende Welle mit eingerolltem Kamm
    for y0, spiegel in ((30.0, 1), (h - 30.0, -1)):
        lx = ((x * spiegel) % p) - p / 2
        ly = (y - y0) * spiegel
        r = np.hypot(lx, ly)
        a = np.arctan2(ly, lx)
        spir = np.abs(((r - 3.6 * (a + np.pi) / np.pi * 1.55) % 11.2) - 5.6)
        in_kreis = stufe(r, 25, 22)
        welle = np.abs(ly + 9 * np.cos((lx / p) * 2 * np.pi) - 9)
        t = np.maximum(t, in_kreis * stufe(spir, 3.6, 1.9))
        t = np.maximum(t, (1 - in_kreis) * stufe(welle, 5.0, 2.8) * stufe(np.abs(y - y0), 27, 24))
        t = np.maximum(t, stufe(np.abs(np.abs(y - y0) - 28.0), 2.6, 1.2))
    kalk[:] = t
    # Mitte: Schuppen in versetzten Reihen (Ocker)
    m0, m1 = 62.0, h - 62.0
    rh = (m1 - m0) / 2
    schuppe = np.zeros((h, B))
    for rr in range(-1, 3):
        cy = m0 + rr * rh
        cx = ((x + (rr % 2) * p / 4) % (p / 2)) - p / 4
        d = np.hypot(cx, (y - cy) * (p / 4) / rh)
        im = (y > cy) & (d < p / 4)
        ring = np.minimum(np.abs(d - p / 4 + 2), np.abs(d - p / 4 + 11))
        schuppe = np.where(im, stufe(ring, 3.4, 1.4), schuppe)
    mitte = stufe(y, m0 - 1, m0 + 1) * stufe(y, m1 + 1, m1 - 1)
    schuppe *= mitte
    t = np.maximum(t * (1 - mitte), schuppe)
    farbe = mische(np.broadcast_to(lin('#cfc4a6'), (h, B, 3)), lin('#b9782c'), mitte)
    hoch = -ndimage.gaussian_filter(t, 0.8, mode=('nearest', 'wrap')) * 6.5 + faser * 1.3
    return feld(hoch, _bemalt(t, hoch, faser, farbe, x, y, h, 13), 0.78 - 0.1 * (1 - t), tief=4)


def fries():
    """Schmales Band: Rauten zwischen Fischgrät, für Firstbretter, Schwellen und Paddel."""
    x, y, h = netz_xy('fries')
    p = B / 12
    faser = rausch(h, B, 90, 0.9, 22)
    lx, ly = np.abs((x % p) - p / 2), np.abs(y - h / 2)
    raute = lx / (p / 2) + ly / 26.0
    t = stufe(np.abs(raute - 0.92), 0.13, 0.07)
    innen = stufe(raute, 0.52, 0.42)
    rand = stufe(np.abs(ly - 33), 2.6, 1.3)
    grat = stufe(np.abs((((x + ly * 0.9) % (p / 4)) - p / 8)), 1.5, 3.0) * 0
    t = np.maximum(np.maximum(t, rand), innen)
    keil = stufe(np.abs(((x + (ly - 36) * 1.2) % (p / 3)) - p / 6), 3.4, 2.0) * stufe(ly, 35, 37)
    t = np.maximum(t, keil + grat)
    farbe = mische(np.broadcast_to(lin('#cfc4a6'), (h, B, 3)), lin('#b9782c'), innen)
    farbe = mische(farbe, lin('#2b211a'), stufe(ly, 34, 36))
    hoch = -ndimage.gaussian_filter(t, 0.8, mode=('nearest', 'wrap')) * 5.5 + faser * 1.3
    return feld(hoch, _bemalt(t, hoch, faser, farbe, x, y, h, 23), 0.8, tief=4)


def seil():
    x, y, h = netz_xy('seil')
    n = 5
    rh = h / n
    q = (y / rh) % 1 - 0.5
    nr = (y / rh).astype(int)
    rund = np.sqrt(np.clip(1 - (q * 2.05) ** 2, 0, 1))
    dreh = np.abs(np.sin((x / 13.0 * np.pi * (1024 / 1024) * (13 * 78 / 1024)) + q * 2.6 + nr))
    faser = rausch(h, B, 5, 1.2, 31, 2)
    hoch = rund * 5 + rund * dreh * 2.6 + faser * 1.0
    c = mische(lin('#7d6340'), lin('#c5ab7c'), faser * 0.6 + dreh * 0.4) * (0.35 + 0.65 * rund[..., None])
    return feld(hoch, c, 0.93, tief=3)


def korb():
    """Wulstkorb: Lage auf Lage gewickeltes Gras, mit dunklem Muster."""
    x, y, h = netz_xy('korb')
    n = 10
    rh = h / n
    q = (y / rh) % 1 - 0.5
    nr = (y / rh).astype(int)
    rund = np.sqrt(np.clip(1 - (q * 2.0) ** 2, 0, 1))
    stich_p = B / 128
    st = np.abs((((x + q * 6 + nr * 3.3) % stich_p) / stich_p) - 0.5) * 2
    faser = rausch(h, B, 2.4, 1.2, 41, 2)
    hoch = rund * 5 + stufe(st, 1.0, 0.5) * 1.3 * rund + faser * 0.7
    zelle = np.floor((x + nr * 3.3) / stich_p)
    k = np.abs(((zelle + 0.0) % 16) - 7.5)
    dunkel = ((np.abs(nr - 4.5) + 0.5) >= 1) & (np.abs(k - (np.abs(nr - 4.5) * 1.5 + 0.2)) < 1.1) & (nr > 1) & (nr < 8)
    c = mische(lin('#94703f'), lin('#cfae74'), faser * 0.6 + rund * 0.4)
    c = np.where(dunkel[..., None], c * lin('#6b4a34') / lin('#b89358'), c)
    c = c * (0.4 + 0.6 * rund[..., None])
    return feld(hoch, c, 0.9, tief=3)


def ton():
    x, y, h = netz_xy('ton')
    gr = rausch(h, B, 40, 14, 51)
    dreh = rausch(h, B, 200, 1.1, 52, 2)
    korn = rausch(h, B, 1.2, 1.2, 53, 1)
    c = mische(lin('#8a4f30'), lin('#b9774a'), gr * 0.7 + dreh * 0.3)
    c = mische(c, lin('#4a3426'), stufe(rausch(h, B, 50, 24, 54), 0.5, 0.95) * 0.6)     # Brandflecken
    p = B / 16
    ly = y - h * 0.42
    welle = np.abs(ly + 7 * np.sin(x / p * 2 * np.pi))
    b = np.maximum(stufe(welle, 3.2, 2.0), np.maximum(stufe(np.abs(ly - 17), 2.4, 1.4), stufe(np.abs(ly + 17), 2.4, 1.4)))
    b *= stufe(rausch(h, B, 5, 4, 55), 0.3, 0.5)
    c = mische(c, lin('#d8cdb2'), b * 0.85)
    return feld(dreh * 1.6 + korn * 0.5 + gr * 2, c, 0.68 + 0.12 * korn)


def stein():
    x, y, h = netz_xy('stein')
    gr = rausch(h, B, 26, 20, 61, 4)
    korn = rausch(h, B, 1.4, 1.4, 62, 2)
    riss = stufe(np.abs(rausch(h, B, 34, 20, 63) - 0.5), 0.02, 0.0)
    c = mische(lin('#6f6a62'), lin('#a59d8e'), gr * 0.6 + korn * 0.4)
    c = mische(c, lin('#8c7a5c'), stufe(rausch(h, B, 50, 24, 64), 0.5, 0.8) * 0.5)
    c = mische(c, lin('#7d8557'), stufe(rausch(h, B, 14, 10, 65), 0.66, 0.8) * 0.55)       # Flechten
    c = mische(c, lin('#3c3831'), riss * 0.25)
    return feld(gr * 11 + korn * 1.8 - riss * 2, c, 0.9)


def matte():
    """Geflochtene Matte mit Zickzackband, oben und unten Rand."""
    x, y, h = netz_xy('matte')
    s = B / 160
    i, j = np.floor(x / s), np.floor(y / s)
    qx, qy = x / s - i - 0.5, y / s - j - 0.5
    ueber = ((i + j) % 2) == 0
    hoch = np.where(ueber, np.cos(qx * np.pi) * 2.0 + np.sqrt(np.clip(1 - (qy * 1.9) ** 2, 0, 1)) * 1.2, np.cos(qy * np.pi) * 2.0 + np.sqrt(np.clip(1 - (qx * 1.9) ** 2, 0, 1)) * 1.2)
    faser = rausch(h, B, 2, 2, 71, 2)
    c = mische(lin('#a88f5f'), lin('#d3bd8b'), faser)
    z = np.abs((i % 20) - 9.5) * 0.7
    jm = j - h / s / 2
    band = (np.abs(jm + z - 3.5) < 1.6)
    band2 = (np.abs(np.abs(jm) - 6.0) < 0.9)
    c = np.where(band[..., None], lin('#a9692a') * (0.7 + 0.5 * faser[..., None]), c)
    c = np.where(band2[..., None], lin('#3a2c22') * (0.8 + 0.6 * faser[..., None]), c)
    return feld(hoch, c, 0.92, tief=3)


def netz():
    """Fischernetz: Rautenmaschen mit Knoten, Löcher ausgeschnitten."""
    x, y, h = netz_xy('netz')
    n = 40
    p = B / n
    q = p * 1.05
    a = (x / p + y / q) % 1
    b = (x / p - y / q) % 1
    da, db = np.minimum(a, 1 - a) * p * 0.72, np.minimum(b, 1 - b) * p * 0.72
    faden = np.minimum(da, db)
    knoten = np.hypot(da, db)
    dick = 1.75
    d = np.minimum(faden - dick, knoten - 3.5)
    rand = np.minimum(np.abs(y - 9), np.abs(y - h + 9)) - 3.0
    d = np.minimum(d, rand)
    faser = rausch(h, B, 2, 2, 81, 2)
    al = stufe(d, 0.7, -0.7)
    c = mische(lin('#8a7657'), lin('#b8a585'), faser)
    r = feld(np.clip(-d, 0, 3) * 1.4 + faser, c, 0.93, alpha=al, tief=2)
    return r


def rest():
    """Links Fische zum Trocknen (0–0,5 Felder, ausgeschnitten), dann Glut (0,5–1,0), dann Kohle und Asche (1,0–2,0)."""
    x, y, h = netz_xy('rest')
    faser = rausch(h, B, 2, 2, 91, 2)
    gr = rausch(h, B, 12, 9, 92)
    # Fische, Kopf oben: je 64 Punkte breit, 4 Stück
    cx = (x % 64) - 32
    t = (y - 5) / (h - 10)
    halb = np.where(t < 0.74, 11.5 * np.sqrt(np.clip(np.sin(np.clip(t / 0.80, 0, 1) * np.pi), 0, 1)) + 1.2, 2.0 + (t - 0.74) * 46)
    halb = np.where(t > 0.97, 0, halb) * (t > 0.0)
    kerbe = (t > 0.9) & (np.abs(cx) < (t - 0.88) * 60)
    d = halb - np.abs(cx)
    al = stufe(d, -0.5, 0.8) * (~kerbe) * (x < 256)
    schupp = 0.5 + 0.5 * np.sin(cx * 1.4) * np.sin(y * 1.4)
    fisch = mische(lin('#6e6a60'), lin('#b9b09a'), schupp * 0.5 + stufe(np.abs(cx), 8, 2) * 0.5)
    fisch = mische(fisch, lin('#8a6a45'), gr * 0.5)
    fisch = mische(fisch, lin('#1a1512'), stufe(np.hypot(np.abs(cx) - 4, y - 14), 2.4, 1.4))
    hoch_f = np.clip(d, 0, 9) * 0.9 + schupp * 0.8
    # Glut und Kohle: Brocken
    z = ndimage.zoom(np.random.default_rng(93).standard_normal((8, 64)), (h / 8, B / 64), order=3, mode='grid-wrap')[:h, :B]
    br = stufe(np.abs(z), 0.05, 0.5)
    glut = mische(lin('#ff7a1c') * 1.0, lin('#2a1a14'), br * 0.85)
    glut = mische(glut, lin('#ffd070'), stufe(br, 0.25, 0.0) * 0.6)
    kohle = mische(lin('#151210'), lin('#47413b'), faser * 0.5 + br * 0.3)
    kohle = mische(kohle, lin('#a39c92'), stufe(gr, 0.5, 0.75) * 0.8)
    w = lambda a, b: ((x >= a) & (x < b)).astype(float)  # noqa: E731
    c = fisch * w(0, 256)[..., None] + glut * w(256, 512)[..., None] + kohle * w(512, 1024)[..., None]
    hoch = hoch_f * w(0, 256) + (br * 6 + faser) * w(256, 1024)
    a = np.where(x < 256, al, 1.0)
    return feld(hoch, c, np.where(x < 256, 0.55, 0.95), alpha=a)


RECHNEN = dict(stamm=stamm, bohlen=bohlen, schnitz=schnitz, fries=fries, seil=seil, korb=korb, ton=ton, stein=stein, matte=matte, netz=netz, rest=rest)


# ---------- Feine Körper (Blender) ----------
def roehren(K, r, seiten=4):
    """Viele Röhren auf einmal. K = (Anzahl, Punkte, 3) Mittellinien, r = (Anzahl, Punkte) Halbmesser → Punkte, Vierecke."""
    n, m, _ = K.shape
    t = np.gradient(K, axis=1)
    t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-12
    q = np.cross(t, np.array([0, 0, 1.0]))
    q /= np.linalg.norm(q, axis=2, keepdims=True) + 1e-12
    o = np.cross(q, t)
    w = np.arange(seiten) / seiten * 2 * np.pi + np.pi / 4
    P = K[:, :, None] + r[:, :, None, None] * (q[:, :, None] * np.cos(w)[None, None, :, None] + o[:, :, None] * np.sin(w)[None, None, :, None])
    idx = np.arange(n * m * seiten).reshape(n, m, seiten)
    a, b = idx[:, :-1], idx[:, 1:]
    F = np.stack([a, np.roll(a, -1, 2), np.roll(b, -1, 2), b], -1).reshape(-1, 4)
    return P.reshape(-1, 3), F


def _dach(hy):
    """Langstroh: Reihe über Reihe hängende Halmbündel, unten ausgefranst."""
    r = np.random.default_rng(5)
    K, Q, C, L = [], [], [], []
    reihen = 19
    for z in range(reihen):
        y_tip = 0.05 + (hy - 0.02) * z / (reihen - 1)
        n = 620 if z else 760
        x = (np.arange(n) + r.uniform(-0.5, 0.5, n)) / n * LANG
        bd = np.floor(x / LANG * 46).astype(int)      # Bündel
        by, ba, bc = r.normal(0, 0.012, 47)[bd], r.normal(0, 0.055, 47)[bd], r.uniform(0, 1, 47)[bd]
        lang = r.uniform(0.18, 0.34, n)
        ang = ba + r.normal(0, 0.05, n) + (r.random(n) < 0.05) * r.normal(0, 0.28, n)
        yt = y_tip + by + r.normal(0, 0.012, n) - (r.random(n) < 0.08) * r.uniform(0, 0.045, n) * (1 if z else 0.6)
        yt = np.maximum(yt, 0.004)
        s = np.linspace(0, 1, 5)
        zz = 0.012 + r.uniform(0, 0.020, n)
        px = x[:, None] + np.sin(ang)[:, None] * lang[:, None] * (1 - s) + r.normal(0, 0.004, n)[:, None] * np.sin(s * np.pi)
        py = yt[:, None] + np.cos(ang)[:, None] * lang[:, None] * (1 - s)
        pz = zz[:, None] * (0.15 + 0.85 * s ** 0.8) + r.normal(0, 0.003, n)[:, None] * s
        pz += (reihen - z) * 0.0002
        rad = r.uniform(0.0016, 0.0030, n)[:, None] * np.array([1, 1, 1, 0.9, 0.35])
        ton = 0.62 + 0.45 * r.random(n) + 0.18 * (bc - 0.5)
        gelb, grau, braun = lin('#c9a765'), lin('#a3987f'), lin('#7b5c36')
        w1, w2 = np.clip(r.normal(0.35, 0.25, n) + (bc - 0.5) * 0.3, 0, 1), (r.random(n) < 0.2) * r.uniform(0.3, 1, n)
        c = (gelb * (1 - w1[:, None]) + grau * w1[:, None]) * (1 - w2[:, None]) + braun * w2[:, None]
        c = c * ton[:, None]
        kk = np.stack([px, py, pz], -1)
        K.append(kk); Q.append(rad); C.append(c)
    K, Q, C = np.concatenate(K), np.concatenate(Q), np.concatenate(C)
    return _nahtlos(K, Q, C)


def _nahtlos(K, Q, C):
    KK, QQ, CC = [K], [Q], [C]
    for s in (-1, 1):
        w = (K[:, :, 0].max(1) + s * LANG > -0.25) & (K[:, :, 0].min(1) + s * LANG < LANG + 0.25)
        k = K[w].copy(); k[:, :, 0] += s * LANG
        KK.append(k); QQ.append(Q[w]); CC.append(C[w])
    return np.concatenate(KK), np.concatenate(QQ), np.concatenate(CC)


def _flecht(hy):
    """Flechtwand: flache Rohrstreifen im Rauten-Köper, dunkle Kette, helle Schüsse, zwei Ocker-Bänder."""
    r = np.random.default_rng(6)
    ns, nz = 96, int(round((hy + 0.04) / (LANG / 96)))
    p = LANG / ns
    P, F, C = [], [], []

    def ueber(i, j):  # liegt der senkrechte Streifen oben?
        a = np.abs((i % 24) - 12) + np.abs((j % 24) - 12)
        return (a % 4) < 2

    def band(mitte, laengs, hoch, breit, farbe):
        """mitte (M,3), quer konstant; hoch schon in mitte z"""
        m = len(mitte)
        quer = np.array([0, 1.0, 0]) if laengs == 'x' else np.array([1.0, 0, 0])
        prof = np.array([-1, -0.55, 0, 0.55, 1])
        zz = np.array([-0.0022, -0.0003, 0.0006, -0.0003, -0.0022])
        q = mitte[:, None] + prof[None, :, None] * quer * breit / 2 + zz[None, :, None] * np.array([0, 0, 1.0])
        o = sum(len(a) for a in P)
        ix = np.arange(m * 5).reshape(m, 5) + o
        f = np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], -1).reshape(-1, 4)
        if laengs == 'x':
            f = f[:, ::-1]
        P.append(q.reshape(-1, 3)); F.append(f[:, ::-1]); C.append(np.repeat(farbe, 5, 0))
    amp, fein = 0.0045, 4
    for i in range(-3, ns + 3):
        s = np.arange((nz + 2) * fein + 1) / fein - 1
        j = np.floor(s).astype(int)
        ob = np.where(ueber(i % ns, j), 1.0, -1.0)
        z = ndimage.gaussian_filter1d(ob, fein * 0.45) * amp + 0.012
        x0 = (i + 0.5) * p + r.normal(0, 0.0006)
        m = np.stack([x0 + 0.0008 * np.sin(s * 0.7 + i), s * p, z], -1)
        t = 0.75 + 0.4 * np.random.default_rng(100 + i % ns).random()
        c = np.outer(np.full(len(s), t), lin('#6a4527')) * (0.85 + 0.3 * r.random(len(s)))[:, None]
        band(m, 'y', None, p * 0.93, c)
    for j in range(-1, nz + 1):
        s = np.arange((ns + 6) * fein + 1) / fein - 3
        i = np.floor(s).astype(int)
        ob = np.where(ueber(i % ns, j), -1.0, 1.0)
        z = ndimage.gaussian_filter1d(ob, fein * 0.45) * amp + 0.012
        y0 = (j + 0.5) * p + r.normal(0, 0.0005)
        m = np.stack([s * p, y0 + 0.0006 * np.sin(s * 2 * np.pi * 3 / ns + j), z], -1)
        grund = lin('#b9722b') if j in (4, 5, nz - 6, nz - 5) else lin('#cdb482')
        t = (0.8 + 0.3 * r.random()) * (0.92 + 0.12 * np.sin((s % ns) * 2 * np.pi * 7 / ns + j * 2.1))
        band(m, 'x', None, p * 0.93, t[:, None] * grund)
    return np.concatenate(P), np.concatenate(F), np.concatenate(C)


def _ruten(hy):
    """Rutenwand: Weiden um senkrechte Staken geflochten, noch mit Rinde."""
    r = np.random.default_rng(7)
    n = 20
    p = LANG / n
    K, Q, C = [], [], []
    m = 9
    # Staken
    for i in range(n):
        y = np.linspace(-0.05, hy + 0.05, m * 14)
        K.append(np.stack([np.full(len(y), (i + 0.5) * p) + 0.004 * np.sin(y * 9 + i), y, np.full(len(y), 0.018)], -1)[None])
        Q.append(np.full((1, len(y)), 0.011)); C.append((lin('#6b5238') * r.uniform(0.7, 1.1))[None])
    dicht = 0.0165
    x = np.linspace(0, LANG, m * 14)
    # alle Linien haben gleich viele Punkte (126) – x über die ganze Länge, dazu nahtlose Welle
    for j in range(int((hy + 0.06) / dicht)):
        ph = (j % 2) * np.pi
        z = 0.018 + 0.0155 * np.cos(x / p * np.pi + ph)
        y = -0.03 + j * dicht + 0.0035 * np.sin(x / LANG * 2 * np.pi * r.integers(1, 5) + r.uniform(0, 6)) + r.normal(0, 0.0012)
        rad = 0.0086 * (1 + 0.16 * np.sin(x / LANG * 2 * np.pi * r.integers(1, 4) + r.uniform(0, 6))) * r.uniform(0.88, 1.08)
        c = lin(['#8f7148', '#7a5a3a', '#a08658', '#6d5a45', '#94805d'][r.integers(0, 5)]) * r.uniform(0.8, 1.15)
        K.append(np.stack([x, y, z], -1)[None]); Q.append(rad[None]); C.append(c[None])
    K, Q, C = np.concatenate(K), np.concatenate(Q), np.concatenate(C)
    return _nahtlos(K, Q, C)


def feine_bilder(ordner):
    import bpy
    from lib import szene, material, backen
    szene.leeren()

    def halm_material(name, laengs, rau, staerke):
        b = material._Bau(name)
        v = b.koord
        f = b.rausch(v, laengs, 2, 0.6)
        g = b.rausch(v, (9, 9, 9), 3, 0.6)
        c = b.dunkler((1.0, 1.0, 1.0), f * 0.55 + g * 0.35 + 0.55)
        return b.fertig(c, rau, f, 0.0012, staerke, 0, 0)
    oben = {'dach': 'y', 'flecht': 'x', 'ruten': 'x'}
    P, F, U, leicht_o, fein = [], [], [], 0, []
    y0 = 0.0
    for name, fn in (('dach', _dach), ('flecht', _flecht), ('ruten', _ruten)):
        hy = LAGE[name][1] / DICHTE
        if name == 'flecht':
            p, f, c = fn(hy)
        else:
            K, Q, C = fn(hy)
            s = 5 if name == 'dach' else 10
            p, f = roehren(K, Q, s)
            c = np.repeat(C, K.shape[1] * s, 0)
        p = p + np.array([0, y0, 0])
        mat = halm_material(name, {'dach': (330, 14, 330), 'flecht': (260, 260, 260), 'ruten': (26, 300, 300)}[name], 0.86, 0.7)
        ob = szene.netz('fein_' + name, p, f, material=mat)
        szene.merkmal(ob, 'tonung', c)
        fein.append(ob)
        print(name, len(f), 'Flächen', flush=True)
        yo, h = LAGE[name]
        P += [(0, y0, 0), (LANG, y0, 0), (LANG, y0 + hy, 0), (0, y0 + hy, 0)]
        F.append((leicht_o, leicht_o + 1, leicht_o + 2, leicht_o + 3)); leicht_o += 4
        U += [(0, 1 - (yo + h) / H), (1, 1 - (yo + h) / H), (1, 1 - yo / H), (0, 1 - yo / H)]
        y0 += hy + 1.0
    leicht = szene.netz('flach', P, F, uv=np.array(U), glatt=False)
    s = bpy.context.scene
    s.world = bpy.data.worlds.new('welt')
    s.world.light_settings.distance = 0.05
    s.render.bake.use_pass_direct = s.render.bake.use_pass_indirect = False
    ueber = 2
    bild = bpy.data.images.new('_b', B * ueber, H * ueber, float_buffer=True, alpha=False)
    bild.colorspace_settings.name = 'Non-Color'
    ms = backen._materialien(fein)
    aus = {}
    for was in ('treffer', 'farbe', 'rau'):
        z = backen._leuchten(ms, was)
        aus[was] = backen._lauf(leicht, fein, bild, 'EMIT', 2, 0.12, 0.3)
        z()
        print(was, backen.ZEITEN[-1], flush=True)
    aus['normal'] = backen._lauf(leicht, fein, bild, 'NORMAL', 2, 0.12, 0.3)
    print('normal', backen.ZEITEN[-1], flush=True)
    aus['ao'] = backen._lauf(leicht, fein, bild, 'AO', 20, 0.12, 0.3)
    print('ao', backen.ZEITEN[-1], flush=True)
    np.savez_compressed(f'{ordner}/fein.npz', **{k: v[::-1].astype(np.float16) for k, v in aus.items()})


def zusammen(ordner):
    F = np.zeros((H, B, 3)); N = np.zeros((H, B, 3)); N[..., 2] = 1
    O = np.ones((H, B, 3)); A = np.ones((H, B))
    d = np.load(f'{ordner}/fein.npz')
    tr = d['treffer'][..., 0].astype(np.float32)
    tr = (tr > 0.5).astype(np.float32)
    kl = lambda a: a.reshape(H, 2, B, 2, -1).mean((1, 3))  # noqa: E731
    g = kl(tr)[..., 0]
    gew = lambda a: kl(a.astype(np.float32) * tr[..., None]) / np.maximum(g[..., None], 1e-4)  # noqa: E731
    fa, no, ao, ra = gew(d['farbe']), gew(d['normal'] * 2 - 1), gew(d['ao'])[..., 0], gew(d['rau'])[..., 0]
    for n in ('dach', 'flecht', 'ruten'):
        y, h = LAGE[n]
        s = slice(y, y + h)
        t = ao[s] ** (0.8 if n == 'dach' else 0.9)
        f = fa[s] * {'dach': 4.0, 'flecht': 1.45, 'ruten': 2.2}[n]
        if n == 'dach':       # trockenes Schilf: weniger Grün, etwas ausgeblichen
            f = f * (1.04, 0.93, 0.98)
            f = f * 0.80 + f.mean(-1, keepdims=True) * 0.20
        if n == 'ruten':      # Ritzen zwischen den Ruten: dunkles Holz statt Schwarz
            f = f * g[s][..., None] + lin('#3a2c1e') * (1 - g[s][..., None])
        F[s] = f * (0.42 + 0.58 * t[..., None])
        N[s] = no[s] / np.maximum(np.linalg.norm(no[s], axis=-1, keepdims=True), 1e-6)
        O[s] = np.stack([0.35 + 0.65 * t, ra[s], np.zeros_like(t)], -1)
        A[s] = g[s]
        if n != 'dach':
            A[s] = 1
    # Lücken im Dach (Rand der Halme) mit den Nachbarfarben füllen, damit beim Verkleinern nichts Schwarzes durchscheint
    leer = A < 0.35
    _, (iy, ix) = ndimage.distance_transform_edt(leer, return_indices=True)
    F, N, O = F[iy, ix], N[iy, ix], O[iy, ix]
    # im Dach oberhalb der Fransen gibt es keine Löcher
    y, h = LAGE['dach']
    A[y:y + h - 70] = 1
    for n, fn in RECHNEN.items():
        y, h = LAGE[n]
        q = fn()
        s = slice(y, y + h)
        F[s], N[s], A[s] = q['farbe'], q['normal'], q['alpha']
        O[s] = np.stack([q['ao'], q['rau'], q['metall']], -1)
    # Spiel-Licht: dort wirkt alles heller und blasser (wie backen.hell/satt)
    gr = F @ np.array([0.2126, 0.7152, 0.0722])
    F = np.clip(gr[..., None] + (F - gr[..., None]) * 1.12, 0, 1) * 0.86
    # Glut nicht abdunkeln
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    Image.fromarray(np.dstack([b8(srgb(F)), b8(A)])).save(f'{ordner}/dorf-farbe.png')
    Image.fromarray(b8(N * 0.5 + 0.5)).save(f'{ordner}/dorf-normal.png')
    Image.fromarray(b8(O)).save(f'{ordner}/dorf-orm.png')
    Image.fromarray(b8(srgb(F))).save(f'{ordner}/dorf-schau.png')


if __name__ == '__main__':
    o = sys.argv[1]
    os.makedirs(o, exist_ok=True)
    if 'nur=rechnen' not in sys.argv:
        feine_bilder(o)
    zusammen(o)
    print('fertig', o)
