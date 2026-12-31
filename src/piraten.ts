// Piratennest wie im Vorbild (Paket M2): Die Piraten wohnen auf einer kleinen, abgelegenen Insel.
//
// Das Nest steht von Anfang an da (nie auf der Heimatinsel des Spielers, nie dort, wo sich ein Gegner zuerst
// niederlässt, nie auf einer Insel der Ureinwohner); entdeckt wird es erst, wenn ein Schiff nahe genug kommt. Es
// besteht aus dem Piratenkontor an der Küste, zwei Türmen mit Kanonen und einigen Hütten. Daneben darf man siedeln.
//
// Piratenschiffe laufen von hier aus, kreuzen etwa acht Minuten und kehren zurück (Beute abladen, ausbessern). Ein
// versenktes Schiff wird nach einer Weile ersetzt – solange das Nest steht. Fällt das Piratenkontor, kommen keine neuen
// Piraten mehr, und es gibt Beute.
//
// Verhandeln: Ein unbewaffnetes Schiff (oder eins mit weißer Flagge) vor dem Nest lassen sie in Ruhe. Dort kann man
// Schutz kaufen, Nahrung bringen oder sie gegen einen Computergegner schicken. Wer auf ihrer Insel siedelt, kann sich
// nicht freikaufen. Wer sie angreift, verliert den Schutz.
//
// Der Platz des Nests kommt aus einem eigenen Zufallsgenerator der Welt-Nummer: Alles andere in der Welt bleibt gleich.
// Alte Spielstände bekommen ein Nest nur auf einer unentdeckten, unbesiedelten Insel; gibt es keine, tauchen die Piraten
// auf wie früher. Zustand im Spielstand: SaveData.ext.piraten. Der Kampf selbst steht in combat.ts.
import { startInseln, zielInseln } from './ai';
import { buyProtection, ensurePirates, pirates, protectionPrice, whiteFlag } from './combat';
import { BUILDINGS, GOOD, PRICES, type BuildingId, type GoodId } from './data';
import { erkundet } from './erkunden';
import { DOCK_RANGE, HUMAN } from './game';
import type { Building, Check, Game, Ship } from './game';
import { baugrund, bleibtBesiedelbar, villages } from './natives';
import { book } from './stats';
import type { GameSystem } from './systems';
import { T, groesseRang, rng, type Island } from './world';

/** Umkreis des Piratenlands um die Gebäude des Nests (Felder) */
const GEBIET: Partial<Record<BuildingId, number>> = { piratennest: 5, piratenturm: 2, piratenhuette: 2.5 };
/** eigene Nummern für die Gebäude des Nests: alle anderen Nummern bleiben, wie sie ohne Nest wären */
const NUMMERN_AB = 2_000_000;
const TAKT = 1;
/** Schutz: so lange lassen sie dich nach dem Kauf in Ruhe (Spielsekunden) */
export const SCHUTZ = 1200;
/** Nahrung statt Geld: so viele Tonnen für so viel Ruhe */
export const FUTTER_T = 20;
export const FUTTER = 600;
/** höchstens so viel Ruhe im Voraus */
export const SCHUTZ_MAX = 2400;
/** so lange jagen sie die Schiffe eines Gegners */
export const HEUER = 900;
/** nach einem Angriff auf das Nest verhandeln sie so lange nicht */
export const GROLL = 600;
/** so nah am Nest lassen sie ein unbewaffnetes Schiff in Ruhe */
export const RUHE = 14;
/** eine Kreuzfahrt dauert so lange, danach geht es heim; so lange liegen sie im Hafen */
const FAHRT = 480, HAFEN = 60;
/** so viel Beute lagert höchstens im Nest (t), dazu der Grundstock */
const BEUTE_MAX = 60;
const GRUNDSTOCK: Partial<Record<GoodId, number>> = { alkohol: 12, tabakwaren: 8, gewuerze: 10, stoff: 10 };
/** Taler im Piratenkontor */
export const SCHATZ = 3000;

export interface Nest {
  island: number;
  owner: number;
  /** Piratenkontor (Gebäude-id) */
  haupt: number;
  tuerme: number[];
  huetten: number[];
  /** Ankerplatz der Piratenschiffe */
  anker: [number, number];
  /** vom Spieler entdeckt */
  known: boolean;
  /** Piratenkontor zerstört */
  weg?: boolean;
  /** geraubte Waren im Nest (t) */
  beute: Partial<Record<GoodId, number>>;
  /** letzter Angriff des Spielers auf das Nest (Spielzeit) */
  angriff?: number;
  /** der Spieler siedelt auf der Insel (schon gemeldet) */
  siedler?: boolean;
}

/** Fahrt eines Piratenschiffs: draußen bis zur Zeit bis, dann heim; im Hafen bis zur Zeit bis */
export interface Fahrt { phase: 'see' | 'heim' | 'hafen'; bis: number; beute?: Partial<Record<GoodId, number>> }

interface State {
  nest: Nest | null;
  /** vom Spieler gegen einen Gegner geschickt */
  heuer: { ziel: number; bis: number } | null;
  fahrten: Record<string, Fahrt>;
  t: number;
  /** nur zur Laufzeit: Jagd im Auftrag je Piratenschiff, Plätze zum Lauern je Kontor */
  jagd: Map<number, Jagd>;
  lauer: Map<number, [number, number][]>;
}
const states = new WeakMap<Game, State>();
const leer = (): State => ({ nest: null, heuer: null, fahrten: {}, t: 0, jagd: new Map(), lauer: new Map() });
function st(g: Game): State {
  let s = states.get(g);
  if (!s) { s = leer(); states.set(g, s); }
  return s;
}

