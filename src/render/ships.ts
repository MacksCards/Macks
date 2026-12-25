// Schiffe: Modelle (klein/groß, Piraten), Fahnen in Besitzerfarbe, Kanonen, Bewegung, Auswahl, Fahrtroute, Untergang.
import * as THREE from 'three';
import { SHIPS } from '../data';
import { whiteFlag } from '../combat';
import { Game, Ship } from '../game';
import { Builder, M, Paint } from './kit';
import { buildingMaterial } from './materials';
import { clothGeometry, clothMaterial, calmClock, tickCalm } from './cloth';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Fx } from './fx';

/** gewölbtes Segel (Ausschnitt eines Zylindermantels), Bauch nach vorne (+z) */
function sail(b: Builder, w: number, h: number, paint: Paint, x: number, y: number, z: number) {
  const r = w * 0.9, th = 2 * Math.asin(Math.min(0.99, w / 2 / r));
  b.add(new THREE.CylinderGeometry(r, r, h, 8, 1, true, -th / 2, th), paint, x, y + h / 2, z - r * Math.cos(th / 2) + 0.03);
}

function shipGeometry(large: boolean, pirate: boolean): THREE.BufferGeometry {
  const b = new Builder();
  const hull: Paint = pirate ? { c: 0x3a2a20, p: 3 } : M.bretterDunkel;
  const hullLight: Paint = pirate ? { c: 0x4a382a, p: 3 } : M.bretter;
  const canvas: Paint = pirate ? { c: 0x2e2a26, p: 0 } : { c: 0xf1e8d0, p: 0 };
  const L = large ? 1.5 : 1.3;
  // Rumpf: geschwungen durch gestaffelte Planken, Kiel, Bug, Heck
  b.box(0.5, 0.22, L, hull, 0, -0.12, -0.05);
  b.box(0.42, 0.12, L - 0.1, hullLight, 0, -0.18, -0.05);
  b.box(0.54, 0.04, L * 0.9, M.dunkelholz, 0, -0.02, -0.05); // Barkholz
  b.box(0.52, 0.025, L * 0.92, { c: 0xb08a4a, p: 0 }, 0, 0.06, -0.05); // Zierleiste
  b.add(new THREE.ConeGeometry(0.25, 0.45, 4, 1).rotateX(Math.PI / 2).rotateZ(Math.PI / 4), hull, 0, -0.02, L / 2 + 0.15, 0, 0, 0, 1, 0.5, 1);
  b.box(0.5, 0.03, L, M.bretter, 0, 0.1, -0.05); // Deck
  // Achterkastell mit Heckfenstern und Laternen
  const sz = -L / 2 + 0.1;
  b.box(0.52, large ? 0.36 : 0.26, 0.38, hull, 0, 0.1, sz);
  b.box(0.54, 0.03, 0.4, M.dunkelholz, 0, large ? 0.46 : 0.36, sz);
  for (const x of [-0.14, 0, 0.14]) b.box(0.08, 0.08, 0.02, { c: 0xffd98a, p: 0 }, x, large ? 0.28 : 0.2, sz - 0.2);
  b.box(0.46, 0.02, 0.02, { c: 0xb08a4a, p: 0 }, 0, large ? 0.38 : 0.3, sz - 0.2);
  for (const s of [-1, 1]) { b.cyl(0.02, 0.025, 0.06, 6, M.gold, s * 0.22, large ? 0.48 : 0.38, sz - 0.18); }
  // Vorderkastell
  b.box(0.48, 0.14, 0.24, hull, 0, 0.1, L / 2 - 0.15);
  // Reling mit Stützen
  for (const s of [-1, 1]) {
    b.box(0.02, 0.06, L * 0.75, M.holz, s * 0.25, 0.13, 0);
    for (let i = 0; i < 6; i++) b.box(0.02, 0.06, 0.02, M.dunkelholz, s * 0.25, 0.1, -L * 0.35 + i * L * 0.14);
  }
  // Masten, Rahen, Segel
  const masts: [number, number][] = large ? [[0.42, 1.3], [-0.05, 1.45], [-0.48, 1.05]] : [[0.25, 1.2], [-0.3, 1.0]];
  for (const [mz, h] of masts) {
    b.cyl(0.025, 0.032, h, 7, M.dunkelholz, 0, 0.08, mz);
    b.cyl(0.06, 0.06, 0.04, 8, M.bretterDunkel, 0, 0.08 + h * 0.72, mz); // Mastkorb
    const yards = h > 1.1 ? [0.38, 0.86] : [0.36, 0.76];
    yards.forEach((yy, i) => {
      const w = (i === 0 ? 0.64 : 0.5) * (large ? 1.08 : 1);
      b.box(w + 0.06, 0.025, 0.025, M.dunkelholz, 0, 0.08 + yy * h + (i === 0 ? 0.38 : 0.28) * h * 0.95, mz);
      sail(b, w, (i === 0 ? 0.38 : 0.28) * h, canvas, 0, 0.08 + yy * h, mz + 0.02);
    });
    // Wanten (Seile) zu beiden Seiten
    for (const s of [-1, 1]) {
      const top = 0.08 + h * 0.7;
      const len = Math.hypot(0.24, top - 0.12);
      b.add(new THREE.BoxGeometry(0.008, len, 0.008), { c: 0x3a2e22, p: 0 }, s * 0.12, (top + 0.12) / 2, mz, 0, 0, s * Math.atan2(0.24, top - 0.12));
    }
  }
  // Klüverbaum, Vorsegel, Stag
  b.cyl(0.015, 0.015, 0.55, 5, M.dunkelholz, 0, 0.12, L / 2 + 0.25, Math.PI / 2.6);
  const jib = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0.25, L / 2 + 0.45), new THREE.Vector3(0, 1.0 * masts[0][1], masts[0][0]), new THREE.Vector3(0, 0.22, masts[0][0] + 0.05)]);
  jib.setIndex([0, 1, 2, 2, 1, 0]);
  b.add(jib, canvas, 0, 0, 0);
  // Ruder, Anker
  b.box(0.03, 0.26, 0.08, M.dunkelholz, 0, -0.2, -L / 2 - 0.08);
  b.box(0.02, 0.12, 0.02, M.eisen, 0.24, 0.0, L / 2 - 0.05);
  b.box(0.08, 0.02, 0.02, M.eisen, 0.24, -0.06, L / 2 - 0.05);
  // Fracht an Deck
  b.barrel(0.12, 0.05, 0.12, 0.05, 0.1); b.crate(-0.1, -0.05, 0.12, 0.1);
  if (pirate) for (let i = 0; i < 2; i++) b.barrel(-0.12 + i * 0.07, 0.3, 0.12, 0.045, 0.09);
  return b.geometry();
}

