"""Gebäude der Siedler bauen: je Gebäude eine Datei nur mit der Form, dazu EINE gemeinsame Datei mit den Oberflächenbildern (bau-stoff).

  $BLENDER_PY tools/modelle/bauten/bauen.py <arbeitsordner> [bilder[=bruchstein,ziegel]] [nur=weberei,markt] [grob]
bilder = Oberflächenbild neu rechnen (nur diese Streifen), nur = nur diese Modelle, grob = wenige Strahlen für die Schatten (zum Ansehen)
Ergebnis: <ordner>/roh/<name>.glb und <ordner>/roh/bau-stoff.glb, dazu bau.json (Rauch, Fahne). Danach einbauen.mjs → public/models.
"""
import json
import os
import sys
import time
import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, '..'))
from bauten import oberflaechen, modelle, werkstaetten, plantagen, oeffentlich  # noqa: E402,F401  (jede Datei trägt ihre Gebäude in modelle.MODELLE ein)
from dorf import netzbau  # noqa: E402


def schmutz(P, C, N, boden_nah=0.20):
    """Unten Spritzwasser und Erde."""
    z = np.clip(1 - P[:, 2] / boden_nah, 0, 1) ** 1.6 * (P[:, 2] > -0.02) * (np.abs(N[:, 2]) < 0.7)
    return C * (1 - 0.30 * z[:, None] * np.array([0.85, 1.0, 1.2]))


def main():
    o, a = sys.argv[1], sys.argv[2:]
    os.makedirs(f'{o}/roh', exist_ok=True)
    b = next((x for x in a if x.startswith('bilder')), None)
    if b or not os.path.exists(f'{o}/bau-farbe.png'):
        oberflaechen.bild(o, b[7:].split(',') if b and '=' in b else None)
    bilder = oberflaechen.webp(o) if b or not os.path.exists(f'{o}/farbe.webp') else {k: f'{o}/{k}.webp' for k in ('farbe', 'normal', 'orm')}
    e = np.zeros((3, 3)); e[1, 0] = e[2, 1] = 0.001
    netzbau.glb(f'{o}/roh/bau-stoff.glb', {'stoff': (e, np.tile([0, 0, 1.0], (3, 1)), np.zeros((3, 2)), np.ones((3, 3)), np.array([[0, 1, 2]]))}, bilder, 'bau', deckend=True)
    nur = next((x[4:].split(',') for x in a if x.startswith('nur=')), None)
    info = json.load(open(f'{o}/bau.json')) if os.path.exists(f'{o}/bau.json') else {}
    for name, fn in modelle.MODELLE.items():
        if nur and name not in nur:
            continue
        t0 = time.time()
        w = fn()
        P, N, U, C, F = w.felder()
        # nichts ragt aus dem Baugrundstück (Nachbarhäuser, Wege): notfalls gleichmäßig etwas kleiner
        k = min(1.0, (modelle.FELDER.get(name, 2) / 2 - 0.015) / np.abs(P[:, :2]).max())
        P = P * k
        s = netzbau.verschatten(P, N, F, strahlen=20 if 'grob' in a else 72, weit=0.45, staerke=0.85)
        glut = C.max(1) > 3          # Glut (Farbe + 4 angegeben) leuchtet selbst: kein Schatten, kein Schmutz
        C = np.where(glut[:, None], C - 4, schmutz(P, np.clip(C, 0, 1.0), N) * (0.32 + 0.68 * s[:, None]))
        netzbau.glb(f'{o}/roh/{name}.glb', {name: (P, N, U, C, F)}, None, 'bau', deckend=True)
        um = lambda p: [round(float(v * k), 3) for v in (p[0], p[2], -p[1])]  # noqa: E731,B023
        info[name] = dict(dreiecke=len(F), felder=modelle.FELDER.get(name, 2), **({'rauch': [um(p) for p in w.rauch]} if w.rauch else {}), **({'fahne': um(w.fahne)} if w.fahne is not None else {}))
        lo, hi = P.min(0), P.max(0)
        print(f'{name}: {len(F)} Dreiecke, {len(P)} Punkte, x {lo[0]:.2f}…{hi[0]:.2f}  y {lo[1]:.2f}…{hi[1]:.2f}  hoch {hi[2]:.2f}, {time.time() - t0:.0f} s', flush=True)
    json.dump(info, open(f'{o}/bau.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
