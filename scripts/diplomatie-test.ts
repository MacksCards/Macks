// Prüft die Diplomatie (src/diplomatie.ts, Paket M2) ohne Browser: Stimmung mit Gründen, Handelsvertrag (anbieten, annehmen,
// ablehnen, kündigen), Handel am Kontor des Partners von Hand und als Route, Besuche seiner Schiffe, Geschenke, Tribut,
// Frieden, Spielstand (neu und alt) und Versuche, mit Hin- und Herhandeln oder Schenken Gewinn zu machen.
// Ausführen im Projektordner:
//   npx esbuild scripts/diplomatie-test.ts --bundle --platform=node --outfile=/tmp/diplomatie-test.cjs && node /tmp/diplomatie-test.cjs
// scripts/daten/stand-vor-nest.json: Spielstände aus dem Spiel VOR dieser Änderung.
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { gunzipSync } from 'zlib';
import ALT from './daten/stand-vor-nest.json';
import { persoenlichkeit, type Brain } from '../src/ai';
import { atWar, declareWar, defenseAdvice, kannSichWehren, makePeace, peacePrice, tickAIMilitary } from '../src/combat';
import { GOODS, PRICES, SHIPS, type GoodId } from '../src/data';
import {
  TRIBUT_RUHE, angebot, angebotAblehnen, besaenftigt, forderung, friedenSchliessen, geschenkGrenze, geschenkWirkung, handelsfahrt, kannFragen, partnerAm,
  partnerHandel, partnerKontor, partnerPreis, preisliste, schenken, stimmungVon, tributAblehnen, tributZahlen, vertrag, vertragAnbieten,
} from '../src/diplomatie';
import { Game, HUMAN, type Building, type Player, type SaveData, type Ship } from '../src/game';
import { basePrice, defaultOrder, dockAt, orders, priceRange, route, routeCheck, setOrder, setRoute, startRoute } from '../src/trade';
import { metRival } from '../src/stats';
import { important } from '../src/ueberblick';

declare const process: { exitCode?: number };
declare const Buffer: { from(s: string, enc: string): Uint8Array };

let fails = 0;
const check = (name: string, ok: boolean, info = '') => { if (!ok) fails++; console.log(`${ok ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`); };
const run = (g: Game, sec: number, dt = 0.25) => { for (let i = 0; i < sec / dt; i++) g.tick(dt); };
const lauscher = (g: Game) => { const out: string[] = []; g.ev.message = (t: string) => { out.push(t); }; return out; };
const lesen = (gz: string) => JSON.parse(new TextDecoder().decode(gunzipSync(Buffer.from(gz, 'base64')))) as SaveData;
const kopie = (g: Game) => Game.fromSave(JSON.parse(JSON.stringify(g.serialize())) as SaveData);
/** gewachsene Welt nach 45 Minuten (alter Spielstand); die Gegner stehen still, wenn ruhig */
function spiel(ruhig = true) {
  const g = Game.fromSave(lesen(ALT.spaet)), msg = lauscher(g);
  g.seen.fill(1); g.pirateT = 1e9;
  g.ships = g.ships.filter((s) => !g.players[s.owner]?.pirate);
  if (ruhig) for (const p of g.players) if (p.ai && p.brain) still.add(p);
  g.players[HUMAN].money = 20000;
  return { g, msg };
}
const still = new Set<Player>();
const id = (g: Game, c: string) => g.players.find((p) => p.ai && !p.pirate && persoenlichkeit(p).id === c)!.id;
const schiff = (g: Game, at: [number, number]): Ship => {
  const s: Ship = { id: g.nextId++, type: 'handel_gross', owner: HUMAN, name: 'Probe', x: at[0], y: at[1], dir: 0, path: [], slots: [1, 2, 3, 4, 5, 6].map(() => ({ g: null, n: 0 })), hp: SHIPS.handel_gross.hp, troops: [] };
  g.ships.push(s);
  return s;
};
const kontorVon = (g: Game, o: number) => g.kontor(o, (g.players[o].brain as Brain).island)!;
const sum = (g: Game) => g.players.reduce((n, p) => n + (p.trader ? 0 : p.money), 0);
function eigenesKontor(g: Game): Building {
  const da = g.kontor(HUMAN); if (da) return da;
  const isl = g.islands.find((i) => i.heimat)!;
  for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) if (g.canPlace('kontor', x, y, HUMAN, true).ok) { const b = g.placeNeutral('kontor', x, y, HUMAN)!; if (dockAt(g, b)) return b; g.forceRemove(b); }
  throw new Error('kein Kontor');
}

