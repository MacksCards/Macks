"""Baut Musketier, Kanonier und Reiter: gleicher Körper, gleiches Skelett und gleiche Werkzeuge wie der Schwertkämpfer, eigenes Gesicht, eigene Kleidung.

Aufruf:  $BLENDER_PY schuetzen.py musketier|kanonier|reiter [stufe …] [nur=teil+teil] [probe] [ziel=<ordner>]
Stufen:  koerper kopf kleider form fern backen backen_fern figur   (ohne Angabe: alle; „kleider:hut+binde“ baut nur diese)
Vorher müssen die Teile des Holzfällers und des Schwertkämpfers im Zwischenlager liegen (bauen.py bis=fein).
Es läuft immer nur ein Programm; Dauer etwa 25 Minuten je Figur auf einem Kern. Das Geschütz baut ../kanone/bauen.py.
"""
import os
import sys
import bpy
import werk
from stoffe import *
import teile as T
import leicht
import alltag_kopf
from alltag import anmelden, backen
from lib import ausgabe, pruefer, bewegung as bw

LEUTE = dict(musketier='m', kanonier='n', reiter='r')
STUFEN = ['koerper', 'kopf', 'kleider', 'form', 'fern', 'backen', 'backen_fern', 'figur']

alltag_kopf.ART.update(
    m=dict(haut='#b08160', haar='#6d4a2c', grau=0.03, alt=0.95, bart=0.0030, bart_n=5200, schnurr='schmal', haare=0.088, roete=0.75, iris=(0.045, 0.060, 0.050), saat=51),
    n=dict(haut='#a5714f', haar='#5e2f1a', grau=0.10, alt=1.45, bart=0.0118, bart_n=19000, schnurr='voll', haare=0.022, roete=1.15, iris=(0.050, 0.070, 0.085), saat=67),
    r=dict(haut='#b88768', haar='#33261c', grau=0.22, alt=1.25, bart=0.0026, bart_n=5200, schnurr='voll', haare=0.050, roete=0.70, iris=(0.040, 0.055, 0.070), saat=83))


def form_m(z):
    """Musketier: schlankes Gesicht, gerade kräftige Nase, hohe Wangenknochen, markantes Kinn."""
    z((0.034, -0.045, 0.876), (0.026, 0.036, 0.024), (-0.0030, 0.0, 0.0))
    z((0.0, -0.102, 0.9245), (0.0075, 0.014, 0.013), (0, -0.0022, 0.0004))             # gerader Rücken
    z((0.0, -0.111, 0.9075), (0.0110, 0.020, 0.011), (0, -0.0022, 0.0006))
    z((0.0090, -0.095, 0.9065), (0.0085, 0.013, 0.0085), (-0.0010, 0, 0.0004))
    z((0.036, -0.071, 0.9150), (0.016, 0.022, 0.011), (0.0024, -0.0018, 0.0010))
    z((0.035, -0.064, 0.8960), (0.018, 0.028, 0.018), (-0.0028, 0.0018, 0))
    z((0.0, -0.092, 0.8620), (0.020, 0.024, 0.016), (0, -0.0034, -0.0010))
    z((0.0195, -0.095, 0.9425), (0.022, 0.020, 0.0110), (0, -0.0012, -0.0004))


def form_n(z):
    """Kanonier: breiter Schädel, gebrochene Nase, wulstige Brauen, Stiernacken."""
    z((0.038, -0.040, 0.882), (0.030, 0.038, 0.028), (0.0052, 0.0, -0.0006))
    z((0.0, -0.090, 0.8640), (0.028, 0.026, 0.018), (0, -0.0018, -0.0010))
    z((0.0, -0.103, 0.9250), (0.0100, 0.014, 0.010), (0, 0.0036, 0))                    # eingedrückt
    z((0.0, -0.103, 0.9180), (0.0100, 0.014, 0.008), (0.0022, -0.0018, 0))              # und schief
    z((0.0, -0.110, 0.9070), (0.0140, 0.020, 0.012), (0.0010, -0.0010, -0.0010))
    z((0.0095, -0.094, 0.9060), (0.0090, 0.013, 0.0085), (0.0024, -0.0006, 0))
    z((0.020, -0.096, 0.9430), (0.024, 0.020, 0.0110), (0.0004, -0.0030, -0.0016))
    z((0.036, -0.066, 0.9040), (0.020, 0.026, 0.018), (0.0030, -0.0020, 0))
    z((0.055, -0.004, 0.914), (0.012, 0.020, 0.024), (0.0024, 0.0, 0))
    z((0.034, 0.010, 0.850), (0.030, 0.040, 0.030), (0.0050, 0.0010, 0))


