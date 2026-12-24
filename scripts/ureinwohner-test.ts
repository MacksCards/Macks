// Prüft die Ureinwohner (src/natives.ts) ohne Browser: Lage der Dörfer in 30 Zufallswelten, Tausch mit Schiff und
// Kontor, Handelsroute, Entdecken, Warnung, Angriff mit Folgen, Gegner und Piraten, Spielstand (neu und alt), Rechenzeit.
// Lauf:  npx esbuild scripts/ureinwohner-test.ts --bundle --platform=node --outfile=/tmp/ut.cjs && node /tmp/ut.cjs
import { startInseln } from '../src/ai';
import { atWar, orderAttack, orderFell, spawnUnit } from '../src/combat';
import { BUILDINGS, GOOD, type GoodId } from '../src/data';
import { cursed, ignite } from '../src/events';
import { markErkundet, inselInfo } from '../src/erkunden';
import { Game, HUMAN, type Building, type SaveData, type Ship } from '../src/game';
import {
  angriffFragen, angriffsFolgen, soldatenImDorf,
  BEDARF_JE_MIN, KURS, VORRAT_JE_MIN, amDorf, bedarf, bekannt, bekanntesDorf, dorfAm, dorfLand, dorfZahl, open, quellen, tauschen, vorrat, village,
  villages, wunsch, type NativeVillage,
} from '../src/natives';
import { dockAt, route, routeCheck, setRoute, startRoute } from '../src/trade';
import { important } from '../src/ueberblick';
import { T, WORLD_SIZES, groesseRang } from '../src/world';

let fails = 0;
const check = (name: string, ok: boolean, extra = '') => { console.log(`${ok ? '✓' : '✗'} ${name}${extra ? ` – ${extra}` : ''}`); if (!ok) fails++; };
const run = (g: Game, sec: number, dt = 0.25) => { for (let t = 0; t < sec; t += dt) g.tick(dt); };
const hash = (a: ArrayLike<number>) => { let h = 7; for (let i = 0; i < a.length; i++) h = (Math.imul(h, 31) + a[i]) | 0; return h; };
const lauscher = (g: Game) => { const out: string[] = []; g.ev.message = (t: string) => { out.push(t); }; return out; };

function schiffHin(g: Game, v: NativeVillage): Ship {
  const s = g.ships.find((x) => x.owner === HUMAN)!;
  const at = dockAt(g, g.byId.get(v.chief)!)!;
  s.x = at[0]; s.y = at[1]; s.path = []; s.goal = undefined;
  return s;
}
const laden = (s: Ship, l: [GoodId, number][]) => { s.slots.forEach((x, i) => { x.g = l[i]?.[0] ?? null; x.n = l[i]?.[1] ?? 0; }); };
/** eigenes Kontor auf einer Insel, möglichst nah an (x, y) */
function kontorBei(g: Game, island: number, owner = HUMAN): Building | null {
  const isl = g.islands[island];
  for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
    if (owner === HUMAN) for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) if (g.inMap(x + i, y + j)) g.seen[g.idx(x + i, y + j)] = 1;
    if (g.canPlace('kontor', x, y, owner, true).ok) { const b = g.placeNeutral('kontor', x, y, owner); if (b) return b; }
  }
  return null;
}

