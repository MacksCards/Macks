// Lädt die von Meshy erzeugten 3D-Modelle (public/models/*.glb, Liste in manifest.json).
// Gibt es zu einem Gebäude kein Modell, zeigt das Spiel seine Form aus Code. Gibt es eines und es lädt noch,
// sieht man NIE die Form aus Code, sondern eine Baustelle bzw. nur den Grundriss (waiting(), siehe scene.ts).
// Der Lader (ca. 65 KB) kommt nur ins Spiel, wenn beim Bauen der Datei Modelle in manifest.json stehen
// (__MODELLE__ setzt vite.config.ts).
//
// Sparsam fürs iPhone: Beim Start wird nur die Liste (manifest.json) gelesen, danach zuerst, was gerade zu sehen
// ist, dann das Kontor und die ersten Gebäude (preload). Alles andere kommt, wenn das Spiel es zum ersten Mal
// braucht. Jede Datei wird nur einmal geladen; alle Kopien teilen sich Form und Oberflächenbilder im Grafikspeicher.
// Klappt das Laden nicht (Funkloch), versucht es das Spiel still erneut. Erst nach mehreren Fehlschlägen erscheint
// die Form aus Code – und auch dann wird in größeren Abständen weiter versucht.
import * as THREE from 'three';
import { BuildingId } from '../data';
import type { FigurDatei, FigurMeta } from './figuren';

declare const __MODELLE__: boolean;
declare const __MODELLLISTE__: string[];

type Loader = {
  loadAsync(url: string): Promise<FigurDatei>;
  parseAsync(data: ArrayBuffer, path: string): Promise<FigurDatei>;
};

/** Lader nur einbauen, wenn es beim Bauen Modelle gab (sonst entfernt das Bauwerkzeug diesen Teil ganz) */
// (typeof-Prüfung: in Tests ohne Bauwerkzeug ist __MODELLE__ nicht gesetzt)
const loadLoader = typeof __MODELLE__ !== 'undefined' && __MODELLE__
  ? async (): Promise<Loader> => {
    const [{ GLTFLoader }, { MeshoptDecoder }] = await Promise.all([import('three/examples/jsm/loaders/GLTFLoader.js'), import('three/examples/jsm/libs/meshopt_decoder.module.js')]);
    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(MeshoptDecoder);
    return loader;
  }
  : null;

interface Entry {
  file: string; art: string; building?: BuildingId; tier?: number; size?: number;
  /** Drehung in Grad, damit die Vorderseite (+z) dorthin zeigt, wo das Spiel sie erwartet (Werft: Helling zum Wasser) */
  yaw?: number;
  /** Mühle: Mitte der Flügel (Nabe) in Modell-Koordinaten und Flügellänge – dort drehen sich Code-Flügel */
  nabe?: [number, number, number]; fluegel?: number;
  /** Spitze des Fahnenmasts im Modell (Modell-Koordinaten): dort hängt die Fahne in Besitzerfarbe, ohne eigenen Mast */
  fahne?: [number, number, number];
  /** Schornstein-Öffnungen im Modell (Modell-Koordinaten): dort steigt Rauch auf (geprüft an Bildern, siehe docs/GRAFIK.md) */
  rauch?: [number, number, number][];
  /** nur dieser benannte Teil der Datei (mehrere Modelle in einer Datei mit gemeinsamen Bildern, z. B. dorf.glb, nest.glb) */
  knoten?: string;
  /** Oberflächenbilder aus einer eigenen, von mehreren Gebäuden geteilten Datei (die Gebäude-Datei enthält nur die Form) */
  stoff?: string;
  /** Modell ist schon in Feldern gemessen, steht mittig und auf y = 0: nicht strecken, nicht verschieben, nicht auf Bruchstücke prüfen */
  mass?: boolean;
  /** höchstens so hoch (in Feldern); sonst gilt MAX_HEIGHT je Grundfläche */
  hoehe?: number;
  /** bei art „figur“ (Menschen, Tiere): Angaben aus der JSON-Datei des Modells (Bewegungen, Teile, Farben) */
  meta?: FigurMeta;
}

/** Was nach einem Ladevorgang neu da ist (damit nur diese Gebäude/Schiffe neu aufgebaut werden) */
export interface Loaded { buildings: Set<BuildingId>; others: Set<string> }

