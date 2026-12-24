"""Leichte Fassung fürs Spiel: Vlies-Hülle mit Wollsaum, Schwanz, Kopf mit Ohren und Lidern, vier Beine – höchstens 4 000 Dreiecke.

Links und rechts teilen sich dasselbe Stück im Bild (doppelte Schärfe). Damit das nicht auffällt, bekommt die Hülle danach
eigene, ungleiche Beulen. Am Bauch hängt rundum ein Fransenband, auf Stirn und Schwanz sitzen einzelne Locken (durchsichtiger Rand).
Ausnahme ist der Mittelstreifen über Rücken, Kruppe, Brust und Kehle: Er hat links und rechts ein eigenes Bild.
Das Vlies ist eine eigene Hülle, unter der Kopf und Beine herauskommen: So liegt die Kante der Wolle sauber über dem Fell.
Objekte „…_back“ dienen nur zum Backen der Bilder.
"""
from koerper import *
import bpy
import bmesh
from lib import netz, skelett, skulptur as sk


def _halb(ob):
    """Nur die linke Hälfte behalten, sauber bei x = 0 geschnitten."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True, dist=1e-6)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _weg(ob, maske):
    """Flächen löschen, deren Punkte alle in der Maske liegen."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if all(maske[v.index] for v in q.verts)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _neu(ob, P, T, U=None, gesp=None):
    """Netz eines Objekts durch Punkte, Dreiecke und Bildlage (je Ecke) ersetzen; gesp = 1 für gespiegelte Dreiecke."""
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


def _spiegel_anfuegen(ob, ohne=0):
    """Rechte Hälfte mit derselben Abwicklung anfügen; Punkte auf x = 0 gehören beiden Seiten.
    ohne: Die letzten „ohne“ Dreiecke liegen schon rechts (Mittelstreifen mit eigenem Bild), ihre Gegenstücke stehen in ob['paar']."""
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    U = netz._uv(ob.data).reshape(-1, 3, 2)
    n = len(T) - ohne
    quell = np.ones(n, bool)
    if ohne:
        quell[np.array(ob['paar'])] = False
    quell &= (np.abs(P[T[:n], 0]) > 1e-9).any(1)                             # Dreiecke genau in der Mitte nicht verdoppeln
    T1, U1 = T[:n][quell], U[:n][quell]
    # Spiegelpunkt suchen (Mitte und Rand des Streifens gibt es schon) oder neu anlegen
    nr = {tuple(k): i for i, k in enumerate(np.round(P / 1e-6).astype(np.int64))}
    Q, neu = list(P), {}
    for i in np.unique(T1):
        k = tuple(np.round(P[i] * [-1, 1, 1] / 1e-6).astype(np.int64))
        if k not in nr:
            nr[k] = len(Q)
            Q.append(P[i] * [-1, 1, 1])
        neu[i] = nr[k]
    T2 = np.vectorize(neu.get)(T1)[:, ::-1]
    _neu(ob, np.array(Q), np.concatenate([T, T2]), np.concatenate([U, U1[:, ::-1]]), np.r_[np.zeros(len(T), int), np.ones(len(T2), int)])
    return ob


STREIFEN = 6.5        # halbe Breite des Mittelstreifens mit eigener Wolle links und rechts (cm)


def _mittelstreifen(ob, stuecke, saat):
    """Über Scheitel, Rücken, Kruppe, Kehle und Brust die rechte Seite schon jetzt anfügen, damit sie ein eigenes Bild bekommt
    (sonst sieht man dort das Spiegeln als Mittelnaht). Liefert die Nummer des Bildstücks je Dreieck."""
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    m = P[T].mean(1) / CM
    n = _fl_norm(ob)
    bauch = (n[:, 2] < -0.45) & (m[:, 1] > -31)
    kopf = (welt_zu_kopf(m)[:, 1] > -5) & (m[:, 1] < -40)
    st = (m[:, 0] < np.where(kopf, 99, STREIFEN)) & ~bauch
    vorn = n[:, 1] * 0.8 - n[:, 2] * 0.6 < 0                                # Kehle/Brust oder Nacken/Rücken?
    vorn = np.where(m[:, 1] > -20, False, n[:, 1] - 0.4 * n[:, 2] < -0.2) & ~kopf
    lab = np.full(len(T), -1)
    lab[st & vorn] = 0
    lab[st & ~vorn & (m[:, 1] <= -24) & ~kopf] = 1
    lab[st & ~vorn & (m[:, 1] > -24)] = 2
    lab[st & ~vorn & (n[:, 1] > 0.62) & (m[:, 1] > 24)] = 3
    lab[kopf & st] = 4
    lab[~st] = 5 + netz.stuecke_auto(ob, stuecke, saat=saat, nur=~st)
    q = np.nonzero(st)[0]
    Q, neu = list(P), {}
    for i in np.unique(T[q]):
        if P[i, 0] == 0:
            neu[i] = i
        else:
            neu[i] = len(Q)
            Q.append(P[i] * [-1, 1, 1])
    T2 = np.vectorize(neu.get)(T[q])[:, ::-1]
    _neu(ob, np.array(Q), np.concatenate([T, T2]))
    ob['paar'] = [int(i) for i in q]
    return np.r_[lab, lab[q]], len(q)


def _massstab(ob, faktor):
    """Abwicklung auf festen Maßstab bringen (Bildlänge je Modelleinheit), damit Teile untereinander stimmen."""
    U = netz._uv(ob.data)
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    x = P[T]
    a3 = np.linalg.norm(np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), axis=1).sum() / 2
    U *= np.sqrt(a3 / netz._fl(U.reshape(-1, 3, 2))) * faktor
    ob.data.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())


