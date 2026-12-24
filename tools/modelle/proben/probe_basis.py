"""Probe: Grundkörper laden, von den Hilfsgruppen trennen, Gelenke anzeigen, Bild rechnen.
Aufruf: python proben/probe_basis.py <Zielordner>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lib import szene, mensch, bild, formen
aus = sys.argv[1]
szene.leeren()
ob, gel, h = mensch.laden(hilfen=['helper-tights', 'helper-skirt', 'helper-hair', 'helper-l-eye', 'helper-r-eye'])
print('Punkte', len(ob.data.vertices), 'Höhe', szene.punkte(ob).min(0), szene.punkte(ob).max(0))
for k in ['pelvis', 'spine-4', 'spine-3', 'spine-2', 'spine-1', 'neck', 'head', 'head-2', 'jaw', 'l-clavicle', 'l-scapula', 'l-shoulder', 'l-elbow', 'l-hand', 'l-hand-2', 'l-hand-3', 'l-finger-3-1', 'l-finger-3-4', 'l-upper-leg', 'l-knee', 'l-ankle', 'l-foot-1', 'l-foot-2', 'l-toe-1-1', 'ground']:
    print(k, gel[k].round(3))
szene.unterteilen(ob, 1)
bild.buehne()
import bpy
grau = bpy.data.materials.new('ton'); grau.use_nodes = True
grau.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.55, 0.36, 0.27, 1)
ob.data.materials.append(grau)
teile = [ob, h['helper-l-eye'], h['helper-r-eye']]
bild.bogen(os.path.join(aus, 'basis.png'), [0, 90, 180, dict(ziel=(0, 0, 0.92), abstand=0.75, seite=30)], groesse=(480, 760), nur=teile)
bild.bogen(os.path.join(aus, 'basis-hilfen.png'), [0, 90, 0, 0], groesse=(480, 760), nur=[h['helper-tights'], h['helper-skirt'], h['helper-hair']])
