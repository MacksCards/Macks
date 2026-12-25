// Eine Figur aus public/models/figuren in einer Haltung einfrieren (nur Punkte, Normalen, Dreiecke) – Vorlage für Standbilder aus Bronze oder Stein.
//   node tools/modelle/bauten/standbild.mjs <figur.glb> <ziel.json> [bewegung=stehen] [zeit=0] [ohne=last_1] (Teile, die wegbleiben, hier der Baumstamm auf der Schulter)
// Achsen im Ergebnis wie in der Werkbank: oben = +z, Blick nach −y. hell = Helligkeit der Farbe (0 … 255), damit Bart, Gürtel und Falten sichtbar bleiben.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const P = resolve(dirname(fileURLToPath(import.meta.url)), '../../..');
const { build } = createRequire(P + '/package.json')('esbuild');
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { pw = createRequire('/opt/node22/lib/node_modules/x.js')('playwright'); }
const [datei, ziel, bewegung = 'stehen', zeit = '0', ohne = ''] = process.argv.slice(2);
const code = `
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
window.los = async (name, t, ohne) => {
  const l = new GLTFLoader(); l.setMeshoptDecoder(MeshoptDecoder); const g = await l.loadAsync('/d'), aus = { p: [], n: [], h: [], f: [] };
  const m = new THREE.AnimationMixer(g.scene), c = g.animations.find((a) => a.name === name); m.clipAction(c).play(); m.setTime(t); g.scene.updateMatrixWorld(true);
  g.scene.traverse((o) => {
    if (!o.isMesh || !o.visible || ohne.includes(o.name)) return; const q = o.geometry, v = new THREE.Vector3(), w = new THREE.Vector3(), von = aus.p.length / 3, uv = q.attributes.uv;
    const bild = o.material.map?.image, k = document.createElement('canvas'); let d = null;
    if (bild) { k.width = k.height = 512; const x = k.getContext('2d'); x.drawImage(bild, 0, 0, 512, 512); d = x.getImageData(0, 0, 512, 512).data; }
    for (let i = 0; i < q.attributes.position.count; i++) {
      v.fromBufferAttribute(q.attributes.position, i); w.fromBufferAttribute(q.attributes.normal, i);
      if (o.isSkinnedMesh) { const e = v.clone().addScaledVector(w, 0.001); o.applyBoneTransform(i, v); o.applyBoneTransform(i, e); w.copy(e).sub(v); }
      v.applyMatrix4(o.matrixWorld); w.transformDirection(o.matrixWorld);
      aus.p.push(+v.x.toFixed(4), +(-v.z).toFixed(4), +v.y.toFixed(4)); aus.n.push(+w.x.toFixed(2), +(-w.z).toFixed(2), +w.y.toFixed(2));
      if (d) { const X = Math.min(511, Math.floor((uv.getX(i) % 1) * 512)), Y = Math.min(511, Math.floor((uv.getY(i) % 1) * 512)), j = (Y * 512 + X) * 4; aus.h.push(Math.round(d[j] * 0.3 + d[j + 1] * 0.59 + d[j + 2] * 0.11)); } else aus.h.push(128);
    }
    for (const i of q.index.array) aus.f.push(i + von);
  });
  return aus;
};`;
const js = (await build({ stdin: { contents: code, resolveDir: P, loader: 'js' }, bundle: true, write: false, format: 'iife', logLevel: 'error' })).outputFiles[0].text;
const srv = createServer((q, a) => { a.writeHead(200, { 'content-type': q.url === '/' ? 'text/html' : 'application/octet-stream' }); a.end(q.url === '/' ? '<!doctype html><script src=/a.js></script>' : q.url === '/a.js' ? js : q.url === '/d' ? readFileSync(datei) : ''); });
await new Promise((k) => srv.listen(0, k));
const br = await pw.chromium.launch(), pg = await br.newPage(); pg.on('pageerror', (e) => console.log('FEHLER', e.message));
await pg.goto(`http://localhost:${srv.address().port}/`);
const aus = await pg.evaluate(([n, t, o]) => window.los(n, t, o), [bewegung, Number(zeit), ohne.split(',').filter(Boolean)]);
writeFileSync(ziel, JSON.stringify(aus)); console.log(aus.p.length / 3, 'Punkte', aus.f.length / 3, 'Dreiecke');
await br.close(); srv.close();
