// Platz zwischen den Tieren: Alle Weidetiere, das Wild und die Leute dazwischen (Jäger, Holzfäller) stehen in einer gemeinsamen
// Karte, egal zu welchem Hof oder Rudel sie gehören. Wer losläuft, meldet seinen ganzen Weg an; wer ruht, belegt den Umriss seines Körpers. So laufen und liegen
// Tiere benachbarter Höfe nicht ineinander, ohne dass sich jemand im Gehen zurechtrücken muss.

/** Umriss eines Tiers: eine Strecke vom Hinterteil bis zum Kopf (Felder, von der Mitte aus) mit rundem Rand (dick = halbe Breite) */
export interface Umriss { hinten: number; vorn: number; dick: number }
/** gemessen an den Modellen über alle Bewegungen (Grundgröße) */
const UMRISS: Record<string, Umriss> = {
  schaf: { hinten: 0.087, vorn: 0.14, dick: 0.077 }, schwein: { hinten: 0.11, vorn: 0.155, dick: 0.095 },
  hirsch: { hinten: 0.14, vorn: 0.235, dick: 0.07 }, hirschkuh: { hinten: 0.13, vorn: 0.215, dick: 0.065 },
};
/** Umriss eines Menschen (aufrecht, in jeder Blickrichtung gleich) */
export const MENSCH: Umriss = { hinten: 0, vorn: 0.001, dick: 0.075 };
/** Lage alle SCHRITT Sekunden: x, z, Blickrichtung */
export interface Bahn { p: number[]; x0: number; z0: number; x1: number; z1: number }
export const SCHRITT = 0.05;
/** ein Tier in der gemeinsamen Karte; t = Zeit seit dem Loslaufen (nur mit Bahn wichtig) */
export interface Koerper { x: number; z: number; dir: number; t: number; umriss: Umriss; bahn: Bahn | null; zelle?: number; /** Es steht jemandem im Weg: so weit und auf diesem Weg will er vorbei */ stoert?: Vorbei | null }
/** Jemand kommt nicht vorbei: wer, die nächsten Punkte seines Wegs (x, z, x, z …), und wartet er schon länger? */
export interface Vorbei { wer: Koerper; punkte: number[]; lang: boolean }

/** so viel Luft bleibt zwischen zwei Tieren beim Vorbeigehen und dort, wo eines stehen bleibt */
export const VORBEI = 0.04, STEHT = 0.1;
/** Kästchen der Karte (Felder): größer als zwei angemeldete Wege weit reichen */
const KASTEN = 4;
/** so weit kommt der Umriss von zwei Lagen einer Bahn zur übernächsten höchstens (Felder, samt Drehen) */
export const HUB = 0.06;

export const umriss = (art: string, groesse: number): Umriss => { const u = UMRISS[art] ?? UMRISS.schaf; return { hinten: u.hinten * groesse, vorn: u.vorn * groesse, dick: u.dick * groesse }; };

