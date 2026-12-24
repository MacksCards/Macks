"""Das Vlies: eine dicke Wollschicht über dem Rumpf und darauf mehrere tausend einzeln geformte Wollsträhnen.

Jede Strähne ist ein eigenes kleines Netz: flach, gerillt, wellig, zur Spitze schmaler. Sie wächst aus der Wollschicht,
legt sich um und folgt der Schwerkraft – am Rücken nach beiden Seiten gescheitelt, an den Flanken nach unten-hinten,
am Bauch hängt sie frei. Nachbarn laufen zu Büscheln zusammen, dazwischen bleiben Furchen.
"""
from koerper import *
from lib import skulptur as sk
from scipy.spatial import cKDTree


def _band(x, a, b):
    return sk.weich(x, a, b)


def _gleich(P, *a):
    """Rauschen, das abseits der Mitte links und rechts gleich ist: Nur der Mittelstreifen hat im fertigen Bild auf beiden
    Seiten eigene Wolle, daneben wird gespiegelt – so gibt es an der Grenze keinen Farbsprung."""
    w = _band(np.abs(P[:, 0]), 2.5, 6.0)
    return sk.rauschen(P, *a) * (1 - w) + sk.rauschen(P * [0, 1, 1] + np.c_[np.abs(P[:, 0]), P[:, 1] * 0, P[:, 1] * 0], *a) * w


