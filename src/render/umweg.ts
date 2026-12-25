// Wie Leute zwischen den Tieren hindurchgehen: Sie melden sich und ihr nächstes Stück Weg auf der Platzkarte an (kein Tier läuft
// hinein), schauen selbst ein Stück voraus und gehen um Schafe, Schweine und Rehe herum. Ist gar kein Durchkommen, warten sie
// kurz, und das Tier macht Platz. Reicht das nicht, treten sie selbst ein Stück zurück und versuchen es noch einmal. Hilft auch
// das nicht, gehen sie nach einer Höchstzeit weiter: Niemand steht minutenlang herum.
import type { Game } from '../game';
import { findLandPath } from '../path';
import { begehbar, fussweg, streckeFrei, weglaenge, wegPunkt } from './figurenleben';
import type { Gang, Umgebung } from './figurenleben';
import { HUB, MENSCH, VORBEI } from './tierplatz';
import type { Bahn, Koerper, Tierplatz } from './tierplatz';

/** jemand, der zu Fuß unterwegs ist */
export interface Fussgaenger extends Gang {
  x: number; z: number; blick: number;
  /** sein Platz auf der Karte */
  leib: Koerper;
  /** so weit (Felder) ist der Weg frei; Zeit bis zum nächsten Vorausschauen und bis zum nächsten Umweg */
  platz: number; schau: number; neu: number;
  /** wartet schon so lange (s); ab wann er sich ein anderes Ziel sucht (Standplatz, Tür) */
  wartet: number; umsehen: number;
  /** echte Zeit (s): steht so lange still; kam im Ganzen so lange nicht voran; bis er wieder zurücktreten darf */
  steht: number; stau: number; tritt: number;
  /** so weit (Felder) geht er noch zurück bzw. drängt er sich an allem vorbei */
  rueck: number; draengt: number;
}
export const fussgaenger = (): Omit<Fussgaenger, keyof Gang> => ({ x: 0, z: 0, blick: 0, leib: { x: 0, z: 0, dir: 0, t: 0, umriss: MENSCH, bahn: null }, platz: 9, schau: 0, neu: 0, wartet: 0, umsehen: 1, steht: 0, stau: 0, tritt: 0, rueck: 0, draengt: 0 });

/** so weit schaut er voraus und so nah lässt er ein Tier herankommen, bevor er ausweicht (Felder) */
const WEIT = 1.5, NAH = 1.1;
/** Abstand der Lagen auf seinem angemeldeten Weg, Kästchen der Umwegsuche, Luft beim Umweg */
const LAGE = 0.02, ZELLE = 0.125, LUFT = VORBEI + 0.035;
/** wartet er länger (s), zwängt er sich dicht an den Tieren vorbei (berührt sie aber nicht) */
const ENG = 2.5;
/** steht er so lange (echte s), tritt er ein Stück zurück; kommt er im Ganzen so lange nicht voran, geht er weiter, egal was dort steht */
const ZURUECK = 1.8, GEDULD = 8;

export class Umweg {
  private nah: Koerper[] = [];
  /** echte Zeit seit dem letzten Bild (s): Tiere und die Geduld der Leute laufen nie im Zeitraffer */
  echt = 0;
  constructor(private g: Game, private karte: Tierplatz) {}
  setGame(g: Game) { this.g = g; }

  /** Platz zum Stehen: kein Tier und niemand anderes zu nah? */
  frei(x: number, z: number, luft: number, ich: Koerper | null = null, ohne: Koerper | null = null): boolean { return this.karte.frei(MENSCH, x, z, 0, this.andere(ich, x, z, 0.8, ohne), luft); }
  weg(a: Fussgaenger) { this.karte.weg(a.leib); a.leib.bahn = null; a.wartet = a.steht = a.stau = a.rueck = a.draengt = 0; }
  /** Er kommt nicht weiter und ist fast da, oder er wartet schon länger: Zeit für ein anderes Ziel? (höchstens einmal je Sekunde) */
  besetzt(a: Fussgaenger): boolean {
    if (a.wartet < a.umsehen || (a.laenge - a.s > 1.6 && a.wartet < 3)) return false;
    a.umsehen = a.wartet + 1;
    return true;
  }
  /** Er steht hier (schaut, zielt, hebt auf) */
  steht(a: Fussgaenger) { const l = a.leib; l.x = a.x; l.z = a.z; l.dir = a.blick; l.bahn = null; l.t = 0; this.karte.setze(l); a.platz = 9; a.schau = 0; a.wartet = a.steht = a.stau = a.rueck = a.draengt = 0; }

