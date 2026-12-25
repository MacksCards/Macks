"""Piratennest bauen: Oberflächenbild + leichte Modelle → eine Datei public/models/nest.glb.

  $BLENDER_PY tools/modelle/nest/bauen.py <arbeitsordner> [bilder] [nur=haupt,turm] [grob] [ziel=<datei.glb>]
bilder = Oberflächenbild neu rechnen (halbe Minute), nur= = nur diese Modelle (zum Ansehen), grob = wenige Strahlen für die Schatten
Danach verkleinert dorf/packen.mjs die Form und legt die Datei im Spiel ab.
"""
import os
import sys
import time
import numpy as np
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, '..'))
from dorf import netzbau  # noqa: E402
from nest import modelle, streifen  # noqa: E402


def bilder_packen(o):
    """WebP: Farbe mit Ausschnitt 1024 × 2048, Relief und Rauheit halb so groß."""
    Image.open(f'{o}/nest-farbe.png').save(f'{o}/farbe.webp', 'WEBP', quality=80, method=6, exact=True, alpha_quality=85)
    v = np.asarray(Image.open(f'{o}/nest-normal.png').convert('RGB'), np.float32) / 127.5 - 1
    v = v.reshape(1024, 2, 512, 2, 3).mean((1, 3))
    v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)
    Image.fromarray(np.uint8(np.clip((v + 1) * 127.5 + 0.5, 0, 255))).save(f'{o}/normal.webp', 'WEBP', quality=80, method=6)
    Image.open(f'{o}/nest-orm.png').convert('RGB').resize((512, 1024), Image.LANCZOS).save(f'{o}/orm.webp', 'WEBP', quality=78, method=6)
    return dict(farbe=f'{o}/farbe.webp', normal=f'{o}/normal.webp', orm=f'{o}/orm.webp')


def alterung(P, C, name):
    """unten Nässe, Erde und Algen (Steg, Pfähle: unter der Wasserlinie dunkel und grün)"""
    if name == 'steg':
        t = np.clip((-0.16 - P[:, 2]) / 0.22, 0, 1)[:, None]
        return C * (1 - t * np.array([0.62, 0.48, 0.66]))
    z = np.clip(1 - P[:, 2] / 0.20, 0, 1) ** 1.5
    c = C * (1 - 0.36 * z[:, None] * np.array([0.9, 1.0, 1.12]))
    t = np.clip((-0.05 - P[:, 2]) / 0.25, 0, 1)[:, None]
    return c * (1 - t * np.array([0.35, 0.22, 0.38]))


def main():
    o, a = sys.argv[1], sys.argv[2:]
    os.makedirs(o, exist_ok=True)
    if 'bilder' in a or not os.path.exists(f'{o}/nest-farbe.png'):
        streifen.zusammen(o)
    nur = next((x[4:].split(',') for x in a if x.startswith('nur=')), None)
    ziel = next((x[5:] for x in a if x.startswith('ziel=')), f'{o}/nest-roh.glb')
    teile = {}
    for name, fn in {**modelle.MODELLE, **modelle.TEILE}.items():
        if nur and name not in nur:
            continue
        t0 = time.time()
        P, N, U, C, F = fn().felder()
        assert np.isfinite(P).all() and np.isfinite(N).all(), name
        s = netzbau.verschatten(P, N, F, boden=-1.2 if name == 'steg' else 0.0, strahlen=20 if 'grob' in a else 64, weit=0.5)
        teile[name] = (P, N, U, alterung(P, np.clip(C, 0, 1.0), name) * (0.25 + 0.75 * s[:, None]), F)
        lo, hi = P.min(0), P.max(0)
        print(f'{name}: {len(F)} Dreiecke, {len(P)} Punkte, x {lo[0]:.2f}…{hi[0]:.2f}, y {lo[1]:.2f}…{hi[1]:.2f}, z {lo[2]:.2f}…{hi[2]:.2f}, {time.time() - t0:.0f} s', flush=True)
    netzbau.glb(ziel, teile, bilder_packen(o), name='nest', sparsam=True)
    print(ziel, os.path.getsize(ziel) // 1024, 'KB')


if __name__ == '__main__':
    main()
