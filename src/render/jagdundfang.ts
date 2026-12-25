// Jagd und Fischfang: Rudel am Waldrand (äsen, ziehen weiter, fliehen), Jäger (pirschen sich an, schießen, tragen das Reh heim) und
// Fischer (rudern hinaus, werfen das Netz, holen es ein, rudern mit dem Fang zurück).
// Das Spiel rechnet mit Zahlen (Wildbestand, Fischbestand, Arbeitszeit); hier sieht man, wie es dazu kommt. Ein Arbeitsgang im
// Spiel dauert oft nur Sekunden, eine Jagd in echt länger – deshalb laufen diese Bilder in ihrem eigenen, natürlichen Takt und
// ruhen nur, wenn der Betrieb ruht.
import { BUILDINGS } from '../data';
import { Building, Game } from '../game';
import { T } from '../world';
import { BERUFE, TIERE } from './figuren';
import type { Figur, FigurenEbene } from './figuren';
import { fussweg, haustuer, heimweg, LEER, streckeFrei, trocken, weglaenge, winkel, zufall } from './figurenleben';
import type { Umgebung } from './figurenleben';
import { luft, STEHT, Tierplatz, umriss, VORBEI } from './tierplatz';
import type { Koerper } from './tierplatz';
import { fussgaenger, Umweg } from './umweg';
import type { Fussgaenger } from './umweg';

// ---------- Wild ----------

export interface Wild extends Koerper {
  art: string; key: number; groesse: number; v: number;
  /** tot = liegt erlegt da, bis der Jäger es holt */
  tun: 'aesen' | 'stehen' | 'gehen' | 'fliehen' | 'tot' | 'fort';
  dauer: number; zx: number; zz: number;
  /** Ein Jäger hat es im Blick: Es bleibt in der Nähe und äst weiter */
  gejagt: boolean;
  /** Zeit bis zur nächsten Wahl der Richtung (beim Fliehen) und gewählte Richtung */
  neuT: number; soll: number; zw?: number;
}
interface Rudel { x: number; z: number; tiere: Wild[]; bild: number; nach: number; wacht: number; nr: number }
/** Halbmesser um die Mitte, in dem ein Rudel äst */
const REVIER = 2.4;

export class WildLeben {
  private rudel = new Map<number, Rudel>();
  private bild = 0;
  private wuerfel = 7;
  umgebung: Umgebung = LEER;
  /** karte = gemeinsame Karte aller Tiere (auch der Weidetiere) */
  constructor(private g: Game, private e: FigurenEbene, readonly karte = new Tierplatz()) {}
  setGame(g: Game) { this.g = g; this.rudel.clear(); this.karte.leeren(); }
  beginn() { this.bild++; }
  ende() { if (this.bild % 120 === 0) for (const [k, r] of this.rudel) if (r.bild < this.bild - 60) { this.vergiss(r); this.rudel.delete(k); } }
  private vergiss(r: Rudel) { for (const t of r.tiere) this.karte.weg(t); }
  /** alle Tiere, die gerade zu sehen sind (für Jäger und Tests) */
  *alle(): Generator<Wild> { for (const r of this.rudel.values()) if (r.bild >= this.bild - 1) yield* r.tiere; }
  private rnd() { this.wuerfel = (this.wuerfel + 1) % 1e6; return zufall(this.wuerfel); }

