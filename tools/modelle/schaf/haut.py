"""Kopf, Augen, Ohren und Beine: feine Netze mit kurzem Haar, bemalt wie am echten Tier (rosige Nase, dunkle Lidränder,
goldbraunes Auge mit waagrechter Pupille, dunkles Horn, unten etwas Erde)."""
from koerper import *
from lib import skulptur as sk
from lib.material import linear
import stoffe
from lib import material

HELL, WARM, ROSA, LID, HORN, ERDE = (np.array(linear(c)) for c in ('#d3c6ae', '#b59c78', '#b98f7e', '#4a3a30', '#4b4036', '#6f5a40'))


def _misch(F, w, farbe):
    w = np.clip(w, 0, 1)[:, None]
    return F * (1 - w) + farbe * w


def _auge(P, seite):
    """Farbe des Augapfels in Kopf-Achsen: bernsteinfarbene Regenbogenhaut, querliegende Pupille mit weichen Enden."""
    q = (P - AUGE * [seite, 1, 1]) / AUGE_R
    # Blickachse: zur Seite, etwas nach vorn; „waagrecht“ gilt beim gewöhnlichen Kopfhalten in der Welt
    b = v3(seite * 0.93, 0.27, 0.30)
    b /= np.linalg.norm(b)
    oben = KM @ v3(0, 0, 1)
    oben = oben - b * (oben @ b)
    oben /= np.linalg.norm(oben)
    quer = np.cross(oben, b)
    n = q / np.linalg.norm(q, axis=1)[:, None]
    x, y, vorn = n @ quer, n @ oben, n @ b
    r = np.hypot(x, y)
    iris1, iris2, pup, weiss = (np.array(linear(c)) for c in ('#64481f', '#2c1d0e', '#040303', '#241812'))
    F = np.tile(weiss, (len(P), 1))
    streif = 0.5 + 0.5 * np.sin(np.arctan2(y, x) * 21 + 3 * np.sin(np.arctan2(y, x) * 9))
    ir = iris2 + (iris1 - iris2) * (sk.weich(r, 0.86, 0.35) * 0.72 + 0.28 * streif)[:, None]
    F = _misch(F, sk.weich(r, 0.95, 0.86) * (vorn > 0), ir)
    p = np.maximum(np.abs(x) - 0.34, 0)
    F = _misch(F, sk.weich(np.hypot(p, y * 1.0), 0.23, 0.17) * (vorn > 0), pup)
    return F