/** Mindest-Verhältnisse des Hüllquaders: flachere/dünnere Modelle sind meist nur Bruchstücke */
const MIN_DEPTH = 0.35, MIN_HEIGHT = 0.3;
/**
 * Höchste sinnvolle Höhe je Grundfläche (in Feldern). Schlanke Modelle (Turm auf 1×1) würden sonst
 * auf volle Breite gezogen und ragten weit über das Kontor. Das Modell wird dann gleichmäßig kleiner
 * (nie gestaucht) und steht etwas schmaler auf seinem Feld.
 * Heute betrifft das nur den Holzturm (2,8 → 1,5); Kirche (3,1 bei 3×3) und Erzschmelze (2,6 bei 2×2) bleiben.
 */
const MAX_HEIGHT: Record<number, number> = { 1: 1.5, 2: 2.8, 3: 3.6 };

/** Wartezeiten (Sekunden) vor dem nächsten Versuch (die letzte wiederholt sich). Nach VERSUCHE Fehlschlägen macht ein Modell den
 *  anderen Platz; die Baustelle bleibt stehen, bis es da ist (Regel 19: nie das alte Klötzchen-Gebäude). Die Form aus Code kommt nur,
 *  wenn es die Datei wirklich nicht gibt (404, oder Seite ohne Server geöffnet). */
const PAUSEN = [0.7, 2, 5, 15, 30], VERSUCHE = 4;
/** so lange (ms) darf eine Datei höchstens brauchen, sonst gilt der Versuch als Fehlschlag */
const GEDULD = 60000;
/** so viele Modelle laden höchstens zugleich (auf Vorrat weniger: das Kontor soll zuerst fertig sein) */
const ZUGLEICH = 5, ZUGLEICH_VORRAT = 2;
/** Diese Modelle holt das Spiel gleich beim Start, in dieser Reihenfolge (nach denen, die schon zu sehen sind) */
const ZUERST = ['schiff-handel', 'kontor:0', 'haus:0', 'holzfaeller:0', 'fischer:0'];

const warte = (s: number) => new Promise<void>((r) => setTimeout(r, s * 1000));
/** warten – aber sofort weiter, sobald das Netz wieder da ist */
const warteAufNetz = (s: number) => new Promise<void>((r) => {
  const fertig = () => { clearTimeout(t); removeEventListener('online', fertig); r(); };
  const t = setTimeout(fertig, s * 1000);
  addEventListener('online', fertig);
});
/** Gibt es die Datei wirklich nicht (statt: gerade kein Netz)? */
const gibtsNicht = (err: unknown) => location.protocol === 'file:' || /\b(404|410)\b/.test(String((err as Error)?.message ?? err));

export class ModelLibrary {
  private base = 'models/';
  /** Einträge aus manifest.json: „gebäude:stufe“ bzw. Name (Schiffe usw.) */
  private entries = new Map<string, Entry>();
  /** fertige Modelle; false = unbrauchbar (Code-Modell bleibt) */
  private ready = new Map<string, THREE.Object3D | false>();
  /** Modelle, die geholt werden sollen (Wert 0 = wird jetzt gebraucht, 1 = auf Vorrat), und die gerade laden */
  private wanted = new Map<string, 0 | 1>();
  private running = new Set<string>();
  /** mehrmals nicht geladen: hält die anderen nicht mehr auf (im Hintergrund wird weiter versucht) */
  private failed = new Set<string>();
  /** Dateien, die es auf dem Server nicht gibt (dann die Form aus Code) */
  private fehlt = new Set<string>();
  /** Namen aller Modelle dieser Spieldatei – bekannt, bevor die Liste geladen ist; null = Liste ist da (oder fehlt endgültig) */
  private expected: Set<string> | null = loadLoader ? new Set(__MODELLLISTE__) : null;
  /** jede Datei nur einmal laden (mehrere Gebäude können dieselbe Datei nutzen) */
  private files = new Map<string, Promise<THREE.Object3D | null>>();
  private loader: Promise<Loader> | null = null;
  private batch: Loaded | null = null;
  onLoaded: (what: Loaded) => void = () => {};
  /** Liste der Figuren mit Skelett (Name ohne „figur-“) – gezeichnet werden sie in figuren.ts */
  /** Liste (vorerst) nicht zu bekommen: Leute und Tiere in ihrer einfachen Form zeigen */
  ohneFiguren: () => void = () => {};
  onFiguren: (liste: Map<string, { file: string; meta?: FigurMeta }>) => void = () => {};