// ---------- Nachsehen ----------

/** das Nest, solange es steht (null = zerstört oder keins in dieser Welt) */
export function nest(g: Game): Nest | null { const n = st(g).nest; return n && !n.weg ? n : null; }

/** Ist das Nest dieser Welt zerstört? (dann kommen keine neuen Piraten) */
export function nestWeg(g: Game): boolean { return !!st(g).nest?.weg; }
/** Ist noch ein Piratenschiff unterwegs? (es überfällt auch nach dem Fall des Nests weiter, bis es versenkt ist) */
export function piratenAufSee(g: Game): boolean { return g.ships.some((s) => !!g.players[s.owner]?.pirate); }

/** Kennt der Spieler das Nest? */
export function bekanntesNest(g: Game, island?: number): Nest | null {
  const n = nest(g);
  return n && n.known && (island === undefined || n.island === island) ? n : null;
}

export const NEST_BAUTEN: readonly BuildingId[] = ['piratennest', 'piratenturm', 'piratenhuette'];
/** Gebäude der Piraten? */
export function nestBau(type: BuildingId): boolean { return GEBIET[type] !== undefined; }
/** Umkreis des Piratenlands um dieses Gebäude (0 = keins) */
export function nestRadius(type: BuildingId): number { return GEBIET[type] ?? 0; }

export function nestOrt(g: Game, n: Nest): { x: number; y: number } {
  const b = g.byId.get(n.haupt);
  if (!b) return { x: n.anker[0], y: n.anker[1] };
  const [x, y] = g.center(b);
  return { x, y };
}

const inselName = (g: Game, id: number) => g.islands[id]?.name ?? 'der Insel';
/** Restzeit in Worten, auf volle Minuten aufgerundet (winzige Rechenreste zählen nicht: 30 Minuten sind 30, nicht 31) */
export const minuten = (s: number) => { const m = Math.max(1, Math.ceil(s / 60 - 1e-6)); return m === 1 ? '1 Minute' : `${m} Minuten`; };

/** Liegt das Schiff vor dem Piratenkontor? */
export function amNest(g: Game, s: Ship): boolean {
  const n = nest(g);
  if (!n || s.path.length) return false;
  const o = nestOrt(g, n);
  return Math.hypot(s.x - o.x, s.y - o.y) <= DOCK_RANGE + 1.5;
}

/** Unterhändler: ein Schiff des Spielers ohne Kanonen und ohne Soldaten nahe am Nest – die Piraten lassen es herankommen */
export function nestRuhe(g: Game, s: Ship): boolean {
  if (s.owner !== HUMAN || (s.guns ?? 0) > 0 || s.troops?.length) return false;
  const n = nest(g);
  return !!n && Math.hypot(s.x - n.anker[0], s.y - n.anker[1]) <= RUHE;
}

/** Siedelt der Spieler auf der Pirateninsel? */
export function siedeltBeiPiraten(g: Game): boolean {
  const n = nest(g);
  return !!n && g.buildings.some((b) => b.owner === HUMAN && b.island === n.island);
}

/** Gegen wen die Piraten gerade geschickt sind (null = niemand) */
export function heuer(g: Game): { ziel: number; bis: number } | null {
  const h = st(g).heuer;
  return h && h.bis > g.time && !g.players[h.ziel]?.defeated ? h : null;
}

/** Fahren überhaupt schon Piratenschiffe (oder bald)? Vorher gibt es nichts zu verhandeln */
function unterwegs(g: Game): Check {
  const pir = pirates(g);
  if (g.ships.some((s) => s.owner === pir?.id) || g.time > 1800) return { ok: true };
  return { ok: false, reason: `Noch ist ihr Schiff nicht seetüchtig. Komm in etwa ${minuten(1800 - g.time)} wieder – bis dahin überfallen sie niemanden.` };
}

/** Lassen die Piraten gerade mit sich reden? (Schiff vor dem Nest, keine Kanonen oder weiße Flagge, nicht verfeindet) */
export function verhandeln(g: Game, s: Ship): Check {
  const n = nest(g);
  if (!n) return { ok: false, reason: 'Das Piratennest gibt es nicht mehr.' };
  if (s.owner !== HUMAN || !amNest(g, s)) return { ok: false, reason: 'Fahre mit einem Schiff vor das Piratennest.' };
  if (s.troops?.length) return { ok: false, reason: 'Mit Soldaten an Bord reden sie nicht.' };
  if ((s.guns ?? 0) > 0 && !whiteFlag(g, s)) return { ok: false, reason: 'Dein Schiff hat Kanonen. Hisse die weiße Flagge 🏳️, dann reden sie.' };
  if (siedeltBeiPiraten(g)) return { ok: false, reason: 'Du siedelst auf ihrer Insel. Solange das so ist, nehmen sie nichts von dir.' };
  const zorn = (n.angriff ?? -1e9) + GROLL - g.time;
  if (zorn > 0) return { ok: false, reason: `Du hast sie angegriffen. Frühestens in ${minuten(zorn)} reden sie wieder mit dir.` };
  return unterwegs(g);
}

/** Restzeit des gekauften Schutzes in Sekunden */
export function schutzRest(g: Game): number { return Math.max(0, (g.players[HUMAN].protectedUntil ?? 0) - g.time); }