def vlies_huelle(grund, straehnen, ziel):
    """Äußere Hülle der Wolle: alle Strähnen zu einer Haut verschmolzen, geglättet, verkleinert. Große Büschel bleiben."""
    a, b = szene.kopie(grund, 'vlies_leicht'), szene.kopie(straehnen, 'tmp')
    szene.verbinden([a, b], 'vlies_leicht')
    netz.voxel(a, 0.62 * CM)
    # lose Krümel weg
    bm = bmesh.new()
    bm.from_mesh(a.data)
    inseln, offen = [], set(bm.verts)
    while offen:
        s = [offen.pop()]
        t = []
        while s:
            v = s.pop()
            t.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in offen:
                    offen.discard(w)
                    s.append(w)
        inseln.append(t)
    inseln.sort(key=len)
    for t in inseln[:-1]:
        bmesh.ops.delete(bm, geom=t, context='VERTS')
    bm.to_mesh(a.data)
    bm.free()
    # Beulen kleiner als die späteren Dreiecke (etwa 4 cm) müssen weg, sonst entstehen spitze Falten; sie kommen als Bild zurück
    vor = np.linalg.norm(szene.punkte(a).max(0) - szene.punkte(a).min(0))
    sk.glaetten(a, 18, 0.6, formtreu=False)
    netz.voxel(a, 0.9 * CM)                                               # schließt enge Spalten
    sk.glaetten(a, 5, 0.6, formtreu=False)
    P = szene.punkte(a)
    sk.glaetten(a, 6, 0.6, formtreu=False)                                # Unterkante ruhiger: keine Zapfen am Bauch
    w = sk.weich(P[:, 2] / CM, 42, 33)[:, None]
    szene.setze_punkte(a, P * (1 - w) + szene.punkte(a) * w)
    print(f'Hülle geglättet, Größe {vor / CM:.1f} → {np.linalg.norm(np.ptp(szene.punkte(a), axis=0)) / CM:.1f} cm', flush=True)
    _halb(a)
    P = szene.punkte(a) / CM
    q = welt_zu_kopf(P)
    kopfrand = sk.weich(q[:, 1], -9, -3) * (P[:, 1] < -38)
    unten = sk.weich(P[:, 2], 38, 33)
    netz.verkleinern(a, ziel // 2, wichtig=np.maximum.reduce([kopfrand, 0.25 * unten]), entspannen=1)
    P = szene.punkte(a)
    P[np.abs(P[:, 0]) < 0.0015, 0] = 0
    szene.setze_punkte(a, P)
    return a


def ungleich(ob, hub=1.0):
    """Beulen, die links und rechts verschieden sind – sonst sähe man dem Vlies von oben das Spiegeln an."""
    P, N = szene.punkte(ob) / CM, szene.normalen(ob)
    q = welt_zu_kopf(P)
    ruhig = sk.weich(q[:, 1], -6, 0) * (P[:, 1] < -41)
    h = 0.9 * sk.rauschen(P, 0.065, 1, 71) + 0.45 * sk.rauschen(P, 0.13, 1, 72)
    szene.setze_punkte(ob, (P + N * (hub * h * (1 - 0.7 * ruhig))[:, None]) * CM)


def ohr_leicht(nl=6, nb=8):
    """Ohr mit wenigen Ringen aus derselben Formel."""
    R = ohr_punkte(60, 64)
    il = np.round(np.interp(np.linspace(0, 1, nl), [0, 1], [0, 59]) ** 1.0).astype(int)
    il[-1] = 57
    halb = nb // 2
    ib = np.round(np.linspace(0, 31, halb)).astype(int)
    ib = np.r_[ib, 63 - ib[::-1]]
    K = kopf_zu_welt(R[il][:, ib].reshape(-1, 3)).reshape(nl, nb, 3) * CM
    return f.aussen_richten(f.ringe('ohr_leicht', K, geschlossen_oben=True))


def kopf_leicht(ziel, ohr=(6, 8), auge=(4, 4)):
    """Linke Kopfhälfte samt Ohr, abgewickelt. auge = (Punkte oben, unten) der Lidkante; None = Auge nur im Bild (Fern-Fassung)."""
    k = netz_cm(in_welt(kopf_form(True)), 'kopf_leicht', 0.2, True)
    _halb(k)
    q = welt_zu_kopf(szene.punkte(k) / CM)
    a = np.linalg.norm((q - AUGE) / [2, 2.4, 2.2], axis=1)
    m = np.linalg.norm((q - [1.2, 23.6, -4.5]) / [3, 3.2, 3.6], axis=1)
    w = np.maximum.reduce([0.85 * sk.weich(a, 1.25, 0.7), 0.85 * sk.weich(m, 1.2, 0.5), 0.25 * sk.weich(q[:, 1], 5, 9)])
    netz.verkleinern(k, ziel, wichtig=w, entspannen=0)
    P = szene.punkte(k)
    P[np.abs(P[:, 0]) < 0.0006, 0] = 0
    szene.setze_punkte(k, P)
    q = welt_zu_kopf(szene.punkte(k) / CM)
    _weg(k, q[:, 1] < -0.5)                                              # steckt tief in der Halswolle
    if auge:
        k = _auge_einsetzen(k, *auge)
    netz.abwickeln(k, np.zeros(len(szene.dreiecke(k)), int), versteckt=(0, 1, 0))
    if auge:                                                             # die Lidspalte war nur zum Abwickeln geschlossen
        P, T, U = szene.punkte(k), szene.dreiecke(k), netz._uv(k.data).reshape(-1, 3, 2)
        z = np.argmin(np.linalg.norm(welt_zu_kopf(P / CM) - AUGE, axis=1))
        w = (T != z).all(1)
        i, T = np.unique(T[w], return_inverse=True)
        _neu(k, P[i], T.reshape(-1, 3), U[w])
    _massstab(k, 1)
    o = ohr_leicht(*ohr)
    szene.anwenden(o, 'TRIANGULATE', min_vertices=4)
    n = _fl_norm(o)
    netz.abwickeln(o, (n @ v3(0.10, -0.80, -0.59) > 0.05).astype(int))
    _massstab(o, 0.85)
    return szene.verbinden([k, o], 'kopf_leicht')


def _aussen(form, U):
    """Äußerster Punkt (x) der Oberfläche an den Stellen (u, w), Kopf-Achsen."""
    x = np.linspace(2.0, 7.5, 500)
    aus = []
    for u, w in U:
        d = form.f(np.stack([x, np.full(500, u), np.full(500, w)], 1))
        i = np.nonzero(d < 0)[0]
        aus.append(x[i[-1]] if len(i) else 2.0)
    return np.array(aus)


def _auge_einsetzen(k, oben, unten):
    """Rund ums Auge das Kopfnetz durch saubere Ringe ersetzen: Lidkante, Lidfalte, Augenbogen – fest mit der Kopfhaut verbunden.
    So kann das Oberlid beim Blinzeln nicht aufreißen. Die Öffnung bleibt zunächst mit einem Mittelpunkt geschlossen (Abwickeln)."""
    form = kopf_form(True)
    P, T = welt_zu_kopf(szene.punkte(k) / CM), szene.dreiecke(k)
    K = lidkante(oben, unten)
    m = K.mean(0)
    n = len(K)
    d = K - m
    r = np.linalg.norm(d, axis=1)[:, None]
    ringe = [K, K + d / r * 0.42, K + d / r * 1.02]
    R = [np.c_[_aussen(form, q), q][:, [0, 1, 2]] for q in ringe]
    R[0][:, 0] = np.maximum(R[0][:, 0], 0) - 0.06                          # Lidkante liegt am Augapfel an
    R[1][:, 0] += 0.05                                                      # Lidfalte: leichter Wulst
    # Dreiecke des Kopfes löschen, die in den Augenbereich ragen
    v = P[:, 1:] - m
    w = np.arctan2(v[:, 1], v[:, 0])
    dA = R[2][:, 1:] - m
    wa = np.arctan2(dA[:, 1], dA[:, 0])
    o = np.argsort(wa)
    grenz = np.interp(w, np.r_[wa[o] - 2 * np.pi, wa[o], wa[o] + 2 * np.pi], np.tile(np.linalg.norm(dA, axis=1)[o], 3))
    tief = np.interp(w, np.r_[wa[o] - 2 * np.pi, wa[o], wa[o] + 2 * np.pi], np.tile(R[2][o, 0], 3))
    drin = (np.linalg.norm(v, axis=1) < grenz + 0.35) & (P[:, 0] > tief - 0.7)
    T = T[~drin[T].any(1)]
    # Randschleife des Lochs: so lange Dreiecke an Engstellen wegnehmen, bis der Rand eine einfache Schleife ist
    for _ in range(12):
        e = {(a, b) for t in T.tolist() for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
        rand = {}
        for a, b in e:
            if (b, a) not in e:
                rand.setdefault(a, []).append(b)
        loch = None
        for s in sorted(rand, key=lambda i: np.linalg.norm(P[i] - AUGE)):
            weg_, a = [s], s
            while a in rand and len(weg_) < 80:
                a = rand[a][0]
                if a == s:
                    break
                weg_.append(a)
            if a == s and len(weg_) > 5 and len(set(weg_)) == len(weg_):
                loch = weg_
                break
        eng = [a for a in (loch or []) if len(rand[a]) > 1]
        if loch and not eng:
            break
        T = T[~np.isin(T, eng or [s]).any(1)]
    V = np.concatenate([P, *R, [[AUGE[0] + 1.9, *m]]])
    i0 = len(P)
    F_ = []
    ring = [[i0 + r_ * n + j for j in range(n)] for r_ in range(3)]
    for q in range(2):
        for j in range(n):
            a, b, c, d_ = ring[q][j], ring[q][(j + 1) % n], ring[q + 1][(j + 1) % n], ring[q + 1][j]
            F_ += [(a, b, c), (a, c, d_)]
    F_ += [(ring[0][(j + 1) % n], ring[0][j], len(V) - 1) for j in range(n)]
    # Zwischen Außenring und Lochrand sauber in der Seitenansicht vernetzen
    from mathutils.geometry import delaunay_2d_cdt
    ix = ring[2] + loch
    nr, nl = len(ring[2]), len(loch)
    ka = [(i, (i + 1) % nr) for i in range(nr)] + [(nr + i, nr + (i + 1) % nl) for i in range(nl)]
    nn = np.cross(R[2], np.roll(R[2], -1, 0)).sum(0)                       # Blick senkrecht auf das Auge
    nn *= np.sign(nn[0]) / np.linalg.norm(nn)
    e1 = np.cross([0, 0, 1], nn)
    e1 /= np.linalg.norm(e1)
    E = V @ np.stack([e1, np.cross(nn, e1)], 1)
    pt, _, fl, orig, _, _ = delaunay_2d_cdt([tuple(E[i]) for i in ix], ka, [], 0, 1e-7)
    if len(pt) != len(ix):
        raise RuntimeError('Auge: Lochrand kreuzt den Lidring')

    def drin_(c, poly):                                                    # liegt der Punkt im Vieleck?
        a, b = poly, np.roll(poly, -1, 0)
        h = (a[:, 1] > c[1]) != (b[:, 1] > c[1])
        return (h & (c[0] < a[:, 0] + (c[1] - a[:, 1]) / np.where(h, b[:, 1] - a[:, 1], 1) * (b[:, 0] - a[:, 0]))).sum() % 2 == 1
    for t_ in fl:
        c = np.mean([E[ix[orig[i][0]]] for i in t_], 0)
        if drin_(c, E[loch]) and not drin_(c, E[ring[2]]):
            F_.append(tuple(ix[orig[i][0]] for i in t_))
    F_ = np.array(F_)
    X = V[F_]
    nx = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]) @ nn
    nx = nx * np.sign(np.linalg.det(KM))                                   # Kopf-Achsen sind gespiegelt: Umlaufsinn in der Welt zählt
    F_[nx < 0] = F_[nx < 0][:, ::-1]                                       # alles zeigt nach außen
    T = np.concatenate([T, F_])
    i, T = np.unique(T, return_inverse=True)
    return _neu(k, kopf_zu_welt(V[i]) * CM, T.reshape(-1, 3))


