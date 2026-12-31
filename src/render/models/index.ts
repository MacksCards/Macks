// Gebäudemodelle aus Code. Sie dienen als Platzhalter, bis die Meshy-Modelle
// (public/models/*.glb, siehe glb.ts) geladen sind.
import * as THREE from 'three';
import { BuildingId, BUILDINGS } from '../../data';
import { Builder, M, ModelDef } from '../kit';
import { buildingGeometry, makeMillBlades, oldSmoke } from '../models_old';
import { houseModel } from './haeuser';
import { marktModel } from './markt';
import { burg, festung, grosseBurg, holztor, holzturm, palisade, steinmauer, steinturm, steintor, steintorKlein, triumphbogen } from './militaer';
import { dorfModel } from './dorf'; // (S4)
import { arztModel, feuerwehrModel, galgenModel } from './ereignisse'; // (S3)

/** Militärbauten; bei Mauern/Palisaden ist variant die Nachbarmaske */
const MILITAER: Partial<Record<BuildingId, (variant: number) => ModelDef>> = {
  palisade, steinmauer, holztor, steintor_klein: steintorKlein, steintor, holzturm, wachturm: steinturm, burg, grosseburg: grosseBurg, festung, triumphbogen,
};
/** Gebäude, die sich wie Mauern mit Nachbarn verbinden */
export const WALLS = new Set<BuildingId>(['palisade', 'steinmauer']);
/** Teile, an die Mauern anschließen */
export const WALL_LINKS = new Set<BuildingId>(['palisade', 'steinmauer', 'holztor', 'steintor_klein', 'steintor', 'holzturm', 'wachturm']);

/**
 * Zusatzangaben: Kontorstufe (0 = Kontor I) und Aussehens-Variante. Die Darstellung reicht beide schon durch
 * (G3); eigene Formen je Kontorstufe kommen mit G2 – bis dahin sehen alle Stufen gleich aus.
 */
export interface ModelOpts { level?: number; variant?: number }

const KNOWN: BuildingId[] = ['kontor', 'markt', 'kapelle', 'wirtshaus', 'holzfaeller', 'fischer', 'schaffarm',
  'weberei', 'steinbruch', 'erzmine', 'schmiede', 'muehle', 'baeckerei'];

const cache = new Map<string, ModelDef>();

const CROP: Partial<Record<BuildingId, number>> = {
  tabakplantage: 0x7f8f3a, zuckerrohrplantage: 0x9cc35a, weingut: 0x56703a, gewuerzplantage: 0x5f7a3c,
  kakaoplantage: 0x6b4426, baumwollplantage: 0xf2efe6, getreidefarm: 0xe3c35a,
};

/**
 * Pflanzer-Hof (L4): Fachwerkhaus, offene Trockenscheune mit der Ernte, Körbe, Fässer, Zaunecke. Die Felder liegen als
 * echte Felder ringsum (felder.ts) – deshalb keine Beete mehr auf dem Hof.
 */
