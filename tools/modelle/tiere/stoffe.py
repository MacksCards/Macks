"""Oberflächen der Tiere: kurzes Fell, Langhaar, Horn, Auge, dazu Leder, Tuch und Metall mit gemalter Farbe.
Die Farbe steht als Merkmal 'farbe' an den Punkten; hier kommen feine Struktur (Relief) und Glanz dazu. Das Merkmal 'muster'
(0..1) landet beim Backen im Blau-Kanal des dritten Bilds: Abzeichen beim Pferd, Flecken beim Schwein (siehe tierfarben.ts)."""
from lib.material import _Bau
from formbau import CM


def _grund(name):
    b = _Bau(name)
    return b, b.merkmal('farbe', False)


def _muster(b, m):
    b.rein(b.p.inputs['Metallic'], b.merkmal('muster'))
    return m


def fell(name='tier_fell', glatt=0.60, stark=1.0, dicht=1.0):
    """Kurzes, anliegendes Haar in Wuchsrichtung (Merkmal 'faser' in cm: quer, quer, längs)."""
    b, fa = _grund(name)
    v = b.faser()
    haar = b.rausch(v, (3.4 * dicht, 3.4 * dicht, 0.42 * dicht), 3, 0.62, 0.3)
    grob = b.rausch(v, (0.9 * dicht, 0.9 * dicht, 0.16 * dicht), 2, 0.5, 0.4)
    fa = b.dunkler(fa, haar.bereich(0.30, 0.70) * 0.20 * stark + grob * 0.16 * stark + (1.0 - 0.18 * stark))
    return _muster(b, b.fertig(fa, haar * 0.14 + glatt, haar * 0.8 + grob * 0.4, 0.0015 * stark, 1.0, glanz=0.35))


def langhaar(name='tier_langhaar'):
    """Mähne, Schweif: Farbe je Strähne gemalt, feine Haare als Relief."""
    b, fa = _grund(name)
    v = b.faser()
    haar = b.rausch(v, (5.0, 5.0, 0.22), 3, 0.62, 0.25)
    fa = b.dunkler(fa, haar.bereich(0.28, 0.72) * 0.42 + 0.74)
    return _muster(b, b.fertig(fa, haar * 0.14 + 0.62, haar, 0.0020, 1.0, glanz=0.25))


def horn(name='tier_horn'):
    b, fa = _grund(name)
    s = 1 / CM
    laengs = b.rausch(b.koord, (1.1 * s, 1.1 * s, 0.16 * s), 3, 0.6, 0.3)
    ring = b.rausch(b.koord, (0.10 * s, 0.10 * s, 1.1 * s), 2, 0.5, 0.4)
    fa = b.dunkler(fa, laengs * 0.45 + ring * 0.25 + 0.65)
    return _muster(b, b.fertig(fa, 0.52, laengs * 0.7 + ring * 0.6, 0.0010, 1.0, glanz=0.4))


def glatt(name, rau=0.5, glanz=0.5, relief=0.0, muster=1.0):
    """Gemalte Farbe ohne eigenes Muster (Auge, Haut am Maul, Metall)."""
    b, fa = _grund(name)
    h = b.rausch(b.koord, 260 / muster, 2, 0.6) if relief else None
    return _muster(b, b.fertig(fa, rau, h, 0.0006 * relief, 1.0, glanz=glanz))


def metall(name='tier_metall'):
    b, fa = _grund(name)
    w = b.rausch(b.koord, 60, 3, 0.6)
    fa = b.dunkler(fa, w * 0.6 + 0.65)
    return _muster(b, b.fertig(fa, w * 0.2 + 0.22, w, 0.0004, 1.0, glanz=0.9))


def leder(name='tier_leder', glanz=0.5):
    """Gemaltes Leder: fein genarbt, Knitter, Kanten blank."""
    b, fa = _grund(name)
    v = b.koord
    narbe = b.rausch(v, 330, 1, 0.5).bereich(0.25, 0.65)
    gross = b.rausch(v, 14, 4, 0.6, 0.4)
    k = b.kante()
    fa = b.dunkler(fa, narbe * 0.12 + gross * 0.7 + 0.52)
    fa = b.mische(k.bereich(0.52, 0.60) * 0.45, fa, b.dunkler(fa, 1.7))
    fa = b.dunkler(fa, k.bereich(0.36, 0.50) * 0.45 + 0.55)
    return _muster(b, b.fertig(fa, 0.58 - glanz * 0.24 + gross.bereich(0.35, 0.7) * 0.18, narbe * 0.4 + gross * 0.5, 0.0007, 1.0))


def tuch(name='tier_tuch'):
    """Gewalkter Wollstoff mit gemalter Farbe (Schabracke; hell gebacken, die Besitzerfarbe kommt im Spiel dazu)."""
    b, fa = _grund(name)
    v = b.koord
    flaus = b.rausch(v, 190, 3, 0.65, 0.6)
    koeper = b.rausch(v, (70, 420, 420), 1, 0.4)
    gross = b.rausch(v, 7, 4, 0.55)
    k = b.kante()
    fa = b.dunkler(fa, flaus * 0.30 + koeper * 0.18 + gross * 0.30 + 0.60)
    fa = b.dunkler(fa, k.bereich(0.36, 0.50) * 0.35 + 0.65)
    return _muster(b, b.fertig(fa, 0.94, flaus * 0.7 + koeper * 0.4, 0.0018, 1.0, glanz=0.2))
