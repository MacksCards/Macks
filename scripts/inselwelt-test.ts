// Inselwelt wie im Vorbild (Paket L5) und Inseln erkunden (Regel 17) – ohne Browser.
// Prüft: fünf Größenklassen, größere Welt (Klein/Normal/Groß), große Inseln etwa doppelt so groß wie früher,
// kleine fruchtbarer und öfter mit Gold, jede Insel ein zusammenhängendes Stück mit Wasser zum Nachbarn,
// alte Spielstände behalten ihre Welt; Erkunden: Inselkarte nur einmal je Insel, Antippen an Land und Küste,
// Zeichen für Erz und Gold am Berg, erkundete Inseln im Spielstand.
// Ausführen im Projektordner:
//   npx esbuild scripts/inselwelt-test.ts --bundle --platform=node --outfile=/tmp/inselwelt-test.cjs && node /tmp/inselwelt-test.cjs
// Beendet sich mit Fehlercode 1, wenn eine Prüfung fehlschlägt.
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { DEFAULT_OPTIONS, Game, HUMAN, type SaveData } from '../src/game';
import { dorfLand } from '../src/natives';
import {
  GROESSEN, GROESSE_NAME, KLASSEN, LEGACY_SIZE, PFLANZEN, T, WORLD_SIZE, WORLD_SIZES, generateWorld, generateWorldV1, groesseRang,
  type Groesse, type Island, type Pflanze, type World,
} from '../src/world';
import { BERG_BIS, NAH, bergZeichen, erkundet, inselAmPunkt, inselZeichen, inselInfo, markErkundet, neuErkundet, system as erkundenSystem } from '../src/erkunden';
import { ISLAND_DIST, islandSymbols } from '../src/render/citysigns';

declare const process: { exitCode?: number };
let fails = 0;
const check = (name: string, cond: boolean, info = '') => {
  if (!cond) fails++;
  console.log(`${cond ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`);
};
const avg = (a: number[]) => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length);

