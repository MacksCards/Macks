// Test der Computergegner ohne Browser (Paket KI2): Charakter, fairer Start, gesperrte Heimatinsel, Tempo,
// Grenzen der Schwierigkeit, Bedarfs-Planer und Warenketten, Feuerwehr/Arzt über die Freigabe, Aufträge beim
// Händler, Kontor verloren (neu gründen oder Piraten), Niederlage ohne brauchbare Schiffe, Reizung → Vorwarnung,
// Soll-Truppen, Ausbildung mit Waffen aus dem Lager und alte Spielstände ohne die neuen Felder.
// Dazu (KI2b): Freischaltungen bleiben nach einem Abstieg, keine Alkohol-Sperre, Steuern wie ein Spieler, Söldner
// (Eroberin im Krieg ohne Burg ja, Händler im Frieden und „leicht“ im Frieden nein), Rüsten lässt Häuser nicht
// verhungern, Überfall mit dem Schiff der Handelsroute, Angriff der Kriegsschiffe, Werft erst nach der Kolonie und
// zweites Schiff, Neugründung nach Kontor-Verlust (mit Schiff) bzw. Aufgeben (ohne), keine doppelte Werkstatt,
// keine Schweinezucht auf der Weide der Schafe.
// Dazu (KI2c): Kriegsschiffe laden im Krieg schon mit wenig Geld Kanonen (erst bewaffnen, dann ein weiteres Schiff),
// Söldner im Krieg mit kleiner Kasse, Kriegskasse (das Wachsen ruht, solange Soldaten fehlen), Stau der Marktkarren,
// Vorrat ersetzt keine Erzeugung (Aufstiege gesperrt, bevor der Stoffvorrat leer ist), Nahrung als Mangelware für eine
// Kolonie, keine Steuersenkung wegen hungernder Häuser, Soldaten entlassen tief im Minus, Betriebe ruhen bei Nahrungsstau.
// Dazu (KI2e): bei Hunger keine Kriegskasse und keine fehlende Werft, Nahrung und halbe Ketten (Fleischerei zur Schweinezucht)
// auf der Kolonie schon mit kleiner Kasse, kein Vorrang für eine Kirche ohne Bauplatz, Platz schaffen durch Abriss eines
// Pionierhauses, Pionier-Bremse (keine neuen Wohnhäuser, solange Aufstiege gesperrt sind und viele Pioniere wohnen).
// Dazu (KI2f): Krieg aus eigenem Antrieb oder gereizt erst, wenn sich der Spieler wehren kann (200 Siedler, dann 15 Minuten
// Frist) – vorher nie, auch nicht nach Minute 90; danach mit Vorwarnung; erklärt der Spieler selbst Krieg, gilt die Sperre nicht.
// Dazu (KI2f, Kaufleute): zweites Handelsschiff auf der Kolonie-Route (für eine Gründung wieder frei), die Vorschau der
// Aufstiege rechnet nur mit bereiten Häusern (Bürger ohne Kirche und Badehaus sperren nicht über die Nahrung), strenges
// Sparen für die Kirche baut nur noch das Ziel und Nahrung in der Not, Vorrang für die Kirche auch im Krieg mit genug Soldaten.
// Dazu (KI3): Frist auch für gereizte Gegner (15, „leicht“ 30 Minuten), das Schiff eines Überfalls bleibt beim Überfall, ein Krieg
// nach der alten Regel endet nach dem Laden, je Bau nur eine Neuberechnung (gleiches Ergebnis), Landflächen einmal je Spiel.
// Dazu (KI4, Wachstum): keine weiteren Nahrungsbetriebe auf einer Kolonie mit vollem Lager, Farmen nur auf ergiebigen Plätzen,
// Marktplätze auf der Kolonie für Nahrung, Stoffe und Alkohol, dauerhaft nutzlose Betriebe werden abgerissen; Schiffe laden, was
// daheim am dringendsten fehlt, ein drittes ab zwei Kolonien; Pionierhäuser machen Platz für die Werft; eine volle Kolonie zählt nicht.
// Ausführen im Projektordner:
//   npx esbuild scripts/ki-test.ts --bundle --platform=node --outfile=/tmp/ki-test.cjs && node /tmp/ki-test.cjs
// Beendet sich mit Fehlercode 1, wenn eine Prüfung fehlschlägt.
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import {
  PERSOENLICHKEITEN, aiPop, angeschlossen, canMake, charakter, denkzeit, ensureRoute, erzeugt, flotteFehlt, freeShip, halte, hausGrenze, kriegskasse, mindestErgiebig, nutzlos, persoenlichkeit, pionierBremse, popGrenze, reizung, schuldenAbbau, sollTruppen,
  stauBetriebe, streng, thinkAI, trotzSparen, waffenBedarf, weideFrei, werkstattUnnoetig,
} from '../src/ai';
import type { Brain } from '../src/ai';
import { atWar, checkDefeat, declareWar, ensurePirates, gebiete, imUeberfall, makePeace, pirates, setWhiteFlag, spawnUnit, tickAIMilitary, whiteFlag } from '../src/combat';
import { BUILDINGS, TIERS } from '../src/data';
import { feldBedarf, hatFelder } from '../src/felder';
import { Building, Game, HUMAN, Player, Ship } from '../src/game';
import { kiGrenzen } from '../src/schwierigkeit';
import { dockAt, orders, route, setRoute } from '../src/trade';
import { T } from '../src/world';

declare const process: { exit(code: number): never };

let fails = 0;
const check = (name: string, cond: boolean, info = '') => {
  if (!cond) fails++;
  console.log(`${cond ? 'OK    ' : 'FEHLER'} ${name}${info ? ' – ' + info : ''}`);
};
const quiet = (g: Game) => { const msgs: string[] = []; g.ev.message = (t: string) => { msgs.push(t); }; return msgs; };
const ai = (g: Game, i = 1) => g.players[i];
const brain = (p: Player) => p.brain as Brain;
/** n Spielsekunden laufen lassen */
const run = (g: Game, sec: number, dt = 0.25) => { for (let i = 0; i < sec / dt; i++) g.tick(dt); };

// ---------- 1. Charakter ----------
{
  const g = Game.create(1, 3);
  const names = g.players.filter((p) => p.ai).map((p) => persoenlichkeit(p).id);
  check('drei Gegner mit drei Charakteren (Händler, Eroberin, Baumeister)', names.join() === 'haendler,eroberin,baumeister', names.join());
  const c = charakter(g, 2);
  check('Text für das Diplomatie-Fenster: Titel, Beschreibung, Stimmung', !!c && c.titel === 'Eroberin' && c.text.length > 40 && c.stimmung === 'Ist friedlich.', JSON.stringify(c));
  check('kein Text für den Spieler selbst', charakter(g, HUMAN) === null);
  check('Baumeister denkt schneller (baut schneller)', denkzeit(ai(g, 3)) < denkzeit(ai(g, 1)));
  check('Eroberin rüstet früh, Händler nur bei Anlass', PERSOENLICHKEITEN.eroberin.ruestetFrueh && PERSOENLICHKEITEN.haendler.krieg === 0 && PERSOENLICHKEITEN.eroberin.kriegAb < PERSOENLICHKEITEN.baumeister.kriegAb);
  const texts = Object.values(PERSOENLICHKEITEN).map((p) => p.text).join(' ');
  check('Texte ohne Anno und ohne Fachwörter', !/anno|KI\b|AI\b/i.test(texts));
}

// ---------- 2. Fairer Start: frühestens nach 3 Minuten, nie die Heimatinsel des Spielers, nahe der Startecke ----------
{
  const g = Game.create(2, 3);
  quiet(g);
  run(g, 170);
  check('in den ersten 3 Minuten wählt kein Gegner eine Insel', g.players.filter((p) => p.ai).every((p) => brain(p).island < 0 && brain(p).phase === 'suchen'));
  run(g, 260);
  const picks = g.players.filter((p) => p.ai).map((p) => brain(p).island);
  check('nach spätestens 6 Minuten haben alle eine Insel', picks.every((i) => i >= 0), picks.join());
  const home = g.islands.find((i) => i.heimat);
  check('keiner wählt die Heimatinsel des Spielers', !!home && picks.every((i) => i !== home.id));
  const near = g.players.filter((p) => p.ai).every((p) => { const isl = g.islands[brain(p).island]; const [sx, sy] = g.starts[p.id]; return Math.hypot(isl.cx - sx, isl.cy - sy) < 150; });
  check('Inseln nahe der eigenen Startecke', near);
  // sobald der Spieler ein Kontor hat, startet die Wahl sofort
  const g2 = Game.create(2, 3);
  quiet(g2);
  const isl = home!;
  let placed = false;
  for (let y = isl.y0; y <= isl.y1 && !placed; y++) for (let x = isl.x0; x <= isl.x1 && !placed; x++) {
    if (g2.canPlace('kontor', x, y, HUMAN, true).ok) { g2.placeNeutral('kontor', x, y, HUMAN); placed = true; }
  }
  run(g2, 20);
  check('nach dem ersten Kontor des Spielers wählen die Gegner sofort', placed && g2.players.filter((p) => p.ai).some((p) => brain(p).island >= 0));
}

// ---------- 3. Tempo und Grenzen der Schwierigkeit ----------
{
  const g = Game.create(3, 3, { schwierigkeit: 'normal' });
  check('Einwohnergrenze ohne Spieler-Einwohner: 150', popGrenze(g) === 150, String(popGrenze(g)));
  g.popByTier = () => [100, 0, 0, 0, 0];
  check('Einwohnergrenze bei 100 Spieler-Einwohnern: 280', popGrenze(g) === 280, String(popGrenze(g)));
  const leicht = Game.create(3, 3, { schwierigkeit: 'leicht' }), schwer = Game.create(3, 3, { schwierigkeit: 'schwer' });
  check('leicht: bis Bürger, 1–2 Inseln, spät; schwer: bis Aristokraten, bis 4 Inseln, mehr Soldaten',
    kiGrenzen(leicht).stufe === 2 && kiGrenzen(leicht).inseln[1] === 2 && kiGrenzen(leicht).angriff === 'spaet'
    && kiGrenzen(schwer).stufe === 4 && kiGrenzen(schwer).inseln[1] === 4 && kiGrenzen(schwer).truppen > kiGrenzen(g).truppen);
  const big = g.islands.reduce((a, i) => (i.land > a.land ? i : a)), small = g.islands.reduce((a, i) => (i.land < a.land ? i : a));
  check('Hausgrenze nach Inselgröße (40 bis 110)', hausGrenze(g, small.id) === 40 && hausGrenze(g, big.id) > 40 && hausGrenze(g, big.id) <= 110, `${hausGrenze(g, small.id)} / ${hausGrenze(g, big.id)}`);
}

// ---------- 4. Ketten: was wächst wo? ----------
{
  const g = Game.create(1, 3);
  const p = ai(g, 1);
  const wein = g.islands.find((i) => (i.frucht.wein ?? 0) > 0 && !(i.frucht.zuckerrohr ?? 0))!;
  const ohne = g.islands.find((i) => !(i.frucht.tabak ?? 0))!;
  check('Alkohol geht auf einer Wein-Insel (später, sobald freigeschaltet)', canMake(g, p, 'alkohol', wein.id, false));
  check('Tabakwaren gehen nicht ohne Tabak', !canMake(g, p, 'tabakwaren', ohne.id, false));
  check('ohne Siedler ist noch nichts davon freigeschaltet', !canMake(g, p, 'alkohol', wein.id, true));
}

// ---------- 5. Aufbau über 25 Minuten: Kontor, Planer, Aufträge, keine Pleite ----------
{
  const g = Game.create(42, 3);
  quiet(g);
  g.popByTier = () => [Math.min(400, g.time / 6), 0, 0, 0, 0];
  run(g, 25 * 60);
  const rivals = g.players.filter((p) => p.ai);
  check('alle Gegner haben nach 25 Minuten ein Kontor', rivals.every((p) => !!g.kontor(p.id)));
  check('niemand im Minus', rivals.every((p) => p.money >= 0), rivals.map((p) => Math.round(p.money)).join());
  check('jeder hat mindestens 100 Einwohner', rivals.every((p) => aiPop(g, p.id) >= 100), rivals.map((p) => aiPop(g, p.id)).join());
}

// ---------- 6. Feuerwehr und Arzt erst, wenn ihr Spielteil sie freigibt ----------
{
  const g = Game.create(42, 3);
  quiet(g);
  g.popByTier = () => [300, 0, 0, 0, 0];
  // (Zusammenführung) S3 gibt die Feuerwehr inzwischen frei – für „ohne Freigabe“ hier zurückhalten
  check('S3 gibt Feuerwehr, Arzt und Galgen frei', g.isReady('feuerwehr') && g.isReady('arzt') && g.isReady('galgen'));
  g.isReady = (t) => t !== 'feuerwehr' && Game.prototype.isReady.call(g, t);
  run(g, 20 * 60);
  const before = g.buildings.some((b) => b.type === 'feuerwehr' && b.owner !== HUMAN);
  const ready = Game.prototype.isReady.bind(g);
  g.isReady = (t) => t === 'feuerwehr' || ready(t);
  g.isUnlocked = (t) => t === 'feuerwehr' || Game.prototype.isUnlocked.call(g, t);
  for (const p of g.players) if (p.ai) p.money = Math.max(p.money, 9000);
  run(g, 4 * 60);
  const after = g.buildings.filter((b) => b.type === 'feuerwehr' && b.owner !== HUMAN).length;
  check('ohne Freigabe baut kein Gegner eine Feuerwehr', !before);
  check('nach der Freigabe bauen Gegner Feuerwehren', after > 0, `${after}`);
}

