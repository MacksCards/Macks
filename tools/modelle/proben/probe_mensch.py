"""Probe der ganzen Kette mit Skelett: Grundkörper mit einfachem Leinenkittel, Gewichte, Gehen und Stehen, GLB + Fern-Fassung.
Nur ein technisches Beispiel (kein fertiges Modell) – zeigt die Reihenfolge der Schritte.
Aufruf: python proben/probe_mensch.py <Zielordner>"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from lib import szene, material, bild, formen, mensch, skulptur as sk, netz, backen, ausgabe, pruefer, skelett, bewegung as bw
aus = sys.argv[1]
t0 = time.time()
def melde(*a): print(f'[{time.time() - t0:5.0f} s]', *a, flush=True)

# 1) Körper und Skelett
szene.leeren()
koerper, gel, hilf = mensch.laden(hilfen=['helper-tights'])
arm = skelett.bauen(skelett.mensch_knochen(gel))
skelett.gewichte_waerme(koerper, arm)
melde('Gewichte Körper')

# 2) Kittel: Ausschnitt der Hilfshaut (Rumpf und Oberarme), dazu ein Schoß aus Ringen; Falten rechnen lassen
th = hilf['helper-tights']
szene.unterteilen(th, 1)
P = szene.punkte(th)
rumpf = szene.teilnetz(th, (P[:, 2] > 0.50) & (P[:, 2] < 0.835) & (np.abs(P[:, 0]) < 0.215), 'kittel')
sk.verschieben(rumpf, np.full(len(rumpf.data.vertices), 0.010))
szene.unterteilen(rumpf, 1)
P = szene.punkte(rumpf)
weiter = sk.weich(P[:, 2], 0.66, 0.50) * (np.abs(P[:, 0]) < 0.17)
Q = P + np.c_[P[:, 0], P[:, 1] + 0.01, 0 * P[:, 0]] * (weiter * 0.55)[:, None]
Q[:, 2] -= weiter * 0.10
szene.setze_punkte(rumpf, Q)
fest = sk.weich(np.abs(Q[:, 2] - 0.625), 0.02, 0.008) * (np.abs(P[:, 0]) < 0.16)
rest = szene.kopie(koerper, 'puppe'); rest.modifiers.clear(); rest.parent = None
sk.stoff_fallen(rumpf, [rest], bilder=30, fest=fest * 0.9, schrumpf=-0.06, biegen=0.25)
szene.loeschen(rest)
melde('Stoff gefallen')
skelett.uebertragen(koerper, rumpf, arm, weit=0.03)

# 3) Feine Fassung mit Knitter, Saum und Materialien
fein_k = szene.kopie(koerper, 'koerper_fein'); fein_k.modifiers.clear(); fein_k.parent = None
augen = [mensch.laden(hilfen=['helper-l-eye', 'helper-r-eye'])]
szene.loeschen(augen[0][0])
fein_k = szene.verbinden([fein_k, *augen[0][2].values()])
szene.unterteilen(fein_k, 2)
P = szene.punkte(fein_k)
ge = sk.maske_kugel(P, (0, -0.10, 0.90), 0.05) + sk.maske_kugel(P * [-1, 1, 1], (0.27, -0.16, 0.59), 0.06) + sk.maske_kugel(P, (0.27, -0.16, 0.59), 0.06)
szene.merkmal(fein_k, 'roete', np.clip(ge, 0, 1))
material.zuweisen(fein_k, material.haut())
fein_r = szene.kopie(rumpf, 'kittel_fein'); fein_r.modifiers.clear(); fein_r.parent = None
szene.unterteilen(fein_r, 2)
P = szene.punkte(fein_r)
sk.verschieben(fein_r, sk.knitter(P, 18, 0.0016))
s = sk.saum(fein_r, 0.0032)
sk.dicke(fein_r, 0.0025)
fein_r = szene.verbinden([fein_r, s])
material.zuweisen(fein_r, material.leinen())
melde('fein:', len(fein_k.data.polygons), '+', len(fein_r.data.polygons), 'Flächen')

# 4) Leichte Fassung: verkleinern, Gewichte neu übertragen, abwickeln, backen
def wichtig(ob):
    P = szene.punkte(ob)
    links = P * np.where(P[:, :1] < 0, [[-1, 1, 1]], [[1, 1, 1]])
    gesicht = sk.maske_kugel(P, (0, -0.10, 0.905), (0.07, 0.07, 0.075), 0.6)
    return np.clip(0.6 * sk.weich(P[:, 2], 0.83, 0.88) + 0.6 * gesicht + 0.25 * sk.maske_kugel(links, (0.27, -0.14, 0.6), 0.08, 0.6), 0, 1)
zu = netz.voxel(szene.kopie(fein_k, 'geschlossen'), 0.0032)  # Mundhöhle und Augenlöcher schließen, nur die Außenhaut zählt
GRUPPEN = [(['kopf', 'hals'], 4), (['huefte', 'bauch', 'brust', 'wurzel'], 2)] + [([f'{k}_{s}' for k in q], n) for s in 'lr' for q, n in (
    (['schulter', 'oberarm', 'unterarm'], 1), (['hand', 'finger', 'daumen'], 2), (['oberschenkel', 'unterschenkel'], 1), (['fuss', 'zehen'], 3))]
teile = {}
for art, zk, zr in (('nah', 3600, 1500), ('fern', 800, 340)):
    a = szene.kopie(zu, f'koerper_{art}')
    netz.verdeckt_weg(a, [rumpf], rand=4)
    netz.verkleinern(a, zk, wichtig=wichtig(a))
    b = netz.verkleinern(szene.kopie(rumpf, f'kittel_{art}'), zr)
    for o, q in ((a, koerper), (b, rumpf)):
        W = skelett.lesen(q, arm)
        netz.abwickeln(o, netz.stuecke_knochen(o, skelett.uebertragen(q, o, arm, W, glatt=0), skelett.namen(arm), GRUPPEN) if o is a else None, 8, gewicht=1 + 1.2 * (szene.punkte(o)[szene.dreiecke(o)].mean(1)[:, 2] > 0.86) * (o is a))
        skelett.uebertragen(q, o, arm, W, glatt=0)
    belegt = netz.packen([a, b], bild=1024 if art == 'nah' else 256, rand=6 if art == 'nah' else 3)
    skelett.sohle_fest(a, arm)
    teile[art] = (a, b)
    melde(art, netz.anzahl_dreiecke(a), '+', netz.anzahl_dreiecke(b), 'Dreiecke, Bild belegt', round(belegt, 2))

# 5) Bewegungen
rig = bw.Rig(arm)
so = {s: bw.sohle_messen(teile['nah'][0], rig, s) for s in 'lr'}
WEG = 0.80
g = bw.Bewegung(rig, 'gehen', 1.07, WEG)
g.halbschritt(0.0, {'huefte': (0, 0, -0.012)}, huefte=(4, -5, 1), bauch=(1, 3, 0), brust=(2, 8, -1), hals=(-2, -3, 0), kopf=(-3, -3, 0),
              oberarm_l=(24, 0, 30), oberarm_r=(-20, 0, -30), unterarm_l=(42, 0, 0), unterarm_r=(16, 0, 0))
g.halbschritt(0.25, {'huefte': (0.012, 0, 0.0)}, huefte=(3, 0, -3), bauch=(1, 0, 2), brust=(2, 0, 1.5), hals=(-2, 0, 0), kopf=(-3, 0, 0),
              oberarm_l=(3, 0, 30), oberarm_r=(3, 0, -30), unterarm_l=(32, 0, 0), unterarm_r=(32, 0, 0))
for s, b in (('l', 0.0), ('r', 0.5)):
    g.fuss(f'oberschenkel_{s}', f'unterschenkel_{s}', [f'fuss_{s}', f'zehen_{s}'], bw.gehbahn(rig, s, WEG, so[s], beginn=b, spur=0.045))
st = bw.Bewegung(rig, 'stehen', 4.0)
arme = dict(oberarm=(4, 0, 30), unterarm=(34, 0, 0))
st.pose(0.0, {'huefte': (0.022, 0, -0.012)}, huefte=(2, 3, -4), bauch=(0, 0, 3), brust=(1, -2, 3), kopf=(2, 4, 0), beide=arme)
st.pose(0.3, {'huefte': (0.024, 0, -0.012)}, huefte=(2, 3, -4), bauch=(0, 0, 3), brust=(-1.5, -2, 3), kopf=(1, 8, 0), beide=dict(oberarm=(5, 0, 28), unterarm=(32, 0, 0)))
st.pose(0.65, {'huefte': (0.020, 0, -0.014)}, huefte=(2, 3, -3.5), bauch=(0, 0, 2.5), brust=(1, -2, 3), kopf=(3, -6, 0), beide=arme)
for s, dy in (('l', 0.02), ('r', -0.03)):
    st.fuss(f'oberschenkel_{s}', f'unterschenkel_{s}', [f'fuss_{s}', f'zehen_{s}'], bw.standbahn(rig, s, dx=-0.065, dy=dy))
akt = [g.backen(), st.backen()]
melde('Bewegungen; Becken gesenkt um', round(g.abgesenkt, 4), 'Fuß verfehlt um', round(g.fehler, 5), round(st.fehler, 5))
szene.speichern(os.path.join(aus, 'probe-mensch.blend'))

# 6) Backen und ausgeben
for art, gr in (('nah', 1024), ('fern', 256)):
    a, b = teile[art]
    for o in (a, b):
        o.modifiers['skelett'].show_viewport = o.modifiers['skelett'].show_render = False
    bi = backen.backen([(a, [fein_k], 0.012 if art == 'nah' else 0.03), (b, [fein_r], 0.012 if art == 'nah' else 0.03)], aus, f'probe-mensch-{art}', groesse=gr)
    m = ausgabe.material_mit_bildern(f'probe-{art}', bi, doppelseitig=True)
    for o in (a, b):
        material.zuweisen(o, m)
        o.modifiers['skelett'].show_viewport = o.modifiers['skelett'].show_render = True
    p = os.path.join(aus, 'probe-mensch' + ('' if art == 'nah' else '-fern') + '.glb')
    ausgabe.glb(p, [a, b], arm, akt if art == 'nah' else None)
    if art == 'nah':
        ausgabe.meta(p[:-4] + '.json', 'probe-mensch', [g, st])
    melde('geschrieben', p)
    pruefer.pruefe(p)
