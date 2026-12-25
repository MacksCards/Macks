// Was Menschen und Tiere mit Skelett tun: Holzfäller (hinlaufen, hacken, Stamm heimtragen) und Weidetiere (grasen, laufen, liegen).
// Jäger mit Wild und Fischer mit Boot stehen in jagdundfang.ts.
// Alles folgt dem Spielzustand: Der letzte Axthieb sitzt genau in dem Augenblick, in dem der Baum im Spiel fällt.
// Niemand läuft durch Gebäude, Stände, Zäune oder Baumstämme.
import { BUILDINGS } from '../data';
import { Building, Game } from '../game';
import { findLandPath } from '../path';
import { T } from '../world';
import type { Bewegung, FigurenEbene, Figur } from './figuren';
import { HUB, luft, MENSCH, SCHRITT, STEHT, Tierplatz, umriss, VORBEI } from './tierplatz';
import type { Bahn, Koerper, Umriss, Vorbei } from './tierplatz';
import { fussgaenger, Umweg } from './umweg';
import type { Fussgaenger } from './umweg';

/** Dauer eines Rechenschritts des Spiels (s, wie in main.ts) */
const TICK = 0.25;
export const zufall = (n: number) => { const v = Math.sin(n * 91.3458 + 1.71) * 47453.5453; return v - Math.floor(v); };
/** kürzester Drehwinkel von a nach b */
export const winkel = (a: number, b: number) => { const d = b - a; return d - Math.round(d / (Math.PI * 2)) * Math.PI * 2; };

/** Was die Figuren über ihre Umgebung wissen müssen (kommt aus scene.ts) */
export interface Umgebung {
  /** Baumstämme auf diesem Feld (Mitte des Stamms) */
  staemme(k: number): readonly { x: number; z: number }[];
  /** Richtung, in die die Vorderseite (Tür) eines Gebäudes zeigt (0 = +z) */
  front(b: Building): number;
  /** aus welcher Richtung die Kamera schaut (dorthin stellt sich der Holzfäller, sonst verdeckt ihn der Baum) */
  kamera(): number;
}
export const LEER: Umgebung = { staemme: () => [], front: () => 0, kamera: () => Math.PI / 4 };

/** Darf man dieses Feld betreten? (Tore sind offen) */
export function begehbar(g: Game, k: number): boolean {
  const t = g.tiles[k];
  if (t === T.Wasser || t === T.Berg) return false;
  const o = g.occ[k];
  return !o || !!BUILDINGS[g.byId.get(o)?.type ?? 'weg'].gate;
}
/** Weit genug vom Wasser, dass keine Welle an die Füße läuft? (am Strand und an flachen Ufern) */
export function trocken(e: FigurenEbene, x: number, z: number): boolean {
  for (const [i, j] of [[0.22, 0], [-0.22, 0], [0, 0.22], [0, -0.22]]) if (e.boden(x + i, z + j) < TROCKEN) return false;
  return true;
}
/** Bodenhöhe, bis zu der die Wellen auflaufen */
const TROCKEN = 0.12;
/** gerade Strecke frei? (mit Abstand zu den Hauswänden); zu = Felder, die gerade auch gesperrt sind */
export function streckeFrei(g: Game, ax: number, az: number, bx: number, bz: number, rand = 0.14, zu?: ReadonlySet<number>): boolean {
  const l = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.ceil(l / 0.12));
  const qx = l ? (-(bz - az) / l) * rand : 0, qz = l ? ((bx - ax) / l) * rand : 0;
  for (let i = 0; i <= n; i++) {
    const x = ax + ((bx - ax) * i) / n, z = az + ((bz - az) * i) / n;
    for (const s of [-1, 1]) {
      const kx = Math.floor(x + qx * s), kz = Math.floor(z + qz * s);
      if (!g.inMap(kx, kz) || !begehbar(g, g.idx(kx, kz)) || zu?.has(g.idx(kx, kz))) return false;
    }
  }
  return true;
}
/** Fußweg um Gebäude herum: Knickpunkte von (ax, az) nach (bx, bz), null = kein Weg */
export function fussweg(g: Game, ax: number, az: number, bx: number, bz: number, zu?: ReadonlySet<number>): [number, number][] | null {
  if (streckeFrei(g, ax, az, bx, bz, 0.14, zu)) return [[ax, az], [bx, bz]];
  const p = findLandPath(g.size, (k) => (begehbar(g, k) && !zu?.has(k) ? (g.roads[k] ? 0.8 : 1) : Infinity), Math.floor(ax), Math.floor(az), Math.floor(bx), Math.floor(bz), 1500);
  if (!p) return null;
  const e = p.length ? p[p.length - 1] : [ax, az];
  if (Math.hypot(e[0] - bx, e[1] - bz) > 1.2) return null; // nur ein Stück gefunden
  const alle: [number, number][] = [[ax, az], ...p.slice(0, -1), [bx, bz]];
  // gerade ziehen: Knickpunkte weglassen, solange die Strecke frei bleibt
  const w: [number, number][] = [alle[0]];
  for (let i = 0; i < alle.length - 1;) {
    let j = alle.length - 1;
    while (j > i + 1 && !streckeFrei(g, alle[i][0], alle[i][1], alle[j][0], alle[j][1], 0.14, zu)) j--;
    w.push(alle[j]); i = j;
  }
  return w;
}

