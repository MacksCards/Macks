"""Köpfe der Alltagsleute (Karrenzieher, Jäger, Fischer): eigenes Gesicht auf dem Körper des Holzfällers, Haut, Bart, Haare.
Der umgeformte Körper liegt als koerper_<kürzel> im Zwischenlager; Skelett, Hände und Kleiderpuppe bleiben die gleichen."""
import os
import shutil
from stoffe import *
import werk
from kopf import auge, _bartmaske, _haarmaske

# haut, haar: Grundfarben; grau: Anteil weißer Haare; alt: Tiefe der Falten; bart: Länge; bart_n: Zahl der Haare;
# schnurr: None | 'voll' | 'schmal'; haare: Länge im Nacken; roete: Wind und Wetter; auge: Farbe der Iris
ART = dict(
    k=dict(haut='#b58763', haar='#8b6a43', grau=0.0, alt=0.26, bart=0.0013, bart_n=6500, schnurr=None, haare=0.040, roete=0.55, iris=(0.060, 0.075, 0.080), saat=11),
    j=dict(haut='#a67856', haar='#3b2a1f', grau=0.10, alt=1.05, bart=0.0058, bart_n=15000, schnurr='schmal', haare=0.046, roete=0.8, iris=(0.040, 0.055, 0.028), saat=23),
    f=dict(haut='#a9704f', haar='#9a9186', grau=0.55, alt=1.75, bart=0.0150, bart_n=19000, schnurr='voll', haare=0.040, roete=1.25, iris=(0.055, 0.085, 0.110), saat=37))


def form_k(z):
    """Junger Knecht: schmaler Kiefer, stumpfe Nase, volle Unterlippe, abstehende Ohren."""
    z((0.036, -0.040, 0.874), (0.026, 0.036, 0.024), (-0.0034, 0.0, 0.0030))          # Kieferwinkel weicher und höher
    z((0.0235, -0.074, 0.8610), (0.017, 0.024, 0.016), (-0.0040, 0.0036, 0.0030))     # Kinnecken weg: rundes Kinn
    z((0.0, -0.094, 0.8700), (0.013, 0.014, 0.0100), (0, -0.0022, 0.0))              # kleine Kinnkuppe
    z((0.0, -0.084, 0.8540), (0.020, 0.020, 0.0100), (0, 0.0030, 0.0022))            # darunter läuft es rund zum Hals
    z((0.0, -0.0965, 0.8780), (0.014, 0.010, 0.0050), (0, 0.0018, 0))                # Mulde unter der Lippe
    z((0.0, -0.100, 0.9245), (0.0085, 0.014, 0.012), (0, 0.0042, 0))                # kein Höcker
    z((0.0, -0.110, 0.9080), (0.013, 0.020, 0.012), (0, 0.0022, 0.0030))             # Spitze kürzer, leicht aufwärts
    z((0.0090, -0.095, 0.9065), (0.0085, 0.013, 0.0085), (0.0012, 0.0, 0.0004))
    z((0.018, -0.095, 0.9430), (0.024, 0.020, 0.0125), (0, 0.0030, 0.0022))          # Brauenwulst flacher und höher
    z((0.0, -0.095, 0.8840), (0.016, 0.014, 0.0050), (0, -0.0030, -0.0004))          # Unterlippe
    z((0.0, -0.096, 0.8920), (0.016, 0.012, 0.0040), (0, -0.0014, 0.0004))
    z((0.0, -0.090, 0.8640), (0.024, 0.024, 0.016), (0, 0.0018, 0.0016))
    z((0.036, -0.064, 0.9000), (0.018, 0.028, 0.018), (0.0016, -0.0016, 0))           # rundere Wange
    z((0.056, -0.004, 0.918), (0.012, 0.020, 0.024), (0.0058, -0.0010, 0.0006))
    z((0.019, -0.095, 0.9345), (0.013, 0.010, 0.0045), (0, 0.0002, 0.0012))


