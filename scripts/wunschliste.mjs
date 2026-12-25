// Prüfung der Wunschliste des Nutzers im Browser, mit echten Fingertipps und absichtlich langsamem Netz:
// Jede Modelldatei kommt erst nach 4 Sekunden (einzelne noch später oder erst nach Fehlern).
//   1. Nie ein altes Klötzchen-Gebäude: Vorschau, Bau, geladener Spielstand, Aufstieg, Schiffe; Fehler beim Laden
//   2. Ehrliche Zufriedenheit: fehlende Ware = kein 😊, kein grüner Balken, klare Worte; Spielwert merkt es bald
//   3. Inselinfo: Karte beim Anfahren bleibt, macht sich beim Bauen klein; Inselschild; Weltkarte
//   4. Marktplatz: Lager der Insel ohne Wischen zu sehen, Nahrung zuerst
//   5. Drehen: ⟳ beim Bauen und im Infofenster; Kontor, Werft, Fischer sagen, warum nicht
// Aufruf (nach npx vite build && node scripts/artifact.mjs):  PORT=4195 node scripts/wunschliste.mjs <Bilder-Ordner> [852|667]
// Erwartung: „Alle Prüfungen bestanden“.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2] || 'shots', port = Number(process.env.PORT || 4195), VERZUG = 4000;
mkdirSync(out, { recursive: true });
if (!existsSync('dist/artifact.html')) { console.error('Erst bauen: npx vite build && node scripts/artifact.mjs'); process.exit(2); }

// ---------- Server: Seite sofort, Modelle langsam ----------
/** angehaltene Dateien (kommen erst nach frei()), Zahl der nächsten Fehlversuche je Datei */
const halt = new Set(), warten = [], fehler = new Map();
const frei = (...n) => { for (const x of n) halt.delete(x); for (const w of warten.splice(0)) if (halt.has(w.n)) warten.push(w); else w.go(); };
const server = createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  if (!u.startsWith('/models/')) { r.writeHead(200, { 'content-type': 'text/html' }); r.end(readFileSync('dist/artifact.html')); return; }
  const f = `dist/artifact-models/${u.slice(8).replace(/\.\./g, '')}`, n = u.slice(8).split('.')[0];
  const go = () => {
    const x = fehler.get(n) ?? 0;
    if (x > 0) { fehler.set(n, x - 1); r.writeHead(503); r.end(); return; }
    if (!existsSync(f)) { r.writeHead(404); r.end(); return; }
    r.writeHead(200, { 'content-type': f.endsWith('.json') ? 'application/json' : 'text/plain' }); r.end(readFileSync(f));
  };
  setTimeout(() => { if (halt.has(n)) warten.push({ n, go }); else go(); }, n === 'manifest' ? VERZUG / 2 : VERZUG);
}).listen(port);

let fails = 0;
const errs = [];
const check = (name, ok, info = '') => { if (!ok) fails++; console.log(`${ok ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`); };
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });

/** Wächter im Spiel: schaut laufend nach, ob irgendwo ein altes Ersatzmodell zu sehen ist, obwohl es ein echtes gibt */
const WAECHTER = () => {
  window.__alt = [];
  const hat = new Set(['haus', 'kontor', 'kapelle', 'wirtshaus', 'schule', 'kirche', 'theater', 'hochschule', 'holzfaeller', 'fischer', 'schweinezucht', 'getreidefarm', 'muehle', 'baeckerei', 'schaffarm', 'weingut',
    'tabakplantage', 'zuckerrohrplantage', 'brauerei', 'tabakwaren', 'erzschmelze', 'kanonengiesserei', 'werft', 'grosswerft', 'holzturm', 'wachturm', 'burg', 'grosseburg', 'festung', 'triumphbogen', 'huette', 'haeuptling',
    'markt', 'weberei', 'jagdhuette', 'fleischerei', 'steinbruch', 'erzmine', 'tiefeErzmine', 'goldmine', 'schmiede', 'schwertschmiede', 'buechsenmacher', 'schneiderei', 'goldschmied', 'rumbrennerei', 'badehaus',
    'gewuerzplantage', 'kakaoplantage', 'baumwollplantage', 'feuerwehr', 'arzt', 'galgen', 'denkmal']);
  const see = () => {
    const v = window.__view, g = window.__game?.();
    if (!v || !g || window.__waechterAus) return;
    for (const b of g.buildings) { const w = v.views.get(b.id); if (w && hat.has(b.type) && !w.glbKey && !w.site) window.__alt.push(`Gebäude ${b.type}`); }
    const k = v.ghostKey ?? ''; if (k.endsWith('|code') && hat.has(k.split('|')[0])) window.__alt.push(`Vorschau ${k}`);
    for (const s of v.ships?.views?.values() ?? []) if (s.sink === undefined && !s.real) window.__alt.push('Schiff');
  };
  setInterval(see, 60);
};

