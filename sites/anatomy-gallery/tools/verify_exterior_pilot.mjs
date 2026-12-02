// Run against a loopback Gallery preview or the matching Workbench player.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const root = new URL(process.argv[2]);
assert.ok(['127.0.0.1', 'localhost'].includes(root.hostname));
const bindings = JSON.parse(await readFile(new URL(
  '../../../models/breast_ultrasound/recipes/exterior-bindings/bindings.json', import.meta.url)));
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({ executablePath: process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox: true, args: ['--enable-unsafe-swiftshader'] });
try {
  for (const sweep of ['breast', 'breast-subareolar', 'axilla']) {
    const page = await browser.newPage({viewport: {width: 1280, height: 800}});
    const paths = new Set();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('response', response => {
      if (response.ok()) paths.add(new URL(response.url()).pathname.split('/').at(-1));
    });
    // Measure CPU work submitted by the locator's render callback alongside the
    // warmed scan update. Wall-clock vsync intervals include display scheduling.
    await page.addInitScript(() => {
      const schedule = window.requestAnimationFrame.bind(window);
      window.drawTimes = [];
      window.requestAnimationFrame = callback => schedule(stamp => {
        const start = performance.now();
        callback(stamp);
        if (callback.name === 'render') window.drawTimes.push(performance.now() - start);
      });
    });
    await page.goto(new URL('index.html?sweep=' + sweep, root).href);
    await page.waitForFunction(() => !document.querySelector('#torsoOpacity').disabled);
    for (const binding of Object.values(bindings[sweep] || {})) {
      assert.ok(paths.has(binding.base + '.mesh'), sweep);
      if (!binding.field) continue;
      assert.ok(paths.has(binding.field + '.raw'), sweep);
      assert.ok(!paths.has(binding.result + '.mesh'), 'Loaded baked target: ' + sweep);
    }
    const result = await page.evaluate(async () => {
      const seek = document.querySelector('#position');
      const section = document.querySelector('#section');
      const nextFrame = () => new Promise(resolve => requestAnimationFrame(resolve));
      const times = [];
      for (const overlay of [false, true]) {
        if (overlay) await section.onclick();
        for (let pass = 0; pass < 3; pass++) {
          for (let i = 0; i <= 48; i++) {
            await nextFrame();
            const frame = (i + 1) % 49;
            seek.value = String(frame);
            const start = performance.now();
            const previousDraws = window.drawTimes.length;
            seek.dispatchEvent(new Event('input'));
            const expected = (overlay ? 'section-' : 'scan-') + String(frame).padStart(2,'0') + '.webp';
            const shown = () => document.querySelector('#scan')?.src.endsWith(expected);
            while (!shown() && performance.now() - start < 5000) await nextFrame();
            if (!shown()) throw new Error('Missing saved image ' + expected);
            const update = performance.now() - start;
            await nextFrame();
            if (pass && window.drawTimes.length === previousDraws) throw new Error('No locator draw at ' + frame);
            if (pass) times.push(update + window.drawTimes.at(-1));
          }
        }
      }
      times.sort((a, b) => a - b);
      return {samples: times.length, p95: times[Math.ceil(.95 * times.length) - 1], max: times.at(-1)};
    });
    console.log(sweep, JSON.stringify(result));
    assert.ok(result.p95 <= 16, `Idle scan and locator update exceeded 16 ms: ${sweep}`);
    assert.deepEqual(errors, []);
    await page.close();
  }
  const page = await browser.newPage();
  await page.route('**/exteriors/*.raw', route => route.abort());
  await page.goto(new URL('index.html?sweep=axilla', root).href);
  await page.getByText('3D probe and scan plane unavailable.', {exact: true}).waitFor();
  assert.ok(await page.locator('#scan').isVisible());
  await page.close();
} finally {
  await browser.close();
}
