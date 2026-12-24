"""Fischer: alter Mann mit grauem Vollbart, gestrickter Mütze, grobem Rollkragen-Pullover und hohen Stiefeln.
Rudert (sitzend, passend zum Fischerboot), wirft das Netz und holt es gefüllt ein."""
import os
import sys
import alltag_kleider as kl
from alltag_kleider import *
import alltag_naht
from karrenzieher import _kopf, _haende
import teile as T
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fahrzeuge'))
import masse                                   # noqa: E402

KZ = 'f'
FARBE = dict(pullover='#4b5a66', hose='#3b3a36', stiefel='#33251a')
SAUM = 0.520


def pullover():
    o = oberteil('f', 'pullover', saum=SAUM, hals=lambda P: 0.860 + 0.24 * (P[:, 1] + 0.01) - P[:, 2], bis=1.84, rumpf=0.0100, arm=0.0110, bauch=0.004, faelt=-0.05, steif=12, biegen=1.1, masse=0.40, gurt=False, achsel=0.034)
    alltag_naht.kappe_rund(o)
    # Bund: liegt rundum gleichmäßig an, unten gerade
    P = szene.punkte(o)
    w, _, R0 = umfang([ohne_arme(szene.kopie(o, 'q')), holen('s_hose_roh')['hose']], 0.552, 240, glatt=16)
    a = np.arctan2(P[:, 0], -(P[:, 1] + 0.012))
    r = np.hypot(P[:, 0], P[:, 1] + 0.012)
    k = sk.weich(P[:, 2], 0.605, 0.560) * (np.abs(P[:, 0]) < 0.19)
    neu = r * (1 - k) + k * (np.interp(a, w, R0, period=2 * np.pi) + 0.0015)
    P[:, 0] *= neu / r
    P[:, 1] = -0.012 + (P[:, 1] + 0.012) * neu / r
    szene.setze_punkte(o, P)
    o = schneiden(o, np.where(np.abs(P[:, 0]) < 0.19, P[:, 2] - SAUM - 0.007, 1.0), 'pullover')
    sichern('f_pullover_roh', o)