function platzImVoraus(g: Game, dazu: number): Check {
  return schutzRest(g) + dazu > SCHUTZ_MAX + 1 ? { ok: false, reason: `Du hast schon Ruhe für ${minuten(schutzRest(g))} – mehr nehmen sie nicht im Voraus.` } : { ok: true };
}

/** Kann der Spieler jetzt Schutz kaufen? */
export function kannSchutz(g: Game, s: Ship): Check {
  const c = verhandeln(g, s);
  if (!c.ok) return c;
  const v = platzImVoraus(g, SCHUTZ);
  if (!v.ok) return v;
  if (g.players[HUMAN].money < protectionPrice(g)) return { ok: false, reason: 'Zu wenig Taler.' };
  return { ok: true };
}
export function schutzKaufen(g: Game, s: Ship): Check {
  const c = kannSchutz(g, s);
  if (!c.ok) return c;
  return buyProtection(g);
}

/** Nahrung statt Geld */
export function kannFutter(g: Game, s: Ship): Check {
  const c = verhandeln(g, s);
  if (!c.ok) return c;
  const v = platzImVoraus(g, FUTTER);
  if (!v.ok) return v;
  if (g.shipCargo(s, 'nahrung') < FUTTER_T) return { ok: false, reason: `Dafür brauchst du ${FUTTER_T} t Nahrung an Bord (du hast ${Math.floor(g.shipCargo(s, 'nahrung'))} t).` };
  return { ok: true };
}
export function nahrungBringen(g: Game, s: Ship): Check {
  const c = kannFutter(g, s);
  if (!c.ok) return c;
  g.shipTake(s, 'nahrung', FUTTER_T);
  ruhe(g, FUTTER);
  return { ok: true };
}
function ruhe(g: Game, sek: number) {
  const p = g.players[HUMAN], pir = pirates(g);
  p.protectedUntil = Math.max(g.time, p.protectedUntil ?? 0) + sek;
  for (const o of g.ships) if (o.owner === pir?.id && o.target !== undefined && g.ships.some((x) => x.id === o.target && x.owner === HUMAN)) o.target = undefined;
}

/** Preis dafür, sie gegen einen Gegner zu schicken (Taler; teurer als Schutz) */
export function heuerPreis(g: Game): number {
  return Math.round((1500 + Math.max(0, g.players[HUMAN].money) * 0.2) / 50) * 50;
}
export function kannHeuer(g: Game, s: Ship, ziel: number): Check {
  const c = verhandeln(g, s), p = g.players[ziel];
  if (!c.ok) return c;
  if (!p?.ai || p.defeated) return { ok: false, reason: 'Diesen Gegner gibt es nicht mehr.' };
  const h = heuer(g);
  if (h) return { ok: false, reason: `Sie jagen schon die Schiffe von ${g.players[h.ziel].name} – noch ${minuten(h.bis - g.time)}.` };
  if (!g.ships.some((o) => o.owner === ziel)) return { ok: false, reason: `${p.name} hat gerade kein Schiff, das sie jagen könnten.` };
  if (g.players[HUMAN].money < heuerPreis(g)) return { ok: false, reason: 'Zu wenig Taler.' };
  return { ok: true };
}
export function anheuern(g: Game, s: Ship, ziel: number): Check {
  const c = kannHeuer(g, s, ziel);
  if (!c.ok) return c;
  const preis = heuerPreis(g);
  g.players[HUMAN].money -= preis;
  book(g, HUMAN, 'sonstiges', -preis);
  const S = st(g);
  S.heuer = { ziel, bis: g.time + HEUER };
  S.jagd.clear(); S.lauer.clear();
  // vor Kurzem Ausgeraubte sind für den neuen Auftrag wieder Beute
  for (const o of g.ships) if (o.owner === ziel) delete o.safeUntil;
  for (const o of g.ships) if (o.owner === pirates(g)?.id) { o.target = undefined; o.path = []; S.fahrten[o.id] = { ...S.fahrten[o.id], phase: 'see', bis: g.time + HEUER }; }
  // kein Schiff auf See: das nächste läuft bald aus (vor der Schonfrist kann man sie nicht anheuern)
  g.pirateT = Math.min(g.pirateT, 45);
  return { ok: true };
}

/** Der Spieler greift Piraten an: Schutz und Auftrag enden sofort */
export function friedenVorbei(g: Game) {
  g.players[HUMAN].protectedUntil = 0;
  st(g).heuer = null;
}

/** Endet mit einem Angriff auf die Piraten etwas, wofür der Spieler bezahlt hat? */
export function bezahlt(g: Game): boolean { return schutzRest(g) > 0 || !!heuer(g); }

/** Wofür der Spieler bei den Piraten bezahlt hat und wie lange es noch gilt ('' = nichts) */
export function bezahltText(g: Game): string {
  const h = heuer(g), r = schutzRest(g);
  return h ? `Sie jagen gerade für dich die Schiffe von ${g.players[h.ziel].name} – noch ${minuten(h.bis - g.time)}.${r > h.bis - g.time ? ` Dich lassen sie noch ${minuten(r)} in Ruhe.` : ''}` : r > 0 ? `Sie lassen dich noch ${minuten(r)} in Ruhe.` : '';
}

