// Zufällige Inselwelt wie im Vorbild: viele Inseln in fünf Größenklassen und verschiedenen Formen,
// Klima Nord/Süd, Fruchtbarkeit je Pflanze, Berge mit Stein und manchmal Erz oder Gold.
// Große Inseln bieten viel Platz, sind aber eher unfruchtbar und haben selten Gold; kleine sind
// fruchtbarer und haben öfter Gold – sind aber immer groß genug für eine echte Siedlung (Regel 9).

export enum T { Wasser = 0, Sand = 1, Gras = 2, Wald = 3, Berg = 4 }

export type Klima = 'nord' | 'sued';
export type Pflanze = 'tabak' | 'wein' | 'zuckerrohr' | 'gewuerze' | 'kakao' | 'baumwolle';

export const PFLANZEN: Record<Pflanze, { name: string; icon: string; klima: Klima }> = {
  tabak: { name: 'Tabak', icon: '🍂', klima: 'nord' },
  wein: { name: 'Wein', icon: '🍇', klima: 'nord' },
  zuckerrohr: { name: 'Zuckerrohr', icon: '🎋', klima: 'nord' },
  gewuerze: { name: 'Gewürze', icon: '🌶️', klima: 'sued' },
  kakao: { name: 'Kakao', icon: '🫘', klima: 'sued' },
  baumwolle: { name: 'Baumwolle', icon: '☁️', klima: 'sued' },
};

export interface Island {
  id: number;
  name: string;
  x0: number; y0: number; x1: number; y1: number; // Begrenzung (inklusive)
  cx: number; cy: number;
  /** Größenklasse (ältere Spielstände kennen nur klein, mittel und gross) */
  groesse: Groesse;
  klima: Klima;
  /** Fruchtbarkeit in Prozent (0/50/100) */
  frucht: Partial<Record<Pflanze, number>>;
  /** Vorkommen im Berg: Erz (Tonnen, was die Erzmine noch fördern kann) und Gold (1 = vorhanden), 0 = keins */
  erz: number;
  gold: number;
  land: number; // Anzahl Landkacheln
  /** Erz zu Spielbeginn (Tonnen); 0 = die Insel hatte nie Erz */
  erzStart: number;
  /** Rest für die tiefe Erzmine (Tonnen): sie baut weiter ab, bis insgesamt 3 × die Startmenge gefördert ist */
  erzDeep: number;
  /** unerschöpfliches Erzvorkommen (etwa jedes siebte): Erzmine und tiefe Mine leeren es nie */
  erzEndlos?: boolean;
  /** Heimatinsel des Spielers: nahe am Start, groß genug, mit Erz und mindestens einer Pflanze auf 100 % */
  heimat?: boolean;
}

export interface World {
  size: number;
  tiles: Uint8Array;
  island: Int16Array; // Insel-ID je Kachel, -1 = Meer
  islands: Island[];
  /** Startpunkte im Meer (Spieler + Konkurrenten) */
  starts: [number, number][];
}

/** Größenklassen wie im Vorbild (von groß nach klein) */
export type Groesse = 'sehrgross' | 'gross' | 'mittel' | 'klein' | 'sehrklein';
/** die drei Klassen der alten Welt (Spielstände bis Version 3) */
type Groesse3 = 'gross' | 'mittel' | 'klein';
export const GROESSEN: readonly Groesse[] = ['sehrgross', 'gross', 'mittel', 'klein', 'sehrklein'];
/** Name der Größenklasse für die Anzeige */
export const GROESSE_NAME: Record<Groesse, string> = {
  sehrgross: 'sehr groß', gross: 'groß', mittel: 'mittelgroß', klein: 'klein', sehrklein: 'sehr klein',
};
/** Rang der Größenklasse: 5 = sehr groß … 1 = sehr klein (für Vergleiche wie „mindestens mittelgroß“) */
export const groesseRang = (g: Groesse): number => 5 - GROESSEN.indexOf(g);

/** Standard-Weltgröße „Normal“ (Felder je Seite) */
export const WORLD_SIZE = 384;
/** Wählbare Weltgrößen (Felder je Seite): Klein, Normal, Groß */
export const WORLD_SIZES: readonly number[] = [320, WORLD_SIZE, 448];
/** Namen der Weltgrößen (gleiche Reihenfolge wie WORLD_SIZES) */
export const WORLD_SIZE_NAMES: readonly string[] = ['Klein', 'Normal', 'Groß'];
/** Größe der alten Welt (Spielstände bis Version 3 und alle Stände von vor den fünf Größenklassen) */
export const LEGACY_SIZE = 240;
/**
 * Abstand jedes Feldes zum nächsten Land in Schritten (nur waagerecht/senkrecht), höchstens bis max; weiter
 * entfernte Felder bekommen 99. Schnelle Flächensuche ohne Zwischen-Listen (wichtig für große Welten).
 */
