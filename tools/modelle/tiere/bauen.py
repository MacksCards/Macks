"""Pferd, Schwein, Hirsch bauen:

  $BLENDER_PY tools/modelle/tiere/bauen.py <tier> <arbeitsordner> [fein] [leicht] [backen] [fern] [bewegung]

tier = pferd | schwein | hirsch. Ohne Schritte: alle. Jeder Schritt speichert seinen Stand im Arbeitsordner, der nächste baut darauf auf.
  fein      Körper, Haare, Zeug in voller Feinheit      → fein.blend   (ansehen: schnelle Bilder davon)
  leicht    leichte Fassung, Abwicklung, Skelett        → leicht.blend
  backen    Bilder: Farbe, Relief, Schatten/Rauheit     → <tier>-*.png
  fern      einfache Fassung für große Entfernung       → fern.blend, <tier>-fern-*.png
  gewichte  nur die Gewichte neu
  bewegung  Bewegungen, GLB und Meta-Datei              → public/models/figuren/
Je Tier: <tier>.py = Form, <tier>_fein.py = Bemalung und Haare, <tier>_leicht.py = leichte Teile, <tier>_gang.py = Bewegungen.
"""
import importlib
import json
import os
import sys
import time
from formbau import *
import bpy
from lib import ausgabe, backen, bild, bewegung as bw, material, netz, pruefer, skelett

TIER, AUS = sys.argv[1], os.path.abspath(sys.argv[2])
SCHRITTE = sys.argv[3:] or ['fein', 'leicht', 'backen', 'fern', 'bewegung']
ZIEL = os.environ.get('TIER_ZIEL', ausgabe.ZIEL)
GROESSE = int(os.environ.get('TIER_BILD', '1024'))
T0 = time.time()
LAGER.update(ordner=AUS + '/lager', dateien=(os.path.join(HIER, TIER + '.py'),))
O = lambda n: bpy.data.objects[n]  # noqa: E731
teil = lambda n: importlib.import_module(f'{TIER}_{n}')  # noqa: E731


def sag(*a):
    print(f'[{time.time() - T0:.0f} s]', *a, flush=True)


def fein():
    szene.leeren()
    teil('fein').bauen(float(os.environ.get('FEIN', '0.36')), sag)
    szene.speichern(AUS + '/fein.blend')


def ansehen():
    """Nur ansehen: feine Fassung als Bild (ohne Spiel-Farbe)."""
    t = importlib.import_module(TIER)
    szene.laden(AUS + '/fein.blend')
    for m in bpy.data.materials:                        # Muster steckt im Metall-Eingang: hier abklemmen
        for n in m.node_tree.nodes if m.use_nodes else []:
            if n.type == 'BSDF_PRINCIPLED':
                for l in list(n.inputs['Metallic'].links):
                    m.node_tree.links.remove(l)
                n.inputs['Metallic'].default_value = 0
    bild.buehne(boden=True, grund=(0.09, 0.14, 0.04))
    w = t.LEIB[6][1]
    g = w / 146 * 3.6
    bild.bogen(AUS + '/fein-ganz.png', [dict(seite=90, hoehe=6), dict(seite=-50, hoehe=14), dict(seite=20, hoehe=10), dict(seite=140, hoehe=25)], 2, ziel=(0, -0.15 * g / 3.6, w * 0.72 * CM), abstand=g, brennweite=60, groesse=(900, 760), strahlen=16)
    zk = tuple(float(q) for q in t.K.welt((0, t.SCHAEDEL[-1][0] * 0.4, -8)) * CM)
    bild.bogen(AUS + '/fein-kopf.png', [dict(seite=80, hoehe=5), dict(seite=30, hoehe=10)], 2, ziel=zk, abstand=t.SCHAEDEL[-1][0] / 59 * 1.35, brennweite=70, groesse=(900, 800), strahlen=16)


# --- leicht ---
def _leichte():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.endswith('_leicht')]


