// Prüft das Piratennest (src/piraten.ts, Paket M2) ohne Browser: Lage in 60 Zufallswelten, Entdecken, Verhandeln (Schutz,
// Nahrung, Auftrag gegen einen Gegner), Siedeln auf der Pirateninsel, Fahrten der Schiffe, Zerstören mit Beute,
// Startoption, Spielstand (neu und alt), Ausnutzen und Druck der Piraten.
// Ausführen im Projektordner:
//   npx esbuild scripts/piraten-test.ts --bundle --platform=node --outfile=/tmp/piraten-test.cjs && node /tmp/piraten-test.cjs
// scripts/daten/stand-vor-nest.json: Spielstände aus dem Spiel VOR dieser Änderung.
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { gunzipSync } from 'zlib';
import ALT from './daten/stand-vor-nest.json';
import { startInseln, zielInseln } from '../src/ai';
import { atWar, orderAttack, orderMove, pirates, protectionPrice, setWhiteFlag, shipAttack, spawnUnit } from '../src/combat';
import { BUILDINGS, SHIPS, type BuildingId, type GoodId } from '../src/data';
import { Game, HUMAN, type Building, type SaveData, type Ship } from '../src/game';
import { dorfLand, villages } from '../src/natives';
import {
  FUTTER, FUTTER_T, HEUER, RUHE, SCHATZ, SCHUTZ, SCHUTZ_MAX, amNest, anheuern, bekanntesNest, friedenVorbei, heuer, heuerPreis, kannFutter, kannHeuer, kannSchutz,
  nahrungBringen, nest, nestBau, nestOrt, nestRuhe, nestWeg, bezahltText, meldungVeraltet, schutzKaufen, schutzRest, siedeltBeiPiraten, verhandeln, type Nest,
} from '../src/piraten';
import { inselInfo, neuErkundet } from '../src/erkunden';
import { dockAt } from '../src/trade';
import { important, lange } from '../src/ueberblick';
import { T, WORLD_SIZES, groesseRang, rng } from '../src/world';

declare const process: { exitCode?: number };
declare const Buffer: { from(s: string, enc: string): Uint8Array };

let fails = 0;
const check = (name: string, ok: boolean, info = '') => { if (!ok) fails++; console.log(`${ok ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`); };
const run = (g: Game, sec: number, dt = 0.25) => { for (let i = 0; i < sec / dt; i++) g.tick(dt); };
const lauscher = (g: Game) => { const out: string[] = []; g.ev.message = (t: string) => { out.push(t); }; return out; };
const kopie = (g: Game) => Game.fromSave(JSON.parse(JSON.stringify(g.serialize())) as SaveData);
const hash = (a: ArrayLike<number>) => { let h = 7; for (let i = 0; i < a.length; i++) h = (Math.imul(h, 31) + a[i]) | 0; return h; };
/** ohne die Computergegner (für gezielte Versuche) */
const ruhig = (g: Game) => { for (const p of g.players) if (p.ai) p.brain = undefined; };

/** eigenes Schiff vor das Nest legen */
function hin(g: Game, n: Nest, type: Ship['type'] = 'handel_klein', guns = 0): Ship {
  const s: Ship = { id: g.nextId++, type, owner: HUMAN, name: 'Probe', x: n.anker[0], y: n.anker[1], dir: 0, path: [], slots: [{ g: null, n: 0 }, { g: null, n: 0 }, { g: null, n: 0 }], hp: SHIPS[type!].hp, guns, troops: [] };
  g.ships.push(s);
  return s;
}
function kontorBei(g: Game, island: number, owner: number): Building | null {
  const isl = g.islands[island];
  for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) if (g.canPlace('kontor', x, y, owner, true).ok) return g.placeNeutral('kontor', x, y, owner) ?? null;
  return null;
}
/** Welt mit Nest, Piraten schon unterwegs möglich */
function welt(seed = 3, zeit = 2000): { g: Game; n: Nest; msg: string[] } {
  const g = Game.create(seed, 3), msg = lauscher(g);
  ruhig(g);
  g.time = zeit; g.pirateT = 1e9;
  return { g, n: nest(g)!, msg };
}

