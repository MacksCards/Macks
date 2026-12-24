"""Die Gebäude und der Hausrat des Dorfs der Ilvari – eigene, erfundene Bauweise.

Leitgedanke: ein Volk von Bootsbauern und Flechtern. Die Dächer sind geformt wie umgedrehte Bootsrümpfe mit hochgezogenem
Bug, die Wände sind geflochten, die Pfosten tragen geschnitzte Wellen und Fischschuppen. Keine Masken, keine Totenköpfe.

  huette_a   Bootsdach-Hütte: Giebel mit Vordach, Podest, Flechtwände
  huette_b   Rundhütte: Rutenwand, rundes Dach, über der Tür hochgezogen
  huette_c   Werkhütte: tiefes Vordach nach vorn, darunter Webrahmen und Bank, daneben Fische zum Trocknen
  haeuptling große Halle: zweistufiges Dach, Vorhalle mit vier Schnitzpfosten, Vorplatz mit zwei Bugpfosten
  teile      Feuerstelle, Bänke, Boote, Netzgestell, Fischgestell, Vorräte (einzeln, das Spiel stellt sie auf)
"""
import numpy as np
from .netzbau import Bau, kurve, dreh_z, einheit
from .streifen import hoehe

HELL = 1.0


# ---------- kleine Teile ----------
def korb(b, x, y, r, h, z=0.0, deckel=False, inhalt=None, oval=1.0):
    p = [(r * 0.02, z), (r * 0.72, z), (r * 0.95, z + h * 0.35), (r, z + h * 0.7), (r * 0.90, z + h)]
    b.dreh((x, y, 0), p, 'korb', 12, u_teile=0.25, v=(0.0, 0.05, 0.45, 0.75, 1.0), oval=oval, winkel=b.r.uniform(0, 360))
    b.dreh((x, y, 0), [(r * 0.90, z + h), (r * 0.84, z + h * 0.97), (r * 0.80, z + h * 0.62), (0.0, z + h * 0.58)], 'korb', 12, farbe=0.62, v=(0.98, 0.9, 0.4, 0.2), oval=oval)
    if deckel:
        b.dreh((x, y, 0), [(r * 1.02, z + h * 0.98), (r * 0.98, z + h * 1.06), (r * 0.5, z + h * 1.22), (r * 0.14, z + h * 1.27), (r * 0.12, z + h * 1.38), (0, z + h * 1.42)], 'korb', 12, v=(0.1, 0.2, 0.7, 0.9, 0.95, 1.0), oval=oval)
    elif inhalt:
        for i in range(11):
            a, q = i * 2.4, np.sqrt((i + 0.4) / 11) * r * 0.68
            s = r * 0.27 * b.r.uniform(0.85, 1.15)
            c = np.array([x + np.cos(a) * q, y + np.sin(a) * q * oval, z + h * (0.86 - 0.25 * (q / r) ** 2)])
            b.dreh(c, [(0, -s), (s * 0.8, -s * 0.55), (s, 0), (s * 0.75, s * 0.6), (0, s)], 'ton', 6, farbe=np.asarray(inhalt) * b.r.uniform(0.8, 1.1), v=(0.8, 0.85, 0.9, 0.95, 1.0))


def krug(b, x, y, r, h, z=0.0, farbe=1.0, neig=None):
    p = np.array([(0.30, 0), (0.62, 0.06), (0.95, 0.32), (1.0, 0.50), (0.86, 0.70), (0.50, 0.86), (0.44, 0.92), (0.56, 1.0)]) * (r, h)
    p[:, 1] += z
    b.dreh((x, y, 0), p, 'ton', 14, farbe=farbe, u_teile=0.125, v=(0.0, 0.05, 0.38, 0.62, 0.86, 0.94, 0.97, 1.0), winkel=b.r.uniform(0, 360))
    b.dreh((x, y, 0), [(r * 0.56, z + h), (r * 0.46, z + h * 0.985), (r * 0.36, z + h * 0.88), (0, z + h * 0.84)], 'ton', 14, farbe=0.35, v=(1, 0.98, 0.96, 0.95))


def steine(b, punkte, r, z=0.0, flach=0.7, seiten=7):
    for x, y in punkte:
        s = r * b.r.uniform(0.75, 1.25)
        ov = b.r.uniform(0.7, 1.0)
        b.dreh((x, y, z), [(s * 0.85, -s * 0.3), (s, s * flach * 0.25), (s * 0.82, s * flach * 0.75), (s * 0.4, s * flach), (0, s * flach * 1.04)], 'stein', seiten,
               farbe=b.r.uniform(0.78, 1.08), unruhe=0.10, oval=ov, winkel=b.r.uniform(0, 360), v=(0.05, 0.3, 0.6, 0.85, 1.0))


def pfosten(b, x, y, z0, z1, r, schnitz=False, seil=True, seiten=8, neig=(0, 0)):
    a, e = np.array([x, y, z0]), np.array([x + neig[0], y + neig[1], z1])
    if schnitz:
        # Schnitzwerk läuft einmal ganz herum, Naht hinten
        b.rohr([a, a + (e - a) * 0.5, e], [r * 1.06, r, r * 0.92], 'schnitz', max(seiten, 12), teile=2, naht=90, um_u=b.r.integers(0, 8) * 0.25, v=(0.03, 0.97))
        for t in (0.04, 0.93):
            p = a + (e - a) * t
            b.wicklung(p, p + einheit(e - a) * 0.045, r * 1.12, 10)
    else:
        b.rohr([a, (a + e) / 2 + b.r.normal(0, r * 0.18, 3) * (1, 1, 0), e], [r * 1.08, r, r * 0.9], 'stamm', seiten, teile=2, unruhe=0.05, farbe=b.r.uniform(0.85, 1.05))
        if seil:
            p = e - einheit(e - a) * 0.05
            b.wicklung(p, p + einheit(e - a) * 0.032, r * 1.16, 8)


def bugspitze(b, fuss, richtung, h, r, farbe=1.0):
    """Hochgezogener Bug mit eingerollter Welle – das Zeichen des Dorfs, auf First und Vorplatzpfosten."""
    d = einheit(np.r_[np.asarray(richtung, float), 0.0])
    w = np.linspace(0, 1, 9)
    pts = [np.asarray(fuss, float) + d * (h * 0.10 * t) + np.array([0, 0, h * 0.52 * t]) for t in w[:4]]
    m = pts[-1] + d * h * 0.17 + np.array([0, 0, h * 0.10])
    r0 = np.linalg.norm(pts[-1] - m)
    a0 = np.arctan2(pts[-1][2] - m[2], (pts[-1] - m) @ d)
    for i in range(1, 10):
        a = a0 - i * np.radians(41)
        q = r0 * (1 - i * 0.074)
        pts.append(m + d * np.cos(a) * q + np.array([0, 0, np.sin(a) * q]))
    n = len(pts)
    b.rohr(pts, np.r_[np.linspace(r, r * 0.80, 4), np.linspace(r * 0.76, r * 0.26, n - 4)], 'stamm', 7, teile=16, farbe=np.array([1.0, 0.93, 0.82]) * farbe)


def matte_h(b, a, c, breit, farbe=1.0, woelb=0.0, teile=4):
    """hängende Matte: Oberkante von a nach c, Länge nach unten = breit."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    l = np.linalg.norm(c - a)
    d = np.array([0, 0, breit])
    b.tafel(a - d, c - d, c, a, 'matte', (0.0, l * 1.0), (0.0, 1.0), farbe, (teile, 2), woelb)


def fische(b, a, c, n, lang=0.14):
    """Reihe Fische an einer Stange."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = einheit(c - a)
    for i in range(n):
        p = a + (c - a) * (i + 0.5) / n + t * b.r.normal(0, 0.006)
        k = b.r.integers(0, 4) * 0.125
        w, l = 0.030, lang * b.r.uniform(0.85, 1.1)
        dr = b.r.normal(0, 0.35)
        q = einheit(t + np.array([-t[1], t[0], 0]) * dr) * w
        d = np.array([b.r.normal(0, 0.006), b.r.normal(0, 0.006), -l])
        b.tafel(p + d - q, p + d + q, p + q, p - q, 'rest', (k + 0.004, k + 0.121), (0.0, 1.0), b.r.uniform(0.85, 1.1), (2, 1), 0.012)


