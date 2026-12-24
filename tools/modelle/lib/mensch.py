"""Grundkörper des Menschen (quellen/mensch-basis.obj, CC0) laden und zerlegen."""
import os
import numpy as np
from . import szene

QUELLE = os.path.join(os.path.dirname(__file__), '..', 'quellen', 'mensch-basis.obj')


def lesen(pfad=QUELLE):
    """Rohdaten: Punkte, Bild-Koordinaten, je Gruppe die Flächen."""
    V, VT, gruppen, g = [], [], {}, None
    with open(pfad) as fh:
        for z in fh:
            if z.startswith('v '):
                V.append([float(x) for x in z.split()[1:4]])
            elif z.startswith('vt '):
                VT.append([float(x) for x in z.split()[1:3]])
            elif z.startswith('g '):
                g = z.split()[1]
                gruppen.setdefault(g, ([], []))
            elif z.startswith('f '):
                e = [k.split('/') for k in z.split()[1:]]
                gruppen[g][0].append([int(k[0]) - 1 for k in e])
                gruppen[g][1].append([int(k[1]) - 1 if len(k) > 1 and k[1] else 0 for k in e])
    return np.array(V), np.array(VT), gruppen


def laden(name='mensch', hilfen=(), pfad=QUELLE):
    """Körper (Höhe 1,0, Füße auf 0, Blick nach -Y) und Gelenkpunkte.
    hilfen: zusätzliche Gruppen als eigene Netze, z. B. 'helper-tights', 'helper-skirt', 'helper-hair', 'helper-l-eye'.
    Ergebnis: (körper, gelenke, {gruppe: netz}). gelenke: Name ohne „joint-“ → Punkt (numpy)."""
    V, VT, G = lesen(pfad)
    kv = np.unique(np.concatenate([np.ravel(f) for f in G['body'][0]]))
    lo, hi = V[kv].min(0), V[kv].max(0)
    m = 1.0 / (hi[1] - lo[1])
    W = np.stack([V[:, 0], -V[:, 2], V[:, 1] - lo[1]], 1) * m  # y oben → z oben, Blick +z → -y
    # Lage: Mitte zwischen den Knöcheln auf y = 0
    gel = {k[6:]: W[np.unique(np.ravel(f[0]))].mean(0) for k, f in G.items() if k.startswith('joint-')}
    W[:, 1] -= (gel['l-ankle'][1] + gel['r-ankle'][1]) / 2
    gel = {k[6:]: W[np.unique(np.ravel(f[0]))].mean(0) for k, f in G.items() if k.startswith('joint-')}
    ob = _netz(name, W, VT, G['body'])
    h = {k: _netz(k, W, VT, G[k]) for k in hilfen}
    return ob, gel, h


def _netz(name, W, VT, gr):
    F, T = gr
    nr = np.unique(np.concatenate([np.ravel(f) for f in F]))
    neu = np.full(len(W), -1)
    neu[nr] = np.arange(len(nr))
    ob = szene.netz(name, W[nr], [[neu[i] for i in f] for f in F])
    lage = ob.data.uv_layers.new(name='UV')
    uv = VT[np.concatenate([np.array(t) for t in T])]
    if len(uv) == len(ob.data.loops):
        lage.uv.foreach_set('vector', uv.astype(np.float32).ravel())
    return ob
