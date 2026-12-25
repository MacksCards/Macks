# Grafik – wie das Spiel schön wird

Ziel (Regel 2 + 6 in CLAUDE.md): realistischer, detailreicher Look wie die modernen Anno-Teile, schöner als das Original von 1602.

## Arbeitsteilung
| Was | Wer / womit |
|---|---|
| Neue Modelle: Menschen, Soldaten, Tiere, die 16 fehlenden Gebäude | **Claude selbst** in Blender (Werkbank `tools/modelle/`, Ablauf in `tools/modelle/README.md`): fein modellieren, leichte Fassung fürs Handy, Oberflächen übertragen, Skelett, Bewegungen, Prüfer, Bilder im Spiel-Licht |
| Vorhandene Gebäude- und Schiffsmodelle | vom KI-Dienst **Meshy** (gekündigt am 23.12.2026, Regel 20) – sie bleiben im Spiel, es kommen keine neuen dazu |
| Insel, Berge, Strand, Gras, Wege, Wasser, Wellen, Himmel, Licht, Schatten, Wind, Rauch | Claude per Programm (`src/render/terrain.ts`, `water.ts`, `border.ts`, `vegetation.ts`, `scene.ts`) |
| Platzhalter, solange ein Modell fehlt | einfache Modelle aus Code (`src/render/models/`) |

## Oberflächen (Boden, Wege, Wasser, Gebietsgrenze) – Stand 02.11.2026
Alles selbst im Programm erzeugt, keine fremden Bilder.
- **Gras** (`terrain.ts`): satte und gelbliche Bereiche, trockene Flecken, Kleeinseln, kleine Erdstellen und feine Halme; eine kleine Unebenheit lässt das Licht auf Halmen, Sand und Steinen spielen (ohne zusätzliche Dreiecke). Feine Muster verblassen mit der Entfernung, damit nichts flimmert.
- **Wege** (`terrain.ts`): werden in den Boden gemalt statt als flache Kästen draufgelegt. Erdwege mit zwei Fahrspuren (biegen in Kurven mit ab), Grasstreifen in der Mitte, ausgefranstem Rand mit niedergetretenem Gras.
  - **Pflaster** (seit 01.11.2026 abends, überarbeitet 02.11.2026) ist Kopfsteinpflaster: Reihen **quer** zur Fahrtrichtung, jede Reihe gegen die vorige versetzt, Steine unterschiedlich lang, leicht gerundet und gewölbt, grau/beige/bräunlich, **schmale** dunkle Fugen (stellenweise Moos), Schmutz zum Rand hin, in der Mitte etwas abgelaufen. Das Muster steht je Feld im Wegebild: Reihen für waagerechte oder senkrechte Wege (Kreuzungen, Einmündungen und breite Wege/Plätze nach der längeren Richtung – die Hauptstraße läuft durch), in echten Kurven ein Fächer um die Innenecke (ganz innen ein runder Stein und ein Ring mit wenigen Reihen, damit nicht viele spitze Keile in einem Punkt zusammenlaufen); die abgerundete Innenecke einer Kreuzung oder Einmündung gehört ganz zu einem der beiden Nachbarwege, zum anderen läuft eine gerade Fuge an der Feldkante (vorher wurde sie schräg geteilt, das gab dreieckige Steinscherben). Wo zwei Muster aneinanderstoßen, endet jeder Stein genau an der Feldkante, und die Reihengrenze dort bleibt gerade, sodass sie genau auf die Reihen des Nachbarfelds trifft – keine Naht läuft quer durch einen Stein. Zum Rand hin werden die Steine nach und nach kleiner und verschwinden einzeln (jeder unterschiedlich schnell) in festgetretener Erde, die weich ins Gras oder in den Sand übergeht: keine Kante, keine dunkle Matte. Aus der Ferne werden die Fugen heller und schließlich nur noch die Mischfarbe gezeichnet, damit nichts flimmert. Vorher (01.11. abends) endete das Pflaster mit einer harten, gezackten Kante mit hellen Kerben, und die Fugen waren breit; ganz zu Anfang war es ein gleichmäßiges Raster heller Quadrate.
  - **Wege am Wasser:** Wo der Strand zum Wasser hin abfällt, wird ein Weg schmaler und läuft rund aus, bevor er das Wasser erreicht (vorher wurde er an der Wasserlinie hart abgeschnitten, dadurch lagen Pflasterflecken auf dem Sand). Ein einzelnes Wegfeld oder ein Wegstück aus 2–3 Feldern auf einer schmalen Landzunge bleibt natürlich ein kleines Stück Weg.
