// Simulation der Computergegner ohne Browser – misst, ob sie wachsen, siedeln und rüsten wie geplant (Paket KI2).
//
// Was passiert: Viele Zufallswelten mit je drei Computergegnern (Händler, Eroberin, Baumeister) laufen bis zu
// 120 Spielminuten. Der Spieler baut selbst nichts; damit das Tempo der Gegner (höchstens Spieler-Einwohner
// × 1,3 + 150) trotzdem wie im Spiel wirkt, folgen seine Einwohner einer Kurve eines zügigen Spielers
// (SPIELER unten: 150 nach 30, 400 nach 60, 700 nach 90, 1 000 nach 120 Minuten; Burg und Türme ab Minute 40).
// Mit --passiv bleibt der Spieler bei 0 Einwohnern – dann zeigt die Simulation, dass die Gegner nicht davonziehen.
// Zu festen Zeitpunkten (20, 60, 90, 120 min) wird gezählt: Kasse, Einwohner, Häuser je Stufe, Kontore,
// Soldaten, Kriegsschiffe, Betriebe am Wegenetz, Hunger. Dazu die erste Vorwarnung jedes Gegners (Charakter).
//
// Ab Minute 40 (wenn sich der Spieler nach der Kurve wehren kann) setzt die Simulation ihm ein Kontor, einen
// Marktplatz und einige Häuser auf seine Heimatinsel – erst damit haben Angriffe der Gegner ein Ziel (KI2b).
//
// Ziele (Schwierigkeit „normal“, Spieler nach der Kurve):
//  - nach 60 min im Mittel mindestens 300 Einwohner, Kasse über 0 (höchstens 10 % im Minus),
//  - nach 90 min die ersten Bürger (mindestens 80 % der Gegner),
//  - nach 120 min mindestens eine zweite Insel (mindestens 80 % der Gegner),
//  - die Eroberin warnt im Mittel früher vor einem Krieg als der Händler,
//  - Rechenzeit: eine Bau-Entscheidung im Mittel unter 0,5 ms; der Anfangsstoß unter 5 ms.
// Dazu die Ziele Z1–Z6 aus dem Paket KI2b (am Ende als ✓/✗):
//  Z1 (--krieg) nach 30 min Krieg ≥ 2/3 der Gegner mit Soldaten, jede Eroberin; nach 60 min Krieg in ≥ 2/3 der Welten
//     mindestens eine Angriffswelle; im Mittel ≥ 1 Kriegsschiff je Welt; höchstens 10 % hungernde Häuser.
//  Z2 (Frieden) die Eroberin hat ab Minute 60 Soldaten und, sobald sie eine Werft hat, ein Kriegsschiff; kein Angriff
//     ohne Vorwarnung.
//  Z3 Ø ≥ 300 Einwohner nach 60 min, Bürger nach 90 min bei ≥ 2/3, Kaufleute nach 120 min bei ≥ 1/4, keine
//     festgefahrenen Städte, höchstens 10 % hungernde Häuser, keine Pleite.
//  Z4 Schiffe Ø ≥ 1,8 nach 120 min.   Z5 (--passiv) Ø 135–165 Einwohner.   Z6 KI je Spielschritt Ø ≤ 0,2 ms, höchstens 20 ms.
// „Festgefahren“: (a) die Häuser ab Siedlern liegen 30 Minuten lang mehr als 30 % unter ihrem Höchststand, (b) über
// 8 000 Taler in der Kasse und 20 Minuten lang nichts gebaut, (c) eine Ware liegt (fast) voll im Lager, während
// mindestens 5 Häusern der heutigen Stufe genau diese Ware fehlt, (d) (KI2e) mehr als 20 % der Häuser hungern länger als
// 15 Minuten am Stück, oder (e) (KI2e) über 3 000 Taler in der Kasse und länger als 20 Minuten weder ein Bau noch ein
// Aufstieg (außer an der Einwohnergrenze). Dazu die Zahl der Städte mit über 20 % hungernden Häusern je Zeitpunkt.
// Rechenzeit je Spielschritt: gemessen wird der ganze Schritt (Spiel + KI) und die KI allein (Bau-Entscheidung
// und Militär). Die Spitzen werden genannt.
//
// Starten (im Projektordner):
//   npx esbuild scripts/ki-sim.ts --bundle --platform=node --outfile=dist/ki-sim.cjs && node --expose-gc dist/ki-sim.cjs
// Optionen: --welten 12   --minuten 120   --wdh 3 (Wiederholungen der Startmessung)   --stufe leicht|normal|schwer
//           --passiv (Spieler ohne Einwohner)   --schnell (4 Welten, 60 min)   --liste (jede KI einzeln)
//           --hindernis (KI2f: je Zeitpunkt ab 90 min für jeden Gegner ohne Kaufleute, aber mit mindestens 10 Bürgerhäusern,
//                        was dem nächsten Schritt fehlt – als Tabelle über alle Welten; dazu je Gegner eine Zeile)
//           --krieg (R2-Fix2: in Minute 60 erklärt der Spieler allen Gegnern den Krieg – zeigt, wie sie dann rüsten:
//                    Soldaten und Kriegsschiffe nach 90 und 120 min)
// Der Zufall ist je Welt fest eingestellt: gleiche Optionen ergeben gleiche Zahlen (bis auf die Zeiten).
// --expose-gc räumt vor jeder Welt den Speicher auf, damit Reste der vorigen Welt die Zeiten nicht verfälschen.
// Zeiten: der kleinere Wert aus Wanduhr und Rechenzeit des Prozesses.

import { BUILDINGS, TIERS } from '../src/data';
import { Game, HUMAN, Player } from '../src/game';
import { denkzeit, persoenlichkeit, popGrenze, thinkAI } from '../src/ai';
import type { Brain } from '../src/ai';
import { declareWar, tickAIMilitary } from '../src/combat';
import { ledger } from '../src/stats';
import { T, rng } from '../src/world';
import type { Schwierigkeit } from '../src/game';

declare const process: { argv: string[]; exitCode?: number; cpuUsage(prev?: { user: number; system: number }): { user: number; system: number } };

// Ohne Browser gibt es keinen Speicher – das Spiel braucht ihn hier auch nicht.
const G = globalThis as unknown as Record<string, unknown>;
G.localStorage ??= { getItem: () => null, setItem() {}, removeItem() {} };

const arg = (name: string, def: number): number => {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 && process.argv[i + 1] !== undefined ? Number(process.argv[i + 1]) : def;
};
const sarg = (name: string, def: string): string => {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 && process.argv[i + 1] !== undefined ? process.argv[i + 1] : def;
};
const flag = (name: string) => process.argv.includes(`--${name}`);
const QUICK = flag('schnell');
const WORLDS = arg('welten', QUICK ? 4 : 12);
const MINUTES = arg('minuten', QUICK ? 60 : 120);
const REPS = Math.max(1, arg('wdh', 3));
const LIST = flag('liste');
const PASSIV = flag('passiv');
const KRIEG = flag('krieg');
const STUFE = sarg('stufe', 'normal') as Schwierigkeit;
const HINDERNIS = flag('hindernis');
const DT = 0.25; // wie im Spiel: Sekunden Spielzeit je Rechenschritt
const MARKS = [20, 60, 90, 120, 150, 180].filter((m) => m <= MINUTES);
if (!MARKS.includes(MINUTES)) MARKS.push(MINUTES);
const SEEDS = [1, 2, 3, 42, 99, 123, 777, 2024, 31337, 4711, 5555, 8080, 9999, 12345, 54321, 65432, 70000, 99999, 815657, 871090];
const seedOf = (i: number) => (i < SEEDS.length ? SEEDS[i] : 1000003 + i * 7919);

