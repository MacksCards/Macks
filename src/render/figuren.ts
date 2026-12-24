// Figuren mit Skelett: Menschen, Soldaten, Tiere – viele auf einmal und trotzdem flüssig.
//
// So geht es: Jede Art (z. B. „soldat“) ist EIN Netz und wird mit EINEM Zeichenaufruf für alle ihre Figuren gemalt (je einer
// für die nahe und die ferne Form). Die Stellung aller Knochen zu jedem Zeitpunkt jeder Bewegung wird beim Laden einmal
// ausgerechnet und als Zahlen in ein Bild geschrieben („Datenbild“: eine Zeile je Bewegungsbild, je Knochen drei Bildpunkte).
// Die Grafikkarte liest dort nach, wie jeder Punkt der Haut liegen muss. Je Figur braucht es deshalb nur 20 Zahlen: Ort,
// Drehung, Größe, zwei Zeilen im Datenbild (jetzige und vorige Bewegung) mit Mischung, sichtbare Teile und zwei Farben.
//
// Benutzung je gezeichnetem Bild:
//   ebene.beginn(spielDt, echtDt);
//   const f = ebene.figur('soldat', schluessel);      // null = Modell (noch) nicht da → alte Figur zeichnen
//   if (f) { f.ort(x, z, drehung).farbe(0xc03030); f.geht(); }        // oder f.tut('hacken', sekunden)
//   ebene.ende(kamera);
//
// Welche Art wo eingesetzt wird, steht in den Tabellen SOLDATEN, TIERE und BERUFE – dort trägt man neue Modelle ein.
import * as THREE from 'three';
import type { UnitType } from '../data';

// ---------- Zuordnung: wer wird womit gezeichnet? ----------

/** ein Modell, das an ein anderes gesetzt wird: an einen Knochen (Reiter auf dem Sattel) oder daneben (Geschütz) */
export interface Anbau { art: string; knochen?: string; versatz?: [number, number] }
/**
 * Soldaten. `art` = Hauptmodell (steht am Ort des Soldaten, spielt stehen/gehen/laufen/angreifen/fallen). `dazu` = weitere
 * Modelle: mit `knochen` sitzen sie auf dem Hauptmodell, mit `versatz` (rechts, vorn; in Feldern) stehen sie daneben.
 * Erst wenn alle Modelle einer Zeile geladen sind, wird umgestellt; bis dahin bleibt die alte Figur.
 */
export const SOLDATEN: Record<UnitType, { art: string; dazu?: Anbau[] }> = {
  infanterie: { art: 'soldat' },
  musketier: { art: 'musketier' },
  // der Reiter sitzt auf dem Pferd: Das Pferd läuft, der Reiter folgt dem Sattel
  reiter: { art: 'pferd', dazu: [{ art: 'reiter', knochen: 'sattel' }] },
  // das Geschütz steht neben dem Kanonier (wo genau, steht je Bewegung in dessen JSON-Datei unter „geschuetz“)
  kanonier: { art: 'kanonier', dazu: [{ art: 'kanone', versatz: [-0.18, 0.22] }] },
};
/** Bewegungen, die ein Schlag oder Schuss sind (die erste vorhandene gilt) */
export const ANGRIFF = ['angreifen', 'schiessen', 'laden_feuern'];
export const TIERE = { sheep: ['schaf'], pigs: ['schwein'], deer: ['hirsch', 'hirschkuh', 'hirschkuh'] } as const;
/** Berufe: Holzfäller, Jäger, Fischer (mit Boot), Karrenzieher (mit Karren) */
export const BERUFE = {
  baum: { art: 'arbeiter' }, wild: { art: 'jaeger' },
  fisch: { art: 'boot', dazu: { art: 'fischer', knochen: 'sitz' } as Anbau },
  karren: { art: 'karrenzieher', dazu: { art: 'karren', versatz: [0, -0.42] } as Anbau },
} as const;

/** Besonderheiten je Art (alles andere steht in der JSON-Datei des Modells) */
interface ArtWahl {
  /** Vierbeiner und Räder: neigt sich mit dem Hang (halbe Länge in Feldern) */
  hang?: number;
  /** wie schnell sich die Figur dreht (je Sekunde; größer = zackiger) */
  dreh?: number;
}
const ARTEN: Record<string, ArtWahl> = {
  schaf: { hang: 0.13, dreh: 5 }, schwein: { hang: 0.13, dreh: 5 }, hirsch: { hang: 0.2, dreh: 6 }, hirschkuh: { hang: 0.2, dreh: 6 },
  pferd: { hang: 0.25, dreh: 7 }, karren: { hang: 0.15 }, kanone: { hang: 0.15, dreh: 5 },
};
/** Fehlt eine Bewegung, wird die nächstliegende genommen (der Reihe nach) */
const ERSATZ: Record<string, string[]> = {
  gehen: ['ziehen', 'rollen', 'laufen', 'stehen'], stehen: ['schaukeln', 'rollen'], schaukeln: ['stehen'],
  laufen: ['gehen'], tragen: ['gehen'], ziehen: ['gehen'], rollen: ['gehen'], rollen_schwer: ['rollen'], rudern: ['stehen'], fischen: ['stehen'], hacken: ['angreifen', 'stehen'],
  schiessen: ['angreifen', 'stehen'], angreifen: ['schiessen', 'laden_feuern', 'stehen'], laden: ['stehen'], ruhen: ['liegen', 'stehen'], grasen: ['stehen'], rueckstoss: ['angreifen', 'stehen'], fallen: [],
};
/** Dauer des weichen Übergangs zwischen zwei Bewegungen (s) */
const BLENDE = 0.22;
/** Umschalten auf die ferne Form bei diesem Abstand zur Kamera (Felder); Spielraum, damit nichts hin und her springt */
const FERN_AB = 18, FERN_SPIEL = 0.6;

// ---------- Daten eines geladenen Modells ----------