export function landAbstand(tiles: ArrayLike<number>, N: number, max: number): Float32Array {
  const NN = N * N, dist = new Float32Array(NN).fill(99), q = new Int32Array(NN);
  let n = 0;
  for (let k = 0; k < NN; k++) if (tiles[k] !== T.Wasser) { dist[k] = 0; q[n++] = k; }
  for (let h = 0; h < n; h++) {
    const k = q[h], d = dist[k] + 1;
    if (d > max) continue;
    const x = k % N;
    if (x + 1 < N && dist[k + 1] > d) { dist[k + 1] = d; q[n++] = k + 1; }
    if (x > 0 && dist[k - 1] > d) { dist[k - 1] = d; q[n++] = k - 1; }
    if (k + N < NN && dist[k + N] > d) { dist[k + N] = d; q[n++] = k + N; }
    if (k - N >= 0 && dist[k - N] > d) { dist[k - N] = d; q[n++] = k - N; }
  }
  return dist;
}

/** Anteil der Erzvorkommen, die nie leer werden */
const ERZ_ENDLOS = 0.15;

export function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function valueNoise(seed: number, cell: number): (x: number, y: number) => number {
  const r = rng(seed);
  const n = 64;
  const g = new Float32Array(n * n).map(() => r());
  const s = (t: number) => t * t * (3 - 2 * t);
  return (x, y) => {
    const fx = x / cell + 1000, fy = y / cell + 1000;
    const ix = Math.floor(fx), iy = Math.floor(fy);
    const tx = s(fx - ix), ty = s(fy - iy);
    const v = (i: number, j: number) => g[(((j % n) + n) % n) * n + ((i % n) + n) % n];
    return (v(ix, iy) * (1 - tx) + v(ix + 1, iy) * tx) * (1 - ty) + (v(ix, iy + 1) * (1 - tx) + v(ix + 1, iy + 1) * tx) * ty;
  };
}

const NAMEN = ['Möwenfels', 'Grünhaven', 'Sturmeck', 'Bernsteinhuk', 'Lindholm', 'Salzwiese', 'Kranichsand', 'Eichwerder',
  'Nebelsund', 'Rabenklippe', 'Sonnenhuk', 'Hirschholm', 'Kupferbucht', 'Tangeland', 'Walfisch-Eiland', 'Muschelriff',
  'Falkenstein', 'Seerosenhof', 'Goldküste', 'Ankergrund', 'Wolfsinsel', 'Heringsbank'];

/** Weitere Namen für größere Welten (zusammen mit NAMEN gemischt, damit der Name nichts über die Größe verrät) */
const NAMEN2 = ['Dünenrand', 'Ebbstein', 'Fischerholm', 'Graureiher', 'Hafenkamp', 'Klippenrand', 'Lotsenriff', 'Austernbank',
  'Birkenwerder', 'Schilfhaven', 'Sturmvogel', 'Tannenhuk', 'Krabbensand', 'Robbenfels', 'Brandungsholm', 'Wellenbrecher',
  'Seehundbucht', 'Fuchsholm', 'Lerchensand', 'Kormoranklippe'];

/**
 * Die fünf Größenklassen (Vorbild: etwa 100 × 90 bis 30 × 30 Felder).
 * land = angestrebte Landfläche (Felder); ab = kleinste Fläche dieser Klasse (darunter zählt die Insel eine Klasse
 * tiefer, unter „sehr klein“ verschwindet sie); anzahl = Inseln je Welt „Normal“; berge = Zahl der Gipfel (Grundzahl,
 * Chance auf einen mehr); bergR = Größe der Gipfel (ab, plus zufällig bis); pflanzen = wie viele Pflanzen des eigenen
 * Klimas wachsen (Grundzahl, Chance auf eine mehr); voll = Chance auf 100 %; fremd = Chance auf eine Pflanze des
 * anderen Klimas (50 %); gold = Chance auf Gold.
 */
