// Marktkarren: Der Karrenzieher zieht seinen zweirädrigen Karren über die Wege, darauf liegt, was er geholt hat.
// Bis die Modelle geladen sind, vertritt sie eine einfache Figur.
import * as THREE from 'three';
import { BUILDINGS } from '../data';
import type { GoodId } from '../data';
import { Game } from '../game';
import { Builder, M } from './kit';
import { buildingMaterial } from './materials';
import { BERUFE } from './figuren';
import { begehbar } from './figurenleben';
import type { FigurenEbene } from './figuren';

function cartGeometry(loaded: boolean): THREE.BufferGeometry {
  const b = new Builder();
  // Zieher (läuft vorne, Blickrichtung +z)
  b.person(0, 0.2, 0, 0x6b4a2b, 1.6);
  // Deichsel + Karren
  b.box(0.02, 0.02, 0.22, M.dunkelholz, -0.06, 0.12, 0.05);
  b.box(0.02, 0.02, 0.22, M.dunkelholz, 0.06, 0.12, 0.05);
  b.box(0.2, 0.06, 0.24, M.bretter, 0, 0.1, -0.14);
  b.log(0.06, 0.02, M.dunkelholz, -0.11, 0.06, -0.14, 0, 8);
  b.log(0.06, 0.02, M.dunkelholz, 0.11, 0.06, -0.14, 0, 8);
  if (loaded) { b.crate(-0.04, -0.17, 0.16, 0.1, 0.2); b.sack(0.05, -0.1, 0.16); }
  return b.geometry();
}

/** Was liegt auf dem Karren? Stämme, Bruchsteine, Säcke für alles Lose, Fässer für Eingelegtes und Flüssiges, sonst Kisten */
export function ladungFuer(g: GoodId | null): 'saecke' | 'fass' | 'kiste' | 'staemme' | 'steine' {
  switch (g) {
    case 'holz': return 'staemme';
    case 'stein': case 'erz': case 'gold': return 'steine';
    case 'getreide': case 'mehl': case 'wolle': case 'tabak': case 'gewuerze': case 'kakao': case 'zuckerrohr': return 'saecke';
    case 'alkohol': case 'nahrung': return 'fass';
    default: return 'kiste';
  }
}

/** Umriss des Gespanns als zwei Rechtecke (Karren, Zieher): von, bis (vor der Mitte), halbe Breite in Feldern */
const TEILE = [[-0.35, 0.06, 0.17], [0.06, 0.4, 0.11]] as const;
/** dasselbe mit etwas Luft: So viel Platz lässt es zu Hauswänden */
const PLATZ = [[-0.42, 0.06, 0.19], [0.06, 0.4, 0.11]] as const;
/** Lage eines Gespanns; dazu der Umriss in Weltrichtungen (Sinus und Kosinus der Blickrichtung) */
interface Lage { x: number; z: number; s: number; c: number }
type Kasten = readonly [number, number, number];
/** wie tief stecken zwei Rechtecke ineinander? (unter 0: so viel Luft ist mindestens dazwischen) */
function tiefe(A: Lage, a: Kasten, B: Lage, b: Kasten, luft: number): number {
  const am = (a[0] + a[1]) / 2, bm = (b[0] + b[1]) / 2, al = (a[1] - a[0]) / 2 + luft, bl = (b[1] - b[0]) / 2, aw = a[2] + luft, bw = b[2];
  const dx = B.x + B.s * bm - A.x - A.s * am, dz = B.z + B.c * bm - A.z - A.c * am, c = Math.abs(A.s * B.s + A.c * B.c), q = Math.abs(A.s * B.c - A.c * B.s);
  return Math.min(
    al + bl * c + bw * q - Math.abs(dx * A.s + dz * A.c), aw + bl * q + bw * c - Math.abs(dx * A.c - dz * A.s),
    bl + al * c + aw * q - Math.abs(dx * B.s + dz * B.c), bw + al * q + aw * c - Math.abs(dx * B.c - dz * B.s));
}
/** Richtung (Länge 1), in der A am schnellsten aus B herauskommt; t = tiefe(A, a, B, b, luft) */
function hinaus(A: Lage, a: Kasten, B: Lage, b: Kasten, t: number, luft: number): [number, number] {
  const am = (a[0] + a[1]) / 2, bm = (b[0] + b[1]) / 2, dx = A.x + A.s * am - B.x - B.s * bm, dz = A.z + A.c * am - B.z - B.c * bm;
  const al = (a[1] - a[0]) / 2 + luft, bl = (b[1] - b[0]) / 2, aw = a[2] + luft, bw = b[2], c = Math.abs(A.s * B.s + A.c * B.c), q = Math.abs(A.s * B.c - A.c * B.s);
  const [x, z] = Math.abs(al + bl * c + bw * q - Math.abs(dx * A.s + dz * A.c) - t) < 1e-9 ? [A.s, A.c] : Math.abs(aw + bl * q + bw * c - Math.abs(dx * A.c - dz * A.s) - t) < 1e-9 ? [A.c, -A.s] : Math.abs(bl + al * c + aw * q - Math.abs(dx * B.s + dz * B.c) - t) < 1e-9 ? [B.s, B.c] : [B.c, -B.s];
  return dx * x + dz * z < 0 ? [-x, -z] : [x, z];
}
const steckt = (A: Lage, B: Lage, luft: number) => { let t = -9; for (const a of TEILE) for (const b of TEILE) t = Math.max(t, tiefe(A, a, B, b, luft)); return t; };
/** Wer gerade wendet, schwenkt in diesem Quadrat um seinen Punkt auf dem Weg herum */
const SCHWENK: Kasten = [-0.44, 0.44, 0.44];

