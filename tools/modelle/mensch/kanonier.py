"""Kanonier: Tuch um den Kopf, roter Vollbart, Leinenhemd mit hochgekrempelten Ärmeln, offene Lederweste, Leibbinde; Ladestock und
Luntenstock. Hemd, Weste, Hose und Schuhe haben den Schnitt des Holzfällers, sind aber neu gefärbt und besetzt. Gebaut von schuetzen.py."""
from schuetzen_kleider import *
import bpy
import teile as T

KZ = 'n'
FARBE = dict(weste='#4d2f1c', hose='#4f4a40', strumpf='#7d7361', beutel='#5a3a20')
LAGE_R = formen.drehung('x', -10)


def _c():
    return K.kopfmass()[0]([0, -0.022, 0.9560])


def unterm_hut():
    tab = ([-0.045, -0.020, 0.010, 0.036, 0.058], [1.28, 0.94, 0.90, 0.80, 0.62])
    return LAGE_R, _c(), lambda z, y: np.where(z > tab[0][0], np.interp(z, *tab), 9.0), 0.052


def _tuchrand(w):
    """Unterkante des Kopftuchs, Höhe über der Tuch-Mitte (w = 0 vorn, π hinten)."""
    a = np.abs(np.angle(np.exp(1j * w)))
    return np.interp(a, [0, 0.5, 1.0, 1.45, 2.0, 2.6, np.pi], [-0.006, -0.0065, -0.0085, -0.0105, -0.022, -0.034, -0.038])


