"""Gemeinsames Werkzeug für die beiden Figuren: Zwischenlager auf der Platte, sauberes Schneiden von Stoff, Haarsträhnen."""
import os
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from lib import szene, skulptur as sk, formen  # noqa: E402

LAGER = os.environ.get('FIGUREN_LAGER', os.path.join(os.environ.get('TMPDIR', '/tmp'), 'figuren-lager'))
_t0 = time.time()


def melde(*a):
    print(f'[{time.time() - _t0:5.0f} s]', *a, flush=True)


# --- Zwischenlager: jedes Kleidungsstück ist eine eigene Datei, so muss nicht immer alles neu gerechnet werden ---
def sichern(name, *obs, **zahlen):
    os.makedirs(LAGER, exist_ok=True)
    for o in obs:
        o['teil'] = o.name.split('.')[0]
    bpy.data.libraries.write(os.path.join(LAGER, name + '.blend'), set(obs), fake_user=True)
    if zahlen:
        np.savez(os.path.join(LAGER, name + '.npz'), **zahlen)
    melde('gesichert:', name, [f'{o.name} {len(o.data.polygons) if o.type == "MESH" else ""}' for o in obs])


KOERPER = ['koerper']      # welcher Körper gemeint ist, wenn ein Teil „koerper“ holt (Schwertkämpfer: 'koerper_s' mit geschlossener linker Faust)


def nimm_koerper(wer):
    KOERPER[0] = 'koerper_s' if wer == 'soldat' else 'koerper'


def holen(name):
    """Alle Teile einer Lager-Datei: Wörterbuch Name → Objekt."""
    name = KOERPER[0] if name == 'koerper' else name
    with bpy.data.libraries.load(os.path.join(LAGER, name + '.blend')) as (von, nach):
        nach.objects = list(von.objects)
    aus = {}
    for o in nach.objects:
        bpy.context.scene.collection.objects.link(o)
        aus[o.get('teil', o.name)] = o
    return aus


def zahlen(name):
    name = KOERPER[0] if name == 'koerper' else name
    return dict(np.load(os.path.join(LAGER, name + '.npz'), allow_pickle=True))


# --- Zuschneiden ---
def schneiden(ob, f, name=None):
    """Alles mit f < 0 abschneiden. f: ein Wert je Punkt. Die Schnittkante läuft genau auf f = 0 (glatte Kante)."""
    f = np.asarray(f, float).copy()
    P = szene.punkte(ob)
    f[np.abs(f) < 1e-7] = 1e-7
    # Punkte dicht an der Schnittlinie genau darauf schieben (keine Splitter)
    E = szene.kanten(ob)
    for a, b in ((E[:, 0], E[:, 1]), (E[:, 1], E[:, 0])):
        q = (f[a] * f[b] < 0) & (np.abs(f[a]) < 0.18 * np.abs(f[a] - f[b]))
        i, j = a[q], b[q]
        t = f[i] / (f[i] - f[j])
        P[i] = P[i] + (P[j] - P[i]) * t[:, None]
        f[i] = 1e-9
    neu, idx, fl = [], {}, []
    n = len(P)

    def kante(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in idx:
            t = f[a] / (f[a] - f[b])
            idx[k] = n + len(neu)
            neu.append(P[a] + (P[b] - P[a]) * t)
        return idx[k]
    for p in ob.data.polygons:
        v = list(p.vertices)
        w = f[v]
        if (w > 0).all():
            fl.append(v)
        elif (w > 0).any():
            aus = []
            for i, a in enumerate(v):
                b = v[(i + 1) % len(v)]
                if f[a] > 0:
                    aus.append(a)
                if f[a] * f[b] < 0 and f[a] != 1e-9 and f[b] != 1e-9:
                    aus.append(kante(a, b))
            if len(aus) >= 3:
                fl.append(aus)
    Q = np.vstack([P, neu]) if neu else P
    benutzt = np.unique(np.concatenate([np.array(x) for x in fl]))
    um = np.full(len(Q), -1)
    um[benutzt] = np.arange(len(benutzt))
    m = szene.netz(name or ob.name + '_schnitt', Q[benutzt], [um[x].tolist() for x in fl])
    _verschmelzen(m, 1e-5)
    return m


def _verschmelzen(ob, d):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=d)
    bm.to_mesh(ob.data)
    bm.free()


def rand_abstand(ob):
    """Abstand jedes Punkts zum nächsten offenen Rand (für Säume)."""
    from scipy.spatial import cKDTree
    L = sk.randschleifen(ob)
    if not L:
        return np.full(len(ob.data.vertices), 9.0)
    X = []
    for l in L:
        a, b = l[:-1], l[1:]
        for t in (0, 0.33, 0.66):
            X.append(a + (b - a) * t)
    return cKDTree(np.vstack(X)).query(szene.punkte(ob))[0]


def saumkante(d, breite=0.012, tiefe=0.0016, hoch=0.0010):
    """Umgenähter Saum als Höhe: Stoff liegt doppelt (etwas dicker), dann die Nahtrille."""
    return hoch * sk.weich(d, breite, breite * 0.8) - tiefe * np.exp(-((d - breite) / (breite * 0.18)) ** 2)