/** Stimmt eine stehende Meldung über die Piraten noch? (ui/log.ts räumt veraltete weg, im Verlauf bleiben sie) */
export function meldungVeraltet(g: Game, text: string): boolean {
  if (!text.startsWith('🏴‍☠️')) return false;
  if (/Du siedelst auf der Insel der Piraten/.test(text)) return !siedeltBeiPiraten(g);
  // „irgendwo haben sie ihr Nest“ gilt nur, bis man es gefunden hat
  if (/Irgendwo auf einer Insel/.test(text) && bekanntesNest(g)) return true;
  // ohne Nest gibt es dort nichts mehr zu kaufen und keine neuen Piraten
  return nestWeg(g) && /Nest|Piratennest|gesichtet/.test(text) && !/ist zerstört/.test(text);
}

// ---------- Angriff auf das Nest (combat.ts) ----------

/** Dürfen die Türme des Nests auf dieses Schiff schießen? Nur auf den Spieler, und nie auf Unterhändler */
export function nestFeind(g: Game, s: Ship): boolean {
  return s.owner === HUMAN && ((s.guns ?? 0) > 0 || !!s.troops?.length);
}

/** Ein Gebäude des Nests wird getroffen (vor dem Schaden). false = kein Schaden */
export function nestGetroffen(g: Game, from: number): boolean {
  if (from !== HUMAN) return false;
  const n = nest(g);
  if (n) n.angriff = g.time;
  return true;
}

/** Ein Gebäude des Nests ist zerstört. Fällt das Piratenkontor, ist das Nest besiegt: Beute, keine neuen Piraten */
export function nestZerstoert(g: Game, b: Building) {
  const n = st(g).nest;
  if (!n || n.weg || b.id !== n.haupt) return;
  n.weg = true; n.known = true;
  const [cx, cy] = g.center(b);
  const rest = g.buildings.filter((o) => o.owner === n.owner && nestBau(o.type));
  if (rest.length) g.forceRemoveMany(rest);
  st(g).heuer = null;
  // Beute: Waren in die Laderäume der eigenen Schiffe davor; was nicht passt, wird gleich verkauft
  const waren: Partial<Record<GoodId, number>> = { ...GRUNDSTOCK };
  for (const [k, t] of Object.entries(n.beute) as [GoodId, number][]) waren[k] = (waren[k] ?? 0) + Math.floor(t);
  n.beute = {};
  let taler = SCHATZ;
  const nah = g.ships.filter((s) => s.owner === HUMAN && Math.hypot(s.x - cx, s.y - cy) <= 18);
  const bord: string[] = [];
  for (const [k, t] of Object.entries(waren) as [GoodId, number][]) {
    let r = t;
    for (const s of nah) if (r > 0) r -= g.shipAdd(s, k, r);
    if (t - r > 0) bord.push(`${t - r} t ${GOOD[k].icon}`);
    taler += Math.round(r * (PRICES[k]?.verkaufen ?? 0) * 0.5);
  }
  g.players[HUMAN].money += taler;
  book(g, HUMAN, 'sonstiges', taler);
  // Sieg über die Piraten (wie nach drei versenkten Schiffen, aber nur einmal)
  const neu = g.pirateSunk < 3;
  g.pirateSunk = Math.max(3, g.pirateSunk);
  if (neu) { g.victories++; g.unlocked.add('triumphbogen'); }
  if (neu) g.ev.message('🏛️ Sieg über die Piraten! Du darfst einen Triumphbogen bauen', 'good', { x: cx, y: cy });
  // die Beute zuletzt: Diese Meldung steht am längsten (ueberblick.lange)
  g.ev.message(`🏴‍☠️ Das Piratennest auf ${inselName(g, n.island)} ist zerstört! Beute: ${taler.toLocaleString('de-DE')} Taler${bord.length ? ` und ${bord.join(', ')} an Bord` : ''}. Neue Piraten kommen nicht mehr${piratenAufSee(g) ? ' – nur ein Schiff ist noch unterwegs' : ''}.`, 'good', { x: cx, y: cy });
}

// ---------- Fahrten der Piratenschiffe (combat.tickPirates) ----------

/** Wo ein neues Piratenschiff ausläuft: vor dem Nest. null = kein Nest in dieser Welt (dann irgendwo auf See) */
export function auslaufen(g: Game): [number, number] | null { return nest(g)?.anker ?? null; }

export function fahrt(g: Game, s: Ship): Fahrt {
  const f = st(g).fahrten;
  return (f[s.id] ??= { phase: 'see', bis: g.time + FAHRT });
}

/** Raubgut wandert auf das Piratenschiff und mit ihm ins Nest */
export function raub(g: Game, pirat: Ship, waren: Partial<Record<GoodId, number>>) {
  if (!nest(g)) return;
  const f = fahrt(g, pirat), b = (f.beute ??= {});
  for (const [k, t] of Object.entries(waren) as [GoodId, number][]) b[k] = (b[k] ?? 0) + t;
}

/** Kurs auf das Nest (false = kein Nest oder kein Weg) */
export function heimwaerts(g: Game, s: Ship): boolean {
  const n = nest(g);
  if (!n) return false;
  fahrt(g, s).phase = 'heim';
  return g.moveShip(s, n.anker[0], n.anker[1]);
}

