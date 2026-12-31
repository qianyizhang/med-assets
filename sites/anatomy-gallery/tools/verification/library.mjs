import assert from 'node:assert/strict';
import { exactResponse, sha256 as digest } from './assertions.mjs';
import { readFile, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import admission from '../../library-admission.json' with { type: 'json' };
import snapshotReference from '../../snapshot-reference.json' with { type: 'json' };
import { assetUrl, byPath, ratingAxes } from '../../app/src/content/gallery/catalog.js';
import { exactExportPath, selectExactExport, isMaintainedFamily } from '../../app/src/content/gallery/library-view.js';

export async function checkLibrary({ browser, base, capture, builtApp }) {
  const repo = fileURLToPath(new URL('../../../../', import.meta.url));
  const isGeometry = (file) => /\.(glb|stl|blend|obj)$/i.test(file);
  const admitted = Object.entries(admission.paths).map(([file, record]) => ({ path: file, ...record }));
  const checkedRubrics = new Set();

  function indexedRoutes(rows) {
    const records = new Map();
    const indexed = new Map();
    const sharedReaders = [];
    for (const row of rows) {
      const history = row.history.length ? row.history : [{ library: row.path, exports: row.media ?? [], assessment: row.assessment }];
      for (const record of history) {
        if (!record.exports.length) continue;
        assert.ok(!records.has(record.library), record.library);
        records.set(record.library, record);
        for (const file of record.exports) {
          const entry = { file, route: exactExportPath(record, file), record };
          const prior = indexed.get(file.path);
          if (!prior) {
            indexed.set(file.path, entry);
            continue;
          }
          const pin = admission.paths[file.path];
          const allowed = new Set(pin?.readers.map((reader) => reader.route));
          assert.ok(pin?.ref && prior.record.library !== record.library
            && allowed.has(prior.record.library) && allowed.has(record.library), file.path + ' has an undeclared shared reader');
          assert.equal(file.sha256, prior.file.sha256, file.path);
          assert.equal(file.bytes, prior.file.bytes, file.path);
          sharedReaders.push(prior, entry);
          if (record.sweepAsset === pin.ref.asset) indexed.set(file.path, entry);
        }
      }
    }
    const counts = {};
    for (const expected of admitted) {
      const entry = indexed.get(expected.path);
      assert.ok(entry, expected.path);
      assert.equal(entry.file.sha256, expected.sha256, expected.path);
      assert.equal(entry.file.bytes, expected.bytes, expected.path);
      assert.equal(entry.file.unavailable ?? null, expected.unavailable ?? null, expected.path);
      assert.ok(expected.readers.some(reader => reader.route === entry.record.library), expected.path);
      const delivery = byPath.get(expected.path);
      if (delivery) {
        assert.equal(assetUrl(entry.file), assetUrl(delivery), expected.path);
        assert.equal(delivery.bytes, expected.bytes, expected.path);
      }
      const extension = path.extname(expected.path).slice(1);
      counts[extension] = (counts[extension] ?? 0) + 1;
    }
    for (const file of indexed.keys()) {
      assert.ok(!file.startsWith('sources/datasets/hra/') &&
        file !== 'sources/datasets/marrow-comparison-v1/BP3D-FJ3365.obj', file);
    }
    return { records, indexed, counts, sharedReaders };
  }

  const seed = await readFile(path.join(repo, 'sites/anatomy-gallery/app/src/data.json'));
  assert.equal(digest(seed), snapshotReference.surveySeedPublication.sourceSeedSha256, 'Frozen Survey seed');
  const { candidate, rows, teachingReview: review } = await import(pathToFileURL(path.join(builtApp,
    'src/content/gallery/selected-library.js')));
  assert.equal(candidate, true, 'The Library case requires a candidate build');
  assert.deepEqual(Object.fromEntries(review.assessments.filter(({ route }) => [
    'library/ovaries/hra-ovary-tubal-r01', 'library/bronchial_tree/authored-central-fairing-r13',
    'library/esophagus_wall/authored-cutaway-r01',
  ].includes(route)).map(({ route, axes }) => [route, axes.map(({ score }) => score)])), {
    'library/ovaries/hra-ovary-tubal-r01': [4, null, 3, 3],
    'library/bronchial_tree/authored-central-fairing-r13': [4, 2, 3, 2],
    'library/esophagus_wall/authored-cutaway-r01': [3, 3, 3, 3],
  });
  const { records, indexed, counts, sharedReaders } = indexedRoutes(rows);
  let page = await browser.newPage();
  let visits = 0;
  async function startBrowserBatch() {
    // Release decoded images and WebGL contexts as the route inventory grows.
    if (++visits % 24 !== 0) return;
    await page.context().close();
    page = await browser.newPage();
  }
  const go = (route) => page.goto(base + '/#/' + route);
  const heading = (name) => page.getByRole('heading', { name, level: 1, exact: true });
  const links = page.locator('.ga-asset');

  await go('library?layout=tree');
  await heading('Asset Library').waitFor();
  const visibleRoutes = await links.evaluateAll((elements) => elements.map((link) => link.hash.slice(2)));
  const listed = rows.filter(isMaintainedFamily);
  assert.deepEqual(visibleRoutes.sort(), listed.map((row) => row.path).sort());
  assert.ok(!listed.some(row => ['fetus', 'cotton_tweezers', 'mouth_mirror'].includes(row.id)));
  assert.ok(listed.some(row => row.id === 's1233-adrenal'));

  for (const row of rows) {
    await startBrowserBatch();
    await go(row.path);
    const title = row.history.find((record) => record.library === row.path)?.title
      ?? (row.id === 's1233-adrenal' ? 'Adrenal glands' : row.label);
    await heading(title).waitFor();
    const history = await page.locator('nav[aria-label="Revision history"] a[aria-current], nav[aria-label="Revision history"] li a, nav[aria-label="Asset revision"] a')
      .evaluateAll((elements) => elements.map((link) => link.hash.slice(2)));
    assert.deepEqual(new Set(history), new Set(row.history.map((record) => record.library)), row.id);
  }

  for (const [route, record] of records) {
    await startBrowserBatch();
    await go(route);
    const first = record.exports[0];
    if (record.title) await heading(record.title).waitFor();
    else if (record.revision) {
      await page.locator('nav[aria-label="Asset revision"] a[aria-current="page"][href="#/' + route + '"]').waitFor();
    } else {
      await page.locator('a[href="' + assetUrl(first) + '"]').first().waitFor();
    }
    if (record.sweepAsset) {
      const link = page.getByRole('link', { name: 'Download exact packed mesh' });
      assert.equal(await link.getAttribute('href'), first.url);
      continue; // The ultrasound case exercises every selected port, download and use.
    }
    const exportLinks = await page.locator('a[href^="/assets/"]').evaluateAll((elements) => elements.map((link) => link.getAttribute('href')));
    assert.deepEqual(new Set(exportLinks.filter(isGeometry)),
      new Set(record.exports.filter((file) => !file.unavailable).map(assetUrl)), route);
    for (const file of record.exports.filter((file) => file.unavailable)) {
      assert.equal(await page.getByText(file.sha256, { exact: true }).isVisible(), true, route);
      assert.equal(await page.getByText(file.unavailable, { exact: true }).isVisible(), true, route);
    }
  }

  for (const { file, route, record } of sharedReaders) {
    await startBrowserBatch();
    await go(route);
    const expected = record.sweepAsset ? file.url : assetUrl(file);
    const link = record.sweepAsset
      ? page.getByRole('link', { name: 'Download exact packed mesh' })
      : page.locator('a[href="' + expected + '"]').first();
    const href = await link.getAttribute('href');
    assert.equal(href, expected, route);
    const response = await page.request.get(base + href);
    assert.equal(response.status(), 200, route);
    const bytes = await response.body();
    assert.equal(bytes.length, file.bytes, route);
    assert.equal(digest(bytes), file.sha256, route);
    await response.dispose();
  }

  for (const expected of admitted.filter((file) => !file.unavailable && isGeometry(file.path))) {
    await startBrowserBatch();
    await go('library?q=' + encodeURIComponent(expected.path));
    await page.waitForFunction((needle) => document.querySelector('input[type=search]')?.value === needle, expected.path);
    const match = page.locator('.ga-asset[href="#/' + indexed.get(expected.path).route + '"]');
    await match.waitFor({ timeout: 5000 });
  }
  console.log('Checked Library revision history, export ownership and exact-file discovery');

  const searchBox = page.getByRole('searchbox', { name: 'Search assets' });
  async function search(query, expectedRoute) {
    await go('library');
    await searchBox.fill(query);
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    const link = page.locator('.ga-asset[href="#/' + expectedRoute + '"]');
    await link.waitFor();
    return link;
  }
  const parathyroidContext = 'models/parathyroids/exports/z-localization-r01/parathyroids_thyroid_context.glb';
  const parathyroidIsolated = 'models/parathyroids/exports/z-localization-r01/parathyroids_native.glb';
  const parathyroidFiles = [parathyroidContext, parathyroidIsolated];
  const context = indexed.get(parathyroidContext);
  const isolated = indexed.get(parathyroidIsolated);
  assert.ok(context && isolated, 'The two parathyroid editions remain discoverable');
  assert.equal(context.route, context.record.library);
  assert.notEqual(isolated.route, context.route);
  await (await search('parathyroid', context.route)).click();
  await page.waitForURL((url) => url.hash === '#/' + context.route);
  await page.getByText('Rating · 12/16', { exact: false }).waitFor();
  await page.getByRole('link', { name: 'Review parathyroids_native.glb', exact: true }).click();
  await page.waitForURL((url) => url.hash === '#/' + isolated.route);
  await page.getByText('Rating · 10/16', { exact: false }).waitFor();
  await page.reload();
  await page.getByText('Rating · 10/16', { exact: false }).waitFor();
  await page.getByRole('link', { name: 'Review parathyroids_thyroid_context.glb', exact: true }).click();
  await page.waitForURL((url) => url.hash === '#/' + context.route);

  const r13Route = 'library/bronchial_tree/authored-central-fairing-r13';
  const sourcePath = 'models/bronchial_tree/exports/authored-central-fairing-r13/bronchial_central_fairing.glb';
  await go('library?q=bronchial_central_fairing.glb');
  await page.waitForFunction(() => document.querySelector('input[type=search]')?.value === 'bronchial_central_fairing.glb');
  assert.equal(await page.locator('.ga-asset[href="#/' + r13Route + '"]').count(), 0);
  for (const term of [sourcePath, indexed.get(sourcePath).file.sha256]) {
    const r13 = await search(term, r13Route);
    assert.equal(await r13.locator('.ga-asset-status').innerText(), 'Historical export');
    assert.equal(await r13.locator('.ga-rating').innerText(), '11/16');
  }
  const historical = 'models/bronchial_tree/exports/metadata-cleanup-r01/bronchial_tree.glb';
  const metadataRoute = indexed.get(historical).route;
  const historicalDigest = indexed.get(historical).file.sha256;
  await search(historicalDigest.toUpperCase(), metadataRoute);
  const nail = 'models/skin/nail-study-r02/nail.glb';
  await search(indexed.get(nail).file.sha256, indexed.get(nail).route);
  // The Workshop and metadata-only sibling share a filename.
  await (await search(historical, metadataRoute)).press('Enter');
  const shared = page.url();
  const fresh = await browser.newPage();
  await fresh.goto(shared);
  await fresh.getByText('Metadata-only alternative', { exact: true }).first().waitFor();
  await fresh.reload();
  await fresh.getByRole('link', { name: 'bronchial_tree.glb ↓', exact: true }).waitFor();
  await fresh.close();
  const earlier = page.locator('nav[aria-label="Revision history"] details');
  const sourceLink = earlier.locator('a[href="#/' + r13Route + '"]');
  assert.ok(await sourceLink.isHidden());
  await earlier.locator('summary').press('Enter');
  await sourceLink.click();
  await page.getByRole('link', { name: 'bronchial_central_fairing.glb ↓' }).waitFor();
  assert.equal(await page.getByRole('link', { name: 'bronchial_tree.glb ↓' }).count(), 0);
  await page.goBack();
  await page.getByText('Metadata-only alternative', { exact: true }).first().waitFor();
  await page.goBack();
  await searchBox.waitFor();
  assert.equal(await searchBox.inputValue(), historical);
  await page.screenshot({ path: path.join(capture, 'metadata-search.png') });

  await (await search('dental_specimens', 'library/uff_tomo1b/r01')).click();
  const uffExport = page.getByRole('link', { name: 'uff-tomo1b-display.glb ↓' });
  await uffExport.waitFor();
  const uffTitle = await page.locator('h1').textContent();
  assert.equal(await uffExport.count(), 1);
  await go('library/dental_specimens');
  await heading(uffTitle).waitFor();
  await page.getByRole('link', { name: 'uff-tomo1b-display.glb ↓' }).waitFor();
  await go('library/fetus');
  await heading('Fetal inset study').waitFor();
  assert.equal(await page.locator('a[href$=".glb"]').count(), 0);
  await go('library/bronchial_tree/unknown');
  await heading('View unavailable').waitFor();

  const showAll = async () => {
    const more = page.getByRole('button', { name: 'Show more entries' });
    while (await more.count()) await more.click();
  };
  const ratedRows = listed.filter((row) => row.ratingLabel !== 'Unrated');
  const totals = ratedRows.map(({ score }) => score).filter((score) => score !== null).sort((a, b) => a - b);
  const partialCount = ratedRows.length - totals.length;
  const ratedLabels = Object.fromEntries(ratedRows.map((row) => [row.path, row.ratingLabel]));
  const assertRatings = async (scores) => {
    const ratings = await page.locator('.ga-asset').evaluateAll((cards) =>
      cards.map((card) => [card.hash.slice(2), card.querySelector('.ga-rating').textContent]));
    assert.equal(ratings.length, ratedRows.length);
    assert.deepEqual(Object.fromEntries(ratings), ratedLabels);
    assert.deepEqual(ratings.map(([, label]) => label.split(' · ')[0]), [
      ...scores.map((score) => score + '/16'), ...Array(partialCount).fill('Partially rated'),
    ]);
  };
  await go('library?rating=rated&sort=rating-low');
  await page.getByText(ratedRows.length + ' entries', { exact: true }).waitFor();
  await showAll();
  await assertRatings(totals);
  await page.getByLabel('Sort', { exact: true }).selectOption('rating-high');
  await page.waitForFunction((value) => document.querySelector('.ga-asset .ga-rating')?.textContent.split(' · ')[0] === value,
    totals.at(-1) + '/16');
  await showAll();
  await assertRatings(totals.toReversed());

  const assessments = [...review.assessments, ...(review.campaign ?? [])];
  for (const [index, assessment] of assessments.entries()) {
    // These evidence checks are independent. Release decoded images and WebGL
    // contexts between batches instead of retaining the entire Library in one tab.
    if (index % 16 === 0) {
      await page.context().close();
      page = await browser.newPage();
    }
    const { date, evaluator, rubric } = assessment;
    if (!checkedRubrics.has(rubric.sha256)) {
      assert.match(rubric.sha256, /^[0-9a-f]{64}$/u);
      const proof = await readFile(path.join(repo, 'reviews/teaching-assessments/rubrics', rubric.sha256 + '.md'));
      assert.equal(digest(proof), rubric.sha256, rubric.revision);
      checkedRubrics.add(rubric.sha256);
    }
    const expected = indexed.get(assessment.export.path);
    const route = expected.route;
    if (assessment.route) assert.equal(expected.record.library, assessment.route);
    const record = selectExactExport(expected.record, expected.file.sha256);
    const current = record.assessment;
    assert.ok(current, route);
    const earlier = current !== assessment;
    if (earlier) assert.equal(record.previousAssessment, assessment);
    const scores = current.axes.map((axis) => axis.score);
    const rating = scores.includes(null) ? 'Partially rated' : scores.reduce((sum, score) => sum + score, 0) + '/16';
    const result = page.locator('.ga-asset[href="#/' + route + '"]');
    for (const needle of [current.export.sha256, current.export.path]) {
      await go('library?rating=rated&q=' + encodeURIComponent(needle));
      await result.getByText(rating, { exact: true }).waitFor();
    }
    await result.click();
    await page.waitForURL((url) => url.hash === '#/' + route);
    await page.locator('.ga-detail').waitFor();
    await page.getByRole('link', { name: 'Rating rubric', exact: true }).waitFor();
    const displayed = await page.locator('.ga-detail dt').evaluateAll((terms, axes) =>
      terms.filter((term) => axes.includes(term.textContent)).map((term) => term.nextElementSibling.textContent),
      ratingAxes);
    assert.deepEqual(displayed, scores.map((score) => String(score ?? 'Unrated')), route);
    const summary = earlier ? 'Earlier assessment and reviewed views' : 'Assessment and reviewed views';
    const summaryElement = page.getByText(summary, { exact: true });
    const details = page.locator('details').filter({ has: summaryElement });
    if (await details.getAttribute('open') === null) await summaryElement.press('Enter');
    await details.getByText(assessment.task, { exact: true }).waitFor();
    await details.getByText(evaluator + ' · ' + date + ' · Rubric ' + rubric.revision.slice(0, 8)).waitFor();
    await details.getByText(assessment.export.sha256, { exact: true }).waitFor();
    assert.deepEqual(await details.locator('dl > dt').allTextContents(),
      assessment.axes.map((axis, i) => `${ratingAxes[i]} · ${axis.score ?? 'Unrated'}`), route);
    assert.deepEqual(await details.locator('dl > dd').allTextContents(),
      assessment.axes.map((axis) => axis.observation), route);
    for (const source of assessment.sources) {
      assert.equal(await details.getByRole('link', { name: source.label + ' ↗', exact: true }).getAttribute('href'),
        source.url);
      if (source.url.startsWith('/review-evidence/')) {
        const response = await page.request.get(base + source.url);
        assert.equal(response.status(), 200, source.path);
        assert.equal(digest(await response.body()), source.sha256, source.path);
        await response.dispose();
      } else if (source.url.includes('github.com/qianyizhang/med-assets/blob/')) {
        const [, sourcePath] = new URL(source.url).pathname.split('/blob/')[1].match(/^[^/]+\/(.+)$/);
        const target = path.resolve(repo, decodeURIComponent(sourcePath));
        assert.ok(!path.relative(repo, target).startsWith('..'), source.url);
        assert.ok((await stat(target)).isFile(), source.url);
      }
    }
    for (const view of assessment.views) {
      const anchor = details.getByRole('link', { name: view.label + ' ↗', exact: true });
      assert.equal(await anchor.isVisible(), true);
      const href = await anchor.getAttribute('href');
      assert.equal(href, view.url, view.path);
      const response = await page.request.get(base + href);
      await exactResponse(response, view);
      await response.dispose();
      const dimensions = await page.evaluate(async (url) => {
        const image = new Image();
        image.src = url;
        await image.decode();
        return [image.naturalWidth, image.naturalHeight];
      }, href);
      assert.ok(dimensions.every((dimension) => dimension > 0), view.path);
    }
    if (!earlier && assessment.teachingView) {
      const view = assessment.views.find((item) => item.path === assessment.teachingView);
      const portrait = page.locator(record.scene ? '.ga-detail .ga-viewport img' : '.ga-detail figure img').first();
      assert.equal(await portrait.getAttribute('src'), view.url);
      await portrait.evaluate((image) => image.decode());
    }
    if (!assessment.route) continue;
    const portrait = page.locator('.ga-detail img').first();
    await portrait.evaluate((image) => image.decode());
    await page.setViewportSize({ width: 1024, height: 768 });
    const layout = await portrait.evaluate((image) => {
      const { width, height } = image.getBoundingClientRect();
      return { scaledHeight: width * image.naturalHeight / image.naturalWidth, height,
        pageWidth: document.documentElement.scrollWidth, windowWidth: innerWidth };
    });
    assert.ok(Math.abs(layout.height - layout.scaledHeight) < 1);
    assert.ok(layout.pageWidth <= layout.windowWidth + 1);
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.screenshot({ path: path.join(capture, assessment.route.split('/')[1] + '-rating.png'), fullPage: true });
  }
  console.log('Checked current and earlier Library assessments and exact evidence');

  for (const [route, file] of [
    ['library/bronchial_tree/authored-lobar-fairing-r09',
      'models/bronchial_tree/exports/authored-lobar-fairing-r09/bronchial_lobar_fairing.glb'],
    ['library/thyroid_ct_s0189/source-candidate-02', 'thyroid_ct_s0189_source_frame.glb'],
  ]) {
    await go('library?rating=unrated&q=' + file);
    await page.locator('.ga-asset[href="#/' + route + '"]').getByText('Unrated').waitFor();
    await go('library?rating=rated&q=' + file);
    await page.getByText('No entries match these filters.').waitFor();
    await go(route);
    await page.getByText('Rating · Unrated', { exact: false }).waitFor();
    assert.equal(await page.getByText('Assessment and reviewed views').count(), 0);
  }

  const withPlate = review.campaign?.find((item) => item.teachingView && !records.get(indexed.get(item.export.path).route)?.scene);
  if (withPlate) {
    const { url } = withPlate.views.find((item) => item.path === withPlate.teachingView);
    await page.route('**' + url, (req) => req.fulfill({ status: 503, body: '' }));
    await go(indexed.get(withPlate.export.path).route);
    await page.reload();
    await page.locator('.ga-detail .ga-missing-evidence').waitFor();
    await page.getByRole('link', { name: 'Rating rubric', exact: true }).waitFor();
    await page.unroute('**' + url);
    await page.reload();
    await page.locator('.ga-detail figure img').first().evaluate((image) => image.decode());
  }
  const fetched = [];
  const samples = new Set(admitted.filter(({ path: file, unavailable }) => !unavailable && (
    /\.(blend|stl)$/.test(file) || [
      historical,
      ...review.assessments.map((assessment) => assessment.export.path),
      'models/dental_specimens/uff_tomo1b/exports/r01/uff-tomo1b-display.glb',
      'heart/exterior-presentation-r02/exports/static-opaque-exterior-repacked.glb',
    ].includes(file))).map(({ path: file }) => file));
  for (const file of parathyroidFiles) samples.add(file);
  samples.add('reviews/swirendo_fdi31/2026-10-27-interface-locked/media/A_1_31_T2_SEG_na__layered.glb');
  for (const entry of review.campaign ?? []) {
    const baselinePath = entry.target?.baseline;
    if (baselinePath && baselinePath !== entry.export.path) {
      samples.add(entry.export.path);
      samples.add(baselinePath);
    }
  }
  for (const filePath of samples) {
    await startBrowserBatch();
    const { file, route } = indexed.get(filePath);
    await go(route);
    const href = assetUrl(file);
    await page.locator('a[href="' + href + '"]').first().waitFor();
    const response = await page.request.get(base + href);
    assert.equal(response.status(), 200, filePath);
    const bytes = await response.body();
    assert.equal(bytes.length, file.bytes, filePath);
    assert.equal(digest(bytes), file.sha256, filePath);
    await response.dispose();
    fetched.push(filePath);
  }
  await go(metadataRoute);
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('link', { name: 'bronchial_tree.glb ↓', exact: true }).click(),
  ]);
  const downloaded = await readFile(await download.path());
  assert.equal(digest(downloaded), indexed.get(historical).file.sha256);
  assert.equal(download.suggestedFilename(), 'bronchial_tree.glb');
  const wrong = await page.request.get(base + '/assets/' + '0'.repeat(64) + '/wall_LA.stl');
  assert.equal(wrong.status(), 404);

  const receipt = {
    admission: 'sites/anatomy-gallery/library-admission.json',
    rows: rows.length,
    revisionAndParentRoutes: records.size,
    counts,
    admitted: admitted.map((expected) => ({ ...expected, route: indexed.get(expected.path).route })),
    fetched,
    campaignReviews: review.campaign?.length ?? 0,
    assessments: review.assessments.map(({ route, export: file, axes, evaluator, date, rubric, views }) => ({
      route, export: file, evaluator, date, rubric, axes: axes.map((axis) => axis.score), views,
    })),
  };
  await writeFile(path.join(capture, 'discovery.json'), JSON.stringify(receipt, null, 2) + '\n');
  console.log('PASS Library discovery', counts, records.size + ' routes', fetched.length + ' exact download responses');
}
