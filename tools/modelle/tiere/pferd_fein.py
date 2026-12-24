"""Das Pferd in voller Feinheit: Fell, Abzeichen, Hufe, Augen, Mähne und Schweif, Sattel, Schabracke, Zaumzeug.
Das Fell wird hell und fast grau gebacken; die Farbe (Brauner, Rappe, Fuchs, Schimmel) kommt im Spiel dazu (tierfarben.ts)."""
from pferd import *
from malen import *

HELL, WARM, GRAU, DUNKEL = F('#d6d0c6'), F('#b9b0a2'), F('#8f8880'), F('#4a4440')
LEDER, LEDER_D, MESSING, EISEN, BORTE, TUCH = F('#5a341b'), F('#321d11'), F('#b88d45'), F('#85878a'), F('#d9c08a'), F('#d8d4cc')


def _haut_malen(o, form, hufe=False):
    W = szene.punkte(o) / CM
    P = W * np.where(W[:, :1] < 0, -1, 1) ** np.array([1, 0, 0])
    q = K.lokal(P)
    x, u, w = P[:, 0], q[:, 1], q[:, 2]
    y, z = P[:, 1], P[:, 2]
    FA = wuchs(P, K, 88)
    st = strich(FA)
    kopf = weich(u, -3, 3) * (y < -108)
    # Falten: Kehle, Vorderbug, Kniefalte
    h = 0.05 * st + 0.10 * sk.rauschen(P, (0.06, 0.12, 0.06), 2, 4)
    h += 0.10 * np.sin((u + 0.35 * w) * 2.1) * weich(np.hypot((u - 5) / 5, (w + 22) / 6), 1, 0.2) * (y < -95)
    h += 0.035 * np.sin(np.hypot(u - AUGE[1], w - AUGE[2]) * 3.8) * weich(np.hypot(u - AUGE[1], w - AUGE[2]), 5.6, 4.2) * weich(np.hypot(u - AUGE[1], w - AUGE[2]), 2.7, 3.3) * (x > 5)
    h += 0.04 * np.sin(u * 4.6 + 1.5 * np.sin(x * 1.3)) * weich(u, 46, 50) * weich(w, -9.5, -7.5)
    # feine Adern an Unterarm, Bauch und Gesicht
    ad = lambda L, b: weich(sk.linie_abstand(P, np.array(L, float))[0], b, b * 0.3)  # noqa: E731
    h += 0.16 * ad([(27, -26, 92), (29, -10, 88), (29, 4, 89), (26, 14, 93)], 0.9) + 0.16 * ad([(17, -58, 82), (16, -56, 70), (15, -53, 58)], 0.7) + 0.16 * ad([(18, 47, 86), (16, 55, 76), (15, 62, 66)], 0.7)
    sk.verschieben(o, h * CM)
    A = np.tile(HELL, (len(P), 1))
    A = misch(A, 0.30 + 0.45 * sk.rauschen(P, 0.035, 3, 5), WARM)
    # Apfelung: helle, dunkel umrandete Tupfen auf Rippen und Kruppe
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(3)
    sa = rng.uniform((-60, 80), (85, 160), (900, 2))
    d2 = cKDTree(sa).query(np.stack([y + 1.2 * sk.rauschen(P, 0.12, 2, 11), z + 1.2 * sk.rauschen(P, 0.12, 2, 12)], 1), k=2)[0]
    apf = weich(d2[:, 1] - d2[:, 0], 2.4, 0.2) * weich(z, 92, 112) * weich(y, -62, -40) * weich(x, 2, 9)
    A = misch(A, 0.16 * apf, GRAU)
    A = A * (1 + 0.10 * st + 0.16 * sk.rauschen(P, 0.022, 2, 61))[:, None]
    A = misch(A, 0.30 * weich(z + 5 * sk.rauschen(P, 0.05, 2, 62), 138, 158) * weich(y, -100, -60), GRAU)         # Rücken und Kruppe dunkler
    # Bauch, Flanken, Leisten heller (Mehlmaul); Muskelkanten etwas dunkler
    A = misch(A, 0.35 * weich(z, 92, 80) * weich(y, 40, 28) * weich(y, -48, -36), HELL * 1.12)
    # Unterschenkel dunkeln nach unten nach
    A = misch(A, 0.30 * weich(z, 62, 40), GRAU)
    # Kopf: dunkle, dünn behaarte Haut um Nüstern, Lippen, Augen
    M = np.zeros(len(P))
    nase = weich(u + 0.25 * np.abs(w + 7), 50.0, 57.0) * kopf
    A = misch(A, nase * 0.92, DUNKEL * 0.72)
    M = np.maximum(M, nase * 0.75)
    l = lidabstand(q)
    li = weich(l, 1.5, 0.1) * (x > 6) * kopf
    A = misch(A, li * 0.8, F('#2a221e'))
    M = np.maximum(M, li * 0.8)
    if not hufe:
        loch = weich(nuester().f(q), 0.25, -0.1) * kopf
        A = misch(A, loch * 0.92, F('#120c0a'))
        maul = weich(np.abs(w + 11.1 - 0.13 * np.maximum(57.4 - u, 0)), 0.42, 0.1) * weich(u, 47.5, 50.0) * kopf
        A = misch(A, maul * 0.6, F('#1c1412'))
        M = np.maximum(M, np.maximum(loch, maul))
        # Blesse: schmaler weißer Strich von der Stirn bis zur Nase, unregelmäßig
        b = 1.5 + 1.0 * weich(u, 19, 13) * weich(u, 8.0, 11.5) + 0.7 * weich(u, 44, 52) + 0.5 * sk.rauschen(P, 0.35, 2, 21)
        bl = weich(x, b + 0.25, b - 0.35) * weich(u, 8.2, 9.6) * weich(u, 57, 54.5) * weich(w, -4.5, -3.0) * kopf
        A = misch(A, bl, F('#e4dcd2') * (1 + 0.06 * st)[:, None])
        M = np.maximum(M, bl)
    # weiße Fessel hinten
    so = weich(z + 1.2 * sk.rauschen(P, 0.25, 2, 31), 21, 19) * (y > 20)
    A = misch(A, so, F('#ddd5c9') * (1 + 0.08 * st)[:, None])
    M = np.maximum(M, so)
    A = misch(A, 0.30 * weich(z, 26, 6) * np.clip(0.6 + sk.rauschen(P, 0.16, 3, 41), 0, 1), F('#77654a'))         # etwas Erde
    return fertig(o, A, stoffe.fell(), FA, M)