def leicht(name='leicht', L=None):
    import leichtbau as lb
    m = teil('leicht')
    szene.laden(AUS + '/fein.blend')
    nah = name == 'leicht'
    m.bauen(m.NAH if nah else m.FERN, nah, sag)
    n = sum(netz.anzahl_dreiecke(o) for o in _leichte())
    links = [(o, lb.linke_bilder(o)) for o in _leichte()]   # gespiegelte Dreiecke brauchen keinen eigenen Platz im Bild
    netz.packen([q for _, q in links], rand=4 if nah else 8, bild=1024 if nah else 256, raster=320 if nah else 200)
    for o, q in links:
        g = lb.gespiegelt(o)
        U = lb.uv(o).copy()
        U[g == 0] = lb.uv(q)
        U = _spiegelbild(o, U, g)
        o.data.uv_layers.active.uv.foreach_set('vector', U.astype(np.float32).ravel())
        bpy.data.objects.remove(q)
        lb.nur_links(o, o.name[:-7] + '_back')
    arm = skelett.bauen(lb.knochen_liste(m))
    m.gewichte(arm, {o.name: o for o in _leichte()})
    sag('leichte Fassung:', n, 'Dreiecke,', len(arm.data.bones), 'Knochen')
    szene.speichern(f'{AUS}/{name}.blend')


def _spiegelbild(o, U, g):
    """Rechte Dreiecke bekommen die Bildlage ihres linken Gegenstücks."""
    P, T = szene.punkte(o), szene.dreiecke(o)
    k = np.round(P / 2e-6).astype(np.int64)
    links = {}
    for i in np.nonzero(g == 0)[0]:
        links[frozenset(map(tuple, k[T[i]]))] = i
    aus = U.copy()
    for i in np.nonzero(g > 0)[0]:
        e = [tuple(q) for q in k[T[i]] * [-1, 1, 1]]
        j = links[frozenset(e)]
        l = [tuple(q) for q in k[T[j]]]
        aus[i] = [U[j][l.index(q)] for q in e]
    return aus


# --- backen ---
STAND = {}


def _anpassen():
    """Relief säubern, Schatten weich machen, Treffer der Haare merken (daraus wird der durchsichtige Rand)."""
    from scipy import ndimage
    leuchten, lauf = backen._leuchten, backen._lauf

    def l(mats, was):
        STAND['was'] = was
        return leuchten(mats, was)

    def r(leicht_, fein_, bild_, art, *a):
        n, k = leicht_.name, bild_.size[0] / 2048
        haar = n[:-5] + '_leicht' in STAND['haar']
        if n[:-5] + '_leicht' in STAND.get('weit', {}):
            a = (*a[:-1], a[-2] * STAND['weit'][n[:-5] + '_leicht'])
        e = lauf(leicht_, fein_, bild_, art, *a)
        if art == 'EMIT' and STAND['was'] == 'treffer' and haar:
            STAND['treffer'] = np.maximum(STAND.get('treffer', 0), e[:, :, 0])
        if art == 'NORMAL':
            N, m = e * 2 - 1, e.max(2) > 0
            N[m & (N[:, :, 2] < 0.12)] = (0, 0, 1)
            if haar:
                w = m.astype(np.float32)
                g = lambda s: np.stack([ndimage.gaussian_filter(N[:, :, i] * w, s * k) for i in range(3)], 2) / np.maximum(ndimage.gaussian_filter(w, s * k), 1e-3)[:, :, None]  # noqa: E731
                N = g(0.9) * 0.45 + g(4.0) * 0.6
                N[:, :, 2] = np.maximum(N[:, :, 2], 0.35)
            N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-6)
            e = np.where(m[:, :, None], N * 0.5 + 0.5, e)
        if art == 'AO':
            m = (e.max(2) > 0).astype(np.float32)
            s = (1.6 if haar else 4.0 if n.startswith('haut') else 2.2) * k
            g = ndimage.gaussian_filter(e[:, :, 0] * m, s) / np.maximum(ndimage.gaussian_filter(m, s), 1e-3)
            e = np.repeat(np.maximum(g, 0.42)[:, :, None], 3, 2)
        return e
    backen._leuchten, backen._lauf = l, r


_anpassen()
backen.RAND_SAUBER = True
ausgabe.RELIEF_SAUBER = True