// ---------- Größenklassen in der Welt „Normal“ ----------
{
  const per: Record<string, { land: number[]; voll: number[]; gold: number; n: number }> = {};
  let worlds = 0, allClasses = 0, allPlants = 0, withOre = 0, withGold = 0, homeOk = 0, minLand = Infinity, minBau = Infinity;
  let pieces = 0, touching = 0, unreachable = 0, counts: number[] = [];
  for (let s = 1; s <= 40; s++) {
    const w = generateWorld(s * 7919 + 13);
    worlds++;
    counts.push(w.islands.length);
    const N = w.size;
    if (new Set(w.islands.map((i) => i.groesse)).size === 5) allClasses++;
    const plants = new Set<Pflanze>();
    for (const i of w.islands) {
      const p = (per[i.groesse] ??= { land: [], voll: [], gold: 0, n: 0 });
      p.n++; p.land.push(i.land); p.voll.push(Object.values(i.frucht).filter((v) => v === 100).length); if (i.gold) p.gold++;
      for (const [k, v] of Object.entries(i.frucht)) if ((v ?? 0) > 0) plants.add(k as Pflanze);
      minLand = Math.min(minLand, i.land);
      let bau = 0;
      for (let y = i.y0; y <= i.y1; y++) for (let x = i.x0; x <= i.x1; x++) {
        const k = y * N + x;
        if (w.island[k] === i.id && (w.tiles[k] === T.Gras || w.tiles[k] === T.Wald)) bau++;
      }
      minBau = Math.min(minBau, bau);
    }
    if (plants.size === 6) allPlants++;
    if (w.islands.some((i) => i.erz > 0)) withOre++;
    if (w.islands.some((i) => i.gold > 0)) withGold++;
    const home = w.islands.find((i) => i.heimat);
    if (home && home.erz > 0 && Object.values(home.frucht).some((v) => v === 100) && groesseRang(home.groesse) >= 3) homeOk++;
    pieces += w.islands.filter((i) => !onepiece(w, i)).length;
    touching += touchCount(w);
    unreachable += unreachableIslands(w);
  }
  const line = GROESSEN.map((k) => `${GROESSE_NAME[k]} Ø${Math.round(avg(per[k]?.land ?? []))}`).join(', ');
  check('fünf Größenklassen mit Namen', GROESSEN.length === 5 && GROESSEN.every((k) => !!GROESSE_NAME[k] && !!KLASSEN[k]));
  check('fast jede Welt hat alle fünf Klassen', allClasses >= worlds * 0.9, `${allClasses}/${worlds}`);
  check('Klassen nach Größe geordnet', GROESSEN.every((k, i) => i === 0 || avg(per[GROESSEN[i - 1]].land) > avg(per[k].land)), line);
  // früher: größte Klasse im Mittel 2 438 Felder Land, kleinste 464 (mindestens 320)
  check('große Inseln etwa doppelt so groß wie früher (Ø über 4 400 statt 2 438)', avg(per.sehrgross.land) > 4400, `${Math.round(avg(per.sehrgross.land))}`);
  check('auch die kleinsten Inseln sind größer als früher (Ø über 600 statt 464, nie unter 540)', avg(per.sehrklein.land) > 600 && minLand >= 540, `Ø ${Math.round(avg(per.sehrklein.land))}, kleinste ${minLand}`);
  check('jede Insel trägt eine echte Siedlung (mindestens 400 Bauplätze ohne Strand und Berg)', minBau >= 400, String(minBau));
  check('Welt „Normal“ hat Platz für dich und drei Gegner (mindestens 16 Inseln)', Math.min(...counts) >= 16, `${Math.min(...counts)}–${Math.max(...counts)}`);
  const voll = (k: Groesse) => avg(per[k].voll), gold = (k: Groesse) => per[k].gold / per[k].n;
  check('kleine Inseln sind fruchtbarer (mehr Pflanzen auf 100 %)', voll('sehrklein') > voll('gross') && voll('klein') > voll('sehrgross'),
    GROESSEN.map((k) => voll(k).toFixed(2)).join(' / '));
  check('Gold selten auf großen, öfter auf kleinen Inseln', gold('sehrgross') < 0.08 && gold('gross') < 0.1 && gold('klein') > 0.25 && gold('sehrklein') > 0.25,
    GROESSEN.map((k) => `${Math.round(gold(k) * 100)} %`).join(' / '));
  check('in jeder Welt alle sechs Plantagen-Pflanzen und Erz', allPlants === worlds && withOre === worlds, `${allPlants}/${withOre} von ${worlds}`);
  check('Gold in (fast) jeder Welt', withGold >= worlds * 0.95, `${withGold}/${worlds}`);
  check('Heimatinsel: mindestens mittelgroß, mit Erz und einer Pflanze auf 100 %', homeOk === worlds, `${homeOk}/${worlds}`);
  check('jede Insel ist ein zusammenhängendes Stück Land (keine Brocken)', pieces === 0, `${pieces} Inseln in Stücken`);
  check('zwischen zwei Inseln liegt immer Wasser (nie Land an Land)', touching === 0, `${touching} Berührungen`);
  check('jede Insel ist vom Start aus per Schiff erreichbar', unreachable === 0, `${unreachable} unerreichbar`);
}

// ---------- Weltgrößen ----------
{
  const n = WORLD_SIZES.map((sz) => generateWorld(777, sz).islands.length);
  check('drei Weltgrößen, „Normal“ (384) ist Standard', WORLD_SIZES.length === 3 && WORLD_SIZE === 384 && WORLD_SIZES[1] === WORLD_SIZE && DEFAULT_OPTIONS.weltgroesse === WORLD_SIZE);
  check('größere Welt = mehr Inseln', n[0] < n[1] && n[1] < n[2], n.join(' / '));
  const g = Game.create(4711, 3);
  check('neues Spiel ohne Angabe: Welt „Normal“', g.size === 384 && g.opts.weltgroesse === 384);
  const gk = Game.create(4711, 3, { weltgroesse: 320 });
  check('Weltgröße wählbar (Klein)', gk.size === 320);
  const gx = Game.create(4711, 3, { weltgroesse: 999 });
  check('unbekannte Größe → Normal', gx.size === 384);
  const back = Game.fromSave(JSON.parse(JSON.stringify(gk.serialize())));
  check('Weltgröße bleibt im Spielstand', back.size === 320 && back.islands.length === gk.islands.length);
  check('gleiche Nummer = gleiche Welt', Game.create(4711, 3).tiles.every((t, i) => t === g.tiles[i]));
}

