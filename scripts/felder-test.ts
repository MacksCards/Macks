// Logiktest der sichtbaren Felder und des nachpflanzenden Holzfällers (Paket L4) ohne Browser: Felder beim Bau, Preis und
// Geldgrenze, Reifen und Ernten, gleiche Dauerleistung wie vorher, Überbauen, Abriss, Rückgängig, Feld-Werkzeug, Weiden,
// Setzlinge, Spielstände (auch von vor den Feldern), Computergegner, Rechenzeit.
// Ausführen im Projektordner:
//   npx esbuild scripts/felder-test.ts --bundle --platform=node --outfile=/tmp/felder-test.cjs && node /tmp/felder-test.cjs
// Beendet sich mit Fehlercode 1, wenn eine Prüfung fehlschlägt.
// scripts/daten/stand-vor-feldern.json: Spielstand und gemessene Dauerleistung aus dem Spiel VOR dieser Änderung.
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { gunzipSync } from 'zlib';
import ALT from './daten/stand-vor-feldern.json';
import { BUILDINGS, BuildingId, GOODS } from '../src/data';
import { FELD_PREIS, abrissFelder, feldBedarf, feldErtrag, hatFelder, weideVerlust } from '../src/felder';
import { Building, Game, HUMAN, SaveData } from '../src/game';
import { PFLANZEN, T } from '../src/world';

declare const process: { exitCode?: number };
declare const Buffer: { from(s: string, enc: string): Uint8Array };

let fails = 0;
const check = (name: string, cond: boolean, info = '') => {
  if (!cond) fails++;
  console.log(`${cond ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`);
};

const FARMEN = (Object.keys(BUILDINGS) as BuildingId[]).filter(hatFelder);

/** Spiel mit Kontor auf einer großen Insel; alle Pflanzen wachsen dort voll */
function setup(seed = 4242) {
  const g = Game.create(seed, 0);
  g.money = 1e6;
  g.seen.fill(1);
  const ship = g.myShips()[0];
  for (const isl of [...g.islands].filter((i) => i.land >= 1500).sort((a, b) => Math.hypot(a.cx - ship.x, a.cy - ship.y) - Math.hypot(b.cx - ship.x, b.cy - ship.y))) {
    let best: [number, number, number] | null = null;
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
      if (!g.canPlace('kontor', x, y, 0, true).ok) continue;
      let n = 0;
      for (let j = -9; j <= 9; j++) for (let i = -9; i <= 9; i++) if (g.tile(x + 1 + i, y + 1 + j) === T.Gras) n++;
      if (!best || n > best[2]) best = [x, y, n];
    }
    if (!best) continue;
    for (const [rx, ry] of g.ring({ type: 'kontor', x: best[0], y: best[1] })) if (g.tiles[g.idx(rx, ry)] === T.Wasser) { ship.x = rx + 0.5; ship.y = ry + 0.5; break; }
    if (g.place('kontor', best[0], best[1]).ok) {
      const k = g.kontor()!, l = g.lagerOf(HUMAN, k.island)!;
      fill(g, k);
      for (const p of Object.keys(PFLANZEN) as (keyof typeof PFLANZEN)[]) g.islands[k.island].frucht[p] = 100;
      return { g, k, l };
    }
  }
  throw new Error('kein Platz für ein Kontor');
}
const fill = (g: Game, k: Building) => { const l = g.lagerOf(HUMAN, k.island)!; for (const gd of GOODS) l[gd.id] = 25; };

/** Bauplatz mit der besten Ergiebigkeit nahe am Kontor */
function spot(g: Game, type: BuildingId, k: Building, dmax = 16, eff = 20): [number, number] {
  const [kx, ky] = g.center(k), s = BUILDINGS[type].size / 2;
  let best: [number, number] | null = null, bd = 1e9;
  for (let y = Math.floor(ky - dmax); y <= ky + dmax; y++) for (let x = Math.floor(kx - dmax); x <= kx + dmax; x++) {
    if (!g.canPlace(type, x, y).ok) continue;
    const d = Math.hypot(x + s - kx, y + s - ky) + (1 - g.siteEfficiency(type, x, y)) * eff;
    if (d < bd) { bd = d; best = [x, y]; }
  }
  if (!best) throw new Error(`kein Platz für ${type}`);
  return best;
}
function put(g: Game, type: BuildingId, k: Building, dmax = 16, eff = 20): Building {
  g.unlocked.add(type); fill(g, k);
  const [x, y] = spot(g, type, k, dmax, eff), r = g.place(type, x, y);
  if (!r.ok) throw new Error(`${type}: ${r.reason}`);
  return g.buildingAt(x, y)!;
}
const run = (g: Game, s: number, each?: () => void) => { for (let i = 0; i < s * 4; i++) { g.tick(0.25); each?.(); } };
const xy = (g: Game, k: number): [number, number] => [k % g.size, Math.floor(k / g.size)];
/** Stimmen Karte und Betriebe überein? Jedes Feld gehört genau einem Betrieb, liegt auf freiem Land */
function sauber(g: Game): string {
  let n = 0;
  for (const b of g.buildings) for (const k of b.felder ?? []) {
    n++;
    if (g.feldVon[k] !== b.id) return `Feld ${k} gehört ${g.feldVon[k]} statt ${b.id}`;
    if (g.occ[k] || g.roads[k] || g.tiles[k] === T.Wald || g.tiles[k] === T.Wasser) return `Feld ${k} ist belegt`;
  }
  let m = 0;
  for (const v of g.feldVon) if (v) m++;
  return n === m ? '' : `${n} Felder in Betrieben, ${m} auf der Karte`;
}
const save = (g: Game) => JSON.parse(JSON.stringify(g.serialize())) as SaveData;