// Im Auftrag des Spielers (heuer): Sie suchen gezielt die Schiffe des Gegners. Handelsschiffe sind etwas schneller als sie –
// deshalb fahren sie dorthin, wo ein Schiff liegt oder hinwill, und lauern sonst vor seinem Hafen. Ein Ziel, dem sie nicht
// näher kommen, lassen sie nach kurzer Zeit los.
/** ab hier greifen sie ein fahrendes bzw. ein liegendes Schiff an (Felder) */
const ANGRIFF_FAHRT = 14, ANGRIFF_LIEGT = 24;
/** so lange ohne Treffer hinterher, dann loslassen; so lange ohne Bewegung und ohne Treffer; danach so lange meiden (Sekunden) */
const NACHSETZEN = 45, STECKT = 8, MEIDEN = 60;
/** so oft wird der Kurs auf ein fernes Ziel erneuert (Sekunden) */
const KURS = 12;
/** im Auftrag ausgeraubte Schiffe lassen sie nur so lange in Ruhe: mit Beute, ohne Beute (sonst 10 und 30 Minuten) */
export const PAUSE_BEUTE = 420, PAUSE_LEER = 300;

/** Jagd eines Piratenschiffs im Auftrag (nur zur Laufzeit) */
interface Jagd { ziel: number; hp: number; seit: number; x: number; y: number; steht: number; kurs: number; platz: number; meiden: Map<number, number> }
const neueJagd = (g: Game): Jagd => ({ ziel: -1, hp: 0, seit: g.time, x: 0, y: 0, steht: g.time, kurs: -1e9, platz: 0, meiden: new Map() });
function jagd(g: Game, s: Ship): Jagd { const m = st(g).jagd; let j = m.get(s.id); if (!j) m.set(s.id, j = neueJagd(g)); return j; }

/** Kommt das Piratenschiff seinem Ziel im Auftrag nicht näher? Dann loslassen (Denkschritt alle 3 Sekunden) */
export function loslassen(g: Game, s: Ship): boolean {
  if (s.target === undefined || !heuer(g)) return false;
  const j = jagd(g, s), o = g.ships.find((x) => x.id === s.target);
  if (!o) return true; // im Auftrag jagen sie nur Schiffe
  const hp = o.hp ?? 0;
  if (j.ziel !== o.id || hp < j.hp) { j.ziel = o.id; j.seit = j.steht = g.time; }
  else if (Math.hypot(s.x - j.x, s.y - j.y) > 0.5) j.steht = g.time;
  j.hp = hp; j.x = s.x; j.y = s.y;
  if (g.time - j.seit < NACHSETZEN && g.time - j.steht < STECKT) return false;
  j.meiden.set(o.id, g.time + MEIDEN);
  j.ziel = -1; j.kurs = -1e9;
  return true;
}

/** Wasserplätze zum Lauern vor einem Kontor: im offenen Meer, 10 bis 15 Felder vor dem Hafen, mit Abstand zueinander */
function lauerplaetze(g: Game, k: Building): [number, number][] {
  const S = st(g), n = S.nest!, alt = S.lauer.get(k.id);
  if (alt) return alt;
  const lab = g.seaLabel(), meer = lab[g.idx(Math.floor(n.anker[0]), Math.floor(n.anker[1]))], [kx, ky] = g.center(k);
  const offen = (x: number, y: number) => g.inMap(x, y) && lab[g.idx(x, y)] === meer;
  // der Hafen: das nächste Feld offenen Meeres beim Kontor (nicht ein Teich, nicht die andere Seite der Insel)
  let hx = kx, hy = ky, hd = 1e9;
  for (let y = Math.floor(ky) - 9; y <= ky + 9; y++) for (let x = Math.floor(kx) - 9; x <= kx + 9; x++) {
    const d = Math.hypot(x + 0.5 - kx, y + 0.5 - ky);
    if (d < hd && offen(x, y)) { hd = d; hx = x + 0.5; hy = y + 0.5; }
  }
  const cand: [number, number, number][] = [];
  for (let y = Math.floor(hy) - 15; y <= hy + 15; y++) for (let x = Math.floor(hx) - 15; x <= hx + 15; x++) {
    const d = Math.hypot(x + 0.5 - hx, y + 0.5 - hy);
    if (d > 15 || Math.hypot(x + 0.5 - kx, y + 0.5 - ky) < 10) continue;
    if (offen(x, y) && offen(x - 1, y) && offen(x + 1, y) && offen(x, y - 1) && offen(x, y + 1)) cand.push([x + 0.5, y + 0.5, d]);
  }
  cand.sort((a, b) => a[2] - b[2]);
  const out: [number, number][] = [];
  for (const [x, y] of cand) if (out.length < 4 && out.every(([ax, ay]) => Math.hypot(ax - x, ay - y) >= 6)) out.push([x, y]);
  S.lauer.set(k.id, out);
  return out;
}

