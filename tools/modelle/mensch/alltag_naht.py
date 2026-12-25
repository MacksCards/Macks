"""Kleidung der Alltagsleute, die in Bewegung heil bleibt.

annaehen(…)      Ärmel und Rumpf sind EIN Netz: der Ärmel ist am Armloch Punkt für Punkt festgenäht, dort kann nichts aufreißen.
ober_gewichte(…) Der Stoff geht über die Schulter weg in kleinen Schritten vom Rumpf auf den Arm über.
oeffnen(…)       Zum Backen werden Arme und Beine abgespreizt – Ärmel und Rumpf färben und verschatten sich nicht gegenseitig.
posen_pruefen(…) geht alle Bewegungen durch und drückt das untere Teil dort nach innen, wo es durch das obere stechen würde.
"""
from stoffe import *
import alltag_kleider as kl
from lib import skelett, bewegung as bw

_SIGMA = {}                      # je Oberteil: Punkte und ihr Abstand vom Armloch (− = Rumpf, + = Ärmel)
VON, BIS = -0.060, 0.066         # über diese Strecke (Mensch = 1) wechselt der Stoff vom Rumpf auf den Arm


# --- Vorbereitung der feinen Form ---
def in_form(o, brust=True, hub=0.034):
    """Nach dem Stofffall: Achsel sitzt höher (sonst hängt der Ärmel bis zum Ellenbogen am Rumpf), Naht am Ellenbogen und Druckstellen auf der Brust glatt."""
    g = g_()
    P = szene.punkte(o)
    a = kl.arm_(P, g)
    sk.glaetten(o, 50, 0.6, maske=sk.maske_band(a, 0.80, 1.22, 0.10), formtreu=False)
    if brust:
        X = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        sk.glaetten(o, 120, 0.6, maske=sk.maske_kugel(X, (0.052, -0.095, 0.705), (0.055, 0.060, 0.080), 0.35), formtreu=False)
    sk.ziehen(o, (0.126, -0.008, 0.684), (0.050, 0.095, 0.055), (0, 0, hub), 0.15, spiegeln=True)
    return o


def kappe_rund(o, runden=90, tiefer=0.004):
    """Schulterkappe: rund abfallend statt kastig."""
    P = szene.punkte(o)
    X = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    m = sk.maske_kugel(X, (0.130, -0.004, 0.822), (0.060, 0.065, 0.046), 0.25)
    sk.glaetten(o, runden, 0.6, maske=m, formtreu=False)
    P = szene.punkte(o)
    szene.setze_punkte(o, P - np.array([0, 0, tiefer]) * m[:, None])
    return o


# --- Leichte Form ---
def rumpf_offen(lager, teil, runden=10):
    """Rumpf ohne Ärmel, am Armloch sauber abgeschnitten (ein Stück, keine Splitter)."""
    from teile import groesstes

    def f(haut, aus):
        o = szene.kopie(aus(lager, teil), 'q')
        o.modifiers.clear()
        sk.glaetten(o, runden, 0.6)
        P = szene.punkte(o)
        return groesstes(schneiden(o, kl.armloch(P), 'rumpf'))
    return f


def loecher_zu(o, hoechstens=9):
    """Winzige Löcher im Netz schließen, damit nur die echten Öffnungen bleiben."""
    import bmesh
    from leicht import randwege
    klein = [w[:-1] for w in randwege(o) if w[0] == w[-1] and len(w) <= hoechstens]
    if not klein:
        return
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    for w in klein:
        try:
            bm.faces.new([bm.verts[i] for i in w[::-1]])
        except ValueError:
            pass
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(o.data)
    bm.free()


def nur_loecher(hoechstens=9):
    """Als „annaehen“ für andere Teile (Hose): nur Löcher im Stoff schließen."""
    def f(o, aus):
        loecher_zu(o, hoechstens)
        return o
    return f


