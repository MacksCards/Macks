"""Rotwild in voller Feinheit: rotbraunes Sommerfell, dunkler Aalstrich, heller Bauch und Spiegel, graues Gesicht mit dunkler Nase, Geweih."""
from hirsch import *
from malen import *

ROT, DUNKELROT, GRAU, HELL = F('#93694a'), F('#694730'), F('#857361'), F('#cdb491')
DUNKEL, CREME = F('#4a3527'), F('#dcc39a')


def _malen(o):
    P0 = szene.punkte(o) / CM
    P = P0 * np.where(P0[:, :1] < 0, -1, 1) ** np.array([1, 0, 0])
    q = K.lokal(P)
    x, u, w = P[:, 0], q[:, 1], q[:, 2]
    y, z = P[:, 1], P[:, 2]
    FA = wuchs(P, K, 68, 14)
    st = strich(FA, 0.75)
    kopf = weich(u, -3, 3) * weich(w + 0.25 * u, -22, -13) * (y < -60)
    hals = weich(y, -38, -50) * (1 - kopf)
    # Halsfell länger und zottiger
    h = 0.06 * st + 0.09 * sk.rauschen(P, (0.07, 0.13, 0.07), 2, 4)
    zot = sk.rauschen(FA, (0.55, 0.55, 0.075), 3, 21)
    h += 0.24 * zot * hals * weich(y - 0.35 * (z - 100), -44, -56) + 0.10 * zot * hals
    r = np.hypot(u - AUGE[1], w - AUGE[2])
    h += 0.03 * np.sin(r * 4.6) * weich(r, 4.4, 3.4) * weich(r, 2.2, 2.7) * (x > 4)
    sk.verschieben(o, h * CM)
    A = np.tile(ROT, (len(P), 1))
    A = misch(A, 0.30 + 0.5 * sk.rauschen(P, 0.05, 3, 5), DUNKELROT)
    # Unterseite, Innenseiten hell; Übergang weich
    haar = sk.rauschen(FA, (1.1, 1.1, 0.13), 2, 17)                                                   # einzelne Haarstriche: Farbgrenzen laufen darin aus
    unten = np.interp(y, [-35, -21, -8, 6, 21, 35, 46], [65, 63, 63, 65, 69, 75, 81.5])               # nur die Unterseite, an der Flanke ganz schmal
    bauch = weich(z + 2.6 * haar - unten, 10.5 - 6.0 * weich(y, 0, 12), 1.0) * (0.25 + 0.75 * weich(y, 12, 0)) * weich(y, 30, 14) * weich(y, -36, -24)
    A = misch(A, 0.75 * bauch, HELL)
    innen = weich(x, 8.0, 4.5) * weich(z, 88, 76) * weich(z, 30, 50)
    A = misch(A, 0.6 * innen, HELL)
    # Beine graubraun, vorn dunkler Streif
    A = misch(A, 0.60 * weich(z, 66, 44), GRAU * 0.85)
    vorn = np.where(y < 0, weich(y - np.interp(z, [15, 43, 60], [-38, -38, -37]), 0.5, -2.0), weich(y - np.interp(z, [15, 52, 70], [53, 57, 46]), 0.5, -2.5))
    A = misch(A, 0.45 * vorn * weich(z, 70, 50), DUNKEL)
    # Aalstrich, dunkler Halsansatz
    A = misch(A, 0.65 * weich(x + 0.6 * sk.rauschen(P, 0.3, 2, 9), 3.2, 0.8) * weich(z, 108, 116) * weich(y, 52, 44), DUNKEL)
    A = misch(A, 0.50 * hals * (0.55 + 0.45 * np.clip(-zot * 1.6, 0, 1)), DUNKEL)
    A = misch(A, 0.22 * hals * np.clip(zot * 1.8, 0, 1), HELL)
    A = misch(A, 0.35 * hals * weich(x, 5.0, 1.5) * weich(z, 135, 112), DUNKEL)
    # Spiegel: heller Fleck rund um den Schwanz, dunkel gesäumt
    d = np.hypot((x) / 9.5, (z - 103) / 12.5) + 0.05 * sk.rauschen(P, 0.4, 2, 33) + 0.20 * haar + 0.07 * sk.rauschen(FA, (2.4, 2.4, 0.3), 2, 18)
    hinten = weich(y, 43, 51)
    A = misch(A, 0.34 * weich(np.abs(d - 1.10), 0.30, 0.0) * hinten, DUNKEL)
    A = misch(A, 0.90 * weich(d, 1.10, 0.70) * hinten, CREME)
    # Gesicht: graubraun, Stirn dunkler, um Augen und Kinn hell, Muffel schwarz
    A = misch(A, 0.55 * kopf, GRAU)
    A = misch(A, 0.45 * kopf * weich(w, -4, -0.5) * weich(u, 22, 6), DUNKELROT)
    A = misch(A, 0.40 * kopf * weich(w, -3.4, -2.0) * weich(u, 14, 22), DUNKEL)
    A = misch(A, 0.55 * kopf * weich(r, 5.0, 3.0), HELL)
    A = misch(A, 0.75 * kopf * weich(w + 0.12 * (34 - u), -9.6, -10.6) * weich(u, 6, 14), HELL)
    A = misch(A, 0.55 * kopf * weich(np.abs(u - 32.0), 1.8, 0.4) * weich(w, -9.6, -8.2), HELL * 1.05)
    A = A * (1 + 0.15 * st)[:, None]
    M = np.zeros(len(P))
    muf = weich(u - 0.25 * np.abs(w + 6), 34.2, 35.4) * weich(w, -9.3, -8.6) * kopf
    A = misch(A, muf * 0.93, F('#1b1614') * (1 + 0.25 * sk.rauschen(P, 2.2, 2, 3))[:, None])
    dr = weich(np.hypot((u - 17.1) / 2.2, (w + 5.1) / 0.9), 1, 0.4) * (x > 3) * kopf
    A = misch(A, dr * 0.8, F('#241a15'))
    l = lidabstand(q)
    li = weich(l, 0.75, 0.05) * (x > 4) * kopf
    A = misch(A, li * 0.9, F('#1d1512'))
    loch = weich(nuester().f(q), 0.2, -0.1) * kopf
    A = misch(A, loch * 0.9, F('#070505'))
    maul = weich(np.abs(w + 9.1 - 0.12 * np.maximum(34.6 - u, 0)), 0.35, 0.1) * weich(u, 25.4, 27.5) * kopf
    A = misch(A, maul * 0.65, F('#1c1412'))
    M = np.maximum.reduce([M, muf, li, loch, maul])
    A = misch(A, 0.25 * weich(z, 22, 5) * np.clip(0.6 + sk.rauschen(P, 0.16, 3, 41), 0, 1), F('#77654a'))
    return fertig(o, A, stoffe.fell('tier_hirsch'), FA, M)


