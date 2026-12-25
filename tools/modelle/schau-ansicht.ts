// Ansicht im Browser: zeigt eine Figur (GLB) im Licht des Spiels auf dem echten Spiel-Gras.
// Wird von schau.mjs gebündelt und gesteuert (window.schau.*). Licht, Tonwerte, Gras und Kamerawinkel sind
// dieselben wie in src/render/scene.ts und terrain.ts – ändert sich dort etwas, hier nachziehen.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
import { clone as skelettKopie } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { buildingMaterial } from '../../src/render/materials';
// Diese Namen gibt es in den Spieldateien, sie sind dort aber nicht nach außen gegeben; schau.mjs hängt das beim Bündeln an
// @ts-ignore
import { TERRAIN_GLSL } from '../../src/render/terrain';
// @ts-ignore
import { tuft } from '../../src/render/vegetation';
// @ts-ignore
import { KINDS } from '../../src/render/units';
// @ts-ignore
import { sheepDef, pigDef, deerDef, workerGeo, legGeo, WORKER_LEG } from '../../src/render/life';
import { besitzerfarbe } from './besitzerfarbe';
import { schaffarben, type SchafVariante } from './schaf/schaffarben';
import { tierfarben, type TierVariante } from './tiere/tierfarben';

const LAND_Y = 0.3; // Bodenhöhe im Spiel
interface Bew { name: string; dauer: number; weg: number; schleife?: boolean }
interface Meta { id?: string; hoehe?: number; massstab?: number; bewegungen?: Bew[]; varianten?: SchafVariante[]; teile?: Record<string, string[]>; farbkanaele?: string }

let r: THREE.WebGLRenderer, scene: THREE.Scene, sun: THREE.DirectionalLight, gras: THREE.InstancedMesh;
const sunDir = new THREE.Vector3();
const cam = new THREE.PerspectiveCamera(38, 1, 0.02, 900);
let vorlage: THREE.Object3D, fernVorlage: THREE.Object3D | null = null, clips: THREE.AnimationClip[] = [], meta: Meta = {};
let M = 0.5; // Größe im Spiel: 1 Modelleinheit = 0,5 Felder
let hoehe = 1;
let mass = 1; // größtes Maß fürs Bild: lange Tiere brauchen mehr Abstand als hohe Menschen
/** Variante nach Häufigkeit auswürfeln (fest je Nummer). */
function gewichtet(nr: number): SchafVariante | undefined {
  const l = meta.varianten;
  if (!l) return undefined;
  let r = ((nr * 0.618034 + 0.15) % 1) * l.reduce((a, v) => a + v.haeufig, 0);
  return l.find((v) => (r -= v.haeufig) < 0) ?? l[0];
}
/** Farben einer Variante einsetzen: Schaf mit eigener Maske, alle anderen Tiere über tierfarben.ts */
let besitzer = new THREE.Color('#a8322a');
const einfaerben = (mat: THREE.MeshStandardMaterial, v: SchafVariante) => (meta.farbkanaele === 'tier' ? tierfarben(mat, v as unknown as TierVariante, besitzer) : schaffarben(mat, v));
let variante = 0; // Farbvariante (Tiere mit „varianten“ in der Meta-Datei)
const blatt = document.createElement('canvas');

