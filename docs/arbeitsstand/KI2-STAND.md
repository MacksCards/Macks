# Arbeitsstand KI2 (Computergegner) – Stand L4

## L4 – Farmen mit bezahlten, reifenden Feldern

### Ursachen (je Gegner nachverfolgt)
Felder und Weiden nutzten vorher dasselbe Gras doppelt; jetzt gehört jedes Feld einem Betrieb, Land ist also wirklich knapper. Die
Städte wuchsen gleich schnell, aber die ersten Bürger kamen später (Alkohol fehlte), obwohl Geld und über 1 000 freie Grasfelder da waren:
- **Marktplatz hinter Marktplatz:** Das Wegenetz (`kernOf`) zählte nur Wege, die selbst am Kontor hängen. Beginnt ein Weg erst an einem
  angeschlossenen Marktplatz, galt der nächste als nicht angeschlossen (in einer Stadt 6 von 12) – dort suchte die KI nie einen Farmplatz.
- **Feste Reserve von zwei Feldern:** Plätze mit 9 von 10 Feldern oder 5 von 5 wurden abgelehnt.
- **Farmen mitten in der größten Wiese:** Sie zerschnitten das Land für die nächste Farm.

### Änderungen (`src/ai.ts`, `src/felder.ts`)
- `kernOf` geht über angeschlossene Marktplätze weiter; die Reserve ist weg (es gilt nur `mindestErgiebig`, drei Viertel der Leistung).
- `resourceNear`: Plätze, deren Land gerade reicht, sind am besten; eigenes Weideland zählt für Felder halb. 24 statt 12 Plätze genau geprüft.
- `feldWahl` (auch beim Spieler): Felder meiden Weideland stärker.
- `assess`: Stehen so viele Pionierhäuser zugleich bereit, dass die Stadt über 160 % der Einwohnergrenze käme, sperrt die KI kurz das
  Baumaterial (sonst 276 statt 150 Einwohner neben einem untätigen Spieler). Bei einem Spieler, der selbst wächst, greift das nie
  (gemessen: gleiche Ergebnisse mit und ohne).
- **Verworfen:** Häuser halten offenes Ackerland frei und Wald zählt bei neuen Marktplätzen halb – zusammen kein Nutzen (Kaufleute nach 120 min
  64 statt 85 % in denselben 11 Welten). Grenze bei 140 % oder ohne Blick auf das Material: Städte blieben bei 120–130 Einwohnern stehen.

### Messung (16 Welten × 3 = 48 Gegner, „normal“, Frieden; „vor L4“ = Spiel vor den Feldern, „L4 alt“ = Felder ohne diese Änderungen)
| | vor L4 | L4 alt | jetzt |
|---|---|---|---|
| Einwohner nach 60 min | 448 | 431 | 481 |
| Bürger nach 90 min | 92 % | 81 % | 100 % |
| Kaufleute nach 120 min | 52 % | 46 % | 83 % |
| Kaufleute nach 180 min | – | – | 94 % |
| Einwohner nach 180 min | – | – | 1 091 |
| festgefahren | 0 (120 min) | 0 (120 min) | 1 (180 min) |

Hunger nach 180 min Ø 2,5 % der Häuser (2 Städte einmal über 20 %). Krieg, 120 min: Bürger 100 %, Kaufleute 65 %, Wellen in 15 von 16
Welten. „leicht“ (8 Welten, 120 min): 599 Einwohner, keine Kaufleute (Grenze der Stufe). Spieler passiv (8 Welten): Ø 154 Einwohner,
höchstens 237. Rechenzeit allein, 4 Welten: 120 min Ø 0,14 ms, höchstens 11,5 ms; 180 min Ø 0,19 ms, höchstens 11,8 ms.
`scripts/ki-sim.ts --ab N` überspringt die ersten N Welten: So lässt sich eine große Messung auf mehrere Läufe aufteilen.

## KI4 – Gegner wachsen bis zu den Kaufleuten (große Inselwelt)

### Ursachen (gemessen, je Gegner nachverfolgt)
- **Farmen zu dicht, zu viele Jagdhütten:** Die KI baute Farmen auch dort, wo sie nur 35–55 % leisten, und auf Kolonien weitere
  Nahrungsbetriebe, obwohl das Lager dort voll war – es fehlte nur der Laderaum.
- **Keine neuen Flächen:** Auf den großen Inseln endete das Gebiet dort, wo die äußeren Häuser stehen (Anschlussweg höchstens
  16 Felder, höchstens 8 Marktplätze, in Kolonien Marktplätze erst ab 2 000 Talern). Manche Gebiete waren lückenlos zugebaut: kein
  Platz für Marktplatz oder Werft, also kein Schiff für die nächste Insel (ein Gegner lag bei 53 000 Talern und 412 Einwohnern fest).
- **Volle Kolonien zählten als Lieferant**, auch wenn dort für die Ware kein Platz mehr war – eine weitere Insel kam nie.
- **Schiffe luden am Bedarf vorbei:** Sie nahmen mit, was die Heimat nicht mehr unterbrachte; an der zweiten Kolonie war kein
  Laderaum frei. In drei Kolonien lagen je 80 t Stoffe, daheim keine – 40 Häuser stiegen ab, der Gegner rutschte ins Minus.

### Änderungen (nur `src/ai.ts`, keine Sonderrechte, Spielerseite unverändert, SAVE_VERSION 6; Prüfungen in `scripts/ki-test.ts`, Abschnitt 25)
- Farmen und Plantagen nur, wo sie mindestens drei Viertel leisten (`mindestErgiebig`); Häuser und Werkstätten meiden Felder und Weiden.
- Kolonie mit gefülltem Lager: keine weiteren Betriebe für diese Ware. Zahl der Jagdhütten und Schweinezuchten je Stadt begrenzt.
- Nach 12 Minuten ohne Arbeit abreißen, wenn ein anderer Betrieb die Ware liefert oder der Boden erschöpft ist (`nutzlos`).
- Marktplätze zum Erschließen: bis 12 je Insel, auch mit langem Anschlussweg, in Kolonien ab 800 Talern. Mit gut gefüllter Kasse
  machen ein bis zwei Pionierhäuser Platz für Marktplatz oder Werft (`platzFreimachen`).
- Kolonie ohne Platz für eine Ware zählt 15 Minuten nicht als Lieferant: eine weitere Insel oder Kolonie übernimmt.
- Schiffe laden die vier Waren, die daheim am meisten fehlen (`halte`); ab zwei Kolonien fährt ein drittes Handelsschiff.
- In Schulden reißt die KI Schulen, Wirtshäuser und Kapellen ab, auf die (fast) kein Haus angewiesen ist (`schuldenAbbau`).
- **Rechenzeit:** Das Wegenetz wird gemerkt, bis sich die Karte ändert; der Bauplatz für Schule, Kirche usw. wird erst gesucht,
  wenn Geld und Material da sind; Betriebe, die schon über einen anderen Marktplatz versorgt sind, versucht die KI nur noch alle
  10 Minuten (vorher jede Minute) zusätzlich ans Hauptnetz zu hängen.
- **Verworfen, weil es nicht half:** Rohstoff-Zufluss in die Planung rechnen, Werkstätten näher an die Marktkarren, nur ein
  Luxusgut zuerst, Kapellen erst bei genug Stoffen.

