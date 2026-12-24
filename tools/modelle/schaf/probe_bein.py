"""Die leichten Beine neben den feinen Formen (schnell). Aufruf: python probe_bein.py <Zielordner>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leicht import *
from lib import bild, material
szene.leeren()
bild.buehne(boden=True, grund=(0.09, 0.14, 0.04))
for i, k in enumerate('vh'):
    o = bein_leicht(k)
    print(k, netz.anzahl_dreiecke(o))
    a, b = (vorderbein if k == 'v' else hinterbein)()
    n = netz_cm(a.plus(b, 0.05).schnitt(f.halbraum((0, 0, 38), (0, 0, 1), 100), 0), 'fein' + k, 0.25)
    for q, x in ((o, 0.0), (n, 0.13)):
        szene.setze_punkte(q, szene.punkte(q) + [x + (0.33 * i), -(0.17 if k == 'h' else -0.13), 0])
        material.zuweisen(q, material.schlicht('#b9a88e', 0.8))
bild.bogen(sys.argv[1] + '/bein.png', [dict(seite=0), dict(seite=60), dict(seite=130)], 3, ziel=(0.27, 0, 0.1), abstand=1.25, hoehe=10, brennweite=80, groesse=(760, 560), strahlen=16)