/** Stückpforten + Kanonenrohre auf beiden Seiten */
function gunGeometry(large: boolean): THREE.BufferGeometry {
  const b = new Builder();
  const n = large ? 6 : 4, L = large ? 1.5 : 1.3;
  for (const s of [-1, 1]) for (let i = 0; i < n; i++) {
    const z = -L * 0.32 + (i / (n - 1)) * L * 0.62;
    b.box(0.02, 0.07, 0.08, { c: 0x1a1512, p: 0 }, s * 0.255, -0.06, z);
    b.box(0.015, 0.075, 0.09, { c: 0x8a2e22, p: 0 }, s * 0.262, 0.0, z); // aufgeklappter Deckel
    b.add(new THREE.CylinderGeometry(0.018, 0.022, 0.12, 7).rotateZ(Math.PI / 2), M.eisen, s * 0.29, -0.06, z);
  }
  return b.geometry();
}

/**
 * Fahne am Masttopp (in Schiffs-Maßen): ein kurzer Flaggenstock setzt die Mastspitze nach oben fort, das Tuch
 * hängt ganz oben daran und weht nach achtern. Die Unterkante des Tuchs liegt über der Mastspitze – so liegt
 * die Fahne in der üblichen Schrägansicht über den Segeln (nicht als Farbfleck auf dem obersten Segel) und
 * ist klar als Fahne zu erkennen. Das Tuch läuft zum Ende hin etwas schmaler zu (wie ein Schiffswimpel).
 */
