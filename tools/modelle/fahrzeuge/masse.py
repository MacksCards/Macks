"""Maße und Takte, die Mensch und Fahrzeug gemeinsam haben (Hände an den Griffen, Füße im Boot). 1 = Körpergröße."""
import numpy as np

# --- Karren ---
R = 1.80 / (2 * np.pi)       # Radhalbmesser: eine Umdrehung = 1,80 = drei Doppelschritte des Karrenziehers mit Last
SPUR = 0.262                 # halbe Spurweite (Mitte Radkranz)
HOLM = 0.172                 # halber Abstand der Holme
GRIFF_Z, GRIFF_Y = 0.488, -0.705
ACHSE = 0.68                 # Abstand Karrenzieher – Radachse
ZIEHEN = dict(ziehen=dict(dauer=42 / 30, weg=0.60, karren='rollen_schwer', schritte=3), ziehen_leer=dict(dauer=34 / 30, weg=0.72, karren='rollen', schritte=2.5))


def nicken(name, ph, schritte):
    """Neigung des Karrens (Grad, Holme hoch = positiv) zur Phase der Bewegung; der Karrenzieher führt seine Hände genauso."""
    hub = dict(rollen_schwer=0.42, rollen=0.30).get(name, 0.0)
    return hub * np.sin(2 * np.pi * ph * schritte * 2 + 0.6)


# --- Fischerboot: Angaben in den Achsen des Bootes (Bug = −y, Boden des Wassers egal, Kielunterkante = 0) ---
PLANKE = 0.078                              # Oberkante der Bodenbretter
WASSER = 0.135                              # so hoch steht das Wasser am Rumpf
SITZ_Y = -0.060                             # hier sitzt der Ruderer (Ursprung der Figur), er schaut nach achtern
STAND_Y = -0.400                            # hier steht er zum Netzwerfen und -einholen, Blick nach Backbord
RUDERN = dict(dauer=2.40, zug=0.42, weg=1.35)

# Das Übrige in den Achsen der Figur (Boden = 0, Blick −y)
SITZHOEHE = 0.232
DOLLE = np.array([0.425, -0.290, 0.330])    # Drehpunkt des linken Riemens
INNEN = 0.345                               # von der Dolle bis zur Mitte der Hand


def _weich(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def riemen(ph):
    """Stellung der Riemen: (Schwenk, Neigung, Drehung um die eigene Achse) in Grad. 0 = Blatt taucht ein, Zug bis „zug“, dann Rückholen in der Luft."""
    ph = ph % 1.0
    z = RUDERN['zug']
    if ph < z:
        s = np.cos(np.pi * _weich(ph / z) * 0.5 + np.pi * ph / z * 0.5)
    else:
        q = (ph - z) / (1 - z)
        s = -np.cos(np.pi * (0.5 * _weich(q) + 0.5 * q))
    # Blatt im Wasser zwischen 0 und zug, sonst angehoben
    im = _weich((ph + 0.06) / 0.09) if ph < 0.5 else _weich((ph - 0.94) / 0.09)
    im = im * (1 - _weich((ph - z + 0.035) / 0.075)) if ph < 0.6 else im
    neig = 11.0 + 7.5 * im
    flach = 68 * _weich((ph - z - 0.01) / 0.07) * (1 - _weich((ph - 0.86) / 0.10))
    return 25.0 * s, neig, flach


def riemenlage(ph, seite=1):
    """Richtung vom Drehpunkt zum Griff (Einheitsvektor, Figur-Achsen); seite = +1 links, −1 rechts."""
    s, n, _ = riemen(ph)
    a, b = np.radians(s), np.radians(n)
    return np.array([-seite * np.cos(a) * np.cos(b), -np.sin(a) * np.cos(b), np.sin(b)])


def griff(ph, seite=1):
    return DOLLE * [seite, 1, 1] + riemenlage(ph, seite) * INNEN