// ---------- 1. 60 Zufallswelten ----------
{
  let da = 0, tabu = 0, rang = 0, klein = 0, land = 0, ueber = 0, hafen = 0, voll = 0, siedeln = 0, gleich = 0, fremd = 0, bekannt = 0, nah = 0, zeit = 0, wenig = 1e9;
  for (let i = 0; i < 60; i++) {
    const size = WORLD_SIZES[i % 3], seed = 500 + i * 61, gegner = 1 + (i % 3);
    const ohne = Game.create(seed, gegner, { weltgroesse: size, piraten: false });
    const t0 = performance.now(); const g = Game.create(seed, gegner, { weltgroesse: size }); zeit = Math.max(zeit, performance.now() - t0);
    const g2 = Game.create(seed, gegner, { weltgroesse: size });
    const n = nest(g);
    if (JSON.stringify(n) !== JSON.stringify(nest(g2)) || hash(g.tiles) !== hash(g2.tiles)) gleich++;
    if (!n) continue;
    da++;
    const isl = g.islands[n.island];
    if (isl.heimat || startInseln(g).includes(n.island) || zielInseln(g).includes(n.island) || villages(g).some((v) => v.island === n.island)) tabu++;
    if (groesseRang(isl.groesse) > 3) rang++;
    if (groesseRang(isl.groesse) <= 2) klein++;
    if (n.known || bekanntesNest(g)) bekannt++;
    const [sx, sy] = g.starts[HUMAN];
    if (Math.hypot(n.anker[0] - sx, n.anker[1] - sy) < g.size * 0.2) nah++;
    const alle = g.buildings.filter((b) => nestBau(b.type));
    if (n.tuerme.length !== 2 || n.huetten.length < 2 || alle.length !== 1 + n.tuerme.length + n.huetten.length) voll++;
    for (const b of alle) {
      const s = BUILDINGS[b.type].size;
      for (let j = 0; j < s; j++) for (let x = 0; x < s; x++) {
        const k = g.idx(b.x + x, b.y + j);
        if (g.tiles[k] === T.Wasser || g.tiles[k] === T.Berg || g.islandOf[k] !== n.island || g.own[k] !== n.owner) land++;
        if (g.occ[k] !== b.id) ueber++;
      }
    }
    const lab = g.seaLabel(), at = dockAt(g, g.byId.get(n.haupt)!);
    if (!at || lab[g.idx(Math.floor(n.anker[0]), Math.floor(n.anker[1]))] !== lab[g.idx(Math.floor(sx), Math.floor(sy))]) hafen++;
    // alles andere bleibt genau, wie es ohne Nest wäre
    let anders = 0;
    for (let k = 0; k < g.tiles.length; k++) if (g.tiles[k] !== ohne.tiles[k] && g.own[k] !== n.owner) anders++;
    if (anders || JSON.stringify(g.ships) !== JSON.stringify(ohne.ships) || g.nextId !== ohne.nextId || g.rng() !== ohne.rng() || JSON.stringify(g.islands) !== JSON.stringify(ohne.islands) || JSON.stringify(villages(g)) !== JSON.stringify(villages(ohne))) fremd++;
    // bester Platz für ein Kontor: wie viel eigenes Land gibt es daneben noch?
    let best = 0, plaetze = 0;
    g2.seen.fill(1);
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
      if (!g2.canPlace('kontor', x, y, HUMAN, true).ok) continue;
      if (plaetze++ % 7) continue;
      const k = g2.placeNeutral('kontor', x, y, HUMAN)!;
      let m = 0; for (let q = 0; q < g2.own.length; q++) if (g2.own[q] === HUMAN) m++;
      best = Math.max(best, m); g2.forceRemove(k);
    }
    wenig = Math.min(wenig, best);
    if (plaetze < 6 || best < 150) siedeln++;
  }
  check('60 Welten: überall genau ein Piratennest', da === 60, `${da} von 60, davon ${klein} auf kleinen Inseln`);
  check('nie auf Heimatinsel, erster Insel eines Gegners oder Dorfinsel', tabu === 0);
  check('nur auf kleinen (höchstens mittleren) Inseln, meist klein', rang === 0 && klein >= da * 0.8);
  check('weit weg vom Start des Spielers', nah === 0);
  check('Piratenkontor, zwei Türme, mindestens zwei Hütten', voll === 0);
  check('alles auf eigenem festem Land, nichts überlappt', land === 0 && ueber === 0);
  check('vom Meer aus erreichbar', hafen === 0);
  check('Insel bleibt besiedelbar', siedeln === 0, `mindestens ${wenig} Felder eigenes Land neben dem Nest`);
  check('am Anfang unbekannt', bekannt === 0);
  check('gleiche Nummer = gleiches Nest', gleich === 0);
  check('sonst genau dieselbe Welt wie ohne Piraten', fremd === 0);
  console.log(`  längstes Erzeugen einer Welt: ${zeit.toFixed(0)} ms`);
}

