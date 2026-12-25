// Macht aus dist/index.html eine Vorschau-Seite für claude.ai: vollständige Seite mit demselben Gerüst, das claude.ai
// früher selbst darum gelegt hat (sichere Ränder am iPhone).
// Die Vorschau liefert keine .glb-Dateien aus: die Modelle kommen deshalb als base64-Text nach
// dist/artifact-models/*.glb.txt, mit eigener manifest.json, die auf diese Dateien zeigt.
import { readFileSync, writeFileSync, mkdirSync, rmSync, existsSync } from 'node:fs';
let h = readFileSync('dist/index.html', 'utf8');
const head = h.match(/<head>([\s\S]*?)<\/head>/i)[1];
const body = h.match(/<body>([\s\S]*?)<\/body>/i)[1];
const keep = head
  .replace(/<meta charset[^>]*>/i, '')
  .replace(/<meta name="viewport"[^>]*>/i, '');
const titleMatch = keep.match(/<title>[\s\S]*?<\/title>/i);
const rest = keep.replace(titleMatch[0], '');
const vorspann = '<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
  + titleMatch[0]
  + '<meta name="claude:search" content="Neue Ufer: ein Aufbau-Strategiespiel in 3D fürs iPhone im Querformat, auf Deutsch. Man erkundet mit einem Schiff eine zufällige Inselwelt, gründet ein Kontor, baut Betriebe und Wohnhäuser, versorgt Bewohner in fünf Stufen, treibt Handel und kämpft gegen Computergegner. Realistische Landschaft mit Meer, Bergen und Wäldern.">'
  + '<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>';
writeFileSync('dist/artifact.html', `${vorspann}\n${rest}\n${body}\n</body></html>\n`);
console.log('dist/artifact.html', (readFileSync('dist/artifact.html').length / 1024).toFixed(0), 'KB');
if (existsSync('dist/models/manifest.json')) {
  rmSync('dist/artifact-models', { recursive: true, force: true });
  mkdirSync('dist/artifact-models');
  const man = JSON.parse(readFileSync('dist/models/manifest.json', 'utf8'));
  const done = new Set();
  for (const e of Object.values(man)) {
    // file = Form (und meist Bilder), stoff = geteilte Oberflächenbilder mehrerer Gebäude
    // alles in einen Ordner: figuren/spiel/schaf.glb → figuren-spiel-schaf.glb.txt
    for (const teil of ['file', 'stoff']) {
      if (!e[teil]) continue;
      const flach = e[teil].replaceAll('/', '-') + '.txt';
      if (!done.has(e[teil])) {
        writeFileSync(`dist/artifact-models/${flach}`, readFileSync(`dist/models/${e[teil]}`).toString('base64'));
        done.add(e[teil]);
      }
      e[teil] = flach;
    }
  }
  writeFileSync('dist/artifact-models/manifest.json', JSON.stringify(man));
  console.log('dist/artifact-models:', done.size, 'Modelle als Text');
}
