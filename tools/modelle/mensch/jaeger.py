"""Jäger: hagerer Mann mit Filzhut und Fasanenfeder, Lederwams über grünem Wollrock, Umhang, Armbrust und Köcher. Trägt erlegtes Reh über den Schultern."""
import alltag_kleider as kl
from alltag_kleider import *
import alltag_naht as an
from karrenzieher import _kopf, _haende
import teile as T

KZ = 'j'
FARBE = dict(rock='#59613d', wams='#7a5430', hose='#564a39', umhang='#6d6a4c', stiefel='#472f1d')
ZG = TA


# --- Kleidung ---
def rock():
    """Grüner Wollrock: man sieht davon Ärmel, Kragen und die Vorderkante im Ausschnitt."""
    sichern('j_rock_roh', oberteil('j', 'rock', hals=lambda P: 0.864 + 0.26 * (P[:, 1] + 0.01) - P[:, 2], rumpf=0.0040, arm=0.0085, bauch=0.002, faelt=-0.04, steif=14, biegen=0.9, masse=0.32, achsel=0.034))


def rock_fein():
    g = g_()
    o = holen('j_rock_roh')['rock']
    fein(o, 2)
    P = szene.punkte(o)
    a = arm_(P, g)
    h = sk.knitter(P, 20, 0.0012, 14) + 0.0008 * sk.rauschen(P, 40, 2, 11)
    h += np.where((a > 1.4) & (P[:, 2] < 0.72), saumkante(rand_abstand(o), 0.0060, 0.0010, 0.0010), 0)
    # Ärmelaufschlag: zweite Lage bis vier Finger über das Handgelenk
    auf = sk.weich(a, 1.60, 1.615) * (P[:, 2] < 0.74)
    h += 0.0026 * auf - 0.0012 * np.exp(-((a - 1.595) / 0.010) ** 2) * (P[:, 2] < 0.74)
    sk.verschieben(o, h)
    szene.merkmal(o, 'tonung', 1 - 0.16 * auf[:, None] * [1, 0.9, 1.2])
    szene.merkmal(o, 'fleck', np.clip(0.30 * sk.weich(a, 1.5, 1.85) + 0.30 * sk.maske_kugel(np.abs(P), (0.22, 0.02, 0.69), 0.04), 0, 1))
    sk.dicke(o, 0.0018, nach_aussen=-1)
    material.zuweisen(o, material.wolle(FARBE['rock'], 'jagdwolle', schmutz=0.22))
    # was man davon sieht: Ärmel und Halsausschnitt. Der Rest liegt unter dem Wams und kann so nirgends durchstechen
    P = szene.punkte(o)
    sicht = schneiden(o, np.maximum(0.010 - armloch(P), P[:, 2] - 0.772), 'rock_sicht')
    material.zuweisen(sicht, o.data.materials[0])
    sichern('j_rock', o, sicht)


def wams():
    """Ärmelloses Lederwams, vorn mit Hornknöpfen geschlossen, spitzer Ausschnitt; unter dem Gürtel läuft es als Schoß weiter."""
    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        hals = np.where(y < 0.0, 0.800 + 1.10 * np.maximum(x - 0.002, 0) - z + 0.0, 0.852 + 0.10 * y - z)
        hals = np.maximum(hals, 0.838 - z) * (y < 0) + hals * (y >= 0)
        hals = np.where(y < 0, np.minimum(0.802 + 0.95 * x - z, 0.05), hals)
        return np.minimum.reduce([z - 0.565, armloch(P), hals])
    o = zuschnitt(f, 'wams', 2)
    ebnen(o)
    P = szene.punkte(o)
    aufblasen(o, 0.0118 + 0.004 * sk.maske_band(P[:, 2], 0.64, 0.74, 0.04), 14)
    sk.anlegen(o, holen('j_rock_roh')['rock'], 0.0032)
    sk.glaetten(o, 6, 0.5)
    sichern('j_wams_roh', o)


def schoss():
    """Schoß des Wamses: kurzer, steifer Lederrock mit Gehschlitzen, dazu die leichte Form."""
    o, form = kl.rock('j', ('j_wams_roh', 'wams'), 's_hose_roh', ZO=0.606, ZU=0.470, weit=0.030, raffen=6, spalten=28, saat=4, name='schoss')
    sichern('j_schoss_form', form)


def wams_fein():
    o = holen('j_wams_roh')['wams']
    fein(o, 2)
    P = szene.punkte(o)
    rd = np.where(P[:, 2] < 0.60, 9, rand_abstand(o))
    vorn = P[:, 1] < -0.03
    x0 = 0.006
    h = 0.0011 * sk.rauschen(P, 30, 3, 21) + sk.knitter(P, 16, 0.0016, 22) * sk.weich(P[:, 2], 0.76, 0.68) + saumkante(rd, 0.0065, 0.0013, 0.0012)
    h += np.where(vorn, 0.0024 * sk.weich(P[:, 0], x0 + 0.0008, x0 - 0.0008) * sk.weich(P[:, 0], -0.020, -0.004), 0)       # überlappende Kante
    h += np.where(vorn, -0.0013 * np.exp(-((P[:, 0] - x0 + 0.005) / 0.0011) ** 2), 0)
    seite = np.abs(np.abs(P[:, 0]) - 0.118) + np.where(np.abs(P[:, 1] + 0.012) < 0.03, 0, 9)
    h += -0.0014 * np.exp(-(seite / 0.0014) ** 2)
    pa = np.abs(P[:, 2] - 0.790 + 0.35 * np.maximum(np.abs(P[:, 0]) - 0.03, 0)) + np.where(vorn, 0, 9) + np.where(np.abs(P[:, 0]) < 0.035, 9, 0)
    h += -0.0013 * np.exp(-(pa / 0.0013) ** 2)
    for z in (0.770, 0.735, 0.700, 0.665, 0.632):                    # Zugfalten an den Knöpfen
        h += np.where(vorn, 0.0016 * np.sin((P[:, 2] - z) * 500 + np.abs(P[:, 0]) * 60) * np.exp(-((P[:, 2] - z) / 0.012) ** 2) * sk.weich(np.abs(P[:, 0]), 0.055, 0.01), 0)
    sk.verschieben(o, h)
    kn = []
    for z in (0.788, 0.754, 0.719, 0.684, 0.648):
        c = strahl_punkt(o, (x0 - 0.010, -0.4, z), (0, 1, 0))
        if c is not None:
            kn.append(knopf(c[0], c[1], 0.0052))
    P = szene.punkte(o)
    szene.merkmal(o, 'fleck', np.clip(0.30 * sk.maske_kugel(P, (0, -0.12, 0.64), 0.06), 0, 1))
    sk.dicke(o, 0.0030, nach_aussen=-1)
    m = material.leder(FARBE['wams'], 'wamsleder', schmutz=0.30, glanz=0.35)
    material.zuweisen(o, m)
    kk = zusammen('hornknopf', *kn)
    material.zuweisen(kk, material.schlicht('#2b1d13', 0.42, 0.0, 'horn'))
    s = holen('j_schoss_roh')['schoss']
    fein(s, 2)
    P = szene.punkte(s)
    w = np.arctan2(P[:, 0], -(P[:, 1] + 0.012))
    rd = np.where(P[:, 2] < 0.56, rand_abstand(s), 9)
    na = np.min([np.abs(np.angle(np.exp(1j * (w - q)))) for q in (0.05, 1.45, -1.45, 3.10)], 0) * 0.13
    h = saumkante(rd, 0.0070, 0.0013, 0.0012) + 0.0012 * sk.rauschen(P, 26, 3, 31) + sk.knitter(P, 15, 0.0012, 23)
    h += -0.0022 * np.exp(-(na / 0.0012) ** 2) + 0.0010 * np.exp(-((na - 0.0045) / 0.0014) ** 2)
    sk.verschieben(s, h)
    szene.merkmal(s, 'fleck', np.clip(0.40 * sk.weich(P[:, 2], 0.53, 0.47) * (0.5 + sk.rauschen(P, 16, 2, 8)).clip(0, 1), 0, 1))
    sk.dicke(s, 0.0030, nach_aussen=-1)
    material.zuweisen(s, m)
    sichern('j_wams', o, kk, s)


def kragen():
    """Stehkragen des Wollrocks, vorn offen auseinanderstehend."""
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    n = 200
    w = np.linspace(-np.pi + 0.20, np.pi - 0.20, n)                   # 0 = hinten, Enden vorn
    ri = np.stack([np.sin(w), np.cos(w), 0 * w], 1)
    M = np.array([0, -0.006, 0])
    z0 = 0.848 + 0.016 * np.cos(w) - 0.006 * (1 - np.cos(w)) * 0.5
    r = 0.2 - strahl(ko, M + ri * 0.2 + np.c_[0 * w, 0 * w, z0 + 0.006], -ri, 0.2)
    r = gaussian_filter1d(np.where(np.isnan(r), 0.056, r), 8, mode='nearest')
    G = []
    for t in np.linspace(0, 1, 34):
        hoch, aus = (t / 0.55, 0.0045 + 0.004 * t) if t < 0.55 else (1 - (t - 0.55) / 0.45 * 1.05, 0.0067 + 0.012 * np.sin((t - 0.55) / 0.45 * np.pi / 2))
        G.append(M + ri * (r + 0.004 + aus)[:, None] + np.c_[0 * w, 0 * w, z0 - 0.004 + 0.030 * hoch * (0.85 + 0.25 * np.cos(w))])
    o = formen.ringe('kragen', np.array(G), um=False)
    sk.verschieben(o, 0.0016 * sk.rauschen(szene.punkte(o), 24, 2, 4))
    form = raster(o, n, (0, 9, 18, 24, 33), np.linspace(0, n - 1, 13).astype(int), name='kragen', offen=True)
    fein(o, 1)
    P = szene.punkte(o)
    sk.verschieben(o, saumkante(rand_abstand(o), 0.005, 0.0011, 0.0010) + sk.knitter(P, 26, 0.0010, 5))
    sk.dicke(o, 0.0022)
    material.zuweisen(o, material.wolle('#3d422e', 'kragenwolle', schmutz=0.2))
    sichern('j_kragen_form', form)
    sichern('j_kragen', o)


