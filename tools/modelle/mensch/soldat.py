"""Schwertkämpfer um 1650: alle Teile fein modellieren. Aufruf: python soldat.py <teil> [<teil> …]"""
import sys
from stoffe import *
from werk import raster, ringnetz
from arbeiter import strahl_punkt, werkzeug_lage, TA
from scipy.ndimage import gaussian_filter1d, gaussian_filter, maximum_filter1d, maximum_filter

BUNT = '#e9e5dc'      # Stoff, der im Spiel die Besitzerfarbe bekommt: hell und neutral
FARBE = dict(hose='#54493c', koller='#ad8a5c', stiefel='#4a2e1b', handschuh='#7a522f', guertel='#3d2517', stahl='#aaa296')
WARM = 1.0


def hose():
    """Pumphose: sehr weit, fällt über den Stiefelrand; echter Stofffall."""
    g = g_()
    ZB, KN = 0.610, 1.10

    def f(P):
        a = np.maximum(beinlage(P, g, 'l')[0], beinlage(P, g, 'r')[0])
        return np.minimum(ZB - P[:, 2], (KN - a) * 0.25)
    o = zuschnitt(f, 'hose')
    P = szene.punkte(o)
    a = np.maximum(beinlage(P, g, 'l')[0], beinlage(P, g, 'r')[0])
    weite = 0.006 + 0.022 * sk.weich(P[:, 2], ZB, 0.50) * sk.weich(a, 1.10, 0.90) + 0.014 * sk.weich(a, 0.4, 0.85) * sk.weich(a, 1.10, 0.97)
    aufblasen(o, weite, 6)
    P = szene.punkte(o)
    fest = np.maximum(sk.weich(P[:, 2], ZB - 0.016, ZB - 0.006), sk.weich(a, 1.05, 1.08))
    sk.stoff_fallen(o, puppe(), bilder=36, fest=fest, schrumpf=-0.17, steif=11, biegen=0.8, masse=0.35, abstand=0.004)
    sk.glaetten(o, 2, 0.5)
    sichern('s_hose_roh', o)


def hose_fein():
    g = g_()
    o = holen('s_hose_roh')['hose']
    fein(o, 2)
    P = szene.punkte(o)
    h = sk.knitter(P, 20, 0.0010, 4) + 0.0007 * sk.rauschen(P, 45, 2, 1)
    for s, x in (('l', 1), ('r', -1)):
        k = g[f'{s}-knee']
        L = aussen_linie(o, [k[0], 0.0, 0.59], [k[0], k[1] + 0.005, k[2]], (x, 0, 0), 70)
        d, _ = sk.linie_abstand(P, L)
        for ab in (0.0, 0.0065):     # zwei Reihen Borte an der Seitennaht
            h += 0.0016 * np.exp(-((d - ab) / 0.0013) ** 2)
    sk.verschieben(o, h)
    szene.merkmal(o, 'fleck', 0.3 * sk.maske_kugel(P, (0, -0.09, 0.50), 0.05))
    material.zuweisen(o, material.wolle(FARBE['hose'], 'pumphosenstoff', schmutz=0.3))
    sichern('s_hose', o)


def koller():
    """Lederkoller: dicker heller Lederrock mit langen Ärmeln; die Schöße hängen in vier Teilen über die Hose."""
    g = g_()

    def f(P):
        a = np.maximum(armlage(P, g, 'l')[0], armlage(P, g, 'r')[0])
        x, y, z = P.T
        hals = 0.846 + 0.22 * (y + 0.01) - z
        return np.minimum.reduce([z - 0.588, (1.80 - a) * 0.12, np.maximum(hals, (np.hypot(x, y + 0.004) - 0.052))])
    o = zuschnitt(f, 'koller')
    ebnen(o)
    P = szene.punkte(o)
    t = np.maximum(armlage(P, g, 'l')[0], armlage(P, g, 'r')[0])
    arm = sk.weich(np.abs(P[:, 0]), 0.125, 0.16)
    aufblasen(o, 0.0068 + 0.0065 * arm * sk.weich(t, 1.75, 1.3), 10)
    P = szene.punkte(o)
    h = 0.0020 * sk.rauschen(P, 11, 2, 3)
    for s, x in (('l', 1), ('r', -1)):   # Ärmelfalten: am Ellenbogen gestaucht, an der Achsel gezogen
        S, E, H = g[f'{s}-shoulder'], g[f'{s}-elbow'], g[f'{s}-hand']
        u, v = (E - S) / np.linalg.norm(E - S), (H - E) / np.linalg.norm(H - E)
        m = P[:, 0] * x > 0.12
        innen = -(u - v)
        h += m * sk.falten_stauch(P, E, (u + v) / np.linalg.norm(u + v), 0.052, 0.0068, 5, innen / np.linalg.norm(innen), 0.7, 5 + x)
        h += m * sk.falten_stauch(P, H - v * 0.030, v, 0.035, 0.0038, 4, None, 0.8, 9 + x)
        h += m * sk.falten_stauch(P, S + u * 0.045, u, 0.035, 0.0030, 3, None, 0.9, 13 + x)
    sk.verschieben(o, h)
    taille(o, (0, -0.012), TA - 0.004, 0.012)
    sichern('s_koller_roh', o)


ARM_RINGE = (   # Ringe des Kollerärmels: oberster und unterster Punkt (x, z) neben der Schulter, danach Lage entlang des Arms (1 = Ellenbogen, 2 = Handgelenk)
    ((0.080, 0.856), (0.095, 0.690)), ((0.101, 0.852), (0.110, 0.718)), ((0.126, 0.848), (0.1195, 0.738)), ((0.166, 0.828), (0.1255, 0.729)), 0.56, 0.76, 0.90, 1.0, 1.11, 1.38, 1.76)
ARM_SPALTEN = 12


