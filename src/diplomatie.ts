// Diplomatie mit den Computergegnern (Paket M2): Stimmung mit Gründen, Handelsvertrag, Geschenke, Tribut.
//
// Stimmung (0 bis 100) = Grundhaltung nach Charakter + lange Friedenszeit + Geschenke + Vertrag + Handel
//   − Ärger über Reizungen (ai.reizung) − alter Groll (Krieg, Beleidigung). Ohne Zutun des Spielers verhält sich kein
//   Gegner anders als vorher: Nur wer durch Geschenke oder Handel wirklich freundlich ist, fängt von sich aus keinen
//   Krieg an (besaenftigt).
//
// Handelsvertrag (nur im Frieden): anbieten → der Gegner entscheidet nach Charakter und Stimmung und sagt, warum. Wer
//   zufrieden ist, bietet ihn auch selbst an. Mit Vertrag handelt man mit dem Schiff an seinen Kontoren nach seiner
//   Preisliste (von Hand oder als Halt einer Handelsroute): Er verkauft, was er übrig hat, und kauft, was ihm fehlt.
//   Seine Schiffe besuchen auch dein Kontor und handeln nach deinen Aufträgen. Krieg beendet den Vertrag.
//   Preise: Verkauf 98 %, Ankauf 76 % des Grundpreises. Der freie Händler zahlt nie mehr als 97,75 % und verkauft von sich
//   aus nie unter 76,5 % – Hin- und Herhandeln bringt also nie Gewinn.
//
// Geschenke wirken immer weniger (die Summe zählt, nicht die Zahl) und verblassen mit der Zeit; zu viel auf einmal
//   beleidigt. Tribut: Rüstet ein Gegner zum Krieg (Vorwarnung, combat.tickAIMilitary), kann man ihn mit Talern davon
//   abbringen oder die Forderung ablehnen. Frieden im Krieg: combat.peacePrice.
//
// Zustand im Spielstand: SaveData.ext.diplomatie (Zeitwerte werden erst beim Nachsehen fortgeschrieben).
import { persoenlichkeit, type Brain } from './ai';
import { atWar, makePeace, peacePrice, whiteFlag } from './combat';
import { GOOD, GOODS, PRICES, SHIPS, type GoodId } from './data';
import { DOCK_RANGE, HUMAN } from './game';
import type { Building, Check, Game, Player, Ship } from './game';
import { book, metRival } from './stats';
import type { GameSystem } from './systems';
import { MAX_PER_VISIT, WEAPONS, dockAt, orders } from './trade';

/** Preisliste der Vertragspartner (Anteil am Grundpreis) */
export const VERKAUF = 0.98;
export const ANKAUF = 0.76;
/** nach einem Nein fragt man frühestens nach so vielen Sekunden wieder */
const NEIN = 300;
/** so lange gilt ein Angebot des Gegners; so oft fragt er */
const ANGEBOT = 300, ANGEBOT_ALLE = 1800;
/** nach gezahltem Tribut ist mindestens so lange Ruhe */
export const TRIBUT_RUHE = 1200;
/** Besuche der Schiffe eines Partners (Sekunden) */
const BESUCH = 480;
const TAKT = 2;

const GRUND = { haendler: 55, baumeister: 50, eroberin: 42 } as const;
/** ab dieser Stimmung nimmt er einen Handelsvertrag an */
const VERTRAG_AB = { haendler: 45, baumeister: 52, eroberin: 58 } as const;
/** ein Geschenk über dieser Summe wirkt wie Bestechung */
const ZU_VIEL = { haendler: 2500, baumeister: 3000, eroberin: 4000 } as const;
/** Anteil am Geld des Spielers, den er als Tribut fordert */
const TRIBUT = { haendler: 0.1, baumeister: 0.12, eroberin: 0.16 } as const;

/** Handelsschiff des Partners für die Besuche beim Spieler: im Hafen vor seinem Kontor oder auf Fahrt */
interface Fahrt { ship: number; phase: 'hafen' | 'hin' | 'rueck'; k: number; heim: number; t: number }

interface Akte {
  /** Summe der letzten Geschenke (Taler, verblasst) */
  geschenk: number;
  /** Umsatz des Handels miteinander (Taler, verblasst) */
  handel: number;
  /** Groll über Krieg und Beleidigung (Punkte, verblasst) */
  groll: number;
  /** Spielzeit, zu der das zuletzt fortgeschrieben wurde */
  t: number;
  /** Handelsvertrag seit (Spielzeit) */
  vertrag?: number;
  /** abgelehnt: Grund und ab wann man wieder fragen kann */
  nein?: { bis: number; grund: string };
  /** der Gegner bietet selbst einen Vertrag an (bis) */
  angebot?: number;
  /** frühestens dann bietet er (wieder) einen an */
  angebotT?: number;
  /** Forderung während einer Vorwarnung; warn = Zeitpunkt des angedrohten Kriegs (Player.warnAt) */
  forderung?: { warn: number; betrag: number; nein?: boolean };
  fahrt?: Fahrt;
  besuchT?: number;
}
interface State { akten: Record<string, Akte>; t: number }
const states = new WeakMap<Game, State>();
function st(g: Game): State {
  let s = states.get(g);
  if (!s) { s = { akten: {}, t: 0 }; states.set(g, s); }
  return s;
}
const wort = (n: number) => Math.round(n).toLocaleString('de-DE');
const sie = (p: Player) => persoenlichkeit(p).id === 'eroberin';
const ihm = (p: Player) => (sie(p) ? 'ihr' : 'ihm');
export const er = (p: Player) => (sie(p) ? 'sie' : 'er');
const Er = (p: Player) => (sie(p) ? 'Sie' : 'Er');