/** ein Stück der gefahrenen Strecke: Ort, zu sehen?, Ladung; sprung = von hier an anderer Stelle neu begonnen */
interface Spur { x: number; z: number; an: boolean; g: GoodId | null; sprung: boolean }
/**
 * Fahrt eines Karrens: Das Bild folgt der Strecke des Spiels ein kleines Stück hinterher. So schaut er vor einer Kurve schon in
 * die neue Richtung, wendet am Ziel erst in Ruhe und holt das Stück danach wieder auf – er bleibt dabei genau auf dem Weg.
 */
class Fahrt {
  spur: Spur[] = [];
  /** zuletzt gemerkter Stand (auch wenn das Bild ihn schon erreicht hat) */
  private stand: Spur | null = null;
  private sx = 0; private sz = 0;
  x = 0; z = 0; dreh = 0; an = false; g: GoodId | null = null;
  /** Tempo des Karrens im Spiel (geglättet) und im Bild */
  soll = 0; v = 0;
  /** steht der Karren im Spiel still, seit (s)? */
  halt = 0;

  /** ein Teil des Wegs bis zum neuen Stand (noch = so viele Schritte sind es bis dorthin, diesen mitgezählt) */
  merkeTeil(x: number, z: number, an: boolean, g: GoodId | null, dt: number, noch: number) {
    if (noch > 1 && this.stand && Math.hypot(x - this.sx, z - this.sz) < 1) { x = this.sx + (x - this.sx) / noch; z = this.sz + (z - this.sz) / noch; }
    this.merke(x, z, an, g, dt);
  }
  /** Stand des Spiels anhängen */
  merke(x: number, z: number, an: boolean, g: GoodId | null, dt: number) {
    const l = this.stand, s = l ? Math.hypot(x - this.sx, z - this.sz) : 9, sprung = s > 1;
    this.sx = x; this.sz = z;
    if (dt > 0) {
      this.halt = s > 1e-4 && !sprung ? 0 : this.halt + dt;
      // (beginnt gerade eine neue Fahrt, ist der Abstand zur letzten kein Tempo)
      if (this.halt > 0.02) this.soll *= Math.exp(-dt * 6); else if (!sprung && l!.an && an) this.soll += (s / dt - this.soll) * Math.min(1, dt * 8);
    }
    if (!l || sprung || Math.hypot(x - l.x, z - l.z) > 0.015 || l.an !== an || l.g !== g) this.spur.push(this.stand = { x, z, an, g, sprung });
    if (this.spur.length > 400) this.spur.splice(0, 200);
  }
  /** so weit liegt das Bild hinter dem Spiel zurück (bis zum nächsten Sprung) */
  rest(): number { let l = 0, x = this.x, z = this.z; for (const p of this.spur) { if (p.sprung) break; l += Math.hypot(p.x - x, p.z - z); x = p.x; z = p.z; } return l; }
  /** Weg bis zur nächsten Kehre (dort hält er und dreht um) */
  private kehre = 9;
  /** Weg, den der Karren im Spiel noch vor sich hat; so weit (Felder) kann das Bild fahren, ohne einem anderen nahe zu kommen */
  weg: readonly (readonly [number, number])[] = [];
  platz = 9;
  /** Nummer des Karrens, den er gerade vorlässt */
  laesst = 0;
  /** wartet so lange (s) darauf, dass sein Platz zum Auftauchen frei wird */
  wartet = 0;
  /** kehrt der Karren am Ende seines Wegs um (beim Betrieb) oder verschwindet er dort (daheim)? */
  kehrt = false;
  /** wendet gerade oder gleich (noch so viele Sekunden) und an welchem Punkt des Wegs */
  wendet = 0; wx = 0; wz = 0;
  private wende(dreht: boolean, rest: number, dt: number) {
    this.wendet = Math.max(0, this.wendet - dt);
    if (dreht) { this.wendet = 0.25; this.wx = this.x; this.wz = this.z; return; }
    if (!this.kehrt || !this.stand) return;
    // am Ende seines Wegs kehrt er um: schon vorher Platz lassen
    let l = rest, x = this.stand.x, z = this.stand.z;
    for (const p of this.weg) { l += Math.hypot(p[0] - x, p[1] - z); x = p[0]; z = p[1]; if (l > 1) return; }
    this.wendet = 0.5; this.wx = x; this.wz = z;
  }
  /** Wo steht das Gespann (rechts der Wegmitte; an engen Stellen von der Hauswand weggerückt)? */
  readonly ort: Lage = { x: 0, z: 0, s: 0, c: 1 };
  /** Lagen, die es auf dem nächsten Stück Weg einnimmt (die jetzige, dann alle STUFE Felder), bis zur nächsten Kehre */
  lagen(weit: number, aus: Lage[]): Lage[] {
    aus.length = 0; aus.push(this.ort);
    let x = this.x, z = this.z, rx = this.ort.s, rz = this.ort.c, bis = STUFE, weg = 0;
    const weiter = (px: number, pz: number): boolean => {
      const l = Math.hypot(px - x, pz - z);
      if (l < 1e-6) return true;
      const nx = (px - x) / l, nz = (pz - z) / l;
      if (weg > 0.015 && nx * rx + nz * rz < -0.3) return false;
      rx = nx; rz = nz;
      for (; bis <= weg + l && bis <= weit; bis += STUFE) aus.push({ x: x + nx * (bis - weg), z: z + nz * (bis - weg), s: nx, c: nz });
      weg += l; x = px; z = pz;
      return weg < weit;
    };
    if (this.spur.every((p) => !p.sprung && weiter(p.x, p.z))) this.weg.every((p) => weiter(p[0], p[1]));
    // vor einer Kurve schaut es schon in die neue Richtung (wie in weiter()); rechts der Wegmitte
    for (let i = 1; i < aus.length; i++) {
      const l = aus[i], v = aus[Math.min(aus.length - 1, i + 2)], dx = v.x - l.x, dz = v.z - l.z, n = Math.hypot(dx, dz);
      if (n > 1e-3) { l.s = dx / n; l.c = dz / n; }
    }
    for (let i = 1; i < aus.length; i++) { const l = aus[i]; l.x -= l.c * RECHTS; l.z += l.s * RECHTS; }
    return aus;
  }
  /** Wo kehrt er als Nächstes um, und wie weit ist es bis dorthin? (null = nicht auf dem nächsten Stück) */
  kehrpunkt(weit: number): [number, number, number] | null {
    let x = this.x, z = this.z, rx = 0, rz = 0, weg = 0, aus = false;
    const weiter = (px: number, pz: number): boolean => {
      const l = Math.hypot(px - x, pz - z);
      if (l < 1e-6) return true;
      const nx = (px - x) / l, nz = (pz - z) / l;
      if (weg > 0.015 && nx * rx + nz * rz < -0.3) { aus = true; return false; }
      rx = nx; rz = nz; weg += l; x = px; z = pz;
      return weg < weit;
    };
    if (this.spur.every((p) => !p.sprung && weiter(p.x, p.z)) && this.weg.every((p) => weiter(p[0], p[1]))) aus = this.kehrt && weg < weit;
    return aus ? [x, z, weg] : null;
  }
  /** Punkt ein Stück voraus, höchstens bis zur nächsten Kehre */
  private voraus(d: number): [number, number] {
    let x = this.x, z = this.z, rx = 0, rz = 0, weg = 0;
    this.kehre = 9;
    for (const p of this.spur) {
      if (p.sprung) break;
      const l = Math.hypot(p.x - x, p.z - z);
      if (l > 1e-6) {
        const nx = (p.x - x) / l, nz = (p.z - z) / l;
        if (weg > 0.015 && nx * rx + nz * rz < -0.3) { this.kehre = weg; break; }
        rx = nx; rz = nz; weg += l;
      }
      if (l >= d) return [x + ((p.x - x) * d) / l, z + ((p.z - z) * d) / l];
      d -= l; x = p.x; z = p.z;
    }
    return [x, z];
  }
  weiter(dt: number) {
    // unsichtbar: sofort dorthin, wo er wieder auftaucht
    while (this.spur.length && (!this.an || this.spur[0].sprung)) {
      if (this.spur[0].sprung) this.an = false;
      if (this.spur[0].an && this.platz < 9) return; // dort steht noch ein anderer: erst zeigen, wenn Platz ist
      const p = this.spur.shift()!;
      this.x = p.x; this.z = p.z; this.g = p.g; this.v = 0;
      if (p.an && !this.an) this.frisch = true; // erst zeigen, wenn die Fahrtrichtung feststeht
      this.an = p.an;
    }
    if (dt <= 0 || !this.an) return;
    this.v = Math.min(this.v, this.platz * 10); // er bremst rechtzeitig, bevor er den anderen erreicht
    const rest = this.rest(), [vx, vz] = this.voraus(0.28);
    let d = 0;
    if (Math.hypot(vx - this.x, vz - this.z) > 0.03) {
      d = Math.atan2(vx - this.x, vz - this.z) - this.dreh; d -= Math.round(d / (Math.PI * 2)) * Math.PI * 2;
      if (d < -1.9) d += Math.PI * 2; // umkehren immer links herum: ein Bogen auf die andere Wegseite
      if (this.frisch) { this.dreh = Math.atan2(vx - this.x, vz - this.z); d = 0; this.frisch = false; this.v = this.soll; }
      // rechts herum nur so schnell, wie er in Blickrichtung wirklich vorankommt (er fährt rechts der Mitte, sonst rollte er dabei rückwärts oder seitlich)
      const m = Math.max(-Math.min(6.5, 0.1 + ((Math.min(this.v, rest / dt) * Math.max(0.35, Math.cos(d))) / RECHTS) * 0.85), Math.min(6.5, d * 11)) * dt;
      this.dreh += Math.abs(m) > Math.abs(d) ? d : m;
    }
    const steht = this.halt > 0.3, abstand = steht ? 0 : 0.28;
    let v = Math.max(0, Math.min(Math.max(1.5, this.soll) * 1.35, (steht ? 1 : this.soll) + (rest - abstand) * 2.5));
    v = Math.min(v, 0.3 + this.kehre * 4);
    this.wende(Math.abs(d) > 1.2 || this.kehre < 0.35, rest, dt);
    v = Math.min(v, this.platz * 7);
    if (d > 1.2) v = this.v = 0; else if (d < -1.2) v = Math.min(v, 0.5); // erst wenden
    if (rest > 8) v = rest / dt;
    this.v += (v - this.v) * Math.min(1, dt * 14);
    let s = Math.min(rest, (v > 9 ? v : this.v) * dt, this.platz);
    while (this.spur.length && !this.spur[0].sprung) {
      const p = this.spur[0], l = Math.hypot(p.x - this.x, p.z - this.z);
      if (l > s + 1e-6) { if (l > 0) { this.x += ((p.x - this.x) * s) / l; this.z += ((p.z - this.z) * s) / l; } break; }
      s -= l; this.x = p.x; this.z = p.z; this.g = p.g; this.spur.shift();
      if (!p.an) { this.an = false; break; }
    }
  }
  /** so weit ist er gerade zur Seite gerückt, um einen anderen vorbeizulassen */
  ax = 0; az = 0;
  /** gerade aufgetaucht: Die Fahrtrichtung ist noch nicht bekannt, der Karren noch nicht zu sehen */
  frisch = false;
}
/** Platz von Zieher und Radachse vor bzw. hinter der Mitte (Felder): zusammen reichen sie nirgends weiter als CART_REACH */
const ZIEHER = 0.2;
/** Alle fahren rechts der Wegmitte (Felder): So kommen zwei Karren aneinander vorbei, statt durcheinander hindurchzufahren */
const RECHTS = 0.19;
/** Abstand der Lagen beim Vorausschauen und wie weit ein Karren vorausschaut (Felder) */
const STUFE = 0.12, SICHT = 1.2;
/** längster Rechenschritt (s Spielzeit) */
const TAKT = 0.034;
/** Abstand zwischen zwei Gespannen, deren Wege sich kreuzen bzw. die gerade aneinander vorbeifahren (der Umriss hat schon etwas Luft); so weit darf das Bild höchstens hinter dem Spiel zurückbleiben, wenn einer den anderen vorlässt */
const LUFT = 0.015, STREIF = -0.01, GEDULD = 2.6;