/** Einwohner eines zügigen Spielers (Minute → Einwohner), dazwischen gerade Linien */
const SPIELER: [number, number][] = [[0, 0], [5, 0], [30, 150], [60, 400], [90, 700], [120, 1000]];
function spielerEinwohner(min: number): number {
  if (PASSIV) return 0;
  for (let i = 1; i < SPIELER.length; i++) {
    const [m0, v0] = SPIELER[i - 1], [m1, v1] = SPIELER[i];
    if (min <= m1) return v0 + ((v1 - v0) * (min - m0)) / (m1 - m0);
  }
  return SPIELER[SPIELER.length - 1][1];
}

/** Rechenzeit einer Funktion in ms (kleinerer Wert aus Wanduhr und Prozess-Rechenzeit) */
function timed(fn: () => void): number {
  const c0 = process.cpuUsage(), a = performance.now();
  fn();
  const wall = performance.now() - a, c = process.cpuUsage(c0);
  return Math.min(wall, (c.user + c.system) / 1000);
}

interface World { g: Game; ais: Player[]; rec: { ms: number }; milT: number }

/** Neue Welt wie im Spiel; Kampf und Piraten würfeln – hier je Welt immer gleich.
 *  shift > 0 belegt vorher etwas Speicher, damit die Speicherbereinigung bei jeder Wiederholung
 *  an einer anderen Stelle einsetzt (sonst träfe sie immer denselben Denkschritt). */
function newWorld(seed: number, shift = 0): World {
  const gc = (globalThis as { gc?: () => void }).gc;
  gc?.();
  Math.random = rng(seed * 31 + 7);
  const g = Game.create(seed, 3, { schwierigkeit: STUFE });
  g.ev.message = () => {};
  // Einwohner des Spielers nach der Kurve (für das Tempo der Gegner und die Statistik)
  g.popByTier = () => { const r = TIERS.map(() => 0); r[0] = spielerEinwohner(g.time / 60); return r; };
  gc?.();
  const junk: number[][] = [];
  for (let i = 0; i < shift * 3000; i++) junk.push([i, i]);
  junk.length = 0;
  const rec = { ms: 0 };
  const recompute = g.recompute.bind(g);
  g.recompute = () => { rec.ms += timed(recompute); };
  return { g, ais: g.players.filter((p) => p.ai && p.brain), rec, milT: 0 };
}

interface StepTimes { all: number; ai: number; mil: number }

/** Was der Gegner im nächsten Denkschritt tut (für die Liste der langsamsten Entscheidungen) */
function art(g: Game, p: Player): string {
  const b = p.brain as Brain;
  if (b.phase !== 'aufbau') return b.phase;
  const turn = (b.turn ?? 0) + 1;
  if (b.erw && turn % 2 === 0) return `erweitern:${b.erw.step}`;
  if (g.buildings.some((o) => o.type === 'kontor' && o.owner === p.id && o.island !== b.island) && turn % 3 === 0) return 'kolonie';
  return 'heimat';
}

/** Ein Spielschritt. Die KI wird hier selbst aufgerufen (statt in g.tick), damit ihre Zeit genau messbar ist:
 *  Bau-Entscheidungen (thinkAI) jeden Schritt, das Militär (tickAIMilitary) alle 5 Spielsekunden wie im Spiel.
 *  Für jede echte Entscheidung (Denkzeit erreicht) kommt ein Rückruf. */
function step(w: World, onDecision: (p: Player, phase: string, ms: number, recMs: number, kind: string) => void): StepTimes {
  const { g, ais, rec } = w;
  // Spieler kann sich ab Minute 40 wehren (Burg und Türme) – wie ein zügiger Spieler
  if (!PASSIV && g.time >= 2400 && g.players[HUMAN].defendAt === undefined) g.players[HUMAN].defendAt = 2400;
  const brains = ais.map((p) => p.brain);
  for (const p of ais) p.brain = undefined;
  const tickMs = timed(() => g.tick(DT));
  ais.forEach((p, i) => { p.brain = brains[i]; });
  let ai = 0;
  for (const p of ais) {
    const before = p.brain!.t, phase = p.brain!.phase, kind = art(g, p);
    rec.ms = 0;
    const d = timed(() => thinkAI(g, p, DT));
    ai += d;
    if (before + DT >= denkzeit(p, g) - 1e-9 && p.brain!.t < before + DT - 1e-9) onDecision(p, phase, d, rec.ms, kind);
  }
  let mil = 0;
  w.milT += DT;
  if (w.milT > 5) { w.milT = 0; mil = timed(() => tickAIMilitary(g)); }
  return { all: tickMs + ai + mil, ai: ai + mil, mil };
}

interface Row {
  welt: number; name: string; art: string; geld: number; einw: number; grenze: number; haeuser: number; stufen: number[];
  kontore: number; soldaten: number; kriegsschiffe: number; schiffe: number; werft: boolean;
  betriebe: number; angeschl: number; arbeiten: number; hunger: number; arten: number;
}
function snapshot(g: Game, w: number, p: Player): Row {
  const bs = g.buildings.filter((b) => b.owner === p.id);
  const prod = bs.filter((b) => BUILDINGS[b.type].prod);
  const houses = bs.filter((b) => b.type === 'haus');
  const stufen = TIERS.map((_, t) => houses.filter((h) => h.tier === t).length);
  return {
    welt: w, name: p.name, art: persoenlichkeit(p).titel, geld: p.money,
    einw: houses.reduce((a, b) => a + b.residents, 0), grenze: popGrenze(g),
    haeuser: houses.length, stufen,
    kontore: bs.filter((b) => b.type === 'kontor').length,
    soldaten: g.units.filter((u) => u.owner === p.id).length,
    werft: bs.some((b) => b.type === 'werft' || b.type === 'grosswerft'),
    kriegsschiffe: g.ships.filter((s) => s.owner === p.id && (s.type ?? '').startsWith('krieg')).length,
    schiffe: g.ships.filter((s) => s.owner === p.id).length,
    betriebe: prod.length,
    angeschl: prod.filter((b) => g.linked.has(b.id)).length,
    arbeiten: prod.filter((b) => b.status === 'ok').length,
    hunger: houses.filter((b) => b.short.nahrung).length,
    arten: new Set(bs.map((b) => b.type)).size,
  };
}

const real0 = performance.now();

