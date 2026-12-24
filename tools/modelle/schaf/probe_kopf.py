"""Kopf, Beine und Vlies zusammen ansehen (feine Fassung). Aufruf: python probe_kopf.py <Zielordner> [mitvlies]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from haut import *
from lib import bild
aus = sys.argv[1]
szene.leeren()
bild.buehne(boden=True, grund=(0.09, 0.14, 0.04))
t = time.time()
kopf()
b = beine()
for k in b:
    for o in b[k]:
        spiegeln(o)
print('Haut', time.time() - t, flush=True)
if 'mitvlies' in sys.argv:
    import vlies
    m = stoffe.wolle()
    for o in vlies.bauen(0.55):
        material.zuweisen(o, m)
    print('Vlies', time.time() - t, flush=True)
    szene.speichern(aus + '/fein.blend')
z = tuple(kopf_zu_welt((0, 11, -3)) * CM)
bild.bogen(aus + '/kopf.png', [dict(seite=0), dict(seite=40), dict(seite=90), dict(seite=60, hoehe=35)], 2, ziel=z, abstand=0.62, hoehe=6, brennweite=80, groesse=(800, 700), strahlen=24)
bild.foto(aus + '/auge.png', ziel=tuple(kopf_zu_welt(AUGE) * CM), abstand=0.32, seite=70, hoehe=8, brennweite=85, groesse=(800, 700), strahlen=24)
bild.bogen(aus + '/beine.png', [dict(seite=70, ziel=(0.04, -0.13, 0.09)), dict(seite=120, ziel=(0.04, 0.17, 0.09))], 2, abstand=0.7, hoehe=8, brennweite=80, groesse=(800, 700), strahlen=24)
print('fertig', time.time() - t)
