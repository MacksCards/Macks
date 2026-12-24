"""Kleidung der Alltagsleute: Rumpfstück mit langen Ärmeln, Rock des Kittels, Seil, Stiefel, Kopfbedeckungen, Halstuch.
Alle Funktionen legen ihre Teile unter dem Kürzel der Figur ab (k = Karrenzieher, j = Jäger, f = Fischer)."""
from stoffe import *
from werk import raster, ringnetz
from arbeiter import strahl_punkt
from scipy.ndimage import gaussian_filter1d, gaussian_filter, maximum_filter1d

TA = 0.600          # Höhe des Gürtels
SPALTEN = 14        # Ecken je Ärmelring


def arm_(P, g=None):
    g = g or g_()
    return np.maximum(armlage(P, g, 'l')[0], armlage(P, g, 'r')[0])


def armloch(P, tief=0.0):
    """> 0: Stoff des Rumpfs; die Linie läuft über die Schulter und unter der Achsel durch."""
    x, z = np.abs(P[:, 0]), P[:, 2]
    return np.where((z < 0.715 - tief) & (x < 0.146 - 0.10 * np.clip(0.70 - z, 0, 0.04)), 1.0, 0.128 - 0.10 * np.clip(0.80 - z, 0, 1) - x)


def oberteil(kz, name, saum=0.565, hals=lambda P: 0.862 + 0.28 * (P[:, 1] + 0.01) - P[:, 2], schlitz=None, bis=1.87, rumpf=0.008, arm=0.026,
             faelt=-0.13, steif=10, biegen=0.35, masse=0.22, bauch=0.010, gurt=True, achsel=None):
    """Rumpf und lange Ärmel aus einem Stück Stoff, in echte Falten gefallen: am Saum, am Hals und am Handgelenk gehalten."""
    g = g_()

    def f(P):
        s = np.where((P[:, 1] < 0) & (P[:, 2] > schlitz[0]), np.abs(P[:, 0]) - schlitz[1] * np.clip((P[:, 2] - schlitz[0]) / 0.08, 0, 1.2) - 0.0005, 1.0) if schlitz else 1.0
        return np.minimum.reduce([P[:, 2] - saum, (bis - arm_(P, g)) * 0.12, hals(P), s * np.ones(len(P))])
    o = zuschnitt(f, name)
    ebnen(o)
    P = szene.punkte(o)
    a = arm_(P, g)
    ru = sk.weich(np.abs(P[:, 0]), 0.16, 0.12)
    aufblasen(o, rumpf + bauch * ru * sk.maske_band(P[:, 2], 0.64, 0.74, 0.03) + arm * sk.weich(a, 0.1, 0.6) * sk.weich(a, bis, bis - 0.30) * (0.55 + 0.45 * sk.maske_band(a, 0.3, 1.3, 0.3)), 6)
    P = szene.punkte(o)
    unten = sk.maske_band(P[:, 2], 0.40, TA + 0.012 if gurt else saum + 0.012, 0.004) * ru
    fest = np.maximum.reduce([unten, sk.weich(a, bis - 0.055, bis - 0.030), sk.weich(rand_abstand(o), 0.012, 0.004) * (P[:, 2] > 0.75) * ru])
    sk.stoff_fallen(o, puppe(), bilder=36, fest=fest, schrumpf=faelt, steif=steif, biegen=biegen, masse=masse, abstand=0.003)
    sk.glaetten(o, 1, 0.5)
    if achsel is not None:                       # Achsel höher, Ärmel ohne Naht am Ellenbogen (Ärmel wird später angenäht, siehe alltag_naht.py)
        import alltag_naht
        alltag_naht.in_form(o, hub=achsel)
    return o


def naht_flach(P):
    """Der Rand am Armloch legt sich an den Ärmel an, damit an der Schulter keine Stufe steht."""
    a = armloch(P)
    return -0.0042 * np.exp(-(np.maximum(a, 0) / 0.016) ** 2) * (np.abs(a) < 0.08) * sk.weich(P[:, 2], 0.730, 0.760)


def rumpf_form(lager, teil, runden=14, tief=0.0, extra=None):
    """Ausgangsform der leichten Fassung: Rumpf ohne Ärmel, sauber am Armloch abgeschnitten."""
    def f(haut, aus):
        o = szene.kopie(aus(lager, teil), 'q')
        o.modifiers.clear()
        sk.glaetten(o, runden, 0.6)
        P = szene.punkte(o)
        w = armloch(P, tief)
        sk.verschieben(o, naht_flach(P))
        return schneiden(o, np.minimum(w, extra(P)) if extra else w, 'rumpf')
    return f


def _achse(g, s, t):
    """Punkt und Richtung auf der Armachse, am Ellenbogen weich umgelenkt; dazu die Querachsen."""
    S, E, H = g[f'{s}-shoulder'], g[f'{s}-elbow'], g[f'{s}-hand']
    u, v = (E - S) / np.linalg.norm(E - S), (H - E) / np.linalg.norm(H - E)
    m = S + (E - S) * t if t <= 1 else E + (H - E) * (t - 1)
    k = np.clip((t - 0.80) / 0.40, 0, 1)
    n = u * (1 - k) + v * k
    n /= np.linalg.norm(n)
    e1 = np.cross(n, [0, 1.0, 0])
    e1 /= np.linalg.norm(e1)
    return m, n, e1, np.cross(n, e1)


# Ringe des leichten Ärmels (0 = Schulter, 1 = Ellenbogen, 2 = Handgelenk); die ersten beiden sitzen am Armloch
RINGE = (-0.10, 0.0, 0.16, 0.34, 0.54, 0.74, 0.90, 1.02, 1.14, 1.34, 1.58, 1.80, 1.865)


