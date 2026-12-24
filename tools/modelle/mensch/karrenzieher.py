"""Karrenzieher: junger Knecht mit Tuchmütze, Leinenkittel mit Strick, Halstuch. Zieht den Holzkarren (siehe ../fahrzeuge/karren.py)."""
import os
import sys
import alltag_kleider as kl
from alltag_kleider import *
import alltag_naht as an
import teile as T

KZ = 'k'
FARBE = dict(kittel='#a07c45', hose='#43382e', strumpf='#8f8468', tuch='#86301f')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fahrzeuge'))
import masse                                   # noqa: E402
GRIFF = dict(x=masse.HOLM, y=masse.ACHSE + masse.GRIFF_Y, z=masse.GRIFF_Z)      # Mitte der Hände an den Deichselgriffen (halbe Breite, nach hinten, Höhe)
ACHSE = masse.ACHSE                            # so weit hinter dem Karrenzieher liegt die Radachse


def kittel():
    """Weiter Leinenkittel, am Hals geschlitzt, vom Strick gehalten."""
    o = oberteil('k', 'kittel', schlitz=(0.782, 0.018), rumpf=0.0055, arm=0.013, bauch=0.009, faelt=-0.055, achsel=0.034)
    an.kappe_rund(o)
    sichern('k_kittel_roh', o)


def kittel_fein():
    g = g_()
    o = holen('k_kittel_roh')['kittel']
    fein(o, 2)
    P = szene.punkte(o)
    rd = rand_abstand(o)
    a = arm_(P, g)
    h = sk.knitter(P, 24, 0.0014, 4) + 0.0009 * sk.rauschen(P, 38, 2, 1)
    for s, x in (('l', 1), ('r', -1)):
        sh = g[f'{s}-shoulder']
        d = P[:, 0] * x - (sh[0] * x + 0.022) - 0.25 * (0.80 - P[:, 2]) + np.where(P[:, 2] < 0.735, 9, 0)      # tief angesetzter Ärmel, Naht mit Kräuseln
        h += -0.0015 * np.exp(-(d / 0.0014) ** 2) + 0.0010 * np.exp(-((d - 0.003) / 0.0014) ** 2)
        kr = sk.weich(d, 0.0, 0.004) * sk.weich(d, 0.030, 0.006)
        h += kr * 0.0012 * np.sin((P[:, 1] + P[:, 2]) * 900 + 2 * sk.rauschen(P, 20, 1, 3))
    vorn = (np.abs(P[:, 0]) < 0.05) & (P[:, 1] < -0.02) & (P[:, 2] > 0.76)
    h += np.where(vorn, saumkante(rd, 0.0060, 0.0011, 0.0010), 0)
    h += np.where((a > 1.4) & (P[:, 2] < 0.72), saumkante(rd, 0.0130, 0.0013, 0.0016), 0)        # Bündchen
    rueck = (P[:, 1] > 0) & (P[:, 2] > 0.60)
    h += np.where(rueck, -0.0012 * np.exp(-((P[:, 2] - 0.800 + 0.10 * np.abs(P[:, 0])) / 0.0014) ** 2), 0)      # Schulterpasse hinten
    sk.verschieben(o, h)
    P = szene.punkte(o)
    # Flicken auf dem rechten Ellenbogen
    el = g['r-elbow']
    fl = aufnaeher(o, lambda Q: 0.021 - np.abs(np.linalg.norm(Q - el - [-0.012, 0.030, 0.006], axis=1)) + 0.0016 * sk.rauschen(Q, 60, 1, 4) - 9.0 * ((Q - el) @ np.array([0.5, -0.8, -0.2]) > 0.0), 0.0010, 0.0018, 'flicken', 0.0028)
    material.zuweisen(fl, material.leinen('#7f6a4a', 'flickenleinen', muster=1.2, schmutz=0.2))
    kn = []
    for z, x in ((0.794, 0.012),):
        c = strahl_punkt(o, (x, -0.4, z), (0, 1, 0))
        if c is not None:
            kn.append(knopf(c[0], c[1], 0.0046))
    szene.merkmal(o, 'fleck', np.clip(0.40 * sk.weich(a, 1.45, 1.85) + 0.35 * sk.maske_kugel(np.abs(P), (0.11, 0.0, 0.745), 0.045) + 0.35 * sk.maske_kugel(P, (0.01, -0.12, 0.655), 0.055) * (0.5 + 0.7 * sk.rauschen(P, 30, 2, 9)).clip(0, 1), 0, 1))
    sk.dicke(o, 0.0016, nach_aussen=-1)
    material.zuweisen(o, material.leinen(FARBE['kittel'], 'kittelleinen', schmutz=0.24, muster=1.1))
    k_ = zusammen('kittelknopf', *kn)
    material.zuweisen(k_, material.holz('#6d5639', 'knopfholz'))
    sichern('k_kittel', o, fl, k_)