def _ohr_ab(b):
    """Backnetz der Haut in Haut und Ohr teilen: Alle Ohrpunkte liegen genau auf der Ohrform."""
    from scipy.spatial import cKDTree
    import leichtbau as lb
    P, T, U = szene.punkte(b), szene.dreiecke(b), lb.uv(b)
    ohr = cKDTree(teil('leicht').ohr_punkte(60, 64).reshape(-1, 3) * CM).query(P)[0] < 0.03 * CM
    m = ohr[T].all(1)
    q = szene.kopie(b, 'ohr_back')
    lb.neu(q, P, T[m], U[m])
    lb.neu(b, P, T[~m], U[~m])
    sag('Ohr getrennt:', int(m.sum()), 'von', len(m), 'Dreiecken')
    return b, q


def _backen(name, groesse, m, **kw):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.render.threads_mode, s.render.threads = 'FIXED', szene.KERNE
    STAND.clear()
    STAND['haar'], STAND['weit'] = m.HAAR, getattr(m, 'HAAR_WEIT', {})
    paare, vor = [], []
    fern_ = name.endswith('-fern')
    for n, (fe, kf) in m.BACKEN.items():
        if n not in bpy.data.objects:
            continue
        b = O(n[:-7] + '_back')
        b.modifiers.clear()
        fe = list(fe)
        if fern_:                                        # zusammengelegte Teile: alles Feine, was sonst kein eigenes leichtes Teil hat
            fe += [q for x, (y, _) in m.BACKEN.items() if x not in bpy.data.objects and n in m.FERN_STATT.get(x, ()) for q in y]
        kf = kf * CM * (1.8 if fern_ else 1)
        if n == 'haut_leicht' and getattr(m, 'OHR_EIGEN', False):
            b, ohr = _ohr_ab(b)
            fe.remove('ohr_l')
            paare.append((ohr, [O('ohr_l')], kf))
        paare.append((b, [O(q) for q in fe if q in bpy.data.objects], kf))
        vor.append(b)
    for o in _leichte():
        o.hide_render = True
    for n in getattr(m, 'OHNE_SCHATTEN', ()):            # bewegliche Teile werfen keinen festen Schatten auf die Haut
        if n in bpy.data.objects:
            O(n).visible_shadow = O(n).visible_diffuse = False
    umg = [o for o in s.objects if o.type == 'MESH' and o.name.endswith('_r')]
    b = backen.backen(paare, AUS, name, groesse=groesse, umgebung=umg, **{**dict(strahlen_ao=24, ao_weite=0.16, ao_in_farbe=0.45, hell=1.0, satt=1.08), **getattr(m, 'BACKWERTE', {}), **kw})
    _muster_schaerfen(name)
    if m.HAAR:
        _durchsichtig(name, groesse, m)
    if fern_ and hasattr(m, 'nachmalen'):
        _nachmalen(name, groesse, m)
    sag('gebacken', name, b['belegt'])


def _muster_schaerfen(name):
    """Blau-Kanal am Rand etwas zurücknehmen: sonst bleibt um Riemen und Augen ein heller, ungefärbter Saum stehen."""
    from PIL import Image
    from scipy import ndimage
    p = f'{AUS}/{name}-orm.png'
    a = np.asarray(Image.open(p).convert('RGB')).copy()
    b = np.clip((a[:, :, 2] / 255 - 0.40) / 0.45, 0, 1)
    a[:, :, 2] = np.round(ndimage.gaussian_filter(ndimage.grey_erosion(b, 3), 0.5) * 255)
    Image.fromarray(a).save(p)


def _durchsichtig(name, groesse, m):
    from PIL import Image
    from scipy import ndimage
    t = (np.asarray(STAND['treffer']) > 0.5).astype(np.float32)
    k = t.shape[0] // groesse
    a = ndimage.gaussian_filter(ndimage.grey_closing(t.reshape(groesse, k, groesse, k).mean((1, 3)), 3), 0.7)
    voll = _haarrand(groesse, m, np.clip(a * 1.2, 0, 1))
    if hasattr(m, 'flecken'):                            # Flecken stehen in derselben Deckkraft: 0,6 = Fleck, 1 = Grundfarbe
        X, da = _lagebild(groesse)
        w = np.ones((groesse, groesse))
        w[da] = m.flecken(X[da])
        i = ndimage.distance_transform_edt(~da, return_distances=False, return_indices=True)
        voll = np.where(voll >= 0.5, 0.6 + 0.4 * w[tuple(i)], voll)
    Image.fromarray((voll[::-1] * 255 + 0.5).astype(np.uint8)).save(f'{AUS}/{name}-alpha.png')


