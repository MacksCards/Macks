// Macht aus den fein gebackenen Figuren (public/models/figuren/<id>.glb, <id>-fern.glb, <id>.json) die sparsame
// Spielfassung fürs iPhone: public/models/figuren/spiel/<id>.glb – eine Datei mit naher und ferner Form, kleineren
// Bildern, dichter gepackten Punkten und ausgedünnten Bewegungen – und trägt sie in public/models/manifest.json ein.
//
//   node scripts/figuren-spielfassung.mjs [id …] [--bild=512] [--orm=256] [--fern=128]     (ohne id: alle)
//
// Braucht Python mit numpy und Pillow (PYTHON=… oder BLENDER_PY=…, sonst python3) nur zum Verkleinern der Bilder.
// Zusatzteile (Axt, Last …) werden fest in dasselbe Netz gelegt und mit einer Nummer versehen (_TEIL) – so bleibt es bei
// einem Zeichenaufruf je Art, und das Spiel blendet sie je Figur ein oder aus.
import { readFileSync, writeFileSync, existsSync, readdirSync, mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { MeshoptEncoder } from 'meshoptimizer';

const HIER = dirname(fileURLToPath(import.meta.url));
const ORDNER = resolve(HIER, '../public/models/figuren'), ZIEL = join(ORDNER, 'spiel');
const LISTE = resolve(HIER, '../public/models/manifest.json');
const args = process.argv.slice(2);
const opt = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const BILD = Number(opt.bild ?? 512), ORM = Number(opt.orm ?? 256), FERN = Number(opt.fern ?? 128);
/** so weit darf ein Gelenk beim Ausdünnen der Bewegungen höchstens danebenliegen (Mensch = 1,0 hoch) */
const FEHLER = 0.0012;
/** Zucken von Ohr, Schwanz, Lid und Feder ist so schnell und klein, dass man die Ungenauigkeit nicht sieht */
const LOCKER = /^(ohr|schwanz|lid|feder)/, LOCKER_FAKTOR = 8;
let ids = args.filter((a) => !a.startsWith('--'));
if (!ids.length) ids = readdirSync(ORDNER).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)).sort();
await MeshoptEncoder.ready;
mkdirSync(ZIEL, { recursive: true });

// ---------- kleine Rechenhilfen (Matrizen spaltenweise wie in glTF) ----------
const mul = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
const trs = (t = [0, 0, 0], q = [0, 0, 0, 1], s = [1, 1, 1]) => {
  const [x, y, z, w] = q;
  return [(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0, 2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0,
    2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0, t[0], t[1], t[2], 1];
};
/** Umkehrung einer Matrix ohne Perspektive */
const inv = (m) => {
  const [a, b, c, , d, e, f, , g, h, i, , x, y, z] = m;
  const A = e * i - f * h, B = f * g - d * i, C = d * h - e * g, D = 1 / (a * A + b * B + c * C);
  const r = [A * D, (c * h - b * i) * D, (b * f - c * e) * D, 0, B * D, (a * i - c * g) * D, (c * d - a * f) * D, 0, C * D, (b * g - a * h) * D, (a * e - b * d) * D, 0];
  return [...r, -(r[0] * x + r[4] * y + r[8] * z), -(r[1] * x + r[5] * y + r[9] * z), -(r[2] * x + r[6] * y + r[10] * z), 1];
};
const punkt = (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]];
const richt = (m, p) => { const v = [m[0] * p[0] + m[4] * p[1] + m[8] * p[2], m[1] * p[0] + m[5] * p[1] + m[9] * p[2], m[2] * p[0] + m[6] * p[1] + m[10] * p[2]], l = Math.hypot(...v) || 1; return v.map((x) => x / l); };

