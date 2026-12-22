import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { readFile } from 'node:fs/promises';
import { checkWorkedDelivery } from './worked-delivery.mjs';

const tour = '/#/use-cases/ultrasound-abdomen/gallbladder';
const assets = '/#/use-cases/ultrasound-assets';
const development = '/#/use-cases/ultrasound-development';

export async function checkUltrasound({ browser, base, capture, builtApp }) {
  const page = await browser.newPage({ viewport: { width: 1024, height: 768 } });
  const waitForRoute = (route) => page.waitForURL((url) => url.hash === route.slice(1), { waitUntil: 'domcontentloaded' });
  await page.goto(base + '/#/use-cases');
  await page.getByRole('link', { name: 'Ultrasound Anatomy →', exact: true }).click();
  await page.getByRole('heading', { name: 'Standalone sweeps' }).waitFor();
  await page.getByRole('link', { name: 'Open Abdomen tour →' }).click();
  await waitForRoute(tour);
  const first = page.getByRole('button', { name: 'Select marker A' });
  const other = page.getByRole('button', { name: 'Select marker B' });
  await other.click();
  assert.match(await page.locator('.ga-ultrasound-answer').textContent(), /in the liver/);
  await first.focus();
  await first.press('Enter');
  assert.match(await page.locator('.ga-ultrasound-answer').textContent(), /^Correct/);
  assert.equal(await first.getAttribute('aria-pressed'), 'true');
  await page.screenshot({ path: path.join(capture, 'abdominal-ultrasound.png'), fullPage: true });

  const scan = await page.locator('.ga-ultrasound-image img').getAttribute('src');
  const scanRead = await page.request.get(new URL(scan, base).href);
  assert.equal(scanRead.status(), 200);
  assert.equal(scanRead.headers()['content-type'], 'image/webp');
  assert.equal(createHash('sha256').update(await scanRead.body()).digest('hex'), scan.split('/')[2]);
  await page.getByRole('button', { name: 'Matching anatomical section' }).click();
  await page.getByRole('img', { name: /gallbladder in green/ }).waitFor();
  await first.waitFor();
  assert.equal(await first.getAttribute('aria-pressed'), 'true');
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

  await page.getByRole('link', { name: 'Inspect assets used at this stop →' }).click();
  await waitForRoute(assets + '/gallbladder?from=gallbladder');
  await page.getByRole('link', { name: 'Open related Library revision →' }).waitFor();
  await page.getByRole('link', { name: 'Liver and surrounding anatomy', exact: true }).click();
  await page.getByRole('img', { name: 'Anterior s1233 digestive assembly' }).waitFor();
  await page.locator('.ga-ultrasound-review img').evaluateAll((images) => Promise.all(images.map((image) => image.decode())));
  await page.screenshot({ path: path.join(capture, 'ultrasound-asset-review.png'), fullPage: true });
  await page.getByRole('link', { name: /Return to .*gallbladder/ }).click();
  await waitForRoute(tour);

  await page.route('**/assets/*/gallbladder-grayscale.webp', (route) => route.fulfill({ status: 503 }));
  await page.reload();
  await page.getByRole('status').filter({ hasText: 'Synthetic ultrasound unavailable' }).waitFor();
  assert.equal(await first.count(), 0);
  await page.getByRole('button', { name: 'Matching anatomical section' }).click();
  await first.waitFor();
  await page.getByRole('link', { name: 'Inspect assets used at this stop →' }).click();
  await page.getByRole('heading', { name: 'Ultrasound asset review' }).waitFor();

  const catalogue = await page.request.get(base + '/api/gallery/v1/studies');
  const { lessons } = await catalogue.json();
  assert.deepEqual(lessons.find(({ id }) => id === 'ultrasound-abdomen')?.stops, ['gallbladder']);
  const discovery = JSON.parse(await readFile(path.join(builtApp, 'src/content/gallery/teaching-inputs/ultrasound-discovery.json')));
  await checkDiscovery(page, base, capture, discovery, lessons);
  await checkUltrasoundDevelopment({ browser, base, capture, builtApp });
  await checkWorkedExams({ browser, base, capture, builtApp });
  await page.goto(base + assets + '/unknown');
  await page.getByRole('heading', { name: 'View unavailable' }).waitFor();
}

