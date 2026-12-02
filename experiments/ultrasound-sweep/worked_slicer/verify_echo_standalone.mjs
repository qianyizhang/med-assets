import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {dirname, join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {heartFrame, heartSection, probePlane} from '../cardiac/heart-geometry.js';
import {BMODE_RASTER, bmodeCalibration} from '../cardiac/heart-poses.js';
import {BEAT_SECONDS} from '../cardiac/measure/protocol.js';
import {chamberTrace as sourceTrace} from '../cardiac/measure/sections.js';

const [candidateRoot, browserPin, dispatchPin, output, mode] = process.argv.slice(2);
const functional = mode === '--functional-only';
assert.ok(candidateRoot && browserPin && dispatchPin && output && (functional || mode === '--timing-only'),
  'usage: node verify_echo_standalone.mjs CANDIDATE_ROOT BROWSER_PIN DISPATCH_PIN OUTPUT --functional-only|--timing-only');
const entry = '/ultrasound-player/wave5e/cardiac/';
const lvRoute = entry + 'registered/meshes/lv-lumen.mesh';
const cageRoute = entry + 'torso/bones.raw';
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const loadJson = async path => JSON.parse(await readFile(path, 'utf8'));
const waveRoot = resolve(dirname(dispatchPin), '../..');
const baselineDir = join(waveRoot, 'baseline');
const routesRaw = await readFile(join(candidateRoot, 'routes.json'));
const routes = JSON.parse(routesRaw);
const {browser: profile} = await loadJson(browserPin);
const dispatchRaw = await readFile(dispatchPin);
const dispatch = JSON.parse(dispatchRaw);
const viewIds = Object.keys(dispatch.windows);
assert.equal(viewIds.length, 17);
assert.equal(dispatch.isolatedEntry, entry);
assert.equal(profile.version, '153.0.8010.12');
assert.deepEqual(profile.viewport, [1280, 800]);
assert.equal(profile.dpr, 1);
for (const route of [entry, lvRoute, cageRoute, entry + 'registered/geometry-bindings.json']) {
  assert.ok(routes[route], 'Candidate is missing route ' + route);
}

const served = new Map();
const serverErrors = [];
const server = createServer(async (request, response) => {
  try {
    const route = new URL(request.url, 'http://127.0.0.1').pathname;
    const claim = Object.hasOwn(routes, route) && routes[route];
    if (!claim) {
      response.writeHead(404).end();
      return;
    }
    const file = decodeURIComponent(route) + (route.endsWith('/') ? 'index.html' : '');
    const bytes = await readFile(join(candidateRoot, file));
    if (!served.has(route)) {
      assert.equal(bytes.length, claim.bytes, route);
      assert.equal(digest(bytes), claim.sha256, route);
      served.set(route, claim.sha256);
    }
    response.setHeader('Content-Type', claim.mediaType);
    response.end(bytes);
  } catch (error) {
    serverErrors.push(error.message);
    response.writeHead(500).end();
  }
});
await new Promise(resolveListening => server.listen(0, '127.0.0.1', resolveListening));
const origin = 'http://127.0.0.1:' + server.address().port;
const saved = view => origin + entry + '?view=' + view;
const {chromium} = await import(pathToFileURL(profile.module));
const options = {viewport: {width: 1280, height: 800}, deviceScaleFactor: 1, reducedMotion: 'reduce'};
const errors = [];
const documentCanvas = page => page.locator('#section');
const byId = (page, id) => page.locator('#' + id);
const click = (page, label) => page.getByRole('button', {name: label, exact: true}).click();
const area = loop => {
  let total = 0;
  for (let i = 0; i < loop.length; i++) {
    const a = loop[i], b = loop[(i + 1) % loop.length];
    total += a[0] * b[1] - b[0] * a[1];
  }
  return Math.abs(total) / 2;
};
const closeVector = (actual, expected, tolerance, label) => {
  assert.equal(actual?.length, expected.length, label);
  const delta = Math.hypot(...actual.map((value, i) => value - expected[i]));
  assert.ok(delta <= tolerance, `${label}: ${delta}`);
  return delta;
};
const near = (actual, expected, tolerance, label) => {
  assert.ok(Math.abs(actual - expected) <= tolerance, `${label}: expected ${expected}, received ${actual}`);
};

function watch(page) {
  page.on('pageerror', error => errors.push(error.message));
  return page;
}

async function open(page, view) {
  await page.goto(saved(view));
  await page.waitForFunction(() => ['ready', 'unavailable'].includes(document.querySelector('#section')?.dataset.acquisitionStatus)
    && window.echoAcquisition);
  assert.deepEqual(await page.evaluate(() => [innerWidth, innerHeight, devicePixelRatio]), [1280, 800, 1]);
}

const snap = page => page.evaluate(() => window.echoAcquisition.snapshot());
async function readAcquisition(page, {view, phase, tilt} = {}) {
  await page.waitForFunction(({view, phase, tilt}) => {
    const state = window.echoAcquisition.snapshot();
    return state.acquisition && state.acquisition.status !== 'loading' && (view === undefined || state.viewId === view)
      && (phase === undefined || Math.abs(state.phase - phase) < 1e-8)
      && (tilt === undefined || state.tilt === tilt);
  }, {view, phase, tilt});
  return snap(page);
}

async function seek(page, phase) {
  await byId(page, 'phase').fill(String(Math.round(phase * 1000)));
  return readAcquisition(page, {phase});
}

async function selectView(page, view) {
  await byId(page, 'window').selectOption(view);
  return readAcquisition(page, {view, tilt: 0});
}

async function toggleOverlay(page, on) {
  const button = byId(page, 'overlay');
  if ((await button.getAttribute('aria-pressed')) !== String(on)) await button.click();
  assert.equal(await button.getAttribute('aria-pressed'), String(on));
}

const cutHash = ({cut}) => digest(JSON.stringify([cut.chambers, cut.valveCuts, cut.muscleCuts]));
const canvasData = canvas => canvas.evaluate(element => element.toDataURL('image/png'));
const pixelHash = async canvas => digest(await canvasData(canvas));
const pngData = data => Buffer.from(data.split(',')[1], 'base64');
const settlePaint = page => page.evaluate(() => new Promise(resolveFrame => requestAnimationFrame(() => requestAnimationFrame(resolveFrame))));

async function screenEvidence(canvas) {
  const result = await canvas.evaluate(element => {
    const {width, height} = element;
    const data = element.getContext('2d').getImageData(0, 0, width, height).data;
    let grayscale = 0, colored = 0, peak = 0;
    for (let y = 0; y < height; y += 2) {
      for (let x = 0; x < width; x += 2) {
        const pixel = 4 * (y * width + x);
        const low = Math.min(data[pixel], data[pixel + 1], data[pixel + 2]);
        const high = Math.max(data[pixel], data[pixel + 1], data[pixel + 2]);
        if (high > 25 && high - low < 3) grayscale++;
        if (high > 25 && high - low > 18) colored++;
        peak = Math.max(peak, high);
      }
    }
    return {width, height, grayscale, colored, peak};
  });
  assert.ok(result.width > 300 && result.height > 250 && result.grayscale > 60 && result.peak > 45,
    'Expected actual echo pixels: ' + JSON.stringify(result));
  return {...result, sha256: await pixelHash(canvas)};
}

function withinFan([x, y], plane) {
  return y > 5 && Math.hypot(x, y) < plane.depth && Math.abs(Math.atan2(x, y)) < plane.halfAngle;
}

function visibleCuts(cut, plane) {
  const visible = new Set();
  for (const [name, subject] of Object.entries(cut.chambers)) {
    if (subject.lumen.some(loop => area(loop) > 2 && loop.some(point => withinFan(point, plane)))) visible.add(name);
  }
  for (const {name, points} of cut.valveCuts) {
    if (points.some(point => withinFan(point, plane))) visible.add(name);
  }
  if (cut.muscleCuts.some(points => points.some(point => withinFan(point, plane)))) visible.add('papillary');
  return [...visible];
}

function projectPointOnEdge(point, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const length2 = dx * dx + dy * dy;
  const t = length2 && Math.min(1, Math.max(0, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / length2));
  return Math.hypot(point[0] - a[0] - t * dx, point[1] - a[1] - t * dy);
}

function contourP95(actual, reference) {
  const nearestDistances = (from, to) => from.flatMap(loop => loop.map(point => Math.min(...to.flatMap(path =>
    path.map((a, i) => projectPointOnEdge(point, a, path[(i + 1) % path.length]))))));
  const distances = nearestDistances(actual, reference).concat(nearestDistances(reference, actual)).sort((a, b) => a - b);
  assert.ok(distances.length > 12);
  return distances[Math.ceil(.95 * distances.length) - 1];
}

function checkAcquired(state, view, phase, chest) {
  const label = `${view}@${phase}`;
  assert.equal(state.viewId, view);
  near(state.phase, phase, 1e-8, label);
  assert.equal(state.tilt, 0);
  assert.equal(state.variant, 'normal');
  assert.equal(state.acquisition.status, 'ready', label + ': ' + JSON.stringify(state.acquisition));
  assert.deepEqual(state.acquisition.missing, [], label + ' missing governed anatomy');
  const {plane, cut, renderIds, torso} = state;
  const exact = chest.plane;
  for (const axis of ['origin', 'right', 'down', 'normal']) closeVector(plane[axis], exact[axis], 1e-8, label + '/' + axis);
  near(plane.depth, exact.depth, 1e-8, label + '/depth');
  near(plane.halfAngle, exact.halfAngle, 1e-8, label + '/half angle');
  assert.equal(torso.status, 'ready', label + ' torso');
  assert.equal(torso.viewId, view, label + ' torso view');
  near(torso.phase, phase, 1e-8, label + ' torso phase');
  const contactErrorMm = closeVector(torso.bodyContact, chest.contactBodyMm, 1e-5, label + '/mapped contact');
  const bodyDirectionError = closeVector(torso.bodyDirection, chest.beamBody, 1e-7, label + '/mapped center ray');
  closeVector(torso.bodyRight, chest.rightBody, 1e-7, label + '/mapped image right');
  const markerErrorMm = closeVector(torso.marker, chest.markerBodyMm, 2e-5, label + '/image-right marker');
  assert.ok(renderIds.bmode != null, label + ' no scan commit');
  assert.equal(renderIds.torso, renderIds.bmode, label + ' torso and scan acquired at different state');
  const visible = visibleCuts(cut, plane);
  assert.ok(visible.length, label + ' no native target intersects the visible fan');
  let lvEvidence;
  if (['a4c', 'a2c'].includes(view)) {
    const expectedLv = heartSection(heartFrame(phase), probePlane(0, view)).chambers.LV.lumen;
    const actualLv = cut.chambers.LV.lumen;
    assert.ok(actualLv?.length > 0 && actualLv.every(loop => loop.every(point => withinFan(point, plane))), label + ' LV border is clipped');
    const contourP95Mm = contourP95(actualLv, expectedLv);
    assert.ok(contourP95Mm <= .5, `${label} LV contour p95 ${contourP95Mm} mm`);
    lvEvidence = {contourP95Mm, areaMm2: actualLv.reduce((total, loop) => total + area(loop), 0)};
  }
  return {visible, contactErrorMm, bodyDirectionError, markerErrorMm, acquired: state.acquisition,
    renderIds, cutSha256: cutHash(state), pose: state.torso, plane, lvEvidence};
}

function lumaSummary(rows) {
  return {samples: rows.length, pixels: rows.reduce((sum, row) => sum + row.grayscale, 0)};
}

const semilunarViews = new Set(['plax', 'psax-av', 'a5c', 'a3c', 'rv-outflow', 'subcostal-sax']);
const requestedPhases = view => semilunarViews.has(view) ? [0, 0.18, 0.20, 0.35, 0.52] : [0, 0.35, 0.52];

async function windowMatrix(page, chest) {
  const views = {};
  assert.deepEqual((await byId(page, 'window').locator('option').evaluateAll(nodes => nodes.map(option => option.value))).sort(),
    [...viewIds].sort(), 'standalone selector must preserve all exact 17 original IDs');
  await mkdir(join(output, 'windows'), {recursive: true});
  for (const view of viewIds) {
    await selectView(page, view);
    if (view === 'subcostal-4c') {
      assert.doesNotMatch(await byId(page, 'read-view').innerText(), /no (?:pericardial )?effusion/i);
    }
    const captures = [], observed = new Set();
    for (const phase of requestedPhases(view)) {
      await toggleOverlay(page, false);
      const state = await seek(page, phase);
      const witness = checkAcquired(state, view, phase, chest.nominal[view]);
      for (const item of witness.visible) observed.add(item);
      const gray = await screenEvidence(documentCanvas(page));
      const stem = `windows/${view}-${String(Math.round(phase * 1000)).padStart(3, '0')}`;
      const grayCapture = stem + '-gray.png';
      await page.screenshot({path: join(output, grayCapture)});
      await toggleOverlay(page, true);
      const overlay = await screenEvidence(documentCanvas(page));
      assert.notEqual(overlay.sha256, gray.sha256, view + ' overlay unchanged at ' + phase);
      assert.ok(overlay.colored > gray.colored + 5, view + ' no visible anatomy tint at ' + phase);
      assert.equal(cutHash(await snap(page)), witness.cutSha256, view + ' overlay moved the native section');
      const overlayCapture = stem + '-overlay.png';
      await page.screenshot({path: join(output, overlayCapture)});
      const valveEvidence = state.cut.valveCuts.map(({name, points}) => ({
        name, visibleSamples: points.filter(point => withinFan(point, state.plane)).length, sha256: digest(JSON.stringify(points)),
      }));
      captures.push({phase, ...witness, valveEvidence, gray: {...gray, screenshot: grayCapture}, overlay: {...overlay, screenshot: overlayCapture}});
    }
    for (const name of dispatch.windows[view].targetLabels) {
      assert.ok(observed.has(name), `${view} never shows scheduled landmark ${name} in checked phases`);
    }
    if (semilunarViews.has(view)) {
      const name = ['rv-outflow', 'subcostal-sax'].includes(view) ? 'PV' : 'AV';
      const valve = phase => captures.find(row => row.phase === phase).valveEvidence.filter(row => row.name === name);
      for (const phase of [.18, .20]) {
        assert.ok(valve(phase).some(row => row.visibleSamples >= 2), view + ' ejection lacks the governed ' + name + ' section');
        assert.notDeepEqual(valve(phase), valve(0), view + ' ejection repeats its closed leaflets');
      }
    }
    views[view] = {observed: [...observed], captures};
    console.log(`${view}: ${captures.length} exact native phases and paired scan captures`);
  }
  return views;
}

async function rgbaChange(page, original, altered) {
  return page.evaluate(async ([before, after]) => {
    const decode = async base64 => {
      const response = await fetch('data:image/png;base64,' + base64);
      const bitmap = await createImageBitmap(await response.blob());
      const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
      const pen = canvas.getContext('2d');
      pen.drawImage(bitmap, 0, 0);
      return pen.getImageData(0, 0, canvas.width, canvas.height).data;
    };
    const [a, b] = await Promise.all([decode(before), decode(after)]);
    if (a.length !== b.length) throw new Error('Compared render dimensions differ');
    let changed = 0;
    for (let i = 0; i < a.length; i += 4) {
      if (Math.max(...[0, 1, 2].map(channel => Math.abs(a[i + channel] - b[i + channel]))) > 6) changed++;
    }
    return changed / (a.length / 4);
  }, [original.toString('base64'), altered.toString('base64')]);
}

async function transport(page, chest) {
  await selectView(page, 'a4c');
  await toggleOverlay(page, false);
  await click(page, 'End diastole');
  let state = await readAcquisition(page, {phase: 0});
  checkAcquired(state, 'a4c', 0, chest.nominal.a4c);
  const initial = await pixelHash(documentCanvas(page));
  const pose = byId(page, 'torso');
  await pose.focus();
  await pose.press('Home');
  const poseBefore = await pose.screenshot({path: join(output, 'torso-home.png')});
  await pose.press('ArrowRight');
  const poseOrbit = await pose.screenshot({path: join(output, 'torso-orbit.png')});
  const orbitPixels = await rgbaChange(page, poseBefore, poseOrbit);
  assert.ok(orbitPixels > .01, '3D orbit must change actual pixels');
  assert.equal(await pixelHash(documentCanvas(page)), initial, '3D orbit must preserve the exact B-mode section');
  await pose.press('Home');
  const poseReset = await pose.screenshot({path: join(output, 'torso-home-restored.png')});
  const resetPixels = await rgbaChange(page, poseBefore, poseReset);
  assert.ok(resetPixels <= .005 && resetPixels < orbitPixels / 5, 'Home must restore torso orientation: ' + resetPixels);
  await click(page, 'Close-up');
  const closePose = digest(await pose.screenshot());
  assert.notEqual(closePose, digest(poseBefore), 'Close-up must move the lens camera');
  await click(page, 'Chest landmarks');
  const skinOnly = digest(await pose.screenshot());
  assert.notEqual(skinOnly, closePose, 'Reveal toggle must change the actual torso projection');
  await click(page, 'Chest landmarks');
  await click(page, 'Close-up');
  await byId(page, 'tilt').fill('28');
  state = await readAcquisition(page, {view: 'a4c', phase: 0, tilt: 28});
  assert.notEqual(await pixelHash(documentCanvas(page)), initial, 'rolling the fan must move the cut');
  closeVector(state.plane.origin, chest.nominal.a4c.plane.origin, 1e-8, 'roll changes skin contact');
  closeVector(state.plane.down, chest.nominal.a4c.plane.down, 1e-8, 'roll changes center ray');
  closeVector(state.plane.right, chest.nominal.a4c.rolls.find(row => row.roll === 28).rightEcho, 1e-8, 'signed roll');
  await click(page, 'Reset');
  assert.equal(await pixelHash(documentCanvas(page)), initial, 'Reset must restore exact image');
  await click(page, 'Heart section');
  const scene = byId(page, 'scene');
  const edScene = digest(await scene.screenshot());
  await click(page, 'End systole');
  state = await readAcquisition(page, {view: 'a4c', phase: .35});
  assert.equal(state.renderIds.heart, state.renderIds.bmode);
  assert.notEqual(digest(await scene.screenshot()), edScene, 'ES 3D heart pixels equal ED');
  assert.notEqual(await pixelHash(documentCanvas(page)), initial, 'ES scan pixels equal ED');
  await click(page, 'Acquired examples');
  const references = [];
  for (const [name, phase, frame] of [['End diastole', 0, 2], ['End systole', .35, 18], ['Early filling', .52, 26]]) {
    await click(page, name);
    await readAcquisition(page, {view: 'a4c', phase});
    await page.locator(`#reference[data-frame="${frame}"]`).waitFor();
    references.push({phase, frame, sha256: await pixelHash(byId(page, 'reference'))});
  }
  assert.equal(new Set(references.map(row => row.sha256)).size, 3);
  await click(page, 'Torso pose');
  await click(page, 'Play beat');
  const presented = await page.evaluate(async () => {
    const values = [];
    const phase = document.querySelector('#phase');
    const start = performance.now();
    while (performance.now() - start < 1500) {
      await new Promise(resolveFrame => requestAnimationFrame(resolveFrame));
      values.push({time: performance.now() - start, value: Number(phase.value) / 1000});
    }
    return values;
  });
  await click(page, 'Pause beat');
  const paused = (await snap(page)).phase;
  await settlePaint(page);
  assert.equal((await snap(page)).phase, paused);
  assert.ok(new Set(presented.map(row => row.value)).size > 12 && presented.some((row, i) => i && row.value < presented[i - 1].value));
  const turns = presented.reduce((count, row, i) => count + Number(i > 0 && row.value < presented[i - 1].value), 0);
  const elapsedSeconds = (presented.at(-1).time - presented[0].time) / 1000;
  near(turns + presented.at(-1).value - presented[0].value, elapsedSeconds / BEAT_SECONDS, .13, 'transport retains 0.98s heartbeat');
  return {orbitPixels, resetPixels, colorlessScanUnaffectedByOrbit: true, calibratedRoll: 28, references,
    pausePhase: paused, presented: presented.length, cardiacCycleSeconds: BEAT_SECONDS};
}

async function failureAndRetry(browser) {
  const measurements = page => page.locator('#measureWorkbench > details');
  async function openLvMeasurement(page) {
    await measurements(page).locator('summary').first().click();
    await page.getByRole('combobox', {name: 'Measurement or Doppler check'}).selectOption('lv');
  }
  async function closeMeasurements(page) {
    if (await measurements(page).getAttribute('open') !== null) await measurements(page).locator('summary').first().click();
  }
  const healthyContext = await browser.newContext(options);
  let healthyLv, lvImage, healthyLvReadout, healthyArch, archImage;
  try {
    const healthyPage = watch(await healthyContext.newPage());
    await open(healthyPage, 'a4c');
    healthyLv = await seek(healthyPage, .35);
    await settlePaint(healthyPage);
    lvImage = await pixelHash(documentCanvas(healthyPage));
    await openLvMeasurement(healthyPage);
    healthyLvReadout = await healthyPage.locator('.mw-values').innerText();
    assert.match(healthyLvReadout, /geometric practice/i);
    assert.match(healthyLvReadout, /EDV 118 mL/);
    assert.equal((await snap(healthyPage)).measurement.acquired.reason, 'cage-obstructed');
    await closeMeasurements(healthyPage);
    await selectView(healthyPage, 'suprasternal-arch');
    healthyArch = await readAcquisition(healthyPage, {view: 'suprasternal-arch', phase: .35});
    await settlePaint(healthyPage);
    archImage = await canvasData(documentCanvas(healthyPage));
  } finally {
    await healthyContext.close();
  }
  const archContour = state => state.cut.chambers.Arch;
  const context = await browser.newContext(options);
  try {
    const page = watch(await context.newPage());
    const intercept = url => url.pathname === lvRoute;
    let caught = 0;
    await page.route(intercept, route => {
      caught++;
      return route.fulfill({status: 404});
    });
    await open(page, 'a4c');
    let affected = await seek(page, .35);
    assert.equal(affected.viewId, 'a4c');
    assert.notEqual(affected.acquisition.status, 'ready', 'missing exact LV must withhold A4C');
    assert.ok(affected.acquisition.missing.includes('lv-lumen'), JSON.stringify(affected.acquisition));
    const failed = affected.acquisition;
    await settlePaint(page);
    assert.notEqual(await pixelHash(documentCanvas(page)), lvImage, 'failed acquisition silently drew the healthy LV');
    const panel = page.locator('.mw-panel');
    await openLvMeasurement(page);
    assert.doesNotMatch(await panel.innerText(), /EDV\s+\d|ESV\s+\d|EF\s+\d/);
    const withheldMeasurement = await panel.innerText();
    await page.screenshot({path: join(output, 'failed-a4c-same-phase.png')});
    await closeMeasurements(page);
    await selectView(page, 'suprasternal-arch');
    const unaffected = await readAcquisition(page, {view: 'suprasternal-arch', phase: .35});
    assert.equal(unaffected.acquisition.status, 'ready');
    assert.deepEqual(archContour(unaffected), archContour(healthyArch), 'LV load failure changed the registered arch contour');
    assert.deepEqual(unaffected.plane, healthyArch.plane);
    await settlePaint(page);
    const unaffectedImage = await canvasData(documentCanvas(page));
    const archPixelChange = archImage === unaffectedImage ? 0 : await rgbaChange(page, pngData(archImage), pngData(unaffectedImage));
    await writeFile(join(output, 'arch-health-baseline.png'), pngData(archImage));
    await writeFile(join(output, 'arch-health-isolated.png'), pngData(unaffectedImage));
    assert.equal(digest(unaffectedImage), digest(archImage),
      'Stable exact arch canvas differs after missing LV. Fraction over 6 RGB levels: ' + archPixelChange);
    await page.screenshot({path: join(output, 'healthy-arch-during-failure.png')});
    await selectView(page, 'a4c');
    assert.equal((await snap(page)).phase, .35);
    await page.unroute(intercept);
    await byId(page, 'retry-acquisition').click();
    await page.waitForFunction(() => window.echoAcquisition.snapshot().acquisition.status === 'ready');
    affected = await readAcquisition(page, {view: 'a4c', phase: .35});
    await settlePaint(page);
    assert.equal(cutHash(affected), cutHash(healthyLv));
    assert.equal(await pixelHash(documentCanvas(page)), lvImage);
    await openLvMeasurement(page);
    assert.equal(await page.locator('.mw-values').innerText(), healthyLvReadout);
    assert.equal((await snap(page)).measurement.acquired.reason, 'cage-obstructed');
    assert.ok(caught > 0, lvRoute);
    await page.screenshot({path: join(output, 'restored-a4c-same-phase.png')});
    return {route: lvRoute, portSha256: routes[lvRoute].sha256, healthBefore: cutHash(healthyLv), failed, withheldMeasurement,
      unaffected: 'suprasternal-arch', healthyArchSha256: digest(archImage), unaffectedSha256: digest(unaffectedImage), archPixelChange,
      retry: {phase: .35, sha256: lvImage, measurementReadout: healthyLvReadout}};
  } finally {
    await context.close();
  }
}

async function cageFailureAndRetry(browser) {
  const context = await browser.newContext(options);
  try {
    const page = watch(await context.newPage());
    const intercept = url => url.pathname === cageRoute;
    let caught = 0;
    await page.route(intercept, route => {
      caught++;
      return route.fulfill({status: 404});
    });
    await open(page, 'a4c');
    await seek(page, .52);
    await page.getByText('Doppler & measurements', {exact: true}).click();
    await page.getByRole('combobox', {name: 'Measurement or Doppler check'}).selectOption('mitral');
    const failed = await snap(page);
    const unavailable = await page.locator('.mw-values').innerText();
    assert.equal(failed.acquisition.status, 'ready', 'nominal geometry is available without the acoustic cage check');
    assert.equal(failed.torso.status, 'unavailable');
    assert.ok(failed.torso.missing.includes('bones'));
    assert.equal(failed.measurement.status, 'unavailable');
    assert.equal(failed.measurement.reason, 'chest-unavailable');
    assert.doesNotMatch(unavailable, /E\/A\s+\d/, 'missing cage cannot qualify a measured signal');
    const heldImage = await pixelHash(documentCanvas(page));
    await page.screenshot({path: join(output, 'missing-cage-mitral.png')});
    await page.unroute(intercept);
    await byId(page, 'retry-acquisition').click();
    await page.waitForFunction(() => window.echoAcquisition.snapshot().torso.status === 'ready');
    const restored = await readAcquisition(page, {view: 'a4c', phase: .52});
    assert.equal(restored.measurement.status, 'qualified');
    assert.match(await page.locator('.mw-values').innerText(), /E\/A\s+1\.46/);
    assert.equal(cutHash(restored), cutHash(failed));
    assert.equal(await pixelHash(documentCanvas(page)), heldImage);
    assert.ok(caught > 0, cageRoute);
    await page.screenshot({path: join(output, 'recovered-cage-mitral.png')});
    return {route: cageRoute, portSha256: routes[cageRoute].sha256,
      failed: {torso: failed.torso, measurement: failed.measurement, unavailable},
      retry: {phase: restored.phase, signal: restored.measurement, nominalScanSha256: heldImage}};
  } finally {
    await context.close();
  }
}

function needleCrossing(loops, anchor, normal) {
  const cross = (a, b) => a[0] * b[1] - a[1] * b[0];
  const hits = [];
  for (const loop of loops) {
    for (const [index, a] of loop.entries()) {
      const b = loop[(index + 1) % loop.length];
      const edge = [b[0] - a[0], b[1] - a[1]];
      const separation = [a[0] - anchor[0], a[1] - anchor[1]];
      const denominator = cross(normal, edge);
      if (Math.abs(denominator) < 1e-9) continue;
      const alongEdge = cross(separation, normal) / denominator;
      if (alongEdge >= 0 && alongEdge < 1) hits.push(cross(separation, edge) / denominator);
    }
  }
  return [Math.max(...hits.filter(i => i < 0)), Math.min(...hits.filter(i => i > 0))]
    .map(t => anchor.map((value, i) => value + t * normal[i]));
}

function referenceLvotTips(phase, actualCut) {
  const plane = probePlane(0, 'plax');
  const tube = heartFrame(phase).vessels.LVOT.lumen[0];
  const center = ring => ring.reduce((sum, point) => sum.map((value, i) => value + point[i] / ring.length), [0, 0, 0]);
  const index = Math.floor(.65 * tube.length);
  const [prior, next] = [index - 1, index + 1].map(i => plane.section(center(tube[i])));
  const tangent = [next[0] - prior[0], next[1] - prior[1]];
  const length = Math.hypot(...tangent);
  const direction = [-tangent[1] / length, tangent[0] / length];
  const anchor = plane.section(center(tube[index]));
  const reference = needleCrossing(heartSection(heartFrame(phase), plane).chambers.LVOT.lumen, anchor, direction);
  const live = needleCrossing(actualCut.chambers.LVOT.lumen, anchor, direction);
  const errorsMm = live.map((tip, index) => closeVector(tip, reference[index], .5, 'independent LVOT inner tip ' + index));
  assert.ok(live.every(tip => withinFan(tip, plane)), 'LVOT calibrated endpoints must both be in fan');
  return {live, reference, errorsMm};
}

async function clickCaliperPoint(canvas, plane, point) {
  const raster = bmodeCalibration(plane);
  const canvasPixel = await canvas.evaluate(element => [element.width, element.height]);
  const box = await canvas.boundingBox();
  const fit = Math.min(canvasPixel[0] / raster.width, canvasPixel[1] / raster.height);
  const x = (canvasPixel[0] - raster.width * fit) / 2 + (raster.center + raster.scale * point[0]) * fit;
  const y = (canvasPixel[1] - raster.height * fit) / 2 + (raster.tip + raster.scale * point[1]) * fit;
  await canvas.click({position: {x: x * box.width / canvasPixel[0], y: y * box.height / canvasPixel[1]}});
}

function colorSupport(canvas, state, leak) {
  const calibration = bmodeCalibration(state.plane);
  return canvas.evaluate((element, {calibration, raster, cut, plane, leak}) => {
    const {width, height} = element;
    const pen = element.getContext('2d');
    if (leak) {
      pen.fillStyle = '#ff4000';
      pen.fillRect(leak[0] - 1, leak[1] - 1, 3, 3);
    }
    const data = pen.getImageData(0, 0, width, height).data;
    const fit = 1.09;
    const x0 = (width - raster.width * fit) / 2, y0 = (height - raster.height * fit) / 2;
    const lumens = Object.values(cut.chambers).flatMap(item => item.lumen);
    const inside = ([x, y], outline) => {
      let crossings = 0;
      for (const [i, a] of outline.entries()) {
        const b = outline[(i + 1) % outline.length];
        if ((a[1] > y) !== (b[1] > y) && x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])) crossings++;
      }
      return crossings % 2;
    };
    const isBlood = p => lumens.some(loop => inside(p, loop)) && !cut.muscleCuts.some(loop => inside(p, loop));
    const isBloodNeighborhood = point => [0, -2.5, 2.5].some(dy =>
      [0, -2.5, 2.5].some(dx => isBlood([point[0] + dx, point[1] + dy])));
    let positive = 0, negative = 0, outside = 0, uncoloredWall = 0, witnessWall;
    for (let y = Math.ceil(y0 + 3); y < y0 + raster.height * fit - 3; y += 2) {
      for (let x = Math.ceil(x0 + 3); x < x0 + raster.width * fit - 3; x += 2) {
        const index = 4 * (width * y + x);
        const [r, g, b] = data.subarray(index, index + 3);
        const point = [((x - x0) / fit - calibration.center) / calibration.scale,
          ((y - y0) / fit - calibration.tip) / calibration.scale];
        if (point[1] < 6 || Math.hypot(...point) >= plane.depth || Math.abs(Math.atan2(...point)) >= plane.halfAngle) continue;
        const red = r - Math.max(g, b) > 45, blue = b - Math.max(r, g) > 45;
        if (red || blue) {
          // The half-raster color image uses antialiased boundaries. A 2.5 mm
          // neighborhood keeps isolated pen edges from counting as wall color.
          const supported = isBloodNeighborhood(point);
          if (!supported) outside++;
          else if (red) positive++;
          else negative++;
        } else if (r > 45 && Math.max(r, g, b) - Math.min(r, g, b) < 4 && !isBlood(point)) {
          uncoloredWall++;
          if (!witnessWall && !isBloodNeighborhood(point)) witnessWall = [x, y];
        }
      }
    }
    return {positive, negative, outside, uncoloredWall, witnessWall};
  }, {calibration, raster: BMODE_RASTER, cut: state.cut, plane: state.plane, leak});
}

