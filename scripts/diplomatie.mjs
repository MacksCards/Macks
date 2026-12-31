// Diplomatie und Piratennest im Browser (Paket M2), alles mit echten Tipps bei 852 × 393 und 667 × 375:
// Diplomatie-Fenster (Stimmung, Vertrag, Geschenk, Krieg mit Rückfrage, Frieden, Forderung), Handel am Kontor eines
// Partners, Handelsroute, Nest entdecken (Meldung, Inselkarte, Weltkarte), hinsegeln und verhandeln (auch Doppeltipp),
// Siedeln auf der Pirateninsel, Angriff, stehende Meldungen vorher und nachher.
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
  const bvk = await page.evaluate(() => window.__wer('Baron'));
  // Einmal gesehen bleibt bekannt: Liegt alles wieder im Nebel, kommt sein Angebot trotzdem – und man kann antworten
  await tipp(`[data-wer="${bvk}"]`);
  for (let i = 0; i < 2; i++) { await tipp('#dGabe'); for (let j = 0; j < 6; j++) await page.evaluate(() => document.querySelector('[data-gd="1"]').click()); await tipp('#dGib'); }
  await tipp('.box.dipl .dx');
  const bot = await page.evaluate(() => {
    const g = window.__game(), home = g.islands.find((i) => i.heimat);
    // Verträge gibt es nur mit eigenem Kontor
    such: for (let y = home.y0; y <= home.y1; y++) for (let x = home.x0; x <= home.x1; x++) if (g.canPlace('kontor', x, y, 0, true).ok) { g.placeNeutral('kontor', x, y, 0); break such; }
    g.money = 12000; window.__seen = g.seen.slice(); g.seen.fill(0);
    let m = ''; const alt = g.ev.message; g.ev.message = (t, ...r) => { if (/bietet dir einen Handelsvertrag/.test(t)) m = t; alt.call(g.ev, t, ...r); };
    for (let i = 0; i < 300 && !m; i++) window.__lauf(1);
    g.ev.message = alt; return m;
  });
  await tipp('#menuBtn');
  check(`${w}: Angebot aus dem Nebel: Menü hat „Diplomatie“`, /Baron/.test(bot) && (await page.locator('#mDipl').count()) === 1, bot);
  await tipp('#mDipl');
  await page.waitForTimeout(200);
  await tipp(`[data-wer="${bvk}"]`);
  await foto('angebot-nebel');
  check(`${w}: … Baron steht in der Liste, Annehmen und Ablehnen sind da`, /Angebot/.test(await text(`[data-wer="${bvk}"]`)) && /Baron.*bietet dir einen Handelsvertrag/.test(await text('.dbox')) && (await page.locator('#dVer').count()) === 1 && (await passt('.box.dipl', false)) === '', await passt('.box.dipl', false));
  await tipp('#dAngX');
  check(`${w}: … ablehnen wirkt`, (await page.locator('.dbox').count()) === 0);
  await tipp(`[data-wer="${hvd}"]`);
  await foto('vertrag-nebel');
  check(`${w}: Vertrag ohne entdecktes Kontor: Hinweis statt nutzlosem Knopf`, /noch nicht entdeckt/.test(await text('.dinfo')) && (await page.locator('#dKon').count()) === 0 && (await passt('.box.dipl', false)) === '', await passt('.box.dipl', false));
  await page.evaluate((i) => { const g = window.__game(); window.__seen.forEach((v, k) => { if (v) g.seen[k] = 1; }); window.__ui.diplomacy.open(i); }, hvd);
  check(`${w}: Kontor entdeckt: „Kontor zeigen“`, (await page.locator('#dKon').count()) === 1);
  // Krieg mit Rückfrage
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
  // Forderung ablehnen, solange noch kein Schutz freigeschaltet ist; dann selbst den Krieg erklären
  await page.evaluate((i) => { const g = window.__game(); g.players[i].warnAt = g.time + 170; g.isUnlocked = () => false; window.__ui.diplomacy.open(i); }, bvk);
  await tipp('#dNein');
  await foto('forderung-abgelehnt');
  t = await text('.dbox');
  check(`${w}: Forderung abgelehnt: kein Verweis ins eigene Menü`, /Rüstet zum Krieg – noch 3 Minuten/.test(t) && !/Menü/.test(t) && (await page.locator('.dbox button').count()) === 0 && (await passt('.box.dipl')) === '', t);
  await page.evaluate(() => { delete window.__game().isUnlocked; });
  await tipp('#dKrieg'); await tipp('#askYes');
  await page.waitForTimeout(200);
  await foto('krieg-statt-ruesten');
  check(`${w}: Krieg erklärt, während er rüstet: links und rechts „Krieg“`, /⚔️ Krieg/.test(await text(`[data-wer="${bvk}"]`)) && /⚔️ Krieg/.test(await text('.dlage')));
  await tipp('#dFried');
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
  // Sein Handelsschiff liegt vor seinem Kontor bereit (es taucht nicht erst zur Fahrt auf)
  const bote = await page.evaluate(() => {
    const g = window.__game(), k = window.__k, s = g.ships.find((o) => o.name === 'Handelsbote' && o.owner === k.owner), e = window.__schiff;
    if (!s) return null;
    window.__ui.inselkarte.hide(); window.__ui.selectShip(null); window.__ui.select(null); window.__schau({ x: s.x - 1, y: s.y - 1 }, 14);
    return { steht: !s.path.length, k: Math.hypot(s.x - k.x - 1.5, s.y - k.y - 1.5), e: Math.hypot(s.x - e.x, s.y - e.y) };
  });
  await page.waitForTimeout(900);
  await foto('handelsbote');
  check(`${w}: Handelsbote liegt sichtbar vor dem Partner-Kontor, neben deinem Schiff`, !!bote && bote.steht && bote.k < 6.6 && bote.e > 2, JSON.stringify(bote));
  // Route mit Halt beim Partner (das eigene Kontor steht seit dem Angebot aus dem Nebel)
  await page.evaluate((hvd) => {
    const g = window.__game(), home = g.islands.find((i) => i.heimat);
    for (let y = home.y0; y <= home.y1; y++) for (let x = home.x0; x <= home.x1; x++) g.seen[g.idx(x, y)] = 1;
    // der Partner hat zwei Inseln, wie nach einer Stunde üblich
    if (g.buildings.filter((b) => b.type === 'kontor' && b.owner === hvd).length < 2) such2: for (const isl of g.islands) {
      if (g.buildings.some((b) => b.island === isl.id)) continue;
      for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) if (g.canPlace('kontor', x, y, hvd, true).ok) { g.placeNeutral('kontor', x, y, hvd); break such2; }
    }
    for (const b of g.buildings) if (b.type === 'kontor' && b.owner === hvd) g.reveal(b.x, b.y, 6);
    // und ein Dorf der Ureinwohner ist bekannt
    const v = g.buildings.find((b) => g.players[b.owner]?.natives); if (v) g.reveal(v.x, v.y, 14);
    window.__lauf(1); window.__ui.selectShip(window.__schiff);
  }, hvd);
  await page.waitForTimeout(400);
  await tipp('[data-rfold]');
  await page.waitForTimeout(200);
  await foto('route-hinweis');
  t = (await page.locator('.fold-b .sub').allTextContents()).find((x) => /fährt allein/.test(x)) ?? '';
  const dorf = await page.evaluate(() => { const g = window.__game(); return g.buildings.some((b) => g.players[b.owner]?.natives); });
  check(`${w}: Hinweis zur Route nennt jeden möglichen Halt`, /Kontor eines Handelspartners/.test(t) && (!dorf || /Dorf der Ureinwohner/.test(t)), t);
  await tipp('#rNew');
  await page.waitForTimeout(300);
  await foto('route');
  t = await text('.troute');
  const halte = await page.evaluate(() => [...document.querySelectorAll('.troute .tr-chip')].map((e) => e.textContent).filter((x) => x.includes('🤝')));
  const inseln = await page.evaluate((i) => { const g = window.__game(); return g.buildings.filter((b) => b.type === 'kontor' && b.owner === i).map((b) => g.islands[b.island].name); }, hvd);
  check(`${w}: Routen-Editor nennt je Kontor des Partners die Insel, kein Eintrag doppelt`, inseln.length > 1 && inseln.every((n) => halte.some((x) => x.includes(n) && x.includes('Hendrik'))) && new Set(halte).size === halte.length && inseln.some((n) => t.includes(n)), `${halte.join(' | ')} ${await passt('.box.troute')}`);
  await page.evaluate(() => [...document.querySelectorAll('.troute .tr-chip')].at(-1).scrollIntoView({ block: 'end' }));
  await page.waitForTimeout(150);
  await foto('route-partner');
  await page.evaluate(() => window.__ui.closeModal());

  // ---------- 3) Piratennest ----------
  const da = await page.evaluate(() => {
    const g = window.__game(), b = window.__n = g.buildings.find((x) => x.type === 'piratennest'), s = window.__schiff;
    if (!b) return 'kein Nest';
    let best = null, bd = 1e9;
    for (let y = b.y - 16; y <= b.y + 16; y++) for (let x = b.x - 16; x <= b.x + 16; x++) if (g.inMap(x, y) && g.isWater(g.idx(x, y))) { const d = Math.abs(Math.hypot(x - b.x, y - b.y) - 11); if (d < bd) { bd = d; best = [x + 0.5, y + 0.5]; } }
    window.__fern = best;
    // vorher ein Piratenschiff gesehen: Die Warnung „irgendwo haben sie ihr Nest“ steht noch
    g.pirateSeen = false; window.__ui.selectShip(null);
    const pir = { id: g.nextId++, type: 'pirat', owner: b.owner, name: 'Probe', x: s.x + 1, y: s.y, dir: 0, path: [], slots: [], hp: 1000, guns: 0, safeUntil: 1e9 };
    s.safeUntil = 1e9; g.ships.push(pir); window.__lauf(4); g.ships = g.ships.filter((o) => o !== pir); s.safeUntil = 0; s.hp = 40;
    window.__gesichtet = document.getElementById('logToasts').textContent.includes('Irgendwo auf einer Insel');
    window.__ui.selectShip(s); // wie im Spiel: Das Schiff ist angewählt
    s.x = best[0]; s.y = best[1]; s.path = []; g.reveal(s.x, s.y, 8);
    s.slots[0] = { g: 'nahrung', n: 25 };
    // in kleinen Schritten wie im Spiel: Die Karte erscheint beim ersten Anfahren und wird nicht noch einmal gezeichnet
    window.__schau(b, 26);
    for (let i = 0; i < 60 && window.__ui.inselkarte.shown !== b.island; i++) { g.tick(1 / 60); window.__ui.inselkarte.update(); }
    window.__karte = document.getElementById('inselkarte').textContent;
    window.__lauf(1);
    return document.body.textContent.includes('Piratennest auf') ? '' : 'keine Meldung';
  });
  await page.waitForTimeout(1200);
  await foto('nest-entdeckt');
  check(`${w}: Nest entdeckt: Meldung und Zeile auf der Inselkarte`, da === '' && /Hier hausen Piraten/.test(await text('#inselkarte')), da || (await text('#inselkarte')).slice(-110));
  check(`${w}: … schon im ersten Augenblick, kein „Unbesiedelt“`, await page.evaluate(() => /Hier hausen Piraten/.test(window.__karte) && /Piratennest/.test(window.__karte) && !/Unbesiedelt/.test(window.__karte)), await page.evaluate(() => window.__karte.slice(0, 80)));
  const steht = await page.evaluate(() => [...document.querySelectorAll('#logToasts .ltoast')].map((e) => ({ t: e.textContent, rot: e.classList.contains('imp'), h: e.offsetHeight })));
  check(`${w}: „irgendwo haben sie ihr Nest“ war da und ist mit dem Fund weg`, await page.evaluate(() => window.__gesichtet) && !steht.some((x) => /Irgendwo/.test(x.t)), JSON.stringify(steht));
  check(`${w}: Fund kurz gemeldet, bleibt nicht als Warnung stehen`, steht.some((x) => /Piratennest auf .* entdeckt!/.test(x.t) && !x.rot && x.h <= 60));
  check(`${w}: Inselkarte passt ins Bild`, await page.evaluate(() => { const r = document.getElementById('inselkarte').getBoundingClientRect(); return r.top >= -1 && r.bottom <= innerHeight + 1 && r.right <= innerWidth + 1; }));
  // Tipp auf die Meldung: Das Nest rückt in den freien Teil des Bildes (nicht hinter Inselkarte oder Schiffsfenster)
  await page.evaluate(() => { const u = window.__ui; u.inselkarte.show(window.__n.island, true); u.log.look({ x: window.__n.x + 1.5, y: window.__n.y + 1.5 }); });
  await page.waitForTimeout(1500);
  await page.evaluate(() => window.__ui.inselkarte.show(window.__n.island, true));
  await page.waitForTimeout(400);
  await foto('nest-hingeschaut');
  check(`${w}: Tipp auf die Meldung zeigt das Nest frei`, await page.evaluate(() => !!window.__frei(window.__n, 3)));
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
  // Nest bekannt, aber noch nie ein Pirat auf See gesehen: Ein Schiff mit Kanonen hat trotzdem den Schalter „Weiße Flagge“
  const fl = await page.evaluate(() => { const g = window.__game(), s = window.__schiff, p = g.pirateSeen, k = s.guns; g.pirateSeen = false; s.guns = 4; window.__ui.selectShip(s); window.__ui.renderInfo(); const da = !!document.querySelector('#shipFlag'); g.pirateSeen = p; s.guns = k; return da; });
  check(`${w}: Schalter „Weiße Flagge“ da, sobald das Nest bekannt ist`, fl);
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
  await page.waitForTimeout(700); // so lange zählt nach dem Bezahlen kein Tipp (Doppeltipp)
  await tipp('#pSchutz');
  await page.waitForTimeout(200);
  await foto('schutz-verlaengern');
  check(`${w}: Verlängern fragt vorher`, /Schutz verlängern\?/.test(await text('.box.ask')) && /noch 10 Minuten in Ruhe/.test(await text('.box.ask')) && (await passt('.box.ask')) === '', await text('.box.ask'));
  await tipp('#askYes');
  await page.waitForTimeout(200);
  check(`${w}: Meldung nennt die ganze Restzeit`, await page.evaluate(() => /lassen dich 30 Minuten in Ruhe/.test(document.getElementById('hud').textContent)));
  check(`${w}: Schutz verlängert`, /noch 30 Minuten/.test(await text('.box.piraten .phinw')), await text('.box.piraten .phinw'));
  // noch kein Gegner bekannt: zwei Karten füllen die Breite
  await page.evaluate(() => { const u = window.__ui, m = u.met; u.met = () => false; u.piraten.open(window.__schiff); u.met = m; });
  await page.waitForTimeout(200);
  await foto('verhandeln-zwei');
  check(`${w}: ohne bekannten Gegner bleibt kein leeres Drittel`, await page.evaluate(() => { const k = [...document.querySelectorAll('.piraten .pkarte')].map((e) => e.getBoundingClientRect()), r = document.querySelector('.piraten .pkarten').getBoundingClientRect(); return k.length === 2 && r.right - k[1].right < 3 && Math.abs(k[0].width - k[1].width) < 3; }));
  // Doppeltipp auf „zahlen“ ohne Schutz: nur einmal kaufen
  await page.evaluate(() => { const g = window.__game(); g.players[0].protectedUntil = 0; g.money = 9000; window.__ui.piraten.open(window.__schiff); });
  await page.waitForTimeout(750);
  const kn = await page.evaluate(() => { const r = document.querySelector('#pSchutz').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
  const zahl = await page.evaluate(() => window.__game().money);
  await page.evaluate(([x, y]) => { for (let i = 0; i < 3; i++) document.elementFromPoint(x, y)?.closest('button')?.click(); }, kn);
  await page.waitForTimeout(200);
  const nachD = await page.evaluate(() => [window.__game().money, window.__game().players[0].protectedUntil - window.__game().time, document.querySelectorAll('.box.ask').length]);
  check(`${w}: Doppeltipp kauft nur einmal`, Math.abs(nachD[1] - 1200) < 2 && nachD[0] < zahl && nachD[0] > zahl * 0.4 && nachD[2] === 0, JSON.stringify([zahl, ...nachD]));
  // Kontor auf der Pirateninsel: Rückfrage, weil die bezahlte Ruhe endet
  await page.evaluate(() => {
    const g = window.__game(), u = window.__ui, isl = g.islands[window.__n.island], s = window.__schiff;
    u.closeModal(); s.slots[1] = { g: 'holz', n: 20 }; s.slots[2] = { g: 'werkzeug', n: 10 };
    window.__alt = [s.x, s.y]; s.path = [];
    const wasser = (x, y) => { for (let j = -5; j <= 7; j++) for (let i = -5; i <= 7; i++) if (g.inMap(x + i, y + j) && g.isWater(g.idx(x + i, y + j)) && Math.hypot(i - 1, j - 1) < 5) return [x + i + 0.5, y + j + 0.5]; return null; };
    such: for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) if (g.canPlace('kontor', x, y, 0, true).ok) {
      const at = wasser(x, y); if (!at) continue;
      s.x = at[0]; s.y = at[1]; if (!g.canPlace('kontor', x, y).ok) continue;
      u.build.setMode({ kind: 'build', type: 'kontor', gx: x, gy: y, has: true }); window.__bau = [x, y]; window.__schau({ x, y }, 24); break such;
    }
    u.build.confirm();
  });
  await page.waitForTimeout(500);
  await foto('siedeln-frage');
  check(`${w}: Siedeln bei den Piraten: Rückfrage nennt die verlorene Ruhe`, await page.evaluate(() => !!window.__bau) && /noch 20 Minuten in Ruhe/.test(await text('.box.ask')) && (await passt('.box.ask')) === '', await text('.box.ask'));
  await tipp('#askNo');
  check(`${w}: Abbrechen: nichts gebaut, Schutz bleibt`, await page.evaluate(() => { const g = window.__game(); return !g.buildings.some((b) => b.owner === 0 && b.island === window.__n.island) && g.players[0].protectedUntil > g.time + 1000; }));
  await page.evaluate(() => { const u = window.__ui, s = window.__schiff; u.build.setMode({ kind: 'none' }); s.slots[1] = { g: null, n: 0 }; s.slots[2] = { g: null, n: 0 }; [s.x, s.y] = window.__alt; u.selectShip(s); u.piraten.open(s); });
  await page.waitForTimeout(300);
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
  await page.evaluate(() => { window.__ui.inselkarte.show(window.__n.island); window.__ui.inselkarte.rest = 1e9; });
  const sieg = await page.evaluate(() => { const g = window.__game(); let i = 0; for (; i < 120 && g.byId.has(window.__n.id); i++) window.__lauf(1); return { i, weg: !g.byId.has(window.__n.id), t: document.body.textContent.includes('ist zerstört! Beute') }; });
  await page.waitForTimeout(900);
  check(`${w}: offene Inselkarte nennt das zerstörte Nest nicht mehr`, await page.evaluate(() => { const k = window.__ui.inselkarte; k.update(); return k.shown === window.__n.island && !/Pirat/.test(document.getElementById('inselkarte').textContent); }));
  await page.evaluate(() => window.__ui.inselkarte.hide());
  await page.waitForTimeout(400);
  await foto('zerstoert');
  const meld = await page.evaluate(() => [...document.querySelectorAll('#logToasts .ltoast')].map((e) => { const s = e.querySelector('.tx'), r = e.getBoundingClientRect(); return { t: e.textContent, rot: e.classList.contains('imp'), ganz: s.scrollHeight <= s.clientHeight + 1 && s.scrollWidth <= s.clientWidth + 1 && r.top >= 0 }; }));
  check(`${w}: keine alte Nest-Meldung mehr, die Beute steht ganz da`, !meld.some((x) => x.rot && /Pirat/.test(x.t)) && meld.some((x) => /ist zerstört! Beute: .* Taler.*Neue Piraten kommen nicht mehr\./.test(x.t) && x.ganz), JSON.stringify(meld));
  check(`${w}: Nest zerstört, Beute gemeldet`, sieg.weg && sieg.t, JSON.stringify(sieg));
  await page.evaluate(() => window.__ui.diplomacy.open(window.__game().players.find((q) => q.pirate).id));
  check(`${w}: Diplomatie: keine neuen Piraten mehr`, /Nest ist zerstört/.test(await text('.dinfo')));
  // Neues oder geladenes Spiel: keine Meldungen des alten mehr
  const rest = await page.evaluate(() => { const u = window.__ui; u.toast('🏴‍☠️ Piraten haben die Probe überfallen!', 'bad'); const vor = document.querySelectorAll('#logToasts .ltoast').length; u.setGame(window.__game()); return [vor, document.querySelectorAll('#logToasts .ltoast').length]; });
  check(`${w}: neues Spiel räumt alte Meldungen weg`, rest[0] > 0 && rest[1] === 0, JSON.stringify(rest));
  await ctx.close();
}
console.log(`FEHLER: ${errs.length ? errs.join(' | ') : 'keine'}`);
console.log(fails || errs.length ? `${fails} Prüfungen fehlgeschlagen` : 'Alle Prüfungen bestanden');
await browser.close(); server.close();
process.exit(fails || errs.length ? 1 : 0);