// ---------- 1. 30 Zufallswelten ----------
{
  let falschZahl = 0, heimat = 0, start = 0, klein = 0, huetten = 0, land = 0, hafen = 0, kontor = 0, gleich = 0, fremd = 0, abstand = 0, gaben = 0, ueberlappt = 0, doppelt = 0;
  let zeit = 0, dorf = 0;
  const arten = new Set<string>();
  for (let i = 0; i < 30; i++) {
    const size = WORLD_SIZES[i % 3], seed = 1000 + i * 77, gegner = i % 4 === 3 ? 2 : 3;
    const ohne = Game.create(seed, gegner, { weltgroesse: size, ureinwohner: false });
    const t0 = performance.now();
    const g = Game.create(seed, gegner, { weltgroesse: size });
    zeit = Math.max(zeit, performance.now() - t0);
    const g2 = Game.create(seed, gegner, { weltgroesse: size });
    const vs = villages(g);
    if (vs.length !== dorfZahl(size)) falschZahl++;
    if (new Set(vs.map((v) => v.island)).size !== vs.length || new Set(vs.map((v) => v.name)).size !== vs.length) doppelt++;
    if (JSON.stringify(vs) !== JSON.stringify(villages(g2)) || hash(g.tiles) !== hash(g2.tiles)) gleich++;
    // außerhalb der Dörfer bleibt die Welt genau dieselbe (Gelände, Schiffe, Nummern, Zufall)
    let anders = 0;
    for (let k = 0; k < g.tiles.length; k++) if (g.tiles[k] !== ohne.tiles[k] && !dorfLand(g, k)) anders++;
    if (anders || JSON.stringify(g.ships) !== JSON.stringify(ohne.ships) || g.nextId !== ohne.nextId || g.rng() !== ohne.rng() || JSON.stringify(g.islands) !== JSON.stringify(ohne.islands)) fremd++;
    const starts = new Set(startInseln(ohne));
    for (const v of vs) {
      dorf++;
      const isl = g.islands[v.island], c = g.byId.get(v.chief)!;
      arten.add(v.gives[0]);
      if (isl.heimat) heimat++;
      if (starts.has(v.island)) start++;
      if (groesseRang(isl.groesse) < 3) klein++;
      if (v.huts.length < 5 || v.huts.length > 8 || v.huts.some((id) => !g.byId.has(id))) huetten++;
      const alle = [c, ...v.huts.map((id) => g.byId.get(id)!)];
      for (const b of alle) {
        const s = BUILDINGS[b.type].size;
        for (let j = 0; j < s; j++) for (let n = 0; n < s; n++) {
          const k = g.idx(b.x + n, b.y + j);
          if (g.tiles[k] === T.Wasser || g.tiles[k] === T.Berg || g.islandOf[k] !== v.island || g.own[k] !== v.owner) land++;
          if (g.occ[k] !== b.id) ueberlappt++;
        }
        if (Math.hypot(b.x - v.platz[0], b.y - v.platz[1]) > 9) abstand++;
      }
      // vom Startplatz des Spielers aus erreichbarer Anlegeplatz
      const at = dockAt(g, c), lab = g.seaLabel(), [sx, sy] = g.starts[0];
      if (!at || lab[g.idx(Math.floor(at[0]), Math.floor(at[1]))] !== lab[g.idx(Math.floor(sx), Math.floor(sy))]) hafen++;
      if (v.wants.join() !== 'stoff,alkohol' || !v.gives.length || (isl.klima === 'nord' ? v.gives[0] !== 'tabakwaren' : !['gewuerze', 'kakao'].includes(v.gives[0]))) gaben++;
      // neben dem Dorf: mindestens 6 gültige Kontor-Plätze, und dort ist reichlich eigenes Land
      let n = 0;
      for (let y = isl.y0; y <= isl.y1 && n < 6; y++) for (let x = isl.x0; x <= isl.x1 && n < 6; x++) if (g.canPlace('kontor', x, y, 1, true).ok) n++;
      const k = n >= 6 ? kontorBei(g2, v.island) : null;
      if (!k) kontor++;
      else { let m = 0; for (let q = 0; q < g2.own.length; q++) if (g2.own[q] === HUMAN) m++; if (m < 40) kontor++; g2.forceRemove(k); }
    }
  }
  check('30 Welten: je nach Weltgröße 1, 2 oder 3 Dörfer', falschZahl === 0, `${dorf} Dörfer`);
  check('nie auf der Heimatinsel', heimat === 0);
  check('nie auf der ersten Insel eines Gegners', start === 0);
  check('nur auf mittleren bis großen Inseln, je Insel höchstens eins', klein === 0 && doppelt === 0);
  check('Häuptlingshütte und 5 bis 8 Hütten um den Dorfplatz', huetten === 0 && abstand === 0);
  check('alle Hütten auf eigenem festem Land, nichts überlappt', land === 0 && ueberlappt === 0);
  check('Häuptlingshütte vom offenen Meer aus erreichbar', hafen === 0);
  check('Gegengabe passt zum Klima', gaben === 0, [...arten].join(', '));
  check('Inseln bleiben besiedelbar', kontor === 0);
  check('gleiche Nummer = gleiche Dörfer', gleich === 0);
  check('ohne Dörfer genau dieselbe Welt (Gelände, Schiffe, Zufall)', fremd === 0);
  console.log(`  längstes Erzeugen einer Welt: ${zeit.toFixed(0)} ms`);
}

