// Felder und Weiden (Paket L4) – Bild-Ebene (siehe layers.ts).
//
// Zwei Teile:
// - Boden: Ackerfurchen, Stoppeln und Weiden malt das Gelände selbst (feldbild.ts, terrain.ts). Diese Ebene schreibt dafür
//   ein kleines Datenbild (ein Bildpunkt je Kachel).
// - Pflanzen: je Sorte und Detailstufe EIN Zeichenaufruf für alle sichtbaren Felder (feldpflanzen.ts). Welche Felder im
//   Bild sind und wie fein sie gezeichnet werden, wird nur neu bestimmt, wenn sich die Kamera merklich bewegt hat.
//
// Woher die Daten kommen: Game.feldVon / feldInfo / feld (Reife 0..1), Game.weideGenutzt / weide (Bestand 0..1).
// Geerntet erkennt die Ebene daran, dass die Reife von voll auf leer springt.
import * as THREE from 'three';
import type { Game } from '../game';
import { calmClock } from './cloth';
import { FeldBild, SORTEN } from './feldbild';
import type { Sorte } from './feldbild';
import { feldMaterialien, feldVorlage } from './feldpflanzen';
import type { Stufe } from './feldpflanzen';
import type { CameraSpot, RenderLayer } from './layers';
import type { TileRect } from './terrain';

/** Abstände der Kamera (Felder) für nah / mittel / fern; dahinter zeigt nur noch der Boden die Farbe des Bewuchses */
export const FELD_LOD = { nah: 21, mittel: 40, fern: 64 };
/** bis hier werfen Pflanzen Schatten: nah alle, mittel nur die hohen */
const HOCH = new Set<Sorte>(['zuckerrohr', 'kakao', 'wein']);
/** Rand um das Bild (Felder), damit beim Verschieben nichts fehlt, bis neu ausgewählt wird */
const RAND = 2.4;
/** Mähen eines Felds und Auftauchen eines neuen Felds: Dauer in s */
const MAEH = 2.4, AUF = 0.7;
/** so oft wird die Reife nachgeführt (s Spielzeit) */
const TAKT = 0.35;

interface Feld {
  k: number; sorte: Sorte; s: number; dir: number;
  m: Float32Array; x: number; y: number; z: number;
  /** Bodenhöhe in der Feldmitte, für die m gilt */
  boden: number;
  zufall: number;
  /** zuletzt gesehene Reife, schon einmal geerntet, Mähfortschritt (0 = nein), Auftauchen (1 = ganz da) */
  reife: number; alt: number; maeh: number; auf: number;
}
interface Gruppe { mesh: THREE.InstancedMesh; zust: THREE.InstancedBufferAttribute; felder: Feld[] }

const hash = (n: number) => { const v = Math.sin(n * 12.9898 + 4.1414) * 43758.5453; return v - Math.floor(v); };

export class FelderEbene implements RenderLayer {
  group = new THREE.Group();
  private g!: Game;
  private h: (x: number, z: number) => number = () => 0;
  private bild: FeldBild | null = null;
  private felder = new Map<number, Feld>();
  private weiden: number[] = [];
  /** Kacheln ohne Feld neben einem Feld → dieses Feld (der ausgefranste Rand gehört dazu) */
  private rand = new Map<number, number>();
  private gruppen: Gruppe[][] = [];
  private mats: { mat: THREE.MeshStandardMaterial; tiefe: THREE.MeshDepthMaterial }[] = [];
  private neu = true;
  private frisch = true;
  private t = 0;
  private sicht = { x: NaN, y: NaN, z: NaN, qx: 0, qy: 0, qz: 0, qw: 0, sparsam: false };
  private fr = new THREE.Frustum();
  private kugel = new THREE.Sphere();
  private pv = new THREE.Matrix4();

  constructor() {
    SORTEN.forEach((sorte, i) => {
      const mt = feldMaterialien(sorte, calmClock);
      this.mats.push(mt);
      this.gruppen[i] = ([0, 1, 2] as Stufe[]).map((st) => {
        const mesh = new THREE.InstancedMesh(feldVorlage(sorte, st), mt.mat, 1);
        mesh.customDepthMaterial = mt.tiefe;
        mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
        mesh.castShadow = st === 0 || (st === 1 && HOCH.has(sorte));
        mesh.receiveShadow = true;
        mesh.frustumCulled = false; // wählt die Ebene selbst aus
        mesh.count = 0; mesh.visible = false;
        const zust = new THREE.InstancedBufferAttribute(new Float32Array(4), 4).setUsage(THREE.DynamicDrawUsage);
        mesh.geometry.setAttribute('aZust', zust);
        this.group.add(mesh);
        return { mesh, zust, felder: [] };
      });
    });
  }

  setGame(g: Game, height: (x: number, z: number) => number) {
    this.g = g; this.h = height;
    this.bild?.dispose();
    this.bild = new FeldBild(g.size);
    this.felder.clear(); this.weiden = []; this.rand.clear();
    this.neu = this.frisch = true;
  }
  rebuild(_r?: TileRect) { this.neu = true; }

