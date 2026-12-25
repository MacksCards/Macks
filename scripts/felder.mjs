// Test im Browser: Felder der Farmen (L4) – Bauvorschau mit Preis, Bauen, Feld-Werkzeug (antippen, ergänzen, wischen baut
// nichts), Weg über ein Feld, Holzfäller-Schalter. Aufruf: PORT=4191 node scripts/felder.mjs <Bilder-Ordner> [Breite] [Höhe]
// Die Welt ist jedes Mal eine andere, ihre Nummer steht in der Ausgabe; SEED=<Nummer> spielt genau diese Welt noch einmal.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2] || '.';
const W = +(process.argv[3] || 852), H = +(process.argv[4] || 393);
const port = +(process.env.PORT || 4191);
const html = readFileSync('dist/index.html');
const server = createServer((req, res) => {
  if (req.url.includes('manifest.json')) { res.writeHead(200, { 'content-type': 'application/json' }); res.end('{}'); return; }
  res.writeHead(200, { 'content-type': 'text/html' }); res.end(html);
}).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.setDefaultTimeout(120000);
const errs = [], fails = [];
const check = (ok, what) => { console.log((ok ? 'OK    ' : 'FEHLER ') + what); if (!ok) fails.push(what); };
page.on('pageerror', (e) => errs.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
await page.goto(`http://localhost:${port}/`);
await page.waitForFunction(() => window.__view, null, { timeout: 60000 });
await page.click('#hClose').catch(() => {});
if (process.env.SEED) await page.evaluate((s) => { const ui = window.__ui; ui.onNewGame(window.__game().constructor.create(s, 2)); ui.closeModal(); }, +process.env.SEED);
console.log('Welt', await page.evaluate(() => window.__game().seed));
await page.waitForTimeout(500);
const spot = await page.evaluate(() => {
  const g = window.__game();
  g.players[0].money = 5000;
  const ship = g.myShips()[0];
  g.seen.fill(1);
  let best = null;
  for (const isl of g.islands) if (isl.land > 1200) for (let y = isl.y0; y <= isl.y1; y += 2) for (let x = isl.x0; x <= isl.x1; x += 2) {
    if (!g.canPlace('kontor', x, y, 0, true).ok) continue;
    let n = 0;
    for (let j = -8; j <= 8; j++) for (let i = -8; i <= 8; i++) if (g.tile(x + i, y + j) === 2) n++;
    if (!best || n > best[2]) best = [x, y, n];
  }
  const ring = g.ring({ type: 'kontor', x: best[0], y: best[1] }).find(([x, y]) => g.tiles[g.idx(x, y)] === 0);
  ship.x = ring[0] + 0.5; ship.y = ring[1] + 0.5;
  const r = g.place('kontor', best[0], best[1]);
  const k = g.kontor(), l = g.lagerOf(0, k.island); l.holz = l.werkzeug = 30;
  for (const t of ['getreidefarm', 'holzfaeller', 'schaffarm']) g.unlocked.add(t);
  window.__view.onSeen();
  const [kx, ky] = g.center(k);
  let f = null, bd = 1e9;
  for (let y = Math.floor(ky - 8); y < ky + 8; y++) for (let x = Math.floor(kx - 8); x < kx + 8; x++) {
    if (!g.canPlace('getreidefarm', x, y).ok || g.siteEfficiency('getreidefarm', x, y) < 1) continue;
    const d = Math.hypot(x + 1.5 - kx, y + 1.5 - ky); if (d < bd) { bd = d; f = [x, y]; }
  }
  const rig = window.__view.rig; rig.tx = f[0] + 1.5; rig.tz = f[1] + 1.5; rig.dist = 20; window.__view.updateCamera();
  g.speed = 0;
  // Schatzfund (1 % je Gebäude, 1000 Taler) herausrechnen: Zufall darf die Preisprüfung nicht stören
  window.__schatz = 0; const ms = g.ev.message; g.ev.message = function (t, ...r) { if (/^💰 Schatz/u.test(t)) window.__schatz += 1000; return ms.call(this, t, ...r); };
  return { ok: r.ok, f };
});
console.log(JSON.stringify(spot));
const scr = (x, y) => page.evaluate(([x, y]) => {
  const v = window.__view, c = v.camera; c.updateMatrixWorld();
  const p = new c.position.constructor(x + 0.5, v.groundY(x, y, 1), y + 0.5).project(c);
  const r = v.renderer.domElement.getBoundingClientRect();
  return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height];
}, [x, y]);
const tap = async (x, y) => {
  await page.evaluate(([px, py]) => {
    const c = document.querySelector('#c');
    for (const type of ['pointerdown', 'pointerup']) c.dispatchEvent(new PointerEvent(type, { pointerId: 9, clientX: px, clientY: py, bubbles: true, pointerType: 'touch', isPrimary: true, button: 0 }));
  }, await scr(x, y));
  await page.waitForTimeout(250);
  for (let w = 0; w < 30 && await page.evaluate(() => !!window.__ui.build.pending); w++) await page.waitForTimeout(100);
};
const shot = async (n) => { await page.waitForTimeout(700); await page.screenshot({ path: `${out}/${n}-${W}.png` }); };
const hint = () => page.evaluate(() => document.querySelector('#hintText').innerText.replace(/\n/g, ' | '));
const state = () => page.evaluate(([x, y]) => { const g = window.__game(), b = g.buildingAt(x, y); return { n: b?.felder?.length ?? -1, geld: Math.round(g.money - window.__schatz), id: b?.id, felder: (b?.felder ?? []).map((k) => [k % g.size, Math.floor(k / g.size)]) }; }, spot.f);
const [fx, fy] = spot.f;
await page.evaluate(() => window.__ui.setMode({ kind: 'build', type: 'getreidefarm', gx: 0, gy: 0, has: false }));
await tap(fx + 1, fy + 1);
let h = await hint(); console.log(h);
check(/\+ 10 Felder · 50 Taler/.test(h) && /100 %/.test(h), 'Bauvorschau nennt Felder, Preis und Ergiebigkeit');
await shot('1-vorschau');
// zu wenig Geld: Der Boden bleibt gut, nur das Geld fehlt – die Vorschau darf nicht zum Weitersuchen schicken
const mitGeld = async (n) => { await page.evaluate((n) => { window.__game().players[0].money = n; window.__ui.build.refresh(); }, n); return hint(); };
h = await mitGeld(90); console.log(h);
check(/Ackerland: 100 %/.test(h) && /Zu wenig Taler/.test(h) && !/besseren Platz/.test(h) && /\+ 10 Felder · 50 Taler/.test(h), '90 Taler: Ackerland bleibt 100 %, es fehlt nur Geld');
h = await mitGeld(102); console.log(h);
check(/Ackerland: 100 %/.test(h) && /für kein Feld/.test(h) && !/besseren Platz/.test(h), '102 Taler: Geld reicht für kein Feld');
h = await mitGeld(122); console.log(h);
check(/Ackerland: 100 %/.test(h) && /nur für 4 von 10 Feldern \(grau = fehlt\): erst einmal 40 % Ertrag/.test(h) && /\+ 4 Felder · 20 Taler/.test(h), '122 Taler: vier Felder, der Rest grau');
await shot('1b-wenig-geld');
await mitGeld(5000);
// gesperrter Platz auf gutem Boden: Der Balken zeigt den Boden, als Grund steht nur der echte (belegt, Wasser, fremdes Gebiet …)
const gesperrt = await page.evaluate(() => {
  const g = window.__game(), o = {};
  for (let y = 2; y < g.size - 5; y++) for (let x = 2; x < g.size - 5; x++) {
    const r = g.canPlace('getreidefarm', x, y).reason;
    if (r && !o[r] && g.siteEfficiency('getreidefarm', x, y) > 0.99) o[r] = [x, y];
  }
  return o;
});
check(['Platz ist belegt', 'Nicht auf dem Wasser', 'Außerhalb deines Gebiets – baue einen Marktplatz'].every((r) => gesperrt[r]), `gesperrte Plätze auf gutem Boden: ${Object.keys(gesperrt).join(', ')}`);
const blick = (x, y) => page.evaluate(([x, y]) => { const r = window.__view.rig; r.tx = x + 1.5; r.tz = y + 1.5; r.dist = 20; window.__view.updateCamera(); }, [x, y]);
for (const [grund, [x, y]] of Object.entries(gesperrt)) {
  await blick(x, y);
  await tap(x + 1, y + 1);
  h = await hint();
  check(/Ackerland: 100 %/.test(h) && h.endsWith(`⚠️ ${grund}`) && !/besseren Platz/.test(h), `„${grund}“ auf gutem Boden: ${h}`);
  if (/Gebiet/.test(grund)) await shot('1c-ausserhalb');
}
await blick(fx, fy);
await tap(fx + 1, fy + 1);
const g0 = (await state()).geld;
await page.click('#hintOk');
let s = await state();
check(s.n === 10 && Math.abs(g0 - s.geld - 150) <= 3, `gebaut: ${s.n} Felder, ${g0 - s.geld} Taler`);
await page.click('#hintX');
await page.evaluate(() => { window.__view.rig.dist = 16; const g = window.__game(); for (let i = 0; i < 160; i++) g.tick(0.25); });
await tap(fx + 1, fy + 1);
await shot('2-betrieb');
await page.click('#infoDel');
check(/10 Ackerfelder verschwinden mit – dafür gibt es keine Taler zurück/.test(await page.evaluate(() => document.body.innerText)), 'Rückfrage beim Abriss nennt die Felder');
await page.getByRole('button', { name: 'Abbrechen' }).last().click();
check(await page.locator('#infoFeld').isVisible(), 'Knopf „Felder“ am Betrieb');
await page.click('#infoFeld');
await page.waitForTimeout(300);
await page.evaluate(([x, y]) => { const r = window.__view.rig; r.tx = x + 1.5; r.tz = y + 1.5; r.dist = 17; window.__view.updateCamera(); }, spot.f);
await shot('3-werkzeug-voll');
// zwei Felder antippen: weg
await tap(...s.felder[0]); await tap(...s.felder[4]); await tap(...s.felder[7]);
let t = await state();
check(t.n === 7, `drei Felder angetippt: ${t.n} von 10`);
console.log(await hint());
await shot('4-werkzeug-fehlt');
// wischen ändert nichts
const [sx, sy] = await scr(...s.felder[1]);
await page.mouse.move(sx, sy); await page.mouse.down(); await page.mouse.move(sx + 60, sy + 20, { steps: 4 }); await page.mouse.up();
await page.waitForTimeout(600);
check((await state()).n === 7, 'Wischen auf einem Feld ändert nichts');
await page.evaluate(() => { const g = window.__game(); g.recentFeld.clear(); });
const alt = await page.locator('#hintAlt').innerText();
check(/\+3 · 15 Taler/.test(alt), `Zusatzknopf: ${alt}`);
await page.click('#hintAlt');
const u = await state();
check(u.n === 10 && Math.abs(t.geld - u.geld - 15) <= 3, `Fehlende ergänzt: ${u.n} Felder, ${t.geld - u.geld} Taler`);
await page.click('#hintX');
check(await page.locator('#infoFeld').isVisible(), '✕ führt zurück zum Betrieb');
// Weg über ein Feld: Hinweis
const weg = await page.evaluate(([x, y]) => {
  const g = window.__game(), b = g.buildingAt(x, y), N = g.size, S = new Set(b.felder);
  for (const k of b.felder) { const a = k % N, c = Math.floor(k / N); if (S.has(k + 1)) return [[a, c], [a + 1, c]]; if (S.has(k + N)) return [[a, c], [a, c + 1]]; }
}, spot.f);
await page.evaluate(() => window.__ui.setMode({ kind: 'road', type: 'weg' }));
await page.evaluate(([x, y]) => { const r = window.__view.rig; r.tx = x + 1.5; r.tz = y + 1.5; r.dist = 17; window.__view.updateCamera(); }, spot.f);
await tap(...weg[0]); await tap(...weg[1]);
h = await hint(); console.log(h);
check(/2 Ackerfelder gehen verloren/.test(h), 'Weg über Felder: Hinweis');
await shot('5-weg');
await page.evaluate(() => window.__ui.setMode({ kind: 'none' }));
// Holzfäller
await page.evaluate(() => {
  const g = window.__game(), k = g.kontor(), [kx, ky] = g.center(k);
  let p = null, bd = 1e9;
  for (let y = Math.floor(ky - 8); y < ky + 8; y++) for (let x = Math.floor(kx - 8); x < kx + 8; x++) if (g.canPlace('holzfaeller', x, y).ok) { const d = Math.hypot(x - kx, y - ky); if (d < bd && g.felderUnter(x, y, 2) === 0) { bd = d; p = [x, y]; } }
  g.place('holzfaeller', p[0], p[1]); window.__ui.select(g.buildingAt(p[0], p[1]));
});
await shot('6-holzfaeller');
await page.click('#infoPflanz');
await page.waitForTimeout(300);
const pf = await page.evaluate(() => [window.__game().buildings.filter((b) => b.type === 'holzfaeller').map((b) => [b.owner, b.pflanzt ?? null]), window.__ui.selected?.type, document.querySelector('#infoPflanz')?.innerText]);
check(pf[0].some(([o, v]) => o === 0 && v === false) && /aus/.test(pf[2]), `Holzfäller: Pflanzen ausgeschaltet ${JSON.stringify(pf)}`);
// reife Felder und Weide
await page.evaluate(([x, y]) => {
  const g = window.__game(), l = g.lagerOf(0, g.kontor().island); l.holz = l.werkzeug = 30; g.players[0].money = 5000; window.__ui.select(null);
  const [kx, ky] = g.center(g.kontor()); let p = null, bd = 1e9;
  for (let j = Math.floor(ky - 8); j < ky + 8; j++) for (let i = Math.floor(kx - 8); i < kx + 8; i++) if (g.canPlace('schaffarm', i, j).ok && !g.felderUnter(i, j, 3)) { const d = Math.hypot(i - x, j - y); if (d < bd) { bd = d; p = [i, j]; } }
  if (p) g.place('schaffarm', p[0], p[1]);
  for (let i = 0; i < 400; i++) g.tick(0.25);
  const r = window.__view.rig; r.tx = x + 1.5; r.tz = y + 1.5; r.dist = 22; window.__view.updateCamera();
}, spot.f);
await shot('7-reif');
// Farm, deren Felder der Schaffarm das Gras wegnehmen: der Hinweis nennt sie mit Vorher und Nachher. Auf einer großen Wiese ist
// mehr Gras da, als die Schafe brauchen: Dann gibt es zu Recht keinen Hinweis (in etwa jeder fünften Welt). Der Test stellt in dem
// Fall weitere Schaffarmen daneben, bis das Gras knapp ist, und rechnet selbst aus, was der Hinweis sagen muss.
const eng = await page.evaluate(() => {
  const g = window.__game(), hof = () => g.buildings.filter((b) => b.type === 'schaffarm' && b.owner === 0), s = hof()[0]; if (!s) return null;
  g.speed = 0;
  const BRAUCHT = 22.5; // Weidefelder für volle Arbeit: 1,25 Gras je Wolle, alle 5 s eine, nach 90 s nachgewachsen
  const wahl = () => {
    let best = null;
    const l = hof().map((b) => ({ ks: g.felderVon(b).filter((k) => g.nutzbar(b, k)) })); for (const o of l) o.alle = o.ks.reduce((a, k) => a + 1 / g.weideTeiler(k), 0);
    for (let y = s.y - 8; y <= s.y + 8; y++) for (let x = s.x - 8; x <= s.x + 8; x++) {
      if (!g.canPlace('getreidefarm', x, y).ok) continue;
      const neu = new Set(g.feldPlan('getreidefarm', x, y).filter((k) => g.weideGenutzt(k)));
      for (const o of l) {
        const weg = o.ks.reduce((a, k) => a + (neu.has(k) ? 1 / g.weideTeiler(k) : 0), 0), vor = Math.min(1, o.alle / BRAUCHT), nach = Math.min(1, (o.alle - weg) / BRAUCHT);
        if (!best || vor - nach > best.vor - best.nach) best = { x, y, n: neu.size, vor, nach };
      }
    }
    return best;
  };
  const gut = (p) => p && p.vor - p.nach >= 0.05; // deutlich über der Schwelle von 3 Prozentpunkten
  let p = wahl();
  for (let i = 0; i < 4 && !gut(p); i++) {
    const l = g.lagerOf(0, s.island); l.holz = l.werkzeug = 30; g.players[0].money = 5000;
    let o = null, bd = 1e9;
    for (let y = s.y - 8; y <= s.y + 8; y++) for (let x = s.x - 8; x <= s.x + 8; x++) { const d = Math.hypot(x - s.x, y - s.y); if (d < bd && g.canPlace('schaffarm', x, y).ok) { bd = d; o = [x, y]; } }
    if (!o || !g.place('schaffarm', o[0], o[1]).ok) break;
    p = wahl();
  }
  if (!gut(p)) return null;
  g.players[0].money = 5000; const l = g.lagerOf(0, s.island); l.holz = l.werkzeug = 30;
  const r = window.__view.rig; r.tx = p.x + 1.5; r.tz = p.y + 1.5; r.dist = 20; window.__view.updateCamera(); window.__ui.setMode({ kind: 'build', type: 'getreidefarm', gx: 0, gy: 0, has: false });
  return { ...p, hoefe: hof().length };
});
if (eng) {
  await tap(eng.x + 1, eng.y + 1);
  h = await hint(); console.log(h);
  const soll = `${Math.round(eng.nach * 100)} % statt ${Math.round(eng.vor * 100)} %`;
  check(new RegExp(`Die Felder nehmen Weide weg: Schaf\\S* nur noch ${soll}`).test(h), `Hinweis: ${eng.n} Felder auf der Weide, Schaffarm nur noch ${soll} (${eng.hoefe} Schaffarmen)`);
await shot('8-weide');
} else check(false, 'Platz für eine Farm neben der Schaffarm');
check(!errs.length, `keine Fehler im Browser ${errs.slice(0, 3).join(' / ')}`);
await browser.close(); server.close();
console.log(fails.length ? `${fails.length} Prüfungen fehlgeschlagen` : 'Alle Prüfungen in Ordnung');
process.exit(fails.length ? 1 : 0);
