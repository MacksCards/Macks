// Diplomatie und Piratennest im Browser (Paket M2), alles mit echten Tipps bei 852 × 393 und 667 × 375:
// Diplomatie-Fenster (Stimmung, Vertrag, Geschenk, Krieg mit Rückfrage, Frieden, Forderung), Handel am Kontor eines
// Partners, Handelsroute, Nest entdecken (Meldung, Inselkarte, Weltkarte), hinsegeln und verhandeln, Angriff.
// Aufruf (nach npx vite build):  PORT=4183 node scripts/diplomatie.mjs [ordner=shots]
// NUR=667 prüft nur diese Breite.
// Erwartung: „FEHLER: keine“ und „Alle Prüfungen bestanden“.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = process.argv[2] ?? 'shots';
const html = readFileSync(new URL('../dist/index.html', import.meta.url));
// gewachsene Welt nach 45 Minuten (Spielstand von vor dieser Änderung)
const stand = gunzipSync(Buffer.from(JSON.parse(readFileSync(new URL('./daten/stand-vor-nest.json', import.meta.url), 'utf8')).spaet, 'base64')).toString();
const port = Number(process.env.PORT ?? 4183);
const server = createServer((req, res) => { if (req.url.includes('manifest')) { res.writeHead(200, { 'content-type': 'application/json' }); res.end('{}'); return; } res.writeHead(200, { 'content-type': 'text/html' }); res.end(html); }).listen(port);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const errs = [];
let fails = 0;
const check = (name, ok, info = '') => { if (!ok) fails++; console.log(`${ok ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`); };
for (const [w, h] of [[852, 393], [667, 375]].filter(([b]) => !process.env.NUR || String(b) === process.env.NUR)) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  page.setDefaultTimeout(60000);
  page.on('pageerror', (e) => errs.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/ERR_|fonts/.test(m.text())) errs.push(m.text()); });
  await page.route('**/fonts.g*apis.com/**', (r) => r.abort());
  await page.route('**/fonts.gstatic.com/**', (r) => r.abort());
  const foto = (n) => page.screenshot({ path: `${dir}/diplomatie-${w}-${n}.png` });
  const tipp = async (sel) => { await page.locator(sel).first().tap(); await page.waitForTimeout(150); };
  const text = (sel) => page.locator(sel).first().textContent();
  /** Kasten im Bild, Knöpfe mindestens 40 px hoch, nichts ragt seitlich heraus, kein Text abgeschnitten */
  const passt = (sel, scroll = true) => page.evaluate(([s, sc]) => {
    const b = document.querySelector(s); if (!b) return 'fehlt';
    const r = b.getBoundingClientRect();
    if (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1) return `ragt heraus ${JSON.stringify(r)}`;
    for (const e of b.querySelectorAll('button')) {
      const q = e.getBoundingClientRect(); if (!q.width) continue;
      if (q.height < 40 || q.right > r.right + 1 || q.left < r.left - 1) return `Knopf „${e.textContent}“ ${Math.round(q.width)}×${Math.round(q.height)}`;
      if (e.scrollWidth > e.clientWidth + 2) return `Knopf „${e.textContent}“ zu eng`;
    }
    for (const d of b.querySelectorAll('.dbody, .dinfo, .dliste')) { if (d.scrollWidth > d.clientWidth + 1) return `${d.className} zu breit`; if (!sc && d.scrollHeight > d.clientHeight + 1 && getComputedStyle(d).overflowY !== 'visible') return `${d.className}: ${d.scrollHeight} in ${d.clientHeight}`; }
    return '';
  }, [sel, scroll]);
  /** Gebäude auf der Karte antippen: Kamera so, dass es frei liegt, erst tippen, wenn sie steht. Nach dem Anwählen rückt
   *  das Spiel die Kamera einmal selbst, und Meldungen kommen und gehen – kam der Tipp nicht beim Gebäude an, noch einmal. */
  const antippen = async (name) => {
    const ruhig = async () => {
      let alt = '', gleich = 0;
      for (let i = 0; i < 40 && gleich < 2; i++) {
        await page.waitForTimeout(250);
        const q = await page.evaluate(() => { const r = window.__view.rig; return window.__ui.input.anim ? '' : [r.tx, r.tz, r.dist].map((v) => v.toFixed(2)).join(); });
        gleich = q && q === alt ? gleich + 1 : 0; alt = q;
      }
    };
    await ruhig();
    for (const [dx, dz] of [[3, 0], [0, 0], [3, 3], [0, 3], [6, 3], [3, 6], [-3, 3], [3, -3], [0, 8], [3, 0], [0, 0], [3, 3]]) {
      await page.evaluate(([n, x, z]) => { const b = window[`__${n}`]; window.__schau({ x: b.x + x, y: b.y + z }, 25); }, [name, dx, dz]);
      await ruhig();
      const p = await page.evaluate((n) => { window.__traf = null; return window.__frei(window[`__${n}`], 3); }, name);
      if (!p) continue;
      await page.touchscreen.tap(p[0], p[1]);
      // Tipp verarbeitet? (Prüfrechner ist langsam) – traf er eine Meldung, ist die Meldungsliste offen: schließen, noch einmal
      await page.waitForFunction(() => window.__traf !== null || document.getElementById('logX'), null, { timeout: 3000 }).catch(() => {});
      await page.waitForTimeout(150);
      const liste = await page.evaluate(() => { const x = document.getElementById('logX'); if (x?.offsetParent) x.click(); return !!x?.offsetParent; });
      if (!liste && await page.evaluate((n) => window.__traf === window[`__${n}`].id, name)) return;
    }
    throw new Error(`${name} liegt nirgends frei`);
  };
  await page.goto(`http://localhost:${port}/`);
  await page.waitForFunction(() => window.__game && window.__view && window.__ui, null, { timeout: 120000 });
  await page.evaluate(async (roh) => {
    const G = window.__game().constructor, g = G.fromSave(JSON.parse(roh));
    window.__ui.onNewGame(g);
    await new Promise((r) => { const t0 = performance.now(); const f = () => (!window.__view.preparing || performance.now() - t0 > 90000) ? r() : setTimeout(f, 50); f(); });
    window.__ui.closeModal(); window.__ui.paused = true;
    // Kontore der drei Gegner sind entdeckt, das Piratennest noch nicht
    for (const b of g.buildings) if (b.type === 'kontor' && b.owner > 0 && g.players[b.owner].ai) g.reveal(b.x, b.y, 14);
    g.ships = g.ships.filter((s) => !g.players[s.owner]?.pirate); g.pirateT = 1e9; g.time = Math.max(g.time, 2800); g.money = 12000;
    window.__wer = (c) => g.players.find((p) => p.ai && p.name.includes(c)).id;
    window.__px = (b, s) => {
      const v = window.__view; v.updateCamera(); v.camera.updateMatrixWorld();
      const p = new v.camera.position.constructor(b.x + s / 2, 0.6, b.y + s / 2).project(v.camera), r = v.renderer.domElement.getBoundingClientRect();
      return [r.left + ((p.x + 1) / 2) * r.width, r.top + ((1 - p.y) / 2) * r.height];
    };
    window.__schau = (b, dist, dx = 0) => { const v = window.__view; window.__ui.input.stop(); v.rig.tx = b.x + 1 + dx; v.rig.tz = b.y + 1; v.rig.dist = dist; v.updateCamera(); };
    // merken, welches Gebäude ein Tipp auf die Karte trifft
    const u = window.__ui, tap = u.tap.bind(u);
    u.tap = (x, y) => { const t = window.__view.pick(x, y, true); window.__traf = (t && window.__game().buildingAt(t[0], t[1])?.id) ?? null; tap(x, y); };
    // Bildpunkt auf einem Gebäude, wenn er frei liegt (nicht unter Fenstern, Meldungen oder eigenen Schiffen), sonst null
    window.__frei = (b, s) => {
      const q = window.__px(b, s), e = document.elementFromPoint(q[0], q[1]), t = window.__view.pick(q[0], q[1], true);
      return e?.id === 'c' && t && t[0] >= b.x && t[0] < b.x + s && t[1] >= b.y && t[1] < b.y + s ? q : null;
    };
    window.__lauf = (sek) => { for (let i = 0; i < sek * 4; i++) window.__game().tick(0.25); window.__ui.updateHud(); };
    // eigenes unbewaffnetes Handelsschiff
    let s = g.myShips()[0];
    if (!s) { const a = g.starts[0]; s = { id: g.nextId++, type: 'handel_klein', owner: 0, name: 'Probe', x: a[0], y: a[1], dir: 0, path: [], slots: [], hp: 40, troops: [] }; g.ships.push(s); }
    s.guns = 0; s.slots = [1, 2, 3, 4].map(() => ({ g: null, n: 0 }));
    window.__schiff = s;
    window.__lauf(2);
  }, stand);

  // ---------- 1) Diplomatie-Fenster ----------
  await tipp('#menuBtn');
  check(`${w}: Menü hat „Diplomatie“`, /Diplomatie/.test(await text('#mDipl')));
  await tipp('#mDipl');
  await page.waitForTimeout(400);
  await foto('uebersicht');
  let t = await text('.box.dipl');
  check(`${w}: drei Gegner mit Farbe, Charakter, Stimmung und Gründen`, (await page.locator('.dwer').count()) >= 3 && (await page.locator('.dgrund li').count()) >= 1 && /Händler|Eroberin|Baumeister/.test(t) && /Frieden/.test(t));
  check(`${w}: Fenster passt, Knöpfe groß genug`, (await passt('.box.dipl', false)) === '', await passt('.box.dipl', false));
  const [hvd, mg] = await page.evaluate(() => [window.__wer('Hendrik'), window.__wer('Morwenna')]);
  await tipp(`[data-wer="${mg}"]`);
  await foto('eroberin');
  check(`${w}: Eroberin passt auch`, (await passt('.box.dipl', false)) === '', await passt('.box.dipl', false));
  await tipp('#dVer');
  await page.waitForTimeout(200);
  await foto('abgelehnt');
  t = await text('.dinfo');
  check(`${w}: Ablehnung mit Begründung, der Knopf verschwindet`, /lehnt ab: /.test(t) && (await page.locator('#dVer').count()) === 0, t.match(/📜[^📜]*?noch einmal\./)?.[0]);
  // Geschenk
  await tipp('#dGabe');
  await foto('geschenk');
  check(`${w}: Geschenk: Wirkung steht vorher da`, /freuen/.test(await text('.dwirk')) && (await passt('.box.dipl', false)) === '', await passt('.box.dipl', false));
  for (let i = 0; i < 20; i++) if (await page.evaluate(() => document.querySelector('[data-gd="1"]').getAttribute('aria-disabled') !== 'true')) await page.evaluate(() => document.querySelector('[data-gd="1"]').click());
  check(`${w}: zu viel wird vorher gezeigt und lässt sich nicht schenken`, /beleidigt/.test(await text('.dwirk')) && (await page.locator('#dGib').count()) === 0);
  await foto('geschenk-zu-viel');
  await tipp('[data-gd="-1"]');
  const vor = await page.evaluate(() => [window.__game().money, window.__game().players[window.__wer('Morwenna')].money]);
  await tipp('#dGib');
  const nach = await page.evaluate(() => [window.__game().money, window.__game().players[window.__wer('Morwenna')].money]);
  check(`${w}: Geschenk kommt an`, vor[0] - nach[0] === 4000 && Math.abs(nach[1] - vor[1] - 4000) < 0.01 && /Geschenke gefallen/.test(await text('.dgrund')), `${vor} → ${nach}`);
  // Vertrag mit dem Händler
  await tipp(`[data-wer="${hvd}"]`);
  await tipp('#dVer');
  await page.waitForTimeout(200);
  await foto('vertrag');
  check(`${w}: Vertrag geschlossen und angezeigt`, /Handelsvertrag/.test(await text('.dlage')) && /📜 Vertrag/.test(await text(`[data-wer="${hvd}"]`)) && (await passt('.box.dipl', false)) === '', await passt('.box.dipl', false));
  // Krieg mit Rückfrage
  const bvk = await page.evaluate(() => window.__wer('Baron'));
  await tipp(`[data-wer="${bvk}"]`);
  await tipp('#dKrieg');
  await foto('krieg-frage');
  check(`${w}: Rückfrage vor der Kriegserklärung`, /Krieg gegen/.test(await text('.box.ask')) && (await passt('.box.ask')) === '' && await page.evaluate((i) => !(window.__game().players[0].war ?? []).includes(i), bvk));
  await tipp('#askNo');
  check(`${w}: Abbrechen: zurück im Fenster, kein Krieg`, (await page.locator('.box.dipl').count()) === 1 && await page.evaluate((i) => !(window.__game().players[0].war ?? []).includes(i), bvk));
  await tipp('#dKrieg'); await tipp('#askYes');
  await page.waitForTimeout(200);
  await foto('krieg');
  t = await text('.dinfo');
  check(`${w}: im Krieg: kein Vertrag, kein Geschenk, aber Frieden`, /⚔️ Krieg/.test(t) && (await page.locator('#dVer, #dGabe, #dKrieg').count()) === 0 && (await page.locator('#dFried').count()) === 1 && (await passt('.box.dipl', false)) === '', await passt('.box.dipl', false));
  await tipp('#dFried');
  check(`${w}: Frieden geschlossen`, /🕊️ Frieden/.test(await text('.dlage')));
  // Forderung
  await page.evaluate((i) => { const g = window.__game(); g.players[i].warnAt = g.time + 170; }, bvk);
  await page.evaluate((i) => window.__ui.diplomacy.open(i), bvk);
  await page.waitForTimeout(200);
  await foto('forderung');
  check(`${w}: Forderung mit Betrag, Restzeit und zwei Knöpfen`, /Rüstet zum Krieg – noch 3 Minuten/.test(await text('.dbox')) && (await page.locator('#dTrib').count()) === 1 && (await passt('.box.dipl')) === '', await passt('.box.dipl'));
  await tipp('#dTrib');
  check(`${w}: gezahlt: er rüstet ab`, await page.evaluate((i) => window.__game().players[i].warnAt === undefined, bvk) && (await page.locator('.dbox').count()) === 0);
  await tipp('.box.dipl .dx');

  // ---------- 2) Handel am Kontor des Partners ----------
  await page.evaluate((i) => {
    const g = window.__game(), p = g.players[i], k = window.__k = g.kontor(i, p.brain.island), l = g.lagerOf(i, k.island);
    l.tabak = g.capOf(i, k.island); l.gewuerze = 0; p.money = 6000; p.brain.mangel = { ...(p.brain.mangel ?? {}), gewuerze: 3 };
    const s = window.__schiff; s.path = [];
    // in Sichtweite vor das Kontor
    let best = null, bd = 1e9;
    for (let y = k.y - 16; y <= k.y + 16; y++) for (let x = k.x - 16; x <= k.x + 16; x++) if (g.inMap(x, y) && g.isWater(g.idx(x, y))) { const d = Math.abs(Math.hypot(x - k.x, y - k.y) - 12); if (d < bd) { bd = d; best = [x + 0.5, y + 0.5]; } }
    s.x = best[0]; s.y = best[1]; s.slots[0] = { g: 'gewuerze', n: 15 };
    window.__ui.selectShip(s); window.__schau(k, 24, 3);
  }, hvd);
  await page.waitForTimeout(900);
  await antippen('k');
  await page.waitForTimeout(300);
  const an = await page.evaluate(() => { const s = window.__schiff, n = s.path.length; for (let i = 0; i < 60 && s.path.length; i++) window.__lauf(1); return { n, d: Math.hypot(s.x - window.__k.x - 1.5, s.y - window.__k.y - 1.5) }; });
  check(`${w}: Tipp aufs Kontor des Partners: Schiff segelt hin`, an.n > 0 && an.d < 6.6, JSON.stringify(an));
  await page.evaluate(() => { const g = window.__game(), k = window.__k; g.lagerOf(k.owner, k.island).gewuerze = 0; g.players[k.owner].brain.mangel = { gewuerze: 3 }; window.__schau(k, 24, 3); });
  await page.waitForTimeout(700);
  await foto('schiff-am-partner');
  check(`${w}: Schiffsfenster hat „Handeln“`, await page.locator('#shipPartner').isVisible());
  await antippen('k');
  await page.waitForTimeout(400);
  await foto('partner-handel');
  check(`${w}: am Kontor öffnet der Tipp das Handelsfenster`, /Du kaufst/.test(await text('.box.partner')) && (await passt('.box.partner')) === '', await passt('.box.partner'));
  const g1 = await page.evaluate(() => window.__game().money);
  await tipp('[data-ph="tabak"]');
  await tipp('[data-ph="gewuerze"]');
  const g2 = await page.evaluate(() => { const g = window.__game(); return [g.money, g.shipCargo(window.__schiff, 'tabak'), g.shipCargo(window.__schiff, 'gewuerze')]; });
  check(`${w}: kaufen und verkaufen mit einem Tipp`, g2[1] === 10 && g2[2] === 5 && g2[0] !== g1, JSON.stringify([g1, ...g2]));
  await tipp('.box.partner .dx');
  // Route mit Halt beim Partner (dafür braucht es ein eigenes Kontor)
  await page.evaluate(() => {
    const g = window.__game(), home = g.islands.find((i) => i.heimat);
    for (let y = home.y0; y <= home.y1; y++) for (let x = home.x0; x <= home.x1; x++) g.seen[g.idx(x, y)] = 1;
    such: for (let y = home.y0; y <= home.y1; y++) for (let x = home.x0; x <= home.x1; x++) if (g.canPlace('kontor', x, y, 0, true).ok) { g.placeNeutral('kontor', x, y, 0); break such; }
    window.__lauf(1); window.__ui.selectShip(window.__schiff);
  });
  await page.waitForTimeout(400);
  await tipp('[data-rfold]'); await tipp('#rNew');
  await page.waitForTimeout(300);
  await foto('route');
  t = await text('.troute');
  check(`${w}: Routen-Editor kennt das Kontor des Partners`, /🤝 Hendrik/.test(t), (await passt('.box.troute')));
  await page.evaluate(() => window.__ui.closeModal());

  // ---------- 3) Piratennest ----------
  const da = await page.evaluate(() => {
    const g = window.__game(), b = window.__n = g.buildings.find((x) => x.type === 'piratennest'), s = window.__schiff;
    if (!b) return 'kein Nest';
    let best = null, bd = 1e9;
    for (let y = b.y - 16; y <= b.y + 16; y++) for (let x = b.x - 16; x <= b.x + 16; x++) if (g.inMap(x, y) && g.isWater(g.idx(x, y))) { const d = Math.abs(Math.hypot(x - b.x, y - b.y) - 11); if (d < bd) { bd = d; best = [x + 0.5, y + 0.5]; } }
    window.__ui.selectShip(null); window.__fern = best;
    s.x = best[0]; s.y = best[1]; s.path = []; g.reveal(s.x, s.y, 8);
    s.slots[0] = { g: 'nahrung', n: 25 };
    window.__schau(b, 26); window.__lauf(3);
    return document.body.textContent.includes('Piratennest auf') ? '' : 'keine Meldung';
  });
  await page.waitForTimeout(1200);
  await foto('nest-entdeckt');
  check(`${w}: Nest entdeckt: Meldung und Zeile auf der Inselkarte`, da === '' && /Hier hausen Piraten/.test(await text('#inselkarte')), da || (await text('#inselkarte')).slice(-110));
  check(`${w}: Inselkarte passt ins Bild`, await page.evaluate(() => { const r = document.getElementById('inselkarte').getBoundingClientRect(); return r.top >= -1 && r.bottom <= innerHeight + 1 && r.right <= innerWidth + 1; }));
  await page.evaluate(() => window.__ui.inselkarte.hide());
  await page.waitForTimeout(500);
  await foto('nest');
  await page.evaluate(() => { const u = window.__ui; u.openMap(); u.windows.mapIsland = -1; u.windows.mapCard(); window.__legende = document.querySelector('#wmCard').textContent; u.windows.mapIsland = window.__n.island; u.windows.drawMap(); u.windows.mapCard(); });
  await page.waitForTimeout(300);
  await foto('weltkarte');
  check(`${w}: Weltkarte: Zeichen, Legende, Karte`, /Piratennest/.test(await text('#wmCard')) && await page.evaluate(() => /☠️ Piratennest/.test(window.__legende)));
  await tipp('#wmX');
  // Tipp ohne Schiff: Erklärung
  await page.evaluate(() => { window.__ui.select(null); window.__schau(window.__n, 24); });
  await page.waitForTimeout(500);
  await antippen('n');
  await page.waitForTimeout(400);
  await foto('nest-info');
  check(`${w}: Tipp aufs Nest erklärt Verhandeln und Zerstören`, /Verhandeln/.test(await text('#infoBody')) && /Zerstören/.test(await text('#infoBody')));
  // hinsegeln
  await page.evaluate(() => { window.__ui.select(null); window.__ui.selectShip(window.__schiff); window.__schau(window.__n, 26, 3); });
  await page.waitForTimeout(700);
  await antippen('n');
  await page.waitForTimeout(300);
  const nn = await page.evaluate(() => { const s = window.__schiff, n = s.path.length; for (let i = 0; i < 60 && s.path.length; i++) window.__lauf(1); return { n, d: Math.hypot(s.x - window.__n.x - 1.5, s.y - window.__n.y - 1.5) }; });
  check(`${w}: Schiff segelt vors Nest`, nn.n > 0 && nn.d < 6.6, JSON.stringify(nn));
  await page.waitForTimeout(400);
  await tipp('#shipNest');
  await page.waitForTimeout(400);
  await foto('verhandeln');
  t = await text('.box.piraten');
  check(`${w}: Fenster mit Schutz, Nahrung und Auftrag`, /Schutz kaufen/.test(t) && /Nahrung bringen/.test(t) && /Gegen einen Gegner schicken/.test(t) && (await passt('.box.piraten')) === '', await passt('.box.piraten'));
  await tipp('#pFutter');
  await page.waitForTimeout(200);
  check(`${w}: Nahrung gegeben, Restzeit sichtbar`, /noch 10 Minuten/.test(await text('.box.piraten .phinw')) && await page.evaluate(() => window.__game().shipCargo(window.__schiff, 'nahrung') === 5));
  await tipp('#pSchutz');
  await page.waitForTimeout(200);
  check(`${w}: Schutz verlängert`, /noch 30 Minuten/.test(await text('.box.piraten .phinw')), await text('.box.piraten .phinw'));
  await page.locator(`[data-pz="${bvk}"]`).scrollIntoViewIfNeeded();
  await tipp(`[data-pz="${bvk}"]`);
  await page.evaluate(() => { window.__game().money = 9000; });
  await page.locator('#pHeuer').scrollIntoViewIfNeeded();
  await foto('auftrag');
  await tipp('#pHeuer');
  await page.waitForTimeout(200);
  await foto('beauftragt');
  check(`${w}: Piraten jagen für dich`, /jagen für dich die Schiffe von Baron/.test(await text('.box.piraten')));
  await tipp('.box.piraten .dx');
  await page.evaluate(() => window.__ui.diplomacy.open(window.__game().players.find((q) => q.pirate).id));
  await page.waitForTimeout(200);
  await foto('diplomatie-piraten');
  check(`${w}: Diplomatie zeigt Auftrag und Nest`, /jagen für dich/.test(await text('.dinfo')) && /Nest zeigen/.test(await text('.dinfo')) && (await passt('.box.dipl', false)) === '', await passt('.box.dipl', false));
  await tipp('.box.dipl .dx');
  // Kriegsschiff: Angriff mit Rückfrage (weil bezahlt), Kampf, Beute
  await page.evaluate(() => {
    const g = window.__game(), s = window.__schiff;
    s.x = window.__fern[0]; s.y = window.__fern[1]; // das Handelsschiff liegt sonst im Weg
    window.__flotte = [0, 1, 2, 3].map((i) => { const o = { id: g.nextId++, type: 'krieg_klein', owner: 0, name: `Falke ${i + 1}`, x: window.__fern[0], y: window.__fern[1], dir: 0, path: [], slots: [1, 2, 3].map(() => ({ g: null, n: 0 })), hp: 65, guns: 8, troops: [] }; g.ships.push(o); return o; });
    window.__ui.selectShip(null); window.__ui.selectShipsById(window.__flotte.map((o) => o.id)); window.__schau(window.__n, 26, 3);
  });
  await page.waitForTimeout(700);
  await antippen('n');
  await page.waitForTimeout(300);
  await foto('angriff-frage');
  check(`${w}: Angriff: Rückfrage, weil bezahlte Ruhe endet`, /Piraten angreifen/.test(await text('.box.ask')), await text('.box.ask'));
  await tipp('#askYes');
  const sieg = await page.evaluate(() => { const g = window.__game(); let i = 0; for (; i < 120 && g.byId.has(window.__n.id); i++) window.__lauf(1); return { i, weg: !g.byId.has(window.__n.id), t: document.body.textContent.includes('ist zerstört! Beute') }; });
  await page.waitForTimeout(900);
  await foto('zerstoert');
  check(`${w}: Nest zerstört, Beute gemeldet`, sieg.weg && sieg.t, JSON.stringify(sieg));
  await page.evaluate(() => window.__ui.diplomacy.open(window.__game().players.find((q) => q.pirate).id));
  check(`${w}: Diplomatie: keine neuen Piraten mehr`, /Nest ist zerstört/.test(await text('.dinfo')));
  await ctx.close();
}
console.log(`FEHLER: ${errs.length ? errs.join(' | ') : 'keine'}`);
console.log(fails || errs.length ? `${fails} Prüfungen fehlgeschlagen` : 'Alle Prüfungen bestanden');
await browser.close(); server.close();
process.exit(fails || errs.length ? 1 : 0);