def form_r(z):
    """Reiter: langes, hageres Gesicht, Adlernase, tiefe Wangen, kräftiges Kinn."""
    z((0.0, -0.103, 0.9260), (0.0085, 0.014, 0.012), (0, -0.0046, 0.0006))             # Höcker
    z((0.0, -0.111, 0.9080), (0.0105, 0.020, 0.011), (0, -0.0012, -0.0016))            # Spitze zieht nach unten
    z((0.0090, -0.095, 0.9065), (0.0085, 0.013, 0.0085), (-0.0006, 0, 0))
    z((0.036, -0.072, 0.9140), (0.016, 0.022, 0.011), (0.0026, -0.0022, 0.0006))
    z((0.034, -0.062, 0.8940), (0.019, 0.028, 0.019), (-0.0042, 0.0026, 0))
    z((0.0, -0.090, 0.8620), (0.022, 0.026, 0.016), (0, -0.0030, -0.0030))
    z((0.020, -0.096, 0.9430), (0.023, 0.020, 0.0110), (0, -0.0022, -0.0012))


alltag_kopf.FORMEN.update(m=form_m, n=form_n, r=form_r)


def knochen_anpassen(kz):
    """Freie Knochen neu vergeben (es bleiben 32): Musketier „muendung“ (an der Waffe) und „hut“ (fällt beim Sturz herunter, trägt die
    Feder); Kanonier „glut“ (glimmendes Ende des Luntenstocks)."""
    szene.leeren()
    werk.KOERPER[0] = f'koerper_{kz}'
    m = __import__({v: k for k, v in LEUTE.items()}[kz])
    from schuetzen_kleider import in_die_hand
    neu = {}
    if kz == 'm':
        R, p = in_die_hand([], 'r')
        a = R @ m.MUENDUNG + p
        neu['schild_l'] = ('muendung', 'werkzeug_r', a, a + R @ np.array([0, 0, 0.05]))
        c = m._hut_c()
        neu['last'] = ('hut', 'kopf', c, c + [0, 0, 0.05])
    elif kz == 'n':
        R, p = in_die_hand([], 'l')
        a = R @ np.array(m.GLUT) + p
        neu['schild_l'] = ('glut', 'werkzeug_l', a, a + R @ np.array([0, 0, 0.05]))
    szene.leeren()
    L = holen('koerper')
    arm = L['skelett']
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    E = arm.data.edit_bones
    for alt, (name, eltern, a, b) in neu.items():
        if alt in E:
            E[alt].name = name
        k = E[name]
        k.parent, k.use_connect, k.head, k.tail = E[eltern], False, a, b
    if kz == 'm':
        E['feder'].parent = E['hut']
    bpy.ops.object.mode_set(mode='OBJECT')
    sichern(f'koerper_{kz}', *L.values())


def augen_heller(o, farbe):
    """Unter der Hutkrempe wirken die Augen leicht schwarz: kleinere Iris, mehr und helleres Weiß, deutlicher Lichtpunkt."""
    P = szene.punkte(o)
    r = np.ptp(P[:, 0]) / 2
    Q = P - np.array([(P[:, 0].max() + P[:, 0].min()) / 2, P[:, 1].min() + r, (P[:, 2].max() + P[:, 2].min()) / 2])
    t = np.degrees(np.arctan2(np.hypot(Q[:, 0], Q[:, 2]), -Q[:, 1]))
    F = np.array([[0.62, 0.55, 0.48]]) * (1 - 0.30 * sk.weich(t, 40, 75))[:, None]
    iris = np.array(farbe)[None] * 1.7 * (0.75 + 0.8 * sk.weich(t, 22, 12))[:, None]
    for f, k in ((iris, sk.weich(t, 28, 25)), (0.004, sk.weich(t, 11, 9))):
        F = F * (1 - k[:, None]) + f * k[:, None]
    F = F * (1 - 0.55 * sk.weich(Q[:, 2] / r, 0.06, 0.36))[:, None]
    k = sk.weich(np.linalg.norm(Q / r - np.array([0.18, -0.95, 0.16]), axis=1), 0.12, 0.05)[:, None]
    szene.merkmal(o, 'tonung', F * (1 - k) + 0.60 * k)