def gestell(b, x, y, breit, h, grad=0.0, reihen=2, fisch=True):
    """Trockengestell: zwei Böcke, Querstangen, Fische."""
    ri = np.array([np.cos(np.radians(grad)), np.sin(np.radians(grad)), 0])
    qu = np.array([-ri[1], ri[0], 0])
    m = np.array([x, y, 0.0])
    for s in (-1, 1):
        e = m + ri * s * breit / 2
        for k in (-1, 1):
            b.rohr([e + qu * k * h * 0.30 + (0, 0, -0.03), e - qu * k * h * 0.05 + (0, 0, h * 1.10)], [0.014, 0.011], 'stamm', 5, farbe=b.r.uniform(0.85, 1.05))
        b.wicklung(e + (0, 0, h * 0.90), e + (0, 0, h * 0.99), 0.024, 6)
    zz = [h * 0.96, h * 0.62][:reihen]
    for i, z in enumerate(zz):
        for k in ((0,) if i == 0 else (-1, 1)):
            o = qu * k * h * 0.11
            a, c = m - ri * (breit / 2 + 0.06) + o + (0, 0, z), m + ri * (breit / 2 + 0.06) + o + (0, 0, z)
            b.rohr([a, (a + c) / 2 - (0, 0, 0.008), c], 0.0095, 'stamm', 5, teile=2)
            if fisch:
                fische(b, a + ri * 0.08 - (0, 0, 0.004), c - ri * 0.08 - (0, 0, 0.004), int(breit / 0.075), 0.15 if i == 0 else 0.13)


def podest(b, x0, x1, y0, y1, z, steinr=0.055, vorn_seil=False):
    """Bohlenboden auf Balken und Steinen."""
    n = max(3, int(round((y1 - y0) / 0.105)))
    d = (y1 - y0) / n
    for i in range(n):
        y = y0 + (i + 0.5) * d
        u = b.r.normal(0, 0.012, 2)
        b.brett((x0 + u[0], y, z + b.r.normal(0, 0.0025)), (x1 + u[1], y, z + b.r.normal(0, 0.0025)), d * 0.94, 0.026, farbe=b.r.uniform(0.82, 1.06))
    for x in (x0 + 0.07, x1 - 0.07):       # kurze Pfähle: am Hang und am Ufer steht das Podest darauf
        for y in (y0 + 0.10, y1 - 0.10):
            b.rohr([(x, y, -0.26), (x, y, z - 0.05)], 0.030, 'stamm', 7, farbe=0.8, deckel=False)
    for x in (x0 + 0.06, x1 - 0.06):
        b.rohr([(x, y0 - 0.03, z - 0.05), (x, y1 + 0.03, z - 0.05)], 0.030, 'stamm', 7, farbe=0.9)
        steine(b, [(x + b.r.normal(0, 0.01), y) for y in np.linspace(y0 + 0.06, y1 - 0.06, max(2, int((y1 - y0) / 0.33) + 1))], steinr, 0.0, max(0.5, (z - 0.055) / steinr * 0.95))


def wand(b, a, c, z0, z1, art='flecht', teile=3, woelb=0.0, u0=None, farbe=1.0):
    a, c = np.asarray(a, float), np.asarray(c, float)
    l = np.linalg.norm(c - a)
    h = z1 - z0
    H = hoehe(art)
    k = np.ceil(h / H * 0.999)
    u = b.r.uniform(0, 2) if u0 is None else u0
    f = H * k / h          # Muster so dehnen, dass es genau aufgeht
    for i in range(int(k)):
        za, zc = z0 + h * i / k, z0 + h * (i + 1) / k
        b.tafel((*a, za), (*c, za), (*c, zc), (*a, zc), art, (u, u + l * f), (0.0, 1.0), farbe, (teile, 1), woelb)


def tuer(b, x, y, z, breit, h, matte=0.45, tiefe=0.16):
    """Türöffnung in einer Wand, die nach −y schaut: dunkler Innenraum, Rahmen, halb hochgerollte Matte."""
    b.tafel((x - breit / 2, y + tiefe, z), (x + breit / 2, y + tiefe, z), (x + breit / 2, y + tiefe, z + h), (x - breit / 2, y + tiefe, z + h), 'flecht', (0, breit), (0.2, 0.8), 0.10)
    for s in (-1, 1):
        b.tafel((x + s * breit / 2, y, z), (x + s * breit / 2, y + tiefe, z), (x + s * breit / 2, y + tiefe, z + h), (x + s * breit / 2, y, z + h), 'flecht', (0, tiefe), (0.2, 0.8), 0.22)
        b.rohr([(x + s * (breit / 2 + 0.012), y - 0.012, z), (x + s * (breit / 2 + 0.012), y - 0.012, z + h + 0.02)], 0.021, 'stamm', 7)
    b.brett((x - breit / 2 - 0.06, y - 0.014, z + h + 0.045), (x + breit / 2 + 0.06, y - 0.014, z + h + 0.045), 0.030, 0.060, streifen='fries', u0=0.0)
    if matte:
        m = h * matte
        matte_h(b, (x - breit / 2 + 0.01, y - 0.002, z + h), (x + breit / 2 - 0.01, y - 0.002, z + h), m, 0.95, 0.01, 2)
        b.rohr([(x - breit / 2 - 0.004, y - 0.012, z + h - m), (x + breit / 2 + 0.004, y - 0.012, z + h - m)], 0.021, 'matte', 7, v=(0.3, 0.7))


# ---------- Dachformen ----------
def bootsdach(xr, zt, zf, y0, y1, bug=0.18, heck=0.10, bauch=0.32, einzug=0.18, steig=0.05):
    """Dachfläche wie ein umgedrehter Rumpf: First entlang y, an beiden Enden hochgezogen, Seiten rund gewölbt.
    xr = halbe Breite an der Traufe, zt = Höhe der Traufe, zf = Firsthöhe. Rückgabe: f(seite)(s, t)."""
    def mach(seite):
        def f(s, t):
            s, t = np.asarray(s, float), np.asarray(t, float)
            q = 2 * s - 1                                    # −1 vorn, +1 hinten
            hoch = np.where(q < 0, bug, heck) * np.abs(q) ** 2.6
            first = zf + hoch
            traufe = zt + steig * np.abs(q) ** 2
            br = xr * (1 - einzug * np.abs(q) ** 2.4)
            tt = np.clip(t, 0, 1.2)
            # Querschnitt: am First rund, unten steiler – Mischung aus Gerade und Kreisbogen
            x = br * ((1 - bauch) * tt + bauch * np.sin(np.clip(tt, 0, 1) * np.pi / 2) + np.maximum(tt - 1, 0) * bauch * 0.3)
            z = first + (traufe - first) * ((1 - bauch) * tt + bauch * (1 - np.cos(np.clip(tt, 0, 1) * np.pi / 2)) + np.maximum(tt - 1, 0) * bauch)
            # Enden: First ragt weiter vor als die Traufe (schräger Bug)
            ueber = 1 + 0.10 * (1 - tt)
            m, l = (y0 + y1) / 2, (y1 - y0) / 2
            y = m + q * l * ueber
            return np.stack([seite * x, y, z], -1)
        return f
    return mach