// ---------- 7. Kontor verloren: mit Material neu gründen, sonst Piraten; Niederlage ohne brauchbare Schiffe ----------
{
  const g = Game.create(5, 1);
  const msgs = quiet(g);
  ensurePirates(g);
  const p = ai(g, 1);
  run(g, 9 * 60);
  const k = g.kontor(p.id);
  check('Gegner hat ein Kontor', !!k);
  // Kontor verloren, Schiff hat noch Baumaterial
  const ship = g.ships.find((s) => s.owner === p.id)!;
  ship.slots = [{ g: 'holz', n: 20 }, { g: 'werkzeug', n: 10 }, { g: null, n: 0 }, { g: null, n: 0 }];
  g.forceRemove(k!);
  checkDefeat(g, p.id, HUMAN);
  check('mit Material an Bord nicht besiegt', !p.defeated);
  for (let i = 0; i < 20; i++) thinkAI(g, p, 3);
  check('Phase „suchen“: neues Kontor wird geplant', brain(p).phase !== 'aufbau' || !!g.kontor(p.id), brain(p).phase);
  // ohne Material und ohne Kontor: Schiffe werden Piraten, Gegner scheidet aus
  const g2 = Game.create(5, 1);
  const m2 = quiet(g2);
  ensurePirates(g2);
  const q = ai(g2, 1);
  run(g2, 9 * 60);
  for (const s of g2.ships) if (s.owner === q.id) s.slots = s.slots.map(() => ({ g: null, n: 0 }));
  // Ein Marktplatz hält das Land: Kontor weg, Marktplatz steht → nicht besiegt, Krieg bleibt möglich (Eroberung)
  if (!g2.buildings.some((o) => o.owner === q.id && o.type === 'markt')) {
    const kk = g2.kontor(q.id)!;
    for (let dy = -9; dy <= 9 && !g2.buildings.some((o) => o.owner === q.id && o.type === 'markt'); dy++) for (let dx = -9; dx <= 9; dx++) if (g2.place('markt', kk.x + dx, kk.y + dy, q.id).ok) break;
  }
  check('Testaufbau: Gegner hat einen Marktplatz', g2.buildings.some((o) => o.owner === q.id && o.type === 'markt'));
  declareWar(g2, HUMAN, q.id);
  // (R2-Fix2) sein Schiff ist ein Kriegsschiff ohne Ladung – wie im Befund der Prüfung
  const war2 = g2.ships.find((s) => s.owner === q.id)!;
  war2.type = 'krieg_klein'; war2.guns = 8;
  for (const b of g2.buildings.filter((o) => o.owner === q.id && o.type === 'kontor')) g2.forceRemove(b);
  for (let i = 0; i < 20; i++) thinkAI(g2, q, 3);
  const pir = pirates(g2)!;
  check('ohne Kontor, aber mit Marktplatz: der Gegner ist nicht besiegt und der Krieg geht weiter', !q.defeated && atWar(g2, HUMAN, q.id));
  check('… und sein Kriegsschiff bleibt seins (keine Piratenflagge, keine Meldung davon)', war2.owner === q.id && war2.type === 'krieg_klein' && !m2.some((t) => t.includes('Piratenflagge')), `Besitzer ${war2.owner}`);
  const before2 = g2.buildings.filter((o) => o.owner === q.id).length;
  for (const b of g2.buildings.filter((o) => o.owner === q.id && o.type === 'markt')) g2.forceRemove(b);
  checkDefeat(g2, q.id, HUMAN);
  for (let i = 0; i < 4; i++) thinkAI(g2, q, 3);
  check('fällt auch der letzte Marktplatz, scheidet er aus (mit Meldung) …', !!q.defeated && m2.some((t) => t.includes(`${q.name} ist besiegt`) || t.includes(`${q.name} ist aus dem Spiel ausgeschieden`)), m2.filter((t) => t.includes(q.name)).join(' | '));
  check('… und erst jetzt segelt sein Schiff unter Piratenflagge', war2.owner === pir.id && m2.some((t) => t.includes('Piratenflagge')) && !g2.ships.some((s) => s.owner === q.id));
  check('… und seine übrigen Gebäude verfallen (keine eingefrorene Stadt)', before2 > 1 && !g2.buildings.some((o) => o.owner === q.id), `${before2} → ${g2.buildings.filter((o) => o.owner === q.id).length}`);
  // checkDefeat: leere, unbewaffnete Schiffe zählen nicht mehr
  const g3 = Game.create(5, 1);
  quiet(g3);
  const r = ai(g3, 1);
  for (const s of g3.ships) if (s.owner === r.id) s.slots = s.slots.map(() => ({ g: null, n: 0 }));
  checkDefeat(g3, r.id, HUMAN);
  check('Gegner ohne Kontor mit leerem, unbewaffnetem Schiff ist besiegt', !!r.defeated);
  const g4 = Game.create(5, 1);
  quiet(g4);
  const r4 = ai(g4, 1);
  for (const s of g4.ships) if (s.owner === r4.id) { s.slots = s.slots.map(() => ({ g: null, n: 0 })); s.guns = 4; }
  checkDefeat(g4, r4.id, HUMAN);
  check('… mit bewaffnetem Schiff nicht', !r4.defeated);
  const me = g4.players[HUMAN];
  for (const s of g4.ships) if (s.owner === HUMAN) s.slots = s.slots.map(() => ({ g: null, n: 0 }));
  checkDefeat(g4, HUMAN, 1);
  check('der Spieler behält sein leeres Schiff (das Rettungsschiff-Verfahren bleibt)', !me.defeated);
  void msgs;
}

// ---------- 8. Reizung → Ärger → Vorwarnung (auch beim friedlichen Händler) ----------
{
  const g = Game.create(5, 1);
  const msgs = quiet(g);
  run(g, 9 * 60);
  const p = ai(g, 1);
  const k = g.kontor(p.id)!;
  // bewaffnetes Schiff des Spielers direkt vor dem Kontor
  const me = g.ships.find((s) => s.owner === HUMAN)!;
  const [kx, ky] = g.center(k);
  let spot: [number, number] | null = null;
  for (let r = 2; r < 6 && !spot; r++) for (let y = Math.floor(ky) - r; y <= ky + r && !spot; y++) for (let x = Math.floor(kx) - r; x <= kx + r && !spot; x++) if (g.inMap(x, y) && g.isWater(g.idx(x, y))) spot = [x, y];
  me.x = spot![0] + 0.5; me.y = spot![1] + 0.5; me.guns = 6;
  const why = reizung(g, p, 5, () => false);
  check('Kriegsschiff vor dem Kontor reizt', why === 'weil dein Kriegsschiff vor seinem Kontor kreuzt', String(why));
  for (let i = 0; i < 6; i++) reizung(g, p, 5, () => false);
  check('Ärger steigt bis über die Geduld des Händlers', (brain(p).aerger ?? 0) >= persoenlichkeit(p).geduld, String(brain(p).aerger));
  // Vorwarnung braucht positive Bilanz und etwas Militär: ein Soldat
  const [ux, uy] = g.center(k);
  spawnUnit(g, 'infanterie', p.id, Math.floor(ux) + 3, Math.floor(uy) + 3);
  p.money = 20000;
  // (KI2f) solange sich der Spieler nicht wehren kann (unter 200 Siedlern), warnt niemand – auch gereizt nicht
  g.players[HUMAN].defendAt = undefined;
  let early = false;
  for (let i = 0; i < 40 && !early; i++) { reizung(g, p, 5, () => false); tickAIMilitary(g); early = p.warnAt !== undefined || atWar(g, p.id, HUMAN); }
  check('gereizt, aber der Spieler kann sich noch nicht wehren: keine Vorwarnung, kein Krieg', !early);
  // (KI3) auch gereizt gilt die Frist: erst 15 Minuten, nachdem der Spieler sich wehren kann
  g.players[HUMAN].defendAt = g.time - 300;
  let frist = false;
  for (let i = 0; i < 60 && !frist; i++) { reizung(g, p, 5, () => false); tickAIMilitary(g); frist = p.warnAt !== undefined || atWar(g, p.id, HUMAN); }
  check('KI3: gereizt, 200 Siedler seit 5 Minuten: noch keine Vorwarnung (Frist 15 Minuten)', !frist);
  g.players[HUMAN].defendAt = g.time - 901;
  let warned = false;
  for (let i = 0; i < 40 && !warned; i++) { reizung(g, p, 5, () => false); tickAIMilitary(g); warned = p.warnAt !== undefined; }
  check('nach anhaltender Reizung warnt auch der Händler vor dem Krieg', warned, msgs.filter((t) => t.includes('⚠️')).join(' | '));
  check('die Vorwarnung nennt den Grund', msgs.some((t) => t.includes('Kriegsschiff vor seinem Kontor')));
  // ohne Reizung sinkt der Ärger wieder
  me.guns = 0;
  const a0 = brain(p).aerger ?? 0;
  for (let i = 0; i < 10; i++) reizung(g, p, 5, () => false);
  check('ohne Reizung sinkt der Ärger', (brain(p).aerger ?? 0) < a0);
  // weiße Flagge reizt nicht
  me.guns = 6;
  check('mit weißer Flagge keine Reizung', reizung(g, p, 5, () => true) === null);
  // … auch nach Speichern und Laden: die Flagge weht weiter (steht im Spielstand)
  setWhiteFlag(g, me, true);
  const g2 = Game.fromSave(JSON.parse(JSON.stringify(g.serialize())));
  const me2 = g2.ships.find((s) => s.id === me.id)!;
  check('weiße Flagge bleibt nach dem Laden gehisst', whiteFlag(g2, me2));
}

// ---------- 9. Soll-Truppen und Ausbildung mit Waffen aus dem Lager ----------
{
  const g = Game.create(5, 3);
  quiet(g);
  const p = ai(g, 2);
  check('vor 200 Siedlern keine Soll-Truppen', sollTruppen(g, p) === 0);
  run(g, 9 * 60);
  const k = g.kontor(p.id)!;
  // 210 Siedler auf der Insel (Testaufbau: 30 Häuser à 7)
  let n = 0;
  for (let y = k.y - 16; y < k.y + 16 && n < 30; y += 2) for (let x = k.x - 16; x < k.x + 16 && n < 30; x += 2) {
    if (!g.inMap(x, y) || g.islandOf[g.idx(x, y)] !== k.island) continue;
    const h = g.placeNeutral('haus', x, y, p.id);
    if (h) { h.tier = 1; h.residents = 7; n++; }
  }
  g.recompute();
  const soll = sollTruppen(g, p);
  check('ab 200 Siedlern 6 bis 30 Soll-Truppen', soll >= 6 && soll <= 30, `${soll} bei ${n} Häusern`);
  check('Eroberin will mehr Soldaten als der Händler', sollTruppen(g, p) > sollTruppen(g, { ...ai(g, 1), id: p.id, name: 'Hendrik van Dalen' }));
  check('Waffenbedarf: Schwerter für die fehlenden Soldaten', (waffenBedarf(g, p).schwerter ?? 0) > 0);
  const [bx, by] = g.center(k);
  let burg = null;
  for (let r = 4; r < 14 && !burg; r++) for (let y = Math.floor(by) - r; y <= by + r && !burg; y++) for (let x = Math.floor(bx) - r; x <= bx + r && !burg; x++) burg = g.placeNeutral('burg', x, y, p.id);
  const l = g.lagerOf(p.id, k.island)!;
  l.schwerter = 6;
  p.money = 20000;
  tickAIMilitary(g);
  check('Burg bildet mit Schwertern aus dem Lager aus (Waffen werden verbraucht)', !!burg && (burg.train?.length ?? 0) > 0 && l.schwerter < 6, `Ausbildung ${burg?.train?.length ?? 0}, Schwerter ${l.schwerter}`);
}

// ---------- 10. Alte Spielstände: Gedächtnis ohne die neuen Felder ----------
{
  const g = Game.create(7, 3);
  quiet(g);
  run(g, 9 * 60);
  const d = JSON.parse(JSON.stringify(g.serialize()));
  for (const p of d.players) if (p.brain) for (const k of Object.keys(p.brain)) if (!['phase', 'island', 't', 'tries', 'grid', 'site', 'bad'].includes(k)) delete p.brain[k];
  const h = Game.fromSave(d);
  quiet(h);
  let ok = true;
  try { run(h, 120); } catch (e) { ok = false; console.log(e); }
  check('alter Stand ohne KI2-Felder lädt und läuft weiter', ok && h.players.filter((p) => p.ai).every((p) => brain(p).phase === 'aufbau' || brain(p).phase === 'suchen'));
}

// ---------- KI2b: Hilfen ----------
/** Spiel mit Gegner i nach 9 Minuten (Kontor steht) */
const aufbau = (seed: number, i: number, opts?: { schwierigkeit: 'leicht' | 'normal' | 'schwer' }) => {
  const g = Game.create(seed, 3, opts);
  quiet(g);
  run(g, 9 * 60);
  const p = ai(g, i);
  return { g, p, k: g.kontor(p.id)! };
};
/** n Wohnhäuser einer Stufe mit Bewohnern auf der Insel des Kontors setzen (Testaufbau) */
const wohnhaeuser = (g: Game, p: Player, k: Building, n: number, tier: number, residents: number): Building[] => {
  const out: Building[] = [];
  for (let y = k.y - 18; y < k.y + 18 && out.length < n; y += 2) for (let x = k.x - 18; x < k.x + 18 && out.length < n; x += 2) {
    if (!g.inMap(x, y) || g.islandOf[g.idx(x, y)] !== k.island) continue;
    const h = g.placeNeutral('haus', x, y, p.id);
    if (h) { h.tier = tier; h.residents = residents; h.happy = 1; out.push(h); }
  }
  (g as unknown as { popCache: Map<number, number> }).popCache.clear();
  g.recompute();
  g.checkUnlocks(true);
  return out;
};
/** eine Bau-Entscheidung des Gegners (Denkzeit erreicht) */
const decide1 = (g: Game, p: Player) => { brain(p).t = 99; thinkAI(g, p, 0); };
/** Platz für ein Gebäude in der Nähe suchen (Testaufbau) */
const near = (g: Game, type: Parameters<Game['placeNeutral']>[0], cx: number, cy: number, owner: number, island: number): Building | null => {
  for (let r = 2; r < 20; r++) for (let y = Math.floor(cy) - r; y <= cy + r; y++) for (let x = Math.floor(cx) - r; x <= cx + r; x++) {
    if (!g.inMap(x, y) || g.islandOf[g.idx(x, y)] !== island) continue;
    const b = g.placeNeutral(type, x, y, owner);
    if (b) return b;
  }
  return null;
};

