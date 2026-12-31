// Computergegner: suchen eine Insel, gründen ein Kontor und bauen eine Siedlung –
// nach denselben Regeln und Kosten wie der Spieler (kein Schummeln – einzige Ausnahme sind die Söldner in src/combat.ts,
// eine dokumentierte Abwandlung vom Vorbild, siehe docs/ABGLEICH-1602.md).
//
// Damit ihre Städte auf Dauer tragen:
//  - Wege: Gleich nach der Gründung entsteht im Kern ums Kontor (12 Felder) ein Wegeraster,
//    auch durch Wald. Danach wächst es nur Stück für Stück: Steht ein neues Wohnhaus nicht an
//    einer Straße, verlängert die KI zuerst das Raster bis dorthin. Häuser stehen in den Blöcken
//    zwischen den Rasterlinien, damit dort später Straßen Platz haben. Betriebe kommen an Plätze am
//    Wegenetz des Kontors, in Reichweite der Marktkarren; wo ein Weg fehlt, legt die KI eine kurze
//    Anschlussstraße. Auch jeder Marktplatz hängt an diesem einen Netz (ein eigenes Netz am Marktplatz
//    ließ Waren liegen). Staut es sich, baut die KI einen weiteren Marktplatz – jeder bringt einen Karren mit.
//  - Nahrung: Gezählt wird, was die angeschlossenen Betriebe wirklich liefern. Neue Häuser gibt es nur,
//    solange die Nahrung auch die Bewohner satt macht, die noch einziehen werden.
//  - Kasse: Waren für die Bewohner kauft die KI beim Händlerschiff nur mit voller Kasse, Baustoffe (Holz,
//    Werkzeug, Steine) schon mit wenig Geld – beim Händler kosten sie 105 %, am Kontor sofort 140 % (der
//    Sofort-Kauf von Werkzeug war der größte Kostenfresser). Im Minus darf im Spiel niemand bauen (auch kein
//    Wohnhaus); dann verkauft die KI Überschüsse (Holz, Werkzeug …), bis wieder Guthaben da ist. Hungern
//    Häuser, kauft sie Nahrung am Kontor nach.
//  - Rüsten: Ab 200 Siedlern rüstet die Eroberin, die anderen bei Gefahr oder als große Stadt; fehlen Burg
//    oder Soldaten, spart die KI dafür (mustArm).
//  - Marktkarren: Sie holen zuerst, wovon am meisten bereitliegt – also Holz. Ist das Holzlager voll,
//    reißt die KI überzählige Holzfäller ab, sonst bliebe die Nahrung liegen.
//  - Rechenzeit: Die Gegner denken versetzt (nicht alle im selben Rechenschritt), prüfen zuerst
//    Freischaltung, Geld und Material und suchen Bauplätze nur im eigenen Land. Die Küstenplätze
//    einer Insel werden nur einmal berechnet. Die Überfahrt plant die KI in kurzen Etappen über eine
//    grobe Seekarte, und den Start (Insel wählen, Platz planen, losfahren) verteilt sie auf drei Schritte.
//
// Wachsen wie im Vorbild (Paket KI2):
//  - Bedarfs-Planer: Aus den Stufen (TIERS) liest die KI, welche Waren ihre Bewohner verbrauchen und für
//    den nächsten Aufstieg brauchen, und welche öffentlichen Gebäude dafür in der Nähe stehen müssen. Fehlt
//    eine Ware, setzt sie die ganze Kette – vom Rohstoff zum Endprodukt (z. B. Alkohol über Weingut, über
//    Zuckerrohr und Rumbrennerei oder über Getreide und Brauerei, je nachdem, was auf der Insel wächst).
//  - Was auf der eigenen Insel nicht wächst, kauft sie zuerst mit Aufträgen beim Händlerschiff. Ab etwa
//    150 Einwohnern und 3 000 Talern gründet sie ein zweites Kontor auf einer Insel, auf der die Mangelware
//    wächst (Phase „erweitern“), baut dort die Kette und holt die Ware mit einer Handelsroute heim.
//    Ab 120 Siedlern (und nach der zweiten Insel oder bei Gefahr) baut sie eine kleine Werft für ein zweites Schiff.
//  - Jeder Gegner hat einen Charakter (PERSOENLICHKEITEN): Händler, Eroberin oder Baumeister.
//    Er wirkt auf das Bautempo, die Zahl der Soldaten und die Lust auf Krieg.
//  - Tempo: Die Gegner wachsen nicht davon – höchstens Spieler-Einwohner × 1,3 + 150 (Schwierigkeit
//    „normal“; leicht weniger, schwer mehr). Wie hoch sie aufsteigen und wie viele Inseln sie besiedeln,
//    regelt die Schwierigkeit (src/schwierigkeit.ts, kiGrenzen).
//  - Fairer Start: Die erste Insel wählen sie erst nach 3 bis 6 Minuten (oder sobald der Spieler sein
//    erstes Kontor hat), nie die Heimatinsel des Spielers und nur in der Nähe der eigenen Startecke.
//  - Kontor verloren: Mit einem Schiff, das Baumaterial geladen hat, gründen sie neu; steht noch ein Marktplatz,
//    holt ein Handelsschiff das Material aus dessen Lager (KI2b); sonst fahren ihre Schiffe künftig unter Piratenflagge.
//  - Militär und Krieg stehen in src/combat.ts (tickAIMilitary); die Bauten dafür (Burg, Türme,
//    Waffenschmieden, Werft) setzt diese Datei.
//
// Nachbesserung KI2b (gemessen mit scripts/ki-sim.ts):
//  - Freischaltungen bleiben wie beim Spieler, auch wenn Häuser wieder absteigen (Player.best in game.ts).
//  - Steuern stellt die KI wie ein Spieler ein (taxes): fehlen Waren, senkt sie den Satz, sind alle versorgt, hebt sie ihn.
//  - Stoffe und Alkohol der Siedler sind Grundbedarf: ihre Ketten wachsen im nötigen Teil, die Weide der Schafe bleibt
//    frei, Alkohol sperrt den Aufstieg der Pioniere nicht mehr, Grundbedarf kauft sie notfalls beim Händler.
//  - Werkzeug: Schmiede früh, Eisen am Kontor (1 Eisen → 2 Werkzeug), Werkzeug beim Händler auf Vorrat.
//  - Locker bauen (sonst bricht die Pest aus), keine doppelten Werkstätten, nicht zu viele Felder um eine Mühle.
//  - Werft und zweites Schiff nach der zweiten Insel; Söldner ohne Burg (combat.ts); Kontor verloren, aber
//    ein Marktplatz steht: neu gründen oder nach 10 Minuten aufgeben.
//
// Nachbesserung KI2c (gemessen mit scripts/ki-sim.ts):
//  - Sparziel (sparziel): Für große Käufe – weitere Insel, Werft und zweites Schiff, im Krieg Söldner, Werft und ein
//    bewaffnetes Kriegsschiff, bei der Eroberin ihr Kriegsschiff – bleibt Geld in der Kasse. Bis dahin baut die KI nur,
//    was die Bewohner zum Leben brauchen (trotzSparen). Vorher ging jedes Geld sofort in kleine Käufe.
//  - Krieg (kriegskasse): Fehlen Soldaten oder ein bewaffnetes Kriegsschiff, ruht das Wachsen.
//  - Vorrat ersetzt keine Erzeugung: Aufstiege und Mangel richten sich danach, wie lange der Vorrat die Lücke füllt
//    (vorher stiegen bei vollem Stofflager so viele Häuser auf, dass die Stadt danach einbrach).
//  - Nahrung: Brot-Kette auch bei vollem Lager, höchstens drei Getreidefarmen je Mühle, Hausbau nur, wenn die Betriebe
//    die Bewohner auf Dauer satt machen, Marktplatz bei Stau der Karren, Nahrung von einer Kolonie, wenn die Heimat
//    keinen Platz mehr hat; hungernde Häuser senken die Steuern nicht.
//  - Aufstieg: kleine Vorräte der Aufstiegswaren schon mit wenig Geld (Gewürze statt Tabakwaren), Ketten der Kolonie
//    dafür als nötig, Wirtshaus/Schule schon ab 5 wartenden Häusern, Kirche und Badehaus, wenn Bürger warten.
//
// Nachbesserung KI2e (gemessen mit scripts/ki-sim.ts, Einzelheiten in docs/OFFEN.md):
//  - Hunger zuerst: bei hungernden Häusern keine Kriegskasse, eine fehlende Werft zählt nur, wenn sie gebaut werden darf.
//  - Kolonie: Nahrung als nötig (ab 350 Talern), halbe Ketten vervollständigen (halbeKette), Routenschiff in Etappen.
//  - Kirche/Badehaus: Vorrang nur mit Bauplatz (dienstPlatz), sonst Platz schaffen (platzSchaffen: Abriss oder Marktplatz).
//  - Erst aufsteigen, dann ausbreiten (pionierBremse, Anteil je Schwierigkeit).
//
// Nachbesserung KI2f (Kaufleute; gemessen mit scripts/ki-sim.ts --hindernis, Einzelheiten in docs/arbeitsstand/KI2-STAND.md):
//  - Zweites Handelsschiff auf der Kolonie-Route (weitereRoute), für eine Gründung wieder frei (freeShip).
//  - Kirche/Badehaus: Vorrang auch im Krieg, sobald die halbe Soll-Zahl an Soldaten da ist (Werft und Kriegsschiff der
//    Eroberin warten); einmal 10 Minuten länger, wenn schon die Hälfte des Geldes da ist; beim strengen Sparen dafür nur
//    das Ziel und Nahrung/Holz in der Not (trotzSparen); Kakao beim Händler erst, wenn Kirche und Badehaus Bürger erreichen.
//  - Aufstiegs-Vorschau (assess) nur für Häuser, die gerade aufsteigen könnten, und nur ihr Mehrverbrauch; sperrt die
//    Nahrung die Aufstiege der Bürger, entstehen neue Nahrungsbetriebe (decide). Grund der Sperre: Brain.sperrGrund.
//
// Nachbesserung KI4 (Wachstum auf der großen Welt; gemessen mit scripts/ki-sim.ts, Einzelheiten in docs/arbeitsstand/KI2-STAND.md):
//  - Nur bauen, was der Platz hergibt: Farmen und Plantagen auf ergiebigem Boden (mindestErgiebig), keine Nahrungsbetriebe auf
//    einer Kolonie mit gefülltem Lager; dauerhaft Nutzloses abreißen (nutzlos), in Schulden überzählige Dienste (schuldenAbbau).
//  - Neue Flächen: Marktplätze auf Heimat und Kolonie für Nahrung, Stoffe, Alkohol (marktGrenze), auch mit langem Anschlussweg
//    (LINK_NEU); Pionierhäuser machen Platz für Marktplatz und Werft (platzFreimachen); eine Kolonie ohne Platz für eine Ware
//    (kolVoll) zählt nicht mehr als Lieferant, dafür kommt eine weitere Insel.
//  - Schiffe laden, was daheim am meisten fehlt (halte), ein drittes Handelsschiff ab zwei Kolonien (weitereRoute).
import { BUILDINGS, BUILD_GOODS, BuildingId, Cost, GoodId, KONTOR_LEVELS, PRICES, SHIPS, TIERS } from './data';
import { DOCK_RANGE, HUMAN } from './game';
import type { AIState, Building, Game, Player, Ship } from './game';
import { atWar, checkDefeat, imUeberfall, pirates, strength } from './combat';
import { dockAt, orders, removeOrder, route, setOrder, setRoute, slots, sofort, startRoute, priceRange } from './trade';
import type { RouteStop } from './trade';
import { kiGrenzen } from './schwierigkeit';
import { T, rng } from './world';
import { trockeneFlaeche } from './landhoehe';
import { sick } from './events';
import { FELD_PREIS, WEIDE_NACH, feldBedarf, hatFelder } from './felder';
import { village, villages } from './natives'; // (S4)
import { handelsBesuch, handelsfahrt } from './diplomatie'; // (M2)
import { nest } from './piraten'; // (M2)

/** Sekunden Spielzeit zwischen zwei Entscheidungen eines Gegners (Grundwert, der Charakter ändert ihn) */
export const THINK = 3;
/** Kern ums Kontor: hier entsteht das Wegeraster gleich nach der Gründung, auch durch Wald */
const CORE = 12;
/** Wegeraster: alle 4 Felder ein Weg, dazwischen 3 × 3 Felder Bauland */
const GRID = 4;
/** Beim Händler nur kaufen, wenn danach noch mehr als so viel Geld bleibt (der Charakter ändert es) */
const RESERVE = 2500;
/** So viele Wohnhäuser baut die KI mindestens bzw. höchstens (dazwischen je nach Inselgröße) */
const MIN_HOUSES = 40;
const MAX_HOUSES = 110;
/** Landfelder je Wohnhaus (Inselgröße → Hausgrenze) */
const LAND_PER_HOUSE = 28;
/** Ein weiterer Marktplatz für die Karren muss den Betrieben zusammen mindestens so viele Felder Weg ersparen */
const HUB_GAIN = 25;
/** … und wenn sich schon etwas staut, reicht weniger */
const HUB_GAIN_JAM = 10;
/** Anschluss eines Betriebs: höchstens so viel „Wegaufwand“ (freies Feld 2, Wald 5, alter Weg 1) */
const LINK_MAX = 16;
/** (KI4) … und zu einem neuen Marktplatz, der das Gebiet erweitert */
const LINK_NEU = 60;
/** (KI4) Ab so vielen Talern reißt die KI Pionierhäuser ab, um Platz für Marktplatz oder Werft zu schaffen (platzFreimachen) */
const FREIMACHEN_AB = 2000;
/** Nach einer vergeblichen Platzsuche so lange warten (Sekunden Spielzeit) */
const RETRY = 30;
/** Nahrung, die ein Einwohner je Minute isst (gleich für alle Stufen) */
const PER_HEAD = TIERS[0].consumes.nahrung ?? 0.1;
/** Fairer Start: die erste Insel frühestens nach so vielen Sekunden wählen (dazu Zufall bis zum Doppelten) */
const START_WAIT = 180;
/** Erste Insel nur im Umkreis so vieler Felder um die eigene Startecke (weiter weg kostet Punkte) */
const HOME_RANGE = 110;
/** Weitere Insel: ab so vielen Einwohnern und so viel Geld */
const EXPAND_POP = 150;
const EXPAND_MONEY = 3000;
const EXPAND_MONEY_DRINGEND = 2000;
/** Zweites Schiff (kleine Werft): ab so vielen Siedlern */
const WERFT_SETTLERS = 120;
/** Burg und Türme: ab so vielen Siedlern (wie für den Spieler) */
const MIL_SETTLERS = 200;
/** Für Nötiges (Holz, Nahrung, Wohnhäuser …) darf die Kasse bis auf so viel sinken */
const NOTGROSCHEN = 300;
/** (L4) So weit (mal Einwohnergrenze) darf es eine Stadt höchstens tragen, wenn viele Pionierhäuser zugleich aufsteigen */
const GRENZE_SPIEL = 1.6;
/** (KI2b) Umkreis der Weide einer Schaffarm (zum Quadrat), auf dem die KI möglichst keine Werkstätten baut */
const SHEEP_R2 = ((BUILDINGS.schaffarm.work ?? 4) + 1) ** 2;
/** (KI2b) höchstens so viele Häuser im Quadrat ±7 Felder um ein neues Wohnhaus (Pest bricht erst ab 16 im Umkreis aus) */
const DICHTE = 12;
/** Material, das das Schiff für ein neues Kontor und die ersten Betriebe mitnimmt */
const COLONY_LOAD: [GoodId, number][] = [['holz', 30], ['werkzeug', 8], ['stein', 16]];
const INF = 1 << 29;
/** Baustoffe: brauchen jeder Bau und jeder Aufstieg (beim Händler schon mit wenig Geld in der Kasse) */
const BAUSTOFFE = new Set<GoodId>(['holz', 'werkzeug', 'stein']);
/** (KI2b) Grundbedarf und Eisen: beim Händler wie Baustoffe schon mit wenig Geld in der Kasse */
const GRUND = new Set<GoodId>(['eisen', 'stoff', 'nahrung', 'alkohol']);
/** (KI2c) Waren für den Aufstieg zu Bürgern und Kaufleuten: ab Siedlern beim Händler wie Baustoffe */
const LUXUS = new Set<GoodId>(['gewuerze', 'tabakwaren', 'kakao']);
/** (KI2c) Waffen: im Krieg beim Händler wie Baustoffe */
const WAFFEN = new Set<GoodId>(['schwerter', 'kanonen']);

// ---------- Charakter ----------

export type Charakter = 'haendler' | 'eroberin' | 'baumeister';

/** Charakter eines Gegners: wirkt auf Bautempo, Soldaten und Kriegslust. titel/text zeigt das Diplomatie-Fenster (M2). */
export interface Persoenlichkeit {
  id: Charakter;
  /** kurze Bezeichnung (ein Wort) */
  titel: string;
  /** zwei Sätze in einfachem Deutsch: wie sich der Gegner verhält */
  text: string;
  /** Sekunden zwischen zwei Bau-Entscheidungen (kleiner = baut schneller) */
  denk: number;
  /** Taler, die beim Kauf von Baumaterial mindestens übrig bleiben */
  reserve: number;
  /** Faktor für die Zahl der Soldaten */
  truppen: number;
  /** so viele Wachtürme stellt er im Frieden auf */
  tuerme: number;
  /** Lust auf Krieg aus eigenem Antrieb (0 = nur, wenn man ihn reizt) */
  krieg: number;
  /** frühestens nach so vielen Spielsekunden Krieg aus eigenem Antrieb */
  kriegAb: number;
  /** so viel stärker als der Spieler muss er für einen Krieg aus eigenem Antrieb sein (Faktor) */
  mut: number;
  /** so viel Ärger (0–100) über Reizungen führt zur Vorwarnung */
  geduld: number;
  /** Handelslust: verkauft Überschüsse schon ab diesem Anteil des Lagers */
  verkauf: number;
  /** baut Burg und Türme schon ab 200 Siedlern (sonst erst bei Gefahr oder großer Stadt) */
  ruestetFrueh: boolean;
}

export const PERSOENLICHKEITEN: Readonly<Record<Charakter, Persoenlichkeit>> = Object.freeze({
  haendler: {
    id: 'haendler', titel: 'Händler',
    text: 'Denkt zuerst an sein Geschäft und handelt viel. Er bleibt friedlich – außer man baut auf seiner Insel, lässt Soldaten auf seinem Land stehen oder kreuzt mit Kanonen vor seinem Kontor.',
    denk: 3, reserve: 2500, truppen: 0.7, tuerme: 2, krieg: 0, kriegAb: Infinity, mut: 99, geduld: 60, verkauf: 0.5, ruestetFrueh: false,
  },
  eroberin: {
    id: 'eroberin', titel: 'Eroberin',
    text: 'Rüstet früh auf, baut Burg, Türme und Kriegsschiffe. Ist sie stärker als du, sucht sie Streit – auch ohne Anlass.',
    denk: 3, reserve: 2500, truppen: 1.5, tuerme: 4, krieg: 1, kriegAb: 2400, mut: 1.1, geduld: 25, verkauf: 0.8, ruestetFrueh: true,
  },
  baumeister: {
    id: 'baumeister', titel: 'Baumeister',
    text: 'Will die größte Stadt und baut schnell. Krieg fängt er erst spät an und nur, wenn er dir weit überlegen ist.',
    denk: 2.2, reserve: 1800, truppen: 0.9, tuerme: 2, krieg: 0.4, kriegAb: 5400, mut: 1.6, geduld: 45, verkauf: 0.8, ruestetFrueh: false,
  },
});

/** Wer welchen Charakter hat (nach Namen, sonst der Reihe nach) */
const CHARAKTER_VON: Record<string, Charakter> = { 'Hendrik van Dalen': 'haendler', 'Morwenna Grey': 'eroberin', 'Baron von Kessel': 'baumeister' };
const REIHE: Charakter[] = ['haendler', 'eroberin', 'baumeister'];

/** Charakter eines Computergegners */
export function persoenlichkeit(p: Player): Persoenlichkeit {
  return PERSOENLICHKEITEN[CHARAKTER_VON[p.name] ?? REIHE[(Math.max(1, p.id) - 1) % REIHE.length]];
}

/**
 * Für das Diplomatie-Fenster (Anzeige baut M2): Charakter und Stimmung eines Gegners in einfachen Worten.
 * null = kein Computergegner.
 */
export function charakter(g: Game, id: number): { titel: string; text: string; stimmung: string } | null {
  const p = g.players[id];
  if (!p?.ai || p.pirate || p.trader || p.natives) return null;
  const c = persoenlichkeit(p);
  return { titel: c.titel, text: c.text, stimmung: stimmung(g, p) };
}

/** Stimmung gegenüber dem Spieler, ein kurzer Satz */
export function stimmung(g: Game, p: Player): string {
  if (p.defeated) return 'Ist aus dem Spiel ausgeschieden.';
  if (atWar(g, p.id, HUMAN)) return 'Führt Krieg gegen dich.';
  if (p.warnAt !== undefined) return 'Rüstet zum Krieg gegen dich!';
  const a = (p.brain as Brain | undefined)?.aerger ?? 0;
  if (a >= persoenlichkeit(p).geduld * 0.5) return 'Ist verärgert über dich.';
  return 'Ist friedlich.';
}

/** Sekunden zwischen zwei Entscheidungen dieses Gegners (Charakter; mit g auch nach der Schwierigkeit: „leicht“ baut
 *  langsamer, „schwer“ schneller – KI2c) */
export function denkzeit(p: Player, g?: Game): number {
  return persoenlichkeit(p).denk * (g ? kiGrenzen(g).denk : 1);
}

// ---------- Gedächtnis ----------

/** Gedächtnis eines Gegners: die Felder aus AIState plus eigene Zusätze. Die Zusätze sind
 *  freiwillig – ältere Spielstände haben sie nicht, dann gelten die Standardwerte. */
export interface Brain extends AIState {
  /** Denkzeit schon versetzt (damit nicht alle Gegner im selben Rechenschritt denken) */
  off?: boolean;
  /** Gebäudeart (oder 'raster' / 'abriss') → Spielzeit, ab der nach einem vergeblichen Versuch (oder einem Abriss) wieder gesucht wird */
  wait?: Partial<Record<BuildingId | 'raster' | 'abriss' | 'handel' | 'route' | 'lager' | 'essen' | 'steuer' | 'gruende' | 'stau' | 'ruhe' | 'platz' | 'frei_markt' | 'frei_werft' | 'schulden' | `gruende${number}`, number>>;
  /** Überfahrt zur gewählten Insel in Etappen: nächste Etappenziele, zuletzt der Ankerplatz am Kontor */
  route?: [number, number][];
  /** Insel gewählt, Fahrt wird im nächsten Denkschritt geplant (verteilt die Rechenarbeit) */
  pick?: number;
  /** fairer Start: ab dieser Spielzeit wählt die KI ihre erste Insel */
  startAt?: number;
  /** Zähler der Denkschritte (Heimat, Kolonien und Erweiterung wechseln sich ab) */
  turn?: number;
  /** Erweiterung auf eine weitere Insel (Phase „erweitern“) */
  erw?: Erweitern;
  /** frühestens dann die nächste Erweiterung */
  erwT?: number;
  /** spart für eine weitere Insel (dann wird nur Nötiges gebaut) */
  sparen?: boolean;
  /** (KI2c) spart für die Werft oder das zweite Handelsschiff (dann ruht das Wachsen) */
  werftSparen?: boolean;
  /** (KI2c) so viel Geld soll in der Kasse bleiben (Sparziel für Kolonie, Werft, Schiffe, Militär); 0 = keins */
  sparziel?: number;
  /** (KI2c) Sparziel für die nächste Insel (Taler) */
  sparBis?: number;
  /** (KI2d) seit dann (Spielzeit) liegt die Kasse unter dem Sparziel – nach 4 Minuten spart die KI streng */
  sparSeit?: number;
  /** (KI2d) wofür gerade gespart wird (das größte Sparziel) */
  sparZweck?: 'insel' | 'werft' | 'militaer' | 'kirche';
  /** (KI2d) nur Vorsparen (das Ziel ist noch nicht erlaubt) – dann nicht streng */
  sparVor?: boolean;
  /** (KI2d) Vorrang für Kirche oder Badehaus: viele fertige Bürgerhäuser warten nur darauf (Dienst, seit wann) */
  vorrang?: { s: BuildingId; t: number; verl?: boolean };
  /** (KI2d) bis dahin (Spielzeit) kein neuer Vorrang – der letzte kam in 15 Minuten nicht zustande */
  vorrangPause?: number;
  /** Grundbedarf der heutigen Bewohner gerade zu knapp (dann keine neuen Häuser) */
  knapp?: boolean;
  /** Kolonien: Insel → Waren, die sie für die Heimat erzeugt */
  kol?: Record<number, GoodId[]>;
  /** Kolonien: Insel → zuletzt gemessene Leistung je Ware (t/min) */
  kolOut?: Record<number, Partial<Record<GoodId, number>>>;
  /** (KI2d) Kolonien: Insel → Spielzeit der letzten Messung von kolOut (zum Mitteln über einige Minuten) */
  kolT?: Record<number, number>;
  /** Kolonien mit fertigem Wegeraster */
  kolGrid?: number[];
  /** Waren, die der Heimat fehlen: fehlende Menge je Minute */
  mangel?: Partial<Record<GoodId, number>>;
  /** Waren, für deren Betriebe auf der Heimatinsel zuletzt kein Platz war (Ware → Spielzeit) */
  platz?: Partial<Record<GoodId, number>>;
  /** Ärger über den Spieler (0–100): Anlass für einen Krieg */
  aerger?: number;
  /** Grund des letzten Ärgers (für die Vorwarnung) */
  anlass?: string;
  /** seit dieser Spielzeit stehen Soldaten des Spielers auf eigenem Land */
  fremdT?: number;
  /** gestreuter frühester Zeitpunkt für einen Krieg aus eigenem Antrieb */
  kriegT?: number;
  /** (KI2b) frühestens dann der nächste Söldner (höchstens einer je Minute) */
  soeldT?: number;
  /** (KI2b) frühestens dann der nächste Angriff der Kriegsschiffe auf ein Kontor des Spielers */
  seeT?: number;
  /** (KI2b) Zähler: Angriffswellen (Landung mit Soldaten oder Angriff der Kriegsschiffe) – für Messung und Statistik */
  wellen?: number;
  /** (KI2b) davon Angriffe nur mit Kriegsschiffen */
  seeW?: number;
  /** (KI2b) Kontor verloren, aber ein Marktplatz steht noch: seit dann (Spielzeit) wird neu gegründet */
  ohneKontorT?: number;
  /** (KI2e) Routenschiff ohne Seeweg (die Wegsuche der Route reicht nicht so weit): die KI lenkt es in Etappen zum nächsten Halt */
  routeFahrt?: { ship: number; route: [number, number][] };
  /** (KI2f) zweites Handelsschiff auf einer Kolonie-Route (Nummer des Schiffs); gibt es für eine Gründung wieder frei */
  route2?: number;
  /** (KI4) drittes Handelsschiff, ab zwei Kolonien */
  route3?: number;
  /** (KI2f) warum der Schalter am Kontor die Aufstiege gerade sperrt (nur zur Auswertung) */
  sperrGrund?: string;
  /** (KI4) „Insel:Ware“ → wann eine Kolonie für diese Ware zuletzt keinen Platz mehr fand */
  kolVoll?: Record<string, number>;
  /** (KI4) Betrieb (id) → wann er zuletzt gearbeitet hat (siehe nutzlos) */
  tat?: Record<number, number>;
  /** (KI2b) Nahrung im Lager der Heimat: letzte Messung (Spielzeit t, Menge l) und geglättete Änderung je Minute (d) */
  essenTrend?: { t: number; l: number; d: number };
}

/** Phase „erweitern“: Schiff am Heimatkontor beladen, Insel und Platz planen, hinfahren, Kontor gründen */
interface Erweitern {
  step: 'laden' | 'planen' | 'fahren' | 'gruenden';
  ship: number;
  island: number;
  goods: GoodId[];
  site?: [number, number];
  route?: [number, number][];
  /** Denkschritte in diesem Schritt (zum Abbrechen, wenn es hängt) */
  t: number;
}

/** Möglicher Kontor-Platz an der Küste: Ecke, Wasserfeld zum Ankern, Land im Umkreis */
interface Site { x: number; y: number; wx: number; wy: number; land: number }

/** Abgeleitete Daten je Spiel (nicht gespeichert, jederzeit neu berechenbar) */
interface Memo {
  /** Küstenplätze je Insel – einmal berechnet (Wasser und Berge ändern sich nie) */
  coast: Map<number, Site[]>;
  /** Betriebe und Marktplätze, deren Anschluss nicht klappte: Gebäude → nächster Versuch */
  retry: Map<number, number>;
  /** grobe Seekarte für die Überfahrt (einmal je Spiel) */
  sea?: Sea;
  /** Insel → hat sie Berge? (einmal je Insel) */
  berg: Map<number, boolean>;
  /** (KI2e) Platzsuche für Aufstiegsdienste: „Spieler:Dienst“ → Ergebnis (gilt 2 Minuten) */
  platz: Map<string, Platz>;
  /** (KI4) Wegenetz je Kontor, gültig für diesen Stand der Karte */
  kern: Map<number, { v: number; kern: Kern }>;
}

/** Grobe Seekarte: freie Zellen (nur Wasser) und davon das offene Meer (mit dem Kartenrand verbunden) */
interface Sea { w: number; open: Uint8Array; ocean: Uint8Array }
const memos = new WeakMap<Game, Memo>();
function memo(g: Game): Memo {
  let m = memos.get(g);
  if (!m) { m = { coast: new Map(), retry: new Map(), berg: new Map(), platz: new Map(), kern: new Map() }; memos.set(g, m); }
  return m;
}

// ---------- Ablauf ----------

export function thinkAI(g: Game, p: Player, dt: number) {
  const b = p.brain as Brain;
  if (!b.off) stagger(g, p, b);
  b.t += dt;
  if (b.t < denkzeit(p, g)) return;
  b.t = 0;
  b.turn = (b.turn ?? 0) + 1;
  // ausgeschieden: verbliebene Schiffe segeln als Piraten weiter
  if (p.defeated) { if (g.ships.some((s) => s.owner === p.id)) toPirates(g, p, true); return; }
  switch (b.phase) {
    case 'suchen': {
      const ship = foundingShip(g, p);
      if (!ship) { lostAll(g, p); return; }
      // fairer Start: die erste Insel erst nach 3 bis 6 Minuten wählen – oder sobald der Spieler sein Kontor hat
      if (b.startAt === undefined) b.startAt = START_WAIT * (1 + rng(g.seed * 7 + p.id * 131)());
      if (g.time < b.startAt && !g.kontor(HUMAN)) { vorarbeit(g); return; }
      // Der Start ist auf drei leichte Denkschritte verteilt, damit kein Spielschritt ruckelt.
      // Schritt 1: Insel wählen und ihre Küstenplätze berechnen
      if (b.pick === undefined) {
        const pick = chooseIsland(g, p, ship.x, ship.y);
        if (pick < 0) return;
        coastSites(g, pick);
        b.pick = pick;
        b.island = pick; // vorgemerkt: andere Gegner wählen eine andere Insel
        b.route = undefined;
        return;
      }
      const target = b.pick;
      const giveUp = () => { (b.bad ??= []).push(target); b.island = -1; b.pick = undefined; b.route = undefined; };
      // Schritt 2: gültigen Kontor-Platz mit Ankerplatz im offenen Meer planen
      if (!b.route) {
        const site = planKontor(g, p, target, ship.x, ship.y);
        if (!site) { giveUp(); return; }
        b.site = [site.x, site.y];
        b.route = [[site.wx, site.wy]];
        return;
      }
      // Schritt 3: Überfahrt in Etappen – grobe Route über die Seekarte, je Etappe nur eine kurze genaue Wegsuche
      const route = depart(g, ship, b.route[b.route.length - 1]);
      if (!route) { giveUp(); return; }
      b.route = route;
      b.pick = undefined;
      b.phase = 'fahren';
      return;
    }
    case 'fahren': {
      const ship = foundingShip(g, p);
      if (!ship) { lostAll(g, p); return; }
      const r = voyage(g, ship, b.route);
      if (r === 'weiter') return;
      b.route = undefined;
      if (r === 'da') b.phase = 'gruenden';
      // auch direkt kein Weg: diese Insel nicht noch einmal versuchen
      else { (b.bad ??= []).push(b.island); b.island = -1; b.phase = 'suchen'; }
      return;
    }
    case 'gruenden': {
      const ship = foundingShip(g, p);
      if (!ship) { lostAll(g, p); return; }
      const [sx, sy] = b.site ?? [-1, -1];
      if (sx >= 0 && g.canPlace('kontor', sx, sy, p.id).ok) {
        g.place('kontor', sx, sy, p.id);
        g.unloadAll(ship);
        b.phase = 'aufbau';
        b.grid = false;
        const known = g.islandSeen(b.island);
        g.ev.message(`${p.name} hat ein Kontor auf ${known ? g.islands[b.island].name : 'einer noch unentdeckten Insel'} gegründet.`, 'info');
      } else {
        // Platz inzwischen belegt o. Ä. → nach 2 Fehlversuchen andere Insel
        b.tries++;
        if (b.tries % 2 === 0) (b.bad ??= []).push(b.island);
        b.phase = 'suchen';
      }
      return;
    }
    case 'aufbau': {
      if (!g.kontor(p.id, b.island) && lostKontor(g, p, b)) return;
      // Heimat, Kolonien und Erweiterung wechseln sich ab (je Denkschritt nur eine Stadt – keine Rechenspitzen)
      const kols = colonies(g, p, b);
      if (b.erw && b.turn % 2 === 0) { expand(g, p, b); return; }
      if (kols.length && b.turn % 3 === 0) { buildColony(g, p, b, kols[Math.floor(b.turn / 3) % kols.length]); return; }
      build(g, p);
    }
  }
}

/** Denkzeit versetzen: Gegner i von n denkt i × THINK / n Sekunden später, dazu etwas Zufall.
 *  So rechnet in einem Spielschritt höchstens einer – keine gemeinsamen Spitzen. */
function stagger(g: Game, p: Player, b: Brain) {
  const ais = g.players.filter((o) => o.ai && o.brain);
  const slot = THINK / Math.max(1, ais.length);
  const i = Math.max(0, ais.indexOf(p));
  b.t -= i * slot + rng(g.seed * 31 + p.id * 977)() * slot * 0.5;
  b.off = true;
}

// ---------- Schiffe ----------

/** Hat das Schiff genug Baumaterial für ein Kontor an Bord? */
export function hasKontorCargo(g: Game, s: Ship): boolean {
  const c = BUILDINGS.kontor.cost;
  return g.shipCargo(s, 'holz') >= (c.holz ?? 0) && g.shipCargo(s, 'werkzeug') >= (c.werkzeug ?? 0);
}

/** Schiff für die Gründung: eines mit Baumaterial an Bord (ohne geht keine Gründung) */
function foundingShip(g: Game, p: Player): Ship | undefined {
  return g.ships.find((s) => s.owner === p.id && !handelsfahrt(g, s) && hasKontorCargo(g, s));
}

/** Freies Handelsschiff: keine Handelsroute, keine Soldaten an Bord, nicht für die Erweiterung oder einen Überfall unterwegs.
 *  (KI2f) mitZweit = sonst auch das zweite Routenschiff (es fährt nur, solange keine Gründung ansteht) */
