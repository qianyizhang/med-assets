// Check the exact use and its evidence through the normal Workbench routes.
import assert from 'node:assert/strict';

const base = new URL(process.argv[2]);
const url = new URL('development/assets.html', base);
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({executablePath: process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox: true, args: ['--enable-unsafe-swiftshader']});

try {
  const page = await browser.newPage({viewport: {width: 1460, height: 910}});
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(new URL('development/', base).href);
  assert.match(new URL(page.url()).pathname, /\/development\/assets\.html$/);
  const manifest = await (await page.request.get(new URL('asset-inventory.json', page.url()).href)).json();
  await page.locator('#build-identity').filter({hasText:manifest.preview.manifestSha256.slice(0, 12)}).waitFor();
  const {reviewSnapshot: snapshot} = manifest;
  const batch = 'asset-reviews/pregnancy-torsos-wave-5a/reviews.json';
  const groups = snapshot.batches[batch].torso;
  assert.deepEqual(groups.map(group => [group.title, group.uses.length]),
    [['7–12 weeks', 3], ['20 weeks', 5], ['32 weeks', 3]]);
  const keys = groups.flatMap(group => group.uses);
  assert.equal(new Set(keys.map(key => snapshot.uses[key].binding)).size, 4);
  await page.locator('#review-batch').selectOption(process.argv[3] || batch).catch(async cause => {
    throw Error(await page.locator('#queue-status').textContent() + ' · ' +
      await page.locator('#issues').textContent(), {cause});
  });
  const canvas = page.locator('#compare-mesh');
  const queue = page.locator('#queue-items');
  const evidence = page.locator('#evidence');
  async function verifyUse(key) {
    const use = snapshot.uses[key];
    await page.waitForFunction(key => location.hash === '#' + key, key);
    await canvas.locator('xpath=self::*[@data-frame="' + use.placement.frame + '"]').waitFor();
    assert.equal(await canvas.getAttribute('data-selected'), use.geometry);
    assert.equal(await new URL(await page.locator('#review-player').getAttribute('href')).searchParams.get('frame'),
      String(use.placement.frame));
    assert.match(await evidence.textContent(), new RegExp(use.binding.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
    assert.ok((await evidence.textContent()).includes(use.task));
    assert.equal(await evidence.locator('.scores dt').count(), 4);
    const scores = Object.values(use.scores);
    const quality = scores.every(score => score === 4) ? 'Exemplar' : 'Qualified';
    assert.equal(await evidence.locator('.rating').innerText(),
      quality + ' · ' + scores.reduce((total, score) => total + score, 0) + '/16');
    const witness = evidence.locator('img').first();
    assert.equal(await witness.getAttribute('src'), use.witness);
    await witness.evaluate(image => image.decode());
    assert.equal(await queue.locator('[aria-current="true"]').count(), 1);
  }
  if (!process.argv[3] || process.argv[3] === batch) {
    await queue.locator('summary').first().waitFor();
    assert.deepEqual(await queue.locator('summary').allTextContents(),
      ['7–12 weeks · 3 uses', '20 weeks · 5 uses', '32 weeks · 3 uses']);
    assert.equal(await queue.locator('[data-queue-entry]').count(), 11);
    assert.match(await page.locator('#queue-status').innerText(), /3 geometry groups · 4 exact AssetKit bindings · 11 teaching uses/);
    await verifyUse(keys[0]);
    assert.match(await queue.locator('details').first().innerText(), /r02:torso.*r03:torso/s);
    await page.locator('#compare-substitution').filter({hasText:'untested'}).waitFor();
    const labels = page.locator('#compare-labels span');
    assert.deepEqual(await labels.allTextContents(), groups.map(group => group.title));
    await canvas.focus();
    await page.keyboard.press('ArrowRight');
    await page.waitForTimeout(120);
    const labelPositions = () => labels.evaluateAll(nodes => nodes.map(label => label.style.left));
    const position = await labelPositions();
    const before = await canvas.screenshot();
    await page.locator('#review-next').click();
    await verifyUse(keys[1]);
    assert.deepEqual(await labelPositions(), position);
    assert.notDeepEqual(await canvas.screenshot(), before);
    await page.locator('#review-prev').click();
    await verifyUse(keys[0]);
    await page.setViewportSize({width: 1280, height: 800});
    await queue.locator('summary').nth(1).click();
    await verifyUse(keys[3]);
    await page.locator('#review-prev').click();
    await verifyUse(keys[2]);
    await page.locator('#review-next').click();
    await verifyUse(keys[3]);
    await queue.locator('summary').nth(2).click();
    await verifyUse(keys[8]);
    const layer = page.locator('#compare-layers label:not(.selected-variant) input').first();
    const beside = await canvas.screenshot();
    await layer.uncheck();
    assert.notDeepEqual(await canvas.screenshot(), beside);
    await layer.check();
    await page.locator('#compare-layout').selectOption('center');
    assert.notDeepEqual(await canvas.screenshot(), beside);
    if (process.env.WORKBENCH_SCREENSHOT_DIR) {
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({path: process.env.WORKBENCH_SCREENSHOT_DIR + '/review-overlay-laptop.png'});
      await page.setViewportSize({width: 1460, height: 910});
      await page.locator('#compare-layout').selectOption('beside');
      await verifyUse(keys[8]);
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({path: process.env.WORKBENCH_SCREENSHOT_DIR + '/review-desktop.png'});
    }

    const broken = new URL(snapshot.uses[keys[3]].mesh, base).pathname;
    const failedURL = new URL(url);
    failedURL.hash = keys[3];
    await page.route('**' + broken, route => route.fulfill({status: 200, body: 'corrupt mesh'}));
    await page.goto(failedURL.href);
    await page.locator('#compare-status').filter({hasText:'Comparison unavailable'}).waitFor();
    assert.equal(await evidence.locator('.scores dt').count(), 4);
    await page.unroute('**' + broken);

    await page.route('**/development/asset-inventory.json', async route => {
      const response = await route.fetch();
      const modified = await response.json();
      const use = modified.reviewSnapshot.uses[keys[0]];
      use.placement = null;
      use.substitutions = [{
        binding: snapshot.uses[keys[3]].binding,
        frame: use.frames[0],
        observation: 'Recorded fixture observation',
        evidence: 'asset-reviews/pregnancy-torsos-wave-5a/measurements.json',
      }];
      await route.fulfill({response, json: modified});
    });
    const missingPlacement = new URL(url);
    missingPlacement.hash = keys[0];
    missingPlacement.searchParams.set('compare', '1');
    await page.goto(missingPlacement.href);
    await page.locator('#compare-placement').filter({hasText:'Probe placement unavailable'}).waitFor();
    assert.equal(await canvas.getAttribute('data-frame'), null);
    const substitution = page.locator('#compare-substitution');
    assert.match(await substitution.innerText(), /Recorded fixture observation.*untested for the remaining bindings/s);
    assert.ok((await page.request.get(new URL(await substitution.getByRole('link').getAttribute('href'), page.url()).href)).ok());
    await evidence.locator('img').first().evaluate(image => image.decode());
    await page.unroute('**/development/asset-inventory.json');
  }
  const bookmark = new URL(url);
  const jugular = Object.entries(snapshot.uses).find(([, use]) => use.batch?.includes('/carotid-right-ijv-wave-5a/'));
  bookmark.hash = jugular[0];
  await page.goto(bookmark.href);
  await verifyUse(jugular[0]);
  assert.ok(await queue.locator('details').first().evaluate(detail => detail.open));
  assert.equal(await page.locator('#review-next').isDisabled(), true);
  await page.locator('#panels').getByRole('link', {name: 'Coverage', exact: true}).click();
  await page.locator('#route-coverage details').first().waitFor();
  assert.equal(await page.locator('#route-coverage details').count(), Object.keys(manifest.sweepHashes).length);
  await page.locator('#coverage > summary').click();
  assert.match(await page.locator('#coverage-content').textContent(), /companion parts/);
  if (manifest.workedAcquisitions) {
    const study = new URL('../', page.url());
    const {visits, standalone} = manifest.workedAcquisitions;
    const expected = Object.values(visits).flatMap(Object.values);
    const links = await page.locator('#coverage-content a').evaluateAll(items =>
      items.filter(link => new URL(link.href).searchParams.has('chapter'))
        .map(link => [link.href, link.textContent.endsWith(' · Ordinary playback')]));
    const rendered = new Map(links);
    for (const {url, held} of expected) assert.equal(rendered.get(new URL(url, study).href), held, url);
    assert.equal(links.filter(([, held]) => held).length, expected.filter(({held}) => held).length);
    for (const [surface, label] of [['duplex', 'Carotid duplex'], ['cardiac', 'Standalone cardiac']]) {
      const link = page.locator('#route-coverage').getByRole('link', {name: label, exact: true});
      if (standalone[surface]) {
        const href = new URL(standalone[surface], study).href;
        assert.equal(await link.getAttribute('href'), href);
        const tab = await browser.newPage();
        try {
          await tab.goto(page.url());
          await tab.locator('#route-coverage').getByRole('link', {name: label, exact: true}).press('Enter');
          await tab.waitForURL(href);
        } finally {
          await tab.close();
        }
      } else assert.equal(await link.count(), 0);
    }
  }
  const optIn = page.locator('#worked-overlay-coverage');
  if (manifest.workedOverlay) {
    await optIn.waitFor();
    const {visits, receiptUrl, status, verificationUrl, wave = '5B'} = manifest.workedOverlay;
    await optIn.getByRole('heading', {name: `Opt-in Wave ${wave}`, exact: true}).waitFor();
    assert.match(await optIn.innerText(), new RegExp(status));
    assert.equal(await optIn.getByRole('link', {name: 'Assembly receipt'}).getAttribute('href'), receiptUrl);
    if (verificationUrl) {
      assert.equal(await optIn.getByRole('link', {name: 'Verification and timing'}).getAttribute('href'), verificationUrl);
    }
    if (manifest.workedOverlay.duplex) {
      const {stations, url, evidence} = manifest.workedOverlay.duplex;
      assert.equal(await optIn.getByRole('link', {name: `Bilateral carotid duplex (${stations} stations)`})
        .getAttribute('href'), url);
      assert.equal(await optIn.getByRole('link', {name: 'Duplex verification'}).getAttribute('href'), evidence);
    }
    if (manifest.workedOverlay.cardiac) {
      const {views, url, evidence} = manifest.workedOverlay.cardiac;
      assert.equal(await optIn.getByRole('link', {name: `Standalone cardiac (${views} views)`})
        .getAttribute('href'), url);
      assert.equal(await optIn.getByRole('link', {name: 'Cardiac verification'}).getAttribute('href'), evidence);
    }
    for (const visit of visits) {
      const entry = optIn.locator('details').filter({has: page.locator('summary').filter({hasText: visit.title})});
      if (!await entry.evaluate(node => node.open)) await entry.locator('summary').click();
      for (const chapter of visit.chapters) {
        assert.equal(await entry.getByRole('link', {name: chapter.title, exact: true}).getAttribute('href'), chapter.url);
      }
      const links = await entry.getByRole('link').evaluateAll(items => items.map(item => item.href));
      for (const evidence of Object.values(visit.evidence)) assert.ok(links.includes(evidence), evidence);
    }
    if (process.env.WORKBENCH_SCREENSHOT_DIR) {
      await optIn.screenshot({path: process.env.WORKBENCH_SCREENSHOT_DIR + '/worked-overlay-coverage.png'});
    }
  } else {
    assert.equal(await optIn.count(), 0);
  }
  if (manifest.coverage) {
    const { bands, scopes } = manifest.coverage;
    const sweepSection = page.locator('#route-coverage');
    for (const [state, sweeps] of Object.entries(bands)) {
      assert.equal(await sweepSection.locator('[data-state="' + state + '"] details').count(), sweeps.length);
    }
    const titles = ['Meets the wave gate', 'Needs task assessment', 'Has structural gaps'];
    for (const title of titles) await sweepSection.getByRole('heading', {name: new RegExp(title)}).waitFor();
    const exception = manifest.exceptions[0];
    const approved = snapshot.uses[keys[0]];
    const {title} = Object.values(bands).flat().find(row => row.id === exception.unit);
    const disclosed = sweepSection.locator('details').filter({has: page.locator('summary').filter({hasText: title})});
    await disclosed.locator('summary').first().click();
    await disclosed.getByText(exception.reason, {exact: true}).waitFor();
    for (const [surface, waveRows] of Object.entries(scopes)) {
      const rows = page.locator('.wave-scopes [data-surface="' + surface + '"]');
      assert.deepEqual(await rows.locator('td:nth-child(3)').allTextContents(),
        waveRows.map(scope => scope.total + ' ' + scope.unit));
    }
    if (process.env.WORKBENCH_SCREENSHOT_DIR) {
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({path: process.env.WORKBENCH_SCREENSHOT_DIR + '/coverage.png'});
    }
    await page.route('**/_workbench/checkpoint.json', route => route.fulfill({json: {
      ...manifest.preview.checkpoint, revision: '0123456789abcdef',
    }}));
    const owner = approved.binding.split('@')[0];
    const assets = new URL(url);
    assets.searchParams.set('panel', 'assets');
    assets.hash = 'asset/' + encodeURIComponent(owner);
    await page.goto(assets.href);
    await page.locator('#asset-revisions').getByRole('heading', {name: 'AssetKit revisions'}).waitFor();
    const revision = approved.binding.split('@')[1].split(':')[0];
    const revisionNode = page.locator('#asset-revisions > details > summary').filter({hasText: revision + ' · '});
    if (!await revisionNode.evaluate(summary => summary.parentElement.open)) await revisionNode.click();
    const exportRow = revisionNode.locator('..').locator('.export-uses').filter({
      has: page.locator('summary').filter({hasText: /^torso · /}),
    });
    await exportRow.locator('summary').click();
    const use = exportRow.locator('li').filter({has: page.getByRole('link', {name: approved.title, exact: true})});
    const recipe = await exportRow.getByRole('link', {name: 'Open recipe'}).getAttribute('href');
    assert.ok((await page.request.get(new URL(recipe, page.url()).href)).ok());
    const acquisition = new URL(await use.getByRole('link', {name: approved.title, exact: true}).getAttribute('href'));
    assert.equal(acquisition.searchParams.get('frame'), String(approved.frames[0]));
    const comparison = await use.getByRole('link', {name: 'Open comparison'}).getAttribute('href');
    assert.equal(new URL(comparison, page.url()).hash, '#' + keys[0]);
    assert.equal(await page.locator('#build-freshness').isVisible(), false);
    if (process.env.WORKBENCH_SCREENSHOT_DIR) {
      await page.screenshot({path: process.env.WORKBENCH_SCREENSHOT_DIR + '/assets.png'});
    }
    await page.unroute('**/_workbench/checkpoint.json');
    await page.route('**/_workbench/checkpoint.json', route => route.fulfill({json: {
      revision: '0123456789abcdef', sha256: '1'.repeat(64),
    }}));
    await page.reload();
    await page.locator('#build-freshness').filter({hasText: 'Current checkout checkpoint 01234567'}).waitFor();
    assert.ok((await page.locator('#build-freshness').textContent()).includes(manifest.preview.checkpoint.revision.slice(0,8)));
  }
  assert.deepEqual(errors, []);
  console.log('PASS grouped Review, saved probes and witnesses, failure fallbacks, legacy bookmark, Coverage, Assets and checkpoint freshness.');
} finally {
  await browser.close();
}