function checkNativeProjection(sample, label) {
  assert.equal(sample.status, 'qualified', label);
  assert.equal(sample.visibility.status, 'clear', label);
  near(Math.hypot(...sample.ray), 1, 1e-8, label + ' unit lens ray');
  near(Math.hypot(...sample.flowDirection), 1, 1e-8, label + ' unit flow direction');
  const expected = sample.ray.reduce((sum, value, axis) => sum - value * sample.flowDirection[axis], 0);
  near(sample.projectedGain, expected, 1e-8, label + ' signed toward-positive native projection');
}

function spectrumInk(page) {
  return page.locator('.mw-chart canvas').evaluate(canvas => {
    // Read the chart data area, including its zero axis. The waveform uses
    // a stronger teal than the ticks, grid and zero axis.
    const pixels = canvas.getContext('2d').getImageData(68, 23, 668, 166).data;
    let waveformPixels = 0;
    const rows = new Set();
    for (let offset = 0; offset < pixels.length; offset += 4) {
      const [red, green, blue] = pixels.subarray(offset, offset + 3);
      if (green > 195 && green - red > 35 && green - blue > 9) {
        waveformPixels++;
        rows.add(Math.floor(offset / (4 * 668)));
      }
    }
    return {waveformPixels, waveformRows: rows.size};
  });
}

