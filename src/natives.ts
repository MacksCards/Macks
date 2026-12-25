// Ureinwohner wie im Vorbild: Dörfer auf manchen Inseln, Tausch an der Häuptlingshütte, Fluch bei Angriff.
//
// Das Volk heißt Ilvari (frei erfunden, wie alle Dorfnamen). Je nach Weltgröße gibt es 1 bis 3 Dörfer auf mittleren
// bis großen Inseln – nie auf der Heimatinsel des Spielers und nie dort, wo sich ein Gegner zuerst niederlässt.
// Ein Dorf besteht aus der Häuptlingshütte nahe der Küste und 5 bis 8 Hütten um einen Dorfplatz. Das Land ringsum
// gehört dem Dorf (Game.own); daneben darf man siedeln.
//
// Tausch Ware gegen Ware, ohne Taler: Das Dorf wünscht Stoffe und Alkohol und gibt dafür 1,5 t einer Ware, die auf
// seiner Insel wächst. Vorrat und Bedarf sind begrenzt und füllen sich langsam. Getauscht wird mit einem Schiff vor
// der Häuptlingshütte, über ein eigenes Kontor auf derselben Insel oder auf einer Handelsroute (src/trade.ts).
//
// Die Ilvari greifen nie an. Stehen Soldaten im Dorf, gibt es eine Warnung. Ein Angriff des Spielers beendet den
// Handel mit allen Dörfern für immer und bringt einen Fluch (src/events.ts); wird ein Dorf zerstört, versiegt das
// Gold der Insel. Computergegner und Piraten lassen Dörfer in Ruhe (combat.atWar).
//
// Alle Zufallswerte kommen aus einem eigenen Zufallsgenerator der Welt-Nummer: Inseln, Schiffe und Gegner sind mit
// und ohne Dörfer genau gleich. Vorrat und Bedarf werden erst beim Nachsehen fortgeschrieben (keine Rechenzeit je
// Spielschritt). Zustand im Spielstand: SaveData.ext.natives.
import { startInseln, persoenlichkeit, zielInseln } from './ai';
import { BUILDINGS, GOOD, type BuildingId, type GoodId } from './data';
import { curse } from './events';
import { erkundet } from './erkunden';
import { DOCK_RANGE, HUMAN } from './game';
import type { Building, Game, Player, Ship } from './game';
import { trockeneFlaeche } from './landhoehe';
import type { GameSystem } from './systems';
import { T, groesseRang, rng, type Island, type Pflanze } from './world';

/** Name des Volks (erfunden) */
export const VOLK = 'Ilvari';
const DORFNAMEN = ['Olvenu', 'Sirumei', 'Tavorin', 'Elumara', 'Kaveshi', 'Norulai'];
/** Farbe ihres Gebiets auf den Karten und an der Grenze (Ocker – kein Gegner hat sie) */
const FARBE = 0xc98a3d;

/** für 1 t gewünschte Ware gibt es so viele Tonnen zurück */
export const KURS = 1.5;
/** Vorrat höchstens (t, bei voller Fruchtbarkeit) und Nachwachsen (t je Minute) */
export const VORRAT_MAX = 30;
export const VORRAT_JE_MIN = 2.4;
/** Bedarf höchstens (t je Ware) und Nachwachsen (t je Minute und Ware) */
export const BEDARF_MAX = 20;
export const BEDARF_JE_MIN = 1;
/** Umkreis des Dorfgebiets um Häuptlingshütte und Hütten (Felder) */
const GEBIET: Partial<Record<BuildingId, number>> = { haeuptling: 6, huette: 3 };
/** Dauer des Fluchs (Spielsekunden) */
export const FLUCH = 1200;
/** so weit sieht man das Dorf, wenn man es entdeckt */
const SICHT = 8;
const TAKT = 1;
/** eigene Nummern für Dorfgebäude: Die Nummern aller anderen Gebäude und Schiffe bleiben wie ohne Dörfer */
const NUMMERN_AB = 1_000_000;
/** so viele Kontor-Plätze müssen neben dem Dorf mindestens übrig bleiben */
const KONTOR_FREI = 6;

/** ein Dorf der Ureinwohner */
export interface NativeVillage {
  island: number;
  name: string;
  /** Spieler mit dem Kennzeichen natives */
  owner: number;
  /** Häuptlingshütte (Gebäude-id) */
  chief: number;
  /** Hütten (Gebäude-ids) */
  huts: number[];
  /** Mitte des Dorfplatzes */
  platz: [number, number];
  /** diese Waren wünschen sie */
  wants: GoodId[];
  /** diese Waren geben sie dafür */
  gives: GoodId[];
  /** nach einem Angriff des Spielers: nie wieder Handel mit ihm */
  hostile: boolean;
  /** der Spieler hat dieses Dorf selbst angegriffen (beim nächsten friedlichen Dorf wird wieder gefragt) */
  angegriffen?: boolean;
  /** Ergiebigkeit 0,4 … 1 (magere Insel = weniger Vorrat) */
  kraft: number;
  /** Vorrat der gegebenen Ware (t) */
  vorrat: number;
  /** offener Bedarf je gewünschter Ware (t) */
  bedarf: Partial<Record<GoodId, number>>;
  /** Spielzeit, zu der Vorrat und Bedarf zuletzt fortgeschrieben wurden */
  t: number;
  /** halbe Tonne, die das Dorf dem Spieler noch schuldet (0 oder 0,5) */
  rest: number;
  /** vom Spieler entdeckt */
  known: boolean;
  /** alle Hütten zerstört */
  weg?: boolean;
  /** Soldaten des Spielers im Dorf: zuletzt gesehen, zuletzt gewarnt (Spielzeit) */
  soldaten?: number;
  gewarnt?: number;
}