def pullover_fein():
    """Grobe Handstrickware: Rippen an Bund, Ärmeln und Passe, dazwischen glatt rechts mit sichtbaren Maschen."""
    g = g_()
    o = holen('f_pullover_roh')['pullover']
    fein(o, 2)
    P = szene.punkte(o)
    al, dl = armlage(P, g, 'l')
    ar, dr = armlage(P, g, 'r')
    a = np.maximum(al, ar)
    ru = sk.weich(np.abs(P[:, 0]), 0.150, 0.125) * (a < 1.0) + (np.abs(P[:, 0]) < 0.10)
    ru = np.clip(np.maximum(ru, (P[:, 2] < 0.612) & (np.abs(P[:, 0]) < 0.200)), 0, 1)      # der Bund läuft rundherum
    w = np.arctan2(P[:, 0], -(P[:, 1] + 0.012))
    # Maschen am Rumpf: senkrechte Zöpfchen; an den Armen laufen sie um den Arm
    wa = np.zeros(len(P))
    la = np.zeros(len(P))
    for s, x in (('l', 1), ('r', -1)):
        k = P[:, 0] * x > 0
        S, E, H_ = g[f'{s}-shoulder'], g[f'{s}-elbow'], g[f'{s}-hand']
        u = (H_ - S) / np.linalg.norm(H_ - S)
        e1 = np.cross(u, [0, 1.0, 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        t = np.clip(((P - S) @ u), 0, 0.3)
        q = P - S - np.outer(t, u) - np.outer(np.sin(np.clip(t / 0.27, 0, 1) * np.pi) * np.linalg.norm((E - S) - ((E - S) @ u) * u), ((E - S) - ((E - S) @ u) * u) / np.linalg.norm((E - S) - ((E - S) @ u) * u))
        wa = np.where(k, np.arctan2(q @ e2, q @ e1), wa)
        la = np.where(k, t, la)

    def strick(quer, laengs, breite, hoch):
        c = np.cos(2 * np.pi * quer / breite)
        v = np.abs(np.sin(np.pi * (laengs / hoch + 0.30 * np.abs(((quer / breite) % 1) - 0.5) * 2)))
        return 0.0011 * c * 0.6 + 0.0009 * v
    bund = sk.weich(P[:, 2], SAUM + 0.050, SAUM + 0.044) * ru
    man = sk.weich(a, 1.62, 1.66) * (1 - ru)
    passe = sk.weich(P[:, 2], 0.765, 0.772) * ru
    rumpf_ = strick(w * 0.118, P[:, 2], 0.0072, 0.0060)
    arm_h = strick(wa * 0.040, la, 0.0070, 0.0060) * sk.weich(la, 0.010, 0.040)      # auf der Schulterkugel läuft das Muster aus
    rip_r, rip_a = 0.0019 * np.cos(w * 0.118 * 2 * np.pi / 0.0105), 0.0019 * np.cos(wa * 0.040 * 2 * np.pi / 0.0100)
    zopf = 0.0024 * np.abs(np.sin(P[:, 2] * np.pi / 0.021 + np.sign(np.sin(w * 26)) * 1.57)) * (np.abs(((np.abs(P[:, 0]) + 0.0) - 0.040)) < 0.009) * (P[:, 1] < 0) * (1 - bund) * (1 - passe) * ru
    h = ru * ((1 - np.maximum(bund, passe)) * rumpf_ + np.maximum(bund, passe) * rip_r) + (1 - ru) * ((1 - man) * arm_h + man * rip_a) + zopf
    h += -0.0016 * np.exp(-((P[:, 2] - 0.767) / 0.0015) ** 2) * ru
    h += sk.knitter(P, 13, 0.0016, 44) + 0.0008 * sk.rauschen(P, 34, 2, 12)
    rd = rand_abstand(o)
    h += np.where((P[:, 2] < 0.60) | (a > 1.5), 0.0012 * np.exp(-((rd - 0.003) / 0.0025) ** 2), 0)
    sk.verschieben(o, h)
    P = szene.punkte(o)
    el = g['l-elbow']
    fl = aufnaeher(o, lambda Q: 0.022 - np.abs(np.linalg.norm((Q - el - [0.010, 0.032, 0.004]) * [1, 1, 0.8], axis=1)) + 0.0014 * sk.rauschen(Q, 60, 1, 4) - 9.0 * ((Q - el) @ np.array([-0.5, -0.8, -0.2]) > 0.0), 0.0012, 0.0020, 'flicken', 0.0030)
    material.zuweisen(fl, material.wolle('#6b5a48', 'ellenbogenflicken', muster=1.4, schmutz=0.2))
    szene.merkmal(o, 'fleck', np.clip(0.35 * bund + 0.45 * man + 0.30 * sk.maske_kugel(P, (0.0, -0.12, 0.62), 0.07) * (0.4 + sk.rauschen(P, 22, 2, 9)).clip(0, 1), 0, 1))
    szene.merkmal(o, 'tonung', 1 + 0.10 * sk.rauschen(P, 8, 2, 31)[:, None] * [1, 1, 0.9])
    sk.dicke(o, 0.0026, nach_aussen=-1)
    material.zuweisen(o, material.wolle(FARBE['pullover'], 'strickwolle', muster=0.8, schmutz=0.25))
    sichern('f_pullover', o, fl)


def rollkragen():
    """Dicker umgeschlagener Rollkragen mit Rippen."""
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    n = 240
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ri = np.stack([np.sin(w), -np.cos(w), 0 * w], 1)
    M = np.array([0, -0.004, 0])
    z0 = 0.850 - 0.013 * np.cos(w)
    r = 0.2 - strahl(ko, M + ri * 0.2 + np.c_[0 * w, 0 * w, z0 + 0.008], -ri, 0.2)
    r = gaussian_filter1d(np.where(np.isnan(r), 0.055, r), 6, mode='wrap')
    k = formen.kurve(np.array([(0.010, -0.016, 0), (0.0145, -0.012, 0), (0.0165, -0.002, 0), (0.0155, 0.012, 0), (0.0120, 0.0205, 0), (0.0075, 0.0215, 0), (0.0040, 0.0165, 0), (0.0030, 0.004, 0)]), 60)
    ks = [M + ri * (r + a * 1.15 + 0.0015)[:, None] + np.c_[0 * w, 0 * w, z0 + h + 0.0018 * np.sin(3 * w + 1)] for a, h, _ in k]
    o = formen.aussen_richten(formen.ringe('rollkragen', np.array(ks)))
    sp = np.linspace(0, n, 18, endpoint=False).astype(int)
    form = raster(o, n, (0, 12, 26, 38, 50), sp, name='rollkragen')
    fein(o, 1)
    P = szene.punkte(o)
    wi = np.arctan2(P[:, 0], -(P[:, 1] + 0.004))
    sk.verschieben(o, 0.0017 * np.cos(wi * 38) + 0.0006 * np.abs(np.sin(P[:, 2] * np.pi / 0.0045)) + 0.0012 * sk.rauschen(P, 24, 2, 3))
    material.zuweisen(o, material.wolle('#46545f', 'strickkragen', muster=0.8, schmutz=0.2))
    sichern('f_rollkragen_form', form)
    sichern('f_rollkragen', o)


def beinkleid():
    kl.hose_schmaler('s_hose_roh', 'f_hose_roh', 0.26, 0.48, 0.268)
    kl.hose_schmaler('s_hose', 'f_hose', 0.26, 0.48, 0.268)
    kl.schritt_glatt('f_hose_roh', 'f_hose')
    umfaerben('f_hose', 'f_hose', {'hose': material.wolle(FARBE['hose'], 'segeltuch', schmutz=0.5)})


def stiefel():
    kl.stiefel('f', FARBE['stiefel'], ZS=0.218, weit=1.15)


def geraet():
    """Netz in der Hand, ausgeworfenes Netz, Leine und voller Netzbeutel."""
    import alltag_netz as an
    q, f1, f2 = an.buendel()
    p, u, v = _griff()['r']
    for o in (q, f1, f2):                              # liegt über der rechten Faust: hängt zur Schneidenseite herunter
        szene.setze_punkte(o, szene.punkte(o) @ np.stack([np.cross(v, u), u, -v]) + p + v * 0.012)
    f1.name = 'buendel_nah'
    sichern('f_buendel_form', f1, f2)
    sichern('f_buendel', q)
    kn = holen('koerper')['skelett'].data.bones
    for name, knochen, bau in (('wurfnetz', 'last', an.wurfnetz), ('fang', 'schild_l', an.beutel), ('leine', 'gehaenge', lambda: an.leine(np.zeros(3), LEINE))):
        q, f1, f2 = bau()                              # freie Teile: Mitte = Kopf ihres Knochens
        for o in (q, f1, f2):
            szene.setze_punkte(o, szene.punkte(o) + np.array(kn[knochen].head_local))
        f1.name = name + '_nah'
        sichern(f'f_{name}_form', f1, f2)
        sichern(f'f_{name}', q)


_G = {}
LEINE = np.array([0.0, 0.042, -0.070]) / np.hypot(0.042, 0.070)      # Richtung der Leine in Ruhelage = Richtung ihres Knochens (sie wächst nur längs)


def _lang_nach(d):
    """Drehlage, die die Leine aus der Ruhelage in Richtung d legt."""
    def rahmen(v, h):
        x = np.cross(v, h)
        x /= np.linalg.norm(x)
        return np.stack([x, np.cross(v, x), v], 1)
    return rahmen(d, [0.3, 1.0, 0.1]) @ rahmen(LEINE, [1.0, 0.0, 0.0]).T


def _mitdrehen(S, d):
    """Die Leine auf kürzestem Weg in die neue Richtung drehen (ohne Umklappen um die eigene Achse)."""
    a = S @ LEINE
    v, c = np.cross(a, d), float(a @ d)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return (np.eye(3) + K + K @ K / max(1 + c, 1e-6)) @ S


def _griff():
    if not _G:
        import bewegungen as be
        from lib import bewegung as bw_
        L = holen('koerper')
        _G.update(be.griffe(bw_.Rig(L['skelett'])))
        for o in L.values():
            szene.loeschen(o)
    return _G


muetze = muetze_f
BAUEN = ['pullover', 'pullover_fein', 'rollkragen', 'beinkleid', 'stiefel', 'geraet', 'muetze']


def aermel():
    langarm('f', 'f_pullover_roh', 'pullover', 1.83)


BAUEN.append('aermel')
EXTRA = dict(hut=70, buendel=18, wurfnetz=70, fang=30, leine=6)
FERN = 925
LOSE = ('buendel', 'wurfnetz', 'fang', 'leine')
SCHICHT = [('pullover', 'kopf', 0.005), ('rollkragen', 'kopf', 0.003), ('pullover', 'hose', 0.006), ('stulpen', 'hose', 0.004), ('stulpen', 'stiefel', 0.002), ('pullover', 'hand_l', 0.003), ('pullover', 'hand_r', 0.003)]
POSEN = [('pullover', 'hose', 0.004, 0.50, 0.9)]


def saum_gewichte(P, Z, namen):
    """Pullover: oben wie eine Weste, unten hängt er locker über Hüfte und Bauch. Die Übergänge sind lang und weich, damit sich die
    Strickware beim Bücken und Sitzen rollt, statt an der Seite scharf einzuknicken."""
    U = np.zeros_like(Z)
    ba = 0.45 * sk.weich(P[:, 2], 0.500, 0.600)
    U[:, namen.index('bauch')], U[:, namen.index('huefte')] = ba, 1 - ba
    u = sk.weich(P[:, 2], 0.665, 0.590)[:, None]
    Z = Z * (1 - u) + U * u
    k = (0.28 + 0.22 * sk.weich(P[:, 1], -0.050, 0.070)) * sk.weich(P[:, 2], 0.600, 0.500)
    l = sk.weich(P[:, 0], -0.045, 0.045)
    Z = Z * (1 - k)[:, None]
    Z[:, namen.index('oberschenkel_l')] += k * l
    Z[:, namen.index('oberschenkel_r')] += k * (1 - l)
    return Z


def netz_schnitt(o):
    """Abwicklung des Wurfnetzes: jeder Garnstreifen und jeder Schwimmer ein Stück."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    F = szene.dreiecke(o)
    n = len(o.data.vertices)
    k = np.r_[F[:, :2], F[:, 1:]]
    return connected_components(coo_matrix((np.ones(len(k)), (k[:, 0], k[:, 1])), (n, n)), directed=False)[1][F[:, 0]]


def TEILE():
    return [
        _kopf('f', ['pullover', 'rollkragen'], nah=960),
        dict(name='hut', fertig=True, form=[('f_hut_form', 'hut')], fein=[('f_hut', 'hut')], nah=380, stuecke=5, knochen='kopf', kaefig=0.008),
        *_haende(nah=226),
        dict(name='rollkragen', fertig=True, form=[('f_rollkragen_form', 'rollkragen')], fein=[('f_rollkragen', 'rollkragen')], nah=144, stuecke=2, weit=0.02, gewichte=T.kragen_gewichte, kaefig=0.007),
        alltag_naht.oberteil_teil('pullover', 'f', 'f_pullover_roh', 'pullover', [('f_pullover', 'pullover'), ('f_pullover', 'flicken')], 560, runden=18, kante=0.0050, saum_gleich=0.0, bund=SAUM + 0.006, wichtig=lambda P: 0.8 * sk.weich(P[:, 2], 0.600, 0.570), rumpf=saum_gewichte, umgebung=['rollkragen']),
        dict(name='hose', form=kl.schmale_hose('f_hose_roh', 14), fein=[('f_hose', 'hose')], nah=430, stuecke=5, unter=['pullover'], weg=lambda c: c[:, 2] > 0.560, umgebung=['pullover', 'stulpen'], tiefe=0.03, rand=6, weit=0.03, kaefig=0.012, gewichte=T.hose_gewichte, annaehen=alltag_naht.nur_loecher(14), oeffnen=alltag_naht.oeffnen),
        dict(name='stiefel', form=T.gefuellt([('f_stiefel', n) for n in ('stiefel_l', 'sohle_l', 'stiefel_r', 'sohle_r')]), fein=[('f_stiefel', n) for n in ('stiefel_l', 'sohle_l', 'stiefel_r', 'sohle_r')], nah=400, wichtig=T.schuh_wichtig, stuecke=8, bild=0.8, kaefig=0.010, weit=0.02),
        dict(name='stulpen', fertig=True, form=[('f_stiefel_form', 'stulpen')], fein=[('f_stiefel', 'stulpe_l'), ('f_stiefel', 'stulpe_r')], nah=208, stuecke=4, bild=0.9, gewichte=T.nur_schienbein, kaefig=0.006),
        dict(name='buendel', fertig=True, form=[('f_buendel_form', 'buendel_nah')], fein=[('f_buendel', 'buendel')], nah=130, stuecke=3, knochen='werkzeug_r', kaefig=0.008, bild=0.7, umgebung=[]),
        dict(name='wurfnetz', fertig=True, form=[('f_wurfnetz_form', 'wurfnetz_nah')], fein=[('f_wurfnetz', 'wurfnetz')], nah=700, stuecke=60, knochen='last', kaefig=0.008, bild=0.35, umgebung=[], schnittmuster=netz_schnitt),
        dict(name='fang', fertig=True, form=[('f_fang_form', 'fang_nah')], fein=[('f_fang', 'fang')], nah=170, stuecke=4, knochen='schild_l', kaefig=0.012, bild=0.8, umgebung=[]),
        dict(name='leine', fertig=True, form=[('f_leine_form', 'leine_nah')], fein=[('f_leine', 'seil')], nah=12, stuecke=2, knochen='gehaenge', kaefig=0.004, bild=0.15, umgebung=[]),
    ]


# --- Bewegungen ---
def bewegungen(arm, so):
    import bewegungen as be
    import alltag_bewegung as ab
    from lib import bewegung as bw
    from lib.bewegung import dreh
    rig = bw.Rig(arm)
    G = be.griffe(rig)
    Neu = ab.neu(G)
    B = []
    # --- rudern: sitzt, holt mit dem ganzen Rücken durch; Hände folgen genau den Riemen des Bootes ---
    b = Neu(rig, 'rudern', masse.RUDERN['dauer'], masse.RUDERN['weg'])
    b.extra = dict(luft=True, sitzt=True)
    z = masse.RUDERN['zug']
    sitz = masse.SITZHOEHE + 0.078 - 0.546
    b.pose(0.00, {'huefte': (0, -0.022, sitz)}, huefte=(20, 0, 0), bauch=(11, 0, 0), brust=(12, 0, 0), hals=(-12, 0, 0), kopf=(-20, 0, 0), schulter_l=(0, -14, 0), schulter_r=(0, 14, 0))
    b.pose(0.12, {'huefte': (0, -0.016, sitz)}, huefte=(13, 0, 0), bauch=(9, 0, 0), brust=(10, 0, 0), hals=(-10, 0, 0), kopf=(-14, 0, 0), schulter_l=(0, -12, 0), schulter_r=(0, 12, 0))
    b.pose(0.28, {'huefte': (0, -0.002, sitz + 0.002)}, huefte=(-4, 0, 0), bauch=(1, 0, 0), brust=(2, 0, 0), hals=(0, 0, 0), kopf=(1, 0, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(z, {'huefte': (0, 0.006, sitz)}, huefte=(-14, 0, 0), bauch=(-5, 0, 0), brust=(-5, 0, 0), hals=(8, 0, 0), kopf=(12, 0, 0), schulter_l=(0, 12, 0), schulter_r=(0, -12, 0))
    b.pose(0.56, {'huefte': (0, 0.002, sitz)}, huefte=(-7, 0, 0), bauch=(0, 0, 0), brust=(0, 0, 0), hals=(4, 4, 0), kopf=(4, 10, 0), schulter_l=(0, 2, 0), schulter_r=(0, -2, 0))
    b.pose(0.80, {'huefte': (0, -0.014, sitz)}, huefte=(13, 0, 0), bauch=(8, 0, 0), brust=(8, 0, 0), hals=(-7, 3, 0), kopf=(-13, 7, 0), schulter_l=(0, -9, 0), schulter_r=(0, 9, 0))
    for s, x in (('l', 1), ('r', -1)):
        lage = {}
        for ph in np.arange(0, 1, 1 / 24):
            u = masse.riemenlage(ph, x)
            _, _, fl = masse.riemen(ph)
            f = np.radians(-14 - 0.45 * fl)                     # beim Flachdrehen des Blattes kippt das Handgelenk nach unten
            vor = np.array([0, -1.0, 0]) - u * (np.array([0, -1.0, 0]) @ u)
            vor /= np.linalg.norm(vor)
            hoch = np.cross(u, vor) * (1 if np.cross(u, vor)[2] > 0 else -1)
            lage[ph] = (masse.griff(ph, x), u, vor * np.cos(f) + hoch * np.sin(f))
        b.werkzeug(s, lage, pol=(0.85, 0.5, -0.55), ruhe=G[s])
        b.faust(s, {0.0: -6, z: -6, 0.55: 4, 0.90: 4})
    be.beine(b, rig, bw.standbahn(rig, 'l', dx=-0.020, dy=-0.345, aussen=9), bw.standbahn(rig, 'r', dx=-0.020, dy=-0.345, aussen=9), pol_l=(0.18, -1, 0.9), pol_r=(-0.18, -1, 0.9))
    B.append(b)
    # --- netz_werfen: ausholen, aus der Hüfte werfen, das Netz öffnet sich in der Luft und sinkt; dann das nächste Netz greifen ---
    LOS = 0.42
    b = Neu(rig, 'netz_werfen', 3.8)
    b.extra = dict(treffer=round(0.64 * b.dauer, 3), trefferpunkt=[0.05, round(masse.WASSER - masse.PLANKE, 3), 1.18])
    b.weich = False
    b.pose(0.00, {'huefte': (0.000, 0.004, -0.030)}, huefte=(5, -6, 0), bauch=(4, -4, 0), brust=(5, -4, 0), hals=(0, 6, 0), kopf=(0, 9, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.14, {'huefte': (-0.012, 0.008, -0.040)}, huefte=(6, -12, 1.5), bauch=(5, -8, 0), brust=(6, -10, 0), hals=(0, 14, 0), kopf=(0, 18, 0), schulter_l=(0, -4, 0), schulter_r=(0, -2, 0))
    b.pose(0.28, {'huefte': (-0.034, 0.016, -0.062)}, huefte=(8, -30, 4), bauch=(6, -14, 0), brust=(8, -18, 0), hals=(-2, 24, 0), kopf=(-3, 34, 0), schulter_l=(0, -12, 0), schulter_r=(0, -14, -4))
    b.pose(0.33, {'huefte': (-0.030, 0.012, -0.060)}, huefte=(8, -28, 3), bauch=(6, -14, 0), brust=(8, -18, 0), hals=(-2, 23, 0), kopf=(-3, 33, 0), schulter_l=(0, -12, 0), schulter_r=(0, -14, -4))
    b.pose(LOS, {'huefte': (0.024, -0.026, -0.030)}, huefte=(10, 14, -2), bauch=(4, 8, 0), brust=(2, 12, 0), hals=(-4, -12, 0), kopf=(-6, -16, 0), schulter_l=(0, 0, 4), schulter_r=(0, 12, -6))
    b.pose(0.48, {'huefte': (0.030, -0.034, -0.040)}, huefte=(15, 20, -3), bauch=(7, 10, 0), brust=(6, 14, 0), hals=(-6, -16, 0), kopf=(-12, -20, 0), schulter_l=(0, 4, 0), schulter_r=(0, 14, 0))
    b.pose(0.60, {'huefte': (0.018, -0.016, -0.034)}, huefte=(9, 10, -1.5), bauch=(5, 5, 0), brust=(5, 6, 0), hals=(-1, -8, 0), kopf=(3, -9, 0), schulter_l=(0, 0, 0), schulter_r=(0, 4, 0))
    b.pose(0.70, {'huefte': (0.004, 0.000, -0.034)}, huefte=(8, -2, 0), bauch=(5, 0, 0), brust=(6, 0, 0), hals=(3, 0, 0), kopf=(8, 0, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.82, {'huefte': (-0.020, 0.030, -0.120)}, huefte=(34, -20, 3), bauch=(12, -10, 0), brust=(14, -12, 0), hals=(2, -4, 0), kopf=(2, -6, 0), schulter_l=(0, -4, 0), schulter_r=(0, 8, 0))
    b.pose(0.86, {'huefte': (-0.020, 0.030, -0.120)}, huefte=(34, -20, 3), bauch=(12, -10, 0), brust=(14, -12, 0), hals=(2, -4, 0), kopf=(0, -6, 0), schulter_l=(0, -4, 0), schulter_r=(0, 8, 0))
    runter = (0.0, 0.05, -1.0)
    b.werkzeug('r', {0.00: ((-0.165, -0.150, 0.560), (0.25, -0.96, 0.05), runter), 0.14: ((-0.195, -0.120, 0.575), (0.10, -0.98, 0.05), (-0.10, 0.10, -1)),
                     0.28: ((-0.330, 0.120, 0.600), (-0.45, -0.85, 0.20), (-0.25, 0.20, -0.95)), 0.33: ((-0.325, 0.125, 0.610), (-0.45, -0.85, 0.20), (-0.35, 0.40, -0.85)),
                     0.375: ((-0.270, -0.170, 0.640), (0.05, -0.92, 0.35), (-0.20, 0.35, -0.92)), LOS: ((-0.075, -0.420, 0.830), (0.20, -0.75, 0.62), (0.10, -0.50, -0.85)),
                     0.48: ((-0.020, -0.430, 0.800), (0.40, -0.85, 0.30), (0.10, -0.40, -0.90)), 0.60: ((-0.090, -0.330, 0.640), (0.25, -0.95, 0.10), (0.10, -0.20, -1)),
                     0.70: ((-0.120, -0.270, 0.600), (0.25, -0.95, 0.05), runter), 0.82: ((-0.225, -0.250, 0.330), (0.20, -0.95, -0.15), runter), 0.86: ((-0.225, -0.250, 0.325), (0.20, -0.95, -0.15), runter),
                     0.94: ((-0.190, -0.190, 0.480), (0.25, -0.96, 0.0), runter)}, pol=(0.75, 0.9, -0.5), ruhe=G['r'])
    b.faust('r', {0.0: 4, 0.39: 4, LOS: 40, 0.48: 46, 0.56: 6, 0.67: 6, 0.70: 32, 0.79: 34, 0.84: 34, 0.87: 4})
    b.werkzeug('l', {0.00: ((0.060, -0.235, 0.590), (-0.45, -0.75, 0.45), (-0.55, -0.45, -0.70)), 0.14: ((0.000, -0.235, 0.575), (-0.45, -0.75, 0.45), (-0.60, -0.45, -0.65)),
                     0.28: ((-0.155, -0.165, 0.600), (-0.75, -0.35, 0.50), (-0.60, 0.30, -0.70)), 0.33: ((-0.150, -0.170, 0.605), (-0.75, -0.35, 0.50), (-0.60, 0.30, -0.70)),
                     LOS: ((0.145, -0.400, 0.850), (-0.35, -0.55, 0.75), (-0.10, -0.85, -0.50)), 0.48: ((0.240, -0.370, 0.850), (-0.40, -0.65, 0.65), (0.05, -0.80, -0.55)),
                     0.60: ((0.170, -0.270, 0.640), (-0.35, -0.90, 0.20), (-0.30, -0.35, -0.90)), 0.70: ((0.150, -0.180, 0.555), (-0.20, -0.95, 0.05), (-0.30, -0.15, -0.95)),
                     0.82: ((0.130, -0.250, 0.420), (-0.35, -0.90, 0.10), (-0.55, -0.20, -0.80)), 0.94: ((0.090, -0.230, 0.540), (-0.40, -0.85, 0.30), (-0.55, -0.35, -0.75))}, pol=(0.8, 0.7, -0.6), ruhe=G['l'])
    b.faust('l', {0.0: 8, 0.38: 8, LOS: 44, 0.48: 50, 0.60: 24, 0.80: 20, 0.92: 12})
    be.beine(b, rig, bw.standbahn(rig, 'l', dx=-0.004, dy=-0.120, aussen=6), bw.standbahn(rig, 'r', dx=0.016, dy=0.085, aussen=34))

    def flug(ph, D, H, r):
        q = float(np.clip((ph - LOS) / (0.64 - LOS), 0, 1))
        a, e_ = np.array([0.02, -0.46, 0.800]), np.array([0.05, -1.18, 0.052])
        X = a * (1 - q) + e_ * q + [0, 0, 0.62 * q * (1 - q)]
        if ph > 0.64:
            X = e_ - [0, 0, 0.34 * min((ph - 0.64) / 0.12, 1) ** 1.25]            # die Bleischnur zieht es unter die Oberfläche
        return dreh(55 * (1 - q) ** 1.5 * (ph < 0.64), 110 * q + 20, 0), X
    b.frei('last', ab.unsichtbar(flug, 0.785, 0.97))

    def leine(ph, D, H, r, b=b):
        a = r.punkt(D, H, 'werkzeug_r', G['r'][0])
        if ph <= 0.68:
            b._hand = a
        else:                                  # losgelassen: das Ende gleitet dem Netz hinterher ins Wasser
            q = min((ph - 0.68) / 0.08, 1.0)
            a = b._hand * (1 - q) + np.array([0.03, -0.86, -0.200]) * q + [0, 0, 0.16 * q * (1 - q)]
        n = flug(ph, D, H, r)[1] + [0, 0, 0.10]
        d = n - a
        b._l = float(np.linalg.norm(d))
        d /= b._l
        b._laenge[round(ph * b.bilder)] = b._l
        b._seil = _lang_nach(d) if ph <= 0 or b._seil is None else _mitdrehen(b._seil, d)
        return b._seil, a
    b._seil = None
    b._laenge = {}
    b.frei('gehaenge', ab.unsichtbar(leine, 0.785, 0.97))
    sicht = ab.stufe((0, 0.001), (LOS + 0.01, 0.001), (LOS + 0.02, 1), (0.765, 1), (0.78, 0.001), (1, 0.001))
    b.groesse = {'werkzeug_r': ab.stufe((0, 1), (LOS - 0.004, 1), (LOS + 0.012, 0.001), (0.825, 0.001), (0.85, 1), (1, 1)),
                 'last': ab.stufe((0, 0.001), (LOS - 0.004, 0.001), (LOS + 0.006, 0.12), (0.47, 0.45), (0.54, 0.88), (0.60, 1.0), (0.765, 1.0), (0.78, 0.001), (1, 0.001)),
                 'gehaenge': lambda ph, b=b: np.array([sicht(ph), sicht(ph), sicht(ph) * b._laenge.get(round(ph * b.bilder) % b.bilder, 1.0)])}
    B.append(b)
    # --- netz_einholen: Hand über Hand die Leine herein, dann den vollen Beutel über die Bordwand heben und abstellen ---
    b = Neu(rig, 'netz_einholen', 4.4)
    b.weich = False
    A_ = dict(huefte=(25, -5, 0), bauch=(11, -4, 0), brust=(11, -6, 0), hals=(-5, 5, 0), kopf=(-7, 8, 0))
    C_ = dict(huefte=(16, 5, 0), bauch=(6, 4, 0), brust=(6, 6, 0), hals=(-2, -5, 0), kopf=(0, -8, 0))
    b.pose(0.00, {'huefte': (0.008, 0.020, -0.066)}, **A_, schulter_l=(0, 0, 0), schulter_r=(0, 12, 0))
    b.pose(0.125, {'huefte': (0.004, 0.044, -0.050)}, **C_, schulter_l=(0, 2, 0), schulter_r=(0, -6, 0))
    ge = lambda P: {k: (w[0], -w[1], -w[2]) for k, w in P.items()}  # noqa: E731
    b.pose(0.18, {'huefte': (-0.008, 0.020, -0.066)}, **ge(A_), schulter_l=(0, -12, 0), schulter_r=(0, 0, 0))
    b.pose(0.305, {'huefte': (-0.004, 0.044, -0.050)}, **ge(C_), schulter_l=(0, 6, 0), schulter_r=(0, -2, 0))
    b.pose(0.41, {'huefte': (0.000, 0.012, -0.105)}, huefte=(38, 0, 0), bauch=(14, 0, 0), brust=(13, 0, 0), hals=(-4, 0, 0), kopf=(-8, 0, 0), schulter_l=(0, -8, 0), schulter_r=(0, 8, 0))
    b.pose(0.46, {'huefte': (0.000, 0.014, -0.108)}, huefte=(37, 0, 0), bauch=(14, 0, 0), brust=(12, 0, 0), hals=(-4, 0, 0), kopf=(-7, 0, 0), schulter_l=(0, -8, 0), schulter_r=(0, 8, 0))
    b.pose(0.60, {'huefte': (0.000, 0.040, -0.030)}, huefte=(-1, 0, 0), bauch=(-1, 0, 0), brust=(0, 0, 0), hals=(5, 0, 0), kopf=(8, 0, 0), schulter_l=(0, -4, 3), schulter_r=(0, 4, -3))
    b.pose(0.70, {'huefte': (0.000, 0.046, -0.034)}, huefte=(4, -5, 0), bauch=(3, -2, 0), brust=(3, -2, 0), hals=(4, 0, 0), kopf=(12, 0, 0), schulter_l=(0, -8, 0), schulter_r=(0, 2, 0))
    b.pose(0.81, {'huefte': (-0.006, 0.066, -0.140)}, huefte=(38, -6, 0), bauch=(13, -2, 0), brust=(14, -2, 0), hals=(2, 0, 0), kopf=(4, 0, 0), schulter_l=(0, -8, 0), schulter_r=(0, 8, 0))
    b.pose(0.86, {'huefte': (-0.004, 0.064, -0.130)}, huefte=(35, -5, 0), bauch=(12, -2, 0), brust=(13, -2, 0), hals=(2, 0, 0), kopf=(2, 0, 0), schulter_l=(0, -6, 0), schulter_r=(0, 6, 0))
    FANG_Y = -0.115                                # hier steht der Beutel: zwischen den Füßen, ganz innerhalb der Bordwand (die unten schmaler wird)
    WEIT, NAH = np.array([0.030, -0.420, 0.490]), np.array([0.075, -0.225, 0.640])
    seite = lambda x: ((x * -0.20, 0.62, 0.76), (x * -0.50, -0.80, -0.30))  # noqa: E731
    HEB, OBEN = np.array([0.052, -0.405, 0.365]), np.array([0.052, -0.275, 0.690])
    dreh_ab = lambda x, p, g: tuple(dreh(0, g, 0) @ (np.asarray(p) * [x, 1, 1]))  # noqa: E731
    gr = ((-0.80, -0.55, 0.10), (-0.15, -0.35, -0.92))                             # Fäuste um den Netzhals: Handrücken außen
    grx = lambda x: (tuple(np.array(gr[0]) * [x, 1, 1]), tuple(np.array(gr[1]) * [x, 1, 1]))  # noqa: E731
    for s, x, v in (('r', -1, 0.0), ('l', 1, 0.18)):
        P = {}
        for k in (0, 1):
            t0 = v + 0.36 * k - (0.36 if v else 0) + (0.0)
            for d, p in ((0.0, WEIT), (0.125, NAH), (0.18, NAH + [0.020, -0.040, 0.025]), (0.305, NAH + [-0.010, -0.075, -0.030])):
                q = t0 + d
                if -1e-6 <= q <= 0.31:
                    P[round(max(q, 0.0), 3)] = (tuple(p * [x, 1, 1]), *seite(x))
        P[0.41] = P[0.46] = (tuple(HEB * [x, 1, 1]), *grx(x))
        P[0.60] = (tuple(OBEN * [x, 1, 1]), *grx(x))
        tr = lambda g, R_=x: (tuple(dreh(0, g, 0) @ np.array(grx(R_)[0])), tuple(dreh(0, g, 0) @ np.array(grx(R_)[1])))  # noqa: E731
        P[0.70] = (dreh_ab(x, (0.052, -0.252, 0.660), -6), *tr(-6))
        P[0.81] = P[0.84] = (dreh_ab(x, (0.052, FANG_Y, 0.245), -6), *tr(-6))
        P[0.90] = (dreh_ab(x, (0.120, -0.270, 0.420), -4), *tr(-4))
        b.werkzeug(s, P, pol=(0.9, 0.5, -0.5), ruhe=G[s])
        f = {0.0: -4, 0.10: -4, 0.135: 30, 0.165: 24, 0.185: -4} if s == 'r' else {0.0: 26, 0.17: 26, 0.19: -4, 0.29: -4, 0.32: 30}
        b.faust(s, {**f, 0.38: 34, 0.42: -4, 0.83: -4, 0.87: 36, 0.96: 26 if s == 'l' else 6})
    be.beine(b, rig, bw.standbahn(rig, 'l', dx=0.012, dy=-0.095, aussen=10), bw.standbahn(rig, 'r', dx=0.022, dy=0.045, aussen=30))
    AUS = np.array([0.0, -0.660, 0.0])

    hoch = ab.stufe((0, 1), (0.865, 1), (0.885, 0.90), (0.945, 0.12), (1, 0.12))       # Höhe des Beutels, wenn er sich leert

    def fang(ph, D, H, r, b=b):
        l_, r_ = r.punkt(D, H, 'werkzeug_l', G['l'][0]), r.punkt(D, H, 'werkzeug_r', G['r'][0])
        m = (l_ + r_) / 2 - [0, 0, 0.128]
        tief = np.interp(ph, [0, 0.125, 0.18, 0.305, 0.41], [-0.34, -0.29, -0.28, -0.22, -0.17])
        im = AUS + [0, 0, tief]
        w = ab.stufe((0, 0), (0.41, 0), (0.47, 1), (1, 1))(ph)
        w = w * w * (3 - 2 * w)
        X = im * (1 - w) + m * w
        if ph > 0.835:                         # losgelassen: der schwere Beutel sackt auf die Bodenbretter und fällt flach zusammen
            q = min((ph - 0.835) / 0.022, 1.0)
            X = b._ab * [1, 1, 1 - q * q] + [0, 0, 0.108 * hoch(ph) * q * q - 0.05 * np.clip((ph - 0.945) / 0.015, 0, 1)]
        elif ph > 0.79:
            X[2] = max(X[2], 0.108)
            b._ab = X
        pend = 7 * np.sin((ph - 0.50) * 2 * np.pi / 0.13) * np.exp(-max(ph - 0.50, 0) / 0.10) if 0.50 < ph < 0.80 else 0.0
        return dreh(pend, -6 * np.clip((ph - 0.60) / 0.10, 0, 1), pend * 0.4), X
    b.frei('schild_l', fang)

    def leine2(ph, D, H, r, b=b):
        n = fang(ph, D, H, r)[1] + [0, 0, 0.13]
        h_ = [r.punkt(D, H, f'werkzeug_{s}', G[s][0]) for s in 'lr']
        a = min(h_, key=lambda p: np.linalg.norm(p - n))
        d = n - a
        l = float(max(np.linalg.norm(d), 0.004))
        d = d / l if l > 0.02 else np.array([0, 0, -1.0])
        b._laenge[round(ph * b.bilder)] = l
        if ph <= 0 or b._seil is None:
            b._seil = _lang_nach(d)
        elif ph <= 0.455:                      # danach ist der Beutel an der Hand und die Leine nicht mehr zu sehen
            b._seil = _mitdrehen(b._seil, d)
        return b._seil, a
    b._seil = None
    b._laenge = {}
    b.frei('gehaenge', ab.unsichtbar(leine2, 0.48, 0.98))
    s2 = ab.stufe((0, 1), (0.46, 1), (0.475, 0.001), (0.985, 0.001), (1, 1))
    da = ab.stufe((0, 0.001), (0.01, 0.02), (0.07, 1), (0.950, 1), (0.962, 0.001), (1, 0.001))      # taucht tief unter Wasser auf und verschwindet unter den Bodenbrettern
    b.groesse = {'schild_l': lambda ph: np.array([da(ph) * (0.55 + 0.45 * float(np.interp(ph, [0.935, 0.955], [1, 0])))] * 2 + [da(ph) * hoch(ph)]),
                 'gehaenge': lambda ph, b=b: np.array([s2(ph), s2(ph), s2(ph) * b._laenge.get(round(ph * b.bilder) % b.bilder, 1.0)])}
    fang_ = fang

    def unten(ph, D, H, r):                    # leer und unsichtbar zurück ins Wasser
        S, X = fang_(ph, D, H, r)
        return (S, X) if ph < 0.972 else (np.eye(3), AUS + [0, 0, -0.34])
    b._frei[0] = ('schild_l', unten)
    B.append(b)
    # --- gehen: breiter, wiegender Seemannsgang, Arme pendeln schwer ---
    W = 0.74
    b = Neu(rig, 'gehen', 1.12, W)
    b.halbschritt(0.0, {'huefte': (0, 0, -0.018)}, huefte=(5, -6, 1.0), bauch=(1, 3, 0), brust=(4, 8, -1), hals=(-3, -3, 0), kopf=(-5, -2.5, 0))
    b.halbschritt(0.14, {'huefte': (0.014, 0, -0.013)}, huefte=(6, -3, -3.6), bauch=(1, 2, 2.6), brust=(5, 5, 2.4), hals=(-4, -2, 0), kopf=(-5, -1.5, -1))
    b.halbschritt(0.30, {'huefte': (0.019, 0, 0.003)}, huefte=(4, 2, -3.0), bauch=(1, -1, 2.6), brust=(3, -2, 2.4), hals=(-2, 1, 0), kopf=(-5, 0.5, -1))
    for s, x, v in (('l', 1, 0.0), ('r', -1, 0.5)):
        for ph, a, u, h in ((0.0, 24, 14, 8), (0.25, 4, 2, 4), (0.5, -18, -18, -6), (0.75, 4, -8, -4)):
            b.pose((ph + v) % 1.0, **{f'oberarm_{s}': (a, 0, x * 31), f'unterarm_{s}': (u, 0, 0), f'hand_{s}': (h, 0, 0), f'schulter_{s}': (0, x * (-4 if ph == 0 else 4 if ph == 0.5 else 0), 0)})
    be.gang(b, rig, so, W, spur=0.060, stand=0.62, hub=0.044)
    B.append(b)
    # --- stehen: Hand an der Hüfte, schaut mit der flachen Hand über den Augen aufs Wasser hinaus ---
    b = Neu(rig, 'stehen', 7.2)
    b.pose(0.00, {'huefte': (0.026, 0.004, -0.012)}, huefte=(1, 5, -4.6), bauch=(1, -1, 3.2), brust=(1.0, -2, 3.2), hals=(0, -2, 0), kopf=(2, -5, -1), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.14, {'huefte': (0.028, 0.005, -0.0115)}, huefte=(1, 5, -4.8), bauch=(0, -1, 3.3), brust=(-1.6, -3, 3.2), hals=(0, -8, 0), kopf=(0, -14, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.28, {'huefte': (0.022, 0.003, -0.0120)}, huefte=(1, 4, -3.8), bauch=(1, 0, 2.6), brust=(1.0, 0, 2.4), hals=(-1, -3, 0), kopf=(-2, -4, 0), schulter_l=(0, 0, 0), schulter_r=(0, 2, 4))
    b.pose(0.38, {'huefte': (0.016, -0.002, -0.0120)}, huefte=(2, 3, -2.8), bauch=(1, 1, 2.0), brust=(1.0, 3, 1.8), hals=(2, 3, 0), kopf=(0, 6, 0), schulter_l=(0, 0, 0), schulter_r=(0, 5, 6))
    b.pose(0.50, {'huefte': (0.014, -0.004, -0.0125)}, huefte=(2, 3, -2.6), bauch=(1, 3, 1.8), brust=(0.0, 6, 1.6), hals=(2, 9, 0), kopf=(-1, 15, 0), schulter_l=(0, 0, -2), schulter_r=(0, 5, 7))
    b.pose(0.62, {'huefte': (0.014, -0.004, -0.0120)}, huefte=(2, 3, -2.6), bauch=(1, 1, 1.8), brust=(1.5, 1, 1.6), hals=(2, -1, 0), kopf=(0, -2, 0), schulter_l=(0, 0, 0), schulter_r=(0, 5, 6))
    b.pose(0.76, {'huefte': (0.018, 0.001, -0.0120)}, huefte=(1, 4, -3.4), bauch=(1, 0, 2.4), brust=(-1.2, -1, 2.4), hals=(0, -2, 0), kopf=(3, -3, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.88, {'huefte': (0.024, 0.003, -0.0125)}, huefte=(1, 5, -4.4), bauch=(1, -1, 3.0), brust=(1.0, -2, 3.0), hals=(1, -1, 0), kopf=(5, -4, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.werkzeug('l', {0.0: be.HUEFTHAND}, pol=(1.0, 0.8, 0.0), ruhe=G['l'], an='huefte')
    b.faust('l', {0.0: 20})
    b.weich = False
    ruht = ((-0.170, -0.030, 0.492), (0.10, -0.98, 0.10), (0.02, -0.12, -1))
    # flache Hand als Schirm über den Augen: Daumenseite an der Stirn, Handfläche nach unten
    schirm = ((-0.058, -0.168, 0.930), (0.10, 0.92, -0.10), (0.97, -0.14, 0.08))
    b.werkzeug('r', {0.0: ruht, 0.20: ruht, 0.28: ((-0.215, -0.190, 0.740), (0.30, -0.60, 0.70), (0.45, -0.45, 0.40)), 0.36: schirm, 0.64: schirm, 0.71: ((-0.225, -0.185, 0.740), (0.30, -0.60, 0.70), (0.35, -0.55, 0.10)), 0.80: ruht}, pol=(1.0, 0.25, -0.55), ruhe=G['r'])
    b.faust('r', {0.0: 30, 0.20: 30, 0.34: 52, 0.66: 52, 0.78: 30})
    be.beine(b, rig, bw.standbahn(rig, 'l', dx=-0.052, dy=0.012, aussen=9), bw.standbahn(rig, 'r', dx=-0.022, dy=-0.050, aussen=17))
    B.append(b)
    return B


def meta():
    g = lambda x: [round(float(q), 3) for q in (masse.DOLLE[0] * x, masse.DOLLE[2], -masse.DOLLE[1])]  # noqa: E731
    return dict(teile=dict(buendel=['netz_werfen'], wurfnetz=['netz_werfen'], leine=['netz_werfen', 'netz_einholen'], fang=['netz_einholen']),
                wasser=round(masse.WASSER - masse.PLANKE, 3), dollen=dict(links=g(1), rechts=g(-1)),
                boot=dict(modell='fischerboot', bewegungen=dict(rudern='rudern', netz_werfen='treiben', netz_einholen='treiben', stehen='treiben')))