/** Wer einen Weg entlanggeht: Knickpunkte, Länge, gegangene Strecke, Tempo und seitlicher Bogen um Baumstämme (läuft weich nach) */
export interface Gang { weg: [number, number][]; laenge: number; s: number; tempo: number; ox: number; oz: number }
export const weglaenge = (w: [number, number][]) => { let l = 0; for (let i = 1; i < w.length; i++) l += Math.hypot(w[i][0] - w[i - 1][0], w[i][1] - w[i - 1][1]); return l; };
/** Haustür: freies Feld am Haus, möglichst vor der Vorderseite und nicht weit vom Ziel; platz = steht dort gerade niemand? */
export function haustuer(g: Game, u: Umgebung, b: Building, tx: number, tz: number, platz?: (x: number, z: number) => boolean): [number, number] | null {
  const n = BUILDINGS[b.type].size, cx = b.x + n / 2, cz = b.y + n / 2, f = u.front(b), fx = cx + Math.sin(f) * (n / 2 + 0.2), fz = cz + Math.cos(f) * (n / 2 + 0.2);
  let best: [number, number] | null = null, bv = 1e9;
  for (const [x, y] of g.ring(b)) {
    if (!g.inMap(x, y) || !begehbar(g, g.idx(x, y))) continue;
    const mx = x + 0.5, mz = y + 0.5, v = Math.hypot(mx - fx, mz - fz) + Math.hypot(mx - tx, mz - tz) * 0.3;
    if (v >= bv) continue;
    // nah an der Hauswand, nicht in der Feldmitte
    const hx = Math.max(b.x - 0.25, Math.min(b.x + n + 0.25, mx)), hz = Math.max(b.y - 0.25, Math.min(b.y + n + 0.25, mz));
    if (!platz || platz(hx, hz)) { bv = v; best = [hx, hz]; }
  }
  return best;
}
/**
 * Heimweg: zur nächsten Haustür; steht dort gerade ein Tier, zu einer anderen, wenn das kein weiter Umweg ist. zu = Felder voller
 * Tiere, durch die er nicht kommt: Dann geht er außen herum, zur Not zur Tür auf der anderen Seite.
 */
export function heimweg(g: Game, u: Umgebung, b: Building, x: number, z: number, platz: (x: number, z: number) => boolean, zu?: ReadonlySet<number>): [number, number][] | null {
  if (zu) { let w: [number, number][] | null = null; if (haustuer(g, u, b, x, z, (tx, tz) => { const p = platz(tx, tz) ? fussweg(g, x, z, tx, tz, zu) : null; if (p) w = p; return !!p; })) return w; }
  const t = haustuer(g, u, b, x, z), w = t && fussweg(g, x, z, t[0], t[1]);
  if (!t || platz(t[0], t[1])) return w;
  const t2 = haustuer(g, u, b, x, z, platz), w2 = t2 && fussweg(g, x, z, t2[0], t2[1]);
  return w2 && (!w || weglaenge(w2) < weglaenge(w) + 3) ? w2 : w;
}
/** Ort auf dem Weg; um Baumstämme macht er einen kleinen, weichen Bogen */
export function wegPunkt(g: Game, u: Umgebung, a: Gang, dt = 9): [number, number] {
  let s = a.s, x = a.weg[0][0], z = a.weg[0][1], rx = 0, rz = 1;
  for (let i = 1; i < a.weg.length; i++) {
    const [ax, az] = a.weg[i - 1], [bx, bz] = a.weg[i], l = Math.hypot(bx - ax, bz - az);
    if (l < 1e-6) continue;
    const w = Math.min(1, s / l);
    rx = (bx - ax) / l; rz = (bz - az) / l;
    x = ax + (bx - ax) * w; z = az + (bz - az) * w;
    if (s <= l) break;
    s -= l;
  }
  const kx = Math.floor(x), kz = Math.floor(z), R = 0.26;
  let quer = 0;
  for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
    if (!g.inMap(kx + i, kz + j)) continue;
    for (const t of u.staemme(g.idx(kx + i, kz + j))) {
      const dx = x - t.x, dz = z - t.z, laengs = dx * rx + dz * rz, seite = dx * rz - dz * rx; // seite > 0: rechts vorbei
      if (Math.abs(seite) >= R || Math.abs(laengs) >= R * 2) continue;
      const c = Math.cos((laengs / (R * 4)) * Math.PI), v = (seite < 0 ? -1 : 1) * (R - Math.abs(seite)) * c * c;
      if (Math.abs(v) > Math.abs(quer)) quer = v;
    }
  }
  // am Standplatz und an der Tür nicht ausweichen, sonst ruckt es beim Ankommen
  quer *= Math.min(1, Math.max(0, Math.min(a.s, a.laenge - a.s)) / 0.2);
  // nur so schnell zur Seite, wie er auch geht
  const vx = rz * quer - a.ox, vz = -rx * quer - a.oz, n = Math.min(1, (dt * a.tempo) / Math.max(1e-6, Math.hypot(vx, vz)));
  a.ox += vx * n; a.oz += vz * n;
  return [x + a.ox, z + a.oz];
}

interface Arbeiter extends Fussgaenger {
  /** heim = im Haus, hin = zum Baum, arbeit = hacken, nach = ausschwingen und dem Baum nachsehen, zurueck = mit der Last heim */
  tun: 'heim' | 'hin' | 'arbeit' | 'nach' | 'zurueck';
  ziel: number;
  /** Stamm und Standplatz samt Blickrichtung */
  px: number; pz: number; sx: number; sz: number; dir: number;
  /** Haustür, aus der er kam */
  tx: number; tz: number;
  t: number;
  /** Baustand, für den der Weg geprüft ist */
  fassung: number;
}
/** Leute eines Betriebs; rest = Zeit bis zum Fällen im letzten Bild, still = seit wann der Betrieb stillsteht */
interface Leute { liste: Arbeiter[]; bild: number; rest: number; still: number }

/** Holzfäller: holen den Baum, den ihr Betrieb gerade fällt */
export class ArbeiterLeben {
  private leute = new Map<number, Leute>();
  private bild = 0;
  umgebung: Umgebung = LEER;
  /** Axthieb trifft (Ort) */
  hieb: (x: number, z: number) => void = () => {};