- **Wasser** (`water.ts`): Farbe nach echter Tiefe des Meeresbodens (an der Küste hell türkis und durchsichtig, draußen tief dunkelblau), feine bewegte Wellen in mehreren Größen (ein kleines, nahtloses Wellenmuster, auf dem Handy billig). Dazu: **Himmelsspiegelung** je nach Blickwinkel (flach betrachtet spiegelt das Wasser mehr Himmel, von oben sieht man tiefer hinein), **Sonnenfunken** (viele kleine Glitzerpunkte auf den Wellen statt einer grellen Fläche), im flachen Wasser ein **Lichtnetz** am Grund (das helle, wabenartige Muster, das die Sonne durch die Wellen auf den Sand wirft) und ein weicher, ausgefranster **Schaumsaum** am Strand, der vor- und zurückläuft.
- **Gebietsgrenze** (`border.ts`): feine gestrichelte Linie wie auf einer Landkarte – Striche mit runden Enden in der Besitzerfarbe, mit feinem dunklem Rand und außen einem zarten hellen Schein (so ist auch die grüne Farbe auf Gras klar zu sehen). Sie ist am Bildschirm aus jeder Höhe gleich fein (etwa 2 Punkte breit plus Rand; beim Heranzoomen wird sie nicht dicker, die Striche werden nur länger), damit sie auf Gras, Wald, Sand und Fels gut zu sehen ist und nicht mit Wasser verwechselt wird (vorher ein weiches hellblaues Band, das wie ein Bach aussah, danach kurz dicke Kapseln). Der Verlauf ist rund statt Zickzack auf den Feldkanten und liegt knapp im eigenen Gebiet, damit die Grenzen zweier Nachbarn nebeneinander statt übereinander liegen. Alle Spieler haben ihre eigene Farbe (blau, rot, gelb, grün). Entlang der Küste gibt es keine Linie (die Küste ist die Grenze); läuft eine Grenze zum Meer, endet sie auf dem trockenen Strand. Jeder Strich ist ganz oder gar nicht da – Striche, die ins Wasser, auf nassen Sand oder in den Nebel reichen würden, fallen ganz weg (keine Bruchstücke). Die Linie ist leicht zur Kamera gezogen, damit kleine Buckel im Boden keine Stücke herausschneiden. Aus großer Höhe wachsen die Striche zu einer durchgehenden Linie zusammen (sonst würden sie flimmern).

## Meshy einrichten (nur noch zum Nachlesen – gekündigt, Regel 20)
1. Konto auf meshy.ai, Plan mit **kommerzieller Nutzung** und **API-Zugang** (Preis auf meshy.ai/pricing prüfen).
2. API-Schlüssel erzeugen – **nie in den Chat kopieren**.
3. Cloud-Umgebung → Edit:
   - Schlüssel als `MESHY_API_KEY` eintragen (Network secrets / Umgebungsvariable).
   - Network access → Allowed domains: `api.meshy.ai`, `assets.meshy.ai` (ggf. weitere Download-Domain, die das Skript meldet).
4. Neue Sitzung starten.