/** Computergegner, mit dem sich reden lässt? */
export function gegner(g: Game, id: number): Player | null {
  const p = g.players[id];
  return p?.ai && !p.pirate && !p.trader && !p.natives && !p.defeated ? p : null;
}

/** Akte eines Gegners; verblasst dabei bis jetzt */
function akte(g: Game, id: number): Akte {
  const a = (st(g).akten[id] ??= { geschenk: 0, handel: 0, groll: 0, t: g.time });
  const min = Math.max(0, g.time - a.t) / 60;
  if (min > 0) {
    a.t = g.time;
    a.geschenk *= Math.exp(-min / 25);
    a.handel *= Math.exp(-min / 30);
    a.groll *= Math.exp(-min / 15);
  }
  return a;
}

// ---------- Stimmung ----------

const ausGeschenk = (summe: number) => (35 * summe) / (summe + 2500);
const ausHandel = (umsatz: number) => Math.min(10, umsatz / 400);

/** ein Grund für die Stimmung in einfachen Worten (punkte > 0 = gut) */
export interface Grund { text: string; punkte: number }
export interface Stimmung {
  /** 0 bis 100 */
  wert: number;
  /** ein Wort: feindselig, misstrauisch, abwartend, freundlich, sehr freundlich */
  wort: string;
  gesicht: string;
  /** die wichtigsten Gründe zuerst */
  gruende: Grund[];
}

export function stimmungVon(g: Game, id: number): Stimmung {
  const p = g.players[id], a = akte(g, id), b = p.brain as Brain | undefined;
  const c = persoenlichkeit(p).id;
  const gr: Grund[] = [];
  const dazu = (text: string, punkte: number) => { if (Math.abs(punkte) >= 1) gr.push({ text, punkte }); return punkte; };
  let w: number = GRUND[c];
  const friede = Math.min(g.time, g.time - (p.peaceAt?.[HUMAN] ?? 0));
  if (atWar(g, id, HUMAN)) w += dazu('Es herrscht Krieg zwischen euch.', -60);
  else w += dazu('Ihr lebt schon lange in Frieden.', Math.min(10, friede / 180));
  const zorn = b?.aerger ?? 0;
  if (zorn > 0) {
    const i = b?.anlass ?? '';
    const was = i.includes('Kontor auf') ? `Du hast ein Kontor auf ${sie(p) ? 'ihrer' : 'seiner'} Insel.` : i.includes('Soldaten') ? `Deine Soldaten standen auf ${sie(p) ? 'ihrem' : 'seinem'} Land.`
      : i.includes('Kriegsschiff') ? `Dein Schiff mit Kanonen lag vor ${sie(p) ? 'ihrem' : 'seinem'} Kontor.` : `Du hast ${sie(p) ? 'sie' : 'ihn'} gereizt.`;
    w += dazu(was, -zorn * 0.5);
  }
  w += dazu(a.groll > 12 ? `${Er(p)} hat den Streit mit dir nicht vergessen.` : `${Er(p)} trägt dir noch etwas nach.`, -a.groll);
  w += dazu(`Deine Geschenke gefallen ${ihm(p)}.`, ausGeschenk(a.geschenk));
  if (a.vertrag !== undefined) w += dazu('Ihr habt einen Handelsvertrag.', 5);
  w += dazu('Ihr handelt viel miteinander.', ausHandel(a.handel));
  w = Math.max(0, Math.min(100, Math.round(w)));
  if (!gr.length || (c === 'eroberin' && w < 58 && !gr.some((x) => x.punkte < 0))) gr.push({ text: c === 'eroberin' ? 'Sie traut niemandem.' : c === 'haendler' ? 'Er denkt vor allem an sein Geschäft.' : 'Er kümmert sich vor allem um seine Stadt.', punkte: c === 'eroberin' ? -8 : 0 });
  gr.sort((x, y) => Math.abs(y.punkte) - Math.abs(x.punkte));
  const krieg = atWar(g, id, HUMAN);
  const [wo, ge] = krieg || w < 20 ? ['feindselig', '😠'] : w < 40 ? ['misstrauisch', '😒'] : w < 60 ? ['abwartend', '😐'] : w < 78 ? ['freundlich', '🙂'] : ['sehr freundlich', '😊'];
  return { wert: w, wort: wo, gesicht: ge, gruende: gr };
}