  private umweg: Umweg;
  /** platz = gemeinsame Karte mit den Tieren: Schafe und Schweine laufen ihm nicht in den Weg, und er geht um sie herum */
  constructor(private g: Game, private e: FigurenEbene, platz = new Tierplatz()) { this.umweg = new Umweg(g, platz); }
  setGame(g: Game) { this.g = g; this.umweg.setGame(g); this.leute.clear(); }
  beginn() { this.bild++; this.umweg.echt = this.e.ruhig; }
  private vergiss(l: Leute) { for (const a of l.liste) this.umweg.weg(a); }
  /** Er ist im Haus: nicht mehr zu sehen, sein Platz ist frei */
  private drinnen(a: Arbeiter) { a.tun = 'heim'; a.t = 0; this.umweg.weg(a); }
  /** Leute von Betrieben vergessen, die es nicht mehr gibt oder die lange nicht im Bild waren */
  ende() { if (this.bild % 120 === 0) for (const [id, a] of this.leute) if (a.bild < this.bild - 60) { this.vergiss(a); this.leute.delete(id); } }
  /** Wo sind die Leute dieses Betriebs? (für Tests) */
  wo(id: number) { return (this.leute.get(id)?.liste ?? []).map((a) => ({ tun: a.tun, x: a.x, z: a.z, ziel: a.ziel, wartet: a.wartet })); }
  /** Fällt der Baum auf Feld k, weil hier jemand hackt: in welche Richtung? */
  fallRichtung(k: number): [number, number] | null {
    for (const l of this.leute.values()) for (const a of l.liste) if (a.ziel === k && (a.tun === 'arbeit' || a.tun === 'nach')) {
      // vom Arbeiter weg, aber möglichst nicht quer über seinen Heimweg
      const weg = Math.atan2(a.px - a.sx, a.pz - a.sz), heim = Math.atan2(a.tx - a.px, a.tz - a.pz), d = winkel(heim, weg);
      const w = weg + (d < 0 ? -1 : 1) * Math.max(0, Math.min(1.2, 1.7 - Math.abs(d)));
      return [Math.sin(w), Math.cos(w)];
    }
    return null;
  }