def rock():
    o, form = kl.rock('k', ('k_kittel_roh', 'kittel'), 'a_hose_roh', ZU=0.392, weit=0.032, zu=0.05)
    sichern('k_rock_form', form)


def rock_fein():
    o = holen('k_rock_roh')['rock']
    fein(o, 2)
    P = szene.punkte(o)
    rd = np.where(P[:, 2] < 0.50, rand_abstand(o), 9)
    w = np.arctan2(P[:, 0], -(P[:, 1] + 0.012))
    seite = np.minimum(np.abs(w - 1.62), np.abs(w + 1.62)) * 0.13
    h = sk.knitter(P, 22, 0.0013, 7) + 0.0008 * sk.rauschen(P, 38, 2, 2) + saumkante(rd, 0.0110, 0.0013, 0.0012)
    h += -0.0013 * np.exp(-(seite / 0.0014) ** 2) + 0.0008 * np.exp(-((seite - 0.003) / 0.0014) ** 2)
    sk.verschieben(o, h)
    szene.merkmal(o, 'fleck', np.clip(0.55 * sk.weich(P[:, 2], 0.47, 0.39) * (0.6 + 0.6 * sk.rauschen(P, 16, 2, 8)).clip(0, 1.2) + 0.25 * sk.maske_kugel(P, (0.03, -0.13, 0.50), 0.06), 0, 1))
    sk.dicke(o, 0.0018, nach_aussen=-1)
    material.zuweisen(o, material.leinen(FARBE['kittel'], 'kittelleinen', schmutz=0.24, muster=1.1))
    sichern('k_rock', o)


def strick():
    kl.strick('k', [('k_kittel_roh', 'kittel'), ('k_rock_roh', 'rock')], eng=0.0025)


def halstuch():
    kl.halstuch('k', FARBE['tuch'], ('k_kittel_roh', 'kittel'))


def beinkleid():
    ho, st = material.wolle(FARBE['hose'], 'knechthose', schmutz=0.40), material.wolle(FARBE['strumpf'], 'knechtstrumpf', muster=1.0, schmutz=0.45)
    umfaerben('a_hose', 'k_hose', {'hose': ho, 'latz': ho, 'bund': ho, 'bandschleife': material.leder('#4a3019', 'beinriemen'), 'flicken': material.wolle('#6a5a3e', 'hosenflicken', muster=1.2)})
    umfaerben('a_strumpf', 'k_strumpf', {'strumpf': st})
    umfaerben('a_schuhe', 'k_schuhe', {'schuh': material.leder('#5a3b22', 'knechtschuh', schmutz=0.65, glanz=0.3), 'sohle': material.leder('#2c1d13', 'knechtsohle', schmutz=0.6, glanz=0.1)})


muetze = muetze_k
BAUEN = ['kittel', 'rock', 'kittel_fein', 'rock_fein', 'strick', 'halstuch', 'muetze', 'beinkleid']
EXTRA = dict(hut=44)
FERN = 1060
LOSE = ()
POSEN = [('rock', 'hose', 0.004, 0.36, 0.9), ('rock', 'kittel', 0.002, 0.54, 0.594, 0.02), ('strick', 'kittel', 0.0015, 0.585, 0.609, 0.014), ('strick', 'rock', 0.0015, 0.585, 0.616, 0.014)]