/** Ein Denkschritt im Auftrag: das Schiff, das jetzt angegriffen wird – oder null (Kurs gesetzt). frei = lässt sich angreifen */
export function jagen(g: Game, s: Ship, h: { ziel: number; bis: number }, frei: (o: Ship) => boolean): Ship | null {
  const f = fahrt(g, s), j = jagd(g, s);
  f.phase = 'see'; f.bis = Math.max(f.bis, h.bis);
  const krieg = (o: Ship) => (o.type ?? '').startsWith('krieg'), handel = g.ships.some((o) => o.owner === h.ziel && !krieg(o));
  let best: Ship | null = null, bw = 1e9, bx = 0, by = 0;
  for (const o of g.ships) {
    if (o.owner !== h.ziel || !frei(o) || (j.meiden.get(o.id) ?? 0) > g.time) continue;
    const d = Math.hypot(o.x - s.x, o.y - s.y);
    const [zx, zy] = o.path.length ? o.path[o.path.length - 1] : [o.x, o.y];
    // Kriegsschiffe haben keine Beute: nur, wenn sie ihnen in die Quere kommen oder er keine anderen hat
    if (handel && krieg(o) && d > ANGRIFF_FAHRT) continue;
    const w = Math.min(d <= ANGRIFF_FAHRT ? d : 1e9, Math.hypot(zx - s.x, zy - s.y));
    if (w < bw) { bw = w; best = o; bx = zx; by = zy; }
  }
  if (best && Math.hypot(best.x - s.x, best.y - s.y) <= (best.path.length ? ANGRIFF_FAHRT : ANGRIFF_LIEGT)) { j.kurs = -1e9; return best; }
  if (best && Math.hypot(bx - s.x, by - s.y) > 5) {
    if (s.path.length && g.time - j.kurs < KURS) return null;
    j.kurs = g.time;
    if (g.moveShip(s, bx, by) && s.path.length) return null;
    j.meiden.set(best.id, g.time + MEIDEN); // dorthin gibt es keinen Weg
  }
  if (s.path.length && !best) return null;
  // nichts zu holen (oder es kommt gleich hierher): vor dem Hafen auf und ab fahren
  const k = g.kontor(h.ziel), l = k ? lauerplaetze(g, k) : [];
  for (let i = 0; i < l.length && !s.path.length; i++) { const [x, y] = l[j.platz++ % l.length]; g.moveShip(s, x, y); }
  return null;
}

/** Meldung an den Auftraggeber: Seine Piraten haben ein Schiff des Gegners gestellt (t = geraubte Ladung) oder versenkt */
export function auftragMeldung(g: Game, o: Ship, t: number | 'versenkt') {
  if (heuer(g)?.ziel !== o.owner) return;
  const wer = `die ${o.name} von ${g.players[o.owner].name}`;
  g.ev.message(t === 'versenkt' ? `🏴‍☠️ Die Piraten haben für dich ${wer} versenkt.`
    : t ? `🏴‍☠️ Die Piraten haben für dich ${wer} ausgeraubt (${t} t).`
      : `🏴‍☠️ Die Piraten haben für dich ${wer} überfallen und schwer beschädigt. Geladen hatte sie nichts.`, 'good', { x: o.x, y: o.y });
}

/**
 * Ein Denkschritt eines Piratenschiffs ohne Beute in Sicht. true = hier entschieden (heimfahren, im Hafen liegen,
 * auslaufen); false = weiter kreuzen wie gewohnt. Im Auftrag des Spielers gilt stattdessen jagen(). ziel = sucht einen Punkt auf dem Meer.
 */
export function kreuzen(g: Game, s: Ship, ziel: () => [number, number] | null): boolean {
  const n = nest(g);
  if (!n) return false;
  const f = fahrt(g, s);
  if (f.phase === 'hafen') {
    s.hp = Math.min(g.shipMaxHp(s), (s.hp ?? g.shipMaxHp(s)) + 6); // im Hafen ausbessern (Denkschritt alle 3 Sekunden)
    if (g.time < f.bis) return true;
    f.phase = 'see'; f.bis = g.time + FAHRT;
    const z = ziel();
    if (z) g.moveShip(s, z[0], z[1]);
    return true;
  }
  if (f.phase === 'see' && g.time < f.bis) return false;
  if (Math.hypot(s.x - n.anker[0], s.y - n.anker[1]) < 4) {
    f.phase = 'hafen'; f.bis = g.time + HAFEN;
    s.path = [];
    let platz = BEUTE_MAX - Object.values(n.beute).reduce((a, b) => a + (b ?? 0), 0);
    for (const [k, t] of Object.entries(f.beute ?? {}) as [GoodId, number][]) { const m = Math.max(0, Math.min(platz, t)); platz -= m; if (m) n.beute[k] = (n.beute[k] ?? 0) + m; }
    delete f.beute;
    return true;
  }
  if (f.phase !== 'heim' || !s.path.length) if (!heimwaerts(g, s)) { f.phase = 'see'; f.bis = g.time + 60; return false; }
  return true;
}

// ---------- Takt ----------

function tick(g: Game, dt: number) {
  const S = st(g), n = S.nest;
  if (!n) return;
  S.t += dt;
  if (S.t < TAKT) return;
  S.t = 0;
  if (S.heuer && (S.heuer.bis <= g.time || g.players[S.heuer.ziel]?.defeated)) {
    const p = g.players[S.heuer.ziel];
    S.heuer = null;
    if (!n.weg) g.ev.message(`🏴‍☠️ Die Zeit ist um: Die Piraten jagen die Schiffe von ${p?.name ?? 'deinem Gegner'} nicht länger.${schutzRest(g) > 0 ? '' : ' Jetzt sind auch deine Schiffe wieder in Gefahr.'}`, 'info', n.known ? nestOrt(g, n) : undefined);
    for (const o of g.ships) if (o.owner === n.owner) o.target = undefined;
  }
  for (const id of Object.keys(S.fahrten)) if (!g.ships.some((s) => s.id === Number(id) && s.owner === n.owner)) delete S.fahrten[id];
  if (n.weg) return;
  // (Erkundet ein Schiff die Insel, gilt es schon im selben Augenblick: nestFund aus erkunden.ts)
  if (!n.known) {
    const b = g.byId.get(n.haupt);
    if (erkundet(g, n.island) || (b && g.seen[g.idx(b.x + 1, b.y + 1)])) entdecken(g, n);
  }
  const da = siedeltBeiPiraten(g);
  if (da && !n.siedler) {
    const weg = bezahlt(g);
    if (weg) friedenVorbei(g);
    g.ev.message(`🏴‍☠️ Du siedelst auf der Insel der Piraten! ${weg ? 'Mit der bezahlten Ruhe ist es vorbei, und freikaufen' : 'Freikaufen'} kannst du dich nicht, solange du dort wohnst.`, 'bad', nestOrt(g, n));
  }
  n.siedler = da || undefined;
}

