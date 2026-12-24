"""Vom feinen Netz zur leichten Spielfassung: neu vernetzen, verkleinern, abwickeln (UV)."""
import heapq
import bpy
import numpy as np
from . import szene


def voxel(ob, groesse=0.004):
    """Alles zu einer geschlossenen Haut verschmelzen (überlappende Teile werden eins)."""
    ob.data.remesh_voxel_size = groesse
    ob.data.remesh_voxel_adaptivity = 0
    szene.auswaehlen(ob)
    bpy.ops.object.voxel_remesh()
    ob.data.shade_smooth()
    return ob


def vierecke(ob, anzahl=8000, spiegeln=False):
    """Gleichmäßiges Vierecksnetz, das der Form folgt (gute Grundlage zum Verkleinern und Bewegen)."""
    szene.auswaehlen(ob)
    ob.data.use_mirror_x = spiegeln
    bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=spiegeln, target_faces=anzahl, use_preserve_sharp=False, use_preserve_boundary=True, smooth_normals=True)
    ob.data.shade_smooth()
    return ob


def anzahl_dreiecke(ob):
    return len(szene.dreiecke(ob))


def verkleinern(ob, ziel, wichtig=None, spiegeln=False, entspannen=2, vorbild=None, staerke=1.5):
    """Auf „ziel“ Dreiecke verringern. Flache Stellen verlieren zuerst Punkte, Rundungen und Kanten behalten sie.
    wichtig: Wert 0..1 je Punkt – dort bleibt das Netz dichter (Gesicht, Hände, Gelenke); staerke 1,5 = bei wichtig 1
    etwa 2,5-mal so fein. Trick: wichtige Stellen werden vorübergehend aufgeblasen, dann verkleinert, dann zurückgelegt.
    entspannen: danach Punkte auf der Oberfläche gleichmäßiger verteilen (vorbild = feines Netz zum Anschmiegen)."""
    vb = vorbild or szene.kopie(ob, 'vorbild')
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    szene.anwenden(ob, 'TRIANGULATE', min_vertices=4)
    if wichtig is not None:
        wichtig = np.clip(np.asarray(wichtig, float), 0, 1)
    n = anzahl_dreiecke(ob)
    if n > 160000 and ziel < 20000:  # sehr feine Netze erst grob vorverkleinern (Tempo)
        from scipy.spatial import cKDTree
        P0 = szene.punkte(ob)
        szene.anwenden(ob, 'DECIMATE', ratio=80000 / n)
        if wichtig is not None:
            wichtig = wichtig[cKDTree(P0).query(szene.punkte(ob))[1]]
    gross = None
    if wichtig is not None and np.ptp(wichtig) > 1e-3:
        P, T = szene.punkte(ob), szene.dreiecke(ob)
        gross = (_aufblasen(ob, P, 1 + staerke * wichtig), T, P)
        szene.setze_punkte(ob, gross[0])
    for _ in range(3):
        n = anzahl_dreiecke(ob)
        if n <= ziel:
            break
        szene.anwenden(ob, 'DECIMATE', ratio=ziel / n * 0.9995, use_symmetry=spiegeln, symmetry_axis='X', use_collapse_triangulate=True)
    if gross:
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        from .skelett import _bary
        G, T, P = gross
        baum = BVHTree.FromPolygons(G.tolist(), T.tolist())
        Q = szene.punkte(ob)
        for i, q in enumerate(Q):
            o, _, f, _ = baum.find_nearest(Vector(q))
            Q[i] = _bary(np.array(o), G[T[f]]) @ P[T[f]]
        szene.setze_punkte(ob, Q)
    if entspannen:
        punkte_verteilen(ob, vb, entspannen)
    if vorbild is None:
        szene.loeschen(vb)
    ob.data.shade_smooth()
    return ob