/** so weit vor der Stelle zum Umkehren wartet einer, bis sie frei ist */
const PLATZ_ZUM_WENDEN = 0.8;
/** Ausweichen zur Seite: ab so wenig Luft, so schnell (Felder je Sekunde), höchstens so weit */
const SEITLICH = 0.02, RUECKT = 0.8, AUSWEICHEN = 0.16;

export class CartLayer {
  private fahrten = new Map<number, Fahrt>();
  group = new THREE.Group();
  private meshes = new Map<number, THREE.Mesh>();
  private geoEmpty = cartGeometry(false);
  private geoFull = cartGeometry(true);
  private mat = buildingMaterial({ shadowSide: THREE.FrontSide }); // (L4) Schatten setzt direkt am Fuß an
  private last = new Map<number, [number, number]>();

  constructor(private g: Game, private height: (x: number, z: number) => number, readonly figuren?: FigurenEbene) {}

  setGame(g: Game, height: (x: number, z: number) => number) {
    this.g = g; this.height = height;
    for (const m of this.meshes.values()) this.group.remove(m);
    this.meshes.clear(); this.last.clear(); this.fahrten.clear();
  }
  /** Wo ist dieser Karren im Bild gerade? (für Tests) */
  wo(id: number) { const f = this.fahrten.get(id); return f && f.an && !f.frisch ? { x: f.ort.x, z: f.ort.z, dreh: f.dreh, g: f.g } : null; }