export const KLASSEN: Record<Groesse, { land: number; ab: number; anzahl: number; berge: [number, number]; bergR: [number, number];
  pflanzen: [number, number]; voll: number; fremd: number; gold: number }> = {
  sehrgross: { land: 4900, ab: 3700, anzahl: 2, berge: [3, 0.5], bergR: [5.5, 3], pflanzen: [1, 0.35], voll: 0.25, fremd: 0.12, gold: 0.03 },
  gross: { land: 2900, ab: 2150, anzahl: 4, berge: [2, 0.5], bergR: [4.5, 2.2], pflanzen: [1, 0.5], voll: 0.35, fremd: 0.18, gold: 0.05 },
  mittel: { land: 1750, ab: 1350, anzahl: 5, berge: [1, 0.4], bergR: [3.6, 1.6], pflanzen: [2, 0], voll: 0.55, fremd: 0.22, gold: 0.15 },
  klein: { land: 1100, ab: 860, anzahl: 5, berge: [1, 0], bergR: [3.2, 1], pflanzen: [2, 0.5], voll: 0.8, fremd: 0.38, gold: 0.4 },
  sehrklein: { land: 700, ab: 540, anzahl: 4, berge: [0, 0.8], bergR: [2.8, 0.9], pflanzen: [2, 0.75], voll: 0.9, fremd: 0.45, gold: 0.55 },
};
/** Klasse nach der tatsächlichen Landfläche (null = zu klein für eine echte Siedlung) */
export function klasseNachFlaeche(land: number): Groesse | null {
  for (const k of GROESSEN) if (land >= KLASSEN[k].ab) return k;
  return null;
}
/** Mindestabstand von Land zu Land zweier Inseln (Felder Wasser dazwischen, damit Schiffe durchpassen) */
const SUND = 3;

/**
 * Eine Insel soll ein Stück Land sein: abgetrennte Brocken (vom Rauschen am Rand) werden wieder Meer, und
 * kleine eingeschlossene Wasserlöcher (unter 40 Feldern) werden Land. Größere Binnenseen bleiben.
 * Ändert cells, island und tiles im Rahmen bx0..bx1 × by0..by1.
 */
function zusammenhaengend(cells: number[], island: Int16Array, tiles: Uint8Array, size: number, id: number,
  bx0: number, by0: number, bx1: number, by1: number) {
  if (!cells.length) return;
  const w = bx1 - bx0 + 3, h = by1 - by0 + 3, ox = bx0 - 1, oy = by0 - 1;
  const lab = new Int32Array(w * h).fill(-1), q = new Int32Array(w * h);
  const inside = (x: number, y: number) => x >= 0 && y >= 0 && x < size && y < size;
  const isMe = (x: number, y: number) => inside(x, y) && island[y * size + x] === id;
  // 1) Landstücke beschriften, das größte behalten
  let best = -1, bestN = 0, nl = 0;
  const sizes: number[] = [];
  for (const k of cells) {
    const x = k % size, y = (k / size) | 0, li = (y - oy) * w + x - ox;
    if (lab[li] >= 0) continue;
    let n = 0, qn = 0;
    lab[li] = nl; q[qn++] = li;
    for (let i = 0; i < qn; i++) {
      const c = q[i], cx = c % w, cy = (c / w) | 0; n++;
      for (const [dx, dy] of NB4) {
        const nx = cx + dx, ny = cy + dy;
        if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
        const ni = ny * w + nx;
        if (lab[ni] < 0 && isMe(nx + ox, ny + oy)) { lab[ni] = nl; q[qn++] = ni; }
      }
    }
    sizes.push(n);
    if (n > bestN) { bestN = n; best = nl; }
    nl++;
  }
  const keep: number[] = [];
  for (const k of cells) {
    const x = k % size, y = (k / size) | 0;
    if (lab[(y - oy) * w + x - ox] === best) keep.push(k);
    else { island[k] = -1; tiles[k] = T.Wasser; }
  }
  // 2) Wasser, das vom Rand des Rahmens aus erreichbar ist, ist Meer; der Rest liegt eingeschlossen
  const sea = new Uint8Array(w * h);
  let qn = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if ((x === 0 || y === 0 || x === w - 1 || y === h - 1) && !isMe(x + ox, y + oy)) { sea[y * w + x] = 1; q[qn++] = y * w + x; }
  }
  for (let i = 0; i < qn; i++) {
    const c = q[i], cx = c % w, cy = (c / w) | 0;
    for (const [dx, dy] of NB4) {
      const nx = cx + dx, ny = cy + dy;
      if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
      const ni = ny * w + nx;
      if (!sea[ni] && !isMe(nx + ox, ny + oy)) { sea[ni] = 1; q[qn++] = ni; }
    }
  }
  // eingeschlossene Wasserlöcher: zusammenhängende Stücke zählen, kleine füllen
  const done = new Uint8Array(w * h);
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    const li = y * w + x;
    if (sea[li] || done[li] || isMe(x + ox, y + oy) || !inside(x + ox, y + oy)) continue;
    let n = 0; qn = 0; q[qn++] = li; done[li] = 1;
    for (let i = 0; i < qn; i++) {
      const c = q[i], cx = c % w, cy = (c / w) | 0; n++;
      for (const [dx, dy] of NB4) {
        const nx = cx + dx, ny = cy + dy, ni = ny * w + nx;
        if (!done[ni] && !sea[ni] && !isMe(nx + ox, ny + oy)) { done[ni] = 1; q[qn++] = ni; }
      }
    }
    if (n >= 40) continue;
    for (let i = 0; i < qn; i++) {
      const c = q[i], k = ((c / w) | 0) * size + oy * size + (c % w) + ox;
      if (island[k] < 0) { island[k] = id; tiles[k] = T.Gras; keep.push(k); }
    }
  }
  cells.length = 0;
  for (const k of keep) cells.push(k);
}
const NB4: readonly [number, number][] = [[1, 0], [-1, 0], [0, 1], [0, -1]];