## So sind die Meshy-Modelle entstanden (nur noch zum Nachlesen)
Es lief über das Meshy-Kommandozeilenwerkzeug (`meshy-cli`), je Modell ein Aufruf:
```
scripts/meshy-modell.sh <id> "<Beschreibung>" <Dreiecke>   # Form → Oberflächen → Download → verkleinern
scripts/meshy-remesh.sh <id> <ziel-id> <Dreiecke>          # sauberer Neuaufbau mit weniger Dreiecken
node scripts/modell-texturen.mjs                           # Oberflächenbilder fürs iPhone verkleinern (s. u.)
```
Die Aufträge (Beschreibungen) stehen in `assets/meshy-batch.json`, die fertigen Dateien in `public/models/<id>.glb`, die Zuordnung zum Spiel in `public/models/manifest.json` (Gebäude, Stufe, Grundfläche; bei Bedarf `yaw` = Drehung in Grad, z. B. Werft mit der Helling zum Wasser; bei der Mühle `nabe`/`fluegel` = Mitte und Länge der drehenden Flügel; `fahne` = Spitze eines Fahnenmasts im Modell, dort hängt die Fahne in Besitzerfarbe; `rauch` = Liste der Schornstein-Öffnungen im Modell, dort steigt Rauch auf (gefunden mit einer Höhenkarte des Modells – schmale, hohe Spitzen – und für jedes Modell an Bildern mit markierten Punkten geprüft; heute bei Wohnhaus 0–4, Wirtshaus, Bäckerei, Brauerei, Tabakwaren, Erzschmelze, Kanonengießerei; ein neues Modell einer rauchenden Gebäudeart braucht diesen Eintrag, das prüft `scripts/stadtleben-test.ts`); `hoehe` = Höchsthöhe in Feldern, falls die Regel unten nicht passt). Rohdateien in `assets/raw/` kommen nicht ins Git (zu groß). Das ältere `scripts/meshy.mjs` mit `assets/modelle.json` ist nicht mehr der Weg.

**Jedes Modell vor dem Einbau ansehen.** Meshy liefert manchmal nur Bruchstücke (17 Modelle wurden deshalb wieder entfernt, zuletzt Erzmine – auch für Tiefe Erzmine und Goldmine –, Hochschule und Rumbrennerei; die Hochschule ist seit 01.11.2026 neu erzeugt wieder drin). Das Spiel prüft zusätzlich die Maße: Ist ein Gebäude-Modell viel flacher (Höhe < 0,3 × Breite) oder dünner (Tiefe < 0,35 × Breite) als ein Haus sein kann, nimmt es das Code-Modell und schreibt eine Warnung in die Konsole.

**Größe:** Ein Modell wird gleichmäßig so skaliert, dass es auf seine Grundfläche passt – aber höchstens 1,5 Felder hoch bei 1 × 1, 2,8 bei 2 × 2 und 3,6 bei 3 × 3 (nie gestaucht; ein schlanker Turm steht dann etwas schmaler auf seinem Feld). Heute betrifft das nur den Holzturm (vorher 2,8 Felder hoch, höher als das Kontor).

**Nachbessern mit `scripts/modell-schnitt.mjs`:** schneidet lose Einzelteile neben dem Hauptkörper heraus (Schule: Brett davor, Weingut: Rebstock davor) und entfernt fest eingebaute Fahnen (Kontor: rotes Tuch und – seit 02.11.2026, weil die Fahne in Besitzerfarbe jetzt auf der Landseite steht, siehe unten – auch der leere Mast auf der Wasserseite; Festung: alle rot-blauen Fahnen auf den Türmen). Fest eingebautes Rot oder Blau ist verboten, weil das Spielerfarben sind. Die genauen Aufrufe stehen oben im Skript.

**Mühle:** Die Meshy-Mühle hatte feste Flügel. `scripts/muehle-fluegel.mjs` hat sie aus der Datei geschnitten; das Spiel setzt an der Nabe drehende Flügel aus Code (Rute, Gitter, Segeltuch) ein.

