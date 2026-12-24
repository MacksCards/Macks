// Bilder der Felder (L4): legt eine Insel mit allen Feldsorten an und fotografiert sie nah, im Spielabstand und von Weitem,
// in jeder Reifestufe (jung, halb, reif, Stoppeln). Aufruf:
//   PORT=4193 node scripts/felder-bilder.mjs <Ordner> [Breite=1100] [Höhe=620] [--nur=nah,spiel,…] [--html=dist/index.html] [--sorte=wein]
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const pos = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const flag = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const out = pos[0] || '.', W = +(pos[1] || 1100), H = +(pos[2] || 620), port = +(process.env.PORT || 4193);
const html = readFileSync(flag.html || 'dist/index.html');
const server = createServer((req, res) => {
  const f = 'public' + decodeURIComponent(req.url.split('?')[0]);
  if (req.url.startsWith('/models/') && existsSync(f)) { res.writeHead(200, { 'content-type': f.endsWith('.json') ? 'application/json' : 'model/gltf-binary' }); res.end(readFileSync(f)); return; }
  res.writeHead(200, { 'content-type': 'text/html' }); res.end(html);
}).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.setDefaultTimeout(240000);
page.on('pageerror', (e) => console.log('FEHLER', e.message));
page.on('console', (m) => { if (m.type() === 'error' || /shader|WebGL/i.test(m.text())) console.log(m.type(), m.text().slice(0, 1500)); });
// immer dieselbe Welt (für Vergleiche vorher/nachher)
await page.addInitScript((n) => { const t0 = performance.now(); Date.now = () => 1.7e12 + n + Math.floor(performance.now() - t0) * 1e5; let a = n; Math.random = () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }, +(flag.welt || 7));
await page.goto(`http://localhost:${port}/`);
await page.waitForFunction(() => window.__view, null, { timeout: 60000 });
await page.click('#hClose').catch(() => {});
const SORTEN = { getreide: 'getreidefarm', baumwolle: 'baumwollplantage', zuckerrohr: 'zuckerrohrplantage', tabak: 'tabakplantage', gewuerze: 'gewuerzplantage', kakao: 'kakaoplantage', wein: 'weingut' };
const info = await page.evaluate((S) => {
  const g = window.__game(), v = window.__view;
  // Spielschleife anhalten: gezeichnet wird nur auf Zuruf
  window.requestAnimationFrame = () => 0;
  g.seen.fill(1); g.speed = 0;
  const isl = [...g.islands].sort((a, b) => b.land - a.land).find((i) => !g.buildings.some((b) => b.island === i.id));
  const ship = g.myShips()[0];
  let best = null;
  for (let y = isl.y0; y <= isl.y1; y += 2) for (let x = isl.x0; x <= isl.x1; x += 2) {
    if (!g.canPlace('kontor', x, y, 0, true).ok) continue;
    let n = 0; for (let j = -9; j <= 9; j++) for (let i = -9; i <= 9; i++) if (g.tile(x + i, y + j) === 2) n++;
    if (!best || n > best[2]) best = [x, y, n];
  }
  const ring = g.ring({ type: 'kontor', x: best[0], y: best[1] }).find(([x, y]) => g.tiles[g.idx(x, y)] === 0);
  ship.x = ring[0] + 0.5; ship.y = ring[1] + 0.5;
  g.place('kontor', best[0], best[1]);
  const voll = () => { g.players[0].money = 1e6; const l = g.lagerOf(0, isl.id); for (const w of Object.keys(l)) l[w] = 90; };
  voll();
  // Bauland: alles Land der Insel gehört uns (nur für die Bilder)
  for (let k = 0; k < g.tiles.length; k++) if (g.islandOf[k] === isl.id && g.own[k] < 0) g.own[k] = 0;
  g.fertility = () => 1; g.isUnlocked = () => true; g.isReady = () => true;
  const orte = {};
  const [kx, ky] = g.center(g.kontor(0, isl.id));
  const bau = (t) => {
    g.unlocked.add(t); voll();
    let f = null, bd = 1e9;
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
      if (!g.canPlace(t, x, y, 0).ok || g.siteEfficiency(t, x, y) < 0.99 || g.felderUnter(x, y, 3)) continue;
      const d = Math.hypot(x - kx, y - ky); if (d < bd) { bd = d; f = [x, y]; }
    }
    if (!f) return null;
    const r = g.place(t, f[0], f[1], 0);
    return r?.ok ? g.buildings[g.buildings.length - 1] : null;
  };
  for (const [s, t] of Object.entries(S)) {
    const b = bau(t);
    if (!b?.felder?.length) { orte[s] = null; continue; }
    // Blick auf die Mitte der Felder
    let x = 0, z = 0; for (const k of b.felder) { x += k % g.size + 0.5; z += Math.floor(k / g.size) + 0.5; }
    orte[s] = [x / b.felder.length, z / b.felder.length, b.id];
  }
  const sch = bau('schaffarm'), holz = bau('holzfaeller');
  if (sch) orte.weide = [...g.center(sch), sch.id];
  if (holz) orte.holz = [...g.center(holz), holz.id];
  for (const s of ['hSchliessen']) document.getElementById(s)?.click();
  const st = document.createElement('style'); st.textContent = 'body *:not(#c) { visibility: hidden !important; } #c { visibility: visible !important; }'; document.head.append(st);
  let uhr = 1000;
  // n Bilder zeichnen, dt = Spielzeit je Bild (ohne Spielschritte)
  window.bild = (n = 1, dt = 0) => { for (let i = 0; i < n; i++) { uhr += 0.05; v.frame(uhr, dt); } };
  window.schau = (x, z, dist, yaw = Math.PI * 0.25) => { const r = v.rig; r.tx = x; r.tz = z; r.dist = dist; r.yaw = yaw; v.updateCamera(); };
  window.reife = (r) => { for (const b of g.buildings) for (const k of b.felder ?? []) g.feld[k] = typeof r === 'function' ? r(k) : r; };
  return { insel: isl.name, land: isl.land, orte, felder: g.buildings.reduce((s, b) => s + (b.felder?.length ?? 0), 0) };
}, SORTEN);
console.log(JSON.stringify(info));
await page.waitForFunction(() => !window.__view.preparing, null, { timeout: 120000 });
await page.waitForTimeout(3000);
const foto = async (name) => { await page.screenshot({ path: `${out}/${name}.png` }); };
await page.evaluate(() => { window.__view.signs.mesh.visible = false; });
const nur = flag.nur ? flag.nur.split(',') : null, will = (n) => !nur || nur.includes(n);
// Zustand setzen: jung, halb, reif, stoppeln (nach dem Mähen), maehen (mitten im Schnitt)
const zustand = async (z) => page.evaluate((z) => {
  const setz = { jung: 0.28, halb: 0.55, reif: 1 };
  if (z in setz) { window.reife(setz[z]); window.bild(2, 0.4); }
  else { window.reife(1); window.bild(2, 0.4); window.reife(0.0); window.bild(1, 0.4); window.bild(z === 'maehen' ? 12 : 40, 0.08); window.reife(0.02); window.bild(2, 0.4); }
}, z);
const ab = { nah: 9, spiel: 20, fern: 46, karte: 80 };
for (const z of ['jung', 'halb', 'reif', 'stoppeln']) {
  await zustand(z);
  for (const [a, d] of Object.entries(ab)) {
    if (!will(a) || !will(z) && nur?.some((n) => ['jung', 'halb', 'reif', 'stoppeln'].includes(n))) continue;
    const ziele = a === 'nah' || a === 'spiel' ? Object.entries(info.orte).filter(([s, o]) => o && s in SORTEN && (!flag.sorte || flag.sorte.split(',').includes(s))) : [['alle', info.orte.getreide]];
    for (const [s, o] of ziele) {
      await page.evaluate(([x, z, d]) => { window.schau(x, z, d); window.bild(2, 0); }, [o[0], o[1], d]);
      await foto(`${s}-${a}-${z}`);
    }
  }
}
if (will('weide') && info.orte.weide) {
  for (const [n, w] of [['saftig', 1], ['halb', 0.5], ['kahl', 0.05]]) {
    await page.evaluate(([o, w]) => { const g = window.__game(); for (let k = 0; k < g.tiles.length; k++) if (g.weideGenutzt(k)) g.weide[k] = Math.min(1, w + ((k * 37) % 11) / 60); window.schau(o[0], o[1], 18); window.bild(3, 0.4); }, [info.orte.weide, w]);
    await foto(`weide-${n}`);
  }
}
if (flag.punkt) {
  // --punkt=sorte:abstand:dx:dz:drehung[;…]: einzelne Nahaufnahmen
  for (const [i, t] of flag.punkt.split(';').entries()) {
    const [s, d, dx, dz, yaw] = t.split(':'), o = info.orte[s];
    await page.evaluate(([x, z, d, yaw]) => { window.schau(x, z, d, yaw); window.bild(3, 0.05); }, [o[0] + +(dx || 0), o[1] + +(dz || 0), +(d || 6), +(yaw || Math.PI / 4)]);
    await foto(`punkt${i}-${s}`);
  }
}
if (flag.js) { // eigene Schritte aus einer Datei: export default async ({ page, info, foto }) => …
  await (await import(new URL(flag.js, `file://${process.cwd()}/`).href)).default({ page, info, foto });
}
if (will('setzlinge') && info.orte.holz) {
  await page.evaluate((o) => {
    const g = window.__game(), N = g.size, [cx, cy] = o;
    let n = 0;
    for (let j = -6; j <= 6; j++) for (let i = -6; i <= 6; i++) {
      const k = (Math.floor(cy) + j) * N + Math.floor(cx) + i;
      if (g.tiles[k] === 0 || g.occ[k] || g.roads[k] || g.feldVon[k] || (g.tiles[k] !== 3 && g.tiles[k] !== 1)) continue;
      if (Math.hypot(i, j) < 5) { g.tiles[k] = 3; g.trees[k] = [0, 0.05, 0.12, 0.2, 0.3, 0.45, 0.7][Math.floor((i + j * 3 + 60) % 7)]; n++; }
    }
    g.ev.trees(); window.bild(1, 0); window.__view.veg.updateGrowth(); window.schau(cx, cy, 9); window.bild(3, 0.05);
    return n;
  }, info.orte.holz);
  await foto('setzlinge');
}
if (will('zeit')) {
  // Bildzeit und Aufrufe über allen Feldern
  console.log(JSON.stringify(await page.evaluate(() => { const v = window.__view, r = v.renderer.info.render; return { aufrufe: r.calls, dreiecke: r.triangles }; })));
}
await browser.close(); server.close();