### Einzelmessungen (8 Welten × 3 = 24 Gegner, Frieden, „normal“; Zufallsstreuung etwa ±10 Prozentpunkte und ±30 Einwohner)
| Stand (jeweils zusätzlich zum vorigen) | Einwohner 120 / 180 min | Kaufleute 120 / 180 min |
|---|---|---|
| Ausgang | – / 485 | 14 % / 28 % |
| Kolonie-Nahrung | – / – | 13 % / 29 % |
| Farmen nur auf gutem Boden | – / 524 | 29 % / 29 % |
| Kolonien erschließen | 592 / 671 | 29 % / 50 % |
| Nutzloses abreißen, Nahrung früher | 554 / 652 | 25 % / 46 % |
| volle Kolonie zählt nicht, lange Anschlusswege | 615 / 719 | 42 % / 71 % |
| erster Kolonie-Marktplatz nötig, Platz freimachen | 635 / 686 | 46 % / 50 % |
| Schiffe laden nach Bedarf, drittes Schiff | 657 / 766 | 54 % / 75 % |
| Schulden abbauen (Endstand) | 657 / 778 | 54 % / 71 % |

Einzelne Schritte liegen innerhalb der Streuung (Platz freimachen, Abreißen, Schulden); sie blieben, weil sie nachgewiesene
Sackgassen einzelner Gegner beheben, nicht wegen des Mittelwerts.

### Endmessung (`ki-sim`, 16 Welten × 3 = 48 Gegner; in Klammern der Stand davor auf derselben Inselwelt)
| Ziel | Frieden, 180 min | Krieg ab Minute 60, 120 min |
|---|---|---|
| Einwohner nach 60 / 120 / 180 min | 446 / 649 / 752 (389 / 456 / 480) | 446 / 652 / – (389 / 456 / –) |
| Bürger nach 90 min ≥ 2/3 | 92 % (73 %) ✓ | 92 % (73 %) ✓ |
| Kaufleute nach 120 min ≥ 25 % | **54 %** (10 %) ✓ | 42 % (6 %) ✓ |
| Kaufleute nach 180 min ≥ 50 % | **71 %** (21 %) ✓ | – |
| festgefahrene Städte = 0 | 1 (7) ✗ | 0 ✓ |
| im Minus = 0 | bis 150 min 0; nach 180 min 1 mit −1 Taler (1 mit −2 675) ✗ knapp | 0 ✓ |
| hungernde Häuser höchstens 10 % | 3 % (5 %) ✓ | 1 % ✓ |
| Soldaten nach 30 min Krieg ≥ 2/3, jede Eroberin | – | 98 %, ja ✓ |
| Welten mit Angriffswelle ≥ 2/3 | – | 15/16 ✓ |
| Kriegsschiffe je Welt ≥ 1 | 1,4 (1,1) | 1,3 (1,6) ✓ |
| Eroberin mit Werft hat nach 180 min ein Kriegsschiff | 9 von 9 (3 von 6) ✓ | – |
| Angriff ohne Vorwarnung | 0 ✓ | 0 ✓ |
| Schiffe Ø ≥ 1,8 nach 120 min | 1,92 (1,83) ✓ | 1,96 (2,06) ✓ |
| arbeitende Betriebe nach 120 / 180 min | 49 % / 46 % (33 % / 32 %) | 53 % |

Dieselbe Messung vor der letzten Beschleunigung (Stand `4a3cf40`): Kaufleute 50 % / 75 %, im Krieg 42 %, je 1 festgefahrene Stadt,
tiefster Kassenstand −3 569. Einzelne Ausreißer wechseln also von Lauf zu Lauf; die Mittelwerte sind stabil.

Schwierigkeit (16 Welten, Frieden, 180 min; Einwohner nach 120 / 180 min, Kaufleute nach 120 / 180 min):
| | leicht | normal | schwer |
|---|---|---|---|
| Einwohner | 511 / 592 | 649 / 752 | 671 / 768 |
| Kaufleute | 0 / 0 % (höchste Stufe dort: Bürger) | 54 / 71 % | 56 / 75 % |
| festgefahren | 1 (8 300 Taler ohne Bau) | 1 | 1 (Hunger); 2 Städte nach 180 min im Minus, tiefste −1 221 |

Spieler passiv (`--passiv`, 8 Welten): Ø 151 Einwohner ✓ (Ziel 135–165).

„schwer“ liegt bei Einwohnern und Kaufleuten über „normal“, der Abstand (2–4 %) ist aber kleiner als die Zufallsstreuung – die
Reihenfolge der beiden ist damit nicht gesichert. „leicht“ liegt klar darunter.

Rechenzeit (Z6; 8 Welten, 120 min, je 3 Wiederholungen, eigene Messung allein, daneben fremde Programme mit Last 5–10): KI je
Spielschritt Ø 0,207 ms (Ziel 0,2 ✗ knapp), höchstens 22,2 ms (Ziel 20 ✗ knapp), 99,9 % unter 5,6 ms; vor der Beschleunigung
Ø 0,257 / 20,6 ms bei weniger fremder Last (2–7). Größere Städte rechnen länger als bei KI3 (Ø 0,154 / 16,2 ms). Auf einer wirklich
freien Maschine ist das nicht nachgemessen.

### Was offen bleibt
- Rechenzeit knapp über dem Ziel (siehe oben); „normal“ und „schwer“ wachsen fast gleich schnell.
- Gut die Hälfte der Betriebe arbeitet weiterhin nicht (Lager voll, erschöpft, ohne Rohstoff). Die KI baut ihre Stadt weiter mit
  Reserve; die meisten stehenden Betriebe sind Jagdhütten (Lager voll) und Schaffarmen.
- Einzelne Städte haben weiter Pech: Im Frieden hungern nach 180 min 2 von 48 Städten (Welt 10 Eroberin, Welt 14 Händler, dort
  jedes zweite Haus), und eine Eroberin (Welt 14) lag 20 Minuten mit 9 800 Talern still. Im Lauf davor stand eine Eroberin mit
  vier Inseln und 26 Soldaten mit −3 569 Talern im Minus (Bankrott erst bei −10 000).
- Häufigstes Hindernis vor dem ersten Kaufmann ist weiter die Kirche (Geld), danach Werkzeug und Steine für den Ausbau.

## KI3 – Befunde der Prüfung behoben, Bau-Entscheidungen beschleunigt (auf der großen Inselwelt)

### Behoben (je mit Prüfung in `scripts/ki-test.ts`, Abschnitt 24 bzw. 8; Gegenprobe: ohne die Frist, den Schiffsschutz, den Frieden beim Laden, die eine Neuberechnung oder die gemerkten Landflächen schlägt der Test an)
- **Frist auch für gereizte Gegner:** Ein gereizter Gegner (Kontor auf seiner Insel …) wartet jetzt dieselben 15 Minuten
  („leicht“ 30), nachdem sich der Spieler wehren kann. Vorher kam der Krieg gut 3 Minuten nach den ersten 200 Siedlern.
- **Schiff im Überfall:** Die Handelsplanung holt sich das Schiff nicht mehr zurück, während es die Soldaten abholt
  (`imUeberfall` in `src/combat.ts`, benutzt in `freeShip` und `zweiteRoute`, seit KI4 `weitereRoute`). Frieden beendet einen angefangenen Überfall.
- **Krieg nach alter Regel in alten Spielständen:** Hat ein Gegner den Krieg erklärt, obwohl der Spieler nie 200 Siedler hatte,
  schließt er einmalig nach dem Laden Frieden (mit Meldung). Hat der Spieler danach selbst Krieg erklärt, bleibt er bestehen.
