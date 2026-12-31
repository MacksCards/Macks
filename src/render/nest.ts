// Bild-Ebene des Piratennests (Paket M2, siehe layers.ts): Palisade mit Tor, Feuerstelle, Steg, Wrack, Kanonen, Beute
// und Boot, dazu die dunklen Flaggen und der ausgetretene Boden.
//
// Piratenkontor, Türme und Hütten sind normale Gebäude (scene.ts, Modelle aus public/models/nest.glb). Alles andere wird
// zu zwei Körpern zusammengefasst (Lager und Strand), dazu Flagge und Wimpel: höchstens vier Zeichenaufrufe. Gezeigt wird
// nur, wo der Spieler schon war – vorher verrät nichts das Nest. Lageplan: nestplan.ts.
import * as THREE from 'three';
import { HUMAN, type Game } from '../game';
import { NEST_BAUTEN, nest, nestOrt } from '../piraten';
import { SMOKE_DIST } from './citysigns';
import { calmClock, clothGeometry, clothMaterial } from './cloth';
import { nestBoden } from './dorfboden';
import { GRUNDRISS, type Teil } from './dorfplan';
import type { Fx } from './fx';
import type { ModelLibrary } from './glb';
import type { CameraSpot, RenderLayer } from './layers';
import { fussHoehe, nestAnlage, type NestAnlage } from './nestplan';
import type { Smoke } from './smoke';
import { verbinden } from './verbinden';

/** Was die Ebene von der Darstellung braucht */
interface Bild { lib: ModelLibrary; fx: Fx; smoke: Smoke; groundY(x: number, y: number, s: number): number }
const RAUCH = -910;
/** ab dieser Entfernung (Felder) eines eigenen Schiffs werden die Modelle geladen – weiter, als ein Schiff sieht */
const NAH = 45;
/** Flagge und Wimpel im Oberflächenbild von nest.glb (u von, u bis; v oben, v unten), siehe tools/modelle/nest/streifen.py */
const TUCH = { flagge: [0.01, 0.33], wimpel: [0.36, 0.65], oben: 0.8936, unten: 0.9971 };

export class NestEbene implements RenderLayer {
  group = new THREE.Group();
  private g!: Game;
  private h: (x: number, z: number) => number = () => 0;
  private anlage: NestAnlage | null = null;
  private stuecke: { mesh: THREE.Object3D; kachel: number }[] = [];
  private fahnen: THREE.InstancedMesh[] = [];
  private fertig = false;
  private da = false;
  private geholt = false;
  private uhr = 0;

  constructor(private bild: Bild) {}

  setGame(g: Game, height: (x: number, z: number) => number) {
    this.g = g; this.h = height;
    this.leeren();
    this.neu();
  }

  /** Lageplan (für Bilder-Skripte und spätere Bewohner) */
  get nestPlan(): NestAnlage | null { return this.anlage; }

  private leeren() {
    for (const s of this.stuecke) {
      this.group.remove(s.mesh);
      const m = s.mesh as THREE.Mesh;
      m.geometry.dispose();
      if (this.fahnen.includes(m as THREE.InstancedMesh)) (m.material as THREE.Material).dispose(); // das Bild selbst gehört der Modelldatei
    }
    this.stuecke = []; this.fahnen = []; this.fertig = false; this.geholt = false;
    this.bild.smoke.forget(RAUCH);
  }
  private neu() {
    this.da = !!nest(this.g);
    this.anlage = nestAnlage(this.g, this.h);
    nestBoden(this.anlage);
  }

  update(_t: number, gameDt: number, cam: CameraSpot) {
    const g = this.g;
    if (!!nest(g) !== this.da) { this.leeren(); this.neu(); }
    const a = this.anlage;
    if (!a) return;
    if (!this.fertig) { this.vorrat(); this.bauen(a); }
    for (const s of this.stuecke) s.mesh.visible = g.seen[s.kachel] === 1;
    const dt = Math.max(0, calmClock.value - this.uhr);
    this.uhr = calmClock.value;
    if (cam.dist >= SMOKE_DIST || dt <= 0 || dt > 1 || !a.teile.some((t) => t.was === 'nest-feuer')) return;
    const [x, z] = a.feuer;
    if (Math.abs(x - cam.x) > cam.dist * 1.3 + 6 || Math.abs(z - cam.z) > cam.dist * 1.3 + 6 || !g.seen[g.idx(Math.floor(x), Math.floor(z))]) return;
    const y = this.h(x, z);
    this.bild.fx.herd('nest', x, y + 0.05, z, Math.min(0.1, dt));
    if (gameDt > 0) this.bild.smoke.emit(RAUCH, x, y + 0.5, z, Math.min(0.1, dt), 'mittel', 0.9);
  }

  /** Modelle erst holen, wenn ein eigenes Schiff näher kommt (sonst lüde jeder Spielstart ein Nest, das man lange nicht sieht) */
  private vorrat() {
    const g = this.g, n = this.geholt ? null : nest(g);
    if (!n) return;
    const o = nestOrt(g, n);
    if (!n.known && !g.ships.some((s) => s.owner === HUMAN && Math.hypot(s.x - o.x, s.y - o.y) < NAH)) return;
    this.geholt = true;
    for (const t of NEST_BAUTEN) this.bild.lib.preload(t);
  }