export function freeShip(g: Game, p: Player, b: Brain, mitZweit = false): Ship | undefined {
  const ok = (s: Ship) => s.owner === p.id && !(s.guns ?? 0) && (s.type ?? 'handel_klein').startsWith('handel') && !s.troops?.length && s.id !== b.erw?.ship && !imUeberfall(g, s) && !handelsfahrt(g, s);
  return g.ships.find((s) => ok(s) && !route(g, s) && s.id !== b.route2 && s.id !== b.route3) ?? (mitZweit ? g.ships.find((s) => (s.id === b.route3 || s.id === b.route2) && ok(s)) : undefined);
}

/** Losfahren: grobe Route übers Meer bis zum Ankerplatz, erste Etappe genau planen. null = geht nicht */
function depart(g: Game, ship: Ship, dock: [number, number]): [number, number][] | null {
  let route: [number, number][] = [...(seaRoute(g, ship.x, ship.y, dock[0], dock[1]) ?? []), dock];
  if (!g.moveShip(ship, route[0][0] + 0.5, route[0][1] + 0.5)) {
    // erste Etappe geht nicht: direkt zum Ankerplatz (teurer, aber selten)
    if (route.length === 1 || !g.moveShip(ship, dock[0] + 0.5, dock[1] + 0.5)) return null;
    route = [dock];
  }
  return route;
}

/** Unterwegs: nächste Etappe planen, sobald das Etappenziel fast erreicht ist (ohne anzuhalten) */
function voyage(g: Game, ship: Ship, r: [number, number][] | undefined): 'weiter' | 'da' | 'kein Weg' {
  if (r && r.length > 1) {
    const [wx, wy] = r[0];
    if (!ship.path.length || Math.hypot(ship.x - wx - 0.5, ship.y - wy - 0.5) < 10) {
      r.shift();
      if (!g.moveShip(ship, r[0][0] + 0.5, r[0][1] + 0.5)) {
        const [dx, dy] = r[r.length - 1];
        r.length = 0;
        if (!g.moveShip(ship, dx + 0.5, dy + 0.5)) return 'kein Weg';
      }
    }
    return 'weiter';
  }
  return ship.path.length ? 'weiter' : 'da';
}

// ---------- Kontor verloren ----------

/** Kein Kontor mehr auf der Heimatinsel. true = in diesem Denkschritt nichts weiter tun */
function lostKontor(g: Game, p: Player, b: Brain): boolean {
  // eine Kolonie wird zur neuen Heimat
  const other = g.kontor(p.id);
  if (other) {
    b.island = other.island;
    b.grid = true;
    b.ohneKontorT = undefined;
    if (b.kol) delete b.kol[other.island];
    if (b.kolOut) delete b.kolOut[other.island];
    return false;
  }
  // (KI2b) ein Marktplatz steht noch: auf dieser Insel ein neues Kontor gründen (vorher blieb der Gegner so für
  // immer im Spiel, ohne je neu zu gründen)
  const markt = g.buildings.find((o) => o.owner === p.id && o.type === 'markt' && o.island === b.island)
    ?? g.buildings.find((o) => o.owner === p.id && o.type === 'markt');
  if (markt) { refound(g, p, b, markt.island); return true; }
  const ship = g.ships.find((s) => s.owner === p.id && !handelsfahrt(g, s) && hasKontorCargo(g, s));
  if (ship) {
    // mit Schiff und Material neu gründen
    (b.bad ??= []).push(b.island);
    b.island = -1; b.pick = undefined; b.route = undefined; b.erw = undefined; b.grid = false;
    b.startAt = 0;
    b.phase = 'suchen';
    setRoute(g, ship, null);
    g.ev.message(`${p.name} hat sein Kontor verloren und sucht mit seinem Schiff eine neue Insel.`, 'info');
    return true;
  }
  lostAll(g, p);
  return true;
}

/** Höchstens so lange (Sekunden) versucht ein Gegner ohne Kontor, mit Marktplatz neu zu gründen */
const REFOUND_MAX = 600;

/**
 * (KI2b) Kontor verloren, aber ein Marktplatz steht noch (sein Lager lebt dort weiter): Ein eigenes Schiff fährt an
 * die Küste der Insel, holt Holz und Werkzeug aus dem Insellager (fehlt etwas, kauft die KI es vorher am Marktplatz
 * nach, wie sonst am Kontor) und gründet ein neues Kontor. Ohne Schiff bestellt sie in der eigenen Werft eines.
 * Klappt es in 10 Minuten nicht, gibt sie auf: Ihre Gebäude verfallen, ihre Schiffe werden Piraten.
 */
function refound(g: Game, p: Player, b: Brain, island: number) {
  b.ohneKontorT ??= g.time;
  if (g.time - b.ohneKontorT > REFOUND_MAX) {
    g.forceRemoveMany(g.buildings.filter((o) => o.owner === p.id && o.type === 'markt'));
    b.ohneKontorT = undefined;
    lostAll(g, p);
    return;
  }
  b.island = island;
  const l = g.lagerOf(p.id, island);
  // nur ein Handelsschiff fährt das Material (Kriegsschiffe kämpfen weiter für ihn)
  const ship = g.ships.find((s) => s.owner === p.id && !s.troops?.length && !handelsfahrt(g, s) && (s.type ?? 'handel_klein').startsWith('handel'));
  if (!ship) {
    // ohne Schiff: in der eigenen Werft ein kleines Handelsschiff bestellen (Holz und Stoffe aus dem Insellager)
    const w = g.buildings.find((o) => o.owner === p.id && o.island === island && (o.type === 'werft' || o.type === 'grosswerft') && !o.job);
    if (w && l) {
      const sd = SHIPS.handel_klein;
      for (const [gd, n] of [['holz', sd.cost.holz], ['stoff', sd.cost.stoff]] as [GoodId, number][]) if (l[gd] < n) sofort(g, p.id, island, gd, Math.ceil(n - l[gd]));
      g.orderShip(w, 'handel_klein');
    }
    return;
  }
  setRoute(g, ship, null);
  // Platz für das neue Kontor (an der Küste, auf eigenem oder freiem Land)
  if (!b.site || !g.canPlace('kontor', b.site[0], b.site[1], p.id, true).ok) {
    const site = planKontor(g, p, island, ship.x, ship.y);
    if (!site) return;
    b.site = [site.x, site.y];
    b.route = [[site.wx, site.wy]];
  }
  const [sx, sy] = b.site, s2 = BUILDINGS.kontor.size / 2;
  if (Math.hypot(ship.x - sx - s2, ship.y - sy - s2) > 4) {
    const [wx, wy] = b.route?.[b.route.length - 1] ?? [sx, sy];
    if (!ship.path.length && !g.moveShip(ship, wx + 0.5, wy + 0.5)) b.site = undefined;
    return;
  }
  // angekommen: Baumaterial aus dem Insellager an Bord (fehlt etwas, vorher nachkaufen) und gründen
  const cost = BUILDINGS.kontor.cost;
  for (const gd of ['holz', 'werkzeug'] as const) {
    const need = (cost[gd] ?? 0) - g.shipCargo(ship, gd);
    if (need <= 0 || !l) continue;
    if (l[gd] < need) sofort(g, p.id, island, gd, Math.ceil(need - l[gd]));
    l[gd] -= g.shipAdd(ship, gd, Math.min(need, Math.floor(l[gd])));
  }
  if (!g.place('kontor', sx, sy, p.id).ok) { b.site = undefined; return; }
  g.unloadAll(ship);
  b.ohneKontorT = undefined;
  b.grid = true;
  b.site = undefined; b.route = undefined;
  g.ev.message(`${p.name} hat ein neues Kontor gegründet.`, 'info');
}

/** Weder Kontor noch Material: die Schiffe werden zu Piraten, der Gegner scheidet aus.
 *  Steht aber noch ein Marktplatz, bleibt der Gegner im Spiel (der Marktplatz ist eroberbar, der Krieg geht weiter) –
 *  dann behält er auch seine Schiffe: Seine Kriegsschiffe kämpfen weiter für ihn und segeln nicht schon vorher unter
 *  Piratenflagge (R2-Fix2; vorher wurden sie Piraten, obwohl er gar nicht ausgeschieden war). */
function lostAll(g: Game, p: Player) {
  if (g.buildings.some((o) => o.owner === p.id && (o.type === 'kontor' || o.type === 'markt'))) return;
  toPirates(g, p, true);
  checkDefeat(g, p.id, -1);
}

/** Alle Schiffe eines Gegners fahren künftig unter Piratenflagge */
function toPirates(g: Game, p: Player, say: boolean) {
  const pir = pirates(g);
  const mine = g.ships.filter((s) => s.owner === p.id);
  if (!pir || !mine.length) return;
  for (const s of mine) {
    setRoute(g, s, null);
    for (const id of s.troops ?? []) g.units = g.units.filter((u) => u.id !== id);
    s.troops = [];
    s.owner = pir.id;
    s.type = 'pirat';
    s.hp = Math.max(s.hp ?? SHIPS.pirat.hp, SHIPS.pirat.hp * 0.6);
    s.guns = Math.max(s.guns ?? 0, SHIPS.pirat.kanonen);
    s.target = undefined;
    s.patrol = undefined;
  }
  if (say) g.ev.message(`🏴‍☠️ ${p.name} hat kein Land mehr – ${mine.length === 1 ? 'sein Schiff segelt' : 'seine Schiffe segeln'} jetzt unter Piratenflagge.`, 'bad', { x: mine[0].x, y: mine[0].y });
}

// ---------- Tempo, Grenzen ----------

/** Einwohner des Spielers (alle Inseln) */
function humanPop(g: Game): number {
  return g.popByTier().reduce((a, v) => a + v, 0);
}

/** Einwohner eines Gegners (alle Inseln) */
export function aiPop(g: Game, owner: number): number {
  let n = 0;
  for (const b of g.buildings) if (b.owner === owner && b.type === 'haus') n += b.residents;
  return n;
}

/** So viele Einwohner darf ein Gegner höchstens haben: Spieler × 1,3 + 150 (Schwierigkeit „normal“) */
export function popGrenze(g: Game): number {
  const [f, plus] = kiGrenzen(g).tempo;
  return humanPop(g) * f + plus;
}

/** So viele Wohnhäuser baut die KI auf dieser Insel höchstens (nach Inselgröße und Schwierigkeit) */
export function hausGrenze(g: Game, island: number): number {
  const land = g.islands[island]?.land ?? 0;
  // (KI2c) nach der Schwierigkeit: „leicht“ 60 % der Häuser, „schwer“ etwas mehr
  return Math.round(kiGrenzen(g).haeuser * Math.max(MIN_HOUSES, Math.min(MAX_HOUSES, Math.round(land / LAND_PER_HOUSE))));
}

/** So viele Marktplätze höchstens (nach Inselgröße; sie kosten Unterhalt) */
function marktGrenze(g: Game, island: number): number {
  const land = g.islands[island]?.land ?? 0;
  // (KI4) auf den großen Inseln bis zu 12 (vorher 8): Farmen brauchen neues Land statt immer engerer Plätze
  return Math.max(3, Math.min(12, 3 + Math.floor(land / 400)));
}

/** Ab dieser Spielzeit (Minute 45) hält die Eroberin auch im Frieden Söldner (Schwierigkeit „normal“ und „schwer“) */
const SOELDNER_FRIEDEN = 2700;

/** Soll-Zahl der Soldaten: aus eigener Größe, der Stärke des Spielers und dem Charakter (6 bis 30).
 *  Vor 200 Siedlern (ohne Burg-Erlaubnis) nur Söldner (KI2b, nur Computergegner): im Krieg und nach einer
 *  Vorwarnung jeder Gegner einige, die Eroberin ab Minute 45 auch im Frieden (bei „leicht“ nur im Krieg). */
export function sollTruppen(g: Game, p: Player): number {
  const per = persoenlichkeit(p);
  const danger = atWar(g, p.id, HUMAN) || p.warnAt !== undefined;
  if (!g.reached({ tier: 1, n: MIL_SETTLERS }, p.id)) {
    const frieden = per.ruestetFrueh && kiGrenzen(g).soeldner === 'eroberin' && g.time >= SOELDNER_FRIEDEN;
    if (!danger && !frieden) return 0;
    return Math.max(2, Math.round((danger ? 6 : 4) * per.truppen * kiGrenzen(g).truppen));
  }
  let n = 5 + aiPop(g, p.id) / 90 + strength(g, HUMAN) / 6;
  if (danger) n += 6;
  n *= per.truppen * kiGrenzen(g).truppen;
  return Math.max(6, Math.min(30, Math.round(n)));
}

/** Reserve dieses Gegners (Charakter) */
function reserve(p: Player): number {
  return persoenlichkeit(p).reserve;
}
// ---------- Überfahrt ----------

/** Zellgröße der groben Seekarte (Felder je Seite) */
const CELL = 4;

/** Grobe Seekarte: Zellen aus 4 × 4 Feldern, frei = nur Wasser. Einmal je Spiel berechnet
 *  (Wasser ändert sich nie). Darauf ist eine Route 16-mal billiger zu finden als Feld für Feld.
 *  Offenes Meer = freie Zellen, die mit dem Kartenrand verbunden sind (keine Binnenseen). */
function seaCells(g: Game): Sea {
  const m = memo(g);
  if (m.sea) return m.sea;
  const N = g.size, w = Math.ceil(N / CELL), tiles = g.tiles;
  const open = new Uint8Array(w * w).fill(1), ocean = new Uint8Array(w * w);
  // zeilenweise: ein Block ist frei, wenn alle seine Felder Wasser sind (Wasser = 0, alles andere größer)
  for (let y = 0; y < N; y++) {
    const row = y * N, brow = ((y / CELL) | 0) * w;
    for (let cx = 0, x = 0; x < N; cx++, x += CELL) {
      const e = Math.min(N, x + CELL);
      let t = e - x < CELL ? 1 : 0; // angeschnittener Block am Kartenrand: nicht frei
      for (let i = x; i < e; i++) t |= tiles[row + i];
      if (t) open[brow + cx] = 0;
    }
  }
  if (N % CELL) for (let cx = 0; cx < w; cx++) open[(w - 1) * w + cx] = 0; // letzte Blockzeile ist angeschnitten
  const q: number[] = [];
  const add = (c: number) => { if (open[c] && !ocean[c]) { ocean[c] = 1; q.push(c); } };
  for (let i = 0; i < w; i++) { add(i); add((w - 1) * w + i); add(i * w); add(i * w + w - 1); }
  for (let h = 0; h < q.length; h++) {
    const c = q[h], cx = c % w;
    if (cx > 0) add(c - 1);
    if (cx < w - 1) add(c + 1);
    if (c >= w) add(c - w);
    if (c < w * (w - 1)) add(c + w);
  }
  m.sea = { w, open, ocean };
  return m.sea;
}

/** Grobe Seekarte schon beim Erzeugen bzw. Laden berechnen (statt mitten im Spiel bei der ersten Abfahrt) */
export function seeVorbereiten(g: Game): void { seaCells(g); }

/** Liegt der Ankerplatz am offenen Meer? (über kurzen Seeweg mit einer Meereszelle verbunden) */
function reachesOcean(g: Game, near: (x: number, y: number) => boolean, tx: number, ty: number): boolean {
  const { w, ocean } = seaCells(g);
  const R = 20, half = CELL >> 1;
  for (let cy = Math.max(0, Math.floor((ty - R) / CELL)); cy <= Math.min(w - 1, Math.floor((ty + R) / CELL)); cy++)
    for (let cx = Math.max(0, Math.floor((tx - R) / CELL)); cx <= Math.min(w - 1, Math.floor((tx + R) / CELL)); cx++)
      if (ocean[cy * w + cx] && near(cx * CELL + half, cy * CELL + half)) return true;
  return false;
}

/** Etappenziele übers Meer (Mitten freier Zellen, etwa alle 24 Felder) vom Schiff bis in die Nähe
 *  des Ziels. null = keine grobe Route gefunden (dann fährt das Schiff direkt). */
function seaRoute(g: Game, sx: number, sy: number, tx: number, ty: number): [number, number][] | null {
  const { w, open } = seaCells(g);
  const near = dockArea(g, tx, ty);
  const start = Math.min(w - 1, Math.floor(sy / CELL)) * w + Math.min(w - 1, Math.floor(sx / CELL));
  const prev = new Int32Array(w * w).fill(-2);
  const q = [start];
  prev[start] = -1;
  const half = CELL >> 1;
  const mid = (c: number): [number, number] => [(c % w) * CELL + half, ((c / w) | 0) * CELL + half];
  let end = -1, bd = 1e9;
  for (let h = 0; h < q.length; h++) {
    const c = q[h], cx = c % w, cy = (c / w) | 0;
    const mx = cx * CELL + half, my = cy * CELL + half;
    // Ziel erreicht: eine freie Zelle, von der aus der Ankerplatz auf kurzem Seeweg erreichbar ist
    if (open[c] && near(mx, my)) { end = c; break; }
    const d = (mx - tx) * (mx - tx) + (my - ty) * (my - ty);
    if (d < bd && (open[c] || c === start)) { bd = d; end = c; }
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      if (!dx && !dy) continue;
      const nx = cx + dx, ny = cy + dy;
      if (nx < 0 || ny < 0 || nx >= w || ny >= w) continue;
      const n = ny * w + nx;
      if (prev[n] !== -2 || !open[n]) continue;
      // schräg nur, wenn beide Nachbarzellen frei sind (nicht über eine Landecke)
      if (dx && dy && (!open[cy * w + nx] || !open[ny * w + cx])) continue;
      prev[n] = c;
      q.push(n);
    }
  }
  if (end < 0 || end === start) return null;
  const cells: number[] = [];
  for (let c = end; c >= 0; c = prev[c]) cells.push(c);
  cells.reverse();
  const pts: [number, number][] = [];
  for (let i = 6; i < cells.length - 1; i += 6) pts.push(mid(cells[i]));
  pts.push(mid(cells[cells.length - 1]));
  return pts;
}

/** Wasser rund um den Ankerplatz, das auf kurzem Seeweg (höchstens 20 Felder) dorthin führt.
 *  So endet die grobe Route nie auf der falschen Seite einer Landzunge. */
function dockArea(g: Game, tx: number, ty: number): (x: number, y: number) => boolean {
  const R = 20, side = 2 * R + 1, N = g.size;
  const seen = new Uint8Array(side * side);
  const water = (x: number, y: number) => x >= 0 && y >= 0 && x < N && y < N && g.tiles[y * N + x] === T.Wasser;
  const qx = [tx], qy = [ty];
  seen[R * side + R] = 1;
  for (let h = 0; h < qx.length; h++) {
    const x = qx[h], y = qy[h];
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const nx = x + dx, ny = y + dy, ix = nx - tx + R, iy = ny - ty + R;
      if ((!dx && !dy) || ix < 0 || iy < 0 || ix >= side || iy >= side || seen[iy * side + ix] || !water(nx, ny)) continue;
      if (dx && dy && (!water(nx, y) || !water(x, ny))) continue;
      seen[iy * side + ix] = 1;
      qx.push(nx); qy.push(ny);
    }
  }
  return (x, y) => {
    const ix = x - tx + R, iy = y - ty + R;
    return ix >= 0 && iy >= 0 && ix < side && iy < side && seen[iy * side + ix] === 1;
  };
}

// ---------- Insel und Kontor ----------

/** Inseln, die für eine neue Gründung nicht in Frage kommen: schon besiedelt, von anderen Gegnern
 *  anvisiert, die Heimatinsel des Spielers (fairer Start) und Inseln, an denen es schon nicht klappte */
function takenIslands(g: Game, p: Player): Set<number> {
  const taken = new Set(g.buildings.filter((b) => b.type === 'kontor').map((b) => b.island));
  for (const o of g.players) {
    const ob = o.brain as Brain | undefined;
    if (!ob || o.id === p.id) continue;
    if (ob.island >= 0) taken.add(ob.island);
    if (ob.erw) taken.add(ob.erw.island);
  }
  for (const id of p.brain?.bad ?? []) taken.add(id);
  for (const isl of g.islands) if (isl.heimat) taken.add(isl.id);
  return taken;
}

/** Beste freie Insel für die Heimat: groß, mit Erz/Gold, fruchtbar, nahe der eigenen Startecke
 *  (weiter als etwa 110 Felder kostet viele Punkte), nicht von anderen anvisiert, nie die Heimat des Spielers */
function chooseIsland(g: Game, p: Player, sx: number, sy: number): number {
  const taken = takenIslands(g, p);
  // (S4) Dörfer der Ureinwohner in Ruhe lassen: ihre Insel nur, wenn es keine andere mehr gibt
  const dorf = new Set(villages(g).filter((v) => !v.weg && !taken.has(v.island)).map((v) => v.island));
  const pir = nest(g)?.island ?? -1; // (M2) auch die Insel der Piraten
  if (pir >= 0 && !taken.has(pir)) dorf.add(pir);
  for (const id of dorf) taken.add(id);
  const best = besteInsel(g, p, sx, sy, taken);
  if (best >= 0 || !dorf.size) return best;
  for (const id of dorf) taken.delete(id);
  return besteInsel(g, p, sx, sy, taken);
}

/**
 * (S4) Wo sich die Gegner zuerst niederlassen werden, die noch auf ihren Start warten: dieselbe Wahl wie in thinkAI,
 * in der Reihenfolge ihrer Abfahrt. Dort entsteht kein Dorf der Ureinwohner.
 */
export function startInseln(g: Game): number[] {
  const ks: { p: Player; b: Brain; x: number; y: number; t: number }[] = [];
  for (const p of g.players) {
    const b = p.brain as Brain | undefined;
    if (!p.ai || !b || b.phase !== 'suchen' || b.island >= 0) continue;
    const s = foundingShip(g, p);
    if (s) ks.push({ p, b, x: s.x, y: s.y, t: b.startAt ?? START_WAIT * (1 + rng(g.seed * 7 + p.id * 131)()) });
  }
  ks.sort((a, b) => a.t - b.t);
  const out: number[] = [];
  for (const k of ks) {
    const id = besteInsel(g, k.p, k.x, k.y, takenIslands(g, k.p));
    out.push(id);
    k.b.island = id; // für die Nächsten vorgemerkt …
  }
  for (const k of ks) k.b.island = -1; // … und gleich wieder vergessen
  return out.filter((i) => i >= 0);
}

/** (S4) Inseln, die Computergegner gerade ansteuern oder für eine Kolonie ausgesucht haben */
export function zielInseln(g: Game): number[] {
  const out: number[] = [];
  for (const p of g.players) {
    const b = p.brain as Brain | undefined;
    if (!b) continue;
    if (b.island >= 0) out.push(b.island);
    if (b.pick !== undefined) out.push(b.pick);
    if (b.erw) out.push(b.erw.island);
  }
  return out;
}

function besteInsel(g: Game, p: Player, sx: number, sy: number, taken: Set<number>): number {
  const [hx, hy] = g.starts[p.id] ?? [sx, sy];
  let best = -1, bs = -1e9;
  for (const isl of g.islands) {
    if (taken.has(isl.id) || isl.land < 300) continue;
    const fert = Object.values(isl.frucht).reduce((a, v) => a + (v ?? 0), 0);
    const d = Math.hypot(isl.cx - hx, isl.cy - hy);
    const score = isl.land * 0.5 + (isl.erz ? 60 : 0) + (isl.gold ? 40 : 0) + fert * 0.3 - Math.hypot(isl.cx - sx, isl.cy - sy) * 1.6 - Math.max(0, d - HOME_RANGE) * 12;
    if (score > bs) { bs = score; best = isl.id; }
  }
  return best;
}

/** (KI3) Solange die Gegner auf ihren Start warten, rechnen sie je Denkschritt ein Stück von dem vor, was sie gleich brauchen
 *  (Seekarte, dann die Küstenplätze einer Insel nach der anderen). Wasser und Berge ändern sich nie: Die Entscheidungen
 *  bleiben genau dieselben, nur die Rechenspitze beim Losfahren fällt weg. */
function vorarbeit(g: Game) {
  const m = memo(g);
  if (!m.sea) { seaCells(g); return; }
  for (const isl of g.islands) if (!isl.heimat && isl.land >= 300 && !m.coast.has(isl.id)) { coastSites(g, isl.id); return; }
}

/** Alle Küstenplätze einer Insel für ein Kontor (3 × 3 Land, mindestens 2 Wasserfelder daneben)
 *  samt Land im Umkreis von 12 Feldern. Wird je Insel nur einmal berechnet. */
function coastSites(g: Game, island: number): Site[] {
  const cache = memo(g).coast;
  const hit = cache.get(island);
  if (hit) return hit;
  const isl = g.islands[island];
  const N = g.size, R = 12;
  // Zeilensummen der Landfelder (ohne Wasser und Berg): Land im Kreis zählt so in 25 Schritten
  const bx0 = Math.max(0, isl.x0 - R - 2), by0 = Math.max(0, isl.y0 - R - 2);
  const bx1 = Math.min(N - 1, isl.x1 + R + 2), by1 = Math.min(N - 1, isl.y1 + R + 2);
  const W = bx1 - bx0 + 2;
  const rows = new Int32Array(W * (by1 - by0 + 1));
  for (let y = by0; y <= by1; y++) {
    let s = 0;
    for (let x = bx0; x <= bx1; x++) {
      const t = g.tiles[y * N + x];
      if (t !== T.Wasser && t !== T.Berg) s++;
      rows[(y - by0) * W + (x - bx0 + 1)] = s;
    }
  }
  const landIn = (cx: number, cy: number) => {
    let n = 0;
    for (let y = Math.max(by0, Math.ceil(cy - R - 0.5)); y <= Math.min(by1, Math.floor(cy + R - 0.5)); y++) {
      const dy = y + 0.5 - cy, half = Math.sqrt(Math.max(0, R * R - dy * dy));
      const a = Math.max(bx0, Math.ceil(cx - half - 0.5)), e = Math.min(bx1, Math.floor(cx + half - 0.5));
      if (e >= a) n += rows[(y - by0) * W + (e - bx0 + 1)] - rows[(y - by0) * W + (a - bx0)];
    }
    return n;
  };
  const list: Site[] = [];
  for (let y = isl.y0; y <= isl.y1 - 2; y++) for (let x = isl.x0; x <= isl.x1 - 2; x++) {
    let ok = true;
    for (let j = 0; j < 3 && ok; j++) for (let i = 0; i < 3 && ok; i++) {
      const k = (y + j) * N + x + i, t = g.tiles[k];
      if (t === T.Wasser || t === T.Berg || g.islandOf[k] !== island) ok = false;
    }
    if (!ok) continue;
    // Wasser direkt daneben zählen; Ankerplatz = das Wasserfeld mit dem meisten Wasser ringsum
    let w = 0, wx = -1, wy = -1, open = -1;
    for (let k = 0; k < 12; k++) {
      const side = k % 4, i = (k / 4) | 0;
      const rx = side === 0 || side === 1 ? x + i : side === 2 ? x - 1 : x + 3;
      const ry = side === 0 ? y - 1 : side === 1 ? y + 3 : y + i;
      if (rx < 0 || ry < 0 || rx >= N || ry >= N || g.tiles[ry * N + rx] !== T.Wasser) continue;
      w++;
      let o = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (g.tile(rx + dx, ry + dy) === T.Wasser) o++;
      if (o > open) { open = o; wx = rx; wy = ry; }
    }
    if (w >= 2) list.push({ x, y, wx, wy, land: landIn(x + 1.5, y + 1.5) });
  }
  cache.set(island, list);
  return list;
}

/** (KI2e) Gibt es nahe dieser Kontor-Mitte einen Ankerplatz, wie ihn die Handelsrouten suchen (Wasserfeld höchstens
 *  DOCK_RANGE − 0,5 entfernt, mindestens 7 der 9 Felder ringsum Wasser – siehe dockAt in trade.ts)? */
function anlegbar(g: Game, cx: number, cy: number): boolean {
  const r = Math.ceil(DOCK_RANGE);
  for (let y = Math.floor(cy) - r; y <= Math.floor(cy) + r; y++) for (let x = Math.floor(cx) - r; x <= Math.floor(cx) + r; x++) {
    if (!g.inMap(x, y) || !g.isWater(g.idx(x, y)) || Math.hypot(x + 0.5 - cx, y + 0.5 - cy) > DOCK_RANGE - 0.5) continue;
    let open = 0;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(x + i, y + j) && g.isWater(g.idx(x + i, y + j))) open++;
    if (open >= 7) return true;
  }
  return false;
}

/** Gültiger Kontor-Platz an der Küste (viel Land ringsum, nahe am Schiff) mit einem Ankerplatz
 *  am offenen Meer – an einem Binnensee könnte das Schiff nie anlegen */
function planKontor(g: Game, p: Player, island: number, sx: number, sy: number): Site | null {
  const order = coastSites(g, island).map((s) => ({ s, v: s.land - Math.hypot(s.x - sx, s.y - sy) * 0.3 })).sort((a, b) => b.v - a.v);
  let tries = 0;
  for (const { s } of order) {
    if (!g.canPlace('kontor', s.x, s.y, p.id, true).ok) continue;
    // (KI2e) Schiffe müssen dort auch anlegen können (dieselbe Regel wie dockAt in trade.ts) – sonst fand die Handelsroute
    // einer Kolonie nie ihren Weg zur Heimat (Kontor an einer engen Bucht ohne freien Ankerplatz)
    if (!anlegbar(g, s.x + 1.5, s.y + 1.5)) continue;
    if (reachesOcean(g, dockArea(g, s.wx, s.wy), s.wx, s.wy)) return s;
    if (++tries >= 8) break; // so viele Binnensee-Plätze hintereinander: lieber eine andere Insel
  }
  return null;
}

// ---------- Lage der Stadt ----------

/** Was die KI vor einer Entscheidung über ihre Stadt weiß (in einem Durchgang gesammelt) */
interface City {
  owner: number;
  island: number;
  kontor: Building;
  /** Mitte des Kontors und Ursprung des Wegerasters */
  kx: number; ky: number; gx: number; gy: number;
  lager: Record<GoodId, number>;
  /** so viel passt von jeder Ware ins Lager */
  cap: number;
  n: Partial<Record<BuildingId, number>>;
  /** alle eigenen Gebäude auf der Insel */
  mine: Building[];
  houses: Building[];
  /** Wohnhäuser, in denen gerade Nahrung fehlt */
  hungry: number;
  prod: Building[];
  /** Kontor und Marktplätze: beanspruchen Land, schicken Marktkarren */
  claim: Building[];
  pop: number;
  /** so viele Bewohner ziehen in die vorhandenen Häuser noch ein (bis sie voll sind) */
  room: number;
  /** höchste Stufe unter den Häusern und wie viele Häuser sie hat */
  top: number; topN: number;
  /** Bilanz des Gegners (Steuern − Unterhalt je Minute, alle Inseln) */
  plus: number;
  /** Nahrung, die gerade wirklich entsteht (t/min, nach der Auslastung der Betriebe) */
  foodNow: number;
  /** gerade Nötiges (Kasse darf fast leer werden) oder Wachsen (nur mit Reserve und positiver Bilanz) */
  mode: 'noetig' | 'wachsen';
  /** Ist-Leistung der angeschlossenen Betriebe in Tonnen je Minute */
  out: Partial<Record<GoodId, number>>;
  /** So viele Einwohner macht die Nahrung dieser Betriebe satt */
  food: number;
  /** Rechteck um das eigene Land (inklusive) – nur hier wird gesucht */
  box: [number, number, number, number];
  /** Wege, die mit dem Kontor zusammenhängen (wird bei Bedarf einmal je Entscheidung berechnet) */
  kern?: Kern;
  /** (KI4) in diesem Denkschritt schon gebaut oder abgerissen (dann gilt das gemerkte Wegenetz nicht) */
  neu?: boolean;
  /** Anschlusskosten je Feld (wird bei Bedarf einmal je Entscheidung berechnet) */
  net?: Net;
  /** dasselbe, aber nur über Felder des Wegerasters (für Straßen zu neuen Wohnhäusern) */
  gridNet?: Net;
  /** (KI4) Weide und Felder der eigenen Farmen (Summenbild) */
  farmland?: Area;
}

/** Das Wegenetz des Kontors: seine Wegefelder und die Knoten daran (Kontor und angeschlossene Marktplätze).
 *  Alles soll an diesem einen Netz hängen: Die Karren eines Marktplatzes holen nur, was an Wegen liegt,
 *  die zu ihm führen – hinge der Marktplatz an einem eigenen Netz, blieben Waren dort liegen. */
interface Kern { roads: Set<number>; hubs: Set<number> }

/** Neu rechnen lassen, was von Wegen und Gebäuden abhängt (nach jedem Bau) */
function dirty(c: City) { c.kern = c.net = c.gridNet = undefined; c.farmland = undefined; c.neu = true; }

/** Wegaufwand bis zum angeschlossenen Netz je Feld im Rechteck, mit Rückweg zum Nachbauen */
interface Net { cost: Int32Array; from: Int32Array; x0: number; y0: number; w: number; h: number }

function survey(g: Game, p: Player, kontor: Building, lager: Record<GoodId, number>): City {
  const island = kontor.island;
  const n: Partial<Record<BuildingId, number>> = {};
  const mine: Building[] = [], houses: Building[] = [], prod: Building[] = [], claim: Building[] = [];
  let pop = 0, hungry = 0, room = 0, top = 0, topN = 0;
  for (const o of g.buildings) {
    if (o.owner !== p.id || o.island !== island) continue;
    mine.push(o);
    n[o.type] = (n[o.type] ?? 0) + 1;
    if (o.type === 'haus') {
      houses.push(o); pop += o.residents; if (o.short.nahrung) hungry++;
      room += Math.max(0, TIERS[o.tier].maxResidents - o.residents);
      if (o.tier > top) { top = o.tier; topN = 0; }
      if (o.tier === top) topN++;
    }
    else if (o.type === 'kontor' || o.type === 'markt') claim.push(o);
    if (BUILDINGS[o.type].prod) prod.push(o);
  }
  const isl = g.islands[island];
  let x0 = isl.x1, y0 = isl.y1, x1 = isl.x0, y1 = isl.y0;
  for (const o of claim) {
    const [cx, cy] = g.center(o);
    const r = Math.ceil(BUILDINGS[o.type].radius ?? 0);
    x0 = Math.min(x0, Math.floor(cx) - r); y0 = Math.min(y0, Math.floor(cy) - r);
    x1 = Math.max(x1, Math.floor(cx) + r); y1 = Math.max(y1, Math.floor(cy) + r);
  }
  const box: [number, number, number, number] = [Math.max(isl.x0, x0), Math.max(isl.y0, y0), Math.min(isl.x1, x1), Math.min(isl.y1, y1)];
  const [kx, ky] = g.center(kontor);
  const out = output(g, prod, lager);
  const inc = g.incomePerMinute(p.id);
  let foodNow = 0;
  for (const o of prod) {
    const pr = BUILDINGS[o.type].prod!;
    // (KI2b) ein Betrieb mit vollem Lager ruht nur, weil die Karren noch nicht da waren – er zählt als arbeitend
    // (sonst sperrte ein volles Nahrungslager die Aufstiege, weil die Betriebe dann scheinbar nichts liefern)
    if (pr.output === 'nahrung') foodNow += (60 / pr.time) * (pr.amount ?? 1) * Math.min(1, o.eff) * (o.status === 'lagerVoll' ? 1 : o.active);
  }
  return { owner: p.id, island, kontor, kx, ky, gx: Math.floor(kx), gy: Math.floor(ky), lager, cap: g.capOf(p.id, island), n, mine, houses, hungry, prod, claim, pop, room, top, topN, plus: inc.tax - inc.upkeep, foodNow, mode: 'wachsen', out, food: (out.nahrung ?? 0) / PER_HEAD, box };
}