async function productionNegatives(page) {
  const evidence = await page.evaluate(async base => {
    const [{heartFrame, heartSection, probePlane}, measurement, {spectra}, {aliased, diskVolume}, sections] = await Promise.all([
      import(base + 'heart-geometry.js'), import(base + 'registered-measurements.js'),
      import(base + 'measure/protocol.js'), import(base + 'measure/calculations.js'),
      import(base + 'measure/sections.js'),
    ]);
    const state = {viewId: 'a4c', tilt: 0, phase: .52};
    const plane = probePlane(state.tilt, state.viewId);
    const signal = (angle, offset) => measurement.physicalSignal('mitral', spectra.mitral, state, angle, offset);
    const aligned = signal(0, 0);
    const reversed = signal(180, 0);
    const perpendicular = signal(90, 0);
    const missingGate = signal(0, 8);
    const frame = heartFrame(aligned.phase ?? state.phase);
    const cut = heartSection(frame, plane);
    const recorded = {plane, cut};
    const lv = cut.chambers.LV.lumen[0];
    const valid = lv.length > 2 ? [lv[0], lv[Math.floor(lv.length / 2)]] : [];
    const crop = id => ({...probePlane(0, id), depth: 70});
    const biplane = [0, .35].map(phase => {
      const traces = sections.geometricBiplane(phase, 'LV');
      return {phase, traces, acquired: sections.registeredBiplane(phase, 'LV'), volumeMl: traces && diskVolume(...traces)};
    });
    return {
      aligned, reversed, perpendicular, missingGate,
      inLumen: aligned.tips?.every(tip => measurement.containsPoint(cut.chambers.LV.lumen, tip)),
      alias: {positive: aliased(85, 55), negative: aliased(-85, 55), unchanged: aliased(25, 55)},
      missingTip: measurement.validateCaliper('lvidd', recorded, valid.slice(0, 1)),
      sectorCrop: measurement.validateCaliper('lvidd', {...recorded, plane: {...plane, depth: 5}}, valid),
      wrongMLine: measurement.venousMLine(lv.length ? [lv] : [], plane, plane.down, [0, 120]),
      biplane, duplicateBiplane: sections.geometricBiplane(0, 'LV', ['a4c', 'a4c']),
      croppedBiplane: sections.geometricBiplane(0, 'LV', ['a4c', 'a2c'], crop),
      duplicateAcquisition: sections.biplaneAcquisition(0, 'LV', ['a4c', 'a4c']),
      croppedAcquisition: sections.biplaneAcquisition(0, 'LV', ['a4c', 'a2c'], crop),
    };
  }, entry);
  checkNativeProjection(evidence.aligned, 'native mitral flow projection');
  checkNativeProjection(evidence.reversed, 'practice reversal leaves native mitral ray unchanged');
  assert.equal(evidence.aligned.sign, 1);
  assert.equal(evidence.reversed.sign, -1);
  assert.equal(evidence.reversed.practiceProjection, -1);
  assert.equal(evidence.aligned.projectedGain, evidence.reversed.projectedGain);
  assert.equal(evidence.inLumen, true);
  assert.equal(evidence.perpendicular.reason, 'perpendicular-beam');
  assert.equal(evidence.missingGate.reason, 'gate-misses-target');
  assert.deepEqual(evidence.alias, {positive: -25, negative: 25, unchanged: 25});
  assert.equal(evidence.missingTip, null);
  assert.equal(evidence.sectorCrop, null);
  assert.equal(evidence.wrongMLine.status, 'unavailable');
  assert.equal(evidence.duplicateBiplane, null);
  assert.equal(evidence.croppedBiplane, null);
  for (const check of [evidence.duplicateAcquisition, evidence.croppedAcquisition]) {
    assert.equal(check.status, 'unavailable');
    assert.equal(check.reason, 'missing-or-cropped-contour');
  }
  const maxima = [];
  for (const {phase, traces, acquired, volumeMl} of evidence.biplane) {
    assert.equal(acquired, null, 'nominal obstructed contour was admitted for acquired biplane');
    near(volumeMl, phase ? 49.70 : 117.51, .15, 'labeled geometric 20-disc biplane volume in mL');
    assert.deepEqual(traces.map(trace => trace.viewId), ['a4c', 'a2c']);
    for (const trace of traces) {
      const reference = sourceTrace(phase, trace.viewId, 'LV');
      assert.equal(trace.segments.length, 20);
      const errorMm = [closeVector(trace.base, reference.base, .5, trace.viewId + ' annular base'),
        closeVector(trace.tip, reference.tip, .5, trace.viewId + ' apex')];
      for (const [index, tips] of trace.segments.entries()) {
        for (const [side, tip] of tips.entries()) {
          errorMm.push(closeVector(tip, reference.segments[index][side], .5, trace.viewId + ' disc tip'));
        }
      }
      maxima.push({phase, view: trace.viewId, maximumEndpointErrorMm: Math.max(...errorMm)});
    }
  }
  evidence.biplaneTipErrors = maxima;
  return evidence;
}

