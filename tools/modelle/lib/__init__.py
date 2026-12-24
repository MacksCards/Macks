"""Werkbank zum Modellieren der Figuren (Blender als Python-Modul). Anleitung: ../README.md

Achsen beim Modellieren (Blender): +Z oben, Blick der Figur nach -Y, linke Körperseite = +X.
Beim Ausgeben wird daraus von selbst: +Y oben, Blick nach +Z.
Einheit: 1,0 = Körperhöhe des Menschen (Scheitel). Füße auf Höhe 0.
"""
from . import szene, formen, skulptur, netz, material, backen, skelett, bewegung, ausgabe, pruefer, bild, mensch  # noqa: F401
