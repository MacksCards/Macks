"""Gemeinschaftsbauten: Feuerwehr und Arzt (2 × 2), Richtplatz mit Galgen und Denkmal (1 × 1).

Gleiche Regeln wie modelle.py (Vorderseite −y, Boden z = 0, ein Feld = 1).
"""
import json
from pathlib import Path
import numpy as np
from .baukasten import ton, einheit, metallton, Werk
from .modelle import MODELLE, FELDER, KALK, OCKER, LEINEN, ring, boden, krug
from .werkstaetten import (mauer, fachwerkstock, fachwerkgiebel, ausleger, tisch, flasche, hecke, busch_kugel, SCHIEFER, BLEI, STAHL, KUPFER, GOLD, MESSING, GUSS)
from .plantagen import gelaender, treppe, ladewagen, blatt

V3 = np.array
OCHSEN = V3([0.62, 0.23, 0.16])        # gedecktes Ochsenblutrot für Holz
LEDER = ton('#7a5230')
SCHIEFER_HELL = np.minimum(np.asarray(SCHIEFER) * 1.45, 1)      # im Spiel wirkt der dunkle Schiefer sonst fast schwarz


# ---------------------------------------------------------------------------------------------------- Feuerwehr
def eimer(b, x, y, z, r=.040, h=.075, voll=True, neig=0.0, winkel=0.0, farbe=LEDER):
    """Lederner Löscheimer mit Naht, Messingrand und Henkel."""
    with b.an(x, y, z, winkel, neig=neig):
        b.dreh((0, 0, 0), [(.001, 0), (r * .74, 0), (r * .80, h * .1), (r, h), (r * .90, h * .985), (r * .84, h * .8)], 'glatt', 11, V3([.6, .8, 1.05, 1.15, .7, .45])[:, None, None] * farbe, v=(.05, .95))
        b.dreh((0, 0, h * .86), [(r * .985, 0), (r * 1.03, h * .06), (r * 1.0, h * .13)], 'glatt', 11, MESSING * .85, v=(.1, .9))
        if voll:
            b.scheibe((0, 0, h * .82), r * .86, .9, 'wasser', 11)
        w = np.linspace(0, np.pi, 7)
        b.rohr(np.c_[np.cos(w) * r, np.zeros(7), h * .95 + np.sin(w) * r * .95], .0035, 'glatt', 4, 6, LEDER * .6, v=(.2, .8), deckel=False)


def schlauchrolle(b, x, y, z, r=.075, winkel=0.0, liegt=True, lagen=4, farbe=ton('#8c6238')):
    """Aufgerollter Lederschlauch mit Messingspritze."""
    with b.an(x, y, z, winkel, kipp=0 if liegt else 90):
        for i in range(lagen):
            w = np.linspace(0, 2 * np.pi, 15)
            rr = r * (1 - .20 * i)
            b.rohr(np.c_[np.cos(w) * rr, np.sin(w) * rr, np.full(15, .012 + .010 * (i % 2))], .0125, 'glatt', 6, 14, farbe * b.r.uniform(.85, 1.1), v=(.1, .9), deckel=False)
        b.rohr([(r, 0, .014), (r * 1.2, -r * .7, .014), (r * 1.25, -r * 1.4, .016)], .011, 'glatt', 6, 3, farbe, v=(.1, .9), deckel=False)
        b.rohr([(r * 1.25, -r * 1.4, .016), (r * 1.25, -r * 2.3, .018)], (.013, .006), 'glatt', 8, 1, MESSING, v=(.2, .8))


def handspritze(b, x, y, winkel, m=1.0):
    """Feuerspritze auf vier Rädern: hölzerner Wasserkasten, kupferner Windkessel, lange Pumphebel, Schlauchtrommel."""
    with b.an(x, y, 0, winkel, mass=m):
        L, B = .46, .20
        for yy, rr in ((-.15, .085), (.16, .105)):
            b.balken((-B / 2 - .05, yy, rr), (B / 2 + .05, yy, rr), .020, farbe=.8)
            for s in (-1, 1):
                b.rad(s * (B / 2 + .040), yy, rr, rr, 'x', dick=.020, farbe=(1.0, .62, .48))
        for s in (-1, 1):
            b.balken((s * .075, -L / 2 - .02, .125), (s * .075, L / 2 + .02, .125), .026, .032, 1.0)
        # Wasserkasten: gestrichene Bretter, Messingbänder, Wasser
        z0, z1 = .145, .255
        for (p, q) in ring(b, -B / 2, B / 2, -L / 2, L / 2):
            with b.seite(p, q) as l:
                b.wand(0, l, z0, z1, 'bretter', OCHSEN * 1.5, raster=.3)
                for zz in (z0 + .010, z1 - .010):
                    b.balken((0, -.003, zz), (l, -.003, zz), .008, .012, MESSING, streifen='glatt', enden=False)
        b.viereck((-B / 2, -L / 2, z0), (B / 2, -L / 2, z0), (B / 2, L / 2, z0), (-B / 2, L / 2, z0), 'balken', (0, .2), (0, 1), .4)
        b.viereck((-B / 2, -L / 2, z1 - .018), (B / 2, -L / 2, z1 - .018), (B / 2, L / 2, z1 - .018), (-B / 2, L / 2, z1 - .018), 'wasser', (0, .4), (0, 1), .85)
        b.brettle((-B / 2, .0, z1 + .004), (B / 2, .0, z1 + .004), .22, .014, farbe=1.0)
        # Windkessel und Zylinder
        b.blank((0, .0, z1 + .010), [(.052, 0), (.055, .012), (.044, .020), (.050, .035), (.052, .085), (.045, .118), (.028, .140), (.008, .150), (.010, .160), (.001, .168)], KUPFER, 14)
        b.dreh((0, 0, z1 + .055), [(.0515, 0), (.0535, .006), (.0515, .012)], 'glatt', 14, MESSING, v=(.1, .9))
        for s in (-1, 1):
            b.blank((0, s * .080, z1 + .010), [(.026, 0), (.024, .006), (.024, .060), (.027, .065), (.001, .066)], MESSING, 10)
            b.rohr([(0, s * .080, z1 + .06), (0, s * .080, z1 + .13)], .006, 'glatt', 5, 1, STAHL, v=(.2, .8))
        # Hebel mit Griffstangen
        k = .20 / .52
        for s in (-1, 1):
            b.balken((s * .066, 0, z1 + .010), (s * .066, 0, z1 + .175), .016, farbe=1.0)
            b.balken((s * .066, -.34, z1 + .165 - .34 * k * .5), (s * .066, .34, z1 + .165 + .34 * k * .5), .016, .026, (1.0, .72, .50), streifen='bretter')
        for s in (-1, 1):
            b.stamm((-.15, s * .335, z1 + .165 + s * .335 * k * .5), (.15, s * .335, z1 + .165 + s * .335 * k * .5), .012, 1.0, 7, 'bretter')
        # Schlauchtrommel hinten, Laterne, Deichsel
        with b.an(0, L / 2 - .045, z1 + .055, 90, kipp=90):
            for zz in (-.075, .075):
                b.dreh((0, 0, zz - .005), [(.001, 0), (.058, 0), (.058, .010), (.001, .010)], 'bretter', 14, OCHSEN * 1.6, v=(.05, .3))
            for i in range(6):
                b.dreh((0, 0, -.066 + i * .022), [(.036, 0), (.048, .006), (.048, .016), (.036, .022)], 'glatt', 12, ton('#8c6238') * b.r.uniform(.85, 1.1), v=(.1, .9))
        b.balken((0, -L / 2, .10), (0, -L / 2 - .30, .035), .022, farbe=1.0, streifen='bretter'); b.balken((-.075, -L / 2 - .28, .04), (.075, -L / 2 - .28, .04), .016, farbe=1.0, streifen='bretter')


