// Bilder und Messung des Piratennests im echten Spiel (nah, Spielabstand, fern).
// Aufruf (nach npx vite build):
//   PORT=4195 node scripts/nest-bilder.mjs <Ordner> [Breite=1100] [Höhe=620] [--welt=3] [--gegner=2] [--nur=nah,spiel,fern,…]
//     [--punkt=ziel:abstand:drehung:dx:dz[;…]]  ziel = n (Piratenkontor), t0/t1 (Türme), h0…h3 (Hütten), f (Feuer), w (Wrack), s (Steg)
//     [--pruefen=1]  prüft: vor der Entdeckung nichts zu sehen, danach alles, zerstört wieder weg
//     [--html=dist/index.html] [--models=public] [--schiff=1]  (Schiff am Ankerplatz)
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const pos = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const flag = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const out = pos[0] || '.', W = +(pos[1] || 1100), H = +(pos[2] || 620), port = +(process.env.PORT || 4195);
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
const info = await page.evaluate(async ([welt, gegner, schiff]) => {
  const G = window.__game().constructor, g = G.create(welt, gegner);
  window.__ui.onNewGame(g); window.__ui.closeModal();
  await new Promise((r) => { const t0 = performance.now(); const f = () => (!window.__view.preparing || performance.now() - t0 > 90000) ? r() : setTimeout(f, 50); f(); });
  window.requestAnimationFrame = () => 0;
  const v = window.__view; g.speed = 0;
  const st = document.createElement('style'); st.textContent = 'body *:not(#c) { visibility: hidden !important; } #c { visibility: visible !important; }'; document.head.append(st);
  g.seen.fill(1); for (let i = 0; i < g.islands.length; i++) g.reveal?.(g.islands[i].x0, g.islands[i].y0, 1);
  g.ev.seen?.();
  if (schiff) { const n = v.layers.map((l) => l.nestPlan).find(Boolean)?.nest; if (n) { g.ships[0].x = n.anker[0]; g.ships[0].y = n.anker[1]; } }
  let uhr = 1000;
  window.bild = (n = 1, dt = 0) => { for (let i = 0; i < n; i++) { uhr += 0.05; v.frame(uhr, dt); } };
  window.schau = (x, z, dist, yaw) => { const r = v.rig; r.tx = x; r.tz = z; r.dist = dist; r.yaw = yaw; v.updateCamera(); };
  for (const q of v.views.values()) q.mesh.visible = true;
  v.signs.mesh.visible = false;
  const b = (t) => g.buildings.filter((q) => q.type === t).map((q) => g.center(q));
  return { n: b('piratennest')[0], t: b('piratenturm'), h: b('piratenhuette') };
}, [+(flag.welt || 3), +(flag.gegner || 2), !!flag.schiff]);
const zeig = async (name, x, z, d, yaw) => {
  await page.evaluate(([x, z, d, yaw]) => { window.schau(x, z, d, yaw); window.bild(3, 0.05); }, [x, z, d, yaw]);
  await page.waitForTimeout(400);
  await page.evaluate(() => window.bild(12, 0.05));
  const m = await page.evaluate(() => { const r = window.__view.renderer.info.render; return [r.calls, r.triangles]; });
  await page.screenshot({ path: `${out}/${name}.png` });
  console.log(name, 'Aufrufe', m[0], 'Dreiecke', m[1]);
};
const alle = [info.n, ...info.t, ...info.h], M = [0, 1].map((i) => alle.reduce((s, p) => s + p[i], 0) / alle.length);
// Modelle anfordern und abwarten
await zeig('_laden', ...M, 26, Math.PI / 4);
await page.waitForTimeout(3500);
await page.evaluate(() => window.bild(3, 0.05));
const plan = await page.evaluate(() => { const a = window.__view.layers.map((l) => l.nestPlan).find(Boolean); return a ? { f: a.feuer, teile: a.teile.map((t) => [t.was, t.x, t.z]) } : null; });
Object.assign(info, { f: plan?.f ?? M, w: plan?.teile.find((t) => t[0] === 'nest-wrack')?.slice(1) ?? M, s: plan?.teile.find((t) => t[0] === 'nest-steg')?.slice(1) ?? M });
console.log(JSON.stringify({ ...info, teile: plan?.teile.map((t) => t[0]).join(' ') }));
const nur = flag.nur ? flag.nur.split(',') : null, will = (n) => !nur || nur.includes(n);
const Y = Math.PI / 4;
if (will('nah')) await zeig('nest-nah', ...info.n, 11, Y);
if (will('nah2')) await zeig('nest-nah2', ...info.n, 11, Y + Math.PI);
if (will('lager')) await zeig('nest-lager', ...info.f, 11, Y);
if (will('spiel')) await zeig('nest-spiel', ...M, 22, Y);
if (will('spiel2')) await zeig('nest-spiel2', ...M, 22, Y + Math.PI);
if (will('fern')) await zeig('nest-fern', ...M, 44, Y);
if (flag.punkt) for (const [i, t] of flag.punkt.split(';').entries()) {
  const [s, d, yaw, dx, dz] = t.split(':'), o = /\d/.test(s[1] ?? '') ? info[s[0]][+s.slice(1)] : info[s];
  await zeig(`punkt${i}-${s}`, o[0] + +(dx || 0), o[1] + +(dz || 0), +(d || 8), +(yaw || Y));
}
if (flag.pruefen) {
  const r = await page.evaluate(() => {
    const v = window.__view, g = v.g ?? window.__game(), ebene = v.layers.find((l) => l.nestPlan !== undefined), n = ebene.nestPlan.nest;
    const sicht = () => ebene.group.children.filter((m) => m.visible).length;
    const da = sicht(); // alles aufgedeckt
    const seen = g.seen.slice(); g.seen.fill(0); window.bild(2, 0.05); const verdeckt = sicht();
    g.seen.set(seen); window.bild(2, 0.05); const wieder = sicht();
    n.weg = true; window.bild(2, 0.05);
    return { da, verdeckt, wieder, zerstoert: ebene.group.children.length };
  });
  const ok = r.da >= 3 && r.verdeckt === 0 && r.wieder === r.da && r.zerstoert === 0;
  console.log(ok ? '✓' : '✗', 'nur entdeckt sichtbar, zerstört verschwunden', JSON.stringify(r));
  if (!ok) process.exitCode = 1;
}
await browser.close(); server.close();
