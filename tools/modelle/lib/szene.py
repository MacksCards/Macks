"""Szene leeren, Netze anlegen, Punkte schnell lesen und schreiben (numpy)."""
import os
import bpy
import numpy as np

KERNE = int(os.environ.get('KERNE', '3'))  # wie viele Prozessorkerne Blender nutzen darf


def leeren():
    """Leere Szene, Cycles auf dem Prozessor, sparsam eingestellt."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.render.threads_mode = 'FIXED'
    s.render.threads = KERNE
    s.render.fps = 30
    return s


def netz(name, punkte, flaechen, uv=None, material=None, glatt=True):
    """Netz aus Punkten (N×3) und Flächen (M×3, M×4 oder Liste). uv: je Punkt (N×2)."""
    me = bpy.data.meshes.new(name)
    P = np.asarray(punkte, dtype=np.float32)
    if isinstance(flaechen, np.ndarray) and flaechen.ndim == 2:
        k = flaechen.shape[1]
        n = len(flaechen)
        ecken = flaechen.astype(np.int32).ravel()
        start = np.arange(n, dtype=np.int32) * k
        me.vertices.add(len(P))
        me.vertices.foreach_set('co', P.ravel())
        me.loops.add(len(ecken))
        me.loops.foreach_set('vertex_index', ecken)
        me.polygons.add(n)
        me.polygons.foreach_set('loop_start', start)
        me.update(calc_edges=True)
    else:
        me.from_pydata(P.tolist(), [], [list(map(int, f)) for f in flaechen])
    me.validate()
    if uv is not None:
        lage = me.uv_layers.new(name='UV')
        idx = ecken_punkte(me)
        lage.uv.foreach_set('vector', np.asarray(uv, np.float32)[idx].ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        me.materials.append(material)
    if glatt:
        me.shade_smooth()
    return ob


def ecken_punkte(me):
    """Punktnummer je Flächenecke."""
    a = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', a)
    return a


def punkte(ob, welt=False):
    """Alle Punkte als N×3."""
    me = ob.data
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', a)
    a = a.reshape(-1, 3).astype(np.float64)
    if welt:
        m = np.array(ob.matrix_world)
        a = a @ m[:3, :3].T + m[:3, 3]
    return a


def setze_punkte(ob, P):
    ob.data.vertices.foreach_set('co', np.asarray(P, np.float32).ravel())
    ob.data.update()


def normalen(ob):
    """Normalen je Punkt (N×3)."""
    me = ob.data
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertex_normals.foreach_get('vector', a)
    return a.reshape(-1, 3).astype(np.float64)


def dreiecke(ob):
    """Alle Flächen als Dreiecke (M×3 Punktnummern)."""
    me = ob.data
    me.calc_loop_triangles()
    a = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', a)
    return a.reshape(-1, 3)


def kanten(ob):
    me = ob.data
    a = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get('vertices', a)
    return a.reshape(-1, 2)


def auswaehlen(obs, aktiv=None):
    """Genau diese Objekte auswählen; aktiv = letztes (oder angegebenes)."""
    if not isinstance(obs, (list, tuple)):
        obs = [obs]
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in obs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = aktiv or obs[-1]


def kopie(ob, name=None):
    n = ob.copy()
    n.data = ob.data.copy()
    if name:
        n.name = name
        n.data.name = name
    bpy.context.scene.collection.objects.link(n)
    return n


def loeschen(*obs):
    for o in obs:
        bpy.data.objects.remove(o, do_unlink=True)


def verbinden(obs, name=None):
    """Mehrere Netze zu einem machen (Materialien, UV und Gewichte bleiben)."""
    obs = list(obs)
    if len(obs) > 1:
        auswaehlen(obs, obs[0])
        bpy.ops.object.join()
    if name:
        obs[0].name = name
        obs[0].data.name = name
    return obs[0]


def anwenden(ob, art, **werte):
    """Blender-Modifikator anlegen, einstellen und sofort fest einrechnen."""
    m = ob.modifiers.new(art, art)
    for k, v in werte.items():
        setattr(m, k, v)
    auswaehlen(ob)
    bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def unterteilen(ob, stufen=1, einfach=False):
    """Glatt unterteilen (einfach=True: nur teilen, Form bleibt)."""
    return anwenden(ob, 'SUBSURF', levels=stufen, render_levels=stufen, subdivision_type='SIMPLE' if einfach else 'CATMULL_CLARK')


def teilnetz(ob, punktmaske, name, ganz=True):
    """Nur die Flächen behalten, deren Punkte (alle bzw. mindestens einer) in der Maske liegen."""
    import bmesh
    n = kopie(ob, name)
    bm = bmesh.new()
    bm.from_mesh(n.data)
    bm.verts.ensure_lookup_table()
    m = np.asarray(punktmaske, bool)
    weg = [f for f in bm.faces if not (all if ganz else any)(m[v.index] for v in f.verts)]
    bmesh.ops.delete(bm, geom=weg, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(n.data)
    bm.free()
    return n


def merkmal(ob, name, werte):
    """Wert je Punkt am Netz speichern (für Materialien): N = Zahl, N×3 = Farbe (linear) oder Koordinaten.
    Namen, die die Materialien kennen: 'tonung', 'fleck', 'roete', 'faser' (siehe material.py)."""
    me = ob.data
    if name == 'faser':
        merkmal(ob, 'hat_faser', np.ones(len(werte)))
    if name == 'tonung':  # umgekehrt speichern: ein fehlendes Merkmal (0) heißt dann „unverändert“
        werte = 1 - np.asarray(werte)
    if name in me.attributes:
        me.attributes.remove(me.attributes[name])
    w = np.asarray(werte, np.float32)
    if w.ndim == 1:
        a = me.attributes.new(name, 'FLOAT', 'POINT')
        a.data.foreach_set('value', w)
    else:
        a = me.attributes.new(name, 'FLOAT_COLOR', 'POINT')
        f = np.ones((len(w), 4), np.float32)
        f[:, :w.shape[1]] = w
        a.data.foreach_set('color', f.ravel())
    return a


def gewichtsgruppe(ob, name, werte):
    """Blender-Punktgruppe aus einem Feld (N Werte 0..1) anlegen – z. B. als Maske für Modifikatoren."""
    if name in ob.vertex_groups:
        ob.vertex_groups.remove(ob.vertex_groups[name])
    g = ob.vertex_groups.new(name=name)
    w = np.clip(np.asarray(werte, float), 0, 1)
    stufen = np.round(w * 100).astype(int)
    for s in np.unique(stufen):
        if s > 0:
            g.add(np.nonzero(stufen == s)[0].tolist(), float(s) / 100, 'REPLACE')
    return g


def speichern(pfad):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=pfad, compress=True)


def laden(pfad):
    bpy.ops.wm.open_mainfile(filepath=pfad)
    return bpy.context.scene