def firstwulst(b, f, s0=0.0, s1=1.0, r=0.045, n=12, seile=5, farbe=0.92):
    s = np.linspace(s0, s1, n)
    P = f(s, np.zeros(n)) + np.array([0, 0, r * 0.35])
    P[:, 0] = 0
    b.rohr(P, np.r_[r * 0.7, np.full(n - 2, r), r * 0.7], 'dach', 8, teile=n - 1, v=(0.45, 0.95), farbe=(farbe * 0.86, farbe * 0.84, farbe * 0.80))
    for i in range(seile):
        t = (i + 0.7) / (seile + 0.4)
        p = kurve(P, 60)[int(t * 59)]
        d = einheit(kurve(P, 60)[min(59, int(t * 59) + 1)] - kurve(P, 60)[max(0, int(t * 59) - 1)])
        b.wicklung(p - d * 0.022, p + d * 0.022, r * 1.10, 8)
        # Knebel quer über den First, hält das Stroh
        g = np.array([0, 0, -1.0])
        for k in (-1, 1):
            b.rohr([p + (0, 0, r * 0.7), p + (k * 0.10, 0, -0.055)], 0.010, 'stamm', 5)
        del g


def giebel_ortgang(b, mach, s, n=5, r=0.016):
    """Windbretter am Giebel: gebogene Stangen unter dem Dachrand."""
    for seite in (-1, 1):
        t = np.linspace(0.02, 0.97, 6)
        P = mach(seite)(np.full(6, s), t) - np.array([0, 0, 0.022])
        b.rohr(P, r, 'stamm', 6, teile=6)


# ---------- Hütte A: Bootsdach ----------
def huette_a():
    b = Bau(21)
    z = 0.085
    podest(b, -0.47, 0.47, -0.74, 0.50, z)
    b.brett((-0.17, -0.80, z * 0.45), (0.17, -0.80, z * 0.45), 0.11, 0.035)
    w, y0, y1, h = 0.40, -0.36, 0.44, 0.40
    oben = z + h
    # Eckpfosten, Zwischenpfosten
    for x in (-w, w):
        for y in (y0, (y0 + y1) / 2, y1):
            pfosten(b, x, y, z - 0.02, oben + 0.03, 0.024, seil=True)
    for x in (-0.33, 0.33):
        pfosten(b, x, -0.68, z - 0.02, oben + 0.02, 0.030, schnitz=True)
    # Wände: Feld für Feld
    for x in (-w, w):
        for a, c in ((y0, (y0 + y1) / 2), ((y0 + y1) / 2, y1)):
            wand(b, (x, a) if x > 0 else (x, c), (x, c) if x > 0 else (x, a), z, oben, 'flecht', 2)
    wand(b, (w, y1), (-w, y1), z, oben, 'flecht', 3)
    wand(b, (-w, y0), (-0.125, y0), z, oben, 'flecht', 1)
    wand(b, (0.125, y0), (w, y0), z, oben, 'flecht', 1)
    tuer(b, 0, y0, z, 0.25, 0.375, 0.32)
    # Pfetten
    for x in (-w, w):
        b.rohr([(x, -0.78, oben + 0.02), (x, 0.60, oben + 0.02)], 0.022, 'stamm', 7)
    for y in (-0.68, y0, y1):
        b.rohr([(-w - 0.05, y, oben + 0.03), (w + 0.05, y, oben + 0.03)], 0.019, 'stamm', 7)
    mach = bootsdach(0.66, oben - 0.085, 1.10, -0.86, 0.70, bug=0.20, heck=0.11)
    for s in (-1, 1):
        b.dachlagen(mach(s), 5, 20, dicke=0.036, farbe=(1.0, 0.94, 0.84), alt=0.10, moos=0.25)
        b.dach_unten(mach(s), 8, t=(0.35, 0.99), tief=0.03)
    # Giebelfelder: geflochten, hinter dem Vordach zurückgesetzt
    for y, sgn, sq in ((y0 + 0.02, -1, 0.32), (y1 - 0.02, 1, 0.84)):
        T = np.linspace(0.0, 0.80, 7)
        li = mach(-1)(np.full(7, sq), T); re = mach(1)(np.full(7, sq), T)
        li[:, 1] = re[:, 1] = y
        ok = li[:, 2] > oben - 0.01
        li, re = li[ok], re[ok]
        P = np.stack([li, (li + re) / 2, re], 1) - np.array([0, 0, 0.03])
        b.gitter(P, P[..., 0] * 1.0 + 1.0, np.clip((P[..., 2] - oben) / hoehe('ruten'), 0, 1), 'ruten', 0.62, normal=(0, sgn, 0))
    # Giebeldreieck vorn: Sparren und Fries
    giebel_ortgang(b, mach, 0.02)
    giebel_ortgang(b, mach, 0.98)
    p = mach(1)(np.array([0.05]), np.array([0.55]))[0]
    b.brett((-p[0] + 0.02, p[1], p[2] - 0.03), (p[0] - 0.02, p[1], p[2] - 0.03), 0.022, 0.075, streifen='fries', u0=0.0)
    firstwulst(b, mach(1), 0.02, 0.98, seile=5)
    v = mach(1)(np.array([0.0]), np.array([0.0]))[0]
    bugspitze(b, (0, v[1] + 0.05, v[2] + 0.0), (0, -1), 0.30, 0.024)
    # Hausrat
    krug(b, -0.40, -0.57, 0.066, 0.17, z)
    krug(b, 0.24, -0.51, 0.050, 0.12, z)
    korb(b, 0.375, -0.53, 0.062, 0.10, z, inhalt=(0.95, 0.62, 0.32))
    korb(b, 0.585, -0.30, 0.080, 0.13, 0, deckel=True)
    korb(b, 0.585, -0.10, 0.066, 0.09, 0, inhalt=(0.75, 0.86, 0.48))
    holzstapel(b, -0.56, 0.12, 0.42, 90)
    matte_h(b, (-0.24, 0.462, oben - 0.03), (0.24, 0.462, oben - 0.03), 0.20, 1.0)
    paddel(b, (0.445, 0.36, 0.0), (0.55, 0.20, 0.56))
    paddel(b, (0.455, 0.20, 0.0), (0.56, 0.26, 0.54))
    b.halme(mach(1)(np.linspace(0.05, 0.95, 14), np.full(14, 0.03)), (0.6, 0, 0.5), 9, 0.09)
    b.halme(mach(-1)(np.linspace(0.05, 0.95, 14), np.full(14, 0.03)), (-0.6, 0, 0.5), 9, 0.09)
    return b


def holzstapel(b, x, y, breit, grad, lagen=3, r=0.026):
    ri = dreh_z(np.array([[1.0, 0, 0]]), grad)[0]
    qu = np.array([-ri[1], ri[0], 0])
    n = int(breit / (2 * r))
    for k in range(lagen):
        for i in range(n - k):
            p = np.array([x, y, r * 0.9 + k * r * 1.72]) + ri * ((i - (n - k - 1) / 2) * 2 * r) + qu * b.r.normal(0, 0.012)
            b.rohr([p - qu * 0.085, p + qu * 0.085], r * b.r.uniform(0.82, 1.05), 'stamm', 6, farbe=b.r.uniform(0.75, 1.1), unruhe=0.05)


def paddel(b, a, c, blatt=0.17, br=0.042):
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = einheit(c - a)
    s = einheit(np.cross(t, (0.3, 1, 0.1)))
    b.rohr([a + t * blatt * 0.7, c], 0.009, 'stamm', 5)
    n = einheit(np.cross(s, t))
    for sg in (-1, 1):
        w = np.array([0.35, 0.95, 1.0, 0.72, 0.2]) * br
        T = np.linspace(0, 1, 5) * blatt
        P = np.stack([a + T[:, None] * t + sw * w[:, None] * s + n * sg * (0.008 if sw == 0 else 0.001) for sw in (-1, 0, 1)], 1)
        b.gitter(P, T[:, None] * 1.0, np.array([0.2, 0.5, 0.8])[None], 'fries', 1.0, normal=n * sg)