def _zunaehen(a, b, wa, wb):
    """Zwei Ringe verschiedener Punktzahl mit Dreiecken verbinden (beide nach Winkel geordnet)."""
    F, i, j, n, m = [], 0, 0, len(a), len(b)
    while i < n or j < m:
        na = wa[i + 1] if i + 1 < n else wa[0] + 2 * np.pi
        nb = wb[j + 1] if j + 1 < m else wb[0] + 2 * np.pi
        if j >= m or (i < n and na <= nb):
            F.append((a[i % n], a[(i + 1) % n], b[j % m]))
            i += 1
        else:
            F.append((a[i % n], b[(j + 1) % m], b[j % m]))
            j += 1
    return F


def annaehen(kz, lager, teil, ab=0.74, zwischen=3, rund=0.004, bund=None):
    """Ärmelringe (aus alltag_kleider.langarm) ab „ab“ übernehmen, dazwischen Ringe auf dem echten Stoff anlegen, alles an den Rumpf nähen."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from leicht import randwege
    from teile import groesstes

    def f(o, aus):
        g, n = g_(), kl.SPALTEN
        o = groesstes(o)
        loecher_zu(o)
        h = szene.kopie(aus(lager, teil), 'q')
        h.modifiers.clear()
        sk.glaetten(h, 6, 0.6)
        if bund:
            o = _bund_neu(o, szene.punkte(h), bund)
        P, F = szene.punkte(o), szene.dreiecke(o).tolist()
        sig = np.full(len(P), -9.0)
        baum = BVHTree.FromPolygons(szene.punkte(h).tolist(), szene.dreiecke(h).tolist())
        wege = [np.array(w[:-1]) for w in randwege(o) if w[0] == w[-1]]
        neu, nr = [P], len(P)
        for s, x in (('l', 1), ('r', -1)):
            loch = max((w for w in wege if (P[w, 0] * x).min() > 0.05), key=len)
            m0, u, e1, e2 = kl._achse(g, s, 0.02)
            q = P[loch] - P[loch].mean(0)
            w0 = np.arctan2(q @ e2, q @ e1)
            if np.sum((np.diff(np.r_[w0, w0[0]]) + np.pi) % (2 * np.pi) - np.pi) < 0:
                loch, w0 = loch[::-1], w0[::-1]
            k = int(np.argmin(w0))
            loch, w0 = np.roll(loch, -k), np.unwrap(np.roll(w0, -k))
            w0 = np.maximum.accumulate(w0)
            L = P[loch]
            A = szene.punkte(aus(f'{kz}_aermel_form', f'aermel_{s}')).reshape(-1, n, 3)
            stell = np.array(kl.RINGE + (1.90,))
            i0 = int(np.argmin(np.abs(stell - ab)))
            B = A[i0:-1]                                     # der letzte Ring schlägt am Bündchen nach innen um – das macht umschlagen()
            w = np.arange(n) * 2 * np.pi / n
            ww = np.unwrap(np.r_[w0, w0[0] + 2 * np.pi])
            wq = w + 2 * np.pi * np.ceil((ww[0] - w) / (2 * np.pi))
            R = np.stack([np.interp(wq, ww, np.r_[L[:, i], L[:1, i]]) for i in range(3)], 1)
            ringe = []
            for t in np.linspace(0, 1, zwischen + 2)[1:-1]:
                Q = R * (1 - t) + B[0] * t
                m = Q.mean(0)
                for j in range(n):
                    a = (Q[j] - m) / np.linalg.norm(Q[j] - m)
                    ort, nor, _, d = baum.find_nearest(Vector(Q[j]))
                    if d < 0.020 and np.dot(nor, a) > 0.1:
                        Q[j] = np.array(ort) * 0.85 + Q[j] * 0.15
                ringe.append(Q)
            ringe += list(B)
            # Reihen etwas beruhigen: entlang des Ärmels mitteln (der Rand am Rumpf bleibt)
            X = np.array([R] + ringe)
            for _ in range(2):
                X[1:zwischen + 2] = 0.5 * X[1:zwischen + 2] + 0.25 * (X[:zwischen + 1] + X[2:zwischen + 3])
            X[1:zwischen + 2] += rund * 0.5 * _nach_aussen(X[1:zwischen + 2])
            ringe = X[1:]
            lauf = np.cumsum(np.r_[0, np.linalg.norm(np.diff(X, axis=0), axis=2).mean(1)])[1:]
            sig[:] = np.where(szene_seite(P, x), np.maximum(sig, -np.linalg.norm(P[:, None] - L[None], axis=2).min(1)), sig)
            idx = np.arange(nr, nr + len(ringe) * n).reshape(-1, n)
            wn = wq
            o1 = int(np.argmin(wn))
            Fn = _zunaehen(loch.tolist(), np.roll(idx[0], -o1).tolist(), w0, np.roll(wn, -o1))
            for a in range(len(ringe) - 1):
                for b in range(n):
                    c = (b + 1) % n
                    Fn += [(idx[a, b], idx[a, c], idx[a + 1, c]), (idx[a, b], idx[a + 1, c], idx[a + 1, b])]
            Fn = np.array(Fn)
            Y = np.concatenate(neu + [ringe.reshape(-1, 3)])
            T_ = Y[Fn]
            nor = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0])
            mitte = np.repeat(ringe.mean(1), n, 0)
            c = T_.mean(1)
            nah = np.argmin(np.linalg.norm(c[:, None] - ringe.mean(1)[None], axis=2), 1)
            if (np.einsum('ij,ij->i', nor, c - ringe.mean(1)[nah])).sum() < 0:
                Fn = Fn[:, ::-1]
            F += Fn.tolist()
            neu.append(ringe.reshape(-1, 3))
            sig = np.r_[sig, np.repeat(lauf, n)]
            P = Y
            nr = len(P)
        name = o.name
        szene.loeschen(o, h)
        o = szene.netz(name, P, F)
        o.data.shade_smooth()
        # Achsel und Schulternaht beruhigen, damit sich beim Bewegen nichts einknickt
        sk.glaetten(o, 4, 0.5, maske=np.exp(-(sig / 0.022) ** 2) * (sig > -1))
        P = szene.punkte(o)
        _SIGMA[(kz, teil)] = (P.copy(), sig)
        return o
    return f


def _bund_neu(o, H, z, spalten=30):
    """Strickbund aus sauberen Ringen: die leichte Fassung wird oberhalb abgeschnitten, darunter kommen drei ruhige Ringe bis zur Höhe z."""
    from leicht import randwege
    from teile import groesstes
    M = np.array([0.0, -0.012])
    hoch = 0.042
    P = szene.punkte(o)
    o = groesstes(schneiden(o, P[:, 2] - z - hoch, 'rumpf'))
    P, F = szene.punkte(o), szene.dreiecke(o).tolist()
    w = max((np.array(w[:-1]) for w in randwege(o) if w[0] == w[-1] and P[w, 2].mean() < z + hoch + 0.02), key=len)
    P[w, 2] = z + hoch
    q = np.arctan2(P[w, 0], -(P[w, 1] - M[1]))
    if ((np.diff(np.r_[q, q[0]]) + np.pi) % (2 * np.pi) - np.pi).sum() < 0:
        w, q = w[::-1], q[::-1]
    k = int(np.argmin(q))
    w, q = np.roll(w, -k), np.maximum.accumulate(np.unwrap(np.roll(q, -k)))
    g = np.linspace(-np.pi, np.pi, spalten + 1)[:-1]
    ringe = []
    for h in (0.026, 0.012, 0.0):
        m = (np.abs(H[:, 2] - z - max(h, 0.008)) < 0.008) & (np.abs(H[:, 0]) < 0.20)
        a, r = np.arctan2(H[m, 0], -(H[m, 1] - M[1])), np.hypot(H[m, 0], H[m, 1] - M[1])
        G = np.exp(-(((a[None] - g[:, None] + np.pi) % (2 * np.pi) - np.pi) / 0.09) ** 2)
        R = (G * r).sum(1) / G.sum(1)
        ringe.append(np.c_[np.sin(g) * R, M[1] - np.cos(g) * R, np.full(spalten, z + h)])
    n = len(P)
    I = np.arange(n, n + 3 * spalten).reshape(3, spalten)
    neu = _zunaehen(w.tolist(), I[0].tolist(), q, g)
    for a in range(2):
        for b in range(spalten):
            c = (b + 1) % spalten
            neu += [(I[a, b], I[a, c], I[a + 1, c]), (I[a, b], I[a + 1, c], I[a + 1, b])]
    neu = np.array(neu)
    Y = np.concatenate([P, *ringe])
    T_ = Y[neu]
    nor, c = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]), T_.mean(1)
    if (nor[:, 0] * c[:, 0] + nor[:, 1] * (c[:, 1] - M[1])).sum() < 0:
        neu = neu[:, ::-1]
    name = o.name
    szene.loeschen(o)
    o = szene.netz(name, Y, F + neu.tolist())
    o.data.shade_smooth()
    return o


def szene_seite(P, x):
    return P[:, 0] * x > 0.02


def _nach_aussen(X):
    """Einheitsrichtung vom Ringmittelpunkt weg."""
    d = X - X.mean(1, keepdims=True)
    return d / np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)


def ober_gewichte(kz, teil, rumpf=None):
    """Rumpf wie eine Weste (rumpf = eigene Funktion), Ärmel in ganzen Ringen am Arm; der Übergang läuft stetig über das Armloch hinweg."""
    def f(P, W, namen):
        from scipy.spatial import cKDTree
        from teile import _mischung, taille
        Q, sig = _SIGMA[(kz, teil)]
        s_ = sig[cKDTree(Q).query(P)[1]]
        # Rumpf: Brustkorb, auf der Schulter geht das Schlüsselbein mit
        Z = _mischung(P, namen, [(0.600, 'bauch'), (0.660, 'brust')])
        for s in 'lr':
            x = P[:, 0] * (1 if s == 'l' else -1)
            k = 0.62 * sk.weich(x, 0.030, 0.105) * sk.weich(P[:, 2], 0.725, 0.810)
            Z *= (1 - k)[:, None]
            Z[:, namen.index('schulter_' + s)] += k
        unten = sk.weich(P[:, 2], 0.590, 0.570)[:, None]
        Z = Z * (1 - unten) + W * unten
        Z = rumpf(P, Z, namen) if rumpf else taille(P, Z, namen)
        g = g_()
        for s in 'lr':
            m = P[:, 0] * (1 if s == 'l' else -1) > 0.02
            k = np.where(m, sk.weich(s_, VON, BIS), 0)
            t = armlage(P, g, s)[0]
            # Ellenbogen: ganze Ringe – jeder Ring nimmt die mittlere Lage
            r = np.round(s_ * 1e6)
            for wert in np.unique(r[(s_ > 1e-6) & m]):
                j = m & (r == wert)
                t[j] = t[j].mean()
            u = 0.5 * sk.weich(t, 0.78, 1.02) + 0.5 * sk.weich(t, 0.98, 1.24)
            A = np.zeros_like(Z)
            A[:, namen.index('oberarm_' + s)] = 1 - u
            A[:, namen.index('unterarm_' + s)] = u
            Z = Z * (1 - k)[:, None] + A * k[:, None]
        return Z
    return f


def aermel_schnitt(kz, teil, n=10):
    """Abwicklung: jeder Ärmel ein Stück (mit einer Naht innen), der Rumpf wie bisher."""
    def f(o):
        from scipy.spatial import cKDTree
        from lib import netz
        P, T_ = szene.punkte(o), szene.dreiecke(o)
        Q, sig = _SIGMA[(kz, teil)]
        s_ = sig[cKDTree(Q).query(P)[1]][T_].mean(1)
        c = P[T_].mean(1)
        lab = np.zeros(len(T_), int)
        arm = s_ > 0.004
        lab[arm] = np.where(c[arm, 0] > 0, 1, 2)
        lab[~arm] = 3 + np.where(c[~arm, 1] < -0.010, 0, 1)
        return lab
    return f


# --- Backen mit abgespreizten Gliedern ---
def _pose(rig, arme=48.0, beine=16.0):
    R = np.tile(np.eye(3), (len(rig.namen), 1, 1))
    for s, x in (('l', -1), ('r', 1)):
        R[rig.nr['oberarm_' + s]] = bw.dreh(0, 0, x * arme)
        R[rig.nr['oberschenkel_' + s]] = bw.dreh(0, 0, x * beine)
    return rig.rechne(R, np.zeros((len(rig.namen), 3)))


def _haut(P, W, rig, D, H):
    aus = np.zeros_like(P)
    for i in range(len(H)):
        k = W[:, i] > 0
        if k.any():
            aus[k] += W[k, i:i + 1] * ((P[k] - rig.kopf[i]) @ D[i].T + H[i])
    return aus


def unterlegen(ich, fein, arm=None, tief=0.0055, ort=None, zerknuellt=None):
    """Knapp unter die leichte Fläche kommt eine glatte Lage aus dem gleichen Stoff: wo die feine Form fehlt, gibt es so keinen dunklen Fleck.
    zerknuellt (0..1 an den Orten „ort“): dort liegt sie obenauf und ersetzt den in sich gefalteten feinen Stoff."""
    from scipy.spatial import cKDTree
    gross = max(len(o.data.vertices) for o in fein)
    stoffe = [o for o in fein if len(o.data.vertices) > 0.2 * gross]
    u = szene.kopie(ich, 'unterlage')
    u.modifiers.clear()
    u.vertex_groups.clear()
    szene.unterteilen(u, 2 if ort is not None else 1, True)
    P = szene.punkte(u)
    k = 0.0
    if ort is not None:
        d, i = cKDTree(ort).query(P, k=4)
        k = (zerknuellt[i] / np.maximum(d, 1e-4)).sum(1) / (1 / np.maximum(d, 1e-4)).sum(1)
        k = sk.werte_glaetten(u, k, 4)[:, None]
    szene.setze_punkte(u, P - szene.normalen(u) * (tief * (1 - k) + 0.0004 * k))
    # jede Fläche bekommt den Stoff, der ihr am nächsten liegt (Wams oder Ärmel)
    u.data.materials.clear()
    for o in stoffe:
        u.data.materials.append(o.data.materials[0])
    if len(stoffe) > 1:
        c = P[szene.dreiecke(u)].mean(1)
        a = np.argmin([cKDTree(szene.punkte(o)).query(c, k=12)[0].mean(1) for o in stoffe], 0)
        if len(u.data.polygons) == len(a):
            u.data.polygons.foreach_set('material_index', a.astype(np.int32))
    fein.append(u)


def strick_unterlegen(ich, fein, arm=None):
    unterlegen(ich, fein, arm, 0.0022)


def randpunkte(o):
    from leicht import randwege
    return np.array(sorted({i for w in randwege(o) for i in w}), int)


def oeffnen(ich, fein, arm, arme=48.0, beine=16.0, hoechstens=0.0095):
    """Leichte und feine Fassung in dieselbe Haltung mit abgespreizten Armen und Beinen bringen (die feine folgt der leichten Fläche)."""
    from scipy.spatial import cKDTree
    rig = bw.Rig(arm)
    D, H = _pose(rig, arme, beine)
    P, T_, W = szene.punkte(ich), szene.dreiecke(ich), skelett.lesen(ich, arm)
    W = W / W.sum(1, keepdims=True)
    B = np.array([(i, j, 7 - i - j) for i in range(8) for j in range(8 - i)]) / 7.0
    X = np.einsum('kj,tjx->tkx', B, P[T_]).reshape(-1, 3)
    V = np.einsum('kj,tjx->tkx', B, W[T_]).reshape(-1, W.shape[1])
    n_ = np.cross(P[T_[:, 1]] - P[T_[:, 0]], P[T_[:, 2]] - P[T_[:, 0]])
    n_ /= np.maximum(np.linalg.norm(n_, axis=1), 1e-12)[:, None]
    N = np.repeat(n_, len(B), 0)
    G = 0.022
    baum = cKDTree(np.c_[X, N * G])
    # Wo ist der feine Stoff in sich gefaltet (Achsel, Armbeuge, Schritt)? Dort zeigen viele Flächen quer zur leichten Fläche
    A, B_ = [], []
    for o in fein:
        if len(o.data.vertices) > 0.2 * max(len(x.data.vertices) for x in fein):
            Q, M = szene.punkte(o), szene.normalen(o)
            d, i = cKDTree(X).query(Q)
            q = np.einsum('ij,ij->i', M, N[i])
            aussen = np.einsum('ij,ij->i', Q - X[i], N[i]) > -0.004          # die Innenseite des Stoffs zählt nicht
            A.append(Q[aussen])
            B_.append(((np.abs(q[aussen]) < 0.35) | (d[aussen] > hoechstens)).astype(float))
    A, B_ = np.concatenate(A), np.concatenate(B_)
    d, i = cKDTree(A).query(X, k=60)
    z = B_[i].mean(1)
    d, i = cKDTree(X).query(X, k=40)
    z = sk.weich(np.where(d < 0.016, z[i], 0).sum(1) / np.maximum((d < 0.016).sum(1), 1), 0.10, 0.22)
    rand = szene.punkte(ich)[randpunkte(ich)]                                 # an Säumen und Bündchen bleibt der feine Stoff
    if len(rand):
        z *= sk.weich(cKDTree(rand).query(X)[0], 0.012, 0.024)
    melde('zerknüllt', round(float((z > 0.5).mean()) * 100, 1), 'Prozent der Fläche')
    for o in fein:
        Q, M = szene.punkte(o), szene.normalen(o)
        a = baum.query(np.c_[Q, M * G], k=4)
        b = baum.query(np.c_[Q, -M * G], k=4)              # Innenseite des Stoffs: zeigt andersherum
        da = np.linalg.norm(X[a[1][:, 0]] - Q, axis=1)
        db = np.linalg.norm(X[b[1][:, 0]] - Q, axis=1)
        k = (da > db + 0.003)[:, None]
        d, i = np.where(k, b[0], a[0]), np.where(k, b[1], a[1])
        w = 1 / np.maximum(d, 1e-4) ** 2
        w /= w.sum(1, keepdims=True)
        WF = np.zeros((len(Q), W.shape[1]), np.float32)
        for j in range(4):
            WF += (w[:, j:j + 1] * V[i[:, j]]).astype(np.float32)
        # Wo die feine Form weit neben der leichten liegt (Falte, die am Leib klebt), wird sie herangeholt
        weit = Q - X[i[:, 0]]
        l = np.linalg.norm(weit, axis=1)
        Q = X[i[:, 0]] + weit * np.minimum(1, hoechstens / np.maximum(l, 1e-9))[:, None]
        h, zz = np.einsum('ij,ij->i', Q - X[i[:, 0]], N[i[:, 0]]), z[i[:, 0]]
        Q = Q + N[i[:, 0]] * ((-0.009 - h) * zz)[:, None]                      # unter die glatte Lage drücken
        szene.setze_punkte(o, _haut(Q, WF, rig, D, H))
    szene.setze_punkte(ich, _haut(P, W, rig, D, H))
    unterlegen(ich, fein, ort=_haut(X, V, rig, D, H), zerknuellt=z)


# --- Alle Bewegungen durchgehen ---
def posen_pruefen(L, arm, bewegungen, paare, je=10, teile=None, runden=3):
    """paare: (oben, unten, Abstand[, z_von, z_bis[, Tiefe[, Auswahl der Punkte]]]). Wo „unten“ in irgendeiner Haltung über „oben“ hinausragt, wandert es nach innen."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    rig = bw.Rig(arm)
    wer = {n.split('_nah')[0]: o for n, o in L.items()}
    daten = {n: skelett.lesen(o, arm) for n, o in wer.items() if o.type == 'MESH'}
    lagen = []
    for b in bewegungen:
        B = b.rechne()
        for j in np.unique(np.linspace(0, len(B) - 1, je).astype(int)):
            lagen.append((b.name, rig.rechne(*B[j])))
    for oben, unten, d, *rest in paare:
        z0, z1 = (rest + [-9, 9])[:2] if len(rest) >= 2 else (-9, 9)
        tief = rest[2] if len(rest) > 2 else 0.030
        o, u = wer[oben], wer[unten]
        Po, To = szene.punkte(o), szene.dreiecke(o).tolist()
        wahl = rest[3](szene.punkte(u)) if len(rest) > 3 else np.ones(len(szene.punkte(u)), bool)
        gesamt = np.zeros(len(szene.punkte(u)))
        for r in range(runden):
            P, N = szene.punkte(u), szene.normalen(u)
            schub = np.zeros(len(P))
            for name, (D, H) in lagen:
                if teile and name not in teile.get(unten, [name]):
                    continue
                O = _haut(Po, daten[oben], rig, D, H)
                U = _haut(P, daten[unten], rig, D, H)
                baum = BVHTree.FromPolygons(O.tolist(), To)
                M = np.einsum('vi,ijk,vk->vj', daten[unten], D, N)
                M /= np.maximum(np.linalg.norm(M, axis=1), 1e-9)[:, None]
                for i in np.nonzero(wahl & (P[:, 2] > z0) & (P[:, 2] < z1))[0]:
                    n = Vector(M[i])
                    t = baum.ray_cast(Vector(U[i]) + n * tief, -n, tief * 2)
                    if t[0] is not None and t[1].dot(n) > 0.15 and t[3] > tief - d:
                        schub[i] = max(schub[i], t[3] - tief + d)
            schub = np.minimum(schub, 0.035 - gesamt)
            if schub.max() < 2e-4:
                break
            # Nachbarn weich mitnehmen, damit keine Dellen entstehen
            w = np.maximum(schub, 0.75 * sk.werte_glaetten(u, schub, 2))
            w *= wahl
            gesamt += w
            szene.setze_punkte(u, P - N * w[:, None])
        melde('Posen', oben, 'über', unten, 'Punkte', int((gesamt > 2e-4).sum()), 'höchstens', round(float(gesamt.max()), 4), 'Rest', round(float(schub.max()), 4))