// ---------- 1. Preise: nie Gewinn durch Hin- und Herhandeln ----------
{
  let schlecht = '', haendler = '';
  for (const { id: w } of GOODS) {
    const p = partnerPreis(w);
    if (!p) continue;
    if (p.verkaufen >= p.kaufen) schlecht += ` ${w}`;
    const b = PRICES[w]!;
    // höchster Preis, den der freie Händler je zahlt, und niedrigster, zu dem er je verkauft (Auftragspreise sind begrenzt)
    const zahlt = Math.min(Math.floor(b.kaufen * 1.15 * 0.85), priceRange(w, false)[1]); // Marktschwankung +15 %, Abschlag 15 %
    if (zahlt > p.kaufen) haendler += ` ${w}:${zahlt}>${p.kaufen}`;
    if (p.verkaufen > b.kaufen * 0.765) haendler += ` ${w}:${p.verkaufen}`;
  }
  check('Partner verkauft jede Ware teurer, als er sie kauft', !schlecht, schlecht);
  check('Preise liegen zwischen denen des freien Händlers (kein Weiterverkauf mit Gewinn)', !haendler, haendler);
  check('Waffen handelt der Partner nicht', !partnerPreis('schwerter') && !partnerPreis('musketen') && !partnerPreis('kanonen'));
}

// ---------- 2. Stimmung mit Gründen ----------
{
  const { g } = spiel(), H = id(g, 'haendler'), E = id(g, 'eroberin'), B = id(g, 'baumeister');
  check('Charakter wirkt: Händler freundlicher als Eroberin', stimmungVon(g, H).wert > stimmungVon(g, E).wert, [H, B, E].map((x) => `${g.players[x].name}: ${stimmungVon(g, x).wort}`).join(', '));
  check('immer mindestens ein Grund in ganzen Sätzen', [H, E, B].every((x) => { const s = stimmungVon(g, x); return s.gruende.length > 0 && s.gruende.every((r) => /\.$/.test(r.text)); }), stimmungVon(g, E).gruende.map((x) => x.text).join(' '));
  const vor = stimmungVon(g, H).wert;
  (g.players[H].brain as Brain).aerger = 60; (g.players[H].brain as Brain).anlass = 'weil deine Soldaten auf seinem Land stehen';
  const s = stimmungVon(g, H);
  check('Ärger drückt die Stimmung und steht als wichtigster Grund da', s.wert < vor - 20 && /Soldaten/.test(s.gruende[0].text), s.gruende[0].text);
  (g.players[H].brain as Brain).aerger = 0;
  declareWar(g, HUMAN, H);
  check('Krieg: feindselig', stimmungVon(g, H).wort === 'feindselig' && /Krieg/.test(stimmungVon(g, H).gruende[0].text));
  makePeace(g, HUMAN, H);
  const n = stimmungVon(g, H).wert; g.time += 3600; const m = stimmungVon(g, H).wert;
  check('nach dem Frieden bleibt Groll, der mit der Zeit vergeht', n < vor && m > n, `${vor} → ${n} → ${m}`);
}

