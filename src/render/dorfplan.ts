// Lageplan eines Dorfs der Ureinwohner für das Bild (Paket S4): wohin schauen die Hütten, wo laufen die ausgetretenen
// Pfade, wo stehen Feuerstelle, Sitzstämme, Speicher, Boote und Netze – und wo ist Platz für die späteren Bewohner.
//
// Alles wird aus der Lage der Hütten und des Dorfplatzes berechnet (natives.ts) und ist je Dorf immer gleich; im
// Spielstand steht davon nichts. Gelände (dorfboden.ts), Bewuchs (vegetation.ts), Gebäude (scene.ts) und die Bild-Ebene
// (dorf.ts) lesen denselben Plan, damit Pfade, Türen und Hausrat zusammenpassen.
import type { Building, Game } from '../game';
import { bodenAn } from '../landhoehe';
import { dorfVon, villages, type NativeVillage } from '../natives';
import { T } from '../world';

type Hoehe = (x: number, z: number) => number;
export type DorfTeil = 'feuer' | 'sitzplatz' | 'vorrat' | 'fischgestell' | 'boot' | 'netzgestell';
/** Hausrat des Piratennests (Paket M2, siehe nestplan.ts); ohne „nest-“ heißen die Teile so in public/models/nest.glb */
export type NestTeil = 'nest-feuer' | 'nest-palisade-a' | 'nest-palisade-b' | 'nest-tor' | 'nest-steg' | 'nest-wrack' | 'nest-vorrat-a' | 'nest-vorrat-b' | 'nest-schanze' | 'nest-boot';
type Haus = 'huette' | 'haeuptling' | 'piratennest' | 'piratenturm' | 'piratenhuette';
export interface Teil { was: DorfTeil | NestTeil; x: number; z: number; rot: number; gruppe: 'platz' | 'strand'; /** Palisade: Länge in Feldern (sonst 1) */ lang?: number }
/** vorgemerkte Plätze für die Bewohner (kommen mit dem Figurenpaket): was sie dort tun und wohin sie schauen */
export interface Platz { tun: 'sitzen' | 'kochen' | 'weben' | 'netze' | 'boot' | 'gehen' | 'wache'; x: number; z: number; rot: number }
/** ein Pfad: Punkte und halbe Breite */
export interface Pfad { p: [number, number][]; r: number }

/** Lageplan einer Siedlung im Bild: ein Dorf der Ureinwohner oder das Piratennest */
export interface Anlage {
  /** Mitte und Halbmesser von allem zusammen (schneller Ausschluss) */
  x: number; z: number; r: number;
  feuer: [number, number];
  pfade: Pfad[];
  /** kahl getretene Kreise: x, z, Halbmesser, Stärke */
  kreise: [number, number, number, number][];
  haeuser: [number, number, number][];
  /** dieselben Häuser mit echtem Umriss und Drehung */
  bauten: Bau[];
  teile: Teil[];
}
export interface DorfAnlage extends Anlage {
  dorf: NativeVillage;
  plaetze: Platz[];
  strand: [number, number] | null;
}

/** Grundriss der Modelle (public/models/dorf.glb), vor dem Drehen: x von, x bis, z von, z bis (z = Vorderseite);
 *  „dach“ = samt überstehendem Dach (die größte der drei Hütten) */