SCHICHT = [('strick', 'kittel', 0.002), ('strick', 'rock', 0.002), ('rock', 'kittel', 0.002), ('kittel', 'kopf', 0.004), ('halstuch', 'kopf', 0.003), ('halstuch', 'kittel', 0.002), ('rock', 'hose', 0.005), ('hose', 'struempfe', 0.004), ('schuhe', 'struempfe', 0.003),
           ('kittel', 'hand_l', 0.003), ('kittel', 'hand_r', 0.003)]


def _kopf(kz, unter, nah=980, dazu=()):
    ab = kl.unter_hut(kz, dict(k=-0.004, j=-0.003, f=-0.020)[kz])
    return dict(name='kopf', form=T.kopf_form(0.735), fein=[(f'{kz}_kopf', n) for n in ('kopf', 'haare', 'brauen', 'augapfel_l', 'augapfel_r')], nah=nah, schnittmuster=T.kopf_schnitt, bild=1.3, bildteil=T.GESICHT,
                unter=unter, weg=lambda c: ab(c) | T.unter_stoff(c), tiefe=0.03, rand=12, wichtig=T.kopf_wichtig, gewichte=T.kopf_gewichte, kaefig=0.013)


def _haende(ab=1.74, nah=236):
    return [dict(name=f'hand_{s}', form=T.hand_form(s, ab), fein=[('a_kopf', f'hand_{s}')], nah=nah, stuecke=4, bild=1.1, kaefig=0.006, glatt=0) for s in 'lr']


_SEIL = []


def _seilradius(P):
    """Abstand der Seilmitte von der Leibesmitte in Richtung jedes Punkts; dazu Richtung und eigener Abstand."""
    if not _SEIL:
        L = holen('k_strick_form')
        Q = szene.punkte(L['strick'])[:100].reshape(5, 20, 3).mean(0)          # die ersten 5 Reihen sind der doppelte Ring um den Leib
        for o in L.values():
            szene.loeschen(o)
        w = np.arctan2(Q[:, 0], -(Q[:, 1] + 0.012))
        i = np.argsort(w)
        _SEIL.append((w[i], np.hypot(Q[:, 0], Q[:, 1] + 0.012)[i], Q[i, 2]))
    w, r, z = _SEIL[0]
    a = np.arctan2(P[:, 0], -(P[:, 1] + 0.012))
    d = np.hypot(P[:, 0], P[:, 1] + 0.012)
    return np.interp(a, w, r, period=2 * np.pi), np.interp(a, w, z, period=2 * np.pi), d


def ueber_strick(P, rd=None):
    """Der Kittel bauscht sich rundum über den Strick – kein Spalt zwischen Stoff und Gürtel."""
    r, z, d = _seilradius(P)
    h = P[:, 2] - z
    k = sk.weich(h, 0.052, 0.020) * sk.weich(h, 0.004, 0.012) * (d < 0.19)
    unten = sk.weich(h, 0.010, 0.002) * (d < 0.19)
    ziel = np.maximum(d, r + 0.0035)
    neu = d * (1 - k) + ziel * k
    neu = neu * (1 - unten) + np.minimum(neu, r - 0.0100) * unten
    P[:, 0] *= neu / d
    P[:, 1] = (P[:, 1] + 0.012) * neu / d - 0.012
    return P


def unter_strick(P, rd=None):
    """Die geraffte Oberkante des Rocks liegt ganz unter dem Strick."""
    r, z, d = _seilradius(P)
    k = sk.weich(P[:, 2] - z, -0.022, -0.008)
    neu = d * (1 - k) + np.minimum(d, r - 0.0070) * k
    P[:, 0] *= neu / d
    P[:, 1] = (P[:, 1] + 0.012) * neu / d - 0.012
    return P