def augapfel():
    """Linker Augapfel: flache Schale hinter der Lidspalte, abgewickelt."""
    z = AUGE - [0.30, 0, 0]                                                # etwas tiefer als die Lider, damit nichts durchstößt
    R = [z + [1.62, 0.05, 0.0]]
    for r, n in ((0.55, 8), (1.0, 8)):
        w = (np.arange(n) + (0.5 if r < 1 else 0)) * 2 * np.pi / n
        p, q = 1.98 * r * np.cos(w), 1.34 * r * np.sin(w)
        x = 1.62 * np.sqrt(np.maximum(1 - (p / 2.45) ** 2 - (q / 1.80) ** 2, 0.02))
        c, s = np.cos(LID_NEIG), np.sin(LID_NEIG)
        R += list(z + np.stack([x, c * p + s * q, -s * p + c * q], 1))
    F_ = [(0, 1 + j, 1 + (j + 1) % 8) for j in range(8)]
    for j in range(8):
        a, b, c, d = 1 + j, 1 + (j + 1) % 8, 9 + j, 9 + (j + 1) % 8
        F_ += [(a, d, b), (a, c, d)]
    F_ = np.array(F_)
    o = szene.netz('auge_leicht', kopf_zu_welt(np.array(R)) * CM, F_)
    if (_fl_norm(o) @ KM[0]).sum() < 0:
        o.data.flip_normals()
    netz.abwickeln(o, np.zeros(len(F_), int))
    _massstab(o, 1)
    P = szene.punkte(o)
    P[-8:] -= kopf_zu_welt(np.array([[0.2, 0, 0]])) * CM - kopf_zu_welt(np.zeros((1, 3))) * CM      # Rand unter die Lider gedrückt
    szene.setze_punkte(o, P)
    return o


def _lidrand(k):
    """Schmaler dunkler Streifen von der Lidkante nach innen: So sieht man schräg von der Seite nicht zwischen Lid und Augapfel durch."""
    P, T, U = szene.punkte(k), szene.dreiecke(k), netz._uv(k.data).reshape(-1, 3, 2)
    q = welt_zu_kopf(P / CM)
    e = {(int(t[a]), int(t[(a + 1) % 3])): (i, a) for i, t in enumerate(T) for a in range(3)}
    Q, F_, W = [], [], []
    for (a, b), (i, j) in e.items():
        s = np.sign(q[a, 0])
        z = AUGE * [s, 1, 1]
        if (b, a) in e or np.linalg.norm(q[a] - z) > 2.8 or np.linalg.norm(q[b] - z) > 2.8:
            continue
        innen = [z + (q[c] - z) * [1, 1.06, 1.06] - [s * 0.9, 0, 0] for c in (a, b)]
        n = len(P) + len(Q)
        Q += [P[a], P[b], *(kopf_zu_welt(np.array(innen)) * CM)]
        ua, ub = U[i, j], U[i, (j + 1) % 3]
        rein = (U[i, (j + 2) % 3] - (ua + ub) / 2) * 0.12                   # Farbe der dunklen Lidkante
        F_ += [(n + 1, n, n + 2), (n + 1, n + 2, n + 3)]
        W += [(ub, ua, ua + rein), (ub, ua + rein, ub + rein)]
    _neu(k, np.concatenate([P, Q]), np.concatenate([T, F_]), np.concatenate([U, W]))
    print(f'Lidrand: {len(F_)} Dreiecke', flush=True)


def _fl_norm(ob):
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    x = P[T]
    n = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-12)


# Ringe der leichten Beine: (hinten y, Höhe z, Neigung der Ringebene in Grad, größter Halbmesser). Neigung + = vorn höher.
RINGE_V = [(-23.7, 0.0, 0, 4.5), (-23.4, 2.6, 8, 4.3), (-22.8, 4.3, 16, 3.6), (-21.9, 6.0, 22, 3.0), (-20.95, 7.3, 14, 3.2), (-20.6, 8.4, 7, 3.2), (-20.5, 9.3, 2, 3.2), (-20.7, 11.6, 0, 3.0),
           (-21.1, 15.4, 0, 3.0), (-21.5, 18.2, 0, 3.4), (-21.6, 19.9, 0, 3.6), (-21.6, 21.8, 0, 3.8), (-21.3, 24.0, -4, 3.8), (-21.0, 28.5, -4, 5.0), (-20.6, 36.5, -18, 6.5)]
RINGE_H = [(25.5, 0.0, 0, 4.5), (25.8, 2.6, 8, 4.3), (26.4, 4.3, 16, 3.6), (27.3, 6.1, 22, 3.0), (28.2, 7.4, 14, 3.2), (28.55, 8.6, 7, 3.2), (28.7, 9.5, 2, 3.2), (28.9, 11.8, 0, 3.1), (29.5, 16.0, 0, 3.1),
           (30.2, 19.8, 0, 3.5), (30.8, 22.2, -8, 4.0), (31.1, 24.2, -18, 4.2), (31.2, 26.2, -28, 4.6), (28.6, 28.6, -42, 4.6), (24.6, 31.8, -44, 6.0), (19.0, 36.0, -32, 9.0)]