export const GRUNDRISS: Record<DorfTeil | NestTeil | Haus | 'huette-dach' | 'haeuptling-dach', [number, number, number, number]> = {
  feuer: [-0.3, 0.3, -0.3, 0.3], sitzplatz: [-0.84, 0.84, -0.83, 0.74], vorrat: [-0.38, 0.38, -0.38, 0.4], fischgestell: [-0.55, 0.55, -0.15, 0.35],
  netzgestell: [-0.6, 0.6, -0.12, 0.48], boot: [-1.06, 1.04, -0.48, 0.26], huette: [-0.75, 0.8, -0.75, 1.0], haeuptling: [-0.95, 0.95, -1.1, 1.31],
  'huette-dach': [-0.91, 0.91, -0.79, 1.0], 'haeuptling-dach': [-1.09, 1.06, -1.38, 1.33],
  // Piratennest (public/models/nest.glb); der Steg beginnt am Ufer (z = 0) und reicht aufs Wasser hinaus
  piratennest: [-1.44, 1.44, -1.44, 1.44], piratenturm: [-0.58, 0.58, -0.67, 0.67], piratenhuette: [-0.92, 0.92, -1.02, 1.02],
  'nest-feuer': [-0.89, 0.87, -0.88, 0.9], 'nest-palisade-a': [-0.5, 0.5, -0.36, 0.08], 'nest-palisade-b': [-0.5, 0.5, -0.36, 0.08], 'nest-tor': [-0.62, 0.62, -0.55, 0.14],
  'nest-steg': [-0.37, 0.51, -0.06, 2.37], 'nest-wrack': [-1.58, 2.11, -1.24, 0.82], 'nest-vorrat-a': [-0.53, 0.53, -0.48, 0.4], 'nest-vorrat-b': [-0.63, 0.61, -0.62, 0.43],
  'nest-schanze': [-0.51, 0.51, -0.43, 0.42], 'nest-boot': [-1.26, 0.77, -0.33, 0.29],
};
export interface Lage { was: keyof typeof GRUNDRISS; x: number; z: number; rot: number }
/** ein Haus der Siedlung mit Umriss und Drehung (id = Gebäude) */
export interface Bau extends Lage { was: Haus; id: number }
/** Ecken eines gedrehten Grundrisses, ringsum um rand vergrößert */
function ecken(t: Lage, rand: number): [number, number][] {
  const [x0, x1, z0, z1] = GRUNDRISS[t.was], c = Math.cos(t.rot), s = Math.sin(t.rot);
  return ([[x0 - rand, z0 - rand], [x1 + rand, z0 - rand], [x1 + rand, z1 + rand], [x0 - rand, z1 + rand]] as [number, number][]).map(([x, z]) => [t.x + x * c + z * s, t.z - x * s + z * c]);
}
/** Stehen zwei Teile ineinander? (gedrehte Rechtecke: es gibt keine Seite, die sie trennt) */
export function beruehrt(a: Lage, b: Lage, luft = 0): boolean {
  const A = ecken(a, luft / 2), B = ecken(b, luft / 2);
  for (const r of [a.rot, b.rot]) for (const [ax, az] of [[Math.cos(r), -Math.sin(r)], [Math.sin(r), Math.cos(r)]]) {
    const p = A.map(([x, z]) => x * ax + z * az), q = B.map(([x, z]) => x * ax + z * az);
    if (Math.max(...p) <= Math.min(...q) || Math.max(...q) <= Math.min(...p)) return false;
  }
  return true;
}