- **Prüfung „Steuer hungernder Siedler“:** Der Test setzte nur die selbst gebauten Häuser auf Hunger, nicht die von selbst
  aufgestiegenen. Am Spiel war nichts falsch.
- **Landflächen für die Wege der Soldaten** (`gebiete`): einmal je Spiel statt nach jedem Bau (Wasser und Berge ändern sich nie).

### Rechenzeit – was geändert wurde (Entscheidungen bleiben dieselben)
- `Game.einmalNeu`: Betrieb mit Anschlussweg sowie Abriss mit Neubau lösen nur noch **eine** Neuberechnung aus. Das Land
  (`landVerteilen`) stimmt auch zwischendurch.
- `recompute`: Baugebiet des Spielers ohne zweiten Durchgang über die Welt, Dienste und Arbeitsfelder der Betriebe vorab.
- „suchen“: Solange die Gegner auf ihren Start warten, rechnen sie je Denkschritt ein Stück vor (`vorarbeit`: Seekarte, dann
  die Küstenplätze je Insel).
- Bauplatz-Suche: untaugliche Felder scheiden sofort aus, Häuser werden direkt gezählt statt Feld für Feld gesucht (`pointSum`).
- **Nachweis:** Fingerabdruck des ganzen Spielstands alle 10 Spielminuten, 7 Welten (Frieden und Krieg, drei Weltgrößen,
  90–120 min): mit den Beschleunigungen allein in allen 7 Welten gleich wie vorher.

### Messung
Die Maschine war während aller Messungen von anderen Aufgaben belegt (Last 6–14 bei 4 Kernen) – wirklich allein ließ sich
nicht messen, die Werte liegen also eher zu hoch.
| | vorher | nachher |
|---|---|---|
| `ki-sim`, 8 Welten 120 min, eine Simulation: KI je Spielschritt Ø / höchstens | – | **0,154 / 16,2 ms** ✓ |
| `ki-sim`, 16 Welten Frieden, zwei Simulationen zugleich: Ø / höchstens | 0,217 / 39,6 ms | 0,179 / 28,2 ms |
| `ki-sim`, 16 Welten Krieg, zwei Simulationen zugleich: Ø / höchstens | 0,215 / 48,2 ms | 0,172 / 28,1 ms |
| 8 Welten 120 min, je 3 Durchgänge, einzelne Entscheidung: höchstens (erster Durchgang) | 39,9 ms (46 der langsamsten über 20 ms) | 21,1 ms (1 über 20 ms) |
| dasselbe, kürzester der 3 Durchgänge (ohne fremde Störung) | 10,2 ms | 9,4 ms |

Spielverhalten (16 Welten × 3 = 48 Gegner, „normal“, 120 min; in Klammern der Stand davor auf derselben Inselwelt):
| Ziel | Frieden | Krieg ab Minute 60 |
|---|---|---|
| Einwohner nach 60 / 120 min | 389 / 454 (389 / 456) | 389 / 454 (389 / 456) |
| Bürger nach 90 min ≥ 2/3 | 75 % (75 %) ✓ | 73 % (73 %) ✓ |
| Kaufleute nach 120 min ≥ 1/4 | 10 % (10 %) ✗ | 8 % (6 %) ✗ |
| festgefahrene Städte | 3 (3) ✗ | 0 (1) ✓ |
| im Minus nach 120 min | 0 (0) ✓ | 0 (0) ✓ |
| Soldaten Ø / Kriegsschiffe je Welt | 7,0 / 0,8 (7,1 / 0,8) | 8,8 / 1,5 (8,9 / 1,6) ✓ |
| Welten mit Angriffswelle | 8/16 | 15/16 (15/16) ✓ |
| Angriff ohne Vorwarnung | 0 ✓ | 0 ✓ |
| Schiffe Ø ≥ 1,8 | 1,85 (1,83) ✓ | 2,04 (2,06) ✓ |

### Was offen bleibt
- Der teuerste Rest beim Start ist die erste Abfahrt (Einteilung der Gewässer in `moveShip`, bis etwa 17 ms unter Last). Das
  Vorausrechnen beim Erzeugen der Welt gehört zum Paket L5 und ist dort in Arbeit.
- Anfangsstoß 9,9 ms statt unter 5 ms (vorher 14–20 ms, unter Last gemessen).
- Führt der Spieler in einem alten Stand mit einem Gegner selbst erklärt Krieg und hat ein anderer ihn nach der alten Regel
  erklärt, enden nach dem Laden beide Kriege (der Spielstand merkt sich nicht, wer wem den Krieg erklärt hat).
- Kaufleute und festgefahrene Städte: hier nicht bearbeitet, siehe KI4 oben.

## KI2f (13.11.2026) – Krieg erst, wenn sich der Spieler wehren kann; Gegner auf dem Weg zu den Kaufleuten

### A – Entscheidung des Nutzers: Krieg erst, wenn sich der Spieler wehren kann
- Ein Computergegner erklärt von sich aus – auch gereizt (Kontor auf seiner Insel …) – erst Krieg, wenn der Spieler selbst
  Soldaten ausbilden kann (Burg, Schwertkämpfer und Türme ab 200 Siedlern; das Spiel setzt dann `defendAt`), und auch dann erst
  15 Minuten später (bei „leicht“ 30). Die feste Grenze „spätestens ab Minute 90“ in `src/combat.ts` ist weg (`kannSichWehren`).
- Bis dahin dienen Soldaten und Söldner der Gegner nur der Verteidigung: Überfälle, Angriffe der Kriegsschiffe und die Jagd auf
  Schiffe gibt es nur im Krieg. Erklärt der Spieler selbst Krieg, gilt die Sperre nicht. Die Vorwarnung (3 Minuten) bleibt.
- Gegner untereinander führen keinen Krieg (gab es auch vorher nicht) – unverändert.
- Damit die Eroberin danach wirklich angreifen kann, hält sie, sobald sich der Spieler wehren kann, auch beim Sparen für
  Kirche und Badehaus zwei Söldner (mit nur einem ist sie nie „deutlich stärker“).
- `docs/ANFORDERUNGEN.md` K6 angepasst; `scripts/ki-test.ts` Abschnitt 22 (darf nicht angreifen / darf angreifen, 15-Minuten-Frist,
  Spieler erklärt selbst Krieg) und Abschnitt 8 (gereizt, aber der Spieler kann sich nicht wehren: keine Vorwarnung).
- **Fairness-Probe** (Prüfer-Probe `fair.ts`, erweitert um „ab Minute N kann sich der Spieler wehren“; 8 Welten, 150 min, „normal“):
  | | vorher (KI2e) | nachher |
  |---|---|---|
  | Spieler bleibt bei 180 Pionieren (kann sich nie wehren): Welten mit Krieg | 7 von 8 (11 Kriege, 11 × Kontor verloren) | **0 von 8**, keine Vorwarnung |
  | Spieler kann sich ab Minute 60 wehren: Eroberin warnt / erklärt Krieg | – | warnt in 8 von 8 Welten (Minute 76–94), Krieg in 6 von 8 (frühestens Minute 79); 2 Vorwarnungen verfielen, weil ihre Bilanz kippte |
  | Krieg vor der Wehrhaftigkeit / ohne Vorwarnung | – | 0 / 0 |