  update(t: number) {
    const alive = new Set<number>(), E = this.figuren, modell = !!E && E.bereit(BERUFE.karren.art, BERUFE.karren.dazu), wartet = !modell && !!E?.kommt(BERUFE.karren.art, BERUFE.karren.dazu);
    for (const c of this.g.carts) {
      alive.add(c.id);
      let m = this.meshes.get(c.id);
      if (!m) {
        m = new THREE.Mesh(this.geoEmpty, this.mat);
        m.castShadow = true;
        m.scale.setScalar(1.4);
        this.group.add(m);
        this.meshes.set(c.id, m);
      }
      const was = m.userData.an === true;
      const k = this.g.idx(Math.floor(c.x), Math.floor(c.y));
      // nie in einem Gebäude zeigen (Übergabe an einem direkt angrenzenden Betrieb, abgerissener Weg …) – Tore sind offen
      const occ = this.g.occ[k] ? this.g.byId.get(this.g.occ[k]) : undefined;
      const inside = !!occ && !BUILDINGS[occ.type].gate;
      m.visible = c.state !== 'idle' && !inside && this.g.seen[k] === 1;
      m.userData.an = m.visible;
      m.geometry = c.n > 0 ? this.geoFull : this.geoEmpty;
      const [cx, cy] = this.g.ip(c);
      const prev = this.last.get(c.id);
      let moving = false;
      if (m.visible && !was && c.path.length) {
        // taucht (wieder) auf: gleich in Fahrtrichtung schauen statt sich erst herumzudrehen
        const [tx, ty] = c.path[0];
        if (Math.hypot(tx - c.x, ty - c.y) > 1e-3) m.rotation.y = Math.atan2(tx - c.x, ty - c.y);
      } else if (prev) {
        const dx = cx - prev[0], dz = cy - prev[1];
        if (dx * dx + dz * dz > 1e-7) {
          moving = true;
          // sanft in die neue Richtung drehen
          let d = Math.atan2(dx, dz) - m.rotation.y;
          while (d > Math.PI) d -= Math.PI * 2;
          while (d < -Math.PI) d += Math.PI * 2;
          m.rotation.y += d * 0.3;
        }
      }
      this.last.set(c.id, [cx, cy]);
      const bob = m.visible && moving ? Math.abs(Math.sin(t * 9 + c.id)) * 0.015 : 0;
      m.position.set(cx, Math.max(this.height(cx, cy), 0.05) + 0.03 + bob, cy);
      if (wartet) m.visible = false; // Modell lädt noch
      if (modell) {
        const an = m.visible;
        m.visible = false;
        let f = this.fahrten.get(c.id);
        if (!f) this.fahrten.set(c.id, (f = new Fahrt()));
        f.weg = c.path; f.kehrt = c.state === 'hin';
        this.unterwegs.push({ id: c.id, f, x: cx, z: cy, an, g: c.n > 0 ? c.g : null });
      }
    }
    if (modell) this.fahre(E!.dt);
    for (const [id, m] of this.meshes) if (!alive.has(id)) { this.group.remove(m); this.meshes.delete(id); this.last.delete(id); this.fahrten.delete(id); }
  }