def _strahl(form, m, d, weit, letzter=False):
    """Von außen nach innen: wo trifft der Strahl m + r·d die Oberfläche?"""
    r = np.linspace(0, 1, 160)[None] * weit
    X = m[None, None] + d[:, None] * r[..., None]
    F = form.f(X.reshape(-1, 3)).reshape(len(d), -1)
    aus = np.empty(len(d))
    for i in range(len(d)):
        # erster Austritt von innen her (so stört kein Nachbarteil weiter außen)
        frei = np.nonzero(F[i] > 0)[0]
        j = frei[0] if len(frei) else 159
        if letzter:  # am Paarhuf und an der Ferse zählt der äußerste Punkt
            j = min((np.nonzero(F[i] <= 0)[0].max() if (F[i] <= 0).any() else 0) + 1, 159)
        j = max(j, 1)
        a, b = F[i, j - 1], F[i, j]
        aus[i] = r[0, j - 1] + (r[0, j] - r[0, j - 1]) * (np.clip(-a / (b - a), 0, 1) if b > a else 0)
    return aus


def bein_leicht(k, punkte=10, nur=None):
    """Linkes Bein aus sauberen Ringen, die auf der feinen Form abgetastet werden: Huf, Kronrand, Fessel, Röhre,
    Gelenk, Unterarm/Unterschenkel. Oben offen (steckt in der Wolle), unten eine flache Sohle."""
    haut, huf = (vorderbein if k == 'v' else hinterbein)(True)
    form = haut.plus(huf, 0.12)
    R = RINGE_V if k == 'v' else RINGE_H
    if nur is not None:
        R = [R[i] for i in nur[k]]
    x0 = (VORN if k == 'v' else HINTEN)[-1][0]
    # Winkel: vorn, seitlich und hinten etwas dichter, damit der Huf kantig bleibt; Naht innen
    w = (np.arange(punkte) + 0.5) * 2 * np.pi / punkte
    w = w - np.pi                                                          # 0 = außen, ±180° = innen
    ring_ = []
    for i, (y, z, n, weit) in enumerate(R):
        a = np.radians(n)
        q = v3(0, -np.cos(a), np.sin(a))                                   # nach vorn, in der Ringebene
        d = np.cos(w)[:, None] * v3(1, 0, 0) + np.sin(w)[:, None] * q
        x = x0 if z < 26 else np.interp(z, [26, 37, 43], [x0, x0 + (0.6 if k == 'v' else 2.0), x0 + (1.0 if k == 'v' else 2.0)])
        m = v3(x, y, max(z, 0.45))
        r = _strahl(form, m, d, weit, z < 7 or 25 < z < 27) / np.cos(np.pi / punkte) ** 0.5     # Vieleck etwas größer als der Kreis
        P = m + d * r[:, None]
        if z == 0:
            P[:, 2] = 0
        ring_.append(P)
    K = np.array(ring_)
    nl, nb = K.shape[:2]
    P = np.concatenate([K.reshape(-1, 3), [K[0].mean(0) * [1, 1, 0]]])
    # Abwicklung: ein gerader Streifen, Breite = Umfang (gemittelt), Länge = echte Länge
    um = np.linalg.norm(np.roll(K, -1, 1) - K, axis=2)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=2).mean(1))]
    U_ = np.concatenate([np.zeros((nl, 1)), np.cumsum(um, 1)], 1)
    U_ = U_ - U_[:, -1:] / 2
    U_ = U_ * (0.5 + 0.5 * U_[:, -1].mean() / U_[:, -1])[:, None] if False else U_
    fl, uv = [], []
    for i in range(nl - 1):
        for j in range(nb):
            j2 = (j + 1) % nb
            q = [(i, j, j), (i, j2, j + 1), (i + 1, j2, j + 1), (i + 1, j, j)]
            tri = ((0, 1, 2), (0, 2, 3)) if np.linalg.norm(K[i, j] - K[i + 1, j2]) < np.linalg.norm(K[i, j2] - K[i + 1, j]) else ((0, 1, 3), (1, 2, 3))
            for t in tri:
                t = t[::-1]
                fl.append([q[c][0] * nb + q[c][1] for c in t])
                uv += [(U_[q[c][0], q[c][2]], L[q[c][0]]) for c in t]
    for j in range(nb):                                                    # Sohle
        j2 = (j + 1) % nb
        fl.append([nl * nb, j, j2])
        uv += [((U_[0, j] + U_[0, j + 1]) / 2, -1.2), (U_[0, j], 0), (U_[0, j + 1], 0)]
    o = szene.netz(f'bein_{k}_leicht', P * CM, np.array(fl), uv=None)
    if not o.data.uv_layers:
        o.data.uv_layers.new(name='UV')
    o.data.uv_layers.active.uv.foreach_set('vector', np.array(uv, np.float32).ravel())
    if _raumteil(o) < 0:
        raise RuntimeError('Bein: Flächen zeigen nach innen')
    o.data.shade_smooth()
    _massstab(o, 1)
    return o


def _raumteil(ob):
    """Positiv, wenn die Flächen am unteren Bein nach außen zeigen."""
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    x = P[T]
    x = x[(x[:, :, 2] < 15 * CM).all(1)]
    n = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
    return float((n[:, 0] * (x.mean(1)[:, 0] - x.mean((0, 1))[0])).sum())


def _nur_links_im_bild(ob, name):
    """Kopie zum Backen: Die rechte Seite rückt aus dem Bild, sonst würden beide Seiten auf dieselbe Stelle gebacken."""
    b = szene.kopie(ob, name)
    U = netz._uv(b.data).reshape(-1, 3, 2)
    g = np.empty(len(U), np.int32)
    b.data.attributes['gespiegelt'].data.foreach_get('value', g)
    U[g > 0] += 4.0
    b.data.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())
    return b


def schwanz_leicht(ringe=8, ecken=8):
    """Wollschwanz als Rohr, unten zu einer flachen Spitze geschlossen, abgewickelt mit der Naht vorn (zum Körper hin)."""
    G = schwanz_rohr(ringe, ecken, 1.06, bis=0.97, von=0.05)
    M = G.mean(1, keepdims=True)
    G = M + (G - M) * (1 + 0.55 * sk.rauschen(G.reshape(-1, 3), 0.16, 1, 77).reshape(ringe, ecken, 1))      # Büschel statt glattem Rohr
    G[:, :, 1] = np.where(G[:, :, 1] < M[:, :, 1], M[:, :, 1] + (G[:, :, 1] - M[:, :, 1]) * 0.8, G[:, :, 1])
    # Abwicklung: gerader Streifen, Naht vorn am Körper (Ecke 0)
    um = np.linalg.norm(np.roll(G, -1, 1) - G, axis=2)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G.mean(1), axis=0), axis=1))]
    B = np.concatenate([np.zeros((ringe, 1)), np.cumsum(um, 1)], 1)
    B = (B - B[:, -1:] / 2) * (0.5 + 0.5 * B[:, -1].mean() / B[:, -1:])
    fl, uv = [], []
    for i in range(ringe - 1):
        for j in range(ecken):
            j2 = (j + 1) % ecken
            q = [(i, j, j), (i, j2, j + 1), (i + 1, j2, j + 1), (i + 1, j, j)]
            kurz = np.linalg.norm(G[i, j] - G[i + 1, j2]) < np.linalg.norm(G[i, j2] - G[i + 1, j])
            for t in ((0, 1, 2), (0, 2, 3)) if kurz else ((0, 1, 3), (1, 2, 3)):
                fl.append([q[c][0] * ecken + q[c][1] for c in t])
                uv.append([(B[q[c][0], q[c][2]], -L[q[c][0]]) for c in t])
    P = np.concatenate([G.reshape(-1, 3), [G[-1].mean(0) + (G[-1].mean(0) - G[-2].mean(0)) * 0.25]])
    for j in range(ecken):                                                  # Spitze
        fl.append([(ringe - 1) * ecken + j, (ringe - 1) * ecken + (j + 1) % ecken, len(P) - 1])
        uv.append([(B[-1, j], -L[-1]), (B[-1, j + 1], -L[-1]), ((B[-1, j] + B[-1, j + 1]) / 2, -L[-1] - 1.5)])
    fl, uv = np.array(fl), np.array(uv)
    X = P[fl]
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    if (n * (X.mean(1) - P.mean(0))).sum() < 0:
        fl, uv = fl[:, ::-1], uv[:, ::-1]
    o = szene.netz('schwanz_leicht', P * CM, fl)
    o.data.uv_layers.new(name='UV')
    o.data.uv_layers.active.uv.foreach_set('vector', uv.astype(np.float32).ravel())
    o.data.shade_smooth()
    _massstab(o, 1)
    return o


