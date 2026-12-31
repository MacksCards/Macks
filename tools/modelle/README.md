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
     [--farbe '#a8322a'] [--pose stehen] [--sekunden 4] [--reittier ja]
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
- **Schatten im Spiel** setzt direkt an den Füßen an; dünne Beine verschwimmen darin, deshalb legt das Spiel zusätzlich einen weichen Fleck
  unter jede Figur (`fuss` je Art in `src/render/figuren.ts`, bei neuen Tieren und Fahrzeugen dort eintragen).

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

## Leute des Alltags und ihre Fahrzeuge (`mensch/alltag.py`, `fahrzeuge/`)

Karrenzieher, Jäger und Fischer haben Körper und Skelett des Arbeiters, aber eigenes Gesicht, eigene Kleidung und eigene Bewegungen.

- **Bauen:** `cd tools/modelle/mensch; $BLENDER_PY alltag.py karrenzieher|jaeger|fischer [stufen] [ziel=<ordner>]`.
  Stufen: `koerper kleider kopf form fern backen backen_fern figur` (ohne Angabe: alle). `kleider:umhang+muetze` baut nur diese Stücke,
  `backen nur=hut+kopf` backt nur diese Teile, `probe` backt schnell und grob. Das Lager braucht die Vorlagen von Arbeiter und Soldat.
- **Dateien:** je Figur eine (`karrenzieher.py`, `jaeger.py`, `fischer.py`: Stoffe, Schnitt, Teileliste, Bewegungen, Angaben für die JSON-Datei);
  gemeinsam sind `alltag_kleider.py` (Kittel, Rock, Seil, Strick, Hüte), `alltag_kopf.py` (Gesichter, Bärte), `alltag_netz.py` (Netze, Fische)
  und `alltag_bewegung.py`.
- **Freie Teile:** `alltag_bewegung.Frei` bewegt einzelne Knochen frei im Raum (Bolzen, Wurfnetz, Fang, Leine) und lässt Teile wachsen oder
  verschwinden. Der Umhang hängt über `haengend(…)` immer lotrecht von den Schultern, auch wenn der Jäger sich duckt.
- **Ein- und ausschalten:** `teile` in der JSON-Datei sagt, bei welcher Bewegung ein Zusatzteil zu sehen ist (Jäger: `armbrust`, `bolzen`, `reh`;
  Fischer: `buendel`, `wurfnetz`, `leine`, `fang`). Deshalb darf der Jäger etwas mehr Dreiecke haben (`grenze_dreiecke`): nie ist alles zugleich zu sehen.
- **Treffer:** `zielen_schiessen` (Bolzen löst sich) und `netz_werfen` (Netz berührt das Wasser) tragen `treffer` und `trefferpunkt`.
- **Ärmel und Rumpf sind ein Stück** (`alltag_naht.py`): Zwei getrennte Netze klaffen oder stechen an der Achsel, sobald der Arm sich hebt.
  `oberteil_teil` baut deshalb Rumpf und Ärmel einzeln leicht, näht sie mit `annaehen` zusammen, rundet die Schulter (`kappe_rund`) und
  verteilt die Gewichte weich über die Naht. Strickbünde entstehen als drei saubere Ringe (`_bund_neu`).
- **Schritt der Hose:** `alltag_kleider.schritt_glatt` macht aus der engen Falte im Schritt einen ruhigen Sattel, `nur_loecher` schließt kleine Lücken.
- **Backen mit abgespreizten Armen** (`oeffnen`): Sonst trifft der Suchstrahl in Achsel und Armbeuge den falschen Stoff. Wo die feine Form in sich
  gefaltet ist, liegt eine glatte Lage gleichen Stoffs darüber (`unterlegen`); `bild_ruhig` heilt danach Bildpunkte, die nur die Rückseite des Stoffs
  getroffen haben (sonst schwarze Flecken).
- Fischerboot: Der Suchabstand beim Übertragen (`kaefig`) muss größer sein als die Wölbung der feinen Planke (bis 9 mm), sonst brennen sich die
  Spanten von innen als dunkle Flecken in die Außenhaut.
