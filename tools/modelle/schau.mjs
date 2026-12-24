// Figur ansehen, wie sie im Spiel wirkt. Aufruf (im Projektordner):
//   node tools/modelle/schau.mjs <datei.glb> <zielordner> [Angaben]
// Angaben:
//   --nur rundum,nah,bogen,spiel,film   nur diese Bilder (sonst alle)
//   --bewegung gehen,stehen             nur diese Bewegungen (sonst alle)
//   --alt infanterie|musketier|reiter|kanonier|arbeiter|schaf|schwein|hirsch   alte Code-Figur zum Vergleich
//   --haus haus-1                       Haus daneben (Datei aus public/models)
//   --farbe #a8322a                     Besitzerfarbe (wirkt nur, wo COLOR_0 weiß ist)
//   --pose stehen                       Bewegung für rundum/nah (erstes Bild; sonst Ruhelage)
//   --variante dunkelkopf               Farbvariante (Tiere mit „varianten“ in der Meta-Datei)
//   --reittier ja                       Reiter samt Reittier zeigen (Angaben „reittier“ in der Meta-Datei; Variante mit --variante; TIER=<datei.glb> nimmt ein anderes)
//   --sekunden 4                        Filmlänge mindestens
// Ergebnis: <id>-rundum.png, -nah.png, -bogen-<bewegung>.png, -spiel.png, -vergleich.png, -film-<bewegung>.mp4
// Die Meta-Datei <id>.json (Dauer, Weg) und <id>-fern.glb werden neben der GLB-Datei gesucht.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync, spawn } from 'node:child_process';

const HIER = dirname(fileURLToPath(import.meta.url)), PROJEKT = resolve(HIER, '../..');
const require = createRequire(import.meta.url);
let pw;
try { pw = require('playwright'); } catch { pw = createRequire('/opt/node22/lib/node_modules/x.js')('playwright'); }
const { build } = createRequire(join(PROJEKT, 'package.json'))('esbuild');

const arg = process.argv.slice(2), opt = {}, frei = [];
for (let i = 0; i < arg.length; i++) if (arg[i].startsWith('--')) opt[arg[i].slice(2)] = arg[++i]; else frei.push(arg[i]);
const [datei, ziel = '.'] = frei;
if (!datei || !existsSync(datei)) { console.error('Datei fehlt: node tools/modelle/schau.mjs <datei.glb> <zielordner>'); process.exit(2); }
mkdirSync(ziel, { recursive: true });
const id = basename(datei, '.glb'), nur = (opt.nur ?? 'rundum,nah,bogen,spiel,film').split(',');
const lies = (p) => (existsSync(p) ? readFileSync(p) : null);
const meta = JSON.parse(lies(datei.replace(/\.glb$/, '.json')) ?? '{}');
const fern = datei.replace(/\.glb$/, '-fern.glb');

const rt = opt.reittier ? meta.reittier : null, tier = rt && (process.env.TIER ?? join(dirname(datei), rt.datei)), tierFern = tier?.replace(/\.glb$/, '-fern.glb');
if (rt && !existsSync(tier)) { console.error(`Reittier fehlt: ${tier}`); process.exit(2); }
const mit = rt ? { url: '/tier.glb', fern: existsSync(tierFern) ? '/tier-fern.glb' : undefined, meta: JSON.parse(lies(tier.replace(/\.glb$/, '.json')) ?? '{}'), zeigen: rt.zeigen ?? [], ausblenden: rt.ausblenden ?? [], variante: opt.variante } : undefined;

// Beim Bündeln ein paar innere Teile der Spieldateien zugänglich machen (die Dateien selbst bleiben unverändert)
const mehr = { 'terrain.ts': 'TERRAIN_GLSL', 'vegetation.ts': 'tuft', 'units.ts': 'KINDS', 'life.ts': 'sheepDef, pigDef, deerDef, workerGeo, legGeo, WORKER_LEG' };
const plugin = { name: 'zugang', setup(b) { b.onLoad({ filter: /src\/render\/(terrain|vegetation|units|life)\.ts$/ }, (a) => ({ contents: `${readFileSync(a.path, 'utf8')}\nexport { ${mehr[basename(a.path)]} };`, loader: 'ts' })); } };
const js = (await build({ entryPoints: [join(HIER, 'schau-ansicht.ts')], absWorkingDir: PROJEKT, bundle: true, write: false, format: 'iife', target: 'es2020', logLevel: 'error', plugins: [plugin], define: { __MODELLE__: 'true' }, nodePaths: [join(PROJEKT, 'node_modules')] })).outputFiles[0].text;