### B – Kaufleute: Diagnose
Neues Messwerkzeug `ki-sim --hindernis` (dazu Zeitpunkte 150 und 180 min): Für jeden Gegner ohne Kaufleute, aber mit mindestens
10 Bürgerhäusern auf der Heimatinsel, steht der erste fehlende Schritt (Kirche/Badehaus freigeschaltet? gebaut? erreicht?
volle und zufriedene Häuser? Kakao? Baumaterial?), dazu Kassenbuch der Gegner (Mittel der letzten 30 Minuten) und der Zustand
aller Betriebe. Der Grund einer Sperre am Kontor steht jetzt in `Brain.sperrGrund`.

Hindernis-Histogramm vorher (16 Welten, „normal“, Frieden; Gegner ohne Kaufleute mit ≥ 10 Bürgerhäusern):
| Zeitpunkt | mit Kaufleuten | betroffen | Kirche nicht gebaut | Badehaus gesperrt (< 210 Bürger) | sonst |
|---|---|---|---|---|---|
| 120 min | 3 | 17 | 6 | 5 | Baumaterial gesperrt 2, Badehaus nicht gebaut 1, unzufrieden 2, Kirche gesperrt 1 |
| 180 min | 7 | 23 | 8 | 6 | Baumaterial gesperrt 2, Kirche gesperrt 2, unzufrieden 3, Kirche erreicht nicht alle 1 … |

Gefundene Ursachen (Einzelfälle mit Kassenbuch je 5 Minuten):
1. **Geld für die Kirche kam nie zusammen.** Ein Gegner nimmt im Mittel ≈ 760–830 Taler je Minute Steuern ein und gibt fast
   alles gleich wieder aus (Unterhalt ≈ 560, Handel ≈ −200, Bauen ≈ −80). Der Handel ist fast nur Sofort-Kauf von Baumaterial am
   Kontor (Messung: Werkzeug 120, Holz 47, Eisen 46 Taler je Minute und Gegner; Verbrauchswaren zusammen ≈ 15). Auch beim
   strengen Sparen für die Kirche baute die KI weiter Schaffarmen, Weingüter, Getreidefarmen, Webereien – samt Werkzeug zum
   Sofort-Preis (ein Gegner mit 25 fertigen Bürgerhäusern: über 10 000 Taler in 25 Minuten, die Kirche kam nie).
2. **Die Eroberin hatte nie Vorrang für die Kirche:** Sie führt in der Simulation ab etwa Minute 60 Krieg (der Spieler kann sich
   ab Minute 40 wehren) und spart für Werft und Kriegsschiff – Vorrang gab es nur im Frieden und ohne Kriegskasse. Bis zu 22
   fertige Bürgerhäuser warteten bis zum Ende.
3. **Die Aufstiegs-Vorschau sperrte fast immer über die Nahrung** („bald nahrung“): Für jede Stufe rechnete die KI mit
   3 Aufstiegen – auch für Bürger, die ohne Kirche und Badehaus gar nicht aufsteigen können (7,5 t Nahrung je Minute zusätzlich).
   So kamen die Bürger kaum über 10–12 Häuser (Badehaus erst ab 210 Bürgern = 14 volle Häuser), und neue Nahrungsbetriebe kamen
   nur für die heutigen Bewohner – die Sperre blieb.
4. **Waren der Kolonien kamen zu langsam:** ein Routenschiff mit 4 Laderäumen für 2 Kolonien und 6 Waren; ein zweites
   Handelsschiff lag oft ohne Aufgabe im Hafen.
5. Weitere (nicht behoben, siehe „offen“): Weide und Felder erschöpft (nach 120 min ≈ 40 % der Betriebe „erschöpft“ oder
   „ohne Rohstoff“, z. B. Webereien ohne Wolle), Tabakwaren fehlen vielen Bürgern dauerhaft, große Aufstiegswellen von Siedlern.

### B – Änderungen (nur Computergegner, keine Sonderrechte, Spielerseite unverändert, SAVE_VERSION 6, neue Felder optional)
- **Zweites Routenschiff** (`zweiteRoute`, seit KI4 `weitereRoute`): Ein freies Handelsschiff fährt mit; bei mehreren Kolonien teilen sich die Schiffe die
  Kolonien. Für eine Gründung wird es wieder frei (`freeShip(…, true)`, Ladung zuerst ins Heimatlager). Neues Feld `Brain.route2`.
- **Vorrang für Kirche/Badehaus** auch im Krieg, sobald die halbe Soll-Zahl an Soldaten da ist (Werft und Kriegsschiff der
  Eroberin warten); einmal 10 Minuten Verlängerung, wenn schon die Hälfte des Geldes da ist; während des Vorrangs keine weiteren
  Söldner/Rekruten über die halbe Soll-Zahl.
- **Strenges Sparen für die Kirche** (`trotzSparen`): nur noch Kirche/Badehaus, Nahrung bei Hunger oder fast leerem Lager, Holz
  bei fast leerem Lager (keine Betriebe, keine Wohnhäuser, kein Wirtshaus/Schule in dieser Zeit).
- **Kakao** beim Händler erst, wenn Kirche und Badehaus ein Bürgerhaus erreichen.
- **Aufstiegs-Vorschau** (`assess`): je Stufe nur so viele Aufstiege (höchstens 3), wie Häuser gerade bereitstehen (voll,
  zufrieden, Dienste des nächsten Aufstiegs), und nur deren Mehrverbrauch.
- **Nahrung für Aufstiege** (`decide`): Gibt es schon Bürger und sperrt die Nahrung die Aufstiege, baut die KI weitere
  Nahrungsbetriebe (bis 16 t je Minute über dem heutigen Bedarf).
- Ausprobiert und verworfen (Messläufe mit 8 bzw. 16 Welten): Aufstieg erst bei gesicherter Stoff/Alkohol-Versorgung aller
  bereiten Häuser (Bürger nach 90 min 67 %, Kaufleute 0); dasselbe mit Gewürzen/Tabakwaren (ohne Wirkung); Vorschau mit dem
  vollen statt dem Mehrverbrauch (Bürger nach 90 min 65 %, Kaufleute nach 180 min 27 %); Nahrung für Aufstiege schon vor den
  ersten Bürgern (Kaufleute nach 120 min 17 %, aber Bürger nach 90 min 63 % ✗).
- `scripts/ki-test.ts` Abschnitt 23 (zweites Routenschiff, Vorschau ohne Kirche, strenges Sparen, Vorrang im Krieg).

