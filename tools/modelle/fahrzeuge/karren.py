"""Zweirädriger Holzkarren mit Speichenrädern, Pritsche und Deichselholmen. Säcke, Kisten, Fässer, Stämme und Steine sind eigene Teile:
Es ist immer nur eine Ladung zu sehen (die Pritsche ist dann gut gefüllt), welche, sagt das Spiel.

Aufruf:  $BLENDER_PY karren.py [bild=<datei.png>] [probe] [nurbild] [ziel=<ordner>]
Lage: Der Ursprung liegt am Boden mitten unter der Achse; vorn ist −y (im GLB +z). Der Karrenzieher steht ACHSE davor.
"""
from holzbau import *
import masse
from masse import R, SPUR, HOLM, GRIFF_Z, GRIFF_Y, ACHSE, nicken

STUETZE = (-0.372, 0.072)      # Fuß der Stützen (y, z), solange die Holme waagerecht getragen werden

BODEN = 0.3665               # Oberkante der Pritsche
ACHSBOCK = np.array([0, 0, R])

EICHE = lambda: material.holz('#6c5d47', 'eiche', schmutz=0.40)            # noqa: E731
BRETT = lambda: material.holz('#83765f', 'bretter', schmutz=0.35)          # noqa: E731
RAD = lambda: material.holz('#625340', 'radholz', schmutz=1.0)            # noqa: E731
EISEN = lambda: material.stahl('#4b494a', 'beschlag', rost=0.75, schmutz=0.25)          # noqa: E731


def holmlinie(x):
    """Der Holm läuft unter der Pritsche gerade und schwingt davor zu den Griffen hoch."""
    return formen.kurve(np.array([(x, 0.385, 0.331), (x, 0.1, 0.331), (x, -0.20, 0.331), (x, -0.36, 0.343), (x, -0.48, 0.393), (x, -0.575, 0.441), (x, -0.660, GRIFF_Z - 0.003), (x, -0.745, GRIFF_Z + 0.003)]), 120)


def rad(b, s, wie=None):
    """Speichenrad: gedrechselte Nabe mit Eisenringen, zehn Speichen, Felge aus fünf Stücken, geschmiedeter Reifen."""
    x = SPUR * (1 if s == 'l' else -1)
    aussen = 1 if s == 'l' else -1
    M = np.array([x, 0, R])
    ho, ei = RAD(), EISEN()
    n = 240
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    kreis = lambda r, dx=0.0, m=w: M + np.stack([np.full(len(m), dx), r * np.sin(m), -r * np.cos(m)], 1)  # noqa: E731
    fein, namen = [], []
    # Reifen
    reif = band(kreis(R - 0.0052), 0.0330, 0.0050, (1, 0, 0), 'reifen', 3)
    P = szene.punkte(reif)
    szene.merkmal(reif, 'fleck', np.clip(0.55 * sk.weich(np.hypot(P[:, 1], P[:, 2] - R), R - 0.002, R - 0.0004) * 0 + 0.35 * (sk.rauschen(P, 18, 2, 1) + 0.4), 0, 1))
    material.zuweisen(reif, ei)
    f_kranz = [reif]
    # Felge aus fünf Bogenstücken mit sichtbaren Stößen
    for i in range(5):
        a = np.linspace(i / 5 * 2 * np.pi + 0.006, (i + 1) / 5 * 2 * np.pi - 0.006, 44) + 0.31
        L = kreis(R - 0.0230, 0, a)
        h = Balken(L, 0.0300, 0.0355, oben=(1, 0, 0), kante=0.0038, name='felge', saat=20 + i, mat=ho, uneben=0.0006, risse=0.8)
        szene.loeschen(h.leicht)
        f_kranz.append(h.fein)
        for q in (0.12, 0.88):
            p = kreis(R - 0.0230, aussen * 0.0178, np.array([a[0] + q * (a[-1] - a[0])]))[0]
            f_kranz.append(nagel(p, (aussen, 0, 0), 0.0036, 0.0016, saat=i))
            material.zuweisen(f_kranz[-1], ei)
    k = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    # zwei Körper: Reifen/Felge
    prof = [(R + 0.0002, 0.0168), (R - 0.0055, 0.0170), (R - 0.0075, 0.0181), (R - 0.0395, 0.0181), (R - 0.0408, 0.0150)]
    ks = [kreis(r, dx, k) for r, dx in prof] + [kreis(r, -dx, k) for r, dx in prof[::-1]]
    q = ringnetz([*ks, ks[0]], (False, False), 'kranz')
    q.data.shade_smooth()
    kf = np.linspace(0, 2 * np.pi, 18, endpoint=False)
    fr = [kreis(r, dx, kf) for r, dx in ((R + 0.0015, 0.0165), (R - 0.040, 0.0170), (R - 0.040, -0.0170), (R + 0.0015, -0.0165))]
    fern = ringnetz([*fr, fr[0]], (False, False), 'kranz_f')
    namen.append(b.dazu(q, f_kranz, f'rad_{s}', stuecke=4, wie=wie and wie[0], bild=0.75, fern=fern, muster=lambda o: _kranzmuster(o, M)))
    # Nabe
    prof = formen.kurve(np.array([(-0.046, 0.0, 0), (-0.046, 0.0225, 0), (-0.0445, 0.0245, 0), (-0.032, 0.0258, 0), (-0.022, 0.0300, 0), (-0.012, 0.0350, 0), (0.012, 0.0350, 0), (0.022, 0.0300, 0), (0.034, 0.0262, 0), (0.050, 0.0240, 0), (0.0520, 0.0225, 0), (0.0520, 0.0, 0)]), 90)
    m = 72
    ww = np.linspace(0, 2 * np.pi, m, endpoint=False)
    ks = np.array([kreis(max(r, 0.0002), dx * aussen, ww) for dx, r, _ in prof])
    na = formen.aussen_richten(formen.ringe('nabe', ks))
    P = szene.punkte(na)
    d = P - M
    r = np.hypot(d[:, 1], d[:, 2])
    szene.merkmal(na, 'faser', np.c_[d[:, 1], d[:, 2], d[:, 0]])
    ri = sk.weich(sk.grate(np.c_[np.sin(np.arctan2(d[:, 1], d[:, 2])), np.cos(np.arctan2(d[:, 1], d[:, 2])), d[:, 0] * 2], 7, 2, 5), 0.90, 0.98)
    sk.verschieben(na, 0.0005 * np.sin(d[:, 0] * 2200) * (r > 0.02) - 0.0016 * ri + 0.0005 * sk.rauschen(P, 60, 2, 2))
    szene.merkmal(na, 'tonung', np.tile((1 - 0.5 * ri)[:, None], (1, 3)))
    material.zuweisen(na, ho)
    f_nabe = [na]
    for dx, r_, br in ((0.0425, 0.0252, 0.0095), (-0.0385, 0.0252, 0.0095), (0.0215, 0.0305, 0.0060), (-0.0215, 0.0305, 0.0060)):
        f_nabe.append(band(kreis(r_, dx * aussen, ww), br, 0.0022, (1, 0, 0), 'nabenring', 7))
        material.zuweisen(f_nabe[-1], ei)
    # Achsschenkel mit Splint
    ach = formen.ringe('achsende', np.array([kreis(r_, dx * aussen, ww[::3]) for dx, r_ in ((0.045, 0.0125), (0.0640, 0.0125), (0.0660, 0.0108), (0.0665, 0.0005))]))
    material.zuweisen(formen.aussen_richten(ach), ei)
    sp = Balken([M + [0.0585 * aussen, 0.004, -0.024], M + [0.0585 * aussen, -0.004, 0.026]], 0.0055, 0.0055, oben=(1, 0, 0), kante=0.0012, name='splint', mat=ei, uneben=0.0003, risse=0)
    szene.loeschen(sp.leicht)
    f_nabe += [ach, sp.fein]
    k14 = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    lp = [(-0.047, 0.0230), (-0.0435, 0.0278), (-0.0335, 0.0278), (-0.0235, 0.0320), (-0.012, 0.0356), (0.012, 0.0356), (0.0235, 0.0320), (0.0375, 0.0276), (0.0478, 0.0276), (0.0525, 0.0230)]
    q = ringnetz([kreis(r_, dx * aussen, k14) for dx, r_ in lp] + [kreis(0.0130, 0.0525 * aussen, k14[::2]), kreis(0.0128, 0.0650 * aussen, k14[::2])], (True, True), 'nabe')
    fern = ringnetz([kreis(r_, dx * aussen, k14[::2]) for dx, r_ in ((-0.047, 0.026), (0.0, 0.034), (0.052, 0.024))], (True, True), 'nabe_f')
    namen.append(b.dazu(q, f_nabe, f'rad_{s}', stuecke=3, wie=wie and wie[1], bild=0.9, kaefig=0.006, fern=fern))
    # Speichen: oval, zur Felge schlanker, leicht nach außen gestellt
    for i in range(10):
        a = i / 10 * 2 * np.pi + 0.31 + 0.31416
        v = np.array([0, np.sin(a), -np.cos(a)])
        A_, B_ = M + v * 0.031 + [-0.004 * aussen, 0, 0], M + v * (R - 0.036) + [0.002 * aussen, 0, 0]
        sp = Balken(np.array([A_ + (B_ - A_) * t for t in np.linspace(0, 1, 6)]), lambda t: np.interp(t, [0, 0.12, 0.5, 1], [0.0185, 0.0170, 0.0150, 0.0145]), lambda t: np.interp(t, [0, 0.12, 0.2, 0.5, 1], [0.0250, 0.0240, 0.0190, 0.0165, 0.0165]), oben=(1, 0, 0),
                    kante=0.0055, name='speiche', saat=40 + i, mat=ho, uneben=0.0005, risse=0.8, stuecke=[0, 0.16, 1.0], enden=(False, False), ecken=6, rund=True)
        fern = sp.form([0, 1], 3, (False, False)) if i % 2 == 0 or True else False
        namen.append(b.balken(sp, f'rad_{s}', wie=wie and wie[2 + i], bild=0.55, fern=fern))
    return namen