def _haarrand(groesse, m, a):
    """Deckkraft nur auf den Haarblättern, sonst 1. Um die Blätter herum geht ihr eigener Rand weiter: Sonst blitzt an den
    durchsichtigen Kanten eine dünne Linie auf."""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    import leichtbau as lb
    im = Image.new('L', (groesse, groesse), 0)
    d = ImageDraw.Draw(im)
    for n in m.HAAR:
        if n in bpy.data.objects:
            for q in lb.uv(O(n)) * groesse:
                d.polygon([tuple(x) for x in q], fill=1, outline=1)
    haar = np.asarray(im) > 0
    ab, i = ndimage.distance_transform_edt(~haar, return_indices=True)
    _, da = _lagebild(groesse)
    andere = ndimage.distance_transform_edt(~(da & ~ndimage.binary_dilation(haar, iterations=2)))
    return np.where(ab < np.minimum(andere, groesse / 32), a[tuple(i)], 1.0)


def _nachmalen(name, groesse, m):
    from PIL import Image
    from scipy import ndimage
    F_, R_ = (np.asarray(Image.open(f'{AUS}/{name}-{k}.png').convert('RGB'))[::-1].astype(float) for k in ('farbe', 'orm'))
    alt = [F_.copy(), R_.copy()]
    neu_ = m.nachmalen(F_.copy(), R_.copy(), lambda n: _lagebild(groesse, n))
    da = np.any(neu_[0] != alt[0], axis=2) | np.any(neu_[1] != alt[1], axis=2)
    ab, i = ndimage.distance_transform_edt(~da, return_indices=True)          # Rand mit nach außen ziehen
    _, frei = _lagebild(groesse)
    for k, a, b in zip(('farbe', 'orm'), alt, neu_):
        q = np.where(((ab < 6) & ~frei)[:, :, None], b[tuple(i)], b)
        Image.fromarray(np.clip(q[::-1] + 0.5, 0, 255).astype(np.uint8)).save(f'{AUS}/{name}-{k}.png')


def _lagebild(n, nur=None):
    """Welcher Punkt des Körpers (cm) liegt auf welchem Bildpunkt? (Zeile 0 = unten)"""
    import leichtbau as lb
    X, da = np.zeros((n, n, 3)), np.zeros((n, n), bool)
    for o in bpy.context.scene.objects:
        if not o.name.endswith('_back') or (nur and o.name != nur):
            continue
        for q, p in zip(lb.uv(o) * n, szene.punkte(o)[szene.dreiecke(o)] / CM):
            lo, hi = np.floor(q.min(0) - 0.5).astype(int), np.ceil(q.max(0) + 0.5).astype(int)
            if lo.min() < 0 or hi.max() > n:
                continue
            u, v = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
            Y = np.stack([u + 0.5, v + 0.5], -1) - q[0]
            a, b = q[1] - q[0], q[2] - q[0]
            det = a[0] * b[1] - a[1] * b[0]
            if abs(det) < 1e-9:
                continue
            s, t = (Y[..., 0] * b[1] - Y[..., 1] * b[0]) / det, (a[0] * Y[..., 1] - a[1] * Y[..., 0]) / det
            m = (s > -0.02) & (t > -0.02) & (s + t < 1.02)
            X[v[m], u[m]] = p[0] + s[m][:, None] * (p[1] - p[0]) + t[m][:, None] * (p[2] - p[0])
            da[v[m], u[m]] = True
    return X, da


def bilder():
    szene.laden(AUS + '/leicht.blend')
    _backen(TIER, GROESSE, teil('leicht'))


def fern():
    leicht('fern')
    szene.laden(AUS + '/fern.blend')
    _backen(TIER + '-fern', 256, teil('leicht'), ueber=4, strahlen_ao=12)