### Messung KI2f (16 Welten × 3 = 48 Gegner; „vorher“ = Stand KI2e – dieselbe Messung mit dem Code vom Beginn von KI2f)
Frieden „normal“ 180 min (`--hindernis`), Krieg ab Minute 60 120 min (`--krieg`), „leicht“ 120 min, „schwer“ 180 min, `--passiv`
8 Welten 120 min. In der Simulation kann sich der Spieler ab Minute 40 wehren – die Kriegssperre (A) ändert dort also nichts.
| Ziel | vorher | nachher | |
|---|---|---|---|
| Z1 Soldaten nach 30 min Krieg / jede Eroberin | 98 % / ja | 98 % / ja | ✓ |
| Z1 Welten mit Angriffswelle | 14/16 | 14/16 | ✓ |
| Z1 Kriegsschiffe je Welt | 1,6 | 1,3 | ✓ (≥ 1) |
| Z1 hungernde Häuser im Krieg ≤ 10 % | 5 % | 5 % | ✓ |
| Z2 Eroberin ab Minute 60 mit Soldaten | 16/16 | 16/16 (alle Zeitpunkte bis 180 min) | ✓ |
| Z2 Eroberin mit Werft hat ein Kriegsschiff | nein | nein (13 von 14 nach 180 min) | ✗ wie vorher |
| Z2 kein Angriff ohne Vorwarnung | 0 | 0 | ✓ |
| Z3 Ø Einwohner nach 60 min | 329 | 335 | ✓ |
| Z3 Bürger nach 90 min ≥ 2/3 | 75 % (Krieg 73 %) | **77 %** (Krieg 71 %) | ✓ |
| **Kaufleute nach 120 min ≥ 1/4** | **6 %** (3/48; Krieg 0 %) | **13 %** (6/48; Krieg 4 %) | ✗ |
| **Kaufleute nach 180 min ≥ 1/2** | **15 %** (7/48) | **35 %** (17/48) | ✗ |
| Z3 festgefahren | 0 bis 120 min, 2 bis 180 min (Krieg 1) | 1 bis 120 min, 3 bis 180 min (Krieg 2) | ✗ |
| Z3 Hunger ≤ 10 % (höchster Anteil ab Minute 60) | 5 % | 3 % | ✓ |
| Z3 keine Pleite (im Minus) | nach 120 min 1, nach 180 min 5 (tiefster −3 821); Krieg 3 | nach 120 min **0**, nach 180 min 3 (tiefster −7 766); Krieg 3 (tiefster −137) | ✗ |
| Z4 Schiffe Ø ≥ 1,8 nach 120 min | 2,00 (Krieg 2,06) | 1,85 (Krieg 1,96) | ✓ |
| Z5 `--passiv` 135–165 | 164 | 159 | ✓ |
| Z5 Bürger nach 90 min leicht < normal < schwer | 67 % / 75 % / 77 % | 60 % / 77 % / 69 % | ✗ (schwer < normal) |
| Z5 Kaufleute leicht < normal < schwer, nach 120 min | 0 / 6 % / 4 % | 0 / 13 % / **21 %** | ✓ |
| Z5 Kaufleute nach 180 min | – / 15 % / 10 % | – / 35 % / 23 % | ✗ (schwer < normal) |
| Z5 Einwohner nach 120 min leicht < normal < schwer | 311 / 370 / 368 | 299 / 383 / 392 | ✓ (knapp) |
| Z6 KI je Spielschritt Ø / Spitze (8 Welten, `--wdh 3`, allein) | 0,130 / 14,8 ms | für KI2f nicht gemessen, siehe KI3 oben | – |

Hindernisse nachher (Frieden, „normal“): nach 120 min 6 mit Kaufleuten, 22 betroffen – Kirche nicht gebaut 10, Badehaus gesperrt
(< 210 Bürger) 4, Werkzeug zum Ausbau 2, Baumaterial gesperrt 2, Kakao 1, unzufrieden 2 …; nach 180 min 17 mit Kaufleuten,
18 betroffen – Badehaus gesperrt 7, Kirche nicht gebaut 5, sonst je 1. Kassenbuch nach 120 min (Taler je Minute und Gegner):
Steuern 800 (vorher 762), Betriebe −311, Dienste −239, Militär −29, Handel +53/−189 (vorher −200), Bauen −78.
Messprotokolle (nicht im Projekt): Arbeitsordner der Sitzung, `ki2f/` (b0-* = vorher, G-* = nachher, fair*.log, diag3.ts).

### Was offen bleibt (ehrlich, mit Zahlen)
- **Kaufleute verfehlt:** nach 120 min 13 % statt 25 %, nach 180 min 35 % statt 50 % (vorher 6 % / 15 %). Die verbleibenden
  Hindernisse: Die Gegner haben nach 120 min im Mittel 9 Bürgerhäuser; für das Badehaus braucht es 14 volle (210 Bürger), und
  die Nahrung, Stoffe und Tabakwaren für mehr Bürger liefern die Betriebe nicht (nach 120 min sind ≈ 40 % aller Betriebe
  „erschöpft“ oder „ohne Rohstoff“: Weide, Felder und Wild nachgewachsen zu langsam, Webereien ohne Wolle). Die Kirche kostet mit
  Material ≈ 2 700 Taler – bei ≈ 800 Talern Steuern und ≈ 580 Unterhalt je Minute bleibt wenig; Werkzeug zum Sofort-Preis frisst
  ≈ 120 Taler je Minute. Ein weiterer Schritt wäre eine eigene Werkzeug-Kette mit Eisen vom Händler als Pflicht und Betriebe mit
  freiem Weideland – das ist mehr als eine Nachbesserung.
- **„schwer“:** liegt bei den Kaufleuten nach 120 min vor „normal“ (21 % gegen 13 %), nach 180 min dahinter (23 % gegen 35 %) und
  bei den Bürgern nach 90 min dahinter (69 % gegen 77 %). „schwer“ hat bei 180 min mehr festgefahrene Städte (8: 3 × Hunger,
  2 × Abstieg, 3 × viel Geld ohne Bau) und 9 Gegner im Minus (tiefster −8 926); vorher 2 bzw. 1. Ursache nicht abschließend
  geklärt (mehr Häuser je Insel und höhere Einwohnergrenze bei gleichen Engpässen).
- **Pleite und festgefahren:** bei „normal“ bis 120 min 0 im Minus, danach einzelne Gegner nach Hunger mit großer Stadt (180 min:
  3, tiefster −7 766); festgefahren 1 bis 120 min (Hunger), 3 bis 180 min.
- **Z2 Kriegsschiff der Eroberin mit Werft:** wie vorher nicht in allen Welten (13 von 14 nach 180 min).
- **Fairness-Probe:** In 2 von 8 Welten verfiel die Vorwarnung der Eroberin (ihre Bilanz kippte), dort kam kein Krieg.


## KI2e (13.11.2026) – Behebungen aus der Prüfung von KI2d
Die unabhängige Prüfung von KI2d fand vier Fehler (Kriegskasse/Werft, Nahrung der Kolonie, Kirche ohne Bauplatz, zu viele
Pionierhäuser) und „schwer“ ohne Kaufleute. Behoben in `src/ai.ts` (Einzelheiten: `docs/OFFEN.md`, „Nachbesserung KI2e“):
- **Hunger zuerst:** Hungern mindestens 2 Häuser der Heimat, gibt es keine Kriegskasse; eine fehlende Werft zählt nur, wenn
  die KI sie gerade bauen darf (`werftErlaubt`). Vorher sperrten sich Kriegskasse und Werft gegenseitig, und die Ketten
  gegen den Hunger ruhten (Eroberin Welt 9: 48 von 65 Häusern hungerten).
- **Nahrung von der Kolonie** samt Vorprodukten als „nötig“ ab 350 Talern; **halbe Ketten** werden auf Kolonie und
  Heimat vervollständigt (`halbeKette`: Fleischerei zur Schweinezucht, Mühle und Bäckerei zum Getreide …).
- **Kirche/Badehaus:** Vorrang und Sparen nur, wenn der Dienst irgendwo hinpasst (`dienstPlatz`, Ergebnis 2 Minuten
  zwischengespeichert); sonst Platz schaffen (`platzSchaffen`): Kapelle oder Pionierhaus abreißen und sofort den Dienst
  dorthin setzen, oder das Gebiet mit einem Marktplatz erweitern (höchstens alle 10 Minuten).
- **Pionier-Bremse** (`pionierBremse`): keine neuen Wohnhäuser, solange das Baumaterial für Aufstiege gesperrt ist und mehr
  als 40 % (schwer 30 %) der Häuser Pioniere sind; bei „leicht“ keine Bremse (Wert `kiBremse` in `src/schwierigkeit.ts`).