def guertel():
    """Breiter Ledergürtel mit Messingschnalle, rechts der Köcher, links das Weidmesser."""
    obs = [holen('j_wams_roh')['wams'], holen('j_schoss_roh')['schoss']]
    N = 260
    bd, L, Ri = ringband(obs, np.array([0, -0.012, TA]), (0, 0, 1), (0, -1, 0), 0.0290, 0.0040, 0.0012, N, 15, 0.18, 'guertel', 0.3, 4.0, lambda w: -0.004 * np.cos(w))
    # Leder steht aufrecht: hinten über dem Schoß darf der Gürtel nicht wie ein Trichter abstehen
    P = szene.punkte(bd)
    G = P.reshape(-1, N, 3)
    M = np.array([0, -0.012])
    r = np.linalg.norm(G[..., :2] - M, axis=2)
    m = r[:15].mean(0) * 0.5 + np.minimum(r[:15].mean(0), r[:15].min(0) + 0.008) * 0.5
    neu = m + 0.30 * (r - m)
    G[..., :2] = M + (G[..., :2] - M) * (neu / r)[..., None]
    szene.setze_punkte(bd, G.reshape(-1, 3))
    form = [raster(bd, N, (0, 2, 7, 12, 14) if len(szene.punkte(bd)) >= 15 * N else (0,), np.linspace(0, N, 22, endpoint=False).astype(int), name='guertel')]
    fein(bd, 1)
    P = szene.punkte(bd)
    zz = P[:, 2] - TA - 0.004 * np.cos(np.arctan2(P[:, 0], -(P[:, 1] + 0.012))) * -1
    sk.verschieben(bd, -0.0009 * np.exp(-((np.abs(zz) - 0.0105) / 0.0008) ** 2) + 0.0008 * sk.rauschen(P, 40, 2, 5))
    material.zuweisen(bd, material.leder('#35210f', 'guertelleder', schmutz=0.25, glanz=0.5))
    i = 0
    c, n_ = L[i] + Ri[i] * 0.0050, Ri[i]
    quer = np.cross([0, 0, 1.0], n_)
    rah = sk.wulst(formen.kurve(np.array([c + quer * a * 0.0170 + [0, 0, b * 0.0185] for a, b in ((-1, -0.9), (0, -1), (1, -0.9), (1.05, 0), (1, 0.9), (0, 1), (-1, 0.9), (-1.05, 0), (-1, -0.9))]), 80)[:-1], 0.0024, True, 'rahmen', 0.8, None, 10)
    dorn = sk.wulst(np.array([c - quer * 0.004 + n_ * 0.001, c + quer * 0.006 + n_ * 0.0022, c + quer * 0.0175 + n_ * 0.002]), np.array([0.0018, 0.0016, 0.0012]), False, 'dorn', 1, None, 8)
    for q in (rah, dorn):
        material.zuweisen(q, material.messing('#a5803f', 'schnalle'))
    form.append(sk.wulst(formen.kurve(np.array([c + quer * a * 0.0170 + [0, 0, b * 0.0185] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]), 5)[:-1], 0.0024, True, 'rahmen', 1, None, 4))
    sichern('j_guertel_form', zusammen('guertel', *form))
    sichern('j_guertel', zusammen('guertel', bd, rah, dorn))
    koecher(L, Ri)


def koecher(L, Ri):
    """Bolzenköcher aus steifem Leder mit Fellklappe; oben schauen befiederte Bolzen heraus. Hängt rechts hinten am Gürtel."""
    w = np.arctan2(L[:, 0], -(L[:, 1] + 0.012))
    i = int(np.argmin(np.abs(w + 1.72)))                             # rechts, etwas nach hinten
    n_ = Ri[i]
    s = np.cross([0, 0, 1.0], n_)
    ax = np.array([0, 0, 1.0]) + s * -0.16
    ax /= np.linalg.norm(ax)
    c0 = L[i] + n_ * 0.030 + [0, 0, -0.005]
    n = 120
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ks = []
    prof = [(-0.150, 0.72), (-0.152, 0.84), (-0.148, 0.90), (-0.11, 0.94), (-0.05, 0.97), (0.0, 1.0), (0.028, 1.03), (0.030, 1.08), (0.034, 1.08), (0.036, 1.02), (0.034, 0.90), (0.0, 0.88)]
    k = formen.kurve(np.array([(h, r, 0) for h, r in prof]), 90)
    for h, r, _ in k:
        ks.append(c0 + ax * h + np.outer(np.cos(a) * 0.030 * r, s) + np.outer(np.sin(a) * 0.020 * r, n_))
    o = formen.aussen_richten(formen.ringe('koecher', np.array(ks), False, True))
    sp = np.linspace(0, n, 10, endpoint=False).astype(int)
    G = np.array(ks)
    form = [ringnetz([G[4][sp], G[24][sp], G[52][sp], G[66][sp], G[74][sp], G[88][sp]], (True, True), 'koecher')]
    P = szene.punkte(o)
    d = (P - c0) @ ax
    wi = np.arctan2((P - c0) @ n_, (P - c0) @ s)
    sk.verschieben(o, 0.0010 * sk.rauschen(P, 34, 3, 2) - 0.0012 * np.exp(-((d - 0.018) / 0.0012) ** 2) - 0.0012 * np.exp(-((d + 0.125) / 0.0012) ** 2) - 0.0010 * np.exp(-((np.abs(np.sin(wi * 2)) - 0.0) / 0.05) ** 2) * (d < 0.01) * (d > -0.12))
    material.zuweisen(o, material.leder('#4b2f1a', 'koecherleder', schmutz=0.3, glanz=0.4))
    teile_ = [o]
    rng = np.random.default_rng(5)
    for j in range(7):
        q = c0 + s * (0.0185 * np.cos(j * 0.9 + 0.4)) * (j > 0) + n_ * (0.010 * np.sin(j * 0.9 + 0.4)) * (j > 0)
        kopf_ = q + ax * (0.066 + rng.uniform(-0.006, 0.006)) + s * rng.normal() * 0.003
        sc = sk.wulst(np.array([q - ax * 0.02, kopf_]), 0.0020, False, 'schaft', 1, None, 8)
        material.zuweisen(sc, material.holz('#9b7c4e', 'bolzenholz'))
        teile_.append(sc)
        for v in range(3):
            r_ = np.cos(v * 2.094 + j) * s + np.sin(v * 2.094 + j) * n_
            t = np.linspace(0, 1, 8)
            Lf = kopf_ + np.outer(-0.004 - 0.026 * t, ax)
            b = 0.0065 * np.sin(np.pi * np.clip(t * 0.85 + 0.12, 0, 1)) ** 0.7
            f = formen.ringe('feder', np.array([Lf + r_ * 0.0015, Lf + r_ * (0.0015 + b)[:, None]]), um=False)
            sk.dicke(f, 0.0006)
            material.zuweisen(f, material.schlicht(['#b9b1a0', '#8a7350', '#5d4a34'][v], 0.85, 0, f'gans{v}'))
            teile_.append(f)
    # leichte Bolzen: zwei gekreuzte Flächen mit Köpfen
    for j in range(5):
        q = c0 + s * (0.0170 * np.cos(j * 1.256 + 0.4)) + n_ * (0.009 * np.sin(j * 1.256 + 0.4))
        form.append(sk.wulst(np.array([q + ax * 0.020, q + ax * 0.045, q + ax * 0.066]), np.array([0.0045, 0.0065, 0.0040]), False, 'bolzen', 1, None, 3))
    sichern('j_koecher_form', zusammen('koecher', *form))
    sichern('j_koecher', zusammen('koecher', *teile_))


def beinkleid():
    kl.hose_schmaler('s_hose_roh', 'j_hose_roh', 0.24, 0.52)
    kl.hose_schmaler('s_hose', 'j_hose', 0.24, 0.52)
    kl.schritt_glatt('j_hose_roh', 'j_hose')
    umfaerben('j_hose', 'j_hose', {'hose': material.wolle(FARBE['hose'], 'jagdhose', schmutz=0.45)})


def stiefel():
    kl.stiefel('j', FARBE['stiefel'], ZS=0.185, weit=1.0, riemen_=True)


def umhang_weit(form):
    """Grobe Lage für die Fern-Fassung: jede zweite Spalte. Eigenes Teil – mit der Haut verschmolzen bekäme das dünne Tuch Löcher."""
    P = umhang_luftig(szene.punkte(form)).reshape(9, 19, 3)[[0, 1, 2, 4, 6, 8]][:, ::2]
    a, b = P.shape[:2]
    F = [[i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j] for i in range(a - 1) for j in range(b - 1)]
    o = szene.netz('umhang_fern', P.reshape(-1, 3), F)
    if szene.normalen(o).mean(0)[1] < 0:
        o.data.flip_normals()
    szene.setze_punkte(o, szene.punkte(o) + 0.004 * szene.normalen(o))
    return o