/** Stufe eines Betriebs in der Warenkette: 0 = Rohstoff, 1 = verarbeitet Rohstoffe, 2 = verarbeitet Verarbeitetes … */
const DEPTH: Partial<Record<BuildingId, number>> = {};
{
  const defs = Object.values(BUILDINGS).filter((d) => d.prod);
  for (let pass = 0; pass < 6; pass++) for (const d of defs) {
    let dep = 0;
    for (const gd of Object.keys(d.prod!.input ?? {})) for (const e of defs) if (e.prod!.output === gd) dep = Math.max(dep, (DEPTH[e.id] ?? 0) + 1);
    DEPTH[d.id] = dep;
  }
}

/** Ist-Leistung: was die angeschlossenen, arbeitenden Betriebe je Minute liefern. Rohstoffbetriebe

/** Ist-Leistung: was die angeschlossenen, arbeitenden Betriebe je Minute liefern. Rohstoffbetriebe
 *  nach ihrer Ergiebigkeit (geteilte Felder, Nachwachsen, Fruchtbarkeit), Werkstätten nur so viel,
 *  wie ihre Rohstoffe hergeben (z. B. Fleischerei nicht mehr, als die Schweinezucht liefert). */
function output(g: Game, prod: Building[], lager: Record<GoodId, number>): Partial<Record<GoodId, number>> {
  const out: Partial<Record<GoodId, number>> = {};
  // Vorrat im Lager zählt für Werkstätten mit, als ob er 10 Minuten lang nachkäme
  const stock = (gd: GoodId) => Math.max(0, lager[gd] ?? 0) / 10;
  const list = prod.filter((o) => g.linked.has(o.id) && o.status !== 'keinWeg' && o.eff > 0)
    .sort((a, b) => (DEPTH[a.type] ?? 0) - (DEPTH[b.type] ?? 0));
  for (const o of list) {
    const pr = BUILDINGS[o.type].prod!;
    const runs = 60 / pr.time; // Arbeitsgänge je Minute bei voller Arbeit
    const inputs = Object.entries(pr.input ?? {}) as [GoodId, number][];
    // Rohstoff gerade erschöpft (Wild, Fisch, Wald, Weide wachsen erst nach): liefert nur noch einen Teil
    let f = Math.min(1, o.eff) * (o.status === 'erschoepft' ? 0.35 : 1);
    for (const [gd, k] of inputs) f = Math.min(f, ((out[gd] ?? 0) + stock(gd)) / (runs * k));
    if (f <= 0) continue;
    for (const [gd, k] of inputs) out[gd] = (out[gd] ?? 0) - runs * k * f;
    out[pr.output] = (out[pr.output] ?? 0) + runs * (pr.amount ?? 1) * f;
  }
  return out;
}

/** (KI2d) Was die Betriebe gerade wirklich erzeugen (t je Minute): Arbeitsgänge × Tempo (Felder nach der Fruchtbarkeit,
 *  sonst nach der Ergiebigkeit) × der Anteil der Zeit, in dem sie zuletzt gearbeitet haben. Ein Betrieb mit vollem Lager,
 *  ohne Rohstoff oder mit leeren Feldern arbeitet nicht und zählt dann nicht. */
export function erzeugt(g: Game, prod: Building[]): Partial<Record<GoodId, number>> {
  const out: Partial<Record<GoodId, number>> = {};
  for (const o of prod) {
    const d = BUILDINGS[o.type], pr = d.prod!;
    const tempo = d.harvest ? g.fertility(o.type, o.x, o.y) : Math.min(1, o.eff);
    out[pr.output] = (out[pr.output] ?? 0) + (60 / pr.time) * (pr.amount ?? 1) * tempo * o.active;
  }
  return out;
}

// ---------- Entscheiden und Bauen ----------

function build(g: Game, p: Player) {
  const b = p.brain as Brain;
  const kontor = g.kontor(p.id, b.island);
  if (!kontor) return;
  const lager = g.lagerOf(p.id, b.island);
  if (!lager) return;
  unloadRest(g, p, kontor);
  const c = survey(g, p, kontor, lager);
  taxes(g, p, c);
  // 1. gleich nach der Gründung: Wegeraster im Kern, auch durch Wald
  if (!b.grid) {
    b.grid = true;
    if (coreRoads(g, p, c)) return;
  }
  // 2. Betriebe ohne Anschluss ans Wegenetz nachträglich anschließen (einer je Runde)
  if (p.money > 0 && relink(g, p, c)) return;
  if (felderPflege(g, p, c)) return;
  // 3. Im Minus: Überschüsse verkaufen, damit wieder gebaut werden darf
  if (schuldenAbbau(g, p, c)) return;
  if (rescue(g, p, c)) return;
  // 4. Überzählige Holzfäller abreißen, bevor sie die Marktkarren verstopfen
  if (trimWood(g, p, c)) return;
  if (nutzlos(g, p, c)) return;
  // 5. Bedarf feststellen; Aufträge beim Händlerschiff (alle 30 Sekunden): Mangelware kaufen, Überschüsse verkaufen
  assess(g, p, c);
  tradeOrders(g, p, c, true);
  feed(g, p, c);
  ruhen(g, p, c);
  restock(g, p, c);
  // 6. Weitere Insel nötig? (Phase „erweitern“ läuft dann in eigenen Denkschritten)
  // (KI2d) nicht, solange Kirche oder Badehaus Vorrang haben (dafür wird gespart)
  if (vorrang(g, p, c)) b.sparen = false;
  else maybeExpand(g, p, b, c);
  b.werftSparen = !b.vorrang && werftSparen(g, p, c);
  b.sparziel = sparziel(g, p, c);
  // (KI2d) wie lange schon gespart wird (für das strenge Sparen, siehe streng())
  if (b.sparziel && p.money < b.sparziel) b.sparSeit ??= g.time; else b.sparSeit = undefined;
  // 7. Bauwünsche der Reihe nach – der erste, der klappt, wird gebaut
  decide(g, p, c);
}

/** Steuern der KI: so viele Prozentpunkte unter dem, was die Bewohner klaglos zahlen */
const STEUER_ABSTAND = 4;

/**
 * Steuern wie ein Spieler (KI2b, alle 30 Sekunden): je Stufe nach der Versorgung der Häuser ein Satz knapp unter dem,
 * was die Bewohner klaglos zahlen – gut versorgt etwas über dem Standardsatz (Siedler 41 % statt 34 %), mit
 * fehlenden Waren weniger (z. B. Siedler ohne Alkohol 28 %). Vorher zahlten die Gegner immer den Standardsatz:
 * Fehlte eine Ware, waren die Häuser zu unzufrieden, um sich zu füllen oder aufzusteigen, und stiegen am Ende ab;
 * waren alle versorgt, verschenkten sie Geld, das ihnen für Betriebe und Kolonien fehlte.
 */
function taxes(g: Game, p: Player, c: City) {
  const b = p.brain as Brain;
  if (g.time < (b.wait?.steuer ?? 0)) return;
  (b.wait ??= {}).steuer = g.time + 30;
  const tax: number[] = [];
  // (KI2d) Kasse fast leer und die Bilanz im Minus: der volle Satz, den die Bewohner noch klaglos zahlen (ohne den Abstand,
  // wie es ein Spieler in der Not auch täte) – vorher blieben einzelne Gegner dauerhaft im Minus
  const abstand = p.money < 300 && c.plus < 0 ? 0 : STEUER_ABSTAND;
  for (let t = 0; t < TIERS.length; t++) {
    const shares: number[] = [];
    // (KI2c) hungernde Häuser zählen nicht: Ihre Zufriedenheit bleibt ohnehin bei höchstens 30 %, ein niedriger Satz hilft
    // ihnen nicht – er kostete nur das Geld, das die KI für neue Nahrungsbetriebe braucht (Steuern fielen bei Hunger auf 15 %)
    for (const h of c.houses) if (h.tier === t && !g.hungry(h)) shares.push(g.supplyShare(h));
    if (!shares.length) { tax.push(c.houses.some((h) => h.tier === t) ? TIERS[t].taxStd : p.tax?.[t] ?? TIERS[t].taxStd); continue; }
    shares.sort((x, y) => x - y);
    // nach dem Haus, das schlechter versorgt ist als drei Viertel der anderen (so bleiben fast alle zufrieden)
    const s = shares[Math.floor(shares.length / 4)];
    tax.push(Math.max(15, Math.min(TIERS[t].maxTax - abstand, Math.floor(TIERS[t].maxTax * (0.25 + 0.75 * s * s)) - abstand)));
  }
  p.tax = tax;
}

/** Baumaterial und Waren für Aufstiege: Warten Häuser auf Werkzeug, Holz oder Steine, kauft die KI am Kontor nach
 *  (Sofort-Handel wie der Spieler, wenige Tonnen alle 30 Sekunden) – auf den Händler allein ist kein Verlass, und
 *  ohne Aufstieg wächst die Stadt nicht. Steht ein Haus sonst bereit (voll, zufrieden, Dienste in der Nähe) und fehlt
 *  nur der kleine Vorrat einer Aufstiegsware (z. B. Tabakwaren für die ersten Bürger), kauft sie den auch. */
function restock(g: Game, p: Player, c: City) {
  const b = p.brain as Brain;
  if (g.time < (b.wait?.lager ?? 0)) return;
  (b.wait ??= {}).lager = g.time + 30;
  // (KI2b) Eisen für die eigene Werkzeugschmiede sofort am Kontor (der Händler führt Eisen meist nicht):
  // 1 Eisen ergibt 2 Werkzeug – so kostet Werkzeug etwa die Hälfte des Sofort-Preises
  // – nur, solange Werkzeug knapp ist (sonst ginge viel Geld in Werkzeug auf Vorrat)
  // (KI2d) nicht beim strengen Sparen
  if ((c.n.schmiede ?? 0) && (c.out.eisen ?? 0) < 1 && c.lager.eisen < 4 && c.lager.werkzeug < Math.min(25, c.cap * 0.4) && p.money > 700 && !streng(g, p)) sofort(g, p.id, c.island, 'eisen', Math.min(8, Math.floor(c.cap * 0.5 - c.lager.eisen)));
  // (KI2b) während für eine weitere Insel gespart wird, keine Sofort-Käufe von Baumaterial für Aufstiege
  if (p.money >= reserve(p) * 0.4 + 300 && !b.sparen && !b.werftSparen && !c.kontor.matLock && !streng(g, p)) {
    const lack = new Map<GoodId, number>();
    for (const h of c.houses) {
      if (h.tier >= kiGrenzen(g).stufe || h.residents < TIERS[h.tier].maxResidents) continue;
      const cost = TIERS[h.tier + 1]?.upgradeCost ?? {};
      for (const k of BUILD_GOODS) if ((cost[k] ?? 0) > c.lager[k]) lack.set(k, Math.max(lack.get(k) ?? 0, (cost[k] ?? 0) * 4));
    }
    for (const [k, n] of lack) sofort(g, p.id, c.island, k, Math.min(6, n, Math.floor(c.cap * 0.5 - c.lager[k])));
  }
  // (KI2e) Häuser, die sonst schon aufsteigen könnten (voll, zufrieden, Dienste und Waren da) und denen nur Werkzeug, Holz
  // oder Steine für den Ausbau fehlen: genau dieses Material kaufen, schon ab 400 Talern (für höchstens 4 Häuser je
  // 30 Sekunden). Vorher kaufte die KI Material für Aufstiege erst mit über 1 300 Talern in der Kasse, die sie selten hatte –
  // bei einem Gegner warteten so 60 Minuten lang 7 bis 21 Siedlerhäuser nur auf je 2 t Werkzeug (Aufstieg zum Bürger).
  // (nicht beim Sparen für eine weitere Insel oder die Werft – sonst kam das Geld dafür nie zusammen)
  // („leicht“ plant weniger geschickt: dort nicht)
  // (und nicht, solange die Kasse unter einem Sparziel liegt – etwa für die Kirche, ohne die kein Bürger Kaufmann wird)
  if (kiGrenzen(g).geschickt && !c.kontor.matLock && !b.sparen && !b.werftSparen && !streng(g, p) && p.money > Math.max(400, b.sparziel ?? 0)) {
    const need = new Map<GoodId, number>();
    let n = 0;
    for (const h of c.houses) {
      if (h.tier >= kiGrenzen(g).stufe || h.residents < TIERS[h.tier].maxResidents || h.happy < 0.85) continue;
      if (!g.upgradeBlocker(h)?.endsWith('zum Ausbau')) continue;
      const cost = TIERS[h.tier + 1].upgradeCost;
      for (const k of BUILD_GOODS) if (cost[k]) need.set(k, (need.get(k) ?? 0) + (cost[k] ?? 0));
      if (++n >= 4) break;
    }
    for (const [k, v] of need) {
      const miss = Math.min(12, Math.ceil(v - c.lager[k]), Math.floor(c.cap - c.lager[k]));
      if (miss > 0 && p.money - miss * (PRICES[k]?.kaufen ?? 999) * 1.4 > 300) sofort(g, p.id, c.island, k, miss);
    }
  }
  // Aufstiegswaren (z. B. Tabakwaren für die ersten Bürger): schon mit 1 000 Talern in der Kasse (KI2b, vorher 1 500) –
  // mit der vollen Reserve kam es fast nie dazu, und die Gegner blieben bei den Siedlern stehen. (KI2b) Auch bei
  // gesperrtem Baumaterial: Erst wenn die Ware da ist, gibt die KI das Baumaterial für diese Häuser frei (assess).
  // (KI2c) schon ab 400 Talern (auch während sie spart): Für das erste Haus genügt 1 t (Gewürze kosten am Kontor 57
  // Taler) – mit 1 000 Talern als Schwelle kam es fast nie dazu, und 20 bis 37 fertige Siedlerhäuser warteten nur auf
  // diese eine Tonne
  // (KI2d) beim Sparen für Kirche und Badehaus nicht: Die erste Tonne Gewürze (57 Taler) für die ersten Bürger und der
  // Kakao für die ersten Kaufleute kamen sonst erst, wenn die Hälfte von fast 3 000 Talern beisammen war
  // (KI2e) „leicht“ plant weniger geschickt: Aufstiegswaren erst mit der vollen Reserve in der Kasse
  if (p.money < Math.max(kiGrenzen(g).geschickt ? 400 : reserve(p), b.sparZweck === 'kirche' ? 0 : (b.sparziel ?? 0) * 0.5)) return;
  const goods = new Map<GoodId, number>();
  const use = g.islandUse(p.id, c.island), kol = colonySupply(g, p, b);
  for (const h of c.houses) {
    if (h.tier >= kiGrenzen(g).stufe || h.residents < TIERS[h.tier].maxResidents || h.happy < 0.85) continue;
    const cov = g.coverage.get(h.id);
    if ((TIERS[h.tier].next?.services ?? []).some((sv) => !cov?.has(sv))) continue;
    for (const r of g.upgradeGoods(h)) {
      // (KI2c) nur kleine Mengen: Verbrauchen die Bewohner die Ware schon selbst (z. B. Alkohol bei vielen Siedlern), müsste
      // die KI für ein einziges Haus 37 t kaufen, die nach 2 Minuten wieder weg sind (so gingen 9 000 Taler in 20 Minuten
      // in Alkohol) – dann wartet sie auf die eigene Kette
      if (r.ok) continue;
      // (KI2c) liegt von der Gruppe noch nichts im Lager, die billigste Ware (Gewürze statt Tabakwaren)
      const gd = r.have < 1 ? r.group.reduce((a, x) => ((PRICES[x]?.kaufen ?? 999) < (PRICES[a]?.kaufen ?? 999) ? x : a)) : r.good;
      // (KI2d) Menge für genau die Ware, die gekauft wird: Vorrat für 2 Minuten (was die Insel schon verbraucht und was das
      // Haus nach dem Aufstieg braucht). Mehr als 8 t kauft die KI dafür nie – sonst hielte sie mit Sofort-Käufen den Verbrauch
      // aller Häuser am Laufen. Vorher prüfte sie die Grenze an der Ware mit dem besten Vorrat (z. B. Tabakwaren, die eine
      // Kolonie scheinbar lieferte), kaufte dann aber die billigere (Gewürze): So gingen bei einem Gegner 30 Minuten lang
      // gut 550 Taler je Minute in Gewürze, und für die Kirche kam nie genug Geld zusammen.
      // Verbrauchen die Bewohner die Ware schon (über 2 t je Minute), kauft die KI nur, wenn eigene Betriebe und Kolonien den
      // Verbrauch decken (dann fehlt nur der kleine Vorrat) – Vorrat ersetzt keine Erzeugung
      const used = use[gd] ?? 0;
      if (used > 2 && (c.out[gd] ?? 0) + (kol[gd] ?? 0) < used) continue;
      const need = Math.max(1, 2 * (used + h.residents * (TIERS[h.tier + 1].consumes[gd] ?? 0)));
      const lack = Math.ceil(need - c.lager[gd]);
      if (lack <= 0 || lack > 8) continue;
      goods.set(gd, Math.max(goods.get(gd) ?? 0, lack));
    }
    if (goods.size >= 2) break;
  }
  for (const [gd, n] of goods) sofort(g, p.id, c.island, gd, Math.min(15, n, Math.floor((p.money - 300) / ((PRICES[gd]?.kaufen ?? 999) * 1.4))));
}

/** (KI2c) Nahrung und ihre Vorprodukte */
const ESSEN = new Set<GoodId>(['nahrung', 'schweine', 'getreide', 'mehl']);

/**
 * (KI2c) Marktkarren für die Nahrung frei machen: Ein Karren holt zuerst, wovon am meisten bereitliegt – Holz (bis zu
 * 10 t), Steine, Wolle –, auch wenn das Lager davon schon fast voll ist. Wird die Nahrung knapp und liegt sie in vollen
 * Fischer-, Fleischer- oder Bäckereien (Stau), lässt die KI Betriebe ruhen, deren Ware schon zu 60 % im Lager liegt (wie
 * es auch der Spieler kann); ruhende Betriebe fahren die Karren nicht an. Ist der Stau vorbei oder die Ware knapp, arbeiten
 * sie wieder. Vorher hungerten Städte mit vollem Holzlager, während die Hälfte der Karren Holz fuhr.
 */
function ruhen(g: Game, p: Player, c: City) {
  const b = p.brain as Brain;
  if (g.time < (b.wait?.ruhe ?? 0)) return;
  (b.wait ??= {}).ruhe = g.time + 20;
  const krise = c.hungry > 0 || c.lager.nahrung < c.cap * 0.25;
  const stau = krise && stauBetriebe(g, p, c.island).some((s) => s.w === 2);
  for (const o of c.prod) {
    const out = BUILDINGS[o.type].prod!.output;
    if (ESSEN.has(out)) continue;
    if (o.off) { if (!stau || c.lager[out] < c.cap * 0.35) g.setOff(o, false); }
    else if (stau && c.lager[out] >= c.cap * 0.6) g.setOff(o, true);
  }
}

/** Hunger: Hungern schon Häuser (oder ist das Lager fast leer, während die Betriebe zu wenig liefern), kauft die KI
 *  Nahrung am Kontor (wie der Spieler, mit Aufschlag) – höchstens für 2 Minuten Fehlmenge, alle 30 Sekunden.
 *  Sonst ziehen die Bewohner aus, und die Stadt schrumpft, bis neue Betriebe stehen. */
function feed(g: Game, p: Player, c: City) {
  const b = p.brain as Brain;
  if (g.time < (b.wait?.essen ?? 0) || p.money < NOTGROSCHEN + 200) return;
  const eat = c.pop * PER_HEAD;
  if (eat < 1 || c.lager.nahrung >= eat * (c.hungry ? 2 : 0.5)) return;
  (b.wait ??= {}).essen = g.time + 30;
  const lack = Math.max(eat - c.foodNow, c.hungry > 0 ? eat * 0.3 : 0);
  if (lack <= 0) return;
  // höchstens ein Drittel des freien Geldes – Nahrung zu kaufen ist teuer, eigene Betriebe sind besser
  const pr = (PRICES.nahrung?.kaufen ?? 18) * 1.4;
  const n = Math.floor(Math.min(lack * 2, c.cap * 0.6 - c.lager.nahrung, (p.money - NOTGROSCHEN) / 3 / pr));
  if (n > 0) sofort(g, p.id, c.island, 'nahrung', n);
}

/** Überschüsse, die die KI im Minus verkauft: Ware und die Menge, die sie für die nächsten Bauten behält (KI2c: dazu Eisen,
 *  Gewürze und Kakao – große Vorräte davon lagen im Lager, während die Kasse im Minus stand) */
const SELL: [GoodId, number][] = [['werkzeug', 4], ['holz', 6], ['wolle', 6], ['stoff', 6], ['stein', 6], ['eisen', 4], ['gewuerze', 15], ['kakao', 15]];

/** Im Minus darf niemand bauen – das Spiel verlangt Guthaben, auch für ein Wohnhaus, das nur Holz kostet.
 *  Darum verkauft die KI dann Überschüsse am Kontor (Sofort-Handel wie der Spieler), bis wieder etwas
 *  Guthaben da ist (z. B. nach Kriegsschäden: erst Geld, dann Häuser neu bauen, dann fließen wieder Steuern).
 *  Aus einem tiefen Loch hilft das nicht – dort bleibt nur das Steuergeld. */
function rescue(g: Game, p: Player, c: City): boolean {
  // (KI2e) Hungern Häuser und reicht die Kasse nicht für Nahrung (feed braucht 500 Taler), verkauft die KI ebenfalls Überschüsse
  // (Steine, Holz, Werkzeug …) – wie ein Spieler, der Baumaterial zu Geld macht, um Nahrung zu kaufen. Vorher fiel eine Stadt
  // mit 23 frisch aufgestiegenen Bürgerhäusern auf 46 Taler, konnte weder Nahrung kaufen noch Betriebe bauen, und zwei Drittel
  // der Häuser hungerten bis zum Ende – mit 110 t Steinen im Lager.
  const not = p.money >= 0 && p.money < 500 && c.hungry >= Math.max(2, c.houses.length * 0.05);
  if (p.money >= 0 && !not) return false;
  const ziel = not ? 700 : 200;
  let sold = false;
  for (const [gd, keep] of SELL) {
    const pr = PRICES[gd];
    const surplus = Math.floor(c.lager[gd] - keep);
    if (!pr || surplus <= 0 || p.money >= ziel) continue;
    if (sofort(g, p.id, c.island, gd, -Math.min(surplus, Math.ceil((ziel - p.money) / (pr.verkaufen * 0.7)))) > 0) sold = true;
  }
  // (bei Hunger geht die Entscheidung weiter: gleich danach kauft feed die Nahrung)
  if (not) return false;
  if (sold) return true;
  // (KI2b) Kosten senken: bleibt die Bilanz im Minus, reißt die KI den teuersten Betrieb ab, der gerade ruht (ohne Rohstoff,
  // erschöpft, Lager voll) – höchstens einen je Minute. Vorher rutschten Gegner auf armen Inseln immer tiefer ins Minus.
  const b = p.brain as Brain;
  if (c.plus >= 0 || g.time < (b.wait?.abriss ?? 0)) return false;
  let worst: Building | null = null, wv = 4;
  for (const o of c.prod) {
    const d = BUILDINGS[o.type];
    // (KI2c) ruhende Betriebe (ruhen) nicht – die arbeiten bald wieder
    if (!g.isIdle(o) || o.off || d.prod?.output === 'nahrung' || o.type === 'holzfaeller') continue;
    const v = d.upkeepIdle ?? d.upkeep;
    if (v > wv) { wv = v; worst = o; }
  }
  if (!worst) return false;
  (b.wait ??= {}).abriss = g.time + 60;
  g.removeBuilding(worst);
  return true;
}

/** Zu viele Holzfäller verstopfen die Marktkarren: Ein Karren holt zuerst, wovon am meisten bereitliegt –
 *  und das ist Holz (bis zu 10 Tonnen). Ist das Holzlager längst voll, fahren die Karren nutzlos Holz
 *  spazieren, und die Nahrung bleibt in den Hütten liegen (Lager voll, Häuser hungern). Darum reißt die
 *  KI überzählige Holzfäller ab – den schwächsten zuerst, höchstens einen je Minute –, sobald das Holzlager
 *  voll und die Stadt fertig gebaut ist (dann auch den letzten), oder sobald Häuser hungern, obwohl reichlich
 *  Holz da ist (dann bleibt einer). Danach baut sie fünf Minuten lang keinen neuen. */
function trimWood(g: Game, p: Player, c: City): boolean {
  const saws = c.prod.filter((o) => o.type === 'holzfaeller');
  const b = p.brain as Brain;
  if (!saws.length || g.time < (b.wait?.abriss ?? 0)) return false;
  // Holz, das Werkstätten verarbeiten (Erzschmelze, Büchsenmacher, Kanonengießerei): dann bleibt einer stehen
  const used = c.prod.some((o) => BUILDINGS[o.type].prod?.input?.holz);
  const full = c.lager.holz >= g.capOf(p.id, c.island) - 1 && (c.n.haus ?? 0) >= hausGrenze(g, c.island);
  // hungern Häuser bei vollem Holzlager, stauen die Karren das Holz – dann darf einer weg (aber nie unter zwei)
  const starving = c.hungry >= Math.max(2, c.houses.length * 0.1) && c.lager.holz >= c.cap - 2 && saws.length > 2;
  // fertig gebaut und das Lager voll: auch der letzte Holzfäller ist überflüssig (bei Bedarf kommt ein neuer)
  if (saws.length < (full && !used ? 1 : 2) || (!full && !starving)) return false;
  const weakest = saws.reduce((a, o) => (o.eff < a.eff ? o : a));
  const wait = (b.wait ??= {});
  wait.abriss = g.time + 60;
  wait.holzfaeller = g.time + 300;
  g.removeBuilding(weakest);
  return true;
}

/** (KI4) So lange (Sekunden) darf ein Betrieb gar nicht arbeiten, bevor die KI ihn abreißt */
const NUTZLOS_NACH = 720;

/**
 * (KI4) Schulden: Steht die Kasse im Minus und bleiben die Einnahmen unter dem Unterhalt, reißt die KI – wie ein Spieler in Not –
 * Schulen, Wirtshäuser und Kapellen ab, ohne die (fast) kein Haus leer ausgeht, höchstens einen Dienst je Minute. Vorher rutschte
 * eine geschrumpfte Stadt mit 6 Schulen und 8 Kapellen für 56 Häuser immer tiefer in die Schulden.
 */
export function schuldenAbbau(g: Game, p: Player, c: Pick<City, 'mine' | 'houses' | 'plus'>): boolean {
  const b = p.brain as Brain;
  if (p.money >= 0 || c.plus >= 0 || g.time < (b.wait?.schulden ?? 0)) return false;
  (b.wait ??= {}).schulden = g.time + 60;
  let best: Building | undefined, bv = -1;
  for (const type of ['schule', 'wirtshaus', 'kapelle'] as BuildingId[]) {
    const r2 = (BUILDINGS[type].radius ?? 9) ** 2;
    const gleich = c.mine.filter((o) => o.type === type || (type === 'kapelle' && o.type === 'kirche'));
    const nah = (o: Building, h: Building) => { const [x, y] = g.center(o), [hx, hy] = g.center(h); return (x - hx) ** 2 + (y - hy) ** 2 <= (o.type === 'kirche' ? (BUILDINGS.kirche.radius ?? 9) ** 2 : r2); };
    for (const o of gleich) {
      if (o.type !== type) continue;
      const allein = c.houses.filter((h) => nah(o, h) && !gleich.some((q) => q !== o && nah(q, h))).length;
      const v = BUILDINGS[type].upkeep / (1 + allein);
      if (allein <= 2 && v > bv) { bv = v; best = o; }
    }
  }
  if (!best) return false;
  g.removeBuilding(best);
  return true;
}

/** (KI4) Dauerhaft nutzlose Betriebe abreißen (höchstens einen je Minute), damit ihr Platz und ihr Unterhalt frei werden: Er hat
 *  12 Minuten nicht gearbeitet, und das ändert sich nicht von selbst – seine Ware liegt randvoll im Lager und ein anderer
 *  Betrieb liefert sie auch, sein Boden ist erschöpft, oder eine gleiche Werkstatt steht daneben und der Rohstoff reicht
 *  nicht für beide. Vorher standen auf jeder Kolonie mehrere Jagdhütten nur herum. */
export function nutzlos(g: Game, p: Player, c: { island: number; prod: Building[]; lager: Record<GoodId, number>; cap: number }): boolean {
  const b = p.brain as Brain, tat = (b.tat ??= {});
  for (const o of c.prod) if (tat[o.id] === undefined || o.active >= 0.15 || o.off) tat[o.id] = g.time;
  if (g.time < (b.wait?.abriss ?? 0)) return false;
  if ((b.turn ?? 0) % 60 === 0) for (const id of Object.keys(tat)) if (!g.byId.has(+id)) delete tat[+id];
  for (const o of c.prod) {
    if (g.time - tat[o.id] < NUTZLOS_NACH) continue;
    const out = BUILDINGS[o.type].prod!.output;
    const mehr = c.prod.some((x) => x !== o && BUILDINGS[x.type].prod!.output === out);
    // (bei vollem Lager zählt nur ein Betrieb, der weiterarbeiten kann, sobald wieder Platz ist – keiner auf erschöpftem Boden)
    const lieferbar = c.prod.some((x) => x !== o && BUILDINGS[x.type].prod!.output === out && (x.status === 'ok' || x.status === 'lagerVoll'));
    const gleich = c.prod.some((x) => x !== o && x.type === o.type);
    // (Nahrung der Heimat nicht: Die Stadt wächst weiter und braucht sie bald)
    const weg = o.status === 'lagerVoll' ? lieferbar && c.lager[out] >= c.cap * 0.9 && !(ESSEN.has(out) && c.island === b.island)
      : o.status === 'erschoepft' || o.status === 'keinWald' || o.status === 'keinWasser' ? mehr || !BUILDINGS[o.type].deposit
        : o.status === 'rohstoff' && gleich;
    if (!weg) continue;
    (b.wait ??= {}).abriss = g.time + 60;
    b.wait[o.type] = g.time + 180;
    g.removeBuilding(o);
    return true;
  }
  return false;
}

/** Braucht die Stadt mehr Holz? Solange gebaut wird oder das Holzlager fast leer ist */
function woodWanted(g: Game, c: City): boolean {
  return c.lager.holz < 8 || ((c.n.haus ?? 0) < hausGrenze(g, c.island) && (c.out.holz ?? 0) < 4);
}

/** Weitere Wohnhäuser? Bis zur Haus- und Einwohnergrenze – aber nicht, solange den Bewohnern eine Ware deutlich
 *  fehlt, die die Insel selbst machen kann (sonst nähmen die Häuser den Betrieben den Platz weg) */
function housesWanted(g: Game, p: Player, c: City): boolean {
  if ((c.n.haus ?? 0) >= hausGrenze(g, c.island) || aiPop(g, p.id) + c.room >= popGrenze(g)) return false;
  if (pionierBremse(g, c)) return false;
  // Grundbedarf der heutigen Bewohner zu knapp: erst die Betriebe, keine neuen Häuser
  return !(p.brain as Brain).knapp;
}

/** (KI2e) Pionier-Bremse: erst ab so vielen Wohnhäusern (der Anteil kommt aus der Schwierigkeit, kiGrenzen().bremse) */
const BREMSE_AB = 40;

/**
 * (KI2e) Erst aufsteigen, dann ausbreiten: Ist das Baumaterial für Aufstiege gesperrt (es fehlt eine Ware, oder die
 * Nahrung reicht nicht für mehr Aufsteiger) und sind schon mehr als 40 % der Häuser Pioniere, baut die KI keine neuen
 * Wohnhäuser – jedes weitere Pionierhaus braucht Nahrung und Platz, die den Aufstiegen fehlen. Der Anteil hängt von der
 * Schwierigkeit ab (normal 40 %, schwer 30 %, bei „leicht“ keine Bremse: dieser Gegner breitet sich einfach aus). Vorher hatten die Gegner
 * nach 120 Minuten im Mittel 35 Pionierhäuser von 68; bei „leicht“ (weniger Häuser) stiegen mehr Häuser zu Bürgern auf als
 * bei „normal“.
 */
export function pionierBremse(g: Game, c: { houses: Building[]; kontor: Building }): boolean {
  const anteil = kiGrenzen(g).bremse;
  if (anteil >= 1 || !c.kontor.matLock || c.houses.length < BREMSE_AB) return false;
  let pio = 0;
  for (const h of c.houses) if (h.tier === 0) pio++;
  return pio > c.houses.length * anteil;
}

/** Die Bauwünsche in ihrer Reihenfolge; true = es wurde etwas gebaut.
 *  Zuerst das Nötige (Holz, Nahrung, Marktplätze, Kapelle, Stoffe, Wohnhäuser) – dafür darf die Kasse bis auf
 *  wenige hundert Taler sinken. Dann das Wachsen (Steinbruch, Kontor, Dienste, Warenketten, Werft, Militär) –
 *  nur mit positiver Bilanz und mit der Reserve des Charakters in der Kasse. */