/** womit getauscht wird: Laderaum eines Schiffs am Dorf oder Lager eines eigenen Kontors auf der Insel */
export type Quelle = { art: 'schiff'; ship: Ship } | { art: 'kontor'; kontor: Building };

/** Tauschangebot an der Häuptlingshütte */
export interface NativeOffer {
  village: NativeVillage;
  /** für 1 t gewünschte Ware gibt es so viele Tonnen zurück */
  rate: number;
  /** kann jetzt getauscht werden (Schiff oder Kontor nahe genug)? */
  ok: boolean;
  /** warum nicht */
  reason?: string;
}

/** Angebot für eine gewünschte Ware */
export interface Wunsch {
  ware: GoodId;
  /** so viele Tonnen hast du davon hier */
  hast: number;
  /** so viele Tonnen nimmt das Dorf noch */
  bedarf: number;
  /** so viele Tonnen kannst du jetzt höchstens geben (0 = geht nicht, siehe grund) */
  max: number;
  grund?: string;
}

interface State {
  villages: NativeVillage[];
  t: number;
  kiT: number;
}
const states = new WeakMap<Game, State>();
const st = (g: Game): State => {
  let s = states.get(g);
  if (!s) { s = { villages: [], t: 0, kiT: 0 }; states.set(g, s); }
  return s;
};

// ---------- Nachsehen ----------

/** alle Dörfer (auch unentdeckte – die Oberfläche fragt vorher bekannt()) */
export function villages(g: Game): readonly NativeVillage[] { return st(g).villages; }

/** Dorf auf einer Insel (null = keins) */
export function village(g: Game, island: number): NativeVillage | null {
  return st(g).villages.find((v) => v.island === island && !v.weg) ?? null;
}

/** zu welchem Dorf ein Gebäude gehört (null = zu keinem) */
export function dorfVon(g: Game, b: Building): NativeVillage | null {
  if (!g.players[b.owner]?.natives) return null;
  return st(g).villages.find((v) => v.chief === b.id || v.huts.includes(b.id)) ?? null;
}

/** Kennt der Spieler das Dorf? (Insel erkundet oder Dorf gesehen) */
export function bekannt(g: Game, v: NativeVillage): boolean {
  return v.known || erkundet(g, v.island);
}

/** Dorf für den Spieler auf einer Insel – nur, wenn er es schon kennt (Inselkarte, Weltkarte) */
export function bekanntesDorf(g: Game, island: number): NativeVillage | null {
  const v = village(g, island);
  return v && bekannt(g, v) ? v : null;
}

/** Umkreis des Dorfgebiets um dieses Gebäude (0 = keins) */
export function dorfRadius(type: BuildingId): number { return GEBIET[type] ?? 0; }

/** Wer Land der Ureinwohner betritt: gehört das Feld einem Dorf? */
export function dorfLand(g: Game, k: number): boolean {
  const o = g.own[k];
  return o >= 0 && !!g.players[o]?.natives;
}

/** „🧵 Stoffe und 🍷 Alkohol“ */
export function warenText(l: readonly GoodId[]): string {
  const w = l.map((x) => `${GOOD[x].icon} ${GOOD[x].name}`);
  return w.length < 2 ? w.join('') : `${w.slice(0, -1).join(', ')} und ${w[w.length - 1]}`;
}

const inselName = (g: Game, id: number) => g.islands[id]?.name ?? 'der Insel';

/** Ort des Dorfs (Häuptlingshütte, sonst Dorfplatz) für Meldungen und Karten */
export function dorfOrt(g: Game, v: NativeVillage): { x: number; y: number } {
  const c = g.byId.get(v.chief);
  if (!c) return { x: v.platz[0], y: v.platz[1] };
  const [x, y] = g.center(c);
  return { x, y };
}

// ---------- Vorrat und Bedarf ----------

const vorratMax = (v: NativeVillage) => VORRAT_MAX * v.kraft;

/** Vorrat und Bedarf bis jetzt fortschreiben */
function fuellen(g: Game, v: NativeVillage) {
  const min = Math.max(0, g.time - v.t) / 60;
  v.t = g.time;
  if (!min) return;
  v.vorrat = Math.max(v.vorrat, Math.min(vorratMax(v), v.vorrat + VORRAT_JE_MIN * v.kraft * min));
  for (const w of v.wants) v.bedarf[w] = Math.min(BEDARF_MAX, (v.bedarf[w] ?? 0) + BEDARF_JE_MIN * min);
}

