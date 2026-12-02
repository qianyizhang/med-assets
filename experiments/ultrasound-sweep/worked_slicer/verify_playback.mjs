import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [root, requestPath, output, verificationMode] = process.argv.slice(2);
const functionalOnly = verificationMode === '--functional-only';
const timingOnly = verificationMode === '--timing-only';
const json = async path => JSON.parse(await readFile(path, 'utf8'));
const { browser: spec, visits, controls, heldControls = [], addedRoutes } = await json(requestPath);
const routes = await json(join(root, 'routes.json'));
const hash = value => createHash('sha256').update(value).digest('hex');
const { chromium } = await import(pathToFileURL(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || spec.module));
const server = createServer(async (request, response) => {
  try {
    const route = new URL(request.url, 'http://localhost').pathname;
    const claim = Object.hasOwn(routes, route) && routes[route];
    if (!claim) throw Error('Undeclared route');
    const name = decodeURIComponent(route) + (route.endsWith('/') ? 'index.html' : '');
    response.setHeader('Content-Type', claim.mediaType);
    response.end(await readFile(join(root, name)));
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:' + server.address().port;
const saved = (route, chapter, frame) => `${origin}${route}?chapter=${chapter}&frame=${frame}#exam`;
const paneFor = page => page.frameLocator('#player iframe');
const options = {viewport: {width: spec.viewport[0], height: spec.viewport[1]}, deviceScaleFactor: spec.dpr};
const servedRoutes = {};

async function readSaved(pane, position) {
  const scan = pane.locator('#scan');
  await scan.waitFor();
  await pane.locator('#position').evaluate((seek, value) => new Promise((resolve, reject) => {
    const deadline = performance.now() + 5000;
    const poll = () => {
      if (Number(seek.value) === value) resolve();
      else if (performance.now() > deadline) reject(Error('Saved frame did not open at ' + location.href));
      else requestAnimationFrame(poll);
    };
    poll();
  }), position);
  const result = await scan.evaluate(canvas => JSON.parse(canvas.dataset.evidence));
  assert.equal(result.frame, position);
  return result;
}

function comparable(actual, expected, label) {
  if (typeof expected === 'number') {
    assert.ok(Math.abs(actual - expected) < 1e-9, label);
  } else if (expected && typeof expected === 'object') {
    assert.deepEqual(Object.keys(actual).sort(), Object.keys(expected).sort(), label);
    for (const key of Object.keys(expected)) comparable(actual[key], expected[key], `${label}/${key}`);
  } else {
    assert.equal(actual, expected, label);
  }
}

function checkCalipers(actual, cut, label) {
  if (cut.toleranceMm === undefined) {
    comparable(actual, cut.calipers, label);
    return undefined;
  }
  assert.ok([0.5, 1.5].includes(cut.toleranceMm), label);
  assert.deepEqual(Object.keys(actual).sort(), Object.keys(cut.calipers).sort(), label);
  return Object.fromEntries(Object.entries(cut.calipers).map(([id, reference]) => {
    const caliper = actual[id];
    assert.equal(caliper.status, 'measured', `${label}/${id}${caliper.reason ? ` · ${caliper.reason}` : ''}`);
    assert.equal(caliper.endpointsMm.length, 2);
    assert.equal(reference.endpointsMm.length, 2);
    const endpointsMm = caliper.endpointsMm.map(([x, y], index) => {
      const [u, v] = reference.endpointsMm[index];
      return Math.hypot(x - u, y - v);
    });
    const lengthMm = Math.abs(caliper.lengthMm - reference.lengthMm);
    assert.ok([...endpointsMm, lengthMm].every(error => error <= cut.toleranceMm), `${label}/${id}`);
    let perimeterMm;
    if ('perimeterMm' in reference) {
      perimeterMm = Math.abs(caliper.perimeterMm - reference.perimeterMm);
      assert.ok(caliper.contourMm?.length >= 3 && perimeterMm <= cut.toleranceMm, `${label}/${id}/circumference`);
    }
    return [id, {endpointsMm, lengthMm, ...(perimeterMm !== undefined && {perimeterMm})}];
  }));
}

async function served(context, route) {
  const response = await context.request.get(origin + route);
  assert.equal(response.status(), 200, route);
  const bytes = await response.body();
  assert.equal(bytes.length, routes[route].bytes, route);
  assert.equal(hash(bytes), routes[route].sha256, route);
  servedRoutes[route] = routes[route].sha256;
}

function checkWorkedEcho(actual, overlay, authored, visit) {
  const id = authored.id;
  const {mode, signal, view} = authored.echo;
  comparable(actual.contact, authored.pose.contact, id);
  comparable(actual.pose.right, authored.pose.width, id);
  comparable(actual.pose.down, authored.pose.beam, id);
  comparable(actual.pose.depth, authored.pose.fieldDepthMm, id);
  comparable(actual.motion, overlay.motion, id);
  comparable(actual.motion.phase, mode === 'doppler' ? 0 : authored.evidenceFrame % 20 / 20, id);
  assert.ok(!['collecting', 'unavailable', 'acquiring'].includes(actual.extension.status), id);
  assert.equal(actual.extension.status, overlay.extension.status, id);
  if (mode === 'section' || mode === 'diameter') {
    assert.ok(Object.values(actual.motion.chamberLoops).some(([wall, lumen]) => wall && lumen), id);
  }
  if (mode === 'color') {
    const color = actual.extension.color;
    assert.ok(color.visibleCells > 0 && color.scaleCmPerSec === 55, id);
    assert.equal(color.toward + color.away, color.visibleCells, id);
    comparable(color, overlay.extension.color, id);
  }
  if (authored.echo.measure === 'rv-fac') assert.equal(actual.extension.rvFac.fac, 54, id);
  if (authored.echo.measure === 'ivc-width') {
    assert.equal(actual.extension.ivc.collapse, 59, id);
    assert.equal(Math.round(actual.extension.ivc.expirationMm), 17, id);
    assert.equal(Math.round(actual.extension.ivc.inspirationMm), 7, id);
  }
  if (visit.id === 'echo-limited') {
    if (mode === 'section') assert.ok(actual.motion.calcificLoops > 0, id);
    else {
      assert.equal(actual.extension.status, 'interrupted', id);
      assert.equal(actual.extension.reason, 'source-dropout', id);
      for (const field of ['peakMps', 'meanGradientMmHg', 'vtiCm', 'valveAreaCm2']) {
        assert.ok(!Object.hasOwn(actual.extension, field), id + '/' + field);
      }
    }
  }
  if (visit.id === 'echo-aortic-stenosis') {
    if (mode === 'section') assert.ok(actual.motion.calcificLoops > 0, id);
    if (mode === 'doppler' && signal === 'lvot') {
      assert.ok(Math.abs(actual.extension.vtiCm - 18.8) < .05, id);
    }
    if (mode === 'doppler' && view === 'right-parasternal') {
      assert.ok(Math.abs(actual.extension.peakMps - 4.54) < .005, id);
      assert.ok(Math.abs(actual.extension.vtiCm - 109.4) < .05, id);
      assert.equal(Math.round(actual.extension.meanGradientMmHg), 45, id);
    }
    if (mode === 'doppler' && view === 'a5c' && signal === 'aortic') {
      assert.ok(Math.abs(actual.extension.peakMps + 3.59) < .005, id);
    }
  }
}

async function probePixels(scan, probe, leak = false) {
  return scan.evaluate(async (canvas, {probe, leak}) => {
    const {linearRaster, scanPixel} = await import('../../mesh-slicer.js');
    const raster = linearRaster(probe.pose);
    const scale = Math.min(canvas.width / raster.columns, canvas.height / raster.rows);
    const offset = [(canvas.width - raster.columns * scale) / 2, (canvas.height - raster.rows * scale) / 2];
    const pen = canvas.getContext('2d');
    const read = points => points.map(point => {
      const [x, y] = scanPixel(raster, point).map((p, axis) => Math.round(p * scale + offset[axis]));
      return Array.from(pen.getImageData(x, y, 1, 1).data).slice(0, 3);
    });
    if (leak) {
      const [x, y] = scanPixel(raster, probe.hiddenSamples[0])
        .map((p, axis) => Math.round(p * scale + offset[axis]));
      pen.fillStyle = '#ff987f';
      pen.fillRect(x, y, 1, 1);
    }
    const echoes = (probe.stoneEchoSamples ?? []).map(point => {
      const [x, y] = scanPixel(raster, point).map((p, axis) => Math.round(p * scale + offset[axis]));
      return Math.max(...Array.from(pen.getImageData(x - 1, y - 1, 3, 3).data).filter((_, i) => i % 4 !== 3));
    });
    if (probe.interiorSamples) {
      return {
        interior: read(probe.interiorSamples), posterior: read(probe.posteriorSamples), adjacent: read(probe.adjacentSamples),
      };
    }
    return {hidden: read(probe.hiddenSamples), visible: read(probe.visibleSamples), echoes};
  }, {probe, leak});
}

async function checkSector(scan, pose, label) {
  const counts = await scan.evaluate(async (canvas, pose) => {
    const {linearRaster} = await import('../../mesh-slicer.js');
    const raster = linearRaster(pose);
    const {width, height} = canvas;
    const rgba = canvas.getContext('2d').getImageData(0, 0, width, height).data;
    const scale = Math.min(width / raster.columns, height / raster.rows);
    const offsetX = (width - raster.columns * scale) / 2;
    const offsetY = (height - raster.rows * scale) / 2;
    const pitch = raster.pitchMm / scale;
    const lens = pose.lensRadiusMm;
    const outer = lens + pose.fieldDepthMm;
    const half = pose.sectorHalfAngleDeg * Math.PI / 180;
    const margin = 2 * pitch;
    let leftWing = 0, rightWing = 0, outside = 0;
    for (let y = 0; y < height; y += 1) {
      const axial = lens + (y - offsetY - raster.origin[1] * scale) * pitch;
      for (let x = 0; x < width; x += 1) {
        const i = 4 * (y * width + x);
        if (Math.max(rgba[i], rgba[i + 1], rgba[i + 2]) <= 15) continue;
        const lateral = (x - offsetX - raster.origin[0] * scale) * pitch;
        const radius = Math.hypot(axial, lateral);
        const angle = Math.abs(Math.atan2(lateral, axial));
        const angleMargin = margin / Math.max(lens, radius);
        if (radius < lens - margin || radius > outer + margin || angle > half + angleMargin) outside += 1;
        if (radius > lens + margin && radius < outer - margin && angle < half - angleMargin) {
          if (lateral < -pose.fieldWidthMm / 2 - margin) leftWing += 1;
          if (lateral > pose.fieldWidthMm / 2 + margin) rightWing += 1;
        }
      }
    }
    return {leftWing, rightWing, outside};
  }, pose);
  assert.equal(counts.outside, 0, `${label}: signal outside the declared sector`);
  assert.ok(counts.leftWing > 0 && counts.rightWing > 0, `${label}: sector clipped to rectangular width`);
  return counts;
}

function checkDoppler(evidence, chapter) {
  const {doppler} = chapter;
  const {station, colorOnly, expectedUnavailable} = doppler;
  const [side, ...words] = chapter.id.split('-');
  const segment = {
    'proximal-cca': 'cca-prox', 'distal-cca': 'cca-dist',
    'proximal-ica': 'ica-prox', 'distal-ica': 'ica-dist', 'distal-ica-retry': 'ica-dist',
    eca: 'eca', vertebral: 'vertebral', before: 'ica-prox', jet: 'ica-prox', beyond: 'ica-prox',
  }[words.join('-')];
  assert.equal(station.side, side, chapter.id);
  if (segment) {
    assert.ok(station.segment === segment ||
      (['before', 'jet', 'beyond'].includes(words.join('-')) && station.segment.startsWith('ica-')), chapter.id);
  }
  assert.ok(evidence, chapter.id);
  if (expectedUnavailable) {
    assert.equal(evidence.status, 'unavailable', chapter.id);
    assert.equal(evidence.measurements, null);
    return;
  }
  assert.equal(evidence.status, colorOnly ? 'color' : 'measured', chapter.id);
  assert.ok(['toward', 'away'].includes(evidence.direction), chapter.id);
  if (colorOnly) {
    assert.equal(evidence.measurements, null);
    return;
  }
  const {psvCmS, edvCmS} = evidence.measurements;
  assert.ok(evidence.angleDeg <= 60 + 1e-8, chapter.id);
  assert.ok(Math.abs(psvCmS - Math.max(...station.waveform.map(([, value]) => value))) < .5, chapter.id);
  assert.ok(Math.abs(edvCmS - station.waveform.at(-1)[1]) < .5, chapter.id);
}

async function checkCarotidRatios(page, config, rendered, visit) {
  const ratios = {};
  for (const [side, {cca, ica}] of Object.entries(config.dopplerRatios)) {
    const base = rendered[cca]?.doppler?.measurements?.psvCmS;
    const peaks = ica.map(id => rendered[id]?.doppler?.measurements?.psvCmS);
    const complete = Number.isFinite(base) && base > 0 && peaks.every(Number.isFinite);
    const expected = complete ? (Math.max(...peaks) / base).toFixed(2) : 'Withheld';
    const ratio = page.locator(`[data-carotid-ratio="${side}"]`);
    await ratio.filter({hasText: expected}).waitFor({state: 'attached'});
    assert.equal(await ratio.textContent(), expected);
    const strongest = await ratio.getAttribute('data-strongest-ica');
    assert.equal(strongest, complete ? ica[peaks.indexOf(Math.max(...peaks))] : null);
    ratios[side] = {readout: expected, strongest};
  }
  await page.locator('[data-impression-chapters]').waitFor();
  assert.equal(await page.locator('[data-impression-unavailable]').isVisible(), false);
  await page.locator('#impression').screenshot({path: join(output, `${visit.id}-report.png`)});
  return ratios;
}

function assertShadow(gray, overlay, chapter) {
  assert.ok(gray.hidden.length && gray.visible.length, `${chapter}: independent shadow samples missing`);
  assert.ok(gray.hidden.every(pixel => Math.max(...pixel) <= 12), `${chapter}: visible signal behind clavicle`);
  assert.deepEqual(overlay.hidden, gray.hidden, `${chapter}: overlay exposed hidden tissue`);
  assert.ok(overlay.visible.some(pixel => Math.max(...pixel) - Math.min(...pixel) > 12),
    `${chapter}: positive control did not show visible overlay tint`);
  if (gray.echoes.length) assert.ok(gray.echoes.some(value => value >= 100), `${chapter}: anterior stone echo unavailable`);
}

function assertCyst(samples, chapter) {
  const median = group => {
    assert.ok(samples[group].length > 0, `${chapter}: ${group} cyst probe missing`);
    const gray = samples[group].map(pixel => pixel[0]).sort((a, b) => a - b);
    return (gray[Math.floor((gray.length - 1) / 2)] + gray[Math.floor(gray.length / 2)]) / 2;
  };
  const interior = median('interior');
  const posteriorGain = median('posterior') - median('adjacent');
  assert.ok(interior <= 12, `${chapter}: interior median grayscale ${interior}`);
  assert.ok(posteriorGain >= 10, `${chapter}: posterior median gain ${posteriorGain}`);
  return {interior, posteriorGain};
}

async function checkComparison(context, page, authored, visit, expected) {
  const panel = page.locator('.pathology-exemplar').filter({has: page.locator(`iframe[data-src*="${authored.pathology.sceneSha256}"]`)});
  const frame = panel.frameLocator('iframe');
  await panel.locator('summary').click();
  const select = frame.locator('#state');
  await select.waitFor();
  const initial = await select.inputValue();
  const variants = await select.locator('option').evaluateAll(options => options.map(option => option.value));
  assert.equal(variants.length, 2);
  const scene = new URL(await panel.locator('iframe').getAttribute('src'), page.url());
  const sceneRoute = new URL(`scenes/${scene.searchParams.get('scene')}.json`, scene).pathname;
  await served(context, sceneRoute);
  const configuration = await (await context.request.get(origin + sceneRoute)).json();
  await Promise.all(Object.values(configuration.parts).map(part =>
    served(context, new URL(`../${part.path}`, scene).pathname)));
  assert.equal(configuration.initialState, initial);
  assert.match(configuration.states.find(state => state.id === initial).label, /smooth/i);
  const alternative = variants.find(id => id !== initial);
  assert.match(configuration.states.find(state => state.id === alternative).label, /irregular.*foci/i);
  const canvas = frame.locator('canvas');
  const orientation = await frame.locator('#view').inputValue();
  const before = hash(await canvas.screenshot());
  await select.selectOption(alternative);
  await canvas.evaluate(node => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  assert.equal(await canvas.getAttribute('data-position'), alternative);
  assert.equal(await frame.locator('#view').inputValue(), orientation);
  assert.notEqual(hash(await canvas.screenshot()), before, 'Companion switch did not change the model');
  const pane = paneFor(page);
  comparable((await readSaved(pane, authored.evidenceFrame)).calipers, expected.calipers, `${authored.id}/comparison`);
  assert.equal(await pane.locator('#value').textContent(), authored.measurement);
  assert.equal(await page.locator(`[data-measurement="${authored.id}"]`).textContent(), authored.measurement);
  assert.match(await page.locator('#impression').textContent(), /ACR TI-RADS 5, 7 points/);
  await page.screenshot({path: join(output, `${visit.id}-${authored.id}-comparison.png`)});
  return {scene: sceneRoute, initial, alternative};
}

async function checkVisit(context, page, visit) {
  const pane = paneFor(page);
  const rendered = {};
  let config;
  let heldImpression;
  for (const chapter of visit.chapters) {
    const url = saved(visit.route, chapter.id, chapter.frame);
    await page.goto(url);
    const actual = await readSaved(pane, chapter.frame);
    const expected = visit.cuts[chapter.id];
    const caliperErrors = checkCalipers(actual.calipers, expected, chapter.id);
    const record = JSON.parse(await pane.locator('#record').textContent());
    config = record.workedSlicer;
    const authored = config.chapters.find(value => value.id === chapter.id);
    for (const mark of authored.marks.filter(mark => mark.scene)) {
      const reference = expected.calipers[mark.id].sceneEndpointsMm;
      const actualEndpoints = actual.sceneCalipers?.[mark.id];
      assert.equal(actualEndpoints?.length, 2, `${chapter.id}/${mark.id}/3D endpoints`);
      for (const [index, point] of actualEndpoints.entries()) {
        assert.ok(Math.hypot(...point.map((coordinate, axis) => coordinate - reference[index][axis])) <= expected.toleranceMm,
          `${chapter.id}/${mark.id}/3D endpoint ${index}`);
      }
    }
    assert.equal(await page.locator('#reportEvidence li a').count(),
      visit.chapters.length + Object.keys(visit.heldChapters ?? {}).length);
    const reportLinks = await page.locator('#reportEvidence li a').evaluateAll(links => links.map(link => link.href));
    assert.equal(reportLinks.filter(link => link === url).length, 1, chapter.id);
    if (config.reportHold && !heldImpression) {
      const impression = page.locator('[data-impression-chapters]');
      await impression.waitFor();
      assert.equal(await impression.textContent(), record.impression);
      assert.equal(await impression.getAttribute('data-impression-chapters'), config.reportRequires.chapters.join(' '));
      assert.equal(await page.locator('[data-held-impression]').textContent(), config.reportHold);
      for (const [id, hold] of Object.entries(visit.heldChapters)) {
        assert.equal(await page.locator(`[data-held-evidence="${id}"]`).textContent(),
          `Ordinary acquisition. ${hold.reason}`);
      }
      const ordinary = page.getByRole('link', {name: 'Read the ordinary case impression'});
      const ordinaryLink = new URL(await ordinary.getAttribute('href'), url);
      const heldRoute = new URL(Object.values(visit.heldChapters)[0].route, url);
      assert.equal(ordinaryLink.pathname, heldRoute.pathname);
      assert.equal(ordinaryLink.hash, '#impression');
      heldImpression = true;
    }
    const report = page.locator(`[data-measurement="${chapter.id}"]`);
    const liveEchoReadout = authored.echo && authored.echo.mode !== 'section';
    if (authored.measurement || authored.doppler || authored.mmode || authored.ua || authored.marks.length
      || liveEchoReadout) {
      const readout = await pane.locator('#value').textContent();
      if (authored.measurement) assert.equal(readout, authored.measurement, JSON.stringify(actual.extension ?? actual.calipers));
      await report.filter({hasText: readout}).waitFor({state: 'attached'});
      assert.equal(await report.textContent(), readout);
    }
    if (authored.requiredParts?.length && !authored.measurement && !authored.doppler && !authored.mmode
      && !authored.ua && !authored.marks.length && !liveEchoReadout) {
      assert.equal(await report.textContent(), authored.observation);
    }
    const savedReport = await report.count() ? await report.textContent() : undefined;
    if (authored.ct) {
      const frame = authored.ct[chapter.frame];
      assert.equal(actual.source, frame.source);
      assert.equal(actual.sourceFrame, frame.frame);
      for (const raster of [frame.scan, frame.overlay]) {
        await served(context, new URL(raster, origin + visit.mediaRoute).pathname);
      }
    } else {
      for (const [part, section] of Object.entries(expected.sections)) assert.equal(actual.status[part], section.status);
    }
    const pose = pane.locator('#pose[data-scene-ready]');
    await pose.waitFor();
    if (authored.displayParts) {
      const names = config.parts.filter(part => authored.displayParts.includes(part.id)
        && !(part.displayOnly && (part.skin ?? part.id.startsWith('torso')))).map(part => part.label);
      assert.deepEqual(await pane.locator('#poseLegend li').allTextContents(), ['Imaging field', ...names], chapter.id);
    }
    const scan = pane.locator('#scan');
    const image = () => scan.evaluate(canvas => canvas.toDataURL());
    const gray = hash(await image());
    const probe = visit.shadows?.chapters[chapter.id];
    const fullShadow = probe?.fullShadow;
    const blockedGate = authored.doppler?.expectedUnavailable && authored.shadow && actual.doppler?.gate;
    const gateProbe = blockedGate && {pose: authored.pose,
      hiddenSamples: [[blockedGate.lateral, blockedGate.depth]], visibleSamples: []};
    const curvedRuntime = visit.runtimeRoutes && !authored.ct && authored.pose.lensRadiusMm;
    const graySector = curvedRuntime && await checkSector(scan, authored.pose, `${chapter.id}/grayscale`);
    const grayProbe = probe && await probePixels(scan, probe);
    const grayGate = gateProbe && await probePixels(scan, gateProbe);
    const cyst = visit.cysts?.chapters[chapter.id];
    const cystResult = cyst && assertCyst(await probePixels(scan, cyst), chapter.id);
    await page.screenshot({path: join(output, `${visit.id}-${chapter.id}-grayscale.png`)});
    await pane.locator('#overlay').click();
    const overlay = hash(await image());
    if (fullShadow) {
      assert.match(await pane.locator('#legend').textContent(), /No identifiable tissue/);
    } else if (!gateProbe) {
      assert.notEqual(gray, overlay, chapter.id);
    }
    const overlayState = await readSaved(pane, chapter.frame);
    comparable(overlayState.calipers, actual.calipers, `${chapter.id}/overlay`);
    if (authored.echo) checkWorkedEcho(actual, overlayState, authored, visit);
    if (authored.mmode) {
      const {part, depthMm, cycles, seconds} = authored.mmode;
      assert.equal(actual.extension?.status, 'measured', chapter.id);
      assert.equal(actual.extension.part, part);
      assert.ok(Math.abs(actual.extension.interfaceDepthMm - depthMm) <= .5, chapter.id);
      assert.equal(actual.extension.bpm, 60 * cycles / seconds);
      assert.ok(Math.abs(actual.extension.movementMm) < 1e-8);
      comparable(overlayState.extension, actual.extension, `${chapter.id}/M-mode overlay`);
    }
    if (authored.nuchal) {
      const {mark, skin, amnion, minimumGapMm, expectedGapMm} = authored.nuchal;
      assert.equal(actual.extension?.status, 'measured', chapter.id);
      assert.equal(actual.extension.skin, skin);
      assert.equal(actual.extension.amnion, amnion);
      assert.ok(actual.extension.clearanceMm >= minimumGapMm, chapter.id);
      assert.ok(Math.abs(actual.extension.clearanceMm - expectedGapMm) <= .5, chapter.id);
      assert.equal(actual.extension.lengthMm, actual.calipers[mark].lengthMm);
      comparable(overlayState.extension, actual.extension, `${chapter.id}/NT overlay`);
    }
    if (authored.ua) {
      const signal = actual.extension;
      assert.equal(signal.mode, 'UA PW', chapter.id);
      assert.equal(signal.site, authored.ua.site);
      assert.ok(signal.angleDeg <= 60 && signal.gate.planeErrorMm <= 1e-4, chapter.id);
      assert.equal(signal.status, authored.ua.interrupted ? 'unavailable' : 'measured');
      if (authored.ua.interrupted) {
        assert.equal(signal.reason, 'interrupted-envelope');
        assert.ok(!Object.hasOwn(signal, 'edv') && !Object.hasOwn(signal, 'psv'));
      } else {
        assert.equal(signal.edv, authored.ua.edv);
        assert.equal(signal.psv, authored.ua.psv);
        assert.equal(signal.cycles, authored.ua.cycles);
        assert.equal(signal.seconds, authored.ua.seconds);
      }
      comparable(overlayState.extension, signal, `${chapter.id}/UA overlay`);
    }
    if (chapter.id === config.growth?.chapter) {
      const weight = actual.extension;
      const [head, abdomen, femur] = ['hc', 'ac', 'fl'].map(key => {
        const source = config.growth[key];
        if (!source) return null;
        const measurement = rendered[source[0]]?.calipers[source[1]];
        return (measurement?.perimeterMm ?? measurement?.lengthMm) / 10;
      });
      const current = [head, abdomen, femur].every(Number.isFinite)
        ? Math.round(10 ** (1.326 + .0107 * head + .0438 * abdomen + .158 * femur - .00326 * abdomen * femur)) : null;
      assert.equal(weight.mode, 'Hadlock');
      assert.equal(weight.priorGrams, config.growth.priorGrams);
      assert.equal(weight.currentGrams, current);
      comparable(overlayState.extension, weight, `${chapter.id}/growth overlay`);
    }
    await page.screenshot({path: join(output, `${visit.id}-${chapter.id}.png`)});
    rendered[chapter.id] = {gray, overlay, ...actual, caliperErrors, savedReport};
    if (config.dopplerRatios && authored.doppler) {
      checkDoppler(actual.doppler, authored);
      checkDoppler(overlayState.doppler, authored);
      assert.deepEqual(overlayState.doppler.measurements, actual.doppler.measurements);
      assert.equal(actual.doppler.coloredPixels, 0, chapter.id);
      assert.equal(overlayState.doppler.coloredPixels > 0, !authored.doppler.expectedUnavailable, chapter.id);
      rendered[chapter.id].overlayDoppler = overlayState.doppler;
    }
    if (gateProbe) {
      const overlayGate = await probePixels(scan, gateProbe);
      assert.ok(grayGate.hidden.every(pixel => Math.max(...pixel) <= 12), chapter.id);
      assert.deepEqual(overlayGate.hidden, grayGate.hidden, `${chapter.id}: overlay leaked into the blocked gate`);
      rendered[chapter.id].blockedGate = {gray: grayGate.hidden, overlay: overlayGate.hidden};
    }
    if (curvedRuntime) {
      rendered[chapter.id].sector = {gray: graySector, overlay: await checkSector(scan, authored.pose, `${chapter.id}/overlay`)};
    }
    if (cyst) rendered[chapter.id].cyst = cystResult;
    if (probe) {
      const overlayProbe = await probePixels(scan, probe);
      const check = fullShadow ? (gray, overlay) => {
        assert.ok(gray.hidden.length && gray.hidden.every(pixel => Math.max(...pixel) <= 5), chapter.id);
        assert.deepEqual(overlay.hidden, gray.hidden, `${chapter.id}: overlay exposed hidden tissue`);
      } : (gray, overlay) => assertShadow(gray, overlay, chapter.id);
      check(grayProbe, overlayProbe);
      const leaking = await probePixels(scan, probe, true);
      assert.throws(() => check(grayProbe, leaking), /overlay exposed hidden tissue/);
      await pane.locator('#overlay').click();
      await pane.locator('#overlay').click();
      rendered[chapter.id].shadow = {gray: grayProbe, overlay: overlayProbe, leakedOutlineRejected: true};
    }
    if (visit.shadows?.report) {
      const impression = await page.locator('#impression').textContent();
      for (const line of visit.shadows.report.contains) assert.ok(impression.includes(line), line);
      for (const id of visit.shadows.report.omittedMeasurements) {
        assert.equal(await page.locator(`[data-measurement="${id}"]`).count(), 0, id);
      }
    }
    if (authored.id === 'thyroid-nodule-trans' || authored.id === 'thyroid-nodule-long') {
      rendered[chapter.id].comparison = await checkComparison(context, page, authored, visit, expected);
    }
    const before = hash(await pose.screenshot());
    await pose.focus();
    await pose.press('ArrowRight');
    await pose.evaluate(element => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    assert.notEqual(hash(await pose.screenshot()), before, `${chapter.id}: orbit did not change the pose`);
    await playTourStep(page);
    rendered[chapter.id].controls = {orbit: true, playback: true, reportLink: url};
  }
  const assets = new Set(config.parts.map(part => part.file));
  if (config.material.file) assets.add(config.material.file);
  for (const chapter of config.chapters) if (chapter.shadow) assets.add(chapter.shadow.file);
  await Promise.all(Array.from(assets, file => served(context, visit.mediaRoute + file)));
  for (const route of [visit.route, visit.route.replace(/\.html$/, '-sweep.html'),
    ...(visit.runtimeRoutes ?? [
      new URL(`../slicer-${visit.id}.js`, origin + visit.mediaRoute).pathname,
      new URL('../slicer-registered.js', origin + visit.mediaRoute).pathname,
      '/ultrasound-player/worked/tours/case-sweep-slicer.js',
    ]),
    '/ultrasound-player/worked/tours/worked-slicer-report.js',
    '/ultrasound-player/worked/mesh-slicer.js', '/ultrasound-player/worked/mesh-bmode.js']) {
    if (!Object.hasOwn(servedRoutes, route)) await served(context, route);
  }

  const carotidRatios = config.dopplerRatios ? await checkCarotidRatios(page, config, rendered, visit) : undefined;
  return {rendered, carotidRatios, heldImpression};
}

async function checkFallback(browser, visit, savedFrames, savedRatios) {
  const context = await browser.newContext(options);
  try {
    const page = await context.newPage();
    const pane = paneFor(page);
    const results = [];
    for (const sample of visit.fallback) {
      let missing = true;
      const path = url => url.pathname === visit.mediaRoute + sample.mesh;
      const block = route => missing ? route.fulfill({status: 404}) : route.continue();
      await context.route(path, block);
      await page.goto('about:blank');
      const healthy = sample.healthyVisit ? visits.find(row => row.id === sample.healthyVisit) : visit;
      await page.goto(saved(healthy.route, sample.healthy, sample.healthyFrame));
      checkCalipers((await readSaved(pane, sample.healthyFrame)).calipers, healthy.cuts[sample.healthy], sample.healthy);
      if (healthy !== visit) await page.goto(saved(visit.route, sample.affected, sample.frame));
      const report = page.locator(`[data-measurement="${sample.affected}"]`);
      await report.filter({hasText: /unavailable/}).waitFor({state: 'attached'});
      const headline = page.locator('[data-impression-chapters]');
      const scoped = await headline.count()
        && (await headline.getAttribute('data-impression-chapters')).split(' ').includes(sample.affected);
      const savedHeadline = scoped && await headline.textContent();
      if (scoped) {
        await page.locator('[data-impression-unavailable]').waitFor();
        assert.equal(await headline.isVisible(), false);
      }
      if (healthy === visit) await report.locator('..').locator('a').click();
      const affected = visit.chapters.find(chapter => chapter.id === sample.affected);
      const view = pane.locator('#view').filter({hasText: affected.title});
      await view.waitFor({state: 'attached'});
      assert.equal(await view.textContent(), affected.title);
      await pane.locator('#value').filter({hasText: /unavailable/}).waitFor();
      const failed = await readSaved(pane, sample.frame);
      const config = JSON.parse(await pane.locator('#record').textContent()).workedSlicer;
      const scanOnly = Object.keys(visit.cuts[sample.affected].calipers).length === 0;
      if (scanOnly) {
        assert.ok(Object.values(failed.status).includes('unavailable'));
      } else {
        assert.ok(Object.values(failed.calipers).some(caliper => caliper.status === 'unavailable'));
      }
      assert.equal(await report.textContent(), await pane.locator('#value').textContent());
      const affectedSides = Object.entries(config.dopplerRatios ?? {})
        .filter(([, {cca, ica}]) => [cca, ...ica].includes(sample.affected)).map(([side]) => side);
      for (const side of affectedSides) {
        assert.equal(await page.locator(`[data-carotid-ratio="${side}"]`).textContent(), 'Withheld');
      }
      missing = false;
      await pane.getByRole('button', {name: 'Retry missing anatomy'}).click();
      const authored = config.chapters.find(chapter => chapter.id === sample.affected);
      const expectedReport = savedFrames[sample.affected].savedReport;
      await report.filter({hasText: expectedReport}).waitFor({state: 'attached'});
      const restored = await readSaved(pane, sample.frame);
      if (authored.mmode) {
        assert.equal(failed.extension?.status, 'unavailable');
        comparable(restored.extension, savedFrames[sample.affected].extension, `${sample.affected}/M-mode retry`);
      }
      if (authored.nuchal) {
        assert.equal(failed.extension?.status, 'unavailable');
        comparable(restored.extension, savedFrames[sample.affected].extension, `${sample.affected}/NT retry`);
      }
      if (authored.ua) {
        assert.equal(failed.extension?.status, 'unavailable');
        comparable(restored.extension, savedFrames[sample.affected].extension, `${sample.affected}/UA retry`);
      }
      checkCalipers(restored.calipers, visit.cuts[sample.affected], `${sample.affected}/retry`);
      assert.equal(await report.textContent(), expectedReport);
      if (scanOnly) {
        assert.ok(authored.requiredParts.every(id => restored.status?.[id] !== 'unavailable'));
      } else {
        assert.equal(await report.textContent(), await pane.locator('#value').textContent());
      }
      assert.equal(new URL(page.url()).searchParams.get('chapter'), sample.affected);
      assert.equal(await pane.getByRole('button', {name: 'Retry missing anatomy'}).count(), 0);
      for (const side of affectedSides) {
        const output = page.locator(`[data-carotid-ratio="${side}"]`);
        assert.equal(await output.textContent(), savedRatios[side].readout);
        assert.equal(await output.getAttribute('data-strongest-ica'), savedRatios[side].strongest);
      }
      if (scoped) {
        await headline.waitFor();
        assert.equal(await headline.textContent(), savedHeadline);
        assert.equal(await page.locator('[data-impression-unavailable]').isVisible(), false);
      }
      results.push({mesh: sample.mesh, affected: sample.affected, failed: failed.calipers, restored: restored.calipers,
        ...(scoped && {reportSummaryRecovered: true}), recoveredRatios: affectedSides});
      await context.unroute(path, block);
    }
    return results;
  } finally {
    await context.close();
  }
}

async function playTourStep(page) {
  const timeline = page.locator('#tourPosition');
  const start = Number(await timeline.inputValue());
  const last = Number(await timeline.getAttribute('max'));
  const toggle = page.locator('#playTour');
  await toggle.click();
  await page.waitForFunction(({start, last}) => {
    const displayed = Number(document.querySelector('#tourPosition').dataset.displayed);
    return start === last ? displayed < start : displayed > start;
  }, {start, last});
  await toggle.click();
}

async function checkControls(page, cases) {
  const pane = paneFor(page);
  const checked = [];
  for (const control of cases) {
    const url = saved(control.route, control.id, control.frame);
    await page.goto(url);
    await page.waitForFunction(() => {
      const timeline = document.querySelector('#tourPosition');
      return timeline.dataset.displayed === timeline.value;
    });
    const scan = pane.locator('#scan, #scanCanvas').first();
    await scan.waitFor();
    const read = () => scan.evaluate(async node => {
      if (node instanceof HTMLCanvasElement) return node.toDataURL();
      await node.decode();
      return node.getAttribute('src');
    });
    assert.equal(Number(await pane.locator('#position').inputValue()), control.frame, url);
    assert.equal(hash(await read()), control.scanSha256, url);
    const link = await page.locator(`section[id="${control.id}"] .evidence a`).getAttribute('href');
    const chapterUrl = new URL(link, page.url());
    const savedUrl = new URL(url);
    assert.equal(chapterUrl.pathname + chapterUrl.search, savedUrl.pathname + savedUrl.search);
    const reportLinks = await page.locator('#reportEvidence li a').evaluateAll(items => items.map(item => item.href));
    const reportUrl = control.ordinaryRoute ? saved(control.ordinaryRoute, control.id, control.frame) : url;
    assert.equal(reportLinks.filter(href => href === reportUrl).length, 1, reportUrl);
    if (control.ordinaryRoute) {
      const heldLabel = page.locator('[data-held-evidence="' + control.id + '"]');
      assert.match(await heldLabel.textContent(), /^Ordinary acquisition\./);
    }
    if (control.held) {
      assert.match(await page.locator(`section[id="${control.id}"] [data-held-acquisition]`).textContent(),
        /^Original acquisition\./);
    }
    if (control.first) {
      const toggle = pane.locator('#overlay, #section').first();
      const pressed = await toggle.getAttribute('aria-pressed');
      const frame = await (await page.locator('#player iframe').elementHandle()).contentFrame();
      const id = await toggle.getAttribute('id');
      const ready = state => frame.waitForFunction(({id, state}) => {
        const button = document.getElementById(id);
        return !button.disabled && button.getAttribute('aria-pressed') === state;
      }, {id, state});
      await toggle.click();
      await ready(String(pressed !== 'true'));
      await toggle.click();
      await ready(pressed);
      assert.equal(hash(await read()), control.scanSha256, url + ' after overlay round trip');
      await playTourStep(page);
    }
    checked.push(control);
  }
  return checked;
}

async function timeScan(page, visit, chapter) {
  await page.goto(saved(visit.route.replace(/\.html$/, '-sweep.html'), chapter.id, chapter.frame));
  await readSaved(page, chapter.frame);
  await page.locator('#pose[data-scene-ready]').waitFor();
  const timings = await page.evaluate(async () => {
    const seek = document.querySelector('#position');
    const paint = document.querySelector('#scan').getContext('2d');
    const result = [];
    for (const overlay of [false, true]) {
      if (overlay) document.querySelector('#overlay').click();
      for (let pass = 0; pass <= 4; pass += 1) {
        for (let i = 0; i <= Number(seek.max); i += 1) {
          await new Promise(resolve => requestAnimationFrame(resolve));
          const start = performance.now();
          seek.value = String(pass % 2 ? Number(seek.max) - i : i);
          seek.dispatchEvent(new Event('input'));
          paint.getImageData(0, 0, 1, 1);
          if (pass) result.push({overlay, elapsed: performance.now() - start});
        }
      }
    }
    return result;
  });
  const values = timings.map(value => value.elapsed).sort((a, b) => a - b);
  const p50 = values[Math.ceil(.5 * values.length) - 1];
  const p95 = values[Math.ceil(.95 * values.length) - 1];
  const max = values.at(-1);
  console.log(`${visit.id}/${chapter.id}: p50 ${p50.toFixed(2)} ms, p95 ${p95.toFixed(2)} ms, max ${max.toFixed(2)} ms`);
  return {id: chapter.id, p50, p95, max, timings};
}

let browser;
try {
  browser = await chromium.launch({executablePath: process.env.MODEL_SURVEY_BROWSER || spec.executable, headless: true});
  assert.equal(browser.version(), spec.version);
  const context = await browser.newContext(options);
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const pin = {routesSha256: hash(await readFile(join(root, 'routes.json'))),
    requestSha256: hash(await readFile(requestPath))};
  const result = timingOnly ? await json(join(output, 'browser-functional.json'))
    : {chromium: browser.version(), visits: {}, servedRoutes, ...pin};
  if (timingOnly) {
    assert.equal(result.chromium, browser.version());
    assert.equal(result.routesSha256, pin.routesSha256);
    assert.equal(result.requestSha256, pin.requestSha256);
  } else {
    for (const route of addedRoutes ?? []) await served(context, route);
    for (const visit of visits) {
      const {rendered, carotidRatios, heldImpression} = await checkVisit(context, page, visit);
      result.visits[visit.id] = {saved: rendered, carotidRatios, heldImpression,
        fallback: await checkFallback(browser, visit, rendered, carotidRatios)};
      console.log(visit.id + ': ' + visit.chapters.length + ' saved chapters and missing-mesh retries passed');
    }
    result.controls = await checkControls(page, controls);
    result.heldControls = await checkControls(page, heldControls);
    console.log(result.controls.length + ' control chapters passed');
    if (result.heldControls.length) console.log(result.heldControls.length + ' held chapters replayed their ordinary acquisition');
  }
  for (const visit of functionalOnly ? [] : visits) {
    const timing = result.visits[visit.id].timing = [];
    for (const chapter of visit.chapters) timing.push(await timeScan(page, visit, chapter));
  }
  await writeFile(join(output, functionalOnly ? 'browser-functional.json' : 'browser.json'), JSON.stringify(result, null, 2) + '\n');
  assert.deepEqual(errors, []);
  for (const visit of Object.values(result.visits)) {
    if (functionalOnly) continue;
    assert.ok(visit.timing.every(run => run.p95 <= 16 && run.max <= 33), 'Idle-machine scan timing exceeded its budget');
    for (const run of visit.timing) {
      for (const overlay of [false, true]) {
        const samples = run.timings.filter(sample => sample.overlay === overlay).map(sample => sample.elapsed).sort((a, b) => a - b);
        assert.ok(samples[Math.ceil(.95 * samples.length) - 1] <= 16 && samples.at(-1) <= 33,
          `${run.id}: ${overlay ? 'overlay' : 'grayscale'} timing exceeded its budget`);
      }
    }
  }
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}