def koller_arme():
    """Leichte Fassung der Ärmel: ganze Ringe von der Brust über Achsel und Ellenbogen bis unter die Handschuhstulpe.
    Die Ringe fächern sich in der Achsel auf – so behält sie auch bei erhobenem Arm ihre Rundung."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    g = g_()
    ko = holen('s_koller_roh')['koller']
    sk.glaetten(ko, 4, 0.6)
    baum = BVHTree.FromPolygons(szene.punkte(ko).tolist(), szene.dreiecke(ko).tolist())
    w = np.arange(ARM_SPALTEN) * 2 * np.pi / ARM_SPALTEN
    aus = []
    for s, x in (('l', 1), ('r', -1)):
        S, E, H = g[f'{s}-shoulder'], g[f'{s}-elbow'], g[f'{s}-hand']
        u, v = (E - S) / np.linalg.norm(E - S), (H - E) / np.linalg.norm(H - E)
        ringe = []
        for q in ARM_RINGE:
            if isinstance(q, tuple):
                o_, u_ = np.array([q[0][0] * x, S[1], q[0][1]]), np.array([q[1][0] * x, S[1], q[1][1]])
                m, e1 = (o_ + u_) / 2, (o_ - u_) / np.linalg.norm(o_ - u_)
                e2 = np.array([0, 1.0, 0])
            else:
                m = S + (E - S) * q if q <= 1 else E + (H - E) * (q - 1)
                k = np.clip((q - 0.85) / 0.30, 0, 1)
                n = u * (1 - k) + v * k
                n /= np.linalg.norm(n)
                e2 = np.array([0, 1.0, 0]) - n * n[1]
                e2 /= np.linalg.norm(e2)
                e1 = np.cross(n, e2)
                e1 *= np.sign(e1[2])
            P = []
            for a in w:
                r = np.cos(a) * e1 + np.sin(a) * e2
                t = baum.ray_cast(Vector(m), Vector(r), 0.2)
                P.append(m + r * (t[3] if t[0] is not None else np.nan))
            P = np.array(P)
            assert np.isfinite(P).all(), (s, q)
            ringe.append(P + (P - P.mean(0)) * 0.018)        # Sehnen zwischen den Punkten liegen innen: etwas ausgleichen
        aus.append(ringnetz(ringe, (False, False), f'kollerarm_{s}'))
    sichern('s_kollerarm_form', *aus)


def _umfang(obs, z, n=180, M=(0, -0.012), glatt=4):
    """Abstand der Außenseite zur Achse, rundum auf einer Höhe (Winkel 0 = vorn, dann zu seiner Linken)."""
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
    best = maximum_filter1d(best, 2 * glatt + 1, mode='wrap')
    return w, r, gaussian_filter1d(best, glatt, mode='wrap')


def schoesse():
    """Vier Schöße aus dickem Leder, an der Hüfte angesetzt, mit abgesteppten Kanten und Verschnürung vorn."""
    ko, ho = holen('s_koller_roh')['koller'], holen('s_hose_roh')['hose']
    Q = szene.punkte(ko)
    ko = schneiden(ko, np.where(Q[:, 2] < 0.70, 0.130 - np.abs(Q[:, 0]), -1), 'rumpf')
    ZO, ZU = 0.600, 0.437
    m = 46
    zz = np.linspace(ZO, ZU, m)
    w, _, R0 = _umfang([ko], 0.596, 360)
    B = [np.maximum(_umfang([ho], z, 360, glatt=10)[2], 0) for z in np.linspace(0.585, ZU, 7)]
    huelle = np.maximum.accumulate(np.array(B), 0)
    aus, form = [], []
    grenzen = [(-0.03, 1.66), (1.50, 3.24), (3.06, 4.80), (4.64, 6.335)]      # überlappen sich: hintere Kante liegt jeweils oben
    for i, (a, b) in enumerate(grenzen):
        n = 90
        ww = np.linspace(a, b, n)
        G = np.zeros((m, n, 3))
        for j, z in enumerate(zz):
            t = (ZO - z) / (ZO - ZU)
            hh = np.array([np.interp(ww, w, h_, period=2 * np.pi) for h_ in huelle])
            unter = np.array([np.interp(z, np.linspace(ZU, 0.585, 7), hh[::-1, k]) for k in range(n)])
            r0 = np.interp(ww, w, R0, period=2 * np.pi)
            r = r0 + 0.0010 + 0.026 * t ** 0.9
            r = np.maximum(r, np.minimum(unter + 0.0050 * min(1, t * 4), r0 + 0.002 + 0.075 * t))      # oben schmal: der Gürtel liegt an der Taille
            s = np.linspace(-1, 1, n)
            # weiche, steife Lederwellen; Kanten klaffen unten auseinander
            r = r + t * (0.0050 * np.sin(s * 5.5 + i * 1.7) + 0.0040 * np.sin(s * 2.7 + i))
            r = r + (0.0052 * sk.weich(s, 0.55, 0.92) + 0.0020 * t * sk.weich(s, 0.85, 1.0)) * min(1, t * 8 + 0.35) - 0.0008 * sk.weich(s, -0.7, -1.0)
            mi = (a + b) / 2
            wj = mi + (ww - mi) * (1 - 0.026 * t ** 1.5)
            zk = z - 0.006 * t * np.cos(s * 1.4) + 0.009 * t ** 3 * np.abs(s) ** 8
            G[j] = np.stack([np.sin(wj) * r, -0.012 - np.cos(wj) * r, zk], 1)
        G[1:-1] = (G[:-2] + 2 * G[1:-1] + G[2:]) / 4
        o = formen.ringe(f'schoss_{i}', G, um=False)
        ri = np.array([np.sin((a + b) / 2), -np.cos((a + b) / 2), 0])
        if szene.normalen(o).mean(0) @ ri < 0:
            o.data.flip_normals()
        # leichte Form: mit umgeschlagener Kante an der oben liegenden Seite und am Saum, damit das Leder Dicke zeigt
        X = np.array([[G[j, k] for k in (0, 26, 56, 78, 89)] for j in (0, 7, 15, 25, 35, 45)])
        nn_ = X - np.array([0, -0.012, 0])
        nn_[..., 2] = 0
        nn_ /= np.linalg.norm(nn_, axis=2)[..., None]
        X = np.concatenate([X, (X - nn_ * 0.0050)[:, -1:]], 1)
        nn_ = np.concatenate([nn_, nn_[:, -1:]], 1)
        X = np.concatenate([X, (X - nn_ * 0.0050)[-1:]], 0)
        z_, s_ = X.shape[:2]
        f_ = [[u * s_ + v, u * s_ + v + 1, (u + 1) * s_ + v + 1, (u + 1) * s_ + v] for u in range(z_ - 1) for v in range(s_ - 1)]
        form.append(szene.netz(f'schoss_{i}', X.reshape(-1, 3), f_))
        if szene.normalen(form[-1]).mean(0) @ ri < 0:
            form[-1].data.flip_normals()
        szene.unterteilen(o, 1)
        P = szene.punkte(o)
        rd = rand_abstand(o)
        h = saumkante(rd, 0.0060, 0.0012, 0.0012) - 0.0011 * np.exp(-((rd - 0.0092) / 0.0009) ** 2) + 0.0012 * sk.rauschen(P, 26, 3, i) + sk.knitter(P, 13, 0.0016, i)
        sk.verschieben(o, h * sk.weich(P[:, 2], ZO, ZO - 0.012))
        szene.merkmal(o, 'fleck', 0.45 * sk.weich(P[:, 2], 0.50, 0.43) * (0.5 + 0.5 * sk.rauschen(P, 14, 2, 8)).clip(0, 1))
        sk.dicke(o, 0.0034, nach_aussen=-1)
        material.zuweisen(o, _koller_leder())
        aus.append(o)
    f_ = zusammen('schoesse', *form)
    sichern('s_schoesse_form', f_)
    sichern('s_schoesse', zusammen('schoesse', *aus))


def _koller_leder():
    return bpy.data.materials.get('kollerleder') or material.leder(FARBE['koller'], 'kollerleder', schmutz=0.28, glanz=0.35)


def koller_fein():
    g = g_()
    o = holen('s_koller_roh')['koller']
    fein(o, 2)
    P = szene.punkte(o)
    h = 0.0010 * sk.rauschen(P, 34, 3, 6) + sk.knitter(P, 17, 0.0016, 11)
    litze = np.zeros(len(P))
    for s, x in (('l', 1), ('r', -1)):
        t, d = armlage(P, g, s)
        S, E, H = g[f'{s}-shoulder'], g[f'{s}-elbow'], g[f'{s}-hand']
        m = (P[:, 0] * x > 0.10)
        # Schulternaht: Ärmel ist angesetzt, mit kleinem Wulst
        na = P[:, 0] * x - (S[0] * x + 0.004) - 0.20 * (0.80 - P[:, 2])
        h += np.where(P[:, 2] > 0.725, -0.0014 * np.exp(-(na / 0.0014) ** 2) + 0.0020 * np.exp(-((na - 0.0045) / 0.0028) ** 2), 0)
        # Verschnürung den Ärmel entlang (Außenseite): Naht und Knöpfe
        L = formen.kurve([S + np.array([x * 0.03, 0, 0.02]), E + np.array([x * 0.04, 0.012, 0.02]), H + np.array([x * 0.02, 0.01, 0.02])], 80)
        L, _ = linie_auf(o, L, 80)
        h += m * sk.naht(P, L, 0.0024, 0.0014, 0.010)
        dl, _ = sk.linie_abstand(P, L)
        litze = np.maximum(litze, m * sk.weich(np.abs(dl - 0.0055), 0.0020, 0.0012))
    h += 0.0009 * litze
    sk.verschieben(o, h)
    szene.merkmal(o, 'tonung', np.ones((len(P), 3)) - litze[:, None] * [0.30, 0.36, 0.40])
    szene.merkmal(o, 'fleck', 0.25 * (0.5 + 0.5 * sk.rauschen(P, 9, 2, 8)).clip(0, 1))
    sk.dicke(o, 0.0024, nach_aussen=-1)
    material.zuweisen(o, _koller_leder())
    sichern('s_koller', o)


def _brustform(n=360, m=130):
    """Brust- und Rückenplatte als geschlossene Röhre: Ringe mit eigener Rundung, vorn mit Grat."""
    from scipy.interpolate import PchipInterpolator
    tab = np.array([  # z, halbe Breite, vorn, hinten
        (0.612, 0.1090, -0.1390, 0.0550), (0.617, 0.1040, -0.1330, 0.0500), (0.627, 0.1020, -0.1325, 0.0490), (0.650, 0.1055, -0.1410, 0.0520), (0.690, 0.1150, -0.1470, 0.0600),
        (0.730, 0.1225, -0.1440, 0.0670), (0.765, 0.1220, -0.1360, 0.0680), (0.795, 0.1110, -0.1130, 0.0630), (0.820, 0.0980, -0.0880, 0.0550), (0.845, 0.0850, -0.0640, 0.0440)])
    zz = np.linspace(tab[0, 0], tab[-1, 0], m)
    q = PchipInterpolator(tab[:, 0], tab[:, 1:])(zz)
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    G = []
    for z, (b, v, h) in zip(zz, q):
        c, s = np.cos(w), np.sin(w)
        ym = -0.030 - 0.010 * sk.weich(z, 0.74, 0.62)
        ex = 2.25
        k = (np.abs(c) ** ex + np.abs(s) ** ex) ** (-1 / ex)
        x = b * s * k
        y = np.where(c > 0, ym + (v - ym) * c * k, ym + (h - ym) * -c * k)
        # Grat vorn, unten am stärksten; hinten leichte Mulde an der Wirbelsäule
        gr = sk.weich(z, 0.80, 0.70)
        y = y - np.where(c > 0, 0.0085 * gr * np.exp(-np.abs(x) / 0.020), 0) - np.where(c < 0, 0.006 * np.exp(-(x / 0.016) ** 2) * sk.weich(z, 0.63, 0.70), 0)
        G.append(np.stack([x, y, np.full(n, z)], 1))
    return np.array(G), zz, w


def harnisch():
    """Brust- und Rückenharnisch: Grat, umgebördelte Kanten, Niete, Schulterriemen mit Schuppen, Seitenriemen."""
    ko = holen('s_koller_roh')['koller']
    Q = szene.punkte(ko)
    rumpf = schneiden(ko, np.where(Q[:, 2] < 0.74, 0.135, 0.118) - np.abs(Q[:, 0]), 'rumpf')
    G, zz, w = _brustform()
    o = formen.aussen_richten(formen.ringe('platte', G))
    sk.anlegen(o, rumpf, 0.0035)
    sk.glaetten(o, 4, 0.5)
    st = material.stahl('#968f84', 'harnischstahl', rost=0.22)
    teile, leicht = [], []

    def schnitt(P, seite):
        x, y, z = P.T
        x = np.abs(x)
        # Halsausschnitt, Armloch, Trennung vorn/hinten
        if seite == 'vorn':
            hals = np.where(x < 0.095, (0.792 + 0.045 * (x / 0.06) ** 2.2) - z, 1)
            arm = np.interp(z, [0.60, 0.700, 0.730, 0.760, 0.790, 0.845], [0.2, 0.140, 0.1130, 0.0985, 0.0915, 0.0880]) - x
            tr = (-0.0355 - y)
        else:
            hals = np.where(x < 0.095, (0.826 + 0.022 * (x / 0.06) ** 2.2) - z, 1)
            arm = np.interp(z, [0.60, 0.700, 0.730, 0.760, 0.790, 0.845], [0.2, 0.140, 0.1150, 0.1030, 0.0950, 0.0900]) - x
            tr = (y + 0.0325)
        return np.minimum.reduce([hals, arm, np.where(z < 0.76, tr, 1.0) if seite == 'vorn' else np.where(z < 0.76, tr, 1.0), np.where(z >= 0.76, tr, 1.0)])
    for seite in ('vorn', 'hinten'):
        p = schneiden(o, schnitt(szene.punkte(o), seite), f'platte_{seite}')
        rl = max(sk.randschleifen(p), key=len)
        leicht.append(szene.kopie(p, f'platte_{seite}'))
        szene.unterteilen(p, 1)
        P = szene.punkte(p)
        rd = rand_abstand(p)
        h = 0.0004 * sk.rauschen(P, 34, 2, 5) + 0.0030 * sk.weich(rd, 0.0050, 0.0018)       # Hammerspuren, Rand steht auf
        for ab in (0.0085, 0.0112):                                                             # zwei gezogene Zierlinien
            h -= 0.0011 * np.exp(-((rd - ab) / 0.0008) ** 2)
        if seite == 'vorn':     # Dellen vom letzten Gefecht
            for c, r in (((0.052, -0.14, 0.705), 0.013), ((-0.040, -0.15, 0.662), 0.010)):
                h -= 0.0024 * sk.maske_kugel(P, c, r)
            L = np.array([[-0.075, -0.13, 0.735], [-0.02, -0.16, 0.700]])
            L, _ = linie_auf(p, L, 20)
            d, l = sk.linie_abstand(P, L)
            h -= 0.0009 * np.exp(-(d / 0.0008) ** 2)
        sk.verschieben(p, h)
        szene.merkmal(p, 'tonung', np.ones((len(P), 3)) * (1 - 0.34 * np.exp(-((rd - 0.0098) / 0.0035) ** 2))[:, None])
        # Randwulst
        ru = sk.wulst(formen.kurve(rl, 420), 0.0024, True, 'randwulst', 0.8, None, 8)
        sk.dicke(p, 0.0022, nach_aussen=-1)
        # Niete auf dem Rand
        K_ = formen.kurve(rl, 1200)
        O, N, _ = anziehen(p, K_)
        mi = K_.mean(0)
        nie = []
        for i in range(0, 1200, 44):
            zur = mi - K_[i]
            q = K_[i] + zur / np.linalg.norm(zur) * 0.0155
            raus = (q - [0, -0.03, q[2]]) / np.linalg.norm(q - [0, -0.03, q[2]])
            q, nn, _ = anziehen(p, (q + raus * 0.012)[None])      # von außen ansetzen, sonst sitzt die Niete innen
            nn = nn[0] * np.sign(nn[0] @ raus)
            nie.append(knopf(q[0], nn, 0.0032, 0.0020, 'niet'))
        nie = zusammen(f'niete_{seite}', *nie)
        material.zuweisen(p, st)
        material.zuweisen(ru, st)
        material.zuweisen(nie, material.messing('#b98f4a', 'niete'))
        teile += [zusammen(f'platte_{seite}', p, ru), nie]
    # Schulterriemen: Leder mit Stahlschuppen, vorn eine Schnalle
    ganz = zusammen('ziel', *[szene.kopie(t, 'z') for t in teile], szene.kopie(rumpf, 'z'))
    le = material.leder('#4a2c19', 'harnischriemen', schmutz=0.2)
    rie, rief = [], []
    for x in (1, -1):
        L = formen.kurve([(x * 0.070, -0.098, 0.800), (x * 0.0745, -0.070, 0.845), (x * 0.0765, -0.020, 0.868), (x * 0.0745, 0.030, 0.852), (x * 0.070, 0.062, 0.810)], 60)
        Li, _ = linie_auf(ganz, L, 60)
        no = Li - np.array([x * 0.066, -0.018, 0.790])
        no /= np.linalg.norm(no, axis=1)[:, None]
        for _ in range(8):
            Li[1:-1] = (Li[:-2] + 2 * Li[1:-1] + Li[2:]) / 4
        Li = Li + no * 0.0040
        rm = riemen(Li, no, 0.024, 0.0034, 'schulterriemen', 0.15, 13)
        rief.append(raster(rm, 26, (0, 14, 29, 44, 59), (0, 12, 13, 25), (False, False), 'schulterriemen'))
        material.zuweisen(rm, le)
        rie.append(rm)
        T_ = np.gradient(Li, axis=0)
        T_ /= np.linalg.norm(T_, axis=1)[:, None]
        for i in range(9, 53, 5):
            q = np.cross(no[i], T_[i])
            s = formen.ringe('schuppe', [formen.ring(Li[i] + no[i] * a + T_[i] * 0.0008, rx, ry, 28, no[i], q, 3.0) for a, rx, ry in ((0.0016, 0.0035, 0.0112), (0.0030, 0.0036, 0.0112), (0.0040, 0.0025, 0.0095), (0.0043, 0.0005, 0.004))], True, True)
            formen.aussen_richten(s)
            material.zuweisen(s, st)
            rie.append(s)
            for y in (-0.0075, 0.0075):
                nq = knopf(Li[i] + no[i] * 0.0040 + q * y, no[i], 0.0014, 0.0010, 'n')
                material.zuweisen(nq, material.messing('#b98f4a', 'niete2') if not bpy.data.materials.get('niete2') else bpy.data.materials['niete2'])
                rie.append(nq)
    for x in (1, -1):       # Seitenriemen
        for z in (0.650, 0.690):
            L = [(x * 0.112, -0.075, z), (x * 0.135, -0.034, z + 0.001), (x * 0.115, 0.012, z)]
            Li, _ = linie_auf(ganz, formen.kurve(L, 30), 30)
            no = Li - np.array([0, -0.034, z])
            no /= np.linalg.norm(no, axis=1)[:, None]
            rm = riemen(Li + no * 0.0022, no, 0.0125, 0.0026, 'seitenriemen', 0.2, 9)
            material.zuweisen(rm, le)
            rie.append(rm)
            i = 11
            c, t = Li[i] + no[i] * 0.0050, np.cross([0, 0, 1.0], no[i])
            e = 0.0085
            q = np.array([c + t * (a * e * 0.8) + np.array([0, 0, b_ * e]) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
            s = sk.wulst(formen.kurve(q, 41)[:-1], 0.0013, True, 'schnalle', 1, None, 8)
            material.zuweisen(s, st)
            rie.append(s)
    sichern('s_harnisch_form', *leicht, zusammen('schulterriemen', *rief))
    sichern('s_harnisch', *teile, zusammen('riemen', *rie))


def harnisch_licht():
    """Leichte Fassung der beiden Platten als geordnetes Netz: Spalten und Reihen laufen genau an Saum, Armloch und Halsausschnitt
    entlang, jede Kante ist ein schmales Stück nach innen umgelegt. So bleibt der untere Rand eine glatte Linie."""
    from scipy.spatial import cKDTree
    L = holen('s_harnisch_form')
    aus = []
    sp = np.array([0, 0.07, 0.17, 0.28, 0.39, 0.5, 0.61, 0.72, 0.83, 0.93, 1.0])
    ze = np.array([0, 0.045, 0.22, 0.42, 0.57, 0.72, 0.86, 1.0])
    for seite, y0 in (('vorn', -0.036), ('hinten', -0.032)):
        o = L[f'platte_{seite}']
        fein(o, 1)
        P, N = szene.punkte(o), szene.normalen(o)
        w = np.asarray(max(sk.randschleifen(o), key=len), float)
        ecke = [int(np.argmin(np.linalg.norm(w - e_, axis=1))) for e_ in ((-0.110, y0, 0.608), (0.110, y0, 0.608), (0.0885, y0, 0.848), (-0.0885, y0, 0.848))]
        w, n = np.roll(w, -ecke[0], 0), len(w)
        ecke = [(e_ - ecke[0]) % n for e_ in ecke]
        if ecke[1] > ecke[3]:
            w = np.roll(w[::-1], 1, 0)
            ecke = [(-e_) % n for e_ in ecke]
        assert ecke == sorted(ecke), ecke

        def bahn(a, b, t):
            q = w[np.arange(a, b + 1) % n]
            k = len(q)
            q = np.concatenate([q[:1], gaussian_filter1d(q, 5.0, axis=0, mode='nearest')[1:-1], q[-1:]]) if k > 12 else q
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
            return np.stack([np.interp(t * l[-1], l, q[:, i]) for i in range(3)], 1)
        unten, rechts, oben, links = bahn(0, ecke[1], sp), bahn(ecke[1], ecke[2], ze), bahn(ecke[2], ecke[3], sp)[::-1], bahn(ecke[3], n, ze)[::-1]
        a, b = sp[None, :, None], ze[:, None, None]
        G = (1 - b) * unten[None] + b * oben[None] + (1 - a) * links[:, None] + a * rechts[:, None]
        G -= (1 - a) * (1 - b) * unten[0] + a * (1 - b) * unten[-1] + (1 - a) * b * oben[0] + a * b * oben[-1]
        z, s = G.shape[:2]
        baum = cKDTree(P)
        i = baum.query(G.reshape(-1, 3))[1]
        innen = np.zeros((z, s), bool)
        innen[1:-1, 1:-1] = True
        Q = np.where(innen.reshape(-1, 1), P[i], G.reshape(-1, 3))
        F = [[u * s + v, u * s + v + 1, (u + 1) * s + v + 1, (u + 1) * s + v] for u in range(z - 1) for v in range(s - 1)]
        rand = [v for v in range(s)] + [u * s + s - 1 for u in range(1, z)] + [(z - 1) * s + v for v in range(s - 2, -1, -1)] + [u * s for u in range(z - 2, 0, -1)]
        k = len(Q)
        Q = np.vstack([Q, Q[rand] - N[i][rand] * 0.0035])
        m = len(rand)
        F += [[rand[(j + 1) % m], rand[j], k + j, k + (j + 1) % m] for j in range(m)]
        q = szene.netz(f'platte_{seite}', Q, F)
        if (szene.normalen(q)[:k] * N[i]).sum() < 0:
            q.data.flip_normals()
        q.data.shade_smooth()
        aus.append(q)
        szene.loeschen(o)
    sichern('s_harnisch_licht', *aus)


def kragen():
    """Weißer Leinenkragen mit Spitzenkante liegt über dem Harnisch."""
    ha = holen('s_harnisch')
    ziel = zusammen('ziel', *[szene.kopie(ha[k], 'z') for k in ('platte_vorn', 'platte_hinten', 'riemen')], holen('s_koller_roh')['koller'])
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    n, m = 241, 41
    e = np.radians(168)
    w = np.linspace(-1, 1, n) * e
    M = np.array([0, -0.004, 0.0])
    ri = np.stack([np.sin(w), np.cos(w), 0 * w], 1)
    z = 0.866 - 0.030 * (np.abs(w) / e) ** 2.2
    r = gaussian_filter1d(0.2 - strahl(ko, M + ri * 0.2 + np.c_[0 * w, 0 * w, z], -ri, 0.2), 6, mode='nearest') + 0.004
    prof = formen.kurve([(0.000, -0.016, 0), (0.001, 0.000, 0), (0.004, 0.009, 0), (0.0095, 0.0115, 0), (0.0160, 0.006, 0), (0.0230, -0.004, 0), (0.033, -0.014, 0), (0.046, -0.022, 0)], m)[:, :2]
    v = np.linspace(0, 1, m)
    ende = np.abs(w) / e
    K_ = []
    for i, (a, b) in enumerate(prof):
        lang = 1 + 0.32 * sk.weich(ende, 0.50, 1.0) * v[i] ** 2 + 0.05 * v[i] ** 3 * np.abs(np.sin(w * 13))
        p = M + ri * (r + a * lang)[:, None]
        p[:, 2] += z + np.where(b < 0, b * lang, b)
        K_.append(p)
    o = formen.ringe('kragen', np.array(K_), um=False)
    if szene.normalen(o)[n * (m // 2) + n // 2][2] < 0:
        o.data.flip_normals()
    P = szene.punkte(o)
    vv = np.repeat(v, n)
    sk.verschieben(o, (0.0030 * np.sin(np.tile(w, m) * 9 + 1) + 0.0024 * sk.rauschen(P, 22, 2, 4)) * vv ** 1.5)
    # auflegen: von oben messen, wie hoch Harnisch und Riemen liegen, weich darüber spannen
    P = szene.punkte(o)
    d = strahl(ziel, P + [0, 0, 0.12], np.tile([0, 0, -1.0], (len(P), 1)), 0.25)
    boden = np.where(np.isnan(d), -9, P[:, 2] + 0.12 - d).reshape(m, n)
    hoch = np.clip(boden + 0.0030 - P[:, 2].reshape(m, n), 0, 0.03) * sk.weich(v, 0.30, 0.45)[:, None]
    hoch = gaussian_filter(maximum_filter(hoch, (5, 9)), (3, 5), mode='nearest')
    P[:, 2] += hoch.ravel()
    szene.setze_punkte(o, P)
    form = raster(o, n, (0, 8, 15, 24, 32, 40), np.linspace(0, n - 1, 17).astype(int), name='kragen', offen=True)
    if szene.normalen(form).mean(0)[2] < 0:
        form.data.flip_normals()
    sichern('s_kragen_form', form)
    szene.unterteilen(o, 2)
    P = szene.punkte(o)
    rd = rand_abstand(o)
    U = np.arctan2(P[:, 0], P[:, 1] + 0.004)
    aussen = np.hypot(P[:, 0], P[:, 1] + 0.004) > 0.060
    sp = aussen * sk.weich(rd, 0.013, 0.012)       # Spitze: Bögen und Löcher
    bo = np.abs(np.sin(U * 26))
    loch = sp * (sk.weich(np.hypot((np.mod(U * 26 / np.pi, 1) - 0.5) * 0.0085, rd - 0.0066), 0.0024, 0.0016) + sk.weich(np.hypot((np.mod(U * 26 / np.pi + 0.5, 1) - 0.5) * 0.0085, rd - 0.0100), 0.0014, 0.0009))
    h = sk.knitter(P, 26, 0.0009, 8) + aussen * saumkante(rd, 0.0130, 0.0010, 0.0) + sp * (0.0008 * bo) - 0.0016 * loch
    sk.verschieben(o, h)
    szene.merkmal(o, 'tonung', np.ones((len(P), 3)) - np.clip(loch, 0, 1)[:, None] * [0.55, 0.58, 0.62])
    sk.dicke(o, 0.0012)
    material.zuweisen(o, material.leinen('#ddd6c6', 'kragenleinen', schmutz=0.12, muster=0.6))
    sichern('s_kragen', o)


def guertel():
    """Schwertgurt um die Taille, darüber sitzt die Schnalle; links hängt die Scheide."""
    ha, ko, sch = holen('s_harnisch'), holen('s_koller_roh')['koller'], holen('s_schoesse')['schoesse']
    ZG = 0.5960
    M = np.array([0, -0.014, ZG])
    Q = szene.punkte(ko)
    ko = schneiden(ko, np.where(Q[:, 2] < 0.70, 0.130 - np.abs(Q[:, 0]), -1), 'rumpf')
    o, L, R = ringband([ko, ha['platte_vorn'], ha['platte_hinten'], sch], M, (0, 0, 1), (0, -1, 0), 0.026, 0.0036, 0.0034, 260, 17, 0.12, 'guertel', 0.3, 5.0)
    sp = np.linspace(0, 260, 22, endpoint=False).astype(int)
    form = zusammen('guertel', raster(o, 260, (18, 32), sp), raster(o, 260, (32, 33, 6), sp))
    P = szene.punkte(o)
    mi = np.vstack([L, L[:1]])
    for dz in (-0.0096, 0.0096):
        sk.verschieben(o, sk.naht(P, mi + [0, 0, dz], 0.0012, 0.0007, 0.0055))
    c, n = L[0], np.array([0, -1.0, 0])
    e = 0.0175
    q = formen.kurve(np.array([(x * e, 0, z * e) for x, z in ((-0.9, -1), (0, -1.05), (0.9, -1), (0.98, 0), (0.9, 1), (0, 1.05), (-0.9, 1), (-0.98, 0), (-0.9, -1))]), 97)[:-1]
    rahmen = sk.wulst(q + c + n * 0.0050, 0.0030, True, 'rahmen', 0.8, None, 12)
    dorn = sk.wulst(formen.kurve(c + np.array([(-e * 0.9, -0.0065, 0), (0, -0.0085, 0.0004), (e * 0.98, -0.0088, 0)]), 20), np.linspace(0.0023, 0.0014, 20), False, 'dorn', 1, None, 10)
    lr = raster(rahmen, 12, np.arange(0, 97, 12), range(0, 12, 4), name='rahmen')
    le = material.leder(FARBE['guertel'], 'gurtleder', schmutz=0.15)
    ms = material.messing('#b8914f', 'gurtmessing')
    material.zuweisen(o, le)
    for t in (rahmen, dorn):
        material.zuweisen(t, ms)
    # Scheide: hängt an zwei Riemen an seiner linken Hüfte, Spitze nach hinten unten
    i = int(np.argmin(np.abs(np.arctan2(R[:, 0], -R[:, 1]) - 1.45)))
    p0 = L[i] + R[i] * 0.018 + [0, 0, -0.020]
    d = np.array([0.10, 0.50, -0.86])
    d /= np.linalg.norm(d)
    qu = np.cross(d, R[i])
    qu /= np.linalg.norm(qu)
    nr = np.cross(qu, d)
    ks = []
    for t, a, b in ((0, 0.0120, 0.0062), (0.002, 0.0134, 0.0072), (0.018, 0.0132, 0.0070), (0.019, 0.0118, 0.0060), (0.16, 0.0106, 0.0052), (0.30, 0.0088, 0.0046), (0.330, 0.0082, 0.0043), (0.331, 0.0096, 0.0054), (0.375, 0.0064, 0.0044), (0.384, 0.0050, 0.0050), (0.390, 0.0020, 0.0020)):
        ks.append(formen.ring(p0 + d * t + nr * (-0.010 * (t / 0.39) ** 2), b, a, 32, d, qu, 2.6))
    scheide = formen.aussen_richten(formen.ringe('scheide', ks, True, True))
    fs = raster(scheide, 32, (2, 5, 8, 10), (2, 10, 18, 26), (True, True), 'scheide')
    szene.unterteilen(scheide, 2)
    P = szene.punkte(scheide)
    t = (P - p0) @ d
    metall = np.maximum(sk.weich(t, 0.0195, 0.0185), sk.weich(t, 0.3300, 0.3310))
    sk.verschieben(scheide, 0.0005 * sk.rauschen(P, 40, 2, 1) - 0.0010 * (1 - metall) * np.exp(-(((P - p0) @ qu) / 0.0008) ** 2))
    me = schneiden(scheide, metall - 0.5, 'beschlag')
    lt = schneiden(scheide, 0.5 - metall, 'huelse')
    material.zuweisen(me, material.stahl('#a0988c', 'beschlag', rost=0.3))
    material.zuweisen(lt, material.leder('#2b1a12', 'scheidenleder2', schmutz=0.15))
    rie, rif = [], []
    for wi, tt in ((1.05, 0.012), (1.95, 0.085)):
        j = int(np.argmin(np.abs(np.mod(np.arctan2(R[:, 0], -R[:, 1]), 2 * np.pi) - wi)))
        a, b = L[j] + R[j] * 0.0035, p0 + d * tt + nr * 0.0065
        q = formen.kurve([a, (a + b) / 2 + R[j] * 0.006, b], 26)
        rm = riemen(q, np.tile((R[j] + R[i]) / 2, (26, 1)), 0.0125, 0.0024, 'gehenk', 0.2, 9)
        material.zuweisen(rm, le)
        rie.append(rm)
        rif.append(raster(rm, 18, (0, 13, 25), (0, 8), name='gehenk', offen=True))
    sichern('s_guertel_form', zusammen('guertel', form, lr), zusammen('scheide', fs, *rif))
    sichern('s_guertel', zusammen('guertel', o, rahmen, dorn), zusammen('scheide', me, lt, *rie))


def _aufsetzen(obs, R, c):
    for t in obs:
        szene.setze_punkte(t, szene.punkte(t) * K.KOPF @ R.T + c)


def _baum(o):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(szene.punkte(o).tolist(), szene.dreiecke(o).tolist())


def helm():
    """Offener Helm (Morion): getriebene Haube, hoher Kamm, bootsförmige Krempe, Messingrosetten, Wangenklappen, Kinnriemen."""
    hin, _ = K.kopfmass()
    c = hin([0, -0.022, 0.9585])
    n = 240
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)   # 0 = vorn
    kx, ky = 0.0600, 0.0725
    prof = formen.kurve([(0.015, 0.0815, 0), (0.25, 0.0800, 0), (0.50, 0.0735, 0), (0.72, 0.0610, 0), (0.88, 0.0430, 0), (0.965, 0.0230, 0), (1.0, 0.0060, 0), (1.035, -0.0010, 0)], 90)
    ringe = []
    for a, h, _ in prof:
        x, y = kx * a * np.sin(w), -ky * a * np.cos(w)
        ringe.append(np.stack([x, y, np.full(n, h)], 1))
    BR = 0.036 + 0.021 * np.abs(np.cos(w)) ** 3
    steig = lambda t: -0.0060 * np.sin(np.pi * t * 0.5) * np.abs(np.sin(w)) ** 2 + (0.034 * np.abs(np.cos(w)) ** 5) * t ** 2.0 - 0.010 * t * np.abs(np.sin(w)) ** 1.5  # noqa: E731
    rx, ry = kx * 1.035, ky * 1.035
    tt = np.linspace(0, 1, 34)[1:]
    for t in tt:
        r = BR * t
        ringe.append(np.stack([(rx + r) * np.sin(w), -(ry + r) * np.cos(w), -0.001 + steig(t)], 1))
    z = ringe[-1][:, 2]
    for f_, dz in ((0.0016, 0.0012), (0.0030, 0.0), (0.0030, -0.0022), (0.0012, -0.0036)):   # gerollte Kante
        r = BR + f_
        ringe.append(np.stack([(rx + r) * np.sin(w), -(ry + r) * np.cos(w), z + dz], 1))
    for t in tt[::-1][1:]:
        r = BR * t
        ringe.append(np.stack([(rx + r) * np.sin(w), -(ry + r) * np.cos(w), -0.001 + steig(t) - 0.0028], 1))
    for a, h in ((1.0, -0.002), (0.96, 0.006), (0.93, 0.012), (0.90, 0.018)):
        ringe.append(np.stack([kx * a * np.sin(w), -ky * a * np.cos(w), np.full(n, h)], 1))
    o = formen.aussen_richten(formen.ringe('helm', ringe, False, True))
    Pf = szene.punkte(o)[:len(ringe) * n].reshape(len(ringe), n, 3)     # leichte Form: Haube mit 20, Krempe mit 38 Ecken – die Krempe ist der Umriss
    fo = [ringnetz([Pf[z_][np.linspace(0, n, k_, endpoint=False).astype(int)] for z_, k_ in ((0, 9), (13, 18), (28, 20), (44, 20), (64, 20), (89, 20), (106, 28), (122, 38), (126, 38), (145, 24), (159, 16))], (True, False), 'helm')]
    # Kamm: Sichel von vorn nach hinten
    q = []
    al = np.linspace(-1, 1, 90)
    for u in al:
        y = -0.066 * np.sin(u * 1.38) / np.sin(1.38) * -1
        y0 = 0.0655 * u
        a = min(abs(y0) / ky, 0.97)
        boden = np.interp(a, prof[:, 0], prof[:, 1]) - 0.003
        hoch = 0.0300 * (1 - np.abs(u) ** 2.4) + 0.003
        ri = np.array([0, y0 * 0.55 / 0.0655 * 1.0, 1.0])
        ri /= np.linalg.norm(ri)
        p = np.array([0, y0, boden])
        d = 0.0022
        quer = np.array([1.0, 0, 0])
        q.append([p - quer * d * 2.6, p - quer * d * 1.3 + ri * 0.005, p - quer * d * 0.85 + ri * hoch * 0.88, p - quer * d * 1.25 + ri * hoch * 0.93, p - quer * d * 0.9 + ri * hoch * 1.02,
                  p + quer * d * 0.9 + ri * hoch * 1.02, p + quer * d * 1.25 + ri * hoch * 0.93, p + quer * d * 0.85 + ri * hoch * 0.88, p + quer * d * 1.3 + ri * 0.005, p + quer * d * 2.6])
    q = np.array(q)
    kamm = formen.aussen_richten(formen.ringe('kamm', q, True, True))
    fo.append(raster(kamm, 10, (0, 5, 13, 23, 34, 45, 55, 66, 76, 84, 89), (0, 4, 5, 9), (False, False), 'kamm'))
    fein(o, 1)
    fein(kamm, 1)
    P = szene.punkte(o)
    sk.verschieben(o, 0.0005 * sk.rauschen(P, 40, 2, 5) - 0.0022 * sk.maske_kugel(P, (0.050, -0.030, 0.045), 0.014) - 0.0010 * np.exp(-((np.hypot(P[:, 0] / kx, P[:, 1] / ky) - 1.34) / 0.018) ** 2) * (P[:, 2] < 0.03))
    ro = []
    ms = material.messing('#c09a55', 'rosetten')
    for i in range(14):
        a = 2 * np.pi * (i + 0.5) / 14
        p = np.array([kx * 1.0 * np.sin(a), -ky * 1.0 * np.cos(a), 0.0085])
        nn = np.array([np.sin(a), -np.cos(a), 0.15])
        ro.append(knopf(p, nn, 0.0043, 0.0026, 'rosette'))
        for j in range(6):
            b = j * np.pi / 3
            t1 = np.array([np.cos(a), np.sin(a), 0])
            ro.append(knopf(p + t1 * np.cos(b) * 0.0038 + np.array([0, 0, 1]) * np.sin(b) * 0.0038, nn, 0.0017, 0.0012, 'blatt'))
    ro = zusammen('rosetten', *ro)
    material.zuweisen(ro, ms)
    helm_f = zusammen('helm_fern', raster(o, n, (0, 60, 89, 126), np.linspace(0, n, 10, endpoint=False).astype(int), (True, False), 'helm'), raster(kamm, 10, (0, 12, 30, 45, 59, 77, 89), (0, 4, 9), (False, False), 'kamm'))
    # Federhülse hinten
    hu = formen.aussen_richten(formen.ringe('huelse', [formen.ring((0.010, 0.0640 + 0.004 * t, 0.010 + 0.022 * t), 0.0052 * f, 0.0040 * f, 24, (0, 0.18, 1.0)) for t, f in ((0, 0.9), (0.1, 1.05), (0.9, 1.1), (1.0, 1.25), (1.06, 1.0))], True, True))
    material.zuweisen(hu, ms)
    st = material.stahl(FARBE['stahl'], 'helmstahl', rost=0.22)
    material.zuweisen(o, st)
    material.zuweisen(kamm, st)
    R = formen.drehung('x', -4)
    _aufsetzen([o, kamm, ro, hu, helm_f, *fo], R, c)
    # Lederriemen: vom Helmrand an der Wange herab, unten schmaler, hinter dem Bart unter das Kinn
    le = material.leder('#3a2013', 'helmriemen', schmutz=0.15)
    ko = holen('s_kopf')['kopf']
    teile, wf = [], []
    ca = np.array([0, -0.0227, 0.9565])                      # hierfür wurden die Punkte gezeichnet (früherer, größerer Kopf)
    um = lambda q: (np.asarray(q, float) - ca) * K.KOPF + c  # noqa: E731
    for x in (1, -1):
        A, B_ = um([x * 0.0640, -0.020, 0.9525]), um([x * 0.0520, -0.044, 0.888])
        L = formen.kurve([A, (A + B_) / 2 + [x * 0.0040, 0.002, 0], B_], 40)
        no = np.tile(np.array([x * 0.96, -0.22, 0.10]), (40, 1))
        rm = riemen(L, no, 0.0118, 0.0024, 'wangenleder', 0.25, 9)
        material.zuweisen(rm, le)
        teile.append(rm)
        wf.append(raster(riemen(L + no * 0.0006, no, 0.0120, 0.0026, 'wange', 0.25, 9), 18, (0, 13, 26, 39), (0, 4, 8), name='wange', offen=True))
        if szene.normalen(wf[-1]).mean(0)[0] * x < 0:
            wf[-1].data.flip_normals()
        k = formen.kurve([B_ + [0, 0, 0.004], um([x * 0.044, -0.056, 0.868]), um([x * 0.030, -0.070, 0.8555]), um([x * 0.012, -0.076, 0.8500]), um([0, -0.077, 0.8492])], 40)
        baum = _baum(ko)
        nn = []
        for i in range(40):          # auf der Haut (über den Stoppeln) entlang führen
            o_, n__ = baum.find_nearest(k[i])[:2]
            o_, n__ = np.array(o_), np.array(n__)
            nn.append(n__)
            if i > 4:
                k[i] = o_ + n__ * 0.0050
        from scipy.ndimage import gaussian_filter1d
        k = gaussian_filter1d(k, 2.0, axis=0, mode='nearest')
        nn = gaussian_filter1d(np.array(nn), 4.0, axis=0, mode='nearest')
        rm = riemen(k, nn, 0.0072, 0.0022, 'kinnriemen', 0.2, 7)
        teile.append(rm)
        material.zuweisen(rm, le)
        wf.append(raster(riemen(k + nn * 0.0006, nn, 0.0076, 0.0022, 'kinnriemen', 0.2, 7), 14, (0, 8, 16, 24, 32, 39), (0, 6), name='kinnriemen', offen=True))
        mi_ = szene.normalen(wf[-1]).mean(0)
        if mi_ @ nn.mean(0) < 0:
            wf[-1].data.flip_normals()
    sichern('s_helm_form', zusammen('helm', *fo), zusammen('wangen', *wf), helm_f)
    sichern('s_helm', zusammen('helm', o, kamm), ro, hu, zusammen('wangen', *teile))


def busch():
    """Federbusch aus drei Straußenfedern: viele einzelne Fiederäste, oben überhängend."""
    hin, _ = K.kopfmass()
    c = hin([0, -0.022, 0.9585])
    R = formen.drehung('x', -4)
    fu = np.array([0.010, 0.066, 0.030]) * K.KOPF @ R.T + c
    kiele = [
        [(0, 0, 0), (0.004, 0.012, 0.038), (0.006, 0.040, 0.068), (0.004, 0.078, 0.066), (0.000, 0.106, 0.036), (-0.002, 0.114, 0.004)],
        [(0, 0, 0), (0.014, 0.010, 0.032), (0.028, 0.032, 0.050), (0.040, 0.062, 0.044), (0.046, 0.084, 0.016)],
        [(0, 0, 0), (-0.012, 0.012, 0.034), (-0.026, 0.036, 0.054), (-0.036, 0.068, 0.046), (-0.040, 0.090, 0.018)]]
    aus, fo = [], []
    for i, k in enumerate(kiele):
        L = formen.kurve(np.array(k) + fu, 160)
        T_ = np.gradient(L, axis=0)
        T_ /= np.linalg.norm(T_, axis=1)[:, None]
        quer = np.array([1.0, 0.0, 0.0]) + 0 * L
        quer -= T_ * np.einsum('ij,ij->i', quer, T_)[:, None]
        quer /= np.linalg.norm(quer, axis=1)[:, None]
        oben = np.cross(quer, T_)
        oben *= np.sign(oben[:, 2:3] + 1e-6)
        t = np.linspace(0, 1, 160)
        aus.append(sk.wulst(L, np.linspace(0.0016, 0.0005, 160), False, 'kiel', 1, None, 6))
        rng = np.random.default_rng(i)
        m = 5200
        j = rng.integers(6, 158, m)
        seite = rng.choice([-1, 1], m)
        lang = (0.010 + 0.014 * np.sin(np.pi * np.clip(t[j] * 0.80 + 0.16, 0, 1)) ** 0.8) * rng.uniform(0.75, 1.1, m) * (1.0 if i == 0 else 0.92)
        ri = quer[j] * seite[:, None] + T_[j] * 0.75 + oben[j] * rng.uniform(-0.15, 0.55, m)[:, None]
        h, _ = straehnen(L[j], ri, lang, 0.00055, zug=(0, 0.15, -1), biegung=0.85, glieder=6, ecken=3, unruhe=0.22, saat=i, flach=0.5, name='fieder')
        aus.append(h)
        # leichte Form: dicker, flacher Schlauch um den Kiel
        ks = []
        jj = [5, 26, 48, 70, 92, 112, 132, 148, 159]
        for a in jj:
            b = (0.010 + 0.014 * np.sin(np.pi * np.clip(t[a] * 0.80 + 0.16, 0, 1)) ** 0.8) * (0.90 if a < 159 else 0.35) * (1.0 if i == 0 else 0.92) * (0.45 if a == 5 else 1)
            p = L[a] - [0, 0, 0.0035]
            ks.append([p + quer[a] * b * 1.05 - oben[a] * b * 0.34, p + quer[a] * b * 0.50 + oben[a] * b * 0.30, p - quer[a] * b * 0.50 + oben[a] * b * 0.30, p - quer[a] * b * 1.05 - oben[a] * b * 0.34, p - oben[a] * b * 0.26])
        fo.append(formen.aussen_richten(formen.ringe('feder', np.array(ks), True, True)))
    o = zusammen('busch', *aus)
    P = szene.punkte(o)
    material.zuweisen(o, material.haar('#ffffff', 'federn', relief=0.45))
    L = formen.kurve(np.array(kiele[0]) + fu, 60)        # Fern-Form: ein breiter, weich gerundeter Busch
    ks = []
    for a, b, h in ((2, 0.010, 0.008), (16, 0.034, 0.014), (30, 0.052, 0.018), (45, 0.052, 0.018), (57, 0.026, 0.010)):
        p, z_ = L[a] - [0, 0, 0.006], np.array([1.0, 0, 0])
        T_ = L[min(a + 1, 59)] - L[a - 1]
        ob_ = np.cross(z_, T_ / np.linalg.norm(T_))
        ob_ *= np.sign(ob_[2] + 1e-6)
        ks.append([p + z_ * b, p + z_ * b * 0.45 + ob_ * h, p - z_ * b * 0.45 + ob_ * h, p - z_ * b, p - ob_ * h * 0.8])
    fernf = [formen.aussen_richten(formen.ringe('busch', np.array(ks), True, True))]
    sichern('s_busch_form', zusammen('busch', *fo), zusammen('busch_fern', *fernf))
    sichern('s_busch', o)


def schaerpe():
    """Feldbinde: von der rechten Schulter zur linken Hüfte, in Falten gelegt, geknotet, zwei Enden mit Fransen."""
    ha = holen('s_harnisch')
    ko, sch, gu = holen('s_koller_roh')['koller'], holen('s_schoesse')['schoesse'], holen('s_guertel')
    Q = szene.punkte(ko)
    ko = schneiden(ko, np.where(Q[:, 2] < 0.70, 0.133, 0.125) - np.abs(Q[:, 0]), 'rumpf')
    ziel = [ko, ha['platte_vorn'], ha['platte_hinten'], ha['riemen'], sch]
    S, H = np.array([-0.086, -0.018, 0.850]), np.array([0.112, -0.030, 0.585])
    a = np.cross(H - S, [0, 1.0, 0])
    a /= np.linalg.norm(a)
    B, n, m = 0.046, 320, 41
    M = (S + H) / 2 + [0, -0.010, 0]
    o, L, Ri = ringband(ziel, M, a, (0, -1, 0), B, 0.0022, 0.0050, n, m, 0.10, 'schaerpe', 0.4, 5.0, lambda w: -0.012 * np.cos(w))
    P = szene.punkte(o)
    reihe = np.arange(len(P)) // n        # 0…m-1 innen, danach außen
    w = np.tile(np.linspace(0, 2 * np.pi, n, endpoint=False), len(P) // n + 1)[:len(P)]
    b = np.where(reihe < m, np.linspace(1, -1, m)[np.minimum(reihe, m - 1)], np.linspace(-1, 1, m)[np.clip(reihe - m, 0, m - 1)])
    knot = np.exp(-(np.angle(np.exp(1j * (w - np.arctan2(*[(H - M) @ v for v in (np.cross([0, -1.0, 0], a), np.array([0, -1.0, 0]))])))) / 0.38) ** 2)
    wo = b * 9.5 + 1.1 * np.sin(w * 2 + 1) + 0.8 * np.sin(w * 5 + b * 2) + 1.4 * knot * b
    h = 0.0030 * (0.5 + 0.5 * np.sin(wo)) ** 1.6 + 0.0014 * np.sin(b * 21 + 2.0 * np.sin(w * 3)) * (0.5 + 0.5 * np.sin(w * 3 + 2)) + 0.0008 * sk.rauschen(P, 30, 2, 3)
    aussen = reihe >= m
    r = P - M
    r = r - np.outer(r @ a, a)
    r /= np.linalg.norm(r, axis=1)[:, None]
    P = P + r * (h * aussen)[:, None]
    P = P - np.outer(b * B * 0.5 * 0.42 * knot, a) * 1.0          # am Knoten zusammengerafft
    szene.setze_punkte(o, P)
    sp = np.linspace(0, n, 24, endpoint=False).astype(int)
    form = [raster(o, n, (m + 1, m + 13, m + 27, m + 39), sp, name='schaerpe')]
    fernf = [raster(o, n, (m + 1, m + 39), sp[::2], name='schaerpe')]
    # Knoten und Enden
    i = int(np.argmin(np.linalg.norm(L - H, axis=1)))
    kp, kn = L[i] + Ri[i] * 0.010, Ri[i]
    knoten = formen.ellipsoid(kp, (0.017, 0.017, 0.020)).netz('knoten', 0.0014)
    Pk = szene.punkte(knoten)
    dk = Pk - kp
    sk.verschieben(knoten, 0.0034 * np.sin(dk @ np.array([260.0, 60, 330]) + 2.2 * np.sin(dk @ np.array([-90.0, 110, 160]))) + 0.001 * sk.rauschen(Pk, 40, 2, 3))
    form.append(netz.verkleinern(szene.kopie(knoten, 'knoten'), 44, entspannen=0))
    stoff = [o, knoten]
    fransen = []
    t_ = np.cross([0, 0, 1.0], kn)
    t_ /= np.linalg.norm(t_)
    for e, (lang, breit, vers, dreh_) in enumerate(((0.150, 0.056, 0.016, 0.25), (0.118, 0.050, -0.020, -0.30))):
        nu, nv = 61, 80
        u, v = np.linspace(-1, 1, nu), np.linspace(0, 1, nv)
        G = np.zeros((nv, nu, 3))
        for j, vv in enumerate(v):
            br = breit / 2 * (0.24 + 0.76 * vv ** 0.6)
            fal = 0.0070 * np.sin(u * 5.2 + e * 1.3 + 0.8 * vv) * (0.35 + 0.65 * vv)
            G[j] = kp + np.outer(u * br + vers * vv ** 0.8 + 0.004 * np.sin(vv * 5 + e), t_) + np.outer(fal + 0.004 + 0.022 * np.sin(vv * 1.5) - 0.012 * vv + 0.006 * e, kn) + np.array([0, 0, 1.0]) * (-0.008 - lang * vv - 0.010 * vv * u * dreh_)[:, None]
        en = formen.ringe('ende', G, um=False)
        for z in [sch] + [gu['guertel']]:
            sk.anlegen(en, z, 0.0050)
        if szene.normalen(en).mean(0) @ kn < 0:
            en.data.flip_normals()
        # leichte Form: Tuch und Fransen als ein Stück, etwas weiter vom Schoß weg
        F_ = szene.punkte(en).reshape(nv, nu, 3)[np.ix_((0, 16, 38, 60, 79), (0, 12, 24, 36, 48, 60))] + kn * (0.004 + 0.010 * np.array([0, 0.5, 1, 1, 1]))[:, None, None]
        F_ = np.concatenate([F_, F_[-1:] + [0, 0, -0.016]], 0)
        fe = formen.ringe('ende', F_, um=False)
        if szene.normalen(fe).mean(0) @ kn < 0:
            fe.data.flip_normals()
        form.append(fe)
        fernf.append(raster(en, nu, (0, 38, 79), (0, 60), name='ende', offen=True))
        G2 = szene.punkte(en).reshape(nv, nu, 3)
        for uu in np.linspace(0, nu - 1, 46):      # Fransen
            k0 = int(uu)
            p = G2[-2, k0]
            q = formen.kurve([p, p + [0, 0, -0.008], p + [0.001 * np.sin(uu * 3), 0.001 * np.cos(uu * 2), -0.017]], 6)
            fransen.append(sk.wulst(q, 0.0008, False, 'franse', 1, None, 5))
        fein(en, 1)
        sk.verschieben(en, sk.knitter(szene.punkte(en), 24, 0.0010, 8) + saumkante(rand_abstand(en), 0.0045, 0.0009, 0.0006))
        sk.dicke(en, 0.0014)
        stoff.append(en)
    mt = material.wolle(BUNT, 'schaerpentuch', schmutz=0.06, muster=0.7)
    gold = material.wolle('#efe9dc', 'fransengarn', schmutz=0.05)
    for t in stoff:
        material.zuweisen(t, mt)
    fr = zusammen('fransen', *fransen)
    material.zuweisen(fr, gold)
    sichern('s_schaerpe_form', zusammen('schaerpe', *form), zusammen('schaerpe_fern', *fernf))
    sichern('s_schaerpe', zusammen('schaerpe', *stoff), fr)


def stiefel():
    """Stulpenstiefel: Schaft mit Gehfalten, breite umgeschlagene Stulpe, Sporenleder, Sohle mit Absatz."""
    g = g_()
    hs = holen('koerper')['hilfshaut']
    ob_, so_ = material.leder(FARBE['stiefel'], 'stiefelleder', schmutz=0.5), material.leder('#2a1c12', 'stiefelsohle', schmutz=0.6, glanz=0.1)
    innen_ = material.leder('#7a5633', 'stiefelinnen', schmutz=0.3, glanz=0.2)
    alle, form = [], []
    for s, x in (('l', 1), ('r', -1)):
        kn, kne = g[f'{s}-ankle'], g[f'{s}-knee']
        ZS = 0.158
        f = lambda P: np.minimum(np.where(P[:, 0] * x > 0, 1.0, -1.0), 0.222 - P[:, 2])      # Schaft reicht bis unter die Hose  # noqa: E731,B023
        o = zuschnitt(f, f'stiefel_{s}', 3, hs)
        P = szene.punkte(o)
        zeh = g[f'{s}-toe-2-4']
        a = zeh - kn
        a[2] = 0
        a /= np.linalg.norm(a)
        q = np.array([-a[1], a[0], 0])
        l, b = (P - kn) @ a, (P - kn) @ q
        lmax = l.max()
        vorn = sk.weich(l, lmax - 0.055, lmax - 0.008) * sk.weich(P[:, 2], 0.08, 0.05)
        P = P + q * (b * 0.06 * vorn + 0.0010 * np.sign(b) * vorn)[:, None] + a * (0.0065 * vorn)[:, None]
        P[:, 2] += 0.0055 * sk.weich(P[:, 2], 0.0, 0.02) * vorn + 0.005
        szene.setze_punkte(o, P)
        aufblasen(o, 0.0046 + 0.0050 * sk.weich(P[:, 2], 0.05, 0.13), 14)
        P = szene.punkte(o)
        l, b = (P - kn) @ a, (P - kn) @ q
        u = (kne - kn) / np.linalg.norm(kne - kn)
        h = 0.0014 * sk.rauschen(P, 22, 3, 3 + x)
        h += sk.falten_stauch(P, kn + u * 0.030 + a * 0.004, u, 0.045, 0.0090, 5, None, 0.8, 5 + x)
        h += sk.falten_stauch(P, kn + u * 0.080, u, 0.030, 0.0040, 3, None, 1.0, 9 + x)
        oben = sk.weich(P[:, 2], 0.012, 0.022)
        lb = 0.055
        for i, dl in enumerate((-0.009, -0.001, 0.008)):
            wo = l - lb - dl - 0.004 * np.sin(b * 60 + i) - 0.10 * b * b / 0.02
            h += oben * sk.weich(P[:, 2], 0.07, 0.05) * sk.weich(np.abs(b), 0.034, 0.015) * (-0.0020 * np.exp(-(wo / 0.0022) ** 2) + 0.0009 * np.exp(-((wo - 0.004) / 0.0022) ** 2))
        sk.verschieben(o, h)
        sk.verschieben(o, np.where(np.abs(b) < 0.004, 1, 0) * 0.0016 * (l < 0) * sk.weich(P[:, 2], 0.05, 0.07))   # Naht hinten
        # Sohle mit Absatz
        P = szene.punkte(o)
        uu = P[P[:, 2] < 0.024]
        w = np.arctan2((uu - kn) @ q, (uu - kn) @ a - 0.031)
        r = np.hypot((uu - kn) @ q, (uu - kn) @ a - 0.031)
        n = 144
        ww = np.linspace(-np.pi, np.pi, n, endpoint=False)
        R = np.array([r[np.abs((w - t + np.pi) % (2 * np.pi) - np.pi) < 0.06].max() for t in ww])
        R = gaussian_filter1d(R, 1.6, mode='wrap') + 0.0015
        um = kn * [1, 1, 0] + a * 0.031 + np.outer(np.cos(ww) * R, a) + np.outer(np.sin(ww) * R, q)
        L = (um - kn) @ a
        gelenk = 0.0090 * sk.maske_band(L, -0.004, 0.034, 0.005)
        ks = []
        for z_, e in ((0.0, -0.0010), (0.0008, 0.0), (0.0055, 0.0006), (0.0062, -0.0003), (0.0070, 0.0006), (0.0125, 0.0002), (0.0145, -0.0020), (0.0160, -0.0070)):
            p = um + (um - um.mean(0)) / np.linalg.norm(um - um.mean(0), axis=1)[:, None] * e
            p[:, 2] = np.maximum(z_, gelenk + z_ * 0.55)
            ks.append(p)
        so = formen.aussen_richten(formen.ringe(f'sohle_{s}', ks, True, True))
        af = a * 0.88
        # Sporenleder: breiter Riemen über den Spann
        teile = []
        for sg in (-1, 1):
            pk = [kn + af * -0.020 + q * sg * 0.030 + [0, 0, 0.004], kn + af * 0.010 + q * sg * 0.030 + [0, 0, 0.012], kn + af * 0.034 + q * sg * 0.012 + [0, 0, 0.022]]
            pl, nl = linie_auf(o, pk, 40, 0.0030)
            teile.append(riemen(pl, nl, 0.012, 0.0022, 'sporenriemen', 0.2, 11))
        pl, nl = linie_auf(o, [kn + af * 0.024 + [0, 0, 0.036], kn + af * 0.040 + [0, 0, 0.020], kn + af * 0.054 + [0, 0, 0.008]], 40, 0.0036)
        for _ in range(6):
            pl[1:-1] = (pl[:-2] + 2 * pl[1:-1] + pl[2:]) / 4
        teile.append(riemen(pl, nl, 0.036, 0.0024, 'sporenleder', 0.1, 21, 0.012))
        sn = knopf(pl[20] + nl[20] * 0.002, nl[20], 0.0046, 0.0026, 'sporenknopf')
        # Stulpe: weit, steif, umgeschlagen
        M = kn + u * ((ZS - kn[2]) / u[2])
        N1 = 120
        wi = np.linspace(0, 2 * np.pi, N1, endpoint=False)
        e1 = a - u * (a @ u)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        ri = np.outer(np.cos(wi), e1) + np.outer(np.sin(wi), e2)
        d = strahl(o, M - u * 0.012 + ri * 0.12, -ri, 0.12)
        r0 = gaussian_filter1d(np.where(np.isnan(d), 0.05, 0.12 - d), 4, mode='wrap')
        prof = formen.kurve([(-0.010, -0.002, 0), (0.000, 0.003, 0), (0.018, 0.011, 0), (0.036, 0.020, 0), (0.046, 0.0275, 0), (0.0475, 0.0315, 0), (0.042, 0.0335, 0), (0.026, 0.0320, 0), (0.006, 0.0285, 0)], 46)
        ks = []
        for i, (hh, dr, _) in enumerate(prof):
            v = i / 45
            r_ = r0 + dr + v * (0.0045 * np.sin(3 * wi + 1 + x) + 0.0030 * np.sin(5 * wi + 2))
            schraeg = 0.012 * np.cos(wi) * sk.weich(hh, 0.0, 0.04)       # vorn höher
            ks.append(M + u * (hh + schraeg)[:, None] + ri * r_[:, None])
        stu = formen.ringe(f'stulpe_{s}', np.array(ks))
        if (szene.normalen(stu)[N1 * 15] @ ri[0]) < 0:
            pass
        form.append(raster(stu, N1, (3, 16, 25, 31, 45), np.linspace(0, N1, 13, endpoint=False).astype(int), name='stulpe'))
        fein(stu, 1)
        rd = rand_abstand(stu)
        P = szene.punkte(stu)
        sk.verschieben(stu, saumkante(rd, 0.0055, 0.0011, 0.0010) * (np.arange(len(P)) >= 0) + 0.0012 * sk.rauschen(P, 24, 3, 7) + sk.knitter(P, 14, 0.0014, 3))
        sk.dicke(stu, 0.0030)
        material.zuweisen(stu, ob_)
        for t in [o] + teile:
            material.zuweisen(t, ob_)
        material.zuweisen(so, so_)
        material.zuweisen(sn, material.stahl('#a8a6a0', 'sporenknopf', rost=0.2))
        alle += [zusammen(f'stiefel_{s}', o, *teile, sn), so, stu]
    sichern('s_stiefel_form', zusammen('stulpen', *form))
    sichern('s_stiefel', *alle)


def handschuhe():
    """Stulpenhandschuhe: Leder um die geschlossenen Finger, steife, bestickte Stulpe über dem Ärmel."""
    g = g_()
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    ko.vertex_groups.clear()
    ko.parent = None
    kl = holen('s_koller_roh')['koller']
    le = material.leder(FARBE['handschuh'], 'handschuhleder', schmutz=0.3)
    aus, form = [], []
    for s, x in (('l', 1), ('r', -1)):
        P = szene.punkte(ko)
        t, _ = armlage(P, g, s)
        o = schneiden(ko, np.where(P[:, 0] * x > 0.1, t - 1.70, -1), f'handschuh_{s}')
        szene.unterteilen(o, 2)
        sk.verschieben(o, np.full(len(o.data.vertices), 0.0022))
        sk.glaetten(o, 8, 0.5)
        P, N = szene.punkte(o), szene.normalen(o)
        fl = K._handflaeche(g, s)
        rueck = sk.weich(-(N @ fl), 0.1, 0.6)
        h = 0.0006 * sk.rauschen(P, 60, 3, 1) + sk.knitter(P, 34, 0.0011, 6)
        for i in (2, 3, 4):     # drei Ziernähte auf dem Handrücken
            p0, p1 = g[f'{s}-finger-{i}-1'], g[f'{s}-finger-{i + 1}-1']
            e = (p0 + p1) / 2 - fl * 0.012
            L, _ = linie_auf(o, [e, e + (g[f'{s}-hand'] - e) * 0.75 - fl * 0.004], 30)
            d, _ = sk.linie_abstand(P, L)
            h += rueck * (0.0011 * np.exp(-(d / 0.0011) ** 2) - 0.0005 * np.exp(-((d - 0.0022) / 0.0008) ** 2))
        for i in range(2, 6):
            for j in (2, 3):
                kj = g[f'{s}-finger-{i}-{j}']
                u_ = g[f'{s}-finger-{i}-{j + 1}'] - g[f'{s}-finger-{i}-{j - 1}']
                u_ /= np.linalg.norm(u_)
                l = (P - kj) @ u_
                h += (np.linalg.norm(P - kj, axis=1) < 0.013) * rueck * (0.0008 * np.cos(l * 1800) * np.exp(-(l / 0.004) ** 2))
        sk.verschieben(o, h)
        # Stulpe
        E, H = g[f'{s}-elbow'], g[f'{s}-hand']
        u = (E - H) / np.linalg.norm(E - H)
        n = 120
        wi = np.linspace(0, 2 * np.pi, n, endpoint=False)
        e1 = -fl - u * (-fl @ u)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        ri = np.outer(np.cos(wi), e1) + np.outer(np.sin(wi), e2)
        ks = []
        profil = ((-0.008, 0.0215), (0.000, 0.0225), (0.010, 0.0265), (0.026, 0.0345), (0.044, 0.0415), (0.058, 0.0450), (0.060, 0.0452))
        if s == 'l':      # links ohne weite Glocke: hier liegt der Unterarm flach am Schild
            profil = ((-0.008, 0.0205), (0.000, 0.0212), (0.008, 0.0222), (0.018, 0.0236), (0.028, 0.0248), (0.036, 0.0256), (0.038, 0.0257))
        for hh, rr in profil:
            oval = 1 + 0.10 * np.cos(2 * wi + np.pi)
            ks.append(H + u * (hh + 0.006 * np.cos(wi) * sk.weich(hh, 0, 0.05))[:, None] + ri * (rr * oval + 0.0016 * sk.weich(hh, 0.01, 0.05) * np.sin(3 * wi + 1))[:, None])
        K_ = np.array(ks)
        tt = np.linspace(0, 1, len(ks))
        from scipy.interpolate import PchipInterpolator
        K_ = PchipInterpolator(tt, K_, axis=0)(np.linspace(0, 1, 40))
        st = formen.ringe(f'stulpe_{s}', K_)
        sk.anlegen(st, kl, 0.0025, np.repeat(sk.weich(np.linspace(0, 1, 40), 0.3, 0.6), n))
        sk.glaetten(st, 3, 0.5)
        form.append(raster(st, n, (2, 15, 28, 39), np.linspace(0, n, 16 if s == 'r' else 12, endpoint=False).astype(int), name=f'handstulpe_{s}'))
        fein(st, 1)
        P = szene.punkte(st)
        rd = rand_abstand(st)
        lage = (P - H) @ u
        w_ = np.arctan2((P - H) @ e2, (P - H) @ e1)
        ob = lage > 0.03
        zier = ob * sk.weich(np.abs(rd - 0.0125 - 0.0028 * np.sin(w_ * 14)), 0.0014, 0.0008)      # gestickte Welle
        sk.verschieben(st, ob * saumkante(rd, 0.0050, 0.0011, 0.0010) + 0.0009 * zier + 0.0009 * sk.rauschen(P, 30, 3, 7))
        szene.merkmal(st, 'tonung', np.ones((len(P), 3)) + zier[:, None] * [0.30, 0.34, 0.26])
        sk.dicke(st, 0.0024)
        material.zuweisen(o, le)
        material.zuweisen(st, material.leder(FARBE['handschuh'], 'stulpenleder', schmutz=0.25) if not bpy.data.materials.get('stulpenleder') else bpy.data.materials['stulpenleder'])
        aus += [o, zusammen(f'handstulpe_{s}', st)]
    sichern('s_handschuhe_form', *form)
    sichern('s_handschuhe', *aus)


def _in_die_hand(obs):
    """Eigene Werkzeug-Koordinaten (Stiel = z, Schneide = −y, Griffpunkt 0) in die rechte Hand legen."""
    p, u, fl = werkzeug_lage()
    g = g_()
    vorn = np.cross(u, fl)
    if vorn @ (g['r-finger-3-2'] - g['r-hand']) < 0:
        vorn = -vorn
    vorn -= u * (vorn @ u)
    vorn /= np.linalg.norm(vorn)
    R = np.stack([np.cross(-vorn, u), -vorn, u], 1)
    if np.linalg.det(R) < 0:
        R[:, 0] *= -1
    for o in obs:
        szene.setze_punkte(o, szene.punkte(o) @ R.T + p)
    return R, p


def schwert():
    """Korbschwert: Klinge mit Hohlkehle, Muscheln und Bügel als Handkorb, Drahtgriff, Knauf."""
    st = material.stahl('#b5aea2', 'klingenstahl', rost=0.10)
    ko = material.stahl('#8f887c', 'korbstahl', rost=0.35)
    n = 40
    # Klinge: z 0.045 … 0.47
    ks, zz = [], np.concatenate([np.linspace(0.043, 0.43, 60), np.linspace(0.435, 0.478, 14)])
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for z in zz:
        t = (z - 0.043) / 0.435
        b = 0.0118 * (1 - 0.32 * t) * (1 if z <= 0.43 else np.sqrt(max(1 - ((z - 0.43) / 0.0485) ** 1.6, 0.0004)))
        d = 0.0030 * (1 - 0.35 * t)
        y, xx = np.cos(w), np.sin(w)
        prof = d * (1 - np.abs(y) ** 1.3) ** 0.8
        kehle = 0.0011 * np.exp(-(y / 0.22) ** 4) * sk.weich(t, 0.58, 0.50)
        ks.append(np.stack([np.sign(xx) * np.maximum(prof - kehle, 0.00015), -y * b, np.full(n, z)], 1))
    kl = formen.aussen_richten(formen.ringe('klinge', ks, True, True))
    f1 = [raster(kl, n, (0, 40, 60, 70, 73), (0, 10, 20, 30), (True, True), 'klinge'), raster(kl, n, (0, 60, 73), (0, 10, 20, 30), (True, True), 'klinge')]
    fein(kl, 1)
    P = szene.punkte(kl)
    schn = sk.weich(np.abs(P[:, 1]) / np.interp(P[:, 2], [0.043, 0.43, 0.478], [0.0118, 0.0083, 0.0010]), 0.72, 0.82)
    kerbe = np.zeros(len(P))
    for z, sg in ((0.31, -1), (0.37, -1), (0.24, 1), (0.395, 1)):
        kerbe += 0.0012 * np.exp(-((P[:, 2] - z) / 0.0012) ** 2) * (P[:, 1] * sg > 0.006)
    P[:, 1] -= np.sign(P[:, 1]) * kerbe
    szene.setze_punkte(kl, P)
    szene.merkmal(kl, 'tonung', np.ones((len(P), 3)) * (0.86 + 0.16 * schn)[:, None])
    # Griff: Holz mit Drahtwicklung
    ks = []
    for z in np.linspace(-0.040, 0.040, 220):
        t = (z + 0.04) / 0.08
        r = 0.0092 + 0.0016 * np.sin(np.pi * t) + 0.0007 * np.cos(z * 2100)
        ks.append(formen.ring((0, 0, z), r * 0.80, r, 32))
    gr = formen.aussen_richten(formen.ringe('griff', ks, True, True))
    P = szene.punkte(gr)
    material.zuweisen(gr, material.messing('#8f7a55', 'griffdraht'))
    fg = raster(gr, 32, (0, 110, 219), range(0, 32, 6), name='griff')
    # Knauf
    knf = formen.aussen_richten(formen.ringe('knauf', [formen.ring((0, 0, z), r, r, 40) for z, r in ((-0.040, 0.0070), (-0.043, 0.0095), (-0.046, 0.0125), (-0.053, 0.0150), (-0.060, 0.0130), (-0.064, 0.0070), (-0.066, 0.0050), (-0.069, 0.0045), (-0.0705, 0.0015))], True, True))
    fk = raster(knf, 40, (0, 3, 6, 8), range(0, 40, 7), (False, True), 'knauf')
    fein(knf, 2)
    # Handkorb: zwei durchbrochene Muscheln, Bügel über den Knöcheln, Nebenbügel, Parierstange
    teile, fb = [], []
    for sg in (1, -1):
        m, k = 40, 72
        ks = []
        for i in range(m):
            a = i / (m - 1)
            wi = np.linspace(-np.pi / 2, np.pi / 2, k)
            rr = 0.044 * a
            y = -0.004 - 0.012 * 1 + np.sin(wi) * rr * 0.92
            xx = sg * (0.004 + np.cos(wi) * rr * (0.95 if sg > 0 else 0.80))
            z = 0.043 - 0.014 * a ** 2 - 0.0016 * np.cos(wi * 9) * a
            ks.append(np.stack([xx, y, z], 1))
        mu = formen.ringe('muschel', np.array(ks), um=False)
        fb.append(raster(mu, k, (0, 20, 39), (0, 14, 28, 43, 57, 71), name='muschel', offen=True))
        fein(mu, 1)
        rd = rand_abstand(mu)
        szene.merkmal(mu, 'tonung', np.ones((len(rd), 3)) * (0.75 + 0.35 * sk.weich(rd, 0.004, 0.002))[:, None])
        sk.verschieben(mu, 0.0012 * sk.weich(rd, 0.0035, 0.002))
        sk.dicke(mu, 0.0020)
        teile.append(mu)
    bogen = lambda pk, r, na: sk.wulst(formen.kurve(np.array(pk), 60), r, False, na, 0.75, None, 12)  # noqa: E731
    haupt = [(0, -0.012, 0.043), (0, -0.036, 0.040), (0, -0.050, 0.018), (0, -0.050, -0.014), (0, -0.034, -0.040), (0, -0.010, -0.053)]
    seite = [(0.024, -0.030, 0.034), (0.026, -0.042, 0.012), (0.018, -0.044, -0.016), (0.004, -0.036, -0.038)]
    seite2 = [(-0.022, -0.030, 0.034), (-0.022, -0.042, 0.012), (-0.015, -0.044, -0.016), (-0.004, -0.036, -0.038)]
    for pk, r in ((haupt, 0.0030), (seite, 0.0022), (seite2, 0.0022)):
        teile.append(bogen(pk, r, 'buegel'))
        k_ = formen.kurve(np.array(pk), 60)
        b = sk.wulst(k_[[0, 15, 30, 45, 59]] if r > 0.0025 else k_[[0, 30, 59]], r * 1.25, False, 'buegelform', 0.9, None, 3)
        fb.append(b)
    teile.append(bogen([(0, 0.008, 0.043), (0, 0.026, 0.044), (0, 0.040, 0.050)], np.linspace(0.0034, 0.0048, 60), 'parier'))
    fb.append(sk.wulst(np.array([(0, 0.004, 0.043), (0, 0.040, 0.050)]), 0.0046, False, 'parier', 1, None, 3))
    teile.append(formen.ellipsoid((0, 0.041, 0.0505), (0.0052, 0.0052, 0.0052)).netz('kugel', 0.0012))
    for t in teile + [knf]:
        material.zuweisen(t, ko)
    material.zuweisen(kl, st)
    fernf = zusammen('schwert_fern', f1[1], szene.kopie(fb[0], 'm'), szene.kopie(fb[1], 'm'))
    nahf = zusammen('schwert_nah', f1[0], fg, fk, *fb)
    ganz = zusammen('schwert', kl, gr, knf, *teile)
    R, p = _in_die_hand([nahf, fernf, ganz])
    sichern('s_schwert_form', nahf, fernf)
    sichern('s_schwert', ganz, R=R, p=p)


R0, WOELB, RUECK = 0.146, 0.030, 0.0062


def schild_lage():
    """Lage des Schilds: der linke Unterarm liegt flach an der Rückseite, die Faust schließt sich um den Griff.
    Liefert Achsen (x = zur Hand, y = quer, z = nach außen), Mitte, dazu Griff und Armriemen in Schild-Koordinaten."""
    g = g_()
    E, H = g['l-elbow'], g['l-hand']
    fl = K._handflaeche(g, 'l')
    kl = holen('s_koller_roh')['koller']
    u = (H - E) / np.linalg.norm(H - E)
    lang = np.linalg.norm(H - E)
    n0 = -fl + u * (fl @ u)
    n0 /= np.linalg.norm(n0)
    # wie dick ist der Arm (Ärmel, Handschuh) zur Schildseite hin?
    P = szene.punkte(kl)
    P = P[P[:, 0] > 0.13]
    t = (P - E) @ u / lang
    d = np.einsum('ij,j->i', P - E, n0)
    tt = np.linspace(0.10, 0.80, 8)
    dick = np.array([d[np.abs(t - q) < 0.06].max() for q in tt])
    tt, dick = np.r_[tt, 1.0, 1.32], np.r_[dick, 0.0245, 0.0215]
    kreis = lambda r: WOELB * (1 - (r / R0) ** 2) - RUECK  # noqa: E731
    xh = 0.032                                    # Handgelenk so weit vor der Schildmitte
    best = None
    for zh in np.linspace(0.010, -0.040, 101):
        for ze in np.linspace(0.010, -0.070, 161):
            x = xh - lang * (1 - tt)
            z = ze + (zh - ze) * tt
            if (z + dick < kreis(np.abs(x)) - 0.0008).all():
                w = zh * 1.5 + ze
                if best is None or w > best[0]:
                    best = (w, zh, ze)
                break
    _, zh, ze = best
    a = np.arcsin((zh - ze) / lang)
    X = u * np.cos(a) - n0 * np.sin(a)
    Z = n0 * np.cos(a) + u * np.sin(a)
    Y = np.cross(Z, X)
    M = H - X * xh - Z * zh
    ab = lambda p: np.array([(p - M) @ X, (p - M) @ Y, (p - M) @ Z])  # noqa: E731
    p1 = (g['l-finger-2-1'] + g['l-finger-2-2']) / 2
    p2 = (g['l-finger-5-1'] + g['l-finger-5-2']) / 2
    gm = (p1 + p2) / 2 + fl * 0.0150
    melde('Schild: Arm dick', np.round(dick, 3), 'zh', round(zh, 4), 'ze', round(ze, 4), 'Griff', np.round(ab(gm), 3), 'quer', np.round(ab(p1) - ab(p2), 3), 'n', np.round(Z, 2))
    return dict(M=M, X=X, Y=Y, Z=Z, griff=ab(gm), quer=ab(p1) - ab(p2), zh=zh, ze=ze, xh=xh, lang=lang, dick=dick, tt=tt)


def schild():
    """Rundschild: gewölbte Bretter, bemaltes Leder in vier Feldern, Eisenrand mit Nieten, Buckel, Armriemen."""
    W = WOELB
    n = 240
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    woelb = lambda r: W * (1 - (r / R0) ** 2)  # noqa: E731
    # eigene Koordinaten: z = nach außen
    felder, ff, ffern, efern = [], [], [], []
    for k in range(4):
        a0, a1 = k * np.pi / 2 + np.pi / 4, (k + 1) * np.pi / 2 + np.pi / 4
        wi = np.linspace(a0, a1, 92)
        rr = np.linspace(0.030, 0.1375, 100)
        G = np.stack([np.stack([r * np.cos(wi), r * np.sin(wi), np.full(92, woelb(r))], 1) for r in rr])
        o = formen.ringe(f'feld_{k}', G, um=False)
        if szene.normalen(o).mean(0)[2] < 0:
            o.data.flip_normals()
        f_ = raster(o, 92, (0, 55, 99), (0, 13, 26, 39, 52, 65, 78, 91), name=f'feld_{k}', offen=True)
        if szene.normalen(f_).mean(0)[2] < 0:
            f_.data.flip_normals()
        ff.append(f_)
        q = raster(o, 92, (0, 99), (0, 45, 91), name='fernfeld', offen=True)
        if szene.normalen(q).mean(0)[2] < 0:
            q.data.flip_normals()
        ffern.append(q)
        fein(o, 1)
        P = szene.punkte(o)
        r, wn = np.hypot(P[:, 0], P[:, 1]), np.arctan2(P[:, 1], P[:, 0])
        bunt = k % 2 == 0
        h = 0.0007 * sk.rauschen(P, (14, 60, 14), 2, 3) - 0.0006 * np.exp(-((np.mod(P[:, 0] + 0.2, 0.036) - 0.018) / 0.0010) ** 2)     # Bretter zeichnen sich durch
        h += 0.0010 * np.exp(-((r - 0.128) / 0.0016) ** 2)
        kratz = np.zeros(len(P))
        for c0, c1, br in (((-0.09, 0.05), (0.01, 0.085), 0.0014), ((0.03, -0.10), (0.095, -0.045), 0.0012), ((0.05, 0.03), (0.10, 0.075), 0.0010), ((-0.10, -0.06), (-0.045, -0.035), 0.0013), ((-0.03, 0.05), (-0.05, 0.11), 0.0009)):
            d, _ = sk.linie_abstand(np.c_[P[:, :2], 0 * r], np.array([[*c0, 0], [*c1, 0]]))
            kratz = np.maximum(kratz, np.exp(-(d / br) ** 2))
        h -= 0.0016 * kratz
        sk.verschieben(o, h)
        ab = np.clip(kratz * 1.2 + 0.7 * sk.weich(sk.rauschen(P, 34, 3, 6), 0.42, 0.55) * sk.weich(r, 0.09, 0.13), 0, 1)[:, None]     # abgeplatzte Farbe
        grund = np.array([1.0, 1.0, 1.0]) if bunt else np.array([0.80, 0.70, 0.50])
        szene.merkmal(o, 'tonung', grund * (1 - ab) + np.array([0.42, 0.29, 0.18]) * ab)
        material.zuweisen(o, material.leder(BUNT, f'schildfarbe_{k}', schmutz=0.12, muster=0.5, relief=0.5, glanz=0.35))
        felder.append(o)
    eisen = material.stahl('#8c857a', 'schildeisen', rost=0.35)
    ei, fe = [], []
    rand = [(0.1345, 0.0022), (0.1350, 0.0045), (0.1440, 0.0050), (0.1490, 0.0025), (0.1495, -0.0020), (0.1450, -0.0060), (0.1380, -0.0060)]
    ks = [np.stack([r * np.cos(w), r * np.sin(w), np.full(n, woelb(min(r, R0)) + z)], 1) for r, z in rand]
    q = formen.aussen_richten(formen.ringe('rand', ks))
    fe.append(raster(q, n, (1, 3, 6), (np.arange(28) * n / 28 + n / 8).round().astype(int) % n, name='rand'))
    efern.append(raster(q, n, (1, 6), np.linspace(0, n, 12, endpoint=False).astype(int), name='rand'))
    fein(q, 2)
    ei.append(q)
    bu = [(0.036, 0.0005), (0.0362, 0.0030), (0.0300, 0.0040), (0.0275, 0.0050), (0.0262, 0.0120), (0.0215, 0.0205), (0.0135, 0.0265), (0.0060, 0.0295), (0.0045, 0.0330), (0.0020, 0.0390), (0.0004, 0.0420)]
    q = formen.aussen_richten(formen.ringe('buckel', [np.stack([r * np.cos(w), r * np.sin(w), np.full(n, woelb(0.033) + z)], 1) for r, z in bu], True, False))
    fe.append(raster(q, n, (1, 5, 7, 10), np.linspace(0, n, 10, endpoint=False).astype(int), (False, True), name='buckel'))
    efern.append(raster(q, n, (0, 7), np.linspace(0, n, 6, endpoint=False).astype(int), (False, True), name='buckel'))
    fein(q, 2)
    ei.append(q)
    for r, z, zahl, gr in ((0.1398, 0.0046, 20, 0.0032), (0.0325, 0.0036, 8, 0.0026)):
        for i in range(zahl):
            a = 2 * np.pi * (i + 0.5) / zahl
            ei.append(knopf((r * np.cos(a), r * np.sin(a), woelb(r) + z), (0, 0, 1), gr, gr * 0.7, 'niet'))
    for a in np.arange(4) * np.pi / 2 + np.pi / 4:       # vier Eisenbänder über den Feldgrenzen
        rr = np.linspace(0.034, 0.137, 40)
        L = np.stack([rr * np.cos(a), rr * np.sin(a), woelb(rr) + 0.0020], 1)
        q = riemen(L, np.tile([0, 0, 1.0], (40, 1)), 0.0125, 0.0024, 'band', 0.3, 11)
        fe.append(raster(riemen(L + [0, 0, 0.0008], np.tile([0, 0, 1.0], (40, 1)), 0.0125, 0.0024, 'band', 0.3, 11), 22, (0, 20, 39), (0, 10), name='band', offen=True))
        if szene.normalen(fe[-1]).mean(0)[2] < 0:
            fe[-1].data.flip_normals()
        ei.append(q)
        for r in (0.060, 0.090, 0.118):
            ei.append(knopf((r * np.cos(a), r * np.sin(a), woelb(r) + 0.0036), (0, 0, 1), 0.0024, 0.0018, 'niet'))
    for q in ei:
        material.zuweisen(q, eisen)
    # Rückseite: Bretter, Armriemen und Griff (die Rückseite zeigt nach hinten – vom Körper aus sichtbar)
    rr = np.linspace(0.002, 0.140, 70)
    rk = formen.ringe('ruecken', [np.stack([r * np.cos(w), r * np.sin(w), np.full(n, woelb(r) - RUECK)], 1) for r in rr], False, True)

    def nach_hinten(q):
        if szene.normalen(q)[:, 2].mean() > 0:
            q.data.flip_normals()
        return q
    nach_hinten(rk)
    rund = (np.arange(28) * n / 28 + n / 8).round().astype(int) % n
    fr = nach_hinten(raster(rk, n, (0, 40, 69), rund[::2], name='ruecken'))
    ruf = nach_hinten(raster(rk, n, (0, 69), np.linspace(0, n, 12, endpoint=False).astype(int), name='ruecken'))
    for q, ecken in ((fr, 14), (ruf, 12)):          # wenige Ecken: Rand so weit hinaus, dass die Bemalung nirgends hervorschaut
        P = szene.punkte(q)
        r = np.hypot(P[:, 0], P[:, 1])
        P[:, :2] *= np.where(r > 0.13, 1.004 / np.cos(np.pi / ecken), 1.0)[:, None]
        szene.setze_punkte(q, P)
    P = szene.punkte(rk)
    szene.merkmal(rk, 'faser', P[:, [0, 2, 1]])
    fuge = np.exp(-((np.mod(P[:, 0] + 0.2, 0.036) - 0.018) / 0.0009) ** 2)
    sk.verschieben(rk, -0.0018 * fuge + 0.0005 * sk.rauschen(P, (60, 8, 8), 2, 3))
    szene.merkmal(rk, 'tonung', np.ones((len(P), 3)) * (1 - 0.35 * fuge - 0.20 * sk.weich(np.hypot(P[:, 0], P[:, 1]), 0.10, 0.14))[:, None])
    material.zuweisen(rk, material.holz('#8a6a45', 'schildholz', schmutz=0.3))
    sl = schild_lage()
    rie, rf = [], []
    le = material.leder('#4a2c19', 'schildriemen', schmutz=0.2)
    hint = lambda x, y: woelb(np.hypot(x, y)) - RUECK  # noqa: E731
    # Armriemen: breites Lederband um den Ärmel kurz vor dem Ellenbogen
    k = 0.30
    xa, za = sl['xh'] - sl['lang'] * (1 - k), sl['ze'] + (sl['zh'] - sl['ze']) * k
    ra = float(np.interp(k, sl['tt'], sl['dick'])) + 0.0060
    bo = np.radians(np.linspace(0, 180, 9))
    L = [(xa, ra + 0.010, hint(xa, ra + 0.010) + 0.001), (xa, ra + 0.001, za + ra * 0.55)] + [(xa, np.cos(b_) * ra, za - np.sin(b_) * ra) for b_ in bo] + [(xa, -ra - 0.001, za + ra * 0.55), (xa, -ra - 0.010, hint(xa, ra + 0.010) + 0.001)]
    L = formen.kurve(np.array(L), 70)
    q = riemen(L, L - [xa, 0, za], 0.026, 0.0032, 'armriemen', 0.25, 11)
    material.zuweisen(q, le)
    rie.append(q)
    rf.append(raster(q, 22, (0, 8, 20, 35, 50, 61, 69), (0, 10, 11, 21), name='armriemen'))
    # Griff: mit Leder umwickelter Holzstab quer in der Faust, an beiden Enden mit Eisenlaschen am Schild
    gm, qu = sl['griff'], sl['quer'] / np.linalg.norm(sl['quer'])
    e1, e2 = gm + qu * 0.047, gm - qu * 0.047
    stab = sk.wulst(np.linspace(e1, e2, 60), 0.0062 + 0.0004 * np.sin(np.linspace(0, 60, 60) * 1.4), False, 'griff', 1.0, None, 16)
    material.zuweisen(stab, material.leder('#3d2415', 'griffleder', schmutz=0.1, glanz=0.6))
    rie.append(stab)
    rf.append(formen.aussen_richten(formen.ringe('griff', [formen.ring(p, 0.0066, 0.0066, 5, qu) for p in (e1, gm, e2)], True, True)))
    for e, v in ((e1, 1), (e2, -1)):
        aus_ = e + qu * v * 0.0035
        fuss = aus_ + qu * v * 0.010
        L = formen.kurve(np.array([aus_ - [0, 0, 0.0075], aus_ + [0, 0, 0.012], [*(aus_ + qu * v * 0.002)[:2], hint(*aus_[:2]) - 0.006], [*fuss[:2], hint(*fuss[:2]) - 0.0012], [*(fuss + qu * v * 0.014)[:2], hint(*(fuss + qu * v * 0.014)[:2]) - 0.0010]]), 40)
        q = riemen(L, np.tile(qu * v + np.array([0, 0, -0.6]), (40, 1)), 0.014, 0.0030, 'lasche', 0.1, 7)
        material.zuweisen(q, eisen)
        rie.append(q)
        rf.append(raster(q, 14, (0, 22, 39), (0, 6, 7, 13), name='lasche'))
        rie.append(knopf(tuple((fuss + qu * v * 0.007)[:2]) + (hint(*(fuss + qu * v * 0.007)[:2]) - 0.003,), (0, 0, -1), 0.0026, 0.002, 'niet'))
        material.zuweisen(rie[-1], eisen)
    M, Rm = sl['M'], np.stack([sl['X'], sl['Y'], sl['Z']], 1)
    leicht_f = zusammen('schildfeld', *ff)
    leicht_e = zusammen('schild', *fe, fr, *rf)
    fern_f, fern_e = zusammen('schildfeld_fern', *ffern), zusammen('schild_fern', *efern, ruf)
    for q in (*felder, *ei, rk, *rie, leicht_f, leicht_e, fern_f, fern_e):
        szene.setze_punkte(q, szene.punkte(q) @ Rm.T + M)
    sichern('s_schild_form', leicht_f, leicht_e, fern_f, fern_e)
    sichern('s_schild', zusammen('schildfeld', *felder), zusammen('schild', *ei, rk, *rie), M=M, n=sl['Z'], u=sl['X'])


if __name__ == '__main__':
    nimm_koerper('soldat')
    for t in sys.argv[1:]:
        szene.leeren()
        melde('—', t)
        globals()[t]()