# ---------- Hütte B: Rundhütte ----------
def huette_b():
    b = Bau(22)
    R, z, h = 0.43, 0.05, 0.40
    n = 14
    # Steinkranz
    steine(b, [(np.cos(a) * (R + 0.02), np.sin(a) * (R + 0.02)) for a in np.linspace(0, 2 * np.pi, 21)[:-1] if not (-1.95 < ((a + np.pi) % (2 * np.pi)) - np.pi < -1.19)], 0.062, 0.0, 0.75)
    tw = np.radians(18.5)
    w = np.linspace(-np.pi / 2 + tw, 1.5 * np.pi - tw, n + 1)
    # Wand aus Ruten (leicht bauchig)
    zz = np.linspace(0, 1, 3)
    P = np.stack([np.stack([np.cos(w) * (R + 0.012 * np.sin(np.pi * t)), np.sin(w) * (R + 0.012 * np.sin(np.pi * t)), np.full(n + 1, z + h * t)], -1) for t in zz])
    b.gitter(P, (w * R * 1.02)[None], zz[:, None], 'ruten', 1.0)
    # Flechtband oben
    P2 = np.stack([np.stack([np.cos(w) * (R + 0.014), np.sin(w) * (R + 0.014), np.full(n + 1, z + h * t)], -1) for t in (0.66, 0.93)])
    b.gitter(P2, (w * R * 1.0)[None], np.array([0.12, 0.88])[:, None], 'matte', 1.0)
    for a in w[::2]:
        pfosten(b, np.cos(a) * (R + 0.012), np.sin(a) * (R + 0.012), z - 0.05, z + h + 0.03, 0.021, seil=False, seiten=7)
    ring = np.stack([np.cos(np.linspace(0, 2 * np.pi, 25)) * (R + 0.01), np.sin(np.linspace(0, 2 * np.pi, 25)) * (R + 0.01), np.full(25, z + h + 0.015)], -1)
    b.rohr(ring, 0.020, 'stamm', 6, teile=24, deckel=False)
    tuer(b, 0, -R * np.cos(tw) - 0.012, z, 2 * R * np.sin(tw) - 0.03, 0.40, 0.25)
    b.brett((-0.15, -0.50, 0.045), (0.15, -0.50, 0.045), 0.13, 0.04)
    # zwei Vordachpfosten
    for s in (-1, 1):
        pfosten(b, s * 0.245, -0.735, -0.03, 0.53, 0.031, schnitz=True)
    b.rohr([(-0.31, -0.735, 0.535), (0, -0.735, 0.55), (0.31, -0.735, 0.535)], 0.020, 'stamm', 7, teile=4)
    for s in (-1, 1):
        b.rohr([(s * 0.235, -0.76, 0.53), (s * 0.20, -0.40, 0.60)], 0.015, 'stamm', 6)

    def dach(s, t):
        a = np.asarray(s) * 2 * np.pi + np.pi / 2
        t = np.asarray(t, float)
        vorn = np.exp(-(((np.asarray(s) - 0.5) / 0.105) ** 2) * 1.0)          # über der Tür (−y) hochgezogen und vorgestreckt
        ra = (0.66 + 0.20 * vorn) * (0.42 * t + 0.58 * np.sin(np.clip(t, 0, 1) * np.pi / 2) + np.maximum(t - 1, 0) * 0.2) + 0.02
        zz = 1.13 - (1.13 - 0.375 - 0.19 * vorn) * (0.42 * t + 0.58 * (1 - np.cos(np.clip(t, 0, 1) * np.pi / 2)) + np.maximum(t - 1, 0) * 0.9)
        return np.stack([np.cos(a) * ra, np.sin(a) * ra, zz], -1)
    b.dachlagen(dach, 6, 32, dicke=0.036, um=True, t0=0.03, farbe=(0.72, 0.71, 0.68), alt=0.42, moos=0.9)
    b.dach_unten(dach, 24, t=(0.5, 0.99), tief=0.03)
    # Schopf: zusammengebundenes Stroh mit Seil
    b.dreh((0, 0, 0), [(0.105, 1.045), (0.085, 1.12), (0.058, 1.165), (0.062, 1.19), (0.095, 1.27)], 'dach', 12, farbe=(0.80, 0.77, 0.70), v=(0.02, 0.2, 0.3, 0.25, 0.02), unruhe=0.05)
    b.wicklung((0, 0, 1.145), (0, 0, 1.20), 0.066, 12)
    b.halme(np.stack([np.cos(np.linspace(0, 6.2, 12)) * 0.05, np.sin(np.linspace(0, 6.2, 12)) * 0.05, np.full(12, 1.19)], -1), np.stack([np.cos(np.linspace(0, 6.2, 12)) * 0.5, np.sin(np.linspace(0, 6.2, 12)) * 0.5, np.ones(12)], -1), 12, 0.13, 0.05, streu=0.2)
    # Ringstangen halten das Dach
    for t in (0.36, 0.70):
        s = np.linspace(0, 1, 29)
        Q = dach(s, np.full(29, t)); N = einheit(Q * (1, 1, 0)) * 0.6 + np.array([0, 0, 0.8])
        b.rohr(Q + N * 0.040, 0.0085, 'stamm', 5, teile=28, deckel=False)
    # Hausrat: Vorratskrüge, Hocker, Körbe, Mörser
    krug(b, 0.40, -0.545, 0.075, 0.19)
    krug(b, 0.535, -0.47, 0.055, 0.13, farbe=0.9)
    korb(b, -0.42, -0.55, 0.075, 0.11, inhalt=(0.98, 0.80, 0.42))
    korb(b, -0.565, -0.43, 0.062, 0.12, deckel=True)
    b.dreh((-0.12, -0.63, 0), [(0.045, 0), (0.038, 0.05), (0.052, 0.11), (0.052, 0.12), (0.030, 0.105), (0, 0.07)], 'stamm', 10, v=(0.2, 0.4, 0.7, 0.8, 0.5, 0.3), farbe=0.95)
    b.rohr([(-0.12, -0.63, 0.08), (-0.075, -0.655, 0.29)], [0.016, 0.011], 'stamm', 6)
    gestell(b, 0.60, 0.42, 0.34, 0.34, -48, 1)
    return b