// ---------- alte Spielstände behalten ihre Welt ----------
{
  // Prüfsummen der alten Welt (240 × 240, drei Klassen), gemessen mit dem Stand vor L5 (7a2f078)
  const OLD: Record<number, [number, number, number, number]> = {
    4711: [1778659652, 3307314641, 1125057616, 13], 12345: [1792799688, 2168270667, 1825165961, 12], 99: [3262333885, 2022705398, 756561706, 14],
  };
  let same = 0;
  for (const [seed, want] of Object.entries(OLD)) {
    const w = generateWorldV1(Number(seed), 240, true);
    const isl = JSON.stringify(w.islands.map((i) => [i.name, i.groesse, i.land, i.erz, i.gold, i.erzStart, i.erzDeep, !!i.erzEndlos, !!i.heimat, i.frucht]));
    let s = 0; for (const c of isl) s = (Math.imul(s, 31) + c.charCodeAt(0)) >>> 0;
    const got = [fnv(w.tiles), fnv(Uint8Array.from(w.island, (v) => v + 1)), s, w.islands.length];
    if (got.every((v, i) => v === want[i])) same++; else console.log('   ', seed, got.join(','), 'statt', want.join(','));
  }
  check('alte Welterzeugung (für Stände der Version 3) unverändert', same === 3, `${same}/3`);
  // Stand mit alter 240er-Welt (wie ihn die Fassung vor L5 schrieb): lädt mit seiner Welt, Spiel läuft
  const w = generateWorldV1(4711, LEGACY_SIZE, true);
  const d = oldSave(w, 6);
  let ok = false, why = '';
  try {
    const g = Game.fromSave(d);
    for (let i = 0; i < 8; i++) g.tick(0.25);
    ok = g.size === 240 && g.islands.length === w.islands.length && g.islands.every((i, n) => i.name === w.islands[n].name && i.groesse === w.islands[n].groesse)
      && g.tiles.every((t, i) => t === w.tiles[i] || dorfLand(g, i) || g.players[g.own[i]]?.pirate); // nur ein neues Dorf und (M2) das Piratennest lichten ein paar Bäume (unentdeckte Inseln)
    // ohne Feld „erkunden“: schon entdeckte Inseln gelten als erkundet (keine Flut von Inselkarten nach dem Laden)
    ok &&= erkundet(g, 0) && !erkundet(g, g.islands.length - 1);
    const again = Game.fromSave(JSON.parse(JSON.stringify(g.serialize())));
    ok &&= again.size === 240 && erkundet(again, 0);
    if (!ok) why = `Größe ${g.size}, Inseln ${g.islands.length}`;
  } catch (e) { why = String(e); }
  check('alter Spielstand (240 × 240, Version 6) lädt mit seiner Welt', ok, why);
  // Version 3: Inseln werden aus der Startzahl mit der alten Erzeugung berechnet
  const d3 = oldSave(w, 3);
  ok = false; why = '';
  try {
    const g = Game.fromSave(d3);
    g.tick(0.25);
    ok = g.size === 240 && g.islands.length === w.islands.length && g.islands.every((i, n) => i.name === w.islands[n].name && i.land === w.islands[n].land);
  } catch (e) { why = String(e); }
  check('Spielstand Version 3 lädt mit der alten Inselwelt', ok, why);
}