// ---------- 12. KI2b: Freischaltungen bleiben, keine Alkohol-Sperre, Steuern wie ein Spieler ----------
{
  const { g, p, k } = aufbau(5, 2);
  const hs = wohnhaeuser(g, p, k, 30, 1, 7);
  check('Testaufbau: Gegner erreicht 200 Siedler', g.maxPop(1, p.id) >= 200, `${g.maxPop(1, p.id)}`);
  for (const h of hs) { h.tier = 0; h.residents = 3; }
  (g as unknown as { popCache: Map<number, number> }).popCache.clear();
  g.checkUnlocks(true);
  const why = g.canPlace('burg', k.x, k.y, p.id).reason ?? '';
  check('nach dem Abstieg aller Siedler bleiben Burg und Werft freigeschaltet (wie beim Spieler)', g.maxPop(1, p.id) < 200 && g.reached({ tier: 1, n: 200 }, p.id) && !why.startsWith('Erst ab'), `heute ${g.maxPop(1, p.id)} Siedler, Grund „${why}“`);
}
{
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const hs = wohnhaeuser(g, p, k, 12, 1, 7);
  wohnhaeuser(g, p, k, 6, 0, 3);
  const l = g.lagerOf(p.id, k.island)!;
  // Stoffe und Nahrung reichlich (volles Lager), nur Alkohol fehlt
  l.stoff = g.capOf(p.id, k.island); l.nahrung = g.capOf(p.id, k.island); l.alkohol = 0;
  for (const h of hs) h.need = { nahrung: 1, stoff: 1, alkohol: 0 };
  brain(p).wait = { ...(brain(p).wait ?? {}), steuer: 0 };
  decide1(g, p);
  check('84 Siedler ohne Alkohol: das Baumaterial für Aufstiege bleibt frei (keine Alkohol-Sperre unter 120 Siedlern)', !k.matLock);
  check('Steuer der Siedler ohne Alkohol unter 34 % (wie ein Spieler sie senkt)', g.taxRate(1, p.id) < 34, `${g.taxRate(1, p.id)} %`);
  for (const h of hs) h.need = { nahrung: 1, stoff: 1, alkohol: 1 };
  brain(p).wait!.steuer = 0;
  decide1(g, p);
  check('… voll versorgt etwas über dem Standardsatz von 34 %, aber unter dem Höchstsatz (45 %)', g.taxRate(1, p.id) > 34 && g.taxRate(1, p.id) < 45, `${g.taxRate(1, p.id)} %`);
  // ab 120 Siedlern (je erreicht) werden nur so viele Siedler, wie Alkohol bekommen – sonst bliebe für die ersten Bürger nichts
  wohnhaeuser(g, p, k, 7, 1, 7);
  for (const b of g.buildings) if (b.owner === p.id && ['weingut', 'rumbrennerei', 'brauerei'].includes(b.type)) g.forceRemove(b);
  l.alkohol = 0; l.stoff = g.capOf(p.id, k.island); l.nahrung = g.capOf(p.id, k.island);
  brain(p).erw = undefined; brain(p).erwT = 1e9; // diesmal keine weitere Insel planen (der Denkschritt baut dann die Heimat)
  decide1(g, p);
  check('ab 120 Siedlern ohne Alkohol: Aufstieg der Pioniere gesperrt (der Alkohol bleibt für die ersten Bürger)', g.reached({ tier: 1, n: 120 }, p.id) && !!k.matLock, `${g.maxPop(1, p.id)} Siedler`);
}

// ---------- 13. KI2b: Söldner, Rüsten ohne Hunger ----------
{
  const { g, p, k } = aufbau(5, 2);
  check('Testaufbau: Eroberin', persoenlichkeit(p).id === 'eroberin');
  wohnhaeuser(g, p, k, 15, 1, 7);
  check('ohne Krieg und vor Minute 45 keine Söldner (Soll 0)', sollTruppen(g, p) === 0);
  declareWar(g, HUMAN, p.id);
  check('im Krieg ohne Burg: Soll-Truppen (Söldner)', sollTruppen(g, p) > 0, `${sollTruppen(g, p)}`);
  p.money = 20000;
  const m0 = p.money;
  for (let i = 0; i < 24; i++) { g.time += 5; tickAIMilitary(g); }
  const n = g.units.filter((u) => u.owner === p.id).length;
  check('Eroberin rüstet im Krieg ohne 200 Siedler: höchstens ein Söldner je 40 Sekunden, gegen Geld', n >= 1 && n <= 3 && p.money < m0, `${n} Soldaten in 2 min, ${Math.round(m0 - p.money)} Taler`);
  // Rüsten lässt Häuser nicht verhungern: hungern viele Häuser, gibt es keine Söldner (erst Nahrung)
  for (const h of g.buildings.filter((o) => o.owner === p.id && o.type === 'haus')) h.short.nahrung = true;
  const m1 = p.money, n1 = g.units.filter((u) => u.owner === p.id).length;
  for (let i = 0; i < 24; i++) { g.time += 5; tickAIMilitary(g); }
  check('… hungern die Häuser, kauft sie keine Söldner und keine Waffen', g.units.filter((u) => u.owner === p.id).length === n1 && p.money >= m1 - 1, `${n1} → ${g.units.filter((u) => u.owner === p.id).length}, ${Math.round(m1 - p.money)} Taler`);
  const h = ai(g, 1);
  check('der Händler im Frieden wirbt keine Söldner an', sollTruppen(g, h) === 0 && !g.units.some((u) => u.owner === h.id));
  // die Eroberin hält ab Minute 45 auch im Frieden Söldner – aber nicht bei „leicht“
  const gn = Game.create(5, 3), gl = Game.create(5, 3, { schwierigkeit: 'leicht' });
  gn.time = gl.time = 3600;
  check('Eroberin im Frieden ab Minute 45: Söldner bei „normal“, nicht bei „leicht“', sollTruppen(gn, ai(gn, 2)) > 0 && sollTruppen(gl, ai(gl, 2)) === 0, `${sollTruppen(gn, ai(gn, 2))} / ${sollTruppen(gl, ai(gl, 2))}`);
  const gs = Game.create(5, 3, { schwierigkeit: 'schwer' });
  declareWar(gs, HUMAN, 2); declareWar(gl, HUMAN, 2); declareWar(gn, HUMAN, 2);
  check('im Krieg: leicht < normal < schwer', sollTruppen(gl, ai(gl, 2)) < sollTruppen(gn, ai(gn, 2)) && sollTruppen(gn, ai(gn, 2)) < sollTruppen(gs, ai(gs, 2)), `${sollTruppen(gl, ai(gl, 2))} / ${sollTruppen(gn, ai(gn, 2))} / ${sollTruppen(gs, ai(gs, 2))}`);
}

// ---------- 14. KI2b: Angriffswellen – Überfall mit dem Routenschiff, Angriff der Kriegsschiffe ----------
{
  const { g, p, k } = aufbau(5, 2);
  const home = g.islands.find((i) => i.heimat)!;
  const hk = near(g, 'kontor', home.cx, home.cy, HUMAN, home.id);
  check('Testaufbau: Kontor des Spielers als Ziel', !!hk);
  const [kx, ky] = g.center(k);
  for (let i = 0; i < 5; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(kx) + 2 + (i % 3), Math.floor(ky) + 2 + Math.floor(i / 3));
  const ship = g.ships.find((s) => s.owner === p.id)!;
  ship.slots = ship.slots.map(() => ({ g: null, n: 0 }));
  setRoute(g, ship, { stops: [{ kontor: k.id, laden: { holz: 10 }, entladen: {} }, { kontor: hk!.id, laden: {}, entladen: { holz: 10 } }], on: true, next: 0 });
  declareWar(g, HUMAN, p.id);
  p.money = 20000;
  for (let i = 0; i < 40 && route(g, ship); i++) { g.time += 5; tickAIMilitary(g); }
  run(g, 20);
  const boarding = (ship.troops?.length ?? 0) + g.units.filter((u) => u.owner === p.id && u.board === ship.id).length;
  check('im Krieg fährt das Schiff der Handelsroute die Truppen (Route ruht, Soldaten steigen ein)', !route(g, ship) && boarding > 0, `Route ${route(g, ship) ? 'läuft' : 'ruht'}, an Bord/beim Einsteigen ${boarding}`);
  // Kriegsschiff ohne Soldaten greift das Kontor des Spielers an
  const g2 = aufbau(5, 2);
  const home2 = g2.g.islands.find((i) => i.heimat)!;
  near(g2.g, 'kontor', home2.cx, home2.cy, HUMAN, home2.id);
  const w = g2.g.ships.find((s) => s.owner === g2.p.id)!;
  w.type = 'krieg_klein'; w.guns = 8; w.slots = w.slots.map(() => ({ g: null, n: 0 })); w.path = [];
  declareWar(g2.g, HUMAN, g2.p.id);
  g2.p.money = 0; // keine Söldner (sonst nähmen sie das Schiff für einen Überfall)
  g2.g.time += 5; tickAIMilitary(g2.g);
  const b2 = brain(g2.p);
  check('Kriegsschiffe greifen im Krieg auch ohne Soldaten ein Kontor des Spielers an (Welle gezählt)', (b2.wellen ?? 0) >= 1 && (b2.seeW ?? 0) >= 1 && (w.path.length > 0 || w.target !== undefined), `Wellen ${b2.wellen ?? 0}`);
  const g3 = aufbau(5, 2);
  const home3 = g3.g.islands.find((i) => i.heimat)!;
  near(g3.g, 'kontor', home3.cx, home3.cy, HUMAN, home3.id);
  const w3 = g3.g.ships.find((s) => s.owner === g3.p.id)!;
  w3.type = 'krieg_klein'; w3.guns = 8;
  for (let i = 0; i < 10; i++) { g3.g.time += 5; tickAIMilitary(g3.g); }
  check('… im Frieden nie (Angriffe nur im Krieg, also nach der Vorwarnung)', !(brain(g3.p).wellen ?? 0));
}

// ---------- 15. KI2b: Werft erst nach der Kolonie, dann ein zweites Schiff ----------
{
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  wohnhaeuser(g, p, k, 19, 1, 7);
  const l = g.lagerOf(p.id, k.island)!;
  const fill = () => { const cap = g.capOf(p.id, k.island); for (const gd of ['holz', 'werkzeug', 'stein', 'stoff', 'nahrung', 'alkohol'] as const) l[gd] = Math.min(30, cap); };
  const b = brain(p);
  b.erwT = 1e9; // keine weitere Insel planen (sonst spart sie dafür)
  const werft = () => g.buildings.find((o) => o.owner === p.id && o.type === 'werft');
  for (let i = 0; i < 30 && !werft(); i++) { p.money = 1700; fill(); g.time += 3; decide1(g, p); }
  check('ohne Kolonie baut die KI mit 1 700 Talern keine Werft (erst die zweite Insel)', !werft());
  const other = g.islands.find((i) => i.id !== k.island && !i.heimat && i.land > 300 && !g.buildings.some((o) => o.island === i.id))!;
  const kol = near(g, 'kontor', other.cx, other.cy, p.id, other.id);
  check('Testaufbau: Kolonie', !!kol);
  for (let i = 0; i < 40 && !werft(); i++) { p.money = 1700; fill(); g.time += 3; decide1(g, p); }
  check('nach der Kolonie gehört die Werft zum Nötigen', !!werft(), `nach ${g.buildings.filter((o) => o.owner === p.id).length} Gebäuden`);
  const w = werft();
  for (let i = 0; i < 20 && w && !w.job; i++) { p.money = 1000; fill(); g.time += 3; decide1(g, p); }
  check('… und dort bestellt sie mit 1 000 Talern ein zweites Handelsschiff', w?.job?.ship === 'handel_klein', `${w?.job?.ship ?? 'kein Auftrag'}`);
}

// ---------- 16. KI2b: Kontor verloren, Marktplatz steht: neu gründen (mit Schiff) oder aufgeben (ohne) ----------
{
  const mk = () => {
    const g = Game.create(5, 1);
    const msgs = quiet(g);
    ensurePirates(g);
    run(g, 9 * 60);
    const q = ai(g, 1), kk = g.kontor(q.id)!;
    if (!g.buildings.some((o) => o.owner === q.id && o.type === 'markt')) near(g, 'markt', kk.x + 6, kk.y + 6, q.id, kk.island);
    return { g, q, kk, msgs };
  };
  const a = mk();
  check('Testaufbau: Marktplatz steht', a.g.buildings.some((o) => o.owner === a.q.id && o.type === 'markt'));
  a.g.forceRemove(a.kk);
  run(a.g, 300);
  check('mit Handelsschiff: nach dem Verlust des Kontors gründet der Gegner auf der Insel ein neues (≤ 5 min)', !!a.g.kontor(a.q.id) && !a.q.defeated, a.msgs.filter((t) => t.includes(a.q.name)).join(' | '));
  const b = mk();
  for (const s of b.g.ships.filter((x) => x.owner === b.q.id)) b.g.ships.splice(b.g.ships.indexOf(s), 1);
  b.g.forceRemove(b.kk);
  run(b.g, 120);
  check('ohne Schiff: nach 2 min noch im Spiel (der Marktplatz hält das Land)', !b.q.defeated);
  run(b.g, 520);
  check('… nach 10 min gibt er auf: ausgeschieden, seine Gebäude verfallen', !!b.q.defeated && !b.g.buildings.some((o) => o.owner === b.q.id), `${b.g.buildings.filter((o) => o.owner === b.q.id).length} Gebäude`);
}

// ---------- 17. KI2b: keine doppelte Werkstatt, keine Schweinezucht auf der Weide der Schafe ----------
{
  const { g, p, k } = aufbau(5, 2);
  const [kx, ky] = g.center(k);
  const bk = near(g, 'baeckerei', kx + 4, ky + 4, p.id, k.island)!;
  bk.status = 'rohstoff';
  check('keine zweite Bäckerei neben einer, der das Mehl fehlt', werkstattUnnoetig(g, p, k.island, 'baeckerei'));
  bk.status = 'ok';
  check('… arbeitet sie, darf eine zweite kommen', !werkstattUnnoetig(g, p, k.island, 'baeckerei'));
  const sf = near(g, 'schaffarm', kx - 6, ky - 6, p.id, k.island)!;
  const l = g.lagerOf(p.id, k.island)!;
  l.stoff = 0;
  const [sx, sy] = g.center(sf);
  check('Stoffe knapp: keine Schweinezucht auf der Weide einer Schaffarm', !weideFrei(g, p, k.island, Math.floor(sx) + 2, Math.floor(sy)));
  check('… weiter weg schon', weideFrei(g, p, k.island, Math.floor(sx) + 14, Math.floor(sy)));
  l.stoff = Math.min(30, g.capOf(p.id, k.island)); brain(p).mangel = {};
  check('… und genug Stoffe da: auch daneben', weideFrei(g, p, k.island, Math.floor(sx) + 2, Math.floor(sy)));
}