// ---------- 2. Startoption ----------
{
  const g = Game.create(5, 3, { piraten: false });
  check('Startoption „Piraten aus“: kein Nest', !nest(g) && !g.buildings.some((b) => nestBau(b.type)));
  const h = kopie(g);
  check('… auch nicht nach dem Laden', !nest(h));
  ruhig(h); h.time = 5000; run(h, 60);
  check('… und keine Piratenschiffe', !h.ships.some((s) => s.owner === pirates(h)?.id));
}

// ---------- 3. Entdecken ----------
{
  const g = Game.create(3, 3), msg = lauscher(g), n = nest(g)!;
  ruhig(g); run(g, 3);
  check('vorher keine Meldung', !msg.some((t) => /Piratennest/.test(t)) && !n.known);
  const s = g.myShips()[0];
  s.x = n.anker[0]; s.y = n.anker[1]; s.path = [];
  g.reveal(s.x, s.y, 8); run(g, 3);
  const m = msg.filter((t) => t.includes('Piratennest auf'));
  check('beim Anfahren: eine Meldung, Nest bekannt', m.length === 1 && n.known && !!bekanntesNest(g, n.island), m[0]);
  run(g, 5);
  check('… nur einmal', msg.filter((t) => t.includes('Piratennest auf')).length === 1);
  check('dort hinsegeln geht', (() => { const [x, y] = g.starts[HUMAN]; s.x = x; s.y = y; const at = dockAt(g, g.byId.get(n.haupt)!); return !!at && g.moveShip(s, at[0], at[1]); })());
}

{
  // Die Inselkarte wird beim ersten Anfahren genau einmal gezeichnet: Genau dann muss das Nest schon bekannt sein
  let anfahrten = 0, ohne = 0, falsch = 0, meldung = 0;
  for (let i = 0; i < 20; i++) for (const zumNest of [true, false]) {
    const g = Game.create(52000 + i * 97, 1), msg = lauscher(g), n = nest(g)!, isl = g.islands[n.island], b = g.byId.get(n.haupt)!, s = g.myShips()[0], lab = g.seaLabel();
    const meer = lab[g.idx(Math.floor(s.x), Math.floor(s.y))];
    ruhig(g);
    let da = false;
    for (let q = 0; q < 24 && !da; q++) { const w = i * 2.4 + q * 0.26, x = Math.floor(isl.cx + Math.cos(w) * 42), y = Math.floor(isl.cy + Math.sin(w) * 42); if (g.inMap(x, y) && lab[g.idx(x, y)] === meer) { s.x = x + 0.5; s.y = y + 0.5; da = true; } }
    if (!da) continue;
    s.path = []; g.reveal(s.x, s.y, 8); neuErkundet(g);
    const [zx, zy] = zumNest ? [b.x, b.y] : [isl.cx, isl.cy];
    g.moveShip(s, zx, zy);
    for (let f = 0; f < 60 * 90; f++) {
      g.tick(1 / 60);
      if (!s.path.length && f % 60 === 0) g.moveShip(s, zx, zy);
      if (!neuErkundet(g).includes(n.island)) continue;
      anfahrten++;
      if (!bekanntesNest(g, n.island)) ohne++;
      if (inselInfo(g, n.island)?.besitzer !== 'Piratennest') falsch++;
      if (msg.filter((t) => t.includes('Piratennest auf')).length !== 1) meldung++;
      break;
    }
  }
  check('erstes Anfahren: die Inselkarte zeigt das Nest sofort, nie „Unbesiedelt“', anfahrten >= 30 && !ohne && !falsch && !meldung, `${anfahrten} Anfahrten, ${ohne} ohne Nest, ${falsch} mit falschem Besitzer`);
}

