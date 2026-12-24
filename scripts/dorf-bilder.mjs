// Bilder und Messung der Ureinwohner-Dörfer im echten Spiel (nah, Spielabstand, fern).
// Aufruf (nach npx vite build):
//   PORT=4194 node scripts/dorf-bilder.mjs <Ordner> [Breite=1100] [Höhe=620] [--welt=3] [--gegner=2] [--dorf=0] [--nur=nah,spiel,fern,…]
//     [--punkt=ziel:abstand:drehung:dx:dz[;…]]  ziel = h0…h7 (Hütte), c (Häuptlingshütte), p (Platz), b (Boote)   [--html=dist/index.html]
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const pos = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const flag = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const out = pos[0] || '.', W = +(pos[1] || 1100), H = +(pos[2] || 620), port = +(process.env.PORT || 4194);
const html = readFileSync(flag.html || 'dist/index.html');
const wurzel = flag.models || 'public';
const server = createServer((req, res) => {
  const f = wurzel + decodeURIComponent(req.url.split('?')[0]);
  if (req.url.startsWith('/models/') && existsSync(f)) { res.writeHead(200, { 'content-type': f.endsWith('.json') ? 'application/json' : 'model/gltf-binary' }); res.end(readFileSync(f)); return; }
  res.writeHead(200, { 'content-type': 'text/html' }); res.end(html);
}).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.setDefaultTimeout(240000);
page.on('pageerror', (e) => console.log('FEHLER', e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/ERR_|fonts/.test(m.text()) || /shader|WebGL|Modell/i.test(m.text())) console.log(m.type(), m.text().slice(0, 1500)); });
await page.route('**/fonts.g*apis.com/**', (r) => r.abort());
await page.route('**/fonts.gstatic.com/**', (r) => r.abort());
await page.goto(`http://localhost:${port}/`);
await page.waitForFunction(() => window.__view && window.__game && window.__ui, null, { timeout: 120000 });
const info = await page.evaluate(async ([welt, gegner, nr]) => {
  const G = window.__game().constructor, ng = G.create(welt, gegner);
  window.__ui.onNewGame(ng); window.__ui.closeModal();
  await new Promise((r) => { const t0 = performance.now(); const f = () => (!window.__view.preparing || performance.now() - t0 > 90000) ? r() : setTimeout(f, 50); f(); });
  window.requestAnimationFrame = () => 0;
  const v = window.__view, g = ng; g.speed = 0;
  const st = document.createElement('style'); st.textContent = 'body *:not(#c) { visibility: hidden !important; } #c { visibility: visible !important; }'; document.head.append(st);
  const c = g.buildings.filter((b) => b.type === 'haeuptling')[nr]; window.__nr = nr;
  const huts = g.buildings.filter((b) => b.type === 'huette' && b.island === c.island);
  g.seen.fill(1); for (let i = 0; i < g.islands.length; i++) g.reveal?.(g.islands[i].x0, g.islands[i].y0, 1);
  g.ev.seen?.();
  let uhr = 1000;
  window.bild = (n = 1, dt = 0) => { for (let i = 0; i < n; i++) { uhr += 0.05; v.frame(uhr, dt); } };
  window.schau = (x, z, dist, yaw = Math.PI * 0.25) => { const r = v.rig; r.tx = x; r.tz = z; r.dist = dist; r.yaw = yaw; v.updateCamera(); };
  for (const q of v.views.values()) q.mesh.visible = true;
  v.signs.mesh.visible = false;
  const px = huts.reduce((s, h) => s + h.x + 0.5, c.x + 1) / (huts.length + 1), pz = huts.reduce((s, h) => s + h.y + 0.5, c.y + 1) / (huts.length + 1);
  return { klima: g.islands[c.island].klima, c: [c.x + 1, c.y + 1], h: huts.map((h) => [h.x + 0.5, h.y + 0.5]), p: [px, pz], doerfer: g.buildings.filter((b) => b.type === 'haeuptling').length };
}, [+(flag.welt || 3), +(flag.gegner || 2), +(flag.dorf || 0)]);
console.log(JSON.stringify(info));
info.b = await page.evaluate(() => { const d = window.__view.layers.map((l) => l.dorfer).find(Boolean)?.find((a) => { const g = window.__game(); return a.dorf.island === g.buildings.filter((b) => b.type === 'haeuptling')[window.__nr].island; }); return d?.strand ?? null; });
const zeig = async (name, x, z, d, yaw) => {
  await page.evaluate(([x, z, d, yaw]) => { window.schau(x, z, d, yaw); window.bild(3, 0.05); }, [x, z, d, yaw]);
  await page.waitForTimeout(flag.warte ? +flag.warte : 400);
  await page.evaluate(() => window.bild(12, 0.05));
  const m = await page.evaluate(() => { const r = window.__view.renderer.info.render; return [r.calls, r.triangles]; });
  await page.screenshot({ path: `${out}/${name}.png` });
  console.log(name, 'Aufrufe', m[0], 'Dreiecke', m[1]);
};
// Modelle anfordern und abwarten
await zeig('_laden', info.p[0], info.p[1], 26, Math.PI / 4);
await page.waitForTimeout(3500);
const nur = flag.nur ? flag.nur.split(',') : null, will = (n) => !nur || nur.includes(n);
const Y = Math.PI / 4;
if (will('nah')) await zeig('dorf-nah', info.p[0], info.p[1], 12, Y);
if (will('nah2')) await zeig('dorf-nah2', info.p[0], info.p[1], 12, Y + Math.PI);
if (will('huette')) await zeig('dorf-huette', ...info.h[0], 7, Y);
if (will('haeuptling')) await zeig('dorf-haeuptling', ...info.c, 8, Y);
if (will('spiel')) await zeig('dorf-spiel', info.p[0], info.p[1], 22, Y);
if (will('spiel2')) await zeig('dorf-spiel2', info.p[0], info.p[1], 22, Y + Math.PI / 2);
if (will('strand') && info.b) await zeig('dorf-strand', ...info.b, 8, Y);
if (will('fern')) await zeig('dorf-fern', info.p[0], info.p[1], 44, Y);
if (flag.punkt) for (const [i, t] of flag.punkt.split(';').entries()) {
  const [s, d, yaw, dx, dz] = t.split(':'), o = s[0] === 'h' ? info.h[+s.slice(1)] : info[s];
  await zeig(`punkt${i}-${s}`, o[0] + +(dx || 0), o[1] + +(dz || 0), +(d || 8), +(yaw || Y));
}
await browser.close(); server.close();