/** Haben Geschenke oder Handel den Gegner so freundlich gemacht, dass er von sich aus keinen Krieg anfängt? */
export function besaenftigt(g: Game, id: number): boolean {
  const a = st(g).akten[id];
  if (!a || (!a.geschenk && !a.handel)) return false;
  const b = akte(g, id);
  return ausGeschenk(b.geschenk) + ausHandel(b.handel) >= 8 && stimmungVon(g, id).wert >= 60;
}

// ---------- Handelsvertrag ----------

/** Haben Spieler und Gegner einen Handelsvertrag? */
export function vertrag(g: Game, id: number): boolean { return st(g).akten[id]?.vertrag !== undefined; }

/** warum man gerade nicht nach einem Vertrag fragen kann (ok = Anfrage möglich) */
export function kannFragen(g: Game, id: number): Check {
  const p = gegner(g, id);
  if (!p) return { ok: false, reason: 'Ist nicht mehr im Spiel.' };
  if (atWar(g, HUMAN, id)) return { ok: false, reason: 'Erst müsst ihr Frieden schließen.' };
  if (vertrag(g, id)) return { ok: false, reason: 'Ihr habt schon einen Handelsvertrag.' };
  if (!g.kontor(id)) return { ok: false, reason: `${p.name} hat noch kein Kontor.` };
  const n = st(g).akten[id]?.nein;
  if (n && n.bis > g.time) return { ok: false, reason: `${n.grund} Frag in ${Math.ceil((n.bis - g.time) / 60 - 1e-6)} Min. noch einmal.` };
  return { ok: true };
}

/** Vertrag anbieten: Der Gegner entscheidet sofort. text = seine Antwort */
export function vertragAnbieten(g: Game, id: number): { ok: boolean; text: string } {
  const c = kannFragen(g, id);
  if (!c.ok) return { ok: false, text: c.reason ?? '' };
  const p = g.players[id], a = akte(g, id), ch = persoenlichkeit(p).id;
  const s = stimmungVon(g, id);
  const nein = (grund: string) => { a.nein = { bis: g.time + NEIN, grund }; return { ok: false, text: grund }; };
  if (a.angebot !== undefined && a.angebot > g.time && p.warnAt === undefined) { schliessen(g, id); return { ok: true, text: 'Abgemacht!' }; }
  if (p.warnAt !== undefined) return nein(`${Er(p)} rüstet gerade zum Krieg gegen dich.`);
  if (s.wert >= VERTRAG_AB[ch]) {
    schliessen(g, id);
    return { ok: true, text: ch === 'haendler' ? 'Handel nützt uns beiden. Abgemacht!' : ch === 'eroberin' ? 'Nun gut. Aber glaube nicht, dass ich dich schonen werde.' : 'Meine Stadt braucht Waren. Einverstanden!' };
  }
  const schlecht = s.gruende.find((x) => x.punkte < -3);
  return nein(schlecht ? `${Er(p)} lehnt ab: ${schlecht.text}` : ch === 'eroberin' ? 'Sie lehnt ab: Sie traut dir noch nicht. Ein Geschenk könnte helfen.' : `${Er(p)} lehnt ab: Ihr kennt euch noch zu wenig. Warte noch etwas – oder schenke ${ihm(p)} ein paar Taler.`);
}

function schliessen(g: Game, id: number) {
  const a = akte(g, id);
  a.vertrag = g.time; a.angebot = undefined; a.nein = undefined;
  a.besuchT = g.time + 90;
  // sein Handelsschiff liegt ab jetzt vor seinem Kontor (hinter dem offenen Fenster, nicht erst vor deinen Augen)
  if (a.fahrt === undefined) bote(g, g.players[id], a);
}

/** Angebot des Gegners: bis wann es gilt (0 = keins) */
export function angebot(g: Game, id: number): number {
  const t = st(g).akten[id]?.angebot;
  return t !== undefined && t > g.time && !vertrag(g, id) ? t : 0;
}
export function angebotAblehnen(g: Game, id: number) {
  const a = akte(g, id);
  a.angebot = undefined; a.angebotT = g.time + ANGEBOT_ALLE;
}

/** Krieg bricht aus (combat.declareWar): Vertrag, Angebot und Forderung sind hinfällig */
export function kriegsBeginn(g: Game, a: number, b: number) {
  if (a !== HUMAN && b !== HUMAN) return;
  const id = a === HUMAN ? b : a;
  if (!gegner(g, id)) return;
  const x = akte(g, id);
  if (x.vertrag !== undefined) g.ev.message(`📜 Der Handelsvertrag mit ${g.players[id].name} ist durch den Krieg beendet.`, 'bad');
  x.vertrag = undefined; x.angebot = undefined; x.forderung = undefined; x.nein = undefined;
  x.groll = Math.min(40, x.groll + (a === HUMAN ? 20 : 8));
}

// ---------- Geschenke ----------

/** was ein Geschenk dieser Höhe bewirken würde: 'viel' | 'etwas' | 'wenig' | 'nichts' | 'beleidigt' */
export function geschenkWirkung(g: Game, id: number, taler: number): 'viel' | 'etwas' | 'wenig' | 'nichts' | 'beleidigt' {
  const p = g.players[id], a = akte(g, id);
  if (taler > ZU_VIEL[persoenlichkeit(p).id]) return 'beleidigt';
  const d = ausGeschenk(a.geschenk + taler) - ausGeschenk(a.geschenk);
  return d >= 9 ? 'viel' : d >= 4 ? 'etwas' : d >= 1 ? 'wenig' : 'nichts';
}