SAUM_TEILE = 10


def zipfel_tafel():
    """Rechtecke über der fein modellierten Vorlage (Saumband und Locken): zum Backen und für die Bildausschnitte."""
    import vlies as vl
    P, F_ = [], []
    for x0, x1, l in [(0.0, vl.FRANSE_B, vl.FRANSE_L)] + [(vl.LOCKE_X(k) - vl.LOCKE_B / 2, vl.LOCKE_X(k) + vl.LOCKE_B / 2, vl.LOCKE_L) for k in range(vl.LOCKEN)]:
        i = len(P)
        P += [(x0, -0.3, 1.0), (x1, -0.3, 1.0), (x1, l - 0.3, 1.0), (x0, l - 0.3, 1.0)]
        F_.append([i, i + 1, i + 2, i + 3])
    o = szene.netz('zipfel_back', (np.array(P) + vl.ZIPFEL_ORT) * CM, np.array(F_))
    szene.anwenden(o, 'TRIANGULATE', min_vertices=4)
    q = szene.punkte(o) / CM - vl.ZIPFEL_ORT
    o.data.uv_layers.new(name='UV')
    o.data.uv_layers.active.uv.foreach_set('vector', (q[szene.ecken_punkte(o.data)][:, :2] * CM).astype(np.float32).ravel())
    return o


def _ausschnitte(tafel):
    """Vier Bildecken je Rechteck (links unten, rechts unten, rechts oben, links oben); Nummer 0 = Saumband, danach die Locken."""
    U, e = netz._uv(tafel.data), szene.ecken_punkte(tafel.data)
    A = np.zeros((len(tafel.data.vertices), 2))
    A[e] = U
    return A.reshape(-1, 4, 2)


class _Blaetter:
    """Sammelt Saum und Locken: Punkte, Dreiecke, Bildlage, Normalen und die Stelle der Hülle, an der sie hängen."""

    def __init__(self):
        self.V, self.F, self.UV, self.N, self.A, self.O, self.K = [], [], [], [], [], [], []

    def bahn(self, reihen, uv, normale, ansatz, huelle_uv, knochen):
        """reihen: (Reihen × Spalten × 3); uv dazu; übrige Angaben je Spalte."""
        R, U = np.asarray(reihen), np.asarray(uv)
        a, b = R.shape[:2]
        i0 = len(self.V)
        for i in range(a):
            for j in range(b):
                self.V.append(R[i, j]); self.UV.append(U[i, j])
                self.N.append(normale[i][j]); self.A.append(ansatz[j]); self.O.append(huelle_uv[j]); self.K.append(knochen)
        for i in range(a - 1):
            for j in range(b - 1):
                p, q, r, s = i0 + i * b + j, i0 + i * b + j + 1, i0 + (i + 1) * b + j + 1, i0 + (i + 1) * b + j
                m = np.cross(self.V[q] - self.V[p], self.V[s] - self.V[p]) + np.cross(self.V[s] - self.V[r], self.V[q] - self.V[r])
                tri = [(p, q, r), (p, r, s)] if (i + j) % 2 else [(p, q, s), (q, r, s)]
                self.F += tri if m @ np.asarray(normale[i][j]) > 0 else [x[::-1] for x in tri]