// ---------- GLB lesen ----------
function lies(datei) {
  const b = readFileSync(datei);
  const n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n).toString()), bin = b.subarray(20 + n + 8);
  const ART = { 5120: [Int8Array, 127], 5121: [Uint8Array, 255], 5122: [Int16Array, 32767], 5123: [Uint16Array, 65535], 5125: [Uint32Array, 1], 5126: [Float32Array, 1] };
  const BREIT = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
  /** Werte als Zahlen (normierte Ganzzahlen schon in 0..1) */
  const werte = (i) => {
    const a = j.accessors[i], bv = j.bufferViews[a.bufferView], [T, max] = ART[a.componentType], w = BREIT[a.type], g = T.BYTES_PER_ELEMENT;
    const start = (bv.byteOffset ?? 0) + (a.byteOffset ?? 0), schritt = bv.byteStride ?? w * g;
    const o = new Float64Array(a.count * w), dv = new DataView(bin.buffer, bin.byteOffset);
    const hol = { 5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' }[a.componentType];
    for (let k = 0; k < a.count; k++) for (let c = 0; c < w; c++) { const v = dv[hol](start + k * schritt + c * g, true); o[k * w + c] = a.normalized ? v / max : v; }
    return { w, n: a.count, d: o };
  };
  const eltern = new Map(); j.nodes.forEach((k, i) => (k.children ?? []).forEach((c) => eltern.set(c, i)));
  const lokal = j.nodes.map((k) => k.matrix ?? trs(k.translation, k.rotation, k.scale));
  const welt = (i, l = lokal) => { let m = l[i]; for (let p = eltern.get(i); p !== undefined; p = eltern.get(p)) m = mul(l[p], m); return m; };
  const bild = (tex) => { const t = j.textures[tex.index], im = j.images[t.extensions?.EXT_texture_webp?.source ?? t.source], bv = j.bufferViews[im.bufferView]; return bin.subarray(bv.byteOffset ?? 0, (bv.byteOffset ?? 0) + bv.byteLength); };
  return { j, werte, eltern, lokal, welt, bild };
}

/**
 * Alle Netze einer Datei als eins: Körper mit Skelett, Zusatzteile und starre Teile fest an ihrem Knochen.
 * `gelenke` = Namen der Knochen in der Reihenfolge der nahen Fassung (die ferne wird darauf umgerechnet).
 */
function netz(G, skelett, teile) {
  const { j, werte, eltern, welt } = G;
  const P = [], N = [], U = [], T = [], C = [], J = [], W = [], E = [], I = [];
  let farbe = false;
  j.nodes.forEach((k, ni) => {
    if (k.mesh === undefined) return;
    const haut = k.skin !== undefined ? j.skins[k.skin].joints.map((g) => skelett.nr.get(j.nodes[g].name)) : null;
    // starres Teil: hängt am nächsten Knochen darüber
    let M = null, an = 0;
    if (!haut) {
      let p = ni; while (p !== undefined && !(skelett.nr.has(j.nodes[p].name) && skelett.knoten[skelett.nr.get(j.nodes[p].name)] === j.nodes[p].name && (p !== ni || !skelett.echt))) p = eltern.get(p);
      if (p === undefined) { an = 0; M = mul(skelett.bind[0], welt(ni)); } else { an = skelett.nr.get(j.nodes[p].name); M = mul(mul(skelett.bind[an], inv(welt(p))), welt(ni)); }
    }
    const teil = haut ? 0 : teile.indexOf(k.name) + 1;
    for (const p of j.meshes[k.mesh].primitives) {
      const a = Object.fromEntries(Object.entries(p.attributes).map(([n2, i]) => [n2, werte(i)]));
      const basis = P.length / 3, n = a.POSITION.n;
      for (let i = 0; i < n; i++) {
        let po = [...a.POSITION.d.subarray(i * 3, i * 3 + 3)], no = [...a.NORMAL.d.subarray(i * 3, i * 3 + 3)], ta = a.TANGENT ? [...a.TANGENT.d.subarray(i * 4, i * 4 + 4)] : [1, 0, 0, 1];
        if (M) { po = punkt(M, po); no = richt(M, no); ta = [...richt(M, ta), ta[3]]; }
        P.push(...po); N.push(...no); T.push(...ta); U.push(a.TEXCOORD_0.d[i * 2], a.TEXCOORD_0.d[i * 2 + 1]);
        if (a.COLOR_0) { farbe = true; const w = a.COLOR_0.w; C.push(a.COLOR_0.d[i * w], a.COLOR_0.d[i * w + 1], a.COLOR_0.d[i * w + 2], w > 3 ? a.COLOR_0.d[i * w + 3] : 1); } else C.push(1, 1, 1, 1);
        if (haut) { for (let c = 0; c < 4; c++) { J.push(haut[a.JOINTS_0.d[i * 4 + c]]); W.push(a.WEIGHTS_0.d[i * 4 + c]); } } else { J.push(an, 0, 0, 0); W.push(1, 0, 0, 0); }
        E.push(teil);
      }
      const ix = werte(p.indices).d;
      for (const i of ix) I.push(basis + i);
    }
  });
  return { P, N, U, T, C, J, W, E, I, farbe };
}

