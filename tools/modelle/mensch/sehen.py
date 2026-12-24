"""Kontrollbilder aus dem Zwischenlager: python sehen.py <bild.png> <lager,lager…> <ansicht> [strahlen]"""
from werk import *
from lib import bild, material

ANSICHTEN = dict(
    ganz=dict(kw=dict(groesse=(420, 620)), a=[0, 45, 90, 180]),
    ganz8=dict(kw=dict(groesse=(480, 700)), a=[0, 45, 90, 135, 180, 225, 270, 315]),
    vier=dict(kw=dict(groesse=(620, 900)), a=[20, 110, 200, 310]),
    kopf=dict(kw=dict(groesse=(620, 620), ziel=(0, -0.05, 0.92), abstand=0.75), a=[0, 40, 90, 200]),
    schildr=dict(kw=dict(groesse=(700, 620), ziel=(0.27, -0.13, 0.63), abstand=0.75), a=[180, 225, -90, -30]),
    gesicht=dict(kw=dict(groesse=(760, 760), ziel=(0, -0.06, 0.90), abstand=0.55), a=[0, 45]),
    oben=dict(kw=dict(groesse=(620, 620), ziel=(0, -0.02, 0.74), abstand=1.15), a=[0, 45, 135, 180]),
    mitte=dict(kw=dict(groesse=(620, 620), ziel=(0, -0.02, 0.50), abstand=1.15), a=[0, 45, 135, 180]),
    bein=dict(kw=dict(groesse=(620, 620), ziel=(0.02, -0.02, 0.16), abstand=1.1), a=[0, 45, 90, 180]),
    fuss=dict(kw=dict(groesse=(560, 480), ziel=(0.13, -0.04, 0.045), abstand=0.62, hoehe=25), a=[0, 60, 110, 200]),
    hand=dict(kw=dict(groesse=(520, 520), ziel=(0.30, -0.14, 0.58), abstand=0.55), a=[-60, 0, 60, 130]),
    handr=dict(kw=dict(groesse=(620, 520), ziel=(-0.29, -0.15, 0.59), abstand=0.55), a=[-120, -60, 0, 60]),
)


def zeige(pfad, art, obs, strahlen=16, **kw):
    A = ANSICHTEN[art]
    q = dict(A['kw'])
    q.update(kw)
    bild.bogen(pfad, A['a'], spalten=4, strahlen=strahlen, nur=obs, **q)
    melde('Bild', pfad)


if __name__ == '__main__':
    import sys
    szene.leeren()
    obs = []
    for n in sys.argv[2].split(','):
        n, _, nur = n.partition(':')
        for k, o in holen(n).items():
            if o.type == 'MESH' and (not nur or k in nur.split('+')):
                obs.append(o)
                for m in list(o.modifiers):
                    o.modifiers.remove(m)
    bild.buehne()
    for a in sys.argv[3].split(','):
        zeige(sys.argv[1].replace('.png', f'-{a}.png'), a, obs, int(sys.argv[4]) if len(sys.argv) > 4 else 16)