  /** Standplatz am Baum: dort, wo die Axt den Stamm trifft, möglichst frei von anderen Stämmen und dort, wo man ihn sieht */
  private platz(a: Arbeiter, hx: number, hz: number, vor: number, seite: number) {
    const g = this.g, zum = Math.atan2(hx - a.px, hz - a.pz), d = Math.hypot(vor, seite);
    let bv = -1e9;
    for (let i = 0; i < 12; i++) {
      const w = zum + ((i % 2 ? 1 : -1) * Math.ceil(i / 2) * Math.PI) / 6, x = a.px + Math.sin(w) * d, z = a.pz + Math.cos(w) * d;
      const kx = Math.floor(x), kz = Math.floor(z);
      if (!g.inMap(kx, kz) || !begehbar(g, g.idx(kx, kz))) continue;
      let eng = 0;
      for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) if (g.inMap(kx + k, kz + j)) for (const s of this.umgebung.staemme(g.idx(kx + k, kz + j))) eng = Math.max(eng, 0.45 - Math.hypot(s.x - x, s.z - z) + (s.x === a.px && s.z === a.pz ? -1 : 0));
      // lieber im Freien als im Dickicht (dort sieht man ihn auch)
      const v = -eng * 6 + Math.cos(w - this.umgebung.kamera()) * 1.2 + Math.cos(w - zum) * 0.3 - (g.tiles[g.idx(kx, kz)] === T.Wald ? 0.8 : 0);
      if (v > bv) { bv = v; a.sx = x; a.sz = z; a.dir = Math.atan2(a.px - x, a.pz - z) - Math.atan2(seite, vor); }
    }
    return bv > -1e9;
  }

  /** Baum auf Feld k als Ziel nehmen: Stamm, Standplatz und Weg von der Haustür dorthin */
  private nimm(w: Arbeiter, b: Building, k: number, takt: Bewegung | null): boolean {
    const g = this.g, n = BUILDINGS[b.type].size, st = this.umgebung.staemme(k)[0];
    w.px = st?.x ?? (k % g.size) + 0.5; w.pz = st?.z ?? ((k / g.size) | 0) + 0.5; w.ziel = k;
    const tp = takt?.trefferpunkt, tuer = haustuer(g, this.umgebung, b, w.px, w.pz), t = tuer ?? [b.x + n / 2, b.y + n / 2];
    // mit der Axt so weit weg, dass die Schneide den Stamm trifft
    if (!this.platz(w, t[0], t[1], (tp?.[2] ?? 0.3) + 0.045, tp?.[0] ?? 0)) return false;
    const platz = (x: number, z: number) => this.umweg.frei(x, z, VORBEI, w.leib);
    const weg = tuer && (platz(t[0], t[1]) ? fussweg(g, t[0], t[1], w.sx, w.sz) : heimweg(g, this.umgebung, b, w.sx, w.sz, platz)?.reverse());
    if (weg && !platz(...weg[0])) return false; // vor der Tür steht gerade ein Schaf: gleich noch einmal
    // führt kein Weg dorthin, ist er nur bei der Arbeit zu sehen
    this.setzeWeg(w, weg || [[w.sx, w.sz], [w.sx, w.sz]]);
    [w.tx, w.tz] = w.weg[0];
    return true;
  }
  private setzeWeg(w: Arbeiter, weg: [number, number][]) {
    w.weg = weg; w.laenge = weglaenge(weg); w.fassung = this.g.buildVersion; w.s = 0; w.ox = w.oz = 0; w.schau = w.neu = 0;
  }
  /** Kehrt: dieselbe Strecke zurück */
  private kehrt(a: Arbeiter) { const s = a.laenge - a.s, ox = a.ox, oz = a.oz; this.setzeWeg(a, [...a.weg].reverse()); a.s = s; a.ox = ox; a.oz = oz; }
  /** Weg nach Hause, zu einer Tür, vor der gerade niemand steht. false = keiner */
  private heimweg(a: Arbeiter, b: Building): boolean {
    const w = heimweg(this.g, this.umgebung, b, a.x, a.z, (x, z) => this.umweg.frei(x, z, VORBEI, a.leib), this.umweg.voll(a));
    if (w) this.setzeWeg(a, w);
    return !!w;
  }
  /** Es wurde gebaut, während er unterwegs ist: steht etwas im Weg, einen neuen suchen (sonst geht er heim, ohne durch Wände zu laufen) */
  private wegPruefen(a: Arbeiter, b: Building) {
    a.fassung = this.g.buildVersion;
    if (a.weg.every((p, i) => !i || streckeFrei(this.g, a.weg[i - 1][0], a.weg[i - 1][1], p[0], p[1], 0.05))) return;
    if (a.tun === 'zurueck') { if (!this.heimweg(a, b)) this.drinnen(a); return; }
    const w = fussweg(this.g, a.x, a.z, a.sx, a.sz);
    if (w) this.setzeWeg(a, w); else this.drinnen(a);
  }

  /**
   * Leute dieses Betriebs zeigen. false = Modell fehlt noch (alte Figur zeichnen). Ein Betrieb hat bis zu zwei Leute:
   * Trägt der eine noch seinen Stamm heim, geht der andere schon zum nächsten Baum – so muss niemand rennen.
   */
  zeige(b: Building, art: string): boolean {
    const E = this.e, g = this.g, A = E.art(art);
    if (!A) return false;
    const T0 = BUILDINGS[b.type].prod!.time, ziel = b.loaded && b.target !== undefined && b.target >= 0 ? b.target : -1;
    const p = g.ipProgress(b), takt = A.finde('hacken');
    // gezeigter Fortschritt in dem Augenblick, in dem der Baum fällt (das Spiel rechnet in Schritten, das Bild einen Schritt später)
    const rate = Math.max(0.05, g.fertility(b.type, b.x, b.y)), schritt = TICK * rate;
    const fall = (Math.ceil((T0 * 0.8) / schritt - 1e-6) - 1) * schritt, rest = (fall - p) / rate;
    const gehen = A.finde('gehen')!, natur = gehen.weg / gehen.dauer, dt = E.dt;
    let l = this.leute.get(b.id);
    const neu = !l || l.bild < this.bild - 2;
    if (l && neu) this.vergiss(l);
    if (!l || neu) this.leute.set(b.id, (l = { liste: [], bild: 0, rest, still: 0 }));
    l.bild = this.bild;
    if (dt > 0) l.still = Math.abs(rest - l.rest) > 1e-5 ? 0 : l.still + dt;
    const da = (): Arbeiter => { const a: Arbeiter = { ...fussgaenger(), tun: 'heim', ziel: -1, weg: [], laenge: 0, s: 0, px: 0, pz: 0, sx: 0, sz: 0, tx: 0, tz: 0, dir: 0, t: 9, tempo: natur, ox: 0, oz: 0, fassung: 0 }; l!.liste.push(a); return a; };
    if (ziel >= 0) {
      if (neu && p > T0 * 0.12) {
        // kommt neu ins Bild: dort einsetzen, wo er gerade sein müsste
        const a = da();
        if (this.nimm(a, b, ziel, takt)) {
          const ab = !!b.cut || rest <= 0, v = natur * 1.4;
          a.tun = ab ? 'zurueck' : (p / rate) * v >= a.laenge ? 'arbeit' : 'hin';
          a.s = a.tun === 'arbeit' ? a.laenge : a.tun === 'hin' ? (p / rate) * v : Math.max(0, a.laenge - Math.max(0, (p - fall) / rate - 1.2) * v);
          if (a.tun === 'arbeit') { a.x = a.sx; a.z = a.sz; } else [a.x, a.z] = wegPunkt(g, this.umgebung, a);
          a.blick = a.dir; a.t = 1;
          if (a.tun === 'zurueck') this.kehrt(a);
          if (!this.umweg.frei(a.x, a.z, 0, a.leib)) this.drinnen(a);
        }
      } else if (!b.cut && rest > 0.5 && l.still < 0.5 && !l.liste.some((a) => a.ziel === ziel && a.tun !== 'heim')) {
        // neuer Baum: Wer zu Hause ist, geht los
        const a = l.liste.find((w) => w.tun === 'heim' && w.t > 0.5) ?? (l.liste.length < 2 ? da() : undefined);
        if (a && this.nimm(a, b, ziel, takt)) { a.tun = 'hin'; a.s = 0; a.t = 0; a.tempo = natur; [a.x, a.z] = a.weg[0]; a.blick = Math.atan2(a.weg[1][0] - a.x, a.weg[1][1] - a.z); }
      }
    }
    l.liste.forEach((a, i) => {
      a.t += dt;
      if (a.tun === 'heim') return; // im Haus
      if ((a.tun === 'hin' || a.tun === 'zurueck') && a.fassung !== g.buildVersion) this.wegPruefen(a, b);
      const f = E.figur(art, b.id * 2 + i)!, meins = a.ziel === ziel && !b.cut;
      if (a.tun === 'hin' || a.tun === 'zurueck') {
        const hin = a.tun === 'hin';
        // so schnell, dass vor dem Fällen noch zwei Hiebe Zeit bleiben; heim geht es in Ruhe
        const soll = Math.max(natur * 1.15, Math.min(natur * 2.2, hin ? (a.laenge - a.s) / Math.max(0.3, rest - (takt?.dauer ?? 2) * 2) : a.laenge / (T0 + 2)));
        if (dt > 0) a.tempo += (soll - a.tempo) * Math.min(1, dt * 3);
        const los = this.umweg.geh(a, this.umgebung, a.tempo * dt, dt);
        // vor der Tür steht ein Schaf: durch eine andere
        if (!hin && this.umweg.besetzt(a)) this.heimweg(a, b);
        f.ort(a.x, a.z, a.blick);
        if (los <= 0 && a.wartet > 0.15) f.tut(hin ? 'stehen' : 'tragen', undefined, 0.35); else f.geht(hin ? 'gehen' : 'tragen');
        if (a.s >= a.laenge) { if (hin) { a.tun = 'arbeit'; a.t = 0; } else this.drinnen(a); }
        // Baum ist ohne ihn gefallen (Weg war zu weit): das letzte Stück spart er sich
        else if (hin && !meins) { a.tun = 'zurueck'; if (!this.heimweg(a, b)) this.drinnen(a); }
        return;
      }
      if (a.tun === 'arbeit' && !meins) {
        if (a.t > 0.25) this.hieb(a.px, a.pz);
        a.tun = 'nach'; a.t = 0;
      }
      // letztes Stückchen bis genau an den Stamm
      const n = Math.min(1, dt * 6);
      a.x += (a.sx - a.x) * n; a.z += (a.sz - a.z) * n;
      this.umweg.steht(a);
      f.ort(a.x, a.z, a.dir);
      a.blick = a.dir;
      const aus = takt ? takt.dauer - takt.treffer : 0;
      if (!takt) f.tut('stehen');
      else if (a.tun === 'arbeit') {
        if (l!.still > 0.4) f.tut('stehen');
        else {
          const z = takt.treffer - rest, D = takt.dauer;
          f.tut(takt.name, z - Math.floor(z / D) * D, 0.3);
          // Hieb hörbar machen, wenn die Schneide trifft
          if (dt > 0 && a.t > 0.25 && Math.ceil(l!.rest / D) !== Math.ceil(rest / D)) this.hieb(a.px, a.pz);
        }
      } else if (a.t < aus) f.tut(takt.name, takt.treffer + a.t, 0.15);
      else f.tut('stehen', undefined, 0.35);
      if (a.tun === 'nach' && a.t > aus + 0.35) { a.tun = 'zurueck'; a.t = 0; a.tempo = natur; if (a.laenge > 0 && !this.heimweg(a, b)) this.drinnen(a); }
    });
    l.rest = rest;
    return true;
  }
}

