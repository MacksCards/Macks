"""Das Schaf von Anfang bis Ende bauen.

  $BLENDER_PY tools/modelle/schaf/bauen.py <arbeitsordner> [fein] [leicht] [backen] [fern] [bewegung]

Ohne Schritte: alle. Jeder Schritt speichert seinen Stand im Arbeitsordner (.blend), der nächste baut darauf auf –
so muss nach einer Änderung an den Bewegungen nicht das ganze Vlies neu gerechnet werden.
  fein      Kopf, Beine, Vlies in voller Feinheit     → fein.blend
  leicht    leichte Fassung, Abwicklung, Skelett       → leicht.blend
  backen    Bilder (Farbe, Relief, Rauheit/Schatten)   → schaf-*.png
  fern      einfache Fassung für große Entfernung       → fern.blend, schaf-fern-*.png
  gewichte  nur die Gewichte neu (Form und Bilder bleiben; nicht im Gesamtlauf nötig)
  bewegung  sechs Bewegungen, GLB und Meta-Datei        → public/models/figuren/schaf.glb, schaf-fern.glb, schaf.json
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from koerper import *
import bpy
from lib import ausgabe, backen, bild, bewegung as bw, material, netz, pruefer, skelett

AUS = os.path.abspath(sys.argv[1])
SCHRITTE = sys.argv[2:] or ['fein', 'leicht', 'backen', 'fern', 'bewegung']
ZIEL = os.environ.get('SCHAF_ZIEL', ausgabe.ZIEL)
GROESSE = int(os.environ.get('SCHAF_BILD', '1024'))
NUR_FARBEN = os.environ.get('SCHAF_ROH') == '1'       # nur Farben, Schatten, Relief neu mischen: rohe Backbilder vom letzten Mal nehmen
T0 = time.time()


def sag(*a):
    print(f'[{time.time() - T0:.0f} s]', *a, flush=True)


O = lambda n: bpy.data.objects[n]  # noqa: E731


def fein():
    import haut, vlies, stoffe
    szene.leeren()
    haut.kopf()
    b = haut.beine()
    for k in b:
        for o in b[k]:
            haut.spiegeln(o, o.name.replace('_fein', '_fein_r'))
    sag('Kopf und Beine')
    m = stoffe.wolle()
    for o in vlies.bauen(0.55, float(os.environ.get('SCHAF_DICHTE', '1'))):
        material.zuweisen(o, m)
    material.zuweisen(vlies.zipfel(), m)
    material.zuweisen(vlies.schwanz(), m)
    sag('Vlies', len(szene.punkte(O('vlies_straehnen'))), 'Punkte')
    szene.speichern(AUS + '/fein.blend')


def leicht():
    import leicht as l
    szene.laden(AUS + '/fein.blend')
    l.bauen(O('vlies_grund'), O('vlies_straehnen'))
    sag('leichte Teile')
    arm = skelett.bauen(knochen_liste())
    l.gewichte(arm)
    sag('Gewichte', len(arm.data.bones), 'Knochen')
    szene.speichern(AUS + '/leicht.blend')


# Vorlagen zum Backen (in dieser Reihenfolge) und die Teile, aus denen das fertige Schaf besteht
BACK = ['vlies_back', 'kopf_back', 'bein_v_leicht', 'bein_h_leicht', 'schwanz_leicht', 'zipfel_back', 'auge_leicht']
ALLE = ['vlies_leicht', 'kopf_leicht', 'schwanz_leicht', 'bein_v_leicht', 'bein_h_leicht', 'bein_v_leicht_r', 'bein_h_leicht_r', 'zipfel_leicht', 'auge_leicht', 'auge_leicht_r']
WOLLE_TEILE = ('vlies_back', 'zipfel_back', 'schwanz_leicht')


def _da(namen):
    return [n for n in namen if n in bpy.data.objects]


def _fuer(n):
    """Welche feinen Teile gehören zu einer Vorlage, und wie weit außen beginnt die Suche?"""
    if n == 'vlies_back':
        return ['vlies_grund', 'vlies_straehnen'], 0.028
    if n == 'kopf_back':
        return ['kopf_fein', 'ohr_l', 'ohr_r'] + ([] if 'auge_leicht' in bpy.data.objects else ['auge_l', 'auge_r']), 0.0055
    if n == 'schwanz_leicht':
        return ['schwanz_fein'], 0.014
    if n == 'zipfel_back':
        return ['zipfel_fein'], 0.02
    if n == 'auge_leicht':
        return ['auge_l'], 0.005
    k = n[5]
    return [f'bein_{k}_fein', f'huf_{k}_fein'], 0.009


def _haut_an(an):
    for n in _da(ALLE):
        for m in O(n).modifiers:
            m.show_viewport = m.show_render = an


TREFFER = {}   # wo die Zipfel im Bild Wolle haben (daraus wird die Durchsichtigkeit)


def _backen_anpassen():
    """Zeit sparen: Metall gibt es am Schaf nicht, und Wolle ist überall gleich matt – diese Läufe entfallen.
    Beine und Augen bekommen ihre Schatten ohne das Vlies: Es bewegt sich über ihnen, sein Schatten wäre ein fester dunkler Streifen."""
    from scipy import ndimage
    jetzt = {}
    leuchten, lauf = backen._leuchten, backen._lauf

    def l(mats, was):
        jetzt['was'] = was
        jetzt['wolle'] = any(m.name.startswith('schaf_wolle') for m in mats)
        return leuchten(mats, was)

    def r(leicht, fein, bild_, art, *a):
        w = 0.0 if jetzt['was'] == 'metall' else 0.95 if jetzt['was'] == 'rau' and jetzt['wolle'] else None
        if art == 'EMIT' and w is not None:
            return np.full((bild_.size[1], bild_.size[0], 3), w, np.float32)
        n = leicht.name
        if art == 'AO' and n[:4] not in ('vlie', 'kopf', 'schw'):
            for q in _da(['vlies_grund', 'vlies_straehnen', 'schwanz_fein']):
                O(q).hide_render = True
        ab = f'{AUS}/roh/{TREFFER["name"]}-{n}-{art}-{jetzt["was"]}.npy'
        if NUR_FARBEN and os.path.exists(ab):
            e = np.load(ab).astype(np.float32)
        else:
            e = lauf(leicht, fein, bild_, art, *a)
            os.makedirs(AUS + '/roh', exist_ok=True)
            np.save(ab, e.astype(np.float16))
        if art == 'NORMAL':
            e = _relief_ruhig(e, n[:4] in ('vlie', 'zipf', 'schw'), bild_.size[0] / 2048)
        if art == 'EMIT' and jetzt['was'] == 'treffer' and n.startswith('zipfel'):
            TREFFER['zipfel'] = e[:, :, 0] > 0.5
        if art == 'AO':  # Schatten weich machen: feiner als etwa zwei Bildpunkte sähe er aus wie Nadelstiche
            m = (e.max(2) > 0).astype(np.float32)
            s_ = GLATT_AO.get(n[:4], 1.2) * bild_.size[0] / 2048
            g = ndimage.gaussian_filter(e[:, :, 0] * m, s_) / np.maximum(ndimage.gaussian_filter(m, s_), 1e-3)
            u = UNTEN_AO.get(n[:4], 0.45)
            g = 1 - (1 - np.maximum(g, u)) * WEICH_AO.get(n[:4], 1.0)
            e = np.repeat(g[:, :, None], 3, 2)
        return e
    backen._leuchten, backen._lauf = l, r


def _relief_ruhig(e, wolle, k):
    """Relief-Bild säubern. Treffer auf Rückseiten (Innenfalten) werden flach. Wolle: Büschel kräftig, einzelne Fasern nur
    angedeutet – Fasern sind kaum zwei Bildpunkte breit und würden sonst flimmern wie ein Streifenmuster."""
    from scipy import ndimage
    N = e * 2 - 1
    m = e.max(2) > 0
    schlecht = m & (N[:, :, 2] < 0.12)
    N[schlecht] = (0, 0, 1)
    if wolle:
        w = m.astype(np.float32)
        g = lambda s: np.stack([ndimage.gaussian_filter(N[:, :, i] * w, s * k) for i in range(3)], 2) / np.maximum(ndimage.gaussian_filter(w, s * k), 1e-3)[:, :, None]  # noqa: E731
        fein_, grob = g(0.9), g(4.5)
        N = fein_ * 0.42 + grob * [0.68, 0.68, 0.66]
        N[:, :, 2] = np.maximum(N[:, :, 2], 0.35)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-6)
    return np.where(m[:, :, None], N * 0.5 + 0.5, e)


GLATT_AO = dict(vlie=1.6, kopf=5.0, bein=3.0, zipf=2.0, schw=1.8)
UNTEN_AO = dict(vlie=0.30, kopf=0.62, bein=0.68, zipf=0.35, schw=0.30)
WEICH_AO = dict(vlie=0.80, zipf=0.70, schw=0.80)      # Wolle streut Licht: Ritzen nur leicht dunkler
_backen_anpassen()
backen.RAND_SAUBER = True


def _backen(name, groesse, **kw):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.render.threads_mode, s.render.threads = 'FIXED', szene.KERNE
    _haut_an(False)
    paare = []
    for n in _da(BACK):
        fe, kf = _fuer(n)
        paare.append((O(n), [O(q) for q in fe], kf * (1 if name == 'schaf' else 1.8)))
    for n in _da(ALLE):  # fertige Teile, die nicht selbst gebacken werden, dürfen keine Schatten werfen
        O(n).hide_render = n not in BACK
    umg = [o for o in s.objects if o.type == 'MESH' and '_fein_r' in o.name]
    TREFFER.clear()
    TREFFER['name'] = name
    b = backen.backen(paare, AUS, name, groesse=groesse, umgebung=umg, **{**dict(strahlen_ao=24, ao_weite=0.032, ao_in_farbe=0.52, hell=1.06, satt=1.05), **kw})
    _rohwolle(name, groesse)
    if 'zipfel' in TREFFER:
        _durchsichtig(name, groesse)
    sag('gebacken', name, b['belegt'])


def _flaeche(groesse, *namen):
    """Welche Bildpunkte gehören zu diesen Teilen (mit Rand)?"""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    im = Image.new('L', (groesse, groesse), 0)
    d = ImageDraw.Draw(im)
    for n in _da(namen):
        for q in _uv(O(n)).reshape(-1, 3, 2) * groesse:
            d.polygon([tuple(x) for x in q], fill=1, outline=1)
    return np.asarray(im) > 0, ndimage


WOLLE = (1.56, 1.50, 1.38)      # so viel heller wird die Wolle nach dem Backen (Rohwolle: warmes, helles Weiß)


def _rohwolle(name, groesse):
    """Wolle aufhellen: Schatten und Schmutz bleiben, aber der Grundton wird rahmweiß statt grau. Haut und Hufe bleiben."""
    from PIL import Image
    p = f'{AUS}/{name}-farbe.png'
    w, ndimage = _flaeche(groesse, *WOLLE_TEILE)
    h, _ = _flaeche(groesse, *[n for n in BACK if n not in WOLLE_TEILE])
    m = (ndimage.distance_transform_edt(~w) < ndimage.distance_transform_edt(~h))[::-1]
    B = np.asarray(Image.open(p).convert('RGB'), np.float32) / 255
    L = np.where(B <= 0.04045, B / 12.92, ((B + 0.055) / 1.055) ** 2.4)
    hell = 1 - (1 - np.clip(L, 0, 1)) ** np.array(WOLLE)                    # läuft weich gegen Weiß, nichts brennt aus
    L = np.where(m[:, :, None], hell, L)
    S = np.where(L <= 0.0031308, L * 12.92, 1.055 * np.clip(L, 0, 1) ** (1 / 2.4) - 0.055)
    Image.fromarray((np.clip(S, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p)
    print('Wolle im Bild, mittlere Farbe', (S[m].mean(0) * 255).round(), flush=True)


def _durchsichtig(name, groesse):
    """Durchsichtigkeit als eigenes Bild: überall voll, nur neben den Zipfeln leer. Wurzel der Zipfel etwas im Schatten."""
    from PIL import Image
    from scipy import ndimage
    t = TREFFER['zipfel'].astype(np.float32)
    k = t.shape[0] // groesse
    a = t.reshape(groesse, k, groesse, k).mean((1, 3))
    a = ndimage.gaussian_filter(ndimage.grey_closing(a, 4), 1.0)            # ganze Locken mit glattem Rand statt einzelner Fasern (sähe aus wie Papierfetzen)
    U = np.concatenate([_uv(O('zipfel_back')).reshape(-1, 3, 2)])
    im = Image.new('L', (groesse, groesse), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    for q in U * groesse:
        d.polygon([tuple(x) for x in q], fill=1, outline=1)
    feld = ndimage.binary_dilation(np.asarray(im) > 0, iterations=3)
    voll = np.where(feld, np.clip(a * 1.25, 0, 1), 1.0)
    Image.fromarray((voll[::-1] * 255 + 0.5).astype(np.uint8)).save(f'{AUS}/{name}-alpha.png')


def _uv(ob):
    return netz._uv(ob.data)


def bilder():
    szene.laden(AUS + '/leicht.blend')
    _backen('schaf', GROESSE)


def fern():
    """Dieselben Teile noch einmal mit sehr wenigen Dreiecken, dasselbe Skelett, eigene kleine Bilder. Gebacken wird achtmal
    größer und dann weich verkleinert, damit keine dunklen Sprenkel bleiben."""
    import leicht as l
    szene.laden(AUS + '/leicht.blend')
    szene.loeschen(*[O(n) for n in dict.fromkeys(_da(ALLE + BACK))])
    l.bauen(O('vlies_grund'), O('vlies_straehnen'), budget=(620, 80), bein=(5, dict(v=(0, 2, 4, 8, 10, 12, -1), h=(0, 2, 4, 8, 11, 12, -1))), ohr=(4, 6), auge=None, schw=(4, 4), stuecke=5, rand=8, zipfel=0)
    l.gewichte(O('skelett'))
    _backen('schaf-fern', 256, ueber=8, strahlen_ao=8, ao_in_farbe=0.6)
    _haut_an(True)
    for n in [o.name for o in bpy.context.scene.objects if o.type == 'MESH' and o.name not in ALLE]:
        bpy.data.objects.remove(O(n))
    szene.speichern(AUS + '/fern.blend')


def gewichte():
    """Nur die Gewichte beider leichten Fassungen neu rechnen (Form und Bilder bleiben)."""
    import leicht as l
    for d in ('leicht', 'fern'):
        if not os.path.exists(f'{AUS}/{d}.blend'):
            continue
        szene.laden(f'{AUS}/{d}.blend')
        l.gewichte(O('skelett'))
        szene.speichern(f'{AUS}/{d}.blend')
        sag('Gewichte', d)


def _bild_dict(name):
    return {k: f'{AUS}/{name}-{k}.png' for k in ('farbe', 'normal', 'orm')}


def _ausgeben(p, name, arm, akt=None):
    """Teile verbinden, GLB schreiben, Farbmaske (Vlies / Haut) für die Farbvarianten eintragen."""
    mat = ausgabe.material_mit_bildern(name, _bild_dict(name))
    obs = [O(n) for n in _da(ALLE)]
    vlies_punkte = np.concatenate([szene.punkte(O('vlies_leicht')), szene.punkte(O('schwanz_leicht'))])
    zip_ = _zipfel_daten(name) if 'zipfel_leicht' in bpy.data.objects else None
    for o in list(bpy.context.scene.objects):
        if o not in obs and o is not arm:
            bpy.data.objects.remove(o)
    for o in obs:
        material.zuweisen(o, mat)
        o.data.uv_layers.active.name = 'UV'                                # gleicher Name, sonst verlieren Teile beim Verbinden ihr Bild
    ausgabe.glb(p, obs, arm, akt)
    farbmaske(p, vlies_punkte, zip_)
    if zip_:
        _ausschnitt_bild(p, f'{AUS}/{name}-farbe.png', f'{AUS}/{name}-alpha.png')


def bewegungen():
    import bewegungen as be
    p = os.path.join(ZIEL, 'schaf.glb')
    if os.path.exists(AUS + '/fern.blend'):
        szene.laden(AUS + '/fern.blend')
        _ausgeben(p[:-4] + '-fern.glb', 'schaf-fern', O('skelett'))
    szene.laden(AUS + '/leicht.blend')
    arm = O('skelett')
    rig = bw.Rig(arm)
    B = be.alle(rig)
    akt = []
    for g in B:
        akt.append(g.backen())
        sag(g.name, f'{g.dauer:.2f} s, Becken gesenkt {getattr(g, "abgesenkt", 0) / CM:.2f} cm, Fuß verfehlt {getattr(g, "fehler", 0) / CM:.2f} cm')
    _ausgeben(p, 'schaf', arm, akt)
    ausgabe.meta(p[:-4] + '.json', 'schaf', B, hoehe=round(71 * CM, 3), grenze_dreiecke=4000, massstab=0.55, varianten=VARIANTEN)
    sag('GLB')
    pruefer.pruefe(p)
    if os.path.exists(p[:-4] + '-fern.glb'):
        pruefer.pruefe(p[:-4] + '-fern.glb')


# Farbvarianten ohne neue Bilder: zwei Farben, die mit dem Bild malgenommen werden (Vlies / Kopf und Beine).
# haeufig = Anteil in einer gemischten Herde. Im Spiel setzt sie schaffarben() aus tools/modelle/schaf/schaffarben.ts.
VARIANTEN = [
    dict(name='hell', vlies='#ffffff', haut='#f6ecdd', haeufig=0.55),
    dict(name='creme', vlies='#fff5e4', haut='#f3e2cb', haeufig=0.18),
    dict(name='dunkelkopf', vlies='#f7f3ea', haut='#51453d', haeufig=0.17),
    dict(name='grau', vlies='#8f9094', haut='#6a6766', haeufig=0.07),
    dict(name='braun', vlies='#a98c6e', haut='#7a6350', haeufig=0.03),
]


def _zipfel_daten(name):
    """Punkte, Normalen und Tönung der Zipfel: Jeder bekommt die Farbe der Stelle, an der er sitzt (am Bauch schmutziger)."""
    from PIL import Image
    from scipy import ndimage
    z = O('zipfel_leicht')

    def lies(n):
        a = np.empty(len(z.data.vertices) * 4, np.float32)
        z.data.attributes[n].data.foreach_get('color', a)
        return a.reshape(-1, 4)[:, :3]
    B = np.asarray(Image.open(f'{AUS}/{name}-farbe.png').convert('RGB'), np.float32)[::-1] / 255
    al = np.asarray(Image.open(f'{AUS}/{name}-alpha.png'), np.float32)[::-1] / 255
    g = B.shape[0]
    B = np.where(B <= 0.04045, B / 12.92, ((B + 0.055) / 1.055) ** 2.4)
    W = np.stack([ndimage.gaussian_filter(B[:, :, i], 9) for i in range(3)], 2)
    holen = lambda U: W[np.clip((U[:, 1] * g).astype(int), 0, g - 1), np.clip((U[:, 0] * g).astype(int), 0, g - 1)]  # noqa: E731
    # mittlere Farbe der Zipfelbilder (nur wo Wolle ist)
    U = _uv(O('zipfel_back'))
    a, b = (U.min(0) * g).astype(int), (U.max(0) * g).astype(int) + 1
    from PIL import ImageDraw
    im = Image.new('L', (g, g), 0)
    for q in U.reshape(-1, 3, 2) * g:
        ImageDraw.Draw(im).polygon([tuple(x) for x in q], fill=1)
    m = (np.asarray(im) > 0) & (al > 0.8)
    mittel = np.quantile(B[m], 0.60, axis=0)                               # die hellen Kämme bestimmen den Eindruck
    h = lies('huelle_uv')
    ton = holen(h)
    schw, _ = _flaeche(g, 'schwanz_leicht')
    ton[h[:, 2] > 1.5] = B[schw].mean(0)                                    # Schwanzspitzen wie der Schwanz
    t = np.clip(ton / mittel * 0.98, 0.2, 1.0) * [0.93, 0.89, 0.83]        # abstehende Wolle fängt mehr Himmelslicht: etwas wärmer und dunkler
    return szene.punkte(z), lies('hnormale'), t


def farbmaske(p, vlies_punkte, zip_=None):
    """Punktfarbe COLOR_0: Farbe = Tönung (nur die Zipfel sind getönt, sonst weiß); der vierte Wert ist die Maske für die
    Farbvarianten: 1,0 = Vlies, 0,6 = Kopf, Ohren, Beine. (0,6 liegt über der Ausschnitt-Grenze 0,5, deshalb bleibt auch
    ohne schaffarben.ts alles sichtbar.) Die Zipfel bekommen hier auch ihre Normalen."""
    from scipy.spatial import cKDTree
    j, b = ausgabe.lies_glb(p)
    st = [b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in j['bufferViews']]
    pr = j['meshes'][0]['primitives'][0]

    def feld(n):
        a = j['accessors'][pr['attributes'][n]]
        return a, np.frombuffer(st[a['bufferView']], np.float32, a['count'] * 3, a.get('byteOffset', 0)).reshape(-1, 3).copy()
    P = feld('POSITION')[1]
    P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
    f_ = np.full((len(P), 4), 255, np.uint8)
    wolle = cKDTree(vlies_punkte).query(P)[0] < 1e-5
    if zip_:
        d, i = cKDTree(zip_[0]).query(P)
        z = (d < 1e-5) & ~wolle
        a, N = feld('NORMAL')
        n = zip_[1][i[z]]
        N[z] = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1)
        if a.get('byteOffset', 0) or len(st[a['bufferView']]) != N.nbytes:
            raise RuntimeError('Normalen liegen nicht einzeln')
        st[a['bufferView']] = N.astype(np.float32).tobytes()
        f_[z, :3] = np.round(zip_[2][i[z]] * 255)
        wolle |= z
    f_[:, 3] = np.where(wolle, 255, 153)
    st.append(f_.tobytes())
    j['bufferViews'].append(dict(buffer=0, target=34962))
    j['accessors'].append(dict(bufferView=len(st) - 1, componentType=5121, normalized=True, count=len(P), type='VEC4'))
    pr['attributes']['COLOR_0'] = len(j['accessors']) - 1
    ausgabe.schreibe_glb(p, j, st)
    print(f'Farbmaske: {wolle.mean() * 100:.0f} % Vlies', flush=True)


def _ausschnitt_bild(p, farbe, alpha):
    """Farbbild mit Durchsichtigkeit speichern und das Material auf „ausschneiden“ stellen (kein Sortieren nötig)."""
    import io
    from PIL import Image
    j, b = ausgabe.lies_glb(p)
    st = [b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in j['bufferViews']]
    x = Image.open(farbe).convert('RGB')
    x.putalpha(Image.open(alpha))
    q = io.BytesIO()
    x.save(q, 'WEBP', quality=88, method=6, exact=True, alpha_quality=80)
    im = next(i for i in j['images'] if i.get('name', '').endswith('farbe'))
    st[im['bufferView']] = q.getvalue()
    m = j['materials'][0]
    m['alphaMode'], m['alphaCutoff'] = 'MASK', 0.5
    ausgabe.schreibe_glb(p, j, st)


if __name__ == '__main__':
    os.makedirs(AUS, exist_ok=True)
    os.makedirs(ZIEL, exist_ok=True)
    for q in SCHRITTE:
        dict(fein=fein, leicht=leicht, backen=bilder, fern=fern, gewichte=gewichte, bewegung=bewegungen)[q]()
    sag('fertig')
