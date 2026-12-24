"""Leichte Fassung der Tiere fürs Spiel: eine durchgehende Haut (Rumpf, Hals und Kopf verkleinert, Unterbeine aus sauberen Ringen),
Ohren, Augen mit beweglichen Oberlidern; dazu Gewichte für die Knochen. Links und rechts teilen sich dasselbe Bild.
Jedes Tiermodul t liefert: haut_form, kopf_form, K, AUGE, AUGE_R, LID_*, VORN, HINTEN, MITTE und LEICHT (Schnitte, Ringe, Dreieckszahlen)."""
from formbau import *
import bpy
import bmesh
from lib import netz, skelett

LID_WINKEL, LID_HUB = 60, 0.0                          # so weit dreht sich das Oberlid beim Blinzeln


def halb(ob, ebene=((0, 0, 0), (1, 0, 0)), nur=None):
    """An einer Ebene schneiden, alles entgegen der Richtung fällt weg. nur(P in cm) → nur diese Gegend."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    p, n = (tuple(float(x) for x in q) for q in ebene)
    if nur is None:
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    else:
        m = nur(np.array([v.co[:] for v in bm.verts]) / CM)
        v = [v for v, k in zip(bm.verts, m) if k]
        s = set(v)
        geom = v + [e for e in bm.edges if e.verts[0] in s and e.verts[1] in s] + [q for q in bm.faces if all(k in s for k in q.verts)]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=tuple(x * CM for x in p), plane_no=n, clear_inner=True, dist=1e-6)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def weg(ob, maske):
    """Flächen löschen, deren Punkte alle in der Maske liegen."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if all(maske[v.index] for v in q.verts)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def saeubern(ob, ab=0.05):
    """Winzige Kanten zusammenlegen (sonst scheitert das Verkleinern am Schnittrand)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=ab * CM)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def groesstes(ob):
    """Nur das größte zusammenhängende Stück behalten."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    E, n = szene.kanten(ob), len(ob.data.vertices)
    l = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), directed=False)[1]
    return weg(ob, l != np.bincount(l).argmax())


def neu(ob, P, T, U=None, gesp=None):
    """Netz ersetzen: Punkte, Dreiecke, Bildlage je Ecke; gesp = 1 für gespiegelte Dreiecke."""
    n = szene.netz('tmp_neu', P, np.asarray(T))
    if U is not None:
        n.data.uv_layers.new(name='UV')
        n.data.uv_layers.active.uv.foreach_set('vector', np.asarray(U, np.float32).ravel())
    if gesp is not None:
        n.data.attributes.new('gespiegelt', 'INT', 'FACE').data.foreach_set('value', np.asarray(gesp, np.int32))
    alt, name = ob.data, ob.data.name
    ob.data = n.data
    bpy.data.objects.remove(n)
    bpy.data.meshes.remove(alt)
    ob.data.name = name
    ob.data.shade_smooth()
    return ob


def uv(ob):
    return netz._uv(ob.data).reshape(-1, 3, 2)


def spiegeln(ob):
    """Rechte Hälfte mit derselben Abwicklung anfügen; Punkte auf x = 0 gehören beiden Seiten."""
    P, T, U = szene.punkte(ob), szene.dreiecke(ob), uv(ob)
    mitte = np.abs(P[:, 0]) < 1e-7
    P[mitte, 0] = 0
    neu_ = np.arange(len(P)) + len(P)
    neu_[mitte] = np.nonzero(mitte)[0]
    q = ~mitte[T].all(1)
    T2, U2 = neu_[T[q]][:, ::-1], U[q][:, ::-1]
    A, B = np.concatenate([P, P * [-1, 1, 1]]), np.concatenate([T, T2])
    i, B = np.unique(B, return_inverse=True)
    return neu(ob, A[i], B.reshape(-1, 3), np.concatenate([U, U2]), np.r_[np.zeros(len(T), int), np.ones(len(T2), int)])


def massstab(ob, faktor=1.0):
    """Abwicklung auf festen Maßstab bringen (Bildlänge je Modelleinheit) mal Faktor."""
    U, P, T = uv(ob), szene.punkte(ob), szene.dreiecke(ob)
    x = P[T]
    a3 = np.linalg.norm(np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), axis=1).sum() / 2
    U = U * np.sqrt(a3 / netz._fl(U)) * faktor
    ob.data.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())
    return ob


def fl_norm(ob):
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    x = P[T]
    n = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-12)


