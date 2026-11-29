// Check the worked-tour disclosures and their exact local 3D scene payloads.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';

const [study, captures, ...selectedCases] = process.argv.slice(2);
const base = new URL(study);
const selected = new Set(selectedCases);
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const source = path => readFile(new URL('../cases/' + path, import.meta.url), 'utf8').then(JSON.parse);
const groups = await Promise.all(['organs', 'vascular', 'pregnancy', 'echo'].map(async owner => {
  const [{ consumers }, cases] = await Promise.all([
    source(owner + '/consumer.json'), source(owner + '/cases.json'),
  ]);
  return consumers.filter(row => row.presentation === 'pathology-companion' && (!selected.size || selected.has(row.case)))
    .map(row => ({ ...row, family: cases.find(record => record.id === row.case).family }));
}));
const companions = groups.flat();
assert.ok(companions.length, 'Expected a declared pathology companion');
if (captures) await mkdir(captures, { recursive: true });

const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox: true,
  args: ['--enable-unsafe-swiftshader'],
});
const page = await browser.newPage({ viewport: { width: 1360, height: 960 } });
const inventory = await page.request.get(new URL('development/asset-inventory.json', base).href).then(response => response.json());
const testedMeshes = new Set();
let first;

async function readyPixels(canvas) {
  await canvas.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  return canvas.screenshot();
}

async function verifyScores() {
  const cases = new Map(companions.map(row => [row.case + '/' + row.chapter, row]));
  const records = (await Promise.all(inventory.reviews.map(path => page.request
    .get(new URL('development/' + path, base).href)
    .then(response => response.json())
    .then(review => review.records)))).flat();
  const reviewed = records.filter(row =>
    cases.has(row.case + '/' + row.chapter) && row.revision.startsWith('anatomy:authored:') &&
    inventory.cases.find(record => record.id === row.case)?.chapters.find(chapter => chapter.id === row.chapter)
      ?.pathology?.parts[row.part]);
  assert.deepEqual(new Set(reviewed.map(row => row.case + '/' + row.chapter)), new Set(cases.keys()));
  const route = new URL('development/assets.html', base);
  await page.goto(route.href);
  for (const record of reviewed) {
    const key = ['case', record.case, record.chapter, record.part, 1].map(encodeURIComponent).join('/');
    route.hash = key;
    await page.evaluate(value => { location.hash = value; }, route.hash);
    const evidence = page.locator('#evidence');
    await evidence.getByText(record.task, { exact: true }).waitFor();
    const scores = await evidence.locator('.scores dd').evaluateAll(values => values.map(value => value.firstChild.textContent));
    assert.deepEqual(scores, ['fidelity', 'form', 'readability', 'economy'].map(axis => record.scores[axis] + '/4'), key);
    assert.equal(await evidence.getByText('This record refers to an earlier geometry recipe.').count(), 0);
  }
  console.log(`PASS Development workbench: ${reviewed.length} scoped review rows with four current scores.`);
}

