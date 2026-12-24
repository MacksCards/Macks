"""Fertige Figur zusammensetzen: Bewegungen einbacken, GLB (nah und fern) und Meta-Datei schreiben, prüfen.
Aufruf: python figur.py arbeiter|soldat [Zielordner]"""
import os
import sys
from stoffe import *
from lib import skelett, ausgabe, pruefer, bewegung as bw
import bewegungen
import teile as T
from leicht import zehen_klar


def bauen(wer, ziel=None):
    ziel = ziel or ausgabe.ZIEL
    ausgabe.RELIEF_SAUBER = True
    nimm_koerper(wer)
    kz = T.KUERZEL[wer]
    akt = None
    for art in ('nah', 'fern'):
        szene.leeren()
        L = holen(f'{kz}_leicht_{art}')
        arm = L.pop('skelett')
        bi = {k: os.path.join(LAGER, f'{kz}-{art}-{k}.png') for k in ('farbe', 'normal', 'orm')}
        m = ausgabe.material_mit_bildern(f'{wer}-{art}', bi, doppelseitig=True)
        extra, haupt = [], []
        for o in L.values():
            if T.kurz(o.name).startswith(('schuhe', 'stiefel', 'figur')):
                zehen_klar(o, arm)
        for n, o in L.items():
            k = T.kurz(n)
            material.zuweisen(o, m)
            if wer == 'soldat':
                ausgabe.besitzermaske(o, T.besitzer(k, o))
            if k in ('axt', 'last'):
                o.name = o.data.name = k
                extra.append((o, 'werkzeug_r' if k == 'axt' else 'last'))
            else:
                haupt.append(o)
        if art == 'nah':
            rig = bw.Rig(arm)
            schuh = next(o for o in haupt if T.kurz(o['teil']) in ('schuhe', 'stiefel'))
            so = {s: bw.sohle_messen(schuh, rig, s) for s in 'lr'}
            B = getattr(bewegungen, wer)(arm, so)
            akt = [b.backen() for b in B]
            for b in B:
                melde(b.name, 'Becken gesenkt', round(getattr(b, 'abgesenkt', 0), 4), 'Fuß verfehlt', round(getattr(b, 'fehler', 0), 5), 'Hand verfehlt', round(getattr(b, 'handfehler', 0), 4), 'Handgelenk verdreht', round(getattr(b, 'verdreht', 0)))
        haupt[0].name = wer
        p = os.path.join(ziel, wer + ('' if art == 'nah' else '-fern') + '.glb')
        if art == 'nah':
            os.makedirs(ziel, exist_ok=True)
            mehr = dict(teile=getattr(bewegungen, 'teile_' + wer)()) if hasattr(bewegungen, 'teile_' + wer) else {}
            ausgabe.meta(p[:-4] + '.json', wer, B, besitzerfarbe=wer == 'soldat', massstab=0.5, **mehr)
        ausgabe.glb(p, haupt, arm, akt if art == 'nah' else None, extra=extra)
        pruefer.pruefe(p)


if __name__ == '__main__':
    bauen(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