console.log('--- Regel 1: Felder beim Bau');
{
  const { g, k } = setup();
  const [x, y] = (g.unlocked.add('getreidefarm'), spot(g, 'getreidefarm', k));
  const plan = g.feldPlan('getreidefarm', x, y), eff = g.siteEfficiency('getreidefarm', x, y), geld = g.money;
  let signal: readonly number[] = [];
  g.ev.felder = (ks) => { signal = ks; };
  g.place('getreidefarm', x, y);
  const b = g.buildingAt(x, y)!, preis = (BUILDINGS.getreidefarm.cost.taler ?? 0) + 10 * FELD_PREIS;
  check('Farm legt so viele Felder an, wie sie braucht', b.felder!.length === 10 && feldBedarf('getreidefarm') === 10, `${b.felder!.length}`);
  check('Preis: Gebäude + 5 Taler je Feld', geld - g.money === preis, `${geld - g.money} von ${preis}`);
  check('Vorschau zeigt genau diese Felder und diese Ergiebigkeit', JSON.stringify(plan) === JSON.stringify(b.felder) && Math.abs(eff - b.eff) < 1e-6 && b.eff === 1);
  check('Signal für die Darstellung kommt', signal.length === 10);
  check('Felder: freies Gras im Umkreis', b.felder!.every((f) => g.tiles[f] === T.Gras && g.workTiles(b.type, b.x, b.y).includes(f)) && !sauber(g), sauber(g));
  const set = new Set(b.felder), los = b.felder!.filter((f) => ![f - 1, f + 1, f - g.size, f + g.size].some((o) => set.has(o)));
  check('Felder hängen zusammen', los.length === 0, `${los.length} einzelne`);
  check('Bedarf je Sorte', FARMEN.every((t) => feldBedarf(t) >= 5 && feldBedarf(t) <= 10), FARMEN.map((t) => `${t} ${feldBedarf(t)}`).join(', '));
  // zu wenig Geld
  const [x2, y2] = spot(g, 'getreidefarm', k);
  g.money = (BUILDINGS.getreidefarm.cost.taler ?? 0) + 17;
  fill(g, k);
  g.place('getreidefarm', x2, y2);
  const c = g.buildingAt(x2, y2)!;
  check('Zu wenig Geld: so viele Felder wie bezahlbar', c.felder!.length === 3 && g.money === 2, `${c.felder!.length} Felder, ${g.money} Taler übrig`);
  check('Ergiebigkeit entspricht den Feldern', Math.abs(c.eff - 0.3) < 1e-6, `${c.eff}`);
}

{
  // Bergfuß: keine Felder auf den Fels (mindestens zwei Nachbarkacheln Berg)
  const g = Game.create(23, 0), N = g.size;
  g.seen.fill(1);
  const berge = (k: number) => [-N - 1, -N, -N + 1, -1, 1, N - 1, N, N + 1].filter((d) => g.tiles[k + d] === T.Berg).length;
  let plaetze = 0, felder = 0, steil = 0, hang = 0;
  for (let y = 2; y < N - 5; y += 2) for (let x = 2; x < N - 5; x += 2) {
    const kreis = g.tiles[g.idx(x, y)] === T.Gras ? g.workTiles('getreidefarm', x, y) : [];
    if (!kreis.some((k) => g.tiles[k] === T.Berg)) continue;
    plaetze++; hang += kreis.filter((k) => g.tiles[k] === T.Gras && berge(k) >= 2).length;
    for (const k of g.feldPlan('getreidefarm', x, y)) { felder++; if (berge(k) >= 2) steil++; }
  }
  check('Keine Felder auf steilem Fels am Bergfuß', plaetze > 50 && hang > 50 && felder > 200 && steil === 0, `${plaetze} Plätze am Berg, ${felder} Felder, ${steil} steil`);
}