def langarm(kz, lager, teil, bis=1.86, name='aermel'):
    """Leichte Ärmel: Ringe vom Armloch bis zum Bündchen, abgenommen von der feinen Form. Am Handgelenk schlägt der Stoff nach innen um."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    g = g_()
    h = holen(lager)[teil]
    h.modifiers.clear()
    sk.glaetten(h, 3, 0.5)
    baum = BVHTree.FromPolygons(szene.punkte(h).tolist(), szene.dreiecke(h).tolist())
    w = np.arange(SPALTEN) * 2 * np.pi / SPALTEN
    aus = []
    for s in 'lr':
        ringe = []
        for t in RINGE[1:]:
            t = min(t, bis)
            m, n, e1, e2 = _achse(g, s, max(t, 0.02))
            ri = np.cos(w)[:, None] * e1 + np.sin(w)[:, None] * e2
            r = []
            for q in ri:
                best = [baum.ray_cast(Vector(m + n * d), Vector(q), 0.12) for d in (-0.006, 0.0, 0.006)]
                best = [b[3] for b in best if b[0] is not None]
                r.append(np.mean(best) if best else np.nan)
            r = np.array(r)
            grenze = np.interp(t, [0, 0.3, 0.6, 1.0, 1.4, 1.9], [0.052, 0.050, 0.050, 0.050, 0.048, 0.045])
            grenze = np.where(ri[:, 2] > -0.05, np.interp(t, [0, 0.2, 0.4, 0.6], [0.080, 0.075, 0.060, grenze * 0.94]), grenze * 0.94)              # oben und außen liegt kein Rumpf im Weg
            r = np.where(np.isnan(r), 0.052, r)
            r = np.where(r > grenze, grenze + (r - grenze) * 0.10, r)
            r = np.maximum(gaussian_filter1d(r, 0.6, mode='wrap'), r * 0.97) + 0.0008
            ringe.append(m + ri * r[:, None])
        m, n, _, _ = _achse(g, s, bis)
        letzt = ringe[-1]
        ringe.append(m - n * 0.004 + (letzt - m) * 0.70)
        ringe.insert(0, ringe[0] - n * 0)
        k = len(ringe)
        F = [(i * SPALTEN + j, i * SPALTEN + (j + 1) % SPALTEN, (i + 1) * SPALTEN + (j + 1) % SPALTEN, (i + 1) * SPALTEN + j) for i in range(k - 1) for j in range(SPALTEN)]
        Q = np.concatenate(ringe)
        o = szene.netz(f'{name}_{s}', Q, F)
        i = 5 * SPALTEN
        if (szene.normalen(o)[i:i + SPALTEN] * (ringe[5] - ringe[5].mean(0))).sum() < 0:
            szene.loeschen(o)
            o = szene.netz(f'{name}_{s}', Q, [f[::-1] for f in F])
        o.data.shade_smooth()
        aus.append(o)
    sichern(f'{kz}_aermel_form', *aus)


def ansatz(s, rumpf='kittel'):
    """Die ersten beiden Ringe des Ärmels sitzen genau im Armloch des fertigen Rumpfs."""
    def f(P, teile):
        from leicht import randwege
        g, x, n = g_(), 1 if s == 'l' else -1, SPALTEN
        W = szene.punkte(teile[rumpf])
        loch = max((q for q in (W[np.array(k)] for k in randwege(teile[rumpf])) if (q[:, 0] * x).min() > 0.05), key=len)
        a, u, e1, e2 = _achse(g, s, 0.02)
        q = loch - a
        w0 = np.arctan2(q @ e2, q @ e1)
        i = np.argsort(w0)
        w = np.arange(n) * 2 * np.pi / n
        R = np.stack([np.interp(w, w0[i], loch[i, k], period=2 * np.pi) for k in range(3)], 1)
        m = R.mean(0)
        P = P.copy()
        P[:n] = m + (R - m) * 0.88 - [x * 0.014, 0, 0]
        P[n:2 * n] = m + (R - m) * 0.985 - [x * 0.0010, 0, 0]
        # der dritte Ring liegt überall außerhalb des Armlochs, sonst faltet sich der Stoff in der Achsel um
        d = (P[2 * n:3 * n] - R) @ u
        P[2 * n:3 * n] += np.outer(np.maximum(0.010 - d, 0), u)
        d3 = (P[3 * n:4 * n] - P[2 * n:3 * n]) @ u
        P[3 * n:4 * n] += np.outer(np.maximum(0.008 - d3, 0), u)
        return P
    return f


def aermel_gewichte(P, W, namen):
    """Ganze Ringe: Ansatz wie der Rumpf daneben, dann Oberarm, am Ellenbogen in kleinen Schritten zum Unterarm."""
    from teile import weste_gewichte
    Z = weste_gewichte(P, W, namen)
    s = 'l' if P[0, 0] > 0 else 'r'
    t = np.repeat(np.array(RINGE + (1.90,)), SPALTEN)[:len(P)]
    k = sk.weich(t, 0.02, 0.44)[:, None]
    u = 0.5 * sk.weich(t, 0.78, 1.02) + 0.5 * sk.weich(t, 0.98, 1.24)
    A = np.zeros_like(W)
    A[:, namen.index('oberarm_' + s)] = 1 - u
    A[:, namen.index('unterarm_' + s)] = u
    return A * k + Z * (1 - k)


def umfang(obs, z, n=240, M=(0, -0.012), glatt=4):
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.stack([np.sin(w), -np.cos(w), 0 * w], 1)
    best = np.zeros(n)
    for o in obs:
        for dz in (-0.010, 0.0, 0.010):
            d = strahl(o, np.array([M[0], M[1], z + dz]) + r * 0.3, -r, 0.3)
            best = np.fmax(best, 0.3 - d)
    best[best <= 0] = np.nan
    k = np.isnan(best)
    if k.any():
        best[k] = np.interp(w[k], w[~k], best[~k], period=2 * np.pi)
    return w, r, gaussian_filter1d(maximum_filter1d(best, 2 * glatt + 1, mode='wrap'), glatt, mode='wrap')


def ohne_arme(ob, grenze=0.133):
    P = szene.punkte(ob)
    return schneiden(ob, np.where(P[:, 2] < 0.70, grenze - np.abs(P[:, 0]), -1), 'rumpf')


def rock(kz, oben, beine, ZO=0.606, ZU=0.395, weit=0.040, raffen=13, spalten=30, saat=1, name='rock', zu=0.11):
    """Unterteil des Kittels: am Seil gerafft, fällt als echter Stoff über die Hose. Leichte Form mit umgeschlagenem Saum."""
    ru, ho = ohne_arme(holen(oben[0])[oben[1]]), holen(beine)['hose']
    n, m = 240, 54
    zz = np.linspace(ZO, ZU, m)
    w, r, R0 = umfang([ru, ho], TA, n, glatt=3)
    B = np.maximum.accumulate(np.array([umfang([ho], z, n, glatt=8)[2] for z in np.linspace(0.585, ZU, 7)]), 0)
    rng = np.random.default_rng(saat)
    ph = w * raffen + 1.6 * np.sin(w * 2 + 1) + 1.1 * np.sin(w * 3 + rng.uniform(0, 6))
    G = []
    for z in zz:
        t = (ZO - z) / (ZO - ZU)
        unter = np.array([np.interp(z, np.linspace(ZU, 0.585, 7), B[::-1, j]) for j in range(n)])
        rr = np.maximum(R0 + 0.0015 + weit * t ** 0.8, unter + 0.006 * min(1, t * 5))
        rr = rr + 0.0055 * np.sin(ph) * sk.weich(t, 0.03, 0.18) * (1 - 0.35 * t) + 0.005 * np.sin(w * 5 + 2 + saat) * t
        G.append(np.stack([r[:, 0] * rr, -0.012 + r[:, 1] * rr, np.full(n, z)], 1))
    o = formen.aussen_richten(formen.ringe(name, np.array(G)))
    P = szene.punkte(o)
    sk.stoff_fallen(o, puppe(beine.replace('_roh', '_roh')), bilder=34, fest=sk.weich(P[:, 2], TA - 0.010, TA - 0.004), schrumpf=-0.05, steif=9, biegen=0.45, masse=0.26, abstand=0.004)
    sk.glaetten(o, 2, 0.5)
    P = szene.punkte(o).reshape(m, n, 3)
    sp = np.linspace(0, n, spalten, endpoint=False).astype(int)
    X = np.array([P[i][sp] for i in (0, 4, 13, 24, 36, 46, 53)])
    mitte = np.array([0, -0.012, 0])
    ein = X[-1] + (X[-1] - mitte * [1, 1, 0]) * [-0.045, -0.045, 0] + [0, 0, 0.004]
    oben_ = X[0] + (X[0] - mitte * [1, 1, 0]) * [-zu, -zu, 0] - [0, 0, 0.004]      # schließt den Spalt hinter dem Seil
    form = ringnetz([oben_, *X, ein], (False, False), name)
    sichern(f'{kz}_{name}_roh', o)
    return o, form


def _rockschwung(P):
    return sk.weich(P[:, 2], 0.600, 0.475)


def rock_gewichte(P, W, namen, mitte=0.020):
    from teile import taille
    k = _rockschwung(P)
    l = sk.weich(P[:, 0], -mitte, mitte)
    Z = np.zeros_like(W)
    Z[:, namen.index('huefte')] = 1 - k
    Z[:, namen.index('oberschenkel_l')] = k * l
    Z[:, namen.index('oberschenkel_r')] = k * (1 - l)
    return taille(P, Z, namen)


def schlank_unter_rock(P, rd=None, z0=0.408, z1=0.440):
    """Unter dem Rock liegt die Hose enger am Bein (sieht niemand) – so sticht beim Schritt nichts durch den Rock."""
    k = 0.20 * sk.weich(P[:, 2], z0, z1) * sk.weich(P[:, 2], 0.60, 0.56)
    M = np.stack([np.sign(P[:, 0]) * 0.066, np.full(len(P), -0.010)], 1)
    P[:, :2] += (M - P[:, :2]) * k[:, None]
    return P


def hose_unter_rock(P, W, namen):
    """Die Hose geht unter dem Rock genauso mit dem Schenkel wie der Rock darüber – sonst sticht sie beim Schritt durch."""
    from teile import hosenbund_gewichte
    W = W.copy()
    s = [namen.index('oberschenkel_l'), namen.index('oberschenkel_r')]
    ist = W[:, s].sum(1)
    soll = np.where(P[:, 2] > 0.45, np.minimum(ist, 0.98 * _rockschwung(P)), ist)
    W[:, s] *= (soll / np.maximum(ist, 1e-6))[:, None]
    W[:, namen.index('huefte')] += ist - soll
    return hosenbund_gewichte(P, W, namen)


def seil(linie, radius, steigung=None, name='seil', litzen=3, ecken=9, geschlossen=False, saat=0):
    """Gedrehtes Seil aus Litzen entlang einer Linie (fein). steigung = Länge einer Umdrehung."""
    L = np.asarray(linie, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    steigung = steigung or radius * 6.5
    n = max(24, int(s[-1] / steigung * 14))
    if geschlossen:
        n = int(np.ceil(n / 14) * 14)
        steigung = s[-1] / round(s[-1] / steigung)
    q = np.linspace(0, s[-1], n + 1)
    Q = np.stack([np.interp(q, s, L[:, i]) for i in range(3)], 1)
    for _ in range(3):
        Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.zeros_like(Q)
    a = np.cross(T[0], [0.31, 0.22, 0.92])
    for i in range(len(Q)):
        a = a - T[i] * (a @ T[i])
        a /= np.linalg.norm(a)
        N[i] = a
    B = np.cross(T, N)
    aus = []
    for k in range(litzen):
        w = 2 * np.pi * (q / steigung + k / litzen)
        X = Q + radius * 0.52 * (np.cos(w)[:, None] * N + np.sin(w)[:, None] * B)
        aus.append(sk.wulst(X, radius * 0.56, False, 'litze', 1, None, ecken))
    return zusammen(name, *aus)


def strick(kz, lagen, farbe='#a98f62', z=TA - 0.002, r=0.0056, unten=0.105, eng=0.0):
    """Strick als Gürtel: zweimal um den Leib, vorn verknotet, die Enden hängen herunter."""
    obs = [ohne_arme(holen(l)[t]) if t != 'hose' else holen(l)[t] for l, t in lagen]
    fein_, form = [], []
    for i, dz in enumerate((r * 0.98, -r * 0.98)):
        M = np.array([0, -0.012, z + dz])
        _, L, Ri = ringband(obs, M, (0, 0, 1), (0, -1, 0), 0.010, 0.002, 0.0008, 200, 7, 0.1, 'q', 0.3, 4.0, lambda w: -0.004 * np.cos(w))
        L = L + Ri * (r * 0.55 - eng) + np.c_[0 * L[:, :2], 0.0010 * np.sin(np.linspace(0, 6.28, 200, endpoint=False) * 3 + i)]
        fein_.append(seil(np.vstack([L, L[:1]]), r, geschlossen=True))
        if i == 0:
            La, Rn = L, Ri
        else:
            Lb = L
    sp = np.linspace(0, 200, 20, endpoint=False).astype(int)
    A, B, N = La[sp], Lb[sp], Rn[sp]
    form.append(ringnetz([A - N * r * 0.8 + [0, 0, r * 0.8], A + N * r * 0.85 + [0, 0, r * 0.45], (A + B) / 2 + N * r * 0.55, B + N * r * 0.85 - [0, 0, r * 0.45], B - N * r * 0.8 - [0, 0, r * 0.8]], (False, False), 'strick'))
    c = (La[4] + Lb[4]) / 2 + Rn[4] * r * 0.9
    n_ = Rn[4]
    quer = np.cross([0, 0, 1.0], n_)
    kn = [formen.kurve(np.array([c + quer * a * 0.012 + n_ * b * 0.007 + [0, 0, h * 0.011] for a, b, h in w]), 60) for w in (((-1, 0, 0.3), (-0.3, 0.9, 0.9), (0.7, 0.8, 0.2), (0.4, 0.7, -0.9), (-0.7, 0.8, -0.5), (-0.8, 0.5, 0.6)), ((1, 0, -0.3), (0.2, 1.3, -0.4), (-0.6, 1.3, 0.3), (0.2, 1.2, 0.9), (0.9, 0.5, 0.4)))]
    fein_ += [seil(q, r * 0.95) for q in kn]
    form.append(formen.ellipsoid(c + n_ * 0.0055, (0.0145, 0.0105, 0.0135)).netz('knoten', 0.0045))
    netz.verkleinern(form[-1], 40)
    for sg, l in ((1, unten), (-0.4, unten * 0.82)):
        q = formen.kurve(np.array([c + n_ * 0.006, c + quer * 0.010 * sg + n_ * 0.013 + [0, 0, -0.018], c + quer * 0.013 * sg + n_ * 0.013 + [0, 0, -l * 0.6], c + quer * 0.018 * sg + n_ * 0.011 + [0, 0, -l]]), 50)
        fein_.append(seil(q[:46], r * 0.92))
        e = q[45]
        fr, _ = straehnen(e + np.random.default_rng(3).normal(size=(60, 3)) * r * 0.45, np.tile([0, 0, -1.0], (60, 1)) + np.random.default_rng(4).normal(size=(60, 3)) * 0.35, 0.013, 0.0011, name='franse')
        fein_.append(fr)
        form.append(sk.wulst(q[[2, 16, 32, 46, 49]], np.array([r, r, r, r * 1.25, r * 0.9]), False, 'ende', 1, None, 5))
    o = zusammen('strick', *fein_)
    material.zuweisen(o, material.leinen(farbe, 'hanfseil', muster=0.7, schmutz=0.25))
    sichern(f'{kz}_strick_form', zusammen('strick', *form))
    sichern(f'{kz}_strick', o)


def hose_schmaler(quelle, ziel, staerke=0.20, bund=0.0, schaft=0.236):
    """Weite Kniehose enger machen: jedes Bein zieht sich zu seiner Achse hin zusammen, bleibt aber über der Haut.
    bund: so stark ist sie unter dem Knie gerafft (steckt dann im Stiefelschaft, der bis „schaft“ reicht, und bauscht sich darüber)."""
    L = holen(quelle)
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    aus = []
    for n, o in L.items():
        if o.type != 'MESH':
            continue
        o.modifiers.clear()
        P = szene.punkte(o)
        s = np.where(P[:, 0] > 0, 1, -1)
        A = np.stack([s * np.interp(P[:, 2], [0.24, 0.50], [0.100, 0.070]), np.interp(P[:, 2], [0.24, 0.50], [-0.004, -0.012])], 1)
        k = staerke * sk.maske_band(P[:, 2], 0.275, 0.475, 0.060)
        if bund:
            k = np.maximum(k, staerke + (bund - staerke) * sk.weich(P[:, 2], schaft + 0.069, schaft)) * sk.weich(P[:, 2], 0.535, 0.440)
        P[:, :2] = A + (P[:, :2] - A) * (1 - k)[:, None]
        szene.setze_punkte(o, P)
        sk.anlegen(o, ko, 0.0035)
        o.name = n
        aus.append(o)
    sichern(ziel, *aus)


def schritt_glatt(roh, fein_, tief=0.365, hoch=0.500):
    """Zwischen den Beinen hängt die weite Hose in tiefen Falten (vorn klafft sonst ein dunkles Loch): Schritt zu einem ruhigen Sattel spannen."""
    A = holen(roh)
    o = A['hose']
    o.modifiers.clear()
    P0 = szene.punkte(o)

    def maske(P):
        return sk.weich(np.abs(P[:, 0]), 0.078, 0.046) * sk.maske_band(P[:, 2], tief - 0.05, hoch, 0.045)
    sk.glaetten(o, 700, 0.6, maske=maske(P0), formtreu=False)
    sk.glaetten(o, 25, 0.6, maske=sk.weich(P0[:, 2], 0.315, 0.275), formtreu=False)                # der Rand unter dem Knie ohne Zacken
    B = holen(fein_)
    q = B['hose']
    q.modifiers.clear()
    # Die feine Hose ist die zweimal unterteilte grobe plus Naht und Knitter: beides auf die neue Form übertragen
    a, b = szene.kopie(o, 'vorher'), szene.kopie(o, 'nachher')
    szene.setze_punkte(a, P0)
    for x in (a, b):
        szene.unterteilen(x, 2)
    if len(a.data.vertices) != len(q.data.vertices):
        raise RuntimeError('feine und grobe Hose passen nicht zusammen')
    h = np.einsum('ij,ij->i', szene.punkte(q) - szene.punkte(a), szene.normalen(a))
    szene.setze_punkte(q, szene.punkte(b) + szene.normalen(b) * np.clip(h, -0.003, 0.003)[:, None])
    sk.glaetten(q, 25, 0.5, maske=sk.maske_band(szene.punkte(q)[:, 2], tief - 0.05, 0.44, 0.03) * sk.weich(np.abs(szene.punkte(q)[:, 0]), 0.075, 0.050))      # innen an den Schenkeln fransenfrei
    sichern(roh, o)
    sichern(fein_, q)


def schmale_hose(lager, ruhig=0):
    """Wie teile.hose_mit_futter, aber mit der eigenen (engeren) Hose."""
    from teile import hose_mit_futter
    
    def f(haut, aus):
        o = hose_mit_futter(haut, lambda n, t: aus(lager, t))
        if ruhig:
            sk.glaetten(o, ruhig, 0.5, maske=sk.weich(szene.punkte(o)[:, 2], 0.275, 0.315))      # die feinen Falten kommen aus dem Bild
        return o
    return f


def armloch_glatt(P, rd=None):
    from teile import weste_enger
    return weste_enger(P)


def armloch_guertel(P, rd=None):
    from teile import weste_enger, am_guertel
    return am_guertel(weste_enger(P), rd)


def umfaerben(quelle, ziel, farben, weg=()):
    """Fertig genähtes Stück der Holzfäller- oder Soldatenkleidung in neuem Stoff übernehmen. farben: {teilname-anfang: material}."""
    L = holen(quelle)
    aus = []
    for n, o in L.items():
        if n in weg or o.type != 'MESH':
            continue
        o.modifiers.clear()
        for a, m in farben.items():
            if n.startswith(a):
                material.zuweisen(o, m)
                break
        o.name = n
        aus.append(o)
    sichern(ziel, *aus)


def stiefel(kz, farbe, ZS=0.205, weit=1.0, sohle='#2a1c12', riemen_=False):
    """Hohe Lederstiefel bis unters Knie: Schaft mit Stauchfalten, umgeschlagener Rand, dicke Sohle mit Absatz."""
    g = g_()
    hs = holen('koerper')['hilfshaut']
    ob_, so_ = material.leder(farbe, 'schaftleder', schmutz=0.45, glanz=0.45), material.leder(sohle, 'stiefelsohle', schmutz=0.6, glanz=0.1)
    alle, form = [], []
    for s, x in (('l', 1), ('r', -1)):
        kn, kne = g[f'{s}-ankle'], g[f'{s}-knee']
        o = zuschnitt(lambda P: np.minimum(np.where(P[:, 0] * x > 0, 1.0, -1.0), ZS + 0.040 - P[:, 2]), f'stiefel_{s}', 3, hs)  # noqa: B023
        P = szene.punkte(o)
        a = (g[f'{s}-toe-2-4'] - kn) * [1, 1, 0]
        a /= np.linalg.norm(a)
        q = np.array([-a[1], a[0], 0])
        l, b = (P - kn) @ a, (P - kn) @ q
        lmax = l.max()
        vorn = sk.weich(l, lmax - 0.055, lmax - 0.008) * sk.weich(P[:, 2], 0.08, 0.05)
        P = P + q * (b * 0.07 * vorn + 0.0012 * np.sign(b) * vorn)[:, None] + a * (0.0060 * vorn)[:, None]
        P[:, 2] += 0.0058 * sk.weich(P[:, 2], 0.0, 0.02) * vorn + 0.005
        szene.setze_punkte(o, P)
        aufblasen(o, 0.0046 + weit * 0.0070 * sk.weich(P[:, 2], 0.05, 0.13), 16)
        P = szene.punkte(o)
        l, b = (P - kn) @ a, (P - kn) @ q
        u = (kne - kn) / np.linalg.norm(kne - kn)
        h = 0.0014 * sk.rauschen(P, 22, 3, 3 + x)
        h += sk.falten_stauch(P, kn + u * 0.032 + a * 0.004, u, 0.050, 0.0095, 5, None, 0.8, 5 + x)
        h += sk.falten_stauch(P, kn + u * 0.095, u, 0.040, 0.0050, 3, None, 1.0, 9 + x)
        h += sk.falten_stauch(P, kn + u * 0.140, u, 0.030, 0.0034, 2, None, 1.0, 12 + x)
        oben = sk.weich(P[:, 2], 0.012, 0.022)
        for i, dl in enumerate((-0.009, -0.001, 0.008)):
            wo = l - 0.055 - dl - 0.004 * np.sin(b * 60 + i) - 0.10 * b * b / 0.02
            h += oben * sk.weich(P[:, 2], 0.07, 0.05) * sk.weich(np.abs(b), 0.034, 0.015) * (-0.0020 * np.exp(-(wo / 0.0022) ** 2) + 0.0009 * np.exp(-((wo - 0.004) / 0.0022) ** 2))
        kap = np.abs(l - (lmax - 0.030 + 0.012 * (np.abs(b) / 0.03) ** 2)) + (P[:, 2] > 0.055) * 9
        h += -0.0010 * np.exp(-(kap / 0.0012) ** 2)
        sk.verschieben(o, h)
        sk.verschieben(o, np.where(np.abs(b) < 0.004, 1, 0) * 0.0016 * (l < 0) * sk.weich(P[:, 2], 0.05, 0.07))
        P = szene.punkte(o)
        uu = P[P[:, 2] < 0.024]
        w, r = np.arctan2((uu - kn) @ q, (uu - kn) @ a - 0.031), np.hypot((uu - kn) @ q, (uu - kn) @ a - 0.031)
        ww = np.linspace(-np.pi, np.pi, 144, endpoint=False)
        R = np.array([r[np.abs((w - t + np.pi) % (2 * np.pi) - np.pi) < 0.06].max() for t in ww])
        R = gaussian_filter1d(R, 1.6, mode='wrap') + 0.0016
        um = kn * [1, 1, 0] + a * 0.031 + np.outer(np.cos(ww) * R, a) + np.outer(np.sin(ww) * R, q)
        gelenk = 0.0085 * sk.maske_band((um - kn) @ a, -0.004, 0.034, 0.005)
        ks = []
        for z_, e in ((0.0, -0.0010), (0.0008, 0.0), (0.0055, 0.0006), (0.0062, -0.0003), (0.0070, 0.0006), (0.0125, 0.0002), (0.0145, -0.0020), (0.0160, -0.0070)):
            p = um + (um - um.mean(0)) / np.linalg.norm(um - um.mean(0), axis=1)[:, None] * e
            p[:, 2] = np.maximum(z_, gelenk + z_ * 0.55)
            ks.append(p)
        so = formen.aussen_richten(formen.ringe(f'sohle_{s}', ks, True, True))
        teile_ = [o]
        if riemen_:                                                    # Riemen mit Schnalle über dem Knöchel
            M = kn + u * 0.030
            bd, Lb, Rb = ringband(o, M, u, a, 0.0125, 0.0024, 0.0004, 120, 9, 0.2, 'riemen', 0.12, 3)
            teile_.append(bd)
            i = int(np.argmax(Lb @ q * x + Lb @ a * 0.4))
            sn = sk.wulst(formen.kurve(np.array([Lb[i] + Rb[i] * 0.003 + np.cross(u, Rb[i]) * c * 0.0085 + u * d * 0.0085 for c, d in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]), 40)[:-1], 0.0014, True, 'schnalle', 1, None, 8)
            material.zuweisen(sn, material.messing('#a08450', 'stiefelschnalle'))
        # umgeschlagener Rand
        M = kn + u * ((ZS - kn[2]) / u[2])
        N1 = 120
        wi = np.linspace(0, 2 * np.pi, N1, endpoint=False)
        e1 = a - u * (a @ u)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        ri = np.outer(np.cos(wi), e1) + np.outer(np.sin(wi), e2)
        d = strahl(o, M + u * 0.004 + ri * 0.12, -ri, 0.12)
        r0 = gaussian_filter1d(np.where(np.isnan(d), 0.05, 0.12 - d), 4, mode='wrap')
        prof = formen.kurve([(-0.006, -0.003, 0), (0.010, 0.0015, 0), (0.026, 0.0045, 0), (0.0385, 0.0075, 0), (0.0410, 0.0105, 0), (0.0370, 0.0128, 0), (0.024, 0.0125, 0), (0.008, 0.0108, 0), (-0.004, 0.0095, 0)], 46)
        ks = []
        for i, (hh, dr, _) in enumerate(prof):
            v = i / 45
            ks.append(M + u * (hh + 0.009 * np.cos(wi) * sk.weich(hh, 0.0, 0.03))[:, None] + ri * (r0 + dr + v * (0.0022 * np.sin(3 * wi + 1 + x) + 0.0018 * np.sin(5 * wi + 2)))[:, None])
        stu = formen.ringe(f'stulpe_{s}', np.array(ks))
        form.append(raster(stu, N1, (3, 16, 24, 31, 45), np.linspace(0, N1, 13, endpoint=False).astype(int), name='stulpe'))
        fein(stu, 1)
        P = szene.punkte(stu)
        sk.verschieben(stu, saumkante(rand_abstand(stu), 0.0055, 0.0011, 0.0010) + 0.0010 * sk.rauschen(P, 24, 3, 7) + sk.knitter(P, 14, 0.0012, 3))
        sk.dicke(stu, 0.0030)
        for t in [stu] + teile_:
            material.zuweisen(t, ob_)
        material.zuweisen(so, so_)
        alle += [zusammen(f'stiefel_{s}', *teile_, *([sn] if riemen_ else [])), so, stu]
    sichern(f'{kz}_stiefel_form', zusammen('stulpen', *form))
    sichern(f'{kz}_stiefel', *alle)


def halstuch(kz, farbe, ueber, name='halstuch', dick=0.0125):
    """Geknotetes Halstuch: weicher Wulst aus gedrehtem Stoff um den Hals, vorn Knoten und zwei kurze Zipfel."""
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    ziel = holen(ueber[0])[ueber[1]]
    ziel.modifiers.clear()
    n, m = 220, 36
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)               # 0 = vorn
    ri = np.stack([np.sin(w), -np.cos(w), 0 * w], 1)
    M = np.array([0, -0.004, 0.0])
    z = 0.856 - 0.014 * np.cos(w) - 0.004 * np.cos(2 * w)
    r = 0.2 - strahl(ko, M + ri * 0.2 + np.c_[0 * w, 0 * w, z], -ri, 0.2)
    r = gaussian_filter1d(np.where(np.isnan(r), 0.055, r), 6, mode='wrap')
    d = dick * (1 + 0.22 * np.cos(w))
    th = np.linspace(0, 2 * np.pi, m, endpoint=False)
    ks = []
    for t in th:
        ks.append(M + ri * (r + d * (0.95 + np.cos(t)))[:, None] + np.c_[0 * w, 0 * w, z + d * 1.15 * np.sin(t)])
    o = formen.aussen_richten(formen.ringe('tuch', np.array(ks + ks[:1])))
    sk.anlegen(o, ziel, 0.0022)
    P = szene.punkte(o)
    t = np.tile(np.repeat(th, 1)[:, None], (1, n)).ravel()
    t = np.r_[t, np.full(n, 0.0)][:len(P)]
    ww = np.tile(w, m + 1)[:len(P)]
    form = [raster(o, n, range(0, m + 1, 6), np.linspace(0, n, 18, endpoint=False).astype(int), name='tuch')]
    h = 0.0026 * np.sin(4 * t + ww * 3 + 1.2 * np.sin(2 * ww)) + 0.0014 * np.sin(9 * t - ww * 5) + 0.0010 * sk.rauschen(P, 34, 2, 3)
    sk.verschieben(o, h)
    v = np.array([0, -1.0, 0])
    c = M + v * (r[0] + d[0] * 1.95) + [0, 0, z[0] - 0.004]
    t = strahl_punkt(ziel, c + v * 0.2, -v)
    if t is not None:
        c[1] = min(c[1], t[0][1] - 0.006)
    kn = formen.ellipsoid(c, (0.0125, 0.0105, 0.0110)).netz('knoten', 0.0012)
    form.append(formen.ellipsoid(c, (0.0120, 0.0100, 0.0105)).netz('knoten', 0.0045))
    netz.verkleinern(form[-1], 36)
    Q = szene.punkte(kn)
    sk.verschieben(kn, 0.0016 * np.sin((Q[:, 0] + 0.5 * Q[:, 2]) * 620) + 0.0008 * sk.rauschen(Q, 60, 2, 1))
    teile_ = [o, kn]
    for sg, l in ((1, 0.050), (-1, 0.042)):
        von = c + [sg * 0.004, -0.004, -0.006]
        nach = c + [sg * 0.024, 0.0, -l]
        p = strahl_punkt(ziel, nach + v * 0.2, -v)
        nach[1] = p[0][1] - 0.006 if p is not None else nach[1]
        a = np.linspace(0, 1, 24)
        L = von + (nach - von) * a[:, None] + v * (0.007 * np.sin(np.pi * a) ** 0.8)[:, None]
        q = np.linspace(-1, 1, 21)
        br = 0.006 + 0.017 * a ** 0.8
        G = [L + np.outer(br * x_, [np.cos(0.4), 0, -sg * np.sin(0.4)]) + np.outer(0.0030 * np.sin(x_ * 5 + a * 3 + sg), v) + np.outer(-0.012 * a * (1 - abs(x_)) ** 1.5, [sg * -0.3, 0, 1.0]) for x_ in q]
        zi = formen.ringe('zipfel', np.array(G).transpose(1, 0, 2), um=False)
        if szene.normalen(zi).mean(0) @ v < 0:
            zi.data.flip_normals()
        zf = raster(zi, 21, (0, 8, 16, 23), (0, 7, 13, 20), name='zipfel', offen=True)
        if szene.normalen(zf).mean(0) @ v < 0:
            zf.data.flip_normals()
        form.append(zf)
        sk.dicke(zi, 0.0014)
        teile_.append(zi)
    o = zusammen(name, *teile_)
    fein(o, 1)
    material.zuweisen(o, material.leinen(farbe, 'tuchstoff_' + kz, muster=0.8, schmutz=0.15))
    sichern(f'{kz}_{name}_form', zusammen(name, *form))
    sichern(f'{kz}_{name}', o)


# --- Kopfbedeckungen: eigene Koordinaten, (0, 0, 0) = Rand vorn auf Stirnhöhe; danach aufgesetzt ---
KX, KY = 0.0575, 0.0700


def hut_lage(kz):
    hin, _ = K.kopfmass()
    return {'k': (formen.drehung('x', -7) @ formen.drehung('y', -5), hin([0, -0.026, 0.9600])),
            'j': (formen.drehung('x', -5) @ formen.drehung('y', 3), hin([0, -0.026, 0.9605])),
            'f': (formen.drehung('x', -9) @ formen.drehung('y', 2), hin([0, -0.024, 0.9560]))}[kz]


def unterm_hut(kz):
    """Für die Haare: wie weit sie unter der Kopfbedeckung vom Kopf abstehen dürfen."""
    tab = dict(k=([-0.030, -0.010, 0.010, 0.030, 0.050], [1.28, 0.97, 0.93, 0.92, 0.80]), j=([-0.030, -0.006, 0.013, 0.036, 0.054], [1.28, 0.94, 0.88, 0.80, 0.68]), f=([-0.045, -0.022, 0.000, 0.030, 0.050], [1.28, 0.98, 0.93, 0.86, 0.70]))[kz]
    R, c = hut_lage(kz)
    return R, c, lambda z, y: np.where(z > tab[0][0], np.interp(z, *tab), 9.0), 0.050


def aufsetzen(kz, *obs):
    R, c = hut_lage(kz)
    for o in obs:
        szene.setze_punkte(o, szene.punkte(o) * K.KOPF @ R.T + c)


def unter_hut(kz, z=-0.003):
    R, c = hut_lage(kz)
    return lambda q: ((q - c) @ R)[:, 2] > z


def muetze_k():
    """Flache Tuchmütze: breites Bund, weicher, zur Seite gesackter Teller aus acht Bahnen."""
    n = 240
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    prof = [(1.00, -0.0105), (1.035, -0.0120), (1.060, -0.0095), (1.065, 0.0020), (1.060, 0.0080), (1.085, 0.0120), (1.150, 0.0190), (1.200, 0.0290), (1.205, 0.0390), (1.150, 0.0500), (1.00, 0.0610), (0.74, 0.0700), (0.40, 0.0750), (0.02, 0.0765)]
    k = formen.kurve([(a, h, 0) for a, h in prof], 130)
    ks = [np.stack([KX * a * np.sin(w), -KY * a * np.cos(w), np.full(n, h)], 1) for a, h, _ in k]
    o = formen.aussen_richten(formen.ringe('hut', ks, True, False))
    P = szene.punkte(o)
    t = sk.weich(P[:, 2], 0.012, 0.030)
    P[:, 0] += t * 0.0085                                          # sackt zu seiner linken Seite
    P[:, 2] -= t * (0.30 * np.maximum(P[:, 0] - 0.005, 0) + 0.22 * np.maximum(P[:, 1], 0))
    P[:, 1] += t * 0.004
    r = np.hypot(P[:, 0] / KX, P[:, 1] / KY)
    wi = np.arctan2(P[:, 0], -P[:, 1])
    rand = sk.weich(r, 0.7, 1.2) * t
    P[:, 2] += rand * (0.0030 * np.sin(3 * wi + 1) + 0.0022 * np.sin(5 * wi)) - t * 0.010 * sk.maske_kugel(P, (-0.012, 0.004, 0.055), (0.030, 0.034, 0.03))
    P += t[:, None] * 0.0030 * np.stack([sk.rauschen(P, 24, 2, i) for i in (1, 2, 3)], 1)
    szene.setze_punkte(o, P)
    sp = np.linspace(0, n, 24, endpoint=False).astype(int)
    G = P.reshape(130, n, 3)
    form = ringnetz([G[2][sp], G[15][sp], G[32][sp], G[46][sp], G[59][sp], G[72][sp], G[85][sp], G[99][sp[::2]], G[115][sp[::4]]], (False, True), 'hut')
    fern = ringnetz([G[2][sp[::2]], G[34][sp[::2]], G[62][sp[::2]], G[92][sp[::2]]], (False, True), 'hut_fern')
    fein(o, 1)
    P = szene.punkte(o)
    wi = np.arctan2(P[:, 0] - 0.004, -P[:, 1])
    r = np.hypot(P[:, 0] / KX, P[:, 1] / KY)
    t = sk.weich(P[:, 2], 0.012, 0.020)
    na = np.abs((wi / (2 * np.pi) * 8 + 0.5) % 1 - 0.5) / 8 * 2 * np.pi * np.maximum(r, 0.1) * 0.064
    h = t * (-0.0016 * np.exp(-(na / 0.0015) ** 2) + 0.0010 * np.exp(-((na - 0.0040) / 0.0022) ** 2)) + sk.knitter(P, 26, 0.0014, 5) * t + 0.0008 * sk.rauschen(P, 46, 2, 2)
    bund = sk.maske_band(P[:, 2], -0.011, 0.010, 0.003)
    h += bund * (0.0006 * np.sin(wi * 60)) - 0.0012 * np.exp(-((P[:, 2] - 0.012) / 0.0014) ** 2)
    sk.verschieben(o, h)
    szene.merkmal(o, 'fleck', 0.30 * bund)
    kn = formen.ellipsoid(P[np.argmax(P[:, 2] - 9 * (r > 0.15))] + [0, 0, 0.0005], (0.0052, 0.0052, 0.0030)).netz('knopf', 0.0010)
    material.zuweisen(o, material.wolle('#454c50', 'muetzentuch', muster=0.9, schmutz=0.2))
    material.zuweisen(kn, o.data.materials[0])
    aufsetzen('k', o, kn, form, fern)
    sichern('k_hut_form', form, fern)
    sichern('k_hut', zusammen('hut', o, kn))


def muetze_f():
    """Gestrickte Wollmütze: dicker Rollrand über die Ohren, gerippt, die Spitze fällt weich nach hinten."""
    n = 264
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    k = formen.kurve([(a, h, 0) for a, h in ((1.00, -0.028), (1.045, -0.033), (1.115, -0.030), (1.145, -0.018), (1.135, -0.004), (1.085, 0.004), (1.060, 0.007), (1.055, 0.020), (1.02, 0.036), (0.94, 0.050), (0.80, 0.062), (0.57, 0.072), (0.30, 0.078), (0.02, 0.080))], 140)
    ks = [np.stack([KX * a * np.sin(w), -KY * a * np.cos(w), np.full(n, h)], 1) for a, h, _ in k]
    o = formen.aussen_richten(formen.ringe('hut', ks, True, False))
    P = szene.punkte(o)
    t = sk.weich(P[:, 2], 0.030, 0.085)
    P[:, 1] += t * 0.030 + 0.004 * sk.weich(P[:, 2], 0.0, 0.05)
    P[:, 2] -= t * (0.012 + 0.42 * np.maximum(P[:, 1] - 0.02, 0))
    P[:, 0] += t * 0.007
    P += (sk.weich(P[:, 2], 0.010, 0.035) * 0.0042)[:, None] * np.stack([sk.rauschen(P, 20, 2, i) for i in (4, 5, 6)], 1)
    P[:, 1] += 0.0050 * sk.maske_kugel(P, (0.0, -0.045, 0.052), (0.045, 0.030, 0.018))
    wi = np.tile(w, 140)[:len(P)] if len(P) >= 140 * n else np.arctan2(P[:, 0], -P[:, 1])
    P[:, 2] += 0.0022 * np.sin(2 * wi + 0.8) * sk.weich(P[:, 2], 0.0, -0.02)
    szene.setze_punkte(o, P)
    G = P.reshape(140, n, 3)
    sp = np.linspace(0, n, 24, endpoint=False).astype(int)
    form = ringnetz([G[2][sp], G[12][sp], G[26][sp], G[42][sp], G[54][sp], G[72][sp], G[92][sp], G[112][sp[::2]], G[128][sp[::4]]], (False, True), 'hut')
    fern = ringnetz([G[4][sp[::2]], G[34][sp[::2]], G[66][sp[::2]], G[108][sp[::4]]], (False, True), 'hut_fern')
    reihe = np.repeat(np.arange(140), n)
    winkel = np.tile(w, 140)
    laenge = np.r_[0, np.cumsum(np.linalg.norm(np.diff(k[:, :2] * [0.064, 1], axis=0), axis=1))][reihe]
    szene.merkmal(o, 'strick', np.stack([np.sin(winkel), np.cos(winkel), laenge], 1))
    fein(o, 1)
    P = szene.punkte(o)
    a = np.zeros(len(P) * 4, np.float32)
    o.data.attributes['strick'].data.foreach_get('color', a)
    a = a.reshape(-1, 4)
    wi, l = np.arctan2(a[:, 0], a[:, 1]), a[:, 2]
    r = np.hypot(P[:, 0], P[:, 1])
    rippe = np.cos(wi * 48)
    masche = np.abs(np.sin(l * np.pi / 0.0042 + 1.2 * np.abs(rippe)))
    sk.verschieben(o, sk.weich(r, 0.006, 0.030) * (0.0015 * rippe + 0.0007 * masche) + 0.0009 * sk.rauschen(P, 40, 2, 2))
    szene.merkmal(o, 'fleck', 0.25 * sk.weich(P[:, 2], -0.01, -0.03))
    material.zuweisen(o, material.wolle('#8c3b2a', 'strickwolle_muetze', muster=1.0, schmutz=0.25))
    aufsetzen('f', o, form, fern)
    sichern('f_hut_form', form, fern)
    sichern('f_hut', o)


def hut_j():
    """Jägerhut aus Filz: hohe, vorn eingekniffene Krone, rechts hochgeschlagene Krempe, Lederband mit Schnalle, Fasanenfeder."""
    m, n = 120, 240
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    kr = formen.kurve([(a, h, 0) for a, h in ((0.02, 0.0830), (0.28, 0.0828), (0.52, 0.0800), (0.70, 0.0735), (0.82, 0.0610), (0.91, 0.0390), (0.98, 0.0130), (1.02, 0.0025), (1.10, -0.0010))], m)
    ringe_ = [np.stack([KX * a * np.sin(w), -KY * a * np.cos(w), np.full(n, h)], 1) for a, h, _ in kr]
    rx, ry, BR = KX * 1.10, KY * 1.10, 0.043
    rad = 1.0 + 0.22 * np.cos(w) + 0.05 * np.cos(2 * w)
    hoch = np.exp(-(np.angle(np.exp(1j * (w + 1.75))) / 0.72) ** 2)            # rechts (x < 0) hochgeschlagen
    auf = np.linspace(0, 1, 40)[1:]

    def krempe(t, d=0.0):
        r = BR * t * rad * (1 - 0.62 * hoch * t ** 1.2)
        z = -0.001 - 0.0035 * np.sin(np.pi * t) + t ** 1.4 * (-0.0075 * np.cos(w) - 0.002 + 0.0022 * np.sin(3 * w)) + hoch * 0.034 * t ** 1.8
        return np.stack([(rx + r + d * 0) * np.sin(w), -(ry + r) * np.cos(w), z], 1)
    ringe_ += [krempe(t) for t in auf]
    nach = np.stack([np.sin(w), -np.cos(w), 0 * w], 1)
    L = ringe_[-1]
    ringe_ += [L + nach * 0.0018 - [0, 0, 0.0012], L + nach * 0.0014 - [0, 0, 0.0030], L - nach * 0.0008 - [0, 0, 0.0038] + nach * (0.0030 * hoch)[:, None]]
    ringe_ += [krempe(t) - [0, 0, 0.0038] + nach * (0.0034 * hoch * t)[:, None] for t in auf[::-1][1:]]
    ringe_ += [np.stack([KX * a * np.sin(w), -KY * a * np.cos(w), np.full(n, h)], 1) for a, h in ((1.03, -0.002), (0.97, 0.004), (0.94, 0.010), (0.90, 0.016))]
    o = formen.aussen_richten(formen.ringe('hut', ringe_, False, True))
    P = szene.punkte(o)
    ob_ = sk.weich(P[:, 2], 0.030, 0.060) * (np.hypot(P[:, 0] / KX, P[:, 1] / KY) < 1.05)
    P[:, 2] -= ob_ * 0.015 * np.exp(-((P[:, 0] + 0.002) / 0.018) ** 2) * sk.weich(np.abs(P[:, 1]), 0.055, 0.020)            # Längskniff
    for x in (1, -1):
        P[:, 0] -= x * ob_ * 0.0110 * sk.maske_kugel(P, (x * 0.036, -0.040, 0.060), (0.026, 0.026, 0.024))
    P += ob_[:, None] * 0.0028 * np.stack([sk.rauschen(P, 22, 2, i) for i in (7, 8, 9)], 1)
    szene.setze_punkte(o, P)
    ring = lambda z, k: P[z * n + np.linspace(0, n, k, endpoint=False).astype(int)]  # noqa: E731
    form = ringnetz([ring(3, 9), *[ring(z, 26) for z in (26, 44, 58, 76, 100, 119)], ring(138, 28), ring(158, 38), ring(161, 38)], (True, False), 'hut')
    fern = raster(o, n, [0, 74, 119, 158], np.linspace(0, n, 9, endpoint=False).astype(int), (True, False), 'hut_fern')
    fein(o, 1)
    P = szene.punkte(o)
    r = np.hypot(P[:, 0] / (rx + BR), P[:, 1] / (ry + BR))
    sk.verschieben(o, 0.0011 * sk.rauschen(P, 48, 3, 2) + 0.0012 * sk.rauschen(P, 12, 2, 5) * sk.weich(r, 0.55, 0.9))
    szene.merkmal(o, 'fleck', 0.22 * sk.weich(r, 0.8, 1.0))
    # Lederband
    ks = [np.stack([KX * a * np.sin(w), -KY * a * np.cos(w), z_ + 0 * w], 1) for z_, a in ((0.0015, 1.03), (0.0018, 1.066), (0.0050, 1.075), (0.0095, 1.066), (0.0125, 1.050), (0.0130, 1.00))]
    ba = formen.aussen_richten(formen.ringe('hutband', ks))
    wn = 1.05
    p, q = np.array([KX * 1.075 * np.sin(wn), -KY * 1.075 * np.cos(wn), 0.007]), np.array([np.sin(wn), -np.cos(wn), 0])
    t_ = np.array([-q[1], q[0], 0])
    sn = sk.wulst(formen.kurve(np.array([p + q * 0.002 + t_ * a * 0.0085 + [0, 0, b * 0.0075] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]), 48)[:-1], 0.0014, True, 'schnalle', 1, None, 8)
    material.zuweisen(sn, material.messing('#a98b52', 'hutschnalle'))
    material.zuweisen(ba, material.leder('#3a2415', 'hutleder', schmutz=0.15))
    material.zuweisen(o, material.filz('#656340', 'jagdfilz', schmutz=0.16))
    # Fasanenfedern: steckt rechts im Band hinter der hochgeschlagenen Krempe, schwingt nach hinten
    fu = np.array([-KX * 1.06, -0.012, 0.006])
    fo, fe = [], []
    for i, (k, ton) in enumerate((([(0, 0, 0), (-0.006, 0.022, 0.034), (-0.016, 0.062, 0.062), (-0.030, 0.112, 0.076), (-0.046, 0.160, 0.070)], (0.86, 0.60, 0.36)), ([(0, -0.004, 0), (-0.008, 0.008, 0.030), (-0.016, 0.028, 0.054), (-0.024, 0.052, 0.066)], (0.95, 0.90, 0.80)))):
        L = formen.kurve(np.array(k) + fu, 140)
        T_ = np.gradient(L, axis=0)
        T_ /= np.linalg.norm(T_, axis=1)[:, None]
        quer = np.cross(T_, [1.0, 0.25, 0.2])
        quer /= np.linalg.norm(quer, axis=1)[:, None]
        t = np.linspace(0, 1, 140)
        fe.append(sk.wulst(L, np.linspace(0.0013, 0.0004, 140), False, 'kiel', 1, None, 6))
        szene.merkmal(fe[-1], 'tonung', np.tile(np.array([[0.55, 0.42, 0.28]]), (len(fe[-1].data.vertices), 1)))
        rng = np.random.default_rng(i)
        zahl = 4200 if i == 0 else 2600
        j = rng.integers(14, 138, zahl)
        s_ = rng.choice([-1, 1], zahl)
        br = (0.0085 if i == 0 else 0.0095) * np.sin(np.pi * np.clip(t[j] * 0.86 + 0.10, 0, 1)) ** 0.55
        h, _ = straehnen(L[j], quer[j] * s_[:, None] + T_[j] * 0.95, br * rng.uniform(0.95, 1.1, zahl) * 1.35, 0.00042, (0, 0, -1), 0.10, 4, 3, 0.05, i, 0.5, name='fahne')
        streif = (np.sin(t[j] * 62) > 0.45) if i == 0 else (t[j] > 0.80)
        szene.merkmal(h, 'tonung', np.repeat(np.array(ton)[None] * np.where(streif[:, None], 0.26, 1.0) * rng.uniform(0.85, 1.15, zahl)[:, None], len(h.data.vertices) // zahl, 0))
        fe.append(h)
        for a_, zz in ((fo, (0, 16, 40, 70, 100, 124, 139)), ):
            B_ = (0.0085 if i == 0 else 0.0095) * np.sin(np.pi * np.clip(t * 0.86 + 0.10, 0, 1)) ** 0.55
            kk = []
            for z_ in zz:
                b = max(B_[z_] if z_ > 6 else 0.0012, 0.0012)
                nn = np.cross(quer[z_], T_[z_])
                kk.append([L[z_] + quer[z_] * b, L[z_] + nn * 0.0012, L[z_] - quer[z_] * b, L[z_] - nn * 0.0012])
            a_.append(formen.aussen_richten(formen.ringe('feder', np.array(kk), True, True)))
    fed = zusammen('feder', *fe)
    material.zuweisen(fed, material.haar('#b98a5c', 'fasan', relief=0.4))
    ganz = zusammen('hut', o, ba, sn)
    form_f = zusammen('hutfeder', *fo)
    aufsetzen('j', ganz, fed, form, fern, form_f)
    fern = zusammen('hut_fern', fern, szene.kopie(form_f, 'q'))
    fed.name = 'hutfeder'
    sichern('j_hut_form', form, fern, form_f)
    sichern('j_hut', ganz, fed)