// ---------- Weidetiere ----------

/** Beim Gehen folgt es genau seiner Bahn: Sie ist beim Loslaufen fertig und bei allen Tieren angemeldet */
interface Tier extends Koerper {
  tun: 'grasen' | 'stehen' | 'gehen' | 'hinlegen' | 'ruhen' | 'aufstehen';
  dauer: number; samen: number; groesse: number;
  /** sucht gerade einen Weg: so viele Ziele hat es schon geprüft (0 = sucht nicht) */
  sucht: number;
  /** geht gerade rückwärts */
  rueck?: boolean;
}
interface Herde { fassung: number; felder: Set<number>; liste: number[]; tiere: Tier[]; bild: number }

/** Schafe und Schweine: grasen auf den Weiden rings um ihren Hof, laufen ein Stück weiter, legen sich hin */
export class WeideLeben {
  private herden = new Map<number, Herde>();
  private bild = 0;
  umgebung: Umgebung = LEER;
  /** platz = gemeinsame Karte aller Tiere (auch der anderen Höfe und des Wilds) */
  constructor(private g: Game, private e: FigurenEbene, private zahl = 6, private platz = new Tierplatz()) {}
  setGame(g: Game) { this.g = g; this.herden.clear(); this.platz.leeren(); }
  beginn() { this.bild++; }
  ende() { if (this.bild % 120 === 0) for (const [id, h] of this.herden) if (h.bild < this.bild - 60) { for (const t of h.tiere) this.platz.weg(t); this.herden.delete(id); } }
  /** alle Tiere eines Hofs (für Tests) */
  tiere(id: number): readonly Tier[] { return this.herden.get(id)?.tiere ?? []; }

  /**
   * Weidefelder, die vom Hof aus zusammenhängen (nicht jenseits eines Hauses oder Wegs, nah am Hof). Liegt der Hof im Wald oder
   * zwischen Häusern und reicht das nicht, kommen die nächsten Wiesen in seinem Arbeitsbereich dazu: Von ihnen lebt er ja.
   * hier = Felder, auf denen schon Tiere stehen: Solange dort nichts gebaut ist, bleibt ihre Wiese ihre Wiese.
   */
  private weiden(b: Building, hier: number[] = [], bisher: Set<number> = LEERE_WIESE): Set<number> {
    const g = this.g, n = BUILDINGS[b.type].size, cx = b.x + n / 2, cz = b.y + n / 2, weit = (k: number) => Math.hypot((k % g.size) + 0.5 - cx, ((k / g.size) | 0) + 0.5 - cz);
    const alle = g.workTiles(b.type, b.x, b.y).filter((k) => g.resOk('weide', k)), aus = new Set<number>();
    const dazu = (offen: number[], erlaubt: Set<number>, bis: number) => {
      for (const k of offen) aus.add(k);
      while (offen.length) {
        const k = offen.pop()!;
        for (const q of [k - 1, k + 1, k - g.size, k + g.size]) if (erlaubt.has(q) && !aus.has(q) && weit(q) < bis) { aus.add(q); offen.push(q); }
      }
    };
    const gras = new Set(alle.filter((k) => g.tiles[k] === T.Gras)), nah = n / 2 + 2.6;
    dazu(g.ring(b).filter(([x, y]) => g.inMap(x, y)).map(([x, y]) => g.idx(x, y)).filter((k) => gras.has(k) && weit(k) < nah), gras, nah);
    const alt = new Set(alle.filter((k) => bisher.has(k)));
    for (const k of hier) if (alt.has(k) && !aus.has(k)) dazu([k], alt, 1e9);
    // erst Gras, dann Strand; ein einzelnes Feld im Dickicht hilft niemandem
    for (const wiese of [gras, new Set(alle)]) {
      if (this.stehplaetze(aus) >= GENUG) break;
      for (const k of [...wiese].sort((p, q) => weit(p) - weit(q))) if (!aus.has(k)) { dazu([k], wiese, weit(k) + 2.6); if (this.stehplaetze(aus) >= GENUG) break; }
    }
    return aus;
  }
  /** Auf wie vielen dieser Felder kann ein Tier stehen? (gezählt bis GENUG) */
  private stehplaetze(felder: Set<number>): number {
    let n = 0;
    for (const k of felder) for (const [i, j] of MITTEN) if (this.frei(felder, (k % this.g.size) + i, ((k / this.g.size) | 0) + j)) { if (++n >= GENUG) return n; break; }
    return n;
  }

