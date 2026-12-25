"""Leichte Spielfassung: jedes Teil verkleinern, Gewichte vom Körper übernehmen, abwickeln, packen, Bilder backen.
Wird von arbeiter/soldat über FIGUR[...] beschrieben. Aufruf: python leicht.py arbeiter|soldat [form|backen]"""
import os
import sys
from stoffe import *
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
from lib import netz, skelett, backen, ausgabe
import teile as T

backen.RAND_SAUBER = True      # keine hellen Punkte an Säumen und Krempen


def haarhuelle(haare, feinheit=0.0018, weich=1.5, schwelle=0.35):
    """Weiche Hülle um viele Haarsträhnen (für die leichte Fassung: Bart und Haar als eine Masse)."""
    P, K = szene.punkte(haare), szene.kanten(haare)
    Q = np.concatenate([P[K[:, 0]] * (1 - t) + P[K[:, 1]] * t for t in (0.0, 0.33, 0.66)])
    lo = Q.min(0) - feinheit * 8
    n = np.ceil((Q.max(0) + feinheit * 8 - lo) / feinheit).astype(int)
    V = np.zeros(n, np.float32)
    i = ((Q - lo) / feinheit).astype(int)
    np.add.at(V, tuple(i.T), 1)
    V = gaussian_filter(np.minimum(V, 3), weich)
    v, f, _, _ = marching_cubes(V, schwelle)
    return formen.aussen_richten(szene.netz('haarhuelle', (v + 0.5) * feinheit + lo, f[:, ::-1]))


def hautform(wer):
    """Grundkörper mit Augen und Haarmasse als eine geschlossene Haut (nur zum Zuschneiden von Kopf und Ausschnitt)."""
    L, M = holen('koerper'), holen(T.KUERZEL[wer] + '_kopf')
    ko = L['koerper']
    ko.modifiers.clear()
    ko.parent = None
    szene.unterteilen(ko, 1)
    h = haarhuelle(M['haare'])
    P = szene.punkte(h)                      # Haarmasse am Hinterkopf: ruhige, runde Form, die auf Kragen und Schultern endet
    sk.glaetten(h, 30, 0.6)
    k = (sk.weich(P[:, 1], -0.015, 0.012))[:, None]
    P = P * (1 - k) + szene.punkte(h) * k
    P[:, 2] = np.where(P[:, 1] > 0.0, np.maximum(P[:, 2], 0.852 + 0.10 * np.clip(P[:, 2] - 0.852, -0.05, 0)), P[:, 2])
    szene.setze_punkte(h, P)
    o = szene.verbinden([ko, L['auge_l'], L['auge_r'], h])
    for m in o.modifiers:
        o.modifiers.remove(m)
    netz.voxel(o, 0.0019)
    sk.glaetten(o, 2, 0.4)
    return o


def masstab(o, g):
    """Abwicklung so groß machen wie die echte Fläche (mal Gewicht): alle Teile bekommen gleich viel Schärfe."""
    P, T_ = szene.punkte(o), szene.dreiecke(o)
    A = P[T_]
    f3 = (np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) / 2 * g).sum()
    U = netz._uv(o.data)
    B = U.reshape(-1, 3, 2)
    a, b = B[:, 1] - B[:, 0], B[:, 2] - B[:, 0]
    f2 = (np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2).sum()
    o.data.uv_layers.active.uv.foreach_set('vector', (U * np.sqrt(f3 / f2)).astype(np.float32).ravel())


