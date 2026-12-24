// Figuren-Test ohne Browser: Laufen Holzfäller und Schafe richtig? Sitzt der letzte Axthieb, wenn der Baum fällt?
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

let fehler = 0;
const pruefe = (was: string, ok: boolean, dazu = '') => { console.log(`${ok ? 'ok    ' : 'FEHLER'} ${was}${dazu ? ` – ${dazu}` : ''}`); if (!ok) fehler++; };
const meta = (id: string) => JSON.parse(readFileSync(`public/models/figuren/${id}.json`, 'utf8')) as FigurMeta;

function ersatz(m: FigurMeta): FigurDatei {
  const k = [new THREE.Bone(), new THREE.Bone()];
  k[0].name = 'wurzel'; k[1].name = 'sattel'; k[1].position.y = 1; k[0].add(k[1]);
  const geo = new THREE.BoxGeometry(0.3, 1, 0.3), n = geo.attributes.position.count;
  geo.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint8Array(n * 4), 4));
  geo.setAttribute('skinWeight', new THREE.BufferAttribute(new Float32Array(n * 4).map((_, i) => (i % 4 ? 0 : 1)), 4));
  const scene = new THREE.Group(), netz = new THREE.SkinnedMesh(geo, new THREE.MeshStandardMaterial());
  netz.name = 'nah'; scene.add(k[0], netz); scene.updateMatrixWorld(true); netz.bind(new THREE.Skeleton(k));
  const zeiten = [0, 0.5, 1];
  return { scene, animations: m.bewegungen!.map((b) => new THREE.AnimationClip(b.name, b.dauer, [new THREE.VectorKeyframeTrack('sattel.position', zeiten.map((t) => t * b.dauer), [0, 1, 0, 0, 1.2, 0, 0, 1, 0])])) };
}

