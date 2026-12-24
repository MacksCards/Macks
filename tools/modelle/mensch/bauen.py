"""Baut Holzfäller und Schwertkämpfer vollständig aus den Skripten.

Aufruf:  $BLENDER_PY bauen.py [arbeiter] [soldat] [ab=<stufe>] [bis=<stufe>] [ziel=<ordner>]
Stufen:  koerper → roh → kopf → fein → leicht → backen → figur   (ab=… überspringt, was schon im Zwischenlager liegt; bis=… hört früher auf)
Zwischenlager: Umgebungsvariable FIGUREN_LAGER (außerhalb des Projekts). Dauer: etwa 15 bis 30 Minuten je Figur.
"""
import os
import subprocess
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
STUFEN = ['koerper', 'roh', 'kopf', 'fein', 'leicht', 'backen', 'figur']
ROH = dict(arbeiter=['hose', 'hemd', 'krempel', 'hemd_form', 'kragen', 'weste', 'hemd_licht', 'guertel', 'tasche', 'struempfe', 'schuhe'],
           soldat=['hose', 'koller', 'koller_arme', 'schoesse', 'harnisch', 'harnisch_licht', 'kragen', 'guertel'])
FEIN = dict(arbeiter=['hose_fein', 'hemd_fein', 'aermel', 'weste_fein', 'struempfe_fein', 'hut', 'axt', 'last'],
            soldat=['hose_fein', 'koller_fein', 'schaerpe', 'helm', 'busch', 'stiefel', 'handschuhe', 'schwert', 'schild'])


def los(datei, *worte):
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(HIER, datei), *worte], capture_output=True, text=True, cwd=HIER)
    if r.returncode or 'Traceback' in r.stderr:
        print(r.stdout[-2000:], r.stderr[-3000:])
        raise SystemExit(f'Abbruch bei {datei} {" ".join(worte)}')
    print(f'{time.time() - t:6.0f} s  {datei} {" ".join(worte)}', flush=True)
    return r.stdout


if __name__ == '__main__':
    wer = [w for w in sys.argv[1:] if w in ROH] or list(ROH)
    opt = dict(w.split('=', 1) for w in sys.argv[1:] if '=' in w)
    ab, bis = STUFEN.index(opt.get('ab', 'koerper')), STUFEN.index(opt.get('bis', 'figur'))

    def dran(s):
        return ab <= STUFEN.index(s) <= bis
    if dran('koerper'):
        los('koerper.py')
    for w in wer:
        if dran('roh'):
            for t in ROH[w]:
                los(w + '.py', t)
        if dran('kopf'):
            los('kopf.py', w)
        if dran('fein'):
            for t in FEIN[w]:
                los(w + '.py', t)
        if dran('leicht'):
            los('leicht.py', w, 'form', 'fern')
        if dran('backen'):
            los('leicht.py', w, 'backen', 'backen_fern')
        if dran('figur'):
            aus = los('figur.py', w, *([opt['ziel']] if 'ziel' in opt else []))
            print('\n'.join(z for z in aus.splitlines() if z.startswith(('  ', w))))