def druecken(oben, unten, d, weit=0.014):
    """Punkte des unteren Teils nach innen schieben, bis das obere überall um d darüber liegt (nichts sticht durch)."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    baum = BVHTree.FromPolygons(szene.punkte(oben).tolist(), szene.dreiecke(oben).tolist())
    zahl = 0
    for _ in range(2):
        P, N = szene.punkte(unten), szene.normalen(unten)
        if T.kurz(unten.name) == 'guertel':      # ein Gürtel weicht nur waagerecht nach innen aus, sonst klappt sein Rand hoch
            N = N * [1, 1, 0]
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]
        weg = np.zeros(len(P))
        for i in range(len(P)):
            p, n = Vector(P[i]), Vector(N[i])
            t = baum.ray_cast(p + n * weit, -n, weit * 2)    # von außen: wo liegt der obere Stoff?
            if t[0] is not None and t[3] > weit - d:
                weg[i] = t[3] - weit + d
        zahl = max(zahl, int((weg > 0).sum()))
        szene.setze_punkte(unten, P - N * np.minimum(weg, 0.012)[:, None])
    return zahl


def ausduennen(o, f):
    """Flächen löschen, deren Mitte f erfüllt."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    m = f(np.array([p.calc_center_median() for p in bm.faces]))
    bmesh.ops.delete(bm, geom=[p for p, k in zip(list(bm.faces), m) if k], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()


def krumen_weg(o, kleinste=40):
    """Winzige lose Reste löschen, die beim Wegschneiden verdeckter Haut stehen bleiben."""
    n = len(o.data.vertices)
    K_, nr = szene.kanten(o), np.arange(n)
    while True:
        alt = nr.copy()
        np.minimum.at(nr, K_[:, 0], nr[K_[:, 1]])
        np.minimum.at(nr, K_[:, 1], nr[K_[:, 0]])
        if (alt == nr).all():
            break
    zahl = np.bincount(nr, minlength=n)[nr]
    if (zahl < kleinste).any():
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(zahl < kleinste)[0]], context='VERTS')
        bm.to_mesh(o.data)
        bm.free()


def huelle(obs, feinheit=0.0036):
    """Außenhülle vieler offener Stoffteile: in Würfelchen füllen, von außen fluten, glätten."""
    from scipy import ndimage
    Q = []
    for o in obs:
        q = szene.kopie(o, 'q')
        q.modifiers.clear()
        P, T_ = szene.punkte(q), szene.dreiecke(q)
        A = P[T_]
        l = np.linalg.norm(np.stack([A[:, 1] - A[:, 0], A[:, 2] - A[:, 1], A[:, 0] - A[:, 2]], 1), axis=2).max(1)
        n = np.ceil(l / feinheit * 1.6).astype(int) + 1
        for k in np.unique(n):
            u, v = np.meshgrid(np.linspace(0, 1, k + 1), np.linspace(0, 1, k + 1))
            m = u + v <= 1 + 1e-9
            u, v = u[m], v[m]
            B = A[n == k]
            Q.append((B[:, None, 0] * (1 - u - v)[None, :, None] + B[:, None, 1] * u[None, :, None] + B[:, None, 2] * v[None, :, None]).reshape(-1, 3))
        szene.loeschen(q)
    Q = np.concatenate(Q)
    lo = Q.min(0) - feinheit * 6
    n = np.ceil((Q.max(0) + feinheit * 6 - lo) / feinheit).astype(int)
    V = np.zeros(n, bool)
    V[tuple(((Q - lo) / feinheit).astype(int).T)] = True
    zu = ndimage.binary_closing(V, iterations=2, border_value=0) | V
    for i in range(zu.shape[2]):   # jede waagerechte Scheibe ausfüllen (Hosenbein, Weste, Ärmel)
        zu[:, :, i] = ndimage.binary_fill_holes(zu[:, :, i])
    aussen = ndimage.label(~zu)[0]
    voll = aussen != aussen[0, 0, 0]
    F = ndimage.gaussian_filter(voll.astype(np.float32), 0.8)
    v, f, _, _ = marching_cubes(F, 0.4)
    return formen.aussen_richten(szene.netz('huelle', (v + 0.5) * feinheit + lo, f[:, ::-1]))


