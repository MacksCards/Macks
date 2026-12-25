// Bauplatz-Test ohne Browser (G5c): offene Höfe und Plätze schweben nicht und stecken nicht im Hang.
// 1) Unter jedem erlaubten Bauplatz (2 × 2 und 3 × 3) ist der Boden nach dem Einebnen eben – am Strand wie am Bergfuß.
// 2) Fällt der Bauplatz weg, ist der alte Boden wieder genau da; Nachbarn behalten ihren ebenen Platz.
// 3) Steinbruch und Minen zeigen mit der Felsseite zum Berg (bergSeite), der Eingang ins Freie.
// 4) Eine große Stadt lädt schnell genug.
// Ausführen im Projektordner:
//   npx esbuild scripts/bauplatz-test.ts --bundle --platform=node --outfile=/tmp/bauplatz-test.cjs && node /tmp/bauplatz-test.cjs
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { Game, HUMAN, bergSeite } from '../src/game';
import { BUILDINGS, BuildingId, GOOD, GoodId } from '../src/data';
import { T } from '../src/world';
import { Platz, Terrain } from '../src/render/terrain';

let fails = 0;
const check = (name: string, cond: boolean, info = '') => {
  if (!cond) fails++;
  console.log(`${cond ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`);
};
function open(g: Game) {
  g.seen.fill(1); g.own.fill(HUMAN);
  g.players[HUMAN].money = 1e9;
  for (const id of Object.keys(BUILDINGS) as BuildingId[]) g.unlocked.add(id);
  for (const [i, il] of g.islands.entries()) {
    Object.assign(il, { erz: 1e5, erzDeep: 1e5, gold: 1e5 });
    const l = (g.lager[`${HUMAN}:${i}`] ??= {} as Record<GoodId, number>);
    for (const k of Object.keys(GOOD) as GoodId[]) l[k] = 1e6;
  }
}
/** [größte Lücke unter dem Gebäude, größte Höhe des Bodens über der Gebäude-Unterkante] */
function luecke(t: Terrain, x: number, y: number, s: number): [number, number] {
  const gy = t.groundY(x, y, s);
  let lo = 9, hi = -9;
  for (let j = 0; j <= s * 4; j++) for (let i = 0; i <= s * 4; i++) { const h = t.heightAt(x + i / 4, y + j / 4); lo = Math.min(lo, h); hi = Math.max(hi, h); }
  return [gy - lo, hi - gy];
}

for (const welt of [3, 5, 8]) {
  const g = Game.create(welt, 0);
  open(g);
  const t = new Terrain(g), N = g.size;
  // Höhen an allen Gitterpunkten merken
  const hoehen = () => { const a = new Float32Array((N * 2 + 1) ** 2); for (let j = 0; j <= N * 2; j++) for (let i = 0; i <= N * 2; i++) a[j * (N * 2 + 1) + i] = t.heightAt(i / 2, j / 2); return a; };
  const vorher = hoehen();
  const stadt: Platz[] = [];
  for (const [art, s] of [['weberei', 2], ['markt', 3]] as [BuildingId, number][]) {
    let n = 0, schwebt = 0, steckt = 0, schwebtNoch = 0, stecktNoch = 0, max = 0;
    for (let y = 2; y < N - 5; y++) for (let x = 2; x < N - 5; x++) {
      if (!g.canPlace(art, x, y, HUMAN).ok) continue;
      n++;
      const [a, b] = luecke(t, x, y, s);
      if (a <= 0.05 && b <= 0.05) continue;
      if (a > 0.12) schwebt++;
      if (b > 0.4) steckt++;
      t.setKerben([{ x, y, s }]);
      const [c, d] = luecke(t, x, y, s);
      if (c > 0.05) schwebtNoch++;
      if (d > 0.05) stecktNoch++;
      max = Math.max(max, c, d);
      if (!stadt.some((q) => x < q.x + q.s && x + s > q.x && y < q.y + q.s && y + s > q.y)) stadt.push({ x, y, s });
    }
    t.setKerben([]);
    check(`Welt ${welt}, ${s} × ${s}: kein erlaubter Platz schwebt oder steckt im Hang`, n > 1000 && !schwebtNoch && !stecktNoch,
      `${n} Plätze; ohne Einebnen ${schwebt} schwebend, ${steckt} verschüttet; jetzt ${schwebtNoch} und ${stecktNoch}, größte Abweichung ${max.toFixed(3)}`);
  }
  const gleich = (a: Float32Array, b: Float32Array) => a.every((v, i) => v === b[i]);
  check(`Welt ${welt}: ohne Gebäude ist der alte Boden wieder da`, gleich(vorher, hoehen()));
  // viele Bauplätze dicht nebeneinander: jeder bleibt eben, auch wenn die Nachbarn dazukommen oder wegfallen
  const viele = stadt.slice(0, 600), t0 = performance.now();
  t.setKerben(viele);
  const ms = performance.now() - t0;
  const schief = (l: Platz[]) => l.filter((q) => Math.max(...luecke(t, q.x, q.y, q.s)) > 0.05).length;
  check(`Welt ${welt}: ${viele.length} Plätze an Strand und Berg zugleich eben`, viele.length > 200 && schief(viele) === 0, `${ms.toFixed(0)} ms`);
  check(`Welt ${welt}: Einebnen einer großen Stadt dauert höchstens 1,5 s`, ms < 1500, `${ms.toFixed(0)} ms`);
  const rest = viele.filter((_, i) => i % 2);
  t.setKerben(rest);
  check(`Welt ${welt}: nach dem Abriss jedes zweiten bleiben die übrigen eben`, schief(rest) === 0);
  t.setKerben([]);
  check(`Welt ${welt}: nach dem Abriss aller ist der alte Boden wieder da`, gleich(vorher, hoehen()));

  // Bergwerke: Felsseite zum Berg, Eingang möglichst frei
  let n = 0, ohne = 0, nord = 0, zu = 0, vermeidbar = 0;
  for (let y = 2; y < N - 5; y++) for (let x = 2; x < N - 5; x++) {
    if (!g.canPlace('steinbruch', x, y, HUMAN).ok) continue;
    const B = (a: number, b: number) => (g.tile(a, b) === T.Berg ? 1 : 0);
    const f = [B(x, y - 1) + B(x + 1, y - 1), B(x - 1, y) + B(x - 1, y + 1), B(x, y + 2) + B(x + 1, y + 2), B(x + 2, y) + B(x + 2, y + 1)];
    if (!f.some((v) => v)) continue; // Berg nur schräg an der Ecke
    n++;
    const r = bergSeite(g, x, y, 2);
    if (!f[0]) nord++;
    if (!f[r]) ohne++;
    if (f[(r + 2) % 4]) { zu++; if ([0, 1, 2, 3].some((q) => f[q] === 2 && !f[(q + 2) % 4])) vermeidbar++; }
  }
  check(`Welt ${welt}: Felsseite von Steinbruch und Minen liegt am Berg`, n > 100 && ohne === 0, `${n} Plätze; mit fester Nordrichtung ${nord} falsch, jetzt ${ohne}`);
  check(`Welt ${welt}: Eingang schaut nur gegen den Berg, wo es nicht anders geht`, vermeidbar === 0, `${zu} Plätze zwischen zwei Felsseiten, vermeidbar ${vermeidbar}`);
  t.dispose();
}
console.log(fails ? `\n${fails} Prüfung(en) fehlgeschlagen` : '\nAlle Prüfungen bestanden');
process.exit(fails ? 1 : 0);