function szene() {
  r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  r.setPixelRatio(1);
  r.shadowMap.enabled = true;
  r.shadowMap.type = THREE.PCFSoftShadowMap;
  r.toneMapping = THREE.ACESFilmicToneMapping;
  r.toneMappingExposure = 0.82;
  scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0xc9dbe6, 90, 260);
  sun = new THREE.DirectionalLight(0xffe9cf, 2.6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.0008;
  sun.shadow.normalBias = 0.02;
  scene.add(sun, sun.target);
  const sky = new Sky();
  sky.scale.setScalar(800);
  const u = sky.material.uniforms;
  u.turbidity.value = 3.5; u.rayleigh.value = 1.2; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.72;
  sunDir.setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - 56), THREE.MathUtils.degToRad(215));
  u.sunPosition.value.copy(sunDir);
  const pm = new THREE.PMREMGenerator(r);
  const env = new THREE.Scene();
  env.add(sky.clone());
  scene.environment = pm.fromScene(env, 0.02).texture;
  scene.environmentIntensity = 0.6;
  scene.add(sky);
  // Boden mit dem Gras-Programm des Spiels
  const N = 64;
  const g = new THREE.PlaneGeometry(N, N, 32, 32).rotateX(-Math.PI / 2);
  const n = g.attributes.position.count;
  const sp = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) sp[i * 4] = 1;
  g.setAttribute('splat', new THREE.BufferAttribute(sp, 4));
  g.setAttribute('dim', new THREE.BufferAttribute(new Float32Array(n).fill(1), 1));
  const road = new THREE.DataTexture(new Uint8Array(4 * 4 * 4), 4, 4);
  road.needsUpdate = true;
  const m = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0 });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uRoad = { value: road }; sh.uniforms.uRN = { value: 4 };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 splat; attribute float dim; varying vec4 vSplat; varying float vDim; varying vec3 vTW;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvSplat = splat; vDim = dim; vTW = (modelMatrix * vec4(position, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\n${TERRAIN_GLSL}`)
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = terrainColor(vTW, vSplat) * vDim;')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = tBump(-vViewPosition, normal, vec2(dFdx(tH), dFdy(tH)));');
  };
  const boden = new THREE.Mesh(g, m);
  boden.position.y = LAND_Y;
  boden.receiveShadow = true;
  scene.add(boden);
  // Grasbüschel wie im Spiel, nur nicht direkt auf der Laufbahn
  const plaetze: [number, number][] = [];
  let s = 7;
  const zuf = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < 2600; i++) {
    const x = (zuf() - 0.5) * 34, z = (zuf() - 0.5) * 34;
    if (Math.abs(x) < 0.42) continue;
    plaetze.push([x, z]);
  }
  gras = new THREE.InstancedMesh(tuft(), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.88, side: THREE.DoubleSide }), plaetze.length);
  const q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), mm = new THREE.Matrix4();
  plaetze.forEach(([x, z], i) => {
    const k = 0.6 + zuf() * 0.5;
    gras.setMatrixAt(i, mm.compose(new THREE.Vector3(x, LAND_Y, z), q.setFromAxisAngle(up, zuf() * 6), new THREE.Vector3(k, k, k)));
    gras.setColorAt(i, new THREE.Color().setRGB(0.8 + zuf() * 0.4, 0.85 + zuf() * 0.3, 0.8 + zuf() * 0.2));
  });
  gras.receiveShadow = true;
  scene.add(gras);
}

/** Schattenausschnitt eng um die Bühne (nah) oder wie im Spiel (20 Felder) */
function sonne(x: number, z: number, spanne: number) {
  const c = sun.shadow.camera;
  c.left = -spanne; c.right = spanne; c.top = spanne; c.bottom = -spanne; c.near = 1; c.far = 140;
  c.updateProjectionMatrix();
  // Achtung: im Spiel liegt der Schatten durch bias −0,0008 rund 0,1 Felder neben den Füßen (Figuren wirken schwebend);
  // die Nahansichten nehmen einen kleineren Wert, die Spielansicht (spanne 20) zeigt es wie im Spiel
  sun.shadow.bias = spanne < 20 ? -0.0001 : -0.0008;
  sun.shadow.normalBias = 0.02 * Math.min(1, spanne / 20) + 0.001;
  sun.target.position.set(x, 0, z);
  sun.position.set(x + sunDir.x * 60, sunDir.y * 60, z + sunDir.z * 60);
}

async function lade(url: string) {
  const l = new GLTFLoader();
  l.setMeshoptDecoder(MeshoptDecoder);
  return l.loadAsync(url);
}

function vorbereiten(o: THREE.Object3D, farbe: THREE.Color) {
  o.traverse((k) => {
    const m = k as THREE.SkinnedMesh;
    if (!m.isMesh) return;
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
    const mat = m.material as THREE.MeshStandardMaterial;
    for (const t of [mat.map, mat.normalMap, mat.roughnessMap]) if (t) t.anisotropy = 4;
    if (meta.varianten) einfaerben(mat, meta.varianten[variante] ?? meta.varianten[0]);
    else if (m.geometry.getAttribute('color')) besitzerfarbe(mat, farbe);
  });
}

class Darsteller {
  g = new THREE.Group();
  mix: THREE.AnimationMixer;
  o: THREE.Object3D;
  constructor(v: THREE.Object3D, art?: number) {
    this.o = skelettKopie(v);
    const w = art === undefined ? undefined : gewichtet(art);
    if (w) this.o.traverse((k) => { const m = k as THREE.SkinnedMesh; if (m.isMesh) m.material = einfaerben((m.material as THREE.MeshStandardMaterial).clone(), w); });
    this.g.add(this.o);
    this.g.scale.setScalar(M);
    this.g.position.y = LAND_Y;
    this.mix = new THREE.AnimationMixer(this.o);
    scene.add(this.g);
  }
  /** Bewegung auf eine Phase (0..1) stellen */
  stelle(name: string | null, phase = 0) {
    this.mix.stopAllAction();
    // Zusatzteile (Axt, Last) nur in ihren Bewegungen zeigen
    for (const [t, wann] of Object.entries(meta.teile ?? {})) this.o.traverse((k) => { if (k.name === t) k.visible = wann.includes(name ?? 'stehen'); });
    const c = clips.find((k) => k.name === name);
    if (!c) return;
    const a = this.mix.clipAction(c);
    a.play();
    a.time = 0;
    this.mix.setTime(Math.min(phase, 0.99999) * c.duration);
  }
  weg() { scene.remove(this.g); this.mix.stopAllAction(); }
}

function blick(ziel: THREE.Vector3, gier: number, neig: number, abstand: number, fov: number, w: number, h: number) {
  cam.fov = fov; cam.aspect = w / h; cam.updateProjectionMatrix();
  cam.position.set(ziel.x + Math.sin(gier) * Math.cos(neig) * abstand, ziel.y + Math.sin(neig) * abstand, ziel.z + Math.cos(gier) * Math.cos(neig) * abstand);
  cam.lookAt(ziel);
}
/** Kamera wie im Spiel: Abstand 7 (ganz nah) bis 110, Neigung folgt dem Abstand */
function spielBlick(x: number, z: number, dist: number, w: number, h: number, gier = Math.PI * 0.25) {
  const pitch = Math.min(1.3, 0.62 + (dist - 7) / 63 * 0.5);
  blick(new THREE.Vector3(x, LAND_Y, z), gier, pitch, dist, 38, w, h);
}

function start(w: number, h: number) { blatt.width = w; blatt.height = h; blatt.getContext('2d')!.fillRect(0, 0, w, h); }
/** ein Teilbild rendern (doppelt so groß, dann verkleinert: saubere Kanten) und aufs Blatt kleben */
function kleben(x: number, y: number, w: number, h: number, text = '', fein = 2) {
  r.setSize(w * fein, h * fein, false);
  r.render(scene, cam);
  const c = blatt.getContext('2d')!;
  c.imageSmoothingQuality = 'high';
  c.drawImage(r.domElement, x, y, w, h);
  if (text) {
    c.font = '13px sans-serif'; c.fillStyle = 'rgba(0,0,0,.55)';
    c.fillRect(x + 4, y + h - 22, c.measureText(text).width + 10, 18);
    c.fillStyle = '#fff'; c.fillText(text, x + 9, y + h - 9);
  }
}
const bild = (art = 'image/png') => blatt.toDataURL(art, 0.93);

// Blickrichtung mit der Sonne schräg von links vorn (zum Beurteilen); im Spiel steht sie meist hinter der Figur
const LICHT = THREE.MathUtils.degToRad(215 - 48);
const mitte = () => new THREE.Vector3(0, LAND_Y + hoehe * M * 0.5, 0);
const vektor = (o: THREE.Object3D) => { const b = new THREE.Box3().setFromObject(o, true); return b; };

function kopfpunkt(d: Darsteller): THREE.Vector3 {
  let p: THREE.Vector3 | null = null;
  d.g.updateMatrixWorld(true);
  d.o.traverse((k) => { if (k.name === 'kopf') p = k.getWorldPosition(new THREE.Vector3()); });
  return p ?? new THREE.Vector3(0, LAND_Y + hoehe * M * 0.85, 0);
}

/** alte Figur aus dem Code zum Vergleich */
function alteFigur(art: string, farbe: THREE.Color): THREE.Group {
  const g = new THREE.Group();
  const mat = buildingMaterial(), met = buildingMaterial({ metalness: 0.55, roughness: 0.38 }), tint = buildingMaterial({ color: farbe });
  const teil = (geo: THREE.BufferGeometry, m: THREE.Material, x: number, y: number, z: number, rx = 0) => {
    const k = new THREE.Mesh(geo, m); k.position.set(x, y, z); k.rotation.x = rx; k.castShadow = true; g.add(k);
  };
  if (KINDS[art]) {
    for (const p of KINDS[art]().parts) teil(p.geo, p.tint ? tint : p.metal ? met : mat, ...(p.pivot as [number, number, number]), p.anim === 'legL' ? 0.4 : p.anim === 'legR' ? -0.4 : 0);
    g.scale.setScalar(0.5);
  } else if (art === 'arbeiter') {
    teil(workerGeo('nichts'), mat, 0, 0, 0);
    for (const s of [-1, 1]) teil(legGeo(0.035, WORKER_LEG, 0x4a3a2a, 0x2a2018), mat, s * 0.03, WORKER_LEG, 0, s * 0.4);
  } else {
    const d = ({ schaf: sheepDef, schwein: pigDef, hirsch: deerDef } as Record<string, () => { body: THREE.BufferGeometry; head: THREE.BufferGeometry; leg: THREE.BufferGeometry; neck: [number, number, number]; hips: [number, number, number][] }>)[art]?.();
    if (!d) return g;
    teil(d.body, mat, 0, 0, 0); teil(d.head, mat, ...d.neck);
    for (const h of d.hips) teil(d.leg, mat, ...h);
  }
  return g;
}

type Reittier = { url: string; fern?: string; meta: Meta; zeigen: string[]; ausblenden: string[]; variante?: string };
/** Reittier unter den Reiter stellen: beide stehen am selben Ort, gleichnamige Bewegungen laufen als eine. */
async function aufsitzen(reiter: THREE.Object3D, url: string, t: Reittier, farbe: THREE.Color, bewegungen?: THREE.AnimationClip[]) {
  const g = await lade(url), eigen = meta, alteVariante = variante;
  meta = t.meta; variante = Math.max(0, meta.varianten?.findIndex((v) => v.name === t.variante) ?? 0);
  vorbereiten(g.scene, farbe);
  meta = eigen; variante = alteVariante;
  const teile = new Set([...t.zeigen, ...t.ausblenden]);
  g.scene.traverse((k) => { if (teile.has(k.name)) k.visible = t.zeigen.includes(k.name); });
  // Namen des Tiers umtaufen, damit sich die Knochen beider Figuren nicht verwechseln
  g.scene.traverse((k) => { if (k.name) k.name = `tier_${k.name}`; });
  for (const c of g.animations) { const r_ = bewegungen?.find((k) => k.name === c.name); if (r_) for (const s of c.tracks) { s.name = `tier_${s.name}`; r_.tracks.push(s); } }
  const beide = new THREE.Group();
  beide.add(reiter, g.scene);
  return beide;
}

const api = {
  async lade(o: { url: string; fern?: string; meta: Meta; farbe: string; variante?: string; mit?: Reittier }) {
    szene();
    const farbe = besitzer = new THREE.Color(o.farbe);
    const g = await lade(o.url);
    vorlage = g.scene; clips = g.animations; meta = o.meta ?? {};
    variante = Math.max(0, meta.varianten?.findIndex((v) => v.name === o.variante) ?? 0);
    vorbereiten(vorlage, farbe);
    if (o.fern) { fernVorlage = (await lade(o.fern)).scene; vorbereiten(fernVorlage, farbe); }
    if (o.mit) {
      vorlage = await aufsitzen(vorlage, o.mit.url, o.mit, farbe, clips);
      if (fernVorlage && o.mit.fern) fernVorlage = await aufsitzen(fernVorlage, o.mit.fern, o.mit, farbe);
    }
    M = meta.massstab ?? 0.5;
    const b = vektor(vorlage);
    hoehe = Math.max(b.max.y, 0.05);
    mass = Math.max(hoehe, (b.max.z - b.min.z) * 1.35, (b.max.x - b.min.x) * 1.35);
    let tri = 0;
    vorlage.traverse((k) => { const m = k as THREE.Mesh; if (m.isMesh) tri += (m.geometry.index?.count ?? m.geometry.attributes.position.count) / 3; });
    return { clips: clips.map((c) => ({ name: c.name, dauer: c.duration })), tri, hoehe };
  },
  /** 8 Ansichten rundherum */
  rundum(fern = false, clip: string | null = null) {
    const w = 400, h = 560;
    start(w * 4, h * 2);
    const d = new Darsteller(fern && fernVorlage ? fernVorlage : vorlage);
    d.stelle(clip, 0);
    sonne(0, 0, 1.6 * Math.max(mass * M, 0.3));
    for (let i = 0; i < 8; i++) {
      d.g.rotation.y = LICHT - i * Math.PI / 4;
      blick(mitte(), LICHT, 0.2, mass * M * 3.15, 24, w, h);
      kleben((i % 4) * w, Math.floor(i / 4) * h, w, h, ['vorn', 'schräg vorn links', 'links', 'schräg hinten links', 'hinten', 'schräg hinten rechts', 'rechts', 'schräg vorn rechts'][i]);
    }
    d.weg();
    return bild();
  },
  /** Kopf und Oberkörper aus der Nähe */
  nah(clip: string | null = null) {
    const w = 560, h = 640;
    start(w * 3, h);
    const d = new Darsteller(vorlage);
    d.stelle(clip, 0);
    sonne(0, 0, 0.9 * Math.max(hoehe * M, 0.3));
    [0.25, 1.05, -0.75].forEach((g, i) => {
      d.g.rotation.y = LICHT - g;
      const p = kopfpunkt(d);
      const nah = i === 0 ? 0.62 : 0.95;
      p.y -= hoehe * M * (i === 0 ? -0.02 : 0.10);
      blick(p, LICHT, 0.12, hoehe * M * nah * 1.35, 26, w, h);
      kleben(i * w, 0, w, h, ['Kopf', 'Oberkörper links', 'Oberkörper rechts'][i]);
    });
    d.weg();
    return bild();
  },
  /** 8 Phasen einer Bewegung: von der Seite und von schräg vorn */
  bogen(clip: string) {
    const w = 300, h = 430;
    start(w * 8, h * 2);
    const d = new Darsteller(vorlage);
    const b = meta.bewegungen?.find((k) => k.name === clip);
    sonne(0, 0, 1.6 * Math.max(mass * M, 0.3));
    for (let z = 0; z < 2; z++) for (let i = 0; i < 8; i++) {
      d.stelle(clip, i / (b?.schleife === false ? 7 : 8));
      d.g.rotation.y = LICHT - (z ? 0.6 : Math.PI / 2);
      blick(mitte(), LICHT, z ? 0.2 : 0.06, mass * M * 3.5, 24, w, h);
      kleben(i * w, z * h, w, h, `${clip} ${Math.round((i / (b?.schleife === false ? 7 : 8)) * 100)} %`);
    }
    d.weg();
    return bild();
  },
  /** wie im Spiel: Haus, neue Figur, alte Code-Figur, kleine Gruppe; Abstände 7 (ganz nah), 13 und 24 */
  async spiel(o: { haus: string; groesse: number; alt: string; farbe: string }) {
    const auf: THREE.Object3D[] = [];
    const haus = (await lade(o.haus)).scene;
    const box = new THREE.Box3().setFromObject(haus), dim = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    const s = (o.groesse * 0.96) / Math.max(dim.x, dim.z);
    haus.scale.multiplyScalar(s);
    haus.position.set(-c.x * s - 1.7, LAND_Y - box.min.y * s, -c.z * s - 1.2);
    haus.traverse((k) => { if ((k as THREE.Mesh).isMesh) k.castShadow = k.receiveShadow = true; });
    scene.add(haus); auf.push(haus);
    const gehen = clips.find((k) => /geh|lauf/.test(k.name))?.name ?? clips[0]?.name ?? null;
    const ruhe = clips.find((k) => /steh|ruh/.test(k.name))?.name ?? gehen;
    const leute: Darsteller[] = [];
    const setze = (x: number, z: number, dreh: number, clip: string | null, ph: number, fern = false) => {
      const d = new Darsteller(fern && fernVorlage ? fernVorlage : vorlage, Math.abs(Math.round(x * 7)));
      d.g.position.x = x; d.g.position.z = z; d.g.rotation.y = dreh; d.stelle(clip, ph); leute.push(d);
    };
    setze(0.55, 0.6, 0.55, ruhe, 0.2); setze(0.0, 0.75, 2.4, gehen, 0.1); setze(-0.55, 0.9, -0.9, gehen, 0.45);
    setze(1.5, -0.6, 1.4, gehen, 0.7); setze(-2.4, 1.1, 0.3, gehen, 0.85);
    const alt = alteFigur(o.alt, new THREE.Color(o.farbe));
    alt.position.set(1.15, LAND_Y, 0.35); alt.rotation.y = 0.55;
    alt.scale.multiplyScalar(1);
    scene.add(alt); auf.push(alt);
    start(1704, 786 + 500);
    sonne(0, 0, 20);
    sun.shadow.normalBias = 0.02;
    spielBlick(0, 0, 7, 1704, 786); kleben(0, 0, 1704, 786, `Spielkamera ganz nah (Abstand 7) – rechts neben der vorderen Figur: alte Code-Figur „${o.alt}“`, 1);
    spielBlick(0, 0, 13, 852, 500); kleben(0, 786, 852, 500, 'Abstand 13', 2);
    if (fernVorlage) { for (const d of leute) d.weg(); const l = [...leute]; leute.length = 0; for (const d of l) { setze(d.g.position.x, d.g.position.z, d.g.rotation.y, gehen, 0.3, true); } }
    spielBlick(0, 0, 24, 852, 500); kleben(852, 786, 852, 500, `Abstand 24${fernVorlage ? ' (Fern-Fassung)' : ''}`, 2);
    // Ausschnitt groß: neue und alte Figur nebeneinander, Blick wie im Spiel
    const aus = bild();
    start(1100, 700);
    if (fernVorlage) { for (const d of leute) d.weg(); setze(0.55, 0.6, 0.55, ruhe, 0.2); setze(0.0, 0.75, 2.4, gehen, 0.1); }
    sonne(0.8, 0.5, 3);
    blick(new THREE.Vector3(0.75, LAND_Y + 0.24, 0.5), Math.PI * 0.25, 0.5, 2.3, 32, 1100, 700); kleben(0, 0, 1100, 700, 'links: neu, rechts: alte Code-Figur', 2);
    const nah = bild();
    for (const d of leute) d.weg();
    for (const a of auf) scene.remove(a);
    return [aus, nah];
  },
  /** Film: Figur läuft wirklich über die Wiese (Weg aus der Meta-Datei) – so sieht man jedes Rutschen */
  film: null as null | { d: Darsteller; w: number; h: number; clip: string; weg: number; dauer: number; ax: THREE.Mesh[] },
  filmStart(clip: string, w: number, h: number) {
    const d = new Darsteller(vorlage);
    const b = meta.bewegungen?.find((k) => k.name === clip);
    const dauer = clips.find((k) => k.name === clip)!.duration;
    start(w * 2, h);
    this.film = { d, w, h, clip, weg: b?.weg ?? 0, dauer, ax: [] };
    return dauer;
  },
  filmBild(t: number, gesamt: number) {
    const f = this.film!;
    const n = Math.floor(t / f.dauer + 1e-6), ph = t / f.dauer - n;
    f.d.stelle(f.clip, ph);
    const z = ((t - gesamt / 2) / f.dauer) * f.weg * M;
    f.d.g.position.z = z;
    f.d.g.rotation.y = 0;
    sonne(0, z, 1.8 * Math.max(mass * M, 0.3));
    // links: tief von der Seite, rechts: Blickwinkel des Spiels, aber näher
    blick(new THREE.Vector3(0, LAND_Y + hoehe * M * 0.48, z), -1.25, 0.1, mass * M * 3.3, 24, f.w, f.h);
    kleben(0, 0, f.w, f.h, '', 1);
    blick(new THREE.Vector3(0, LAND_Y + hoehe * M * 0.45, z), Math.PI * 0.25, 0.62, mass * M * 3.6, 24, f.w, f.h);
    kleben(f.w, 0, f.w, f.h, '', 1);
    return bild('image/jpeg');
  },
  filmEnde() { this.film?.d.weg(); this.film = null; },
};
(window as unknown as { schau: typeof api }).schau = api;