def verschweissen(ob):
    """Punkte an derselben Stelle zu einem machen (Bildlage bleibt je Ecke)."""
    P, T, U = szene.punkte(ob), szene.dreiecke(ob), uv(ob)
    _, erst, nr = np.unique(np.round(P / 2e-6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    T = nr.ravel()[T]
    gut = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    return neu(ob, P[erst], T[gut], U[gut])


# --- Röhren mit geradem Streifen als Abwicklung ---
def rohr(name, K, deckel_a=False, deckel_b=False, schleife=None, ausgleich=0.0):
    """Netz aus Ringen (nl × nb × 3, cm). Naht zwischen letzter und erster Ecke. schleife: Punkte eines weiteren, anders
    geteilten Rings (Lochrand des Rumpfs), der als Reißverschluss an den letzten Ring genäht wird."""
    K = np.asarray(K, float)
    nl, nb = K.shape[:2]
    um = np.linalg.norm(np.roll(K, -1, 1) - K, axis=2)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=2).mean(1))]
    B = np.concatenate([np.zeros((nl, 1)), np.cumsum(um, 1)], 1)
    B = B - B[:, -1:] / 2
    if ausgleich:
        B = B * (1 - ausgleich + ausgleich * B[:, -1].mean() / np.maximum(B[:, -1:], 1e-6))
    P, fl, w = [*K.reshape(-1, 3)], [], []
    for i in range(nl - 1):
        for j in range(nb):
            j2 = (j + 1) % nb
            q = [(i, j, j), (i, j2, j + 1), (i + 1, j2, j + 1), (i + 1, j, j)]
            kurz = np.linalg.norm(K[i, j] - K[i + 1, j2]) < np.linalg.norm(K[i, j2] - K[i + 1, j])
            for t in ((0, 1, 2), (0, 2, 3)) if kurz else ((0, 1, 3), (1, 2, 3)):
                fl.append([q[c][0] * nb + q[c][1] for c in t])
                w.append([(B[q[c][0], q[c][2]], L[q[c][0]]) for c in t])
    for da, r, v in ((deckel_a, 0, -1), (deckel_b, nl - 1, 1)):
        if da is not False:
            P.append(K[r].mean(0) if da is True else np.asarray(da, float))
            h = max(1.0, um[r].sum() / 7)
            for j in range(nb):
                a, b = r * nb + j, r * nb + (j + 1) % nb
                t = [(a, (B[r, j], L[r])), (b, (B[r, j + 1], L[r])), (len(P) - 1, ((B[r, j] + B[r, j + 1]) / 2, L[r] + v * h))]
                t = t[::-1] if v < 0 else t
                fl.append([x[0] for x in t])
                w.append([x[1] for x in t])
    if schleife is not None:
        S = np.asarray(schleife, float)
        R = K[-1]
        m = R.mean(0)
        n = np.cross(R - m, np.roll(R, -1, 0) - m).sum(0)
        n /= np.linalg.norm(n)
        e1 = R[0] - m
        e1 -= n * (e1 @ n)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        wi = lambda X: np.arctan2((X - m) @ e2, (X - m) @ e1)  # noqa: E731
        wr = np.unwrap(np.r_[wi(R), wi(R[:1])])
        wr = wr if wr[-1] > wr[0] else -wr
        ws = wi(S) % (2 * np.pi)
        o = np.argsort(ws)
        S, ws = S[o], ws[o]
        wr[-1] = wr[0] + 2 * np.pi
        halbe = (wr[-1] - wr[-2]) / 2                                       # Naht mitten zwischen den Ecken nb-1 und 0 gibt es nicht: Start bei Ecke 0
        i0 = len(P)
        P += [*S]
        ns = len(S)
        us = np.interp(ws, wr - wr[0], B[-1]) if ausgleich == 0 else np.interp(ws, wr - wr[0], B[-1])
        ls = L[-1] + np.linalg.norm(S - np.stack([np.interp(ws, wr - wr[0], np.r_[R[:, k], R[0, k]]) for k in range(3)], 1), axis=1)
        i = j = 0
        basis = (nl - 1) * nb
        wr = wr - wr[0]
        folge = np.r_[ws, ws[0] + 2 * np.pi]
        while i < nb or j < ns:
            uvr = lambda k: (B[-1, k], L[-1])  # noqa: E731
            uvs = lambda k: (us[k], ls[k]) if k < ns else (us[0] + (B[-1, -1] - B[-1, 0]), ls[0])  # noqa: E731
            nimm_ring = j >= ns or (i < nb and (wr[i] + wr[i + 1]) / 2 < (folge[j] + folge[j + 1]) / 2)
            if nimm_ring:
                fl.append([basis + i, basis + (i + 1) % nb, i0 + j % ns])
                w.append([uvr(i), uvr(i + 1), uvs(j)])
                i += 1
            else:
                fl.append([basis + i % nb, i0 + (j + 1) % ns, i0 + j % ns])
                w.append([uvr(i), uvs(j + 1), uvs(j)])
                j += 1
        del halbe
    fl, w, P = np.array(fl), np.array(w, float), np.array(P)
    X = P[fl[:(nl - 1) * nb * 2]]
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    mi = np.repeat((K[:-1].mean(1) + K[1:].mean(1)) / 2, nb * 2, 0)
    if (n * (X.mean(1) - mi)).sum() < 0:
        fl, w = fl[:, ::-1], w[:, ::-1]
    o = szene.netz(name, P * CM, fl)
    o.data.uv_layers.new(name='UV')
    o.data.uv_layers.active.uv.foreach_set('vector', (w * CM).astype(np.float32).ravel())
    o.data.shade_smooth()
    return o


def afterklauen(t, r, after=1.0):
    """Afterklauen als kleine Dornen hinter dem Fesselgelenk (die Haut selbst bleibt dort glatt). r = Halbmesser der Fessel."""
    aus = []
    for i, (x, y, z) in enumerate((t.VORN[-2], t.HINTEN[-2])):
        for s in (1, -1):
            a = v3(x + s * r * 0.62, y + r * 0.85, z - r * 0.18)
            b = a + v3(s * 0.14 * r, r * 0.80, -r * 1.00 * after)
            R = []
            for m, g in ((a, 0.52), (b, 0.10)):
                w = np.arange(4) * np.pi / 2 + 0.4
                R.append(m + r * g * np.stack([np.cos(w), 0.55 * np.sin(w), 0.85 * np.sin(w)], -1))
            aus.append(massstab(rohr(f'klaue{i}{s}', np.array(R)), 1.2))
    o = szene.verbinden(aus, 'klaue_leicht')
    for a in list(o.data.attributes):
        if a.name == 'gespiegelt':
            o.data.attributes.remove(a)
    return spiegeln(o)


