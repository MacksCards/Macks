"""Baut die Alltagsleute: Karrenzieher, Jäger, Fischer. Gleicher Körper und gleiches Skelett wie der Holzfäller, eigenes Gesicht, eigene Kleidung.

Aufruf:  $BLENDER_PY alltag.py karrenzieher|jaeger|fischer [stufe …] [nur=teil+teil] [probe] [ziel=<ordner>]
Stufen:  koerper kopf kleider form posen fern backen backen_fern figur   (ohne Angabe: alle; „kleider:rock+strick“ baut nur diese)
Vorher müssen die Teile des Holzfällers und des Schwertkämpfers im Zwischenlager liegen (bauen.py bis=fein).
Es läuft immer nur ein Programm; Dauer etwa 20 Minuten je Figur auf einem Kern.
"""
import importlib
import os
import sys
import werk
from stoffe import *
import teile as T
import leicht
from lib import ausgabe, pruefer, bewegung as bw

LEUTE = ('karrenzieher', 'jaeger', 'fischer')
STUFEN = ['koerper', 'kleider', 'kopf', 'form', 'posen', 'fern', 'backen', 'backen_fern', 'figur']


def anmelden(wer):
    m = importlib.import_module(wer)
    T.KUERZEL[wer], T.EXTRA[wer], T.FERN[wer], T.SCHICHT[wer], T.TEILE[wer] = m.KZ, m.EXTRA, m.FERN, m.SCHICHT, m.TEILE()
    werk.KOERPER[0] = f'koerper_{m.KZ}'
    if hasattr(m, 'fern_nach'):
        T.__dict__.setdefault('FERN_NACH', {})[wer] = m.fern_nach
    return m


def backen(wer, m, art, groesse, ueber, nur=None):
    """Alle Teile nacheinander backen, dann zusammenlegen. Lose Teile (Waffe, Reh, Netz) werfen keinen festen Schatten."""
    echt = leicht.holen

    def holen_(n, ich=None):
        L = echt(n)
        if n.endswith('_leicht_nah') and art == 'nah':
            for k in list(L):
                if T.kurz(k) in m.LOSE and T.kurz(k) != ich:
                    szene.loeschen(L.pop(k))
        return L
    namen = ['figur', *T.EXTRA[wer]] if art == 'fern' else [t['name'] for t in T.TEILE[wer]]
    for n in namen:
        if nur and n not in nur:
            continue
        leicht.holen = lambda x, n=n: holen_(x, n)
        leicht.bild_teil(wer, art, n, groesse, ueber)
        if art == 'nah' and next(t for t in T.TEILE[wer] if t['name'] == n).get('oeffnen'):
            import alltag_naht
            alltag_naht.bild_ruhig(os.path.join(LAGER, f'{m.KZ}-nah-{n}'))
    leicht.holen = echt
    leicht.zusammenlegen(wer, art, groesse)


def posen(wer, m):
    """Über alle Bewegungen prüfen, dass kein unteres Kleidungsstück durch das obere sticht (m.POSEN), und es dort nach innen drücken."""
    import alltag_naht
    szene.leeren()
    L = holen(f'{m.KZ}_leicht_nah')
    arm = L['skelett']
    rig = bw.Rig(arm)
    schuh = next(o for n, o in L.items() if T.kurz(n) in ('schuhe', 'stiefel'))
    B = m.bewegungen(arm, {s: bw.sohle_messen(schuh, rig, s) for s in 'lr'})
    alltag_naht.posen_pruefen({n: o for n, o in L.items() if n != 'skelett'}, arm, B, m.POSEN, teile=m.meta().get('teile'))
    sichern(f'{m.KZ}_leicht_nah', arm, *[o for n, o in L.items() if n != 'skelett'])


def figur(wer, m, ziel):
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
        for n, o in L.items():
            k = T.kurz(n)
            if k.startswith(('schuhe', 'stiefel', 'figur')):
                leicht.zehen_klar(o, arm)
            material.zuweisen(o, mat)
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
                groesse_eintragen(b)
                melde(b.name, 'Becken gesenkt', round(getattr(b, 'abgesenkt', 0), 4), 'Fuß verfehlt', round(getattr(b, 'fehler', 0), 5), 'Hand verfehlt', round(getattr(b, 'handfehler', 0), 4), 'Handgelenk verdreht', round(getattr(b, 'verdreht', 0)))
            os.makedirs(ziel, exist_ok=True)
            ausgabe.meta(p[:-4] + '.json', wer, B, besitzerfarbe=False, massstab=0.5, **m.meta())
        haupt[0].name = wer
        ausgabe.glb(p, haupt, arm, akt if art == 'nah' else None, extra=extra)
        pruefer.pruefe(p)


def groesse_eintragen(b):
    """b.groesse = {knochen: Funktion(phase) → Größe (Zahl oder x, y, z)}: Teile an freien Knochen wachsen oder verschwinden (Wurfnetz, Bolzen)."""
    ob = b.rig.ob
    alle = {k for k in getattr(b, 'groesse', {})}
    if not alle:
        return
    ob.animation_data.action = b.aktion
    for k in alle:
        pb = ob.pose.bones[k]
        M = np.abs(np.array(pb.bone.matrix_local.to_3x3()))
        achse = M.argmax(0)                                                  # welche Figur-Achse zu welcher Knochen-Achse gehört
        if M.max(0).min() < 0.999:                                           # schräger Knochen: (quer, quer, längs) zählt entlang des Knochens
            achse = np.array([0, 2, 1])
        for j in range(b.bilder + 1):
            g = np.ones(3) * b.groesse[k](j / b.bilder)                    # Zahl oder (x, y, z) in Figur-Achsen
            pb.scale = tuple(g[achse])
            pb.keyframe_insert('scale', frame=j)
        pb.scale = (1, 1, 1)
    ob.animation_data.action = None


if __name__ == '__main__':
    worte = sys.argv[1:]
    wer = next(w for w in worte if w in LEUTE)
    opt = dict(w.split('=', 1) for w in worte if '=' in w)
    st = [w for w in worte if w.split(':')[0] in STUFEN] or STUFEN
    nur = opt['nur'].split('+') if 'nur' in opt else None
    ueber = 1 if 'probe' in worte else 2
    for s in st:
        s, _, welche = s.partition(':')
        if s == 'koerper':
            import alltag_kopf
            alltag_kopf.koerper(dict(karrenzieher='k', jaeger='j', fischer='f')[wer])
            continue
        m = anmelden(wer)
        if s == 'kopf':
            import alltag_kopf
            import alltag_kleider
            alltag_kopf.bauen(m.KZ, alltag_kleider.unterm_hut(m.KZ))
        elif s == 'kleider':
            for t in (welche.split('+') if welche else m.BAUEN):
                szene.leeren()
                melde('—', t)
                getattr(m, t)()
        elif s == 'form':
            leicht.bauen(wer)
        elif s == 'posen':
            posen(wer, m)
        elif s == 'fern':
            leicht.fernform(wer)
        elif s == 'backen':
            backen(wer, m, 'nah', 1024, ueber, nur)
        elif s == 'backen_fern':
            backen(wer, m, 'fern', 256, 2, nur)
        elif s == 'figur':
            figur(wer, m, opt.get('ziel') or ausgabe.ZIEL)
