// Pflanzen auf den Feldern (Paket L4): Getreide, Baumwolle, Zuckerrohr, Tabak, Gewürze, Kakao, Wein.
//
// Wie die Bäume (trees.ts) bestehen sie aus vielen kleinen Bildflächen mit im Code gemalten Halmen, Blättern und
// Früchten; dazu echte Formen für Stämme, Pfähle, Trauben und Schoten. Jede Sorte hat zwei gemalte Zustände (jung und
// reif) nebeneinander auf EINEM gemeinsamen Bild, dazwischen wird weich überblendet.
//
// Eine Vorlage füllt genau eine Kachel. Wachsen, Reifen, Mähen, Stoppeln und Wind rechnet die Grafikkarte aus wenigen
// Zahlen je Feld (aZust = Reife, Mähfortschritt, schon einmal geerntet, Zufall) – es muss nichts neu gebaut werden.
import * as THREE from 'three';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { feldUni, SORTEN } from './feldbild';
import type { Sorte } from './feldbild';
import { placeClear } from './trees';

const ATLAS = 1024, Z = 256;
type C2 = CanvasRenderingContext2D;
type Rnd = () => number;
type Col = [number, number, number];
interface Rect { x: number; y: number; w: number; h: number }

function rng(seed: number): Rnd {
  let a = (seed * 2654435761) >>> 0 || 1;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const hsl = (h: number, s: number, l: number, a = 1) => `hsla(${h.toFixed(1)},${s.toFixed(1)}%,${l.toFixed(1)}%,${a})`;
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Zelle einer Sorte: links jung, rechts daneben reif; die achte Doppelzelle trägt Holz, Blüten und glatte Farben */
const zelle = (i: number): Rect => ({ x: (i % 2) * 2 * Z, y: Math.floor(i / 2) * Z, w: Z, h: Z });
const EXTRA = zelle(7);
const HOLZ: Rect = { x: EXTRA.x, y: EXTRA.y, w: 64, h: 256 };
const GLATT: Rect = { x: EXTRA.x + 72, y: EXTRA.y + 8, w: 40, h: 40 };
const BLUETE: Rect = { x: EXTRA.x + 128, y: EXTRA.y, w: 128, h: 128 };
const TRAUBE: Rect = { x: EXTRA.x + 128, y: EXTRA.y + 128, w: 128, h: 128 };
const GARBE: Rect = { x: EXTRA.x + 256, y: EXTRA.y, w: 256, h: 256 };

// ---------------------------------------------------------------------------------------------
// Das gemeinsame Bild malen (Ursprung unten in der Mitte der Zelle, y nach oben, Maß 0..256)
// ---------------------------------------------------------------------------------------------

function inZelle(c: C2, R: Rect, fn: () => void) {
  c.save();
  c.beginPath(); c.rect(R.x + 1, R.y + 1, R.w - 2, R.h - 2); c.clip();
  c.translate(R.x + R.w / 2, R.y + R.h); c.scale(1, -1);
  c.lineCap = 'round'; c.lineJoin = 'round';
  fn();
  c.restore();
}

/** schmales, überhängendes Blatt (Gras, Getreide, Rohr) */
function streif(c: C2, x: number, y: number, ang: number, len: number, w: number, hang: number, col: string, rippe?: string) {
  const mx = x + Math.cos(ang) * len * 0.55, my = y + Math.sin(ang) * len * 0.55;
  const ex = x + Math.cos(ang) * len, ey = y + Math.sin(ang) * len - hang * len;
  const nx = -Math.sin(ang) * w, ny = Math.cos(ang) * w;
  c.fillStyle = col;
  c.beginPath(); c.moveTo(x - nx * 0.4, y - ny * 0.4);
  c.quadraticCurveTo(mx - nx, my - ny, ex, ey);
  c.quadraticCurveTo(mx + nx, my + ny, x + nx * 0.4, y + ny * 0.4);
  c.closePath(); c.fill();
  if (rippe) { c.strokeStyle = rippe; c.lineWidth = Math.max(0.6, w * 0.22); c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(mx, my, ex, ey); c.stroke(); }
}

/** Blatt aus einem Umriss: L lang, W halbe Breite, mit hellerer oberer Hälfte und Rippe; zacken = gebuchtet */
function blatt(c: C2, x: number, y: number, ang: number, L: number, W: number, h: number, s: number, l: number, lappen = 1) {
  c.save(); c.translate(x, y); c.rotate(ang);
  const gr = c.createLinearGradient(0, -W, 0, W);
  gr.addColorStop(0, hsl(h + 3, s, Math.max(4, l - 6))); gr.addColorStop(1, hsl(h, s, l + 6));
  c.fillStyle = gr;
  if (lappen === 1) {
    c.beginPath(); c.moveTo(0, 0);
    c.bezierCurveTo(L * 0.2, -W * 1.25, L * 0.7, -W * 0.95, L, 0);
    c.bezierCurveTo(L * 0.7, W * 0.95, L * 0.2, W * 1.25, 0, 0);
    c.fill();
    c.strokeStyle = hsl(h, s - 8, l + 13, 0.5); c.lineWidth = Math.max(0.7, W * 0.09);
    c.beginPath(); c.moveTo(1, 0); c.lineTo(L * 0.92, 0); c.stroke();
  } else {
    // gelapptes Blatt (Baumwolle 3, Rebe 5 Lappen)
    const n = lappen, cx = L * 0.34;
    for (let i = 0; i < n; i++) {
      const a = ((i - (n - 1) / 2) / (n - 1)) * (n === 3 ? 2.0 : 3.3);
      const ll = L * (n === 3 ? 0.68 : 0.62) * (1 - Math.abs(a) * 0.13), ww = W * (n === 3 ? 0.62 : 0.55);
      c.save(); c.translate(cx, 0); c.rotate(a);
      c.beginPath(); c.moveTo(-L * 0.12, 0); c.bezierCurveTo(ll * 0.15, -ww * 1.2, ll * 0.6, -ww, ll, 0); c.bezierCurveTo(ll * 0.6, ww, ll * 0.15, ww * 1.2, -L * 0.12, 0); c.fill();
      c.restore();
    }
    c.strokeStyle = hsl(h, s - 10, l + 13, 0.55); c.lineWidth = 0.9;
    for (let i = 0; i < n; i++) {
      const a = ((i - (n - 1) / 2) / (n - 1)) * (n === 3 ? 2.0 : 3.3);
      c.beginPath(); c.moveTo(cx, 0); c.lineTo(cx + Math.cos(a) * L * 0.5, Math.sin(a) * L * 0.5); c.stroke();
    }
  }
  c.restore();
}

/**
 * Getreide: ein kleines Büschel kräftiger Halme (die Zelle ist im Spiel meist nur 20–40 Bildpunkte breit – feinere Halme
 * verschwämmen zu einer gelben Wand), jeder anders hoch, oben die Ähren; reif golden, schwer, mit Grannen
 */
function malGetreide(c: C2, r: Rnd, reif: boolean) {
  const n = 9;
  for (let i = 0; i < n; i++) {
    const hell = i / (n - 1), q = ((i * 4) % n + r() * 0.8) / n;
    const x0 = -62 + q * 124, x1 = x0 * 1.62 + (r() - 0.5) * 16, H = 128 + r() * 74 + (1 - Math.abs(q - 0.5) * 2) * 16;
    const lean = x1 - x0;
    const ha = reif ? 40 + r() * 6 : 76 + r() * 16, sa = reif ? 50 + r() * 14 : 36 + r() * 14, li = reif ? lerp(30, 53, hell) + r() * 5 : lerp(23, 41, hell) + r() * 6;
    const bei = (t: number): [number, number] => [x0 + lean * t * t, H * t];
    const gr = c.createLinearGradient(0, 0, 0, H);
    gr.addColorStop(0, hsl(ha + (reif ? -3 : 6), sa - 6, li * 0.6)); gr.addColorStop(1, hsl(ha, sa, li));
    c.strokeStyle = gr; c.lineWidth = 5.4;
    c.beginPath(); c.moveTo(x0, 0); c.quadraticCurveTo(x0, H * 0.5, x1, H); c.stroke();
    for (let b = 0; b < (reif ? 2 : 3); b++) {
      const [bx, by] = bei(0.12 + b * 0.22 + r() * 0.12), side = r() < 0.5 ? -1 : 1;
      streif(c, bx, by, Math.PI / 2 - side * (0.4 + r() * 0.5), 62 + r() * 36, reif ? 4.4 : 7, 0.25 + r() * 0.35, hsl(ha + (reif ? -2 : 3), sa - 4, li * (reif ? 0.82 : 0.9)));
    }
    // Ähre: versetzte Körner, reif zur Seite geneigt
    const nk = 7, len = reif ? 52 : 40, a0 = Math.PI / 2 - lean * 0.007, bend = reif ? (lean >= 0 ? -1 : 1) * (0.4 + r() * 0.7) : 0;
    let ex = x1, ey = H - 4;
    for (let k = 0; k < nk; k++) {
      const a = a0 + bend * (k / nk), kw = (reif ? 6.4 : 5) * (1 - 0.4 * Math.abs(k / nk - 0.35));
      ex += Math.cos(a) * len / nk; ey += Math.sin(a) * len / nk;
      for (const s of [-1, 1]) {
        c.fillStyle = hsl(ha + (r() - 0.5) * 5, sa + 8, Math.min(76, li + (s > 0 ? 13 : 1) + r() * 5));
        c.beginPath(); c.ellipse(ex - Math.sin(a) * s * kw * 0.6, ey + Math.cos(a) * s * kw * 0.6, 8, kw * 0.66, a + s * 0.35, 0, 7); c.fill();
        c.strokeStyle = hsl(ha + 3, sa - 8, Math.min(80, li + 16), 0.9); c.lineWidth = 1.7;
        if (reif || k > 3) { c.beginPath(); c.moveTo(ex, ey); c.lineTo(ex + Math.cos(a + s * 0.26) * (reif ? 26 : 15), ey + Math.sin(a + s * 0.26) * (reif ? 26 : 15)); c.stroke(); }
      }
    }
  }
}

/** Strauch: Äste vom Fuß, Blätter in Lagen (hinten dunkel, vorn hell); obenauf() malt Früchte */
function malStrauch(c: C2, r: Rnd, o: { n: number; L: [number, number]; breit: number; lappen: number; h: [number, number]; s: [number, number]; l: [number, number]; ast: string }, obenauf?: (pos: () => [number, number]) => void, zwischen?: (pos: () => [number, number]) => void) {
  const pos = (): [number, number] => { const a = r() * Math.PI, q = Math.sqrt(r()); return [Math.cos(a) * q * 100, 70 + Math.sin(a) * q * 148 - (1 - q) * 20]; };
  c.strokeStyle = o.ast;
  for (let i = 0; i < 9; i++) {
    const a = 0.35 + (i / 8) * (Math.PI - 0.7), L = 150 + r() * 50;
    c.lineWidth = 5 - (i % 3);
    c.beginPath(); c.moveTo((r() - 0.5) * 6, 0); c.quadraticCurveTo(Math.cos(a) * L * 0.2, L * 0.55, Math.cos(a) * L * 0.62, 30 + Math.sin(a) * L); c.stroke();
  }
  for (let p = 0; p < 3; p++) {
    for (let i = 0; i < o.n; i++) {
      const [x, y] = pos(), L = lerp(o.L[0], o.L[1], r());
      const ang = Math.atan2(y - 70, x) + (r() - 0.5) * 1.6;
      const oben = (y - 40) / 190; // oben heller (Licht), unten dunkler
      blatt(c, x - Math.cos(ang) * L * 0.5, y - Math.sin(ang) * L * 0.5, ang, L, L * o.breit, lerp(o.h[0], o.h[1], r()), lerp(o.s[0], o.s[1], r()),
        lerp(o.l[0], o.l[1], (p / 2) * 0.6 + oben * 0.4) * (0.88 + r() * 0.24), o.lappen);
    }
    if (p === 1) zwischen?.(pos);
  }
  obenauf?.(pos);
}

function malWattebausch(c: C2, x: number, y: number, R: number, r: Rnd) {
  // braune Kapselblätter, darüber vier weiße Bäusche mit Schatten
  c.fillStyle = hsl(28, 34, 24);
  for (let i = 0; i < 5; i++) { const a = i * 1.257 + r(); c.beginPath(); c.ellipse(x + Math.cos(a) * R * 0.8, y + Math.sin(a) * R * 0.8 - 2, R * 0.62, R * 0.26, a, 0, 7); c.fill(); }
  const w = r() * 1.5;
  for (let i = 0; i < 5; i++) {
    const a = w + i * 1.257, q = i === 4 ? 0 : 0.5, X = x + Math.cos(a) * R * q, Y = y + Math.sin(a) * R * q;
    const g = c.createRadialGradient(X - R * 0.15, Y + R * 0.25, 1, X, Y, R * 0.72);
    g.addColorStop(0, hsl(48, 30, 97)); g.addColorStop(0.65, hsl(44, 20, 88)); g.addColorStop(1, hsl(36, 14, 66));
    c.fillStyle = g; c.beginPath(); c.arc(X, Y, R * 0.66, 0, 7); c.fill();
  }
}

function malSchote(c: C2, x: number, y: number, L: number, ang: number, h: number, l: number) {
  c.save(); c.translate(x, y); c.rotate(ang); c.scale(1.5, 1);
  c.strokeStyle = hsl(95, 40, 30); c.lineWidth = 2.4; c.beginPath(); c.moveTo(0, 9); c.lineTo(0, 0); c.stroke();
  const g = c.createLinearGradient(-5, 0, 6, 0);
  g.addColorStop(0, hsl(h - 3, 82, l * 0.62)); g.addColorStop(0.55, hsl(h, 86, l)); g.addColorStop(1, hsl(h + 6, 88, l + 14));
  c.fillStyle = g;
  c.beginPath(); c.moveTo(-5.4, 0); c.bezierCurveTo(-6.4, -L * 0.45, -2.5, -L * 0.85, 3.5, -L); c.bezierCurveTo(3, -L * 0.7, 6.2, -L * 0.4, 5.4, 0); c.closePath(); c.fill();
  c.fillStyle = hsl(98, 45, 30); c.beginPath(); c.ellipse(0, 1, 6, 3.2, 0, 0, 7); c.fill();
  c.strokeStyle = hsl(20, 60, 80, 0.55); c.lineWidth = 1.2; c.beginPath(); c.moveTo(2.4, -3); c.quadraticCurveTo(3, -L * 0.4, 1.8, -L * 0.62); c.stroke();
  c.restore();
}

/** Beeren einer Traube (y nach unten hängend), Mitte oben bei (x, y) */
function malTraube(c: C2, x: number, y: number, B: number, H: number, r: Rnd, reif: boolean) {
  const n = Math.round((B * H) / 34);
  for (let i = 0; i < n; i++) {
    const t = i / n, w = B * (1 - t * 0.78) * (t < 0.12 ? 0.75 : 1);
    const px = x + (r() - 0.5) * w * 1.7, py = y - t * H - r() * 3, R = 5.4 + r() * 1.6;
    const h = reif ? 268 + r() * 34 : 78 + r() * 12, s = reif ? 34 + r() * 16 : 44, l = reif ? 17 + r() * 11 : 38 + r() * 8;
    const g = c.createRadialGradient(px - R * 0.3, py + R * 0.35, 0.5, px, py, R);
    g.addColorStop(0, hsl(h, s * 0.6, l + 34)); g.addColorStop(0.35, hsl(h, s, l + 8)); g.addColorStop(1, hsl(h, s, l * 0.55));
    c.fillStyle = g; c.beginPath(); c.arc(px, py, R, 0, 7); c.fill();
  }
}

/** Zuckerrohr: gegliederte Halme, darüber lange überhängende Blätter (die Zelle wird gut doppelt so hoch wie breit gezeigt) */
function malRohr(c: C2, r: Rnd, reif: boolean) {
  const st: [number, number, number][] = [];
  for (let i = 0; i < 6; i++) st.push([-58 + (i + r() * 0.7) * 20, 138 + r() * 52, (r() - 0.5) * 40]);
  for (const [x, H, lean] of st) {
    const rot = r() < 0.4;
    const h = reif ? (rot ? 350 : 48) + r() * 10 : 72 + r() * 16, s = reif ? 30 + r() * 12 : 38, l = (reif ? (rot ? 28 : 42) : 30) + r() * 8;
    const seg = 16;
    c.lineCap = 'butt';
    for (let y = 0; y < H; y += seg) {
      const X = x + lean * (y / H) ** 2, X2 = x + lean * ((y + seg) / H) ** 2, g = c.createLinearGradient(X - 7, 0, X + 7, 0);
      g.addColorStop(0, hsl(h, s, l * 0.5)); g.addColorStop(0.6, hsl(h, s, l)); g.addColorStop(1, hsl(h, s, l * 0.72));
      c.strokeStyle = g; c.lineWidth = 13 - (y / H) * 4; c.beginPath(); c.moveTo(X, y); c.lineTo(X2, y + seg); c.stroke();
      c.strokeStyle = hsl(h, s * 0.6, l + 22); c.lineWidth = 2.2; c.beginPath(); c.moveTo(X - 7, y); c.lineTo(X + 7, y); c.stroke();
    }
    c.lineCap = 'round';
  }
  for (let p = 0; p < 3; p++) for (const [x, H, lean] of st) for (let b = 0; b < 3; b++) {
    const side = (b + p) % 2 ? -1 : 1, y = H * (p === 0 ? 0.42 + r() * 0.3 : 0.7 + 0.3 * r());
    const dry = p === 0 && r() < 0.55 || reif && r() < 0.18;
    const h = dry ? 44 + r() * 6 : 76 + r() * 20, s = dry ? 36 : 36 + r() * 18, l = (dry ? 42 : 20 + p * 9) + r() * 8;
    // Blatt: erst steil hoch, dann im Bogen herunter
    const L = 54 + r() * 44, X = x + lean * (y / H) ** 2, w = 9 + r() * 4;
    const ax = X + side * L * 0.3, ay = Math.min(252, y + 56 + r() * 40), ex = Math.max(-124, Math.min(124, X + side * L)), ey = y + (r() * 60 - 14);
    c.fillStyle = hsl(h, s, l);
    c.beginPath(); c.moveTo(X - 4, y); c.quadraticCurveTo(ax - side * w * 0.4, ay + w * 0.4, ex, ey); c.quadraticCurveTo(ax + side * w * 0.6, ay - w * 1.3, X + 4, y); c.closePath(); c.fill();
    c.strokeStyle = hsl(h, s - 12, l + 18, 0.7); c.lineWidth = 1.6; c.beginPath(); c.moveTo(X, y); c.quadraticCurveTo(ax, ay - 2, ex, ey); c.stroke();
  }
  // reif: silbrige Blütenfahnen
  if (reif) for (const i of [3]) {
    const [x, H, lean] = st[i], top = Math.min(H + 50, 196);
    for (let k = 0; k < 46; k++) { const t = r(), X = x + lean + (r() - 0.5) * 24 * (1 - t); c.strokeStyle = hsl(34 + r() * 10, 20, 62 + r() * 18, 0.9); c.lineWidth = 2; c.beginPath(); c.moveTo(x + lean, top + t * 44); c.lineTo(X, Math.min(254, top + 8 + t * 50)); c.stroke(); }
  }
}

/** Tabak: EIN großes, breites Blatt mit Mittelrippe und Seitenadern (Stiel unten, Spitze oben) */
function malTabakblatt(c: C2, r: Rnd, reif: boolean) {
  const h = reif ? 64 : 88, s = reif ? 42 : 44, l = reif ? 38 : 28;
  const W = 84, H = 246;
  const rand = (t: number) => W * Math.pow(Math.sin(Math.PI * Math.min(1, 0.06 + 0.94 * t)), 0.72) * (1.12 - 0.45 * t) + Math.sin(t * 34) * 2.4;
  c.beginPath(); c.moveTo(0, 2);
  for (let i = 0; i <= 40; i++) c.lineTo(rand(i / 40) * (i === 40 ? 0 : 1), 4 + (i / 40) * (H - 6));
  for (let i = 40; i >= 0; i--) c.lineTo(-rand(i / 40) * (i === 40 ? 0 : 1), 4 + (i / 40) * (H - 6));
  c.closePath();
  const g = c.createLinearGradient(-W, 0, W, 0);
  g.addColorStop(0, hsl(h, s, l - 3)); g.addColorStop(0.47, hsl(h, s, l + 5)); g.addColorStop(0.53, hsl(h + 2, s, l - 6)); g.addColorStop(1, hsl(h, s, l + 3));
  c.fillStyle = g; c.fill();
  c.save(); c.clip();
  // Wölbung zwischen den Adern
  for (let i = 1; i < 15; i++) for (const sd of [-1, 1]) {
    const y = i * 16;
    c.strokeStyle = hsl(h, s, l - 10, 0.5); c.lineWidth = 7; c.beginPath(); c.moveTo(0, y - 6); c.quadraticCurveTo(sd * W * 0.6, y + 14, sd * W * 1.1, y + 46); c.stroke();
    c.strokeStyle = hsl(h - 4, s - 14, l + 22, 0.75); c.lineWidth = 1.8; c.beginPath(); c.moveTo(0, y); c.quadraticCurveTo(sd * W * 0.6, y + 18, sd * W * 1.1, y + 50); c.stroke();
  }
  // reif: gelbe und bräunliche Flecken zum Rand hin
  for (let i = 0; i < (reif ? 60 : 16); i++) { const y = r() * H, x = (r() < 0.5 ? -1 : 1) * rand(y / H) * (0.45 + r() * 0.6); c.fillStyle = reif ? hsl(46 + r() * 10, 50, 42 + r() * 12, 0.28) : hsl(80, 44, 38, 0.2); c.beginPath(); c.ellipse(x, y, 6 + r() * 12, 4 + r() * 8, r() * 3, 0, 7); c.fill(); }
  c.restore();
  c.strokeStyle = hsl(h - 6, s - 16, l + 28); c.lineWidth = 5; c.beginPath(); c.moveTo(0, 0); c.lineTo(0, H * 0.55); c.stroke();
  c.lineWidth = 2.6; c.beginPath(); c.moveTo(0, H * 0.5); c.lineTo(0, H * 0.94); c.stroke();
}

/** Kakao: Zweig mit langen, herabhängenden, glänzenden Blättern; reif mit einzelnen rötlichen Jungblättern */
function malKakao(c: C2, r: Rnd, reif: boolean) {
  c.strokeStyle = hsl(26, 28, 24); c.lineWidth = 7; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(8, 110, -4, 190); c.stroke();
  c.lineWidth = 4;
  for (const s of [-1, 1]) { c.beginPath(); c.moveTo(2, 60); c.quadraticCurveTo(s * 40, 120, s * 78, 150); c.stroke(); }
  for (let p = 0; p < 3; p++) for (let i = 0; i < 17; i++) {
    const a = r() * Math.PI * 2, q = Math.sqrt(r());
    const x = Math.cos(a) * q * 64, y = 138 + Math.sin(a) * q * 74, L = 62 + r() * 30;
    // Blätter fallen nach außen und hängen
    const ang = Math.atan2(y - 150, x) * 0.6 + (x < 0 ? -1 : 1) * -0.1 + (r() - 0.5) * 0.9 + (x < 0 ? Math.PI * 0.35 : -0.35);
    const jung = r() < (reif ? 0.12 : 0.06) && p === 2;
    blatt(c, x, y, ang, L, L * 0.19, jung ? 18 + r() * 14 : 96 + r() * 20, jung ? 44 : 34 + r() * 16, (jung ? 32 : lerp(15, 35, p / 2)) + r() * 6);
  }
}

/** Rebe: Weinlaub mit fünf Lappen; reif mit blauen Trauben und ersten gelb-roten Blättern */
function malRebe(c: C2, r: Rnd, reif: boolean) {
  c.strokeStyle = hsl(26, 30, 26); c.lineWidth = 6;
  c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-14, 60, 16, 120, -2, 200); c.stroke();
  c.lineWidth = 3; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(0, 90); c.quadraticCurveTo(s * 50, 120, s * 105, 118 + r() * 30); c.stroke(); }
  const lage = (p: number, n: number) => {
    for (let i = 0; i < n; i++) {
      const x = (r() - 0.5) * 212, y = 48 + r() * 190, L = 40 + r() * 20;
      const herbst = reif && r() < 0.16;
      blatt(c, x, y, r() * 6.28, L, L * 0.5, herbst ? 26 + r() * 26 : 84 + r() * 18, herbst ? 56 : 38 + r() * 16, (herbst ? 36 : lerp(15, 35, p / 2)) + (y / 256) * 8 + r() * 5, 5);
    }
  };
  lage(0, 20); lage(1, 20);
  if (reif) for (let i = 0; i < 6; i++) malTraube(c, -92 + i * 36 + r() * 8, 104 + r() * 46, 17, 52, r, true);
  lage(2, reif ? 12 : 18);
}

