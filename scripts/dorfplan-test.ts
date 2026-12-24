// Prüft den Lageplan der Ureinwohner-Dörfer (src/render/dorfplan.ts) in vielen Zufallswelten, ohne Browser:
// Türen zum Platz, Pfade bis zu jeder Tür, Boote am Wasser, nichts steht ineinander, im Wasser oder im Wald,
// Plätze für die späteren Bewohner, gleiche Welt = gleicher Plan, zerstörtes Dorf = kein Plan mehr.
// Lauf:  npx esbuild scripts/dorfplan-test.ts --bundle --platform=node --outfile=/tmp/dp.cjs && node /tmp/dp.cjs
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { orderMove, spawnUnit } from '../src/combat';
import { Game, HUMAN } from '../src/game';
import { villages } from '../src/natives';
import { beruehrt, dorfAnlagen, dorfRichtung, dorfSperre, grasfrei, GRUNDRISS, kahl, modellStufe, type DorfTeil } from '../src/render/dorfplan';
import { bodenAn } from '../src/landhoehe';
import { Terrain } from '../src/render/terrain';
import { T, WORLD_SIZES } from '../src/world';

let fails = 0;
const check = (name: string, ok: boolean, info = '') => { console.log(`${ok ? '✓' : '✗'} ${name}${info ? ` – ${info}` : ''}`); if (!ok) fails++; };
const RAUM: Record<DorfTeil, number> = { feuer: 0.3, sitzplatz: 0.8, vorrat: 0.4, fischgestell: 0.45, netzgestell: 0.45, boot: 0.36 };