def dicke(P):
    """Wie dick die Wolle über der Haut steht (cm)."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    d = 3.4 + 0 * z
    d += 0.7 * _band(z, 40, 50) * _band(z, 64, 56)                       # Flanken am dicksten
    d -= 1.0 * _band(z, 38, 32) * _band(np.abs(y), 26, 18)               # Bauch dünner
    q = welt_zu_kopf(P)
    hals = _band(y, -27, -38)
    d -= 0.7 * hals
    kopf = _band(q[:, 1], -5.0, 2.5) * _band(y, -39, -46)                 # am Kopf kurz
    # auf dem Scheitel ganz kurz, seitlich dichter: so wird der Schopf rund statt spitz
    d = d * (1 - kopf) + (0.7 + 1.5 * _band(x, 1.0, 4.0)) * kopf
    nacken = _band(q[:, 1], -13, -5) * _band(q[:, 2], -4, 1) * _band(y, -34, -42)
    d -= nacken * (1.0 - 1.4 * _band(x, 1.0, 4.0)) * (1 - kopf)
    # Beine: nach unten auslaufend
    bein = _band(z, 39, 31) * np.maximum(_band(np.abs(y + 21), 9, 5), _band(y, 14, 22))
    d = d * (1 - bein) + 1.5 * bein
    # am Kopf läuft die Wolle zur Kante hin dünn aus (keine Wulst über der Stirn)
    am = _band(q[:, 1], -4.5, -1.0) * _band(y, -40, -45)
    return d * (1 - am) + (0.15 + (d - 0.15) * _band(_grenze(P), 0.0, -4.5)) * am


def _grenze(P):
    """> 0, wo keine Wolle mehr wächst (Gesicht, Unterbeine)."""
    q = welt_zu_kopf(P)
    # Kopf: hinter Ohren und Ganaschen; auf dem Scheitel reicht ein Schopf bis vor die Ohren
    k = q[:, 1] - np.interp(q[:, 2], [-17, -13, -11, -8, -4, -0.5, 1.5, 6], [40, 10, 4.8, 3.4, 2.2, 2.3, 5.6, 6.4])
    # Schopf nur zwischen den Ohren; seitlich läuft die Wolle hinter dem Ohr vorbei
    ohr = _band(np.abs(P[:, 0]), 2.1, 3.6) * _band(q[:, 2], -5.5, -2.5)
    k = k * (1 - ohr) + np.maximum(k, q[:, 1] - 0.2) * ohr
    k = k + 1.1 * sk.rauschen(P, 0.42, 2, 51) * _band(q[:, 2], -3, 0) * (1 - 0.7 * ohr)    # Stirnkante unregelmäßig
    k = np.where(P[:, 1] > -36, -9.0, k)
    vorn = 31.0 - P[:, 2]
    hinten = 30.5 + 0.25 * (P[:, 1] - 22) - P[:, 2]
    b = np.where(P[:, 1] < 0, vorn, hinten)
    return np.maximum(k, b)


def haut_ganz(kopf=True):
    t = [rumpf_form(), vorderbein()[0].gespiegelt(), hinterbein()[0].gespiegelt()]
    if kopf:
        t.append(in_welt(kopf_form()))
    return f.vereinen(*t, weich=3.0)


def grund_form(haut):
    """Wollschicht: Haut plus Dicke, an den Rändern weich abgeschnitten."""
    def g(P):
        d = haut.f(P)
        d = d - dicke(P)
        return -f._weich_min(-d, -_grenze(P) * 0.8, 1.6)
    return f.Form(g, haut.unten - 5, haut.oben + 5)


def _streuen(P, N, abstand, rng):
    """Punkte mit Mindestabstand (abstand je Punkt) aus einem dichten Netz wählen."""
    folge = rng.permutation(len(P))
    baum = cKDTree(P)
    frei = np.ones(len(P), bool)
    aus = []
    for i in folge:
        if frei[i]:
            aus.append(i)
            frei[baum.query_ball_point(P[i], abstand[i])] = False
    return np.array(aus)


def _norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _fluss(p, nn, rng):
    """Wohin die Wolle fällt: Schwerkraft + nach hinten, am Hals nach hinten-unten, dazu ruhige Unordnung."""
    n = len(p)
    g = np.tile(v3(0, 0.42, -1.0), (n, 1))
    g[:, 1] += 0.5 * _band(p[:, 1], -28, -42)
    # am Rücken nach beiden Seiten, aber ohne harten Scheitel: zur Mitte hin immer mehr nach hinten
    oben = _band(nn[:, 2], 0.45, 0.95)
    seite = np.tanh((p[:, 0] + 3.2 * sk.rauschen(p, 0.15, 2, 5)) / 3.0) * oben
    g[:, 0] += seite * 0.9
    g[:, 1] += 0.5 * oben * (1 - np.abs(seite))
    # Schopf: fällt nach vorn auf die Stirn und etwas zur Seite
    q = welt_zu_kopf(p)
    st = (_band(q[:, 1], -4.0, 0.5) * _band(q[:, 2], -3.5, 0.5) * _band(p[:, 1], -40, -45))[:, None]
    vor = KU * 1.3 + np.stack([np.tanh(p[:, 0] / 2.5) * 0.55, 0 * p[:, 0], 0 * p[:, 0]], 1)
    g = g * (1 - st) + vor * st
    unruhe = np.stack([sk.rauschen(p, 0.085, 2, s) for s in (11, 12, 13)], 1) * 0.70 + rng.normal(size=(n, 3)) * 0.20
    g = g + unruhe
    return g - nn * np.einsum('ij,ij->i', g, nn)[:, None]


def straehnen(P, N, saat=3, dichte=1.0, ringe=13, ecken=3, faeden=24, kahl=None):
    """P, N: Oberfläche der Wollschicht (cm). Liefert Punkte, Flächen, Faser-Koordinaten und Tönung."""
    rng = np.random.default_rng(saat)
    q = welt_zu_kopf(P)
    kopfnah = _band(q[:, 1], -7, 0) * (P[:, 1] < -41)
    bein = _band(P[:, 2], 40, 33) * np.maximum(_band(np.abs(P[:, 1] + 21), 11, 7), _band(P[:, 1], 14, 24)) * _band(np.abs(P[:, 0]), 3, 6)
    klein = np.maximum.reduce([kopfnah * 0.9, bein * 0.55])
    ab = (1.62 - 0.62 * klein) / np.sqrt(dichte)
    if kahl is None:
        i = _streuen(P, N, ab * (0.80 + 0.4 * rng.random(len(P))), rng)
    else:  # zweiter Durchgang: Lücken füllen – die Strähne beginnt ein Stück davor, damit sie die Lücke zudeckt
        i = kahl[_streuen(P[kahl], N[kahl], ab[kahl] * 0.8, rng)]
        q_ = P[i] - _norm(_fluss(P[i], N[i], rng)) * (1.9 * (1 - 0.5 * klein[i]))[:, None]
        i = np.unique(cKDTree(P).query(q_)[1])
    i = i[P[i, 0] > -11.5]                                               # weiter rechts wird später gespiegelt
    n = len(i)
    p, nn, kl = P[i], N[i], klein[i]
    print('Strähnen:', n, flush=True)
    d = _fluss(p, nn, rng)
    # Büschel: Mittelpunkte im Abstand von etwa 5 cm; Spitzen laufen dorthin
    c = _streuen(p, nn, 5.6 - 2.8 * kl, rng)
    _, j = cKDTree(p[c]).query(p + _norm(d) * 1.0, k=1)
    zug = p[c][j] + _norm(d) * 3.2 - p
    zug -= nn * np.einsum('ij,ij->i', zug, nn)[:, None]
    rand = np.linalg.norm(p[c][j] - p, axis=1) / 3.2                       # 0 = Mitte des Büschels, 1 = Rand
    d = _norm(d) + 0.30 * zug
    d = _norm(d)
    hb = rng.normal(size=len(c))[j]                                        # Eigenart je Büschel
    unten = _band(-nn[:, 2], 0.35, 0.85) * _band(p[:, 2], 46, 38)          # Bauch: frei hängend
    L = (6.2 + 0.9 * _band(p[:, 2], 58, 46) + 0.5 * hb + rng.normal(size=n) * 0.7) * (1 - 0.52 * kl) * (1 - 0.22 * unten)
    L = np.clip(L, 1.5, 9)
    B = (1.32 + 0.16 * hb + rng.normal(size=n) * 0.20) * (1 - 0.45 * kl)
    B = np.clip(B, 0.45, 1.9)
    hoch = (1.25 + 0.42 * hb - 0.55 * rand + rng.normal(size=n) * 0.22) * (1 - 0.55 * kl)
    return _ausformen(P, N, p, nn, d, kl, hb, rand, unten, L, B, hoch, rng, ringe, ecken, faeden)


def _ausformen(P, N, p, nn, d, kl, hb, rand, unten, L, B, hoch, rng, ringe=13, ecken=3, faeden=24):
    """Aus Wurzelpunkt p, Richtung d, Länge L, Breite B und Höhe je Strähne die einzelnen Fasern als Netz rechnen."""
    n = len(p)
    # Lauf der Mittellinie
    s = np.linspace(0, 1, ringe)
    X = np.zeros((n, ringe, 3))
    quer = np.cross(d, nn)
    ph, ph2 = rng.random(n) * 6.28, rng.random(n) * 6.28
    kr = rng.normal(size=n) * 0.5
    welle = 0.22 * (1 - 0.4 * kl)[:, None] * (0.25 + 0.75 * s) * np.sin(2 * np.pi * s * (L / 2.3)[:, None] + ph[:, None])
    lauf = L[:, None] * (s ** 1.15)
    bogen = kr[:, None] * L[:, None] * 0.30 * s ** 2
    grund = p[:, None] + d[:, None] * (lauf * 0.86)[:, :, None] + quer[:, None] * (welle + bogen)[:, :, None]
    # Höhe über der Wollschicht: steigt aus der Tiefe, wölbt sich, Spitze senkt sich wieder (oder kringelt hoch)
    H = -1.1 + (hoch + 1.1)[:, None] * np.sin(np.clip(s * 1.35, 0, 1) * np.pi / 2) ** 0.9 - (0.75 * hoch)[:, None] * _band(s, 0.62, 1.0) * (rng.random(n) * 1.3 - 0.15)[:, None]
    baum = cKDTree(P)
    Q = grund.reshape(-1, 3)
    dist, k = baum.query(Q, k=4)
    w = 1 / (dist + 0.05)
    w /= w.sum(1, keepdims=True)
    NP, NQ = (P[k] * w[:, :, None]).sum(1), _norm((N[k] * w[:, :, None]).sum(1))
    hh = np.einsum('ij,ij->i', Q - NP, NQ)
    an = (Q + NQ * (H.ravel() - hh)[:, None]).reshape(n, ringe, 3)
    # frei hängend: von der Wurzel aus gerade nach unten
    frei = p[:, None] + nn[:, None] * H[:, :, None] + (_norm(d + v3(0, 0.0, -1.6)))[:, None] * (lauf * 0.62)[:, :, None] + quer[:, None] * (welle + bogen)[:, :, None]
    # auch Strähnen, die über eine Unterkante hinauslaufen, hängen frei
    ende = (NQ.reshape(n, ringe, 3)[:, :, 2] < -0.45) | (np.linalg.norm(Q - NP, axis=1).reshape(n, ringe) > 2.8)
    af = np.maximum(unten[:, None], np.clip(np.cumsum(ende, 1) / 5.0, 0, 1) * 0.0)
    X = an * (1 - af[:, :, None]) + frei * af[:, :, None]
    # Querschnitt
    T = _norm(np.gradient(X, axis=1))
    NN = NQ.reshape(n, ringe, 3) * (1 - af[:, :, None]) + nn[:, None] * af[:, :, None]
    S = _norm(np.cross(T, NN))
    U = np.cross(S, T)
    dreh = (rng.normal(size=n) * 0.35)[:, None] + s * (rng.normal(size=n) * 0.7)[:, None]
    S, U = S * np.cos(dreh)[:, :, None] + U * np.sin(dreh)[:, :, None], U * np.cos(dreh)[:, :, None] - S * np.sin(dreh)[:, :, None]
    # Jede Strähne besteht aus mehreren Fäden, die nebeneinander herlaufen, sich im Gleichtakt kräuseln und zur
    # Spitze zusammenlaufen – das ergibt den typischen „Stapel“ echter Schafwolle
    m = faeden
    prof = np.interp(s, [0, 0.12, 0.3, 0.55, 0.78, 0.92, 1], [0.75, 0.95, 1.0, 0.92, 0.66, 0.36, 0.10])
    w0 = np.arange(m) * 2.39996 + rng.random((n, 1)) * 6.28
    ro = np.sqrt((np.arange(m) + 0.35) / m) * (0.85 + 0.3 * rng.random((n, m)))
    dreh2 = (rng.normal(size=n) * 1.1)[:, None, None] * s[None, None]
    w1 = w0[:, :, None] + dreh2
    a_ = B[:, None, None] * ro[:, :, None] * prof[None, None]
    ox, oy = a_ * np.cos(w1), a_ * 0.55 * np.sin(w1)
    kph = ph2[:, None, None] + rng.normal(size=(n, m, 1)) * 0.40
    kraus = 0.12 * (1 - 0.45 * kl)[:, None, None] * np.sin(2 * np.pi * s[None, None] * (L / 1.25)[:, None, None] + kph) * _band(s, 0.05, 0.3)
    oy = oy + kraus
    ox = ox + 0.8 * np.roll(kraus, 2, 2)
    fz = rng.normal(size=(n, m, 2, 1)) * 6.28
    fein_ = 0.05 * _band(s, 0.1, 0.5)
    ox = ox + fein_ * np.sin(2 * np.pi * s[None, None] * (L / 1.9)[:, None, None] + fz[:, :, 0])
    oy = oy + fein_ * np.sin(2 * np.pi * s[None, None] * (L / 1.6)[:, None, None] + fz[:, :, 1])
    # einzelne Fäden stehen etwas ab oder sind kürzer
    ab_ = rng.normal(size=(n, m, 1)) * 0.16 * _band(s, 0.45, 1.0)
    ox = ox + ab_
    oy = oy + np.abs(rng.normal(size=(n, m, 1))) * 0.10 * _band(s, 0.5, 1.0)
    kurz = 1 - 0.28 * rng.random((n, m, 1)) ** 2
    si = np.clip(s[None, None] * kurz, 0, 1) * (ringe - 1)
    i0 = np.minimum(si.astype(int), ringe - 2)
    fr = (si - i0)[..., None]
    zeile = np.arange(n)[:, None, None]
    holen = lambda A: A[zeile, i0] * (1 - fr) + A[zeile, i0 + 1] * fr  # noqa: E731
    XX, SS, UU = holen(X), holen(S), holen(U)
    M = XX + SS * ox[..., None] + UU * oy[..., None]
    th = np.arange(ecken) * 2 * np.pi / ecken
    rf = (0.122 * B)[:, None, None] * (0.8 + 0.4 * rng.random((n, m, 1))) * np.interp(s, [0, 0.5, 0.8, 0.94, 1], [0.95, 1.0, 0.78, 0.5, 0.12])[None, None]
    V = M[..., None, :] + SS[..., None, :] * (rf[..., None] * np.cos(th))[..., None] + UU[..., None, :] * (rf[..., None] * 0.85 * np.sin(th))[..., None]
    a, b = np.meshgrid(np.arange(ringe - 1), np.arange(ecken), indexing='ij')
    b2 = (b + 1) % ecken
    F1 = np.stack([a * ecken + b, (a + 1) * ecken + b, (a + 1) * ecken + b2, a * ecken + b2], -1).reshape(-1, 4)
    F = (F1[None] + (np.arange(n * m) * ringe * ecken)[:, None, None]).reshape(-1, 4)
    form_ = (n, m, ringe, ecken)
    quer_ = rf[..., None] * np.cos(th) + 3.3 * np.arange(n * m).reshape(n, m, 1, 1)
    faser = np.stack(np.broadcast_arrays(quer_, rf[..., None] * np.sin(th), lauf[:, None, :, None]), -1).reshape(-1, 3)
    # Tönung: Wurzel tiefer und gelblicher, Spitzen ausgeblichen; je Büschel, Strähne und Faden etwas anders
    ton = 1 + 0.075 * hb[:, None] + rng.normal(size=n)[:, None] * 0.075 + rng.normal(size=(n, m)) * 0.05
    gelb = np.clip(0.45 + 0.30 * _gleich(p, 0.09, 2, 8)[:, None] + rng.normal(size=(n, 1)) * 0.12 + rng.normal(size=(n, m)) * 0.08, 0, 1)
    tiefe = np.broadcast_to(_band(s, 0.60, 0.05)[None, None, :, None], form_)
    k_ = ringe * ecken
    return V.reshape(-1, 3), F, faser, np.repeat(ton.ravel(), k_), np.repeat(gelb.ravel(), k_), tiefe.reshape(-1)


# --- Fransen: der Wollsaum am Bauch und einzelne spitze Locken (Stirn, Schwanz, Rücken) ---
FRANSE_B, FRANSE_L = 40.0, 8.8     # Größe des Saumbilds in cm (Breite, Länge)
LOCKEN, LOCKE_B, LOCKE_L = 4, 3.6, 8.8      # vier verschiedene Locken, je Bild 3,6 × 8,8 cm
ZIPFEL_ORT = v3(0, 0, 400.0)
LOCKE_X = lambda k: FRANSE_B + 8 + k * 8   # noqa: E731  (Mitte der k-ten Locke in der Vorlage)


def zipfel(saat=5):
    """Vorlage für Saum und Locken: flach ausgelegt aus denselben Fasern wie das Vlies, weit über dem Schaf. Wird mit
    durchsichtigem Hintergrund gebacken. y = 0 ist die Wurzel (steckt in der Wolle), nach +y hängen die Spitzen."""
    rng = np.random.default_rng(saat)
    gx, gy = np.meshgrid(np.arange(-12, LOCKE_X(LOCKEN) + 12, 0.8), np.arange(-14, 24, 0.8), indexing='ij')
    P = np.stack([gx.ravel(), gy.ravel(), 0 * gx.ravel()], 1)
    N = np.tile(v3(0, 0, 1), (len(P), 1))
    t = []

    def lege(x, y, z, L, B, neig, hoch):
        n = len(x)
        p = np.stack([x, y, z], 1)
        d = _norm(np.stack([neig, np.ones(n), 0 * x], 1))
        nul = np.zeros(n)
        t.append(_ausformen(P, N, p, np.tile(v3(0, 0, 1), (n, 1)), d, nul, rng.normal(size=n) * 0.5, nul + 0.5, nul, L, B, hoch, rng, 22, 4, 26))
    # Saum: hinten eine dichte kurze Lage (deckt die Wurzel), davor zwei Reihen spitzer Locken, immer zwei bis drei laufen zusammen
    x = np.arange(-1.0, FRANSE_B + 1.0, 0.95)
    lege(x + rng.normal(size=len(x)) * 0.2, 0 * x - 1.0, 0 * x, 4.6 + rng.random(len(x)) * 1.6, 1.25 + 0 * x, rng.normal(size=len(x)) * 0.10, 0.2 + 0 * x)
    for reihe, (ab, l0, h) in enumerate(((1.75, 6.6, 0.7), (2.2, 5.6, 1.5))):
        x = np.arange(0.4, FRANSE_B - 0.2, ab)
        x = x + rng.normal(size=len(x)) * 0.28
        paar = np.sin(np.arange(len(x)) * 2.1 + reihe) * 0.20                  # Nachbarn neigen sich zueinander
        lang = 1 + 0.16 * np.sin(x * 0.9 + 2 * reihe) + 0.10 * rng.normal(size=len(x))
        lege(x, -0.6 + 0.9 * reihe + rng.random(len(x)) * 0.8, 0 * x, np.clip(l0 * lang, 3.6, 7.6), np.clip(1.05 + rng.normal(size=len(x)) * 0.12, 0.8, 1.3), paar + rng.normal(size=len(x)) * 0.08, h + rng.random(len(x)) * 0.6)
    # Locken: zwei bis drei Strähnen, die sich zu einer Spitze zusammendrehen
    for k in range(LOCKEN):
        q = np.array([-0.55, 0.5, 0.0]) + rng.normal(size=3) * 0.1
        lege(LOCKE_X(k) + q, np.array([0.0, 0.3, 0.9]), 0 * q, np.array([6.6, 6.0, 7.2]) * rng.uniform(0.92, 1.06, 3), np.array([0.85, 0.80, 0.75]), -0.085 * q + rng.normal(size=3) * 0.03 + 0.07 * rng.choice([-1, 1]), np.array([0.5, 0.6, 1.3]))
    ab_ = np.cumsum([0] + [len(x[0]) for x in t])
    V, faser, ton, gelb, tiefe = (np.concatenate([x[q] for x in t]) for q in (0, 2, 3, 4, 5))
    s = szene.netz('zipfel_fein', (V + ZIPFEL_ORT) * CM, np.concatenate([x[1] + o for x, o in zip(t, ab_)]))
    szene.merkmal(s, 'faser', faser)
    # zwischen den Locken und an der Wurzel etwas dunkler, Kämme und Spitzen hell
    ton = 1 + (ton - 1) * 1.8
    h = np.clip(V[:, 2] / 2.0, 0, 1)
    ton = ton * (0.66 + 0.38 * h ** 0.8) * (0.72 + 0.28 * _band(V[:, 1], 0.5, 4.5))
    faerben(s, np.tile(v3(12, 0, 50), (len(V), 1)) + V * [0.0, 0.3, 0.0], ton, gelb, tiefe)     # saubere Flankenfarbe; Schmutz kommt über die Punktfarbe
    return s


def schwanz(saat=9):
    """Feiner Wollschwanz: Rohr aus Wolle, darauf hängende Strähnen, die unten in Zipfeln auslaufen."""
    rng = np.random.default_rng(saat)
    G = schwanz_rohr(90, 72, 0.80)
    o = f.aussen_richten(f.ringe('schwanz_fein', G, geschlossen_oben=True, geschlossen_unten=True))
    P, N = szene.punkte(o), szene.normalen(o)
    h = 0.45 * sk.rauschen(P, (0.32, 0.32, 0.14), 2, 41)
    P = P + N * h[:, None]
    szene.setze_punkte(o, P * CM)
    faser = np.c_[P[:, 0] * 1.4, P[:, 1] * 1.2, P[:, 2]]
    szene.merkmal(o, 'faser', faser)
    faerben(o, P, np.full(len(P), 0.86), np.full(len(P), 0.45), np.full(len(P), 0.7))
    i = _streuen(P, N, 1.35 * (0.8 + 0.4 * rng.random(len(P))), rng)
    p, nn = P[i], N[i]
    n = len(i)
    unten = _band(p[:, 2], 44, 33)
    # Lauf nach unten, zur Mitte hin zusammenlaufend, leicht unruhig
    d = np.stack([-0.10 * p[:, 0] * unten - 0.02 * p[:, 0], 0.10 - 0.12 * unten, -np.ones(n)], 1) + np.stack([0.30 * sk.rauschen(p, 0.16, 2, s) for s in (42, 43, 44)], 1) + rng.normal(size=(n, 3)) * 0.10
    d = _norm(d - nn * np.einsum('ij,ij->i', d, nn)[:, None])
    c = _streuen(p, nn, np.full(n, 3.6), rng)
    _, j = cKDTree(p[c]).query(p)
    zug = p[c][j] + d * 2.6 - p
    d = _norm(d + 0.28 * (zug - nn * np.einsum('ij,ij->i', zug, nn)[:, None]))
    hb = rng.normal(size=len(c))[j]
    L = np.clip(5.6 + 0.5 * hb + rng.normal(size=n) * 0.7 - 0.8 * unten, 2.5, 7.5)
    L = np.minimum(L, np.maximum(2.2, (p[:, 2] - 27.5 + rng.normal(size=n) * 1.4) * 1.1))       # nicht länger als bis kurz übers Sprunggelenk
    B = np.clip(1.10 + 0.14 * hb + rng.normal(size=n) * 0.15, 0.6, 1.5) * (1 - 0.2 * unten)
    V, F, fa, ton, gelb, tiefe = _ausformen(P, N, p, nn, d, np.full(n, 0.2), hb, np.linalg.norm(p[c][j] - p, axis=1) / 2.4, np.zeros(n), L, B, 0.95 + 0.3 * hb + rng.normal(size=n) * 0.2, rng)
    s = szene.netz('schwanz_strang', V * CM, F)
    szene.merkmal(s, 'faser', fa)
    faerben(s, V, ton, gelb, tiefe)
    print('Schwanz:', n, 'Strähnen, unten bis', round(float(V[:, 2].min()), 1), 'cm', flush=True)
    return szene.verbinden([o, s], 'schwanz_fein')


def bauen(fein=0.55, dichte=1.0, haut=None):
    """Wollschicht und Strähnen als zwei Objekte (Modelleinheiten)."""
    haut = haut or haut_ganz()
    grund = f.zu_netz(grund_form(haut), 'vlies_grund', fein, symm=True)
    P = szene.punkte(grund)
    # Büschel auch in der Schicht selbst: große, unregelmäßige Beulen
    N = szene.normalen(grund)
    q = welt_zu_kopf(P)
    ruhig = _band(q[:, 1], -4, 1) * (P[:, 1] < -41)
    beule = 1.3 * _gleich(P, 0.085, 1, 21) + 0.9 * _gleich(P, 0.17, 2, 22) + 0.3 * _gleich(P, 0.36, 1, 23)
    P = P + N * (beule * (1 - 0.75 * ruhig))[:, None]
    szene.setze_punkte(grund, P)
    P, N = szene.punkte(grund), szene.normalen(grund)
    V, F, faser, ton, gelb, tiefe = straehnen(P, N, dichte=dichte)
    teile = [(V, F, faser, ton, gelb, tiefe)]
    for lauf in range(2):
        d = cKDTree(np.concatenate([t[0] for t in teile])[::3]).query(P + N * 0.75)[0]
        kahl = np.nonzero((d > 0.62) & (P[:, 0] > -10.5))[0]
        print(f'kahle Fläche {len(kahl) / len(P) * 100:.1f} %', flush=True)
        if len(kahl) < 20:
            break
        teile.append(straehnen(P, N, 40 + lauf, dichte, kahl=kahl))
    ab_ = np.cumsum([0] + [len(t[0]) for t in teile])
    F = np.concatenate([t[1] + o for t, o in zip(teile, ab_)])
    V, faser, ton, gelb, tiefe = (np.concatenate([t[q] for t in teile]) for q in (0, 2, 3, 4, 5))
    s = szene.netz('vlies_straehnen', V * CM, F)
    szene.setze_punkte(grund, P * CM)
    m = np.concatenate([V])
    szene.merkmal(s, 'faser', faser)
    faerben(s, m, ton, gelb, tiefe)
    szene.merkmal(grund, 'faser', np.c_[P[:, 0] * 1.4 + P[:, 2] * 0.5, P[:, 1] * 0.4, P[:, 2] + P[:, 1] * 0.5])
    kante = _band(_grenze(P), -2.6, -0.8)                                  # Schnittkante an Kehle und Beinen liegt im Schatten der Wolle
    faerben(grund, P, 0.94 - 0.16 * kante, np.full(len(P), 0.45), 0.55 + 0.25 * kante)
    return grund, s


def faerben(ob, P, ton, gelb, tiefe):
    """Farbe je Punkt (linear): rahmweiß, in der Tiefe wollfett-gelb, oben vom Wetter grau, unten und hinten schmutzig."""
    weiss, creme, tief_ = (np.array(material_linear(c)) for c in ('#efe9dd', '#e6dac2', '#bda785'))
    staub, erde = (np.array(material_linear(c)) for c in ('#dcd4c5', '#8b7757'))
    F = weiss * (1 - gelb[:, None]) + creme * gelb[:, None]
    F = F * ton[:, None]
    F = F * (1 - 0.55 * tiefe[:, None]) + tief_ * 0.55 * tiefe[:, None]
    wetter = _band(P[:, 2], 60, 72) * (0.10 + 0.25 * np.clip(_gleich(P, 0.2, 3, 31) + 0.4, 0, 1))
    F = F * (1 - wetter[:, None]) + staub * wetter[:, None]
    # Schmutz: Bauch, Unterkante der Beine, Knie und unter dem Schwanz; fleckig
    r = np.clip(0.5 + 0.7 * _gleich(P, 0.24, 3, 33), 0, 1)
    schm = np.maximum.reduce([0.62 * _band(P[:, 2], 38, 28), 0.42 * _band(P[:, 1], 33, 40) * _band(P[:, 2], 58, 36) * _band(np.abs(P[:, 0]), 12, 5), 0.25 * _band(P[:, 2], 44, 36)])
    schm = np.clip(schm * (0.35 + 0.95 * r), 0, 0.75)[:, None]
    F = F * (1 - schm) + erde * schm
    szene.merkmal(ob, 'farbe', np.clip(F, 0, 1))


def material_linear(h):
    from lib import material
    return material.linear(h)
