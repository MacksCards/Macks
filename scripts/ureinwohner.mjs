// Ureinwohner im Browser (Paket S4), alles mit echten Tipps bei 852 × 393 und 667 × 375:
// Schalter im Neues-Spiel-Fenster, Entdecken (Meldung, Zeile auf der Inselkarte), Weltkarte, hinsegeln und tauschen,
// Hütte antippen, Warnung, Rückfrage vor dem Angriff, Folgen, Handelsroute mit Dorf.
// Aufruf (nach npx vite build):  PORT=4182 node scripts/ureinwohner.mjs [ordner=shots]
// Erwartung: „FEHLER: keine“ und „Alle Prüfungen bestanden“.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = process.argv[2] ?? 'shots';
const html = readFileSync(new URL('../dist/index.html', import.meta.url));
const port = Number(process.env.PORT ?? 4182);
const server = createServer((req, res) => { if (req.url.includes('manifest')) { res.writeHead(200, { 'content-type': 'application/json' }); res.end('{}'); return; } res.writeHead(200, { 'content-type': 'text/html' }); res.end(html); }).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const errs = [];
let fails = 0;
const check = (name, ok, info = '') => { if (!ok) fails++; console.log(`${ok ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`); };
for (const [w, h] of [[852, 393], [667, 375]]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  page.setDefaultTimeout(120000);
  page.on('pageerror', (e) => errs.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/ERR_|fonts/.test(m.text())) errs.push(m.text()); });
  await page.route('**/fonts.g*apis.com/**', (r) => r.abort());
  await page.route('**/fonts.gstatic.com/**', (r) => r.abort());
  const foto = (n) => page.screenshot({ path: `${dir}/ureinwohner-${w}-${n}.png` });
  const tipp = (sel) => page.locator(sel).first().tap();
  /** Kasten im Bild, Knöpfe mindestens 40 px hoch, nichts ragt seitlich heraus */
  const passt = (sel, knopf = 40) => page.evaluate(([s, min]) => {
    const b = document.querySelector(s); if (!b) return 'fehlt';
    const r = b.getBoundingClientRect();
    if (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1) return `ragt heraus ${JSON.stringify(r)}`;
    for (const e of b.querySelectorAll('button')) { const q = e.getBoundingClientRect(); if (q.width && (q.height < min || q.right > r.right + 1 || q.left < r.left - 1)) return `Knopf „${e.textContent}“ ${Math.round(q.width)}×${Math.round(q.height)}`; }
    const d = b.querySelector('.dbody') ?? b; if (d.scrollWidth > d.clientWidth + 1) return 'Inhalt zu breit';
    return '';
  }, [sel, knopf]);
  await page.goto(`http://localhost:${port}/`);
  await page.waitForFunction(() => window.__game && window.__view && window.__ui, null, { timeout: 120000 });
  // 1) Neues Spiel: Schalter „Ureinwohner“
  await page.evaluate(() => { window.__ui.closeModal(); window.__ui.settings.open(); });
  await page.locator('.seg[data-k="ureinwohner"]').scrollIntoViewIfNeeded();
  await foto('neues-spiel');
  check(`${w}: Schalter „Ureinwohner“ im Neues-Spiel-Fenster, anfangs an`, await page.evaluate(() => document.querySelector('.seg[data-k="ureinwohner"] .on')?.dataset.v === 'an'));
  await tipp('.seg[data-k="ureinwohner"] [data-v="aus"]');
  await tipp('#newGo');
  await page.waitForFunction(() => window.__game().time < 60 && document.querySelector('#modal').classList.contains('hidden'));
  check(`${w}: „Nein“ gilt: Spiel ohne Ureinwohner`, await page.evaluate(() => window.__game().opts.ureinwohner === false && !window.__game().players.some((p) => p.natives)));
  // 2) Spiel mit Dorf (vor dem Entdecken nichts zu sehen)
  await page.evaluate(async () => {
    const G = window.__game().constructor; const ng = G.create(3, 2); window.__ui.onNewGame(ng);
    await new Promise((r) => { const t0 = performance.now(); const f = () => (!window.__view.preparing || performance.now() - t0 > 90000) ? r() : setTimeout(f, 50); f(); });
    window.__ui.closeModal(); window.__ui.paused = true;
    const g = ng;
    window.__dorf = () => {
      const c = window.__game().buildings.find((b) => b.type === 'haeuptling');
      return { c, huts: window.__game().buildings.filter((b) => b.type === 'huette' && b.island === c.island) };
    };
    // Bildpunkt eines Gebäudes (Boden)
    window.__px = (b, s) => {
      const v = window.__view; v.updateCamera(); v.camera.updateMatrixWorld();
      const p = new v.camera.position.constructor(b.x + s / 2, 0.5, b.y + s / 2).project(v.camera), r = v.renderer.domElement.getBoundingClientRect();
      return [r.left + ((p.x + 1) / 2) * r.width, r.top + ((1 - p.y) / 2) * r.height];
    };
    window.__schau = (b, dist, dx = 0) => { const v = window.__view; window.__ui.input.stop(); v.rig.tx = b.x + 1 + dx; v.rig.tz = b.y + 1; v.rig.dist = dist; v.updateCamera(); };
    void g;
  });
  await page.evaluate(() => window.__schau(window.__dorf().c, 30));
  await page.waitForTimeout(700);
  let p = await page.evaluate(() => window.__px(window.__dorf().c, 2));
  await page.touchscreen.tap(p[0], p[1]);
  await page.waitForTimeout(500);
  await foto('nebel');
  check(`${w}: im Nebel verrät ein Tipp nichts`, await page.evaluate(() => document.querySelector('#modal').classList.contains('hidden') && document.querySelector('#info').classList.contains('hidden') && window.__ui.inselkarte.shown < 0));
  // 3) Anfahren
  const an = await page.evaluate(() => {
    const g = window.__game(), ui = window.__ui, { c } = window.__dorf(), s = g.myShips()[0];
    let best = null, bd = 1e9;
    for (let y = c.y - 9; y <= c.y + 10; y++) for (let x = c.x - 9; x <= c.x + 10; x++) {
      if (!g.inMap(x, y) || !g.isWater(g.idx(x, y))) continue;
      const d = Math.abs(Math.hypot(x - c.x, y - c.y) - 7.6); if (d < bd) { bd = d; best = [x + 0.5, y + 0.5]; }
    }
    s.x = best[0]; s.y = best[1]; s.path = [];
    g.reveal(s.x, s.y, 8);
    for (let i = 0; i < 12; i++) g.tick(0.25);
    window.__schau(c, 24);
    ui.updateHud();
    return { karte: document.getElementById('inselkarte').textContent, log: document.body.textContent.includes('leben Ureinwohner: das Dorf') };
  });
  await page.waitForTimeout(1200);
  await foto('entdeckt');
  check(`${w}: Meldung und Zeile auf der Inselkarte beim Anfahren`, an.log && /Hier leben Ureinwohner.*wünschen.*geben/.test(an.karte), an.karte.slice(-130));
  check(`${w}: Inselkarte passt ins Bild`, (await passt('#inselkarte', 0)) === '', await passt('#inselkarte', 0));
  await page.evaluate(() => window.__ui.inselkarte.hide());
  // 4) Weltkarte
  await page.evaluate(() => { window.__ui.openMap(); const u = window.__ui; u.windows.mapIsland = window.__dorf().c.island; u.windows.drawMap(); u.windows.mapCard(); });
  await page.waitForTimeout(400);
  await foto('weltkarte');
  check(`${w}: Weltkarte nennt das Dorf`, await page.evaluate(() => /Ureinwohner/.test(document.getElementById('wmCard').textContent)));
  await tipp('#wmX');
  // 5) Schiff wählen, Häuptlingshütte antippen: hinsegeln
  await page.evaluate(() => { const g = window.__game(), s = g.myShips()[0]; s.slots.forEach((x, i) => { x.g = [ 'stoff', 'alkohol' ][i] ?? null; x.n = [12, 7][i] ?? 0; }); window.__ui.selectShip(s); window.__ui.input.stop(); window.__schau(window.__dorf().c, 26, 3); });
  await page.waitForTimeout(700);
  p = await page.evaluate(() => window.__px(window.__dorf().c, 2));
  await page.touchscreen.tap(p[0], p[1]);
  await page.waitForTimeout(500);
  const kurs = await page.evaluate(() => { const g = window.__game(), s = g.myShips()[0]; const t = s.path.length; for (let i = 0; i < 400 && s.path.length; i++) g.tick(0.25); const { c } = window.__dorf(); window.__ui.updateHud(); return { t, d: Math.hypot(s.x - c.x - 1, s.y - c.y - 1) }; });
  check(`${w}: Tipp auf die Häuptlingshütte schickt das Schiff dorthin`, kurs.t > 0 && kurs.d <= 6.5, JSON.stringify(kurs));
  await page.waitForTimeout(900);
  await foto('schiff-am-dorf');
  check(`${w}: Schiffsfenster hat „Tauschen“`, await page.locator('#shipTausch').isVisible());
  await tipp('#shipTausch');
  await page.waitForTimeout(400);
  await foto('tausch');
  check(`${w}: „Tauschen“ ohne Wischen sichtbar`, await page.evaluate(() => { const b = document.querySelector('.box.natives .dbody').getBoundingClientRect(); return [...document.querySelectorAll('[data-nt]')].every((e) => e.getBoundingClientRect().bottom <= b.bottom + 1); }));
  check(`${w}: Tauschfenster passt, Knöpfe groß genug`, (await passt('.box.natives')) === '', await passt('.box.natives'));
  // Menge ändern und tauschen
  const vor = await page.evaluate(() => { const g = window.__game(), s = g.myShips()[0]; return [g.shipCargo(s, 'stoff'), g.money]; });
  const gewaehlt = () => page.evaluate(() => Number(/^(\d+)/.exec(document.querySelector('.namenge b').textContent)[1]));
  const n0 = await gewaehlt();
  await tipp('[data-nd="stoff:-5"]');
  const n1 = await gewaehlt();
  await tipp('[data-nd="stoff:5"]');
  const n2 = await gewaehlt();
  await tipp('[data-nd="stoff:-5"]');
  await tipp('[data-nt="stoff"]');
  await page.waitForTimeout(300);
  const nach = await page.evaluate(() => { const g = window.__game(), s = g.myShips()[0]; return [g.shipCargo(s, 'stoff'), g.money, s.slots.map((x) => `${x.n} ${x.g}`).join(', ')]; });
  check(`${w}: − und + ändern die Menge, „Tauschen“ tauscht genau so viel, ohne Taler`, n0 === 12 && n1 === 7 && n2 === 12 && vor[0] - nach[0] === 7 && vor[1] === nach[1], `${n0} → ${n1} → ${n2}; danach ${nach[2]}`);
  await foto('nach-tausch');
  await tipp('.box.natives .dx');
  // 6) zweiter Tipp mit gewähltem Schiff öffnet den Tausch
  await page.evaluate(() => { window.__schau(window.__dorf().c, 26, 3); });
  await page.waitForTimeout(500);
  p = await page.evaluate(() => window.__px(window.__dorf().c, 2));
  await page.touchscreen.tap(p[0], p[1]);
  await page.waitForTimeout(500);
  check(`${w}: liegt das Schiff dort, öffnet der Tipp auf die Hütte den Tausch`, await page.locator('.box.natives').isVisible());
  await tipp('.box.natives .dx');
  // 7) Hütte antippen
  await page.evaluate(() => { window.__ui.selectShip(null); window.__schau(window.__dorf().huts[0], 20); });
  await page.waitForTimeout(700);
  p = await page.evaluate(() => window.__px(window.__dorf().huts[0], 1));
  await page.touchscreen.tap(p[0], p[1]);
  await page.waitForTimeout(500);
  await foto('huette');
  check(`${w}: Tipp auf eine Hütte erklärt das Dorf`, /leben hier in Frieden/.test(await page.locator('#infoBody').textContent()));
  // 8) Häuptling ohne Schiff: ehrlicher Grund
  await page.evaluate(() => { const g = window.__game(), s = g.myShips()[0]; window.__ui.select(null); window.__ort = [s.x, s.y]; s.x += 14; window.__schau(window.__dorf().c, 22); });
  await page.waitForTimeout(600);
  p = await page.evaluate(() => window.__px(window.__dorf().c, 2));
  await page.touchscreen.tap(p[0], p[1]);
  await page.waitForTimeout(400);
  check(`${w}: ohne Schiff steht der Grund im Fenster`, /lege mit einem Schiff/i.test(await page.locator('.box.natives').textContent()));
  await foto('ohne-schiff');
  await tipp('.box.natives .dx');
  // 9) Handelsroute mit Dorf
  await page.evaluate(() => {
    const g = window.__game(), ui = window.__ui, home = g.islands.find((i) => i.heimat);
    for (let y = home.y0; y <= home.y1; y++) for (let x = home.x0; x <= home.x1; x++) g.seen[g.idx(x, y)] = 1;
    such: for (let y = home.y0; y <= home.y1; y++) for (let x = home.x0; x <= home.x1; x++) if (g.canPlace('kontor', x, y, 0, true).ok) { g.placeNeutral('kontor', x, y, 0); break such; }
    [g.myShips()[0].x, g.myShips()[0].y] = window.__ort;
    for (let i = 0; i < 4; i++) g.tick(0.25);
    ui.selectShip(g.myShips()[0]);
  });
  await page.waitForTimeout(500);
  await tipp('[data-rfold]');
  await tipp('#rNew');
  await page.waitForTimeout(400);
  await tipp('[data-r-tausch$=":stoff"]');
  await page.waitForTimeout(300);
  await foto('route');
  const rt = await page.evaluate(() => document.querySelector('.troute').textContent);
  check(`${w}: Routen-Editor kennt das Dorf`, /🪶 Dorf/.test(rt) && /tauschen bis/.test(rt), (await passt('.box.troute')));
  await tipp('#trGo');
  await page.waitForTimeout(300);
  check(`${w}: Route mit Dorf fährt`, await page.evaluate(() => { const g = window.__game(); for (let i = 0; i < 8; i++) g.tick(0.25); return g.myShips()[0].path.length > 0; }));
  // 10) Soldaten: Warnung, Rückfrage, Folgen
  await page.evaluate(() => {
    const g = window.__game(), ui = window.__ui, { huts, c } = window.__dorf();
    ui.selectShip(null);
    const m = [huts, c].flat().reduce((a, b) => [a[0] + b.x, a[1] + b.y], [0, 0]).map((v) => v / (huts.length + 1));
    window.__soldaten = [0, 1, 2].map((i) => { const u = { id: g.nextId++, type: 'infanterie', owner: 0, x: m[0] + i * 0.7, y: m[1], dir: 0, hp: 60, path: [], cd: 0 }; g.units.push(u); return u; });
    for (let i = 0; i < 12; i++) g.tick(0.25);
    ui.updateHud();
    ui.selectUnits(window.__soldaten);
    window.__schau(huts[0], 22);
  });
  await page.waitForTimeout(900);
  await foto('soldaten');
  check(`${w}: Warnung, wenn Soldaten im Dorf stehen`, await page.evaluate(() => document.body.textContent.includes('Deine Soldaten stehen im Dorf')));
  const warn = await page.evaluate(() => {
    const t = [...document.querySelectorAll('.ltoast')].find((e) => e.textContent.includes('Nicht angreifen')), x = t?.querySelector('.tx');
    if (!x) return 'fehlt';
    const r = t.getBoundingClientRect(), voll = x.scrollHeight <= x.clientHeight + 1 && x.scrollWidth <= x.clientWidth + 1;
    if (!voll) return `abgeschnitten (${x.clientHeight} von ${x.scrollHeight})`;
    if (r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight) return 'ragt heraus';
    const o = document.elementFromPoint(r.left + r.width / 2, r.top + 6); return t.contains(o) ? '' : `verdeckt von ${o?.className}`;
  });
  check(`${w}: die Warnung ist auch neben dem Soldatenfenster ganz zu lesen`, warn === '', warn);
  p = await page.evaluate(() => window.__px(window.__dorf().huts[0], 1));
  await page.touchscreen.tap(p[0], p[1]);
  await page.waitForTimeout(400);
  await foto('rueckfrage');
  const frage = await page.locator('.box.ask').textContent();
  check(`${w}: Rückfrage nennt die Folgen`, /handelt je wieder/.test(frage) && /Fluch/.test(frage) && /Gold/.test(frage) === (await page.evaluate(() => window.__game().islands[window.__dorf().c.island].gold > 0)));
  check(`${w}: Rückfrage passt ins Bild`, (await passt('.box.ask')) === '', await passt('.box.ask'));
  await tipp('#askNo');
  check(`${w}: „Abbrechen“ ändert nichts`, await page.evaluate(() => window.__soldaten.every((u) => u.target === undefined)));
  await page.touchscreen.tap(p[0], p[1]);
  await page.waitForTimeout(300);
  await tipp('#askYes');
  await page.evaluate(() => { const g = window.__game(); for (let i = 0; i < 160; i++) g.tick(0.25); window.__ui.updateHud(); window.__ui.select(null); window.__ui.natives.open(window.__dorf().c); });
  await page.waitForTimeout(500);
  await foto('verfeindet');
  check(`${w}: die Warnung verschwindet, wenn sie nicht mehr gilt`, await page.evaluate(() => !document.querySelector('#logToasts')?.textContent.includes('Nicht angreifen')));
  check(`${w}: nach dem Angriff kein Handel mehr`, /nie wieder/.test(await page.locator('.box.natives').textContent()));
  await tipp('.box.natives .dx');
  // 10b) zweites, noch friedliches Dorf: ein Tipp auf eine Hütte fragt wieder; danach beim selben Dorf nicht mehr
  p = await page.evaluate(() => {
    const g = window.__game(), ui = window.__ui, { c } = window.__dorf(), c2 = g.buildings.find((b) => b.type === 'haeuptling' && b !== c);
    if (!c2) return null;
    window.__c2 = c2; g.islands[c2.island].gold = Math.max(1, g.islands[c2.island].gold); g.seen.fill(1);
    const huts = g.buildings.filter((b) => b.type === 'huette' && b.island === c2.island);
    const m = huts.reduce((a, b) => [a[0] + b.x / huts.length, a[1] + b.y / huts.length], [0.5, 0.5]);
    window.__m = m;
    window.__alt = window.__soldaten.map((u) => [u.x, u.y]);
    window.__soldaten.forEach((u, i) => { u.x = m[0] + i * 0.7; u.y = m[1]; u.path = []; u.target = undefined; u.goal = undefined; u.hp = 60; });
    ui.selectUnits(window.__soldaten); window.__schau({ x: m[0] + 3, y: m[1] }, 24);
    window.__frei = () => { for (const h of huts) { if (!g.byId.has(h.id)) continue; const q = window.__px(h, 1), t = window.__view.pick(q[0], q[1], true), e = document.elementFromPoint(q[0], q[1]); if (e?.id === 'c' && t && t[0] === h.x && t[1] === h.y) return q; } return null; };
    return window.__frei();
  });
  await page.waitForTimeout(900);
  // Auf langsamem Rechner schiebt sich manchmal eine Meldung unter den Tipp, dann schaut die Kamera an deren Ort: zurück, noch einmal
  for (let i = 0; i < 6 && !(await page.locator('.box.ask').count()); i++) {
    p = await page.evaluate(() => window.__frei());
    if (p) await page.touchscreen.tap(p[0], p[1]);
    await page.waitForTimeout(800);
    if (!(await page.locator('.box.ask').count())) await page.evaluate(() => { window.__ui.selectUnits(window.__soldaten); window.__schau({ x: window.__m[0] + 3, y: window.__m[1] }, 24); });
    await page.waitForTimeout(200);
  }
  await foto('zweites-dorf');
  const frage2 = await page.evaluate(() => document.querySelector('.box.ask')?.textContent ?? '');
  check(`${w}: zweites Dorf mit Gold: Rückfrage nennt das Gold, niemand greift vorher an`, /versiegt das Gold/.test(frage2) && !/Fluch/.test(frage2) && await page.evaluate(() => window.__soldaten.every((u) => u.target === undefined)), frage2.replace(/\s+/g, ' ').trim());
  check(`${w}: die zweite Rückfrage passt ins Bild`, (await passt('.box.ask')) === '', await passt('.box.ask'));
  await tipp('#askYes');
  await page.evaluate(() => { const g = window.__game(); for (let i = 0; i < 160; i++) g.tick(0.25); window.__ui.updateHud(); });
  await page.waitForTimeout(400);
  // zurück auf den Platz: ein Soldat direkt an der Hütte bekäme sonst den Tipp ab
  p = await page.evaluate(() => { const ui = window.__ui; window.__soldaten.forEach((u, i) => { u.x = window.__m[0] + i * 0.7; u.y = window.__m[1]; u.target = undefined; u.goal = undefined; u.path = []; }); ui.inselkarte.hide(); ui.selectUnits(window.__soldaten); window.__schau({ x: window.__m[0] + 3, y: window.__m[1] }, 24); return window.__frei(); });
  const vorTipp = await page.evaluate(() => window.__soldaten.map((u) => u.target ?? '-').join());
  await page.waitForTimeout(700);
  await page.touchscreen.tap(p[0], p[1]);
  await page.waitForTimeout(400);
  check(`${w}: beim schon angegriffenen Dorf kommt die Frage nicht noch einmal`, await page.evaluate(() => !document.querySelector('.box.ask') || document.querySelector('#modal').classList.contains('hidden')) && await page.evaluate(() => window.__soldaten.some((u) => u.target !== undefined)), await page.evaluate((v) => `Ziele vorher ${v}, jetzt ${window.__soldaten.map((u) => u.target ?? '-').join()}, Fenster ${document.querySelector('.box.ask') ? 'da' : 'keins'}`, vorTipp));
  await page.evaluate(() => { window.__soldaten.forEach((u, i) => { [u.x, u.y] = window.__alt[i]; u.target = undefined; u.path = []; u.goal = undefined; }); window.__ui.selectUnits([]); });
  // 11) Dorf ganz zerstören: auch die Grenzlinie verschwindet; vorher kein Wild im Dorf
  const grenze = () => page.evaluate(() => {
    const a = window.__feld, q = window.__view.border.geometry.attributes.position; let n = 0;
    for (let i = 0; q && i < q.count; i++) if (a.has(`${Math.floor(q.getX(i))},${Math.floor(q.getZ(i))}`)) n++;
    return n;
  });
  await page.evaluate(() => {
    const g = window.__game(), { c } = window.__dorf(), f = (window.__feld = new Set());
    for (let k = 0; k < g.own.length; k++) if (g.own[k] === c.owner && g.islandOf[k] === c.island) f.add(`${k % g.size},${Math.floor(k / g.size)}`);
    window.__platz = [c.x + 1, c.y + 1];
    window.__view.onTerritory();
    window.__schau({ x: c.x, y: c.y }, 26);
  });
  await page.waitForTimeout(700);
  const g0 = await grenze();
  const ohneHud = (an) => page.evaluate((x) => { document.querySelector('#hud').style.visibility = x ? 'hidden' : ''; document.querySelectorAll('#hud *').forEach((e) => { e.style.visibility = x ? 'hidden' : ''; }); }, an);
  await ohneHud(true); await foto('grenze-vorher'); await ohneHud(false);
  check(`${w}: kein Reh läuft durchs Dorf`, await page.evaluate(() => { const v = window.__view, l = v.life ?? v.layers.find((x) => x.herds); return l.herds.length > 0 && l.herds.every((h) => h.tracks.every((t) => t.every(([x, z]) => !window.__feld.has(`${Math.floor(x)},${Math.floor(z)}`)))); }));
  const rest = await page.evaluate(() => {
    const g = window.__game(), us = window.__soldaten;
    for (let r = 0; r < 12; r++) {
      const { c, huts } = (() => { const b = g.buildings; return { c: b.find((x) => x.type === 'haeuptling' && Math.abs(x.x + 1 - window.__platz[0]) < 1), huts: b.filter((x) => x.type === 'huette' && window.__feld.has(`${x.x},${x.y}`)) }; })();
      const z = huts[0] ?? c;
      if (!z) return 0;
      for (const u of us) { u.hp = 60; u.target = z.id; u.ordered = true; u.path = []; u.goal = undefined; u.repath = 0; }
      for (let i = 0; i < 4000 && g.byId.has(z.id); i++) g.tick(0.25);
    }
    return g.buildings.filter((x) => window.__feld.has(`${x.x},${x.y}`)).length;
  });
  await page.waitForTimeout(700);
  await ohneHud(true); await foto('grenze-nachher'); await ohneHud(false);
  const g1 = await grenze();
  check(`${w}: Dorf zerstört: die Grenzlinie ist weg`, rest === 0 && g0 > 0 && g1 === 0, `${g0} → ${g1} Punkte, ${rest} Gebäude übrig`);
  // 12) Weltkarte: Knöpfe ganz sichtbar, ohne zu wischen – in 12 Welten bei jeder Dorfinsel
  await page.evaluate(() => { window.__ui.selectUnits([]); window.__ui.select(null); window.__ui.windows.openMap(); });
  const karte = await page.evaluate(() => {
    const ui = window.__ui, w = ui.windows, alt = ui.g, G = alt.constructor, out = { n: 0, knopf: 0, wisch: 0, max: 0, was: '' };
    for (let s = 1; s <= 12; s++) {
      ui.g = G.create(s, 3, { weltgroesse: [320, 384, 448][s % 3] });
      for (const c of ui.g.buildings.filter((b) => b.type === 'haeuptling')) {
        ui.g.seen.fill(1); w.mapIsland = c.island; w.mapCard();
        const side = document.querySelector('.wmap .wside'), r = side.getBoundingClientRect(); side.scrollTop = 0;
        out.n++;
        if (!document.querySelector('#wmCard .ikdorf')) out.was = 'Zeile fehlt';
        for (const id of ['wmBack', 'wmLook']) { const q = document.getElementById(id).getBoundingClientRect(); if (q.height < 40 || q.bottom > Math.min(r.bottom, innerHeight) + 1 || q.right > innerWidth) out.knopf++; }
        const ueber = side.scrollHeight - side.clientHeight; if (ueber > 1) { out.wisch++; if (ueber > out.max) { out.max = ueber; out.was = `Welt ${s} ${ui.g.islands[c.island].name}`; } }
      }
    }
    ui.g = alt; w.mapIsland = -1; w.mapCard();
    return out;
  });
  check(`${w}: Weltkarte: „Zurück“ und „Hinschauen“ bei jeder Dorfinsel ganz sichtbar, ohne Wischen`, karte.n > 12 && !karte.knopf && !karte.wisch, JSON.stringify(karte));
  await ctx.close();
}
await browser.close();
server.close();
console.log(`FEHLER: ${errs.length ? errs.join(' | ') : 'keine'}`);
console.log(fails || errs.length ? `${fails} Prüfung(en) fehlgeschlagen` : 'Alle Prüfungen bestanden');
process.exit(fails || errs.length ? 1 : 0);