- Weitere Ursachen aus eigener Diagnose (Blocker-Statistik je Haus): Heimat-Kontor ohne Ankerplatz (die Route einer
  Kolonie blieb für immer stehen – jetzt `anlegbar` beim Gründen und Lenken in Etappen bei „Kein Seeweg“); Verkauf von
  Überschüssen bei Hunger mit leerer Kasse; keine Aufstiege, solange der Nahrungsvorrat messbar sinkt; Stau-Marktplatz auch
  beim strengen Sparen; Werkzeug/Steine für fertige Aufstiege schon ab 400 Talern; Kolonie-Ketten für Aufstiegswaren ab
  600 Talern; Alkohol-Kette auch beim Sparen; für eine dritte Insel nur sparen, wenn der Heimat eine Ware fehlt;
  „leicht“ kauft Aufstiegswaren erst mit voller Reserve (`kiGeschickt`).
- **ki-sim:** „festgefahren“ auch bei über 20 % hungernden Häusern länger als 15 Minuten und bei über 3 000 Talern ohne Bau
  oder Aufstieg länger als 20 Minuten; eigene Zählung der Städte mit über 20 % hungernden Häusern.
- **ki-test:** neue Prüfungen (Abschnitt 21) für Kriegskasse bei Hunger, Nahrung und halbe Ketten auf der Kolonie, Kirche
  ohne Bauplatz, Abriss für die Kirche, Pionier-Bremse.
- **Unterlagen:** ANFORDERUNGEN (Steuern der Gegner) und OFFEN (Söldner sind ein Sonderrecht) richtiggestellt.
- **kampf-test:** Die Messung der Trefferchance (Abschnitt 1) lässt die Bauentscheidungen des Gegners ruhen – sie zogen
  Zufallszahlen aus demselben Generator, und die KI-Änderungen verschoben das Ergebnis (Steinturm 8,4 → 9,3 Schüsse bei
  gleichen Kampfregeln; ohne KI messen alter und neuer Stand dasselbe: 5,4 / 8,0).
- **Prüfungen:** `tsc` und `vite build` ohne Fehler, alle 14 `scripts/*-test.ts` „Alle Prüfungen bestanden“, smoke
  (`PORT=4192`) „FEHLER: keine“, 198/198 Gebäude nach dem Neuladen.

### Messung KI2e (16 Welten × 3 = 48 Gegner, 120 min; „vorher“ = Prüfung von KI2d bzw. derselbe alte Code mit der neuen Erkennung)
| Ziel | vorher | nachher | |
|---|---|---|---|
| Z1 Soldaten nach 30 min Krieg / jede Eroberin | 98 % / ja | 98 % / ja | ✓ |
| Z1 Welten mit Angriffswelle | 15/16 | 14/16 | ✓ |
| Z1 Kriegsschiffe je Welt | 1,6 | 1,6 | ✓ |
| Z1 hungernde Häuser im Krieg ≤ 10 % | 13 % ✗ | 5 % | ✓ |
| Z2 Eroberin ab Minute 60 mit Soldaten, kein Angriff ohne Vorwarnung | ✓ / 0 | ✓ / 0 | ✓ |
| Z2 Eroberin mit Werft hat ein Kriegsschiff | nein (7 von 8) | nein | ✗ wie vorher |
| Z3 Ø Einwohner nach 60 min | 314 | 329 (Krieg 329) | ✓ |
| Z3 Bürger nach 90 min ≥ 2/3 | Frieden 69 %, Krieg 65 % ✗ | Frieden 75 %, Krieg 73 % | ✓ |
| Z3 Kaufleute nach 120 min ≥ 1/4 | Frieden 10 %, Krieg 6 % | Frieden 6 %, Krieg 0 % | ✗ (schlechter) |
| Z3 festgefahren (neue Erkennung) | Frieden 7 (alle Hunger) | Frieden 0, Krieg 1 | ✗ knapp |
| Städte mit über 20 % hungernden Häusern (zu einem Zeitpunkt ab Minute 60) | Frieden 8, Krieg 9 (nach 120 min) | Frieden 2, Krieg 2 | |
| Z3 keine Pleite (im Minus ab Minute 60) | 1 | Frieden 1 (−387), Krieg 3 (bis −606) | ✗ |
| Z4 Schiffe Ø ≥ 1,8 | Frieden 1,75 ✗, Krieg 2,04 | Frieden 2,00, Krieg 2,06 | ✓ |
| Z5 `--passiv` 135–165 | 160 | 164 | ✓ |
| Z5 Einwohner leicht < normal < schwer (120 min) | 314 / 364 / 373 | 311 / 370 / 368 | ✗ (schwer ≈ normal) |
| Z5 Bürger nach 90 min leicht < normal < schwer | 81 % / 69 % / 67 % ✗ | 67 % / 75 % / 77 % | ✓ (knapp) |
| Z5 Kaufleute nach 120 min leicht < normal < schwer | 0 / 10 % / 0 | 0 / 6 % / 4 % | ✗ |
| Z6 KI je Spielschritt Ø / Spitze (8 Welten, `--wdh 3`, allein) | 0,142 / 15,1 ms | 0,130 / 14,8 ms (Anfangsstoß 3,85 ms) | ✓ |

Messprotokolle (nicht im Projekt): Arbeitsordner der Sitzung, `ki2e/` (f6 = Frieden, k4 = Krieg, l2 = leicht, s3 = schwer,
p1 = passiv, z6 = Rechenzeit, basis-f = alter Code mit neuer Erkennung, diag2.ts = Blocker je Haus).

### Was offen bleibt (ehrlich, mit Zahlen)
- **Kaufleute (Z3, 25 %) verfehlt und eher schlechter:** In 7 Friedensläufen mit dem neuen Code hatten 1–5 von 48 Gegnern
  Kaufleute (Mittel 2,7), im Krieg 0–4; der alte Code 5 bzw. 3 (je ein Lauf). Die Streuung zwischen Läufen ist bei so
  kleinen Zahlen groß (Zufall der Welt ändert sich mit jedem Bau). Gemessene Engpässe (Blocker-Statistik je Haus): Für die
  Kirche braucht ein Gegner 150, für das Badehaus 210 Bürger (10 bzw. 14 volle Häuser) – nach 120 min haben die Gegner im
  Mittel 8 Bürgerhäuser; davor warten Siedlerhäuser 30–50 Minuten auf Tabakwaren/Gewürze oder Alkohol, die weder die Heimat
  noch die Kolonie in Menge erzeugt (die Kolonie-Karren stauen, ein Routenschiff fährt zu wenig); die Kasse liegt meist bei
  300–900 Talern, Aufstiegswaren beim Händler bekommen davon kaum etwas.
- **Z5 schwer > normal** nur bei den Bürgern nach 90 min (77 % gegen 75 %), nicht bei Einwohnern (368 gegen 370) und
  Kaufleuten. „schwer“ hat mehr Häuser (× 1,1) und mehr Startgeld, aber dieselben Engpässe wie „normal“.
- **Pleite:** einzelne Gegner nach 120 min im Minus (Krieg 3 von 48, tiefster −606) – nach Hunger mit großer Stadt fällt die
  Steuer unter den Unterhalt.
- **Festgefahren:** im Krieg 1 (ein Baumeister, dessen Insel nach dem Wild keine Nahrung mehr hergibt: 45 von 53 Häusern
  hungern ab Minute 79).
