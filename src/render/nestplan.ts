// Lageplan des Piratennests für das Bild (Paket M2): wohin schauen Haus, Türme und Hütten, wo laufen die Pfade, wo
// stehen Feuer, Palisade mit Tor, Steg, Wrack, Kanonen, Vorräte und Boot.
//
// Wie bei den Dörfern (dorfplan.ts) wird alles aus der Lage der Gebäude berechnet (piraten.ts) und ist je Welt immer
// gleich; im Spielstand steht davon nichts. Was nicht passt (zu steil, Wald, kein flaches Ufer), fällt weg. Alles bleibt
// im Piratenland: Daneben darf man siedeln.
import type { Building, Game } from '../game';
import { bodenAn } from '../landhoehe';
import { nest, nestBau, nestRadius, type Nest } from '../piraten';
import { T } from '../world';
import { beruehrt, dorfRichtung, dorfSperre, GRUNDRISS, hash, kurve, pfad, sperrfelder, umfang, type Anlage, type Bau, type Teil } from './dorfplan';

type Hoehe = (x: number, z: number) => number;
type P2 = [number, number];
export interface NestAnlage extends Anlage { nest: Nest }

const mass = (type: string) => (type === 'piratennest' ? 1.5 : type === 'piratenhuette' ? 1 : 0.5);
/** Umkreis eines Baus samt etwas Luft (Palisade, Feuerstelle) */
const KREIS: Record<string, number> = { piratennest: 2.0, piratenhuette: 1.3, piratenturm: 0.85 };

/** Blickrichtung eines Piratengebäudes: Hütten zum Feuer, Türme aufs Meer; null = keins oder das Piratenkontor (schaut zum Wasser) */
export function nestRichtung(g: Game, b: { type: string; x: number; y: number; id: number }): number | null {
  if (b.type !== 'piratenturm' && b.type !== 'piratenhuette') return null;
  const a = nestAnlage(g, (x, z) => bodenAn(g, x, z));
  return a?.bauten.find((t) => t.id === b.id)?.rot ?? 0;
}
/** Blickrichtung aller Siedlungsgebäude ohne eigene Drehung (Dörfer und Nest) */
export const siedlungRichtung = (g: Game, b: { type: string; x: number; y: number; id: number }): number | null => dorfRichtung(g, b) ?? nestRichtung(g, b);

/** Fußhöhe eines Gebäudes: sonst der höchste Bodenpunkt seiner Felder; die Türme stehen auf langen Beinen und sitzen
 *  auf der Höhe ihrer Mitte, damit am Ufer nichts darunter schwebt; Hütten am Hang sinken eine Handbreit ein */
export const fussHoehe = (type: string, hoch: number, mitte: number) => 
  type === 'piratenturm' ? Math.max(0.05, Math.min(hoch, mitte)) : type === 'piratenhuette' ? Math.max(hoch - 0.05, Math.min(hoch, mitte)) : hoch;

const speicher = new WeakMap<Nest, NestAnlage>();
/** Lageplan des Nests (einmal berechnet); null = keins in dieser Welt oder zerstört */
export function nestAnlage(g: Game, h: Hoehe): NestAnlage | null {
  const n = nest(g);
  if (!n || !g.byId.has(n.haupt)) return null;
  let a = speicher.get(n);
  if (!a) speicher.set(n, a = plane(g, n, h));
  return a;
}

const sperren = new WeakMap<Game, { dorf: ReadonlyMap<number, number> | null; nest: NestAnlage | null; felder: ReadonlyMap<number, number> | null }>();
/** Felder mit Hausrat in Dörfern und Nest: dort bleibt niemand stehen, Wege führen möglichst außen herum (siehe dorfSperre) */
export function hausratSperre(g: Game): ReadonlyMap<number, number> | null {
  const dorf = dorfSperre(g), n = nestAnlage(g, (x, z) => bodenAn(g, x, z)), alt = sperren.get(g);
  if (alt && alt.dorf === dorf && alt.nest === n) return alt.felder;
  let felder = dorf;
  if (n) { const m = new Map(dorf ?? []); sperrfelder(g, n, m); felder = m; }
  sperren.set(g, { dorf, nest: n, felder });
  return felder;
}

