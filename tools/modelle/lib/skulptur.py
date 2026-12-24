"""Skulptur-Helfer: Rauschen, Falten, Nähte, Ziehen und Glätten – alles auf den Punkten eines feinen Netzes.

Grundmuster: P, N = szene.punkte(ob), szene.normalen(ob); daraus eine Höhe h je Punkt rechnen; verschieben(ob, h).
Alle Falten-Funktionen liefern Höhen (positiv = nach außen) und lassen sich addieren und mit Masken malnehmen.
"""
import numpy as np
from . import szene

_P = np.random.default_rng(1602).permutation(256)
_P = np.concatenate([_P, _P, _P[:2]])
_G = np.random.default_rng(7).normal(size=(256, 3))
_G /= np.linalg.norm(_G, axis=1)[:, None]


def rauschen(P, frequenz=10.0, stufen=3, saat=0, rau=0.5):
    """Weiches Rauschen, etwa -1..1. frequenz: Zahl oder (x, y, z) – ungleich = gestreckte Muster (Fasern)."""
    P = np.asarray(P, float) * np.asarray(frequenz, float) + saat * 17.31
    s, a, ges = np.zeros(len(P)), 1.0, 0.0
    for _ in range(stufen):
        s += a * _perlin(P)
        ges += a
        a *= rau
        P = P * 2.03 + 5.7
    return s / ges * 1.6


def _perlin(P):
    i = np.floor(P).astype(np.int64)
    f = P - i
    u = f * f * f * (f * (f * 6 - 15) + 10)
    i &= 255

    def g(a, b, c):
        k = _P[(_P[(_P[(i[:, 0] + a) & 255] + i[:, 1] + b) & 255] + i[:, 2] + c) & 255]
        return np.einsum('ij,ij->i', _G[k], f - np.array([a, b, c], float))

    def m(t, a, b):
        return a + t * (b - a)
    x0 = m(u[:, 0], g(0, 0, 0), g(1, 0, 0))
    x1 = m(u[:, 0], g(0, 1, 0), g(1, 1, 0))
    x2 = m(u[:, 0], g(0, 0, 1), g(1, 0, 1))
    x3 = m(u[:, 0], g(0, 1, 1), g(1, 1, 1))
    return m(u[:, 2], m(u[:, 1], x0, x1), m(u[:, 1], x2, x3))


def grate(P, frequenz=10.0, stufen=2, saat=0):
    """Rauschen mit scharfen Graten (0..1): Knitter, Adern, Rinde."""
    P = np.asarray(P, float) * np.asarray(frequenz, float) + saat * 9.7
    s, a, g = 0.0, 1.0, 0.0
    for _ in range(stufen):
        s = s + a * (1 - np.minimum(1, np.abs(_perlin(P)) * 2.6)) ** 2
        g += a
        a *= 0.5
        P = P * 2.1 + 3.3
    return s / g