  /** Platz für ein Tier: kein Wasser, Berg, Weg, Gebäude oder Acker, Abstand zu Baumstämmen */
  frei(x: number, z: number, stamm = 0.2, rand = 0.16): boolean {
    const g = this.g;
    for (const [i, j] of [[rand, rand], [-rand, rand], [rand, -rand], [-rand, -rand]]) {
      const kx = Math.floor(x + i), kz = Math.floor(z + j);
      if (!g.inMap(kx, kz)) return false;
      const k = g.idx(kx, kz);
      if (g.tiles[k] === T.Wasser || g.tiles[k] === T.Berg || g.occ[k] || g.roads[k] || g.feldVon[k]) return false;
    }
    if (stamm <= 0) return true;
    const kx = Math.floor(x), kz = Math.floor(z);
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(kx + i, kz + j)) for (const s of this.umgebung.staemme(g.idx(kx + i, kz + j))) if (Math.hypot(s.x - x, s.z - z) < stamm) return false;
    return true;
  }
  /** Wie weit ist es in dieser Richtung frei? */
  private sicht(t: Wild, w: number, weit: number, unter: Koerper[]): number {
    const s = Math.sin(w), c = Math.cos(w), u = t.umriss;
    for (let l = 0.14; l <= weit; l += 0.14) {
      const x = t.x + s * l, z = t.z + c * l;
      if (!this.frei(x, z, 0.17)) return l - 0.14;
      // andere Tiere: mit dem ganzen Körper vorbei
      for (const o of unter) if (luft(u, x, z, w, o.umriss, o.x, o.z, o.dir) < VORBEI + 0.03) return l - 0.14;
    }
    return weit;
  }
  private nah: Koerper[] = [];
  /** Richtung nahe der gewünschten, in der am meisten Platz ist */
  private richtung(t: Wild, wunsch: number, weit: number): number {
    const unter = this.karte.nachbarn(t, t.x, t.z, weit + 0.7, this.nah);
    let best = wunsch, bv = -1e9;
    for (const d of [0, 0.35, -0.35, 0.75, -0.75, 1.2, -1.2, 1.8, -1.8, 2.6, -2.6]) {
      const v = this.sicht(t, wunsch + d, weit, unter) / weit - Math.abs(d) * 0.28 - Math.abs(winkel(t.dir, wunsch + d)) * 0.05;
      if (v > bv) { bv = v; best = wunsch + d; }
    }
    return best;
  }
  /** Wie offen liegt diese Stelle? 0 = freie Wiese … 8 = mitten im dichten Wald (dort sähe man vor lauter Kronen kein Tier) */
  deckung(x: number, z: number): number {
    const g = this.g, kx = Math.floor(x), kz = Math.floor(z); let n = 0;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(kx + i, kz + j) && g.tiles[g.idx(kx + i, kz + j)] === T.Wald) n += i || j ? 1 : 2;
    return n;
  }
  /** Freier Platz im Revier. wald = im Wald; sonst der offenste von mehreren: Rehe treten zum Äsen auf Wiesen und Lichtungen heraus */
  private platz(r: Rudel, weit: number, wald = false): [number, number] | null {
    let best: [number, number] | null = null, bv = 1e9, gut = 0;
    const leute = this.g.units.filter((u) => u.ship === undefined && Math.abs(u.x - r.x) < weit + 2 && Math.abs(u.y - r.z) < weit + 2);
    for (let v = 0; v < 40 && gut < 6; v++) {
      const w = this.rnd() * 6.283, l = Math.sqrt(this.rnd()) * weit, x = r.x + Math.sin(w) * l, z = r.z + Math.cos(w) * l;
      if (!this.frei(x, z, 0.3, 0.24) || (wald && this.g.tiles[this.g.idx(Math.floor(x), Math.floor(z))] !== T.Wald)) continue;
      if (!trocken(this.e, x, z)) continue;
      if (leute.some((u) => Math.hypot(u.x - x, u.y - z) < 1.6)) continue;
      if (!this.karte.frei(RUND, x, z, 0, this.karte.nachbarn(null, x, z, 1.1, this.nah), STEHT)) continue;
      if (wald) return [x, z];
      const d = this.deckung(x, z) + this.rnd() * 1.5; gut++;
      if (d < bv) { bv = d; best = [x, z]; }
    }
    return best;
  }
  private neu(r: Rudel, k: number, p: [number, number]): Wild {
    const i = r.nr++, art = TIERE.deer[i % 3 === 0 ? 0 : 1], key = k * 32 + (i % 32), groesse = 0.94 + zufall(key + 3.3) * 0.12;
    const w: Wild = { art, key, groesse, umriss: umriss(art, groesse), bahn: null, x: p[0], z: p[1], dir: this.rnd() * 6.283, v: 0, tun: 'aesen', t: 0, dauer: 4 + this.rnd() * 14, zx: 0, zz: 0, gejagt: false, neuT: 0, soll: 0 };
    if (this.rnd() < 0.3) w.tun = 'stehen';
    r.tiere.push(w); this.karte.setze(w);
    return w;
  }

  /** Rudel um (x, z) zeigen; bestand 0..1 = Wildbestand dort. false = Modelle fehlen noch */
  zeige(k: number, x: number, z: number, bestand: number): boolean {
    const E = this.e;
    if (!E.bereit(...TIERE.deer)) return false;
    const soll = bestand >= 0.7 ? 3 : bestand >= 0.4 ? 2 : bestand >= 0.15 ? 1 : 0;
    let r = this.rudel.get(k);
    if (!r || r.bild < this.bild - 60) {
      if (r) this.vergiss(r);
      this.rudel.set(k, (r = { x, z, tiere: [], bild: 0, nach: 0, wacht: this.rnd(), nr: 0 }));
      this.wuerfel = (k * 31) % 1e6;
      // Mitte des Reviers: die offenste Stelle in der Nähe (Lichtung, Waldrand)
      let bv = this.deckung(x, z) * 0.7;
      for (let w = 0; w < 24; w++) {
        const l = 1.2 + (w % 3) * 1.2, mx = x + Math.sin(w * 0.785) * l, mz = z + Math.cos(w * 0.785) * l;
        if (!this.frei(mx, mz, 0.2, 0.3)) continue;
        const v = this.deckung(mx, mz) * 0.7 + l * 0.35;
        if (v < bv) { bv = v; r.x = mx; r.z = mz; }
      }
      for (let i = 0; i < soll; i++) { const p = this.platz(r, REVIER); if (!p) break; this.neu(r, k, p); }
    }
    r.bild = this.bild;
    // erlegte Tiere ersetzt der Wald nach einer Weile: ein neues tritt zwischen den Bäumen hervor
    if (r.tiere.some((t) => t.tun === 'fort')) r.tiere = r.tiere.filter((t) => { if (t.tun === 'fort') this.karte.weg(t); return t.tun !== 'fort'; });
    if (r.tiere.length < soll) { if ((r.nach += E.dt) > 40) { const p = this.platz(r, REVIER + 1.6, true); r.nach = 0; if (p) { const t = this.neu(r, k, p); this.gehe(r, t); } } } else r.nach = 0;
    // Soldaten in der Nähe schrecken das Rudel auf (stehende nur, wenn sie fast daneben stehen)
    if ((r.wacht -= E.dt) < 0) {
      r.wacht = 0.4;
      for (const u of this.g.units) if (u.ship === undefined && Math.abs(u.x - r.x) < 6 && Math.abs(u.y - r.z) < 6) this.schreck(u.x, u.y, u.path.length ? 2.2 : 1.3, r);
    }
    for (const t of r.tiere) {
      const f = E.figur(t.art, t.key);
      if (!f) continue;
      f.variante(zufall(t.key + 0.5));
      f.groesse = t.groesse;
      if (E.dt > 0) this.schritt(r, t, f);
      f.ort(t.x, t.z, t.dir);
      if (t.tun === 'gehen' || t.tun === 'fliehen') f.geht('gehen', 'fliehen');
      else if (t.tun === 'tot') f.tut('fallen', t.t, 0.12);
      else f.tut(t.tun, undefined, 0.45);
    }
    return true;
  }

  /** Alle Tiere im Umkreis fliehen von diesem Ort weg */
  schreck(x: number, z: number, weit: number, nur?: Rudel) {
    for (const r of nur ? [nur] : this.rudel.values()) for (const t of r.tiere) {
      if (t.tun === 'tot' || t.tun === 'fort' || t.tun === 'fliehen' || Math.hypot(t.x - x, t.z - z) > weit) continue;
      t.tun = 'fliehen'; t.t = 0; t.dauer = 2.2 + this.rnd() * 1.4; t.soll = Math.atan2(t.x - x, t.z - z) + (this.rnd() - 0.5) * 0.7; t.neuT = 0; t.gejagt = false;
    }
  }
  /** Schuss des Jägers: Das Tier fällt, die anderen fliehen */
  erlegt(t: Wild, x: number, z: number) { t.tun = 'tot'; t.t = 0; t.v = 0; t.umriss = { ...t.umriss, dick: 0.14 }; /* liegt auf der Seite */ this.schreck(x, z, 6); }

  private gehe(r: Rudel, t: Wild) {
    for (let v = 0; v < 8; v++) {
      const p = this.platz(r, REVIER);
      if (!p || Math.hypot(p[0] - t.x, p[1] - t.z) < 0.5) continue;
      t.tun = 'gehen'; t.t = 0; t.dauer = 16; t.zx = p[0]; t.zz = p[1]; t.neuT = 0;
      return;
    }
    t.tun = 'stehen'; t.t = 0; t.dauer = 3;
  }
  private ruhe(t: Wild) { t.tun = this.rnd() < 0.72 ? 'aesen' : 'stehen'; t.t = 0; t.dauer = t.tun === 'aesen' ? 8 + this.rnd() * 14 : 3 + this.rnd() * 5; t.v = 0; }

  private schritt(r: Rudel, t: Wild, f: Figur) {
    const E = this.e, flucht = t.tun === 'fliehen' || t.tun === 'tot', dt = flucht ? E.dt : E.ruhig;
    if (dt <= 0) return;
    t.t += dt;
    if (t.tun === 'tot') { if (t.t > (t.gejagt ? 90 : 40)) t.tun = 'fort'; return; } // (der Jäger ist noch unterwegs dorthin)
    // inzwischen bebaut? Dann ist es längst weitergezogen
    if (!this.frei(t.x, t.z, 0, 0)) { const p = this.platz(r, REVIER + 1.5); if (!p) { t.tun = 'fort'; return; } [t.x, t.z] = p; this.karte.setze(t); f.neu = true; this.ruhe(t); return; }
    if (t.tun === 'gehen' || t.tun === 'fliehen') {
      const flieht = t.tun === 'fliehen', d = Math.hypot(t.zx - t.x, t.zz - t.z);
      if (!flieht && d < 0.15) { this.ruhe(t); return; }
      if ((t.neuT -= dt) <= 0) { t.neuT = flieht ? 0.12 : 0.3; const w = flieht ? t.soll : Math.atan2(t.zx - t.x, t.zz - t.z), n = this.richtung(t, w, flieht ? 1.4 : 0.7); t.zw = n; }
      const dreh = winkel(t.dir, t.zw ?? t.dir), m = (flieht ? 5.5 : 1.5) * dt;
      const dir = t.dir + Math.max(-m, Math.min(m, dreh));
      const natur = f.art.finde(flieht ? 'fliehen' : 'gehen')!, voll = (natur.weg / natur.dauer) * f.groesse * (flieht ? 0.95 : 1);
      const bremst = flieht ? Math.min(1, (t.dauer - t.t) / 0.5 + 0.25) : Math.min(1, d / 0.2 + 0.4);
      t.v += (voll * bremst * (Math.abs(dreh) > 1 ? 0.5 : 1) - t.v) * Math.min(1, dt * (flieht ? 5 : 4));
      const nx = t.x + Math.sin(dir) * t.v * dt, nz = t.z + Math.cos(dir) * t.v * dt;
      const unter = this.karte.nachbarn(t, nx, nz, 0.8, this.nah), rand = flieht ? 0 : VORBEI;
      if (this.karte.frei(t.umriss, nx, nz, dir, unter, rand, t)) {
        t.dir = dir;
        if (this.frei(nx, nz, 0.13, 0.1)) { t.x = nx; t.z = nz; this.karte.setze(t); } else { t.v *= 0.5; t.neuT = 0; if (!flieht && t.t > 1.5) { this.ruhe(t); return; } }
      } else { // ein anderes Tier steht im Weg: abbremsen und sich eine andere Richtung suchen, sonst stehen bleiben
        t.v = 0; t.neuT = 0;
        if (this.karte.frei(t.umriss, t.x, t.z, dir, unter, rand, t)) t.dir = dir; else if (!flieht) { t.tun = 'stehen'; t.t = 0; t.dauer = 1 + this.rnd() * 2; return; }
      }
      if (t.t > t.dauer) { if (flieht) { t.tun = 'stehen'; t.t = 0; t.dauer = 2.5 + this.rnd() * 3; t.v = 0; } else this.ruhe(t); }
      return;
    }
    if (t.stoert) { t.stoert = null; this.gehe(r, t); return; } // jemand will hier durch
    if (t.t < t.dauer || t.gejagt) return;
    if (t.tun === 'aesen' && f.bew?.name === 'aesen' && f.zeit / f.bew.dauer < 0.78) return; // erst den Kopf heben
    if (Math.hypot(t.x - r.x, t.z - r.z) > REVIER + 0.4 || this.rnd() < 0.55) this.gehe(r, t); else this.ruhe(t);
  }
}