def _huelle(v):
    """Abfrage auf der fertigen Hülle: nächster Punkt oder Strahl → (Punkt, Normale, Bildlage) in cm."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    P, T, N = szene.punkte(v) / CM, szene.dreiecke(v), szene.normalen(v)
    U = netz._uv(v.data).reshape(-1, 3, 2)
    baum = BVHTree.FromPolygons(P.tolist(), T.tolist())

    def fertig(o, f_):
        if o is None:
            return None
        b = skelett._bary(np.array(o), P[T[f_]])
        n = b @ N[T[f_]]
        return np.array(o), n / np.linalg.norm(n), b @ U[f_]
    return (lambda p: fertig(*[baum.find_nearest(Vector(p))[i] for i in (0, 2)])), (lambda p, d: fertig(*[baum.ray_cast(Vector(p), Vector(d))[i] for i in (0, 2)]))


def _saum(B, v, tafel, stationen):
    """Ein zusammenhängendes Band aus Fransen rund um den Bauch: steckt oben in der Hülle, unten hängen die Lockenspitzen frei."""
    naechst, strahl = _huelle(v)
    A = _ausschnitte(tafel)[0]
    rng = np.random.default_rng(3)
    # Laufweite: Für jede Richtung die Unterkante der Hülle suchen – dort, wo sie nach unten wegkippt
    w = np.linspace(0, 2 * np.pi, 361)[:-1]
    kante = []
    for a in w:
        c = v3(0, np.clip(2.0 + 40 * np.sin(a), -22, 24), 0)
        d = v3(np.cos(a), np.sin(a) if abs(np.sin(a)) > 0.3 else np.sin(a) * 0.6, 0)
        d /= np.linalg.norm(d)
        best = None
        for z in np.arange(30.0, 46.0, 0.5):
            h = strahl(c + d * 60 + [0, 0, z], -d)
            if h and h[1][2] > -0.80:
                best = h
                break
        kante.append(best)
    P = np.array([k[0] for k in kante])
    from scipy.ndimage import gaussian_filter1d as gl
    P = gl(P, 6, axis=0, mode='wrap')
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]
    s = np.linspace(0, l[-1], stationen + 1)
    Q = np.stack([np.interp(s, l, np.r_[P, P[:1]][:, i]) for i in range(3)], 1)
    H = [naechst(q) for q in Q]
    p, n, uv = (np.array([h[i] for h in H]) for i in range(3))
    waag = n * [1, 1, 0]
    waag /= np.linalg.norm(waag, axis=1)[:, None]
    zack = rng.normal(size=(stationen + 1, 2)) * [0.45, 0.7]
    zack[-1] = zack[0]
    tief = 0.5 + 0.5 * np.clip(sk.rauschen(p, 0.075, 2, 19) * 1.6, -1, 1)   # mal hängen die Locken weit heraus, mal kaum
    r0 = p - n * 0.9 + [0, 0, 1.2]
    r1 = p + waag * 0.15 + np.c_[0 * s, 0 * s, -1.4 + zack[:, 0]]
    r2 = p - waag * 0.75 + np.c_[0 * s, 0 * s, -3.6 - 2.2 * tief + zack[:, 1]]
    # Bildlage läuft hin und zurück (kein Sprung)
    lauf = np.arange(stationen + 1) / 9.0                                   # Umkehr genau auf einer Reihe, sonst wird das Bild dort gedehnt
    f_ = 1 - np.abs(1 - np.mod(lauf, 2))
    U = [[A[0] + (A[1] - A[0]) * x + (A[3] - A[0]) * h for x in f_] for h in (0.02, 0.42, 0.98)]
    N = [n, n * 0.8 + waag * 0.3, n * 0.6 + waag * 0.5]                     # Licht wie auf der Hülle daneben, sonst leuchtet der Saum
    N = [x / np.linalg.norm(x, axis=1)[:, None] for x in N]
    B.bahn([r0, r1, r2], U, N, p, uv, '')
    print(f'Saum: {l[-1]:.0f} cm, {stationen} Teile', flush=True)


def _locke(B, wurzel, richt, normale, laenge, tafel, nr, ansatz, uv, knochen='', reihen=3, biegen=0.35, spiegel=False, breite=None):
    """Eine einzelne spitze Locke, die sich der Oberfläche anschmiegt."""
    import vlies as vl
    A = _ausschnitte(tafel)[1 + nr % vl.LOCKEN]
    lu, ru, ro, lo = A[[1, 0, 3, 2]] if spiegel else A
    a, n = np.asarray(richt, float), np.asarray(normale, float)
    q = np.cross(a, n)
    q /= np.linalg.norm(q)
    br = (breite or vl.LOCKE_B * laenge / vl.LOCKE_L) / 2
    R, U, N, p = [], [], [], np.asarray(wurzel, float)
    for i in range(reihen):
        h = i / (reihen - 1)
        R.append([p - q * br, p + q * br])
        U.append([lu + (lo - lu) * h, ru + (ro - ru) * h])
        nn = n + 0.15 * a
        N.append([nn / np.linalg.norm(nn)] * 2)
        p = p + a * laenge / (reihen - 1)
        a2 = a - n * biegen
        a2 /= np.linalg.norm(a2)
        n = n + a * biegen
        n /= np.linalg.norm(n)
        a = a2
    B.bahn(R, U, N, [ansatz] * 2, [uv] * 2, knochen)


def zipfel_setzen(v, tafel, stationen=40, saat=8):
    """Saumband, Stirnlocken, Schwanzspitzen und ein paar anliegende Locken auf Widerrist und Kruppe."""
    B = _Blaetter()
    rng = np.random.default_rng(saat)
    naechst, strahl = _huelle(v)
    _saum(B, v, tafel, stationen)
    n0 = len(B.F)
    # Schopf: Locken entlang der Stirnkante, verschieden lang, flach auf der Stirn auslaufend
    form = in_welt(kopf_form(True))
    T_ = _ausschnitte(tafel)[1:]

    def oben(x, u):
        """Höhe w über der Stelle (x, u): Wolle oder Stirnhaut, was höher liegt; dazu, ob dort Wolle ist."""
        h = strahl(kopf_zu_welt((x, u, 14)), -KW)
        hw = welt_zu_kopf(h[0])[2] if h else -99
        w = np.linspace(9, -4, 131)
        i = np.nonzero(form.f(kopf_zu_welt(np.stack([w * 0 + x, w * 0 + u, w], 1))) < 0)[0]
        kw = w[i[0]] if len(i) else -4
        return max(hw, kw), hw > kw - 0.05
    for i, (x, l, sch) in enumerate(((-3.0, 5.0, 0.30), (-1.9, 7.0, 0.10), (-0.7, 5.6, -0.16), (0.5, 7.6, 0.08), (1.6, 5.4, -0.05), (2.5, 6.6, -0.22), (3.4, 4.6, -0.30))):
        u = next((q for q in np.arange(9.0, -4.0, -0.2) if oben(x, q)[1]), None)
        if u is None:
            continue
        u -= 2.6
        A_ = []
        for k in range(4):
            x_, u_ = x + sch * k * l / 3, u + k * l / 3
            A_.append((x_, u_, oben(x_, u_)[0] + (-0.35, 0.40, 0.42, 0.18)[k]))
        A_ = kopf_zu_welt(np.array(A_))
        h = naechst(A_[0])
        q = kopf_zu_welt((1.0, -sch, 0)) - kopf_zu_welt((0, 0, 0))
        q /= np.linalg.norm(q)
        q = np.sign(q[0]) * q * 1.55
        ecke = T_[i % len(T_)]
        lu, ru, ro, lo = ecke[[1, 0, 3, 2]] if i % 2 else ecke
        B.bahn([[p - q, p + q] for p in A_], [[lu + (lo - lu) * k, ru + (ro - ru) * k] for k in (0.0, 0.34, 0.67, 1.0)],
               [[KW * 0.75 + KU * 0.5 + v3(np.sign(x_) * 0.12 * abs(x), 0, 0)] * 2 for x_ in (x,) * 4], [h[0]] * 2, [h[2]] * 2, 'kopf')
    # Scheitel: ein paar Locken lösen den glatten Umriss der Kopfwolle auf
    for i, (x, u, l) in enumerate(((-2.4, 0.2, 5.2), (0.2, 1.0, 5.6), (2.6, 0.0, 5.2), (-3.4, -3.2, 5.6), (1.0, -3.6, 5.8), (3.8, -3.0, 5.4))):
        h = strahl(kopf_zu_welt((x, u, 14)), -KW)
        if not h:
            continue
        o, n, uv = h
        d = -KU + v3(0.10 * x, 0, 0) + v3(rng.normal() * 0.2, 0, 0)
        d = d - n * (d @ n)
        d /= np.linalg.norm(d)
        a = d * np.cos(0.34) + n * np.sin(0.34)
        _locke(B, o - a * 1.4 - n * 0.3, a, n * np.cos(0.34) - d * np.sin(0.34), l, tafel, i, o, uv, 'kopf', 3, 0.36, i % 2 == 0)
    n1 = len(B.F)
    # Schwanz: Zipfel an Rand und Ende
    G = schwanz_rohr(101, 16, 1.0)
    for i, (s, w, l) in enumerate(((0.80, 1, 6.4), (0.84, 7, 6.0), (0.90, 3, 5.6), (0.92, 5, 6.0), (0.62, 0, 5.4), (0.60, 8, 5.4))):
        j = int(s * 100)
        m = G[j].mean(0)
        p = G[j, w]
        n = (p - m) / np.linalg.norm(p - m)
        d = G[min(j + 6, 100)].mean(0) - G[j - 6].mean(0)
        d /= np.linalg.norm(d)
        blick = v3(0, 1, 0.1) if w in (0, 8) else n                        # Seitenzipfel zeigen ihre Fläche nach hinten
        _locke(B, p - n * 0.6 - d * 0.6, d + n * 0.18, blick, l, tafel, i, p, (0, 0), 'schwanz', 2, 0.12, i % 2 == 1)
    n2 = len(B.F)
    # wenige, fast anliegende Locken dort, wo man den Umriss sieht
    for i, (x, y, l) in enumerate(((2.5, -20, 6.5), (-4.5, -13, 6.5), (3.8, 27, 6.5), (-3.0, 23, 6.8), (-1.0, 32, 6.2), (6.5, 33, 6.2))):
        h = strahl((x, y, 99), (0, 0, -1))
        if not h:
            continue
        o, n, uv = h
        d = v3(np.sign(x) * 0.35 + rng.normal() * 0.15, 0.8, -0.25)
        d = d - n * (d @ n)
        d /= np.linalg.norm(d)
        a = d * np.cos(0.30) + n * np.sin(0.30)
        _locke(B, o - a * 1.4 - n * 0.3, a, n * np.cos(0.30) - d * np.sin(0.30), l, tafel, i, o, uv, '', 3, 0.30, i % 2 == 0)
    V, F_ = np.array(B.V), np.array(B.F)
    o = szene.netz('zipfel_leicht', V * CM, F_)
    o.data.uv_layers.new(name='UV')
    o.data.uv_layers.active.uv.foreach_set('vector', np.array(B.UV)[szene.ecken_punkte(o.data)].astype(np.float32).ravel())
    szene.merkmal(o, 'hnormale', np.array(B.N))
    szene.merkmal(o, 'ansatz', np.array(B.A))
    szene.merkmal(o, 'huelle_uv', np.c_[np.array(B.O), np.array([{'': 0, 'kopf': 1, 'schwanz': 2}[k] for k in B.K])])
    print(f'Dreiecke: Saum {n0}, Stirn {n1 - n0}, Schwanz {n2 - n1}, Rücken {len(F_) - n2}', flush=True)
    return o


def _rechts(ob, name):
    n = szene.kopie(ob, name)
    szene.setze_punkte(n, szene.punkte(n) * [-1, 1, 1])
    n.data.flip_normals()
    return n


def bauen(grund, straehnen, budget=(1400, 370), bein=(10, None), ohr=(6, 8), auge=(4, 4), schw=(8, 8), stuecke=10, rand=4, zipfel=40, kopfwolle=1.35, schaerfe=dict(kopf=1.45, bein=1.1, zipfel=1.5, auge=2.6, schwanz=1.05)):
    """Alle leichten Teile, fertig abgewickelt und gepackt, als Objekte in der Szene:
    vlies_leicht, kopf_leicht, auge_leicht(_r), schwanz_leicht, zipfel_leicht, bein_v/h_leicht(_r) und die Vorlagen *_back."""
    v = vlies_huelle(grund, straehnen, budget[0])
    roh = szene.kopie(v, 'vlies_roh')
    best = None
    for saat in range(4):  # die Aufteilung mit der gleichmäßigsten Schärfe nehmen
        _neu(v, szene.punkte(roh), szene.dreiecke(roh))
        lab, n = _mittelstreifen(v, stuecke, saat + 1)
        netz.abwickeln(v, lab, versteckt=(0, 0, -1))
        g = np.quantile(streckung(v), 0.02)
        if best is None or g > best[0]:
            best = (g, saat + 1)
    _neu(v, szene.punkte(roh), szene.dreiecke(roh))
    szene.loeschen(roh)
    lab, streifen = _mittelstreifen(v, stuecke, best[1])
    netz.abwickeln(v, lab, versteckt=(0, 0, -1))
    streckung(v)
    _massstab(v, 1.0)
    U = netz._uv(v.data).reshape(-1, 3, 2)                                 # Kopfwolle bekommt mehr Bildfläche
    U[lab == 4] = (U[lab == 4] - U[lab == 4].mean((0, 1))) * kopfwolle - 5
    v.data.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())
    k = kopf_leicht(budget[1], ohr, auge)
    _uvfaktor(k, schaerfe['kopf'])
    b = {q: bein_leicht(q, *bein) for q in 'vh'}
    for q in b:
        _uvfaktor(b[q], schaerfe['bein'])
    s = schwanz_leicht(*schw)
    _uvfaktor(s, schaerfe['schwanz'])
    teile = [v, k, b['v'], b['h'], s]
    if auge:
        a = augapfel()
        _uvfaktor(a, schaerfe['auge'])
        teile.append(a)
    if zipfel:
        tafel = zipfel_tafel()
        _uvfaktor(tafel, schaerfe['zipfel'])
        teile.append(tafel)
    voll = netz.packen(teile, rand=rand)
    _spiegel_anfuegen(v, streifen)
    _spiegel_anfuegen(k)
    print(f'Bild zu {voll * 100:.0f} % genutzt; Dreiecke: Vlies {netz.anzahl_dreiecke(v)}, Kopf {netz.anzahl_dreiecke(k)}, Schwanz {netz.anzahl_dreiecke(s)}, Beine {[netz.anzahl_dreiecke(x) for x in b.values()]}', flush=True)
    _nur_links_im_bild(v, 'vlies_back')
    _nur_links_im_bild(k, 'kopf_back')
    ungleich(v)
    if auge:
        _lidrand(k)
    fertig = [v, k, s, *b.values()]
    for q in b:
        fertig.append(_rechts(b[q], b[q].name + '_r'))
    if auge:
        fertig += [a, _rechts(a, 'auge_leicht_r')]
    if zipfel:
        fertig.append(zipfel_setzen(v, tafel, zipfel))
    print('zusammen', sum(netz.anzahl_dreiecke(x) for x in fertig), flush=True)


def streckung(ob, sagen=True):
    """Wie gleichmäßig ist das Bild verteilt? Bildschärfe je Dreieck im Verhältnis zur mittleren (1 = genau gleich)."""
    U = netz._uv(ob.data).reshape(-1, 3, 2)
    P, T = szene.punkte(ob), szene.dreiecke(ob)
    x = P[T]
    a3 = np.linalg.norm(np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), axis=1)
    e, g = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]
    a2 = np.abs(e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0])
    q = np.sqrt(a2 / np.maximum(a3, 1e-12))
    q = q / np.sqrt(a2.sum() / a3.sum())
    if sagen:
        print(f'Schärfe {ob.name}: schwächste {q.min():.2f}, 2 % unter {np.quantile(q, 0.02):.2f}, höchste {q.max():.2f}', flush=True)
    return q


def _uvfaktor(ob, s):
    U = netz._uv(ob.data) * s
    ob.data.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())


# --- Gewichte ---
def bein_gewichte(ob, arm, k, seite):
    """Beine: An jedem Gelenk geht das Gewicht über ein paar Ringe weich vom oberen auf den unteren Knochen über."""
    Q = np.array(VORN[1:] if k == 'v' else HINTEN) * [1 if seite == 'l' else -1, 1, 1]
    namen_ = ('oberarm', 'unterarm', 'roehre', 'huf') if k == 'v' else ('oberschenkel', 'unterschenkel', 'roehre', 'huf')
    weit = (4.0, 2.6, 1.9) if k == 'v' else (4.5, 3.8, 1.9)
    P = szene.punkte(ob) / CM
    N = skelett.namen(arm)
    W = np.zeros((len(P), len(N)))
    rest = np.ones(len(P))
    for i, n in enumerate(namen_):
        s = np.zeros(len(P))
        if i < 3:
            a, b = Q[i + 1] - Q[i], Q[i + 2] - Q[i + 1]
            e = a / np.linalg.norm(a) + b / np.linalg.norm(b)
            t = (P - Q[i + 1]) @ (e / np.linalg.norm(e))
            s = sk.weich(t, -weit[i], weit[i])
        W[:, N.index(f'{n}_{k}{seite}')] = rest * (1 - s)
        rest = rest * s
    skelett.setzen(ob, arm, W)
    skelett.sohle_fest(ob, arm, 4.4 * CM, 7.0 * CM, ('huf_vl', 'huf_vr', 'huf_hl', 'huf_hr'))


def _zipfel_gewichte(z, v, arm):
    """Ein Zipfel bewegt sich als Ganzes mit der Stelle der Hülle, an der er sitzt."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    P, T, W = szene.punkte(v), szene.dreiecke(v), skelett.lesen(v, arm)
    baum = BVHTree.FromPolygons(P.tolist(), T.tolist())
    a = np.empty(len(z.data.vertices) * 4, np.float32)
    z.data.attributes['ansatz'].data.foreach_get('color', a)
    k = np.empty(len(z.data.vertices) * 4, np.float32)
    z.data.attributes['huelle_uv'].data.foreach_get('color', k)
    k = k.reshape(-1, 4)[:, 2].round().astype(int)
    N = skelett.namen(arm)
    G = []
    for q, art in zip(a.reshape(-1, 4)[:, :3] * CM, k):
        if art:                                                             # Stirnlocken am Kopf, Schwanzspitzen am Schwanz
            G.append(np.eye(len(N))[N.index({1: 'kopf', 2: 'schwanz'}[art])])
            continue
        o, _, fl, _ = baum.find_nearest(Vector(q))
        G.append(skelett._bary(np.array(o), P[T[fl]]) @ W[T[fl]])
    skelett.setzen(z, arm, np.array(G))


