"""Oberflächen des Schafs: Wolle, kurzes Haar, Horn, Auge. Die Farbe steht als Merkmal 'farbe' an den Punkten (gemalt in
vlies.py und haut.py), hier kommen nur feine Struktur (Relief) und Glanz dazu."""
from lib.material import _Bau
from koerper import CM


def _grund(name):
    b = _Bau(name)
    return b, b.merkmal('farbe', False)


def wolle():
    b, fa = _grund('schaf_wolle')
    v = b.faser()                                                     # quer, dick, längs (cm)
    faden = b.rausch(v, (3.4, 3.4, 0.55), 3, 0.65, 0.6)               # Fäden längs der Strähne
    kraus = b.rausch(v, (1.2, 1.2, 2.6), 2, 0.5, 1.2)                 # Kräuselung quer dazu
    hoehe = faden * 0.75 + kraus * 0.45
    fa = b.dunkler(fa, faden.bereich(0.28, 0.62) * 0.26 + kraus * 0.10 + 0.78)
    return b.fertig(fa, 0.96, hoehe, 0.0022, 1.0, glanz=0.15)


def fell():
    """Kurzes, anliegendes Haar (Gesicht, Beine)."""
    b, fa = _grund('schaf_fell')
    v = b.faser()                                                     # Wuchsrichtung aus haut.py (quer, quer, längs)
    haar = b.rausch(v, (4.6, 4.6, 0.75), 3, 0.62, 0.3)
    fa = b.dunkler(fa, haar.bereich(0.30, 0.68) * 0.24 + 0.86)
    return b.fertig(fa, haar * 0.12 + 0.82, haar, 0.0016, 1.0, glanz=0.2)


def horn():
    b, fa = _grund('schaf_horn')
    s = 1 / CM
    ring = b.rausch(b.koord, (0.9 * s, 0.9 * s, 4.5 * s), 3, 0.6, 0.5)
    fa = b.dunkler(fa, ring * 0.5 + 0.75)
    return b.fertig(fa, 0.55, ring, 0.0008, 1.0, glanz=0.4)


def nass(name='schaf_auge', rau=0.08):
    b, fa = _grund(name)
    return b.fertig(fa, rau, glanz=0.6)