def form_j(z):
    """Jäger: hageres, langes Gesicht, scharfe Hakennase, hohe Wangenknochen, spitzes Kinn."""
    z((0.034, -0.048, 0.878), (0.026, 0.036, 0.024), (-0.0042, 0.0, 0.0))
    z((0.0, -0.092, 0.8640), (0.018, 0.024, 0.018), (0, -0.0050, -0.0035))
    z((0.014, -0.088, 0.866), 0.013, (-0.0030, 0.0008, 0))
    z((0.0, -0.102, 0.9235), (0.0070, 0.014, 0.012), (0, -0.0044, 0.0008))            # Höcker
    z((0.0, -0.112, 0.9070), (0.0100, 0.020, 0.011), (0, -0.0010, -0.0036))           # Spitze zieht nach unten
    z((0.0095, -0.095, 0.9065), (0.0085, 0.013, 0.0085), (-0.0024, 0, 0.0010))
    z((0.0060, -0.098, 0.917), (0.007, 0.012, 0.014), (-0.0016, 0, 0))
    z((0.035, -0.072, 0.9165), (0.016, 0.022, 0.010), (0.0022, -0.0020, 0.0012))
    z((0.035, -0.064, 0.8980), (0.018, 0.028, 0.018), (-0.0042, 0.0026, 0))           # hohle Wange
    z((0.019, -0.095, 0.9430), (0.022, 0.020, 0.0110), (0, -0.0014, -0.0014))
    z((0.0195, -0.0935, 0.9238), (0.012, 0.010, 0.0034), (0, 0.0, 0.0008))


def form_f(z):
    """Alter Fischer: breites, wettergegerbtes Gesicht, dicke Knollennase, schwere Lider, Hängebacken."""
    z((0.036, -0.045, 0.880), (0.028, 0.036, 0.026), (0.0040, 0.0, -0.0014))
    z((0.0, -0.108, 0.9075), (0.014, 0.020, 0.012), (0, -0.0030, -0.0016))
    z((0.0060, -0.106, 0.9075), (0.010, 0.015, 0.0095), (0.0042, -0.0010, 0))          # knollig
    z((0.0095, -0.094, 0.9060), (0.0085, 0.013, 0.0085), (0.0026, -0.0006, 0))
    z((0.0, -0.100, 0.9245), (0.010, 0.014, 0.012), (0, 0.0018, 0))
    z((0.034, -0.068, 0.9060), (0.018, 0.024, 0.016), (0.0024, -0.0034, -0.0024))      # Wangen sacken
    z((0.022, -0.096, 0.9430), (0.022, 0.020, 0.0110), (0.0006, -0.0018, -0.0022))     # Brauen hängen
    z((0.0260, -0.090, 0.9345), (0.012, 0.012, 0.0055), (0, -0.0012, -0.0024))         # Oberlid außen schwer
    z((0.019, -0.093, 0.9175), (0.012, 0.010, 0.0060), (0, -0.0022, -0.0010))          # Tränensäcke
    z((0.054, -0.006, 0.912), (0.012, 0.022, 0.026), (0.0018, 0, -0.0026))


FORMEN = dict(k=form_k, j=form_j, f=form_f)


def flaum(X, Q):
    """Bartschatten eines jungen Mannes: am Kinn und über der Lippe am dichtesten, auf Wange, Kiefer und Hals läuft er ganz weich aus."""
    x, y, z = X.T
    un = 0.5 + 0.5 * sk.rauschen(Q, 60, 3, 4)
    kinn = 1.10 * sk.maske_kugel(X, (0, -0.090, 0.866), (0.036, 0.046, 0.026))
    ober = 0.70 * sk.maske_kugel(X, (0.0105, -0.099, 0.8965), (0.017, 0.022, 0.0100))
    kiefer = 0.62 * sk.maske_kugel(X, (0.036, -0.050, 0.872), (0.026, 0.050, 0.030))
    a = np.maximum.reduce([kinn, ober, kiefer]) * (0.70 + 0.50 * un)
    mund = sk.maske_kugel(X, (0, -0.094, 0.8875), (0.0205, 0.03, 0.0075), 0.6)
    return np.clip(a, 0, 1) * (1 - mund) * sk.weich(z, 0.838, 0.858)