// ---------- 3. Vertrag anbieten ----------
{
  const { g, msg } = spiel(), H = id(g, 'haendler'), E = id(g, 'eroberin');
  const r = vertragAnbieten(g, H);
  check('der Händler nimmt bei guter Stimmung an', r.ok && vertrag(g, H), r.text);
  const e = vertragAnbieten(g, E);
  check('die Eroberin lehnt anfangs ab – mit Begründung', !e.ok && !vertrag(g, E) && /lehnt ab: .{10,}/.test(e.text), e.text);
  check('gleich noch einmal fragen geht nicht', !kannFragen(g, E).ok, kannFragen(g, E).reason);
  g.time += 301;
  check('nach fünf Minuten wieder', kannFragen(g, E).ok);
  vertragAnbieten(g, E);
  let n = 0; while (!vertrag(g, E) && n++ < 12) { const s = schenken(g, E, 1000); if (!s.ok) break; vertragAnbieten(g, E); }
  check('nach Geschenken nimmt auch sie an', vertrag(g, E), `${n} × 1 000 Taler`);
  declareWar(g, HUMAN, H);
  check('Krieg beendet den Vertrag, mit Meldung', !vertrag(g, H) && msg.some((t) => /Handelsvertrag .* beendet/.test(t)));
  check('im Krieg kein Vertrag', !kannFragen(g, H).ok && !vertragAnbieten(g, H).ok, kannFragen(g, H).reason);
  // kündigen
  (g.players[E].brain as Brain).aerger = 100; (g.players[E].brain as Brain).anlass = 'weil du ein Kontor auf seiner Insel gebaut hast';
  g.time += 6000;
  (g.players[E].brain as Brain).aerger = 100;
  run(g, 3);
  const k = msg.find((t) => /kündigt den Handelsvertrag/.test(t));
  check('wer sehr verärgert ist, kündigt den Vertrag und sagt warum', !vertrag(g, E) && !!k, k);
}

// ---------- 4. Handel am Kontor des Partners ----------
{
  const { g } = spiel(), H = id(g, 'haendler'), k = kontorVon(g, H), p = g.players[H], me = g.players[HUMAN];
  const at = dockAt(g, k)!, s = schiff(g, at), l = g.lagerOf(H, k.island)!;
  check('ohne Vertrag kein Handel', partnerAm(g, s) === null && partnerKontor(g, k) === null && !partnerHandel(g, s, k, 'holz', 5).tons);
  vertragAnbieten(g, H);
  check('mit Vertrag: Schiff liegt am Kontor', partnerAm(g, s) === k);
  p.money = 5000;
  l.tabak = g.capOf(H, k.island); l.gewuerze = 0;
  (p.brain as Brain).mangel = { ...(p.brain as Brain).mangel, gewuerze: 3 };
  const li = preisliste(g, k);
  check('Preisliste: verkauft seinen Überschuss, kauft seinen Mangel', li.verkauf.some((x) => x.g === 'tabak') && li.kauf.some((x) => x.g === 'gewuerze') && !li.verkauf.some((x) => li.kauf.some((y) => y.g === x.g)), `verkauft ${li.verkauf.map((x) => x.g)}, kauft ${li.kauf.map((x) => x.g)}`);
  const v = li.verkauf.find((x) => x.g === 'tabak')!, geld = me.money, sg = sum(g), lag = l.tabak;
  const r = partnerHandel(g, s, k, 'tabak', 8);
  check('kaufen: Ware an Bord, Taler stimmen auf beiden Seiten', r.tons === 8 && me.money === geld - 8 * v.preis && Math.abs(sum(g) - sg) < 1e-6 && l.tabak === lag - 8 && g.shipCargo(s, 'tabak') === 8);
  check('mehr als Überschuss gibt er nicht her', partnerHandel(g, s, k, 'tabak', 9999).tons <= v.t && !preisliste(g, k).verkauf.some((x) => x.g === 'tabak' && x.t > 40));
  check('was er nicht braucht, kauft er nicht', partnerHandel(g, s, k, 'tabak', -5).tons === 0, partnerHandel(g, s, k, 'tabak', -5).grund);
  g.shipAdd(s, 'gewuerze', 30);
  const b = me.money, w = preisliste(g, k).kauf.find((x) => x.g === 'gewuerze')!;
  const q = partnerHandel(g, s, k, 'gewuerze', -30);
  check('verkaufen: nur so viel, wie ihm fehlt', q.tons === Math.min(30, w.t) && me.money === b + q.tons * w.preis, `${q.tons} t zu ${w.preis}`);
  me.money = 0; check('ohne Taler nichts', partnerHandel(g, s, k, 'tabak', 5).tons === 0);
  p.money = 100; l.gewuerze = 0; check('ist er knapp bei Kasse, kauft er nichts', !preisliste(g, k).kauf.length);
  me.money = 1000; s.x += 12; check('nur direkt vor dem Kontor', partnerHandel(g, s, k, 'tabak', 5).tons === 0 && !partnerAm(g, s));
}

