"""Backen: Farbe, Falten und Glanz der feinen Fassung als Bilder auf die leichte Fassung übertragen.

Drei Bilder: Farbe, Normalen (Licht auf Falten) und ORM (Rot = Verschattung, Grün = Rauheit, Blau = Metall).
Jedes Paar (leicht, fein) wird für sich gebacken – so färbt der Ärmel nicht auf den Rumpf ab. Alle leichten Teile
teilen sich eine Abwicklung (vorher netz.packen auf alle zusammen).
"""
import os
import time
import bpy
import numpy as np
from . import szene


RAND_SAUBER = False  # True: keine hellen Säume an den Nähten (Schatten am Rand der Teile sauber mitteln)
ZEITEN = []  # (Teil, Art, Sekunden) jedes Backlaufs, zum Nachsehen


def _materialien(obs):
    return {s.material for o in obs for s in o.material_slots if s.material}


def _leuchten(mats, was):
    """Material vorübergehend so schalten, dass es den gesuchten Wert (Farbe, Rauheit, Metall, Treffer) ausstrahlt."""
    zurueck = []
    for m in mats:
        nt = m.node_tree
        p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        e = nt.nodes.new('ShaderNodeEmission')
        if was == 'treffer':
            e.inputs[0].default_value = (1, 1, 1, 1)
        else:
            q = p.inputs[{'farbe': 'Base Color', 'rau': 'Roughness', 'metall': 'Metallic'}[was]]
            if q.is_linked:
                nt.links.new(q.links[0].from_socket, e.inputs[0])
            else:
                v = q.default_value
                e.inputs[0].default_value = tuple(v) if was == 'farbe' else (v, v, v, 1)
        nt.links.new(e.outputs[0], out.inputs[0])
        zurueck.append((nt, p, out, e))

    def f():
        for nt, p, out, e in zurueck:
            nt.links.new(p.outputs[0], out.inputs[0])
            nt.nodes.remove(e)
    return f


def _ziel(leicht, bild):
    """Backziel: Hilfsmaterial mit dem Bild als aktivem Knoten."""
    m = bpy.data.materials.get('_backziel') or bpy.data.materials.new('_backziel')
    m.use_nodes = True
    n = m.node_tree.nodes.get('ziel') or m.node_tree.nodes.new('ShaderNodeTexImage')
    n.name = 'ziel'
    n.image = bild
    m.node_tree.nodes.active = n
    leicht.data.materials.clear()
    leicht.data.materials.append(m)


def _lauf(leicht, fein, bild, art, strahlen, kaefig, reichweite):
    t0 = time.time()
    s = bpy.context.scene
    _ziel(leicht, bild)
    szene.auswaehlen(list(fein) + [leicht], leicht)
    s.cycles.samples = strahlen
    s.cycles.use_denoising = False
    kw = dict(type=art, use_selected_to_active=True, margin=0, use_clear=True, target='IMAGE_TEXTURES')
    if isinstance(kaefig, bpy.types.Object):
        kw.update(use_cage=True, cage_object=kaefig.name, cage_extrusion=0)
    else:
        kw.update(use_cage=True, cage_extrusion=kaefig, max_ray_distance=reichweite)
    if art == 'NORMAL':
        kw.update(normal_space='TANGENT')
    bpy.ops.object.bake(**kw)
    a = np.empty(bild.size[0] * bild.size[1] * 4, np.float32)
    bild.pixels.foreach_get(a)
    ZEITEN.append((leicht.name, art, round(time.time() - t0, 1)))
    return a.reshape(bild.size[1], bild.size[0], 4)[:, :, :3].copy()


