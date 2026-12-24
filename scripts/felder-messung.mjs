// Leistung der Felder (L4): dieselbe Insel mit mindestens 420 Feldern (7 Sorten zu je 60, dicht beieinander) in zwei
// Fassungen des Spiels messen: Zeichenaufrufe, Dreiecke, Bildzeit je Zoom – jeweils mit und ohne Feldpflanzen.
// Aufruf: PORT=4195 node scripts/felder-messung.mjs <html> [<html> …]     (Software-Grafik: Zeiten nur im Verhältnis lesen)
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const files = process.argv.slice(2).filter((a) => !a.startsWith('--'));
if (!files.length) files.push('dist/index.html');
const bild = process.argv.find((a) => a.startsWith('--bild='))?.slice(7);
const port = +(process.env.PORT || 4195);
let html = '';
const server = createServer((req, res) => {
  const f = 'public' + decodeURIComponent(req.url.split('?')[0]);
  if (req.url.startsWith('/models/') && existsSync(f)) { res.writeHead(200, { 'content-type': f.endsWith('.json') ? 'application/json' : 'model/gltf-binary' }); res.end(readFileSync(f)); return; }
  res.writeHead(200, { 'content-type': 'text/html' }); res.end(html);
}).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
for (const [n, f] of files.entries()) {
  html = readFileSync(f);
  const page = await browser.newPage({ viewport: { width: 852, height: 393 }, deviceScaleFactor: 1 });
  page.setDefaultTimeout(240000);
  page.on('pageerror', (e) => console.log('FEHLER', e.message));
  await page.addInitScript(() => { let a = 11; Math.random = () => { a = (a * 16807) % 2147483647; return a / 2147483647; }; Date.now = () => 1.7e12 + 11; });
  await page.goto(`http://localhost:${port}/`);
  await page.waitForFunction(() => window.__view && window.__game, null, { timeout: 60000 });
  const wo = await page.evaluate(() => {
    const g = window.__game();
    window.requestAnimationFrame = () => 0;
    g.seen.fill(1); g.players[0].money = 1e7;
    g.fertility = () => 1; g.isUnlocked = () => true; g.isReady = () => true;
    const isl = [...g.islands].sort((a, b) => b.land - a.land).find((i) => !g.buildings.some((b) => b.island === i.id));
    let best = null;
    for (let y = isl.y0; y <= isl.y1; y += 2) for (let x = isl.x0; x <= isl.x1; x += 2) {
      if (!g.canPlace('kontor', x, y, 0, true).ok) continue;
      let m = 0; for (let j = -14; j <= 14; j++) for (let i = -14; i <= 14; i++) if (g.tile(x + i, y + j) === 2) m++;
      if (!best || m > best[2]) best = [x, y, m];
    }
    const s = g.myShips()[0], r = g.ring({ type: 'kontor', x: best[0], y: best[1] }).find(([x, y]) => g.tiles[g.idx(x, y)] === 0);
    s.x = r[0] + 0.5; s.y = r[1] + 0.5;
    g.place('kontor', best[0], best[1]);
    for (let k = 0; k < g.tiles.length; k++) if (g.islandOf[k] === isl.id && g.own[k] < 0) g.own[k] = 0;
    const l = g.lagerOf(0, isl.id);
    // Mitte: Stelle mit dem meisten Gras
    let mi = null;
    for (let y = isl.y0 + 8; y <= isl.y1 - 8; y += 3) for (let x = isl.x0 + 8; x <= isl.x1 - 8; x += 3) {
      let m = 0; for (let j = -13; j <= 13; j++) for (let i = -13; i <= 13; i++) if (g.tile(x + i, y + j) === 2) m++;
      if (!mi || m > mi[2]) mi = [x, y, m];
    }
    const farmen = [];
    for (const t of ['getreidefarm', 'baumwollplantage', 'zuckerrohrplantage', 'tabakplantage', 'gewuerzplantage', 'kakaoplantage', 'weingut']) {
      for (const w of Object.keys(l)) l[w] = 90;
      let f = null, bd = 1e9;
      const a = farmen.length * 0.9, zx = mi[0] + Math.cos(a) * 8, zy = mi[1] + Math.sin(a) * 8;
      for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) { const d = Math.hypot(x - zx, y - zy); if (d < bd && g.canPlace(t, x, y, 0).ok) { bd = d; f = [x, y]; } }
      if (f && g.place(t, f[0], f[1], 0).ok) farmen.push(g.buildings[g.buildings.length - 1]);
    }
    const frei = [];
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) { const k = g.idx(x, y); if (g.tiles[k] === 2 && !g.occ[k] && !g.roads[k] && !g.feldVon[k]) frei.push(k); }
    for (const b of farmen) {
      const [x, y] = g.center(b);
      frei.sort((p, q) => Math.hypot(p % g.size - x, (p / g.size | 0) - y) - Math.hypot(q % g.size - x, (q / g.size | 0) - y));
      for (const k of frei.splice(0, 60 - b.felder.length)) g.feldAn(b, k, 1);
      for (const k of b.felder) g.feld[k] = 1;
    }
    g.recompute();
    window.__view.onSeen(); window.__view.onFieldsChanged();
    return { mitte: [mi[0], mi[1]], felder: farmen.reduce((s, b) => s + b.felder.length, 0) };
  });
  await page.waitForFunction(() => !window.__view.preparing, null, { timeout: 120000 });
  await page.waitForTimeout(3000);
  console.log(`\n${f}: ${wo.felder} Felder`);
  for (const dist of [10, 16, 24, 34, 50]) {
    const m = await page.evaluate(([x, z, d]) => {
      const v = window.__view, r = v.rig, gl = v.renderer.getContext(), px = new Uint8Array(4), G = window.__game();
      r.tx = x; r.tz = z; r.dist = d; r.yaw = Math.PI / 4; v.updateCamera();
      let t = window.__uhr ?? 1000;
      const lauf = (n) => {
        const z = [], js = [];
        for (let i = 0; i < n; i++) { t += 0.04; const t0 = performance.now(); v.frame(t, 0.02); js.push(performance.now() - t0); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); z.push(performance.now() - t0); }
        const q = (a) => a.sort((p, o) => p - o)[a.length >> 1];
        return { ms: +q(z).toFixed(1), js: +q(js).toFixed(2), aufrufe: v.renderer.info.render.calls, dreiecke: v.renderer.info.render.triangles };
      };
      lauf(2);
      const mit = lauf(5);
      // zum Vergleich ohne die Feld-Ebene
      const e = v.layers.find((l) => l.constructor && 'weiden' in l) ?? v.layers.find((l) => l.felder);
      let ohne = null;
      if (e) { e.group.visible = false; lauf(1); ohne = lauf(5); e.group.visible = true; }
      window.__uhr = t; void G;
      return { mit, ohne, stats: e?.stats?.() };
    }, [...wo.mitte, dist]);
    console.log(`Zoom ${String(dist).padStart(2)}  mit ${JSON.stringify(m.mit)}  ohne Pflanzen ${JSON.stringify(m.ohne)}  ${JSON.stringify(m.stats ?? '')}`);
    if (bild) await page.screenshot({ path: `${bild}-${n}-${dist}.png` });
  }
  await page.close();
}
await browser.close(); server.close();
