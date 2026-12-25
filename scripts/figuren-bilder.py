"""Hilfe für figuren-spielfassung.mjs: verkleinert die Bilder einer Figur (Farbe, Relief, Rauheit).
Aufruf: python figuren-bilder.py auftrag.json   –   [{ein, aus, art: farbe|normal|orm, groesse, guete}, …]"""
import json
import sys
import numpy as np
from PIL import Image

for a in json.load(open(sys.argv[1])):
    b = Image.open(a['ein'])
    n = a['groesse']
    schritt = b.width // n
    if schritt > 1 and b.width == n * schritt and b.height == n * schritt:
        d = np.asarray(b).astype(np.float64) / 255
        if d.ndim == 2:
            d = np.repeat(d[..., None], 3, 2)
        if a['art'] == 'farbe':  # Mittelwert im echten Licht, nicht in den gespeicherten Zahlen (sonst werden Kanten zu dunkel)
            d[..., :3] = np.where(d[..., :3] <= 0.04045, d[..., :3] / 12.92, ((d[..., :3] + 0.055) / 1.055) ** 2.4)
        if a['art'] == 'normal':
            d = d[..., :3] * 2 - 1
        gewicht = None
        if d.shape[2] == 4:  # ausgeschnittene Stellen dürfen die Farbe der Nachbarn nicht verfälschen
            gewicht = np.maximum(d[..., 3:], 1e-3)
            d[..., :3] *= gewicht
        k = d.reshape(n, schritt, n, schritt, -1).mean((1, 3))
        if gewicht is not None:
            k[..., :3] /= gewicht.reshape(n, schritt, n, schritt, 1).mean((1, 3))
        if a['art'] == 'normal':
            k /= np.maximum(np.linalg.norm(k, axis=2, keepdims=True), 1e-6)
            k = k * 0.5 + 0.5
        if a['art'] == 'farbe':
            k[..., :3] = np.where(k[..., :3] <= 0.0031308, k[..., :3] * 12.92, 1.055 * np.maximum(k[..., :3], 0) ** (1 / 2.4) - 0.055)
        b = Image.fromarray(np.uint8(np.clip(k * 255 + 0.5, 0, 255)))
    elif b.width != n:
        b = b.resize((n, n), Image.LANCZOS)
    b.save(a['aus'], 'WEBP', quality=a['guete'], method=6, alpha_quality=90, exact=True)
