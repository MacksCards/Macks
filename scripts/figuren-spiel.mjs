// Figuren mit Skelett im echten Spiel ansehen und messen (Holzfäller, Schafe, Schwertkämpfer).
//
//   node scripts/figuren-spiel.mjs <zielordner> [--dist=dist] [--nur=holz,schafe,kampf,wechsel,messen] [--dpr=2] [--port=5431]
//
// Bilder: holz-*.png (hinlaufen, hacken, heimtragen), schafe-*.png, kampf-*.png, wechsel-*.png (nahe und ferne Form im
// selben Augenblick), dazu werte.json mit Messwerten: 200 Figuren – Zeichenaufrufe, Dreiecke, Bildzeit, Speicher.
// Mit --dist=<alter Stand> misst dasselbe Skript die alten Figuren (zum Vergleich).
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const args = process.argv.slice(2);
const opt = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const ziel = resolve(args.find((a) => !a.startsWith('--')) ?? 'shots'), dist = resolve(opt.dist ?? 'dist');
const nur = (opt.nur ?? 'holz,schafe,kampf,wechsel,messen').split(','), dpr = Number(opt.dpr ?? 2), port = Number(opt.port ?? 5431);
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
  const st = document.createElement('style'); st.textContent = 'body>*:not(canvas):not(script){visibility:hidden!important} canvas{visibility:visible!important}'; document.head.append(st);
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
  const wann = async (p) => page.evaluate((p) => { const g = window.__game(), b = F.b; for (let n = 0; n < 1200; n++) { const a = g.ipProgress(b) / 12; F.lauf(1 / 30, false); const c = g.ipProgress(b) / 12; if (a <= p && c > p && b.loaded) break; } const l = window.__view.life.leute?.wo(b.id) ?? [], a = l.find((w) => w.ziel === b.target && w.tun !== 'heim') ?? l.find((w) => w.tun !== 'heim'); const [tx, tz] = [b.target % g.size + 0.5, Math.floor(b.target / g.size) + 0.5]; F.blick(a ? a.x : (b.x + 1 + tx) / 2, a ? a.z : (b.y + 1 + tz) / 2, 7); F.lauf(0.034, true); return { p: +(g.ipProgress(b) / 12).toFixed(3), a, tx, tz }; }, p);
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
if (nur.includes('messen')) {
  await neu();
  aus.messung = await page.evaluate(async () => {
    const g = window.__game(), V = window.__view, res = {};
    const hf = F.setze('holzfaeller', 12, 5), sf = F.setze('schaffarm', 8, 4);
    const [cx, cy] = g.center(F.k);
    let id = 800000, n = 0; const T = [];
    // 140 Schwertkämpfer rings ums Kontor auf freiem Land, dazu Schafe und Holzfäller: zusammen rund 200
    for (let r = 2; r < 40 && n < 140; r++) for (let a = 0; a < r * 7 && n < 140; a++) { const x = cx + Math.cos((a / (r * 7)) * 6.283) * r * 0.8, y = cy + Math.sin((a / (r * 7)) * 6.283) * r * 0.8, k = g.idx(Math.floor(x), Math.floor(y)); if (g.tiles[k] === 0 || g.occ[k] || g.tiles[k] === 4) continue; g.units.push({ id: id++, type: 'infanterie', owner: n % 2, x, y, dir: a, hp: 20, path: [], cd: 0 }); n++; }
    F.blick(cx, cy, 14); await F.laden('soldat', 'arbeiter', 'schaf');
    // die Hälfte marschiert im Kreis
    const lauf = g.units.filter((_, i) => i % 2); let t = 0;
    F.nachTick = (G) => { for (const b of G.buildings) { G.linked.add(b.id); G.inReach.add(b.id); if (b.owner === 0) b.stock = 0; } t += 0.25; };
    const gl = V.renderer.getContext(), px = new Uint8Array(4), med = (a) => [...a].sort((p, q) => p - q)[a.length >> 1];
    res.figuren = { soldaten: n, holzfaeller: hf.length, schaffarmen: sf.length, laufend: lauf.length };
    const grp = V.figuren ? [V.figuren.group] : []; const alt = [V.units.group, V.life.group];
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
    for (let i = 0; i < 200; i++) { if (V.figuren) V.figuren.beginn(0.016, 0.016); V.life.update(500 + i * 0.016, cam); V.units.update(500 + i * 0.016, cam); if (V.figuren) V.figuren.ende(V.camera); }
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