/**
 * Welt aus der Startzahl erzeugen: fünf Größenklassen wie im Vorbild, Zahl der Inseln je nach Weltgröße.
 * Gleiche Startzahl und Größe ergeben immer dieselbe Welt.
 */
export function generateWorld(seed: number, size = WORLD_SIZE): World {
  const r = rng(seed);
  const tiles = new Uint8Array(size * size);
  const island = new Int16Array(size * size).fill(-1);
  /** Felder in Sund-Nähe einer schon fertigen Insel: dort bekommt keine andere Insel Land */
  const near = new Uint8Array(size * size);
  const islands: Island[] = [];
  const margin = 16;
  // Startecken für Schiffe (im freien Meer)
  const starts: [number, number][] = [[8, size - 9], [size - 9, size - 9], [size - 9, 8], [8, 8]];

  // Inseln planen: erst die großen, dann die kleineren (die Zahl wächst mit der Fläche der Welt)
  const f = (size / WORLD_SIZE) ** 2;
  const plan: { r: number; g: Groesse }[] = [];
  for (const k of GROESSEN) {
    const n = Math.max(1, Math.round(KLASSEN[k].anzahl * f));
    // Radius aus der Fläche: Land ≈ 2,64 × r² (rundliche Form mit zufälligem Rand)
    for (let i = 0; i < n; i++) plan.push({ r: Math.sqrt(KLASSEN[k].land / 2.64) * (0.93 + r() * 0.14), g: k });
  }
  const centers: { x: number; y: number; r: number }[] = [];
  for (const p of plan) {
    for (let tries = 0; tries < 400; tries++) {
      const x = margin + p.r + r() * (size - 2 * margin - 2 * p.r);
      const y = margin + p.r + r() * (size - 2 * margin - 2 * p.r);
      const ok = centers.every((c) => Math.hypot(c.x - x, c.y - y) > c.r + p.r + 9)
        && starts.every(([sx, sy]) => Math.hypot(sx - x, sy - y) > p.r * 1.3 + 12);
      if (ok) { centers.push({ x, y, r: p.r }); break; }
    }
  }

  const shapeA = valueNoise(seed + 1, 7);
  const shapeB = valueNoise(seed + 2, 3);
  const shapeC = valueNoise(seed + 4, 9);
  const woodN = valueNoise(seed + 3, 6);
  centers.forEach((c, id) => {
    const rad = c.r;
    const bx0 = Math.max(1, Math.floor(c.x - rad * 1.5)), bx1 = Math.min(size - 2, Math.ceil(c.x + rad * 1.5));
    const by0 = Math.max(1, Math.floor(c.y - rad * 1.5)), by1 = Math.min(size - 2, Math.ceil(c.y + rad * 1.5));
    // Form: Kreis, durch Rauschen verformt; leicht gestreckt und gedreht. Große Inseln bekommen dazu
    // breite Buchten und Landzungen (grobes Rauschen, das mit der Insel mitwächst).
    const stretch = 0.75 + r() * 0.5, rot = r() * Math.PI;
    const cs = Math.cos(rot), sn = Math.sin(rot);
    const sc = Math.min(1, 16 / rad), bay = Math.min(0.34, Math.max(0, (rad - 14) * 0.012));
    const cells: number[] = [];
    for (let y = by0; y <= by1; y++) for (let x = bx0; x <= bx1; x++) {
      const k = y * size + x;
      if (island[k] >= 0 || near[k]) continue;
      const dx = x + 0.5 - c.x, dy = y + 0.5 - c.y;
      const u = (dx * cs + dy * sn) * stretch, v = (-dx * sn + dy * cs) / stretch;
      const d = Math.hypot(u, v) / rad;
      const n = shapeA(x + id * 31, y) * 0.55 + shapeB(x, y + id * 17) * 0.3 + (shapeC((x + id * 47) * sc, (y + id * 23) * sc) - 0.5) * bay * 2;
      if (d < 0.68 + n * 0.55) { island[k] = id; tiles[k] = T.Gras; cells.push(k); }
    }
    zusammenhaengend(cells, island, tiles, size, id, bx0, by0, bx1, by1);
    // Sund freihalten: rund um das neue Land bekommt keine spätere Insel Land
    for (const k of cells) {
      const x = k % size, y = (k / size) | 0;
      for (let j = -SUND; j <= SUND; j++) for (let i = -SUND; i <= SUND; i++) {
        const xx = x + i, yy = y + j;
        if (xx >= 0 && yy >= 0 && xx < size && yy < size) near[yy * size + xx] = 1;
      }
    }
    // Klasse nach der tatsächlichen Fläche; zu kleine Inseln verschwinden wieder
    const g = klasseNachFlaeche(cells.length);
    if (!g) {
      for (const k of cells) { island[k] = -1; tiles[k] = T.Wasser; }
      islands.push({ id, name: '', x0: 0, y0: 0, x1: -1, y1: -1, cx: c.x, cy: c.y, groesse: 'sehrklein', klima: 'nord', frucht: {}, erz: 0, gold: 0, land: 0, erzStart: 0, erzDeep: 0 });
      return;
    }
    const K = KLASSEN[g];
    // Berge: große Inseln mehrere und höhere, sehr kleine manchmal keinen (dafür eher mit Gold)
    const peaks = K.berge[0] + (r() < K.berge[1] ? 1 : 0);
    const peakPos: [number, number, number][] = [];
    for (let i = 0; i < peaks; i++) {
      const ang = r() * Math.PI * 2, dist = rad * (0.15 + r() * 0.4);
      peakPos.push([c.x + Math.cos(ang) * dist, c.y + Math.sin(ang) * dist, K.bergR[0] + r() * K.bergR[1]]);
    }
    for (const k of cells) {
      const x = k % size, y = (k / size) | 0;
      for (const [px, py, pr] of peakPos) if (Math.hypot(x + 0.5 - px, y + 0.5 - py) + shapeB(x * 2, y * 2) * 1.5 < pr) tiles[k] = T.Berg;
      if (tiles[k] === T.Gras && woodN(x + id * 13, y) > 0.5) tiles[k] = T.Wald;
    }
    const isl: Island = {
      id, name: '', x0: bx0, y0: by0, x1: bx1, y1: by1, cx: c.x, cy: c.y, groesse: g,
      klima: c.y < size / 2 ? 'nord' : 'sued', frucht: {}, erz: 0, gold: 0, land: cells.length, erzStart: 0, erzDeep: 0,
    };
    // Fruchtbarkeit: Pflanzen des eigenen Klimas (kleine Inseln mehr und öfter 100 %), manchmal eine fremde mit 50 %
    const own = (Object.keys(PFLANZEN) as Pflanze[]).filter((p) => PFLANZEN[p].klima === isl.klima);
    const other = (Object.keys(PFLANZEN) as Pflanze[]).filter((p) => PFLANZEN[p].klima !== isl.klima);
    const n = K.pflanzen[0] + (r() < K.pflanzen[1] ? 1 : 0);
    const big = groesseRang(g) >= 4;
    own.sort(() => r() - 0.5).slice(0, n).forEach((p, i) => { isl.frucht[p] = (i === 0 && !big) || r() < K.voll ? 100 : 50; });
    if (r() < K.fremd) isl.frucht[other[Math.floor(r() * other.length)]] = 50;
    // Vorkommen im Berg: Gold selten auf großen, öfter auf kleinen Inseln; sonst meist Erz
    if (peaks > 0) {
      if (r() < K.gold) isl.gold = 1;
      else if (r() < 0.7) isl.erz = r() < 0.5 ? 240 : 80;
    }
    islands.push(isl);
  });

  // Strand: Land direkt am Wasser
  const copy = tiles.slice();
  for (let y = 1; y < size - 1; y++) for (let x = 1; x < size - 1; x++) {
    const k = y * size + x;
    if (island[k] < 0 || copy[k] === T.Berg) continue;
    let coast = false;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (island[(y + j) * size + x + i] < 0) coast = true;
    if (coast) tiles[k] = T.Sand;
  }
  // Inselgrenzen auf tatsächliches Land eingrenzen
  for (const isl of islands) {
    if (!isl.land) continue;
    let a = size, b = size, c = -1, d = -1, land = 0;
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
      if (island[y * size + x] !== isl.id) continue;
      land++; a = Math.min(a, x); b = Math.min(b, y); c = Math.max(c, x); d = Math.max(d, y);
    }
    Object.assign(isl, { x0: a, y0: b, x1: c, y1: d, land });
  }
  // entfernte Inseln aus der Liste nehmen, IDs neu vergeben; Namen gemischt (sie verraten nichts über die Größe)
  const keep = islands.filter((i) => i.land > 0);
  const remap = new Map(keep.map((i, n) => [i.id, n]));
  for (let k = 0; k < island.length; k++) if (island[k] >= 0) island[k] = remap.get(island[k]) ?? -1;
  const rn = rng(seed + 77);
  const names = [...NAMEN, ...NAMEN2].sort(() => rn() - 0.5);
  keep.forEach((i, n) => { i.id = n; i.name = names[n % names.length] + (n >= names.length ? ` ${Math.floor(n / names.length) + 1}` : ''); });
  const hasBerg = (i: Island) => { for (let y = i.y0; y <= i.y1; y++) for (let x = i.x0; x <= i.x1; x++) if (island[y * size + x] === i.id && tiles[y * size + x] === T.Berg) return true; return false; };
  for (const i of keep) if (!hasBerg(i)) { i.erz = 0; i.gold = 0; }
  // Ab hier nur noch Eigenschaften der Inseln (keine Kacheln mehr) – mit eigenem Zufall
  finishIslands(keep, starts[0], hasBerg, rng(seed + 9001));
  return { size, tiles, island, islands: keep, starts };
}