const punktStrecke = (px: number, pz: number, ax: number, az: number, bx: number, bz: number): number => {
  const dx = bx - ax, dz = bz - az, w = Math.max(0, Math.min(1, ((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz)));
  return Math.hypot(px - ax - dx * w, pz - az - dz * w);
};
/** Luft zwischen zwei Umrissen an diesen Orten (unter 0 = sie überdecken sich; weit weg: grob geschätzt) */
export function luft(a: Umriss, ax: number, az: number, ad: number, b: Umriss, bx: number, bz: number, bd: number): number {
  const grob = Math.hypot(bx - ax, bz - az) - a.vorn - a.dick - b.vorn - b.dick;
  if (grob > STEHT) return grob;
  const as = Math.sin(ad), ac = Math.cos(ad), bs = Math.sin(bd), bc = Math.cos(bd);
  const a0x = ax - as * a.hinten, a0z = az - ac * a.hinten, a1x = ax + as * a.vorn, a1z = az + ac * a.vorn, b0x = bx - bs * b.hinten, b0z = bz - bc * b.hinten, b1x = bx + bs * b.vorn, b1z = bz + bc * b.vorn;
  const seite = (px: number, pz: number, qx: number, qz: number, rx: number, rz: number) => (qx - px) * (rz - pz) - (qz - pz) * (rx - px);
  let d = 0;
  if (!(seite(a0x, a0z, a1x, a1z, b0x, b0z) * seite(a0x, a0z, a1x, a1z, b1x, b1z) < 0 && seite(b0x, b0z, b1x, b1z, a0x, a0z) * seite(b0x, b0z, b1x, b1z, a1x, a1z) < 0))
    d = Math.min(punktStrecke(a0x, a0z, b0x, b0z, b1x, b1z), punktStrecke(a1x, a1z, b0x, b0z, b1x, b1z), punktStrecke(b0x, b0z, a0x, a0z, a1x, a1z), punktStrecke(b1x, b1z, a0x, a0z, a1x, a1z));
  return d - a.dick - b.dick;
}

export class Tierplatz {
  private zellen = new Map<number, Koerper[]>();
  leeren() { this.zellen.clear(); }
  /** Tier eintragen bzw. nach einem Schritt nachführen */
  setze(t: Koerper) {
    const z = Math.floor(t.x / KASTEN) * 4096 + Math.floor(t.z / KASTEN);
    if (z === t.zelle) return;
    this.weg(t);
    t.zelle = z;
    const l = this.zellen.get(z);
    if (l) l.push(t); else this.zellen.set(z, [t]);
  }
  weg(t: Koerper) {
    const l = t.zelle === undefined ? undefined : this.zellen.get(t.zelle), i = l ? l.indexOf(t) : -1;
    if (i >= 0) l!.splice(i, 1);
    t.zelle = undefined;
  }
  /** alle anderen Tiere, die selbst oder mit ihrem Weg näher als weit an (x, z) herankommen */
  nachbarn(t: Koerper | null, x: number, z: number, weit: number, aus: Koerper[] = []): Koerper[] {
    aus.length = 0;
    const kx = Math.floor(x / KASTEN), kz = Math.floor(z / KASTEN);
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const o of this.zellen.get((kx + i) * 4096 + kz + j) ?? []) {
      if (o === t) continue;
      const b = o.bahn, dx = b ? Math.max(b.x0 - x, 0, x - b.x1) : o.x - x, dz = b ? Math.max(b.z0 - z, 0, z - b.z1) : o.z - z;
      if (dx * dx + dz * dz < weit * weit) aus.push(o);
    }
    return aus;
  }
  /** Luft von einem Umriss an dieser Stelle zu einem anderen Tier, auch zu dem Weg, den es noch vor sich hat (weiter als 0,5: 0,5) */
  zu(u: Umriss, x: number, z: number, dir: number, o: Koerper): number {
    let d = Math.min(0.5, luft(u, x, z, dir, o.umriss, o.x, o.z, o.dir));
    const b = o.bahn;
    if (!b) return d;
    if (x < b.x0 - 0.9 || x > b.x1 + 0.9 || z < b.z0 - 0.9 || z > b.z1 + 0.9) return Math.min(d, 0.2);
    for (let i = Math.ceil(o.t / SCHRITT / 2) * 6; i < b.p.length;) {
      const l = luft(u, x, z, dir, o.umriss, b.p[i], b.p[i + 1], b.p[i + 2]);
      if (l < d) d = l;
      i += 6 * Math.max(1, Math.floor((l - d) / HUB)); // so viele Lagen lang kann es nicht näher kommen
    }
    const e = b.p.length - 3;
    return Math.min(d, luft(u, x, z, dir, o.umriss, b.p[e], b.p[e + 1], b.p[e + 2]));
  }
  /** Ist hier Platz? von = bisherige Lage: Wer schon zu nah steht, darf sich entfernen */
  frei(u: Umriss, x: number, z: number, dir: number, unter: Koerper[], rand: number, von?: Koerper): boolean {
    for (const o of unter) { const d = this.zu(u, x, z, dir, o); if (d < rand && !(von && d >= this.zu(u, von.x, von.z, von.dir, o))) return false; }
    return true;
  }
}
