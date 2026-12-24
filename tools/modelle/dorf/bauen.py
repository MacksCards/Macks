"""Dorf der Ilvari bauen: Oberflächenbild + leichte Modelle → eine Datei public/models/dorf.glb.

  $BLENDER_PY tools/modelle/dorf/bauen.py <arbeitsordner> [bilder] [rechnen] [nur=huette-a,boot] [grob] [ziel=<datei.glb>]
bilder  = Oberflächenbild ganz neu (feine Halme und Geflechte backen, etwa 7 Minuten), rechnen = nur die gerechneten Streifen neu
nur=    = nur diese Modelle (zum Ansehen), grob = wenige Strahlen für die Schatten
Danach verkleinert dorf/packen.mjs die Form (ohne Bildverlust) und legt die Datei im Spiel ab.
"""
import io
import os
import sys
import time
import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, '..'))
from PIL import Image  # noqa: E402
from dorf import modelle, netzbau, streifen  # noqa: E402


def bilder_packen(o):
    """WebP: Farbe mit Ausschnitt 1024 × 2048, Relief und Rauheit halb so groß."""
    f = Image.open(f'{o}/dorf-farbe.png')
    f.save(f'{o}/farbe.webp', 'WEBP', quality=84, method=6, exact=True, alpha_quality=85)
    n = Image.open(f'{o}/dorf-normal.png').convert('RGB')
    v = np.asarray(n, np.float32) / 127.5 - 1
    v = v.reshape(1024, 2, 512, 2, 3).mean((1, 3))
    v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)
    Image.fromarray(np.uint8(np.clip((v + 1) * 127.5 + 0.5, 0, 255))).save(f'{o}/normal.webp', 'WEBP', quality=88, method=6)
    Image.open(f'{o}/dorf-orm.png').convert('RGB').resize((512, 1024), Image.LANCZOS).save(f'{o}/orm.webp', 'WEBP', quality=80, method=6)
    return dict(farbe=f'{o}/farbe.webp', normal=f'{o}/normal.webp', orm=f'{o}/orm.webp')


def schmutz(P, C, N, boden_nah=0.22):
    """unten Erde und Nässe, oben auf Flächen etwas ausgeblichen."""
    z = np.clip(1 - P[:, 2] / boden_nah, 0, 1) ** 1.5
    c = C * (1 - 0.34 * z[:, None] * np.array([0.9, 1.0, 1.12]))
    return c


def main():
    o = sys.argv[1]
    a = sys.argv[2:]
    os.makedirs(o, exist_ok=True)
    if 'bilder' in a or not os.path.exists(f'{o}/fein.npz'):
        streifen.feine_bilder(o)
        streifen.zusammen(o)
    elif 'rechnen' in a:
        streifen.zusammen(o)
    nur = next((x[4:].split(',') for x in a if x.startswith('nur=')), None)
    ziel = next((x[5:] for x in a if x.startswith('ziel=')), f'{o}/dorf-roh.glb')
    teile = {}
    for name, fn in {**modelle.MODELLE, **modelle.TEILE}.items():
        if nur and name not in nur:
            continue
        t0 = time.time()
        P, N, U, C, F = fn().felder()
        s = netzbau.verschatten(P, N, F, strahlen=20 if 'grob' in a else 64, weit=0.5)
        C = schmutz(P, np.clip(C, 0, 1.0), N) * (0.25 + 0.75 * s[:, None])
        teile[name] = (P, N, U, C, F)
        m = P.max(0) - P.min(0)
        print(f'{name}: {len(F)} Dreiecke, {len(P)} Punkte, {m[0]:.2f} × {m[1]:.2f} × {m[2]:.2f} hoch, Mitte {(P.max(0) + P.min(0))[:2] / 2}, {time.time() - t0:.0f} s', flush=True)
    netzbau.glb(ziel, teile, bilder_packen(o))
    print(ziel, os.path.getsize(ziel) // 1024, 'KB')


if __name__ == '__main__':
    main()