/** alte Regel (bis Spielstand-Version 3): die nächste mittlere/große Berginsel bekommt Erz, wenn sie weder Erz noch Gold hat */
function legacyIslands(islands: Island[], [sx, sy]: [number, number], hasBerg: (i: Island) => boolean) {
  const near = islands.filter((i) => i.groesse !== 'klein' && hasBerg(i)).sort((p, q) => Math.hypot(p.cx - sx, p.cy - sy) - Math.hypot(q.cx - sx, q.cy - sy))[0];
  if (near && !near.erz && !near.gold) near.erz = 240;
  if (near) near.heimat = true;
  for (const i of islands) { i.erzStart = i.erz; i.erzDeep = i.erz * 2; }
}

/**
 * Heimatinsel, Gold-Garantie und Erzmengen festlegen.
 * Heimat = die nächste mindestens mittelgroße Insel mit Berg; sie hat sicher Erz (sonst bekommt sie ein
 * großes Vorkommen, ein Goldvorkommen dort wandert dann auf eine kleine Insel) und mindestens eine
 * Pflanze auf 100 %. Gibt es nirgends Gold, bekommt eine kleine Berginsel welches.
 */
function finishIslands(islands: Island[], [sx, sy]: [number, number], hasBerg: (i: Island) => boolean, r: () => number) {
  const far = (i: Island) => Math.hypot(i.cx - sx, i.cy - sy);
  const cands = islands.filter((i) => groesseRang(i.groesse) >= 3 && hasBerg(i)).sort((p, q) => far(p) - far(q));
  let home: Island | undefined = cands[0];
  if (home && !home.erz) { home.erz = 240; home.gold = 0; }
  home ??= islands.filter((i) => groesseRang(i.groesse) >= 3).sort((p, q) => far(p) - far(q))[0] ?? islands.slice().sort((p, q) => far(p) - far(q))[0];
  if (home) {
    home.heimat = true;
    if (!Object.values(home.frucht).some((v) => v === 100)) {
      // die beste vorhandene Pflanze des eigenen Klimas auf 100 % – sonst eine neue
      const own = (Object.keys(PFLANZEN) as Pflanze[]).filter((p) => PFLANZEN[p].klima === home!.klima);
      const have = own.filter((p) => (home!.frucht[p] ?? 0) > 0);
      const pick = have.length ? have[0] : own[Math.floor(r() * own.length)];
      home.frucht[pick] = 100;
    }
  }
  // Gold-Garantie: ohne Gold gäbe es keinen Schmuck (nur teuer beim Händler)
  if (!islands.some((i) => i.gold)) {
    const small = islands.filter((i) => i !== home && hasBerg(i));
    const klein = small.filter((i) => groesseRang(i.groesse) <= 2);
    const pool = [klein.filter((i) => !i.erz), klein, small].find((l) => l.length) ?? [];
    const g = pool[Math.floor(r() * pool.length)];
    if (g) { g.gold = 1; g.erz = 0; }
  }
  // Erzmengen: die tiefe Mine baut danach noch das Doppelte ab; manche Vorkommen werden nie leer
  for (const i of islands) {
    i.erzStart = i.erz;
    i.erzDeep = i.erz * 2;
    if (i.erz > 0 && r() < ERZ_ENDLOS) i.erzEndlos = true;
  }
}