function decide(g: Game, p: Player, c: City): boolean {
  const n = (t: BuildingId) => c.n[t] ?? 0;
  const markets = marktGrenze(g, c.island);
  c.mode = 'noetig';
  if (p.money >= 0) {
    if (!n('holzfaeller') && (housesWanted(g, p, c) || c.lager.holz < 8) && place(g, p, c, 'holzfaeller')) return true;
    // zu jeder Schweinezucht gehört eine Fleischerei (erst sie macht Nahrung daraus)
    if (n('schweinezucht') > n('fleischerei') && place(g, p, c, 'fleischerei')) return true;
    // (KI2e) ebenso Mühle und Bäckerei zum Getreide (halbe Nahrungsketten)
    if (halbeKette(g, p, c, ['nahrung'])) return true;
    // Nahrung: auch für die Bewohner, die noch einziehen (die Häuser füllen sich und steigen auf)
    // (ist das Lager voll Nahrung, fehlt keine – dann holen die Karren nur nicht nach)
    // – oder der Vorrat reicht keine 3 Minuten mehr (die Schätzung kann daneben liegen, der Vorrat nicht)
    const eat = c.pop * PER_HEAD;
    // (KI2b) nach der dauerhaften Erzeugung, nicht nach dem Lager: das Lager ist nur ein Puffer (vorher wartete die KI,
    // bis es fast leer war – dann kam neue Nahrung zu spät)
    // (KI2f) … oder es gibt schon Bürger, und die Aufstiege sind gesperrt, weil die Nahrung für die bereitstehenden Häuser nicht
    // reicht (assess) – sonst blieb die Sperre für immer: Neue Nahrungsbetriebe kamen nur für die heutigen Bewohner, und die
    // Bürger erreichten die 210 für das Badehaus nie. (Vor den ersten Bürgern nicht: Dann gehen Wirtshaus und Schule vor.)
    const fuerAufstieg = c.top >= 2 && (p.brain as Brain).sperrGrund === 'bald nahrung' && c.food < c.pop + c.room + 160;
    if (fuerAufstieg || (c.food < c.pop + c.room + 45 && c.lager.nahrung < c.cap * 0.8) || (c.lager.nahrung < Math.min(3 * eat, c.cap * 0.4) && c.food < (c.pop + c.room) * 1.3 + 45) || (c.lager.nahrung < 8 && c.hungry > 0)) {
      if (placeFood(g, p, c)) return true;
      // kein Platz für Fischer, Jäger oder Schweine: mit einem Marktplatz neue Gründe erschließen – (KI2b) höchstens
      // alle 5 Minuten einer und nur mit etwas Geld (vorher entstanden so 6 Marktplätze in 15 Minuten)
      const b = p.brain as Brain;
      // (KI2c) schon ab 600 Talern, bei Hunger ab 350 (1 000 hatte die KI selten); kein Platz: Nahrung für eine Kolonie vormerken
      (b.platz ??= {}).nahrung = g.time;
      if (c.food < c.pop + 10 && n('markt') && n('markt') < markets && p.money > (c.hungry ? 350 : 600) && g.time >= (b.wait?.gruende ?? 0) && place(g, p, c, 'markt', true)) {
        (b.wait ??= {}).gruende = g.time + 300;
        return true;
      }
    }
    if (!n('markt') && place(g, p, c, 'markt')) return true;
    // (KI2c) Stau der Marktkarren: Betriebe liegen voll, obwohl im Lager Platz für ihre Ware ist (der Karren ihres
    // Marktplatzes kommt nicht hinterher) – dann ein Marktplatz mit eigenem Karren genau dort, auch über die übliche Zahl
    // hinaus. Vorher hungerten so ganze Städte, während die Bäckerei voll Brot lag und die Mühle 90 t Mehl im Lager hatte.
    if (stauMarkt(g, p, c, markets)) return true;
    // Karren: kommen viele Betriebe auf wenige Karren (oder staut es sich schon: Häuser hungern, oder die Nahrung
    // im Lager wird knapp, während Betriebe voll liegen), ein weiterer Marktplatz dort, wo er die Wege am meisten
    // verkürzt
    if (n('markt') && n('markt') < markets) {
      const waiting = c.prod.filter((o) => o.status === 'lagerVoll' && c.lager[BUILDINGS[o.type].prod!.output] < c.cap - 3).length;
      const jammed = c.hungry >= 2 || (c.pop >= 60 && c.lager.nahrung < 10 && waiting >= 2);
      if ((jammed || c.prod.length >= 8 * n('markt')) && ready(g, p, c, 'markt')
        && place(g, p, c, 'markt', false, hubSites(g, p, c, jammed ? HUB_GAIN_JAM : HUB_GAIN))) return true;
    }
    // Kapelle und Stoffe lassen Pioniere zu Siedlern aufsteigen – nur, solange die Stadt wachsen darf
    // (oder schon Siedler da sind, die beides brauchen)
    const up = c.top >= 1 || aiPop(g, p.id) < popGrenze(g);
    if (up && c.pop >= 20 && !n('kapelle') && !n('kirche') && place(g, p, c, 'kapelle')) return true;
    if (up && c.pop >= 35 && !n('schaffarm') && !n('baumwollplantage') && place(g, p, c, 'schaffarm')) return true;
    if ((n('schaffarm') || n('baumwollplantage')) && !n('weberei') && place(g, p, c, 'weberei')) return true;
    // weitere Holzfäller, solange gebaut wird (Holzbedarf) oder das Holzlager fast leer ist – große Städte brauchen mehr
    if (n('holzfaeller') < 3 + Math.floor(c.houses.length / 40) && woodWanted(g, c) && place(g, p, c, 'holzfaeller')) return true;
    // (KI2b) Grundbedarf der Siedler: Stoffe und Alkohol sind nötig, nicht Luxus. Fehlen sie, wächst ihre Kette schon
    // hier (z. B. eine zweite Schaffarm für die Weberei). Vorher kamen weitere Betriebe nur im Modus „wachsen“, den die
    // KI kaum je erreichte – die Siedler blieben ohne Stoffe, unzufrieden und stiegen wieder ab.
    // Findet sich kein Platz, merkt sich die KI die Ware für eine Kolonie.
    const b = p.brain as Brain, mg = b.mangel ?? {};
    if (c.top >= 1 || c.topN >= 6) for (const gd of ['stoff', 'alkohol'] as GoodId[]) {
      // Alkohol erst mit etwas Geld und satten Häusern (die Brauerei nähme sonst der Bäckerei das Getreide weg)
      // (KI2d) dafür genügt, dass niemand hungert (vorher musste das Nahrungslager zu 30 % voll sein – in großen Städten war
      // es das selten, und 60 bis 80 Siedlerhäuser warteten ohne eigene Alkohol-Kette auf die ersten Bürger)
      const satt = !c.hungry;
      // (KI2c) was die Kolonien liefern, ist im Mangel schon abgezogen – liefern sie zu wenig, wächst die Kette auch hier
      // (vorher genügten 0,5 t je Minute von einer Kolonie, und der Heimat fehlten dauerhaft 8 bis 14 t Stoffe)
      // (KI2d) Alkohol schon ab 400 Talern (vorher 900): Er ist Grundbedarf der Bürger, und ohne ihn blieben sie unzufrieden
      if ((mg[gd] ?? 0) <= 0.3 || (gd === 'alkohol' && (p.money < 400 || !satt)) || !canMake(g, p, gd, c.island, true)) continue;
      if (growChain(g, p, c, gd)) return true;
      (b.platz ??= {})[gd] = g.time;
      // (KI4) kein guter Platz mehr für die Farmen: neues Land mit einem Marktplatz erschließen (höchstens alle 4 Minuten)
      if (n('markt') && n('markt') < markets && p.money > 600 && !c.hungry && g.time >= (b.wait?.gruende ?? 0) && place(g, p, c, 'markt', true)) {
        (b.wait ??= {}).gruende = g.time + 240;
        return true;
      }
    }
    // (KI2b) Werkzeugschmiede früh (ab 100 Siedlern): Eisen kauft die KI am Kontor (1 Eisen → 2 Werkzeug) – Werkzeug
    // zum Sofort-Preis war ihr größter Kostenfresser (über die Hälfte ihrer Einnahmen)
    if (!n('schmiede') && (c.out.werkzeug ?? 0) < 1 && c.lager.werkzeug < 20 && p.money > 900 && allowed(g, p, 'schmiede') && place(g, p, c, 'schmiede')) return true;
    // (KI2d) Steinbruch gehört zum Nötigen, sobald es Siedler gibt: Wirtshaus (6), Schule (9) und jeder Aufstieg zum Bürger
    // (6) brauchen Steine. Vorher kam er erst im Modus „wachsen“ – viele Gegner kauften jede Tonne am Kontor (bis 3 000
    // Taler in 15 Minuten), und nach 90 Minuten warteten bis zu 51 Siedlerhäuser nur auf Steine
    if (!n('steinbruch') && (c.top >= 1 || c.pop >= 40) && hasBerg(g, c.island) && place(g, p, c, 'steinbruch')) return true;
    // (KI2d) Werkzeug aus eigenem Erz, sobald erlaubt (120 Siedler) und die Insel Erz hat: Mine, Schmelze und Schmiede
    // kosten zusammen etwa 110 Taler Unterhalt je Minute und liefern gut 6 t Werkzeug – am Kontor kostet eine Tonne 126
    // Taler, über gekauftes Eisen 62. Werkzeug war der größte Posten der Gegner (oft ein Drittel aller Ausgaben).
    if (p.money > (n('erzmine') ? 600 : 1500) && (!n('erzmine') || !n('erzschmelze')) && canMake(g, p, 'eisen', c.island, true) && growChain(g, p, c, 'werkzeug')) return true;
    if (buergerDienste(g, p, c)) return true;
  }
  // (KI2b) Werft und zweites Schiff sind nötig – aber erst nach der zweiten Insel (sonst fehlte das Geld dafür)
  // oder bei Gefahr (Kriegsschiffe, Truppen übers Meer)
  if (p.money >= 0 && c.hungry < 2 && !(p.brain as Brain).sparen && !(p.brain as Brain).vorrang && schiffNoetig(g, p) && shipyard(g, p, c)) return true;
  // (R2-Fix2) Rüsten ist nötig, sobald es ansteht (Eroberin ab 200 Siedlern, die anderen bei Gefahr oder als große
  // Stadt): Burg, Türme und Waffen kommen dann vor neuen Häusern und Diensten. Vorher lief das Rüsten nur mit halber
  // Reserve in der Kasse – die hatte die KI fast nie, und im Krieg hatten die meisten Gegner keinen Soldaten.
  // (Hungern Häuser, gehen Nahrung und deren Nachkauf vor – dann rüstet die KI erst danach.)
  if (p.money >= 0 && c.hungry < 2 && mustArm(g, p, c)) {
    c.mode = 'noetig';
    if (military(g, p, c)) return true;
  }
  // Wohnhäuser bringen Steuern und kosten nur Holz – aber nur so viele, wie satt werden (auch die, die noch
  // einziehen), bis zur Hausgrenze der Insel und zur Einwohnergrenze (Tempo des Spielers). (KI2b) Auch, wenn das
  // Nahrungslager fast voll ist oder deutlich wächst – dann reicht die Nahrung, auch wenn die Schätzung anderes sagt.
  const fed = c.pop < 60 || c.lager.nahrung >= Math.min(2 * c.pop * PER_HEAD, c.cap * 0.3);
  // (KI2c) Die Nahrung muss auf Dauer reichen: höchstens 15 Bewohner mehr, als die Betriebe satt machen (vorher 30), und
  // ein volles Lager allein genügt nicht mehr – die Betriebe müssen dann wenigstens 90 % liefern. Vorher wuchsen Städte
  // mit dem Wild der ersten Minuten, und sobald es erschöpft war, hungerte ein Drittel der Häuser.
  const trend = (p.brain as Brain).essenTrend?.d ?? 0;
  const satt = c.pop + c.room + 3 < c.food + 15
    || (!c.hungry && c.food >= (c.pop + c.room) * 0.9 && (c.lager.nahrung >= c.cap * 0.8 || (trend > 1 && c.lager.nahrung >= 20)));
  if (housesWanted(g, p, c) && fed && c.hungry < 2 && satt && c.lager.holz >= (BUILDINGS.haus.cost.holz ?? 0)) {
    const sites = ready(g, p, c, 'haus') ? houseSites(g, p, c) : [];
    // Liegt der beste Platz an keiner Straße: erst das Wegeraster bis dorthin verlängern (Haus im nächsten Schritt)
    if (sites.length && !touchesRoad(g, 'haus', sites[0].x, sites[0].y) && streetTo(g, p, c, sites[0])) return true;
    if (place(g, p, c, 'haus', false, sites)) return true;
    // kein Platz mehr im Bereich der Marktplätze: Gebiet mit einem neuen Marktplatz erweitern
    if (p.money > 1000 && n('markt') && n('markt') < markets && place(g, p, c, 'markt', true)) return true;
  }
  if (p.money < 0 || (p.brain as Brain).sparen || (p.brain as Brain).werftSparen) return false;
  // (KI2c) Krieg oder Vorwarnung und noch zu wenig Soldaten oder unbewaffnete Kriegsschiffe: das Wachsen ruht, das Geld
  // geht in Söldner, Schwerter und Kanonen (vorher gab die KI auch im Krieg jeden Taler für Betriebe aus – die Eroberin
  // blieb bei einem Soldaten und ihre Kriegsschiffe ohne Kanonen)
  if (kriegskasse(g, p)) return false;
  c.mode = 'wachsen';
  // Steine für Aufstiege, Plantagen und große Gebäude: ein Steinbruch, sobald erlaubt
  if (!n('steinbruch') && c.pop >= 40 && hasBerg(g, c.island) && place(g, p, c, 'steinbruch')) return true;
  // Werkzeug selbst schmieden, sobald es erlaubt ist (Schmiede ab 100, Erzmine ab 120 Siedlern): Werkzeug braucht
  // jeder Bau und jeder Aufstieg, gekauft kostet es am meisten Geld. Auf Inseln mit Erz die ganze Kette, sonst
  // nur die Schmiede – das Eisen bringt dann der Händler (1 Eisen → 2 Werkzeug, billiger als Werkzeug zu kaufen).
  if ((c.out.werkzeug ?? 0) < 1.5 && c.lager.werkzeug < 30) {
    if (canMake(g, p, 'werkzeug', c.island, true) && growChain(g, p, c, 'werkzeug')) return true;
    if (!(c.n.schmiede ?? 0) && allowed(g, p, 'schmiede') && !canMake(g, p, 'eisen', c.island, true) && place(g, p, c, 'schmiede')) return true;
  }
  // Rüsten: die Eroberin ab 200 Siedlern, die anderen bei Gefahr (Krieg, Vorwarnung, Ärger) oder als große Stadt.
  // Fehlen dann Burg oder Soldaten, kommt das Militär vor allem anderen – und solange das Geld dafür nicht reicht,
  // spart die KI (nur noch Nötiges wird gebaut), damit Burg, Waffen und Sold bezahlbar werden. Ohne dieses Sparen
  // gaben die Gegner jeden Taler für Betriebe aus und hatten im Krieg keinen einzigen Soldaten.
  const ruesten = mustArm(g, p, c);
  if (ruesten && military(g, p, c)) return true;
  // die Eroberin braucht für ihre Kriegsschiffe eine Werft – sobald die Burg steht, gehört sie zum Rüsten
  if (ruesten && persoenlichkeit(p).ruestetFrueh && (c.n.burg ?? 0) && shipyard(g, p, c)) return true;
  // fehlt noch die Burg, spart die KI dafür – aber erst nach dem Nötigen oben (Stoffe, Schmiede …), sonst
  // verhungerte die Versorgung (KI2b)
  if (ruesten && !(c.n.burg ?? 0) && p.money < reserve(p) * 0.5 + 1000) return false;
  // Werft und zweites Schiff (die Eroberin baut dort auch ihre Kriegsschiffe)
  if (shipyard(g, p, c)) return true;
  // Kontor ausbauen: mehr Lagerplatz und mehr Plätze für Aufträge beim Händler
  if (upgradeKontor(g, p, c)) return true;
  // Bedarfs-Planer: Dienste und Warenketten für die heutigen Stufen und den nächsten Aufstieg
  if (planNeeds(g, p, c)) return true;
  // Burg, Türme, Waffenschmieden
  if (military(g, p, c)) return true;
  return false;
}

/** (KI2c) Wie viele Marktplätze die KI wegen eines Staus über die übliche Zahl hinaus bauen darf */
const STAU_PLUS = 3;

/**
 * (KI2c) Stau der Marktkarren auflösen: Betriebe, deren Lager voll ist, obwohl im Insellager reichlich Platz für ihre
 * Ware ist (es kommt kein Karren), bekommen einen neuen Marktplatz in Reichweite – dort, wo er die meisten davon
 * abdeckt (Nahrung zählt doppelt). Höchstens alle 2 Minuten einer.
 */
function stauMarkt(g: Game, p: Player, c: City, markets: number): boolean {
  const b = p.brain as Brain;
  if ((c.n.markt ?? 0) >= markets + STAU_PLUS || g.time < (b.wait?.stau ?? 0) || p.money < 500) return false;
  const stuck = stauBetriebe(g, p, c.island);
  const weight = stuck.reduce((a, s) => a + s.w, 0);
  if (weight < 2) return false;
  (b.wait ??= {}).stau = g.time + 120;
  const reach = g.pickupOf({ type: 'markt' }) - 1.5;
  const net = netOf(g, p, c);
  const sites = scan(g, p.id, c, 'markt', (x, y) => {
    const link = ringCost(net, 'markt', x, y);
    if (link > LINK_MAX) return null;
    let v = 0;
    for (const s of stuck) if (Math.hypot(s.at[0] - x - 1.5, s.at[1] - y - 1.5) <= reach) v += s.w;
    return v < 2 ? null : v * 10 - link * 0.5 - gridTiles(c, 'markt', x, y) * 0.5;
  }, 3);
  if (!sites.length) return false;
  const mode = c.mode;
  c.mode = 'noetig';
  stauBau = true;
  const ok = place(g, p, c, 'markt', false, sites);
  stauBau = false;
  c.mode = mode;
  return ok;
}
/** (KI2e) gerade wird ein Marktplatz gegen einen Stau gebaut – das geht auch beim strengen Sparen (sonst verhungerte die Stadt,
 *  während sie für die Kirche spart, weil die Karren die Nahrung nicht mehr abholten) */
let stauBau = false;

/** (KI2c) Betriebe im Stau: Lager voll, in Reichweite eines Karrens, und im Insellager ist noch Platz für ihre Ware
 *  (unter der Hälfte) – es kommt nur kein Karren. w = Gewicht (Nahrung und ihre Vorprodukte 2, sonst 1). */
export function stauBetriebe(g: Game, p: Player, island: number): { at: [number, number]; w: number }[] {
  const l = g.lagerOf(p.id, island), cap = g.capOf(p.id, island);
  const out: { at: [number, number]; w: number }[] = [];
  if (!l) return out;
  for (const o of g.buildings) {
    if (o.owner !== p.id || o.island !== island || o.status !== 'lagerVoll' || !g.inReach.has(o.id)) continue;
    const gd = BUILDINGS[o.type].prod?.output;
    if (!gd || l[gd] >= cap * 0.5) continue;
    const food = gd === 'nahrung' || gd === 'schweine' || gd === 'mehl' || gd === 'getreide';
    // (KI2e) ebenso eine Ware, die im Lager fast ganz fehlt (z. B. Werkzeug: die Schmiede lag voll, im Lager 0 t – kein Haus
    // stieg mehr zum Bürger auf)
    out.push({ at: g.center(o), w: food || l[gd] < 3 ? 2 : 1 });
  }
  return out;
}

/** Nahrung: den Betrieb wählen, der an seinem besten Platz am meisten liefert. Ab 75 Siedlern auch Getreide,
 *  Mühle und Bäckerei (die Kette setzt growChain der Reihe nach) – wenn Fisch und Wild nicht mehr viel hergeben. */
function placeFood(g: Game, p: Player, c: City): boolean {
  let best: { type: BuildingId; v: number; sites: Cand[] } | null = null;
  for (const type of ['fischer', 'jagdhuette', 'schweinezucht'] as BuildingId[]) {
    // Wild wächst langsam nach: nur wenige Jagdhütten
    // (KI4) doppelt so viele wie vorher (höchstens 4 bzw. 5 je Stadt, der Rest musste von der Kolonie kommen): Auf den großen Inseln
    // ist genug Wald und Weide da, und ein enger Platz scheidet jetzt schon über die Ergiebigkeit aus (mindestErgiebig)
    if (type === 'jagdhuette' && (c.n.jagdhuette ?? 0) >= 2 + Math.floor(c.houses.length / 20)) continue;
    // Weiden teilen sich die Schweine: nicht mehr als die Insel trägt
    if (type === 'schweinezucht' && (c.n.schweinezucht ?? 0) >= 2 + Math.floor(c.houses.length / 15)) continue;
    if (!ready(g, p, c, type)) continue;
    let sites = sitesFor(g, p, c, type);
    if (type === 'schweinezucht') sites = sites.filter((st) => weideFrei(g, p, c.island, st.x, st.y));
    if (!sites.length) continue;
    const pr = BUILDINGS[type].prod!;
    // Nahrung je Minute; Schweine werden erst in der Fleischerei zu je 2 Nahrung (die kostet extra)
    const v = (60 / pr.time) * (pr.amount ?? 1) * sites[0].eff * (pr.output === 'nahrung' ? 1 : 2 * 0.7);
    if (!best || v > best.v) best = { type, v, sites };
  }
  // Brot: eine Getreidefarm (6 t/min) ergibt über Mühle und Bäckerei etwa 6 Nahrung je Minute
  if ((!best || best.v < 5) && canMake(g, p, 'mehl', c.island, true) && growChain(g, p, c, 'nahrung', 0, 'baeckerei')) return true;
  return !!best && place(g, p, c, best.type, false, best.sites);
}

/**
 * (KI2b) Darf hier eine Schweinezucht hin? Schweine fressen dieselbe Weide wie die Schafe: Solange Stoffe fehlen (oder
 * knapp im Lager sind), keine Schweinezucht, deren Weide die einer eigenen Schaffarm berührt – vorher sank so die
 * Wolle und mit ihr die Stoffe auf 0.
 */
export function weideFrei(g: Game, p: Player, island: number, x: number, y: number): boolean {
  const l = g.lagerOf(p.id, island);
  const knapp = ((p.brain as Brain | undefined)?.mangel?.stoff ?? 0) > 0 || (l?.stoff ?? 0) < 20;
  if (!knapp) return true;
  const reach = (BUILDINGS.schaffarm.work ?? 4) + (BUILDINGS.schweinezucht.work ?? 4) + 1.5;
  const half = BUILDINGS.schweinezucht.size / 2;
  for (const o of g.buildings) {
    if (o.owner !== p.id || o.island !== island || o.type !== 'schaffarm') continue;
    const [sx, sy] = g.center(o);
    if (Math.hypot(x + half - sx, y + half - sy) <= reach) return false;
  }
  return true;
}

/** (KI2b) Ein weiterer Betrieb dieser Art wäre unnütz: Bei einer Werkstatt steht eine gleiche schon ohne Rohstoff da
 *  oder ihr Lager ist voll (vorher entstanden so z. B. 9 Bäckereien in 10 Minuten neben einer, der das Mehl fehlte); bei
 *  Farmen und Plantagen sind schon zwei gleiche erschöpft (die Felder geben nicht mehr her – vorher standen bis zu
 *  9 Getreidefarmen um eine Mühle). Fischer, Jäger und Holzfäller wählen ihren Platz nach der Ergiebigkeit. */
export function werkstattUnnoetig(g: Game, p: Player, island: number, type: BuildingId): boolean {
  const d = BUILDINGS[type];
  if (!d.prod) return false;
  if (d.harvest) {
    if (d.harvest.res !== 'feld') return false;
    // (L4) nur noch Farmen ganz ohne Felder: Seit jedes Feld einer Farm allein gehört, teilen sie sich keine Ernte mehr
    let n = 0;
    for (const o of g.buildings) if (o.owner === p.id && o.island === island && o.type === type && o.status === 'erschoepft') n++;
    return n >= 2;
  }
  return g.buildings.some((o) => o.owner === p.id && o.island === island && o.type === type && (o.status === 'rohstoff' || o.status === 'lagerVoll'));
}

/** Bauplatz-Kandidat: Ecke, Bewertung, Ergiebigkeit */
interface Cand { x: number; y: number; s: number; eff: number }

/** (L4) Fehlende Felder nachlegen (zum selben Preis wie der Spieler): Ein Weg hat welche überbaut, beim Bau reichte das Geld
 *  nicht, oder inzwischen ist Platz frei. Je Betrieb höchstens einmal in der Minute; true = es wurde gebaut. */
function felderPflege(g: Game, p: Player, c: City): boolean {
  if (p.money < NOTGROSCHEN) return false;
  const retry = memo(g).retry;
  for (const o of c.prod) {
    if (!hatFelder(o.type) || (o.felder?.length ?? 0) >= feldBedarf(o.type) || g.time < (retry.get(-o.id) ?? 0)) continue;
    retry.set(-o.id, g.time + 60);
    return g.felderErgaenzen(o).n > 0;
  }
  return false;
}

/** Darf und kann die KI das bauen (Freischaltung, Wartezeit, Geld und Material notfalls vom Händler)?
 *  Zum Wachsen (c.mode) nur mit positiver Bilanz und Reserve in der Kasse. */
function ready(g: Game, p: Player, c: City, type: BuildingId): [GoodId, number][] | null {
  const d = BUILDINGS[type];
  const wait = (p.brain as Brain).wait?.[type];
  if (wait !== undefined && g.time < wait) return null;
  if (!allowed(g, p, type)) return null;
  const grow = c.mode === 'wachsen';
  // (L4) mit den Feldern der Farm oder Plantage: Das Geld muss für alle reichen
  const cost = hatFelder(type) ? { ...d.cost, taler: (d.cost.taler ?? 0) + feldBedarf(type) * FELD_PREIS } : d.cost;
  if (grow && (c.plus < 0 || p.money - (cost.taler ?? 0) < reserve(p) * 0.5)) return null;
  // (KI2c) Sparziel: nur, was trotzdem sein muss – und Kolonien bauen weiter (ihr Geld kommt aus derselben Kasse, ihre
  // Ketten sind aber gerade das, wofür die Heimat Waren braucht)
  const z = (p.brain as Brain).sparziel ?? 0;
  // (KI2d) beim strengen Sparen (Kirche und Badehaus, Militär) sparen auch die Kolonien: nur Lebensnotwendiges – vorher
  // kam das Geld für ein verlorenes Kriegsschiff der Eroberin in 30 Minuten nicht zusammen
  // (im Krieg und nach einer Vorwarnung nicht: dann liefern die Kolonien die Nahrung, die sonst fehlt)
  const heimat = c.island === (p.brain as Brain).island || (streng(g, p) && !atWar(g, p.id, HUMAN) && p.warnAt === undefined);
  if (z && heimat && !trotzSparen(g, p, type) && p.money - (cost.taler ?? 0) < z) return null;
  return shopping(g, p, c, cost, grow ? reserve(p) : NOTGROSCHEN);
}

/** Freigeschaltet für diesen Gegner (Einwohner auf einer seiner Inseln) und schon im Spiel
 *  (Feuerwehr und Arzt erst, wenn ihr Spielteil sie freigibt) */
function allowed(g: Game, p: Player, type: BuildingId): boolean {
  const d = BUILDINGS[type];
  if (!g.isReady(type)) return false;
  // Freischaltungen bleiben wie beim Spieler, auch wenn Häuser wieder absteigen (KI2b)
  return !(d.category && d.unlock && !g.reached(d.unlock, p.id));
}

/** Fehlendes Baumaterial für einen Bau. null = geht nicht: zu wenig Taler, oder der Kauf am Kontor
 *  würde die Reserve (floor) angreifen. Gekauft wird nie auf Vorrat – zum Preis des Sofort-Handels wie der Spieler. */
function shopping(g: Game, p: Player, c: City, cost: Cost, floor: number): [GoodId, number][] | null {
  const taler = cost.taler ?? 0;
  if (taler > p.money) return null;
  const buy: [GoodId, number][] = [];
  let spend = 0;
  for (const k of BUILD_GOODS) {
    const lack = Math.ceil((cost[k] ?? 0) - c.lager[k]);
    if (lack <= 0) continue;
    const pr = PRICES[k];
    if (!pr) return null;
    buy.push([k, lack]);
    spend += lack * pr.kaufen * 1.4;
  }
  if (spend > 0 && (p.money - spend <= floor || p.money - spend < taler)) return null;
  return buy;
}

/** Bauen: Platz suchen (oder die schon gefundenen nehmen), fehlendes Material kaufen, setzen,
 *  ans Wegenetz anschließen */
function place(g: Game, p: Player, c: City, type: BuildingId, expand = false, found?: Cand[]): boolean {
  const buy = ready(g, p, c, type);
  if (!buy) return false;
  const d = BUILDINGS[type];
  if (werkstattUnnoetig(g, p, c.island, type)) return false;
  const cands = found ?? (type === 'markt' ? marketSites(g, p, c, expand) : sitesFor(g, p, c, type));
  if (!cands.length) {
    if (!found && (type === 'werft' || (type === 'markt' && expand)) && platzFreimachen(g, p, c, type)) return true;
    const b = p.brain as Brain;
    // (KI4) eine Suche mit eigenen Plätzen (Stau) sperrt die allgemeine nicht mehr
    if (!found) (b.wait ??= {})[type] = g.time + RETRY;
    return false;
  }
  // erst jetzt kaufen, genau so viel, wie dieser Bau braucht
  for (const [gd, k] of buy) if (sofort(g, p.id, c.island, gd, k) < k) return false;
  // (KI3) Gebäude und Anschlussweg: das Spiel rechnet danach nur einmal neu
  return g.einmalNeu(() => {
    for (const s of cands) {
      if (!g.place(type, s.x, s.y, p.id).ok) continue;
      const nb = g.buildingAt(s.x, s.y);
      if (nb && (d.prod || type === 'markt')) connect(g, p, c, nb);
      // (L4) führt der Anschlussweg über eigene Felder, gleich Ersatz anlegen
      if (nb && hatFelder(type)) g.felderErgaenzen(nb);
      dirty(c);
      c.n[type] = (c.n[type] ?? 0) + 1;
      return true;
    }
    return false;
  });
}

/** Bauplätze für Betriebe, Dienste und Wohnhäuser – beste zuerst */
function sitesFor(g: Game, p: Player, c: City, type: BuildingId): Cand[] {
  const d = BUILDINGS[type];
  if (type === 'haus') return houseSites(g, p, c);
  if (d.tower) return towerSites(g, p, c, type);
  if (d.trains) return nearSites(g, p, c, type);
  if (!d.prod) return serviceSites(g, p, c, type);
  const net = netOf(g, p, c);
  const res = d.harvest?.res;
  const near = res ? resourceNear(g, c, type) : null;
  const farm = res === 'feld' || res === 'weide';
  const half = d.size / 2;
  const served = cartReach(g, c);
  const sheep = res ? [] : c.prod.filter((o) => o.type === 'schaffarm').map((o) => g.center(o));
  const acker = res ? null : farmland(g, c);
  // grob: Anschluss ans Wegenetz, in Reichweite der Marktkarren, Rohstoffe in der Nähe (schnelle Schätzung),
  // kurzer Weg zum Kontor
  const rough = scan(g, p.id, c, type, (x, y) => {
    const link = ringCost(net, type, x, y);
    if (link > LINK_MAX || !served(x + half, y + half)) return null;
    const dist = Math.hypot(x + half - c.kx, y + half - c.ky);
    // (KI2b) Werkstätten nicht auf die Weide der Schafe stellen
    const weide = (sheep.some(([sx, sy]) => (sx - x - half) ** 2 + (sy - y - half) ** 2 <= SHEEP_R2) ? 4 : 0) + (acker ? acker(x, y, x + d.size - 1, y + d.size - 1) * 0.8 : 0);
    return (near ? near(x, y) : 0) - link * 0.5 - dist * 0.05 - gridTiles(c, type, x, y) * 0.3 - weide;
  }, farm ? 24 : near ? 12 : 3);
  if (!near && !d.needs) return rough;
  // genau: Ergiebigkeit wie im Spiel, aber nur für die besten Kandidaten
  const fine: Cand[] = [];
  for (const s of rough) {
    const eff = g.siteEfficiency(type, s.x, s.y);
    // (KI2b) Schafe brauchen viel freie Weide: eine Schaffarm nur, wo sie gut die Hälfte liefert (sonst lieber eine Kolonie)
    // (KI4) dasselbe für alle Farmen und Plantagen: nur, wo Weide oder Felder für gut drei Viertel reichen (nach Abzug dessen,
    // was die Nachbarn mitnutzen) – vorher standen sie so dicht, dass jede nur 45 % lieferte und die halbe Zeit ruhte
    if (eff < mindestErgiebig(type) * g.fertility(type, s.x, s.y)) continue;
    const link = ringCost(net, type, s.x, s.y);
    const dist = Math.hypot(s.x + half - c.kx, s.y + half - c.ky);
    fine.push({ x: s.x, y: s.y, eff, s: eff * 10 - link * 0.5 - dist * 0.1 - gridTiles(c, type, s.x, s.y) * 0.3 });
  }
  return fine.sort((a, b) => b.s - a.s);
}

/** (KI4) So ergiebig muss der Platz für einen Rohstoffbetrieb mindestens sein (Anteil der vollen Leistung, ohne die
 *  Fruchtbarkeit der Insel) – sonst lieber neues Land mit einem Marktplatz erschließen */
export function mindestErgiebig(type: BuildingId): number {
  const res = BUILDINGS[type].harvest?.res;
  return res === 'weide' || res === 'feld' ? 0.75 : res === 'wild' ? 0.5 : 0.35;
}

/** (KI4) Weide und Felder, die eigene Farmen gerade nutzen: Zahl solcher Felder in einem Rechteck (Summenbild, einmal je
 *  Entscheidung). Häuser, Dienste und Werkstätten meiden sie – jedes überbaute Feld fehlt der Farm für immer. */
function farmland(g: Game, c: City): Area {
  if (c.farmland) return c.farmland;
  const [x0, y0, x1, y1] = c.box;
  const W = x1 - x0 + 1, m = new Uint8Array(W * (y1 - y0 + 1));
  for (const o of c.prod) {
    const d = BUILDINGS[o.type], res = d.harvest?.res;
    if (res !== 'weide' && res !== 'feld') continue;
    // (L4) Felder sind angelegt und werden ohnehin nie überbaut (fits); das Gras daneben braucht nur, wem noch welche fehlen
    if (res === 'feld' && (o.felder?.length ?? 0) >= feldBedarf(o.type)) continue;
    const ox = o.x + d.size / 2, oy = o.y + d.size / 2, r = d.work ?? 4;
    for (let y = Math.max(y0, Math.floor(oy - r)); y <= Math.min(y1, Math.ceil(oy + r)); y++) for (let x = Math.max(x0, Math.floor(ox - r)); x <= Math.min(x1, Math.ceil(ox + r)); x++)
      if ((x + 0.5 - ox) ** 2 + (y + 0.5 - oy) ** 2 <= r * r && g.resOk(res, y * g.size + x)) m[(y - y0) * W + x - x0] = 1;
  }
  let i = 0;
  return (c.farmland = areaSum(g.size, x0, y0, x1, y1, () => m[i++]));
}

/** Reichweite der Marktkarren: Sie holen nur Waren von Betrieben, die höchstens so weit (Abholweite) vom
 *  Kontor oder von einem angeschlossenen Marktplatz entfernt sind – weiter draußen bliebe alles liegen. */
function cartReach(g: Game, c: City): (cx: number, cy: number) => boolean {
  const kern = kernOf(g, c);
  const homes = c.claim.filter((m) => kern.hubs.has(m.id)).map((m) => ({ at: g.center(m), r: g.pickupOf(m) - 0.5 }));
  return (cx, cy) => homes.some(({ at, r }) => (at[0] - cx) ** 2 + (at[1] - cy) ** 2 <= r * r);
}

/** Dienste (Kapelle, Wirtshaus, Schule …): so viele Wohnhäuser wie möglich in Reichweite – zuerst die, denen
 *  dieser Dienst noch fehlt –, nicht weit vom Kontor. Die Häuser werden über ein Summenbild gezählt (ein
 *  Quadrat etwas kleiner als der Kreis), damit große Städte keine Rechenspitzen machen. */
function serviceSites(g: Game, p: Player, c: City, type: BuildingId, need?: Set<number>): Cand[] {
  const d = BUILDINGS[type];
  const r = (d.radius ?? 8) - 0.5, half = d.size / 2, N = g.size;
  const q = Math.max(1, Math.floor(r * 0.8));
  const [x0, y0, x1, y1] = c.box;
  const lacking = need ?? new Set<number>();
  if (!need) for (const h of c.houses) if (!g.coverage.get(h.id)?.has(type)) lacking.add(h.y * N + h.x);
  const counts = !!d.radius;
  const sum = counts ? pointSum(x0 - q, y0 - q, x1 + q, y1 + q, (set) => {
    for (const h of c.houses) set(h.x, h.y, 0.3);
    for (const k of lacking) set(k % N, (k / N) | 0, 2);
  }) : null;
  const acker = farmland(g, c);
  return scan(g, p.id, c, type, (x, y) => {
    const cx = Math.floor(x + half), cy = Math.floor(y + half);
    const covered = sum ? sum(cx - q - 1, cy - q - 1, cx + q, cy + q) : 0;
    if (counts && lacking.size && covered < Math.min(8, lacking.size * 2)) return null; // deckt kaum ein Haus ab, dem der Dienst fehlt
    return covered - Math.hypot(x + half - c.kx, y + half - c.ky) * 0.1 - gridTiles(c, type, x, y) - acker(x, y, x + d.size - 1, y + d.size - 1);
  }, 3);
}