def anziehen(ziel, P):
    """Nächste Punkte und Normalen auf einer Oberfläche (N×3, N×3) und Abstand mit Vorzeichen."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    baum = BVHTree.FromPolygons(szene.punkte(ziel).tolist(), szene.dreiecke(ziel).tolist())
    O, N, d = np.zeros((len(P), 3)), np.zeros((len(P), 3)), np.zeros(len(P))
    for i, p in enumerate(P):
        o, n, _, _ = baum.find_nearest(Vector(p))
        O[i], N[i] = o, n
        d[i] = (Vector(p) - o).dot(n)
    return O, N, d


def strahl(ziel, von, richtung, weit=1.0):
    """Trefferabstand je Strahl (nan = daneben)."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    baum = BVHTree.FromPolygons(szene.punkte(ziel).tolist(), szene.dreiecke(ziel).tolist())
    aus = np.full(len(von), np.nan)
    for i, (p, r) in enumerate(zip(von, richtung)):
        t = baum.ray_cast(Vector(p), Vector(r), weit)
        if t[0] is not None:
            aus[i] = t[3]
    return aus


# --- Haare: viele einzelne Strähnen als dünne, spitz zulaufende Schläuche ---
def straehnen(wurzeln, richtungen, laengen, radius, zug=(0, 0, -1), biegung=0.5, glieder=7, ecken=4, unruhe=0.25, saat=0, flach=0.55, haut=None, abstand=0.001, wirbel=0.0, name='haare'):
    """Jede Strähne wächst in ihre Richtung und biegt sich nach „zug“. haut: Funktion(P) → (Fußpunkt, Normale, Abstand),
    damit Haare nicht in die Haut wachsen. Alles auf einmal gerechnet; Ergebnis ist ein Netz mit Merkmal 'faser'."""
    rng = np.random.default_rng(saat)
    n = len(wurzeln)
    W = np.asarray(wurzeln, float)
    D = np.asarray(richtungen, float)
    D = D / np.linalg.norm(D, axis=1)[:, None]
    zug = np.asarray(zug, float) * np.ones((n, 1))
    L = np.asarray(laengen, float) * np.ones(n)
    R = np.asarray(radius, float) * np.ones(n)
    S = [W]
    T = [D]
    h = L / glieder
    eigen = rng.normal(size=(n, 3)) * unruhe
    ph = rng.uniform(0, 6.28, n)
    for g in range(glieder):
        t = (g + 1) / glieder
        d = T[-1] + (zug * biegung + eigen * (0.6 + 0.4 * np.sin(ph + 5 * t)[:, None])) / glieder * 2
        if wirbel:
            s = np.cross(d, [0.3, 0.8, 0.5])
            d = d + wirbel * (np.sin(ph + 9 * t)[:, None] * s)
        d /= np.linalg.norm(d, axis=1)[:, None]
        p = S[-1] + d * h[:, None]
        if haut is not None:
            o, nn, ab = haut(p)
            tief = np.clip(abstand * (1 + 2 * t) - ab, 0, None)
            p = p + nn * tief[:, None]
        S.append(p)
        T.append((p - S[-2]) / np.maximum(np.linalg.norm(p - S[-2], axis=1), 1e-9)[:, None])
    return roehren(np.stack(S, 1), R, rng, ecken, flach, name, L), np.stack(S, 1)


def roehren(S, R, rng, ecken=4, flach=0.55, name='haare', L=None):
    """Aus Linien (n × Glieder × 3) dünne, spitz auslaufende Haare machen."""
    n, glieder = len(S), S.shape[1] - 1
    L = np.linalg.norm(np.diff(S, axis=1), axis=2).sum(1) if L is None else L
    T = np.gradient(S, axis=1)
    T /= np.maximum(np.linalg.norm(T, axis=2), 1e-9)[..., None]
    n0 = np.cross(T[:, 0], rng.normal(size=(n, 3)))
    n0 /= np.linalg.norm(n0, axis=1)[:, None]
    w = np.linspace(0, 2 * np.pi, ecken, endpoint=False)
    V = []
    for g in range(glieder + 1):
        n0 = n0 - T[:, g] * np.einsum('ij,ij->i', n0, T[:, g])[:, None]
        n0 /= np.maximum(np.linalg.norm(n0, axis=1), 1e-9)[:, None]
        b = np.cross(T[:, g], n0)
        t = g / glieder
        r = R * (0.75 + 0.6 * t - 1.27 * t ** 2.6)  # in der Mitte am dicksten, spitz am Ende
        V.append(S[:, g][:, None] + r[:, None, None] * (np.cos(w)[None, :, None] * n0[:, None] + flach * np.sin(w)[None, :, None] * b[:, None]))
    V = np.stack(V, 1)  # n × g × e × 3
    G = glieder + 1
    idx = np.arange(n * G * ecken).reshape(n, G, ecken)
    a, b = idx[:, :-1], idx[:, 1:]
    F = np.stack([a, np.roll(a, -1, 2), np.roll(b, -1, 2), b], -1).reshape(-1, 4)
    ob = szene.netz(name, V.reshape(-1, 3), F)
    # Faser-Koordinaten: quer = Nummer der Strähne, längs = Lage auf der Strähne
    q = np.zeros((n, G, ecken, 3))
    q[..., 0] = rng.uniform(0, 3, n)[:, None, None]
    q[..., 1] = rng.uniform(0, 3, n)[:, None, None] + np.arange(ecken) * 0.0012
    q[..., 2] = (np.linspace(0, 1, G)[None] * L[:, None])[..., None]
    szene.merkmal(ob, 'faser', q.reshape(-1, 3))
    ob['strähnen'] = n
    return ob