/** Kurzer Text zu den Vorkommen im Berg */
export function depositText(i: Island): string {
  if (i.gold) return 'Gold ⭐';
  const big = (i.erzStart || i.erz) >= 200 ? 'groß' : 'klein';
  if (i.erzEndlos && (i.erzStart || i.erz)) return 'Erz (unerschöpflich)';
  if (i.erz > 0) return `Erz (${big}, noch ${Math.floor(i.erz)} t)`;
  if (i.erzStart > 0) return i.erzDeep > 0 ? 'Erz (oben erschöpft)' : 'Erz (erschöpft)';
  return 'keins';
}

/**
 * ALTE Welterzeugung (drei Größenklassen, 240 × 240 Felder) – nur noch für Spielstände der Version 3, deren
 * Inseln beim Laden aus der Startzahl neu berechnet werden. NICHT ÄNDERN, sonst bekommen alte Stände andere Inseln.
 * legacy = so, wie Spielstände bis Version 3 ihre Inseln bekamen
 * (dieselbe Landschaft, aber die alte Startinsel-Regel, kein Gold-Ausgleich, keine endlosen Vorkommen).
 */
export function generateWorldV1(seed: number, size = LEGACY_SIZE, legacy = false): World {
  const r = rng(seed);
  const tiles = new Uint8Array(size * size);
  const island = new Int16Array(size * size).fill(-1);
  const islands: Island[] = [];
  const margin = 14;
  // Startecken für Schiffe (im freien Meer)
  const starts: [number, number][] = [[8, size - 9], [size - 9, size - 9], [size - 9, 8], [8, 8]];

  // Inselzentren platzieren: erst große, dann mittlere, dann kleine
  const plan: { r: number; g: Groesse3 }[] = [];
  // Größen so, dass jede Insel eine echte Siedlung trägt (Mindestgröße wird unten geprüft)
  for (let i = 0; i < 3; i++) plan.push({ r: 27 + r() * 7, g: 'gross' });
  for (let i = 0; i < 6; i++) plan.push({ r: 17 + r() * 5, g: 'mittel' });
  for (let i = 0; i < 5; i++) plan.push({ r: 12 + r() * 2.5, g: 'klein' });
  const centers: { x: number; y: number; r: number; g: Groesse3 }[] = [];
  for (const p of plan) {
    for (let tries = 0; tries < 300; tries++) {
      const x = margin + p.r + r() * (size - 2 * margin - 2 * p.r);
      const y = margin + p.r + r() * (size - 2 * margin - 2 * p.r);
      const ok = centers.every((c) => Math.hypot(c.x - x, c.y - y) > c.r + p.r + 7)
        && starts.every(([sx, sy]) => Math.hypot(sx - x, sy - y) > p.r * 1.3 + 10);
      if (ok) { centers.push({ x, y, ...p }); break; }
    }
  }

  const shapeA = valueNoise(seed + 1, 7);
  const shapeB = valueNoise(seed + 2, 3);
  const woodN = valueNoise(seed + 3, 6);
  centers.forEach((c, id) => {
    const rad = c.r;
    const x0 = Math.max(1, Math.floor(c.x - rad * 1.5)), x1 = Math.min(size - 2, Math.ceil(c.x + rad * 1.5));
    const y0 = Math.max(1, Math.floor(c.y - rad * 1.5)), y1 = Math.min(size - 2, Math.ceil(c.y + rad * 1.5));
    // Form: Kreis, durch Rauschen verformt; leicht gestreckt und gedreht
    const stretch = 0.75 + r() * 0.5, rot = r() * Math.PI;
    const cs = Math.cos(rot), sn = Math.sin(rot);
    const cells: number[] = [];
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const dx = x + 0.5 - c.x, dy = y + 0.5 - c.y;
      const u = (dx * cs + dy * sn) * stretch, v = (-dx * sn + dy * cs) / stretch;
      const d = Math.hypot(u, v) / rad;
      const n = shapeA(x + id * 31, y) * 0.55 + shapeB(x, y + id * 17) * 0.3;
      if (d < 0.68 + n * 0.55 && island[y * size + x] < 0) {
        const k = y * size + x;
        island[k] = id; tiles[k] = T.Gras; cells.push(k);
      }
    }
    // Berge: große/mittlere Inseln meist, kleine manchmal (dafür eher mit Gold)
    const peaks = c.g === 'gross' ? 2 + (r() < 0.5 ? 1 : 0) : c.g === 'mittel' ? 1 + (r() < 0.3 ? 1 : 0) : (r() < 0.75 ? 1 : 0);
    const peakPos: [number, number, number][] = [];
    for (let i = 0; i < peaks; i++) {
      const ang = r() * Math.PI * 2, dist = rad * (0.15 + r() * 0.35);
      peakPos.push([c.x + Math.cos(ang) * dist, c.y + Math.sin(ang) * dist, c.g === 'klein' ? 2.6 + r() : c.g === 'mittel' ? 3.2 + r() * 1.6 : 4 + r() * 2.5]);
    }
    for (const k of cells) {
      const x = k % size, y = (k / size) | 0;
      for (const [px, py, pr] of peakPos) if (Math.hypot(x + 0.5 - px, y + 0.5 - py) + shapeB(x * 2, y * 2) * 1.5 < pr) tiles[k] = T.Berg;
      if (tiles[k] === T.Gras && woodN(x + id * 13, y) > 0.5) tiles[k] = T.Wald;
    }
    const isl: Island = {
      id, name: NAMEN[id % NAMEN.length], x0, y0, x1, y1, cx: c.x, cy: c.y, groesse: c.g,
      klima: c.y < size / 2 ? 'nord' : 'sued', frucht: {}, erz: 0, gold: 0, land: cells.length, erzStart: 0, erzDeep: 0,
    };
    // Fruchtbarkeit: 2–3 Pflanzen des eigenen Klimas, selten eine fremde mit 50 %
    const own = (Object.keys(PFLANZEN) as Pflanze[]).filter((p) => PFLANZEN[p].klima === isl.klima);
    const other = (Object.keys(PFLANZEN) as Pflanze[]).filter((p) => PFLANZEN[p].klima !== isl.klima);
    const n = c.g === 'gross' ? 1 + (r() < 0.4 ? 1 : 0) : c.g === 'mittel' ? 2 : 2 + (r() < 0.6 ? 1 : 0);
    const full = c.g === 'gross' ? 0.3 : c.g === 'mittel' ? 0.55 : 0.85; // Chance auf 100 %
    own.sort(() => r() - 0.5).slice(0, n).forEach((p, i) => { isl.frucht[p] = (i === 0 && c.g !== 'gross') || r() < full ? 100 : 50; });
    if (r() < (c.g === 'klein' ? 0.4 : 0.2)) isl.frucht[other[Math.floor(r() * other.length)]] = 50;
    // Vorkommen im Berg
    if (peaks > 0) {
      const goldChance = c.g === 'klein' ? 0.5 : c.g === 'mittel' ? 0.15 : 0.04;
      if (r() < goldChance) isl.gold = 1;
      else if (r() < 0.7) isl.erz = r() < 0.5 ? 240 : 80;
    }
    islands.push(isl);
  });

  // Mindestgröße: Inseln, die zu klein geraten sind, verschwinden wieder
  const MIN = { klein: 320, mittel: 650, gross: 1500 } as const;
  for (const isl of islands) {
    let n = 0;
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) if (island[y * size + x] === isl.id) n++;
    if (n < MIN[isl.groesse as Groesse3]) {
      for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
        const k = y * size + x;
        if (island[k] === isl.id) { island[k] = -1; tiles[k] = T.Wasser; }
      }
      isl.land = 0;
    }
  }

  // Strand: Land direkt am Wasser
  const copy = tiles.slice();
  for (let y = 1; y < size - 1; y++) for (let x = 1; x < size - 1; x++) {
    const k = y * size + x;
    if (island[k] < 0 || copy[k] === T.Berg) continue;
    let coast = false;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (island[(y + j) * size + x + i] < 0) coast = true;
    if (coast) tiles[k] = T.Sand;
  }
  // Inselgrenzen auf tatsächliches Land eingrenzen
  for (const isl of islands) {
    let a = size, b = size, c = -1, d = -1, land = 0;
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
      if (island[y * size + x] !== isl.id) continue;
      land++; a = Math.min(a, x); b = Math.min(b, y); c = Math.max(c, x); d = Math.max(d, y);
    }
    Object.assign(isl, { x0: a, y0: b, x1: c, y1: d, land });
  }
  // entfernte Inseln aus der Liste nehmen und IDs neu vergeben
  const keep = islands.filter((i) => i.land > 0);
  const remap = new Map(keep.map((i, n) => [i.id, n]));
  for (let k = 0; k < island.length; k++) if (island[k] >= 0) island[k] = remap.get(island[k]) ?? -1;
  keep.forEach((i, n) => { i.id = n; i.name = NAMEN[n % NAMEN.length]; });
  islands.length = 0;
  islands.push(...keep);
  const hasBerg = (i: Island) => { for (let y = i.y0; y <= i.y1; y++) for (let x = i.x0; x <= i.x1; x++) if (island[y * size + x] === i.id && tiles[y * size + x] === T.Berg) return true; return false; };
  for (const i of islands) if (!hasBerg(i)) { i.erz = 0; i.gold = 0; }
  // Ab hier nur noch Eigenschaften der Inseln (keine Kacheln mehr) – mit eigenem Zufall,
  // damit die Landschaft für dieselbe Startzahl genau gleich bleibt wie früher.
  if (legacy) legacyIslands(islands, starts[0], hasBerg);
  else finishIslands(islands, starts[0], hasBerg, rng(seed + 9001));
  return { size, tiles, island, islands, starts };
}