def TEILE():
    return [
        _kopf('k', ['kittel']),
        dict(name='hut', fertig=True, form=[('k_hut_form', 'hut')], fein=[('k_hut', 'hut')], nah=410, stuecke=5, knochen='kopf', kaefig=0.008),
        *_haende(),
        an.oberteil_teil('kittel', 'k', 'k_kittel_roh', 'kittel', [('k_kittel', 'kittel'), ('k_kittel', 'kittelknopf'), ('k_kittel', 'flicken')], 560, anpassen=ueber_strick, umgebung=['halstuch', 'strick']),
        dict(name='rock', fertig=True, form=[('k_rock_form', 'rock')], fein=[('k_rock', 'rock')], nah=420, stuecke=4, weit=0.03, kaefig=0.010, gewichte=lambda P, W, n: kl.rock_gewichte(P, W, n, 0.042), anpassen=unter_strick, umgebung=['strick'], oeffnen=an.oeffnen),
        dict(name='strick', fertig=True, form=[('k_strick_form', 'strick')], fein=[('k_strick', 'strick')], nah=260, stuecke=6, bild=1.2, gewichte=T.nur_taille, kaefig=0.0045, oeffnen=an.strick_unterlegen),
        dict(name='halstuch', fertig=True, form=[('k_halstuch_form', 'halstuch')], fein=[('k_halstuch', 'halstuch')], nah=290, stuecke=4, weit=0.02, gewichte=T.kragen_gewichte, kaefig=0.006),
        dict(name='hose', form=[('a_hose_roh', 'hose')], fein=[('k_hose', n) for n in ('hose', 'flicken', 'bund_l', 'bund_r', 'bandschleife_l', 'bandschleife_r')], nah=300, saum=0.009, stuecke=5, unter=['rock'], weg=lambda c: c[:, 2] > 0.52, tiefe=0.03, rand=4, weit=0.03, kaefig=0.014, anpassen=kl.schlank_unter_rock, gewichte=kl.hose_unter_rock, oeffnen=an.oeffnen),
        dict(name='struempfe', form=[('a_strumpf_roh', 'strumpf')], fein=[('k_strumpf', 'strumpf')], nah=170, stuecke=4, bild=0.7, unter=['schuhe'], tiefe=0.03, rand=5),
        dict(name='schuhe', form=T.gefuellt([('a_schuhe', n) for n in ('schuh_l', 'sohle_l', 'schuh_r', 'sohle_r')]), fein=[('k_schuhe', n) for n in ('schuh_l', 'sohle_l', 'schuh_r', 'sohle_r')], nah=466, wichtig=T.schuh_wichtig, stuecke=8, bild=0.8, kaefig=0.010),
    ]


def aermel():
    langarm('k', 'k_kittel_roh', 'kittel')


