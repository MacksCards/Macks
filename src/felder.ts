// Felder der Farmen und Plantagen und der nachgepflanzte Wald der Holzfäller (Paket L4) – nur Regeln, ohne Bilder.
//
// Ein Feld ist eine Kachel, die genau einem Betrieb gehört (g.feldVon[k] = Nummer des Betriebs, b.felder = seine
// Kacheln, g.feld[k] = Reife 0..1). Beim Bau legt der Betrieb so viele an, wie er für volle Arbeit braucht (feldBedarf),
// 5 Taler je Feld. Geerntet wird nur Reifes: Ein gemähtes Feld liefert eine Einheit in den Erntevorrat des Betriebs
// (b.ernte), jeder Arbeitsgang nimmt davon, was er braucht; danach wächst das Feld neu.
//
// Schnittstelle für die Darstellung: g.feldInfo(k), g.weideGenutzt(k) und die Signale ev.felder (angelegt/entfernt),
// ev.geerntet (gemäht) und ev.gepflanzt (Setzling des Holzfällers).
import { BUILDINGS } from './data';
import type { BuildingId } from './data';
import { T } from './world';
import type { Building, Game } from './game';

/** Preis je Feld in Talern */
export const FELD_PREIS = 5;
/** so viele Sekunden Arbeit deckt ein Feld im Umlauf ab (ein Feld liefert alle 100 s eine Einheit) */
const FELD_UMLAUF = 100;
/** Reifezeit bei voller Fruchtbarkeit (s): etwas kürzer als der Umlauf, damit ein Betrieb mit allen Feldern nie wartet
 *  (zwischen Mähen und nächstem Bedarf liegen der laufende Arbeitsgang und die Rundung auf ganze Arbeitsgänge) */
export const FELD_REIFE = 85;
/** Holzfäller: Abstand zwischen zwei Setzlingen (s); findet er keinen Platz, schaut er seltener nach */
export const PFLANZ_TAKT = 8;
const PFLANZ_WARTEN = 30;

/** Baut diese Art Felder an? */
export const hatFelder = (type: BuildingId): boolean => BUILDINGS[type].harvest?.res === 'feld';

/** So viele Felder braucht ein Betrieb dieser Art für volle Arbeit (0 = baut keine an) */
export function feldBedarf(type: BuildingId): number {
  const d = BUILDINGS[type];
  if (!d.prod || d.harvest?.res !== 'feld') return 0;
  return Math.ceil((d.harvest.per / d.prod.time) * FELD_UMLAUF - 1e-6);
}

/** Ergiebigkeit (0..1, ohne Fruchtbarkeit) mit n Feldern. Gemessen am genauen Bedarf, nicht am aufgerundeten: Vier Reben von
 *  gebrauchten 4,5 schaffen 89 %, nicht 80 % */
export function feldErtrag(type: BuildingId, n: number): number {
  const d = BUILDINGS[type];
  return d.prod && d.harvest?.res === 'feld' ? Math.min(1, n / ((d.harvest.per / d.prod.time) * FELD_UMLAUF)) : 0;
}

/** Freies Gras der Insel, nicht auf fremdem Land, nicht im Unentdeckten (auch für Setzlinge). sand = Sand zählt mit */
function grasFrei(g: Game, k: number, owner: number, insel: number, sand = false): boolean {
  return (g.tiles[k] === T.Gras || (sand && g.tiles[k] === T.Sand)) && !g.occ[k] && !g.roads[k] && !g.feldVon[k] && g.islandOf[k] === insel
    && (g.own[k] === owner || g.own[k] < 0) && (owner !== 0 || g.seen[k] === 1);
}

/** Darf hier ein neues Feld des Besitzers hin? Freies, nicht zu steiles Gras (am Bergfuß ist Fels) */
export function feldFrei(g: Game, k: number, owner: number, insel: number): boolean {
  return grasFrei(g, k, owner, insel) && !g.steil(k);
}

/** Darf ein Feld, das hier eben noch lag, wieder hin? Felder aus älteren Spielständen liegen auch auf Sand und am Hang */
export function feldWieder(g: Game, k: number, owner: number, insel: number): boolean {
  return grasFrei(g, k, owner, insel, true);
}

/** Wie viele Felder fände ein Betrieb hier (höchstens so viele, wie er braucht, und extra)? Schnell, für die Platzsuche */
export function feldPlatz(g: Game, type: BuildingId, x: number, y: number, owner: number, extra = 0): number {
  const need = feldBedarf(type) + extra, isl = g.inselBei(type, x, y);
  let n = 0;
  for (const k of g.workTiles(type, x, y)) if (feldFrei(g, k, owner, isl) && ++n >= need) break;
  return n;
}

/**
 * Die besten freien Kacheln für bis zu max neue Felder: zusammenhängend, nah am Hof und auf der Seite, die dem nächsten
 * Kontor oder Marktplatz abgewandt ist (dort kommt der Anschlussweg hin); die Weide eigener Schafe und Schweine nur, wenn
 * es nicht anders geht. have = Felder, die der Betrieb schon hat.
 */