def oberteil_teil(name, kz, lager, teil, fein, nah, rumpf_lager=None, rumpf_teil=None, runden=10, rumpf=None, bund=None, **kw):
    """Eintrag für die Teileliste: Rumpf mit angenähten Ärmeln. rumpf_lager: eigener Rumpf (Wams), die Ärmel kommen aus lager."""
    ang = dict(name=name, form=rumpf_offen(rumpf_lager or lager, rumpf_teil or teil, runden), fein=fein, nah=nah, kante=0.0040,
               annaehen=annaehen(kz, lager, teil, bund=bund), gewichte=ober_gewichte(kz, teil, rumpf), schnittmuster=aermel_schnitt(kz, teil),
               weit=0.03, kaefig=0.012, umgebung=[], oeffnen=oeffnen)
    ang.update(kw)
    return ang


def bild_ruhig(pfad, schwelle=0.35, dunkel=0.25, ao_in_farbe=0.20):
    """Gebackene Bilder eines Kleidungsstücks heilen. Wo der feine Stoff gefaltet war, hat das Backen seine Rückseite getroffen
    (Fläche zeigt nach innen, Schatten null) – das gäbe schwarze Flecken. Diese Punkte bekommen Relief und Schatten ihrer gesunden Nachbarn;
    die Farbe bleibt und verliert nur den falschen Schatten; nur Farbflecken in und dicht an diesen Zonen (mitgefaltete Säume) werden ersetzt.
    pfad: Anfang der Dateinamen ohne „-farbe.png“. Die rohen Bilder bleiben als „.roh.png“ liegen."""
    import shutil
    from PIL import Image
    from scipy import ndimage as nd
    for k in ('farbe', 'normal', 'orm'):
        shutil.copy2(f'{pfad}-{k}.png', f'{pfad}-{k}.roh.png')
    B = {k: np.asarray(Image.open(f'{pfad}-{k}.png').convert('RGB')).astype(np.float32) / 255 for k in ('farbe', 'normal', 'orm')}
    N, O = B['normal'] * 2 - 1, B['orm'].copy()
    leer = np.all(np.abs(B['normal'] - [0.5, 0.5, 1.0]) < 0.006, axis=2) & (nd.uniform_filter(np.ptp(B['normal'], axis=2), 5) > 0.49)
    schlecht = ((N[..., 2] < schwelle) | (O[..., 0] < dunkel)) & ~leer
    schlecht = nd.binary_dilation(nd.binary_opening(schlecht | nd.binary_dilation(schlecht), iterations=1), iterations=2) & ~leer
    gut = (~schlecht & ~leer).astype(np.float32)
    voll, da = np.concatenate([N, O[..., :1]], 2), np.zeros(gut.shape, bool)
    neu = voll.copy()
    for sig in (3, 6, 12, 24, 60):                        # vom Nahen zum Fernen, bis jede Lücke gefüllt ist
        g = nd.gaussian_filter(gut, sig, truncate=3)
        k = schlecht & ~da & (g > 0.12)
        q = np.stack([nd.gaussian_filter(voll[..., i] * gut, sig, truncate=3) for i in range(4)], 2) / np.maximum(g, 1e-6)[..., None]
        neu[k] = q[k]
        da |= k
    rest = schlecht & ~da
    neu[rest] = [0, 0, 1, 0.8]
    w = nd.gaussian_filter(schlecht.astype(np.float32), 1.0)[..., None]
    w = np.where(schlecht[..., None], np.maximum(w, 0.9), 0 * w)
    M = voll * (1 - w) + neu * w
    M[..., :3] /= np.maximum(np.linalg.norm(M[..., :3], axis=2, keepdims=True), 1e-6)
    alt = O[..., 0]
    O[..., 0] = M[..., 3]
    F = B['farbe'] ** 2.2 * ((1 - ao_in_farbe * (1 - O[..., 0])) / (1 - ao_in_farbe * (1 - alt)))[..., None]
    # Farbflecken: viel dunkler oder heller als die ruhige Umgebung
    F = np.where(schlecht[..., None], F, B['farbe'] ** 2.2)
    hell, zone = F.mean(2), nd.binary_dilation(schlecht, iterations=14) & ~leer
    ruhig = (~leer & ~nd.binary_dilation(schlecht, iterations=3)).astype(np.float32)
    g = nd.gaussian_filter(ruhig, 18)
    mitte = nd.gaussian_filter(hell * ruhig, 18) / np.maximum(g, 1e-3)
    fleck = zone & (g > 0.05) & (np.abs(np.log(np.maximum(hell, 1e-4) / np.maximum(mitte, 1e-4))) > 0.24)
    nr, _ = nd.label(fleck)
    fleck &= (np.bincount(nr.ravel()) > 130)[nr]                            # Knöpfe und Stiche sind klein: sie bleiben
    fleck = nd.binary_dilation(fleck, iterations=2) & zone
    ok_ = (~fleck & ~leer).astype(np.float32)
    da, neu = np.zeros(ok_.shape, bool), F.copy()
    for sig in (4, 8, 16, 32):
        g = nd.gaussian_filter(ok_, sig, truncate=3)
        k = fleck & ~da & (g > 0.15)
        neu[k] = (np.stack([nd.gaussian_filter(F[..., i] * ok_, sig, truncate=3) for i in range(3)], 2) / np.maximum(g, 1e-6)[..., None])[k]
        da |= k
    korn = np.clip(hell / np.maximum(nd.gaussian_filter(hell, 2), 1e-4), 0.85, 1.15)          # feine Körnung des Stoffs behalten
    F = np.where(da[..., None], neu * korn[..., None], F)
    schlecht = schlecht | da
    for k, a in (('farbe', np.clip(F, 0, 1) ** (1 / 2.2)), ('normal', M[..., :3] * 0.5 + 0.5), ('orm', O)):
        a = np.where(schlecht[..., None], a, B[k])
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{pfad}-{k}.png')
    melde('Bild geheilt', pfad.split('/')[-1], round(float(schlecht.sum() / max((~leer).sum(), 1)) * 100, 1), 'Prozent')