/** Skelett: Knochen in fester Reihenfolge mit Grundstellung. Ohne Skelett in der Datei zählt jeder Knoten als Knochen. */
function skelettVon(G) {
  const { j, werte, welt } = G;
  const s = j.skins?.[0];
  const g = s ? s.joints : j.nodes.map((_, i) => i);
  const knoten = g.map((i) => j.nodes[i].name ?? `knoten${i}`);
  const ibm = s ? werte(s.inverseBindMatrices).d : null;
  const umkehr = g.map((i, k) => (ibm ? [...ibm.subarray(k * 16, k * 16 + 16)] : inv(welt(i))));
  return { echt: !!s, gelenke: g, knoten, nr: new Map(knoten.map((n, i) => [n, i])), umkehr, bind: umkehr.map(inv) };
}

// ---------- GLB schreiben ----------
class Schreiber {
  constructor() { this.st = []; this.len = 0; this.bv = []; this.acc = []; }
  /** Bytes anhängen; mit anzahl/schritt gepackt (meshopt) */
  stueck(u8, o = {}) {
    let d = u8, e;
    if (o.modus) {
      const p = MeshoptEncoder.encodeGltfBuffer(u8, o.anzahl, o.schritt, o.modus, 0);
      if (p.length < u8.length) { d = p; e = { buffer: 0, byteLength: p.length, byteStride: o.schritt, count: o.anzahl, mode: o.modus }; }
    }
    const v = { buffer: e ? 1 : 0, byteOffset: e ? (this.roh = ((this.roh ?? 0) + 3) & ~3) : this.len, byteLength: u8.length };
    if (e) { this.roh += u8.length; e.byteOffset = this.len; v.extensions = { EXT_meshopt_compression: e }; }
    if (o.modus === 'ATTRIBUTES') v.byteStride = o.schritt;
    if (o.ziel) v.target = o.ziel;
    this.bv.push(v); this.st.push(Buffer.from(d)); this.len += d.length;
    const f = (4 - (this.len % 4)) % 4; if (f) { this.st.push(Buffer.alloc(f)); this.len += f; }
    return this.bv.length - 1;
  }
  werte(arr, type, componentType, o = {}) {
    const w = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 }[type], n = arr.length / w;
    const u8 = new Uint8Array(arr.buffer, arr.byteOffset, arr.byteLength);
    const a = { bufferView: this.stueck(u8, { ...o, anzahl: n, schritt: w * arr.BYTES_PER_ELEMENT }), componentType, count: n, type };
    if (o.normiert) a.normalized = true;
    if (o.grenzen) { a.min = Array(w).fill(1e9); a.max = Array(w).fill(-1e9); for (let i = 0; i < arr.length; i++) { a.min[i % w] = Math.min(a.min[i % w], arr[i]); a.max[i % w] = Math.max(a.max[i % w], arr[i]); } }
    this.acc.push(a); return this.acc.length - 1;
  }
}
const s8 = (v) => Math.max(-127, Math.min(127, Math.round(v * 127)));
/** Gewichte auf 0..255 runden, Summe genau 255 */
function gewicht255(w) {
  const s = w.reduce((a, b) => a + b, 0) || 1, r = w.map((x) => Math.round((x / s) * 255));
  let d = 255 - r.reduce((a, b) => a + b, 0), i = r.indexOf(Math.max(...r)); r[i] += d; return r;
}
function netzSchreiben(S, N, material, name) {
  const n0 = N.P.length / 3;
  // Dreiecke und Punkte so ordnen, dass Grafikkarte und Packung gut damit zurechtkommen (I wird dabei umgeschrieben)
  const I = new Uint32Array(N.I), [neu, n] = MeshoptEncoder.reorderMesh(I, true, true);
  const pos = new Float32Array(n * 3), nor = new Int8Array(n * 4), tan = new Int8Array(n * 4), uv = new Uint16Array(n * 2), col = new Uint8Array(n * 4), jo = new Uint8Array(n * 4), we = new Uint8Array(n * 4), te = new Uint8Array(n * 4);
  const uvOk = N.U.every((v) => v >= 0 && v <= 1);
  const uvf = uvOk ? null : new Float32Array(n * 2);
  for (let i = 0; i < n0; i++) {
    const k = neu[i]; if (k === 0xffffffff) continue;
    for (let c = 0; c < 3; c++) { pos[k * 3 + c] = N.P[i * 3 + c]; nor[k * 4 + c] = s8(N.N[i * 3 + c]); }
    for (let c = 0; c < 4; c++) { tan[k * 4 + c] = c < 3 ? s8(N.T[i * 4 + c]) : N.T[i * 4 + 3] < 0 ? -127 : 127; col[k * 4 + c] = Math.round(N.C[i * 4 + c] * 255); jo[k * 4 + c] = N.J[i * 4 + c]; }
    we.set(gewicht255(N.W.slice(i * 4, i * 4 + 4)), k * 4);
    for (let c = 0; c < 2; c++) { if (uvf) uvf[k * 2 + c] = N.U[i * 2 + c]; else uv[k * 2 + c] = Math.round(N.U[i * 2 + c] * 65535); }
    te[k * 4] = N.E[i];
  }
  // Punkte fein runden (1/16000 der Größe) – packt sich viel besser
  for (let i = 0; i < pos.length; i++) pos[i] = Math.round(pos[i] * 16384) / 16384;
  const A = { modus: 'ATTRIBUTES', ziel: 34962 }, a = {
    POSITION: S.werte(pos, 'VEC3', 5126, { ...A, grenzen: true }), NORMAL: S.werte(nor, 'VEC4', 5120, { ...A, normiert: true }), TANGENT: S.werte(tan, 'VEC4', 5120, { ...A, normiert: true }),
    TEXCOORD_0: uvf ? S.werte(uvf, 'VEC2', 5126, A) : S.werte(uv, 'VEC2', 5123, { ...A, normiert: true }),
    JOINTS_0: S.werte(jo, 'VEC4', 5121, A), WEIGHTS_0: S.werte(we, 'VEC4', 5121, { ...A, normiert: true }),
  };
  // NORMAL ist mit 4 Werten gespeichert (4-Byte-Schritt); glTF will 3 → Zahl der Werte richtigstellen, Schritt bleibt 4
  S.acc[a.NORMAL].type = 'VEC3';
  if (N.farbe) a.COLOR_0 = S.werte(col, 'VEC4', 5121, { ...A, normiert: true });
  if (N.E.some((e) => e > 0)) a._TEIL = S.werte(te, 'VEC4', 5121, A);
  const idx = n < 65536 ? new Uint16Array(I) : I;
  return { mesh: { name, primitives: [{ attributes: a, indices: S.werte(idx, 'SCALAR', n < 65536 ? 5123 : 5125, { modus: 'TRIANGLES', ziel: 34963 }), material }] }, dreiecke: I.length / 3, punkte: n };
}

