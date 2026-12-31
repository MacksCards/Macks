// Inseln erkunden wie im Vorbild (Regel 17) – reine Spiellogik ohne Oberfläche, damit sie sich prüfen lässt:
//   - Fährt ein eigenes Schiff zum ersten Mal nah an eine Insel, gilt sie als erkundet. Die Oberfläche zeigt
//     dann einmal die kleine Inselkarte (Name, Größe, Klima, Besitzer, Pflanzen mit Balken, Vorkommen im Berg).
//   - Antippen einer entdeckten Insel zeigt dieselbe Karte (und zählt ebenfalls als erkundet).
//   - Auf erkundeten Inseln stehen am Berg kleine Zeichen für Erz und Gold (ist der Berg noch im Nebel: in der Mitte).
// Gespeichert im Spielstand unter ext.erkunden (Liste der erkundeten Inseln); ältere Stände laden ohne das Feld:
// dann gelten alle Inseln als erkundet, von denen schon etwas entdeckt ist (keine Flut von Karten beim Laden).
import { HUMAN, type Game } from './game';
import { bekanntesDorf } from './natives'; // (S4)
import { bekanntesNest, nestFund } from './piraten'; // (M2)
import type { GameSystem } from './systems';
import { GROESSE_NAME, PFLANZEN, T, depositText, type Island, type Pflanze } from './world';

/** So nah (Felder bis zum nächsten Landfeld) muss ein eigenes Schiff kommen, damit die Insel erkundet ist */
export const NAH = 8;
/** bis zu diesem Kameraabstand stehen die Zeichen für Erz und Gold am Berg (weiter weg: in der Inselmitte) */
export const BERG_BIS = 62;
/** so oft (Spielsekunden) wird geprüft */
const PRUEF = 0.5;

interface State {
  /** erkundete Inseln */
  done: Set<number>;
  /** eben erst erkundet (für die Inselkarte der Oberfläche; wird dort abgeholt) */
  neu: number[];
  t: number;
  /** Bergstücke je Insel (einmal berechnet; Berge ändern sich nie) */
  berg: Map<number, BergStueck[]>;
}

const states = new WeakMap<Game, State>();
function st(g: Game): State {
  let s = states.get(g);
  if (!s) { s = { done: new Set(), neu: [], t: 0, berg: new Map() }; states.set(g, s); }
  return s;
}

/** Ist die Insel schon erkundet? */
export function erkundet(g: Game, id: number): boolean { return st(g).done.has(id); }

/** Insel als erkundet merken; true = war sie noch nicht. melden = für die Inselkarte vormerken */
export function markErkundet(g: Game, id: number, melden = false): boolean {
  const s = st(g);
  if (id < 0 || !g.islands[id] || s.done.has(id)) return false;
  s.done.add(id);
  if (melden) { s.neu.push(id); if (s.neu.length > 3) s.neu.shift(); }
  nestFund(g, id); // (M2) sofort, damit die Inselkarte es schon zeigt
  return true;
}

/** eben erkundete Inseln abholen (die Oberfläche zeigt für jede einmal die Inselkarte) */
export function neuErkundet(g: Game): number[] {
  const s = st(g);
  const out = s.neu;
  s.neu = [];
  return out;
}

/** Inseln in Schiffsnähe (bis NAH Felder bis zum Land, nur entdecktes Land) */
export function inselnNahe(g: Game, x: number, y: number, r = NAH): Set<number> {
  const out = new Set<number>();
  const x0 = Math.floor(x - r), x1 = Math.floor(x + r), y0 = Math.floor(y - r), y1 = Math.floor(y + r);
  for (let ty = y0; ty <= y1; ty++) for (let tx = x0; tx <= x1; tx++) {
    if (!g.inMap(tx, ty)) continue;
    const k = g.idx(tx, ty), id = g.islandOf[k];
    if (id < 0 || out.has(id) || !g.seen[k]) continue;
    if (Math.hypot(tx + 0.5 - x, ty + 0.5 - y) <= r) out.add(id);
  }
  return out;
}

function tick(g: Game, dt: number) {
  const s = st(g);
  s.t += dt;
  if (s.t < PRUEF) return;
  s.t = 0;
  for (const sh of g.ships) {
    if (sh.owner !== HUMAN) continue;
    for (const id of inselnNahe(g, sh.x, sh.y)) markErkundet(g, id, true);
  }
}

