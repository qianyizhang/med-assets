// Verify the distinct mesh identities of the worked and reference scenes.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
const base = new URL(process.argv[2]);
const manifest = await fetch(new URL('development/asset-inventory.json', base)).then(response => response.json());
const visit = manifest.cases.find(row => row.id === 'pregnancy-late-normal');
const chapter = visit.chapters.find(row => row.id === 'late-placenta');
const previous = 'cd98419816723d32796e25f91982514e752d20dd11fe4b51111069e5c401e645';
const current = manifest.chapterMeshBindings[visit.id][chapter.id].placenta;
assert.notEqual(current.meshSha256, previous);
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE);
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER, chromiumSandbox: true,
  args: ['--enable-unsafe-swiftshader'],
});
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
try {
  const page = await browser.newPage();
  const retained = page.waitForResponse(response => response.ok() &&
    new URL(response.url()).pathname.endsWith('/worked-meshes/pregnancy-late-presentation/placenta.mesh'));
  const url = new URL(visit.url, base);
  url.search = new URLSearchParams({ chapter: chapter.id, frame: chapter.evidenceFrame });
  url.hash = 'exam';
  await page.goto(url.href);
  assert.equal(hash(await (await retained).body()), previous);
  const companion = page.locator('.chapter:not([hidden]) details.ct-exemplar');
  const adapted = page.waitForResponse(response => response.ok() && response.url() === new URL(current.path, base).href &&
    response.frame().url().includes('sweep=pregnancy-late-presentation'));
  await companion.locator('summary').press('Enter');
  await companion.frameLocator('iframe').locator('#sceneHelp:not([hidden])').waitFor();
  assert.equal(hash(await (await adapted).body()), current.meshSha256);
  console.log('The worked page fetched r01 and its separate native reference fetched the exact r04 pin.');
} finally {
  await browser.close();
}