// ---------- Erkunden ----------
{
  const g = Game.create(20261113, 3);
  const home = g.islands.find((i) => i.heimat)!;
  const ship = g.myShips()[0];
  check('neues Spiel: noch keine Insel erkundet', g.islands.every((i) => !erkundet(g, i.id)));
  for (let i = 0; i < 4; i++) g.tick(0.25);
  check('Start: das Schiff liegt weit genug vor der Küste (keine Karte schon beim Start)', neuErkundet(g).length === 0);
  // Schiff 5–6 Felder vor die Heimatküste
  const c = g.homeCoast()!;
  const spot = waterNear(g, c[0], c[1], 5, 6)!;
  ship.x = spot[0] + 0.5; ship.y = spot[1] + 0.5; ship.path = [];
  for (let i = 0; i < 4; i++) g.tick(0.25);
  const neu = neuErkundet(g);
  check('Anfahren: Heimatinsel ist erkundet und für die Inselkarte gemeldet', erkundet(g, home.id) && neu.includes(home.id), neu.join(','));
  for (let i = 0; i < 12; i++) g.tick(0.25);
  check('nur einmal je Insel (keine zweite Meldung)', !neuErkundet(g).includes(home.id));
  const far = g.islands.filter((i) => i.id !== home.id).sort((a, b) => Math.hypot(b.cx - ship.x, b.cy - ship.y) - Math.hypot(a.cx - ship.x, a.cy - ship.y))[0];
  check('weit entfernte Insel bleibt unerkundet', !erkundet(g, far.id));
  check(`„nah“ = höchstens ${NAH} Felder bis zum Land`, NAH >= 6 && NAH <= 10);
  // Antippen: Land, Strand, flaches Wasser an der Küste; nicht weit draußen und nicht im Nebel
  g.seen.fill(0);
  const other = g.islands.find((i) => i.id !== home.id && !g.buildings.some((b) => b.island === i.id))!;
  const sand = tileOf(g, other, T.Sand)!;
  for (let y = other.y0 - 4; y <= other.y1 + 4; y++) for (let x = other.x0 - 4; x <= other.x1 + 4; x++) if (g.inMap(x, y)) g.seen[g.idx(x, y)] = 1;
  const inner = tileOf(g, other, T.Gras) ?? tileOf(g, other, T.Wald)!;
  const shore = waterNear(g, sand[0], sand[1], 1, 1)!;
  const open = waterNear(g, sand[0], sand[1], 5, 6, other.id)!;
  check('Antippen: Land der Insel', inselAmPunkt(g, inner[0] + 0.5, inner[1] + 0.5) === other.id);
  check('Antippen: Strand', inselAmPunkt(g, sand[0] + 0.5, sand[1] + 0.5) === other.id);
  check('Antippen: Wasser direkt an der Küste', inselAmPunkt(g, shore[0] + 0.5, shore[1] + 0.5, 1.5) === other.id, `${shore}`);
  check('Antippen: offenes Meer trifft keine Insel', inselAmPunkt(g, open[0] + 0.5, open[1] + 0.5, 1.5) === -1);
  const hidden = g.islands.find((i) => i.id !== other.id && i.id !== home.id)!;
  const hl = tileOf(g, hidden, T.Gras) ?? tileOf(g, hidden, T.Sand)!;
  check('Antippen: Insel im Nebel zeigt nichts', inselAmPunkt(g, hl[0] + 0.5, hl[1] + 0.5) === -1);
  // Inhalt der Karte
  const info = inselInfo(g, other.id)!;
  check('Inselkarte: Name, Größenklasse, Klima, Besitzer', info.name === other.name && info.groesse === GROESSE_NAME[other.groesse] && /lich$/.test(info.klima) && info.besitzer === 'Unbesiedelt');
  check('Inselkarte: Getreide und alle sechs Plantagen-Pflanzen mit Prozent', info.pflanzen.length === 7 && info.pflanzen[0].id === 'getreide' && info.pflanzen[0].prozent === 100
    && (Object.keys(PFLANZEN) as Pflanze[]).every((p) => info.pflanzen.find((x) => x.id === p)?.prozent === (other.frucht[p] ?? 0)));
  check('Inselkarte: Vorkommen im Berg wie in den Inseldaten', info.gold === (other.gold > 0) && (info.erz !== null) === (other.erz > 0 || other.erzStart > 0 || !!other.erzEndlos));
  const hk = g.homeCoast()!;
  // Kontor auf der Heimatinsel → „Deine Insel“
  let placed = false;
  for (let y = hk[1] - 6; y <= hk[1] + 6 && !placed; y++) for (let x = hk[0] - 6; x <= hk[0] + 6 && !placed; x++) placed = !!g.placeNeutral('kontor', x, y, HUMAN);
  check('Inselkarte: eigene Insel heißt „Deine Insel“', placed && inselInfo(g, home.id)!.besitzer === 'Deine Insel' && inselInfo(g, home.id)!.eigen);
  // Zeichen am Berg
  let okMarks = 0, withDep = 0, noDep = 0, badNoDep = 0;
  for (const il of g.islands) {
    const z = bergZeichen(g, il.id);
    const dep = il.erz > 0 || il.erzDeep > 0 || !!il.erzEndlos || il.gold > 0;
    if (!dep) { noDep++; if (z.length) badNoDep++; continue; }
    if (!hasBerg(g, il)) continue;
    withDep++;
    const onBerg = z.every((m) => g.tiles[g.idx(Math.floor(m.x), Math.floor(m.y))] === T.Berg && g.islandOf[g.idx(Math.floor(m.x), Math.floor(m.y))] === il.id);
    const kinds = new Set(z.map((m) => m.art));
    if (z.length && onBerg && kinds.has('gold') === il.gold > 0 && kinds.has('erz') === (il.erz > 0 || il.erzDeep > 0 || !!il.erzEndlos)) okMarks++;
  }
  check('Zeichen am Berg: Erz bzw. Gold stehen auf einem Bergfeld der Insel', okMarks === withDep && withDep > 0, `${okMarks}/${withDep}`);
  check('Zeichen am Berg: Inseln ohne Vorkommen haben keins', badNoDep === 0, `${badNoDep}/${noDep}`);
  // Erz ehrlich (Regel 16): Restmenge oben, „oben abgebaut“ mit Rest für die tiefe Erzmine, ganz erschöpft
  {
    const ore = g.islands.find((i) => i.erz > 0 && !i.erzEndlos && !i.gold && hasBerg(g, i))!;
    const save = { erz: ore.erz, deep: ore.erzDeep };
    ore.erz = 120;
    const a = inselInfo(g, ore.id)!;
    ore.erz = 0; ore.erzDeep = 300;
    const b = inselInfo(g, ore.id)!, zb = bergZeichen(g, ore.id);
    ore.erzDeep = 0;
    const c = inselInfo(g, ore.id)!, zc = bergZeichen(g, ore.id);
    ore.erz = save.erz; ore.erzDeep = save.deep;
    check('Erz: Restmenge oben („noch 120 t“)', a.erzStand === 'voll' && /noch 120 t/.test(a.erz ?? ''), a.erz ?? '');
    check('Erz: oben abgebaut, tiefe Erzmine fördert noch („tief noch 300 t“), Schild am Berg als „tief“', b.erzStand === 'tief' && /oben abgebaut, tief noch 300 t/.test(b.erz ?? '')
      && zb.some((z) => z.art === 'erz' && z.tief), b.erz ?? '');
    check('Erz: ganz erschöpft – grau, kein Schild am Berg', c.erzStand === 'leer' && c.erz === 'erschöpft' && !zc.some((z) => z.art === 'erz'));
  }
  // Spielstand: erkundete Inseln bleiben erkundet
  markErkundet(g, other.id);
  const saved = JSON.parse(JSON.stringify(g.serialize())) as SaveData;
  check('Spielstand: Feld „erkunden“ mit den erkundeten Inseln', Array.isArray(saved.ext?.erkunden) && (saved.ext!.erkunden as number[]).includes(other.id));
  const back = Game.fromSave(saved);
  check('Spielstand: erkundete Inseln nach dem Laden', erkundet(back, home.id) && erkundet(back, other.id) && !erkundet(back, far.id) && neuErkundet(back).length === 0);
  // Laden ohne das Feld bei einem frischen Spiel (Zeit 0): nichts erkundet
  const fresh = Game.create(5, 1);
  erkundenSystem.load!(fresh, undefined);
  check('frisches Spiel ohne Feld: nichts erkundet', fresh.islands.every((i) => !erkundet(fresh, i.id)));
}

