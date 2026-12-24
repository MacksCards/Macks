// Logiktest: Eine nach festem Plan gespielte Stadt darf durch die bezahlten, reifenden Felder (Paket L4) nicht spürbar ärmer
// oder kleiner sein als vorher. Die Vergleichswerte VORHER stammen aus demselben Plan im Spiel vor den Feldern (Commit 9cdf581).
// Einzelne Städte schwanken stark (z. B. ein Brand ohne Feuerwehr) – verglichen wird der Schnitt aus 12 Welten.
// Ausführen im Projektordner:
//   npx esbuild scripts/spielerstadt-test.ts --bundle --platform=node --outfile=/tmp/s.cjs && node /tmp/s.cjs
// Beendet sich mit Fehlercode 1, wenn eine Prüfung fehlschlägt.
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { BUILDINGS, BuildingId, GOODS, GoodId } from '../src/data';
import { erzeugt } from '../src/ai';
import { ledger } from '../src/stats';
import { Building, Game, HUMAN } from '../src/game';
import { PFLANZEN, T, rng } from '../src/world';

/** Spieler baut nach festem Plan: Marktplatz, Häuser, dann Betriebe mit Feldern und Weiden */
function stadt(seed: number, minuten: number) {
  Math.random = rng(seed * 31 + 7);
  const g = Game.create(seed, 0);
  g.ev.message = () => {};
  g.money = 20000; g.seen.fill(1);
  const ship = g.myShips()[0];
  let k: Building | undefined;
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
    if (g.place('kontor', best[0], best[1]).ok) { k = g.kontor()!; break; }
  }
  if (!k) throw new Error('kein Kontor');
  const kk = k, l = g.lagerOf(HUMAN, k.island)!, N = g.size;
  for (const p of Object.keys(PFLANZEN) as (keyof typeof PFLANZEN)[]) g.islands[k.island].frucht[p] = 100;
  const bau = () => { for (const gd of ['holz', 'werkzeug', 'stein'] as GoodId[]) l[gd] = 40; };
  const feld = (x: number, y: number, s: number) => { const f = (g as unknown as { feldVon?: Int32Array }).feldVon; let n = 0; if (f) for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) if (f[g.idx(x + i, y + j)]) n++; return n; };
  const weg = (b: Building) => {
    const from = new Map<number, number>(), q: number[] = [];
    const frei = (c: number) => !g.occ[c] && g.own[c] === HUMAN && g.tiles[c] !== T.Wasser && g.tiles[c] !== T.Berg;
    for (const [x, y] of g.ring(b)) { const c = g.idx(x, y); if (g.roadLinked[c]) return; if (frei(c) && !from.has(c)) { from.set(c, -1); q.push(c); } }
    for (let h = 0; h < q.length; h++) {
      const c = q[h], x = c % N, y = (c / N) | 0;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const nk = g.idx(x + dx, y + dy), o = g.occ[nk] ? g.byId.get(g.occ[nk]) : undefined;
        if (g.roadLinked[nk] || o?.type === 'kontor') { const cells: [number, number][] = []; for (let cc = c; cc >= 0; cc = from.get(cc)!) if (!g.roads[cc]) cells.push([cc % N, (cc / N) | 0]); g.placeRoads(cells); return; }
      }
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nk = g.idx(x + dx, y + dy); if (!from.has(nk) && frei(nk) && !(g as unknown as { feldVon?: Int32Array }).feldVon?.[nk]) { from.set(nk, c); q.push(nk); } }
    }
  };
  const [kx, ky] = g.center(k);
  const put = (type: BuildingId, dmin: number, dmax: number, w = 0.1) => {
    g.unlocked.add(type); bau();
    const d = BUILDINGS[type], s = d.size / 2;
    let pick: [number, number] | null = null, bv = -1e9;
    const ms = g.buildings.filter((b) => b.type === 'markt').map((b) => g.center(b)); if (!ms.length || type === 'markt') ms.push([kx, ky]);
    const schafe = d.harvest?.res === 'feld' ? g.buildings.filter((b) => b.type === 'schaffarm').map((b) => g.center(b)) : [];
    for (const [mx, my] of ms) for (let y = Math.floor(my - dmax); y <= my + dmax; y++) for (let x = Math.floor(mx - dmax); x <= mx + dmax; x++) {
      const r = Math.hypot(x + s - mx, y + s - my);
      if (r < dmin || r > dmax || !g.canPlace(type, x, y).ok || feld(x, y, d.size)) continue;
      const v = (d.harvest ? g.siteEfficiency(type, x, y) * 3 : 0) - r * w - (schafe.some(([sx, sy]) => Math.hypot(sx - x - s, sy - y - s) < 7) ? 1 : 0);
      if (v > bv) { bv = v; pick = [x, y]; }
    }
    if (!pick || !g.place(type, pick[0], pick[1]).ok) return false;
    weg(g.buildingAt(pick[0], pick[1])!);
    return true;
  };
  const plan: [number, () => unknown][] = [
    [0, () => put('markt', 4, 7)], [0, () => put('markt', 12, 18)], [0, () => put('fischer', 0, 14)], [0, () => put('holzfaeller', 5, 12)], [0, () => put('kapelle', 3, 6)],
    [0, () => { for (let i = 0; i < 30; i++) put('haus', 3, 13); }],
    [60, () => put('schaffarm', 5, 11)], [60, () => put('schaffarm', 5, 11)], [60, () => put('weberei', 3, 11)], [120, () => put('fischer', 0, 14)],
    [240, () => put('getreidefarm', 5, 11)], [240, () => put('getreidefarm', 5, 11)], [240, () => put('muehle', 3, 11)], [240, () => put('baeckerei', 3, 11)],
    [360, () => put('weingut', 5, 11)], [360, () => put('wirtshaus', 3, 7)], [480, () => put('tabakplantage', 5, 11)], [480, () => put('tabakwaren', 3, 11)],
    [600, () => { for (let i = 0; i < 12; i++) put('haus', 3, 13); }], [900, () => put('schule', 3, 9)], [900, () => put('gewuerzplantage', 5, 11)],
  ];
  const got: Record<string, number> = {};
  let nx = 0;
  for (let i = 0; i <= minuten * 240; i++) {
    while (nx < plan.length && g.time >= plan[nx][0]) plan[nx++][1]();
    if (i % 4 === 0) { l.holz = l.werkzeug = l.stein = l.nahrung = 40; for (const [gd, v] of Object.entries(erzeugt(g, g.buildings.filter((b) => BUILDINGS[b.type].prod && b.owner === HUMAN)))) got[gd] = (got[gd] ?? 0) + v! / 60; }
    g.tick(0.25);
  }
  const hs = g.buildings.filter((b) => b.type === 'haus');
  return { geld: g.money, einw: hs.reduce((a, h) => a + h.residents, 0), got };
}

