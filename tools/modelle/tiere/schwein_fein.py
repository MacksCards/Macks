"""Das Landschwein in voller Feinheit: rosige Haut unter spärlichen, groben Borsten, Falten, Schmutz an den Beinen, Borstenkamm.
Hell gebacken; dunkles und geflecktes Schwein entstehen im Spiel (tierfarben.ts)."""
from schwein import *
from malen import *

HAUT, ROSA, ROT, BORSTE = F('#dcab92'), F('#d08d78'), F('#b86a5a'), F('#f0dfc0')
ERDE = F('#7a6248')


def _malen(o, kopf_teil=False):
    P0 = szene.punkte(o) / CM
    P = P0 * np.where(P0[:, :1] < 0, -1, 1) ** np.array([1, 0, 0])
    q = K.lokal(P)
    x, u, w = P[:, 0], lang(q[:, 1]), q[:, 2]
    y, z = P[:, 1], P[:, 2]
    FA = wuchs(P, K, 42)
    st = strich(FA, 0.55)
    kopf = weich(u, -2, 4) * (y < -50)
    # Haut: feine Runzeln, am Hals und an den Beugen kräftiger
    h = 0.05 * st + 0.10 * sk.rauschen(P, (0.09, 0.16, 0.09), 2, 4) + 0.04 * sk.rauschen(P, 1.1, 2, 6)
    h += 0.16 * np.sin((y + 0.25 * z) * 1.05 + 1.2 * sk.rauschen(P, 0.08, 2, 9)) * weich(y, -36, -46) * weich(y, -66, -56) * weich(z, 34, 46)
    h += 0.045 * np.sin(z * 2.6 + sk.rauschen(P, 0.2, 2, 5)) * weich(np.abs(z - 21) , 7, 2) * weich(z, 40, 30)
    r = np.hypot(q[:, 1] - AUGE[1], w - AUGE[2])
    h += 0.07 * np.sin(r * 4.2) * weich(r, 5.0, 3.4) * weich(r, 1.9, 2.6) * (x > 4.5) * kopf
    h += 0.10 * np.sin(u * 2.7 + 0.5 * np.sin(x * 1.1)) * weich(u, 24, 32) * weich(u, 44, 41) * weich(w, -11, -7)
    sk.verschieben(o, h * CM)
    A = np.tile(HAUT, (len(P), 1))
    A = misch(A, 0.28 + 0.5 * sk.rauschen(P, 0.045, 3, 5), ROSA)
    A = misch(A, 0.5 * weich(z, 44, 32) * weich(y, 44, 34) * weich(y, -40, -28), ROSA)                       # Bauch und Leisten
    A = A * (1 + 0.13 * st)[:, None]
    # spärliche helle Borsten als feine Striche, am Rücken dichter
    bo = np.clip(sk.rauschen(FA, (1.5, 1.5, 0.16), 2, 13) * 2.4 - 0.55, 0, 1)
    bo = bo * (1 - 0.9 * weich(x, 4.5, 2.5) * weich(y, -38, -46))                          # im Nacken stünden sonst gespiegelte Strichpaare
    A = misch(A, bo * (0.35 + 0.4 * weich(z, 60, 78)), BORSTE)
    h2 = np.clip(sk.rauschen(FA + 40, (1.6, 1.6, 0.18), 2, 14) * 2.4 - 0.7, 0, 1)
    A = misch(A, 0.25 * h2, ROT * 0.7)
    # Rüssel, Lippen, Augenlider: nackte, kräftig rosige Haut
    s = weich(u, 42.6, 44.4) * kopf
    A = misch(A, 0.75 * s, F('#cf8472') * (1 + 0.10 * sk.rauschen(P, 1.4, 2, 3))[:, None])
    M = 0.75 * s
    l = lidabstand(q)
    li = weich(l, 1.0, 0.05) * (x > 5) * kopf
    A = misch(A, li * 0.75, F('#8a5548'))
    M = np.maximum(M, li * 0.5)
    loch = weich(np.hypot((x - 2.1) / 1.05, (w + 8.5) / 1.4), 1.02, 0.80) * weich(u, 44.0, 45.2) * kopf
    A = misch(A, loch * 0.93, F('#2a110d'))
    maul = weich(np.abs(w + 14.2 - 0.08 * np.maximum(34 - u, 0)), 0.5, 0.12) * weich(u, 23.0, 26.5) * weich(u, 44.5, 43) * kopf
    A = misch(A, maul * 0.6, F('#5a2c24'))
    M = np.maximum(M, np.maximum(loch, maul * 0.7))
    falt = weich(-h, 0.10, 0.32)
    A = misch(A, 0.35 * falt, ROT * 0.75)
    # Dreck: Beine, Bauch, Rüssel, Spritzer an den Flanken
    d = np.clip(0.55 + 0.9 * sk.rauschen(P, 0.10, 3, 41), 0, 1)
    A = misch(A, 0.85 * weich(z, 27, 5) * d + 0.42 * weich(z, 44, 24) * d + 0.30 * weich(u, 38, 45) * kopf * d, ERDE)
    A = misch(A, 0.65 * weich(sk.rauschen(P, 0.42, 3, 43), 0.30, 0.50) * weich(z, 70, 38), ERDE * 0.9)
    return fertig(o, A, stoffe.fell('tier_schwein'), FA, M)