// ---------- Bewegungen ausdünnen ----------
function clips(G, S, meta, reich) {
  const { j, werte, eltern, lokal } = G;
  const aus = [], info = [];
  const slerp = (a, b, t) => { let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]; const s = d < 0 ? -1 : 1; d *= s; const v = a.map((x, i) => x * (1 - t) + s * b[i] * t), l = Math.hypot(...v); return v.map((x) => x / l); };
  for (const an of j.animations ?? []) {
    const spuren = an.channels.filter((c) => c.target.path !== 'weights').map((c) => { const s = an.samplers[c.sampler]; return { knoten: c.target.node, art: c.target.path, t: werte(s.input).d, v: werte(s.output) }; });
    const dauer = Math.max(...spuren.map((s) => s.t[s.t.length - 1])), n = Math.max(...spuren.map((s) => s.t.length));
    const lese = (s, t) => { let i = 0; while (i < s.t.length - 2 && s.t[i + 1] <= t) i++; const w = s.v.w, a = [...s.v.d.subarray(i * w, i * w + w)]; if (s.t.length === 1) return a; const b = [...s.v.d.subarray(i * w + w, i * w + 2 * w)], f = Math.max(0, Math.min(1, (t - s.t[i]) / (s.t[i + 1] - s.t[i] || 1))); return s.art === 'rotation' ? slerp(a, b, f) : a.map((x, k) => x + (b[k] - x) * f); };
    /** Lage aller Knoten zur Zeit t */
    const lage = (t) => {
      const l = [...lokal], teil = new Map();
      for (const s of spuren) { const k = j.nodes[s.knoten]; if (!teil.has(s.knoten)) teil.set(s.knoten, { translation: k.translation, rotation: k.rotation, scale: k.scale }); teil.get(s.knoten)[s.art] = lese(s, t); }
      for (const [i, p] of teil) l[i] = trs(p.translation, p.rotation, p.scale);
      const w = new Map(); const geh = (i) => { if (w.has(i)) return w.get(i); const p = eltern.get(i), m = p === undefined ? l[i] : mul(geh(p), l[i]); w.set(i, m); return m; };
      return j.nodes.map((_, i) => geh(i));
    };
    // größter Schritt, bei dem kein Knochen (samt allem, was an ihm hängt) sichtbar danebenliegt
    const N = n - 1, voll = Array.from({ length: n }, (_, i) => lage((i / N) * dauer));
    const probe = (m, i) => { const r = reich.get(i) ?? 0; return r ? [...punkt(m, [0, r, 0]), ...punkt(m, [r, 0, 0])] : []; };
    let schritt = 1;
    for (const st of [6, 5, 4, 3, 2]) {
      const M = Math.max(2, Math.round(N / st)); let max = 0;
      const grob = Array.from({ length: M + 1 }, (_, i) => lage((i / M) * dauer).map(probe));
      for (let i = 0; i < n && max <= FEHLER; i++) { const x = (i / N) * M, a = Math.min(M - 1, Math.floor(x)), f = x - a; voll[i].forEach((m, k) => { const s = probe(m, k); for (let c = 0; c < s.length; c++) max = Math.max(max, Math.abs(s[c] - grob[a][k][c] * (1 - f) - grob[a + 1][k][c] * f) / (LOCKER.test(j.nodes[k].name ?? '') ? LOCKER_FAKTOR : 1)); }); }
      if (max <= FEHLER) { schritt = st; break; }
    }
    const M = Math.max(2, Math.round(N / schritt)), zeiten = Float32Array.from({ length: M + 1 }, (_, i) => (i / M) * dauer);
    const ein = S.werte(zeiten, 'SCALAR', 5126, { grenzen: true }), sampler = [], kanaele = [];
    for (const s of spuren) {
      const w = [...zeiten].map((t) => lese(s, t)), ruhe = j.nodes[s.knoten][s.art] ?? (s.art === 'rotation' ? [0, 0, 0, 1] : s.art === 'scale' ? [1, 1, 1] : [0, 0, 0]);
      if (w.every((v) => v.every((x, i) => Math.abs(x - ruhe[i]) < 2e-5))) continue; // bewegt sich gar nicht
      const flach = w.flat();
      const o = s.art === 'rotation' ? S.werte(Int16Array.from(flach, (x) => Math.max(-32767, Math.min(32767, Math.round(x * 32767)))), 'VEC4', 5122, { modus: 'ATTRIBUTES', normiert: true }) : S.werte(Float32Array.from(flach), 'VEC3', 5126, { modus: 'ATTRIBUTES' });
      delete S.bv[S.acc[o].bufferView].target;
      sampler.push({ input: ein, output: o, interpolation: 'LINEAR' }); kanaele.push({ sampler: sampler.length - 1, target: { node: s.knoten, path: s.art } });
    }
    aus.push({ name: an.name, samplers: sampler, channels: kanaele }); info.push(`${an.name} ${M + 1}`);
  }
  for (const b of meta.bewegungen ?? []) if (!(j.animations ?? []).some((a) => a.name === b.name)) console.warn(`  Achtung: Bewegung „${b.name}“ steht in der JSON-Datei, fehlt aber im Modell`);
  return { aus, info };
}