// ---------- Erz und Gold immer genau einmal markiert (Anfahrt mit echter Sichtweite) ----------
{
  // Ein Schiff fährt in jeder Welt wirklich zu den Inseln mit Vorkommen. Ab dem Augenblick, in dem eine Insel als
  // erkundet gilt, muss bei jedem Zoom (7 bis 110) jede Art genau einmal gezeichnet werden: als Schild auf einem
  // entdeckten Bergfeld oder als Symbol in der Inselmitte.
  let inseln = 0, stand = 0, falsch = 0, imNebel = 0, neben = 0, amBerg = 0, mitte = 0, dortSpaeter = 0;
  let erstes = '';
  const pruefe = (g: Game, il: Island) => {
    stand++;
    const syms = islandSymbols(il);
    const soll = { erz: syms.some((s) => s.icon === '⛏️') ? 1 : 0, gold: syms.some((s) => s.icon === '🥇') ? 1 : 0 };
    for (let dist = 7; dist <= 110; dist += 0.5) {
      const z = inselZeichen(g, il.id, dist, ISLAND_DIST);
      for (const m of z.berg) {
        const k = g.idx(Math.floor(m.x), Math.floor(m.y));
        if (!g.seen[k]) imNebel++;
        if (g.tiles[k] !== T.Berg || g.islandOf[k] !== il.id) neben++;
      }
      const ist = { erz: z.berg.filter((m) => m.art === 'erz').length + (z.mitteErz ? 1 : 0), gold: z.berg.filter((m) => m.art === 'gold').length + (z.mitteGold ? 1 : 0) };
      if (ist.erz !== soll.erz || ist.gold !== soll.gold) { falsch++; erstes ||= `Welt ${g.seed}, ${il.name}, Abstand ${dist}: ${JSON.stringify(ist)} statt ${JSON.stringify(soll)}`; }
    }
    return inselZeichen(g, il.id, 30, ISLAND_DIST).berg.length > 0;
  };
  for (const seed of [1, 22, 333, 4444, 55555, 15851]) {
    const g = Game.create(seed, 0, { piraten: false, ereignisse: 'aus' });
    const ship = g.myShips()[0];
    const ziele = g.islands.filter((i) => islandSymbols(i).some((s) => s.icon === '⛏️' || s.icon === '🥇'))
      .sort((a, b) => Math.hypot(a.cx - ship.x, a.cy - ship.y) - Math.hypot(b.cx - ship.x, b.cy - ship.y));
    for (const il of ziele) {
      // zum Küstenwasser der Insel fahren, das dem Schiff am nächsten liegt (die Überfahrt in Etappen, wie Tippen im Spiel)
      for (let n = 0; n < 4000 && !erkundet(g, il.id); n++) {
        if (!ship.path.length && !g.moveShip(ship, il.cx + 0.5, il.cy + 0.5)) break;
        g.tick(0.25);
      }
      if (!erkundet(g, il.id)) continue;
      inseln++;
      if (pruefe(g, il)) amBerg++; else mitte++;
      // noch ein Stück an der Küste entlang: es wird mehr entdeckt, die Zeichen müssen durchgehend stimmen
      const r = Math.max(il.x1 - il.x0, il.y1 - il.y0) / 2 + 5, a0 = Math.atan2(ship.y - il.cy, ship.x - il.cx);
      let da = false;
      for (let q = 1; q <= 4; q++) {
        g.moveShip(ship, il.cx + Math.cos(a0 + q * 0.5) * r, il.cy + Math.sin(a0 + q * 0.5) * r);
        for (let n = 0; n < 60 && ship.path.length; n++) { g.tick(0.25); if (n % 8 === 0) da = pruefe(g, il); }
      }
      if (da) dortSpaeter++;
    }
  }
  check('Erz und Gold: auf jeder erkundeten Insel bei jedem Zoom genau ein Zeichen je Art', falsch === 0 && inseln >= 60, erstes || `${inseln} Inseln in 6 Welten, ${stand} Stände × 207 Zoomstufen`);
  check('Erz und Gold: Schilder nur auf entdeckten Bergfeldern der Insel', imNebel === 0 && neben === 0, `im Nebel ${imNebel}, daneben ${neben}`);
  check('Erz und Gold: beides kommt vor – Symbol in der Mitte (Berg im Nebel) und Schild am Berg', mitte > 0 && dortSpaeter > 0, `beim Anfahren ${mitte} in der Mitte, ${amBerg} am Berg; nach einem Stück Küstenfahrt ${dortSpaeter} am Berg; Schild bis Abstand ${BERG_BIS}`);
}