def _lid_gewicht(q):
    """0..1 je Punkt (Kopf-Achsen, linke Seite): wie weit er beim Blinzeln mitgeht. Jeder Punkt der oberen Lidkante bekommt
    genau das Gewicht, mit dem er auf der Unterkante landet; die Lidfalte geht etwa halb mit, der Augenbogen bleibt."""
    from haut import LID_WINKEL
    d = q - AUGE
    c, s = np.cos(LID_NEIG), np.sin(LID_NEIG)
    p, h = c * d[:, 1] - s * d[:, 2], s * d[:, 1] + c * d[:, 2]
    ab = lidabstand(q)
    w_ = np.radians(LID_WINKEL)
    aus = np.zeros(len(q))
    for i in np.nonzero((ab > -0.05) & (ab < 0.60) & (np.abs(p) < 1.75) & (h > 0.1) & (d[:, 0] > 0.9))[0]:
        g = np.linspace(0, 1, 101)
        o = LID_O[1] + np.sqrt(LID_O[2] ** 2 - (p[i] - LID_O[0]) ** 2)      # Höhe der Oberkante an dieser Stelle
        u = LID_U[1] - np.sqrt(LID_U[2] ** 2 - (p[i] - LID_U[0]) ** 2) - 0.06
        x = np.sqrt(max(d[i, 0] ** 2 + h[i] ** 2 - o ** 2, 0.3))             # Kante, als läge sie auf demselben Bogen
        hoehe = (1 - g) * o + g * (np.cos(w_) * o - np.sin(w_) * x)
        aus[i] = g[np.argmin(np.abs(hoehe - u))] * (1.0 if ab[i] < 0.1 else 0.5)
    aus[(ab >= 0.10) & (ab < 0.60) & (np.abs(p) >= 1.3) & (h > 0.1) & (d[:, 0] > 0.9)] = 0.30              # Lidfalte neben den Augenwinkeln
    return aus