export function feldWahl(g: Game, type: BuildingId, x: number, y: number, owner: number, max: number, have: readonly number[] = []): number[] {
  if (max <= 0) return [];
  const N = g.size, d = BUILDINGS[type], cx = x + d.size / 2, cy = y + d.size / 2;
  const isl = g.inselBei(type, x, y);
  let ux = 0, uy = 0, bd = Infinity;
  for (const o of g.buildings) {
    if (o.owner !== owner || o.island !== isl || (o.type !== 'kontor' && o.type !== 'markt')) continue;
    const [ox, oy] = g.center(o), e = Math.hypot(ox - cx, oy - cy);
    if (e < bd && e > 0.1) { bd = e; ux = (ox - cx) / e; uy = (oy - cy) / e; }
  }
  const cand: { k: number; c: number }[] = [];
  for (const k of g.workTiles(type, x, y)) {
    if (!feldFrei(g, k, owner, isl)) continue;
    const dx = (k % N) + 0.5 - cx, dy = ((k / N) | 0) + 0.5 - cy, r = Math.hypot(dx, dy);
    cand.push({ k, c: ((dx * ux + dy * uy) / r) * 1.2 + r * 0.35 + (g.weideGenutzt(k) ? 3 : 0) + (g.own[k] === owner ? 0 : 0.8) });
  }
  const mine = new Set(have), out: number[] = [];
  while (out.length < max && cand.length) {
    let bi = 0, bv = Infinity;
    for (let i = 0; i < cand.length; i++) {
      const { k, c } = cand[i];
      const adj = (mine.has(k - 1) ? 1 : 0) + (mine.has(k + 1) ? 1 : 0) + (mine.has(k - N) ? 1 : 0) + (mine.has(k + N) ? 1 : 0);
      const v = c - adj * 0.6;
      if (v < bv - 1e-9) { bv = v; bi = i; }
    }
    const k = cand[bi].k;
    cand.splice(bi, 1);
    mine.add(k); out.push(k);
  }
  return out;
}

/** Zusatz zur Rückfrage beim Abriss: Die Felder gehen mit, ihr Preis kommt nicht zurück ('' = keine Felder) */
export const abrissFelder = (n: number): string => (n ? ` ${n === 1 ? 'Ein Ackerfeld verschwindet' : `${n} Ackerfelder verschwinden`} mit – dafür gibt es keine Taler zurück.` : '');

/** So viele Sekunden braucht abgegrastes Gras, bis es nachgewachsen ist (Gegenstück: REGEN.weide in game.ts) */
export const WEIDE_NACH = 90;

/** Nehmen diese neuen Felder eigenen Schafen oder Schweinen die Weide weg? Der am stärksten betroffene Betrieb mit seiner
 *  Ergiebigkeit vorher und nachher (ab 3 Prozentpunkten Verlust), für den Hinweis beim Bauen; null = kaum oder keiner */
export function weideVerlust(g: Game, ks: readonly number[], owner = 0): { b: Building; vor: number; nach: number } | null {
  const neu = new Set(ks.filter((k) => g.weideGenutzt(k)));
  if (!neu.size) return null;
  let best: { b: Building; vor: number; nach: number } | null = null;
  for (const b of g.buildings) {
    const d = BUILDINGS[b.type];
    if (b.owner !== owner || d.harvest?.res !== 'weide' || !d.prod) continue;
    let alle = 0, weg = 0;
    for (const k of g.felderVon(b)) if (g.nutzbar(b, k)) { const v = 1 / g.weideTeiler(k); alle += v; if (neu.has(k)) weg += v; }
    const need = (d.harvest.per / d.prod.time) * WEIDE_NACH, vor = Math.min(1, alle / need), nach = Math.min(1, (alle - weg) / need);
    if (vor - nach >= 0.03 && (!best || vor - nach > best.vor - best.nach)) best = { b, vor, nach };
  }
  return best;
}

/** Setzling des Holzfällers: der beste freie Platz im Umkreis (am Waldrand, nah), -1 = keiner. Nicht auf Feldern und
 *  Weiden, nicht direkt neben Wegen oder Gebäuden (dort soll man bauen und gehen können) */
export function pflanzPlatz(g: Game, b: Building): number {
  const N = g.size, [cx, cy] = g.center(b);
  let best = -1, bv = -Infinity;
  for (const k of g.workTiles(b.type, b.x, b.y)) {
    if (!grasFrei(g, k, b.owner, b.island) || g.weideGenutzt(k)) continue;
    let nah = false, wald = 0;
    for (let j = -1; j <= 1 && !nah; j++) for (let i = -1; i <= 1; i++) {
      const q = k + j * N + i;
      if (g.occ[q] || g.roads[q]) { nah = true; break; }
      if (g.tiles[q] === T.Wald) wald++;
    }
    if (nah) continue;
    const v = Math.min(3, wald) - Math.hypot((k % N) + 0.5 - cx, ((k / N) | 0) + 0.5 - cy) * 0.4;
    if (v > bv) { bv = v; best = k; }
  }
  return best;
}