export const hash = (n: number) => { const v = Math.sin(n * 12.9898 + 4.1414) * 43758.5453; return v - Math.floor(v); };
const glatt = (x: number, a: number, b: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** Welche der drei Hütten-Formen (Ausbaustufe im Modellverzeichnis) ein Dorf- oder Piratengebäude hat; andere Gebäude: ihre Stufe */
export function modellStufe(b: Building): number { return b.type === 'huette' || b.type === 'piratenhuette' ? b.id % 3 : b.tier; }

/** Blickrichtung eines Dorfgebäudes: Tür zum Dorfplatz (die Hütten leicht unterschiedlich); null = kein Dorfgebäude */
export function dorfRichtung(g: Game, b: { type: string; x: number; y: number; id: number }): number | null {
  if (b.type !== 'huette' && b.type !== 'haeuptling') return null;
  const v = dorfVon(g, b as Building), m = b.type === 'haeuptling' ? 1 : 0.5;
  if (!v) return 0;
  return Math.atan2(v.platz[0] - b.x - m, v.platz[1] - b.y - m) + (m === 1 ? 0 : (hash(b.id * 3.7) - 0.5) * 0.5);
}

const speicher = new WeakMap<Game, Map<NativeVillage, DorfAnlage>>();

/** Lagepläne aller Dörfer dieser Welt (einmal berechnet) */
export function dorfAnlagen(g: Game, h: Hoehe): DorfAnlage[] {
  let m = speicher.get(g);
  if (!m) speicher.set(g, m = new Map());
  const out: DorfAnlage[] = [];
  for (const v of villages(g)) {
    if (v.weg) continue; // zerstört: Pfade und Hausrat verschwinden, das Gras kommt zurück
    let a = m.get(v);
    if (!a) m.set(v, a = plane(g, v, h));
    out.push(a);
  }
  return out;
}

const sperren = new WeakMap<Game, { n: number; felder: Map<number, number> }>();
/**
 * Felder im Dorf, auf denen Hausrat steht oder in die eine Hütte hineinragt (Podest, Vordach): Dort bleibt niemand
 * stehen, und Wege führen möglichst außen herum (combat.ts): je Feld der Aufwand beim Laufen – durch Feuer, Speicher
 * oder Boot sehr hoch, an einem Podest entlang etwas erhöht. null = keine Dörfer. Einmal je Dorfzahl gerechnet;
 * im Spiel liegt der Lageplan schon vom Bild her bereit, sonst rechnet landhoehe.ts die gleichen Höhen.
 */
export function dorfSperre(g: Game): ReadonlyMap<number, number> | null {
  let n = 0;
  for (const v of villages(g)) if (!v.weg) n++;
  if (!n) return null;
  const alt = sperren.get(g);
  if (alt && alt.n === n) return alt.felder;
  const felder = new Map<number, number>();
  for (const a of dorfAnlagen(g, (x, z) => bodenAn(g, x, z))) sperrfelder(g, a, felder);
  sperren.set(g, { n, felder });
  return felder;
}
/** Felder einer Siedlung eintragen, auf denen Hausrat steht (siehe dorfSperre) */
export function sperrfelder(g: Game, a: Anlage, felder: Map<number, number>) {
  for (const t of [...a.teile, ...a.bauten.filter((b) => g.byId.has(b.id))]) {
    if (t.was === 'nest-tor') continue; // hier geht es hindurch
    const teuer = 'id' in t ? 3 : 12;
    const [x0, x1, z0, z1] = GRUNDRISS[t.was], c = Math.cos(t.rot), s = Math.sin(t.rot), R = Math.ceil(Math.hypot(Math.max(-x0, x1), Math.max(-z0, z1)));
    // Soldaten laufen und stehen auf der Feldmitte: zu nah, wenn sie dort mit der Schulter anstoßen
    for (let y = Math.floor(t.z) - R; y <= t.z + R; y++) for (let x = Math.floor(t.x) - R; x <= t.x + R; x++) {
      const dx = x + 0.5 - t.x, dz = y + 0.5 - t.z, p = dx * c - dz * s, q = dx * s + dz * c;
      if (g.inMap(x, y) && p > x0 - SCHULTER && p < x1 + SCHULTER && q > z0 - SCHULTER && q < z1 + SCHULTER) { const k = y * g.size + x; felder.set(k, Math.max(felder.get(k) ?? 0, teuer)); }
    }
  }
}
/** Plätze für Netze am Strand: am Ufer entlang und landeinwärts, die liebsten (gleich hinter den Booten) zuerst */
const NETZPLAETZE = (() => {
  const l: [number, number][] = [];
  for (let q = -3.3; q <= 3.31; q += 0.3) for (let s = 0.5; s <= 2.61; s += 0.3) l.push([q, s]);
  const w = ([q, s]: [number, number]) => Math.abs(q - 0.5) * 0.6 + Math.abs(s - 1.7);
  return l.sort((a, b) => w(a) - w(b));
})();
/** Lagen für ein Boot, die liebste zuerst: so viel weniger weit heraufgezogen, so schräg (0 = wie ausgelost) */
const BOOTLAGEN: [number, number][] = [[0, 0], [0.12, 0], [0.12, 0.3], [0.12, -0.3], [0.25, 0], [0.25, 0.3], [0.25, -0.3], [0.25, 0.5], [0.25, -0.5]];
/** halbe Breite eines Soldaten (Felder) */
const SCHULTER = 0.18;

/** geschwungener Pfad von a nach b */
export function pfad(a: [number, number], b: [number, number], r: number, nr: number): Pfad {
  const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1, s = (hash(nr) - 0.5) * l * 0.34, w = (hash(nr + 0.5) - 0.5) * 0.3;
  const p: [number, number][] = [];
  const n = Math.max(3, Math.round(l / 0.4));
  for (let i = 0; i <= n; i++) {
    const t = i / n, q = Math.sin(t * Math.PI) * s + Math.sin(t * Math.PI * 2) * w;
    p.push([a[0] + dx * t - (dz / l) * q, a[1] + dz * t + (dx / l) * q]);
  }
  return { p, r };
}

function plane(g: Game, v: NativeVillage, h: Hoehe): DorfAnlage {
  const [px, pz] = v.platz, N = g.size;
  const pfade: Pfad[] = [], kreise: DorfAnlage['kreise'] = [[px, pz, 1.25, 1]], haeuser: DorfAnlage['haeuser'] = [], bauten: Bau[] = [];
  const teile: Teil[] = [], plaetze: Platz[] = [];
  const chief = g.byId.get(v.chief);
  const cx = chief ? chief.x + 1 : px, cz = chief ? chief.y + 1 : pz, cr = chief ? dorfRichtung(g, chief)! : 0;
  const vor = (x: number, z: number, rot: number, d: number, q = 0): [number, number] => [x + Math.sin(rot) * d + Math.cos(rot) * q, z + Math.cos(rot) * d - Math.sin(rot) * q];
  // Rand des Platzes in Richtung eines Punktes
  const rand = (x: number, z: number, r = 0.95): [number, number] => { const l = Math.hypot(x - px, z - pz) || 1; return [px + ((x - px) / l) * r, pz + ((z - pz) / l) * r]; };
  if (chief) {
    haeuser.push([cx, cz, 1.55]);
    bauten.push({ was: 'haeuptling', x: cx, z: cz, rot: cr, id: v.chief });
    const t = vor(cx, cz, cr, 1.35);
    kreise.push([...t, 0.62, 1], [cx, cz, 1.25, 0.8]);
    pfade.push(pfad(t, rand(...t), 0.3, v.chief));
    plaetze.push({ tun: 'wache', ...xz(vor(cx, cz, cr, 1.35, 0.75)), rot: cr }, { tun: 'gehen', ...xz(t), rot: cr });
  }
  const tueren: { a: number; t: [number, number]; id: number }[] = [];
  for (const id of v.huts) {
    const b = g.byId.get(id);
    if (!b) continue;
    const x = b.x + 0.5, z = b.y + 0.5, rot = dorfRichtung(g, b)!, t = vor(x, z, rot, 0.98);
    haeuser.push([x, z, 1.0]);
    bauten.push({ was: 'huette', x, z, rot, id });
    kreise.push([x, z, 0.78, 0.72], [...t, 0.34, 0.95]);
    pfade.push(pfad(t, rand(...t), 0.17, id));
    tueren.push({ a: Math.atan2(t[1] - pz, t[0] - px), t, id });
    if (b.id % 3 === 2) plaetze.push({ tun: 'weben', ...xz(vor(x, z, rot, 0.72, -0.3)), rot: rot + Math.PI });
    plaetze.push({ tun: 'gehen', ...xz(t), rot });
  }
  // Trampelpfade von Tür zu Tür
  tueren.sort((a, b) => a.a - b.a);
  for (let i = 0; i + 1 < tueren.length; i++) {
    const a = tueren[i], b = tueren[i + 1];
    if (Math.hypot(a.t[0] - b.t[0], a.t[1] - b.t[1]) < 3.4 && hash(a.id * 1.3) < 0.7) pfade.push(pfad(a.t, b.t, 0.1, a.id * 7));
  }
  // Dorfplatz: Feuer in der Mitte, Sitzstämme mit der offenen Seite zur Häuptlingshütte
  teile.push({ was: 'feuer', x: px, z: pz, rot: hash(v.chief) * 6, gruppe: 'platz' }, { was: 'sitzplatz', x: px, z: pz, rot: Math.atan2(cx - px, cz - pz), gruppe: 'platz' });
  for (const w of [10, 62, 128, 178]) {
    const q = Math.atan2(cx - px, cz - pz) + Math.PI / 2 + (w * Math.PI) / 180;
    plaetze.push({ tun: 'sitzen', x: px + Math.sin(q) * 0.74, z: pz + Math.cos(q) * 0.74, rot: q + Math.PI });
  }
  plaetze.push({ tun: 'kochen', x: px + 0.42, z: pz + 0.1, rot: -Math.PI / 2 });
  const daecher: Lage[] = bauten.map((b) => ({ ...b, was: `${b.was as 'huette' | 'haeuptling'}-dach` as const }));
  /** steht das Teil in einem Haus oder unter seinem Dach? (echter Umriss) */
  const anHaus = (t: Teil) => daecher.some((d) => beruehrt(t, d, 0.08));
  // Speicher und Fischgestell am Rand des Platzes: dort, wo zwischen den Hütten am meisten Luft ist
  const aufWeg = (x: number, z: number) => { let m = 0; for (const p of pfade) m = Math.max(m, pfadWert(p, x, z)); return m; };
  for (const [was, luft] of [['vorrat', 0.55], ['fischgestell', 0.6], ['vorrat', 0.55]] as [DorfTeil, number][]) {
    let best: [number, number] | null = null, bw = 0.12;
    const teil = (x: number, z: number): Teil => ({ was, x, z, rot: Math.atan2(px - x, pz - z) + (hash(x) - 0.5) * 0.5, gruppe: 'platz' });
    for (let i = 0; i < 48; i++) for (const r of [1.9, 2.3, 2.7, 3.3]) {
      const a = (i / 48) * Math.PI * 2, x = px + Math.cos(a) * r, z = pz + Math.sin(a) * r, k = Math.floor(z) * N + Math.floor(x);
      if (!g.inMap(Math.floor(x), Math.floor(z)) || g.isWater(k) || g.steil(k) || g.tiles[k] === T.Berg || g.tiles[k] === T.Wald || h(x, z) < 0.2) continue;
      let w = 9;
      // die Sicht vom Platz auf die Häuptlingshütte bleibt frei
      if ((x - px) * (cx - px) + (z - pz) * (cz - pz) > 0 && Math.abs((x - px) * (cz - pz) - (z - pz) * (cx - px)) / (Math.hypot(cx - px, cz - pz) || 1) < 1.5) continue;
      for (const [hx, hz, hr] of haeuser) w = Math.min(w, Math.hypot(x - hx, z - hz) - hr - luft + 0.15);
      for (const t of teile) if (t.was !== 'feuer') w = Math.min(w, Math.hypot(x - t.x, z - t.z) - luft - (t.was === 'sitzplatz' ? 0.85 : 0.75));
      w = Math.min(w, 0.6) - aufWeg(x, z) * 0.5 - Math.abs(r - 2.2) * 0.05;
      if (w > bw && !anHaus(teil(x, z))) { bw = w; best = [x, z]; }
    }
    if (!best) continue;
    teile.push(teil(...best));
    kreise.push([...best, 0.45, 0.6]);
  }
  // Strand: Boote nebeneinander auf dem flachen Ufer, Netze dahinter
  const strand = strandPlatz(g, h, cx, cz, haeuser);
  if (strand) {
    const { x, z, nx, nz } = strand, tx = -nz, tz = nx;
    const ufer = (q: number): [number, number] | null => { // Stelle auf gleicher Höhe, q Felder am Ufer entlang
      let best: [number, number] | null = null, bd = 0.09;
      for (let s = -1; s <= 1; s += 0.08) { const xx = x + tx * q + nx * s, zz = z + tz * q + nz * s, d = Math.abs(h(xx, zz) - 0.13) + Math.abs(s) * 0.02; if (d < bd) { bd = d; best = [xx, zz]; } }
      return best;
    };
    const frei = (xx: number, zz: number, r: number) => {
      const k = Math.floor(zz) * N + Math.floor(xx);
      return g.inMap(Math.floor(xx), Math.floor(zz)) && !g.occ[k] && !g.roads[k] && g.tiles[k] !== T.Wald && haeuser.every(([hx, hz, hr]) => Math.hypot(xx - hx, zz - hz) > hr + r) && teile.every((t) => t.gruppe === 'strand' || Math.hypot(xx - t.x, zz - t.z) > 0.8 + r);
    };
    let n = 0;
    for (const q of [0, 1.02, -1.02, 2.04, -2.04]) {
      if (n >= 3) break;
      const u = ufer(q);
      if (!u || !frei(u[0], u[1], 0.75)) continue;
      const schief = (hash(v.chief + q * 5) - 0.5) * 0.3, zur = Math.atan2(nz, -nx), rein = 0.38 + hash(q + v.chief) * 0.25;
      // steckt der Bug in einer Hütte: das Boot weniger weit heraufziehen oder etwas schräger hinlegen
      let boot: Teil | null = null;
      for (const [r, w] of BOOTLAGEN) {
        const b: Teil = { was: 'boot', x: u[0] - nx * (rein - r), z: u[1] - nz * (rein - r), rot: zur + (w || schief), gruppe: 'strand' };
        if (r && h(b.x, b.z) < 0.11 || anHaus(b) || teile.some((t) => t.gruppe === 'strand' && beruehrt(t, b, 0.06))) continue;
        boot = b;
        break;
      }
      if (!boot) continue;
      teile.push(boot);
      plaetze.push({ tun: 'boot', x: u[0] - nx * 0.5 + tx * 0.5, z: u[1] - nz * 0.5 + tz * 0.5, rot: Math.atan2(-tx, -tz) });
      kreise.push([u[0] - nx * 0.7, u[1] - nz * 0.7, 0.45, 0.6]);
      n++;
    }
    // Netze: landeinwärts oder seitlich neben den Booten
    let netze = 0;
    for (const [q, s] of NETZPLAETZE) {
      if (netze >= 2) break;
      const xx = x + tx * q - nx * s, zz = z + tz * q - nz * s;
      const rot = Math.atan2(nx, nz) + (hash(q + v.chief) - 0.5) * 0.5;
      const teil: Teil = { was: netze ? 'fischgestell' : 'netzgestell', x: xx, z: zz, rot, gruppe: 'strand' };
      // nichts steckt ineinander: weder Boot und Ausleger im Netzhaufen noch Gestell an Gestell
      if (h(xx, zz) < 0.12 || !frei(xx, zz, 0.6) || anHaus(teil) || teile.some((t) => t.gruppe === 'strand' && beruehrt(t, teil, 0.08))) continue;
      teile.push(teil);
      kreise.push([xx, zz, 0.5, 0.6]);
      plaetze.push({ tun: 'netze', x: xx + Math.sin(rot) * 0.45, z: zz + Math.cos(rot) * 0.45, rot: rot + Math.PI });
      netze++;
    }
    // Weg vom Vorplatz der Häuptlingshütte seitlich vorbei zum Strand
    const seite = Math.sign((x - cx) * Math.cos(cr) - (z - cz) * Math.sin(cr)) || 1;
    const ecken = [vor(cx, cz, cr, 1.7), vor(cx, cz, cr, 1.2, seite * 1.45), vor(cx, cz, cr, -0.3, seite * 1.75), [x - nx * 0.75, z - nz * 0.75] as [number, number]];
    pfade.push({ p: kurve(ecken), r: 0.22 });
  }
  return { dorf: v, ...umfang(px, pz, kreise, pfade), feuer: [px, pz], pfade, kreise, haeuser, bauten, teile, plaetze, strand: strand ? [strand.x, strand.z] : null };
}
/** Mitte und Halbmesser von allem zusammen */
export function umfang(px: number, pz: number, kreise: Anlage['kreise'], pfade: Pfad[]): { x: number; z: number; r: number } {
  let x0 = px, x1 = px, z0 = pz, z1 = pz;
  const mit = (x: number, z: number, r: number) => { x0 = Math.min(x0, x - r); x1 = Math.max(x1, x + r); z0 = Math.min(z0, z - r); z1 = Math.max(z1, z + r); };
  for (const [x, z, r] of kreise) mit(x, z, r * 1.6);
  for (const p of pfade) for (const [x, z] of p.p) mit(x, z, p.r * 2);
  return { x: (x0 + x1) / 2, z: (z0 + z1) / 2, r: Math.max(x1 - x0, z1 - z0) / 2 + 0.3 };
}
const xz = (p: [number, number]) => ({ x: p[0], z: p[1] });

/** weiche Kurve durch die Punkte */
export function kurve(e: [number, number][]): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i + 1 < e.length; i++) {
    const a = e[Math.max(0, i - 1)], b = e[i], c = e[i + 1], d = e[Math.min(e.length - 1, i + 2)];
    for (let k = 0; k < 7; k++) {
      const t = k / 7, f = (j: 0 | 1) => 0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t);
      out.push([f(0), f(1)]);
    }
  }
  out.push(e[e.length - 1]);
  return out;
}