let atlasTex: THREE.DataTexture | null = null;
/** gemeinsames Bild aller Feldpflanzen (einmal gemalt) */
export function feldAtlas(): THREE.DataTexture {
  if (atlasTex) return atlasTex;
  const cv = document.createElement('canvas');
  cv.width = cv.height = ATLAS;
  const c = cv.getContext('2d', { willReadFrequently: true })!;
  const paar = (i: number, fn: (r: Rnd, reif: boolean) => void) => {
    const R = zelle(i);
    // gleicher Startwert: Zweige und Blätter liegen in beiden Bildern an derselben Stelle, das Überblenden bleibt ruhig
    inZelle(c, R, () => fn(rng(40 + i), false));
    inZelle(c, { ...R, x: R.x + Z }, () => fn(rng(40 + i), true));
  };
  paar(0, (r, reif) => malGetreide(c, r, reif));
  paar(1, (r, reif) => malStrauch(c, r, { n: 24, L: [34, 54], breit: 0.5, lappen: 3, h: reif ? [70, 92] : [86, 108], s: reif ? [26, 40] : [34, 50], l: reif ? [15, 34] : [13, 34], ast: hsl(24, 34, 26) },
    reif ? (pos) => { const q = rng(9); for (let i = 0; i < 13; i++) { const [x, y] = pos(); malWattebausch(c, x * 0.95, Math.max(74, Math.min(226, y + 8)), 12 + q() * 5, q); } } : undefined));
  paar(2, (r, reif) => malRohr(c, r, reif));
  paar(3, (r, reif) => malTabakblatt(c, r, reif));
  paar(4, (r, reif) => malStrauch(c, r, { n: 40, L: [24, 42], breit: 0.27, lappen: 1, h: [96, 122], s: [38, 56], l: [11, 32], ast: hsl(80, 26, 24) },
    reif ? (pos) => { const q = rng(5); for (let i = 0; i < 20; i++) { const [x, y] = pos(); const gelb = q() < 0.2; malSchote(c, x * 0.95, Math.max(60, y + 8), 44 + q() * 16, (q() - 0.5) * 0.9, gelb ? 26 : 2 + q() * 6, gelb ? 48 : 40 + q() * 8); } }
      : (pos) => { const q = rng(6); for (let i = 0; i < 9; i++) { const [x, y] = pos(); c.fillStyle = hsl(60, 30, 88); for (let k = 0; k < 5; k++) { c.beginPath(); c.ellipse(x + Math.cos(k * 1.257) * 4, y + Math.sin(k * 1.257) * 4, 3.4, 2.2, k * 1.257, 0, 7); c.fill(); } void q; } }));
  paar(5, (r, reif) => malKakao(c, r, reif));
  paar(6, (r, reif) => malRebe(c, r, reif));
  // Holz (Pfähle, Stämme): graubraun mit Längsrissen
  {
    const r = rng(77);
    c.save(); c.beginPath(); c.rect(HOLZ.x, HOLZ.y, HOLZ.w, HOLZ.h); c.clip();
    c.fillStyle = hsl(30, 20, 40); c.fillRect(HOLZ.x, HOLZ.y, HOLZ.w, HOLZ.h);
    for (let i = 0; i < 90; i++) { const x = HOLZ.x + r() * 64; c.strokeStyle = r() < 0.6 ? hsl(26, 26, 14 + r() * 12, 0.6) : hsl(34, 16, 56 + r() * 12, 0.45); c.lineWidth = 0.7 + r() * 1.6; c.beginPath(); c.moveTo(x, HOLZ.y - 2); c.bezierCurveTo(x + r() * 6 - 3, HOLZ.y + 80, x + r() * 6 - 3, HOLZ.y + 170, x + r() * 4 - 2, HOLZ.y + 260); c.stroke(); }
    c.restore();
  }
  c.fillStyle = '#fff'; c.fillRect(GLATT.x - 6, GLATT.y - 6, GLATT.w + 12, GLATT.h + 12);
  // Tabakblüte: Rispe mit rosa Trichterblüten
  inZelle(c, BLUETE, () => {
    const r = rng(12);
    c.strokeStyle = hsl(84, 34, 32); c.lineWidth = 3.4;
    for (let i = 0; i < 6; i++) { const a = 0.6 + i * 0.4; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(0, 46, Math.cos(a) * 42, 50 + Math.sin(a) * 40); c.stroke(); }
    for (let i = 0; i < 26; i++) {
      const a = r() * 3.14, q = Math.sqrt(r()), x = Math.cos(a) * q * 46, y = 50 + Math.sin(a) * q * 58;
      c.fillStyle = hsl(338 + r() * 14, 48 + r() * 18, 66 + r() * 16);
      for (let k = 0; k < 5; k++) { c.beginPath(); c.ellipse(x + Math.cos(k * 1.257) * 4.6, y + Math.sin(k * 1.257) * 4.6, 4.6, 3, k * 1.257, 0, 7); c.fill(); }
      c.fillStyle = hsl(346, 60, 46); c.beginPath(); c.arc(x, y, 2, 0, 7); c.fill();
    }
  });
  inZelle(c, TRAUBE, () => malTraube(c, 0, 118, 48, 108, rng(21), true));
  // Garbe: dichtes Stroh, oben Ähren
  inZelle(c, GARBE, () => {
    const r = rng(33);
    c.fillStyle = hsl(40, 42, 30); c.fillRect(-128, 0, 256, 178);
    for (let i = 0; i < 300; i++) { const x = (r() - 0.5) * 262; c.strokeStyle = hsl(39 + r() * 9, 42 + r() * 16, 30 + r() * 34); c.lineWidth = 1.4 + r() * 1.4; c.beginPath(); c.moveTo(x, -2); c.lineTo(x + (r() - 0.5) * 16, 160 + r() * 60); c.stroke(); }
    for (let i = 0; i < 120; i++) { const x = (r() - 0.5) * 250, y = 176 + r() * 40; for (let k = 0; k < 6; k++) { c.fillStyle = hsl(39 + r() * 6, 54, 44 + r() * 20); c.beginPath(); c.ellipse(x + (k % 2 ? 2.4 : -2.4), y + k * 4.4, 4.4, 2.5, 1.2, 0, 7); c.fill(); } }
  });
  const img = c.getImageData(0, 0, ATLAS, ATLAS), d = img.data;
  // unsichtbare Punkte bekommen die mittlere Farbe ihrer Zelle (sonst dunkle Ränder in der Ferne)
  for (let zy = 0; zy < 4; zy++) for (let zx = 0; zx < 4; zx++) {
    let sr = 0, sg = 0, sb = 0, n = 0;
    const each = (fn: (i: number) => void) => { for (let y = zy * Z; y < (zy + 1) * Z; y++) for (let x = zx * Z; x < (zx + 1) * Z; x++) fn((y * ATLAS + x) * 4); };
    each((i) => { if (d[i + 3] > 200) { sr += d[i]; sg += d[i + 1]; sb += d[i + 2]; n++; } });
    if (!n) continue;
    sr /= n; sg /= n; sb /= n;
    each((i) => { const a = d[i + 3] / 255; if (a < 0.98) { d[i] = d[i] * a + sr * (1 - a); d[i + 1] = d[i + 1] * a + sg * (1 - a); d[i + 2] = d[i + 2] * a + sb * (1 - a); } });
  }
  const tex = new THREE.DataTexture(new Uint8Array(d.buffer.slice(0)), ATLAS, ATLAS, THREE.RGBAFormat);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return (atlasTex = tex);
}