def gewichte_afterklauen(t, o, arm):
    """Jeder Dorn hängt fest an der Röhre seines Beins."""
    N, P = skelett.namen(arm), szene.punkte(o) / CM
    G = np.zeros((len(P), len(N)))
    for e, Q in (('v', t.VORN), ('h', t.HINTEN)):
        for q, s in (('l', 1), ('r', -1)):
            m = (np.abs(P[:, 1] - Q[-2][1]) < 14) & (P[:, 0] * s > 0)
            G[m, N.index(f'roehre_{e}{q}')] = 1
    skelett.setzen(o, arm, G)


def flaeche(name, G, W=None):
    """Netz aus einem Gitter (a × b × 3, cm); W = Bildlage (a × b × 2), sonst aus den Längen."""
    G = np.asarray(G, float)
    a, b = G.shape[:2]
    if W is None:
        la = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))]
        lb = np.concatenate([np.zeros((a, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1)
        W = np.stack([lb, np.repeat(la[:, None], b, 1)], -1)
    fl = []
    for i in range(a - 1):
        for j in range(b - 1):
            p, q, r, s = i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j
            P = G.reshape(-1, 3)
            fl += [(p, q, r), (p, r, s)] if np.linalg.norm(P[p] - P[r]) < np.linalg.norm(P[q] - P[s]) else [(p, q, s), (q, r, s)]
    fl = np.array(fl)
    o = szene.netz(name, G.reshape(-1, 3) * CM, fl)
    o.data.uv_layers.new(name='UV')
    o.data.uv_layers.active.uv.foreach_set('vector', (W.reshape(-1, 2)[fl] * CM).astype(np.float32).ravel())
    o.data.shade_smooth()
    return o


def nach_aussen(ob, mitte):
    """Flächen so drehen, dass sie von der Stelle „mitte“ (cm; oder je Punkt) weg zeigen."""
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    if (fl_norm(ob) * (P[T].mean(1) - np.asarray(mitte, float) * CM)).sum() < 0:
        neu(ob, P, T[:, ::-1], uv(ob)[:, ::-1])
    return ob


# --- Unterbeine ---
def _strahl(form, m, d, weit):
    """Von der Mitte nach außen: letzter Austritt aus der Form."""
    r = np.linspace(0, 1, 200) * weit
    X = m + d[:, None] * r[None, :, None]
    W = form.f(X.reshape(-1, 3)).reshape(len(d), -1)
    aus = np.empty(len(d))
    for i in range(len(d)):
        drin = np.nonzero(W[i] <= 0)[0]
        j = min((drin.max() if len(drin) else 0) + 1, 199)
        a, b = W[i, j - 1], W[i, j]
        aus[i] = r[j - 1] + (r[j] - r[j - 1]) * (np.clip(-a / (b - a), 0, 1) if b > a else 0)
    return aus


def bein_ringe(form, R, x, ecken):
    """Ringe (von unten nach oben) auf der Oberfläche: R = (y, z, Neigung der Ringebene, größter Halbmesser[, x])."""
    w = (np.arange(ecken) + 0.5) * 2 * np.pi / ecken - np.pi                 # Naht innen
    aus = []
    for q in R:
        y, z, n, weit = q[:4]
        a = np.radians(n)
        d = np.cos(w)[:, None] * v3(1, 0, 0) + np.sin(w)[:, None] * v3(0, -np.cos(a), np.sin(a))
        m = v3(q[4] if len(q) > 4 else x, y, max(z, 0.5))
        P = m + d * (_strahl(form, m, d, weit) / np.cos(np.pi / ecken) ** 0.5)[:, None]
        if z == 0:
            P[:, 2] = 0
        aus.append(P)
    return np.array(aus)


def _schleifen(ob):
    """Offene Ränder als Liste von Punktfolgen."""
    e = {}
    for t in szene.dreiecke(ob).tolist():
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            e[(a, b)] = 1
    rand = {}
    for a, b in e:
        if (b, a) not in e:
            rand[a] = b
    aus = []
    while rand:
        s = next(iter(rand))
        l = [s]
        a = rand.pop(s)
        while a != s and a in rand:
            l.append(a)
            a = rand.pop(a)
        aus.append(l)
    return aus


# --- Auge ---
def lidkante(t, oben, unten):
    p = np.linspace(-t.LID_O[2] * 1.2, t.LID_O[2] * 1.2, 4001)
    o = t.LID_O[1] + np.sqrt(np.maximum(t.LID_O[2] ** 2 - (p - t.LID_O[0]) ** 2, 0))
    n = t.LID_U[1] - np.sqrt(np.maximum(t.LID_U[2] ** 2 - (p - t.LID_U[0]) ** 2, 0))
    i = np.nonzero(o > n)[0]
    a, b = p[i[0]], p[i[-1]]
    s = lambda n_: (1 - np.cos(np.linspace(0, np.pi, n_ + 2))) / 2  # noqa: E731
    P = np.concatenate([a + (b - a) * s(oben)[:-1], b + (a - b) * s(unten)[:-1]])
    Q = np.concatenate([np.interp(P[:oben + 1], p, o), np.interp(P[oben + 1:], p, n)])
    c, d = np.cos(t.LID_NEIG), np.sin(t.LID_NEIG)
    return np.stack([c * P + d * Q + t.AUGE[1], -d * P + c * Q + t.AUGE[2]], 1)


def auge_einsetzen(t, k, oben, unten):
    """Rund ums Auge saubere Ringe (Lidkante, Lidfalte, Augenbogen), fest mit der Kopfhaut verbunden; Lidspalte offen."""
    from mathutils.geometry import delaunay_2d_cdt
    form = t.kopf_form(True)
    P, T = t.K.lokal(szene.punkte(k) / CM), szene.dreiecke(k)
    g = t.AUGE_R / 2.35
    A = lidkante(t, oben, unten)
    m = A.mean(0)
    n = len(A)
    d = A - m
    r = np.linalg.norm(d, axis=1)[:, None]
    R = [np.c_[aussen(form, q[:, 0], q[:, 1], bis=t.AUGE[0] + 6), q] for q in (A, A + d / r * 0.55 * g, A + d / r * 1.5 * g)]
    auf = t.AUGE_R ** 2 - ((A - t.AUGE[1:]) ** 2).sum(1)                     # Lidkante liegt am Augapfel an
    R[0][:, 0] = t.AUGE[0] + np.sqrt(np.maximum(auf, 0.05)) + 0.06 * g
    R[1][:, 0] = np.maximum(R[1][:, 0], 0) + 0.06 * g
    v = P[:, 1:] - m
    w = np.arctan2(v[:, 1], v[:, 0])
    dA = R[2][:, 1:] - m
    wa = np.arctan2(dA[:, 1], dA[:, 0])
    o = np.argsort(wa)
    xx = np.r_[wa[o] - 2 * np.pi, wa[o], wa[o] + 2 * np.pi]
    grenz = np.interp(w, xx, np.tile(np.linalg.norm(dA, axis=1)[o], 3))
    tief = np.interp(w, xx, np.tile(R[2][o, 0], 3))
    drin = (np.linalg.norm(v, axis=1) < grenz + 0.45 * g) & (P[:, 0] > tief - 2.2 * g)
    T = T[~drin[T].any(1)]
    # Dreiecke weg, deren Fläche noch in den Ring ragt
    for _ in range(30):
        e = {(a, b) for q in T.tolist() for a, b in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0]))}
        rand = {}
        for a, b in e:
            if (b, a) not in e:
                rand.setdefault(a, []).append(b)
        loch = None
        for s in sorted(rand, key=lambda i: np.linalg.norm(P[i] - t.AUGE)):
            l, a = [s], s
            while a in rand and len(l) < 80:
                a = rand[a][0]
                if a == s:
                    break
                l.append(a)
            if a == s and len(l) > 5 and len(set(l)) == len(l):
                loch = l
                break
        eng = [a for a in (loch or []) if len(rand[a]) > 1]
        if loch and not eng:
            # kreuzt eine Randkante den Außenring?
            a, b = P[loch][:, 1:], np.roll(P[loch], -1, 0)[:, 1:]
            s = np.linspace(0, 1, 9)[:, None, None]
            X = (a + (b - a) * s).reshape(-1, 2) - m
            wx = np.arctan2(X[:, 1], X[:, 0])
            nah = (np.linalg.norm(X, axis=1) < np.interp(wx, xx, np.tile(np.linalg.norm(dA, axis=1)[o], 3)) + 0.15 * g).reshape(9, -1).any(0)
            if not nah.any():
                break
            schlecht = {(loch[i], loch[(i + 1) % len(loch)]) for i in np.nonzero(nah)[0]}
            T = np.array([q for q in T.tolist() if not any((q[i], q[(i + 1) % 3]) in schlecht for i in range(3))])
            continue
        T = T[~np.isin(T, eng or [s]).any(1)]
    V = np.concatenate([P, *R])
    i0 = len(P)
    ring = [[i0 + a * n + j for j in range(n)] for a in range(3)]
    F_ = []
    for q in range(2):
        for j in range(n):
            a, b, c, e_ = ring[q][j], ring[q][(j + 1) % n], ring[q + 1][(j + 1) % n], ring[q + 1][j]
            F_ += [(a, b, c), (a, c, e_)]
    ix = ring[2] + loch
    nr, nl = n, len(loch)
    ka = [(i, (i + 1) % nr) for i in range(nr)] + [(nr + i, nr + (i + 1) % nl) for i in range(nl)]
    nn = np.cross(R[2] - R[2].mean(0), np.roll(R[2], -1, 0) - R[2].mean(0)).sum(0)
    nn *= np.sign(nn[0]) / np.linalg.norm(nn)
    E = V[:, 1:]
    pt, _, fl, orig, _, _ = delaunay_2d_cdt([tuple(E[i]) for i in ix], ka, [], 0, 1e-7)
    if len(pt) != len(ix):
        raise RuntimeError('Auge: Lochrand kreuzt den Lidring')

    def innen(c, poly):
        a, b = poly, np.roll(poly, -1, 0)
        h = (a[:, 1] > c[1]) != (b[:, 1] > c[1])
        return (h & (c[0] < a[:, 0] + (c[1] - a[:, 1]) / np.where(h, b[:, 1] - a[:, 1], 1) * (b[:, 0] - a[:, 0]))).sum() % 2 == 1
    for q in fl:
        c = np.mean([E[ix[orig[i][0]]] for i in q], 0)
        if innen(c, E[loch]) and not innen(c, E[ring[2]]):
            F_.append(tuple(ix[orig[i][0]] for i in q))
    F_ = np.array(F_)
    X = V[F_]
    nx = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])[:, 0] * np.sign(np.linalg.det(t.K.M))
    F_[nx < 0] = F_[nx < 0][:, ::-1]
    T = np.concatenate([T, F_])
    i, T = np.unique(T, return_inverse=True)
    return neu(k, t.K.welt(V[i]) * CM, T.reshape(-1, 3))