  /** Form der Kachel: Drehung in Reihenrichtung (dazu halbe Drehungen zur Abwechslung) und Neigung des Bodens */
  private lage(k: number, dir: number): { m: Float32Array; x: number; y: number; z: number; boden: number } {
    const N = this.g.size, x = k % N, z = (k / N) | 0, h = this.h;
    const a = h(x + 0.12, z + 0.12), b = h(x + 0.88, z + 0.12), c = h(x + 0.12, z + 0.88), d = h(x + 0.88, z + 0.88);
    const kx = (b + d - a - c) / 1.52, kz = (c + d - a - b) / 1.52, y = (a + b + c + d + h(x + 0.5, z + 0.5) * 2) / 6 - 0.008;
    const q = dir + (hash(k) < 0.5 ? 2 : 0), co = [1, 0, -1, 0][q], si = [0, 1, 0, -1][q];
    // Spalten: Bild der Kachel-Achsen x, y, z in der Welt (Drehung um die Hochachse, dann Neigung)
    const m = new Float32Array([co, co * kx + si * kz, si, 0, 0, 1, 0, 0, -si, -si * kx + co * kz, co, 0, x + 0.5, y, z + 0.5, 1]);
    return { m, x: x + 0.5, y, z: z + 0.5, boden: h(x + 0.5, z + 0.5) };
  }