def weich(x, a, b):
    """Sanfter Übergang 0 → 1 zwischen a und b (auch a > b erlaubt)."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- Masken (0..1 je Punkt) ---
def maske_kugel(P, mitte, radius, kern=0.0):
    """1 in der Mitte, 0 ab radius; kern = Anteil des Radius mit vollem Wert. radius darf (rx, ry, rz) sein."""
    d = np.linalg.norm((P - np.asarray(mitte, float)) / (np.asarray(radius, float) * np.ones(3)), axis=1)
    return weich(d, 1.0, kern)


def maske_band(x, von, bis, weichheit):
    return weich(x, von - weichheit, von + weichheit) * weich(x, bis + weichheit, bis - weichheit)


def linie_abstand(P, linie):
    """Abstand jedes Punkts zu einem Linienzug und die Lage darauf (in Längeneinheiten)."""
    L = np.asarray(linie, float)
    best = np.full(len(P), np.inf)
    lage = np.zeros(len(P))
    s0 = 0.0
    for a, b in zip(L[:-1], L[1:]):
        ab = b - a
        l = np.linalg.norm(ab)
        t = np.clip(((P - a) @ ab) / max(l * l, 1e-12), 0, 1)
        d = np.linalg.norm(P - a - t[:, None] * ab, axis=1)
        k = d < best
        best[k] = d[k]
        lage[k] = s0 + t[k] * l
        s0 += l
    return best, lage


# --- Falten (Höhen) ---
def _faltenform(x, scharf=1.6):
    """Querschnitt echter Falten: breite Mulden, schmalere runde Rücken. x in Wellen, Ergebnis -0,5..0,5."""
    s = 0.5 + 0.5 * np.cos(2 * np.pi * x)
    return s ** scharf - 0.42


def falten_haengen(P, mitte, anzahl, tiefe, oben, unten, unruhe=0.35, saat=0, achse=2):
    """Fallende Falten rund um eine senkrechte Achse (Rock, Mantelschoß): oben fast glatt, nach unten tiefer.
    mitte = (x, y) der Achse; oben/unten = Höhen, zwischen denen die Tiefe anwächst."""
    a, b = [i for i in range(3) if i != achse]
    w = np.arctan2(P[:, b] - mitte[1], P[:, a] - mitte[0]) / (2 * np.pi)
    kreis = np.stack([np.cos(w * 2 * np.pi), np.sin(w * 2 * np.pi), P[:, achse] * 1.5], 1)
    phase = w * anzahl + unruhe * 1.6 * rauschen(kreis, 1.1, 2, saat)
    stark = 1 + unruhe * 1.4 * rauschen(kreis, 1.7, 2, saat + 3)
    return tiefe * weich(P[:, achse], oben, unten) * np.clip(stark, 0.15, 2) * _faltenform(phase)


def falten_stauch(P, gelenk, laengs, spanne, tiefe, anzahl=4, innen=None, unruhe=0.6, saat=0):
    """Stauchfalten an einem Gelenk (Ellenbogen, Knie, Knöchel, Stiefelschaft): schräge, unterbrochene Ringe.
    laengs = Richtung des Glieds, spanne = halbe Länge des Bereichs, innen = Richtung der Beugeseite (dort stärker)."""
    g = np.asarray(gelenk, float)
    u = np.asarray(laengs, float) / np.linalg.norm(laengs)
    d = P - g
    s = d @ u
    q = d - s[:, None] * u
    r = q / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]
    lauf = s / spanne * anzahl * 0.5 + unruhe * 0.55 * rauschen(r * 1.0 + u * (s / spanne)[:, None], 1.3, 2, saat)
    stark = 0.55 + 0.45 * rauschen(r * 1.4 + u * (s / spanne * 1.7)[:, None], 1.6, 2, saat + 5)
    m = weich(np.abs(s), spanne, spanne * 0.25)
    if innen is not None:
        i = np.asarray(innen, float) / np.linalg.norm(innen)
        m = m * (0.35 + 0.65 * weich(r @ i, -0.6, 0.7))
    return tiefe * m * np.clip(stark, 0.05, 1.2) * _faltenform(lauf, 1.3)


def falten_zug(P, von, nach, breite, tiefe, anzahl=3, faecher=1.0, saat=0):
    """Zugfalten zwischen zwei Punkten (Achsel → Brust, Knopf → Seite, Gürtel): strahlen von „von“ aus und laufen aus."""
    a = np.asarray(von, float)
    b = np.asarray(nach, float)
    u = b - a
    l = np.linalg.norm(u)
    u = u / l
    d = P - a
    t = d @ u / l
    q = d - (t * l)[:, None] * u
    ref = np.cross(u, [0, 0, 1.0])
    if np.linalg.norm(ref) < 0.3:
        ref = np.cross(u, [0, 1.0, 0])
    ref /= np.linalg.norm(ref)
    seite2 = np.cross(u, ref)
    # quer zur Zugrichtung liegt die Richtung, die auf der Oberfläche läuft (die Tiefe zählt nicht)
    s1, s2 = q @ ref, q @ seite2
    quer = s1 if np.std(s1) > np.std(s2) else s2
    br = breite * (0.35 + faecher * np.clip(t, 0, 1.3))
    x = quer / br * anzahl * 0.5 + 0.25 * rauschen(P, 9, 2, saat)
    m = weich(t, -0.08, 0.12) * weich(t, 1.15, 0.45) * weich(np.abs(quer), br, br * 0.35) * weich(np.linalg.norm(q, axis=1), breite * 2.2, breite * 1.1)
    return tiefe * m * _faltenform(x, 1.4)


def knitter(P, frequenz=14.0, tiefe=0.002, saat=0):
    """Feiner, unregelmäßiger Knitter (Leinen)."""
    v = rauschen(P, frequenz * 0.5, 2, saat)
    Q = P + 0.03 * np.stack([v, np.roll(v, 1) * 0 + rauschen(P, frequenz * 0.5, 2, saat + 1), v * 0], 1)
    return tiefe * (grate(Q, frequenz, 2, saat) - 0.35)


def rille(P, linie, breite, tiefe):
    """Rille oder (tiefe < 0) Wulst entlang eines Linienzugs."""
    d, _ = linie_abstand(P, linie)
    return -tiefe * np.exp(-(d / breite) ** 2 * 2.0)


def naht(P, linie, breite=0.004, tiefe=0.0012, stich=0.012):
    """Naht: feine Rille, daneben leicht aufgeworfen, dazu Stiche im Abstand „stich“."""
    d, s = linie_abstand(P, linie)
    x = d / breite
    st = 0.5 + 0.5 * np.cos(2 * np.pi * s / stich)
    return tiefe * (-np.exp(-x * x * 3) * (0.5 + 0.8 * (1 - st)) + 0.45 * np.exp(-(x - 1.6) ** 2 * 2))


# --- auf das Netz anwenden ---
def verschieben(ob, h, richtung=None, maske=None):
    """Punkte um h (Zahl je Punkt) entlang der Normalen oder einer festen Richtung verschieben."""
    P = szene.punkte(ob)
    N = szene.normalen(ob) if richtung is None else np.asarray(richtung, float) * np.ones((len(P), 1))
    h = np.asarray(h, float) * (1 if maske is None else maske)
    szene.setze_punkte(ob, P + N * h[:, None])
    return ob


def ziehen(ob, mitte, radius, v, kern=0.0, spiegeln=False):
    """Wie mit den Fingern: Bereich um „mitte“ weich um v verschieben (spiegeln = auch auf der anderen Seite)."""
    P = szene.punkte(ob)
    v = np.asarray(v, float)
    m = np.asarray(mitte, float)
    Q = P + maske_kugel(P, m, radius, kern)[:, None] * v
    if spiegeln:
        s = np.array([-1.0, 1, 1])
        Q = Q + maske_kugel(P, m * s, radius, kern)[:, None] * v * s
    szene.setze_punkte(ob, Q)
    return ob


def dehnen(ob, mitte, radius, faktor, kern=0.0, spiegeln=False):
    """Bereich um die Mitte aufblasen oder schrumpfen (faktor je Achse, 1 = unverändert)."""
    P = szene.punkte(ob)
    f = np.asarray(faktor, float) * np.ones(3)
    Q = P.copy()
    for s in ([1, -1] if spiegeln else [1]):
        m = np.asarray(mitte, float) * [s, 1, 1]
        Q += maske_kugel(P, m, radius, kern)[:, None] * (P - m) * (f - 1)
    szene.setze_punkte(ob, Q)
    return ob


def _mittelmatrix(ob):
    from scipy.sparse import coo_matrix, diags
    E = szene.kanten(ob)
    n = len(ob.data.vertices)
    A = coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr()
    g = np.asarray(A.sum(1)).ravel()
    return diags(1 / np.maximum(g, 1)) @ A


def glaetten(ob, runden=5, staerke=0.5, maske=None, formtreu=True):
    """Oberfläche glätten; formtreu = ohne Schrumpfen (abwechselnd glätten und zurückholen)."""
    A = _mittelmatrix(ob)
    P = szene.punkte(ob)
    m = np.ones(len(P)) if maske is None else np.asarray(maske, float)
    m = m[:, None]
    for _ in range(runden):
        P = P + staerke * m * (A @ P - P)
        if formtreu:
            P = P - staerke * 1.04 * m * (A @ P - P)
    szene.setze_punkte(ob, P)
    return ob


def werte_glaetten(ob, w, runden=5, staerke=0.6):
    """Einen Wert je Punkt (Maske, Gewicht) über die Oberfläche glätten."""
    A = _mittelmatrix(ob)
    w = np.asarray(w, float)
    for _ in range(runden):
        w = w + staerke * (A @ w - w)
    return w


# --- Stoff ---
def stoff_fallen(ob, koerper, bilder=40, fest=None, masse=0.35, steif=15.0, biegen=0.6, abstand=0.004, schrumpf=0.0, qualitaet=6, wind=None, eigen=False, massstab=1.75):
    """Echten Stoff-Fall rechnen: das Netz fällt auf die Körper und legt sich in Falten.
    koerper: Liste von Objekten, die im Weg sind (am besten grobe Fassungen, bis etwa 10 000 Flächen – spart viel Zeit); fest: Maske 0..1 der angehefteten Punkte (z. B. unter dem Gürtel).
    schrumpf < 0 = Stoff ist größer als sein Schnitt (mehr Falten). Danach ist die Form fest eingerechnet.
    Die Rechnung läuft in Metern (massstab: 1 Einheit = 1,75 m), damit Schwerkraft und Steifheit stimmen."""
    import bpy
    s = bpy.context.scene
    teile = [ob] + list(koerper)
    for o in teile:  # vorübergehend auf echte Größe bringen
        szene.setze_punkte(o, szene.punkte(o) * massstab)
    for o in koerper:
        k = o.modifiers.new('Kollision', 'COLLISION')
        o.collision.thickness_outer = abstand * massstab
        o.collision.thickness_inner = 0.2
        o.collision.cloth_friction = 12
    c = ob.modifiers.new('Stoff', 'CLOTH')
    e = c.settings
    e.quality = qualitaet
    e.mass = masse
    e.tension_stiffness = e.compression_stiffness = steif
    e.shear_stiffness = steif * 0.4
    e.bending_stiffness = biegen
    e.tension_damping = e.compression_damping = 5
    e.bending_damping = 0.5
    e.air_damping = 2.0
    e.shrink_min = schrumpf
    if fest is not None:
        szene.gewichtsgruppe(ob, 'fest', fest)
        e.vertex_group_mass = 'fest'
    c.collision_settings.distance_min = abstand * massstab
    c.collision_settings.collision_quality = 3
    c.collision_settings.use_self_collision = eigen
    if eigen:
        c.collision_settings.self_distance_min = abstand * massstab * 0.7
    c.point_cache.frame_start = 1
    c.point_cache.frame_end = bilder + 1
    for f in range(1, bilder + 1):
        s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    Q = np.empty(len(ev.data.vertices) * 3, np.float32)
    ev.data.vertices.foreach_get('co', Q)
    ob.modifiers.remove(c)
    for o in koerper:
        o.modifiers.remove(o.modifiers['Kollision'])
        szene.setze_punkte(o, szene.punkte(o) / massstab)
    szene.setze_punkte(ob, Q.reshape(-1, 3) / massstab)
    s.frame_set(1)
    return ob


def anlegen(ob, ziel, abstand=0.003, maske=None, nur_innen=True):
    """Punkte auf mindestens „abstand“ über die Zieloberfläche heben (Kleidung schneidet nicht in den Körper).
    nur_innen=False: ganz an die Oberfläche anlegen."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    Z = szene.punkte(ziel)
    baum = BVHTree.FromPolygons(Z.tolist(), szene.dreiecke(ziel).tolist())
    P = szene.punkte(ob)
    m = np.ones(len(P)) if maske is None else maske
    for i, p in enumerate(P):
        if m[i] <= 0:
            continue
        o, n, _, _ = baum.find_nearest(Vector(p))
        if o is None:
            continue
        d = (Vector(p) - o).dot(n)
        if nur_innen and (d >= abstand or d < -0.08):
            continue
        P[i] = p + (np.array(o + n * abstand) - p) * m[i]
    szene.setze_punkte(ob, P)
    return ob