def kopf(fein=0.11):
    """Kopf, zwei Ohren und zwei Augen. Liefert Liste von Objekten."""
    form = kopf_form()
    k = netz_cm(in_welt(form), 'kopf_fein', fein, True)
    W = szene.punkte(k) / CM
    P = welt_zu_kopf(W)
    x, u, w = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    FL = _wuchs_kopf(P)
    # Haar: feine Unregelmäßigkeit in der Fläche, unter dem Auge kleine Hautfalten
    h = 0.035 * sk.rauschen(P, (0.9, 0.35, 0.9), 3, 2)
    a = np.hypot(u - AUGE[1], (w - AUGE[2]))
    h += 0.05 * np.sin(a * 5.2) * sk.weich(a, 3.6, 2.6) * sk.weich(a, 1.7, 2.1) * (x > 2.8)
    # Nasenrücken und Maul: Fältchen über den Nüstern
    h += 0.03 * np.sin(u * 7.5 + 1.5 * np.sin(x * 2)) * sk.weich(u, 20.0, 21.5) * sk.weich(u, 24, 22.8) * sk.weich(w, -4.0, -2.8)
    h += 0.030 * _strich(P, FL) * sk.weich(u, 23.5, 20.5)                       # kurze Härchen in Wuchsrichtung
    sk.verschieben(k, h * CM)
    F = np.tile(HELL, (len(P), 1))
    strich = _strich(P, FL)
    F = _misch(F, 0.34 + 0.45 * sk.rauschen(P, 0.22, 3, 5), WARM)
    F = F * (1 + 0.20 * strich)[:, None]
    # Knochen und Mulden: über dem Jochbogen heller, in Tränengrube, Schläfe und unter dem Jochbogen dunkler
    mulde = np.maximum.reduce([0.45 * sk.weich(np.hypot((u - 13.4) / 2.4, (w + 1.2) / 1.0), 1.1, 0.2), 0.8 * sk.weich(np.hypot((u - 14.0) / 4.5, (w + 4.8) / 0.9), 1.2, 0.2), 0.7 * sk.weich(np.hypot((u - 5.4) / 2, (w - 0.8) / 1.4), 1.1, 0.2)]) * (x > 2.2)
    F = _misch(F, mulde * 0.42, WARM * 0.72)
    # wärmeres Haar auf Stirn, um die Augen und am Kieferwinkel; dünnes Haar auf dem Nasenrücken lässt Haut durch
    fleck = np.clip(0.55 + 0.6 * sk.rauschen(P, 0.42, 3, 15), 0, 1)
    aug = np.hypot((u - AUGE[1]) / 1.3, w - AUGE[2])
    F = _misch(F, fleck * np.maximum.reduce([0.5 * sk.weich(aug, 5.0, 2.0) * (x > 1.5), 0.4 * sk.weich(u, 7, 2), 0.35 * sk.weich(np.hypot(u - 6, w + 7), 5, 1.5)]), WARM * 0.85)
    F = _misch(F, fleck * 0.22 * sk.weich(w, -2.5, -0.5) * sk.weich(u, 10, 15), ROSA)
    # rosige, dünn behaarte Haut um Nase, Lippen und Kinn, um die Nüstern grau überlaufen
    nase = sk.weich(u + 0.35 * np.abs(w + 4), 21.6, 24.6)
    F = _misch(F, nase * 0.85, ROSA)
    F = _misch(F, sk.weich(u, 24.0, 25.2) * 0.45 * np.clip(0.6 + sk.rauschen(P, 1.4, 2, 9), 0, 1), np.array(linear('#6e5850')))
    # Lidränder und Tränenstrich
    q = lidabstand(P)
    F = _misch(F, sk.weich(q, 1.1, 0.15) * (x > 3.2) * 0.35, WARM * 0.55)
    F = _misch(F, sk.weich(q, 0.34, 0.10) * (x > 3.6) * 0.92, LID)
    tr = np.hypot((w + 0.9 + 0.30 * (u - 11)) / 0.7, 0) + sk.weich(u, 12, 16) * 2
    F = _misch(F, sk.weich(tr, 1.0, 0.1) * (u > 10.4) * (x > 2.5) * 0.35, np.array(linear('#8a6d50')))
    # Maulspalte und Nüsternöffnung dunkel (liegen tief im Schatten)
    tief = -form.f(P)
    maulspalt = sk.weich(np.abs(w + 5.95 - 0.09 * np.maximum(24 - u, 0)), 0.34, 0.1) * sk.weich(u, 18.0, 23.0)
    F = _misch(F, maulspalt * 0.45, np.array(linear('#4b332a')))
    loch = _nuester(P)
    F = _misch(F, sk.weich(loch, 0.10, -0.12), np.array(linear('#20130f')))
    # unten am Kinn und an den Wangen vom Grasen leicht grünlich-grau
    F = _misch(F, sk.weich(u, 18, 23) * sk.weich(w, -5.0, -7.5) * 0.28, np.array(linear('#8c8560')))
    szene.merkmal(k, 'faser', FL)
    szene.merkmal(k, 'farbe', np.clip(F, 0, 1))
    material.zuweisen(k, stoffe.fell())
    aus = [k]
    for s, n in ((1, 'l'), (-1, 'r')):
        o = ohr_netz(f'ohr_{n}', 90, 96, s)
        szene.unterteilen(o, 1)
        aus.append(_ohr_malen(o, s))
        e = netz_cm(in_welt(f.ellipsoid(AUGE * [s, 1, 1], AUGE_R)), f'auge_{n}', 0.07)
        szene.merkmal(e, 'farbe', _auge(welt_zu_kopf(szene.punkte(e) / CM), s))
        material.zuweisen(e, stoffe.nass())
        aus.append(e)
    return aus