def koerper(fein=0.36):
    haut, hufe = haut_form()
    q = K.in_welt(kopf_form(True))
    kopf = haut.schnitt(f.quader((q.unten + q.oben) / 2 + [0, 4, 0], (q.oben - q.unten) / 2 + [2, 6, 2], 1.0), 0.05)
    o = netz_cm(haut, 'haut_fein', fein, True)
    P = szene.punkte(o) / CM
    u = K.lokal(P)[:, 1]
    im = (P[:, 1] < -112) & (u > 5)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if im[v.index]], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    _haut_malen(o, haut)
    k = netz_cm(kopf, 'kopf_fein', 0.17 * fein / 0.36, True)
    P = szene.punkte(k) / CM
    weg = (K.lokal(P)[:, 1] < 4.2) | (P[:, 1] > -110.8)
    bm = bmesh.new()
    bm.from_mesh(k.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if weg[v.index]], context='VERTS')
    bm.to_mesh(k.data)
    bm.free()
    _haut_malen(k, haut)
    hu = netz_cm(hufe, 'huf_fein', 0.22, True)
    P = szene.punkte(hu) / CM
    r = 0.05 * np.sin((P[:, 2] + 0.35 * P[:, 1]) * 4.5) + 0.04 * sk.rauschen(P, (1.2, 1.2, 0.2), 2, 3)
    sk.verschieben(hu, r * CM)
    A = np.tile(F('#4c4138'), (len(P), 1)) * (1 + 0.35 * sk.rauschen(P, (0.9, 0.9, 0.12), 3, 4))[:, None]
    A = misch(A, weich(P[:, 2], 7.0, 9.4) * 0.6, F('#8a7c6a'))
    A = misch(A, weich(P[:, 2], 3.0, 0.2) * 0.45, F('#6d5a42'))
    fertig(hu, A, stoffe.horn(), muster=np.ones(len(P)))
    import pferd as t
    for s, n in ((1, 'l'), (-1, 'r')):
        ohr_fein(t, s, f'ohr_{n}', HELL * 0.94, F('#a89c90'), DUNKEL, HELL)
        augapfel_fein(t, s, f'auge_{n}')
    return haut


