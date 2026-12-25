"""Kleidung und Hilfen, die Musketier und Kanonier gemeinsam brauchen: Leibbinde, Federn, Seile, Werkzeug in der Hand."""
import os
import sys
from stoffe import *
from soldat import BUNT, _umfang
from arbeiter import strahl_punkt
from werk import raster, strahl
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kanone'))
from form import vieleck  # noqa: E402


def _winkel(R):
    """Winkel rund um den Körper: 0 = vorn, + = zu seiner Linken."""
    return np.arctan2(R[..., 0], -R[..., 1])


def leibbinde(kz, ziele, z=0.600, knoten=0.95, breite=0.052, enden=((0.165, 0.054, 0.014, 0.25), (0.120, 0.048, -0.022, -0.30)), tuch=None, name='binde', M=(0, -0.014), sp=22, weiter=()):
    """Breites Tuch um die Taille: in Falten gelegt, seitlich geknotet, zwei Enden mit Fransen. Legt <kz>_<name> und <kz>_<name>_form ab."""
    a = np.array([0, 0, 1.0])
    M = np.array([M[0], M[1], z])
    n, m, B = 320, 35, breite
    kipp = lambda w: 0.004 * np.cos(w + 0.6)  # noqa: E731
    o, L, Ri = ringband(ziele, M, a, (0, -1, 0), B, 0.0024, 0.0034, n, m, 0.35, name, 0.35, 6.0, kipp)
    P = szene.punkte(o)
    reihe = np.arange(len(P)) // n
    w = _winkel(np.tile(Ri, (len(P) // n + 1, 1))[:len(P)])
    b = np.where(reihe < m, np.linspace(1, -1, m)[np.minimum(reihe, m - 1)], np.linspace(-1, 1, m)[np.clip(reihe - m, 0, m - 1)])
    kn = np.exp(-(np.angle(np.exp(1j * (w - knoten))) / 0.34) ** 2)
    wo = b * 8.0 + 1.0 * np.sin(w * 2 + 1) + 0.8 * np.sin(w * 5 + b * 2) + 1.4 * kn * b
    h = 0.0030 * (0.5 + 0.5 * np.sin(wo)) ** 1.6 + 0.0014 * np.sin(b * 19 + 2.0 * np.sin(w * 3)) * (0.5 + 0.5 * np.sin(w * 3 + 2)) + 0.0008 * sk.rauschen(P, 30, 2, 3)
    r = (P - M) * [1, 1, 0]
    r /= np.linalg.norm(r, axis=1)[:, None]
    P = P + r * (h * (reihe >= m))[:, None]
    P[:, 2] -= b * B * 0.5 * 0.40 * kn
    szene.setze_punkte(o, P)
    q = np.linspace(0, n, sp, endpoint=False).astype(int)
    form = [raster(o, n, (m + 1, m + 11, m + 23, m + m - 2), q, name=name)]
    fernf = [raster(o, n, (m + 1, m + m - 2), q[::2], name=name)]
    i = int(np.argmin(np.abs(np.angle(np.exp(1j * (_winkel(Ri) - knoten))))))
    kp, nn = L[i] + Ri[i] * 0.010, Ri[i]
    kno = formen.ellipsoid(kp, (0.017, 0.017, 0.019)).netz('knoten', 0.0014)
    Pk = szene.punkte(kno)
    dk = Pk - kp
    sk.verschieben(kno, 0.0034 * np.sin(dk @ np.array([260.0, 60, 330]) + 2.2 * np.sin(dk @ np.array([-90.0, 110, 160]))) + 0.001 * sk.rauschen(Pk, 40, 2, 3))
    form.append(netz.verkleinern(szene.kopie(kno, 'knoten'), 44, entspannen=0))
    stoff, fransen = [o, kno], []
    t_ = np.cross(a, nn)
    t_ /= np.linalg.norm(t_)
    for e, (lang, breit, vers, dreh_) in enumerate(enden):
        nu, nv = 61, 80
        u, v = np.linspace(-1, 1, nu), np.linspace(0, 1, nv)
        G = np.zeros((nv, nu, 3))
        for j, vv in enumerate(v):
            br = breit / 2 * (0.24 + 0.76 * vv ** 0.6)
            fal = 0.0070 * np.sin(u * 5.2 + e * 1.3 + 0.8 * vv) * (0.35 + 0.65 * vv)
            G[j] = kp + np.outer(u * br + vers * vv ** 0.8 + 0.004 * np.sin(vv * 5 + e), t_) + np.outer(fal + 0.004 + 0.022 * np.sin(vv * 1.5) - 0.012 * vv + 0.006 * e, nn) + a * (-0.008 - lang * vv - 0.010 * vv * u * dreh_)[:, None]
        en = formen.ringe('ende', G, um=False)
        for zi in [*ziele, *weiter]:
            sk.anlegen(en, zi, 0.0050)
        if szene.normalen(en).mean(0) @ nn < 0:
            en.data.flip_normals()
        F_ = szene.punkte(en).reshape(nv, nu, 3)[np.ix_((0, 16, 38, 60, 79), (0, 12, 24, 36, 48, 60))] + nn * (0.004 + 0.008 * np.array([0, 0.5, 1, 1, 1]))[:, None, None]
        F_ = np.concatenate([F_, F_[-1:] + [0, 0, -0.016]], 0)
        fe = formen.ringe('ende', F_, um=False)
        if szene.normalen(fe).mean(0) @ nn < 0:
            fe.data.flip_normals()
        form.append(fe)
        fernf.append(raster(en, nu, (0, 38, 79), (0, 60), name='ende', offen=True))
        G2 = szene.punkte(en).reshape(nv, nu, 3)
        for uu in np.linspace(0, nu - 1, 46):
            p = G2[-2, int(uu)]
            q2 = formen.kurve([p, p + [0, 0, -0.008], p + [0.001 * np.sin(uu * 3), 0.001 * np.cos(uu * 2), -0.017]], 6)
            fransen.append(sk.wulst(q2, 0.0008, False, 'franse', 1, None, 5))
        fein(en, 1)
        sk.verschieben(en, sk.knitter(szene.punkte(en), 24, 0.0010, 8) + saumkante(rand_abstand(en), 0.0045, 0.0009, 0.0006))
        sk.dicke(en, 0.0014)
        stoff.append(en)
    mt = tuch or material.wolle(BUNT, 'bindentuch', schmutz=0.06, muster=0.7)
    for t in stoff:
        material.zuweisen(t, mt)
    fr = zusammen('fransen', *fransen)
    material.zuweisen(fr, material.wolle('#efe9dc', 'fransengarn', schmutz=0.05))
    sichern(f'{kz}_{name}_form', zusammen(name, *form), zusammen(name + '_fern', *fernf))
    sichern(f'{kz}_{name}', zusammen(name, *stoff), fr)


def straussenfedern(kiele, fu, saat=0, aeste=5200, lang=1.0, dick=1.0):
    """Straußenfedern aus vielen einzelnen Fiederästen. → (feines Netz, leichte Form)"""
    aus, fo = [], []
    for i, k in enumerate(kiele):
        L = formen.kurve(np.array(k) + fu, 160)
        T_ = np.gradient(L, axis=0)
        T_ /= np.linalg.norm(T_, axis=1)[:, None]
        quer = np.array([0.35, 1.0, 0.0]) if abs(T_[80, 0]) > abs(T_[80, 1]) else np.array([1.0, 0.0, 0.0])
        quer = quer - T_ * (T_ @ quer)[:, None]
        quer /= np.linalg.norm(quer, axis=1)[:, None]
        oben = np.cross(quer, T_)
        oben *= np.sign(oben[:, 2:3] + 1e-6)
        t = np.linspace(0, 1, 160)
        bl = lambda q: (0.010 + 0.014 * np.sin(np.pi * np.clip(q * 0.80 + 0.16, 0, 1)) ** 0.8) * lang  # noqa: E731
        aus.append(sk.wulst(L, np.linspace(0.0016, 0.0005, 160), False, 'kiel', 1, None, 6))
        rng = np.random.default_rng(i + saat)
        j = rng.integers(6, 158, aeste)
        seite = rng.choice([-1, 1], aeste)
        ri = quer[j] * seite[:, None] + T_[j] * 0.75 + oben[j] * rng.uniform(-0.15, 0.55, aeste)[:, None]
        h, _ = straehnen(L[j], ri, bl(t[j]) * rng.uniform(0.75, 1.1, aeste), 0.00055 * dick, zug=(0, 0.15, -1), biegung=0.85, glieder=6, ecken=3, unruhe=0.22, saat=i + saat, flach=0.5, name='fieder')
        aus.append(h)
        ks = []
        for a in (5, 26, 48, 70, 92, 112, 132, 148, 159):
            b = bl(t[a]) * (0.90 if a < 159 else 0.35) * (0.45 if a == 5 else 1)
            p = L[a] - [0, 0, 0.0035]
            ks.append([p + quer[a] * b * 1.05 - oben[a] * b * 0.34, p + quer[a] * b * 0.50 + oben[a] * b * 0.30, p - quer[a] * b * 0.50 + oben[a] * b * 0.30, p - quer[a] * b * 1.05 - oben[a] * b * 0.34, p - oben[a] * b * 0.26])
        fo.append(formen.aussen_richten(formen.ringe('feder', np.array(ks), True, True)))
    return zusammen('feder', *aus), zusammen('feder', *fo)


def in_die_hand(obs, s):
    """Werkzeug-Koordinaten (Stiel = z, Unterseite/Schneide = −y, Griffpunkt 0) in die Hand s legen. → (Drehung, Griffpunkt)"""
    a = holen('koerper')['skelett']
    b = a.data.bones['werkzeug_' + s]
    p, u = np.array(b.head_local), np.array(b.tail_local) - np.array(b.head_local)
    u /= np.linalg.norm(u)
    g = g_()
    fl = K._handflaeche(g, s)
    vorn = np.cross(u, fl)
    if vorn @ (g[f'{s}-finger-3-2'] - g[f'{s}-hand']) < 0:
        vorn = -vorn
    vorn -= u * (vorn @ u)
    vorn /= np.linalg.norm(vorn)
    R = np.stack([np.cross(-vorn, u), -vorn, u], 1)
    if np.linalg.det(R) < 0:
        R[:, 0] *= -1
    for o in obs:
        szene.setze_punkte(o, szene.punkte(o) @ R.T + p)
    return R, p


def profil_zy(umriss, halb, rund=0.004, unruhe=0.0006):
    """Holzkörper mit freiem Umriss (z, y); halb(z) = halbe Dicke quer, Kanten rund."""
    v = vieleck(umriss)
    U = np.asarray(umriss, float)
    m = max(halb(U[:, 0]).max(), 0.02)

    def f(P):
        x = np.abs(P[:, 0]) - halb(P[:, 2]) + rund
        d = v(P[:, [2, 1]]) + rund
        return np.minimum(np.maximum(x, d), 0) + np.hypot(np.maximum(x, 0), np.maximum(d, 0)) - rund + sk.rauschen(P, 40, 2, 3) * unruhe
    return formen.Form(f, [-m, U[:, 1].min() - 0.002, U[:, 0].min() - 0.002], [m, U[:, 1].max() + 0.002, U[:, 0].max() + 0.002])


def dreh_z(profil, seg=40, xy=(0, 0), name='dreh', deckel=True, flach=1.0):
    """Drehteil um die Werkzeugachse z: profil = [(z, r)…]."""
    K_ = [formen.ring((xy[0], xy[1], z), max(r, 1e-4) * flach, max(r, 1e-4), seg) for z, r in profil]
    return formen.aussen_richten(formen.ringe(name, K_, deckel, deckel))


def seil(L, r, drall=0.016, name='seil', ecken=14):
    """Gedrehte Schnur entlang einer Linie."""
    L = np.asarray(L, float)
    T = np.gradient(L, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = np.cross(T, [0.93, 0.31, 0.2])
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    B = np.cross(T, A)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    w = np.linspace(0, 2 * np.pi, ecken, endpoint=False)
    K_ = []
    for i in range(len(L)):
        q = r * (0.80 + 0.26 * np.abs(np.cos(1.5 * w - s[i] / drall * np.pi)))
        K_.append(L[i] + np.outer(np.cos(w) * q, A[i]) + np.outer(np.sin(w) * q, B[i]))
    return formen.aussen_richten(formen.ringe(name, K_, True, True))


def roehre(L, r, ecken, name='roehre', deckel=True):
    """Einfache leichte Röhre."""
    L = np.asarray(L, float)
    r = np.ones(len(L)) * r
    T = np.gradient(L, axis=0)
    K_ = [formen.ring(p, q, q, ecken, t, (0.1, 1, 0.1) if abs(t[1]) < 0.9 * np.linalg.norm(t) else (1, 0, 0.1)) for p, q, t in zip(L, r, T)]
    return formen.aussen_richten(formen.ringe(name, K_, deckel, deckel))


def rumpf(name='s_koller_roh', teil='koller'):
    """Nur der Rumpf eines Kleidungsstücks, ohne Ärmel (Ziel zum Auflegen)."""
    ko = holen(name)[teil]
    Q = szene.punkte(ko)
    return schneiden(ko, np.where(Q[:, 2] < 0.70, 0.133, 0.125) - np.abs(Q[:, 0]), 'rumpf')


def wie_ding(P, W, namen, stueck, regel):
    """Lose Kleinteile (Fläschchen, Knöpfe) starr bewegen: jedes Stück bekommt überall die Gewichte seiner Mitte."""
    Z = np.zeros_like(W)
    for i in np.unique(stueck):
        k = stueck == i
        Z[k] = regel(P[k].mean(0, keepdims=True), W[k].mean(0, keepdims=True), namen)
    return Z


def stuecke_von(o):
    """Nummer des zusammenhängenden Stücks je Punkt."""
    n = len(o.data.vertices)
    K_, nr = szene.kanten(o), np.arange(n)
    while True:
        alt = nr.copy()
        np.minimum.at(nr, K_[:, 0], nr[K_[:, 1]])
        np.minimum.at(nr, K_[:, 1], nr[K_[:, 0]])
        if (alt == nr).all():
            return nr