// ---------- 18. KI2c: Kriegsschiffe bewaffnen, Söldner mit kleiner Kasse, Kriegskasse, Stau der Karren, Vorrat ----------
{
  // Kriegsschiff am Kontor: im Krieg lädt es schon mit 1 500 Talern mehrere Kanonen (vorher erst über 800 Talern Polster)
  const { g, p, k } = aufbau(5, 2);
  const w = g.ships.find((s) => s.owner === p.id)!;
  const at = dockAt(g, k)!;
  w.type = 'krieg_klein'; w.guns = 0; w.slots = w.slots.map(() => ({ g: null, n: 0 })); w.x = at[0]; w.y = at[1]; w.path = [];
  declareWar(g, HUMAN, p.id);
  wohnhaeuser(g, p, k, 8, 0, 3);
  // genug Söldner da (sonst kämen zuerst sie dran)
  const [kx, ky] = g.center(k);
  for (let i = 0; i < 10; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(kx) + 2 + (i % 3), Math.floor(ky) + 2 + Math.floor(i / 3));
  p.money = 1500;
  g.time += 5; tickAIMilitary(g);
  check('im Krieg lädt ein Kriegsschiff schon mit 1 500 Talern mindestens 2 Kanonen', (w.guns ?? 0) >= 2, `${w.guns ?? 0} Kanonen, Kasse ${Math.round(p.money)}`);
  const wf = near(g, 'werft', kx, ky, p.id, k.island);
  check('Testaufbau: Werft', !!wf);
  w.guns = 2;
  check('… mit Werft und einem Kriegsschiff unter 4 Kanonen fehlt die Flotte noch (erst bewaffnen, dann ein weiteres Schiff)', flotteFehlt(g, p, true));
  w.guns = 8;
  check('… mit 8 Kanonen nicht mehr', !flotteFehlt(g, p, true));
}
{
  // Söldner im Krieg schon mit 900 Talern in der Kasse (vorher brauchte der zweite 1 012 Taler)
  const { g, p, k } = aufbau(5, 2);
  wohnhaeuser(g, p, k, 8, 0, 3);
  declareWar(g, HUMAN, p.id);
  const [kx, ky] = g.center(k);
  spawnUnit(g, 'infanterie', p.id, Math.floor(kx) + 2, Math.floor(ky) + 2);
  p.money = 900;
  g.time += 5; tickAIMilitary(g);
  check('im Krieg wirbt die Eroberin auch mit 900 Talern einen weiteren Söldner an', g.units.filter((u) => u.owner === p.id).length === 2, `${g.units.filter((u) => u.owner === p.id).length} Soldaten`);
  check('… und mit nur 2 Soldaten spart sie fürs Militär (das Wachsen ruht)', kriegskasse(g, p));
  for (let i = 0; i < 8; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(kx) + 2 + (i % 3), Math.floor(ky) + 3 + Math.floor(i / 3));
  check('… mit genug Soldaten und noch ohne Werft-Erlaubnis nicht mehr', !kriegskasse(g, p));
  const h = ai(g, 1);
  check('der Händler im Frieden spart nicht fürs Militär', !kriegskasse(g, h));
}
{
  // Stau der Marktkarren: eine volle Bäckerei, während im Lager kaum Nahrung liegt
  const { g, p, k } = aufbau(5, 2);
  const [kx, ky] = g.center(k);
  const bk = near(g, 'baeckerei', kx + 3, ky + 3, p.id, k.island)!;
  g.recompute();
  const l = g.lagerOf(p.id, k.island)!;
  bk.status = 'lagerVoll'; bk.stock = 4; l.nahrung = 2;
  check('volle Bäckerei, kaum Nahrung im Lager: Stau erkannt (dort kommt ein Marktplatz mit Karren hin)', stauBetriebe(g, p, k.island).some((s) => s.w === 2), JSON.stringify(stauBetriebe(g, p, k.island)));
  l.nahrung = g.capOf(p.id, k.island);
  check('… ist das Lager voll Nahrung, ist es kein Stau', stauBetriebe(g, p, k.island).length === 0);
  // Stau bei knapper Nahrung: Holzfäller ruhen, solange das Holzlager voll ist (die Karren holen dann die Nahrung)
  const hf = g.buildings.find((o) => o.owner === p.id && o.island === k.island && o.type === 'holzfaeller') ?? near(g, 'holzfaeller', kx - 4, ky - 4, p.id, k.island)!;
  g.recompute();
  bk.status = 'lagerVoll'; bk.stock = 4; l.nahrung = 2; l.holz = g.capOf(p.id, k.island);
  brain(p).wait = { ...(brain(p).wait ?? {}), ruhe: 0 };
  decide1(g, p);
  check('Nahrung knapp und im Stau, Holzlager voll: Holzfäller ruhen (Karren frei für die Nahrung)', !!hf.off);
  l.nahrung = g.capOf(p.id, k.island); l.holz = 2;
  brain(p).wait!.ruhe = 0;
  decide1(g, p);
  check('… ist der Stau vorbei, arbeiten sie wieder', !hf.off);
}
{
  // Vorrat statt Erzeugung: Ein halb volles Lager Stoffe ohne Weberei hält die Aufstiege der Pioniere nicht mehr offen
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  wohnhaeuser(g, p, k, 14, 1, 7);
  wohnhaeuser(g, p, k, 6, 0, 3);
  for (const b of g.buildings.filter((o) => o.owner === p.id && (o.type === 'weberei' || o.type === 'schaffarm' || o.type === 'baumwollplantage'))) g.forceRemove(b);
  const l = g.lagerOf(p.id, k.island)!;
  const cap = g.capOf(p.id, k.island);
  l.stoff = Math.floor(cap * 0.6); l.nahrung = cap; l.alkohol = 0;
  p.money = 1000;
  brain(p).erw = undefined; brain(p).erwT = 1e9;
  decide1(g, p);
  check('Stoffe nur im Lager (keine Weberei, Verbrauch über 4 t je Minute): Aufstiege gesperrt, bevor der Vorrat aufgebraucht ist', !!k.matLock, `Stoffe ${l.stoff} von ${cap}`);
}
{
  // Kein Platz mehr für Nahrungsbetriebe auf der Heimat und zu wenig Nahrung: Nahrung wird zur Mangelware (für eine Kolonie)
  const { g, p, k } = aufbau(5, 2);
  wohnhaeuser(g, p, k, 30, 0, 3);
  for (const b of g.buildings.filter((o) => o.owner === p.id && o.island === k.island && BUILDINGS[o.type].prod?.output === 'nahrung')) g.forceRemove(b);
  (brain(p).platz ??= {}).nahrung = g.time;
  brain(p).erw = undefined; brain(p).erwT = 1e9;
  const essenLager = g.lagerOf(p.id, k.island)!;
  essenLager.nahrung = g.capOf(p.id, k.island);
  decide1(g, p);
  check('KI4: volles Nahrungslager, das nicht sinkt – (noch) keine Mangelware', (brain(p).mangel?.nahrung ?? 0) === 0, JSON.stringify(brain(p).mangel));
  essenLager.nahrung = g.capOf(p.id, k.island) * 0.5;
  brain(p).platz!.nahrung = g.time;
  decide1(g, p);
  check('Nahrung fehlt und auf der Heimat ist kein Platz: Nahrung gilt als Mangelware (die KI holt sie von einer Kolonie)', (brain(p).mangel?.nahrung ?? 0) > 0.5, JSON.stringify(brain(p).mangel));
}
{
  // Hungernde Häuser senken die Steuern nicht (ihre Zufriedenheit bleibt ohnehin unten – das Geld braucht die KI für Nahrung)
  const { g, p, k } = aufbau(5, 2);
  wohnhaeuser(g, p, k, 12, 1, 7);
  const l = g.lagerOf(p.id, k.island)!;
  l.stoff = g.capOf(p.id, k.island); l.alkohol = g.capOf(p.id, k.island);
  // wirklich alle Siedlerhäuser – auch die, die in den 9 Minuten davor von selbst aufgestiegen sind (KI3)
  for (const h of g.buildings) if (h.owner === p.id && h.type === 'haus' && h.tier === 1) h.need = { nahrung: 0, stoff: 1, alkohol: 1 };
  brain(p).wait = { ...(brain(p).wait ?? {}), steuer: 0 };
  decide1(g, p);
  check('alle Siedlerhäuser hungern: die KI senkt die Steuer nicht (Standardsatz 34 % statt 15 %)', g.taxRate(1, p.id) >= 34, `${g.taxRate(1, p.id)} %`);
}
{
  // Tief im Minus mit negativer Bilanz entlässt die KI Soldaten (spart Sold)
  const { g, p, k } = aufbau(5, 2);
  const [kx, ky] = g.center(k);
  for (let i = 0; i < 4; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(kx) + 2 + i, Math.floor(ky) + 2);
  for (const h of g.buildings.filter((o) => o.owner === p.id && o.type === 'haus')) h.residents = 0;
  p.money = -2000;
  g.time += 5; tickAIMilitary(g);
  check('tief im Minus und die Bilanz negativ: ein Soldat wird entlassen', g.units.filter((u) => u.owner === p.id).length === 3, `${g.units.filter((u) => u.owner === p.id).length} Soldaten`);
}

// ---------- 19. KI2d: Dienste für den Aufstieg, Kirche mit Sparziel, strenges Sparen, Söldner, Wache, Steinbruch ----------
/** Lager auffüllen (Testaufbau) */
const fuellen = (g: Game, p: Player, k: Building, goods: Partial<Record<string, number>>) => {
  const l = g.lagerOf(p.id, k.island)! as Record<string, number>, cap = g.capOf(p.id, k.island);
  for (const [gd, n] of Object.entries(goods)) l[gd] = Math.min(cap, n ?? 0);
};
const zaehle = (g: Game, p: Player, type: string) => g.buildings.filter((o) => o.owner === p.id && o.type === type).length;
{
  // Wirtshaus und Schule schon mit kleiner Kasse – und dort, wo sie wartende Häuser wirklich abdecken
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const hs = wohnhaeuser(g, p, k, 16, 1, 7);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  for (let i = 0; i < 40 && (!zaehle(g, p, 'wirtshaus') || !zaehle(g, p, 'schule')); i++) {
    p.money = 700;
    fuellen(g, p, k, { holz: 30, werkzeug: 30, stein: 30, alkohol: 200, stoff: 200, nahrung: 200 });
    for (const h of hs) { h.happy = 1; h.residents = 7; }
    g.time += 3; decide1(g, p);
  }
  check('16 wartende Siedlerhäuser, 700 Taler: Wirtshaus und Schule werden gebaut (vorher erst ab 750 bzw. 990 Talern)', zaehle(g, p, 'wirtshaus') >= 1 && zaehle(g, p, 'schule') >= 1, `Wirtshaus ${zaehle(g, p, 'wirtshaus')}, Schule ${zaehle(g, p, 'schule')}`);
  g.recompute();
  const beide = hs.filter((h) => g.coverage.get(h.id)?.has('wirtshaus') && g.coverage.get(h.id)?.has('schule')).length;
  check('… und mindestens 3 der wartenden Häuser haben danach beide Dienste', beide >= 3, `${beide} Häuser`);
  check('… und es entsteht kein zweites Wirtshaus für dieselben Häuser', zaehle(g, p, 'wirtshaus') <= 2, `${zaehle(g, p, 'wirtshaus')} Wirtshäuser`);
}
{
  // Kirche für die ersten Kaufleute: Sparziel samt Baumaterial, dann der Bau
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const hs = wohnhaeuser(g, p, k, 14, 2, 15);
  check('Testaufbau: 210 Bürger (Kirche und Badehaus frei)', g.reached({ tier: 2, n: 210 }, p.id), `${g.maxPop(2, p.id)}`);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  p.money = 1000;
  fuellen(g, p, k, { holz: 30, werkzeug: 0, stein: 0, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 100, tabakwaren: 100 });
  for (const h of hs) h.happy = 1;
  decide1(g, p);
  check('14 wartende Bürgerhäuser: die KI spart für Kirche oder Badehaus samt Steinen und Werkzeug (Sparziel über 2 000 Taler)', (b.sparziel ?? 0) > 2000 && b.sparZweck === 'kirche', `Sparziel ${b.sparziel} (${b.sparZweck})`);
  for (let i = 0; i < 30 && !zaehle(g, p, 'kirche'); i++) {
    p.money = 2400;
    fuellen(g, p, k, { holz: 30, werkzeug: 20, stein: 60, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 100, tabakwaren: 100 });
    for (const h of hs) { h.happy = 1; h.residents = 15; }
    g.time += 3; decide1(g, p);
  }
  check('… mit dem Geld beisammen baut sie die Kirche (vorher kam sie nie)', zaehle(g, p, 'kirche') >= 1);
}
{
  // Strenges Sparen: nach 4 Minuten unter dem Sparziel
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const hs = wohnhaeuser(g, p, k, 14, 2, 15);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  // (KI2d) ohne den Vorrang für die Kirche (der spart sofort streng, siehe unten) – hier zählt die 4-Minuten-Regel
  b.vorrangPause = 1e9;
  const t0 = g.time;
  let frueh = true;
  for (let i = 0; i < 110; i++) {
    p.money = 900;
    fuellen(g, p, k, { holz: 30, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 100, tabakwaren: 100 });
    for (const h of hs) { h.happy = 1; h.residents = 15; }
    g.time += 3; decide1(g, p);
    if (g.time - t0 < 200 && streng(g, p)) frueh = false;
  }
  check('Kasse 5 Minuten unter dem Sparziel: die KI spart streng (vorher nie – das Geld ging in kleinere Bauten)', streng(g, p) && frueh, `Sparziel ${b.sparziel}, seit ${Math.round(g.time - (b.sparSeit ?? g.time))} s, vorher schon streng: ${!frueh}`);
}
{
  // (KI2d) Vorrang für Kirche und Badehaus: 14 fertige Bürgerhäuser warten → sofort streng sparen, keine neue Insel, keine
  // Werft; nach 15 Minuten ohne Erfolg 10 Minuten Pause
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const hs = wohnhaeuser(g, p, k, 14, 2, 15);
  const b = brain(p);
  b.erw = undefined; b.erwT = undefined;
  p.money = 900;
  fuellen(g, p, k, { holz: 30, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 100, tabakwaren: 100 });
  for (const h of hs) { h.happy = 1; h.residents = 15; }
  decide1(g, p);
  check('KI2d: 14 Bürgerhäuser warten nur auf die Kirche – Vorrang, Sparziel für sie und sofort streng', !!b.vorrang && b.sparZweck === 'kirche' && streng(g, p), `Vorrang ${b.vorrang?.s}, Sparziel ${b.sparziel} (${b.sparZweck}), streng ${streng(g, p)}`);
  check('… und sie spart dann nicht zugleich für eine weitere Insel oder die Werft', !b.sparen && !b.werftSparen && !b.erw, `sparen ${b.sparen}, werftSparen ${b.werftSparen}`);
  const t0 = g.time;
  for (let i = 0; i < 320 && b.vorrang; i++) {
    p.money = 900;
    fuellen(g, p, k, { holz: 30, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 100, tabakwaren: 100 });
    for (const h of hs) { h.happy = 1; h.residents = 15; }
    g.time += 3; decide1(g, p);
  }
  const dauer = g.time - t0;
  check('… kommt die Kirche nicht zustande (zu wenig Geld), endet der Vorrang nach höchstens 15 Minuten und pausiert', !b.vorrang && dauer <= 960 && (b.vorrangPause ?? 0) > g.time, `nach ${Math.round(dauer)} s, Pause bis ${Math.round(b.vorrangPause ?? 0)}`);
}
{
  // Söldner im Frieden nur die Eroberin
  const mk = (i: number) => {
    const { g, p, k } = aufbau(5, i);
    wohnhaeuser(g, p, k, 30, 1, 7);
    g.time = Math.max(g.time, 3000);
    p.money = 5000;
    for (let j = 0; j < 6; j++) { g.time += 5; tickAIMilitary(g); p.money = 5000; }
    return g.units.filter((u) => u.owner === p.id).length;
  };
  const bau = mk(3), ero = mk(2);
  check('im Frieden wirbt der Baumeister ab 200 Siedlern ohne Burg keine Söldner an (vorher bis zu 10)', bau === 0, `${bau} Soldaten`);
  check('… die Eroberin schon', ero >= 1, `${ero} Soldaten`);
}
{
  // Überfall: einer bleibt als Wache daheim
  const { g, p, k } = aufbau(5, 2);
  const home = g.islands.find((i) => i.heimat)!;
  near(g, 'kontor', home.cx, home.cy, HUMAN, home.id);
  const [kx, ky] = g.center(k);
  for (let i = 0; i < 4; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(kx) + 2 + (i % 2), Math.floor(ky) + 2 + Math.floor(i / 2));
  const ship = g.ships.find((s) => s.owner === p.id)!;
  ship.slots = ship.slots.map(() => ({ g: null, n: 0 })); setRoute(g, ship, null);
  declareWar(g, HUMAN, p.id);
  for (let i = 0; i < 60 && !g.units.some((u) => u.owner === p.id && u.board === ship.id); i++) { p.money = 0; g.time += 5; tickAIMilitary(g); run(g, 1); }
  const fahren = g.units.filter((u) => u.owner === p.id && (u.board === ship.id || u.ship === ship.id)).length;
  const daheim = g.units.filter((u) => u.owner === p.id && u.board === undefined && u.ship === undefined).length;
  check('Überfall mit 4 Soldaten: 3 fahren mit, einer bleibt als Wache daheim', fahren >= 1 && daheim >= 1, `${fahren} an Bord, ${daheim} daheim`);
}
{
  // Steinbruch gehört zum Nötigen, sobald es Siedler gibt (Insel mit Berg)
  let done = false;
  for (const seed of [5, 1, 2, 3]) {
    if (done) break;
    for (const i of [1, 2, 3]) {
      const { g, p, k } = aufbau(seed, i);
      let berg = false;
      for (let j = 0; j < g.tiles.length && !berg; j++) if (g.tiles[j] === T.Berg && g.islandOf[j] === k.island) berg = true;
      if (!berg) continue;
      for (const o of g.buildings.filter((x) => x.owner === p.id && x.type === 'steinbruch')) g.forceRemove(o);
      g.popByTier = () => [3000, 0, 0, 0, 0];
      wohnhaeuser(g, p, k, 6, 1, 7);
      const b = brain(p);
      b.erw = undefined; b.erwT = 1e9;
      for (let n = 0; n < 40 && !zaehle(g, p, 'steinbruch'); n++) {
        p.money = 600;
        fuellen(g, p, k, { holz: 30, werkzeug: 30, alkohol: 50, stoff: 50, nahrung: 200 });
        g.time += 3; decide1(g, p);
      }
      check('Insel mit Berg, erste Siedler, 600 Taler: der Steinbruch kommt (vorher erst mit voller Reserve)', zaehle(g, p, 'steinbruch') >= 1);
      done = true;
      break;
    }
  }
  if (!done) check('Testaufbau: Gegner auf einer Insel mit Berg', false);
}
{
  // Gewürze für Bürger beim Händler, auch während die KI spart
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const hs = wohnhaeuser(g, p, k, 14, 2, 15);
  k.level = 1; // Hafenkontor: Plätze für den Grundbedarf und die Gewürze
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  p.money = 1200;
  fuellen(g, p, k, { holz: 30, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 0, tabakwaren: 0 });
  for (const h of hs) h.happy = 1;
  g.time += 31; // die Aufträge prüft die KI alle 30 Sekunden, den Verbrauch der neuen Häuser das Spiel jede Sekunde
  decide1(g, p);
  check('Bürger ohne Gewürze, Kasse unter dem Sparziel: trotzdem ein Auftrag für Gewürze oder Tabakwaren beim Händler', orders(g, k).some((o) => o.buy && (o.g === 'gewuerze' || o.g === 'tabakwaren')), `Sparziel ${b.sparziel}, Aufträge ${orders(g, k).map((o) => `${o.buy ? '+' : '-'}${o.g}`).join(' ')}`);
}

