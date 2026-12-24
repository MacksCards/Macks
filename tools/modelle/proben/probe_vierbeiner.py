"""Probe: Vierbeiner-Skelett und Schrittfolge eines Schafs an einem groben Rohling (kein fertiges Modell).
Zeigt Freiform-Körper, Tier-Knochen, Trittbahn (Huf steht fest) und die Messung. Aufruf: python … <Zielordner>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from lib import szene, material, formen as f, skulptur as sk, netz, backen, ausgabe, pruefer, skelett, bewegung as bw
aus = sys.argv[1]
szene.leeren()
m = dict(huefte=(0.17, 0.36), ruecken=(0.05, 0.38), brust=(-0.10, 0.37), hals=(-0.20, 0.39), kopf=(-0.30, 0.50), maul=(-0.40, 0.45), schwanz=(0.25, 0.37), schwanzspitze=(0.30, 0.26))
v = [(0.05, -0.13, 0.40), (0.065, -0.19, 0.28), (0.065, -0.13, 0.225), (0.065, -0.145, 0.125), (0.065, -0.14, 0.04), (0.065, -0.17, 0.005)]
h = [(0.06, 0.16, 0.34), (0.07, 0.09, 0.235), (0.065, 0.20, 0.15), (0.065, 0.185, 0.04), (0.065, 0.155, 0.005)]
arm = skelett.bauen(skelett.tier_knochen(m, v, h))
k = lambda q, r: f.vereinen(*[f.knochen(q[i], q[i + 1], r[i], r[i + 1]) for i in range(len(q) - 1)], weich=0.015)
rumpf = f.ellipsoid((0, 0.02, 0.345), (0.105, 0.24, 0.115)).plus(f.ellipsoid((0, -0.14, 0.34), (0.09, 0.10, 0.11)), 0.05).plus(k([(0, -0.18, 0.38), (0, -0.30, 0.49)], [0.07, 0.045]), 0.05)
rumpf = rumpf.plus(k([(0, -0.29, 0.50), (0, -0.40, 0.44)], [0.045, 0.026]), 0.03).plus(k([(0, 0.23, 0.37), (0, 0.29, 0.27)], [0.025, 0.016]), 0.02)
bv = k(v[1:], [0.05, 0.036, 0.019, 0.014, 0.017]).minus(f.halbraum((0, 0, 0), (0, 0, 1)), 0.002)
bh = k(h, [0.065, 0.045, 0.02, 0.014, 0.017]).minus(f.halbraum((0, 0, 0), (0, 0, 1)), 0.002)
form = f.vereinen(rumpf, bv.gespiegelt(), bh.gespiegelt(), weich=0.03)
fein = form.netz('fein', 0.003)
leicht = netz.verkleinern(szene.kopie(fein, 'leicht'), 3000)
netz.abwickeln(leicht, teile=16, einpacken=True)
skelett.gewichte_waerme(leicht, arm)
skelett.sohle_fest(leicht, arm, 0.018, 0.045, ('huf_vl', 'huf_vr', 'huf_hl', 'huf_hr'))
P, N = szene.punkte(fein), szene.normalen(fein)
wolle = sk.weich(P[:, 2], 0.22, 0.27) * sk.weich(P[:, 1], -0.30, -0.26)
sk.verschieben(fein, wolle * (0.012 + 0.012 * (0.5 - sk.grate(P, 45, 2))))
material.zuweisen(fein, material.vlies())
rig = bw.Rig(arm)
WEG = 0.42  # ruhiger Schritt: eine Schleife = alle vier Beine einmal
g = bw.Bewegung(rig, 'gehen', 1.2, WEG)
g.pose(0.0, {'huefte': (0.004, 0, -0.012)}, huefte=(0, 2, 2), brust=(0, -2, -2), hals=(4, 0, 0), kopf=(-3, 0, 0), schwanz=(0, 0, 4))
g.pose(0.25, {'huefte': (0, 0, -0.010)}, hals=(-2, 0, 0), kopf=(1, 0, 0))
g.pose(0.5, {'huefte': (-0.004, 0, -0.012)}, huefte=(0, -2, -2), brust=(0, 2, 2), hals=(4, 0, 0), kopf=(-3, 0, 0), schwanz=(0, 0, -4))
g.pose(0.75, {'huefte': (0, 0, -0.010)}, hals=(-2, 0, 0), kopf=(1, 0, 0))
# Fußfolge im Schritt: hinten links, vorn links, hinten rechts, vorn rechts
for bein, b, ob, un, pol in (('hl', 0.0, 'oberschenkel', 'unterschenkel', (0, -1, 0)), ('vl', 0.25, 'oberarm', 'unterarm', (0, 1, 0)), ('hr', 0.5, 'oberschenkel', 'unterschenkel', (0, -1, 0)), ('vr', 0.75, 'oberarm', 'unterarm', (0, 1, 0))):
    s = 1 if bein[1] == 'l' else -1
    q = np.array(h[-1] if bein[0] == 'h' else v[-1]) * [s, 1, 0]
    q[1] += 0.015
    w = {f'roehre_{bein}': {0.0: -14, 0.32: 0, 0.60: 18, 0.72: 46 if bein[0] == 'v' else 30, 0.88: 4}}
    g.fuss(f'{ob}_{bein}', f'{un}_{bein}', [f'roehre_{bein}', f'huf_{bein}'], bw.trittbahn(rig, [f'roehre_{bein}', f'huf_{bein}'], q, WEG, b, 0.64, 0.035, winkel=w), pol)
akt = [g.backen()]
print('Becken gesenkt', g.abgesenkt, 'Huf verfehlt', g.fehler, flush=True)
leicht.modifiers['skelett'].show_viewport = leicht.modifiers['skelett'].show_render = False
b = backen.backen([(leicht, [fein], 0.03)], aus, 'probe-schaf', groesse=512)
material.zuweisen(leicht, ausgabe.material_mit_bildern('probe-schaf', b))
leicht.modifiers['skelett'].show_viewport = leicht.modifiers['skelett'].show_render = True
p = os.path.join(aus, 'probe-schaf.glb')
ausgabe.glb(p, [leicht], arm, akt)
ausgabe.meta(p[:-4] + '.json', 'probe-schaf', [g], hoehe=0.45, grenze_dreiecke=4000)
pruefer.pruefe(p)