const server = createServer((q, a) => {
  const u = q.url.split('?')[0];
  const d = u === '/' ? '<!doctype html><meta charset="utf-8"><script src="/a.js"></script>' : u === '/a.js' ? js : u === '/figur.glb' ? lies(datei) : u === '/fern.glb' ? lies(fern) : u === '/tier.glb' ? lies(tier) : u === '/tier-fern.glb' ? lies(tierFern) : u.startsWith('/models/') ? lies(join(PROJEKT, 'public', u)) : null;
  a.writeHead(d ? 200 : 404, { 'content-type': u === '/' ? 'text/html' : u.endsWith('.js') ? 'text/javascript' : 'application/octet-stream' });
  a.end(d ?? '');
});
await new Promise((ok) => server.listen(0, ok));
const browser = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 400, height: 300 } });
page.setDefaultTimeout(600000);
const fehler = [];
page.on('pageerror', (e) => fehler.push(e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon|404/.test(m.text())) fehler.push(m.text()); });
const ruf = (name, ...a) => page.evaluate(([n, b]) => window.schau[n](...b), [name, a]);
const ablegen = (name, url) => { const p = join(ziel, name); writeFileSync(p, Buffer.from(url.split(',')[1], 'base64')); console.log('→', resolve(p)); };
try {
  await page.goto(`http://localhost:${server.address().port}/`);
  await page.waitForFunction(() => window.schau);
  const farbe = opt.farbe ?? '#a8322a';
  const info = await ruf('lade', { url: '/figur.glb', fern: existsSync(fern) ? '/fern.glb' : undefined, meta, farbe, variante: opt.variante, mit });
  console.log(`${id}: ${info.tri} Dreiecke, Bewegungen: ${info.clips.map((c) => `${c.name} ${c.dauer.toFixed(2)} s`).join(', ') || 'keine'}`);
  const bew = info.clips.map((c) => c.name).filter((n) => !opt.bewegung || opt.bewegung.split(',').includes(n));
  if (nur.includes('rundum')) {
    ablegen(`${id}-rundum.png`, await ruf('rundum', false, opt.pose ?? null));
    if (existsSync(fern)) ablegen(`${id}-rundum-fern.png`, await ruf('rundum', true, opt.pose ?? null));
  }
  if (nur.includes('nah')) ablegen(`${id}-nah.png`, await ruf('nah', opt.pose ?? null));
  if (nur.includes('bogen')) for (const b of bew) ablegen(`${id}-bogen-${b}.png`, await ruf('bogen', b));
  if (nur.includes('spiel')) {
    const h = opt.haus ?? 'haus-1';
    const e = JSON.parse(readFileSync(join(PROJEKT, 'public/models/manifest.json'), 'utf8'))[h] ?? {};
    const alt = opt.alt ?? (/schaf/.test(id) ? 'schaf' : /schwein/.test(id) ? 'schwein' : /hirsch/.test(id) ? 'hirsch' : /pferd|reiter/.test(id) ? 'reiter' : /musk/.test(id) ? 'musketier' : /soldat|schwert|infant/.test(id) ? 'infanterie' : 'arbeiter');
    const [a, b] = await ruf('spiel', { haus: `/models/${e.file ?? `${h}.glb`}`, groesse: e.size ?? 2, alt, farbe });
    ablegen(`${id}-spiel.png`, a);
    ablegen(`${id}-vergleich.png`, b);
  }
  if (nur.includes('film')) {
    const py = process.env.BLENDER_PY ?? 'python3';
    let ff = process.env.FFMPEG;
    ff ??= execFileSync(py, ['-c', 'import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())'], { encoding: 'utf8' }).trim();
    for (const b of bew) {
      const W = 480, H = 540;
      const dauer = await ruf('filmStart', b, W, H);
      const ges = Math.max(1, Math.ceil(Number(opt.sekunden ?? 4) / dauer)) * dauer, n = Math.round(ges * 30);
      const p = join(ziel, `${id}-film-${b}.mp4`);
      const f = spawn(ff, ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', p], { stdio: ['pipe', 'inherit', 'inherit'] });
      const fertig = new Promise((ok) => f.on('close', ok));
      for (let i = 0; i < n; i++) f.stdin.write(Buffer.from((await ruf('filmBild', i / 30, ges)).split(',')[1], 'base64'));
      f.stdin.end();
      await fertig;
      await ruf('filmEnde');
      console.log('→', resolve(p));
    }
  }
} finally {
  await browser.close();
  server.close();
}
if (fehler.length) { console.log('FEHLER im Browser: ' + [...new Set(fehler)].join(' | ')); process.exitCode = 1; }