def kopftuch():
    """Tuch, eng um den Schädel gelegt und im Nacken geknotet: Falten laufen zum Knoten, zwei Zipfel hängen herab."""
    hin, her = K.kopfmass()
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    c = _c()
    n, m = 260, 70
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    G = np.zeros((m, n, 3))
    R = np.zeros((m, n))
    ze = _tuchrand(w)
    zs = np.linspace(0, 1, m)
    D = np.zeros((m, n, 3))
    # Richtungen von einem Punkt in der Schädelmitte: vom Rand (steil nach unten) bis zum Scheitel
    M = np.array([0, 0.006, -0.012])
    for j, t in enumerate(zs):
        ho = ze + (0.078 - ze) * np.sin(t * np.pi / 2) ** 1.05
        br = np.cos(t * np.pi / 2 * 0.985)
        P = np.stack([np.sin(w) * 0.062 * br, -np.cos(w) * 0.078 * br, ho], 1) - M
        D[j] = P / np.linalg.norm(P, axis=1)[:, None]
    W0 = (c + (M * K.KOPF) @ LAGE_R.T)
    Dw = D @ LAGE_R.T
    d = strahl(ko, (W0 + Dw.reshape(-1, 3) * 0.16), -Dw.reshape(-1, 3), 0.16)
    R = 0.16 - np.nan_to_num(d, nan=0.09).reshape(m, n)
    # Ohren zählen nicht: nur sanfte Übergänge
    from scipy.ndimage import gaussian_filter, minimum_filter
    R = gaussian_filter(np.minimum(R, gaussian_filter(minimum_filter(R, (5, 25), mode=('nearest', 'wrap')), (3, 10), mode=('nearest', 'wrap')) + 0.0035), (2, 3), mode=('nearest', 'wrap'))
    a = np.angle(np.exp(1j * (w - np.pi)))                     # 0 = am Knoten
    tt = zs[:, None]
    zug = np.exp(-(a / 1.5) ** 2)[None]
    falt = 0.0042 * zug * (1 - 0.6 * tt) * np.sin(tt * 16 + np.abs(a)[None] * 5.0 + 0.6) ** 2 + 0.0022 * np.sin(a[None] * 7 + tt * 5 + 1.0) * (1 - tt) ** 0.5 * np.exp(-((tt - 0.35) / 0.4) ** 2)
    quer = 0.0024 * np.sin(tt * 26 + 1.2 * np.sin(w * 2)[None]) * np.exp(-(tt / 0.22) ** 2)            # Falten am Rand entlang
    pol = 1 - sk.weich(tt, 0.80, 1.0)
    r = R + 0.0080 + (falt + quer) * pol
    G = W0 + Dw * r[..., None]
    # Rand umgeschlagen
    innen = [W0 + Dw[0] * (r[0] - q)[:, None] + np.array([0, 0, 1.0]) * h for q, h in ((0.0005, -0.0022), (0.0030, -0.0026), (0.0046, 0.0004), (0.0050, 0.008))][::-1]
    o = formen.ringe('kopftuch', np.concatenate([np.array(innen), G]), True, False)
    formen.aussen_richten(o)
    f = 4
    sp = lambda k: np.linspace(0, n, k, endpoint=False).astype(int)  # noqa: E731
    form = ringnetz([*[(szene.punkte(o)[(f + z) * n + sp(k)]) for z, k in ((69, 8), (58, 16), (44, 22), (30, 26), (18, 28), (8, 28), (0, 28))], szene.punkte(o)[1 * n + sp(28)]], (True, False), 'kopftuch')
    fern = raster(o, n, (1, f + 10, f + 34, f + 56), sp(9), (False, True), 'kopftuch_fern')
    # Knoten und Zipfel
    p = G[3, n // 2]
    nn = np.array([0, 1.0, -0.15])
    nn /= np.linalg.norm(nn)
    kno = formen.vereinen(formen.ellipsoid(p + nn * 0.007, (0.0135, 0.010, 0.0105)), formen.ellipsoid(p + nn * 0.006 + [0.012, 0, 0.001], (0.008, 0.007, 0.009)), formen.ellipsoid(p + nn * 0.006 + [-0.012, 0, 0.001], (0.008, 0.007, 0.009)), weich=0.006).netz('knoten', 0.0011)
    Pk = szene.punkte(kno)
    dk = Pk - p
    sk.verschieben(kno, 0.0020 * np.sin(dk @ np.array([420.0, 60, 260]) + 1.8 * np.sin(dk @ np.array([-120.0, 110, 220]))))
    stoff, lf = [o, kno], [netz.verkleinern(szene.kopie(kno, 'knoten'), 40, entspannen=0)]
    ff = []
    for e, (sx, lang) in enumerate(((1, 0.078), (-1, 0.062))):
        nu, nv = 31, 44
        u, v = np.linspace(-1, 1, nu), np.linspace(0, 1, nv)
        Z = np.zeros((nv, nu, 3))
        for j, vv in enumerate(v):
            br = 0.0195 * (0.30 + 0.9 * vv ** 0.7) * (1 - 0.75 * max(vv - 0.62, 0) / 0.38)
            Z[j] = p + nn * (0.008 + 0.014 * np.sin(vv * 2.2)) + np.outer(u * br + sx * (0.006 + 0.022 * vv), [1, 0, 0]) + np.outer(0.0045 * np.sin(u * 4 + e), nn) + np.array([0, 0, -1.0]) * (0.002 + lang * vv - 0.010 * abs(1) * vv * (u * sx))[:, None]
        z_ = formen.ringe('zipfel', Z, um=False)
        sk.anlegen(z_, holen('a_weste_roh')['weste'], 0.010)
        if szene.normalen(z_).mean(0) @ nn < 0:
            z_.data.flip_normals()
        lf.append(raster(z_, nu, (0, 14, 28, 43), (0, 10, 20, 30), name='zipfel', offen=True))
        ff.append(raster(z_, nu, (0, 43), (0, 30), name='zipfel', offen=True))
        for q in (lf[-1], ff[-1]):
            if szene.normalen(q).mean(0) @ nn < 0:
                q.data.flip_normals()
        fein(z_, 2)
        sk.verschieben(z_, sk.knitter(szene.punkte(z_), 26, 0.0010, 8) + saumkante(rand_abstand(z_), 0.0040, 0.0009, 0.0006))
        sk.dicke(z_, 0.0013)
        stoff.append(z_)
    fein(o, 1)
    P = szene.punkte(o)
    sk.verschieben(o, sk.knitter(P, 26, 0.0013, 3) + 0.0005 * sk.rauschen(P, 70, 2, 1))
    q = zusammen('kopftuch', *stoff)
    P = szene.punkte(q)
    szene.merkmal(q, 'fleck', 0.22 * (0.5 + 0.5 * sk.rauschen(P, 24, 2, 8)).clip(0, 1))
    material.zuweisen(q, material.leinen(BUNT, 'kopftuchleinen', 0.8, 0.05))
    sichern('n_kopftuch_form', form, zusammen('zipfel', *lf), zusammen('kopftuch_fern', fern, *ff))
    sichern('n_kopftuch', q)


def weste():
    """Schwere Lederweste, fleckig von Ruß und Fett, mit Schnürung aus Riemen statt Knöpfen."""
    L = holen('a_weste')
    o = L['weste']
    P = szene.punkte(o)
    szene.merkmal(o, 'fleck', 0.30 * sk.maske_kugel(P, (0.05, -0.10, 0.66), 0.07) + 0.25 * (0.5 + 0.5 * sk.rauschen(P, 11, 3, 4)).clip(0, 1))
    szene.merkmal(o, 'tonung', np.ones((len(P), 3)) * (1 - 0.30 * sk.weich(sk.rauschen(P, 15, 3, 7), 0.15, 0.55))[:, None])
    sk.verschieben(o, 0.0014 * (sk.grate(P, 26, 2, 5) - 0.4))
    m = material.leder(FARBE['weste'], 'westenleder', schmutz=0.3, glanz=0.45)
    for n in ('weste', 'klappe_l', 'klappe_r'):
        material.zuweisen(L[n], m)
    material.zuweisen(L['zinnknoepfe'], material.messing('#8d7446', 'hornknoepfe'))
    sichern('n_weste', *[L[n] for n in ('weste', 'klappe_l', 'klappe_r', 'zinnknoepfe')])


def hose():
    L = holen('a_hose')
    m = material.wolle(FARBE['hose'], 'segeltuchhose', schmutz=0.45, muster=1.1)
    for n in ('hose', 'latz', 'bund_l', 'bund_r'):
        material.zuweisen(L[n], m)
    for n in ('bandschleife_l', 'bandschleife_r'):
        material.zuweisen(L[n], material.leinen('#8a7a58', 'kniebandleinen', 0.8, 0.3))
    sichern('n_hose', *[L[n] for n in ('hose', 'latz', 'hosenknopf', 'bund_l', 'bund_r', 'bandschleife_l', 'bandschleife_r')])
    o = holen('a_strumpf')['strumpf']
    material.zuweisen(o, material.wolle(FARBE['strumpf'], 'strumpfwolle', schmutz=0.45, muster=0.7))
    sichern('n_strumpf', o)


def binde():
    leibbinde('n', [holen('a_weste_roh')['weste'], holen('a_hose_roh')['hose']], 0.600, -1.05, 0.050, ((0.130, 0.050, -0.014, -0.25), (0.100, 0.044, 0.022, 0.30)), material.wolle(BUNT, 'bindentuch', schmutz=0.14, muster=0.7))


def beutel():
    """Kartuschtasche an der linken Hüfte: steifes Leder mit Klappe, daneben die Räumnadel am Riemen."""
    we, ho = holen('a_weste_roh')['weste'], holen('a_hose_roh')['hose']
    p, nn = strahl_punkt(we, [0.4, -0.012, 0.535], [-1.0, 0, 0])
    nn = nn * [1, 1, 0]
    nn /= np.linalg.norm(nn)
    q = np.cross(nn, [0, 0, 1.0])
    A = np.stack([q, nn, [0, 0, 1.0]], 1)
    c = p + nn * 0.022
    b = formen.quader((0, 0, 0), (0.036, 0.0165, 0.034), 0.007).netz('beutel', 0.0012)
    k = formen.quader((0, 0.0035, 0.012), (0.0385, 0.0185, 0.026), 0.007).minus(formen.quader((0, -0.004, -0.008), (0.05, 0.0190, 0.033), 0.003), 0.002).netz('klappe', 0.0012)
    P = szene.punkte(b)
    sk.verschieben(b, 0.0008 * sk.rauschen(P, 50, 3, 2))
    P = szene.punkte(k)
    rd = np.minimum(np.abs(P[:, 0]) - 0.0385, 0) + 0.0
    sk.verschieben(k, 0.0006 * sk.rauschen(P, 50, 3, 4) - 0.0012 * np.exp(-((np.abs(rd) - 0.0050) / 0.0009) ** 2) * (P[:, 1] > 0.018))
    kn = [knopf((x, 0.0220, -0.008), (0, 1, 0), 0.0042, 0.0045) for x in (-0.018, 0.018)]
    kn = zusammen('beutelknopf', *kn)
    ri = [riemen(formen.kurve(np.array([(x, -0.004, 0.026), (x, 0.002, 0.048), (x, -0.008, 0.070)]), 20), np.tile([0, 1.0, 0.1], (20, 1)), 0.014, 0.0030, 'halter', 0.2, 9) for x in (-0.022, 0.022)]
    ri = zusammen('halter', *ri)
    # Räumnadel: Messingdraht mit Öse, hängt an einem dünnen Riemen
    na = zusammen('nadel', sk.wulst(formen.kurve(np.array([(0.046, 0.006, 0.030), (0.047, 0.008, -0.010), (0.047, 0.007, -0.062)]), 40), 0.0017, False, 'draht'), sk.wulst(formen.ring((0.046, 0.006, 0.036), 0.0062, 0.0062, 30, (0, 1, 0), (0, 0, 1)), 0.0016, True, 'oese'))
    le = material.leder(FARBE['beutel'], 'taschenleder', schmutz=0.3)
    material.zuweisen(b, le)
    material.zuweisen(k, material.leder('#452a17', 'klappenleder', schmutz=0.25))
    material.zuweisen(ri, material.leder('#452a17', 'halterleder', schmutz=0.25))
    ms = material.messing('#a78546', 'taschenmessing')
    material.zuweisen(kn, ms)
    material.zuweisen(na, ms)
    lb = [formen.aussen_richten(formen.ringe('beutel', [formen.ring((0, y, z), rx, ry, 8, (0, 0, 1), (np.sin(np.pi / 8), np.cos(np.pi / 8), 0), 5.0) for z, rx, ry, y in ((-0.0345, 0.0345, 0.0150, 0), (-0.012, 0.0375, 0.0175, 0), (-0.011, 0.0400, 0.0225, 0), (0.030, 0.0400, 0.0220, 0), (0.039, 0.0350, 0.0160, 0))], True, True))]
    lb += [riemen(formen.kurve(np.array([(x, -0.004, 0.026), (x, 0.002, 0.048), (x, -0.008, 0.070)]), 4), np.tile([0, 1.0, 0.1], (4, 1)), 0.014, 0.0036, 'halter', 0.0, 2) for x in (-0.022, 0.022)]
    lb.append(roehre([(0.046, 0.006, 0.040), (0.047, 0.008, -0.010), (0.047, 0.007, -0.062)], 0.0021, 3, 'nadel'))
    form = zusammen('beutel', *lb)
    alle = [b, k, kn, ri, na]
    for o in [*alle, form]:
        szene.setze_punkte(o, szene.punkte(o) @ A.T + c)
    sichern('n_beutel_form', form)
    sichern('n_beutel', *alle)


# ---- Werkzeug ----
STOCK = (-0.640, 0.360)       # Wischer unten, Setzkopf oben, vom Griff aus
HOCH = -0.140                  # so viel liegt der Griff über der Mitte der Stange


def ladestock():
    """Ladestock des Geschützes: Eschenstange, oben hölzerner Setzkopf mit Messingring, unten Wischer aus Schaffell."""
    st = dreh_z([(-0.470, 0.0088), (-0.2, 0.0094), (0.0, 0.0096), (0.2, 0.0094), (0.470, 0.0090)], 40, name='stange')
    fein(st, 3)
    P = szene.punkte(st)
    sk.verschieben(st, 0.0006 * sk.rauschen(P * [1, 1, 0.4], 50, 2, 3))
    szene.merkmal(st, 'faser', P)
    szene.merkmal(st, 'tonung', np.ones((len(P), 3)) * (1 - 0.30 * sk.maske_band(P[:, 2], 0.04, 0.24, 0.05) - 0.35 * sk.weich(P[:, 2], 0.36, 0.48) - 0.3 * sk.weich(P[:, 2], -0.34, -0.42))[:, None])
    material.zuweisen(st, material.holz('#8f6b40', 'stockesche', 0.9, schmutz=0.15))
    ks = dreh_z([(0.436, 0.0095), (0.440, 0.0150), (0.446, 0.0195), (0.452, 0.0205), (0.494, 0.0212), (0.500, 0.0200), (0.501, 0.0010)], 48, name='setzkopf')
    fein(ks, 2)
    P = szene.punkte(ks)
    szene.merkmal(ks, 'faser', P)
    szene.merkmal(ks, 'tonung', np.ones((len(P), 3)) * (0.62 - 0.25 * sk.weich(P[:, 2], 0.485, 0.500))[:, None])
    material.zuweisen(ks, material.holz('#7b5734', 'kopfholz', 0.8))
    ri = zusammen('ring', dreh_z([(0.455, 0.0204), (0.4555, 0.0222), (0.4625, 0.0224), (0.463, 0.0206)], 48, name='ring', deckel=False), dreh_z([(-0.402, 0.0092), (-0.4015, 0.0108), (-0.392, 0.0106), (-0.3915, 0.0092)], 40, name='ring', deckel=False))
    material.zuweisen(ri, material.messing('#8d7446', 'stockmessing'))
    wi = dreh_z([(-0.500, 0.002), (-0.498, 0.012), (-0.488, 0.0215), (-0.470, 0.0240), (-0.425, 0.0238), (-0.408, 0.0200), (-0.401, 0.0100)], 64, name='wischer')
    fein(wi, 2)
    P = szene.punkte(wi)
    sk.verschieben(wi, 0.0034 * sk.rauschen(P, 130, 3, 2))
    szene.merkmal(wi, 'tonung', np.ones((len(P), 3)) * (0.40 + 0.25 * sk.rauschen(P, 40, 2, 4))[:, None])
    material.zuweisen(wi, material.vlies('#a89a80', 'wischerfell', 0.8, 0.5))
    nah = zusammen('ladestock_nah', dreh_z([(-0.405, 0.0092), (0.0, 0.0100), (0.440, 0.0092)], 7, name='stange', deckel=False), dreh_z([(0.436, 0.0095), (0.450, 0.0212), (0.496, 0.0218), (0.501, 0.0195)], 10, name='kopf'),
                  dreh_z([(-0.500, 0.0120), (-0.485, 0.0235), (-0.425, 0.0245), (-0.401, 0.0110)], 9, name='wischer'))
    fern = zusammen('ladestock_fern', dreh_z([(-0.41, 0.0115), (0.44, 0.0115)], 3, name='stange', deckel=False), dreh_z([(0.440, 0.021), (0.500, 0.021)], 4, name='kopf'), dreh_z([(-0.500, 0.023), (-0.405, 0.021)], 4, name='wischer'))
    alle = [st, ks, ri, wi]
    for o in [nah, fern, *alle]:
        szene.setze_punkte(o, szene.punkte(o) + [0, 0, HOCH])
    R, p = in_die_hand([nah, fern, *alle], 'r')
    sichern('n_ladestock_form', nah, fern)
    sichern('n_ladestock', *alle, R=R, p=p)


GLUT = (0.010, -0.004, 0.374)      # glimmendes Ende der Lunte, vom Griff aus
LUNTE_UNTEN = -0.470               # Eisenspitze


def lunte():
    """Luntenstock: Stock mit eiserner Klemme, darum gewickelte Lunte mit glimmendem Ende; unten eine Eisenspitze, damit man ihn beim
    Laden neben sich in den Boden stecken kann."""
    st = dreh_z([(-0.436, 0.0080), (-0.20, 0.0088), (0.0, 0.0092), (0.260, 0.0080)], 36, name='stock')
    fein(st, 3)
    P = szene.punkte(st)
    sk.verschieben(st, 0.0006 * sk.rauschen(P, 45, 2, 6))
    szene.merkmal(st, 'faser', P)
    szene.merkmal(st, 'tonung', np.ones((len(P), 3)) * (1 - 0.35 * sk.weich(P[:, 2], 0.16, 0.26) - 0.2 * sk.maske_band(P[:, 2], -0.05, 0.05, 0.03))[:, None])
    material.zuweisen(st, material.holz('#6f4c2c', 'luntenholz', 0.8, schmutz=0.1))
    ei = [dreh_z([(LUNTE_UNTEN, 0.0004), (-0.464, 0.0026), (-0.440, 0.0056), (-0.437, 0.0094), (-0.404, 0.0098), (-0.402, 0.0084)], 32, name='spitze'), dreh_z([(0.235, 0.0086), (0.237, 0.0104), (0.272, 0.0098), (0.284, 0.0048)], 32, name='tuelle')]
    for s in (1, -1):
        ei.append(formen.schlauch([(0, 0, 0.276), (0, s * 0.012, 0.290), (0, s * 0.015, 0.308), (0, s * 0.006, 0.326), (0, s * 0.0035, 0.338), (0, s * 0.010, 0.350)], [0.0042, 0.0038, 0.0034, 0.0030, 0.0030, 0.0022], 0.001).netz('klemme', 0.0009))
    e = zusammen('klemme', *ei)
    material.zuweisen(e, material.stahl('#5f5b55', 'luntenschloss', rost=0.4))
    t = np.linspace(0, 1, 420)
    wick = np.stack([np.cos(t * 2 * np.pi * 7.5) * 0.0122, np.sin(t * 2 * np.pi * 7.5) * 0.0122, 0.095 + 0.120 * t + 0.004 * np.sin(t * 9)], 1)
    hoch = formen.kurve(np.array([wick[-1], (-0.013, 0.004, 0.246), (-0.015, 0.006, 0.290), (-0.008, 0.003, 0.318), (0.0, 0.0, 0.336), (0.004, -0.002, 0.356), GLUT]), 130)
    fall = formen.kurve(np.array([(0.012, 0.030, 0.030), (0.018, 0.026, 0.052), (0.017, 0.010, 0.080), wick[0]]), 50)
    L = np.vstack([fall[:-1], wick, hoch[1:]])
    lu = seil(L, 0.0034, 0.011, 'lunte', 14)
    P = szene.punkte(lu)
    ab = np.linalg.norm(P - L[-1], axis=1)
    glut, asche = sk.weich(ab, 0.007, 0.001), sk.weich(ab, 0.022, 0.008)
    szene.merkmal(lu, 'tonung', (np.ones((len(P), 3)) * (1 - 0.75 * asche)[:, None]) * (1 - glut)[:, None] + glut[:, None] * [1.0, 0.22, 0.05])
    material.zuweisen(lu, material.leinen('#b39a68', 'luntenschnur', 0.5, 0.1))
    nah = zusammen('lunte_nah', dreh_z([(LUNTE_UNTEN, 0.0008), (-0.438, 0.0092), (0.092, 0.0096)], 6, name='stock', deckel=False), dreh_z([(0.090, 0.0100), (0.096, 0.0156), (0.214, 0.0156), (0.224, 0.0100)], 8, name='wicklung', deckel=False), dreh_z([(0.222, 0.0098), (0.274, 0.0100), (0.290, 0.0060)], 6, name='tuelle', deckel=False),
                  *[roehre([(0, 0, 0.276), (0, s * 0.015, 0.303), (0, s * 0.0045, 0.332), (0, s * 0.010, 0.350)], [0.0044, 0.0038, 0.0034, 0.0024], 4, 'klemme') for s in (1, -1)], roehre(hoch[[0, 34, 70, 100, 129]], 0.0040, 4, 'lunte'), roehre(fall[[0, 24, 49]], 0.0038, 4, 'ende'))
    fern = zusammen('lunte_fern', dreh_z([(LUNTE_UNTEN, 0.0060), (0.280, 0.0115)], 3, name='stock', deckel=False), dreh_z([(0.27, 0.0130), (0.372, 0.0070)], 3, name='kopf'))
    alle = [st, e, lu]
    R, p = in_die_hand([nah, fern, *alle], 'l')
    sichern('n_lunte_form', nah, fern)
    sichern('n_lunte', *alle, R=R, p=p, spitze=L[-1] @ R.T + p)


BAUEN = ['kopftuch', 'weste', 'hose', 'binde', 'beutel', 'ladestock', 'lunte']

# ---- leichte Fassung ----
EXTRA = dict(ladestock=30, lunte=20, binde=60, kopftuch=70)
FERN = 990
LOSE = ('ladestock', 'lunte')
NACHDRUECKEN = dict(nah=[('kopftuch', 'kopf', 0.005)], fern=[('binde', 'figur', 0.006), ('kopftuch', 'figur', 0.005)])
SCHICHT = [('binde', 'weste', 0.004), ('binde', 'hemd', 0.004), ('binde', 'hose', 0.004), ('weste', 'hemd', 0.003), ('weste', 'hose', 0.006), ('krempel_l', 'aermel_l', 0.0025), ('krempel_r', 'aermel_r', 0.0025), ('hose', 'struempfe', 0.004), ('schuhe', 'struempfe', 0.003),
           ('hemd', 'kopf', 0.004), ('kragen', 'kopf', 0.003), ('krempel_l', 'hand_l', 0.002), ('krempel_r', 'hand_r', 0.002)]


def unter_tuch(c):
    q = (c - _c()) @ LAGE_R / K.KOPF
    w = np.arctan2(q[:, 0] / 0.062, -q[:, 1] / 0.078)
    return q[:, 2] > _tuchrand(w) + 0.010


def binde_gewichte(P, W, namen):
    """Um die Taille wie der Gürtel des Holzfällers, die hängenden Enden schwingen mit dem rechten Schenkel."""
    k = (0.85 * sk.weich(P[:, 2], 0.570, 0.480))[:, None]
    Z = np.zeros_like(W)
    Z[:, namen.index('oberschenkel_r')] = 1
    return T.nur_taille(P, W, namen) * (1 - k) + Z * k


def TEILE():
    A = {t['name']: t for t in T.TEILE['arbeiter']}
    neu = lambda n, **w: {**A[n], **w}  # noqa: E731
    hand = dict(nah=280, umgebung=[])
    return [
        neu('kopf', fein=[('n_kopf', n) for n in ('kopf', 'haare', 'brauen', 'augapfel_l', 'augapfel_r')], weg=lambda c: unter_tuch(c) | T.unter_stoff(c), nah=1040),
        dict(name='kopftuch', fertig=True, form=[('n_kopftuch_form', 'kopftuch'), ('n_kopftuch_form', 'zipfel')], fein=[('n_kopftuch', 'kopftuch')], nah=470, stuecke=6, knochen='kopf', kaefig=0.007, umgebung=[]),
        neu('hand_l', fein=[('n_haende', 'hand_l'), ('n_haende', 'armhaar_l')], **hand), neu('hand_r', fein=[('n_haende', 'hand_r'), ('n_haende', 'armhaar_r')], **hand),
        A['hemd'], A['aermel_l'], A['aermel_r'], A['krempel_l'], A['krempel_r'], A['kragen'],
        neu('weste', fein=[('n_weste', n) for n in ('weste', 'zinnknoepfe', 'klappe_l', 'klappe_r')]),
        neu('hose', fein=[('n_hose', n) for n in ('hose', 'latz', 'hosenknopf', 'bund_l', 'bund_r', 'bandschleife_l', 'bandschleife_r')]),
        neu('struempfe', fein=[('n_strumpf', 'strumpf')]), A['schuhe'],
        dict(name='binde', fertig=True, form=[('n_binde_form', 'binde')], fein=[('n_binde', 'binde'), ('n_binde', 'fransen')], nah=280, stuecke=6, weit=0.04, gewichte=binde_gewichte, kaefig=0.007, umgebung=[]),
        dict(name='beutel', fertig=True, form=[('n_beutel_form', 'beutel')], fein=[('n_beutel', n) for n in ('beutel', 'klappe', 'beutelknopf', 'halter', 'nadel')], nah=110, stuecke=8, gewichte=T.nur_taille, kaefig=0.005, umgebung=[]),
        dict(name='ladestock', fertig=True, form=[('n_ladestock_form', 'ladestock_nah')], fein=[('n_ladestock', n) for n in ('stange', 'setzkopf', 'ring', 'wischer')], nah=170, stuecke=6, knochen='werkzeug_r', kaefig=0.005, bild=0.8, umgebung=[]),
        dict(name='lunte', fertig=True, form=[('n_lunte_form', 'lunte_nah')], fein=[('n_lunte', n) for n in ('stock', 'klemme', 'lunte')], nah=170, stuecke=6, knochen='werkzeug_l', kaefig=0.004, bild=0.8, umgebung=[]),
    ]


BESITZER = ('kopftuch', 'binde')


def bewegungen(arm, so):
    import schuetzen_bewegungen as B
    return B.kanonier(arm, so)


def meta():
    import schuetzen_bewegungen as B
    return B.meta_kanonier()
