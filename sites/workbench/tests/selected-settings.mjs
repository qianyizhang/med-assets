import guided from '../app/src/guided-studies.json' with {type:'json'};
// Replay accepted settings in the candidate engine without moving decisions across bundles.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, readdir} from 'node:fs/promises';
import cardiac from '../app/src/cardiac.json' with {type:'json'};
import registered from '../app/src/consolidated.json' with {type:'json'};

const [baseline, candidate] = process.argv.slice(2,4).map(value => new URL(value));
const hash = data => createHash('sha256').update(data).digest('hex');
async function read(url, path) {
  assert.equal(url.protocol, 'http:');
  assert.equal(url.hostname, '127.0.0.1');
  const response = await fetch(new URL(path, url), {redirect:'error'});
  assert.equal(response.status, 200, path);
  return Buffer.from(await response.arrayBuffer());
}
async function volume(url) {
  const session = JSON.parse(await read(url, '/api/session'));
  assert.equal(session.writable, false);
  const bytes = await read(url, '/api/volumetric');
  assert.equal(hash(bytes), session.volumetric);
  const manifest = JSON.parse(bytes);
  assert.equal(manifest.renderer, session.player);
  return {manifest, session};
}

const issued = await volume(baseline);
const {manifest, session} = await volume(candidate);
const heartStudy=process.argv[4]==='--cardiac';
assert.ok((heartStudy?[cardiac.bundle,guided.cardiac]:[registered.bundle,guided.combined]).includes(session.volumetric),'Mount the registered combined volume');
const report = JSON.parse(await read(baseline, '/api/qualification'));
assert.equal(report.reviewWritable, false);
assert.equal(report.bundle, issued.session.volumetric);
assert.equal(report.renderer, issued.session.player);
const accepted = report.views.filter(row => row.gates.G8 === 'PASS');
assert.equal(accepted.length, 3, 'Expected the three accepted baseline pilots');
const pilots = new Map(accepted.map(row => [row.viewId, row]));
const old = new Map(issued.manifest.presets.map(item => [item.id, item]));
assert.equal(old.size, manifest.presets.length);
let changed = 0;
const trials = [];
for (const item of manifest.presets) {
  const prior = old.get(item.id);
  assert.ok(prior, item.id);
  const expected = {...prior};
  if (heartStudy && /^pregnancy-mid-normal--(lvot|rvot)$/.test(item.id)) {
    const {displayZoomWindowMm, ...axes} = cardiac.outflows[item.id.split('--')[1]];
    assert.deepEqual(axes.contact, old.get('pregnancy-mid-normal--lvot').pose.contact);
    expected.pose = {...prior.pose, ...axes};
    expected.console = {...prior.console, ...cardiac.outflowConsole};
    assert.deepEqual(item.displayZoomWindowMm, displayZoomWindowMm);
  }
  for (const key of ['regionId','pose','console','windowMm','seed','variantId','patchId','phase']) {
    assert.deepEqual(item[key], expected[key], item.id + ' ' + key);
  }
  if (manifest.schemaVersion === 1) assert.deepEqual(item.prior, prior.capture, item.id);
  else {
    assert.equal(item.prior, undefined, item.id);
    assert.equal(item.reviewOpening, undefined, item.id);
  }
  if (item.capture.sha256 !== prior.capture.sha256) {
    assert.ok(!pilots.has(item.id) && (item.interruptedReceiver ||
      (!item.variantId && ['pregnancy-first','pregnancy-mid','pregnancy-late'].includes(item.regionId))),
      'Unexpected saved scan change: ' + item.id);
    changed++;
  }
  const row = pilots.get(item.id);
  if (!row) continue;
  assert.equal(row.selection.state, 'current');
  const settings = row.selection.settings;
  for (const key of ['seed','variantId','patchId']) assert.equal(settings[key], item[key], key);
  assert.ok(!settings.analytic);
  const scan = row.media.find(m => m.kind === 'scan');
  assert.equal(scan?.state, 'verified');
  assert.equal(hash(await read(baseline, '/selected/'+scan.sha256)), scan.sha256);
  trials.push({id:item.id, settings, expected:scan.sha256});
}
assert.equal(trials.length, accepted.length);

// Load exactly the source modules named by this renderer. The mounted Workbench
// serves and verifies each requested volume payload but never receives a selection.
const modules = new Map();
async function sources(prefix) {
  const root = new URL('../../../packages/ultrasound-runtime/volumetric/'+prefix, import.meta.url);
  let pins = '';
  for (const name of (await readdir(root)).filter(n => n.endsWith('.js')).sort()) {
    const data = await readFile(new URL(name, root));
    modules.set('/runtime/'+prefix+name, data);
    pins += hash(data);
  }
  return pins;
}
assert.equal(hash(hash(await sources('')) + await sources('fidelity/')), manifest.renderer);
const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({executablePath:process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox:true, args:['--disable-background-networking','--use-angle=metal']});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', route => {
    const {origin, pathname} = new URL(route.request().url());
    if (origin !== candidate.origin) return route.abort();
    if (pathname === '/') return route.fulfill({contentType:'text/html', body:'<!doctype html>'});
    if (modules.has(pathname)) return route.fulfill({contentType:'text/javascript', body:modules.get(pathname)});
    if (pathname.startsWith('/volumetric/')) return route.continue();
    return route.abort();
  });
  await page.goto(candidate.origin);
  for (const {id, settings, expected} of trials) {
    const preset = manifest.presets.find(item => item.id === id);
    const region = manifest.regions.find(row => row.id === preset.regionId);
    const png = await page.evaluate(async ({region, settings}) => {
      const api = await import('/runtime/index.js');
      const {FidelityEngine} = await import('/runtime/fidelity/engine.js');
      const canvas = document.createElement('canvas');
      const engine = new FidelityEngine(canvas);
      const url = path => '/volumetric/'+path;
      try {
        const field = settings.variantId ? region.variants.find(v => v.id === settings.variantId) : region;
        if (!field || field.details?.length) throw new Error('Expected a base or variant pilot field');
        const base = await api.loadVolume(url(field.volumeStem));
        const skin = await Promise.all((field.skinMeshes ?? region.skinMeshes).map(async path =>
          api.parsePackedMesh(await (await fetch(url(path))).arrayBuffer())));
        const patch = settings.patchId ? region.patches.find(p => p.id === settings.patchId) : null;
        if (settings.patchId && !patch) throw new Error('Missing pilot patch');
        const patches = patch ? {[patch.id]:await api.loadVolume(url(patch.stem))} : {};
        const lesion = patch ? {type:5, patchId:patch.id, center:patch.center, size:patch.size} : undefined;
        engine.installDetails('pilot', base, skin, patches, []);
        engine.setSeed(settings.seed);
        engine.draw('pilot', api.orient(settings.pose), settings.console, lesion,
          {windowMm:settings.windowMm, gland:region.gland, fine:region.fine});
        return canvas.toDataURL('image/png').split(',')[1];
      } finally { engine.dispose(); }
    }, {region,settings});
    assert.equal(hash(Buffer.from(png,'base64')), expected, id);
  }
  assert.deepEqual(errors, []);
  console.log('Presets checked', old.size, 'changed scans', changed, 'exact selected replays', trials.length);
} finally { await browser.close(); }