// ---------- 4. Verhandeln ----------
{
  const { g, n } = welt(), me = g.players[HUMAN];
  const s = hin(g, n);
  check('unbewaffnetes Schiff am Nest darf verhandeln', amNest(g, s) && verhandeln(g, s).ok, verhandeln(g, s).reason ?? '');
  me.money = 4000; const p1 = protectionPrice(g); me.money = 40000; const p2 = protectionPrice(g);
  check('Schutz kostet mehr, je reicher man ist', p2 > p1 * 2, `${p1} bei 4 000, ${p2} bei 40 000 Talern`);
  me.money = 10000; const preis = protectionPrice(g);
  check('Schutz kaufen: Taler weg, 20 Minuten Ruhe', schutzKaufen(g, s).ok && me.money === 10000 - preis && Math.abs(schutzRest(g) - SCHUTZ) < 1 && !atWar(g, n.owner, HUMAN));
  run(g, 60);
  check('Restzeit läuft ehrlich ab', Math.abs(schutzRest(g) - (SCHUTZ - 60)) < 1);
  check('noch einmal kaufen verlängert', schutzKaufen(g, s).ok && Math.abs(schutzRest(g) - (2 * SCHUTZ - 60)) < 1);
  check('… aber nicht unbegrenzt im Voraus', !kannSchutz(g, s).ok && schutzRest(g) <= SCHUTZ_MAX, kannSchutz(g, s).reason);
  me.protectedUntil = 0;
  me.money = 10;
  check('ohne Taler kein Schutz', !schutzKaufen(g, s).ok && me.money === 10);
  g.shipAdd(s, 'nahrung', FUTTER_T - 1);
  check('zu wenig Nahrung reicht nicht', !kannFutter(g, s).ok, kannFutter(g, s).reason);
  g.shipAdd(s, 'nahrung', 6);
  const vor = g.shipCargo(s, 'nahrung');
  check('Nahrung bringen: Ladung weg, 10 Minuten Ruhe', nahrungBringen(g, s).ok && g.shipCargo(s, 'nahrung') === vor - FUTTER_T && Math.abs(schutzRest(g) - FUTTER) < 1 && me.money === 10);
  me.protectedUntil = g.time + 1;
  run(g, 3);
  check('danach ist man wieder Beute', schutzRest(g) === 0 && atWar(g, n.owner, HUMAN));
  // Kanonen und Soldaten
  const w = hin(g, n, 'krieg_klein', 6);
  check('Schiff mit Kanonen: nur unter weißer Flagge', !verhandeln(g, w).ok && (setWhiteFlag(g, w, true), verhandeln(g, w).ok));
  w.troops = [spawnUnit(g, 'infanterie', HUMAN, Math.floor(g.byId.get(n.haupt)!.x), Math.floor(g.byId.get(n.haupt)!.y)).id];
  check('mit Soldaten an Bord nicht', !verhandeln(g, w).ok, verhandeln(g, w).reason);
  g.ships = g.ships.filter((x) => x !== w); g.units = [];
  s.x += 9; check('von Weitem nicht', !verhandeln(g, s).ok); s.x = n.anker[0];
  // Siedeln
  me.money = 20000; schutzKaufen(g, s);
  check('Rückfrage nennt, was verloren geht', /noch 20 Minuten in Ruhe/.test(bezahltText(g)), bezahltText(g));
  const sm = lauscher(g), k = kontorBei(g, n.island, HUMAN)!;
  run(g, 2);
  const siedel = sm.find((m) => m.includes('Du siedelst')) ?? '';
  check('die Meldung sagt, dass die bezahlte Ruhe vorbei ist', /bezahlten Ruhe ist es vorbei/.test(siedel), siedel);
  check('… und bleibt stehen, solange man dort wohnt', important(siedel, 'bad') && !meldungVeraltet(g, siedel));
  check('wer dort siedelt, kann sich nicht freikaufen (Schutz endet)', siedeltBeiPiraten(g) && !kannSchutz(g, s).ok && !kannHeuer(g, s, 1).ok && schutzRest(g) === 0, kannSchutz(g, s).reason);
  g.forceRemove(k); run(g, 2);
  check('nach dem Wegzug wird sie weggeräumt', meldungVeraltet(g, siedel));
  sm.length = 0; kontorBei(g, n.island, HUMAN); run(g, 2);
  check('ohne bezahlte Ruhe ist davon keine Rede', sm.some((m) => m.includes('Du siedelst') && !m.includes('bezahlt')));
  g.forceRemove(g.kontor(HUMAN, n.island)!); run(g, 2);
  check('nach dem Wegzug wieder möglich', kannSchutz(g, s).ok);
}
{
  const { g, n } = welt(3, 300), s = hin(g, n);
  g.pirateT = 0;
  check('vor der Schonfrist verkaufen sie keinen Schutz (es wäre verschenkt)', !kannSchutz(g, s).ok && !kannHeuer(g, s, 1).ok, kannSchutz(g, s).reason);
}