/** heutiger Vorrat: ganze Tonnen, Höchstmenge und Nachwachsen je Minute */
export function vorrat(g: Game, v: NativeVillage): { t: number; max: number; jeMin: number } {
  fuellen(g, v);
  return { t: Math.floor(v.vorrat + 1e-6), max: Math.floor(vorratMax(v)), jeMin: VORRAT_JE_MIN * v.kraft };
}

/** so viele ganze Tonnen einer gewünschten Ware nimmt das Dorf noch */
export function bedarf(g: Game, v: NativeVillage, ware: GoodId): number {
  fuellen(g, v);
  return v.wants.includes(ware) ? Math.floor((v.bedarf[ware] ?? 0) + 1e-6) : 0;
}

/** So viel gibt das Dorf für n Tonnen (ganze Tonnen; eine halbe wird für das nächste Mal gutgeschrieben) */
export function bekommt(v: NativeVillage, n: number): number {
  return Math.floor(v.rest + n * KURS + 1e-9);
}

// ---------- Womit getauscht wird ----------

/** Liegt das Schiff vor der Häuptlingshütte? */
export function amDorf(g: Game, s: Ship, v: NativeVillage): boolean {
  const c = g.byId.get(v.chief);
  if (!c || s.path.length) return false;
  const [x, y] = g.center(c);
  return Math.hypot(s.x - x, s.y - y) <= DOCK_RANGE + 1.5;
}

/** Dorf, vor dem das Schiff liegt (null = keins; für den Spieler nur bekannte) */
export function dorfAm(g: Game, s: Ship): NativeVillage | null {
  return st(g).villages.find((v) => !v.weg && amDorf(g, s, v) && (s.owner !== HUMAN || bekannt(g, v))) ?? null;
}

/** alle Möglichkeiten des Besitzers, mit diesem Dorf zu tauschen: Schiffe davor, eigenes Kontor auf der Insel */
export function quellen(g: Game, v: NativeVillage, owner = HUMAN): Quelle[] {
  const out: Quelle[] = [];
  for (const s of g.ships) if (s.owner === owner && amDorf(g, s, v)) out.push({ art: 'schiff', ship: s });
  const k = g.kontor(owner, v.island);
  if (k) out.push({ art: 'kontor', kontor: k });
  return out;
}

function menge(g: Game, q: Quelle, w: GoodId): number {
  if (q.art === 'schiff') return Math.floor(g.shipCargo(q.ship, w));
  return Math.floor(g.lagerOf(q.kontor.owner, q.kontor.island)?.[w] ?? 0);
}

/** Passen m Tonnen von „her“ hinein, nachdem n Tonnen von „hin“ weg sind? */
function passt(g: Game, q: Quelle, hin: GoodId, n: number, her: GoodId, m: number): boolean {
  if (q.art === 'kontor') {
    const l = g.lagerOf(q.kontor.owner, q.kontor.island);
    return !!l && l[her] + m <= g.capOf(q.kontor.owner, q.kontor.island) + 1e-9;
  }
  const probe = { slots: q.ship.slots.map((x) => ({ ...x })) } as Ship;
  g.shipTake(probe, hin, n);
  return g.shipAdd(probe, her, m) === m;
}

const minuten = (m: number) => (m <= 1 ? 'einer Minute' : `${Math.ceil(m)} Minuten`);

/** Wie viel von einer gewünschten Ware kann jetzt getauscht werden – und wenn nichts, warum nicht? */
export function wunsch(g: Game, v: NativeVillage, q: Quelle | null, ware: GoodId, owner = HUMAN): Wunsch {
  const b = bedarf(g, v, ware), da = vorrat(g, v), her = v.gives[0];
  const w: Wunsch = { ware, hast: q ? menge(g, q, ware) : 0, bedarf: b, max: 0 };
  const nein = (grund: string): Wunsch => ({ ...w, grund });
  if (v.weg) return nein('Dieses Dorf gibt es nicht mehr.');
  if (v.hostile && owner === HUMAN) return nein(`Die ${VOLK} handeln nie wieder mit dir.`);
  if (!v.wants.includes(ware)) return nein('Diese Ware wünschen sie nicht.');
  if (!q) return nein('Lege mit einem Schiff vor der Häuptlingshütte an oder baue ein Kontor auf dieser Insel.');
  if (b < 1) return nein(`Davon haben sie gerade genug – wieder in etwa ${minuten((1 - (v.bedarf[ware] ?? 0)) / BEDARF_JE_MIN)}.`);
  if (da.t < 1) return nein(`Ihr Vorrat ist leer. ${GOOD[her].name} gibt es wieder in etwa ${minuten((1 - v.vorrat) / da.jeMin)}.`);
  const ort = q.art === 'schiff' ? `an Bord der ${q.ship.name}` : 'im Kontor';
  if (w.hast < 1) return nein(`${GOOD[ware].name}: nichts ${ort}.`);
  let n = Math.min(w.hast, b);
  while (n > 0 && bekommt(v, n) > da.t) n--;
  if (!n) return nein(`Ihr Vorrat ist fast leer: ${GOOD[her].name} – bald wächst wieder etwas nach.`);
  const roh = n;
  while (n > 0 && !passt(g, q, ware, n, her, bekommt(v, n))) n--;
  if (!n && roh) return nein(q.art === 'schiff' ? `Kein Platz im Laderaum für ${GOOD[her].name} – lade erst etwas aus.` : `Das Lager ist voll: kein Platz für ${GOOD[her].name}.`);
  return { ...w, max: n };
}