def haende(kz):
    """Hände im Hautton dieser Figur, mit Adern, Knöcheln und Nägeln."""
    from kopf import haende as h
    szene.leeren()
    werk.KOERPER[0] = 'koerper'
    ko = holen('koerper')['koerper']
    ko.modifiers.clear()
    ko.vertex_groups.clear()
    ko.parent = None
    sichern(f'{kz}_haende', *h(ko, material.haut(alltag_kopf.ART[kz]['haut'], 'handhaut', schmutz=0.16 if kz == 'm' else 0.34), g_()))


def fernmaske(o, kz, m, wer):
    """Fern-Fassung: Dreiecke, die auf einem Teil in Besitzerfarbe liegen (die Hose), an der Farbgrenze abtrennen und einfärben."""
    import bmesh
    from scipy.spatial import cKDTree
    N = holen(f'{kz}_leicht_nah')
    szene.loeschen(N.pop('skelett'))
    C, bunt = [], []
    for n, t in N.items():
        if T.kurz(n) not in T.EXTRA[wer]:
            D = szene.punkte(t)[szene.dreiecke(t)]
            C.append(np.concatenate([D[:, 0] * u + D[:, 1] * v + D[:, 2] * (1 - u - v) for u in np.arange(0.05, 1, 0.15) for v in np.arange(0.05, 1 - u, 0.15)]))
            bunt.append(np.full(len(C[-1]), T.kurz(n) in m.BESITZER))
        szene.loeschen(t)
    bunt, C = np.concatenate(bunt), np.concatenate(C)
    if not bunt.any():
        return np.zeros(len(o.data.vertices))
    ja, nein = cKDTree(C[bunt]), cKDTree(C[~bunt])

    def f(Q):          # > 0: näher an der Hose als an allem anderen
        return nein.query(Q, k=3)[0].mean(1) - ja.query(Q, k=3)[0].mean(1)
    P = szene.punkte(o)
    g = f(P)
    g[np.abs(g) < 0.0025] = 0.0      # Punkte fast auf der Grenze nicht noch einmal teilen
    b = bmesh.new()
    b.from_mesh(o.data)
    b.verts.ensure_lookup_table()
    neu = [v for v in b.verts if g[v.index] == 0]
    for k in list(b.edges):
        u, v = k.verts
        gu, gv = g[u.index], g[v.index]
        if gu * gv < 0:
            _, m_ = bmesh.utils.edge_split(k, u, gu / (gu - gv))
            neu.append(m_)
    bmesh.ops.connect_verts(b, verts=neu)          # die Flächen genau entlang der Farbgrenze teilen
    bmesh.ops.triangulate(b, faces=[q for q in b.faces if len(q.verts) > 3])
    b.verts.ensure_lookup_table()
    b.faces.ensure_lookup_table()
    farbig = f(np.array([q.calc_center_median() for q in b.faces])) > 0
    b.faces.index_update()
    bmesh.ops.split_edges(b, edges=[k for k in b.edges if len({bool(farbig[q.index]) for q in k.link_faces}) > 1])
    b.to_mesh(o.data)
    b.free()
    aus = np.zeros(len(o.data.vertices))
    for q in o.data.polygons:
        if farbig[q.index]:
            aus[list(q.vertices)] = 1.0
    return aus


