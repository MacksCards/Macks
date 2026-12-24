// Felder und Weiden – schlichte Zwischenlösung (Paket L4): Ackerboden mit Halmen, die mit der Reife wachsen und
// umfärben, und abgegraste Weide, die braun wird. Die schönen Pflanzen je Sorte ersetzen diese Ebene später.
// Woher die Daten kommen: Game.feldVon / feldInfo / feld (Reife 0..1), Game.weideGenutzt / weide (Bestand 0..1).
// Die Spiellogik meldet Änderungen über ev.felder; die Ebene bekommt dafür rebuild() (siehe layers.ts).
import * as THREE from 'three';
import type { Game } from '../game';
import type { CameraSpot, RenderLayer } from './layers';

/** Farben je Sorte: jung, reif */
const FARBE: Record<string, [number, number]> = {
  getreide: [0x6f9a3c, 0xd9b04a], tabak: [0x5d8f3a, 0x8a8f3a], zuckerrohr: [0x6da23f, 0x9fae52], wein: [0x4f7f35, 0x6b5a6e],
  gewuerze: [0x5f8f3f, 0xb8552f], kakao: [0x4f7d38, 0x8a5a34], baumwolle: [0x6c9446, 0xe9e6da],
};
/** nur bis zu diesem Kameraabstand wachsen die Halme sichtbar mit (weiter weg sieht man es nicht) */
const WACHS_DIST = 70;

export class FelderEbene implements RenderLayer {
  group = new THREE.Group();
  private g!: Game;
  private h: (x: number, z: number) => number = () => 0;
  private boden: THREE.InstancedMesh;
  private halme: THREE.InstancedMesh;
  private weide: THREE.InstancedMesh;
  private felder: number[] = [];
  private weiden: number[] = [];
  private neu = true;
  private t = 0;

  constructor() {
    const platte = () => new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2).translate(0, 0.02, 0);
    const pull = { polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 };
    this.boden = new THREE.InstancedMesh(platte(), new THREE.MeshStandardMaterial({ color: 0x6b4d31, roughness: 1, ...pull }), 1);
    this.boden.receiveShadow = true;
    // Halme in Reihen: je Kachel ein Büschel aus schmalen Dreiecken
    const p: number[] = [], nrm: number[] = [];
    for (let r = 0; r < 5; r++) for (let i = 0; i < 9; i++) {
      const x = -0.42 + i * 0.105 + Math.sin(r * 7 + i * 3) * 0.02, z = -0.4 + r * 0.2 + Math.cos(i * 5 + r) * 0.02;
      const a = i * 2.4 + r, w = 0.035, y = 0.85 + 0.15 * Math.sin(i * 4 + r * 2);
      const dx = Math.cos(a) * w, dz = Math.sin(a) * w;
      p.push(x - dx, 0, z - dz, x + dx, 0, z + dz, x + dz * 0.8, y, z - dx * 0.8);
      for (let q = 0; q < 3; q++) nrm.push(0, 1, 0);
    }
    const hg = new THREE.BufferGeometry();
    hg.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    hg.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
    this.halme = new THREE.InstancedMesh(hg, new THREE.MeshStandardMaterial({ roughness: 0.9, side: THREE.DoubleSide }), 1);
    // Weide: färbt das Gras darunter ein (weiß = unverändert, braun = abgegrast)
    this.weide = new THREE.InstancedMesh(platte(), new THREE.MeshBasicMaterial({
      transparent: true, depthWrite: false, toneMapped: false, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, ...pull,
    }), 1);
    for (const m of [this.boden, this.halme, this.weide]) { m.count = 0; m.frustumCulled = false; this.group.add(m); }
  }

  setGame(g: Game, height: (x: number, z: number) => number) { this.g = g; this.h = height; this.neu = true; }
  rebuild() { this.neu = true; }

  private sammeln() {
    const g = this.g;
    this.neu = false;
    this.felder = []; this.weiden = [];
    for (const b of g.buildings) for (const k of b.felder ?? []) if (g.seen[k]) this.felder.push(k);
    for (let k = 0; k < g.tiles.length; k++) if (g.seen[k] && g.weideGenutzt(k)) this.weiden.push(k);
    this.boden = this.gross(this.boden, this.felder.length);
    this.halme = this.gross(this.halme, this.felder.length);
    this.weide = this.gross(this.weide, this.weiden.length);
    this.felder.forEach((k, i) => this.setze(this.boden, i, k, 1));
    this.weiden.forEach((k, i) => this.setze(this.weide, i, k, 1));
    this.boden.instanceMatrix.needsUpdate = this.weide.instanceMatrix.needsUpdate = true;
  }

  /** mehr Platz, wenn nötig (mit Reserve, damit nicht jedes neue Feld neu anlegt) */
  private gross(m: THREE.InstancedMesh, n: number): THREE.InstancedMesh {
    let out = m;
    if (n > m.instanceMatrix.count) {
      out = new THREE.InstancedMesh(m.geometry, m.material, Math.ceil(n * 1.5) + 32);
      out.frustumCulled = false; out.receiveShadow = m.receiveShadow;
      this.group.remove(m); this.group.add(out); m.dispose();
    }
    out.count = n;
    return out;
  }

  private static M = new THREE.Matrix4();
  private static C = new THREE.Color();
  private static D = new THREE.Color();
  /** Kachel k als i-tes Stück: liegt mit der Neigung des Bodens auf, Höhe sy */
  private setze(m: THREE.InstancedMesh, i: number, k: number, sy: number) {
    const N = this.g.size, x = k % N, z = (k / N) | 0, h = this.h;
    const a = h(x, z), b = h(x + 1, z), c = h(x, z + 1), d = h(x + 1, z + 1);
    const kx = (b + d - a - c) / 2, kz = (c + d - a - b) / 2;
    m.setMatrixAt(i, FelderEbene.M.set(1, 0, 0, x + 0.5, kx, sy, kz, (a + b + c + d) / 4, 0, 0, 1, z + 0.5, 0, 0, 0, 1));
  }

  update(_t: number, gameDt: number, cam: CameraSpot) {
    const war = this.neu;
    if (this.neu) this.sammeln();
    this.t += gameDt;
    if (!war && (this.t < 0.5 || cam.dist > WACHS_DIST)) return;
    this.t = 0;
    const g = this.g, C = FelderEbene.C, D = FelderEbene.D;
    this.felder.forEach((k, i) => {
      const f = g.feldInfo(k);
      if (!f) return;
      const [jung, reif] = FARBE[f.sorte] ?? FARBE.getreide;
      this.setze(this.halme, i, k, 0.05 + f.reife * 0.42);
      this.halme.setColorAt(i, C.setHex(jung).lerp(D.setHex(reif), Math.max(0, f.reife * 2 - 1)));
    });
    this.weiden.forEach((k, i) => this.weide.setColorAt(i, C.setHex(0xd2b57c).lerp(D.setHex(0xffffff), Math.min(1, g.weide[k]))));
    this.halme.instanceMatrix.needsUpdate = true;
    for (const m of [this.halme, this.weide]) if (m.instanceColor) m.instanceColor.needsUpdate = true;
  }

  dispose() {
    for (const m of [this.boden, this.halme, this.weide]) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); m.dispose(); }
  }
}