export async function checkWorkedExams({ browser, base, capture, builtApp }) {
  const prefix = '/ultrasound-player/worked/';
  const visits = JSON.parse(await readFile(path.join(builtApp, 'src/content/gallery/teaching-inputs/ultrasound-worked.json')));
  const { routes } = JSON.parse(await readFile(path.join(builtApp, 'release/manifest.json')));
  const page = await browser.newPage({ viewport: { width: 1250, height: 900 } });
  const external = [];
  const errors = [];
  const failures = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('response', response => {
    if (new URL(response.url()).pathname.startsWith(prefix) && response.status() >= 400) failures.push(response.url());
  });
  await page.route('**/*', route => {
    const request = new URL(route.request().url());
    if (request.origin === new URL(base).origin) return route.continue();
    external.push(request.href);
    return route.abort();
  });
  const url = relative => base + prefix + relative;
  try {
    await page.goto(base + '/#/use-cases/ultrasound');
    const groups = page.locator('.ga-worked-groups');
    await groups.locator('summary').first().waitFor();
    assert.equal(await groups.locator('summary').count(), 10);
    assert.deepEqual(await groups.locator('a').evaluateAll(links => links.map(link => new URL(link.href).pathname)),
      visits.map(visit => prefix + visit.route));
    await groups.locator('summary').first().click();
    if (capture) await groups.screenshot({ path: path.join(capture, 'worked-exam-index.png') });
    const discovery = JSON.parse(await readFile(path.join(builtApp, 'src/content/gallery/teaching-inputs/ultrasound-discovery.json')));
    for (const model of Object.values(discovery.workedAssets)) {
      const family = discovery.families[model.asset] ?? model.asset.replaceAll(':', '-');
      await page.goto(base + '/#/library/' + family + '/' + model.revision + '?file=' + model.sha256);
      await page.getByText(model.sha256, { exact: true }).waitFor();
      const href = await page.getByRole('link', { name: 'Download exact packed mesh' }).getAttribute('href');
      assert.equal(href, prefix + 'pathology/meshes/' + model.sha256 + '.mesh');
      const resource = await page.request.get(base + href);
      assert.equal(resource.status(), 200);
      const mesh = await resource.body();
      assert.equal(mesh.length, model.bytes);
      assert.equal(createHash('sha256').update(mesh).digest('hex'), model.sha256);
      for (const use of model.workedUses) {
        const link = page.getByRole('link', { name: use.visit + ' · ' + use.chapter, exact: true });
        assert.equal(await link.getAttribute('href'), use.url);
        if (!use.review) continue;
        const task = link.locator('../..');
        await task.locator('summary').click();
        assert.equal(await task.locator('dt').count(), 4);
        assert.ok(await task.getByText(use.review.task, { exact: true }).isVisible());
        await task.locator('img').evaluate(image => image.decode());
      }
    }
    const newRoutes = new Map([
      ['echo-normal', 'a4c-section'],
      ['echo-aortic-stenosis', 'plax-section'],
      ['pregnancy-early-abnormal', 'tubal-measure'],
      ['pregnancy-first-abnormal', 'nt'],
      ['aaa-positive', 'sac-maximum'],
    ]);
    const sweeps = new Map();
    let missing;
    for (const visit of visits) {
      const chapter = newRoutes.get(visit.id);
      const route = url(visit.route) + (chapter ? '?chapter=' + chapter : '');
      await page.goto(route, { waitUntil: 'domcontentloaded' });
      await page.locator('.chapters a[data-chapter]').first().waitFor({ state: 'attached' });
      assert.equal(await page.locator('.chapters a[data-chapter]').count(), visit.chapters, visit.id);
      const target = await page.locator('[data-sweep-url]').getAttribute('data-sweep-url');
      sweeps.set(visit.id, new URL(target, route).href);
      const player = page.frameLocator('#player iframe');
      await player.locator('#scan, #scanCanvas').waitFor();
      const chapterPanel = page.locator('.chapter:not([hidden])');
      if (chapter) {
        assert.equal(await chapterPanel.getAttribute('id'), chapter);
        // The historical 3D companions stay on the ordinary case routes.
        const ordinary = url(path.posix.join(path.posix.dirname(visit.route), visit.id + '.html')) + '?chapter=' + chapter;
        if (ordinary !== route) await page.goto(ordinary, { waitUntil: 'domcontentloaded' });
        await chapterPanel.locator('.pathology-exemplar summary').click();
        const viewer = chapterPanel.frameLocator('.pathology-exemplar iframe');
        await viewer.locator('canvas').waitFor();
        const part = viewer.getByRole('checkbox').first();
        await part.uncheck();
        await part.check();
        if (capture) await chapterPanel.screenshot({ path: path.join(capture, `worked-${visit.id}.png`) });
        missing ??= { route: ordinary, chapter };
      }
      const book = await page.request.get(url('cases/' + visit.id + '.html'));
      assert.equal(book.status(), 200, visit.id);
      assert.match(await book.text(), /id="impression"/);
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(external, []);
    assert.deepEqual(failures, []);

    const citations = await page.request.get(url('cases/echo-normal.html'));
    const text = await citations.text();
    assert.match(text, /Source only/);
    assert.match(text, /CC BY-NC-ND 4\.0/);
    assert.doesNotMatch(text, /reference\/bse\/ERP-/);
    assert.equal((await page.request.get(url('cardiac/reference/bse/ERP-20-0026inf1.jpg'))).status(), 404);
    const directory = await page.request.get(url('composed-tour/'));
    assert.equal(directory.status(), 200);
    const bound = routes[prefix + 'composed-tour/index.html'];
    assert.equal(createHash('sha256').update(await directory.body()).digest('hex'), bound.sha256);

    await page.route('**/worked/pathology/meshes/*.mesh', route => route.fulfill({ status: 404 }));
    await page.goto(missing.route);
    const disclosure = page.locator(`#${missing.chapter} .pathology-exemplar`);
    await disclosure.locator('summary').click();
    await disclosure.frameLocator('iframe').locator('#status').filter({ hasText: '3D anatomy unavailable' }).waitFor();
    await page.frameLocator('#player iframe').locator('#scan, #scanCanvas').waitFor();
    await checkWorkedDelivery({ browser, base, capture, routes, prefix, sweeps });
    console.log(`PASS offline Gallery worked exams: ${visits.length} visits, ${visits.reduce((count, visit) => count + visit.chapters, 0)} chapter links, source-only media and missing companion recovery.`);
  } finally {
    await page.close();
  }
}

export async function checkUltrasoundDevelopment({ browser, base, capture, builtApp }) {
  const progress = path.join(builtApp, 'src/content/gallery/ultrasound-progress');
  const { cards, campaign } = JSON.parse(await readFile(path.join(progress, 'index.json')));
  const page = await browser.newPage({ viewport: { width: 1360, height: 960 } });
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    return url.origin === new URL(base).origin ? route.continue() : route.abort();
  });
  try {
    await page.goto(base + development);
    await page.getByRole('heading', { name: 'Ultrasound Development', exact: true }).waitFor();
    const metrics = page.getByRole('definition').filter({ hasText: `${campaign.governedChapters} / ${campaign.chapters}` });
    assert.equal(await metrics.count(), 1);
    assert.equal(await page.locator('.ga-ultrasound-progress').count(), cards.length);
    for (const slug of cards) {
      const folder = path.join(progress, slug);
      const record = JSON.parse(await readFile(path.join(folder, 'record.json')));
      const card = page.locator('.ga-ultrasound-progress').filter({
        has: page.getByRole('heading', { name: record.cardTitle, exact: true }),
      });
      await card.locator('summary').click();
      const images = card.getByRole('img');
      assert.equal(await images.count(), record.figures.length);
      for (const [index, figure] of record.figures.entries()) {
        const img = images.nth(index);
        assert.equal(await img.getAttribute('alt'), figure.alt);
        await img.scrollIntoViewIfNeeded();
        const received = await img.evaluate(async element => {
          await element.decode();
          const bytes = await fetch(element.currentSrc).then(response => response.arrayBuffer());
          return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)));
        });
        assert.equal(Buffer.from(received).toString('hex'), createHash('sha256').update(await readFile(path.join(folder, figure.file))).digest('hex'));
      }
      if (capture && record.previous === null) {
        await card.screenshot({ path: path.join(capture, `development-${slug}.png`) });
      }
      await card.getByRole('link', { name: /Open exact AssetKit revision/ }).click();
      await page.getByRole('heading', { name: record.revisionTitle, exact: true }).waitFor();
      const exports = [record, ...(record.companionMeshes ?? [])];
      const links = page.locator('a[download]');
      assert.equal(await links.count(), exports.length);
      for (const [index, item] of exports.entries()) {
        const [download] = await Promise.all([
          page.waitForEvent('download'), links.nth(index).click(),
        ]);
        const bytes = await readFile(await download.path());
        assert.equal(bytes.byteLength, item.export.bytes);
        assert.equal(createHash('sha256').update(bytes).digest('hex'), item.export.sha256);
      }
      await page.getByRole('link', { name: '← Ultrasound Development' }).click();
    }
    console.log(`PASS offline Ultrasound Development: ${cards.length} cards, decoded exact witnesses and verified mesh downloads.`);
  } finally {
    await page.close();
  }
}


