"""Skelett bauen und Gewichte vergeben (welcher Knochen bewegt welchen Punkt wie stark)."""
import bpy
import numpy as np
from . import szene


def bauen(knochen, name='skelett'):
    """knochen: Liste (name, eltern oder None, kopfpunkt, endpunkt). Reihenfolge: Eltern zuerst.
    Namen ohne Punkt und Leerzeichen, Seiten als _l / _r (links = +X)."""
    d = bpy.data.armatures.new(name)
    a = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(a)
    szene.auswaehlen(a)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, e, k, s in knochen:
        b = d.edit_bones.new(n)
        b.head, b.tail = tuple(k), tuple(s)
        if (b.tail - b.head).length < 1e-4:
            b.tail = b.head + type(b.head)((0, 0, 0.03))
        b.use_connect = False
        if e:
            b.parent = d.edit_bones[e]
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in a.pose.bones:
        b.rotation_mode = 'QUATERNION'
    return a


def mensch_knochen(g, finger=True):
    """26 Knochen aus den Gelenkpunkten von mensch.laden() (bis 32 bleibt Platz für Rock, Werkzeug, Kiefer)."""
    v = lambda *a: np.array(a, float)  # noqa: E731
    mitte = lambda p: v(0, p[1], p[2])  # noqa: E731
    K = [
        ('wurzel', None, v(0, 0, 0), v(0, 0, 0.1)),
        ('huefte', 'wurzel', mitte(g['pelvis']), mitte(g['spine-3'])),
        ('bauch', 'huefte', mitte(g['spine-3']), mitte(g['spine-2'])),
        ('brust', 'bauch', mitte(g['spine-2']), mitte(g['neck'])),
        ('hals', 'brust', mitte(g['neck']), mitte(g['head'])),
        ('kopf', 'hals', mitte(g['head']), mitte(g['head-2'])),
    ]
    for s in ('l', 'r'):
        p = lambda k: g[f'{s}-{k}']  # noqa: E731
        K += [
            (f'schulter_{s}', 'brust', p('clavicle'), p('shoulder')),
            (f'oberarm_{s}', f'schulter_{s}', p('shoulder'), p('elbow')),
            (f'unterarm_{s}', f'oberarm_{s}', p('elbow'), p('hand')),
            (f'hand_{s}', f'unterarm_{s}', p('hand'), p('finger-3-1')),
        ]
        if finger:
            K += [
                (f'finger_{s}', f'hand_{s}', (p('finger-2-1') + p('finger-3-1') + p('finger-4-1')) / 3, (p('finger-2-4') + p('finger-3-4') + p('finger-4-4')) / 3),
                (f'daumen_{s}', f'hand_{s}', p('finger-1-1'), p('finger-1-4')),
            ]
        zeh = p('toe-2-1') * [1, 1, 0] + [0, 0, 0.018]
        K += [
            (f'oberschenkel_{s}', 'huefte', p('upper-leg'), p('knee')),
            (f'unterschenkel_{s}', f'oberschenkel_{s}', p('knee'), p('ankle')),
            (f'fuss_{s}', f'unterschenkel_{s}', p('ankle'), zeh),
            (f'zehen_{s}', f'fuss_{s}', zeh, zeh + [0, -0.045, 0]),
        ]
    return K


# --- Gewichte als Feld (Punkte × Knochen) ---
def namen(skelett):
    return [b.name for b in skelett.data.bones]


def lesen(ob, skelett):
    n = namen(skelett)
    W = np.zeros((len(ob.data.vertices), len(n)))
    idx = {ob.vertex_groups[k].index: i for i, k in enumerate(n) if k in ob.vertex_groups}
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group in idx:
                W[v.index, idx[g.group]] = g.weight
    return W


def setzen(ob, skelett, W, hoechstens=4):
    """Gewichte schreiben: höchstens 4 je Punkt, Summe 1, winzige Anteile weg. Hängt das Netz ans Skelett."""
    W = np.array(W, float)
    if W.shape[1] > hoechstens:
        rang = np.argsort(-W, axis=1)[:, hoechstens:]
        np.put_along_axis(W, rang, 0, 1)
    W[W < 0.02 * W.max(1, keepdims=True)] = 0
    s = W.sum(1)
    if (s <= 0).any():
        raise ValueError(f'{ob.name}: {int((s <= 0).sum())} Punkte ohne Gewicht')
    W /= s[:, None]
    n = namen(skelett)
    ob.vertex_groups.clear()
    for i, k in enumerate(n):
        q = np.nonzero(W[:, i] > 0)[0]
        if len(q):
            g = ob.vertex_groups.new(name=k)
            for p in q:
                g.add([int(p)], float(W[p, i]), 'REPLACE')
    for m in list(ob.modifiers):
        if m.type == 'ARMATURE':
            ob.modifiers.remove(m)
    ob.modifiers.new('skelett', 'ARMATURE').object = skelett
    ob.parent = skelett
    return W