/** Spieler-Kontor, Marktplatz und einige Häuser auf seiner Heimatinsel (Ziel für Angriffe). true = Kontor steht */
function humanTown(g: Game): boolean {
  const home = g.islands.find((i) => i.heimat), ship = g.ships.find((s) => s.owner === HUMAN);
  if (!home || !ship) return false;
  // Baumaterial an Bord (Piraten können das Startschiff inzwischen ausgeraubt haben)
  ship.slots = [{ g: 'holz', n: 50 }, { g: 'werkzeug', n: 40 }, { g: null, n: 0 }, { g: null, n: 0 }];
  // Heimatinsel aufdecken (sonst „Noch unentdeckt“)
  for (let y = home.y0; y <= home.y1; y++) for (let x = home.x0; x <= home.x1; x++) if (g.islandOf[g.idx(x, y)] === home.id) g.seen[g.idx(x, y)] = 1;
  let done = false;
  for (let y = home.y0; y <= home.y1 && !done; y++) for (let x = home.x0; x <= home.x1 && !done; x++) {
    if (!g.canPlace('kontor', x, y, HUMAN, true).ok) continue;
    for (const [rx, ry] of g.ring({ type: 'kontor', x, y })) if (g.inMap(rx, ry) && g.tiles[g.idx(rx, ry)] === T.Wasser) { ship.x = rx + 0.5; ship.y = ry + 0.5; ship.path = []; break; }
    if (g.place('kontor', x, y, HUMAN).ok) done = true;
  }
  const k = g.kontor(HUMAN);
  if (!k) return false;
  g.unloadAll(ship);
  let markt = false;
  for (let r = 3; r < 10 && !markt; r++) for (let dy = -r; dy <= r && !markt; dy++) for (let dx = -r; dx <= r && !markt; dx++) markt = g.place('markt', k.x + dx, k.y + dy, HUMAN).ok;
  let n = 0;
  for (let dy = -8; dy <= 8 && n < 12; dy += 2) for (let dx = -8; dx <= 8 && n < 12; dx += 2) if (g.place('haus', k.x + dx, k.y + dy, HUMAN).ok) n++;
  return true;
}

/** Einwohner eines Gegners (alle Inseln) */
function aiPopOf(g: Game, owner: number): number {
  let n = 0;
  for (const b of g.buildings) if (b.owner === owner && b.type === 'haus') n += b.residents;
  return n;
}

/** Häuser, denen eine Ware ihrer heutigen Stufe wirklich fehlt (Bedarf, nicht alte Merker) */
function lacking(g: Game, owner: number, island: number, good: string): number {
  let n = 0;
  for (const h of g.buildings) if (h.owner === owner && h.island === island && h.type === 'haus' && (TIERS[h.tier].consumes as Record<string, number>)[good] && ((h.need as Record<string, number>)[good] ?? 1) < 0.6) n++;
  return n;
}

/** (KI2f) Was einem Gegner ohne Kaufleute, aber mit mindestens 10 Bürgerhäusern auf seiner Heimatinsel zum ersten
 *  Kaufmann fehlt – in der Reihenfolge, in der das Spiel prüft: Kirche/Badehaus (freigeschaltet? gebaut? erreicht die
 *  Häuser?), volle und zufriedene Häuser (sonst: was fehlt), Kakao, Baumaterial, Geld. Ergebnis: Hauptgrund und Einzelheiten
 *  (undefined = Gegner gehört nicht dazu). */
function hindernis(g: Game, p: Player): { grund: string; text: string } | undefined {
  const isl = (p.brain as Brain).island;
  const hs = g.buildings.filter((b) => b.owner === p.id && b.type === 'haus');
  if (hs.some((h) => h.tier >= 3)) return undefined;
  const bu = hs.filter((h) => h.island === isl && h.tier === 2);
  if (bu.length < 10) return undefined;
  const bs = g.buildings.filter((b) => b.owner === p.id && b.island === isl);
  const buerger = bu.reduce((a, h) => a + h.residents, 0), pop = g.maxPop(2, p.id);
  const l = g.lagerOf(p.id, isl) as Record<string, number> | null;
  const cnt = (f: (h: typeof bu[number]) => boolean) => bu.filter(f).length;
  const cov = (s: string) => cnt((h) => !!g.coverage.get(h.id)?.has(s as never));
  const voll = bu.filter((h) => h.residents >= TIERS[2].maxResidents), froh = voll.filter((h) => h.happy >= 0.85);
  // was den Häusern fehlt (Waren der heutigen Stufe, Dienste, Steuern), je Haus der Hauptgrund
  const lack = new Map<string, number>();
  for (const h of bu) if (h.happy < 0.85 || h.residents < TIERS[2].maxResidents) { const w = g.houseLack(h).replace(/ in der Nähe fehlt| fehlt/, ''); lack.set(w, (lack.get(w) ?? 0) + 1); }
  const lackTxt = [...lack].sort((a, b) => b[1] - a[1]).map(([a, n]) => `${a} ${n}`).join(', ');
  const block = new Map<string, number>();
  for (const h of bu) { const r = (g.upgradeBlocker(h) ?? 'bereit').replace(/\s*\(.*\)/, '').replace(/\d+/g, '#'); block.set(r, (block.get(r) ?? 0) + 1); }
  const kirchen = bs.filter((b) => b.type === 'kirche').length, baeder = bs.filter((b) => b.type === 'badehaus').length;
  const b = p.brain as Brain;
  const text = `Bürgerhäuser ${bu.length} (voll ${voll.length}, voll+froh ${froh.length}) · Bürger ${buerger}/${pop} · Kirche ${kirchen} (erreicht ${cov('kirche')}) · Badehaus ${baeder} (erreicht ${cov('badehaus')}) · Geld ${Math.round(p.money)} · Lager kakao ${Math.round(l?.kakao ?? 0)} stein ${Math.round(l?.stein ?? 0)} werkz ${Math.round(l?.werkzeug ?? 0)} holz ${Math.round(l?.holz ?? 0)} · Sperre ${g.kontor(p.id, isl)?.matLock ? `ja (${b.sperrGrund ?? '?'})` : 'nein'} · sparen ${b.sparZweck ?? '-'}/${b.sparziel ?? '-'} vorrang ${b.vorrang?.s ?? '-'} · fehlt den Häusern: ${lackTxt || '-'} · Aufstieg: ${[...block].sort((a, c) => c[1] - a[1]).map(([a, n]) => `${a} ${n}`).join(' | ')}`;
  let grund: string;
  const svc = (id: 'kirche' | 'badehaus', ab: number) => (pop < ab ? `${id === 'kirche' ? 'Kirche' : 'Badehaus'} noch gesperrt (unter ${ab} Bürgern)` : (id === 'kirche' ? kirchen : baeder) === 0 ? `${id === 'kirche' ? 'Kirche' : 'Badehaus'} nicht gebaut` : `${id === 'kirche' ? 'Kirche' : 'Badehaus'} erreicht nicht alle`);
  if (!froh.length) grund = `kein Haus voll und zufrieden (${[...lack].sort((a, c) => c[1] - a[1])[0]?.[0] ?? '?'})`;
  else if (!froh.some((h) => g.coverage.get(h.id)?.has('kirche'))) grund = svc('kirche', 150);
  else if (!froh.some((h) => g.coverage.get(h.id)?.has('kirche') && g.coverage.get(h.id)?.has('badehaus'))) grund = svc('badehaus', 210);
  else {
    const ready = froh.filter((h) => g.coverage.get(h.id)?.has('kirche') && g.coverage.get(h.id)?.has('badehaus'));
    const r = ready.map((h) => g.upgradeBlocker(h) ?? 'bereit');
    if (r.some((x) => /Kakao/.test(x))) grund = (l?.kakao ?? 0) < 1 ? 'Kakao fehlt' : 'zu wenig Kakao';
    else if (r.some((x) => /gesperrt/.test(x))) grund = 'Baumaterial gesperrt';
    else if (r.some((x) => /zum Ausbau/.test(x))) grund = `Material zum Ausbau (${r.find((x) => /zum Ausbau/.test(x))!.replace(/ zum Ausbau/, '').slice(0, 30)})`;
    else grund = 'Aufstieg läuft gerade';
  }
  return { grund, text };
}
const hindernisse = new Map<number, Map<string, number>>(); // Zeitpunkt → Grund → Zahl der Gegner
const handelSumme = new Map<string, number>(); // TEMP KI2f: Handel der Gegner je Ware und Art (Taler, alle Welten)
if (HINDERNIS) (globalThis as { __handel?: (o: number, g: string, t: number, art: string) => void }).__handel = (o, gd, t, a) => { if (o !== HUMAN) handelSumme.set(`${a}:${gd}`, (handelSumme.get(`${a}:${gd}`) ?? 0) + t); };
/** (KI2f) Kassenbuch der letzten 30 Minuten je Zeitpunkt, über alle Gegner summiert (Taler je Minute und Gegner) */
const kasse = new Map<number, { n: number; v: Record<string, number> }>();
/** (KI2f) Zustand der Betriebe je Zeitpunkt über alle Gegner (Art:Zustand → Zahl) */
const zustand = new Map<number, Map<string, number>>();
function kassenbuch(g: Game, p: Player, m: number) {
  const rows = ledger(g, p.id).slice(-30);
  if (!rows.length) return;
  const k = kasse.get(m) ?? { n: 0, v: {} };
  kasse.set(m, k);
  k.n++;
  const add = (key: string, v: number) => { k.v[key] = (k.v[key] ?? 0) + v / rows.length; };
  for (const r of rows) {
    add('Steuern', r.steuern.reduce((a, x) => a + x, 0)); add('Betriebe', r.betriebe); add('Dienste', r.dienste); add('Militär', r.militaer);
    add('Handel ein', r.handelEin); add('Handel aus', r.handelAus); add('Bauen/Sonst', r.sonstiges);
  }
}