// ---------- 5. Schiffe vor dem Nest: wer wird beschossen? ----------
{
  const { g, n } = welt();
  const s = hin(g, n), voll = s.hp!;
  run(g, 60);
  check('unbewaffnetes Schiff wird am Nest nicht beschossen', nestRuhe(g, s) && s.hp === voll);
  const f = hin(g, n, 'krieg_klein', 6); setWhiteFlag(g, f, true); const fv = f.hp!;
  run(g, 60);
  check('Kriegsschiff mit weißer Flagge auch nicht', f.hp === fv);
  setWhiteFlag(g, f, false); run(g, 30);
  check('Kriegsschiff ohne Flagge wird beschossen', (f.hp ?? 0) < fv);
  // Piratenschiff in der Nähe
  const { g: h, n: m } = welt();
  h.pirateT = 0;
  const a = hin(h, m); run(h, 5);
  check('auch ihre Schiffe lassen den Unterhändler in Ruhe', h.ships.some((x) => x.owner === m.owner) && a.hp === voll && !h.ships.some((x) => x.target === a.id));
  const fern = hin(h, m); fern.x = m.anker[0]; let weg = 0;
  for (let r = RUHE + 3; r < RUHE + 12 && !weg; r++) for (let i = 0; i < 24; i++) { const x = m.anker[0] + Math.cos(i / 24 * 6.283) * r, y = m.anker[1] + Math.sin(i / 24 * 6.283) * r; if (h.inMap(Math.floor(x), Math.floor(y)) && h.isWater(h.idx(Math.floor(x), Math.floor(y)))) { fern.x = x; fern.y = y; weg = 1; break; } }
  check('… weiter draußen nicht mehr', !nestRuhe(h, fern));
}

// ---------- 6. Gegen einen Gegner schicken ----------
{
  const { g, n, msg } = welt(3, 2000), me = g.players[HUMAN], s = hin(g, n);
  const k1 = kontorBei(g, g.islands.find((i) => !i.heimat && i.id !== n.island && groesseRang(i.groesse) >= 3 && !villages(g).some((v) => v.island === i.id))!.id, 1)!;
  me.money = 10000;
  const preis = heuerPreis(g);
  check('teurer als Schutz', preis > protectionPrice(g), `${preis} gegen ${protectionPrice(g)}`);
  check('Auftrag erteilen', anheuern(g, s, 1).ok && me.money === 10000 - preis && heuer(g)?.ziel === 1);
  check('währenddessen: nur dieser Gegner ist Beute', atWar(g, n.owner, 1) && !atWar(g, n.owner, HUMAN) && !atWar(g, n.owner, 2));
  check('kein zweiter Auftrag zugleich', !kannHeuer(g, s, 2).ok, kannHeuer(g, s, 2).reason);
  check('der Gegner erfährt nichts: kein Krieg, kein Ärger', !atWar(g, 1, HUMAN) && !(g.players[1].brain as { aerger?: number } | undefined)?.aerger);
  // sein Schiff vor seinem Kontor
  const at = dockAt(g, k1)!;
  const opfer: Ship = { id: g.nextId++, type: 'handel_klein', owner: 1, name: 'Opfer', x: at[0], y: at[1], dir: 0, path: [], slots: [{ g: 'holz', n: 30 }, { g: 'nahrung', n: 20 }], hp: SHIPS.handel_klein.hp, troops: [] };
  g.ships.push(opfer);
  let dran = false, meins = false;
  for (let i = 0; i < HEUER - 20 && !dran; i++) { run(g, 1); const p = g.ships.find((x) => x.owner === n.owner); if (p?.target === opfer.id) dran = true; if (p?.target === s.id) meins = true; }
  check('Piratenschiff fährt hin und greift dessen Schiff an', dran && !meins, `nach ${Math.round(g.time - 2000)} s`);
  run(g, 60);
  const r = msg.find((t) => /Piraten/.test(t) && t.includes(g.players[1].name));
  check('der Spieler erfährt vom Erfolg', !!r, r ?? msg.slice(-3).join(' | '));
  g.time = Math.max(g.time, heuer(g)?.bis ?? 0) + 1; run(g, 3);
  check('nach Ablauf endet der Auftrag mit Meldung', !heuer(g) && msg.some((t) => t.includes('Die Zeit ist um')) && atWar(g, n.owner, HUMAN));
}