# ---------- Hütte C: Werkhütte ----------
def huette_c():
    b = Bau(23)
    z = 0.06
    podest(b, -0.62, 0.62, -0.84, 0.42, z, 0.05)
    w, y0, y1, h = 0.55, -0.10, 0.36, 0.46
    oben = z + h
    for x in (-w, 0.0, w):
        pfosten(b, x, y0, z - 0.02, oben + 0.13, 0.024)
        pfosten(b, x, y1, z - 0.02, oben - 0.06, 0.024)
    for x in (-w, -0.19, 0.19, w):
        pfosten(b, x, -0.44, z - 0.02, 0.485, 0.027 if abs(x) < 0.5 else 0.031, schnitz=abs(x) > 0.5)
    # Wände
    wand(b, (w, y1), (0, y1), z, oben - 0.06, 'ruten', 2)
    wand(b, (0, y1), (-w, y1), z, oben - 0.06, 'ruten', 2)
    for s in (-1, 1):
        p, q = ((w, y0), (w, y1)) if s > 0 else ((-w, y1), (-w, y0))
        wand(b, p, q, z, oben - 0.06, 'flecht', 2)
        # Dreieck unter dem Dach
        b.tafel((s * w, p[1] if s > 0 else q[1], oben - 0.06), (s * w, y1, oben - 0.06), (s * w, 0.12, oben + 0.30), (s * w, 0.02, oben + 0.30), 'ruten', (0, 0.46), (0, 1), 0.75, (1, 1))
    wand(b, (-w, y0), (0.10, y0), z, oben + 0.10, 'flecht', 2)
    wand(b, (0.38, y0), (w, y0), z, oben + 0.10, 'flecht', 1)
    tuer(b, 0.24, y0, z, 0.25, 0.40, 0.25)
    b.rohr([(-0.68, -0.44, 0.495), (0, -0.44, 0.50), (0.68, -0.44, 0.495)], 0.022, 'stamm', 7, teile=2)
    b.rohr([(-0.64, y1, oben - 0.04), (0.64, y1, oben - 0.04)], 0.020, 'stamm', 7)
    for x in np.linspace(-0.58, 0.58, 6):
        b.rohr([(x, -0.54, 0.465), (x, -0.20, 0.64), (x, 0.06, 0.87)], 0.014, 'stamm', 5, teile=3)
    yf, zf = 0.10, 0.99

    def vorn(s, t):
        q = 2 * np.asarray(s, float) - 1
        t = np.asarray(t, float)
        first = zf + 0.10 * np.abs(q) ** 2.4
        y = yf - (0.70 + 0.02 * np.abs(q)) * t
        zt = 0.455 + 0.03 * np.abs(q) ** 2
        z_ = first + (zt - first) * (1 - (1 - np.clip(t, 0, 1.2)) ** 1.55 * np.where(t <= 1, 1, 0)) if False else first + (zt - first) * (np.sin(np.clip(t, 0, 1.15) * np.pi / 2) * 0.62 + 0.38 * t)
        return np.stack([q * (0.80 + 0.05 * (1 - t)), y, z_], -1)

    def hinten(s, t):
        q = 2 * np.asarray(s, float) - 1
        t = np.asarray(t, float)
        first = zf + 0.10 * np.abs(q) ** 2.4
        return np.stack([q * (0.80 + 0.05 * (1 - t)), yf + 0.50 * (0.6 * t + 0.4 * np.sin(np.clip(t, 0, 1) * np.pi / 2)), first + (0.42 - first) * (0.6 * t + 0.4 * (1 - np.cos(np.clip(t, 0, 1.1) * np.pi / 2)))], -1)
    b.dachlagen(vorn, 5, 20, dicke=0.036, farbe=(0.86, 0.76, 0.60), alt=0.18, moos=0.45)
    b.dachlagen(hinten, 4, 18, dicke=0.036, farbe=(0.80, 0.72, 0.58), alt=0.25, moos=0.8)
    b.dach_unten(vorn, 8, t=(0.10, 0.99), tief=0.028)
    b.dach_unten(hinten, 8, t=(0.5, 0.99), tief=0.03)
    s = np.linspace(0.01, 0.99, 12)
    P = vorn(s, np.zeros(12)) + (0, 0, 0.018)
    b.rohr(P, np.r_[0.03, np.full(10, 0.044), 0.03], 'dach', 8, teile=11, v=(0.45, 0.95), farbe=(0.80, 0.78, 0.73))
    for i in range(6):
        p = kurve(P, 61)[5 + i * 10]
        b.wicklung(p - (0.022, 0, 0), p + (0.022, 0, 0), 0.051, 8)
        for k in (-1, 1):
            b.rohr([p + (0, 0, 0.03), p + (0, k * 0.11, -0.085)], 0.010, 'stamm', 5)
    for sg in (-1, 1):
        for f in (vorn, hinten):
            t = np.linspace(0.02, 0.97, 5)
            b.rohr(f(np.full(5, 0.5 + sg * 0.487), t) - (0, 0, 0.026), 0.016, 'stamm', 6, teile=5)
        bugspitze(b, P[0 if sg < 0 else -1] + (0, 0, 0.0), (sg, 0), 0.20, 0.019)
    # Webrahmen mit halbfertigem Tuch
    x, y = -0.30, -0.60
    for sx in (-1, 1):
        b.rohr([(x + sx * 0.15, y - 0.02, z), (x + sx * 0.15, y + 0.05, z + 0.38)], 0.013, 'stamm', 6)
    for t in (0.10, 0.95):
        b.rohr([(x - 0.18, y - 0.02 + 0.07 * t, z + 0.38 * t), (x + 0.18, y - 0.02 + 0.07 * t, z + 0.38 * t)], 0.013, 'stamm', 6)
    b.tafel((x - 0.13, y - 0.018, z + 0.045), (x + 0.13, y - 0.018, z + 0.045), (x + 0.13, y + 0.022, z + 0.235), (x - 0.13, y + 0.022, z + 0.235), 'matte', (0.0, 0.26), (0, 1), 1.0)
    b.tafel((x - 0.13, y + 0.022, z + 0.235), (x + 0.13, y + 0.022, z + 0.235), (x + 0.13, y + 0.046, z + 0.36), (x - 0.13, y + 0.046, z + 0.36), 'seil', (0.0, 0.05), (0, 1), 1.0)
    # Hocker, Körbe mit Garn, Bank
    b.brett((x - 0.09, y - 0.16, z + 0.095), (x + 0.09, y - 0.16, z + 0.095), 0.085, 0.022)
    for sx in (-0.065, 0.065):
        b.brett((x + sx, y - 0.16, z + 0.075), (x + sx, y - 0.16, z), 0.07, 0.018, hoch=(1, 0, 0))
    korb(b, -0.52, -0.66, 0.058, 0.08, z, inhalt=(0.96, 0.92, 0.80))
    korb(b, -0.10, -0.74, 0.050, 0.07, z, inhalt=(0.95, 0.62, 0.32))
    korb(b, 0.50, -0.60, 0.075, 0.13, z, deckel=True)
    krug(b, 0.36, -0.72, 0.055, 0.14, z)
    b.tafel((0.02, -0.80, z + 0.007), (0.28, -0.80, z + 0.007), (0.28, -0.56, z + 0.007), (0.02, -0.56, z + 0.007), 'matte', (0, 0.26), (0, 1), 0.95, (1, 1))
    gestell(b, 0.0, 0.66, 0.92, 0.36, 0, 2)
    b.brett((0.05, -0.91, 0.03), (0.40, -0.91, 0.03), 0.11, 0.03)
    return b


