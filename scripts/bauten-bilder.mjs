// Bilder und Messung der selbst modellierten Gebäude im echten Spiel, neben den vorhandenen Modellen.
// Baut auf einer freien Insel eine kleine Stadt (Marktplatz mit Straßen, Werkstätten, Häuser) und am Berg Bruch und Minen.
//   PORT=4195 node scripts/bauten-bilder.mjs <Ordner> [Breite=1100] [Höhe=620] [--nur=stadt,markt,…] [--arten=weberei,…]
//     [--manifest=<andere manifest.json>]  (zum Vergleich vorher/nachher)   [--stadt=markt,schmiede,haus1,…] [--html=dist/index.html] [--rauch=1: alle Betriebe arbeiten] [--welt=5] [--vor=neu-]
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const pos = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const flag = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const out = pos[0] || '.', W = +(pos[1] || 1100), H = +(pos[2] || 620), port = +(process.env.PORT || 4195), vor = flag.vor ?? '';
const html = readFileSync(flag.html || 'dist/index.html');
const server = createServer((req, res) => {
  const pfad = req.url.split('?')[0], f = pfad.endsWith('manifest.json') && flag.manifest ? flag.manifest : 'public' + decodeURIComponent(pfad);
  if (pfad.startsWith('/models/') && existsSync(f)) { res.writeHead(200, { 'content-type': f.endsWith('.json') ? 'application/json' : 'model/gltf-binary' }); res.end(readFileSync(f)); return; }
  res.writeHead(200, { 'content-type': 'text/html' }); res.end(html);
}).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.setDefaultTimeout(240000);
page.on('pageerror', (e) => console.log('FEHLER', e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/ERR_|fonts/.test(m.text()) || /shader|WebGL|Modell/i.test(m.text())) console.log(m.type(), m.text().slice(0, 800)); });
await page.route('**/fonts.g*apis.com/**', (r) => r.abort());
await page.route('**/fonts.gstatic.com/**', (r) => r.abort());
await page.goto(`http://localhost:${port}/`);
await page.waitForFunction(() => window.__view && window.__game && window.__ui, null, { timeout: 120000 });
// Grundfläche: Marktplatz und Höfe 3 × 3, Denkmal, Galgen und Brunnen 1 × 1, alles andere 2 × 2
const GROSS = { markt: 3, kontor: 3, badehaus: 3, tabakplantage: 3, weingut: 3, getreidefarm: 3, zuckerrohrplantage: 3, gewuerzplantage: 3, kakaoplantage: 3, baumwollplantage: 3, galgen: 1, denkmal: 1, brunnen: 1 };
const STADT = flag.stadt?.split(',') ?? ['markt', 'weberei', 'baeckerei', 'fleischerei', 'haus0', 'haus1', 'jagdhuette', 'brauerei', 'kapelle', 'haus2'], BERG = ['steinbruch', 'erzmine', 'tiefeErzmine', 'goldmine'];
const orte = await page.evaluate(async ([welt, STADT, BERG, GROSS]) => {
  const G = window.__game().constructor, g = G.create(welt, 0), v = window.__view;
  window.__ui.onNewGame(g); window.__ui.closeModal();
  await new Promise((r) => { const t0 = performance.now(); const f = () => (!v.preparing || performance.now() - t0 > 90000) ? r() : setTimeout(f, 50); f(); });
  window.requestAnimationFrame = () => 0;
  g.speed = 0; g.seen.fill(1);
  for (const i of g.islands) g.reveal?.(i.x0, i.y0, 1);
  g.ev.seen?.();
  const frei = (x, y, n) => { const gr = (b) => (GROSS[b.type] ?? 2); return !g.buildings.some((b) => x < b.x + gr(b) && x + n > b.x && y < b.y + gr(b) && y + n > b.y) && !belegt.some(([a, c]) => a >= x && a < x + n && c >= y && c < y + n); };
  const belegt = [];
  g.isUnlocked = () => true; g.isReady = () => true; g.fertility = () => 1;
  const berge = (i) => { let n = 0; for (let k = 0; k < g.tiles.length; k++) if (g.islandOf[k] === i.id && g.tiles[k] === 4) n++; return n; };
  const isl = [...g.islands].filter((i) => !g.buildings.some((b) => b.island === i.id)).sort((a, b) => b.land + berge(b) - a.land - berge(a))[0];
  for (let k = 0; k < g.tiles.length; k++) if (g.islandOf[k] === isl.id) g.own[k] = 0;
  Object.assign(isl, { gold: 1e5, erz: 1e5, erzDeep: 1e5 });
  // Geld und Waren für die Wege, freie Sicht: im Umkreis der Stadt steht kein Wald
  g.players[0].money = 1e6; const lager = (g.lager[`0:${isl.id}`] ??= {}); for (const w of ['holz', 'stein', 'werkzeug']) lager[w] = 500;
  const orte = {}, neu = [];
  const setz = (t, ziel, art = t, berg = false) => {
    const n = GROSS[t] ?? 2;
    let f = null, bd = 1e9;
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
      const d = Math.hypot(x - ziel[0], y - ziel[1]); if (d >= bd || !frei(x, y, n)) continue;
      // am Berg: Fels hinter dem Gebäude (−z), vorne frei; sonst: kein Fels, kein Wasser unter dem Gebäude
      const land = (i, j) => { const q = g.tiles[g.idx(x + i, y + j)]; return q === 2 || q === 3; };
      if (![...Array(n * n).keys()].every((q) => land(q % n, Math.floor(q / n)))) continue;
      if (berg && !([0, 1].every((i) => g.tiles[g.idx(x + i, y - 1)] === 4) && [0, 1].every((i) => land(i, 2) && land(i, 3)))) continue;
      bd = d; f = [x, y];
    }
    if (!f) return null;
    const r = g.putBuilding(t, f[0], f[1], 0, false); r.b.rot = 0; if (art.startsWith('haus')) { r.b.tier = +art[4]; r.b.residents = 4; } neu.push(r.b);
    orte[art] = [f[0] + n / 2, f[1] + n / 2, r.b.id]; return r.b;
  };
  // Stadtmitte: ebenes Land mit viel Platz ringsum
  let m = null, mb = -1e9;
  for (let y = isl.y0; y <= isl.y1; y += 1) for (let x = isl.x0; x <= isl.x1; x += 1) {
    let n = 0; for (let j = -7; j <= 7; j++) for (let i = -7; i <= 7; i++) { const k = g.idx(x + i, y + j); if (g.tiles[k] >= 1 && g.tiles[k] <= 3) n++; }
    if (n > mb) { mb = n; m = [x, y]; }
  }
  const licht = (x, y, r) => { for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) { const k = g.idx(x + i, y + j); if (Math.hypot(i, j) <= r && g.tiles[k] === 3) g.tiles[k] = 2; } };
  licht(m[0], m[1], 10);
  for (const [i, t] of STADT.entries()) {
    const T = t.startsWith('haus') ? 'haus' : t;
    if (t === 'markt') {
      setz(T, m, t); const cx = Math.floor(orte.markt[0]), cy = Math.floor(orte.markt[1]), zellen = [];
      for (let q = -5; q <= 5; q++) zellen.push([cx + q, cy - 2], [cx + q, cy + 2], [cx - 2, cy + q], [cx + 2, cy + q]);
      g.recompute(); g.placeRoads(zellen, 0, 'steinweg'); belegt.push(...zellen); continue; }
    const w = (i / (STADT.length - 1)) * 2 * Math.PI; setz(T, [m[0] + 1 + Math.cos(w) * 5, m[1] + 1 + Math.sin(w) * 5], t);
  }
  for (const t of BERG) setz(t, m, t, true);
  const st = document.createElement('style'); st.textContent = 'body *:not(#c) { visibility: hidden !important; } #c { visibility: visible !important; }'; document.head.append(st);
  for (const t of BERG) if (orte[t]) licht(Math.floor(orte[t][0]), Math.floor(orte[t][1]), 5);
  g.recompute(); g.ev.trees(); g.ev.roads(); for (const b of neu) g.ev.added(b);
  let uhr = 1000;
  window.bild = (n = 1, dt = 0) => { for (let i = 0; i < n; i++) { uhr += 0.05; v.frame(uhr, dt); } };
  window.schau = (x, z, dist, yaw) => { const r = v.rig; r.tx = x; r.tz = z; r.dist = dist; r.yaw = yaw; v.updateCamera(); };
  return { orte };
}, [+(flag.welt || 5), STADT, BERG, GROSS]);
console.log(Object.keys(orte.orte).join(' '));
const zeig = async (name, x, z, d, yaw) => {
  await page.evaluate(([x, z, d, yaw]) => { window.schau(x, z, d, yaw); window.bild(4, 0.05); }, [x, z, d, yaw]);
  await page.waitForTimeout(+(flag.warte || 700));
  await page.evaluate((rauch) => { if (rauch) { for (const b of window.__game().buildings) { b.status = 'ok'; b.active = 1; } window.bild(60, 0.1); } window.bild(14, 0.05); }, !!flag.rauch);
  const m = await page.evaluate(() => { const v = window.__view, r = v.renderer.info; return [r.render.calls, r.render.triangles, r.memory.textures, r.memory.geometries]; });
  await page.screenshot({ path: `${out}/${vor}${name}.png` });
  console.log(name, 'Aufrufe', m[0], 'Dreiecke', m[1], 'Bilder', m[2], 'Formen', m[3]);
};
const O = orte.orte, Y = Math.PI / 4, nur = flag.nur?.split(','), will = (n) => !nur || nur.includes(n);
await zeig('_laden', ...O.markt.slice(0, 2), 26, Y); await page.waitForTimeout(5000);
if (will('stadt')) { await zeig('stadt', ...O.markt.slice(0, 2), 24, Y); await zeig('stadt2', ...O.markt.slice(0, 2), 24, Y + Math.PI); }
if (will('berg') && O.erzmine) await zeig('berg', O.erzmine[0], O.erzmine[1], 14, Y);
if (will('fern')) await zeig('fern', ...O.markt.slice(0, 2), 44, Y);
for (const t of (flag.arten?.split(',') ?? (flag.stadt ? STADT : ['markt', 'weberei', 'jagdhuette', 'fleischerei', ...BERG]))) if (O[t] && will('arten')) await zeig(t, O[t][0], O[t][1], +(flag.abstand || 11), Y + +(flag.dreh || 0));
await browser.close(); server.close();