**Besitzerfarbe:** Meshy-Modelle bekommen im Spiel eine Fahne aus Code an ihrer höchsten Stelle (Kontor und Werften: auf der Landseite, siehe unten) – groß bei Kontor, Marktplatz, Werften, Burgen, Festung, Türmen und Triumphbogen, als kleiner Wimpel bei allen anderen Gebäuden. So sind eigene und fremde Gebäude immer unterscheidbar. Alle Fahnen, Wimpel und Masten werden gemeinsam gezeichnet (`src/render/marks.ts`: je Art eine Vorlage mit vielen Kopien, die Farbe steht je Kopie) – in einer Test-Stadt mit 45 Gebäuden sank die Zahl der Zeichenaufrufe dadurch von 198 auf 113 (Übersicht) bzw. 129 auf 89 (nah).

**Fahnen aus Stoff (seit 01.11.2026):** Fahnen und Wimpel sind fein unterteilte Tücher, die im Grafikprogramm wehen (am Mast fest, zum freien Ende hin stärker, Falten leicht schattiert; `src/render/cloth.ts`). Schiffe tragen ihre Fahne an einem kurzen **Flaggenstock** auf der Spitze des höchsten Masts (beim Meshy-Schiff der höchste Punkt des Modells): Das Tuch hängt ganz oben, seine Unterkante liegt über der Mastspitze, es läuft zum Ende etwas schmaler zu und weht nach hinten – so liegt es über den Segeln und ist klar als Fahne zu erkennen. Vorher hing die Schiffsfahne erst ein Stück über dem Mast in der Luft, danach kurz als Farbfleck auf dem obersten Segel.

**Kontor-Fahne auf der Landseite (seit 02.11.2026):** Kontor und Werften schauen zum Wasser, Schiffe ankern direkt davor. Die Kontorfahne hing am Mast des Modells auf der Wasserseite und lag deshalb in der üblichen Schrägansicht genau auf dem Vorsegel des ankernden Schiffs – zusammen mit der Schiffsfahne waren das die „komischen blauen Zeichen“ über dem Schiff. Jetzt steht ihre Fahne auf einem eigenen Mast auf dem Dach, auf der vom Wasser abgewandten Seite (die Stelle wird beim Bau einmal von oben auf das Modell „getastet“). Über einem ankernden Schiff sieht man nur noch dessen eigene Fahne (und den Pfeil, wenn es angewählt ist). Den Mast des Modells auf der Wasserseite gibt es nicht mehr: ohne Fahne stand er als lange dunkle Stange neben den ankernden Schiffen und wurde deshalb aus dem Modell geschnitten (Bilder vorher/nachher von allen Seiten geprüft, das Gebäude selbst ist unverändert).

**Kräuselringe über Fischschwärmen nur in der Nähe (seit 02.11.2026):** Wo ein Fisch an die Oberfläche kommt oder springt, läuft ein weicher heller Ring übers Wasser. Von Weitem waren diese Ringe nur noch kleine, scharf umrandete hellblaue Kreise – vorher wurden sie dort sogar größer und heller gemacht –, und sie wirkten wie „komische blaue Zeichen“. Jetzt werden sie ab Kameraabstand 24 sanft schwächer und sind ab 36 ganz weg; in der Nähe sehen sie aus wie bisher. Den Fanggrund erkennt man von Weitem an den Fischschatten.

**Auswahl-Zeichen:** Über einem angewählten Schiff, Gebäude oder Soldaten schwebt ein goldener, nach unten zeigender Pfeil (geschliffen wie ein Edelstein, mit dunklem Rand), wippt sanft und dreht sich langsam (`src/render/selmark.ts`). Er ist am Bildschirm immer etwa gleich groß (30 Bildpunkte, bei Soldaten 22), zeigt auch beim Blick von oben nach unten und wird von Bäumen und Dächern nicht verdeckt. Kostet zwei Zeichenaufrufe, nur solange etwas angewählt ist.
- Er bleibt sichtbar: Liegt er nach dem Anwählen oder nach dem Zoomen mit den Fingern unter der oberen Leiste, schiebt die Kamera das Bild einmal sanft ein Stück nach (erst, wenn der Zoom zur Ruhe gekommen ist und kein Finger mehr auf dem Bild liegt). Zoomen mit den Knöpfen +/− zoomt auf das angewählte Ding zu: der Pfeil bleibt an seiner Stelle, das Ding wird nach unten hin größer.

