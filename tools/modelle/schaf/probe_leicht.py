"""Leichte Fassung mit ihren Bildern nah ansehen (auch in Bewegung).
Aufruf: python probe_leicht.py <arbeitsordner> [bewegung phase …]   ohne Bewegung: Beine und Kopf in Ruhe; „rumpf“: das Vlies"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from koerper import *
import bpy
import bewegungen as be
from lib import ausgabe, bild, bewegung as bw, material
aus, rest = sys.argv[1], sys.argv[2:]
szene.laden(aus + '/leicht.blend')
O = bpy.data.objects
for o in list(O):
    if o.type == 'MESH' and '_leicht' not in o.name:
        bpy.data.objects.remove(o)
mat = ausgabe.material_mit_bildern('schaf', {k: f'{aus}/schaf-{k}.png' for k in ('farbe', 'normal', 'orm')})
for o in O:
    if o.type == 'MESH':
        material.zuweisen(o, mat)
bild.buehne(boden=True, grund=(0.09, 0.14, 0.04))
if rest == ['rumpf']:
    bild.bogen(aus + '/leicht-rumpf.png', [dict(seite=75, hoehe=15, ziel=(0, -0.1, 0.32)), dict(seite=75, hoehe=15, ziel=(0, 0.12, 0.3)), dict(seite=60, hoehe=55, ziel=(0, -0.08, 0.36)), dict(seite=-70, hoehe=15, ziel=(0, -0.1, 0.32)), dict(seite=-110, hoehe=20, ziel=(0, 0.12, 0.3)), dict(seite=170, hoehe=20, ziel=(0, 0.1, 0.3))], 3, abstand=1.15, brennweite=80, groesse=(700, 600), strahlen=12)
elif not rest:
    bild.bogen(aus + '/leicht-nah.png', [dict(seite=60, ziel=(0.04, -0.13, 0.07)), dict(seite=60, ziel=(0.04, 0.15, 0.08)), dict(seite=130, ziel=(0.04, 0.15, 0.08)), dict(seite=20, ziel=(0.0, -0.36, 0.37)), dict(seite=80, ziel=(0.0, -0.33, 0.37)), dict(seite=50, hoehe=-25, ziel=(0.0, -0.3, 0.34))], 3, abstand=0.75, hoehe=8, brennweite=80, groesse=(700, 600), strahlen=16)
else:
    rig = bw.Rig(O['skelett'])
    name = rest[0]
    g = getattr(be, name)(rig)
    B = g.rechne()
    n = 0
    akt = g.backen()
    a = O['skelett']
    a.animation_data_create()
    a.animation_data.action = akt
    if akt.slots:
        a.animation_data.action_slot = akt.slots[0]
    s = bpy.context.scene
    pfade = []
    for ph in map(float, rest[1:]):
        s.frame_set(int(round(ph * g.dauer * 30)) + int(akt.frame_range[0]))
        p = f'{aus}/_p{n}.png'
        bild.foto(p, ziel=(0, -0.03, 0.22), abstand=1.75, seite=65, hoehe=10, groesse=(700, 560), strahlen=12)
        pfade.append(p)
        n += 1
    from PIL import Image
    im = [Image.open(p) for p in pfade]
    sp = min(3, n)
    b = Image.new('RGB', (700 * sp, 560 * -(-n // sp)))
    for i, q in enumerate(im):
        b.paste(q, (700 * (i % sp), 560 * (i // sp)))
    b.save(f'{aus}/leicht-{name}.png')