declare const process: { exitCode?: number };
let fails = 0;
const check = (name: string, cond: boolean, info = '') => {
  if (!cond) fails++;
  console.log(`${cond ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`);
};

/** Welt: Taler und Einwohner nach 40 Minuten im Spiel vor den Feldern */
const VORHER: Record<number, [number, number]> = {
  4242: [28834, 153], 7: [27475, 125], 99: [29774, 207], 2024: [27997, 168], 1: [27431, 150], 2: [30427, 176],
  3: [29873, 179], 5: [23382, 77], 8: [30108, 161], 13: [29518, 161], 21: [27070, 179], 34: [25903, 78],
};
const mittel = (l: number[]) => l.reduce((a, b) => a + b, 0) / l.length;
const jetzt = Object.keys(VORHER).map((s) => stadt(Number(s), 40)), vor = Object.values(VORHER);
const g1 = mittel(jetzt.map((r) => r.geld)), gv = mittel(vor.map((v) => v[0]));
const e1 = mittel(jetzt.map((r) => r.einw)), ev = mittel(vor.map((v) => v[1]));
check('Kasse nach 40 Minuten wie vor den Feldern (mindestens 95 %)', g1 >= gv * 0.95, `Ø ${Math.round(g1)} Taler, vorher ${Math.round(gv)}`);
check('Einwohner nach 40 Minuten wie vor den Feldern (mindestens 90 %)', e1 >= ev * 0.9, `Ø ${Math.round(e1)}, vorher ${Math.round(ev)}`);
const brot = mittel(jetzt.map((r) => r.got.getreide ?? 0)), alk = mittel(jetzt.map((r) => r.got.alkohol ?? 0));
check('Farmen und Plantagen liefern (Getreide, Alkohol)', brot > 60 && alk > 60, `Ø ${Math.round(brot)} t Getreide, ${Math.round(alk)} t Alkohol in 40 Minuten`);
console.log(fails ? `\n${fails} Prüfung(en) fehlgeschlagen` : '\nAlle Prüfungen bestanden');
if (fails) process.exitCode = 1;