let doerfer = 0, ohneBoot = 0, boote = 0, ohneNetz = 0, ohneSpeicher = 0, imWasser = 0, imWald = 0, imHaus = 0, ineinander = 0, ohnePfad = 0, falschRum = 0, plaetze = 0, anders = 0, zeit = 0;
const formen = new Set<number>(), klima: string[] = [], bad: string[] = [];
for (let i = 0; i < 18; i++) {
  const seed = i < 6 ? i + 1 : 500 + i * 91, g = Game.create(seed, 2, { weltgroesse: WORLD_SIZES[i % 3] }), terr = new Terrain(g), h = (x: number, z: number) => terr.heightAt(x, z);
  const t0 = performance.now(), plan = dorfAnlagen(g, h);
  zeit = Math.max(zeit, performance.now() - t0);
  const g2 = Game.create(seed, 2, { weltgroesse: WORLD_SIZES[i % 3] });
  const ohne = (l: typeof plan) => JSON.stringify(l.map((a) => ({ ...a, dorf: 0 })));
  if (i < 4 && ohne(plan) !== ohne(dorfAnlagen(g2, h))) anders++;
  if (plan.length !== villages(g).length) anders++;
  plan.forEach((a, nr) => {
    doerfer++;
    klima.push(`${seed}/${nr} ${g.islands[a.dorf.island].klima}`);
    const n = (w: DorfTeil) => a.teile.filter((t) => t.was === w).length;
    boote += n('boot');
    if (!n('boot')) { ohneBoot++; bad.push(`${seed}/${nr} ohne Boot`); }
    if (!n('netzgestell')) ohneNetz++;
    if (!n('vorrat')) ohneSpeicher++;
    for (const t of a.teile) {
      const k = g.idx(Math.floor(t.x), Math.floor(t.z));
      if (h(t.x, t.z) < (t.was === 'boot' ? 0.1 : 0.12)) { imWasser++; bad.push(`${seed}/${nr} ${t.was} Höhe ${h(t.x, t.z).toFixed(2)}`); }
      if (g.tiles[k] === T.Wald && t.was !== 'boot') imWald++;
      for (const [x, z, r] of a.haeuser) if (Math.hypot(t.x - x, t.z - z) < r + RAUM[t.was] - 0.12) { imHaus++; bad.push(`${seed}/${nr} ${t.was} am Haus ${Math.hypot(t.x - x, t.z - z).toFixed(2)}`); }
      for (const u of a.teile) if (u !== t && !(['feuer', 'sitzplatz'].includes(u.was) && ['feuer', 'sitzplatz'].includes(t.was)) && beruehrt(t, u)) { ineinander++; bad.push(`${seed}/${nr} ${t.was} in ${u.was}`); }
    }
    for (const id of [a.dorf.chief, ...a.dorf.huts]) {
      const b = g.byId.get(id)!, m = b.type === 'haeuptling' ? 1 : 0.5, rot = dorfRichtung(g, b)!, x = b.x + m, z = b.y + m;
      if (b.type === 'huette') formen.add(modellStufe(b));
      const zum = Math.atan2(a.dorf.platz[0] - x, a.dorf.platz[1] - z), d = Math.abs(((rot - zum + Math.PI * 3) % (Math.PI * 2)) - Math.PI);
      if (d > 0.3) falschRum++;
      const l = m === 1 ? 1.35 : 0.98;
      if (kahl(a, x + Math.sin(rot) * l, z + Math.cos(rot) * l) < 0.8) ohnePfad++;
    }
    if (kahl(a, a.feuer[0] + 0.5, a.feuer[1]) < 0.95) ohnePfad++;
    if (a.plaetze.length >= 10) plaetze++;
  });
}
console.log(klima.join(', '));
if (bad.length) console.log(bad.slice(0, 20).join('\n'));
check('alle Dörfer haben einen Plan, gleiche Welt = gleicher Plan', doerfer > 20 && anders === 0, `${doerfer} Dörfer`);
check('Türen zeigen zum Dorfplatz', falschRum === 0);
check('ausgetretener Boden am Feuer und vor jeder Tür', ohnePfad === 0);
check('alle drei Hütten-Formen kommen vor', formen.size === 3);
check('Boote liegen am Strand', ohneBoot <= doerfer * 0.1, `${boote} Boote, ${ohneBoot} Dörfer ohne`);
check('Netze und Speicher stehen im Dorf', ohneNetz <= doerfer * 0.15 && ohneSpeicher === 0, `ohne Netz ${ohneNetz}, ohne Speicher ${ohneSpeicher}`);
check('Hausrat steht trocken und nicht im Wald', imWasser === 0 && imWald === 0, `${imWasser} / ${imWald}`);
check('nichts steht ineinander oder in einer Hütte', imHaus === 0 && ineinander === 0, `${imHaus} / ${ineinander}`);
check('Plätze für Bewohner vorgemerkt', plaetze === doerfer);
check('Plan schnell gerechnet', zeit < 250, `höchstens ${zeit.toFixed(0)} ms je Welt`);
{
  const g = Game.create(3, 2), terr = new Terrain(g), h = (x: number, z: number) => terr.heightAt(x, z), n = dorfAnlagen(g, h).length;
  villages(g)[0].weg = true;
  check('zerstörtes Dorf: Pfade und Hausrat verschwinden', dorfAnlagen(g, h).length === n - 1);
}
{
  // echte Umrisse: kein Boot, Netz oder Speicher steckt in einer Hütte oder unter ihrem Dach, kein Gras in den Podesten
  let n = 0, drin = 0, gras = 0, boote = 0, ohne = 0;
  const wo: string[] = [];
  for (let seed = 1; seed <= 80; seed++) {
    const g = Game.create(seed, 2);
    for (const a of dorfAnlagen(g, (x, z) => bodenAn(g, x, z))) {
      n++;
      const b = a.teile.filter((t) => t.was === 'boot').length;
      boote += b; if (!b) ohne++;
      for (const h of a.bauten) {
        for (const t of a.teile) if (beruehrt(t, { ...h, was: `${h.was}-dach` })) { drin++; wo.push(`${seed} ${t.was} in ${h.was}`); }
        const [x0, x1, z0, z1] = GRUNDRISS[h.was], c = Math.cos(h.rot), s = Math.sin(h.rot);
        for (let i = 0; i <= 12; i++) for (let j = 0; j <= 12; j++) { const p = x0 + ((x1 - x0) * i) / 12, q = z0 + ((z1 - z0) * j) / 12; if (!grasfrei(a, h.x + p * c + q * s, h.z - p * s + q * c)) gras++; }
      }
    }
  }
  check('80 Welten: Boote, Netze und Speicher stecken in keiner Hütte und unter keinem Dach', n > 120 && drin === 0, `${n} Dörfer, ${boote} Boote${wo.length ? `, ${wo.slice(0, 5).join(', ')}` : ''}`);
  check('… und trotzdem hat jedes Dorf Boote', ohne === 0 && boote >= n * 2.5);
  check('kein Gras wächst durch die Podeste der Hütten', gras === 0, `${gras} Stellen`);
}
{
  // Regel 19: Soldaten bleiben nicht im Feuer, im Speicher, in Booten oder in einem Podest stehen und laufen darum herum
  let drin = 0, durch = 0, n = 0, wegFehlt = 0, ungleich = 0, zu = 0;
  const tief: string[] = [];
  for (const seed of [1, 2, 3, 6, 7, 10]) {
    const g = Game.create(seed, 3, { weltgroesse: 448 }), terr = new Terrain(g), h = (x: number, z: number) => terr.heightAt(x, z);
    const g2 = Game.create(seed, 3, { weltgroesse: 448 });
    dorfAnlagen(g, h);
    const sperre = dorfSperre(g)!;
    if ([...sperre].join() !== [...dorfSperre(g2)!].join()) ungleich++; // mit und ohne Bild dieselben Felder
    g.seen.fill(1);
    for (const a of dorfAnlagen(g, h)) {
      const [px, pz] = a.feuer;
      // Start: freies Feld am Rand des Dorfs, das von überall zu erreichen ist
      const us = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => spawnUnit(g, i % 2 ? 'musketier' : 'infanterie', HUMAN, Math.floor(px) + (i % 4) - 2, Math.floor(pz) + (i > 3 ? 1 : -1)));
      const in1 = (u: { x: number; y: number }, t: (typeof a.teile)[0], tief = 0) => { const dx = u.x - t.x, dz = u.y - t.z, c = Math.cos(t.rot), s = Math.sin(t.rot), p = dx * c - dz * s, q = dx * s + dz * c, r = GRUNDRISS[t.was]; return p > r[0] + tief && p < r[1] - tief && q > r[2] + tief && q < r[3] - tief; };
      const in_ = (u: { x: number; y: number }) => a.teile.some((t) => in1(u, t));
      orderMove(g, us, px, pz);
      for (let i = 0; i < 80; i++) g.tick(0.25);
      n += us.length; drin += us.filter(in_).length;
      if (us.some((u) => Math.hypot(u.x - px, u.y - pz) > 7)) wegFehlt++;
      // einzelner Soldat, genau aufs Feuer geschickt (eine Ecke streifen ist erlaubt: die Umrisse sind eckig, die Sachen rund)
      orderMove(g, us.slice(0, 1), px, pz);
      for (let i = 0; i < 40; i++) { g.tick(0.25); const t = a.teile.find((t) => in1(us[0], t, 0.2)); if (t) { durch++; tief.push(t.was); } }
      n++; if (in_(us[0])) drin++;
      // an jede Hütte kommt man noch heran
      for (const id of a.dorf.huts) { const b = g.byId.get(id)!; orderMove(g, us.slice(1, 2), b.x + 1.5, b.y + 0.5); for (let i = 0; i < 40; i++) g.tick(0.25); if (Math.hypot(us[1].x - b.x - 0.5, us[1].y - b.y - 0.5) > 3.5) zu++; }
      for (const u of us) g.units.splice(g.units.indexOf(u), 1);
    }
  }
  check('Hausrat-Felder mit und ohne Bild gleich', ungleich === 0);
  check('kein Soldat steht im Feuer, Speicher, Netz oder Boot', drin === 0, `${drin} von ${n}`);
  check('… und keiner läuft auf dem Platz hindurch', durch === 0, `${durch} Rechenschritte ${tief.join(', ')}`);
  check('Dorfplatz und Hütten bleiben erreichbar', wegFehlt === 0 && zu === 0, `${wegFehlt} / ${zu}`);
}
console.log(fails ? `\n${fails} FEHLER` : '\nalles in Ordnung');
process.exit(fails ? 1 : 0);