/** höchstens so viel auf einmal, ohne zu beleidigen */
export function geschenkGrenze(p: Player): number { return ZU_VIEL[persoenlichkeit(p).id]; }

/** Geld schenken. Zu viel auf einmal: Er nimmt es nicht an und ist beleidigt */
export function schenken(g: Game, id: number, taler: number): { ok: boolean; text: string } {
  const p = gegner(g, id), me = g.players[HUMAN];
  if (!p) return { ok: false, text: 'Ist nicht mehr im Spiel.' };
  if (atWar(g, HUMAN, id)) return { ok: false, text: 'Im Krieg nimmt niemand Geschenke an.' };
  if (!(taler >= 1) || me.money < taler) return { ok: false, text: 'Zu wenig Taler.' };
  const a = akte(g, id), w = geschenkWirkung(g, id, taler);
  if (w === 'beleidigt') {
    a.groll = Math.min(40, a.groll + 12);
    return { ok: false, text: `${p.name} ist beleidigt: „Ich lasse mich nicht kaufen!“ Das Geld nimmt ${er(p)} nicht an.` };
  }
  if (w === 'nichts') return { ok: false, text: `${p.name} winkt ab: So wenig beeindruckt ${sie(p) ? 'sie' : 'ihn'} nicht.` };
  const vor = ausGeschenk(a.geschenk);
  a.geschenk += taler;
  const d = ausGeschenk(a.geschenk) - vor;
  me.money -= taler; p.money += taler;
  book(g, HUMAN, 'sonstiges', -taler); book(g, id, 'sonstiges', taler);
  const b = p.brain as Brain | undefined;
  if (b) b.aerger = Math.max(0, (b.aerger ?? 0) - d * 0.8);
  if (a.nein) a.nein.bis = Math.min(a.nein.bis, g.time); // nach einem Geschenk darf man gleich wieder fragen
  return { ok: true, text: w === 'viel' ? `${p.name} freut sich sehr über dein Geschenk.` : w === 'etwas' ? `${p.name} freut sich über dein Geschenk.` : `${p.name} dankt höflich – viel mehr hilft gerade nicht.` };
}

// ---------- Tribut ----------

/** Forderung eines Gegners, der gerade zum Krieg rüstet (null = keine oder abgelehnt); rest = Sekunden bis zum Krieg */
export function forderung(g: Game, id: number): { betrag: number; rest: number } | null {
  const p = gegner(g, id);
  if (!p || p.warnAt === undefined || atWar(g, id, HUMAN)) return null;
  const a = akte(g, id);
  if (a.forderung?.warn !== p.warnAt) {
    const geld = Math.max(0, g.players[HUMAN].money);
    a.forderung = { warn: p.warnAt, betrag: Math.max(500, Math.round((400 + geld * TRIBUT[persoenlichkeit(p).id]) / 50) * 50) };
  }
  return a.forderung.nein ? null : { betrag: a.forderung.betrag, rest: Math.max(0, p.warnAt - g.time) };
}
export function tributZahlen(g: Game, id: number): Check {
  const f = forderung(g, id), p = g.players[id], me = g.players[HUMAN];
  if (!f) return { ok: false, reason: 'Die Forderung gilt nicht mehr.' };
  if (me.money < f.betrag) return { ok: false, reason: `Dir fehlen ${wort(f.betrag - me.money)} Taler.` };
  me.money -= f.betrag; p.money += f.betrag;
  book(g, HUMAN, 'sonstiges', -f.betrag); book(g, id, 'sonstiges', f.betrag);
  p.warnAt = undefined;
  p.calmUntil = Math.max(p.calmUntil ?? 0, g.time + TRIBUT_RUHE);
  const b = p.brain as Brain | undefined;
  if (b) b.aerger = 0;
  akte(g, id).forderung = undefined;
  g.ev.message(`🕊️ ${p.name} nimmt deine ${wort(f.betrag)} Taler und rüstet ab. Mindestens ${TRIBUT_RUHE / 60} Minuten fängt ${er(p)} keinen Krieg an.`, 'good');
  return { ok: true };
}
export function tributAblehnen(g: Game, id: number) {
  const a = akte(g, id);
  if (forderung(g, id) && a.forderung) a.forderung.nein = true;
}
/** Text für die Vorwarnung (combat.ts): Höhe der Forderung */
export function forderungText(g: Game, id: number): string {
  const f = forderung(g, id), p = g.players[id];
  return f && metRival(g, id) ? ` Für ${wort(f.betrag)} Taler lässt ${er(p)} es bleiben (Menü ☰).` : '';
}

