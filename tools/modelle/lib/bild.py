"""Schnelle Kontrollbilder mit Cycles (wenige Strahlen, entrauscht)."""
import os
import bpy
import numpy as np
from mathutils import Vector


def buehne(hell=1.0, boden=True, grund=(0.20, 0.215, 0.23)):
    """Licht wie draußen am Vormittag: warme Sonne von links vorn, kühler Himmel, dezentes Gegenlicht."""
    s = bpy.context.scene
    w = bpy.data.worlds.new('welt')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.74, 0.92, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.55 * hell
    s.world = w

    def sonne(richtung, staerke, farbe, winkel):
        l = bpy.data.lights.new('sonne', 'SUN')
        l.energy, l.color, l.angle = staerke * hell, farbe, winkel
        o = bpy.data.objects.new('sonne', l)
        o.rotation_euler = Vector(richtung).to_track_quat('-Z', 'Y').to_euler()
        s.collection.objects.link(o)
    sonne((0.55, 0.75, -0.95), 3.4, (1.0, 0.91, 0.79), 0.04)
    sonne((-0.6, -0.9, -0.35), 1.1, (0.75, 0.86, 1.0), 0.3)
    if boden:
        me = bpy.data.meshes.new('boden')
        me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
        o = bpy.data.objects.new('boden', me)
        m = bpy.data.materials.new('boden')
        m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*grund, 1)
        m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
        me.materials.append(m)
        s.collection.objects.link(o)
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'


def _kamera():
    s = bpy.context.scene
    if not s.camera:
        k = bpy.data.objects.new('kamera', bpy.data.cameras.new('kamera'))
        s.collection.objects.link(k)
        s.camera = k
    return s.camera


def foto(pfad, ziel=(0, 0, 0.5), abstand=2.6, seite=0, hoehe=10, brennweite=70, groesse=(700, 900), strahlen=24, nur=None):
    """Ein Bild. seite: 0 = von vorn, 90 = seine linke Seite, 180 = hinten; hoehe: Blickwinkel von oben in Grad.
    nur: Liste von Objekten, die allein zu sehen sind."""
    s = bpy.context.scene
    k = _kamera()
    k.data.lens = brennweite
    k.data.clip_start = 0.01
    a, h = np.radians(seite), np.radians(hoehe)
    z = Vector(ziel)
    k.location = z + abstand * Vector((np.sin(a) * np.cos(h), -np.cos(a) * np.cos(h), np.sin(h)))
    k.rotation_euler = (z - k.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.resolution_x, s.render.resolution_y = groesse
    s.render.resolution_percentage = 100
    s.cycles.samples = strahlen
    s.cycles.use_adaptive_sampling = True
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 4
    s.render.image_settings.file_format = 'PNG'
    s.render.filepath = pfad
    alt = {}
    if nur is not None:
        for o in s.objects:
            if o.type == 'MESH' and o.name != 'boden':
                alt[o] = o.hide_render
                o.hide_render = o not in nur
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    for o, v in alt.items():
        o.hide_render = v
    return pfad


def bogen(pfad, ansichten=(0, 45, 90, 135, 180, 225, 270, 315), spalten=4, **kw):
    """Mehrere Ansichten in einem Bild. ansichten: Winkel oder Wörterbücher mit foto()-Angaben."""
    teile = []
    for i, a in enumerate(ansichten):
        q = dict(kw)
        q.update(a if isinstance(a, dict) else {'seite': a})
        teile.append(foto(f'{pfad}.{i}.png', **q))
    return zusammen(pfad, teile, spalten)


def zusammen(pfad, teile, spalten=4, weg=True):
    from PIL import Image
    B = [Image.open(t).convert('RGB') for t in teile]
    b, h = B[0].size
    z = (len(B) + spalten - 1) // spalten
    g = Image.new('RGB', (b * min(spalten, len(B)), h * z))
    for i, x in enumerate(B):
        g.paste(x, ((i % spalten) * b, (i // spalten) * h))
    g.save(pfad)
    if weg:
        for t in teile:
            os.remove(t)
    return pfad