  /** Nur die Liste lesen – die Modelle selbst kommen erst, wenn sie gebraucht werden */
  async load(base = 'models/') {
    this.base = base;
    let manifest: Record<string, Entry> | null = null, weg = false;
    // ohne Modelle in dieser Spieldatei genügt ein Versuch, sonst still wiederholen
    for (let i = 0; !manifest; i++) {
      try {
        const res = await fetch(base + 'manifest.json');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const m = await res.json();
        if (m && typeof m === 'object') manifest = m;
      } catch (err) { weg = gibtsNicht(err); /* gleich noch einmal */ }
      if (manifest) break;
      if (!loadLoader) { this.giveUpList(); return; }
      // kein Netz: Leute und Tiere vorerst einfach, Gebäude bleiben Baustellen; gar keine Liste auf dem Server: Form aus Code
      if (i + 1 >= VERSUCHE) { if (weg) this.giveUpList(); else this.ohneFiguren(); }
      await warteAufNetz(PAUSEN[Math.min(i, PAUSEN.length - 1)]);
    }
    if (!Object.keys(manifest).length) { this.giveUpList(); return; }
    if (!loadLoader) { console.warn('Modelle vorhanden, aber diese Datei wurde ohne Modell-Lader gebaut (npm run build neu ausführen).'); return; }
    const what: Loaded = { buildings: new Set(), others: new Set() };
    const figuren = new Map<string, Entry>();
    for (const [id, e] of Object.entries(manifest)) {
      if (!e?.file) continue;
      if (e.art === 'figur') { figuren.set(id.replace(/^figur-/, ''), e); continue; }
      if (e.building && e.size) { this.entries.set(`${e.building}:${e.tier ?? 0}`, e); what.buildings.add(e.building); } else { this.entries.set(id, e); what.others.add(id); }
    }
    this.expected = null;
    // Liste ist da: Gebäude und Schiffe einmal fragen lassen (das stößt das Laden der gebrauchten Modelle an)
    if (this.entries.size) this.onLoaded(what);
    if (figuren.size) this.onFiguren(figuren); else this.ohneFiguren();
    this.preloadFirst();
  }

  /** Es gibt keine Liste: alle Gebäude in ihrer Form aus Code zeigen */
  private giveUpList() {
    this.ohneFiguren();
    if (!this.expected) return;
    const what: Loaded = { buildings: new Set(), others: new Set() };
    for (const k of this.expected) if (k.includes(':')) what.buildings.add(k.split(':')[0] as BuildingId); else what.others.add(k);
    this.expected = null;
    this.onLoaded(what);
  }

  /** Die ersten wichtigen Modelle auf Vorrat holen */
  private preloadFirst() { for (const k of ZUERST) this.request(k, 1); }

  /** Modell auf Vorrat holen (drängt sich nicht vor die Modelle, die gerade zu sehen sind) */
  preload(type: BuildingId, tier = 0) { this.request(`${type}:${tier}`, 1); }

  /**
   * Kommt für dieses Gebäude noch ein echtes Modell? Dann zeigt das Spiel so lange eine Baustelle bzw. den Grundriss.
   * false = es ist schon da oder es gibt keines.
   */
  waiting(type: BuildingId, tier = 0): boolean {
    let soon = false;
    for (let t = tier; t >= 0; t--) {
      const key = `${type}:${t}`;
      if (this.ready.get(key)) return false;
      if (this.comes(key)) soon = true;
    }
    return soon;
  }

  /** wie waiting(), für Schiffe */
  waitingOther(id: string): boolean { return !this.ready.get(id) && this.comes(id); }

  private comes(key: string): boolean {
    if (this.expected) return this.expected.has(key);
    const e = this.entries.get(key);
    return !!e && this.ready.get(key) === undefined && !(this.failed.has(key) && (this.fehlt.has(e.file) || (!!e.stoff && this.fehlt.has(e.stoff))));
  }