export interface Tausch { ok: boolean; gegeben: number; bekommen: number; reason?: string }

/** n Tonnen einer gewünschten Ware tauschen (höchstens so viel, wie gerade geht) */
export function tauschen(g: Game, v: NativeVillage, q: Quelle, ware: GoodId, n: number): Tausch {
  const owner = q.art === 'schiff' ? q.ship.owner : q.kontor.owner;
  // Schiff weggefahren oder Kontor verloren, während das Fenster offen war
  const da = quellen(g, v, owner).some((x) => (x.art === 'schiff' ? q.art === 'schiff' && x.ship === q.ship : q.art === 'kontor' && x.kontor === q.kontor));
  const w = wunsch(g, v, da ? q : null, ware, owner);
  const t = Math.min(Math.floor(n), w.max);
  if (t < 1) return { ok: false, gegeben: 0, bekommen: 0, reason: w.grund ?? 'Nichts gewählt.' };
  const her = v.gives[0], m = bekommt(v, t);
  if (q.art === 'schiff') { g.shipTake(q.ship, ware, t); g.shipAdd(q.ship, her, m); }
  else { const l = g.lagerOf(owner, q.kontor.island)!; l[ware] -= t; l[her] += m; }
  v.bedarf[ware] = (v.bedarf[ware] ?? 0) - t;
  v.vorrat -= m;
  v.rest = v.rest + t * KURS - m;
  return { ok: true, gegeben: t, bekommen: m };
}

/** Tausch an einer Häuptlingshütte öffnen (null = kein Dorf oder dem Spieler noch unbekannt) */
export function open(g: Game, chief: Building): NativeOffer | null {
  const v = dorfVon(g, chief);
  if (!v || v.weg || !bekannt(g, v)) return null;
  const qs = quellen(g, v);
  if (v.hostile) return { village: v, rate: KURS, ok: false, reason: `Die ${VOLK} handeln nie wieder mit dir.` };
  if (!qs.length) return { village: v, rate: KURS, ok: false, reason: 'Zum Tauschen lege mit einem Schiff vor der Häuptlingshütte an – oder baue ein Kontor auf dieser Insel.' };
  return { village: v, rate: KURS, ok: true };
}

// ---------- Angriff ----------

/** Sind die Ureinwohner nach einem Angriff des Spielers verfeindet? */
export function verfeindet(g: Game): boolean { return st(g).villages.some((v) => v.hostile); }

/** Muss vor einem Angriff auf das Dorf dieser Insel gefragt werden? Je Dorf einmal: solange es der Spieler noch nicht
 *  angegriffen hat – auch wenn die anderen Dörfer schon verfeindet sind (das Gold geht je Insel einzeln verloren). */
export function angriffFragen(g: Game, island: number): boolean {
  const v = village(g, island);
  return v ? !v.angegriffen : !verfeindet(g);
}

/** Folgen eines Angriffs in einfachen Worten (Rückfrage vor dem Angriff); island = Insel des angegriffenen Dorfs.
 *  Das Gold steht nur da, wo es auch welches gibt; Handel und Fluch nur, solange sie noch nicht verloren bzw. da sind. */
export function angriffsFolgen(g: Game, island: number): string {
  const gold = g.islands[island]?.gold ? 'Zerstörst du das Dorf, versiegt das Gold dieser Insel. ' : '';
  if (verfeindet(g)) return `${gold ? `<b>${gold.trim()}</b> ` : ''}Dieses Dorf hast du noch nicht angegriffen. Die ${VOLK} handeln schon nicht mehr mit dir, aber sie leben hier in Frieden. Zerstörte Hütten kommen nicht wieder.`;
  return `<b>Kein Dorf der ${VOLK} handelt je wieder mit dir.</b> Etwa 20 Minuten liegt ein Fluch über deinen Inseln${g.opts.ereignisse === 'aus' ? '' : ': Feuer, Pest und Dürre kommen dann öfter'}. ${gold}Das lässt sich nicht rückgängig machen.`;
}