def backen(paare, ordner, name='figur', groesse=1024, ueber=2, kaefig=0.012, reichweite=0.0, strahlen_ao=12, ao_weite=0.22, ao_in_farbe=0.25, ao_hell=1.0, umgebung=(), protokoll=True, hell=0.80, satt=1.15, schatten_von=None):
    """paare: Liste (leicht, [feine Objekte]) oder (leicht, [fein], käfig) – käfig = Abstand der Suchhülle oder eigenes Objekt.
    ueber: doppelt so groß backen und verkleinern (glatte Kanten). umgebung: weitere Objekte, die nur Schatten werfen.
    ao_in_farbe: Anteil der Verschattung, der auch die Farbe abdunkelt (damit Falten in der Sonne Tiefe haben).
    hell/satt: Anpassung ans Spiel-Licht – dort wirkt alles heller und blasser als in Blender (gemessen an Leinen und Haut).
    schatten_von: je Paar die Objekte, die außer den eigenen feinen Teilen Schatten auf es werfen (ohne Angabe: alle). Wichtig, wenn
    mehrere Teile denselben Platz haben und nie zugleich zu sehen sind (Ladungen des Karrens) – sonst verdunkeln sie sich gegenseitig.
    Ergebnis: Wörterbuch mit den Dateien 'farbe', 'normal', 'orm' (PNG) – weiter mit ausgabe.material_mit_bildern()."""
    os.makedirs(ordner, exist_ok=True)
    s = bpy.context.scene
    if not s.world:
        s.world = bpy.data.worlds.new('welt')
    s.world.light_settings.distance = ao_weite
    s.render.bake.use_pass_direct = s.render.bake.use_pass_indirect = False
    g = groesse * ueber
    summe = {k: np.zeros((g, g, 3), np.float32) for k in ('farbe', 'normal', 'ao', 'rau', 'metall')}
    maske = np.zeros((g, g), bool)
    alle_fein = {o for p in paare for o in p[1]} | set(umgebung)
    leichte = [p[0] for p in paare]
    sicht = {o: o.hide_render for o in s.objects}
    for o in s.objects:
        o.hide_render = o not in alle_fein and o not in leichte
    alt = {o: [m.material for m in o.material_slots] for o in leichte}
    if s.objects and '_backen' in bpy.data.images:
        bpy.data.images.remove(bpy.data.images['_backen'])
    bild = bpy.data.images.new('_backen', g, g, float_buffer=True, alpha=False)
    bild.colorspace_settings.name = 'Non-Color'
    for nr, p in enumerate(paare):
        leicht, fein = p[0], list(p[1])
        kf = p[2] if len(p) > 2 else kaefig
        t0 = time.time()
        for o in alle_fein:  # beim Farbbacken nur die eigenen feinen Teile, beim Schatten alle
            o.hide_render = o not in fein
        ms = _materialien(fein)
        zur = _leuchten(ms, 'treffer')
        da = _lauf(leicht, fein, bild, 'EMIT', 1, kf, reichweite)[:, :, 0] > 0.5
        zur()
        for was in ('farbe', 'rau', 'metall'):
            zur = _leuchten(ms, was)
            summe[was][da] = _lauf(leicht, fein, bild, 'EMIT', 2, kf, reichweite)[da]
            zur()
        summe['normal'][da] = _lauf(leicht, fein, bild, 'NORMAL', 2, kf, reichweite)[da]
        for o in alle_fein:
            o.hide_render = schatten_von is not None and o not in fein and o not in schatten_von[nr]
        for o in leichte:
            o.hide_render = o is not leicht
        summe['ao'][da] = _lauf(leicht, fein, bild, 'AO', strahlen_ao, kf, reichweite)[da]
        for o in leichte:
            o.hide_render = False
        maske |= da
        if protokoll:
            print(f'gebacken {nr + 1}/{len(paare)} {leicht.name}: {da.mean() * 100:.0f} % des Bildes, {time.time() - t0:.0f} s', flush=True)
    for o, h in sicht.items():
        o.hide_render = h
    for o in leichte:
        o.data.materials.clear()
        for m in alt[o]:
            o.data.materials.append(m)
    bpy.data.images.remove(bild)
    return _fertig(summe, maske, ordner, name, groesse, ueber, ao_in_farbe, ao_hell, hell, satt)


def _fertig(S, maske, ordner, name, groesse, ueber, ao_in_farbe, ao_hell, hell, satt):
    from PIL import Image
    from scipy import ndimage

    def klein(a):
        m = maske.astype(np.float32)[:, :, None]
        k = lambda x: x.reshape(groesse, ueber, groesse, ueber, -1).mean((1, 3))  # noqa: E731
        mm = k(m)
        return k(a * m) / np.maximum(mm, 1e-6), mm[:, :, 0] > 0
    N = S['normal'] * 2 - 1
    if RAND_SAUBER:  # außerhalb der Teile mit den Randwerten weiterrechnen statt mit Weiß
        gew = ndimage.gaussian_filter(maske.astype(np.float32), 0.7)
        ao = ndimage.gaussian_filter(np.where(maske, S['ao'][:, :, 0], 0.0), 0.7) / np.maximum(gew, 1e-3)
        ao = np.where(maske, ao, 1.0)
    else:
        ao = ndimage.gaussian_filter(np.where(maske, S['ao'][:, :, 0], 1.0), 0.7)
    ao = np.clip(ao * ao_hell, 0, 1)[:, :, None]
    F = S['farbe'] * (1 - ao_in_farbe * (1 - ao))
    grau = F @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    nm = S['metall'][:, :, :1]  # Metall nicht abdunkeln: seine Farbe ist die Spiegelung
    F = np.clip(grau[:, :, None] + (F - grau[:, :, None]) * satt, 0, 1) * (hell + (1 - hell) * nm)
    farbe, da = klein(F)
    normal, _ = klein(N)
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-6)
    ao, _ = klein(ao)
    rau, _ = klein(S['rau'][:, :, :1])
    met, _ = klein(S['metall'][:, :, :1])
    orm = np.concatenate([ao, rau, met], 2)
    # Ränder nach außen verlängern, damit beim Verkleinern im Spiel keine Fugen aufblitzen
    abst, (iy, ix) = ndimage.distance_transform_edt(~da, return_indices=True)
    nah = abst < 24
    aus = {}
    srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, 1) ** (1 / 2.4) - 0.055)  # noqa: E731
    for k, a, leer in (('farbe', srgb(farbe), None), ('normal', normal * 0.5 + 0.5, (0.5, 0.5, 1.0)), ('orm', orm, None)):
        q = a[iy, ix]
        q[~nah] = a[da].mean(0) if leer is None else leer
        p = os.path.join(ordner, f'{name}-{k}.png')
        Image.fromarray((np.clip(q, 0, 1)[::-1] * 255 + 0.5).astype(np.uint8)).save(p)
        aus[k] = p
    aus['belegt'] = float(da.mean())
    return aus
