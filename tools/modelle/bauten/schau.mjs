// Gebäude einzeln oder nebeneinander ansehen, im Licht des Spiels und in der Größe, die sie im Spiel haben.
//   node tools/modelle/bauten/schau.mjs <bild.png> <name> [<name> …] [--winkel=35,215] [--steil=35] [--gross=900x700]
//        [--reihe] [--nah=1.7] [--ziel=x,y,z] [--stoff=<bau-stoff.glb>] [--ordner=<ordner mit neuen glb>]
// name = Eintrag aus public/models/manifest.json; liegt im --ordner eine Datei <name>.glb, wird diese genommen.
// --reihe stellt alle Modelle nebeneinander in EIN Bild (zum Vergleichen), sonst je Modell und Winkel ein Bild.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, existsSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const P = resolve(dirname(fileURLToPath(import.meta.url)), '../../..');
const { build } = createRequire(P + '/package.json')('esbuild');
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { pw = createRequire('/opt/node22/lib/node_modules/x.js')('playwright'); }
const frei = process.argv.slice(2).filter((a) => !a.startsWith('--')), o = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const [ziel, ...namen] = frei;
const man = JSON.parse(readFileSync(P + '/public/models/manifest.json', 'utf8'));
const pfad = (f) => (o.ordner && existsSync(`${o.ordner}/${f}`) ? `${o.ordner}/${f}` : `${P}/public/models/${f}`);
const liste = namen.map((n) => {
  if (o.ordner && existsSync(`${o.ordner}/${n}.glb`)) return { n, f: `${n}.glb`, mass: true };
  const e = man[n]; return { n, f: e.file, size: e.size ?? 2, mass: !!e.mass, yaw: e.yaw ?? 0, hoehe: e.hoehe };
});
const [bw, bh] = (o.gross ?? '900x700').split('x').map(Number);
const code = `
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
window.los = async (liste, winkel, steil, bw, bh, reihe, nah, ziel, spalten) => {
  const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 0.82;
  const s = new THREE.Scene(), sun = new THREE.DirectionalLight(0xffe9cf, 2.6), d = new THREE.Vector3();
  sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -0.0002; sun.shadow.normalBias = 0.012;
  d.setFromSphericalCoords(1, THREE.MathUtils.degToRad(40), THREE.MathUtils.degToRad(-20 + ${Number(o.sonne ?? 0)}));
  const c = sun.shadow.camera, B = reihe ? liste.length * 1.8 : 3; c.left = c.bottom = -B; c.right = c.top = B; c.near = 1; c.far = 60; sun.position.copy(d).multiplyScalar(25); s.add(sun);
  const sky = new Sky(); sky.scale.setScalar(800); const u = sky.material.uniforms; u.turbidity.value = 3.5; u.rayleigh.value = 1.2; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.72; u.sunPosition.value.copy(d);
  const e = new THREE.Scene(); e.add(sky); s.environment = new THREE.PMREMGenerator(r).fromScene(e, 0.02).texture; s.environmentIntensity = 0.6; s.background = new THREE.Color(0x8fa9b8);
  const b = new THREE.Mesh(new THREE.CircleGeometry(30, 40).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x6d7a45, roughness: 0.95 })); b.receiveShadow = true; s.add(b);
  const l = new GLTFLoader(); l.setMeshoptDecoder(MeshoptDecoder);
  let stoff = null; if (${!!(o.stoff || o.ordner || existsSync(P + '/public/models/bau-stoff.glb'))}) { try { (await l.loadAsync('/stoff')).scene.traverse((x) => { if (x.isMesh) stoff = x.material; }); } catch (x) { console.log('kein Stoff', x.message); } }
  if (stoff) { stoff.map.anisotropy = 4; }
  const M = [], info = [];
  for (const [i, x] of liste.entries()) {
    const g = (await l.loadAsync('/d' + i)).scene; let n = 0;
    g.traverse((m) => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; if (stoff && !m.material.map) m.material = stoff; n += m.geometry.index.count / 3; } });
    const w = new THREE.Group(); w.add(g);
    if (!x.mass) { g.rotation.y = x.yaw * Math.PI / 180; g.updateMatrixWorld(true); const bx = new THREE.Box3().setFromObject(g), di = bx.getSize(new THREE.Vector3()), ce = bx.getCenter(new THREE.Vector3());
      const k = Math.min(x.size * 0.96 / Math.max(di.x, di.z), (x.hoehe ?? [0, 1.5, 2.8, 3.6][x.size]) / di.y); g.scale.multiplyScalar(k); g.position.set(-ce.x * k, -bx.min.y * k, -ce.z * k); }
    w.updateMatrixWorld(true); const q = new THREE.Box3().setFromObject(w).getSize(new THREE.Vector3()); info.push(x.n + ': ' + n + ' Dreiecke, ' + q.toArray().map((v) => v.toFixed(2)).join(' x '));
    M.push(w);
  }
  const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.06, 0.38, 6, 12).translate(0, 0.25, 0), new THREE.MeshStandardMaterial({ color: 0xa8a29a })); m.castShadow = true; s.add(m);
  const cam = new THREE.PerspectiveCamera(30, bw / bh, 0.05, 200); r.setSize(bw, bh);
  const bilder = []; const auf = (mi, gr) => { for (const w of winkel) { const a = w * Math.PI / 180, h = steil * Math.PI / 180, D = gr * nah; cam.position.set(mi.x + Math.sin(a) * Math.cos(h) * D, mi.y + Math.sin(h) * D, mi.z + Math.cos(a) * Math.cos(h) * D); cam.lookAt(mi); r.render(s, cam); const k = document.createElement('canvas'); k.width = bw; k.height = bh; k.getContext('2d').drawImage(r.domElement, 0, 0); bilder.push(k); } };
  if (reihe) { let x0 = 0; for (const w of M) { const bx = new THREE.Box3().setFromObject(w); w.position.x = x0 - bx.min.x; x0 += bx.max.x - bx.min.x + 0.5; s.add(w); } for (const w of M) w.position.x -= x0 / 2; m.position.set(-x0 / 2 - 0.1, 0, 1); auf(new THREE.Vector3(0, 0.5, 0), x0 * 0.62); }
  else for (const w of M) { s.add(w); const bx = new THREE.Box3().setFromObject(w), mi = ziel ? new THREE.Vector3(...ziel) : bx.getCenter(new THREE.Vector3()), gr = bx.getSize(new THREE.Vector3()).length(); m.position.set(bx.max.x + 0.12, 0, bx.max.z * 0.8); auf(mi, gr); s.remove(w); }
  const z = Math.ceil(bilder.length / spalten), k = document.createElement('canvas'); k.width = bw * Math.min(spalten, bilder.length); k.height = bh * z; const q = k.getContext('2d');
  bilder.forEach((x, i) => q.drawImage(x, (i % spalten) * bw, Math.floor(i / spalten) * bh));
  return [k.toDataURL('image/png'), info];
};`;
const js = (await build({ stdin: { contents: code, resolveDir: P, loader: 'js' }, bundle: true, write: false, format: 'iife', logLevel: 'error' })).outputFiles[0].text;
const srv = createServer((q, a) => {
  const m = q.url.match(/^\/d(\d+)$/);
  const d = q.url === '/' ? '<!doctype html><meta charset=utf-8><script src=/a.js></script>' : q.url === '/a.js' ? js : m ? readFileSync(pfad(liste[+m[1]].f)) : q.url === '/stoff' ? readFileSync(o.stoff ?? pfad('bau-stoff.glb')) : '';
  a.writeHead(200, { 'content-type': q.url === '/' ? 'text/html' : 'application/octet-stream' }); a.end(d);
});
await new Promise((k) => srv.listen(0, k));
const br = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), pg = await br.newPage();
pg.setDefaultTimeout(600000); pg.on('pageerror', (e) => console.log('FEHLER', e.message)); pg.on('console', (m) => { if (m.type() === 'error' || m.text().startsWith('kein')) console.log(m.text()); });
await pg.goto(`http://localhost:${srv.address().port}/`);
const [url, info] = await pg.evaluate((a) => window.los(...a), [liste, (o.winkel ?? '35').split(',').map(Number), Number(o.steil ?? 35), bw, bh, 'reihe' in o, Number(o.nah ?? 1.75), o.ziel ? o.ziel.split(',').map(Number) : null, Number(o.spalten ?? 2)]);
writeFileSync(ziel, Buffer.from(url.split(',')[1], 'base64')); console.log(info.join('\n'));
await br.close(); srv.close();