/** Ein Dorfgebäude wird getroffen (combat.ts, vor dem Schaden). false = kein Schaden (nur der Spieler kann Dörfer angreifen) */
export function dorfGetroffen(g: Game, b: Building, from: number): boolean {
  if (from !== HUMAN) return false;
  const v = dorfVon(g, b);
  if (v) v.angegriffen = true;
  if (!v || v.hostile) return true;
  for (const o of st(g).villages) o.hostile = true;
  curse(g, HUMAN, FLUCH);
  g.ev.message(`🪶 Du greifst das Dorf ${v.name} an! Die ${VOLK} handeln nie wieder mit dir. Ein Fluch liegt etwa 20 Minuten über deinen Inseln.`, 'bad', dorfOrt(g, v));
  return true;
}

/** Ein Dorfgebäude wurde zerstört (combat.ts) */
export function dorfZerstoert(g: Game, b: Building) {
  const v = st(g).villages.find((x) => x.chief === b.id || x.huts.includes(b.id));
  if (!v || v.weg) return;
  if ([v.chief, ...v.huts].some((id) => g.byId.has(id))) return;
  v.weg = true;
  const isl = g.islands[v.island];
  const gold = !!isl?.gold;
  if (isl) isl.gold = 0;
  // laufende Goldminen stehen sofort still (wie beim erschöpften Erz) – sonst förderten sie bis zum nächsten Bau weiter
  for (const o of g.buildings) if (o.island === v.island && BUILDINGS[o.type].deposit === 'gold') o.eff = 0;
  g.ev.message(`🪶 Das Dorf ${v.name} ist zerstört.${gold ? ` Das Gold auf ${inselName(g, v.island)} ist versiegt.` : ' Das Land ist verlassen.'}`, 'bad', { x: v.platz[0], y: v.platz[1] });
}

// ---------- Takt ----------

function tick(g: Game, dt: number) {
  const s = st(g);
  if (!s.villages.length) return;
  s.t += dt;
  if (s.t < TAKT) return;
  s.t = 0;
  for (const v of s.villages) {
    if (v.weg) continue;
    if (!v.known) {
      const c = g.byId.get(v.chief);
      if (!erkundet(g, v.island) && !(c && g.seen[g.idx(c.x, c.y)])) continue;
      entdecken(g, v);
    }
    if (!v.hostile) soldatenWarnung(g, v);
  }
  if (g.time >= s.kiT) { s.kiT = g.time + 60; for (const v of s.villages) if (!v.weg) kiTausch(g, v); }
}

/** Der Spieler findet das Dorf: Umgebung aufdecken, einmal melden */
function entdecken(g: Game, v: NativeVillage) {
  v.known = true;
  g.reveal(v.platz[0], v.platz[1], SICHT);
  const o = dorfOrt(g, v);
  g.reveal(o.x, o.y, SICHT - 2);
  if (v.hostile) return;
  g.ev.message(`🪶 Auf ${inselName(g, v.island)} leben Ureinwohner: das Dorf ${v.name} der ${VOLK}. Sie wünschen ${warenText(v.wants)} und geben dafür ${warenText(v.gives)}.`, 'good', o);
}

/** Soldaten des Spielers auf Dorfland: eine deutliche Warnung (erst wieder, wenn sie eine Weile fort waren) */
function soldatenWarnung(g: Game, v: NativeVillage) {
  const da = g.units.some((u) => u.owner === HUMAN && u.ship === undefined && g.own[g.idx(Math.floor(u.x), Math.floor(u.y))] === v.owner && g.islandOf[g.idx(Math.floor(u.x), Math.floor(u.y))] === v.island);
  if (!da) return;
  const neu = g.time - (v.soldaten ?? -1e9) > 60 && g.time - (v.gewarnt ?? -1e9) > 300;
  v.soldaten = g.time;
  if (!neu) return;
  v.gewarnt = g.time;
  g.ev.message(`⚠️ Nicht angreifen! Sonst verlierst du den Handel der ${VOLK} für immer. Deine Soldaten stehen im Dorf ${v.name} – ziehe sie besser ab.`, 'bad', dorfOrt(g, v));
}

/** Stehen gerade Soldaten des Spielers in einem friedlichen Dorf dieser Insel? (so lange bleibt die Warnung stehen) */
export function soldatenImDorf(g: Game, island: number): boolean {
  const v = village(g, island);
  return !!v && !v.hostile && g.time - (v.soldaten ?? -1e9) < 5;
}

/** Händler unter den Computergegnern mit einem Kontor auf der Dorfinsel tauschen, was sie übrig haben */
function kiTausch(g: Game, v: NativeVillage) {
  for (const p of g.players) {
    if (!p.ai || p.defeated || p.pirate || p.trader || p.natives || persoenlichkeit(p).id !== 'haendler') continue;
    const k = g.kontor(p.id, v.island);
    const l = k && g.lagerOf(p.id, v.island);
    if (!k || !l || l[v.gives[0]] > g.capOf(p.id, v.island) * 0.5) continue;
    for (const w of v.wants) {
      const ueber = Math.floor(l[w] - g.capOf(p.id, v.island) * 0.4);
      if (ueber >= 1) { tauschen(g, v, { art: 'kontor', kontor: k }, w, Math.min(2, ueber)); break; }
    }
  }
}