def _kranzmuster(o, M):
    """Laufkranz so aufschneiden, dass Reifen, Seiten und Innenseite je ein langes Band ergeben (in Viertel geteilt)."""
    c = szene.punkte(o)[szene.dreiecke(o)].mean(1) - M
    r = np.hypot(c[:, 1], c[:, 2])
    v = ((np.arctan2(c[:, 1], c[:, 2]) + np.pi) / (np.pi / 2)).astype(int).clip(0, 3)
    art = np.where(r > R - 0.006, 0, np.where(r < R - 0.0395, 1, np.where(c[:, 0] > 0, 2, 3)))
    return art * 4 + v


def gestell(b):
    ei, br, em = EICHE(), BRETT(), EISEN()
    # Holme mit runden, blank gegriffenen Enden
    for s in (1, -1):
        form = lambda t: np.interp(t, [0, 0.80, 0.90, 1], [0.0300, 0.0290, 0.0235, 0.0235])  # noqa: E731
        hoch = lambda t: np.interp(t, [0, 0.45, 0.80, 0.90, 1], [0.0400, 0.0400, 0.0320, 0.0235, 0.0235])  # noqa: E731
        h = Balken(holmlinie(s * HOLM), form, hoch, kante=0.0042, name='holm', saat=1 + s, mat=ei, stuecke=[0, 0.30, 0.52, 0.62, 0.70, 0.78, 0.86, 0.93, 1.0], ton=0.03)
        P = szene.punkte(h.fein)
        gr = sk.weich(P[:, 1], -0.585, -0.635)
        F = np.ones((len(P), 3)) * (1 + 0.22 * gr[:, None]) * [1, 0.97, 0.92]
        szene.merkmal(h.fein, 'tonung', F)
        fern = h.form([0, 0.52, 0.72, 0.86, 1.0], 4)
        f = [h.fein]
        # Eisenring vor dem Griff, Zughaken
        for t in (0.835,):
            i = int(t * (len(h.D) - 1))
            q = _eckig_ring(h, i, 0.0012)
            bd = band(q, 0.0100, 0.0020, h.T[i], 'holmring', 4)
            material.zuweisen(bd, em)
            f.append(bd)
        b.dazu(h.leicht, f, 'wagen', muster=streifen, fern=fern, bild=0.9)
    # Achsbock und Achse
    a = Balken([(-0.208, 0, R + 0.0015), (0.208, 0, R + 0.0015)], 0.0480, 0.0470, oben=(0, 0, 1), kante=0.004, name='achsbock', saat=5, mat=ei, enden=(True, True))
    f = [a.fein]
    for s in (1, -1):                         # Bügel: Eisenbänder um Achse und Holm
        for dy in (0,):
            q = np.array([(s * 0.140, y, z) for y, z in ((-0.0255, 0.262), (0.0255, 0.262), (0.0255, 0.3105), (-0.0255, 0.3105))])
            bd = band(formen.kurve(np.vstack([q, q[:1]]) if False else _rund4(q, 0.004), 90), 0.0120, 0.0022, (1, 0, 0), 'buegel', 6)
            material.zuweisen(bd, em)
            f.append(bd)
    b.dazu(a.leicht, f, 'wagen', muster=streifen, bild=0.6, fern=a.form(1, 4))
    # Querhölzer
    for i, y in enumerate((-0.315, -0.115, 0.135, 0.350)):
        q = Balken([(-0.196, y, 0.3440), (0.196, y, 0.3440)], 0.0300, 0.0190, kante=0.0025, name='quer', saat=10 + i, mat=ei)
        b.balken(q, 'wagen', bild=0.5, fern=q.form(1, 4) if i in (0, 3) else False)
    # Bodenbretter
    rng = np.random.default_rng(3)
    x = -0.1585
    for i, br_ in enumerate((0.0560, 0.0490, 0.0580, 0.0505, 0.0545, 0.0490)):
        x0, x = x, x + br_
        y0, y1 = -0.338 + rng.uniform(-0.006, 0.004), 0.372 + rng.uniform(-0.004, 0.008)
        q = Balken([((x0 + x) / 2, y0, BODEN - 0.0065), ((x0 + x) / 2 + rng.uniform(-0.0008, 0.0008), y1, BODEN - 0.0065)], br_ - 0.0022, 0.0130, kante=0.0018, name='boden', saat=60 + i, mat=br, ecken=4, risse=1.3, ton=0.16, abgenutzt=0.35)
        f = [q.fein]
        for y in (-0.315, -0.115, 0.135, 0.350):
            for dx in (-0.016, 0.016):
                f.append(nagel(((x0 + x) / 2 + dx, y + rng.uniform(-0.004, 0.004), BODEN), (0, 0, 1), 0.0026, 0.0010, True, i))
                material.zuweisen(f[-1], em)
        b.dazu(q.leicht, f, 'wagen', muster=streifen, fern=False)
    # in der Ferne eine einzige Platte
    b.teile[-1]['fern'] = formen.quader((0, 0.017, BODEN - 0.0065), (0.159, 0.356, 0.0065), 0.0).netz('platte', 0.02) if False else _kasten((0, 0.017, BODEN - 0.0065), (0.159, 0.356, 0.0068))
    # Seitenwände: vier Rungen außen, zwei Bretter innen, leicht nach außen geneigt
    for s in (1, -1):
        n = np.array([s * np.cos(np.radians(12)), 0, -np.sin(np.radians(12))])        # Außenrichtung
        hoch = np.array([s * np.sin(np.radians(12)), 0, np.cos(np.radians(12))])
        fuss = np.array([s * 0.1640, 0, BODEN - 0.004])
        for i, (h0, h1, y0, y1) in enumerate(((0.006, 0.058, -0.333, 0.364), (0.070, 0.122, -0.329, 0.368))):
            m = fuss + hoch * (h0 + h1) / 2
            q = Balken([m + [0, y0 + 0.003 * s, 0], m + [0, 0.02, 0] + n * 0.0015 * (i * 2 - 1), m + [0, y1, 0]], h1 - h0, 0.0110, oben=n, kante=0.0016, name='wand', saat=80 + i + 5 * s, mat=br, ecken=4, risse=1.2, ton=0.14, abgenutzt=0.25)
            f = [q.fein]
            for y in (-0.300, -0.090, 0.130, 0.335):
                for dh in (-0.012, 0.012):
                    f.append(nagel(m + [0, y, 0] + hoch * dh - n * 0.0055, -n, 0.0026, 0.0010, True, i))
                    material.zuweisen(f[-1], em)
            b.dazu(q.leicht, f, 'wagen', muster=streifen, fern=q.form(1, 4))
        for i, y in enumerate((-0.300, -0.090, 0.130, 0.335)):
            u = fuss + n * 0.0135 + [0, y, 0]
            q = Balken([u - hoch * 0.026, u + hoch * (0.142 + 0.003 * np.sin(i * 7 + s))], 0.0215, 0.0160, oben=n, kante=0.0030, name='runge', saat=100 + i + 7 * s, mat=ei)
            f = [q.fein]
            if i in (0, 3):                                    # Eckbeschlag
                for h_ in (0.034, 0.096):
                    bd = Balken([u + hoch * h_ + [0, -0.013, 0] + n * 0.0084, u + hoch * h_ + [0, 0.013, 0] + n * 0.0084], 0.0110, 0.0016, oben=n, kante=0.0006, name='blech', mat=em, uneben=0.0003, risse=0)
                    szene.loeschen(bd.leicht)
                    f.append(bd.fein)
                    f.append(nagel(u + hoch * h_ + n * 0.0092, n, 0.0032, 0.0014, saat=i))
                    material.zuweisen(f[-1], em)
            b.dazu(q.leicht, f, 'wagen', muster=streifen, bild=0.8, fern=q.form(1, 3, (False, False)))
    # Stirnwände vorn und hinten
    for y, e in ((-0.3415, -1), (0.3745, 1)):
        for i, (h0, h1) in enumerate(((0.004, 0.058), (0.070, 0.124))):
            hm = (h0 + h1) / 2
            w = 0.159 + hm * np.tan(np.radians(12))
            q = Balken([(-w, y, BODEN + hm), (0, y + 0.0015 * e * (i * 2 - 1), BODEN + hm), (w, y, BODEN + hm)], h1 - h0, 0.0110, oben=(0, e, 0), kante=0.0016, name='stirn', saat=130 + i + 3 * e, mat=br, ecken=4, risse=1.2, ton=0.14, abgenutzt=0.25)
            b.dazu(q.leicht, [q.fein], 'wagen', muster=streifen, fern=q.form(1, 4))
        for i, x in enumerate((-0.085, 0.085)):
            q = Balken([(x, y + e * 0.0125, BODEN - 0.030), (x, y + e * 0.0125, BODEN + 0.134)], 0.0260, 0.0130, oben=(0, e, 0), kante=0.0025, name='leiste', saat=150 + i + 3 * e, mat=ei)
            f = [q.fein]
            for h_ in (0.018, 0.045, 0.084, 0.110):
                f.append(nagel((x + 0.004 * (-1) ** int(h_ * 1000), y + e * 0.0190, BODEN + h_), (0, e, 0), 0.0030, 0.0012, True, i))
                material.zuweisen(f[-1], em)
            b.dazu(q.leicht, f, 'wagen', muster=streifen, bild=0.8, fern=False)
    # Stützen vorn: hängen an den Holmen, tragen den Karren im Stand
    for s in (1, -1):
        q = Balken([(s * 0.150, -0.352, 0.338), (s * 0.150, *STUETZE)], 0.0170, 0.0130, oben=(1, 0, 0), kante=0.0030, name='stuetze', saat=170 + s, mat=ei)
        bo = nagel((s * 0.1585, -0.345, 0.317), (s, 0, 0), 0.0050, 0.0022)
        material.zuweisen(bo, em)
        b.dazu(q.leicht, [q.fein, bo], 'wagen', muster=streifen, bild=0.6, fern=False)
    # aufgeschossener Strick an der rechten Seitenwand
    from alltag_kleider import seil
    c = np.array([-0.2185, 0.020, BODEN + 0.062])
    n = np.array([-np.cos(np.radians(12)), 0, -np.sin(np.radians(12))])
    h = np.array([-np.sin(np.radians(12)), 0, np.cos(np.radians(12))])
    w = np.linspace(0, 2 * np.pi * 4, 220)
    rr = 0.043 + 0.0040 * np.sin(w * 0.77) + 0.0025 * np.sin(w * 2)
    L = c + np.outer(rr * 0.80 * np.sin(w), [0, 1, 0]) + np.outer(rr * 1.10 * np.cos(w), h) + np.outer(0.0045 * np.sin(w * 0.25 * 1.7) - 0.001, n)
    rs = seil(L, 0.0042)
    wk = np.linspace(0, 2 * np.pi, 60)
    wi = seil(c + h * 0.040 + np.outer(0.0095 * np.cos(wk * 1), [0, 0, 0]) + np.outer(0.0105 * np.sin(wk), n) + np.outer(0.0125 * np.cos(wk), h) + np.outer(np.linspace(-0.008, 0.008, 60), [0, 1, 0]), 0.0040)
    for q in (rs, wi):
        material.zuweisen(q, material.leinen('#a08a60', 'karrenseil', muster=0.7, schmutz=0.3))
    k = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    lage = lambda r, t: c + np.outer(r * 0.80 * np.sin(k), [0, 1, 0]) + np.outer(r * 1.10 * np.cos(k), h) + n * t  # noqa: E731
    q = ringnetz([lage(0.034, -0.005), lage(0.036, 0.005), lage(0.043, 0.0080), lage(0.051, 0.004), lage(0.0525, -0.005)], (False, False), 'rolle')
    b.dazu(q, [rs, wi], 'wagen', kaefig=0.012, stuecke=2, bild=1.1, fern=False)