- **Z2 Kriegsschiff der Eroberin mit Werft:** wie vorher nicht in allen Welten.


## Was passiert ist
- 06.11.2026: Der Nutzer hielt die Arbeit an; KI2b/KI2c lagen nur als Patch in diesem Ordner.
- 12.11.2026 (KI2d): Patch eingespielt (Commits „KI2b …“ und „KI2c …“ auf dem Stand `fff3baa`), die Patch-Datei ist entfernt.
  Ein erster KI2d-Lauf brach durch einen Neustart ab; seine zwei Zwischenstände sind übernommen. Danach am Wachstum
  weitergearbeitet (Ursachen und Änderungen: `docs/OFFEN.md`, Abschnitt „Nachbesserung KI2d“). Diagnose und Umbauplan
  von KI2b: `ki2-diagnose-plan.md` (bleibt als Nachschlagewerk).
- KI2d wurde unabhängig geprüft (Befund siehe KI2e oben). 13.11.2026 (KI2f): Kriegssperre nach der Entscheidung des Nutzers und Arbeit an den Kaufleuten (oben); KI2e und KI2f sind noch nicht geprüft und noch nicht mit dem Hauptzweig zusammengeführt.

## Ausgangsstand nach dem Einspielen (eigene Messung, 8 Welten × 3 Gegner, „normal“, 120 min)
- Frieden: Einwohner nach 60 min Ø 334, Bürger nach 90 min 33 %, Kaufleute 0 %, im Minus 2, Spitze 14,1 ms (ruhig).
- Krieg (Lauf vom selben Stand): Soldaten nach 30 min Krieg 100 %, Wellen 8/8, Kriegsschiffe 1,8 je Welt, Hunger 7 %,
  Bürger nach 90 min 46 %, Kaufleute 0 %.

## Messung nach KI2d (16 Welten × 3 = 48 Gegner, „normal“, 120 min; Z5 mit 8 Welten)
| Ziel | Ergebnis | |
|---|---|---|
| Z1 Krieg: nach 30 min Krieg ≥ 2/3 mit Soldaten, Eroberin immer | 47/48 (98 %), jede Eroberin | ✓ |
| Z1 Angriffswelle in ≥ 2/3 der Welten (60 min Krieg) | 15/16 | ✓ |
| Z1 Kriegsschiffe ≥ 1 je Welt, bewaffnet | 1,6 je Welt, bewaffnet | ✓ |
| Z1 hungernde Häuser ≤ 10 % | höchstens 13 % (eingespielter Stand auf denselben 16 Welten: 10 %) | ✗ |
| Z2 Eroberin ab Minute 60 mit Soldaten | 16/16 zu allen Zeitpunkten | ✓ |
| Z2 Eroberin mit Werft hat ein Kriegsschiff | 7 von 8 (eine hatte ihres kurz vor Minute 120 verloren) | ✗ knapp |
| Z2 Vorwarnung vor jedem Angriff | 0 Angriffe ohne Vorwarnung | ✓ |
| Z3 Ø ≥ 300 Einwohner nach 60 min | 314 | ✓ |
| Z3 Bürger nach 90 min bei ≥ 2/3 | Frieden 69 % (33/48) ✓, Krieg 65 % | ✓/✗ |
| Z3 Kaufleute nach 120 min bei ≥ 1/4 | Frieden 10 % (5/48), Krieg 6 %; nach 150 min 13 % | ✗ |
| Z3 keine festgefahrene Stadt | Frieden 1, Krieg 0 (nach 150 min 6) | ✗ |
| Z3 hungernde Häuser ≤ 10 % (Frieden) | höchstens 8 % | ✓ |
| Z3 kein Gegner dauerhaft im Minus | nach 60/90 min keiner; nach 120 min je 1 von 48 (Frieden −909, Krieg −451) | ✗ |
| Z4 Schiffe Ø ≥ 1,8 | Frieden 1,75, Krieg 2,0 (8 Welten: 1,88) | ✗ knapp |
| Z5 `--passiv` ≈ 150 ± 10 % | 162 | ✓ |
| Z5 leicht < normal < schwer | Einwohner 297/388/365, Soldaten 1,8/3,5/5,8 | ✗ (schwer < normal bei Einwohnern) |
| Z6 KI je Spielschritt Ø ≤ 0,2 ms | 0,14 ms | ✓ |
| Z6 Spitzen ≤ 20 ms (ruhig) | KI je Spielschritt höchstens 14,5 ms (8 Welten, `--wdh 3`, allein auf der Maschine); Bau-Entscheidung Ø 0,42 ms, Anfangsstoß 3,3 ms. Unter paralleler Last (3–4 Messläufe zugleich) 22–35 ms | ✓ |
| Logiktests | alle 14 `scripts/*-test.ts` „Alle Prüfungen bestanden“ (ki-test um KI2d erweitert) | ✓ |
| smoke (`PORT=8950 node scripts/smoke.mjs …`) | „FEHLER: keine“, 173/173 Gebäude nach dem Neuladen; tsc und vite build ohne Fehler | ✓ |

Messprotokolle (nicht im Projekt): Arbeitsordner der Sitzung, `ki2d/f1-*.log`.

## Warum Kaufleute selten bleiben (Zahlen)
- Badehaus erst ab 210 Bürgern (14 volle Bürgerhäuser), Kirche ab 150; nach 90 min haben die Gegner im Mittel 6 Bürgerhäuser.
- 14 Bürgerhäuser brauchen dauerhaft etwa 10 t Alkohol, 10 t Stoffe und je 7 t Gewürze/Tabakwaren je Minute zusätzlich
  zu den Siedlern; die Heimatinseln haben dafür selten Platz, Kolonien erzeugen wenig (Plantagen warten auf Karren).
- Wo es klappt (5 von 48), kommen die ersten Kaufleute zwischen Minute 90 und 120.

## Nächste Schritte
1. Unabhängige Prüfung von KI2f (Ziele oben, Regeln in CLAUDE.md, vor allem die Kriegssperre).
2. Offene Punkte: Kaufleute (Badehaus braucht 14 volle Bürgerhäuser – Nahrung, Stoffe, Tabakwaren für mehr Bürger; Werkzeug-Kette
   statt Sofort-Kauf; Betriebe mit freiem Weideland), „schwer“ stabil vor „normal“, einzelne Pleiten nach Hunger.
3. Danach ins Spiel übernehmen und veröffentlichen.