  /**
   * Welches Modell building() jetzt liefern würde (Schlüssel „gebäude:stufe“, null = keines: dann entscheidet
   * waiting(), ob eine Baustelle oder die Form aus Code zu sehen ist).
   * Stößt das Laden des fehlenden Modells an. Solange eine höhere Stufe noch lädt, bleibt die nächstniedrige
   * fertige Stufe sichtbar (beim Aufstieg steht das alte Haus, bis das neue da ist).
   */
  shownKey(type: BuildingId, tier = 0): string | null {
    let asked = false;
    for (let t = tier; t >= 0; t--) {
      const key = `${type}:${t}`;
      if (!this.entries.has(key)) continue;
      const m = this.ready.get(key);
      if (m === false) continue; // unbrauchbar: nächstniedrige Stufe versuchen
      if (m) return key;
      // nur die gewünschte Stufe holen – die darunter erst, wenn sie sich nicht laden lässt
      if (!asked) this.request(key);
      if (!this.failed.has(key)) asked = true;
    }
    return null;
  }

  /** Kopie des Gebäudemodells (höchste fertige Stufe ≤ tier) oder null (dann Code-Modell) */
  building(type: BuildingId, tier = 0): THREE.Object3D | null {
    const key = this.shownKey(type, tier);
    const m = key ? this.ready.get(key) : null;
    return m ? m.clone(true) : null;
  }

  /**
   * Grafikspeicher freigeben (bei „Neues Spiel“): Gebäudemodelle, die im neuen Spiel nicht gebraucht werden
   * (Gebäudearten nicht in keep), werden losgelassen und bei Bedarf einfach neu geladen.
   * Schiffsmodelle bleiben (jedes Spiel beginnt mit einem Schiff).
   * Vorher müssen alle Gebäude des alten Spiels aus der Szene genommen sein.
   */
  release(keep: Set<BuildingId>) {
    const keepFiles = new Set<string>();
    for (const [key, e] of this.entries) if (!e.building || keep.has(e.building) || this.wanted.has(key) || ZUERST.includes(key)) { keepFiles.add(e.file); if (e.stoff) keepFiles.add(e.stoff); }
    for (const [key, e] of this.entries) {
      if (keepFiles.has(e.file)) continue;
      const m = this.ready.get(key);
      if (m) disposeModel(m);
      this.ready.delete(key);
    }
    for (const [file, p] of this.files) {
      if (keepFiles.has(file)) continue;
      this.files.delete(file);
      void p.then((raw) => { if (raw) disposeModel(raw, true); });
    }
  }

  other(id: string): THREE.Object3D | null {
    if (!this.entries.has(id)) return null;
    const m = this.ready.get(id);
    if (m) return m.clone(true);
    if (m === undefined) this.request(id);
    return null;
  }

  /** Wie viele Modelle schon geladen sind (für Tests und Messungen) */
  stats() {
    return { listed: this.entries.size, loaded: [...this.ready.values()].filter(Boolean).length, files: this.files.size };
  }

  private request(key: string, prio: 0 | 1 = 0) {
    if (!this.entries.has(key) || this.ready.has(key)) return;
    const w = this.wanted.get(key);
    if (w !== undefined && w <= prio) return;
    this.wanted.set(key, prio);
    this.pump();
  }

  /** Nächste Modelle holen: erst was gerade gebraucht wird, dann der Vorrat (jeweils in der Reihenfolge der Bitten) */
  private pump() {
    for (const prio of [0, 1]) for (const [key, p] of this.wanted) {
      if (this.running.size >= (prio ? ZUGLEICH_VORRAT : ZUGLEICH)) return;
      if (p !== prio || this.running.has(key) || this.failed.has(key)) continue;
      this.running.add(key);
      void this.fetchModel(key);
    }
  }