// ---------- los ----------
const tmp = mkdtempSync(join(tmpdir(), 'figuren-'));
const manifest = JSON.parse(readFileSync(LISTE, 'utf8'));
for (const id of ids) {
  const nahDatei = join(ORDNER, `${id}.glb`), fernDatei = join(ORDNER, `${id}-fern.glb`);
  if (!existsSync(nahDatei)) { console.warn(`${id}: ${nahDatei} fehlt – übersprungen`); continue; }
  const meta = JSON.parse(readFileSync(join(ORDNER, `${id}.json`), 'utf8'));
  const G = lies(nahDatei), F = existsSync(fernDatei) ? lies(fernDatei) : null;
  const sk = skelettVon(G), teile = Object.keys(meta.teile ?? {});
  if (F) { // gleiche Grundstellung? Sonst passen die Bewegungen nicht zur fernen Form
    const f = skelettVon(F);
    f.knoten.forEach((n, i) => { const k = sk.nr.get(n); if (f.echt && (k === undefined || f.umkehr[i].some((x, c) => Math.abs(x - sk.umkehr[k][c]) > 2e-3))) throw new Error(`${id}: Knochen „${n}“ der Fern-Fassung passt nicht zur nahen Fassung`); });
  }
  const S = new Schreiber();
  const N = netz(G, sk, teile);
  // wie weit reicht, was an einem Knochen hängt (Knoten → Abstand)? Ein Augenlid darf gröber laufen als ein Arm
  const reich = new Map();
  for (let i = 0; i < N.J.length; i++) if (N.W[i] > 0.4) { const g = N.J[i], v = i >> 2, m = sk.bind[g], r = Math.hypot(N.P[v * 3] - m[12], N.P[v * 3 + 1] - m[13], N.P[v * 3 + 2] - m[14]); const k = sk.gelenke[g]; reich.set(k, Math.max(reich.get(k) ?? 0, r)); }
  const nah = netzSchreiben(S, N, 0, 'nah');
  const fern = F ? netzSchreiben(S, netz(F, sk, teile), 1, 'fern') : null;
  // Bilder
  const auftrag = [], bilder = [];
  for (const [g, wie] of [[G, 'nah'], [F, 'fern']]) {
    if (!g) continue;
    const m = g.j.materials[0], p = m.pbrMetallicRoughness ?? {};
    for (const [art, tex, gr, q] of [['farbe', p.baseColorTexture, BILD, 86], ['normal', m.normalTexture, BILD, 88], ['orm', p.metallicRoughnessTexture ?? m.occlusionTexture, ORM, 80]]) {
      if (!tex) throw new Error(`${id}: Bild „${art}“ fehlt (${wie})`);
      const ein = join(tmp, `${id}-${wie}-${art}`), aus = ein + '.webp';
      writeFileSync(ein, g.bild(tex)); auftrag.push({ ein, aus, art, groesse: wie === 'fern' ? FERN : gr, guete: q }); bilder.push({ name: `${id}-${wie}-${art}`, aus });
    }
  }
  writeFileSync(join(tmp, 'auftrag.json'), JSON.stringify(auftrag));
  execFileSync(process.env.PYTHON ?? process.env.BLENDER_PY ?? 'python3', [join(HIER, 'figuren-bilder.py'), join(tmp, 'auftrag.json')], { stdio: 'inherit' });
  const images = bilder.map((b) => ({ name: b.name, mimeType: 'image/webp', bufferView: S.stueck(readFileSync(b.aus)) }));
  const { aus: animations, info } = clips(G, S, meta, reich);
  // Knoten: das Skelett bleibt, Netze der Teile sind jetzt im Körper
  const nodes = G.j.nodes.map((k) => { const { mesh, skin, ...r } = k; return r; });
  const gelenke = sk.gelenke;
  const ibm = S.werte(Float32Array.from(sk.umkehr.flat()), 'MAT4', 5126);
  const wurzeln = nodes.map((_, i) => i).filter((i) => !G.eltern.has(i));
  const mesh = [nah.mesh, ...(fern ? [fern.mesh] : [])];
  mesh.forEach((m, i) => { nodes.push({ name: m.name, mesh: i, skin: 0 }); wurzeln.push(nodes.length - 1); });
  const tex = (i) => ({ index: i });
  // metallicFactor bleibt erhalten: Bei Tieren ist er 0, weil der Metall-Kanal dort sagt, was wie gebacken bleibt (Hufe, Leder)
  const mat = (g, i, name) => { const { alphaMode, alphaCutoff, doubleSided, pbrMetallicRoughness: { metallicFactor } = {} } = g.j.materials[0]; return { name, alphaMode, alphaCutoff, doubleSided, pbrMetallicRoughness: { baseColorTexture: tex(i), metallicRoughnessTexture: tex(i + 2), metallicFactor }, normalTexture: tex(i + 1), occlusionTexture: tex(i + 2) }; };
  const j = {
    asset: { version: '2.0', generator: 'figuren-spielfassung' }, extensionsUsed: ['EXT_texture_webp', 'EXT_meshopt_compression', 'KHR_mesh_quantization'], extensionsRequired: ['EXT_texture_webp', 'EXT_meshopt_compression', 'KHR_mesh_quantization'],
    scene: 0, scenes: [{ nodes: wurzeln }], nodes, meshes: mesh, skins: [{ joints: gelenke, inverseBindMatrices: ibm }], animations: animations.length ? animations : undefined,
    materials: [mat(G, 0, `${id}-nah`), ...(F ? [mat(F, 3, `${id}-fern`)] : [])], textures: images.map((_, i) => ({ sampler: 0, extensions: { EXT_texture_webp: { source: i } } })), images,
    samplers: [{ magFilter: 9729, minFilter: 9987, wrapS: 33071, wrapT: 33071 }], accessors: S.acc, bufferViews: S.bv,
    buffers: [{ byteLength: S.len }, { byteLength: ((S.roh ?? 0) + 3) & ~3, extensions: { EXT_meshopt_compression: { fallback: true } } }],
  };
  let js = Buffer.from(JSON.stringify(j)); js = Buffer.concat([js, Buffer.alloc((4 - (js.length % 4)) % 4, 32)]);
  const kopf = Buffer.alloc(20), k2 = Buffer.alloc(8), bin = Buffer.concat(S.st);
  kopf.write('glTF', 0); kopf.writeUInt32LE(2, 4); kopf.writeUInt32LE(28 + js.length + bin.length, 8); kopf.writeUInt32LE(js.length, 12); kopf.write('JSON', 16);
  k2.writeUInt32LE(bin.length, 0); k2.writeUInt32LE(0x004e4942, 4);
  writeFileSync(join(ZIEL, `${id}.glb`), Buffer.concat([kopf, js, k2, bin]));
  // Eintrag für die Liste: alles, was das Spiel über die Figur wissen muss
  const { datei, fern: _f, grenze_dreiecke, luft, sattel, dollen, griffe, zuendloch, ...rest } = meta; // (Maße nur für die Werkbank)
  manifest[`figur-${id}`] = { file: `figuren/spiel/${id}.glb`, art: 'figur', meta: { ...rest, id } };
  const gross = 28 + js.length + bin.length, bildBytes = auftrag.reduce((a, b) => a + b.groesse * b.groesse * 4 * 4 / 3, 0);
  console.log(`${id}: ${(gross / 1024).toFixed(0)} KB (vorher ${((readFileSync(nahDatei).length + (F ? readFileSync(fernDatei).length : 0)) / 1024).toFixed(0)}), Dreiecke ${nah.dreiecke}/${fern?.dreiecke ?? '–'}, Punkte ${nah.punkte}/${fern?.punkte ?? '–'}, Bilder im Grafikspeicher ${(bildBytes / 1048576).toFixed(1)} MB, Bilder je Bewegung: ${info.join(', ') || 'keine'}`);
}
rmSync(tmp, { recursive: true, force: true });
writeFileSync(LISTE, JSON.stringify(manifest, null, 1));