{
  // gesperrter Platz: der Boden bleibt, wie er ist (belegt, außerhalb des Gebiets, Ecke im Wasser oder am Berg)
  const { g } = setup();
  g.unlocked.add('getreidefarm');
  const N = g.size, gute = new Map<string, number>();
  let n = 0, falsch = 0, ecke = 0;
  for (let y = 2; y < N - 5; y++) for (let x = 2; x < N - 5; x++) {
    const c = g.canPlace('getreidefarm', x, y);
    if (c.ok || g.own[g.idx(x, y)] > 0) continue;
    const e = feldErtrag('getreidefarm', g.feldPlan('getreidefarm', x, y).length);
    n++;
    if (g.own[g.idx(x, y)] === HUMAN && Math.abs(e - g.siteEfficiency('getreidefarm', x, y)) > 1e-6) falsch++;
    if (e > 0.99) { gute.set(c.reason!, (gute.get(c.reason!) ?? 0) + 1); if (g.tile(x, y) === T.Wasser) ecke++; }
  }
  check('Gesperrter Platz: Die Vorschau findet die Felder, die der Boden hergibt', n > 1000 && falsch === 0 && [/belegt/, /Außerhalb deines Gebiets/, /auf dem Wasser/, /auf dem Berg/].every((r) => [...gute.keys()].some((k) => r.test(k))) && ecke > 0,
    `${n} Plätze, ${falsch} falsch; 100 % bei ${[...gute].map(([k, v]) => `„${k}“ ${v} ×`).join(', ')}; Ecke im Wasser ${ecke} ×`);
  const o = [...g.tiles.keys()].find((k) => /Außerhalb deines/.test(g.canPlace('getreidefarm', ...xy(g, k)).reason ?? '') && g.own[k] < 0)!;
  // ein eigener Mitspieler als Gegner (Nummer 1 können hier die Ureinwohner sein)
  const gegner = g.players.length;
  g.players.push({ id: gegner, name: 'Gegner', color: 0, ai: true, money: 0 });
  g.own[o] = gegner;
  check('Land eines Gegners: nicht „baue einen Marktplatz“', /jemand anderem/.test(g.canPlace('getreidefarm', ...xy(g, o)).reason ?? ''), g.canPlace('getreidefarm', ...xy(g, o)).reason);
}

console.log('--- Regel 2: Reifen, Ernten und gleiche Dauerleistung');
{
  const { g, k } = setup();
  const b = put(g, 'getreidefarm', k);
  g.placeRoads(g.ring(b) as [number, number][], HUMAN);
  g.felderErgaenzen(b);
  run(g, 20, () => { b.connected = true; });
  const r20 = g.feld[b.felder![0]];
  check('Felder reifen allmählich', r20 > 0.15 && r20 < 0.35, `nach 20 s ${r20.toFixed(2)}`);
  check('Vor der Reife wird nichts geerntet', b.stock === 0 && b.progress === 0 && b.status === 'reift', b.status);
  let mal = 0, unreif = 0;
  const vor = new Map<number, number>();
  g.ev.geerntet = (f) => { mal++; if ((vor.get(f) ?? 0) < 0.99) unreif++; };
  run(g, 200, () => { b.connected = true; for (const f of b.felder!) vor.set(f, g.feld[f]); });
  check('Geerntet wird nur Reifes, danach wächst das Feld neu', mal > 5 && unreif === 0 && b.felder!.some((f) => g.feld[f] < 0.5), `${mal} × gemäht, ${unreif} unreif`);
}
for (const t of [...FARMEN, 'schaffarm', 'schweinezucht'] as BuildingId[]) {
  const { g, k } = setup();
  const b = put(g, t, k);
  let n = 0;
  const mess = (s: number) => { n = 0; run(g, s, () => { n += b.stock; b.stock = 0; b.connected = true; }); return n; };
  mess(300);
  const neu = mess(1200) / 20, alt = (ALT.leistung as Record<string, number>)[t];
  check(`Dauerleistung ${t} wie vorher`, Math.abs(neu / alt - 1) < 0.015, `vorher ${alt} je Min, jetzt ${neu.toFixed(2)}, Ergiebigkeit ${Math.round(b.eff * 100)} %`);
}
{
  // halb fruchtbare Insel und halb ausgestatteter Betrieb: halbe Leistung, wie die Anzeige sagt
  for (const [name, frucht, felder] of [['halbe Fruchtbarkeit', 50, 10], ['halb so viele Felder', 100, 5]] as const) {
    const { g, k } = setup();
    g.islands[k.island].frucht.baumwolle = frucht;
    const b = put(g, 'baumwollplantage' as BuildingId, k);
    while (b.felder!.length > felder) g.feldTippen(b, ...xy(g, b.felder![b.felder!.length - 1]));
    let n = 0;
    const mess = (s: number) => { n = 0; run(g, s, () => { n += b.stock; b.stock = 0; b.connected = true; }); return n; };
    mess(400);
    const r = mess(1200) / 20;
    check(`${name}: halbe Leistung`, Math.abs(b.eff - 0.5) < 1e-6 && r / 15 >= 0.49 && r / 15 <= 0.6, `Anzeige ${Math.round(b.eff * 100)} %, gemessen ${Math.round((r / 15) * 100)} %`);
  }
}