/** Platz, den ein Tier in jeder Blickrichtung braucht */
const RUND = { hinten: 0, vorn: 0.001, dick: 0.29 };

// ---------- Jäger ----------

/** ruht der Betrieb? Er arbeitet, solange sich sein Fortschritt bewegt */
interface Takt { p: number; still: number; bild: number }
const betrieb = (b: Building, t: Takt, dt: number) => { const p = b.progress + (b.loaded ? 1000 : 0); if (p !== t.p) { t.p = p; t.still = 0; } else t.still += dt; return t.still < 4; };

interface Jaeger extends Fussgaenger, Takt {
  tun: 'heim' | 'hin' | 'spaehen' | 'schuss' | 'holen' | 'beute' | 'zurueck';
  t: number; pause: number;
  wild: Wild | null; traegt: boolean; fassung: number;
}

export class JaegerLeben {
  private leute = new Map<number, Jaeger>();
  private bild = 0;
  umgebung: Umgebung = LEER;
  schuss: (x: number, z: number) => void = () => {};
  private umweg: Umweg;
  /** Er steht auf derselben Platzkarte wie Wild und Weidetiere: Niemand geht durch den anderen hindurch */
  constructor(private g: Game, private e: FigurenEbene, private wild: WildLeben) { this.umweg = new Umweg(g, wild.karte); }
  setGame(g: Game) { this.g = g; this.umweg.setGame(g); this.leute.clear(); }
  beginn() { this.bild++; this.umweg.echt = this.e.ruhig; }
  ende() { if (this.bild % 120 === 0) for (const [id, a] of this.leute) if (a.bild < this.bild - 60) { this.vergiss(a); this.leute.delete(id); } }
  private vergiss(a: Jaeger) { if (a.wild) a.wild.gejagt = false; this.umweg.weg(a); }
  /** Er ist zu Hause: nicht mehr zu sehen, sein Platz ist frei */
  private drinnen(a: Jaeger) { a.tun = 'heim'; a.t = 0; this.umweg.weg(a); }
  /** Wo ist der Jäger dieser Hütte? (für Tests) */
  wo(id: number) { const a = this.leute.get(id); return a && { tun: a.tun, x: a.x, z: a.z, blick: a.blick, traegt: a.traegt, ziel: a.wild, wartet: a.wartet }; }