def gewichte():
    for d in ('leicht', 'fern'):
        if os.path.exists(f'{AUS}/{d}.blend'):
            szene.laden(f'{AUS}/{d}.blend')
            teil('leicht').gewichte(O('skelett'), {o.name: o for o in _leichte()})
            szene.speichern(f'{AUS}/{d}.blend')
            sag('Gewichte', d)


# --- ausgeben ---
def _ausgeben(p, name, arm, m, akt=None, extra=()):
    """Teile verbinden, GLB schreiben, danach Maske für die Farbvarianten (COLOR_0) und durchsichtigen Rand eintragen."""
    if hasattr(m, 'vor_ausgabe'):
        m.vor_ausgabe()
    mat = ausgabe.material_mit_bildern(name, {k: f'{AUS}/{name}-{k}.png' for k in ('farbe', 'normal', 'orm')})
    ex = [(O(n), k) for n, k in extra if n in bpy.data.objects]
    obs = [o for o in _leichte() if o not in [x for x, _ in ex]]
    F_ = {o.name: (szene.punkte(o), np.asarray(m.maske(o.name, szene.punkte(o) / CM), float)) for o in obs + [x for x, _ in ex]}
    for o in list(bpy.context.scene.objects):
        if o not in obs and o is not arm and o not in [x for x, _ in ex]:
            bpy.data.objects.remove(o)
    for o in obs + [x for x, _ in ex]:
        material.zuweisen(o, mat)
        if o in [x for x, _ in ex]:
            o.name = o.data.name = o.name.replace('_leicht', '')
        o.data.uv_layers.active.name = 'UV'
        for a in [a.name for a in o.data.attributes if a.name in ('gespiegelt', 'farbe', 'faser', 'muster', 'hat_faser')]:
            o.data.attributes.remove(o.data.attributes[a])
    ausgabe.glb(p, obs, arm, akt, extra=ex)
    _nacharbeit(p, name, F_, m, [x for x, _ in ex])


def _nacharbeit(p, name, F_, m, ex):
    import io
    from PIL import Image
    from scipy.spatial import cKDTree
    j, b = ausgabe.lies_glb(p)
    st = [b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in j['bufferViews']]
    for me in j['meshes']:
        pr = me['primitives'][0]
        a = j['accessors'][pr['attributes']['POSITION']]
        P = np.frombuffer(st[a['bufferView']], np.float32, a['count'] * 3, a.get('byteOffset', 0)).reshape(-1, 3)
        P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
        best, aus = np.full(len(P), np.inf), np.zeros((len(P), 4))
        for Q, w in F_.values():
            d, i = cKDTree(Q).query(P)
            q = d < best - 1e-7
            best[q], aus[q] = d[q], w[i[q]]
        if best.max() > 1e-3 and not ex:
            print('Maske: größter Abstand', best.max())
        for n, f in getattr(m, 'NORMALEN', {}).items():  # Haarwände leuchten wie die Haut darunter, sonst steht eine dunkle Linie auf dem Rücken
            if n in F_:
                q = cKDTree(F_[n][0]).query(P)[0] < 1e-4
                a = j['accessors'][pr['attributes']['NORMAL']]
                N = np.frombuffer(st[a['bufferView']], np.float32, a['count'] * 3, a.get('byteOffset', 0)).reshape(-1, 3).copy()
                w = f(P[q] / CM)
                w = w / np.linalg.norm(w, axis=1)[:, None]
                N[q] = np.stack([w[:, 0], w[:, 2], -w[:, 1]], 1)
                roh, o = bytearray(st[a['bufferView']]), a.get('byteOffset', 0)
                roh[o:o + N.nbytes] = N.astype(np.float32).tobytes()
                st[a['bufferView']] = bytes(roh)
        aus[best > 1e-3] = (0, 0, 0, 1)                  # eigenes Teil am Knochen (Geweih): bleibt, wie gebacken
        st.append(np.round(np.clip(aus, 0, 1) * 255).astype(np.uint8).tobytes())
        j['bufferViews'].append(dict(buffer=0, target=34962))
        j['accessors'].append(dict(bufferView=len(st) - 1, componentType=5121, normalized=True, count=len(P), type='VEC4'))
        pr['attributes']['COLOR_0'] = len(j['accessors']) - 1
    for mt in j['materials']:                            # Blau-Kanal = Muster, kein Metall
        mt['pbrMetallicRoughness']['metallicFactor'] = 0.0
        if m.HAAR:
            mt['alphaMode'], mt['alphaCutoff'] = 'MASK', 0.5
    if m.HAAR:
        x = Image.open(f'{AUS}/{name}-farbe.png').convert('RGB')
        x.putalpha(Image.open(f'{AUS}/{name}-alpha.png'))
        q = io.BytesIO()
        x.save(q, 'WEBP', quality=88, method=6, exact=True, alpha_quality=80)
        st[next(i for i in j['images'] if i.get('name', '').endswith('farbe'))['bufferView']] = q.getvalue()
    ausgabe.schreibe_glb(p, j, st)


