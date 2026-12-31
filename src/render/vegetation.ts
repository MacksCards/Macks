// Bäume und Gras mit Wind. Viele Exemplare werden als "Instanzen" gezeichnet
// (eine Vorlage, tausendfach platziert) – das bleibt auf dem iPhone flüssig.
//
// Damit nur gezeichnet wird, was man sieht, ist die Welt in Blöcke zu 16 × 16 Feldern geteilt.
// Jeder Block hat eigene Gruppen mit einer Hüllkugel (unsichtbare Kugel um den Block): liegt sie
// außerhalb des Bildes, lässt three.js den Block von selbst weg. In der Ferne wird gespart:
// kein Gras, nur jeder zweite Baum (dafür etwas größer), ganz weit weg einfache Baumformen.
// Ändert sich etwas (Roden, Bauen, Entdecken), wird nur der betroffene Block neu aufgebaut.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { BUILDINGS } from '../data';
import { Game } from '../game';
import { T } from '../world';
import { LAND_Y, Terrain } from './terrain';
import { baumfrei, dorfAnlagen, grasfrei, type Anlage } from './dorfplan';
import { nestAnlage } from './nestplan';
import { feldUni } from './feldbild';
import { laubbaum, nadelbaum, palme, treeMaterials, placeClear, Lod } from './trees';

export const windTime = { value: 0 };

/** Felder je Block (Seitenlänge) */
const B = 16;
/** Fern-Blöcke fassen 2 × 2 Blöcke zusammen (32 × 32 Felder): weniger Zeichenaufrufe in der Ferne */
const FB = 2;
/**
 * Abstände (wie Kamera-Zoom): bis hier Bäume in voller Schönheit (sonst mittlere Detailstufe), ab hier kein Gras,
 * ab hier jeder zweite Baum, ab hier einfache Formen; Schatten bis hier
 */
export const VEG_LOD = { nah: 18, gras: 25, halb: 45, fern: 70, schatten: 35 };
/** Bäume der halben Dichte etwas größer, damit der Wald gleich dicht wirkt */
const HALF_SCALE = 1.3;
/**
 * Bäume an Wegen: der Stamm bleibt mindestens so weit (Felder) von der Wegkante weg, und die Krone darf
 * höchstens so weit über die Kante ragen. Kronen-Halbmesser je Art bei Größe 1 (Nadel 1, Nadel 2, Laub, Palme).
 */
const ROAD_TRUNK = 0.45, ROAD_OVER = 0.06, CROWN = [0.5, 0.5, 0.5, 0.7];
/** Grasbüschel bleiben so weit vom Weg weg (sonst stehen sie auf den Pflastersteinen) */
const ROAD_TUFT = 0.1;
/** Ferne Blöcke zählen etwas weiter weg, als sie sind (Bäume dort sind klein und verdecken sich gegenseitig) */
const FAR_K = 1.6;

function paint(g: THREE.BufferGeometry, fn: (x: number, y: number, z: number) => [number, number, number]) {
  const geo = g.index ? g.toNonIndexed() : g;
  if (geo.attributes.uv) geo.deleteAttribute('uv');
  const p = geo.attributes.position;
  const col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) col.set(fn(p.getX(i), p.getY(i), p.getZ(i)), i * 3);
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return geo;
}

const lin = (hex: number) => { const c = new THREE.Color(hex); return [c.r, c.g, c.b] as [number, number, number]; };

function tuft(): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [];
  const base = lin(0x24410f), tip = lin(0x7f9a3a);
  for (let k = 0; k < 4; k++) {
    const g = new THREE.PlaneGeometry(0.04, 0.16, 1, 1);
    const pos = g.attributes.position;
    for (let i = 0; i < pos.count; i++) if (pos.getY(i) > 0.07) pos.setX(i, pos.getX(i) * 0.15);
    g.translate(0, 0.08, 0);
    g.rotateZ((k - 2) * 0.22);
    g.rotateY(k * 1.3);
    g.translate(Math.cos(k * 2.1) * 0.03, 0, Math.sin(k * 2.1) * 0.03);
    parts.push(paint(g, (_x, y) => { const t = Math.min(1, y / 0.16); return [base[0] + (tip[0] - base[0]) * t, base[1] + (tip[1] - base[1]) * t, base[2] + (tip[2] - base[2]) * t]; }));
  }
  const m = mergeGeometries(parts)!;
  // Normalen nach oben → Gras wirkt von allen Seiten gleich hell
  const n = m.attributes.normal;
  for (let i = 0; i < n.count; i++) n.setXYZ(i, 0, 1, 0);
  return m;
}