## Pause: das Bild steht still
In der Pause (und bei offenem Menü oder im Hochformat) steht das ganze Bild still: Wasser, Wind in Bäumen und Gras, Fahnen, Schaukeln der Schiffe, der Auswahl-Pfeil, fallende Bäume, Feuer und Funken laufen nach einer gemeinsamen „Ruhe-Uhr“ (`src/render/cloth.ts`), die in der Pause anhält und danach ohne Sprung weiterläuft. Gezeichnet wird dann nur, wenn sich etwas ändert (Kamera verschieben, zoomen, drehen: jedes Bild, flüssig), sonst zur Sicherheit 4 Bilder je Sekunde. Vorher liefen Wasser und Bäume in der Pause mit nur 10 Bildern je Sekunde weiter und ruckelten. Stillstehen statt flüssig weiterzeichnen schont den Akku: ein ruhendes Bild muss kaum neu gezeichnet werden.

## So lädt das Spiel die Modelle (`src/render/glb.ts`)
- Beim Start wird nur die Liste `manifest.json` gelesen. Ein Modell wird erst geladen, wenn ein Gebäude oder Schiff dieser Art zum ersten Mal gezeigt wird; bis dahin steht das Code-Modell da. Danach werden nur Gebäude neu aufgebaut, deren gezeigtes Modell sich wirklich ändert. Beim Aufstieg eines Hauses bleibt das bisherige Modell stehen, bis das der neuen Stufe geladen ist (kein Zurückspringen auf das Code-Modell).
- Bei „Neues Spiel“ werden Modelle, die das neue Spiel nicht braucht, aus dem Grafikspeicher genommen und bei Bedarf neu geladen (Schiffe bleiben). Test: nach einer Stadt mit allen Modellen 8 statt 92 Bilder im Grafikspeicher.
- Jede Datei wird nur einmal geladen, auch wenn mehrere Gebäude sie nutzen (z. B. Werft und Große Werft). Alle Kopien teilen sich Form und Oberflächenbilder im Grafikspeicher.

## Budget fürs iPhone (ehrliche Zahlen, Stand 01.11.2026)
- **Dreiecke:** Wohnhäuser ≈ 6 000–7 000 (davon stehen viele), Einzelgebäude bis ≈ 30 000 (Kontor 29 000, Triumphbogen 29 000, die meisten 9 000–24 000), Schiffe ≈ 16 000. Figuren ≤ 6 000, Tiere ≤ 4 000 (noch aus Code).
- **Oberflächenbilder (WebP):** je Modell drei Bilder – Farbe, Normalen (feine Unebenheiten) und Metall/Rauheit (Glanz).
  - Normalen und Metall/Rauheit: immer 512 × 512.
  - Farbbild: 1024 × 1024 bei Häusern, Schiffen und Dateien, die ein Gebäude mit Grundfläche 3 nutzt (z. B. Burg = auch Große Burg); 512 × 512 bei kleinen Gebäuden (Grundfläche 1–2).
  - Grafikspeicher je Modell damit 4 MB (klein) oder 8 MB (groß) statt 16 MB; damals alle 36 Dateien zusammen ≈ 227 MB statt ≈ 575 MB (heute 34 Dateien) (vorher wurden 4 Dateien sogar doppelt geladen: ≈ 640 MB). Weil nur Gebrauchtes geladen wird, ist es im Spiel meist deutlich weniger.
  - Größe aller Modelldateien ≈ 18 MB (vorher 22 MB); das Spiel selbst ≈ 1,2 MB.
- Wenige hundert Zeichenaufrufe pro Bild. Viele gleiche Dinge (Bäume, Gras, Tiere) als „Instanzen“ zeichnen (ein Aufruf für alle).