  private async fetchModel(key: string) {
    const e = this.entries.get(key)!;
    let datei: THREE.Object3D | null = null, stoff: THREE.Object3D | null = null;
    for (let i = 0; ; i++) {
      [datei, stoff] = await Promise.all([this.file(e.file), e.stoff ? this.file(e.stoff) : null]);
      if (datei && (stoff || !e.stoff)) break;
      if (i + 1 >= VERSUCHE && !this.failed.has(key)) {
        // mehrmals nicht geklappt: Platz für andere machen, in Ruhe weiter versuchen (Baustelle bleibt, siehe comes)
        this.failed.add(key);
        this.running.delete(key);
        this.tell(key);
        this.pump();
      }
      await warteAufNetz(PAUSEN[Math.min(i, PAUSEN.length - 1)]);
    }
    let raw = e.knoten ? knoten(datei, e.knoten) : datei;
    if (raw && e.stoff && !(stoff && beziehen(raw, stoff))) raw = null; // ohne Oberflächen lieber das Code-Modell
    let model: THREE.Object3D | false = false;
    if (raw) {
      if (e.building && e.size) {
        if (e.mass || plausible(raw, key)) model = fitToFootprint(raw.clone(true), e);
      } else model = raw.clone(true);
    }
    this.ready.set(key, model);
    this.wanted.delete(key);
    this.running.delete(key);
    this.failed.delete(key);
    this.tell(key);
    this.pump();
  }

  /** Dem Spiel melden, dass sich bei diesem Modell etwas geändert hat (geladen oder aufgegeben) */
  private tell(key: string) {
    const e = this.entries.get(key)!;
    // mehrere fertige Modelle kurz sammeln und gemeinsam melden
    if (!this.batch) {
      this.batch = { buildings: new Set(), others: new Set() };
      setTimeout(() => { const b = this.batch!; this.batch = null; this.onLoaded(b); }, 30);
    }
    if (e.building && e.size) this.batch.buildings.add(e.building); else this.batch.others.add(key);
  }

  private async lies(name: string): Promise<FigurDatei> {
    if (!this.loader) this.loader = loadLoader!();
    const loader = await this.loader;
    // Vorschau-Seite auf claude.ai liefert keine .glb-Dateien aus: dort liegen die Modelle als Text (base64, *.glb.txt)
    const laden = async () => name.endsWith('.txt') ? loader.parseAsync(await base64File(this.base + name), '') : loader.loadAsync(this.base + name);
    return Promise.race([laden(), warte(GEDULD / 1000).then(() => { throw new Error('dauert zu lange'); })]);
  }

  /** Datei einer Figur mit Skelett samt Bewegungen laden (figuren.ts merkt sich das Ergebnis selbst) */
  async figur(name: string): Promise<FigurDatei | null> {
    try { return await this.lies(name); } catch (err) { console.warn('Figur konnte nicht geladen werden:', name, err); return null; }
  }

  private file(name: string): Promise<THREE.Object3D | null> {
    let p = this.files.get(name);
    if (!p) {
      p = (async () => {
        try {
          const gltf = await this.lies(name);
          gltf.scene.traverse((o) => {
            const m = o as THREE.Mesh;
            if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; }
          });
          return gltf.scene;
        } catch (err) {
          console.warn('Modell konnte nicht geladen werden (nächster Versuch folgt):', name, err);
          this.files.delete(name); // beim nächsten Versuch wirklich neu laden
          if (gibtsNicht(err)) this.fehlt.add(name); else this.fehlt.delete(name);
          return null;
        }
      })();
      this.files.set(name, p);
    }
    return p;
  }
}

/** Ein benannter Teil einer Datei, eigenständig verpackt (seine Lage im Modell bleibt) */
function knoten(datei: THREE.Object3D, name: string): THREE.Object3D | null {
  const o = datei.getObjectByName(name);
  if (!o) { console.warn('Modellteil fehlt:', name); return null; }
  return new THREE.Group().add(o.clone(true));
}

/** Gebäude, das nur aus Form besteht, mit den geteilten Oberflächenbildern beziehen (ein Satz Bilder für alle) */
function beziehen(form: THREE.Object3D, stoff: THREE.Object3D): boolean {
  let mat: THREE.MeshStandardMaterial | null = null;
  stoff.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) mat = m.material as THREE.MeshStandardMaterial; });
  if (!mat) return false;
  const neu: THREE.MeshStandardMaterial = mat;
  neu.userData.geteilt = true;
  if (neu.map) neu.map.anisotropy = 4; // schräg gesehene Dächer und Pflaster bleiben scharf
  form.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || m.material === neu) return;
    (m.material as THREE.Material).dispose();
    m.material = neu;
  });
  return true;
}