async function dependentSignalControls(page, task) {
  const results = {};
  const cases = [
    {view: 'a4c', signal: 'lateral', blocked: true},
    {view: 'a4c', signal: 'septal', blocked: false},
    {view: 'psax-av', signal: 'rvot', blocked: true},
    {view: 'rv-outflow', signal: 'rvot', blocked: false},
    {view: 'rv-outflow', signal: 'pulmonary', blocked: true},
  ];
  for (const {view, signal, blocked} of cases) {
    await selectView(page, view);
    await task.selectOption(signal);
    const measurement = (await snap(page)).measurement;
    const label = view + '/' + signal;
    assert.equal(measurement.id, signal, label);
    const ink = await spectrumInk(page);
    if (blocked) {
      assert.equal(measurement.status, 'unavailable', label);
      assert.equal(measurement.reason, 'cage-obstructed', label);
      assert.equal(measurement.visibility.status, 'blocked', label);
      assert.ok(measurement.visibility.samples.length > 0, label);
      for (const {cageMm, targetDepthMm} of measurement.visibility.samples) {
        assert.ok(cageMm > 0 && cageMm < targetDepthMm - .05, label);
      }
      assert.doesNotMatch(await page.locator('.mw-values').innerText(), /\d+(?:\.\d+)?\s*(?:cm\/s|m\/s|mmHg)/, label);
      assert.equal(ink.waveformPixels, 0, label + ' blocked spectrum still draws waveform ink');
      await page.locator('.mw-panel').screenshot({path: join(output, `blocked-${view}-${signal}.png`)});
    } else {
      checkNativeProjection(measurement, label);
      assert.ok(Math.abs(measurement.projectedGain) > .01, label);
    }
    results[label] = {...measurement, ink};
  }
  return results;
}