## Bauen im Wald (`src/render/placehelp.ts`, `trees.ts`)
Beim Platzieren eines Gebäudes werden Bäume und Gras auf der Grundfläche nicht gezeichnet (beim Bau werden sie dort ohnehin gefällt). Bäume davor – in einem schmalen Streifen zwischen Kamera und Vorschau – werden ganz **ausgeblendet**, am Rand dieses Streifens und direkt an der Grundfläche nur kleiner. (Vorher wurden sie fein gerastert durchsichtig; dieses Punktmuster wirkte körnig und flimmerte.) Die Grundfläche zeigt eine farbige Fläche mit klarem Rahmen (grün = geht, rot = geht nicht), verdeckte Teile der Vorschau scheinen als zarter Umriss durch. Dafür ändern sich nur zwei Werte im gemeinsamen Bäume-Material – die Bäume werden nicht neu aufgebaut, es bleibt flüssig.

**Ring des Arbeitsbereichs** (beim Bauen und beim angewählten Betrieb, samt der zarten Ergiebigkeits-Scheibe): folgt dem Gelände – jeder Punkt liegt auf der Bodenhöhe an seiner Stelle, am Berg also auf dem Hang, über dem Meer auf dem Wasser (vorher lag er flach auf Meereshöhe und schwebte am Berg über dem Hang bzw. verschwand im Hügel). Wo Bäume, Häuser oder ein Hügel davor stehen, scheint er **schwächer durch**: im Wald bleibt er sichtbar, und in der Stadt sieht man, dass er hinter den Häusern liegt (vorher wurde er über alles gemalt, auch über die Dächer). Die Form wird nur neu berechnet, wenn sich Mitte oder Größe ändern.

## Felder, Weiden und Setzlinge (L4, Stand 24.12.2026)
Alles selbst im Programm erzeugt, keine fremden Bilder.
- **Boden** (`feldbild.ts`, `terrain.ts`): Acker und Weide werden in den Boden gemalt, ohne zusätzlichen Zeichenaufruf. Furchen, weicher Rand, folgt dem Gelände; Nachbarfelder gehen ineinander über. Weiden sind saftig oder abgegrast, je nach Gras. Aus der Ferne nimmt der Boden die Farbe der Pflanzen an.
- **Pflanzen** (`feldpflanzen.ts`, `felder.ts`): Getreide, Wein, Zuckerrohr, Tabak, Gewürze, Kakao und Baumwolle, je in drei Genauigkeiten (nah, mittel, fern), alle gebündelt gezeichnet. Wachsen, Reifen, Stoppeln und Wind rechnet die Grafikkarte.
- **Setzlinge** (`vegetation.ts`): wachsen stufenlos; im Arbeitsbereich eines Holzfällers steht ein Pflanzstab daneben.
- **Bauvorschau** (`feldvorschau.ts`): künftige Felder liegen auf dem Gelände, mit Furchen und hellem Rand; hinter Bäumen und Häusern scheinen sie schwach durch. Gold = wird angelegt, Grau = dafür fehlt das Geld, Orange = Feld wird überbaut (dieser Rahmen liegt auch über dem Vorschau-Gebäude). Auf steilem Fels am Bergfuß liegen keine Felder. Neue Felder meiden Gras, auf dem schon Tiere weiden; geht es nicht anders, nennt der Hinweistext den betroffenen Betrieb.
- **Schatten an den Füßen** (`fussschatten.ts`, `scene.ts`): Der Sonnenschatten dünner Beine verschwimmt und beginnt etwas neben den Füßen. Ein weicher dunkler Fleck direkt unter Figuren und Tieren schließt die Lücke. Karren haben keinen Fleck.

