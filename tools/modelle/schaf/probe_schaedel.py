"""Nur der Kopf ohne Wolle, grob und schnell. Aufruf: python probe_schaedel.py <Zielordner> [fein in cm]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from haut import *
from lib import bild
aus = sys.argv[1]
szene.leeren()
bild.buehne(boden=False, grund=(0.09, 0.14, 0.04))
kopf(float(sys.argv[2]) if len(sys.argv) > 2 else 0.17)
z = tuple(kopf_zu_welt((0, 12, -3)) * CM)
bild.bogen(aus + '/schaedel.png', [dict(seite=0), dict(seite=25), dict(seite=60, hoehe=30), dict(seite=90)], 4, ziel=z, abstand=0.5, hoehe=8, brennweite=80, groesse=(560, 600), strahlen=16)