// ---------------------------------------------------------------------------------------------
// Vorlagen: Pflanzen einer Kachel (−0,5 … 0,5; Reihen laufen entlang x)
// ---------------------------------------------------------------------------------------------

/** Art eines Teils: wächst mit der Pflanze, steht fest (Pfähle), Frucht (erscheint beim Reifen), Garbe (nach der Ernte) */
const PFLANZE = 0, FEST = 1, FRUCHT = 2, GARBENTEIL = 3;
/** Anker eines Teils: Fuß der Pflanze (x, y, z) und Zufallswert */
type Anker = [number, number, number, number];
/** Detailstufe: 0 nah, 1 mittel, 2 fern */
export type Stufe = 0 | 1 | 2;

class Bau {
  /** Mindesthelligkeit am Fuß: fern stehen die Pflanzen lichter, dunkle Füße gäben ein Zackenmuster */
  hell = 0;
  p: number[] = []; n: number[] = []; uv: number[] = []; c: number[] = []; a: number[] = []; t: number[] = []; idx: number[] = [];
  /** t: Art, Überblenden zum reifen Bild (0/1), Biegsamkeit im Wind */
  ecke(x: number, y: number, z: number, n: Col, u: number, v: number, col: Col, a: Anker, art: number, um: number, wind: number) {
    this.p.push(x, y, z); this.n.push(...n); this.uv.push(u, v); this.c.push(...col); this.a.push(...a); this.t.push(art, um, wind);
    return this.p.length / 3 - 1;
  }
  geo(): THREE.BufferGeometry {
    const g = new THREE.BufferGeometry(), f = (a: number[], n: number) => new THREE.Float32BufferAttribute(a, n);
    g.setAttribute('position', f(this.p, 3)); g.setAttribute('normal', f(this.n, 3)); g.setAttribute('uv', f(this.uv, 2));
    g.setAttribute('color', f(this.c, 3)); g.setAttribute('aAnker', f(this.a, 4)); g.setAttribute('aTeil', f(this.t, 3));
    g.setIndex(this.idx);
    return mergeVertices(g, 1e-5);
  }
  /**
   * Bildfläche: Fuß in der Mitte unten, quer zur Richtung yaw, w breit, h hoch, um lean (rad) nach hinten geneigt.
   * out = wohin das Licht-Außen zeigt; dunkel = Helligkeit am Fuß
   */
  karte(x: number, y: number, z: number, yaw: number, lean: number, w: number, h: number, R: Rect, a: Anker, o: { art?: number; um?: number; wind?: number; dunkel?: number; col?: Col; n?: Col; teil?: [number, number]; spiegel?: boolean } = {}) {
    const qx = Math.cos(yaw), qz = Math.sin(yaw), bx = -Math.sin(yaw), bz = Math.cos(yaw);
    const oy = Math.cos(lean) * h, ob = Math.sin(lean) * h;
    const col = o.col ?? [1, 1, 1], dk = Math.max(this.hell, o.dunkel ?? 0.5), art = o.art ?? PFLANZE, um = o.um ?? 1, wi = o.wind ?? 1;
    const nn: Col = o.n ?? norm([bx * Math.sin(lean) * 0.7, 1, bz * Math.sin(lean) * 0.7]);
    const [t0, t1] = o.teil ?? [0, 1];
    const e = 2 / ATLAS, u0 = R.x / ATLAS + e, u1 = (R.x + R.w) / ATLAS - e, vv = (t: number) => (R.y + R.h * (1 - t)) / ATLAS + (t > 0.5 ? e : -e);
    const L = o.spiegel ? u1 : u0, Q = o.spiegel ? u0 : u1;
    const f = (m: number): Col => [col[0] * m, col[1] * m, col[2] * m];
    const i0 = this.ecke(x - qx * w / 2, y, z - qz * w / 2, nn, L, vv(t0), f(dk), a, art, um, 0);
    const i1 = this.ecke(x + qx * w / 2, y, z + qz * w / 2, nn, Q, vv(t0), f(dk), a, art, um, 0);
    const i2 = this.ecke(x + qx * w / 2 + bx * ob, y + oy, z + qz * w / 2 + bz * ob, nn, Q, vv(t1), f(1), a, art, um, wi);
    const i3 = this.ecke(x - qx * w / 2 + bx * ob, y + oy, z - qz * w / 2 + bz * ob, nn, L, vv(t1), f(1), a, art, um, wi);
    this.idx.push(i0, i1, i2, i0, i2, i3);
  }
  /** Rohr entlang von Punkten [x, y, z, Halbmesser]; Oberfläche aus R (oder glatt gefärbt) */
  rohr(pts: [number, number, number, number][], seiten: number, R: Rect, col: Col, a: Anker, art: number, wind = 0, deckel = false) {
    const ring: number[][] = [];
    for (let i = 0; i < pts.length; i++) {
      const [x, y, z, r] = pts[i], row: number[] = [];
      for (let s = 0; s <= seiten; s++) {
        const w = (s / seiten) * Math.PI * 2, cx = Math.cos(w), cz = Math.sin(w);
        row.push(this.ecke(x + cx * r, y, z + cz * r, [cx, 0.15, cz], (R.x + 2 + (s / seiten) * (R.w - 4)) / ATLAS, (R.y + R.h - 2 - (i / (pts.length - 1)) * (R.h - 4)) / ATLAS, col, a, art, 0, wind * i / (pts.length - 1)));
      }
      ring.push(row);
    }
    for (let i = 0; i < ring.length - 1; i++) for (let s = 0; s < seiten; s++) this.idx.push(ring[i][s], ring[i + 1][s], ring[i + 1][s + 1], ring[i][s], ring[i + 1][s + 1], ring[i][s + 1]);
    if (deckel) {
      const [x, y, z] = pts[pts.length - 1], m = this.ecke(x, y + 0.004, z, [0, 1, 0], (R.x + R.w / 2) / ATLAS, (R.y + 8) / ATLAS, [col[0] * 1.25, col[1] * 1.25, col[2] * 1.25], a, art, 0, wind);
      const last = ring[ring.length - 1];
      for (let s = 0; s < seiten; s++) this.idx.push(last[s], m, last[s + 1]);
    }
  }
  /** rundliche Frucht (Kakaoschote): länglich, mit Rippen in der Färbung */
  frucht(x: number, y: number, z: number, r: number, l: number, kipp: number, yaw: number, col: Col, a: Anker) {
    const S = 7, H = 5, ids: number[][] = [];
    for (let j = 0; j <= H; j++) {
      const t = j / H, w = Math.sin(Math.PI * (0.04 + 0.92 * t)) * (t < 0.5 ? 1 : 0.92), row: number[] = [];
      for (let i = 0; i <= S; i++) {
        const an = (i / S) * Math.PI * 2, lx = Math.cos(an) * w * r, lz = Math.sin(an) * w * r, ly = (0.5 - t) * l;
        // kippen um die z-Achse, dann drehen
        const kx = lx * Math.cos(kipp) - ly * Math.sin(kipp), ky = lx * Math.sin(kipp) + ly * Math.cos(kipp);
        const X = kx * Math.cos(yaw) - lz * Math.sin(yaw), Zz = kx * Math.sin(yaw) + lz * Math.cos(yaw);
        const nx = Math.cos(an) * w, nz = Math.sin(an) * w, m = i % 2 ? 1.12 : 0.82;
        row.push(this.ecke(x + X, y + ky, z + Zz, norm([nx * Math.cos(yaw) - nz * Math.sin(yaw), (0.5 - t) * 1.2 + 0.2, nx * Math.sin(yaw) + nz * Math.cos(yaw)]),
          (GLATT.x + GLATT.w / 2) / ATLAS, (GLATT.y + GLATT.h / 2) / ATLAS, [col[0] * m, col[1] * m, col[2] * m], a, FRUCHT, 0, 0));
      }
      ids.push(row);
    }
    for (let j = 0; j < H; j++) for (let i = 0; i < S; i++) this.idx.push(ids[j][i], ids[j][i + 1], ids[j + 1][i + 1], ids[j][i], ids[j + 1][i + 1], ids[j + 1][i]);
  }
}
const norm = (v: Col): Col => { const l = Math.hypot(...v) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
/** leicht unterschiedliche Tönung je Pflanze */
const ton = (r: Rnd, s = 0.16): Col => { const m = 1 - s / 2 + r() * s, w = (r() - 0.5) * s * 0.6; return [m + w, m, m - w]; };
const linear = (hex: number): Col => { const c = new THREE.Color(hex); return [c.r, c.g, c.b]; };

/** Reihen (z) und Plätze (x) auf der Kachel, leicht verrückt */
function plaetze(r: Rnd, reihen: number, je: number, jx = 0.35, jz = 0.02): [number, number][] {
  const out: [number, number][] = [];
  for (let j = 0; j < reihen; j++) for (let i = 0; i < je; i++) out.push([(i + 0.5 + (r() - 0.5) * jx) / je - 0.5, (j + 0.5) / reihen - 0.5 + (r() - 0.5) * jz * 2]);
  return out;
}

const VORLAGE: Record<Sorte, (b: Bau, s: Stufe, r: Rnd, R: Rect) => void> = {
  getreide(b, s, r, R) {
    const [reihen, je, w] = ([[6, 11, 0.17], [6, 6, 0.23], [3, 5, 0.4]] as const)[s];
    for (const [x, z] of plaetze(r, reihen, je, 0.7, 0.026)) {
      const yaw = r() * 3.14, h = 0.29 + r() * 0.08;
      b.karte(x, 0, z, yaw, (r() - 0.5) * 0.7, w * (0.85 + r() * 0.3), h, R, [x, 0, z, r()], { dunkel: 0.4, col: ton(r, 0.26), spiegel: r() < 0.5 });
    }
    // Garben auf dem abgeernteten Feld
    if (s < 2) for (const [x, z] of [[-0.3, -0.24], [0.04, 0.2], [0.33, -0.08]]) {
      const a: Anker = [x, 0, z, r()], ph = r() * 6;
      const P: [number, number, number, number][] = [[x, -0.01, z, 0.072], [x, 0.09, z, 0.04], [x, 0.12, z, 0.036], [x, 0.21, z, 0.085]];
      b.rohr(P.map(([px, py, pz, rr]) => [px + Math.cos(ph) * py * 0.12, py, pz + Math.sin(ph) * py * 0.12, rr]), s ? 5 : 8, GARBE, [1.05, 1, 0.92], a, GARBENTEIL, 0, true);
      b.rohr([[x + Math.cos(ph) * 0.012, 0.092, z + Math.sin(ph) * 0.012, 0.044], [x + Math.cos(ph) * 0.014, 0.112, z + Math.sin(ph) * 0.014, 0.042]], s ? 5 : 8, GARBE, [0.55, 0.42, 0.26], a, GARBENTEIL);
    }
  },
  baumwolle(b, s, r, R) {
    const [reihen, je] = ([[4, 5], [4, 3], [2, 3]] as const)[s];
    for (const [x, z] of plaetze(r, reihen, je, 0.3)) strauch(b, r, R, x, z, s === 0 ? 0.24 : s === 1 ? 0.3 : 0.44, 0.25, s === 0 ? 4 : s === 1 ? 3 : 2);
  },
  gewuerze(b, s, r, R) {
    const [reihen, je] = ([[4, 4], [4, 3], [2, 3]] as const)[s];
    for (const [x, z] of plaetze(r, reihen, je, 0.3)) strauch(b, r, R, x, z, s === 0 ? 0.27 : s === 1 ? 0.31 : 0.45, 0.27, s === 0 ? 4 : s === 1 ? 3 : 2);
  },
  zuckerrohr(b, s, r, R) {
    const [reihen, je, w] = ([[4, 5, 0.36], [4, 3, 0.44], [2, 3, 0.56]] as const)[s];
    for (const [x, z] of plaetze(r, reihen, je, 0.4)) {
      const a: Anker = [x, 0, z, r()], y0 = r() * 3.14, h = 0.72 + r() * 0.16, col = ton(r);
      for (let k = 0; k < (s === 2 ? 1 : 2); k++) b.karte(x, 0, z, y0 + k * 1.45, (r() - 0.5) * 0.3, w, h, R, a, { dunkel: 0.34, col, spiegel: r() < 0.5 });
    }
  },
  tabak(b, s, r, R) {
    const reihen = 3, je = 3, nb = [9, 6, 4][s];
    for (const [x, z] of plaetze(r, reihen, je, 0.22)) {
      const a: Anker = [x, 0, z, r()], h = 0.3 + r() * 0.05, col = ton(r), y0 = r() * 6;
      if (s === 0) b.rohr([[x, 0, z, 0.011], [x, h, z, 0.007]], 3, GLATT, linear(0x7d9a4a), a, PFLANZE, 1);
      for (let k = 0; k < nb; k++) {
        const t = k / nb, an = y0 + k * 2.4, L = lerp(0.2, 0.12, t) * (s ? 1.12 : 1), W = L * 0.62, y = h * (0.12 + 0.8 * t);
        const steil = lerp(0.35, 0.95, t);
        blattflaeche(b, x, y, z, an, L, W, steil, s === 0 ? 2 : 1, R, a, [col[0] * lerp(0.62, 1.05, t), col[1] * lerp(0.62, 1.05, t), col[2] * lerp(0.62, 1.05, t)]);
      }
      // rosa Blütenstand (erscheint beim Reifen)
      for (let k = 0; k < (s === 0 ? 2 : s === 1 ? 1 : 0); k++) b.karte(x, h - 0.02, z, y0 + k * 1.57, 0.12, 0.1, 0.11, BLUETE, [x, h - 0.02, z, a[3]], { art: FRUCHT, um: 0, dunkel: 0.85, wind: 1 });
    }
  },
  kakao(b, s, r, R) {
    for (const [x, z] of [[-0.25, -0.22], [0.25, 0.24]] as const) {
      const a: Anker = [x, 0, z, r()], h = 0.34, col = ton(r, 0.1), ph = r() * 6;
      const dx = Math.cos(ph) * 0.03, dz = Math.sin(ph) * 0.03;
      b.rohr([[x, -0.02, z, 0.034], [x + dx * 0.6, h * 0.5, z + dz * 0.6, 0.023], [x + dx, h, z + dz, 0.017]], [6, 4, 3][s], HOLZ, [0.75, 0.68, 0.6], a, PFLANZE);
      if (s === 0) for (let k = 0; k < 3; k++) { const an = ph + k * 2.1; b.rohr([[x + dx * 0.8, h * 0.72, z + dz * 0.8, 0.014], [x + Math.cos(an) * 0.13, h + 0.12, z + Math.sin(an) * 0.13, 0.007]], 4, HOLZ, [0.7, 0.62, 0.54], a, PFLANZE, 0.4); }
      // Krone: Zweige rundherum, außen flacher, innen steil
      const n = [15, 9, 5][s], w = [0.27, 0.33, 0.42][s];
      for (let k = 0; k < n; k++) {
        const t = (k + 0.5) / n, an = k * 2.4 + ph, rr = 0.12 * Math.sqrt(1 - t) + 0.02, lean = lerp(1.35, 0.15, Math.pow(t, 0.8)) + (r() - 0.5) * 0.2;
        const yy = h * lerp(0.72, 1.0, t) + 0.02;
        // Licht zeigt aus der Krone heraus
        const nn = norm([Math.cos(an) * (1 - t) * 1.1, 0.55 + t, Math.sin(an) * (1 - t) * 1.1]);
        b.karte(x + dx + Math.cos(an) * rr, yy, z + dz + Math.sin(an) * rr, an - Math.PI / 2, lean, w, w * 0.95, R, a, { dunkel: 0.6, col: col.map((v) => v * lerp(0.75, 1.1, t)) as Col, n: nn, spiegel: r() < 0.5, wind: 0.6 });
      }
      // Schoten: am Stamm und am Kronenrand, gelb bis rotbraun
      const farben = [0xd98a1f, 0xc4531c, 0xe0a52c, 0xa83a1c, 0xd46a1e];
      for (let k = 0; k < [10, 6, 3][s]; k++) {
        const an = ph + k * 2.4 + 0.5, stamm = k % 4 === 3, rr = stamm ? 0.05 : 0.2 + r() * 0.06, yy = stamm ? h * 0.5 : h * (1.0 + r() * 0.3) - rr * 0.25;
        const fx = x + dx + Math.cos(an) * rr, fz = z + dz + Math.sin(an) * rr;
        b.frucht(fx, yy, fz, s ? 0.05 : 0.04, s ? 0.14 : 0.125, 0.3, an, linear(farben[k % farben.length]), [fx, yy + 0.05, fz, a[3]]);
      }
    }
  },
  wein(b, s, r, R) {
    for (const z of [-0.25, 0.25]) {
      // Pfähle und zwei Drähte; laufen über die Kachelgrenze hinweg durch
      if (s < 2) {
        for (const x of [-0.25, 0.25]) b.rohr([[x, -0.05, z, 0.013], [x, 0.43, z, 0.0105]], s === 0 ? 5 : 3, HOLZ, [0.95, 0.88, 0.8], [x, 0, z, r()], FEST, 0, s === 0);
        if (s === 0) for (const y of [0.2, 0.36]) for (let i = 0; i < 4; i++) {
          // Draht: schmales Band, in Stücken (jedes Stück verschwindet mit seinem Platz)
          const x0 = -0.5 + i * 0.25, a: Anker = [x0 + 0.125, 0, z, 0.3], v = (GLATT.y + 20) / ATLAS, u = (GLATT.x + 20) / ATLAS, k: Col = [0.16, 0.14, 0.12];
          const i0 = b.ecke(x0, y, z - 0.003, [0, 1, 0], u, v, k, a, FEST, 0, 0), i1 = b.ecke(x0 + 0.25, y, z - 0.003, [0, 1, 0], u, v, k, a, FEST, 0, 0);
          const i2 = b.ecke(x0 + 0.25, y + 0.004, z + 0.003, [0, 1, 0], u, v, k, a, FEST, 0, 0), i3 = b.ecke(x0, y + 0.004, z + 0.003, [0, 1, 0], u, v, k, a, FEST, 0, 0);
          b.idx.push(i0, i1, i2, i0, i2, i3);
        }
      }
      const n = [6, 4, 3][s], w = [0.24, 0.31, 0.4][s];
      for (let i = 0; i < n; i++) {
        const x = (i + 0.5) / n - 0.5 + (r() - 0.5) * 0.03, a: Anker = [x, 0, z, r()], col = ton(r);
        if (s === 0) b.rohr([[x, -0.02, z, 0.013], [x + 0.012, 0.09, z + 0.006, 0.009], [x - 0.004, 0.2, z, 0.007]], 4, HOLZ, [0.5, 0.42, 0.36], a, PFLANZE);
        // Laub zu beiden Seiten des Drahts, oben zusammen
        for (const sd of s === 2 ? [0] : [-1, 1]) b.karte(x, 0.03, z + sd * 0.055, (r() - 0.5) * 0.3 + (sd > 0 ? Math.PI : 0), 0.2 + r() * 0.14, w, 0.4 + r() * 0.05, R, a, { dunkel: 0.6, col, n: norm([0, 0.9, sd * 0.6]), wind: 0.5, spiegel: r() < 0.5 });
        if (s < 2) b.karte(x, 0.27, z - 0.08, (r() - 0.5) * 0.8, 1.15, w * 0.95, 0.2, R, a, { dunkel: 0.95, col, n: [0, 1, 0], wind: 0.5, teil: [0.35, 0.95] });
        if (s < 2) for (const sd of [-1, 1]) {
          const tx = x + (r() - 0.5) * 0.08, ty = 0.13 + r() * 0.06, tz = z + sd * (0.085 + r() * 0.02);
          b.karte(tx, ty, tz, sd > 0 ? 0 : Math.PI, -0.1 * sd, 0.075, 0.1, TRAUBE, [tx, ty + 0.1, tz, a[3]], { art: FRUCHT, um: 0, dunkel: 0.8, n: norm([0, 0.8, sd * 0.7]), wind: 0.2 });
        }
      }
    }
  },
};

/** Busch aus nach außen geneigten Bildflächen: von oben eine runde Blattkuppel, von der Seite ein Strauch */
function strauch(b: Bau, r: Rnd, R: Rect, x: number, z: number, w: number, h: number, n: number) {
  const a: Anker = [x, 0, z, r()], y0 = r() * 6, col = ton(r), hh = h * (0.88 + r() * 0.24);
  for (let k = 0; k < n; k++) {
    const an = y0 + (k / n) * Math.PI * 2, lean = n > 2 ? 0.42 + r() * 0.22 : 0.3;
    b.karte(x - Math.cos(an) * 0.02, 0, z - Math.sin(an) * 0.02, an - Math.PI / 2, lean, w, hh * 1.08, R, a,
      { dunkel: 0.45, col, n: norm([Math.cos(an) * 0.55, 1, Math.sin(an) * 0.55]), spiegel: r() < 0.5, wind: 0.6 });
  }
}

/** ein einzelnes großes Blatt: steigt erst an und hängt dann über (seg Abschnitte), in der Mitte leicht gefaltet */
function blattflaeche(b: Bau, x: number, y: number, z: number, an: number, L: number, W: number, steil: number, seg: number, R: Rect, a: Anker, col: Col) {
  const dx = Math.cos(an), dz = Math.sin(an), e = 2 / ATLAS;
  let px = 0, py = 0;
  const row: number[][] = [];
  for (let i = 0; i <= seg; i++) {
    const t = i / seg, v = (R.y + R.h * (1 - t)) / ATLAS + (t > 0.5 ? e : -e);
    if (i) { const w = steil - (t - 0.5 / seg) * 1.35; px += Math.cos(w) * L / seg; py += Math.sin(w) * L / seg; }
    const nn = norm([-dx * 0.35 * Math.sin(steil) + dx * t * 0.5, 1, -dz * 0.35 * Math.sin(steil) + dz * t * 0.5]);
    const cc = col.map((q) => q * (0.7 + 0.3 * t)) as Col;
    row.push([-1, 1].map((s) => b.ecke(x + dx * px - dz * s * W / 2, y + py + 0.01, z + dz * px + dx * s * W / 2, nn, (R.x + (s < 0 ? 0 : R.w)) / ATLAS + (s < 0 ? e : -e) + s * -0.03, v, cc, a, PFLANZE, 1, 0.4 + 0.6 * t)));
  }
  for (let i = 0; i < seg; i++) b.idx.push(row[i][0], row[i][1], row[i + 1][1], row[i][0], row[i + 1][1], row[i + 1][0]);
}

export function feldVorlage(sorte: Sorte, stufe: Stufe): THREE.BufferGeometry {
  const b = new Bau(), i = SORTEN.indexOf(sorte);
  if (stufe === 2) b.hell = 0.82;
  VORLAGE[sorte](b, stufe, rng(100 + i * 10 + stufe), zelle(i));
  return b.geo();
}

// ---------------------------------------------------------------------------------------------
// Material: Wachsen, Reifen, Mähen, Wind
// ---------------------------------------------------------------------------------------------

/** je Sorte: bleibt nach der Ernte stehen (0/1), Stoppelhöhe, Wind, Beginn der Farbe „reif“ */
const WERTE: Record<Sorte, [number, number, number, number]> = {
  getreide: [0, 0.075, 1.0, 0.58], baumwolle: [0, 0.042, 0.35, 0.62], zuckerrohr: [0, 0.076, 0.16, 0.6], tabak: [0, 0.045, 0.3, 0.66],
  gewuerze: [1, 0, 0.35, 0.6], kakao: [1, 0, 0.12, 0.6], wein: [1, 0, 0.18, 0.62],
};

const ECKEN_KOPF = /* glsl */ `#include <common>
uniform float uWind;
uniform sampler2D uFeld;
uniform float uFN;
uniform vec4 uClearBox;
uniform vec4 uSorte;
attribute vec4 aZust; // Reife, Mähen (0 = nein, sonst Fortschritt), schon einmal geerntet, Zufall
attribute vec4 aAnker;
attribute vec3 aTeil;
varying float vReif;
varying float vSchnitt;
varying float vHoehe;
varying float vWelle;`;

const ECKEN = /* glsl */ `#include <begin_vertex>
vReif = 0.0; vSchnitt = 9.0; vWelle = 0.0;
{
  vec3 fuss = vec3(aAnker.x, 0.0, aAnker.z);
  vec3 wb = (modelMatrix * instanceMatrix * vec4(fuss, 1.0)).xyz;
  float rnd = fract(aAnker.w + aZust.w * 7.3);
  float reife = aZust.x, alt = aZust.z;
  // der Schnitter geht einmal quer über das Feld: davor steht noch reife Frucht, dahinter Stoppeln
  bool steht = aZust.y > 0.0 && aAnker.x + 0.5 + (rnd - 0.5) * 0.12 > aZust.y * 1.2;
  if (steht) reife = 1.0;
  float art = aTeil.x, dauer = uSorte.x;
  float r0 = dauer < 0.5 && alt > 0.5 ? 0.15 : 0.015;
  float g = clamp((reife - r0 - rnd * 0.05) / (0.74 - r0), 0.0, 1.0);
  if (dauer > 0.5 && alt > 0.5) g = 1.0;
  float hs = g * (2.0 - g) * (0.9 + 0.2 * rnd), ws = 0.32 + 0.68 * sqrt(g);
  if (g <= 0.0) ws = 0.0;
  if (art < 0.5) {
    bool stoppel = dauer < 0.5 && alt > 0.5 && !steht && reife < r0;
    if (stoppel) {
      // Stoppeln: die reife Pflanze, dicht über dem Boden abgeschnitten; sie verrotten, bevor die neue Saat kommt
      vReif = 1.0;
      vSchnitt = uSorte.y * (0.75 + 0.5 * rnd);
      transformed.xz = fuss.xz + (transformed.xz - fuss.xz) * uSorte.y / 0.055 * 0.72;
      transformed.y -= smoothstep(0.05, r0, reife) * (vSchnitt + 0.01);
    } else {
      transformed.xz = fuss.xz + (transformed.xz - fuss.xz) * ws;
      transformed.y *= hs;
      vReif = aTeil.y * smoothstep(uSorte.w, 0.97, reife + (rnd - 0.5) * 0.14);
    }
  } else if (art > 1.5 && art < 2.5) {
    // Früchte schwellen an
    transformed = aAnker.xyz + (transformed - aAnker.xyz) * smoothstep(uSorte.w - 0.05, 0.93, reife + (rnd - 0.5) * 0.12);
    transformed.y += aAnker.y * (hs - 1.0);
    if (g < 0.8) transformed = fuss;
  } else if (art > 2.5) {
    // Garben: stehen kurz nach dem Mähen auf dem Stoppelfeld, dann werden sie eingefahren
    float da = alt > 0.5 && !steht && aZust.x < 0.3 ? (1.0 - smoothstep(0.075, 0.1, reife + rnd * 0.05)) : 0.0;
    transformed = fuss + (transformed - fuss) * da;
  }
  vHoehe = transformed.y;
  // Rand: dieselbe weiche Grenze wie der Ackerboden; Bau-Vorschau: Grundfläche frei
  float rand = step(0.44 + 0.1 * rnd, texture2D(uFeld, wb.xz / uFN).r);
  float inBox = step(uClearBox.x, wb.x) * step(wb.x, uClearBox.z) * step(uClearBox.y, wb.z) * step(wb.z, uClearBox.w);
  rand *= 1.0 - inBox;
  transformed = fuss + (transformed - fuss) * rand;
  // Wind: Böen laufen als Wellen über das ganze Feld
  float ph = wb.x * 1.15 + wb.z * 0.8;
  float boe = sin(uWind * 1.75 - ph) * 0.6 + sin(uWind * 2.9 - ph * 2.3 + rnd * 2.5) * 0.25 + sin(uWind * 0.6 - ph * 0.35) * 0.35;
  float k = aTeil.z * uSorte.z * min(1.0, transformed.y * 3.4) * rand;
  vec2 wi = vec2(0.075, 0.045) * (boe + 0.35) * k;
  // Weltrichtung in die gedrehte Kachel umrechnen
  vec2 ax = vec2(instanceMatrix[0][0], instanceMatrix[0][2]), az = vec2(instanceMatrix[2][0], instanceMatrix[2][2]);
  transformed.xz += vec2(dot(wi, ax), dot(wi, az));
  transformed.y -= abs(boe + 0.35) * k * 0.012;
  vWelle = boe * aTeil.z * uSorte.z;
}`;

/** Deckkraft: jung und reif überblenden, in der Ferne nicht ausdünnen, Stoppeln abschneiden */
const BILD = /* glsl */ `
if (vHoehe > vSchnitt) discard;
#ifdef USE_MAP
{
  vec4 pa = texture2D(map, vMapUv);
  if (vReif > 0.004) pa = mix(pa, texture2D(map, vMapUv + vec2(0.25, 0.0)), vReif);
  vec2 tx = vMapUv * ${ATLAS.toFixed(1)};
  vec2 dx = dFdx(tx), dy = dFdy(tx);
  float lod = 0.5 * log2(max(dot(dx, dx), dot(dy, dy)));
  pa.a *= 1.0 + max(lod, 0.0) * 0.34;
  diffuseColor *= pa;
}
#endif`;

function einbauen(sh: { vertexShader: string; fragmentShader: string; uniforms: Record<string, THREE.IUniform> }, wind: THREE.IUniform, werte: THREE.Vector4) {
  sh.uniforms.uWind = wind;
  sh.uniforms.uFeld = feldUni.uFeld;
  sh.uniforms.uFN = feldUni.uFN;
  sh.uniforms.uClearBox = placeClear.uClearBox;
  sh.uniforms.uSorte = { value: werte };
  sh.vertexShader = sh.vertexShader.replace('#include <common>', ECKEN_KOPF).replace('#include <begin_vertex>', ECKEN);
  sh.fragmentShader = sh.fragmentShader
    .replace('#include <common>', '#include <common>\nvarying float vReif;\nvarying float vSchnitt;\nvarying float vHoehe;\nvarying float vWelle;')
    .replace('#include <map_fragment>', BILD);
}

export function feldMaterialien(sorte: Sorte, wind: THREE.IUniform): { mat: THREE.MeshStandardMaterial; tiefe: THREE.MeshDepthMaterial } {
  const map = feldAtlas(), werte = new THREE.Vector4(...WERTE[sorte]);
  const mat = new THREE.MeshStandardMaterial({ map, vertexColors: true, roughness: 0.86, metalness: 0, side: THREE.DoubleSide, alphaTest: 0.5 });
  mat.onBeforeCompile = (sh) => {
    einbauen(sh, wind, werte);
    sh.fragmentShader = sh.fragmentShader
      // Wellen im Feld: wo sich die Halme neigen, glänzen sie heller
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= 1.0 + vWelle * 0.13;')
      .replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', ''));
  };
  mat.customProgramCacheKey = () => 'feldpflanze-v1';
  const tiefe = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.5, side: THREE.DoubleSide });
  tiefe.onBeforeCompile = (sh) => einbauen(sh, wind, werte);
  tiefe.customProgramCacheKey = () => 'feldpflanze-schatten-v1';
  return { mat, tiefe };
}
