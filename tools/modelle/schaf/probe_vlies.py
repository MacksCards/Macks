"""Vlies (linke Hälfte) mit Kopf und Beinen ansehen. Aufruf: python probe_vlies.py <Zielordner> [dichte]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlies import *
import stoffe, haut
from lib import bild, material
aus = sys.argv[1]
szene.leeren()
bild.buehne(boden=True, grund=(0.09, 0.14, 0.04))
t = time.time()
haut.kopf(0.16)
haut.beine(0.18)
grund, st = bauen(0.6, float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
print('Vlies', time.time() - t, len(szene.punkte(st)), flush=True)
m = stoffe.wolle()
material.zuweisen(grund, m); material.zuweisen(st, m)
bild.bogen(aus + '/vlies.png', [dict(seite=90), dict(seite=35), dict(seite=125, hoehe=40), dict(seite=20, ziel=(0.03, -0.32, 0.42), abstand=0.95)], 2, ziel=(0, -0.05, 0.27), abstand=1.75, hoehe=10, groesse=(860, 700), strahlen=20)
bild.foto(aus + '/vlies-nah.png', ziel=(0.09, -0.02, 0.3), abstand=0.8, seite=75, hoehe=15, groesse=(1300, 900), strahlen=24)
print('fertig', time.time() - t)