{
  // krummer Bedarf (Wein 4,5 Felder, Tabak 7,2): Die Anzeige rechnet genau, nicht mit dem aufgerundeten Bedarf
  for (const [t, felder] of [['weingut', 4], ['tabakplantage', 7]] as [BuildingId, number][]) {
    const { g, k } = setup();
    const b = put(g, t, k);
    while (b.felder!.length > felder) g.feldTippen(b, ...xy(g, b.felder![b.felder!.length - 1]));
    let n = 0;
    const mess = (s: number) => { n = 0; run(g, s, () => { n += b.stock; b.stock = 0; b.connected = true; }); return n; };
    mess(400);
    const r = mess(1800) / 1800 * BUILDINGS[t].prod!.time / (BUILDINGS[t].prod!.amount ?? 1);
    check(`${t} mit ${felder} von ${feldBedarf(t)} Feldern liefert, was die Anzeige sagt`, b.eff > felder / feldBedarf(t) + 0.05 && r >= b.eff - 0.02, `Anzeige ${Math.round(b.eff * 100)} %, gemessen ${Math.round(r * 100)} %`);
  }
}

console.log('--- Regel 3: Land belegen, überbauen, abreißen, rückgängig');
{
  const { g, k } = setup();
  const b = put(g, 'getreidefarm', k);
  const f = b.felder![0];
  check('Weide und Setzlinge nehmen keine Felder', !g.resOk('weide', f) && !g.weideGenutzt(f));
  const c = put(g, 'getreidefarm', k, 16, 0);
  check('Andere Farm nimmt fremde Felder nicht', !c.felder!.some((o) => b.felder!.includes(o)) && !sauber(g), sauber(g));
  // Weg über zwei Felder, rückgängig
  const w = b.felder!.slice(0, 2).map((o) => xy(g, o));
  run(g, 10);
  const reife = g.feld[f], geld = g.money;
  check('Vorschau kennt die Felder, die verloren gehen', w.every(([x, y]) => g.felderUnter(x, y) === 1));
  check('Weg auf eigenem Feld erlaubt', g.placeRoads(w, HUMAN) === 2 && b.felder!.length === 8 && Math.abs(b.eff - 0.8) < 1e-6 && !sauber(g), sauber(g));
  const u = g.undoBuild(w);
  check('Weg rückgängig: Felder und Taler zurück, gleich reif', u.ok && b.felder!.length === 10 && g.money === geld && Math.abs(g.feld[f] - reife) < 1e-6 && !sauber(g), sauber(g));
  // Gebäude auf Felder
  let platz: [number, number] | null = null;
  for (const o of b.felder!) { const [x, y] = xy(g, o); fill(g, k); if (g.canPlace('haus', x, y).ok) { platz = [x, y]; break; } }
  if (!platz) check('Haus auf Feldern: Platz gefunden', false);
  else {
    const n = g.felderUnter(platz[0], platz[1], 2), vorher = b.felder!.length + c.felder!.length;
    g.place('haus', ...platz);
    const h = g.buildingAt(...platz)!;
    check('Haus auf eigenen Feldern: Felder weg', n > 0 && b.felder!.length + c.felder!.length === vorher - n && !sauber(g), `${n} Felder`);
    g.undoBuild([h]);
    check('Haus rückgängig: Felder wieder da', b.felder!.length + c.felder!.length === vorher && !sauber(g), sauber(g));
  }
  // Farm rückgängig: auch die Feldtaler
  const g1 = g.money, d = put(g, 'getreidefarm', k);
  check('Farm kostet mit Feldern', g1 - g.money === (BUILDINGS.getreidefarm.cost.taler ?? 0) + d.felder!.length * FELD_PREIS);
  // auch „Fehlende ergänzen“ gleich danach gehört zur Erstattung
  const df = d.felder!.slice(), r = g.undoBuild([d]);
  check('Farm rückgängig: Felder weg, alle Taler zurück', r.ok && g.money === g1 && df.every((o) => !g.feldVon[o]) && !sauber(g), `${g.money - g1}`);
  const [bx, by] = [b.x, b.y], zahl = g.demolishArea(bx, by, bx + 2, by + 2, true);
  check('Rückfrage beim Abriss nennt die Felder, die verschwinden', zahl.buildings === 1 && zahl.felder === b.felder!.length && /10 Ackerfelder verschwinden/.test(abrissFelder(10)) && abrissFelder(0) === '', `${zahl.felder}`);
  const bf = b.felder!.slice();
  g.removeBuilding(b);
  check('Abriss: Felder verschwinden', bf.every((o) => !g.feldVon[o] && g.feld[o] === 0) && !sauber(g), sauber(g));
}
{
  const { g, k } = setup();
  const fs: Building[] = [];
  try { for (let i = 0; i < 30; i++) fs.push(put(g, 'getreidefarm', k, 9, 0)); } catch { /* voll */ }
  const e = fs.map((b) => b.eff);
  check('Zu dicht gebaute Farmen finden weniger Felder', fs.length > 5 && Math.min(...e) < 0.7 && fs.every((b) => Math.abs(b.eff - b.felder!.length / 10) < 1e-6) && !sauber(g), `${fs.length} Farmen, Ergiebigkeit ${e.map((v) => Math.round(v * 100)).join(' ')}`);
}