// ---------- 20. KI2d: Aufstiegswaren, Kolonie-Leistung, Steuern in der Not, Aufstiege nur mit Versorgung ----------
/** Siedlerhäuser bereit zum Aufstieg: voll, zufrieden, Wirtshaus und Schule in der Nähe (Testaufbau) */
const bereitMachen = (g: Game, hs: Building[]) => {
  for (const h of hs) { h.happy = 1; h.residents = TIERS[h.tier].maxResidents; g.coverage.set(h.id, new Set(['markt', 'kapelle', 'wirtshaus', 'schule'])); }
};
{
  // Gewürze-Fehler: Bürger verbrauchen über 7 t Gewürze je Minute, die keine eigene Kette macht; eine Kolonie liefert (auf dem
  // Papier) Tabakwaren. Vorher kaufte die KI für wartende Siedlerhäuser alle 30 s bis zu 15 t Gewürze am Kontor.
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  wohnhaeuser(g, p, k, 14, 2, 15);
  const sd = wohnhaeuser(g, p, k, 6, 1, 7);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  const other = g.islands.find((i) => i.id !== k.island && !i.heimat && i.land > 300 && !g.buildings.some((o) => o.island === i.id))!;
  const kol = near(g, 'kontor', other.cx, other.cy, p.id, other.id)!;
  check('Testaufbau: Kolonie (für Gewürze-Test)', !!kol);
  b.kol = { [kol.island]: ['tabakwaren'] };
  b.kolOut = { [kol.island]: { tabakwaren: 12 } };
  const l = g.lagerOf(p.id, k.island)!;
  let gekauft = 0;
  for (let i = 0; i < 4; i++) {
    fuellen(g, p, k, { holz: 30, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 0, tabakwaren: 0 });
    p.money = 3000;
    bereitMachen(g, sd);
    b.turn = 0; b.wait = { ...(b.wait ?? {}), lager: 0 };
    g.time += 1; // der Verbrauch der Insel wird je Spielsekunde neu gezählt
    decide1(g, p);
    gekauft += l.gewuerze;
    b.kolOut = { [kol.island]: { tabakwaren: 12 } };
  }
  check('KI2d: Bürger verbrauchen Gewürze ohne eigene Kette – die KI kauft sie nicht laufend am Kontor (vorher 15 t alle 30 s)', gekauft <= 2, `${gekauft} t gekauft`);
}
{
  // … die erste Tonne für die ersten Bürger kauft sie aber weiterhin
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const sd = wohnhaeuser(g, p, k, 6, 1, 7);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  const l = g.lagerOf(p.id, k.island)!;
  fuellen(g, p, k, { holz: 30, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 0, tabakwaren: 0 });
  p.money = 3000;
  bereitMachen(g, sd);
  b.turn = 0; b.wait = { ...(b.wait ?? {}), lager: 0 };
  decide1(g, p);
  check('… die erste Tonne für die ersten Bürger kauft sie weiterhin', l.gewuerze + l.tabakwaren >= 1, `Gewürze ${l.gewuerze}, Tabakwaren ${l.tabakwaren}`);
}
{
  // Leistung einer Kolonie: was die Betriebe wirklich erzeugen – ein Betrieb, der nicht arbeitet (Lager voll, keine Felder),
  // zählt nicht
  const { g, p, k } = aufbau(5, 2);
  const w = near(g, 'weberei', g.center(k)[0] + 6, g.center(k)[1] + 6, p.id, k.island)!;
  check('Testaufbau: Weberei', !!w);
  w.active = 0;
  const still = erzeugt(g, [w]).stoff ?? 0;
  w.active = 1; w.eff = 1;
  const voll = erzeugt(g, [w]).stoff ?? 0;
  check('KI2d: Leistung nach echter Arbeit – ruhende Weberei 0 t, arbeitende 12 t Stoffe je Minute', still === 0 && Math.abs(voll - 12) < 0.01, `${still} / ${voll}`);
}
{
  // Steuern in der Not: Kasse fast leer und Bilanz im Minus – der volle tragbare Satz (sonst 4 Punkte darunter)
  const { g, p, k } = aufbau(5, 2);
  const hs = wohnhaeuser(g, p, k, 12, 1, 7);
  fuellen(g, p, k, { stoff: 200, alkohol: 200, nahrung: 200 });
  for (const h of hs) h.need = { nahrung: 1, stoff: 1, alkohol: 1 };
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  p.money = 2000; b.turn = 0; b.wait = { ...(b.wait ?? {}), steuer: 0 };
  decide1(g, p);
  const normal = g.taxRate(1, p.id);
  for (const h of g.buildings) if (h.owner === p.id && h.type === 'haus') h.residents = 0;
  (g as unknown as { popCache: Map<number, number> }).popCache.clear();
  const inc = g.incomePerMinute(p.id);
  p.money = 100; b.turn = 0; b.wait = { ...(b.wait ?? {}), steuer: 0 };
  decide1(g, p);
  const not = g.taxRate(1, p.id);
  check('KI2d: Kasse fast leer, Bilanz im Minus – Steuer 4 Punkte höher (der volle tragbare Satz)', inc.tax - inc.upkeep < 0 && not === normal + 4, `${normal} % → ${not} % (Bilanz ${Math.round(inc.tax - inc.upkeep)})`);
}
{
  // Viele Aufstiege auf einmal nur, wenn Stoffe und Alkohol auf Dauer reichen: die ersten 3 Bürgerhäuser immer
  const mk = (buerger: number) => {
    const { g, p, k } = aufbau(5, 2);
    g.popByTier = () => [3000, 0, 0, 0, 0];
    for (const o of g.buildings.filter((x) => x.owner === p.id && ['weberei', 'schaffarm', 'baumwollplantage', 'brauerei', 'weingut', 'rumbrennerei'].includes(x.type))) g.forceRemove(o);
    if (buerger) wohnhaeuser(g, p, k, buerger, 2, 15);
    const sd = wohnhaeuser(g, p, k, 10, 1, 7);
    const b = brain(p);
    b.erw = undefined; b.erwT = 1e9;
    fuellen(g, p, k, { holz: 100, werkzeug: 100, stein: 100, alkohol: 100, stoff: 100, nahrung: 1000, gewuerze: 100, tabakwaren: 100 });
    p.money = 3000;
    bereitMachen(g, sd);
    b.turn = 0;
    g.time += 1; // der Verbrauch der Insel wird je Spielsekunde neu gezählt
    decide1(g, p);
    return !!k.matLock;
  };
  const zwei = mk(2), vier = mk(4);
  check('KI2d: ohne eigene Stoffe und Alkohol dürfen die ersten Bürger kommen (2 Bürgerhäuser: Baumaterial frei) …', !zwei);
  check('… ab 3 Bürgerhäusern nicht mehr alle wartenden Häuser auf einmal (4 Bürgerhäuser: gesperrt)', vier);
}