def lid_innen(t, k):
    """Schmaler Streifen von der Lidkante nach innen, damit man schräg nicht zwischen Lid und Augapfel durchsieht."""
    P, T, U = szene.punkte(k), szene.dreiecke(k), uv(k)
    q = t.K.lokal(P / CM)
    g = t.AUGE_R / 2.35
    e = {(int(d[a]), int(d[(a + 1) % 3])): (i, a) for i, d in enumerate(T) for a in range(3)}
    Q, F_, W = [], [], []
    for (a, b), (i, j) in e.items():
        if (b, a) in e or np.linalg.norm(q[a] - t.AUGE) > t.AUGE_R * 1.25 or np.linalg.norm(q[b] - t.AUGE) > t.AUGE_R * 1.25:
            continue
        inn = [t.AUGE + (q[c] - t.AUGE) * [1, 1.05, 1.05] - [1.0 * g, 0, 0] for c in (a, b)]
        n = len(P) + len(Q)
        Q += [P[a], P[b], *(t.K.welt(np.array(inn)) * CM)]
        ua, ub = U[i, j], U[i, (j + 1) % 3]
        rein = (U[i, (j + 2) % 3] - (ua + ub) / 2) * 0.10
        F_ += [(n + 1, n, n + 2), (n + 1, n + 2, n + 3)]
        W += [(ub, ua, ua + rein), (ub, ua + rein, ub + rein)]
    return neu(k, np.concatenate([P, Q]), np.concatenate([T, F_]), np.concatenate([U, W])) if F_ else k