console.log('--- Regel 4: Feld-Werkzeug');
{
  const { g, k } = setup();
  const b = put(g, 'getreidefarm', k);
  const f = b.felder![3], [x, y] = xy(g, f);
  run(g, 12);
  const m0 = g.money, reife = g.feld[f];
  check('mehr als nötig geht nicht', !g.canFeld(b, ...xy(g, g.workTiles(b.type, b.x, b.y).find((o) => g.tiles[o] === T.Gras && !g.occ[o] && !g.feldVon[o])!)).ok);
  check('Feld antippen entfernt es', g.feldTippen(b, x, y).art === 'weg' && b.felder!.length === 9 && g.feldVon[f] === 0);
  const m1 = g.money;
  check('gleich nochmal tippen: kostenlos zurück, so reif wie vorher', g.feldTippen(b, x, y).ok && g.money === m1 && b.felder!.length === 10 && Math.abs(g.feld[f] - reife) < 1e-6 && m0 >= m1);
  g.feldTippen(b, x, y);
  const frei = g.workTiles(b.type, b.x, b.y).find((o) => g.tiles[o] === T.Gras && !g.occ[o] && !g.feldVon[o] && !g.roads[o] && o !== f)!;
  const m2 = g.money;
  check('freies Gras antippen: Feld für 5 Taler', g.feldTippen(b, ...xy(g, frei)).ok && g.money === m2 - FELD_PREIS && g.feld[frei] === 0 && b.felder!.includes(frei));
  check('gleich wieder entfernen: 5 Taler zurück', g.feldTippen(b, ...xy(g, frei)).ok && g.money === m2);
  check('außerhalb des Kreises geht nicht', !g.canFeld(b, b.x + 12, b.y).ok);
  const wald = g.workTiles(b.type, b.x, b.y).find((o) => g.tiles[o] === T.Gras && !g.occ[o] && !g.feldVon[o] && !g.roads[o])!;
  g.tiles[wald] = T.Wald;
  check('Wald: verständliche Absage', /Wald/.test(g.canFeld(b, ...xy(g, wald)).reason ?? ''), g.canFeld(b, ...xy(g, wald)).reason);
  for (const o of b.felder!.slice(0, 4)) g.feldTippen(b, ...xy(g, o));
  const fehlen = 10 - b.felder!.length, p = g.felderErgaenzen(b, true), m3 = g.money;
  check('„Fehlende ergänzen“ zeigt den Preis, ohne zu bauen', p.fehlen === fehlen && p.n === fehlen && p.taler === fehlen * FELD_PREIS && g.money === m3, `${p.n} Felder, ${p.taler} Taler`);
  g.felderErgaenzen(b);
  check('… und legt sie an', b.felder!.length === 10 && g.money === m3 - p.taler && !sauber(g), sauber(g));
  g.feldTippen(b, ...xy(g, b.felder![0]));
  g.money = 3;
  check('ohne Geld kein Feld', g.felderErgaenzen(b, true).n === 0 && !g.canFeld(b, ...xy(g, frei)).ok || b.felder!.includes(frei));
}

console.log('--- Regel 5: Weiden');
{
  const { g, k } = setup();
  const geld = (g.unlocked.add('schaffarm'), g.money), s = put(g, 'schaffarm', k);
  check('Weide kostet nichts extra', geld - g.money === (BUILDINGS.schaffarm.cost.taler ?? 0) && !s.felder);
  const w = g.workTiles(s.type, s.x, s.y).filter((o) => g.weideGenutzt(o));
  check('Weide ist als solche erkennbar', w.length > 20, `${w.length} Felder`);
  run(g, 120, () => { s.connected = true; s.stock = 0; });
  check('Weide wird abgegrast', w.some((o) => g.weide[o] < 0.9), `Bestand ab ${Math.min(...w.map((o) => g.weide[o])).toFixed(2)}`);
}

console.log('--- Felder und Weide: Hinweis beim Bauen');
{
  const { g, k } = setup();
  const s = put(g, 'schaffarm', k), eff = (g.recompute(), s.eff);
  const weide = g.workTiles(s.type, s.x, s.y).filter((o) => g.weideGenutzt(o));
  const viele = weideVerlust(g, weide.slice(0, 20)), fern = weideVerlust(g, [g.idx(k.x, k.y)]);
  check('Felder auf der ganzen Weide: Warnung mit der Schaffarm', viele?.b === s && viele.nach < viele.vor - 0.1, viele ? `${Math.round(viele.vor * 100)} % -> ${Math.round(viele.nach * 100)} %` : 'keine');
  check('Vorher-Wert stimmt mit der Ergiebigkeit im Infofenster überein', !!viele && Math.abs(viele.vor - eff) < 0.03, `${eff.toFixed(2)}`);
  check('Felder abseits der Weide: kein Hinweis', fern === null);
  // Gegenprobe: dieselben Felder wirklich belegen – die Schaffarm hat danach genau den angekündigten Wert
  for (const o of weide.slice(0, 20)) g.roads[o] = 1;
  g.recompute();
  check('Die Ankündigung trifft zu', !!viele && Math.abs(s.eff - viele.nach) < 0.03, `angekündigt ${viele?.nach.toFixed(2)}, wirklich ${s.eff.toFixed(2)}`);
}