def randwege(o):
    """Offene Ränder als geordnete Punktfolgen (geschlossene Schleifen)."""
    T_ = szene.dreiecke(o)
    k = np.concatenate([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]])
    _, i, z = np.unique(np.sort(k, 1), axis=0, return_index=True, return_counts=True)
    r = k[i[z == 1]]
    nach = {int(a): int(b) for a, b in r}
    wege = []
    while nach:
        a, b = nach.popitem()
        w = [a, b]
        while w[-1] in nach:
            w.append(nach.pop(w[-1]))
        wege.append(w)
    return wege


def raender_rund(o, runden=6, staerke=0.35, ecke=0.35):
    """Zackige Ränder (Armloch, Vorderkante) nach dem Verkleinern begradigen: entlang der Kante mitteln, echte Ecken bleiben."""
    P = szene.punkte(o)
    for w in randwege(o):
        if w[0] != w[-1] or len(w) < 7:
            continue
        w = np.array(w[:-1])
        for _ in range(runden):
            a, b, m = P[np.roll(w, 1)], P[np.roll(w, -1)], P[w]
            u, v = m - a, b - m
            c = np.einsum('ij,ij->i', u, v) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1), 1e-12)
            P[w] = m + staerke * sk.weich(c, ecke, ecke + 0.35)[:, None] * ((a + b) / 2 - m)
    szene.setze_punkte(o, P)