def laterne(b, x, y, z, h=.075, glut=True):
    """Laterne mit Eisenrahmen und warm leuchtendem Glas."""
    b.quader(x - .021, y - .021, z, .042, .042, .008, 'eisen', 1.1)
    from .werkstaetten import GLUT
    b.quader(x - .016, y - .016, z + .008, .032, .032, h - .030, 'glatt', V3([1.0, .72, .34]) + (4 if glut else 0) if glut else (.9, .8, .5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.balken((x + sx * .018, y + sy * .018, z), (x + sx * .018, y + sy * .018, z + h - .018), .005, farbe=.8, streifen='eisen', enden=False)
    b.dreh((x, y, z + h - .022), [(.030, 0), (.012, .016), (.006, .022), (.001, .024)], 'eisen', 6, 1.0, v=(.2, .7))


def feuerwehr():
    b = Werk(251)
    boden(b, -.96, .96, -.96, .30, 'pflaster', (1.0, .95, .88), saat=71, n=(12, 10))
    # ---- Spritzenhaus: Backstein, großes Bogentor zur Straße, Fachwerkgiebel, Schieferdach ----
    x0, x1, y0, y1 = -.80, .40, .06, .88
    H = (x0, x1, y0, y1)
    l = x1 - x0
    zt, zf = .74, 1.40
    tx, tb, tk = .60, .52, .36         # Tor: Mitte, Breite, Kämpferhöhe
    mauer(b, H, -.45, .06, None, 'bruchstein', 1.0, ecken=False, seiten=(1, 2, 3))
    f = lambda x, z=.27, w=.16, h=.24, **k: dict(art='bogen', x=x, b=w, z=z, h=h, bild=1, stich=.05, **k)  # noqa: E731
    zie = (1.0, .92, .86)
    mauer(b, H, .0, zt, {1: [f(.22), f(.60)], 2: [f(.28), f(.92), dict(art='tuer', x=.60, b=.25, z=.05, h=.42)], 3: [f(.22), f(.60)]}, 'backstein', zie, ecken=(1, 2, 3, 0), seiten=(1, 2, 3))
    with b.seite((x0, y0), (x1, y0)):
        b.bogenwand(0, l, -.45, zt, [(tx, tb, .0, tk)], 'backstein', zie, tief=.07, laibung='quader', steine=.062)
        for s in (-1, 1):
            for i in range(5):
                w = .062 if i % 2 else .042
                xx = tx + s * tb / 2 + (0 if s > 0 else -w)
                b.quader(xx, -.010, tk * i / 5, w, .03, tk / 5 - .003, 'quader', b.r.uniform(.92, 1.06), fase=.005)
        b.quader(tx - .040, -.022, tk + tb / 2 - .006, .080, .035, .085, 'quader', 1.08, fase=.006)
        # Halle dahinter: dunkel, mit Balken, Schläuchen und zweiter Spritze im Schatten
        d = .46
        for P, u in ((((tx - .30, d, 0), (tx + .30, d, 0), (tx + .30, d, .70), (tx - .30, d, .70)), .34), (((tx - .30, .06, 0), (tx - .30, d, 0), (tx - .30, d, .70), (tx - .30, .06, .70)), .30), (((tx + .30, d, 0), (tx + .30, .06, 0), (tx + .30, .06, .70), (tx + .30, d, .70)), .30)):
            b.viereck(*P, 'backstein', (0, .5), (0, .98), u)
        b.viereck((tx - .30, d, .66), (tx + .30, d, .66), (tx + .30, .05, .66), (tx - .30, .05, .66), 'balken', (0, .6), (0, .9), .2)
        b.viereck((tx - .30, .0, .004), (tx + .30, .0, .004), (tx + .30, d, .004), (tx - .30, d, .004), 'pflaster', (0, .6), (0, .8), .55)
        for i in range(4):
            xx = tx - .20 + i * .13
            b.brettle((xx, d - .012, .40), (xx + .09, d - .012, .40), .02, .012, farbe=.8)
            schlauchrolle(b, xx + .045, d - .02, .33, .045, liegt=False, lagen=2)
        b.leiter((tx + .22, d - .16, .0), (tx + .26, d - .02, .60), .10, 6)
        # Torflügel, weit offen
        for s in (-1, 1):
            with b.an(tx + s * tb / 2, -.012, 0, (-112 if s < 0 else -68)):
                r = tb / 2
                n = 5
                for i in range(n):
                    xa, xb = r * i / n, r * (i + 1) / n
                    hoch = lambda t: tk + np.sqrt(max(0, r * r - (r - t) ** 2)) - .012  # noqa: E731,B023
                    c = OCHSEN * b.r.uniform(1.25, 1.65)
                    for yq, ny in ((-.011, -1), (.011, 1)):
                        P = [(xa + .002, yq, .015), (xb - .002, yq, .015), (xb - .002, yq, hoch(xb)), (xa + .002, yq, hoch(xa + .004))]
                        if ny > 0:
                            P = [P[1], P[0], P[3], P[2]]
                        b.viereck(*P, 'bretter', (.013 + i * .4, .4 + i * .4), (.06, .20), c)
                b.viereck((r, -.011, .015), (r, .011, .015), (r, .011, tk + r - .012), (r, -.011, tk + r - .012), 'bretter', (0, .5), (.1, .2), OCHSEN)
                for yq in (-.016, .016):
                    for zz in (.09, .34):
                        b.balken((.004, yq, zz), (r - .03, yq, zz), .008, .022, 1.0, streifen='eisen')
                    b.balken((.02, yq, .11), (r - .02, yq, .32), .008, .026, OCHSEN * 1.2, streifen='bretter')
        # Fachwerkgiebel mit Schild: gekreuzte Äxte über Eimer
    for (p, q) in ring(b, *H):
        with b.seite(p, q) as ll:
            b.quader(-.016, -.020, zt - .030, ll + .032, .03, .040, 'quader', .98, fase=.006)
    for i in (0, 2):
        fachwerkgiebel(b, H, i, zt + .01, zf - .02, 'putz', KALK, muster='bund', fenster=(.16, .19) if i == 2 else None)
    b.satteldach(*H, zt + .035, zf, 'schindel', 'y', .085, .10, SCHIEFER_HELL, durch=.008, breite=.066, reihe=.080, moos=.10)
    with b.an((x0 + x1) / 2, y0 - .030, zt + .245):
        w = np.linspace(0, 2 * np.pi, 21)[:-1]
        b.umriss(np.c_[np.cos(w) * .135, np.sin(w) * .135], .022, 'bretter', (.95, .82, .55))
        b.rohr(np.c_[np.cos(np.r_[w, 0]) * .135, np.full(21, -.012), np.sin(np.r_[w, 0]) * .135], .010, 'glatt', 5, 20, MESSING, v=(.2, .8), deckel=False)
        for s in (-1, 1):
            with b.an(0, -.020 - .006 * (s > 0), -.005, 0, neig=s * 38):
                b.balken((0, 0, -.115), (0, 0, .105), .013, farbe=.75, streifen='balken')
                b.umriss([(.004, .045), (.052, .030), (.060, .070), (.052, .105), (.004, .090)] if s > 0 else [(-.004, .090), (-.052, .105), (-.060, .070), (-.052, .030), (-.004, .045)], .010, 'glatt', STAHL)
                b.umriss([(-.004, .085), (-.034, .070), (-.004, .058)] if s > 0 else [(.004, .058), (.034, .070), (.004, .085)], .009, 'glatt', STAHL * .8)
        b.dreh((0, -.030, -.115), [(.001, 0), (.026, 0), (.036, .055), (.030, .055)], 'glatt', 10, LEDER * 1.1, v=(.1, .9))
    # Glöckchen am Ausleger, Laternen am Tor
    for s in (-1, 1):
        xx = x0 + tx + s * .42
        ausleger(b, xx, y0 - .003, .50, 0, .085); laterne(b, xx, y0 - .085, .405)
    # ---- Schlauchturm: Naturstein, offene Glockenstube, Schieferhelm, Schläuche zum Trocknen ----
    T = (.50, .90, .36, .76)
    tl = T[1] - T[0]
    zg, zh = 1.10, 1.44
    b.quader(T[0] - .025, T[2] - .025, -.45, tl + .05, tl + .05, .53, 'bruchstein', .95)
    sch = lambda x, z: dict(art='fenster', x=x, b=.065, z=z, h=.16, bild=1, sturz=False)  # noqa: E731
    mauer(b, T, .08, zg, {0: [dict(art='bogentuer', x=tl / 2, b=.20, z=.08, h=.38, bild=0, stufe=False), sch(tl / 2, .82)], 1: [sch(tl / 2, .42), sch(tl / 2, .82)], 2: [sch(tl / 2, .60)], 3: [sch(tl / 2, .90)]}, 'bruchstein', (1.0, .96, .90))
    b.quader(T[0] - .03, T[2] - .03, zg - .005, tl + .06, tl + .06, .035, 'quader', 1.0, fase=.007)
    b.viereck((T[0], T[2], zg + .031), (T[1], T[2], zg + .031), (T[1], T[3], zg + .031), (T[0], T[3], zg + .031), 'bretter', (0, .4), (0, 1), .8)
    for x in (T[0] + .03, T[1] - .03):
        for y in (T[2] + .03, T[3] - .03):
            b.balken((x, y, zg + .03), (x, y, zh), .046, farbe=1.0)
    for (p, q) in ring(b, T[0] + .02, T[1] - .02, T[2] + .02, T[3] - .02):
        gelaender(b, p, q, zg + .03, .085, .055)
        with b.seite(p, q) as ll:
            b.balken((0, 0, zh - .015), (ll, 0, zh - .015), .05, .045, 1.0)
            for s, a in ((1, .03), (-1, ll - .03)):
                b.balken((a, 0, zh - .13), (a + s * .09, 0, zh - .03), .022, farbe=1.0)
    cx, cy = (T[0] + T[1]) / 2, (T[2] + T[3]) / 2
    b.kegeldach(cx, cy, tl / 2 * 1.414 + .055, zh + .005, 1.86, 4, 'schindel', SCHIEFER_HELL, .060, .070, 45)
    for sx in (-1, 1):       # Bleistreifen auf den Graten
        for sy in (-1, 1):
            e = (tl / 2 + .040)
            b.rohr([(cx + sx * e, cy + sy * e, zh + .012), (cx, cy, 1.862)], (.011, .008), 'glatt', 6, 3, BLEI, v=(.2, .8), deckel=False)
    b.blank((cx, cy, 1.835), [(.030, 0), (.012, .03), (.020, .045), (.012, .060), (.003, .070)], KUPFER * .8, 8)
    b.wimpelmast(cx, cy, 1.88, 2.02, .006)
    b.balken((cx - .16, cy, zh - .04), (cx + .16, cy, zh - .04), .036, farbe=1.0)
    b.blank((cx, cy, zg + .105), [(.001, .0), (.070, 0), (.064, .012), (.050, .045), (.042, .085), (.030, .108), (.010, .118), (.010, .135)], ton('#b07a3a'), 14)
    b.kugel((cx, cy, zg + .105), .014, 'eisen', .8, 6, 4)
    b.seil((cx, cy - .02, zg + .12), (cx - .02, T[2] - .035, .60), .005, teile=2)
    # Schläuche hängen vom Turm
    ry, rx = T[2] - .045, T[1] + .045
    for i, (x, y, dx, dy) in enumerate(((T[0] + .055, ry, 0, 1), (T[1] - .055, ry, 0, 1), (rx, .47, -1, 0), (rx, .655, -1, 0))):
        zu, k = (.52, .44, .24, .34)[i], .010 * (1 if i % 2 else -1)
        w = V3([dx, dy, 0]) * 1.0
        p = V3([x, y, 0])
        b.rohr([p + w * .09 + [0, 0, zg + .125], p + w * .030 + [0, 0, zg + .135], p + [0, 0, zg + .06], p + [k * dy, k * dx, .82], p + [-k * dy, -k * dx, zu], p + w * .012 + [0, 0, zu - .08]], .0150, 'glatt', 7, 9, ton('#94683c') * (.85 + .13 * (i % 2)), v=(.1, .9), deckel=False)
        b.rohr([p + w * .012 + [0, 0, zu - .08], p + w * .014 + [0, 0, zu - .15]], (.018, .008), 'glatt', 8, 1, MESSING, v=(.2, .8))
    # ---- Hof: Spritze, Eimerreihe, Feuerhaken, Leitern, Wasserbottich, Pumpe ----
    handspritze(b, -.24, -.38, 38, 1.12)
    # Gestell mit Eimern
    b.balken((.52, -.02, 0), (.52, -.02, .34), .034, farbe=1.0); b.balken((.90, -.02, 0), (.90, -.02, .34), .034, farbe=1.0)
    for zz in (.17, .33):
        b.balken((.50, -.02, zz), (.92, -.02, zz), .026, farbe=1.0, streifen='bretter')
        for i in range(4):
            eimer(b, .565 + i * .096, -.055, zz - .115, .038, .072, False, winkel=b.r.uniform(-15, 15))
    for i in range(5):
        eimer(b, .42 + .092 * i, -.875 + .012 * (i % 2), 0, .040, .076, True, winkel=b.r.uniform(0, 180))
    eimer(b, .42, -.66, .038, .040, .076, False, 90, 40)
    # Wasserbottich mit Schöpfer
    b.dreh((.70, -.46, 0), [(.155, 0), (.170, .07), (.165, .19), (.150, .19), (.148, .15)], 'bretter', 18, 1.0, v=(.05, .95))
    for zz, rr in ((.035, .167), (.135, .172)):
        b.dreh((.70, -.46, zz), [(rr, 0), (rr + .004, .010), (rr, .020)], 'eisen', 18, 1.0, v=(.2, .6))
    b.scheibe((.70, -.46, .155), .150, .95, 'wasser', 18)
    # Pumpe
    with b.an(.455, -.16, 0, -8):
        b.quader(-.045, -.045, 0, .09, .09, .34, 'bretter', 1.0, fase=.006); b.quader(-.055, -.055, .34, .11, .11, .02, 'balken', 1.0)
        b.rohr([(0, -.04, .25), (0, -.115, .245), (0, -.13, .21)], .014, 'eisen', 7, 3, 1.0, v=(.2, .8)); b.balken((.045, 0, .30), (.13, .02, .14), .014, farbe=1.0, streifen='eisen'); b.balken((0, 0, .305), (.05, 0, .305), .018, farbe=1.0, streifen='eisen')
        b.kiste(0, -.135, 0, .12, .10, .09, offen=True); b.viereck((-.05, -.175, .07), (.05, -.175, .07), (.05, -.095, .07), (-.05, -.095, .07), 'wasser', (0, .1), (0, .4), .9)
    # Leitern und Feuerhaken an der linken Hauswand
    for i in range(3):
        z = .20 + i * .11
        b.leiter((x0 - .035 - .018 * i, y0 + .02, z), (x0 - .035 - .018 * i, y1 - .02, z), .075, 9, quer=(0, 0, 1))
    for y in (y0 + .12, y1 - .12):
        for i in range(3):
            b.balken((x0, y, .155 + i * .11), (x0 - .085, y, .155 + i * .11), .014, farbe=1.0, streifen='eisen')
    for i in range(3):
        xx = -.70 + i * .050
        b.rohr([(xx, y0 - .11 - .012 * i, .0), (xx - .03, y0 - .012, .80 - .04 * i)], .0085, 'bretter', 6, 1, 1.0, v=(.05, .2))
        t = V3([xx - .03, y0 - .012, .80 - .04 * i])
        b.rohr([t - [0, 0, .02], t + [0, 0, .06]], (.012, .002), 'eisen', 5, 1, 1.2, v=(.2, .8)); b.rohr([t + [0, 0, .01], t + [-.045, 0, .022], t + [-.050, 0, -.012]], (.007, .003), 'eisen', 5, 3, 1.2, v=(.2, .8))
    # Sandkiste und Schlauchrollen
    b.kiste(-.80, -.30, 0, .20, .16, .13, 90, offen=True); b.kugel((-.80, -.30, .085), .085, 'glatt', ton('#c2a26a'), 9, 3, (.8, 1.05, .5), .06, halb=True)
    b.balken((-.84, -.33, .10), (-.70, -.16, .30), .011, farbe=1.0, streifen='bretter')
    schlauchrolle(b, -.76, -.62, 0, .085, 30); schlauchrolle(b, -.60, -.80, 0, .075, 130)
    for x, y in ((-.92, .10), (.46, .30), (.94, .30), (-.93, -.86)):
        b.gras(x, y, 0, .05, .07, 10)
    return b


MODELLE['feuerwehr'] = feuerwehr


# ---------------------------------------------------------------------------------------------------- Arzt
SALB = (.60, .76, .52)


def kraeuterbund(b, x, y, z, farbe, l=.11, r=.026):
    """Getrocknetes Kräuterbündel, hängt kopfüber."""
    b.rohr([(x, y, z + .02), (x, y, z - .02)], .0025, 'seil', 4, 1, .9, v=(.2, .8), deckel=False)
    for i in range(9):
        a = i * 2.4
        blatt(b, (x + np.cos(a) * .004, y + np.sin(a) * .004, z), (np.cos(a) * r / l * 1.6, np.sin(a) * r / l * 1.6, -1), l * b.r.uniform(.8, 1.1), .030, np.asarray(farbe) * b.r.uniform(.8, 1.15), .1, 2, .15, .9)
    b.dreh((x, y, z - .022), [(.009, 0), (.011, .006), (.009, .012)], 'seil', 6, .9, v=(.1, .9))


def beet(b, x0, x1, y0, y1, farbe, bluete=None, h=.055, abstand=.042, erde=(.62, .46, .34)):
    """Kräuterbeet: Reihen kleiner Stauden, manche blühend."""
    b.viereck((x0, y0, .016), (x1, y0, .016), (x1, y1, .016), (x0, y1, .016), 'schotter', (0, x1 - x0), (0, .8), erde)
    n, m = max(1, int((x1 - x0) / abstand)), max(1, int((y1 - y0) / abstand))
    for i in range(n):
        for j in range(m):
            x, y = x0 + (x1 - x0) * (i + .5) / n + b.r.normal(0, .003), y0 + (y1 - y0) * (j + .5) / m + b.r.normal(0, .003)
            hh = h * b.r.uniform(.8, 1.2)
            c = np.asarray(farbe) * b.r.uniform(.8, 1.12)
            b.kugel((x, y, .014 + hh * .42), hh * .46, 'laub', c, 6, 3, (1.0, 1.0, 1.1), .16)
            if bluete is not None:
                for k in range(3):
                    a = k * 2.1 + i
                    b.kugel((x + np.cos(a) * .012, y + np.sin(a) * .012, .014 + hh * (.95 + .1 * k)), .0075, 'glatt', np.asarray(bluete) * b.r.uniform(.85, 1.1), 4, 2, (1, 1, 1.5))


def moerser(b, x, y, z, r=.10, farbe=ton('#b9853c'), winkel=30):
    """Großer Bronzemörser mit Henkeln und Stößel, Zeichen des Apothekers."""
    b.blank((x, y, z), [(.001, 0), (r * .78, 0), (r * .74, r * .14), (r * .60, r * .24), (r * .72, r * .50), (r * .80, r * 1.10), (r * .98, r * 1.42), (r * 1.02, r * 1.50), (r * .92, r * 1.50), (r * .74, r * 1.20), (r * .001, r * .9)], farbe, 18)
    for zz in (.62, 1.04):
        b.dreh((x, y, z + r * zz), [(r * .775, 0), (r * .84, r * .05), (r * .80, r * .10)], 'glatt', 18, farbe * 1.05, v=(.1, .9))
    for s in (-1, 1):
        w = np.linspace(-1.2, 1.2, 6)
        with b.an(x, y, z + r * .86, winkel):
            b.rohr(np.c_[s * (r * .74 + np.cos(w) * r * .26), np.zeros(6), np.sin(w) * r * .24], r * .065, 'glatt', 5, 5, farbe * .85, v=(.2, .8), deckel=False)
    d = einheit(V3([.42, .20, 1]))
    p = V3([x, y, z + r * 1.0]) - d * r * .1
    b.rohr([p, p + d * r * .5, p + d * r * 1.35, p + d * r * 1.45, p + d * r * 1.62], (r * .20, r * .13, r * .11, r * .19, r * .10), 'glatt', 8, 5, farbe * 1.05, v=(.2, .8))


def aeskulap(b, x, y, z, h=.30, farbe=GOLD, m=1.0, dick=1.0):
    """Stab mit Schlange (Zeichen der Heilkunst), hängt oder steht in der Ebene x/z."""
    with b.an(x, y, z, 0, mass=m):
        b.rohr([(0, 0, 0), (0, 0, h)], (.012 * dick, .009 * dick), 'glatt', 7, 2, ton('#7d5426'), v=(.2, .8)); b.kugel((0, 0, h + .008), .017 * dick, 'glatt', farbe, 8, 5)
        s = np.linspace(0, 1, 40)
        w = s * 2 * np.pi * 2.2 - .6
        r = .014 + .036 * (1 - s) ** .6 + .010 * (s > .92)
        P = np.c_[np.cos(w) * r, np.sin(w) * r * .8, .02 + s * h * .86]
        P[-1] = P[-2] + [.030, -.012, .010]
        b.rohr(P, .0095 * dick, 'glatt', 6, 39, farbe, v=(.2, .8), deckel=False)
        b.kugel(P[-1] + [.006, -.002, .002], .014 * dick, 'glatt', farbe * 1.05, 7, 4, (1.6, .9, .7))


def bienenkorb(b, x, y, z, r=.062):
    """Bienenkorb aus gewickeltem Stroh."""
    pr = [(r * 1.0, 0)]
    n = 7
    for i in range(n):
        t = i / n
        rr = r * np.cos(t * 1.42) ** .62
        pr += [(rr * 1.05, r * 1.55 * (t + .35 / n)), (rr * .97, r * 1.55 * (t + .95 / n))]
    pr += [(.001, r * 1.62)]
    b.dreh((x, y, z), pr, 'stroh', 13, (1.0, .95, .80), v=(.05, .95))
    b.scheibe((x, y - r * 1.045, z + r * .22), r * .20, .08, 'glatt', 7, (0, -1, 0))


def glas(b, x, y, z, farbe, h=.05, r=.017):
    b.blank((x, y, z), [(.001, 0), (r, 0), (r, h * .66), (r * .72, h * .76), (r * .74, h * .82)], np.asarray(farbe), 7, glanz=1.2)
    b.dreh((x, y, z + h * .80), [(r * .86, 0), (r * .86, h * .14), (.001, h * .18)], 'glatt', 7, ton('#cdb58a'), v=(.2, .8))


def arzt():
    b = Werk(263)
    boden(b, -.95, .95, -.95, .20, 'pflaster', (1.0, .96, .88), saat=79, n=(12, 10))
    # ---- Haus: heller Werkstein unten mit Apothekenfenster, salbeigrünes Fachwerk oben, Krüppelwalmdach ----
    x0, x1, y0, y1 = -.86, .34, .06, .82
    H = (x0, x1, y0, y1)
    l = x1 - x0
    z1, z2, zf = .50, .94, 1.54
    stein = (1.0, .96, .87)
    mauer(b, H, -.45, .08, None, 'bruchstein', 1.0, ecken=False)
    f = lambda x, z=.20, w=.15, h=.20, **k: dict(art='fenster', x=x, b=w, z=z, h=h, bild=1, sturz=False, **k)  # noqa: E731
    mauer(b, H, .06, z1, {0: [dict(art='bogentuer', x=.88, b=.25, z=.07, h=.39, bild=1, stufe=True)], 1: [dict(art='tuer', x=.20, b=.23, z=.07, h=.38, bild=0), f(.55)], 2: [f(.3), f(.9)], 3: [f(.22), f(.55)]},
          'putz', (1.0, .97, .90), eckfarbe=stein)
    # Apothekenfenster: weiter Korbbogen, Auslage mit Gläsern
    with b.seite((x0, y0), (x1, y0)):
        ax, aw = .40, .50
        w = np.linspace(0, np.pi, 13)
        bogen = np.c_[ax + np.cos(w) * aw / 2, .30 + np.sin(w) * .125]
        um = [(ax - aw / 2, .155), (ax + aw / 2, .155), *map(tuple, bogen)]
        with b.an(0, -.004, 0):
            b.umriss(um, .012, 'balken', .35)
        for i in range(12):
            a, c = bogen[i], bogen[i + 1]
            r0, r1_ = 1.0, 1.16
            m = V3([ax, .30])
            P = [m + (a - m) * r1_, m + (a - m) * r0, m + (c - m) * r0, m + (c - m) * r1_]
            z = b.r.uniform(.92, 1.05)
            b.viereck(*[(p[0], -.018, p[1]) for p in P][::-1], 'quader', (i * .3, i * .3 + .08), (.2, .8), z)
            b.viereck((P[2][0], -.018, P[2][1]), (P[1][0], -.018, P[1][1]), (P[1][0], .0, P[1][1]), (P[2][0], .0, P[2][1]), 'quader', (0, .06), (.2, .5), .7)
        for s in (-1, 1):
            xx = ax + s * aw / 2 + (0 if s > 0 else -.045)
            b.quader(xx, -.018, .06, .045, .03, .24, 'quader', 1.0, fase=.004)
        n = 5
        for i in range(n):
            xa = ax - aw / 2 + .012 + (aw - .024) * i / n
            xb = ax - aw / 2 + .012 + (aw - .024) * (i + 1) / n
            m = (xa + xb) / 2
            top = .30 + .125 * np.sqrt(max(0, 1 - ((m - ax) / (aw / 2)) ** 2)) - .012
            b.tafel((xa, -.012, .165), (xb, -.012, .165), (xb, -.012, top), (xa, -.012, top), 'fenster', (.504, .996), (0, 1), 1.0)
            if i:
                b.balken((xa, -.016, .16), (xa, -.016, top + .008), .012, farbe=(.50, .66, .48), streifen='glatt', enden=False)
        b.balken((ax - aw / 2, -.016, .30), (ax + aw / 2, -.016, .30), .012, .014, (.50, .66, .48), streifen='glatt', enden=False)
        b.quader(ax - aw / 2 - .05, -.085, .135, aw + .10, .10, .022, 'quader', 1.05, fase=.005)
        for i, c in enumerate(('#3f7a5a', '#a8752a', '#4d6f96', '#8a3b2e', '#c9b16a', '#5b8a4a', '#6d4a7a')):
            glas(b, ax - .20 + i * .067, -.052, .157, ton(c), .058 + .012 * (i % 2), .017)
    # Sims und Fachwerk
    O = (x0 - .035, x1 + .035, y0 - .035, y1 + .035)
    b.viereck((O[0], O[3], z1 - .004), (O[1], O[3], z1 - .004), (O[1], O[2], z1 - .004), (O[0], O[2], z1 - .004), 'bretter', (0, 1), (0, 1), .45)
    ol = O[1] - O[0]
    fachwerkstock(b, O, z1, z2, {0: [(ol * .82, .15, .22, .12)], 1: [(.26, .15, .22, .12), (.60, .15, .22, .12)], 2: [(ol * q, .15, .22, .12) for q in (.2, .5, .8)], 3: [(.26, .15, .22, .12), (.60, .15, .22, .12)]},
                  farbe=SALB, feld=.17, streben='ecke', bild=1, laden=None, kasten=LEINEN)
    # Erker über dem Apothekenfenster
    e0, e1, ey = x0 + .16, x0 + .64, O[2] - .115
    E = ((e0 + .09, ey), (e1 - .09, ey))
    pts = [(e0, O[2]), E[0], E[1], (e1, O[2])]
    for i in range(3):
        with b.seite(pts[i], pts[i + 1]) as el:
            b.wand(0, el, z1 + .02, z1 + .13, 'balken', 1.0, raster=.4); b.wand(0, el, z1 + .13, z2 - .02, 'putz', SALB, raster=.4)
            n = 2 if i == 1 else 1
            for k in range(n):
                m = el * (k + .5) / n
                b.fenster(m, z1 + .145, el / n - .040, .235, 1, 0, y=-.003, rahmen=.018, bank=None)
            for zz in (z1 + .025, z1 + .13, z2 - .03):
                b.balken((-.006, -.008, zz), (el + .006, -.008, zz), .030, .030, 1.0, enden=False)
            for x in ([0, el / 2, el] if i == 1 else [0, el]):
                b.balken((x, -.006, z1 + .02), (x, -.006, z2 - .03), .028, farbe=1.0, enden=False)
            for k in range(max(1, int(el / .10))):
                nk = max(1, int(el / .10)); m = el * (k + .5) / nk
                b.holz((m - .035, z1 + .045), (m + .035, z1 + .112), .014, .012, 0); b.holz((m + .035, z1 + .045), (m - .035, z1 + .112), .014, .013, 0)
    b.viereck((pts[3][0], pts[3][1], z1 + .015), (pts[2][0], pts[2][1], z1 + .015), (pts[1][0], pts[1][1], z1 + .015), (pts[0][0], pts[0][1], z1 + .015), 'bretter', (0, .4), (0, .5), .5)
    for x in (e0 + .12, e1 - .12):
        b.balken((x, O[2] + .0, z1 - .10), (x, ey + .03, z1 + .0), .030, farbe=1.0)
    # Erkerdach aus Kupfer
    top = V3([(e0 + e1) / 2, O[2] + .02, z2 + .115])
    tra = [V3([*p, z2 - .012]) for p in ((e0 - .025, O[2] + .0), (E[0][0] - .012, ey - .030), (E[1][0] + .012, ey - .030), (e1 + .025, O[2] + .0))]
    for i in range(3):
        a, c = tra[i], tra[i + 1]
        k = 4 if i == 1 else 2
        for j in range(k):
            p, q = a + (c - a) * j / k, a + (c - a) * (j + 1) / k
            u, v = a * .15 + c * 0, None
            t0, t1 = top + [(j / k - .5) * .10 if i == 1 else (-.05 if i == 0 else .05), 0, 0], top + [((j + 1) / k - .5) * .10 if i == 1 else (-.05 if i == 0 else .05), 0, 0]
            b.viereck(p, q, t1, t0, 'glatt', (0, .1), (.1, .9), (.17, .31, .25) if j % 2 else (.20, .35, .28))
            b.rohr([p, t0], .006, 'glatt', 4, 1, (.22, .38, .30), v=(.2, .8), deckel=False)
        b.balken(a, c, .016, .020, (.20, .33, .27), streifen='glatt', enden=False)
    # Dach
    for i in (1, 3):
        fachwerkgiebel(b, O, i, z2, zf, 'putz', SALB, fenster=(.15, .18), kappe=.46)
    b.walmdach(*O, z2 + .03, zf, .22, 'ziegel', .08, (.80, .74, .66), .55, durch=.016, moos=.30, breite=.066, reihe=.080)
    b.schornstein(-.62, .62, 1.10, 1.70, .15, .13, toepfe=2)
    b.wimpelmast((x0 + x1) / 2 + .10, (y0 + y1) / 2, zf - .03, zf + .25, .007)
    # Goldener Schlangenstab am Ausleger neben der Tür
    ausleger(b, x1 - .03, O[2], .86, 0, .20)
    with b.an(x1 - .03, O[2] - .17, .56):
        aeskulap(b, 0, 0, 0, .27, GOLD, 1.0, 1.25)
    # ---- Laube rechts: Pfosten mit Kräuterbündeln, darunter Regal mit Gläsern und Arbeitstisch ----
    px0, px1, py0, py1, ph = .46, .92, .30, .82, .56
    for x in (px0, px1):
        for y in (py0, py1):
            b.balken((x, y, -.05), (x, y, ph), .036, farbe=1.0, streifen='bretter')
            b.quader(x - .032, y - .032, -.1, .064, .064, .125, 'quader', 1.0, fase=.005)
    for y in (py0, py1):
        b.balken((px0 - .07, y, ph), (px1 + .05, y, ph), .034, .040, 1.0, streifen='bretter')
    for i in range(8):
        x = px0 - .03 + (px1 - px0 + .06) * i / 7
        b.balken((x, py0 - .06, ph + .032), (x, py1 + .06, ph + .032), .020, .026, 1.0, streifen='bretter')
    # Rankpflanze auf der Laube
    for i in range(80):
        x, y = b.r.uniform(px0 - .04, px1 + .04), b.r.uniform(py0 + .12, py1 + .05)
        w = b.r.uniform(0, 6.28)
        blatt(b, (x, y, ph + .045 + b.r.uniform(0, .030)), (np.cos(w), np.sin(w), .25), .075, .062, ton(('#6f8d42', '#5e7d38', '#82984c')[i % 3]) * b.r.uniform(.8, 1.1), .5, 2, .2, .7)
    for i in range(7):
        b.kugel((px1 - .01, py1 - .02, .06 + i * .075), .036, 'laub', b.r.uniform(.6, .9), 6, 3, unruhe=.18)
    kf = [ton('#8a9a5a'), ton('#7d6a94'), ton('#a89a4e'), ton('#6f8450'), ton('#a5714a')]
    for i in range(5):
        kraeuterbund(b, px0 + .05 + i * .09, py0 - .004, ph - .030, kf[i], .12)
    for i in range(3):
        kraeuterbund(b, px0 + .10 + i * .13, py0 + .24, ph - .030, kf[(i + 2) % 5], .11)
    with b.an((px0 + px1) / 2, py1 - .05):
        b.bretterwand(-.21, .21, .02, .50, .07, 1.0)
        for zz in (.16, .27, .38):
            b.brettle((-.21, -.035, zz), (.21, -.035, zz), .07, .012, farbe=1.0)
            for i in range(6):
                glas(b, -.175 + i * .070, -.038, zz + .006, ton(('#4d7a5c', '#b0813a', '#56769c', '#94503a', '#d0bd86', '#76906a')[(i + int(zz * 30)) % 6]), .052 + .012 * (i % 2), .016)
    tisch(b, .69, .47, .36, .18, .19, 0, 1.0)
    moerser(b, .60, .47, .20, .034); krug(b, .80, .49, .20, .08, '#c9b89a')
    b.brettle((.68, .43, .206), (.74, .43, .206), .05, .008, farbe=1.1); b.kugel((.71, .43, .216), .014, 'laub', 1.0, 6, 3)
    # ---- Kräutergarten vorn rechts: vier Beete mit Buchshecke, in der Mitte die Sonnenuhr ----
    gx, gy, g = .50, -.46, .38
    for sx in (-1, 1):
        for sy in (-1, 1):
            a0, a1 = sorted((gx + sx * .055, gx + sx * g)); c0, c1 = sorted((gy + sy * .055, gy + sy * g))
            k = (sx + 1) + (sy + 1) // 2
            beet(b, a0 + .040, a1 - .040, c0 + .040, c1 - .040, ((.85, 1.0, .75), (.95, 1.05, .70), (.75, .95, .80), (1.05, 1.05, .75))[k], (ton('#8a6aae'), None, ton('#e0b33a'), ton('#eae4d2'))[k], .055, .052)
            for (p, q) in (((a0, c0), (a1, c0)), ((a1, c0), (a1, c1)), ((a1, c1), (a0, c1)), ((a0, c1), (a0, c0))):
                p, q = V3(p), V3(q)
                m = int(round(np.linalg.norm(q - p) / .040))
                for i in range(m):
                    e = p + (q - p) * i / m
                    b.kugel((e[0], e[1], .026), .030, 'laub', b.r.uniform(.80, 1.0), 6, 3, (1, 1, .95), .12)
    b.dreh((gx, gy, 0), [(.050, 0), (.050, .02), (.032, .035), (.026, .06), (.024, .14), (.032, .155), (.046, .165), (.046, .180), (.001, .181)], 'werkstein', 12, 1.0, v=(.05, .95))
    with b.an(gx, gy, .183, 35):
        b.umriss([(-.018, 0), (.024, 0), (-.018, .032)], .005, 'glatt', MESSING)
    # ---- Großer Mörser auf Steinsockel vor dem Haus, Bank, Bienenkörbe, Gießkanne, Korb ----
    b.quader(-.76, -.50, -.05, .24, .24, .10, 'quader', .95, fase=.009); b.quader(-.735, -.475, .05, .19, .19, .12, 'werkstein', 1.0, fase=.007); b.quader(-.75, -.49, .17, .22, .22, .025, 'quader', 1.05, fase=.006)
    moerser(b, -.64, -.38, .195, .108)
    for i in range(3):
        bienenkorb(b, -.80 + .165 * i, -.80, .115)
    b.brettle((-.90, -.80, .105), (-.38, -.80, .105), .16, .018, farbe=1.0)
    for x in (-.86, -.42):
        for y in (-.86, -.74):
            b.balken((x, y, 0), (x, y, .10), .022, farbe=1.0, streifen='bretter')
    b.korb(-.14, -.30, 0, .062, .06, True); b.haufen(-.14, -.30, .045, .042, .03, 12, 'laub', [(1, 1, .8), (.8, 1, .8)], .020)
    b.korb(-.18, -.78, 0, .070, .055, True)
    b.scheibe((-.18, -.78, .046), .058, .7, 'laub', 9)
    for i in range(12):
        a, q = i * 2.4, .048 * np.sqrt((i + .3) / 12)
        b.kugel((-.18 + np.cos(a) * q, -.78 + np.sin(a) * q, .060 + .01 * (i % 2)), .016, 'glatt', (ton('#8a6aae'), ton('#e0b33a'))[i % 2], 5, 2)
    # Gießkanne aus Kupfer
    b.blank((.03, -.60, 0), [(.001, 0), (.040, 0), (.040, .065), (.030, .075), (.026, .070)], KUPFER, 11)
    b.rohr([(.065, -.61, .02), (.115, -.625, .080)], (.009, .006), 'glatt', 6, 1, KUPFER * .9, v=(.2, .8)); b.scheibe((.118, -.626, .084), .015, KUPFER * .8, 'glatt', 8, (.7, -.2, .7))
    w = np.linspace(-.2, 2.6, 7)
    b.rohr(np.c_[.015 - np.cos(w) * .038, np.full(7, -.598), .055 + np.sin(w) * .045], .005, 'glatt', 5, 6, KUPFER * .9, v=(.2, .8), deckel=False)
    busch_kugel(b, x1 + .06, y0 - .02, .115, .060); b.dreh((x1 + .06, y0 - .02, 0), [(.040, 0), (.055, .07), (.050, .07)], 'glatt', 11, ton('#b0704a'), v=(.1, .9))
    for x, y in ((-.93, .05), (.93, .16), (-.06, -.90), (.93, -.93), (.40, .92)):
        b.gras(x, y, 0, .05, .07, 10)
    return b


MODELLE['arzt'] = arzt


# ---------------------------------------------------------------------------------------------------- Richtplatz
def rabe(b, x, y, z, winkel=0, m=1.0, flug=False):
    c = V3([.030, .030, .040])
    with b.an(x, y, z, winkel, mass=m):
        b.rohr([(0, .060, .022), (0, .030, .034), (0, .0, .046), (0, -.022, .062)], (.006, .020, .024, .012), 'glatt', 7, 5, c, v=(.1, .9))
        b.kugel((0, -.030, .072), .0165, 'glatt', c * 1.15, 7, 5, (.95, 1.1, 1)); b.rohr([(0, -.044, .071), (0, -.068, .064)], (.006, .001), 'glatt', 5, 1, (.16, .15, .15), v=(.2, .8))
        b.viereck((-.010, .045, .026), (.010, .045, .026), (.015, .105, .010), (-.015, .105, .010), 'glatt', (0, .05), (.1, .9), c * 1.3, beidseitig=True)
        for s in (-1, 1):
            blatt(b, (s * .020, -.010, .052), (s * .10, 1, -.32), .088, .034, c * 1.7, .05, 2, -.2, .7)
            b.rohr([(s * .007, .0, .026), (s * .008, -.003, -.002)], .002, 'glatt', 3, 1, .15, v=(.2, .8), deckel=False)


def galgen():
    b = Werk(271)
    boden(b, -.48, .48, -.48, .48, 'schotter', (.92, .84, .74), saat=83, n=(9, 9))
    # ---- Podest: Bruchsteinsockel, schwere Balken, Bohlenboden ----
    x0, x1, y0, y1, zp = -.42, .42, -.16, .42, .26
    mauer(b, (x0 + .02, x1 - .02, y0 + .02, y1 - .02), -.45, .13, None, 'bruchstein', .95, ecken=True)
    for (p, q) in ring(b, x0 + .02, x1 - .02, y0 + .02, y1 - .02):
        with b.seite(p, q) as l:
            b.wand(0, l, .13, zp - .03, 'balken', .28, y=.03, raster=.4)
            n = 5 if l > .7 else 3
            for i in range(n + 1):
                b.balken((.02 + (l - .04) * i / n, .0, .12), (.02 + (l - .04) * i / n, .0, zp - .04), .038, farbe=1.0)
            for i in range(n):
                a, c = .02 + (l - .04) * i / n, .02 + (l - .04) * (i + 1) / n
                b.balken((a, .008, .14), (c, .008, zp - .05), .020, farbe=.95); b.balken((c, .008, .14), (a, .008, zp - .05), .020, farbe=.90)
            b.balken((-.03, 0, zp - .035), (l + .03, 0, zp - .035), .046, .046, 1.0)
    n = 10
    for i in range(n):
        x = x0 - .015 + (x1 - x0 + .03) * (i + .5) / n
        if i in (6, 7):         # Falltür: eigener Rahmen
            b.brettle((x, y0 - .02, zp), (x, .02, zp), (x1 - x0 + .03) / n * .97, .024, farbe=b.r.uniform(.85, 1.0)); b.brettle((x, .26, zp), (x, y1 + .02, zp), (x1 - x0 + .03) / n * .97, .024, farbe=b.r.uniform(.85, 1.0))
        else:
            b.brettle((x, y0 - .02 - b.r.uniform(0, .008), zp), (x, y1 + .02, zp), (x1 - x0 + .03) / n * .97, .024, farbe=b.r.uniform(.85, 1.05))
    fx = x0 - .015 + (x1 - x0 + .03) * .7
    for i in range(4):
        b.brettle((fx - .083, .05 + i * .060, zp - .002), (fx + .083, .05 + i * .060, zp - .002), .056, .020, farbe=.72)
    for s in (-1, 1):
        b.balken((fx + s * .055, .025, zp + .010), (fx + s * .055, .255, zp + .010), .016, .006, 1.0, streifen='eisen')
    # ---- Galgen: zwei behauene Pfosten, Querbalken, Streben, Seil mit Schlinge ----
    gy, zt = .20, 1.02
    for x in (-.30, .36):
        b.balken((x, gy, zp - .05), (x, gy, zt), .062, farbe=1.0)
        for s in (-1, 1):
            b.balken((x, gy + s * .16, zp + .015), (x, gy + s * .015, zp + .19), .034, farbe=1.0)
        b.quader(x - .040, gy - .040, zp + .010, .080, .080, .018, 'eisen', .9)
    b.balken((-.40, gy, zt), (.46, gy, zt), .062, .066, 1.0)
    for x, s in ((-.30, 1), (.36, -1)):
        b.balken((x, gy, zt - .20), (x + s * .17, gy, zt - .02), .042, farbe=1.0)
        for dx in (0, ):
            b.balken((x - .036, gy - .034, zt - .0), (x + .036, gy - .034, zt - .0), .006, .030, 1.1, streifen='eisen')
    # Seil: über den Balken geschlagen, Knoten, Schlinge
    with b.an(fx, gy, zt, 0, neig=90):
        for dz in (-.016, 0, .016):
            w = np.linspace(0, 2 * np.pi, 9)
            q = lambda c: np.sign(c) * np.abs(c) ** .55  # noqa: E731
            b.rohr(np.c_[q(np.cos(w)) * .038, q(np.sin(w)) * .036, np.full(9, dz)], .0085, 'seil', 5, 8, 1.0, v=(.15, .85), deckel=False)
    b.rohr([(fx, gy, zt - .03), (fx, gy, zt - .16)], .0075, 'seil', 6, 2, 1.0, v=(.15, .85), deckel=False)
    b.rohr([(fx, gy, zt - .15), (fx, gy, zt - .235)], .0145, 'seil', 7, 7, 1.0, v=(.05, .95), unruhe=.06)
    w = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, 17)
    b.rohr(np.c_[fx + np.cos(w) * .040, np.full(17, gy), zt - .285 + np.sin(w) * .054], .0075, 'seil', 6, 16, 1.0, v=(.15, .85), deckel=False)
    # ---- Treppe und Geländer ----
    tx = -.16
    treppe(b, tx, y0 - .27, y0 - .015, zp, .24, 4)
    for s in (-1, 1):
        for y, z in ((y0 - .25, .04), (y0 - .02, zp)):
            b.balken((tx + s * .125, y, z - .04), (tx + s * .125, y, z + .17), .024, farbe=1.0)
        b.balken((tx + s * .125, y0 - .27, .20), (tx + s * .125, y0 - .0, zp + .17), .024, .020, 1.0)
    for a, c in (((x0, y0), (tx - .125, y0)), ((tx + .125, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)), ((x0, y1), (x1, y1))):
        a3, c3 = V3([*a, zp]), V3([*c, zp])
        for p in (a3, c3):
            b.balken(p, p + [0, 0, .18], .026, farbe=1.0)
        for z in (.09, .165):
            b.balken(a3 + [0, 0, z], c3 + [0, 0, z], .016, .022, 1.0, streifen='bretter')
    # ---- Pranger vorn rechts ----
    with b.an(.27, -.33, 0, -14):
        for x in (-.115, .115):
            b.balken((x, 0, -.05), (x, 0, .43), .030, farbe=1.0); b.quader(x - .05, -.05, -.03, .10, .10, .055, 'balken', .8, fase=.004)
        for z0_, z1_ in ((.285, .345), (.347, .405)):
            b.quader(-.135, -.014, z0_, .27, .028, z1_ - z0_, 'bretter', 1.0, fase=.003)
        for yq, ny in ((-.0155, -1), (.0155, 1)):
            for x, r in ((0, .027), (-.075, .014), (.075, .014)):
                b.scheibe((x, yq, .346), r, .012, 'glatt', 12, (0, ny, 0))
        b.balken((.110, -.018, .32), (.110, -.018, .37), .012, .010, 1.0, streifen='eisen'); b.quader(.098, -.034, .285, .026, .016, .030, 'eisen', 1.2, fase=.003)
    # ---- Block mit Kette, Laterne, Aushang, Raben ----
    b.stamm((.060, -.285, -.03), (.060, -.285, .115), .062, 1.0, 11, enden=(False, True))
    for i in range(7):
        with b.an(.005 + i * .021, -.385 - .012 * np.sin(i * 1.3), .012, 90 * (i % 2), kipp=55 * (i % 2)):
            w = np.linspace(0, 2 * np.pi, 9)
            b.rohr(np.c_[np.cos(w) * .014, np.sin(w) * .009, w * 0], .0035, 'eisen', 4, 8, 1.1, v=(.2, .8), deckel=False)
    b.kugel((.165, -.415, .030), .032, 'eisen', .75, 10, 6)
    ausleger(b, -.30, gy - .031, .80, 0, .10); laterne(b, -.30, gy - .13, .705)
    with b.an(x0 - .004, .22, zp + .10, -90):       # Aushang am Geländer
        b.viereck((-.055, -.020, -.055), (.055, -.020, -.055), (.055, -.018, .075), (-.055, -.018, .075), 'glatt', (0, .1), (.1, .9), (.88, .80, .62), beidseitig=True)
        for i in range(5):
            b.balken((-.038, -.0205, .040 - i * .018), (.038 - .02 * (i == 4), -.0205, .040 - i * .018), .0015, .005, .18, streifen='glatt', enden=False)
    b.wimpelmast(x1, y1, zp, .92, .010)          # hinten rechts, sonst setzt das Spiel einen Mast auf den Balken
    rabe(b, .05, gy, zt + .030, 35, 1.15); rabe(b, x1, .10, zp + .178, -70, 1.0)
    for x, y in ((-.45, .02), (.44, -.12), (.06, -.45), (-.45, .44)):
        b.gras(x, y, 0, .04, .06, 9)
    return b


MODELLE['galgen'] = galgen
FELDER['galgen'] = 1


# ---------------------------------------------------------------------------------------------------- Denkmal
BRONZE = ton('#7d5630')
PATINA = V3([.26, .43, .34])


def standbild(b, x, y, z, hoehe=.6, winkel=0.0, datei='standbild-siedler.json'):
    """Bronzefigur: eingefrorene Figur der eigenen Werkbank, in Bronze mit Grünspan bemalt (Grün in Falten und an Stellen, an denen Regen läuft)."""
    d = json.loads((Path(__file__).parent / datei).read_text())
    P, N, h, F = V3(d['p'], float).reshape(-1, 3), V3(d['n'], float).reshape(-1, 3), V3(d['h'], float), V3(d['f'], int).reshape(-1, 3)
    P[:, 2] -= P[:, 2].min()
    P *= hoehe / P[:, 2].max()
    N = einheit(N + 1e-9)
    licht = N @ einheit(V3([-.55, -.75, .25]))
    C = metallton(BRONZE, N[:, 2], licht, .75)
    C = C * (.30 + .72 * (h / 255) / .40)[:, None]
    lauf = .5 + .5 * np.sin(P[:, 0] * 95 + 2.2 * np.sin(P[:, 1] * 60) + P[:, 2] * 9)
    g = np.clip(.04 + .42 * np.clip(N[:, 2], 0, 1) + .26 * lauf ** 2 * (np.abs(N[:, 2]) < .5) + .20 * np.clip(-licht, 0, 1), 0, .58)[:, None]
    C = np.clip(C * (1 - g) + PATINA * (.55 + .55 * np.clip(N[:, 2:3] * .5 + .5, 0, 1)) * g, 0, 1)
    U = np.stack(b.bild.uv('glatt', P[:, 0] * .4 + 1, np.clip(P[:, 2] / hoehe * .8 + .1, 0, 1)), -1)
    with b.an(x, y, z, winkel):
        b._dazu(P, N, U, C, F + b.n)


def kranz(b, x, y, z, r=.055, winkel=0.0, kipp=0.0, farbe=ton('#5f7a3e'), n=22, bluete=None, m=1.0):
    """Lorbeer- oder Blumenkranz, liegt flach; kipp stellt ihn auf."""
    with b.an(x, y, z, winkel, kipp=kipp):
        for i in range(n):
            a = i / n * 2 * np.pi
            for s in (-1, 1):
                blatt(b, (np.cos(a) * r, np.sin(a) * r, .006), (-np.sin(a) + s * .6 * np.cos(a), np.cos(a) + s * .6 * np.sin(a), .25), .034 * m, .015 * m, np.asarray(farbe) * b.r.uniform(.8, 1.15), .3, 2, .2, .8)
            if bluete is not None and i % 3 == 0:
                b.kugel((np.cos(a) * r, np.sin(a) * r, .016), .010 * m, 'glatt', np.asarray(bluete[(i // 3) % len(bluete)]) * b.r.uniform(.9, 1.1), 6, 3)


def denkmal():
    b = Werk(281)
    boden(b, -.48, .48, -.48, .48, 'pflaster', (1.0, .97, .90), saat=89, n=(8, 8))
    st = V3([.50, .445, .35])        # heller Sandstein
    # Stufen aus einzelnen Platten
    for k, (r, z0, z1) in enumerate(((.385, -.40, .050), (.310, .050, .100), (.240, .100, .150))):
        n = (4, 3, 2)[k]
        for (p, q) in ring(b, -r, r, -r, r):
            with b.seite(p, q) as l:
                for i in range(n):
                    b.quader(l * i / n + .001, 0, z0, l / n - .002, .09, z1 - z0, 'quader', b.r.uniform(.92, 1.15) * V3([1.0, .97, .90]), fase=.006)
        b.viereck((-r + .08, -r + .08, z1 - .002), (r - .08, -r + .08, z1 - .002), (r - .08, r - .08, z1 - .002), (-r + .08, r - .08, z1 - .002), 'quader', (.02, .23), (.05, .95), .95)
    # Sockel mit Fußprofil, Feldern und Gesims
    def profil(r, z, p, farbe=st):
        """Umlaufendes Profil: p = Liste (Vorsprung, Höhe)."""
        for (a, c) in ring(b, -r, r, -r, r):
            with b.seite(a, c) as l:
                for (v0, h0), (v1, h1) in zip(p[:-1], p[1:]):
                    n = 4
                    X0, X1 = np.linspace(-v0, l + v0, n + 1), np.linspace(-v1, l + v1, n + 1)
                    P = V3([[(x, -v0, z + h0) for x in X0], [(x, -v1, z + h1) for x in X1]])
                    c = V3(farbe) * b.r.uniform(.90, 1.04, (2, n + 1))[..., None]
                    b.gitter(P, X0[None] + 1.3, V3([[.1], [.1 + min(.8, .06 + abs(h1 - h0) * 3)]]), 'glatt', np.minimum(c, 1), normal=(0, -max(.05, h1 - h0), .9 * (v0 - v1)))
    r = .150
    profil(r, .150, [(.055, 0), (.055, .035), (.045, .043), (.040, .052), (.022, .060), (.010, .078), (0, .086)])
    profil(r, .236, [(0, 0), (0, .235)], V3(st) * .97)
    profil(r, .471, [(0, 0), (.010, .006), (.014, .018), (.030, .030), (.044, .036), (.048, .060), (.040, .068), (-.03, .078)])
    b.viereck((-r, -r, .5485), (r, -r, .5485), (r, r, .5485), (-r, r, .5485), 'glatt', (0, .3), (0, .9), st)
    b.quader(-.115, -.115, .545, .23, .23, .045, 'glatt', st, fase=.008)
    for i, (p, q) in enumerate(ring(b, -r, r, -r, r)):
        with b.seite(p, q) as l:
            # vertieftes Feld: Rahmenleisten
            a, c, u, o = .030, l - .030, .262, .448
            for pp, qq in (((a, u), (c, u)), ((a, o), (c, o)), ((a, u), (a, o)), ((c, u), (c, o))):
                b.holz(pp, qq, .012, .008, 0, V3(st) * 1.0, 0, 'glatt')
            if i == 0:          # Bronzetafel mit Schriftzeilen, darüber Schiffsrelief
                b.quader(.048, -.010, .278, l - .096, .012, .152, 'glatt', BRONZE * .95, fase=.004)
                for j, w in enumerate((.72, .9, .82, .5)):
                    b.balken((l / 2 - .085 * w, -.0125, .352 - j * .018), (l / 2 + .085 * w, -.0125, .352 - j * .018), .003, .0055, BRONZE * 1.7, streifen='glatt', enden=False)
                with b.an(l / 2, -.014, .376):
                    b.umriss([(-.036, .010), (-.028, .0), (.026, .0), (.040, .014), (.030, .011), (-.026, .011)], .005, 'glatt', BRONZE * 1.6)
                    b.balken((0, 0, .008), (0, 0, .046), .003, farbe=BRONZE * 1.5, streifen='glatt', enden=False)
                    b.umriss([(-.020, .016), (.022, .016), (.016, .040), (-.014, .040)], .005, 'glatt', BRONZE * 1.8)
            else:               # Lorbeerkranz aus Bronze
                with b.an(l / 2, -.004, .355, 0, kipp=90):
                    kranz(b, 0, 0, 0, .052, farbe=BRONZE * 1.0, n=16)
    # Standbild
    b.kugel((0, 0, .575), .085, 'fels', (.80, .62, .46), 11, 4, (1.12, 1.0, .42), .10, halb=True)
    standbild(b, 0, .0, .600, .60, 14)
    # Eckpoller mit Ketten
    e = .425
    ecken = [(-e, -e), (e, -e), (e, e), (-e, e)]
    for x, y in ecken:
        b.quader(x - .036, y - .036, -.1, .072, .072, .135, 'glatt', V3(st) * .95, fase=.005)
        b.dreh((x, y, .035), [(.028, 0), (.026, .012), (.022, .10), (.030, .112), (.030, .124), (.018, .132)], 'glatt', 10, V3(st) * .98, v=(.1, .9)); b.kugel((x, y, .185), .027, 'glatt', st, 9, 6)
    for i, (p, q) in enumerate(zip(ecken, ecken[1:] + ecken[:1])):
        p, q = V3([*p, .132]), V3([*q, .132])
        if i == 0:              # vorn offen: Zugang zu den Stufen
            continue
        n = 24
        for k in range(n):
            t = (k + .5) / n
            m = p + (q - p) * t - V3([0, 0, 1.0]) * .062 * np.sin(np.pi * t)
            w = np.linspace(0, 2 * np.pi, 7)
            u = einheit(q - p)
            s = np.cross(u, [0, 0, 1.0]) if k % 2 else V3([0, 0, 1.0])
            b.rohr(m + u * (np.cos(w) * .024)[:, None] + s * (np.sin(w) * .009)[:, None], .0042, 'eisen', 4, 6, .9, v=(.2, .8), deckel=False)
    b.wimpelmast(-.330, .200, .05, .92, .009)    # hinten links, sonst steht der Mast des Spiels auf dem Hut
    # Blumen und Kranz auf den Stufen, Buchs in den Ecken
    kranz(b, -.02, -.265, .125, .058, 0, 62, bluete=[ton('#e9e2cf'), ton('#d9a93a')], n=20, m=1.15)
    for i in range(7):
        x = .13 + .014 * i
        b.rohr([(x, -.285, .108), (x + .05, -.262 + .004 * (i % 3), .116)], .0022, 'glatt', 3, 1, ton('#5f7a3e'), v=(.2, .8), deckel=False); b.kugel((x - .002, -.288, .110), .0095, 'glatt', (ton('#c8705a'), ton('#e9e2cf'), ton('#d9a93a'))[i % 3], 6, 3)
    for x in (-.335, .335):
        for y in (.335, ):
            busch_kugel(b, x, y, .085, .055, 14)
    for x, y in ((-.46, .0), (.455, .22), (.2, .455)):
        b.gras(x, y, 0, .03, .045, 7)
    return b


MODELLE['denkmal'] = denkmal
FELDER['denkmal'] = 1