// ---------- 1. Anfangsstoß: Start jeder Welt mehrmals, je Denkschritt die kürzeste Zeit ----------
const startMax: number[] = [];
const startMaxAll: number[] = [];
const founded: number[] = [];
let startCold = 0, startColdAll = 0, notFounded = 0;
for (let w = 0; w < WORLDS; w++) {
  const best = new Map<string, number>(), bestAll = new Map<string, number>();
  for (let r = 0; r < REPS; r++) {
    const world = newWorld(seedOf(w), r);
    const count = new Map<number, number>(), done = new Map<number, number>();
    while (world.g.time < 900 && done.size < world.ais.length) {
      step(world, (p, phase, ms, recMs) => {
        if (done.has(p.id)) return;
        const i = (count.get(p.id) ?? 0) + 1;
        count.set(p.id, i);
        const key = `${p.id}:${i}`, own = Math.max(0, ms - recMs);
        best.set(key, Math.min(best.get(key) ?? Infinity, own));
        bestAll.set(key, Math.min(bestAll.get(key) ?? Infinity, ms));
        if (w === 0 && r === 0) { startCold = Math.max(startCold, own); startColdAll = Math.max(startColdAll, ms); }
        if (phase !== 'aufbau' && p.brain!.phase === 'aufbau') done.set(p.id, world.g.time);
      });
    }
    if (r === 0) { founded.push(...done.values()); notFounded += world.ais.length - done.size; }
  }
  startMax.push(Math.max(0, ...best.values()));
  startMaxAll.push(Math.max(0, ...bestAll.values()));
}