  private unterwegs: { id: number; f: Fahrt; x: number; z: number; an: boolean; g: GoodId | null; weg?: boolean }[] = [];
  /**
   * Alle ein Bild weiter. Im Zeitraffer (und wenn das Bild stockt) kommt ein Karren je Bild weit voran: Dann rechnen alle in
   * mehreren kleinen Schritten, sonst führen sie einander in die Seite, bevor sie einander sehen.
   */
  private fahre(dt: number) {
    const L = this.unterwegs, n = Math.min(8, Math.max(1, Math.ceil(dt / TAKT)));
    for (let i = 1; i <= n; i++) for (const u of L) {
      const f = u.f, da = f.an;
      f.merkeTeil(u.x, u.z, u.an, u.g, dt / n, n - i + 1);
      if (u.weg) continue; // eben im Haus verschwunden: frühestens im nächsten Bild wieder zu sehen
      if (dt > 0) this.vortritt(u.id, f, dt / n);
      f.weiter(dt / n);
      if (da && !f.an) u.weg = true;
      this.richte(f);
      if (dt > 0) this.ruecke(u.id, f, dt / n);
    }
    for (const u of L) if (u.f.an && !u.f.frisch) this.zeige(u.id, u.f);
    L.length = 0;
  }
  /**
   * Kommt ihm an einer Ecke doch einer zu nahe (wer abbiegt, schwenkt aus), weicht er ein kleines Stück zur Seite aus, der andere
   * auch; danach rückt er langsam wieder an seinen Platz.
   */
  private ruecke(id: number, f: Fahrt, dt: number) {
    let px = 0, pz = 0;
    if (f.an && !f.frisch) for (const [k, o] of this.fahrten) {
      if (k === id || !o.an || o.frisch || Math.abs(o.ort.x - f.ort.x) > 1 || Math.abs(o.ort.z - f.ort.z) > 1) continue;
      for (const a of TEILE) for (const b of TEILE) {
        const t = tiefe(f.ort, a, o.ort, b, SEITLICH);
        if (t <= 0) continue;
        // entlang der kürzesten Richtung hinaus
        const [x, z] = hinaus(f.ort, a, o.ort, b, t, SEITLICH);
        if (Math.abs(x * t) > Math.abs(px)) px = x * t;
        if (Math.abs(z * t) > Math.abs(pz)) pz = z * t;
      }
    }
    const l = Math.hypot(px, pz);
    if (l > 0) { const w = Math.min(l, RUECKT * dt) / l; f.ax += px * w; f.az += pz * w; }
    else { const w = Math.exp(-dt * 2.5); f.ax *= w; f.az *= w; }
    const m = Math.hypot(f.ax, f.az);
    if (m > AUSWEICHEN) { f.ax *= AUSWEICHEN / m; f.az *= AUSWEICHEN / m; }
    if (l > 0) this.richte(f);
  }
  private meine: Lage[] = []; private seine: Lage[] = [];
  /**
   * Wie weit kann er fahren, ohne einem anderen zu nahe zu kommen? Er hält Abstand zum Vordermann, wartet, bis ein Wendender
   * herum ist, und lässt an Kreuzungen und Ecken den vor, der näher daran ist. Nur das Bild wartet, das Spiel rechnet weiter.
   */
  private vortritt(id: number, f: Fahrt, dt: number) {
    f.platz = 9;
    if (!f.an) { // taucht er gleich auf? Nur, wenn dort niemand steht (aber nicht ewig warten)
      const p = f.spur.find((q) => q.an);
      f.wartet = p ? f.wartet + dt : 0;
      if (p && f.wartet > 0 && f.wartet < 4) for (const o of this.fahrten.values()) {
        if (o === f || !o.an || Math.hypot(o.x - p.x, o.z - p.z) > SICHT * 2) continue;
        if (o.lagen(SICHT, this.seine).some((l) => Math.hypot(l.x - p.x, l.z - p.z) < 0.8)) { f.platz = 0; break; }
      }
      return;
    }
    f.wartet = 0;
    if (f.frisch) return;
    const rest = f.rest();
    const M = this.meine, S = this.seine; let da = false;
    const kp = f.kehrpunkt(SICHT);
    for (const [k, o] of this.fahrten) {
      if (k === id || !o.an || o.frisch || Math.abs(o.x - f.x) > SICHT * 2 || Math.abs(o.z - f.z) > SICHT * 2) continue;
      if (!da) { f.lagen(SICHT, M); da = true; }
      // Wo kreuzen sich die beiden Wege? ich, er = Stelle, an der es für den einen und den anderen eng wird
      o.lagen(SICHT, S);
      let ich = 99, er = 99;
      for (let i = 0; i < M.length; i++) for (let j = 0; j < S.length && (i < ich || j < er); j++) if (steckt(M[i], S[j], LUFT) > 0) { ich = Math.min(ich, i); er = Math.min(er, j); }
      // wen der andere vorlässt, der zwängt sich zur Not knapp an ihm vorbei, statt dass beide voreinander stehen bleiben
      const eng = o.laesst === id && f.laesst !== k ? STREIF - 0.05 : STREIF, jetzt = steckt(f.ort, o.ort, eng);
      // Wer näher an der Engstelle ist, fährt; der andere hält davor
      const gleich = f.ort.s * o.ort.s + f.ort.c * o.ort.c > 0.5;
      if (rest > (gleich ? GEDULD * 2 : GEDULD)) continue; // lange genug gewartet
      // (einmal entschieden, bleibt es dabei; fahren beide in dieselbe Richtung, geht der Vordere voran)
      const v = er - ich + (o.laesst === id ? 3 : f.laesst === k ? -3 : 0), hinten = (o.ort.x - f.ort.x) * (f.ort.s + o.ort.s) + (o.ort.z - f.ort.z) * (f.ort.c + o.ort.c) > 0;
      // stehe ich da, wo der andere gleich umkehren will, fahre ich zuerst weg (er wartet davor)
      const ko = o.kehrpunkt(SICHT), raus = !!ko && ko[2] > 0.12 && this.imSchwenk(f.ort, ko) && !(kp && this.imSchwenk(o.ort, kp)) && !(gleich && hinten);
      const vor = !raus && ich < 99 && (gleich ? hinten : ich === 0 ? er === 0 && (f.laesst === k || (o.laesst !== id && k < id)) : er === 0 || v < 0 || (v === 0 && k < id));
      if (vor) f.laesst = k; else if (f.laesst === k) f.laesst = 0;
      if (vor && jetzt <= 0) f.platz = Math.min(f.platz, Math.max(0, ich - 1) * STUFE);
      const mitte = [o.wx, o.wz] as const;
      // Dort, wo er gleich umkehren will, steht noch einer: davor warten, bis der weg ist (der andere fährt auf seiner Seite an ihm vorbei)
      if (kp && kp[2] > 0.12 && this.imSchwenk(o.ort, kp) && !(gleich && !hinten)) f.platz = Math.min(f.platz, Math.max(0, kp[2] - PLATZ_ZUM_WENDEN));
      const um = o.wendet > 0 && !this.imSchwenk(f.ort, mitte);
      for (let i = 1; i < M.length && (i - 1) * STUFE < f.platz; i++) {
        const t = steckt(M[i], o.ort, eng);
        if (t > 0 && t > jetzt - 0.01) { f.platz = Math.min(f.platz, Math.max((i - 1) * STUFE, i * STUFE - t)); break; }
        if (um && this.imSchwenk(M[i], mitte)) { f.platz = Math.min(f.platz, (i - 1) * STUFE); break; }
      }
    }
  }
  /** Steht eines hier in dem Quadrat, in dem ein anderes beim Umkehren um diesen Punkt herumschwenkt? */
  private imSchwenk(l: Lage, [x, z]: readonly [number, number, ...number[]]): boolean {
    const m: Lage = { x, z, s: 0, c: 1 };
    return tiefe(l, TEILE[0], m, SCHWENK, 0) > 0 || tiefe(l, TEILE[1], m, SCHWENK, 0) > 0;
  }
  /** Lage des Gespanns im Bild: rechts der Wegmitte; ragte beim Wenden eine Ecke in ein Gebäude, rückt es um dieses Stück davon weg */
  private richte(f: Fahrt) {
    const o = f.ort, g = this.g; o.s = Math.sin(f.dreh); o.c = Math.cos(f.dreh);
    o.x = f.x - o.c * RECHTS + f.ax; o.z = f.z + o.s * RECHTS + f.az;
    const wx = Math.floor(f.x), wz = Math.floor(f.z);
    for (let v = 0; v < 2; v++) {
      let xp = 0, xm = 0, zp = 0, zm = 0;
      for (const [a, b, w] of PLATZ) for (const l of [a, b]) for (const q of [w, -w]) {
        const x = o.x + o.c * q + o.s * l, z = o.z - o.s * q + o.c * l, kx = Math.floor(x), kz = Math.floor(z);
        if ((kx === wx && kz === wz) || !g.inMap(kx, kz) || begehbar(g, g.idx(kx, kz))) continue;
        const dx = kx < wx ? kx + 1 - x : kx > wx ? kx - x : 9, dz = kz < wz ? kz + 1 - z : kz > wz ? kz - z : 9; // zurück auf das Wegfeld
        if (Math.abs(dx) <= Math.abs(dz)) { xp = Math.max(xp, dx); xm = Math.min(xm, dx); } else { zp = Math.max(zp, dz); zm = Math.min(zm, dz); }
      }
      if (!xp && !xm && !zp && !zm) return;
      o.x += xp + xm; o.z += zp + zm;
    }
  }