// ---------- 5. Ausnutzen: Hin- und Herhandeln ----------
{
  const { g } = spiel(), H = id(g, 'haendler'), B = id(g, 'baumeister'), me = g.players[HUMAN];
  for (const x of [H, B]) { schenken(g, x, 1500); vertragAnbieten(g, x); }
  check('zwei Verträge zugleich gehen', vertrag(g, H) && vertrag(g, B));
  // 400 Zufallsgeschäfte zwischen zwei Partnern, die ständig wechselnd Überschuss und Mangel haben
  const ks = [kontorVon(g, H), kontorVon(g, B)], s = schiff(g, dockAt(g, ks[0])!);
  let z = 7; const zufall = () => (z = (z * 16807) % 2147483647) / 2147483647;
  const waren = GOODS.map((x) => x.id).filter((x) => partnerPreis(x));
  me.money = 20000;
  let gewinn = 0, gekauft = 0, verkauft = 0;
  for (let i = 0; i < 400; i++) {
    const k = ks[i % 2], at = dockAt(g, k)!, p = g.players[k.owner], l = g.lagerOf(k.owner, k.island)!;
    p.money = 8000; s.x = at[0]; s.y = at[1];
    for (const w of waren) l[w] = zufall() < 0.5 ? 0 : g.capOf(k.owner, k.island);
    (p.brain as Brain).mangel = Object.fromEntries(waren.map((w) => [w, zufall() < 0.5 ? 4 : 0]));
    for (const x of preisliste(g, k).kauf) { const r = partnerHandel(g, s, k, x.g, -99); verkauft += r.taler; }
    for (const x of preisliste(g, k).verkauf) if (zufall() < 0.4) gekauft -= partnerHandel(g, s, k, x.g, 40).taler;
  }
  const rest = s.slots.reduce((n, x) => n + (x.g ? x.n * (PRICES[x.g]?.kaufen ?? 0) : 0), 0);
  gewinn = me.money + rest - 20000;
  check('400 Geschäfte zwischen zwei Partnern mit wechselndem Bedarf: kein Gewinn', gewinn < 0 && verkauft > 0, `gekauft ${Math.round(gekauft)}, verkauft ${Math.round(verkauft)}, Ergebnis ${Math.round(gewinn)} Taler`);
}

// ---------- 6. Handelsroute mit dem Kontor des Partners ----------
{
  const { g } = spiel(), H = id(g, 'haendler'), k = kontorVon(g, H), mein = eigenesKontor(g), p = g.players[H], me = g.players[HUMAN];
  vertragAnbieten(g, H);
  const s = schiff(g, dockAt(g, mein)!), l = g.lagerOf(H, k.island)!, ml = g.lagerOf(HUMAN, mein.island)!;
  p.money = 9000; l.tabak = g.capOf(H, k.island); ml.gewuerze = 30; ml.tabak = 0; l.gewuerze = 0;
  (p.brain as Brain).mangel = { gewuerze: 4 };
  setRoute(g, s, { stops: [{ kontor: mein.id, laden: { gewuerze: 20 }, entladen: { tabak: 40 } }, { kontor: k.id, laden: { tabak: 10 }, entladen: { gewuerze: 40 } }], on: false, next: 0 } as never);
  check('Route mit Halt beim Partner ist erlaubt', startRoute(g, s).ok, routeCheck(g, s).reason ?? '');
  const geld = me.money; let t = 0;
  for (; t < 1500 && ml.tabak < 5; t += 5) { run(g, 5); (p.brain as Brain).mangel = { gewuerze: 4 }; }
  check('Schiff kauft und verkauft unterwegs', ml.tabak >= 5 && l.gewuerze > 0 && me.money !== geld, `nach ${t} s: ${Math.floor(ml.tabak)} t Tabak zu Hause, ${Math.floor(l.gewuerze)} t Gewürze beim Partner`);
  setRoute(g, s, { stops: [{ kontor: k.id, laden: {}, entladen: {} }, { kontor: k.id, laden: {}, entladen: {} }], on: false, next: 0 } as never);
  check('mindestens ein eigenes Kontor gehört dazu', !routeCheck(g, s).ok, routeCheck(g, s).reason);
  setRoute(g, s, { stops: [{ kontor: mein.id, laden: { gewuerze: 20 }, entladen: {} }, { kontor: k.id, laden: {}, entladen: { gewuerze: 40 } }], on: false, next: 0 } as never);
  declareWar(g, HUMAN, H);
  check('nach Kriegsbeginn erklärt die Route, warum sie nicht geht', !routeCheck(g, s).ok && /Handelsvertrag/.test(routeCheck(g, s).reason ?? ''), routeCheck(g, s).reason);
  void route;
}