try {
  for (const { family, case: caseId, chapter, workedFrame, pins, scene } of companions) {
    const target = new URL(`tours/${family}/${caseId}.html`, base);
    target.search = new URLSearchParams({ chapter, frame: workedFrame });
    await page.goto(target.href);
    const panel = page.locator('.chapter:not([hidden])');
    await panel.locator('.pathology-exemplar summary').waitFor();
    assert.equal(await panel.getAttribute('id'), chapter);
    const disclosure = panel.locator('.pathology-exemplar');
    const iframe = disclosure.locator('iframe');
    assert.equal(await iframe.getAttribute('src'), null);
    await disclosure.locator('summary').click();
    const viewer = disclosure.frameLocator('iframe');
    const canvas = viewer.locator('canvas');
    try {
      await canvas.waitFor({ timeout: 12000 });
    } catch (cause) {
      throw new Error(`${caseId}/${chapter}: ${await viewer.locator('#status').textContent()}`, { cause });
    }
    assert.equal(await canvas.getAttribute('data-position'), scene.initialState);
    const url = new URL(await iframe.getAttribute('src'), page.url());
    const sceneSha = url.searchParams.get('scene');
    const sceneUrl = new URL(`scenes/${sceneSha}.json`, url).href;
    const raw = await page.request.get(sceneUrl).then(response => response.body());
    assert.equal(digest(raw), sceneSha);
    const config = JSON.parse(raw);
    assert.deepEqual(config.states, scene.states);
    assert.equal(config.frame, workedFrame);
    if (caseId === 'thyroid-nodule') {
      const initial = config.states.find(state => state.id === config.initialState);
      const aboveLesion = chapter === 'thyroid-axial-superior';
      assert.deepEqual(initial.parts, aboveLesion ? ['thyroid-lobe-shell'] : ['thyroid-lobe-shell', 'worked-nodule']);
      if (chapter === 'thyroid-nodule-trans' || chapter === 'thyroid-nodule-long') {
        const comparison = config.states.find(state => state.id === 'feature-variant');
        assert.deepEqual(comparison.parts, ['thyroid-lobe-shell', 'tr5-nodule', 'echogenic-foci']);
      }
    }
    if (caseId === 'abdomen-survey' && chapter === 'ivc-long') {
      assert.ok(inventory.cases.find(row => row.id === caseId).chapters
        .find(row => row.id === chapter).exemplar, 'Keep the prior CT sweep alongside the confluence companion');
    }
    for (const pin of pins) {
      const part = pin.requirement.slice('part:'.length);
      const bound = inventory.chapterMeshBindings[caseId][chapter][part];
      assert.equal(bound.meshSha256, pin.sha256);
      assert.match(bound.chapterSha256, /^[a-f0-9]{64}$/);
      assert.equal(config.parts[part].path, bound.path);
      if (!testedMeshes.has(bound.path)) {
        const meshBytes = await page.request.get(new URL(bound.path, base).href).then(response => response.body());
        assert.equal(digest(meshBytes), pin.sha256);
        testedMeshes.add(bound.path);
      }
    }
    const before = await readyPixels(canvas);
    const checks = viewer.getByRole('checkbox');
    await checks.first().uncheck();
    assert.notDeepEqual(await readyPixels(canvas), before);
    await checks.first().check();
    const selector = viewer.getByLabel('Model state', { exact: true });
    for (const state of scene.states.filter(row => row.id !== scene.initialState)) {
      await selector.selectOption(state.id);
      assert.equal(await canvas.getAttribute('data-position'), state.id);
      assert.equal(await checks.count(), state.parts.length);
      assert.notDeepEqual(await readyPixels(canvas), before);
      if (captures) await viewer.locator('main').screenshot({ path: join(captures, `${caseId}--${chapter}--${state.id}.png`) });
    }
    if (scene.states.length > 1) await selector.selectOption(scene.initialState);
    const view = viewer.getByLabel('View', { exact: true });
    await view.selectOption(config.initialView === 'coronal' ? 'oblique' : 'coronal');
    assert.notDeepEqual(await readyPixels(canvas), before);
    await viewer.getByRole('button', { name: 'Reset view' }).click();
    await readyPixels(canvas);
    if (captures) await viewer.locator('main').screenshot({ path: join(captures, `${caseId}--${chapter}.png`) });
    first ??= { url: url.href, sceneUrl, meshUrl: new URL(Object.values(config.parts)[0].path, base).href };
    console.log(`PASS ${caseId}/${chapter}: ${pins.length} pinned parts, disclosure, orbit views and visibility.`);
  }
  for (const [url, expected] of [[first.sceneUrl, 'Unexpected scene identity'], [first.meshUrl, 'Unexpected mesh identity']]) {
    await page.route(url, async route => {
      const response = await route.fetch();
      const body = await response.body();
      body[body.length - 1] ^= 1;
      await route.fulfill({ response, body });
    });
    await page.goto(first.url);
    await page.locator('#status').filter({ hasText: expected }).waitFor();
    assert.equal(await page.locator('canvas').isVisible(), false);
    await page.unroute(url);
  }
  console.log('PASS modified scene and mesh bytes rejected without opening a 3D view.');
  if (process.env.VERIFY_PATHOLOGY_SCORES === '1') await verifyScores();
} finally {
  await browser.close();
}
