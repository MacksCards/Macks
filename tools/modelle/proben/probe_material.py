"""Probe: Mustertafel aller Materialien (Kugel mit Falten und Kante, dazu Tuchbahn), direkt in Cycles.
Aufruf: python proben/probe_material.py <Zielordner>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from lib import szene, material, bild, formen, skulptur as sk
aus = sys.argv[1]
wahl = sys.argv[2].split(',') if len(sys.argv) > 2 else list(material.ALLE)
szene.leeren()
f = formen.ellipsoid((0, 0, 0.1), 0.075).plus(formen.scheibe((0, 0, 0.03), 0.07, 0.022), 0.02)
f = f.minus(formen.quader((0.05, -0.06, 0.13), (0.03, 0.03, 0.03)), 0.006)
for i, n in enumerate(wahl):
    o = f.netz(n, 0.0012)
    P = szene.punkte(o); N = szene.normalen(o)
    h = sk.falten_zug(P, (-0.06, -0.05, 0.12), (0.03, -0.07, 0.07), 0.03, 0.004, 3) + 0.002 * sk.rauschen(P, 30, 3, i)
    if n == 'vlies':
        h = 0.012 * (sk.grate(P, 38, 2, 3) * -1 + 0.4) + 0.004 * sk.rauschen(P, 90, 2)
    sk.verschieben(o, h)
    szene.setze_punkte(o, szene.punkte(o) + [(i % 5) * 0.18, (i // 5) * 0.0, -(i // 5) * 0.2 + 0.2])
    m = material.ALLE[n]()
    # Muster an den ursprünglichen Ort binden ist unnötig: Versatz ändert nur den Ausschnitt
    material.zuweisen(o, m)
bild.buehne(boden=False)
bild.foto(os.path.join(aus, 'material.png'), ziel=(0.36, 0, 0.2), abstand=1.65, seite=-8, hoehe=12, brennweite=60, groesse=(1500, 720), strahlen=48)