def _wuchs_kopf(P):
    """Faserkoordinaten (quer, quer, längs) des kurzen Kopfhaars: vom Nasenrücken nach hinten-unten zu den Wangen."""
    x, u, w = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    neig = 0.55 * sk.weich(w, 0.5, -4.0) + 0.22 * sk.rauschen(P, 0.13, 2, 61)      # an den Wangen läuft das Haar schräg
    l = u * np.cos(neig) + w * np.sin(neig)
    q = -u * np.sin(neig) + w * np.cos(neig)
    return np.stack([x + 0.0 * u, q, l], 1)


def _strich(P, FL):
    """Haarsträhnchen: längs gestrecktes Rauschen, −1..1."""
    return 0.6 * sk.rauschen(FL, (2.6, 2.6, 0.42), 2, 7) + 0.6 * sk.rauschen(FL, (5.2, 5.2, 0.8), 2, 8)


LID_HUB = 0.35            # dabei hebt es sich ein wenig (cm), damit der Augapfel nicht durchstößt
LID_WINKEL = 60         # so weit dreht sich das Oberlid beim Blinzeln nach unten (Grad)


def _nuester(P):
    q = f.schlauch([(0.62, 24.95, -3.75), (1.25, 24.55, -3.25), (1.95, 23.6, -2.9), (2.5, 22.3, -2.95)], [0.30, 0.50, 0.40, 0.12])
    return q.f(P * [1, 1, 1] * np.where(P[:, :1] < 0, -1, 1) ** np.array([1, 0, 0]))


def _ohr_malen(o, s):
    P = szene.punkte(o)
    N = szene.normalen(o)
    W = P / CM * [s, 1, 1]
    n = N * [s, 1, 1]
    t = np.clip((W[:, 0] - OHR[0]) / 10.6, 0, 1)
    innen = sk.weich(n @ v3(0.10, -0.80, -0.59), 0.1, 0.6)
    F = np.tile(HELL * 0.97, (len(W), 1))
    F = F * (1 + 0.08 * sk.rauschen(W, (0.6, 2.2, 2.2), 3, 3))[:, None]
    F = _misch(F, innen * 0.75 * sk.weich(t, 1.0, 0.75), ROSA * 1.05)
    F = _misch(F, innen * sk.weich(t, 0.30, 0.02) * 0.85, np.array(linear('#4a2f27')))
    # helle Haarbüschel im Ohr, längs gestreift
    h = np.clip(sk.rauschen(W, (0.35, 2.4, 2.4), 2, 4) * 1.4, 0, 1)
    F = _misch(F, innen * h * 0.6, HELL)
    F = _misch(F, sk.weich(t, 0.86, 1.0) * 0.25, WARM * 0.8)
    szene.merkmal(o, 'farbe', np.clip(F, 0, 1))
    sk.verschieben(o, (0.03 * sk.rauschen(W, (0.4, 1.6, 1.6), 2, 6) + 0.05 * innen * h) * CM)
    material.zuweisen(o, stoffe.fell())
    return o