  /** Die anderen in der Nähe; ohne = das erlegte Reh, zu dem er will; tiere = nur Tiere (Leute drängen sich nach kurzem Warten aneinander vorbei) */
  private andere(ich: Koerper | null, x: number, z: number, weit: number, ohne: Koerper | null, tiere = false): Koerper[] {
    const l = this.karte.nachbarn(ich, x, z, weit, this.nah);
    for (let i = l.length - 1; i >= 0; i--) if (l[i] === ohne || (tiere && l[i].umriss === MENSCH)) l.splice(i, 1);
    return l;
  }
  /** Vorausschauen: So weit ist sein Weg frei. Dieses Stück meldet er an. */
  private voraus(a: Fussgaenger, u: Umgebung, ohne: Koerper | null): number {
    const g = this.g, K = this.karte, unter = this.andere(a.leib, a.x, a.z, WEIT + 0.6, ohne, a.wartet > 1.5), bisher = unter.map((o) => K.zu(MENSCH, a.x, a.z, 0, o)), wieder = unter.map(() => 0);
    const c: Gang = { weg: a.weg, laenge: a.laenge, s: a.s, tempo: 1, ox: a.ox, oz: a.oz }, p = [a.x, a.z, a.blick], b: Bahn = { p, x0: a.x, z0: a.z, x1: a.x, z1: a.z };
    const l = a.leib; l.x = a.x; l.z = a.z; l.dir = a.blick; l.t = 0; l.bahn = null; K.setze(l);
    if (!unter.length || a.draengt > 0) return 99; // weit und breit niemand: nichts zu prüfen, nichts anzumelden
    const luft = a.wartet > ENG ? 0 : VORBEI; let frei = 99;
    for (let i = 1, vx = a.x, vz = a.z; i * LAGE * 2 <= WEIT && c.s < a.laenge; i++) {
      c.s = Math.min(a.laenge, c.s + LAGE * 2);
      const [x, z] = wegPunkt(g, u, c, LAGE * 2);
      for (let j = 0; j < unter.length; j++) {
        if (i < wieder[j]) continue;
        const d = K.zu(MENSCH, x, z, 0, unter[j]);
        if (d < luft && d < bisher[j] - 1e-6) { frei = (i - 1) * LAGE * 2; break; }
        bisher[j] = d; wieder[j] = i + Math.floor((d - luft) / HUB);
      }
      if (frei < 99) break;
      p.push((vx + x) / 2, (vz + z) / 2, a.blick, x, z, a.blick); vx = x; vz = z; b.x0 = Math.min(b.x0, x); b.z0 = Math.min(b.z0, z); b.x1 = Math.max(b.x1, x); b.z1 = Math.max(b.z1, z);
    }
    if (p.length > 3) l.bahn = b;
    return frei;
  }