def zaum():
    kf = gitter(kopf_form(True), 0.45, 'kopf')
    o = netz_cm(K.in_welt(zaum_form(kf)), 'zaum_fein', 0.17, True)
    P = szene.punkte(o) / CM
    fertig(o, np.tile(LEDER_D * 1.1, (len(P), 1)) * (1 + 0.3 * sk.rauschen(P, 0.3, 3, 2))[:, None], stoffe.leder('tier_zaum'), muster=np.ones(len(P)))
    r = netz_cm(K.in_welt(ring_form()), 'ring_fein', 0.12)
    n = len(szene.punkte(r))
    fertig(r, np.tile(EISEN * 0.9, (n, 1)), stoffe.metall('tier_ring'), muster=np.ones(n))


def _band(name, L, breite, dick, farbe, stoff, quer=None):
    """Flacher Riemen entlang einer Linie (Mitte), hochkant zur Fläche."""
    L = np.asarray(L, float)
    T = np.gradient(L, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    n = np.asarray(quer if quer is not None else (1.0, 0, 0), float)
    b = np.cross(T, n)
    b /= np.linalg.norm(b, axis=1)[:, None]
    n = np.cross(b, T)
    ecke = [(-1, -1), (-1, 1), (-0.8, 1.25), (0.8, 1.25), (1, 1), (1, -1)]
    R = np.stack([L + b * a * breite / 2 + n * c * dick / 2 for a, c in ecke], 1)
    o = f.aussen_richten(f.ringe(name, R * CM, geschlossen_oben=True, geschlossen_unten=True))
    m = len(szene.punkte(o))
    return fertig(o, np.tile(farbe, (m, 1)), stoff, muster=np.ones(m))


def geschirr(leib):
    """Schabracke, Sattel, Gurt, Steigbügel, Zügel."""
    d = netz_cm(decke_form(leib), 'decke_fein', 0.3, True)
    P = szene.punkte(d) / CM
    r = -decke_rand(P)
    A = np.tile(TUCH, (len(P), 1)) * (1 + 0.10 * sk.rauschen(P, 0.07, 3, 3))[:, None]
    b = weich(r, 4.7, 4.4) * weich(r, 0.9, 1.2)
    A = misch(A, b, BORTE * (1 + 0.22 * np.sin((P[:, 1] + P[:, 2]) * 4.0) * np.sin((P[:, 1] - P[:, 2]) * 4.0))[:, None])
    A = misch(A, 0.25 * weich(P[:, 2], 125, 103) * np.clip(0.5 + sk.rauschen(P, 0.12, 3, 6), 0, 1), F('#8a775a'))
    fertig(d, A, stoffe.tuch(), muster=b)
    sitz, blatt = sattel_form(leib)
    o = netz_cm(sitz, 'sattel_fein', 0.28, True)
    P = szene.punkte(o) / CM
    # Steppnähte auf dem Sitz, Keder am Rand
    st = weich(np.abs((P[:, 1] + 14) / 6.5 - np.round((P[:, 1] + 14) / 6.5)), 0.10, 0.0) * weich(P[:, 2], 149, 151) * weich(P[:, 1], -26, -22) * weich(P[:, 1], 14, 9) * weich(np.abs(P[:, 0]), 12, 10)
    sk.verschieben(o, -0.30 * st * CM)
    A = np.tile(LEDER, (len(P), 1)) * (1 + 0.25 * sk.rauschen(P, 0.10, 3, 2))[:, None]
    A = misch(A, 0.45 * weich(np.hypot((P[:, 1] + 8) / 16, P[:, 0] / 12), 1.0, 0.3) * weich(P[:, 2], 150, 152), LEDER * 0.62)       # blank gesessen
    A = misch(A, 0.5 * st, LEDER_D)
    fertig(o, A, stoffe.leder('tier_sattel', 0.7), muster=np.ones(len(P)))
    # Messingnägel am Hinterzwiesel
    w = np.linspace(-1.15, 1.15, 13)
    nae = f.vereinen(*[f.ellipsoid((17.6 * np.sin(a), 13.9 + 4.6 * np.cos(a) ** 2, 157.6 + 3.2 * np.cos(a)), 0.62) for a in w])
    n = netz_cm(nae, 'naegel_fein', 0.15)
    m = len(szene.punkte(n))
    fertig(n, np.tile(MESSING, (m, 1)), stoffe.metall('tier_messing'), muster=np.ones(m))
    o = netz_cm(blatt, 'blatt_fein', 0.25, True)
    P = szene.punkte(o) / CM
    r = -blatt_rand(P)
    nt = weich(np.abs(r - 1.5), 0.28, 0.05)
    sk.verschieben(o, -0.12 * nt * CM)
    A = np.tile(LEDER * 0.92, (len(P), 1)) * (1 + 0.25 * sk.rauschen(P, 0.09, 3, 8))[:, None]
    A = misch(A, nt * (0.5 + 0.5 * np.sign(np.sin((P[:, 1] + P[:, 2]) * 5))) * 0.7, F('#c9b48a'))
    A = misch(A, 0.4 * weich(r, 0.9, 0.2), LEDER_D)
    fertig(o, A, stoffe.leder('tier_blatt', 0.6), muster=np.ones(len(P)))
    o = netz_cm(gurt_form(leib), 'gurt_fein', 0.3, True)
    P = szene.punkte(o) / CM
    ri = np.sin(P[:, 1] * 3.6)
    sk.verschieben(o, 0.10 * ri * CM)
    fertig(o, np.tile(F('#a08c68'), (len(P), 1)) * (1 + 0.12 * ri)[:, None], stoffe.tuch('tier_gurt'), muster=np.ones(len(P)))
    R = riemen_weg(leib)
    _band('riemen_fein', R + [0.1, 0, 0], 3.0, 0.55, LEDER * 0.8, stoffe.leder('tier_riemen'))
    b = netz_cm(buegel_form(), 'buegel_fein', 0.18)
    m = len(szene.punkte(b))
    fertig(b, np.tile(EISEN, (m, 1)), stoffe.metall('tier_buegel'), muster=np.ones(m))
    _band('zuegel_fein', zuegel_weg(leib), 1.9, 0.5, LEDER * 0.70, stoffe.leder('tier_zuegel'))


def haare(leib):
    rng = np.random.default_rng(11)
    M = Maehne(leib)
    # Strähnen in Büscheln: Wurzel gleichmäßig, Spitzen ziehen sich zu Büscheln zusammen
    n = 2000
    s = rng.random(n)
    bu = np.linspace(0.0, 1.0, 21) + rng.normal(0, 0.010, 21)
    ziel = bu[np.argmin(np.abs(s[:, None] + rng.normal(0, 0.012, (n, 1)) - bu), 1)]
    t = np.linspace(0, 1, 16)
    lang = rng.uniform(0.62, 1.04, n) * (0.86 + 0.14 * np.sin(ziel * 41))
    tief = rng.uniform(0.35, 2.1, n)
    S = s[:, None] + (ziel - s)[:, None] * 0.70 * t[None] ** 1.3 + 0.006 * np.sin(6 * t[None] + rng.random((n, 1)) * 6)
    ab = tief[:, None] * (0.75 + 0.5 * t[None]) + 0.5 * np.sin(ziel * 57)[:, None] * t[None]
    C = M(np.clip(S, 0, 1), t[None] * lang[:, None], ab)
    kurz = rng.random(n) < 0.20                                              # ein Teil fällt links kurz über den Kamm
    lk = -rng.uniform(0.10, 0.34, n)
    C[kurz] = M(np.clip(S, 0, 1), t[None] * lk[:, None], ab * 0.55 + 0.2)[kurz]
    C[~kurz, 0] = M(np.clip(s, 0, 1), -0.09 * rng.random(n), 0.3)[~kurz]
    ton = rng.uniform(0.72, 1.08, n) * (0.90 + 0.10 * np.sin(ziel * 57))
    A = F('#c4bdb2')[None] * ton[:, None]
    straehnen('maehne_fein', C, rng.uniform(0.20, 0.42, n), A)
    # Schopf: zwischen den Ohren hindurch auf die Stirn
    n = 260
    x0, x1 = rng.uniform(-1.8, 1.8, n), rng.normal(0, 1.9, n)
    l = rng.uniform(11, 19, n)
    U = -2.5 + (l[:, None] + 2.5) * t[None]
    kf = gitter(kopf_form(True), 0.45, 'kopf')
    ug = np.linspace(-3, 22, 60)
    ww = np.linspace(3, -8, 140)
    Q = np.stack([np.zeros(60 * 140), np.repeat(ug, 140), np.tile(ww, 60)], 1)
    dr = kf.f(Q).reshape(60, 140) < 0
    G = np.stack([ug, np.where(dr.any(1), ww[np.argmax(dr, 1)], -3)], 1)
    Wt = np.interp(U, G[:, 0], G[:, 1]) + 0.5 + rng.uniform(0, 1.5, n)[:, None] * (0.6 + 0.6 * t[None]) + 1.2 * np.sin(np.pi * np.clip((U + 2.5) / 9, 0, 1))
    X = x0[:, None] + (x1 - x0)[:, None] * t[None] ** 0.8
    C = K.welt(np.stack([X, U, Wt], -1).reshape(-1, 3)).reshape(n, 16, 3)
    straehnen('schopf_fein', C, rng.uniform(0.22, 0.42, n), F('#c4bdb2')[None] * rng.uniform(0.75, 1.08, n)[:, None])
    # Schweif: Locken, die sich zur Spitze hin zusammenziehen und verschieden lang auslaufen
    n = 3600
    lw, lr, le = schweif_locken()
    k = rng.integers(0, len(lw), n)
    t0, t1 = rng.uniform(0, 0.34, n) ** 1.1, le[k] * rng.uniform(0.80, 1.0, n)
    q = np.linspace(0, 1, 20)
    T = t0[:, None] + (t1 - t0)[:, None] * q[None]
    R = schweif_dick(T)
    eng = np.interp(T / le[k][:, None], [0, 0.45, 0.75, 1.0], [0.46, 0.36, 0.20, 0.05])       # Streuung um die Lockenmitte
    v = rng.normal(0, 1, (n, 2)) * 0.75
    v /= np.maximum(np.linalg.norm(v, axis=1) / 1.25, 1)[:, None]
    X = lr[k][:, None] * np.cos(lw[k])[:, None] + v[:, :1] * eng
    Y = lr[k][:, None] * np.sin(lw[k])[:, None] + v[:, 1:] * eng
    g = np.maximum(np.hypot(X, Y), 1.0)
    welle = np.sin(5.5 * T + lw[k][:, None] * 3) * 0.9 * weich(T, 0.35, 0.9)
    auf = np.clip(0.55 + q * 3, 0, 1)[None, :]
    C = schweif_mitte(T) + schweif_quer(T) * ((0.74 * Y / g * R + 0.5 * welle) * auf)[..., None]
    C[..., 0] += (X / g * R + welle) * auf
    ton = rng.uniform(0.62, 1.10, n) * (0.80 + 0.22 * np.sin(lw[k] * 7))
    straehnen('schweif_fein', C, rng.uniform(0.18, 0.40, n), F('#c4bdb2')[None] * ton[:, None])


def bauen(fein=0.36, sag=print):
    koerper(fein)
    sag('Körper')
    leib = gitter(haut_form(True)[0])
    zaum()
    geschirr(leib)
    sag('Geschirr')
    haare(leib)
    sag('Haare')
