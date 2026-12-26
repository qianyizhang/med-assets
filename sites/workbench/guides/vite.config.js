import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {readdirSync, readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {defineConfig} from 'vite';
import {messages} from './messages.js';
import {dragKeys, zoomKey} from './shortcuts.js';

// Inline both languages so the guide is readable while the entry module downloads.
function openingKeys(rows) {
  const escape = text => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('"', '&quot;');
  function localized(id, tag) {
    const {en, zh} = messages[id];
    return `<${tag} data-zh="${escape(zh)}">${escape(en)}</${tag}>`;
  }
  return rows.map(([key, label]) =>
    (messages[key] ? localized(key, 'kbd') : `<kbd>${key}</kbd>`) + localized(label, 'span')
  ).join('');
}

// Match the baker's ordered module digest, including relative dependencies.
const engine = fileURLToPath(new URL('../../../packages/ultrasound-runtime/volumetric/', import.meta.url));
const hash = data => createHash('sha256').update(data).digest('hex');
const renderer = hash(readdirSync(engine).filter(name => name.endsWith('.js')).sort()
  .map(name => hash(readFileSync(join(engine, name)))).join(''));
const fidelity = hash(renderer + readdirSync(join(engine,'fidelity')).filter(name => name.endsWith('.js')).sort()
  .map(name => hash(readFileSync(join(engine,'fidelity', name)))).join(''));
const selection = JSON.parse(readFileSync(join(engine, '../regional/guided-studies.json')));
if (fidelity !== selection.renderer) throw Error('Review regional renderer changes against the selected study before building.');

export default defineConfig(({mode}) => ({
  resolve: mode === "portable" ? {alias: {"@guides/viewer": process.env.GUIDES_VIEWER}} : {},
  base: mode === "portable" ? "./" : "/",
  build: mode === "diagnostics" || mode === "portable" ? {} : {
    rollupOptions: { input: ['index.html', 'scanner/index.html'].map(
      name => fileURLToPath(new URL(name, import.meta.url))) },
  },
  define: {
    'import.meta.env.GUIDES_STUDY': JSON.stringify(mode === 'portable' && process.env.GUIDES_CANDIDATE || ''),
    'import.meta.env.VITE_FIDELITY_RENDERER': JSON.stringify(fidelity),
    'import.meta.env.VITE_VOLUMETRIC_RENDERER': JSON.stringify(renderer),
  },
  plugins: [{
    name: 'opening-shortcuts',
    transformIndexHtml(html) {
      return html
        .replace('<!-- camera-keys -->', openingKeys([dragKeys.orbit, dragKeys.pan, zoomKey]))
        .replace('<!-- probe-keys -->', openingKeys([dragKeys.move, dragKeys.tilt, dragKeys.roll]));
    },
  }, {
    name: 'learner-limitations',
    enforce: 'pre',
    load(id) {
      if (mode !== 'portable' || !process.env.GUIDES_CANDIDATE ||
          id !== fileURLToPath(new URL('./known-issues.json', import.meta.url))) return
      const issues = JSON.parse(readFileSync(id, 'utf8'))
      return JSON.stringify(Object.fromEntries(Object.entries(issues).map(([key, {summary}]) => [key, {summary}])))
    },
  }, {
    name: 'workbench-bundle-receipt',
    generateBundle() {
      this.emitFile({type: 'asset', fileName: 'assets/volumetric-renderer.txt', source: renderer});
      this.emitFile({type: 'asset', fileName: 'assets/fidelity-renderer.txt', source: fidelity});
    },
    async writeBundle({dir}, bundle) {
      const hashes = {};
      for (const name of Object.keys(bundle).sort()) {
        const bytes = await readFile(join(dir, name));
        hashes[name] = createHash('sha256').update(bytes).digest('hex');
      }
      await writeFile(join(dir, '.bundle-sha256.json'), JSON.stringify(hashes));
    },
  }],
}));
