// 3D-Darstellung mit three.js: Insel, Wasser, Bäume, Berge, Wege, Gebäude.
import * as THREE from 'three';
import { BUILDINGS, BuildingId, UNITS } from '../data';
import { Building, Game, HUMAN, Unit, bergSeite, turnOf, turnable } from '../game';
import { fireStrength, iconFor } from '../events';
import { sound } from '../audio';
import { T } from '../world';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
import { WALLS, WALL_LINKS, buildingModel } from './models';
import { UnitLayer } from './units';
import { Fx } from './fx';
import { createWater, tiefeAnpassen, wasserstand, wellenhoehe } from './water';
import { borderGeometry, borderMaterial } from './border';
import { Platz, LAND_Y, Terrain, TileRect } from './terrain';
import { Vegetation, windTime } from './vegetation';
import { calmClock, tickCalm } from './cloth';
import { ModelLibrary } from './glb';
import { ShipLayer } from './ships';
import { CartLayer } from './carts';
import { LifeLayer } from './life';
import { FigurenEbene, figurenZu, GLEICH } from './figuren';
import { buildingMaterial } from './materials';
import { Builder, ModelDef } from './kit';
import { Level, Quality, QualityMode } from './quality';
import { Cloth, MarkDef, OwnerMarks, Pole, POLE_H, POLE_H_SMALL } from './marks';
import { Smoke } from './smoke';
import { SignLayer, paintBerg, paintCluster, paintIsland, paintUnit, paintWarn } from './signs';
import { inselZeichen } from '../erkunden';
import { BuildAnims, planGeo, siteGeo, siteHeight } from './buildanim';
import { GroundRing, PlaceHelp } from './placehelp';
import { modellStufe } from './dorfplan';
import { fussHoehe, siedlungRichtung } from './nestplan';
import { nestBau } from '../piraten';
import type { CameraSpot, RenderLayer } from './layers';
import { FeldVorschau } from './feldvorschau';
import { SelectionMarks } from './selmark';
import { RoadHandles, Handle } from './roadhandles';
import {
  CLUSTER_DIST, ISLAND_DIST, IslandSymbol, Pin, SMOKE_DIST, SMOKE_STYLE, Sign, UNIT_MARK_DIST, UNIT_MARK_PX,
  buildingSign, clusterPins, effColor, islandSymbols, smokeStrength, tapRadius, working,
} from './citysigns';

/** Höhe der Symbolreihe über der Inselmitte und halbe Symbolgröße in Bildpunkten */
export const MITTE_Y = LAND_Y + 3, MITTE_PX = 19;

interface BView {
  mesh: THREE.Object3D; spin: { m: THREE.Mesh; axis: 'x' | 'z'; speed: number }[]; tier: number;
  /** Warnsymbol (null = keins) und sein Schlüssel (zum Erkennen von Änderungen) */
  sign: Sign | null; signKey: string;
  /** Kontorstufe (0 = Kontor I) */
  level: number;
  /** Schornstein-Öffnungen in Weltkoordinaten (x, y, z hintereinander) */
  smoke: number[];
  /** Drehtempo der Flügel 0..1 (Mühle dreht nur, wenn sie arbeitet; läuft sanft an und aus) */
  spinV: number;
  owner: number; mask: number; top: number;
  /** gezeigte Drehung (Vierteldrehungen, siehe game.turnOf) – ändert sie sich, wird neu aufgebaut */
  rot: number;
  /** gezeigtes Meshy-Modell („gebäude:stufe“) oder null, dann die Form des Code-Modells (geo) */
  glbKey: string | null; geo: THREE.BufferGeometry | null;
  /** Baustelle: das echte Modell lädt noch */
  site: boolean;
}

/** Größen des Schattenausschnitts (halbe Breite in Feldern); dazwischen wird nicht stufenlos gewechselt */
const SHADOW_SPANS = [20, 26, 32, 38, 45];

/** läuft die Grafik nur in Software (z. B. automatische Tests)? Dann passt sich die Qualität nicht an. */
function softwareRenderer(r: THREE.WebGLRenderer): boolean {
  try {
    const gl = r.getContext();
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const name = String(gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? '');
    return /swiftshader|llvmpipe|software/i.test(name);
  } catch {
    return false;
  }
}

/**
 * Mühlenflügel für das Meshy-Modell (dessen feste Flügel wurden aus der Datei entfernt):
 * vier Ruten mit Gitterrahmen und Segeltuch, Länge 1 (wird auf die Flügellänge skaliert).
 * Dreht sich um die z-Achse; Vorderseite = +z.
 */
const MILL_BLADES = (() => {
  const b = new Builder();
  const wood = { c: 0x5a4332, p: 0 }, cloth = { c: 0xd8ccb0, p: 0 };
  for (let i = 0; i < 4; i++) {
    const a = (i * Math.PI) / 2 + Math.PI / 4; // als X stehend, wie das Original-Modell
    const dx = Math.sin(a), dy = Math.cos(a), px = Math.cos(a), py = -Math.sin(a);
    const at = (r: number, off: number): [number, number] => [dx * r + px * off, dy * r + py * off];
    // Rute (Hauptbalken) von der Nabe bis zur Spitze
    b.add(new THREE.BoxGeometry(0.045, 1.0, 0.035), wood, ...at(0.5, 0), 0.03, 0, 0, -a);
    // Gitterrahmen: zwei Längsleisten und Querstreben
    for (const off of [0.04, 0.25]) b.add(new THREE.BoxGeometry(0.016, 0.8, 0.018), wood, ...at(0.6, off), 0.035, 0, 0, -a);
    for (let k = 0; k <= 10; k++) b.add(new THREE.BoxGeometry(0.24, 0.012, 0.014), wood, ...at(0.2 + k * 0.08, 0.145), 0.04, 0, 0, -a);
    // Segeltuch hinter dem Gitter
    b.add(new THREE.BoxGeometry(0.2, 0.76, 0.004), cloth, ...at(0.6, 0.145), 0.02, 0, 0, -a);
  }
  b.add(new THREE.CylinderGeometry(0.05, 0.065, 0.12, 8), wood, 0, 0, 0.0, 0, Math.PI / 2);
  return b.geometry();
})();
/** Gebäude, die zum Wasser schauen und vor denen Schiffe liegen: Fahne auf der Landseite (siehe landSideMark) */
const LAND_SIDE_FLAG = new Set<BuildingId>(['kontor', 'werft', 'grosswerft']);
/** Meshy-Gebäude, die eine große Fahne in Besitzerfarbe tragen (wie die Code-Modelle) */
const BIG_FLAG = new Set<BuildingId>(['kontor', 'markt', 'werft', 'grosswerft', 'burg', 'grosseburg', 'festung', 'holzturm', 'wachturm', 'triumphbogen']);

/** (U4) höchstens so viele Vorschau-Felder (Wege, Häuserfeld, Abrissbereich bis 26 × 26) */
const PREVIEW_MAX = 1200;
/** (M2) Gebiet der Piraten: dunkles Rot – ihr Schwarz lief mit dem dunklen Rand der Striche zu dicken Balken zusammen */
const PIRATEN_GRENZE = 0xa8342a;

export class View {
  renderer: THREE.WebGLRenderer;
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(38, 1, 0.5, 900);
  rig = { tx: 32, tz: 32, dist: 30, yaw: Math.PI * 0.25, pitch: 0.95 };