console.log('--- Regel 6: Holzfäller pflanzt');
/** Umkreis: Wald weg bis auf n Bäume */
function kahl(g: Game, b: Building, n: number) {
  let i = 0;
  for (const o of g.workTiles(b.type, b.x, b.y)) if (g.tiles[o] === T.Wald && i++ >= n) g.tiles[o] = T.Gras;
  g.recompute();
}
{
  const { g, k } = setup();
  const b = put(g, 'holzfaeller', k), f = put(g, 'getreidefarm', k, 16, 0), s = put(g, 'schaffarm', k);
  kahl(g, b, 3);
  const weg = g.ring(b).filter(([x, y]) => g.inMap(x, y) && g.canRoad(x, y).ok).slice(0, 3) as [number, number][];
  g.placeRoads(weg, HUMAN);
  const waldVor = new Set([...g.tiles.keys()].filter((o) => g.tiles[o] === T.Wald)), felder = f.felder!.length;
  const sEff = s.eff, eff0 = b.eff;
  let signale = 0;
  g.ev.gepflanzt = () => { signale++; };
  b.pflanzt = false;
  run(g, 60, () => { b.connected = true; });
  check('Schalter aus: es wird nichts gepflanzt', signale === 0);
  g.setPflanzen(b, true);
  const angeschlossen = () => { g.linked.add(b.id); };
  run(g, 60, () => { g.linked.delete(b.id); });
  check('ohne Weg zum Kontor: es wird nichts gepflanzt', signale === 0);
  angeschlossen();
  run(g, 30, angeschlossen);
  check('pflanzt nach und nach', signale >= 2 && signale <= 5, `${signale} Setzlinge in 30 s`);
  run(g, 900, () => { angeschlossen(); b.connected = true; b.stock = 0; });
  const neu = [...g.tiles.keys()].filter((o) => g.tiles[o] === T.Wald && !waldVor.has(o)), N = g.size;
  const umkreis = new Set(g.workTiles(b.type, b.x, b.y));
  check('Setzlinge nur im Umkreis, nicht neben Wegen und Gebäuden, nicht auf Feldern und Weiden', neu.length > 0 && neu.every((o) => umkreis.has(o) && !g.feldVon[o]
    && [-N - 1, -N, -N + 1, -1, 1, N - 1, N, N + 1].every((d) => !g.occ[o + d] && !g.roads[o + d])) && f.felder!.length === felder && Math.abs(s.eff - sEff) < 1e-6, `${neu.length} gepflanzt, Weide ${sEff.toFixed(2)} → ${s.eff.toFixed(2)}`);
  const wald = [...umkreis].filter((o) => g.tiles[o] === T.Wald).length;
  check('Obergrenze: höchstens so viel Wald, wie er braucht', wald <= 26 && b.eff <= 1 && b.eff > eff0, `${wald} Waldfelder, Ergiebigkeit ${Math.round(eff0 * 100)} → ${Math.round(b.eff * 100)} %`);
  const m1 = g.money;
  g.setzling(g.workTiles(b.type, b.x, b.y).find((o) => g.tiles[o] === T.Gras && !g.occ[o] && !g.roads[o] && !g.feldVon[o])!);
  check('kostet nichts, jeder Setzling wird gemeldet', g.money === m1 && signale === neu.length + 1, `${signale} Signale`);
}
{
  const { g, k } = setup();
  const b = put(g, 'holzfaeller', k);
  const vor = [...g.tiles].filter((t) => t === T.Wald).length;
  if (b.eff < 1) { g.tiles.forEach((t, o) => { if (t === T.Gras && !g.occ[o] && !g.roads[o] && g.workTiles(b.type, b.x, b.y).includes(o)) g.tiles[o] = T.Wald; }); g.recompute(); }
  const n0 = [...g.tiles].filter((t) => t === T.Wald).length;
  run(g, 120);
  check('genug Wald: pflanzt nicht', b.eff === 1 && [...g.tiles].filter((t) => t === T.Wald).length === n0, `${vor}/${n0}`);
}

