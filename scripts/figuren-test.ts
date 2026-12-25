// Figuren-Test ohne Browser: Laufen Leute, Karren und Tiere richtig (nie durch Gebäude, ohne Sprünge)? Sitzen Axthieb und Schuss im
// richtigen Augenblick? Flieht das Wild vor dem Jäger, bleibt das Fischerboot auf dem Wasser?
// Nutzt die echte Spiellogik und die echten Angaben der Modelle (JSON), aber ein einfaches Ersatz-Netz mit zwei Knochen.
// Ausführen im Projektordner:
//   npx esbuild scripts/figuren-test.ts --bundle --platform=node --outfile=/tmp/figuren-test.cjs && node /tmp/figuren-test.cjs
// Beendet sich mit Fehlercode 1, wenn eine Prüfung fehlschlägt.
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
const g0 = globalThis as unknown as Record<string, unknown>;
g0.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
import { BUILDINGS } from '../src/data';
import { Game } from '../src/game';
import type { Building } from '../src/game';
import { UnitLayer } from '../src/render/units';
import { CartLayer } from '../src/render/carts';
import { FigurenEbene, SOLDATEN, TIERE, BERUFE, schlagzeit } from '../src/render/figuren';
import type { Bewegung, FigurDatei, FigurMeta } from '../src/render/figuren';
import { ArbeiterLeben, WeideLeben, fussweg, streckeFrei } from '../src/render/figurenleben';
import { FischerLeben, JaegerLeben, WildLeben } from '../src/render/jagdundfang';
import type { Wild } from '../src/render/jagdundfang';
import { MENSCH, Tierplatz, luft } from '../src/render/tierplatz';
import { Fx } from '../src/render/fx';
import { Terrain } from '../src/render/terrain';
import { wasserstand, wellenhoehe } from '../src/render/water';

let fehler = 0;
const pruefe = (was: string, ok: boolean, dazu = '') => { console.log(`${ok ? 'ok    ' : 'FEHLER'} ${was}${dazu ? ` – ${dazu}` : ''}`); if (!ok) fehler++; };
const meta = (id: string) => JSON.parse(readFileSync(`public/models/figuren/${id}.json`, 'utf8')) as FigurMeta;

/** haengt = Knochen, dem das ganze Netz folgt (1 = der bewegte) */
function ersatz(m: FigurMeta, haengt = 0): FigurDatei {
  const k = [new THREE.Bone(), new THREE.Bone()];
  k[0].name = 'wurzel'; k[1].name = 'sattel'; k[1].position.y = 1; k[0].add(k[1]);
  const geo = new THREE.BoxGeometry(0.3, 1, 0.3), n = geo.attributes.position.count;
  geo.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint8Array(n * 4).fill(haengt), 4));
  geo.setAttribute('skinWeight', new THREE.BufferAttribute(new Float32Array(n * 4).map((_, i) => (i % 4 ? 0 : 1)), 4));
  const scene = new THREE.Group(), netz = new THREE.SkinnedMesh(geo, new THREE.MeshStandardMaterial());
  netz.name = 'nah'; scene.add(k[0], netz); scene.updateMatrixWorld(true); netz.bind(new THREE.Skeleton(k));
  const zeiten = [0, 0.5, 1];
  return { scene, animations: m.bewegungen!.map((b) => new THREE.AnimationClip(b.name, b.dauer, [new THREE.VectorKeyframeTrack('sattel.position', zeiten.map((t) => t * b.dauer), [0, 1, 0, 0, 1.2, 0, 0, 1, 0])])) };
}

/** neue Welt mit Kontor auf der größten Insel, viel Geld und vollem Lager */
function neueWelt(seed: number) {
  const g = Game.create(seed, 2); g.seen.fill(1);
  const isl = [...g.islands].sort((p, q) => q.land - p.land)[0], ship = g.myShips()[0];
  outer: for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
    if (!g.canPlace('kontor', x, y, 0, true).ok) continue;
    for (const [rx, ry] of g.ring({ type: 'kontor', x, y })) if (g.tiles[g.idx(rx, ry)] === 0) { ship.x = rx + 0.5; ship.y = ry + 0.5; break; }
    if (g.place('kontor', x, y).ok) break outer;
  }
  g.players[0].money = 1e7;
  for (const t of ['holzfaeller', 'schaffarm', 'schweinezucht', 'haus', 'jagdhuette'] as const) g.unlocked.add(t);
  const lager = g.lagerOf(0, isl.id)!, voll = (n = 90) => { for (const w of Object.keys(lager) as (keyof typeof lager)[]) lager[w] = n; };
  voll();
  return { g, isl, voll };
}