// ---------- 7. Schiffe des Partners besuchen dein Kontor ----------
{
  const { g, msg } = spiel(false), me = g.players[HUMAN], mein = eigenesKontor(g), ml = g.lagerOf(HUMAN, mein.island)!;
  for (const c of ['haendler', 'baumeister']) { schenken(g, id(g, c), 1500); vertragAnbieten(g, id(g, c)); }
  // du kaufst Tabakwaren, Stoff, Alkohol … und bietest an, was sie brauchen
  let k = 0;
  for (const w of ['nahrung', 'holz', 'stoff', 'alkohol'] as GoodId[]) { const pr = partnerPreis(w)!; ml[w] = 0; if (setOrder(g, mein, { g: w, buy: true, limit: 30, price: pr.kaufen }).ok) k++; }
  void defaultOrder; void orders; void basePrice;
  const boten = () => g.ships.filter((s) => handelsfahrt(g, s));
  check('sein Handelsschiff liegt mit dem Vertrag an seinem Kontor bereit', boten().length === 2 && boten().every((s) => !s.path.length && !!g.shipDock(s)));
  const nr = boten().map((s) => s.id).join();
  check('… neben dem Anlegeplatz der anderen Schiffe', boten().every((s) => { const at = dockAt(g, g.shipDock(s)!)!; return Math.hypot(s.x - at[0], s.y - at[1]) >= 2.2; }));
  let fahrt = false, neben = 0, sprung = 0;
  const wo = new Map<number, [number, number]>();
  for (let i = 0; i < 1800; i++) { run(g, 1, 0.5); me.money = 20000; for (const w of ['nahrung', 'holz', 'stoff', 'alkohol'] as GoodId[]) if (i % 60 === 0) ml[w] = 0; if (boten().some((s) => s.path.length)) fahrt = true; else neben++; for (const s of boten()) { const v = wo.get(s.id); if (v && Math.hypot(v[0] - s.x, v[1] - s.y) > 4) sprung++; wo.set(s.id, [s.x, s.y]); } }
  const m = msg.filter((t) => /handelt an deinem Kontor/.test(t));
  check('Partner fährt dein Kontor an und handelt nach deinen Aufträgen', fahrt && m.length > 0, `${m.length} Besuche in 30 Minuten, ${k} Aufträge; ${m[0] ?? ''}`);
  check('… und liegt danach wieder im Hafen', neben > 300, `${neben} von 1800 s`);
  check('kein Schiff taucht auf, verschwindet oder springt', boten().map((s) => s.id).join() === nr && !sprung);
  const h = kopie(g);
  check('… auch nach Speichern und Laden', h.ships.filter((s) => handelsfahrt(h, s)).map((s) => s.id).join() === nr);
  const H = id(g, 'haendler'); declareWar(g, HUMAN, H); run(g, 900, 0.5);
  const ruhe = boten().find((s) => s.owner === H);
  check('nach Kriegsbeginn kehrt es heim und bleibt im Hafen', !vertrag(g, H) && (!ruhe || (!ruhe.path.length && !!g.shipDock(ruhe))));
  makePeace(g, HUMAN, H);
}