  private g: Game;
  private terrain!: Terrain;
  ships!: ShipLayer;
  /** Soldaten */
  units!: UnitLayer;
  /** alle Menschen und Tiere mit Skelett (Holzfäller, Soldaten, Schafe …) */
  readonly figuren = new FigurenEbene();
  /** Kampf-Effekte und Lebensbalken */
  fx!: Fx;
  /** alle Fahnen, Wimpel und Fahnenmasten in Besitzerfarbe (wenige Zeichenaufrufe für alle Gebäude) */
  private marks!: OwnerMarks;
  /** Rauch aus allen Schornsteinen (ein Zeichenaufruf) */
  readonly smoke = new Smoke();
  /** Warnsymbole, Sammelmarken, Insel-Symbole, Soldaten-Marken (ein Zeichenaufruf) */
  readonly signs = new SignLayer();
  /** goldener Pfeil über Angewähltem (Gebäude, Schiff, Soldaten) */
  readonly selMarks = new SelectionMarks();
  /** Ziehpunkte auf dem geplanten Weg (zum Biegen) */
  readonly roadHandles = new RoadHandles();
  private selB: Building | null = null;
  /** Bau-Animationen: Wachsen, Gerüst, Einsinken */
  private anims!: BuildAnims;
  /** weitere Bild-Ebenen (Andockstelle, z. B. Bewohner und Felder aus G3b) */
  private layers: RenderLayer[] = [];
  /** entdeckte Inseln (für die Insel-Symbole) und deren Symbole */
  private seenIslands = new Set<number>();
  /** Inseln mit gezeichneten Symbolen in der Mitte (Höhe MITTE_Y): linke und rechte Kante der Reihe in Bildpunkten */
  readonly mitteSyms = new Map<number, { l: number; r: number }>();
  /** gezeigte Stelle der Zeichen für Erz und Gold je Insel: sie gleiten zur neuen Stelle */
  private bergPos = new Map<number, { x: number; y: number }>();
  private islandSyms = new Map<number, IslandSymbol[]>();
  /** Gebäude, deren Meshy-Modell mitten im Wachsen fertig geladen wurde: Zeit, ab der das neue Modell weiterwächst */
  private resumeRise = new Map<number, number>();
  /** true, solange buildWorld die Gebäude aufstellt (dann keine Bau-Animation) */
  private settingUp = false;
  private carts!: CartLayer;
  private life!: LifeLayer;
  private seenTex!: THREE.DataTexture;
  /** true, bis das Nebel-Datenbild einmal ganz hochgeladen ist (vorher keine Teil-Uploads) */
  private seenTexFresh = true;
  private border: THREE.Mesh | null = null;
  private roadCol = new THREE.Color();
  private veg!: Vegetation;
  private water!: THREE.Mesh;
  private waterUniforms: Record<string, THREE.IUniform> = { uTime: { value: 0 } };
  private previewRoads!: THREE.InstancedMesh;
  private previewXray!: THREE.InstancedMesh;
  private views = new Map<number, BView>();
  private mat = buildingMaterial();
  /** Vorschau beim Platzieren: dasselbe Modell wie das fertige Gebäude (Meshy-Modell, sonst Code-Modell), getönt */
  private ghost: THREE.Object3D | null = null;
  /** welches Modell die Vorschau zeigt („gebäude:stufe“ oder „code“) – lädt das Meshy-Modell nach, wird getauscht */
  private ghostKey = '';
  /** zuletzt gezeigt (für den Tausch, wenn das Modell während des Platzierens fertig lädt) */
  private ghostArgs: [BuildingId, number, number, boolean, number] | null = null;
  /** getönte Kopien der Modell-Oberflächen: [grün = geht, rot = geht nicht] je Original */
  private ghostTint = new Map<THREE.Material, [THREE.Material, THREE.Material]>();
  private ghostMatOk = buildingMaterial({ transparent: true, opacity: 0.8, color: 0xc8ffc0, emissive: 0x1e3c1a });
  private ghostMatBad = buildingMaterial({ transparent: true, opacity: 0.7, color: 0xff8a7a, emissive: 0x3c1410 });
  /** Rahmen der Grundfläche, Bäume dort ausblenden (Bau-Vorschau) */
  private place = new PlaceHelp();
  /** Ring des Arbeitsbereichs und Fläche im Arbeitsradius, gefärbt nach Ergiebigkeit (beim Antippen eines Betriebs) */
  private workRing = new GroundRing();
  /** Geländehöhe (für Dinge, die dem Boden folgen) */
  private hAt = (x: number, z: number) => (this.terrain ? this.terrain.heightAt(x, z) : LAND_Y);
  private selectRing: THREE.Mesh;
  private raycaster = new THREE.Raycaster();
  private groundPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -LAND_Y);
  /** Ebene für Wischen und Zoomen: liegt auf der Höhe des Blickziels (updateCamera) */
  private panPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -LAND_Y);
  private sun: THREE.DirectionalLight;
  areaShown = false;
  /** Bildqualität (automatisch, hoch, sparsam) */
  quality: Quality;
  /** true, solange die Grafik-Programme vorbereitet werden (dann wird nicht gezeichnet) */
  preparing = false;
  private prepToken = 0;
  private prepHint: HTMLDivElement | null = null;
  /** etwas hat sich geändert, das im Bild sichtbar ist (für das gedrosselte Zeichnen in der Pause) */
  private dirty = true;
  private drawn = { tx: NaN, tz: NaN, dist: NaN, yaw: NaN, w: 0, h: 0, ship: null as number | null, units: -1 };
  private borderMat = borderMaterial();
  private cam: CameraSpot = { x: 0, z: 0, dist: 0 };
  /** (L4) Vorschau künftiger Felder beim Bauen */
  private feldVorschau = new FeldVorschau();

  constructor(canvas: HTMLCanvasElement, g: Game) {
    this.g = g;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.quality = new Quality((l) => this.applyLevel(l));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 0.82;
    this.scene.fog = new THREE.Fog(0xc9dbe6, 90, 260);
    const sun = new THREE.DirectionalLight(0xffe9cf, 2.6);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    const sc = sun.shadow.camera;
    sc.left = -40; sc.right = 40; sc.top = 40; sc.bottom = -40; sc.near = 1; sc.far = 140;
    sun.shadow.bias = -0.0001; // normalBias: passend zur Schärfe in updateCamera
    this.scene.add(sun, sun.target);
    this.sun = sun;
    // reine Software-Grafik (Testumgebung ohne Grafikchip): Messen sinnlos, immer die schöne Stufe zeigen
    if (softwareRenderer(this.renderer)) this.quality.setMode('hoch');
    this.setupSky();
    // Meshy-Modelle: beim Start nur die Liste lesen
    // (jedes Modell kommt erst, wenn ein Gebäude/Schiff es braucht; dann nur die Betroffenen neu darstellen)
    this.lib.onLoaded = (what) => {
      if (!this.terrain) return;
      // nur Gebäude neu aufbauen, deren gezeigtes Modell sich wirklich ändert
      // (shownKey stößt beim ersten Mal auch das Laden an: Liste da → gebrauchte Modelle holen)
      let gezeigt = 0;
      for (const b of this.g.buildings) {
        if (!what.buildings.has(b.type)) continue;
        const v = this.views.get(b.id);
        if (v && !this.sameModel(b, v)) {
          // wächst das Gebäude gerade noch aus dem Boden, wächst das neue Modell an derselben Stelle weiter
          const t = this.anims.riseTime(b.id);
          if (t >= 0) this.resumeRise.set(b.id, t);
          this.removeBuilding(b, false); this.addBuilding(b, false);
          // aus der Baustelle wird das fertige Gebäude: im Bild wird dabei kurz das Gerüst abgebaut (höchstens bei
          // einigen Gebäuden zugleich – nach dem Laden eines großen Spielstands wechseln die anderen einfach so)
          const nv = this.views.get(b.id);
          if (v.site && t < 0 && nv?.mesh.visible && this.inView(nv.mesh.position) && gezeigt < 8) {
            gezeigt++;
            this.anims.scaffold(nv.mesh, BUILDINGS[b.type].size, siteHeight(BUILDINGS[b.type].size), true);
          }
        }
      }
      if ([...what.others].some((id) => id !== 'dorf' && id !== 'nest')) this.ships?.resetViews();
      // Vorschau beim Platzieren: Meshy-Modell ist jetzt da → austauschen
      if (this.ghostArgs && what.buildings.has(this.ghostArgs[0])) this.setGhost(...this.ghostArgs);
    };
    // Figuren mit Skelett: Liste merken; ein Modell kommt erst, wenn eine solche Figur zu sehen ist (bis dahin ist sie unsichtbar, nie die alte)
    // Leute und Tiere, die gleich zu Beginn gebraucht werden, sofort laden; Soldaten und Vieh erst, wenn es sie gibt
    this.lib.onFiguren = (l) => { this.figuren.setze(l); this.figuren.vorladen(GLEICH); this.figurenVorrat(); };
    this.figuren.lade = (datei) => this.lib.figur(datei);
    this.figuren.vorbereiten = (o) => this.figurVorbereiten(o);
    this.figuren.fertig = () => { this.dirty = true; };
    this.scene.add(this.figuren.group);
    this.lib.ohneFiguren = () => { this.figuren.offen = false; }; // keine Liste da (Vorschau ohne Dateien): dann die einfachen Figuren
    void this.lib.load();

    this.scene.add(this.place.group, this.feldVorschau.group);

    // Ring des Arbeitsbereichs und Scheibe der Ergiebigkeit: folgen dem Gelände (placehelp.ts)
    this.scene.add(this.workRing.group);

    this.selectRing = new THREE.Mesh(
      new THREE.RingGeometry(0.8, 1, 4, 1, Math.PI / 4).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: 0xffe066, transparent: true, opacity: 0.9, depthWrite: false }),
    );
    this.selectRing.visible = false;
    this.selectRing.renderOrder = 3;
    this.scene.add(this.selectRing);

    this.marks = new OwnerMarks(this.mat);
    this.scene.add(this.marks.group);
    this.anims = new BuildAnims(this.scene, this.mat);
    this.scene.add(this.smoke.points, this.signs.mesh, this.selMarks.group, this.roadHandles.group);

    this.buildWorld();
  }

  /** Physikalischer Himmel: färbt Hintergrund und beleuchtet die Szene (Spiegelungen, Umgebungslicht) */
  private sunDir = new THREE.Vector3();
  /** Achsen der Schattenkarte (quer und hoch zur Lichtrichtung) */
  private sunRight = new THREE.Vector3();
  private sunUp = new THREE.Vector3();
  private setupSky() {
    const sky = new Sky();
    sky.scale.setScalar(800);
    const u = sky.material.uniforms;
    u.turbidity.value = 3.5;
    u.rayleigh.value = 1.2;
    u.mieCoefficient.value = 0.004;
    u.mieDirectionalG.value = 0.72;
    const elevation = 56, azimuth = 215;
    this.sunDir.setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - elevation), THREE.MathUtils.degToRad(azimuth));
    // so richtet three.js die Schattenkamera aus (lookAt mit "oben" = y)
    this.sunRight.crossVectors(new THREE.Vector3(0, 1, 0), this.sunDir).normalize();
    this.sunUp.crossVectors(this.sunDir, this.sunRight).normalize();
    u.sunPosition.value.copy(this.sunDir);
    const pm = new THREE.PMREMGenerator(this.renderer);
    const envScene = new THREE.Scene();
    envScene.add(sky.clone());
    this.scene.environment = pm.fromScene(envScene, 0.02).texture;
    this.scene.environmentIntensity = 0.6;
    pm.dispose();
    // Himmel erst nach dem Wasser zeichnen: dann rechnet er nur dort, wo kein Wasser ist
    // (er liegt ganz hinten; die Tiefenprüfung verwirft verdeckte Punkte)
    sky.material.transparent = true;
    sky.renderOrder = 1.5;
    this.sky = sky;
    this.scene.add(sky);
  }
  private sky!: Sky;
  lib = new ModelLibrary();

  /** Alles (neu) aufbauen – z. B. nach "Neues Spiel" */
  /** Vieh und Soldaten zu den Gebäuden laden, die schon stehen (gespeichertes Spiel) */
  private figurenVorrat() { if (this.g) for (const t of new Set(this.g.buildings.map((b) => b.type))) this.figuren.vorladen(figurenZu(t)); }

  setGame(g: Game) {
    this.g = g;
    this.figurenVorrat();
    for (const v of this.views.values()) this.scene.remove(v.mesh);
    this.views.clear();
    this.marks.clear();
    this.workRing.reset();
    this.anims.clear();
    this.smoke.clear();
    this.resumeRise.clear();
    // Meshy-Modelle, die das neue Spiel (noch) nicht braucht, aus dem Grafikspeicher nehmen;
    // sie werden bei Bedarf neu geladen. Gebraucht = Gebäudearten im neuen Spiel (geladener Spielstand).
    this.lib.release(new Set(g.buildings.map((b) => b.type)));
    this.ghostKerbe = null; // der alte Boden wird gleich ganz weggeräumt
    // getönte Vorschau-Oberflächen gehören zu den alten Modellkopien
    this.setGhost(null);
    for (const [a, b] of this.ghostTint.values()) { a.dispose(); b.dispose(); }
    this.ghostTint.clear();
    if (this.terrain) { this.scene.remove(this.terrain.group); this.terrain.dispose(); }
    if (this.water) this.disposeWater();
    if (this.border) { this.scene.remove(this.border); this.border.geometry.dispose(); this.border = null; }
    for (const f of this.falling) this.scene.remove(f.mesh);
    this.falling = [];
    this.setGhost(null);
    this.setSelected(null);
    this.ships?.setGame(g);
    if (this.veg) { this.scene.remove(this.veg.group); this.veg.dispose(); }
    // Zeichenlisten des alten Spiels loslassen (sonst bleiben alte Objekte im Speicher)
    this.renderer.renderLists.dispose();
    this.buildWorld();
  }

  /** Wasser samt Boden, Material und beiden Datenbildern freigeben */
  private disposeWater() {
    const w = this.water;
    this.scene.remove(w);
    w.geometry.dispose();
    (w.material as THREE.Material).dispose();
    for (const c of w.children) { const m = c as THREE.Mesh; m.geometry?.dispose(); (m.material as THREE.Material | undefined)?.dispose(); }
    (this.waterUniforms.uDepth?.value as THREE.Texture | undefined)?.dispose();
    this.seenTex?.dispose();
  }

  private buildWorld() {
    const g = this.g;
    const k = g.kontor();
    const ship = g.myShips()[0];
    if (k) { const [cx, cy] = g.center(k); this.rig.tx = cx; this.rig.tz = cy + 3; }
    else if (ship) {
      // Schiff und die nächste Küste der Heimatinsel zugleich ins Bild (liegt sie nah genug)
      const c = g.homeCoast();
      const sep = c ? Math.hypot(c[0] + 0.5 - ship.x, c[1] + 0.5 - ship.y) : 99;
      if (c && sep < 30) {
        this.rig.tx = (ship.x + c[0] + 0.5) / 2; this.rig.tz = (ship.y + c[1] + 0.5) / 2;
        this.rig.dist = Math.max(28, Math.min(46, 16 + sep * 1.4));
      } else { this.rig.tx = ship.x + 4; this.rig.tz = ship.y - 4; this.rig.dist = 34; }
    }
    this.terrain = new Terrain(g);
    this.scene.add(this.terrain.group);
    this.terrain.setKerben(this.bauplaetze()); // vor Bäumen und Gras, damit sie auf dem richtigen Boden stehen
    if (!this.ships) { this.ships = new ShipLayer(g); this.scene.add(this.ships.group); this.ships.models = (id) => this.lib.other(id); this.ships.waiting = (id) => this.lib.waitingOther(id); }
    const h = (x: number, z: number) => this.terrain.heightAt(x, z);
    this.figuren.boden = (x, z) => Math.max(0.03, this.terrain.heightAt(x, z));
    this.figuren.leeren();
    this.figuren.schattenRichtung = Math.atan2(-this.sunDir.x, -this.sunDir.z);
    if (!this.carts) { this.carts = new CartLayer(g, h, this.figuren); this.scene.add(this.carts.group); } else this.carts.setGame(g, h);
    if (!this.life) { this.life = new LifeLayer(g, h, this.figuren); this.scene.add(this.life.group); } else this.life.setGame(g, h);
    if (this.life.fischer) {
      this.life.fischer.wellen = (x, z) => wellenhoehe(x, z, calmClock.value);
      this.life.fischer.wasserstand = (x, z) => wasserstand(this.g.size, x, z, calmClock.value);
    }
    this.life.setUmgebung({ staemme: (k) => this.veg.slots.get(k) ?? this.veg.einzeln.get(k) ?? [], front: (b) => this.facing(b), kamera: () => this.rig.yaw });
    if (!this.units) { this.units = new UnitLayer(g, h, this.figuren); this.scene.add(this.units.group); } else this.units.setGame(g, h);
    if (!this.fx) { this.fx = new Fx(g, h); this.scene.add(this.fx.group); } else this.fx.setGame(g, h);
    this.ships.fx = this.fx;
    this.areaShown = false;
    this.buildWater();
    this.veg = new Vegetation(g, this.terrain);
    this.veg.setDetail(this.quality.mode === 'sparsam');
    this.scene.add(this.veg.group);
    // Ausgangsstand merken: spätere Änderungen werden damit verglichen (nur Geändertes wird neu gebaut)
    this.takeSnapshot();
    this.pend = 0;
    this.writeSeen(null);
    this.onTerritory();
    this.buildRoads();
    this.settingUp = true;
    try { for (const b of g.buildings) this.addBuilding(b); } finally { this.settingUp = false; }
    // entdeckte Inseln (für ihre Symbole)
    this.seenIslands.clear(); this.islandSyms.clear(); this.bergPos.clear();
    for (const il of g.islands) if (g.islandSeen(il.id)) this.seenIslands.add(il.id);
    for (const l of this.layers) l.setGame(g, h);
    this.dirty = true;
    void this.prewarm();
  }

  // ---------- Leistung: Vorwärmen, Qualität, gedrosseltes Zeichnen ----------

  /**
   * Alle Grafik-Programme (Rechenvorschriften der Grafikkarte) vorab übersetzen, auch die erst später
   * gebrauchten (Bau-Vorschau, Ringe, Wegvorschau, Warnsymbol, fallende Bäume, Untergang, Teilchen).
   * Sonst ruckelt es beim ersten Gebrauch. Solange wird nicht gezeichnet und ein Hinweis gezeigt.
   */
  private async prewarm() {
    const token = ++this.prepToken;
    this.preparing = true;
    this.showPrepHint(true);
    const grp = new THREE.Group();
    const geo = new THREE.BoxGeometry(0.1, 0.1, 0.1);
    const mats: THREE.Material[] = [this.ghostMatOk, this.ghostMatBad, this.mat, this.veg.material, ...this.ships.warmMaterials()];
    for (const m of mats) {
      const mesh = new THREE.Mesh(geo, m); mesh.castShadow = true; mesh.receiveShadow = true; mesh.frustumCulled = false;
      // fallende Bäume werfen Schatten mit dem Baum-Schattenmaterial
      if (m === this.veg.material) mesh.customDepthMaterial = this.veg.depthMaterial;
      grp.add(mesh);
    }
    // Schatten von Instanz-Gruppen mit dem gewöhnlichen Schattenmaterial (Soldaten, Tiere …): Bäume haben ein eigenes
    for (const colored of [false, true]) {
      const inst = new THREE.InstancedMesh(geo, this.mat, 1);
      if (colored) inst.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array([1, 1, 1]), 3);
      inst.castShadow = true; inst.frustumCulled = false;
      grp.add(inst);
    }
    grp.add(...this.marks.warm(), ...this.selMarks.warm());
    const figWarm = this.figuren.warm();
    if (figWarm.length) grp.add(...figWarm);
    // (Rauch und Symbole hängen immer in der Szene – auch leer –, ihre Programme werden also mit vorbereitet)
    // unter dem Meeresboden: wird gezeichnet (und damit vorbereitet), ist aber nie zu sehen
    grp.position.set(this.rig.tx, -6, this.rig.tz);
    this.scene.add(grp);
    // (unsichtbare Dinge wie Bau-Vorschau, Ringe und Wegvorschau nimmt compileAsync von selbst mit)
    // Pflanzen: je nach Entfernung ausgeblendet – je eine Baum- und Grasgruppe vorübergehend zeigen
    this.veg.warm();
    try {
      this.updateCamera();
      await this.compileAll(token);
      for (const t of this.roadHandles.textures()) this.renderer.initTexture(t);
      // einmal wirklich zeichnen: bereitet auch die Schatten-Programme vor
      if (token === this.prepToken) { for (const l of this.layers) l.warm?.(); this.renderer.render(this.scene, this.camera); }
    } catch (e) {
      console.warn('Vorbereiten der Grafik', e);
    } finally {
      this.scene.remove(grp);
      geo.dispose();
      for (const c of grp.children) if (c instanceof THREE.InstancedMesh) c.dispose();
      for (const c of figWarm) (c.userData.weg as () => void)();
      if (token === this.prepToken) { this.preparing = false; this.showPrepHint(false); this.dirty = true; }
    }
  }

  /**
   * Wie renderer.compileAsync, aber robust: Materialien, die währenddessen freigegeben werden
   * (z. B. schnell hintereinander „Neues Spiel“), werden übersprungen; spätestens nach 12 s geht es weiter.
   */
  private compileAll(token: number): Promise<void> {
    const r = this.renderer;
    const mats = [...r.compile(this.scene, this.camera)];
    const t0 = performance.now();
    return new Promise((resolve) => {
      const check = () => {
        if (token !== this.prepToken || performance.now() - t0 > 12000) { resolve(); return; }
        let waiting = false;
        for (const m of mats) {
          const prog = (r.properties.get(m) as { currentProgram?: { isReady?: () => boolean } }).currentProgram;
          if (prog?.isReady && !prog.isReady()) { waiting = true; break; }
        }
        if (waiting) setTimeout(check, 16); else resolve();
      };
      setTimeout(check, 0);
    });
  }

  /** neues Figuren-Modell: Bilder hochladen und Grafik-Programm übersetzen, bevor es zum ersten Mal gezeigt wird */
  private async figurVorbereiten(o: THREE.Object3D) {
    const T = new Set<THREE.Texture>();
    o.traverse((m) => { const s = (m as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (s) for (const t of [s.map, s.normalMap, s.roughnessMap]) if (t) T.add(t); });
    for (const t of T) {
      this.renderer.initTexture(t);
      await new Promise((r) => setTimeout(r, 0)); // je Bild eine kleine Pause, damit das Spiel nicht hakt
    }
    await this.renderer.compileAsync(o, this.camera, this.scene);
  }

  private showPrepHint(on: boolean) {
    if (typeof document === 'undefined') return;
    if (on && !this.prepHint) {
      const el = document.createElement('div');
      el.textContent = 'Insel wird vorbereitet …';
      Object.assign(el.style, {
        position: 'fixed', left: '50%', bottom: 'max(18px, env(safe-area-inset-bottom))', transform: 'translateX(-50%)',
        zIndex: '60', pointerEvents: 'none', padding: '7px 14px', borderRadius: '16px', color: '#f6ecd6',
        background: 'rgba(30,24,16,0.78)', font: '15px/1.2 "Alegreya Sans", system-ui, sans-serif', letterSpacing: '0.02em',
      } as Partial<CSSStyleDeclaration>);
      document.body.appendChild(el);
      this.prepHint = el;
    } else if (!on && this.prepHint) { this.prepHint.remove(); this.prepHint = null; }
  }

  /** Qualität wählen: 'auto' (passt sich an), 'hoch' (immer schönste Stufe) oder 'sparsam' (30 Bilder/s, schont den Akku) */
  setQuality(mode: QualityMode) { this.quality.setMode(mode); this.veg?.setDetail(mode === 'sparsam'); this.dirty = true; }

  /** Stufe anwenden: Pixelverhältnis und Schattenkarte */
  private applyLevel(l: Level) {
    if (Math.abs(this.renderer.getPixelRatio() - l.pr) > 0.001) this.renderer.setPixelRatio(l.pr);
    const sun = this.sun;
    const shadowOn = l.shadow > 0;
    if (shadowOn && sun.shadow.mapSize.x !== l.shadow) {
      sun.shadow.mapSize.set(l.shadow, l.shadow);
      if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; }
    }
    if (shadowOn !== this.renderer.shadowMap.enabled) {
      // Schatten an/aus ändert alle Grafik-Programme: kurz neu vorbereiten statt zu ruckeln
      this.renderer.shadowMap.enabled = shadowOn;
      sun.castShadow = shadowOn;
      if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; }
      if (this.terrain) void this.prewarm();
    }
    this.dirty = true;
  }

  /** Bild zeichnen nötig? (Kamera bewegt, Fenstergröße, Auswahl oder sonst etwas Sichtbares geändert) */
  needsRedraw(): boolean {
    if (this.dirty || this.anims.busy) return true;
    const r = this.rig, d = this.drawn, el = this.renderer.domElement;
    return r.tx !== d.tx || r.tz !== d.tz || r.dist !== d.dist || r.yaw !== d.yaw || el.width !== d.w || el.height !== d.h
      || this.ships.selected !== d.ship || this.units.selected.size !== d.units;
  }

  /** im Bild sichtbare Änderung melden (z. B. nach Bauen in der Pause) */
  invalidate() { this.dirty = true; }

  // ---------- Gelände ----------

  /** Bereiche außerhalb des Baugebiets abdunkeln (beim Bauen) */
  showArea(on: boolean) {
    this.dirty = true;
    this.terrain.showArea(on);
    this.areaShown = on;
  }

  /** Meer (src/render/water.ts): Tiefenfarbe, feine Wellen, Glitzern, weicher Küstenschaum */
  private buildWater() {
    const w = createWater(this.g, this.terrain, this.waterUniforms);
    this.water = w.mesh;
    this.seenTex = w.seenTex;
    this.seenTexFresh = true;
    this.scene.add(this.water);
  }

  /** Grenze der Gebiete als weiche, runde Linie in Besitzerfarbe (src/render/border.ts) */
  onTerritory() {
    const g = this.g;
    if (this.border) { this.scene.remove(this.border); this.border.geometry.dispose(); }
    this.dirty = true;
    const geo = borderGeometry(g, (x, z) => this.terrain.heightAt(x, z), (o) => (this.g.players[o]?.pirate ? PIRATEN_GRENZE : this.ownerColor(o)));
    // ein Material für alle Neuberechnungen (vorher bei jedem Aufruf ein neues, nie freigegeben)
    this.border = new THREE.Mesh(geo, this.borderMat);
    this.border.renderOrder = 3;
    this.scene.add(this.border);
  }

  /** Neu entdeckte Gebiete: Nebel lichten, Pflanzen zeigen (wird beim nächsten Bild gebündelt erledigt) */
  onSeen() {
    this.pend |= 2;
    this.dirty = true;
  }

  // ---------- Änderungen bündeln: nur Geändertes neu bauen ----------

  /** gemerkte Kopien (Geländeart, Wege, entdeckt, belegt) – zum Erkennen geänderter Felder */
  private snapT = new Uint8Array(0);
  private snapR = new Uint8Array(0);
  private snapS = new Uint8Array(0);
  private snapO = new Int32Array(0);
  /** (L4) Felder der Farmen */
  private snapF = new Int32Array(0);
  /** Feld steht schon in der Änderungsliste */
  private marked = new Uint8Array(0);
  private changed: number[] = [];
  /** ausstehende Änderungen: 1 = auf dem Land (Bäume, Wege, Gebäude), 2 = Entdecken */
  private pend = 0;
  /** Messhilfe: Dauer des letzten Abgleichs in ms */
  lastFlushMs = 0;

  private takeSnapshot() {
    const g = this.g;
    this.snapT = g.tiles.slice(); this.snapR = g.roads.slice(); this.snapS = g.seen.slice(); this.snapO = g.occ.slice(); this.snapF = g.feldVon.slice();
    this.marked = new Uint8Array(g.tiles.length);
  }

  /**
   * Alle Änderungen seit dem letzten Bild auf einmal übernehmen: geänderte Felder selbst erkennen
   * (Vergleich mit den gemerkten Kopien, je vier Felder auf einmal) und nur betroffene Pflanzen-Blöcke,
   * Bodenfarben, Nebel, Wege und Tiere neu aufbauen. Läuft am Anfang jedes Bildes – auch für Bauten der Gegner.
   */
  flushChanges() {
    if (!this.pend) return;
    const t0 = performance.now();
    this.pend = 0;
    const g = this.g, N = g.size;
    if (this.snapT.length !== g.tiles.length) { this.setGame(g); return; } // andere Kartengröße: alles neu
    const list = this.changed, mark = this.marked;
    list.length = 0;
    diffTiles(g.tiles, this.snapT, list, mark);
    diffTiles(g.roads, this.snapR, list, mark);
    diffTiles(g.seen, this.snapS, list, mark);
    diffTiles(g.occ, this.snapO, list, mark);
    diffTiles(g.feldVon, this.snapF, list, mark);
    const splat: number[] = [];
    const roads: number[] = [];
    const seen: TileRect = { x0: N, y0: N, x1: -1, y1: -1 };
    const land: TileRect = { x0: N, y0: N, x1: -1, y1: -1 };
    let nSeen = 0, islandSeen = false, ownedSeen = false;
    const grow = (r: TileRect, x: number, y: number) => { if (x < r.x0) r.x0 = x; if (x > r.x1) r.x1 = x; if (y < r.y0) r.y0 = y; if (y > r.y1) r.y1 = y; };
    for (const i of list) {
      mark[i] = 0;
      const t = g.tiles[i], r = g.roads[i], sn = g.seen[i], o = g.occ[i];
      const tOld = this.snapT[i], rOld = this.snapR[i], sOld = this.snapS[i], oOld = this.snapO[i];
      this.snapT[i] = t; this.snapR[i] = r; this.snapS[i] = sn; this.snapO[i] = o;
      const feld = g.feldVon[i] !== this.snapF[i];
      this.snapF[i] = g.feldVon[i];
      const x = i % N, y = (i / N) | 0;
      this.veg.markTile(i);
      if (t !== tOld) splat.push(i);
      if (feld || t !== tOld || r !== rOld || (o !== 0) !== (oOld !== 0)) grow(land, x, y);
      if (sn !== sOld) {
        nSeen++; grow(seen, x, y);
        if (g.islandOf[i] >= 0) { islandSeen = true; if (sn) this.seenIslands.add(g.islandOf[i]); }
        if (g.own[i] >= 0) ownedSeen = true;
      }
      if (r !== rOld || sn !== sOld) roads.push(i);
    }
    // sehr viel auf einmal (z. B. ganze Karte aufgedeckt): einmal alles statt vieler kleiner Stücke
    const big = nSeen > 3000;
    if (splat.length) this.terrain.updateSplat(splat);
    if (nSeen) {
      this.terrain.updateFog(big ? undefined : seen);
      this.writeSeen(big ? null : seen);
      this.life.rebuild(big ? undefined : seen, 3);
    }
    if (land.x1 >= 0 && !(nSeen && big)) this.life.rebuild(land, 2);
    if (land.x1 >= 0) for (const l of this.layers) l.rebuild?.(land);
    this.veg.flush();
    if (roads.length) this.updateRoads(roads);
    // Gebietsgrenze nur neu, wenn ein Feld mit Besitzer neu entdeckt wurde
    if (ownedSeen) this.onTerritory();
    if (islandSeen) {
      // fremde Gebäude erst zeigen, wenn ihr Platz entdeckt ist
      for (const [id, v] of this.views) {
        const b = g.byId.get(id);
        if (b) v.mesh.visible = g.seen[g.idx(b.x, b.y)] === 1;
      }
      this.marks.touch();
    }
    this.dirty = true;
    this.lastFlushMs = performance.now() - t0;
  }

  /** Nebel-Datenbild fürs Wasser: ganz (r = null) oder nur das Rechteck schreiben und hochladen */
  private writeSeen(r: TileRect | null) {
    const g = this.g, N = g.size, tex = this.seenTex;
    const data = tex.image.data as Uint8Array;
    const put = (i: number) => { const v = g.seen[i] ? 255 : 0; data[i * 4] = v; data[i * 4 + 1] = v; data[i * 4 + 2] = v; data[i * 4 + 3] = 255; };
    if (!r || this.seenTexFresh) {
      for (let i = 0; i < N * N; i++) put(i);
      tex.clearUpdateRanges();
    } else {
      for (let y = r.y0; y <= r.y1; y++) {
        for (let x = r.x0; x <= r.x1; x++) put(y * N + x);
        tex.addUpdateRange((y * N + r.x0) * 4, (r.x1 - r.x0 + 1) * 4);
      }
    }
    tex.needsUpdate = true;
  }

  /** Baum gefällt: Bäume des Feldes kippen um, ein Setzling bleibt stehen */
  private falling: { mesh: THREE.Mesh; t: number; axis: THREE.Vector3; base: THREE.Quaternion }[] = [];
  onFelled(k: number) {
    this.dirty = true;
    const list = this.veg.slots.get(k);
    if (!list || !this.g.seen[k]) return;
    // steht ein Holzfäller am Stamm, fällt der Baum von ihm weg
    const weg = this.life.leute?.fallRichtung(k);
    for (const t of list) {
      const mesh = new THREE.Mesh(t.mesh.geometry, this.veg.material);
      mesh.position.set(t.x, t.y, t.z);
      const base = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), t.rot);
      mesh.quaternion.copy(base);
      mesh.scale.set(t.s * 0.9, t.sy * 0.9, t.s * 0.9);
      mesh.castShadow = true;
      mesh.customDepthMaterial = this.veg.depthMaterial;
      const a = weg ? Math.atan2(-weg[0], weg[1]) + (Math.random() - 0.5) * 0.4 : Math.random() * Math.PI * 2;
      this.scene.add(mesh);
      this.falling.push({ mesh, t: 0, axis: new THREE.Vector3(Math.cos(a), 0, Math.sin(a)), base });
    }
    this.veg.updateGrowth();
  }

  private fq = new THREE.Quaternion();
  private animateFalling(dt: number) {
    if (!this.falling.length) return;
    const q = this.fq;
    for (const f of this.falling) {
      f.t += dt;
      // erst langsam, dann schneller umkippen; danach liegen lassen und im Boden versinken
      const fall = Math.min(1, (f.t / 1.4) ** 2);
      q.setFromAxisAngle(f.axis, fall * Math.PI * 0.48);
      f.mesh.quaternion.copy(q).multiply(f.base);
      if (f.t > 3) f.mesh.position.y -= dt * 0.25;
    }
    for (const f of this.falling.filter((x) => x.t > 5)) this.scene.remove(f.mesh);
    this.falling = this.falling.filter((x) => x.t <= 5);
  }

  /** Wald gerodet oder nachgepflanzt: beim nächsten Bild nur die betroffenen Blöcke neu */
  onTreesChanged() {
    this.pend |= 1;
    this.dirty = true;
  }

  // Wege werden in das Bodenbild gemalt (terrain.ts: Fahrspuren, Pflastersteine, weiche Ränder);
  // hier bleibt nur die Vorschau beim Bauen.
  private buildRoads() {
    if (!this.previewRoads) {
      const geo = new THREE.BoxGeometry(1, 0.05, 1);
      this.previewRoads = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.6, depthWrite: false }), PREVIEW_MAX);
      this.previewRoads.count = 0;
      this.previewRoads.renderOrder = 2;
      // Farbfeld gleich anlegen: sonst braucht die erste Vorschau ein neues Grafik-Programm (Ruckler)
      this.previewRoads.setColorAt(0, this.roadCol.setHex(0xffffff));
      this.previewRoads.frustumCulled = false;
      // derselbe Weg noch einmal zart über allem: so sieht man den geplanten Verlauf auch durchs Laub im Wald
      const xray = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.45, depthTest: false, depthWrite: false }), 400);
      xray.instanceMatrix = this.previewRoads.instanceMatrix;
      xray.instanceColor = this.previewRoads.instanceColor;
      xray.count = 0;
      xray.renderOrder = 3;
      xray.frustumCulled = false;
      this.previewRoads.add(xray);
      this.previewXray = xray;
    }
    this.scene.add(this.previewRoads);
    this.terrain.updateRoads();
  }

  /** Wege gebaut, abgerissen oder gepflastert: beim nächsten Bild nur die geänderten Felder */
  onRoadsChanged() {
    this.pend |= 1;
    this.dirty = true;
  }

  /** (L4) Felder angelegt oder entfernt: beim nächsten Bild nur die geänderten Kacheln */
  onFieldsChanged() { this.pend |= 1; this.dirty = true; }

  /** Weg-Felder im Bodenbild nachtragen, entfernen oder umfärben */
  private updateRoads(tiles: number[]) {
    if (this.terrain.updateRoads(tiles)) this.dirty = true;
  }

  /** (U4) cols = eigene Farbe je Feld (Häuserfeld, Abrissbereich, Rahmen); sonst grün/rot mit hellem Start und Ziel */
  setRoadPreview(cells: [number, number][], ok: boolean[], cols?: readonly number[]) {
    this.feldVorschau.zeige([], [], this.hAt);
    const m = new THREE.Matrix4();
    const c = new THREE.Color();
    let n = 0;
    for (let k = 0; k < cells.length && n < PREVIEW_MAX; k++) {
      const [x, y] = cells[k];
      m.makeTranslation(x + 0.5, this.groundY(x, y, 1) + 0.04, y + 0.5);
      this.previewRoads.setMatrixAt(n, m);
      // Start und Ziel heller hervorheben (dorthin tippt man zum Bestätigen)
      const end = k === 0 || k === cells.length - 1;
      this.previewRoads.setColorAt(n, c.setHex(cols ? cols[k] : ok[k] ? (end ? 0xfff27a : 0x66ff66) : (end ? 0xffa0a0 : 0xff5555)));
      n++;
    }
    this.previewRoads.count = n;
    this.previewXray.count = n;
    this.previewRoads.instanceMatrix.needsUpdate = true;
    if (this.previewRoads.instanceColor) this.previewRoads.instanceColor.needsUpdate = true;
    this.dirty = true;
  }

  /** (L4) künftige oder überbaute Felder zeigen: folgt dem Gelände, heller Rand um zusammenhängende Flächen.
   *  Felder der Farbe oben bekommen ihren Rahmen auch über dem Vorschau-Gebäude (dort sieht man sie sonst nicht) */
  setFieldPreview(cells: [number, number][], cols: readonly number[], oben = -1) {
    if (this.previewRoads.count) this.setRoadPreview([], []);
    if (this.feldVorschau.zeige(cells, cols, this.hAt, oben)) this.dirty = true;
  }

  /** Ziehpunkte auf dem geplanten Weg setzen (Felder; leer = keine); active = gerade gezogener Griff */
  setRoadHandles(list: { kind: Handle['kind']; x: number; y: number }[], active = -1) {
    this.roadHandles.set(list.map((h) => ({ kind: h.kind, x: h.x + 0.5, y: this.groundY(h.x, h.y, 1) + 0.15, z: h.y + 0.5 })), active);
    this.refreshRoadHandles();
    this.dirty = true;
  }

  /** Größe und Sichtbarkeit der Ziehpunkte sofort neu (nicht erst beim nächsten Bild) – z. B. für den Hinweistext */
  refreshRoadHandles() {
    if (!this.roadHandles.count) return;
    this.updateCamera();
    this.camera.updateMatrixWorld();
    this.roadHandles.update(this.camera, this.renderer.domElement.clientHeight || 400);
  }

  /** Nummer des Ziehpunkts unter dem Finger oder -1 */
  roadHandleAt(clientX: number, clientY: number): number {
    if (!this.roadHandles.count) return -1;
    return this.roadHandles.at(clientX, clientY, this.camera, this.renderer.domElement.getBoundingClientRect());
  }

  /** Bodenhöhe unter einer Grundfläche */
  groundY(x: number, y: number, s: number): number {
    return this.terrain.groundY(x, y, s);
  }

  // ---------- Gebäude ----------

  private facing(b: { type: BuildingId; x: number; y: number; id: number; rot?: number }): number {
    return siedlungRichtung(this.g, b) ?? this.facingAt(b.type, b.x, b.y, turnOf(b));
  }

  /**
   * Blickrichtung (Drehung um die Hochachse) eines Gebäudes an Feld (x, y): Kontor, Fischer und Werften
   * schauen zum Wasser, Steinbruch und Minen mit der Rückseite zum Berg, alle anderen nach ihrer Drehung turn (Vierteldrehungen, siehe game.turnOf).
   * Gilt gleich für die Vorschau beim Platzieren und das fertige Gebäude.
   */
  private facingAt(type: BuildingId, x: number, y: number, turn: number): number {
    const g = this.g;
    const s = BUILDINGS[type].size;
    if (type === 'kontor' || type === 'piratennest' || type === 'fischer' || type === 'werft' || type === 'grosswerft') {
      const sides = [0, 0, 0, 0]; // +z, +x, -z, -x
      for (let k = 0; k < s; k++) {
        if (g.tile(x + k, y + s) === T.Wasser) sides[0]++;
        if (g.tile(x + s, y + k) === T.Wasser) sides[1]++;
        if (g.tile(x + k, y - 1) === T.Wasser) sides[2]++;
        if (g.tile(x - 1, y + k) === T.Wasser) sides[3]++;
      }
      const best = sides.indexOf(Math.max(...sides));
      return best * (Math.PI / 2);
    }
    // Steinbruch und Minen: Fels des Modells zum Berg, von dort aus dreht ⟳ weiter
    if (BUILDINGS[type].needs === 'berg') turn += bergSeite(g, x, y, s);
    return turnable(type) ? (turn % 4) * (Math.PI / 2) : 0;
  }

  /** Nachbarmaske für Mauern (1 = -z, 2 = +x, 4 = +z, 8 = -x) */
  private wallMask(b: Building): number {
    let m = 0;
    const link = (x: number, y: number) => { const n = this.g.buildingAt(x, y); return !!n && n !== b && WALL_LINKS.has(n.type); };
    if (link(b.x, b.y - 1)) m |= 1;
    if (link(b.x + 1, b.y)) m |= 2;
    if (link(b.x, b.y + 1)) m |= 4;
    if (link(b.x - 1, b.y)) m |= 8;
    return m;
  }

  /** Mauer-Nachbarn neu zeichnen, wenn sich ihre Verbindungen geändert haben */
  private refreshWallNeighbors(b: Building) {
    for (const [dx, dy] of [[0, -1], [1, 0], [0, 1], [-1, 0]]) {
      const n = this.g.buildingAt(b.x + dx, b.y + dy);
      if (!n || n === b || !WALL_LINKS.has(n.type)) continue;
      const v = this.views.get(n.id);
      if (v && v.mask !== (WALLS.has(n.type) ? this.wallMask(n) : this.gateTurn(n))) { this.removeBuilding(n, false); this.addBuilding(n, false); }
    }
  }

  /** Tore quer stellen, wenn die Mauer in Nord-Süd-Richtung verläuft */
  private gateTurn(b: Building): number {
    const m = this.wallMask(b);
    return (m & 5) && !(m & 10) ? 1 : 0;
  }

  private ownerColor(owner: number): number {
    return this.g.players[owner]?.color ?? 0x2f6fd0;
  }

  /**
   * Bauplätze einebnen (Hang abtragen, Strand aufschütten; mit Vorschau auch dort, wo gerade gebaut werden soll).
   * Nicht bei Arten mit eigener Ausrichtung (turnable): Kontor, Werften und Fischer reichen mit ihren Stegen ins
   * Wasser, Mauern und Tore folgen dem Boden, Hütten der Ureinwohner haben ihren eigenen Lageplan.
   */
  private kerben(vorschau: Platz | null = this.ghostKerbe) {
    const list = this.bauplaetze();
    if (vorschau) list.push(vorschau);
    this.ghostKerbe = vorschau;
    const um = this.terrain.setKerben(list);
    if (!um.length) return;
    this.dirty = true;
    if (this.waterUniforms.uDepth) tiefeAnpassen(this.waterUniforms.uDepth.value as THREE.DataTexture, this.terrain, um);
    // Bäume und Gras ringsum auf den neuen Boden stellen (die Böschung reicht bis drei Felder über den Bauplatz hinaus)
    for (const p of um) for (const dy of [-3, 0, p.s + 2]) for (const dx of [-3, 0, p.s + 2]) if (this.g.inMap(p.x + dx, p.y + dy)) this.veg.markTile(this.g.idx(p.x + dx, p.y + dy));
    this.pend |= 1;
  }
  private bauplaetze(): Platz[] {
    return this.g.buildings.filter((b) => turnable(b.type) && this.g.byId.has(b.id)).map((b) => ({ x: b.x, y: b.y, s: BUILDINGS[b.type].size }));
  }
  /** Bauplatz, der gerade nur für die Bauvorschau eingeebnet ist */
  private ghostKerbe: Platz | null = null;

  /**
   * Gebäude darstellen. neighbors = true heißt „wirklich neu gebaut“ (Ereignis aus dem Spiel): dann auch
   * Mauer-Nachbarn anpassen und – wenn es im Bild ist – die kurze Bau-Animation zeigen.
   */
  addBuilding(b: Building, neighbors = true) {
    const d = BUILDINGS[b.type];
    if (turnable(b.type) && !this.terrain.hatKerbe(b.x, b.y, d.size)) this.kerben();
    const isWall = WALLS.has(b.type), isGate = !!d.gate;
    const mask = isWall ? this.wallMask(b) : isGate ? this.gateTurn(b) : 0;
    const level = b.level ?? 0;
    const model = buildingModel(b.type, isWall ? mask : b.tier, { level, variant: b.id % 4 });
    const glbKey = this.nochFern(b) ? null : this.lib.shownKey(b.type, modellStufe(b));
    const glb = glbKey ? this.lib.building(b.type, modellStufe(b)) : null;
    // lädt das echte Modell noch: Baustelle (nie die einfache Form aus Code)
    const site = !glb && this.lib.waiting(b.type, modellStufe(b));
    const mesh: THREE.Object3D = glb ?? new THREE.Mesh(site ? siteGeo(d.size) : model.geo, this.mat);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.position.set(b.x + d.size / 2, fussHoehe(b.type, this.groundY(b.x, b.y, d.size), this.terrain.heightAt(b.x + d.size / 2, b.y + d.size / 2)), b.y + d.size / 2);
    mesh.rotation.y = isGate && mask ? Math.PI / 2 : this.facing(b);
    mesh.userData.id = b.id;
    mesh.visible = this.g.seen[this.g.idx(b.x, b.y)] === 1;
    this.scene.add(mesh);
    const spin = glb ? this.glbSpinners(glb) : site ? [] : this.attachSpinners(mesh, model);
    // Fahnen in Besitzerfarbe (gemeinsam für alle Gebäude gezeichnet, siehe marks.ts)
    mesh.updateMatrixWorld(true);
    const marks: MarkDef[] = [];
    if (this.g.players[b.owner]?.natives || nestBau(b.type)) { /* Dörfer und Piraten tragen keine Spielerfarben (Flaggen des Nests: nest.ts) */ }
    else if (glb) marks.push(this.ownerMark(glb, b));
    else if (!site) for (const [fx, fy, fz] of model.flags ?? []) {
      const p = mesh.localToWorld(new THREE.Vector3(fx, fy, fz));
      marks.push({ cloth: Cloth.Flag, x: p.x, y: p.y, z: p.z, scale: 1, pole: Pole.None, px: 0, py: 0, pz: 0 });
    }
    // Schornstein-Öffnungen in Weltkoordinaten (Meshy-Modell: aus manifest.json „rauch“; Code-Modell: aus dem Modell)
    const smoke: number[] = [];
    if (SMOKE_STYLE[b.type] && !site) {
      const pts = glb ? (glb.userData.smokeAt as [number, number, number][] | undefined) ?? [] : model.smoke;
      const p = new THREE.Vector3();
      for (const [sx, sy, sz] of pts) { mesh.localToWorld(p.set(sx, sy, sz)); smoke.push(p.x, p.y + 0.02, p.z); }
    }
    const setMarks = () => this.marks.set(b.id, mesh, this.ownerColor(b.owner), marks);
    // neu gebaut und im Bild: wächst aus dem Boden (Fahnen erst, wenn es steht)
    const near = this.inView(mesh.position);
    const resume = this.resumeRise.get(b.id);
    this.resumeRise.delete(b.id);
    if ((neighbors && !this.settingUp && mesh.visible && near) || resume !== undefined) {
      const at = { x: mesh.position.x, z: mesh.position.z };
      this.anims.rise(b.id, mesh, () => { if (this.views.get(b.id)?.mesh === mesh) setMarks(); this.dirty = true; }, (k) => {
        const n = d.size === 1 ? 4 : 6 + d.size * 4;
        this.fx.dust(at.x, mesh.position.y + 0.05, at.z, k ? Math.ceil(n / 2) : n, 0.35 + d.size * 0.3);
      }, resume ?? 0);
      if (b.owner === HUMAN && resume === undefined) sound.play('hammer', at);
    } else setMarks();
    if (!model.geo.boundingBox) model.geo.computeBoundingBox();
    const top = glb ? (glb.userData.height as number | undefined) ?? d.size * 0.6 + 0.6 : site ? siteHeight(d.size) : model.geo.boundingBox!.max.y;
    this.views.set(b.id, {
      mesh, spin, tier: b.tier, level, sign: null, signKey: '', smoke, spinV: 0,
      owner: b.owner, mask, top, glbKey, geo: glb || site ? null : model.geo, site, rot: turnOf(b),
    });
    this.dirty = true;
    // Wohnhaus des Spielers: das Haus der nächsten Stufe schon holen, dann ist es beim Aufstieg gleich da
    if (b.type === 'haus' && b.owner === HUMAN) this.lib.preload('haus', b.tier + 1);
    this.pend |= 1; // Gras und Tiere unter dem Gebäude anpassen
    if (neighbors && WALL_LINKS.has(b.type)) this.refreshWallNeighbors(b);
  }

  /** Piratennest, das noch niemand sieht und dessen Modelle fehlen: nicht gleich beim Start laden (nest.ts holt sie, sobald ein Schiff näher kommt) */
  private nochFern(b: Building): boolean { return nestBau(b.type) && !this.g.seen[this.g.idx(b.x, b.y)] && this.lib.waiting(b.type); }

  /** Zeigt das Gebäude schon, was es zeigen soll? (Modell, Baustelle oder Form aus Code) */
  private sameModel(b: Building, v: BView): boolean {
    if (this.nochFern(b)) return v.site;
    const st = modellStufe(b), key = this.lib.shownKey(b.type, st);
    if (key || v.glbKey) return key === v.glbKey;
    if (this.lib.waiting(b.type, st)) return v.site;
    return !v.site && (WALLS.has(b.type) || buildingModel(b.type, b.tier, { level: b.level ?? 0, variant: b.id % 4 }).geo === v.geo);
  }

  /** ungefähr im Bild? (für kurze Animationen) */
  private inView(p: THREE.Vector3) {
    const r = this.rig;
    return Math.hypot(p.x - r.tx, p.z - r.tz) < r.dist * 1.6 + 10;
  }

  /**
   * Besitzerfarbe an einem Meshy-Modell: große Fahne (Kontor, Werft, Burg, Türme …) oder kleiner Wimpel,
   * jeweils auf einem Mast an der höchsten Stelle des Modells. Hat das Modell selbst einen Fahnenmast
   * ("fahne" in manifest.json; heute bei keinem Modell mehr), hängt die Fahne dort – ohne zweiten Mast.
   * Kontor und Werften: Fahne auf der Landseite (landSideMark); den Mast auf der Wasserseite hat das
   * Kontor-Modell nicht mehr (herausgeschnitten, siehe scripts/modell-schnitt.mjs).
   * (glb muss schon an seinem Platz stehen: Lage in Weltkoordinaten)
   */
  private ownerMark(glb: THREE.Object3D, b: Building): MarkDef {
    const big = BIG_FLAG.has(b.type);
    const cloth = big ? Cloth.Flag : Cloth.Pennant, scale = big ? 1.25 : 1;
    if (LAND_SIDE_FLAG.has(b.type)) {
      const m = this.landSideMark(glb, b, cloth, scale, big);
      if (m) return m;
    }
    const at = glb.userData.flagAt as [number, number, number] | undefined;
    if (at) {
      const f = glb.localToWorld(new THREE.Vector3(at[0], at[1] - 0.01, at[2]));
      return { cloth, x: f.x, y: f.y, z: f.z, scale, pole: Pole.None, px: 0, py: 0, pz: 0 };
    }
    const [px, py, pz] = (glb.userData.peak as [number, number, number] | undefined) ?? [0, 1, 0];
    const h = big ? POLE_H : POLE_H_SMALL;
    const foot = glb.localToWorld(new THREE.Vector3(px, py - 0.03, pz));
    return { cloth, x: foot.x, y: foot.y + h - 0.02, z: foot.z, scale, pole: big ? Pole.Big : Pole.Small, px: foot.x, py: foot.y, pz: foot.z };
  }

  /**
   * Fahne auf der Landseite eines Gebäudes, das zum Wasser schaut (Kontor, Werften): Am Kontor ankern Schiffe
   * direkt vor der Wasserseite – hing die Fahne dort (am Mast des Modells), lag sie in der üblichen Schrägansicht
   * genau auf den Segeln des Schiffs („zwei blaue Flecken über dem Schiff“). Jetzt steht ein eigener Mast auf dem
   * Dach, auf der vom Wasser abgewandten Seite. Die Stelle wird einmal beim Aufbau gesucht: senkrecht von oben
   * auf das Modell „getastet“, höchste Stelle der hinteren Dachhälfte. null = nichts gefunden (dann wie bisher).
   * (Das Modell schaut mit seiner Vorderseite, lokal +z, zum Wasser – siehe facing().)
   */
  private landSideMark(glb: THREE.Object3D, b: Building, cloth: Cloth, scale: number, big: boolean): MarkDef | null {
    glb.updateMatrixWorld(true);
    // je Modell nur einmal tasten (Lage im Modell merken; alle Kontore desselben Modells sind gleich)
    const key = this.lib.shownKey(b.type, modellStufe(b)) ?? b.type;
    let local = this.landSideAt.get(key);
    if (local === undefined) {
      const s = BUILDINGS[b.type].size;
      const rc = this.raycaster, down = new THREE.Vector3(0, -1, 0), from = new THREE.Vector3();
      let best: THREE.Vector3 | null = null;
      for (const fz of [-0.12, -0.2, -0.28]) for (const fx of [-0.24, -0.12, 0, 0.12, 0.24]) {
        glb.localToWorld(from.set(fx * s, 30, fz * s));
        rc.set(from, down);
        const hit = rc.intersectObject(glb, true)[0];
        if (hit && (!best || hit.point.y > best.y + 0.02)) best = hit.point.clone();
      }
      local = best && best.y >= glb.position.y + 0.4 ? glb.worldToLocal(best) : null;
      this.landSideAt.set(key, local);
    }
    if (!local) return null;
    const best = glb.localToWorld(local.clone());
    const pole = big ? Pole.Big : Pole.Small, h = big ? POLE_H : POLE_H_SMALL;
    const fy = best.y - 0.03;
    return { cloth, x: best.x, y: fy + h - 0.02, z: best.z, scale, pole, px: best.x, py: fy, pz: best.z };
  }

  /** Fahnenplatz auf der Landseite je Modell (Lage im Modell; null = keiner gefunden), siehe landSideMark */
  private landSideAt = new Map<string, THREE.Vector3 | null>();

  /** Drehende Teile am Meshy-Modell (Mühle: Flügel an der Nabe, die in manifest.json steht) */
  private glbSpinners(glb: THREE.Object3D): BView['spin'] {
    const hub = glb.userData.hub as [number, number, number] | undefined;
    if (!hub) return [];
    const m = new THREE.Mesh(MILL_BLADES, this.mat);
    m.position.set(...hub);
    m.scale.setScalar((glb.userData.hubR as number) ?? 0.9);
    m.castShadow = true;
    glb.add(m);
    return [{ m, axis: 'z', speed: 1.2 }];
  }

  private attachSpinners(mesh: THREE.Object3D, model: ModelDef) {
    return model.spinners.map((sp) => {
      const m = new THREE.Mesh(sp.geo, this.mat);
      m.position.set(...sp.pos);
      m.castShadow = true;
      mesh.add(m);
      return { m, axis: sp.axis, speed: sp.speed };
    });
  }

  /** Gebäude aus dem Bild nehmen. neighbors = true heißt „wirklich abgerissen/zerstört“: dann Staub und Einsinken. */
  removeBuilding(b: Building, neighbors = true) {
    const v = this.views.get(b.id);
    if (!v) return;
    if (neighbors && turnable(b.type)) this.kerben(); // der alte Boden kommt zurück
    this.anims.finish(b.id, false);
    this.anims.detach(v.mesh);
    this.views.delete(b.id);
    this.marks.remove(b.id);
    for (let i = 0; i < v.smoke.length / 3; i++) this.smoke.forget(b.id * 8 + i);
    this.dirty = true;
    this.pend |= 1;
    const gone = neighbors && !this.g.byId.has(b.id) && v.mesh.visible;
    if (gone) {
      // abgerissen oder zerstört: Staubwolke, das Gebäude sinkt ein (zerstört: mehr Staub und Trümmer)
      const s = BUILDINGS[b.type].size, p = v.mesh.position;
      const destroyed = b.hp !== undefined && b.hp <= 0;
      this.fx.dust(p.x, p.y + 0.1, p.z, (destroyed ? 10 : 6) + s * (destroyed ? 8 : 5), 0.5 + s * 0.4);
      this.anims.sink(v.mesh, v.top);
    } else this.scene.remove(v.mesh);
    if (neighbors && WALL_LINKS.has(b.type)) this.refreshWallNeighbors(b);
  }

  changedBuilding(b: Building) {
    const v = this.views.get(b.id);
    if (!v) return;
    if (v.owner !== b.owner) {
      // erobert: nur die Fahnen bekommen die neue Farbe
      v.owner = b.owner;
      this.marks.recolor(b.id, this.ownerColor(b.owner));
      this.dirty = true;
    }
    if (v.rot !== turnOf(b) && v.tier === b.tier && v.level === (b.level ?? 0)) {
      // gedreht (Infofenster ⟳): neu aufbauen – Fahne, Rauchpunkte und Schatten folgen der neuen Richtung
      this.removeBuilding(b, false);
      this.addBuilding(b, false);
      const nv = this.views.get(b.id);
      if (nv?.mesh.visible) {
        const p = nv.mesh.position, s = BUILDINGS[b.type].size;
        this.fx.dust(p.x, p.y + 0.05, p.z, 3 + s * 2, 0.3 + s * 0.3);
      }
      return;
    }
    const level = b.level ?? 0;
    if (v.tier !== b.tier || v.level !== level) {
      // neue Ausbaustufe (Haus) oder Kontorstufe → Modell nur austauschen, wenn sich das gezeigte Modell wirklich ändert
      const up = b.tier > v.tier || level > v.level;
      v.tier = b.tier; v.level = level;
      let cur = v;
      if (!this.sameModel(b, v) || v.rot !== turnOf(b)) {
        this.removeBuilding(b, false);
        this.addBuilding(b, false);
        cur = this.views.get(b.id) ?? v;
      }
      // Aufstieg sichtbar machen: kurz ein Gerüst, das neue Haus streckt sich; Abstieg: nur etwas Staub
      if (cur.mesh.visible) {
        const d = BUILDINGS[b.type], p = cur.mesh.position;
        if (up) {
          this.anims.scaffold(cur.mesh, d.size, cur.top);
          if (b.owner === HUMAN) sound.play('hammer', { x: p.x, z: p.z });
        }
        this.fx.dust(p.x, p.y + 0.05, p.z, 4 + d.size * 2, 0.4 + d.size * 0.3);
      }
      this.dirty = true;
    }
  }

  /** Warnsymbole und Insel-Symbole neu bestimmen (selten aufrufen, etwa zweimal je Sekunde) */
  refreshIcons() {
    const g = this.g;
    for (const b of g.buildings) {
      const v = this.views.get(b.id);
      if (!v) continue;
      // nur die eigenen Gebäude zeigen Warnungen; ein laufendes Ereignis (🔥 Brand, 💀 Pest …) geht vor
      const sign = b.owner === HUMAN ? buildingSign(b, iconFor(g, b)) : null;
      const key = sign ? sign.icon + sign.level : '';
      if (key !== v.signKey) { v.signKey = key; v.sign = sign; this.dirty = true; }
    }
    // Insel-Symbole (Erz wird weniger, Gold kann versiegen)
    for (const id of this.seenIslands) {
      const il = g.islands[id];
      if (!il) continue;
      const syms = islandSymbols(il);
      const old = this.islandSyms.get(id);
      if (!old || old.length !== syms.length || old.some((o, i) => o.icon !== syms[i].icon || o.text !== syms[i].text)) {
        this.islandSyms.set(id, syms);
        this.dirty = true;
      }
    }
  }

  /**
   * Alle Symbole für dieses Bild setzen (ein Zeichenaufruf): Warnsymbole bzw. – weit herausgezoomt –
   * Sammelmarken je 6 × 6 Felder, Insel-Symbole ab Abstand 20, Soldaten-Marken ab Abstand 45.
   */
  private updateSigns(dt: number) {
    const sl = this.signs, r = this.rig, el = this.renderer.domElement;
    sl.setView(el.clientWidth || el.width, el.clientHeight || el.height);
    sl.begin();
    // zuerst die Insel-Symbole: Warnungen und Soldaten-Marken liegen darüber (spätere Symbole decken frühere)
    // Pflanzen sanft einblenden (Abstand 20 bis 30), damit die Symbole beim Zoomen nicht plötzlich aufspringen und
    // nah an der eigenen Stadt kaum stören. (L5) Erz und Gold einer erkundeten Insel sind dagegen bei jedem Zoom genau
    // einmal markiert: als Schild am Berg oder – weit weg bzw. solange der Berg im Nebel liegt – hier in der Mitte
    // (was wo steht, entscheidet inselZeichen in erkunden.ts).
    const alpha = Math.max(0, Math.min(1, (r.dist - ISLAND_DIST) / 10)), nah = r.dist < 12 ? 0.7 : 1;
    // Schilder am Berg: nah 50 px, weiter weg bis 40 px – die Schrift auf dem Schild bleibt so mindestens 12 px hoch
    const px = Math.round(Math.max(40, Math.min(50, 50 - (r.dist - 20) * 0.3)));
    this.mitteSyms.clear();
    const schilder: { id: number; x: number; y: number; gold: boolean; tief: boolean }[] = [];
    for (const id of this.seenIslands) {
      const il = this.g.islands[id];
      if (!il) continue;
      const z = inselZeichen(this.g, id, r.dist, ISLAND_DIST);
      for (const b of z.berg) schilder.push({ id, x: b.x, y: b.y, gold: b.art === 'gold', tief: !!b.tief });
      const syms = this.islandSyms.get(id) ?? [];
      const w = 40;
      let l = Infinity, rr = -Infinity;
      syms.forEach((sym, i) => {
        const erz = sym.icon === '⛏️', gold = sym.icon === '🥇';
        if (erz ? !z.mitteErz : gold && !z.mitteGold) return;
        const a = erz || gold ? (z.erkundet ? nah : alpha) : alpha;
        if (a <= 0) return;
        const off = (i - (syms.length - 1) / 2) * w;
        l = Math.min(l, off - MITTE_PX); rr = Math.max(rr, off + MITTE_PX);
        sl.add(il.cx + 0.5, MITTE_Y, il.cy + 0.5, `i${sym.icon}${sym.text}`, paintIsland(sym.icon, sym.text), 2 * MITTE_PX, off, 0, a);
      });
      if (rr > l) this.mitteSyms.set(id, { l, r: rr });
    }
    // (L5) Zeichen für Erz und Gold am Berg erkundeter Inseln
    const gleit = 1 - Math.exp(-dt * 5);
    for (const z of schilder) {
      // wird mehr vom Berg entdeckt, rückt das Schild weiter hinein – gleitend statt springend
      const p = this.bergPos.get(z.id);
      if (!p) this.bergPos.set(z.id, { x: z.x, y: z.y });
      else { p.x += (z.x - p.x) * gleit; p.y += (z.y - p.y) * gleit; z.x = p.x; z.y = p.y; }
      const boden = Math.max(LAND_Y, this.terrain?.heightAt(z.x, z.y) ?? LAND_Y) + 0.4;
      // oben abgebautes Erz (nur noch die tiefe Erzmine fördert): gleiches Wort, blasses Schild mit gestricheltem Rand
      const text = z.gold ? 'Gold' : 'Erz';
      sl.add(z.x, boden, z.y, `b${text}${z.tief ? 't' : ''}`, paintBerg(z.gold ? '🥇' : '⛏️', text, z.gold, z.tief), px, 0, px * 0.47, nah);
    }
    if (r.dist < CLUSTER_DIST) {
      for (const [id, v] of this.views) {
        const s = v.sign;
        if (!s || !v.mesh.visible || this.anims.rising(id)) continue;
        const p = v.mesh.position;
        // 🔥 steht über der Rauchsäule und ist kleiner – es verdeckte sonst die Flammen auf dem Dach
        const hot = s.icon === '🔥';
        sl.add(p.x, p.y + v.top + (hot ? 1.15 : 0.4), p.z, `w${s.icon}${s.level}`, paintWarn(s.icon, s.level), hot ? 24 : 30);
      }
    } else {
      const pins: Pin[] = [];
      for (const v of this.views.values()) {
        const s = v.sign;
        if (s && v.mesh.visible) pins.push({ x: v.mesh.position.x, z: v.mesh.position.z, level: s.level, icon: s.icon });
      }
      for (const c of clusterPins(pins)) sl.add(c.x, LAND_Y + 1.6, c.z, `c${c.icon}${c.level}${c.count}`, paintCluster(c.icon, c.level, c.count), 40);
    }
    if (r.dist >= UNIT_MARK_DIST) {
      const col = this.ownerColor(HUMAN), sel = this.units.selected;
      for (const s of this.units.shown) {
        if (s.u.owner !== HUMAN) continue;
        const on = sel.has(s.u.id);
        sl.add(s.x, s.top + 0.3, s.z, `u${col}${on ? 1 : 0}`, paintUnit(col, on), UNIT_MARK_PX);
      }
    }
    sl.end();
  }

  /** Fußpunkt des (ersten) Auswahl-Pfeils in der Welt: Oberkante des angewählten Dings (für das Zoomen per Knopf) */
  readonly selAnchor = { on: false, p: new THREE.Vector3() };

  /** goldener Pfeil über dem angewählten Gebäude, Schiff bzw. den angewählten Soldaten */
  private updateSelMarks(t: number) {
    const sm = this.selMarks;
    sm.begin();
    const an = this.selAnchor;
    an.on = false;
    const anchor = (x: number, y: number, z: number) => { if (!an.on) { an.on = true; an.p.set(x, y, z); } };
    const b = this.selB, v = b && this.views.get(b.id);
    if (v && v.mesh.visible) {
      // steht ein Warnsymbol über dem Gebäude, schwebt der Pfeil darüber (nicht davor)
      const sign = !!v.sign && this.rig.dist < CLUSTER_DIST && !this.anims.rising(b!.id);
      sm.add(v.mesh.position.x, v.mesh.position.y + v.top + (sign ? (v.sign!.icon === '🔥' ? 1.15 : 0.4) : 0), v.mesh.position.z, false, sign ? 17 : 0);
      anchor(v.mesh.position.x, v.mesh.position.y + v.top, v.mesh.position.z);
    }
    const sel = this.ships.selected;
    if (sel !== null) for (const s of this.ships.shown) if (s.s.id === sel) { sm.add(s.x, s.top, s.z); anchor(s.x, s.top, s.z); break; }
    // (U4) mehrere gewählte Schiffe (Flotte)
    const fl = this.ships.multi;
    if (fl.size) for (const s of this.ships.shown) if (fl.has(s.s.id)) { sm.add(s.x, s.top, s.z); anchor(s.x, s.top, s.z); }
    const us = this.units.selected;
    if (us.size) for (const s of this.units.shown) if (us.has(s.u.id)) { sm.add(s.x, s.top + 0.1, s.z, true); anchor(s.x, s.top + 0.1, s.z); }
    sm.end(t, this.camera, this.renderer.domElement.clientHeight || 400);
  }

  /** Rauch aus arbeitenden Betrieben und bewohnten Häusern nahe der Kamera (dt = 0 in der Pause) */
  private emitSmoke(dt: number) {
    const r = this.rig;
    if (dt <= 0 || r.dist >= SMOKE_DIST) return;
    const reach = r.dist * 1.3 + 6;
    for (const [id, v] of this.views) {
      if (!v.smoke.length || !v.mesh.visible) continue;
      const p = v.mesh.position;
      if (Math.abs(p.x - r.tx) > reach || Math.abs(p.z - r.tz) > reach) continue;
      if (this.anims.rising(id)) continue;
      const b = this.g.byId.get(id);
      if (!b) continue;
      const k = smokeStrength(b);
      if (k <= 0) continue;
      const style = SMOKE_STYLE[b.type]!;
      for (let i = 0; i < v.smoke.length; i += 3) this.smoke.emit(id * 8 + i / 3, v.smoke[i], v.smoke[i + 1], v.smoke[i + 2], dt, style, k);
    }
  }

  /** Drehende Teile: Betriebe (Mühle) drehen nur, wenn sie arbeiten – sanft an- und auslaufend, in der Pause still */
  private spinParts(gameDt: number) {
    if (gameDt <= 0) return;
    for (const [id, v] of this.views) {
      if (!v.spin.length) continue;
      const b = this.g.byId.get(id);
      const on = !b || !BUILDINGS[b.type].prod || working(b) ? 1 : 0;
      v.spinV += (on - v.spinV) * Math.min(1, gameDt * 0.6);
      if (v.spinV < 0.002) continue;
      for (const sp of v.spin) sp.m.rotation[sp.axis] -= gameDt * sp.speed * v.spinV;
    }
  }

  /** weitere Bild-Ebene anmelden (Andockstelle, siehe layers.ts) */
  addLayer(l: RenderLayer) {
    this.layers.push(l);
    this.scene.add(l.group);
    if (this.terrain) l.setGame(this.g, (x, z) => this.terrain.heightAt(x, z));
  }

  // ---------- Vorschau / Auswahl ----------

  /**
   * Vorschau beim Platzieren. turn = Drehung in Vierteldrehungen (wie game.turnOf; Kontor, Fischer und Werften
   * schauen trotzdem zum Wasser). Gezeigt wird dasselbe Modell wie später das fertige Gebäude – das Meshy-Modell
   * halbdurchsichtig grün (geht) bzw. rot (geht nicht) getönt; solange es noch lädt, der abgesteckte Grundriss (Pflöcke, Schnur, Türschwelle).
   */
  setGhost(type: BuildingId | null, x = 0, y = 0, ok = true, turn = 0) {
    this.dirty = true;
    const gk = this.ghostKerbe;
    if (type && ok && turnable(type)) { if (gk?.x !== x || gk.y !== y || gk.s !== BUILDINGS[type].size) this.kerben({ x, y, s: BUILDINGS[type].size }); }
    else if (gk) this.kerben(null);
    if (!type) {
      if (this.ghost) this.scene.remove(this.ghost);
      this.ghost = null;
      this.ghostKey = '';
      this.ghostArgs = null;
      this.place.hide();
      this.workRing.show(0, 0, 0, 0, this.hAt);
      return;
    }
    this.figuren.vorladen(figurenZu(type));
    const d = BUILDINGS[type];
    const key = `${type}|${this.lib.shownKey(type, 0) ?? (this.lib.waiting(type, 0) ? 'grundriss' : 'code')}`;
    if (this.ghostKey !== key) {
      if (this.ghost) this.scene.remove(this.ghost);
      this.ghost = this.makeGhost(type);
      this.scene.add(this.ghost);
      this.ghostKey = key;
    }
    this.ghostArgs = [type, x, y, ok, turn];
    const gh = this.ghost!;
    this.tintGhost(gh, ok);
    const gy = this.groundY(x, y, d.size);
    gh.position.set(x + d.size / 2, gy + 0.02, y + d.size / 2);
    gh.rotation.y = this.facingAt(type, x, y, turn);
    this.place.show(gh, x, y, d.size, gy, ok);
    this.showRadius(d.work ?? d.radius ?? 0, x + d.size / 2, y + d.size / 2, d.work && d.prod ? 0xffb347 : 0xffffff);
  }

  /** Modell einer Gebäudeart schon laden lassen (z. B. beim Öffnen des Bauwerkzeugs), damit die Vorschau es gleich zeigt */
  preloadModel(type: BuildingId, now = true) { if (now) this.lib.shownKey(type, 0); else this.lib.preload(type, 0); }

  /** Vorschau-Modell bauen: Kopie des Meshy-Modells (Oberflächen werden in tintGhost getönt); lädt es noch, der Grundriss;
   *  gibt es keines, die Form aus Code */
  private makeGhost(type: BuildingId): THREE.Object3D {
    const glb = this.lib.building(type, 0);
    if (!glb) {
      const m = new THREE.Mesh(this.lib.waiting(type, 0) ? planGeo(BUILDINGS[type].size) : buildingModel(type, 0).geo, this.ghostMatOk);
      m.renderOrder = 4;
      m.userData.code = true;
      return m;
    }
    glb.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.userData.ghostSrc = m.material;
      m.castShadow = false; // die Vorschau wirft keinen Schatten (sie steht ja noch nicht)
      m.receiveShadow = false;
      m.renderOrder = 4;
    });
    // Mühle: Flügel auch in der Vorschau (wie beim fertigen Gebäude, siehe glbSpinners)
    const hub = glb.userData.hub as [number, number, number] | undefined;
    if (hub) {
      const m = new THREE.Mesh(MILL_BLADES, this.ghostMatOk);
      m.position.set(...hub);
      m.scale.setScalar((glb.userData.hubR as number) ?? 0.9);
      m.userData.code = true;
      m.renderOrder = 4;
      glb.add(m);
    }
    return glb;
  }

  /** Vorschau grün (geht) oder rot (geht nicht) tönen – die echten Oberflächen bleiben erkennbar */
  private tintGhost(root: THREE.Object3D, ok: boolean) {
    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      if (m.userData.code) { m.material = ok ? this.ghostMatOk : this.ghostMatBad; return; }
      const src = m.userData.ghostSrc as THREE.Material | THREE.Material[] | undefined;
      if (!src) return;
      m.material = Array.isArray(src) ? src.map((x) => this.tinted(x, ok)) : this.tinted(src, ok);
    });
  }

  private tinted(src: THREE.Material, ok: boolean): THREE.Material {
    let pair = this.ghostTint.get(src);
    if (!pair) {
      const mk = (good: boolean) => {
        const c = src.clone() as THREE.MeshStandardMaterial;
        c.transparent = true;
        c.opacity = good ? 0.8 : 0.72;
        c.depthWrite = true;
        if (c.color) c.color.multiply(new THREE.Color(good ? 0x9cff8c : 0xff8a7a));
        if (c.emissive) c.emissive.setHex(good ? 0x123a0e : 0x4a120c);
        return c as THREE.Material;
      };
      pair = [mk(true), mk(false)];
      this.ghostTint.set(src, pair);
    }
    return ok ? pair[0] : pair[1];
  }

  showRadius(r: number, x = 0, z = 0, color = 0xffffff) {
    this.dirty = true;
    this.workRing.show(r, x, z, color, this.hAt);
  }

  setSelected(b: Building | null) {
    this.workRing.showDisc(0, 0, 0, 0, this.hAt);
    this.selB = b;
    if (!b) { this.selectRing.visible = false; this.showRadius(0); return; }
    const d = BUILDINGS[b.type];
    this.selectRing.visible = true;
    const r = d.size * 0.75;
    this.selectRing.scale.set(r, 1, r);
    this.selectRing.position.set(b.x + d.size / 2, this.groundY(b.x, b.y, d.size) + 0.06, b.y + d.size / 2);
    const cx = b.x + d.size / 2, cz = b.y + d.size / 2, rad = d.work ?? d.radius ?? 0;
    if (d.harvest && rad) {
      // fertiger Betrieb, der aus der Umgebung erntet: Arbeitsradius in der Farbe seiner Ergiebigkeit
      // (wie die Skala beim Bauen: grün ergiebig, gelb mäßig, rot kaum etwas da)
      const col = effColor(b.eff);
      this.showRadius(rad, cx, cz, col);
      this.workRing.showDisc(rad, cx, cz, col, this.hAt);
    } else this.showRadius(rad, cx, cz, d.work && d.prod ? 0xffb347 : 0xffffff);
  }

  // ---------- Kamera & Picking ----------

  resize(w: number, h: number) {
    this.dirty = true;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  updateCamera() {
    const r = this.rig;
    const N = this.g.size;
    r.tx = Math.min(N - 2, Math.max(2, r.tx));
    r.tz = Math.min(N - 2, Math.max(2, r.tz));
    r.dist = Math.min(110, Math.max(7, r.dist));
    // Je näher, desto flacher der Blick
    r.pitch = Math.min(1.3, 0.62 + (r.dist - 7) / 63 * 0.5);
    const cp = Math.cos(r.pitch), sp = Math.sin(r.pitch);
    const cx = r.tx + Math.sin(r.yaw) * cp * r.dist, cz = r.tz + Math.cos(r.yaw) * cp * r.dist;
    // Blickziel: nah herangezoomt auf der Höhe des Geländes (über einem Berg schaut man auf den Berg, nicht
    // in den Fels darunter); weiter weg sanft zurück auf Meereshöhe, damit das Bild beim Verschieben ruhig bleibt
    const near = Math.min(1, Math.max(0, (25 - r.dist) / 18));
    // (Mittel über die Umgebung, nicht der Punkt allein: so hebt und senkt sich das Ziel beim Verschieben sanft
    // statt jeder Felskante zu folgen, und das Gelände bleibt unter dem Finger)
    let ty = LAND_Y;
    if (this.terrain && near > 0) {
      let sum = 0;
      for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) sum += Math.max(LAND_Y, this.terrain.heightAt(r.tx + i * 1.5, r.tz + j * 1.5));
      ty = LAND_Y + (sum / 25 - LAND_Y) * near;
    }
    // nah am Hang nie in den Berg tauchen: Kamera bleibt mindestens 1,5 über dem Gelände unter ihr
    const ground = this.terrain ? Math.max(this.terrain.heightAt(cx, cz), this.terrain.heightAt((cx + r.tx) / 2, (cz + r.tz) / 2) - 0.5) : 0;
    this.camera.position.set(cx, Math.max(ty + sp * r.dist, ground + 1.5), cz);
    this.camera.lookAt(r.tx, ty, r.tz);
    // Wischen und Zoomen rechnen auf der Höhe des Blickziels – so bleibt auch über einem Berg das Gelände unter dem Finger
    this.panPlane.constant = -ty;
    this.sky.position.set(r.tx, 0, r.tz);
    // Schattenausschnitt nur in festen Stufen ändern (sonst flimmern die Schatten beim Zoomen)
    const want = Math.min(45, 12 + r.dist * 0.9);
    let span = SHADOW_SPANS[SHADOW_SPANS.length - 1];
    for (const s of SHADOW_SPANS) if (s >= want) { span = s; break; }
    const sc = this.sun.shadow.camera;
    if (sc.right !== span) {
      sc.left = -span; sc.right = span; sc.top = span; sc.bottom = -span;
      sc.updateProjectionMatrix();
    }
    // Sonne folgt der Kamera, damit Schatten immer scharf sind – auf das Raster der Schattenkarte
    // gerundet, damit die Schattenkanten beim Verschieben nicht "wandern"
    const d = this.sunDir, sr = this.sunRight, su = this.sunUp;
    const texel = (2 * span) / Math.max(1, this.sun.shadow.mapSize.x);
    // (L4) Schatten sitzen direkt an den Füßen: statt eines festen, großen Tiefen-Abstands (der den Schatten 0,1 Felder
    // neben die Figur schob) rückt nur die Messstelle um gut einen Schattenpunkt von der Fläche ab – das reicht gegen Streifen
    this.sun.shadow.normalBias = Math.min(0.07, texel * 1.1);
    const u = Math.round((r.tx * sr.x + r.tz * sr.z) / texel) * texel;
    const v = Math.round((r.tx * su.x + r.tz * su.z) / texel) * texel;
    const w = r.tx * d.x + r.tz * d.z; // Lage entlang der Lichtrichtung (beliebig)
    const px = sr.x * u + su.x * v + d.x * w, py = sr.y * u + su.y * v + d.y * w, pz = sr.z * u + su.z * v + d.z * w;
    this.sun.target.position.set(px, py, pz);
    this.sun.position.set(px + d.x * 60, py + d.y * 60, pz + d.z * 60);
  }

  /** Bildschirmposition → Kachel */
  pick(clientX: number, clientY: number, withBuildings = true): [number, number] | null {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(ndc, this.camera);
    // Erst Gebäude treffen (hohe Häuser), dann Boden
    const meshes = Array.from(this.views.values(), (v) => v.mesh);
    const hit = withBuildings ? this.raycaster.intersectObjects(meshes, true)[0] : undefined;
    if (hit) {
      let o: THREE.Object3D | null = hit.object;
      while (o && o.userData.id === undefined) o = o.parent;
      const b = o ? this.g.byId.get(o.userData.id) : undefined;
      if (b) return [b.x, b.y];
    }
    const p = new THREE.Vector3();
    if (!this.raycaster.ray.intersectPlane(this.groundPlane, p)) return null;
    const x = Math.floor(p.x), y = Math.floor(p.z);
    return this.g.inMap(x, y) ? [x, y] : null;
  }

  /** Bodenpunkt (für Kamerasteuerung) */
  groundPoint(clientX: number, clientY: number): THREE.Vector3 | null {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(ndc, this.camera);
    const p = new THREE.Vector3();
    return this.raycaster.ray.intersectPlane(this.panPlane, p) ? p : null;
  }

  /** Schiff unter dem Finger */
  pickShip(clientX: number, clientY: number) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(ndc, this.camera);
    return this.ships.pick(this.raycaster);
  }

  /**
   * Soldat unter dem Finger: nächster in 0,9 Feldern – weit herausgezoomt mindestens in Fingerbreite
   * (24 Bildpunkte), damit man die kleinen Soldaten bzw. ihre Marken sicher trifft.
   */
  pickUnit(clientX: number, clientY: number): Unit | undefined {
    const p = this.groundPoint(clientX, clientY);
    return p ? this.units.pick(p.x, p.z, tapRadius(0.9, this.pxPerTile(p))) : undefined;
  }

  /** Wie viele Bildpunkte (CSS) ein Feld an diesem Bodenpunkt auf dem Bildschirm misst */
  pxPerTile(p: THREE.Vector3): number {
    const el = this.renderer.domElement, w = el.clientWidth || el.width, h = el.clientHeight || el.height;
    this.camera.updateMatrixWorld();
    const a = p.clone().project(this.camera), b = new THREE.Vector3(p.x + 1, p.y, p.z).project(this.camera);
    const c = new THREE.Vector3(p.x, p.y, p.z + 1).project(this.camera);
    const dx = (b.x - a.x) * w / 2, dy = (b.y - a.y) * h / 2, ex = (c.x - a.x) * w / 2, ey = (c.y - a.y) * h / 2;
    return Math.max(Math.hypot(dx, dy), Math.hypot(ex, ey), 1e-3);
  }

  /** Soldat gefallen */
  onUnitDied(u: Unit) { this.units.die(u); }

  /** Lebensbalken, Feuer und Rauch für Beschädigtes */
  private damage(dt: number) {
    const g = this.g, fx = this.fx, bars = fx.bars;
    bars.begin();
    for (const s of this.units.shown) {
      const max = UNITS[s.u.type]?.hp ?? 20;
      if (s.u.hp < max) bars.bar(s.x, s.top + 0.08, s.z, s.u.hp / max);
    }
    for (const s of this.ships.shown) {
      if (s.frac < 1) bars.bar(s.x, 0.08 + 1.35 * s.scale, s.z, s.frac);
      if (s.frac < 0.5) fx.burn('s' + s.s.id, s.x, 0.35, s.z, 1 - s.frac * 2, dt, 0.25);
    }
    const charNow = new Set<number>();
    for (const b of g.buildings) {
      if (b.hp === undefined) continue;
      const v = this.views.get(b.id);
      if (!v || !v.mesh.visible) continue;
      const frac = b.hp / g.maxHp(b);
      if (frac >= 1) continue;
      const p = v.mesh.position, s = BUILDINGS[b.type].size;
      bars.bar(p.x, p.y + v.top + 0.25, p.z, frac);
      // (S3) laufender Brand (events.ts): Feuerzungen auf dem Dach und eine dunkle Rauchsäule gleich vom Ausbruch an,
      // beim Löschen kleiner; Dach und Wände sind angekohlt, bis das Haus ausgebessert ist
      const fire = fireStrength(g, b);
      // (die Flammen sitzen knapp über dem First: Bildpunkt-Teilchen werden als Ganzes gegen die Tiefe geprüft – läge
      // ihre Mitte im Dach, verschwänden sie von oben gesehen ganz)
      if (fire > 0) fx.burn('b' + b.id, p.x, p.y + v.top * 0.9 + 0.22, p.z, fire, dt, s * 0.3, v.top * 0.22);
      else if (frac < 0.75) fx.burn('b' + b.id, p.x, p.y + v.top * 0.9 + 0.25, p.z, frac < 0.5 ? 1 - frac * 2 : 0.1, dt, s * 0.3);
      if (fire > 0 || frac < 0.6) { charNow.add(b.id); this.char(b.id, v.mesh, true); }
    }
    for (const [id, mesh] of this.charred) if (!charNow.has(id)) this.char(id, mesh, false);
    bars.end();
  }

  /** angekohlte Gebäude: Gebäude-Id → gezeigtes Modell (dessen Stoffe gerade dunkel getauscht sind) */
  private charred = new Map<number, THREE.Object3D>();
  /** je Stoff eine angekohlte Fassung (einmal angelegt, von allen brennenden Gebäuden geteilt) */
  private charMats = new WeakMap<THREE.Material, THREE.Material>();

  /** Gebäude angekohlt zeigen (dunkle, rußige Stoffe) bzw. wieder normal */
  private char(id: number, mesh: THREE.Object3D, on: boolean) {
    const old = this.charred.get(id);
    if (on && old === mesh) return;
    if (old && old !== mesh) this.swapChar(old, false);
    if (on) { this.swapChar(mesh, true); this.charred.set(id, mesh); }
    else { this.swapChar(mesh, false); this.charred.delete(id); }
  }

  private swapChar(root: THREE.Object3D, on: boolean) {
    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      if (on) {
        if (m.userData.unchar) return;
        m.userData.unchar = m.material;
        m.material = Array.isArray(m.material) ? m.material.map((x) => this.charOf(x)) : this.charOf(m.material);
      } else if (m.userData.unchar) {
        m.material = m.userData.unchar as THREE.Material | THREE.Material[];
        delete m.userData.unchar;
      }
    });
  }

  private charOf(mat: THREE.Material): THREE.Material {
    let c = this.charMats.get(mat);
    if (!c) {
      c = mat.clone();
      // clone() übernimmt die Shader-Ergänzungen nicht (z. B. weiche Schattierung der Code-Modelle)
      c.onBeforeCompile = mat.onBeforeCompile;
      c.customProgramCacheKey = mat.customProgramCacheKey;
      const sm = c as THREE.MeshStandardMaterial;
      // Ruß: deutlich dunkler und ins Braun-Schwarze, matt
      if (sm.color) sm.color.multiplyScalar(0.55).lerp(new THREE.Color(0x2a211a), 0.25);
      if (sm.roughness !== undefined) sm.roughness = 1;
      this.charMats.set(mat, c);
    }
    return c;
  }

  private growT = 0;
  private lastT = 0;
  private lifeT = 0;

  frame(t: number, gameDt: number) {
    const dt = Math.min(0.1, Math.max(0, t - this.lastT));
    this.lastT = t;
    // Ruhe-Uhr (cloth.ts): läuft beim Spielen mit der echten Zeit, steht in Pause/Menü still. Nach ihr laufen
    // Wasser, Wind in Bäumen und Gras, Fahnen, Schiffe, Pfeil, fallende Bäume und Funken/Feuer – in der Pause
    // steht so das ganze Bild still (wie das Spiel) statt bei wenigen Bildern je Sekunde zu ruckeln.
    // Ausnahme: Wird in der Pause gebaut, laufen Staub und fallende Bäume mit dem Aufbau mit (dann wird ohnehin
    // jedes Bild gezeichnet).
    const c0 = calmClock.value;
    tickCalm(t);
    const cdt = this.anims.busy ? dt : calmClock.value - c0;
    this.flushChanges();
    this.animateFalling(cdt);
    this.growT += dt;
    if (this.growT > 1.5) { this.growT = 0; this.veg.updateGrowth(); }
    this.figuren.beginn(gameDt, dt);
    this.ships.update(t);
    this.carts.update(t);
    const cam = this.cam;
    cam.x = this.rig.tx; cam.z = this.rig.tz; cam.dist = this.rig.dist;
    cam.kamera = this.camera; cam.sparsam = this.quality.mode === 'sparsam';
    // Tiere und Arbeiter laufen nach der Spieluhr (stehen in der Pause still)
    this.lifeT += gameDt;
    this.life.update(this.lifeT, cam);
    this.units.update(t, cam);
    this.damage(cdt);
    const vh = this.renderer.domElement.clientHeight || 400;
    this.fx.update(cdt, vh);
    this.marks.update(calmClock.value);
    this.anims.update(dt);
    // Rauch: läuft in echter Zeit, steht aber in der Pause still (wie das ganze Spiel)
    const sdt = gameDt > 0 ? dt : 0;
    this.emitSmoke(sdt);
    this.smoke.update(sdt, vh);
    for (const l of this.layers) l.update(t, gameDt, cam);
    this.waterUniforms.uTime.value = calmClock.value;
    windTime.value = calmClock.value;
    this.spinParts(gameDt);
    this.updateCamera();
    this.figuren.ende(this.camera);
    this.updateSigns(dt);
    this.updateSelMarks(t);
    this.roadHandles.update(this.camera, vh);
    if (this.preparing) return; // Grafik-Programme werden noch vorbereitet: altes Bild bleibt stehen
    // Pflanzen: je nach Entfernung volle Dichte, halbe Dichte oder einfache Formen; Schatten nur nah
    this.veg.update(this.camera.position, this.rig.tx, this.rig.tz, this.rig.dist);
    this.renderer.render(this.scene, this.camera);
    this.seenTexFresh = false;
    const r = this.rig, d = this.drawn, el = this.renderer.domElement;
    d.tx = r.tx; d.tz = r.tz; d.dist = r.dist; d.yaw = r.yaw; d.w = el.width; d.h = el.height;
    d.ship = this.ships.selected; d.units = this.units.selected.size;
    this.dirty = false;
  }
}

/** Felder, in denen sich cur von old unterscheidet, in out sammeln (doppelte über mark vermeiden); vergleicht je vier Felder auf einmal */
function diffTiles(cur: Uint8Array | Int32Array, old: Uint8Array | Int32Array, out: number[], mark: Uint8Array) {
  const n = cur.length;
  if (cur instanceof Uint8Array && old instanceof Uint8Array && n % 4 === 0 && cur.byteOffset % 4 === 0 && old.byteOffset % 4 === 0) {
    const a = new Uint32Array(cur.buffer, cur.byteOffset, n >> 2), b = new Uint32Array(old.buffer, old.byteOffset, n >> 2);
    for (let w = 0; w < a.length; w++) {
      if (a[w] === b[w]) continue;
      for (let i = w * 4; i < w * 4 + 4; i++) if (cur[i] !== old[i] && !mark[i]) { mark[i] = 1; out.push(i); }
    }
    return;
  }
  for (let i = 0; i < n; i++) if (cur[i] !== old[i] && !mark[i]) { mark[i] = 1; out.push(i); }
}