/** Frieden gegen Entschädigung (Preis: combat.peacePrice) */
export function friedenSchliessen(g: Game, id: number): Check {
  const p = gegner(g, id), me = g.players[HUMAN];
  if (!p || !atWar(g, HUMAN, id)) return { ok: false, reason: 'Es herrscht kein Krieg.' };
  const preis = peacePrice(g, id);
  if (me.money < preis) return { ok: false, reason: `Dir fehlen ${wort(preis - me.money)} Taler.` };
  if (preis) {
    me.money -= preis; p.money += preis;
    book(g, HUMAN, 'sonstiges', -preis); book(g, id, 'sonstiges', preis);
  }
  makePeace(g, HUMAN, id);
  return { ok: true };
}

// ---------- Handel am Kontor des Partners ----------

/** Preise je Tonne an den Kontoren der Partner (null = damit handeln sie nicht; Waffen behält jeder für sich) */
export function partnerPreis(good: GoodId): { kaufen: number; verkaufen: number } | null {
  const pr = PRICES[good];
  if (!pr || WEAPONS.includes(good)) return null;
  const kaufen = Math.max(2, Math.ceil(pr.kaufen * VERKAUF - 1e-9));
  return { kaufen, verkaufen: Math.max(1, Math.min(kaufen - 1, Math.floor(pr.kaufen * ANKAUF + 1e-9))) };
}

/** eine Zeile der Preisliste */
export interface Posten { g: GoodId; preis: number; t: number }

const BAU: readonly GoodId[] = ['holz', 'werkzeug', 'stein'];
/** so viele Minuten Verbrauch seiner Bewohner hält er sich gern vorrätig, und so voll soll das Lager an Baustoffen sein */
const VORRAT = 12, BAUVORRAT = 0.3;

/** Was der Partner an diesem Kontor übrig hat (du kaufst) und was ihm fehlt (du verkaufst) – ganze Tonnen, die er jetzt wirklich abgibt oder nimmt */
export function preisliste(g: Game, k: Building): { verkauf: Posten[]; kauf: Posten[] } {
  const out = { verkauf: [] as Posten[], kauf: [] as Posten[] };
  const p = g.players[k.owner], l = g.lagerOf(k.owner, k.island);
  if (!p || !l) return out;
  const cap = g.capOf(k.owner, k.island), use = g.islandUse(k.owner, k.island), auf = orders(g, k);
  const b = p.brain as Brain | undefined, heim = b?.island === k.island;
  const anteil = persoenlichkeit(p).verkauf < 0.6 ? 0.4 : 0.5;
  for (const { id } of GOODS) {
    const pr = partnerPreis(id);
    if (!pr) continue;
    const ord = auf.find((o) => o.g === id && o.buy);
    const mangel = heim ? b?.mangel?.[id] ?? 0 : 0;
    // ihm fehlt: was er gerade beim Händler bestellt hat, was seinen Bewohnern fehlt oder ihnen bald ausgeht, und
    // Baustoffe, wenn sein Lager davon fast leer ist
    const soll = Math.min(cap, Math.max(ord?.limit ?? 0, mangel > 0.3 ? Math.round(mangel * 5 + 6) : 0, Math.ceil((use[id] ?? 0) * VORRAT), BAU.includes(id) ? Math.round(cap * BAUVORRAT) : 0));
    const fehlt = Math.floor(soll - l[id]);
    if (fehlt >= 1) {
      const n = Math.min(fehlt, MAX_PER_VISIT, Math.floor(Math.max(0, p.money - 400) * 0.6 / pr.verkaufen));
      if (n >= 1) out.kauf.push({ g: id, preis: pr.verkaufen, t: n });
      continue;
    }
    // übrig: was über dem halben Lager und über dem Verbrauch der nächsten zehn Minuten liegt (Baustoffe behält er länger)
    const behalten = Math.max(cap * (BAU.includes(id) ? 0.7 : anteil), (use[id] ?? 0) * 10, soll);
    const n = Math.floor(l[id] - behalten);
    if (n >= 1) out.verkauf.push({ g: id, preis: pr.kaufen, t: n });
  }
  return out;
}

/** Kontor eines Vertragspartners? */
export function partnerKontor(g: Game, k: Building | undefined): Player | null {
  return k?.type === 'kontor' && k.owner !== HUMAN && vertrag(g, k.owner) ? gegner(g, k.owner) : null;
}

/** Kontor eines Vertragspartners, vor dem das Schiff liegt (null = keins) */
export function partnerAm(g: Game, s: Ship): Building | null {
  if (s.path.length) return null;
  for (const b of g.buildings) if (b.type === 'kontor' && b.owner !== HUMAN && partnerKontor(g, b)) {
    const [x, y] = g.center(b);
    if (Math.hypot(s.x - x, s.y - y) <= DOCK_RANGE + 1.5) return b;
  }
  return null;
}

/**
 * Am Kontor des Partners handeln: n > 0 = Spieler kauft, n < 0 = Spieler verkauft. Gehandelt wird höchstens, was die
 * Preisliste hergibt, was an Bord passt und was bezahlt werden kann. tons = bewegte Tonnen, grund = warum weniger ging.
 */
