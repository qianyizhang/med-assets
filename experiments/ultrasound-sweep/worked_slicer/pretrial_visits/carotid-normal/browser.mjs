import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {extname, resolve, sep} from 'node:path';

const [candidate, geometryPath, output] = process.argv.slice(2);
const geometry = JSON.parse(await readFile(geometryPath, 'utf8'));
await mkdir(output, {recursive: true});
const root = resolve(candidate);
const types = new Map([['.js', 'text/javascript'], ['.html', 'text/html'],
  ['.css', 'text/css'], ['.svg', 'image/svg+xml'], ['.json', 'application/json']]);
const http = createServer(async (request, response) => {
  try {
    const file = resolve(root, '.' + decodeURIComponent(new URL(request.url, 'http://localhost').pathname));
    assert.ok(file.startsWith(root + sep));
    response.setHeader('Content-Type', types.get(extname(file)) ?? 'application/octet-stream');
    response.end(await readFile(file));
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise(resolve => http.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:' + http.address().port;
const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE ?? 'playwright');
let browser;
const stations = [
  {id: 'carotid-normal', chapter: 'right-distal-cca', direction: 'away', velocities: [72, 16]},
  {id: 'carotid-plaque', chapter: 'right-jet', direction: 'toward', velocities: [207, 67]},
];
const pattern = '<script id="record" type="application/json">';
const saved = station => `${origin}/ultrasound-player/worked/tours/carotid/wave5c-${station.id}-sweep.html?chapter=${station.chapter}&frame=14#exam`;

async function measured(page) {
  const scan = page.locator('#scan[data-evidence]');
  await scan.waitFor();
  return scan.evaluate(c => JSON.parse(c.dataset.evidence).doppler);
}

async function checkColorPixels(page, remote, direction) {
  return page.evaluate(async ({remote, direction}) => {
    const {createScanPlane, linearRaster, prepareMeshShell, rasterizeSection, sliceMeshShell} =
      await import(remote + '/ultrasound-player/worked/mesh-slicer.js');
    const {dopplerDecorator} =
      await import(remote + '/ultrasound-player/worked/cases/vascular/wave5c-doppler.js');
    const {workedSlicer: config} = JSON.parse(document.querySelector('#record').textContent);
    const [chapter] = config.chapters;
    const plane = createScanPlane(chapter.pose, config.coordinates.voxelMm);
    const raster = linearRaster(plane);
    const sections = new Map();
    for (const part of config.parts) {
      const location = remote + '/ultrasound-player/worked/cases/vascular/' + config.mediaRoot + part.file;
      const mesh = await (await fetch(location)).arrayBuffer();
      const header = new Uint32Array(mesh, 0, 2);
      const [vertices, faces] = header;
      const coords = new Float32Array(mesh, 8, vertices * 3);
      const indices = new Uint32Array(mesh, 8 + vertices * 12, faces * 3);
      sections.set(part.id, sliceMeshShell(prepareMeshShell(coords, indices), plane));
    }
    const canvas = document.createElement('canvas');
    canvas.width = raster.columns;
    canvas.height = raster.rows;
    const context = canvas.getContext('2d');
    const original = context.drawImage;
    let alpha;
    context.drawImage = function capture(layer, ...args) {
      alpha = layer.getContext('2d').getImageData(0, 0, raster.columns, raster.rows).data;
      return original.call(this, layer, ...args);
    };
    const lumen = rasterizeSection(sections.get(chapter.doppler.lumen), raster);
    const plaque = chapter.doppler.plaque && rasterizeSection(sections.get(chapter.doppler.plaque), raster);
    const gray = new Uint8Array(lumen.length).fill(125);
    const inspect = () => {
      let count = 0, leaked = 0, wrongDirection = 0;
      for (let offset = 0; offset < lumen.length; offset += 1) {
        const i = 4 * offset;
        if (!alpha[i + 3]) continue;
        count += 1;
        if (!lumen[offset] || plaque?.[offset] || !gray[offset]) leaked += 1;
        if ((alpha[i] > alpha[i + 2]) !== (direction === 'toward')) wrongDirection += 1;
      }
      return {count, leaked, wrongDirection};
    };
    const decorate = dopplerDecorator();
    const sample = () => decorate({context, plane, chapter, frame: 14, overlay: true,
                                   result: {raster, sections, gray}});
    const ordinary = sample();
    const full = inspect();
    // A narrow vertical shadow to one side of the actual open gate keeps the
    // measurement alive and must remove color inside the otherwise patent lumen.
    for (let y = 0; y < raster.rows; y += 1) {
      gray.fill(0, y * raster.columns + 230, y * raster.columns + 247);
    }
    const partiallyHidden = sample();
    const clipped = inspect();
    const colorChapter = {...chapter, doppler: {...chapter.doppler, colorOnly: true}};
    const colorOnly = decorate({context, plane, chapter: colorChapter, frame: 14, overlay: true,
                                result: {raster, sections, gray}});
    const checkVisibility = dopplerDecorator();
    const playSamePose = () => checkVisibility({context, plane, chapter, frame: 14, overlay: true,
                                                 result: {raster, sections, gray}}).evidence;
    gray.fill(0);
    const hiddenFirst = playSamePose();
    gray.fill(125);
    const thenVisible = playSamePose();
    gray.fill(0);
    const hiddenAgain = playSamePose();
    return {ordinary: ordinary.evidence.coloredPixels, partiallyHidden: partiallyHidden.evidence.coloredPixels,
            full, clipped, colorOnly: colorOnly.evidence, samePose: [hiddenFirst, thenVisible, hiddenAgain]};
  }, {remote, direction});
}

async function exerciseNegative(context, station, mutate) {
  const page = await context.newPage();
  await page.route('**/wave5c-*-sweep.html?**', async route => {
    const response = await route.fetch();
    const original = await response.text();
    assert.match(original, /id="record"/);
    const start = original.indexOf(pattern) + pattern.length;
    const end = original.indexOf('</script>', start);
    const record = JSON.parse(original.slice(start, end));
    const [chapter] = record.workedSlicer.chapters;
    mutate(chapter);
    await route.fulfill({response, body: original.slice(0, start) + JSON.stringify(record) + original.slice(end)});
  });
  try {
    await page.goto(saved(station));
    const evidence = await measured(page);
    assert.equal(evidence.measurements, null);
    assert.equal(evidence.coloredPixels, 0);
    assert.match(await page.locator('#value').innerText(), /withheld/i);
    return {status: evidence.status, reason: evidence.reason};
  } finally {
    await page.close();
  }
}

const summary = {};
try {
  browser = await chromium.launch({executablePath: process.env.MODEL_SURVEY_BROWSER});
  assert.equal(browser.version(), '153.0.8010.12');
  const context = await browser.newContext({viewport: {width: 1280, height: 800}, deviceScaleFactor: 1});
  for (const station of stations) {
    const page = await context.newPage();
    await page.goto(saved(station));
    const plain = await measured(page);
    assert.equal(plain.status, 'measured');
    assert.equal(plain.direction, station.direction);
    assert.ok(Math.abs(plain.angleDeg - 58) < 1e-7);
    assert.equal(plain.coloredPixels, 0);
    assert.ok(plain.gate.planeErrorMm < 1e-7);
    const [peak, end] = station.velocities;
    assert.ok(Math.abs(plain.measurements.psvCmS - peak) < 1e-7);
    assert.ok(Math.abs(plain.measurements.edvCmS - end) < 1e-7);
    const reference = geometry.independentGateChordsMm[station.id];
    plain.chordMm.forEach((value, i) => assert.ok(Math.abs(value - reference[i]) < .001));

    await page.locator('#overlay').click();
    const color = await measured(page);
    assert.ok(color.coloredPixels > 1000);
    assert.deepEqual(color.measurements, plain.measurements);
    assert.match(await page.locator('#value').innerText(), new RegExp(station.direction + ' probe'));
    await page.screenshot({path: resolve(output, station.id + '.png')});
    const pixels = await checkColorPixels(page, origin, station.direction);
    assert.equal(pixels.full.count, pixels.ordinary);
    assert.equal(pixels.clipped.count, pixels.partiallyHidden);
    assert.ok(pixels.full.count > pixels.clipped.count && pixels.clipped.count > 0);
    assert.equal(pixels.full.leaked + pixels.clipped.leaked + pixels.full.wrongDirection
                 + pixels.clipped.wrongDirection, 0);
    assert.equal(pixels.colorOnly.status, 'color');
    assert.equal(pixels.colorOnly.measurements, null);
    assert.equal(pixels.colorOnly.spectrum, undefined);
    assert.equal(pixels.colorOnly.coloredPixels, pixels.clipped.count);
    assert.deepEqual(pixels.samePose.map(({status}) => status), ['unavailable', 'measured', 'unavailable']);
    assert.deepEqual(pixels.samePose.map(({coloredPixels}) => coloredPixels), [0, pixels.full.count, 0]);
    assert.deepEqual(pixels.samePose.map(({reason}) => reason), ['Gate is obscured', null, 'Gate is obscured']);

    const timing = await page.evaluate(async () => {
      const seek = document.querySelector('#position');
      const samples = [];
      for (let i = 0; i < 45; i += 1) {
        await new Promise(requestAnimationFrame);
        seek.value = i % 25;
        const start = performance.now();
        seek.dispatchEvent(new Event('input'));
        document.querySelector('#scan').getContext('2d').getImageData(250, 240, 1, 1);
        if (i >= 5) samples.push(performance.now() - start);
      }
      samples.sort((a, b) => a - b);
      return { count: samples.length, p95Ms: samples[37], maxMs: samples.at(-1) };
    });
    assert.ok(timing.p95Ms <= 16 && timing.maxMs <= 33, JSON.stringify(timing));
    const negatives = {};
    negatives.outside = await exerciseNegative(context, station, chapter => {
      chapter.doppler.gateVoxel = chapter.doppler.gateVoxel.map((value, i) => value + chapter.pose.beam[i] * 9);
    });
    assert.match(negatives.outside.reason, /outside lumen/);
    negatives.angle = await exerciseNegative(context, station, chapter => {
      const center = chapter.doppler.gateVoxel;
      chapter.doppler.centerlineVoxel = [center, center.map((value, i) => value + chapter.pose.width[i])];
    });
    assert.match(negatives.angle.reason, /60°/);
    negatives.alias = await exerciseNegative(context, station, chapter => { chapter.doppler.prfHz = 900; });
    assert.equal(negatives.alias.status, 'aliased');
    assert.match(negatives.alias.reason, /aliases/);
    summary[station.id] = {
      angle: plain.angleDeg, direction: plain.direction, velocities: plain.measurements,
      gateChordMm: plain.chordMm, independentGateChordMm: reference,
      coloredPixels: color.coloredPixels, pixels, timing, negatives,
    };
    await page.close();
  }

  const station = stations[1];
  const recovery = await context.newPage();
  const mesh = '**/wave5c-doppler-right/vessel-lumen.mesh';
  await recovery.route(mesh, route => route.fulfill({status: 503}));
  await recovery.goto(saved(station));
  await recovery.locator('#scan[data-evidence]').waitFor();
  assert.equal((await measured(recovery)).status, 'unavailable');
  assert.match(await recovery.locator('#value').innerText(), /unavailable|withheld/i);
  await recovery.unroute(mesh);
  await recovery.getByRole('button', {name: 'Retry missing anatomy'}).click();
  await recovery.waitForFunction(() =>
    JSON.parse(document.querySelector('#scan').dataset.evidence || '{}')?.doppler?.status === 'measured');
  assert.deepEqual((await measured(recovery)).measurements, summary[station.id].velocities);
  summary[station.id].retry = 'missing lumen withheld; recovered identical velocities';
  const ratio = await recovery.evaluate(async remote => {
    const {icaCcaRatio} = await import(remote + '/ultrasound-player/worked/cases/vascular/wave5c-duplex.js');
    const right = [['cca-dist', 60], ['ica-prox', 108], ['ica-mid', 84], ['ica-dist', 72]]
      .map(([segment, psvCmS]) => ({segment, side: 'right', measurements: {psvCmS}}));
    const opposite = {segment: 'ica-mid', side: 'left', measurements: {psvCmS: 900}};
    return {
      complete: icaCcaRatio([...right, opposite], 'right'),
      incomplete: icaCcaRatio(right.slice(0, -1), 'right'),
    };
  }, origin);
  assert.equal(ratio.complete.ratio, 1.8);
  assert.equal(ratio.complete.numeratorSegment, 'ica-prox');
  assert.equal(ratio.incomplete, null);
  summary.icaCcaRatio = {pilot: 'held: selected readings belong to different visits', syntheticFixture: ratio};
  await writeFile(resolve(output, 'browser-review.json'), JSON.stringify(summary, null, 2) + '\n');
  console.log(JSON.stringify(summary));
} finally {
  await browser?.close();
  await new Promise(resolve => http.close(resolve));
}