async function measurementAndSignal(page) {
  await selectView(page, 'a4c');
  await toggleOverlay(page, false);
  await page.getByText('Doppler & measurements', {exact: true}).click();
  const task = page.getByRole('combobox', {name: 'Measurement or Doppler check'});
  const values = page.locator('.mw-values');
  await task.selectOption('lv');
  const volume = await values.innerText();
  const biplane = (await snap(page)).measurement;
  assert.equal(biplane.status, 'practice');
  assert.equal(biplane.acquired.status, 'unavailable');
  assert.equal(biplane.acquired.reason, 'cage-obstructed');
  assert.deepEqual(biplane.readouts, []);
  assert.match(biplane.practiceReadouts.join(' '), /EF\s+58\s*%/);
  for (const phase of ['ed', 'es']) {
    const rays = biplane.acquired[phase];
    assert.equal(rays.status, 'unavailable', phase);
    assert.deepEqual(rays.views.map(row => row.viewId), ['a4c', 'a2c']);
    for (const row of rays.views) {
      assert.equal(row.contour.status, 'blocked', row.viewId + '/' + phase);
      assert.equal(row.disks.status, 'blocked', row.viewId + '/' + phase);
      assert.ok(row.contour.blocked > 0 && row.disks.blocked > 0);
    }
  }
  assert.match(volume, /geometric practice/i);
  assert.match(volume, /EDV\s+118\s*mL/);
  assert.match(volume, /ESV\s+50\s*mL/);
  assert.match(volume, /EF\s+58\s*%/);
  await page.locator('.mw-panel').screenshot({path: join(output, 'biplane-lv.png')});
  await task.selectOption('mitral');
  await page.getByText('Sampling settings', {exact: true}).click();
  const gate = page.getByLabel('Gate offset');
  const alignedReadout = await values.innerText();
  assert.match(alignedReadout, /E\/A\s+1\.46/);
  const aligned = (await snap(page)).measurement;
  checkNativeProjection(aligned, 'live mitral PW');
  assert.equal(aligned.displayGain, aligned.projectedGain * aligned.sourcePolarity);
  const alignedInk = await spectrumInk(page);
  assert.ok(alignedInk.waveformPixels > 100 && alignedInk.waveformRows > 10, 'aligned PW must draw a positive waveform control');
  const angle = page.getByLabel('Practice beam–flow angle');
  await angle.fill('180');
  const reversed = (await snap(page)).measurement;
  assert.equal(reversed.status, 'practice');
  assert.equal(reversed.displayGain, -aligned.displayGain);
  assert.equal(reversed.projectedGain, aligned.projectedGain);
  assert.deepEqual(reversed.acquired, aligned.acquired);
  assert.deepEqual(reversed.tips, aligned.tips);
  await angle.fill('90');
  const perpendicular = (await snap(page)).measurement;
  assert.equal(perpendicular.status, 'unavailable');
  assert.equal(perpendicular.displayGain, 0);
  assert.deepEqual(perpendicular.acquired, aligned.acquired);
  assert.equal(perpendicular.reason, 'perpendicular-beam');
  await angle.fill('0');
  await gate.fill('8');
  assert.match(await values.innerText(), /no sampled signal|unavailable|misses/i);
  const offTarget = (await snap(page)).measurement;
  assert.equal(offTarget.reason, 'gate-misses-target');
  await gate.fill('0');
  assert.equal(await values.innerText(), alignedReadout);
  const pwNyquist = page.getByLabel('PW Nyquist limit');
  const initialNyquist = await pwNyquist.inputValue();
  await pwNyquist.fill('15');
  const aliasedPw = (await snap(page)).measurement;
  assert.equal(aliasedPw.reason, 'aliased-peak');
  assert.equal(aliasedPw.displayGain, 0);
  assert.deepEqual(aliasedPw.acquired, aligned.acquired);
  await pwNyquist.fill(initialNyquist);
  await page.locator('.mw-panel').screenshot({path: join(output, 'mitral-pw.png')});
  const productionControls = await productionNegatives(page);

  await task.selectOption('color');
  await click(page, 'Early inflow');
  const nyquist = page.getByLabel('Color Nyquist limit');
  const color = page.locator('.mw-color');
  await nyquist.fill('100');
  const flowState = await snap(page);
  const flowPixels = await colorSupport(color, flowState);
  assert.ok(flowPixels.positive + flowPixels.negative > 25 && flowPixels.uncoloredWall > 25, JSON.stringify(flowPixels));
  assert.equal(flowPixels.outside, 0, 'color on wall or outside sampled blood: ' + JSON.stringify(flowPixels));
  const nonAliasedSha256 = await pixelHash(color);
  await color.screenshot({path: join(output, 'mitral-color-100.png')});
  await nyquist.fill('15');
  const aliasedSha256 = await pixelHash(color);
  assert.notEqual(aliasedSha256, nonAliasedSha256);
  assert.equal(cutHash(await snap(page)), cutHash(flowState));
  await color.screenshot({path: join(output, 'mitral-color-15.png')});
  await nyquist.fill('100');
  assert.equal(await pixelHash(color), nonAliasedSha256);
  assert.ok(flowPixels.witnessWall, 'need known uncolored wall for injected false-color control');
  const falseColor = await colorSupport(color, flowState, flowPixels.witnessWall);
  assert.ok(falseColor.outside > 0, 'false color on an acquired wall must be detected');
  await nyquist.fill('15');
  assert.equal(await pixelHash(color), aliasedSha256);

  await selectView(page, 'plax');
  await task.selectOption('length');
  await page.getByRole('combobox', {name: 'Structure'}).selectOption('LVOT diameter');
  await click(page, 'Freeze at mid systole');
  const caliperState = await snap(page);
  near(caliperState.phase, .17, 1e-8, 'standalone LVOT frozen phase');
  const calipers = page.locator('.mw-calipers');
  const caliper = referenceLvotTips(.17, caliperState.cut);
  await clickCaliperPoint(calipers, caliperState.plane, caliper.live[0]);
  const save = page.getByRole('button', {name: 'Use as LVOT diameter', exact: true});
  assert.ok(!await save.isVisible() || !await save.isEnabled(), 'one caliper tip must withhold measurement');
  await clickCaliperPoint(calipers, caliperState.plane, caliper.live[1]);
  const enteredCaliper = (await snap(page)).measurement;
  assert.equal(enteredCaliper.status, 'qualified');
  assert.ok(enteredCaliper.registered.endpointErrorsMm.every(errorMm => errorMm <= .5));
  enteredCaliper.registered.tips.forEach((tip, index) =>
    closeVector(tip, caliper.reference[index], .5, 'actual clicked LVOT endpoint ' + index));
  await save.click();
  const diameter = await values.innerText();
  assert.match(diameter, /Saved/);
  await page.locator('.mw-panel').screenshot({path: join(output, 'calibrated-lvot-tips.png')});

  await selectView(page, 'rv-focused');
  await task.selectOption('rv');
  const fac = await values.innerText();
  assert.match(fac, /FAC\s+54\s*%/);
  await task.selectOption('tapse');
  const tapse = await values.innerText();
  assert.match(tapse, /TAPSE\s+19(?:\.\d+)?\s*mm/);
  await page.locator('.mw-panel').screenshot({path: join(output, 'tapse.png')});

  await selectView(page, 'subcostal-ivc');
  await task.selectOption('ivc');
  await seek(page, .35);
  const respiratory = page.getByLabel('Respiratory position');
  await respiratory.fill('0');
  const exp = await snap(page);
  const expImage = await pixelHash(documentCanvas(page));
  await respiratory.fill('3');
  const insp = await snap(page);
  const inspImage = await pixelHash(documentCanvas(page));
  assert.equal(exp.phase, insp.phase);
  assert.ok(exp.respiratorySeconds !== insp.respiratorySeconds);
  const ivcHash = state => digest(JSON.stringify(state.cut.chambers.IVC.lumen));
  assert.notEqual(ivcHash(exp), ivcHash(insp));
  assert.notEqual(expImage, inspImage);
  for (const state of [exp, insp]) {
    const measurement = state.measurement;
    assert.equal(measurement.kind, 'ivc');
    assert.equal(measurement.status, 'qualified-section');
    assert.equal(measurement.mLine.reason, 'oblique-ray');
    assert.equal(measurement.mLine.status, 'unavailable');
    assert.ok(measurement.mLine.angle < 65, 'M-line eligibility reports an unexplained hold');
    assert.equal(measurement.tips.length, 2);
    const loops = state.cut.chambers.IVC.lumen;
    assert.ok(measurement.tips.every(point => withinFan(point, state.plane)
      && Math.min(...loops.flatMap(loop => loop.map((a, i) => projectPointOnEdge(point, a, loop[(i + 1) % loop.length])))) <= .5));
  }
  near(exp.measurement.widthMm, 18, .5, 'IVC expiratory inner width');
  near(insp.measurement.widthMm, 7, .5, 'IVC inspiratory inner width');
  near(insp.measurement.collapsePct, 61.1, 2, 'IVC respiratory width calculation');
  assert.deepEqual(insp.cut.chambers.RA, exp.cut.chambers.RA, 'respiration alone changed right-atrial heartbeat');
  const resp = {expiration: exp.measurement, inspiration: insp.measurement, readout: await values.innerText()};
  await seek(page, 0);
  const heartEd = await snap(page);
  assert.equal(heartEd.respiratorySeconds, insp.respiratorySeconds);
  assert.equal(ivcHash(heartEd), ivcHash(insp));
  assert.notDeepEqual(heartEd.cut.chambers.RA, insp.cut.chambers.RA);
  await page.locator('.mw-panel').screenshot({path: join(output, 'ivc-respiratory-m-line.png')});
  const dependentSignals = await dependentSignalControls(page, task);
  return {volume, biplaneAcquisition: biplane.acquired, alignedReadout,
    signal: {aligned, alignedInk, reversed, perpendicular, offTarget, aliasedPw},
    dependentSignals, productionControls,
    color: {flowPixels, nonAliasedSha256, aliasedSha256, falseColor},
    diameter: {readout: diameter, ...caliper, entered: enteredCaliper.registered}, fac, tapse, respiratory: resp};
}