/**
 * Insel zum Antippen: das Landfeld selbst oder – an der Küste, am Strand, im flachen Wasser davor – die nächste
 * entdeckte Insel, deren Land höchstens r Felder entfernt ist. -1 = keine.
 */
export function inselAmPunkt(g: Game, x: number, y: number, r = 2): number {
  const fx = Math.floor(x), fy = Math.floor(y);
  if (g.inMap(fx, fy)) {
    const k = g.idx(fx, fy), id = g.islandOf[k];
    if (id >= 0) return g.seen[k] ? id : -1;
  }
  let best = -1, bd = r + 1e-6;
  for (let ty = Math.floor(y - r); ty <= Math.floor(y + r); ty++) for (let tx = Math.floor(x - r); tx <= Math.floor(x + r); tx++) {
    if (!g.inMap(tx, ty)) continue;
    const k = g.idx(tx, ty), id = g.islandOf[k];
    if (id < 0 || !g.seen[k]) continue;
    // Abstand zum Rand des Feldes (nicht zur Mitte): ein Tipp knapp neben dem Strand trifft die Insel
    const d = Math.hypot(Math.max(tx - x, 0, x - tx - 1), Math.max(ty - y, 0, y - ty - 1));
    if (d < bd) { bd = d; best = id; }
  }
  return best;
}

// ---------- Inhalt der Inselkarte ----------

export interface PflanzeInfo { id: Pflanze | 'getreide'; name: string; icon: string; prozent: number; klima?: 'nord' | 'sued' }
export interface InselInfo {
  id: number;
  name: string;
  /** Größenklasse als Wort („groß“) */
  groesse: string;
  /** Landfläche in Feldern */
  land: number;
  klima: string;
  besitzer: string;
  /** true = gehört dem Spieler */
  eigen: boolean;
  /** Getreide und alle Plantagen-Pflanzen in fester Reihenfolge (0 % = wächst hier nicht) */
  pflanzen: PflanzeInfo[];
  /** Vorkommen im Berg */
  berg: boolean;
  /** Erz als ehrlicher Kurztext mit Restmenge (null = kein Erz); erzStand sagt, welche Mine noch fördert */
  erz: string | null;
  erzStand: ErzStand | null;
  gold: boolean;
  /** Kurztext wie im Infofenster (Erz mit Menge, erschöpft …) */
  vorkommen: string;
}

/** Hat die Insel einen Berg (Steinbruch und Minen möglich)? */
export function hatBerg(g: Game, isl: Island): boolean {
  for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
    const k = g.idx(x, y);
    if (g.islandOf[k] === isl.id && g.tiles[k] === T.Berg) return true;
  }
  return false;
}

/** Besitzer, wie der Spieler ihn kennt: fremde Kontore nur, wenn ihr Platz entdeckt ist */
function besitzerText(g: Game, id: number): { text: string; eigen: boolean } {
  if (g.kontor(HUMAN, id)) return { text: 'Deine Insel', eigen: true };
  const kon = g.buildings.find((b) => b.type === 'kontor' && b.island === id && b.owner !== HUMAN && g.seen[g.idx(b.x, b.y)]);
  if (kon) return { text: `Besiedelt von ${g.players[kon.owner]?.name ?? 'jemandem'}`, eigen: false };
  return { text: bekanntesDorf(g, id) ? 'Dorf der Ureinwohner' : bekanntesNest(g, id) ? 'Piratennest' : 'Unbesiedelt', eigen: false }; // (S4)
}

/** Stand des Erzvorkommens: voll = die Erzmine fördert, tief = oben abgebaut, nur die tiefe Erzmine fördert noch,
 *  endlos = unerschöpflich, leer = ganz erschöpft */
export type ErzStand = 'voll' | 'tief' | 'endlos' | 'leer';

/**
 * Erz ehrlich beschrieben – wie die Minen wirklich fördern (game.depositLeft): Menge oben und, wenn oben abgebaut,
 * was die tiefe Erzmine noch holen kann. null = die Insel hatte nie Erz.
 */