{
  // leeres Schiff: Auch das erfährt der Auftraggeber; ohne Schiffe des Gegners gibt es keinen Auftrag
  const { g, n, msg } = welt(3, 2000), me = g.players[HUMAN], s = hin(g, n);
  me.money = 20000;
  g.ships = g.ships.filter((o) => o.owner !== 1);
  check('Gegner ohne Schiff: kein Auftrag, mit Grund', !kannHeuer(g, s, 1).ok && /kein Schiff/.test(kannHeuer(g, s, 1).reason ?? ''), kannHeuer(g, s, 1).reason);
  const leer: Ship = { id: g.nextId++, type: 'handel_klein', owner: 1, name: 'Leer', x: s.x + 4, y: s.y, dir: 0, path: [], slots: [{ g: null, n: 0 }], hp: SHIPS.handel_klein.hp, troops: [], safeUntil: g.time + 1500 };
  const [ax, ay] = n.anker;
  such: for (let r = 9; r < 20; r++) for (let i = 0; i < 24; i++) { const x = Math.floor(ax + Math.cos(i / 24 * 6.283) * r), y = Math.floor(ay + Math.sin(i / 24 * 6.283) * r); if (g.inMap(x, y) && g.seaLabel()[g.idx(x, y)] === g.seaLabel()[g.idx(Math.floor(ax), Math.floor(ay))]) { leer.x = x + 0.5; leer.y = y + 0.5; break such; } }
  g.ships.push(leer);
  check('Auftrag auch, wenn das Schiff gerade erst ausgeraubt war', anheuern(g, s, 1).ok);
  g.pirateT = 0; run(g, 240);
  const m = msg.filter((t) => t.includes('die Leer von'));
  check('leeres Schiff überfallen: ehrliche Meldung', m.length === 1 && /Geladen hatte sie nichts/.test(m[0]), m[0]);
  run(g, 330);
  check('… und nach einer Pause wieder', msg.filter((t) => t.includes('die Leer von')).length === 2);
}
{
  // Aufträge in einer gewachsenen Welt gegen jeden Gegner: Jeder bringt etwas, und das Piratenschiff steht nicht herum
  const zahl: string[] = []; let ohne = 0, fest = 0;
  for (const ziel of [1, 2, 3]) {
    const zufall = Math.random; Math.random = rng(77 + ziel);
    const g = Game.fromSave(JSON.parse(new TextDecoder().decode(gunzipSync(Buffer.from(ALT.spaet, 'base64')))) as SaveData), msg = lauscher(g), n = nest(g)!;
    run(g, 1); g.time = Math.max(g.time, 2000); g.players[HUMAN].money = 20000;
    const s = hin(g, n);
    s.safeUntil = 1e9;
    const los = anheuern(g, s, ziel), t0 = g.time;
    let steht = 0, max = 0, x = 0, y = 0;
    while (g.time < t0 + HEUER - 5) {
      run(g, 1);
      const p = g.ships.find((o) => o.owner === n.owner);
      if (!p) continue;
      // Kampf und Ausbessern im Nest zählen nicht
      const beschaeftigt = p.target !== undefined && g.time - (p.shotT ?? -99) < 5 || Math.hypot(p.x - n.anker[0], p.y - n.anker[1]) < 5;
      steht = p.x === x && p.y === y && !beschaeftigt ? steht + 1 : 0; max = Math.max(max, steht); x = p.x; y = p.y;
    }
    const m = msg.filter((t) => t.includes('haben für dich')).length;
    if (!los.ok || !m) ohne++;
    if (max > 20) fest++;
    zahl.push(`Gegner ${ziel}: ${m} Überfälle, längster Stillstand ${max} s`);
    Math.random = zufall;
  }
  check('Auftrag in gewachsener Welt: gegen jeden Gegner mindestens ein Überfall', ohne === 0, zahl.join('; '));
  check('… und das Piratenschiff bleibt nie lange stehen', fest === 0);
}

// ---------- 7. Fahrten: auslaufen, kreuzen, heimkehren, Ersatz ----------
{
  const { g, n } = welt(11, 2000);
  g.pirateT = 0; run(g, 1);
  const p = g.ships.find((s) => s.owner === n.owner)!;
  check('neues Piratenschiff läuft am Nest aus', !!p && Math.hypot(p.x - n.anker[0], p.y - n.anker[1]) < 3);
  let weit = 0, heim = 0, hafen = 0, t = 0;
  for (; t < 2400 && !hafen; t++) { run(g, 1, 0.5); const d = Math.hypot(p.x - n.anker[0], p.y - n.anker[1]); weit = Math.max(weit, d); if (weit > 15 && d < 4) { heim++; if (heim > 20) hafen = 1; } }
  check('es kreuzt draußen und kehrt zum Nest zurück', weit > 25 && hafen === 1, `${Math.round(weit)} Felder weit, zurück nach ${t} s`);
  p.hp = 10; run(g, 45);
  check('im Hafen wird ausgebessert', (p.hp ?? 0) > 10);
  g.ships = g.ships.filter((s) => s !== p); g.pirateT = 480; run(g, 470);
  const vor = g.ships.some((s) => s.owner === n.owner); run(g, 15);
  check('versenktes Schiff wird nach einer Weile ersetzt', !vor && g.ships.some((s) => s.owner === n.owner));
}