def _loesche(o, m):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if m[v.index]], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()


def koerper(fein=0.32):
    haut, hufe = haut_form()
    q = K.in_welt(kopf_form(True))
    kopf = haut.schnitt(f.quader((q.unten + q.oben) / 2 + [0, 4, 0], (q.oben - q.unten) / 2 + [2, 6, 2], 1.0), 0.05)
    o = netz_cm(haut, 'haut_fein', fein, True)
    P = szene.punkte(o) / CM
    _loesche(o, (P[:, 1] < -73) & (K.lokal(P)[:, 1] > 5))
    _malen(o)
    k = netz_cm(kopf, 'kopf_fein', 0.14 * fein / 0.32, True)
    P = szene.punkte(k) / CM
    _loesche(k, (K.lokal(P)[:, 1] < 4.3) | (P[:, 1] > -71.8))
    _malen(k)
    hu = netz_cm(hufe, 'huf_fein', 0.16, True)
    P = szene.punkte(hu) / CM
    sk.verschieben(hu, (0.03 * np.sin((P[:, 2] + 0.3 * P[:, 1]) * 6) + 0.025 * sk.rauschen(P, (1.4, 1.4, 0.3), 2, 3)) * CM)
    A = np.tile(F('#2f2822'), (len(P), 1)) * (1 + 0.35 * sk.rauschen(P, (0.9, 0.9, 0.2), 3, 4))[:, None]
    A = misch(A, weich(P[:, 2], 2.0, 0.1) * 0.4, F('#6d5a42'))
    fertig(hu, A, stoffe.horn(), muster=np.ones(len(P)))
    import hirsch as t
    for s, n in ((1, 'l'), (-1, 'r')):
        ohr_fein(t, s, f'ohr_{n}', GRAU * 0.95, F('#c9b7a0'), F('#3a2c22'), F('#e2d6c2'))
        augapfel_fein(t, s, f'auge_{n}', '#4a2c16', '#170c06', '#1a110c', 0.40)