/** Holzfäller am Wegenetz pflanzen, solange ihr Wald nicht für volle Arbeit reicht (Obergrenze: Ergiebigkeit 100 %) */
export function pflegeWald(g: Game, dt: number) {
  for (const b of g.buildings) {
    if (BUILDINGS[b.type].harvest?.res !== 'baum' || b.pflanzt === false || b.off || b.eff >= 0.999 || !g.linked.has(b.id)) continue;
    b.pflanzT = (b.pflanzT ?? PFLANZ_TAKT) - dt;
    if (b.pflanzT > 0) continue;
    const k = pflanzPlatz(g, b);
    b.pflanzT = k >= 0 ? PFLANZ_TAKT : PFLANZ_WARTEN;
    if (k >= 0) g.setzling(k);
  }
}

/**
 * Alte Spielstände (vor den sichtbaren Feldern): Bisher teilten sich Farmen freies Gras und Strand im Umkreis. Jede bekommt
 * reife, kostenlose Felder – zuerst alle so viele, wie ihr Anteil bisher hergab, dann (ohne die Weiden) reihum bis zum Bedarf. Hat eine
 * keinen freien Platz mehr, rückt eine andere ein Feld weiter (Zuordnung mit Tauschketten), damit niemand schlechter dasteht.
 * Schafe und Schweine teilten sich das Gras bisher mit diesen Farmen (es zählte für beide): Sie dürfen weiter auf deren Felder
 * (b.stoppel = Nummern dieser Farmen). Neue Weiden und Farmen bekommen das nicht.
 */
export function felderUmstellen(g: Game, farms: readonly Building[]) {
  if (!farms.length) return;
  const N = g.size, teil = new Map<number, number>();
  const tiles = farms.map((b) => {
    const [cx, cy] = g.center(b);
    const dist = (k: number) => Math.hypot((k % N) + 0.5 - cx, ((k / N) | 0) + 0.5 - cy);
    const l = g.workTiles(b.type, b.x, b.y).filter((k) => (g.tiles[k] === T.Gras || g.tiles[k] === T.Sand) && !g.occ[k] && !g.roads[k] && !g.feldVon[k]);
    for (const k of l) teil.set(k, (teil.get(k) ?? 0) + 1);
    const wert = (k: number) => dist(k) + (g.weideGenutzt(k) ? 10 : 0) + (g.tiles[k] === T.Sand ? 5 : 0) + (g.steil(k) ? 8 : 0);
    return l.sort((a, c) => wert(a) - wert(c));
  });
  const bei = new Map<number, number>(); // Kachel → Nummer in farms
  const zahl = farms.map(() => 0);
  // bisheriger Anteil: zuerst bekommt jede ihre ganzen Felder (das geht immer auf), dann das angefangene als ganzes dazu,
  // damit möglichst keine Farm etwas verliert
  const anteil = tiles.map((l) => l.reduce((s, k) => s + 1 / teil.get(k)!, 0));
  const ganz = farms.map((b, i) => Math.min(feldBedarf(b.type), Math.floor(anteil[i] + 0.02)));
  const bisher = farms.map((b, i) => Math.min(feldBedarf(b.type), Math.ceil(anteil[i] - 0.02)));
  const nimm = (i: number, seen: Set<number>, weide: boolean): boolean => {
    for (const k of tiles[i]) if (!bei.has(k) && (weide || !g.weideGenutzt(k))) { bei.set(k, i); return true; }
    for (const k of tiles[i]) {
      if (seen.has(k) || !bei.has(k)) continue;
      seen.add(k);
      const j = bei.get(k)!;
      if (j !== i && nimm(j, seen, weide)) { bei.set(k, i); return true; }
    }
    return false;
  };
  // Die Weiden der Schafe und Schweine nur anrühren, wenn eine Farm sonst weniger hätte als bisher
  const voll = farms.map((b) => feldBedarf(b.type));
  for (const [ziel, weide] of [[ganz, false], [ganz, true], [bisher, false], [bisher, true], [voll, false]] as const) {
    for (let more = true; more;) {
      more = false;
      farms.forEach((_, i) => { if (zahl[i] < ziel[i] && nimm(i, new Set(), weide)) { zahl[i]++; more = true; } });
    }
  }
  farms.forEach((b, i) => {
    b.felder = tiles[i].filter((k) => bei.get(k) === i);
    for (const k of b.felder) { g.feldVon[k] = b.id; g.feld[k] = 1; }
  });
  const neu = new Set(farms.map((b) => b.id));
  for (const b of g.buildings) if (BUILDINGS[b.type].harvest?.res === 'weide') {
    const ids = new Set(g.felderVon(b).map((k) => g.feldVon[k]).filter((id) => neu.has(id)));
    if (ids.size) b.stoppel = [...ids];
  }
}