def _kasten(m, h):
    P = np.array([(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float) * h + m
    F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = szene.netz('kasten', P, F)
    flaechen_normalen(o)
    return o


def _rund4(q, r):
    aus = []
    for i in range(4):
        a, m, z = q[i - 1], q[i], q[(i + 1) % 4]
        aus += [m + einheit(a - m) * r, m + (einheit(a - m) + einheit(z - m)) * r * 0.3, m + einheit(z - m) * r]
    return np.array(aus + aus[:1])[:-1].repeat(1, 0) if False else np.concatenate([np.linspace(aus[j], aus[(j + 1) % 12], 8, endpoint=False) for j in range(12)])


def _eckig_ring(h, i, mehr):
    from holzbau import _eckig
    b, k = float(h.fb(h.t[i])) + mehr, float(h.fh(h.t[i])) + mehr
    q = _eckig(80, b, k, h.kante)
    return h.D[i] + q[:, :1] * h.S[i] + q[:, 1:] * h.O[i]


# --- Ladung ---
def _dazu(b, wie, leicht, fein, gruppe, **kw):
    """Teil einer Ladung anmelden. wie = Namen eines gleichen Stücks, dessen Bild mitbenutzt wird (dann ohne feine Fassung)."""
    if wie is not None:
        for f in fein:
            szene.loeschen(f)
        fein = []
    return b.dazu(leicht, fein, 'wagen', gruppe, wie=wie, **kw)


def sack(b, mitte, richtung, laenge, breite, hoehe, saat, farbe, neigung=0.0, voll=1.0, wie=None):
    """Gefüllter Leinensack, liegend: prall, unten breitgedrückt, am Hals zugebunden mit offenem Schopf."""
    d = einheit([richtung[0], richtung[1], 0])
    q = np.array([-d[1], d[0], 0])
    k = np.array([0, 0, 1.0])
    m, n = 150, 160
    t = np.linspace(0, 1, m)
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    G = np.zeros((m, n, 3))
    rng = np.random.default_rng(saat)
    ph = rng.uniform(0, 6, 6)
    for i, a in enumerate(t):
        if a < 0.80:
            v = a / 0.80
            r = np.sin(np.pi * np.clip(0.06 + 0.90 * v, 0, 1)) ** 0.42 * (1 - 0.10 * v)
        else:
            v = (a - 0.80) / 0.20
            r = np.interp(v, [0, 0.15, 0.30, 0.42, 0.7, 1.0], [0.62, 0.36, 0.17, 0.17, 0.30, 0.42])
        if i == 0:
            r = 0.05
        x = laenge * (a * (0.86 if a < 0.8 else 1) + (0 if a < 0.8 else -0.112 + 0.0) - 0.45)
        c, s = np.cos(w), np.sin(w)
        e = 2.6
        kk = (np.abs(c) ** e + np.abs(s) ** e) ** (-1 / e)
        falten = 1 + 0.035 * np.sin(9 * w + ph[0]) * sk.weich(a, 0.60, 0.80) + 0.16 * np.sin(7 * w + ph[1]) * sk.weich(a, 0.84, 1.0)
        yy = c * kk * r * breite / 2 * falten
        zz = s * kk * r * hoehe / 2 * falten
        G[i] = mitte + d * x + np.outer(yy, q) + np.outer(zz, k)
    o = formen.aussen_richten(formen.ringe('sack', G, False, True))
    P = szene.punkte(o)
    rel = P - mitte
    z = rel[:, 2]
    P = P + np.outer(np.maximum(-z / hoehe * 2 - 0.2, 0) * 0.05 * np.sign(rel @ q) * breite * np.minimum(np.abs(rel @ q) / breite * 4, 1), q)       # drückt sich breit
    L_ = rel @ d
    P[:, 2] += neigung * L_ + 0.010 * np.sin(L_ / laenge * 5 + ph[2]) + 0.0045 * sk.rauschen(P, 11, 2, saat)
    P += 0.0050 * np.stack([sk.rauschen(P, 13, 2, saat + j) for j in (1, 2, 3)], 1)
    szene.setze_punkte(o, P)
    sp = np.linspace(0, n, 14, endpoint=False).astype(int)
    le = raster(o, n, (0, 4, 14, 34, 60, 86, 108, 122, 129, 140, 149), sp, (True, False), 'sack')
    le.data.shade_smooth()
    fe = raster(o, n, (0, 26, 98, 129), np.linspace(0, n, 6, endpoint=False).astype(int), (True, True), 'sack_f')
    fein_glatt(o)
    P = szene.punkte(o)
    rel = P - mitte
    na = np.abs(rel @ q) + (rel[:, 2] < 0) * 0
    hals = mitte + d * laenge * (0.80 * 0.86 - 0.45)
    h = sk.knitter(P, 15, 0.0030, saat) + sk.knitter(P + 3, 30, 0.0013, saat + 1) + 0.0008 * sk.rauschen(P, 60, 2, saat)
    dh = np.linalg.norm(P - hals, axis=1)
    wi = np.arctan2(rel[:, 2], rel @ q)
    h += 0.0030 * np.sin(17 * wi + 2 * np.sin(3 * wi)) * sk.weich(dh, 0.075, 0.02)
    seite = np.abs(np.abs(wi) - np.pi / 2 * 0) * 0.05                  # Seitennaht
    h += np.where(np.abs(rel[:, 2]) < 0.02, -0.0012 * np.exp(-((rel[:, 2] - 0.004) / 0.0012) ** 2) + 0.0010 * np.exp(-((rel[:, 2] - 0.0075) / 0.0018) ** 2), 0) * sk.weich(dh, 0.03, 0.06)
    sk.verschieben(o, h)
    szene.merkmal(o, 'fleck', np.clip(0.35 * sk.weich(rel[:, 2], 0.0, -hoehe / 2) + 0.30 * np.clip(sk.rauschen(P, 13, 2, saat + 5), 0, 1), 0, 1))
    if farbe[1]:                                                       # gewebte Streifen
        st = np.exp(-(((rel @ q) / 0.012) - 0) ** 6) * 0 + (np.abs(np.abs(rel @ q) - 0.018) < 0.0035)
        szene.merkmal(o, 'tonung', 1 - 0.55 * st[:, None] * np.array([0.6, 0.8, 0.5]))
    material.zuweisen(o, material.leinen(farbe[0], 'sackleinen' + farbe[0][1:], muster=1.5, schmutz=0.35))
    from alltag_kleider import seil
    w2 = np.linspace(0, 2 * np.pi * 2, 60)
    i = int(0.876 * m)
    c = szene.punkte(o).reshape(-1, 3)
    c = G[i].mean(0) + [0, 0, neigung * ((G[i].mean(0) - mitte) @ d) + 0.010 * np.sin(((G[i].mean(0) - mitte) @ d) / laenge * 5 + ph[2])]
    r0 = 0.17 * breite / 2 * 1.25
    s_ = seil(c + np.outer(np.cos(w2) * r0, q) + np.outer(np.sin(w2) * r0 * hoehe / breite * 1.0, k) + np.outer(np.linspace(-0.004, 0.004, 60), d), 0.0028)
    material.zuweisen(s_, material.leinen('#8a744d', 'sackschnur', muster=0.7))
    return _dazu(b, wie, le, [o, s_], 'saecke', kaefig=0.010, stuecke=3, fern=fe)


def fein_glatt(o):
    szene.unterteilen(o, 1)


def saecke(b):
    z = BODEN
    n = [sack(b, np.array([-0.072, 0.205, z + 0.052]), (-0.12, -1.0), 0.330, 0.158, 0.112, 1, ('#a8946c', False)),
         sack(b, np.array([0.078, 0.212, z + 0.054]), (0.08, -1.0), 0.320, 0.152, 0.116, 2, ('#9a8c74', True)),
         sack(b, np.array([-0.040, 0.220, z + 0.142]), (0.55, -1.0), 0.310, 0.156, 0.108, 3, ('#b09a70', False), neigung=0.05),
         sack(b, np.array([0.072, 0.262, z + 0.150]), (-1.0, -0.35), 0.280, 0.140, 0.100, 4, ('#978565', False), neigung=0.04)]
    # vorn noch einmal dieselben Säcke, anders gelegt
    sack(b, np.array([0.074, -0.118, z + 0.052]), (0.10, 1.0), 0.330, 0.158, 0.112, 1, ('#a8946c', False), wie=n[0])
    sack(b, np.array([-0.078, -0.125, z + 0.054]), (-0.06, 1.0), 0.320, 0.152, 0.116, 2, ('#9a8c74', True), wie=n[1])
    sack(b, np.array([0.004, -0.135, z + 0.146]), (0.85, 1.0), 0.310, 0.156, 0.108, 3, ('#b09a70', False), neigung=-0.04, wie=n[2])
    sack(b, np.array([-0.006, 0.050, z + 0.132]), (1.0, 0.12), 0.280, 0.140, 0.100, 4, ('#978565', False), wie=n[3])


def kiste(b, wo=(-0.076, -0.205), dreh=0.05, wie=None):
    """Vernagelte Kiste mit Leisten, Deckel und Tragstricken."""
    br, em = material.holz('#96794e', 'kistenholz', schmutz=0.2), EISEN()
    m, X, Y, Z = np.array([wo[0], wo[1], BODEN + (wo[2] if len(wo) > 2 else 0)]), 0.066, 0.102, 0.150
    c, s = np.cos(dreh), np.sin(dreh)
    namen = []
    dr = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    ab = lambda *p: m + dr @ np.array(p, float)  # noqa: E731
    vx, vy = dr[:, 0], dr[:, 1]

    def brett(a, e, breite, dick, oben, saat, nag=(), **kw):
        q = Balken([a, e], breite, dick, oben=oben, kante=0.0014, name='brett', saat=saat, mat=br, ecken=kw.pop('ecken', 4), risse=1.1, ton=0.13, abgenutzt=0.2)
        f = [q.fein]
        for p, n in nag:
            f.append(nagel(p, n, 0.0026, 0.0010, True, saat))
            material.zuweisen(f[-1], em)
        namen.append(_dazu(b, wie and wie[len(namen)], q.leicht, f, 'kiste', muster=streifen, fern=False, **kw))
    k = 0
    for i, (z0, z1) in enumerate(((0.002, 0.047), (0.0485, 0.0935), (0.095, 0.139))):
        zm, h = (z0 + z1) / 2, z1 - z0
        for sg in (1, -1):
            brett(ab(sg * X, -Y, zm), ab(sg * X, Y, zm), h, 0.0085, vx * sg, 200 + k)
            brett(ab(-X + 0.004, sg * (Y - 0.004), zm), ab(X - 0.004, sg * (Y - 0.004), zm), h, 0.0085, vy * sg, 220 + k)
            k += 1
    for sx in (1, -1):
        for sy in (1, -1):
            p = lambda z, sx=sx, sy=sy: (ab(sx * (X + 0.0045), sy * (Y - 0.016), z), vx * sx)  # noqa: E731
            brett(ab(sx * (X + 0.0080), sy * (Y - 0.016), 0.001), ab(sx * (X + 0.0080), sy * (Y - 0.016), 0.139), 0.0220, 0.0075, vx * sx, 240 + sx + 2 * sy, [(ab(sx * (X + 0.0118), sy * (Y - 0.016) + d, z), vx * sx) for z in (0.02, 0.068, 0.115) for d in (0.005,)], ecken=8, bild=0.8)
    for i, (x0, x1) in enumerate(((-0.077, -0.027), (-0.0255, 0.0245), (0.026, 0.077))):
        brett(ab((x0 + x1) / 2, -Y - 0.008, Z - 0.0055), ab((x0 + x1) / 2, Y + 0.008, Z - 0.0055), x1 - x0, 0.0095, (0, 0, 1), 260 + i, [(ab((x0 + x1) / 2 + dx, y, Z - 0.0008), (0, 0, 1)) for dx in (-0.014, 0.014) for y in (-Y + 0.002, Y - 0.002)])
    for sy in (1, -1):
        brett(ab(-X - 0.006, sy * 0.062, Z + 0.0030), ab(X + 0.006, sy * 0.062, Z + 0.0030), 0.0230, 0.0075, (0, 0, 1), 270 + sy, [(ab(x, sy * 0.062, Z + 0.0068), (0, 0, 1)) for x in (-0.048, 0.0, 0.048)], ecken=8, bild=0.8)
    fk = _kasten((0, 0, Z / 2), (X + 0.006, Y + 0.003, Z / 2 + 0.002))
    szene.setze_punkte(fk, szene.punkte(fk) @ dr.T + m)
    b.teile[-1]['fern'] = fk
    return namen


def fass(b, wo=(0.083, -0.215), wie=None):
    """Kleines Fass aus Dauben mit vier Eisenreifen, Deckel mit Spund."""
    ho, em = material.holz('#7b5a36', 'dauben', schmutz=0.25), EISEN()
    M = np.array([*wo, BODEN])
    H, r0, r1 = 0.196, 0.058, 0.0715
    rad_ = lambda z: r0 + (r1 - r0) * (1 - ((z / H) * 2 - 1) ** 2)  # noqa: E731
    n, m, D = 256, 90, 16
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ri = np.stack([np.sin(w), -np.cos(w), 0 * w], 1)
    zz = np.linspace(0, H, m)
    ks = [M + ri * (rad_(0) - 0.012) + [0, 0, 0.004]] + [M + ri * rad_(z) + [0, 0, z] for z in zz] + [M + ri * (rad_(H) - 0.0075) + [0, 0, H], M + ri * (rad_(H) - 0.0085) + [0, 0, H - 0.011], M + ri * (rad_(H) - 0.011) + [0, 0, H - 0.0115]]
    ks += [M + ri * k + [0, 0, H - 0.0115] for k in np.linspace(rad_(H) - 0.014, 0.0005, 40)]
    o = formen.aussen_richten(formen.ringe('fass', np.array(ks), False, True))
    P = szene.punkte(o)
    d = P - M
    r, a = np.hypot(d[:, 0], d[:, 1]), np.arctan2(d[:, 0], -d[:, 1])
    deck = (r < rad_(H) - 0.0118) & (d[:, 2] > H / 2)
    j = a / (2 * np.pi) * D
    nr_ = np.floor(j).astype(int) % D
    fu = np.abs((j + 0.5) % 1 - 0.5) / D * 2 * np.pi * r
    jd = d[:, 0] / 0.0245 + 0.3
    fd = np.abs((jd + 0.5) % 1 - 0.5) * 0.0245
    szene.merkmal(o, 'faser', np.where(deck[:, None], np.c_[d[:, 0], d[:, 2], d[:, 1]] + np.floor(jd)[:, None] * [0.7, 0.3, 1.1], np.c_[(j % 1) * 0.026 + nr_ * 0.37, r - 0.06, d[:, 2] + nr_ * 0.61]))
    rng = np.random.default_rng(8)
    to = rng.uniform(0.80, 1.14, D)[nr_]
    to = np.where(deck, rng.uniform(0.85, 1.1, 12)[np.floor(jd).astype(int) % 12] * 0.92, to)
    fug = np.where(deck, fd, fu)
    szene.merkmal(o, 'tonung', (to * (1 - 0.6 * np.exp(-(fug / 0.0009) ** 2)))[:, None] * [1, 0.98, 0.94])
    sk.verschieben(o, -0.0014 * np.exp(-(fug / 0.0010) ** 2) + 0.0006 * sk.rauschen(P, 40, 2, 4) + 0.0004 * sk.rauschen(np.c_[d[:, :2] * 1, d[:, 2] * 0.1], 220, 2, 5))
    material.zuweisen(o, ho)
    f = [o]
    for z, br_ in ((0.012, 0.0140), (0.050, 0.0120), (H - 0.050, 0.0120), (H - 0.012, 0.0140)):
        bd = band(M + ri * (rad_(z) - 0.0004) + [0, 0, z], br_, 0.0020, (0, 0, 1), 'reif', int(z * 1000))
        material.zuweisen(bd, em)
        f.append(bd)
        f.append(nagel(M + np.array([0.35, -0.937, 0]) * (rad_(z) + 0.0014) + [0, 0, z], (0.35, -0.937, 0), 0.0030, 0.0014))
        material.zuweisen(f[-1], em)
    sp = formen.aussen_richten(formen.ringe('spund', np.array([M + ri[::8] * k + [0, 0, H - 0.0115 + z] + [0.024, 0, 0] for k, z in ((0.0095, -0.001), (0.0088, 0.0060), (0.0075, 0.0072), (0.0003, 0.0074))])))
    material.zuweisen(sp, material.holz('#a58a5e', 'spundholz'))
    f.append(sp)
    k = np.linspace(0, n, 16, endpoint=False).astype(int)
    kr = lambda r_, z, k=k: M + ri[k] * r_ + [0, 0, z]  # noqa: E731
    le = ringnetz([kr(rad_(0) + 0.0008, 0.0), *[kr(rad_(z) + 0.0010, z) for z in (0.032, 0.068, 0.098, 0.128, 0.164)], kr(rad_(H) + 0.0008, H), kr(rad_(H) - 0.0080, H), kr(rad_(H) - 0.0090, H - 0.0115, k[::2])], (True, True), 'fass')
    le.data.shade_smooth()
    fe = ringnetz([kr(r0, 0.0, k[::2]), kr(r1, H / 2, k[::2]), kr(r0, H, k[::2])], (True, True), 'fass_f')
    return _dazu(b, wie, le, f, 'fass', kaefig=0.006, stuecke=4, bild=1.8, fern=fe)


def staemme(b):
    """Sechs gefällte Stämme mit rissiger Rinde und hellen Schnittflächen, die oberen schauen hinten etwas heraus."""
    ri = material.holz('#5b4a3a', 'rinde', schmutz=0.45, relief=1.6)
    z, namen = BODEN, []
    for i, (x, zz, r, y0, y1, w) in enumerate(((-0.104, 0.050, 0.0490, -0.310, 0.345, 0.008), (0.000, 0.052, 0.0510, -0.305, 0.340, -0.008), (0.104, 0.049, 0.0480, -0.300, 0.348, 0.004), (-0.096, 0.150, 0.0490, -0.255, 0.450, -0.008), (0.004, 0.153, 0.0490, -0.300, 0.415, 0.008), (0.101, 0.149, 0.0480, -0.270, 0.440, 0.004))):
        wie = None if i < 2 else namen[i % 2]
        L = np.array([(x + w * np.sin(3 * t), y0 + (y1 - y0) * t, z + zz + 0.004 * np.sin(5 * t + i)) for t in np.linspace(0, 1, 7)])
        q = Balken(L, lambda t, r=r: 2 * r * (1 - 0.14 * t), lambda t, r=r: 2 * r * (1 - 0.14 * t), name='stamm', saat=300 + i, mat=ri, uneben=0.0022, risse=1.6, rund=True, ecken=10, stuecke=3, ton=0.05)
        o = q.fein
        P = szene.punkte(o)
        a = (P[:, 1] - y0) / (y1 - y0)
        # längs laufende Rindenfurchen, an den Enden helles Holz mit Jahresringen
        ende = (a < 0.004) | (a > 0.996)
        t = np.clip(a, 0, 1)
        C = np.stack([np.interp(t, np.linspace(0, 1, 7), L[:, k]) for k in range(3)], 1)
        d = P - C
        wi = np.arctan2(d[:, 0], d[:, 2])
        fu = sk.weich(sk.grate(np.c_[np.sin(wi) * 0.16, np.cos(wi) * 0.16, P[:, 1] * 0.35], 34, 3, 310 + i), 0.62, 0.95)
        sk.verschieben(o, np.where(ende, 0, -0.0042 * fu + 0.0016 * sk.rauschen(P, 70, 2, i)))
        to = (1.10 - 0.55 * fu)[:, None] * np.array([1, 0.97, 0.92])
        szene.merkmal(o, 'tonung', np.where(ende[:, None], np.array([3.4, 3.1, 2.5]), to))
        namen.append(_dazu(b, wie, q.leicht, [o], 'staemme', muster=streifen, bild=0.8, kaefig=0.009, stuecke=2, fern=q.form([0, 1], 6)))


def steine(b):
    """Grob behauene Bruchsteine, in zwei Lagen geschichtet."""
    st = material.schlicht('#8f8b82', 0.92, 0.0, 'bruchstein', relief=0.5)
    rng = np.random.default_rng(77)
    lage = [(x, y, 0.0) for y in (-0.255, -0.120, 0.015, 0.150, 0.285) for x in (-0.078, 0.078)] + [(x, y, 0.082) for y, x in ((-0.190, -0.070), (-0.180, 0.080), (-0.045, 0.010), (0.085, -0.075), (0.090, 0.078), (0.225, -0.076), (0.230, 0.074))]
    namen = []
    for i, (x, y, h) in enumerate(lage):
        k = i % 4 if i >= 4 else None
        a = rng.uniform(-0.16, 0.16)
        l, br, ho = [(0.142, 0.116, 0.080), (0.132, 0.122, 0.074), (0.146, 0.108, 0.084), (0.128, 0.118, 0.078)][i % 4]
        d = np.array([np.cos(a), np.sin(a), 0]) * l / 2 * (1 if i % 3 else -1)
        m = np.array([x + rng.uniform(-0.005, 0.005), y + rng.uniform(-0.006, 0.006), BODEN + h + ho / 2 + 0.001])
        q = Balken([m - d, m + d], br, ho, kante=0.013, name='stein', saat=340 + i, mat=st, uneben=0.0030, risse=0.0, ecken=8, ton=0.05, schritt=0.0030)
        o = q.fein
        P = szene.punkte(o)
        sk.verschieben(o, 0.0040 * sk.rauschen(P, 17, 2, 350 + i) + 0.0022 * np.abs(sk.rauschen(P, 48, 3, 360 + i)) - 0.0030 * sk.weich(sk.grate(P, 26, 2, 370 + i), 0.86, 0.98))
        g = np.clip(1.0 + 0.30 * sk.rauschen(P, 20, 3, 380 + i) + 0.22 * sk.rauschen(P, 160, 2, 390 + i), 0.45, 1.5)
        szene.merkmal(o, 'tonung', g[:, None] * (1 + rng.uniform(-0.10, 0.10)) * np.array([1.0, 0.985, 0.94]))
        namen.append(_dazu(b, None if k is None else namen[k], q.leicht, [o], 'steine', muster=streifen, bild=0.9, kaefig=0.012, stuecke=2, fern=q.form([0, 1], 4)))


# --- Bewegung ---
def abgestellt():
    """Neigung (Grad), bei der der Karren vorn auf seinen Stützen steht."""
    y, z = STUETZE[0], STUETZE[1] - R
    w = np.linspace(0, 25, 2501)
    r = np.radians(w)
    return float(w[np.argmax(y * np.sin(r) + z * np.cos(r) < -R + 0.0015)])


KNOCHEN = [('wurzel', None, (0, 0, 0), (0, 0, 0.1)), ('wagen', 'wurzel', (0, 0, R), (0, 0, R + 0.1)),
           ('rad_l', 'wurzel', (SPUR, 0, R), (SPUR + 0.08, 0, R)), ('rad_r', 'wurzel', (-SPUR, 0, R), (-SPUR - 0.08, 0, R))]


def bewegungen(rig):
    B = []
    for name, wer, umdrehungen in (('rollen_schwer', 'ziehen', 1), ('rollen', 'ziehen_leer', 1)):
        schritte = masse.ZIEHEN[wer]['schritte']
        dauer = masse.ZIEHEN[wer]['dauer'] * schritte
        weg = 2 * np.pi * R * umdrehungen
        b = bw.Bewegung(rig, name, dauer, weg)
        b.extra = dict(rollt=True)

        def dreh_(ph, R_, t, name=name, schritte=schritte, u=umdrehungen):
            for s in 'lr':
                R_[rig.nr[f'rad_{s}']] = formen.drehung('x', 360 * u * ph)
            R_[rig.nr['wagen']] = formen.drehung('x', -nicken(name, ph, schritte)) @ formen.drehung('y', 0.35 * np.sin(2 * np.pi * ph) + 0.25 * np.sin(2 * np.pi * ph * 3 + 1))
        b.zusatz.append(dreh_)
        B.append(b)
    b = bw.Bewegung(rig, 'stehen', 4.0, 0.0)

    def ruht(ph, R_, t):                         # abgestellt: der Karren kippt nach vorn auf seine Stützen und gibt kaum sichtbar nach
        R_[rig.nr['wagen']] = formen.drehung('x', abgestellt() + 0.04 * np.sin(2 * np.pi * ph))
    b.zusatz.append(ruht)
    B.append(b)
    return B


LADUNG = ['saecke', 'kiste', 'fass', 'staemme', 'steine']

if __name__ == '__main__':
    opt = dict(w.split('=', 1) for w in sys.argv[1:] if '=' in w)
    b = Bau('karren', 'karren')
    namen = rad(b, 'l')
    rad(b, 'r', namen)
    gestell(b)
    saecke(b)
    k = kiste(b)
    for wo, d in (((0.079, -0.200), -0.03), ((-0.077, 0.022), -0.04), ((0.078, 0.030), 0.06), ((0.004, 0.235), 1.52), ((0.012, -0.085, 0.158), 0.42)):
        kiste(b, wo, d, k)
    f = fass(b, (0.079, -0.238))
    for wo in ((-0.077, -0.232), (0.076, -0.082), (-0.079, -0.076), (0.078, 0.076), (-0.076, 0.082), (0.077, 0.236), (-0.078, 0.240)):
        fass(b, wo, f)
    staemme(b)
    steine(b)
    melde('Dreiecke', b.zahl())
    if 'bild' in opt:
        schau(opt['bild'], b.feine([None, opt['nur']] if 'nur' in opt else None), strahlen=int(opt.get('strahlen', 10)), ziel=(0, -0.1, 0.28), abstand=2.3, hoehe=22)
    if 'leicht' in opt:
        schau(opt['leicht'], [t['leicht'] for t in b.teile if 'nur' not in opt or t['gruppe'] in (None, opt['nur'])], strahlen=6, ziel=(0, -0.1, 0.28), abstand=2.3, hoehe=22)
    if 'nurbild' not in sys.argv:
        b.abwickeln()
        if 'fertig' not in sys.argv:            # „fertig“: vorhandene Bilder aus dem Lager nehmen
            b.backen(ueber=1 if 'probe' in sys.argv else 2, ao=6 if 'probe' in sys.argv else 16)
        ok = b.fertig(KNOCHEN, bewegungen, opt.get('ziel'), teile={k: ['stehen', 'rollen_schwer'] if k == 'saecke' else [] for k in LADUNG},
                      ladung=LADUNG, zieher=dict(figur='karrenzieher', versatz=[0, 0, ACHSE]), griffe=[[HOLM, GRIFF_Z, -GRIFF_Y], [-HOLM, GRIFF_Z, -GRIFF_Y]])
        sys.exit(0 if ok else 1)
