// Bodenbild der Felder und Weiden (Paket L4): ein Datenbild mit einem Bildpunkt je Kachel, weich gefiltert.
//   rot   = Ackerfeld (255 = ja), verläuft an den Rändern weich → unregelmäßiger, dem Gelände folgender Rand
//   grün  = Kennzahl: 1 + Sorte + 8 × Reihenrichtung + 16 × schon einmal geerntet (0 = kein Feld in der Nähe);
//           sie steht auch auf den Nachbarkacheln, damit der ausgefranste Rand weiß, wozu er gehört
//   blau  = Reife (0 … 255)
//   alpha = Weide: 0 = keine, 64 = saftig … 255 = abgegrast
// Das Gelände malt daraus Ackerboden mit Furchen, Stoppeln, Weide (terrain.ts) – ohne einen einzigen zusätzlichen
// Zeichenaufruf. Pflanzen und Grasbüschel lesen dasselbe Bild und wachsen so nie über den Rand hinaus.
import * as THREE from 'three';

/** Sorten in der Reihenfolge der Kennzahl (auch Reihenfolge der Tabellen im Farbprogramm und in feldpflanzen.ts) */
export const SORTEN = ['getreide', 'baumwolle', 'zuckerrohr', 'tabak', 'gewuerze', 'kakao', 'wein'] as const;
export type Sorte = (typeof SORTEN)[number];
/** Pflanzreihen je Kachel (müssen zu den Pflanzen in feldpflanzen.ts passen) */
export const REIHEN: Record<Sorte, number> = { getreide: 6, baumwolle: 4, zuckerrohr: 4, tabak: 3, gewuerze: 4, kakao: 2, wein: 2 };

const leer = new THREE.DataTexture(new Uint8Array(4), 1, 1);
leer.needsUpdate = true;
/** gemeinsam für Gelände, Gras und Pflanzen: das Bild und die Kantenlänge der Welt */
export const feldUni = { uFeld: { value: leer as THREE.DataTexture }, uFN: { value: 1 } };

export class FeldBild {
  readonly data: Uint8Array;
  private tex: THREE.DataTexture;
  /** geänderte Kacheln je Zeile (von … bis) */
  private von: Int32Array;
  private bis: Int32Array;
  private neu = true;

  constructor(readonly N: number) {
    this.data = new Uint8Array(N * N * 4);
    this.tex = new THREE.DataTexture(this.data, N, N);
    this.tex.magFilter = this.tex.minFilter = THREE.LinearFilter;
    this.tex.onUpdate = () => { this.neu = false; };
    this.tex.needsUpdate = true;
    this.von = new Int32Array(N).fill(N);
    this.bis = new Int32Array(N).fill(-1);
    feldUni.uFeld.value = this.tex;
    feldUni.uFN.value = N;
  }

  setze(k: number, kanal: 0 | 1 | 2 | 3, wert: number) {
    const i = k * 4 + kanal;
    if (this.data[i] === wert) return;
    this.data[i] = wert;
    const y = (k / this.N) | 0, x = k - y * this.N;
    if (x < this.von[y]) this.von[y] = x;
    if (x > this.bis[y]) this.bis[y] = x;
  }

  /** Geändertes zur Grafikkarte schicken (nur die geänderten Stücke der Zeilen) */
  hochladen(): boolean {
    let da = false;
    const N = this.N;
    if (this.neu) this.tex.clearUpdateRanges();
    for (let y = 0; y < N; y++) {
      if (this.bis[y] < 0) continue;
      da = true;
      if (!this.neu) this.tex.addUpdateRange((y * N + this.von[y]) * 4, (this.bis[y] - this.von[y] + 1) * 4);
      this.von[y] = N; this.bis[y] = -1;
    }
    if (da) this.tex.needsUpdate = true;
    return da;
  }

  dispose() {
    if (feldUni.uFeld.value === this.tex) { feldUni.uFeld.value = leer; feldUni.uFN.value = 1; }
    this.tex.dispose();
  }
}

