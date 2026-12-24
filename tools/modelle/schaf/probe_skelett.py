"""Bewegungen als Strichzeichnung prüfen (sehr schnell, ohne Netz). Aufruf: python probe_skelett.py <Zielordner> [bewegung …]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from koerper import *
import bewegungen as be
from lib import skelett, bewegung as bw
from PIL import Image, ImageDraw
aus, nur = sys.argv[1], sys.argv[2:]
szene.leeren()
arm = skelett.bauen(knochen_liste())
rig = bw.Rig(arm)
print(len(rig.namen), 'Knochen')
schwanzende = {b.name: np.array(b.tail_local) for b in arm.data.bones}
kinder = {n: [m for m in rig.namen if rig.eltern[rig.nr[m]] == rig.nr[n]] for n in rig.namen}
kontur = {'huefte': [(y, z) for y, z in ((38, 61), (24, 69), (8, 68))], 'ruecken': [(8, 68), (-8, 68)], 'brust': [(-8, 68), (-20, 68)]}
unten = {'huefte': [(30, 36), (10, 28)], 'ruecken': [(10, 28), (-8, 29)], 'brust': [(-8, 29), (-28, 33), (-36, 45)]}
for name in nur or ['stehen', 'gehen', 'grasen', 'hinlegen', 'ruhen', 'aufstehen']:
    g = getattr(be, name)(rig)
    B = g.rechne()
    n = 10 if name != 'grasen' else 16
    w, h = 330, 300
    im = Image.new('RGB', (w * (n // 2), h * 2 * 2), '#dfe6ec')
    d = ImageDraw.Draw(im)
    maul = []
    for j, (R, t) in enumerate(B):
        D, H = rig.rechne(R, t)
        maul.append(rig.punkt(D, H, 'kopf', kopf_zu_welt((0, 25.2, -6)) * CM)[2] / CM)
    for i in range(n):
        ph = i / n if g.schleife else i / (n - 1)
        R, t = B[int(round(ph * (len(B) - 1)))]
        D, H = rig.rechne(R, t)
        for sicht in range(2):
            ox, oy = (i % (n // 2)) * w, (i // (n // 2)) * 2 * h + sicht * h
            def P(k, p):
                q = rig.punkt(D, H, k, p) / CM
                return (ox + w * 0.60 + (q[1] if sicht == 0 else q[0] * 1.0 + 0) * 2.7, oy + h - 25 - q[2] * 2.7)
            d.line([(ox, oy + h - 25), (ox + w, oy + h - 25)], fill='#7a9a5a')
            for k in rig.namen:
                if k == 'wurzel' or k.startswith('flanke'):
                    continue
                f_ = '#b03030' if k.endswith('l') and '_' in k else '#3050b0' if k.endswith('r') and '_' in k else '#222222'
                d.line([P(k, rig.kopf[rig.nr[k]]), P(k, schwanzende[k])], fill=f_, width=3)
            if sicht == 0:
                for tab in (kontur, unten):
                    for k, l in tab.items():
                        d.line([P(k, np.array([0, y, z]) * CM) for y, z in l], fill='#a08050', width=2)
                q = [P('kopf', kopf_zu_welt(p) * CM) for p in ((0, 1, 3), (0, 25, -3), (0, 23, -8), (0, 6, -10), (0, 1, 3))]
                d.line(q, fill='#806040', width=2)
            else:
                for k in ('vl', 'vr', 'hl', 'hr'):
                    pass
            d.text((ox + 5, oy + 5), f'{name} {ph:.2f}', fill='black')
    im.save(f'{aus}/strich-{name}.png')
    print(name, f'gesenkt {getattr(g, "abgesenkt", 0) / CM:.2f} cm, Fuß verfehlt {getattr(g, "fehler", 0) / CM:.2f} cm, Maulhöhe {min(maul):.1f}–{max(maul):.1f} cm', flush=True)
    if name == 'grasen':
        print('  Maulhöhe je halbe Sekunde', [round(maul[int(s * 15)], 1) for s in range(int(g.dauer * 2))])
