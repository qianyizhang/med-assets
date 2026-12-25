import assert from 'node:assert/strict';
import { mkdir, open, readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import publication from '../snapshot-reference.json' with { type: 'json' };
import airway from '../../../lessons/one-breath/assets.json' with { type: 'json' };
import { Readable } from 'node:stream';
import { memberSlice, packKey } from '../app/src/content/shared/packed-release.mjs';
import { packFile } from '../../../transport/tools/gallery_release_files.mjs';
import { assertIdentity, sha256 as digest } from './verification/assertions.mjs';

const frozenV10 = publication.frozenV10Publication ?? publication.livePublication;
const address = ({ sha256, name }) => `/assets/${sha256}/${name}`;
const candidateFile = { name: 'bronchial-first-fork.glb', bytes: 7401468,
  sha256: 'dec2886f07745086e56a31676b96005e0741d4475782fd879f47faf15769a42e' };
const publishedFile = { name: 'bronchial_central_fairing.glb', bytes: 10655808,
  sha256: 'c9e2eb595d677203b52aa870a9f0203f059a8f686a65056983fcc59ccd607587' };
const retiredElbow = { name: 'native-elbow.glb', bytes: 186792,
  sha256: '206915ffa0b6b625ca17e32f35b893e1d1a103f25bce59f41e02d657ab9e7fd5' };
const firstFork = 'library/bronchial_tree/first-fork-fairing-r15';
const sourceFork = 'library/bronchial_tree/authored-central-fairing-r13';
const origins = ['http://127.0.0.1:19852', 'https://gallery-release.invalid'];
const [candidateURL, publishedURL, candidateProject, publishedProject] = process.argv.slice(2);
const capture = process.env.MODEL_SURVEY_CAPTURE_DIR;
const workerOnly = process.argv.includes('--worker-only');
assert.ok(candidateURL && publishedURL && candidateProject && publishedProject && capture,
  'Pass CANDIDATE_URL PUBLISHED_URL CANDIDATE_PROJECT PUBLISHED_PROJECT and set MODEL_SURVEY_CAPTURE_DIR.');

async function checkCompiledCatalog(project, candidate) {
  const gallery = resolve(project, 'src/content/gallery');
  const { libraryRows } = await import(pathToFileURL(join(gallery, candidate ? 'library-compiler.js' : 'library-data.js')));
  const compiled = await import(pathToFileURL(join(gallery, 'selected-library.js')));
  const read = async (name) => JSON.parse(await readFile(join(gallery, name), 'utf8'));
  const rawReview = await read('teaching-inputs/teaching-assessments.json');
  const expected = candidate
    ? libraryRows(rawReview, { assetkitExports: await read('teaching-inputs/assetkit-exports.json') })
    : libraryRows(await read('../../data.json'), rawReview, { localPreview: false });
  if (candidate) {
    const { addSweepRevisions } = await import(pathToFileURL(join(gallery, 'sweep-library.js')));
    addSweepRevisions(expected, await read('teaching-inputs/ultrasound-library.json'));
  }
  const projection = rows => rows.map(({ id, path, history, recommended, lessons }) => ({
    id, path, recommended: recommended?.library, lessons: lessons?.map(record => record.library),
    history: history.map(({ library, exports, assessment, fileAssessments }) => ({
      library, exports: exports.map(file => [file.path, file.sha256, file.bytes, file.license]),
      assessment: assessment?.export.sha256, assessments: [...(fileAssessments ?? [])]
        .map(([path, row]) => [path, row.export.sha256, row.axes.map(axis => axis.score)]),
    })),
  }));
  assert.equal(compiled.candidate, candidate);
  assert.deepEqual(projection(compiled.rows), projection(expected), 'Compiled catalog lost a selected record or assessment');
  if (candidate) {
    // The built Library is the browser check's catalog input. Independently check
    // that it includes every assessment and evidence identity supplied to the build.
    const evidenceIdentities = ({ assessments, campaign }) => (assessments.concat(campaign ?? []))
      .map(({ releaseEvidence, views, ...assessment }) => ({
        ...assessment, views: views.map(({ url, ...view }) => view),
      }));
    assert.deepEqual(evidenceIdentities(compiled.teachingReview), evidenceIdentities(rawReview));
    const fork = compiled.rows.find(row => row.id === 'bronchial_tree').recommended.exports[0];
    assert.equal(fork.license, 'CC BY 4.0');
    assert.match(fork.credit, /Jakob Wasserthal/);
  }
  return expected.length;
}

function browseAsset(page, name) {
  return page.evaluate(async (name) => {
    const response = await fetch(name);
    const bytes = await response.arrayBuffer();
    const hash = await crypto.subtle.digest('SHA-256', bytes);
    const sha256 = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, '0')).join('');
    return { status: response.status, bytes: bytes.byteLength, sha256 };
  }, name);
}