def gewichte_waerme(ob, skelett, ohne=('wurzel',)):
    """Gewichte wie Wärme vom Knochen durch den Körper verteilen (geschlossenes, sauberes Netz nötig, z. B. Grundkörper)."""
    for k in ohne:
        skelett.data.bones[k].use_deform = False
    szene.auswaehlen([ob, skelett], skelett)
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    W = lesen(ob, skelett)
    for k in ohne:
        skelett.data.bones[k].use_deform = True
    leer = W.sum(1) <= 0
    if leer.any():  # vergessene Punkte vom nächsten Nachbarn übernehmen
        from scipy.spatial import cKDTree
        P = szene.punkte(ob)
        if leer.all():
            print('Wärme-Gewichte fehlgeschlagen – Abstands-Gewichte benutzt')
            return setzen(ob, skelett, gewichte_abstand(P, skelett, ohne))
        W[leer] = W[np.nonzero(~leer)[0][cKDTree(P[~leer]).query(P[leer])[1]]]
    return setzen(ob, skelett, W)


def gewichte_abstand(P, skelett, ohne=('wurzel',), scharf=6.0, nur=None):
    """Einfache Gewichte nach dem Abstand zum Knochen (für Tiere, lose Teile, als Rückfall)."""
    B = skelett.data.bones
    D = np.full((len(P), len(B)), np.inf)
    for i, b in enumerate(B):
        if b.name in ohne or (nur and b.name not in nur):
            continue
        a, e = np.array(b.head_local), np.array(b.tail_local)
        t = np.clip((P - a) @ (e - a) / ((e - a) @ (e - a)), 0, 1)
        D[:, i] = np.linalg.norm(P - a - t[:, None] * (e - a), axis=1)
    d0 = D.min(1, keepdims=True)
    return (np.maximum(d0, 1e-4) / np.maximum(D, 1e-4)) ** scharf


