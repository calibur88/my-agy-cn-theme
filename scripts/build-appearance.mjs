// Compile only the pinned visual modules. No suite installer, runtime or services.
import { writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const [source, target] = process.argv.slice(2);
const load = name => import(pathToFileURL(resolve(source, name)));
const { THEMES, THEME_ORDER, buildThemeCss } = await load('themes.mjs');
const { buildOpticalPageCss } = await load('optical-module.mjs');
const { getSilkWavesRuntimeFactory } = await load('silk-waves-gl.mjs');
const catalog = {};
for (const id of THEME_ORDER) {
  const theme = THEMES[id];
  if (theme.id !== id || !['light', 'dark'].includes(theme.mode) || Object.hasOwn(catalog, id)) {
    throw new Error('Invalid appearance ' + id);
  }
  const css = buildThemeCss(id, { optical: 'off', font: id === 'ink-wash' ? 'ink-serif' : 'system' });
  if (!css.includes('data-agy-suite-theme="' + id + '"') || /@import|url\(\s*["']?https?:/i.test(css)) {
    throw new Error('Missing or non-local appearance ' + id);
  }
  catalog[id] = { name: theme.name, mode: theme.mode, swatches: theme.swatches,
    css, effects: buildOpticalPageCss(theme, 'soft') };
}
if (catalog.midnight?.mode !== 'dark' || catalog['frosted-ceramic']?.mode !== 'light') {
  throw new Error('Default appearance pair changed');
}
const runtime = 'function getSuiteCatalog() { return ' + JSON.stringify(catalog) + '; }\n' +
  getSilkWavesRuntimeFactory();
await writeFile(resolve(target, 'runtime/19-suite.js'), runtime);
await writeFile(resolve(target, 'daemon/suite-ids.mjs'),
  'export const suiteIds = ' + JSON.stringify(THEME_ORDER) + ';\n');