// ---------- 21. KI2e: Hunger vor Kriegskasse, Nahrung und halbe Ketten auf der Kolonie, Platz für die Kirche, Pionier-Bremse ----------
{
  // Kriegskasse bei Hunger: Im Krieg mit zu wenig Soldaten ruht das Wachsen – hungern aber Häuser, nicht (die Ketten gegen den
  // Hunger laufen im Wachsen); eine fehlende Werft zählt nur, wenn die KI sie gerade bauen darf (nicht bei Hunger)
  const { g, p, k } = aufbau(5, 2);
  const hs = wohnhaeuser(g, p, k, 20, 1, 7);
  check('Testaufbau: 140 Siedler (Werft erlaubt)', g.reached({ tier: 1, n: 120 }, p.id), `${g.maxPop(1, p.id)}`);
  for (const o of g.buildings.filter((x) => x.owner === p.id && (x.type === 'werft' || x.type === 'grosswerft'))) g.forceRemove(o);
  declareWar(g, HUMAN, p.id);
  const b = brain(p);
  b.sparen = false; b.vorrang = undefined;
  for (const h of hs) h.short = {};
  check('KI2e: im Krieg, satt, ohne Werft: die fehlende Werft zählt, die Kriegskasse ist an', flotteFehlt(g, p, true) && kriegskasse(g, p));
  for (const h of hs.slice(0, 6)) h.short = { nahrung: true };
  check('KI2e: hungern 6 Häuser, zählt die fehlende Werft nicht (sie darf jetzt nicht gebaut werden) …', !flotteFehlt(g, p, true));
  check('… und es gibt keine Kriegskasse, die die Nahrungsketten sperrt (Hunger zuerst)', !kriegskasse(g, p));
}
{
  // Nahrung von der Kolonie als „nötig“: der Heimat fehlt Nahrung, die Kasse hat nur 500 Taler (vorher brauchte es die halbe
  // Reserve, gut 1 250 Taler) – auf der Kolonie entsteht trotzdem ein Nahrungsbetrieb
  const { g, p, k } = aufbau(5, 2);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  const other = g.islands.find((i) => i.id !== k.island && !i.heimat && i.land > 400 && !g.buildings.some((o) => o.island === i.id))!;
  const kol = near(g, 'kontor', other.cx, other.cy, p.id, other.id);
  check('Testaufbau: Kolonie (Nahrung)', !!kol);
  const essen = () => g.buildings.filter((o) => o.owner === p.id && o.island === kol!.island && ['fischer', 'jagdhuette', 'schweinezucht', 'fleischerei', 'getreidefarm', 'muehle', 'baeckerei'].includes(o.type)).length;
  b.kol = { [kol!.island]: ['nahrung'] };
  b.kolGrid = [kol!.island];
  for (let i = 0; i < 12 && !essen(); i++) {
    p.money = 500;
    fuellen(g, p, kol!, { holz: 40, werkzeug: 20, stein: 20 });
    b.mangel = { nahrung: 12 };
    b.turn = 2; b.t = 99; thinkAI(g, p, 0); g.time += 3;
  }
  check('KI2e: der Heimat fehlt Nahrung, 500 Taler – die Kolonie baut einen Nahrungsbetrieb (vorher erst mit gut 1 250 Talern)', essen() >= 1, `${essen()} Nahrungsbetriebe auf der Kolonie`);
  // halbe Kette: eine Schweinezucht ohne Fleischerei bekommt ihre Fleischerei (auch ohne Mangel-Eintrag)
  for (const o of g.buildings.filter((x) => x.owner === p.id && x.island === kol!.island && BUILDINGS[x.type].prod)) g.forceRemove(o);
  const sz = near(g, 'schweinezucht', g.center(kol!)[0] + 4, g.center(kol!)[1] + 4, p.id, kol!.island);
  check('Testaufbau: Schweinezucht auf der Kolonie', !!sz);
  g.recompute();
  const fl = () => g.buildings.filter((o) => o.owner === p.id && o.island === kol!.island && o.type === 'fleischerei').length;
  for (let i = 0; i < 12 && !fl(); i++) {
    p.money = 800;
    fuellen(g, p, kol!, { holz: 40, werkzeug: 20, stein: 20, schweine: 15 });
    b.mangel = {};
    b.turn = 2; b.t = 99; thinkAI(g, p, 0); g.time += 3;
  }
  check('KI2e: halbe Kette auf der Kolonie – zur Schweinezucht kommt die Fleischerei', fl() >= 1, `${fl()} Fleischereien`);
}
/** Testaufbau für den Platz der Kirche: das ganze eigene Land außer `frei` (Feldnummern) mit Wegen belegen */
const zubauen = (g: Game, p: Player, island: number, frei: Set<number>) => {
  for (let k2 = 0; k2 < g.own.length; k2++) if (g.own[k2] === p.id && g.islandOf[k2] === island && !g.occ[k2] && !frei.has(k2) && g.tiles[k2] !== T.Wasser && g.tiles[k2] !== T.Berg) g.roads[k2] = 1;
};
{
  // Vorrang für die Kirche nur mit Bauplatz: Ist das ganze Gebiet zugebaut, spart die KI nicht streng für eine Kirche, die
  // nirgends hinpasst (vorher 35 Minuten Stillstand mit 5 500 Talern)
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const hs = wohnhaeuser(g, p, k, 14, 2, 15);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  zubauen(g, p, k.island, new Set());
  p.money = 900;
  fuellen(g, p, k, { holz: 30, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 100, tabakwaren: 100 });
  for (const h of hs) { h.happy = 1; h.residents = 15; }
  decide1(g, p);
  check('KI2e: 14 Bürgerhäuser warten auf die Kirche, aber es gibt keinen Bauplatz – kein Vorrang und kein Sparen dafür', !b.vorrang && b.sparZweck !== 'kirche', `Vorrang ${b.vorrang?.s}, Sparziel ${b.sparziel} (${b.sparZweck})`);
}
{
  // Platz schaffen: Einzig ein Block mit einem Pionierhaus käme für die Kirche in Frage – die KI reißt das Haus ab und baut
  // die Kirche dorthin (wie ein Spieler)
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  // nur die Bürgerhäuser des Tests (sonst nähme ein Wirtshaus für wartende Siedler den Platz)
  for (const o of g.buildings.filter((x) => x.owner === p.id && x.type === 'haus')) g.forceRemove(o);
  const hs = wohnhaeuser(g, p, k, 14, 2, 15);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  const [kx, ky] = g.center(k);
  // freier 3 × 3-Block nahe den Bürgerhäusern, darin ein Pionierhaus
  p.money = 5000;
  fuellen(g, p, k, { holz: 30, werkzeug: 20, stein: 60 });
  let blk: [number, number] | null = null;
  for (let r = 2; r < 18 && !blk; r++) for (let y = Math.floor(ky) - r; y <= ky + r && !blk; y++) for (let x = Math.floor(kx) - r; x <= kx + r && !blk; x++) {
    let ok = true;
    for (let j = 0; j < 3 && ok; j++) for (let i = 0; i < 3; i++) { const q = g.idx(x + i, y + j); if (g.own[q] !== p.id || g.occ[q] || g.roads[q] || g.tiles[q] === T.Wasser || g.tiles[q] === T.Berg) { ok = false; break; } }
    if (ok && g.canPlace('kirche', x, y, p.id, true).ok) blk = [x, y];
  }
  check('Testaufbau: freier Block für die Kirche', !!blk);
  const pio = g.placeNeutral('haus', blk![0], blk![1], p.id)!;
  pio.tier = 0; pio.residents = 2;
  const frei = new Set<number>();
  for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) frei.add(g.idx(blk![0] + i, blk![1] + j));
  zubauen(g, p, k.island, frei);
  g.recompute();
  for (let i = 0; i < 20 && !zaehle(g, p, 'kirche'); i++) {
    p.money = 2600;
    fuellen(g, p, k, { holz: 30, werkzeug: 20, stein: 60, alkohol: 200, stoff: 200, nahrung: 200, gewuerze: 100, tabakwaren: 100 });
    for (const h of hs) { h.happy = 1; h.residents = 15; }
    g.time += 3; decide1(g, p);
  }
  const kirche = g.buildings.find((o) => o.owner === p.id && o.type === 'kirche');
  check('KI2e: kein freier Platz für die Kirche – die KI reißt ein Pionierhaus ab und baut die Kirche an seine Stelle', !!kirche && !g.buildings.includes(pio) && kirche.x >= blk![0] - 2 && kirche.x <= blk![0] + 1, kirche ? `Kirche bei ${kirche.x}/${kirche.y}, Block ${blk}` : 'keine Kirche');
}
{
  // Pionier-Bremse: erst aufsteigen, dann ausbreiten
  const { g, p, k } = aufbau(5, 2);
  const pio = wohnhaeuser(g, p, k, 30, 0, 3);
  const sd = wohnhaeuser(g, p, k, 12, 1, 7);
  const c = { houses: [...pio, ...sd], kontor: k };
  g.setMatLock(k, true);
  check('KI2e: Baumaterial für Aufstiege gesperrt, 30 von 42 Häusern Pioniere – keine neuen Wohnhäuser (Pionier-Bremse)', pionierBremse(g, c));
  g.setMatLock(k, false);
  check('… ohne Sperre baut sie weiter', !pionierBremse(g, c));
  g.setMatLock(k, true);
  for (const h of pio.slice(0, 16)) h.tier = 1;
  check('… und mit höchstens 40 % Pionieren auch', !pionierBremse(g, c));
  for (const h of pio.slice(0, 16)) h.tier = 0;
  // im Ablauf: gesperrt (Stoffe fehlen, keine Weberei), viele Pioniere, Nahrung und Holz reichlich – es kommt kein Haus dazu
  g.popByTier = () => [3000, 0, 0, 0, 0];
  for (const o of g.buildings.filter((x) => x.owner === p.id && ['weberei', 'schaffarm', 'baumwollplantage'].includes(x.type))) g.forceRemove(o);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  let gesperrt = 0, neu = 0;
  for (let i = 0; i < 20; i++) {
    p.money = 2000;
    fuellen(g, p, k, { holz: 60, werkzeug: 30, stoff: 0, nahrung: 1000 });
    for (const h of [...pio, ...sd]) h.happy = 0.5;
    const h0 = zaehle(g, p, 'haus');
    g.time += 3; decide1(g, p);
    // assess setzt die Sperre in derselben Entscheidung vor dem Bauen
    if (k.matLock) { gesperrt++; if (zaehle(g, p, 'haus') > h0) neu++; }
  }
  check('… im Ablauf: in Entscheidungen mit Sperre und über 40 % Pionieren kommt kein neues Wohnhaus', gesperrt >= 2 && neu === 0, `${gesperrt} Entscheidungen gesperrt, darin ${neu} neue Häuser`);
}

// ---------- 22. KI2f: Krieg von sich aus erst, wenn sich der Spieler wehren kann ----------
{
  /** Eroberin mit Stadt, 8 Soldaten und voller Kasse in Minute 150 – sie wäre klar stärker als der Spieler */
  const stark = () => {
    const { g, p, k } = aufbau(5, 2);
    wohnhaeuser(g, p, k, 20, 1, 7);
    const [ux, uy] = g.center(k);
    for (let i = 0; i < 8; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(ux) + 3 + (i % 3), Math.floor(uy) + 3 + Math.floor(i / 3));
    g.time = 150 * 60;
    for (const o of g.players) if (o.brain) brain(o).kriegT = 0;
    g.players[HUMAN].graceUntil = 0;
    g.players[HUMAN].defendAt = undefined;
    return { g, p, k };
  };
  const { g, p } = stark();
  check('Testaufbau: Eroberin, stärker als der Spieler, Bilanz positiv', persoenlichkeit(p).id === 'eroberin' && g.incomePerMinute(p.id).tax > g.incomePerMinute(p.id).upkeep, JSON.stringify(g.incomePerMinute(p.id)));
  const ais = g.players.filter((o) => o.ai && o.brain);
  let warn = 0, war = 0;
  // 40 Minuten, davon die zweite Hälfte gereizt (Ärger über der Geduld): der Spieler kann sich nicht wehren (180 Pioniere)
  for (let i = 0; i < 480; i++) {
    g.time += 5;
    for (const o of ais) { o.money = 20000; if (i >= 240) brain(o).aerger = 100; }
    tickAIMilitary(g);
    if (ais.some((o) => o.warnAt !== undefined)) warn++;
    if (ais.some((o) => atWar(g, o.id, HUMAN))) war++;
  }
  check('Spieler ohne 200 Siedler (kann keine Soldaten ausbilden): 40 Minuten ab Minute 150 weder Vorwarnung noch Krieg, auch gereizt nicht', warn === 0 && war === 0, `${warn} Schritte mit Vorwarnung, ${war} im Krieg`);
  check('… die Eroberin behält ihre Soldaten zur Verteidigung', g.units.some((u) => u.owner === p.id));
  // jetzt kann sich der Spieler wehren (seit über 15 Minuten): nach einer Vorwarnung greift die Eroberin an
  for (const o of ais) brain(o).aerger = 0;
  g.players[HUMAN].defendAt = g.time - 901;
  let warnT: number | undefined, warT: number | undefined;
  for (let i = 0; i < 720 && warT === undefined; i++) {
    g.time += 5;
    for (const o of ais) o.money = 20000;
    tickAIMilitary(g);
    if (warnT === undefined && ais.some((o) => o.warnAt !== undefined)) warnT = g.time;
    if (ais.some((o) => atWar(g, o.id, HUMAN))) warT = g.time;
  }
  check('Spieler kann sich wehren: ein Gegner erklärt Krieg – erst nach einer Vorwarnung, mindestens 3 Minuten vorher', warnT !== undefined && warT !== undefined && warT - warnT >= 180, `Vorwarnung ${warnT}, Krieg ${warT}`);
  // kann sich der Spieler erst seit 5 Minuten wehren, wartet der Gegner noch
  const s2 = stark();
  s2.g.players[HUMAN].defendAt = s2.g.time - 300;
  let w2 = 0;
  for (let i = 0; i < 100; i++) { s2.g.time += 5; for (const o of s2.g.players) if (o.ai) o.money = 20000; s2.g.players[HUMAN].defendAt = s2.g.time - 300; tickAIMilitary(s2.g); if (s2.g.players.some((o) => o.ai && o.warnAt !== undefined)) w2++; }
  check('… erst 15 Minuten, nachdem der Spieler sich wehren kann (vorher keine Vorwarnung aus eigenem Antrieb)', w2 === 0, `${w2}`);
  // erklärt der Spieler selbst den Krieg, gilt die Sperre nicht: der Gegner kämpft (Söldner, Angriffe)
  const s3 = stark();
  declareWar(s3.g, HUMAN, s3.p.id);
  for (let i = 0; i < 24; i++) { s3.g.time += 5; s3.p.money = 20000; tickAIMilitary(s3.g); }
  check('erklärt der Spieler selbst Krieg, bleibt der Krieg bestehen und der Gegner rüstet (Sperre gilt nicht)', atWar(s3.g, s3.p.id, HUMAN) && sollTruppen(s3.g, s3.p) > 0, `${sollTruppen(s3.g, s3.p)}`);
}

// ---------- 23. KI2f: Kaufleute – zweites Routenschiff, Aufstiegs-Vorschau, strenges Sparen für die Kirche, Vorrang im Krieg ----------
{
  const { g, p, k } = aufbau(5, 1);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9; b.sparen = false;
  const other = g.islands.find((i) => i.id !== k.island && !i.heimat && i.land > 400 && !g.buildings.some((o) => o.island === i.id))!;
  const kol = near(g, 'kontor', other.cx, other.cy, p.id, other.id)!;
  check('Testaufbau: Kolonie', !!kol);
  b.kol = { [kol.island]: ['stoff', 'alkohol'] };
  for (const s of g.ships.filter((x) => x.owner === p.id)) setRoute(g, s, null);
  // zwei freie Handelsschiffe
  const s0 = g.ships.find((x) => x.owner === p.id)!;
  const s1: Ship = { id: g.nextId++, type: 'handel_klein', owner: p.id, name: 'Zweites', x: s0.x, y: s0.y, dir: 0, path: [], slots: [0, 1, 2, 3].map(() => ({ g: null, n: 0 })) };
  if (g.ships.filter((x) => x.owner === p.id && (x.type ?? 'handel_klein').startsWith('handel')).length < 2) g.ships.push(s1);
  ensureRoute(g, p, b, true);
  ensureRoute(g, p, b, true);
  const mitRoute = g.ships.filter((x) => x.owner === p.id && route(g, x)).length;
  check('KI2f: mit einer Kolonie fahren beide Handelsschiffe die Route (zweites Routenschiff)', mitRoute === 2 && b.route2 !== undefined, `${mitRoute} Schiffe mit Route, zweites ${b.route2}`);
  check('… für eine Gründung ist das zweite Routenschiff wieder frei', freeShip(g, p, b, true)?.id === b.route2 && !freeShip(g, p, b));
}
{
  // Vorschau der Aufstiege: 10 volle, zufriedene Bürgerhäuser ohne Kirche und Badehaus können nicht aufsteigen – die Nahrung
  // für ihren Aufstieg sperrt die Aufstiege nicht mehr (vorher immer 3 × 25 Kaufleute, 7,5 t je Minute mehr)
  const { g, p, k } = aufbau(5, 1);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  for (const o of g.buildings.filter((x) => x.owner === p.id && x.type === 'haus')) g.forceRemove(o);
  const hs = wohnhaeuser(g, p, k, 10, 2, 15);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  const cap = g.capOf(p.id, k.island);
  for (let i = 0; i < 3; i++) {
    fuellen(g, p, k, { holz: 30, nahrung: Math.min(50, cap * 0.5), stoff: cap, alkohol: cap, gewuerze: cap, tabakwaren: cap });
    for (const h of hs) { h.happy = 1; h.residents = 15; }
    p.money = 800;
    // der Vorrat bleibt gleich (die Nahrung reicht für die heutigen Bewohner)
    b.essenTrend = { t: g.time, l: g.lagerOf(p.id, k.island)!.nahrung, d: 0 };
    decide1(g, p); g.time += 3;
  }
  check('KI2f: Bürger ohne Kirche und Badehaus sperren die Aufstiege nicht über die Nahrung', b.sperrGrund !== 'bald nahrung', `Sperre ${k.matLock ? 'an' : 'aus'} (${b.sperrGrund ?? '-'})`);
}
{
  // strenges Sparen für die Kirche: nur noch das Ziel – Schaffarm, Weingut, Wirtshaus und Wohnhaus warten; Nahrung nur bei Not
  const { g, p, k } = aufbau(5, 1);
  const b = brain(p);
  b.vorrang = { s: 'kirche', t: g.time }; b.sparziel = 3000; b.sparZweck = 'kirche'; b.sparVor = false; b.sparSeit = g.time - 600;
  p.money = 500;
  fuellen(g, p, k, { nahrung: g.capOf(p.id, k.island), holz: 50 });
  for (const h of g.buildings.filter((o) => o.owner === p.id && o.type === 'haus')) h.short = {};
  check('Testaufbau: strenges Sparen für die Kirche', streng(g, p));
  const nein = (['schaffarm', 'weingut', 'wirtshaus', 'haus', 'fischer', 'holzfaeller'] as const).filter((t) => trotzSparen(g, p, t));
  check('KI2f: beim strengen Sparen für die Kirche kein Betrieb, kein Wohnhaus, keine Nahrung bei vollem Lager', nein.length === 0, nein.join(', '));
  check('… die Kirche selbst ja', trotzSparen(g, p, 'kirche'));
  fuellen(g, p, k, { nahrung: 5, holz: 2 });
  check('… Nahrung und Holz, wenn das Lager fast leer ist', trotzSparen(g, p, 'fischer') && trotzSparen(g, p, 'holzfaeller'));
}
{
  // Vorrang für die Kirche auch im Krieg – mit genug Soldaten (vorher nie im Krieg: die Eroberin baute keine Kirche)
  const { g, p, k } = aufbau(5, 2);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  for (const o of g.buildings.filter((x) => x.owner === p.id && x.type === 'haus')) g.forceRemove(o);
  const hs = wohnhaeuser(g, p, k, 14, 2, 15);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  declareWar(g, HUMAN, p.id);
  const versuch = () => {
    for (let i = 0; i < 3; i++) {
      fuellen(g, p, k, { holz: 30, nahrung: 200, stoff: 200, alkohol: 200, gewuerze: 100, tabakwaren: 100 });
      for (const h of hs) { h.happy = 1; h.residents = 15; h.short = {}; }
      p.money = 900;
      decide1(g, p); g.time += 3;
    }
    return b.vorrang?.s;
  };
  check('KI2f: im Krieg ohne Soldaten kein Vorrang für die Kirche (erst die Verteidigung)', versuch() === undefined, `${b.vorrang?.s}`);
  const [ux, uy] = g.center(k);
  for (let i = 0; i < 10; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(ux) + 3 + (i % 4), Math.floor(uy) + 3 + Math.floor(i / 4));
  check('… mit genug Soldaten Vorrang für die Kirche, auch im Krieg', versuch() === 'kirche', `${b.vorrang?.s}, Soll ${sollTruppen(g, p)}`);
}

