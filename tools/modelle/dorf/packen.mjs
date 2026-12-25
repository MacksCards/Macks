// Form der Dorf-Datei verkleinern (Punkte ordnen, runden, meshopt-Komprimierung). Die Bilder bleiben, wie sie sind.
//   node tools/modelle/dorf/packen.mjs <dorf-roh.glb> <ziel.glb> [Genauigkeit der Punkte in Stellen, sonst 14]
// Braucht einmalig (irgendwo, nicht im Projekt): npm i @gltf-transform/core@4 @gltf-transform/extensions@4 @gltf-transform/functions@4 meshoptimizer
// und den Ordner davon in PAKETE=…
import { createRequire } from 'node:module';
import { statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const r = createRequire((process.env.PAKETE ?? process.cwd()) + '/x.js'), hole = (n) => import(pathToFileURL(r.resolve(n)).href).then((m) => (m.default && !m.NodeIO && !m.meshopt ? { ...m.default, ...m } : m));
const { NodeIO } = await hole('@gltf-transform/core'), { ALL_EXTENSIONS } = await hole('@gltf-transform/extensions');
const { dedup, weld, meshopt } = await hole('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder } = await hole('meshoptimizer');
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const [von, nach, stellen = '14'] = process.argv.slice(2), d = await io.read(von);
await d.transform(dedup(), weld(), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: +stellen, quantizeTexcoord: 14, quantizeNormal: 8, quantizeColor: 8 }));
await io.write(nach, d);
console.log(nach, Math.round(statSync(nach).size / 1024), 'KB');
