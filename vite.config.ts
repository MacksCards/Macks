import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';
import { existsSync, readFileSync } from 'node:fs';

// Welche fertigen Modelle gibt es? Nur dann kommt der Modell-Lader (ca. 65 KB) mit in die Spieldatei. Die Namen
// („kontor:0“, „haus:2“, „schiff-handel“) stehen auch im Spiel selbst: so weiß es vom ersten Bild an, für welche
// Gebäude gleich ein echtes Modell kommt, und zeigt bis dahin eine Baustelle statt der einfachen Ersatzform.
function modelKeys(): string[] {
  try {
    const f = 'public/models/manifest.json';
    if (!existsSync(f)) return [];
    const m = JSON.parse(readFileSync(f, 'utf8')) as Record<string, { file?: string; building?: string; tier?: number; size?: number }>;
    return Object.entries(m).filter(([, e]) => e?.file).map(([id, e]) => (e.building && e.size ? `${e.building}:${e.tier ?? 0}` : id));
  } catch {
    return [];
  }
}
const MODELLE = modelKeys();

export default defineConfig({
  base: './',
  plugins: [viteSingleFile()],
  define: { __MODELLE__: JSON.stringify(MODELLE.length > 0), __MODELLLISTE__: JSON.stringify(MODELLE) },
  build: { target: 'es2020', chunkSizeWarningLimit: 2000 },
});
