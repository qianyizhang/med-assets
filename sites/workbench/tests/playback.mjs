// Exercise a fully assembled local study through the source players.
import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
import path from 'node:path';

const entry = new URL('index.html', process.argv[2] || 'http://127.0.0.1:8874/');
const captures = process.argv[3];
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox: true,
  args: ['--enable-unsafe-swiftshader'],
});

try {
  if (captures) await mkdir(captures, { recursive: true });
  const page = await browser.newPage({ viewport: { width: 1360, height: 900 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const capture = async (name) => {
    if (captures) await page.screenshot({ path: path.join(captures, name + '.png') });
  };
  await page.goto(entry.href);
  const base = new URL('./', page.url());
  await page.getByRole('link', { name: 'Development reviews', exact: true }).click();
  const panels = page.locator('#panels a');
  await panels.first().waitFor();
  assert.deepEqual(await panels.allTextContents(), ['Review', 'Assets', 'Coverage']);
  await page.getByRole('link', { name: 'Standalone sweeps', exact: true }).click();
  await page.waitForURL(new URL('index.html', base).href);
  await page.waitForFunction(() => typeof abdomenTours !== 'undefined' && typeof abdomenReferences !== 'undefined');
  const expected = await page.evaluate(async () => {
    const pairs = abdomenTours.flatMap(sweep => sweep.keyframes.map(key => {
      const reference = abdomenReferences[key.referenceId];
      if (!reference?.credit || !reference.path) throw Error('Missing reference ' + key.referenceId);
      return {
        id: sweep.id, frame: key.frame,
        scan: sweep.assetRoot + 'media/scan-' + String(key.frame).padStart(2, '0') + '.webp',
        reference: reference.path,
      };
    }));
    await Promise.all(pairs.flatMap(pair => [pair.scan, pair.reference]).map(async path => {
      const image = new Image();
      image.src = path;
      await image.decode().catch(() => { throw Error('Cannot decode ' + path); });
    }));
    return pairs;
  });
  const key = expected.find(row => row.id === 'gallbladder' && row.frame === 48);
  const frame = new URL('?sweep=' + key.id + '&frame=' + key.frame, entry);
  await page.goto(frame.href);
  await page.waitForFunction(() => document.querySelector('#position')?.value === '48'
    && document.querySelector('#scan')?.src.endsWith('scan-48.webp') && document.querySelector('#ref'));
  assert.equal(await page.locator('#ref').evaluate(image => image.src), new URL(key.reference, base).href);
  await capture('keyframe');
  const missing = new URL(key.reference, base).href;
  await page.route(missing, route => route.fulfill({ status: 404 }));
  await page.reload();
  await page.getByText('Clinical reference unavailable.', { exact: true }).waitFor();
  await page.locator('#scan').evaluate(image => image.decode());
  assert.ok(await page.locator('#referenceSources a').count());
  await page.unroute(missing);
  await page.goto(entry.href);
  await page.locator('#play:enabled').waitFor();
  const initial = await page.locator('#position').inputValue();
  await page.locator('#play').click();
  await page.waitForFunction(start => {
    const position = document.querySelector('#position').value;
    return position !== start && document.querySelector('#scan')?.src.endsWith('scan-' + position.padStart(2, '0') + '.webp');
  }, initial);
  await page.locator('#play').click();
  await capture('sweep');
  if (base.pathname.startsWith('/_preview/')) {
    for (const path of ['tours/index.html', 'cases/index.html', 'tours/aaa/index.html', 'tours/aaa/aaa-positive.html']) {
      const response = await page.request.get(new URL(path, base).href);
      assert.equal(response.status(), 200);
      assert.equal(response.url(), new URL('worked/' + path, base).href);
    }
    const manifest = await (await page.request.get(new URL('development/asset-inventory.json', base).href)).json();
    const { cardiac, duplex } = manifest.workedAcquisitions?.standalone ?? {};
    if (cardiac) {
      await page.locator('#sweepPicker').selectOption('cardiac-a4c');
      await page.waitForURL(new URL(cardiac + '?view=plax', base).href);
    }
    const review = new URL('development/', entry);
    await page.goto(review.href);
    if (duplex) {
      await page.locator('#duplex-link').click();
      await page.waitForURL(new URL(duplex, base).href);
      await page.goto(review.href);
    }
    await page.locator('#worked-tours-link[href*="worked/"]').waitFor();
    const registered = manifest.workedAcquisitions?.visits['aaa-negative']?.['mid-aorta'];
    await page.getByRole('link', {name: 'Worked tours', exact: true}).click();
    await page.waitForURL(new URL('worked/tours/index.html', base).href);
    await page.getByRole('link', {name: 'AAA screening', exact: true}).click();
    await page.getByRole('link', {name: 'Negative screen', exact: true}).click();
    // Wait for the initial iframe to size itself above the report before clicking.
    await page.locator('#playTour:enabled').waitFor();
    const saved = page.locator('#reportEvidence a').filter({hasText: 'Mid aorta at the renal level'});
    await saved.click();
    // The mounted tour updates browser history and acknowledges the iframe seek separately.
    if (registered) await page.waitForURL(new URL(registered.url, base).href);
    await page.locator('#mid-aorta').waitFor();
    const standalone = page.locator('#openSweep[href*="chapter=mid-aorta"]');
    await standalone.waitFor();
    await page.locator('#playTour:enabled').waitFor();
    const iframe = page.locator('#player iframe');
    const acquisition = iframe.contentFrame();
    await acquisition.locator(registered ? '#scan' : '#scanCanvas').waitFor();
    assert.equal(await acquisition.locator('#position').inputValue(), '14');
    const frameURL = new URL(await iframe.getAttribute('src'), page.url());
    // The registered player keeps its iframe mounted when seeking between chapters.
    if (!registered) assert.equal(frameURL.searchParams.get('chapter'), 'mid-aorta');
    const standaloneURL = new URL(await standalone.getAttribute('href'), page.url());
    assert.equal(standaloneURL.searchParams.get('frame'), '14');
    const sweepPath = registered ? registered.url.split('?')[0].replace(/\.html$/, '-sweep.html')
      : 'worked/tours/aaa/sweep.html';
    assert.equal(frameURL.pathname, new URL(sweepPath, base).pathname);
    assert.equal(standaloneURL.pathname, frameURL.pathname);
    const start = await page.locator('#tourPosition').inputValue();
    await page.locator('#playTour').click();
    await page.waitForFunction(frame => document.querySelector('#tourPosition').value !== frame, start);
    await page.locator('#playTour').click();
    await capture('worked');
  }
  assert.deepEqual(errors, []);
  const worked = base.pathname.startsWith('/_preview/') ? ' and isolated Worked playback' : '';
  console.log('PASS Standalone sweep, ' + expected.length + ' exact scan/reference pairs, saved frame, missing-reference recovery' + worked + '.');
} finally {
  await browser.close();
}