// ---------- 2. Startoption ----------
{
  const g = Game.create(5, 3, { ureinwohner: false });
  check('Startoption „aus“: kein Dorf, kein Spieler „Ureinwohner“', !villages(g).length && !g.players.some((p) => p.natives));
  const h = Game.fromSave(JSON.parse(JSON.stringify(g.serialize())) as SaveData);
  check('… und auch nach dem Laden keins', !villages(h).length && h.opts.ureinwohner === false);
}

// ---------- 3. Entdecken ----------
{
  const g = Game.create(3, 3, {}), msg = lauscher(g);
  const v = villages(g)[0], c = g.byId.get(v.chief)!;
  run(g, 3);
  check('vorher: keine Meldung, kein Fenster, keine Zeile', !msg.some((t) => /Ureinwohner|Ilvari/.test(t)) && !bekannt(g, v) && open(g, c) === null && bekanntesDorf(g, v.island) === null
    && inselInfo(g, v.island)!.besitzer === 'Unbesiedelt');
  schiffHin(g, v);
  run(g, 3);
  const m = msg.filter((t) => t.includes(v.name));
  check('beim ersten Anfahren genau eine Meldung mit Wünschen und Gaben', m.length === 1 && m[0].includes('Stoffe') && m[0].includes(GOOD[v.gives[0]].name), m[0]);
  check('danach bekannt, Dorf aufgedeckt, auf der Inselkarte', bekanntesDorf(g, v.island) === v && g.seen[g.idx(c.x, c.y)] === 1 && v.huts.every((id) => { const b = g.byId.get(id)!; return g.seen[g.idx(b.x, b.y)] === 1; })
    && inselInfo(g, v.island)!.besitzer === 'Dorf der Ureinwohner');
  run(g, 30);
  check('keine zweite Meldung', msg.filter((t) => t.includes(v.name)).length === 1);
}

// ---------- 4. Tausch mit dem Schiff ----------
{
  const g = Game.create(3, 0, {});
  const v = villages(g)[0], c = g.byId.get(v.chief)!, her = v.gives[0];
  const s0 = g.ships.find((x) => x.owner === HUMAN)!;
  markErkundet(g, v.island);
  const weg = open(g, c)!;
  check('ohne Schiff und Kontor: ehrlicher Grund', !weg.ok && /Schiff/.test(weg.reason ?? '') && wunsch(g, v, null, 'stoff').max === 0);
  const s = schiffHin(g, v);
  check('Schiff liegt am Dorf', amDorf(g, s, v) && dorfAm(g, s) === v && open(g, c)!.ok && s === s0);
  const q = quellen(g, v)[0];
  laden(s, [['stoff', 10], ['alkohol', 3]]);
  const taler = g.money, vor = vorrat(g, v).t, bed = bedarf(g, v, 'stoff');
  const r = tauschen(g, v, q, 'stoff', 4);
  check('4 t Stoffe → 6 t zurück, ohne Taler', r.ok && r.gegeben === 4 && r.bekommen === 4 * KURS && g.shipCargo(s, 'stoff') === 6 && g.shipCargo(s, her) === 6 && g.money === taler);
  check('Vorrat und Bedarf sinken', vorrat(g, v).t === vor - 6 && bedarf(g, v, 'stoff') === bed - 4);
  const a1 = tauschen(g, v, q, 'alkohol', 1), a2 = tauschen(g, v, q, 'alkohol', 1);
  check('halbe Tonnen gehen nicht verloren (1 + 1 t → 3 t)', a1.bekommen === 1 && a2.bekommen === 2 && v.rest === 0);
  check('nicht gewünschte Ware: Grund', wunsch(g, v, q, 'holz').max === 0 && !!wunsch(g, v, q, 'holz').grund);
  // Grenzen
  laden(s, [['stoff', 50], ['alkohol', 50]]);
  let gegeben = 0, bekommen = 0;
  for (let i = 0; i < 10; i++) for (const w of v.wants) { const t = tauschen(g, v, q, w, 99); gegeben += t.gegeben; bekommen += t.bekommen; }
  check('Vorrat ist begrenzt', vorrat(g, v).t <= 1 && bekommen <= vor, `${gegeben} t gegen ${bekommen} t`);
  const leer = wunsch(g, v, q, 'stoff');
  check('Sätze zum Vorrat sind richtiges Deutsch', !/ an (Gewürze|Kakao|Tabakwaren)\b| mit (Gewürze)\b/.test(leer.grund ?? ''), leer.grund);
  check('dann ehrlicher Grund', leer.max === 0 && /leer|genug/.test(leer.grund ?? ''), leer.grund);
  const t0 = g.time;
  g.time += 300;
  const nach = vorrat(g, v);
  check('Vorrat wächst langsam nach', Math.abs(nach.t - Math.min(nach.max, 5 * VORRAT_JE_MIN * v.kraft)) <= 1.5, `nach 5 min ${nach.t} t`);
  g.time = t0 + 36000;
  check('… bis zur Höchstmenge', vorrat(g, v).t === vorrat(g, v).max && bedarf(g, v, 'stoff') === 20 && BEDARF_JE_MIN > 0);
  // Bedarf leer
  laden(s, [['stoff', 50]]);
  v.vorrat = 1000;
  const viel = tauschen(g, v, q, 'stoff', 99);
  check('Bedarf ist begrenzt', viel.gegeben === 20 && /genug/.test(wunsch(g, v, q, 'stoff').grund ?? ''), wunsch(g, v, q, 'stoff').grund);
  // Laderaum voll
  g.time += 3600;
  laden(s, [['stoff', 50], ['holz', 50], ['stein', 50], ['erz', 50]]);
  const voll = wunsch(g, v, q, 'stoff');
  check('kein Platz an Bord: Grund', voll.max === 0 && /Platz/.test(voll.grund ?? ''), voll.grund);
  laden(s, [['stoff', 4], ['holz', 50], ['stein', 50], ['erz', 50]]);
  check('ganz abgegebene Ware macht Platz', wunsch(g, v, q, 'stoff').max === 4);
  laden(s, [['holz', 5]]);
  check('nichts dabei: Grund', /nichts an Bord/.test(wunsch(g, v, q, 'stoff').grund ?? ''));
  // Schiff fährt weg
  s.x += 40;
  laden(s, [['stoff', 5]]);
  check('Schiff weg: kein Tausch', !tauschen(g, v, q, 'stoff', 5).ok && g.shipCargo(s, 'stoff') === 5);
  // magere Insel gibt weniger
  const mager = { ...v, kraft: 0.4, vorrat: 0, bedarf: { ...v.bedarf }, t: g.time - 600 }, fett = { ...v, kraft: 1, vorrat: 0, bedarf: { ...v.bedarf }, t: g.time - 600 };
  check('magere Insel: weniger Angebot', vorrat(g, mager).t < vorrat(g, fett).t * 0.6 && vorrat(g, mager).max < vorrat(g, fett).max);
}