def koerper(fein=0.30):
    haut, hufe = haut_form()
    q = K.in_welt(kopf_form(True))
    kopf = haut.schnitt(f.quader((q.unten + q.oben) / 2 + [0, 4, 0], (q.oben - q.unten) / 2 + [2, 6, 2], 1.0), 0.05)
    o = netz_cm(haut, 'haut_fein', fein, True)
    P = szene.punkte(o) / CM
    u = K.lokal(P)[:, 1]
    _loesche(o, (P[:, 1] < -66) & (u > 8))
    _malen(o)
    k = netz_cm(kopf, 'kopf_fein', 0.15 * fein / 0.30, True)
    P = szene.punkte(k) / CM
    _loesche(k, (K.lokal(P)[:, 1] < 7.2) | (P[:, 1] > -64.8))
    _malen(k, True)
    hu = netz_cm(hufe, 'huf_fein', 0.16, True)
    P = szene.punkte(hu) / CM
    sk.verschieben(hu, (0.035 * np.sin((P[:, 2] + 0.3 * P[:, 1]) * 6) + 0.03 * sk.rauschen(P, (1.4, 1.4, 0.3), 2, 3)) * CM)
    A = np.tile(F('#6a5746'), (len(P), 1)) * (1 + 0.35 * sk.rauschen(P, (0.9, 0.9, 0.2), 3, 4))[:, None]
    A = misch(A, weich(P[:, 2], 2.2, 0.1) * 0.5, ERDE * 0.9)
    fertig(hu, A, stoffe.horn(), muster=np.ones(len(P)))
    import schwein as t
    for s, n in ((1, 'l'), (-1, 'r')):
        e = ohr_fein(t, s, f'ohr_{n}', HAUT * 0.95, F('#cf8f7d'), F('#a86555'), BORSTE)
        a = augapfel_fein(t, s, f'auge_{n}', '#7a5a38', '#2c1c10', '#c9b8a8', 0.30)
    return haut


def _loesche(o, m):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if m[v.index]], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()


def haare():
    rng = np.random.default_rng(4)
    import schwein as t
    # Borstenkamm: vom Genick bis zur Kruppe, vorn länger, nach hinten geneigt
    leib = gitter(haut_form(True)[0])
    n = 2900
    y = rng.uniform(-60, 44, n)
    yy = np.linspace(-62, 60, 200)
    hoch = np.array([oben_auf(leib, 0.0, a, 95, 40) for a in yy])
    x = rng.normal(0, 1.5, n)
    x = np.clip(x, -3.6, 3.6)
    z = np.array([oben_auf(leib, a, b, 95, 40) for a, b in zip(x, y)])
    l = kamm_hoehe(y) * rng.uniform(0.55, 1.05, n)
    s = np.linspace(0, 1, 6)
    C = np.stack([x[:, None] * (1 + 0.5 * s) + np.where(x > 0, 0.55, -0.55)[:, None] * l[:, None] * s + rng.normal(0, 0.45, (n, 1)) * s, y[:, None] + l[:, None] * 0.75 * s ** 1.3 + rng.normal(0, 0.35, (n, 1)) * s, z[:, None] - 0.3 + l[:, None] * 0.66 * s], -1)
    o = straehnen('kamm_fein', C, rng.uniform(0.11, 0.19, n), ((HAUT * 0.38 + BORSTE * 0.62) * 1.02)[None] * rng.uniform(0.82, 1.1, n)[:, None], ecken=3, flach=0.9)
    # Schwanz: Kringel mit Quaste
    q = np.linspace(0, 1, 90)
    o = schlauch_netz('schwanz_fein', schwanz_mitte(q), schwanz_dick(q), 24)
    P = szene.punkte(o) / CM
    A = np.tile(HAUT * 0.95, (len(P), 1)) * (1 + 0.15 * sk.rauschen(P, 1.2, 2, 3))[:, None]
    fertig(o, A, stoffe.fell('tier_schwanz'), P, np.zeros(len(P)))


def bauen(fein=0.30, sag=print):
    koerper(fein)
    sag('Körper')
    haare()
    sag('Borsten')