def _ton(ob):
    """Tönung je Punkt lesen (gespeichert ist sie umgekehrt, siehe szene.merkmal)."""
    F = np.zeros(len(ob.data.vertices) * 4, np.float32)
    ob.data.attributes['tonung'].data.foreach_get('color', F)
    return 1 - F.reshape(-1, 4)[:, :3]


def koerper(kz):
    """Körper mit eigenem Gesicht als koerper_<kz> ablegen (Skelett, Kleiderpuppe, Gelenke unverändert)."""
    szene.leeren()
    werk.KOERPER[0] = 'koerper'
    hin, her = K.kopfmass()
    L = holen('koerper')
    o = L['koerper']
    P = szene.punkte(o)
    kopf = P[:, 2] > 0.83
    t = szene.kopie(o, 'kopfmasse')
    t.modifiers.clear()
    szene.setze_punkte(t, her(P))
    FORMEN[kz](lambda m, r, v, kern=0.0: sk.ziehen(t, m, r, v, kern, spiegeln=abs(m[0]) > 1e-6))
    P[kopf] = hin(szene.punkte(t))[kopf]
    szene.loeschen(t)
    szene.setze_punkte(o, P)
    sichern(f'koerper_{kz}', *L.values())
    shutil.copy(os.path.join(LAGER, 'koerper.npz'), os.path.join(LAGER, f'koerper_{kz}.npz'))