function plane(g: Game, n: Nest, h: Hoehe): NestAnlage {
  const N = g.size, haupt = g.byId.get(n.haupt)!;
  const hx = haupt.x + 1.5, hz = haupt.y + 1.5;
  const alle = [n.haupt, ...n.tuerme, ...n.huetten].map((id) => g.byId.get(id)).filter((b): b is Building => !!b && nestBau(b.type));
  const mitte = (b: Building): P2 => [b.x + mass(b.type), b.y + mass(b.type)];
  const kreis = alle.map((b) => ({ b, p: mitte(b), r: KREIS[b.type] }));
  const kachel = (x: number, z: number) => Math.floor(z) * N + Math.floor(x);
  const imLand = (x: number, z: number, rand = 0.2) => kreis.some(({ b, p }) => Math.hypot(x - p[0], z - p[1]) <= nestRadius(b.type) + rand);
  /** fester, freier Boden, auf dem etwas stehen kann */
  const boden = (x: number, z: number, tief = 0.2, rand = 0.2) => {
    if (!g.inMap(Math.floor(x), Math.floor(z))) return false;
    const k = kachel(x, z);
    return !g.isWater(k) && !g.steil(k) && g.tiles[k] !== T.Berg && g.tiles[k] !== T.Wald && !g.occ[k] && !g.roads[k] && h(x, z) >= tief && imLand(x, z, rand);
  };
  // Richtung zum Meer: vom Piratenkontor zum Ankerplatz der Schiffe
  const ml = Math.hypot(n.anker[0] - hx, n.anker[1] - hz) || 1, meer: P2 = [(n.anker[0] - hx) / ml, (n.anker[1] - hz) / ml];
  const cx = kreis.reduce((s, k) => s + k.p[0], 0) / kreis.length, cz = kreis.reduce((s, k) => s + k.p[1], 0) / kreis.length;

  // Feuerstelle: der freie Platz zwischen den Hütten
  let feuer: P2 = [cx, cz], fw = -1e9;
  for (let dz = -5; dz <= 5; dz += 0.25) for (let dx = -5; dx <= 5; dx += 0.25) {
    const x = cx + dx, z = cz + dz;
    if (![[0, 0], [0.8, 0], [-0.8, 0], [0, 0.8], [0, -0.8]].every(([p, q]) => boden(x + p, z + q))) continue;
    const luft = Math.min(...kreis.map((k) => Math.hypot(x - k.p[0], z - k.p[1]) - k.r)) - 0.95;
    const w = Math.min(luft, 0.35) * 4 - Math.hypot(dx, dz) * 0.35 - Math.abs(h(x + 0.8, z) - h(x - 0.8, z)) - Math.abs(h(x, z + 0.8) - h(x, z - 0.8));
    if (w > fw) { fw = w; feuer = [x, z]; }
  }
  const [px, pz] = feuer, zumFeuer = (x: number, z: number) => Math.atan2(px - x, pz - z);

  // Gebäude mit Umriss und Drehung
  const bauten: Bau[] = kreis.map(({ b, p: [x, z] }) => {
    const aus = Math.hypot(x - cx, z - cz) || 1;
    const rot = b.type === 'piratennest' ? viertel(g, b) : b.type === 'piratenturm' ? Math.atan2((x - cx) / aus + meer[0] * 1.2, (z - cz) / aus + meer[1] * 1.2) : zumFeuer(x, z) + (hash(b.id * 3.7) - 0.5) * 0.4;
    return { was: b.type as Bau['was'], x, z, rot, id: b.id };
  });
  const teile: Teil[] = [], kreise: Anlage['kreise'] = [[px, pz, 1.15, 1]], pfade: Anlage['pfade'] = [], haeuser: Anlage['haeuser'] = [];
  const feuerDa = fw > -1e8;
  if (feuerDa) teile.push({ was: 'nest-feuer', x: px, z: pz, rot: hash(n.haupt) * 6, gruppe: 'platz' });
  const passt = (t: Teil, luft: number) => !bauten.some((b) => beruehrt(b, t, luft)) && !teile.some((u) => beruehrt(u, t, luft));
  const vor = (t: { x: number; z: number; rot: number }, d: number, q = 0): P2 => [t.x + Math.sin(t.rot) * d + Math.cos(t.rot) * q, t.z + Math.cos(t.rot) * d - Math.sin(t.rot) * q];
  const rand = (p: P2, r = 0.9): P2 => { const l = Math.hypot(p[0] - px, p[1] - pz) || 1; return [px + ((p[0] - px) / l) * r, pz + ((p[1] - pz) / l) * r]; };
  for (const b of bauten) {
    haeuser.push([b.x, b.z, KREIS[b.was] - 0.2]);
    if (b.was === 'piratennest') {
      // die Tür liegt auf der dem Feuer näheren Seite der Plattform
      const s = Math.hypot(...sub(vor(b, -0.1, 1.6), feuer)) < Math.hypot(...sub(vor(b, -0.1, -1.6), feuer)) ? 1 : -1, t = vor(b, 0, 1.62 * s);
      kreise.push([b.x, b.z, 1.35, 0.85], [...t, 0.45, 1]);
      pfade.push(pfad(t, rand(t), 0.28, b.id));
    } else if (b.was === 'piratenhuette') {
      const t = vor(b, 1.0);
      kreise.push([b.x, b.z, 0.85, 0.8], [...t, 0.4, 1]);
      pfade.push(pfad(t, rand(t), 0.2, b.id));
    } else {
      const t = vor(b, -0.75);
      kreise.push([b.x, b.z, 0.5, 0.85]);
      pfade.push(pfad(t, rand(t), 0.13, b.id));
    }
  }

  // ---- Ufer: Steg neben dem Haus, Wrack und Ruderboot am Strand ----
  const ufer: { x: number; z: number; nx: number; nz: number }[] = [];
  for (let z = hz - 9; z <= hz + 9; z += 0.3) for (let x = hx - 9; x <= hx + 9; x += 0.3) {
    if (x < 4 || z < 4 || x > N - 4 || z > N - 4 || !imLand(x, z)) continue;
    const y = h(x, z);
    if (y < 0.06 || y > 0.16) continue;
    const gx = h(x - 0.6, z) - h(x + 0.6, z), gz = h(x, z - 0.6) - h(x, z + 0.6), l = Math.hypot(gx, gz);
    if (l < 0.08) continue;
    const nx = gx / l, nz = gz / l;
    if (h(x + nx * 1.1, z + nz * 1.1) < -0.08 && boden(x - nx * 0.9, z - nz * 0.9, 0.16)) ufer.push({ x, z, nx, nz });
  }
  /** der ganze Umriss liegt im Piratenland (oder im Wasser), nicht im Wald, auf keinem fremden Feld und nicht am Ankerplatz */
  const sauber = (t: Teil) => {
    const [x0, x1, z0, z1] = GRUNDRISS[t.was], c = Math.cos(t.rot), s = Math.sin(t.rot);
    const I = Math.ceil((x1 - x0) / 0.2), J = Math.ceil((z1 - z0) / 0.2);
    for (let i = 0; i <= I; i++) for (let j = 0; j <= J; j++) {
      const q = x0 + ((x1 - x0) * i) / I, d = z0 + ((z1 - z0) * j) / J, x = t.x + q * c + d * s, z = t.z - q * s + d * c;
      if (!g.inMap(Math.floor(x), Math.floor(z)) || Math.hypot(x - n.anker[0], z - n.anker[1]) < 1) return false;
      const k = kachel(x, z);
      if (g.isWater(k)) continue;
      if (g.tiles[k] === T.Wald || g.tiles[k] === T.Berg || g.occ[k] || !imLand(x, z, 0.65)) return false;
    }
    return true;
  };
  const abAnker = (x: number, z: number) => Math.hypot(x - n.anker[0], z - n.anker[1]);
  const bester = (w: (u: (typeof ufer)[0]) => { t: Teil; v: number } | null): Teil | null => {
    let b: Teil | null = null, bv = -1e9;
    for (const u of ufer) { const r = w(u); if (r && r.v > bv) { bv = r.v; b = r.t; } }
    return b;
  };
  const wrackPlatz = (luft: number) => bester((u) => {
    let b: { t: Teil; v: number } | null = null;
    for (const [w, raus] of [[0.75, 0.3], [-0.75, 0.3], [1.05, 0.4], [-1.05, 0.4], [0.6, 0.8], [-0.6, 0.8], [1.35, 0.7], [-1.35, 0.7], [1.2, 1.0], [-1.2, 1.0], [0.9, 1.5], [-0.9, 1.5], [1.57, 1.2], [-1.57, 1.2], [1.2, 1.8], [-1.2, 1.8]]) {
      // Bug (+x) schräg den Strand hinauf
      const dx = -(u.nx * Math.cos(w) - u.nz * Math.sin(w)), dz = -(u.nx * Math.sin(w) + u.nz * Math.cos(w));
      const t: Teil = { was: 'nest-wrack', x: u.x + u.nx * raus, z: u.z + u.nz * raus, rot: Math.atan2(-dz, dx), gruppe: 'strand' };
      const bug: P2 = [t.x + dx * 1.6, t.z + dz * 1.6], heck: P2 = [t.x - dx * 1.5, t.z - dz * 1.5];
      // liegt mit dem Bug auf dem Strand – oder, wo kein Platz ist, davor auf Grund
      const flach = h(...bug) < 0.03;
      if (h(...bug) < -0.22 || h(...bug) > 0.5 || h(...heck) > 0.04 || (!g.isWater(kachel(...bug)) && !imLand(...bug)) || abAnker(...heck) < luft - 0.4 || abAnker(t.x, t.z) < luft) continue;
      const k = kachel(...bug);
      if (g.occ[k] || g.tiles[k] === T.Wald || g.tiles[k] === T.Berg || g.steil(k) || !passt(t, 0.15) || !sauber(t)) continue;
      const v = -Math.abs(Math.hypot(t.x - hx, t.z - hz) - 4.6) - Math.abs(h(...bug) - 0.28) * 2 - raus * 0.8 - (flach ? 2 : 0);
      if (!b || v > b.v) b = { t, v };
    }
    return b;
  });
  const stegPlatz = () => bester((u) => {
    let s = -0.2; // von hier bis zum Wasser ist das Ufer trocken genug für den Anfang des Stegs
    while (s < 0.7 && h(u.x - u.nx * s, u.z - u.nz * s) < 0.17) s += 0.08;
    const t: Teil = { was: 'nest-steg', x: u.x - u.nx * s, z: u.z - u.nz * s, rot: Math.atan2(u.nx, u.nz), gruppe: 'strand' };
    const kopf = vor(t, 2.3), d = Math.hypot(t.x - hx, t.z - hz);
    if (h(...kopf) > -0.12 || h(...vor(t, 1.1)) > -0.02 || abAnker(...kopf) < 1.5 || abAnker(...vor(t, 1.2)) < 1.4 || !passt(t, 0.15) || !sauber(t)) return null;
    return { t, v: -Math.abs(d - 2.6) - Math.hypot(t.x - px, t.z - pz) * 0.12 + (u.nx * meer[0] + u.nz * meer[1]) * 0.6 };
  });
  const wrack = wrackPlatz(2.6) ?? wrackPlatz(2.1); // Abstand zum Ankerplatz der Schiffe
  if (wrack) teile.push(wrack);
  let steg = stegPlatz();
  if (!steg && wrack) { teile.splice(teile.indexOf(wrack), 1); steg = stegPlatz(); } // der Steg geht vor
  if (steg) {
    teile.push(steg);
    kreise.push([...vor(steg, -0.3), 0.5, 1]);
    const ziel = rand([steg.x, steg.z]);
    pfade.push(pfad(vor(steg, -0.2), ziel, 0.24, n.haupt * 3));
  }
  for (const w of [0, 1]) { // Kanonen hinter Schanzkörben, zum Meer gerichtet
    const t = bester((u) => {
      for (const s of [0.75, 1.05, 1.4]) {
        const t: Teil = { was: 'nest-schanze', x: u.x - u.nx * s, z: u.z - u.nz * s, rot: Math.atan2(u.nx, u.nz), gruppe: 'strand' };
        if (![[0, 0.35], [0, -0.35], [-0.45, 0], [0.45, 0]].every(([q, d]) => boden(...vor(t, d, q), 0.17)) || !passt(t, 0.2) || !sauber(t)) continue;
        const nah = teile.some((v) => v.was === 'nest-schanze' && Math.hypot(v.x - t.x, v.z - t.z) < 3);
        return nah ? null : { t, v: -Math.abs(Math.hypot(t.x - hx, t.z - hz) - 3) - s + (u.nx * meer[0] + u.nz * meer[1]) };
      }
      return null;
    });
    if (t) { teile.push(t); kreise.push([...vor(t, -0.25), 0.55, 0.8]); if (feuerDa && !w) pfade.push(pfad(vor(t, -0.5), rand([t.x, t.z]), 0.12, n.haupt * 5)); }
  }
  const boot = bester((u) => { // Bug (−x) zeigt an Land, die Leine ist dort an einem Pflock fest
    for (const w of [0.15, -0.15, 0.5, -0.5, 0.85, -0.85]) {
      const t: Teil = { was: 'nest-boot', x: u.x - u.nx * 0.32, z: u.z - u.nz * 0.32, rot: Math.atan2(-u.nz, u.nx) + w, gruppe: 'strand' }, c = Math.cos(t.rot), s = Math.sin(t.rot);
      if (!boden(t.x - c * 0.95, t.z + s * 0.95, 0.16, 0.35) || !passt(t, 0.08) || !sauber(t)) continue;
      return { t, v: (steg ? -Math.abs(Math.hypot(t.x - steg!.x, t.z - steg!.z) - 1.2) : -Math.hypot(t.x - hx, t.z - hz)) - Math.abs(w) };
    }
    return null;
  });
  if (boot) { teile.push(boot); kreise.push([boot.x, boot.z, 0.5, 0.5]); }

  // ---- Palisade: außen um alle Bauten herum, auf der Landseite; Türme und Tor gehören dazu ----
  const huelle = konvex(kreis.flatMap(({ p, r }) => Array.from({ length: 20 }, (_, i): P2 => [p[0] + Math.cos((i / 20) * 6.2832) * (r + 0.32), p[1] + Math.sin((i / 20) * 6.2832) * (r + 0.32)])));
  const stuecke: { t: Teil; land: number }[] = [];
  const landwaerts = (x: number, z: number) => -(((x - cx) * meer[0] + (z - cz) * meer[1]) / (Math.hypot(x - cx, z - cz) || 1));
  // jeden Punkt des Zauns so weit nach innen rücken, bis er auf festem Boden im Piratenland steht
  const rueck = (p: P2, q: number): P2 => { const l = Math.hypot(p[0] - cx, p[1] - cz) || 1; return [p[0] - ((p[0] - cx) / l) * q, p[1] - ((p[1] - cz) / l) * q]; };
  const geht = (p: P2) => boden(...p) && kreis.every((k) => Math.hypot(p[0] - k.p[0], p[1] - k.p[1]) > k.r);
  const aussen = schritte(huelle), weit = aussen.map((p) => {
    if (landwaerts(...p) < -0.55) return -1;
    for (let q = 0; q <= 2.2; q += 0.15) if (geht(rueck(p, q))) return q;
    return -1;
  });
  // keine Zacken: springt ein Punkt weit zurück, rücken die Nachbarn mit
  for (let i = 0; i < 3; i++) weit.forEach((q, k) => {
    if (q < 0) return;
    const w = Math.max(q, weit[(k + 1) % weit.length] - 0.35, weit[(k + weit.length - 1) % weit.length] - 0.35);
    if (w > q && geht(rueck(aussen[k], w))) weit[k] = w;
  });
  const punkte = aussen.map((p, i): P2 | null => (weit[i] < 0 ? null : rueck(p, weit[i])));
  // zusammenhängende Züge in gleich lange Stücke teilen
  const start = punkte.indexOf(null);
  for (let i = 0, zug: P2[] = []; i <= punkte.length; i++) {
    const p = i < punkte.length ? punkte[(i + start + 1) % punkte.length] : null, l = zug[zug.length - 1];
    if (p && (!l || Math.hypot(...sub(p, l)) < 1.9)) { zug.push(p); continue; }
    if (zug.length > 1) for (const [a, b] of teilen(zug)) {
      const mx = (a[0] + b[0]) / 2, mz = (a[1] + b[1]) / 2, dx = b[0] - a[0], dz = b[1] - a[1], lang = Math.hypot(dx, dz) || 1;
      let nx = dz / lang, nz = -dx / lang; // Außenseite = +z des Teils
      if (nx * (mx - cx) + nz * (mz - cz) < 0) { nx = -nx; nz = -nz; }
      if (![a, [mx, mz] as P2, b].every((q) => boden(...q, 0.18, 0.45)) || Math.abs(h(...a) - h(...b)) > 0.35) continue;
      const t: Teil = { was: hash(mx * 3.1 + mz * 7.7) < 0.3 ? 'nest-palisade-b' : 'nest-palisade-a', x: mx, z: mz, rot: Math.atan2(nx, nz), gruppe: 'platz', lang };
      if (!bauten.some((b2) => beruehrt(b2, t, 0.02)) && !teile.some((u) => beruehrt(u, t, 0.05))) stuecke.push({ t, land: landwaerts(mx, mz) });
    }
    zug = p ? [p] : [];
  }
  if (stuecke.length >= 4) {
    // Tor: die landeinwärts gelegene Stelle, an der beide Nachbarn stehen
    let tor = -1, tv = -1e9;
    stuecke.forEach(({ t, land }, i) => {
      const nb = stuecke.filter((s) => s.t !== t && Math.hypot(s.t.x - t.x, s.t.z - t.z) < 1.15).length, frei = bauten.every((b) => Math.hypot(b.x - t.x, b.z - t.z) > KREIS[b.was] + 0.75);
      const v = land + nb * 0.6 + (frei ? 0.8 : 0);
      const als: Teil = { ...t, was: 'nest-tor' };
      if (v > tv && !bauten.some((b) => beruehrt(b, als)) && !teile.some((u) => beruehrt(u, als))) { tv = v; tor = i; }
    });
    if (tor >= 0) {
      const t = stuecke[tor].t;
      t.was = 'nest-tor';
      delete t.lang;
      kreise.push([t.x, t.z, 0.55, 1]);
      pfade.push({ p: kurve([vor(t, 1.1), [t.x, t.z], vor(t, -0.9), rand([t.x, t.z])]), r: 0.24 });
    }
    // ohne Platz für ein Tor bleibt die Landseite offen
    teile.push(...stuecke.map((s) => s.t).filter((t) => tor >= 0 || landwaerts(t.x, t.z) < 0.6));
  }

  // ---- Vorräte: Beute beim Haus, Waffen zwischen Haus und Hütten ----
  for (const [was, zx, zz] of [['nest-vorrat-a', hx, hz], ['nest-vorrat-b', px, pz], ['nest-vorrat-a', px, pz]] as [Teil['was'], number, number][]) {
    let b: Teil | null = null, bv = -1e9;
    for (let dz = -5; dz <= 5; dz += 0.3) for (let dx = -5; dx <= 5; dx += 0.3) {
      const x = zx + dx, z = zz + dz, d = Math.hypot(dx, dz);
      if (d < 1 || d > 5) continue;
      const t: Teil = { was, x, z, rot: zumFeuer(x, z) + (hash(x * 5 + z) - 0.5) * 0.7, gruppe: 'platz' };
      if (![[0, 0], [0.5, 0.35], [-0.5, 0.35], [0.5, -0.5], [-0.5, -0.5]].every(([q, s]) => boden(...vor(t, s, q)))) continue;
      const eben = Math.abs(h(...vor(t, 0, 0.5)) - h(...vor(t, 0, -0.5))) + Math.abs(h(...vor(t, 0.4)) - h(...vor(t, -0.4)));
      let weg = 9;
      for (const p of pfade) for (const [wx, wz] of p.p) weg = Math.min(weg, Math.hypot(wx - x, wz - z) - p.r);
      const v = -d * 0.4 - Math.hypot(x - px, z - pz) * 0.3 - Math.max(0, landwaerts(x, z)) * 0.5 - (teile.some((u) => u.was.startsWith('nest-palisade') && Math.sin(u.rot) * (x - u.x) + Math.cos(u.rot) * (z - u.z) > 0 && Math.hypot(x - u.x, z - u.z) < 1.6) ? 5 : 0) - eben * 4 - Math.max(0, 0.62 - weg) * 6;
      if (v > bv && passt(t, 0.12) && sauber(t)) { bv = v; b = t; }
    }
    if (b && bv > -4.5) { teile.push(b); kreise.push([b.x, b.z, 0.55, 0.75]); }
  }
  // Soldaten kommen zu Fuß bis ans Haus: versperrt ein Teil den letzten Weg, bleibt es weg
  const offenHier = () => {
    const felder = new Map<number, number>(), gut = new Set<number>(), offen: P2[] = [];
    sperrfelder(g, { bauten, teile } as unknown as Anlage, felder);
    const dazu = (x: number, y: number) => {
      const k = y * N + x;
      if (!g.inMap(x, y) || gut.has(k) || g.isWater(k) || g.tiles[k] === T.Berg || g.occ[k] || (felder.get(k) ?? 0) >= 12) return;
      gut.add(k); offen.push([x, y]);
    };
    for (let q = -1; q <= 3; q++) { dazu(haupt.x + q, haupt.y - 1); dazu(haupt.x + q, haupt.y + 3); dazu(haupt.x - 1, haupt.y + q); dazu(haupt.x + 3, haupt.y + q); }
    for (let p = offen.pop(); p; p = offen.pop()) {
      if (!imLand(p[0] + 0.5, p[1] + 0.5, 0.75)) return true;
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) dazu(p[0] + i, p[1] + j);
    }
    return false;
  };
  if (!offenHier()) for (const t of teile.filter((t) => /palisade|vorrat|schanze/.test(t.was))) {
    const i = teile.indexOf(t);
    teile.splice(i, 1);
    if (offenHier()) break;
    teile.splice(i, 0, t);
  }
  const rund: Anlage['kreise'] = teile.map((t) => [t.x, t.z, t.was === 'nest-wrack' ? 1.4 : 0.8, 0]);
  return { nest: n, ...umfang(px, pz, [...kreise, ...rund], pfade), feuer, pfade, kreise, haeuser, bauten, teile };
}