  /** Umweg um die Tiere herum zurück auf seinen Weg (oder ans Ziel). false = kein Durchkommen */
  private suche(a: Fussgaenger, u: Umgebung, ohne: Koerper | null): boolean {
    const g = this.g, K = this.karte, unter = this.andere(a.leib, a.x, a.z, WEIT + 2.2, ohne, a.wartet > 1.5), N = 56, x0 = a.x - (N / 2 + 0.5) * ZELLE, z0 = a.z - (N / 2 + 0.5) * ZELLE;
    const jetzt = unter.map((o) => K.zu(MENSCH, a.x, a.z, 0, o)), ziel = a.weg[a.weg.length - 1], luft = a.wartet > ENG ? 0.02 : LUFT;
    const zu = (x: number, z: number): boolean => {
      for (const [i, j] of [[0.12, 0.12], [-0.12, 0.12], [0.12, -0.12], [-0.12, -0.12]]) { const kx = Math.floor(x + i), kz = Math.floor(z + j); if (!g.inMap(kx, kz) || !begehbar(g, g.idx(kx, kz))) return true; }
      // Abstand zu Stämmen, nur am Anfang und am Ziel weniger (der Holzfäller steht dicht an seinem Baum)
      const los = Math.hypot(x - a.x, z - a.z), stamm = Math.min(0.2, Math.max(0.12, Math.min(los, Math.hypot(x - ziel[0], z - ziel[1])))), kx = Math.floor(x), kz = Math.floor(z);
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(kx + i, kz + j)) for (const s of u.staemme(g.idx(kx + i, kz + j))) if (Math.hypot(s.x - x, s.z - z) < stamm) return true;
      // wer schon dicht neben einem Tier steht, darf sich davon entfernen
      for (let j = 0; j < unter.length; j++) if (K.zu(MENSCH, x, z, 0, unter[j]) < (los < 0.4 ? Math.min(luft, jetzt[j] - 0.005) : luft)) return true;
      return false;
    };
    const merk = new Map<number, boolean>(), mx = (k: number) => x0 + ((k % N) + 0.5) * ZELLE, mz = (k: number) => z0 + (((k / N) | 0) + 0.5) * ZELLE;
    let ex = 0, ez = 0; // dort will er wieder auf seinen Weg; weiter als „bis“ darf der Umweg nicht werden
    const bis = a.platz + (a.wartet > 2 ? 4 : 1.4) + 0.6;
    const gesperrt = (k: number) => { let v = merk.get(k); if (v === undefined) { const x = mx(k), z = mz(k); merk.set(k, (v = k !== start && (Math.hypot(x - a.x, z - a.z) + Math.hypot(x - ex, z - ez) > bis || zu(x, z)))); } return v; };
    const start = (N / 2) * N + N / 2;
    // Wo kommt er wieder auf seinen Weg? Der erste freie Punkt hinter der engen Stelle
    let s = 0, naechst = Math.min(a.laenge - a.s, a.platz + 0.35) + a.s;
    for (let i = 1; i < a.weg.length; i++) {
      const [px, pz] = a.weg[i - 1], [qx, qz] = a.weg[i], l = Math.hypot(qx - px, qz - pz), ende = i === a.weg.length - 1;
      for (; naechst <= s + l + 1e-6 || (ende && naechst < s + l + 0.3); naechst += 0.3) {
        const w = l > 0 ? Math.min(1, Math.max(0, (naechst - s) / l)) : 1, x = px + (qx - px) * w, z = pz + (qz - pz) * w, zx = Math.floor((x - x0) / ZELLE), zz = Math.floor((z - z0) / ZELLE);
        if (zx < 0 || zz < 0 || zx >= N || zz >= N) return false;
        if (zu(x, z)) continue;
        ex = x; ez = z;
        const f = findLandPath(N, (k) => (gesperrt(k) ? Infinity : 1), N / 2, N / 2, zx, zz, 1500);
        if (!f) return false;
        const punkte: [number, number][] = f.map(([cx, cz]) => [x0 + cx * ZELLE, z0 + cz * ZELLE]), e = punkte[punkte.length - 1] ?? [a.x, a.z];
        if (Math.hypot(e[0] - x, e[1] - z) > ZELLE * 1.5) return false; // nur ein Stück gefunden
        if (punkte.length) punkte[punkte.length - 1] = [x, z]; else punkte.push([x, z]);
        // gerade ziehen
        const gerade = (p: [number, number], q: [number, number]) => { const d = Math.hypot(q[0] - p[0], q[1] - p[1]), n = Math.ceil(d / 0.06); for (let j = 1; j < n; j++) if (gesperrt(Math.floor((p[1] + ((q[1] - p[1]) * j) / n - z0) / ZELLE) * N + Math.floor((p[0] + ((q[0] - p[0]) * j) / n - x0) / ZELLE))) return false; return true; };
        const alle: [number, number][] = [[a.x, a.z], ...punkte], neu: [number, number][] = [alle[0]];
        for (let j = 0; j < alle.length - 1;) { let m = Math.min(alle.length - 1, j + 24); while (m > j + 1 && !gerade(alle[j], alle[m])) m = m - j > 6 ? m - 2 : m - 1; neu.push(alle[m]); j = m; }
        if (w < 1) neu.push([qx, qz]);
        neu.push(...a.weg.slice(i + 1));
        // lieber kurz warten (das Tier macht Platz) als weit außen herum
        const lang = weglaenge(neu);
        if (lang > a.laenge - a.s + (a.wartet > 2 ? 6 : 1.2)) return false;
        a.weg = neu; a.laenge = lang; a.s = 0; a.ox = a.oz = 0;
        return true;
      }
      s += l;
    }
    return false;
  }

  /** Felder voller Tiere, wenn er schon länger nicht durchkommt (enger Gang voller Schweine) */
  voll(a: Fussgaenger, ohne: Koerper | null = null): Set<number> | undefined {
    if (a.wartet < 3) return undefined;
    const g = this.g, zu = new Set(this.andere(a.leib, a.x, a.z, 2, ohne).map((o) => g.idx(Math.floor(o.x), Math.floor(o.z))));
    zu.delete(g.idx(Math.floor(a.x), Math.floor(a.z)));
    return zu;
  }
  /** Dann ein ganz anderer Weg zum selben Ziel, der diese Felder meidet */
  private andersherum(a: Fussgaenger, ohne: Koerper | null): boolean {
    const g = this.g, zu = this.voll(a, ohne), e = a.weg[a.weg.length - 1];
    zu?.delete(g.idx(Math.floor(e[0]), Math.floor(e[1])));
    const w = zu && fussweg(g, a.x, a.z, e[0], e[1], zu);
    if (!w || weglaenge(w) > a.laenge - a.s + 12) return false;
    a.weg = w; a.laenge = weglaenge(w); a.s = 0; a.ox = a.oz = 0;
    return true;
  }

  /** Die Tiere ringsum bitten, seinen Weg freizugeben */
  private bitte(a: Fussgaenger, u: Umgebung, ohne: Koerper | null) {
    const c: Gang = { weg: a.weg, laenge: a.laenge, s: a.s, tempo: 1, ox: a.ox, oz: a.oz }, punkte = [a.x, a.z];
    for (let i = 0; i < 9 && c.s < a.laenge; i++) { c.s = Math.min(a.laenge, c.s + 0.12); const [x, z] = wegPunkt(this.g, u, c, 0.12); punkte.push(x, z); }
    for (const o of this.andere(a.leib, a.x, a.z, 1.1, ohne, true)) o.stoert = { wer: a.leib, punkte, lang: a.steht > 1.2 };
  }
  /** Er tritt ein Stück zurück oder zur Seite, damit das Tier Platz zum Umdrehen hat, und geht von dort aus neu los */
  private trittZurueck(a: Fussgaenger, u: Umgebung, ohne: Koerper | null): boolean {
    const g = this.g, K = this.karte, unter = this.andere(a.leib, a.x, a.z, 2, ohne), jetzt = unter.map((o) => K.zu(MENSCH, a.x, a.z, 0, o)), ziel = a.weg[a.weg.length - 1];
    let best: [number, number] | null = null, bv = 0;
    for (let i = 0; i < 36; i++) {
      const w = (i % 12) * (Math.PI / 6), l = 0.4 + ((i / 12) | 0) * 0.35, x = a.x + Math.sin(w) * l, z = a.z + Math.cos(w) * l;
      if (!streckeFrei(g, a.x, a.z, x, z)) continue;
      let nah = 9, ok = true;
      for (let s = 0.08; s <= l + 0.04 && ok; s += 0.08) {
        const px = a.x + Math.sin(w) * Math.min(s, l), pz = a.z + Math.cos(w) * Math.min(s, l), kx = Math.floor(px), kz = Math.floor(pz);
        nah = 9;
        for (let j = 0; j < unter.length; j++) { const d = K.zu(MENSCH, px, pz, 0, unter[j]); if (d < 0.02 && d < jetzt[j] - 0.002) ok = false; nah = Math.min(nah, d); }
        for (let j = -1; j <= 1; j++) for (let q = -1; q <= 1; q++) if (g.inMap(kx + q, kz + j)) for (const t of u.staemme(g.idx(kx + q, kz + j))) if (Math.hypot(t.x - px, t.z - pz) < Math.min(0.14, Math.hypot(t.x - a.x, t.z - a.z))) ok = false;
      }
      // weit weg von den Tieren, lieber nicht von seinem Ziel weg
      const v = Math.min(nah, 0.45) - l * 0.12 - (Math.hypot(x - ziel[0], z - ziel[1]) - Math.hypot(a.x - ziel[0], a.z - ziel[1])) * 0.05;
      if (ok && nah >= VORBEI && v > bv) { bv = v; best = [x, z]; }
    }
    const w = best && fussweg(g, best[0], best[1], ziel[0], ziel[1]);
    if (!best || !w) return false;
    a.weg = [[a.x, a.z], ...w]; a.laenge = weglaenge(a.weg); a.s = 0; a.ox = a.oz = 0; a.rueck = Math.hypot(best[0] - a.x, best[1] - a.z);
    return true;
  }

  /**
   * Ein Stück weitergehen, höchstens weit Felder. Steht ihm etwas im Weg, geht er rechtzeitig darum herum; geht das nicht, bleibt
   * er stehen, und das Tier davor macht Platz; notfalls tritt er zurück. Kommt er im Ganzen GEDULD Sekunden lang nicht voran, geht
   * er einfach weiter. Ergebnis: so weit ist er gegangen.
   */
  geh(a: Fussgaenger, u: Umgebung, weit: number, dt: number, ohne: Koerper | null = null): number {
    if (dt <= 0) return 0;
    if ((a.schau -= dt) <= 0) { a.schau = 0.2; a.platz = this.voraus(a, u, ohne); }
    a.neu -= dt; a.tritt -= this.echt;
    if (a.platz < NAH && a.neu <= 0) {
      a.neu = 0.4;
      // (tritt er gerade zurück, dann erst einmal bis dorthin)
      if (a.rueck <= 0 && (this.suche(a, u, ohne) || this.andersherum(a, ohne))) a.platz = this.voraus(a, u, ohne);
    }
    const s = Math.min(weit, a.platz, a.laenge - a.s);
    if (s < Math.min(weit, a.laenge - a.s) * 0.2) {
      a.wartet += dt; a.steht += this.echt; a.stau += this.echt; a.rueck = 0;
      if (a.neu === 0.4 && a.steht > 0.3) this.bitte(a, u, ohne);
      if (a.steht > ZURUECK && a.tritt <= 0) { a.tritt = 1; if (this.trittZurueck(a, u, ohne)) { a.tritt = 4; a.schau = 0; } }
      if (a.stau > GEDULD) { a.draengt = 1; a.stau = 0; a.schau = 0; }
    } else { a.wartet = a.steht = 0; a.umsehen = 1; if (a.rueck <= 0) a.stau = Math.max(0, a.stau - s * 4); }
    a.s += s; a.platz -= s; a.rueck -= s; a.draengt -= s;
    if (s < weit) a.tempo = s / dt;
    const [x, z] = wegPunkt(this.g, u, a, dt);
    if (Math.hypot(x - a.x, z - a.z) > 1e-4) a.blick = Math.atan2(x - a.x, z - a.z);
    a.x = x; a.z = z;
    const l = a.leib; l.x = x; l.z = z; l.dir = a.blick; l.t += (s / LAGE) * 0.05; this.karte.setze(l);
    return s;
  }
}