async function main() {
  // 1) Schlag-Takt
  const b = { dauer: 1.4, treffer: 0.6 } as Bewegung;
  pruefe('Schlag: Treffer genau im Augenblick des Schadens', Math.abs(schlagzeit(b, 0, 5)! - 0.6) < 1e-9 && Math.abs(schlagzeit(b, 5, 0)! - 0.6) < 1e-9);
  pruefe('Schlag: enger Takt läuft gleichmäßig schneller', Math.abs(schlagzeit(b, 0.5, 0.5)! - ((0.6 + 0.7) % 1.4)) < 1e-9);
  pruefe('Schlag: weiter Takt hat Ruhe dazwischen', schlagzeit(b, 2, 2) === null);

  // 2) Zuordnung: jede Art hat einen Namen, die drei vorhandenen gibt es im Manifest
  const man = JSON.parse(readFileSync('public/models/manifest.json', 'utf8'));
  for (const id of [SOLDATEN.infanterie.art, TIERE.sheep[0], BERUFE.baum.art]) pruefe(`Modell „${id}“ steht im Manifest`, man[`figur-${id}`]?.art === 'figur' && !!man[`figur-${id}`].meta?.bewegungen);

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
  // Reiter auf dem Sattel
  e.beginn(1 / 60, 1 / 60);
  const t = e.figur('soldat', 1)!.ort(3, 4, 0, 1).tut('gehen', 0), r = e.figur('arbeiter', 99)!.auf(t, 'sattel');
  pruefe('Figur sitzt auf dem Knochen der anderen', Math.abs(r.x - 3) < 1e-3 && Math.abs(r.z - 4) < 1e-3 && Math.abs(r.y - (1 + t.art.massstab)) < 2e-3, `y ${r.y.toFixed(3)}`);

  // 4) echtes Spiel: Holzfäller und Schaffarm mit Häusern ringsum
  const g = Game.create(20261031, 2);
  g.seen.fill(1);
  const isl = [...g.islands].sort((p, q) => q.land - p.land)[0], ship = g.myShips()[0];
  for (const typ of ['holzfaeller', 'schaffarm', 'haus'] as const) g.unlocked.add(typ);
  outer: for (let y = isl.y0; y <= isl.y1; y++) for (let x = isl.x0; x <= isl.x1; x++) {
    if (!g.canPlace('kontor', x, y, 0, true).ok) continue;
    for (const [rx, ry] of g.ring({ type: 'kontor', x, y })) if (g.tiles[g.idx(rx, ry)] === 0) { ship.x = rx + 0.5; ship.y = ry + 0.5; break; }
    if (g.place('kontor', x, y).ok) break outer;
  }
  g.players[0].money = 1e7;
  const lager = g.lagerOf(0, isl.id)!;
  const voll = () => { for (const w of Object.keys(lager) as (keyof typeof lager)[]) lager[w] = 90; };
  const setze = (typ: 'holzfaeller' | 'schaffarm' | 'haus', n: number, um?: Building): Building[] => {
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
      leute.zeige(h, 'arbeiter', 'baum');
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
  // 6) vorbereitete Arten: mit Ersatz-Netzen für alle übrigen Modelle durch Soldaten-, Karren- und Tierebene laufen lassen
  const angaben: Record<string, string[]> = {
    musketier: ['stehen', 'gehen', 'laufen', 'angreifen', 'fallen'], kanonier: ['stehen', 'gehen', 'laden_feuern', 'fallen'], kanone: ['stehen', 'rollen', 'rueckstoss'], reiter: ['stehen', 'gehen', 'laufen', 'angreifen', 'fallen'],
    pferd: ['stehen', 'gehen', 'laufen'], karrenzieher: ['stehen', 'ziehen'], karren: ['rollen'], jaeger: ['stehen', 'gehen', 'schiessen'], fischer: ['rudern', 'fischen'], boot: ['schaukeln'],
    schwein: ['stehen', 'gehen', 'grasen'], hirsch: ['stehen', 'gehen', 'grasen'], hirschkuh: ['stehen', 'gehen', 'grasen'],
  };
  for (const [id, l] of Object.entries(angaben)) metas.set(id, { id, hoehe: 1, massstab: 0.5, anker: ['sattel'], teile: id === 'karren' ? { ladung: [] } : {}, bewegungen: l.map((name) => ({ name, dauer: 1, weg: /gehen|laufen|ziehen|rollen/.test(name) ? 0.8 : 0, schleife: name !== 'fallen', treffer: 0.5 })) });
  metas.get('kanonier')!.geschuetz = { stehen: [0.3, 0, 0.5], gehen: [0, 0, 0.8], passend: { gehen: 'rollen', laden_feuern: 'rueckstoss', stehen: 'stehen' } };
  const e2 = new FigurenEbene();
  e2.setze(new Map([...metas].map(([id, m]) => [id, { file: id, meta: m }])));
  e2.lade = async (id) => ersatz(metas.get(id)!);
  const units = new UnitLayer(g, () => 0.2, e2), carts = new CartLayer(g, () => 0.2, e2);
  const [kx, ky] = g.center(g.kontor(0, isl.id)!);
  const arten = ['infanterie', 'musketier', 'reiter', 'kanonier'] as const;
  g.units.push(...arten.map((type, i) => ({ id: 700000 + i, type, owner: 0, x: kx + i, y: ky + 4, dir: 0, hp: 20, path: [], cd: 0 })) as unknown as typeof g.units);
  g.carts.push({ id: 710000, x: kx + 0.5, y: ky + 3.5, state: 'go', n: 2, path: [], home: 1 } as unknown as (typeof g.carts)[number]);
  g.occ[g.idx(Math.floor(kx + 0.5), Math.floor(ky + 3.5))] = 0;
  const kam = new THREE.PerspectiveCamera(40, 2, 0.1, 200); kam.position.set(kx + 6, 8, ky + 9); kam.lookAt(kx, 0, ky + 3);
  const bild = (n: number) => { for (let i = 0; i < n; i++) { e2.beginn(1 / 30, 1 / 30); carts.update(i / 30); units.update(i / 30, { x: kx, z: ky, dist: 14 }); e2.ende(kam); } };
  bild(1); await new Promise((r) => setTimeout(r, 60)); bild(3);
  for (const u of g.units) if (u.id >= 700000) u.x += 0.02;
  bild(2);
  pruefe('Reiter, Musketier, Kanonier, Karren mit neuen Modellen', ['pferd', 'reiter', 'musketier', 'kanonier', 'kanone', 'karrenzieher', 'karren'].every((id) => (e2.kennt(id, 700000 + Math.max(0, arten.findIndex((q) => SOLDATEN[q].art === id || SOLDATEN[q].dazu?.some((d) => d.art === id)))) ?? e2.kennt(id, 710000))?.bew), JSON.stringify(e2.gezeigt));
  const pf = e2.kennt('pferd', 700002)!, re = e2.kennt('reiter', 700002)!;
  pruefe('Reiter sitzt im Sattel', !!pf && !!re && Math.hypot(re.x - pf.x, re.z - pf.z) < 0.01 && re.y - pf.y > 0.4, `${(re.y - pf.y).toFixed(2)}`);
  const ka = e2.kennt('kanonier', 700003)!, ko = e2.kennt('kanone', 700003)!;
  pruefe('Kanone steht vor dem Kanonier', ko.z - ka.z > 0.2 && ko.z - ka.z < 0.45, `${(ko.x - ka.x).toFixed(2)}, ${(ko.z - ka.z).toFixed(2)}`);
  units.die(g.units.find((u) => u.id === 700002)!); g.units = g.units.filter((u) => u.id !== 700002);
  bild(400);
  pruefe('Gefallene verschwinden wieder', !e2.kennt('pferd', 700002));
  console.log(fehler ? `\n${fehler} Prüfung(en) fehlgeschlagen` : '\nAlles in Ordnung');
  process.exit(fehler ? 1 : 0);
}
void main();