## Dörfer der Ureinwohner (S4, Stand 24.12.2026)
Alles selbst modelliert und berechnet, keine fremden Modelle oder Bilder. Leitgedanke: ein erfundenes Volk von **Bootsbauern und Flechtern**. Die Dächer sind geformt wie umgedrehte Bootsrümpfe mit hochgezogenem Bug, die Wände geflochten, die Pfosten tragen geschnitzte Wellen, Schuppen und Rauten in Kalkweiß und Ocker. Keine Masken, keine Totenköpfe; kein Rot und Blau (Spielerfarben).
- **Hütten** (`public/models/dorf.glb`, gebaut in `tools/modelle/dorf/`): drei Formen – Bootsdach-Hütte mit Vordach (7 400 Dreiecke), Rundhütte (6 300), Werkhütte mit Webrahmen und Fischgestell (7 400). Dazu Körbe, Tongefäße, Matten, Brennholz, Paddel. Häuptlingshütte: 15 700 Dreiecke, zweistufiges Dach, Vorhalle mit vier Schnitzpfosten, Steinsockel, Vorplatz mit zwei Bugpfosten; steht sie am Ufer, trägt sie hinten ein Pfahlwerk.
- **Eine Datei für das ganze Dorf:** 1,25 MB mit allen vier Häusern und allem Hausrat, ein gemeinsamer Satz Bilder (Farbe 1024 × 2048, Relief und Glanz halb so groß), zusammen etwa 16 MB Grafikspeicher. In `manifest.json` wählt `knoten` den Teil der Datei; bei solchen Modellen ist Höhe 0 der Boden (Pfähle reichen tiefer). Eine einfachere Fassung für die Ferne gibt es wie bei den übrigen Gebäuden nicht.
- **Lageplan** (`src/render/dorfplan.ts`): berechnet aus Hütten und Dorfplatz, wohin die Türen zeigen, wo Pfade laufen, wo Feuer, Speicher, Gestelle, Boote und Netze stehen. Für jede Welt immer gleich, nichts davon steht im Spielstand. `plaetze` nennt die Stellen für die späteren Bewohner (sitzen, kochen, weben, Netze flicken, Boote, Wache). Ist ein Dorf zerstört, verschwinden Pfade und Hausrat.
- **Hausrat** (`src/render/dorf.ts`): je Dorf zu zwei Körpern verbunden (Platz, Strand), also zwei Zeichenaufrufe. Feuer: kleine Flammen, Glutschein, ab und zu ein Funke, heller Rauch; nur nahe der Kamera, in der Pause steht es still.
- **Boden** (`src/render/dorfboden.ts`, `terrain.ts`): festgetretene Erde auf Platz, Pfaden und Türschwellen und Asche ums Feuer malt das Gelände selbst, ohne zusätzlichen Zeichenaufruf. Dort und in den Podesten der Hütten wächst kein Gras (`vegetation.ts`), zwischen den Hütten steht kein einzelner Baum; Wald dicht um die Hütten wird beim Anlegen des Dorfs entfernt (`natives.ts`).
- **Gemessen** (Welt 3, 1100 × 620, gleiche Ansichten vorher/nachher; vorher = schlichte Ersatzhäuser im Wald): nah 51 → 53 Zeichenaufrufe und 526 000 → 550 000 Dreiecke, Spielabstand 65 → 66 und 279 000 → 341 000, fern 64 → 68 und 309 000 → 371 000. Beim Aufbau einer Welt kommen einmalig etwa 20 ms dazu (Lageplan und Pfadbild, am Testrechner). Bildrate auf dem iPhone noch nicht gemessen.
- **Bilder und Messung:** `PORT=4194 node scripts/dorf-bilder.mjs <ordner>` (nah, Spielabstand, fern, Strand; `--welt`, `--dorf`, `--punkt`).