## Frühere Prüfung (KI2b, vor KI2c – nur noch zur Geschichte)
{
 "ok": false,
 "maengel": [
  {
   "schwere": "wichtig",
   "ziel": "Z1",
   "datei": "src/combat.ts",
   "text": "Die Kriegsschiffe der Gegner haben fast nie Kanonen an Bord, deshalb gibt es keinen einzigen Angriff nur mit Kriegsschiffen. In ki-sim --krieg (8 Welten) waren es 0 Seeangriffe, im Frieden (--liste) ebenfalls 0. Ein eigener Messlauf (4 Welten, Krieg) zeigt die Kanonen je Kriegsschiff: [0,0], [3,0,0], [8,0,0], [0], [0,0], und im Lager liegen immer 0 Kanonen. Ursache in warships(): Kanonen kauft die KI nur mit dem Geld über MIL_RESERVE (800) zu je ca. 476 Taler, also erst ab rund 1 300 Talern. Die Gegner haben aber meist 200 bis 900 Taler. Außerdem bricht hungert() das Bewaffnen ab. seaAttack() verlangt mindestens 4 Kanonen und springt daher nie an. Der Kennwert ‚3,1 Kriegsschiffe je Welt‘ zählt also unbewaffnete Hüllen. Die Angabe in docs/OFFEN.md (‚auch Angriffe nur mit Kriegsschiffen‘) ließ sich nicht nachvollziehen."
  },
  {
   "schwere": "wichtig",
   "ziel": "Z1",
   "datei": "src/combat.ts",
   "text": "Gerade die Eroberin ist im Krieg kaum eine Bedrohung. In 3 von 4 Messwelten hat sie nach 60 Minuten Krieg genau 1 Soldaten und in keiner Welt eine Angriffswelle (wellen 0). Angreifer war fast immer der Baumeister. Ursache in mercenary(): Ab dem zweiten Söldner muss die Kasse 400 + 612 Taler halten. Die Eroberin hat aber meist 200 bis 800 Taler. Formal ist Z1 erfüllt: 92 % der Gegner haben Soldaten, und jede Welt hat eine Welle, aber in 7 von 8 Welten genau eine in 60 Minuten Krieg. Diese eine Welle zerstörte die unverteidigte Spieler-Stadt der Simulation. Danach gab es kein Ziel mehr."
  },
  {
   "schwere": "wichtig",
   "ziel": "Z3",
   "datei": "src/ai.ts",
   "text": "Das Wachstum ist weiter verfehlt und teils schlechter als vorher. Gemessen mit ki-sim --liste, normal, 8 Welten: Einwohner Ø 335/331/338 nach 60/90/120 min. Die Städte stehen von Minute 60 bis 120 still, obwohl die Grenze von 670 auf 1 450 steigt. Bürger nach 90 min bei 5 von 24 Gegnern (21 %, Ziel 2/3), nach 120 min bei 8 von 24 (33 %, vorher 17 von 36 = 47 %). Kaufleute 0 von 24 (Ziel ≥ 1/4). Das Baumaterial am Kontor ist in 67 % aller Bau-Entscheidungen gesperrt (im Krieg 69 %). Die Aufstiege bleiben also meist blockiert. Nur ‚Ø ≥ 300 nach 60 min‘ ist erfüllt (335)."
  },
  {
   "schwere": "wichtig",
   "ziel": "Z1/Z3",
   "datei": "src/ai.ts",
   "text": "Zu viele Häuser hungern. Im Krieg (--krieg) sind es höchstens 15 % nach 90 min und 12 % nach 120 min (Ziel ≤ 10 %, vorher 2 %). Einzelne Städte trifft es stark: Baumeister W0 mit 42 von 87 Häusern nach 60 min, Händler W3 mit 35 von 76 nach 120 min. Im Frieden höchstens 9 % (knapp im Ziel)."
  },
  {
   "schwere": "klein",
   "ziel": "Z3",
   "text": "Einige Gegner gehen pleite. Bei normal sind nach 120 min 2 von 24 im Minus (kleinster Stand −1 365, vorher 0). Bei schwer sind es 3 von 18, der tiefste Stand −3 031."
  },
  {
   "schwere": "klein",
   "ziel": "Z2",
   "text": "Die Eroberin hält im Frieden nicht immer Truppen. Nach 60 min haben 7 von 8 Eroberinnen Soldaten, meist nur einen. Kriegsschiff: Nach 120 min haben nur 3 der 4 Eroberinnen mit Werft eines, und diese sind unbewaffnet (siehe oben). Die Vorwarnung kommt weiter vor jedem Angriff (0 Angriffe ohne Vorwarnung) ✓."
  },
  {
   "schwere": "klein",
   "ziel": "Z6",
   "datei": "src/game.ts",
   "text": "Die Rechenzeit-Spitze liegt über der Grenze. KI je Spielschritt höchstens 21,1 ms (liste), 23,7 (krieg), 24,6 (leicht) und 26,7 (schwer), Grenze 20 ms. Gemessen unter Parallellast. Der Mittelwert 0,13 ms ist ✓. Der Bauer hat das selbst als offen benannt (Neuberechnung nach dem Bauen)."
  },
  {
   "schwere": "klein",
   "ziel": "Z5",
   "text": "Die Stufen unterscheiden sich in der Rüstung gut (Soldaten Ø 3,3 / 6,5 / 8,8 für leicht/normal/schwer), in den Einwohnern kaum (310 / 338 / 343). Bei schwer erreicht niemand Kaufleute (laut Vorgabe ‚bis Aristokraten‘), und Bürger gibt es nur bei 6 von 18. --passiv: Ø 163 Einwohner ✓, einzelne Gegner aber bis 231."
  }
 ],
 "messung": "Eigener Worktree (detached e70f1f6, node_modules per Symlink), inzwischen wieder entfernt. Am Branch wurde nichts geändert.\n\nPrüfungen:\n- tsc ✓, vite build ✓\n- Alle 14 scripts/*-test.ts ✓, darin ki-test mit den neuen KI2b-Prüfungen\n- smoke.mjs ✓ („FEHLER: keine“, 171/171 Gebäude nach dem Neuladen)\n- SAVE_VERSION bleibt 6, neue Felder sind optional, der Test für alte Spielstände ist grün\n- src/ui*, src/render* und trade.ts sind nicht angefasst\n\nErgebnisse ki-sim (Schwierigkeit normal, 8 Welten, 120 min):\n\n--liste:\n- Einwohner nach 60/90/120 min: 335/331/338\n- Bürger: 5/24 nach 90 min, 8/24 nach 120 min; Kaufleute 0\n- Baumaterial gesperrt in 67 % der Entscheidungen\n- Schiffe Ø 1,96 (Z4 ✓), Soldaten 21/24\n- Eroberin: Soldaten nach 60 min 7/8; mit Werft und Kriegsschiff 3 von 4\n- Wellen in 7/8 Welten, 0 Seeangriffe, 0 Angriffe ohne Vorwarnung\n- Hunger höchstens 9 %, im Minus 2/24, keine festgefahrene Stadt\n- KI je Spielschritt Ø 0,131 ms, Spitze 21,1 ms\n\n--krieg:\n- nach 30 min Krieg 22/24 mit Soldaten, jede Eroberin mit Soldaten\n- Wellen in 8/8 Welten (1,1,1,1,1,5,1,1), 0 Seeangriffe\n- Kriegsschiffe 3,1 je Welt\n- Hunger 15 % (✗)\n- Spitze 23,7 ms\n\nEigener Messlauf (4 Welten, Krieg):\n- Kriegsschiffe fast ohne Kanonen, Kanonen im Lager immer 0\n- Die Eroberin bleibt meist bei 1 Soldaten und greift nie an\n- Die Spieler-Attrappe der Simulation ist nach einer Welle zerstört\n\nWeitere Läufe:\n- --passiv: Ø 163 Einwohner ✓, Spitze 18,1 ms\n- leicht (6 Welten): 310 Einwohner, Soldaten Ø 3,3\n- schwer (6 Welten): 343 Einwohner, Soldaten Ø 8,8, 3/18 im Minus\n\nKein Gemogel gefunden:\n- Die Söldner sind als Abwandlung dokumentiert und laufen im echten Spiel über tickAIMilitary.\n- Die Spieler-Stadt in ki-sim ab Minute 40 ist nur ein Angriffsziel.\n- Fairness bleibt: die Einwohner-Grenze (popGrenze) ist unverändert, die Vorwarnung kommt vor jedem Angriff.\n\nFazit: Rüsten im Krieg ist deutlich besser

