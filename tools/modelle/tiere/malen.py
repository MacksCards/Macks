"""Bemalen der feinen Tierkörper: Farben an die Punkte, Wuchsrichtung des Fells, Augen, Haarsträhnen."""
from formbau import *
from lib.material import linear
from lib import material
import stoffe

F = lambda h: np.array(linear(h))  # noqa: E731


def misch(A, w, farbe):
    w = np.clip(w, 0, 1)[:, None]
    return A * (1 - w) + farbe * w


def fertig(ob, farbe, stoff, faser=None, muster=None):
    """Farbe, Wuchsrichtung und Muster an die Punkte schreiben, Material zuweisen."""
    szene.merkmal(ob, 'farbe', np.clip(farbe, 0, 1))
    if faser is not None:
        szene.merkmal(ob, 'faser', faser)
    szene.merkmal(ob, 'muster', np.zeros(len(farbe)) if muster is None else np.clip(muster, 0, 1))
    material.zuweisen(ob, stoff)
    return ob


def wuchs(P, K, bein_oben=85.0, leib=18.0):
    """Faserkoordinaten (quer, quer, längs) in cm: am Leib läuft das Haar nach hinten-unten, am Bein nach unten, am Kopf zur Nase."""
    a = np.radians(-leib)
    y, z = P[:, 1], P[:, 2]
    A = np.stack([P[:, 0], -np.sin(a) * y + np.cos(a) * z, np.cos(a) * y + np.sin(a) * z], 1)
    B = np.stack([P[:, 0], y, z], 1)
    q = K.lokal(P)
    C = np.stack([q[:, 0], q[:, 2], q[:, 1]], 1)
    wb = weich(z, bein_oben, bein_oben - 18)[:, None]
    wk = (weich(q[:, 1], -10, 2) * weich(P[:, 1] - K.o[1], 14, 2) * weich(q[:, 2], -36, -24))[:, None]
    return (A * (1 - wb) + B * wb) * (1 - wk) + C * wk


def strich(FA, dicht=1.0):
    """Haarsträhnchen: längs gestrecktes Rauschen, −1..1."""
    return 0.6 * sk.rauschen(FA * dicht, (1.3, 1.3, 0.20), 2, 7) + 0.6 * sk.rauschen(FA * dicht, (2.6, 2.6, 0.40), 2, 8)


def augapfel_fein(t, s, name, iris1='#4a2a12', iris2='#1c0f07', weiss='#1a100c', pupille=0.42):
    """Augapfel mit Regenbogenhaut und querliegender Pupille (t = Tiermodul)."""
    e = netz_cm(t.K.in_welt(f.ellipsoid(t.AUGE * [s, 1, 1], t.AUGE_R)), name, t.AUGE_R * 0.035)
    P = t.K.lokal(szene.punkte(e) / CM)
    q = (P - t.AUGE * [s, 1, 1]) / t.AUGE_R
    b = v3(s * 0.94, 0.16, 0.20)
    b /= np.linalg.norm(b)
    oben = t.K.M @ v3(0, 0, 1)
    oben = oben - b * (oben @ b)
    oben /= np.linalg.norm(oben)
    quer = np.cross(oben, b)
    n = q / np.linalg.norm(q, axis=1)[:, None]
    x, y, vorn = n @ quer, n @ oben, n @ b
    r, w = np.hypot(x, y), np.arctan2(y, x)
    A = np.tile(F(weiss), (len(P), 1))
    streif = 0.5 + 0.5 * np.sin(w * 21 + 3 * np.sin(w * 9))
    ir = F(iris2) + (F(iris1) - F(iris2)) * (weich(r, 0.92, 0.35) * 0.72 + 0.28 * streif)[:, None]
    A = misch(A, weich(r, 0.98, 0.90) * (vorn > 0), ir)
    A = misch(A, weich(np.hypot(np.maximum(np.abs(x) - pupille * 0.8, 0), y), 0.30, 0.22) * (vorn > 0), F('#030202'))
    return fertig(e, A, stoffe.glatt('tier_auge', 0.06, 0.9), muster=np.ones(len(P)))