// ---------- 8. Nest zerstören ----------
{
  const zahl: string[] = [];
  let ok = 0, beute = 0, reste = 0;
  for (const seed of [3, 11, 42, 77, 123]) {
    const { g, n, msg } = welt(seed), me = g.players[HUMAN], haupt = g.byId.get(n.haupt)!;
    me.money = 1000;
    const flotte = [0, 1, 2].map(() => hin(g, n, 'krieg_klein', SHIPS.krieg_klein.kanonen));
    flotte.forEach((s) => shipAttack(g, s, haupt.id));
    let t = 0;
    for (; t < 600 && !nestWeg(g); t++) run(g, 1);
    const leben = flotte.filter((s) => g.ships.includes(s)).length;
    zahl.push(`${t} s/${leben} Schiffe`);
    if (nestWeg(g)) ok++;
    if (me.money >= 1000 + SCHATZ && msg.some((m) => /Piratennest auf .* ist zerstört! Beute/.test(m)) && (['alkohol', 'gewuerze', 'stoff', 'tabakwaren'] as GoodId[]).some((x) => g.ships.some((s) => g.shipCargo(s, x) > 0))) beute++;
    if (g.buildings.some((b) => nestBau(b.type)) || nest(g) || bekanntesNest(g)) reste++;
    if (seed === 3) {
      const wo = g.islands[n.island].name, weg = msg.find((m) => /ist zerstört! Beute/.test(m))!;
      const rot = ['🏴‍☠️ Piraten gesichtet! Sie überfallen Schiffe. Schutz kannst du an ihrem Nest kaufen, oder hisse die weiße Flagge.', `🏴‍☠️ Piratennest auf ${wo} entdeckt!`,
        '🏴‍☠️ Piraten haben die Probe überfallen und 5 t Ladung geraubt! Schutz, den du am Piratennest kaufst, hilft.', '🏴‍☠️ Du siedelst auf der Insel der Piraten! Freikaufen kannst du dich nicht, solange du dort wohnst.'];
      check('Warnungen vor dem Nest gelten danach als veraltet', rot.every((m) => meldungVeraltet(g, m)));
      check('… die Beute-Meldung nicht, sie steht lange und kommt zuletzt', !meldungVeraltet(g, weg) && lange(weg) >= 20000 && msg.indexOf(weg) > msg.findIndex((m) => m.includes('Sieg über die Piraten')));
      check('Triumphbogen und Sieg gibt es einmal', g.isUnlocked('triumphbogen' as BuildingId) && g.pirateSunk >= 3);
      g.ships = g.ships.filter((s) => s.owner !== n.owner); g.pirateT = 0; run(g, 900, 0.5);
      check('danach kommen keine neuen Piraten', !g.ships.some((s) => s.owner === n.owner));
      const h = kopie(g); ruhig(h); h.pirateT = 0; run(h, 30);
      check('… auch nicht nach Speichern und Laden, und kein neues Nest', nestWeg(h) && !h.buildings.some((b) => nestBau(b.type)) && !h.ships.some((s) => s.owner === n.owner));
    }
  }
  check('drei kleine Kriegsschiffe zerstören das Nest', ok === 5, zahl.join(', '));
  check('Beute: Taler und Waren an Bord, Meldung', beute === 5);
  check('vom Nest bleibt nichts stehen', reste === 0);
  // ein einzelnes kleines Kriegsschiff scheitert
  let allein = 0;
  for (const seed of [3, 11, 42]) { const { g, n } = welt(seed); const s = hin(g, n, 'krieg_klein', SHIPS.krieg_klein.kanonen); shipAttack(g, s, n.haupt); run(g, 400); if (nestWeg(g)) allein++; }
  check('ein einzelnes kleines Kriegsschiff schafft es nicht', allein === 0);
  // Soldaten
  let land = 0;
  for (const seed of [3, 11, 42]) {
    const { g, n } = welt(seed), b = g.byId.get(n.haupt)!, isl = n.island;
    const us = [];
    for (let r = 9; r < 24 && us.length < 14; r++) for (let y = b.y - r; y <= b.y + r && us.length < 14; y++) for (let x = b.x - r; x <= b.x + r && us.length < 14; x++) {
      if (!g.inMap(x, y) || Math.max(Math.abs(x - b.x), Math.abs(y - b.y)) !== r) continue;
      const k = g.idx(x, y); if (g.islandOf[k] !== isl || g.occ[k] || g.tiles[k] === T.Wasser || g.tiles[k] === T.Berg || g.tiles[k] === T.Wald) continue;
      us.push(spawnUnit(g, us.length % 3 ? 'infanterie' : 'kanonier', HUMAN, x, y));
    }
    orderAttack(g, us, n.haupt);
    run(g, 500);
    if (nestWeg(g)) land++;
    void orderMove;
  }
  check('14 Soldaten zerstören es auch', land === 3, `${land} von 3`);
  // Schutz und Angriff
  const { g, n } = welt(3), s = hin(g, n), me = g.players[HUMAN];
  me.money = 20000; schutzKaufen(g, s); friedenVorbei(g);
  check('Angriff beendet den gekauften Schutz', schutzRest(g) === 0);
  const w = hin(g, n, 'krieg_klein', 6); shipAttack(g, w, n.haupt); run(g, 20);
  check('nach einem Angriff reden sie erst einmal nicht', !verhandeln(g, s).ok && /angegriffen/.test(verhandeln(g, s).reason ?? ''), verhandeln(g, s).reason);
}