// ---------- 5. Tausch über ein eigenes Kontor, Bauen am Dorf ----------
{
  const g = Game.create(3, 0, {});
  const v = villages(g)[0], c = g.byId.get(v.chief)!;
  markErkundet(g, v.island);
  g.seen.fill(1);
  const nein = g.canPlace('kontor', c.x - 1, c.y - 4, HUMAN, true);
  let grund = '';
  for (let k = 0; k < g.own.length && !grund; k++) if (g.own[k] === v.owner && !g.occ[k] && g.tiles[k] === T.Gras) {
    const x = k % g.size, y = (k / g.size) | 0;
    grund = g.canRoad(x, y).reason ?? '';
  }
  check('Dorfland: Bauen geht nicht, mit Grund', !nein.ok && /Ureinwohnern/.test(grund), grund);
  const k = kontorBei(g, v.island)!;
  check('neben dem Dorf darf man siedeln', !!k);
  let geaendert = 0;
  for (let q = 0; q < g.own.length; q++) if (g.own[q] === HUMAN && Math.hypot((q % g.size) + 0.5 - g.center(c)[0], ((q / g.size) | 0) + 0.5 - g.center(c)[1]) <= 6 && g.islandOf[q] === v.island) geaendert++;
  check('das Dorfgebiet bleibt beim Dorf', geaendert === 0);
  const l = g.lagerOf(HUMAN, v.island)!;
  l.alkohol = 8;
  const q = quellen(g, v).find((x) => x.art === 'kontor')!;
  const t = tauschen(g, v, q, 'alkohol', 4);
  check('Tausch über das eigene Kontor der Insel', t.ok && l.alkohol === 4 && l[v.gives[0]] === 6);
  l[v.gives[0]] = g.capOf(HUMAN, v.island);
  check('Lager voll: Grund', /voll/.test(wunsch(g, v, q, 'alkohol').grund ?? ''), wunsch(g, v, q, 'alkohol').grund);
}

