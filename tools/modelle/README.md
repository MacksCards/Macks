# Werkbank für Figuren und Tiere

Hier modellieren wir Menschen und Tiere selbst – mit Blender (als Python-Baukasten) und eigenen Formeln.
Kein Fremddienst, keine fremden Modelle. Einzige Quelle: `quellen/mensch-basis.obj` (frei, siehe `LIZENZ-mensch-basis.md`).

## In einem Satz

Erst ein **feines** Modell mit echten Falten, Nähten und Fell bauen (mehrere 100 000 Flächen), daraus ein **leichtes**
fürs iPhone machen und die feinen Einzelheiten als Bild darauf übertragen („backen“).

## Start

```bash
export BLENDER_PY=/pfad/zu/blender/bin/python   # Python mit bpy, numpy, scipy, scikit-image, pillow, imageio-ffmpeg
$BLENDER_PY tools/modelle/proben/probe_stoff.py <ordner>        # etwa 2 Minuten
node tools/modelle/schau.mjs <ordner>/stoffprobe.glb <ordner>   # Bilder im Licht des Spiels
```

Lange Läufe im Hintergrund mit Protokoll starten. `KERNE=2` begrenzt die Rechenkerne (sonst 3).
Zwischenbilder gehören in einen Ordner außerhalb des Projekts.

## Maße und Achsen

- Beim Modellieren (Blender): **oben = +Z, Blick nach −Y, linke Körperseite = +X**, Füße auf z = 0. Mensch = 1,0 hoch.
- Im fertigen GLB: oben = +Y, Blick nach +Z. Das dreht `ausgabe.glb` von selbst.
- Im Spiel ist ein Mensch 0,5 Felder hoch (`massstab` 0,5 in der JSON-Datei; ohne Angabe gilt 0,5).
- Tier: im selben Maß bauen wie der Mensch; Schulterhöhe als `hoehe` in die JSON-Datei.

## Ablauf (Vorlage: `proben/probe_mensch.py`, für Tiere `proben/probe_vierbeiner.py`)

| Schritt | Womit |
|---|---|
| 1. Grundform | `mensch.laden(hilfen=[…])` → Körper, Gelenkpunkte, Hilfsnetze · oder `formen` (weich verschmolzene Körper, `.netz(feinheit)`) |
| 2. Formen | `skulptur.ziehen/dehnen` (z. B. breitere Schultern), `falten_haengen/stauch/zug`, `knitter`, `rille`, `naht`, `glaetten` |
| 3. Kleidung | Schnitt bauen, `skulptur.stoff_fallen` (echter Stofffall), `anlegen`, `dicke`, `saum`, `wulst` |
| 4. Material | `material.leinen/wolle/leder/filz/haut/haar/holz/stahl/messing/vlies` und `zuweisen` |
| 5. Skelett | `skelett.bauen(mensch_knochen(g))` oder `tier_knochen(…)`, dann `gewichte_waerme`; Kleidung bekommt sie mit `uebertragen` |
| 6. Leichte Fassung | `netz.voxel` (Löcher zu) → `verdeckt_weg` (Haut unter Stoff weg) → `verkleinern(ob, ziel, wichtig=…)` |
| 7. Abwickeln | `netz.abwickeln(ob, stuecke_knochen(…))` je Teil, dann **einmal** `netz.packen([alle Teile])` |
| 8. Sohle | `skelett.sohle_fest(ob, arm)` – nach dem letzten Gewichte-Schritt |
| 9. Bewegung | `bewegung.Rig`, `Bewegung(rig, name, dauer, weg)`, `.pose`, `.halbschritt`, `.fuss`, `.hand`, `.backen()` |
| 10. Backen | `backen.backen([(leicht, [fein…], abstand), …], ordner, name)` → Farbe, Relief, Rauheit/Metall/Schatten |
| 11. Ausgabe | `ausgabe.material_mit_bildern`, `ausgabe.glb`, `ausgabe.meta` |
| 12. Prüfen | `pruefer.pruefe(datei)` und **jedes Bild aus `schau.mjs` ansehen** |

Die Fern-Fassung (`<id>-fern.glb`, höchstens 1 200 Dreiecke, Bilder 256) nutzt dasselbe Skelett und hat keine eigenen Bewegungen.

## Vorgaben (misst der Prüfer)