/** Liest eine Textdatei mit base64-Inhalt und gibt die Bytes zurück */
async function base64File(url: string): Promise<ArrayBuffer> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const bin = atob((await res.text()).trim());
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out.buffer;
}

/** Zu flache oder zu dünne Modelle (Hüllquader) sind meist nur Bruchstücke: nicht verwenden */
function plausible(obj: THREE.Object3D, key: string): boolean {
  const dim = new THREE.Box3().setFromObject(obj).getSize(new THREE.Vector3());
  const w = Math.max(dim.x, dim.z, 0.001), d = Math.min(dim.x, dim.z);
  if (d / w < MIN_DEPTH || dim.y / w < MIN_HEIGHT) {
    console.warn(`Modell ${key} sieht unvollständig aus (Tiefe/Breite ${(d / w).toFixed(2)}, Höhe/Breite ${(dim.y / w).toFixed(2)}) – das Code-Modell bleibt.`);
    return false;
  }
  return true;
}

/**
 * Modell so skalieren, dass es mittig auf die Grundfläche passt und auf dem Boden steht.
 * Merkt sich die höchste Stelle (userData.peak, für die Fahne in Besitzerfarbe).
 */
function fitToFootprint(obj: THREE.Object3D, e: Entry): THREE.Object3D {
  const size = e.size ?? 1;
  obj.rotation.y = ((e.yaw ?? 0) * Math.PI) / 180;
  obj.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(obj);
  const dim = box.getSize(new THREE.Vector3());
  // auf die Grundfläche passen, aber nicht höher als sinnvoll (gleichmäßig verkleinern, nie stauchen)
  const maxH = e.hoehe ?? MAX_HEIGHT[size] ?? size * 1.2;
  const s = e.mass ? 1 : Math.min((size * 0.96) / Math.max(dim.x, dim.z, 0.001), maxH / Math.max(box.max.y - (e.knoten ? 0 : box.min.y), 0.001));
  // eigene Modelle in einer gemeinsamen Datei: y = 0 ist der Boden, Pfähle und Steine reichen tiefer (Hang, Ufer)
  const unten = e.knoten || e.mass ? 0 : box.min.y;
  const wrap = new THREE.Group();
  obj.scale.multiplyScalar(s);
  const c = box.getCenter(new THREE.Vector3());
  if (!e.mass) obj.position.set(-c.x * s, -unten * s, -c.z * s);
  wrap.add(obj);
  wrap.updateMatrixWorld(true);
  wrap.userData.peak = highestPoint(wrap);
  wrap.userData.height = (box.max.y - unten) * s;
  if (e.nabe) {
    wrap.userData.hub = new THREE.Vector3(...e.nabe).applyMatrix4(obj.matrix).toArray();
    wrap.userData.hubR = (e.fluegel ?? 0.9) * s;
  }
  if (e.fahne) wrap.userData.flagAt = new THREE.Vector3(...e.fahne).applyMatrix4(obj.matrix).toArray();
  if (e.rauch?.length) wrap.userData.smokeAt = e.rauch.map((p) => new THREE.Vector3(...p).applyMatrix4(obj.matrix).toArray());
  return wrap;
}

/** Form, Oberflächen und Bilder eines geladenen Modells im Grafikspeicher freigeben (geteilte Oberflächen nur mit auchGeteilte) */
function disposeModel(root: THREE.Object3D, auchGeteilte = false) {
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    m.geometry.dispose();
    for (const mat of Array.isArray(m.material) ? m.material : [m.material]) {
      if (mat.userData.geteilt && !auchGeteilte) continue;
      for (const v of Object.values(mat)) if (v instanceof THREE.Texture) v.dispose();
      mat.dispose();
    }
  });
}

/** höchster Punkt des Modells (x, y, z in der Grundfläche) */
function highestPoint(root: THREE.Object3D): [number, number, number] {
  const best = new THREE.Vector3(0, -Infinity, 0), v = new THREE.Vector3();
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    const pos = m.isMesh ? m.geometry.getAttribute('position') : null;
    if (!pos) return;
    // jeden Punkt prüfen (wenige zehntausend – geht schnell, nur einmal je Modell)
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld);
      if (v.y > best.y) best.copy(v);
    }
  });
  return best.y === -Infinity ? [0, 1, 0] : [best.x, best.y, best.z];
}