// ---------- 6. Handelsroute ----------
{
  const g = Game.create(3, 0, {}), msg = lauscher(g);
  const v = villages(g)[0], c = g.byId.get(v.chief)!;
  const heim = g.islands.find((i) => i.heimat)!;
  const k = kontorBei(g, heim.id)!;
  g.seen.fill(1);
  const l = g.lagerOf(HUMAN, heim.id)!;
  l.stoff = 40; l[v.gives[0]] = 0;
  const s = g.ships.find((x) => x.owner === HUMAN)!;
  laden(s, []);
  setRoute(g, s, { stops: [{ kontor: c.id, laden: {}, entladen: { stoff: 10 } }, { kontor: c.id, laden: {}, entladen: {} }], on: false, next: 0 });
  check('Route: ein Kontor muss dabei sein', !routeCheck(g, s).ok);
  setRoute(g, s, { stops: [{ kontor: k.id, laden: { stoff: 10 }, entladen: { [v.gives[0]]: 100 } }, { kontor: c.id, laden: {}, entladen: { stoff: 10 } }], on: false, next: 0 });
  check('Route: unbekanntes Dorf geht nicht', !bekannt(g, v) && !routeCheck(g, s).ok);
  markErkundet(g, v.island);
  check('Route mit Dorf startet', startRoute(g, s).ok);
  let zeit = 0;
  while (zeit < 1500 && l[v.gives[0]] < 15) { g.tick(0.25); zeit += 0.25; }
  check('Route tauscht am Dorf und bringt die Gegengabe heim', l[v.gives[0]] >= 15, `${l[v.gives[0]]} t nach ${Math.round(zeit / 60)} min`);
  for (const o of villages(g)) o.hostile = true;
  run(g, 1);
  check('verfeindetes Dorf: Route hält mit Grund an', !route(g, s)!.on && msg.some((t) => /Route.*angehalten.*Ureinwohner/.test(t)));
}