  /** Karrenzieher und Karren: ein festes Gespann, das sich um seine Mitte dreht; Schritte und Räder folgen der gefahrenen Strecke */
  private zeige(id: number, f: Fahrt) {
    const E = this.figuren!, B = BERUFE.karren, { x, z, s, c } = f.ort, voll = f.g !== null;
    const mann = E.figur(B.art, id)!, K = mann.art.meta.karren, achse = ZIEHER + (K?.versatz[2] ?? -0.68) * mann.art.massstab;
    mann.ort(x + s * ZIEHER, z + c * ZIEHER, f.dreh, undefined, true);
    const faehrt = mann.strecke > 1e-4;
    if (faehrt) { if (voll) mann.geht('ziehen', 'traben'); else mann.geht('ziehen_leer', 'traben_leer'); } else mann.tut('stehen');
    const wagen = E.figur(B.dazu, id)!.ort(x + s * achse, z + c * achse, f.dreh, undefined, true), was = ladungFuer(f.g);
    for (const l of wagen.art.meta.ladung ?? []) wagen.teil(l, voll && l === was);
    const rollen = voll ? 'rollen_schwer' : 'rollen';
    if (wagen.strecke > 1e-4 || !wagen.bew) wagen.geht(rollen); else wagen.tut(wagen.bew.name, wagen.zeit); // im Stehen drehen sich die Räder nicht
  }
}
