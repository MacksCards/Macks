"""Fertige Figur als GLB schreiben (ein Material, WebP-Bilder, ein Skelett, alle Bewegungen) und Meta-Datei dazu."""
import io
import json
import os
import struct
import bpy
import numpy as np
from . import szene

PROJEKT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ZIEL = os.path.join(PROJEKT, 'public', 'models', 'figuren')


def material_mit_bildern(name, bilder, doppelseitig=False):
    """Ein Material mit den gebackenen Bildern (Farbe, Normalen, ORM) für die leichte Fassung."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not doppelseitig
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')

    def bild(k, farbe):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(bilder[k], check_existing=False)
        n.image.name = f'{name}-{k}'
        n.image.colorspace_settings.name = 'sRGB' if farbe else 'Non-Color'
        n.image.pack()
        return n
    f, no, orm = bild('farbe', True), bild('normal', False), bild('orm', False)
    nt.links.new(f.outputs[0], p.inputs['Base Color'])
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(no.outputs[0], nm.inputs['Color'])
    nt.links.new(nm.outputs[0], p.inputs['Normal'])
    t = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(orm.outputs[0], t.inputs[0])
    nt.links.new(t.outputs[1], p.inputs['Roughness'])
    nt.links.new(t.outputs[2], p.inputs['Metallic'])
    # Verschattung: der GLB-Ausgeber sucht sie in einer Gruppe mit genau diesem Namen
    g = bpy.data.node_groups.get('glTF Material Output')
    if not g:
        g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    gn = nt.nodes.new('ShaderNodeGroup')
    gn.node_tree = g
    nt.links.new(t.outputs[0], gn.inputs['Occlusion'])
    return m


def besitzermaske(ob, werte):
    """Punktfarbe COLOR_0: 1 = bekommt im Spiel die Besitzerfarbe, 0 = bleibt. Stoff dort hell und neutral backen."""
    me = ob.data
    for a in list(me.color_attributes):
        me.color_attributes.remove(a)
    a = me.color_attributes.new('besitzer', 'BYTE_COLOR', 'POINT')
    w = np.repeat(np.clip(np.asarray(werte, np.float32), 0, 1)[:, None], 4, 1)
    w[:, 3] = 1
    a.data.foreach_set('color', w.ravel())
    me.color_attributes.active_color = a
    me.color_attributes.render_color_index = 0
    return a


def glb(pfad, obs, skelett=None, bewegungen=None, guete=dict(farbe=88, normal=90, orm=84), bildgroesse=None, extra=()):
    """Objekte (werden zu einem Netz verbunden) mit Skelett und Bewegungen schreiben.
    bewegungen: Liste von Blender-Aktionen; None/[] = ohne (z. B. für die Fern-Fassung, sie nutzt dieselben Knochen-Namen).
    extra: Liste (Objekt, Knochen) – bleibt ein eigener Netzknoten, fest an diesem Knochen (Axt, Last; im Spiel ein- und ausblendbar)."""
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    obs = obs if isinstance(obs, (list, tuple)) else [obs]
    ob = szene.verbinden(obs)
    farbe = bool(ob.data.color_attributes)
    for x, knochen in extra:
        _an_knochen(x, skelett, knochen)
    if skelett:
        for t in list(skelett.animation_data.nla_tracks) if skelett.animation_data else []:
            skelett.animation_data.nla_tracks.remove(t)
        if skelett.animation_data:
            skelett.animation_data.action = None
        for b in skelett.pose.bones:
            b.matrix_basis.identity()
        for a in bewegungen or []:
            if not skelett.animation_data:
                skelett.animation_data_create()
            t = skelett.animation_data.nla_tracks.new()
            t.name = a.name
            st = t.strips.new(a.name, 0, a)
            if hasattr(st, 'action_slot') and a.slots:
                st.action_slot = a.slots[0]
    szene.auswaehlen([o for o in (ob, skelett, *(x for x, _ in extra)) if o], ob)
    s = bpy.context.scene
    s.render.fps = 30
    kw = dict(filepath=pfad, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_image_format='WEBP', export_image_quality=100,
              export_normals=True, export_tangents=True, export_texcoords=True, export_materials='EXPORT', export_skins=bool(skelett), export_influence_nb=4, export_all_influences=False,
              export_animations=bool(bewegungen), export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=False,
              export_vertex_color='ACTIVE' if farbe else 'NONE', export_all_vertex_colors=False, export_attributes=False, export_extras=False, export_cameras=False, export_lights=False,
              export_morph=False, export_def_bones=False, export_rest_position_armature=True, export_negative_frame='SLIDE')
    bpy.ops.export_scene.gltf(**kw)
    nachbearbeiten(pfad, guete, bildgroesse)
    return pfad


def _an_knochen(ob, skelett, knochen):
    """Teil ohne Gewichte fest an einen Knochen hängen (Lage bleibt)."""
    from mathutils import Matrix
    ob.modifiers.clear()
    ob.vertex_groups.clear()
    b = skelett.data.bones[knochen]
    welt = b.matrix_local @ Matrix.Translation((0, b.length, 0))   # Blender hängt Kinder ans Knochen-Ende
    ob.parent, ob.parent_type, ob.parent_bone = skelett, 'BONE', knochen
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = welt.inverted()


def lies_glb(pfad):
    with open(pfad, 'rb') as f:
        d = f.read()
    n = struct.unpack('<I', d[12:16])[0]
    j = json.loads(d[20:20 + n])
    b = d[20 + n + 8:]
    return j, b


def schreibe_glb(pfad, j, stuecke):
    """stuecke: Bytes je bufferView (in Reihenfolge)."""
    aus = bytearray()
    for v, d in zip(j['bufferViews'], stuecke):
        while len(aus) % 4:
            aus.append(0)
        v['byteOffset'], v['byteLength'], v['buffer'] = len(aus), len(d), 0
        aus += d
    while len(aus) % 4:
        aus.append(0)
    j['buffers'] = [{'byteLength': len(aus)}]
    t = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode()
    t += b' ' * (-len(t) % 4)
    with open(pfad, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(t) + 8 + len(aus)))
        f.write(struct.pack('<I4s', len(t), b'JSON') + t)
        f.write(struct.pack('<I4s', len(aus), b'BIN\0') + aus)


RELIEF_SAUBER = False      # True: nach dem Verkleinern der Datei zeigt kein Bildpunkt des Reliefs nach innen (Blau immer über 0,5)


def relief_sauber(bild, guete, runden=40):
    """WebP verfälscht einzelne Bildpunkte. Wo das Relief dadurch nach innen kippt, wird es ringsum etwas flacher gemacht."""
    from PIL import Image
    from scipy.ndimage import maximum_filter
    V = np.asarray(bild).astype(np.float32) / 127.5 - 1
    for _ in range(runden):
        p = io.BytesIO()
        Image.fromarray(np.clip(np.round((V + 1) * 127.5), 0, 255).astype(np.uint8)).save(p, 'WEBP', quality=guete, method=6)
        schlecht = np.asarray(Image.open(p).convert('RGB'))[..., 2] < 129
        if not schlecht.any():
            break
        m = maximum_filter(schlecht, 3)
        V[m, :2] *= 0.75
        V[m, 2] = np.sqrt(np.maximum(1 - (V[m, :2] ** 2).sum(1), 0.01))
    return p.getvalue()


def nachbearbeiten(pfad, guete, bildgroesse=None):
    """Bilder mit passender Güte packen, unbewegte Spuren entfernen, Drehungen platzsparend speichern (int16)."""
    from PIL import Image
    j, b = lies_glb(pfad)
    st = [b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in j['bufferViews']]
    for im in j.get('images', []):
        art = next((k for k in ('normal', 'orm', 'farbe') if im.get('name', '').endswith(k)), 'farbe')
        x = Image.open(io.BytesIO(st[im['bufferView']])).convert('RGB')
        if bildgroesse and x.size[0] != bildgroesse:
            x = x.resize((bildgroesse, bildgroesse), Image.LANCZOS)
        p = io.BytesIO()
        x.save(p, 'WEBP', quality=guete[art], method=6)
        st[im['bufferView']] = relief_sauber(x, guete[art]) if art == 'normal' and RELIEF_SAUBER else p.getvalue()
        im['mimeType'] = 'image/webp'
    acc = j['accessors']
    knoten = j['nodes']
    for a in j.get('animations', []):
        behalten = []
        for c in a['channels']:
            s = a['samplers'][c['sampler']]
            ac = acc[s['output']]
            k = {'VEC3': 3, 'VEC4': 4}[ac['type']]
            if ac['componentType'] != 5126:
                behalten.append((c, s))
                continue
            w = np.frombuffer(st[ac['bufferView']], np.float32, ac['count'] * k, ac.get('byteOffset', 0)).reshape(-1, k)
            ziel, art = knoten[c['target']['node']], c['target']['path']
            ruhe = np.array(ziel.get(art, {'rotation': [0, 0, 0, 1], 'translation': [0, 0, 0], 'scale': [1, 1, 1]}[art]))
            fest = np.ptp(w, axis=0).max() < 1e-5
            if fest and (art != 'rotation' and np.abs(w[0] - ruhe).max() < 1e-4 or art == 'rotation' and 1 - abs(w[0] @ ruhe) < 1e-7):
                continue  # Knochen bleibt in Ruhelage: keine Spur nötig
            if art == 'rotation' and ac.get('sparse') is None:
                st[ac['bufferView']] = np.round(np.clip(w, -1, 1) * 32767).astype('<i2').tobytes()
                ac.update(componentType=5122, normalized=True)
                ac.pop('byteOffset', None)
                ac.pop('min', None)
                ac.pop('max', None)
            behalten.append((c, s))
        a['samplers'] = []
        a['channels'] = []
        for c, s in behalten:
            c['sampler'] = len(a['samplers'])
            a['samplers'].append(s)
            a['channels'].append(c)
    _aufraeumen(j, st)
    schreibe_glb(pfad, j, st)


def _aufraeumen(j, st):
    """Nicht mehr benutzte Datenstücke entfernen."""
    ben = set()
    for m in j.get('meshes', []):
        for p in m['primitives']:
            ben |= set(p['attributes'].values()) | ({p['indices']} if 'indices' in p else set())
    for s in j.get('skins', []):
        ben.add(s.get('inverseBindMatrices'))
    for a in j.get('animations', []):
        for s in a['samplers']:
            ben |= {s['input'], s['output']}
    ben.discard(None)
    neu = {o: i for i, o in enumerate(sorted(ben))}
    j['accessors'] = [j['accessors'][o] for o in sorted(ben)]
    for m in j.get('meshes', []):
        for p in m['primitives']:
            p['attributes'] = {k: neu[v] for k, v in p['attributes'].items()}
            if 'indices' in p:
                p['indices'] = neu[p['indices']]
    for s in j.get('skins', []):
        if 'inverseBindMatrices' in s:
            s['inverseBindMatrices'] = neu[s['inverseBindMatrices']]
    for a in j.get('animations', []):
        for s in a['samplers']:
            s['input'], s['output'] = neu[s['input']], neu[s['output']]
    bv = {a['bufferView'] for a in j['accessors'] if 'bufferView' in a} | {i['bufferView'] for i in j.get('images', [])}
    nb = {o: i for i, o in enumerate(sorted(bv))}
    for a in j['accessors']:
        if 'bufferView' in a:
            a['bufferView'] = nb[a['bufferView']]
    for i in j.get('images', []):
        i['bufferView'] = nb[i['bufferView']]
    j['bufferViews'] = [j['bufferViews'][o] for o in sorted(bv)]
    st[:] = [st[o] for o in sorted(bv)]


def meta(pfad, id_, bewegungen, hoehe=1.0, besitzerfarbe=False, **mehr):
    """Meta-Datei <id>.json neben dem GLB. bewegungen: Liste von Bewegung-Objekten (oder Wörterbüchern)."""
    b = [x if isinstance(x, dict) else dict(name=x.name, dauer=round(x.dauer, 4), weg=round(x.weg, 5), schleife=x.schleife, **x.extra) for x in bewegungen]
    d = dict(id=id_, datei=f'{id_}.glb', fern=f'{id_}-fern.glb', hoehe=hoehe, besitzerfarbe=besitzerfarbe, bewegungen=b, **mehr)
    with open(pfad, 'w') as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
        f.write('\n')
    return pfad
