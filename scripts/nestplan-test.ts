// Prüft den Lageplan des Piratennests (src/render/nestplan.ts) in vielen Zufallswelten, ohne Browser: Feuer, Steg und
// Tor sind da, nichts steht ineinander, im Wald oder außerhalb des Piratenlands, der Ankerplatz bleibt frei, Hütten
// schauen zum Feuer, Soldaten kommen noch bis ans Piratenkontor, gleiche Welt = gleicher Plan, zerstört = kein Plan.
// Lauf:  npx esbuild scripts/nestplan-test.ts --bundle --platform=node --outfile=/tmp/np.cjs && node /tmp/np.cjs
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { Game } from '../src/game';
import { bodenAn } from '../src/landhoehe';
import { nest, nestRadius } from '../src/piraten';
import { baumfrei, beruehrt, grasfrei, GRUNDRISS, kahl, modellStufe } from '../src/render/dorfplan';
import { hausratSperre, nestAnlage, siedlungRichtung } from '../src/render/nestplan';
import { T, WORLD_SIZES } from '../src/world';

let fails = 0;
const check = (name: string, ok: boolean, info = '') => { console.log(`${ok ? '✓' : '✗'} ${name}${info ? ` – ${info}` : ''}`); if (!ok) fails++; };

const WELTEN = 60;
let nester = 0, ineinander = 0, imHaus = 0, imWald = 0, fremd = 0, trocken = 0, anker = 0, falschRum = 0, anders = 0, ohnePfad = 0, gras = 0, zu = 0, zeit = 0;
const da: Record<string, number> = {}, formen = new Set<number>(), bad: string[] = [];
for (let seed = 1; seed <= WELTEN; seed++) {
  const opts = { weltgroesse: WORLD_SIZES[seed % WORLD_SIZES.length] }, g = Game.create(seed, 1 + (seed % 3), opts), h = (x: number, z: number) => bodenAn(g, x, z);
  h(3, 3);
  const t0 = performance.now(), a = nestAnlage(g, h);
  zeit = Math.max(zeit, performance.now() - t0);
  if (!a) continue;
  nester++;
  if (seed <= 4) {
    const g2 = Game.create(seed, 1 + (seed % 3), opts), b = nestAnlage(g2, (x, z) => bodenAn(g2, x, z));
    if (JSON.stringify(a) !== JSON.stringify(b)) anders++;
  }
  for (const w of new Set(a.teile.map((t) => t.was.replace(/-[ab]$/, '')))) da[w] = (da[w] ?? 0) + 1;
  const n = nest(g)!;
  const land = (x: number, z: number) => a.bauten.some((b) => Math.hypot(x - b.x, z - b.z) <= nestRadius(b.was) + 0.75);
  a.teile.forEach((t, i) => {
    for (const u of a.teile.slice(i + 1)) if (!(/palisade|tor/.test(t.was) && /palisade|tor/.test(u.was)) && beruehrt(t, u)) { ineinander++; bad.push(`${seed} ${t.was} in ${u.was}`); }
    for (const b of a.bauten) if (beruehrt(t, b)) { imHaus++; bad.push(`${seed} ${t.was} in ${b.was}`); }
    // Felder unter dem Teil
    const [x0, x1, z0, z1] = GRUNDRISS[t.was], c = Math.cos(t.rot), s = Math.sin(t.rot);
    for (let q = x0; q <= x1; q += 0.25) for (let d = z0; d <= z1; d += 0.25) {
      const x = t.x + q * c + d * s, z = t.z - q * s + d * c, k = g.idx(Math.floor(x), Math.floor(z));
      if (Math.hypot(x - n.anker[0], z - n.anker[1]) < 0.9) { anker++; bad.push(`${seed} ${t.was} am Ankerplatz`); }
      if (g.isWater(k)) continue;
      if (g.tiles[k] === T.Wald && !/palisade|tor|wrack|boot|steg/.test(t.was)) { imWald++; bad.push(`${seed} ${t.was} im Wald`); }
      if (!land(x, z)) { fremd++; if (fremd < 30) bad.push(`${seed} ${t.was} außerhalb des Piratenlands`); }
    }
    if (!/steg|wrack|boot/.test(t.was) && h(t.x, t.z) < 0.15) { trocken++; bad.push(`${seed} ${t.was} im Wasser`); }
  });
  for (const b of a.bauten) {
    if (b.was === 'piratenhuette') {
      const q = g.byId.get(b.id)!, rot = siedlungRichtung(g, q)!, zum = Math.atan2(a.feuer[0] - b.x, a.feuer[1] - b.z);
      formen.add(modellStufe(q));
      if (Math.abs(((rot - zum + Math.PI * 3) % (Math.PI * 2)) - Math.PI) > 0.25) falschRum++;
      if (kahl(a, b.x + Math.sin(rot), b.z + Math.cos(rot)) < 0.8) ohnePfad++;
      if (!grasfrei(a, b.x, b.z) || !baumfrei(a, b.x, b.z)) gras++;
    }
  }
  // zu Fuß vom Rand des Piratenlands bis neben das Piratenkontor (nur über freie Felder ohne Hausrat)
  const haupt = g.byId.get(n.haupt)!;
  const erreichbar = (sperre: ReadonlyMap<number, number> | null) => {
    const gut = new Set<number>(), offen: number[] = [];
    const frei = (x: number, y: number) => g.inMap(x, y) && !g.isWater(g.idx(x, y)) && g.tiles[g.idx(x, y)] !== T.Berg && !g.occ[g.idx(x, y)] && (sperre?.get(g.idx(x, y)) ?? 0) < 12;
    const dazu = (x: number, y: number) => { if (frei(x, y) && !gut.has(g.idx(x, y))) { gut.add(g.idx(x, y)); offen.push(g.idx(x, y)); } };
    for (let q = -1; q <= 3; q++) { dazu(haupt.x + q, haupt.y - 1); dazu(haupt.x + q, haupt.y + 3); dazu(haupt.x - 1, haupt.y + q); dazu(haupt.x + 3, haupt.y + q); }
    while (offen.length) {
      const k = offen.pop()!, x = k % g.size, y = (k - x) / g.size;
      if (!land(x + 0.5, y + 0.5)) return true;
      for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) dazu(x + i, y + j);
    }
    return false;
  };
  if (!erreichbar(hausratSperre(g))) { zu++; bad.push(`${seed} Lager zugestellt${erreichbar(null) ? '' : ' (schon vom Gelände her)'}`); }
}
if (bad.length) console.log([...new Set(bad)].slice(0, 25).join('\n'));
const anteil = (w: string) => (da['nest-' + w] ?? 0) / nester;
check('jedes Nest hat einen Plan, gleiche Welt = gleicher Plan', nester >= WELTEN * 0.9 && anders === 0, `${nester} Nester`);
check('Feuerstelle und Steg in jedem Nest, Palisade mit Tor in fast jedem', anteil('feuer') === 1 && anteil('steg') >= 0.95 && anteil('tor') >= 0.9, JSON.stringify(da));
check('Wrack, Kanonen und Beute in den meisten Nestern', anteil('wrack') >= 0.65 && anteil('schanze') >= 0.5 && anteil('vorrat') >= 0.95);
check('alle drei Hütten-Formen kommen vor', formen.size === 3);
check('nichts steht ineinander oder in einem Haus', ineinander === 0 && imHaus === 0, `${ineinander} / ${imHaus}`);
check('Hausrat steht trocken und nicht im Wald', trocken === 0 && imWald === 0, `${trocken} / ${imWald}`);
check('alles bleibt im Piratenland (daneben darf man siedeln)', fremd === 0, `${fremd} Stellen`);
check('der Ankerplatz bleibt frei', anker === 0);
check('Hütten schauen zum Feuer, Pfad vor jeder Tür, kein Gras darunter', falschRum === 0 && ohnePfad === 0 && gras === 0, `${falschRum} / ${ohnePfad} / ${gras}`);
check('zu Fuß bis ans Piratenkontor', zu === 0, `${zu} zugestellt`);
check('Plan schnell gerechnet', zeit < 400, `höchstens ${zeit.toFixed(0)} ms`);
{
  const g = Game.create(3, 2), h = (x: number, z: number) => bodenAn(g, x, z), vorher = nestAnlage(g, h);
  const mit = hausratSperre(g)?.size ?? 0;
  nest(g)!.weg = true;
  check('zerstörtes Nest: Lager und Sperrfelder verschwinden', !!vorher && nestAnlage(g, h) === null && (hausratSperre(g)?.size ?? 0) < mit);
}
console.log(fails ? `${fails} Prüfungen fehlgeschlagen` : 'Alle Prüfungen bestanden');
process.exit(fails ? 1 : 0);