def figur(wer, m, ziel):
    """Wie alltag.figur, dazu die Maske für die Besitzerfarbe."""
    ausgabe.RELIEF_SAUBER = True
    kz, akt = m.KZ, None
    lose = {t['name']: t['knochen'] for t in T.TEILE[wer] if t['name'] in m.LOSE}
    for art in ('nah', 'fern'):
        szene.leeren()
        L = holen(f'{kz}_leicht_{art}')
        arm = L.pop('skelett')
        bi = {k: os.path.join(LAGER, f'{kz}-{art}-{k}.png') for k in ('farbe', 'normal', 'orm')}
        mat = ausgabe.material_mit_bildern(f'{wer}-{art}', bi, doppelseitig=True)
        extra, haupt = [], []
        K = {T.kurz(n): o for n, o in L.items()}
        for oben, unten, d in m.NACHDRUECKEN[art]:      # letzte kleine Durchstiche: das untere Teil weicht nach innen aus
            leicht.druecken(K[oben], K[unten], d, 0.020)
        if art == 'nah' and hasattr(m, 'anhaengen'):
            m.anhaengen(K, arm)
        for n, o in L.items():
            k = T.kurz(n)
            if k.startswith(('schuhe', 'stiefel', 'figur')):
                leicht.zehen_klar(o, arm)
            material.zuweisen(o, mat)
            ausgabe.besitzermaske(o, fernmaske(o, kz, m, wer) if k == 'figur' else np.full(len(o.data.vertices), float(k in m.BESITZER)))
            if k in lose:
                o.name = o.data.name = k
                extra.append((o, lose[k]))
            else:
                haupt.append(o)
        p = os.path.join(ziel, wer + ('' if art == 'nah' else '-fern') + '.glb')
        if art == 'nah':
            rig = bw.Rig(arm)
            schuh = next(o for o in haupt if T.kurz(o['teil']) in ('schuhe', 'stiefel'))
            so = {s: bw.sohle_messen(schuh, rig, s) for s in 'lr'}
            B = m.bewegungen(arm, so)
            akt = []
            for b in B:
                akt.append(b.backen())
                melde(b.name, 'Becken gesenkt', round(getattr(b, 'abgesenkt', 0), 4), 'Fuß verfehlt', round(getattr(b, 'fehler', 0), 5), 'Hand verfehlt', round(getattr(b, 'handfehler', 0), 4), 'Handgelenk verdreht', round(getattr(b, 'verdreht', 0)))
            os.makedirs(ziel, exist_ok=True)
            ausgabe.meta(p[:-4] + '.json', wer, B, besitzerfarbe=True, massstab=0.5, **m.meta())
        haupt[0].name = wer
        ausgabe.glb(p, haupt, arm, akt if art == 'nah' else None, extra=extra)
        pruefer.pruefe(p)


if __name__ == '__main__':
    worte = sys.argv[1:]
    wer = next(w for w in worte if w in LEUTE)
    kz = LEUTE[wer]
    opt = dict(w.split('=', 1) for w in worte if '=' in w)
    st = [w for w in worte if w.split(':')[0] in STUFEN] or STUFEN
    nur = opt['nur'].split('+') if 'nur' in opt else None
    ueber = 1 if 'probe' in worte else 2
    for s in st:
        s, _, welche = s.partition(':')
        if s == 'koerper':
            alltag_kopf.koerper(kz)
            knochen_anpassen(kz)
            haende(kz)
            continue
        m = anmelden(wer)
        if s == 'kopf':
            alltag_kopf.bauen(kz, m.unterm_hut())
            szene.leeren()
            L = holen(f'{kz}_kopf')
            if hasattr(m, 'haare_ordnen'):
                m.stirn_frei(L['haare'])
                szene.setze_punkte(L['haare'], m.haare_ordnen(szene.punkte(L['haare'])))
            if hasattr(m, 'scheitel'):
                m.scheitel(L)
            for q in 'lr':
                augen_heller(L[f'augapfel_{q}'], alltag_kopf.ART[kz]['iris'])
            sichern(f'{kz}_kopf', *L.values())
        elif s == 'kleider':
            for t in (welche.split('+') if welche else m.BAUEN):
                szene.leeren()
                melde('—', t)
                getattr(m, t)()
        elif s == 'form':
            leicht.bauen(wer)
        elif s == 'fern':
            leicht.fernform(wer)
        elif s == 'backen':
            backen(wer, m, 'nah', 1024, ueber, nur)
        elif s == 'backen_fern':
            backen(wer, m, 'fern', 256, 2, nur)
        elif s == 'figur':
            figur(wer, m, opt.get('ziel') or ausgabe.ZIEL)