// ---------- 8. Geschenke ----------
{
  const { g } = spiel(), me = g.players[HUMAN];
  for (const c of ['haendler', 'baumeister', 'eroberin']) {
    const x = id(g, c), p = g.players[x], w: number[] = [stimmungVon(g, x).wert], mg = me.money, pg = p.money;
    for (let i = 0; i < 4; i++) { schenken(g, x, 1000); w.push(stimmungVon(g, x).wert); }
    const d = w.slice(1).map((v, i) => v - w[i]);
    check(`${p.name}: Geschenke heben die Stimmung, jedes weitere weniger`, d[0] >= 5 && d[0] > d[1] && d[1] >= d[2] && d[2] >= d[3] && d[3] >= 0, w.join(' → '));
    check('… das Geld kommt wirklich an', me.money === mg - (p.money - pg) && p.money > pg);
    me.money = 20000;
  }
  const { g: h } = spiel(), H = id(h, 'haendler'), hm = h.players[HUMAN], vor = stimmungVon(h, H).wert;
  const r = schenken(h, H, geschenkGrenze(h.players[H]) + 250);
  check('zu viel auf einmal beleidigt, das Geld bleibt bei dir', !r.ok && hm.money === 20000 && stimmungVon(h, H).wert < vor && geschenkWirkung(h, H, 9999) === 'beleidigt', r.text);
  const { g: a } = spiel(), { g: b } = spiel(), A = id(a, 'haendler');
  schenken(a, A, 2000); for (let i = 0; i < 20; i++) schenken(b, A, 100);
  check('viele kleine Geschenke bringen nicht mehr als ein großes', stimmungVon(b, A).wert <= stimmungVon(a, A).wert, `${stimmungVon(b, A).wert} gegen ${stimmungVon(a, A).wert}`);
  let n = 0; while (n < 60 && schenken(a, A, 1000).ok) { n++; a.players[HUMAN].money = 20000; }
  check('irgendwann beeindruckt nichts mehr (kein Weg auf 100)', stimmungVon(a, A).wert <= 100 && n < 60, `nach ${n} Geschenken: ${stimmungVon(a, A).wert}`);
  const w1 = stimmungVon(a, A).wert; a.time += 7200; check('Geschenke verblassen', stimmungVon(a, A).wert < w1 - 10);
  declareWar(h, HUMAN, H); check('im Krieg keine Geschenke', !schenken(h, H, 500).ok && hm.money === 20000);
  // schenken und mit ihm handeln: das geschenkte Geld kommt nie mit Gewinn zurück – er zahlt nur für Ware
  check('ohne Ware fließt kein Geld zurück', !partnerHandel(h, schiff(h, dockAt(h, kontorVon(h, H))!), kontorVon(h, H), 'gewuerze', -10).taler);
}