export interface FigurMeta {
  id: string; hoehe?: number; massstab?: number; besitzerfarbe?: boolean;
  bewegungen?: { name: string; dauer: number; weg?: number; schleife?: boolean; treffer?: number; trefferpunkt?: [number, number, number]; unten_von?: number; unten_bis?: number }[];
  teile?: Record<string, string[]>;
  varianten?: { name: string; vlies: string; haut: string; haeufig: number }[];
  anker?: string[];
  /** Kanonier: Ort des Geschützes neben ihm je Bewegung (x, y, z im Maß des Modells) und welche Bewegung des Geschützes dazu passt */
  geschuetz?: Record<string, unknown> & { passend?: Record<string, string> };
  /** Karren: Ort des Ziehers vom Karren aus (x, y, z im Maß des Modells) */
  zieher?: { figur?: string; versatz: [number, number, number] };
  /** Karren: Zusatzteile, die Ladung sind (gezeigt wird eins davon) */
  ladung?: string[];
}
/** eine Bewegung: Zeilen im Datenbild (von, Anzahl der Zwischenräume), Dauer in s, Weg je Schleife in Feldern */
export interface Bewegung {
  name: string; zeile: number; schritte: number; dauer: number; weg: number; schleife: boolean; treffer: number;
  /** Ort des Treffers vor der Figur (rechts, hoch, vorn; in Feldern) */
  trefferpunkt?: [number, number, number];
  untenVon: number; untenBis: number;
  /** Zusatzteile, die bei dieser Bewegung zu sehen sind (ein Bit je Teil) */
  teile: number;
}
export interface FigurDatei { scene: THREE.Object3D; animations: THREE.AnimationClip[] }

/** Zahlen je Figur im Grafikspeicher: Ort + Größe, Drehung, Bewegung (Zeile, vorige Zeile, Mischung, Teile), Farbe 1, Farbe 2 */
const ZAHLEN = 20;

const VERTEX_KOPF = /* glsl */`
attribute vec4 skinIndex;
attribute vec4 skinWeight;
attribute vec4 iOrt;
attribute vec4 iDreh;
attribute vec4 iBew;
attribute vec4 iFarbe;
attribute vec4 iFarbe2;
#ifdef FIG_TEILE
attribute vec4 _teil;
#endif
uniform highp sampler2D uKnochen;
uniform vec2 uKnochenMass; // 1 / Breite, 1 / Höhe
varying vec3 vFarbe1;
varying vec3 vFarbe2;
void figZeile(float x, float w, float zeile, inout vec4 a, inout vec4 b, inout vec4 c) {
  float y = (zeile + 0.5) * uKnochenMass.y;
  a += w * texture2D(uKnochen, vec2((x + 0.5) * uKnochenMass.x, y));
  b += w * texture2D(uKnochen, vec2((x + 1.5) * uKnochenMass.x, y));
  c += w * texture2D(uKnochen, vec2((x + 2.5) * uKnochenMass.x, y));
}
/** Lage der Haut an diesem Punkt: drei Zeilen einer Matrix, gemischt aus bis zu vier Knochen und zwei Bewegungen */
void figHaut(out vec4 a, out vec4 b, out vec4 c) {
  a = vec4(0.0); b = vec4(0.0); c = vec4(0.0);
  for (int i = 0; i < 4; i++) {
    float w = skinWeight[i];
    if (w <= 0.0) continue;
    float x = skinIndex[i] * 3.0;
    figZeile(x, w * (1.0 - iBew.z), iBew.x, a, b, c);
    if (iBew.z > 0.0) figZeile(x, w * iBew.z, iBew.y, a, b, c);
  }
}
vec3 figDreh(vec3 v) { return v + 2.0 * cross(iDreh.xyz, cross(iDreh.xyz, v) + iDreh.w * v); }
`;
const VERTEX_ORT = /* glsl */`
vec4 fp = vec4(position, 1.0);
vec3 transformed = figDreh(vec3(dot(figA, fp), dot(figB, fp), dot(figC, fp)) * iOrt.w) + iOrt.xyz;
#ifdef FIG_TEILE
// ausgeblendete Teile (Axt, Last) auf einen Punkt zusammenfallen lassen
if (_teil.x > 0.5 && mod(floor(iBew.w / exp2(_teil.x - 1.0)), 2.0) < 0.5) transformed = iOrt.xyz;
#endif
`;