def ohr_fein(t, s, name, fell, innen, rand, haar=None):
    """Ohr mit Fell außen, dünn behaarter Haut innen und dunklem Rand."""
    R = t.ohr_punkte(80, 80)
    o = f.aussen_richten(f.ringe(name, R * [s, 1, 1] * CM, geschlossen_oben=True, geschlossen_unten=True))
    P, N = szene.punkte(o) / CM, szene.normalen(o)
    i, j = np.meshgrid(np.arange(80), np.arange(80), indexing='ij')
    i, j = i.ravel(), j.ravel()
    T = i / 79
    drin = (j >= 40).astype(float)
    kante = np.minimum(np.abs(j - 39.5), np.minimum(j, 79 - j) + 0.5) / 40
    st = sk.rauschen(P, (1.6, 1.6, 0.35), 2, 3)
    A = np.tile(fell, (len(P), 1)) * (1 + 0.12 * st)[:, None]
    A = misch(A, drin * weich(kante, 0.02, 0.20), innen)
    A = misch(A, drin * weich(T, 0.45, 0.05) * 0.75, innen * 0.35)
    h = np.clip(sk.rauschen(P, (2.2, 2.2, 0.22), 2, 5) * 1.6, 0, 1) * drin * weich(T, 0.95, 0.5)
    A = misch(A, h * 0.75, fell if haar is None else haar)
    A = misch(A, weich(kante, 0.10, 0.02) * 0.6 * weich(T, 0.3, 0.6) + weich(T, 0.86, 1.0) * 0.7, rand)
    sk.verschieben(o, (0.05 * st + 0.16 * h) * CM)
    return fertig(o, A, stoffe.fell('tier_ohr'), P, np.zeros(len(P)))


def straehnen(name, kurven, radien, farben, ecken=5, verjuengt=(0.55, 1.0, 0.9, 0.55, 0.12), flach=0.55, faser=None):
    """Viele Haarsträhnen als dünne, spitz zulaufende Schläuche. kurven N × M × 3 (cm), radien je Strähne, farben N × 3."""
    C = np.asarray(kurven, float)
    n, m = C.shape[:2]
    T = np.gradient(C, axis=1)
    T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-9
    a = np.cross(T, [0.0, 0.31, 0.95])
    a /= np.linalg.norm(a, axis=2, keepdims=True) + 1e-9
    b = np.cross(T, a)
    prof = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(verjuengt)), verjuengt)
    r = np.asarray(radien, float)[:, None] * prof[None]
    w = np.arange(ecken) * 2 * np.pi / ecken
    P = C[:, :, None] + r[:, :, None, None] * (np.cos(w)[None, None, :, None] * a[:, :, None] + flach * np.sin(w)[None, None, :, None] * b[:, :, None])
    i, j, k = np.meshgrid(np.arange(n), np.arange(m - 1), np.arange(ecken), indexing='ij')
    nr = lambda i, j, k: (i * m + j) * ecken + k % ecken  # noqa: E731
    Q = np.stack([nr(i, j, k), nr(i, j, k + 1), nr(i, j + 1, k + 1), nr(i, j + 1, k)], -1).reshape(-1, 4)
    o = szene.netz(name, P.reshape(-1, 3) * CM, Q)
    f.aussen_richten(o)
    L = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(C, axis=1), axis=2), 1)], 1)
    rng = np.random.default_rng(5)
    v = rng.random((n, 2)) * 400
    FA = np.stack([np.repeat((v[:, :1] + np.cos(x) * 0.3)[:, None], m, 1)[:, :, 0] for x in w], 2)
    FB = np.stack([np.repeat((v[:, 1:] + np.sin(x) * 0.3)[:, None], m, 1)[:, :, 0] for x in w], 2)
    FL = np.repeat(L[:, :, None], ecken, 2)
    A = np.repeat(np.asarray(farben), m * ecken, 0)
    fertig(o, A, stoffe.langhaar(), np.stack([FA.ravel(), FB.ravel(), FL.ravel()], 1))
    return o


def schlauch_netz(name, C, r, ecken):
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    n = v3(1, 0, 0)
    R = []
    for i in range(len(C)):                                                # Ebene mitführen, damit sich nichts verdreht
        n = n - T[i] * (n @ T[i])
        n /= np.linalg.norm(n)
        b = np.cross(T[i], n)
        w = np.arange(ecken) * 2 * np.pi / ecken
        R.append(C[i] + r[i] * (np.cos(w)[:, None] * n + np.sin(w)[:, None] * b))
    return f.aussen_richten(f.ringe(name, np.array(R) * CM, geschlossen_oben=True, geschlossen_unten=True))