/**
 * Farbprogramm des Bodens: Weide und Ackerboden (gebraucht in terrain.ts, nach den Untergründen, vor den Wegen).
 * q = Ort, w = Anteil Wiese, lo/mid/hi/hi2 = gemeinsames Rauschen, fein = Nähe (1 nah), cd = Abstand der Kamera,
 * pxq = Größe eines Bildpunkts am Boden
 */
export const FELD_GLSL = /* glsl */ `
uniform sampler2D uFeld;
uniform float uFN;
const float FR[7] = float[7](${SORTEN.map((s) => REIHEN[s].toFixed(1)).join(', ')});
// Farbe des Bewuchses von Weitem: jung, reif
const vec3 FJ[7] = vec3[7](vec3(0.13, 0.23, 0.05), vec3(0.10, 0.18, 0.05), vec3(0.15, 0.26, 0.06), vec3(0.10, 0.21, 0.05), vec3(0.075, 0.16, 0.035), vec3(0.05, 0.12, 0.03), vec3(0.09, 0.17, 0.04));
const vec3 FT[7] = vec3[7](vec3(0.50, 0.34, 0.11), vec3(0.37, 0.37, 0.30), vec3(0.27, 0.30, 0.11), vec3(0.20, 0.26, 0.07), vec3(0.17, 0.12, 0.035), vec3(0.10, 0.12, 0.03), vec3(0.12, 0.14, 0.05));
void feldBoden(vec2 q, float w, float lo, float mid, float hi, float hi2, float fein, float cd, float pxq, inout vec3 c, inout float h) {
  vec4 f = texture2D(uFeld, q / uFN);
  // ---- Weide: saftig → abgegrast (in Flecken, nicht Kachel für Kachel) ----
  if (f.a > 0.02 && w > 0.02) {
    float da = smoothstep(0.06, 0.24, f.a + (mid - 0.5) * 0.10) * w;
    float gz = clamp((f.a - 0.25) / 0.75, 0.0, 1.0);
    float fl = tn(q * 1.3 + 4.0) * 0.5 + mid * 0.35 + hi * 0.15;
    // saftig: dunkler, satter, mit Klee und kleinen Blüten
    vec3 satt = c * vec3(0.72, 0.98, 0.62);
    float bl = smoothstep(0.86, 0.94, hi2) * smoothstep(0.55, 0.75, tn(q * 2.6 + 31.0)) * fein;
    satt = mix(satt, mix(vec3(0.75, 0.72, 0.62), vec3(0.75, 0.55, 0.08), step(0.5, tn(q * 0.9 + 9.0))), bl * 0.85);
    // kurz gefressen: gelbgrün, dann erdige Stellen
    vec3 kurz = mix(vec3(0.21, 0.25, 0.075), vec3(0.31, 0.28, 0.12), lo) * (0.82 + 0.34 * hi);
    vec3 kahl = mix(vec3(0.18, 0.125, 0.07), vec3(0.26, 0.19, 0.105), mid) * (0.85 + 0.3 * hi2);
    float a1 = smoothstep(0.0, 0.34, gz * 1.35 - fl * 0.72);
    float a2 = smoothstep(0.02, 0.22, gz * 1.05 - fl * 0.55 - 0.42);
    vec3 weide = mix(mix(satt, kurz, a1), kahl, a2);
    c = mix(c, weide, da * 0.92);
    h *= 1.0 - da * a1 * 0.45;
  }
  // ---- Acker ----
  if (f.r < 0.22) return;
  float e = f.r + (mid - 0.5) * 0.26 + (hi - 0.5) * 0.12;
  float cover = smoothstep(0.41, 0.55, e);
  // niedergetretener, krautiger Rand
  float saum = smoothstep(0.26, 0.46, e) * (1.0 - cover);
  c = mix(c, c * vec3(0.86, 0.78, 0.62), saum * 0.7);
  if (cover < 0.005) return;
  // Kennzahl der Kachel; die Grenze zwischen zwei Sorten schlängelt sich leicht
  vec2 t = floor(q + (vec2(tn(q * 2.7 + 5.0), mid) - 0.5) * 0.12);
  float code = floor(texture2D(uFeld, (t + 0.5) / uFN).g * 255.0 + 0.5);
  if (code < 0.5) code = floor(texture2D(uFeld, (floor(q) + 0.5) / uFN).g * 255.0 + 0.5);
  code = max(code - 1.0, 0.0);
  int s = int(mod(code, 8.0));
  float dir = mod(floor(code / 8.0), 2.0), alt = floor(code / 16.0);
  float v = dir < 0.5 ? q.y : q.x, u = dir < 0.5 ? q.x : q.y;
  float n = FR[s], reif = f.b;
  bool dauer = s > 3; // Sträucher, Bäume, Reben: bleiben nach der Ernte stehen
  float px = pxq * n;
  float scharf = 1.0 - smoothstep(0.22, 0.6, px);
  // Dämme (dort stehen die Pflanzen) und Furchen, leicht verzogen und unterschiedlich hoch
  float ph = v + (tn(vec2(u * 1.7, v * 0.6) + 3.0) - 0.5) * 0.05 + (hi - 0.5) * 0.012;
  float damm = 0.5 - 0.5 * cos(6.28318 * n * ph);
  damm = mix(0.5, pow(damm, 0.8), scharf);
  float kl = tn(q * 11.0 + 7.0);
  vec3 nass = mix(vec3(0.052, 0.032, 0.018), vec3(0.080, 0.050, 0.028), mid);
  vec3 trocken = mix(vec3(0.150, 0.096, 0.055), vec3(0.205, 0.140, 0.084), lo);
  float tr = damm * 0.62 + kl * 0.22 + hi2 * 0.2 * fein;
  vec3 erde = mix(nass, trocken, clamp(tr, 0.0, 1.0));
  erde *= 0.86 + 0.28 * mix(0.5, hi, 0.4 + 0.6 * fein);
  // einzelne Steinchen, ein wenig Unkraut
  erde = mix(erde, vec3(0.30, 0.27, 0.22), smoothstep(0.93, 0.97, hi2) * step(0.6, kl) * fein * 0.7);
  float wuchs = dauer && alt > 0.5 ? 1.0 : smoothstep(0.12, 0.75, reif);
  // Stoppeln: heller, strohiger Boden in den Reihen, solange die neue Saat noch nicht steht
  float stop = !dauer && alt > 0.5 ? 1.0 - smoothstep(0.05, 0.2, reif) : 0.0;
  float halm = smoothstep(0.35, 0.8, tn(vec2(u * 26.0, v * 9.0)) * 0.6 + hi2 * 0.4);
  erde = mix(erde, vec3(0.36, 0.27, 0.13) * (0.75 + 0.4 * hi), stop * (0.22 + 0.45 * damm * halm));
  // unter dem Bewuchs: Schatten, Laub und Kraut
  erde = mix(erde, FJ[s] * 0.35 + erde * 0.35, wuchs * 0.62);
  // von Weitem übernimmt der Boden die Farbe des Bewuchses (dort stehen nur noch wenige und zuletzt keine einzelnen Pflanzen mehr)
  vec3 kr = mix(FJ[s], FT[s], smoothstep(0.62, 0.96, reif)) * (0.78 + 0.3 * lo + 0.22 * mid) * mix(1.0, 0.72 + 0.45 * damm, 0.7);
  float weit = smoothstep(24.0, 46.0, cd);
  erde = mix(erde, kr, wuchs * (dauer ? 0.75 : 0.95) * weit);
  c = mix(c, erde, cover);
  h = mix(h, (damm * 0.034 * scharf + kl * 0.012 + hi2 * 0.007 * fein) * (1.0 - 0.5 * wuchs), cover);
}
`;
