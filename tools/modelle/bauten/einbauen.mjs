// Fertig gerechnete Gebäude verkleinern (dorf/packen.mjs) und ins Spiel legen: public/models/<name>.glb, bau-stoff.glb und manifest.json.
//   PAKETE=<ordner mit gltf-transform> node tools/modelle/bauten/einbauen.mjs <arbeitsordner> [name …]
// Ohne Namen alle aus <arbeitsordner>/bau.json. „mass“ = schon in Feldern gemessen, „stoff“ = geteilte Oberflächenbilder (src/render/glb.ts).
import { execFileSync } from 'node:child_process';
import { copyFileSync, readFileSync, writeFileSync, statSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const HIER = dirname(fileURLToPath(import.meta.url)), ZIEL = resolve(HIER, '../../../public/models');
const [ordner, ...nur] = process.argv.slice(2), info = JSON.parse(readFileSync(`${ordner}/bau.json`, 'utf8'));
const MAN = `${ZIEL}/manifest.json`, man = JSON.parse(readFileSync(MAN, 'utf8'));
copyFileSync(`${ordner}/roh/bau-stoff.glb`, `${ZIEL}/bau-stoff.glb`);
console.log('bau-stoff.glb', Math.round(statSync(`${ZIEL}/bau-stoff.glb`).size / 1024), 'KB');
for (const name of nur.length ? nur : Object.keys(info)) {
  execFileSync('node', [`${HIER}/../dorf/packen.mjs`, `${ordner}/roh/${name}.glb`, `${ZIEL}/${name}.glb`], { stdio: 'inherit' });
  const { rauch, fahne, felder } = info[name];
  man[name] = { file: `${name}.glb`, art: 'gebaeude', building: name, tier: 0, size: felder, mass: true, stoff: 'bau-stoff.glb', ...(fahne ? { fahne } : {}), ...(rauch ? { rauch } : {}) };
}
writeFileSync(MAN, JSON.stringify(man, null, 1));