# ---------- Häuptlingshütte ----------
def haeuptling():
    b = Bau(31)
    z = 0.15
    # Sockel aus gesetzten Steinen, darauf Bohlen
    x0, x1, y0, y1 = -0.78, 0.78, -0.86, 1.00
    rand = [(x, y) for x in np.linspace(x0, x1, 15) for y in (y1,)] + [(x, y) for y in np.linspace(y0, y1, 17)[1:-1] for x in (x0, x1)] + [(x, y0) for x in np.linspace(x0, x1, 15) if abs(x) > 0.27]
    # nur die vordere Hälfte steht auf Steinen: hinten fällt das Ufer manchmal ab, dort hingen sie sonst in der Luft
    steine(b, [p for p in rand if p[1] < 0.2], 0.075, 0.0, 0.95)
    steine(b, [(x + b.r.normal(0, 0.012), y + b.r.normal(0, 0.012)) for x, y in rand[::2] if y < 0.2], 0.055, 0.055, 1.0, 6)
    # Pfähle bis tief in den Grund: Steht die Halle am Ufer, trägt hinten ein Pfahlwerk (im Flachen nicht zu sehen)
    for y in np.linspace(y0 + 0.06, y1 - 0.02, 6):
        for x in (x0 + 0.03, x1 - 0.03):
            b.rohr([(x * 1.02, y, -0.55), (x, y, 0.10)], [0.046, 0.040], 'stamm', 8, farbe=0.8, deckel=False)
    for x in np.linspace(x0 + 0.33, x1 - 0.33, 4):
        b.rohr([(x, y1 - 0.02, -0.55), (x, y1 - 0.02, 0.10)], [0.046, 0.040], 'stamm', 8, farbe=0.8, deckel=False)
    for x in (x0 + 0.02, x1 - 0.02):
        b.rohr([(x, y0 + 0.1, 0.0), (x, y1 + 0.05, 0.0)], 0.034, 'stamm', 7, farbe=0.85)
    b.rohr([(x0 - 0.05, y1 - 0.02, 0.0), (x1 + 0.05, y1 - 0.02, 0.0)], 0.034, 'stamm', 7, farbe=0.85)
    n = 17
    for i in range(n):
        y = y0 + (i + 0.5) * (y1 - y0) / n
        if i > 4 and i < n - 2:      # unter der Halle sieht man nur die Enden
            for s in (-1, 1):
                b.brett((s * 0.50, y, z + b.r.normal(0, 0.003)), (s * (x1 - b.r.uniform(0, 0.02)), y, z + b.r.normal(0, 0.003)), 0.103, 0.035, farbe=b.r.uniform(0.82, 1.06))
        else:
            b.brett((x0 + b.r.normal(0.01, 0.012), y, z + b.r.normal(0, 0.003)), (x1 + b.r.normal(-0.01, 0.012), y, z + b.r.normal(0, 0.003)), 0.103, 0.035, farbe=b.r.uniform(0.82, 1.06))
    # Stufen
    b.brett((-0.25, y0 - 0.06, z * 0.72), (0.25, y0 - 0.06, z * 0.72), 0.13, 0.045)
    b.brett((-0.28, y0 - 0.18, z * 0.36), (0.28, y0 - 0.18, z * 0.36), 0.13, 0.05)
    # Halle
    w, h0, h1, h = 0.53, -0.32, 0.86, 0.52
    oben = z + h
    for x in (-w, w):
        for y in np.linspace(h0, h1, 4):
            pfosten(b, x, y, z - 0.02, oben + 0.30, 0.031)
    ys = np.linspace(h0, h1, 4)
    for x in (-w, w):
        for a, c in zip(ys[:-1], ys[1:]):
            wand(b, (x, a) if x > 0 else (x, c), (x, c) if x > 0 else (x, a), z, oben, 'flecht', 2)
    wand(b, (w, h1), (0, h1), z, oben, 'flecht', 2)
    wand(b, (0, h1), (-w, h1), z, oben, 'flecht', 2)
    wand(b, (-w, h0), (-0.17, h0), z, oben, 'flecht', 2)
    wand(b, (0.17, h0), (w, h0), z, oben, 'flecht', 2)
    tuer(b, 0, h0, z, 0.34, 0.46, 0.22)
    # Schnitztafeln neben der Tür
    for s in (-1, 1):
        b.brett((s * 0.245, h0 - 0.015, z), (s * 0.245, h0 - 0.015, z + 0.50), 0.085, 0.028, hoch=(0, -1, 0), streifen='schnitz', u0=0.0)
    # Umgang: Pfosten an den Seiten, vier große Schnitzpfosten vorn
    for x in (-0.70, 0.70):
        for y in np.linspace(-0.30, 0.90, 4):
            pfosten(b, x, y, z - 0.02, 0.60, 0.027)
    for x in (-0.68, -0.25, 0.25, 0.68):
        pfosten(b, x, -0.76, z - 0.02, 0.62, 0.045, schnitz=True, seiten=14)
    b.brett((-0.735, -0.76, 0.665), (0.735, -0.76, 0.665), 0.055, 0.075, streifen='fries', u0=0.0)
    for x in (-0.70, 0.70):
        b.rohr([(x, -0.80, 0.615), (x, 0.98, 0.60)], 0.024, 'stamm', 7)
    # unteres Dach (Umgang): umlaufend, vorn als Vorhalle tiefer gezogen

    def unten(s, t):
        a = np.asarray(s, float) * 2 * np.pi + np.pi / 2
        t = np.asarray(t, float)
        c, si = np.cos(a), np.sin(a)
        k = (np.abs(c) ** 4.5 + np.abs(si) ** 4.5) ** (-1 / 4.5)       # gerundetes Rechteck
        rx, ry = 0.50 + 0.42 * t, 0.62 + 0.40 * t
        my = 0.25 - 0.16 * t
        ry = np.where(si < 0, ry + 0.10 * t, ry)
        x, y = c * k * rx, si * k * ry + my
        ecke = np.exp(-((np.abs(c) - np.abs(si)) / 0.30) ** 2)
        zz = 0.98 - (0.98 - 0.555) * (0.72 * t + 0.28 * np.sin(np.clip(t, 0, 1) * np.pi / 2)) + 0.045 * ecke * t ** 2
        return np.stack([x, y, zz], -1)
    b.dachlagen(unten, 3, 52, dicke=0.040, um=True, farbe=(0.78, 0.68, 0.52), alt=0.18, moos=0.6)
    b.dach_unten(unten, 40, t=(0.25, 0.99), tief=0.034)
    # Lichtband zwischen den Dächern
    for x in (-w, w):
        q = ((x, -0.40), (x, 0.90)) if x > 0 else ((x, 0.90), (x, -0.40))
        wand(b, *q, 0.93, 1.12, 'matte', 2, farbe=0.9)
    wand(b, (-w, -0.40), (w, -0.40), 0.93, 1.12, 'matte', 2, farbe=0.9)
    wand(b, (w, 0.90), (-w, 0.90), 0.93, 1.12, 'matte', 2, farbe=0.9)
    # großes Bootsdach
    mach = bootsdach(0.76, 1.00, 1.74, -0.98, 1.22, bug=0.42, heck=0.24, bauch=0.36, einzug=0.24, steig=0.07)
    for s in (-1, 1):
        b.dachlagen(mach(s), 6, 26, dicke=0.044, farbe=(1.0, 0.89, 0.70), alt=0.06, moos=0.2)
        b.dach_unten(mach(s), 10, t=(0.2, 0.99), tief=0.036)
    for y, sgn, sq in ((-0.42, -1, 0.25), (0.92, 1, 0.88)):
        T = np.linspace(0.0, 0.9, 8)
        li, re = mach(-1)(np.full(8, sq), T), mach(1)(np.full(8, sq), T)
        li[:, 1] = re[:, 1] = y
        ok = li[:, 2] > 1.08
        P = np.stack([li[ok], (li[ok] + re[ok]) / 2, re[ok]], 1) - np.array([0, 0, 0.03])
        b.gitter(P, P[..., 0] + 1.0, np.clip((P[..., 2] - 1.10) / 0.62, 0, 1), 'flecht', 0.72, normal=(0, sgn, 0))
    for s in (0.015, 0.985):
        giebel_ortgang(b, mach, s, r=0.021)
    for t, u0 in ((0.62, 0.0), (0.38, 0.25)):
        p = mach(1)(np.array([0.05]), np.array([t]))[0]
        b.brett((-p[0] + 0.02, p[1], p[2] - 0.03), (p[0] - 0.02, p[1], p[2] - 0.03), 0.028, 0.10, streifen='fries' if t < 0.5 else 'schnitz', u0=u0, v=(0.02, 0.98))
    firstwulst(b, mach(1), 0.015, 0.985, r=0.058, n=16, seile=7)
    for sg, s in ((-1, 0.0), (1, 1.0)):
        v = mach(1)(np.array([s]), np.array([0.0]))[0]
        bugspitze(b, (0, v[1] - sg * 0.07, v[2] - 0.01), (0, sg), 0.46 if sg < 0 else 0.32, 0.034 if sg < 0 else 0.027)
    # Vorplatz: zwei freie Bugpfosten mit Ockertuch und Muschelschnur
    for s in (-1, 1):
        x, y = s * 0.52, -1.20
        pfosten(b, x, y, -0.05, 0.86, 0.047, schnitz=True, seiten=14)
        steine(b, [(x + np.cos(a) * 0.09, y + np.sin(a) * 0.09) for a in np.linspace(0, 2 * np.pi, 7)[:-1]], 0.042, 0, 0.8, 6)
        bugspitze(b, (x, y, 0.85), (-s, 0), 0.34, 0.036)
        matte_h(b, (x - 0.052, y - 0.058, 0.70), (x + 0.052, y - 0.058, 0.70), 0.26, (1.0, 0.86, 0.66), 0.008, 2)
        b.rohr([(x - 0.07, y - 0.054, 0.70), (x + 0.07, y - 0.054, 0.70)], 0.010, 'stamm', 5)
    # Bänke, Vorräte, Matten in der Vorhalle
    for s in (-1, 1):
        b.brett((s * 0.60, -0.62, z + 0.10), (s * 0.60, -0.40, z + 0.10), 0.12, 0.03, streifen='bohlen')
        for y in (-0.58, -0.44):
            b.brett((s * 0.60, y, z + 0.075), (s * 0.60, y, z), 0.11, 0.024, hoch=(0, 1, 0))
    krug(b, -0.40, -0.62, 0.085, 0.24, z)
    krug(b, 0.42, -0.60, 0.075, 0.20, z, farbe=0.92)
    korb(b, 0.38, -0.44, 0.070, 0.13, z, deckel=True)
    korb(b, -0.38, -0.43, 0.066, 0.09, z, inhalt=(0.95, 0.62, 0.32))
    b.tafel((-0.17, -0.71, z + 0.007), (0.17, -0.71, z + 0.007), (0.17, -0.42, z + 0.007), (-0.17, -0.42, z + 0.007), 'matte', (0, 0.34), (0, 1), 0.95, (1, 1))
    korb(b, 0.92, -0.92, 0.095, 0.15, 0, deckel=True)
    korb(b, 0.98, -0.72, 0.075, 0.10, 0, inhalt=(0.78, 0.86, 0.50))
    krug(b, -0.94, -0.90, 0.10, 0.26, 0)
    krug(b, -1.02, -0.68, 0.07, 0.17, 0, farbe=0.9)
    for s in (-1, 1):
        b.halme(mach(s)(np.linspace(0.05, 0.95, 14), np.full(14, 0.03)), (s * 0.6, 0, 0.5), 10, 0.11)
    return b