/** Material um die Knochenbewegung erweitern (dasselbe für das Bild und für den Schatten) */
function mitKnochen(mat: THREE.Material, knochen: { value: THREE.Texture | null }, mass: { value: THREE.Vector2 }, art: 'stoff' | 'besitzer' | 'fell' | 'schatten', teile: boolean) {
  const mit = mat as THREE.Material & { defines?: Record<string, unknown> };
  if (teile) mit.defines = { ...(mit.defines ?? {}), FIG_TEILE: '' };
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uKnochen = knochen;
    sh.uniforms.uKnochenMass = mass;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\n${VERTEX_KOPF}`);
    if (art === 'schatten') {
      sh.vertexShader = sh.vertexShader.replace('#include <begin_vertex>', `vec4 figA, figB, figC;\nfigHaut(figA, figB, figC);\n${VERTEX_ORT}`);
      return;
    }
    sh.vertexShader = sh.vertexShader
      .replace('#include <beginnormal_vertex>', `vec4 figA, figB, figC;
figHaut(figA, figB, figC);
vec3 objectNormal = figDreh(vec3(dot(figA.xyz, normal), dot(figB.xyz, normal), dot(figC.xyz, normal)));
#ifdef USE_TANGENT
vec3 objectTangent = figDreh(vec3(dot(figA.xyz, tangent.xyz), dot(figB.xyz, tangent.xyz), dot(figC.xyz, tangent.xyz)));
#endif
vFarbe1 = iFarbe.rgb; vFarbe2 = iFarbe2.rgb;`)
      .replace('#include <begin_vertex>', VERTEX_ORT);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vFarbe1;\nvarying vec3 vFarbe2;');
    if (art === 'besitzer') {
      // wie tools/modelle/besitzerfarbe.ts: Die Punktfarbe ist eine Maske – weiß = Stoff in Besitzerfarbe, schwarz = wie gebacken
      sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>', 'diffuseColor.rgb *= mix(vec3(1.0), vFarbe1, vColor.r);');
    } else if (art === 'fell') {
      // wie tools/modelle/schaf/schaffarben.ts: Vlies (vierter Wert 1,0) und Haut (0,6) je in eigener Farbe; Wolle streut Licht:
      // Schatten auf dem Tier weicher und im Schatten warm. Dort steht, warum.
      const licht = THREE.ShaderChunk.lights_fragment_begin.replace(
        /(directLight\.color \*= \( directLight\.visible && receiveShadow \) \? )(getShadow\([^;]*\))( : 1\.0;)/g, '$1mix( 0.5, 1.0, $2 )$3');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <lights_fragment_begin>', licht)
        .replace('#include <aomap_fragment>', `#include <aomap_fragment>
reflectedLight.indirectDiffuse *= mix(vec3(1.0), vec3(1.34, 1.19, 0.97), smoothstep(0.7, 0.9, vColor.a));`)
        .replace('#include <color_fragment>', `{
  vec3 ton = mix(vFarbe2, vFarbe1, smoothstep(0.7, 0.9, vColor.a)) * vColor.rgb;
  #ifdef USE_ROUGHNESSMAP
  ton = mix(vec3(1.0), ton, smoothstep(0.2, 0.45, texture2D(roughnessMap, vRoughnessMapUv).g));
  #endif
  diffuseColor.rgb *= ton;
}`);
    }
  };
  mat.customProgramCacheKey = () => `figur-${art}${teile ? '-teile' : ''}-v1`;
}

/** eine Gruppe gleicher Figuren (nahe oder ferne Form): ein Netz, ein Zeichenaufruf */
class Schar {
  mesh: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.Material>;
  n = 0;
  /** Zahl der Figuren im Schatten (auch die der anderen Form) */
  private werfer = 0;
  private buf!: THREE.InstancedInterleavedBuffer;
  daten!: Float32Array;

  constructor(quelle: THREE.BufferGeometry, mat: THREE.Material, schatten: THREE.Material, platz = 16) {
    const g = new THREE.InstancedBufferGeometry();
    g.setIndex(quelle.index);
    for (const [name, a] of Object.entries(quelle.attributes)) g.setAttribute(name, a);
    g.instanceCount = 0;
    this.mesh = new THREE.Mesh(g, mat);
    this.mesh.customDepthMaterial = schatten;
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false; // wer außerhalb des Bildes steht, wird schon vorher weggelassen
    this.mesh.visible = false;
    this.mesh.onBeforeShadow = () => { g.instanceCount = this.werfer; };
    this.mesh.onAfterShadow = () => { g.instanceCount = this.n; };
    this.platz(platz);
  }

  private platz(cap: number) {
    const g = this.mesh.geometry, alt = this.daten;
    if (alt) g.dispose(); // alten Speicher auf der Grafikkarte freigeben (three.js legt beim nächsten Zeichnen neu an)
    this.daten = new Float32Array(cap * ZAHLEN);
    if (alt) this.daten.set(alt);
    this.buf = new THREE.InstancedInterleavedBuffer(this.daten, ZAHLEN, 1).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedInterleavedBuffer;
    ['iOrt', 'iDreh', 'iBew', 'iFarbe', 'iFarbe2'].forEach((name, i) => g.setAttribute(name, new THREE.InterleavedBufferAttribute(this.buf, 4, i * 4)));
    delete (g as { _maxInstanceCount?: number })._maxInstanceCount;
  }

  /** Platz für eine weitere Figur; gibt den Anfang ihrer Zahlen zurück */
  neu(): number {
    if ((this.n + 1) * ZAHLEN > this.daten.length) this.platz((this.daten.length / ZAHLEN) * 2);
    return this.n++ * ZAHLEN;
  }

  /** Zahlen an die Grafikkarte geben. nurSchatten = so viele weitere (hinten angehängte) Figuren werfen nur Schatten */
  fertig(nurSchatten = 0) {
    const g = this.mesh.geometry, n = this.n, alle = n + nurSchatten;
    g.instanceCount = n;
    this.mesh.visible = alle > 0;
    this.werfer = alle;
    if (!alle) return;
    this.buf.clearUpdateRanges();
    this.buf.addUpdateRange(0, alle * ZAHLEN);
    this.buf.needsUpdate = true;
  }
  /** die Figuren einer anderen Gruppe nur für den Schatten übernehmen (deren Netz wirft dann selbst keinen) */
  schattenVon(o: Schar) {
    const n = this.n;
    for (let i = 0; i < o.n; i++) { const p = this.neu(); this.daten.set(o.daten.subarray(i * ZAHLEN, (i + 1) * ZAHLEN), p); }
    this.n = n;
    this.fertig(o.n);
  }

  weg() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); }
}

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _v = new THREE.Vector3(), _s = new THREE.Vector3();
const _halb = (v: number) => THREE.DataUtils.toHalfFloat(Math.max(-65000, Math.min(65000, v)));

/** ein geladenes Modell mit seinen Bewegungen und allen Figuren dieser Art */
export class FigurArt {
  readonly nah: Schar;
  readonly fern: Schar | null;
  readonly bew = new Map<string, Bewegung>();
  readonly massstab: number;
  readonly hoehe: number;
  readonly figuren = new Map<number, Figur>();
  readonly wahl: ArtWahl;
  /** Lage der Anker-Knochen je Zeile (12 Zahlen: Matrix 3 × 4) */
  readonly anker = new Map<string, Float32Array>();
  /** Zusatzteile: Name → Bit */
  readonly teile = new Map<string, number>();
  private bild: THREE.DataTexture;
  private mats: THREE.Material[] = [];
  /** Grafikspeicher in Bytes (Bilder mit Verkleinerungsstufen, Datenbild, Netze) */
  readonly bytes: number;

  constructor(readonly meta: FigurMeta, d: FigurDatei, gruppe: THREE.Object3D) {
    this.massstab = meta.massstab ?? 0.5;
    this.hoehe = (meta.hoehe ?? 1) * this.massstab;
    this.wahl = ARTEN[meta.id] ?? {};
    Object.keys(meta.teile ?? {}).forEach((t, i) => this.teile.set(t, 1 << i));
    let nah: THREE.SkinnedMesh | null = null, fern: THREE.SkinnedMesh | null = null;
    d.scene.traverse((o) => { const m = o as THREE.SkinnedMesh; if (m.isSkinnedMesh) { if (m.name === 'fern') fern = m; else nah = m; } });
    if (!nah) throw new Error(`Figur ${meta.id}: kein Netz mit Skelett`);
    this.bild = this.knochenBild(d, nah);
    const knochen = { value: this.bild as THREE.Texture }, mass = { value: new THREE.Vector2(1 / this.bild.image.width, 1 / this.bild.image.height) };
    let bytes = this.bild.image.width * this.bild.image.height * 8;
    const schar = (m: THREE.SkinnedMesh) => {
      const mat = m.material as THREE.MeshStandardMaterial;
      const art = meta.varianten ? 'fell' : meta.besitzerfarbe ? 'besitzer' : 'stoff', teile = !!m.geometry.getAttribute('_teil');
      mat.vertexColors = art !== 'stoff';
      if (art === 'stoff') m.geometry.deleteAttribute('color');
      mitKnochen(mat, knochen, mass, art, teile);
      const schatten = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
      mitKnochen(schatten, knochen, mass, 'schatten', teile);
      this.mats.push(mat, schatten);
      for (const t of new Set([mat.map, mat.normalMap, mat.roughnessMap])) if (t) { t.anisotropy = 4; const b = t.image as { width: number; height: number }; bytes += (b.width * b.height * 4 * 4) / 3; }
      for (const a of Object.values(m.geometry.attributes)) bytes += (a as THREE.BufferAttribute).array.byteLength;
      bytes += m.geometry.index?.array.byteLength ?? 0;
      const s = new Schar(m.geometry, mat, schatten);
      s.mesh.name = `${meta.id}-${m.name}`;
      gruppe.add(s.mesh);
      return s;
    };
    this.nah = schar(nah);
    this.fern = fern ? schar(fern) : null;
    // Schatten wirft immer die ferne Form (gleiche Bewegung, ein Drittel der Dreiecke) – dem Schatten sieht man das nicht an
    if (this.fern) this.nah.mesh.castShadow = false;
    this.bytes = bytes;
  }

  /** Knochenstellungen aller Bewegungen ausrechnen und als Datenbild ablegen */
  private knochenBild(d: FigurDatei, haut: THREE.SkinnedMesh): THREE.DataTexture {
    const sk = haut.skeleton, B = sk.bones.length, meta = this.meta;
    const clips = d.animations.length ? d.animations : [new THREE.AnimationClip('stehen', 1, [])];
    const anzahl = clips.map((c) => (c.tracks.length ? c.tracks[0].times.length : 2));
    const zeilen = anzahl.reduce((a, b) => a + b, 0), breit = B * 3;
    const px = new Uint16Array(breit * zeilen * 4);
    const namen = (meta.anker ?? []).filter((n) => sk.bones.some((b) => b.name === n));
    for (const n of namen) this.anker.set(n, new Float32Array(zeilen * 12));
    // Grundstellung merken: Knochen ohne Spur in einer Bewegung stehen dort
    const ruhe = new Map<THREE.Object3D, [THREE.Vector3, THREE.Quaternion, THREE.Vector3]>();
    d.scene.traverse((o) => ruhe.set(o, [o.position.clone(), o.quaternion.clone(), o.scale.clone()]));
    let zeile = 0;
    clips.forEach((c, ci) => {
      const b = meta.bewegungen?.find((k) => k.name === c.name);
      for (const [o, [p, q, s]] of ruhe) { o.position.copy(p); o.quaternion.copy(q); o.scale.copy(s); }
      const spuren = c.tracks.map((t) => {
        const i = t.name.lastIndexOf('.');
        return { o: d.scene.getObjectByName(t.name.slice(0, i))!, was: t.name.slice(i + 1), v: t.values };
      }).filter((s) => s.o);
      for (let k = 0; k < anzahl[ci]; k++, zeile++) {
        for (const s of spuren) {
          if (s.was === 'quaternion') s.o.quaternion.fromArray(s.v, k * 4).normalize();
          else if (s.was === 'position') s.o.position.fromArray(s.v, k * 3);
          else if (s.was === 'scale') s.o.scale.fromArray(s.v, k * 3);
        }
        d.scene.updateMatrixWorld(true);
        for (let i = 0; i < B; i++) {
          const e = _m.multiplyMatrices(sk.bones[i].matrixWorld, sk.boneInverses[i]).elements;
          let p = (zeile * breit + i * 3) * 4;
          for (let r = 0; r < 3; r++) for (let sp = 0; sp < 4; sp++) px[p++] = _halb(e[sp * 4 + r]);
        }
        for (const n of namen) {
          // Drehung gegen die Grundstellung (wie der Knochen im Modell gedreht ist, spielt so keine Rolle), Ort des Knochens
          const i = sk.bones.findIndex((q) => q.name === n), w = sk.bones[i].matrixWorld;
          const e = _m.extractRotation(sk.boneInverses[i]).premultiply(w).elements, a = this.anker.get(n)!;
          for (let r = 0; r < 3; r++) for (let sp = 0; sp < 4; sp++) a[zeile * 12 + r * 4 + sp] = e[sp * 4 + r];
        }
      }
      let teile = 0;
      for (const [t, wann] of Object.entries(meta.teile ?? {})) if (wann.includes(c.name)) teile |= this.teile.get(t)!;
      const M = this.massstab;
      this.bew.set(c.name, {
        name: c.name, zeile: zeile - anzahl[ci], schritte: anzahl[ci] - 1, dauer: b?.dauer ?? c.duration, weg: (b?.weg ?? 0) * M, schleife: b?.schleife !== false,
        treffer: b?.treffer ?? 0, trefferpunkt: b?.trefferpunkt && [b.trefferpunkt[0] * M, b.trefferpunkt[1] * M, b.trefferpunkt[2] * M],
        untenVon: b?.unten_von ?? 0, untenBis: b?.unten_bis ?? 1, teile,
      });
    });
    const t = new THREE.DataTexture(px, breit, zeilen, THREE.RGBAFormat, THREE.HalfFloatType);
    // zwischen zwei Zeilen (Bewegungsbildern) mischt die Grafikkarte von selbst weich
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = false;
    t.needsUpdate = true;
    return t;
  }

  /** Bewegung mit diesem Namen oder die nächstliegende */
  finde(name: string): Bewegung | null {
    const b = this.bew.get(name);
    if (b) return b;
    for (const e of ERSATZ[name] ?? ['stehen']) { const k = this.bew.get(e); if (k) return k; }
    return name === 'fallen' ? null : this.bew.values().next().value ?? null;
  }

  weg() {
    this.nah.weg(); this.fern?.weg(); this.bild.dispose();
    for (const m of this.mats) { for (const v of Object.values(m)) if (v instanceof THREE.Texture) v.dispose(); m.dispose(); }
    this.figuren.clear();
  }
}

/** eine einzelne Figur; bleibt bestehen, solange sie jedes Bild gezeigt wird (so gehen Bewegungen weich ineinander über) */
export class Figur {
  x = 0; y = 0; z = 0;
  readonly q = new THREE.Quaternion();
  groesse = 1;
  /** jetzige Bewegung und Zeit darin (s) */
  bew: Bewegung | null = null;
  zeit = 0;
  /** letztes Bild, in dem die Figur gezeigt wurde */
  bild = -1;
  neu = true;
  /** in diesem Bild zurückgelegte Strecke (Felder) und geglättetes Tempo (Felder je Spielsekunde) */
  strecke = 0;
  tempo = 0;
  dreh = 0;
  neigung = 0;
  fernJetzt = false;
  readonly f1 = new THREE.Color(1, 1, 1);
  readonly f2 = new THREE.Color(1, 1, 1);
  private hexJetzt = -1;
  private altZeile = 0;
  private misch = 0; // Anteil der vorigen Bewegung (1 → 0)
  private teilAn = 0;
  private teilAus = 0;
  zeigen = true;

  constructor(readonly art: FigurArt, readonly ebene: FigurenEbene, readonly key: number) {}

  /** Ort und Blickrichtung (0 = +z); die Höhe kommt vom Gelände, wenn y fehlt. Danach geht() oder tut() aufrufen. */
  ort(x: number, z: number, dreh: number, y?: number): this {
    const E = this.ebene;
    if (this.neu) { this.strecke = 0; this.dreh = dreh; } else {
      const s = Math.hypot(x - this.x, z - this.z);
      this.strecke = s < 1.5 ? s : 0; // größerer Sprung: versetzt, nicht gelaufen
      let d = dreh - this.dreh;
      d -= Math.round(d / (Math.PI * 2)) * Math.PI * 2;
      this.dreh += d * (1 - Math.exp(-E.dt * (this.art.wahl.dreh ?? 11)));
    }
    if (E.dt > 0) { const v = this.strecke / E.dt; this.tempo = this.neu ? v : this.tempo + (v - this.tempo) * Math.min(1, E.echt * 10); }
    this.x = x; this.z = z;
    this.y = y ?? E.boden(x, z);
    const h = this.art.wahl.hang;
    if (h && y === undefined) {
      const sx = Math.sin(this.dreh) * h, cz = Math.cos(this.dreh) * h;
      const vorn = E.boden(x + sx, z + cz), hinten = E.boden(x - sx, z - cz);
      // an Kanten (Ufer, Sockel) nicht aufbäumen
      const w = Math.max(-0.35, Math.min(0.35, Math.atan2(hinten - vorn, h * 2)));
      this.neigung += (w - this.neigung) * (this.neu ? 1 : Math.min(1, E.echt * 8));
      this.y = (vorn + hinten) / 2;
    }
    this.q.setFromAxisAngle(_v.set(0, 1, 0), this.dreh);
    if (this.neigung) this.q.multiply(_q.setFromAxisAngle(_v.set(1, 0, 0), this.neigung));
    return this;
  }

  /** an einen Anker-Knochen einer anderen Figur setzen (Reiter auf den Sattel); die andere muss in diesem Bild schon dran gewesen sein */
  auf(t: Figur, knochen?: string): this {
    const a = knochen ? t.art.anker.get(knochen) : undefined;
    if (this.neu) this.strecke = 0; else this.strecke = t.strecke;
    this.tempo = t.tempo; this.dreh = t.dreh;
    if (!a || !t.bew) { this.x = t.x; this.y = t.y; this.z = t.z; this.q.copy(t.q); return this; }
    // Lage des Knochens zwischen zwei Zeilen, samt weichem Übergang der Trägerfigur
    const lies = (zeile: number, w: number, e: number[]) => { const k = Math.floor(zeile), f = zeile - k, n = a.length / 12; for (let i = 0; i < 12; i++) e[i] += w * (a[k * 12 + i] * (1 - f) + a[Math.min(n - 1, k + 1) * 12 + i] * f); };
    const e = EBEN; e.fill(0);
    lies(t.zeile(), 1 - t.misch, e); if (t.misch > 0) lies(t.altZeile, t.misch, e);
    _m.set(e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7], e[8], e[9], e[10], e[11], 0, 0, 0, 1).decompose(_v, _q, _s);
    _v.multiplyScalar(t.art.massstab * t.groesse).applyQuaternion(t.q);
    this.x = t.x + _v.x; this.y = t.y + _v.y; this.z = t.z + _v.z;
    this.q.copy(t.q).multiply(_q);
    return this;
  }

  /** Besitzerfarbe bzw. Farbe von Fell und Haut */
  farbe(hex: number): this { if (hex !== this.hexJetzt) { this.hexJetzt = hex; this.f1.setHex(hex); } return this; }
  /** Farbvariante nach einer Zufallszahl 0..1 wählen (nach Häufigkeit) */
  variante(zufall: number): this {
    const l = this.art.meta.varianten;
    if (!l || !this.neu) return this;
    let r = zufall * l.reduce((a, v) => a + v.haeufig, 0);
    const v = l.find((k) => (r -= k.haeufig) < 0) ?? l[0];
    this.f1.set(v.vlies); this.f2.set(v.haut);
    return this;
  }
  /** zur Seite kippen (Bogenmaß) – Notlösung für Modelle ohne eigene Bewegung „fallen“ */
  kippe(w: number): this { this.q.multiply(_q.setFromAxisAngle(_v.set(0, 0, 1), w)); return this; }
  /**
   * Neben eine andere Figur stellen und mitdrehen: Kanone neben den Kanonier, Karren hinter den Zieher. Wo genau, steht in den
   * JSON-Dateien („geschuetz“ beim Kanonier, „zieher“ beim Karren); sonst gilt versatz (rechts, vorn; in Feldern).
   */
  neben(t: Figur, versatz: [number, number] = [0, 0]): this {
    const M = this.art.massstab, z = this.art.meta.zieher?.versatz, o = t.art.meta.geschuetz;
    const g = o && ((o[t.bew?.name ?? 'stehen'] ?? o.stehen) as [number, number, number] | undefined);
    // (die rechte Seite einer Figur ist −x, wenn sie nach +z schaut)
    const lx = g ? g[0] * M : z ? -z[0] * M : -versatz[0], lz = g ? g[2] * M : z ? -z[2] * M : versatz[1];
    const n = this.neu ? 1 : Math.min(1, this.ebene.echt * 5); // Wechsel zwischen „schieben“ und „laden“: weich
    this.nx += (lx - this.nx) * n; this.nz += (lz - this.nz) * n;
    const s = Math.sin(t.dreh), c = Math.cos(t.dreh);
    return this.ort(t.x + c * this.nx + s * this.nz, t.z - s * this.nx + c * this.nz, t.dreh);
  }
  private nx = 0; private nz = 0;
  /** im Takt mit einer anderen Figur bewegen (Rückstoß der Kanone zum Schuss des Kanoniers) */
  mit(t: Figur, laeuft: boolean): this {
    const p = t.art.meta.geschuetz?.passend?.[t.bew?.name ?? 'stehen'] ?? (laeuft ? 'rollen' : ANGRIFF.includes(t.bew?.name ?? '') ? 'angreifen' : 'stehen');
    if (laeuft) return this.geht(p, '');
    const b = this.art.finde(p);
    if (!b || !t.bew || b.weg > 0) return this.tut(p); // nur Räder: stehen einfach
    return b.schleife && !b.treffer ? this.tut(p) : this.tut(p, Math.max(0, Math.min(b.dauer, t.zeit - t.bew.treffer + b.treffer)), 0.1);
  }
  /** Zusatzteil von Hand ein- oder ausblenden (sonst gilt die Liste „teile“ aus der JSON-Datei) */
  teil(name: string, an: boolean): this {
    const b = this.art.teile.get(name) ?? 0;
    this.teilAn = an ? this.teilAn | b : this.teilAn & ~b;
    this.teilAus = an ? this.teilAus & ~b : this.teilAus | b;
    return this;
  }

  /**
   * Laufen: Die Schrittphase folgt genau der zurückgelegten Strecke – die Füße rutschen nicht. Gibt es mehrere Gangarten,
   * gewinnt die, deren Takt bei diesem Tempo am natürlichsten ist.
   */
  geht(name = 'gehen', schnell = 'laufen'): this {
    let b = this.art.finde(name);
    const l = this.art.bew.get(schnell);
    if (b && l && l !== b && b.weg > 0 && l.weg > 0) {
      const takt = (g: Bewegung) => Math.abs(Math.log(Math.max(1e-3, (this.tempo * g.dauer) / g.weg)));
      if (takt(l) + (this.bew === l ? -0.12 : 0.12) < takt(b)) b = l;
    }
    if (!b) return this;
    if (b !== this.bew) {
      const ph = this.bew && this.bew.weg > 0 ? this.zeit / this.bew.dauer : 0; // Gangwechsel: im selben Schritt bleiben
      this.wechsel(b, ph * b.dauer);
    }
    this.zeit = schleife(this.zeit + (b.weg > 0 ? (this.strecke / (b.weg * this.groesse)) * b.dauer : this.ebene.ruhig), b.dauer);
    return this;
  }

  /** Bewegung spielen. zeit (s) = genau diese Stelle (z. B. auf den Schlag abgestimmt); ohne zeit läuft sie von selbst weiter. */
  tut(name: string, zeit?: number, blende = BLENDE): this {
    if (this.ebene.dt === 0 && this.bew) return this; // Pause
    const b = this.art.finde(name);
    if (!b) return this;
    if (b !== this.bew) this.wechsel(b, zeit ?? (b.schleife && this.neu ? hash(this.key) * b.dauer : 0), blende);
    else if (zeit === undefined) this.zeit += b.weg > 0 ? (this.strecke / (b.weg * this.groesse)) * b.dauer : this.ebene.ruhig;
    if (zeit !== undefined) this.zeit = zeit;
    this.zeit = b.schleife ? schleife(this.zeit, b.dauer) : Math.max(0, Math.min(b.dauer, this.zeit));
    return this;
  }

  private blendeZeit = BLENDE;
  private wechsel(b: Bewegung, zeit: number, blende = BLENDE) {
    if (this.bew && !this.neu && blende > 0) {
      // mitten im Übergang: von der Stellung weiter, die gerade mehr zu sehen ist
      if (this.misch < 0.5) this.altZeile = this.zeile();
      this.misch = 1; this.blendeZeit = blende;
    } else this.misch = 0;
    this.bew = b; this.zeit = zeit;
  }

  /** Zeile im Datenbild (mit Nachkommastellen) */
  zeile(): number { const b = this.bew!; return b.zeile + Math.min(1, Math.max(0, this.zeit / b.dauer)) * b.schritte; }

  /** Übergang weiterführen und die 20 Zahlen schreiben (am Ende des Bildes) */
  schreibe(d: Float32Array, p: number) {
    const b = this.bew!, m = this.misch;
    d[p] = this.x; d[p + 1] = this.y; d[p + 2] = this.z; d[p + 3] = this.art.massstab * this.groesse;
    d[p + 4] = this.q.x; d[p + 5] = this.q.y; d[p + 6] = this.q.z; d[p + 7] = this.q.w;
    d[p + 8] = this.zeile(); d[p + 9] = this.altZeile; d[p + 10] = m * m * (3 - 2 * m); d[p + 11] = (b.teile | this.teilAn) & ~this.teilAus;
    d[p + 12] = this.f1.r; d[p + 13] = this.f1.g; d[p + 14] = this.f1.b; d[p + 15] = 1;
    d[p + 16] = this.f2.r; d[p + 17] = this.f2.g; d[p + 18] = this.f2.b; d[p + 19] = 1;
  }
  weiter(echt: number) { if (this.misch > 0) this.misch = Math.max(0, this.misch - echt / this.blendeZeit); this.neu = false; }
}
const EBEN = new Array<number>(12).fill(0);
const schleife = (t: number, d: number) => t - Math.floor(t / d) * d;
const hash = (n: number) => { const v = Math.sin(n * 12.9898 + 4.1414) * 43758.5453; return v - Math.floor(v); };

/**
 * Schlag im Takt: Zeit in der Bewegung, sodass `treffer` genau auf den letzten (vor `seit` Sekunden) und den nächsten Schlag
 * (in `bis` Sekunden; Infinity = keiner in Sicht) fällt. Zu enge Takte laufen schneller, bei weiten bleibt dazwischen Ruhe.
 * null = gerade kein Schlag (Figur steht).
 */
export function schlagzeit(b: Bewegung, seit: number, bis: number): number | null {
  const nach = b.dauer - b.treffer, takt = seit + bis;
  // schneller Takt: gleichmäßig stauchen
  if (takt < b.dauer) return schleife(b.treffer + (seit / takt) * b.dauer, b.dauer);
  if (bis <= b.treffer) return b.treffer - bis; // Ausholen
  if (seit < nach) return b.treffer + seit; // Ausschwingen
  return null;
}

interface Eintrag { file: string; meta?: FigurMeta }

export class FigurenEbene {
  group = new THREE.Group();
  /** Geländehöhe unter den Füßen */
  boden: (x: number, z: number) => number = () => 0;
  /** Spielzeit seit dem letzten Bild (s), echte Zeit (s, 0 in der Pause) und Zeit für ruhige Bewegungen (Atmen läuft nie im Zeitraffer) */
  dt = 0; echt = 0; ruhig = 0;
  private bild = 0;
  private liste = new Map<string, Eintrag>();
  private arten = new Map<string, FigurArt | false>();
  private laedt = new Set<string>();
  /** Lader (setzt scene.ts auf ModelLibrary.figur) */
  lade: (datei: string) => Promise<FigurDatei | null> = async () => null;
  /** Grafik-Programme und Bilder vorab bereitstellen, damit beim ersten Zeigen nichts ruckelt */
  vorbereiten: (o: THREE.Object3D) => Promise<void> = async () => {};
  /** eine Art ist fertig geladen */
  fertig: (id: string) => void = () => {};
  private sicht = new THREE.Frustum();
  private kugel = new THREE.Sphere();
  /** gezeigte Figuren im letzten Bild: nah, fern */
  gezeigt = { nah: 0, fern: 0 };
  /** Grenze zur fernen Form (für Tests änderbar) */
  fernAb = FERN_AB;

  setze(liste: Map<string, Eintrag>) { this.liste = liste; }
  /** steht die Art in der Liste (also: gibt es ein Modell)? */
  gibt(id: string): boolean { return this.liste.has(id); }

  /** geladene Art oder null; stößt das Laden beim ersten Mal an */
  art(id: string): FigurArt | null {
    const a = this.arten.get(id);
    if (a) return a;
    if (a === undefined && !this.laedt.has(id) && this.liste.has(id)) { this.laedt.add(id); void this.hole(id); }
    return null;
  }
  /** sind alle diese Arten da? (stößt das Laden aller an) */
  bereit(...ids: (string | undefined)[]): boolean { let ok = true; for (const id of ids) if (id && !this.art(id)) ok = false; return ok; }

  private async hole(id: string) {
    const e = this.liste.get(id)!;
    try {
      const d = await this.lade(e.file);
      if (!d) throw new Error('Datei fehlt');
      const g = new THREE.Group();
      const a = new FigurArt({ ...(e.meta ?? { id }), id }, d, g);
      this.group.add(g);
      for (const m of g.children) m.visible = true; // nur zum Vorbereiten (es werden 0 Figuren gezeichnet)
      await this.vorbereiten(g).catch(() => {});
      this.arten.set(id, a);
      this.fertig(id);
    } catch (err) {
      console.warn(`Figur ${id} konnte nicht geladen werden – die alte Figur bleibt.`, err);
      this.arten.set(id, false);
    }
    this.laedt.delete(id);
  }

  /** Neues Spiel: alle Figuren vergessen (die Modelle bleiben) */
  leeren() { for (const a of this.arten.values()) if (a) a.figuren.clear(); }

  beginn(dt: number, echt: number) { this.dt = dt; this.echt = dt > 0 ? echt : 0; this.ruhig = Math.min(dt, this.echt); this.bild++; }

  /** Figur dieser Art für dieses Bild anmelden; null = Modell nicht da (alte Figur zeichnen) */
  figur(id: string, key: number): Figur | null {
    const a = this.art(id);
    if (!a) return null;
    let f = a.figuren.get(key);
    if (!f) { f = new Figur(a, this, key); a.figuren.set(key, f); }
    // länger nicht gezeigt: neu beginnen statt von der alten Stelle herzulaufen
    if (f.bild < this.bild - 1) { f.neu = true; f.bew = null; }
    f.bild = this.bild;
    return f;
  }
  /** wurde diese Figur im letzten Bild gezeigt? */
  kennt(id: string, key: number): Figur | undefined { const a = this.arten.get(id); return a ? a.figuren.get(key) : undefined; }

  /** alle angemeldeten Figuren an die Grafikkarte geben: nur, was im Bild ist (mit Rand für den Schatten) */
  ende(cam: THREE.PerspectiveCamera) {
    cam.updateMatrixWorld();
    this.sicht.setFromProjectionMatrix(_m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    const p = cam.position, g = this.gezeigt; g.nah = g.fern = 0;
    for (const a of this.arten.values()) {
      if (!a) continue;
      a.nah.n = 0; if (a.fern) a.fern.n = 0;
      for (const [k, f] of a.figuren) {
        if (f.bild !== this.bild) { if (f.bild < this.bild - 90) a.figuren.delete(k); continue; }
        if (!f.bew || !f.zeigen) { f.weiter(this.echt); continue; }
        this.kugel.center.set(f.x, f.y + a.hoehe * 0.5, f.z);
        this.kugel.radius = a.hoehe * 0.7 + 0.5;
        if (this.sicht.intersectsSphere(this.kugel)) {
          const d = Math.hypot(f.x - p.x, f.y - p.y, f.z - p.z) - (hash(f.key * 0.37) - 0.5) * 2; // nicht alle im selben Augenblick
          f.fernJetzt = d > this.fernAb + (f.neu ? 0 : f.fernJetzt ? -FERN_SPIEL : FERN_SPIEL);
          const s = f.fernJetzt && a.fern ? a.fern : a.nah;
          const o = s.neu();
          f.schreibe(s.daten, o);
          if (s === a.nah) g.nah++; else g.fern++;
        }
        f.weiter(this.echt);
      }
      a.nah.fertig(); a.fern?.schattenVon(a.nah);
    }
  }

  /** geladene Arten mit Grafikspeicher (für Messungen) */
  stand() {
    const l: Record<string, { mb: number; figuren: number }> = {};
    let mb = 0;
    for (const [id, a] of this.arten) if (a) { l[id] = { mb: +(a.bytes / 1048576).toFixed(2), figuren: a.figuren.size }; mb += a.bytes / 1048576; }
    return { arten: l, mb: +mb.toFixed(2), gezeigt: { ...this.gezeigt } };
  }

  /**
   * Leere Probestücke, damit die Grafik-Programme (Bild und Schatten) schon beim Start übersetzt werden: Mensch, Mensch mit
   * Zusatzteilen, Soldat, Tier nah (ausgeschnittene Locken) und fern. Danach kostet das erste Zeigen einer Art fast nichts.
   */
  warm(): THREE.Object3D[] {
    const aus: THREE.Object3D[] = [];
    const punkt = () => { const t = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1); t.needsUpdate = true; return t; };
    const k = new THREE.DataTexture(new Uint16Array(12), 3, 1, THREE.RGBAFormat, THREE.HalfFloatType); k.needsUpdate = true;
    const knochen = { value: k as THREE.Texture }, mass = { value: new THREE.Vector2(1 / 3, 1) };
    for (const [art, teile, doppelt, schnitt] of [['stoff', true, true, 0], ['besitzer', false, true, 0], ['fell', false, false, 0.5], ['fell', false, false, 0]] as const) {
      const g = new THREE.BufferGeometry();
      const setze = (n: string, w: number) => g.setAttribute(n, new THREE.BufferAttribute(new Float32Array(3 * w), w));
      setze('position', 3); setze('normal', 3); setze('uv', 2); setze('tangent', 4); setze('skinIndex', 4); setze('skinWeight', 4);
      if (art !== 'stoff') setze('color', 4);
      if (teile) setze('_teil', 4);
      const orm = punkt(), farbe = punkt(); farbe.colorSpace = THREE.SRGBColorSpace;
      const mat = new THREE.MeshStandardMaterial({ map: farbe, normalMap: punkt(), roughnessMap: orm, metalnessMap: orm, aoMap: orm, metalness: 1, roughness: 1, vertexColors: art !== 'stoff', side: doppelt ? THREE.DoubleSide : THREE.FrontSide, alphaTest: schnitt });
      mitKnochen(mat, knochen, mass, art, teile);
      const s = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
      mitKnochen(s, knochen, mass, 'schatten', teile);
      const schar = new Schar(g, mat, s, 1);
      schar.neu(); schar.fertig();
      schar.mesh.userData.weg = () => { g.dispose(); schar.weg(); mat.dispose(); s.dispose(); for (const t of [k, orm, farbe, mat.normalMap!]) t.dispose(); };
      aus.push(schar.mesh);
    }
    return aus;
  }
}