def augapfel(t):
    """Linker Augapfel: gewölbte Schale hinter der Lidspalte."""
    g = t.AUGE_R
    R = [t.AUGE + [g * 0.985, 0, 0]]
    A = lidkante(t, 3, 3)
    half = np.array([(np.ptp((A - A.mean(0)) @ [np.cos(t.LID_NEIG), -np.sin(t.LID_NEIG)])) / 2, 0]) + 0.35 * g / 2.35
    p0 = min(half[0], g * 0.93)
    q0 = min(p0 * 0.86, g * 0.86)
    m = A.mean(0) - t.AUGE[1:]
    for r in (0.55, 1.0):
        w = (np.arange(8) + (0.5 if r < 1 else 0)) * np.pi / 4
        p, q = p0 * r * np.cos(w), q0 * r * np.sin(w)
        c, s = np.cos(t.LID_NEIG), np.sin(t.LID_NEIG)
        Y = np.stack([c * p + s * q, -s * p + c * q], 1) + m * r
        x = np.sqrt(np.maximum((g * 0.985) ** 2 - (Y ** 2).sum(1), 0.02))
        R += list(t.AUGE + np.c_[x, Y])
    F_ = [(0, 1 + j, 1 + (j + 1) % 8) for j in range(8)]
    for j in range(8):
        a, b, c, d = 1 + j, 1 + (j + 1) % 8, 9 + j, 9 + (j + 1) % 8
        F_ += [(a, d, b), (a, c, d)]
    F_ = np.array(F_)
    W = np.array(R)[:, 1:]
    o = szene.netz('auge_leicht', t.K.welt(np.array(R)) * CM, F_)
    o.data.uv_layers.new(name='UV')
    o.data.uv_layers.active.uv.foreach_set('vector', (W[F_] * CM).astype(np.float32).ravel())
    if (fl_norm(o) @ t.K.M[0]).sum() < 0:
        neu(o, szene.punkte(o), F_[:, ::-1], uv(o)[:, ::-1])
    o.data.shade_smooth()
    return o


def ohr_leicht(t, nl, nb):
    R = t.ohr_punkte(60, 64)
    il = np.round(np.linspace(0, 1, nl) ** getattr(t, 'OHR_REIHEN', 1.0) * 59).astype(int)
    il[-1] = getattr(t, 'OHR_SPITZE', 57)
    h = nb // 2
    ib = np.round(np.linspace(0, 31, h)).astype(int)
    ib = np.r_[ib, 63 - ib[::-1]]
    o = f.aussen_richten(f.ringe('ohr_leicht', R[il][:, ib] * CM, geschlossen_oben=True))
    szene.anwenden(o, 'TRIANGULATE', min_vertices=4)
    netz.abwickeln(o, (fl_norm(o) @ np.asarray(t.OHR_OFFEN) > 0.05).astype(int))
    return massstab(o, 1.0)