// ---------- 24. KI3: Frist auch bei „leicht“, Schiff im Überfall, Krieg nach alter Regel, Neuberechnung ----------
{
  // „leicht“: auch gereizt erst nach 30 Minuten
  const { g, p, k } = aufbau(5, 2, { schwierigkeit: 'leicht' });
  const [ux, uy] = g.center(k);
  for (let i = 0; i < 4; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(ux) + 3 + (i % 3), Math.floor(uy) + 3 + Math.floor(i / 3));
  const warnt = (seit: number) => {
    for (let i = 0; i < 60; i++) {
      g.time += 5; p.money = 20000; brain(p).aerger = 100; g.players[HUMAN].graceUntil = 0; g.players[HUMAN].defendAt = g.time - seit;
      tickAIMilitary(g);
      if (p.warnAt !== undefined) return true;
    }
    return false;
  };
  check('KI3: „leicht“, gereizt, 200 Siedler seit 20 Minuten: keine Vorwarnung (Frist 30 Minuten)', !warnt(1200));
  check('… nach 30 Minuten schon', warnt(1801));
}
{
  // Überfall mit dem einzigen Handelsschiff, während eine Kolonie-Route besteht: Die Handelsplanung holt sich das Schiff nicht zurück
  const { g, p, k } = aufbau(5, 2);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  const home = g.islands.find((i) => i.heimat)!;
  const hk = near(g, 'kontor', home.cx, home.cy, HUMAN, home.id);
  const other = g.islands.find((i) => i.id !== k.island && !i.heimat && i.land > 400 && !g.buildings.some((o) => o.island === i.id))!;
  const kol = near(g, 'kontor', other.cx, other.cy, p.id, other.id)!;
  check('Testaufbau: Ziel und Kolonie', !!hk && !!kol);
  b.kol = { [kol.island]: ['stoff', 'alkohol'] };
  const ship = g.ships.find((s) => s.owner === p.id)!;
  g.ships = g.ships.filter((s) => s.owner !== p.id || s === ship);
  ship.slots = ship.slots.map(() => ({ g: null, n: 0 }));
  ensureRoute(g, p, b, true);
  check('Testaufbau: das einzige Handelsschiff fährt die Route', !!route(g, ship));
  const [kx, ky] = g.center(k);
  for (let i = 0; i < 10; i++) spawnUnit(g, 'infanterie', p.id, Math.floor(kx) + 2 + (i % 4), Math.floor(ky) + 2 + Math.floor(i / 4));
  declareWar(g, HUMAN, p.id);
  p.money = 0;
  for (let i = 0; i < 60 && !imUeberfall(g, ship); i++) { g.time += 5; tickAIMilitary(g); }
  check('Testaufbau: Überfall in der Anfahrt, noch niemand an Bord', imUeberfall(g, ship) && !ship.troops?.length && !route(g, ship));
  ensureRoute(g, p, b, true); ensureRoute(g, p, b, true);
  check('KI3: Überfall in der Anfahrt – die Handelsplanung lässt das Schiff in Ruhe (keine neue Route, nicht frei)', !route(g, ship) && !freeShip(g, p, b, true) && imUeberfall(g, ship));
  for (let i = 0; i < 90 && !(b.wellen ?? 0); i++) run(g, 10);
  check('… und der Überfall landet (vorher fuhr das Schiff wieder zur Kolonie)', (b.wellen ?? 0) >= 1, `${b.wellen ?? 0} Wellen`);
  // Frieden mitten im Überfall: Das Schiff ist wieder frei
  const s2 = aufbau(5, 2);
  near(s2.g, 'kontor', home.cx, home.cy, HUMAN, home.id);
  const sh = s2.g.ships.find((s) => s.owner === s2.p.id)!;
  sh.slots = sh.slots.map(() => ({ g: null, n: 0 })); setRoute(s2.g, sh, null);
  const [mx, my] = s2.g.center(s2.k);
  for (let i = 0; i < 6; i++) spawnUnit(s2.g, 'infanterie', s2.p.id, Math.floor(mx) + 2 + (i % 3), Math.floor(my) + 2 + Math.floor(i / 3));
  declareWar(s2.g, HUMAN, s2.p.id);
  for (let i = 0; i < 60 && !imUeberfall(s2.g, sh); i++) { s2.p.money = 0; s2.g.time += 5; tickAIMilitary(s2.g); }
  const vorher = imUeberfall(s2.g, sh);
  makePeace(s2.g, HUMAN, s2.p.id);
  s2.g.time += 5; tickAIMilitary(s2.g);
  check('… schließt der Spieler Frieden, ist das Schiff wieder frei für den Handel', vorher && !imUeberfall(s2.g, sh) && !!freeShip(s2.g, s2.p, brain(s2.p)));
}
{
  // Spielstand mit Krieg nach der alten Regel (Gegner hat ihn erklärt, der Spieler hatte nie 200 Siedler): Frieden nach dem Laden
  const { g, p } = aufbau(5, 2);
  g.players[HUMAN].defendAt = undefined;
  declareWar(g, p.id, HUMAN);
  const laden = (q: Game) => { const h = Game.fromSave(JSON.parse(JSON.stringify(q.serialize()))); const m = quiet(h); run(h, 1); return { h, m }; };
  const a = laden(g);
  check('KI3: Krieg nach alter Regel, Spieler ohne 200 Siedler: nach dem Laden Frieden mit einer Meldung', !atWar(a.h, p.id, HUMAN) && a.m.some((t) => t.includes('schließt Frieden')), a.m.join(' | '));
  declareWar(a.h, HUMAN, p.id);
  check('… erklärt der Spieler danach selbst Krieg, bleibt er nach dem nächsten Laden bestehen', atWar(laden(a.h).h, p.id, HUMAN));
  g.players[HUMAN].defendAt = g.time - 60;
  check('… kann sich der Spieler wehren, geht der Krieg nach dem Laden weiter', atWar(laden(g).h, p.id, HUMAN));
}
{
  // Neuberechnung: ein Betrieb mit Anschlussweg rechnet nur einmal neu, und das Ergebnis ist dasselbe wie bei einer vollen Rechnung
  const g = Game.create(42, 3);
  quiet(g);
  g.popByTier = () => [400, 0, 0, 0, 0];
  let doppelt = 0, max = 0;
  const falsch: string[] = [];
  const bild = () => JSON.stringify([[...g.linked].sort((x, y) => x - y), [...g.inReach].sort((x, y) => x - y), [...g.coverage].map(([i, c]) => [i, [...c]]), g.buildings.map((o) => o.eff), [...g.cap], g.carts.map((c) => [c.home, c.id])]);
  const landOk = () => g.own.every((o, i) => (g.area[i] === 1) === (o === HUMAN));
  for (let i = 0; i < 4 * 60 * 25; i++) {
    const v = g.buildVersion, n = g.buildings.length;
    g.tick(0.25);
    const d = g.buildVersion - v;
    if (d > max) max = d;
    if (d > 1) doppelt++;
    if (g.buildings.length !== n && i % 7 === 0) { const x = bild(); g.recompute(); if (bild() !== x || !landOk()) falsch.push(`Minute ${(g.time / 60).toFixed(1)}`); }
  }
  check('KI3: je Bau-Entscheidung rechnet das Spiel höchstens einmal neu', max <= 1, `höchstens ${max}, ${doppelt} Spielschritte mit mehreren`);
  check('… Wegenetz, Versorgung, Ergiebigkeit, Lager und Baugebiet stimmen danach', falsch.length === 0, falsch.join(', '));
  // Landflächen für die Wege der Soldaten: einmal je Spiel, nicht nach jedem Bau
  const r1 = gebiete(g), v1 = g.buildVersion;
  g.recompute();
  check('KI3: die Landflächen der Welt werden nur einmal je Spiel gerechnet', g.buildVersion > v1 && gebiete(g) === r1);
}

// ---------- 25. KI4: Wachstum – nur bauen, was der Platz hergibt; Kolonien erschließen; Nutzloses abreißen ----------
/** Gegner 2 mit einer Kolonie, die diese Waren liefern soll (Testaufbau) */
const mitKolonie = (waren: Parameters<Game['loadGood']>[1][], land = 400) => {
  const { g, p, k } = aufbau(5, 2);
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  const other = g.islands.find((i) => i.id !== k.island && !i.heimat && i.land > land && !g.buildings.some((o) => o.island === i.id) && waren.every((gd) => canMake(g, p, gd, i.id, false)))!;
  const kol = near(g, 'kontor', other.cx, other.cy, p.id, other.id)!;
  b.kol = { [kol.island]: waren };
  b.kolGrid = [kol.island];
  const zahl = (...t: string[]) => g.buildings.filter((o) => o.owner === p.id && o.island === kol.island && t.includes(o.type)).length;
  return { g, p, k, b, kol, zahl };
};
{
  // Kolonie: Liegt dort schon reichlich Nahrung, fehlt nur das Schiff – es kommen keine weiteren Jagdhütten dazu
  const essen = (vorrat: number) => {
    const { g, p, b, kol, zahl } = mitKolonie(['nahrung']);
    for (let i = 0; i < 16; i++) {
      p.money = 700;
      fuellen(g, p, kol, { holz: 40, werkzeug: 20, stein: 20, nahrung: vorrat });
      b.mangel = { nahrung: 12 };
      b.turn = 2; b.t = 99; thinkAI(g, p, 0); g.time += 3;
    }
    return zahl('fischer', 'jagdhuette', 'schweinezucht', 'fleischerei');
  };
  const voll = essen(1000), leer = essen(0);
  check('KI4: Kolonie mit vollem Nahrungslager – kein weiterer Nahrungsbetrieb (vorher bis zu 10 Jagdhütten, die alle stillstanden)', voll === 0, `${voll} Betriebe`);
  check('… ist es leer, entstehen welche', leer >= 1, `${leer} Betriebe`);
}
{
  // Farmen und Plantagen nur, wo Weide oder Felder für gut drei Viertel der vollen Leistung reichen (gemessen gleich nach dem Bau)
  const g = Game.create(7, 3);
  quiet(g);
  g.popByTier = () => [600, 0, 0, 0, 0];
  const schlecht: string[] = [];
  let farmen = 0;
  const alt = new Set<number>();
  for (let i = 0; i < 4 * 60 * 45; i++) {
    const n = g.buildings.length;
    g.tick(0.25);
    if (g.buildings.length <= n) continue;
    for (const o of g.buildings) {
      if (alt.has(o.id)) continue;
      alt.add(o.id);
      const res = BUILDINGS[o.type].harvest?.res;
      if (o.owner === HUMAN || o.owner < 0 || (res !== 'weide' && res !== 'feld')) continue;
      farmen++;
      const anteil = o.eff / Math.max(0.01, g.fertility(o.type, o.x, o.y));
      if (anteil < mindestErgiebig(o.type) - 0.1) schlecht.push(`${o.type} ${(anteil * 100).toFixed(0)} %`);
    }
  }
  check('KI4: Farmen und Plantagen stehen beim Bau auf ergiebigem Boden (vorher oft nur 35–55 %)', farmen >= 6 && !schlecht.length, `${farmen} Farmen; ${schlecht.join(', ')}`);
}
{
  // Kolonie erschließen: Der Heimat fehlen Stoffe, die Kasse liegt bei 1 200 Talern – ist kein guter Platz mehr frei, kommt ein
  // weiterer Marktplatz (vorher erst ab 2 000 Talern, die sie fast nie hatte)
  const { g, p, b, kol, zahl } = mitKolonie(['stoff'], 900);
  for (let i = 0; i < 160; i++) {
    p.money = 1200;
    fuellen(g, p, kol, { holz: 60, werkzeug: 30, stein: 30 });
    b.mangel = { stoff: 20 };
    b.turn = 2; b.t = 99; thinkAI(g, p, 0); g.time += 6;
  }
  check('KI4: Kolonie ohne guten Platz für Schafe – neues Land mit Marktplätzen (1 200 Taler genügen)', zahl('markt') >= 3 && zahl('schaffarm') >= 3, `${zahl('markt')} Marktplätze, ${zahl('schaffarm')} Schaffarmen`);
}
{
  // Nutzlose Betriebe: 12 Minuten ohne Arbeit, Ware randvoll im Lager, ein anderer liefert sie auch – abreißen; einer bleibt
  const { g, p, b, kol } = mitKolonie(['nahrung']);
  const [kx, ky] = g.center(kol);
  const j1 = near(g, 'jagdhuette', kx + 6, ky, p.id, kol.island)!, j2 = near(g, 'jagdhuette', kx - 6, ky, p.id, kol.island)!;
  const lager = g.lagerOf(p.id, kol.island)!, cap = g.capOf(p.id, kol.island);
  const c = () => ({ island: kol.island, prod: g.buildings.filter((o) => o.owner === p.id && o.island === kol.island && BUILDINGS[o.type].prod), lager, cap });
  const still = (...l: Building[]) => { for (const o of l) { o.active = 0; o.status = 'lagerVoll'; } };
  lager.nahrung = cap; still(j1, j2);
  const sofortWeg = nutzlos(g, p, c());
  g.time += 600; const nach10 = nutzlos(g, p, c());
  g.time += 200; lager.nahrung = 0; const leer = nutzlos(g, p, c());
  lager.nahrung = cap; const weg = nutzlos(g, p, c());
  check('KI4: Jagdhütte 13 Minuten ohne Arbeit bei vollem Lager – abgerissen (nicht nach 10 Minuten, nicht bei leerem Lager)', !sofortWeg && !nach10 && !leer && weg && c().prod.length === 1);
  still(...c().prod); g.time += 200;
  check('… die letzte bleibt stehen', !nutzlos(g, p, c()) && c().prod.length === 1);
  // Steht daneben nur eine auf erschöpftem Boden, bleibt die mit dem vollen Lager stehen (sonst lieferte die Kolonie nichts mehr)
  const voll = c().prod[0], leerB = near(g, 'jagdhuette', kx + 9, ky, p.id, kol.island)!;
  lager.nahrung = cap; still(voll, leerB); leerB.status = 'erschoepft';
  b.tat = {}; nutzlos(g, p, c()); g.time += 800;
  const eins = nutzlos(g, p, c()); g.time += 100;
  const zwei = nutzlos(g, p, c());
  check('… neben einer erschöpften bleibt die Jagdhütte mit vollem Lager stehen', eins && !zwei && c().prod.length === 1 && g.byId.has(voll.id));
  void b;
}