export function partnerHandel(g: Game, s: Ship, k: Building, good: GoodId, n: number): { tons: number; taler: number; grund?: string } {
  const p = partnerKontor(g, k), l = p && g.lagerOf(k.owner, k.island), me = g.players[HUMAN], w = GOOD[good];
  const nichts = (grund: string) => ({ tons: 0, taler: 0, grund });
  if (!p || !l || s.owner !== HUMAN) return nichts('Mit diesem Kontor gibt es keinen Handelsvertrag');
  if (partnerAm(g, s) !== k) return nichts('Das Schiff liegt nicht am Kontor');
  const li = preisliste(g, k);
  if (n > 0) {
    const x = li.verkauf.find((o) => o.g === good);
    if (!x) return nichts(`${p.name} hat ${w.icon} ${w.name} gerade nicht übrig`);
    const zahl = Math.min(Math.floor(n), x.t, Math.floor(me.money / x.preis));
    if (zahl < 1) return nichts('Zu wenig Taler');
    const t = g.shipAdd(s, good, zahl);
    if (!t) return nichts('Laderaum voll');
    l[good] -= t;
    return { tons: t, ...umsatz(g, p, -t * x.preis) };
  }
  const x = li.kauf.find((o) => o.g === good);
  if (!x) return nichts(`${p.name} braucht ${w.icon} ${w.name} gerade nicht`);
  const zahl = Math.min(Math.floor(-n), x.t, Math.floor(g.shipCargo(s, good)));
  if (zahl < 1) return nichts(`${w.icon} ${w.name}: nichts an Bord`);
  const t = g.shipTake(s, good, zahl);
  l[good] += t;
  return { tons: t, ...umsatz(g, p, t * x.preis) };
}

/** Geld zwischen Spieler und Partner (taler > 0 = der Spieler nimmt ein) und Handel für die Stimmung */
function umsatz(g: Game, p: Player, taler: number): { taler: number } {
  g.players[HUMAN].money += taler; p.money -= taler;
  book(g, HUMAN, 'handel', taler); book(g, p.id, 'handel', -taler);
  const a = akte(g, p.id);
  a.handel = Math.min(8000, a.handel + Math.abs(taler));
  return { taler };
}

// ---------- Besuche der Partner an deinem Kontor ----------

/** Ist dieses Schiff eines Computergegners gerade als Händler zu dir unterwegs? (für seine anderen Fahrten zählt es nicht) */
export function handelsfahrt(g: Game, s: Ship): boolean { return st(g).akten[s.owner]?.fahrt?.ship === s.id; }

/** Was der Partner deinem Kontor bringen könnte: Kaufaufträge, die seinen Preis zahlen, aus seinem Überschuss */
function ladung(g: Game, von: Building, k: Building): [GoodId, number][] {
  const l = g.lagerOf(HUMAN, k.island), li = preisliste(g, von).verkauf;
  if (!l) return [];
  const out: [GoodId, number][] = [];
  for (const o of orders(g, k)) {
    const x = o.buy ? li.find((v) => v.g === o.g) : undefined;
    if (!x || o.price < x.preis) continue;
    const n = Math.min(x.t, MAX_PER_VISIT, Math.floor(Math.min(o.limit, g.capOf(HUMAN, k.island)) - l[o.g]));
    if (n >= 2) out.push([o.g, n]);
  }
  return out;
}
/** Was er bei dir holen würde: Verkaufsaufträge zu höchstens seinem Ankaufspreis, was ihm fehlt */
function abholen(g: Game, von: Building, k: Building): [GoodId, number, number][] {
  const l = g.lagerOf(HUMAN, k.island), li = preisliste(g, von).kauf;
  if (!l) return [];
  const out: [GoodId, number, number][] = [];
  for (const o of orders(g, k)) {
    const x = !o.buy ? li.find((v) => v.g === o.g) : undefined;
    if (!x || o.price > x.preis) continue;
    const n = Math.min(x.t, Math.floor(l[o.g] - o.limit));
    if (n >= 2) out.push([o.g, n, o.price]);
  }
  return out;
}

/** Liegeplatz des Handelsschiffs am Kontor: möglichst neben den Plätzen, die andere Schiffe zum Anlegen nehmen */
function liegeplatz(g: Game, k: Building): [number, number] | null {
  const at = dockAt(g, k), alt = dockAt(g, k, true);
  if (!at || !alt) return null;
  const [cx, cy] = g.center(k), R = Math.ceil(DOCK_RANGE) + 1, meer = g.seaLabel(), lab = meer[g.idx(Math.floor(at[0]), Math.floor(at[1]))];
  let best = alt, bw = -1e9;
  for (let y = Math.floor(cy) - R; y <= cy + R; y++) for (let x = Math.floor(cx) - R; x <= cx + R; x++) {
    if (!g.inMap(x, y) || meer[g.idx(x, y)] !== lab) continue;
    const px = x + 0.5, py = y + 0.5, d = Math.hypot(px - cx, py - cy);
    if (d > DOCK_RANGE + 1.3) continue; // so weit draußen gilt ein Schiff noch als am Kontor (shipDock)
    let w = 0;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(x + i, y + j) && g.isWater(g.idx(x + i, y + j))) w++;
    if (w < 7) continue;
    const wert = Math.min(2.5, Math.hypot(px - at[0], py - at[1])) * 2 + Math.min(2.5, Math.hypot(px - alt[0], py - alt[1])) - d * 0.1;
    if (wert > bw) { bw = wert; best = [px, py]; }
  }
  return best;
}