/** flaches Ufer nahe der Häuptlingshütte: Stelle knapp über dem Wasser und Richtung zum Wasser */
function strandPlatz(g: Game, h: Hoehe, cx: number, cz: number, haeuser: [number, number, number][]): { x: number; z: number; nx: number; nz: number } | null {
  const N = g.size;
  let best: { x: number; z: number; nx: number; nz: number } | null = null, bv = -1e9;
  for (let r = 2.2; r <= 8; r += 0.3) for (let i = 0; i < 72; i++) {
    const a = (i / 72) * Math.PI * 2, x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r;
    if (x < 3 || z < 3 || x > N - 3 || z > N - 3) continue;
    const y = h(x, z);
    if (y < 0.09 || y > 0.17) continue;
    const k = Math.floor(z) * N + Math.floor(x);
    if (g.occ[k] || g.tiles[k] === T.Wald || g.tiles[k] === T.Berg) continue;
    const gx = h(x - 0.5, z) - h(x + 0.5, z), gz = h(x, z - 0.5) - h(x, z + 0.5), l = Math.hypot(gx, gz);
    if (l < 0.08) continue;
    const nx = gx / l, nz = gz / l;
    // landeinwärts trocken, seewärts Wasser, am Ufer entlang möglichst gerade
    if (h(x - nx * 1.1, z - nz * 1.1) < 0.2 || h(x + nx * 1.3, z + nz * 1.3) > -0.1) continue;
    let krumm = 0;
    for (const q of [-1.6, -0.9, 0.9, 1.6]) krumm += Math.abs(h(x - nz * q, z + nx * q) - y);
    let luft = 1;
    for (const [hx, hz, hr] of haeuser) luft = Math.min(luft, Math.hypot(x - hx, z - hz) - hr - 0.75);
    if (luft < 0) continue;
    const v = -r * 0.35 - krumm * 5 - l * 1.2 + (g.tiles[k] === T.Sand ? 0.4 : 0) + luft * 0.5;
    if (v > bv) { bv = v; best = { x, z, nx, nz }; }
  }
  return best;
}