async function controlChapter(page, row) {
  const url = `${origin}${row.route}?chapter=${row.id}&frame=${row.frame}#exam`;
  await page.goto(url);
  const player = page.frameLocator('#player iframe');
  await player.locator('#scan').waitFor();
  await player.locator('#position').evaluate((input, frame) => new Promise((resolveFrame, reject) => {
    const deadline = performance.now() + 5000;
    const poll = () => {
      if (Number(input.value) === frame) resolveFrame();
      else if (performance.now() > deadline) reject(new Error('Unexpected frame in preserved control: ' + input.value));
      else requestAnimationFrame(poll);
    };
    poll();
  }), row.frame);
  const scanSha256 = await pixelHash(player.locator('#scan'));
  assert.equal(scanSha256, row.scanSha256, `${row.route} ${row.id}@${row.frame}`);
  return {...row, scanSha256};
}

function stats(samples) {
  const ordered = samples.map(({elapsed}) => elapsed).toSorted((a, b) => a - b);
  const at = percentile => ordered[Math.ceil(percentile * ordered.length) - 1];
  return {p50: at(.5), p95: at(.95), max: ordered.at(-1), samples};
}

async function timingMatrix(page) {
  const results = {};
  for (const view of viewIds) {
    await selectView(page, view);
    const sampleBothModes = await page.evaluate(async () => {
      const seek = document.querySelector('#phase');
      const overlay = document.querySelector('#overlay');
      const scanner = document.querySelector('#section').getContext('2d');
      const nextFrame = () => new Promise(resolveFrame => requestAnimationFrame(resolveFrame));
      const phases = Array.from({length: 25}, (_, index) => index * 40);
      const samples = {};
      for (const [key, on] of [['grayscale', false], ['overlay', true]]) {
        if ((overlay.getAttribute('aria-pressed') === 'true') !== on) overlay.click();
        const records = [];
        for (let pass = 0; pass <= 4; pass++) {
          const sequence = pass % 2 ? phases.toReversed() : phases;
          for (const phase of sequence) {
            await nextFrame();
            const start = performance.now();
            seek.value = String(phase);
            seek.dispatchEvent(new Event('input', {bubbles: true}));
            scanner.getImageData(0, 0, 1, 1);
            const elapsed = performance.now() - start;
            if (pass) records.push({pass, phase: phase / 1000, elapsed});
          }
        }
        samples[key] = records;
      }
      return samples;
    });
    results[view] = Object.fromEntries(Object.entries(sampleBothModes).map(([key, rows]) => [key, stats(rows)]));
    for (const [key, row] of Object.entries(results[view])) {
      assert.equal(row.samples.length, 100);
      console.log(`${view}/${key}: p95 ${row.p95.toFixed(2)} ms, max ${row.max.toFixed(2)} ms`);
    }
  }
  return results;
}