const FLAG_LEN = 0.27, FLAG_H = 0.105, STAFF_H = 0.24;
const SHIP_FLAG = clothGeometry(FLAG_LEN, FLAG_H, 0.4, 8, 3);
/** Flaggenstock (Fuß bei y = 0) mit kleinem Knauf oben */
const STAFF_GEO = (() => {
  const pole = new THREE.CylinderGeometry(0.006, 0.009, STAFF_H, 5).translate(0, STAFF_H / 2, 0);
  const knob = new THREE.SphereGeometry(0.014, 6, 4).translate(0, STAFF_H + 0.008, 0);
  return mergeGeometries([pole, knob])!;
})();
/** Umriss eines Schiffs von oben als heller Rahmen auf dem Wasser (Bug bei +z, 1,9 Felder lang): steht da, solange das Modell lädt */
const UMRISS_GEO = (() => {
  const rumpf = <P extends THREE.Path>(p: P, w: number, l: number): P => {
    p.moveTo(-w * 0.75, l); p.lineTo(w * 0.75, l);
    p.quadraticCurveTo(w * 1.1, l * 0.2, w, -l * 0.35); p.quadraticCurveTo(w * 0.7, -l * 0.8, 0, -l);
    p.quadraticCurveTo(-w * 0.7, -l * 0.8, -w, -l * 0.35); p.quadraticCurveTo(-w * 1.1, l * 0.2, -w * 0.75, l);
    return p;
  };
  const s = rumpf(new THREE.Shape(), 0.3, 0.95);
  s.holes.push(rumpf(new THREE.Path(), 0.2, 0.83));
  return new THREE.ShapeGeometry(s, 8).rotateX(-Math.PI / 2);
})();
/** Spitze des Großmasts am Code-Schiff (Lage im Schiff) */
function codeMastTop(large: boolean): THREE.Vector3 {
  return large ? new THREE.Vector3(0, 0.08 + 1.45, -0.05) : new THREE.Vector3(0, 0.08 + 1.2, 0.25);
}

/** höchster Punkt eines Modells (= Spitze des höchsten Masts), in Koordinaten von root */
function highestPoint(root: THREE.Object3D, obj: THREE.Object3D): THREE.Vector3 {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert(), m = new THREE.Matrix4(), v = new THREE.Vector3();
  const best = new THREE.Vector3(0, -Infinity, 0);
  obj.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const pos = mesh.geometry.getAttribute('position');
    if (!pos) return;
    m.multiplyMatrices(inv, mesh.matrixWorld);
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(m);
      if (v.y > best.y) best.copy(v);
    }
  });
  return best.y > -Infinity ? best : new THREE.Vector3(0, 1.4, 0);
}

interface View { real?: boolean; mesh: THREE.Mesh; ring: THREE.Mesh; wake: THREE.Mesh; flag: THREE.Mesh; staff: THREE.Mesh; guns: THREE.Mesh; key: string; sink?: number; hpFrac: number; top: number; half: number }

/** Platz für so viele Routenpunkte wird am Anfang angelegt (wächst nur bei sehr langen Routen) */
const ROUTE_POINTS = 128;

