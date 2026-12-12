// Compile only the pinned visual modules. No suite installer, runtime or services.
import { writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const [source, target] = process.argv.slice(2);
const load = name => import(pathToFileURL(resolve(source, name)));
const { THEMES, THEME_ORDER, buildThemeCss } = await load('themes.mjs');
const { buildOpticalPageCss } = await load('optical-module.mjs');
const { getSilkWavesRuntimeFactory } = await load('silk-waves-gl.mjs');

// Keep generic card borders off the composer. Its outline paints inside the
// native box, and the editor never animates border:none's implicit medium width.
function adaptComposer(css) {
  return css
    .replace(/\.(bg-card|surface-opaque):not\(\.border-menu-border\)/g,
      '.$1:not(.surface-composer-card):not(.border-menu-border)')
    .replace(/\s\.surface-composer-card\b[^{}]*\{[^{}]*\}/g, rule => rule
      .replace(/\s*border: none !important;/g, '')
      .replace(/border: (\d+px) solid ([^;]+);/g, 'outline: $1 solid $2; outline-offset: -$1 !important;')
      .replaceAll('border-color', 'outline-color'));
}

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
    css: adaptComposer(css), effects: adaptComposer(buildOpticalPageCss(theme, 'soft')) };
}
if (catalog.midnight?.mode !== 'dark' || catalog['frosted-ceramic']?.mode !== 'light') {
  throw new Error('Default appearance pair changed');
}
const runtime = 'function getSuiteCatalog() { return ' + JSON.stringify(catalog) + '; }\n' +
  getSilkWavesRuntimeFactory();
await writeFile(resolve(target, 'runtime/19-suite.js'), runtime);
await writeFile(resolve(target, 'daemon/suite-ids.mjs'),
  'export const suiteIds = ' + JSON.stringify(THEME_ORDER) + ';\n');