/** Militär (Burg): nahe am Kontor, gern zwischen Kontor und Häusern */
function nearSites(g: Game, p: Player, c: City, type: BuildingId): Cand[] {
  const half = BUILDINGS[type].size / 2;
  return scan(g, p.id, c, type, (x, y) => {
    const dd = Math.hypot(x + half - c.kx, y + half - c.ky);
    return -Math.abs(dd - 7) - gridTiles(c, type, x, y) * 0.5;
  }, 3);
}

/** Wachtürme: an der Küste in 5 bis 12 Feldern ums Kontor, nicht neben einem anderen Turm */
function towerSites(g: Game, p: Player, c: City, type: BuildingId): Cand[] {
  const towers = c.mine.filter((o) => BUILDINGS[o.type].tower).map((o) => [o.x + 0.5, o.y + 0.5]);
  return scan(g, p.id, c, type, (x, y) => {
    const dd = Math.hypot(x + 0.5 - c.kx, y + 0.5 - c.ky);
    if (dd < 4 || dd > 13) return null;
    let near = 0;
    for (const [tx, ty] of towers) { const e = Math.hypot(tx - x - 0.5, ty - y - 0.5); if (e < 6) near += 6 - e; }
    let water = 0;
    for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) if (g.tile(x + i, y + j) === T.Wasser) water++;
    return Math.min(water, 6) - near * 2 - Math.abs(dd - 8) * 0.3 - (onGrid(c, x, y) ? 3 : 0);
  }, 3);
}

/** Wohnhäuser: im Bereich eines Marktplatzes (Pflicht), gern an einem Weg und bei der Kapelle,
 *  dicht beieinander, in den Blöcken zwischen den Rasterlinien (dort kommen später Straßen hin),
 *  nicht im Wald und nicht auf der Weide der Schaf- und Schweinezucht */
function houseSites(g: Game, p: Player, c: City): Cand[] {
  const N = g.size;
  const markets = c.claim.filter((o) => o.type === 'markt').map((o) => ({ at: g.center(o), r: (BUILDINGS.markt.radius ?? 15) - 0.5 }));
  if (!markets.length) return [];
  const chapels = c.mine.filter((o) => o.type === 'kapelle' || o.type === 'kirche').map((o) => ({ at: g.center(o), r: (BUILDINGS[o.type].radius ?? 9) - 0.5 }));
  const pastures = c.prod.filter((o) => { const res = BUILDINGS[o.type].harvest?.res; return (res === 'weide' || res === 'feld') && o.type !== 'schaffarm'; })
    .map((o) => ({ at: g.center(o), r: (BUILDINGS[o.type].work ?? 4) + 1 }));
  // (KI2b) die Weide der Schaffarmen bleibt frei: ohne sie keine Wolle, keine Stoffe – und ohne Stoffe steigen
  // die Siedler wieder ab (vorher wurden Weiden mit Häusern zugebaut)
  const sheep = c.prod.filter((o) => o.type === 'schaffarm').map((o) => ({ at: g.center(o), r: (BUILDINGS.schaffarm.work ?? 4) + 0.5 }));
  const inside = (list: { at: [number, number]; r: number }[], x: number, y: number) => list.some(({ at, r }) => (at[0] - x) ** 2 + (at[1] - y) ** 2 <= r * r);
  // (KI2b) locker bauen: Wo schon viele Häuser dicht beieinander stehen, bricht die Pest aus (src/events.ts: mehr als
  // 15 Häuser im Umkreis von 5 Feldern) und springt von Haus zu Haus – Häuser, die ständig Bewohner verlieren, werden
  // nie voll und steigen nie auf. Gezählt werden die Häuser im Quadrat ±7 Felder um den Platz (Summenbild).
  const [bx0, by0, bx1, by1] = c.box;
  const dense = pointSum(Math.max(0, bx0 - 8), Math.max(0, by0 - 8), Math.min(N - 1, bx1 + 8), Math.min(N - 1, by1 + 8), (set) => { for (const h of c.houses) set(h.x, h.y, 1); });
  const acker = farmland(g, c);
  return scan(g, p.id, c, 'haus', (x, y) => {
    const cx = x + 1, cy = y + 1;
    let best = 1e9;
    for (const m of markets) {
      const dd = Math.hypot(m.at[0] - cx, m.at[1] - cy);
      if (dd <= m.r && dd < best) best = dd;
    }
    if (best > 1e8 || inside(sheep, cx, cy) || dense(x - 7, y - 7, x + 7, y + 7) > DICHTE) return null;
    let v = -best * 0.1;
    if (inside(chapels, cx, cy)) v += 3;
    if (inside(pastures, cx, cy)) v -= 2;
    v -= acker(x, y, x + 1, y + 1) * 1.2;
    for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) {
      if (g.tiles[(y + j) * N + x + i] === T.Wald) v -= 1.5;
      if (onGrid(c, x + i, y + j)) v -= 4;
    }
    if (touchesRoad(g, 'haus', x, y)) v += 2;
    return v;
  }, 3);
}

/** Marktplatz: der erste möglichst mitten im Bauland, weitere am Rand mit möglichst viel neuem Land */
function marketSites(g: Game, p: Player, c: City, expand: boolean): Cand[] {
  const N = g.size, R = 14;
  const isl = g.islands[c.island];
  // Summenbild: wertvolle Felder (Bauland – beim Erweitern nur noch nicht beanspruchtes Land)
  const x0 = Math.max(0, c.box[0] - R - 2), y0 = Math.max(0, c.box[1] - R - 2);
  const x1 = Math.min(N - 1, c.box[2] + R + 2), y1 = Math.min(N - 1, c.box[3] + R + 2);
  const sum = areaSum(N, x0, y0, x1, y1, (_x, _y, k) => {
    if (g.islandOf[k] !== isl.id) return 0;
    const t = g.tiles[k];
    if (t === T.Wasser || t === T.Berg || g.occ[k]) return 0;
    return expand ? (g.own[k] < 0 ? 1 : 0) : (g.own[k] === p.id || g.own[k] < 0 ? 1 : 0);
  });
  const net = netOf(g, p, c);
  return scan(g, p.id, c, 'markt', (x, y) => {
    const link = ringCost(net, 'markt', x, y);
    // (KI4) zum Erweitern auch mit einem langen Anschlussweg (vorher höchstens 16): Sonst endete das Gebiet dort, wo die äußeren Häuser
    // stehen – ein Gegner blieb auf einer Insel mit 5 800 Feldern bei 1 550 stehen und hatte keinen Platz mehr für Farmen
    if (link > (expand ? LINK_NEU : LINK_MAX)) return null;
    const v = sum(x + 1 - R, y + 1 - R, x + 1 + R, y + 1 + R);
    const dist = Math.hypot(x + 1.5 - c.kx, y + 1.5 - c.ky);
    const lines = gridTiles(c, 'markt', x, y) * 0.5; // lieber in einem Block zwischen den Rasterlinien
    return expand ? v - link * 0.5 - lines : v * 0.1 - link * 0.5 - Math.abs(dist - 7) * 0.3 - lines;
  }, 3);
}

/** Ein weiterer Marktplatz (er bringt einen Karren mit) dorthin, wo er den Betrieben die weitesten Wege
 *  erspart. Gewinn = Summe der Strecken, um die Betriebe näher an einen Marktplatz oder das Kontor rücken
 *  (nur Betriebe in Reichweite der Karren). Bringt ein Platz zu wenig, gibt es keinen. */
function hubSites(g: Game, p: Player, c: City, minGain: number): Cand[] {
  const kern = kernOf(g, c);
  const hubs = c.claim.filter((m) => kern.hubs.has(m.id)).map((m) => g.center(m));
  const reach = g.pickupOf({ type: 'markt' }) - 0.5;
  const prods = c.prod.map((o) => g.center(o));
  const base = prods.map(([px, py]) => Math.min(...hubs.map(([hx, hy]) => Math.hypot(hx - px, hy - py))));
  const net = netOf(g, p, c);
  return scan(g, p.id, c, 'markt', (x, y) => {
    const link = ringCost(net, 'markt', x, y);
    if (link > LINK_MAX) return null;
    const cx = x + 1.5, cy = y + 1.5;
    let gain = 0;
    prods.forEach(([px, py], i) => {
      const d = Math.hypot(cx - px, cy - py);
      if (d < base[i] && d <= reach) gain += (base[i] - d) * 1.5; // Wege sind länger als die Luftlinie
    });
    return gain < minGain ? null : gain - link * 0.5 - gridTiles(c, 'markt', x, y) * 0.5;
  }, 3);
}


// ---------- Warenketten ----------

/** Betriebe je Ware in der Reihenfolge, in der die KI sie bevorzugt (Rest: wie in BUILDINGS) */
const PREF: Partial<Record<GoodId, BuildingId[]>> = {
  alkohol: ['weingut', 'rumbrennerei', 'brauerei'],
  wolle: ['baumwollplantage', 'schaffarm'],
  nahrung: ['fischer', 'jagdhuette', 'fleischerei', 'baeckerei'],
  erz: ['erzmine', 'tiefeErzmine'],
};
/** Ware → Betriebe, die sie herstellen */
const PRODUCERS: Partial<Record<GoodId, BuildingId[]>> = {};
for (const d of Object.values(BUILDINGS)) if (d.prod && d.category) (PRODUCERS[d.prod.output] ??= []).push(d.id);
for (const [gd, list] of Object.entries(PREF) as [GoodId, BuildingId[]][]) PRODUCERS[gd] = [...list, ...(PRODUCERS[gd] ?? []).filter((t) => !list.includes(t))];

/** (KI2e) Ware → Werkstätten, die sie verarbeiten */
const VERARBEITER: Partial<Record<GoodId, BuildingId[]>> = {};
for (const d of Object.values(BUILDINGS)) if (d.prod && d.category) for (const gd of Object.keys(d.prod.input ?? {}) as GoodId[]) (VERARBEITER[gd] ??= []).push(d.id);

/** (KI2e) Führt diese Werkstatt (über höchstens eine weitere Stufe) zu einer der Zielwaren? (Getreide → Mühle → Bäckerei) */
function fuehrtZu(type: BuildingId, ziele: GoodId[], depth = 0): boolean {
  const out = BUILDINGS[type].prod?.output;
  if (!out) return false;
  if (ziele.includes(out)) return true;
  return depth < 1 && (VERARBEITER[out] ?? []).some((u) => fuehrtZu(u, ziele, depth + 1));
}

/**
 * (KI2e) Halbe Ketten vervollständigen: Liefert ein Betrieb der Insel eine Ware, die niemand verarbeitet (oder deutlich mehr,
 * als die Werkstätten verarbeiten), kommt die nächste Werkstatt der Kette dazu – zur Schweinezucht die Fleischerei, zu den
 * Getreidefarmen Mühle und Bäckerei. Nur für Ketten, die zu einer der Zielwaren führen. Vorher standen auf Kolonien
 * Schweinezuchten ohne Fleischerei und Getreidefarmen ohne Mühle (die Kette wuchs dort nur im Modus „wachsen“, den die KI
 * mit ihrer kleinen Kasse kaum erreichte), und die Heimat hungerte. true = gebaut.
 */
function halbeKette(g: Game, p: Player, c: City, ziele: GoodId[]): boolean {
  const seen = new Set<GoodId>();
  for (const o of c.prod) {
    const gd = BUILDINGS[o.type].prod!.output;
    if (seen.has(gd) || ziele.includes(gd)) continue;
    seen.add(gd);
    const users = (VERARBEITER[gd] ?? []).filter((u) => fuehrtZu(u, ziele) && makes(g, p, u, c.island, true));
    if (!users.length) continue;
    // (verarbeitet schon eine andere Werkstatt die Ware – z. B. die Brauerei das Getreide –, zählt nur der Überschuss)
    const have = (VERARBEITER[gd] ?? []).some((u) => (c.n[u] ?? 0) > 0);
    // Überschuss: was die Betriebe liefern und keine Werkstatt abnimmt (c.out ist schon nach dem Verbrauch der Werkstätten),
    // und davon liegt schon etwas im Lager
    const pr = BUILDINGS[users[0]].prod!;
    const takes = (60 / pr.time) * (pr.input?.[gd] ?? 1);
    if (have && !((c.out[gd] ?? 0) >= takes * 0.8 && c.lager[gd] >= 10)) continue;
    // Nahrungsketten vor anderen (die Fleischerei zu den Schweinen, die Mühle zum Getreide für Brot)
    const u = users.find((t) => fuehrtZu(t, ['nahrung'])) ?? users[0];
    if (place(g, p, c, u)) return true;
  }
  return false;
}

/** Hat die Insel Berge (für Steinbruch und Minen)? Einmal je Insel gerechnet */
function hasBerg(g: Game, island: number): boolean {
  const m = memo(g).berg;
  const hit = m.get(island);
  if (hit !== undefined) return hit;
  const isl = g.islands[island];
  let found = false;
  if (isl) for (let y = Math.max(0, isl.y0 - 1); y <= Math.min(g.size - 1, isl.y1 + 1) && !found; y++)
    for (let x = Math.max(0, isl.x0 - 1); x <= Math.min(g.size - 1, isl.x1 + 1); x++) {
      const k = y * g.size + x;
      if (g.tiles[k] === T.Berg && g.islandOf[k] === island) { found = true; break; }
    }
  m.set(island, found);
  return found;
}

/** Geht dieser Betrieb auf der Insel? (Pflanze fruchtbar, Vorkommen im Berg, Berg vorhanden) */
function grows(g: Game, type: BuildingId, island: number): boolean {
  const d = BUILDINGS[type], isl = g.islands[island];
  if (!isl) return false;
  if (d.pflanze && !(isl.frucht[d.pflanze] ?? 0)) return false;
  if (d.deposit === 'gold' && !isl.gold) return false;
  if ((d.deposit === 'erz' || d.deposit === 'tiefErz') && (!g.hadOre(island) || !g.depositLeft(isl, d.deposit))) return false;
  if (d.needs === 'berg' && !hasBerg(g, island)) return false;
  return true;
}

/** Kann die ganze Kette dieses Betriebs auf der Insel laufen? now = nur, was schon freigeschaltet ist */
function makes(g: Game, p: Player, type: BuildingId, island: number, now: boolean, depth = 0): boolean {
  if (depth > 4 || !grows(g, type, island)) return false;
  if (now && !allowed(g, p, type)) return false;
  for (const gd of Object.keys(BUILDINGS[type].prod?.input ?? {}) as GoodId[]) if (gd !== 'holz' && !canMake(g, p, gd, island, now, depth + 1)) return false;
  return true;
}

/** Kann die Insel diese Ware herstellen (samt allen Vorprodukten)? */
export function canMake(g: Game, p: Player, good: GoodId, island: number, now: boolean, depth = 0): boolean {
  return (PRODUCERS[good] ?? []).some((t) => makes(g, p, t, island, now, depth));
}

/**
 * Eine Kette wachsen lassen: einen Betrieb mehr für diese Ware. Fehlt dafür ein Vorprodukt (die Insel liefert
 * weniger als 60 % dessen, was ein weiterer Betrieb verarbeiten würde), kommt zuerst dessen Betrieb dran –
 * so entsteht die Kette vom Rohstoff her (z. B. Getreidefarm → Mühle → Bäckerei). true = etwas gebaut.
 */
function growChain(g: Game, p: Player, c: City, good: GoodId, depth = 0, only?: BuildingId): boolean {
  // liegt die Ware schon reichlich im Lager, fehlt sie nicht (sonst entstünden Betriebe, deren Waren nur die
  // Marktkarren verstopfen)
  // (KI2c) Nahrung wird laufend gegessen: für sie zählt das Lager nicht (ein volles Lager verhinderte die Brot-Kette, bis
  // das Wild erschöpft war – danach war es zu spät)
  // (KI4) in einer Kolonie isst niemand: Liegt dort die Nahrung schon halb voll im Lager, fehlt nur der Transport – vorher
  // entstanden so auf jeder Kolonie bis zu 10 Jagdhütten, die alle mit vollem Lager stillstanden
  if (depth > 4 || ((good !== 'nahrung' || c.island !== (p.brain as Brain).island) && c.lager[good] >= Math.max(20, c.cap * 0.5))) return false;
  for (const type of only ? [only] : PRODUCERS[good] ?? []) {
    if (!makes(g, p, type, c.island, true)) continue;
    // (KI2c) höchstens drei Getreidefarmen je Mühle oder Brauerei (dazu drei für die erste) – vorher standen bis zu
    // 16 Farmen um drei Bäckereien: Neue Felder reifen erst, und so lange sah die KI zu wenig Getreide
    if (type === 'getreidefarm' && (c.n.getreidefarm ?? 0) >= 3 * ((c.n.muehle ?? 0) + (c.n.brauerei ?? 0) + 1)) continue;
    const pr = BUILDINGS[type].prod!;
    const runs = 60 / pr.time;
    let feeder: GoodId | null = null;
    for (const [gd, k] of Object.entries(pr.input ?? {}) as [GoodId, number][]) {
      // Vorrat im Lager zählt, als käme er 20 Minuten lang nach
      if ((c.out[gd] ?? 0) + c.lager[gd] / 20 < runs * k * 0.6) { feeder = gd; break; }
    }
    if (feeder) {
      if (feeder === 'holz' ? place(g, p, c, 'holzfaeller') : growChain(g, p, c, feeder, depth + 1)) return true;
      // Vorprodukt liegt reichlich im Lager (z. B. von der Kolonie): dann gleich die Werkstatt
      if (c.lager[feeder] < 10) continue;
    }
    if (place(g, p, c, type)) return true;
  }
  return false;
}

// ---------- Bedarfs-Planer ----------

/** Aus einer Gruppe (z. B. Tabakwaren oder Gewürze) die Ware, die die KI am ehesten bekommt */
function pickOption(g: Game, p: Player, c: City, group: GoodId[]): GoodId {
  const b = p.brain as Brain;
  return group.find((gd) => canMake(g, p, gd, c.island, true))
    ?? group.find((gd) => Object.values(b.kol ?? {}).some((l) => l.includes(gd)))
    ?? group.find((gd) => canMake(g, p, gd, c.island, false))
    ?? group[0];
}

/** Was die Kolonien zuletzt je Minute geliefert haben (nur noch bestehende) */
function colonySupply(g: Game, p: Player, b: Brain): Partial<Record<GoodId, number>> {
  const sum: Partial<Record<GoodId, number>> = {};
  for (const k of colonies(g, p, b)) for (const [gd, v] of Object.entries(b.kolOut?.[k.island] ?? {}) as [GoodId, number][]) sum[gd] = (sum[gd] ?? 0) + v;
  return sum;
}

/**
 * Bedarf der Heimat (jede Bau-Entscheidung, ohne zu bauen): Waren der heutigen Stufen und die Aufstiegswaren der
 * höchsten Stufe – bis zur Grenze der Schwierigkeit. Was fehlt, steht danach in b.mangel (für Aufträge beim Händler,
 * die Ketten und die Wahl einer Kolonie). Fehlt eine Ware, die die Bewohner schon verbrauchen, sperrt die KI das
 * Baumaterial für Aufstiege (Schalter am Kontor, wie ihn auch der Spieler hat) – so steigen nicht mehr Häuser auf,
 * als die Betriebe versorgen können, und es gibt keinen Absturz durch Mangel.
 */
function assess(g: Game, p: Player, c: City) {
  const b = p.brain as Brain;
  const lim = kiGrenzen(g).stufe;
  // (KI2c) mit den Bewohnern, die in freie Plätze noch einziehen – sonst lief die Stadt beim passiven Spieler über die Grenze
  const grow = aiPop(g, p.id) + c.room < popGrenze(g);
  const use = g.islandUse(p.id, c.island);
  // (KI2b) Wie sich der Nahrungsvorrat wirklich entwickelt (alle 30 s gemessen, geglättet): Die Schätzung aus den
  // Betrieben ist vorsichtig (erschöpfte Gründe zählen nur zu gut einem Drittel) – bleibt der Vorrat aber gleich oder
  // wächst, reicht die Nahrung. Vorher blieb so mancher Gegner für immer bei 63 Siedlern stehen: Die Brot-Kette gibt es
  // erst ab 75 Siedlern, und die vorsichtige Schätzung ließ keinen Aufstieg mehr zu.
  const tr = (b.essenTrend ??= { t: g.time, l: c.lager.nahrung, d: 0 });
  if (g.time - tr.t >= 30) {
    const d = (c.lager.nahrung - tr.l) / ((g.time - tr.t) / 60);
    tr.d = tr.d * 0.6 + d * 0.4; tr.t = g.time; tr.l = c.lager.nahrung;
  }
  const want = new Map<GoodId, number>();
  const add = (gd: GoodId, v: number) => want.set(gd, Math.max(want.get(gd) ?? 0, v));
  for (let t = 0; t <= Math.min(c.top, lim); t++) for (const gd of Object.keys(TIERS[t].consumes) as GoodId[]) if (gd !== 'nahrung') add(gd, use[gd] ?? 0);
  // Aufstieg vorbereiten: die Waren der nächsten Stufe (Vorrat für 2 Minuten muss im Lager liegen)
  if (c.top < lim && grow && c.topN >= 3) {
    const nx = TIERS[c.top + 1];
    for (const group of TIERS[c.top].next?.goods ?? []) {
      const gd = pickOption(g, p, c, group);
      add(gd, Math.max(use[gd] ?? 0, c.topN * nx.maxResidents * (nx.consumes[gd] ?? 0.03) * 0.4, 0.8));
    }
  }
  const kol = colonySupply(g, p, b);
  const kommt = (gd: GoodId) => (c.out[gd] ?? 0) + (kol[gd] ?? 0);
  const mangel: Partial<Record<GoodId, number>> = {};
  // Grundbedarf der heutigen Stufen (ohne ihn ziehen Bewohner aus); was der Händler bringt, zählt nur bei voller Kasse
  const core = new Set<GoodId>();
  for (let t = 0; t <= Math.min(c.top, lim); t++) for (const gd of TIERS[t].core) core.add(gd);
  const rich = p.money > reserve(p) + 3000;
  // Grundbedarf nach den nächsten Aufstiegen (je Stufe drei Häuser mehr): reicht die Erzeugung nicht, wird gesperrt
  const next = new Map<GoodId, number>();
  // (für Pioniere → Siedler, den Aufstieg vieler Häuser auf einmal; Nahrung für alle Stufen – die höheren
  // Aufstiege bremst das Spiel selbst: die Aufstiegswaren müssen 2 Minuten reichen)
  // (KI2b) Nahrung auch für die Bewohner, die in die vorhandenen Häuser noch einziehen (sonst stiegen zu viele Häuser
  // auf einmal auf, und danach kam der Hunger)
  next.set('nahrung', (use.nahrung ?? 0) + c.room * PER_HEAD);
  for (let t = 0; t < lim; t++) {
    if (!c.houses.some((h) => h.tier === t)) continue;
    const nx = TIERS[t + 1];
    // (KI2f) nur so viele Aufstiege (höchstens 3), wie Häuser dieser Stufe gerade bereitstehen (voll, zufrieden, Dienste des
    // nächsten Aufstiegs in der Nähe), und nur der Mehrverbrauch des Aufstiegs. Vorher rechnete die KI für jede Stufe immer
    // mit 3 Aufstiegen und dem vollen Verbrauch der neuen Bewohner – auch für Bürger, die ohne Kirche und Badehaus gar
    // nicht aufsteigen können (7,5 t Nahrung je Minute zusätzlich): Die Nahrung reichte so fast nie, und der Schalter
    // sperrte die Aufstiege der Siedler zu Bürgern in den meisten Entscheidungen („Badehaus erst ab 210 Bürgern“ kam nie).
    const n = Math.min(3, c.houses.filter((h) => h.tier === t && h.residents >= TIERS[t].maxResidents && h.happy >= 0.85
      && (TIERS[t].next?.services ?? []).every((sv) => g.coverage.get(h.id)?.has(sv))).length);
    if (!n) continue;
    const mehr = (gd: GoodId) => nx.maxResidents * (nx.consumes[gd] ?? 0) - TIERS[t].maxResidents * (TIERS[t].consumes[gd] ?? 0);
    for (const gd of nx.core) if (t === 0 || gd === 'nahrung') next.set(gd, (next.get(gd) ?? use[gd] ?? 0) + n * mehr(gd));
    // (KI2b) Alkohol sperrt den Aufstieg der Pioniere erst ab 120 Siedlern (je erreicht; Schule, Werft und Brot sind dann
    // frei): Danach werden nur so viele Siedler, wie Alkohol bekommen – sonst tränken sie jeden Vorrat aus, und für die
    // ersten Bürger (sie brauchen 2 Minuten Alkohol im Lager) bliebe nie etwas übrig. Vorher galt die Sperre schon ab
    // 75 Siedlern und blieb ohne Alkohol-Kette für immer an (85–90 % aller Entscheidungen) – kein Haus stieg auf.
    if (t === 0 && g.reached({ tier: 1, n: WERFT_SETTLERS }, p.id)) next.set('alkohol', (use.alkohol ?? 0) + n * mehr('alkohol'));
  }
  // (KI2b) Der Schalter am Kontor sperrt alle Aufstiege der Insel zugleich. Steht schon ein Siedlerhaus bereit, Bürger zu
  // werden (voll, zufrieden, Wirtshaus und Schule, Aufstiegswaren im Lager), sperren nur noch fehlende Nahrung – sonst
  // hielte die Sperre für die Pioniere (Stoffe, Alkohol) auch die ersten Bürger auf.
  let bereit = false;
  // (KI2d) Das gilt für die ersten 3 Bürger- und die ersten 2 Kaufmannshäuser immer – danach nur, wenn eigene Betriebe und
  // Kolonien die Stoffe und den Alkohol der Häuser auf Dauer decken. Sonst stiegen alle wartenden Häuser auf einmal auf
  // (z. B. 13 Bürgerhäuser in 5 Minuten, während Stoffe und Alkohol schon fehlten): Danach waren alle unzufrieden, die
  // Steuern fielen unter den Unterhalt, und die Stadt kam nicht mehr auf die Beine.
  const nAb = (t: number) => c.houses.filter((h) => h.tier >= t).length;
  const traegt = (['stoff', 'alkohol'] as GoodId[]).every((gd) => kommt(gd) >= (use[gd] ?? 0));
  const offen = [true, nAb(2) < 3 || traegt, nAb(3) < 2 || traegt];
  // (KI2d) ebenso ein Bürgerhaus, das Kaufmann werden kann (vorher hielt die Sperre auch die ersten Kaufleute auf)
  if (lim >= 2) for (const h of c.houses) {
    if (h.tier < 1 || h.tier > 2 || h.tier >= lim || !offen[h.tier] || h.residents < TIERS[h.tier].maxResidents || h.happy < 0.85) continue;
    const cov = g.coverage.get(h.id);
    if ((TIERS[h.tier].next?.services ?? []).some((sv) => !cov?.has(sv))) continue;
    if (g.upgradeGoods(h).every((r) => r.ok)) { bereit = true; break; }
  }
  let short = false, knapp = false, grund: string | undefined;
  for (const [gd, soon] of next) {
    if (bereit && gd !== 'nahrung') { if (grow) add(gd, soon); continue; }
    // Nahrung: die Schätzung, höchstens aber etwas mehr, als gerade wirklich entsteht
    // (KI2d) steht ein Haus bereit, Bürger (Kaufmann) zu werden, zählt bei der Nahrung nur, was die Betriebe liefern – nicht,
    // wie der Vorrat wächst: Der wuchs oft nur durch Käufe beim Händler, und dann stiegen 15 Siedlerhäuser in 15 Minuten
    // auf (jedes isst danach doppelt so viel), bis die Nahrung ausging und ein Drittel der Häuser hungerte
    // (erst ab 3 Bürgerhäusern – die ersten Bürger sollen nicht warten, bis die Betriebe für alle reichen)
    const nurBetriebe = bereit && c.houses.filter((h) => h.tier >= 2).length >= 3;
    const have = gd === 'nahrung' ? Math.max(Math.min(c.food * PER_HEAD, c.foodNow * 1.25 + 2) + (kol.nahrung ?? 0), nurBetriebe ? 0 : (use.nahrung ?? 0) + tr.d) : kommt(gd) + (rich ? 3 : 0);
    // knapp erst, wenn auch der Vorrat keine 4 Minuten mehr reicht – bei Nahrung (KI2b) zählt der Vorrat nur, wenn er die
    // Lücke 8 Minuten lang füllt (vorher reichte ein halb volles Lager: die Häuser stiegen auf, dann kam der Hunger); ist
    // das Lager fast voll, fehlt keine Nahrung (die Betriebe ruhen dann nur, weil nichts mehr hineinpasst)
    // (KI2c) auch bei den anderen Waren muss der Vorrat die Lücke eine Weile füllen (15 Minuten): Vorher genügte ein halb
    // volles Lager – dann stiegen bei 112 t Stoffen im Lager so viele Pioniere auf, dass die Stoffe nach 5 Minuten
    // aufgebraucht waren, und die Stadt brach ein (von 509 auf 299 Einwohner)
    // (KI2c) Nahrung: 12 statt 8 Minuten und erst ab 95 % statt 80 % Lager – jeder Aufstieg zu Bürgern verdoppelt die Esser
    // im Haus (7 → 15), und mit dem kürzeren Puffer hungerten danach bis zu 40 % der Häuser
    const buffer = gd === 'nahrung' ? Math.min(c.cap * 0.95, Math.max(12, (soon - have) * 12)) : Math.max(Math.min(4 * soon, c.cap * 0.5), (soon - have) * 15);
    if (have < soon && c.lager[gd] < buffer) { short = true; grund ??= `bald ${gd}`; }
    // (KI2e) Nahrung: sinkt der Vorrat wirklich (gemessen) und ist das Lager nicht mehr halb voll, steigt keines mehr auf – die
    // Schätzung zählt auch Betriebe, deren Waren die Karren nicht abholen (vorher stiegen so 13 Häuser in 5 Minuten zu Bürgern
    // auf, und danach hungerte die halbe Stadt)
    if (gd === 'nahrung' && tr.d < -1 && c.lager.nahrung < Math.min(c.cap * 0.5, -tr.d * 10)) { short = true; grund ??= 'Nahrung sinkt'; }
    // die Betriebe dafür schon jetzt planen (sonst bliebe die Sperre für immer)
    if (gd !== 'nahrung' && grow) add(gd, soon);
  }
  for (const [gd, need] of want) {
    if (need <= 0.05) continue;
    const have = kommt(gd);
    // Grundbedarf zu knapp, dazu kaum Vorrat: keine weiteren Aufstiege
    const u = use[gd] ?? 0;
    // (KI2c) knapp auch, wenn der Vorrat die Lücke keine 10 Minuten mehr füllt (vorher erst unter 2 Minuten Verbrauch)
    if (core.has(gd) && u > 0.3 && have + (rich ? Math.min(u, 8) : 0) < u * 1.05 && c.lager[gd] < Math.max(2 * u, (u - have) * 10)) { knapp = true; if (!bereit) { short = true; grund ??= `knapp ${gd}`; } }
    const lack = need * 1.1 + 0.2 - have;
    // (KI2c) ein volles Lager deckt den Mangel nur, wenn es ihn 20 Minuten lang füllt – sonst fehlte die Ware erst, wenn das
    // Lager leer war, und die neuen Betriebe kamen zu spät
    if (lack <= 0 || c.lager[gd] >= Math.max(c.cap * 0.8, lack * 20)) continue;
    mangel[gd] = lack;
  }
  // (KI2c) Für weitere Nahrungsbetriebe ist auf der Heimatinsel kein Platz mehr (placeFood) und die Betriebe liefern zu
  // wenig: Nahrung zählt dann als Mangelware – die KI holt sie von einer Kolonie (Fischer, Jäger, Brot) mit der Handelsroute
  const essen = (use.nahrung ?? 0) + c.room * PER_HEAD - (c.out.nahrung ?? 0) - (kol.nahrung ?? 0);
  // (KI4) nicht, wenn das Lager fast voll ist und nicht sinkt (die Schätzung ist vorsichtig, das Lager nicht)
  if (g.time - (b.platz?.nahrung ?? -1e9) < 600 && essen > 0.5 && (c.lager.nahrung < c.cap * 0.8 || tr.d < -0.5)) mangel.nahrung = essen;
  b.mangel = mangel;
  b.knapp = knapp;
  // (KI2b) hungern schon Häuser, steigt keines mehr auf (Aufsteiger essen mehr) – erst muss die Nahrung reichen
  if (c.hungry >= Math.max(2, c.houses.length * 0.03)) { short = true; grund ??= 'Hunger'; }
  // Tempo: an der Einwohnergrenze steigen keine Häuser mehr auf (sonst wüchse die Stadt über die Grenze)
  if (!grow) { short = true; grund ??= 'Grenze'; }
  // (L4) auch nicht, wenn so viele Pionierhäuser zugleich bereitstehen, dass die Stadt danach weit über der Grenze läge. Seit
  // die Farmen genug Land finden, reichten die Waren für alle auf einmal: 35 Häuser wurden in einer Minute Siedler, und neben
  // einem Spieler ohne Einwohner standen 276 statt 150. (Der Spielraum lässt gewöhnliche Aufstiege durch.)
  if (!short) {
    const plus = TIERS[1].maxResidents - TIERS[0].maxResidents, frei = (popGrenze(g) * GRENZE_SPIEL - aiPop(g, p.id) - c.room) / plus;
    const voll = c.houses.filter((h) => h.tier === 0 && h.residents >= TIERS[0].maxResidents && h.happy >= 0.85);
    // so viele Ausbauten zahlt das Lager auf einmal; sind es wenige, geht der Aufstieg schubweise weiter
    const ko = TIERS[1].upgradeCost, schub = Math.min(c.lager.holz / (ko.holz || 1e-9), c.lager.werkzeug / (ko.werkzeug || 1e-9));
    if (voll.length > frei && schub > frei && voll.filter((h) => (TIERS[0].next?.services ?? []).every((sv) => g.coverage.get(h.id)?.has(sv)) && g.upgradeGoods(h).every((r) => r.ok)).length > frei) {
      short = true; grund ??= 'Grenze';
    }
  }
  g.setMatLock(c.kontor, short);
  b.sperrGrund = short ? grund : undefined;
}

/** Wächst diese Ware auf der Insel gut? Alkohol nur aus Getreide (Brauerei) zählt nicht – das braucht viel Land;
 *  dann sucht die KI lieber eine Insel mit Wein oder Zuckerrohr. */
function makesWell(g: Game, p: Player, gd: GoodId, island: number, now: boolean): boolean {
  if (gd === 'alkohol') return makes(g, p, 'weingut', island, now) || makes(g, p, 'rumbrennerei', island, now);
  return canMake(g, p, gd, island, now);
}

/**
 * Bedarfs-Planer je Stufe aus TIERS: Dienste (Kapelle, Wirtshaus, Schule, Kirche, Badehaus, Hochschule, Theater)
 * und Waren (siehe assess). Was fehlt und auf der Insel geht, bekommt einen Betrieb mehr in seiner Kette; findet
 * sich dafür kein Platz, merkt sich die KI die Ware für eine Kolonie (b.platz). true = etwas gebaut.
 */