def _kurz(p):
    """Zahlenreihen in der JSON-Datei in eine Zeile (die Sattelbahnen wären sonst tausende Zeilen)."""
    import re
    s = open(p).read()
    for _ in range(2):
        s = re.sub(r'\[[^\[\]{}]*\]', lambda m: re.sub(r'\s+', ' ', m.group(0)).replace('[ ', '[').replace(' ]', ']'), s)
    s = re.sub(r'\],\s+\[', '], [', re.sub(r'\[\s+\[', '[[', re.sub(r'\]\s+\]', ']]', s)))
    open(p, 'w').write(s)


def _umformen(m, a):
    """Zweite Gestalt aus demselben Netz (Hirschkuh): Punkte vor der Ausgabe verschieben; Gewichte und Bilder bleiben."""
    if 'form' in a:
        for o in _leichte():
            szene.setze_punkte(o, m.form(o.name, szene.punkte(o) / CM, a['form']) * CM)


def bewegungen():
    m, g = teil('leicht'), teil('gang')
    for a in getattr(m, 'AUSGABEN', [dict(id=TIER, extra=())]):
        p = os.path.join(ZIEL, a['id'] + '.glb')
        if os.path.exists(AUS + '/fern.blend'):
            szene.laden(AUS + '/fern.blend')
            _umformen(m, a)
            for n in a.get('ohne', ()):
                if n in bpy.data.objects:
                    bpy.data.objects.remove(O(n))
            _ausgeben(p[:-4] + '-fern.glb', TIER + '-fern', O('skelett'), m, extra=())
        szene.laden(AUS + '/leicht.blend')
        _umformen(m, a)
        for n in a.get('ohne', ()):
            if n in bpy.data.objects:
                bpy.data.objects.remove(O(n))
        arm = O('skelett')
        rig = bw.Rig(arm)
        B = g.alle(rig, a['id'])
        akt = []
        for x in B:
            akt.append(x.backen())
            sag(x.name, f'{x.dauer:.2f} s, Becken gesenkt {getattr(x, "abgesenkt", 0) / CM:.1f} cm, Fuß verfehlt {getattr(x, "fehler", 0) / CM:.2f} cm')
        _ausgeben(p, TIER, arm, m, akt, a.get('extra', ()))
        ausgabe.meta(p[:-4] + '.json', a['id'], B, **{**m.ANGABEN, **a.get('angaben', {}), **(g.zusatz_angaben(rig, B) if hasattr(g, 'zusatz_angaben') else {})})
        _kurz(p[:-4] + '.json')
        sag('GLB', a['id'], os.path.getsize(p) // 1024, 'KB')
        pruefer.pruefe(p)
        if os.path.exists(p[:-4] + '-fern.glb'):
            pruefer.pruefe(p[:-4] + '-fern.glb')


if __name__ == '__main__':
    os.makedirs(AUS, exist_ok=True)
    os.makedirs(ZIEL, exist_ok=True)
    for q in SCHRITTE:
        dict(fein=fein, ansehen=ansehen, leicht=leicht, backen=bilder, fern=fern, gewichte=gewichte, bewegung=bewegungen)[q]()
    sag('fertig')