// ---------- 7. Frieden, Warnung, Angriff, Folgen ----------
{
  let seed = 1, g = Game.create(seed, 1, { weltgroesse: 448 });
  while (!villages(g).some((v) => g.islands[v.island].gold)) g = Game.create(++seed, 1, { weltgroesse: 448 });
  const msg = lauscher(g);
  const v = villages(g).find((x) => g.islands[x.island].gold)!, andere = villages(g).filter((x) => x !== v);
  const c = g.byId.get(v.chief)!;
  g.players[HUMAN].money = 1e6; g.seen.fill(1);
  run(g, 2);
  g.time = 4000;
  const units = [0, 1, 2, 3, 4, 5].map((i) => spawnUnit(g, 'infanterie', HUMAN, v.platz[0] + (i % 3) - 1, v.platz[1] + Math.floor(i / 3)));
  run(g, 100);
  const w = msg.filter((t) => /^⚠️ Nicht angreifen! .*Deine Soldaten stehen im Dorf/.test(t));
  check('Soldaten im Dorf: genau eine deutliche Warnung', w.length === 1, w[0]);
  check('die Warnung ist kurz, nennt zuerst die Folge und bleibt stehen', w[0].length <= 150 && w[0].indexOf('für immer') < 80 && important(w[0], 'bad'), `${w[0].length} Zeichen`);
  check('Warnung gilt, solange die Soldaten dort stehen', soldatenImDorf(g, v.island));
  check('Frieden: niemand schießt von selbst', units.every((u) => g.units.includes(u) && u.hp === units[0].hp) && [c, ...v.huts.map((id) => g.byId.get(id)!)].every((b) => b.hp === undefined) && !v.hostile && !atWar(g, HUMAN, v.owner));
  check('Dorfhütten geraten nicht in Brand', !ignite(g, c));
  // Bäume im Dorf bleiben stehen
  let baum = -1;
  for (let k = 0; k < g.tiles.length && baum < 0; k++) if (g.own[k] === v.owner && g.tiles[k] === T.Wald && !g.occ[k]) baum = k;
  if (baum >= 0) { orderFell(g, units.slice(0, 1), baum); check('Soldaten fällen keine Bäume auf Dorfland', units[0].fell === undefined || !dorfLand(g, units[0].fell)); }
  const gold = g.islands[v.island].gold;
  const fluchVorher = cursed(g, HUMAN);
  orderAttack(g, units, v.huts[0]);
  for (let i = 0; i < 240 && !v.hostile; i++) g.tick(0.25);
  check('Angriff: kein Dorf handelt mehr, Fluch', v.hostile && andere.every((x) => x.hostile) && !fluchVorher && cursed(g, HUMAN) && msg.some((t) => /handeln nie wieder/.test(t)));
  check('Gold bleibt, solange das Dorf steht', g.islands[v.island].gold === gold && gold > 0);
  const f0 = g.time;
  // je Dorf einmal fragen: das angegriffene nicht noch einmal, die anderen schon – mit ihrem eigenen Gold
  check('Rückfrage je Dorf: das angegriffene Dorf nicht noch einmal, die friedlichen schon', !angriffFragen(g, v.island) && andere.length > 0 && andere.every((x) => angriffFragen(g, x.island)));
  check('Rückfrage: das Gold steht nur da, wo es welches gibt', /versiegt das Gold/.test(angriffsFolgen(g, v.island)) && g.islands.every((i) => /Gold/.test(angriffsFolgen(g, i.id)) === i.gold > 0));
  // eigenes Kontor mit laufender Goldmine (mit Weg) auf derselben Insel: sie muss mit dem Dorf stillstehen
  const kontor = (() => { const i = g.islands[v.island]; for (let y = i.y0; y <= i.y1; y++) for (let x = i.x0; x <= i.x1; x++) if (g.canPlace('kontor', x, y, HUMAN, true).ok) return g.placeNeutral('kontor', x, y, HUMAN); return null; })()!;
  const mine = (() => { const i = g.islands[v.island]; for (let y = i.y0; y <= i.y1; y++) for (let x = i.x0; x <= i.x1; x++) if (g.siteEfficiency('goldmine', x, y) > 0 && g.occ[g.idx(x, y)] === 0) { const m = g.placeNeutral('goldmine', x, y, HUMAN); if (m) return m; } return null; })()!;
  g.linked.add(mine.id); g.inReach.add(mine.id);
  g.lagerOf(HUMAN, v.island)!.gold = 0;
  for (let i = 0; i < 1200 && !mine.stock; i++) { g.linked.add(mine.id); g.inReach.add(mine.id); g.tick(0.25); }
  check('Goldmine auf der Dorfinsel fördert, solange das Dorf steht', !!kontor && mine.status === 'ok' && mine.stock > 0 && mine.eff > 0, `${mine.status}, ${mine.stock} t`);
  mine.stock = 0;
  const s = schiffHin(g, andere[0] ?? v); laden(s, [['stoff', 10]]);
  const z = andere[0] ?? v;
  check('kein Handel mehr, auch bei anderen Dörfern', !open(g, g.byId.get(z.chief)!)!.ok && wunsch(g, z, quellen(g, z)[0], 'stoff').max === 0 && !tauschen(g, z, quellen(g, z)[0], 'stoff', 5).ok);
  for (const id of [...v.huts, v.chief]) {
    if (!g.byId.has(id)) continue;
    for (const u of units) if (g.units.includes(u)) u.hp = 100;
    orderAttack(g, units, id);
    for (let i = 0; i < 1600 && g.byId.has(id); i++) g.tick(0.25);
  }
  check('Dorf zerstört: Gold der Insel versiegt, einmal gemeldet', !!v.weg && g.islands[v.island].gold === 0 && msg.filter((t) => /versiegt/.test(t)).length === 1, msg.find((t) => /versiegt/.test(t)));
  g.linked.add(mine.id); g.inReach.add(mine.id); mine.stock = 0;
  const gefoerdert = mine.progress;
  let mehr = 0;
  for (let i = 0; i < 2400; i++) { g.linked.add(mine.id); g.inReach.add(mine.id); g.tick(0.25); mehr = Math.max(mehr, mine.stock); }
  check('die laufende Goldmine steht sofort still', mine.eff === 0 && mine.status === 'erschoepft' && mehr === 0 && mine.progress === gefoerdert, `${mine.status}, ${mehr} t in 10 Minuten`);
  check('das Land ist danach frei', village(g, v.island) === null && ![...g.own].some((o, k) => o === v.owner && g.islandOf[k] === v.island));
  check('kein „besiegt“, kein Triumphbogen', !g.players[v.owner].defeated && !g.unlocked.has('triumphbogen'));
  g.time = f0 + 1100;
  check('Fluch hält etwa 20 Minuten', cursed(g, HUMAN));
  g.time = f0 + 1300;
  check('… und endet dann', !cursed(g, HUMAN));
  // Spielstand mit zerstörtem und verfeindetem Dorf
  const h = Game.fromSave(JSON.parse(JSON.stringify(g.serialize())) as SaveData);
  check('Feindschaft und Zerstörung überstehen das Laden', villages(h).every((x) => x.hostile) && village(h, v.island) === null && h.islands[v.island].gold === 0);
}