  private setzeWeg(a: Jaeger, w: [number, number][]) { a.weg = w; a.laenge = weglaenge(w); a.s = 0; a.ox = a.oz = 0; a.fassung = this.g.buildVersion; a.schau = a.neu = 0; }
  /** freie Schussbahn: kein Haus und kein Baumstamm dazwischen */
  private bahn(ax: number, az: number, bx: number, bz: number): boolean {
    if (!streckeFrei(this.g, ax, az, bx, bz, 0.05)) return false;
    const l = Math.hypot(bx - ax, bz - az), g = this.g;
    for (let s = 0.3; s < l - 0.2; s += 0.2) {
      const x = ax + ((bx - ax) * s) / l, z = az + ((bz - az) * s) / l, kx = Math.floor(x), kz = Math.floor(z);
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(kx + i, kz + j)) for (const t of this.umgebung.staemme(g.idx(kx + i, kz + j))) if (Math.hypot(t.x - x, t.z - z) < 0.12) return false;
    }
    return true;
  }
  /** Standplatz zum Schießen und Weg dorthin */
  private anpirschen(a: Jaeger, w: Wild): boolean {
    const v = Math.atan2(a.x - w.x, a.z - w.z);
    let best: [number, number][] | null = null, bv = 1e9;
    for (let i = 0; i < 16; i++) {
      const d = v + ((i % 2 ? 1 : -1) * Math.ceil(i / 2) * Math.PI) / 8, l = 1.9 + (i % 3) * 0.25, x = w.x + Math.sin(d) * l, z = w.z + Math.cos(d) * l;
      if (!this.wild.frei(x, z, 0.24, 0.12) || !this.umweg.frei(x, z, STEHT, a.leib) || !this.bahn(x, z, w.x, w.z)) continue;
      const offen = this.wild.deckung(x, z) * 0.5;
      if (offen + Math.hypot(a.x - x, a.z - z) >= bv) continue;
      const p = fussweg(this.g, a.x, a.z, x, z), l2 = p ? weglaenge(p) : 99;
      if (p && l2 < 14 && l2 + offen < bv) { bv = l2 + offen; best = p; }
    }
    if (best) this.setzeWeg(a, best);
    return best !== null;
  }
  /** Weg zum erlegten Reh: von seiner Seite aus, steht dort ein anderes Tier, von einer anderen */
  private zumReh(a: Jaeger, w: Wild): boolean {
    const v = Math.atan2(a.x - w.x, a.z - w.z);
    let p: [number, number][] | null = null;
    for (let i = 0; i < 12 && !p; i++) {
      const d = v + ((i % 2 ? 1 : -1) * Math.ceil(i / 2) * Math.PI) / 6, x = w.x + Math.sin(d) * 0.32, z = w.z + Math.cos(d) * 0.32;
      if (this.umweg.frei(x, z, STEHT, a.leib, w)) p = fussweg(this.g, a.x, a.z, x, z);
    }
    p ??= fussweg(this.g, a.x, a.z, w.x + Math.sin(v) * 0.32, w.z + Math.cos(v) * 0.32);
    if (p) this.setzeWeg(a, p);
    return p !== null;
  }
  private heim(a: Jaeger, b: Building) {
    const w = heimweg(this.g, this.umgebung, b, a.x, a.z, (x, z) => this.umweg.frei(x, z, VORBEI, a.leib), this.umweg.voll(a));
    if (a.wild) { a.wild.gejagt = false; a.wild = null; }
    if (!w) { this.drinnen(a); a.traegt = false; return; }
    this.setzeWeg(a, w); a.tun = 'zurueck'; a.t = 0;
  }
  /** nächstes Tier im Jagdgebiet, das noch kein anderer Jäger im Blick hat */
  private beute(b: Building, x: number, z: number): Wild | null {
    const R = BUILDINGS[b.type].work ?? 8; let best: Wild | null = null, bv = 1e9;
    for (const w of this.wild.alle()) {
      if (w.gejagt || (w.tun !== 'aesen' && w.tun !== 'stehen')) continue;
      const d = Math.hypot(w.x - x, w.z - z) + this.wild.deckung(w.x, w.z) * 0.4; // lieber eines, das im Freien steht
      if (d < bv && Math.hypot(w.x - x, w.z - z) > 2 && Math.hypot(w.x - b.x - 1, w.z - b.y - 1) < R + 1) { bv = d; best = w; }
    }
    return best;
  }

  zeige(b: Building): boolean {
    const E = this.e, g = this.g, A = E.art(BERUFE.wild.art);
    if (!A) return false;
    const dt = E.dt;
    let a = this.leute.get(b.id);
    if (a && a.bild < this.bild - 60) { this.vergiss(a); a = undefined; }
    if (!a) this.leute.set(b.id, (a = { ...fussgaenger(), tun: 'heim', t: 0, pause: 0.6 + zufall(b.id) * 2, wild: null, traegt: false, weg: [], laenge: 0, s: 0, tempo: 0.4, ox: 0, oz: 0, fassung: 0, p: -1, still: 0, bild: 0 }));
    const auf = betrieb(b, a, dt);
    a.bild = this.bild; a.t += dt;
    if (a.tun === 'heim') {
      if (!auf || a.t < a.pause || dt <= 0) return true;
      a.t = 0; a.pause = 2.5 + zufall(b.id + E.dt * 1e4) * 4; a.traegt = false;
      const m = BUILDINGS[b.type].size / 2, w = this.beute(b, b.x + m, b.y + m), tx = w?.x ?? ((b.target ?? 0) % g.size) + 0.5, tz = w?.z ?? (((b.target ?? 0) / g.size) | 0) + 0.5;
      const t = haustuer(g, this.umgebung, b, tx, tz, (x, z) => this.umweg.frei(x, z, VORBEI));
      if (!t || (!w && !(b.target! >= 0))) return true;
      [a.x, a.z] = t;
      if (w && this.anpirschen(a, w)) { w.gejagt = true; a.wild = w; }
      else { // kein Wild zu sehen: Rundgang zum Waldstück, in dem der Betrieb gerade jagt
        const p = fussweg(g, a.x, a.z, tx, tz);
        if (!p || weglaenge(p) > 14) return true;
        let bis = Math.max(0.5, weglaenge(p) - 0.6);
        // am Waldrand stehen bleiben und Ausschau halten, statt minutenlang unter den Baumkronen zu verschwinden
        for (let i = 1, s = 0; i < p.length; i++) {
          const [ax, az] = p[i - 1], [bx, bz] = p[i], l = Math.hypot(bx - ax, bz - az);
          for (let q = 0; q < l; q += 0.25) if (this.wild.deckung(ax + ((bx - ax) * q) / l, az + ((bz - az) * q) / l) > 3) { bis = Math.min(bis, Math.max(0.5, s + q)); i = p.length; break; }
          s += l;
        }
        this.setzeWeg(a, bisDort(p, bis));
      }
      a.tun = 'hin'; a.blick = Math.atan2(a.weg[1][0] - a.x, a.weg[1][1] - a.z); a.tempo = 0.3;
    }
    const f = E.figur(BERUFE.wild.art, b.id)!, geht = a.tun === 'hin' || a.tun === 'holen' || a.tun === 'zurueck';
    // es wurde gebaut: steht etwas im Weg, neu suchen, sonst heim
    if (geht && a.fassung !== g.buildVersion) {
      a.fassung = g.buildVersion;
      if (!a.weg.every((p, i) => !i || streckeFrei(g, a!.weg[i - 1][0], a!.weg[i - 1][1], p[0], p[1], 0.05))) { this.heim(a, b); if (a.tun === ('heim' as Jaeger['tun'])) return true; }
    }
    if (geht) {
      const w = a.wild, rest = a.laenge - a.s;
      // das Reh ist weg (geflohen, bebaut)? Dann in Ruhe umkehren
      if (a.tun === 'hin' && w && w.tun !== 'aesen' && w.tun !== 'stehen') { this.heim(a, b); f.ort(a.x, a.z, a.blick).geht('gehen'); return true; }
      if (a.tun === 'holen' && w?.tun === 'fort') { this.heim(a, b); f.ort(a.x, a.z, a.blick).geht('gehen'); return true; }
      const pirsch = a.tun === 'hin' && w !== null && rest < 1.5;
      const gang = pirsch ? 'pirschen' : a.traegt ? 'tragen' : 'gehen', n = A.finde(gang)!, soll = (n.weg / n.dauer) * (pirsch ? 1.15 : 1.35);
      if (dt > 0) a.tempo += (soll - a.tempo) * Math.min(1, dt * 3);
      const los = this.umweg.geh(a, this.umgebung, a.tempo * dt, dt, a.tun === 'holen' ? w : null);
      // Sein Ziel ist besetzt (ein Schwein steht am Standplatz, ein Schaf vor der Tür)? Dann ein anderes suchen
      if (this.umweg.besetzt(a)) {
        if (a.tun === 'zurueck') this.heim(a, b);
        else if (a.tun === 'hin' && !w) { a.tun = 'spaehen'; a.t = 0; }
        else if (a.tun === 'hin' && (a.wartet > 5 || !this.anpirschen(a, w!))) this.heim(a, b);
        else if (a.tun === 'holen' && w && Math.hypot(w.x - a.x, w.z - a.z) > 0.65) this.zumReh(a, w);
        else if (a.tun === 'holen') { a.tun = 'beute'; a.t = 0; } // nah genug, er bückt sich
      }
      if (geht && a.s >= a.laenge) {
        if (a.tun === 'hin') { a.tun = w ? 'schuss' : 'spaehen'; a.t = 0; }
        else if (a.tun === 'holen') { a.tun = 'beute'; a.t = 0; }
        else if (a.tun === 'zurueck') this.drinnen(a);
      }
      f.ort(a.x, a.z, a.blick);
      if (los <= 0 && a.wartet > 0.15) f.tut(a.traegt ? 'tragen' : 'stehen', undefined, 0.35); else f.geht(gang);
      return true;
    }
    this.umweg.steht(a);
    if (a.tun === 'schuss' && a.wild && a.wild.tun !== 'fort') { // sich dem Tier zuwenden, nicht herumspringen
      const d = winkel(a.blick, Math.atan2(a.wild.x - a.x, a.wild.z - a.z)), m = 5 * dt;
      a.blick += Math.max(-m, Math.min(m, d));
    }
    f.ort(a.x, a.z, a.blick);
    if (a.tun === 'spaehen') { f.tut('stehen', undefined, 0.35); if (a.t > 4) this.heim(a, b); return true; }
    if (a.tun === 'beute') { // aufnehmen: Das Reh liegt ihm danach über der Schulter
      f.tut('stehen', undefined, 0.3);
      if (a.t > 0.7) { if (a.wild) { a.wild.tun = 'fort'; this.wild.karte.weg(a.wild); } a.traegt = true; this.heim(a, b); }
      return true;
    }
    // zielen und schießen
    const k = A.finde('zielen_schiessen')!, w = a.wild;
    f.tut(k.name, Math.min(k.dauer * 0.96, a.t), 0.3);
    if (w && w.tun !== 'tot' && a.t >= k.treffer) {
      if (w.tun === 'fliehen') { a.wild = null; } else { this.wild.erlegt(w, a.x, a.z); }
      this.schuss(a.x, a.z);
    }
    if (a.t >= k.dauer * 0.96) {
      if (a.wild && this.zumReh(a, a.wild)) { a.tun = 'holen'; a.t = 0; a.tempo = 0.25; } else this.heim(a, b);
    }
    return true;
  }
}
/** den Weg nach dieser Länge enden lassen */
function bisDort(p: [number, number][], bis: number): [number, number][] {
  const aus: [number, number][] = [p[0]];
  for (let i = 1; i < p.length; i++) {
    const l = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
    if (l >= bis) { aus.push([p[i - 1][0] + ((p[i][0] - p[i - 1][0]) * bis) / l, p[i - 1][1] + ((p[i][1] - p[i - 1][1]) * bis) / l]); break; }
    aus.push(p[i]); bis -= l;
  }
  return aus;
}