def bauen(kz, unterm_hut):
    """unterm_hut: (Drehung R, Punkt c, Funktion (Höhe, y) → größter Radius-Anteil) – dort liegen die Haare platt."""
    A = ART[kz]
    werk.KOERPER[0] = f'koerper_{kz}'
    szene.leeren()
    hin, her = K.kopfmass()
    L = holen('koerper')
    ko = L['koerper']
    ko.modifiers.clear()
    ko.vertex_groups.clear()
    ko.parent = None
    P = szene.punkte(ko)
    n = schneiden(ko, np.where(np.abs(P[:, 0]) < 0.14, P[:, 2] - 0.735, -1), 'kopf')
    szene.unterteilen(n, 3)
    m = szene.kopie(n, 'masse')
    szene.setze_punkte(m, her(szene.punkte(n)))
    kerben = K.gesicht_fein(m, A['alt'])
    Q = szene.punkte(m)
    szene.loeschen(m)
    szene.setze_punkte(n, hin(Q))
    X = Q.copy()
    X[:, 0] = np.abs(X[:, 0])
    ku = lambda *a: sk.maske_kugel(X, *a)  # noqa: E731
    ro = A['roete'] * (1.05 * ku((0, -0.106, 0.908), 0.018) + 0.90 * ku((0.031, -0.078, 0.911), 0.021) + 0.95 * ku((0.056, -0.01, 0.916), 0.026, 0.4) + 0.25 * ku((0, -0.09, 0.96), 0.03)) + 0.35 * sk.weich(X[:, 2], 0.86, 0.83)
    lippe = ku((0, -0.094, 0.8872), (0.0185, 0.016, 0.0062), 0.45)
    szene.merkmal(n, 'roete', np.clip(ro + lippe * 1.2, 0, 1.3))
    ton = np.ones((len(X), 3))
    ton *= 1 - 0.13 * ku((0.0185, -0.09, 0.9205), (0.013, 0.02, 0.0065), 0.3)[:, None] * [0.8, 1.0, 0.9] - 0.13 * ku((0.0185, -0.09, 0.9335), (0.014, 0.02, 0.0085), 0.4)[:, None] * [0.8, 1, 1] - 0.10 * lippe[:, None] * [0.4, 1, 1]
    sanft = 1 - 0.65 * ku((0, -0.096, 0.944), (0.010, 0.03, 0.014), 0.5) - 0.45 * ku((0.019, -0.090, 0.916), (0.016, 0.03, 0.007), 0.5)
    ton *= 1 - (0.50 * sanft * np.clip(-kerben / 0.0016, 0, 1) ** 0.8)[:, None] * [0.92, 1.0, 1.0]
    ton *= 1 + 0.10 * np.clip(kerben / 0.0010, 0, 1)[:, None]
    sonne = 0.5 + 0.5 * sk.rauschen(Q, 45, 3, 21 + A['saat'])
    ton *= 1 - A['alt'] * 0.14 * (sk.weich(sonne, 0.45, 0.75) * sk.weich(Q[:, 1], -0.02, -0.06) * sk.weich(Q[:, 2], 0.885, 0.905))[:, None] * [0.7, 1.0, 1.1]
    if kz == 'k':       # Sommersprossen über Nase und Wangen
        sp = sk.weich(sk.rauschen(Q, 560, 1, 5), 0.32, 0.50) * np.clip(ku((0.024, -0.086, 0.913), (0.024, 0.03, 0.013)) + ku((0, -0.105, 0.914), (0.012, 0.02, 0.012)), 0, 1)
        ton *= 1 - 0.22 * sp[:, None] * [0.7, 1.0, 1.15]
    stoppel = flaum(X, Q) if kz == 'k' else np.clip(_bartmaske(X, 'x'), 0, 1)
    if kz == 'j':                                         # Oberkante auf der Wange weich auslaufen lassen
        stoppel = np.clip(sk.werte_glaetten(n, stoppel, 60), 0, 1)
    ton *= 1 - (0.42 if kz == 'f' else 0.34 if kz == 'j' else 0.20) * stoppel[:, None] * [0.9, 1, 1]
    from scipy.spatial import cKDTree
    for t in 'lr':
        pa = her(szene.punkte(L[f'auge_{t}']))
        ma = (pa.min(0) + pa.max(0)) / 2
        d = cKDTree(pa).query(Q)[0]
        ob_ = sk.weich(Q[:, 2], ma[2] - 0.001, ma[2] + 0.001)
        rand = sk.weich(d, 0.0026, 0.0008) * (Q[:, 1] < ma[1])
        ton *= 1 - rand[:, None] * (0.85 * ob_ + 0.38 * (1 - ob_))[:, None] * [0.92, 1, 1]
    adern = sk.weich(sk.grate(Q, 150, 2, 4), 0.72, 0.95) * np.clip(ku((0.030, -0.080, 0.913), 0.018) + ku((0, -0.10, 0.908), 0.014), 0, 1)
    ton *= 1 - A['alt'] * (0.20 * adern[:, None] * [0.2, 1, 0.9] + 0.08 * sk.weich(Q[:, 2], 0.935, 0.965)[:, None] * [0.6, 0.9, 1])
    szene.merkmal(n, 'tonung', ton)
    material.zuweisen(n, material.haut(A['haut'], 'haut_' + kz, schmutz=0.13))
    augen = []
    for s in 'lr':
        a = auge(L[f'auge_{s}'], hin, f'augapfel_{s}')
        F = _ton(a)                                   # eigene Augenfarbe: der braune Ring bekommt die Farbe aus ART
        br = np.clip((F[:, 0] / np.maximum(F[:, 2], 1e-5) - 1.6) / 0.6, 0, 1) * (F[:, 0] < 0.10)
        szene.merkmal(a, 'tonung', F * (1 - br[:, None]) + br[:, None] * (F.max(1) / 0.050)[:, None] * np.array(A['iris']))
        augen.append(a)
    # --- Haare ---
    rng = np.random.default_rng(A['saat'])
    nah = szene.kopie(n, 'nah')
    HF = hautabfrage(nah)
    teile = []

    def toenen(o, zahl, farbe):
        gr = rng.uniform(size=zahl) < A['grau']
        hell = [[2.1, 2.2, 2.35]] if kz == 'f' else [[2.6, 2.9, 3.4]]
        to = rng.uniform(0.65, 1.35, zahl)[:, None] * np.where(gr[:, None], hell, [[1.0, 1.0, 1.0]]) * farbe
        szene.merkmal(o, 'tonung', np.repeat(to, len(o.data.vertices) // zahl, 0))
        teile.append(o)

    def wuchs(dichte, zahl, richtung, laenge, dick, name, biegung=0.5, unruhe=0.2, gl=7, wirbel=0.0, ab=0.0008, farbe=1.0, buendel=0.0):
        p, nn, _ = auf_flaeche(nah, dichte, zahl, A['saat'] + len(teile))
        x = her(p)
        d, la = richtung(x, nn), laenge(x) * rng.uniform(0.7, 1.15, zahl)
        if buendel:
            kz_ = p[rng.choice(zahl, max(4, zahl // 28), replace=False)]
            i = cKDTree(kz_).query(p)[1]
            d = d + buendel * (kz_[i] - p) / np.maximum(la[:, None], 0.004) + 0.25 * np.random.default_rng(3).normal(size=kz_.shape)[i] * buendel
        o, _ = straehnen(p - nn * 0.0006, d, la, dick, (0, 0, -1), biegung, gl, 4, unruhe, A['saat'], 0.55, HF, ab, wirbel, name)
        toenen(o, zahl, farbe)
    lang = A['bart'] > 0.004

    def bartricht(x, nn):
        ab = np.tile(np.array([0, 0, -1.0]), (len(x), 1))
        zur = np.c_[-x[:, 0] * 6, np.full(len(x), -0.25), np.zeros(len(x))] * sk.weich(x[:, 2], 0.895, 0.865)[:, None]
        return nn * (0.50 if lang else 0.9) + ab * 0.95 + zur * lang
    if lang:
        kinn = 1.0 if kz == 'f' else 0.65
        bl = lambda x: A['bart'] * (0.35 + 0.75 * sk.weich(x[:, 2], 0.915, 0.875) + kinn * sk.maske_kugel(x, (0, -0.09, 0.862), (0.026, 0.03, 0.022)))  # noqa: E731
    else:
        bl = lambda x: np.full(len(x), A['bart'])  # noqa: E731
    bartwuchs, bart_n = stoppel, A['bart_n']
    if kz == 'j':                                         # nur Kinnbart, die Wangen sind bloß stoppelig
        bartwuchs, bart_n = stoppel * sk.maske_kugel(X, (0, -0.094, 0.862), (0.021, 0.036, 0.024), 0.55), int(bart_n * 0.42)
    wuchs(bartwuchs, bart_n, bartricht, bl, 0.00044 if lang else 0.00015, 'bart', 0.55, 0.32, wirbel=0.10 if lang else 0.0, buendel=0.40 if lang else 0.0, gl=7 if lang else 3)
    if A['schnurr']:
        voll = A['schnurr'] == 'voll'
        weg_ = [(0.0008, -0.1040, 0.8975), (0.0080, -0.1040, 0.8962), (0.0160, -0.0982, 0.8915), (0.0225, -0.0915, 0.8850 if voll else 0.8868), (0.0265, -0.0875, 0.8740 if voll else 0.8800)]
        breit, hoch = ((0.0050, 0.0062, 0.0056, 0.0044, 0.0026), (0.0026, 0.0052, 0.0050, 0.0040, 0.0026)) if voll else ((0.0036, 0.0040, 0.0032, 0.0022, 0.0010), (0.0018, 0.0032, 0.0030, 0.0024, 0.0018))
        zahl, G_, tt, st = 1700 if voll else 1300, formen.kurve(np.array(weg_), 60), np.linspace(0, 1, 60), np.linspace(0, 1, 5)
        for seite in (1, -1):
            a_ = rng.uniform(0, 0.72, zahl) ** 1.15
            b_ = np.minimum(1.0, a_ + rng.uniform(0.26, 0.46, zahl))
            v_ = np.clip(rng.normal(0, 0.5, zahl), -1, 1)
            fahr = np.linspace(0, 1, 9)[None]
            q_ = a_[:, None] + (b_ - a_)[:, None] * fahr
            m_ = np.stack([np.interp(q_, tt, G_[:, i]) for i in range(3)], -1)
            T_ = np.stack([np.interp(q_, tt, np.gradient(G_[:, i])) for i in range(3)], -1)
            T_ /= np.linalg.norm(T_, axis=2)[..., None]
            qu = np.cross(T_, [0.25, -1.0, 0.0])
            qu /= np.linalg.norm(qu, axis=2)[..., None]
            m_ = m_ + qu * (v_[:, None] * np.interp(q_, st, breit) * (1 + 0.25 * fahr * rng.normal(size=(zahl, 1))))[..., None]
            ho = np.interp(q_, st, hoch) * rng.uniform(0.10, 1.0, zahl)[:, None] * np.sqrt(np.clip(1 - (v_[:, None] * 0.9) ** 2, 0, 1)) * np.minimum(1, 0.15 + fahr * 3.0)
            m_ = m_ + (0.0008 * rng.normal(size=(zahl, 1, 3)) * fahr[..., None])
            m_[..., 0] *= seite
            W = hin(m_.reshape(-1, 3))
            _, nn, ab = HF(W)
            W = (W + nn * np.clip(ho.ravel() - ab, 0, None)[:, None]).reshape(zahl, 9, 3)
            for _ in range(3):
                W[:, 1:-1] = 0.5 * W[:, 1:-1] + 0.25 * (W[:, :-2] + W[:, 2:])
            toenen(roehren(W, np.full(zahl, 0.00046), rng, 4, 0.6, 'schnurrbart'), zahl, 1.5 if kz != 'f' else 1.1)
    br = sk.maske_kugel(X - np.c_[0 * X[:, :2], 0.17 * (X[:, 0] - 0.018)], (0.0195, -0.095, 0.9415 + (0.0016 if kz == 'k' else 0)), (0.0155, 0.016, 0.0040 if kz == 'f' else 0.0030), 0.30)
    aussen = lambda x: np.sign(x[:, :1]) * np.array([1.0, 0, 0])  # noqa: E731
    wuchs(br, 760 if kz == 'f' else 520, lambda x, nn: nn * (0.7 if kz == 'f' else 0.35) + aussen(x) + np.array([0, 0, 0.25]) * sk.weich(np.abs(x[:, :1]), 0.018, 0.008) - np.array([0, 0, 0.3]) * sk.weich(np.abs(x[:, :1]), 0.018, 0.026),
          lambda x: np.full(len(x), 0.0090 if kz == 'f' else 0.0068), 0.00034, 'brauen', 0.2, 0.25, 5, farbe=1.4)
    hm = _haarmaske(Q)
    fall = lambda x, nn: nn * 0.35 + np.tile(np.array([0, 0.12, -1.0]), (len(x), 1)) + np.c_[np.zeros(len(x)), 0.55 * sk.weich(x[:, 1], -0.03, 0.0), np.zeros(len(x))]  # noqa: E731
    wuchs(hm, 5200, fall, lambda x: A['haare'] * (0.55 + 0.55 * sk.weich(x[:, 1], -0.03, 0.03)) * (0.75 + 0.35 * sk.weich(x[:, 2], 0.93, 0.90)), 0.00085, 'kopfhaar', 0.45, 0.30, 9, 0.16, 0.0014, buendel=0.7)
    hf = material.haar(A['haar'], 'haar_' + kz)
    for t in teile:
        material.zuweisen(t, hf)
    szene.loeschen(nah)
    brauen = next(t for t in teile if t.name.startswith('brauen'))
    haare = zusammen('haare', *[t for t in teile if t is not brauen])
    R, c, grenze, oben = unterm_hut
    P = (szene.punkte(haare) - c) @ R / K.KOPF
    r = np.hypot(P[:, 0] / 0.0575, P[:, 1] / 0.0700)
    P[:, :2] *= np.minimum(1, grenze(P[:, 2], P[:, 1]) / np.maximum(r, 1e-6))[:, None]
    P[:, 2] = np.minimum(P[:, 2], oben)
    szene.setze_punkte(haare, P * K.KOPF @ R.T + c)
    szene.merkmal(haare, 'tonung', _ton(haare) * (1 - 0.55 * sk.weich(her(szene.punkte(haare))[:, 2], 0.922, 0.946)[:, None]))      # Schatten unter dem Rand
    sichern(f'{kz}_kopf', n, haare, brauen, *augen)