async function checkWorker(project, origin, expected, candidate) {
  const { createDataAppWorker } = await import(pathToFileURL(resolve(project, 'src/data-app-worker.js')));
  const worker = createDataAppWorker({
    deploymentAssets: { html: frozenV10.html, snapshot: frozenV10.snapshot },
  });
  const deniedBucket = new Proxy({}, { get() { assert.fail('A rejection or value route must not access storage'); } });
  const request = (path, method = 'GET') => worker.fetch(new Request(origin + path, { method }), { BUCKET: deniedBucket });
  const study = await request('/api/gallery/v1/studies');
  assert.equal(study.status, 200);
  assert.deepEqual(await study.json(), expected);
  assert.equal((await request('/api/gallery/v1/studies', 'POST')).status, 405);
  const rubric = await request('/rubric');
  assert.equal(rubric.status, 302);
  assert.equal(rubric.headers.get('location'), origin + '/#/rubric');
  assert.equal((await request('/api/deployment-assets/html')).status, 403);
  assert.equal((await request('/api/deployment-assets/snapshot')).status, 403);
  assert.equal((await request(address(candidate ? publishedFile : retiredElbow), 'PUT')).status, 403);
  const release = JSON.parse(await readFile(resolve(project, 'src/content/assets/gallery-release.json')));
  assert.equal(release.selection, candidate ? 'candidate' : 'published');
  assert.equal((await request('/assets/index.json')).status, 200);
  if (!candidate) {
    assert.equal((await request(address(candidateFile))).status, 404);
    const old = await worker.fetch(new Request(origin + address(retiredElbow), { method: 'HEAD' }), {
      BUCKET: { head: async key => {
        assert.equal(key, packKey(retiredElbow.sha256));
        return { size: retiredElbow.bytes, customMetadata: { sha256: retiredElbow.sha256 } };
      } },
    });
    assert.equal(old.status, 200);
    assert.equal(old.headers.get('etag'), '"' + retiredElbow.sha256 + '"');
    return;
  }

  const directory = resolve(project, 'release');
  const packed = JSON.parse(await readFile(join(directory, 'manifest.json')));
  const { publicIndex, recovery, ...delivery } = packed;
  assert.deepEqual(delivery, JSON.parse(await readFile(resolve(project, 'src/content/assets/packed-release.json'))));
  const mesh = release.resources.find(file => file.name.endsWith('.mesh'));
  const figure = release.resources.find(file => file.path?.includes('/asset-reviews/')
    && file.name.endsWith('.webp') && memberSlice(packed, packed.routes[file.url]).offset > 0);
  assert.ok(mesh && figure, 'Expected native Library geometry and a packed assessment figure');
  const model = release.resources.find(file => file.url === address(candidateFile));
  const evidence = release.resources.find(file =>
    file.sha256 === '25f4c42dd5bd378dc9a2fbcd90758f65d17e4d006de9aedad8eaaa202d0d9281');
  const receipt = release.resources.find(file =>
    file.path === 'reviews/bronchial_tree/2026-11-21-distal-simplification-trial/geometry.json');
  assert.ok(!Object.keys(packed.routes).some(url => url.startsWith('/ultrasound-player/')));
  for (const url of ['/ultrasound-player/', '/ultrasound-player/worked/tours/']) {
    assert.equal((await request(url)).status, 404);
  }

  const archive = JSON.parse(await readFile(resolve(project, 'src/content/gallery/teaching-inputs/image26-media.json')));
  const localOnly = release.resources.filter(file => file.localOnly);
  const identity = ({ path, sha256, bytes, mediaType }) => [path, sha256, bytes, mediaType];
  assert.ok(archive.length > 0, 'Expected the Image 2.6 archive manifest');
  assert.deepEqual(localOnly.map(identity).sort(), archive.map(identity).sort());
  for (const file of localOnly) {
    assert.equal((await request(file.url)).status, 503);
    assert.equal((await request(file.url, 'PUT')).status, 405);
  }
  assert.equal(release.resources.filter(file => file.immutable === false).length, 4);
  const index = await (await request('/assets/index.json')).json();
  assert.equal(index.assets.some(file => file.sha256 === model.sha256), false);
  const largest = index.assets.filter(asset => asset.mediaType === 'model/gltf-binary')
    .sort((a, b) => b.bytes - a.bytes)[0];
  const primary = index.assets.find(file => file.paths?.length > 1) ?? index.assets[0];
  const paths = [figure.url, mesh.url, model.url, evidence.url, receipt.url, address(largest), address(primary)];
  if (recovery.guides) {
    const response = await request('/guides');
    assert.equal(response.status, 308);
    assert.equal(response.headers.get('location'), origin + '/guides/');
    assert.equal((await request('/guides/private.png')).status, 404);
    assert.equal((await request('/guides/', 'POST')).status, 405);
    const routes = Object.keys(packed.routes).filter(url => url.startsWith('/guides/'));
    assert.equal(routes.length, recovery.guides.files);
    paths.push('/guides/index.html','/guides/inventory.json','/guides/release.json',
      routes.find(url => url.endsWith('.js')), routes.find(url => url.startsWith('/guides/packs/')),
      routes.find(url => url.startsWith('/guides/media/')));
  }
  for (const url of paths) {
    const entry = packed.routes[url];
    assert.ok(entry, url);
    const slice = memberSlice(packed, entry);
    const key = packKey(slice.sha256);
    const file = packFile(directory, slice.sha256);
    const rangeReads = [];
    let metadata;
    const fake = {
      head: async actual => {
        assert.equal(actual, key);
        return metadata;
      },
      get: async (actual, { range }) => {
        assert.equal(actual, key);
        if (!metadata) return null;
        assert.ok(range.offset >= slice.offset && range.offset + range.length <= slice.offset + entry.bytes);
        rangeReads.push(range);
        const handle = await open(file);
        return { ...metadata, range, body: Readable.toWeb(handle.createReadStream({
          start: range.offset, end: range.offset + range.length - 1,
        })) };
      },
      put: () => assert.fail('Read-only Worker probe attempted a write'),
    };
    function read(method = 'GET', headers, path = url) {
      return worker.fetch(new Request(origin + path, { method, headers }), { BUCKET: fake });
    }
    assert.equal((await read()).status, 503);
    assert.equal((await read('HEAD')).status, 503);
    metadata = { size: slice.bytes, customMetadata: { sha256: 'wrong' } };
    assert.equal((await read()).status, 503);
    metadata.customMetadata.sha256 = slice.sha256;
    metadata.size += 1;
    assert.equal((await read()).status, 503);
    metadata.size -= 1;
    const response = await read();
    assert.equal(response.status, 200);
    assert.equal(response.headers.get('content-type'), entry.mediaType);
    assert.equal(response.headers.get('access-control-allow-origin'), '*');
    assert.equal(response.headers.get('cache-control'), entry.immutable === false
      ? 'no-store' : 'public, max-age=31536000, immutable');
    if (entry.sandbox) assert.equal(response.headers.get('content-security-policy'), "default-src 'none'; sandbox");
    const body = Buffer.from(await response.arrayBuffer());
    assertIdentity(body, entry);
    assert.deepEqual(rangeReads.at(-1), { offset: slice.offset, length: entry.bytes });
    const head = await read('HEAD');
    assert.equal(head.status, 200);
    assert.equal(head.headers.get('content-length'), String(entry.bytes));
    assert.equal(await head.text(), '');
    assert.equal((await read('OPTIONS')).status, 204);
    assert.equal((await read('GET', { 'If-None-Match': '"' + entry.sha256 + '"' })).status, 304);
    for (const offset of [0, entry.bytes - 1]) {
      const partial = await read('GET', { Range: 'bytes=' + offset + '-' + offset });
      assert.equal(partial.status, 206);
      assert.equal(partial.headers.get('content-range'), 'bytes ' + offset + '-' + offset + '/' + entry.bytes);
      assert.deepEqual(rangeReads.at(-1), { offset: slice.offset + offset, length: 1 });
      assert.deepEqual(Buffer.from(await partial.arrayBuffer()), body.subarray(offset, offset + 1));
    }
    assert.equal((await read('GET', { Range: 'bytes=' + entry.bytes + '-' })).status, 416);
    assert.equal((await request(url, 'PUT')).status, entry.indexed ? 403 : 405);
    const query = await read('HEAD', {}, url + '?fixture=1');
    assert.equal(query.status, 400);
    if (entry.indexed) assert.deepEqual(slice, { sha256: entry.sha256, bytes: entry.bytes, offset: 0 });
  }

  const runtimeManifest = await import(pathToFileURL(resolve(project, 'src/content/assets/packed-release.json')),
    { with: { type: 'json' } });
  const figureSlice = runtimeManifest.default.members[packed.routes[figure.url].sha256];
  const originalOffset = figureSlice.offset;
  let reads = 0;
  try {
    figureSlice.offset = packed.packs[figureSlice.pack].bytes;
    const response = await worker.fetch(new Request(origin + figure.url), {
      BUCKET: { get: async () => { reads += 1; } },
    });
    assert.equal(response.status, 503);
    assert.equal(reads, 0, 'An out-of-bounds slice reached object storage');
  } finally {
    figureSlice.offset = originalOffset;
  }

  const raw = await readFile(packFile(directory, primary.sha256));
  const token = 'generated-worker-fixture';
  const tokenEnv = { ASSET_UPLOAD_TOKEN_SHA256: digest(token),
    ASSET_UPLOAD_TOKEN_EXPIRES_AT: '2999-01-01T00:00:00Z' };
  let object;
  const writable = {
    head: async key => {
      assert.equal(key, packKey(primary.sha256));
      return object;
    },
    put: async (key, stream, options) => {
      assert.equal(key, packKey(primary.sha256));
      assert.deepEqual(options.onlyIf, { etagDoesNotMatch: '*' });
      assert.equal(options.sha256, primary.sha256);
      assertIdentity(Buffer.from(await new Response(stream).arrayBuffer()), primary);
      object = { size: raw.length, customMetadata: options.customMetadata };
      return object;
    },
  };
  const write = path => worker.fetch(new Request(origin + path, { method: 'PUT',
    headers: { 'x-asset-upload-token': token, 'content-length': String(raw.length) },
    body: raw, duplex: 'half',
  }), { BUCKET: writable, ...tokenEnv });
  assert.equal((await write(address(primary))).status, 200);
  assert.equal((await (await write(address(primary))).json()).reused, true);
  object.size += 1;
  assert.equal((await write(address(primary))).status, 409);
  assert.equal((await write(model.url)).status, 405);

  assert.equal((await request(address(retiredElbow))).status, 404);
  assert.equal((await request('/review-evidence/' + evidence.sha256 + '/unselected.webp')).status, 404);
  assert.equal((await request(receipt.url + '.other')).status, 404);
}