function hofModel(b: Builder, id: BuildingId): ModelDef {
  const c = { c: CROP[id]!, p: 0 }, ware = id === 'gewuerzplantage' ? 0xb8321c : id === 'kakaoplantage' ? 0xb5561f : CROP[id]!;
  const w = 1.5, d = 0.95, h = 0.56, z = -0.72, x = -0.5;
  b.plinth(w + 0.05, d + 0.05, x, z, 0.08);
  b.box(w, h, d, M.putz, x, 0.08, z);
  b.timber(w, h, x, 0.08, z + d / 2 + 0.008, 0, 5).timber(w, h, x, 0.08, z - d / 2 - 0.008, Math.PI, 5);
  b.timber(d, h, x + w / 2 + 0.008, 0.08, z, Math.PI / 2, 3).timber(d, h, x - w / 2 - 0.008, 0.08, z, -Math.PI / 2, 3);
  b.saddle(d, 0.62, w, M.strohAlt, x, 0.08 + h, z, Math.PI / 2, 0.14, M.stroh, 0.07);
  for (const s of [-1, 1]) { b.gable(d, 0.62, M.bretter, x + s * (w / 2), 0.08 + h, z, Math.PI / 2); b.window(x + s * (w / 2 + 0.025), 0.08 + h + 0.22, z, s * Math.PI / 2, 0.13, 0.15); }
  b.door(x + 0.1, 0.08, z + d / 2 + 0.012, 0, 0.22, 0.38, M.latten);
  b.box(0.34, 0.07, 0.18, M.stein, x + 0.1, 0, z + d / 2 + 0.1);
  for (const q of [-0.48, 0.5]) b.window(x + q, 0.42, z + d / 2 + 0.02, 0, 0.17, 0.2, M.bretterDunkel);
  b.chimney(x - 0.42, 0.08 + h + 0.15, z - 0.12, 0.62, 0.17);
  // offene Trockenscheune: Pfosten, Pultdach, Stangen mit der Ernte
  b.group(0.82, 0, -0.55, 0, (g) => {
    for (const px of [-0.42, 0.42]) for (const pz of [-0.45, 0.45]) g.box(0.055, pz < 0 ? 0.82 : 0.62, 0.055, M.balken, px, -0.1, pz);
    // Bretterdach: einzelne, leicht versetzte Bohlen, hinten höher
    for (let i = 0; i < 11; i++) {
      const c0 = [0x7d5f41, 0x6d5137, 0x8a6b4a, 0x745740][(i * 7) % 4];
      g.add(new THREE.BoxGeometry(0.112, 0.024, 1.2 + ((i * 5) % 4) * 0.018), { c: c0, p: 0 }, -0.55 + i * 0.11, 0.73 + (i % 2) * 0.013, 0.02, 0, 0.2);
    }
    for (const pz of [-0.45, 0.45]) g.box(1.12, 0.045, 0.05, M.balken, 0, pz < 0 ? 0.76 : 0.585, pz);
    for (const pz of [-0.3, 0, 0.3]) {
      g.add(new THREE.CylinderGeometry(0.011, 0.011, 0.92, 6), M.holz, 0, 0.5, pz, 0, 0, Math.PI / 2);
      for (let i = 0; i < 7; i++) for (let k = 0; k < 3; k++) g.sphere(0.034 - k * 0.004, { c: k % 2 ? ware : c.c, p: 0 }, -0.36 + i * 0.12, 0.46 - k * 0.045, pz + (k % 2 ? 0.012 : -0.012), 0.8, 1.25, 0.8, 7);
    }
    for (let i = 0; i < 6; i++) g.box(0.9, 0.05 + (i % 2) * 0.006, 0.02, M.bretter, 0, 0.02 + i * 0.09, -0.46);
  });
  // Ernte auf dem Hof: volle Körbe, Säcke, Fässer, Kisten
  const korb = (kx: number, kz: number, r: number) => {
    b.cyl(r, r * 0.76, r * 1.15, 12, { c: 0xa57b45, p: 2 }, kx, 0, kz);
    b.cyl(r * 1.07, r * 1.07, r * 0.16, 12, { c: 0x8a6334, p: 0 }, kx, r * 1.05, kz);
    for (let i = 0; i < 9; i++) { const a = i * 2.4, q = Math.sqrt(i / 9) * r * 0.75; b.sphere(r * 0.3, { c: ware, p: 0 }, kx + Math.cos(a) * q, r * (1.32 - (q / r) * 0.2), kz + Math.sin(a) * q, 1, 0.8, 1, 7); }
  };
  korb(0.38, 0.38, 0.11); korb(0.63, 0.5, 0.095); korb(0.5, 0.66, 0.1);
  b.sack(-0.95, 0.02, 0).sack(-0.8, 0.08, 0).barrel(-1.15, 0.06, 0, 0.09, 0.2).barrel(-1.18, 0.28, 0, 0.08, 0.18);
  b.crate(1.12, 0.24, 0, 0.2, 0.2).crate(1.16, 0.5, 0, 0.17, 0.5);
  // Handkarren
  b.group(-0.35, 0, 0.72, 0.5, (g) => {
    g.box(0.34, 0.03, 0.5, M.bretter, 0, 0.13, 0);
    for (const s of [-1, 1]) { g.box(0.02, 0.1, 0.5, M.bretterDunkel, s * 0.17, 0.15, 0); g.add(new THREE.TorusGeometry(0.1, 0.014, 6, 16), M.dunkelholz, s * 0.2, 0.1, 0.02, Math.PI / 2); for (let i = 0; i < 4; i++) g.add(new THREE.BoxGeometry(0.012, 0.19, 0.012), M.holz, s * 0.2, 0.1, 0.02, 0, (i * Math.PI) / 4); g.add(new THREE.BoxGeometry(0.018, 0.018, 0.42), M.holz, s * 0.12, 0.17, 0.44, 0, -0.1); }
    for (let i = 0; i < 10; i++) g.sphere(0.055, { c: i % 3 ? c.c : ware, p: 0 }, ((i * 7) % 10) / 34 - 0.13, 0.19 + (i % 3) * 0.03, ((i * 3) % 10) / 24 - 0.18, 1, 0.8, 1, 7);
  });
  b.bush(-1.28, -0.2, 0.13).bush(0.28, -1.2, 0.15).bush(-1.3, -1.25, 0.12);
  b.fence(-1.38, 0.55, -1.38, 1.36).fence(-1.38, 1.36, -0.5, 1.36).fence(0.62, 1.36, 1.38, 1.36).fence(1.38, 1.36, 1.38, 0.75);
  return b.build();
}