| | Grenze |
|---|---|
| Dreiecke nah / fern | 6 000 (Schaf 4 000, `grenze_dreiecke` in der JSON) / 1 200 |
| Knochen / Gewichte je Punkt | 32 / 4 |
| Material, Netz-Teile | je 1 |
| Bilder | WebP, höchstens 1024 × 1024 |
| Fuß-Rutschen, Einsinken, Schweben | unter 1 % der Körpergröße |
| Schleife | kein Sprung am Ende |
| Umklappen | kein Knochen dreht mehr als 55° von einem Bild zum nächsten |

Allein aufrufen: `$BLENDER_PY tools/modelle/lib/pruefer.py datei.glb`. Der Prüfer sieht nicht alles (z. B. Haut, die durch
Stoff sticht) – deshalb immer auch die Bögen ansehen.

Ablage im Spiel: `public/models/figuren/<id>.glb`, `<id>-fern.glb`, `<id>.json` (Bewegungen: `name`, `dauer` in Sekunden,
`weg` = Strecke je Schleife im Maß des Modells, `schleife`). Weg im Spiel = `weg` × `massstab`.

## Bewegungen

- Winkel immer `(nicken, drehen, neigen)` in Grad. Ein Schritt = eine Schleife mit beiden Beinen.
- `halbschritt(phase, …)` setzt die Pose und gespiegelt einen halben Schritt später.
- Mensch: `gehbahn` (Ferse → Sohle → Zehen), `standbahn`. Tier: `trittbahn` (Huf steht flach).
- Füße werden zuerst festgelegt, das Bein rechnet sich dazu; das Becken senkt sich bei Bedarf von selbst.
- `hand('r', ziel)` führt die Handfläche an einen Punkt; `an='werkzeug_r'` klebt sie an einen Knochen.
  Nach dem Rechnen `handfehler` ansehen: größer als 0,001 heißt, das Ziel ist außer Reichweite.

## Anschauen: `schau.mjs`

```bash
node tools/modelle/schau.mjs datei.glb zielordner [--nur rundum,nah,bogen,spiel,film] [--bewegung gehen]
     [--alt arbeiter|infanterie|musketier|reiter|kanonier|schaf|schwein|hirsch] [--haus haus-1]
     [--farbe '#a8322a'] [--pose stehen] [--sekunden 4]
```

`rundum` = 8 Ansichten · `nah` = Kopf und Oberkörper · `bogen` = 8 Bilder je Bewegung (Seite und schräg) ·
`spiel` = Spielkamera mit Haus, dazu Vergleich mit der alten Figur · `film` = kurzer MP4 je Bewegung (der Boden läuft mit).
Licht, Wiese und alte Figuren kommen direkt aus `src/render/`. Liegt `<id>-fern.glb` daneben, wird sie mitgezeigt.

## Besitzerfarbe (nur Soldaten)

`ausgabe.besitzermaske(ob, werte)`: 1 = wird eingefärbt, 0 = bleibt. Stoff dort hell und neutral backen.
**Achtung:** Die Maske steckt in der Punktfarbe. Ohne `besitzerfarbe.ts` zeichnet three.js alles mit 0 schwarz.

## Was wir gelernt haben

- **Dünner Stoff:** Die leichte Fassung bleibt EINE Lage mit doppelseitigem Material. Zwei Lagen durchstoßen sich (Löcher).
- **Grobe Hindernisse beim Stofffall** (etwa 3 000 Flächen) reichen und sparen viel Zeit.
- **Kopf:** erst `voxel`, dann verkleinern – sonst reißen Mundhöhle und Augen auf. Mit `wichtig` bleibt das Gesicht feiner.
- **Haut unter Kleidung löschen,** sonst sticht sie beim Gehen durch.
- **Farben:** Im Spiel-Licht wirkt alles heller und blasser. `backen` gleicht das aus (`hell`, `satt`).
- **Falten im Relief:** kleiner als etwa 2 Bildpunkte sieht man nicht; Stoffmuster lieber etwas zu groß.
- **Schatten im Spiel** liegt etwa 0,1 Felder neben den Füßen (Einstellung `bias` in `scene.ts`); dadurch wirken Figuren in der
  Spielansicht leicht schwebend. Das liegt nicht am Modell.

## Proben