// ---------- 2. Wachstum, Inseln, Militär über die ganze Spielzeit ----------
const rows = new Map<number, Row[]>(MARKS.map((m) => [m, []]));
const plan: number[] = []; // Bau-Entscheidungen: Rechenzeit der KI selbst (ohne Neuberechnung des Spiels)
const full: number[] = []; // Bau-Entscheidungen inklusive Neuberechnung nach dem Bauen
const allMs: number[] = []; // ganzer Spielschritt (Spiel + KI)
const aiMs: number[] = []; // KI je Spielschritt (Entscheidungen + Militär)
const milMs: number[] = []; // Militär der KI (alle 5 Spielsekunden)
const warn = new Map<string, number[]>(); // Charakter → Minute der ersten Vorwarnung (Infinity = keine)
const slow: { ms: number; kind: string; min: number; welt: number }[] = []; // langsamste Entscheidungen
let maxOver = 0; // größte Überschreitung der Einwohnergrenze (Anteil)
let humanKontor = 0; // Welten, in denen das Spieler-Kontor als Angriffsziel steht
const wellenWelt: number[] = [], seeWelt: number[] = []; // Angriffswellen je Welt (davon nur Kriegsschiffe)
const ohneWarnung = new Set<string>(); // Gegner mit Angriffswelle, die vorher nie gewarnt haben (darf nicht vorkommen)
let rebuilt = 0; // so oft hat der Spieler seine zerstörte Stadt wieder aufgebaut
let decisions = 0, locked = 0; // Bau-Entscheidungen und davon mit gesperrtem Baumaterial am Kontor
const stuck = new Map<string, string>(); // festgefahrene Städte: „Welt Charakter“ → Grund
const hungerStaedte = new Set<string>(); // (KI2e) Städte, die ab Minute 60 zu einem Zeitpunkt über 20 % hungernde Häuser hatten
const SAMPLE = 600; // alle 10 Spielminuten eine Probe für „festgefahren“
for (let w = 0; w < WORLDS; w++) {
  const world = newWorld(seedOf(w));
  const first = new Map<number, number>();
  let mark = 0, war = false, town = false, sampleT = SAMPLE, lostT: number | undefined;
  const hist = new Map<number, { up: number[]; built: number[]; money: number[] }>();
  // (KI2e) je Gegner: seit wann über 20 % der Häuser hungern, seit wann über 3 000 Taler in der Kasse, wann zuletzt gebaut
  // oder aufgestiegen wurde (Stand: Zahl der Gebäude, Summe der Stufen, höchste Gebäudenummer) – jede Spielminute geprüft
  const lauf = new Map<number, { hungerSeit?: number; reichSeit?: number; stand: string; standT: number }>();
  let minT = 60;
  while (mark < MARKS.length) {
    const t = step(world, (p, phase, d, recMs, kind) => {
      if (phase === 'aufbau') {
        plan.push(Math.max(0, d - recMs)); full.push(d);
        decisions++;
        if (world.g.kontor(p.id, (p.brain as Brain).island)?.matLock) locked++;
      }
      if (d - recMs > 4) { slow.push({ ms: d - recMs, kind, min: world.g.time / 60, welt: w }); slow.sort((a, b) => b.ms - a.ms); slow.length = Math.min(slow.length, 8); }
    });
    allMs.push(t.all); aiMs.push(t.ai);
    const g = world.g;
    if (!PASSIV && !town && g.time >= 2400) { town = true; if (humanTown(g)) humanKontor++; }
    // (KI2c) zerstört eine Welle die Stadt des Spielers, baut er sie nach 5 Minuten wieder auf (wie ein Spieler, der
    // weiterspielt) – sonst gäbe es nach der ersten Welle kein Ziel mehr, und weitere Wellen wären nicht messbar
    if (town && !g.kontor(HUMAN)) { lostT ??= g.time; if (g.time - lostT >= 300) { lostT = undefined; if (humanTown(g)) rebuilt++; } } else lostT = undefined;
    if (KRIEG && !war && g.time >= 3600) { war = true; for (const p of world.ais) declareWar(g, HUMAN, p.id); }
    if (t.mil) milMs.push(t.mil);
    for (const p of world.ais) if (!first.has(p.id) && (p.warnAt !== undefined || (p.war ?? []).includes(HUMAN))) first.set(p.id, g.time / 60);
    for (const p of world.ais) if (((p.brain as Brain).wellen ?? 0) > 0 && !first.has(p.id)) ohneWarnung.add(`${w}:${p.id}`);
    // (KI2e) jede Minute: dauerhafter Hunger (d) und volle Kasse ohne Bau oder Aufstieg (e)
    if (g.time >= minT) {
      minT += 60;
      for (const p of world.ais) {
        const key = `Welt ${w} ${persoenlichkeit(p).titel}`;
        let n = 0, tiers = 0, maxId = 0, homes = 0, hungry = 0;
        for (const b of g.buildings) if (b.owner === p.id) {
          n++; maxId = Math.max(maxId, b.id);
          if (b.type !== 'haus') continue;
          tiers += b.tier;
          if (b.island === (p.brain as Brain).island) { homes++; if (b.short.nahrung) hungry++; }
        }
        const l = lauf.get(p.id) ?? { stand: '', standT: g.time };
        lauf.set(p.id, l);
        const stand = `${n}:${tiers}:${maxId}`;
        if (stand !== l.stand) { l.stand = stand; l.standT = g.time; }
        if (homes >= 10 && hungry > homes * 0.2) l.hungerSeit ??= g.time; else l.hungerSeit = undefined;
        if (p.money > 3000) l.reichSeit ??= g.time; else l.reichSeit = undefined;
        if (stuck.has(key) || p.defeated) continue;
        if (l.hungerSeit !== undefined && g.time - l.hungerSeit > 900) stuck.set(key, `über 20 % hungernde Häuser seit Minute ${Math.round(l.hungerSeit / 60)} (${hungry} von ${homes}, Minute ${Math.round(g.time / 60)})`);
        else if (l.reichSeit !== undefined && g.time - Math.max(l.reichSeit, l.standT) > 1200 && aiPopOf(g, p.id) < popGrenze(g) * 0.9) stuck.set(key, `${Math.round(p.money)} Taler, 20 min weder Bau noch Aufstieg (Minute ${Math.round(g.time / 60)})`);
      }
    }
    // Proben für „festgefahren“
    if (g.time >= sampleT) {
      sampleT += SAMPLE;
      for (const p of world.ais) {
        const bs = g.buildings.filter((b) => b.owner === p.id);
        const h = hist.get(p.id) ?? { up: [], built: [], money: [] };
        hist.set(p.id, h);
        h.up.push(bs.filter((b) => b.type === 'haus' && b.tier >= 1).length);
        h.built.push(bs.length);
        h.money.push(p.money);
        const key = `Welt ${w} ${persoenlichkeit(p).titel}`, n = h.up.length;
        if (stuck.has(key)) continue;
        // (a) 30 min lang mehr als 30 % unter dem Höchststand davor (erst ab 10 Häusern ab Siedlern)
        if (n >= 4) {
          const peak = Math.max(...h.up.slice(0, n - 3));
          if (peak >= 10 && h.up.slice(n - 4).every((v) => v < peak * 0.7)) { stuck.set(key, `Häuser ab Siedlern ${peak} → ${h.up[n - 1]} (Minute ${Math.round(g.time / 60)})`); continue; }
        }
        // (b) über 8 000 Taler und 20 Minuten nichts gebaut – außer an der Einwohnergrenze (dort soll er nicht weiter wachsen)
        if (n >= 3 && h.money[n - 1] > 8000 && h.built[n - 1] <= h.built[n - 3] && aiPopOf(g, p.id) < popGrenze(g) * 0.9) { stuck.set(key, `${Math.round(p.money)} Taler, 20 min nichts gebaut (Minute ${Math.round(g.time / 60)})`); continue; }
        // (c) Ware fast voll im Lager, aber mindestens 5 Häusern der heutigen Stufe fehlt genau sie
        for (const k of bs.filter((b) => b.type === 'kontor')) {
          const l = g.lagerOf(p.id, k.island) as Record<string, number> | null, cap = g.capOf(p.id, k.island);
          if (!l) continue;
          for (const gd of ['nahrung', 'stoff', 'alkohol', 'tabakwaren', 'gewuerze', 'kakao', 'kleidung']) {
            const miss = l[gd] >= cap - 5 ? lacking(g, p.id, k.island, gd) : 0;
            if (miss >= 5 && !stuck.has(key)) stuck.set(key, `${gd} ${Math.round(l[gd])} t im Lager, ${miss} Häusern fehlt es (Minute ${Math.round(g.time / 60)})`);
          }
        }
      }
    }
    if (world.g.time >= MARKS[mark] * 60 - 1e-6) {
      for (const p of world.ais) {
        const r = snapshot(world.g, w, p);
        rows.get(MARKS[mark])!.push(r);
        if (HINDERNIS && MARKS[mark] >= 60) {
          kassenbuch(world.g, p, MARKS[mark]);
          const z = zustand.get(MARKS[mark]) ?? new Map<string, number>();
          zustand.set(MARKS[mark], z);
          for (const b of world.g.buildings) if (b.owner === p.id && BUILDINGS[b.type].prod) { const key = `${b.type}:${b.status}`; z.set(key, (z.get(key) ?? 0) + 1); z.set(`*:${b.status}`, (z.get(`*:${b.status}`) ?? 0) + 1); }
        }
        if (HINDERNIS && MARKS[mark] >= 90) {
          const h = hindernis(world.g, p);
          if (h) {
            const m = hindernisse.get(MARKS[mark]) ?? new Map<string, number>();
            hindernisse.set(MARKS[mark], m);
            m.set(h.grund, (m.get(h.grund) ?? 0) + 1);
            console.log(`  HINDERNIS Welt ${w} nach ${MARKS[mark]} min ${persoenlichkeit(p).titel}: ${h.grund} – ${h.text}`);
          }
        }
        if (MARKS[mark] >= 60) maxOver = Math.max(maxOver, r.einw / r.grenze - 1);
      }
      mark++;
    }
  }
  wellenWelt.push(world.ais.reduce((a, p) => a + ((p.brain as Brain).wellen ?? 0), 0));
  seeWelt.push(world.ais.reduce((a, p) => a + ((p.brain as Brain).seeW ?? 0), 0));
  for (const p of world.ais) {
    const k = persoenlichkeit(p).titel;
    if (!warn.has(k)) warn.set(k, []);
    warn.get(k)!.push(first.get(p.id) ?? Infinity);
  }
  if (LIST) for (const m of MARKS) for (const r of rows.get(m)!.filter((y) => y.welt === w)) {
    console.log(`  Welt ${r.welt} nach ${m} min ${r.name.padEnd(18)} ${r.art.padEnd(10)} Geld ${Math.round(r.geld).toString().padStart(6)} · Einw ${r.einw}/${Math.round(r.grenze)} · Häuser ${r.haeuser} [${r.stufen.join('/')}] · Kontore ${r.kontore} · Soldaten ${r.soldaten} · Kriegsschiffe ${r.kriegsschiffe} · Schiffe ${r.schiffe} · Betriebe ${r.betriebe}/${r.angeschl}/${r.arbeiten} · Hunger ${r.hunger}`);
  }
}