- **Stufe `posen`** (nach `form`): spielt alle Bewegungen durch und drückt untere Kleidung dort nach innen, wo sie durch die obere sticht (`POSEN` je Figur).
- **Neue Haken in `leicht.py`** (nur wirksam, wenn ein Teil sie nennt): `annaehen`, `oeffnen`, `saum_gleich`.
- **Jäger:** `gehen` ist das ruhige Gehen ohne Beute, `tragen` das mit dem Reh auf den Schultern.
- **Karren und Boot:** `cd tools/modelle/fahrzeuge; $BLENDER_PY karren.py ziel=<ordner>` und `fischerboot.py ziel=<ordner>`
  (`nurbild bild=<datei>` zeigt nur die feine Vorlage). `holzbau.py` baut Balken und Bretter mit Maserung, Nägeln und abgenutzten Kanten.
- **Passt zusammen:** `fahrzeuge/masse.py` ist die eine Quelle für alles Gemeinsame – Höhe der Deichselgriffe, Radumfang und Schrittlänge, Ruderbank,
  Riemenschlag. Wer dort etwas ändert, baut Mensch **und** Fahrzeug neu.
  - Karren: steht `versatz` hinter dem Karrenzieher; zu `ziehen` gehört `rollen_schwer`, zu `ziehen_leer` gehört `rollen` (die Räder drehen sich genau so
    weit, wie der Mann geht), zu `stehen` gehört `stehen`. Ladung (`saecke`, `kiste`, `fass`, `staemme`, `steine`): immer höchstens eine zeigen, sie füllt die ganze Pritsche.
  - Boot: der Fischer sitzt bei `plaetze` auf der Bank; `rudern` läuft bei beiden im selben Takt (gleich lang, gleichzeitig starten). Beim Netzwerfen
    und Einholen spielt das Boot `treiben` (Riemen eingezogen). `wasser` nennt die Höhe des Wasserspiegels am Rumpf.
  - In `stehen` ruht der Karren auf seinen Stützen; der Karrenzieher steht dann frei davor und hält ihn nicht.
- **Ladungen in der Fern-Fassung:** Alle Ladungen liegen am selben Platz, zu sehen ist immer nur eine. Beim Backen darf deshalb auf jede nur der
  Karren Schatten werfen (`schatten_von` in `lib/backen.py`), sonst werden Pritsche und Ladung fast schwarz. Das Protokoll nennt den Mittelwert des
  Schattenbilds: nah und fern etwa gleich (rund 0,7).
- **Nur Bewegungen oder Fern-Fassung neu:** `karren.py fertig` und `fischerboot.py fertig` nehmen die vorhandenen Nah-Bilder aus dem Lager (rund 1 Minute).
- **Kniffe:** `drehmitte` (in `bewegungen.py`) legt fest, um welche Mitte sich der Unterarm dreht, damit er nicht umklappt. `unsichtbar(f, von, bis)` hält ein
  verstecktes Teil still, solange es nicht zu sehen ist. `fern_nach` rückt Teile der Fern-Fassung nach (der Umhang ist dort ein eigenes grobes Teil, `umhang_weit`; mit der Haut verschmolzen bekäme das dünne Tuch Löcher). `rollt=True` sagt dem
  Prüfer, dass sich hier ein Rad dreht und kein Fuß aufsetzt.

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

## Piratennest (`nest/`)

Gleicher Weg wie beim Dorf: ein Oberflächenbild, darauf leichte Körper. Benutzt `netzbau.py`, `packen.mjs` und `schau.mjs` aus `dorf/`.

```bash
$BLENDER_PY tools/modelle/nest/bauen.py <ordner> [bilder] [nur=haupt,turm] [grob] [ziel=<datei.glb>]
PAKETE=<ordner mit npm-paketen> node tools/modelle/dorf/packen.mjs <ordner>/nest-roh.glb public/models/nest.glb 12
node tools/modelle/dorf/schau.mjs public/models/nest.glb <bild.png> [haupt,wrack] [--winkel=35,215] [--steil=30]
```

