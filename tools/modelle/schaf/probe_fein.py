"""Die fertige feine Fassung (fein.blend) ansehen. Aufruf: python probe_fein.py <arbeitsordner> [ganz] [kopf]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from koerper import *
from lib import bild
aus = sys.argv[1]
szene.laden(aus + '/fein.blend')
bild.buehne(boden=True, grund=(0.09, 0.14, 0.04))
z = tuple(kopf_zu_welt((0, 9, -3)) * CM)
if 'ganz' in sys.argv or len(sys.argv) < 3:
    bild.bogen(aus + '/fein-ganz.png', [dict(seite=75), dict(seite=150, hoehe=40)], 2, ziel=(0, -0.05, 0.25), abstand=1.7, hoehe=10, groesse=(900, 750), strahlen=16)
if 'kopf' in sys.argv or len(sys.argv) < 3:
    bild.bogen(aus + '/fein-kopf.png', [dict(seite=20), dict(seite=75)], 2, ziel=z, abstand=0.75, hoehe=6, brennweite=80, groesse=(900, 750), strahlen=16)
if 'kehle' in sys.argv:
    bild.bogen(aus + '/fein-kehle.png', [dict(seite=-90, hoehe=0), dict(seite=-55, hoehe=-25)], 2, ziel=(0, -0.29, 0.33), abstand=0.6, brennweite=80, groesse=(800, 700), strahlen=16)