// ---------- Auswertung ----------
const de = (v: number, d = 0) => (Number.isFinite(v) ? v.toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d }) : 'nie');
const avg = (a: number[]) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0);
const q = (a: number[], p: number) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.min(s.length - 1, Math.floor(p * s.length))] : 0; };
const goals: [string, boolean][] = [];
/** Messwerte für die Ziele Z1–Z6 (KI2b) */
const Z = { einw60: 0, buerger90: 0, kauf: 0, kauf180: -1, sold90: 0, ero90: false, eroFrieden: 1, eroNavy: false, hunger: 0, minus: 0, schiffe: 0, navy: 0, einwEnd: 0 };

console.log(`\nComputergegner-Simulation: ${WORLDS} Welten × 3 Gegner, ${MINUTES} Spielminuten, Schwierigkeit „${STUFE}“, Spieler ${PASSIV ? 'passiv (0 Einwohner)' : 'nach der Kurve'}${KRIEG ? ', Krieg ab Minute 60' : ''}`);
for (const m of MARKS) {
  const r = rows.get(m)!;
  const minus = r.filter((x) => x.geld < 0).length;
  const pop = r.map((x) => x.einw);
  const hungry = r.reduce((a, x) => a + x.hunger, 0) / Math.max(1, r.reduce((a, x) => a + x.haeuser, 0));
  const tiers = TIERS.map((_, t) => avg(r.map((x) => x.stufen[t])));
  const buerger = r.filter((x) => x.stufen.slice(2).some((n) => n > 0)).length;
  const two = r.filter((x) => x.kontore >= 2).length;
  // (KI2e) Städte mit über 20 % hungernden Häusern
  const hungerStadt = r.filter((x) => x.haeuser >= 10 && x.hunger > x.haeuser * 0.2);
  if (m >= 60) for (const x of hungerStadt) hungerStaedte.add(`Welt ${x.welt} ${x.art}`);
  console.log(`\nNach ${m} min (Grenze der Einwohner ${de(r[0]?.grenze ?? 0)}):`);
  console.log(`  im Minus ${minus} von ${r.length} · Geld Ø ${de(avg(r.map((x) => x.geld)))}, kleinstes ${de(Math.min(...r.map((x) => x.geld)))}`);
  console.log(`  Einwohner Ø ${de(avg(pop))} (kleinste ${Math.min(...pop)}, größte ${Math.max(...pop)}) · Häuser Ø ${de(avg(r.map((x) => x.haeuser)), 1)} – je Stufe ${tiers.map((v) => de(v, 1)).join(' / ')}`);
  console.log(`  mit Soldaten ${r.filter((x) => x.soldaten > 0).length}/${r.length} · mit Kriegsschiff ${r.filter((x) => x.kriegsschiffe > 0).length}/${r.length} · mit Kaufleuten ${r.filter((x) => x.stufen.slice(3).some((n) => n > 0)).length}/${r.length}`);
  console.log(`  mit Bürgern ${buerger}/${r.length} · mit zweiter Insel ${two}/${r.length} · Kontore Ø ${de(avg(r.map((x) => x.kontore)), 1)} · Soldaten Ø ${de(avg(r.map((x) => x.soldaten)), 1)} · Kriegsschiffe Ø ${de(avg(r.map((x) => x.kriegsschiffe)), 1)} · Schiffe Ø ${de(avg(r.map((x) => x.schiffe)), 1)}`);
  console.log(`  Städte mit über 20 % hungernden Häusern: ${hungerStadt.length}/${r.length}${hungerStadt.length ? ' – ' + hungerStadt.map((x) => `Welt ${x.welt} ${x.art} ${x.hunger}/${x.haeuser}`).join(', ') : ''}`);
  console.log(`  Betriebe Ø ${de(avg(r.map((x) => x.betriebe)), 1)}, am Wegenetz ${de(avg(r.map((x) => x.angeschl)), 1)}, arbeiten ${de(avg(r.map((x) => x.arbeiten)), 1)} · Häuser mit Hunger ${de(hungry * 100)} % · Gebäudearten Ø ${de(avg(r.map((x) => x.arten)), 1)}`);
  const ero = r.filter((x) => x.art === 'Eroberin');
  const kauf = r.filter((x) => x.stufen.slice(3).some((n) => n > 0)).length;
  console.log(`  Gegner mit Soldaten ${r.filter((x) => x.soldaten > 0).length}/${r.length} · Eroberin mit Soldaten ${ero.filter((x) => x.soldaten > 0).length}/${ero.length}, mit Werft ${ero.filter((x) => x.werft).length}, davon mit Kriegsschiff ${ero.filter((x) => x.werft && x.kriegsschiffe > 0).length} · Kriegsschiffe je Welt ${de(r.reduce((a, x) => a + x.kriegsschiffe, 0) / WORLDS, 1)}`);
  if (m === 60) Z.einw60 = avg(pop);
  if (m === 90) { Z.buerger90 = buerger / r.length; if (KRIEG) { Z.sold90 = r.filter((x) => x.soldaten > 0).length / r.length; Z.ero90 = ero.every((x) => x.soldaten > 0); } }
  if (m >= 60 && !KRIEG) Z.eroFrieden = Math.min(Z.eroFrieden, ero.length ? ero.filter((x) => x.soldaten > 0).length / ero.length : 1);
  if (m >= 60) Z.hunger = Math.max(Z.hunger, hungry);
  if (m >= 60) Z.minus = Math.max(Z.minus, minus);
  if (m === 120) Z.kauf = kauf / r.length;
  if (m === 180) Z.kauf180 = kauf / r.length;
  if (m === MINUTES) {
    Z.schiffe = avg(r.map((x) => x.schiffe));
    Z.navy = r.reduce((a, x) => a + x.kriegsschiffe, 0) / WORLDS;
    Z.eroNavy = ero.every((x) => !x.werft || x.kriegsschiffe > 0);
    Z.einwEnd = avg(pop);
  }
  if (m === 60 && !PASSIV && STUFE === 'normal') {
    goals.push([`nach 60 min im Mittel mindestens 300 Einwohner (${de(avg(pop))})`, avg(pop) >= 300]);
    goals.push([`nach 60 min Kasse über 0 (im Minus: ${minus}/${r.length}, höchstens 10 %)`, minus <= r.length * 0.1]);
  }
  if (m === 90 && !PASSIV && STUFE === 'normal') goals.push([`nach 90 min die ersten Bürger (${buerger}/${r.length}, mindestens 80 %)`, buerger >= r.length * 0.8]);
  if (m === 120 && !PASSIV && STUFE === 'normal') goals.push([`nach 120 min eine zweite Insel (${two}/${r.length}, mindestens 80 %)`, two >= r.length * 0.8]);
  if (m >= 60) goals.push([`nach ${m} min höchstens 10 % im Minus (${minus}/${r.length})`, minus <= r.length * 0.1]);
  if (KRIEG && m > 60) {
    const armed = r.filter((x) => x.soldaten > 0 || x.kriegsschiffe > 0).length;
    goals.push([`im Krieg nach ${m} min gerüstet (Soldaten oder Kriegsschiff): ${armed}/${r.length}, mindestens zwei Drittel`, armed >= r.length * 2 / 3]);
  }
}
console.log(`\nTempo: größte Überschreitung der Einwohnergrenze ab Minute 60: ${de(maxOver * 100)} % (Häuser füllen sich noch, wenn die Grenze erreicht ist)`);
if (PASSIV) goals.push([`Spieler passiv: Gegner bleiben nahe der Grenze von 150 Einwohnern (höchstens + 60 %: ${de(maxOver * 100)} %)`, maxOver <= 0.6]);