def umhang():
    """Kurzer Wollumhang: liegt um Hals und Schultern, vorn mit einer Spange geschlossen, fällt hinten bis in die Kniekehlen."""
    n, m = 111, 67
    u = np.linspace(-1, 1, n)
    v = np.linspace(0, 1, m)
    t = [0, 0.06, 0.16, 0.28, 0.45, 0.70, 1.0]
    phi = np.interp(v, t, np.radians([152, 140, 116, 98, 84, 80, 78]))
    rx = np.interp(v, t, [0.056, 0.080, 0.112, 0.130, 0.140, 0.150, 0.163])
    ry = np.interp(v, t, [0.052, 0.070, 0.086, 0.098, 0.108, 0.122, 0.142])
    zh = np.interp(v, t, [0.868, 0.858, 0.826, 0.770, 0.670, 0.545, 0.395])
    zv = np.interp(v, t, [0.838, 0.838, 0.830, 0.785, 0.680, 0.550, 0.400])
    G = []
    for i in range(m):
        a = u * phi[i]
        k = sk.weich(np.abs(u), 0.25, 0.95)
        fal = 0.026 * v[i] ** 0.8 * np.sin(u * 14 + 0.9 * np.sin(u * 5)) + 0.004 * v[i] * np.sin(u * 31 + 1)
        G.append(np.stack([np.sin(a) * (rx[i] + fal), 0.004 + np.cos(a) * (ry[i] + fal), zh[i] * (1 - k) + zv[i] * k], 1))
    o = formen.ringe('umhang', np.array(G), um=False)
    if szene.normalen(o)[n * 45 + n // 2][1] < 0:
        o.data.flip_normals()
    # Kleiderpuppe: geschlossener glatter Leib aus Umfangslinien – an offenen Armlöchern würde sich der Stoff verfangen
    r_ = holen('j_rock_roh')['rock']                                                     # mit Schulterkugel und oberem Arm: der Stoff fällt rund ab
    leib = [schneiden(r_, 0.42 - arm_(szene.punkte(r_)), 'schultern'), holen('j_wams_roh')['wams'], holen('j_schoss_roh')['schoss'], holen('s_hose_roh')['hose']]
    ks = []
    for z in np.linspace(0.30, 0.853, 60):
        _, ri_, R0 = umfang(leib, z, 96, glatt=2)
        ks.append(np.stack([ri_[:, 0] * R0, -0.012 + ri_[:, 1] * R0, np.full(96, z)], 1))
    puppe_ = formen.aussen_richten(formen.ringe('leib', np.array(ks), True, True))
    sk.glaetten(puppe_, 4, 0.5)
    sk.anlegen(o, puppe_, 0.0075)
    P = szene.punkte(o)
    V, U_ = np.repeat(v, n), np.tile(u, m)
    fest = np.maximum(sk.weich(V, 0.045, 0.015), 0.75 * sk.weich(V, 0.16, 0.06) * sk.weich(np.abs(U_), 0.80, 0.97))
    sk.stoff_fallen(o, [puppe_], bilder=40, fest=fest, schrumpf=-0.03, steif=11, biegen=0.6, masse=0.40, abstand=0.0055, qualitaet=9)
    szene.loeschen(puppe_, r_, *leib)
    sk.glaetten(o, 2, 0.5)
    P = szene.punkte(o)
    sk.glaetten(o, 60, 0.6, maske=sk.weich(P[:, 2], 0.70, 0.77), formtreu=False)          # Schulterlinie rund, keine Ecken
    P = szene.punkte(o)
    form = raster(o, n, (0, 4, 10, 17, 25, 34, 44, 55, 66), np.linspace(0, n - 1, 19).astype(int), name='umhang', offen=True)
    if szene.normalen(form).mean(0)[1] < 0:
        form.data.flip_normals()
    # Umschlagkragen
    N0 = P.reshape(m, n, 3)
    fein(o, 2)
    Q = szene.punkte(o)
    rd = rand_abstand(o)
    sk.verschieben(o, sk.knitter(Q, 14, 0.0016, 3) + 0.0010 * sk.rauschen(Q, 34, 2, 8) + saumkante(rd, 0.0090, 0.0014, 0.0013))
    szene.merkmal(o, 'fleck', np.clip(0.75 * sk.weich(Q[:, 2], 0.50, 0.40) * (0.5 + 0.8 * sk.rauschen(Q, 15, 2, 6)).clip(0, 1.1), 0, 1))
    sk.dicke(o, 0.0026)
    material.zuweisen(o, material.wolle(FARBE['umhang'], 'loden', muster=1.3, schmutz=0.30))
    # Fellkragen: dichter kurzer Pelz auf einem Wulst um den Hals
    rand_ = N0[1]
    aussen = N0[7] - N0[1]
    aussen /= np.linalg.norm(aussen, axis=1)[:, None]
    mitte = rand_ + aussen * 0.010 + [0, 0, 0.006]
    # Schließe: liegt vorn auf der Brust; beide Kragenenden laufen im Bogen bis zu ihr
    unten_ = [holen('j_rock_roh')['rock'], holen('j_wams_roh')['wams']]
    vorn = [t for t in (strahl_punkt(x_, (0, -0.4, 0.818), (0, 1, 0)) for x_ in unten_) if t is not None]
    c = np.array([0, min([t[0][1] for t in vorn] + [N0[2][0][1]]) - 0.011, 0.818])
    szene.loeschen(*unten_)

    def ende(E, x):
        Z = c + [x * 0.0125, 0.0015, 0.0015]
        m_ = (E + Z) / 2 + np.array([x * 0.010, -0.010, 0.002])
        return formen.kurve(np.array([E, m_, Z]), 14)[1:]
    ea, eb = (1 if mitte[0][0] > 0 else -1), (1 if mitte[-1][0] > 0 else -1)
    mitte = np.concatenate([ende(mitte[0], ea)[::-1], mitte, ende(mitte[-1], eb)])
    for _ in range(6):
        mitte[1:-1] = (mitte[:-2] + 2 * mitte[1:-1] + mitte[2:]) / 4
    nk = len(mitte)
    dick = 0.55 + 0.45 * np.sin(np.linspace(0, np.pi, nk)) ** 0.5
    wu = sk.wulst(mitte, 0.0115 * dick, False, 'pelz', 0.8, None, 28)
    fs_ = np.linspace(0, nk - 1, 19).astype(int)
    fo = sk.wulst(mitte[fs_], 0.0150 * dick[fs_], False, 'pelz', 0.8, None, 6)
    p, nn, _ = auf_flaeche(wu, np.ones(len(szene.punkte(wu))), 10500, 3)
    rng = np.random.default_rng(4)
    from scipy.spatial import cKDTree
    ab = aussen[cKDTree(rand_).query(p)[1]] * sk.weich(p[:, 1], -0.085, -0.055)[:, None] + np.array([0, -0.2, -0.9]) * sk.weich(p[:, 1], -0.055, -0.085)[:, None]
    ha, _ = straehnen(p - nn * 0.001, nn * 0.55 + ab * 0.9 + rng.normal(size=p.shape) * 0.18, 0.0125 * rng.uniform(0.7, 1.2, len(p)), 0.00055, (0, 0, -1), 0.5, 5, 3, 0.2, 5, 0.5, name='pelzhaar')
    to = rng.uniform(0.6, 1.4, len(p))[:, None] * np.where(rng.uniform(size=(len(p), 1)) < 0.18, 1.8, 1.0)
    szene.merkmal(ha, 'tonung', np.repeat(np.tile(to, (1, 3)), len(ha.data.vertices) // len(p), 0))
    material.zuweisen(ha, material.haar('#7a5b3b', 'pelz'))
    material.zuweisen(wu, material.haar('#50392a', 'pelzgrund'))
    # Spange vorn
    c = c + [0, -0.0075, 0]
    sp = [c + [-0.020, 0.006, 0.001], c + [0.020, 0.006, 0.001]]
    br = []
    for r, z in ((0.0098, 0.0), (0.0062, 0.0022)):
        w = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        br.append(sk.wulst(c + np.c_[np.cos(w) * r, 0 * w - z, np.sin(w) * r], 0.0019, True, 'spange', 1, None, 8))
    br.append(formen.aussen_richten(formen.ringe('platte', np.array([c + np.c_[np.cos(w) * r, 0 * w - z, np.sin(w) * r] for r, z in ((0.0098, 0.0015), (0.006, 0.001), (0.004, 0.0040), (0.0004, 0.0048))]), True, True)))
    br.append(sk.wulst(np.array([sp[0], c + [0, 0.002, 0], sp[1]]), 0.0016, False, 'kettchen', 1, None, 6))
    for q in br:
        material.zuweisen(q, material.messing('#a78a4c', 'spange'))
    w8 = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    fs = ringnetz([c + np.c_[np.cos(w8) * r, 0 * w8 - z, np.sin(w8) * r] for r, z in ((0.0116, -0.002), (0.0112, 0.0014))], (False, True), 'spange')
    sichern('j_umhang_form', form, umhang_weit(form), zusammen('pelz', fo, fs))
    sichern('j_umhang', o, zusammen('pelz', wu, ha, *br))


# --- Armbrust: eigene Koordinaten – x = links, y = vorn (Schussrichtung), z = oben; (0, 0, 0) = Mitte der rechten Hand am Kolbenhals ---
BOGEN_Y, WINKEL = 0.232, -38.0


def armbrust():
    ho, st, se = material.holz('#5b3a20', 'saeule', schmutz=0.12), material.stahl('#5a5a5c', 'bogenstahl', rost=0.35), material.leinen('#8b7a55', 'sehne', muster=0.6)
    bein = material.schlicht('#cfc3a4', 0.45, 0, 'bein')
    n = 60
    yy = np.linspace(-0.150, 0.262, 150)
    sch = lambda y: np.interp(y, [-0.150, -0.135, -0.09, -0.045, -0.01, 0.03, 0.07, 0.20, 0.250, 0.262], [0.020, 0.024, 0.0235, 0.0190, 0.0170, 0.0205, 0.0240, 0.0225, 0.0225, 0.0200])          # noqa: E731
    hoe = lambda y: np.interp(y, [-0.150, -0.135, -0.09, -0.045, -0.01, 0.03, 0.07, 0.20, 0.250, 0.262], [0.040, 0.046, 0.0400, 0.0290, 0.0235, 0.0270, 0.0310, 0.0270, 0.0290, 0.0240])         # noqa: E731
    mit = lambda y: np.interp(y, [-0.150, -0.09, -0.03, 0.03, 0.262], [-0.016, -0.009, -0.001, 0.002, 0.003])          # noqa: E731
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)

    def quer(y, n=n, w=w, mehr=0.0):
        e = 3.6
        c, s = np.cos(w), np.sin(w)
        k = (np.abs(c) ** e + np.abs(s) ** e) ** (-1 / e)
        return np.stack([c * k * (sch(y) / 2 + mehr), np.full(n, y), mit(y) + s * k * (hoe(y) / 2 + mehr)], 1)
    o = formen.aussen_richten(formen.ringe('saeule', np.array([quer(y) for y in yy]), True, True))
    P = szene.punkte(o)
    szene.merkmal(o, 'faser', P[:, [0, 2, 1]])
    oben = P[:, 2] > mit(P[:, 1]) + hoe(P[:, 1]) * 0.30
    rin = np.where(oben & (P[:, 1] > 0.055), -0.0030 * np.exp(-(P[:, 0] / 0.0034) ** 4), 0)
    sk.verschieben(o, rin + 0.0005 * sk.rauschen(P, 40, 2, 2))
    material.zuweisen(o, ho)
    f = [o]
    # Beineinlagen, Nuss, Abzugsbügel
    for x in (1, -1):
        L = np.array([[x * (sch(y) / 2 + 0.0002), y, mit(y) + 0.004] for y in np.linspace(0.075, 0.225, 30)])
        q = sk.wulst(L, 0.0013, False, 'einlage', 0.4, None, 8)
        material.zuweisen(q, bein)
        f.append(q)
    nu = formen.ringe('nuss', np.array([np.stack([np.full(24, x), 0.052 + 0.0088 * np.cos(np.linspace(0, 2 * np.pi, 24, endpoint=False)), 0.0145 + 0.0088 * np.sin(np.linspace(0, 2 * np.pi, 24, endpoint=False))], 1) for x in (-0.0055, 0.0055)]), True, True)
    material.zuweisen(formen.aussen_richten(nu), bein)
    ab = sk.wulst(formen.kurve(np.array([(0, 0.045, -0.010), (0, 0.030, -0.022), (0, 0.0, -0.028), (0, -0.045, -0.029), (0, -0.085, -0.036)]), 50), 0.0026, False, 'abzug', 0.6, None, 10)
    f += [nu, ab]
    # Bogen aus Stahl, mit Lederriemen an die Säule gebunden
    t = np.linspace(-1, 1, 110)
    BL = np.stack([t * 0.178, BOGEN_Y - 0.046 * np.abs(t) ** 1.7, np.full(110, 0.004)], 1)
    T_ = np.gradient(BL, axis=0)
    T_ /= np.linalg.norm(T_, axis=1)[:, None]
    dn = np.cross(T_, [0, 0, 1.0])
    ks = []
    w16 = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    dik, hoc = lambda a: np.interp(np.abs(a), [0, 0.5, 1], [0.0054, 0.0042, 0.0026]), lambda a: np.interp(np.abs(a), [0, 0.6, 0.93, 1], [0.0100, 0.0080, 0.0048, 0.0056])  # noqa: E731
    for i, a in enumerate(t):
        ks.append(BL[i] + np.outer(np.cos(w16) * dik(a), dn[i]) + np.outer(np.sin(w16) * hoc(a), [0, 0, 1.0]))
    bo = formen.aussen_richten(formen.ringe('bogen', np.array(ks), True, True))
    f.append(bo)
    for q in (ab, bo):
        material.zuweisen(q, st)
    fes = []
    for i, (dx, a) in enumerate(((0.0, 0.5), (0.004, -0.5), (-0.004, 0.2), (0.0, -0.2), (0.003, 0.0))):
        L = formen.kurve(np.array([(-0.0135, BOGEN_Y + 0.008, 0.010 + dx), (-0.0145, BOGEN_Y - 0.020 * a, 0.0175), (0.0145, BOGEN_Y + 0.020 * a - 0.004, 0.0180), (0.0140, BOGEN_Y - 0.010, -0.006), (0.0, BOGEN_Y - 0.004, -0.0150), (-0.0140, BOGEN_Y - 0.012, -0.006), (-0.0135, BOGEN_Y + 0.008, 0.010 + dx)]), 60)
        fes.append(sk.wulst(L, 0.0026, False, 'riemen', 0.7, None, 8))
    ri = zusammen('riemen', *fes)
    material.zuweisen(ri, material.leder('#3b2616', 'bogenriemen', schmutz=0.1))
    f.append(ri)
    # Fußbügel vorn
    bu = sk.wulst(formen.kurve(np.array([(-0.010, 0.250, 0.002), (-0.020, 0.268, 0.002), (-0.021, 0.292, 0.002), (0, 0.302, 0.002), (0.021, 0.292, 0.002), (0.020, 0.268, 0.002), (0.010, 0.250, 0.002)]), 60), 0.0026, False, 'buegel', 0.8, None, 10)
    material.zuweisen(bu, st)
    f.append(bu)
    # gespannte Sehne
    en = BL[[1, -2]]
    ha = np.array([0, 0.0600, 0.0195])
    for s_ in (0, 1):
        q = seil(np.array([en[s_], ha + [(-1 if s_ == 0 else 1) * 0.0055, 0, 0]]), 0.0019)
        material.zuweisen(q, se)
        f.append(q)
    q = sk.wulst(np.array([ha + [-0.0065, 0, 0], ha + [0.0065, 0, 0]]), 0.0021, False, 'sehnenmitte', 1, None, 8)
    material.zuweisen(q, se)
    f.append(q)
    ganz = zusammen('armbrust', *f)
    # leichte Fassungen
    w6 = np.linspace(0, 2 * np.pi, 8, endpoint=False) + np.pi / 8
    le = [ringnetz([quer(y, 8, w6, 0.0012) for y in (-0.150, -0.09, -0.02, 0.05, 0.16, 0.262)], (True, True), 'saeule')]
    b4 = np.linspace(0, 2 * np.pi, 4, endpoint=False) + np.pi / 4
    bogen_ = lambda idx, k: ringnetz([BL[i] + np.outer(np.cos(k) * dik(t[i]) * 1.35, dn[i]) + np.outer(np.sin(k) * hoc(t[i]) * 1.35, [0, 0, 1.0]) for i in idx], (True, True), 'bogen')  # noqa: E731
    le.append(bogen_([0, 18, 38, 71, 91, 109], b4))
    le += [sk.wulst(np.array([en[s_], ha]), 0.0022, False, 'sehne', 1, None, 3) for s_ in (0, 1)]
    le.append(sk.wulst(np.array([(0, 0.045, -0.010), (0, 0.0, -0.028), (0, -0.085, -0.036)]), 0.0030, False, 'abzug', 1, None, 3))
    le.append(sk.wulst(np.array([(-0.010, 0.250, 0.002), (-0.021, 0.290, 0.002), (0, 0.302, 0.002), (0.021, 0.290, 0.002), (0.010, 0.250, 0.002)]), 0.0028, False, 'buegel', 1, None, 3))
    le.append(formen.quader((0, 0.052, 0.018), (0.006, 0.009, 0.006), 0.001).netz('nuss', 0.006))
    netz.verkleinern(le[-1], 12)
    fe = [ringnetz([quer(y, 4, b4, 0.0012) for y in (-0.150, -0.02, 0.262)], (True, True), 'saeule'), bogen_([0, 38, 71, 109], b4[:3] * 4 / 3)]
    bz, bzl = bolzen()
    form = [zusammen('armbrust', *le), zusammen('armbrust_fern', *fe), bzl]
    for q in (ganz, bz, *form):
        szene.setze_punkte(q, in_die_hand(szene.punkte(q)))
    sichern('j_armbrust_form', *form)
    sichern('j_armbrust', ganz)
    sichern('j_bolzen', bz)


def bolzen():
    a, e_ = np.array([0, 0.066, 0.0215]), np.array([0, 0.214, 0.0205])
    sc = sk.wulst(np.array([a, e_]), 0.0021, False, 'schaft', 1, None, 10)
    material.zuweisen(sc, material.holz('#a3845a', 'bolzenholz2'))
    sp = formen.aussen_richten(formen.ringe('spitze', np.array([e_ + np.array([[np.cos(q) * r, y, np.sin(q) * r] for q in np.linspace(0, 2 * np.pi, 8, endpoint=False)]) for y, r in ((-0.002, 0.0026), (0.010, 0.0040), (0.026, 0.0003))]), True, True))
    material.zuweisen(sp, material.stahl('#6b6b6c', 'spitzenstahl', rost=0.2))
    f = [sc, sp]
    for v in (0.5236, 2.618):
        r_ = np.array([np.cos(v), 0, np.sin(v)])
        t = np.linspace(0, 1, 10)
        L = a + np.outer(0.004 + 0.036 * t, [0, 1.0, 0])
        b = 0.0072 * np.sin(np.pi * np.clip(t * 0.8 + 0.1, 0, 1)) ** 0.7
        q = formen.ringe('feder', np.array([L + r_ * 0.0012, L + r_ * (0.0012 + b)[:, None]]), um=False)
        sk.dicke(q, 0.0006)
        material.zuweisen(q, material.schlicht('#c2b9a6', 0.85, 0, 'befiederung'))
        f.append(q)
    le = [sk.wulst(np.array([a, e_, e_ + [0, 0.026, 0]]), np.array([0.0026, 0.0030, 0.0008]), False, 'schaft', 1, None, 3)]
    for v in (0.5236, 2.618):
        r_ = np.array([np.cos(v), 0, np.sin(v)])
        le.append(szene.netz('feder', np.array([a, a + [0, 0.042, 0], a + [0, 0.034, 0] + r_ * 0.0085, a + r_ * 0.0085]), [(0, 1, 2, 3)]))
    return zusammen('bolzen', *f), zusammen('bolzen_nah', *le)


def _handrahmen():
    """Lage des Werkzeugs in der rechten Hand: Punkt, Richtung (vorn), Schneide – dazu links/oben der Armbrust in Ruhelage."""
    import koerper as Ko
    g, z = g_(), zahlen('koerper')
    from lib import skelett  # noqa: F401
    import bewegungen as be
    p, u, v = _griff()['r']
    a = np.radians(WINKEL)
    # Schneide = links·cos + oben·sin
    q = np.cross(v, u)                                   # rechtwinklig zu beidem
    links, oben = v * np.cos(a) - q * np.sin(a), v * np.sin(a) + q * np.cos(a)
    if np.dot(np.cross(oben, u), links) < 0:             # links = oben × vorn
        q = -q
        links, oben = v * np.cos(a) - q * np.sin(a), v * np.sin(a) + q * np.cos(a)
    return p, u, links, oben


_G = {}


def _griff():
    if not _G:
        import bewegungen as be
        from lib import bewegung as bw_
        L = holen('koerper')
        _G.update(be.griffe(bw_.Rig(L['skelett'])))
        for o in L.values():
            szene.loeschen(o)
    return _G


def in_die_hand(P):
    p, u, links, oben = _handrahmen()
    return p + np.outer(P[:, 0], links) + np.outer(P[:, 1], u) + np.outer(P[:, 2], oben)


def zeigen(vorn, oben):
    """Richtung und Schneide für bewegungen.werkzeug aus Schussrichtung und Oben."""
    vorn = np.asarray(vorn, float) / np.linalg.norm(vorn)
    oben = np.asarray(oben, float)
    oben = oben - vorn * (oben @ vorn)
    oben /= np.linalg.norm(oben)
    links = np.cross(oben, vorn)
    a = np.radians(WINKEL)
    return tuple(vorn), tuple(links * np.cos(a) + oben * np.sin(a))


# --- Reh ---
def reh():
    """Erlegtes Reh: liegt quer über Nacken und Schultern, Kopf hängt rechts vorn herab, die Läufe hält der Jäger vor der Brust."""
    k = formen.schlauch
    wirbel = formen.kurve(np.array([(0.236, 0.045, 0.785), (0.190, 0.072, 0.838), (0.110, 0.088, 0.868), (0.020, 0.094, 0.876), (-0.070, 0.090, 0.872), (-0.150, 0.075, 0.850), (-0.200, 0.045, 0.812)]), 7)
    F = k(wirbel, [0.046, 0.060, 0.047, 0.035, 0.047, 0.055, 0.034], 0.018)          # Keule, schmale Flanke, Brustkorb
    hals = k([(-0.198, 0.042, 0.824), (-0.228, 0.004, 0.794), (-0.238, -0.036, 0.756), (-0.236, -0.064, 0.722)], [0.029, 0.0180, 0.0150, 0.0150], 0.010)
    ko = k([(-0.236, -0.070, 0.716), (-0.232, -0.090, 0.688), (-0.223, -0.114, 0.642), (-0.218, -0.123, 0.612)], [0.0245, 0.0240, 0.0145, 0.0115], 0.006)
    F = F.plus(hals, 0.012).plus(ko, 0.005)
    beine = []
    # Hinterläufe über die linke Schulter, Vorderläufe über die rechte – beide kommen vorn zur Faust zusammen
    hl, hr = HALT['l'], HALT['r']
    beine.append((np.array([(0.226, 0.040, 0.795), (0.196, -0.030, 0.812), (0.176, -0.082, 0.770), (0.142, -0.112, 0.735), hl, hl + [-0.012, -0.016, -0.070], hl + [-0.012, -0.030, -0.122]]), [0.040, 0.0250, 0.0125, 0.0085, 0.0068, 0.0060, 0.0062]))
    beine.append((np.array([(0.214, 0.030, 0.815), (0.176, -0.022, 0.838), (0.150, -0.082, 0.800), (0.128, -0.114, 0.748), hl + [-0.010, 0.006, 0.004], hl + [-0.030, -0.010, -0.060], hl + [-0.038, -0.022, -0.106]]), [0.036, 0.0240, 0.0125, 0.0085, 0.0066, 0.0062, 0.0056]))
    beine.append((np.array([(-0.180, 0.052, 0.826), (-0.156, -0.016, 0.838), (-0.140, -0.078, 0.800), (-0.128, -0.110, 0.750), hr, hr + [0.012, -0.014, -0.066], hr + [0.012, -0.030, -0.114]]), [0.030, 0.0200, 0.0115, 0.0082, 0.0062, 0.0060, 0.0054]))
    beine.append((np.array([(-0.164, 0.060, 0.842), (-0.130, -0.010, 0.850), (-0.118, -0.072, 0.812), (-0.112, -0.108, 0.758), hr + [0.010, 0.006, 0.004], hr + [0.030, -0.010, -0.056], hr + [0.038, -0.022, -0.098]]), [0.028, 0.0190, 0.0115, 0.0082, 0.0062, 0.0060, 0.0054]))
    for L, r in beine:
        F = F.plus(k(formen.kurve(L, 13), np.interp(np.linspace(0, 1, 13), np.linspace(0, 1, 7), r), 0.006), 0.009)
    # Wedel, Augenbrauen, Maul
    F = F.plus(formen.ellipsoid((0.262, 0.050, 0.768), (0.014, 0.012, 0.020)), 0.010)
    o = F.netz('reh', 0.0030)
    sk.glaetten(o, 2, 0.4)
    ohren = []
    for s in (1, -1):
        a = np.array([-0.236 + s * 0.0165, -0.064, 0.728])
        ri = np.array([s * 0.80, 0.10, 0.42])
        ri /= np.linalg.norm(ri)
        q = np.cross(ri, [0.2, -1.0, 0.2])
        q /= np.linalg.norm(q)
        nn = np.cross(q, ri)
        t = np.linspace(0, 1, 26)
        b = 0.0165 * np.sin(np.pi * np.clip(t * 0.93 + 0.05, 0, 1)) ** 0.6
        G = np.array([a + ri * (0.066 * t)[:, None] + q * (x * b)[:, None] + nn * ((x * x - 1) * b * 0.55)[:, None] for x in np.linspace(-1, 1, 15)])
        z = formen.ringe('ohr', G, um=False)
        sk.dicke(z, 0.0018)
        ohren.append(z)
    # leichte Form
    form = szene.verbinden([szene.kopie(o, 'q'), *[szene.kopie(z, 'q') for z in ohren]])
    form.modifiers.clear()
    netz.voxel(form, 0.0032)
    fern = szene.kopie(form, 'f')
    P = szene.punkte(form)
    netz.verkleinern(form, 730, wichtig=0.9 * sk.maske_kugel(P, (-0.228, -0.09, 0.69), 0.09))       # Läufe nicht aufblasen: sie lägen sonst ineinander
    netz.verkleinern(fern, 130)
    form.name, fern.name = 'reh_nah', 'reh_fern'
    # Farben: Rücken rotbraun, Bauch, Kehle und Spiegel weißlich, Läufe hell, Fang dunkel
    P, N = szene.punkte(o), szene.normalen(o)
    d, s_ = sk.linie_abstand(P, wirbel)
    unten = (N @ np.array([0.0, -0.75, -0.66]) > 0.35) & (d < 0.075)
    ton = np.ones((len(P), 3))
    ton = ton * (1 - 0.0) + (np.where(unten, 1, 0) * sk.weich(P[:, 1], 0.085, 0.045))[:, None] * np.array([0.35, 0.65, 0.95])
    spiegel = sk.maske_kugel(P, (0.266, 0.050, 0.785), (0.042, 0.052, 0.052), 0.45)
    ton = ton * (1 - spiegel[:, None]) + spiegel[:, None] * np.array([3.0, 4.2, 6.2])
    kinn = sk.maske_kugel(P, (-0.222, -0.100, 0.632), (0.018, 0.016, 0.026), 0.2)
    ton = ton * (1 - kinn[:, None]) + kinn[:, None] * np.array([1.6, 2.0, 2.6])
    nase = sk.maske_kugel(P, (-0.2170, -0.131, 0.609), 0.0130, 0.5)
    ton = ton * (1 - 0.90 * nase[:, None])
    enden = [L[-1] for L, _ in beine]
    huf = np.max([sk.maske_kugel(P, e_, 0.0155, 0.6) for e_ in enden], 0)
    ton = ton * (1 - 0.82 * huf[:, None])
    aug = np.max([sk.maske_kugel(P, a, 0.0062, 0.5) for a in ((-0.2545, -0.099, 0.690), (-0.2090, -0.0975, 0.690))], 0)
    ton *= 1 - 0.93 * aug[:, None]
    szene.merkmal(o, 'tonung', ton)
    m = material.haar('#8a5a35', 'rehfell', relief=0.5)
    # Haarkleid: kurze Haare längs des Körpers
    ziel = np.concatenate([wirbel[::-1], [(-0.226, 0.004, 0.796), (-0.232, -0.074, 0.712), (-0.214, -0.120, 0.63)]])
    bahnen = [formen.kurve(wirbel, 60), formen.kurve(np.array([(-0.200, 0.045, 0.812), (-0.236, -0.040, 0.752), (-0.236, -0.070, 0.716), (-0.218, -0.123, 0.612)]), 60)[::-1], *[formen.kurve(L, 60) for L, _ in beine]]
    kahl = np.clip(1 - nase - huf - aug * 1.5, 0, 1)
    p, nn, _ = auf_flaeche(o, kahl, 30000, 7)
    from scipy.spatial import cKDTree
    X = np.concatenate(bahnen)
    TT = np.concatenate([np.gradient(b, axis=0) for b in bahnen])
    TT /= np.linalg.norm(TT, axis=1)[:, None]
    TT[:60] *= -1                                       # am Rumpf vom Kopf zum Wedel
    TT[:60] *= -1 if (TT[30] @ np.array([1.0, 0, 0])) < 0 else 1
    TT[60:120] *= 1
    i = cKDTree(X).query(p)[1]
    rng = np.random.default_rng(5)
    la = 0.0105 * np.interp(np.linalg.norm(p - X[i], axis=1), [0.004, 0.012, 0.03], [0.35, 0.55, 1.0]) * rng.uniform(0.75, 1.2, len(p))
    ha, _ = straehnen(p - nn * 0.0004, TT[i] + nn * 0.28 + rng.normal(size=p.shape) * 0.10, la, 0.00055, (0, 0, -1), 0.15, 4, 3, 0.12, 6, 0.5, name='fell')
    j = cKDTree(P).query(p)[1]
    szene.merkmal(ha, 'tonung', np.repeat(ton[j] * rng.uniform(0.72, 1.28, len(p))[:, None], len(ha.data.vertices) // len(p), 0))
    for z in ohren:                                      # Ohren: innen hell, Rand dunkel
        Q = szene.punkte(z)
        d = rand_abstand(z) if len(sk.randschleifen(z)) else np.full(len(Q), 0.01)
        innen = (szene.normalen(z)[:, 1] < 0)[:, None]
        szene.merkmal(z, 'tonung', np.where(innen, np.array([[1.25, 1.35, 1.45]]), np.array([[0.85, 0.80, 0.75]])) * (0.55 + 0.45 * sk.weich(d, 0.001, 0.004))[:, None])
    for q in (o, ha, *ohren):
        material.zuweisen(q, m)
    ganz = zusammen('reh', o, ha, *ohren)
    # Strick um die Läufe
    sb = []
    for h in (hl, hr):
        L = np.array([h + [0.004 * np.cos(a), 0.0, 0.0] + np.array([np.cos(a) * 0.0135, np.sin(a) * 0.0115, 0.022 + a * 0.0006]) for a in np.linspace(0, 4 * np.pi, 60)])
        sb.append(seil(L, 0.0026))
    st = zusammen('laufstrick', *sb)
    material.zuweisen(st, material.leinen('#9a8356', 'laufstrick', muster=0.7))
    sichern('j_reh_form', form, fern)
    sichern('j_reh', ganz, st)


HALT = dict(l=np.array([0.088, -0.142, 0.700]), r=np.array([-0.088, -0.142, 0.700]))       # hier halten die Fäuste die Läufe (Ruhelage)

muetze = hut_j
BAUEN = ['rock', 'wams', 'schoss', 'rock_fein', 'wams_fein', 'kragen', 'guertel', 'beinkleid', 'stiefel', 'umhang', 'armbrust', 'reh', 'muetze']


def aermel():
    langarm('j', 'j_rock_roh', 'rock')


BAUEN.append('aermel')
EXTRA = dict(hut=60, umhang=90, armbrust=40, reh=130)
FERN = 755
LOSE = ('armbrust', 'bolzen', 'reh')
SCHICHT = [('guertel', 'wams', 0.0025), ('guertel', 'schoss', 0.0025), ('wams', 'kopf', 0.006), ('schoss', 'hose', 0.005), ('kragen', 'kopf', 0.003), ('stulpen', 'hose', 0.004), ('stulpen', 'stiefel', 0.002), ('wams', 'hand_l', 0.003), ('wams', 'hand_r', 0.003)]


def nur_rumpf(P):
    return armloch(P) > 0.004


POSEN = [('schoss', 'hose', 0.004, 0.44, 0.9), ('schoss', 'wams', 0.002, 0.54, 0.592, 0.02), ('guertel', 'wams', 0.002, 0.560, 0.628, 0.024), ('guertel', 'schoss', 0.002, 0.560, 0.628, 0.024),
         ('umhang', 'wams', 0.004, 0.630, 0.90, 0.030, nur_rumpf), ('umhang', 'schoss', 0.003, 0.46, 0.60, 0.024)]


def umhang_luftig(P, rd=None):
    """Auf Schultern und Rücken etwas mehr Abstand zum Wams – beim Vorbeugen sticht sonst die Schulter durch."""
    k = sk.weich(P[:, 2], 0.70, 0.77)
    P[:, 1] += 0.0045 * k
    P[:, 1] += 0.0170 * sk.maske_band(P[:, 2], 0.55, 0.67, 0.08) * sk.weich(P[:, 1], 0.03, 0.07)      # über dem Gürtel
    kd = sk.maske_kugel(P, (-0.135, 0.05, 0.560), (0.085, 0.12, 0.170), 0.35)[:, None]                   # und über dem Köcher
    P += kd * np.array([-0.020, 0.016, 0])
    P[:, 2] += 0.0050 * k * sk.weich(np.abs(P[:, 0]), 0.050, 0.085)
    P[:, 0] += np.sign(P[:, 0]) * 0.0040 * k * sk.weich(np.abs(P[:, 0]), 0.08, 0.12)
    return P


def fern_nach(k, L):
    """Fern-Haut unter dem Umhang etwas nach innen drücken, damit Wams und Köcher beim Bewegen nicht durch das Tuch stechen."""
    import leicht
    U = holen('j_umhang_form')['umhang_fern']
    melde('unter den Umhang gedrückt', leicht.druecken(U, k, 0.007, 0.030), 'Punkte')
    szene.loeschen(U)


def umhang_gewichte(P, W, namen):
    """Oben auf den Schultern, dann fällt der Umhang frei: der untere Teil hängt an „gehaenge“, das immer senkrecht gehalten wird."""
    Z = np.zeros_like(W)
    v = sk.weich(P[:, 2], 0.775, 0.600)
    s = 0.35 * sk.weich(np.abs(P[:, 0]), 0.085, 0.140) * (1 - v)
    Z[:, namen.index('schulter_l')] = s * (P[:, 0] > 0)
    Z[:, namen.index('schulter_r')] = s * (P[:, 0] <= 0)
    Z[:, namen.index('brust')] = (1 - v) - s
    Z[:, namen.index('gehaenge')] = v
    return Z


def TEILE():
    def rumpf_weg(P):
        return np.ones(len(P))
    return [
        _kopf('j', ['wams', 'kragen'], nah=900),
        dict(name='hut', fertig=True, form=[('j_hut_form', 'hut'), ('j_hut_form', 'hutfeder')], fein=[('j_hut', 'hut'), ('j_hut', 'hutfeder')], nah=500, stuecke=7, knochen='kopf', kaefig=0.008),
        *_haende(nah=220),
        dict(name='kragen', fertig=True, form=[('j_kragen_form', 'kragen')], fein=[('j_kragen', 'kragen')], nah=96, stuecke=2, weit=0.02, gewichte=T.kragen_gewichte, kaefig=0.006),
        an.oberteil_teil('wams', 'j', 'j_rock_roh', 'rock', [('j_wams', 'wams'), ('j_wams', 'hornknopf'), ('j_rock', 'rock_sicht')], 420, rumpf_lager='j_wams_roh', rumpf_teil='wams', runden=6, kante=0.0045, anpassen=T.am_guertel, umgebung=['guertel', 'kragen']),
        dict(name='schoss', fertig=True, form=[('j_schoss_form', 'schoss')], fein=[('j_wams', 'schoss')], nah=390, stuecke=4, weit=0.03, kaefig=0.010, gewichte=lambda P, W, n: kl.rock_gewichte(P, W, n, 0.035), umgebung=['guertel', 'koecher'], oeffnen=an.oeffnen),
        dict(name='guertel', fertig=True, form=[('j_guertel_form', 'guertel')], fein=[('j_guertel', 'guertel')], nah=210, stuecke=4, weit=0.03, kaefig=0.005, gewichte=T.nur_taille),
        dict(name='koecher', fertig=True, form=[('j_koecher_form', 'koecher')], fein=[('j_koecher', 'koecher')], nah=170, stuecke=6, knochen='huefte', kaefig=0.006, umgebung=[]),
        dict(name='hose', form=kl.schmale_hose('j_hose_roh', 14), fein=[('j_hose', 'hose')], nah=300, anpassen=lambda P, rd=None: kl.schlank_unter_rock(P, rd, 0.488, 0.515), stuecke=5, unter=['schoss'], weg=lambda c: c[:, 2] > 0.555, umgebung=['schoss', 'stulpen'], tiefe=0.03, rand=6, weit=0.03, kaefig=0.012, gewichte=lambda P, W, namen: kl.hose_unter_rock(P, T.hose_gewichte(P, W, namen), namen), annaehen=an.nur_loecher(14), oeffnen=an.oeffnen),
        dict(name='stiefel', form=T.gefuellt([('j_stiefel', n) for n in ('stiefel_l', 'sohle_l', 'stiefel_r', 'sohle_r')]), fein=[('j_stiefel', n) for n in ('stiefel_l', 'sohle_l', 'stiefel_r', 'sohle_r')], nah=392, wichtig=T.schuh_wichtig, stuecke=8, bild=0.8, kaefig=0.010, weit=0.02),
        dict(name='stulpen', fertig=True, form=[('j_stiefel_form', 'stulpen')], fein=[('j_stiefel', 'stulpe_l'), ('j_stiefel', 'stulpe_r')], nah=208, stuecke=4, bild=0.9, gewichte=T.nur_schienbein, kaefig=0.006),
        dict(name='umhang', fertig=True, form=[('j_umhang_form', 'umhang')], fein=[('j_umhang', 'umhang')], nah=290, stuecke=3, kaefig=0.016, anpassen=umhang_luftig, gewichte=umhang_gewichte, umgebung=['pelz']),
        dict(name='pelz', fertig=True, form=[('j_umhang_form', 'pelz')], fein=[('j_umhang', 'pelz')], nah=150, stuecke=3, kaefig=0.010, knochen='brust', umgebung=[]),
        dict(name='armbrust', fertig=True, form=[('j_armbrust_form', 'armbrust')], fein=[('j_armbrust', 'armbrust')], nah=260, stuecke=8, knochen='werkzeug_r', kaefig=0.005, bild=0.9, umgebung=[]),
        dict(name='bolzen', fertig=True, form=[('j_armbrust_form', 'bolzen_nah')], fein=[('j_bolzen', 'bolzen')], nah=26, stuecke=4, knochen='werkzeug_l', kaefig=0.004, bild=0.8, umgebung=[]),
        dict(name='reh', fertig=True, form=[('j_reh_form', 'reh_nah')], fein=[('j_reh', 'reh'), ('j_reh', 'laufstrick')], nah=740, stuecke=14, knochen='last', kaefig=0.010, bild=0.55, umgebung=[]),
    ]


# --- Bewegungen ---
def bewegungen(arm, so):
    import bewegungen as be
    import alltag_bewegung as ab
    from lib import bewegung as bw
    from lib.bewegung import dreh, verlauf
    rig = bw.Rig(arm)
    G = be.griffe(rig)
    _G.update(G)
    Neu = ab.neu(G)
    p0, u0, links0, oben0 = _handrahmen()
    B = []

    def vorderhand(b, weg=0.125, tief=0.004, dreh_=0.0, finger=6, zusatz=None):
        """Linke Hand trägt die Säule von unten: Handfläche nach oben, Finger umfassen sie von links."""
        f = {}
        for ph, w in (weg.items() if isinstance(weg, dict) else {0.0: weg}.items()):
            f[ph] = (p0 + u0 * w - oben0 * tief, u0 * 0.94 + links0 * 0.34, links0 * -0.80 + oben0 * 0.45)
        b.werkzeug('l', f, pol=(1.0, 0.35, -0.55), ruhe=G['l'], an='werkzeug_r', verteilt=0.7)
        b.faust('l', {0.0: finger})

    def mantel(b, neigen=4.0, mitdrehen=0.85):
        b.frei('gehaenge', ab.haengend((0, 0.090, 0.720), 'brust', neigen, mitdrehen))

    def bolzen_auf(ph, D, H, r):
        i = r.nr['werkzeug_l']
        return D[r.nr['werkzeug_r']], r.punkt(D, H, 'werkzeug_r', r.kopf[i])
    rechts = dict(pol=(0.75, 0.6, -0.75), ruhe=G['r'])

    # --- stehen: Armbrust schräg vor dem Leib, Gewicht auf einem Bein, lauscht und schaut in die Ferne ---
    b = Neu(rig, 'stehen', 6.4)
    b.pose(0.00, {'huefte': (-0.026, 0.004, -0.010)}, huefte=(1, -6, 4.6), bauch=(1, 1, -3.0), brust=(1.0, 2, -3), hals=(0, 3, 0), kopf=(3, 4, 1), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.15, {'huefte': (-0.028, 0.005, -0.0095)}, huefte=(1, -6, 4.8), bauch=(0, 2, -3.2), brust=(-1.8, 5, -3), hals=(-1, 12, 0), kopf=(-1, 22, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.32, {'huefte': (-0.025, 0.004, -0.0105)}, huefte=(1, -5, 4.2), bauch=(1, 3, -2.8), brust=(1.0, 6, -2.8), hals=(0, 14, 0), kopf=(-2, 27, -2), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.48, {'huefte': (-0.012, 0.002, -0.0100)}, huefte=(1, -3, 1.8), bauch=(0, 0, -1.2), brust=(-1.6, 1, -1.6), hals=(0, 0, 0), kopf=(2, 1, 0), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    b.pose(0.64, {'huefte': (-0.006, 0.001, -0.0110)}, huefte=(1, -2, 0.8), bauch=(1, -2, -0.6), brust=(1.0, -2, -0.8), hals=(-1, -11, 0), kopf=(-2, -21, 2), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.80, {'huefte': (-0.010, 0.002, -0.0100)}, huefte=(1, -3, 1.6), bauch=(0, -2, -1.2), brust=(-1.6, -2, -1.4), hals=(0, -9, 0), kopf=(4, -14, 1), schulter_l=(0, 0, -2.5), schulter_r=(0, 0, 2.5))
    z = zeigen((0.13, -0.96, -0.14), (0.72, 0.0, 0.70))          # Rechte trägt die Armbrust locker neben dem Schenkel, die Linke steckt am Gürtel
    b.werkzeug('r', {0.0: ((-0.232, -0.050, 0.508), *z), 0.15: ((-0.234, -0.052, 0.512), *z), 0.32: ((-0.230, -0.050, 0.508), *z), 0.64: ((-0.222, -0.052, 0.507), *z)}, **rechts)
    b.werkzeug('l', {0.0: be.HUEFTHAND}, pol=(1.0, 0.8, 0.0), ruhe=G['l'], an='huefte')
    b.faust('l', {0.0: 14})
    be.beine(b, rig, bw.standbahn(rig, 'l', dx=-0.030, dy=-0.050, aussen=18), bw.standbahn(rig, 'r', dx=-0.064, dy=0.018, aussen=10))
    mantel(b, lambda ph: 5.0 + 1.2 * np.sin(2 * np.pi * ph * 2))
    b.frei('werkzeug_l', bolzen_auf)
    B.append(b)
    # --- gehen: ruhiger, weiter Schritt über Land; die Armbrust hängt in der rechten Hand, der linke Arm schwingt ---
    W = 0.78
    b = Neu(rig, 'gehen', 1.10, W)
    b.halbschritt(0.0, {'huefte': (0, 0, -0.018)}, huefte=(5, -5, 1.0), bauch=(1, 3, 0), brust=(4, 6, -0.6), hals=(-3, -2, 0), kopf=(-5, -2, 0))
    b.halbschritt(0.14, {'huefte': (0.010, 0, -0.014)}, huefte=(6, -3, -3.0), bauch=(1, 2, 2.0), brust=(5, 4, 1.6), hals=(-4, -1.5, 0), kopf=(-5, -1, 0))
    b.halbschritt(0.30, {'huefte': (0.013, 0, 0.002)}, huefte=(4, 2, -2.4), bauch=(1, -1, 2.0), brust=(3, -2, 1.6), hals=(-2, 1, 0), kopf=(-5, 0.5, 0))
    z = zeigen((0.10, -0.97, -0.20), (0.72, 0.0, 0.70))
    zv, zh_ = zeigen((0.10, -0.98, -0.08), (0.72, 0.0, 0.70)), zeigen((0.12, -0.94, -0.30), (0.72, 0.0, 0.70))
    b.werkzeug('r', {0.0: ((-0.226, -0.100, 0.520), *zv), 0.25: ((-0.228, -0.045, 0.502), *z), 0.5: ((-0.228, 0.010, 0.510), *zh_), 0.75: ((-0.228, -0.045, 0.502), *z)}, **rechts)
    for ph, a, u, h in ((0.0, -20, -14, -4), (0.25, 4, -4, 0), (0.5, 24, 14, 6), (0.75, 4, 2, 2)):
        b.pose(ph, oberarm_l=(a, 0, 29), unterarm_l=(u, 0, 0), hand_l=(h, 0, 0), schulter_l=(0, 4 if ph == 0 else -4 if ph == 0.5 else 0, 0))
    be.gang(b, rig, so, W, spur=0.046, stand=0.62, hub=0.042)
    mantel(b, lambda ph: 13.0 + 2.5 * np.sin(2 * np.pi * ph * 2 + 1.0))
    b.frei('werkzeug_l', bolzen_auf)
    B.append(b)
    # --- pirschen: geduckt, Knie gebeugt, jeder Fuß setzt erst mit dem Ballen tastend auf; Armbrust schussbereit ---
    W = 0.50
    b = Neu(rig, 'pirschen', 1.80, W)
    b.halbschritt(0.00, {'huefte': (0, 0.012, -0.074)}, huefte=(17, -6, 0.8), bauch=(8, 1, 0), brust=(9, 3, -0.5), hals=(-10, -1, 0), kopf=(-20, 0, 0))
    b.halbschritt(0.16, {'huefte': (0.012, 0.012, -0.082)}, huefte=(18, -3, -2.6), bauch=(8, 1, 1.5), brust=(10, 2, 0.8), hals=(-11, -1, 0), kopf=(-20, 0, 0))
    b.halbschritt(0.34, {'huefte': (0.015, 0.012, -0.066)}, huefte=(16, 2, -2.4), bauch=(8, -1, 1.5), brust=(9, -1, 0.8), hals=(-10, 0, 0), kopf=(-19, 0, 0))

    def wenden(ph, R, t):               # Oberkörper leicht nach rechts gedreht, Kopf bleibt geradeaus und sucht langsam
        s = 7 * np.sin(2 * np.pi * ph)
        for k, w in (('bauch', -7), ('brust', -11), ('hals', 8 + s * 0.4), ('kopf', 9 + s)):
            R[rig.nr[k]] = R[rig.nr[k]] @ dreh(0, w, 0)
    b.zusatz.append(wenden)
    z = zeigen((0.26, -0.93, -0.24), (0.05, -0.20, 0.97))
    b.werkzeug('r', {0.0: ((-0.100, -0.265, 0.590), *z), 0.16: ((-0.098, -0.267, 0.580), *z), 0.5: ((-0.104, -0.262, 0.590), *z), 0.66: ((-0.106, -0.265, 0.580), *z)}, **rechts)
    vorderhand(b, 0.112)
    be.gang(b, rig, so, W, spur=0.050, stand=0.68, hub=0.050, mitte=0.012, auftritt=-5, abdruck=34)
    mantel(b, lambda ph: 25.0 + 3.0 * np.sin(2 * np.pi * ph * 2 + 1.0))
    b.frei('werkzeug_l', bolzen_auf)
    B.append(b)
    # --- zielen_schiessen: anlegen, ruhig zielen, Schuss mit Rückstoß, absetzen, Bolzen nachlegen ---
    SCHUSS = 0.46
    b = Neu(rig, 'zielen_schiessen', 3.6)
    b.extra = dict(treffer=round(SCHUSS * b.dauer, 3))
    b.drehmitte = dict(r=110, l=-90)
    b.weich = False
    fertig_ = zeigen((0.30, -0.90, -0.30), (0.05, -0.30, 0.95))
    ziel = zeigen((0.02, -1.0, 0.015), (0.0, 0.0, 1.0))
    laden = zeigen((0.36, -0.76, -0.54), (-0.05, -0.55, 0.83))
    ruck = zeigen((0.02, -1.0, 0.075), (0.0, 0.06, 1.0))
    P = {
        0.00: ((-0.112, -0.190, 0.600), *fertig_),
        0.07: ((-0.110, -0.200, 0.625), *fertig_),
        0.21: ((-0.066, -0.172, 0.836), *ziel),
        0.30: ((-0.064, -0.168, 0.842), *ziel),
        SCHUSS: ((-0.064, -0.168, 0.8425), *ziel),
        SCHUSS + 0.012: ((-0.064, -0.150, 0.850), *ruck),
        SCHUSS + 0.05: ((-0.064, -0.162, 0.845), *zeigen((0.02, -1.0, 0.03), (0, 0, 1.0))),
        0.60: ((-0.070, -0.176, 0.828), *zeigen((0.03, -1.0, -0.02), (0, 0, 1.0))),
        0.70: ((-0.108, -0.178, 0.640), *laden),
        0.86: ((-0.108, -0.176, 0.630), *laden),
        0.95: ((-0.112, -0.188, 0.602), *fertig_),
    }
    b.werkzeug('r', P, pol=(1.0, 0.45, -0.35), ruhe=G['r'])
    ST = {'huefte': (0.004, 0.012, -0.034)}
    b.pose(0.00, ST, huefte=(4, -16, 0), bauch=(3, -5, 0), brust=(4, -8, 0), hals=(-2, 11, 0), kopf=(-1, 16, 0), schulter_l=(0, 0, 0), schulter_r=(0, 0, 0))
    b.pose(0.21, {'huefte': (0.008, -0.004, -0.032)}, huefte=(3, -26, 0), bauch=(3, -9, 0), brust=(4, -13, -2), hals=(4, 20, 3), kopf=(8, 27, 9), schulter_l=(0, -8, 0), schulter_r=(0, 4, 4))
    b.pose(0.33, {'huefte': (0.009, -0.006, -0.034)}, huefte=(3, -26, 0), bauch=(3, -9, 0), brust=(3, -13, -2), hals=(5, 20, 3), kopf=(9, 27, 10), schulter_l=(0, -8, 0), schulter_r=(0, 4, 4))
    b.pose(SCHUSS, {'huefte': (0.009, -0.006, -0.035)}, huefte=(3, -26, 0), bauch=(3, -9, 0), brust=(4, -13, -2), hals=(5, 20, 3), kopf=(9, 27, 10), schulter_l=(0, -8, 0), schulter_r=(0, 4, 4))
    b.pose(SCHUSS + 0.016, {'huefte': (0.007, 0.004, -0.034)}, huefte=(1, -27, 0), bauch=(1, -10, 0), brust=(0, -15, -2), hals=(5, 21, 3), kopf=(8, 28, 9), schulter_l=(0, -6, 0), schulter_r=(0, 12, 5))
    b.pose(0.54, {'huefte': (0.008, -0.003, -0.034)}, huefte=(3, -26, 0), bauch=(2, -9, 0), brust=(3, -13, -2), hals=(3, 19, 1), kopf=(3, 25, 4), schulter_l=(0, -8, 0), schulter_r=(0, 4, 3))
    b.pose(0.62, {'huefte': (0.007, 0.000, -0.034)}, huefte=(3, -24, 0), bauch=(2, -8, 0), brust=(2, -12, -1), hals=(0, 18, 0), kopf=(-3, 24, 0), schulter_l=(0, -6, 0), schulter_r=(0, 3, 2))
    b.pose(0.74, {'huefte': (0.003, 0.012, -0.036)}, huefte=(5, -17, 0), bauch=(5, -5, 0), brust=(7, -8, 0), hals=(9, 8, 0), kopf=(16, 9, 2), schulter_l=(0, -4, 0), schulter_r=(0, 0, 0))
    b.pose(0.88, {'huefte': (0.003, 0.013, -0.035)}, huefte=(5, -16, 0), bauch=(4, -5, 0), brust=(6, -8, 0), hals=(7, 9, 0), kopf=(12, 12, 1), schulter_l=(0, -2, 0), schulter_r=(0, 0, 0))
    # linke Hand: trägt vorn; beim Nachladen holt sie einen Bolzen aus dem Köcher und legt ihn auf
    v = lambda w, t=0.004: (p0 + u0 * w - oben0 * t, u0 * 0.94 + links0 * 0.34, links0 * -0.80 + oben0 * 0.45)  # noqa: E731
    auf = lambda w, h, s: (p0 + u0 * w + oben0 * h + links0 * s, u0 * 0.90 - oben0 * 0.10 + links0 * 0.40, links0 * -0.75 - oben0 * 0.65)  # noqa: E731
    b.werkzeug('l', {0.0: v(0.118), 0.21: v(0.112), 0.60: v(0.112), 0.66: v(0.118), 0.715: auf(0.105, 0.045, 0.070), 0.77: auf(0.100, 0.050, 0.025), 0.82: auf(0.085, 0.034, 0.010), 0.86: auf(0.100, 0.050, 0.050), 0.93: v(0.120)}, pol=(1.0, 0.3, -0.7), ruhe=G['l'], an='werkzeug_r', verteilt=0.7)
    b.faust('l', {0.0: 6, 0.64: 6, 0.69: 26, 0.75: 2, 0.82: 2, 0.85: 24, 0.92: 6})
    b.faust('r', {0.0: 0, 0.40: 0, SCHUSS: -8, 0.52: 0})
    be.beine(b, rig, bw.standbahn(rig, 'l', dx=-0.030, dy=-0.105, aussen=6), bw.standbahn(rig, 'r', dx=-0.020, dy=0.095, aussen=42))
    mantel(b, lambda ph: 6.5 + 3.5 * np.exp(-((ph - SCHUSS - 0.05) / 0.03) ** 2) - 2.0 * np.exp(-((ph - 0.24) / 0.05) ** 2), 0.7)

    def bolzen_flug(ph, D, H, r):
        i = r.nr['werkzeug_l']
        S, X = bolzen_auf(ph, D, H, r)
        if SCHUSS < ph < 0.70:
            X = np.array(b._start[1]) + b._start[0] @ np.asarray(u0) * min((ph - SCHUSS) * b.dauer * 26, 6.0)
            S = b._start[0]
        elif ph <= SCHUSS:
            b._start = (S, X)
        elif ph < 0.835:                   # neuer Bolzen kommt mit der linken Hand
            w = r.punkt(D, H, 'hand_l', G['l'][0])
            m = r.punkt(D, H, 'werkzeug_r', p0 + u0 * 0.085 + oben0 * 0.030)
            X = X + (w - m) * (1 - be.bw_weich(ph, 0.80, 0.832))
        return S, X
    b.frei('werkzeug_l', bolzen_flug)
    b.groesse = {'werkzeug_l': ab.stufe((0, 1), (SCHUSS + 0.066, 1), (SCHUSS + 0.075, 0.001), (0.742, 0.001), (0.748, 1), (1, 1))}      # wächst in einem Bild, sonst wandert er dabei
    R, t = b.rechne()[round(SCHUSS * b.bilder)]
    D, H = rig.rechne(R, t)
    q = rig.punkt(D, H, 'werkzeug_r', in_die_hand(np.array([[0, 0.24, 0.020]]))[0])
    b.extra['trefferpunkt'] = [round(float(q[0]), 3), round(float(q[2]), 3), round(float(-q[1]), 3)]
    B.append(b)
    # --- tragen: Reh über den Schultern, beide Fäuste halten die Läufe, schwerer Schritt ---
    W = 0.66
    b = Neu(rig, 'tragen', 1.24, W)
    b.halbschritt(0.0, {'huefte': (0, 0, -0.028)}, huefte=(9, -5, 1.0), bauch=(5, 2.5, 0), brust=(6, 4, 0), hals=(2, -1, 0), kopf=(-11, -1, 0))
    b.halbschritt(0.14, {'huefte': (0.012, 0, -0.030)}, huefte=(11, -3, -3.2), bauch=(5, 2, 2), brust=(7, 3, 1.4), hals=(2, -1, 0), kopf=(-12, 0, 0))
    b.halbschritt(0.30, {'huefte': (0.016, 0, -0.008)}, huefte=(8, 1.5, -2.6), bauch=(5, -1, 2), brust=(6, -1, 1.2), hals=(2, 0, 0), kopf=(-11, 0, 0))
    for s, x in (('l', 1), ('r', -1)):
        b.werkzeug(s, {0.0: (HALT[s], (x * -0.18, 0.12, 0.97), (x * -0.62, 0.74, -0.10))}, pol=(0.55, 0.0, -1.0), ruhe=G[s], an='brust', verteilt=0.7)
        b.faust(s, {0.0: -4})
    be.gang(b, rig, so, W, spur=0.054, stand=0.65, hub=0.036)
    mantel(b, lambda ph: 19.0 + 2.5 * np.sin(2 * np.pi * ph * 2 + 1.0))
    B.append(b)
    return B


def meta():
    s = ['stehen', 'gehen', 'pirschen', 'zielen_schiessen']
    return dict(grenze_dreiecke=6500, teile=dict(armbrust=s, bolzen=s, reh=['tragen']))      # nie alles zugleich zu sehen: Reh oder Armbrust
