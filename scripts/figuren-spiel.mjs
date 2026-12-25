// Figuren mit Skelett im echten Spiel ansehen und messen (alle Leute, Soldaten, Karren und Tiere).
//
//   node scripts/figuren-spiel.mjs <zielordner> [--dist=dist] [--nur=holz,schafe,kampf,wechsel,truppen,auswahl,karren,jagd,fischer,schweine,messen] [--film] [--dpr=2] [--port=5431]
//
// Bilder: holz-*.png (hinlaufen, hacken, heimtragen), schafe-*.png, kampf-*.png, wechsel-*.png (nahe und ferne Form im
// selben Augenblick), dazu werte.json mit Messwerten: 200 Soldaten, 60 Karren, Herden – Zeichenaufrufe, Dreiecke, Bildzeit, Speicher.
// --film schreibt zu truppen, karren, jagd, fischer und schweine auch einen kurzen Film (mp4, braucht ffmpeg).
// Mit --dist=<alter Stand> misst dasselbe Skript die alten Figuren (zum Vergleich).
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const args = process.argv.slice(2);
const opt = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const ziel = resolve(args.find((a) => !a.startsWith('--')) ?? 'shots'), dist = resolve(opt.dist ?? 'dist');
const nur = (opt.nur ?? 'holz,schafe,kampf,wechsel,truppen,auswahl,karren,jagd,fischer,schweine,messen').split(','), dpr = Number(opt.dpr ?? 2), port = Number(opt.port ?? 5431);
mkdirSync(ziel, { recursive: true });
const server = createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname), f = join(dist, p === '/' ? 'index.html' : p);
  if (!f.startsWith(dist) || !existsSync(f)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': f.endsWith('.html') ? 'text/html' : f.endsWith('.json') ? 'application/json' : 'application/octet-stream' });
  res.end(readFileSync(f));
}).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await (await browser.newContext({ viewport: { width: 852, height: 393 }, deviceScaleFactor: dpr })).newPage();
page.setDefaultTimeout(300000);
const fehler = [], warn = [];
page.on('pageerror', (e) => fehler.push(e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/ERR_|fonts/.test(m.text())) fehler.push(m.text()); if (m.type() === 'warning' && !/ReadPixels|parallel_shader|AudioContext/.test(m.text())) warn.push(m.text().slice(0, 200)); });
await page.route('**/fonts.g*/**', (r) => r.abort());
await page.goto(`http://localhost:${port}/?q=hoch`);
await page.waitForFunction(() => window.__view && !window.__view.preparing);
await page.evaluate(() => {
  window.__ui.closeModal();
  // nur das 3D-Bild zeigen
  const st = document.createElement('style'); st.textContent = 'body>*:not(canvas):not(script){visibility:hidden!important} canvas.welt{visibility:visible!important}'; document.head.append(st); window.__view.renderer.domElement.classList.add('welt');
  const F = window.F = {};
  // Spielschleife anhalten: Bilder werden einzeln gerechnet (Zeitlupe ist hier egal, die Spieluhr zählt)
  F.raf = window.requestAnimationFrame; window.requestAnimationFrame = () => 0;
  let uhr = performance.now() / 1000 + 1, acc = 0;
  F.lauf = (sek, zeichnen = true, bild = 1 / 30) => {
    const g = window.__game(), V = window.__view, rr = V.renderer.render;
    if (!zeichnen) V.renderer.render = () => {};
    for (let i = 0, n = Math.max(1, Math.round(sek / bild)); i < n; i++) {
      uhr += bild; acc += bild;
      while (acc >= 0.25) { g.tick(0.25); acc -= 0.25; F.nachTick?.(g); }
      g.alpha = acc / 0.25;
      if (zeichnen === 'letztes') V.renderer.render = i === n - 1 ? rr : () => {};
      V.frame(uhr, bild);
    }
    V.renderer.render = rr;
  };
  // Rohstoff-Betrieb ans Wegenetz anschließen (kürzester Weg über eigenes Land)
  F.weg = (b) => {
    const g = window.__game(), N = g.size, von = new Map(), q = [], frei = (k) => !g.occ[k] && g.own[k] === b.owner && g.tiles[k] !== 0 && g.tiles[k] !== 4 && !g.roads[k];
    for (const [x, y] of g.ring(b)) { const k = g.idx(x, y); if (g.roadLinked[k]) return true; if (frei(k)) { von.set(k, -1); q.push(k); } }
    for (let h = 0; h < q.length; h++) {
      const c = q[h], nb = [c - 1, c + 1, c - N, c + N];
      if (nb.some((k) => g.roadLinked[k] || (g.occ[k] && ['kontor', 'markt'].includes(g.byId.get(g.occ[k])?.type)))) { const z = []; for (let k = c; k >= 0; k = von.get(k)) z.push([k % N, (k / N) | 0]); g.placeRoads(z); g.recompute(); return true; }
      for (const k of nb) if (!von.has(k) && frei(k)) { von.set(k, c); q.push(k); }
    }
    return false;
  };
  /** freie Wiese (Halbmesser r) nahe dem Kontor */
  F.wiese = (r) => {
    const g = window.__game(), c = g.center(F.k); let ort = null, best = 1e9;
    for (let y = F.isl.y0 + r; y < F.isl.y1 - r; y++) for (let x = F.isl.x0 + r; x < F.isl.x1 - r; x++) { let schlecht = 0; for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) { const k = g.idx(x + i, y + j); if ((g.tiles[k] !== 1 && g.tiles[k] !== 2) || g.occ[k] || g.roads[k]) schlecht++; } const d = Math.hypot(x - c[0], y - c[1]) + schlecht * 4; if (d < best) { best = d; ort = [x + 0.5, y + 0.5]; } }
    return ort;
  };
  let sid = 900000;
  F.soldat = (typ, besitzer, x, y, dir = 0) => { const u = { id: sid++, type: typ, owner: besitzer, x, y, dir, hp: { infanterie: 20, reiter: 18, musketier: 15, kanonier: 12 }[typ], path: [], cd: 0 }; window.__game().units.push(u); return u; };
  F.krieg = () => { const g = window.__game(); g.players[0].war = [1]; g.players[1].war = [0]; };
  F.blick = (x, z, dist, yaw = Math.PI * 0.25) => { const r = window.__view.rig; r.tx = x; r.tz = z; r.dist = dist; r.yaw = yaw; };
  F.insel = async (seed = 20261031) => {
    const ng = window.__game().constructor.create(seed, 2); window.__ui.onNewGame(ng);
    const g = window.__game(); g.seen.fill(1); window.__view.onSeen();
    const isl = [...g.islands].sort((a, b) => b.land - a.land)[0], ship = g.myShips()[0];
    for (const t of ['holzfaeller', 'schaffarm', 'schweinezucht', 'jagdhuette', 'haus', 'markt']) g.unlocked.add(t);
    let k = null;
    for (let y = isl.y0; y <= isl.y1 && !k; y++) for (let x = isl.x0; x <= isl.x1 && !k; x++) {
      if (!g.canPlace('kontor', x, y, 0, true).ok) continue;
      for (const [rx, ry] of g.ring({ type: 'kontor', x, y })) if (g.inMap(rx, ry) && g.tiles[g.idx(rx, ry)] === 0) { ship.x = rx + 0.5; ship.y = ry + 0.5; break; }
      if (g.place('kontor', x, y, 0)?.ok) k = g.kontor(0, isl.id);
    }
    g.players[0].money = 1e7;
    const l = g.lagerOf(0, isl.id); for (const w of Object.keys(l)) l[w] = 90;
    F.isl = isl; F.k = k;
    // Betriebe gelten als angebunden, ihr Lager wird nie voll
    F.nachTick = (G) => { for (const b of G.buildings) { G.linked.add(b.id); G.inReach.add(b.id); if (b.owner === 0) b.stock = 0; } };
    F.setze = (typ, n = 1, abst = 0) => {
      const r = []; const c = [];
      for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) if (g.canPlace(typ, x, y, 0).ok) c.push([x, y, g.siteEfficiency(typ, x, y) - Math.hypot(x - k.x, y - k.y) * 0.002]);
      c.sort((a, b) => b[2] - a[2]);
      for (const [x, y] of c) { if (r.length >= n) break; if (r.some((b) => Math.hypot(b.x - x, b.y - y) < abst)) continue; for (const w of Object.keys(l)) l[w] = 90; if (g.place(typ, x, y, 0)?.ok) r.push(g.buildings[g.buildings.length - 1]); }
      F.nachTick(g);
      return r;
    };
  };
  F.warte = async () => { for (let i = 0; i < 1500 && window.__view.preparing; i++) await new Promise((r) => setTimeout(r, 20)); };
  // Modelle anstoßen und warten, bis alles da ist
  F.laden = async (...arten) => { for (let i = 0; i < 400; i++) { F.lauf(0.034, false); const e = window.__view.figuren; if (!e || arten.every((a) => e.art(a))) break; await new Promise((r) => setTimeout(r, 25)); } for (let i = 0; i < 80; i++) { const s = window.__view.lib; if (![...s.pending ?? []].length) break; await new Promise((r) => setTimeout(r, 50)); } await new Promise((r) => setTimeout(r, 150)); F.lauf(0.034, false); };
});
const bild = async (name) => { await page.screenshot({ path: join(ziel, name + '.png') }); };
const film = async (name, sek, je) => {
  if (!('film' in opt)) return;
  const dir = join(ziel, name); mkdirSync(dir, { recursive: true });
  for (let i = 0; i < sek * 15; i++) { await page.evaluate(je ?? (() => {})); await page.evaluate(() => F.lauf(1 / 15, 'letztes', 1 / 30)); await page.screenshot({ path: join(dir, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 88 }); }
  spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '15', '-i', join(dir, '%04d.jpg'), '-pix_fmt', 'yuv420p', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', '-crf', '20', join(ziel, name + '.mp4')]);
  rmSync(dir, { recursive: true });
};
const aus = {};
const neu = async () => { await page.evaluate(async () => { await F.insel(); await F.warte(); }); };

if (nur.includes('holz')) {
  await neu();
  const i = await page.evaluate(async () => { 
    // Platz am Waldrand, bei dem die Kamera freie Sicht auf die Bäume hat; nur die sind reif
    const g = window.__game(), G = (x, y) => { const k = g.idx(x, y); return (g.tiles[k] === 2 || g.tiles[k] === 1) && !g.occ[k]; };
    const rand = (k) => { const x = k % g.size, y = (k / g.size) | 0; return g.tiles[k] === 3 && G(x + 1, y + 1) && G(x + 1, y) && G(x, y + 1); };
    const V = window.__view.veg, laub = (k) => { const l = V.slots.get(k); return !!l && V.geo.some((G) => l[0].mesh.geometry.attributes.position.count === G[2].attributes.position.count); };
    const c0 = g.center(F.k); F.blick(c0[0], c0[1], 34); F.lauf(2, false); await F.warte(); F.lauf(1, false);
    let best = null, bv = 0;
    for (let y = F.isl.y0; y <= F.isl.y1; y++) for (let x = F.isl.x0; x <= F.isl.x1; x++) { if (!g.canPlace('holzfaeller', x, y, 0).ok) continue; const n = g.workTiles('holzfaeller', x, y).filter((k) => rand(k) && laub(k)).length; if (n > bv) { bv = n; best = [x, y]; } }
    g.place('holzfaeller', best[0], best[1], 0); const b = g.buildings[g.buildings.length - 1]; F.b = b; F.nachTick(g);
    for (const k of g.workTiles('holzfaeller', b.x, b.y)) if (g.tiles[k] === 3 && !(rand(k) && laub(k))) g.trees[k] = 0.5;
    window.__view.veg.updateGrowth();
    F.blick(b.x + 1, b.y + 1, 9); await F.laden('arbeiter'); F.lauf(1, false); return { x: b.x, y: b.y, ziel: b.target }; });
  console.log('holz', JSON.stringify(i));
  // von oben, dann mehrere Augenblicke eines Arbeitsgangs
  const wann = async (p) => page.evaluate((p) => { const g = window.__game(), b = F.b; for (let n = 0; n < 1200; n++) { const a = g.ipProgress(b) / 12; F.lauf(1 / 30, false); const c = g.ipProgress(b) / 12; if (a <= p && c > p && b.loaded && b.target >= 0) break; } const l = window.__view.life.leute?.wo(b.id) ?? [], a = l.find((w) => w.ziel === b.target && w.tun !== 'heim') ?? l.find((w) => w.tun !== 'heim'); // (hat der Betrieb gerade kein Ziel, schaut die Kamera auf ihn)
    const [tx, tz] = b.target >= 0 ? [b.target % g.size + 0.5, Math.floor(b.target / g.size) + 0.5] : [b.x + 1, b.y + 1]; F.blick(a ? a.x : (b.x + 1 + tx) / 2, a ? a.z : (b.y + 1 + tz) / 2, 7); F.lauf(0.034, true); return { p: +(g.ipProgress(b) / 12).toFixed(3), a, tx, tz }; }, p);
  let n = 0;
  for (const p of [0.12, 0.25, 0.45, 0.6, 0.62, 0.64, 0.66, 0.68, 0.7, 0.78, 0.84, 0.9, 0.97, 0.03]) { console.log(JSON.stringify(await wann(p))); await bild(`holz-${String(++n).padStart(2, '0')}-p${Math.round(p * 100)}`); }
  await page.evaluate(() => { const b = F.b; F.blick(b.x + 1, b.y + 1, 14); F.lauf(0.034); }); await bild('holz-haus');
}
if (nur.includes('schafe')) {
  await neu();
  console.log('schafe', JSON.stringify(await page.evaluate(async () => { const b = F.setze('schaffarm', 1)[0]; F.b = b; F.blick(b.x + 1.5, b.y + 1.5, 8); await F.laden('schaf'); F.lauf(3, false); return [b.x, b.y, b.rot]; })));
  for (let i = 0; i < 6; i++) { await page.evaluate((i) => { const b = F.b; F.blick(b.x + 1.5, b.y + 1.5, i ? 7 : 9, Math.PI * (0.25 + (i > 3 ? 1 : 0))); F.lauf(i ? 9 : 0.1, 'letztes'); }, i); await bild(`schafe-${i + 1}`); }
}
if (nur.includes('kampf') || nur.includes('wechsel')) {
  await neu();
  console.log('kampf', JSON.stringify(await page.evaluate(async () => {
    const g = window.__game(), k = F.k, c = g.center(k);
    // freie Wiese suchen
    let ort = null, best = 1e9;
    for (let y = F.isl.y0 + 4; y < F.isl.y1 - 4; y++) for (let x = F.isl.x0 + 4; x < F.isl.x1 - 4; x++) { let ok = true; for (let j = -3; j <= 3 && ok; j++) for (let i = -3; i <= 3; i++) if (g.tiles[g.idx(x + i, y + j)] !== 1 && g.tiles[g.idx(x + i, y + j)] !== 2 || g.occ[g.idx(x + i, y + j)]) { ok = false; break; } const d = Math.hypot(x - c[0], y - c[1]); if (ok && d < best) { best = d; ort = [x + 0.5, y + 0.5]; } }
    if (!ort) return 'keine Wiese';
    F.ort = ort; g.diplo && 0;
    let id = 900000; F.trupp = (n, besitzer, x, y, typ = 'infanterie') => { const r = []; for (let i = 0; i < n; i++) { const u = { id: id++, type: typ, owner: besitzer, x: x + (i % 5) * 0.7, y: y + Math.floor(i / 5) * 0.7, dir: 0, hp: 20, path: [], cd: 0 }; g.units.push(u); r.push(u); } return r; };
    F.a = F.trupp(5, 0, ort[0] - 2, ort[1] - 2.4); F.c = F.trupp(5, 1, ort[0] - 2, ort[1] + 2);
    F.blick(ort[0], ort[1], 7); await F.laden('soldat'); F.lauf(0.5, false);
    return ort;
  })));
  if (nur.includes('kampf')) {
    await page.evaluate(() => F.lauf(0.034)); await bild('kampf-1-stehen');
    console.log(await page.evaluate(() => { const g = window.__game(); const [x, y] = F.ort; for (const u of F.a) u.path = [[u.x, y - 0.55]]; for (const u of F.c) u.path = [[u.x, y + 0.35]]; F.lauf(0.7, 'letztes'); return F.a.map((u) => [u.x.toFixed(2), u.y.toFixed(2), u.path.length]).join(' '); })); await bild('kampf-2-gehen');
    await page.evaluate(() => { F.lauf(2, false); F.echt = window.__game().tick; const g = window.__game(); g.players[0].war = [1]; g.players[1].war = [0]; const alt = F.nachTick; F.nachTick = (G) => { alt(G); for (const u of [...F.a, ...F.c]) u.hp = 20; }; });
    for (let i = 0; i < 6; i++) { await page.evaluate((i) => { F.lauf(i ? 0.167 : 2, 'letztes'); }, i); await bild(`kampf-3-angriff${i + 1}`); }
    for (let i = 0; i < 4; i++) { await page.evaluate((i) => { const g = window.__game(); if (!i) for (const u of F.c.slice(0, 3)) { window.__view.onUnitDied(u); g.units = g.units.filter((q) => q !== u); } F.lauf([0.3, 0.4, 0.8, 5][i], 'letztes'); }, i); await bild(`kampf-4-fallen${i + 1}`); }
  }
  if (nur.includes('wechsel')) {
    await page.evaluate(() => { const g = window.__game(); g.units = []; const [x, y] = F.ort; F.trupp(20, 0, x - 1.5, y - 1.5); });
    for (const [d, ab] of [[16, 99], [16, 0], [20, 99], [20, 0], [24, 99], [24, 0]]) { await page.evaluate(([d, ab]) => { window.__view.figuren.fernAb = ab; F.blick(F.ort[0], F.ort[1], d); F.lauf(0.034, 'letztes', 1e-5); F.lauf(1e-5, true, 1e-5); }, [d, ab]); await bild(`wechsel-${d}-${ab ? 'nah' : 'fern'}`); }
  }
}
if (nur.includes('truppen') || nur.includes('auswahl')) {
  await neu();
  console.log('truppen', JSON.stringify(await page.evaluate(async () => {
    const [x, y] = F.ort = F.wiese(5), g = window.__game();
    F.a = []; for (let i = 0; i < 4; i++) F.a.push(F.soldat('musketier', 0, x - 1.2 + i * 0.7, y - 2.6)); F.a.push(F.soldat('kanonier', 0, x + 2.2, y - 3)); for (let i = 0; i < 2; i++) F.a.push(F.soldat('reiter', 0, x - 3 + i * 0.9, y - 3));
    F.blick(x, y - 2, 7); await F.laden('musketier', 'kanonier', 'kanone', 'reiter', 'pferd', 'soldat'); F.lauf(1, false); return [x, y];
  })));
  await page.evaluate(() => F.lauf(0.05)); await bild('truppen-1-stehen');
  await page.evaluate(() => { const [x, y] = F.ort; F.blick(x - 0.5, y - 2.7, 4.2); F.lauf(0.05); }); await bild('truppen-2-nah');
  await page.evaluate(() => { const [x, y] = F.ort; F.blick(x + 1.9, y - 2.8, 4.2, Math.PI * 1.1); F.lauf(0.05); }); await bild('truppen-3-geschuetz');
  if (nur.includes('auswahl')) {
    const p = await page.evaluate(() => { document.head.querySelectorAll('style').forEach((s) => { if (s.textContent.includes('visibility:hidden!important')) s.disabled = true; }); const [x, y] = F.ort; F.blick(x, y - 2.4, 8); F.a[1].hp = 6; F.a[4].hp = 8; F.a[6].hp = 12; F.lauf(0.1); const V = window.__view, u = F.a[2], v = V.camera.position.clone().set(u.x, V.figuren.boden(u.x, u.y) + 0.3, u.y).project(V.camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; });
    await page.mouse.click(p[0], p[1]); await page.evaluate(() => F.lauf(0.3, 'letztes')); await bild('auswahl-1-angetippt');
    console.log('angetippt:', await page.evaluate(() => window.__ui.selUnits.map((u) => u.type + u.id).join()), p);
    await page.evaluate(() => { window.__ui.selectUnits(F.a.slice()); F.lauf(0.3, 'letztes'); }); await bild('auswahl-2-alle');
    await page.evaluate(() => { window.__ui.selectUnits([]); document.head.querySelectorAll('style').forEach((s) => { s.disabled = false; }); });
  }
  if (nur.includes('truppen')) {
    await page.evaluate(() => { const [x, y] = F.ort; for (const u of F.a) u.path = [[u.x, u.y + 1.4]]; F.blick(x, y - 1.8, 7); F.lauf(0.6, 'letztes'); }); await bild('truppen-4-gehen');
    await page.evaluate(() => { const [x, y] = F.ort; F.lauf(3, false); F.krieg(); F.c = []; for (let i = 0; i < 6; i++) F.c.push(F.soldat(i % 3 ? 'infanterie' : 'reiter', 1, x - 2.5 + i * 0.9, y + 3.6)); const alt = F.nachTick; F.nachTick = (G) => { alt(G); for (const u of [...F.a, ...F.c]) if (!F.tot?.includes(u)) u.hp = 20; }; const V = window.__view, m = V.fx.shot; F.schuesse = []; V.fx.shot = function (kind, fx, fy, tx, ty, hit, ab) { F.schuesse.push([kind, +window.__game().time.toFixed(2), !!ab]); return m.apply(this, arguments); }; F.blick(x + 0.3, y - 0.9, 5); });
    // genau die Bilder, in denen es blitzt
    let n = 0;
    for (let i = 0; i < 400 && n < 6; i++) { if (await page.evaluate(() => { const v = F.schuesse.filter((s) => s[0] !== 'schwert').length; F.lauf(1 / 30, false); return F.schuesse.filter((s) => s[0] !== 'schwert').length > v; })) { await page.evaluate(() => F.lauf(1 / 60)); await bild(`truppen-5-schuss${++n}`); await page.evaluate(() => F.lauf(0.12, 'letztes')); if (n < 3) await bild(`truppen-5-schuss${n}b`); } }
    console.log('Schüsse', JSON.stringify(await page.evaluate(() => F.schuesse.slice(0, 14))));
    await film('truppen-film', 9);
    for (let i = 0; i < 4; i++) { await page.evaluate((i) => { const g = window.__game(); if (!i) { F.tot = [F.a[0], F.a[4], F.a[5], F.c[0]]; for (const u of F.tot) { window.__view.onUnitDied(u); g.units = g.units.filter((q) => q !== u); } } F.lauf([0.3, 0.5, 0.9, 5][i], 'letztes'); }, i); await bild(`truppen-6-fallen${i + 1}`); }
  }
}
if (nur.includes('karren')) {
  await neu();
  console.log('karren', JSON.stringify(await page.evaluate(async () => {
    const g = window.__game(); F.betriebe = [];
    for (const t of ['jagdhuette', 'schaffarm', 'holzfaeller', 'getreidefarm', 'weberei', 'werkzeugschmiede', 'brennerei', 'steinbruch', 'haus']) { if (!window.__daten && !g.unlocked) break; g.unlocked.add(t); let b = null; try { let best = null, bv = 1e9; const c = g.center(F.k); for (let y = F.isl.y0; y <= F.isl.y1; y++) for (let x = F.isl.x0; x <= F.isl.x1; x++) { const d = Math.hypot(x - c[0], y - c[1]); if (d > 4 && d < bv && g.canPlace(t, x, y, 0).ok) { bv = d; best = [x, y]; } } if (best && g.place(t, ...best, 0)?.ok) b = g.buildings[g.buildings.length - 1]; } catch { b = null; } if (b) { const w = F.weg(b); if (t !== 'haus') F.betriebe.push([t, w, b]); } }
    F.nachTick = (G) => { const l = G.lagerOf(0, F.isl.id); for (const w of Object.keys(l)) l[w] = 20; for (const [, , b] of F.betriebe) b.stock = Math.max(b.stock, 4); };
    const c = g.center(F.k); F.blick(c[0], c[1], 10); await F.laden('karren', 'karrenzieher'); F.lauf(6, false); return F.betriebe.map(([t, w]) => t + (w ? '' : ' (kein Weg)'));
  })));
  const folge = (d) => page.evaluate((d) => { const g = window.__game(), C = window.__view.carts; const l = g.carts.map((c) => [c, C.wo(c.id)]).filter(([c, w]) => w && (F.voll === undefined || (c.n > 0) === F.voll) && (!F.ware || c.g === F.ware)); const [c, w] = l.find(([c]) => c.id === F.cid) ?? l[0] ?? []; if (c) { F.cid = c.id; F.blick(w.x, w.z, d); } return c ? [c.id, c.g, c.n, c.state] : null; }, d);
  let n = 0;
  for (const voll of [false, true]) { await page.evaluate((v) => { F.voll = v; F.cid = 0; }, voll); for (let i = 0; i < 300; i++) { if (await folge(4)) break; await page.evaluate(() => F.lauf(0.2, false)); } await page.evaluate(() => F.lauf(0.4, false)); const w = await folge(4); await page.evaluate(() => F.lauf(0.034)); console.log(JSON.stringify(w)); await bild(`karren-${++n}-${voll ? 'voll' : 'leer'}`); }
  // jede Art Ladung
  const gesehen = new Set();
  for (let i = 0; i < 500 && gesehen.size < 9; i++) { const w = await page.evaluate((da) => { F.lauf(0.25, false); const g = window.__game(), C = window.__view.carts, c = g.carts.find((q) => { const o = C.wo(q.id); return o?.g && !da.includes(o.g); }); if (!c) return null; const o = C.wo(c.id); F.blick(o.x, o.z, 3.6, o.dreh + 2.2); F.lauf(0.034); return C.wo(c.id)?.g ?? null; }, [...gesehen]); if (w) { gesehen.add(w); await bild(`karren-ladung-${w}`); } }
  // Steine: hier gibt es keinen Steinbruch, deshalb die Ware umtauschen
  if (!gesehen.has('stein')) for (let i = 0; i < 200; i++) { const w = await page.evaluate(() => { const g = window.__game(), C = window.__view.carts; for (const c of g.carts) if (c.n > 0) c.g = 'stein'; F.lauf(0.25, false); const c = g.carts.find((q) => C.wo(q.id)?.g === 'stein'); if (!c) return false; const o = C.wo(c.id); F.blick(o.x, o.z, 3.6, o.dreh + 2.2); F.lauf(0.034); return true; }); if (w) { gesehen.add('stein'); await bild('karren-ladung-stein'); break; } }
  console.log('Ladungen', [...gesehen].join());
  await page.evaluate(() => { F.voll = undefined; F.cid = 0; const c = window.__game().center(F.k); F.blick(c[0], c[1], 9); F.lauf(0.034); }); await bild('karren-kontor');
  await film('karren-film', 12, () => { const g = window.__game(), C = window.__view.carts, mein = (q) => C.wo(q.id) && g.byId.get(q.home)?.owner === 0, c = g.carts.find((q) => q.id === F.cid && mein(q)) ?? g.carts.find((q) => mein(q) && q.path.length > 3) ?? g.carts.find(mein); if (!c) return; F.cid = c.id; const w = C.wo(c.id), r = window.__view.rig; r.tx += (w.x - r.tx) * 0.15; r.tz += (w.z - r.tz) * 0.15; r.dist = 5; });
}
if (nur.includes('jagd')) {
  await neu();
  console.log('jagd', JSON.stringify(await page.evaluate(async () => {
    const g = window.__game(), L = window.__view.life; let best = null, bv = -1e9;
    const c0 = g.center(F.k); F.blick(c0[0], c0[1], 30); await F.laden('hirsch', 'hirschkuh', 'jaeger'); F.lauf(1, false); await F.warte();
    for (let y = F.isl.y0; y <= F.isl.y1; y++) for (let x = F.isl.x0; x <= F.isl.x1; x++) { if (!g.canPlace('jagdhuette', x, y, 0).ok) continue; const h = L.herds.map((h) => Math.hypot(h.x - x - 1, h.z - y - 1)).sort((a, b) => a - b); let wiese = 0; for (let j = -4; j <= 5; j++) for (let i = -4; i <= 5; i++) if (g.inMap(x + i, y + j) && g.tiles[g.idx(x + i, y + j)] !== 3 && g.tiles[g.idx(x + i, y + j)] !== 0) wiese++; const v = -Math.abs((h[0] ?? 99) - 5) * 0.6 + ((h[1] ?? 99) < 9 ? 1 : 0) + wiese * 0.12; if (v > bv) { bv = v; best = [x, y]; } }
    g.place('jagdhuette', ...best, 0); F.b = g.buildings[g.buildings.length - 1]; F.nachTick(g); F.blick(best[0] + 1, best[1] + 1, 12); F.lauf(0.5, false); await F.warte(); F.lauf(0.5, false); return [best, bv, F.b.status];
  })));
  await page.evaluate(() => F.lauf(0.034)); await bild('jagd-0');
  const t0 = new Set();
  for (let i = 0; i < 900 && t0.size < 7; i++) {
    const w = await page.evaluate(() => { F.lauf(0.1, false); const a = window.__view.life.jaeger.wo(F.b.id); return a?.tun === 'zurueck' && !a.traegt ? 'leer' : a?.tun; });
    if (!w || w === 'heim' || t0.has(w)) continue;
    t0.add(w);
    for (const [j, s] of (w === 'schuss' ? [0.8, 0.5, 0.4, 0.4, 0.5, 0.7] : [0.8, 0.6]).entries()) { await page.evaluate((s) => { F.lauf(s, false); const a = window.__view.life.jaeger.wo(F.b.id); F.blick(a.x, a.z, 5.5); F.lauf(0.034); }, s); await bild(`jagd-${t0.size}-${w}${j + 1}`); }
  }
  console.log('Jäger', [...t0].join());
  for (let i = 0; i < 600; i++) if (await page.evaluate(() => { F.lauf(0.2, false); const a = window.__view.life.jaeger.wo(F.b.id); return a && a.tun === 'hin'; })) break;
  if ('film' in opt) await page.evaluate(() => { for (let i = 0; i < 1200; i++) { F.lauf(0.1, false); const a = window.__view.life.jaeger.wo(F.b.id); if (a?.tun === 'hin' && a.ziel) { F.blick((a.x + a.ziel.x) / 2, (a.z + a.ziel.z) / 2, 6); break; } } });
  await film('jagd-film', 20, () => { const w = window.__view.life.jaeger.wo(F.b.id), r = window.__view.rig; if (w && w.tun !== 'heim') { const q = w.ziel && w.tun !== 'zurueck' ? [(w.x + w.ziel.x) / 2, (w.z + w.ziel.z) / 2] : [w.x, w.z]; r.tx += (q[0] - r.tx) * 0.06; r.tz += (q[1] - r.tz) * 0.06; } });
}
if (nur.includes('fischer')) {
  await neu();
  console.log('fischer', JSON.stringify(await page.evaluate(async () => { const g = window.__game(); g.unlocked.add('fischer'); const b = F.b = F.setze('fischer', 1)[0]; F.blick(b.x + 1, b.y + 1, 9); await F.laden('fischer', 'fischerboot'); F.lauf(0.5, false); return [b.x, b.y, window.__view.life.fischer.wo(b.id)]; })));
  await page.evaluate(() => F.lauf(0.034)); await bild('fischer-0');
  let n = 0, zuletzt = '';
  for (let i = 0; i < 500 && n < 12; i++) { const w = await page.evaluate(() => { F.lauf(1.1, false); const a = window.__view.life.fischer.wo(F.b.id); if (a) F.blick(a.x, a.z, 4.6); F.lauf(0.034); return a?.tun; }); if (w !== 'fischen' && w === zuletzt && i % 5) continue; zuletzt = w; await bild(`fischer-${++n}-${w}`); }
  await film('fischer-film', 16, () => { const w = window.__view.life.fischer.wo(F.b.id), r = window.__view.rig; if (w) { r.tx = w.x; r.tz = w.z; } r.dist = 5; });
}
if (nur.includes('schweine')) {
  await neu();
  console.log('schweine', JSON.stringify(await page.evaluate(async () => { const b = F.b = F.setze('schweinezucht', 1)[0]; F.blick(b.x + 1.5, b.y + 1.5, 8); await F.laden('schwein'); F.lauf(3, false); return [b.x, b.y]; })));
  for (let i = 0; i < 5; i++) { await page.evaluate((i) => { const b = F.b, t = window.__view.life.weide.tiere(b.id)[i]; if (i && t) F.blick(t.x, t.z, 4.2, Math.PI * (0.25 + i * 0.4)); F.lauf(i ? 7 : 0.1, 'letztes'); }, i); await bild(`schweine-${i + 1}`); }
  await film('schweine-film', 12, () => { const r = window.__view.rig, T = window.__view.life.weide.tiere(F.b.id); if (!T.length) return; const x = T.reduce((s, t) => s + t.x, 0) / T.length, z = T.reduce((s, t) => s + t.z, 0) / T.length; r.tx = x; r.tz = z; r.dist = 5; });
}
if (nur.includes('messen')) {
  await neu();
  aus.messung = await page.evaluate(async () => {
    const g = window.__game(), V = window.__view, res = {};
    // ein volles Bild: 200 Soldaten aller Waffen, 60 Karren, Herden, Betriebe mit Leuten
    for (const t of ['fischer', 'schweinezucht', 'jagdhuette']) g.unlocked.add(t);
    const hf = F.setze('holzfaeller', 8, 5), sf = F.setze('schaffarm', 8, 4), sz = F.setze('schweinezucht', 6, 4), jh = F.setze('jagdhuette', 6, 4), fi = F.setze('fischer', 4, 4);
    const [cx, cy] = g.center(F.k), frei = (x, y) => { const k = g.idx(Math.floor(x), Math.floor(y)); return g.inMap(Math.floor(x), Math.floor(y)) && g.tiles[k] !== 0 && !g.occ[k] && g.tiles[k] !== 4; };
    let id = 800000, n = 0; const waffen = ['infanterie', 'musketier', 'infanterie', 'reiter', 'musketier', 'infanterie', 'kanonier', 'musketier', 'infanterie', 'reiter'], zahl = {};
    for (let r = 2; r < 60 && n < 200; r++) for (let a = 0; a < r * 7 && n < 200; a++) { const x = cx + Math.cos((a / (r * 7)) * 6.283) * r * 0.8, y = cy + Math.sin((a / (r * 7)) * 6.283) * r * 0.8; if (!frei(x, y)) continue; const type = waffen[n % 10]; zahl[type] = (zahl[type] ?? 0) + 1; g.units.push({ id: id++, type, owner: n % 2, x, y, dir: a, hp: 20, path: [], cd: 0 }); n++; }
    // Rundkurse auf freiem Boden rings ums Kontor, auf jedem mehrere Karren mit wechselnder Ladung
    const waren = ['holz', 'stein', 'getreide', 'alkohol', 'werkzeug', null], kurse = [], fahrer = [];
    for (let r = 1; r < 30 && kurse.length < 20; r++) for (let a = 0; a < 16 && kurse.length < 20; a++) { const x = Math.round(cx + Math.cos(a * 0.393) * r * 2.2), y = Math.round(cy + Math.sin(a * 0.393) * r * 2.2), P = [[0, 0], [1, 0], [2, 0], [2, 1], [2, 2], [1, 2], [0, 2], [0, 1]].map(([i, j]) => [x + i + 0.5, y + j + 0.5]); if (P.every(([i, j]) => frei(i, j)) && kurse.every((k) => Math.hypot(k[0][0] - x - 0.5, k[0][1] - y - 0.5) > 1.5)) kurse.push(P); }
    g.carts.length = 0;
    for (let i = 0; i < 60; i++) { const K = kurse[i % kurse.length], j = ((i / kurse.length) | 0) * 3 % 8, c = { id: 700000 + i, home: F.k.id, x: K[j][0], y: K[j][1], path: [], state: 'zurueck', target: 0, g: waren[i % 6], n: waren[i % 6] ? 4 : 0 }; g.carts.push(c); fahrer.push([c, K, j]); }
    F.blick(cx, cy, 14); await F.laden('soldat', 'arbeiter', 'schaf', ...(V.figuren && F.neuArten !== false ? ['musketier', 'reiter', 'pferd', 'kanonier', 'kanone', 'karren', 'karrenzieher', 'schwein'] : []));
    // die Hälfte marschiert im Kreis
    const lauf = g.units.filter((_, i) => i % 2); let t = 0;
    F.nachTick = (G) => { for (const b of G.buildings) { G.linked.add(b.id); G.inReach.add(b.id); if (b.owner === 0) b.stock = 0; } t += 0.25; for (const f of fahrer) { const [c, K] = f; c.state = 'zurueck'; c.g = waren[c.id % 6]; c.n = c.g ? 4 : 0; if (c.path.length < 2) for (let q = 1; q <= 8; q++) c.path.push(K[(f[2] = (f[2] + 1) % 8)].slice()); } };
    F.nachTick(g);
    const gl = V.renderer.getContext(), px = new Uint8Array(4), med = (a) => [...a].sort((p, q) => p - q)[a.length >> 1];
    res.figuren = { soldaten: zahl, laufend: lauf.length, karren: fahrer.length, kurse: kurse.length, holzfaeller: hf.length, schaffarmen: sf.length, schweinezuchten: sz.length, jagdhuetten: jh.length, fischer: fi.length };
    F.lauf(12, false);
    const grp = V.figuren ? [V.figuren.group] : []; const alt = [V.units.group, V.life.group, V.carts.group];
    for (const d of [8, 14, 30, 60]) {
      F.blick(cx, cy, d); F.lauf(0.2, false);
      const ms = (wie) => { const js = [], ges = []; for (let i = 0; i < 9; i++) { for (const u of lauf) { u.x += Math.sin(u.dir) * 0.02; u.y += Math.cos(u.dir) * 0.02; } V.renderer.info.autoReset = false; V.renderer.info.reset(); // Schatten mitzählen
        const a = performance.now(); F.lauf(1 / 60, true, 1 / 60); const b = performance.now(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); js.push(b - a); ges.push(performance.now() - a); } const i = V.renderer.info.render; return { aufrufe: i.calls, dreiecke: i.triangles, jsMs: +med(js).toFixed(1), bildMs: +med(ges).toFixed(1) }; };
      const mit = ms(); const sicht = V.figuren ? { ...V.figuren.gezeigt } : null;
      // dieselbe Ansicht ohne Figuren: der Unterschied ist ihr Preis
      for (const o of [...grp, ...alt]) o.visible = false; const ohne = ms(); for (const o of [...grp, ...alt]) o.visible = true;
      res['abstand' + d] = { mit, ohne, figurenPreis: { aufrufe: mit.aufrufe - ohne.aufrufe, dreiecke: mit.dreiecke - ohne.dreiecke, bildMs: +(mit.bildMs - ohne.bildMs).toFixed(1) }, sicht };
    }
    const cam = { x: cx, z: cy, dist: 14 }; let a = performance.now();
    for (let i = 0; i < 200; i++) { if (V.figuren) V.figuren.beginn(0.016, 0.016); V.life.update(500 + i * 0.016, cam); V.units.update(500 + i * 0.016, cam); V.carts.update(500 + i * 0.016); if (V.figuren) V.figuren.ende(V.camera); }
    res.rechnenJeBildMs = +((performance.now() - a) / 200).toFixed(3);
    res.speicher = V.figuren ? V.figuren.stand() : null;
    return res;
  });
  console.log(JSON.stringify(aus.messung, null, 1));
  await bild('messen');
}
aus.fehler = [...new Set(fehler)]; aus.warnungen = [...new Set(warn)];
console.log('Fehler:', aus.fehler, 'Warnungen:', aus.warnungen.slice(0, 8));
writeFileSync(join(ziel, 'werte.json'), JSON.stringify(aus, null, 1));
await browser.close(); server.close();
