"""Kopf, Haare, Bart und Hände fein ausarbeiten. Aufruf: python kopf.py arbeiter|soldat"""
import sys
from stoffe import *

ART = dict(
    arbeiter=dict(haut='#ad7d5e', haar='#6b4c33', grau=0.28, bart=0.0092, haare=0.036, alt=1.25, bart_n=17000, saat=1),
    soldat=dict(haut='#a97b5a', haar='#6d4529', grau=0.05, bart=0.0034, haare=0.075, alt=1.05, bart_n=6000, saat=5),
)


def auge(o, hin, name):
    """Augapfel mit Iris, Pupille, feuchtem Glanz."""
    P = szene.punkte(o)
    c = (P.min(0) + P.max(0)) / 2
    r = np.ptp(P, axis=0).max() / 2 * 1.0
    n1, n2 = 40, 48
    ks = []
    for t in np.linspace(0.0, np.pi * 0.72, n1):
        rr = r * (1 + 0.045 * np.exp(-(t / 0.42) ** 4))
        a = max(np.sin(t), 0.012)
        w = np.linspace(0, 2 * np.pi, n2, endpoint=False)
        ks.append(c + np.stack([rr * a * np.cos(w), np.full(n2, -rr * np.cos(t)), rr * a * np.sin(w)], 1))
    a = formen.aussen_richten(formen.ringe(name, ks, False, True))
    Q = szene.punkte(a) - c
    t = np.degrees(np.arctan2(np.hypot(Q[:, 0], Q[:, 2]), -Q[:, 1]))
    F = np.array([[0.42, 0.37, 0.32]]) * np.ones((len(Q), 1))
    F = F * (1 - 0.25 * sk.weich(t, 40, 75))[:, None]
    iris = np.array([0.050, 0.033, 0.018])[None] * (0.8 + 0.7 * sk.weich(t, 26, 14))[:, None]
    k = sk.weich(t, 34, 30)[:, None]
    F = F * (1 - k) + iris * k
    k = sk.weich(t, 13, 10.5)[:, None]
    F = F * (1 - k) + 0.004 * k
    F = F * (1 - 0.72 * sk.weich(Q[:, 2] / r, 0.02, 0.34))[:, None]          # Schatten des Oberlids
    glanz = np.linalg.norm(Q / r - np.array([0.20, -0.94, 0.20]), axis=1)   # gemalter Lichtpunkt: Augen wirken lebendig
    k = sk.weich(glanz, 0.13, 0.05)[:, None]
    F = F * (1 - k) + 0.34 * k
    szene.merkmal(a, 'tonung', F)
    m = material.schlicht('#ffffff', 0.45, 0, name + '_mat')
    material.zuweisen(a, m)
    return a