## Piratennest (M2, Stand 25.12.2026)
Alles selbst modelliert und berechnet. Leitgedanke: ein **verwittertes Versteck aus Treibholz und alten Schiffsteilen**. Eigenes Zeichen auf dunklem Tuch: ein Anker an einer gesprengten Kette. Keine Totenköpfe, kein Rot und Blau (Spielerfarben).
- **Gebäude** (`public/models/nest.glb`, gebaut in `tools/modelle/nest/`): Piratenkontor (29 100 Dreiecke: Haus auf Pfählen, daran das Heck eines alten Schiffs mit Fenstern, Mast mit Ausguck und Flagge, Steinkamin, Kanonen auf der Plattform), Ausguck-Turm mit Kanone, Netz und Leiter (7 000), drei Hütten: Bretterhütte mit Segel-Vordach (6 400), umgedrehter Schiffsrumpf (8 900), Zelt aus geflicktem Segeltuch (4 200).
- **Hausrat:** Feuerstelle mit Spieß und Sitzstämmen, Palisade in zwei Formen mit Tor, Steg mit Ladebaum, gestrandetes Wrack, Kanone hinter Schanzkörben, Beute (Fässer, Kisten, Säcke, etwas Gold), Waffenlager mit Kanonenrohren und Kugeln, Ruderboot.
- **Eine Datei:** 1,6 MB mit allem, ein gemeinsamer Satz Bilder (Farbe 1024 × 2048, Relief und Glanz halb so groß), etwa 16 MB Grafikspeicher. Eine einfachere Fassung für die Ferne gibt es wie beim Dorf nicht.
- **Lageplan** (`src/render/nestplan.ts`): aus der Lage der Gebäude berechnet, für jede Welt immer gleich, nichts davon im Spielstand. Hütten schauen zum Feuer, Türme aufs Meer; Steg, Wrack, Boot und Kanonen suchen sich Plätze am Ufer; die Palisade läuft auf der Landseite um alle Bauten. Was nicht passt (Wald, Hang, kein flaches Ufer), fällt weg: In 60 geprüften Welten hatte jede Feuer und Steg, 58 ein Tor, 39 ein Wrack, 43 Kanonen am Ufer. Alles bleibt im Piratenland, der Ankerplatz bleibt frei, Soldaten kommen zu Fuß bis ans Haus.
- **Darstellung** (`src/render/nest.ts`): Hausrat zu zwei Körpern verbunden (Lager, Strand), dazu Flagge und Wimpel aus Stoff, also höchstens vier Zeichenaufrufe. Gezeigt wird nur, wo der Spieler schon war; ist das Nest zerstört, verschwindet alles. Pfade und Asche malt das Gelände (`dorfboden.ts`, vierter Platz).
- **Gemessen** (1100 × 620, gleiche Ansichten; vorher = geborgte Gebäude ohne Hausrat):

| | Zeichenaufrufe vorher → nachher | Dreiecke vorher → nachher |
|---|---|---|
| Welt 3 nah | 70 → 72 | 376 000 → 393 000 |
| Welt 3 Spielabstand | 74 → 76 | 350 000 → 367 000 |
| Welt 3 fern | 69 → 69 | 371 000 → 389 000 |
| Welt 5 nah | 45 → 47 | 393 000 → 421 000 |
| Welt 5 Spielabstand | 55 → 57 | 291 000 → 320 000 |
| Welt 5 fern | 52 → 54 | 310 000 → 339 000 |

  Lageplan einmalig höchstens etwa 90 ms (am Testrechner, einschließlich der Bodenhöhen). Bildrate auf dem iPhone noch nicht gemessen.
- **Bilder, Messung, Prüfung:** `PORT=4195 node scripts/nest-bilder.mjs <ordner>` (nah, Spielabstand, fern; `--welt`, `--punkt`, `--pruefen=1` = vor der Entdeckung nichts zu sehen, zerstört wieder weg); Lageplan ohne Browser: `scripts/nestplan-test.ts`.

## Nächste Grafik-Schritte
- Figuren und Tiere: Probe (Arbeiter, Soldat, Schaf) liegt in `public/models/figuren/`, vom Nutzer am 24.12.2026 freigegeben, Einbau läuft. Dazu die übrigen Menschen und Tiere, alle mit Skelett und Bewegungen.
- Die 16 noch fehlenden Gebäude selbst modellieren (Liste in `docs/OFFEN.md`, G5c).
- Test auf dem iPhone des Nutzers (Grafikspeicher, Bildrate, Akku).