function planNeeds(g: Game, p: Player, c: City): boolean {
  const b = p.brain as Brain;
  const lim = kiGrenzen(g).stufe;
  const grow = aiPop(g, p.id) < popGrenze(g);
  if (services(g, p, c, lim, grow)) return true;
  if (safety(g, p, c)) return true;
  // was eine Kolonie schon liefert, baut die Heimat nicht auch noch (spart Land, z. B. Brauerei statt Wein)
  const kol = colonySupply(g, p, b);
  // (KI2c) der Mangel ist schon ohne das, was die Kolonien liefern (vorher genügten 0,5 t je Minute von dort)
  const todo = (Object.keys(b.mangel ?? {}) as GoodId[]).filter((gd) => canMake(g, p, gd, c.island, true) && (gd !== 'nahrung' || !kol.nahrung));
  for (const gd of todo) {
    if (growChain(g, p, c, gd)) return true;
    (b.platz ??= {})[gd] = g.time;
  }
  // kein Platz für die nötigen Betriebe: das Gebiet mit einem Marktplatz erweitern
  if (todo.length && (c.n.markt ?? 0) < marktGrenze(g, c.island) && place(g, p, c, 'markt', true)) return true;
  return false;
}

/** Öffentliche Gebäude: der Dienst, der den meisten Häusern fehlt (mindestens 3), wird gebaut – auch die des
 *  nächsten Aufstiegs, solange die Stadt noch wachsen darf */
function services(g: Game, p: Player, c: City, lim: number, grow: boolean): boolean {
  const need = new Map<BuildingId, number>();
  // die Dienste des nächsten Aufstiegs erst, wenn dessen Waren schon kommen (sonst kosten sie nur Unterhalt)
  const kol = colonySupply(g, p, p.brain as Brain);
  const has = (gd: GoodId) => (c.out[gd] ?? 0) + (kol[gd] ?? 0) >= 0.5 || c.lager[gd] >= 10;
  // (Siedler → Bürger: auch, wenn schon viele Siedler-Häuser voll und zufrieden warten – die Aufstiegsware kauft
  // dann restock beim Händler, sonst kämen Wirtshaus und Schule nie)
  const waiting = c.houses.filter((h) => h.tier === 1 && h.residents >= TIERS[1].maxResidents && h.happy >= 0.85).length;
  // (KI2c) ebenso Bürger → Kaufleute: warten 6 volle, zufriedene Bürgerhäuser, kommen Kirche und Badehaus auch ohne eigenen
  // Kakao (den kleinen Vorrat für die ersten Kaufleute kauft restock) – vorher wartete die KI auf Kakao, den sie erst ab
  // 200 Bürgern anbauen darf, und die Kirche kam nie
  const waitingB = c.houses.filter((h) => h.tier === 2 && h.residents >= TIERS[2].maxResidents && h.happy >= 0.85).length;
  const goodsReady = TIERS.map((t, i) => (t.next?.goods ?? []).some((group) => group.some(has)) || (i === 1 && waiting >= 8) || (i === 2 && waitingB >= 6));
  for (const h of c.houses) {
    const cov = g.coverage.get(h.id);
    // (KI2b) Dienste des nächsten Aufstiegs nur für Häuser, die voll und zufrieden sind (die anderen steigen ohnehin
    // nicht auf – vorher standen z. B. 7 Schulen für 18 Siedlerhäuser)
    const bereit = h.residents >= TIERS[h.tier].maxResidents && h.happy >= 0.85;
    const list = h.tier < lim && grow && goodsReady[h.tier] && bereit ? [...TIERS[h.tier].services, ...(TIERS[h.tier].next?.services ?? [])] : TIERS[h.tier].services;
    for (const s of list) if (s !== 'markt' && !cov?.has(s)) need.set(s, (need.get(s) ?? 0) + 1);
  }
  // ein Dienst erst ab 6 Häusern, die ihn brauchen (ein Platz deckt dann mindestens 6 ab)
  const order = [...need].filter(([, n]) => n >= 6).sort((a, b) => b[1] - a[1]);
  // Dienste sind für den Aufstieg unverzichtbar (ohne Wirtshaus und Schule keine Bürger): sie gelten als nötig –
  // dafür muss nicht die halbe Reserve in der Kasse liegen, ein Polster von 1 000 Talern genügt
  for (const [s] of order) {
    // (KI2c) Kapelle, Wirtshaus, Schule, Kirche und Badehaus schon mit 500 Talern Polster (sonst 1 000)
    const polster = s === 'kapelle' || s === 'wirtshaus' || s === 'schule' || s === 'kirche' || s === 'badehaus' ? 500 : 1000;
    if (!allowed(g, p, s) || p.money < (BUILDINGS[s].cost.taler ?? 0) + polster) continue;
    const mode = c.mode;
    c.mode = 'noetig';
    const ok = place(g, p, c, s);
    c.mode = mode;
    if (ok) return true;
  }
  return false;
}

/**
 * (KI2b) Wirtshaus und Schule für die ersten Bürger: Warten mindestens 5 (KI2c, vorher 8; KI2d: 3) volle, zufriedene
 * Siedlerhäuser darauf und kommt schon Alkohol, gehören sie zum Nötigen (KI2d: 150 Taler Polster). Ohne sie steigt kein
 * Siedler auf – vorher fehlten sie oft noch nach 90 Minuten, weil die KI für den Modus „wachsen“ selten genug Geld hatte.
 * (KI2d) Ebenso Kirche und Badehaus für die ersten Kaufleute (ab 4 wartenden Bürgerhäusern).
 */
function buergerDienste(g: Game, p: Player, c: City): boolean {
  if (c.top < 1 || kiGrenzen(g).stufe < 2 || aiPop(g, p.id) >= popGrenze(g)) return false;
  const kol = colonySupply(g, p, p.brain as Brain);
  // (KI2d) Kirche und Badehaus für die ersten Kaufleute (gleiche Regel eine Stufe höher): ohne sie wird kein Bürger
  // Kaufmann – vorher kamen sie nur im Modus „wachsen“, den die KI mit 1 600 Talern für die Kirche nie erreichte
  if (c.top >= 2 && kiGrenzen(g).stufe >= 3 && aufstiegsDienst(g, p, c, 2)) return true;
  if ((c.out.alkohol ?? 0) + (kol.alkohol ?? 0) < 0.5 && c.lager.alkohol < 10) return false;
  return aufstiegsDienst(g, p, c, 1);
}

/** (KI2d) Häuser der Stufe t, die bereit zum Aufstieg sind (voll, zufrieden), denen aber der Dienst s fehlt – und davon
 *  die, die alle anderen Dienste des Aufstiegs schon haben (dort fehlt nur noch dieser) */
function wartenAuf(g: Game, c: City, t: number, s: BuildingId): { all: Building[]; half: Building[] } {
  const list = TIERS[t].next?.services ?? [];
  const all: Building[] = [], half: Building[] = [];
  for (const h of c.houses) {
    if (h.tier !== t || h.residents < TIERS[t].maxResidents || h.happy < 0.85 || g.coverage.get(h.id)?.has(s)) continue;
    all.push(h);
    if (list.every((o) => o === s || g.coverage.get(h.id)?.has(o))) half.push(h);
  }
  return { all, half };
}

/** (KI2d) Wie viele dieser Häuser deckt der Dienst an diesem Platz wirklich ab (Kreis um die Mitte, wie im Spiel)? */
function deckt(g: Game, type: BuildingId, x: number, y: number, houses: Building[]): number {
  const d = BUILDINGS[type], r = d.radius ?? 0, cx = x + d.size / 2, cy = y + d.size / 2;
  let n = 0;
  for (const h of houses) { const [hx, hy] = g.center(h); if ((hx - cx) ** 2 + (hy - cy) ** 2 <= r * r) n++; }
  return n;
}

/** (KI2d) Ein Dienst für den nächsten Aufstieg der Stufe t (Wirtshaus und Schule für Bürger, Kirche und Badehaus für
 *  Kaufleute): wo er möglichst viele wartende Häuser abdeckt – zuerst die, denen nur noch er fehlt. Der Platz muss sie
 *  wirklich abdecken (vorher entstanden an einem Rand der Stadt bis zu 32 Wirtshäuser, weil die grobe Suche ein Haus
 *  zählte, das knapp außerhalb lag). Danach eine Minute Pause für diese Art. */
function aufstiegsDienst(g: Game, p: Player, c: City, t: number): boolean {
  const b = p.brain as Brain;
  const min = t === 1 ? 3 : 4;
  for (const s of TIERS[t].next?.services ?? []) {
    // (KI2d) schon mit 150 Talern Polster (vorher 500): Die Kasse der Gegner liegt meist bei 300 bis 900 Talern, und
    // jede andere Ausgabe kam vorher dran – nach 90 Minuten warteten 30 bis 50 Siedlerhäuser nur auf die Schule
    if (!allowed(g, p, s) || g.time < (b.wait?.[s] ?? 0)) continue;
    // (KI2c) schon ab 5 wartenden Häusern (vorher 8); (KI2d) ab 3 (Bürger) bzw. 4 (Kaufleute)
    if (wartenAuf(g, c, t, s).all.length < min) continue;
    // (KI2e) noch zu wenig Geld für den Dienst: gibt es weder einen freien Platz noch einen durch Abriss, schon jetzt das
    // Gebiet erweitern (sonst spart die KI für einen Bau, der nirgends hinpasst)
    if (p.money < (BUILDINGS[s].cost.taler ?? 0) + 150) {
      const pl = dienstPlatz(g, p, c, t, s);
      if (!pl.frei && !pl.abriss && platzSchaffen(g, p, c, t, s)) return true;
      continue;
    }
    const mode = c.mode;
    c.mode = 'noetig';
    let ok = false;
    // (KI4) nur suchen, wenn Geld und Material da sind (place prüfte das erst nach der teuren Suche)
    if (ready(g, p, c, s)) for (const sites of dienstSites(g, p, c, t, s)) if (sites.length && (ok = place(g, p, c, s, false, sites))) break;
    // (KI2e) kein Platz: einen schaffen, wie es ein Spieler täte (siehe platzSchaffen)
    if (!ok) ok = platzSchaffen(g, p, c, t, s);
    c.mode = mode;
    if (ok) { (b.wait ??= {})[s] = g.time + 60; memo(g).platz.delete(`${p.id}:${s}`); return true; }
  }
  return false;
}

/** (KI2e) Plätze für den Dienst s des Aufstiegs der Stufe t, je Zielgruppe (zuerst die Häuser, denen nur noch er fehlt):
 *  der Platz muss mindestens 2 bzw. 3–4 der wartenden Häuser wirklich abdecken */
function dienstSites(g: Game, p: Player, c: City, t: number, s: BuildingId): Cand[][] {
  const N = g.size, min = t === 1 ? 3 : 4;
  const { all, half } = wartenAuf(g, c, t, s);
  const out: Cand[][] = [];
  for (const target of half.length ? [half, all] : [all]) {
    const key = new Set(target.map((h) => h.y * N + h.x));
    const need = Math.min(target === all ? min : 2, target.length);
    out.push(serviceSites(g, p, c, s, key).filter((st) => deckt(g, s, st.x, st.y, target) >= need));
  }
  return out;
}

/** (KI2e) Passt der Dienst für die Kaufleute irgendwo hin (frei oder nach einem Abriss)? */
function platzDa(g: Game, p: Player, c: City, s: BuildingId): boolean {
  const pl = dienstPlatz(g, p, c, 2, s);
  return pl.frei || !!pl.abriss;
}

/** (KI2e) Ergebnis der Platzsuche für einen Aufstiegsdienst (zwischengespeichert, siehe dienstPlatz) */
interface Platz {
  /** Spielzeit der Suche */
  t: number;
  /** es gibt einen freien Platz */
  frei: boolean;
  /** sonst: Gebäude, nach dessen Abriss der Dienst an x/y passt */
  abriss?: { id: number; x: number; y: number };
}
/** So lange (Sekunden) gilt eine Platzsuche */
const PLATZ_GILT = 120;

/** (KI2e) Gibt es für den Dienst s (Aufstieg der Stufe t) einen Platz – frei oder nach einem Abriss? Die Suche ist teuer
 *  (ganzes Gebiet), darum gilt ihr Ergebnis 2 Minuten. */
function dienstPlatz(g: Game, p: Player, c: City, t: number, s: BuildingId): Platz {
  const m = memo(g).platz, key = `${p.id}:${s}`;
  const hit = m.get(key);
  if (hit && g.time - hit.t < PLATZ_GILT) return hit;
  const r: Platz = { t: g.time, frei: dienstSites(g, p, c, t, s).some((l) => l.length > 0) };
  if (!r.frei) r.abriss = abrissFuer(g, p, c, t, s);
  m.set(key, r);
  return r;
}

/**
 * (KI2e) Platz durch Abriss: Kapellen (die Kirche ersetzt sie – ihr Umkreis ist viel größer) oder einzelne Pionierhäuser,
 * an deren Stelle der Dienst passt und genug wartende Häuser abdeckt. Geprüft wird jedes Feld der Grundfläche wie beim
 * Bauen (eigenes Land, kein Wasser, Berg oder Weg, festes Land, frei bis auf das abzureißende Gebäude).
 */
function abrissFuer(g: Game, p: Player, c: City, t: number, s: BuildingId): Platz['abriss'] {
  const { all } = wartenAuf(g, c, t, s);
  const need = Math.min(t === 1 ? 3 : 4, all.length);
  if (!need) return undefined;
  const S = BUILDINGS[s].size, N = g.size;
  const wait = new Set(all.map((h) => h.id));
  // Kapellen zuerst (nur für die Kirche), dann Pionierhäuser mit wenigen Bewohnern
  const cands = c.mine.filter((o) => (o.type === 'kapelle' && s === 'kirche') || (o.type === 'haus' && o.tier === 0 && !wait.has(o.id)))
    .sort((a, b) => (a.type === 'kapelle' ? -1 : a.residents) - (b.type === 'kapelle' ? -1 : b.residents)).slice(0, 60);
  let best: Platz['abriss'], bv = -1;
  for (const o of cands) {
    const so = BUILDINGS[o.type].size;
    for (let y = o.y - S + 1; y <= o.y + so - 1; y++) for (let x = o.x - S + 1; x <= o.x + so - 1; x++) {
      if (x < 0 || y < 0 || x + S > N || y + S > N) continue;
      let ok = true;
      for (let j = 0; j < S && ok; j++) for (let i = 0; i < S; i++) {
        const k = (y + j) * N + x + i, tt = g.tiles[k];
        if (tt === T.Wasser || tt === T.Berg || g.roads[k] || g.own[k] !== p.id || (g.occ[k] && g.occ[k] !== o.id)) { ok = false; break; }
      }
      if (!ok || !trockeneFlaeche(g, x, y, S)) continue;
      const v = deckt(g, s, x, y, all) * 10 - (o.type === 'haus' ? o.residents : 0);
      if (deckt(g, s, x, y, all) >= need && v > bv) { bv = v; best = { id: o.id, x, y }; }
    }
    if (best && o.type === 'kapelle') break;
  }
  return best;
}

/**
 * (KI2e) Kein Platz für den Aufstiegsdienst: einen schaffen, wie es ein Spieler täte – eine Kapelle (die Kirche ersetzt sie)
 * oder ein Pionierhaus abreißen und gleich den Dienst dorthin setzen (nur, wenn Geld und Material dafür schon da sind, sonst
 * baute die KI dort wieder ein Haus), oder das Gebiet mit einem Marktplatz erweitern (höchstens alle 10 Minuten).
 * Vorher wartete ein Gegner 35 Minuten mit 5 500 Talern auf eine Kirche, für die es keinen einzigen Bauplatz gab.
 */
function platzSchaffen(g: Game, p: Player, c: City, t: number, s: BuildingId): boolean {
  const b = p.brain as Brain;
  const pl = dienstPlatz(g, p, c, t, s);
  if (pl.frei) return false;
  if (pl.abriss) {
    const o = g.buildings.find((x) => x.id === pl.abriss!.id && x.owner === p.id);
    if (!o || !ready(g, p, c, s)) return false;
    const { x, y } = pl.abriss;
    // (KI3) Abriss und Neubau: das Spiel rechnet danach nur einmal neu
    return g.einmalNeu(() => {
      g.removeBuilding(o);
      dirty(c);
      c.mine = c.mine.filter((q) => q !== o);
      c.houses = c.houses.filter((q) => q !== o);
      if (c.n[o.type]) c.n[o.type]!--;
      memo(g).platz.delete(`${p.id}:${s}`);
      return place(g, p, c, s, false, [{ x, y, s: 0, eff: 1 }]);
    });
  }
  if (g.time < (b.wait?.platz ?? 0) || (c.n.markt ?? 0) >= marktGrenze(g, c.island) + 1 || p.money < 600) return false;
  (b.wait ??= {}).platz = g.time + 600;
  memo(g).platz.delete(`${p.id}:${s}`);
  const mode = c.mode;
  c.mode = 'noetig';
  const ok = place(g, p, c, 'markt', true);
  c.mode = mode;
  return ok;
}

/** Feuerwehr und Arzt, sobald es sie gibt (ihr Spielteil gibt sie frei) und genug Häuser ohne Schutz sind */
function safety(g: Game, p: Player, c: City): boolean {
  if (c.houses.length < 10) return false;
  // (KI2b) wütet die Pest, kommt der Arzt schon mit kleinem Polster in der Kasse
  const pest = c.houses.some((h) => sick(g, h));
  for (const type of ['feuerwehr', 'arzt'] as BuildingId[]) {
    if (!allowed(g, p, type) || p.money < (BUILDINGS[type].cost.taler ?? 0) + (type === 'arzt' && pest ? 600 : reserve(p))) continue;
    const r = BUILDINGS[type].radius ?? 15;
    const at = c.mine.filter((o) => o.type === type).map((o) => g.center(o));
    const N = g.size, lacking = new Set<number>();
    for (const h of c.houses) {
      const [hx, hy] = g.center(h);
      if (!at.some(([x, y]) => (x - hx) ** 2 + (y - hy) ** 2 <= r * r)) lacking.add(h.y * N + h.x);
    }
    if (lacking.size < Math.max(5, c.houses.length * 0.3)) continue;
    if (place(g, p, c, type, false, serviceSites(g, p, c, type, lacking))) return true;
  }
  return false;
}

/** Kontor ausbauen, sobald erlaubt und bezahlbar (mehr Lager, mehr Aufträge beim Händler) */
function upgradeKontor(g: Game, p: Player, c: City): boolean {
  const next = KONTOR_LEVELS[(c.kontor.level ?? 0) + 1];
  if (!next || (next.unlock && !g.reached(next.unlock, p.id))) return false;
  if (p.money < (next.cost.taler ?? 0) + reserve(p)) return false;
  const buy = shopping(g, p, c, next.cost, reserve(p));
  if (!buy) return false;
  for (const [gd, k] of buy) if (sofort(g, p.id, c.island, gd, k) < k) return false;
  return g.kontorUpgrade(c.kontor).ok;
}

/**
 * (KI4) Kein Platz für die Werft oder für einen Marktplatz, der neues Land erschließt: Wie ein Spieler reißt die KI dafür ein oder
 * zwei Pionierhäuser ab – mit gut gefüllter Kasse, höchstens alle 4 Minuten. Vorher war ihr Gebiet manchmal lückenlos mit Häusern
 * zugebaut: kein Marktplatz am Rand, keine Werft, also kein Schiff für eine weitere Insel – und 50 000 Taler lagen ungenutzt.
 */
function platzFreimachen(g: Game, p: Player, c: City, type: 'werft' | 'markt'): boolean {
  const b = p.brain as Brain;
  // (nicht vom Geld für ein Sparziel, etwa die Kirche)
  if (p.money < FREIMACHEN_AB + (type === 'markt' ? b.sparziel ?? 0 : 0) || g.time < (b.wait?.[`frei_${type}`] ?? 0)) return false;
  (b.wait ??= {})[`frei_${type}`] = g.time + 240;
  const N = g.size, S = BUILDINGS[type].size, R = 14, net = netOf(g, p, c);
  const pioniere = new Map(c.houses.filter((h) => h.tier === 0).map((h) => [h.id, h]));
  const [x0, y0, x1, y1] = c.box;
  const neu = type === 'markt' ? areaSum(N, Math.max(0, x0 - R - 2), Math.max(0, y0 - R - 2), Math.min(N - 1, x1 + R + 2), Math.min(N - 1, y1 + R + 2), (_x, _y, k) =>
    g.islandOf[k] === c.island && g.own[k] < 0 && !g.occ[k] && g.tiles[k] !== T.Wasser && g.tiles[k] !== T.Berg ? 1 : 0) : null;
  let best: { x: number; y: number; weg: number[] } | undefined, bv = -1e9;
  for (let y = y0; y <= y1 - S + 1; y++) for (let x = x0; x <= x1 - S + 1; x++) {
    const weg: number[] = [];
    let ok = true;
    for (let j = 0; j < S && ok; j++) for (let i = 0; i < S; i++) {
      const k = (y + j) * N + x + i, t = g.tiles[k], o = g.occ[k];
      if (g.own[k] !== p.id || t === T.Wasser || t === T.Berg || g.roads[k] || (o && !pioniere.has(o))) { ok = false; break; }
      if (o && !weg.includes(o)) weg.push(o);
    }
    if (!ok || !weg.length || weg.length > 2) continue;
    let v = -weg.length * 10;
    if (neu) {
      const land = neu(x + 1 - R, y + 1 - R, x + 1 + R, y + 1 + R);
      if (land < 100) continue;
      v += land;
    } else {
      let wasser = 0;
      for (let i = 0; i < S; i++) for (const [wx, wy] of [[x + i, y - 1], [x + i, y + S], [x - 1, y + i], [x + S, y + i]]) if (g.tile(wx, wy) === T.Wasser) wasser++;
      if (wasser < 2) continue;
      v -= Math.hypot(x + 1.5 - c.kx, y + 1.5 - c.ky) * 0.2;
    }
    const link = ringCost(net, type, x, y);
    if (link > LINK_NEU) continue;
    v -= link * 0.5;
    if (v > bv && trockeneFlaeche(g, x, y, S)) { bv = v; best = { x, y, weg }; }
  }
  if (!best) return false;
  const { x, y, weg } = best;
  return g.einmalNeu(() => {
    for (const id of weg) {
      const o = pioniere.get(id)!;
      g.removeBuilding(o);
      c.mine = c.mine.filter((q) => q !== o);
      c.houses = c.houses.filter((q) => q !== o);
      if (c.n.haus) c.n.haus!--;
    }
    dirty(c);
    return place(g, p, c, type, false, [{ x, y, s: 0, eff: 1 }]);
  });
}

/** Kleine Werft ab 120 Siedlern (je erreicht) und ein zweites Handelsschiff (für Handelsroute und Erweiterung) */
function shipyard(g: Game, p: Player, c: City): boolean {
  if (!g.reached({ tier: 1, n: WERFT_SETTLERS }, p.id)) return false;
  const w = g.buildings.find((o) => o.owner === p.id && (o.type === 'werft' || o.type === 'grosswerft'));
  // Werft (1 100 Taler): mit etwas Polster in der Kasse – die Eroberin früher (sie baut dort Kriegsschiffe)
  // (KI2b) im Krieg und nach einer Vorwarnung schon ab 1 100 Talern (Kriegsschiffe, Truppen übers Meer)
  const gefahr = atWar(g, p.id, HUMAN) || p.warnAt !== undefined;
  if (!w) return p.money > (gefahr ? 1100 : persoenlichkeit(p).ruestetFrueh ? 1200 : 1300) && place(g, p, c, 'werft');
  const traders = g.ships.filter((s) => s.owner === p.id && !handelsfahrt(g, s) && (s.type ?? 'handel_klein').startsWith('handel')).length;
  // (KI4) ein drittes ab zwei Kolonien (ensureRoute), aber nur mit gut gefüllter Kasse
  const flotte = colonies(g, p, p.brain as Brain).length >= 2 ? 3 : 2;
  if (w.job || traders >= flotte || p.money < (traders >= 2 ? 1500 : 700) || w.island !== c.island) return false;
  // (KI2c) die Eroberin baut dort ab Minute 45 zuerst ihr Kriegsschiff (combat.ts), dann das zweite Handelsschiff
  if (persoenlichkeit(p).ruestetFrueh && g.time >= SOELDNER_FRIEDEN && !g.ships.some((s) => s.owner === p.id && (s.type ?? '').startsWith('krieg'))) return false;
  const sd = SHIPS.handel_klein;
  for (const [gd, n] of [['holz', sd.cost.holz], ['stoff', sd.cost.stoff]] as [GoodId, number][]) {
    const lack = Math.ceil(n - c.lager[gd]);
    if (lack > 0 && sofort(g, p.id, c.island, gd, lack) < lack) return false;
  }
  return g.orderShip(w, 'handel_klein').ok;
}

/** (KI2c) Gehören Werft und zweites Schiff gerade zum Nötigen? Nach der zweiten Insel, bei Gefahr (Krieg, Vorwarnung)
 *  und für die Eroberin ab Minute 45 (sie hält dort ihr Kriegsschiff) */
function schiffNoetig(g: Game, p: Player): boolean {
  const b = p.brain as Brain;
  return atWar(g, p.id, HUMAN) || p.warnAt !== undefined || colonies(g, p, b).length > 0
    || (persoenlichkeit(p).ruestetFrueh && g.time >= SOELDNER_FRIEDEN);
}

/**
 * (KI2c) Spart die KI gerade für die Werft oder das zweite Handelsschiff? Sobald beides nötig ist (schiffNoetig) und sie
 * es bauen darf, aber das Geld fehlt: dann ruht das Wachsen, und es gibt keine Waren auf Vorrat beim Händler. Vorher
 * kam die Werft (1 100 Taler) kaum je zustande – jedes Geld ging sofort in kleinere Käufe (Schiffe Ø 1,2).
 */
function werftSparen(g: Game, p: Player, c: City): boolean {
  const b = p.brain as Brain;
  if (b.sparen || c.hungry >= 2 || !g.reached({ tier: 1, n: WERFT_SETTLERS }, p.id) || !schiffNoetig(g, p)) return false;
  const w = g.buildings.find((o) => o.owner === p.id && (o.type === 'werft' || o.type === 'grosswerft'));
  if (!w) return p.money < 1500;
  const traders = g.ships.filter((s) => s.owner === p.id && !handelsfahrt(g, s) && (s.type ?? 'handel_klein').startsWith('handel')).length;
  return traders < 2 && !w.job && p.money < 1100;
}

/**
 * (KI2c) Sparziel: So viel Geld soll in der Kasse bleiben, bis ein großer Kauf möglich ist – eine weitere Insel, die
 * Werft und das zweite Schiff, im Krieg Söldner und Kanonen, bei der Eroberin ihr Kriegsschiff. Bis dahin baut die KI
 * nur, was die Bewohner zum Leben brauchen (Wohnhäuser, Nahrung, Holz, Stoffe, Marktplätze) und was das Ziel selbst
 * ist (Werft, im Krieg Burg und Türme). Vorher ging jedes Geld sofort in kleinere Käufe, und die großen kamen nie
 * zustande: Werften selten, Kriegsschiffe ohne Kanonen. Hungern Häuser, gibt es kein Sparziel.
 */
function sparziel(g: Game, p: Player, c: City): number {
  const b = p.brain as Brain;
  b.sparZweck = undefined;
  if (c.hungry >= 2) return 0;
  // (KI2d) Vorrang für Kirche oder Badehaus: nur dieses Ziel (siehe vorrang)
  if (b.vorrang) { b.sparVor = false; b.sparZweck = 'kirche'; return kosten(c, BUILDINGS[b.vorrang.s].cost) + 200; }
  let z = 0;
  const ziel = (v: number, zweck: NonNullable<Brain['sparZweck']>) => { if (v > z) { z = v; b.sparZweck = zweck; } };
  if (b.sparen) ziel(b.sparBis ?? EXPAND_MONEY, 'insel');
  if (b.werftSparen) ziel(1500, 'werft');
  // im Krieg: erst Söldner (je etwa 760 Taler), dann Werft und Kriegsschiff (1 500); die Eroberin im Frieden 1 000 für ihr
  // Schiff (KI2d, vorher 1 600 – so viel kam nach dem Verlust des Schiffs selten zusammen)
  if (kriegskasse(g, p)) ziel(atWar(g, p.id, HUMAN) || p.warnAt !== undefined ? (flotteFehlt(g, p, true) ? 1500 : 1000) : 1000, 'militaer');
  // (KI2d) Kirche (1 600 Taler) und Badehaus (1 200) für die ersten Kaufleute: Warten 4 Bürgerhäuser darauf, spart die KI
  // dafür – ohne Sparziel kam so viel Geld nie zusammen, und kein Gegner erreichte die Kaufleute
  // Schon vorher (ab 80 % der nötigen Bürger und 8 Bürgerhäusern) spart sie vor, aber nicht streng – so steht das Geld
  // bereit, wenn die Kirche erlaubt ist (vorher kam sie erst nach Minute 105)
  b.sparVor = false;
  if (kiGrenzen(g).stufe >= 3 && c.top >= 2) for (const s of TIERS[2].next?.services ?? []) {
    if (c.mine.some((o) => o.type === s)) continue;
    const u = BUILDINGS[s].unlock;
    // (KI2e) nur für einen Dienst, der irgendwo hinpasst (frei oder nach einem Abriss)
    if (allowed(g, p, s)) { if (wartenAuf(g, c, 2, s).all.length >= 4 && z < kosten(c, BUILDINGS[s].cost) + 200 && platzDa(g, p, c, s)) { ziel(kosten(c, BUILDINGS[s].cost) + 200, 'kirche'); b.sparVor = false; } }
    else if (u && g.maxPop(u.tier, p.id) >= u.n * 0.8 && c.houses.filter((h) => h.tier >= 2).length >= 8 && z < kosten(c, BUILDINGS[s].cost) + 200) { ziel(kosten(c, BUILDINGS[s].cost) + 200, 'kirche'); b.sparVor = true; }
  }
  return z;
}

/** Ab so vielen fertigen Bürgerhäusern, die nur noch auf Kirche oder Badehaus warten, hat dieser Dienst Vorrang */
const VORRANG_HAEUSER = 6;
/** So lange (Sekunden) höchstens Vorrang; kam der Dienst bis dahin nicht zustande, 10 Minuten Pause */
const VORRANG_MAX = 900;

/**
 * (KI2d) Vorrang für Kirche oder Badehaus: Warten mindestens 6 volle, zufriedene Bürgerhäuser nur noch auf einen dieser
 * Dienste (er ist erlaubt, die Stadt darf wachsen, keine Gefahr, niemand hungert), spart die KI sofort streng dafür –
 * keine neue Insel, auch die Kolonien bauen dann nur Lebensnotwendiges. Ein Spieler täte dasselbe: Mit der Kirche werden
 * aus diesen Häusern Kaufleute, und jedes zahlt dann fast doppelt so viel Steuern. Vorher gingen bis zu 900 Taler je
 * Minute in Kolonien, Betriebe und Werkzeug, während 15 bis 23 fertige Bürgerhäuser eine halbe Stunde auf die Kirche
 * warteten – kein Gegner erreichte die Kaufleute.
 */
function vorrang(g: Game, p: Player, c: City): BuildingId | undefined {
  const b = p.brain as Brain;
  const ende = () => { if (b.vorrang) b.vorrang = undefined; return undefined; };
  if (kiGrenzen(g).stufe < 3 || c.top < 2 || c.hungry >= 2 || p.warnAt !== undefined || aiPop(g, p.id) >= popGrenze(g)
    // (KI2f) im Krieg nur, solange die halbe Soll-Zahl an Soldaten fehlt; Werft und Kriegsschiff (die Kriegskasse der Eroberin)
    // warten bis nach Kirche und Badehaus. Vorher hatte die Eroberin nie Vorrang – sie führt ab etwa Minute 60 Krieg und spart
    // für ihr Kriegsschiff –, und 15 bis 22 fertige Bürgerhäuser warteten bis zum Ende auf die Kirche.
    || (atWar(g, p.id, HUMAN) && zuWenigSoldaten(g, p))) return ende();
  if (g.time < (b.vorrangPause ?? 0)) return ende();
  for (const s of TIERS[2].next?.services ?? []) {
    if (!allowed(g, p, s) || wartenAuf(g, c, 2, s).all.length < VORRANG_HAEUSER) continue;
    // (KI2e) nur, wenn der Dienst irgendwo hinpasst (frei oder nach einem Abriss) – sonst schafft aufstiegsDienst erst Platz
    const pl = dienstPlatz(g, p, c, 2, s);
    if (!pl.frei && !pl.abriss) continue;
    if (b.vorrang?.s !== s) b.vorrang = { s, t: g.time };
    // (KI2f) ist schon die Hälfte des Geldes beisammen, einmal 10 Minuten Verlängerung (vorher verfiel der Vorrang oft kurz vor
    // dem Ziel, und in der Pause ging das Geld wieder in andere Bauten)
    if (g.time - b.vorrang.t > VORRANG_MAX && !b.vorrang.verl && p.money >= (b.sparziel ?? 0) * 0.5) { b.vorrang.t += 600; b.vorrang.verl = true; }
    if (g.time - b.vorrang.t > VORRANG_MAX) { b.vorrangPause = g.time + 600; return ende(); }
    return s;
  }
  return ende();
}

/** (KI2d) Was ein Bau mit dem fehlenden Baumaterial (am Kontor gekauft) kostet – die Kirche braucht 25 t Steine und 7 t
 *  Werkzeug, gekauft fast 2 000 Taler mehr; ein Sparziel nur für die Taler kam nie weit genug */
function kosten(c: City, cost: Cost): number {
  let v = cost.taler ?? 0;
  for (const k of BUILD_GOODS) v += Math.max(0, (cost[k] ?? 0) - c.lager[k]) * (PRICES[k]?.kaufen ?? 0) * 1.4;
  return Math.round(v);
}

/** (KI2c) Was die KI auch während des Sparens baut: Wohnhäuser, Marktplätze, die Werft, die Kapelle (billig, ohne sie
 *  steigt kein Pionier auf), Nahrung, Holz und Stoffe (ohne sie hungern oder verarmen die Bewohner), im Krieg Burg und
 *  Türme. (KI2d) Dazu Wirtshaus und Schule (ohne sie wird kein Siedler Bürger – vorher warteten nach 90 Minuten 30 bis
 *  50 Siedlerhäuser nur darauf) und den Steinbruch (ohne Unterhalt; Steine am Kontor kosten 42 Taler je Tonne) */