function placeholder(id: BuildingId): ModelDef {
  const d = BUILDINGS[id];
  const s = d.size;
  const b = new Builder();
  const mil = MILITAER[id];
  if (mil) return mil(0);
  if (id === 'werft' || id === 'grosswerft') {
    b.ground(s, s, M.bretter);
    b.box(1.2, 0.8, 1.0, M.bretterDunkel, -0.8, 0, -0.8);
    b.roof(1.2, 0.5, 1.0, M.ziegelRot, -0.8, 0.8, -0.8);
    // Schiffsrumpf im Bau auf der Helling
    b.box(0.8, 0.35, 1.9, M.bretterDunkel, 0.5, 0.05, 0.2);
    for (let i = 0; i < 5; i++) b.box(0.9, 0.5, 0.05, M.holz, 0.5, 0.05, -0.6 + i * 0.4);
    b.cyl(0.03, 0.03, 1.4, 5, M.dunkelholz, 0.5, 0.4, 0.2);
    b.crate(-0.9, 0.7); b.woodpile(-0.2, 1.0);
    return b.build();
  }
  if (CROP[id]) return hofModel(b, id);
  // Hof nur bei öffentlichen Gebäuden (Pflaster); sonst steht das Haus auf einem Steinsockel im Gelände
  const w = s * 0.62, dd = s * 0.48, h = d.category === 'oeffentlich' ? 0.9 : 0.65;
  if (d.category === 'oeffentlich') b.ground(s, s, M.pflaster);
  else b.plinth(w + 0.04, dd + 0.04, 0, -0.1, 0.04);
  b.box(w, h, dd, d.stock ? M.putz : M.mauer, 0, 0, -0.1).roof(w, 0.45, dd, d.category === 'oeffentlich' ? M.schiefer : M.ziegelRot, 0, h, -0.1);
  b.timber(w, h, 0, 0, dd / 2 - 0.1 + 0.01, 0, 3);
  b.door(0, 0, dd / 2 - 0.1, 0);
  b.window(-w / 3, h * 0.7, dd / 2 - 0.09, 0);
  b.window(w / 3, h * 0.7, dd / 2 - 0.09, 0);
  if (id === 'schweinezucht') {
    const q = s / 2 - 0.1;
    b.fence(-q, -q, q, -q).fence(q, -q, q, q).fence(q, q, -q, q).fence(-q, q, -q, -q);
  }
  if (d.category === 'werkstatt' || id === 'baeckerei' || id === 'fleischerei') b.chimney(w * 0.25, h + 0.1, -0.2, 0.45);
  if (d.category === 'oeffentlich') { b.box(0.35, h + 0.9, 0.35, M.mauer, -w / 2 + 0.2, 0, -0.1 - dd / 2 + 0.2); b.cone(0.3, 0.5, 4, M.schiefer, -w / 2 + 0.2, h + 0.9, -0.1 - dd / 2 + 0.2, Math.PI / 4); }
  return b.build();
}

/** (M2) Piratennest: einfache Formen, bis public/models/nest.glb geladen ist */
const VORLAEUFIG: Partial<Record<BuildingId, BuildingId>> = { piratennest: 'haeuptling', piratenturm: 'holzturm', piratenhuette: 'huette' };

/**
 * Modell eines Gebäudes. tier = Hausstufe 0–4 (bei Mauern die Nachbarmaske).
 * opts.level (Kontorstufe) und opts.variant (Aussehens-Variante) kommen von der Darstellung; sie gehören
 * schon zum Merk-Schlüssel, damit eigene Formen je Stufe (G2) ohne weitere Änderung greifen.
 * Heute haben sie noch keine sichtbare Wirkung (alle Kontorstufen teilen sich dieselbe Form).
 */
export function buildingModel(art: BuildingId, tier = 0, opts: ModelOpts = {}): ModelDef {
  const type = VORLAEUFIG[art] ?? art;
  const key = type === 'kontor' ? `${type}:${tier}:${opts.level ?? 0}` : `${type}:${tier}`;
  if (type === 'kontor' && (opts.level ?? 0) > 0) {
    // bis G2: dieselbe Form wie Kontor I (gemeinsam genutzt, nicht doppelt im Speicher)
    const base = buildingModel(type, tier);
    cache.set(key, base);
    return base;
  }
  let m = cache.get(key);
  if (m) return m;
  if (WALLS.has(type)) { m = MILITAER[type]!(tier); cache.set(key, m); return m; }
  if (type === 'haus') m = houseModel(tier);
  else if (type === 'markt') m = marktModel();
  else if (type === 'huette' || type === 'haeuptling') m = dorfModel(type === 'haeuptling'); // (S4) bis dorf.glb da ist
  else if (type === 'feuerwehr') m = feuerwehrModel(); // (S3) Schutzgebäude gegen Feuer, Pest, Diebe
  else if (type === 'arzt') m = arztModel(); // (S3)
  else if (type === 'galgen') m = galgenModel(); // (S3)
  else if (KNOWN.includes(type)) {
    m = { geo: buildingGeometry(type), smoke: oldSmoke(type), spinners: [] };
    if (type === 'muehle') m.spinners.push({ geo: makeMillBlades(), pos: [0, 1.35, 0.62], axis: 'z', speed: 1.2 });
    // Kontor: Fahne in Besitzerfarbe an der Mastspitze (früher fest blau – Blau/Rot sind Spielerfarben)
    if (type === 'kontor') m.flags = [[1.2, 2.2, -1.2]];
  } else m = placeholder(type);
  cache.set(key, m);
  return m;
}