// ---------- 9. Krieg aus eigenem Antrieb, Forderung, Tribut ----------
function kriegsreif(schenkt = false) {
  const { g, msg } = spiel(), E = id(g, 'eroberin'), p = g.players[E], me = g.players[HUMAN], b = p.brain as Brain;
  g.time = Math.max(g.time, 6000);
  me.graceUntil = 0; me.calmUntil = 0; p.calmUntil = 0; me.defendAt = g.time - 2000;
  b.kriegT = 0; b.aerger = 100; b.anlass = 'weil du ein Kontor auf seiner Insel gebaut hast';
  p.money = 4000;
  if (schenkt) schenken(g, E, 3000);
  return { g, msg, E, p, me, b };
}
{
  const { g, msg, E, p, me, b } = kriegsreif();
  check('Voraussetzung: der Spieler kann sich wehren', kannSichWehren(g, 900));
  me.money = 10000;
  let i = 0;
  for (; i < 400 && p.warnAt === undefined; i++) { b.aerger = 100; g.time += 5; tickAIMilitary(g); }
  const f = forderung(g, E);
  check('Vorwarnung mit Forderung in der Meldung', p.warnAt !== undefined && !!f && msg.some((t) => /rüstet zum Krieg/.test(t) && t.includes(f!.betrag.toLocaleString('de-DE'))), msg.find((t) => /rüstet/.test(t)));
  check('die Warnung verspricht keinen Frieden, den es vor dem Krieg nicht gibt', !msg.some((t) => /rüstet zum Krieg/.test(t) && /Frieden/.test(t)));
  if (f) {
    check('Forderung richtet sich nach deinem Geld und bleibt gleich', f.betrag >= 1500 && f.betrag <= 2500 && (me.money = 500, forderung(g, E)!.betrag === f.betrag), `${f.betrag} Taler bei 10 000`);
    check('mit zu wenig Talern geht es nicht', !tributZahlen(g, E).ok && p.warnAt !== undefined);
    me.money = 10000; const pg = p.money;
    check('zahlen: er rüstet ab, Geld wandert', tributZahlen(g, E).ok && p.warnAt === undefined && me.money === 10000 - f.betrag && p.money === pg + f.betrag && !forderung(g, E));
    let krieg = false;
    for (let t = 0; t < TRIBUT_RUHE - 10; t += 5) { g.time += 5; b.aerger = 100; tickAIMilitary(g); if (p.warnAt !== undefined || atWar(g, E, HUMAN)) krieg = true; }
    check('danach mindestens 20 Minuten Ruhe', !krieg);
  }
}
{
  const { g, E, p, b, me } = kriegsreif();
  me.money = 10000;
  for (let i = 0; i < 400 && p.warnAt === undefined; i++) { b.aerger = 100; g.time += 5; tickAIMilitary(g); }
  const warn = p.warnAt!;
  tributAblehnen(g, E);
  check('ablehnen: Forderung weg, Vorwarnung läuft', !forderung(g, E) && p.warnAt === warn);
  let vorher = false;
  while (g.time < warn + 10 && !atWar(g, E, HUMAN)) { if (g.time < warn - 5 && atWar(g, E, HUMAN)) vorher = true; g.time += 5; b.aerger = 100; tickAIMilitary(g); }
  check('Krieg erst nach der Vorwarnung', atWar(g, E, HUMAN) && !vorher);
  me.money = 5000;
  const preis = peacePrice(g, E);
  me.money = Math.max(0, preis - 10) || 0;
  if (peacePrice(g, E) > me.money) check('Frieden: zu wenig Taler', !friedenSchliessen(g, E).ok && atWar(g, E, HUMAN));
  me.money = 5000; const pg = p.money, pr = peacePrice(g, E);
  check('Frieden gegen Tribut', friedenSchliessen(g, E).ok && !atWar(g, E, HUMAN) && me.money === 5000 - pr && p.money === pg + pr, `${pr} Taler`);
  let w = false; for (let t = 0; t < 890; t += 5) { g.time += 5; b.aerger = 100; tickAIMilitary(g); if (p.warnAt !== undefined) w = true; }
  check('nach dem Frieden 15 Minuten keine neue Vorwarnung', !w);
}
{
  // vor der eigenen Wehrfähigkeit gibt es weder Krieg noch Forderung
  const { g, E, p, b, me } = kriegsreif();
  me.defendAt = undefined; g.unlocked.delete('burg');
  let f = false; for (let i = 0; i < 600; i++) { g.time += 5; b.aerger = 100; tickAIMilitary(g); if (p.warnAt !== undefined || forderung(g, E)) f = true; }
  check('wer sich noch nicht wehren kann, bekommt keine Forderung', !f || kannSichWehren(g, 900));
}
{
  // Geschenke halten einen Krieg aus eigenem Antrieb ab, aber keinen bei Reizung
  const { g, E, b } = kriegsreif(); b.aerger = 0;
  check('ohne Geschenke nicht besänftigt', !besaenftigt(g, E));
  for (let i = 0; i < 5; i++) schenken(g, E, 2000);
  check('reich beschenkt: fängt von sich aus keinen Krieg an', besaenftigt(g, E), `${stimmungVon(g, E).wert}`);
}