// ---------- 7b. Zweites Dorf mit Gold, nachdem ein Dorf ohne Gold angegriffen wurde ----------
{
  let seed = 1, g = Game.create(seed, 3, { weltgroesse: 448 });
  const gold = (x: { island: number }) => g.islands[x.island].gold > 0;
  while (!(villages(g).some(gold) && villages(g).some((x) => !gold(x)))) g = Game.create(++seed, 3, { weltgroesse: 448 });
  const a = villages(g).find((x) => !gold(x))!, b = villages(g).find(gold)!;
  g.players[HUMAN].money = 1e6; g.seen.fill(1); run(g, 2); g.time = 4000;
  check('vor dem ersten Angriff: Rückfrage bei beiden, Gold nur beim zweiten', angriffFragen(g, a.island) && angriffFragen(g, b.island) && !/Gold/.test(angriffsFolgen(g, a.island)) && /Gold/.test(angriffsFolgen(g, b.island)), `Welt ${seed}`);
  const us = [0, 1, 2].map((i) => spawnUnit(g, 'infanterie', HUMAN, a.platz[0] + i - 1, a.platz[1]));
  orderAttack(g, us, a.huts[0]);
  for (let i = 0; i < 240 && !a.hostile; i++) g.tick(0.25);
  const text = angriffsFolgen(g, b.island);
  check('zweites Dorf mit Gold: es wird wieder gefragt, das Gold steht vorn', a.hostile && b.hostile && !angriffFragen(g, a.island) && angriffFragen(g, b.island) && /^<b>Zerstörst du das Dorf, versiegt das Gold/.test(text), text);
  const h = Game.fromSave(JSON.parse(JSON.stringify(g.serialize())) as SaveData);
  check('… auch nach dem Laden', !angriffFragen(h, a.island) && angriffFragen(h, b.island));
}

// ---------- 8. Spielstand ----------
{
  const g = Game.create(4, 2, {});
  const v = villages(g)[0];
  const s = schiffHin(g, v);
  run(g, 3);
  laden(s, [['stoff', 9]]);
  tauschen(g, v, quellen(g, v)[0], 'stoff', 3);
  const d = JSON.stringify(g.serialize());
  const h = Game.fromSave(JSON.parse(d) as SaveData), w = village(h, v.island)!;
  check('Speichern und Laden: Dorf, Vorrat, Bedarf und Gutschrift gleich', JSON.stringify(villages(g)) === JSON.stringify(villages(h)) && w.rest === 0.5 && hash(g.own) === hash(h.own));
  console.log(`  Dörfer im Spielstand: ${JSON.stringify(JSON.parse(d).ext.natives).length} Zeichen von ${d.length}`);
  run(g, 60); run(h, 60);
  check('danach läuft beides gleich weiter', g.rng() === h.rng() && JSON.stringify(villages(g)) === JSON.stringify(villages(h)));
}