def gewichte(arm):
    """Wärme-Gewichte an einer geschlossenen Stellvertreter-Haut rechnen und auf alle leichten Teile übertragen; Ohren,
    Kiefer, Flanken, Schwanz und Hufe danach von Hand (mit Masken)."""
    O = bpy.data.objects
    v, k = O['vlies_leicht'], O['kopf_leicht']
    h = netz_cm(haut_dick(), 'stellvertreter', 0.8, True)
    sonder = ['lid_l', 'lid_r', 'ohr_l', 'ohr_r', 'kiefer', 'flanke_l', 'flanke_r', 'schwanz']
    W = skelett.gewichte_waerme(h, arm, tuple(sonder))
    N = skelett.namen(arm)
    ix = N.index
    for ob, glatt in ((v, 3), (k, 1)):
        G = skelett.uebertragen(h, ob, arm, W, glatt=glatt)
        P = szene.punkte(ob) / CM
        if ob is k:
            q = welt_zu_kopf(P)
            G[:] = 0
            hals = sk.weich(q[:, 1], 1.5, -4)
            G[:, ix('kopf')] = 1 - hals
            G[:, ix('hals2')] = hals
            kie = sk.weich(q[:, 2] - np.interp(q[:, 1], [4, 12, 18, 25], [-8.8, -7.0, -6.0, -6.1]), 0.35, -0.55) * sk.weich(q[:, 1], 5, 11)
            G = skelett.umlegen(G, arm, ['kopf'], 'kiefer', kie)
            for s, z in ((1, 'l'), (-1, 'r')):
                t = (q[:, 0] * s - OHR[0]) / 10.6
                G = skelett.umlegen(G, arm, ['kopf', 'hals2'], f'ohr_{z}', sk.weich(t, 0.03, 0.22) * sk.weich(np.linalg.norm(q * [s, 1, 1] - AUGE, axis=1), 3.4, 4.6))     # das Auge zuckt nicht mit dem Ohr
                if 'auge_leicht' in O:
                    G = skelett.umlegen(G, arm, ['kopf'], f'lid_{z}', _lid_gewicht(q * [s, 1, 1]) * (q[:, 0] * s > 0))
        elif ob is v:
            # Das Vlies hängt am Rumpf und geht mit den Beinen nur ein Stück mit – sonst zerrt jeder Schritt am Bauch
            for z in 'lr':
                rumpf_v = sk.weich(P[:, 1], -30, -4)[:, None]
                nah = 1 - 0.6 * sk.weich(np.abs(P[:, 1] + 23), 13, 6)      # direkt am Vorderbein geht die Wolle etwas mit
                for n, teil in ((f'huf_v{z}', 1.0), (f'roehre_v{z}', 1.0), (f'unterarm_v{z}', 0.93), (f'oberarm_v{z}', 0.62), (f'schulterblatt_v{z}', 0.25)):
                    G = skelett.umlegen(G, arm, [n], 'ruecken', teil * 0.45 * rumpf_v[:, 0] * nah)
                    G = skelett.umlegen(G, arm, [n], 'brust', teil * nah)
                for n, teil in ((f'huf_h{z}', 1.0), (f'roehre_h{z}', 1.0), (f'unterschenkel_h{z}', 0.90), (f'oberschenkel_h{z}', 0.55)):
                    G = skelett.umlegen(G, arm, [n], 'huefte', teil)
            G = skelett.glaetten(ob, G, 6, 0.5)
            fl = np.linalg.norm((P * [1, 1, 1] - [0, 4, 44]) / [99, 21, 15], axis=1)
            for s, z in ((1, 'l'), (-1, 'r')):
                m = sk.weich(fl, 1.0, 0.15) * sk.weich(P[:, 0] * s, 1.0, 9.0)
                G = skelett.umlegen(G, arm, [x for x in N if x not in sonder], f'flanke_{z}', 0.85 * m)
            q = welt_zu_kopf(P)
            m = sk.weich(q[:, 1], -3.5, 0.5) * (P[:, 1] < -40) * sk.weich(q[:, 2], -13.0, -8.0)
            G = skelett.umlegen(G, arm, ['hals', 'hals2', 'brust'], 'kopf', m)
            # Kehle: weicher Übergang vom Kopf zum Hals, sonst steht beim Grasen ein Wollzipfel ab
            kehle = sk.weich(q[:, 2], -5.0, -9.0) * sk.weich(P[:, 1], -28, -36)
            G = skelett.umlegen(G, arm, ['kopf'], 'hals2', 0.7 * sk.weich(q[:, 2], -8.5, -12.0) * (P[:, 1] < -30))
            G = skelett.glaetten(ob, G, 8, 0.6, kehle)
        skelett.setzen(ob, arm, G)
    for q in 'vh':
        bein_gewichte(O[f'bein_{q}_leicht'], arm, q, 'l')
        bein_gewichte(O[f'bein_{q}_leicht_r'], arm, q, 'r')
    s = O['schwanz_leicht']                                               # oben fest an der Kruppe, darunter ganz am Schwanzknochen
    G = np.zeros((len(s.data.vertices), len(N)))
    t = sk.weich(szene.punkte(s)[:, 2] / CM, 59.5, 54.0)
    G[:, ix('huefte')], G[:, ix('schwanz')] = 1 - t, t
    skelett.setzen(s, arm, G)
    if 'auge_leicht' in O:
        skelett.starr(O['auge_leicht'], arm, 'kopf')
        skelett.starr(O['auge_leicht_r'], arm, 'kopf')
    if 'zipfel_leicht' in O:
        _zipfel_gewichte(O['zipfel_leicht'], v, arm)
    szene.loeschen(h)


def haut_dick():
    """Haut mit halber Wolldicke als geschlossener Körper (Stellvertreter für die Gewichte)."""
    import vlies as vl
    haut = vl.haut_ganz()
    ho = f.vereinen(*[g()[1].gespiegelt() for g in (vorderbein, hinterbein)])
    wolle = vl.grund_form(haut).dicker(-1.0)
    return f.vereinen(haut, ho, wolle, weich=0.6)