/** Der Spieler hat eine Insel erkundet: Steht dort das Nest, kennt er es sofort – die Inselkarte zeigt es gleich mit an */
export function nestFund(g: Game, island: number) {
  const n = nest(g);
  if (n && !n.known && n.island === island) entdecken(g, n);
}

/** Der Spieler findet das Nest: Umgebung aufdecken, einmal melden */
function entdecken(g: Game, n: Nest) {
  n.known = true;
  const o = nestOrt(g, n);
  g.reveal(o.x, o.y, 8);
  // kurz: was man dort tun kann, steht auf der Inselkarte (erscheint zugleich) und beim Tipp auf das Nest
  g.ev.message(`🏴‍☠️ Piratennest auf ${inselName(g, n.island)} entdeckt!`, 'bad', o);
}

// ---------- Nest anlegen ----------

interface Plan { isl: Island; haupt: [number, number]; tuerme: [number, number][]; huetten: [number, number][]; anker: [number, number] }

function anlegen(g: Game) {
  const S = st(g);
  if (g.opts.piraten === false) return;
  const r = rng(g.seed * 53 + 0x3a71);
  const erste = startInseln(g);
  const tabu = new Set<number>([...erste, ...zielInseln(g), ...villages(g).map((v) => v.island)]);
  for (const b of g.buildings) tabu.add(b.island);
  for (const u of g.units) if (u.ship === undefined) tabu.add(g.islandOf[g.idx(Math.floor(u.x), Math.floor(u.y))]);
  // abgelegen: weit weg vom Start des Spielers und von den ersten Inseln der Gegner
  const heim = g.islands.filter((i) => i.heimat).map((i): [number, number] => [i.cx, i.cy]);
  const [sx, sy] = g.starts[HUMAN] ?? [0, 0];
  const mein: [number, number][] = [...heim, [sx, sy], ...g.buildings.filter((b) => b.type === 'kontor').map((b): [number, number] => g.center(b))];
  const ihre = erste.map((id) => g.islands[id]).filter(Boolean).map((i): [number, number] => [i.cx, i.cy]);
  const nah = (i: Island, l: [number, number][]) => l.reduce((m, [x, y]) => Math.min(m, Math.hypot(i.cx - x, i.cy - y)), g.size * 0.5);
  const lose = g.islands.map((isl) => ({ isl, v: nah(isl, mein) + nah(isl, ihre) * 0.4 + r() * g.size * 0.12, klein: groesseRang(isl.groesse) <= 2 }))
    .filter(({ isl }) => groesseRang(isl.groesse) <= 3 && !isl.heimat && !tabu.has(isl.id) && !(g.geladen && g.islandSeen(isl.id)))
    .sort((a, b) => Number(b.klein) - Number(a.klein) || b.v - a.v);
  for (const { isl } of lose) {
    const p = planen(g, isl, r);
    if (p) { bauen(g, S, p); return; }
  }
}

function bauen(g: Game, S: State, p: Plan) {
  ensurePirates(g);
  const owner = pirates(g)!.id, nr = g.nextId;
  g.nextId = Math.max(NUMMERN_AB, nr);
  g.einmalNeu(() => {
    // rund um die Gebäude kein Wald
    const kreise = [[p.haupt, 1.5, 3.4], ...p.tuerme.map((t) => [t, 0.5, 1.8]), ...p.huetten.map((t) => [t, 1, 2.3])] as [[number, number], number, number][];
    for (let y = p.haupt[1] - 12; y <= p.haupt[1] + 14; y++) for (let x = p.haupt[0] - 12; x <= p.haupt[0] + 14; x++) {
      if (!g.inMap(x, y) || !kreise.some(([[kx, ky], m, rr]) => Math.hypot(x + 0.5 - kx - m, y + 0.5 - ky - m) <= rr)) continue;
      const k = g.idx(x, y);
      if (g.tiles[k] === T.Wald) { g.tiles[k] = T.Gras; g.trees[k] = 0; g.wild[k] = 0; g.weide[k] = 1; }
    }
    const setze = (t: BuildingId, [x, y]: [number, number]) => g.placeNeutral(t, x, y, owner)?.id;
    const haupt = setze('piratennest', p.haupt);
    if (haupt === undefined) return;
    const da = (x: number | undefined): x is number => x !== undefined;
    S.nest = {
      island: p.isl.id, owner, haupt, anker: p.anker, known: false, beute: {},
      tuerme: p.tuerme.map((t) => setze('piratenturm', t)).filter(da), huetten: p.huetten.map((t) => setze('piratenhuette', t)).filter(da),
    };
  });
  if (nr < NUMMERN_AB) g.nextId = nr;
}

