"""Rohform eines Tiers schnell ansehen: python sehen.py <tier> <ordner> [fein cm] [ganz|kopf|beine …]"""
import importlib
import sys
import time
from formbau import *
from lib import bild, material
t = importlib.import_module(sys.argv[1])
aus, fein = sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
was = sys.argv[4:] or ['ganz']
szene.leeren()
bild.buehne(boden=True, grund=(0.09, 0.14, 0.04))
z = time.time()
grau = material.schlicht('#9a8a78', 0.55)
haut, hufe = t.haut_form()
if 'kopf' in was and len(was) == 1:                    # nur die Umgebung des Kopfes rechnen
    q = t.K.in_welt(t.kopf_form(True))
    haut = haut.schnitt(f.quader((q.unten + q.oben) / 2 + [0, 6, 0], (q.oben - q.unten) / 2 + [2, 9, 2], 1.0), 0.1)
o = netz_cm(haut, 'haut', fein, True)
material.zuweisen(o, grau)
if 'kopf' not in was or len(was) > 1:
    material.zuweisen(netz_cm(hufe, 'hufe', min(fein, 0.5), True), material.schlicht('#4a4038', 0.5))
for s in (1, -1):
    R = t.ohr_punkte() * [s, 1, 1] * CM
    material.zuweisen(f.aussen_richten(f.ringe('ohr', R, geschlossen_oben=True, geschlossen_unten=True)), grau)
    e = netz_cm(t.K.in_welt(f.ellipsoid(t.AUGE * [s, 1, 1], t.AUGE_R)), 'auge', 0.15)
    material.zuweisen(e, material.schlicht('#1a100a', 0.1))
print(f'{time.time() - z:.0f} s, {len(szene.punkte(o))} Punkte', flush=True)
if 'ganz' in was:
    P = szene.punkte(o)
    m = (P.min(0) + P.max(0)) / 2
    g = np.ptp(P, axis=0).max()
    bild.bogen(aus + '/roh-ganz.png', [dict(seite=90, hoehe=3), dict(seite=45, hoehe=12), dict(seite=0, hoehe=5), dict(seite=180, hoehe=12), dict(seite=135, hoehe=15), dict(seite=60, hoehe=45)], 3, ziel=tuple(m), abstand=float(g) * 2.75, brennweite=70, groesse=(760, 660), strahlen=10)
if 'kopf' in was:
    z = tuple(t.K.welt((0, t.SCHAEDEL[-1][0] * 0.48, -8)) * CM)
    a = t.SCHAEDEL[-1][0] / 59 * 1.35
    bild.bogen(aus + '/roh-kopf.png', [dict(seite=90, hoehe=0), dict(seite=45), dict(seite=5), dict(seite=60, hoehe=40)], 2, ziel=z, abstand=a, hoehe=6, brennweite=80, groesse=(800, 760), strahlen=12)
if 'beine' in was:
    v, h = t.VORN[3] * CM, t.HINTEN[2] * CM
    a = float(t.VORN[2][2]) / 92 * 1.6
    bild.bogen(aus + '/roh-beine.png', [dict(seite=90, ziel=tuple(v)), dict(seite=25, ziel=tuple(v)), dict(seite=90, ziel=tuple(h)), dict(seite=150, ziel=tuple(h))], 4, abstand=a, hoehe=6, brennweite=70, groesse=(560, 900), strahlen=12)