# ---------- Einzelteile (stellt das Spiel auf) ----------
def feuer():
    b = Bau(41)
    n = 13
    steine(b, [(np.cos(a) * 0.235, np.sin(a) * 0.235) for a in np.linspace(0, 2 * np.pi, n + 1)[:-1]], 0.062, 0.0, 0.85)
    # Asche und Glut
    w = np.linspace(0, 2 * np.pi, 17)
    P = np.stack([np.stack([np.cos(w) * r, np.sin(w) * r, np.full(17, h)], -1) for r, h in ((0.24, 0.006), (0.14, 0.022), (0.0, 0.034))])
    b.gitter(P, 1.2 + P[..., 0], np.clip(0.5 + P[..., 1] * 2.0, 0, 1), 'rest', 0.9)
    b.gitter(P * (0.55, 0.55, 1) + (0, 0, 0.012), 0.75 + P[..., 0] * 0.8, np.clip(0.5 + P[..., 1] * 1.9, 0, 1), 'rest', 1.0)
    for i in range(6):
        a = i * 1.05 + 0.2
        b.rohr([(np.cos(a) * 0.19, np.sin(a) * 0.19, 0.030), (-np.cos(a) * 0.015, -np.sin(a) * 0.015, 0.135)], [0.026, 0.020], 'stamm', 6, farbe=(0.42, 0.38, 0.36), unruhe=0.08)
    # Dreibein mit Kessel aus Ton
    for i in range(3):
        a = i * 2.094 + 0.6
        b.rohr([(np.cos(a) * 0.30, np.sin(a) * 0.30, -0.02), (-np.cos(a) * 0.02, -np.sin(a) * 0.02, 0.56)], [0.014, 0.011], 'stamm', 6)
    b.wicklung((0, 0, 0.505), (0, 0, 0.545), 0.030, 7)
    b.rohr([(0, 0, 0.51), (0, 0, 0.33)], 0.0055, 'seil', 4, v=(0, 0.2))
    for i in range(3):
        a = i * 2.094
        b.rohr([(0, 0, 0.34), (np.cos(a) * 0.062, np.sin(a) * 0.062, 0.285)], 0.004, 'seil', 4, v=(0, 0.2))
    b.dreh((0, 0, 0), [(0.0, 0.17), (0.05, 0.178), (0.082, 0.215), (0.082, 0.25), (0.062, 0.278), (0.070, 0.290)], 'ton', 14, farbe=0.55, u_teile=0.125)
    b.dreh((0, 0, 0), [(0.066, 0.288), (0.055, 0.268), (0, 0.262)], 'ton', 14, farbe=(0.42, 0.30, 0.18), v=(0.9, 0.95, 1))
    return b


def sitzplatz():
    """Halbkreis aus Sitzstämmen und Matten um das Feuer (Vorderseite offen)."""
    b = Bau(42)
    for i, a in enumerate(np.radians([10, 62, 128, 178])):
        c, s = np.cos(a), np.sin(a)
        m = np.array([c * 0.74, s * 0.74, 0.055])
        t = np.array([-s, c, 0])
        b.rohr([m - t * 0.24, m + t * 0.04 + (c * 0.012, s * 0.012, 0), m + t * 0.24], 0.056, 'stamm', 9, teile=3, unruhe=0.035, farbe=b.r.uniform(0.85, 1.0))
        for k in (-1, 1):
            steine(b, [tuple((m + t * 0.17 * k + np.array([c, s, 0]) * 0.055)[:2])], 0.035, 0, 0.7, 6)
    for a in np.radians([94, 222, 318]):
        c, s = np.cos(a), np.sin(a)
        m = np.array([c * 0.62, s * 0.62, 0.010]); t = np.array([-s, c, 0]); q = np.array([c, s, 0])
        b.tafel(m + t * 0.17 - q * 0.10, m - t * 0.17 - q * 0.10, m - t * 0.17 + q * 0.10, m + t * 0.17 + q * 0.10, 'matte', (0, 0.34), (0, 1), 0.95, (2, 1))
    korb(b, 0.47, -0.66, 0.07, 0.10, inhalt=(0.98, 0.80, 0.42))
    krug(b, -0.55, -0.60, 0.062, 0.16)
    krug(b, -0.68, -0.49, 0.045, 0.11, farbe=0.9)
    return b


