"""Schnelle Ansicht der Haut ohne Wolle (Kopf und Beine prüfen). Aufruf: python probe_haut.py <Zielordner> [kopf|beine|ganz]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from koerper import *
from lib import bild, material
aus, was = sys.argv[1], sys.argv[2:] or ['kopf', 'beine', 'ganz']
szene.leeren()
bild.buehne()
grau = material.schlicht('#b9ab98', 0.75)
dunkel = material.schlicht('#2a1a10', 0.15, name='auge')
t = time.time()
if 'kopf' in was:
    obs = [netz_cm(in_welt(kopf_form()), 'kopf', 0.12, True), ohr_netz('ohrl'), ohr_netz('ohrr', seite=-1)]
    for o in obs:
        material.zuweisen(o, grau)
    for s in (1, -1):
        a = netz_cm(in_welt(f.ellipsoid(AUGE * [s, 1, 1], AUGE_R)), 'auge', 0.12)
        material.zuweisen(a, dunkel)
        obs.append(a)
    print('Kopf', time.time() - t, flush=True)
    z = tuple(kopf_zu_welt((0, 12, -3)) * CM)
    bild.bogen(aus + '/haut-kopf.png', [dict(seite=0), dict(seite=35), dict(seite=90), dict(seite=62, hoehe=35), dict(seite=20, hoehe=-20), dict(seite=150)], 3, ziel=z, abstand=0.62, hoehe=6, brennweite=80, groesse=(620, 560), strahlen=16)
    for o in obs:
        o.hide_render = True
if 'beine' in was:
    obs = []
    for g, n in ((vorderbein, 'vorn'), (hinterbein, 'hinten')):
        h, u = g()
        for q, nn in ((h, n), (u, n + 'huf')):
            o = netz_cm(q.gespiegelt(), nn, 0.18, True)
            material.zuweisen(o, grau if q is h else material.schlicht('#4a4036', 0.5))
            obs.append(o)
    print('Beine', time.time() - t, flush=True)
    bild.bogen(aus + '/haut-beine.png', [dict(seite=90, ziel=(0, 0, 0.17), abstand=1.3), dict(seite=20, ziel=(0, -0.13, 0.12), abstand=0.9), dict(seite=60, ziel=(0.04, -0.14, 0.04), abstand=0.42), dict(seite=200, ziel=(0, 0.15, 0.12), abstand=0.9), dict(seite=100, ziel=(0.04, 0.17, 0.11), abstand=0.6), dict(seite=0, ziel=(0.04, -0.14, 0.03), abstand=0.36)], 3, hoehe=8, groesse=(620, 560), strahlen=16)
if 'ganz' in was:
    h = f.vereinen(rumpf_form(), vorderbein()[0].gespiegelt(), hinterbein()[0].gespiegelt(), weich=3.0)
    o = netz_cm(h, 'ganz', 0.35, True)
    material.zuweisen(o, grau)
    obs = [o, netz_cm(in_welt(kopf_form()), 'kopf', 0.25, True), ohr_netz('ohrl'), ohr_netz('ohrr', seite=-1)] + [netz_cm(g()[1].gespiegelt(), 'huf', 0.2, True) for g in (vorderbein, hinterbein)]
    for q in obs[1:]:
        material.zuweisen(q, grau)
    for q in bpy.context.scene.objects if False else []:
        pass
    bild.bogen(aus + '/haut-ganz.png', [90, 40, 0, 180, 140, dict(seite=90, hoehe=50)], 3, ziel=(0, -0.05, 0.27), abstand=2.1, hoehe=8, groesse=(620, 560), strahlen=16, nur=obs)
print('fertig', time.time() - t)
