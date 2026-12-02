/** Reopen every standalone duplex station in the added route namespace. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const [overlay, origin, profilePath, output] = process.argv.slice(2);
const digest = value => createHash('sha256').update(value).digest('hex');
const json = async path => JSON.parse(await readFile(path, 'utf8'));
const {browser: profile} = await json(profilePath);
const receipt = await json(join(overlay, 'overlay-receipt.json'));
const rawRoutes = await readFile(join(overlay, 'routes.json'));
const routes = JSON.parse(rawRoutes);
assert.equal(digest(rawRoutes), receipt.routesSha256);
assert.deepEqual(profile.viewport, [1280, 800]);
assert.equal(profile.dpr, 1);
const {chromium} = await import(pathToFileURL(profile.module));
const browser = await chromium.launch({executablePath: profile.executablePath ?? profile.executable,
  chromiumSandbox: true, args: ['--enable-unsafe-swiftshader']});
const exam = new URL(receipt.duplex.route, origin);
await mkdir(output, {recursive: true});

async function servedBytes(context) {
  const additions = receipt.addedRoutes.filter(route => route.startsWith('/ultrasound-player/wave5c/'));
  assert.ok(additions.length > 650);
  const checked = {};
  for (let offset = 0; offset < additions.length; offset += 12) {
    await Promise.all(additions.slice(offset, offset + 12).map(async route => {
      const response = await context.request.get(new URL(route, origin).href);
      assert.equal(response.status(), 200, route);
      const bytes = await response.body();
      assert.equal(bytes.length, routes[route].bytes, route);
      const sha256 = digest(bytes);
      assert.equal(sha256, routes[route].sha256, route);
      checked[route] = sha256;
      await response.dispose();
    }));
  }
  return checked;
}

async function stationTiming(page, id) {
  return page.evaluate(async id => {
    const display = document.querySelector('#display');
    const scan = document.querySelector('#scan');
    const modes = [...document.querySelectorAll('[data-mode]:enabled')];
    const scratch = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
    const durations = Object.fromEntries(modes.map(button => [button.dataset.mode, []]));
    for (let sweep = 0; sweep <= 8; sweep += 1) {
      for (const button of modes) {
        await new Promise(resolve => requestAnimationFrame(resolve));
        const start = performance.now();
        button.click();
        await new Promise((resolve, reject) => {
          if (display.getAttribute('aria-busy') === 'false') { resolve(); return; }
          const observer = new MutationObserver(() => {
            if (display.getAttribute('aria-busy') !== 'false') return;
            clearTimeout(timeout);
            observer.disconnect();
            resolve();
          });
          const timeout = setTimeout(() => { observer.disconnect(); reject(Error(`Scan unavailable at ${id}`)); }, 5000);
          observer.observe(display, {attributes: true, attributeFilter: ['aria-busy']});
        });
        await scan.decode();
        const canvas = document.querySelector(button.dataset.mode === 'color' ? '#color' : '#spectrum');
        scratch.drawImage(canvas.hidden ? scan : canvas, 0, 0, 1, 1);
        scratch.getImageData(0, 0, 1, 1);
        if (sweep) durations[button.dataset.mode].push(performance.now() - start);
      }
    }
    return Object.fromEntries(Object.entries(durations).map(([mode, times]) => {
      const sorted = times.toSorted((left, right) => left - right);
      return [mode, {samplesMs: times, p95: sorted[Math.ceil(0.95 * sorted.length) - 1], max: sorted.at(-1)}];
    }));
  }, id);
}

try {
  assert.equal(browser.version(), '153.0.8010.12');
  const context = await browser.newContext({viewport: {width: 1280, height: 800}, deviceScaleFactor: 1});
  const served = await servedBytes(context);
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const stations = {};
  const ready = async () => {
    await page.locator('#display[aria-busy=false] #scanPlane:not([hidden])').waitFor();
    await page.locator('#scan').evaluate(image => image.decode());
  };
  for (const side of ['right', 'left']) {
    exam.searchParams.set('side', side);
    await page.goto(exam.href);
    await ready();
    const saved = receipt.duplex.stations.filter(id => id.startsWith(`${side}-`));
    assert.equal(saved.length, 9);
    for (const id of saved) {
      await page.locator('#station').selectOption(id);
      await page.locator('[data-mode=transverse]').click();
      await ready();
      assert.equal(await page.locator('#station').inputValue(), id);
      assert.match(await page.locator('#scan').getAttribute('alt'), new RegExp(side, 'i'));
      await page.screenshot({path: join(output, `${id}-grayscale.png`)});
      await page.locator('[data-mode=color]').click();
      await ready();
      assert.equal(await page.locator('#color').isVisible(), true, id);
      await page.screenshot({path: join(output, `${id}-color.png`)});
      const spectral = page.locator('[data-mode=spectral]');
      assert.equal(await spectral.isEnabled(), !id.endsWith('-bulb'), id);
      if (await spectral.isEnabled()) {
        await spectral.click();
        await ready();
        await page.locator('#scale').selectOption('9000');
        assert.match(await page.locator('#velocityReadout').textContent(), /PSV .* EDV .* cm\/s/);
        await page.screenshot({path: join(output, `${id}-spectral.png`)});
      }
      stations[id] = await stationTiming(page, id);
      console.log(`${id} ${JSON.stringify(stations[id])}`);
    }
  }
  const proof = {routesSha256: receipt.routesSha256, chromium: browser.version(), viewport: profile.viewport,
    dpr: profile.dpr, stations, served, errors};
  await writeFile(join(output, 'stations.json'), JSON.stringify(proof, null, 2) + '\n');
  assert.deepEqual(errors, []);
  for (const [id, modes] of Object.entries(stations)) {
    for (const [mode, run] of Object.entries(modes)) {
      assert.ok(run.p95 <= 16 && run.max <= 33, `${id}/${mode} exceeded the idle timing gate`);
    }
  }
} finally {
  await browser.close();
}