# --- Haut zusammenbauen ---
def haut_leicht(t, L):
    """Linke Hälfte: Rumpf mit Kopf (verkleinert), Unterbeine (Ringe), Ohr; danach gespiegelt. L = Angaben je Fassung."""
    form, hufe = t.haut_form(True)
    k = netz_cm(form, 'grob', L.get('grob', 0.6), True)
    halb(k)
    beine = []
    for q in 'hv':
        S = t.LEICHT['schnitt_' + q]
        mitte = np.asarray(S[0], float)
        halb(k, (mitte, S[1]), nur=lambda P, m=mitte, w=t.LEICHT.get('umkreis', 30): (np.linalg.norm((P - m) * [1, 1, 0.0], axis=1) < w) & (P[:, 2] < m[2] + 9) & (P[:, 0] > 1.5))
    groesstes(k)
    P = szene.punkte(k) / CM
    netz.verkleinern(k, L['rumpf'], wichtig=np.clip(t.wichtig(P), 0, 1), entspannen=L.get('ruhe', 1), staerke=L.get('staerke', 1.5))
    P = szene.punkte(k)
    P[np.abs(P[:, 0]) < 0.35 * CM * L.get('mitte', 1.0), 0] = 0
    szene.setze_punkte(k, P)
    if L.get('auge'):
        auge_einsetzen(t, k, *L['auge'])
    if hasattr(t, 'verdeckt'):                          # was unter Decke und Sattel nie zu sehen ist, fällt weg
        T = szene.dreiecke(k)
        m = t.verdeckt(szene.punkte(k) / CM)[T].all(1)
        neu(k, szene.punkte(k), T[~m])
        weg(k, np.zeros(len(k.data.vertices), bool))
    sch = _schleifen(k)
    voll = form.plus(hufe, 0.3)
    for q in 'vh':
        m = np.asarray(t.LEICHT['schnitt_' + q][0], float)
        S = min(sch, key=lambda l: np.linalg.norm(szene.punkte(k)[l].mean(0) / CM - m))
        S = szene.punkte(k)[S] / CM
        if np.linalg.norm(S.mean(0) - m) > 9:
            raise RuntimeError(f'Schnitt {q}: kein Rand bei {m}, nächster bei {S.mean(0)}')
        R = t.LEICHT['ringe_' + q]
        R = [R[i] for i in L['nur_' + q]] if 'nur_' + q in L else R
        G = bein_ringe(voll, R, (t.VORN if q == 'v' else t.HINTEN)[-1][0], L['ecken'])
        beine.append(massstab(rohr(f'bein_{q}', G, deckel_a=G[0].mean(0) * [1, 1, 0], schleife=S), t.LEICHT.get('schaerfe_bein', 1.15)))
    # Rumpf abwickeln: Kopf ein Stück, der Rest in ruhige Stücke
    T = szene.dreiecke(k)
    u = t.K.lokal(szene.punkte(k)[T].mean(1) / CM)[:, 1]
    kopf = (u > t.LEICHT['kopf_ab']) & (szene.punkte(k)[T].mean(1)[:, 1] / CM < t.K.o[1] + 8)
    lab = np.zeros(len(T), int)
    lab[~kopf] = 1 + netz.stuecke_auto(k, L.get('stuecke', 7), saat=3, nur=~kopf)
    lab = netz.raender_glaetten(k, lab)
    s = np.where(lab == lab[np.argmax(u)], t.LEICHT.get('schaerfe_kopf', 1.5) ** 2, 1.0)
    netz.abwickeln(k, lab, versteckt=(-0.6, 0.2, -0.8), gewicht=s)
    U, X = uv(k), szene.punkte(k)[szene.dreiecke(k)]                      # Maßstab am Rumpf ausrichten, der Kopf bleibt schärfer
    r = s == 1
    a3 = np.linalg.norm(np.cross(X[r, 1] - X[r, 0], X[r, 2] - X[r, 0]), axis=1).sum() / 2
    k.data.uv_layers.active.uv.foreach_set('vector', (U * np.sqrt(a3 / netz._fl(U[r]))).astype(np.float32).ravel())
    if L.get('auge'):
        lid_innen(t, k)
    o = ohr_leicht(t, *L['ohr'])
    k = szene.verbinden([k, *beine, o], 'haut_leicht')
    for m in list(k.data.attributes):
        if m.name in ('gespiegelt',):
            k.data.attributes.remove(m)
    verschweissen(k)
    spiegeln(k)
    return k


def gespiegelt(ob):
    """1 je Dreieck, dessen Bild von der linken Seite übernommen wird."""
    g = np.zeros(len(szene.dreiecke(ob)), np.int32)
    if 'gespiegelt' in ob.data.attributes:
        ob.data.attributes['gespiegelt'].data.foreach_get('value', g)
    return g


def linke_bilder(ob):
    """Kopie nur mit den Dreiecken, die ein eigenes Bild haben (Reihenfolge bleibt)."""
    g = gespiegelt(ob)
    q = szene.netz(ob.name + '_l', szene.punkte(ob), szene.dreiecke(ob)[g == 0])
    q.data.uv_layers.new(name='UV')
    q.data.uv_layers.active.uv.foreach_set('vector', uv(ob)[g == 0].astype(np.float32).ravel())
    return q


def eigenes_bild(ob, maske):
    """Rechte Dreiecke, für deren Mitte (cm) maske(P) gilt, bekommen ein eigenes Bild (z. B. Flecken, Rücken)."""
    g, U = gespiegelt(ob), uv(ob).copy()
    m = (g > 0) & maske(szene.punkte(ob)[szene.dreiecke(ob)].mean(1) / CM)
    U[m] += [10.0, 0.0]
    g[m] = 0
    ob.data.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())
    ob.data.attributes['gespiegelt'].data.foreach_set('value', g)
    return ob


def nur_links(ob, name):
    """Kopie zum Backen: Die rechte Seite rückt aus dem Bild."""
    b = szene.kopie(ob, name)
    if 'gespiegelt' not in b.data.attributes:
        return b
    U = uv(b)
    g = np.empty(len(U), np.int32)
    b.data.attributes['gespiegelt'].data.foreach_get('value', g)
    U[g > 0] += 4.0
    b.data.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())
    return b


# --- Skelett ---
def knochen_liste(t):
    p = lambda k: v3(0, *t.MITTE[k])  # noqa: E731
    K = [('huefte', None, p('huefte'), p('ruecken')), ('ruecken', 'huefte', p('ruecken'), p('brust')), ('brust', 'ruecken', p('brust'), p('hals')),
         ('hals', 'brust', p('hals'), p('hals2')), ('hals2', 'hals', p('hals2'), p('kopf')), ('kopf', 'hals2', p('kopf'), p('maul')),
         ('kiefer', 'kopf', t.K.welt(t.KIEFER[0]), t.K.welt(t.KIEFER[1]))]
    vor = 'huefte'
    for i in range(len(t.SCHWANZ) - 1):
        K.append((f'schwanz{i + 1}', vor, v3(0, *t.SCHWANZ[i]), v3(0, *t.SCHWANZ[i + 1])))
        vor = f'schwanz{i + 1}'
    O = t.ohr_punkte(9, 16)
    for s, x in (('l', 1), ('r', -1)):
        g = v3(x, 1, 1)
        K += [(f'lid_{s}', 'kopf', t.K.welt(t.AUGE) * g, t.K.welt(t.AUGE + [0, 3.0, 0]) * g), (f'ohr_{s}', 'kopf', O[0].mean(0) * g, O[-1].mean(0) * g)]
        if getattr(t, 'FLANKE', None):
            K.append((f'flanke_{s}', 'ruecken', v3(*t.FLANKE[0]) * g, v3(*t.FLANKE[0]) * g + v3(x * 7, 0, 0)))
        for namen, Q, w, e in ((('schulterblatt', 'oberarm', 'unterarm', 'roehre', 'huf'), t.VORN, 'brust', 'v'), (('oberschenkel', 'unterschenkel', 'roehre', 'huf'), t.HINTEN, 'huefte', 'h')):
            for i, n in enumerate(namen):
                K.append((f'{n}_{e}{s}', w, Q[i] * g, Q[i + 1] * g))
                w = f'{n}_{e}{s}'
    if len(K) > 32:
        raise RuntimeError(f'{len(K)} Knochen, höchstens 32')
    return [(n, e, a * CM, b * CM) for n, e, a, b in K]