console.log('\nErste Vorwarnung vor einem Krieg (Spielminute je Gegner; „nie“ = keine):');
const med = new Map<string, number>();
for (const [k, list] of warn) {
  med.set(k, q(list, 0.5));
  console.log(`  ${k.padEnd(10)} Median ${de(q(list, 0.5))} · ${list.map((v) => de(v)).join(', ')}`);
}
if (MINUTES >= 90 && !PASSIV) {
  // je Welt verglichen (dieselbe Welt, derselbe Spieler): wer warnt zuerst? („nie“ zählt als später)
  const E = warn.get('Eroberin') ?? [], H = warn.get('Händler') ?? [];
  let early = 0, late = 0;
  E.forEach((t, i) => { const h = H[i] ?? Infinity; if (t < h) early++; else if (h < t) late++; });
  console.log(`  je Welt: Eroberin früher in ${early}, Händler früher in ${late}, gleich (beide nie) in ${E.length - early - late} Welten`);
  goals.push([`Eroberin erklärt früher Krieg als der Händler (früher in ${early} Welten, später in ${late})`, early > late]);
}

const warm = WORLDS > 1 ? startMax.slice(1) : startMax;
const warmAll = WORLDS > 1 ? startMaxAll.slice(1) : startMaxAll;
const startWorst = Math.max(...warm);
console.log(`\nGründung: Kontor nach Ø ${de(avg(founded))} s (längstens ${de(Math.max(0, ...founded))} s; fairer Start: frühestens nach 3 bis 6 min), ohne Kontor geblieben: ${notFounded}`);
console.log('\nRechenzeit (Millisekunden):');
console.log(`  eine Bau-Entscheidung (nur die KI): Ø ${de(avg(plan), 3)} · 95 % unter ${de(q(plan, 0.95), 3)} · 99 % unter ${de(q(plan, 0.99), 3)} · höchstens ${de(q(plan, 1), 2)} (${plan.length} Entscheidungen)`);
console.log(`  mit Neuberechnung des Spiels nach dem Bauen: Ø ${de(avg(full), 3)} · 95 % unter ${de(q(full, 0.95), 3)} · höchstens ${de(q(full, 1), 2)}`);
console.log(`  Militär der KI (alle 5 s, alle Gegner): Ø ${de(avg(milMs), 3)} · 99 % unter ${de(q(milMs, 0.99), 3)} · höchstens ${de(q(milMs, 1), 2)}`);
console.log(`  KI je Spielschritt: Ø ${de(avg(aiMs), 3)} · 99,9 % unter ${de(q(aiMs, 0.999), 2)} · höchstens ${de(q(aiMs, 1), 2)} · Schritte über 2 ms: ${aiMs.filter((v) => v > 2).length}, über 5 ms: ${aiMs.filter((v) => v > 5).length} (von ${aiMs.length})`);
console.log(`  ganzer Spielschritt (Spiel + KI): Ø ${de(avg(allMs), 3)} · 99 % unter ${de(q(allMs, 0.99), 2)} · 99,9 % unter ${de(q(allMs, 0.999), 2)} · höchstens ${de(q(allMs, 1), 2)}`);
console.log(`  Anfangsstoß der KI (teuerster Denkschritt bis zur Gründung, kürzeste von ${REPS} Wiederholungen): höchstens ${de(startWorst, 2)}, Median ${de(q(warm, 0.5), 2)} · allererste Welt, Programm noch kalt: ${de(startCold, 2)}`);
console.log(`  dasselbe mit der Neuberechnung des Spiels beim Bauen des Kontors: höchstens ${de(Math.max(...warmAll), 2)}, Median ${de(q(warmAll, 0.5), 2)} · kalt: ${de(startColdAll, 2)}`);
if (slow.length) console.log(`  langsamste Entscheidungen (ohne Neuberechnung): ${slow.map((x) => `${de(x.ms, 1)} ms ${x.kind} (Welt ${x.welt}, Minute ${de(x.min)})`).join(' · ')}`);
goals.push([`KI-Entscheidung im Mittel unter 0,5 ms (${de(avg(plan), 3)})`, avg(plan) < 0.5]);
if (REPS >= 3) goals.push([`Anfangsstoß der KI unter 5 ms (${de(startWorst, 2)})`, startWorst < 5]);
else console.log('  (Der Anfangsstoß wird nur mit mindestens 3 Wiederholungen bewertet – ein einzelner Lauf streut durch fremde Last zu stark.)');
const lockShare = decisions ? locked / decisions : 0;
console.log(`\nBaumaterial am Kontor gesperrt in ${de(lockShare * 100)} % der Bau-Entscheidungen`);
console.log(`Spieler-Kontor als Angriffsziel ab Minute 40: ${humanKontor}/${WORLDS} Welten · Angriffswellen je Welt: ${wellenWelt.join(', ')} (davon nur Kriegsschiffe: ${seeWelt.join(', ')}) · Welten mit mindestens einer Welle ${wellenWelt.filter((v) => v > 0).length}/${WORLDS} · Spieler-Stadt wieder aufgebaut: ${rebuilt}-mal`);
console.log(`Angriffe ohne vorherige Vorwarnung: ${ohneWarnung.size}`);
console.log(`Städte mit über 20 % hungernden Häusern (ab Minute 60, zu einem der Zeitpunkte): ${hungerStaedte.size}${hungerStaedte.size ? ' – ' + [...hungerStaedte].join(', ') : ''}`);
console.log(`Festgefahrene Städte: ${stuck.size}${stuck.size ? ' – ' + [...stuck].map(([k, v]) => `${k}: ${v}`).join(' · ') : ''}`);
if (HINDERNIS) {
  console.log('\nHindernisse zum ersten Kaufmann (Gegner ohne Kaufleute, aber mit mindestens 10 Bürgerhäusern auf der Heimatinsel):');
  for (const m of MARKS.filter((x) => x >= 90)) {
    const h = hindernisse.get(m) ?? new Map<string, number>(), n = [...h.values()].reduce((a, v) => a + v, 0);
    const kauf = rows.get(m)!.filter((x) => x.stufen.slice(3).some((v) => v > 0)).length;
    console.log(`  nach ${m} min: mit Kaufleuten ${kauf}, betroffen ${n} – ${[...h].sort((a, b) => b[1] - a[1]).map(([a, v]) => `${a}: ${v}`).join(' · ') || '-'}`);
  }
  console.log(`Handel der Gegner je Ware (Taler je Minute und Gegner, ganze Zeit): ${[...handelSumme].sort((a, b) => a[1] - b[1]).map(([k, v]) => `${k} ${de(v / (WORLDS * 3 * MINUTES))}`).join(' · ')}`);
  console.log('Kassenbuch der Gegner (Mittel der letzten 30 Minuten, Taler je Minute und Gegner):');
  for (const [m, z] of zustand) console.log(`  Betriebe nach ${m} min: ${[...z].filter(([k]) => k.startsWith('*')).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k.slice(2)} ${v}`).join(' · ')} | nicht ok: ${[...z].filter(([k]) => !k.startsWith('*') && !k.endsWith(':ok')).sort((a, b) => b[1] - a[1]).slice(0, 14).map(([k, v]) => `${k} ${v}`).join(' · ')}`);
  for (const [m, k] of kasse) console.log(`  bis ${m} min: ${Object.entries(k.v).map(([a, v]) => `${a} ${de(v / k.n)}`).join(' · ')} · Summe ${de(Object.values(k.v).reduce((a, v) => a + v, 0) / k.n)}`);
}
const zielZ: [string, boolean][] = [];
const aiAvg = avg(aiMs), aiMax = q(aiMs, 1);
if (STUFE === 'normal' && !PASSIV) {
  if (KRIEG) {
    zielZ.push([`Z1 nach 30 min Krieg Gegner mit Soldaten ≥ 2/3 (${de(Z.sold90 * 100)} %), jede Eroberin (${Z.ero90 ? 'ja' : 'nein'})`, Z.sold90 >= 2 / 3 && Z.ero90]);
    if (MINUTES >= 120) zielZ.push([`Z1 Welten mit Angriffswelle ≥ 2/3 (${wellenWelt.filter((v) => v > 0).length}/${WORLDS})`, wellenWelt.filter((v) => v > 0).length >= WORLDS * 2 / 3]);
    zielZ.push([`Z1 Kriegsschiffe je Welt ≥ 1 (${de(Z.navy, 1)})`, Z.navy >= 1]);
    zielZ.push([`Z1 hungernde Häuser ≤ 10 % (höchstens ${de(Z.hunger * 100)} %)`, Z.hunger <= 0.1]);
  } else {
    zielZ.push([`Z2 Eroberin ab Minute 60 mit Soldaten (kleinster Anteil ${de(Z.eroFrieden * 100)} %)`, Z.eroFrieden >= 1]);
    zielZ.push([`Z2 Eroberin mit Werft hat ein Kriegsschiff (nach ${MINUTES} min: ${Z.eroNavy ? 'ja' : 'nein'})`, Z.eroNavy]);
  }
  zielZ.push([`Z2 kein Angriff ohne Vorwarnung (${ohneWarnung.size})`, ohneWarnung.size === 0]);
  zielZ.push([`Z3 Ø ≥ 300 Einwohner nach 60 min (${de(Z.einw60)})`, Z.einw60 >= 300]);
  if (MINUTES >= 90) zielZ.push([`Z3 Bürger nach 90 min bei ≥ 2/3 (${de(Z.buerger90 * 100)} %)`, Z.buerger90 >= 2 / 3]);
  if (MINUTES >= 120) zielZ.push([`Z3 Kaufleute nach 120 min bei ≥ 1/4 (${de(Z.kauf * 100)} %)`, Z.kauf >= 0.25]);
  if (MINUTES >= 180) zielZ.push([`Z3 Kaufleute nach 180 min bei ≥ 1/2 (${de(Z.kauf180 * 100)} %)`, Z.kauf180 >= 0.5]);
  zielZ.push([`Z3 keine festgefahrene Stadt (${stuck.size})`, stuck.size === 0]);
  zielZ.push([`Z3 hungernde Häuser ab Minute 60 ≤ 10 % (höchstens ${de(Z.hunger * 100)} %)`, Z.hunger <= 0.1]);
  zielZ.push([`Z3 keine Pleite (im Minus ab Minute 60 höchstens ${Z.minus})`, Z.minus === 0]);
  if (MINUTES >= 120) zielZ.push([`Z4 Schiffe Ø ≥ 1,8 nach 120 min (${de(Z.schiffe, 2)})`, Z.schiffe >= 1.8]);
}
if (PASSIV) zielZ.push([`Z5 Spieler passiv: Ø 135–165 Einwohner am Ende (${de(Z.einwEnd)})`, Z.einwEnd >= 135 && Z.einwEnd <= 165]);
zielZ.push([`Z6 KI je Spielschritt Ø ≤ 0,2 ms (${de(aiAvg, 3)})`, aiAvg <= 0.2]);
zielZ.push([`Z6 KI je Spielschritt höchstens 20 ms (${de(aiMax, 1)})`, aiMax <= 20]);
console.log(`Zusammenfassung „${STUFE}“: Einwohner Ø nach ${MINUTES} min ${de(Z.einwEnd)} · Soldaten Ø ${de(avg(rows.get(MINUTES)!.map((x) => x.soldaten)), 1)} · Kriegsschiffe je Welt ${de(Z.navy, 1)} · Schiffe Ø ${de(Z.schiffe, 2)}`);
console.log('\nZiele KI2b:');
for (const [t, ok] of zielZ) console.log(`  ${ok ? '✓' : '✗'} ${t}`);
console.log('\nZiele:');
for (const [t, ok] of goals) console.log(`  ${ok ? '✓' : '✗'} ${t}`);
console.log(`\n(Laufzeit ${de((performance.now() - real0) / 1000, 1)} s)`);
if (goals.some(([, ok]) => !ok)) process.exitCode = 1;