  /** aufbauen, sobald die Modelldatei da ist (erst wenn der Spieler etwas vom Nest sieht) */
  private bauen(a: NestAnlage) {
    const g = this.g, k = (t: { x: number; z: number }) => g.idx(Math.floor(t.x), Math.floor(t.z));
    if (![...a.teile, ...a.bauten].some((t) => g.seen[k(t)])) return;
    const lib = this.bild.lib, quelle = lib.other('nest');
    // Die Fahnenmasten stehen an den Gebäudemodellen: warten, bis auch sie da sind (gleiche Datei)
    const haupt = quelle && lib.building('piratennest'), turm = quelle && lib.building('piratenturm');
    if (!quelle || !haupt || !turm) return;
    this.fertig = true;
    quelle.updateMatrixWorld(true);
    const dazu = (mesh: THREE.Object3D, kachel: number) => { mesh.visible = false; this.group.add(mesh); this.stuecke.push({ mesh, kachel }); };
    for (const gruppe of ['platz', 'strand'] as const) {
      const teile = a.teile.filter((t) => t.gruppe === gruppe);
      const mesh = verbinden(quelle, teile.map((t) => ({ was: t.was.slice(5), lage: this.lage(t) })), 'nest-' + gruppe);
      if (mesh) dazu(mesh, k(teile[0]));
    }
    // Flagge am Mast, Wimpel an den Türmen
    let bild: THREE.Texture | null = null;
    quelle.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; bild ??= m?.map ?? null; });
    if (!bild) return;
    for (const [art, was, modell, lang, hoch] of [['flagge', 'piratennest', haupt, 0.78, 0.5], ['wimpel', 'piratenturm', turm, 0.5, 0.33]] as const) {
      const orte = a.bauten.filter((b) => b.was === was), at = modell.userData.flagAt as [number, number, number] | undefined;
      if (!orte.length || !at) continue;
      const geo = clothGeometry(lang, hoch, 0, 9, 4), cuv = geo.getAttribute('cuv'), [u0, u1] = TUCH[art];
      const uv = new Float32Array(cuv.count * 2);
      for (let i = 0; i < cuv.count; i++) { uv[i * 2] = u0 + (u1 - u0) * cuv.getX(i); uv[i * 2 + 1] = TUCH.oben + (TUCH.unten - TUCH.oben) * cuv.getY(i); }
      geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
      const mat = clothMaterial();
      mat.map = bild; mat.alphaTest = 0.45;
      const f = new THREE.InstancedMesh(geo, mat, orte.length);
      orte.forEach((b, i) => {
        const s = was === 'piratennest' ? 1.5 : 0.5, c = Math.cos(b.rot), n = Math.sin(b.rot), y = fussHoehe(b.was, this.bild.groundY(Math.round(b.x - s), Math.round(b.z - s), s * 2), this.h(b.x, b.z));
        f.setMatrixAt(i, new THREE.Matrix4().makeRotationY(Math.PI / 2 + (i - 0.5) * 0.1).setPosition(b.x + at[0] * c + at[2] * n, y + at[1], b.z - at[0] * n + at[2] * c));
      });
      f.castShadow = true;
      f.frustumCulled = false;
      this.fahnen.push(f);
      dazu(f, k(orte[0]));
    }
  }

  private lage(t: Teil): THREE.Matrix4 {
    const h = this.h, m = new THREE.Matrix4(), c = Math.cos(t.rot), s = Math.sin(t.rot), at = (q: number, d: number) => h(t.x + c * q + s * d, t.z - s * q + c * d);
    const x = new THREE.Vector3(c, 0, -s), y = new THREE.Vector3(0, 1, 0), z = new THREE.Vector3(s, 0, c);
    if (t.was === 'nest-steg') return m.makeBasis(x, y, z).setPosition(t.x, Math.max(0.21, at(0, 0) + 0.035, at(0.2, 0) + 0.035, at(-0.2, 0) + 0.035), t.z);
    if (t.was === 'nest-boot' || t.was === 'nest-wrack') {
      // liegt schräg auf dem Ufer: Längsachse folgt dem Boden, so hoch, dass nirgends Sand durch die Planken schaut
      const l = t.was === 'nest-boot' ? 0.5 : 1.3, neigung = Math.max(-0.2, Math.min(0.2, ((at(l, 0) - at(-l, 0)) / (2 * l)) * (t.was === 'nest-boot' ? 0.6 : 0.45)));
      x.y = neigung;
      if (t.was === 'nest-wrack') z.y = Math.max(-0.12, Math.min(0.12, (at(0, 0.6) - at(0, -0.6)) / 2.4));
      x.normalize(); z.normalize(); y.crossVectors(z, x).normalize(); z.crossVectors(x, y);
      let hoch = -9;
      for (let i = -5; i <= 5; i++) { const q = (i / 5) * l; hoch = Math.max(hoch, at(q, 0) - neigung * q); }
      return m.makeBasis(x, y, z).setPosition(t.x, hoch - (t.was === 'nest-boot' ? 0.012 : 0.03), t.z);
    }
    if (t.was.startsWith('nest-palisade') || t.was === 'nest-tor') {
      // folgt der Steigung: beide Enden auf dem Boden, die Stämme bleiben senkrecht
      const l = t.lang ?? 1, a = at(-l / 2, 0), b = at(l / 2, 0);
      x.multiplyScalar(l * 1.02); x.y = b - a;
      return m.makeBasis(x, y, z).setPosition(t.x, Math.min((a + b) / 2, at(0, 0)), t.z);
    }
    // liegt am Boden an: Neigung in beide Richtungen, damit nichts schwebt oder versinkt
    const [x0, x1, z0, z1] = GRUNDRISS[t.was], rx = (at(x1 * 0.8, 0) - at(x0 * 0.8, 0)) / ((x1 - x0) * 0.8), rz = (at(0, z1 * 0.8) - at(0, z0 * 0.8)) / ((z1 - z0) * 0.8);
    x.y = rx; z.y = rz; x.normalize(); z.normalize(); y.crossVectors(z, x).normalize(); z.crossVectors(x, y);
    return m.makeBasis(x, y, z).setPosition(t.x, at(0, 0) - 0.006, t.z);
  }
}