def auf_flaeche(ob, dichte, anzahl, saat=0):
    """Zufällige Punkte auf der Oberfläche, Häufigkeit nach „dichte“ (Wert je Punkt). → Punkte, Normalen, Dreieck"""
    rng = np.random.default_rng(saat)
    P, N, T = szene.punkte(ob), szene.normalen(ob), szene.dreiecke(ob)
    X = P[T]
    fl = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1)
    g = fl * np.maximum(dichte[T].mean(1), 0)
    i = rng.choice(len(T), anzahl, p=g / g.sum())
    u, v = rng.uniform(size=(2, anzahl))
    k = u + v > 1
    u[k], v[k] = 1 - u[k], 1 - v[k]
    B = np.stack([1 - u - v, u, v], 1)
    p = np.einsum('ij,ijk->ik', B, X[i])
    n = np.einsum('ij,ijk->ik', B, N[T[i]])
    return p, n / np.linalg.norm(n, axis=1)[:, None], i


def hautabfrage(ob):
    """Schnelle Abfrage „wie weit bin ich von der Haut weg“ über die nächsten Netzpunkte (für viele Haare)."""
    from scipy.spatial import cKDTree
    P, N = szene.punkte(ob), szene.normalen(ob)
    k = cKDTree(P)

    def f(Q):
        i = k.query(Q)[1]
        return P[i], N[i], np.einsum('ij,ij->i', Q - P[i], N[i])
    return f


__all__ = ['np', 'bpy', 'szene', 'sk', 'formen', 'melde', 'sichern', 'holen', 'zahlen', 'schneiden', 'rand_abstand', 'saumkante', 'anziehen', 'strahl', 'straehnen', 'roehren', 'auf_flaeche', 'hautabfrage', 'LAGER', 'nimm_koerper', 'ringnetz']


def ringnetz(ringe, deckel=(False, False), name='ringe'):
    """Leichtes Netz aus geschlossenen Ringen mit verschieden vielen Punkten (außen dichter, innen sparsam).
    Alle Ringe laufen gleich herum und beginnen an derselben Stelle."""
    Q, F, ab = [], [], []
    for r in ringe:
        ab.append(sum(len(q) for q in Q))
        Q.append(np.asarray(r, float))
    for a, b in zip(range(len(ringe) - 1), range(1, len(ringe))):
        n, m, i, j = len(ringe[a]), len(ringe[b]), 0, 0
        while i < n or j < m:      # Reißverschluss: immer dort weiter, wo der Ring zurückliegt
            u, v = ab[a] + i % n, ab[b] + j % m
            if j >= m or (i < n and (i + 0.5) / n <= (j + 0.5) / m):
                F.append([u, ab[a] + (i + 1) % n, v])
                i += 1
            else:
                F.append([u, ab[b] + (j + 1) % m, v])
                j += 1
    for d, r, s in ((deckel[0], 0, 1), (deckel[1], len(ringe) - 1, -1)):
        if d:
            k = sum(len(q) for q in Q)
            Q.append(Q[r].mean(0)[None])
            n = len(ringe[r])
            F += [[ab[r] + (j + 1) % n, ab[r] + j, k][::s] for j in range(n)]
    return formen.aussen_richten(szene.netz(name, np.concatenate(Q), F))


def raster(ob, spalten, zeilen, stellen, deckel=(False, False), name='raster', offen=False):
    """Leichtes Netz aus einem Ring-Netz: nur jede ausgesuchte Zeile (Ring) und Spalte behalten. Die Punkte liegen genau auf der
    feinen Form. spalten = Punkte je Ring im feinen Netz; deckel = unten/oben mit eigener Kante schließen (scharfer Rand)."""
    P = szene.punkte(ob)
    Z, S = list(zeilen), list(stellen)
    K = np.array([[P[z * spalten + s] for s in S] for z in Z])
    a, b = len(Z), len(S)
    Q, F = K.reshape(-1, 3).tolist(), []
    for i in range(a - 1):
        for j in range(b - 1 if offen else b):
            k = (j + 1) % b
            F.append([i * b + j, i * b + k, (i + 1) * b + k, (i + 1) * b + j])
    for e, i in ((0, 0), (1, a - 1)):
        if deckel[e]:
            n = len(Q)
            Q += K[i].tolist() + [K[i].mean(0).tolist()]
            F += [[n + j, n + (j + 1) % b, n + b][::1 if e else -1] for j in range(b)]
    return formen.aussen_richten(szene.netz(name, np.array(Q), F))