`probe_basis` (Grundkörper, Gelenke) · `probe_material` (alle Materialien) · `probe_stoff` (Tuch: Fall → Backen → GLB) ·
`probe_mensch` (ganzer Weg mit Gehen und Stehen, nah und fern) · `probe_vierbeiner` (Tierskelett und Schritt).
Die Proben zeigen nur, dass die Werkzeuge funktionieren – sie sind keine fertigen Figuren.

## Menschen (`mensch/`)

`$BLENDER_PY tools/modelle/mensch/bauen.py [arbeiter] [soldat]` baut alles neu (vorher `FIGUREN_LAGER=<ordner>` setzen, außerhalb des Projekts).
Mit `ab=backen` oder `ab=figur` geht es schneller, wenn nur Farben oder Bewegungen geändert wurden.

- **Aufbau:** `koerper.py` (Körper, 32 Knochen) → `arbeiter.py` / `soldat.py` (Kleidung, Gerät) → `kopf.py` → `leicht.py` mit `teile.py`
  (leichte Teile, Gewichte, Backen) → `bewegungen.py` → `figur.py` (Ausgabe und Prüfung).
- **Treffer:** In der JSON-Datei stehen bei `hacken` und `angreifen` `treffer` (Sekunden) und `trefferpunkt` (x, y, z im Maß des Modells).
  Beim Hacken steht der Baum so, dass sein Stamm an diesem Punkt liegt.
- **Axt und Stamm** (`axt`, `last`) sind eigene Teile; `teile` in der JSON-Datei sagt, bei welcher Bewegung sie zu sehen sind.
- **Ärmel, Harnisch, Hut und Helm** haben eine von Hand gelegte leichte Form (Ringe und Reihen statt automatischem Verkleinern):
  `arbeiter.aermel`, `soldat.koller_arme`, `soldat.harnisch_licht`, `werk.ringnetz`. Jeder Ring ist als Ganzes gewichtet
  (`teile.aermel_gewichte`, `teile.kollerarm_gewichte`) – deshalb reißt an Armloch und Achsel nichts auf, auch nicht beim Ausholen.
- **Pumphose am Knie:** `teile.hose_gewichte` beugt den Saum als ganzen Ring (`KNIE_SAUM`), der innere Trichter geht mit dem Stiefel mit.
- **Saumlinien:** `saum=` oder `kante=` in `teile.py` legt die Randpunkte auf eine glatte Linie (`leicht.saum_glatt`).
- **Eingebrannte Schatten:** Was schwingt (Arme, Hände, Scheide, Axt, Schwert), wirft keinen festen Schatten auf andere Teile;
  `umgebung=[…]` in `teile.py` nennt die Nachbarn, die es dürfen.
- **Videos:** `schau.mjs` braucht ffmpeg; findet das normale Python keins, vorher `FFMPEG=<pfad>` setzen.
- **Umschalten auf die Fern-Fassung** erst ab etwa Kameraabstand 18, vorher sieht man die gröberen Gesichter.
- **Relief:** `ausgabe.RELIEF_SAUBER = True` sorgt dafür, dass auch nach dem Packen kein Bildpunkt nach innen zeigt.

## Dorf der Ureinwohner (`dorf/`)

Gebäude statt Figuren, deshalb ein eigener Weg: **ein** Oberflächenbild für alles, darauf leichte Körper.

```bash
$BLENDER_PY tools/modelle/dorf/bauen.py <ordner> [bilder] [rechnen] [nur=huette-a,boot] [grob]
PAKETE=<ordner mit npm-paketen> node tools/modelle/dorf/packen.mjs <ordner>/dorf-roh.glb public/models/dorf.glb
node tools/modelle/dorf/schau.mjs public/models/dorf.glb <bild.png> [huette-a,boot] [--winkel=35,215] [--steil=38]
```