/** Platz auf der Insel: Piratenkontor am offenen Meer, zwei Türme daneben, drei bis vier Hütten dahinter */
function planen(g: Game, isl: Island, r: () => number): Plan | null {
  const N = g.size, meer = g.seaLabel(), start = g.starts[HUMAN] ?? [0, 0];
  const offen = meer[g.idx(Math.floor(start[0]), Math.floor(start[1]))];
  const s = BUILDINGS.piratennest.size;
  const anker = (cx: number, cy: number): [number, number] | null => {
    let best: [number, number] | null = null, bd = 1e9;
    const R = Math.ceil(DOCK_RANGE);
    for (let y = Math.floor(cy) - R; y <= cy + R; y++) for (let x = Math.floor(cx) - R; x <= cx + R; x++) {
      if (!g.inMap(x, y) || meer[y * N + x] !== offen) continue;
      const d = Math.hypot(x + 0.5 - cx, y + 0.5 - cy);
      if (d > DOCK_RANGE - 0.5 || Math.abs(d - 3.8) >= bd) continue;
      let w = 0;
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(x + i, y + j) && g.isWater(g.idx(x + i, y + j))) w++;
      if (w === 9) { bd = Math.abs(d - 3.8); best = [x + 0.5, y + 0.5]; }
    }
    return best;
  };
  const cand: { x: number; y: number; at: [number, number]; v: number }[] = [];
  for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
    const los = r();
    if (!g.inMap(x, y) || !g.inMap(x + s, y + s) || g.islandOf[y * N + x] !== isl.id) continue;
    let ufer = 0;
    for (let i = 0; i < s; i++) for (const [ax, ay] of [[x + i, y - 1], [x + i, y + s], [x - 1, y + i], [x + s, y + i]]) if (g.tile(ax, ay) === T.Wasser) ufer++;
    if (ufer < 1 || !baugrund(g, isl.id, x, y, s)) continue;
    const at = anker(x + s / 2, y + s / 2);
    if (at) cand.push({ x, y, at, v: los + Math.min(ufer, 3) * 0.2 });
  }
  cand.sort((a, b) => b.v - a.v);
  for (const c of cand.slice(0, 24)) {
    const cx = c.x + s / 2, cy = c.y + s / 2, dir = Math.atan2(cy - c.at[1], cx - c.at[0]); // vom Meer ins Land
    const belegt: [number, number, number][] = [[c.x, c.y, s]];
    const frei = (x: number, y: number, m: number, luft: number) => belegt.every(([bx, by, bs]) => x + m + luft <= bx || bx + bs + luft <= x || y + m + luft <= by || by + bs + luft <= y);
    const suche = (m: number, winkel: number, weit: number[]): [number, number] | null => {
      for (const w of weit) for (const da of [0, 0.25, -0.25, 0.5, -0.5]) {
        const x = Math.round(cx + Math.cos(dir + winkel + da) * w - m / 2), y = Math.round(cy + Math.sin(dir + winkel + da) * w - m / 2);
        if (frei(x, y, m, 1) && baugrund(g, isl.id, x, y, m)) { belegt.push([x, y, m]); return [x, y]; }
      }
      return null;
    };
    const tuerme = [suche(1, 1.35, [3.6, 4.2, 4.8, 3]), suche(1, -1.35, [3.6, 4.2, 4.8, 3])].filter((x): x is [number, number] => !!x);
    const huetten = [suche(2, 0, [4.6, 5.2, 5.8]), suche(2, 0.75, [4.8, 5.4, 6]), suche(2, -0.75, [4.8, 5.4, 6]), r() < 0.5 ? suche(2, 0.4, [7.4, 8]) : null].filter((x): x is [number, number] => !!x);
    if (tuerme.length < 2 || huetten.length < 2) continue;
    const kreise: [number, number, number][] = [[cx, cy, GEBIET.piratennest!], ...tuerme.map(([x, y]): [number, number, number] => [x + 0.5, y + 0.5, GEBIET.piratenturm!]), ...huetten.map(([x, y]): [number, number, number] => [x + 1, y + 1, GEBIET.piratenhuette!])];
    if (bleibtBesiedelbar(g, isl, kreise)) return { isl, haupt: [c.x, c.y], tuerme, huetten, anker: c.at };
  }
  return null;
}

// ---------- Spielstand ----------

/** Eintrag in der Liste der Spielteile (src/systems.ts) – nach den Ureinwohnern (deren Inseln sind tabu) */
export const system: GameSystem = {
  id: 'piraten',
  tick,
  bereit: () => NEST_BAUTEN,
  save: (g) => { const s = st(g); return { v: 1, nest: s.nest, heuer: s.heuer ?? undefined, fahrten: s.fahrten }; },
  load: (g, data) => {
    const s = leer();
    states.set(g, s);
    const d = data as { v?: number; nest?: Nest | null; heuer?: State['heuer']; fahrten?: State['fahrten'] } | undefined;
    if (d && 'nest' in d) {
      const n = d.nest;
      if (n && g.islands[n.island] && g.players[n.owner]?.pirate) { s.nest = n; n.beute ??= {}; }
      if (d.heuer && g.players[d.heuer.ziel]?.ai) s.heuer = d.heuer;
      s.fahrten = d.fahrten ?? {};
      return;
    }
    // neues Spiel oder Spielstand von vor dem Nest: einmal anlegen (auch „keins“ wird gespeichert)
    anlegen(g);
  },
};