{
  // Einmal gesehen bleibt bekannt; wer dir mit Krieg droht, ist auch dann bekannt, wenn du ihn nie gesehen hast
  const j = lesen(ALT.spaet); const ext = j.ext as { stats?: { met?: number[] } } | undefined; if (ext?.stats) ext.stats.met = [];
  const g = Game.fromSave(j); lauscher(g); g.seen.fill(0);
  const H = id(g, 'haendler'), E = id(g, 'eroberin'), p = g.players[E];
  for (const q of g.players) q.war = [];
  check('nie gesehen: unbekannt', !metRival(g, H) && !metRival(g, E));
  const k = g.kontor(H)!, i = g.idx(k.x, k.y);
  g.seen[i] = 1; metRival(g, H); g.seen[i] = 0;
  check('kurz gesehen: bleibt bekannt, auch nach dem Speichern', metRival(g, H) && metRival(kopie(g), H) && !metRival(g, E));
  p.warnAt = g.time + 180;
  check('Kriegswarnung: Er ist bekannt, du kannst antworten', metRival(g, E) && !!forderung(g, E));
  declareWar(g, HUMAN, E);
  check('erklärst du ihm selbst den Krieg, rüstet er nicht mehr', p.warnAt === undefined && atWar(g, HUMAN, E));
  const f = g.isUnlocked.bind(g); g.isUnlocked = () => false;
  check('Rat ohne freigeschalteten Schutz: leer statt „Menü“', defenseAdvice(g) === ''); g.isUnlocked = f;
}

// ---------- 10. Angebot des Gegners ----------
{
  const { g, msg } = spiel(), H = id(g, 'haendler');
  eigenesKontor(g); schenken(g, H, 1500);
  for (let i = 0; i < 300 && !angebot(g, H); i++) { g.time += 1; run(g, 2, 1); }
  const m = msg.find((t) => /bietet dir einen Handelsvertrag/.test(t));
  check('zufriedener Gegner bietet selbst einen Vertrag an', angebot(g, H) > g.time && !!m, m);
  check('annehmen', vertragAnbieten(g, H).ok && vertrag(g, H) && !angebot(g, H));
  const B = id(g, 'baumeister'); schenken(g, B, 2500);
  for (let i = 0; i < 300 && !angebot(g, B); i++) { g.time += 1; run(g, 2, 1); }
  if (angebot(g, B)) { angebotAblehnen(g, B); let w = false; for (let i = 0; i < 200; i++) { run(g, 2, 1); if (angebot(g, B)) w = true; } check('ablehnen: er fragt nicht gleich wieder', !w && !vertrag(g, B)); }
  check('Kündigung und Vorwarnung gelten als wichtige Meldungen', important('📜 X kündigt den Handelsvertrag.', 'bad') && important('⚠️ X rüstet zum Krieg gegen dich!', 'bad'));
}

// ---------- 11. Spielstand ----------
{
  const { g } = spiel(), H = id(g, 'haendler'), E = id(g, 'eroberin');
  vertragAnbieten(g, H); schenken(g, E, 2000); g.time += 100;
  const h = kopie(g);
  check('Speichern und Laden: Vertrag und Stimmung bleiben', vertrag(h, H) && [H, E].every((x) => stimmungVon(h, x).wert === stimmungVon(g, x).wert));
  check('Zusatz im Spielstand ist klein', JSON.stringify(g.serialize().ext?.diplomatie).length < 1500, `${JSON.stringify(g.serialize().ext?.diplomatie).length} Zeichen`);
}
for (const gz of [ALT.frueh, ALT.spaet]) {
  const g = Game.fromSave(lesen(gz));
  let ok = true;
  for (const p of g.players) if (p.ai && !p.pirate && !p.trader && !p.natives) { const s = stimmungVon(g, p.id); if (!Number.isFinite(s.wert) || vertrag(g, p.id) || angebot(g, p.id) || forderung(g, p.id)) ok = false; }
  run(g, 60);
  check('alter Spielstand: lädt, Stimmung da, kein Vertrag', ok);
}

console.log(fails ? `\n${fails} Prüfungen fehlgeschlagen` : '\nAlle Prüfungen bestanden');
if (fails) process.exitCode = 1;