- `streifen.py`: das Oberflächenbild (1024 × 2048), je Material ein waagerechter Streifen, der seitlich nahtlos weiterläuft. Schilfdach, Flechtwand und Rutenwand sind erst feine Körper aus Zehntausenden Halmen und Streifen (zusammen über 500 000 Flächen) und werden daraus gebacken (`bilder`, etwa 7 Minuten, Ergebnis `fein.npz`); Holz, Schnitzwerk, Ton, Korb, Netz sind gerechnet (`rechnen`, Sekunden).
- `netzbau.py`: Bausteine (Rundholz, Seil, Brett, Tafel, Drehkörper, Dachlagen mit ausgeschnittenen Fransen, lose Halme), Schatten in den Ecken als Punktfarben, Ausgabe als eine Datei mit einem Teil je Modell.
- `modelle.py`: die vier Häuser und sechs Teile (Feuerstelle, Sitzplatz, Boot, Netzgestell, Fischgestell, Speicher). Vorderseite −y, Boden z = 0.
- Neue Teile: Funktion in `modelle.py`, in `MODELLE` oder `TEILE` eintragen; Häuser zusätzlich in `public/models/manifest.json` (`knoten`, `size` = größte Breite ÷ 0,96, `hoehe`).

## Gebäude der Siedler (`bauten/`)

Wie das Dorf, aber die Bilder liegen in **einer** gemeinsamen Datei für alle Gebäude; jede Gebäude-Datei enthält nur die Form.

```bash
$BLENDER_PY tools/modelle/bauten/bauen.py <ordner> [bilder[=ziegel,fels]] [nur=weberei,markt] [grob]
node tools/modelle/bauten/schau.mjs <bild.png> weberei markt --ordner=<ordner>/roh [--winkel=35,215] [--steil=35] [--nah=1.75] [--reihe]
PAKETE=<ordner mit npm-paketen> node tools/modelle/bauten/einbauen.mjs <ordner> [weberei …]
```

- `oberflaechen.py`: die gemeinsamen Streifen (1024 × 4096, 512 Bildpunkte je Feld): Bruchstein, Quader, Putz, Backstein, Balken, Bretter, Ziegel, Schindeln, Pflaster, Fels, Tuch, Eisen, Fell, Fleisch, Erz, Gold, Wasser, Fenster, Türen und mehr. Alles gerechnet (etwa 20 Sekunden). Der Platz ist voll; Neues über Punktfarben auf `glatt`, `tuch`, `bretter`.
- `baukasten.py` (`Werk`): `wand` mit Öffnungen, `fachwerk`, `giebel`, `ecke`, `satteldach`, `pultdach`, `schornstein` (merkt sich den Rauchpunkt), `fenster`, `tuer`, `bretterwand`, `felswand`, `brocken`, `steinblock`, `plane`, `tuchbahn`, `fass`, `kiste`, `sack`, `korb`, `rad`, `leiter`, `handkarren`, `gras`, `umriss` (ausgesägtes Brett), `wimpelmast` (dort hängt die Fahne in Besitzerfarbe).
- Ebenfalls in `baukasten.py`: `walmdach` (auch mit gekappten Giebeln), `kegeldach`, `bogenwand` (Bogengang), `blank` (blankes Metall mit gemaltem Glanz) und Dächer aus Stroh (`art='stroh'`). Punktfarbe + 4 (`GLUT`) heißt: glüht, bekommt keinen Schatten und keinen Schmutz.
- `werkstaetten.py`: Schmieden, Büchsenmacher, Schneiderei, Goldschmied, Rumbrennerei und Badehaus, dazu Zubehör (Amboss, Werkzeug, Schwert, Muskete, Kleiderpuppe, Pokal, liegendes Fass, runde Kamine, Hecke).
- `plantagen.py`: Gewürz-, Kakao- und Baumwollplantage, dazu Pflanzen und Ware (`blatt`, `palme`, `banane`, `kakaobaum`, `ausgebreitet` und `matte` für Trockengut, `offener_sack`, `flausch` und `wollballen` für Baumwolle, `stulpwand` für überlappende Bretter, `zaun`, `gelaender`, `treppe`, `gaube`, `ladewagen`, `waage`).
- `oeffentlich.py`: Feuerwehr, Arzt, Galgen und Denkmal, dazu Zubehör (`eimer`, `schlauchrolle`, `handspritze`, `laterne`, `moerser`, `beet`, `bienenkorb`, `rabe`, `kranz`, `standbild`).
- `standbild.mjs`: friert eine Figur aus `public/models/figuren` in einer Haltung ein (`node tools/modelle/bauten/standbild.mjs public/models/figuren/arbeiter.glb tools/modelle/bauten/standbild-siedler.json stehen 0 last_1`); das Ergebnis ist die Vorlage für das Bronzebild auf dem Denkmal.
- Ohne `wimpelmast` setzt das Spiel selbst einen Mast auf die höchste Stelle – beim Denkmal wäre das der Hut. Darum bekommt jedes Gebäude einen.
- `modelle.py`: ein Gebäude je Funktion, eingetragen in `MODELLE`; Grundstücke größer als 2 × 2 in `FELDER`. Höchstens etwa 30 000 Dreiecke. Vorderseite −y, Boden z = 0, ein Feld = 1, ein Mensch ist 0,5 hoch; Mauern reichen bis −0,45 (das Spiel ebnet den Bauplatz ein, `setKerben` in `src/render/terrain.ts`). Was über das Grundstück ragt, wird beim Bauen gleichmäßig verkleinert.
- Raucht der Betrieb, muss seine Art in `SMOKE_STYLE` (`src/render/citysigns.ts`) stehen.