def bauen(wer):
    A = ART[wer]
    nimm_koerper(wer)
    szene.leeren()
    hin, her = K.kopfmass()
    L = holen('koerper')
    ko = L['koerper']
    ko.modifiers.clear()
    ko.vertex_groups.clear()
    ko.parent = None
    # nur Kopf, Hals, Ausschnitt / Hände mit Unterarm
    P = szene.punkte(ko)
    g = g_()
    kopf = schneiden(ko, np.where(np.abs(P[:, 0]) < 0.14, P[:, 2] - 0.735, -1), 'kopf')
    n = kopf
    szene.unterteilen(n, 3)
    P = her(szene.punkte(n))
    m = szene.kopie(n, 'masse')
    szene.setze_punkte(m, P)
    kerben = K.gesicht_fein(m, A['alt'])
    Q = szene.punkte(m)
    szene.loeschen(m)
    szene.setze_punkte(n, hin(Q))
    # Rötung: Nase, Wangen, Ohren, Hals; Ringe unter den Augen
    X = Q * [1, 1, 1]
    X[:, 0] = np.abs(X[:, 0])
    ro = 1.05 * sk.maske_kugel(X, (0, -0.103, 0.908), 0.018) + 0.90 * sk.maske_kugel(X, (0.031, -0.078, 0.911), 0.021) + 0.95 * sk.maske_kugel(X, (0.053, -0.01, 0.916), 0.026, 0.4) + 0.25 * sk.maske_kugel(X, (0, -0.09, 0.96), 0.03) + 0.35 * sk.weich(X[:, 2], 0.86, 0.83)
    lippe = sk.maske_kugel(X, (0, -0.094, 0.8872), (0.0185, 0.016, 0.0062), 0.45)
    szene.merkmal(n, 'roete', np.clip(ro + lippe * 1.2, 0, 1.3))
    ton = np.ones((len(X), 3))
    unter = sk.maske_kugel(X, (0.0185, -0.09, 0.9205), (0.013, 0.02, 0.0065), 0.3)
    hoehle = sk.maske_kugel(X, (0.0185, -0.09, 0.9335), (0.014, 0.02, 0.0085), 0.4)
    ton *= 1 - 0.15 * unter[:, None] * [0.8, 1.0, 0.9] - 0.13 * hoehle[:, None] * [0.8, 1, 1] - 0.10 * lippe[:, None] * [0.4, 1, 1]
    sanft = 1 - 0.65 * sk.maske_kugel(X, (0, -0.096, 0.944), (0.010, 0.03, 0.014), 0.5) - 0.45 * sk.maske_kugel(X, (0.019, -0.090, 0.916), (0.016, 0.03, 0.007), 0.5)      # Zornesfalte und Tränensack nur andeuten, sonst schaut er traurig
    ton *= 1 - (0.50 * sanft * np.clip(-kerben / 0.0016, 0, 1) ** 0.8)[:, None] * [0.92, 1.0, 1.0]      # Falten sind auch dunkler, nicht nur tiefer
    ton *= 1 + 0.10 * np.clip(kerben / 0.0010, 0, 1)[:, None]
    sonne = 0.5 + 0.5 * sk.rauschen(Q, 45, 3, 21)                                             # fleckige Sonnenbräune
    ton *= 1 - A['alt'] * 0.16 * (sk.weich(sonne, 0.45, 0.75) * sk.weich(Q[:, 1], -0.02, -0.06) * sk.weich(Q[:, 2], 0.885, 0.905))[:, None] * [0.7, 1.0, 1.1]
    stoppel = _bartmaske(X, wer)
    ton *= 1 - 0.42 * np.clip(stoppel, 0, 1)[:, None] * [0.9, 1, 1]
    lid = sk.maske_kugel(X, (0.0185, -0.095, 0.9300), (0.0125, 0.012, 0.0035), 0.2) * sk.weich(Q[:, 2], 0.9285, 0.9300)
    ton *= 1 - 0.30 * lid[:, None]
    # Lidkanten: oben dunkler Wimpernrand mit Schatten, unten nur ein Hauch
    from scipy.spatial import cKDTree
    for t in 'lr':
        pa = her(szene.punkte(L[f'auge_{t}']))
        ma = (pa.min(0) + pa.max(0)) / 2
        d = cKDTree(pa).query(Q)[0]
        ob_ = sk.weich(Q[:, 2], ma[2] - 0.001, ma[2] + 0.001)
        rand = sk.weich(d, 0.0026, 0.0008) * (Q[:, 1] < ma[1])
        ton *= 1 - rand[:, None] * (0.85 * ob_ + 0.38 * (1 - ob_))[:, None] * [0.92, 1, 1]
    # Sonne und Wetter: Stirn und Nase dunkler, feine rote Äderchen auf Wangen und Nase
    adern = sk.weich(sk.grate(Q, 150, 2, 4), 0.72, 0.95) * np.clip(sk.maske_kugel(X, (0.030, -0.080, 0.913), 0.018) + sk.maske_kugel(X, (0, -0.10, 0.908), 0.014), 0, 1)
    ton *= 1 - A['alt'] * (0.20 * adern[:, None] * [0.2, 1, 0.9] + 0.10 * sk.weich(Q[:, 2], 0.935, 0.965)[:, None] * [0.6, 0.9, 1])
    szene.merkmal(n, 'tonung', ton)
    ha = material.haut(A['haut'], 'haut_' + wer, schmutz=0.16 if wer == 'arbeiter' else 0.10)
    material.zuweisen(n, ha)
    augen = [auge(L[f'auge_{s}'], hin, f'augapfel_{s}') for s in 'lr']
    # --- Haare ---
    rng = np.random.default_rng(A['saat'])
    nah = szene.kopie(n, 'nah')
    HF = hautabfrage(nah)
    ZF = szene.normalen(nah)
    teile = []

    def wuchs(dichte, zahl, richtung, laenge, dicke_, name, zug=(0, 0, -1), biegung=0.5, unruhe=0.2, gl=7, wirbel=0.0, ab=0.0008, farbe=1.0, buendel=0.0, flach=0.55):
        p, nn, _ = auf_flaeche(nah, dichte, zahl, A['saat'] + len(teile))
        x = her(p)
        d = richtung(x, nn, p)
        la = laenge(x) * rng.uniform(0.7, 1.15, zahl)
        if buendel:   # Strähnen: Nachbarn laufen zusammen
            from scipy.spatial import cKDTree
            kz = p[rng.choice(zahl, max(4, zahl // 28), replace=False)]
            i = cKDTree(kz).query(p)[1]
            d = d + buendel * (kz[i] - p) / np.maximum(la[:, None], 0.004) + 0.25 * np.random.default_rng(3).normal(size=kz.shape)[i] * buendel
        o, _ = straehnen(p - nn * 0.0006, d, la, dicke_, zug, biegung, gl, 4, unruhe, A['saat'], flach, HF, ab, wirbel, name)
        e = len(o.data.vertices) // zahl
        gr = rng.uniform(size=zahl) < A['grau']
        to = rng.uniform(0.65, 1.35, zahl)[:, None] * np.where(gr[:, None], [[2.6, 2.9, 3.4]], [[1.0, 1.0, 1.0]]) * farbe
        szene.merkmal(o, 'tonung', np.repeat(to, e, 0))
        teile.append(o)
        return o
    n3 = lambda *v: np.array(v, float)  # noqa: E731
    seite = lambda x: np.sign(x[:, :1]) * n3(1, 0, 0)  # noqa: E731
    # Vollbart
    bm = np.clip(_bartmaske(X, wer), 0, 1)

    def bartricht(x, nn, p):
        ab = np.tile(n3(0, 0, -1), (len(x), 1))
        zur = np.c_[-x[:, 0] * 6, np.full(len(x), -0.25), np.zeros(len(x))] * sk.weich(x[:, 2], 0.895, 0.865)[:, None]
        return nn * 0.50 + ab * 0.95 + zur
    if wer == 'arbeiter':
        bl = lambda x: A['bart'] * (0.35 + 0.75 * sk.weich(x[:, 2], 0.915, 0.875) + 0.55 * sk.maske_kugel(x, (0, -0.09, 0.862), (0.022, 0.03, 0.022)))  # noqa: E731
    else:   # kurzer Kinnbart, sonst Stoppeln
        bl = lambda x: A['bart'] * np.full(len(x), 0.75)  # noqa: E731
    wuchs(bm, A['bart_n'], bartricht, bl, 0.00044 if wer == 'arbeiter' else 0.00034, 'bart', biegung=0.55, unruhe=0.32, wirbel=0.10, buendel=0.40)
    # Schnurrbart: zwei geschwungene, spitz zulaufende Strähnenbündel; Haare liegen längs und setzen weich auf der Haut an
    HK = hautabfrage(nah)

    def legen(C, dick, name, farbe=1.0, flach=0.6):
        """C: Haar-Linien in Kopf-Maßen (n × Glieder × 4, letzte Spalte = Höhe über der Haut)."""
        n_, gl, _ = C.shape
        W = hin(C[..., :3].reshape(-1, 3))
        o_, nn, ab = HK(W)
        soll = C[..., 3].ravel()
        W = W + nn * np.clip(soll - ab, 0, None)[:, None]
        W = W.reshape(n_, gl, 3)
        for _ in range(3):
            W[:, 1:-1] = 0.5 * W[:, 1:-1] + 0.25 * (W[:, :-2] + W[:, 2:])
        o = roehren(W, np.full(n_, dick), rng, 4, flach, name)
        gr = rng.uniform(size=n_) < A['grau']
        to = rng.uniform(0.65, 1.35, n_)[:, None] * np.where(gr[:, None], [[2.6, 2.9, 3.4]], [[1.0, 1.0, 1.0]]) * farbe
        szene.merkmal(o, 'tonung', np.repeat(to, len(o.data.vertices) // n_, 0))
        teile.append(o)
    if wer == 'arbeiter':
        weg_ = [(0.0010, -0.1040, 0.8975), (0.0080, -0.1040, 0.8965), (0.0155, -0.0980, 0.8925), (0.0210, -0.0920, 0.8850), (0.0235, -0.0880, 0.8760)]
        breit, hoch, zahl = (0.0046, 0.0052, 0.0044, 0.0032, 0.0020), (0.0022, 0.0040, 0.0036, 0.0028, 0.0020), 1500
    else:
        weg_ = [(0.0008, -0.1040, 0.8975), (0.0080, -0.1040, 0.8962), (0.0165, -0.0985, 0.8918), (0.0245, -0.0915, 0.8900), (0.0310, -0.0880, 0.8942), (0.0335, -0.0870, 0.8990)]
        breit, hoch, zahl = (0.0040, 0.0046, 0.0036, 0.0020, 0.0010, 0.0004), (0.0020, 0.0038, 0.0038, 0.0030, 0.0022, 0.0020), 1300
    G_ = formen.kurve(np.array(weg_), 60)
    tt = np.linspace(0, 1, 60)
    st = np.linspace(0, 1, len(breit))
    for seit in (1, -1):
        a_ = rng.uniform(0, 0.72, zahl) ** 1.15
        b_ = np.minimum(1.0, a_ + rng.uniform(0.26, 0.46, zahl))
        v_ = np.clip(rng.normal(0, 0.5, zahl), -1, 1)
        u_ = rng.uniform(0.10, 1.0, zahl)
        q_ = a_[:, None] + (b_ - a_)[:, None] * np.linspace(0, 1, 9)
        m_ = np.stack([np.interp(q_, tt, G_[:, i]) for i in range(3)], -1)
        T_ = np.stack([np.interp(q_, tt, np.gradient(G_[:, i])) for i in range(3)], -1)
        T_ /= np.linalg.norm(T_, axis=2)[..., None]
        qu = np.cross(T_, [0.25, -1.0, 0.0])
        qu /= np.linalg.norm(qu, axis=2)[..., None]
        fahr = np.linspace(0, 1, 9)[None]
        w_ = np.interp(q_, st, breit)
        m_ = m_ + qu * (v_[:, None] * w_ * (1 + 0.25 * fahr * rng.normal(size=(zahl, 1))))[..., None]
        ho = np.interp(q_, st, hoch) * u_[:, None] * np.sqrt(np.clip(1 - (v_[:, None] * 0.9) ** 2, 0, 1)) * np.minimum(1, 0.15 + fahr * 3.0)
        m_ = m_ + (0.0008 * rng.normal(size=(zahl, 1, 3)) * fahr[..., None])
        m_[..., 0] *= seit
        legen(np.concatenate([m_, ho[..., None]], -1), 0.00046, 'schnurrbart', 1.6)
    if wer == 'soldat':       # schmaler Kinnbart, läuft weich in eine Spitze zusammen
        zahl = 1500
        km = sk.maske_kugel(X, (0, -0.094, 0.8715), (0.0115, 0.030, 0.0125), 0.35) * (Q[:, 1] < -0.06)
        p_ = her(auf_flaeche(nah, km, zahl, 77)[0])
        sp = np.array([0.0, -0.1045, 0.8480]) + rng.normal(size=(zahl, 3)) * [0.0016, 0.0012, 0.0030]
        f_ = np.linspace(0, 1, 8)[None, :, None] * rng.uniform(0.55, 1.0, (zahl, 1, 1))
        mi = (p_ + sp) / 2 + [0, -0.0050, 0.0010]
        C = p_[:, None] * (1 - f_) ** 2 + 2 * mi[:, None] * f_ * (1 - f_) + sp[:, None] * f_ ** 2
        legen(np.concatenate([C, np.full((*C.shape[:2], 1), 0.0006)], -1), 0.00046, 'kinnbart', 1.1)
    # Augenbrauen
    br = sk.maske_kugel(X - np.c_[0 * X[:, :2], 0.17 * (X[:, 0] - 0.018)], (0.0195, -0.095, 0.9415), (0.0155, 0.016, 0.0030), 0.30)      # innen tiefer als außen: entschlossener Blick
    wuchs(br, 520, lambda x, nn, p: nn * 0.35 + seite(x) * 1.0 + n3(0, 0, 0.25) * sk.weich(np.abs(x[:, :1]), 0.018, 0.008) - n3(0, 0, 0.3) * sk.weich(np.abs(x[:, :1]), 0.018, 0.026), lambda x: np.full(len(x), 0.0070), 0.00034, 'brauen', biegung=0.2, unruhe=0.25, gl=5, farbe=1.5)
    # Kopfhaar: vom Wirbel nach unten, unter dem Hut heraus in den Nacken
    hm = _haarmaske(Q)

    def fall(x, nn, p):
        wv = n3(0, 0.02, 1.0) - x
        ab = np.tile(n3(0, 0.12, -1), (len(x), 1)) + np.c_[np.zeros(len(x)), 0.55 * sk.weich(x[:, 1], -0.03, 0.0), np.zeros(len(x))]
        return nn * 0.35 + ab
    wuchs(hm, 5200, fall, lambda x: A['haare'] * (0.55 + 0.55 * sk.weich(x[:, 1], -0.03, 0.03)) * (0.75 + 0.35 * sk.weich(x[:, 2], 0.93, 0.90)), 0.00085, 'kopfhaar', biegung=0.45, unruhe=0.30, wirbel=0.16 if wer == 'arbeiter' else 0.24, gl=9, ab=0.0014, buendel=0.7)
    hf = material.haar(A['haar'], 'haar_' + wer)
    for t in teile:
        material.zuweisen(t, hf)
    szene.loeschen(nah)
    brauen = next(t for t in teile if t.name.startswith('brauen'))
    haare = zusammen('haare', *[t for t in teile if t is not brauen])
    if wer == 'soldat':       # Haare liegen platt unter dem Helm (dieselbe Lage wie in soldat.helm)
        hin, _ = K.kopfmass()
        R, c = formen.drehung('x', -4), hin([0, -0.022, 0.9585])
        P = (szene.punkte(haare) - c) @ R / K.KOPF
        stirn = (P[:, 1] < -0.030) & (np.abs(P[:, 0]) < 0.050)
        o_ = (P[:, 2] > -0.010) | (stirn & (P[:, 2] > -0.040))
        r = np.hypot(P[:, 0] / 0.0600, P[:, 1] / 0.0725)
        grenze = 0.90 * np.sqrt(np.clip(1 - (np.clip(P[:, 2], 0, 0.078) / 0.080) ** 2, 0.01, 1))
        grenze = grenze * np.where(P[:, 1] < -0.030, 0.72, 1.0)       # Stirnhaare ganz unter die Haube
        f = np.where(o_, np.minimum(1, grenze / np.maximum(r, 1e-6)), 1)
        P[:, :2] *= f[:, None]
        P[:, 2] = np.minimum(P[:, 2], 0.074)
        szene.setze_punkte(haare, P * K.KOPF @ R.T + c)
    else:                     # Haare liegen platt unter dem Hut, nichts sticht durch den Filz (dieselbe Lage wie in arbeiter.hut)
        R, c = formen.drehung('x', -8) @ formen.drehung('y', 4), hin([0, -0.026, 0.9605])
        P = (szene.punkte(haare) - c) @ R / K.KOPF
        r = np.hypot(P[:, 0] / 0.0575, P[:, 1] / 0.0700)
        grenze = np.interp(P[:, 2], [-0.030, -0.006, 0.013, 0.036, 0.054], [1.30, 0.94, 0.88, 0.80, 0.68])
        P[:, :2] *= np.where(P[:, 2] > -0.030, np.minimum(1, grenze / np.maximum(r, 1e-6)), 1)[:, None]
        P[:, 2] = np.minimum(P[:, 2], 0.050)
        szene.setze_punkte(haare, P * K.KOPF @ R.T + c)
    # Unter dem Hut- oder Helmrand liegt das Haar im Schatten
    a_ = haare.data.attributes['tonung']
    f = np.zeros(len(haare.data.vertices) * (4 if 'COLOR' in a_.data_type else 3), np.float32)
    feld = 'color' if 'COLOR' in a_.data_type else 'vector'
    a_.data.foreach_get(feld, f)
    f = f.reshape(len(haare.data.vertices), -1)
    f[:, :3] *= 1 - 0.62 * sk.weich(her(szene.punkte(haare))[:, 2], 0.922, 0.946)[:, None]
    a_.data.foreach_set(feld, f.ravel())
    ausg = [n, haare, brauen, *augen]
    if wer == 'arbeiter':
        ausg += haende(ko, ha, g)
    sichern({'arbeiter': 'a', 'soldat': 's'}[wer] + '_kopf', *ausg)


def _bartmaske(X, wer):
    """Bartfläche in Grundkörper-Koordinaten (|x|): Wangen unten, Kinn, Kiefer bis zum Ohr, nicht der Mund."""
    x, y, z = X.T
    oben = np.interp(-y, [0.012, 0.030, 0.055, 0.075, 0.090], [0.928, 0.912, 0.899, 0.892, 0.889])
    a = sk.weich(z, oben + 0.004, oben - 0.004) * sk.weich(y, -0.006, -0.014)
    a *= sk.weich(z, 0.848, 0.858) * sk.weich(y - (z - 0.86) * 0.0, -0.022 - 0.0, -0.034 - 0.0) + sk.weich(z, 0.866, 0.874) * (y >= -0.034)
    mund = sk.maske_kugel(X, (0, -0.094, 0.8875), (0.0205, 0.03, 0.0075), 0.6)
    a = np.clip(a, 0, 1) * (1 - mund) * (np.hypot(x * 0.9, y + 0.02) > 0.02)
    a *= 1 - 0.8 * sk.maske_kugel(X, (0.0125, -0.09, 0.8775), (0.005, 0.02, 0.004))
    # unter dem Kinn nur ein Streifen, nicht am Hals
    a *= sk.weich(z + np.clip(-y - 0.03, 0, 0.05) * 0.0, 0.853, 0.862)
    return a


def _haarmaske(Q):
    x, y, z = np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]
    linie = np.interp(y, [-0.085, -0.055, -0.040, -0.022, 0.004, 0.02, 0.03], [0.972, 0.962, 0.945, 0.925, 0.895, 0.876, 0.872])
    a = sk.weich(z, linie - 0.003, linie + 0.003)
    ohr = sk.maske_kugel(np.c_[x, y, z], (0.052, -0.011, 0.916), (0.016, 0.018, 0.024), 0.7)
    return a * (1 - ohr) * sk.weich(z, 1.0, 0.965)


def haende(ko, ha, g):
    """Unterarme und Hände: Adern, Knöchel, Sehnen, Nägel, Schwielen."""
    aus = []
    for s, x in (('l', 1), ('r', -1)):
        P = szene.punkte(ko)
        t, _ = armlage(P, g, s)
        o = schneiden(ko, np.where(P[:, 0] * x > 0.1, t - 0.80, -1), f'hand_{s}')
        szene.unterteilen(o, 2)
        sk.glaetten(o, 6, 0.5)
        P, N = szene.punkte(o), szene.normalen(o)
        fl = K._handflaeche(g, s)
        rueck = sk.weich(-(N @ fl), 0.1, 0.6)
        h = 0.0004 * sk.rauschen(P, 90, 3, 1)
        t, _ = armlage(P, g, s)
        # Adern auf Unterarm und Handrücken
        q = g[f'{s}-hand'] - fl * 0.008
        for i, (von, bis, v) in enumerate((('2-1', '3-1', 0.3), ('3-1', '4-1', 0.5), ('4-1', '5-1', 0.6))):
            a = (g[f'{s}-finger-{von}'] + g[f'{s}-finger-{bis}']) / 2 - fl * 0.012
            b = q + (g[f'{s}-elbow'] - q) * 0.12 + (g[f'{s}-finger-5-1'] - g[f'{s}-finger-2-1']) * (v - 0.45) * 0.4
            c = q + (g[f'{s}-elbow'] - q) * 0.55 + (g[f'{s}-finger-5-1'] - g[f'{s}-finger-2-1']) * (v - 0.5) * 0.9 - fl * 0.004
            L, _ = linie_auf(o, [a, (a + b) / 2 + 0.004 * np.random.default_rng(i + 3).normal(size=3), b, c], 40)
            d, _ = sk.linie_abstand(P + 0.0016 * np.stack([sk.rauschen(P, 45, 2, j) for j in (1, 2, 3)], 1), L)
            h += rueck * 0.0015 * np.exp(-(d / 0.0018) ** 2)
        # Sehnen und Muskelstränge am Unterarm
        ha_, el = g[f'{s}-hand'], g[f'{s}-elbow']
        qr = g[f'{s}-finger-5-1'] - g[f'{s}-finger-2-1']
        for v, st_, seite_ in ((-0.35, 0.0016, 1), (0.05, 0.0013, 1), (0.40, 0.0015, 1), (-0.10, 0.0020, -1), (0.16, 0.0016, -1)):
            a = ha_ + qr * v * 0.5 - fl * 0.010 * seite_
            b = ha_ + (el - ha_) * 0.45 + qr * v * 1.0 - fl * 0.02 * seite_
            c = ha_ + (el - ha_) * 0.95 + qr * v * 1.3 - fl * 0.03 * seite_
            L, _ = linie_auf(o, [a, b, c], 30)
            d, lg_ = sk.linie_abstand(P, L)
            h += st_ * np.exp(-(d / 0.0045) ** 2) * sk.weich(t, 1.02, 1.25) * sk.weich(t, 2.02, 1.9) - 0.5 * st_ * np.exp(-((d - 0.008) / 0.004) ** 2) * sk.weich(t, 1.02, 1.25) * sk.weich(t, 2.02, 1.9)
        # Knöchel und Gelenkfalten
        ro = np.zeros(len(P))
        for f in range(2, 6):
            k1 = g[f'{s}-finger-{f}-1']
            d = np.linalg.norm(P - (k1 - fl * 0.009), axis=1)
            h += rueck * 0.0020 * np.exp(-(d / 0.0055) ** 2)
            ro += 0.6 * np.exp(-(d / 0.008) ** 2)
            for j in (2, 3):
                kj = g[f'{s}-finger-{f}-{j}']
                u = g[f'{s}-finger-{f}-{j + 1}'] - g[f'{s}-finger-{f}-{j - 1}']
                u /= np.linalg.norm(u)
                dd = np.linalg.norm(P - kj, axis=1)
                l = (P - kj) @ u
                h += (dd < 0.012) * (rueck * (0.0008 * np.exp(-(l / 0.0035) ** 2) - 0.0003 * (np.exp(-((l - 0.0015) / 0.0005) ** 2) + np.exp(-((l + 0.0015) / 0.0005) ** 2))) - (1 - rueck) * 0.0003 * np.exp(-(l / 0.0007) ** 2))
                ro += 0.4 * np.exp(-(dd / 0.006) ** 2)
        ro += 0.35 * (1 - rueck) * sk.weich(t, 1.95, 2.05)
        # Nägel
        nagel = np.zeros(len(P))
        for f in range(1, 6):
            e, v = g[f'{s}-finger-{f}-4'], g[f'{s}-finger-{f}-3']
            u = (e - v) / np.linalg.norm(e - v)
            oben_ = None
            if f > 1:    # Nagelseite: Handrücken-Richtung mit dem Finger mitgebogen
                qu_ = g[f'{s}-finger-5-1'] - g[f'{s}-finger-2-1']
                u1 = g[f'{s}-finger-{f}-2'] - g[f'{s}-finger-{f}-1']
                oben_ = np.cross(u, qu_) * np.sign(np.cross(u1, qu_) @ -fl)
                oben_ /= np.linalg.norm(oben_)
            if f == 1:
                oben_ = np.cross(u, g[f'{s}-finger-5-1'] - g[f'{s}-finger-2-1'])
                oben_ /= np.linalg.norm(oben_)
                if oben_ @ (g[f'{s}-finger-2-1'] - e) > 0:
                    oben_ = -oben_
            oben_ = oben_ - u * (oben_ @ u)
            oben_ /= np.linalg.norm(oben_)
            quer = np.cross(u, oben_)
            q_ = P - (e - u * 0.001)
            m = (np.linalg.norm(q_, axis=1) < 0.014) & (N @ oben_ > 0.25)
            r = np.maximum(np.abs(q_ @ quer) / 0.0046, np.abs(q_ @ u) / 0.0056)
            nagel = np.maximum(nagel, m * sk.weich(r, 1.0, 0.92))
            h += m * (0.0005 * sk.weich(r, 1.0, 0.9) - 0.0009 * np.exp(-((r - 1.05) / 0.10) ** 2))
        sk.verschieben(o, h)
        szene.merkmal(o, 'roete', np.clip(ro, 0, 1))
        szene.merkmal(o, 'tonung', 1 - nagel[:, None] * [-0.10, -0.22, -0.30])
        szene.merkmal(o, 'fleck', 0.55 * sk.weich(t, 1.75, 2.2) * (0.5 + 0.6 * sk.rauschen(P, 60, 2, 4)).clip(0, 1))
        material.zuweisen(o, ha)
        aus.append(o)
        # helle Härchen auf dem Unterarm
        rng = np.random.default_rng(9)
        p, nn, _ = auf_flaeche(o, np.clip(sk.weich(-(N @ fl), -0.2, 0.5) * sk.weich(t, 1.92, 1.75) * sk.weich(t, 0.95, 1.05), 0, 1), 900, 3)
        u = (ha_ - el) / np.linalg.norm(ha_ - el)
        hr, _ = straehnen(p, nn * 0.35 + u + 0.4 * np.cross(u, nn), 0.0065 * rng.uniform(0.6, 1.2, len(p)), 0.00026, u, 0.3, 5, 3, 0.35, 4, name=f'armhaar_{s}')
        szene.merkmal(hr, 'tonung', np.tile([[1.5, 1.5, 1.5]], (len(hr.data.vertices), 1)))
        material.zuweisen(hr, material.haar('#7a5a3c', f'armhaar_{s}_mat'))
        aus.append(hr)
    return aus


if __name__ == '__main__':
    for w in sys.argv[1:]:
        bauen(w)