export function trotzSparen(g: Game, p: Player, type: BuildingId): boolean {
  if (stauBau && type === 'markt') return true;
  const d = BUILDINGS[type];
  const out = d.prod?.output;
  // (KI2f) Vorrang für Kirche oder Badehaus: dann wirklich nur das Ziel – Nahrung nur bei Hunger oder fast leerem Lager, Holz nur
  // bei fast leerem Lager. Vorher baute die KI auch beim strengen Sparen weiter Schaffarmen, Weingüter, Getreidefarmen und
  // Webereien (jede mit Werkzeug für 126 Taler je Tonne am Kontor): Bei einem Gegner mit 25 fertigen Bürgerhäusern gingen
  // so in 25 Minuten über 10 000 Taler in Betriebe und Werkzeug, und die Kirche (2 700 Taler) kam nie zustande.
  const bv = p.brain as Brain;
  if (bv.vorrang && bv.sparZweck === 'kirche' && streng(g, p)) {
    if (type === 'kirche' || type === 'badehaus') return true;
    const l = g.lagerOf(p.id, bv.island), cap = g.capOf(p.id, bv.island);
    if (out === 'nahrung' || out === 'schweine' || out === 'getreide' || out === 'mehl') {
      // (KI4) … oder der Vorrat sinkt und ist in 12 Minuten aufgebraucht (vorher baute die KI erst bei fast leerem Lager – bis die
      // Betriebe standen, hungerten 48 Häuser, die Steuern brachen ein, und die Stadt kam eine halbe Stunde nicht mehr hoch)
      const n = l?.nahrung ?? 0;
      return hungerHeimat(g, p) || n < cap * 0.25 || n + (bv.essenTrend?.d ?? 0) * 12 < 0;
    }
    if (out === 'holz') return (l?.holz ?? 0) < 10;
    return false;
  }
  // (KI2e) dazu Alkohol und Zuckerrohr: Grundbedarf der Bürger – beim Sparen der Eroberin für ihr Kriegsschiff blieb sonst die
  // Alkohol-Kette der Kolonie liegen, und 16 fertige Siedlerhäuser warteten 50 Minuten (Baumaterial gesperrt)
  const leben = type === 'haus' || out === 'nahrung' || out === 'schweine' || out === 'getreide' || out === 'mehl' || out === 'holz' || out === 'wolle' || out === 'stoff'
    || out === 'alkohol' || out === 'zuckerrohr';
  if (leben || type === 'werft') return true;
  if ((d.trains || d.tower) && (atWar(g, p.id, HUMAN) || p.warnAt !== undefined)) return true;
  // (KI2d) beim strengen Sparen nur noch, was die Bewohner zum Leben brauchen, und das Sparziel selbst
  // – dazu Wirtshaus und Schule (250 und 490 Taler): ohne sie wird kein Siedler Bürger, und im Krieg blieb die Stadt sonst
  // bis zum Kriegsende auf der Stufe stehen (Bürger nach 90 Minuten bei 58 % statt 71 % der Gegner)
  if (streng(g, p)) return ((type === 'kirche' || type === 'badehaus') && (p.brain as Brain).sparZweck === 'kirche') || type === 'wirtshaus' || type === 'schule';
  return type === 'markt' || type === 'kapelle' || type === 'wirtshaus' || type === 'schule' || type === 'kirche' || type === 'badehaus' || type === 'steinbruch';
}

/** (KI2d) Strenges Sparen: Liegt die Kasse schon 4 Minuten unter dem Sparziel für das Militär oder für Kirche und Badehaus,
 *  ruhen auch Dienste, Marktplätze, Söldner im Frieden, Eisen und Waren auf Vorrat – nur Nahrung, Holz, Stoffe und
 *  Wohnhäuser laufen weiter. Vorher kam das Geld für die großen Käufe (Kirche, Kriegsschiff der Eroberin) nie zusammen:
 *  Jeder Taler ging sofort in kleinere Bauten. */
export function streng(g: Game, p: Player): boolean {
  const b = p.brain as Brain | undefined;
  // (KI2d) bei Vorrang für Kirche oder Badehaus sofort streng
  if (b?.vorrang && b.sparziel && b.sparZweck === 'kirche' && p.money < b.sparziel) return true;
  // nur für das Militär (im Krieg, Kriegsschiff der Eroberin) und für Kirche und Badehaus – beim Sparen für eine weitere
  // Insel oder die Werft liefen Schule und Wirtshaus sonst nicht weiter, und die ersten Bürger kamen zu spät
  return !!b?.sparziel && !b.sparVor && (b.sparZweck === 'militaer' || b.sparZweck === 'kirche') && b.sparSeit !== undefined && g.time - b.sparSeit >= 240 && p.money < b.sparziel;
}

/** Muss der Gegner jetzt rüsten? Ab 200 Siedlern (dann darf er Burg und Soldaten haben): die Eroberin immer, die
 *  anderen bei Gefahr (Krieg, Vorwarnung, Ärger über den Spieler) oder ab 350 Einwohnern – und nur, solange Burg
 *  oder Soldaten fehlen (unter 60 % der Soll-Zahl). */
function mustArm(g: Game, p: Player, c: City): boolean {
  if (!g.reached({ tier: 1, n: MIL_SETTLERS }, p.id)) return false;
  const b = p.brain as Brain, per = persoenlichkeit(p);
  const threat = atWar(g, p.id, HUMAN) || p.warnAt !== undefined || (b.aerger ?? 0) >= per.geduld * 0.5;
  if (!per.ruestetFrueh && !threat && c.pop < 350) return false;
  if (!g.buildings.some((o) => o.owner === p.id && BUILDINGS[o.type].trains)) return true;
  let units = 0;
  for (const u of g.units) if (u.owner === p.id) units++;
  for (const o of g.buildings) if (o.owner === p.id) units += o.train?.length ?? 0;
  return units < sollTruppen(g, p) * 0.6;
}

/**
 * (KI2c) Spart die KI gerade für das Militär (statt zu wachsen)? Im Krieg und nach einer Vorwarnung: solange sie weniger
 * Soldaten als die Hälfte der Soll-Zahl hat (höchstens 8), solange eine Werft fehlt (sobald sie eine bauen darf) und
 * solange sie kein Kriegsschiff mit mindestens 4 Kanonen hat. Die Eroberin hält auch im Frieden ab Minute 45 eines,
 * sobald sie eine Werft hat. Nur das Wachsen ruht – Nahrung, Stoffe, Wohnhäuser und Ketten laufen weiter.
 */
export function kriegskasse(g: Game, p: Player): boolean {
  const danger = atWar(g, p.id, HUMAN) || p.warnAt !== undefined;
  const per = persoenlichkeit(p);
  const eroberin = per.ruestetFrueh && g.time >= SOELDNER_FRIEDEN;
  if (!danger && !eroberin) return false;
  // (KI2e) Hunger zuerst: Hungern Häuser der Heimat, ruht das Wachsen nicht für das Militär – sonst sperrte die Kriegskasse
  // genau die Ketten, die den Hunger beheben (Brot, Nahrung der Kolonie). Söldner und Waffen kauft die KI dann ohnehin nicht
  // (combat.ts, hungert). Vorher hungerten so 48 von 65 Häusern einer Eroberin bis zum Ende.
  if (hungerHeimat(g, p)) return false;
  if (danger) {
    let units = 0;
    for (const u of g.units) if (u.owner === p.id) units++;
    for (const o of g.buildings) if (o.owner === p.id) units += o.train?.length ?? 0;
    if (units < Math.min(8, sollTruppen(g, p) * 0.5)) return true;
  }
  return flotteFehlt(g, p, danger);
}

/** (KI2f) Im Krieg: weniger Soldaten (samt denen in Ausbildung) als die Hälfte der Soll-Zahl, höchstens 8? */
export function zuWenigSoldaten(g: Game, p: Player): boolean {
  let units = 0;
  for (const u of g.units) if (u.owner === p.id) units++;
  for (const o of g.buildings) if (o.owner === p.id) units += o.train?.length ?? 0;
  return units < Math.min(8, sollTruppen(g, p) * 0.5);
}

/** (KI2c) Fehlt dem Gegner noch die Werft (sobald er eine bauen darf) oder ein Kriegsschiff mit mindestens 4 Kanonen?
 *  ohneWerft = auch eine fehlende Werft zählt (im Krieg; die Eroberin im Frieden wartet, bis sie eine hat) */
export function flotteFehlt(g: Game, p: Player, ohneWerft: boolean): boolean {
  const werft = g.buildings.some((o) => o.owner === p.id && (o.type === 'werft' || o.type === 'grosswerft'));
  // (KI2e) eine fehlende Werft zählt nur, wenn die KI sie gerade bauen darf (decide: erlaubt, kein Sparen für eine Insel,
  // kein Vorrang, keine hungernden Häuser) – vorher blieb die Kriegskasse an, während die Werft wegen des Hungers nie kam
  if (!werft) return ohneWerft && werftErlaubt(g, p);
  const navy = g.ships.filter((s) => s.owner === p.id && (s.type ?? '').startsWith('krieg'));
  return !navy.length || navy.some((s) => (s.guns ?? 0) < 4);
}

/** (KI2e) Hungern auf der Heimatinsel mindestens 2 Häuser? (Dieselbe Grenze wie in decide: dann kommen keine Werft, kein
 *  Rüsten und kein Sparziel – zuerst die Nahrung.) */
export function hungerHeimat(g: Game, p: Player): boolean {
  const isl = (p.brain as Brain | undefined)?.island ?? -1;
  let n = 0;
  for (const o of g.buildings) if (o.owner === p.id && o.island === isl && o.type === 'haus' && o.short.nahrung && ++n >= 2) return true;
  return false;
}

/** (KI2e) Darf die KI die Werft gerade bauen? Wie in decide: ab 120 Siedlern, nicht beim Sparen für eine weitere Insel,
 *  nicht bei Vorrang für Kirche oder Badehaus und nicht, solange Häuser hungern */
function werftErlaubt(g: Game, p: Player): boolean {
  const b = p.brain as Brain;
  return g.reached({ tier: 1, n: WERFT_SETTLERS }, p.id) && !b.sparen && !b.vorrang && !hungerHeimat(g, p);
}

/** Burg und Wachtürme ab 200 Siedlern (die Eroberin gleich, die anderen bei Gefahr oder großer Stadt), dazu
 *  Waffenschmieden, wenn die Insel Erz hat: Schwerter, ab 400 Bürgern Kanonen. Ausbildung und Schiffe: combat.ts */
function military(g: Game, p: Player, c: City): boolean {
  if (!g.reached({ tier: 1, n: MIL_SETTLERS }, p.id)) return false;
  const b = p.brain as Brain, per = persoenlichkeit(p);
  const threat = atWar(g, p.id, HUMAN) || p.warnAt !== undefined || (b.aerger ?? 0) >= per.geduld * 0.5;
  if (!per.ruestetFrueh && !threat && c.pop < 350) return false;
  // Burg 600 Taler, Turm 200–300: dafür muss nicht die ganze Reserve in der Kasse liegen (sonst rüstet nie jemand)
  if (p.money < (threat ? 900 : 1300)) return false;
  const n = (t: BuildingId) => c.n[t] ?? 0;
  if (!n('burg') && !n('grosseburg') && !n('festung') && place(g, p, c, 'burg')) return true;
  // Türme brauchen Kanonen: die kauft die KI am Kontor nur mit gut gefüllter Kasse (KI2b – vorher gingen so
  // fast 30 000 Taler in Sofort-Käufe von Kanonen)
  const guns = c.lager.kanonen >= 2 || p.money > 2000 + (BUILDINGS.wachturm.cost.taler ?? 0);
  if (guns && n('holzturm') + n('wachturm') < per.tuerme + (threat ? 2 : 0) && place(g, p, c, n('steinbruch') || c.lager.stein >= 6 ? 'wachturm' : 'holzturm')) return true;
  if (sollTruppen(g, p) > 0 && (c.out.schwerter ?? 0) < 0.4 && canMake(g, p, 'schwerter', c.island, true) && growChain(g, p, c, 'schwerter')) return true;
  if ((per.ruestetFrueh || threat) && (c.out.kanonen ?? 0) < 0.2 && canMake(g, p, 'kanonen', c.island, true) && growChain(g, p, c, 'kanonen')) return true;
  return false;
}

/** Waffen, die der Gegner gerade braucht (Tonnen im Lager): Schwerter für Soldaten, Kanonen für Kanoniere,
 *  Türme und Kriegsschiffe */
export function waffenBedarf(g: Game, p: Player): Partial<Record<GoodId, number>> {
  const soll = sollTruppen(g, p);
  if (!soll) return {};
  let units = 0;
  for (const u of g.units) if (u.owner === p.id) units++;
  const out: Partial<Record<GoodId, number>> = {};
  if (units < soll) out.schwerter = Math.min(30, (soll - units) * 3);
  const per = persoenlichkeit(p);
  const navy = g.ships.filter((s) => s.owner === p.id && (s.type ?? '').startsWith('krieg'));
  const guns = navy.reduce((a, s) => a + Math.max(0, SHIPS[s.type ?? 'krieg_klein'].kanonen - (s.guns ?? 0)), 0);
  if (guns > 0 || per.ruestetFrueh || atWar(g, p.id, HUMAN)) out.kanonen = Math.min(20, guns + 4);
  if (g.reached({ tier: 3, n: 400 }, p.id)) out.musketen = 8;
  return out;
}

// ---------- Handel ----------

/** nächste Prüfung der Aufträge je Kontor */
const orderT = new WeakMap<Game, Map<number, number>>();

/**
 * Aufträge beim Händlerschiff (wie der Spieler, alle 30 Sekunden geprüft): Mangelware und Waffen kaufen,
 * Baustoffe, die die Insel nicht macht, auf Vorrat; Überschüsse verkaufen (der Händler-Charakter früher).
 * Plätze je Kontorstufe wie beim Spieler – Wichtiges zuerst.
 */
function tradeOrders(g: Game, p: Player, c: City, home: boolean) {
  let m = orderT.get(g);
  if (!m) orderT.set(g, (m = new Map()));
  if (g.time < (m.get(c.kontor.id) ?? 0)) return;
  m.set(c.kontor.id, g.time + 30);
  const b = p.brain as Brain, per = persoenlichkeit(p), k = c.kontor;
  const buy = new Map<GoodId, number>();
  const want = (gd: GoodId, t: number) => { if (PRICES[gd]) buy.set(gd, Math.max(buy.get(gd) ?? 0, Math.min(Math.round(t), Math.floor(c.cap * 0.8)))); };
  // Reihenfolge = Wichtigkeit (die Kontorstufe gibt nur wenige Kaufplätze): zuerst der Grundbedarf, dann Baustoffe,
  // dann Waffen und Waren für Aufstiege.
  // (KI2b) Grundbedarf überbrücken, bis eigene Betriebe oder eine Kolonie liefern: Stoffe, Nahrung und Alkohol
  // kauft die KI schon mit dem kleinen Baustoff-Budget (vorher erst bei Reserve + 2 000 Talern – das kam fast nie vor)
  const mg = b.mangel ?? {};
  if (home && (c.top >= 1 || c.topN >= 6) && (mg.stoff ?? 0) > 0.3) want('stoff', (mg.stoff ?? 0) * 5 + 6);
  const eat = c.pop * PER_HEAD;
  if (home && (c.hungry > 0 || c.foodNow < eat)) want('nahrung', Math.max(0, eat - c.foodNow) * 5 + 10);
  // Werkzeug immer auf Vorrat beim Händler (105 % statt 140 % am Kontor); mit eigener Schmiede weniger
  want('werkzeug', home ? ((c.out.werkzeug ?? 0) >= 1.5 ? 15 : 25 + Math.min(25, c.houses.length / 4)) : 8);
  // Schmiede ohne eigenes Eisen (Insel ohne Erz): Eisen beim Händler (er führt es, sobald es irgendwo im Lager lag)
  if ((c.n.schmiede ?? 0) && (c.out.eisen ?? 0) < 1) want('eisen', 16);
  if (home && c.top >= 1 && (mg.alkohol ?? 0) > 0.3) want('alkohol', (mg.alkohol ?? 0) * 5 + 6);
  // (KI2c) Waren für den nächsten Aufstieg und die Bürger (Gewürze, Tabakwaren, Kakao) ebenso, sobald es Siedler gibt –
  // bis eine Kolonie sie liefert (vorher nur mit Reserve + 2 000 Talern in der Kasse – die Siedler blieben Siedler)
  // (KI2f) Kakao erst, wenn Kirche und Badehaus ein Bürgerhaus erreichen (vorher ist er nur Vorrat, den niemand braucht)
  const kakaoJetzt = c.top >= 3 || c.houses.some((h) => h.tier === 2 && g.coverage.get(h.id)?.has('kirche') && g.coverage.get(h.id)?.has('badehaus'));
  if (home && c.top >= 1 && !b.sparen && !b.werftSparen) for (const gd of LUXUS) if ((mg[gd] ?? 0) > 0.3 && (gd !== 'kakao' || kakaoJetzt)) want(gd, (mg[gd] ?? 0) * 4 + 4);
  // (KI2d) Wohnen schon Bürger (Kaufleute) dort, verbrauchen sie Gewürze und Tabakwaren (Kakao) laufend: die gibt es auch
  // während die KI spart – ein Bürgerhaus zahlt etwa 39 Taler Steuern je Minute, seine Gewürze kosten beim Händler etwa
  // 23. Ohne sie blieben die Bürger unzufrieden (die Häuser füllten sich nicht, und 210 Bürger für das Badehaus kamen nie
  // zusammen)
  else if (home && c.top >= 2) for (const gd of LUXUS) if ((mg[gd] ?? 0) > 0.3 && (gd !== 'kakao' || c.top >= 3)) want(gd, (mg[gd] ?? 0) * 4 + 4);
  // Waffen: die Eroberin und wer bedroht ist, kaufen schon mit 30 % der Reserve in der Kasse (R2-Fix2, vorher der ganzen)
  const danger = atWar(g, p.id, HUMAN) || p.warnAt !== undefined;
  const armed = persoenlichkeit(p).ruestetFrueh || danger;
  // (KI2c) im Krieg und nach einer Vorwarnung schon mit 300 Talern in der Kasse
  if (home && p.money > (danger ? 300 : armed ? reserve(p) * 0.3 : reserve(p) + 2000)) {
    for (const [gd, t] of Object.entries(waffenBedarf(g, p)) as [GoodId, number][]) if ((c.out[gd] ?? 0) < 0.3) want(gd, t);
  }
  // übrige Waren für die Bewohner (z. B. Tabakwaren für den Aufstieg) nur mit voller Kasse (das ist teuer – sonst
  // fehlte das Geld für eigene Betriebe und für eine Kolonie)
  if (home && !b.sparen && p.money > reserve(p) + 2000) {
    for (const [gd, lack] of Object.entries(mg) as [GoodId, number][]) want(gd, lack * 5 + 6);
  }
  if (c.lager.holz < 15 && (c.out.holz ?? 0) < 6) want('holz', home ? 30 : 15);
  // (KI2d) ohne Berg auf der Heimat mehr Steine, sobald es Siedler gibt (jeder Aufstieg zum Bürger braucht 6 t)
  if (!(c.n.steinbruch ?? 0)) want('stein', home ? (c.top >= 1 && !hasBerg(g, c.island) ? 40 : 20) : 12);
  // nicht verkaufen: was die Bewohner brauchen, Baustoffe, Waffen und was die Kolonien heimschicken
  const keep = new Set<GoodId>(['holz', 'werkzeug', 'stein', 'nahrung', 'schwerter', 'musketen', 'kanonen']);
  for (let t = 0; t < TIERS.length; t++) for (const gd of Object.keys(TIERS[t].consumes) as GoodId[]) keep.add(gd);
  for (const l of Object.values(b.kol ?? {})) for (const gd of l) keep.add(gd);
  const sell = new Map<GoodId, number>();
  for (const gd of Object.keys(c.lager) as GoodId[]) {
    if (buy.has(gd) || !PRICES[gd]) continue;
    const full = c.lager[gd] >= c.cap * per.verkauf;
    if (full && (!keep.has(gd) || (gd === 'holz' && c.lager.holz >= c.cap - 1))) sell.set(gd, Math.round(c.cap * 0.4));
  }
  // nur kaufen, was die Kasse hergibt: je Ware höchstens die Hälfte dessen, was über der Reserve liegt
  // (Waren beim Händler zu kaufen ist teuer – auf Dauer müssen eigene Betriebe her). Baustoffe (Holz, Werkzeug,
  // Steine) braucht jeder Bau und jeder Aufstieg ohnehin: die gibt es schon mit wenig Geld in der Kasse – beim
  // Händler kosten sie nur 105 %, am Kontor sofort dagegen 140 % (das war der größte Kostenfresser der KI).
  const spare = Math.max(0, p.money - reserve(p)) * 0.5;
  // (KI2c) mit Sparziel nur, was darüber liegt
  const spareBau = Math.max(0, p.money - Math.max(NOTGROSCHEN + 400, b.sparziel ?? 0)) * 0.5;
  // (KI2d) Anteil der Kasse für Verbrauchswaren: beim strengen Sparen nur, wenn der Vorrat keine 2 Minuten mehr reicht
  const use = g.islandUse(p.id, c.island), hart = streng(g, p);
  const lebenAnteil = (gd: GoodId) => (!hart ? 0.35 : c.lager[gd] < 2 * (use[gd] ?? 0) ? 0.15 : 0);
  for (const [gd, limit] of [...buy]) {
    // (KI2c) Waffen im Krieg wie Baustoffe (sonst kaufte die KI sie nie – die Reserve hatte sie im Krieg nie in der Kasse)
    const knapp = BAUSTOFFE.has(gd) || GRUND.has(gd) || (danger && WAFFEN.has(gd)) || (c.top >= 1 && LUXUS.has(gd));
    // (KI2c) hungern Häuser, darf die Nahrung beim Händler mehr vom Geld nehmen (bis auf den Notgroschen)
    // (KI2d) was die Bewohner laufend verbrauchen (Stoffe, Alkohol, Nahrung; Gewürze und Tabakwaren, sobald es Bürger
    // gibt), auch mit Sparziel: Die Steuern dieser Häuser bezahlen es, und ohne die Waren ziehen Bewohner aus – vorher
    // kaufte die KI beim Sparen gar nichts davon, und die Städte schrumpften, während sie für die Werft sparte
    // (KI2d) dazu Steine auf einer Heimat ohne Berg (ohne sie steigt kein Siedler zum Bürger auf)
    // und Werkzeug, solange kaum welches im Lager liegt: Sonst kauft die KI es für jeden Bau am Kontor (126 statt 94 Taler
    // je Tonne beim Händler – bis zu 4 000 Taler in 15 Minuten, während sie für die Kirche sparte)
    // (beim strengen Sparen nur Nahrung, Stoffe und Alkohol)
    const leben = gd === 'stoff' || gd === 'alkohol' || gd === 'nahrung' || (!streng(g, p) && ((c.top >= 2 && LUXUS.has(gd)) || (gd === 'stein' && c.top >= 1 && !hasBerg(g, c.island))
      || (gd === 'werkzeug' && c.lager.werkzeug < 10)));
    const budget = gd === 'nahrung' && c.hungry ? Math.max(0, p.money - NOTGROSCHEN) * 0.7
      : knapp ? Math.max(spareBau, leben && home ? Math.max(0, p.money - NOTGROSCHEN) * lebenAnteil(gd) : 0) : spare;
    const afford = Math.floor(c.lager[gd]) + Math.floor(budget / priceRange(gd, true)[1]);
    if (afford <= c.lager[gd] + 1) buy.delete(gd); else buy.set(gd, Math.min(limit, afford));
  }
  // alte Aufträge, die nicht mehr passen, weg; neue setzen (Kaufen: 105 %, damit der Händler sicher liefert;
  // Verkaufen: 70 % des Grundpreises)
  for (const o of [...orders(g, k)]) if (!(o.buy ? buy : sell).has(o.g)) removeOrder(g, k, o.g);
  const sl = slots(k);
  [...buy].slice(0, sl.buy).forEach(([gd, limit]) => setOrder(g, k, { g: gd, buy: true, limit, price: priceRange(gd, true)[1] }));
  [...sell].slice(0, sl.sell).forEach(([gd, limit]) => setOrder(g, k, { g: gd, buy: false, limit, price: priceRange(gd, false)[0] }));
}

// ---------- Weitere Inseln (Phase „erweitern“) ----------

/** Kontore außerhalb der Heimatinsel */
function colonies(g: Game, p: Player, b: Brain): Building[] {
  return g.buildings.filter((o) => o.type === 'kontor' && o.owner === p.id && o.island !== b.island);
}

/** Waren der erlaubten Stufen, die die Heimat nie selbst machen kann (für die Wahl einer Kolonie) */
function futureGoods(g: Game, p: Player, c: City): GoodId[] {
  const lim = kiGrenzen(g).stufe, b = p.brain as Brain;
  const out: GoodId[] = [];
  const covered = (gd: GoodId) => makesWell(g, p, gd, c.island, false) || Object.values(b.kol ?? {}).some((l) => l.includes(gd));
  for (let t = 0; t <= lim; t++) {
    for (const gd of Object.keys(TIERS[t].consumes) as GoodId[]) if (!covered(gd) && !out.includes(gd)) out.push(gd);
    if (t < lim) for (const group of TIERS[t].next?.goods ?? []) if (!group.some(covered)) out.push(group[0]);
  }
  return out;
}

/** Zeit für eine weitere Insel? (ab ≈ 150 Einwohnern und 3 000 Talern, bis zur Inselzahl der Schwierigkeit) */
function maybeExpand(g: Game, p: Player, b: Brain, c: City) {
  b.sparen = false;
  if (b.erw || g.time < (b.erwT ?? 0)) return;
  const [minI, maxI] = kiGrenzen(g).inseln;
  const kontors = g.buildings.filter((o) => o.type === 'kontor' && o.owner === p.id).length;
  // (KI2b) auf einer kleinen Insel, die schon voll bebaut ist, auch mit weniger Einwohnern (sonst saß die KI dort fest)
  const voll = (c.n.haus ?? 0) >= hausGrenze(g, c.island);
  if (kontors >= maxI || (c.pop < EXPAND_POP && !voll) || c.plus < 50) return;
  // (KI2b) fehlen Stoffe oder Alkohol und wachsen sie auf der Heimat nicht (oder fehlt dort der Platz), ist die
  // Kolonie dringend: dann schon ab 2 000 Talern
  const dringend = (['stoff', 'alkohol'] as GoodId[]).some((gd) => (b.mangel?.[gd] ?? 0) > 0.3
    && (g.time - (b.platz?.[gd] ?? -1e9) < 600 || !makesWell(g, p, gd, c.island, false)));
  // (KI4) eine Kolonie, auf der für die Ware kein Platz mehr ist (kolVoll), zählt nicht: Dann braucht es eine weitere Insel dafür.
  // Vorher sammelte ein Gegner 34 000 Taler an, während 80 Siedlerhäuser auf Alkohol warteten – seine Kolonie war voll.
  const made = (gd: GoodId) => Object.entries(b.kol ?? {}).some(([i, l]) => l.includes(gd) && g.time - (b.kolVoll?.[i + ':' + gd] ?? -1e9) >= 900);
  const noRoom = (gd: GoodId) => g.time - (b.platz?.[gd] ?? -1e9) < 600;
  let goods = (Object.keys(b.mangel ?? {}) as GoodId[]).filter((gd) => (!makesWell(g, p, gd, c.island, false) || noRoom(gd)) && !made(gd));
  // (KI2e) gespart (das Wachsen ruht) wird nur für die zweite Insel und für eine Ware, die der Heimat heute fehlt; eine weitere
  // Insel „auf Vorrat“ (künftige Waren, Mindestzahl der Schwierigkeit) gründet die KI erst, wenn das Geld ohnehin da ist.
  // Vorher sparte ein Gegner bei „schwer“ (mindestens 3 Inseln) fast immer für die dritte Insel – die Stadt wuchs dann
  // langsamer als bei „normal“.
  const konkret = goods.length > 0 || kontors < 2;
  if (!goods.length) goods = futureGoods(g, p, c);
  // (KI2b) keine weitere Insel nötig: dann auch nicht dafür sparen (vorher sparte die KI auch ohne Ziel)
  if (!goods.length && kontors >= minI) return;
  if (!goods.length) goods = ['kakao', 'gewuerze', 'tabakwaren', 'alkohol', 'gold'];
  // erst sparen (Wachsen ruht, nur Nötiges wird gebaut), dann aufbrechen – aber nie, solange Häuser hungern
  b.sparBis = dringend ? EXPAND_MONEY_DRINGEND : EXPAND_MONEY;
  if (p.money < b.sparBis) { b.sparen = konkret && c.hungry < 2 && !!freeShip(g, p, b, true); return; }
  const ship = freeShip(g, p, b, true);
  if (!ship) { b.erwT = g.time + 60; return; }
  const isl = chooseColony(g, p, c, goods);
  if (isl < 0) { b.erwT = g.time + 300; return; }
  // (KI2f) das zweite Routenschiff wird für die Gründung gebraucht: Route aufheben (es lädt am Heimatkontor zuerst aus)
  for (const key of ['route2', 'route3'] as const) if (ship.id === b[key]) { setRoute(g, ship, null); b[key] = undefined; }
  b.erw = { step: 'laden', ship: ship.id, island: isl, goods: goods.filter((gd) => canMake(g, p, gd, isl, false)).slice(0, 4), t: 0 };
}

/** Insel für eine Kolonie: dort wächst möglichst viel von der Mangelware, groß genug, nicht weit */
function chooseColony(g: Game, p: Player, c: City, goods: GoodId[]): number {
  const taken = takenIslands(g, p);
  let best = -1, bs = -1e9;
  for (const isl of g.islands) {
    if (taken.has(isl.id) || isl.id === c.island || isl.land < 250) continue;
    let v = 0;
    for (const gd of goods) if (canMake(g, p, gd, isl.id, false)) v += 100;
    if (!v) continue;
    // (S4) auf der Insel lebt schon ein Dorf der Ureinwohner: lieber eine andere, die genauso gut ist
    if (village(g, isl.id)) v -= 30;
    if (nest(g)?.island === isl.id) v -= 30; // (M2) neben den Piraten siedelt niemand gern
    v += Math.min(isl.land, 1500) * 0.02 - Math.hypot(isl.cx - c.kx, isl.cy - c.ky) * 0.8;
    if (v > bs) { bs = v; best = isl.id; }
  }
  return best;
}

/** Erweitern Schritt für Schritt: Schiff am Heimatkontor beladen → Platz planen → hinfahren → Kontor gründen */
function expand(g: Game, p: Player, b: Brain) {
  const e = b.erw!;
  e.t++;
  const s = g.ships.find((x) => x.id === e.ship && x.owner === p.id);
  const home = g.kontor(p.id, b.island);
  const stop = (wait: number, bad = false) => { if (bad) (b.bad ??= []).push(e.island); b.erw = undefined; b.erwT = g.time + wait; };
  if (!s || !home) { stop(120); return; }
  if (e.t > 150) { stop(300, true); return; }
  switch (e.step) {
    case 'laden': {
      if (g.shipDock(s) !== home || s.path.length) {
        if (!s.path.length) { const at = dockAt(g, home); if (!at || !g.moveShip(s, at[0], at[1])) stop(300); }
        return;
      }
      const l = g.lagerOf(p.id, home.island);
      if (!l) { stop(120); return; }
      // (KI2f) Waren von der Route (zweites Routenschiff) zuerst ins Heimatlager
      if (s.slots.some((x) => x.g && !COLONY_LOAD.some(([gd]) => gd === x.g))) g.unloadAll(s);
      for (const [gd, n] of COLONY_LOAD) {
        const lack = Math.ceil(n - g.shipCargo(s, gd) - l[gd]);
        const pr = PRICES[gd]?.kaufen ?? 0;
        if (lack > 0 && gd !== 'stein' && p.money - lack * pr * 1.4 > NOTGROSCHEN) sofort(g, p.id, home.island, gd, lack);
        g.loadGood(s, gd, Math.max(0, n - g.shipCargo(s, gd)));
      }
      if (!hasKontorCargo(g, s)) { g.unloadAll(s); stop(180); return; }
      e.step = 'planen';
      return;
    }
    case 'planen': {
      const site = planKontor(g, p, e.island, s.x, s.y);
      if (!site) { stop(60, true); return; }
      const r = depart(g, s, [site.wx, site.wy]);
      if (!r) { stop(60, true); return; }
      e.site = [site.x, site.y];
      e.route = r;
      e.step = 'fahren';
      return;
    }
    case 'fahren': {
      const r = voyage(g, s, e.route);
      if (r === 'weiter') return;
      if (r === 'kein Weg') { stop(60, true); return; }
      e.step = 'gruenden';
      return;
    }
    case 'gruenden': {
      const [sx, sy] = e.site ?? [-1, -1];
      if (sx < 0 || !g.canPlace('kontor', sx, sy, p.id).ok) { e.step = 'planen'; return; }
      g.place('kontor', sx, sy, p.id);
      g.unloadAll(s);
      (b.kol ??= {})[e.island] = e.goods;
      b.erw = undefined;
      b.erwT = g.time + 600;
      const known = g.islandSeen(e.island);
      g.ev.message(`${p.name} hat ein weiteres Kontor auf ${known ? g.islands[e.island].name : 'einer noch unentdeckten Insel'} gegründet.`, 'info');
      ensureRoute(g, p, b, true);
    }
  }
}