async function checkDownload(browser, origin, path, file, html) {
  const context = await browser.newContext();
  try {
    const page = await context.newPage();
    // Verify the exact navigated HTML before Chromium can evict a large response body.
    const entry = await page.request.get(origin + '/');
    assert.equal(entry.status(), 200);
    assertIdentity(await entry.body(), html);
    await context.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== origin) return route.abort();
      return url.pathname === '/' ? route.fulfill({ response: entry }) : route.continue();
    });
    await page.goto(origin + '/#/' + path);
    const download = page.getByRole('link', { name: file.name + ' ↓', exact: true });
    const [saved] = await Promise.all([page.waitForEvent('download'), download.click()]);
    assert.equal(saved.suggestedFilename(), file.name);
    assertIdentity(await readFile(await saved.path()), file);
  } finally {
    await context.unrouteAll({ behavior: "wait" });
    await context.close();
  }
}

async function checkRelease(browser, origin, upstream, candidate, candidateStage) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, serviceWorkers: 'block' });
  try {
    const page = await context.newPage();
    page.setDefaultTimeout(12000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await context.route('**/*', async route => {
      const request = route.request(), url = new URL(request.url());
      if (url.origin !== origin) return route.abort();
      const range = await request.headerValue('range');
      const response = await page.request.fetch(upstream + url.pathname + url.search, {
        method: request.method(), headers: range ? { range } : {}, maxRedirects: 0,
      });
      return route.fulfill({ response });
    });
    const visit = route => page.goto(origin + '/#/' + route);
    const heading = name => page.getByRole('heading', { name, exact: true, level: 1 });

    await visit('library');
    await heading('Asset Library').waitFor();
    const studies = await page.evaluate(async () => {
      const response = await fetch('/api/gallery/v1/studies');
      if (response.status !== 200) throw Error('Study API unavailable');
      return response.json();
    });
    assert.equal(studies.version, 1);
    assert.equal(studies.lessons.find(lesson => lesson.id === 'right-arm')?.stops.join(','), candidate ? 'elbow,shoulder' : undefined);

    await visit('library/bronchial_tree');
    const file = candidate ? candidateFile : publishedFile;
    if (!candidate) {
      const history = page.getByRole('navigation', { name: 'Revision history' });
      const old = history.locator('a[href="#/' + sourceFork + '"]');
      await old.waitFor();
      assert.equal(await history.locator('a[href="#/' + firstFork + '"]').count(), 0);
      await old.click();
    }
    const score = candidate ? '14/16' : '11/16';
    await page.getByText('Rating · ' + score, { exact: false }).waitFor();
    const download = page.getByRole('link', { name: file.name + ' ↓', exact: true });
    const href = await download.getAttribute('href');
    assert.equal(href, address(file));
    assert.deepEqual(await browseAsset(page, href), { status: 200, bytes: file.bytes, sha256: file.sha256 });
    await page.getByText('Assessment and reviewed views', { exact: true }).click();
    const assessment = page.locator('details[open]').filter({ hasText: 'Assessed export' }).first();
    await assessment.getByText(file.sha256, { exact: true }).waitFor();
    const witness = assessment.getByRole('link', { name: candidate ? /^Start at the trunk/ : /^Neutral r13 overview/ });
    const evidence = await witness.getAttribute('href');
    assert.equal(new URL(evidence, origin).origin, origin);
    const checked = await browseAsset(page, evidence);
    assert.equal(checked.status, 200);
    assert.equal(checked.sha256, candidate
      ? '25f4c42dd5bd378dc9a2fbcd90758f65d17e4d006de9aedad8eaaa202d0d9281'
      : 'c8d4264c82cf9f391d4a2a8110355dce8f4ffd359be3ea85dab7a2383254f6e1');

    const index = await page.evaluate(async () => (await fetch('/assets/index.json')).json());
    assert.equal(index.assets.some(asset => asset.sha256 === candidateFile.sha256), false);
    assert.equal(index.assets.some(asset => asset.sha256 === retiredElbow.sha256), !candidate);
    const elbow = await browseAsset(page, address(retiredElbow));
    assert.equal(elbow.status, candidate ? 404 : 200);
    if (!candidate) assert.deepEqual(elbow, { status: 200, bytes: retiredElbow.bytes, sha256: retiredElbow.sha256 });
    assert.equal((await browseAsset(page, address(candidateFile))).status, candidate ? 200 : 404);

    await visit(firstFork);
    if (candidate) await page.getByRole('link', { name: candidateFile.name + ' ↓', exact: true }).waitFor();
    else await heading('View unavailable').waitFor();
    await visit('use-cases/right-arm/elbow');
    if (candidate) {
      await heading('Right elbow').waitFor();
      await page.getByRole('navigation', { name: 'Right arm lessons' }).waitFor();
    } else await heading('View unavailable').waitFor();

    const cutaway = airway.assets.find(asset => asset.id === 'tracheaCutaway');
    if (candidate) {
      const open = airway.assets.find(asset => asset.id === 'tracheaOpen');
      for (const [asset, rating] of [[open, '12/16'], [cutaway, '14/16']]) {
        await visit('library/trachea/open-airway-r06?file=' + asset.sha256);
        await page.getByText('Rating · ' + rating, { exact: false }).waitFor();
        await page.getByText('Assessment and reviewed views', { exact: true }).click();
        await page.locator('details[open]').filter({ hasText: 'Assessed export' }).first()
          .getByText(asset.sha256, { exact: true }).waitFor();
      }
    }
    await visit('use-cases/one-breath');
    const scene = page.getByRole('region', { name: 'Interactive scene' });
    let stageLink = '#/stage';
    if (candidate) {
      await scene.getByRole('button', { name: 'Inspect in 3D' }).click();
      await scene.locator('canvas').waitFor();
      const stage = scene.getByRole('link', { name: /Open in 3D Stage/ });
      stageLink = await stage.getAttribute('href');
      assert.match(stageLink, /^#\/stage\/trachea-cutaway-v1/);
      await stage.click();
      await heading('3D Stage').waitFor();
      await scene.locator('canvas').waitFor();
      await page.getByRole('link', { name: 'Return to One Breath' }).waitFor();
    } else {
      await page.getByRole('heading', { level: 1, name: /One Breath/ }).waitFor();
      assert.equal(await scene.count(), 0);
      await page.goto(origin + '/' + candidateStage);
      await heading('View unavailable').waitFor();
      await visit('stage');
      await heading('3D Stage').waitFor();
      await scene.locator('canvas').waitFor();
    }
    const trachea = await browseAsset(page, address({ ...cutaway, name: cutaway.file }));
    assert.deepEqual(trachea, { status: 200, bytes: cutaway.bytes, sha256: cutaway.sha256 });

    await visit('archive/dental-image26/combined');
    const fallback = page.getByText('The retained video is unavailable. The narration and study record are still available.');
    const video = page.locator('video');
    if (candidate) {
      const playable = () => page.waitForFunction(() => document.querySelector('video')?.readyState >= 1);
      await playable();
      const videoPath = await video.getAttribute('src');
      await page.route(origin + videoPath, route => route.fulfill({ status: 503 }));
      await page.reload();
      await fallback.waitFor();
      await page.unroute(origin + videoPath);
      await page.getByRole('button', { name: 'Retry video' }).click();
      await playable();
    } else {
      await fallback.waitFor();
      assert.equal(await video.count(), 0);
    }
    await page.getByText('Narration transcript', { exact: true }).click();
    assert.ok(await page.locator('.ga-film-transcript p').count() > 0);

    await visit('library/swirendo-pilot/fdi31-prepared-r03');
    await page.getByText('Historical r03 GLB unavailable locally.', { exact: false }).waitFor();
    assert.equal(await page.getByRole('link', { name: /A_1_31_T2_SEG_na__layered.glb ↓/ }).count(), 0);
    assert.deepEqual(errors, []);
    return { studies, assets: index.assets.length, fork: candidate ? firstFork : sourceFork, score, evidence: checked,
      download: file, elbow, trachea, stage: stageLink, archive: candidate ? 'playback and retry' : 'transcript fallback' };
  } finally {
    await context.unrouteAll({ behavior: "wait" });
    await context.close();
  }
}

await mkdir(capture, { recursive: true });
const builds = [['candidate', candidateURL, candidateProject], ['published', publishedURL, publishedProject]];
for (const [name, , project] of builds) {
  const release = JSON.parse(await readFile(resolve(project, 'src/content/assets/gallery-release.json')));
  for (const origin of origins) await checkWorker(project, origin, release.studies, name === 'candidate');
  console.log('PASS generated Worker', name, origins.join(', '));
}
if (workerOnly) process.exit(0);
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER, headless: true, chromiumSandbox: true,
  args: ['--enable-unsafe-swiftshader'],
});
try {
  const releases = {};
  for (const [name, upstream, project] of builds) {
    const libraryRows = await checkCompiledCatalog(project, name === 'candidate');
    const html = await readFile(join(project, 'dist/index.html'));
    const htmlSha256 = digest(html);
    await checkDownload(browser, upstream, name === 'candidate' ? firstFork : sourceFork,
      name === 'candidate' ? candidateFile : publishedFile, { bytes: html.length, sha256: htmlSha256 });
    const results = [];
    for (const origin of origins) {
      const observed = await checkRelease(browser, origin, upstream, name === 'candidate', releases.candidate?.stage);
      results.push(observed);
      console.log('PASS', name, origin, observed.score, observed.archive);
    }
    assert.deepEqual(results[0], results[1], name + ' release changed by browser origin');
    const { studies, ...observed } = results[0];
    releases[name] = { htmlSha256, libraryRows, studyApiSha256: digest(JSON.stringify(studies)), ...observed };
  }
  assert.notEqual(releases.candidate.download.sha256, releases.published.download.sha256);
  await writeFile(join(capture, 'release-browser.json'), JSON.stringify({
    browser: browser.version(), origins, publishedVersion: frozenV10.version, releases,
  }, null, 2) + '\n');
} finally {
  await browser.close();
}