def _strecke(Y, a, b):
    """Abstand und Lage (0..1) zur Strecke a–b in der Seitenansicht."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.clip((Y - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(Y - a - t[:, None] * (b - a), axis=1), t


def _am_kopf(t, q, P):
    """So weit gehört ein Punkt zum Kopf; „kopf_tief“ hält Kehle und Brust darunter beim Hals."""
    w = weich(q[:, 1], *t.WEICH['kopf_u']) * (P[:, 1] < t.K.o[1] + 25)
    return w * weich(q[:, 2], *t.WEICH['kopf_tief']) if 'kopf_tief' in t.WEICH else w


def gewichte_punkte(t, P, namen, beine=True):
    """Gewichte für Punkte P (cm) nach dem Bau des Tiers: Wirbelsäule in weichen Übergängen, Schulter und Schenkel
    ziehen die Haut mit, unterhalb gehört alles zum Bein."""
    ix = {n: i for i, n in enumerate(namen)}
    G = np.zeros((len(P), len(namen)))
    J = {k: np.asarray(v, float) for k, v in t.MITTE.items()}
    Y = P[:, 1:]
    kette = ['huefte', 'ruecken', 'brust', 'hals', 'hals2', 'kopf']
    punkte_ = [J[k] for k in kette] + [J['maul']]
    an = [np.ones(len(P))]
    for i in range(1, 6):
        n = (punkte_[i] - punkte_[i - 1]) / np.linalg.norm(punkte_[i] - punkte_[i - 1]) + (punkte_[i + 1] - punkte_[i]) / np.linalg.norm(punkte_[i + 1] - punkte_[i])
        n = np.asarray(t.ACHSE.get(kette[i], n), float)
        n /= np.linalg.norm(n)
        s = (Y - punkte_[i]) @ n
        b = t.WEICH[kette[i]]
        v = t.WEICH.get(kette[i] + '_ab', 0.0)
        an.append(weich(s, v - b, v + b))
    q = t.K.lokal(P)
    an[5] = _am_kopf(t, q, P)
    for i in range(4, 0, -1):
        an[i] = np.maximum(an[i], an[i + 1])
    for i, k in enumerate(kette):
        G[:, ix[k]] = an[i] - (an[i + 1] if i < 5 else 0)
    if beine:
        for s, z in ((1, 'l'), (-1, 'r')):
            X = P[:, 0] * s
            for Q, nam, e, bz in ((t.VORN, ('schulterblatt', 'oberarm', 'unterarm', 'roehre', 'huf'), 'v', t.BEIN_V), (t.HINTEN, ('oberschenkel', 'unterschenkel', 'roehre', 'huf'), 'h', t.BEIN_H)):
                Z = [q_[1:] for q_ in Q]
                o = len(nam) - 4                                             # Nummer des Oberarms bzw. Oberschenkels
                n1 = (Z[o + 1] - Z[o]) / np.linalg.norm(Z[o + 1] - Z[o])
                # Fleisch: Schulterblatt und Oberarm bzw. Oberschenkel
                seite = weich(X, *bz['seite'])
                if 'ab' in bz:                                               # so weit reicht der Zug des Beins nach hinten bzw. vorn (Decke, Gurt)
                    seite = seite * weich(P[:, 1], *bz['ab'])
                gr = []
                for i in range(o + 1):
                    d, _ = _strecke(Y, Z[i], Z[i + 1])
                    gr.append(bz['stark'][i] * weich(d, bz['weit'][i], bz['weit'][i] * bz.get('innen', 0.35)) * seite)
                # freies Bein ab der Grenze
                n = np.asarray(bz['grenze'][1], float)
                n = n / np.linalg.norm(n)
                frei = weich((Y - np.asarray(bz['grenze'][0], float)) @ n, -bz['grenze'][2], bz['grenze'][2])
                achs = np.min([_strecke(Y, Z[i], Z[i + 1])[0] for i in range(o, len(Z) - 1)], 0)
                frei = frei * weich(achs, bz['dick'] * 1.35, bz['dick']) * weich(X, 0.5, 3.0)
                if 'ab' in bz:
                    frei = frei * np.maximum(weich(P[:, 1], *bz['ab']), weich(P[:, 2], 76, 66))
                if 'bauch' in bz:                                            # Bauchhaut vor dem Knie bleibt am Rumpf
                    b1, b2, b3, b4 = bz['bauch']                             # außen von b1 bis b2, unten und innen erst ab b3 bis b4 (cm)
                    aussen_ = np.maximum(weich(X, 14.0, 18.5), weich(P[:, 2], 78.0, 88.0))
                    b0 = np.maximum(weich(P[:, 1], b3, b4), aussen_ * weich(P[:, 1], b1, b2))
                    frei, gr = frei * b0, [q_ * (0.15 + 0.85 * b0) for q_ in gr]
                W = np.zeros((len(P), len(nam)))
                for i in range(o + 1):
                    W[:, i] = gr[i] * (1 - frei)
                su = W.sum(1)
                W /= np.maximum(su, 1)[:, None] if o else np.maximum(su, 1)[:, None]
                # im freien Bein: Übergänge an den Gelenken
                a = [np.ones(len(P))]
                for i in range(o + 1, len(nam)):
                    r1, r2 = Z[i] - Z[i - 1], Z[i + 1] - Z[i]
                    m = r1 / np.linalg.norm(r1) + r2 / np.linalg.norm(r2)
                    m /= np.linalg.norm(m)
                    g = bz['gelenk'][i - o - 1]
                    a.append(weich((Y - Z[i]) @ m, -g, g))
                for i in range(len(a) - 2, 0, -1):
                    a[i] = np.maximum(a[i], a[i + 1])
                for i in range(len(a)):
                    W[:, o + i] += frei * (a[i] - (a[i + 1] if i + 1 < len(a) else 0))
                rest = 1 - W.sum(1)
                rumpf = [ix[k] for k in kette]
                G[:, rumpf] *= rest[:, None]
                for i, k in enumerate(nam):
                    G[:, ix[f'{k}_{e}{z}']] += W[:, i]
                del n1
    return G


def lid_gewicht(t, q):
    """0..1 je Punkt (Kopf-Achsen, linke Seite): so weit geht er beim Blinzeln mit (Oberlidkante ganz, Lidfalte halb)."""
    d = q - t.AUGE
    g = t.AUGE_R / 2.35
    c, s = np.cos(t.LID_NEIG), np.sin(t.LID_NEIG)
    p, h = c * d[:, 1] - s * d[:, 2], s * d[:, 1] + c * d[:, 2]
    ab = t.lidabstand(q)
    w_ = np.radians(LID_WINKEL)
    aus = np.zeros(len(q))
    br = np.sqrt(max(t.LID_O[2] ** 2 - t.LID_O[1] ** 2, 0.1)) * 0.97
    mitte = (t.LID_O[1] + t.LID_U[1]) / 2
    for i in np.nonzero((ab > -0.08) & (ab < 0.80 * g) & (np.abs(p) < br) & (h > mitte) & (d[:, 0] > 0.3 * g))[0]:
        o = t.LID_O[1] + np.sqrt(max(t.LID_O[2] ** 2 - (p[i] - t.LID_O[0]) ** 2, 0))
        u = t.LID_U[1] - np.sqrt(max(t.LID_U[2] ** 2 - (p[i] - t.LID_U[0]) ** 2, 0)) - 0.05 * g
        if o <= u:
            continue
        x = np.sqrt(max(d[i, 0] ** 2 + h[i] ** 2 - o ** 2, 0.3))
        r = np.linspace(0, 1, 101)
        aus[i] = r[np.argmin(np.abs((1 - r) * o + r * (np.cos(w_) * o - np.sin(w_) * x) - u))] * (1.0 if ab[i] < 0.12 * g else 0.45)
    return aus


def gewichte_haut(t, ob, arm, glatt=3):
    """Haut mit Ohren, Lidern, Kiefer und Flanken."""
    N = skelett.namen(arm)
    ix = N.index
    P = szene.punkte(ob) / CM
    q = t.K.lokal(P)
    G = gewichte_punkte(t, P, N)
    huf = np.maximum(weich(P[:, 2], t.LEICHT['fest'][1], t.LEICHT['fest'][0]), 0)
    G2 = skelett.glaetten(ob, G.copy(), glatt, 0.5, 1 - huf)
    G = G2
    if getattr(t, 'FLANKE', None):
        c, r = t.FLANKE
        m = np.linalg.norm((P[:, 1:] - np.array(c[1:])) / np.array(r), axis=1)
        for s, z in ((1, 'l'), (-1, 'r')):
            G = skelett.umlegen(G, arm, ['ruecken', 'huefte', 'brust'], f'flanke_{z}', 0.85 * weich(m, 1, 0.15) * weich(P[:, 0] * s, 1, c[0] * 0.6))
    kopf = _am_kopf(t, q, P)
    G = skelett.umlegen(G, arm, ['kopf'], 'kiefer', t.kiefer_gewicht(q) * kopf)
    R = t.ohr_punkte(9, 16)
    for s, z in ((1, 'l'), (-1, 'r')):
        a, b = R[0].mean(0) * [s, 1, 1], R[-1].mean(0) * [s, 1, 1]
        l = np.linalg.norm(b - a)
        tt = (P - a) @ (b - a) / l ** 2
        ab = np.linalg.norm(P - a - np.clip(tt, 0, 1)[:, None] * (b - a), axis=1)
        m = weich(tt, 0.02, 0.16) * (ab < l * 0.5) * (np.linalg.norm(q * [s, 1, 1] - t.AUGE, axis=1) > t.AUGE_R * 1.6)
        G = skelett.umlegen(G, arm, ['kopf', 'hals2', 'hals'], f'ohr_{z}', m)
        G = skelett.umlegen(G, arm, ['kopf'], f'lid_{z}', lid_gewicht(t, q * [s, 1, 1]) * (q[:, 0] * s > 0))
    # Huf fest an seinem Knochen
    skelett.setzen(ob, arm, G)
    return G


def nach_ort(t, ob, arm, umlegen=(), glatt=2):
    """Gewichte aus der Lage am Rumpf (ohne Beine): Mähne, Decke, Zügel. umlegen: Liste (von, nach)."""
    N = skelett.namen(arm)
    G = gewichte_punkte(t, szene.punkte(ob) / CM, N, beine=False)
    G = skelett.glaetten(ob, G, glatt, 0.5)
    for a, b, *m in umlegen:
        G = skelett.umlegen(G, arm, a, b, *m)
    return skelett.setzen(ob, arm, G)
