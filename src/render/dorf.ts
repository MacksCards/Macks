// Bild-Ebene der Ureinwohner-Dörfer (Paket S4, siehe layers.ts): Hausrat auf dem Dorfplatz (Feuerstelle, Sitzstämme,
// Speicher, Fischgestelle), Boote und Netze am Strand, Feuer mit Glut und Rauch, ausgetretener Boden.
//
// Die Hütten selbst sind normale Gebäude (scene.ts, Modelle aus public/models/dorf.glb). Alles andere wird je Dorf zu
// zwei Körpern zusammengefasst (Platz und Strand), also höchstens zwei Zeichenaufrufe je Dorf, und nur gezeigt, wo der
// Spieler schon war. Flammen und Rauch laufen nur nahe der Kamera und stehen in der Pause still.
import * as THREE from 'three';
import type { Game } from '../game';
import { villages } from '../natives';
import { SMOKE_DIST } from './citysigns';
import { calmClock } from './cloth';
import { dorfBoden } from './dorfboden';
import { dorfAnlagen, type DorfAnlage, type Teil } from './dorfplan';
import type { Fx } from './fx';
import type { ModelLibrary } from './glb';
import type { CameraSpot, RenderLayer } from './layers';
import type { Smoke } from './smoke';

/** Was die Ebene von der Darstellung braucht */
interface Bild { lib: ModelLibrary; fx: Fx; smoke: Smoke }
interface Stueck { mesh: THREE.Mesh; kachel: number }
/** Schlüssel der Rauchquellen (Gebäude nutzen ihre Nummer × 8) */
const RAUCH = -900;

export class DorfEbene implements RenderLayer {
  group = new THREE.Group();
  private g!: Game;
  private h: (x: number, z: number) => number = () => 0;
  private anlagen: DorfAnlage[] = [];
  private stuecke: Stueck[] = [];
  private fertig = false;
  private da = -1;
  private uhr = 0;

  constructor(private bild: Bild) {}

  setGame(g: Game, height: (x: number, z: number) => number) {
    this.g = g; this.h = height;
    this.leeren();
    this.neu();
  }

  /** Lagepläne für die späteren Bewohner (Plätze zum Sitzen, Kochen, Weben, Netzeflicken …) und für die Bilder-Skripte */
  get dorfer(): readonly DorfAnlage[] { return this.anlagen; }

  private leeren() {
    for (const s of this.stuecke) { this.group.remove(s.mesh); s.mesh.geometry.dispose(); }
    this.stuecke = []; this.fertig = false;
    for (let i = 0; i < 3; i++) this.bild.smoke.forget(RAUCH - i);
  }
  private neu() {
    this.da = this.zahl();
    this.anlagen = dorfAnlagen(this.g, this.h);
    dorfBoden(this.anlagen);
  }
  private zahl() { let n = 0; for (const v of villages(this.g)) if (!v.weg) n++; return n; }

  update(_t: number, gameDt: number, cam: CameraSpot) {
    const g = this.g;
    if (this.zahl() !== this.da) { this.leeren(); this.neu(); }
    if (!this.anlagen.length) return;
    if (!this.fertig) this.bauen();
    for (const s of this.stuecke) s.mesh.visible = g.seen[s.kachel] === 1;
    const dt = Math.max(0, calmClock.value - this.uhr);
    this.uhr = calmClock.value;
    if (cam.dist >= SMOKE_DIST || dt <= 0 || dt > 1) return;
    this.anlagen.forEach((a, i) => {
      const [x, z] = a.feuer;
      if (Math.abs(x - cam.x) > cam.dist * 1.3 + 6 || Math.abs(z - cam.z) > cam.dist * 1.3 + 6 || !g.seen[g.idx(Math.floor(x), Math.floor(z))]) return;
      const y = this.h(x, z);
      this.bild.fx.herd('dorf' + i, x, y + 0.06, z, Math.min(0.1, dt));
      if (gameDt > 0) this.bild.smoke.emit(RAUCH - i, x, y + 0.42, z, Math.min(0.1, dt), 'hell', 1);
    });
  }

  /** Hausrat aufstellen, sobald die Modelldatei da ist (erst wenn der Spieler etwas vom Dorf sieht) */
  private bauen() {
    const g = this.g, k = (t: Teil) => g.idx(Math.floor(t.x), Math.floor(t.z));
    if (!this.anlagen.some((a) => a.teile.some((t) => g.seen[k(t)]))) return;
    const quelle = this.bild.lib.other('dorf');
    if (!quelle) return;
    this.fertig = true;
    quelle.updateMatrixWorld(true);
    for (const a of this.anlagen) for (const gruppe of ['platz', 'strand'] as const) {
      const teile = a.teile.filter((t) => t.gruppe === gruppe);
      const mesh = this.verbinden(quelle, teile);
      if (!mesh) continue;
      mesh.visible = false;
      this.group.add(mesh);
      this.stuecke.push({ mesh, kachel: k(teile[0]) });
    }
  }