const sub = (a: P2, b: P2): P2 => [a[0] - b[0], a[1] - b[1]];

/** Das Piratenkontor schaut mit der Vorderseite zu der Seite mit dem meisten Wasser (wie scene.facingAt) */
function viertel(g: Game, b: Building): number {
  const s = 3, n = [0, 0, 0, 0];
  for (let k = 0; k < s; k++) {
    if (g.tile(b.x + k, b.y + s) === T.Wasser) n[0]++;
    if (g.tile(b.x + s, b.y + k) === T.Wasser) n[1]++;
    if (g.tile(b.x + k, b.y - 1) === T.Wasser) n[2]++;
    if (g.tile(b.x - 1, b.y + k) === T.Wasser) n[3]++;
  }
  return n.indexOf(Math.max(...n)) * (Math.PI / 2);
}

/** äußere Hülle einer Punktwolke, der Reihe nach */
function konvex(p: P2[]): P2[] {
  const q = [...p].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const kreuz = (o: P2, a: P2, b: P2) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const halb = (l: P2[]) => { const o: P2[] = []; for (const x of l) { while (o.length > 1 && kreuz(o[o.length - 2], o[o.length - 1], x) <= 0) o.pop(); o.push(x); } o.pop(); return o; };
  return [...halb(q), ...halb([...q].reverse())];
}
/** Punkte rund um den Rand, etwa ein Feld auseinander */
function schritte(p: P2[]): P2[] {
  const rund = teilen([...p, p[0]]);
  return rund.map(([a]) => a);
}
/** einen Linienzug in gleich lange Stücke von etwa einem Feld teilen */
function teilen(p: P2[]): [P2, P2][] {
  const l = [0];
  for (let i = 0; i + 1 < p.length; i++) l.push(l[i] + Math.hypot(...sub(p[i + 1], p[i])));
  const lang = l[p.length - 1], n = Math.max(1, Math.round(lang / 0.98));
  const at = (s: number): P2 => {
    let i = 0;
    while (i < p.length - 2 && l[i + 1] < s) i++;
    const t = (s - l[i]) / (l[i + 1] - l[i] || 1);
    return [p[i][0] + (p[i + 1][0] - p[i][0]) * t, p[i][1] + (p[i + 1][1] - p[i][1]) * t];
  };
  return Array.from({ length: n }, (_, i) => [at((i / n) * lang), at(((i + 1) / n) * lang)]);
}