/** das Handelsschiff des Partners an seinem Kontor bereitlegen (false = kein Kontor oder kein Hafen) */
function bote(g: Game, p: Player, a: Akte): boolean {
  const b = p.brain as Brain | undefined, k = b && g.kontor(p.id, b.island), at = k && liegeplatz(g, k);
  if (!k || !at) return false;
  const s: Ship = {
    id: g.nextId++, type: 'handel_klein', owner: p.id, name: 'Handelsbote', x: at[0], y: at[1], dir: 0, path: [],
    slots: Array.from({ length: SHIPS.handel_klein.slots }, () => ({ g: null, n: 0 })), hp: SHIPS.handel_klein.hp, troops: [],
  };
  g.ships.push(s);
  a.fahrt = { ship: s.id, phase: 'hafen', k: k.id, heim: k.id, t: 0 };
  return true;
}

/**
 * Für den Handel mit dir hält der Partner ein eigenes kleines Handelsschiff bereit: Es liegt sichtbar vor seinem Kontor,
 * besucht dich und kehrt dorthin zurück. Endet der Vertrag, bleibt es im Hafen (für den nächsten); so taucht nie ein Schiff
 * aus dem Nichts auf oder verschwindet. Die Schiffe seiner eigenen Versorgung bleiben, wo sie sind.
 */
function besuche(g: Game, p: Player, a: Akte) {
  const f = a.fahrt;
  if (!f) { // noch keins (oder versenkt): nach einer Weile ein neues
    if (a.vertrag === undefined || g.time < (a.besuchT ?? 0)) return;
    a.besuchT = g.time + 60;
    bote(g, p, a);
    return;
  }
  const s = g.ships.find((x) => x.id === f.ship && x.owner === p.id);
  if (!s) { a.fahrt = undefined; a.besuchT = Math.max(a.besuchT ?? 0, g.time + BESUCH); return; }
  let heim = g.byId.get(f.heim);
  if (!heim || heim.owner !== p.id) { // sein Kontor ist verloren: künftig von einem anderen aus
    heim = g.buildings.find((x) => x.type === 'kontor' && x.owner === p.id);
    if (!heim) return;
    f.heim = heim.id;
    if (f.phase === 'hafen') { heimkehr(g, a, s, heim); return; }
  }
  if (f.phase === 'hafen') { if (a.vertrag !== undefined) auslaufen(g, p, a, f, s, heim); return; }
  f.t += TAKT;
  if (f.phase === 'hin') {
    const k = g.byId.get(f.k);
    if (!k || k.owner !== HUMAN || k.type !== 'kontor' || a.vertrag === undefined || f.t > 900) { heimkehr(g, a, s, heim); return; }
    if (s.path.length) return;
    const [x, y] = g.center(k);
    if (Math.hypot(s.x - x, s.y - y) <= DOCK_RANGE + 1.5) geschaeft(g, p, s, heim, k);
    heimkehr(g, a, s, heim);
    return;
  }
  if (s.path.length) return;
  const [x, y] = g.center(heim);
  if (Math.hypot(s.x - x, s.y - y) > DOCK_RANGE + 1.5) { if (f.t > 60) heimkehr(g, a, s, heim); return; } // aufgehalten: weiter nach Hause
  if (g.shipDock(s)) g.unloadAll(s);
  f.phase = 'hafen';
}

/** Lohnt sich ein Besuch bei dir? Dann laden und los */
function auslaufen(g: Game, p: Player, a: Akte, f: Fahrt, s: Ship, von: Building) {
  if (g.time < (a.besuchT ?? 0)) return;
  a.besuchT = g.time + 60;
  // welches deiner Kontore lohnt sich? (nahe zuerst)
  const ziele = g.buildings.filter((x) => x.type === 'kontor' && x.owner === HUMAN).sort((x, y) => Math.hypot(x.x - von.x, x.y - von.y) - Math.hypot(y.x - von.x, y.y - von.y));
  const k = ziele.find((x) => ladung(g, von, x).length || abholen(g, von, x).length), at = k && dockAt(g, k, true);
  if (!k || !at) return;
  if (!g.moveShip(s, at[0], at[1])) { a.besuchT = g.time + 600; return; }
  for (const [gd, n] of ladung(g, von, k)) g.loadGood(s, gd, n);
  f.phase = 'hin'; f.k = k.id; f.t = 0;
  a.besuchT = g.time + BESUCH;
}

/** zurück an den Liegeplatz vor dem eigenen Kontor */
function heimkehr(g: Game, a: Akte, s: Ship, heim: Building) {
  a.fahrt!.phase = 'rueck'; a.fahrt!.t = 0;
  const at = liegeplatz(g, heim);
  if (at) g.moveShip(s, at[0], at[1]);
}