console.log(fails ? `\n${fails} Prüfung(en) fehlgeschlagen` : '\nAlle Prüfungen bestanden');
if (fails) process.exitCode = 1;

// ---------- Hilfen ----------

function fnv(a: ArrayLike<number>) { let x = 2166136261; for (let i = 0; i < a.length; i++) { x ^= a[i] & 0xff; x = Math.imul(x, 16777619) >>> 0; } return x; }

/** Insel ein Stück (4er-Nachbarschaft)? */
function onepiece(w: World, i: Island): boolean {
  const N = w.size, seen = new Set<number>();
  let start = -1;
  for (let y = i.y0; y <= i.y1 && start < 0; y++) for (let x = i.x0; x <= i.x1; x++) if (w.island[y * N + x] === i.id) { start = y * N + x; break; }
  const q = [start]; seen.add(start);
  while (q.length) {
    const k = q.pop()!, x = k % N, y = (k / N) | 0;
    for (const nk of [k + 1, k - 1, k + N, k - N]) {
      const nx = nk % N, ny = (nk / N) | 0;
      if (nk < 0 || nk >= N * N || Math.abs(nx - x) + Math.abs(ny - y) !== 1 || seen.has(nk) || w.island[nk] !== i.id) continue;
      seen.add(nk); q.push(nk);
    }
  }
  return seen.size === i.land;
}