function windMaterial(opts: THREE.MeshStandardMaterialParameters, strength: number, key: string) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.88, metalness: 0, ...opts });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uWind = windTime;
    sh.uniforms.uClearBox = placeClear.uClearBox;
    sh.uniforms.uFeld = feldUni.uFeld;
    sh.uniforms.uFN = feldUni.uFN;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform float uWind;
uniform sampler2D uFeld;
uniform float uFN;
uniform vec4 uClearBox;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{
  vec3 ip = vec3(0.0);
  #ifdef USE_INSTANCING
  ip = vec3(instanceMatrix[3][0], 0.0, instanceMatrix[3][2]);
  #endif
  float sway = sin(uWind * 1.7 + ip.x * 0.35 + ip.z * 0.27) * 0.6 + sin(uWind * 3.1 + ip.x * 0.9) * 0.4;
  float k = max(0.0, position.y) * max(0.0, position.y) * ${strength.toFixed(3)};
  transformed.x += sway * k;
  transformed.z += sway * k * 0.5;
  // Bau-Vorschau: Grasbüschel auf der Grundfläche ausblenden (dort liegt der farbige Rahmen)
  float inBox = step(uClearBox.x, ip.x) * step(ip.x, uClearBox.z) * step(uClearBox.y, ip.z) * step(ip.z, uClearBox.w);
  transformed *= 1.0 - inBox;
  // (L4) kein Büschel auf dem Ackerrand; auf abgegraster Weide kurz gefressen
  vec4 fb = texture2D(uFeld, ip.xz / uFN);
  transformed *= 1.0 - step(0.34, fb.r);
  transformed.y *= 1.0 - 0.72 * smoothstep(0.3, 0.95, fb.a);
}`);
  };
  m.customProgramCacheKey = () => key;
  return m;
}


/** Ein Waldbaum: wo er steht und wie groß er ausgewachsen ist; dazu seine Plätze in halber Dichte (hm/hi) und in der Ferne (sm/si) */
export interface TreeSlot {
  mesh: THREE.InstancedMesh; i: number; x: number; y: number; z: number; rot: number; s: number; sy: number; m: number;
  hm: THREE.InstancedMesh | null; hi: number; sm: THREE.InstancedMesh | null; si: number;
  /** Zusatzgröße in halber Dichte (am Weg 1: die Krone soll auch dann nicht über den Weg ragen) */
  hs: number;
}

/** Baumart: 0/1 Nadelbaum (zwei Formen), 2 Laubbaum, 3 Palme */
type Kind = 0 | 1 | 2 | 3;
/** Gruppe in halber Dichte und in der Ferne: Nadel, Laub, Palme */
const HK = [0, 0, 1, 2] as const;

/** Baum im Aufbau: Art, Farbton, zählt in halber Dichte mit? */
interface Plant { kind: Kind; x: number; y: number; z: number; rot: number; s: number; sy: number; m: number; r: number; g: number; b: number; half: boolean; tile: number; solo: boolean; hs: number; slot?: TreeSlot }

interface Block {
  bx: number; by: number; cx: number; cz: number;
  /** volle Dichte: Nadelbaum 1, Nadelbaum 2, Laubbaum, Palme (nah schön, sonst mittlere Detailstufe) */
  trees: (THREE.InstancedMesh | null)[];
  /** halbe Dichte, sparsamere Detailstufe: Nadel, Laub, Palme */
  half: (THREE.InstancedMesh | null)[];
  grass: THREE.InstancedMesh | null;
  plants: Plant[];
  dirty: boolean;
}

interface FarBlock {
  fx: number; fy: number; cx: number; cz: number;
  blocks: Block[];
  /** halbe Dichte, einfache Form für die Ferne: Nadel, Laub, Palme */
  simple: (THREE.InstancedMesh | null)[];
  dirty: boolean;
}

/** Größe je nach Reife: Setzling → ausgewachsener Baum */
const growth = (m: number) => 0.14 + 0.86 * Math.pow(m, 0.75);

const TMP = { m: new THREE.Matrix4(), q: new THREE.Quaternion(), v: new THREE.Vector3(), s: new THREE.Vector3(), up: new THREE.Vector3(0, 1, 0), c: new THREE.Color() };

/**
 * (L4) Pflanzstelle eines Setzlings: kleiner Erdhügel, schräger Pfahl und Bastschlaufe – so erkennt man auch von Weitem,
 * wo der Holzfäller nachgepflanzt hat, solange das Bäumchen noch klein ist.
 */
function pflanzstab(): THREE.BufferGeometry {
  const teile: THREE.BufferGeometry[] = [];
  const teil = (g: THREE.BufferGeometry, c: number, dunkelUnten = 1) => {
    const C = new THREE.Color(c), G = g.index ? g.toNonIndexed() : g; G.deleteAttribute('uv'); G.computeBoundingBox();
    const y0 = G.boundingBox!.min.y, y1 = G.boundingBox!.max.y;
    teile.push(paint(G, (_x, y) => { const t = dunkelUnten + (1 - dunkelUnten) * ((y - y0) / Math.max(1e-4, y1 - y0)); return [C.r * t, C.g * t, C.b * t]; }));
  };
  const erde = new THREE.SphereGeometry(0.105, 18, 6, 0, Math.PI * 2, 0, Math.PI / 2);
  { const p = erde.attributes.position; for (let i = 0; i < p.count; i++) { const f = 1 + 0.07 * Math.sin(Math.atan2(p.getZ(i), p.getX(i)) * 3 + 1); p.setXYZ(i, p.getX(i) * f, p.getY(i) * 0.3 * f, p.getZ(i) * f); } erde.computeVertexNormals(); }
  teil(erde, 0x8a6c4c, 0.8);
  const stab = new THREE.CylinderGeometry(0.011, 0.014, 0.46, 7); stab.translate(0, 0.2, 0); stab.rotateZ(-0.16); stab.translate(0.05, 0, 0.01);
  teil(stab, 0xa5835a, 0.6);
  const band = new THREE.TorusGeometry(0.032, 0.006, 5, 12); band.rotateX(Math.PI / 2 - 0.2); band.translate(0.045, 0.24, 0.005);
  teil(band, 0xcdb27e);
  return mergeGeometries(teile)!;
}
/** so viele Pflanzstäbe höchstens, bis zu dieser Reife stehen sie */
const STAB_MAX = 700, STAB_BIS = 0.32;

export class Vegetation {
  group = new THREE.Group();
  /** Formen je Detailstufe (0 nah, 1 mittel, 2 halbe Dichte, 3 fern) und Art (Nadel 1, Nadel 2, Laub, Palme) */
  private geo: THREE.BufferGeometry[][] = ([0, 1, 2, 3] as Lod[]).map((l) => [nadelbaum(1, l), nadelbaum(8, l), laubbaum(3, l), palme(5, l)]);
  private geoG = tuft();
  private trees = treeMaterials(windTime, 0.06, 'baum-wind');
  private treeMat = this.trees.mat;
  /** sparsame Qualität: auch nah nur die mittlere Detailstufe */
  private sparsam = false;
  private grassMat = windMaterial({ side: THREE.DoubleSide }, 3.5, 'gras-wind');
  private staebe = new THREE.InstancedMesh(pflanzstab(), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9 }), STAB_MAX);
  /** Bäume je Feld (für Wachsen/Fällen) */
  slots = new Map<number, TreeSlot[]>();
  /** einzelne Bäume auf Wiesen je Feld (damit Menschen und Tiere nicht durch den Stamm laufen) */
  readonly einzeln = new Map<number, { x: number; z: number }[]>();
  private blocks = new Map<number, Block>();
  private far = new Map<number, FarBlock>();
  private nb: number;
  private nf: number;
  /** Zwischenspeicher für Gras (Lage + Farbe), wird wiederverwendet */
  private gm = new Float32Array(16 * 1024);
  private gc = new Float32Array(3 * 1024);
  /** Messhilfe: wie viele Blöcke zuletzt neu aufgebaut wurden */
  rebuilt = 0;
  get material() { return this.treeMat; }
  /** Schattenmaterial der Bäume (Blätter ausgeschnitten, gleicher Wind) */
  get depthMaterial() { return this.trees.depth; }

  /** Detail wählen: sparsam = auch nahe Bäume in der mittleren Detailstufe */
  setDetail(sparsam: boolean) { this.sparsam = sparsam; }

  constructor(private g: Game, private terrain: Terrain) {
    this.nb = Math.ceil(g.size / B);
    this.nf = Math.ceil(this.nb / FB);
    // nur Blöcke anlegen, die eine Insel berühren
    for (const isl of g.islands) {
      for (let by = Math.floor(isl.y0 / B); by <= Math.floor(isl.y1 / B); by++)
        for (let bx = Math.floor(isl.x0 / B); bx <= Math.floor(isl.x1 / B); bx++) this.block(bx, by).dirty = true;
    }
    this.staebe.count = 0; this.staebe.castShadow = this.staebe.receiveShadow = true; this.staebe.frustumCulled = false;
    this.group.add(this.staebe);
    this.flush();
  }

  /** (L4) Pflanzstäbe an den jungen Bäumchen rings um die Holzfäller neu setzen (wilder Jungwuchs bekommt keine) */
  private stecken() {
    const S = this.staebe, g = this.g, da = new Set<number>();
    let n = 0;
    for (const b of g.buildings) {
      if (BUILDINGS[b.type].harvest?.res !== 'baum' || !g.seen[g.idx(b.x, b.y)]) continue;
      for (const k of g.workTiles(b.type, b.x, b.y)) {
        const list = this.slots.get(k);
        if (!list || list[0].m >= STAB_BIS || da.has(k)) continue;
        da.add(k);
        for (const t of list) {
          if (n >= STAB_MAX) break;
          TMP.m.compose(TMP.v.set(t.x, t.y + 0.02, t.z), TMP.q.setFromAxisAngle(TMP.up, t.rot), TMP.s.set(1, 1, 1));
          S.setMatrixAt(n++, TMP.m);
        }
      }
    }
    if (!n && !S.count) return;
    S.count = n;
    S.instanceMatrix.clearUpdateRanges(); S.instanceMatrix.addUpdateRange(0, n * 16); S.instanceMatrix.needsUpdate = true;
  }

  private block(bx: number, by: number): Block {
    const key = by * this.nb + bx;
    let b = this.blocks.get(key);
    if (b) return b;
    b = { bx, by, cx: bx * B + B / 2, cz: by * B + B / 2, trees: [null, null, null, null], half: [null, null, null], grass: null, plants: [], dirty: true };
    this.blocks.set(key, b);
    const fx = Math.floor(bx / FB), fy = Math.floor(by / FB), fk = fy * this.nf + fx;
    let f = this.far.get(fk);
    if (!f) {
      f = { fx, fy, cx: fx * B * FB + (B * FB) / 2, cz: fy * B * FB + (B * FB) / 2, blocks: [], simple: [null, null, null], dirty: true };
      this.far.set(fk, f);
    }
    f.blocks.push(b);
    return b;
  }

  /** Feld hat sich geändert (Wald, Weg, Gebäude, entdeckt): sein Block wird beim nächsten flush() neu aufgebaut */
  markTile(k: number) {
    const N = this.g.size;
    if (this.g.islandOf[k] < 0 && !this.slots.has(k)) return; // Wasser ohne Pflanzen
    const x = k % N, y = (k / N) | 0;
    this.block(Math.floor(x / B), Math.floor(y / B)).dirty = true;
    // Bäume auf den Nachbarfeldern rücken vom Weg weg: liegt das Feld am Blockrand, auch den Nachbarblock neu
    const bx0 = Math.floor(Math.max(0, x - 2) / B), bx1 = Math.floor(Math.min(N - 1, x + 2) / B);
    const by0 = Math.floor(Math.max(0, y - 2) / B), by1 = Math.floor(Math.min(N - 1, y + 2) / B);
    if (bx0 !== bx1 || by0 !== by1) for (let by = by0; by <= by1; by++) for (let bx = bx0; bx <= bx1; bx++) {
      const b = this.blocks.get(by * this.nb + bx);
      if (b) b.dirty = true;
    }
  }

  /**
   * Abstand (Felder) vom Punkt (x, z) zur nächsten Wegkante in bis zu 2 Feldern Umkreis (9 = kein Weg nah).
   * Nur für Felder mit Weg in der Nähe aufgerufen (sonst unnötige Rechnung).
   */
  private roadDist(x: number, z: number): number {
    const g = this.g, N = g.size;
    const tx = Math.floor(x), tz = Math.floor(z);
    let d2 = 81;
    for (let j = -2; j <= 2; j++) {
      const yy = tz + j;
      if (yy < 0 || yy >= N) continue;
      for (let i = -2; i <= 2; i++) {
        const xx = tx + i;
        if (xx < 0 || xx >= N || !g.roads[yy * N + xx]) continue;
        const dx = Math.max(xx - x, 0, x - (xx + 1)), dz = Math.max(yy - z, 0, z - (yy + 1));
        d2 = Math.min(d2, dx * dx + dz * dz);
      }
    }
    return Math.sqrt(d2);
  }

  /** liegt ein Weg höchstens 2 Felder vom Feld (x, y) entfernt? */
  private nearRoad(x: number, y: number): boolean {
    const g = this.g, N = g.size;
    for (let j = Math.max(0, y - 2); j <= Math.min(N - 1, y + 2); j++)
      for (let i = Math.max(0, x - 2); i <= Math.min(N - 1, x + 2); i++) if (g.roads[j * N + i]) return true;
    return false;
  }

  /** geänderte Blöcke neu aufbauen; gibt die Zahl der neu gebauten Blöcke zurück */
  flush(): number {
    let n = 0;
    for (const b of this.blocks.values()) if (b.dirty) { this.buildBlock(b); n++; }
    for (const f of this.far.values()) if (f.dirty) this.buildFar(f);
    if (n) this.stecken();
    this.rebuilt = n;
    return n;
  }

  /** Instanzgruppe mit genug Platz (vorher gezählt, +15 %); eine zu kleine wird ersetzt */
  private fit(old: THREE.InstancedMesh | null, geo: THREE.BufferGeometry, mat: THREE.Material, need: number, shadow: boolean, sphere: THREE.Sphere): THREE.InstancedMesh | null {
    if (need === 0) { if (old) { old.count = 0; old.visible = false; } return old; }
    if (old && old.instanceMatrix.count >= need) return old;
    if (old) { this.group.remove(old); old.dispose(); }
    const cap = Math.ceil(need * 1.15) + 2;
    const m = new THREE.InstancedMesh(geo, mat, cap);
    m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3).fill(1), 3);
    m.castShadow = shadow; m.receiveShadow = true; m.count = 0; m.visible = false;
    if (mat === this.treeMat) m.customDepthMaterial = this.trees.depth;
    m.boundingSphere = sphere.clone();
    this.group.add(m);
    return m;
  }

  private sphere(cx: number, cz: number, side: number) {
    // Kugel um den Block samt Baumhöhe (große Bäume werden gut 2,5 Einheiten hoch)
    return new THREE.Sphere(new THREE.Vector3(cx, LAND_Y + 1, cz), Math.hypot(side / 2, side / 2, 1.8) + 1.5);
  }

  /** Baum mit Reife und Zusatzgröße in eine Gruppe schreiben */
  private put(mesh: THREE.InstancedMesh, i: number, p: Plant, extra: number) {
    const gs = (p.solo ? 1 : growth(p.slot ? p.slot.m : p.m)) * extra;
    TMP.m.compose(TMP.v.set(p.x, p.y, p.z), TMP.q.setFromAxisAngle(TMP.up, p.rot), TMP.s.set(p.s * gs, p.sy * gs, p.s * gs));
    mesh.setMatrixAt(i, TMP.m);
    mesh.setColorAt(i, TMP.c.setRGB(p.r, p.g, p.b));
  }

  private buildBlock(bk: Block) {
    const g = this.g, N = g.size;
    bk.dirty = false;
    const x0 = bk.bx * B, y0 = bk.by * B, x1 = Math.min(N, x0 + B), y1 = Math.min(N, y0 + B);
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { this.slots.delete(y * N + x); this.einzeln.delete(y * N + x); }
    const plants: Plant[] = [];
    let ng = 0;
    // (S4) Dörfer und (M2) Piratennest: keine einzelnen Bäume zwischen den Hütten, kein Gras auf Pfaden und Dorfplatz
    const hoehe = (x: number, z: number) => this.terrain.heightAt(x, z), nest = nestAnlage(g, hoehe);
    const doerfer: Anlage[] = [...dorfAnlagen(g, hoehe), ...(nest ? [nest] : [])].filter((d) => d.x + d.r > x0 - 1 && d.x - d.r < x1 + 1 && d.z + d.r > y0 - 1 && d.z - d.r < y1 + 1);
    const m = TMP.m, q = TMP.q, up = TMP.up;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const i = y * N + x;
      if (g.islandOf[i] < 0 || !g.seen[i]) continue;
      const t = g.tiles[i];
      if (t === T.Wasser || t === T.Berg) continue;
      const free = !g.occ[i] && !g.roads[i] && !g.feldVon[i]; // (L4) kein Gras und kein Baum auf Feldern
      let a = Math.sin(i * 12.9898 + g.seed) * 43758.5453;
      const rnd = () => { a = Math.sin(a) * 43758.5453; return a - Math.floor(a); };
      const sued = g.islands[g.islandOf[i]]?.klima === 'sued';
      if (t === T.Wald) {
        // Süden: Palmen (am Strand fast nur Palmen) und üppige Laubbäume; Norden: Nadel- und Laubwald
        let coast = false;
        if (sued) for (const d of [-1, 1, -N, N]) { const tt = g.tiles[i + d]; if (tt === T.Sand || tt === T.Wasser) coast = true; }
        // Palmenwald lichter: 1–2 Bäume je Feld statt 2–3
        const n = (sued ? 1 : 2) + (rnd() < 0.5 ? 1 : 0);
        const roadNear = this.nearRoad(x, y);
        for (let k = 0; k < n; k++) {
          let px = x + 0.15 + rnd() * 0.7, pz = y + 0.15 + rnd() * 0.7;
          // am Weg: von mehreren Plätzen den mit dem größten Abstand zur Wegkante nehmen
          let dr = roadNear ? this.roadDist(px, pz) : 9;
          for (let tries = 0; roadNear && dr < 0.75 && tries < 5; tries++) {
            const qx = x + 0.15 + rnd() * 0.7, qz = y + 0.15 + rnd() * 0.7, dq = this.roadDist(qx, qz);
            if (dq > dr) { px = qx; pz = qz; dr = dq; }
          }
          let s = 1.1 + rnd() * 0.9;
          const rot = rnd() * 6.28;
          let sy = s * (0.9 + rnd() * 0.4);
          const py = this.terrain.heightAt(px, pz) - 0.02;
          const kind: Kind = sued ? (rnd() < (coast ? 0.8 : 0.4) ? 3 : 2) : rnd() < 0.68 ? (rnd() < 0.5 ? 0 : 1) : 2;
          let hs = HALF_SCALE;
          if (dr < 3) {
            // Stamm zu nah am Weg: Baum weglassen; sonst so klein, dass die Krone nicht über den Weg ragt
            if (dr < ROAD_TRUNK) continue;
            const cap = (dr + ROAD_OVER) / CROWN[kind];
            if (cap < 0.8) continue;
            if (s > cap) { sy *= cap / s; s = cap; }
            hs = Math.max(1, Math.min(HALF_SCALE, cap / s));
          }
          // Farbton je Baum: Laub mal gelblicher, mal kühler; Süden kräftiger grün
          const warm = rnd();
          const r = (0.86 + warm * 0.26) * (sued ? 0.92 : 1), gg = 0.88 + rnd() * 0.22, b = (0.82 + (1 - warm) * 0.26) * (sued ? 0.9 : 1);
          // jeder zweite Baum zählt auch in der halben Dichte (Ferne)
          plants.push({ kind, x: px, y: py, z: pz, rot, s, sy, m: g.trees[i], r, g: gg, b, half: k % 2 === 0, tile: i, solo: false, hs });
        }
      } else if (free) {
        const roadNear = this.nearRoad(x, y);
        if (t === T.Gras && rnd() < 0.035) {
          const px = x + 0.5, pz = y + 0.5;
          let s = 1.0 + rnd() * 0.6;
          const rot = rnd() * 6.28;
          const kind: Kind = sued && rnd() < 0.6 ? 3 : 2;
          // einzelner Baum auf der Wiese: nicht direkt neben einem Weg (er stünde sonst scheinbar mitten in
          // der Kreuzung); weiter weg so groß, dass die Krone nicht über den Weg ragt
          const dr = roadNear ? this.roadDist(px, pz) : 9;
          const cap = dr < 3 ? (dr + ROAD_OVER) / CROWN[kind] : 9;
          if (dr >= 1 && !doerfer.some((d) => baumfrei(d, px, pz))) {
            s = Math.min(s, cap);
            plants.push({ kind, x: px, y: this.terrain.heightAt(px, pz) - 0.02, z: pz, rot, s, sy: s, m: 1, r: 1, g: 1, b: 1, half: true, tile: i, solo: true, hs: Math.max(1, Math.min(HALF_SCALE, cap / s)) });
          }
        }
        const tufts = t === T.Sand ? (rnd() < 0.3 ? 1 : 0) : 3;
        for (let k = 0; k < tufts; k++) {
          const px = x + rnd(), pz = y + rnd(), s = 0.7 + rnd() * 0.8;
          if (roadNear && this.roadDist(px, pz) < ROAD_TUFT) continue;
          if (doerfer.some((d) => grasfrei(d, px, pz))) continue;
          q.setFromAxisAngle(up, rnd() * 6.28);
          m.compose(TMP.v.set(px, this.terrain.heightAt(px, pz), pz), q, TMP.s.set(s, s * (0.7 + rnd() * 0.6), s));
          const dry = t === T.Sand ? 0.25 : rnd() * 0.15;
          if ((ng + 1) * 16 > this.gm.length) {
            const a2 = new Float32Array(this.gm.length * 2); a2.set(this.gm); this.gm = a2;
            const c2 = new Float32Array(this.gc.length * 2); c2.set(this.gc); this.gc = c2;
          }
          m.toArray(this.gm, ng * 16);
          this.gc[ng * 3] = 1 + dry; this.gc[ng * 3 + 1] = 1 + dry * 0.6; this.gc[ng * 3 + 2] = 1 - dry * 0.3;
          ng++;
        }
      }
    }
    // Instanzzahl je Art vorher zählen → Gruppen passend anlegen
    const counts = [0, 0, 0, 0], hc = [0, 0, 0];
    for (const p of plants) { counts[p.kind]++; if (p.half) hc[HK[p.kind]]++; }
    const sph = this.sphere(bk.cx, bk.cz, B);
    for (let k = 0; k < 4; k++) bk.trees[k] = this.fit(bk.trees[k], this.geo[1][k], this.treeMat, counts[k], true, sph);
    // halbe Dichte: Nadelbäume beider Formen in einer Gruppe (aus der Entfernung sieht man den Unterschied nicht)
    for (let k = 0; k < 3; k++) bk.half[k] = this.fit(bk.half[k], this.geo[2][[1, 2, 3][k]], this.treeMat, hc[k], true, sph);
    bk.grass = this.fit(bk.grass, this.geoG, this.grassMat, ng, false, sph);
    const idx = [0, 0, 0, 0], hidx = [0, 0, 0];
    for (const p of plants) {
      p.slot = undefined;
      const mesh = bk.trees[p.kind]!;
      const i = idx[p.kind]++;
      let hm: THREE.InstancedMesh | null = null, hi = -1;
      if (p.half) { const hk = HK[p.kind]; hm = bk.half[hk]!; hi = hidx[hk]++; }
      if (!p.solo) {
        const slot: TreeSlot = { mesh, i, x: p.x, y: p.y, z: p.z, rot: p.rot, s: p.s, sy: p.sy, m: p.m, hm, hi, sm: null, si: -1, hs: p.hs };
        const list = this.slots.get(p.tile);
        if (list) list.push(slot); else this.slots.set(p.tile, [slot]);
        p.slot = slot; // einzelne Laubbäume auf Wiesen wachsen nicht nach: ohne Eintrag
      } else { const l = this.einzeln.get(p.tile); if (l) l.push({ x: p.x, z: p.z }); else this.einzeln.set(p.tile, [{ x: p.x, z: p.z }]); }
      this.put(mesh, i, p, 1);
      if (hm) this.put(hm, hi, p, p.hs);
    }
    for (let k = 0; k < 4; k++) this.finish(bk.trees[k], counts[k]);
    for (let k = 0; k < 3; k++) this.finish(bk.half[k], hc[k]);
    if (bk.grass) {
      (bk.grass.instanceMatrix.array as Float32Array).set(this.gm.subarray(0, ng * 16));
      (bk.grass.instanceColor!.array as Float32Array).set(this.gc.subarray(0, ng * 3));
      this.finish(bk.grass, ng);
    }
    bk.plants = plants;
    this.far.get(Math.floor(bk.by / FB) * this.nf + Math.floor(bk.bx / FB))!.dirty = true;
  }

  /** Fern-Block (2 × 2 Blöcke): halbe Dichte mit einfachen Formen für große Entfernung */
  private buildFar(f: FarBlock) {
    f.dirty = false;
    const counts = [0, 0, 0];
    for (const bk of f.blocks) for (const p of bk.plants) if (p.half) counts[HK[p.kind]]++;
    const sph = this.sphere(f.cx, f.cz, B * FB);
    for (let k = 0; k < 3; k++) f.simple[k] = this.fit(f.simple[k], this.geo[3][[1, 2, 3][k]], this.treeMat, counts[k], true, sph);
    const idx = [0, 0, 0];
    for (const bk of f.blocks) for (const p of bk.plants) {
      if (!p.half) continue;
      const k = HK[p.kind];
      const mesh = f.simple[k]!, i = idx[k]++;
      this.put(mesh, i, p, p.hs);
      if (p.slot) { p.slot.sm = mesh; p.slot.si = i; }
    }
    for (let k = 0; k < 3; k++) this.finish(f.simple[k], counts[k]);
  }

  private finish(mesh: THREE.InstancedMesh | null, n: number) {
    if (!mesh) return;
    mesh.count = n;
    mesh.visible = false; // update() entscheidet je Bild
    if (!n) return;
    const im = mesh.instanceMatrix, ic = mesh.instanceColor;
    im.clearUpdateRanges(); im.addUpdateRange(0, n * 16); im.needsUpdate = true;
    if (ic) { ic.clearUpdateRanges(); ic.addUpdateRange(0, n * 3); ic.needsUpdate = true; }
  }

  /**
   * Je Bild: welche Gruppen gezeichnet werden und welche Schatten werfen. Maß ist der Abstand der Kamera
   * zum nächsten Punkt des Blocks (mindestens der Zoom): so wirkt ein Block in 45 Feldern Abstand wie
   * die Bildmitte bei Zoom 45. cam = Kameraposition; tx/tz = Blickpunkt am Boden; dist = Zoom
   */
  update(cam: THREE.Vector3, tx: number, tz: number, dist: number) {
    const L = VEG_LOD;
    const dy = cam.y - LAND_Y;
    this.staebe.visible = this.staebe.count > 0 && dist < 40;
    const near3 = (cx: number, cz: number, h: number) => Math.hypot(Math.max(0, Math.abs(cam.x - cx) - h), dy, Math.max(0, Math.abs(cam.z - cz) - h));
    // weiter entfernt als die Bildmitte: Abstand zählt stärker (dort sind Bäume klein und verdecken sich)
    const effOf = (d: number) => (d <= dist ? dist : dist + (d - dist) * FAR_K);
    for (const f of this.far.values()) {
      const farLevel = effOf(near3(f.cx, f.cz, (B * FB) / 2)) >= L.fern;
      const shF = boxDist(tx, tz, f.cx, f.cz, (B * FB) / 2) <= L.schatten;
      for (const s of f.simple) if (s) { s.visible = farLevel && s.count > 0; s.castShadow = shF; }
      for (const bk of f.blocks) {
        const eff = effOf(near3(bk.cx, bk.cz, B / 2));
        const level = farLevel ? 2 : eff < L.halb ? 0 : 1;
        const sh = boxDist(tx, tz, bk.cx, bk.cz, B / 2) <= L.schatten;
        // nah: schönste Form; etwas weiter (oder sparsam): mittlere Detailstufe
        const geos = this.geo[!this.sparsam && eff < L.nah ? 0 : 1];
        for (let k = 0; k < 4; k++) {
          const m = bk.trees[k];
          if (!m) continue;
          m.visible = level === 0 && m.count > 0; m.castShadow = sh;
          if (m.visible && m.geometry !== geos[k]) m.geometry = geos[k];
        }
        for (const m of bk.half) if (m) { m.visible = level === 1 && m.count > 0; m.castShadow = sh; }
        if (bk.grass) bk.grass.visible = level === 0 && eff < L.gras && bk.grass.count > 0;
      }
    }
  }

  /** Für das Vorbereiten der Grafik-Programme: je eine Baum- und Grasgruppe sichtbar machen */
  warm() {
    let tree = false, grass = false;
    for (const bk of this.blocks.values()) {
      for (const m of bk.trees) if (m && m.count && !tree) { m.visible = true; m.castShadow = true; tree = true; }
      if (bk.grass && bk.grass.count && !grass) { bk.grass.visible = true; grass = true; }
      if (tree && grass) break;
    }
  }

  /** Bäume an die aktuelle Reife anpassen (nur geänderte) */
  updateGrowth() {
    const g = this.g;
    const m = TMP.m, q = TMP.q, up = TMP.up, v = TMP.v, sc = TMP.s;
    const dirty = new Set<THREE.InstancedMesh>();
    for (const [k, list] of this.slots) {
      const mat = g.trees[k];
      if (Math.abs(mat - list[0].m) < 0.02) continue;
      for (const t of list) {
        t.m = mat;
        const gs = growth(mat), hs = gs * t.hs;
        q.setFromAxisAngle(up, t.rot);
        v.set(t.x, t.y, t.z);
        m.compose(v, q, sc.set(t.s * gs, t.sy * gs, t.s * gs));
        t.mesh.setMatrixAt(t.i, m);
        dirty.add(t.mesh);
        if (t.hm || t.sm) {
          m.compose(v, q, sc.set(t.s * hs, t.sy * hs, t.s * hs));
          if (t.hm) { t.hm.setMatrixAt(t.hi, m); dirty.add(t.hm); }
          if (t.sm) { t.sm.setMatrixAt(t.si, m); dirty.add(t.sm); }
        }
      }
    }
    if (dirty.size) this.stecken();
    for (const d of dirty) {
      d.instanceMatrix.clearUpdateRanges();
      d.instanceMatrix.addUpdateRange(0, d.count * 16);
      d.instanceMatrix.needsUpdate = true;
    }
  }

  /** Messhilfe: Zahl der Blöcke, Gruppen und Pflanzen */
  stats() {
    let meshes = 0, trees = 0, grass = 0;
    for (const bk of this.blocks.values()) {
      for (const m of [...bk.trees, ...bk.half]) if (m) meshes++;
      for (const m of bk.trees) if (m) trees += m.count;
      if (bk.grass) { meshes++; grass += bk.grass.count; }
    }
    for (const f of this.far.values()) for (const m of f.simple) if (m) meshes++;
    return { bloecke: this.blocks.size, fernBloecke: this.far.size, gruppen: meshes, baeume: trees, gras: grass };
  }

  /** Alles freigeben: Instanzdaten, Formen und Materialien (Neues Spiel) */
  dispose() {
    const all: (THREE.InstancedMesh | null)[] = [];
    for (const bk of this.blocks.values()) all.push(...bk.trees, ...bk.half, bk.grass);
    for (const f of this.far.values()) all.push(...f.simple);
    for (const m of all) if (m) { this.group.remove(m); m.dispose(); }
    this.blocks.clear();
    this.far.clear();
    this.slots.clear(); this.einzeln.clear();
    for (const geo of [...this.geo.flat(), this.geoG]) geo.dispose();
    this.treeMat.dispose();
    this.trees.depth.dispose();
    this.grassMat.dispose();
  }
}

/** waagerechter Abstand vom Punkt (x, z) zum Quadrat um (cx, cz) mit halber Seitenlänge h */
function boxDist(x: number, z: number, cx: number, cz: number, h: number) {
  return Math.hypot(Math.max(0, Math.abs(x - cx) - h), Math.max(0, Math.abs(z - cz) - h));
}