// ---------- Fischer ----------

interface Kahn extends Takt {
  tun: 'warten' | 'raus' | 'fischen' | 'heim';
  /** Liegeplatz und Fangplatz */
  hx: number; hz: number; hd: number; zx: number; zz: number;
  x: number; z: number; dir: number; v: number;
  /** Takt der Riemen (0..1), Platz im Boot (0 = Ruderbank, 1 = zum Werfen) */
  ruder: number; platz: number;
  t: number; runde: number; fang: boolean; warf: boolean; fassung: number; nr: number;
}
/** so viel freies Wasser braucht das Boot rundum: mit ausgelegten Riemen bzw. nur der Rumpf */
const RIEMEN = 0.78, RUMPF = 0.5;

export class FischerLeben {
  private boote = new Map<number, Kahn | null>();
  private bild = 0;
  /** gezeichnete Boote (für den „Deckel“, der das Wasser im Boot verbirgt) */
  gezeigt: Figur[] = [];
  /** Welle an einem Ort: danach neigt sich das Boot */
  wellen: (x: number, z: number) => number = () => 0;
  /** Höhe der gezeichneten Wasserfläche: darauf schwimmt das Boot */
  wasserstand: (x: number, z: number) => number = () => 0;
  netz: (x: number, z: number) => void = () => {};
  constructor(private g: Game, private e: FigurenEbene) {}
  setGame(g: Game) { this.g = g; this.boote.clear(); }
  beginn() { this.bild++; this.gezeigt.length = 0; }
  ende() { if (this.bild % 120 === 0) for (const [id, a] of this.boote) if (!a || a.bild < this.bild - 60) this.boote.delete(id); }
  wo(id: number) { const a = this.boote.get(id); return a ? { tun: a.tun, x: a.x, z: a.z, dir: a.dir, v: a.v, fang: a.fang } : null; }