def uebertragen(von, nach, skelett, W=None, glatt=2, weit=0.0):
    """Gewichte vom Körper auf Kleidung übernehmen: nächster Punkt der Oberfläche, danach etwas geglättet.
    weit > 0: über mehrere Nachbarn mitteln (Mäntel, Röcke)."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    W = lesen(von, skelett) if W is None else W
    P, T = szene.punkte(von), szene.dreiecke(von)
    baum = BVHTree.FromPolygons(P.tolist(), T.tolist())
    Q = szene.punkte(nach)
    aus = np.zeros((len(Q), W.shape[1]))
    for i, q in enumerate(Q):
        o, _, f, _ = baum.find_nearest(Vector(q))
        t = T[f]
        aus[i] = _bary(np.array(o), P[t]) @ W[t]
    if weit > 0:
        from scipy.spatial import cKDTree
        k = cKDTree(Q)
        d, j = k.query(Q, k=min(24, len(Q)), distance_upper_bound=weit)
        j = np.where(np.isfinite(d), j, 0)
        g = np.where(np.isfinite(d), 1 - d / weit, 0)
        aus = np.einsum('ij,ijk->ik', g, aus[j]) / np.maximum(g.sum(1), 1e-9)[:, None]
    return setzen(nach, skelett, glaetten(nach, aus, glatt))


def _bary(p, X):
    a, b, c = X
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    n = d00 * d11 - d01 * d01
    if abs(n) < 1e-18:
        return np.array([1.0, 0, 0])
    v, w = (d11 * d20 - d01 * d21) / n, (d00 * d21 - d01 * d20) / n
    return np.clip([1 - v - w, v, w], 0, 1)


def glaetten(ob, W, runden=3, staerke=0.5, maske=None):
    """Gewichte über die Oberfläche weich machen."""
    from .skulptur import _mittelmatrix
    A = _mittelmatrix(ob)
    m = staerke if maske is None else staerke * np.asarray(maske)[:, None]
    for _ in range(runden):
        W = W + m * (A @ W - W)
    return W


def starr(ob, skelett, knochen):
    """Ganzes Teil fest an einen Knochen (Hut, Schwert, Schnalle, Huf)."""
    W = np.zeros((len(ob.data.vertices), len(skelett.data.bones)))
    W[:, namen(skelett).index(knochen)] = 1
    return setzen(ob, skelett, W)


def umlegen(W, skelett, von, nach, anteil=1.0):
    """Gewicht von einem oder mehreren Knochen auf einen anderen verschieben (anteil: Zahl oder je Punkt)."""
    n = namen(skelett)
    for k in ([von] if isinstance(von, str) else von):
        q = W[:, n.index(k)] * anteil
        W[:, n.index(k)] -= q
        W[:, n.index(nach)] += q
    return W


def tier_knochen(m, v, h, extra=()):
    """Vierbeiner-Skelett. m = Mittellinie: Punkte (y, z) für 'huefte', 'ruecken', 'brust', 'hals', 'kopf', 'maul',
    'schwanz', 'schwanzspitze'. v / h = linkes Vorder-/Hinterbein von oben nach unten als Punkte (x, y, z):
      v: schulterblatt oben, Buggelenk, Ellenbogen, Vorderfußwurzel, Fessel, Hufspitze
      h: Hüftgelenk, Knie, Sprunggelenk, Fessel, Hufspitze
    Beine heißen _vl, _vr, _hl, _hr. extra: weitere Knochen (name, eltern, kopf, ende), z. B. Ohren, Kiefer."""
    p = lambda k: np.array([0.0, *m[k]])  # noqa: E731
    K = [
        ('wurzel', None, np.zeros(3), np.array([0, 0, 0.1])),
        ('huefte', 'wurzel', p('huefte'), p('ruecken')),
        ('ruecken', 'huefte', p('ruecken'), p('brust')),
        ('brust', 'ruecken', p('brust'), p('hals')),
        ('hals', 'brust', p('hals'), p('kopf')),
        ('kopf', 'hals', p('kopf'), p('maul')),
        ('schwanz', 'huefte', p('schwanz'), p('schwanzspitze')),
    ]
    for s, f in (('l', 1), ('r', -1)):
        V = [np.array(q, float) * [f, 1, 1] for q in v]
        H = [np.array(q, float) * [f, 1, 1] for q in h]
        for namen_, P, wurzel, e in ((('schulterblatt', 'oberarm', 'unterarm', 'roehre', 'huf'), V, 'brust', 'v'), (('oberschenkel', 'unterschenkel', 'roehre', 'huf'), H, 'huefte', 'h')):
            vor = wurzel
            for i, n in enumerate(namen_):
                K.append((f'{n}_{e}{s}', vor, P[i], P[i + 1]))
                vor = f'{n}_{e}{s}'
    return K + list(extra)


def sohle_fest(ob, arm, voll=0.022, frei=0.05, fuss=('fuss_l', 'fuss_r', 'zehen_l', 'zehen_r')):
    """Sohle fest an Fuß und Zehen binden: Unterhalb der Höhe „voll“ gehört ein Punkt nur noch zu den Fuß-Knochen,
    bis „frei“ geht es weich über. Sonst zieht der Unterschenkel die Ferse beim Abrollen mit (Fuß rutscht).
    Für Tiere: fuss=('huf_vl', 'huf_vr', 'huf_hl', 'huf_hr') und passende Höhen."""
    N, W, z = namen(arm), lesen(ob, arm), szene.punkte(ob)[:, 2]
    f = [N.index(n) for n in fuss]
    K = np.array([arm.data.bones[n].head_local for n in fuss])
    P = szene.punkte(ob)
    nur = np.zeros_like(W)
    nur[:, f] = W[:, f]
    leer = nur.sum(1) < 1e-4
    if leer.any():  # noch gar kein Fuß-Gewicht: nächster Fuß-Knochen
        naechst = np.argmin(np.linalg.norm(P[leer][:, None] - K[None], axis=2), 1)
        nur[np.nonzero(leer)[0], np.array(f)[naechst]] = 1
    nur /= nur.sum(1, keepdims=True)
    a = np.clip((frei - z) / (frei - voll), 0, 1)
    a = (a * a * (3 - 2 * a))[:, None]
    setzen(ob, arm, W * (1 - a) + nur * a)
    return ob