  /** Platz für ein Tier: mit Körperlänge Abstand zu Gebäuden, Wegen, Wasser und Baumstämmen */
  private frei(felder: Set<number>, x: number, z: number, r = 0.24): boolean {
    const g = this.g;
    for (const [i, j] of ECKEN) { const kx = Math.floor(x + i * r), kz = Math.floor(z + j * r); if (!g.inMap(kx, kz) || !felder.has(g.idx(kx, kz))) return false; }
    const kx = Math.floor(x), kz = Math.floor(z);
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (g.inMap(kx + i, kz + j)) for (const s of this.umgebung.staemme(g.idx(kx + i, kz + j))) if (Math.hypot(s.x - x, s.z - z) < 0.32) return false;
    return trocken(this.e, x, z);
  }
  private nah: Koerper[] = [];

  private wuerfel = 1;
  private rnd() { this.wuerfel = (this.wuerfel + 1) % 1e6; return zufall(this.wuerfel); }

  private ort(h: Herde): [number, number] | null {
    const N = this.g.size;
    for (let v = 0; v < 80 && h.liste.length; v++) {
      const k = h.liste[Math.floor(this.rnd() * h.liste.length)], x = (k % N) + this.rnd(), z = ((k / N) | 0) + this.rnd();
      if (!this.frei(h.felder, x, z)) continue;
      // auch zu den Tieren der Nachbarhöfe und zu Rehen; danach darf es in jede Richtung schauen
      if (this.platz.frei(RUND, x, z, 0, this.platz.nachbarn(null, x, z, 1, this.nah), STEHT)) return [x, z];
    }
    return null;
  }

  private neueHerde(b: Building, art: string): Herde {
    const h: Herde = { fassung: -1, felder: new Set(), liste: [], tiere: [], bild: 0 };
    this.herden.set(b.id, h);
    this.wuerfel = (b.id * 131) % 1e6;
    this.auffrischen(b, h, art);
    return h;
  }
  /** Tiere auf die Weide stellen */
  private fuellen(b: Building, h: Herde, art: string) {
    // teilen sich mehrere Höfe eine kleine Wiese, werden es weniger: Dicht an dicht käme niemand mehr hindurch
    const N = this.g.size, m = h.liste.length, da = m ? this.platz.nachbarn(null, b.x + 1.5, b.y + 1.5, 9).filter((o) => h.felder.has(Math.floor(o.z) * N + Math.floor(o.x))).length : 0;
    for (let i = 0; i < this.zahl && m && (i < 2 || da + i < m * 1.5); i++) {
      const o = this.ort(h);
      if (!o) break;
      const r = this.rnd(), samen = b.id * 16 + i, groesse = 0.92 + zufall(samen + 7.7) * 0.14;
      const t: Tier = { x: o[0], z: o[1], dir: this.rnd() * 6.283, tun: r < 0.6 ? 'grasen' : r < 0.8 ? 'ruhen' : 'stehen', t: this.rnd() * 6, dauer: 8 + this.rnd() * 14, samen, groesse, umriss: umriss(art, groesse), bahn: null, sucht: 0 };
      h.tiere.push(t); this.platz.setze(t);
    }
  }
  /** Es wurde gebaut oder abgerissen: Weide neu bestimmen; wer im Neubau stünde, zieht um */
  private auffrischen(b: Building, h: Herde, art: string) {
    h.fassung = this.g.buildVersion;
    const vorher = h.felder;
    h.felder = this.weiden(b, h.tiere.map((t) => this.g.idx(Math.floor(t.x), Math.floor(t.z))), h.felder); h.liste = [...h.felder];
    h.tiere = h.tiere.filter((t) => {
      const g = this.g, k = g.idx(Math.floor(t.x), Math.floor(t.z));
      // unter ihm ist Wald nachgewachsen: Es bleibt und geht zu Fuß hinaus (plane)
      // auch Kopf und Hinterteil dürfen nicht im Neubau stecken. Eine alte Wand (vorher schon keine Weide) zählt nicht: Wer dort steht, bleibt
      if ((h.felder.has(k) || g.tiles[k] === T.Wald && !g.occ[k] && !g.roads[k]) && !ECKEN.some(([i, j]) => { const q = g.idx(Math.floor(t.x + i * 0.15), Math.floor(t.z + j * 0.15)); return g.occ[q] && vorher.has(q); })) { if (t.bahn && !this.nochFrei(h, t)) this.setze(t, 'stehen', 1 + this.rnd() * 3); return true; } // (meist wurde ganz woanders gebaut)
      this.platz.weg(t);
      const o = this.ort(h); if (!o) return false;
      [t.x, t.z] = o; this.setze(t, 'grasen', t.dauer); this.platz.setze(t); return true;
    });
    if (!h.tiere.length) this.fuellen(b, h, art); // neuer Hof, oder jetzt ist wieder Platz
  }

  /** Ist der Rest seines Wegs noch frei? */
  private nochFrei(h: Herde, t: Tier): boolean {
    const p = t.bahn!.p;
    for (let i = Math.ceil(t.t / SCHRITT / 2) * 6; i < p.length; i += 6) if (!this.frei(h.felder, p[i], p[i + 1], 0.16)) return false;
    return true;
  }