async function runFunctional(browser, page) {
  const chest = await loadJson(join(waveRoot, 'pretrial/chest/windows.json'));
  assert.deepEqual(Object.keys(chest.nominal).sort(), [...viewIds].sort());
  const windows = await windowMatrix(page, chest);
  const navigation = await transport(page, chest);
  const measurements = await measurementAndSignal(page);
  const failure = await failureAndRetry(browser);
  const cageFailure = await cageFailureAndRetry(browser);
  const controls = [];
  for (const row of (await loadJson(join(baselineDir, 'controls.json'))).controls) {
    controls.push(await controlChapter(page, row));
  }
  return {windows, navigation, measurements, failure, cageFailure, controls,
    raster: lumaSummary(Object.values(windows).flatMap(row => row.captures.map(record => record.gray)))};
}

let browser;
try {
  browser = await chromium.launch({executablePath: profile.executable, headless: true,
    chromiumSandbox: true, args: ['--enable-unsafe-swiftshader']});
  assert.equal(browser.version(), profile.version);
  await mkdir(output, {recursive: true});
  const page = watch(await browser.newPage(options));
  await open(page, 'a4c');
  const result = functional ? await runFunctional(browser, page) : {timing: await timingMatrix(page)};
  const receipt = {
    entry, chromium: browser.version(), viewport: profile.viewport, dpr: profile.dpr, mode,
    routesSha256: digest(routesRaw), dispatchSha256: digest(dispatchRaw), viewIds,
    ...result, served: Object.fromEntries(served), pageErrors: errors, serverErrors,
  };
  await writeFile(join(output, functional ? 'browser-functional.json' : 'browser-timing.json'), JSON.stringify(receipt, null, 2) + '\n');
  assert.deepEqual(errors, []);
  assert.deepEqual(serverErrors, []);
  if (!functional) {
    for (const [view, rows] of Object.entries(result.timing)) {
      for (const [mode, row] of Object.entries(rows)) {
        assert.ok(row.p95 <= 16 && row.max <= 33, `${view}/${mode}: p95 ${row.p95} ms and max ${row.max} ms`);
      }
    }
  }
} finally {
  await browser?.close();
  await new Promise(resolveClose => server.close(resolveClose));
}