async function checkDiscovery(page, base, capture, catalog, lessons) {
  const go = hash => page.goto(base + '/#/' + hash);
  const href = (tour, stop) => '#/use-cases/sweep-' + tour.id + '/' + stop.id;
  await go('use-cases/ultrasound');
  const collection = await page.locator('.ga-sweep-groups a').evaluateAll(links => links.map(link => link.hash));
  assert.deepEqual(new Set(collection), new Set(catalog.tours.flatMap(t => t.stops.map(s => href(t, s)))));
  await page.locator('summary').filter({ hasText: /^Breast$/ }).click();
  await page.getByRole('link', { name: 'Upper layer view', exact: true }).click();
  await page.getByRole('heading', { name: 'Right breast layers sweep' }).waitFor();
  const player = page.frameLocator('iframe');
  await player.locator('#scan').waitFor();
  await player.locator('#sceneHelp').waitFor();
  await player.getByRole('button', { name: 'Play sweep' }).click();
  await player.getByRole('button', { name: 'Pause' }).click();
  await page.screenshot({ path: path.join(capture, 'sweep-breast.png') });
  await page.getByRole('link', { name: 'fibroglandular-zone · r01' }).click();
  await page.getByRole('link', { name: /HRA female mammary pair/ }).click();
  await page.getByRole('heading', { level: 1 }).waitFor();
  assert.match(new URL(page.url()).hash, /library\/breasts_hra$/);
  await page.getByRole('link', { name: /Right breast ultrasound teaching surfaces · r01 · fibroglandular-zone/ }).click();
  await page.getByRole('link', { name: 'Upper layer view', exact: true }).click();
  await player.locator('#position[value]').waitFor({ state: 'attached' });
  await page.getByRole('link', { name: '← Ultrasound Anatomy' }).click();

  await go('library');
  const placenta = Object.values(catalog.assets).find(m => m.asset.endsWith(':pregnancy-late') && m.port === 'placenta');
  await page.getByRole('searchbox', { name: 'Search assets' }).fill(placenta.sha256);
  await page.getByRole('button', { name: 'Search', exact: true }).click();
  await page.locator('.ga-asset').first().click();
  await page.getByText(placenta.sha256, { exact: true }).waitFor();
  const downloading = page.waitForEvent('download');
  await page.getByRole('link', { name: 'Download exact packed mesh' }).click();
  const saved = await downloading;
  assert.equal(saved.suggestedFilename(), 'placenta.mesh');
  assert.equal(createHash('sha256').update(await readFile(await saved.path())).digest('hex'), placenta.sha256);
  await page.screenshot({ path: path.join(capture, 'library-placenta.png') });
  await page.locator('a[href="#/use-cases/sweep-pregnancy-late-presentation/frame-30"]').click();
  await player.locator('#scan').waitFor();
  assert.equal(await player.locator('#position').inputValue(), '30');
  await page.getByRole('link', { name: '← Ultrasound Anatomy' }).click();

  for (const tour of catalog.tours) {
    const lesson = lessons.find(lesson => lesson.id === 'sweep-' + tour.id);
    assert.deepEqual(lesson?.stops, tour.stops.map(stop => stop.id));
    for (const stop of tour.stops) {
      // A hash change reuses the Gallery shell while opening a fresh native player.
      await page.evaluate(hash => { location.hash = hash; }, href(tour, stop));
      await page.locator('nav[aria-label="Named keyframes"] a[aria-current="page"]')
        .filter({ hasText: stop.label }).waitFor();
      const active = page.frameLocator('iframe[src$="sweep=' + tour.id + '&frame=' + stop.frame + '"]');
      await active.locator('#scan').waitFor();
      if (stop === tour.stops[0]) await active.locator('#sceneHelp').waitFor();
      assert.equal(await active.locator('#position').inputValue(), String(stop.frame));
      assert.ok(await active.locator('#scan').evaluate(img => img.complete && img.naturalWidth > 0));
    }
  }
  for (const model of Object.values(catalog.assets)) {
    const family = catalog.families[model.asset] ?? model.asset.replaceAll(':', '-');
    await page.evaluate(hash => { location.hash = hash; },
      '#/library/' + family + '/' + model.revision + '?file=' + model.sha256);
    await page.getByText(model.sha256, { exact: true }).waitFor();
    const link = page.getByRole('link', { name: 'Download exact packed mesh' });
    const response = await page.request.get(new URL(await link.getAttribute('href'), base).href);
    const bytes = await response.body();
    assert.equal(response.status(), 200);
    assert.equal(bytes.length, model.bytes);
    assert.equal(createHash('sha256').update(bytes).digest('hex'), model.sha256);
    const key = model.asset + '@' + model.revision + ':' + model.port;
    const back = await page.locator('.ga-sweep-stops a').evaluateAll(links => links.map(link => link.hash));
    assert.deepEqual(new Set(back), new Set(catalog.tours.filter(t => t.exports.includes(key)).flatMap(t => t.stops.map(s => href(t, s)))));
  }
  // A corrupt native mesh must withhold the 3D scene while leaving the saved scan usable.
  const broken = '**/geometry/' + placenta.sha256 + '.mesh';
  await page.route(broken, route => route.fulfill({ status: 200, body: 'damaged mesh' }));
  await go('use-cases/sweep-pregnancy-late-presentation/frame-30');
  await player.locator('#sceneStatus').filter({ hasText: /unavailable/ }).waitFor();
  await player.locator('#scan').waitFor();
  await page.unroute(broken);
  await page.reload();
  await player.locator('#sceneHelp').waitFor();

  for (const [id, ref] of Object.entries(catalog.references)) {
    assert.ok(ref.credit && ref.url && ref.licenseUrl, id);
    if (ref.disposition) {
      assert.equal(ref.path, undefined);
      assert.match(ref.disposition, /Source only/);
      continue;
    }
    const response = await page.request.get(base + '/ultrasound-player/' + ref.path);
    assert.equal(response.status(), 200, id);
    const bytes = await response.body();
    assert.equal(bytes.length, ref.bytes);
    assert.equal(createHash('sha256').update(bytes).digest('hex'), ref.sha256, id);
  }
  await go('library/' + catalog.families[placenta.asset] + '/r04?file=' + '0'.repeat(64));
  await page.getByRole('heading', { name: 'View unavailable' }).waitFor();
  for (const [route, frame] of [['breast', 'invalid'], ['unknown', 'frame-12']]) {
    await go('use-cases/sweep-' + route + '/' + frame);
    await page.getByRole('heading', { name: 'View unavailable' }).waitFor();
  }
  console.log('Verified', collection.length, 'named keyframes and', Object.keys(catalog.assets).length, 'exact sweep exports');
}
