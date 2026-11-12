# Arbeitsstand KI2 (Computergegner) – Stand 12.11.2026 (KI2d)

## Was passiert ist
- 06.11.2026: Der Nutzer hielt die Arbeit an; KI2b/KI2c lagen nur als Patch in diesem Ordner.
- 12.11.2026 (KI2d): Patch eingespielt (Commits „KI2b …“ und „KI2c …“ auf dem Stand `fff3baa`), die Patch-Datei ist entfernt.
  Ein erster KI2d-Lauf brach durch einen Neustart ab; seine zwei Zwischenstände sind übernommen. Danach am Wachstum
  weitergearbeitet (Ursachen und Änderungen: `docs/OFFEN.md`, Abschnitt „Nachbesserung KI2d“). Diagnose und Umbauplan
  von KI2b: `ki2-diagnose-plan.md` (bleibt als Nachschlagewerk).
- Noch nicht unabhängig geprüft und noch nicht mit dem Hauptzweig zusammengeführt.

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
1. Unabhängige Prüfung von KI2d (Ziele oben, Regeln in CLAUDE.md).
2. Offene Punkte: Kolonien wachsen lassen (Häuser auf Kolonien, mehr Karren), Kosten senken bei dauerhaft negativer
   Bilanz, Hausgrenze nach dem Vorbild, Hunger im Krieg, „schwer“ mit mehr Einwohnern als „normal“.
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

