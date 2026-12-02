import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [root, requestPath, output] = process.argv.slice(2);
const json = async path => JSON.parse(await readFile(path, 'utf8'));
const { browser: spec, visits, controls, heldControls = [] } = await json(requestPath);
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

async function served(context, route) {
  const response = await context.request.get(origin + route);
  assert.equal(response.status(), 200, route);
  const bytes = await response.body();
  assert.equal(bytes.length, routes[route].bytes, route);
  assert.equal(hash(bytes), routes[route].sha256, route);
  servedRoutes[route] = routes[route].sha256;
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
  for (const chapter of visit.chapters) {
    const url = saved(visit.route, chapter.id, chapter.frame);
    await page.goto(url);
    const actual = await readSaved(pane, chapter.frame);
    const expected = visit.cuts[chapter.id];
    comparable(actual.calipers, expected.calipers, chapter.id);
    const record = JSON.parse(await pane.locator('#record').textContent());
    config = record.workedSlicer;
    const authored = config.chapters.find(value => value.id === chapter.id);
    assert.equal(await page.locator('#reportEvidence li a').count(),
      visit.chapters.length + Object.keys(visit.heldChapters ?? {}).length);
    const reportLinks = await page.locator('#reportEvidence li a').evaluateAll(links => links.map(link => link.href));
    assert.equal(reportLinks.filter(link => link === url).length, 1, chapter.id);
    if (authored.measurement) {
      assert.equal(await pane.locator('#value').textContent(), authored.measurement);
      assert.equal(await page.locator(`[data-measurement="${chapter.id}"]`).textContent(), authored.measurement);
    }
    if (authored.requiredParts?.length && !authored.measurement) {
      assert.equal(await page.locator(`[data-measurement="${chapter.id}"]`).textContent(), authored.observation);
    }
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
    const scan = pane.locator('#scan');
    const image = () => scan.evaluate(canvas => canvas.toDataURL());
    const gray = hash(await image());
    const probe = visit.shadows?.chapters[chapter.id];
    const grayProbe = probe && await probePixels(scan, probe);
    const cyst = visit.cysts?.chapters[chapter.id];
    const cystResult = cyst && assertCyst(await probePixels(scan, cyst), chapter.id);
    await page.screenshot({path: join(output, `${visit.id}-${chapter.id}-grayscale.png`)});
    await pane.locator('#overlay').click();
    const overlay = hash(await image());
    assert.notEqual(gray, overlay, chapter.id);
    comparable((await readSaved(pane, chapter.frame)).calipers, expected.calipers, `${chapter.id}/overlay`);
    await page.screenshot({path: join(output, `${visit.id}-${chapter.id}.png`)});
    rendered[chapter.id] = {gray, overlay, ...actual};
    if (cyst) rendered[chapter.id].cyst = cystResult;
    if (probe) {
      const overlayProbe = await probePixels(scan, probe);
      assertShadow(grayProbe, overlayProbe, chapter.id);
      const leaking = await probePixels(scan, probe, true);
      assert.throws(() => assertShadow(grayProbe, leaking, chapter.id), /overlay exposed hidden tissue/);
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
    const timeline = page.locator('#tourPosition');
    const start = Number(await timeline.inputValue());
    await page.locator('#playTour').click();
    await page.waitForFunction(frame => Number(document.querySelector('#tourPosition').dataset.displayed) > frame, start);
    await page.locator('#playTour').click();
    rendered[chapter.id].controls = {orbit: true, playback: true, reportLink: url};
  }
  const assets = new Set(config.parts.map(part => part.file));
  if (config.material.file) assets.add(config.material.file);
  for (const chapter of config.chapters) if (chapter.shadow) assets.add(chapter.shadow.file);
  await Promise.all(Array.from(assets, file => served(context, visit.mediaRoute + file)));
  for (const route of [visit.route, visit.route.replace(/\.html$/, '-sweep.html'),
    new URL(`../slicer-${visit.id}.js`, origin + visit.mediaRoute).pathname,
    new URL('../slicer-registered.js', origin + visit.mediaRoute).pathname,
    '/ultrasound-player/worked/tours/case-sweep-slicer.js',
    '/ultrasound-player/worked/tours/worked-slicer-report.js',
    '/ultrasound-player/worked/mesh-slicer.js', '/ultrasound-player/worked/mesh-bmode.js']) {
    if (!Object.hasOwn(servedRoutes, route)) await served(context, route);
  }

  return rendered;
}

async function checkFallback(browser, visit) {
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
      comparable((await readSaved(pane, sample.healthyFrame)).calipers, healthy.cuts[sample.healthy].calipers, sample.healthy);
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
      const scanOnly = Object.keys(visit.cuts[sample.affected].calipers).length === 0;
      if (scanOnly) {
        assert.ok(Object.values(failed.status).includes('unavailable'));
      } else {
        assert.ok(Object.values(failed.calipers).some(caliper => caliper.status === 'unavailable'));
      }
      assert.equal(await report.textContent(), await pane.locator('#value').textContent());
      missing = false;
      await pane.getByRole('button', {name: 'Retry missing anatomy'}).click();
      const config = JSON.parse(await pane.locator('#record').textContent()).workedSlicer;
      const authored = config.chapters.find(chapter => chapter.id === sample.affected);
      const expectedReport = authored.measurement || authored.observation;
      await report.filter({hasText: expectedReport}).waitFor({state: 'attached'});
      const restored = await readSaved(pane, sample.frame);
      comparable(restored.calipers, visit.cuts[sample.affected].calipers, `${sample.affected}/retry`);
      assert.equal(await report.textContent(), expectedReport);
      if (scanOnly) {
        assert.ok(authored.requiredParts.every(id => restored.status?.[id] !== 'unavailable'));
      } else {
        assert.equal(await report.textContent(), await pane.locator('#value').textContent());
      }
      assert.equal(new URL(page.url()).searchParams.get('chapter'), sample.affected);
      assert.equal(await pane.getByRole('button', {name: 'Retry missing anatomy'}).count(), 0);
      if (scoped) {
        await headline.waitFor();
        assert.equal(await headline.textContent(), savedHeadline);
        assert.equal(await page.locator('[data-impression-unavailable]').isVisible(), false);
      }
      results.push({mesh: sample.mesh, affected: sample.affected, failed: failed.calipers, restored: restored.calipers,
        ...(scoped && {reportSummaryRecovered: true})});
      await context.unroute(path, block);
    }
    return results;
  } finally {
    await context.close();
  }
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
    assert.equal(reportLinks.filter(href => href === url).length, 1);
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
      const position = Number(await page.locator('#tourPosition').inputValue());
      await page.locator('#playTour').click();
      await page.waitForFunction(frame => Number(document.querySelector('#tourPosition').dataset.displayed) > frame, position);
      await page.locator('#playTour').click();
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
  const result = {chromium: browser.version(), visits: {}, servedRoutes};
  for (const visit of visits) {
    result.visits[visit.id] = {saved: await checkVisit(context, page, visit), fallback: await checkFallback(browser, visit)};
    console.log(`${visit.id}: ${visit.chapters.length} saved chapters and missing-mesh retries passed`);
  }
  result.controls = await checkControls(page, controls);
  result.heldControls = await checkControls(page, heldControls);
  console.log(`${result.controls.length} control chapters passed`);
  if (heldControls.length) console.log(`${result.heldControls.length} held chapters replayed their ordinary acquisition`);
  for (const visit of visits) {
    const timing = result.visits[visit.id].timing = [];
    for (const chapter of visit.chapters) timing.push(await timeScan(page, visit, chapter));
  }
  await writeFile(join(output, 'browser.json'), JSON.stringify(result, null, 2) + '\n');
  assert.deepEqual(errors, []);
  for (const visit of Object.values(result.visits)) {
    assert.ok(visit.timing.every(run => run.p95 <= 16 && run.max <= 33), 'Idle-machine scan timing exceeded its budget');
  }
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}