  /** Bestand der Felder und Weiden mit dem Spiel abgleichen und das Bodenbild anpassen */
  private sammeln() {
    const g = this.g, N = g.size, B = this.bild!, alt = this.felder, neu = new Map<number, Feld>();
    this.neu = false;
    for (const b of g.buildings) {
      if (!b.felder?.length) continue;
      const dir = (b.id * 7 + b.x) & 1;
      for (const k of b.felder) {
        if (!g.seen[k]) continue;
        const sorte = g.feldInfo(k)?.sorte as Sorte | undefined;
        if (!sorte) continue;
        let f = alt.get(k);
        // Boden unter dem Feld verändert (nebenan wurde ein Bauplatz eingeebnet): Halme neu auf den Boden stellen
        if (f && Math.abs(this.h(f.x, f.z) - f.boden) > 0.01) Object.assign(f, this.lage(k, dir));
        if (!f || f.sorte !== sorte || f.dir !== dir) {
          const s = SORTEN.indexOf(sorte), reife = g.feld[k];
          // beim Laden: junge Felder waren meist schon einmal dran; im Spiel angelegte sind frisch umgebrochen
          f = { k, sorte, s, dir, ...this.lage(k, dir), zufall: hash(k * 1.7 + 0.3), reife, alt: this.frisch ? 1 : 0, maeh: 0, auf: this.frisch ? 1 : 0.01 };
        }
        neu.set(k, f);
      }
    }
    for (const k of alt.keys()) if (!neu.has(k)) { B.setze(k, 0, 0); B.setze(k, 1, 0); B.setze(k, 2, 0); }
    this.felder = neu;
    const rand = new Map<number, number>();
    for (const k of neu.keys()) for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      const q = k + j * N + i;
      if (!neu.has(q) && q >= 0 && q < N * N && (!rand.has(q) || !i || !j)) rand.set(q, k);
    }
    for (const q of this.rand.keys()) if (!rand.has(q) && !neu.has(q)) { B.setze(q, 1, 0); B.setze(q, 2, 0); }
    this.rand = rand;
    const w = new Set<number>();
    for (let k = 0; k < g.tiles.length; k++) if (g.weideGenutzt(k) && g.seen[k] && !g.occ[k] && !g.roads[k]) w.add(k);
    for (const k of this.weiden) if (!w.has(k)) B.setze(k, 3, 0);
    this.weiden = [...w];
    this.frisch = false;
    this.sicht.x = NaN;
  }

  /** Reife nachführen, Ernten erkennen, Bodenbild schreiben */
  private nachfuehren() {
    const g = this.g, B = this.bild!;
    for (const f of this.felder.values()) {
      const r = g.feld[f.k];
      if (f.reife > 0.85 && r < f.reife - 0.5) { f.alt = 1; f.maeh = 0.001; }
      f.reife = r;
    }
    this.boden();
    for (const k of this.weiden) B.setze(k, 3, 64 + Math.round((1 - Math.min(1, Math.max(0, g.weide[k]))) * 191 / 6) * 6);
  }

  private kenn(f: Feld) { return 1 + f.s + f.dir * 8 + (f.alt && !f.maeh ? 16 : 0); }
  private reifeBild(f: Feld) { return f.maeh > 0 && f.maeh < 0.55 ? 255 : Math.min(255, Math.round(f.reife * 64) * 4); }
  private boden() {
    const B = this.bild!;
    for (const f of this.felder.values()) {
      B.setze(f.k, 0, Math.round(255 * f.auf)); B.setze(f.k, 1, this.kenn(f)); B.setze(f.k, 2, this.reifeBild(f));
    }
    for (const [q, k] of this.rand) { const f = this.felder.get(k)!; B.setze(q, 1, this.kenn(f)); B.setze(q, 2, this.reifeBild(f)); }
  }

  update(_t: number, gameDt: number, cam: CameraSpot) {
    if (!this.bild) return;
    let zust = false;
    if (this.neu) { this.sammeln(); this.nachfuehren(); zust = true; }
    this.t += gameDt;
    if (this.t >= TAKT) { this.t = 0; this.nachfuehren(); zust = true; }
    // Mähen und Auftauchen laufen je Bild; neue Felder tauchen auch in der Pause auf (dann ohne Übergang)
    const dt = Math.min(0.1, gameDt);
    let boden = false;
    for (const f of this.felder.values()) {
      if (f.auf < 1) { f.auf = gameDt > 0 ? Math.min(1, f.auf + dt / AUF) : 1; boden = zust = true; }
      if (f.maeh > 0) { f.maeh += dt / MAEH; if (f.maeh >= 1) f.maeh = 0; boden = zust = true; }
    }
    if (boden) this.boden();
    this.bild.hochladen();
    const neuGewaehlt = this.waehlen(cam);
    if (zust && !neuGewaehlt) for (const st of this.gruppen) for (const gr of st) if (gr.felder.length) this.zustand(gr);
  }

  private zustand(gr: Gruppe) {
    const a = gr.zust.array as Float32Array;
    gr.felder.forEach((f, i) => { a[i * 4] = f.reife; a[i * 4 + 1] = f.maeh; a[i * 4 + 2] = f.alt; a[i * 4 + 3] = f.zufall; });
    gr.zust.clearUpdateRanges(); gr.zust.addUpdateRange(0, gr.felder.length * 4); gr.zust.needsUpdate = true;
  }

  /** sichtbare Felder und ihre Detailstufe bestimmen (nur nach merklicher Kamerabewegung) */
  private waehlen(cam: CameraSpot): boolean {
    const c = cam.kamera;
    if (!c) return false;
    const p = c.position, q = c.quaternion, S = this.sicht, sparsam = !!cam.sparsam;
    const weg = Math.hypot(p.x - S.x, p.y - S.y, p.z - S.z), dreh = 1 - Math.abs(q.x * S.qx + q.y * S.qy + q.z * S.qz + q.w * S.qw);
    if (weg < 0.6 && dreh < 2e-4 && sparsam === S.sparsam) return false;
    S.x = p.x; S.y = p.y; S.z = p.z; S.qx = q.x; S.qy = q.y; S.qz = q.z; S.qw = q.w; S.sparsam = sparsam;
    for (const st of this.gruppen) for (const gr of st) gr.felder.length = 0;
    c.updateMatrixWorld();
    this.fr.setFromProjectionMatrix(this.pv.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse));
    const K = this.kugel;
    K.radius = 0.9 + RAND;
    for (const f of this.felder.values()) {
      const d = Math.hypot(p.x - f.x, p.y - f.y, p.z - f.z);
      if (d > FELD_LOD.fern) continue;
      K.center.set(f.x, f.y + 0.3, f.z);
      if (!this.fr.intersectsSphere(K)) continue;
      this.gruppen[f.s][d < FELD_LOD.nah && !sparsam ? 0 : d < FELD_LOD.mittel ? 1 : 2].felder.push(f);
    }
    for (const st of this.gruppen) for (const gr of st) {
      const n = gr.felder.length, mesh = gr.mesh;
      mesh.count = n; mesh.visible = n > 0;
      if (!n) continue;
      if (n > mesh.instanceMatrix.count) {
        // Platz verdoppeln; den alten Speicher auf der Grafikkarte freigeben
        const cap = Math.max(16, Math.ceil(n * 1.6));
        mesh.dispose(); mesh.geometry.dispose();
        mesh.instanceMatrix = new THREE.InstancedBufferAttribute(new Float32Array(cap * 16), 16).setUsage(THREE.DynamicDrawUsage);
        gr.zust = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(THREE.DynamicDrawUsage);
        mesh.geometry.setAttribute('aZust', gr.zust);
      }
      const im = mesh.instanceMatrix, a = im.array as Float32Array;
      gr.felder.forEach((f, i) => a.set(f.m, i * 16));
      im.clearUpdateRanges(); im.addUpdateRange(0, n * 16); im.needsUpdate = true;
      this.zustand(gr);
    }
    return true;
  }

  /** für das Vorbereiten der Grafik-Programme: eine Gruppe mit Schatten kurz zeigen */
  warm() { const m = this.gruppen[0][0].mesh; m.count = 1; m.visible = true; this.sicht.x = NaN; }

  /** Messhilfe: gezeichnete Felder je Detailstufe */
  stats() { return { felder: this.felder.size, weiden: this.weiden.length, nah: this.zahl(0), mittel: this.zahl(1), fern: this.zahl(2) }; }
  private zahl(st: number) { return this.gruppen.reduce((s, g) => s + g[st].felder.length, 0); }

  dispose() {
    for (const st of this.gruppen) for (const gr of st) { gr.mesh.geometry.dispose(); gr.mesh.dispose(); }
    for (const m of this.mats) { m.mat.dispose(); m.tiefe.dispose(); }
    this.bild?.dispose();
  }
}
