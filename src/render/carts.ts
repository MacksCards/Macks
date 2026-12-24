// Marktkarren: Der Karrenzieher zieht seinen zweirädrigen Karren über die Wege, darauf liegt, was er geholt hat.
// Bis die Modelle geladen sind, vertritt sie eine einfache Figur.
import * as THREE from 'three';
import { BUILDINGS } from '../data';
import type { GoodId } from '../data';
import { Game } from '../game';
import { Builder, M } from './kit';
import { buildingMaterial } from './materials';
import { BERUFE } from './figuren';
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

  /** Stand des Spiels anhängen */
  merke(x: number, z: number, an: boolean, g: GoodId | null, dt: number) {
    const l = this.stand, s = l ? Math.hypot(x - this.sx, z - this.sz) : 9, sprung = s > 1;
    this.sx = x; this.sz = z;
    if (dt > 0) {
      this.halt = s > 1e-4 && !sprung ? 0 : this.halt + dt;
      if (this.halt > 0.02) this.soll *= Math.exp(-dt * 6); else if (!sprung) this.soll += (s / dt - this.soll) * Math.min(1, dt * 8);
    }
    if (!l || sprung || Math.hypot(x - l.x, z - l.z) > 0.015 || l.an !== an || l.g !== g) this.spur.push(this.stand = { x, z, an, g, sprung });
    if (this.spur.length > 400) this.spur.splice(0, 200);
  }
  /** so weit liegt das Bild hinter dem Spiel zurück (bis zum nächsten Sprung) */
  private rest(): number { let l = 0, x = this.x, z = this.z; for (const p of this.spur) { if (p.sprung) break; l += Math.hypot(p.x - x, p.z - z); x = p.x; z = p.z; } return l; }
  /** Weg bis zur nächsten Kehre (dort hält er und dreht um) */
  private kehre = 9;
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
      const p = this.spur.shift()!;
      if (p.sprung) this.an = false;
      this.x = p.x; this.z = p.z; this.g = p.g; this.v = 0;
      if (p.an && !this.an) this.frisch = true; // erst zeigen, wenn die Fahrtrichtung feststeht
      this.an = p.an;
    }
    if (dt <= 0 || !this.an) return;
    const rest = this.rest(), [vx, vz] = this.voraus(0.28);
    let d = 0;
    if (Math.hypot(vx - this.x, vz - this.z) > 0.03) {
      d = Math.atan2(vx - this.x, vz - this.z) - this.dreh; d -= Math.round(d / (Math.PI * 2)) * Math.PI * 2;
      if (d < -2.6) d += Math.PI * 2; // umkehren immer links herum: ein Bogen auf die andere Wegseite
      if (this.frisch) { this.dreh += d; d = 0; this.frisch = false; this.v = this.soll; }
      // rechts herum nur so schnell, wie er in Blickrichtung wirklich vorankommt (er fährt rechts der Mitte, sonst rollte er dabei rückwärts oder seitlich)
      const m = Math.max(-Math.min(6.5, 0.1 + ((Math.min(this.v, rest / dt) * Math.max(0.35, Math.cos(d))) / RECHTS) * 0.85), Math.min(6.5, d * 11)) * dt;
      this.dreh += Math.abs(m) > Math.abs(d) ? d : m;
    }
    const steht = this.halt > 0.3, abstand = steht ? 0 : 0.28;
    let v = Math.max(0, Math.min(Math.max(1.5, this.soll) * 1.35, (steht ? 1 : this.soll) + (rest - abstand) * 2.5));
    v = Math.min(v, 0.3 + this.kehre * 4);
    if (d > 1.2) v = this.v = 0; else if (d < -1.2) v = Math.min(v, 0.5); // erst wenden
    if (rest > 4) v = rest / dt;
    this.v += (v - this.v) * Math.min(1, dt * 14);
    let s = Math.min(rest, (v > 9 ? v : this.v) * dt);
    while (this.spur.length && !this.spur[0].sprung) {
      const p = this.spur[0], l = Math.hypot(p.x - this.x, p.z - this.z);
      if (l > s + 1e-6) { if (l > 0) { this.x += ((p.x - this.x) * s) / l; this.z += ((p.z - this.z) * s) / l; } break; }
      s -= l; this.x = p.x; this.z = p.z; this.g = p.g; this.spur.shift();
      if (!p.an) { this.an = false; break; }
    }
  }
  /** gerade aufgetaucht: Die Fahrtrichtung ist noch nicht bekannt, der Karren noch nicht zu sehen */
  frisch = false;
}
/** Platz von Zieher und Radachse vor bzw. hinter der Mitte (Felder): zusammen reichen sie nirgends weiter als CART_REACH */
const ZIEHER = 0.2;
/** Alle fahren rechts der Wegmitte (Felder): So kommen zwei Karren aneinander vorbei, statt durcheinander hindurchzufahren */
const RECHTS = 0.19;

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
  wo(id: number) { const f = this.fahrten.get(id); return f && f.an && !f.frisch ? { x: f.x - Math.cos(f.dreh) * RECHTS, z: f.z + Math.sin(f.dreh) * RECHTS, dreh: f.dreh, g: f.g } : null; }

  update(t: number) {
    const alive = new Set<number>(), E = this.figuren, modell = !!E && E.bereit(BERUFE.karren.art, BERUFE.karren.dazu);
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
      if (modell) {
        const an = m.visible;
        m.visible = false;
        let f = this.fahrten.get(c.id);
        if (!f) this.fahrten.set(c.id, (f = new Fahrt()));
        f.merke(cx, cy, an, c.n > 0 ? c.g : null, E!.dt);
        f.weiter(E!.dt);
        if (f.an && !f.frisch) this.zeige(c.id, f);
      }
    }
    for (const [id, m] of this.meshes) if (!alive.has(id)) { this.group.remove(m); this.meshes.delete(id); this.last.delete(id); this.fahrten.delete(id); }
  }

  /** Karrenzieher und Karren: ein festes Gespann, das sich um seine Mitte dreht; Schritte und Räder folgen der gefahrenen Strecke */
  private zeige(id: number, f: Fahrt) {
    const E = this.figuren!, B = BERUFE.karren, s = Math.sin(f.dreh), c = Math.cos(f.dreh), voll = f.g !== null;
    const mann = E.figur(B.art, id)!, K = mann.art.meta.karren, achse = ZIEHER + (K?.versatz[2] ?? -0.68) * mann.art.massstab;
    const x = f.x - c * RECHTS, z = f.z + s * RECHTS;
    mann.ort(x + s * ZIEHER, z + c * ZIEHER, f.dreh, undefined, true);
    const faehrt = mann.strecke > 1e-4;
    if (faehrt) { if (voll) mann.geht('ziehen', 'traben'); else mann.geht('ziehen_leer', 'traben_leer'); } else mann.tut('stehen');
    const wagen = E.figur(B.dazu, id)!.ort(x + s * achse, z + c * achse, f.dreh, undefined, true), was = ladungFuer(f.g);
    for (const l of wagen.art.meta.ladung ?? []) wagen.teil(l, voll && l === was);
    const rollen = voll ? 'rollen_schwer' : 'rollen';
    if (wagen.strecke > 1e-4 || !wagen.bew) wagen.geht(rollen); else wagen.tut(wagen.bew.name, wagen.zeit); // im Stehen drehen sich die Räder nicht
  }
}