{
  // Ladeplan: vier Waren, die daheim am meisten fehlen; was dort fast voll liegt oder in der Kolonie fehlt, belegt keinen Laderaum
  const { g, p, k, b, kol } = mitKolonie(['nahrung']);
  b.kol = { [kol.island]: ['tabakwaren', 'nahrung', 'gewuerze', 'alkohol', 'stoff'] };
  const heim = g.lagerOf(p.id, k.island)!, dort = g.lagerOf(p.id, kol.island)!, cap = g.capOf(p.id, k.island);
  Object.assign(heim, { tabakwaren: cap, nahrung: cap * 0.3, gewuerze: 0, alkohol: cap * 0.2, stoff: 0 });
  Object.assign(dort, { tabakwaren: 40, nahrung: 40, gewuerze: 0, alkohol: 40, stoff: 40 });
  const plan = Object.keys(halte(g, p, b, k, [kol])[0].laden);
  check('KI4: das Schiff lädt zuerst, was daheim fehlt – nicht, was dort voll im Lager liegt', plan.join() === 'stoff,alkohol,nahrung', plan.join());
  // drittes Handelsschiff ab zwei Kolonien (vorher zwei Schiffe für drei Kolonien: Lager dort randvoll, daheim nichts)
  const dritte = g.islands.find((i) => i.id !== k.island && i.id !== kol.island && !i.heimat && i.land > 400 && !g.buildings.some((o) => o.island === i.id))!;
  const kol2 = near(g, 'kontor', dritte.cx, dritte.cy, p.id, dritte.id)!;
  b.kol[kol2.island] = ['stoff'];
  b.sparen = false;
  for (const s of g.ships.filter((x) => x.owner === p.id)) setRoute(g, s, null);
  const s0 = g.ships.find((x) => x.owner === p.id)!;
  for (let i = 0; i < 2; i++) g.ships.push({ id: g.nextId++, type: 'handel_klein', owner: p.id, name: `Neu ${i}`, x: s0.x, y: s0.y, dir: 0, path: [], slots: [0, 1, 2, 3].map(() => ({ g: null, n: 0 })) });
  for (let i = 0; i < 3; i++) ensureRoute(g, p, b, true);
  const fahrten = g.ships.filter((x) => x.owner === p.id && route(g, x)).map((x) => route(g, x)!.stops.map((s) => s.kontor).join('-'));
  check('KI4: zwei Kolonien, drei Handelsschiffe – alle drei fahren, jede Kolonie wird bedient', fahrten.length === 3 && [kol.id, kol2.id].every((id) => fahrten.some((f) => f.startsWith(String(id)))), fahrten.join(' | '));
  const r = route(g, g.ships.find((x) => x.id === b.route2)!)!;
  r.next = 1; heim.stoff = cap; ensureRoute(g, p, b, true);
  check('… ändert sich nur der Ladeplan, fährt das Schiff ohne Umkehr weiter', route(g, g.ships.find((x) => x.id === b.route2)!)!.next === 1);
}
{
  // Alles zugebaut: Für die Werft bleibt nur ein Küstenplatz mit einem Pionierhaus – mit voller Kasse reißt die KI es ab
  // (nicht die Eroberin: Sie stellte vorher Wachtürme auf die Restfläche)
  const { g, p, k } = aufbau(5, 1);
  g.popByTier = () => [3000, 0, 0, 0, 0];
  const b = brain(p);
  b.erw = undefined; b.erwT = 1e9;
  for (const o of g.buildings.filter((x) => x.owner === p.id && (x.type === 'werft' || x.type === 'haus'))) g.forceRemove(o);
  p.best = [600, 300, 0, 0, 0];
  const hs = wohnhaeuser(g, p, k, 30, 1, 7);
  const [kx, ky] = g.center(k);
  p.money = 5000;
  fuellen(g, p, k, { holz: 60, werkzeug: 40, stein: 60 });
  let blk: [number, number] | null = null;
  for (let r = 3; r < 20 && !blk; r++) for (let y = Math.floor(ky) - r; y <= ky + r && !blk; y++) for (let x = Math.floor(kx) - r; x <= kx + r && !blk; x++) if (g.canPlace('werft', x, y, p.id, true).ok) blk = [x, y];
  check('Testaufbau: Küstenplatz für die Werft', !!blk);
  const pio = g.placeNeutral('haus', blk![0], blk![1], p.id) ?? g.placeNeutral('haus', blk![0] + 1, blk![1] + 1, p.id)!;
  pio.tier = 0; pio.residents = 2;
  const frei = new Set<number>();
  for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) frei.add(g.idx(blk![0] + i, blk![1] + j));
  zubauen(g, p, k.island, frei);
  g.recompute();
  const laufen = (geld: number) => {
    for (let i = 0; i < 30 && !zaehle(g, p, 'werft'); i++) {
      p.money = geld;
      fuellen(g, p, k, { holz: 60, werkzeug: 40, stein: 60, alkohol: 200, stoff: 200, nahrung: 200 });
      for (const h of hs) { h.happy = 1; h.residents = 7; }
      g.time += 12; decide1(g, p);
    }
    return zaehle(g, p, 'werft');
  };
  const satt = laufen(9000);
  check('KI4: alles zugebaut – mit voller Kasse macht ein Pionierhaus Platz für die Werft', satt === 1 && !g.buildings.includes(pio), `${satt} Werft`);
}
{
  // Schulden: Von zwei Schulen, die dieselben Häuser versorgen, reißt die KI eine ab – die letzte bleibt, ohne Schulden beide
  const { g, p, k } = aufbau(5, 2);
  for (const o of g.buildings.filter((x) => x.owner === p.id && ['schule', 'wirtshaus', 'kapelle', 'kirche'].includes(x.type))) g.forceRemove(o);
  const hs = wohnhaeuser(g, p, k, 6, 1, 7), [hx, hy] = g.center(hs[0]);
  near(g, 'schule', hx, hy, p.id, k.island); near(g, 'schule', hx, hy, p.id, k.island);
  const c = (plus: number) => ({ mine: g.buildings.filter((o) => o.owner === p.id && o.island === k.island), houses: hs, plus });
  p.money = 100; const reich = schuldenAbbau(g, p, c(-50));
  p.money = -300; const plus = schuldenAbbau(g, p, c(50)), arm = schuldenAbbau(g, p, c(-50));
  g.time += 100; const letzte = schuldenAbbau(g, p, c(-50));
  check('KI4: Schulden – eine überzählige Schule wird abgerissen, die letzte nicht', !reich && !plus && arm && !letzte && zaehle(g, p, 'schule') === 1, `${zaehle(g, p, 'schule')} Schulen`);
}

// ---------- 26. L4: Farmen mit bezahlten Feldern – hinter Marktplätzen siedeln, knapp passende Plätze, Weide schonen ----------
{
  // Kontor – Marktplatz A direkt daneben – Weg, der erst an A beginnt – Marktplatz B: auch B gehört zum Netz
  const { g, p, k } = aufbau(5, 2);
  for (const o of g.buildings.filter((x) => x.owner === p.id && x !== k)) g.forceRemove(o);
  for (let c = 0; c < g.roads.length; c++) if (g.own[c] === p.id) g.roads[c] = 0;
  const S = BUILDINGS.kontor.size, M = BUILDINGS.markt.size;
  let paar: [Building, Building] | null = null;
  const frei = (x: number, y: number) => g.inMap(x, y) && !g.occ[g.idx(x, y)] && g.islandOf[g.idx(x, y)] === k.island && g.tiles[g.idx(x, y)] !== T.Wasser && g.tiles[g.idx(x, y)] !== T.Berg;
  for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (let v = 0; v < S && !paar; v++) {
    const ax = dx ? (dx > 0 ? k.x + S : k.x - M) : k.x + v, ay = dy ? (dy > 0 ? k.y + S : k.y - M) : k.y + v;
    for (let l = 2; l < 7 && !paar; l++) {
      const cells: [number, number][] = [];
      for (let i = 0; i < l; i++) cells.push(dx ? [dx > 0 ? ax + M + i : ax - 1 - i, ay] : [ax, dy > 0 ? ay + M + i : ay - 1 - i]);
      if (!cells.every(([x, y]) => frei(x, y))) continue;
      const a = g.placeNeutral('markt', ax, ay, p.id);
      if (!a) break;
      const b = g.placeNeutral('markt', ax + dx * (M + l), ay + dy * (M + l), p.id);
      if (!b) { g.forceRemove(a); continue; }
      for (const [x, y] of cells) { g.roads[g.idx(x, y)] = 1; g.own[g.idx(x, y)] = p.id; }
      paar = [a, b];
    }
  }
  g.recompute();
  const hubs = paar && angeschlossen(g, p, k);
  check('L4: Marktplatz hinter einem Marktplatz gehört zum Netz (vorher baute die KI dort nie eine Farm)', !!hubs && hubs.has(k.id) && hubs.has(paar![0].id) && hubs.has(paar![1].id), paar ? `${hubs!.size} Knoten` : 'kein Platz');
  if (paar) {
    const [a, b] = paar, x = Math.round((a.x + b.x) / 2), y = Math.round((a.y + b.y) / 2);
    for (let j = -1; j <= M; j++) for (let i = -1; i <= M; i++) { const c = g.idx(x + i, y + j); if (g.roads[c]) g.roads[c] = 0; }
    g.recompute();
    check('… ohne den Weg nicht', !angeschlossen(g, p, k).has(b.id));
  }
}
{
  // Einwohnergrenze: 42 Pionierhäuser stehen zugleich für Siedler bereit, der Spieler hat keine Einwohner – nicht alle auf einmal
  const lage = (spieler: number, holz: number) => {
    const { g, p, k } = aufbau(5, 2);
    g.popByTier = () => [spieler, 0, 0, 0, 0];
    for (const o of g.buildings.filter((x) => x.owner === p.id && x.type === 'haus')) g.forceRemove(o);
    const hs = wohnhaeuser(g, p, k, 42, 0, 3), b = brain(p), l = g.lagerOf(p.id, k.island)!;
    for (const h of hs) g.coverage.set(h.id, new Set(['markt', 'kapelle']));
    b.erw = undefined; b.erwT = 1e9;
    Object.assign(l, { holz, werkzeug: 60, stein: 20, nahrung: 200, stoff: 200, alkohol: 200 });
    p.money = 100; g.time += 1;
    decide1(g, p);
    return { n: hs.length, zu: g.matLocked(p.id, k.island), grund: b.sperrGrund };
  };
  const viele = lage(0, 120), wenig = lage(0, 30), gross = lage(600, 120);
  check('L4: 42 Pionierhäuser zugleich bereit, Grenze 150 – die KI sperrt den Aufstieg (vorher 276 statt 150 Einwohner)', viele.n >= 40 && viele.zu && viele.grund === 'Grenze', `${viele.n} Häuser, ${viele.grund ?? 'offen'}`);
  check('… reicht das Holz nur für einen Schub, geht es weiter; bei hoher Grenze auch', wenig.grund !== 'Grenze' && gross.grund !== 'Grenze', `${wenig.grund ?? 'offen'} / ${gross.grund ?? 'offen'}`);
}
{
  // 60 Minuten: Farmen der Gegner bekommen gleich beim Bau mindestens 75 % ihrer Felder, alle Felder sind bezahlt und eigene
  const g = Game.create(7, 3);
  quiet(g);
  g.popByTier = () => [600, 0, 0, 0, 0];
  run(g, 60 * 60);
  const farms = g.buildings.filter((o) => o.owner > 0 && hatFelder(o.type));
  const voll = farms.filter((o) => (o.felder?.length ?? 0) >= Math.ceil(feldBedarf(o.type) * 0.6)).length;
  check('L4: Farmen der Gegner haben nach einer Stunde ihre Felder (mindestens 60 % des Bedarfs bei 9 von 10)', farms.length >= 6 && voll >= farms.length * 0.9, `${voll} von ${farms.length}`);
}

// ---------- 11. Rechenzeit ----------
{
  const g = Game.create(99, 3);
  quiet(g);
  g.popByTier = () => [300, 0, 0, 0, 0];
  run(g, 15 * 60);
  const times: number[] = [];
  for (let i = 0; i < 2400; i++) { const t0 = performance.now(); g.tick(0.25); times.push(performance.now() - t0); }
  times.sort((a, b) => a - b);
  const mean = times.reduce((a, b) => a + b, 0) / times.length;
  check('Spielschritt mit drei wachsenden Gegnern im Mittel unter 3 ms', mean < 3, `Mittel ${mean.toFixed(2)} ms, 99 % unter ${times[Math.floor(times.length * 0.99)].toFixed(2)} ms, höchstens ${times[times.length - 1].toFixed(1)} ms`);
}

void T; void BUILDINGS; void TIERS; void (null as unknown as Ship);
console.log(fails ? `\n${fails} Prüfung(en) fehlgeschlagen` : '\nAlle Prüfungen bestanden');
if (fails) process.exit(1);