  /** nur Wasser im Umkreis? */
  wasser(x: number, z: number, r: number): boolean {
    const g = this.g;
    for (let i = -1; i < 12; i++) { const w = (i / 12) * 6.283, q = i < 0 ? 0 : r, kx = Math.floor(x + Math.sin(w) * q), kz = Math.floor(z + Math.cos(w) * q); if (!g.inMap(kx, kz) || g.tiles[g.idx(kx, kz)] !== T.Wasser || g.occ[g.idx(kx, kz)]) return false; }
    return true;
  }
  private strecke(ax: number, az: number, bx: number, bz: number, r: number): boolean {
    const l = Math.hypot(bx - ax, bz - az), n = Math.ceil(l / 0.25);
    for (let i = 0; i <= n; i++) if (!this.wasser(ax + ((bx - ax) * i) / Math.max(1, n), az + ((bz - az) * i) / Math.max(1, n), i / Math.max(1, n) * l < 0.8 ? Math.min(r, RUMPF + 0.12) : r)) return false;
    return true;
  }
  /** Liegeplatz: das nächste freie Wasser vor der Hütte */
  private liegeplatz(b: Building): Kahn | null {
    const s = BUILDINGS[b.type].size, cx = b.x + s / 2, cz = b.y + s / 2;
    for (const r of [RIEMEN, 0.62, RUMPF]) {
      let best: [number, number] | null = null, bv = 1e9;
      for (let j = -8; j <= 8; j++) for (let i = -8; i <= 8; i++) { const x = cx + i * 0.4, z = cz + j * 0.4, d = Math.hypot(x - cx, z - cz); if (d < bv && this.wasser(x, z, r)) { bv = d; best = [x, z]; } }
      if (best && bv < 3.2) return { tun: 'warten', hx: best[0], hz: best[1], hd: Math.atan2(best[0] - cx, best[1] - cz) + 1.35, zx: 0, zz: 0, x: best[0], z: best[1], dir: 0, v: 0, ruder: 0, platz: 1, t: 0, runde: 0, fang: false, warf: false, fassung: this.g.buildVersion, nr: b.id, p: -1, still: 0, bild: 0 };
    }
    return null;
  }
  /** Fangplatz: viel Fisch, freies Wasser, gerader Weg */
  private fangplatz(b: Building, a: Kahn): boolean {
    const g = this.g; let bv = -1e9;
    for (const k of g.workTiles(b.type, b.x, b.y)) {
      if (g.tiles[k] !== T.Wasser) continue;
      const x = (k % g.size) + 0.5, z = ((k / g.size) | 0) + 0.5, d = Math.hypot(x - a.x, z - a.z);
      if (d < 1.2) continue;
      const v = (g.fish[k] ?? 0) + zufall(k + a.nr * 7.1) * 0.7 - Math.abs(d - 2.2) * 0.25;
      if (v > bv && this.wasser(x, z, RIEMEN + 0.1) && this.strecke(a.x, a.z, x, z, RIEMEN)) { bv = v; a.zx = x; a.zz = z; }
    }
    return bv > -1e9;
  }