function pfadWert(p: Pfad, x: number, z: number): number {
  const w = p.r * 1.75; // weiter weg wirkt der Pfad nicht mehr: Stück gleich überspringen
  let d2 = w * w;
  for (let i = 0; i + 1 < p.p.length; i++) {
    const a = p.p[i], b = p.p[i + 1], ax = a[0], az = a[1], bx = b[0], bz = b[1];
    if (x < ax - w && x < bx - w || x > ax + w && x > bx + w || z < az - w && z < bz - w || z > az + w && z > bz + w) continue;
    const dx = bx - ax, dz = bz - az;
    const t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1))), ex = x - ax - dx * t, ez = z - az - dz * t;
    d2 = Math.min(d2, ex * ex + ez * ez);
  }
  return d2 >= w * w ? 0 : 1 - glatt(Math.sqrt(d2), p.r * 0.35, w);
}

/** Wie kahl getreten ist der Boden hier (0 = Wiese … 1 = nackte, feste Erde)? */
export function kahl(a: Anlage, x: number, z: number): number {
  if (Math.abs(x - a.x) > a.r || Math.abs(z - a.z) > a.r) return 0;
  let v = 0;
  for (const k of a.kreise) { const dx = x - k[0], dz = z - k[1], r = k[2], s = k[3], d = Math.sqrt(dx * dx + dz * dz); if (d < r * 1.55) v = Math.max(v, s * (1 - glatt(d, r * 0.55, r * 1.5))); }
  for (const p of a.pfade) if (v < 1) v = Math.max(v, pfadWert(p, x, z));
  return v;
}