- `streifen.py`: das Oberflächenbild (1024 × 2048), ganz gerechnet, ohne Backen (`bilder`, Sekunden): Planken, Bohlen, Schindeln, Rundholz, Segeltuch mit Flicken, Netz, Eisen, Stein, dazu Flagge und Wimpel mit dem Zeichen. Ändert sich ihre Lage im Bild, auch `TUCH` in `src/render/nest.ts` anpassen.
- `teile.py`: Bausteine (`NestBau`): Fass, Kiste, Sack, Kanone, Laterne, Taurolle, Flasche, Plankenwand, Schindeldach, Tuch.
- `modelle.py`: fünf Gebäude und zehn Teile. Vorderseite −y (beim Boot zeigt der Bug nach −x, beim Wrack nach +x), Boden z = 0. Pfähle und Wände reichen 0,3 bis 0,6 tiefer, damit am Hang und am Ufer nichts schwebt.
- Die `12` beim Packen ist die Genauigkeit der Punkte (sonst 14): spart Platz, kein Unterschied zu sehen.
- Ändert sich der Umriss eines Teils, `GRUNDRISS` in `src/render/dorfplan.ts` nachziehen (`bauen.py` gibt die Maße aus), sonst stehen Dinge ineinander. Bei Gebäuden zusätzlich `size`, `fahne`, `rauch` in `public/models/manifest.json`.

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

## Musketier, Kanonier und Geschütz (`mensch/schuetzen.py`, `kanone/`)

Beide Schützen haben Körper, Skelett und Werkzeuge vom Schwertkämpfer, aber eigenes Gesicht, eigene Kleidung und eigenes Gerät.
Vorher müssen im Lager (`FIGUREN_LAGER`) die Teile von Holzfäller und Schwertkämpfer liegen (`bauen.py … bis=fein`).

```bash
cd tools/modelle/mensch
$BLENDER_PY schuetzen.py musketier                      # alles, etwa 25 Minuten auf einem Kern
$BLENDER_PY schuetzen.py kanonier kleider:weste+binde   # nur einzelne Kleidungsstücke neu
$BLENDER_PY schuetzen.py kanonier figur ziel=<ordner>   # nur Bewegungen und Ausgabe neu (unter 1 Minute)
cd ../kanone && $BLENDER_PY bauen.py [fein] [leicht] [backen] [figur]     # Ausgabeordner: ZIEL=<ordner>
```

- **Dateien:** `musketier.py`, `kanonier.py` (Kleidung und Teileliste), `schuetzen_kleider.py` (gemeinsame Schnitte: Leibbinde, Seil,
  Knöpfe …), `schuetzen_bewegungen.py` (alle Bewegungen), `kanone/form.py` (Geschütz fein), `kanone/bauen.py` (leicht, backen, bewegen).
- **Besitzerfarbe:** Musketier Hutfeder, Leibbinde, Hose · Kanonier Kopftuch, Leibbinde. In der Fern-Fassung trennt `fernmaske`
  die Hose an der Farbgrenze ab, damit nichts auf Strümpfe und Wams überläuft.
- **Schuss:** `treffer` ist der Augenblick des Schusses in Sekunden. `muendung` steht in `musketier.json` bei `schiessen` und in
  `kanone.json` (Maß des Modells). Zusätzlich gibt es Ankerknochen: `muendung` (Muskete, Rohr), `glut` (Luntenstock).
- **Kanonier und Geschütz sind zwei Modelle.** `kanonier.json` nennt unter `geschuetz` je Bewegung, wo das Geschütz neben der Figur
  steht, und unter `passend`, welche Bewegung des Geschützes dazu läuft (`gehen` → `rollen`, `laden_feuern` → `rueckstoss`).
  `laden_feuern` und `rueckstoss` dauern gleich lang (4,5 s) und schießen im selben Augenblick (0,5 s).