// ---------- 9. Alte Spielstände (ohne Ureinwohner) ----------
{
  const alt = (g: Game) => { const d = JSON.parse(JSON.stringify(g.serialize())) as SaveData; delete d.ext!.natives; if (d.opts) delete d.opts.ureinwohner; return d; };
  let falsch = 0, welt = 0, zwei = 0, n = 0;
  for (let i = 0; i < 8; i++) {
    const g = Game.create(300 + i, 3, { weltgroesse: WORLD_SIZES[i % 3], ureinwohner: false });
    run(g, i < 4 ? 60 : 1500, 0.5);
    // ein Teil der Welt ist erkundet
    for (const isl of g.islands) if (isl.id % 2) g.reveal(isl.cx, isl.cy, 6);
    const d = alt(g), h = Game.fromSave(JSON.parse(JSON.stringify(d)) as SaveData);
    n += villages(h).length;
    for (const v of villages(h)) {
      const isl = h.islands[v.island];
      if (g.islandSeen(isl.id) || isl.heimat || g.buildings.some((b) => b.island === isl.id) || g.players.some((p) => p.brain && p.brain.island === isl.id)) falsch++;
    }
    let anders = 0;
    for (let k = 0; k < g.tiles.length; k++) if (g.tiles[k] !== h.tiles[k] && !dorfLand(h, k)) anders++;
    // Vergleich: derselbe Stand, ohne Ureinwohner geladen (beim Laden bekommen auch Marktkarren neue Nummern)
    const o = Game.fromSave(JSON.parse(JSON.stringify({ ...d, opts: { ...d.opts, ureinwohner: false } })) as SaveData);
    if (anders || h.buildings.filter((b) => !h.players[b.owner].natives).length !== g.buildings.length || h.nextId !== o.nextId || hash(g.seen) !== hash(h.seen)) welt++;
    const h2 = Game.fromSave(JSON.parse(JSON.stringify(h.serialize())) as SaveData);
    if (JSON.stringify(villages(h2)) !== JSON.stringify(villages(h))) zwei++;
    run(h, 30);
  }
  check('alter Spielstand: Dörfer nur auf unentdeckten, unbesiedelten Inseln', falsch === 0 && n > 0, `${n} Dörfer in 8 Ständen`);
  check('alter Spielstand behält seine Welt', welt === 0);
  check('beim zweiten Laden kommt nichts dazu', zwei === 0);
  const g = Game.create(301, 2, { ureinwohner: false });
  g.seen.fill(1);
  const h = Game.fromSave(alt(g));
  check('alles entdeckt: gar kein Dorf, und das bleibt so', !villages(h).length && !h.players.some((p) => p.natives) && !villages(Game.fromSave(JSON.parse(JSON.stringify(h.serialize())) as SaveData)).length);
}

// ---------- 10. Computergegner und Piraten ----------
{
  let gebaut = 0, schaden = 0, aufDorf = 0, handel = 0;
  for (const seed of [7, 21]) {
    const g = Game.create(seed, 3, {});
    // ein eigenes Kontor hält das Spiel am Laufen
    kontorBei(g, g.islands.find((i) => i.heimat)!.id);
    run(g, 2400, 0.5);
    for (const b of g.buildings) if (!g.players[b.owner].natives) { const k = g.idx(b.x, b.y); if (dorfLand(g, k)) gebaut++; }
    for (const v of villages(g)) for (const id of [v.chief, ...v.huts]) { const b = g.byId.get(id); if (!b || (b.hp !== undefined && b.hp < g.maxHp(b))) schaden++; }
    for (const p of g.players) if (p.ai && p.brain && village(g, p.brain.island)) aufDorf++;
  }
  check('40 Minuten mit Gegnern und Piraten: nichts ins Dorf gebaut, kein Schaden', gebaut === 0 && schaden === 0);
  check('kein Gegner wählt eine Dorfinsel als Heimat', aufDorf === 0);
  // Händler-Gegner mit Kontor auf der Dorfinsel tauscht Überschuss
  const g = Game.create(3, 1, {}), v = villages(g)[0];
  kontorBei(g, v.island, 1);
  const l = g.lagerOf(1, v.island)!;
  l.stoff = g.capOf(1, v.island); l[v.gives[0]] = 0;
  const wert = l[v.gives[0]];
  g.players[1].brain = { phase: 'aus' as never, island: v.island, t: -1e9, tries: 0, grid: false };
  run(g, 130);
  handel = l[v.gives[0]] - wert;
  check('Händler-Gegner tauscht mit dem Dorf auf seiner Insel', handel > 0, `${handel} t`);
}

// ---------- 11. Rechenzeit ----------
{
  const messe = (g: Game) => { const t = performance.now(); for (let i = 0; i < 4000; i++) g.tick(0.05); return performance.now() - t; };
  const a = Game.create(12, 0, { ureinwohner: false }), b = Game.create(12, 0, {});
  for (const v of villages(b)) markErkundet(b, v.island);
  messe(a); messe(b);
  let ohne = 0, mit = 0;
  for (let i = 0; i < 6; i++) { ohne += messe(a); mit += messe(b); }
  const je = (mit - ohne) / 24000;
  check('Rechenzeit je Spielschritt: kein spürbarer Zuwachs', je < 0.01, `ohne ${(ohne / 24000).toFixed(4)} ms, mit ${(mit / 24000).toFixed(4)} ms`);
}
console.log(fails ? `\n${fails} Prüfung(en) fehlgeschlagen` : '\nAlle Prüfungen bestanden');
process.exit(fails ? 1 : 0);