export class ShipLayer {
  group = new THREE.Group();
  private views = new Map<number, View>();
  private geos = new Map<string, THREE.BufferGeometry>();
  private gunGeos = [gunGeometry(false), gunGeometry(true)];
  private mat = buildingMaterial();
  private gunMat = buildingMaterial({ metalness: 0.5, roughness: 0.4 });
  private flagMats = new Map<number, THREE.Material>();
  private staffMat = new THREE.MeshStandardMaterial({ color: 0x3a2a1c, roughness: 0.7, metalness: 0 });
  private sinkMat = buildingMaterial({ transparent: true });
  // Auswahlring und Kielwasser: für alle Schiffe dieselbe Form und Farbe (nichts wird je Schiff neu angelegt)
  private ringGeo = new THREE.RingGeometry(0.95, 1.1, 40).rotateX(-Math.PI / 2);
  private ringMat = new THREE.MeshBasicMaterial({ color: 0xffe066, transparent: true, opacity: 0.9, depthWrite: false });
  private wakeGeo = new THREE.PlaneGeometry(0.5, 1.6).rotateX(-Math.PI / 2).translate(0, 0, -1.2);
  private wakeMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.25, depthWrite: false });
  /** Fahrtroute: feste Datenfelder, je Bild werden nur Zahlen hineingeschrieben (kein neuer Grafikspeicher) */
  route: THREE.Line;
  private routeCap = 0;
  private alive = new Set<number>();
  private lastT = 0;
  selected: number | null = null;
  /** (U4) mehrere gewählte Schiffe (Flotte): je ein Ring */
  multi = new Set<number>();
  /** Effekte (Blasen beim Untergang); setzt die Szene */
  fx?: Fx;

  constructor(private g: Game) {
    this.route = new THREE.Line(this.routeGeometry(ROUTE_POINTS), new THREE.LineDashedMaterial({ color: 0xffffff, dashSize: 0.5, gapSize: 0.35, transparent: true, opacity: 0.8 }));
    this.route.frustumCulled = false;
    this.route.visible = false;
    this.group.add(this.route);
  }

  /** Routen-Geometrie mit Platz für cap Punkte (Lage und Streckenlänge für die Strichelung) */
  private routeGeometry(cap: number) {
    this.routeCap = cap;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(cap * 3), 3).setUsage(THREE.DynamicDrawUsage));
    geo.setAttribute('lineDistance', new THREE.BufferAttribute(new Float32Array(cap), 1).setUsage(THREE.DynamicDrawUsage));
    geo.setDrawRange(0, 0);
    return geo;
  }

  /** Route zeichnen: Startpunkt (Schiff) + Wegpunkte; Strecke wird selbst aufsummiert */
  private drawRoute(x0: number, z0: number, path: [number, number][]) {
    const n = path.length + 1;
    if (n > this.routeCap) {
      // sehr lange Route: einmalig größeren Platz anlegen, alten freigeben
      let cap = this.routeCap;
      while (cap < n) cap *= 2;
      this.route.geometry.dispose();
      this.route.geometry = this.routeGeometry(cap);
    }
    const geo = this.route.geometry;
    const pos = geo.attributes.position as THREE.BufferAttribute, dist = geo.attributes.lineDistance as THREE.BufferAttribute;
    const P = pos.array as Float32Array, D = dist.array as Float32Array;
    let px = x0, pz = z0, sum = 0;
    P[0] = x0; P[1] = 0.1; P[2] = z0; D[0] = 0;
    for (let i = 1; i < n; i++) {
      const x = path[i - 1][0], z = path[i - 1][1];
      sum += Math.hypot(x - px, z - pz);
      P[i * 3] = x; P[i * 3 + 1] = 0.1; P[i * 3 + 2] = z; D[i] = sum;
      px = x; pz = z;
    }
    pos.clearUpdateRanges(); pos.addUpdateRange(0, n * 3); pos.needsUpdate = true;
    dist.clearUpdateRanges(); dist.addUpdateRange(0, n); dist.needsUpdate = true;
    geo.setDrawRange(0, n);
  }

  /** Materialien für das Vorwärmen der Grafik-Programme (Untergang, Ring, Kielwasser) */
  warmMaterials(): THREE.Material[] { return [this.sinkMat, this.ringMat, this.wakeMat, this.mat, this.gunMat, this.staffMat, this.flagMat(0xffffff)]; }

  setGame(g: Game) {
    this.g = g;
    for (const v of this.views.values()) this.group.remove(v.mesh, v.ring, v.wake);
    this.views.clear();
    this.selected = null;
    this.multi.clear(); // (U4)
  }

  private isPirate(s: Ship) { return s.type === 'pirat' || !!this.g.players[s.owner]?.pirate; }
  private isLarge(s: Ship) { return s.type === 'handel_gross' || s.type === 'krieg_gross' || s.type === 'pirat'; }

  private geo(large: boolean, pirate: boolean) {
    const key = `${large ? 1 : 0}${pirate ? 1 : 0}`;
    let g = this.geos.get(key);
    if (!g) { g = shipGeometry(large, pirate); this.geos.set(key, g); }
    return g;
  }

  private flagMat(color: number) {
    let m = this.flagMats.get(color);
    if (!m) { m = clothMaterial(color); this.flagMats.set(color, m); }
    return m;
  }

  /** Liefert ein geladenes Meshy-Schiffsmodell (Kopie) oder null */
  models: ((id: string) => THREE.Object3D | null) | null = null;
  /** Lädt dieses Schiffsmodell noch? Dann sind statt des Schiffs sein Umriss auf dem Wasser und eine große Fahne zu sehen (nie das einfache Schiff aus Code) */
  waiting: ((id: string) => boolean) | null = null;
  /** ohne Tiefenprüfung: sonst schwappen die Wellen darüber */
  private umrissMat = new THREE.MeshBasicMaterial({ color: 0xf4ead2, transparent: true, opacity: 0.9, depthWrite: false, depthTest: false, side: THREE.DoubleSide });
  private hidden = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
  private darkMats = new Map<THREE.Material, THREE.MeshStandardMaterial>();
  /** Mastspitze je Meshy-Modell (Lage im Schiff) */
  private mastTops = new Map<string, THREE.Vector3>();

  /** Nach dem Laden der Modelle alle Schiffe neu aufbauen */
  resetViews() {
    for (const v of this.views.values()) if (v.sink === undefined) this.group.remove(v.mesh, v.ring, v.wake);
    for (const [id, v] of this.views) if (v.sink === undefined) this.views.delete(id);
  }

  /** Meshy-Modell passend zum Code-Schiff ausrichten (Bug nach +z, Länge wie das Code-Modell) */
  private realModel(war: boolean, pirate: boolean): THREE.Object3D | null {
    const m = this.models?.(war ? 'schiff-krieg' : 'schiff-handel');
    if (!m) return null;
    const box = new THREE.Box3().setFromObject(m);
    const d = box.getSize(new THREE.Vector3());
    const wrap = new THREE.Group();
    if (d.x > d.z) m.rotation.y = Math.PI / 2; // längs auf die z-Achse drehen
    const len = Math.max(d.x, d.z), s = 1.9 / Math.max(len, 0.001);
    m.scale.multiplyScalar(s);
    const c = box.getCenter(new THREE.Vector3());
    const cx = (d.x > d.z ? -c.z : c.x) * s, cz = (d.x > d.z ? c.x : c.z) * s;
    m.position.set(-cx, -box.min.y * s - 0.18, -cz);
    m.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.castShadow = true;
      if (pirate) { // Piraten: dunkle Segel und Rumpf (dunkle Kopie nur einmal je Material anlegen)
        const src = mesh.material as THREE.MeshStandardMaterial;
        let mat = this.darkMats.get(src);
        if (!mat) { mat = src.clone(); mat.color.multiplyScalar(0.3); this.darkMats.set(src, mat); }
        mesh.material = mat;
      }
    });
    wrap.add(m);
    return wrap;
  }

  private view(s: Ship): View {
    const large = this.isLarge(s), pirate = this.isPirate(s);
    const key = `${large}${pirate}`;
    let v = this.views.get(s.id);
    if (v && v.key === key) return v;
    if (v) { this.group.remove(v.mesh, v.ring, v.wake); this.views.delete(s.id); }
    const mesh = new THREE.Mesh(this.geo(large, pirate), this.mat);
    mesh.castShadow = true;
    mesh.userData.shipId = s.id;
    const flag = new THREE.Mesh(SHIP_FLAG, this.flagMat(pirate ? 0x111111 : this.g.players[s.owner]?.color ?? 0x2f6fd0));
    // Fahne hängt am Flaggenstock auf der Spitze des Großmasts und weht nach achtern (Heck)
    const staff = new THREE.Mesh(STAFF_GEO, this.staffMat);
    const setTop = (p: THREE.Vector3) => {
      staff.position.copy(p);
      flag.position.set(p.x, p.y + STAFF_H - 0.004, p.z);
    };
    setTop(codeMastTop(large));
    flag.rotation.y = Math.PI;
    mesh.add(staff, flag);
    const guns = new THREE.Mesh(this.gunGeos[large ? 1 : 0], this.gunMat);
    guns.castShadow = true;
    mesh.add(guns);
    const ring = new THREE.Mesh(this.ringGeo, this.ringMat);
    ring.visible = false;
    const wake = new THREE.Mesh(this.wakeGeo, this.wakeMat);
    // echtes 3D-Modell, wenn vorhanden: das Code-Schiff bleibt unsichtbar (für Antippen und Bewegung)
    const war = s.type === 'krieg_klein' || s.type === 'krieg_gross' || pirate;
    const real = this.realModel(war, pirate);
    const soon = !real && !!this.waiting?.(war ? 'schiff-krieg' : 'schiff-handel');
    if (soon) {
      (mesh as THREE.Mesh).material = this.hidden as unknown as THREE.MeshStandardMaterial;
      mesh.castShadow = false; guns.visible = false;
      // Umriss auf dem Wasser und eine große Fahne in Besitzerfarbe: hier liegt das Schiff, gleich ist es zu sehen
      const umriss = new THREE.Mesh(UMRISS_GEO, this.umrissMat);
      umriss.position.y = 0.05;
      umriss.renderOrder = 4;
      (staff as THREE.Mesh).material = this.umrissMat; // heller Mast, damit er sich vom dunklen Wasser abhebt
      staff.renderOrder = 5;
      mesh.add(umriss);
      staff.scale.set(4, 1.5 / STAFF_H, 4);
      staff.position.set(0, -0.1, 0);
      flag.scale.setScalar(3.4);
      flag.position.set(0, 1.38, 0);
    }
    if (real) {
      (mesh as THREE.Mesh).material = this.hidden as unknown as THREE.MeshStandardMaterial;
      mesh.castShadow = false; guns.visible = false; mesh.add(real);
      // Fahne in Besitzerfarbe an der Spitze des höchsten Masts (höchster Punkt des Modells, je Modell einmal gesucht)
      const mk = `${s.type === 'krieg_klein' || s.type === 'krieg_gross' || pirate}${pirate}`;
      let top = this.mastTops.get(mk);
      if (!top) { top = highestPoint(mesh, real); this.mastTops.set(mk, top); }
      setTop(new THREE.Vector3(top.x, top.y - 0.03, top.z));
    }
    const top = Math.max(flag.position.y, real ? 0 : 1.5);
    // halbe Länge (Meshy-Modelle sind auf 1,9 Felder Länge gebracht, siehe realModel)
    const geo = mesh.geometry;
    if (!geo.boundingBox) geo.computeBoundingBox();
    const half = real ? 0.95 : Math.max(geo.boundingBox!.max.z, -geo.boundingBox!.min.z);
    v = { mesh, ring, wake, flag, staff, guns, key, hpFrac: 1, real: !!real || soon, top, half };
    this.group.add(mesh, ring, wake);
    this.views.set(s.id, v);
    return v;
  }

  /** Schiff geht unter (wird gleich aus der Spielliste entfernt) */
  sink(id: number) {
    const v = this.views.get(id);
    if (!v || v.sink !== undefined) return;
    v.sink = 0;
    v.ring.visible = false;
    v.wake.visible = false;
    if (this.selected === id) this.selected = null;
    this.multi.delete(id); // (U4)
  }

  /** Höhe und Position eines Schiffs für Lebensbalken/Rauch; r = Halbmesser (halbe Schiffslänge bzw. Ring) in Feldern */
  shown: { s: Ship; x: number; z: number; frac: number; scale: number; top: number; r: number }[] = [];

  update(t: number) {
    const dt = Math.min(0.1, Math.max(0, t - this.lastT));
    this.lastT = t;
    // Schaukeln und Fahnen nach der Ruhe-Uhr: stehen in der Pause still statt zu ruckeln (s. cloth.ts)
    tickCalm(t);
    const ct = calmClock.value;
    const alive = this.alive;
    alive.clear();
    this.shown.length = 0;
    for (const s of this.g.ships) {
      alive.add(s.id);
      const v = this.view(s);
      if (v.sink !== undefined) continue;
      const visible = s.owner === 0 || this.g.seen[this.g.idx(Math.floor(s.x), Math.floor(s.y))] === 1;
      const [sx, sy] = this.g.ip(s), sdir = this.g.ipDir(s);
      v.mesh.visible = visible;
      const large = this.isLarge(s);
      const scale = large ? 1.6 : 1.3;
      const max = SHIPS[s.type ?? 'handel_klein'].hp;
      const frac = s.hp === undefined ? 1 : Math.max(0, s.hp / max);
      v.hpFrac = frac;
      const bob = Math.sin(ct * 1.6 + s.id) * 0.03;
      v.mesh.position.set(sx, 0.08 + bob - (1 - frac) * 0.06, sy);
      v.mesh.scale.setScalar(scale);
      // beschädigt: Schlagseite
      v.mesh.rotation.set(Math.sin(ct * 1.3 + s.id) * 0.04, sdir, Math.cos(ct * 1.1 + s.id) * 0.05 + (1 - frac) * 0.12);
      v.guns.visible = !v.real && (s.guns ?? 0) > 0;
      // Fahne flattert; weiße Flagge statt der Besitzerfarbe, solange sie gehisst ist
      // (das Tuch schlägt im Grafikprogramm Wellen, hier pendelt es nur leicht um den Mast)
      v.flag.rotation.y = Math.PI + Math.sin(ct * 0.8 + s.id) * 0.15;
      const flagMat = this.flagMat(whiteFlag(this.g, s) ? 0xf2efe6 : this.isPirate(s) ? 0x111111 : this.g.players[s.owner]?.color ?? 0x2f6fd0);
      if (v.flag.material !== flagMat) v.flag.material = flagMat;
      v.ring.visible = this.selected === s.id || this.multi.has(s.id); // (U4) Flotte
      v.ring.position.set(sx, 0.06, sy);
      v.wake.visible = visible && s.path.length > 0;
      v.wake.position.set(sx, 0.04, sy);
      v.wake.rotation.y = sdir;
      if (visible) this.shown.push({ s, x: sx, z: sy, frac, scale, top: v.mesh.position.y + v.top * scale, r: Math.max(1.1, v.half * scale) });
    }
    for (const [id, v] of this.views) {
      if (alive.has(id) && v.sink === undefined) continue;
      if (v.sink === undefined) { this.group.remove(v.mesh, v.ring, v.wake); this.views.delete(id); continue; }
      // Untergang: Bug hebt sich, Schiff neigt sich und sinkt
      v.sink += dt;
      const k = Math.min(1, v.sink / 4);
      if (v.mesh.material !== this.sinkMat && v.sink > 2.5) v.mesh.material = this.sinkMat;
      v.mesh.position.y = 0.08 - k * k * 1.6;
      v.mesh.rotation.x = -k * 0.5;
      v.mesh.rotation.z = k * 0.6;
      if (v.mesh.visible && Math.random() < 0.6) this.fx?.bubbles(v.mesh.position.x, v.mesh.position.z, 2);
      if (v.sink > 4.5) { this.group.remove(v.mesh, v.ring, v.wake); this.views.delete(id); }
    }
    // Fahrtroute des ausgewählten Schiffs
    let sel: Ship | undefined;
    if (this.selected !== null) for (const s of this.g.ships) if (s.id === this.selected) { sel = s; break; }
    if (sel && sel.path.length) {
      const [sx0, sy0] = this.g.ip(sel);
      this.drawRoute(sx0, sy0, sel.path);
      this.route.visible = true;
    } else this.route.visible = false;
  }

  /** Schiff unter dem Finger (oder in dessen Nähe) */
  pick(ray: THREE.Raycaster): Ship | undefined {
    const meshes = Array.from(this.views.values()).filter((v) => v.sink === undefined && v.mesh.visible).map((v) => v.mesh);
    const hit = ray.intersectObjects(meshes, false)[0];
    if (hit) return this.g.ships.find((s) => s.id === hit.object.userData.shipId);
    // großzügig: Schiff nahe am Treffpunkt auf Wasserhöhe (eigene zuerst, dann sichtbare fremde)
    const p = new THREE.Vector3();
    if (!ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.1), p)) return undefined;
    const near = (s: Ship) => Math.hypot(s.x - p.x, s.y - p.z) < 1.4;
    return this.g.ships.find((s) => s.owner === 0 && near(s)) ?? this.g.ships.find((s) => near(s) && this.views.get(s.id)?.mesh.visible && this.views.get(s.id)?.sink === undefined);
  }
}