- **Kanonier ohne Geschütz:** `marsch` (Ladestock als Wanderstab). `gehen` und `laufen` schieben das Geschütz. Er feuert neben dem Rad stehend
  (`KANONE['stehen']` in `schuetzen_bewegungen.py`; Abstand nie von Hand im Spiel setzen, sondern aus `geschuetz` lesen).
- **Werkzeug loslassen:** `b.werkzeug_steht('l', von, bis)` lässt es genau dort stehen, wo es war (der Luntenstock steckt beim Laden im Boden).
  Ein Werkzeug durch die Hand gleiten lassen (Muskete beim Laden): `werkzeug_r` in `b.zusatz` längs des Stiels verschieben.
- **Räder:** `rollen` hat `weg` = eine Radumdrehung; Tempo im Spiel danach richten, dann rutscht nichts.
- **Hut fällt ab:** Beim `fallen` löst sich der Hut (Knochen `hut`) vom Kopf; darunter sitzt deshalb vollständiges Haar.
- **`luft` in der JSON-Datei** heißt: Rutschen und Schweben werden für diese Bewegung nicht bewertet (Sturz, Rennen, rollende Räder).
- **Fläschchen am Riemen** nur dort anbringen, wo sie frei hängen: Was halb in der Leibbinde steckt, sieht wie ein Splitter aus.

## Reiter (`mensch/reiter.py`, `mensch/reiter_bewegungen.py`)

Der Kavallerist ist eine eigene Figur ohne Pferd: `$BLENDER_PY schuetzen.py reiter` (Ablauf wie Musketier). Das Pferd ist `pferd.glb`.

- **Zusammensetzen:** `reiter.glb` und `pferd.glb` an denselben Ort, gleiche Drehung, gleicher `massstab`, die gleichnamige Bewegung bei beiden
  zur selben Zeit starten. Der Sattel ist schon eingerechnet, nichts anhängen oder verschieben. `reiter.json` → `reittier` nennt die Datei und
  welche Steigbügel zu zeigen sind.
- **Bewegungen** (Namen, Dauer und Bildzahl vom Pferd): `stehen`, `gehen`, `traben`, `galoppieren` (Säbel vorgestreckt), `angreifen` (Hieb nach
  rechts vorn; `treffer` und `trefferpunkt`), `aufbaeumen`, `fallen` (das Pferd bricht nach links zusammen, er liegt daneben).
- **Nach jeder Änderung an Sattel oder Gang des Pferdes** `$BLENDER_PY schuetzen.py reiter figur` laufen lassen (liest `pferd.json`, andere Datei
  über `PFERD_JSON`).
- **Haltungen sind zum Sattel angegeben** (Klasse `Ritt`): Hüfte im Sattel, Fußballen im Bügel, linke Faust am Zügel. `frei` löst ihn beim Sturz,
  `auf_boden` legt Scheide und Feder auf den Boden, `pol_arm` lässt den Ellbogen wandern.
- **Hieb:** Die Klinge kreist in einer Ebene rechts neben dem Pferd (`hiebebene`), so trifft sie nie Hals oder Ohren.
- **Anschauen mit Pferd:** `node schau.mjs …/reiter.glb <ordner> --reittier ja [--variante rappe]`.

## Pferd, Schwein, Rotwild (`tiere/`)

`$BLENDER_PY tools/modelle/tiere/bauen.py <pferd|schwein|hirsch> <arbeitsordner>` baut alles; einzelne Stufen anhängen
(`fein ansehen leicht backen fern gewichte bewegung`). Der Arbeitsordner behält jede Stufe, auch fertige Formen (`lager/`).

- **Aufbau je Tier:** `<tier>.py` = Form in cm (Spanten für Leib und Schädel, Muskelstränge, Beine mit Sehnen), `<tier>_fein.py` = Fell,
  Farben, Haare, `<tier>_leicht.py` = leichte Teile, Gewichte, Angaben fürs Spiel, `<tier>_gang.py` = Bewegungen.