  private lage(t: Teil): THREE.Matrix4 {
    const h = this.h, m = new THREE.Matrix4();
    if (t.was !== 'boot') {
      const y = t.was === 'feuer' || t.was === 'sitzplatz' ? h(t.x, t.z) : Math.min(h(t.x, t.z), (h(t.x + Math.cos(t.rot) * 0.4, t.z - Math.sin(t.rot) * 0.4) + h(t.x - Math.cos(t.rot) * 0.4, t.z + Math.sin(t.rot) * 0.4)) / 2);
      return m.makeRotationY(t.rot).setPosition(t.x, y - 0.004, t.z);
    }
    // Boot liegt schräg auf dem Ufer: Längsachse (Bug = −x) folgt dem Boden
    const dx = Math.cos(t.rot), dz = -Math.sin(t.rot), l = 0.45;
    const a = h(t.x + dx * l, t.z + dz * l), b = h(t.x - dx * l, t.z - dz * l);
    // auf Rundhölzern: etwas flacher als der Boden, damit der Bug nicht eintaucht
    const x = new THREE.Vector3(dx * l * 2, (a - b) * 0.55, dz * l * 2).normalize(), z = new THREE.Vector3(-dz, 0, dx), y = new THREE.Vector3().crossVectors(z, x);
    // so hoch, dass nirgends Sand durch den Boden des Boots schaut
    let hoch = -9;
    for (let i = -4; i <= 4; i++) { const q = i * 0.2; hoch = Math.max(hoch, h(t.x + dx * q, t.z + dz * q) - (x.y / Math.hypot(x.x, x.z)) * q); }
    return m.makeBasis(x, y, z).setPosition(t.x, hoch - 0.012, t.z);
  }

  /** mehrere Teile aus der Modelldatei zu einem Körper zusammenfassen (ein Zeichenaufruf) */
  private verbinden(quelle: THREE.Object3D, teile: Teil[]): THREE.Mesh | null {
    const src: { m: THREE.Mesh; mat: THREE.Matrix4 }[] = [];
    let n = 0, ni = 0;
    for (const t of teile) {
      const o = quelle.getObjectByName(t.was), lage = this.lage(t);
      o?.traverse((c) => {
        const m = c as THREE.Mesh;
        if (!m.isMesh) return;
        src.push({ m, mat: lage.clone().multiply(m.matrixWorld) });
        n += m.geometry.attributes.position.count; ni += m.geometry.index!.count;
      });
    }
    if (!src.length) return null;
    const P = new Float32Array(n * 3), N = new Int8Array(n * 4), U = new Float32Array(n * 2), C = new Uint8Array(n * 4), I = n > 65535 ? new Uint32Array(ni) : new Uint16Array(ni);
    const v = new THREE.Vector3(), nm = new THREE.Matrix3();
    let o = 0, oi = 0;
    for (const { m, mat } of src) {
      const a = m.geometry.attributes, idx = m.geometry.index!;
      nm.getNormalMatrix(mat);
      for (let i = 0; i < a.position.count; i++) {
        v.fromBufferAttribute(a.position, i).applyMatrix4(mat).toArray(P, (o + i) * 3);
        v.fromBufferAttribute(a.normal, i).applyMatrix3(nm).normalize();
        N[(o + i) * 4] = v.x * 127; N[(o + i) * 4 + 1] = v.y * 127; N[(o + i) * 4 + 2] = v.z * 127;
        U[(o + i) * 2] = a.uv.getX(i); U[(o + i) * 2 + 1] = a.uv.getY(i);
        C[(o + i) * 4] = a.color.getX(i) * 255; C[(o + i) * 4 + 1] = a.color.getY(i) * 255; C[(o + i) * 4 + 2] = a.color.getZ(i) * 255; C[(o + i) * 4 + 3] = 255;
      }
      for (let i = 0; i < idx.count; i++) I[oi + i] = idx.getX(i) + o;
      o += a.position.count; oi += idx.count;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(P, 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(N, 4, true));
    geo.setAttribute('uv', new THREE.BufferAttribute(U, 2));
    geo.setAttribute('color', new THREE.BufferAttribute(C, 4, true));
    geo.setIndex(new THREE.BufferAttribute(I, 1));
    const mesh = new THREE.Mesh(geo, src[0].m.material);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.name = 'dorf-hausrat';
    return mesh;
  }
}