def saum_glatt(o, vor, weich=0.006, ecke=40, gleich=1.0):
    """Randpunkte der leichten Fassung in gleichen Abständen auf die geglättete Saumlinie der feinen Fassung setzen.
    Echte Ecken (Knick über „ecke“ Grad) bleiben Ecken, alles dazwischen wird eine ruhige Linie statt einer Zackenkante."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    from scipy.spatial import cKDTree
    P, F = szene.punkte(o), szene.punkte(vor)
    linien = []
    for w in randwege(vor):
        if w[0] != w[-1] or len(w) < 12:
            continue
        q = F[np.array(w)]
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        if l[-1] < 0.05:
            continue
        n = int(l[-1] / 0.0008)
        q = np.stack([np.interp(np.arange(n) / n * l[-1], l, q[:, i]) for i in range(3)], 1)
        k = 9                                   # Knick auf ±7 mm (Mensch = 1 m)
        g = gaussian_filter1d(q, 2.0, axis=0, mode='wrap')
        a, b = g - np.roll(g, k, 0), np.roll(g, -k, 0) - g
        c = np.degrees(np.arccos(np.clip((a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-9), -1, 1)))
        eck = np.nonzero((c > ecke) & (c >= maximum_filter1d(c, 25, mode='wrap') - 1e-9))[0]
        s = gaussian_filter1d(q, weich / 0.0008, axis=0, mode='wrap')
        if len(eck):                              # an Ecken gilt die echte Linie, dazwischen die geglättete
            d = np.abs((np.arange(n)[:, None] - eck[None] + n // 2) % n - n // 2).min(1)
            m = np.exp(-(d / (1.4 * weich / 0.0008)) ** 2)[:, None]
            s = s * (1 - m) + g * m
        linien.append((s, eck, n))
    for w in randwege(o):
        if w[0] != w[-1] or len(w) < 6:
            continue
        w = np.array(w[:-1])
        ab = [cKDTree(s).query(P[w]) for s, _, _ in linien]
        i = int(np.argmin([a[0].mean() for a in ab]))
        s, eck, n = linien[i]
        t = ab[i][1].astype(float)
        if np.sum(((np.diff(np.r_[t, t[0]]) + n / 2) % n) - n / 2) < 0:
            w, t = w[::-1], t[::-1]
        fest = {}
        for e_ in eck:                            # nächster Randpunkt rutscht genau in die Ecke
            d = np.abs((t - e_ + n / 2) % n - n / 2)
            j = int(np.argmin(d))
            if d[j] < 0.03 / 0.0008 and j not in fest:
                fest[j] = float(e_)
        if not fest:
            fest = {0: t[0]}
        js = sorted(fest)
        neu = np.zeros(len(w))
        for a, b in zip(js, js[1:] + [js[0] + len(w)]):
            u = fest[a]
            v = fest[b % len(w)]
            weg = (v - u) % n
            if weg < 1e-6:
                weg = n
            for k in range(a, b):
                neu[k % len(w)] = u + weg * (k - a) / (b - a)
        if gleich < 1:                            # gleich < 1: jeder Punkt bleibt näher bei seinem Ort (sonst verdrehen sich hohe, schmale Bünde)
            neu = gleich * neu + (1 - gleich) * (neu + (t - neu + n / 2) % n - n / 2)
        q = np.stack([np.interp(neu % n, np.arange(n + 1), np.r_[s[:, x], s[:1, x]]) for x in range(3)], 1)
        P[w] = q
    szene.setze_punkte(o, P)


def umschlagen(o, d=0.004):
    """Jeden offenen Rand nach innen umschlagen: der Stoff zeigt dort seine Dicke (eine schmale Reihe Flächen)."""
    P, N, T_ = szene.punkte(o), szene.normalen(o), szene.dreiecke(o)
    neu, F, n = [P], T_.tolist(), len(P)
    for w in randwege(o):
        w = np.array(w)
        zu = w[0] == w[-1]
        k = w[:-1] if zu else w
        neu.append(P[k] - N[k] * d)
        m = len(k)
        for i in range(m if zu else m - 1):
            a, b = int(k[i]), int(k[(i + 1) % m])
            F += [[b, a, n + i], [b, n + i, n + (i + 1) % m]]
        n += m
    q = szene.netz(o.name, np.concatenate(neu), F)
    szene.loeschen(o)
    q.data.shade_smooth()
    return q


def koerper_mit_gewichten():
    L = holen('koerper')
    return L['koerper'], L['skelett']


def bauen(wer):
    szene.leeren()
    kz = T.KUERZEL[wer]
    ko, arm = koerper_mit_gewichten()
    WK = skelett.lesen(ko, arm)
    namen = skelett.namen(arm)
    liste = T.TEILE[wer]
    haut = hautform(wer)
    quellen = {}
    lager = {}

    def aus(l, n):
        if l not in lager:
            lager[l] = holen(l)
        return lager[l][n]
    for t in liste:   # Ausgangsform (mittelfein) jedes Teils
        f = t['form']
        quellen[t['name']] = f(haut, aus) if callable(f) else szene.verbinden([szene.kopie(aus(l, n), 'q') for l, n in f])
        if t.get('schnitt'):
            szene.setze_punkte(quellen[t['name']], t['schnitt'](szene.punkte(quellen[t['name']])))
    for art in ('nah',):
        fertig, summe = [], {}
        for t in liste:
            o = szene.kopie(quellen[t['name']], f"{t['name']}_{art}")
            o.modifiers.clear()
            o.vertex_groups.clear()
            o.parent = None
            if t.get('unter'):
                netz.verdeckt_weg(o, [quellen[k] for k in t['unter']], tiefe=t.get('tiefe', 0.05), rand=t.get('rand', 3), behalten=t.get('behalten'))
            if t.get('weg'):
                ausduennen(o, t['weg'])
            if (t.get('unter') or t.get('weg')) and not t.get('fertig'):
                krumen_weg(o)
            if t.get('anpassen'):
                szene.setze_punkte(o, t['anpassen'](szene.punkte(o), rand_abstand(o)))
            w = t['wichtig'](szene.punkte(o)) if t.get('wichtig') else None
            z = t[art]
            if not t.get('fertig'):
                if t.get('kante'):
                    raender_rund(o, 30, 0.45, 0.2)
                vor = szene.kopie(o, 'vor') if t.get('kante') or t.get('saum') else None
                netz.verkleinern(o, z, wichtig=w)
                if t.get('unter') or t.get('weg'):
                    krumen_weg(o, 12)
                if vor:
                    saum_glatt(o, vor, t.get('saum', 0.006), gleich=t.get('saum_gleich', 1.0))
                    szene.loeschen(vor)
                if t.get('annaehen'):      # Ärmel an den Rumpf nähen (siehe alltag_naht.py): ein einziges Netz
                    o = t['annaehen'](o, aus)
                if t.get('kante'):
                    o = umschlagen(o, t['kante'])
            else:
                szene.anwenden(o, 'TRIANGULATE', min_vertices=4)
                o.data.shade_smooth()
            T_ = szene.dreiecke(o)
            c = szene.punkte(o)[T_].mean(1)
            g = np.full(len(T_), t.get('bild', 1.0)) * (t['bildteil'](c) if t.get('bildteil') else 1.0)
            if t.get('knochen') and t.get('starr', True):
                W = np.zeros((len(o.data.vertices), len(namen)))
                W[:, namen.index(t['knochen'])] = 1
                skelett.setzen(o, arm, W)
            else:
                W = skelett.uebertragen(ko, o, arm, WK, glatt=t.get('glatt', 2), weit=t.get('weit', 0.0))
                if t.get('gewichte'):
                    W = skelett.setzen(o, arm, t['gewichte'](szene.punkte(o), skelett.lesen(o, arm), namen))
            netz.abwickeln(o, t['schnittmuster'](o) if t.get('schnittmuster') else None, t.get('stuecke', 4), gewicht=g)
            masstab(o, g)
            o['teil'] = t['name']
            fertig.append(o)
            summe[t['name']] = netz.anzahl_dreiecke(o)
        for oben, unten, d in T.SCHICHT.get(wer, []):
            druecken(next(o for o in fertig if o['teil'] == oben), next(o for o in fertig if o['teil'] == unten), d)
        b = netz.packen(fertig, bild=1024, rand=5)
        if 'schuhe' in [t['name'] for t in liste] or True:
            for o in fertig:
                if o['teil'].startswith(('schuhe', 'stiefel')):
                    skelett.sohle_fest(o, arm)
                    zehen_klar(o, arm)
        melde(art, sum(summe.values()), 'Dreiecke, Bild belegt', round(b, 2), summe)
        for t in liste:      # kleine Verschiebungen, die an der Abwicklung nichts ändern
            if t.get('nachher'):
                o = next(o for o in fertig if o['teil'] == t['name'])
                szene.setze_punkte(o, t['nachher'](szene.punkte(o), {k['teil']: k for k in fertig}))
        for o in fertig:
            o.name = o['teil'] + '_' + art
            o.data.validate()
        arm.name = 'skelett'
        sichern(f'{kz}_leicht_{art}', arm, *fertig)


def fernform(wer):
    """Fern-Fassung: alles zu einer Haut verschmelzen und stark verkleinern; Axt/Last/Schild extra."""
    szene.leeren()
    kz = T.KUERZEL[wer]
    L = holen(f'{kz}_leicht_nah')
    arm = L['skelett']
    namen = skelett.namen(arm)
    extra = T.EXTRA[wer]
    ganz = [o for n, o in L.items() if n != 'skelett' and T.kurz(n) not in extra]
    # Vorlage: der fertige leichte Körper als ein Netz mit Gewichten
    vor = szene.verbinden([szene.kopie(o, 'v') for o in ganz])
    W0 = skelett.lesen(vor, arm)
    Q = holen('koerper')
    k = huelle([szene.kopie(o, 'v') for o in ganz] + [Q['koerper'], Q['auge_l'], Q['auge_r']])
    k.name = 'figur_fern'
    netz.verkleinern(k, T.FERN[wer], wichtig=0.7 * sk.weich(szene.punkte(k)[:, 2], 0.82, 0.86), staerke=1.6)
    if wer in getattr(T, 'FERN_NACH', {}):      # eigene Nacharbeit einer Figur an ihrer Fern-Haut
        T.FERN_NACH[wer](k, {T.kurz(n): o for n, o in L.items()})
    skelett.uebertragen(vor, k, arm, W0, glatt=0)
    c = szene.punkte(k)[szene.dreiecke(k)].mean(1)
    g = 1 + 5.0 * sk.maske_kugel(c, (0, -0.10, 0.915), (0.055, 0.075, 0.060), 0.6)      # das Gesicht bekommt mehr Bildfläche
    netz.abwickeln(k, None, 20, gewicht=g)
    masstab(k, g)
    skelett.sohle_fest(k, arm)
    zehen_klar(k, arm)
    fertig = [k]
    for n, z in extra.items():
        o = holen(f'{kz}_{T.FORM.get(n, n)}_form')[n + '_fern']
        t = next(t for t in T.TEILE[wer] if t['name'] == n)
        szene.anwenden(o, 'TRIANGULATE', min_vertices=4)
        o.data.shade_smooth()
        nah = next(q for m, q in L.items() if T.kurz(m) == n)
        if t.get('knochen'):
            skelett.setzen(o, arm, np.tile(skelett.lesen(nah, arm)[:1], (len(o.data.vertices), 1)))
        else:
            skelett.setzen(o, arm, t['gewichte'](szene.punkte(o), np.zeros((len(o.data.vertices), len(namen))), namen))
        netz.abwickeln(o, None, 3)
        masstab(o, 0.7)
        fertig.append(o)
    for o in fertig[1:]:          # Haar bleibt unter Hut und Helm
        if o.name.startswith(('hut', 'helm')):
            druecken(o, k, 0.004, 0.030)
        if o.name.startswith('schaerpe'):      # die Feldbinde liegt überall sichtbar oben
            druecken(o, k, 0.005, 0.020)
    b = netz.packen(fertig, bild=256, rand=2)
    k['teil'] = 'figur_fern'
    melde('fern', {o.name: netz.anzahl_dreiecke(o) for o in fertig}, 'belegt', round(b, 2))
    arm.name = 'skelett'
    sichern(f'{kz}_leicht_fern', arm, *fertig)


def zehen_klar(ob, arm):
    """Schuhspitze gehört ganz zu den Zehen, alles hinter dem Ballen ganz zum Fuß – sonst rutscht die Spitze beim Abrollen."""
    N, W, P = skelett.namen(arm), skelett.lesen(ob, arm), szene.punkte(ob)
    for s in 'lr':
        f, z = N.index(f'fuss_{s}'), N.index(f'zehen_{s}')
        y0 = arm.data.bones[f'zehen_{s}'].head_local[1]
        t = sk.weich(P[:, 1], y0 + 0.010, y0 - 0.008)
        u = sk.weich(P[:, 2], 0.050, 0.030) * (W[:, f] + W[:, z] > 0.3)      # ganz unten zählt nur der Fuß, nicht das Schienbein
        W *= (1 - u)[:, None]
        W[:, f] += u
        beide = W[:, f] + W[:, z]
        k = sk.weich(P[:, 2], 0.075, 0.045)      # nur unten am Schuh
        W[:, z] = W[:, z] * (1 - k) + beide * t * k
        W[:, f] = beide - W[:, z]
    skelett.setzen(ob, arm, W)


def szene_teile(L):
    return list(L.values())


def bild_teil(wer, art, name, groesse, ueber):
    """Ein Teil backen. Nur seine eigene feine Fassung wird geladen; die Nachbarn werfen als leichte Fassung ihren Schatten."""
    szene.leeren()
    kz = T.KUERZEL[wer]
    L = holen(f'{kz}_leicht_{art}')
    arm = L.pop('skelett')
    for o in L.values():
        o.modifiers.clear()
        o.parent = None
    ich = next(o for n, o in L.items() if T.kurz(n) == name)
    if name == 'figur':
        q, weite = [], 0.022
    else:
        t = next(t for t in T.TEILE[wer] if t['name'] == name)
        q, weite = t['fein'], t.get('kaefig', 0.010) if art == 'nah' else 0.012
    F = {l: holen(l) for l in {l for l, _ in q}}
    fein = [F[l][n] for l, n in q]
    if name != 'figur' and t.get('schnitt'):      # gleiche Änderung am Schnitt auch an der feinen Fassung
        for o in fein:
            szene.setze_punkte(o, t['schnitt'](szene.punkte(o)))
    for l in F:
        for o in F[l].values():
            o.modifiers.clear()
            if o not in fein:
                szene.loeschen(o)
    # Axt und Last sind nicht immer da: sie werfen keinen festen Schatten und bekommen keinen
    if name == 'figur':   # Fern-Fassung: von der fertigen Nah-Fassung abnehmen (schnell, gleiche Farben)
        for o in list(szene_teile(L)):
            if o is not ich:
                szene.loeschen(o)
        N = holen(f'{kz}_leicht_nah')
        N.pop('skelett')
        bi = {k: os.path.join(LAGER, f'{kz}-nah-{k}.png') for k in ('farbe', 'normal', 'orm')}
        m = ausgabe.material_mit_bildern('nah', bi, True)
        fein = [o for n, o in N.items() if T.kurz(n) not in T.EXTRA[wer]]
        for o in fein:
            o.modifiers.clear()
            material.zuweisen(o, m)
        backen.backen([(ich, fein, 0.022)], LAGER, f'{kz}-{art}-{name}', groesse=groesse, ueber=ueber, protokoll=False, ao_in_farbe=0.0, hell=1.0, satt=1.0, strahlen_ao=16, ao_weite=0.16)
        melde('gebacken', name)
        return
    # Die Ärmel bewegen sich vor der Weste hin und her: ihr Schatten gehört nicht fest auf die Weste
    lose = ('axt', 'last', 'schwert', 'schild', 'schildfeld')
    um = [] if art == 'fern' or name in lose else [o for n, o in L.items() if o is not ich and T.kurz(n) not in lose and not (name == 'kopf' and T.kurz(n) in ('hut', 'helm', 'wangen', 'busch', 'hut_fern', 'helm_fern')) and not (name == 'weste' and T.kurz(n) in ('hemd', 'aermel_l', 'aermel_r', 'krempel_l', 'krempel_r', 'hand_l', 'hand_r'))]
    if name != 'figur' and art == 'nah' and 'umgebung' in t:       # nur die genannten Nachbarn verschatten dieses Teil
        um = [o for n, o in L.items() if T.kurz(n) in t['umgebung']]
    elif wer == 'soldat':                                             # Arme, Hände und Scheide schwingen: ihr Schatten darf nicht eingebrannt sein
        um = [o for o in um if name.startswith(('hand', 'scheide')) or not o.name.startswith(('hand', 'kollerarm', 'scheide'))]
    if name != 'figur' and art == 'nah' and t.get('oeffnen'):          # mit abgespreizten Armen und Beinen backen
        t['oeffnen'](ich, fein, arm)
    kw = dict(T.BACKEN)
    if ueber == 1:
        kw['strahlen_ao'] = 6
    backen.backen([(ich, fein, weite)], LAGER, f'{kz}-{art}-{name}', groesse=groesse, ueber=ueber, umgebung=um, protokoll=False, **kw)
    melde('gebacken', name)


def zusammenlegen(wer, art, groesse):
    """Die einzeln gebackenen Teile in ein gemeinsames Bild einsetzen (jedes dort, wo seine Abwicklung liegt, mit etwas Rand)."""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    szene.leeren()
    kz = T.KUERZEL[wer]
    L = holen(f'{kz}_leicht_{art}')
    L.pop('skelett')
    nr = np.zeros((groesse, groesse), int)
    namen = [T.kurz(n) for n in L]
    for i, o in enumerate(L.values()):
        m = Image.new('L', (groesse * 2, groesse * 2), 0)
        d = ImageDraw.Draw(m)
        for t in netz._uv(o.data).reshape(-1, 3, 2):
            d.polygon([(x * groesse * 2, (1 - y) * groesse * 2) for x, y in t], fill=255)
        nr[np.asarray(m.resize((groesse, groesse), Image.BOX)) > 0] = i + 1
    belegt = nr > 0
    _, (iy, ix) = ndimage.distance_transform_edt(nr == 0, return_indices=True)
    nr = nr[iy, ix]
    innen = {}
    for k in ('farbe', 'normal', 'orm'):
        aus = np.zeros((groesse, groesse, 3), np.uint8)
        for i, n in enumerate(namen):
            B = np.asarray(Image.open(os.path.join(LAGER, f'{kz}-{art}-{n}-{k}.png')))
            if n == 'busch' and k == 'orm':      # Federn sind durchscheinend: kaum Schatten zwischen den feinen Ästen
                B = B.copy()
                B[..., 0] = 150 + B[..., 0] * (105 / 255)
            if k == 'normal':     # zeigt das Relief irgendwo nach innen? Dann liegt eine Fläche verkehrt herum
                v = B[(nr == i + 1) & belegt][:, 2]
                if len(v) and (v < 127).mean() > 0.001:
                    innen[n] = round(float((v < 127).mean() * 100), 2)
                # sehr schräge Stellen sanft auf „gerade noch nach außen“ begrenzen (Richtung bleibt, kein harter Fleck)
                V = B.astype(np.float32) / 127.5 - 1
                V /= np.maximum(np.linalg.norm(V, axis=2, keepdims=True), 1e-6)
                flach = V[..., 2] < 0.22
                z = 0.10 + 0.12 * np.exp((np.minimum(V[..., 2], 0.22) - 0.22) / 0.12)
                q = np.linalg.norm(V[..., :2], axis=2)
                f_ = np.where(flach, np.sqrt(1 - z ** 2) / np.maximum(q, 1e-3), 1.0)
                V[..., 0] *= f_
                V[..., 1] *= f_
                V[..., 2] = np.where(flach, z, V[..., 2])
                B = np.clip(np.round((V + 1) * 127.5), 0, 255).astype(np.uint8)
            aus[nr == i + 1] = B[nr == i + 1]
        if k == 'orm':     # tiefe Schatten nicht ganz schwarz werden lassen (beim Bewegen kommen diese Stellen ans Licht)
            aus[..., 0] = np.clip(105 + aus[..., 0] * (150 / 255), 0, 255)
        Image.fromarray(aus).save(os.path.join(LAGER, f'{kz}-{art}-{k}.png'))
    melde('Bilder zusammengelegt', kz, art, 'Relief nach innen (Prozent je Teil):', innen or 'keins')


def alle_backen(wer, art, groesse, ueber=2, zugleich=2, nur=None):
    """Alle Teile in eigenen Programmen backen (zwei zugleich), dann zusammenlegen."""
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    namen = ['figur', *T.EXTRA[wer]] if art == 'fern' else [t['name'] for t in T.TEILE[wer]]
    namen = [n for n in namen if not nur or n in nur]

    def los(n):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), wer, 'teil', art, n, str(groesse), str(ueber)], capture_output=True, text=True)
        if r.returncode or 'gebacken' not in r.stdout:
            raise RuntimeError(n + r.stdout[-800:] + r.stderr[-1500:])
        melde('gebacken', n)
    with ThreadPoolExecutor(zugleich) as p:
        list(p.map(los, namen))
    zusammenlegen(wer, art, groesse)


if __name__ == '__main__':
    wer = sys.argv[1]
    nimm_koerper(wer)
    was = sys.argv[2:] or ['form', 'fern', 'backen', 'backen_fern']
    if was[0] == 'teil':
        bild_teil(wer, was[1], was[2], int(was[3]), int(was[4]))
        sys.exit()
    nur = next((w[4:].split('+') for w in was if w.startswith('nur=')), None)
    if 'form' in was:
        bauen(wer)
    if 'fern' in was:
        fernform(wer)
    if 'backen' in was:
        alle_backen(wer, 'nah', 1024, 1 if 'probe' in was else 2, 3, nur)
    if 'legen' in was:
        zusammenlegen(wer, 'nah', 1024)
    if 'backen_fern' in was:
        alle_backen(wer, 'fern', 256, 2, 2, nur)