// ---------- Dörfer anlegen ----------

/** So viele Dörfer gibt es in einer Welt dieser Größe */
export function dorfZahl(size: number): number { return size >= 448 ? 3 : size >= 384 ? 2 : 1; }

/** Was das Dorf gibt: die Ware, die auf der Insel am besten wächst (Norden Tabakwaren, Süden Gewürze oder Kakao) */
export function gabe(isl: Island): { ware: GoodId; kraft: number } {
  const wahl: [Pflanze, GoodId][] = isl.klima === 'nord' ? [['tabak', 'tabakwaren']] : [['gewuerze', 'gewuerze'], ['kakao', 'kakao']];
  let best = wahl[0], v = isl.frucht[best[0]] ?? 0;
  for (const w of wahl) if ((isl.frucht[w[0]] ?? 0) > v) { best = w; v = isl.frucht[w[0]] ?? 0; }
  return { ware: best[1], kraft: v >= 100 ? 1 : v > 0 ? 0.6 : 0.4 };
}

interface Plan { isl: Island; chief: [number, number]; huts: [number, number][]; platz: [number, number] }

/** Dörfer einer neuen Welt (oder eines alten Spielstands: nur unentdeckte, unbesiedelte Inseln) planen und bauen */
function anlegen(g: Game) {
  const s = st(g);
  if (g.opts.ureinwohner === false) return;
  const r = rng(g.seed * 31 + 0x51f4);
  const tabu = new Set<number>([...startInseln(g), ...zielInseln(g)]);
  for (const b of g.buildings) tabu.add(b.island);
  for (const u of g.units) if (u.ship === undefined) tabu.add(g.islandOf[g.idx(Math.floor(u.x), Math.floor(u.y))]);
  const alt = g.geladen;
  // Insel wählen: jede passende einmal gewichtet auslosen, die besten zuerst (Los hängt nur an der Welt-Nummer)
  const lose = g.islands.map((isl) => {
    const los = r(), kr = gabe(isl).kraft;
    return { isl, v: los * (0.35 + kr * 0.65) + (isl.gold ? 0.25 : 0) };
  }).filter(({ isl }) => groesseRang(isl.groesse) >= 3 && !isl.heimat && !tabu.has(isl.id) && !(alt && g.islandSeen(isl.id)))
    .sort((a, b) => b.v - a.v);
  const plaene: Plan[] = [];
  const n = dorfZahl(g.size);
  for (const { isl } of lose) {
    if (plaene.length >= n) break;
    const p = planDorf(g, isl, r);
    if (p) plaene.push(p);
  }
  if (!plaene.length) return;
  const owner = g.players.length;
  const pl: Player = { id: owner, name: 'Ureinwohner', color: FARBE, ai: false, money: 0, natives: true };
  g.players.push(pl);
  const nr = g.nextId;
  g.nextId = Math.max(NUMMERN_AB, nr);
  g.einmalNeu(() => {
    plaene.forEach((p, i) => {
      dorfplatz(g, p);
      const chief = g.placeNeutral('haeuptling', p.chief[0], p.chief[1], owner);
      if (!chief) return;
      const huts = p.huts.map(([x, y]) => g.placeNeutral('huette', x, y, owner)).filter((b): b is Building => !!b);
      const { ware, kraft } = gabe(p.isl);
      const wants: GoodId[] = ['stoff', 'alkohol'];
      s.villages.push({
        island: p.isl.id, name: DORFNAMEN[(g.seed + i) % DORFNAMEN.length], owner, chief: chief.id, huts: huts.map((b) => b.id), platz: p.platz,
        wants, gives: [ware], hostile: false, kraft, vorrat: Math.floor(VORRAT_MAX * kraft * 0.7), bedarf: { stoff: 15, alkohol: 15 },
        t: g.time, rest: 0, known: false,
      });
    });
  });
  if (nr < NUMMERN_AB) g.nextId = nr;
}

/** Dorfplatz und das Land dicht um die Hütten frei von Bäumen (sonst verschwinden sie im Wald) */
function dorfplatz(g: Game, p: Plan) {
  const [px, py] = p.platz, R = 8;
  // Kreise: Dorfplatz, Häuptlingshütte mit Vorplatz und Weg zum Strand, jede Hütte
  const kreise: [number, number, number][] = [[px, py, 2.6], [p.chief[0] + 1, p.chief[1] + 1, 3.6], ...p.huts.map(([x, y]): [number, number, number] => [x + 0.5, y + 0.5, 2.1])];
  for (let y = Math.floor(py) - R; y <= py + R; y++) for (let x = Math.floor(px) - R; x <= px + R; x++) {
    if (!g.inMap(x, y) || !kreise.some(([kx, ky, r]) => Math.hypot(x + 0.5 - kx, y + 0.5 - ky) <= r)) continue;
    const k = g.idx(x, y);
    if (g.tiles[k] === T.Wald) { g.tiles[k] = T.Gras; g.trees[k] = 0; g.wild[k] = 0; g.weide[k] = 1; }
  }
}

