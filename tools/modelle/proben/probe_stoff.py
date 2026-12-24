"""Probe der ganzen Kette ohne Skelett: ein Leinentuch fällt auf einen Holzklotz mit Stahlkugel, Ledergurt darum –
fein (Hunderttausende Flächen) → leicht → backen → GLB. Danach mit schau.mjs ansehen.
Aufruf: python proben/probe_stoff.py <Zielordner>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from lib import szene, material, bild, formen, skulptur as sk, netz, backen, ausgabe, pruefer
aus = sys.argv[1]
szene.leeren()
klotz = formen.quader((0, 0, 0.17), (0.13, 0.13, 0.17), 0.012).netz('klotz', 0.003)
P = szene.punkte(klotz)
sk.verschieben(klotz, 0.003 * sk.rauschen(P, (30, 30, 4), 3))
material.zuweisen(klotz, material.holz())
kugel = formen.ellipsoid((0, 0, 0.40), 0.085).netz('kugel', 0.0025)
material.zuweisen(kugel, material.stahl())
# Tuch: feines Gitter, fällt mit echter Stoffrechnung
n = 90
g = np.linspace(-0.36, 0.36, n)
X, Y = np.meshgrid(g, g, indexing='ij')
V = np.stack([X, Y, np.full_like(X, 0.52)], -1).reshape(-1, 3)
i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing='ij')
q = (i * n + j).ravel()
tuch = szene.netz('tuch', V, np.stack([q, q + n, q + n + 1, q + 1], 1))
weg = [netz.verkleinern(szene.kopie(o), 3000, entspannen=0) for o in (klotz, kugel)]  # grobe Doppel genügen als Hindernis
sk.stoff_fallen(tuch, weg, bilder=45, biegen=0.3, masse=0.3, eigen=True)
szene.loeschen(*weg)
bild_ordner = aus
tuch_grob = szene.kopie(tuch, 'tuch_grob')
szene.unterteilen(tuch, 2)
P = szene.punkte(tuch)
sk.verschieben(tuch, sk.knitter(P, 16, 0.0018))
s = sk.saum(tuch, 0.0035)
sk.dicke(tuch, 0.003)
tuch = szene.verbinden([tuch, s])
material.zuweisen(tuch, material.leinen(schmutz=0.3))
print('Tuch Flächen', len(tuch.data.polygons), 'Klotz', len(klotz.data.polygons), flush=True)
# leichte Fassung
def leicht(ob, ziel):
    l = szene.kopie(ob, ob.name + '_leicht')
    return netz.verkleinern(l, ziel, vorbild=ob)
# Dünner Stoff bleibt in der leichten Fassung EINE Lage (Material doppelseitig) – zwei Lagen würden sich durchstoßen
lt = netz.verkleinern(szene.kopie(tuch_grob, 'tuch_leicht'), 1500)
lk, lb = leicht(klotz, 260), leicht(kugel, 240)
for o, t in ((lt, 6), (lk, 8), (lb, 6)):
    netz.abwickeln(o, teile=t)
netz.packen([lt, lk, lb])
b = backen.backen([(lt, [tuch], 0.02), (lk, [klotz]), (lb, [kugel])], aus, 'stoffprobe')
print(b, flush=True)
m = ausgabe.material_mit_bildern('stoffprobe', b, doppelseitig=True)
for o in (lt, lk, lb):
    material.zuweisen(o, m)
# Besitzerfarbe: das Tuch darf im Spiel eingefärbt werden, Holz und Kugel nicht
for o, w in ((lt, 1), (lk, 0), (lb, 0)):
    ausgabe.besitzermaske(o, np.full(len(o.data.vertices), w))
bild.buehne()
bild.bogen(os.path.join(aus, 'stoffprobe-fein.png'), [20, 200], ziel=(0, 0, 0.25), abstand=1.8, groesse=(700, 700), nur=[tuch, klotz, kugel])
ausgabe.glb(os.path.join(aus, 'stoffprobe.glb'), [lt, lk, lb])
pruefer.pruefe(os.path.join(aus, 'stoffprobe.glb'))