/** Kolonie ausbauen: Wegeraster, Marktplatz, die Ketten ihrer Waren (solange die Heimat davon zu wenig hat) */
function buildColony(g: Game, p: Player, b: Brain, k: Building) {
  const lager = g.lagerOf(p.id, k.island);
  if (!lager) return;
  unloadRest(g, p, k);
  const c = survey(g, p, k, lager);
  const goods = (b.kol ??= {})[k.island] ??= [];
  // weitere Mangelware, die die Heimat nicht gut selbst machen kann und hier wächst (höchstens 4 Waren je Kolonie)
  for (const gd of Object.keys(b.mangel ?? {}) as GoodId[]) {
    // (Nahrung darf als fünfte Ware dazukommen – ohne sie hungert die Heimat; KI2d: ebenso Stoffe und Alkohol, der
    // Grundbedarf der Siedler – vorher war die Liste einer Kolonie oft schon mit Gewürzen und Kakao voll, und der Heimat
    // fehlten dauerhaft 15 bis 24 t Stoffe je Minute)
    const grund = gd === 'nahrung' || gd === 'stoff' || gd === 'alkohol';
    if ((goods.length >= (grund ? 6 : 4)) || goods.includes(gd)
      || Object.entries(b.kol).some(([i, l]) => l.includes(gd) && !(grund && g.time - (b.kolVoll?.[i + ':' + gd] ?? -1e9) < 900))) continue;
    const homeOk = makesWell(g, p, gd, b.island, false) && g.time - (b.platz?.[gd] ?? -1e9) >= 600;
    // (KI2d) Grundbedarf vorn: Das Routenschiff lädt der Reihe nach, bis seine Laderäume voll sind
    if (!homeOk && canMake(g, p, gd, k.island, false)) { if (grund) goods.unshift(gd); else goods.push(gd); }
  }
  // (KI2d) Was die Kolonie liefert: die Schätzung aus den Betrieben, höchstens aber, was sie wirklich erzeugen – über
  // einige Minuten gemittelt. Vorher zählte die Heimat mit der vollen Leistung, auch wenn Plantagen mit vollem Lager auf
  // einen Karren warteten oder die Felder leer waren (z. B. 10 t Alkohol je Minute geschätzt, 1,6 t erzeugt) – dann baute
  // sie nichts mehr dafür, und ihren Häusern fehlte die Ware dauerhaft.
  const real = erzeugt(g, c.prod);
  const old = b.kolOut?.[k.island] ?? {};
  const dtK = Math.max(0, g.time - (b.kolT?.[k.island] ?? g.time));
  (b.kolT ??= {})[k.island] = g.time;
  const a = Math.min(1, dtK / 120);
  const out: Partial<Record<GoodId, number>> = {};
  for (const gd of goods) {
    const now = Math.min(c.out[gd] ?? 0, real[gd] ?? 0);
    out[gd] = old[gd] === undefined ? now : old[gd]! + (now - old[gd]!) * a;
  }
  (b.kolOut ??= {})[k.island] = out;
  if (!(b.kolGrid ??= []).includes(k.island)) {
    b.kolGrid.push(k.island);
    if (coreRoads(g, p, c)) return;
  }
  if (p.money > 0 && relink(g, p, c)) return;
  if (felderPflege(g, p, c)) return;
  if (nutzlos(g, p, c)) return;
  tradeOrders(g, p, c, false);
  ensureRoute(g, p, b);
  if (p.money < 0) return;
  // (KI4) der erste Marktplatz ist nötig (vorher nur mit halber Reserve in der Kasse: eine Kolonie stand 90 Minuten lang mit 30 t
  // Lagerplatz und ohne Platz für Betriebe da)
  c.mode = 'noetig';
  if (!(c.n.markt ?? 0) && place(g, p, c, 'markt')) return;
  c.mode = 'wachsen';
  // (KI2d) Stau der Marktkarren auch in der Kolonie: Plantagen mit vollem Lager, deren Ware nie abgeholt wird (vorher
  // standen z. B. beide Zuckerrohrplantagen voll, während der Rumbrennerei das Zuckerrohr fehlte)
  if (stauMarkt(g, p, c, 1)) return;
  // (KI2e) halbe Ketten vervollständigen (Fleischerei zur Schweinezucht, Mühle und Bäckerei zum Getreide …) – die der Nahrung
  // schon ab 350 Talern, die anderen ab 600 (wie die Ketten für Stoffe und Alkohol unten)
  if (goods.includes('nahrung') && p.money > 350) { c.mode = 'noetig'; if (halbeKette(g, p, c, ['nahrung'])) return; }
  c.mode = p.money > 600 ? 'noetig' : 'wachsen';
  if (halbeKette(g, p, c, goods)) return;
  for (const gd of goods) {
    const lack = b.mangel?.[gd] ?? 0;
    if (lack < 0.2 || !canMake(g, p, gd, k.island, true)) continue;
    // (KI4) liegt sie hier schon halb voll im Lager, fehlt nur das Schiff – weder Betriebe noch Marktplätze helfen
    if (c.lager[gd] >= Math.max(20, c.cap * 0.5)) continue;
    // (KI2b) Grundbedarf der Heimat (Stoffe, Alkohol) ist nötig: dafür muss nicht die halbe Reserve in der Kasse liegen
    // (vorher entstanden die Ketten der Kolonie fast nie – die Kasse der KI war dafür zu klein)
    // (KI2c) ebenso die Waren für den nächsten Aufstieg (Tabakwaren oder Gewürze für die Bürger, Kakao für die Kaufleute),
    // sobald die Heimat Siedler hat – ohne sie steigt kein Haus auf, und im Modus „wachsen“ kam es nie dazu
    // (KI2e) ebenso Nahrung samt Vorprodukten schon ab 350 Talern, wenn sie der Heimat fehlt – vorher kam sie nur im Modus
    // „wachsen“ (halbe Reserve in der Kasse), und die Heimat hungerte, während auf der Kolonie Platz war
    const aufstieg = (gd === 'tabakwaren' || gd === 'gewuerze' || gd === 'kakao') && homeTop(g, p, b) >= 1;
    // (KI2e) die Aufstiegswaren wie Stoffe und Alkohol schon ab 600 Talern (vorher 900): Ohne sie warteten 23 fertige
    // Siedlerhäuser 50 Minuten lang auf Tabakwaren, während die Kasse zwischen 400 und 900 Talern lag
    c.mode = ((gd === 'stoff' || gd === 'alkohol' || aufstieg) && p.money > 600) || (gd === 'nahrung' && p.money > 350) ? 'noetig' : 'wachsen';
    if (growChain(g, p, c, gd)) { b.mangel![gd] = Math.max(0, lack - 3); return; }
    // kein Platz mehr für den Betrieb: Gebiet mit einem Marktplatz erweitern
    // (KI4) für Nahrung, Stoffe und Alkohol schon ab 800 Talern (vorher 2 000 – so viel hatte sie fast nie) und bis zur Marktgrenze
    // der Insel, höchstens alle 4 Minuten: Sonst blieb die Kolonie bei zwei, drei Farmen, und der Heimat fehlten die Stoffe
    const grund = gd === 'nahrung' || gd === 'stoff' || gd === 'alkohol';
    if ((c.n.markt ?? 0) < (grund ? marktGrenze(g, k.island) : 2) && p.money > (grund ? 800 : 2000) && g.time >= (b.wait?.[`gruende${k.island}`] ?? 0) && place(g, p, c, 'markt', true)) {
      (b.wait ??= {})[`gruende${k.island}`] = g.time + 240;
      return;
    }
    // (KI4) auch damit kein Platz: Eine andere Kolonie darf dieselbe Ware liefern
    if (grund) (b.kolVoll ??= {})[k.island + ':' + gd] = g.time;
  }
}

/** (KI2c) Höchste Stufe der Häuser auf der Heimatinsel */
function homeTop(g: Game, p: Player, b: Brain): number {
  let top = 0;
  for (const o of g.buildings) if (o.owner === p.id && o.island === b.island && o.type === 'haus' && o.tier > top) top = o.tier;
  return top;
}

/** Handelsroute: ein Schiff holt die Waren der Kolonien heim (bis zu 3 Kolonien und die Heimat) */
export function ensureRoute(g: Game, p: Player, b: Brain, now = false) {
  if (!now && g.time < (b.wait?.route ?? 0)) return;
  (b.wait ??= {}).route = g.time + 20;
  const home = g.kontor(p.id, b.island);
  if (!home) return;
  const kols = colonies(g, p, b).filter((k) => (b.kol?.[k.island] ?? []).length).slice(0, 3);
  if (!kols.length) return;
  // (KI2f) zweites Handelsschiff: Gibt es eines, das gerade nichts zu tun hat (keine Gründung steht an), fährt es mit – bei
  // mehreren Kolonien teilen sich die Schiffe die Kolonien, sonst fahren beide dieselbe Route.
  // (KI4) ab zwei Kolonien auch ein drittes: Zwei Schiffe holten die Waren von drei Kolonien nicht – deren Lager waren randvoll
  // (80 t Stoffe), die Heimat hatte keine, 40 Häuser stiegen ab, und der Gegner ging pleite.
  weitereRoute(g, p, b, 'route2');
  if (kols.length >= 2 || b.route3 !== undefined) weitereRoute(g, p, b, 'route3');
  const extra = [b.route2, b.route3].filter((x): x is number => x !== undefined);
  const n = Math.min(extra.length + 1, kols.length);
  const teil = (i: number) => (i < kols.length ? kols.filter((_, j) => j % n === i) : kols);
  extra.forEach((id, i) => {
    const s = g.ships.find((x) => x.id === id)!;
    const stops = halte(g, p, b, home, teil(i + 1)), r = route(g, s);
    if (r && gleicheHalte(r.stops, stops)) { ladeplan(g, s, stops); if (!r.on) startRoute(g, s); return; }
    setRoute(g, s, { stops, on: false, next: 0 });
    startRoute(g, s);
  });
  const stops = halte(g, p, b, home, teil(0));
  let ship = g.ships.find((s) => s.owner === p.id && route(g, s) && !extra.includes(s.id));
  const r = ship ? route(g, ship) : null;
  if (ship && r && gleicheHalte(r.stops, stops)) {
    ladeplan(g, ship, stops);
    // (KI2e) „Kein Seeweg“: Die Wegsuche der Route reicht für weite Fahrten nicht – die KI lenkt das Schiff in Etappen über die
    // grobe Seekarte zum nächsten Halt (wie bei der Gründung) und setzt dort die Route fort. Vorher blieb die Route einer
    // fernen Kolonie für immer stehen: Stoffe, Alkohol und Tabakwaren lagen dort voll im Lager, und daheim sammelte ein
    // Gegner 15 000 Taler, weil ihm nichts zu bauen blieb.
    if (b.routeFahrt?.ship === ship.id) {
      if (voyage(g, ship, b.routeFahrt.route) === 'weiter') return;
      b.routeFahrt = undefined;
      startRoute(g, ship);
      return;
    }
    if (!r.on && r.blocked?.startsWith('Kein Seeweg')) {
      const k = g.byId.get(r.stops[r.next]?.kontor ?? -1), at = k ? dockAt(g, k) : null;
      const st = at ? depart(g, ship, [Math.floor(at[0]), Math.floor(at[1])]) : null;
      if (st) { b.routeFahrt = { ship: ship.id, route: st }; return; }
    }
    if (!r.on) startRoute(g, ship);
    return;
  }
  ship ??= freeShip(g, p, b);
  if (!ship) return;
  setRoute(g, ship, { stops, on: false, next: 0 });
  startRoute(g, ship);
}

/** (KI4) Fährt die Route schon dieselben Kontore an? */
function gleicheHalte(a: RouteStop[], b: RouteStop[]): boolean {
  return a.length === b.length && a.every((x, i) => x.kontor === b[i].kontor);
}
/** (KI4) Nur die Mengen der Route anpassen – das Schiff fährt ohne Halt weiter */
function ladeplan(g: Game, ship: Ship, stops: RouteStop[]) {
  const r = route(g, ship)!;
  if (JSON.stringify(r.stops) !== JSON.stringify(stops)) setRoute(g, ship, { ...r, stops });
}

/**
 * (KI4) Halte einer Kolonie-Route. Ein Schiff hat vier Laderäume zu 50 t: Geladen werden die vier Waren, von denen daheim am
 * wenigsten liegt; was dort fast voll im Lager liegt, bleibt in der Kolonie. Vorher nahm das Schiff alles mit: Es fuhr mit Nahrung
 * und Tabakwaren umher, die die Heimat nicht mehr unterbrachte, und an der zweiten Kolonie war kein Laderaum mehr frei.
 */
export function halte(g: Game, p: Player, b: Brain, home: Building, kols: Building[]): RouteStop[] {
  const l = g.lagerOf(p.id, b.island), cap = Math.max(1, g.capOf(p.id, b.island));
  const alle = [...new Set(kols.flatMap((k) => b.kol![k.island]))];
  const voll = (gd: GoodId) => (l ? l[gd] / cap : 0);
  // zuerst, was alle Bewohner brauchen; Waren, von denen in den Kolonien nichts liegt, belegen keinen Platz im Plan
  const rang = (gd: GoodId) => voll(gd) + (gd === 'nahrung' || gd === 'stoff' || gd === 'alkohol' ? 0 : 0.2);
  const da = (gd: GoodId) => kols.some((k) => b.kol![k.island].includes(gd) && (g.lagerOf(p.id, k.island)?.[gd] ?? 0) >= 5);
  const plan = alle.filter((gd) => voll(gd) < 0.85 && da(gd)).sort((x, y) => rang(x) - rang(y)).slice(0, SHIPS.handel_klein.slots);
  const menge = plan.length && plan.length * 2 <= SHIPS.handel_klein.slots ? 100 : 50;
  const stops: RouteStop[] = kols.map((k) => ({ kontor: k.id, laden: Object.fromEntries(plan.filter((gd) => b.kol![k.island].includes(gd)).map((gd) => [gd, menge])), entladen: {} }));
  stops.push({ kontor: home.id, laden: {}, entladen: Object.fromEntries(alle.map((gd) => [gd, 100])) });
  return stops;
}

/** (KI2f) Zweites Routenschiff einsetzen oder seine Route nachführen (siehe ensureRoute) */
function weitereRoute(g: Game, p: Player, b: Brain, key: 'route2' | 'route3') {
  let s2 = b[key] !== undefined ? g.ships.find((s) => s.id === b[key] && s.owner === p.id) : undefined;
  if (s2 && (s2.troops?.length || s2.id === b.erw?.ship || imUeberfall(g, s2))) s2 = undefined;
  const andere = key === 'route2' ? b.route3 : b.route2;
  const erstes = g.ships.some((s) => s.owner === p.id && s.id !== s2?.id && s.id !== andere && route(g, s));
  // fährt sonst kein Schiff (das erste ging verloren), wird dieses zum ersten (ensureRoute gibt ihm seinen Teil)
  if (s2 && !erstes) { b[key] = undefined; return; }
  if (s2) return;
  b[key] = undefined;
  // nur ohne anstehende Gründung (dafür bleibt ein freies Schiff) und erst, wenn das erste Schiff schon fährt
  if (b.erw || b.sparen || !erstes) return;
  b[key] = freeShip(g, p, b)?.id;
}

// ---------- Anlass für Krieg ----------

/** Abstand eines Punkts zum Rand eines Gebäudes (0 = darauf) */
function gap(b: Building, x: number, y: number): number {
  const s = BUILDINGS[b.type].size;
  return Math.hypot(Math.max(b.x - x, 0, x - (b.x + s)), Math.max(b.y - y, 0, y - (b.y + s)));
}

/**
 * Reizungen wie im Vorbild (alle paar Sekunden, dt = Sekunden seit dem letzten Aufruf): ein Kontor des Spielers
 * auf einer Insel des Gegners, Soldaten des Spielers länger als 60 Sekunden auf seinem Land, ein bewaffnetes
 * Schiff des Spielers (ohne weiße Flagge) näher als 3 Felder an seinem Kontor. Jede Reizung lässt den Ärger
 * steigen, ohne Reizung sinkt er langsam. Rückgabe: der Grund, falls gerade gereizt.
 */
export function reizung(g: Game, p: Player, dt: number, white: (s: Ship) => boolean): string | null {
  const b = p.brain as Brain | undefined;
  if (!b) return null;
  const mine = g.buildings.filter((o) => o.type === 'kontor' && o.owner === p.id);
  let why: string | null = null;
  if (g.buildings.some((o) => o.type === 'kontor' && o.owner === HUMAN && mine.some((k) => k.island === o.island))) why = 'weil du ein Kontor auf seiner Insel gebaut hast';
  const N = g.size;
  const foe = g.units.some((u) => u.owner === HUMAN && u.ship === undefined && g.own[Math.floor(u.y) * N + Math.floor(u.x)] === p.id);
  if (foe) {
    b.fremdT ??= g.time;
    if (g.time - b.fremdT > 60) why ??= 'weil deine Soldaten auf seinem Land stehen';
  } else b.fremdT = undefined;
  if (!why) for (const s of g.ships) {
    if (s.owner !== HUMAN || !(s.guns ?? 0) || white(s) || handelsBesuch(g, s, p.id)) continue;
    if (mine.some((k) => gap(k, s.x, s.y) <= 3)) { why = 'weil dein Kriegsschiff vor seinem Kontor kreuzt'; break; }
  }
  if (why) { b.aerger = Math.min(100, (b.aerger ?? 0) + 12 * dt / 5); b.anlass = why; }
  else b.aerger = Math.max(0, (b.aerger ?? 0) - 0.5 * dt / 5);
  return why;
}
// ---------- Suchen im eigenen Land ----------

/** Alle Plätze im eigenen Land durchgehen, die wirklich frei sind; die besten `keep` behalten.
 *  Die genaue Prüfung des Spiels (canPlace) kommt erst beim Bauen – das spart viel Rechenzeit. */
function scan(g: Game, owner: number, c: City, type: BuildingId, score: (x: number, y: number) => number | null, keep: number): Cand[] {
  const best: Cand[] = [];
  const s = BUILDINGS[type].size;
  const [x0, y0, x1, y1] = c.box;
  for (let y = y0; y <= y1 - s + 1; y++) for (let x = x0; x <= x1 - s + 1; x++) {
    const k0 = y * g.size + x;
    if (g.own[k0] !== owner || g.occ[k0] || g.roads[k0]) continue; // (KI3) die meisten Felder scheiden schon hier aus
    if (!fits(g, owner, type, x, y)) continue;
    const v = score(x, y);
    if (v === null || (best.length >= keep && v <= best[best.length - 1].s)) continue;
    let i = best.length;
    while (i > 0 && best[i - 1].s < v) i--;
    best.splice(i, 0, { x, y, s: v, eff: 1 });
    if (best.length > keep) best.pop();
  }
  return best;
}

/** Schnelle Vorprüfung: Grundfläche auf eigenem, freiem Land, Lage am Wasser oder Berg, falls nötig */
function fits(g: Game, owner: number, type: BuildingId, x: number, y: number): boolean {
  const d = BUILDINGS[type], s = d.size, N = g.size;
  if (x < 0 || y < 0 || x + s > N || y + s > N) return false;
  for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) {
    const k = (y + j) * N + x + i, t = g.tiles[k];
    if (t === T.Wasser || t === T.Berg || g.occ[k] || g.roads[k] || g.own[k] !== owner || g.feldVon[k]) return false;
  }
  if (d.needs === 'wasser' || d.needs === 'kueste' || d.needs === 'berg') {
    const want = d.needs === 'berg' ? T.Berg : T.Wasser;
    let n = 0;
    for (let i = 0; i < s; i++) {
      if (g.tile(x + i, y - 1) === want) n++;
      if (g.tile(x + i, y + s) === want) n++;
      if (g.tile(x - 1, y + i) === want) n++;
      if (g.tile(x + s, y + i) === want) n++;
    }
    if (n < (want === T.Berg ? 1 : 2)) return false;
  }
  return true;
}

/** Liegt am Gebäude ein Weg? */
function touchesRoad(g: Game, type: BuildingId, x: number, y: number): boolean {
  const s = BUILDINGS[type].size, N = g.size;
  for (let i = 0; i < s; i++) {
    if (y > 0 && g.roads[(y - 1) * N + x + i]) return true;
    if (y + s < N && g.roads[(y + s) * N + x + i]) return true;
    if (x > 0 && g.roads[(y + i) * N + x - 1]) return true;
    if (x + s < N && g.roads[(y + i) * N + x + s]) return true;
  }
  return false;
}

/** (KI3) Summenbild für einzelne Punkte (Häuser): nur die Punkte selbst werden gesetzt, statt jedes Feld nachzuschlagen */
function pointSum(x0: number, y0: number, x1: number, y1: number, fill: (set: (x: number, y: number, v: number) => void) => void): Area {
  const W = x1 - x0 + 1, V = new Float64Array(W * (y1 - y0 + 1));
  fill((x, y, v) => { if (x >= x0 && x <= x1 && y >= y0 && y <= y1) V[(y - y0) * W + x - x0] = v; });
  let i = 0;
  return areaSum(W, x0, y0, x1, y1, () => V[i++]);
}

/** Summenbild über ein Rechteck der Karte: danach kostet die Summe eines Teilrechtecks nur einen Schritt */
type Area = (a: number, b: number, e: number, f: number) => number;
function areaSum(N: number, x0: number, y0: number, x1: number, y1: number, val: (x: number, y: number, k: number) => number): Area {
  const W = x1 - x0 + 2, H = y1 - y0 + 2;
  const S = new Float32Array(W * H);
  for (let y = y0; y <= y1; y++) {
    let row = 0;
    for (let x = x0; x <= x1; x++) {
      row += val(x, y, y * N + x);
      S[(y - y0 + 1) * W + (x - x0 + 1)] = S[(y - y0) * W + (x - x0 + 1)] + row;
    }
  }
  return (a, b, e, f) => {
    a = Math.max(a, x0); b = Math.max(b, y0); e = Math.min(e, x1); f = Math.min(f, y1);
    if (e < a || f < b) return 0;
    return S[(f - y0 + 1) * W + (e - x0 + 1)] - S[(b - y0) * W + (e - x0 + 1)] - S[(f - y0 + 1) * W + (a - x0)] + S[(b - y0) * W + (a - x0)];
  };
}

/** Schnelle Schätzung, wie viel Rohstoff um einen Platz liegt (Fischgründe, Wald, freie Weide) –
 *  Felder, die schon gleichartige Betriebe nutzen, zählen weniger. */
function resourceNear(g: Game, c: City, type: BuildingId): (x: number, y: number) => number {
  const d = BUILDINGS[type];
  const res = d.harvest!.res;
  const R = d.work ?? 4, N = g.size;
  const x0 = Math.max(0, c.box[0] - R - 1), y0 = Math.max(0, c.box[1] - R - 1);
  const x1 = Math.min(N - 1, c.box[2] + R + 1), y1 = Math.min(N - 1, c.box[3] + R + 1);
  // wie viele gleichartige Betriebe ein Feld schon mitnutzen
  const W = x1 - x0 + 1;
  const used = new Uint8Array(W * (y1 - y0 + 1));
  for (const o of g.buildings) {
    if (res === 'feld' || o.island !== c.island || BUILDINGS[o.type].harvest?.res !== res) continue; // (L4) Felder teilt sich niemand
    const od = BUILDINGS[o.type], r = od.work ?? 4;
    const ox = o.x + od.size / 2, oy = o.y + od.size / 2;
    for (let y = Math.max(y0, Math.floor(oy - r)); y <= Math.min(y1, Math.ceil(oy + r)); y++)
      for (let x = Math.max(x0, Math.floor(ox - r)); x <= Math.min(x1, Math.ceil(ox + r)); x++)
        if ((x + 0.5 - ox) ** 2 + (y + 0.5 - oy) ** 2 <= r * r) { const i = (y - y0) * W + x - x0; if (used[i] < 250) used[i]++; }
  }
  const sum = areaSum(N, x0, y0, x1, y1, (x, y, k) => {
    if (!g.resOk(res, k)) return 0;
    // (L4) Gras, auf dem schon eigene Tiere weiden, zählt für neue Felder nur halb
    const v = res === 'fisch' ? g.fishCap[k] : res === 'feld' && g.weideGenutzt(k) ? 0.5 : 1;
    return v / (1 + used[(y - y0) * W + x - x0]);
  });
  const half = d.size / 2;
  // (L4) Farmen und Weiden stellen sich dorthin, wo ihr Land gerade reicht, nicht mitten in die größte Wiese: Felder und
  // Weiden teilen sich kein Gras mehr, und das große Stück bleibt für die nächste Farm frei. genug = so viel freies Gras im
  // Quadrat genügt (Grundfläche und Bedarf; das Quadrat ist etwa doppelt so groß wie der Kreis), mehr zählt leicht dagegen.
  const flaeche = d.size * d.size;
  const genug = res === 'feld' ? flaeche + (feldBedarf(type) + 2) * 2.1 : res === 'weide' ? flaeche + ((d.harvest!.per / d.prod!.time) * WEIDE_NACH + 3) * 1.8 : Infinity;
  // Quadrat statt Kreis (etwas größer) – reicht, um die besten Plätze vorzuwählen
  return (x, y) => {
    const cx = x + half, cy = y + half;
    const v = sum(Math.ceil(cx - R - 0.5), Math.ceil(cy - R - 0.5), Math.floor(cx + R - 0.5), Math.floor(cy + R - 0.5));
    return (v > genug ? genug - (v - genug) * 0.2 : v) * 0.8;
  };
}

// ---------- Wege ----------

/** Wegaufwand für ein Feld: alter (noch nicht angeschlossener) Weg 1, freies Land 2, Wald 5, angelegtes Feld einer Farm 8 */
function stepCost(g: Game, k: number): number {
  if (g.feldVon[k]) return 8;
  return g.roads[k] ? 1 : g.tiles[k] === T.Wald ? 5 : 2;
}

/** Das Wegenetz des Kontors: alle eigenen Wegefelder, die über Wege am Kontor hängen, und die Knoten daran
 *  (Kontor und Marktplätze, die an diesem Netz hängen) */
function kernOf(g: Game, c: City): Kern {
  if (c.kern) return c.kern;
  // (KI4) gilt über mehrere Denkschritte, bis sich auf der Karte etwas ändert (buildVersion)
  const m = memo(g).kern, key = c.kontor.id, hit = m.get(key);
  if (!c.neu && hit && hit.v === g.buildVersion) return (c.kern = hit.kern);
  const N = g.size, roads = new Set<number>(), stack: number[] = [], hubs = new Set<number>([c.kontor.id]);
  const add = (k: number) => { if (g.roads[k] && g.own[k] === c.owner && !roads.has(k)) { roads.add(k); stack.push(k); } };
  // (L4) auch über die Marktplätze hinweg: Ein Weg, der erst an einem angeschlossenen Marktplatz beginnt, gehört dazu. Vorher
  // zählten nur Wege, die selbst am Kontor hängen – Marktplätze hinter einem anderen Marktplatz (in einer Stadt 6 von 12)
  // galten als nicht angeschlossen, und die KI baute dort trotz freier Wiesen nie eine Farm
  for (let neu: Building[] = [c.kontor]; neu.length;) {
    for (const m of neu) for (const [x, y] of g.ring(m)) if (g.inMap(x, y)) add(y * N + x);
    while (stack.length) {
      const k = stack.pop()!, x = k % N, y = (k / N) | 0;
      if (x > 0) add(k - 1);
      if (x < N - 1) add(k + 1);
      if (y > 0) add(k - N);
      if (y < N - 1) add(k + N);
    }
    neu = c.claim.filter((m) => !hubs.has(m.id) && touches(g, m, roads, hubs));
    for (const m of neu) hubs.add(m.id);
  }
  c.kern = { roads, hubs };
  if (!c.neu) m.set(key, { v: g.buildVersion, kern: c.kern });
  return c.kern;
}

/** (L4) Kontor und Marktplätze, die für die KI zusammenhängen (über Wege oder von Marktplatz zu Marktplatz) – Nummern der Gebäude */
export function angeschlossen(g: Game, p: Player, kontor: Building): Set<number> {
  return kernOf(g, survey(g, p, kontor, g.lagerOf(p.id, kontor.island)!)).hubs;
}

/** Grenzt das Gebäude an eines dieser Wegefelder oder an einen dieser Knoten? */
function touches(g: Game, b: Building, roads: Set<number>, hubs: Set<number>): boolean {
  const N = g.size;
  for (const [x, y] of g.ring(b)) {
    if (!g.inMap(x, y)) continue;
    const k = y * N + x;
    if ((g.roads[k] && roads.has(k)) || (g.occ[k] > 0 && hubs.has(g.occ[k]))) return true;
  }
  return false;
}

/** Hängt das Gebäude am Wegenetz des Kontors? */
function hooked(g: Game, c: City, b: Building): boolean {
  const kern = kernOf(g, c);
  return touches(g, b, kern.roads, kern.hubs);
}

/** Aufwand bis zum Wegenetz des Kontors für jedes Feld im eigenen Land (Suche mit Eimern, weil die
 *  Kosten kleine ganze Zahlen sind). 0 = Weg am Netz oder Kontor/angeschlossener Marktplatz selbst.
 *  grid = nur über Felder des Wegerasters (für Straßen zu neuen Wohnhäusern). */
function netOf(g: Game, p: Player, c: City, grid = false): Net {
  const hit = grid ? c.gridNet : c.net;
  if (hit) return hit;
  const [x0, y0, x1, y1] = c.box;
  const w = x1 - x0 + 1, h = y1 - y0 + 1, N = g.size;
  const cost = new Int32Array(w * h).fill(INF);
  const from = new Int32Array(w * h).fill(-1);
  const buckets: number[][] = [[]];
  const kern = kernOf(g, c);
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    const k = y * N + x;
    // Anschluss: Wege am Netz des Kontors oder Kontor/Marktplatz selbst (andere Netze zählen nicht)
    if ((g.roads[k] && kern.roads.has(k)) || (g.occ[k] > 0 && kern.hubs.has(g.occ[k]))) { const i = (y - y0) * w + x - x0; cost[i] = 0; buckets[0].push(i); }
  }
  for (let v = 0; v < buckets.length; v++) {
    const list = buckets[v];
    if (!list) continue;
    for (let q = 0; q < list.length; q++) {
      const i = list[q];
      if (cost[i] !== v) continue;
      const x = x0 + (i % w), y = y0 + ((i / w) | 0);
      for (let dir = 0; dir < 4; dir++) {
        const nx = x + (dir === 0 ? 1 : dir === 1 ? -1 : 0), ny = y + (dir === 2 ? 1 : dir === 3 ? -1 : 0);
        if (nx < x0 || ny < y0 || nx > x1 || ny > y1) continue;
        const nk = ny * N + nx, t = g.tiles[nk];
        if (g.own[nk] !== p.id || g.occ[nk] || t === T.Wasser || t === T.Berg) continue;
        if (grid && !g.roads[nk] && !onGrid(c, nx, ny)) continue;
        const ni = (ny - y0) * w + nx - x0, nv = v + stepCost(g, nk);
        if (nv < cost[ni]) { cost[ni] = nv; from[ni] = i; (buckets[nv] ??= []).push(ni); }
      }
    }
  }
  const net = { cost, from, x0, y0, w, h };
  if (grid) c.gridNet = net; else c.net = net;
  return net;
}

/** Günstigster Anschluss eines Bauplatzes: kleinster Aufwand rund um die Grundfläche */
function ringCost(net: Net, type: BuildingId, x: number, y: number): number {
  const s = BUILDINGS[type].size;
  let best = INF;
  const at = (tx: number, ty: number) => {
    const ix = tx - net.x0, iy = ty - net.y0;
    if (ix < 0 || iy < 0 || ix >= net.w || iy >= net.h) return;
    const v = net.cost[iy * net.w + ix];
    if (v < best) best = v;
  };
  for (let i = 0; i < s; i++) { at(x + i, y - 1); at(x + i, y + s); at(x - 1, y + i); at(x + s, y + i); }
  return best;
}

/** Anschlussstraße vom Gebäude (Betrieb oder Marktplatz) zum Wegenetz des Kontors bauen (über eigenes Land) */
function connect(g: Game, p: Player, c: City, b: Building, aktuell = false): boolean {
  if (!aktuell) dirty(c); // das neue Gebäude versperrt Felder: frisch rechnen
  if (hooked(g, c, b)) return true;
  const net = netOf(g, p, c);
  const s = BUILDINGS[b.type].size;
  let bi = -1, bv = INF;
  const at = (tx: number, ty: number) => {
    const ix = tx - net.x0, iy = ty - net.y0;
    if (ix < 0 || iy < 0 || ix >= net.w || iy >= net.h) return;
    const i = iy * net.w + ix;
    if (net.cost[i] < bv) { bv = net.cost[i]; bi = i; }
  };
  for (let i = 0; i < s; i++) { at(b.x + i, b.y - 1); at(b.x + i, b.y + s); at(b.x - 1, b.y + i); at(b.x + s, b.y + i); }
  if (bi < 0 || bv >= INF) return false;
  const cells: [number, number][] = [];
  for (let i = bi; i >= 0 && net.cost[i] > 0; i = net.from[i]) {
    const x = net.x0 + (i % net.w), y = net.y0 + ((i / net.w) | 0);
    if (!g.roads[y * g.size + x]) cells.push([x, y]);
  }
  if (!cells.length || cells.length * (BUILDINGS.weg.cost.taler ?? 0) > p.money) return false;
  const ok = g.placeRoads(cells, p.id) === cells.length;
  dirty(c);
  return ok;
}

/** Betriebe und Marktplätze, die nicht am Wegenetz des Kontors hängen (z. B. weil ein Weg fehlte oder
 *  der Marktplatz ein eigenes Netz hat), nachträglich anschließen – einen je Runde */
function relink(g: Game, p: Player, c: City): boolean {
  const retry = memo(g).retry;
  for (const o of [...c.prod, ...c.claim]) {
    if (o === c.kontor || g.time < (retry.get(o.id) ?? 0) || hooked(g, c, o)) continue;
    if (connect(g, p, c, o, true)) { retry.delete(o.id); return true; }
    // (KI4) hängt der Betrieb an einem Marktplatz mit eigenem Wegenetz, wird er versorgt – dann genügt ein Versuch alle 10 Minuten
    retry.set(o.id, g.time + (g.linked.has(o.id) ? 600 : 60));
  }
  return false;
}

/** Wie viele Felder der Grundfläche auf dem Wegeraster liegen (dort sollen später Straßen hin) */
function gridTiles(c: City, type: BuildingId, x: number, y: number): number {
  const s = BUILDINGS[type].size;
  let n = 0;
  for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) if (onGrid(c, x + i, y + j)) n++;
  return n;
}

/** Liegt das Feld auf dem Wegeraster (alle GRID Felder, am Kontor ausgerichtet)? */
function onGrid(c: City, x: number, y: number): boolean {
  return (((x - c.gx) % GRID) + GRID) % GRID === 0 || (((y - c.gy) % GRID) + GRID) % GRID === 0;
}

/** Gleich nach der Gründung: Wegeraster im Kern ums Kontor (12 Felder), auch durch Wald */
function coreRoads(g: Game, p: Player, c: City): boolean {
  const N = g.size;
  const cells: [number, number, number][] = [];
  const [x0, y0, x1, y1] = c.box;
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    const k = y * N + x, t = g.tiles[k];
    if (g.own[k] !== p.id || t === T.Wasser || t === T.Berg || g.occ[k] || g.roads[k] || !onGrid(c, x, y)) continue;
    const dd = Math.hypot(x + 0.5 - c.kx, y + 0.5 - c.ky);
    if (dd <= CORE) cells.push([x, y, dd]);
  }
  cells.sort((a, b) => a[2] - b[2]); // innen zuerst (falls das Geld nicht für alles reicht)
  return g.placeRoads(cells.map(([x, y]) => [x, y] as [number, number]), p.id) > 0;
}

/** Straße zum Bauplatz eines Wohnhauses: das Wegeraster vom angeschlossenen Netz bis an den Platz
 *  verlängern – höchstens 12 neue Felder (Wald nur, wenn es nicht anders geht) und nur mit genug
 *  Geld (über 2 500 Talern). So wächst das Netz Stück für Stück mit der Stadt (Wegefelder gestaffelt). */
function streetTo(g: Game, p: Player, c: City, site: { x: number; y: number }): boolean {
  const b = p.brain as Brain;
  if (p.money <= RESERVE || g.time < (b.wait?.raster ?? 0)) return false;
  const net = netOf(g, p, c, true);
  let bi = -1, bv = INF;
  for (let i = 0; i < 2; i++) for (const [tx, ty] of [[site.x + i, site.y - 1], [site.x + i, site.y + 2], [site.x - 1, site.y + i], [site.x + 2, site.y + i]]) {
    const ix = tx - net.x0, iy = ty - net.y0;
    if (ix < 0 || iy < 0 || ix >= net.w || iy >= net.h) continue;
    const k = iy * net.w + ix;
    if (net.cost[k] < bv) { bv = net.cost[k]; bi = k; }
  }
  const cells: [number, number][] = [];
  for (let i = bi; i >= 0 && bv < INF && net.cost[i] > 0; i = net.from[i]) {
    const x = net.x0 + (i % net.w), y = net.y0 + ((i / net.w) | 0);
    if (!g.roads[y * g.size + x]) cells.push([x, y]);
  }
  if (!cells.length || cells.length > 12) { (b.wait ??= {}).raster = g.time + 30; return false; }
  const ok = g.placeRoads(cells, p.id) > 0;
  dirty(c);
  return ok;
}

/** Restladung des Schiffs ins Kontor holen, sobald dort Platz ist */
function unloadRest(g: Game, p: Player, kontor: Building) {
  const b = p.brain as Brain;
  for (const s of g.ships) {
    // nicht das Schiff, das gerade für eine neue Insel beladen wird, und keine Schiffe auf Handelsroute
    if (s.owner !== p.id || s.path.length || s.id === b.erw?.ship || route(g, s) || handelsfahrt(g, s) || !s.slots.some((sl) => sl.g && sl.n > 0)) continue;
    if (g.shipDock(s) === kontor) g.unloadAll(s);
  }
}
