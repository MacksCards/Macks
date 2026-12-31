// Ausgetretener Boden der Ureinwohner-Dörfer (Paket S4) und des Piratennests (M2): Dorfplatz, Pfade und Türschwellen als kleines Bild je Dorf.
// Das Gelände malt daraus festgetretene Erde mit weichem, unregelmäßigem Rand und Asche um das Feuer (terrain.ts) –
// ohne zusätzlichen Zeichenaufruf. rot = wie kahl (dorfplan.kahl), grün = Asche und Ruß.
import * as THREE from 'three';
import { kahl, type Anlage } from './dorfplan';

/** höchstens so viele Dörfer je Welt (natives.dorfZahl), dazu ein Platz für das Piratennest; Bildpunkte je Siedlung (Seitenlänge) */
const DOERFER = 3, MAX = DOERFER + 1, B = 128;
const data = new Uint8Array(B * MAX * B * 2);
const tex = new THREE.DataTexture(data, B * MAX, B, THREE.RGFormat);
tex.magFilter = tex.minFilter = THREE.LinearFilter;
tex.needsUpdate = true;
/** x, z = linke obere Ecke, z = 1 / Seitenlänge (0 = kein Dorf) */
export const dorfUni = { uDorf: { value: tex }, uDorfLage: { value: Array.from({ length: MAX }, () => new THREE.Vector3()) } };

export function dorfBoden(anlagen: Anlage[]) { for (let n = 0; n < DOERFER; n++) male(n, anlagen[n]); }
/** Boden im Piratennest (null = keins, oder es ist zerstört) */
export function nestBoden(a: Anlage | null) { male(DOERFER, a); }

function male(n: number, a: Anlage | null | undefined) {
  const u = dorfUni.uDorfLage.value[n];
  if (!a) u.set(0, 0, 0);
  else {
    const s = (a.r * 2) / (B - 2), x0 = a.x - a.r, z0 = a.z - a.r; // ein Bildpunkt Rand bleibt leer
    u.set(x0 - s * 1, z0 - s * 1, 1 / (B * s));
    for (let j = 1; j < B - 1; j++) for (let i = 1; i < B - 1; i++) {
      const x = x0 + (i - 0.5) * s, z = z0 + (j - 0.5) * s, k = (j * B * MAX + n * B + i) * 2;
      data[k] = Math.round(kahl(a, x, z) * 255);
      const fx = x - a.feuer[0], fz = z - a.feuer[1], d = Math.sqrt(fx * fx + fz * fz);
      data[k + 1] = Math.round(Math.max(0, 1 - d / 0.62) * 255);
    }
  }
  tex.needsUpdate = true;
}

/** Farbprogramm: nach der Wiese und dem Sand, vor Feldern und Wegen aufrufen */
export const DORF_GLSL = /* glsl */ `
uniform sampler2D uDorf;
uniform vec3 uDorfLage[4];
void dorfErde(vec2 q, float hoch, float sand, float lo, float mid, float hi, float hi2, float fein, inout vec3 c, inout float tH) {
  for (int i = 0; i < 4; i++) {
    vec3 L = uDorfLage[i];
    if (L.z <= 0.0) continue;
    vec2 u = (q - L.xy) * L.z;
    if (u.x <= 0.004 || u.y <= 0.004 || u.x >= 0.996 || u.y >= 0.996) continue;
    vec2 v = textureLod(uDorf, vec2((u.x + float(i)) / 4.0, u.y), 0.0).rg;
    if (v.r < 0.02) continue;
    float e = v.r + (mid - 0.5) * 0.34 + (hi - 0.5) * 0.14 - (1.0 - smoothstep(0.02, 0.12, hoch)) * 0.8;
    float nackt = smoothstep(0.44, 0.74, e);
    float rand = smoothstep(0.10, 0.46, e) * (1.0 - nackt);
    // Rand: niedergetretenes, trockenes Gras
    c = mix(c, mix(c, vec3(0.27, 0.23, 0.11), 0.6) * (0.82 + 0.34 * hi), rand * 0.85 * (1.0 - sand));
    // festgetretene Erde: hell und glatt in der Mitte, einzelne Steinchen, Halme und Fußspuren
    vec3 erde = mix(vec3(0.225, 0.148, 0.074), vec3(0.345, 0.246, 0.130), lo * 0.45 + mid * 0.55);
    erde = mix(erde, erde * vec3(1.18, 1.16, 1.10), smoothstep(0.8, 1.0, v.r) * 0.7);
    erde *= 0.86 + 0.24 * mix(0.5, hi2, fein);
    float mulde = smoothstep(0.62, 0.86, hi) * smoothstep(0.3, 0.6, mid);
    erde *= 1.0 - mulde * 0.16;
    float stein = smoothstep(0.86, 0.95, hi2) * fein;
    erde = mix(erde, vec3(0.42, 0.38, 0.31), stein * 0.4);
    erde = mix(erde, vec3(0.40, 0.34, 0.17), smoothstep(0.70, 0.9, hi * 0.5 + hi2 * 0.5) * (1.0 - smoothstep(0.75, 1.0, v.r)) * 0.45);
    // im Sand nur etwas dunkler und platt getreten
    erde = mix(erde, c * vec3(0.80, 0.77, 0.73), sand * 0.75);
    // Asche und Ruß um das Feuer
    float asche = v.g + (mid - 0.5) * 0.3;
    erde = mix(erde, vec3(0.17, 0.155, 0.14) * (0.8 + 0.5 * hi), smoothstep(0.12, 0.6, asche) * 0.75);
    c = mix(c, erde, nackt);
    tH = mix(tH, stein * 0.008 - mulde * 0.012 + hi2 * 0.004 * fein, nackt);
  }
}
`;