/** Landfelder, an die (8er-Nachbarschaft) Land einer anderen Insel grenzt */
function touchCount(w: World): number {
  const N = w.size;
  let n = 0;
  for (let y = 1; y < N - 1; y++) for (let x = 1; x < N - 1; x++) {
    const a = w.island[y * N + x];
    if (a < 0) continue;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const b = w.island[(y + j) * N + x + i]; if (b >= 0 && b !== a) n++; }
  }
  return n;
}

/** Inseln ohne Wasserfeld daneben, das vom Start des Spielers aus über das Meer erreichbar ist */
function unreachableIslands(w: World): number {
  const N = w.size, reach = new Uint8Array(N * N);
  const [sx, sy] = w.starts[0];
  const q = [sy * N + sx]; reach[q[0]] = 1;
  while (q.length) {
    const k = q.pop()!, x = k % N;
    for (const nk of [x + 1 < N ? k + 1 : -1, x > 0 ? k - 1 : -1, k + N, k - N]) {
      if (nk < 0 || nk >= N * N || reach[nk] || w.tiles[nk] !== T.Wasser) continue;
      reach[nk] = 1; q.push(nk);
    }
  }
  let bad = 0;
  for (const i of w.islands) {
    let ok = false;
    for (let y = Math.max(1, i.y0 - 1); y <= Math.min(N - 2, i.y1 + 1) && !ok; y++) for (let x = Math.max(1, i.x0 - 1); x <= Math.min(N - 2, i.x1 + 1); x++) {
      const k = y * N + x;
      if (reach[k] && (w.island[k + 1] === i.id || w.island[k - 1] === i.id || w.island[k + N] === i.id || w.island[k - N] === i.id)) { ok = true; break; }
    }
    if (!ok) bad++;
  }
  return bad;
}