  zeige(b: Building, art: string): boolean {
    const E = this.e, A = E.art(art);
    if (!A) return false;
    let h = this.herden.get(b.id);
    if (!h) h = this.neueHerde(b, art);
    if (h.fassung !== this.g.buildVersion) this.auffrischen(b, h, art);
    h.bild = this.bild;
    // Tiere leben immer im echten Takt: im Zeitraffer rennen sie nicht
    const dt = E.ruhig, gehen = A.finde('gehen')!, natur = gehen.weg / gehen.dauer;
    for (const t of h.tiere) {
      const f = E.figur(art, t.samen * 4 + (art === 'schaf' ? 0 : 1))!;
      f.variante(zufall(t.samen + 0.5));
      f.groesse = t.groesse;
      this.schritt(h, t, f, dt, natur);
      f.ort(t.x, t.z, t.dir);
      switch (t.tun) {
        case 'gehen': f.schreitet(t.rueck ? -1 : 1, 'gehen'); break;
        case 'hinlegen': case 'aufstehen': f.tut(t.tun, t.t, 0.3); break;
        default: f.tut(t.tun, undefined, 0.4);
      }
    }
    return true;
  }

  private schritt(h: Herde, t: Tier, f: Figur, dt: number, natur: number) {
    if (dt <= 0) return;
    t.t += dt;
    const A = f.art;
    if (t.tun === 'gehen') {
      const p = t.bahn!.p, n = p.length / 3 - 1, s = Math.min(n, t.t / SCHRITT), i = Math.min(n - 1, Math.floor(s)) * 3, w = s - i / 3;
      const x = p[i] + (p[i + 3] - p[i]) * w, z = p[i + 1] + (p[i + 4] - p[i + 1]) * w;
      if (!this.frei(h.felder, x, z, 0.16) && this.frei(h.felder, t.x, t.z, 0.16)) { this.ruhe(t, true); return; } // (ein Baum ist nachgewachsen)
      t.rueck = (x - t.x) * Math.sin(t.dir) + (z - t.z) * Math.cos(t.dir) < 0;
      t.x = x; t.z = z; t.dir = p[i + 2] + (p[i + 5] - p[i + 2]) * w;
      this.platz.setze(t);
      if (s >= n) this.ruhe(t, false, A.bew.has('wuehlen'));
      return;
    }
    if (t.tun === 'hinlegen') { if (t.t >= (A.bew.get('hinlegen')?.dauer ?? 0)) this.setze(t, 'ruhen', 14 + this.rnd() * 26); return; }
    if (t.tun === 'aufstehen') { if (t.t >= (A.bew.get('aufstehen')?.dauer ?? 0)) this.setze(t, 'stehen', 1 + this.rnd() * 3); return; }
    if (t.stoert && t.tun !== 'ruhen') { // jemand will vorbei: aus dem Weg gehen
      const v = t.stoert, b = this.weiche(h, t, natur, v); t.stoert = null;
      if (b) { this.setze(t, 'gehen', 0); t.bahn = b; return; }
      if (!t.sucht && v.lang) t.sucht = 1;
    }
    if (t.sucht) { this.suche(h, t, natur); return; }
    if (t.t < t.dauer && !t.stoert) return;
    if (t.tun === 'grasen' && (f.bew?.name === 'grasen' || f.bew?.name === 'wuehlen')) { const ph = f.zeit / f.bew.dauer; if (ph > 0.12 && ph < 0.93) return; } // erst den Kopf heben
    if (t.tun === 'ruhen') { this.setze(t, A.bew.has('aufstehen') ? 'aufstehen' : 'stehen', 2); return; }
    const r = this.rnd(), munter = A.bew.has('wuehlen'); // Schweine sind unruhiger als Schafe
    if (r < 0.1 && A.bew.has('hinlegen')) { this.setze(t, 'hinlegen', 9); return; }
    if (r < (munter ? 0.8 : 0.62)) { t.sucht = 1; this.suche(h, t, natur); return; }
    this.ruhe(t, r > 0.85, munter);
  }
  /** Ein Stück weiter ziehen: Es prüft in jedem Bild nur wenige Ziele, so stockt auch bei vielen Herden kein Bild */
  private suche(h: Herde, t: Tier, natur: number) {
    const unter = this.platz.nachbarn(t, t.x, t.z, 2.4, this.nah);
    for (let n = 0, plaene = 0; n < 6 && plaene < 2; n++, t.sucht++) {
      if (t.sucht > 16) { this.ruhe(t, true); t.dauer *= 0.5; return; } // gerade kein Durchkommen: bald noch einmal umsehen
      const w = t.dir + (this.rnd() - 0.5) * (t.sucht < 7 ? 2.4 : 6.2), l = 0.35 + this.rnd() * 1.1, x = t.x + Math.sin(w) * l, z = t.z + Math.cos(w) * l;
      if (!this.frei(h.felder, x, z)) continue;
      const b = this.plane(h, t, x, z, natur, unter, t.sucht > 10); plaene++;
      if (b) { this.setze(t, 'gehen', 0); t.bahn = b; return; }
    }
  }
  /**
   * Jemand kommt nicht an ihm vorbei: ein paar kleine Schritte vor oder zurück und dabei drehen, bis sein Weg frei ist. Es prüft
   * kurze Bögen (auch zwei hintereinander) und nimmt den, der am meisten Platz macht. null = hier geht nichts, oder es steht nicht im Weg
   */
  private weiche(h: Herde, t: Tier, natur: number, v: Vorbei): Bahn | null {
    const K = this.platz, unter = K.nachbarn(t, t.x, t.z, 1.6, this.nah), N = MACHT_PLATZ.length, r = this.frei(h.felder, t.x, t.z, 0.16);
    const platz = (x: number, z: number, dir: number) => { let d = VORBEI + 0.03; for (let i = 0; i < v.punkte.length; i += 2) { d = Math.min(d, luft(t.umriss, x, z, dir, MENSCH, v.punkte[i], v.punkte[i + 1], 0)); } return d; };
    const jetzt = platz(t.x, t.z, t.dir);
    if (jetzt >= VORBEI + 0.03) return null;
    let best: number[] | null = null, bv = jetzt + 0.02;
    // von einer Lage aus alle Bögen durchgehen; merkt sich den besten Punkt und gibt die Lagen nach halbem Weg zurück
    const zug = (von: number[], strafe: number): number[][] => {
      const weiter: number[][] = [], n0 = von.length - 3;
      for (let c = 0; c < N; c++) {
        const [vor, dreh] = MACHT_PLATZ[c], p = von.slice(), bisher = unter.map((o) => K.zu(t.umriss, von[n0], von[n0 + 1], von[n0 + 2], o));
        let x = von[n0], z = von[n0 + 1], dir = von[n0 + 2];
        for (let i = 1; i <= 22; i++) {
          dir += dreh * SCHRITT; x += Math.sin(dir) * vor * natur * SCHRITT; z += Math.cos(dir) * vor * natur * SCHRITT;
          p.push(x, z, dir);
          if (i % 2) continue;
          if (r ? !this.frei(h.felder, x, z, 0.16) : !begehbar(this.g, this.g.idx(Math.floor(x), Math.floor(z)))) break;
          let ok = true;
          for (let j = 0; j < unter.length && ok; j++) { const l = K.zu(t.umriss, x, z, dir, unter[j]); if (l < (unter[j] === v.wer ? 0.005 : VORBEI) && l < bisher[j]) ok = false; bisher[j] = l; }
          if (!ok) break;
          const w = platz(x, z, dir) - (i + strafe) * 0.0006;
          if (w > bv) { bv = w; best = p.slice(); }
          if (i === 10 || i === 22) weiter.push(p.slice());
        }
      }
      return weiter;
    };
    const erste = zug([t.x, t.z, t.dir], 0);
    if (bv < VORBEI) for (const p of erste) zug(p, 22);
    const p = best as number[] | null;
    if (!p) return null;
    const b: Bahn = { p, x0: t.x, z0: t.z, x1: t.x, z1: t.z };
    for (let i = 3; i < p.length; i += 3) { b.x0 = Math.min(b.x0, p[i]); b.x1 = Math.max(b.x1, p[i]); b.z0 = Math.min(b.z0, p[i + 1]); b.z1 = Math.max(b.z1, p[i + 1]); }
    return b;
  }
  /** Weg nach (zx, zz) vorausrechnen: Das Tier dreht sich im Gehen (Bogen); eng = zwischen Zaun und Baum mit ganz kleinen Schritten. null = dort kommt es nicht hin */
  private plane(h: Herde, t: Tier, zx: number, zz: number, natur: number, unter: Koerper[], eng: boolean): Bahn | null {
    const p = [t.x, t.z, t.dir], b: Bahn = { p, x0: t.x, z0: t.z, x1: t.x, z1: t.z }, bisher = unter.map((o) => this.platz.zu(t.umriss, t.x, t.z, t.dir, o)), wieder = unter.map(() => 0);
    const m = (eng ? 1.1 : 1.5) * SCHRITT;
    let raus = !this.frei(h.felder, t.x, t.z, 0.16); // es steht dicht an einem nachgewachsenen Baum: Von dort darf es weg
    let x = t.x, z = t.z, dir = t.dir, v = 0;
    for (let i = 1; i < 200; i++) {
      const d = Math.hypot(zx - x, zz - z), w = winkel(dir, Math.atan2(zx - x, zz - z)), da = d < 0.07;
      if (i % 2 === 0 || da) {
        // nirgends anstoßen, weder an Zäunen und Stämmen noch an anderen Tieren (samt deren angemeldeten Wegen)
        if (this.frei(h.felder, x, z, 0.16)) raus = false; else if (!raus || !begehbar(this.g, this.g.idx(Math.floor(x), Math.floor(z)))) return null;
        for (let j = 0; j < unter.length; j++) {
          if (i < wieder[j] && !da) continue;
          const l = this.platz.zu(t.umriss, x, z, dir, unter[j]);
          if (l < (da ? STEHT : VORBEI) && (da || l < bisher[j])) return null;
          bisher[j] = l; wieder[j] = i + 2 * Math.floor((l - VORBEI) / HUB); // bis dahin kommt es ihm sicher nicht zu nahe
        }
      }
      if (da) return b;
      dir += Math.max(-m, Math.min(m, w));
      v += (natur * (eng && Math.abs(w) > 0.35 ? 0.2 : Math.abs(w) > 0.9 ? 0.55 : 1) * Math.min(1, d / 0.12 + 0.35) * t.groesse - v) * Math.min(1, SCHRITT * 4);
      x += Math.sin(dir) * v * SCHRITT; z += Math.cos(dir) * v * SCHRITT;
      p.push(x, z, dir); b.x0 = Math.min(b.x0, x); b.z0 = Math.min(b.z0, z); b.x1 = Math.max(b.x1, x); b.z1 = Math.max(b.z1, z);
    }
    return null; // es käme nur im Kreis herum
  }
  private ruhe(t: Tier, stehen: boolean, munter = false) { if (stehen) this.setze(t, 'stehen', 2 + this.rnd() * 5); else this.setze(t, 'grasen', munter ? 3 + this.rnd() * 8 : 6 + this.rnd() * 16); }
  private setze(t: Tier, tun: Tier['tun'], dauer: number) { t.tun = tun; t.t = 0; t.dauer = dauer; t.bahn = null; t.sucht = 0; }
}
/** Bögen beim Platzmachen: Tempo (Anteil am Gehen, unter 0 = rückwärts) und Drehen (Bogenmaß je Sekunde) */
const MACHT_PLATZ = [[0.9, 0], [0.75, 0.9], [0.75, -0.9], [0.3, 1.4], [0.3, -1.4], [-0.4, 0], [-0.35, 0.9], [-0.35, -0.9]] as const;
/** Platz, den ein Tier in jeder Blickrichtung braucht */
const RUND: Umriss = { hinten: 0, vorn: 0.001, dick: 0.25 };
/** so viele Felder zum Stehen braucht eine Herde, bevor sie auf entferntere Wiesen ausweicht */
const GENUG = 4;
const LEERE_WIESE: Set<number> = new Set();
/** Stellen eines Felds, an denen ein Tier stehen könnte */
const MITTEN = [[0.5, 0.5], [0.27, 0.27], [0.73, 0.27], [0.27, 0.73], [0.73, 0.73]] as const;
const ECKEN = [[1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]] as const;