  zeige(b: Building): boolean {
    const E = this.e, B = BERUFE.fisch;
    if (!E.bereit(B.art, B.dazu)) return false;
    const dt = E.dt;
    let a = this.boote.get(b.id);
    if (a === undefined || (a && a.bild < this.bild - 60) || (a && a.fassung !== this.g.buildVersion && !this.wasser(a.x, a.z, RUMPF * 0.8))) {
      a = this.liegeplatz(b);
      if (a) {
        a.dir = a.hd; a.t = zufall(b.id) * 3;
        // kommt neu ins Bild: oft ist er schon draußen beim Fang
        if (b.loaded && zufall(b.id + 0.3) < 0.7 && this.fangplatz(b, a)) { a.dir = Math.atan2(a.zx - a.x, a.zz - a.z); a.x = a.zx; a.z = a.zz; a.tun = 'fischen'; a.t = 0; }
      }
      this.boote.set(b.id, a);
    }
    if (!a) return true; // kein Platz für ein Boot
    a.fassung = this.g.buildVersion;
    const auf = betrieb(b, a, dt);
    a.bild = this.bild; a.t += dt;
    const boot = E.figur(B.dazu, b.id)!, mann = E.figur(B.art, b.id)!, R = boot.art.finde('rudern')!;
    let tut: 'rudern' | 'stehen' | 'netz_werfen' | 'netz_einholen' = 'stehen', zeit: number | undefined;
    if (a.tun === 'warten') {
      if (a.t > 1.5) a.fang = false; // Fang ist ausgeladen
      if (auf && a.t > 4) { if (this.fangplatz(b, a)) { a.tun = 'raus'; a.t = 0; a.nr++; } else a.t = 0; }
    }
    if (a.tun === 'raus' || a.tun === 'heim') {
      const zx = a.tun === 'raus' ? a.zx : a.hx, zz = a.tun === 'raus' ? a.zz : a.hz, d = Math.hypot(zx - a.x, zz - a.z);
      if (a.platz > 0) a.platz = Math.max(0, a.platz - dt / 1.1); // erst auf die Ruderbank
      else {
        tut = 'rudern';
        const w = d > 0.05 ? winkel(a.dir, Math.atan2(zx - a.x, zz - a.z)) : 0, m = 0.75 * dt, q = Math.max(-m, Math.min(m, w * dt * 2.5));
        a.dir += q;
        const soll = Math.abs(w) > 0.5 ? 0 : 0.52 * Math.cos(w * 2) * Math.min(1, d / 0.7 + 0.12);
        a.v += (soll - a.v) * Math.min(1, dt * 1.6);
        a.x += Math.sin(a.dir) * a.v * dt; a.z += Math.cos(a.dir) * a.v * dt;
        a.ruder += (a.v * dt) / R.weg + (Math.abs(q) * 0.3) / R.weg; a.ruder -= Math.floor(a.ruder);
        zeit = a.ruder * R.dauer;
        if (d < 0.1 || (d < 0.4 && Math.abs(w) > 1)) { a.v = 0; a.t = 0; a.runde = 0; a.warf = false; if (a.tun === 'raus') a.tun = 'fischen'; else { a.tun = 'warten'; } }
      }
    } else a.v *= Math.exp(-dt * 1.5);
    if (a.tun === 'fischen' || a.tun === 'warten') {
      if (a.platz < 1) { a.platz = Math.min(1, a.platz + dt / 1.1); a.t = Math.min(a.t, 0); }
      else if (a.tun === 'fischen') {
        const W = mann.art.finde('netz_werfen')!, H = mann.art.finde('netz_einholen')!, P = 1.2;
        if (a.t < W.dauer) {
          tut = 'netz_werfen'; zeit = Math.min(a.t, W.dauer * 0.995);
          if (!a.warf && a.t >= W.treffer) { a.warf = true; const p = mann.neu ? null : mann.stelle(W.trefferpunkt ? [W.trefferpunkt[0] / mann.art.massstab, 0, W.trefferpunkt[2] / mann.art.massstab] : [0, 0, 1.2]); if (p) this.netz(p.x, p.z); }
        } else if (a.t < W.dauer + H.dauer) { tut = 'netz_einholen'; zeit = a.t - W.dauer; if (zeit > H.dauer * 0.9) a.fang = true; }
        else if (a.t > W.dauer + H.dauer + P) { a.t = 0; a.warf = false; if (++a.runde >= 3 || !auf) { a.tun = 'heim'; } }
      }
    }
    // auf den Wellen schaukeln: Höhe von der gezeichneten Wasserfläche (sonst läuft es voll oder schwebt), Neigung von der Welle
    const s = Math.sin(a.dir), c = Math.cos(a.dir), h = 0.35, M = boot.art.massstab;
    const bug = this.wellen(a.x + s * h, a.z + c * h), heck = this.wellen(a.x - s * h, a.z - c * h), li = this.wellen(a.x + c * h, a.z - s * h), re = this.wellen(a.x - c * h, a.z + s * h);
    const y = this.wasserstand(a.x, a.z) - (boot.art.meta.wasserlinie ?? 0.135) * M;
    boot.ort(a.x, a.z, a.dir, y, true).wiege(Math.atan2(heck - bug, h * 2) * 0.8, Math.atan2(li - re, h * 2) * 0.8);
    if (tut === 'rudern') boot.tut('rudern', zeit, 0.4); else boot.tut('treiben', undefined, 0.6);
    for (const l of ['netz', 'koerbe']) boot.teil(l, true);
    boot.teil('fische', a.fang);
    this.gezeigt.push(boot);
    // Fischer: auf der Ruderbank mit dem Rücken zum Bug, zum Fischen steht er mit dem Blick zur Seite
    const S = boot.art.meta.plaetze, r = S?.rudern ?? { versatz: [0, 0.078, 0.06], drehung: 180 }, q = S?.fischen ?? { versatz: [0, 0.078, 0.4], drehung: 90 }, u = a.platz * a.platz * (3 - 2 * a.platz);
    mann.an(boot, [r.versatz[0] + (q.versatz[0] - r.versatz[0]) * u, r.versatz[1] + (q.versatz[1] - r.versatz[1]) * u, r.versatz[2] + (q.versatz[2] - r.versatz[2]) * u], ((r.drehung + (q.drehung - r.drehung) * u) * Math.PI) / 180);
    mann.tut(tut, zeit, tut === 'rudern' || tut === 'stehen' ? 0.5 : 0.3);
    return true;
  }
}