def schwanz():
    q = np.linspace(0, 1, 60)
    o = schlauch_netz('schwanz_fein', schwanz_mitte(q), schwanz_dick(q), 40)
    P = szene.punkte(o) / CM
    st = sk.rauschen(P, (1.6, 1.6, 0.25), 3, 3)
    sk.verschieben(o, 0.14 * st * CM)
    A = np.tile(CREME * 0.9, (len(P), 1)) * (1 + 0.16 * st)[:, None]
    A = misch(A, 0.8 * weich(np.abs(P[:, 0]), 2.0, 0.6) * weich(P[:, 1] - np.interp(P[:, 2], [95, 101, 108], [63, 63, 60]), 0.5, 2.0), DUNKELROT)
    fertig(o, A, stoffe.fell('tier_hirsch_schwanz'), P, np.zeros(len(P)))


def geweih():
    o = netz_cm(geweih_form(), 'geweih_fein', 0.17)
    P = szene.punkte(o) / CM
    # Rillen der Länge nach, Perlen am unteren Drittel
    best, lage, wink = np.full(len(P), 99.0), np.zeros(len(P)), np.zeros(len(P))
    spitz = np.zeros(len(P))
    for i, (L, r) in enumerate(GEWEIH):
        C = f.kurve(L, 80)
        T = np.gradient(C, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        rr = np.interp(np.linspace(0, 1, 80), np.linspace(0, 1, len(r)), r)
        D = np.linalg.norm(P[:, None] - C[None], axis=2)
        j = D.argmin(1)
        d = D[np.arange(len(P)), j] - rr[j]
        a = np.cross(T[j], (0, 0, 1.0))
        a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9
        b = np.cross(T[j], a)
        v = P - C[j]
        m = d < best
        best[m] = d[m]
        lage[m] = (j[m] / 79) if i == 0 else 0.3 + 0.5 * j[m] / 79
        wink[m] = np.arctan2((v * a).sum(1), (v * b).sum(1))[m]
        spitz[m] = (0 if i == 0 else 1) * weich(j[m] / 79, 0.55, 1.0)
    ri = np.sin(wink * 9 + 2.0 * sk.rauschen(P, 0.12, 2, 3))
    pe = np.clip(sk.rauschen(P, 1.5, 2, 5), 0, 1)
    un = weich(lage, 0.55, 0.15)
    h = 0.10 * ri * (1 - spitz) + 0.55 * pe * un * (1 - spitz)
    sk.verschieben(o, h * CM)
    A = np.tile(F('#6b5038'), (len(P), 1)) * (1 + 0.25 * sk.rauschen(P, 0.35, 3, 6))[:, None]
    A = misch(A, 0.5 * np.clip(-ri, 0, 1), F('#33251a'))
    A = misch(A, 0.6 * pe * un, F('#9a7e5c'))
    A = misch(A, spitz * 0.85, F('#d8c8a8'))
    fertig(o, A, stoffe.horn('tier_geweih'), muster=np.ones(len(P)))


def bauen(fein=0.32, sag=print):
    koerper(fein)
    sag('Körper')
    schwanz()
    geweih()
    sag('Geweih')