async function main() {
  // 1) Schlag-Takt
  const b = { dauer: 1.4, treffer: 0.6 } as Bewegung;
  pruefe('Schlag: Treffer genau im Augenblick des Schadens', Math.abs(schlagzeit(b, 0, 5)! - 0.6) < 1e-9 && Math.abs(schlagzeit(b, 5, 0)! - 0.6) < 1e-9);
  pruefe('Schlag: enger Takt läuft gleichmäßig schneller', Math.abs(schlagzeit(b, 0.5, 0.5)! - ((0.6 + 0.7) % 1.4)) < 1e-9);
  pruefe('Schlag: weiter Takt hat Ruhe dazwischen', schlagzeit(b, 2, 2) === null);

  // 2) Zuordnung: jede Art hat einen Namen, alle gibt es im Manifest
  const man = JSON.parse(readFileSync('public/models/manifest.json', 'utf8'));
  const alle = [...new Set([...Object.values(SOLDATEN).flatMap((q) => [q.art, q.dazu]), ...Object.values(TIERE).flat(), ...Object.values(BERUFE).flatMap((q) => [q.art, 'dazu' in q ? q.dazu : undefined])])].filter((id): id is string => !!id);
  for (const id of alle) pruefe(`Modell „${id}“ steht im Manifest`, man[`figur-${id}`]?.art === 'figur' && !!man[`figur-${id}`].meta?.bewegungen);

  // 3) Ebene mit Ersatz-Netzen
  const e = new FigurenEbene();
  const metas = new Map(['arbeiter', 'schaf', 'soldat'].map((id) => [id, { ...meta(id), anker: ['sattel'] }]));
  e.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }])));
  e.lade = async (id) => ersatz(metas.get(id)!);
  for (const id of metas.keys()) pruefe(`${id}: vor dem Laden keine Figur (alte bleibt)`, e.figur(id, 1) === null);
  await new Promise((r) => setTimeout(r, 30));
  pruefe('Arten geladen', e.bereit('arbeiter', 'schaf', 'soldat'));
  pruefe('fehlende Art stört nicht', e.figur('gibtesnicht', 1) === null);

  // Füße rutschen nicht: nach genau einem „weg“ ist genau eine Schleife vorbei
  const A = e.art('arbeiter')!, gehen = A.bew.get('gehen')!;
  let f = null as ReturnType<FigurenEbene['figur']>;
  const N = 50;
  for (let i = 0; i <= N; i++) { e.beginn(1 / 60, 1 / 60); f = e.figur('arbeiter', 7)!; f.ort((gehen.weg * 0.999 * i) / N, 0, Math.PI / 2).geht(); f.weiter(1 / 60); }
  pruefe('Schrittlänge = zurückgelegte Strecke', Math.abs(f!.zeit / gehen.dauer - 0.999) < 0.01, `${(f!.zeit / gehen.dauer).toFixed(3)} Schleifen auf ${gehen.weg.toFixed(3)} Felder`);
  // Pause: Bild steht
  e.beginn(0, 1 / 60); const z0 = f!.zeit; e.figur('arbeiter', 7)!.ort(f!.x, f!.z, 0).tut('stehen'); pruefe('Pause: Bewegung steht still', f!.zeit === z0);
  // Fester Platz bei einer anderen Figur (Fischer im Boot)
  e.beginn(1 / 60, 1 / 60);
  const t = e.figur('soldat', 1)!.ort(3, 4, Math.PI / 2, 1, true).tut('gehen', 0), r = e.figur('arbeiter', 99)!.an(t, [0, 1, 0.5], 1);
  pruefe('Figur sitzt an ihrem Platz bei der anderen', Math.abs(r.x - 3 - 0.5 * t.art.massstab) < 1e-3 && Math.abs(r.z - 4) < 1e-3 && Math.abs(r.y - (1 + t.art.massstab)) < 2e-3 && Math.abs(r.dreh - Math.PI / 2 - 1) < 1e-6, `${r.x.toFixed(3)}, ${r.y.toFixed(3)}, ${r.z.toFixed(3)}`);

  // 4) echtes Spiel: Holzfäller und Schaffarm mit Häusern ringsum
  const g = Game.create(20261031, 2);
  g.seen.fill(1);
  const isl = [...g.islands].sort((p, q) => q.land - p.land)[0], ship = g.myShips()[0];
  for (const typ of ['holzfaeller', 'schaffarm', 'haus', 'jagdhuette', 'fischer'] as const) g.unlocked.add(typ);
  outer: for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
    if (!g.canPlace('kontor', x, y, 0, true).ok) continue;
    for (const [rx, ry] of g.ring({ type: 'kontor', x, y })) if (g.tiles[g.idx(rx, ry)] === 0) { ship.x = rx + 0.5; ship.y = ry + 0.5; break; }
    if (g.place('kontor', x, y).ok) break outer;
  }
  g.players[0].money = 1e7;
  const lager = g.lagerOf(0, isl.id)!;
  const voll = () => { for (const w of Object.keys(lager) as (keyof typeof lager)[]) lager[w] = 90; };
  const setze = (typ: 'holzfaeller' | 'schaffarm' | 'haus' | 'jagdhuette' | 'fischer', n: number, um?: Building): Building[] => {
    const aus: Building[] = [], c: [number, number, number][] = [];
    voll();
    for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) if (g.canPlace(typ, x, y, 0).ok) c.push([x, y, um ? -Math.hypot(x - um.x, y - um.y) : g.siteEfficiency(typ, x, y)]);
    c.sort((p, q) => q[2] - p[2]);
    for (const [x, y] of c) { if (aus.length >= n) break; if (!um && aus.some((o) => Math.hypot(o.x - x, o.y - y) < 6)) continue; voll(); if (g.place(typ, x, y, 0).ok) aus.push(g.buildings[g.buildings.length - 1]); }
    return aus;
  };
  const hf = setze('holzfaeller', 5), sf = setze('schaffarm', 3);
  for (const h of hf.slice(0, 3)) setze('haus', 3, h);
  for (const s of sf.slice(0, 2)) setze('haus', 2, s);
  pruefe('Siedlung steht', hf.length === 5 && sf.length >= 1, `${hf.length} Holzfäller, ${sf.length} Schaffarmen`);
  const leute = new ArbeiterLeben(g, e), weide = new WeideLeben(g, e);
  const staemme = new Map<number, { x: number; z: number }[]>();
  leute.umgebung = weide.umgebung = {
    staemme: (k) => { if (g.tiles[k] !== 3 || g.trees[k] < 0.3) return []; let l = staemme.get(k); if (!l) staemme.set(k, (l = [{ x: (k % g.size) + 0.35 + ((k * 7) % 10) / 33, z: ((k / g.size) | 0) + 0.35 + ((k * 3) % 10) / 33 }])); return l; },
    front: () => 0, kamera: () => Math.PI / 4,
  };
  let uhr = 0;
  const hiebe: [number, number, number][] = [], gefallen: [number, number][] = [];
  leute.hieb = (x, z) => hiebe.push([uhr, x, z]);
  g.ev.felled = (k: number) => { if (hf.some((h) => h.target === k)) gefallen.push([uhr, k]); };
  const drin = (x: number, z: number) => { const o = g.occ[g.idx(Math.floor(x), Math.floor(z))]; return !!o && !BUILDINGS[g.byId.get(o)!.type].gate; };
  const letzt = new Map<string, [number, number]>();
  let imHaus = 0, sprung = 0, schafDrin = 0, schafNah = 0, gesehen = 0, vmax = 0;
  const tunS = new Set<string>(), tunA = new Set<string>();
  let acc = 0;
  const dt = 1 / 30;
  for (let i = 0; i < 30 * 150; i++) {
    uhr += dt; acc += dt;
    while (acc >= 0.25) { for (const h of [...hf, ...sf]) { g.linked.add(h.id); g.inReach.add(h.id); h.stock = 0; } g.tick(0.25); acc -= 0.25; }
    g.alpha = acc / 0.25;
    e.beginn(dt, dt); leute.beginn(); weide.beginn();
    for (const h of hf) {
      leute.zeige(h, 'arbeiter');
      leute.wo(h.id).forEach((w, j) => {
        tunA.add(w.tun);
        const key = `a${h.id}-${j}`, v = letzt.get(key);
        if (w.tun === 'heim') { letzt.delete(key); return; }
        gesehen++;
        if (drin(w.x, w.z)) imHaus++;
        if (v) { const s = Math.hypot(w.x - v[0], w.z - v[1]); vmax = Math.max(vmax, s / dt); if (s > 0.06) sprung++; }
        letzt.set(key, [w.x, w.z]);
      });
    }
    for (const s of sf) {
      weide.zeige(s, 'schaf');
      const l = weide.tiere(s.id);
      l.forEach((q, j) => {
        tunS.add(q.tun);
        for (const d of [0, 0.2, -0.2]) if (drin(q.x + Math.sin(q.dir) * d, q.z + Math.cos(q.dir) * d)) schafDrin++;
        for (let m = 0; m < j; m++) if (Math.hypot(l[m].x - q.x, l[m].z - q.z) < 0.22) schafNah++;
        const key = `s${s.id}-${j}`, v = letzt.get(key);
        if (v && Math.hypot(q.x - v[0], q.z - v[1]) > 0.05) sprung++;
        letzt.set(key, [q.x, q.z]);
      });
    }
    leute.ende(); weide.ende();
    if (i === 30 * 60) { // mitten im Betrieb ein Haus daneben bauen: niemand steht danach im Neubau
      setze('haus', 2, sf[0]); for (const k of [...letzt.keys()]) letzt.delete(k);
    }
  }
  pruefe('Holzfäller laufen nie durch Gebäude', gesehen > 1000 && imHaus === 0, `${gesehen} Bilder, ${imHaus} im Haus`);
  pruefe('Holzfäller tun alles', ['heim', 'hin', 'arbeit', 'nach', 'zurueck'].every((x) => tunA.has(x)), [...tunA].join(', '));
  pruefe('niemand springt', sprung === 0, `${sprung} Sprünge, höchstes Tempo ${vmax.toFixed(2)} Felder/s`);
  // Zu jedem gefällten Baum gehört ein Hieb im selben Augenblick
  const ab = gefallen.filter(([z]) => z > 14), passt = ab.filter(([z]) => hiebe.some((h) => Math.abs(h[0] - z) <= dt * 1.5)).length;
  pruefe('letzter Axthieb, wenn der Baum fällt', ab.length > 10 && passt / ab.length > 0.9, `${passt} von ${ab.length} Bäumen, ${hiebe.length} Hiebe`);
  pruefe('Schafe stehen nie in Gebäuden', schafDrin === 0, `${schafDrin}`);
  pruefe('Schafe stehen nicht ineinander', schafNah < 60, `${schafNah} Bilder`);
  pruefe('Schafe grasen, laufen und liegen', ['grasen', 'gehen', 'ruhen', 'stehen', 'aufstehen'].every((x) => tunS.has(x)), [...tunS].join(', '));
  // 5) Fußweg um ein Haus herum
  let wege = 0, krumm = 0;
  for (const h of [...hf, ...sf]) {
    const frei = g.ring(h).filter(([x, y]) => g.inMap(x, y) && g.tiles[g.idx(x, y)] !== 0 && g.tiles[g.idx(x, y)] !== 4 && !g.occ[g.idx(x, y)]);
    for (const a of frei) for (const z of frei) {
      const w = fussweg(g, a[0] + 0.5, a[1] + 0.5, z[0] + 0.5, z[1] + 0.5);
      if (!w) continue;
      wege++;
      if (w.length > 2) krumm++;
      if (!w.every((p, i) => !i || streckeFrei(g, w[i - 1][0], w[i - 1][1], p[0], p[1], 0))) { wege = -1e9; }
    }
  }
  pruefe('Fußwege führen um Gebäude herum', wege > 50 && krumm > 5, `${wege} Wege, ${krumm} mit Knick`);
  // 6) alle Soldaten, Karren, Jäger, Fischer und Tiere mit ihren echten Angaben (Netze sind hier einfache Kästen)
  for (const id of alle) metas.set(id, { ...meta(id), anker: ['sattel'] });
  const e2 = new FigurenEbene();
  e2.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }])));
  e2.lade = async (id) => ersatz(metas.get(id)!);
  e2.vorladen(alle); await new Promise((r) => setTimeout(r, 80));
  pruefe('alle Arten geladen', alle.every((id) => e2.bereit(id)), alle.join(', '));
  const units = new UnitLayer(g, () => 0.2, e2), carts = new CartLayer(g, () => 0.2, e2);
  const kontor = g.kontor(0, isl.id)!, [kx, ky] = g.center(kontor);
  const kam = new THREE.PerspectiveCamera(40, 2, 0.1, 200);
  /** ein Bild: Spiel rechnen, dann alles zeigen */
  let acc2 = 0, uhr2 = 0;
  const bild = (n: number, spiel: boolean, mitte: [number, number], je?: () => void) => {
    kam.position.set(mitte[0] + 6, 8, mitte[1] + 9); kam.lookAt(mitte[0], 0, mitte[1]); kam.updateMatrixWorld();
    for (let i = 0; i < n; i++) {
      uhr2 += dt;
      if (spiel) { acc2 += dt; while (acc2 >= 0.25) { g.tick(0.25); acc2 -= 0.25; } g.alpha = acc2 / 0.25; }
      e2.beginn(dt, dt); carts.update(uhr2); units.update(uhr2, { x: mitte[0], z: mitte[1], dist: 14 }); je?.(); e2.ende(kam);
    }
  };

  // 6a) Gefecht auf freier Wiese: Mündungsfeuer an der Mündung, Pferd und Reiter gleich, Geschütz rutscht nicht
  {
    const frei = (x: number, y: number) => { for (let j = -5; j <= 5; j++) for (let i = -5; i <= 5; i++) { const k = g.idx(x + i, y + j); if (!g.inMap(x + i, y + j) || g.tiles[k] === 0 || g.tiles[k] === 4 || g.occ[k]) return false; } return true; };
    let o: [number, number] = [kx, ky], bv = 1e9;
    for (let y = isl.y0 + 6; y < isl.y1 - 6; y++) for (let x = isl.x0 + 6; x < isl.x1 - 6; x++) { const d = Math.hypot(x - kx, y - ky); if (d < bv && frei(x, y)) { bv = d; o = [x + 0.5, y + 0.5]; } }
    let id = 700000;
    const s = (type: string, owner: number, x: number, y: number) => { const u = { id: id++, type, owner, x: o[0] + x, y: o[1] + y, dir: 0, hp: 20, path: [], cd: 0 } as unknown as (typeof g.units)[number]; g.units.push(u); return u; };
    const ich = [s('musketier', 0, -1.5, -2), s('musketier', 0, -0.5, -2), s('kanonier', 0, 1, -2.5), s('reiter', 0, 2.5, -2)], feind = [s('infanterie', 1, -1, 3), s('infanterie', 1, 0.5, 3.5), s('reiter', 1, 2, 3.5)];
    bild(30, true, o);
    pruefe('Reiter, Musketier, Kanonier mit Geschütz haben ihre Modelle', ['musketier', 'kanonier', 'kanone', 'pferd', 'reiter'].every((a) => ich.some((u) => e2.kennt(a, u.id)?.bew)), JSON.stringify(e2.gezeigt));
    g.players[0].war = [1]; g.players[1].war = [0];
    const schuesse: string[] = []; let falsch = 0, takt = 0, ungleich = 0, spring = 0;
    g.ev.shot = (kind, fx, fy) => {
      if (kind !== 'muskete' && kind !== 'kanone') return;
      const m = units.muendung(fx, fy, kind)?.(), u = ich.find((q) => q.x === fx && q.y === fy)!, A = kind === 'muskete' ? 'musketier' : 'kanonier', f = e2.kennt(A, u.id)!, b = f.bew!;
      schuesse.push(kind);
      // Mündung: vor dem Schützen, in Schussrichtung, auf Höhe der Waffe
      const vor = m ? (m.x - fx) * Math.sin(u.dir) + (m.z - fy) * Math.cos(u.dir) : -1;
      if (!m || vor < 0.3 || vor > 0.8 || m.y < 0.2 + (kind === 'kanone' ? 0 : 0.1) || m.y > 0.8) { falsch++; console.log('   Mündung', kind, vor.toFixed(2), m?.y.toFixed(2)); }
      // Haltung im Bild: höchstens ein Rechenschritt neben dem Augenblick des Schusses
      if (schuesse.length > 3 && !(b.treffer > 0 && Math.abs(f.zeit - b.treffer) < 0.3)) { takt++; console.log('   Takt', kind, b.name, f.zeit.toFixed(2), b.treffer); }
    };
    let alt: [number, number, number] | null = null;
    bild(30 * 25, true, o, () => {
      for (const u of [...ich, ...feind]) u.hp = 20;
      for (const u of [ich[3], feind[2]]) { const p = e2.kennt('pferd', u.id)!, m = e2.kennt('reiter', u.id)!; if (Math.hypot(p.x - m.x, p.y - m.y, p.z - m.z) > 1e-6 || p.bew?.name !== m.bew?.name || Math.abs(p.zeit - m.zeit) > 1e-4) ungleich++; }
      const k = e2.kennt('kanone', ich[2].id)!; if (alt && Math.hypot(k.x - alt[0], k.z - alt[1]) > 0.05) spring++; alt = [k.x, k.z, k.dreh];
    });
    pruefe('Mündungsfeuer sitzt an der Mündung', schuesse.length > 12 && schuesse.includes('kanone') && falsch === 0, `${schuesse.length} Schüsse, ${falsch} daneben`);
    pruefe('Schuss im richtigen Augenblick der Bewegung', takt === 0, `${takt} daneben`);
    pruefe('Pferd und Reiter bewegen sich gleich', ungleich === 0, `${ungleich}`);
    pruefe('Geschütz springt nicht', spring === 0, `${spring}`);
    for (const u of [ich[3], ich[2]]) { units.die(u); g.units = g.units.filter((q) => q !== u); }
    bild(20, false, o); const liegt = e2.kennt('pferd', ich[3].id)?.bew?.name;
    bild(400, false, o);
    pruefe('Gefallene fallen um und verschwinden wieder', liegt === 'fallen' && !e2.kennt('pferd', ich[3].id) && !e2.kennt('kanone', ich[2].id), String(liegt));
    g.units = []; g.players[0].war = []; g.players[1].war = [];
  }

  // 6b) Karren: nie in Gebäuden, keine Sprünge, wenden statt rückwärts zu rutschen
  {
    // Betriebe rund ums Kontor mit Wegen (kürzester Weg über eigenes Land)
    const nah: Building[] = [];
    const anschliessen = (b: Building) => {
      const N = g.size, von = new Map<number, number>(), q: number[] = [], ok = (k: number) => !g.occ[k] && g.own[k] === 0 && g.tiles[k] !== 0 && g.tiles[k] !== 4 && !g.roads[k];
      for (const [x, y] of g.ring(b)) { const k = g.idx(x, y); if (g.roadLinked[k]) return true; if (ok(k)) { von.set(k, -1); q.push(k); } }
      for (let h = 0; h < q.length; h++) {
        const c = q[h], nb = [c - 1, c + 1, c - N, c + N];
        if (nb.some((k) => g.roadLinked[k] || g.occ[k] === kontor.id)) { const z: [number, number][] = []; for (let k = c; k >= 0; k = von.get(k)!) z.push([k % N, (k / N) | 0]); g.placeRoads(z); g.recompute(); return true; }
        for (const k of nb) if (!von.has(k) && ok(k)) { von.set(k, c); q.push(k); }
      }
      return false;
    };
    for (const typ of ['jagdhuette', 'schaffarm', 'holzfaeller', 'jagdhuette', 'fischer'] as const) {
      const c: [number, number, number][] = [];
      for (let y = Math.floor(ky) - 8; y < ky + 8; y++) for (let x = Math.floor(kx) - 8; x < kx + 8; x++) { const d = Math.hypot(x + 1 - kx, y + 1 - ky); if (d > 3.5 && d < 8 && g.canPlace(typ, x, y, 0).ok) c.push([x, y, d]); }
      c.sort((p, q) => p[2] - q[2]); voll();
      if (c.length && g.place(typ, c[0][0], c[0][1], 0).ok) { const b = g.buildings[g.buildings.length - 1]; if (anschliessen(b)) nah.push(b); }
    }
    g.recompute();
    let da = 0, inHaus = 0, spr = 0, begegnet = 0, durch = 0, quer = 0, dreh = 0, zurueck = 0, ladung = 0; const fort = new Map<number, { x: number; z: number; dreh: number }>();
    bild(30 * 120, true, [kx, ky], () => {
      for (const b of nah) b.stock = Math.max(b.stock, 3);
      for (const w of Object.keys(lager) as (keyof typeof lager)[]) lager[w] = 10;
      for (const c of g.carts) {
        const w = carts.wo(c.id), v = fort.get(c.id);
        if (!w) { fort.delete(c.id); continue; }
        da++;
        const sn = Math.sin(w.dreh), co = Math.cos(w.dreh);
        // ganzes Gespann: vom Zieher (vorn) bis zum Karrenende, beide Räder
        for (const [l, h] of [[0, 0.36], [0, 0], [0.16, -0.14], [-0.16, -0.14], [0.1, -0.33], [-0.1, -0.33]]) if (drin(w.x + co * l + sn * h, w.z - sn * l + co * h)) { inHaus++; break; }
        if (v) {
          const s = Math.hypot(w.x - v.x, w.z - v.z); if (s > 0.16) spr++;
          if (s > 0.004) { const a = Math.atan2(w.x - v.x, w.z - v.z) - w.dreh, d = Math.abs(a - Math.round(a / 6.28319) * 6.28319); if (d > 1.3) quer++; if (d > 2.4) zurueck++; }
          const a = w.dreh - v.dreh; if (Math.abs(a - Math.round(a / 6.28319) * 6.28319) > 0.3) dreh++;
        }
        if (['saecke', 'fass', 'kiste'].some((t) => e2.kennt('karren', c.id) && c.n > 0 && t)) ladung++;
        // Gegenverkehr: Abstand der Mitten quer zur Fahrtrichtung
        for (const o of g.carts) { const q = o.id > c.id ? carts.wo(o.id) : null; if (!q || Math.cos(q.dreh - w.dreh) > -0.95) continue; const dx = q.x - w.x, dz = q.z - w.z; if (Math.abs(dx * sn + dz * co) > 0.4 || Math.abs(dx * co - dz * sn) > 0.6) continue; begegnet++; if (Math.abs(dx * co - dz * sn) < 0.3) durch++; }
        fort.set(c.id, w);
      }
    });
    pruefe('Karren sind unterwegs', nah.length >= 1 && da > 1500 && ladung > 200, `${nah.length} Betriebe, ${da} Bilder, ${ladung} beladen`);
    pruefe('Karren und Zieher nie in Gebäuden', inHaus === 0, `${inHaus} von ${da}`);
    pruefe('Karren fahren rechts und kommen aneinander vorbei', begegnet > 10 && durch === 0, `${begegnet} Bilder mit Gegenverkehr, ${durch}-mal durcheinander`);
    pruefe('Karren springen nicht', spr === 0 && dreh === 0, `${spr} Sprünge, ${dreh} ruckartige Drehungen`);
    pruefe('Karren fahren vorwärts, nie seitlich oder rückwärts', quer <= da * 0.002 && zurueck <= da * 0.0005, `${quer} quer, ${zurueck} rückwärts`);
  }

  // 7) Jagd: Rudel, Jäger, Flucht
  {
    // Hütten, bei denen Wald zum Jagen ist, dazu ein Haus daneben
    const jh = setze('jagdhuette', 2); for (const h of jh) setze('haus', 2, h);
    const wild = new WildLeben(g, e2), jag = new JaegerLeben(g, e2, wild);
    wild.umgebung = jag.umgebung = leute.umgebung;
    const rudel: number[] = [];
    for (let y = isl.y0; y <= isl.y1; y += 5) for (let x = isl.x0; x <= isl.x1; x += 5) if (g.tiles[g.idx(x, y)] === 3 && jh.some((h) => Math.hypot(h.x - x, h.y - y) < 12)) rudel.push(g.idx(x, y));
    const tunJ = new Set<string>(), tunW = new Set<string>(), alt = new Map<string, [number, number]>(), fluchtAb = new Map<Wild, number>();
    let schuesse = 0, daneben = 0, haus = 0, ruck = 0, fern = 0, beute = 0, tiere = 0, wasser = 0;
    jag.schuss = (x, z) => { schuesse++; const j = jh.map((h) => jag.wo(h.id)!).find((q) => Math.hypot(q.x - x, q.z - z) < 0.01)!, ziel = [...wild.alle()].filter((w) => w.tun === 'tot' && w.t === 0).sort((p, q) => Math.hypot(p.x - x, p.z - z) - Math.hypot(q.x - x, q.z - z))[0]; if (ziel && Math.cos(Math.atan2(ziel.x - x, ziel.z - z) - j.blick) < 0.98) daneben++; for (const w of wild.alle()) if (w.tun === 'fliehen' && !fluchtAb.has(w)) fluchtAb.set(w, Math.hypot(w.x - x, w.z - z)); };
    let zeit = 0, a3 = 0;
    const traegt = new Map<number, boolean>();
    for (let i = 0; i < 30 * 200; i++) {
      zeit += dt; a3 += dt; while (a3 >= 0.25) { for (const h of jh) { g.linked.add(h.id); g.inReach.add(h.id); h.stock = 0; } g.tick(0.25); a3 -= 0.25; } g.alpha = a3 / 0.25;
      e2.beginn(dt, dt); wild.beginn(); jag.beginn();
      for (const k of rudel) wild.zeige(k, (k % g.size) + 0.5, ((k / g.size) | 0) + 0.5, 1);
      for (const h of jh) {
        jag.zeige(h); const w = jag.wo(h.id)!; tunJ.add(w.tun);
        const key = `j${h.id}`, v = alt.get(key);
        if (w.tun === 'heim') { alt.delete(key); traegt.set(h.id, false); continue; }
        if (w.traegt && !traegt.get(h.id)) beute++; traegt.set(h.id, w.traegt);
        if (drin(w.x, w.z)) haus++;
        if (v && Math.hypot(w.x - v[0], w.z - v[1]) > 0.05) ruck++;
        alt.set(key, [w.x, w.z]);
      }
      for (const w of wild.alle()) {
        tunW.add(w.tun); tiere++;
        const k = g.idx(Math.floor(w.x), Math.floor(w.z)); if (g.occ[k] || g.roads[k]) haus++; if (g.tiles[k] === 0) wasser++;
        const key = `w${w.key}`, v = alt.get(key); if (v && w.tun !== 'fort' && w.t > 0.1 && Math.hypot(w.x - v[0], w.z - v[1]) > 0.09) ruck++; alt.set(key, [w.x, w.z]);
      }
      wild.ende(); jag.ende(); e2.ende(kam);
    }
    for (const [w, d] of fluchtAb) { void w; fern = Math.max(fern, d); }
    pruefe('Jäger tun alles', ['heim', 'hin', 'schuss', 'holen', 'beute', 'zurueck'].every((x) => tunJ.has(x)), [...tunJ].join(', '));
    pruefe('Jäger schießen und bringen Beute heim', schuesse >= 3 && beute >= 3 && daneben === 0, `${schuesse} Schüsse, ${daneben} am Ziel vorbei, ${beute}-mal Beute in ${Math.round(zeit)} s`);
    pruefe('Wild flieht nach dem Schuss', fluchtAb.size >= 2 && tunW.has('fliehen') && tunW.has('tot') && tunW.has('aesen') && tunW.has('gehen'), `${fluchtAb.size} Tiere fliehen, ${[...tunW].join(', ')}`);
    pruefe('Jäger und Wild nie in Gebäuden oder im Wasser', haus === 0 && wasser === 0 && tiere > 1000, `${haus} / ${wasser}, ${rudel.length} Rudel`);
    pruefe('Jäger und Wild springen nicht', ruck === 0, `${ruck}`);
  }

  // 8) Fischer: rudern, Netz werfen, einholen, heim – immer auf dem Wasser
  {
    const fh = setze('fischer', 3), fi = new FischerLeben(g, e2), tun = new Set<string>(), alt = new Map<number, [number, number, number]>();
    let netze = 0, land = 0, ruck = 0, da = 0, a4 = 0, schnell = 0; fi.netz = () => netze++;
    // Wasserfläche genau wie gezeichnet (Netz aus createWater, Höhe nur an den Ecken): Darauf muss das Boot liegen
    const N = g.size, netz = new THREE.PlaneGeometry(N * 5, N * 5, 160, 160).rotateX(-Math.PI / 2), P = netz.attributes.position, I = netz.index!, masche = (N * 5) / 160;
    const tri = new THREE.Triangle(), ort = new THREE.Vector3(), quer = new THREE.Vector3(), ecke = (k: number, aus: THREE.Vector3, zt: number) => { const v = I.getX(k), x = P.getX(v) + N / 2, z = P.getZ(v) + N / 2; aus.set(x, wellenhoehe(x, z, zt), z); };
    const flaeche = (x: number, z: number, zt: number) => {
      const k0 = (Math.floor((z - N / 2 + N * 2.5) / masche) * 160 + Math.floor((x - N / 2 + N * 2.5) / masche)) * 6;
      for (const o of [0, 3]) {
        ecke(k0 + o, tri.a, zt); ecke(k0 + o + 1, tri.b, zt); ecke(k0 + o + 2, tri.c, zt);
        const nn = tri.getNormal(quer), y = tri.a.y - (nn.x * (x - tri.a.x) + nn.z * (z - tri.a.z)) / nn.y;
        if (tri.containsPoint(ort.set(x, y, z))) return y;
      }
      return NaN;
    };
    let weg = 0; for (let i = 0; i < 4000; i++) { const x = ((i * 0.6180339) % 1) * N, z = ((i * 0.7548777) % 1) * N, y = flaeche(x, z, i * 0.13); if (!Number.isNaN(y)) weg = Math.max(weg, Math.abs(y - wasserstand(N, x, z, i * 0.13))); }
    pruefe('Wasserstand = gezeichnete Wasserfläche', weg < 1e-4, `höchstens ${weg.toExponential(1)} Felder daneben`);
    let uhr = 0, randMin = 9, linie = 0; const v3 = new THREE.Vector3();
    fi.wellen = (x, z) => wellenhoehe(x, z, uhr); fi.wasserstand = (x, z) => wasserstand(N, x, z, uhr);
    for (let i = 0; i < 30 * 200; i++) {
      a4 += dt; while (a4 >= 0.25) { for (const h of fh) { g.linked.add(h.id); g.inReach.add(h.id); h.stock = 0; } g.tick(0.25); a4 -= 0.25; } g.alpha = a4 / 0.25;
      uhr += dt; e2.beginn(dt, dt); fi.beginn();
      for (const h of fh) {
        fi.zeige(h); const w = fi.wo(h.id); if (!w) continue;
        da++; tun.add(w.tun);
        // Bug, Heck und beide Seiten auf dem Wasser
        for (const [l, v] of [[0, 0.55], [0, -0.55], [0.22, 0], [-0.22, 0]]) if (!fi.wasser(w.x + Math.cos(w.dir) * l + Math.sin(w.dir) * v, w.z - Math.sin(w.dir) * l + Math.cos(w.dir) * v, 0)) { land++; break; }
        const v = alt.get(h.id); if (v) { const s = Math.hypot(w.x - v[0], w.z - v[1]); if (s > 0.03) ruck++; schnell = Math.max(schnell, s / dt); if (Math.abs(w.dir - v[2]) > 0.05) ruck++; }
        alt.set(h.id, [w.x, w.z, w.dir]);
      }
      if (i % 5 === 0) for (const bo of fi.gezeigt) {
        // Bootsrand (0,25 über dem Kiel) ringsum und die Wasserlinie in der Mitte
        for (const [l, h] of [[0.42, 0], [-0.42, 0], [0.27, -1.2], [-0.27, -1.2], [0.27, 0.6], [-0.27, 0.6], [0, 1.2]]) { bo.stelle([l, 0.25, h], v3); randMin = Math.min(randMin, v3.y - flaeche(v3.x, v3.z, uhr)); }
        bo.stelle([0, bo.art.meta.wasserlinie!, 0], v3); linie = Math.max(linie, Math.abs(v3.y - flaeche(v3.x, v3.z, uhr)));
      }
      fi.ende(); e2.ende(kam);
    }
    pruefe('Fischer rudern hinaus, fischen und kommen heim', fh.length >= 1 && da > 3000 && ['raus', 'fischen', 'heim', 'warten'].every((x) => tun.has(x)) && netze >= 4, `${fh.length} Hütten, ${[...tun].join(', ')}, ${netze} Netze`);
    pruefe('Im Fischerboot steht nie Wasser, und es schwebt nie', randMin > 0.01 && linie < 0.002, `Bootsrand mindestens ${(randMin * 100).toFixed(1)} Hundertstel über dem Wasser, Wasserlinie höchstens ${(linie * 100).toFixed(2)} Hundertstel daneben`);
    pruefe('Fischerboot bleibt auf dem Wasser', land === 0, `${land} von ${da}`);
    pruefe('Fischerboot fährt ruhig', ruck === 0, `${ruck}, höchstens ${schnell.toFixed(2)} Felder/s`);
  }
  // 9) Weidetiere benachbarter Höfe und Wild: nie ineinander, trotzdem munter
  {
    const { g: w, isl: wi } = neueWelt(20261031), hoefe: [Building, string][] = [];
    for (const [typ, x, y] of [['schaffarm', 152, 75], ['schaffarm', 156, 78], ['schweinezucht', 156, 74], ['schaffarm', 148, 78]] as const) if (w.canPlace(typ, x, y, 0).ok && w.place(typ, x, y, 0).ok) hoefe.push([w.buildings[w.buildings.length - 1], typ === 'schaffarm' ? 'schaf' : 'schwein']);
    pruefe('Höfe stehen dicht beieinander', hoefe.length >= 3, `${hoefe.length} auf Insel ${wi.id}`);
    const eb = new FigurenEbene(), karte = new Tierplatz(), we = new WeideLeben(w, eb, 6, karte), wl = new WildLeben(w, eb, karte);
    eb.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }]))); eb.lade = async (id) => ersatz(metas.get(id)!);
    eb.vorladen(['schaf', 'schwein', 'hirsch', 'hirschkuh']); await new Promise((r) => setTimeout(r, 40));
    // Rudel am Rand und (zum Härten) mitten zwischen den Höfen
    const rudel: [number, number][] = [[154.5, 77.5], [151, 79.5], [159.5, 76.5], [150, 73]];
    const halb: Record<string, number> = { schaf: 0.15, schwein: 0.16, hirsch: 0.18, hirschkuh: 0.16 }, dick: Record<string, number> = { schaf: 0.085, schwein: 0.08, hirsch: 0.06, hirschkuh: 0.055 };
    let bilder = 0, mit = 0, laengste = 0, sprung = 0, seit = 0, abbruch = 0; const dauer = new Map<string, number>(), alt = new Map<string, { x: number; z: number; still: number; max: number; weg: number; lauf: number }>(), schritt = 1 / 30;
    const messen = (sek: number, schrecken: boolean) => {
      for (let i = 0; i < sek * 30; i++) {
        if (i % 15 === 0) w.buildVersion++; // die Gegner bauen anderswo: Davon darf niemand stehen bleiben
        eb.beginn(schritt, schritt); we.beginn(); wl.beginn();
        for (const [b, art] of hoefe) we.zeige(b, art);
        rudel.forEach(([x, z], k) => wl.zeige(k + 1, x, z, 1));
        if (schrecken && i % 240 === 100) wl.schreck(rudel[(i / 240 | 0) % 4][0], rudel[(i / 240 | 0) % 4][1], 4);
        we.ende(); wl.ende(); eb.ende(kam); bilder++;
        const l: { id: string; a: string; x: number; z: number; s: number; c: number; ruht: boolean }[] = [];
        for (const a of Object.keys(halb)) for (const [k, f] of eb.art(a)!.figuren) l.push({ id: a + k, a, x: f.x, z: f.z, s: Math.sin(f.dreh), c: Math.cos(f.dreh), ruht: /ruhen|liegen|hinlegen|aufstehen/.test(f.bew?.name ?? '') });
        let da = false;
        for (let p = 0; p < l.length; p++) for (let q = 0; q < p; q++) {
          const A = l[p], B = l[q]; if (Math.hypot(A.x - B.x, A.z - B.z) > 0.6) continue;
          let d = 9; for (let u = -1; u <= 1; u += 0.25) for (let v = -1; v <= 1; v += 0.25) d = Math.min(d, Math.hypot(A.x + A.s * u * halb[A.a] - B.x - B.s * v * halb[B.a], A.z + A.c * u * halb[A.a] - B.z - B.c * v * halb[B.a]));
          const n = A.id + '/' + B.id; if (d < (dick[A.a] + dick[B.a]) * 0.7) { da = true; const D = (dauer.get(n) ?? 0) + schritt; dauer.set(n, D); laengste = Math.max(laengste, D); } else dauer.delete(n);
        }
        if (da) mit++;
        for (const t of l) {
          const v = alt.get(t.id); if (!v) { alt.set(t.id, { x: t.x, z: t.z, still: 0, max: 0, weg: 0, lauf: 0 }); continue; }
          const dx = t.x - v.x, dz = t.z - v.z, s = Math.hypot(dx, dz), wild = t.a[0] === 'h';
          if (s > (wild ? 0.075 : 0.015)) sprung++;
          if (!wild && s > 0.002 && Math.abs(dx * t.c - dz * t.s) / s > 0.5) seit++;
          v.weg += s; if (s > 1e-5) { v.lauf++; v.still = 0; } else { if (!wild && v.lauf && v.lauf < 12) abbruch++; v.lauf = 0; v.still = t.ruht ? 0 : v.still + schritt; v.max = Math.max(v.max, v.still); } v.x = t.x; v.z = t.z;
        }
      }
    };
    messen(180, false);
    const vieh = [...alt].filter(([id]) => /^sch/.test(id)).map(([, v]) => v);
    pruefe('Tiere benachbarter Höfe und Wild nie ineinander', mit === 0, `${mit} von ${bilder} Bildern, längstens ${laengste.toFixed(1)} s, ${alt.size} Tiere`);
    pruefe('Weidetiere ziehen umher, keines sitzt fest', vieh.length >= 15 && vieh.filter((v) => v.weg > 0.5).length >= vieh.length * 0.85 && vieh.every((v) => v.max < 170), `${vieh.length} Tiere, im Mittel ${(vieh.reduce((a, v) => a + v.weg, 0) / vieh.length).toFixed(1)} Felder, längster Halt ${Math.max(...vieh.map((v) => v.max)).toFixed(0)} s`);
    pruefe('Weidetiere zucken, springen und rutschen nicht', sprung === 0 && seit === 0 && abbruch === 0, `${sprung} Sprünge, ${seit} seitlich, ${abbruch} abgebrochene Schritte`);
    bilder = mit = laengste = sprung = 0; dauer.clear(); messen(60, true);
    pruefe('auch auf der Flucht läuft kein Reh durch die Herde', mit <= bilder * 0.01 && laengste < 1, `${mit} von ${bilder} Bildern, längstens ${laengste.toFixed(1)} s`);
  }

  // 9b) Jäger und Holzfäller zwischen den Tieren: Sie gehen um Schweine, Schafe und Rehe herum und stehen nie darin
  for (const [seed, bau, tempo] of [
    [777, [['schweinezucht', 316, 49], ['holzfaeller', 314, 47], ['jagdhuette', 314, 49], ['schaffarm', 319, 47]], 1],
    [31, [['schaffarm', 243, 34], ['schweinezucht', 246, 35], ['jagdhuette', 0, 0], ['holzfaeller', 0, 0], ['schweinezucht', 0, 0]], 2],
  ] as const) {
    const { g: w, voll: v } = neueWelt(seed), hoefe: [Building, string][] = [], jh: Building[] = [], hh: Building[] = [];
    for (const [typ, x0, y0] of bau) {
      let o: [number, number] | null = w.canPlace(typ, x0, y0, 0).ok ? [x0, y0] : null;
      if (!o) { const [mx, my] = w.center(hoefe[0][0]); let bv = 12; for (let y = Math.floor(my) - 9; y < my + 9; y++) for (let x = Math.floor(mx) - 9; x < mx + 9; x++) { const d = Math.hypot(x + 1 - mx, y + 1 - my); if (d < bv && w.canPlace(typ, x, y, 0).ok) { bv = d; o = [x, y]; } } }
      v(); if (!o || !w.place(typ, o[0], o[1], 0).ok) continue;
      const b = w.buildings[w.buildings.length - 1]; if (typ === 'jagdhuette') jh.push(b); else if (typ === 'holzfaeller') hh.push(b); else hoefe.push([b, typ === 'schaffarm' ? 'schaf' : 'schwein']);
    }
    const eb = new FigurenEbene(); eb.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }]))); eb.lade = async (id) => ersatz(metas.get(id)!);
    eb.vorladen(['schaf', 'schwein', 'hirsch', 'hirschkuh', 'jaeger', 'arbeiter']); await new Promise((r) => setTimeout(r, 40));
    const karte = new Tierplatz(), we = new WeideLeben(w, eb, 6, karte), wl = new WildLeben(w, eb, karte), ja = new JaegerLeben(w, eb, wl), ar = new ArbeiterLeben(w, eb, karte);
    const st = new Map<number, { x: number; z: number }[]>();
    we.umgebung = wl.umgebung = ja.umgebung = ar.umgebung = { front: () => 0, kamera: () => Math.PI / 4, staemme: (k) => { if (w.tiles[k] !== 3 || w.trees[k] < 0.3) return []; let l = st.get(k); if (!l) st.set(k, (l = [{ x: (k % w.size) + 0.35 + ((k * 7) % 10) / 33, z: ((k / w.size) | 0) + 0.35 + ((k * 3) % 10) / 33 }])); return l; } };
    // Rudel dicht an der Hütte, damit der Jäger durch die Herden muss
    const [mx, my] = w.center(jh[0]), rudel: [number, number][] = []; for (const [x, y] of [[-5, 0], [5, 1], [0, 5], [1, -5], [4, 5]]) if (wl.frei(mx + x, my + y, 0, 0.3)) rudel.push([mx + x, my + y]);
    const UM: Record<string, [number, number, number]> = { schaf: [0.087, 0.14, 0.075], schwein: [0.11, 0.155, 0.085], hirsch: [0.14, 0.235, 0.068], hirschkuh: [0.13, 0.215, 0.063] };
    let drinSteht = 0, tiefste = 0, da = 0, beute = 0, warten = 0, haus = 0, ruck = 0, plaene = 0, a6 = 0, wer = ''; const trug = new Map<number, boolean>(), vor = new Map<string, [number, number]>();
    const roh = we as unknown as { plane: (...q: unknown[]) => unknown }, plane = roh.plane.bind(we); const zaehlt = new Map<unknown, number>(); roh.plane = (...q) => { zaehlt.set(q[1], (zaehlt.get(q[1]) ?? 0) + 1); return plane(...q); };
    for (let i = 0; i < 30 * 300; i++) {
      a6 += dt * tempo; while (a6 >= 0.25) { for (const h of [...jh, ...hh]) { w.linked.add(h.id); w.inReach.add(h.id); h.stock = 0; } w.tick(0.25); a6 -= 0.25; } w.alpha = a6 / 0.25;
      eb.beginn(dt * tempo, dt); we.beginn(); wl.beginn(); ja.beginn(); ar.beginn(); zaehlt.clear();
      rudel.forEach(([x, z], k) => wl.zeige(k + 1, x, z, 1));
      for (const [b, art] of hoefe) we.zeige(b, art);
      plaene = Math.max(plaene, ...zaehlt.values());
      for (const h of jh) ja.zeige(h); for (const h of hh) ar.zeige(h, 'arbeiter');
      we.ende(); wl.ende(); ja.ende(); ar.ende(); eb.ende(kam);
      const leut = [...jh.map((h) => ({ n: `j${h.id}`, ...ja.wo(h.id)! })), ...hh.flatMap((h) => ar.wo(h.id).map((q, j) => ({ n: `a${h.id}-${j}`, ...q })))];
      for (const m of leut) {
        if (m.tun === 'heim') { vor.delete(m.n); continue; }
        da++; warten = Math.max(warten, m.wartet);
        const k = w.occ[w.idx(Math.floor(m.x), Math.floor(m.z))]; if (k && !BUILDINGS[w.byId.get(k)!.type].gate) haus++;
        const o = vor.get(m.n); if (o && Math.hypot(m.x - o[0], m.z - o[1]) > 0.06 * tempo) ruck++; vor.set(m.n, [m.x, m.z]);
        for (const [art, [h, v2, d]] of Object.entries(UM)) for (const f of eb.art(art)!.figuren.values()) {
          if (f.bew?.name === 'fallen') continue;
          const q = Math.max(-h, Math.min(v2, (m.x - f.x) * Math.sin(f.dreh) + (m.z - f.z) * Math.cos(f.dreh))), t = d + 0.06 - Math.hypot(m.x - f.x - Math.sin(f.dreh) * q, m.z - f.z - Math.cos(f.dreh) * q);
          if (t > 0.01) { drinSteht++; if (t > tiefste) { tiefste = t; wer = `${m.n} ${m.tun} in ${art}`; } }
        }
      }
      for (const h of jh) { const t = ja.wo(h.id)!.traegt; if (t && !trug.get(h.id)) beute++; trug.set(h.id, t); }
    }
    pruefe(`Hof ${seed}: Jäger und Holzfäller stehen nie in Tieren`, da > 6000 && drinSteht === 0, `${drinSteht} von ${da} Bildern, bis ${tiefste.toFixed(2)} Felder tief ${wer}`);
    pruefe(`Hof ${seed}: Der Jäger kommt trotzdem durch und bringt Beute heim`, beute >= 4 && warten < 12, `${beute}-mal Beute, längstes Warten ${warten.toFixed(1)} s`);
    pruefe(`Hof ${seed}: niemand springt oder läuft durch ein Haus`, haus === 0 && ruck === 0, `${haus} im Haus, ${ruck} Sprünge`);
    pruefe(`Hof ${seed}: Tiere planen ihre Wege verteilt, kein Bild stockt`, plaene > 0 && plaene <= 2, `höchstens ${plaene} je Tier und Bild`);
  }

  // 9c) Höfe im Wald oder zwischen Häusern: Auch ohne Gras direkt am Hof sind Tiere zu sehen, solange er von einer Weide lebt
  for (const seed of [4242, 777, 31]) {
    const { g: w, isl: wi, voll: v } = neueWelt(seed), eb = new FigurenEbene(), k = w.kontor(0, wi.id)!, orte: [number, number, string, number][] = [];
    eb.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }]))); eb.lade = async (id) => ersatz(metas.get(id)!); eb.vorladen(['schaf', 'schwein']); await new Promise((r) => setTimeout(r, 30));
    for (const typ of ['schaffarm', 'schweinezucht'] as const) for (let y = wi.y0; y <= wi.y1; y++) for (let x = wi.x0; x <= wi.x1; x++) if (w.canPlace(typ, x, y, 0).ok) orte.push([x, y, typ, w.siteEfficiency(typ, x, y) - Math.hypot(x - k.x, y - k.y) * 0.002]);
    // die waldigsten zuerst
    const wald = (x: number, y: number) => w.ring({ type: 'schaffarm', x, y }).filter(([a, b]) => w.inMap(a, b) && w.tiles[w.idx(a, b)] === 3).length;
    orte.sort((p, q) => wald(q[0], q[1]) - wald(p[0], p[1]) || q[3] - p[3]);
    const hoefe: Building[] = []; for (const [x, y, typ] of orte) { if (hoefe.length >= 8) break; if (hoefe.some((b) => Math.hypot(b.x - x, b.y - y) < 6)) continue; v(); if (w.place(typ as 'schaffarm', x, y, 0).ok) hoefe.push(w.buildings[w.buildings.length - 1]); }
    const we = new WeideLeben(w, eb); let leer = 0, soll = 0, falsch = 0; const zahl: string[] = [];
    for (let i = 0; i < 600; i++) { eb.beginn(0.1, 0.1); we.beginn(); for (const b of hoefe) we.zeige(b, b.type === 'schaffarm' ? 'schaf' : 'schwein'); we.ende(); eb.ende(kam); for (const b of hoefe) for (const t of we.tiere(b.id)) { const q = w.idx(Math.floor(t.x), Math.floor(t.z)); if (w.occ[q] || w.roads[q] || w.tiles[q] === 0 || w.tiles[q] === 4) falsch++; } }
    for (const b of hoefe) { const eff = w.siteEfficiency(b.type, b.x, b.y), n = we.tiere(b.id).length; zahl.push(`${Math.round(eff * 100)} %: ${n}`); if (eff >= 0.1) { soll++; if (n < 2) leer++; } }
    pruefe(`Waldhöfe ${seed}: Jeder Hof mit Weide zeigt Tiere`, soll >= 3 && leer === 0 && falsch === 0, `${leer} von ${soll} leer (${zahl.join(', ')})`);
  }

  type Weg = { tun: string; x: number; z: number; blick: number; laenge: number; s: number };
  // 9d) Niemand sperrt sich gegenseitig fest: Jagdhütte und Holzfäller zwischen Höfen, in Lagen, in denen früher einer bis zu
  // 344 s vor einem Schwein stand. Dazu wird ständig irgendwo gebaut: Davon springt kein Tier an eine andere Stelle.
  for (const [seed, dicht, tempo, sek] of [[202, true, 1, 400], [304, false, 1, 400], [304, false, 4, 400], [206, true, 4, 200], [201, true, 4, 200]] as const) for (const lauf of [0, 1]) {
    const { g: w, isl: wi, voll: v } = neueWelt(seed), k = w.kontor(0, wi.id)!, jh: Building[] = [], hh: Building[] = [], hoefe: [Building, string][] = [];
    const wald = (x: number, y: number) => { let n = 0; for (let j = -4; j <= 5; j++) for (let i = -4; i <= 5; i++) if (w.inMap(x + i, y + j) && w.tiles[w.idx(x + i, y + j)] === 3) n++; return n; };
    let a: [number, number] = [0, 0], bv = -1e9;
    for (let y = wi.y0; y <= wi.y1; y++) for (let x = wi.x0; x <= wi.x1; x++) if (w.canPlace('jagdhuette', x, y, 0).ok) { const n = wald(x, y), q = w.siteEfficiency('jagdhuette', x, y) + (n > 15 && n < 45 ? 2 : 0) - Math.hypot(x - k.x, y - k.y) * 0.004; if (q > bv) { bv = q; a = [x, y]; } }
    for (const typ of ['jagdhuette', ...(dicht ? ['schaffarm', 'schweinezucht', 'schaffarm', 'holzfaeller', 'schweinezucht'] : ['schweinezucht', 'holzfaeller', 'schaffarm'])] as ('jagdhuette' | 'schaffarm' | 'schweinezucht' | 'holzfaeller')[]) {
      let o: [number, number] | null = null, b1 = 1e9; v();
      for (let y = a[1] - 8; y <= a[1] + 8; y++) for (let x = a[0] - 8; x <= a[0] + 8; x++) if (w.canPlace(typ, x, y, 0).ok) { const c = Math.max(Math.abs(x - a[0]), Math.abs(y - a[1])), q = dicht || typ === 'jagdhuette' ? c : Math.abs(c - 4); if (q < b1) { b1 = q; o = [x, y]; } }
      if (!o || !w.place(typ, o[0], o[1], 0).ok) continue;
      const b = w.buildings[w.buildings.length - 1]; if (typ === 'jagdhuette') jh.push(b); else if (typ === 'holzfaeller') hh.push(b); else hoefe.push([b, typ === 'schaffarm' ? 'schaf' : 'schwein']);
    }
    const eb = new FigurenEbene(); eb.boden = () => 0.3; eb.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }]))); eb.lade = async (id) => ersatz(metas.get(id)!);
    eb.vorladen(['schaf', 'schwein', 'hirsch', 'hirschkuh', 'jaeger', 'arbeiter']); await new Promise((r) => setTimeout(r, 40));
    const karte = new Tierplatz(), we = new WeideLeben(w, eb, 6, karte), wl = new WildLeben(w, eb, karte), ja = new JaegerLeben(w, eb, wl), ar = new ArbeiterLeben(w, eb, karte), st = new Map<number, { x: number; z: number }[]>(), N = w.size;
    // dicht bewachsen: meist zwei Stämme je Waldfeld, einzelne Bäume auf den Wiesen
    we.umgebung = wl.umgebung = ja.umgebung = ar.umgebung = { front: () => 0, kamera: () => Math.PI / 4, staemme: (q) => {
      const auf = w.tiles[q] === 1 && ((q * 2654435761) >>> 0) % 13 === 0;
      if (!auf && (w.tiles[q] !== 3 || w.trees[q] < 0.3)) return [];
      let l = st.get(q); if (!l) st.set(q, (l = auf ? [{ x: (q % N) + 0.3 + (q % 5) / 12, z: ((q / N) | 0) + 0.3 + (q % 7) / 16 }] : [{ x: (q % N) + 0.35 + ((q * 7) % 10) / 33, z: ((q / N) | 0) + 0.35 + ((q * 3) % 10) / 33 }, ...(q % 3 ? [{ x: (q % N) + 0.75, z: ((q / N) | 0) + 0.8 - ((q * 3) % 10) / 33 }] : [])])); return l; } };
    const [mx, my] = w.center(jh[0]), rudel: [number, number, number][] = [];
    for (let y = 0; y < N - 1; y += 7) for (let x = 0; x < N - 1; x += 7) if (w.tiles[w.idx(x, y)] === 3 && Math.hypot(x - mx, y - my) < 13) rudel.push([x + 0.5, y + 0.5, w.idx(x, y)]);
    const UM: Record<string, [number, number, number]> = { schaf: [0.087, 0.14, 0.075], schwein: [0.11, 0.155, 0.085], hirsch: [0.14, 0.235, 0.068], hirschkuh: [0.13, 0.215, 0.063] };
    let frisch = -99, warten = 0, steht = 0, gestellt = 0, drinSteht = 0, versetzt = 0, gebaut = 0, da = 0, a7 = 0, bau = 0; const alt = new Map<string, { x: number; z: number; seit: number }>(), tier = new Map<object, [number, number]>();
    for (let i = 0; i < 30 * sek; i++) {
      a7 += dt * tempo; while (a7 >= 0.25) { for (const h of [...jh, ...hh]) { w.linked.add(h.id); w.inReach.add(h.id); h.stock = 0; } w.tick(0.25); a7 -= 0.25; } w.alpha = a7 / 0.25;
      if (i % 90 === 0) w.buildVersion++;
      // zum Härten: alle 20 s stehen drei Tiere quer und dicht an dicht um einen herum, der gerade unterwegs ist
      const opfer = i % 600 === 599 ? [...(ja as unknown as { leute: Map<number, Weg> }).leute.values(), ...[...(ar as unknown as { leute: Map<number, { liste: Weg[] }> }).leute.values()].flatMap((l) => l.liste)].find((m) => /hin|holen|zurueck/.test(m.tun) && m.laenge - m.s > 1) : undefined;
      if (opfer) hoefe.flatMap(([b]) => we.tiere(b.id).map((t) => [t, b.id] as const)).sort(([p], [q]) => Math.hypot(p.x - opfer.x, p.z - opfer.z) - Math.hypot(q.x - opfer.x, q.z - opfer.z)).slice(0, 3).forEach(([t, hof], j) => {
        // nur an Stellen, an denen es selbst Platz hat: auf seiner Weide, nicht im Mann, nicht in einem anderen Tier
        const felder = (we as unknown as { herden: Map<number, { felder: Set<number> }> }).herden.get(hof)!.felder;
        for (const rd of [0.2, 0.23, 0.26, 0.3]) for (const rr of [0, 0.3, -0.3, 0.6, -0.6]) {
          const r = opfer.blick + [0, 2.1, -2.1][j] + rr, x = opfer.x + Math.sin(r) * rd, z = opfer.z + Math.cos(r) * rd, dir = r + Math.PI / 2;
          if (!wl.frei(x, z, 0.32, 0.16) || !felder.has(w.idx(Math.floor(x), Math.floor(z))) || luft(t.umriss, x, z, dir, MENSCH, opfer.x, opfer.z, 0) < 0.03 || karte.nachbarn(t, x, z, 1, []).some((o) => karte.zu(t.umriss, x, z, dir, o) < 0.04)) continue;
          t.x = x; t.z = z; t.dir = dir; t.tun = 'stehen'; t.t = 0; t.dauer = 9; t.bahn = null; t.sucht = 0; karte.setze(t); tier.delete(t); gestellt++; frisch = i; return;
        }
      });
      if (w.buildVersion !== bau) { bau = w.buildVersion; gebaut++; }
      eb.beginn(dt * tempo, dt); we.beginn(); wl.beginn(); ja.beginn(); ar.beginn();
      for (const [x, z, q] of rudel) wl.zeige(q, x, z, w.wild[q]);
      for (const [b, art] of hoefe) { we.zeige(b, art); if (i === 0) for (const t of we.tiere(b.id)) t.dauer += lauf * 1.7; }
      for (const h of jh) ja.zeige(h); for (const h of hh) ar.zeige(h, 'arbeiter');
      we.ende(); wl.ende(); ja.ende(); ar.ende(); eb.ende(kam);
      for (const [b] of hoefe) for (const t of we.tiere(b.id)) { const o = tier.get(t); if (o && Math.hypot(t.x - o[0], t.z - o[1]) > 0.05) versetzt++; tier.set(t, [t.x, t.z]); }
      for (const m of [...jh.map((h) => ({ n: `j${h.id}`, ...ja.wo(h.id)! })), ...hh.flatMap((h) => ar.wo(h.id).map((q, j) => ({ n: `a${h.id}-${j}`, ...q })))]) {
        if (!/hin|holen|zurueck/.test(m.tun)) { alt.delete(m.n); continue; }
        da++; warten = Math.max(warten, m.wartet / tempo);
        // unabhängig davon, was er selbst zählt: Wie lange bleibt er auf einem Fleck (0,3 Felder)?
        const o = alt.get(m.n); if (!o || Math.hypot(m.x - o.x, m.z - o.z) > 0.3) alt.set(m.n, { x: m.x, z: m.z, seit: i }); else steht = Math.max(steht, (i - o.seit) / 30);
        for (const [art, [h, v2, d]] of Object.entries(UM)) for (const f of eb.art(art)!.figuren.values()) {
          if (f.bew?.name === 'fallen' || i - frisch < 15) continue; // (ein eben hingestelltes Tier dreht sich im Bild noch in seine Lage)
          const q = Math.max(-h, Math.min(v2, (m.x - f.x) * Math.sin(f.dreh) + (m.z - f.z) * Math.cos(f.dreh)));
          if (d + 0.06 - Math.hypot(m.x - f.x - Math.sin(f.dreh) * q, m.z - f.z - Math.cos(f.dreh) * q) > 0.01) drinSteht++;
        }
      }
    }
    pruefe(`Enge ${seed}/${lauf}, Tempo ${tempo}x: Niemand bleibt vor einem Tier hängen`, da > 300 && steht < 12 && warten < 12, `längstens ${steht.toFixed(1)} s auf einem Fleck, ${warten.toFixed(1)} s am Stück gewartet, ${da} Bilder unterwegs, ${gestellt} Tiere in den Weg gestellt`);
    pruefe(`Enge ${seed}/${lauf}, Tempo ${tempo}x: Niemand steht in einem Tier, kein Tier springt, wenn anderswo gebaut wird`, drinSteht < 6 && versetzt === 0, `${drinSteht} Bilder im Tier, ${versetzt} Tiere versetzt bei ${gebaut} Bauten`);
  }

  // 9e) Am Strand: Kein Tier steht im Wasser oder im Wellensaum
  {
    const { g: w, voll: v } = neueWelt(301), hoefe: Building[] = [], eb = new FigurenEbene(), land = new Terrain(w);
    // die echten Höhen aus dem Spiel: Der Strand fällt zum Wasser hin ab, die höchsten Wellen reichen bis 0,1
    eb.boden = (x, z) => Math.max(0.03, land.heightAt(x, z));
    eb.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }]))); eb.lade = async (id) => ersatz(metas.get(id)!); eb.vorladen(['schaf', 'schwein']); await new Promise((r) => setTimeout(r, 30));
    for (const [typ, x, y] of [['schweinezucht', 128, 230], ['schaffarm', 120, 232]] as const) { v(); if (w.place(typ, x, y, 0).ok) hoefe.push(w.buildings[w.buildings.length - 1]); }
    const we = new WeideLeben(w, eb); let tief = 9, zahl = 0, sand = 0;
    for (let i = 0; i < 3000; i++) { eb.beginn(0.1, 0.1); we.beginn(); for (const b of hoefe) we.zeige(b, b.type === 'schaffarm' ? 'schaf' : 'schwein'); we.ende(); eb.ende(kam); for (const b of hoefe) for (const t of we.tiere(b.id)) { zahl++; if (w.tiles[w.idx(Math.floor(t.x), Math.floor(t.z))] === 1) sand++; tief = Math.min(tief, eb.boden(t.x, t.z)); } }
    pruefe('Kein Tier steht im Wassersaum', hoefe.length > 0 && zahl > 0 && tief >= 0.12, `${zahl} Lagen, ${sand} davon am Strand, niedrigster Boden ${tief.toFixed(2)}`);
  }

  // 9f) Der Jäger holt sein Reh: Es bleibt liegen, bis er da ist; ist es doch weg, geht er heim statt davor zu warten
  {
    const { g: w, voll: v } = neueWelt(777), eb = new FigurenEbene(); eb.boden = () => 0.3; eb.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }]))); eb.lade = async (id) => ersatz(metas.get(id)!);
    eb.vorladen(['hirsch', 'hirschkuh', 'jaeger']); await new Promise((r) => setTimeout(r, 40)); v(); w.place('jagdhuette', 314, 49, 0);
    const h = w.buildings[w.buildings.length - 1], wl = new WildLeben(w, eb), ja = new JaegerLeben(w, eb, wl), [mx, my] = w.center(h); let a8 = 0, geholt = 0, weg = 0, heim = 0, warte = 0;
    for (let i = 0; i < 30 * 240 && !heim; i++) {
      a8 += dt; while (a8 >= 0.25) { w.linked.add(h.id); w.inReach.add(h.id); h.stock = 0; w.tick(0.25); a8 -= 0.25; }
      eb.beginn(dt, dt); wl.beginn(); ja.beginn(); [[-5, 0], [5, 1], [0, 5], [1, -5]].forEach(([x, z], k) => { if (wl.frei(mx + x, my + z, 0, 0.3)) wl.zeige(k + 1, mx + x, my + z, 1); }); ja.zeige(h); wl.ende(); ja.ende(); eb.ende(kam);
      const j = ja.wo(h.id)!; if (j.tun === 'holen' && j.ziel && !weg) { geholt++; if (geholt === 1) j.ziel.t = 45; if (geholt === 3) { if (j.ziel.tun !== 'tot') warte = 99; j.ziel.tun = 'fort'; weg = i; } }
      if (weg && i > weg && (j.tun === 'zurueck' || j.tun === 'heim')) { heim = i; warte += (i - weg) / 30; }
    }
    pruefe('Ist das erlegte Reh weg, geht der Jäger gleich heim', weg > 0 && heim > 0 && warte < 0.2, `nach ${warte.toFixed(2)} s`);
  }

  // 10) dichte Stadt: Karren halten Abstand, lassen einander vor und ragen beim Wenden in kein Haus (auch im Zeitraffer)
  // raster = andere Straßennetze, in denen früher zwei Karren sekundenlang tief ineinander standen, wenn einer umkehrte oder abbog
  for (const [seed, tempo, raster] of [[99, 1, 0], [777, 1, 0], [99, 4, 0], [31, 2, 0], [3, 1, 5], [12, 4, 4], [14, 4, 6], [31, 2, 4]] as const) {
    const { g: w, isl: wi, voll: v } = neueWelt(seed), [mx, my] = w.center(w.kontor(0, wi.id)!), zellen: [number, number][] = [];
    for (let y = wi.y0; y < wi.y1; y++) for (let x = wi.x0; x < wi.x1; x++) if (Math.hypot(x - mx, y - my) < 24 && (raster ? x % raster === 0 || (y + 1) % (raster + 1) === 0 : x % 5 === 0 || y % 5 === 0)) zellen.push([x, y]);
    v(); w.placeRoads(zellen); w.recompute();
    for (let r = 0; r < 3; r++) for (const typ of ['holzfaeller', 'schaffarm', 'jagdhuette', 'weberei', 'haus', 'haus', 'haus', 'holzfaeller', 'markt', 'schweinezucht', 'fleischerei', 'haus', 'haus'] as const) {
      w.unlocked.add(typ); let best: [number, number] | null = null, bv = 24;
      for (let y = wi.y0; y <= wi.y1; y++) for (let x = wi.x0; x <= wi.x1; x++) { const d = Math.hypot(x - mx, y - my); if (d < bv && w.canPlace(typ, x, y, 0).ok && w.ring({ type: typ, x, y }).some(([a, b]) => w.inMap(a, b) && w.roadLinked[w.idx(a, b)])) { bv = d; best = [x, y]; } }
      v(); if (best) w.place(typ, best[0], best[1], 0);
    }
    w.recompute();
    const eb = new FigurenEbene(); eb.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }]))); eb.lade = async (id) => ersatz(metas.get(id)!); eb.vorladen(['karren', 'karrenzieher']); await new Promise((r) => setTimeout(r, 30));
    const kl = new CartLayer(w, () => 0.2, eb), teile = [[-0.337, 0.06, 0.164], [0.06, 0.39, 0.105]]; type Lage = { x: number; z: number; dreh: number };
    const kasten = (o: Lage, [a, b, h]: number[]) => ({ x: o.x + Math.sin(o.dreh) * (a + b) / 2, z: o.z + Math.cos(o.dreh) * (a + b) / 2, s: Math.sin(o.dreh), c: Math.cos(o.dreh), l: (b - a) / 2, w: h });
    const tief = (A: ReturnType<typeof kasten>, B: ReturnType<typeof kasten>) => Math.min(...[[A.s, A.c], [A.c, -A.s], [B.s, B.c], [B.c, -B.s]].map(([x, z]) => { const r = (K: typeof A) => K.l * Math.abs(K.s * x + K.c * z) + K.w * Math.abs(K.c * x - K.s * z); return r(A) + r(B) - Math.abs((B.x - A.x) * x + (B.z - A.z) * z); }));
    let da = 0, stecken = 0, tiefste = 0, ganz = 0, haus = 0, spr = 0, a5 = 0, fuhren = 0; const vor = new Map<number, Lage>();
    for (let i = 0; i < 30 * 150; i++) {
      a5 += dt * tempo; while (a5 >= 0.25) { for (const b of w.buildings) if (b.owner === 0 && BUILDINGS[b.type].prod) b.stock = Math.max(b.stock ?? 0, 4); v(20); w.tick(0.25); a5 -= 0.25; } w.alpha = a5 / 0.25;
      eb.beginn(dt * tempo, dt); kl.update(i * dt); eb.ende(kam);
      const l: Lage[] = [];
      for (const c of w.carts) {
        const o = kl.wo(c.id), alt = vor.get(c.id); if (!o) { vor.delete(c.id); continue; }
        if (!alt) fuhren++; else if (Math.hypot(o.x - alt.x, o.z - alt.z) > 0.16 * tempo) spr++;
        vor.set(c.id, o); l.push(o); da++;
        // großzügiger Umriss (0,19 breit, 0,42 nach hinten): höchstens ein Hundertstel in ein Gebäude
        for (const [q, h] of [[0.19, -0.14], [-0.19, -0.14], [0.19, -0.42], [-0.19, -0.42], [0.1, 0.4], [-0.1, 0.4]]) { const x = o.x + Math.cos(o.dreh) * q + Math.sin(o.dreh) * h, z = o.z - Math.sin(o.dreh) * q + Math.cos(o.dreh) * h, b = w.byId.get(w.occ[w.idx(Math.floor(x), Math.floor(z))]); if (b && !BUILDINGS[b.type].gate && Math.min(x % 1, 1 - (x % 1), z % 1, 1 - (z % 1)) > 0.01) { haus++; break; } }
      }
      let ja = false;
      for (let p = 0; p < l.length; p++) for (let q = 0; q < p; q++) if (Math.hypot(l[p].x - l[q].x, l[p].z - l[q].z) < 1) { if (Math.hypot(l[p].x - l[q].x, l[p].z - l[q].z) < 0.25) ganz++; const t = Math.max(...teile.flatMap((x) => teile.map((y) => tief(kasten(l[p], x), kasten(l[q], y))))); if (t > 0.02) { ja = true; tiefste = Math.max(tiefste, t); } }
      if (ja) stecken++;
    }
    pruefe(`Stadt ${seed}${raster ? `/${raster}` : ''}, Tempo ${tempo}x: Karren stehen nicht ineinander`, da > 5000 && ganz === 0 && stecken < 25 && tiefste < 0.15, `${stecken} von 4500 Bildern gestreift, höchstens ${tiefste.toFixed(2)} Felder, ${da} Karrenbilder, ${fuhren} Fahrten`);
    pruefe(`Stadt ${seed}${raster ? `/${raster}` : ''}, Tempo ${tempo}x: Karren ragen in kein Gebäude und springen nicht`, haus === 0 && spr === 0, `${haus} in Gebäuden, ${spr} Sprünge`);
  }

  // 11) Mündungsfeuer an der gezeigten Haltung: Das ganze Ersatz-Netz hängt am bewegten Knochen, sein Hub ist bekannt
  {
    const eb = new FigurenEbene(), id = 'musketier'; eb.setze(new Map([[id, { file: id, meta: metas.get(id)! }]])); eb.lade = async () => ersatz(metas.get(id)!, 1); eb.vorladen([id]); await new Promise((r) => setTimeout(r, 30));
    const b = eb.art(id)!.bew.get('schiessen')!, M = eb.art(id)!.massstab, hub = (t: number) => 0.2 * (1 - Math.abs((t / b.dauer) * 2 - 1)); let weg = 0;
    const zeig = (t: number) => { eb.beginn(dt, dt); const f = eb.figur(id, 1)!.ort(5, 6, 0.7, 0, true).tut('schiessen', t); f.weiter(1); return f; };
    for (const t of [0.4, b.treffer, b.treffer + 0.05, 1.5]) { const f = zeig(t), p = f.muendung()!, q = f.stelle([b.muendung![0], b.muendung![1] + hub(t) - hub(b.treffer), b.muendung![2]]); weg = Math.max(weg, p.distanceTo(q)); }
    pruefe('Mündung folgt der gezeigten Haltung', weg < 0.004, `höchstens ${weg.toFixed(4)} Felder daneben (Hub bis ${(0.2 * M).toFixed(2)})`);
    // Der Blitz entsteht erst, wenn die Haltung dieses Bildes feststeht, und geht mit dem Lauf mit
    const fx = new Fx(g, () => 0), orte: number[][] = [], roh = fx as unknown as { muzzle: (...a: number[]) => void; glow: { pos: Float32Array } }, alt = roh.muzzle.bind(fx);
    roh.muzzle = (...a) => { orte.push(a); alt(...a); };
    const f = zeig(b.treffer - 0.3); fx.shot('muskete', 5, 6, 9, 9, true, () => f.muendung());
    zeig(b.treffer + 0.02); fx.update(1 / 60, 400); const p0 = f.muendung()!.clone(), y0 = roh.glow.pos[1];
    zeig(b.treffer + 0.6); fx.update(1 / 60, 400); const p1 = f.muendung()!, y1 = roh.glow.pos[1];
    pruefe('Blitz sitzt an der Mündung und bleibt daran', orte.length === 1 && Math.hypot(orte[0][0] - p0.x, orte[0][1] - p0.y, orte[0][2] - p0.z) < 1e-6 && Math.abs(p1.y - p0.y) > 0.02 && Math.abs(y1 - y0 - (p1.y - p0.y)) < 0.005, `${orte.length} Blitz, Lauf ${(p1.y - p0.y).toFixed(3)}, Blitz ${(y1 - y0).toFixed(3)}`);
  }

  // 12) Solange Modelle laden, sind nie die alten einfachen Figuren zu sehen (Regel 19); nur wenn es wirklich keine gibt
  {
    const eb = new FigurenEbene(), wer = ['schaf', 'soldat']; let da: (() => void)[] = [];
    pruefe('Ohne Modelliste: abwarten', eb.kommt('schaf') && !eb.bereit('schaf'));
    eb.lade = (id) => new Promise((r) => da.push(() => r(ersatz(metas.get(id)!))));
    eb.setze(new Map(wer.map((id) => [id, { file: id, meta: metas.get(id)! }])));
    pruefe('Modell lädt: abwarten; unbekannte Art: einfache Figur', eb.kommt('schaf') && !eb.kommt('gibtsnicht') && !eb.kommt('schaf', 'gibtsnicht'));
    da.forEach((f) => f()); da = []; await new Promise((r) => setTimeout(r, 30));
    pruefe('Modell da: zeichnen', eb.bereit('schaf') && !eb.kommt('schaf'));
    let versuche = 0; eb.nochmal = [5, 5]; eb.lade = async (id) => (++versuche < 3 ? null : ersatz(metas.get(id)!)); eb.kommt('soldat'); await new Promise((r) => setTimeout(r, 80));
    pruefe('Funkloch: noch einmal versuchen', versuche === 3 && eb.bereit('soldat'), `${versuche} Versuche`);
    const e1 = new FigurenEbene(); let gut = false; e1.nochmal = [2]; e1.spaeter = 40; e1.lade = async (id) => (gut ? ersatz(metas.get(id)!) : null);
    e1.setze(new Map([['schaf', { file: 'schaf', meta: metas.get('schaf')! }]])); e1.kommt('schaf'); await new Promise((r) => setTimeout(r, 25));
    const weg = !e1.kommt('schaf'); gut = true; await new Promise((r) => setTimeout(r, 120));
    pruefe('Langes Funkloch: einfache Figur, danach doch noch die neue', weg && e1.bereit('schaf'));
    const e0 = new FigurenEbene(); e0.offen = false; pruefe('Gar keine Modelle: einfache Figuren', !e0.kommt('schaf'));
  }

  // 13) Zehn Angreifer auf einem Punkt: Im Bild macht jeder Platz, zu Fuß und nie in das Haus hinein; danach steht alles still
  {
    const { g: w, voll: v } = neueWelt(777), eb = new FigurenEbene(), ids = ['soldat', 'pferd', 'reiter', 'musketier']; v();
    eb.setze(new Map(ids.map((id) => [id, { file: id, meta: metas.get(id)! }]))); eb.lade = async (id) => ersatz(metas.get(id)!); eb.vorladen(ids); await new Promise((r) => setTimeout(r, 30));
    const k = w.kontor(0, w.players[0].home ?? 0) ?? w.buildings.find((b) => b.type === 'kontor')!, n = BUILDINGS[k.type].size, [px, pz] = [[k.x - 0.3, k.y + n / 2], [k.x + n + 0.3, k.y + n / 2], [k.x + n / 2, k.y - 0.3], [k.x + n / 2, k.y + n + 0.3]].find(([x, y]) => { const q = w.idx(Math.floor(x), Math.floor(y)); return !w.occ[q] && (w.tiles[q] === 1 || w.tiles[q] === 2); })!;
    w.units.length = 0;
    const arten: UnitType[] = ['infanterie', 'infanterie', 'infanterie', 'infanterie', 'musketier', 'musketier', 'reiter', 'reiter', 'infanterie', 'infanterie'];
    arten.forEach((type, i) => w.units.push({ id: 9000 + i, type, owner: 0, x: px + (i % 3) * 0.02, y: pz + (i % 2) * 0.02, hp: 10, cd: 5, dir: 0, path: [], target: 99999 } as unknown as (typeof w.units)[number]));
    const ul = new UnitLayer(w, () => 0.3, eb); let t = 0, sprung = 0, haus = 0; const alt = new Map<number, [number, number]>();
    const stand = () => w.units.map((u) => { const f = eb.kennt(u.type === 'reiter' ? 'pferd' : u.type === 'musketier' ? 'musketier' : 'soldat', u.id)!; return { u, x: f.x, z: f.z }; });
    let ruhig: { x: number; z: number }[] = [], rest = 0;
    for (let i = 0; i < 30 * 12; i++) {
      t += dt; eb.beginn(dt, dt); ul.update(t); eb.ende(kam);
      const st = stand();
      for (const s of st) { const o = alt.get(s.u.id); if (o && Math.hypot(s.x - o[0], s.z - o[1]) > 0.07) sprung++; alt.set(s.u.id, [s.x, s.z]); if (w.occ[w.idx(Math.floor(s.x), Math.floor(s.z))]) haus++; }
      if (i === 30 * 10) ruhig = st; else if (i > 30 * 10) st.forEach((s, j) => { rest = Math.max(rest, Math.hypot(s.x - ruhig[j].x, s.z - ruhig[j].z)); });
    }
    const st = stand(); let nah = 9; for (let a = 0; a < st.length; a++) for (let b = 0; b < a; b++) nah = Math.min(nah, Math.hypot(st[a].x - st[b].x, st[a].z - st[b].z));
    pruefe('Zehn Angreifer auf einem Punkt stehen nicht ineinander', nah > 0.22 && haus === 0 && sprung === 0, `kleinster Abstand ${nah.toFixed(2)} Felder, ${haus} im Haus, ${sprung} Sprünge`);
    pruefe('… und stehen danach ruhig', rest < 0.02, `noch ${rest.toFixed(3)} Felder in 2 s`);
    // zwei Schützen auf demselben Punkt schießen zugleich: jeder hat seinen eigenen Blitz
    const zwei = w.units.filter((u) => u.type === 'musketier'); zwei[1].x = zwei[0].x; zwei[1].y = zwei[0].y; for (const u of zwei) u.atk = w.time;
    for (let i = 0; i < 40; i++) { t += dt; eb.beginn(dt, dt); ul.update(t); eb.ende(kam); }
    const p1 = ul.muendung(zwei[0].x, zwei[0].y, 'muskete')?.()?.clone(), p2 = ul.muendung(zwei[0].x, zwei[0].y, 'muskete')?.()?.clone();
    pruefe('… zwei Schützen auf einem Punkt: zwei Blitze an zwei Stellen', !!p1 && !!p2 && p1.distanceTo(p2) > 0.1);
    // Pause: niemand rückt nach
    w.units[0].x += 0.3; const v1 = stand(); for (let i = 0; i < 30; i++) { t += dt; eb.beginn(0, dt); ul.update(t); eb.ende(kam); }
    pruefe('… in der Pause rückt niemand', stand().every((s, i) => i === 0 || Math.hypot(s.x - v1[i].x, s.z - v1[i].z) < 1e-6)); w.units[0].x -= 0.3;
    for (const u of w.units) u.path = [[u.x, u.y]];
    for (let i = 0; i < 60; i++) { t += dt; eb.beginn(dt, dt); ul.update(t); eb.ende(kam); }
    pruefe('… beim Weiterlaufen gehen alle auf ihren Weg zurück', stand().every((s) => Math.hypot(s.x - s.u.x, s.z - s.u.y) < 0.02));
  }

  // 14) Wie im Spiel: acht Schwertkämpfer (alle 0,8 s ein Hieb) bzw. vier mit zwei Reitern auf einem Punkt – auch im Dauerkampf macht jeder Platz
  for (const arten of [Array(8).fill('infanterie'), ['infanterie', 'infanterie', 'infanterie', 'infanterie', 'reiter', 'reiter']] as UnitType[][]) {
    const { g: w, voll: v } = neueWelt(777), eb = new FigurenEbene(), ids = ['soldat', 'pferd', 'reiter']; v();
    eb.setze(new Map(ids.map((id) => [id, { file: id, meta: metas.get(id)! }]))); eb.lade = async (id) => ersatz(metas.get(id)!); eb.vorladen(ids); await new Promise((r) => setTimeout(r, 30));
    const k = w.kontor(0, w.players[0].home ?? 0) ?? w.buildings.find((b) => b.type === 'kontor')!, n = BUILDINGS[k.type].size, [px, pz] = [[k.x - 0.3, k.y + n / 2], [k.x + n + 0.3, k.y + n / 2], [k.x + n / 2, k.y - 0.3], [k.x + n / 2, k.y + n + 0.3]].find(([x, y]) => { const q = w.idx(Math.floor(x), Math.floor(y)); return !w.occ[q] && (w.tiles[q] === 1 || w.tiles[q] === 2); })!;
    w.units.length = 0;
    arten.forEach((type, i) => w.units.push({ id: 9100 + i, type, owner: 0, x: px, y: pz, hp: 10, cd: 0.1 * (i % 3), dir: 0, path: [], target: 99999 } as unknown as (typeof w.units)[number]));
    const ul = new UnitLayer(w, () => 0.3, eb); let t = 0, ruhe = 0, bilder = 0; const alt = new Map<number, [number, number]>();
    const stand = () => w.units.map((u) => { const f = eb.kennt(u.type === 'reiter' ? 'pferd' : 'soldat', u.id)!; return { u, x: f.x, z: f.z, l: u.type === 'reiter' ? 0.26 : 0.15 }; });
    for (let i = 0; i < 30 * 12; i++) {
      t += dt; w.time += dt;
      for (const u of w.units) { u.aim = w.time; u.cd -= dt; if (u.cd <= 0) { u.cd = u.type === 'reiter' ? 1 : 0.8; u.atk = w.time; } }
      eb.beginn(dt, dt); ul.update(t); eb.ende(kam);
      if (i > 30 * 4) for (const s of stand()) { const o = alt.get(s.u.id); bilder++; if (o && Math.hypot(s.x - o[0], s.z - o[1]) < 1e-4) ruhe++; }
      for (const s of stand()) alt.set(s.u.id, [s.x, s.z]);
    }
    const st = stand(); let schlimm = 0; for (let a = 0; a < st.length; a++) for (let b = 0; b < a; b++) schlimm = Math.max(schlimm, st[a].l + st[b].l - Math.hypot(st[a].x - st[b].x, st[a].z - st[b].z));
    pruefe(`Dauerkampf (${arten.length} Mann): niemand steckt im anderen`, schlimm < 0.1, `tiefste Überlappung ${schlimm.toFixed(2)} Felder`);
    pruefe('… und nach 4 s stehen sie beim Zuschlagen still', ruhe / bilder > 0.95, `${Math.round(ruhe / bilder * 100)} % der Zeit`);
  }
  console.log(fehler ? `\n${fehler} Prüfung(en) fehlgeschlagen` : '\nAlles in Ordnung');
  process.exit(fehler ? 1 : 0);
}
void main();