export function erzLage(isl: Island): { stand: ErzStand; text: string } | null {
  if (!isl.erzStart && !isl.erz && !isl.erzDeep) return null;
  if (isl.erzEndlos) return { stand: 'endlos', text: 'unerschöpflich' };
  if (isl.erz > 0) return { stand: 'voll', text: `${(isl.erzStart || isl.erz) >= 200 ? 'groß' : 'klein'}, noch ${Math.floor(isl.erz)} t` };
  if (isl.erzDeep > 0) return { stand: 'tief', text: `oben abgebaut, tief noch ${Math.floor(isl.erzDeep)} t` };
  return { stand: 'leer', text: 'erschöpft' };
}

/** alles, was die Inselkarte zeigt */
export function inselInfo(g: Game, id: number): InselInfo | null {
  const isl = g.islands[id];
  if (!isl) return null;
  const own = besitzerText(g, id);
  const pflanzen: PflanzeInfo[] = [{ id: 'getreide', name: 'Getreide', icon: '🌾', prozent: 100 }];
  for (const p of Object.keys(PFLANZEN) as Pflanze[]) pflanzen.push({ id: p, name: PFLANZEN[p].name, icon: PFLANZEN[p].icon, prozent: isl.frucht[p] ?? 0, klima: PFLANZEN[p].klima });
  const berg = hatBerg(g, isl);
  const lage = erzLage(isl);
  return {
    id, name: isl.name, groesse: GROESSE_NAME[isl.groesse] ?? isl.groesse, land: isl.land,
    klima: isl.klima === 'nord' ? 'nördlich' : 'südlich', besitzer: own.text, eigen: own.eigen,
    pflanzen, berg, erz: lage?.text ?? null, erzStand: lage?.stand ?? null, gold: isl.gold > 0, vorkommen: depositText(isl),
  };
}

// ---------- Zeichen am Berg ----------

/** tief = Erz nur noch für die tiefe Erzmine (Schild „Erz tief“) */
export interface BergZeichen { x: number; y: number; art: 'erz' | 'gold'; tief?: boolean }

/** ein Bergstück: seine Felder, die besten Plätze für ein Zeichen zuerst (x, y im Wechsel) */
type BergStueck = number[];

/** Bergstücke der Insel (zusammenhängende Bergfelder), das größte zuerst. Berge ändern sich nie: einmal je Insel. */
function bergStuecke(g: Game, isl: Island): BergStueck[] {
  const w = isl.x1 - isl.x0 + 1, h = isl.y1 - isl.y0 + 1;
  const lab = new Uint8Array(w * h);
  const isB = (x: number, y: number) => x >= isl.x0 && y >= isl.y0 && x <= isl.x1 && y <= isl.y1 && g.islandOf[g.idx(x, y)] === isl.id && g.tiles[g.idx(x, y)] === T.Berg;
  const parts: BergStueck[] = [];
  for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
    if (lab[(y - isl.y0) * w + x - isl.x0] || !isB(x, y)) continue;
    const cells: number[] = [], q = [x, y];
    let mx = 0, my = 0;
    lab[(y - isl.y0) * w + x - isl.x0] = 1;
    while (q.length) {
      const cy = q.pop()!, cx = q.pop()!;
      mx += cx + 0.5; my += cy + 0.5; cells.push(cx, cy);
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const nx = cx + dx, ny = cy + dy;
        if (isB(nx, ny) && !lab[(ny - isl.y0) * w + nx - isl.x0]) { lab[(ny - isl.y0) * w + nx - isl.x0] = 1; q.push(nx, ny); }
      }
    }
    const n = cells.length / 2;
    mx /= n; my /= n;
    // Bester Platz: ein Bergfeld im Inneren des Stücks (alle vier Nachbarn Berg), nahe seiner Mitte, aber eher von der
    // Inselmitte weg – dort stehen beim Herauszoomen die Symbole der Pflanzen, die Zeichen sollen sie nicht verdecken
    const list: [number, number, number][] = [];
    for (let i = 0; i < cells.length; i += 2) {
      const cx = cells[i], cy = cells[i + 1];
      const innen = isB(cx + 1, cy) && isB(cx - 1, cy) && isB(cx, cy + 1) && isB(cx, cy - 1);
      list.push([cx, cy, (innen ? 1e4 : 0) + Math.hypot(cx + 0.5 - isl.cx, cy + 0.5 - isl.cy) - 0.6 * Math.hypot(cx + 0.5 - mx, cy + 0.5 - my)]);
    }
    list.sort((a, b) => b[2] - a[2]);
    parts.push(list.flatMap(([cx, cy]) => [cx, cy]));
  }
  return parts.sort((a, b) => b.length - a.length);
}