BAUEN.append('aermel')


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

    def griff(b, r=None):
        """Beide Hände umschließen die Deichselgriffe: Zeigefinger vorn, Handrücken außen."""
        for s, x in (('l', 1), ('r', -1)):
            p = np.array([x * GRIFF['x'], GRIFF['y'], GRIFF['z']])
            lage = {}
            for ph in np.arange(0, 1, 0.0625):         # die Hände gehen mit, wenn die Holme beim Rollen auf und ab wippen
                m = masse.ZIEHEN.get(b.name)
                dz = -masse.GRIFF_Y * np.sin(np.radians(masse.nicken(m['karren'], ph / m['schritte'], m['schritte']))) if m else 0
                lage[ph] = (p + [0, 0, dz], (0, -1, 0.04), (x * 0.10, -0.10, -1))
            if s == 'r' and r:
                lage = r(p)
            b.werkzeug(s, lage, pol={0.0: (0.45, 1.0, -0.1), 0.31: (0.45, 1.0, -0.1), 0.36: (1.0, 0.45, -0.45), 0.42: (0.9, -0.25, -0.65), 0.56: (0.9, -0.25, -0.65), 0.62: (1.0, 0.45, -0.45), 0.67: (0.45, 1.0, -0.1), 0.99: (0.45, 1.0, -0.1)} if s == 'r' and r else (0.45, 1.0, -0.1), ruhe=G[s])
            if not (s == 'r' and r):
                b.faust(s, {0.0: -6 if s == 'r' else -16})
        return b
    # --- ziehen: schwer beladen. Der ganze Körper liegt im Zug, kurze kräftige Schritte, der Karren gibt nur ruckweise nach ---
    W = masse.ZIEHEN['ziehen']['weg']
    b = Neu(rig, 'ziehen', masse.ZIEHEN['ziehen']['dauer'], W)
    b.halbschritt(0.00, {'huefte': (0.000, -0.060, -0.036)}, huefte=(15, -7, 1.0), bauch=(7, 3, 0), brust=(9, 6, -1), hals=(-9, -2, 0), kopf=(-13, -2, 0), schulter_l=(0, -3, 0), schulter_r=(0, -3, 0))
    b.halbschritt(0.14, {'huefte': (0.010, -0.052, -0.046)}, huefte=(18, -4, -3.0), bauch=(8, 2, 2), brust=(11, 4, 1), hals=(-10, -1, 0), kopf=(-15, -1, 0), schulter_l=(0, -5, 0), schulter_r=(0, 5, 0))
    b.halbschritt(0.32, {'huefte': (0.014, -0.068, -0.018)}, huefte=(14, 2, -2.5), bauch=(7, -1, 2), brust=(8, -2, 1), hals=(-8, 1, 0), kopf=(-13, 0, 0), schulter_l=(0, -2, 0), schulter_r=(0, 2, 0))
    griff(b)
    be.gang(b, rig, so, W, spur=0.050, stand=0.66, hub=0.034, mitte=0.055, auftritt=-8, abdruck=50)
    B.append(b)
    # --- ziehen_leer: zügiger Schritt, nur leicht vorgebeugt ---
    W = masse.ZIEHEN['ziehen_leer']['weg']
    b = Neu(rig, 'ziehen_leer', masse.ZIEHEN['ziehen_leer']['dauer'], W)
    b.halbschritt(0.00, {'huefte': (0, -0.020, -0.018)}, huefte=(7, -6, 1.0), bauch=(2, 3, 0), brust=(4, 6, -1), hals=(-4, -2, 0), kopf=(-5, -2, 0))
    b.halbschritt(0.14, {'huefte': (0.008, -0.018, -0.016)}, huefte=(8, -3, -3.0), bauch=(2, 2, 2), brust=(5, 4, 1), hals=(-5, -1, 0), kopf=(-5, -1, 0))
    b.halbschritt(0.30, {'huefte': (0.012, -0.022, 0.000)}, huefte=(6, 2, -2.5), bauch=(2, -1, 2), brust=(3, -2, 1), hals=(-3, 1, 0), kopf=(-5, 0, 0))
    griff(b)
    be.gang(b, rig, so, W, spur=0.047, stand=0.61, hub=0.042, mitte=0.012)
    B.append(b)
    # --- traben: im Laufschritt mit dem Karren (so schnell sind die Marktkarren auf der Karte); ein Doppelschritt = eine Radumdrehung ---
    for name, last in (('traben', 1.0), ('traben_leer', 0.0)):
        W = 1.80
        b = Neu(rig, name, 0.70, W, luft=True)
        v = 4.5 * last
        b.halbschritt(0.00, {'huefte': (0.000, -0.030 - 0.022 * last, -0.034)}, huefte=(10 + v, -8, 0.6), bauch=(4 + v / 2, 4, 0), brust=(5 + v / 2, 5, -1), hals=(-6 - v / 3, -2, 0), kopf=(-9 - v / 2, -1, 0))
        b.halbschritt(0.12, {'huefte': (0.006, -0.028 - 0.020 * last, -0.050)}, huefte=(12 + v, -5, -2.6), bauch=(5 + v / 2, 3, 1.6), brust=(6 + v / 2, 3, 1), hals=(-7 - v / 3, -1, 0), kopf=(-10 - v / 2, -1, 0))
        b.halbschritt(0.30, {'huefte': (0.005, -0.030 - 0.022 * last, -0.004)}, huefte=(9 + v, 4, -1.2), bauch=(4 + v / 2, -1, 1), brust=(4 + v / 2, -2, 1), hals=(-5 - v / 3, 1, 0), kopf=(-9 - v / 2, 0, 0))
        b.halbschritt(0.42, {'huefte': (0.001, -0.030 - 0.022 * last, 0.006)}, huefte=(9 + v, 0, 0), bauch=(4 + v / 2, 0, 0), brust=(4 + v / 2, 1, 0), hals=(-5 - v / 3, 0, 0), kopf=(-9 - v / 2, 0, 0))
        griff(b)
        be.gang(b, rig, so, W, spur=0.040, stand=0.32, hub=0.095, mitte=-0.010 + 0.020 * last, auftritt=-8, abdruck=52)
        B.append(b)
    # --- stehen: hält die Deichsel, atmet durch, wischt sich mit dem Handrücken den Schweiß von der Stirn ---
    b = Neu(rig, 'stehen', 7.0)
    b.pose(0.00, {'huefte': (0.018, 0.004, -0.012)}, huefte=(2, 4, -3.6), bauch=(3, 0, 2.6), brust=(3.0, -2, 2.4), hals=(0, -2, 0), kopf=(3, -4, -1), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.12, {'huefte': (0.020, 0.005, -0.0115)}, huefte=(2, 4, -3.8), bauch=(2, 0, 2.7), brust=(0.0, -3, 2.4), hals=(0, -8, 0), kopf=(0, -17, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.26, {'huefte': (0.016, 0.004, -0.0125)}, huefte=(2, 3, -3.2), bauch=(4, 0, 2.4), brust=(3.5, -3, 2.2), hals=(1, -9, 0), kopf=(4, -19, 1), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.40, {'huefte': (0.000, 0.000, -0.0120)}, huefte=(3, 0, 0.0), bauch=(3, 0, 0.0), brust=(2.0, 1, -0.5), hals=(4, 0, 0), kopf=(8, -2, 3), schulter_l=(0, 0, -1), schulter_r=(0, 4, 5))
    b.pose(0.50, {'huefte': (-0.008, 0.001, -0.0120)}, huefte=(3, -1, 1.6), bauch=(2, 0, -1.2), brust=(1.0, 2, -1.6), hals=(5, 1, 0), kopf=(9, 3, 4), schulter_l=(0, 0, 0), schulter_r=(0, 6, 7))
    b.pose(0.60, {'huefte': (-0.012, 0.002, -0.0125)}, huefte=(2, -2, 2.4), bauch=(3, 0, -1.8), brust=(2.0, 2, -2.0), hals=(4, 1, 0), kopf=(7, 9, 2), schulter_l=(0, 0, 0), schulter_r=(0, 4, 5))
    b.pose(0.74, {'huefte': (-0.012, 0.002, -0.0120)}, huefte=(2, -2, 2.6), bauch=(2, 0, -2.0), brust=(-0.5, 2, -2.0), hals=(0, 6, 0), kopf=(1, 13, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.88, {'huefte': (0.004, 0.003, -0.0125)}, huefte=(2, 1, -0.8), bauch=(3, 0, 0.6), brust=(3.0, 0, 0.6), hals=(0, 1, 0), kopf=(3, 2, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))

    def wischen(p):
        zu = (p, (0, -1, 0.04), (-0.10, -0.10, -1))
        st = lambda x, z: ((x, -0.150, z), (0.10, -0.25, 0.95), (0.96, -0.20, -0.10))  # noqa: E731
        return {0.0: zu, 0.31: zu, 0.355: (p + [-0.040, -0.050, 0.045], (0.0, -0.80, 0.55), (0.30, -0.45, -0.70)), 0.42: st(-0.095, 0.925), 0.47: st(-0.055, 0.938), 0.52: st(-0.012, 0.934), 0.56: st(-0.050, 0.915), 0.625: (p + [-0.045, -0.055, 0.060], (0.0, -0.80, 0.55), (0.30, -0.45, -0.70)), 0.67: zu, 0.99: zu}
    b_weich = b.weich
    b.weich = False
    griff(b, wischen)
    b.weich = b_weich
    b.faust('r', {0.0: -6, 0.31: -6, 0.35: 26, 0.60: 26, 0.66: -6})
    be.beine(b, rig, bw.standbahn(rig, 'l', dx=-0.062, dy=0.012, aussen=9), bw.standbahn(rig, 'r', dx=-0.040, dy=-0.050, aussen=14))
    B.append(b)
    return B


def meta():
    g = lambda x: [round(x * GRIFF['x'], 3), GRIFF['z'], round(-GRIFF['y'], 3)]  # noqa: E731
    return dict(griffe=dict(links=g(1), rechts=g(-1)), karren=dict(modell='karren', versatz=[0, 0, -ACHSE], bewegungen=dict(ziehen='rollen_schwer', ziehen_leer='rollen', stehen='stehen', traben='rollen_schwer', traben_leer='rollen')))