def _aufblasen(ob, P, s):
    """Netz so verformen, dass jede Stelle örtlich um den Faktor s vergrößert ist (kleinste Fehlerquadrate)."""
    from scipy.sparse import coo_matrix, identity
    from scipy.sparse.linalg import splu
    E = szene.kanten(ob)
    n = len(P)
    a, b = E[:, 0], E[:, 1]
    A = coo_matrix((np.ones(2 * len(E)), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr()
    L = coo_matrix((np.asarray(A.sum(1)).ravel(), (range(n), range(n))), (n, n)) - A
    d = (P[a] - P[b]) * ((s[a] + s[b]) / 2)[:, None]
    B = np.zeros((n, 3))
    np.add.at(B, a, d)
    np.add.at(B, b, -d)
    e = 1e-7  # hält lose Einzelteile an ihrem Ort
    return splu((L + e * identity(n)).tocsc()).solve(B + e * P * s.mean())


def verdeckt_weg(ob, kleidung, tiefe=0.05, rand=2, behalten=None):
    """Flächen löschen, die ganz unter Kleidung liegen (spart Dreiecke, nichts sticht beim Bewegen durch).
    tiefe = so weit darf der Stoff entfernt sein; rand = so viele Reihen unter dem Saum bleiben stehen;
    behalten(P) → Punkte, die auf jeden Fall bleiben (z. B. die Achsel, die beim Armheben sichtbar wird)."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    B = [BVHTree.FromPolygons(szene.punkte(k).tolist(), szene.dreiecke(k).tolist()) for k in kleidung]
    P, N = szene.punkte(ob), szene.normalen(ob)
    zu = np.array([any(b.ray_cast(Vector(p + n * 1e-4), Vector(n), tiefe)[0] is not None or (b.find_nearest(Vector(p))[3] or 9) < 0.006 for b in B) for p, n in zip(P, N)])
    if behalten is not None:
        zu &= ~behalten(P)
    E = szene.kanten(ob)
    for _ in range(rand):
        offen = ~zu
        k = offen[E[:, 0]] | offen[E[:, 1]]
        zu[np.unique(E[k])] = False
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(zu[v.index] for v in f.verts)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def punkte_verteilen(ob, vorbild, runden=2, staerke=0.35):
    """Punkte entlang der Oberfläche zur Mitte ihrer Nachbarn schieben und wieder an das feine Netz anlegen.
    Offene Ränder bleiben stehen; stark gekrümmte Stellen bewegen sich kaum."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from .skulptur import _mittelmatrix
    A = _mittelmatrix(ob)
    fest = np.zeros(len(ob.data.vertices), bool)
    E = szene.kanten(ob)
    T = szene.dreiecke(ob)
    k = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    ke, z = np.unique(k, axis=0, return_counts=True)
    fest[np.unique(ke[z != 2])] = True
    baum = BVHTree.FromPolygons(szene.punkte(vorbild).tolist(), szene.dreiecke(vorbild).tolist())
    for _ in range(runden):
        P, N = szene.punkte(ob), szene.normalen(ob)
        d = A @ P - P
        d -= N * np.einsum('ij,ij->i', d, N)[:, None]
        # Krümmung: wie verschieden zeigen die Normalen der Nachbarn? An Kanten nicht verschieben
        kr = np.zeros(len(P))
        w = 1 - np.einsum('ij,ij->i', N[E[:, 0]], N[E[:, 1]])
        np.maximum.at(kr, E[:, 0], w)
        np.maximum.at(kr, E[:, 1], w)
        s = staerke * np.clip(1 - kr * 1.6, 0, 1) * ~fest
        Q = P + d * s[:, None]
        for i in np.nonzero(s > 0.01)[0]:
            o = baum.find_nearest(Vector(Q[i]))[0]
            if o is not None and (o - Vector(Q[i])).length < 0.02:
                Q[i] = o
        szene.setze_punkte(ob, Q)
    return ob


# --- Abwickeln: Oberfläche in Stücke schneiden und flach auslegen (wie ein Schnittmuster) ---
def _nachbarn(T):
    """Nachbar-Dreiecke über gemeinsame Kanten: Liste (a, b, p, q)."""
    e = {}
    aus = []
    for i, t in enumerate(T.tolist()):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            k = (a, b) if a < b else (b, a)
            if k in e:
                aus.append((e[k], i, k[0], k[1]))
            else:
                e[k] = i
    return aus, e


def stuecke_auto(ob, teile=24, runden=8, saat=1, rund=0.6, nur=None):
    """Oberfläche in etwa „teile“ zusammenhängende, möglichst flache Stücke teilen. Liefert Nummer je Dreieck.
    nur: Maske der Dreiecke, die geteilt werden sollen (Ergebnis dann nur für diese, ohne Begradigen)."""
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    if nur is not None:
        T = T[nur]
    X = P[T]
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    fl = np.linalg.norm(n, axis=1) + 1e-12
    n /= fl[:, None]
    m = X.mean(1)
    gross = np.sqrt(fl.sum() / teile)
    nb = [[] for _ in T]
    for a, b, _, _ in _nachbarn(T)[0]:
        nb[a].append(b)
        nb[b].append(a)
    rng = np.random.default_rng(saat)
    keime = [int(rng.integers(len(T)))]
    d = np.linalg.norm(m - m[keime[0]], axis=1)
    while len(keime) < teile:  # Keime weit auseinander
        k = int(np.argmax(d))
        keime.append(k)
        d = np.minimum(d, np.linalg.norm(m - m[k], axis=1) + 0.3 * gross * (1 - n @ n[k]))
    lab = None
    for r in range(runden):
        lab = np.full(len(T), -1)
        pn, pm = n[keime].copy(), m[keime].copy()
        if r:
            pn, pm = rn, rm
        h = [(0.0, k, i) for i, k in enumerate(keime)]
        while h:
            c, i, l = heapq.heappop(h)
            if lab[i] >= 0:
                continue
            lab[i] = l
            for j in nb[i]:
                if lab[j] < 0:
                    heapq.heappush(h, (c + (1 - n[j] @ pn[l]) * 1.0 + rund * np.linalg.norm(m[j] - m[i]) / gross, j, l))
        rn, rm, neu = [], [], []
        for l in range(teile):
            q = np.nonzero(lab == l)[0]
            if not len(q):
                rn.append(n[keime[l]]); rm.append(m[keime[l]]); neu.append(keime[l])
                continue
            v = (n[q] * fl[q, None]).sum(0)
            v /= np.linalg.norm(v) + 1e-9
            c = (m[q] * fl[q, None]).sum(0) / fl[q].sum()
            rn.append(v); rm.append(c)
            neu.append(int(q[np.argmin(np.linalg.norm(m[q] - c, axis=1) / gross + (1 - n[q] @ v))]))
        rn, rm, keime = np.array(rn), np.array(rm), neu
    rest = lab < 0
    if rest.any():  # lose Einzelteile ohne Keim: jedes für sich
        lab[rest] = teile
    return lab if nur is not None else raender_glaetten(ob, lab)


def raender_glaetten(ob, lab, runden=30, treue=0.35):
    """Zackige Grenzen zwischen den Stücken begradigen: ein Dreieck wechselt zum Nachbarstück, wenn die Naht dadurch
    kürzer wird (und es nicht völlig quer zu diesem Stück steht)."""
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    X = P[T]
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    fl = np.linalg.norm(n, axis=1) + 1e-12
    n = n / fl[:, None]
    nb = [[] for _ in T]
    for a, b, p, q in _nachbarn(T)[0]:
        l = float(np.linalg.norm(P[p] - P[q]))
        nb[a].append((b, l))
        nb[b].append((a, l))
    lab = np.asarray(lab).copy()
    mitte = float(np.mean([l for q in nb for _, l in q])) if len(T) > 1 else 0
    for _ in range(runden):
        k = int(lab.max()) + 1
        M = np.stack([np.bincount(lab, n[:, i] * fl, k) for i in range(3)], 1)
        M /= np.linalg.norm(M, axis=1)[:, None] + 1e-9
        anders = 0
        for i, q in enumerate(nb):
            ls = {}
            for j, l in q:
                ls[lab[j]] = ls.get(lab[j], 0.0) + l
            if not ls:          # einzelnes Dreieck ohne Nachbarn
                continue
            if len(ls) == 1 and lab[i] in ls:
                continue
            kost = {c: sum(ls.values()) - l + treue * mitte * (1 - n[i] @ M[c]) for c, l in ls.items()}
            c = min(kost, key=kost.get)
            eigen = kost.get(lab[i], sum(ls.values()) + 9)
            if c != lab[i] and kost[c] < eigen - 1e-9:
                lab[i] = c
                anders += 1
        if not anders:
            break
    return lab


def stuecke_knochen(ob, W, namen, gruppen):
    """Stücke nach Körperteilen. gruppen = Liste (Knochen-Liste, Anzahl Stücke), z. B. [(['oberarm_l', 'unterarm_l'], 1),
    (['kopf', 'hals'], 4), …]. Jedes Dreieck gehört zur Gruppe mit dem größten Gewicht. Anzahl 1 bei einer Röhre
    (Ärmel, Bein) heißt: ein Stück, beim Abwickeln auf der versteckten Seite aufgeschnitten."""
    T = szene.dreiecke(ob)
    G = np.stack([W[:, [namen.index(k) for k in g]].sum(1) for g, _ in gruppen], 1)
    grob = raender_glaetten(ob, G[T].sum(1).argmax(1))
    lab, n = grob.copy(), len(gruppen)
    for i, (_, teile) in enumerate(gruppen):
        m = grob == i
        if teile > 1 and m.sum() > teile * 3:
            lab[m] = n + stuecke_auto(ob, teile, nur=m)
            n = lab.max() + 1
    return raender_glaetten(ob, lab)


def _zusammenhaengend(lab, T):
    """Stücke, die aus mehreren getrennten Teilen bestehen, einzeln nummerieren."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    k = [(a, b) for a, b, _, _ in _nachbarn(T)[0] if lab[a] == lab[b]]
    k = np.array(k) if k else np.zeros((0, 2), int)
    n = len(T)
    return connected_components(coo_matrix((np.ones(len(k)), (k[:, 0], k[:, 1])), (n, n)), directed=False)[1]


def abwickeln(ob, stuecke=None, teile=24, gewicht=None, versteckt=(0, 1, 0), einpacken=False, rand=6, bild=1024):
    """Netz abwickeln (flach auslegen). Danach einmal packen([alle leichten Teile]) aufrufen – oder einpacken=True.
    stuecke: Nummer je Dreieck (eigener Schnitt) oder None (automatisch in „teile“ Stücke).
    gewicht: Wert je Dreieck, wie viel Bildfläche es bekommt (Gesicht 2, Sohle 0,4).
    versteckt: Richtung, in die nötige Zusatzschnitte wandern sollen (hinten)."""
    szene.anwenden(ob, 'TRIANGULATE', min_vertices=4)
    me = ob.data
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    lab = _zusammenhaengend(stuecke_auto(ob, teile) if stuecke is None else np.asarray(stuecke), T)
    nb, _ = _nachbarn(T)
    naht = {(p, q) for a, b, p, q in nb if lab[a] != lab[b]}
    alle = {}
    for t in T.tolist():
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            k = (a, b) if a < b else (b, a)
            alle[k] = alle.get(k, 0) + 1
    rand_k = {k for k, z in alle.items() if z != 2}
    v = np.asarray(versteckt, float)
    # Röhren und geschlossene Teile brauchen einen Zusatzschnitt, sonst lassen sie sich nicht flach legen
    for l in range(lab.max() + 1):
        q = np.nonzero(lab == l)[0]
        _aufschneiden(P, T[q], naht, rand_k, v)
    for e in me.edges:
        a, b = e.vertices
        e.use_seam = ((a, b) if a < b else (b, a)) in naht
    if not me.uv_layers:
        me.uv_layers.new(name='UV')
    szene.auswaehlen(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=0)
    bpy.ops.uv.minimize_stretch(iterations=60)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    if gewicht is not None:
        g = np.asarray(gewicht, float)
        U = _uv(me)
        for l in range(lab.max() + 1):
            q = np.nonzero(lab == l)[0]
            e = (q[:, None] * 3 + np.arange(3)).ravel()
            c = U[e].mean(0)
            U[e] = c + (U[e] - c) * np.sqrt(g[q].mean())
        me.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())
    if einpacken:
        packen([ob], rand, bild)
    return ob


def packen(obs, rand=6, bild=1024, raster=320, drehungen=8):
    """Alle Stücke (auch mehrerer Objekte) gemeinsam auf ein Bild packen – möglichst dicht, damit viel Schärfe bleibt.
    rand = Abstand in Bildpunkten. Probiert Größen durch, legt große Stücke zuerst, jeweils so weit unten wie möglich."""
    from scipy.fft import irfft2, rfft2, next_fast_len
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from PIL import Image, ImageDraw
    alle = [_uv(o.data) for o in obs]
    n = [len(u) for u in alle]
    U = np.concatenate(alle)
    ob_nr = np.repeat(np.arange(len(obs)), n)
    _, nr = np.unique(np.c_[np.round(U * 1e6), ob_nr * 1e7], axis=0, return_inverse=True)
    t = nr.reshape(-1, 3)
    k = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (nr.max() + 1,) * 2)
    lab = connected_components(k, directed=False)[1][t[:, 0]]
    D = U.reshape(-1, 3, 2)
    inseln = []
    for l in range(lab.max() + 1):
        q = np.nonzero(lab == l)[0]
        X = D[q]
        p = X.reshape(-1, 2)
        c = p.mean(0)
        w, v = np.linalg.eigh(np.cov((p - c).T) + np.eye(2) * 1e-12)
        R = np.stack([v[:, 1], [-v[1, 1], v[0, 1]]])  # längs ausrichten
        inseln.append((q, (X - c) @ R.T))
    flaeche = [_fl(x) for _, x in inseln]
    folge = np.argsort([-(np.ptp(x.reshape(-1, 2), axis=0).max()) * np.sqrt(f + 1e-12) for (_, x), f in zip(inseln, flaeche)])
    N = raster
    F = next_fast_len(2 * N)
    rp = rand * N / bild / 2 + 0.5
    dreh = [np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) for a in np.arange(drehungen) * 2 * np.pi / drehungen]

    def maske(x):
        lo = x.reshape(-1, 2).min(0) - rp
        gr = np.ceil(np.ptp(x.reshape(-1, 2), axis=0) + 2 * rp).astype(int) + 1
        if (gr > N).any():
            return None
        im = Image.new('L', (int(gr[0]), int(gr[1])), 0)
        d = ImageDraw.Draw(im)
        for tri in x - lo:
            p = [tuple(k) for k in tri]
            d.polygon(p, fill=1)
            d.line(p + p[:1], fill=1, width=max(1, int(np.ceil(2 * rp))))
        return np.asarray(im, np.float32), lo

    def versuche(s):
        voll = np.zeros((N, N), np.float32)
        lage = {}
        for i in folge:
            x0 = inseln[i][1] * s
            best = None
            fv = rfft2(voll, (F, F))
            for R in dreh if np.ptp(x0) > 4 else dreh[:1]:
                x = x0 @ R.T
                r = maske(x)
                if r is None:
                    continue
                m, lo = r
                h, b = m.shape
                k = irfft2(fv * np.conj(rfft2(m, (F, F))), (F, F))[:N - h + 1, :N - b + 1]
                frei = k < 0.5
                if not frei.any():
                    continue
                y = int(np.argmax(frei.any(1)))
                xx = int(np.argmax(frei[y]))
                w = (y + h, xx + b)  # so flach wie möglich
                if best is None or w < best[0]:
                    best = (w, y, xx, m, x - lo)
            if best is None:
                return None
            _, y, xx, m, x = best
            voll[y:y + m.shape[0], xx:xx + m.shape[1]] = np.maximum(voll[y:y + m.shape[0], xx:xx + m.shape[1]], m)
            lage[i] = x + [xx, y]
        return lage
    hoch = np.sqrt(0.92 * N * N / max(sum(flaeche), 1e-12))
    tief, gut = hoch * 0.35, None
    while gut is None:
        gut = versuche(tief)
        if gut is None:
            hoch, tief = tief, tief * 0.7
    for _ in range(8):
        m = (hoch + tief) / 2
        g = versuche(m)
        if g is None:
            hoch = m
        else:
            tief, gut = m, g
    for i, x in gut.items():
        D[inseln[i][0]] = x / N
    U = D.reshape(-1, 2)
    a = 0
    for o, k in zip(obs, n):
        o.data.uv_layers.active.uv.foreach_set('vector', U[a:a + k].astype(np.float32).ravel())
        a += k
    return tief * tief * sum(flaeche) / N / N  # Anteil des Bildes, der benutzt wird


def _fl(x):
    a, b = x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]
    return np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2


def _uv(me):
    U = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.uv.foreach_get('vector', U)
    return U.reshape(-1, 2).astype(float)


def _aufschneiden(P, T, naht, rand_k, v):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    for _ in range(12):
        z = {}
        for t in T.tolist():
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                k = (a, b) if a < b else (b, a)
                z[k] = z.get(k, 0) + 1
        rand = [k for k in z if k in naht or z[k] == 1 or k in rand_k]
        # Randkurven zählen (zusammenhängende Randpunkte)
        eltern = {}

        def wurzel(x):
            while eltern[x] != x:
                eltern[x] = eltern[eltern[x]]
                x = eltern[x]
            return x
        for a, b in rand:
            eltern.setdefault(a, a)
            eltern.setdefault(b, b)
            eltern[wurzel(a)] = wurzel(b)
        gruppen = {}
        for x in eltern:
            gruppen.setdefault(wurzel(x), []).append(x)
        pkt = np.unique(T)
        if len(gruppen) == 1:
            return
        nr = {int(p): i for i, p in enumerate(pkt)}
        K = np.array(list(z))
        l = np.linalg.norm(P[K[:, 0]] - P[K[:, 1]], axis=1)
        lage = (P[K].mean(1) - P[pkt].mean(0)) @ v / (np.ptp(P[pkt], axis=0).max() + 1e-9)
        w = l * (1 + 3 * np.clip(0.5 - lage, 0, 1.2)) + 1e-9
        a = np.array([nr[int(x)] for x in K[:, 0]])
        b = np.array([nr[int(x)] for x in K[:, 1]])
        G = coo_matrix((w, (a, b)), (len(pkt), len(pkt))).tocsr()
        if not gruppen:  # ganz geschlossen (Kugel): Schnitt von oben nach unten auf der versteckten Seite
            s = nr[int(pkt[np.argmax(P[pkt, 2])])]
            ziel = [nr[int(pkt[np.argmin(P[pkt, 2])])]]
            start = [s]
        else:
            gs = sorted(gruppen.values(), key=len)
            start = [nr[x] for x in gs[0]]
            ziel = [nr[x] for g in gs[1:] for x in g]
        d, vor, _ = dijkstra(G, directed=False, indices=start, return_predecessors=True, min_only=True)
        x = ziel[int(np.argmin(d[ziel]))]
        if not np.isfinite(d[x]):
            return
        while vor[x] >= 0:
            p, q = int(pkt[x]), int(pkt[vor[x]])
            naht.add((p, q) if p < q else (q, p))
            x = vor[x]