/**
 * Wo am Berg das Zeichen für Erz bzw. Gold steht (eine Insel hat nie beides, siehe world.ts): auf dem besten schon
 * ENTDECKTEN Bergfeld – ein Schiff sieht vom Meer aus oft nur den Rand des Bergs –, möglichst am größten Bergstück.
 * Ist noch kein Bergfeld entdeckt, liegt das Zeichen auf dem besten Feld im Nebel und wird nicht gezeichnet
 * (siehe inselZeichen). Leer, wenn die Insel keinen Berg oder weder Erz noch Gold hat.
 */
export function bergZeichen(g: Game, id: number): BergZeichen[] {
  const isl = g.islands[id];
  if (!isl) return [];
  // Erz-Schild nur, solange eine Mine noch fördern kann (gleiche Regel wie game.depositLeft)
  const lage = erzLage(isl);
  const erzDa = !!lage && lage.stand !== 'leer';
  const goldDa = isl.gold > 0;
  if (!erzDa && !goldDa) return [];
  const berg = st(g).berg;
  let parts = berg.get(id);
  if (!parts) { parts = bergStuecke(g, isl); berg.set(id, parts); }
  if (!parts.length) return [];
  // größtes Stück zuerst; ist auf keinem etwas entdeckt, das beste Feld des größten (es liegt dann im Nebel)
  let [x, y] = parts[0];
  such: for (const p of parts) for (let i = 0; i < p.length; i += 2) if (g.seen[g.idx(p[i], p[i + 1])]) { [x, y] = [p[i], p[i + 1]]; break such; }
  const out: BergZeichen[] = [];
  if (goldDa) out.push({ x: x + 0.5, y: y + 0.5, art: 'gold' });
  if (erzDa) out.push(lage?.stand === 'tief' ? { x: x + 0.5, y: y + 0.5, art: 'erz', tief: true } : { x: x + 0.5, y: y + 0.5, art: 'erz' });
  return out;
}

/** Was von Erz und Gold bei diesem Kameraabstand zu zeichnen ist: Schilder am Berg und Symbole in der Inselmitte */
export interface InselZeichen { erkundet: boolean; berg: BergZeichen[]; mitteErz: boolean; mitteGold: boolean }

/**
 * Auf jeder erkundeten Insel ist bei jedem Zoom jede Art genau einmal markiert: nah als Schild am Berg, ab BERG_BIS –
 * und solange vom Berg noch nichts entdeckt ist – als Symbol in der Inselmitte. Noch nicht erkundete Inseln zeigen
 * wie bisher nur das Symbol in der Mitte, sobald man weit genug weg ist (ab = Abstand, ab dem Insel-Symbole erscheinen).
 */
export function inselZeichen(g: Game, id: number, dist: number, ab: number): InselZeichen {
  const isl = g.islands[id], lage = erzLage(isl), erk = erkundet(g, id);
  const berg = erk && dist < BERG_BIS ? bergZeichen(g, id).filter((z) => g.seen[g.idx(Math.floor(z.x), Math.floor(z.y))]) : [];
  const mitte = (art: 'erz' | 'gold') => (erk || dist >= ab) && !berg.some((z) => z.art === art);
  return { erkundet: erk, berg, mitteErz: !!lage && lage.stand !== 'leer' && mitte('erz'), mitteGold: isl.gold > 0 && mitte('gold') };
}

// ---------- Spielstand ----------

export const system: GameSystem = {
  id: 'erkunden',
  tick,
  save: (g) => [...st(g).done].sort((a, b) => a - b),
  load: (g, data) => {
    const s: State = { done: new Set(), neu: [], t: 0, berg: new Map() };
    states.set(g, s);
    if (Array.isArray(data)) {
      for (const v of data) if (Number.isInteger(v) && g.islands[v as number]) s.done.add(v as number);
      return;
    }
    // älterer Spielstand (schon gespielt): was schon entdeckt ist, gilt als erkundet
    if (g.time > 0) for (let k = 0; k < g.seen.length; k++) if (g.seen[k] && g.islandOf[k] >= 0) s.done.add(g.islandOf[k]);
  },
};