def dicke(ob, d=0.004, rand=True, nach_aussen=1.0):
    """Stoff oder Leder Dicke geben (mit Rand). nach_aussen: 1 = nach außen, -1 = nach innen."""
    return szene.anwenden(ob, 'SOLIDIFY', thickness=d, offset=nach_aussen, use_rim=rand, use_even_offset=False)


def randschleifen(ob):
    """Alle offenen Ränder als geordnete Punktlisten (N×3), längster zuerst."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    offen = {e for e in bm.edges if e.is_boundary}
    aus = []
    while offen:
        e = offen.pop()
        v0, v = e.verts
        kette = [v0, v]
        while v is not v0:
            n = next((k for k in v.link_edges if k in offen), None)
            if n is None:
                break
            offen.discard(n)
            v = n.other_vert(v)
            kette.append(v)
        aus.append(np.array([x.co[:] for x in kette]))
    bm.free()
    return sorted(aus, key=lambda k: -np.linalg.norm(np.diff(k, axis=0), axis=1).sum())


def saum(ob, radius=0.004, welche=None, name='saum', flach=0.6, material=None):
    """Gerollter Saum: Wulst entlang der offenen Ränder. Liefert ein eigenes Netz (mit verbinden() anfügen)."""
    teile = []
    for i, L in enumerate(randschleifen(ob)):
        if welche is not None and i not in welche:
            continue
        zu = np.linalg.norm(L[0] - L[-1]) < 1e-6
        teile.append(wulst(L[:-1] if zu else L, radius, zu, name, flach, material))
    return szene.verbinden(teile, name) if teile else None


def wulst(linie, radius, geschlossen=False, name='wulst', flach=1.0, material=None, ecken=8):
    """Runder Strang entlang eines Linienzugs (Saum, Kordel, Naht, Riemen)."""
    from . import formen
    L = np.asarray(linie, float)
    K = L if geschlossen else np.vstack([2 * L[0] - L[1], L, 2 * L[-1] - L[-2]])
    T = (np.roll(L, -1, 0) - np.roll(L, 1, 0)) if geschlossen else (K[2:] - K[:-2])
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    n = np.cross(T[0], [0.3, 0.2, 0.9])
    R = np.ones(len(L)) * radius if np.isscalar(radius) else np.asarray(radius, float)
    kreise = []
    w = np.linspace(0, 2 * np.pi, ecken, endpoint=False)
    for p, t, r in zip(L, T, R):
        n = n - t * (n @ t)
        n /= np.linalg.norm(n)
        b = np.cross(t, n)
        kreise.append(p + r * (np.outer(np.cos(w), n) + flach * np.outer(np.sin(w), b)))
    if geschlossen:
        kreise.append(kreise[0])
    ob = formen.ringe(name, kreise, not geschlossen, not geschlossen, material)
    return ob