def beine(fein=0.11):
    """Linkes Vorder- und Hinterbein (rechts wird später gespiegelt). Liefert {'v': [Haut, Huf], 'h': […]}."""
    aus = {}
    fell, horn = stoffe.fell(), stoffe.horn()
    for k, g in (('v', vorderbein), ('h', hinterbein)):
        haut, huf = g()
        haut = haut.schnitt(f.halbraum((0, 0, 50.0 if k == 'v' else 42.0), (0, 0, 1), 100), 0.5)
        o = netz_cm(haut, f'bein_{k}_fein', fein)
        P = szene.punkte(o) / CM
        z = P[:, 2]
        FL = P * [1, 1, 1] + np.c_[0.35 * sk.rauschen(P, 0.2, 2, 62), 0.35 * sk.rauschen(P, 0.2, 2, 63), 0 * P[:, 0]]
        st = _strich(P, FL)
        sk.verschieben(o, (0.045 * sk.rauschen(P, (0.8, 0.8, 0.3), 3, 2) + 0.045 * st * sk.weich(P[:, 2], 3.8, 5.0)) * CM)
        szene.merkmal(o, 'faser', FL)
        F = np.tile(HELL * 0.96, (len(P), 1))
        F = _misch(F, 0.35 + 0.35 * sk.rauschen(P, 0.16, 3, 5), WARM)
        F = F * (1 + 0.24 * st)[:, None]
        # Rinne zwischen Knochen und Sehne sowie Gelenkbeugen dunkler
        F = _misch(F, _rinne(P, k) * 0.45, WARM * 0.62)
        gel = (VORN[3] if k == 'v' else HINTEN[2])
        r = np.clip(0.5 + 0.6 * sk.rauschen(P, 0.35, 3, 11), 0, 1)
        # Erde: unten viel, an der Vorderseite der Fußwurzel (Knien beim Hinlegen) abgewetzt
        F = _misch(F, sk.weich(z, 13, 1.5) * (0.35 + 0.5 * r), ERDE)
        F = _misch(F, sk.weich(np.linalg.norm((P - gel - [0, -1.5, 0]) / [2.2, 2, 3.2], axis=1), 1.2, 0.3) * (0.55 if k == 'v' else 0.25), ERDE * 1.3)
        F = _misch(F, sk.weich(z, 5.0, 3.3) * 0.45, np.array(linear('#5b4636')))
        szene.merkmal(o, 'farbe', np.clip(F, 0, 1))
        material.zuweisen(o, fell)
        hf = netz_cm(huf, f'huf_{k}_fein', 0.1)
        P = szene.punkte(hf) / CM
        F = np.tile(HORN, (len(P), 1)) * (1 + 0.25 * sk.rauschen(P, (0.7, 0.7, 2.6), 3, 13))[:, None]
        F = _misch(F, sk.weich(P[:, 2], 1.4, 0.0) * 0.6, ERDE * 0.9)
        F = _misch(F, sk.weich(P[:, 2], 2.6, 4.2) * 0.35, WARM * 0.8)
        szene.merkmal(hf, 'farbe', np.clip(F, 0, 1))
        material.zuweisen(hf, horn)
        aus[k] = [o, hf]
    return aus


def _rinne(P, k):
    """0..1: Furche zwischen Röhrbein und Beugesehne, Vertiefung über der Ferse."""
    Q = VORN if k == 'v' else HINTEN
    a, b = Q[-3], Q[-2]
    t = np.clip((a[2] - P[:, 2]) / (a[2] - b[2]), 0, 1)
    y = a[1] + (b[1] - a[1]) * t + 0.55
    f_ = sk.weich(np.abs(P[:, 1] - y), 0.55, 0.1) * sk.weich(P[:, 2], b[2] + 0.5, b[2] + 2.5) * sk.weich(P[:, 2], a[2] - 0.5, a[2] - 2.5)
    if k == 'h':
        f_ = np.maximum(f_, sk.weich(np.hypot(P[:, 1] - (a[1] - 0.6), (P[:, 2] - a[2] - 5.0) / 2.2), 1.4, 0.2))
    return f_


def spiegeln(o, name=None):
    """Rechte Seite: Netz samt Farbe spiegeln."""
    n = szene.kopie(o, name or o.name + '_r')
    szene.setze_punkte(n, szene.punkte(n) * [-1, 1, 1])
    n.data.flip_normals()
    return n