/** Liegt der Punkt im Umriss (ringsum um rand vergrößert)? */
const drin = (t: Lage, x: number, z: number, rand: number): boolean => {
  const dx = x - t.x, dz = z - t.z, c = Math.cos(t.rot), s = Math.sin(t.rot), l = dx * c - dz * s, q = dx * s + dz * c, r = GRUNDRISS[t.was];
  return l > r[0] - rand && l < r[1] + rand && q > r[2] - rand && q < r[3] + rand;
};
/** Wächst hier kein Gras? (festgetretener Boden, Podeste der Hütten, Boote, Gestelle – sonst sticht es durch) */
export function grasfrei(a: Anlage, x: number, z: number): boolean {
  if (Math.abs(x - a.x) > a.r || Math.abs(z - a.z) > a.r) return false;
  return kahl(a, x, z) > 0.42 || a.bauten.some((b) => drin(b, x, z, 0.08)) || a.teile.some((t) => {
    if (t.was.startsWith('nest-')) return drin(t, x, z, 0.03);
    const dx = x - t.x, dz = z - t.z, c = Math.cos(t.rot), s = Math.sin(t.rot), l = dx * c - dz * s, q = dx * s + dz * c;
    return t.was === 'boot' ? Math.abs(l) < 1.05 && q > -0.6 && q < 0.25 : Math.abs(l) < 0.6 && Math.abs(q) < 0.4;
  });
}

/** Steht hier etwas so nah, dass kein einzelner Baum wachsen soll? */
export function baumfrei(a: Anlage, x: number, z: number): boolean {
  if (Math.abs(x - a.x) > a.r + 1 || Math.abs(z - a.z) > a.r + 1) return false;
  return a.haeuser.some(([hx, hz, r]) => Math.hypot(x - hx, z - hz) < r + 0.95) || a.teile.some((t) => t.was.startsWith('nest-') ? drin(t, x, z, 0.75) : Math.hypot(x - t.x, z - t.z) < (t.was === 'sitzplatz' ? 1.9 : 1.35)) || kahl(a, x, z) > 0.15;
}