// ---------- 9. Spielstand ----------
{
  const { g, n } = welt(3), s = hin(g, n), me = g.players[HUMAN];
  run(g, 2); me.money = 20000; anheuern(g, s, 2); g.pirateT = 0; run(g, 200);
  const h = kopie(g);
  check('Speichern und Laden: Nest, Auftrag, Fahrten bleiben', JSON.stringify(nest(h)) === JSON.stringify(nest(g)) && JSON.stringify(heuer(h)) === JSON.stringify(heuer(g)) && JSON.stringify(h.serialize().ext?.piraten) === JSON.stringify(g.serialize().ext?.piraten));
  const kb = JSON.stringify(g.serialize().ext?.piraten).length;
  check('Zusatz im Spielstand ist klein', kb < 1500, `${kb} Zeichen`);
  ruhig(h); run(g, 120); run(h, 120);
  check('danach läuft es weiter', h.ships.some((x) => x.owner === n.owner));
}
for (const [name, gz] of [['nach 2 Minuten', ALT.frueh], ['nach 45 Minuten', ALT.spaet]] as const) {
  const d = JSON.parse(new TextDecoder().decode(gunzipSync(Buffer.from(gz, 'base64')))) as SaveData;
  const vor = d.buildings.length;
  const g = Game.fromSave(d), msg = lauscher(g), n = nest(g);
  check(`alter Spielstand ${name}: lädt, alles da`, g.buildings.filter((b) => !nestBau(b.type)).length === vor, `Nest: ${n ? g.islands[n.island].name : 'keins'}`);
  if (n) check('… Nest nur auf unentdeckter, unbesiedelter Insel', !g.islandSeen(n.island) && !g.buildings.some((b) => b.island === n.island && b.owner !== n.owner) && !villages(g).some((v) => v.island === n.island) && !n.known);
  const pir = g.players.filter((p) => p.pirate).length;
  run(g, 240);
  check('… läuft vier Minuten ohne Fehler, höchstens ein Spieler „Piraten“', pir <= 1 && !msg.some((t) => /undefined|NaN/.test(t)));
  const h = kopie(g);
  check('… Nest bleibt beim nächsten Laden dasselbe', JSON.stringify(nest(h)) === JSON.stringify(nest(g)));
}
{
  // alter Stand, alles entdeckt: kein Nest, Piraten wie früher
  const d = JSON.parse(new TextDecoder().decode(gunzipSync(Buffer.from(ALT.spaet, 'base64')))) as SaveData;
  const g1 = Game.fromSave(d); g1.seen.fill(1);
  const d2 = JSON.parse(JSON.stringify(g1.serialize())) as SaveData; delete d2.ext!.piraten;
  d2.buildings = d2.buildings.filter((b) => !nestBau(b.type));
  const g = Game.fromSave(d2); ruhig(g);
  check('alter Spielstand, alles entdeckt: kein Nest', !nest(g) && !nestWeg(g));
  g.ships = g.ships.filter((s) => s.owner !== pirates(g)?.id); g.time = Math.max(g.time, 2000); g.pirateT = 0; run(g, 5);
  check('… Piraten tauchen trotzdem auf wie früher', g.ships.some((s) => s.owner === pirates(g)?.id));
}

// ---------- 10. Computergegner lassen das Nest in Ruhe ----------
{
  let schaden = 0, land = 0;
  for (const seed of [21, 22]) {
    const g = Game.create(seed, 3), n = nest(g)!;
    run(g, 1800, 0.5);
    for (const id of [n.haupt, ...n.tuerme, ...n.huetten]) { const b = g.byId.get(id); if (!b || (b.hp ?? g.maxHp(b)) < g.maxHp(b)) schaden++; }
    if (g.units.some((u) => u.owner > 0 && u.ship === undefined && dorfLand(g, 0))) land++;
  }
  check('30 Minuten mit drei Gegnern: Nest unversehrt', schaden === 0 && land === 0);
}

console.log(fails ? `\n${fails} Prüfungen fehlgeschlagen` : '\nAlle Prüfungen bestanden');
if (fails) process.exitCode = 1;