for (const [w, h] of [[852, 393], [667, 375]].filter(([w]) => !process.argv[3] || Number(process.argv[3]) === w)) {
  console.log(`\n===== ${w} × ${h} =====`);
  halt.clear(); fehler.clear();
  halt.add('kontor'); halt.add('schiff-handel');
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  page.setDefaultTimeout(60000);
  page.on('pageerror', (e) => errs.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/ERR_|fonts|503/.test(m.text())) errs.push(m.text()); });
  await page.route('**/fonts.g*.com/**', (r) => r.abort());
  await page.addInitScript(WAECHTER);
  const bild = async (n) => { await page.waitForTimeout(350); await page.screenshot({ path: `${out}/wunsch-${n}-${w}.png` }); };
  const J = (f, a) => page.evaluate(f, a);
  /** Bildpunkt eines Feldes */
  const px = (x, y) => J(([x, y]) => {
    const v = window.__view, c = v.camera; v.updateCamera(); c.updateMatrixWorld();
    const p = new c.position.constructor(x, v.terrain.heightAt(x, y), y).project(c), r = v.renderer.domElement.getBoundingClientRect();
    return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height];
  }, [x, y]);
  /** Tipp auf die Karte: Druck und Loslassen im selben Augenblick (die langsame Testgrafik würde aus einem echten Tipp ein
   *  langes Drücken machen); liegt dort ein Knopf oder Fenster über der Karte, zählt der Tipp nicht */
  const tippFeld = async (x, y) => {
    const auf = await J(([px, py]) => {
      const c = document.querySelector('#c'), e = document.elementFromPoint(px, py);
      if (e !== c) return e?.id || e?.className || 'nichts';
      for (const type of ['pointerdown', 'pointerup']) c.dispatchEvent(new PointerEvent(type, { pointerId: 9, clientX: px, clientY: py, bubbles: true, pointerType: 'touch', isPrimary: true, button: 0 }));
      return '';
    }, await px(x, y));
    if (auf) check('Tipp auf die Karte trifft die Karte', false, `verdeckt von ${auf}`);
    await page.waitForTimeout(420);
    for (let w = 0; w < 40 && await J(() => !!window.__ui.build?.pending); w++) await page.waitForTimeout(100);
  };
  const blick = (x, y, d) => J(([x, y, d]) => { const r = window.__view.rig; r.tx = x; r.tz = y; r.dist = d; window.__view.updateCamera(); }, [x, y, d]);
  const tipp = async (sel) => { await page.tap(sel); await page.waitForTimeout(350); };
  /** Tipp auf einen Knopf der Fußleiste oder Karte genau dort, wo er zu sehen ist: Prüft auch, dass nichts darüberliegt */
  const obenauf = (sel) => J((sel) => { const e = document.querySelector(sel); if (!e) return 'fehlt'; const r = e.getBoundingClientRect(); if (!r.width) return 'unsichtbar'; const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return e === t || e.contains(t) ? 'ja' : `verdeckt von ${t?.id || t?.className}`; }, sel);
  const rect = (sel) => J((sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return r.width ? { l: r.left, r: r.right, t: r.top, b: r.bottom } : null; }, sel);
  const lap = (a, b) => !!a && !!b && a.l < b.r - 1 && b.l < a.r - 1 && a.t < b.b - 1 && b.t < a.b - 1;
  const warteAuf = (f, a, ms = 60000) => page.waitForFunction(f, a, { timeout: ms }).then(() => true, () => false);
  const bereit = () => page.waitForFunction(() => window.__view && window.__ui && window.__game && !window.__view.preparing, null, { timeout: 240000 });

  await page.goto(`http://localhost:${port}/`);
  await bereit();
  if (await page.$('#hClose')) await tipp('#hClose');

  // ---------- 1. Schiff und Kontor-Vorschau, solange die Modelle noch laden ----------
  const s0 = await J(() => { const v = window.__view, s = [...v.ships.views.values()][0]; return { echt: s.mesh.children.length, unsichtbar: s.mesh.material.colorWrite === false, fahne: s.flag.visible && s.flag.scale.x > 2, umriss: s.mesh.children.some((c) => c.material?.color?.getHex?.() === 0xf4ead2 && c.visible), wartet: v.lib.waitingOther('schiff-handel') }; });
  check('Schiff lädt noch: Umriss auf dem Wasser und große Fahne, kein altes Schiff', s0.wartet && s0.unsichtbar && s0.fahne && s0.umriss, JSON.stringify(s0));
  await bild('1a-schiff-laedt');
  frei('schiff-handel');
  check('Schiffsmodell da: echtes Schiff', await warteAuf(() => !window.__view.lib.waitingOther('schiff-handel') && [...window.__view.ships.views.values()][0]?.mesh.children.length >= 4 && ![...window.__view.ships.views.values()][0].mesh.children.some((c) => c.material?.color?.getHex?.() === 0xf4ead2)));

  // Schiff vor eine Küste mit Platz fürs Kontor setzen (Anfahrt abgekürzt), Insel anfahren
  const ort = await J(() => {
    const g = window.__game(); g.players[0].money = 60000;
    const il = g.islands.find((i) => i.heimat) ?? g.islands[0];
    // suchen, als wäre die Insel schon bekannt: In manchen Welten ist am Start noch kein Bauplatz aufgedeckt
    const bekannt = g.seen.slice(); g.seen.fill(1);
    let best = null;
    for (let y = il.y0; y <= il.y1; y++) for (let x = il.x0; x <= il.x1; x++) {
      if (g.islandOf[g.idx(x, y)] !== il.id || !g.canPlace('kontor', x, y, 0, true).ok) continue;
      let n = 0; for (let j = -9; j <= 9; j++) for (let i = -9; i <= 9; i++) if (g.inMap(x + i, y + j) && g.tiles[g.idx(x + i, y + j)] !== 0 && g.tiles[g.idx(x + i, y + j)] !== 4) n++;
      const s = n - Math.abs(y - il.y1) * 0.5;
      if (!best || s > best.s) best = { x, y, s };
    }
    g.seen.set(bekannt);
    const r = g.ring({ type: 'kontor', x: best.x, y: best.y }).filter(([x, y]) => g.tiles[g.idx(x, y)] === 0).sort((a, b) => b[1] - a[1])[0];
    const sh = g.myShips()[0]; sh.x = r[0] + 0.5; sh.y = r[1] + 0.5; sh.path = [];
    for (let y = best.y - 14; y < best.y + 17; y++) for (let x = best.x - 14; x < best.x + 17; x++) if (g.inMap(x, y)) g.seen[g.idx(x, y)] = 1;
    window.__view.onSeen();
    return { x: best.x, y: best.y, il: il.id, name: il.name, sx: sh.x, sy: sh.y };
  });
  await blick(ort.x + 1.5, ort.y + 1.5, 24);

  // ---------- 3. Inselkarte beim Anfahren ----------
  check('Inselkarte erscheint beim Anfahren', await warteAuf((n) => { const k = document.getElementById('inselkarte'); return !k.classList.contains('hidden') && k.textContent.includes(n); }, ort.name, 45000));
  await page.waitForTimeout(12000);
  check('… und steht nach 12 Sekunden noch da', !(await J(() => document.getElementById('inselkarte').classList.contains('hidden'))));
  await bild('3a-anfahrt');

  // Kontor platzieren: Schiff antippen, „Kontor bauen“, Küste antippen
  await tippFeld(ort.sx, ort.sy);
  const kb = await J(() => { const b = [...document.querySelectorAll('#info button')].find((x) => /Kontor/.test(x.textContent)); if (b) b.id ||= 'pruefKontor'; return b?.id ?? null; });
  check('Schiffsfenster mit „Kontor bauen“', !!kb);
  if (kb) await tipp(`#${kb}`); else await J(() => window.__ui.setMode({ kind: 'build', type: 'kontor', gx: 0, gy: 0, has: false }));
  await page.waitForTimeout(700);
  await blick(ort.x + 1.5, ort.y + 1.5, 24);
  check('Beim Bauen macht sich die Inselkarte klein, das Schild bleibt', await warteAuf(() => document.getElementById('inselkarte').classList.contains('hidden') && !document.getElementById('inselschild').classList.contains('hidden'), null, 5000));
  await tippFeld(ort.x + 1.5, ort.y + 1.5);
  const g1 = await J(() => ({ key: window.__view.ghostKey, rahmen: window.__view.place.group.visible, has: window.__ui.mode.has }));
  check('Kontor-Vorschau lädt noch: Grundriss mit Rahmen', g1.key === 'kontor|grundriss' && g1.rahmen && g1.has, JSON.stringify(g1));
  const [sch, hin, btn] = [await rect('#inselschild'), await rect('#hint'), await rect('#hintBtns')];
  check('Schild verdeckt weder Bauhinweis noch Knöpfe', sch && !lap(sch, hin) && !lap(sch, btn), JSON.stringify({ sch, hin, btn }));
  await bild('1b-vorschau-laedt');
  // ---------- 5. Kontor: ⟳ grau, sagt warum ----------
  check('⟳ beim Kontor grau, aber da', await J(() => { const t = document.getElementById('hintTurn'); return !t.classList.contains('hidden') && t.classList.contains('fest') && /Drehen/.test(t.textContent); }));
  await tipp('#hintTurn');
  check('… Tipp sagt „immer zum Wasser“', await J(() => /Kontor.*Wasser/.test(document.getElementById('logToasts')?.textContent ?? '')));
  // Modell kommt an, solange die Vorschau steht
  frei('kontor');
  check('Kontor-Vorschau wechselt zum echten Modell', await warteAuf(() => window.__view.ghostKey === 'kontor|kontor:0', null, 30000));
  await bild('1c-vorschau-echt');
  await tipp('#hintOk');
  check('Kontor gebaut', await warteAuf(() => !!window.__game().kontor(), null, 5000));
  await J(() => { window.__ui.select(null); window.__ui.updateHud(); });
  await page.waitForTimeout(900);
  const k1 = await J(() => !document.getElementById('inselkarte').classList.contains('hidden'));
  check('Nach dem Bauen ist die Inselkarte wieder groß', k1);
  // … aber nur einmal: noch einmal bauen und mit ✕ abbrechen, dann bleibt sie klein und die Aufgabe wieder frei
  const einmal = await J(async () => {
    const ui = window.__ui, k = document.getElementById('inselkarte'), warte = (ms) => new Promise((r) => setTimeout(r, ms)), r = [];
    const vorher = ui.inselkarte.queue.splice(0); // Nachbarinseln, deren Karte noch aussteht, zählen hier nicht
    for (let i = 0; i < 2; i++) {
      ui.setMode({ kind: 'build', type: 'holzfaeller', gx: 0, gy: 0, has: false }); ui.updateHud(); await warte(600);
      document.getElementById('hintX')?.click(); if (ui.mode.kind !== 'none') ui.setMode({ kind: 'none' }); ui.updateHud(); await warte(900);
      r.push(k.classList.contains('hidden'));
    }
    ui.inselkarte.queue.push(...vorher); ui.updateHud();
    return r;
  });
  check('… und das nur einmal: nach dem nächsten Bauen bleibt sie klein', einmal.every(Boolean), JSON.stringify(einmal));
  // alle wartenden Karten wegtippen (nahe beieinander liegende Inseln)
  for (let i = 0; i < 4 && await J(() => !document.getElementById('inselkarte').classList.contains('hidden')); i++) { await tipp('#inselkarte .ikx'); await page.waitForTimeout(500); }

  // ---------- 3. Schild auf der eigenen Insel ----------
  const sd = await J(() => { const s = document.getElementById('inselschild'); const r = s.getBoundingClientRect(); return { da: !s.classList.contains('hidden'), text: s.textContent, h: Math.round(r.height) }; });
  check('Inselschild auf der eigenen Insel: Name und was es gibt', sd.da && sd.text.includes(ort.name) && /gibt es/.test(sd.text) && sd.h >= 44, JSON.stringify(sd));
  check('Schild ist frei antippbar', (await obenauf('#inselschild')) === 'ja', await obenauf('#inselschild'));
  await bild('3b-schild');
  await tipp('#inselschild');
  check('Tipp auf das Schild öffnet die Inselkarte', await J((n) => { const k = document.getElementById('inselkarte'); return !k.classList.contains('hidden') && k.textContent.includes(n) && /Im Berg|Berg/.test(k.textContent); }, ort.name));
  await J(() => window.__ui.inselkarte.hide()); await page.waitForTimeout(500);
  // eine Pflanze mit halbem Ertrag gibt es nicht auf jeder Heimatinsel: hier fest vorgeben
  await J((il) => { const f = window.__game().islands[il].frucht, k = Object.keys(f).find((x) => f[x] === 0) ?? Object.keys(f)[0]; f[k] = 50; }, ort.il);
  await tipp('#mapBtn');
  const wl = await J(() => [...document.querySelectorAll('#wmCard [data-wisl]')].map((b) => b.textContent.trim()));
  check('Weltkarte: entdeckte Inseln als Knöpfe', wl.length >= 1 && wl.some((t) => t.includes(ort.name)), wl.join(' | '));
  const leg = await J(() => ({ text: [...document.querySelectorAll('#wmCard .legend')].map((x) => x.textContent).join(' '), halb: document.querySelectorAll('#wmCard .wisl .ikz.halb sub').length }));
  const soll = await J(() => { const g = window.__game(); return [...document.querySelectorAll('#wmCard [data-wisl]')].reduce((n, b) => n + Object.values(g.islands[Number(b.dataset.wisl)].frucht).filter((p) => p > 0 && p < 100).length, 0); });
  check('Weltkarte: Legende erklärt Stein und ½, halb wachsende Pflanzen tragen ½', /🪨 Stein/.test(leg.text) && /½ =/.test(leg.text) && soll > 0 && leg.halb === soll, `${leg.halb} von ${soll} halb`);
  await bild('3c-weltkarte');
  await J(() => { const s = document.querySelector('#worldMap .wside'); if (s) s.scrollTop = s.scrollHeight; }); await bild('3d-weltkarte-legende'); await J(() => { const s = document.querySelector('#worldMap .wside'); if (s) s.scrollTop = 0; });
  await tipp(`#wmCard [data-wisl="${ort.il}"]`);
  check('… Tipp zeigt die Vorkommen', await J((n) => document.getElementById('wmCard').textContent.includes(n) && !!document.querySelector('#wmCard .ikberg'), ort.name));
  await tipp('#wmX');

  // ---------- 1. Bauen mit langsamem Modell: Baustelle ----------
  halt.add('kapelle');
  await J(() => { const g = window.__game(), l = g.lagerOf(0, g.kontor().island); for (const k of ['holz', 'werkzeug', 'stein', 'nahrung']) l[k] = 30; for (const t of ['markt', 'kapelle', 'schaffarm', 'weberei', 'werft', 'holzfaeller', 'fischer', 'haus']) g.unlocked.add(t); g.quest = 99; window.__ui.updateHud(); });
  const platz = (type, von = 0) => J(([type, von]) => {
    const g = window.__game(), [cx, cy] = g.center(g.kontor()), s = window.__maße?.[type];
    let best = null;
    for (let y = Math.floor(cy - 12); y < cy + 12; y++) for (let x = Math.floor(cx - 12); x < cx + 12; x++) { if (!g.canPlace(type, x, y).ok) continue; const d = Math.hypot(x - cx, y - cy); if (d < von) continue; if (!best || d < best[2]) best = [x, y, d]; }
    void s; return best;
  }, [type, von]);
  let p = await platz('kapelle', 5);
  await blick(p[0] + 1, p[1] + 1, 18);
  const cat = await J(() => { const c = window.__ui.build; return document.querySelector('#hud .cat:not(.hidden)[data-cat="oeffentlich"]') ? 'oeffentlich' : (void c, null); });
  await tipp(`#hud .cat[data-cat="${cat ?? 'oeffentlich'}"]`);
  await tipp('#buildPanel .card[data-type="kapelle"]');
  await tippFeld(p[0] + 1, p[1] + 1);
  check('Kapelle lädt: Grundriss statt Klötzchen', (await J(() => window.__view.ghostKey)) === 'kapelle|grundriss');
  const r0 = await J(() => window.__view.ghost.rotation.y);
  check('⟳ mit Beschriftung „Drehen“, frei antippbar', (await obenauf('#hintTurn')) === 'ja' && await J(() => /Drehen/.test(document.getElementById('hintTurn').textContent) && !document.getElementById('hintTurn').classList.contains('fest')));
  await tipp('#hintTurn');
  const r90 = await J(() => window.__view.ghost.rotation.y);
  check('⟳ dreht die Vorschau um eine Vierteldrehung', Math.abs(Math.abs(Math.atan2(Math.sin(r90 - r0), Math.cos(r90 - r0))) - Math.PI / 2) < 0.01, `${r0.toFixed(2)} → ${r90.toFixed(2)}`);
  await tipp('#hintOk');
  await page.waitForTimeout(1600);
  const site = await J(() => { const g = window.__game(), b = g.buildings.find((x) => x.type === 'kapelle'); const v = b && window.__view.views.get(b.id); return { gebaut: !!b, site: v?.site, key: v?.glbKey }; });
  check('gebaut, Modell lädt noch: Baustelle mit Gerüst', site.gebaut && site.site && !site.key, JSON.stringify(site));
  await J(() => window.__ui.setMode({ kind: 'none' }));
  await bild('1d-baustelle');
  frei('kapelle');
  check('Modell da: aus der Baustelle wird die Kapelle', await warteAuf(() => { const b = window.__game().buildings.find((x) => x.type === 'kapelle'); return window.__view.views.get(b.id)?.glbKey === 'kapelle:0'; }, null, 30000));
  await page.waitForTimeout(1600);
  await bild('1e-fertig');

  // ---------- Stadt: Marktplatz, Häuser, Fischer, Werft ----------
  await J(() => { window.__ui.paused = true; window.__ui.inselkarte.hide(); });
  const stadt = await J(() => {
    const g = window.__game(), isl = g.kontor().island, l = g.lagerOf(0, isl);
    const near = (type, m, von = 0) => { let b = null; for (let y = Math.floor(m[1] - 14); y < m[1] + 14; y++) for (let x = Math.floor(m[0] - 14); x < m[0] + 14; x++) { if (!g.canPlace(type, x, y).ok) continue; const d = Math.hypot(x - m[0], y - m[1]); if (d >= von && (!b || d < b[2])) b = [x, y, d]; } if (!b) return null; for (const k of ['holz', 'werkzeug', 'stein']) l[k] = 30; g.place(type, b[0], b[1]); return g.buildingAt(b[0], b[1]); };
    const kap = g.buildings.find((x) => x.type === 'kapelle'), m = g.center(kap);
    const markt = near('markt', m, 3); const hs = []; for (let i = 0; i < 6; i++) { const x = near('haus', m, 2.5); if (x) hs.push(x.id); }
    const fi = near('fischer', g.center(g.kontor())), we = near('werft', g.center(g.kontor()));
    for (const id of hs.slice(0, 5)) { const x = g.byId.get(id); x.tier = 1; x.residents = 7; x.happy = 1; x.need = { nahrung: 1, stoff: 1, alkohol: 1 }; x.short = {}; x.demand = {}; g.ev.changed(x); }
    for (const k of Object.keys(l)) l[k] = 0;
    Object.assign(l, { nahrung: 24, holz: 18, werkzeug: 11, wolle: 6 });
    g.recompute?.();
    return { markt: markt?.id, haus: hs[0], fischer: fi?.id, werft: we?.id, hs };
  });
  check('Testaufbau: Marktplatz, Häuser, Fischer, Werft', stadt.markt && stadt.haus && stadt.fischer && stadt.werft, JSON.stringify(stadt));
  /** Gebäude mit echtem Tipp anwählen */
  const waehle = async (id) => {
    await J(() => window.__ui.select(null));
    const m = await J((id) => window.__game().center(window.__game().byId.get(id)), id);
    await blick(m[0], m[1], 16);
    await tippFeld(m[0], m[1]);
    if (await J((id) => window.__ui.selected?.id !== id, id)) await J((id) => window.__ui.select(window.__game().byId.get(id)), id);
    await page.waitForTimeout(500);
  };

  // ---------- 2. Ehrliche Zufriedenheit ----------
  await waehle(stadt.haus);
  const hz = await J(() => { const i = document.getElementById('infoBody'), b = i.querySelector('.bar i').style; return { text: i.innerText.replace(/\s+/g, ' ').slice(0, 260), breite: parseFloat(b.width), farbe: b.background }; });
  check('Haus ohne Stoffe und Alkohol: kein 😊', !hz.text.includes('😊'), hz.text);
  check('… Balken nicht voll und nicht grün', hz.breite <= 80 && !/rgb\(102, 204, 51\)|#6c3/.test(hz.farbe), `${hz.breite} %, ${hz.farbe}`);
  check('… sagt, was fehlt und dass die Zufriedenheit sinkt', /Stoffe/.test(hz.text) && /Alkohol/.test(hz.text) && /Zufriedenheit sinkt/.test(hz.text));
  check('… „Stoffe fehlen“, nicht „Stoffe fehlt“', await J(() => { const t = document.getElementById('info').innerText.replace(/\s+/g, ' '); return /Stoffe fehlen/.test(t) && !/Stoffe fehlt/.test(t); }));
  await bild('2a-haus');
  const merk = await J((id) => { const g = window.__game(), x = g.byId.get(id); let t = 0; while (t < 120 && x.happy >= 0.85) { g.tick(0.25); t += 0.25; } const nach = t, vor = x.residents; while (t < 120) { g.tick(0.25); t += 0.25; } return { nach, vor, bew: x.residents, stufe: x.tier, happy: x.happy }; }, stadt.haus);
  check('Spielwert merkt das leere Lager in höchstens 30 Sekunden', merk.nach <= 30, `nach ${merk.nach} s; nach 2 Minuten ${Math.round(merk.happy * 100)} % zufrieden`);
  check('… aber in 2 Minuten zieht niemand aus und kein Haus verfällt', merk.bew >= merk.vor && merk.stufe === 1, JSON.stringify(merk));
  if (await page.$('#pop')) {
    await J(() => { window.__ui.select(null); if (window.__ui.stats.ready) window.__ui.stats.open('einwohner'); });
    await page.waitForTimeout(500);
    const st = await J(() => { const c = [...document.querySelectorAll('.tcard')].find((x) => /Siedler$/.test(x.querySelector('.th b').textContent.trim())); return c?.textContent.replace(/\s+/g, ' ') ?? null; });
    check('Statistik: Siedler ohne 😊, mit „Es fehlt“', !!st && !st.includes('😊') && /Es fehlt/.test(st), st ?? 'kein Siedler-Kasten');
    await bild('2b-statistik');
    await J(() => window.__ui.closeModal());
  }

  // ---------- 4. Marktplatz ----------
  await J(() => { const g = window.__game(), l = g.lagerOf(0, g.kontor().island); Object.assign(l, { nahrung: 24, holz: 18, werkzeug: 11, wolle: 6, stoff: 0, alkohol: 0 }); });
  await waehle(stadt.markt);
  const ml = await J(() => {
    const body = document.getElementById('infoBody'), bb = body.getBoundingClientRect(), foot = document.querySelector('#info .ifoot')?.getBoundingClientRect();
    const unten = Math.min(bb.bottom, foot && foot.height ? foot.top : 1e9);
    const z = [...body.querySelectorAll('.gcell')].map((c) => ({ t: c.textContent.trim(), frei: c.getBoundingClientRect().top >= bb.top - 1 && c.getBoundingClientRect().bottom <= unten + 1 }));
    return { z, wisch: body.scrollTop, titel: body.innerText.split('\n').slice(0, 3).join(' | ') };
  });
  check('Marktplatz: Lager der Insel gleich oben, ohne Wischen', ml.z.length > 3 && ml.wisch === 0 && ml.z.slice(0, 4).every((c) => c.frei), ml.titel);
  check('… Nahrung zuerst, dann was da ist', /Nahrung/.test(ml.z[0]?.t) && ['Holz', 'Werkzeug', 'Wolle'].every((n) => ml.z.slice(1, 4).some((c) => c.t.includes(n))), ml.z.map((c) => c.t + (c.frei ? '' : ' (verdeckt)')).join(' · '));
  await bild('4-marktplatz');
  // ---------- 5. Drehen im Infofenster ----------
  check('Marktplatz: ⟳ Drehen im Infofenster', (await obenauf('#infoTurn')) === 'ja' && await J(() => /Drehen/.test(document.getElementById('infoTurn').textContent)));
  const vor = await J((id) => window.__view.views.get(id).mesh.rotation.y, stadt.markt);
  await tipp('#infoTurn');
  const nachher = await J((id) => window.__view.views.get(id).mesh.rotation.y, stadt.markt);
  check('… dreht das fertige Gebäude', Math.abs(nachher - vor) > 1, `${vor.toFixed(2)} → ${nachher.toFixed(2)}`);
  for (const [n, id] of [['Werft', stadt.werft], ['Fischer', stadt.fischer], ['Kontor', await J(() => window.__game().kontor().id)]]) {
    await waehle(id);
    // Kontor: im Reiter „Lager“ eine Zeile, der graue Knopf im Reiter „Ausbau“
    if (n === 'Kontor') { check('Kontor: Zeile „Dreht sich immer zum Wasser“ gleich beim Antippen', /Dreht sich immer zum Wasser/.test(await J(() => document.getElementById('info').innerText))); await bild('5-kontor-lager'); await tipp('#info [data-tab="ausbau"]'); }
    const f = await obenauf('#infoFest');
    if (f === 'ja') await tipp('#infoFest');
    const t = await J(() => ({ info: document.getElementById('info').innerText.replace(/\s+/g, ' '), toast: document.getElementById('logToasts')?.textContent ?? '' }));
    check(`${n}: grauer ⟳-Knopf sagt „immer zum Wasser“`, f === 'ja' && /Wasser/.test(t.info) && new RegExp(`${n}.*Wasser`).test(t.toast), f === 'ja' ? '' : f);
    await bild(`5-${n.toLowerCase()}`);
  }

  // ---------- 1. Aufstieg und geladener Spielstand ----------
  halt.add('haus-3');
  await J((id) => { const g = window.__game(), x = g.byId.get(id); window.__ui.select(null); x.tier = 3; g.ev.changed(x); }, stadt.haus);
  await page.waitForTimeout(700);
  check('Aufstieg, Modell lädt noch: das bisherige Haus bleibt stehen', /^haus:[012]$/.test(await J((id) => window.__view.views.get(id)?.glbKey ?? '', stadt.haus)));
  frei('haus-3');
  check('… dann das neue Haus', await warteAuf((id) => window.__view.views.get(id)?.glbKey === 'haus:3', stadt.haus, 30000));
  const alt1 = await J(() => [...new Set(window.__alt)]);
  check('Bis hier war nirgends ein altes Ersatzmodell zu sehen', alt1.length === 0, alt1.join(', '));
  for (const n of ['kontor', 'haus-0', 'haus-1', 'haus-2', 'haus-3', 'fischer', 'kapelle', 'schiff-handel']) halt.add(n);
  // Werft: kommt nach zwei Fehlern doch noch; Fischer: lange kein Netz (bleibt Baustelle, nie das alte Modell)
  fehler.set('werft', 2); halt.delete('fischer'); fehler.set('fischer', 99);
  await J(async () => { window.__game().save(); await new Promise((r) => setTimeout(r, 2500)); });
  await page.reload();
  await bereit();
  await page.waitForTimeout(500);
  const ld = await J(() => { const g = window.__game(), r = {}; for (const b of g.buildings) { const v = window.__view.views.get(b.id); (r[b.type] ??= []).push(v?.site ? 'Baustelle' : v?.glbKey ?? 'Code'); } return r; });
  check('Spielstand geladen: Kontor und Häuser als Baustelle, solange sie laden', ld.kontor?.[0] === 'Baustelle' && ld.haus?.every((x) => x === 'Baustelle'), JSON.stringify(ld));
  const k0 = await J(() => window.__game().center(window.__game().kontor()));
  await blick(k0[0], k0[1], 26);
  await bild('1f-geladen-laedt');
  const altW = await J(() => [...new Set(window.__alt)]);
  frei('kontor', 'haus-0', 'haus-1', 'haus-2', 'haus-3', 'kapelle', 'schiff-handel');
  check('… dann überall echte Modelle', await warteAuf(() => { const g = window.__game(); return g.buildings.filter((b) => ['kontor', 'haus', 'kapelle'].includes(b.type) && b.owner === 0).every((b) => window.__view.views.get(b.id)?.glbKey); }, null, 40000));
  check('Werft: nach zwei Ladefehlern still erneut versucht, dann echt', await warteAuf(() => { const b = window.__game().buildings.find((x) => x.type === 'werft'); return window.__view.views.get(b.id)?.glbKey === 'werft:0'; }, null, 40000));
  check('Auch beim Laden kein altes Ersatzmodell', altW.length === 0, altW.join(', '));
  for (let i = 0; i < 90 && (fehler.get('fischer') ?? 0) > 93; i++) await page.waitForTimeout(1000);
  const fi = await J(() => { const b = window.__game().buildings.find((x) => x.type === 'fischer'), v = window.__view.views.get(b.id); return { site: !!v.site, glb: v.glbKey ?? null, alt: [...new Set(window.__alt)] }; });
  check('Fischer: lässt sich lange nicht laden – bleibt Baustelle, nie das alte Modell', fi.site && !fi.glb && !fi.alt.length && (fehler.get('fischer') ?? 0) <= 93, `${99 - (fehler.get('fischer') ?? 0)} Versuche, ${JSON.stringify(fi)}`);
  fehler.delete('fischer');
  check('… und sobald es geht, doch das echte', await warteAuf(() => { const b = window.__game().buildings.find((x) => x.type === 'fischer'); return window.__view.views.get(b.id)?.glbKey === 'fischer:0'; }, null, 60000));
  await page.waitForTimeout(2200);
  await bild('1g-geladen-fertig');
  await ctx.close();
}
check('keine Fehler im Browser', errs.length === 0, errs.slice(0, 5).join(' | '));
console.log(fails ? `\n${fails} Prüfung(en) fehlgeschlagen` : '\nAlle Prüfungen bestanden');
await browser.close();
server.close();
process.exit(fails ? 1 : 0);