/** freies, flaches, trockenes Land für ein Dorfgebäude (auch fürs Piratennest) */
export function baugrund(g: Game, isl: number, x: number, y: number, s: number): boolean {
  for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) {
    if (!g.inMap(x + i, y + j)) return false;
    const k = g.idx(x + i, y + j), t = g.tiles[k];
    if (t === T.Wasser || t === T.Berg || g.islandOf[k] !== isl || g.occ[k] || g.roads[k] || g.own[k] >= 0 || g.steil(k)) return false;
  }
  return trockeneFlaeche(g, x, y, s);
}

/** Land des geplanten Dorfs als Kreise */
function dorfKreise(chief: [number, number], huts: [number, number][]): [number, number, number][] {
  const m = BUILDINGS.haeuptling.size / 2;
  return [[chief[0] + m, chief[1] + m, GEBIET.haeuptling!], ...huts.map(([x, y]): [number, number, number] => [x + 0.5, y + 0.5, GEBIET.huette!])];
}

/** Platz für ein ganzes Dorf auf der Insel suchen (null = hier passt keins, ohne die Insel zu verbauen) */
function planDorf(g: Game, isl: Island, r: () => number): Plan | null {
  const N = g.size, meer = g.seaLabel(), start = g.starts[0];
  const offen = meer[g.idx(Math.floor(start[0]), Math.floor(start[1]))];
  const cs = BUILDINGS.haeuptling.size;
  /** Anlegeplatz wie trade.dockAt: offenes Meer, höchstens DOCK_RANGE − 0,5 von der Hütte */
  const anleger = (cx: number, cy: number): [number, number] | null => {
    let best: [number, number] | null = null, bd = 1e9;
    const R = Math.ceil(DOCK_RANGE);
    for (let y = Math.floor(cy) - R; y <= Math.floor(cy) + R; y++) for (let x = Math.floor(cx) - R; x <= Math.floor(cx) + R; x++) {
      if (!g.inMap(x, y) || meer[y * N + x] !== offen) continue;
      const d = Math.hypot(x + 0.5 - cx, y + 0.5 - cy);
      if (d > 3.8 || d >= bd) continue;
      let w = 0;
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(x + i, y + j) && g.isWater(g.idx(x + i, y + j))) w++;
      if (w >= 7) { bd = d; best = [x + 0.5, y + 0.5]; }
    }
    return best;
  };
  const flach = (x: number, y: number) => { if (!g.inMap(x, y)) return false; const k = y * N + x, t = g.tiles[k]; return t !== T.Wasser && t !== T.Berg && g.islandOf[k] === isl.id && !g.steil(k); };
  // Kandidaten: Häuptlingshütte an der Küste, Dorfplatz dahinter im Land
  const cand: { chief: [number, number]; platz: [number, number]; dir: number; v: number }[] = [];
  for (let y = isl.y0; y <= isl.y1 - 1; y++) for (let x = isl.x0; x <= isl.x1 - 1; x++) {
    const los = r();
    if (!flach(x, y) || !flach(x + 1, y + 1)) continue;
    // schnelle Vorauswahl: Wasser in der Nähe
    if (flach(x - 3, y) && flach(x + 4, y) && flach(x, y - 3) && flach(x, y + 4)) continue;
    const cx = x + cs / 2, cy = y + cs / 2;
    const at = anleger(cx, cy);
    if (!at) continue;
    const l = Math.hypot(cx - at[0], cy - at[1]) || 1;
    const px = cx + ((cx - at[0]) / l) * 4.6, py = cy + ((cy - at[1]) / l) * 4.6;
    let gut = 0, alle = 0;
    for (let j = -5; j <= 5; j++) for (let i = -5; i <= 5; i++) if (i * i + j * j <= 27) { alle++; if (flach(Math.floor(px) + i, Math.floor(py) + j)) gut++; }
    if (gut < alle * 0.86) continue;
    cand.push({ chief: [x, y], platz: [px, py], dir: Math.atan2(cy - py, cx - px), v: gut / alle + los * 0.12 });
  }
  cand.sort((a, b) => b.v - a.v);
  let versuche = 0;
  for (const c of cand) {
    if (!baugrund(g, isl.id, c.chief[0], c.chief[1], cs)) continue;
    const ziel = 5 + Math.floor(r() * 4); // 5 bis 8 Hütten
    const huts: [number, number][] = [];
    const frei = (x: number, y: number) => !(x >= c.chief[0] - 1 && x <= c.chief[0] + cs && y >= c.chief[1] - 1 && y <= c.chief[1] + cs)
      && huts.every(([hx, hy]) => Math.max(Math.abs(hx - x), Math.abs(hy - y)) >= 2);
    // rund um den Platz, zur Häuptlingshütte hin offen; leicht unregelmäßig
    const spanne = Math.PI * 2 - 1.5;
    for (let i = 0; i < ziel; i++) {
      const a0 = c.dir + 0.75 + (spanne * (i + 0.5)) / ziel;
      for (const rr of [3.4 + r() * 0.8, 4.1, 3.2, 4.7]) {
        const a = a0 + (r() - 0.5) * 0.25;
        const x = Math.floor(c.platz[0] + Math.cos(a) * rr), y = Math.floor(c.platz[1] + Math.sin(a) * rr);
        if (frei(x, y) && baugrund(g, isl.id, x, y, 1)) { huts.push([x, y]); break; }
      }
    }
    if (huts.length >= 5 && bleibtBesiedelbar(g, isl, dorfKreise(c.chief, huts))) return { isl, chief: c.chief, huts, platz: c.platz };
    if (++versuche >= 12) break;
  }
  return null;
}

