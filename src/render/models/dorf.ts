// Hütten der Ureinwohner aus Code (Paket S4): nur zu sehen, bis die Modelldatei dorf.glb geladen ist (oder wenn sie
// fehlt). Gleicher Umriss und gleiche Farben wie das echte Modell, damit beim Austausch nichts springt.
import * as THREE from 'three';
import { Builder, M, type ModelDef } from '../kit';

export function dorfModel(gross: boolean): ModelDef {
  const b = new Builder(), k = gross ? 1.55 : 1, w = 0.8 * k, d = 0.85 * k, h = gross ? 0.62 : 0.4, y = gross ? 0.15 : 0.085;
  b.box(w + 0.16, y, d + 0.42, gross ? M.stein : M.bretter, 0, 0, 0.08);
  b.box(w, h, d, M.latten, 0, y, -0.06);
  b.box(0.24 * k, h * 0.85, 0.02, M.bretterDunkel, 0, y, d / 2 - 0.055);
  for (const s of [-1, 1]) for (const z of [d / 2 + 0.26, -d / 2 - 0.04]) b.add(new THREE.CylinderGeometry(0.03, 0.034, h, 8), M.balken, s * w * 0.46, y + h / 2, z);
  if (gross) b.saddle(1.5, 0.3, 1.75, M.strohAlt, 0, y + h - 0.12, 0, 0, 0.12, M.stroh, 0.08);
  b.saddle(w, 0.62 * k, d + 0.42, M.stroh, 0, y + h + (gross ? 0.2 : 0), 0.03, 0, 0.2, M.strohAlt, 0.07);
  return b.build();
}