- **Gemeinsam:** `formbau.py` (Spanten, Stränge, Ohren, Zwischenlager), `malen.py` und `stoffe.py` (Bemalung, Stoffe), `paarhufer.py` (Klauen),
  `leichtbau.py` (leichte Haut, Lider, Skelett, Gewichte), `gangwerk.py` (Beine, Tritte, Atem, Blinzeln, Kopf auf Bodenhöhe).
- **Vorschau der Rohform:** `sehen.py <tier> <ordner> [cm] [ganz|kopf|beine]`.
- **Farbvarianten:** `varianten` in der JSON-Datei; `tiere/tierfarben.ts` stellt ein Material darauf ein (`farbkanaele: "tier"`).
  `COLOR_0`: Rot = Besitzerfarbe (Satteldecke), Grün = Fell, Blau = Langhaar und dunkle Abzeichen. Blau-Kanal des Rauheitsbilds = bleibt wie
  gebacken (Augen, Hufe, Leder, Blesse). Schwein: Deckkraft 0,6 = Fleck, 1 = Grundfarbe. Ohne `tierfarben.ts` zeichnet three.js grelle Farben!
- **Mähne, Schopf, Schweif, Borstenkamm** haben ausgeschnittene Ränder (`alphaMode MASK`, Grenze 0,5) – kein Sortieren nötig.
- **Reiter:** `pferd.json` → `sattel`: Sitzpunkt, Steigbügel, Zügelpunkt in Ruhelage und je Bewegung `punkt` (x, y, z), `drehung` (Quaternion) und
  `neigung` (Grad, + = vorn tiefer) für jedes Bild (30 je Sekunde), in den Achsen der GLB-Datei. Alles hängt am Knochen `ruecken`:
  Wer den Reiter dort anhängt, braucht die Bahn nicht. `galoppieren` passt genau zu 2,4 Feldern je Sekunde.
- **Steigbügel gibt es zweimal** als eigene Teile am Knochen `ruecken`: `buegel` (ohne Reiter, hängt senkrecht am Leib) und `buegel_reiter`
  (vom Fuß ausgestellt, Trittfläche bei `sattel.buegel_links/rechts`). Es ist immer nur eins zu sehen: Mit Reiter `buegel` ausblenden und
  `buegel_reiter` zeigen (steht in `pferd.json` unter `mit_reiter`; `teile` beschreibt das Pferd ohne Reiter). Die Fern-Fassung hat keine Bügel.
- **Was auf der Haut liegt** (Gurt, Rand der Decke) wird aus der *leichten* Haut abgeleitet und bekommt genau deren Gewichte
  (`skelett.uebertragen`), sonst sticht der Bauch bei jedem Schritt durch.
- **Hirsch und Hirschkuh** haben denselben Körper und dieselben Bilder; das Geweih ist ein eigenes Teil (`geweih`, in der Fern-Fassung fest dabei).
  Die Hirschkuh bekommt vor der Ausgabe einen schlankeren Hals (`form` in `hirsch_leicht.py`), helleres Fell und einen kleineren `massstab`.
- **Hängeohren** liegen dicht am Gesicht: `OHR_EIGEN = True` backt sie getrennt, sonst klebt ihr Bild neben dem Auge.
- **Lange Haare** (Schweif): Rohr innen, gebogene Blätter außen (Fern-Fassung: nur das Rohr mit ausgefranstem Ende); `HAAR_WEIT` begrenzt die Suchtiefe beim Backen, damit Lücken Lücken bleiben.
- **Schwein liegt** in drei Teilen: `hinlegen` → `liegen` (Schleife) → `aufstehen`; `wuehlen` und `aesen` lassen sich beliebig wiederholen.
- **Gelernt:** `WEICH['kopf_tief']` setzen, sonst hängt die Brust am Unterkiefer und schlägt beim Äsen nach hinten. Haarwände bekommen mit
  `NORMALEN` die Helligkeit der Haut darunter (sonst dunkle Linie auf dem Rücken). Nach `fein` immer erst `leicht`, dann `backen`.
  Reichen die Beine nicht bis zum Boden, senkt sich das Becken von selbst („Becken gesenkt“ im Protokoll) – dann Schrittweite kürzen.
