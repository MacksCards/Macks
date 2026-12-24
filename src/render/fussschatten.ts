// Weicher, dunkler Fleck direkt unter Figuren und Tieren (L4). Der Sonnenschatten dünner Beine ist nur ein, zwei Punkte
// der Schattenkarte breit und verschwimmt – ohne diesen Fleck wirken Figuren, als schwebten sie knapp über dem Boden.
// Ein Zeichenaufruf für alle; in der sparsamen Stufe (ohne Sonnenschatten) verankert er die Figuren allein.
import * as THREE from 'three';
import { ensureCapacity, flushInstances } from './instances';

const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), S = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);

function fleck(): THREE.BufferGeometry {
  // Kreis mit nach außen auslaufender Deckkraft (Farbe je Ecke mit Deckkraft)
  const R = 4, N = 16, pos: number[] = [0, 0, 0], col: number[] = [0, 0, 0, 1], idx: number[] = [];
  for (let r = 1; r <= R; r++) for (let i = 0; i < N; i++) {
    const a = (i / N) * Math.PI * 2, q = r / R, w = 1 - q * q;
    pos.push(Math.cos(a) * q, 0, Math.sin(a) * q); col.push(0, 0, 0, w * w);
  }
  for (let i = 0; i < N; i++) idx.push(0, 1 + ((i + 1) % N), 1 + i);
  for (let r = 0; r < R - 1; r++) for (let i = 0; i < N; i++) {
    const a = 1 + r * N + i, b = 1 + r * N + ((i + 1) % N);
    idx.push(a, b, a + N, b, b + N, a + N);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 4));
  g.setIndex(idx);
  return g;
}

export class FussSchatten {
  readonly mesh: THREE.InstancedMesh;
  private n = 0;
  constructor(private max: number) {
    const mat = new THREE.MeshBasicMaterial({ color: 0x07170f, vertexColors: true, transparent: true, opacity: 0.5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
    this.mesh = new THREE.InstancedMesh(fleck(), mat, 32);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false; this.mesh.count = 0; this.mesh.visible = false;
    this.mesh.renderOrder = 1;
  }
  beginne() { this.n = 0; }
  /** Fleck auf Bodenhöhe y; quer/laengs = Halbmesser quer zur und in Blickrichtung; lage = ganze Drehung (mit Neigung am Hang) statt nur rot */
  setze(x: number, y: number, z: number, rot: number, quer: number, laengs: number, lage?: THREE.Quaternion) {
    if (this.n >= this.max) return;
    if (this.n >= this.mesh.instanceMatrix.count) ensureCapacity(this.mesh, this.n + 1, this.max);
    this.mesh.setMatrixAt(this.n++, M.compose(V.set(x, y + 0.012, z), lage ?? Q.setFromAxisAngle(UP, rot), S.set(quer, 1, laengs)));
  }
  fertig() { flushInstances(this.mesh, this.n); }
}