/** Das Schiff des Partners liegt an deinem Kontor: nach deinen Aufträgen handeln, zum Preis des Auftrags */
function geschaeft(g: Game, p: Player, s: Ship, heim: Building, k: Building) {
  const l = g.lagerOf(HUMAN, k.island), me = g.players[HUMAN], teile: string[] = [];
  if (!l) return;
  let saldo = 0;
  for (const o of orders(g, k)) {
    const pr = o.buy ? partnerPreis(o.g) : null;
    if (!pr || o.price < pr.kaufen) continue;
    const n = Math.max(0, Math.min(Math.floor(g.shipCargo(s, o.g)), Math.floor(Math.min(o.limit, g.capOf(HUMAN, k.island)) - l[o.g]), Math.floor(me.money / o.price)));
    if (n < 1) continue;
    g.shipTake(s, o.g, n); l[o.g] += n;
    saldo += umsatz(g, p, -n * o.price).taler;
    teile.push(`gekauft ${n} t ${GOOD[o.g].icon}`);
  }
  for (const [gd, n, preis] of abholen(g, heim, k)) {
    const t = g.shipAdd(s, gd, Math.min(n, Math.floor(Math.max(0, p.money - 300) / preis)));
    if (!t) continue;
    l[gd] -= t;
    saldo += umsatz(g, p, t * preis).taler;
    teile.push(`verkauft ${t} t ${GOOD[gd].icon}`);
  }
  const [x, y] = g.center(k);
  if (teile.length) g.ev.message(`⛵ ${p.name} handelt an deinem Kontor auf ${g.islands[k.island]?.name ?? 'der Insel'}: ${teile.join(', ')} (${saldo >= 0 ? '+' : '−'}${wort(Math.abs(saldo))} Taler)`, saldo >= 0 ? 'good' : 'info', { x, y });
}

// ---------- Takt ----------

function tick(g: Game, dt: number) {
  const S = st(g);
  S.t += dt;
  if (S.t < TAKT) return;
  S.t = 0;
  if (g.players[HUMAN].defeated) return;
  for (const p of g.players) {
    if (!p.ai || p.pirate) continue;
    const alt = S.akten[p.id];
    if (p.defeated) { if (alt) delete S.akten[p.id]; continue; }
    const krieg = atWar(g, p.id, HUMAN);
    if (alt?.fahrt && alt.vertrag === undefined) besuche(g, p, alt); // ohne Vertrag: heim und im Hafen bleiben
    if (alt?.vertrag !== undefined) {
      if (krieg) alt.vertrag = undefined;
      const s = alt.vertrag !== undefined ? stimmungVon(g, p.id) : null;
      if (s && s.wert < VERTRAG_AB[persoenlichkeit(p).id] - 15) {
        alt.vertrag = undefined;
        alt.nein = { bis: g.time + NEIN, grund: `${Er(p)} hat den Vertrag gekündigt.` };
        const w = s.gruende.find((x) => x.punkte < 0);
        g.ev.message(`📜 ${p.name} kündigt den Handelsvertrag.${w ? ` ${w.text}` : ''}`, 'bad');
      }
      besuche(g, p, alt);
    } else if (!krieg && p.warnAt === undefined && g.time > 1200 && g.time >= (alt?.angebotT ?? 0)) anbieten(g, p);
  }
}

/** Zufriedene Gegner, die den Spieler kennen, bieten von sich aus einen Handelsvertrag an */
function anbieten(g: Game, p: Player) {
  const a = akte(g, p.id), c = persoenlichkeit(p).id;
  a.angebotT = g.time + 120;
  if (!g.kontor(p.id) || !g.kontor(HUMAN) || !metRival(g, p.id) || stimmungVon(g, p.id).wert < VERTRAG_AB[c] + (c === 'haendler' ? 10 : 8)) return;
  a.angebot = g.time + ANGEBOT; a.angebotT = g.time + ANGEBOT_ALLE;
  const k = g.kontor(p.id)!, [x, y] = g.center(k);
  g.ev.message(`📜 ${p.name} bietet dir einen Handelsvertrag an. Antworten kannst du im Menü ☰ unter „Diplomatie“.`, 'good', g.seen[g.idx(k.x, k.y)] ? { x, y } : undefined);
}

/** Zählt das Schiff an einem fremden Kontor als Handelsbesuch statt als Drohung? (ai.reizung) */
export function handelsBesuch(g: Game, s: Ship, id: number): boolean {
  return s.owner === HUMAN && vertrag(g, id) && ((s.type ?? 'handel_klein').startsWith('handel') || whiteFlag(g, s));
}

// ---------- Spielstand ----------

export const system: GameSystem = {
  id: 'diplomatie',
  tick,
  save: (g) => ({ v: 1, akten: st(g).akten }),
  load: (g, data) => {
    const d = data as { akten?: Record<string, Akte> } | undefined;
    const akten: Record<string, Akte> = {};
    for (const [id, a] of Object.entries(d?.akten ?? {})) {
      if (!g.players[Number(id)]?.ai || !a) continue;
      akten[id] = { ...a, geschenk: a.geschenk || 0, handel: a.handel || 0, groll: a.groll || 0, t: a.t ?? g.time };
    }
    states.set(g, { akten, t: 0 });
  },
};