console.log('--- Regel 7: Spielstände');
{
  // sehr dicht gebaute Farmen aus einem alten Stand: jede behält mindestens die ganzen Felder ihres bisherigen Anteils
  let farmen = 0, knapp = 0, schlecht = 0;
  for (const seed of [4242, 71, 923, 230]) {
    const { g, k } = setup(seed);
    try { for (let i = 0; i < 24; i++) put(g, FARMEN[(i * 3) % FARMEN.length], k, 9, 0); } catch { /* voll */ }
    const s = save(g), h = Game.fromSave(s), farms = h.buildings.filter((b) => hatFelder(b.type));
    for (const b of s.buildings) delete b.felder;
    delete s.felder;
    const teil = new Map<number, number>();
    const kreis = (b: Building) => h.workTiles(b.type, b.x, b.y).filter((o) => (h.tiles[o] === T.Gras || h.tiles[o] === T.Sand) && !h.occ[o] && !h.roads[o]);
    for (const b of farms) for (const o of kreis(b)) teil.set(o, (teil.get(o) ?? 0) + 1);
    const n = Game.fromSave(s);
    for (const b of farms) {
      const anteil = kreis(b).reduce((a, o) => a + 1 / teil.get(o)!, 0);
      farmen++;
      if (anteil < feldBedarf(b.type)) knapp++;
      if (n.byId.get(b.id)!.felder!.length < Math.min(feldBedarf(b.type), Math.floor(anteil + 1e-6))) schlecht++;
    }
    if (sauber(n)) schlecht++;
  }
  check('Dicht gebaute alte Farmen: keine verliert ein ganzes Feld', farmen > 40 && knapp > 10 && schlecht === 0, `${farmen} Farmen, ${knapp} mit knappem Land, ${schlecht} mit Verlust`);
}
{
  const roh = new TextDecoder().decode(gunzipSync(Buffer.from(ALT.gz, 'base64')));
  const g = Game.fromSave(JSON.parse(roh) as SaveData);
  const farms = g.buildings.filter((b) => hatFelder(b.type));
  check('alter Stand lädt', farms.length >= 5 && !sauber(g), `${farms.length} Farmen ${sauber(g)}`);
  const alt = ALT.eff as Record<string, number>;
  check('keine Farm ist schlechter als vorher', farms.every((b) => b.eff >= Math.floor(alt[b.id] * 10 + 1e-6) / 10 - 1e-6), farms.map((b) => `${Math.round(alt[b.id] * 100)} → ${Math.round(b.eff * 100)} %`).join(', '));
  const summe = (f: (b: Building) => number) => farms.reduce((a, b) => a + f(b), 0);
  check('zusammen mindestens so viel wie vorher', summe((b) => b.eff) >= summe((b) => alt[b.id]) - 0.05 * farms.length, `${summe((b) => alt[b.id]).toFixed(2)} → ${summe((b) => b.eff).toFixed(2)}`);
  check('alle Felder reif, kostenlos', farms.every((b) => b.felder!.every((f) => g.feld[f] === 1)) && g.money === (JSON.parse(roh) as SaveData).players[0].money);
  const tiere = g.buildings.filter((b) => BUILDINGS[b.type].harvest?.res === 'weide');
  check('Weiden verlieren nichts (die Tiere dürfen weiter auf die Felder der Nachbarhöfe)', tiere.length > 1 && tiere.some((b) => b.stoppel?.length) && tiere.every((b) => b.eff >= alt[b.id] - 1e-3), tiere.map((b) => `${Math.round(alt[b.id] * 100)} → ${Math.round(b.eff * 100)} %`).join(', '));
  // die Weide liefert auch wirklich, was die Anzeige sagt
  const s0 = tiere.reduce((a, b) => (b.stoppel && b.eff < a.eff ? b : a), tiere.find((b) => b.stoppel)!), dauer = BUILDINGS[s0.type].prod!;
  let n0 = 0;
  const mess = (sek: number) => { n0 = 0; run(g, sek, () => { n0 += s0.stock; s0.stock = 0; s0.connected = true; g.linked.add(s0.id); g.inReach.add(s0.id); }); return n0; };
  mess(300);
  const rate = (mess(1200) / 20) / ((60 / dauer.time) * (dauer.amount ?? 1));
  check('… und liefern das auch', rate >= s0.eff - 0.05, `Anzeige ${Math.round(s0.eff * 100)} %, gemessen ${Math.round(rate * 100)} %`);
  check('… und läuft weiter', !sauber(g), sauber(g));
  check('Mitgrasen gilt nur für die Farmen aus dem alten Stand', tiere.every((b) => (b.stoppel ?? []).every((id) => farms.some((f) => f.id === id))) && Game.fromSave(save(g)).buildings.filter((b) => b.stoppel).length === tiere.filter((b) => b.stoppel).length);
  // neuer Stand: hin und zurück, kleiner als vorher
  const s = save(g), h = Game.fromSave(s);
  const bild = (x: Game) => JSON.stringify(x.buildings.map((b) => [b.id, b.felder, (b.felder ?? []).map((f) => Math.round(x.feld[f] * 20)), b.ernte ?? 0]));
  const ab = Math.max(...g.buildings.flatMap((b) => (b.felder ?? []).map((f) => Math.abs(g.feld[f] - h.feld[f]))));
  check('neuer Stand: Felder und Reife bleiben', JSON.stringify(g.buildings.map((b) => b.felder)) === JSON.stringify(h.buildings.map((b) => b.felder)) && ab <= 0.026 && !sauber(h), `größte Abweichung ${ab.toFixed(3)}`);
  check('Reife bricht beim zweiten Laden nicht ein', bild(Game.fromSave(save(h))) === bild(h));
  check('Spielstand wird nicht größer', JSON.stringify(s).length < roh.length, `${roh.length} → ${JSON.stringify(s).length} Zeichen`);
  // Felder auf Sand oder am Hang (nur aus alten Ständen): entfernen und mit dem zweiten Tipp zurückholen
  for (const boden of ['Sand', 'Hang'] as const) {
    const z = Game.fromSave(JSON.parse(roh) as SaveData), f = z.buildings.find((b) => hatFelder(b.type) && b.felder!.length > 1)!, k = f.felder![0];
    if (boden === 'Sand') z.tiles[k] = T.Sand; else { z.tiles[k] = T.Gras; const st = z.steil.bind(z); z.steil = (o) => o === k || st(o); }
    const [x, y] = xy(z, k), m = z.money, ab = z.feldTippen(f, x, y), auf = z.feldTippen(f, x, y);
    check(`Feld auf ${boden} entfernt: zweiter Tipp bringt es zurück`, ab.art === 'weg' && auf.ok && z.feldVon[k] === f.id && z.feld[k] === 1 && z.money === m, auf.reason);
    z.feldTippen(f, x, y);
    (z as unknown as { recentFeld: Map<number, unknown> }).recentFeld.clear();
    const spaet = z.canFeld(f, x, y);
    check(`… später nicht mehr, mit verständlichem Grund`, !spaet.ok && (boden === 'Sand' ? /freies Gras/ : /zu steil/).test(spaet.reason ?? ''), spaet.reason);
  }
  // kaputte Einträge
  const bad = save(g), bf = bad.buildings.find((b) => b.felder?.length)!;
  bf.felder = [...bf.felder!, bf.felder![0], -5, 1e9, 0.5, null as unknown as number];
  bad.felder = { [bf.id]: 'x' };
  let ok = true, info = '';
  try { info = sauber(Game.fromSave(bad)); ok = !info; } catch (e) { ok = false; info = String(e); }
  check('beschädigte Felder stören das Laden nicht', ok, info);
  const leer = save(g);
  for (const b of leer.buildings) if (b.felder) b.felder = [];
  check('Farm ohne Felder bleibt beim Laden ohne (kein Geschenk im neuen Stand)', Game.fromSave(leer).buildings.every((b) => !b.felder?.length));
}