## Schaf (`schaf/`)

`$BLENDER_PY tools/modelle/schaf/bauen.py <arbeitsordner>` baut alles; einzelne Stufen anhängen, um Zeit zu sparen
(`fein leicht backen fern bewegung`, dazu `gewichte`). Danach liegen `schaf.glb`, `schaf-fern.glb`, `schaf.json` bereit.

- **Farbvarianten** ohne neue Bilder: `schaf.json` nennt unter `varianten` je eine Farbe für Vlies und Haut (Kopf, Beine) und
  wie häufig sie in der Herde vorkommt. `schaf/schaffarben.ts` stellt ein Material darauf ein (Maske = vierter Wert von `COLOR_0`).
  Ansehen: `schau.mjs … --variante dunkelkopf`.
- **Grasen** lässt sich beliebig verlängern: zwischen `unten_von` und `unten_bis` (Anteil der Dauer) wiederholen.
- **Liegen** in drei Teilen: `hinlegen` → `ruhen` (Schleife) → `aufstehen`; Anfang und Ende passen nahtlos zu `stehen`.
- **Umriss der Wolle:** Rund um den Bauch läuft ein zusammenhängender Saum aus Locken, dazu ein paar einzelne Locken an Stirn,
  Scheitel, Rücken und Schwanzspitze. Es sind Blätter mit ausgeschnittenem Rand; das Material steht darum auf „ausschneiden“
  (`alphaMode MASK`, Grenze 0,5; in three.js `alphaTest`) – kein Sortieren nötig. Die Fern-Fassung hat keine Locken.
- **Schwanz:** eigenes Wollrohr (`SCHWANZ` in `koerper.py`), hängt ganz am Knochen `schwanz`; Ausschlag über `schwanz=` in `bewegungen.py`.
- **Punktfarbe `COLOR_0`:** Farbe = Tönung von Saum und Locken (sonst weiß), vierter Wert = Maske: 1,0 Vlies, 0,6 Haut.
- **`schaffarben.ts` auch für die helle Variante benutzen:** Es macht außerdem Schatten auf dem Tier weicher (Wolle streut Licht).
- **Bilder nur für die linke Hälfte:** Rechts werden sie gespiegelt, dadurch sind sie doppelt so scharf. Damit das nicht auffällt,
  haben Kopfwolle, Kehle, Brust, Rücken und Kruppe entlang der Mitte links und rechts eigene Bilder (`_mittelstreifen`), und die
  Form ist danach auf beiden Seiten verschieden verbeult.
- **Blinzeln** über die Knochen `lid_l` / `lid_r` (steckt schon in allen Bewegungen): Rund ums Auge liegen im Kopfnetz drei Ringe
  (Lidkante, Lidfalte, Augenbogen), fest mit der Kopfhaut verbunden – es kann nichts aufreißen. Der Augapfel ist ein eigenes Teil
  dahinter. `LID_WINKEL` und `LID_HUB` stehen in `schaf/haut.py`, Form und Neigung der Lidspalte in `koerper.py` (`LID_O`, `LID_U`, `LID_NEIG`).
- **Farben schnell nachstellen:** `SCHAF_ROH=1` vor dem Aufruf nimmt die gebackenen Rohbilder vom letzten Mal und mischt nur Farbe,
  Schatten und Relief neu (Stufe `backen`; nur gültig, solange `leicht` nicht neu lief).
- **Größe im Spiel:** `massstab` in `schaf.json` (0,55; etwas größer als lebensecht, damit man es auf dem Handy gut erkennt).
