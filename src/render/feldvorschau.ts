// Vorschau künftiger (und überbauter) Felder beim Bauen und im Feld-Werkzeug (L4): eine Fläche, die dem Gelände folgt,
// mit angedeuteten Furchen und einem klaren hellen Rand um jede zusammenhängende Fläche gleicher Bedeutung.
// Verdecktes (hinter Bäumen oder dem Gebäude) scheint zart durch, damit man immer alle Felder zählen kann.
import * as THREE from 'three';

/** Unterteilung je Kachel (folgt damit auch Hängen) */
const T = 4;
const LIFT = 0.045;

export class FeldVorschau {
  readonly group = new THREE.Group();
  private geo = new THREE.BufferGeometry();
  private key = '';

  constructor() {
    const mat = (xray: boolean) => new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, depthTest: true, depthFunc: xray ? THREE.GreaterDepth : THREE.LessEqualDepth,
      polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3, toneMapped: false,
      uniforms: { uStark: { value: xray ? 0.38 : 1 } },
      vertexShader: /* glsl */ `
attribute vec3 color;
attribute vec2 aOrt;
attribute vec4 aRand;
attribute vec4 aEck;
varying vec3 vC; varying vec2 vO; varying vec4 vR; varying vec4 vE;
void main() { vC = color; vO = aOrt; vR = aRand; vE = aEck; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */ `
uniform float uStark;
varying vec3 vC; varying vec2 vO; varying vec4 vR; varying vec4 vE;
void main() {
  // Abstand zu den offenen Kanten (links, rechts, oben, unten) und zu offenen Innenecken
  float d = min(min(mix(9.0, vO.x, vR.x), mix(9.0, 1.0 - vO.x, vR.y)), min(mix(9.0, vO.y, vR.z), mix(9.0, 1.0 - vO.y, vR.w)));
  d = min(d, min(min(mix(9.0, max(vO.x, vO.y), vE.x), mix(9.0, max(1.0 - vO.x, vO.y), vE.y)), min(mix(9.0, max(vO.x, 1.0 - vO.y), vE.z), mix(9.0, max(1.0 - vO.x, 1.0 - vO.y), vE.w))));
  float px = max(length(fwidth(vO)), 0.004);
  float linie = 1.0 - smoothstep(0.085, 0.085 + px, d);
  float kante = 1.0 - smoothstep(0.03, 0.03 + px, d);
  float f = 0.5 - 0.5 * cos(vO.y * 6.28318 * 4.0);
  float furche = smoothstep(0.35, 0.75, f) * (1.0 - smoothstep(0.12, 0.3, px));
  vec3 c = mix(vC * 0.72, vC, furche);
  float a = 0.34 + 0.24 * furche;
  c = mix(c, mix(vC, vec3(1.0), 0.45), linie); a = mix(a, 0.96, linie);
  c = mix(c, vC * 0.16, kante); a = mix(a, 0.75, kante);
  gl_FragColor = vec4(c, a * uStark);
  #include <colorspace_fragment>
}`,
    });
    const a = new THREE.Mesh(this.geo, mat(false)), b = new THREE.Mesh(this.geo, mat(true));
    a.renderOrder = 2.2; b.renderOrder = 2.1;
    for (const m of [a, b]) { m.frustumCulled = false; this.group.add(m); }
    this.group.visible = false;
  }

  /** cells = Kacheln, cols = Farbe je Kachel (leer = aus) */
  zeige(cells: readonly [number, number][], cols: readonly number[], h: (x: number, z: number) => number): boolean {
    const key = cells.map(([x, y], i) => `${x},${y},${cols[i]}`).join(';');
    if (key === this.key) return false;
    this.key = key;
    this.group.visible = cells.length > 0;
    if (!cells.length) return true;
    const col = new Map<string, number>();
    cells.forEach(([x, y], i) => col.set(`${x},${y}`, cols[i]));
    const p: number[] = [], c: number[] = [], o: number[] = [], r: number[] = [], e: number[] = [], idx: number[] = [], C = new THREE.Color();
    cells.forEach(([x, y], i) => {
      const auf = (dx: number, dy: number) => (col.get(`${x + dx},${y + dy}`) === cols[i] ? 0 : 1);
      const R = [auf(-1, 0), auf(1, 0), auf(0, -1), auf(0, 1)];
      const E = [auf(-1, -1), auf(1, -1), auf(-1, 1), auf(1, 1)];
      C.setHex(cols[i]);
      const b = p.length / 3;
      for (let j = 0; j <= T; j++) for (let k = 0; k <= T; k++) {
        const u = k / T, v = j / T;
        p.push(x + u, Math.max(0, h(x + u, y + v)) + LIFT, y + v); c.push(C.r, C.g, C.b); o.push(u, v); r.push(...R); e.push(...E);
      }
      for (let j = 0; j < T; j++) for (let k = 0; k < T; k++) { const q = b + j * (T + 1) + k; idx.push(q, q + T + 1, q + 1, q + 1, q + T + 1, q + T + 2); }
    });
    const g = this.geo, f = (a: number[], n: number) => new THREE.Float32BufferAttribute(a, n);
    g.dispose();
    g.setAttribute('position', f(p, 3)); g.setAttribute('color', f(c, 3)); g.setAttribute('aOrt', f(o, 2)); g.setAttribute('aRand', f(r, 4)); g.setAttribute('aEck', f(e, 4));
    g.setIndex(idx);
    return true;
  }
}