/**
 * Bleibt die Insel neben dem Dorf (oder dem Piratennest) eine richtige Siedlungsinsel? kreise = belegtes Land (Mitte, Umkreis). Das freie Land darf nicht zerfallen (größtes
 * zusammenhängendes Stück mindestens 85 % des Rests und drei Viertel der Insel), und es müssen genug Plätze für
 * ein Kontor mit viel Land ringsum übrig bleiben.
 */
export function bleibtBesiedelbar(g: Game, isl: Island, kreise: [number, number, number][]): boolean {
  const N = g.size, bx = isl.x0, by = isl.y0, w = isl.x1 - bx + 1, h = isl.y1 - by + 1;
  const dorf = (x: number, y: number) => kreise.some(([kx, ky, r]) => (x + 0.5 - kx) ** 2 + (y + 0.5 - ky) ** 2 <= r * r);
  const frei = new Uint8Array(w * h);
  let vorher = 0, rest = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = (by + y) * N + bx + x, t = g.tiles[k];
    if (g.islandOf[k] !== isl.id || t === T.Wasser || t === T.Berg) continue;
    vorher++;
    if (!dorf(bx + x, by + y)) { frei[y * w + x] = 1; rest++; }
  }
  // größtes zusammenhängendes Stück freies Land
  const lab = new Int32Array(w * h);
  let nr = 0, gr = 0, grNr = 0;
  for (let i = 0; i < w * h; i++) {
    if (!frei[i] || lab[i]) continue;
    const q = [i]; lab[i] = ++nr;
    for (let e = 0; e < q.length; e++) {
      const a = q[e], x = a % w;
      for (const b of [x ? a - 1 : -1, x < w - 1 ? a + 1 : -1, a - w, a + w]) if (b >= 0 && b < w * h && frei[b] && !lab[b]) { lab[b] = nr; q.push(b); }
    }
    if (q.length > gr) { gr = q.length; grNr = nr; }
  }
  if (gr < rest * 0.85 || gr < vorher * 0.75) return false;
  // Kontor-Plätze: 3 × 3 trockenes Land am Meer, mindestens 200 freie Felder im Umkreis von 12
  const s = BUILDINGS.kontor.size;
  let plaetze = 0;
  for (let y = 0; y <= h - s; y++) for (let x = 0; x <= w - s; x++) {
    let ok = true, wasser = 0;
    for (let j = 0; j < s && ok; j++) for (let i = 0; i < s; i++) if (lab[(y + j) * w + x + i] !== grNr) { ok = false; break; }
    if (!ok) continue;
    for (let i = 0; i < s; i++) {
      for (const [ax, ay] of [[x + i, y - 1], [x + i, y + s], [x - 1, y + i], [x + s, y + i]]) if (g.tile(bx + ax, by + ay) === T.Wasser) wasser++;
    }
    if (wasser < 2 || !trockeneFlaeche(g, bx + x, by + y, s)) continue;
    let land = 0;
    for (let j = -12; j <= 12; j++) for (let i = -12; i <= 12; i++) {
      const xx = x + 1 + i, yy = y + 1 + j;
      if (i * i + j * j <= 144 && xx >= 0 && yy >= 0 && xx < w && yy < h && frei[yy * w + xx]) land++;
    }
    if (land >= 200 && ++plaetze >= KONTOR_FREI) return true;
  }
  return false;
}

// ---------- Spielstand ----------

/** Eintrag in der Liste der Spielteile (src/systems.ts) */
export const system: GameSystem = {
  id: 'natives',
  tick,
  bereit: (): readonly BuildingId[] => ['huette', 'haeuptling'],
  save: (g) => ({ v: 1, villages: st(g).villages }),
  load: (g, data) => {
    const s: State = { villages: [], t: 0, kiT: 0 };
    states.set(g, s);
    const d = data as { v?: number; villages?: NativeVillage[] } | undefined;
    if (d && Array.isArray(d.villages)) {
      s.villages = d.villages.filter((v) => g.islands[v.island] && g.players[v.owner]?.natives);
      return;
    }
    // neues Spiel oder Spielstand von vor den Ureinwohnern: Dörfer einmal anlegen (auch „keine“ wird gespeichert)
    anlegen(g);
  },
};
