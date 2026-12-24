// Dorf-Modelle einzeln ansehen, im Licht des Spiels.  Aufruf (im Projektordner):
//   node tools/modelle/dorf/schau.mjs <dorf.glb> <zielordner> [Namen,…] [--winkel=35,215] [--steil=38] [--gross=700x560] [--spalten=2]
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const P = resolve(dirname(fileURLToPath(import.meta.url)), '../../..');
const { build } = createRequire(P + '/package.json')('esbuild');
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { pw = createRequire('/opt/node22/lib/node_modules/x.js')('playwright'); }
const frei = process.argv.slice(2).filter((a) => !a.startsWith('--')), o = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const [datei, ziel, namen] = frei;
const [bw, bh] = (o.gross ?? '700x560').split('x').map(Number);
const code = `
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
window.los = async (namen, winkel, steil, bw, bh, spalten) => {
  const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 0.82;
  const s = new THREE.Scene(), sun = new THREE.DirectionalLight(0xffe9cf, 2.6), d = new THREE.Vector3();
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0001; sun.shadow.normalBias = 0.004;
  d.setFromSphericalCoords(1, THREE.MathUtils.degToRad(34), THREE.MathUtils.degToRad(215));
  const c = sun.shadow.camera; c.left = c.bottom = -2.5; c.right = c.top = 2.5; c.near = 1; c.far = 50; sun.position.copy(d).multiplyScalar(20); s.add(sun);
  const sky = new Sky(); sky.scale.setScalar(800); const u = sky.material.uniforms; u.turbidity.value = 3.5; u.rayleigh.value = 1.2; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.72; u.sunPosition.value.copy(d);
  const e = new THREE.Scene(); e.add(sky); s.environment = new THREE.PMREMGenerator(r).fromScene(e, 0.02).texture; s.environmentIntensity = 0.6; s.background = new THREE.Color(0x8fa9b8);
  const b = new THREE.Mesh(new THREE.CircleGeometry(9, 40).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x6d7a45, roughness: 0.95 })); b.receiveShadow = true; s.add(b);
  // Mensch zum Vergleich (0,5 hoch)
  const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.06, 0.38, 6, 12).translate(0, 0.25, 0), new THREE.MeshStandardMaterial({ color: 0xa8a29a })); m.castShadow = true; s.add(m);
  const l = new GLTFLoader(); l.setMeshoptDecoder(MeshoptDecoder); const g = (await l.loadAsync('/d.glb')).scene;
  g.traverse((x) => { if (x.isMesh) { x.castShadow = x.receiveShadow = true; x.material.map.anisotropy = 4; } });
  const alle = g.children.filter((x) => !namen.length || namen.includes(x.name)), n = alle.length * winkel.length, z = Math.ceil(n / spalten);
  const k = document.createElement('canvas'); k.width = bw * spalten; k.height = bh * z; const q = k.getContext('2d');
  r.setSize(bw, bh); const cam = new THREE.PerspectiveCamera(30, bw / bh, 0.05, 200); let i = 0;
  for (const x of alle) { s.add(x); const box = new THREE.Box3().setFromObject(x), mi = box.getCenter(new THREE.Vector3()), gr = box.getSize(new THREE.Vector3()).length();
    m.position.set(box.max.x + 0.12, 0, box.max.z * 0.8);
    for (const w of winkel) { const a = w * Math.PI / 180, h = steil * Math.PI / 180, D = gr * 1.72; cam.position.set(mi.x + Math.sin(a) * Math.cos(h) * D, mi.y + Math.sin(h) * D, mi.z + Math.cos(a) * Math.cos(h) * D); cam.lookAt(mi); r.render(s, cam); q.drawImage(r.domElement, (i % spalten) * bw, Math.floor(i / spalten) * bh); i++; }
    s.remove(x); }
  return k.toDataURL('image/png');
};`;
const js = (await build({ stdin: { contents: code, resolveDir: P, loader: 'js' }, bundle: true, write: false, format: 'iife', logLevel: 'error' })).outputFiles[0].text;
const srv = createServer((q, a) => { const d = q.url === '/' ? '<!doctype html><meta charset=utf-8><script src=/a.js></script>' : q.url === '/a.js' ? js : q.url === '/d.glb' ? readFileSync(datei) : ''; a.writeHead(200, { 'content-type': q.url === '/' ? 'text/html' : 'application/octet-stream' }); a.end(d); });
await new Promise((k) => srv.listen(0, k));
const br = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), pg = await br.newPage();
pg.setDefaultTimeout(600000); pg.on('pageerror', (e) => console.log('FEHLER', e.message)); pg.on('console', (m) => { if (m.type() === 'error') console.log(m.text()); });
await pg.goto(`http://localhost:${srv.address().port}/`);
const url = await pg.evaluate(([n, w, st, a, b, sp]) => window.los(n, w, st, a, b, sp), [namen ? namen.split(',') : [], (o.winkel ?? '35,215').split(',').map(Number), Number(o.steil ?? 38), bw, bh, Number(o.spalten ?? 2)]);
const { writeFileSync } = await import('node:fs'); writeFileSync(ziel.endsWith('.png') ? ziel : `${ziel}/schau.png`, Buffer.from(url.split(',')[1], 'base64'));
await br.close(); srv.close();