console.log('--- Regel 8: Computergegner');
{
  const g = Game.create(77, 2);
  let bezahlt = 0;
  const alle = new Set<number>();
  run(g, 60 * 60, () => { for (const b of g.buildings) if (b.owner !== HUMAN && hatFelder(b.type) && !alle.has(b.id)) { alle.add(b.id); bezahlt += b.felder?.length ?? 0; } });
  const farms = g.buildings.filter((b) => b.owner !== HUMAN && hatFelder(b.type));
  check('Gegner haben Farmen mit Feldern', farms.length > 0 && bezahlt > 0 && !sauber(g), `${farms.length} Farmen, Ergiebigkeit im Mittel ${Math.round((farms.reduce((a, b) => a + b.eff, 0) / Math.max(1, farms.length)) * 100)} %`);
  // gleicher Preis: Gegner baut mit g.place, Geld geht ab
  const p = g.players[1], kt = g.kontor(1, p.brain?.island ?? -1) ?? g.buildings.find((b) => b.owner === 1 && b.type === 'kontor');
  if (kt) {
    p.money = 1e5; for (const gd of GOODS) g.lagerOf(1, kt.island)![gd.id] = 25;
    p.best = [900, 900, 900, 900, 900]; // Freischaltung (ab 75 Siedlern) soll die Preisprobe nicht verhindern
    let done = false;
    for (let y = kt.y - 30; y < kt.y + 30 && !done; y++) for (let x = kt.x - 30; x < kt.x + 30 && !done; x++) if (g.canPlace('getreidefarm', x, y, 1).ok && !g.felderUnter(x, y, 3)) {
      const m = p.money; g.place('getreidefarm', x, y, 1); done = true;
      const b = g.buildingAt(x, y)!;
      check('Gegner zahlt denselben Preis', m - p.money === (BUILDINGS.getreidefarm.cost.taler ?? 0) + b.felder!.length * FELD_PREIS, `${m - p.money}`);
    }
    check('Platz für die Probe-Farm des Gegners gefunden', done);
  }
}

console.log('--- Regel 9: Rechenzeit');
{
  const { g, k } = setup();
  const [kx, ky] = g.center(k);
  let n = 0;
  // viele hundert Felder: die ganze Umgebung mit Farmen pflastern (Land dafür freigeben)
  for (let y = 0; y < g.size; y++) for (let x = 0; x < g.size; x++) if (g.islandOf[g.idx(x, y)] === k.island && g.own[g.idx(x, y)] < 0) g.own[g.idx(x, y)] = HUMAN;
  for (let y = Math.floor(ky) - 40; y < ky + 40; y += 5) for (let x = Math.floor(kx) - 40; x < kx + 40; x += 5) { fill(g, k); g.unlocked.add('getreidefarm'); if (g.canPlace('getreidefarm', x, y).ok) { g.place('getreidefarm', x, y); g.own.forEach((o, i) => { if (o < 0 && g.islandOf[i] === k.island) g.own[i] = HUMAN; }); } }
  for (const b of g.buildings) n += b.felder?.length ?? 0;
  run(g, 30);
  const t0 = performance.now();
  run(g, 250);
  const ms = (performance.now() - t0) / 1000;
  check('viele hundert Felder: ein Spielschritt bleibt schnell', n >= 300 && ms < 2, `${n} Felder, ${ms.toFixed(3)} ms je Schritt`);
}
console.log(fails ? `\n${fails} Prüfungen fehlgeschlagen` : '\nAlle Prüfungen in Ordnung');
if (fails) process.exitCode = 1;