/** Wasserfeld im Abstand lo..hi vom Punkt (avoid: ohne Land dieser Insel im Umkreis von 3 Feldern) */
function waterNear(g: Game, cx: number, cy: number, lo: number, hi: number, avoid = -1): [number, number] | null {
  let best: [number, number] | null = null, bd = Infinity;
  for (let y = cy - hi - 1; y <= cy + hi + 1; y++) for (let x = cx - hi - 1; x <= cx + hi + 1; x++) {
    if (!g.inMap(x, y) || !g.isWater(g.idx(x, y))) continue;
    const d = Math.hypot(x - cx, y - cy);
    if (d < lo || d > hi + 0.5) continue;
    if (avoid >= 0) {
      let near = false;
      for (let j = -3; j <= 3 && !near; j++) for (let i = -3; i <= 3; i++) if (g.inMap(x + i, y + j) && g.islandOf[g.idx(x + i, y + j)] >= 0) { near = true; break; }
      if (near) continue;
    }
    // möglichst ohne fremdes Land in der Nähe
    let land = 0;
    for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) if (g.inMap(x + i, y + j) && !g.isWater(g.idx(x + i, y + j))) land++;
    const sc = Math.abs(d - (lo + hi) / 2) + land * 0.01;
    if (sc < bd) { bd = sc; best = [x, y]; }
  }
  return best;
}

function tileOf(g: Game, il: Island, t: T): [number, number] | null {
  for (let y = il.y0; y <= il.y1; y++) for (let x = il.x0; x <= il.x1; x++) if (g.islandOf[g.idx(x, y)] === il.id && g.tiles[g.idx(x, y)] === t) return [x, y];
  return null;
}

function hasBerg(g: Game, il: Island): boolean { return !!tileOf(g, il, T.Berg); }

/** Spielstand, wie ihn die Fassung vor L5 mit einer 240er-Welt schrieb (Version 6 mit Welt bzw. Version 3 ohne) */
function oldSave(w: World, v: 3 | 6): SaveData {
  const N = w.size, NN = N * N;
  const enc = (a: ArrayLike<number>) => { let s = ''; for (let i = 0; i < a.length; i++) s += String.fromCharCode(a[i] + 48); return s; };
  const runs: string[] = [];
  for (let i = 0; i < NN;) { let j = i; while (j < NN && w.island[j] === w.island[i]) j++; runs.push(`${w.island[i]}*${j - i}`); i = j; }
  // die erste Insel ist schon (teilweise) entdeckt
  const seen = new Uint8Array(NN);
  const i0 = w.islands[0];
  for (let y = i0.y0; y <= i0.y1; y++) for (let x = i0.x0; x <= i0.x1; x++) seen[y * N + x] = 1;
  const [sx, sy] = w.starts[0];
  const d: SaveData = {
    v, seed: 4711, tiles: enc(w.tiles), roads: '0'.repeat(NN), seen: enc(seen), buildings: [],
    ships: [{ id: 1, type: 'handel_klein', owner: HUMAN, name: 'Morgenstern', x: sx + 0.5, y: sy + 0.5, dir: 0, path: [], slots: [{ g: null, n: 0 }, { g: null, n: 0 }, { g: null, n: 0 }, { g: null, n: 0 }] }],
    players: [{ id: HUMAN, name: 'Du', color: 0x2f6fd0, ai: false, money: 15000 }],
    lager: {}, nextId: 2, time: 600, quest: 0, unlocked: [], best: [0, 0, 0, 0, 0],
  } as unknown as SaveData;
  if (v >= 4) (d as unknown as { world: unknown }).world = { size: N, islandOf: runs.join(','), islands: JSON.parse(JSON.stringify(w.islands)), starts: w.starts };
  return d;
}