def boot():
    """Auslegerboot, Länge 1,9: genähter Rumpf mit hochgezogenem Bug, Ausleger, Sitzbretter, Paddel."""
    b = Bau(43)
    n = 17
    t = np.linspace(-1, 1, n)
    L = 0.92
    br = 0.135 * (1 - np.abs(t) ** 2.6) + 0.004
    bord = 0.185 + 0.17 * np.abs(t) ** 3.2 + np.where(t < 0, 0.05 * np.abs(t) ** 4, 0)
    kiel = 0.028 + 0.115 * np.abs(t) ** 3.4
    x = t * L * (1 + 0.04 * np.abs(t))
    prof = [(0.0, 0.0), (0.55, 0.10), (0.93, 0.42), (1.0, 1.0)]
    for s in (-1, 1):
        for innen in (0, 1):
            P = np.stack([np.stack([x, s * (br * a - innen * 0.012 * (a > 0)), kiel + innen * 0.012 + (bord - kiel) * zz], -1) for a, zz in prof])
            c = np.array([0.80, 0.92, 1.0, 1.05])[:, None] * (0.62 if innen else 1.0)
            nr = None
            b.gitter(P, (x + 1)[None], np.array([0.03, 0.10, 0.22, 0.48])[:, None], 'bohlen', c, normal=nr, umgekehrt=bool(innen) == (s < 0))
        # Bordwand mit Friesband, Reling mit Naht
        Q = np.stack([np.stack([x, s * (br + 0.0045), bord - 0.052], -1), np.stack([x, s * (br + 0.0055), bord - 0.004], -1)])
        b.gitter(Q, (x * 1.0 + 1)[None], np.array([0.08, 0.92])[:, None], 'fries', 1.0, umgekehrt=s < 0)
        b.rohr(np.stack([x, s * br, bord], -1), 0.0125, 'stamm', 6, teile=n - 1, deckel=False)
    for sx, h in ((-1, 0.30), (1, 0.19)):
        bugspitze(b, (sx * L * 1.0, 0, 0.20), (sx, 0), h + 0.14, 0.021 if sx < 0 else 0.017)
    # Ausleger
    y = 0.44
    b.rohr([(-0.62, y, 0.085), (-0.45, y, 0.045), (0.45, y, 0.045), (0.60, y, 0.075)], [0.012, 0.030, 0.030, 0.012], 'stamm', 8, teile=9, farbe=1.05)
    for xx in (-0.30, 0.30):
        b.rohr([(xx, -0.16, 0.205), (xx, 0.10, 0.225), (xx, 0.34, 0.185), (xx, y, 0.075)], 0.0125, 'stamm', 6, teile=6)
        for yy in (-0.125, 0.125):
            b.wicklung((xx - 0.004, yy - 0.018, 0.212), (xx + 0.004, yy + 0.018, 0.218), 0.021, 6)
        b.wicklung((xx, y - 0.012, 0.045), (xx, y + 0.012, 0.045), 0.040, 7)
    for xx in (-0.55, 0.02, 0.55):
        ww = 0.12 if abs(xx) < 0.3 else 0.098
        b.brett((xx, -ww, 0.168), (xx, ww, 0.168), 0.075, 0.014)
    paddel(b, (-0.42, -0.055, 0.075), (0.36, 0.03, 0.195), 0.19)
    korb(b, 0.33, 0.0, 0.055, 0.075, 0.06)
    # Rundhölzer, auf denen das Boot liegt
    for xx in (-0.42, 0.42):
        b.rohr([(xx, -0.25, 0.012), (xx, 0.24, 0.012)], 0.024, 'stamm', 7, farbe=0.9)
    return b


def netzgestell():
    """Netze an Stangen zum Trocknen, mit Schwimmern und Steinen."""
    b = Bau(44)
    X = (-0.52, 0.0, 0.52)
    for x in X:
        b.rohr([(x, 0, -0.05), (x + b.r.normal(0, 0.012), 0.01, 0.52)], [0.018, 0.013], 'stamm', 6)
    oben = [(-0.60, 0, 0.485), (-0.26, 0, 0.465), (0, 0, 0.485), (0.26, 0, 0.462), (0.60, 0, 0.485)]
    b.rohr(oben, 0.011, 'stamm', 6, teile=8)
    for x in X:
        b.wicklung((x, 0, 0.462), (x, 0, 0.50), 0.022, 6)
    n = 17
    s = np.linspace(0, 1, n)
    xs = -0.56 + 1.12 * s
    top = kurve(oben, n)
    for lage, (y0, tief, ph) in enumerate(((-0.018, 0.37, 0.0), (0.020, 0.29, 1.7))):
        m = 5
        P = []
        for k in range(m):
            q = k / (m - 1)
            welle = 0.030 * q * np.sin(s * 21 + ph) + 0.012 * np.sin(s * 47 + ph)
            z = top[:, 2] - 0.004 - tief * q * (1 - 0.20 * np.abs(np.sin(s * 3.14 * 2 + ph)) * q)
            P.append(np.stack([xs + 0.012 * np.sin(s * 30) * q, y0 + welle + (0.05 if lage else -0.05) * q, z], -1))
        if lage == 0:
            P0 = P[-1]
        b.gitter(np.array(P), (s * 1.12 * 1.25)[None], np.linspace(1, 0, m)[:, None] , 'netz', 0.95 if lage else 1.0)
    for i in range(7):      # Schwimmer aus Holz am unteren Rand
        q = (i * 2 + 2) / 16
        p = P0[int(q * 16)]
        b.dreh(p, [(0, -0.018), (0.016, -0.010), (0.018, 0.004), (0, 0.018)], 'stamm', 6, v=(0.2, 0.4, 0.6, 0.8), farbe=(1.0, 0.86, 0.66))
    # Netzhaufen, Korb und Steine davor
    w = np.linspace(0, 2 * np.pi, 13)
    H = np.stack([np.stack([np.cos(w) * r * (1 + 0.12 * np.sin(3 * w)), np.sin(w) * r * 0.8, np.full(13, h) + 0.012 * np.sin(5 * w + r * 30)], -1) for r, h in ((0.17, 0.005), (0.145, 0.05), (0.09, 0.085), (0.0, 0.095))]) + np.array([0.30, -0.33, 0])
    b.gitter(H, (w * 0.30)[None], np.linspace(0, 1, 4)[:, None], 'netz', 0.9)
    H2 = (H - np.array([0.30, -0.33, 0])) * np.array([0.93, 0.93, 0.9]) + np.array([0.30, -0.33, 0])
    b.gitter(H2, (w * 0.30 + 0.05)[None], np.linspace(0, 1, 4)[:, None], 'korb', 0.55)
    korb(b, -0.18, -0.30, 0.085, 0.12, inhalt=(0.75, 0.75, 0.72))
    steine(b, [(0.02, -0.32), (0.07, -0.27)], 0.03, 0, 0.9, 6)
    return b


def fischgestell():
    b = Bau(45)
    gestell(b, 0, 0, 0.98, 0.42, 0, 2)
    korb(b, 0.36, -0.27, 0.075, 0.11, inhalt=(0.75, 0.75, 0.72))
    krug(b, -0.42, -0.25, 0.055, 0.14)
    return b


def vorrat():
    """Kleiner Speicher auf Pfählen: Körbe unter einem Strohdach."""
    b = Bau(46)
    z = 0.26
    for x in (-0.22, 0.22):
        for y in (-0.16, 0.16):
            b.rohr([(x * 1.08, y * 1.1, -0.04), (x, y, 0.62)], [0.022, 0.016], 'stamm', 6)
            b.dreh((x * 1.05, y * 1.07, z - 0.07), [(0.0, 0.0), (0.055, 0.004), (0.050, 0.020), (0.0, 0.026)], 'bohlen', 9, farbe=0.9, v=(0.05, 0.1, 0.15, 0.2))
    for i in range(4):
        b.brett((-0.29, -0.15 + i * 0.10, z), (0.29, -0.15 + i * 0.10, z), 0.092, 0.022, farbe=b.r.uniform(0.85, 1.05))
    korb(b, -0.13, -0.05, 0.085, 0.13, z, deckel=True)
    korb(b, 0.10, 0.03, 0.095, 0.16, z, deckel=True)
    korb(b, 0.02, -0.12, 0.055, 0.075, z, inhalt=(0.95, 0.62, 0.32))
    mach = bootsdach(0.34, 0.545, 0.80, -0.34, 0.34, bug=0.09, heck=0.09, bauch=0.35)
    b.lage = lambda P, N: (np.stack([P[:, 1], -P[:, 0], P[:, 2]], 1), np.stack([N[:, 1], -N[:, 0], N[:, 2]], 1))
    for s in (-1, 1):
        b.dachlagen(mach(s), 3, 10, dicke=0.030, farbe=(0.92, 0.84, 0.70), moos=0.5)
        b.dach_unten(mach(s), 5, t=(0.1, 0.99), tief=0.025)
    firstwulst(b, mach(1), 0.03, 0.97, r=0.030, n=7, seile=3)
    b.lage = None
    holzstapel(b, 0.0, 0.0, 0.32, 0)
    return b


MODELLE = {'huette-a': huette_a, 'huette-b': huette_b, 'huette-c': huette_c, 'haeuptling': haeuptling}
TEILE = {'feuer': feuer, 'sitzplatz': sitzplatz, 'boot': boot, 'netzgestell': netzgestell, 'fischgestell': fischgestell, 'vorrat': vorrat}
