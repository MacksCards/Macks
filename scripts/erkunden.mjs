// Inseln erkunden im Browser (Regel 17): Inselkarte beim Anfahren und Antippen (Strand), nur einmal je Insel,
// gewähltes Schiff fährt statt Karte, Weltkarte und „Hinschauen“ mit demselben Inhalt; Fotos der Zeichen am Berg.
// Aufruf (nach npx vite build):  node scripts/erkunden.mjs [html=dist/index.html] [präfix=shots/erkunden] [port=4177]
// Erwartung: „FEHLER: keine“ und „Alle Prüfungen bestanden“.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [htmlPath = 'dist/index.html', pre = 'shots/erkunden', portS = '4177'] = process.argv.slice(2);
const html = readFileSync(htmlPath);
const port = Number(portS);
const server = createServer((req, res) => { if (req.url.includes('manifest')) { res.writeHead(200, { 'content-type': 'application/json' }); res.end('{}'); return; } res.writeHead(200, { 'content-type': 'text/html' }); res.end(html); }).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const errs = [];
let fails = 0;
const check = (name, ok, info = '') => { if (!ok) fails++; console.log(`${ok ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`); };
for (const [w, h] of [[852, 393], [667, 375]]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  page.setDefaultTimeout(240000);
  page.on('pageerror', (e) => errs.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/ERR_|fonts/.test(m.text())) errs.push(m.text()); });
  await page.route('**/fonts.g*apis.com/**', (r) => r.abort());
  await page.route('**/fonts.gstatic.com/**', (r) => r.abort());
  await page.goto(`http://localhost:${port}/`);
  await page.waitForFunction(() => window.__game && window.__view && window.__ui, null, { timeout: 120000 });
  await page.evaluate(async () => {
    const G = window.__game(); const ng = G.constructor.create(20261113, 3); window.__ui.onNewGame(ng);
    await new Promise((r) => { const t0 = performance.now(); const f = () => (!window.__view.preparing || performance.now() - t0 > 60000) ? r() : setTimeout(f, 50); f(); });
    window.__ui.closeModal?.(); window.__ui.paused = true;
  });
  // 1) Anfahren: Schiff wenige Felder vor die Heimatküste setzen, ein paar Spielschritte
  const an = await page.evaluate(() => {
    const g = window.__game(), ui = window.__ui, v = window.__view;
    const home = g.islands.find((i) => i.heimat);
    const ship = g.myShips()[0];
    const c = g.homeCoast();
    // Wasserfeld 5–6 Felder vor der Küste
    let best = null, bd = 1e9;
    for (let y = c[1] - 8; y <= c[1] + 8; y++) for (let x = c[0] - 8; x <= c[0] + 8; x++) {
      if (!g.inMap(x, y) || !g.isWater(g.idx(x, y))) continue;
      const d = Math.abs(Math.hypot(x - c[0], y - c[1]) - 5.5);
      if (d < bd) { bd = d; best = [x, y]; }
    }
    ship.x = best[0] + 0.5; ship.y = best[1] + 0.5; ship.path = [];
    const before = document.getElementById('inselkarte').classList.contains('hidden');
    for (let i = 0; i < 6; i++) g.tick(0.25);
    ui.updateHud();
    v.rig.tx = ship.x; v.rig.tz = ship.y - 2; v.rig.dist = 30; v.updateCamera();
    const box = document.getElementById('inselkarte');
    return { name: home.name, vorherVersteckt: before, sichtbar: !box.classList.contains('hidden'), text: box.textContent.slice(0, 160) };
  });
  check(`${w}: Inselkarte beim Anfahren erscheint`, an.vorherVersteckt && an.sichtbar && an.text.includes(an.name), JSON.stringify(an));
  await page.waitForTimeout(900);
  await page.screenshot({ path: `${pre}-${w}-anfahren.png` });
  // Pfeil „Unerkundet“ und Inselkarte dürfen sich nicht überdecken
  const lap = (a, b) => a && b && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const rects = () => page.evaluate(() => {
    const r = (id) => { const e = document.getElementById(id); if (!e || e.classList.contains('hidden') || !e.offsetParent && getComputedStyle(e).position !== 'fixed') return null; const b = e.getBoundingClientRect(); return b.width ? { left: b.left, right: b.right, top: b.top, bottom: b.bottom } : null; };
    const k = document.getElementById('inselkarte');
    return { arrow: r('exploreArrow'), karte: r('inselkarte'), eng: k.classList.contains('eng'), h: Math.round(k.offsetHeight), b: Math.round(k.offsetWidth) };
  });
  const r1 = await rects();
  check(`${w}: Inselkarte und Pfeil „Unerkundet“ überdecken sich nicht`, !lap(r1.arrow, r1.karte), JSON.stringify(r1));
  // mit gewähltem Schiff (Schiffsfenster rechts): Karte links daneben, kompakt, wieder ohne Überdeckung
  const r2 = await page.evaluate(() => {
    const g = window.__game(), ui = window.__ui;
    ui.selectShip(g.myShips()[0]);
    ui.inselkarte.show(g.islands.find((i) => i.heimat).id);
    return null;
  });
  void r2;
  await page.waitForTimeout(900);
  const r3 = await rects();
  const info = await page.evaluate(() => { const b = document.getElementById('info').getBoundingClientRect(); return { left: b.left }; });
  check(`${w}: mit Schiffsfenster: Karte links davon, nicht höher als 150 px, kein Überdecken des Pfeils`,
    r3.karte && r3.karte.right <= info.left && r3.h <= 150 && !lap(r3.arrow, r3.karte), JSON.stringify(r3));
  await page.screenshot({ path: `${pre}-${w}-schiff-gewaehlt.png` });
  await page.evaluate(() => { const ui = window.__ui; ui.inselkarte.hide(); ui.selectShip(null); });
  await page.waitForTimeout(400);
  // nur einmal je Insel: Karte schließen (Tipp darauf), weiter Spielschritte → bleibt zu
  const einmal = await page.evaluate(() => {
    const g = window.__game(), ui = window.__ui;
    document.getElementById('inselkarte').click();
    for (let i = 0; i < 8; i++) g.tick(0.25);
    ui.updateHud();
    return new Promise((r) => setTimeout(() => r(document.getElementById('inselkarte').classList.contains('hidden')), 400));
  });
  check(`${w}: Tipp schließt die Karte, sie kommt nicht wieder`, einmal);
  // Steuern stört nicht: Schiff gewählt, Tipp aufs Meer → Schiff fährt, Karte bleibt zu
  // 2) Antippen einer anderen entdeckten Insel (Strand) per Finger
  const tip = await page.evaluate(async () => {
    const g = window.__game(), v = window.__view, ui = window.__ui;
    g.seen.fill(1); v.onSeen(); v.flushChanges?.();
    const home = g.islands.find((i) => i.heimat);
    const other = [...g.islands].filter((i) => i !== home && !g.buildings.some((b) => b.island === i.id) && (i.gold || i.erz)).sort((a, b) => Math.hypot(a.cx - home.cx, a.cy - home.cy) - Math.hypot(b.cx - home.cx, b.cy - home.cy))[0];
    // Strandfeld der Insel
    let sand = null;
    for (let y = other.y0; y <= other.y1 && !sand; y++) for (let x = other.x0; x <= other.x1; x++) if (g.islandOf[g.idx(x, y)] === other.id && g.tiles[g.idx(x, y)] === 1) { sand = [x, y]; break; }
    v.rig.tx = sand[0] + 0.5; v.rig.tz = sand[1] + 0.5; v.rig.dist = 34; v.updateCamera();
    v.frame(performance.now() / 1000, 0);
    const V3 = v.camera.position.constructor;
    const p = new V3(sand[0] + 0.5, 0.3, sand[1] + 0.5).project(v.camera);
    const r = v.renderer.domElement.getBoundingClientRect();
    const x = r.left + (p.x + 1) / 2 * r.width, y = r.top + (1 - p.y) / 2 * r.height;
    const c = document.querySelector('#c');
    const shipBefore = g.myShips().map((s) => s.path.length).join(',');
    const nB = g.buildings.length;
    for (const type of ['pointerdown', 'pointerup']) c.dispatchEvent(new PointerEvent(type, { pointerId: 5, clientX: x, clientY: y, bubbles: true, pointerType: 'touch', isPrimary: true, button: 0 }));
    const box = document.getElementById('inselkarte');
    return { name: other.name, id: other.id, sichtbar: !box.classList.contains('hidden'), text: box.textContent.slice(0, 200), gebautNichts: g.buildings.length === nB, schiffeGleich: shipBefore === g.myShips().map((s) => s.path.length).join(','), x: Math.round(x), y: Math.round(y) };
  });
  check(`${w}: Antippen des Strands zeigt die Inselkarte`, tip.sichtbar && tip.text.includes(tip.name) && tip.gebautNichts && tip.schiffeGleich, JSON.stringify(tip));
  await page.waitForTimeout(900);
  await page.screenshot({ path: `${pre}-${w}-antippen.png` });
  // 3) Zeichen am Berg: Kamera auf den Berg der angetippten Insel
  const berg = await page.evaluate((id) => {
    const g = window.__game(), v = window.__view;
    document.getElementById('inselkarte').click();
    const il = g.islands[id];
    let bx = il.cx, by = il.cy, n = 0, sx = 0, sy = 0;
    for (let y = il.y0; y <= il.y1; y++) for (let x = il.x0; x <= il.x1; x++) if (g.islandOf[g.idx(x, y)] === id && g.tiles[g.idx(x, y)] === 4) { sx += x; sy += y; n++; }
    if (n) { bx = sx / n; by = sy / n; }
    v.rig.tx = bx; v.rig.tz = by + 4; v.rig.dist = 30; v.updateCamera();
    return { erz: il.erz, gold: il.gold, n };
  }, tip.id);
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${pre}-${w}-berg-nah.png` });
  await page.evaluate(() => { const v = window.__view; v.rig.dist = 55; v.updateCamera(); });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: `${pre}-${w}-berg-weit.png` });
  await page.evaluate(() => { const v = window.__view; v.rig.dist = 100; v.updateCamera(); });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: `${pre}-${w}-berg-ganzweit.png` });
  console.log(w, 'Berg', JSON.stringify(berg));
  // Gold: eine erkundete Insel mit Gold, Kamera auf ihren Berg
  const gold = await page.evaluate(async () => {
    const g = window.__game(), v = window.__view, ui = window.__ui;
    const il = g.islands.find((i) => i.gold > 0);
    if (!il) return null;
    ui.inselkarte.show(il.id); ui.inselkarte.hide();
    let sx = 0, sy = 0, n = 0;
    for (let y = il.y0; y <= il.y1; y++) for (let x = il.x0; x <= il.x1; x++) if (g.islandOf[g.idx(x, y)] === il.id && g.tiles[g.idx(x, y)] === 4) { sx += x; sy += y; n++; }
    v.rig.tx = sx / n; v.rig.tz = sy / n + 4; v.rig.dist = 28; v.updateCamera();
    return { name: il.name, erz: il.erz };
  });
  await page.waitForTimeout(1200);
  if (gold) await page.screenshot({ path: `${pre}-${w}-gold.png` });
  console.log(w, 'Gold', JSON.stringify(gold));
  // Erz oben abgebaut (nur die tiefe Erzmine fördert noch): blasses Schild, Karte nennt den Rest
  const tief = await page.evaluate((id) => {
    const g = window.__game(), v = window.__view, ui = window.__ui;
    const il = g.islands[id];
    il.erz = 0; il.erzDeep = 300;
    let sx = 0, sy = 0, n = 0;
    for (let y = il.y0; y <= il.y1; y++) for (let x = il.x0; x <= il.x1; x++) if (g.islandOf[g.idx(x, y)] === il.id && g.tiles[g.idx(x, y)] === 4) { sx += x; sy += y; n++; }
    v.rig.tx = sx / n; v.rig.tz = sy / n + 4; v.rig.dist = 45; v.updateCamera();
    ui.inselkarte.show(id);
    return document.getElementById('inselkarte').textContent;
  }, tip.id);
  check(`${w}: oben abgebautes Erz: Karte nennt „tief noch 300 t“`, /oben abgebaut, tief noch 300 t/.test(tief), tief.slice(-80));
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${pre}-${w}-erz-tief.png` });
  await page.evaluate(() => window.__ui.inselkarte.hide());
  // die Karte blendet eine Viertelsekunde lang aus
  await page.waitForFunction(() => document.getElementById('inselkarte').classList.contains('hidden'));
  // 4) Schiff gewählt: Tipp auf eine Insel steuert das Schiff, die Karte erscheint nicht (Steuern geht vor)
  const steuern = await page.evaluate(() => {
    const g = window.__game(), v = window.__view, ui = window.__ui;
    const ship = g.myShips()[0];
    ui.selectShip(ship);
    v.rig.tx = ship.x; v.rig.tz = ship.y; v.rig.dist = 30; v.updateCamera(); v.frame(performance.now() / 1000, 0);
    const V3 = v.camera.position.constructor;
    // ein Wasserfeld 6 Felder neben dem Schiff
    const p = new V3(ship.x + 6, 0.3, ship.y).project(v.camera);
    const r = v.renderer.domElement.getBoundingClientRect();
    const x = r.left + (p.x + 1) / 2 * r.width, y = r.top + (1 - p.y) / 2 * r.height;
    const c = document.querySelector('#c');
    for (const type of ['pointerdown', 'pointerup']) c.dispatchEvent(new PointerEvent(type, { pointerId: 6, clientX: x, clientY: y, bubbles: true, pointerType: 'touch', isPrimary: true, button: 0 }));
    return { faehrt: ship.path.length > 0 || !!ship.goal, karteZu: document.getElementById('inselkarte').classList.contains('hidden') };
  });
  check(`${w}: gewähltes Schiff fährt bei Tipp, keine Karte`, steuern.faehrt && steuern.karteZu, JSON.stringify(steuern));
  // 5) Weltkarte mit gewählter Insel (derselbe Inhalt wie die Inselkarte)
  const wk = await page.evaluate((id) => {
    const ui = window.__ui; ui.select(null); ui.openMap();
    const W = ui.windows; W.mapIsland = id; W.mapCard(); W.drawMap();
    return document.getElementById('wmCard').textContent;
  }, tip.id);
  check(`${w}: Weltkarte zeigt dieselbe Inselinfo`, /Im Berg/.test(wk) && /Hinschauen/.test(wk), wk.slice(0, 120));
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${pre}-${w}-weltkarte-insel.png` });
  // „Hinschauen“: Karte zu, Inselkarte unten
  const hin = await page.evaluate(() => { document.getElementById('wmLook').click(); return !document.getElementById('inselkarte').classList.contains('hidden'); });
  check(`${w}: „Hinschauen“ zeigt die Inselkarte unten`, hin);
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${pre}-${w}-hinschauen.png` });
  // 6) Pfeil „Unerkundet“ gegen das gewählte Schiff (mehrere Welten, Ablauf wie im Spiel): neues Spiel, Schiff wählen,
  //    zur Heimatküste schicken, bis die Inselkarte kommt. Solange sie offen ist, kein Pfeil; danach schneidet das
  //    Pfeil-Rechteck (mit Beschriftung) nie den Bildschirmbereich des Schiffs (Ring und Auswahl-Dreieck).
  for (const seed of [11, 202, 3003, 40004, 505, 6066]) {
    const res = await page.evaluate(async (seed) => {
      const G = window.__game(); const g = G.constructor.create(seed, 3); const ui = window.__ui, v = window.__view;
      ui.onNewGame(g); ui.closeModal?.(); ui.paused = true;
      const frame = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      const ship = g.myShips()[0];
      ui.selectShip(ship);
      const c = g.homeCoast();
      g.moveShip(ship, c[0] + 0.5, c[1] + 0.5);
      let karte = false;
      for (let i = 0; i < 2400 && !karte; i++) {
        g.tick(0.25);
        if (i % 4 === 0) { ui.updateHud(); karte = !document.getElementById('inselkarte').classList.contains('hidden'); }
      }
      ui.keepLeft(ship.x, ship.y);
      v.rig.tx = v.rig.tx; v.updateCamera();
      for (let i = 0; i < 6; i++) await frame();
      const rect = (id) => { const e = document.getElementById(id); if (!e || e.classList.contains('hidden')) return null; const b = e.getBoundingClientRect(); return { l: b.left - 22, r: b.right + 22, t: b.top, b: b.bottom + 18 }; };
      const shipRect = () => {
        const sh = v.ships.shown.find((x) => x.s.id === ship.id); if (!sh) return null;
        const rc = v.renderer.domElement.getBoundingClientRect(), V3 = v.camera.position.constructor;
        const sc = (y) => { const p = new V3(sh.x, y, sh.z).project(v.camera); return { x: rc.left + (p.x + 1) / 2 * rc.width, y: rc.top + (1 - p.y) / 2 * rc.height }; };
        const a = sc(0.3), b = sc(sh.top);
        return { l: Math.min(a.x, b.x) - 32, r: Math.max(a.x, b.x) + 32, t: Math.min(a.y, b.y) - 44, b: Math.max(a.y, b.y) + 28 };
      };
      const lap = (a, b) => !!a && !!b && a.l < b.r && b.l < a.r && a.t < b.b && b.t < a.b;
      const offen = { karte, pfeil: rect('exploreArrow') };
      ui.inselkarte.hide();
      for (let i = 0; i < 20; i++) await frame();
      const pf = rect('exploreArrow'), sr = shipRect();
      return { seed, karte, pfeilBeiKarte: !!offen.pfeil, ueberlapp: lap(pf, sr), pfeil: !!pf, schiff: !!sr };
    }, seed);
    check(`${w}: Welt ${seed}: kein Pfeil bei offener Inselkarte, danach nie über dem gewählten Schiff`, res.karte && !res.pfeilBeiKarte && !res.ueberlapp, JSON.stringify(res));
    await page.screenshot({ path: `${pre}-${w}-pfeil-${seed}.png` });
    // 7) Erz und Gold nach der echten Anfahrt (Berg meist noch im Nebel): Auf jeder erkundeten Insel wird bei jedem Zoom
    //    je Art genau ein deutlich sichtbares Zeichen gezeichnet – Schild am Berg oder Symbol in der Inselmitte
    const zeichen = await page.evaluate(async () => {
      const g = window.__game(), v = window.__view;
      const frame = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      const besucht = g.islands.filter((i) => g.serialize().ext.erkunden.includes(i.id));
      const alt = v.rig.dist, add = v.signs.add, falsch = []; let geprueft = 0, zuletzt = [];
      v.signs.add = function (x, y, z, key, paint, px, ox, oy, a) { zuletzt.push({ x, z, key, a: a ?? 1 }); return add.call(this, x, y, z, key, paint, px, ox, oy, a); };
      const begin = v.signs.begin; v.signs.begin = function () { zuletzt = []; return begin.call(this); };
      for (const dist of [8, 15, 20, 22, 30, 45, 58, 61.5, 62, 70, 110]) {
        v.rig.dist = dist; v.updateCamera(); v.invalidate?.(); await frame(); await frame();
        for (const il of besucht) for (const [art, da] of [['Erz', il.erz > 0 || il.erzDeep > 0 || il.erzEndlos], ['Gold', il.gold > 0]]) {
          const n = zuletzt.filter((s) => s.key.includes(art) && s.a >= 0.6 && s.x >= il.x0 && s.x <= il.x1 + 1 && s.z >= il.y0 && s.z <= il.y1 + 1).length;
          geprueft++;
          if (n !== (da ? 1 : 0)) falsch.push(`${il.name} ${art} bei ${dist}: ${n}`);
        }
      }
      v.signs.add = add; v.signs.begin = begin;
      v.rig.dist = 30; v.updateCamera(); v.invalidate?.(); await frame(); await frame();
      return { inseln: besucht.map((i) => i.name), geprueft, falsch: falsch.slice(0, 5), alt };
    });
    check(`${w}: Welt ${seed}: Erz und Gold auf der erkundeten Insel bei jedem Zoom genau einmal markiert`, zeichen.inseln.length > 0 && !zeichen.falsch.length, JSON.stringify(zeichen));
    await page.screenshot({ path: `${pre}-${w}-zeichen-${seed}.png` });
    // 8) Pfeil ganz nah herangezoomt: nie auf dem (dann über 200 px breiten) Schiff, Spitze immer zur Insel
    const nah = await page.evaluate(async () => {
      const g = window.__game(), v = window.__view, ui = window.__ui, ship = ui.selShip, hud = ui.hud;
      const warte = async (ms) => { const t0 = performance.now(); let n = 0; while (performance.now() - t0 < ms || n < 25) { await new Promise((r) => requestAnimationFrame(r)); n++; } };
      const V3 = v.camera.position.constructor, out = { lagen: 0, aufSchiff: 0, falscheSpitze: 0, versteckt: 0, aufSymbolen: 0 };
      if (!ship) return out;
      for (const [dist, dx, dz] of [[8, 0, 0], [8, 3, 1], [8, -3, -1], [8, 1, -2.5], [11, 2, 2], [30, 6, 0]]) {
        v.rig.dist = dist; v.rig.tx = ship.x + dx; v.rig.tz = ship.y + dz; v.updateCamera(); v.invalidate?.();
        await warte(1500);
        out.lagen++;
        const e = document.getElementById('exploreArrow');
        if (e.classList.contains('hidden') || !hud.arrowTo) { out.versteckt++; continue; }
        const b = e.getBoundingClientRect(), ax = (b.left + b.right) / 2, ay = (b.top + b.bottom) / 2, rc = v.renderer.domElement.getBoundingClientRect();
        const pr = (q) => { const p = q.project(v.camera); return { x: rc.left + (p.x + 1) / 2 * rc.width, y: rc.top + (1 - p.y) / 2 * rc.height, hinten: p.z > 1 }; };
        const mesh = v.ships.views.get(ship.id).mesh, pos = mesh.geometry.attributes.position;
        for (let k = 0; k < pos.count; k += 7) { const p = pr(new V3().fromBufferAttribute(pos, k).applyMatrix4(mesh.matrixWorld)); if (Math.hypot(p.x - ax, p.y - ay) < 22) { out.aufSchiff++; break; } }
        const z = pr(new V3(hud.arrowTo[0], 0, hud.arrowTo[1])), a = Number(/rotate\((.*)rad/.exec(e.querySelector('.ar').style.transform)?.[1]);
        if (!z.hinten && Math.abs(Math.sin((Math.atan2(z.y - ay, z.x - ax) - a) / 2)) > 0.1) out.falscheSpitze++;
      }
      // Kamera auf die Insel, auf die der Pfeil zeigt: er deckt ihre Symbole (Erz, Gold, Pflanzen) nicht zu
      const il = hud.arrowTo && g.islands.find((i) => i.cx === hud.arrowTo[0] && i.cy === hud.arrowTo[1]);
      if (il) {
        ui.selectShip(null); v.rig.dist = 30; v.rig.tx = il.cx; v.rig.tz = il.cy + 2; v.updateCamera(); v.invalidate?.();
        await warte(1500);
        const e = document.getElementById('exploreArrow'), row = v.mitteSyms.get(il.id);
        if (row && !e.classList.contains('hidden')) {
          const b = e.getBoundingClientRect(), rc = v.renderer.domElement.getBoundingClientRect(), p = new V3(il.cx + 0.5, 3.3, il.cy + 0.5).project(v.camera);
          const x = rc.left + (p.x + 1) / 2 * rc.width, y = rc.top + (1 - p.y) / 2 * rc.height;
          out.symbole = true;
          if (b.left < x + row.r && b.right > x + row.l && b.top < y + 19 && b.bottom + 16 > y - 19) out.aufSymbolen++;
        }
        // zurück zum Schiff (für das Bild)
        ui.selectShip(ship); v.rig.dist = 11; v.rig.tx = ship.x; v.rig.tz = ship.y; v.updateCamera(); v.invalidate?.();
        await warte(1500);
      }
      return out;
    });
    check(`${w}: Welt ${seed}: Pfeil nah herangezoomt nie auf dem Schiff, nie auf den Insel-Symbolen, Spitze zeigt zur Insel`, nah.lagen > 0 && !nah.aufSchiff && !nah.falscheSpitze && !nah.aufSymbolen, JSON.stringify(nah));
    if (seed === 11 || seed === 3003) await page.screenshot({ path: `${pre}-${w}-pfeil-nah-${seed}.png` });
  }
  await ctx.close();
}
console.log(errs.length ? 'FEHLER: ' + errs.slice(0, 5).join(' | ') : 'FEHLER: keine');
console.log(fails ? `${fails} Prüfung(en) fehlgeschlagen` : 'Alle Prüfungen bestanden');
await browser.close(); server.close();
if (fails || errs.length) process.exitCode = 1;
