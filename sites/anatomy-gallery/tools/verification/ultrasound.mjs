import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

export async function checkUltrasound({ browser, base, capture, builtApp }) {
  const page = await browser.newPage({viewport: {width: 1180, height: 840}});
  page.setDefaultTimeout(6000);
  const catalog = JSON.parse(await readFile(join(builtApp, 'src/content/gallery/teaching-inputs/ultrasound-library.json')));
  const models = [...Object.values(catalog.assets), ...Object.values(catalog.workedAssets)];
  assert.ok(models.length);
  const checked = new Set();
  async function check(url, pin) {
    assert.ok(url.startsWith('/review-evidence/'));
    const response = await page.request.get(base + url);
    assert.equal(response.status(), 200, url);
    const data = await response.body();
    assert.equal(data.length, pin.bytes);
    assert.equal(createHash('sha256').update(data).digest('hex'), pin.sha256);
    checked.add(url);
  }
  await page.goto(base + '/#/use-cases');
  await page.getByRole('link', { name: 'Body Systems', exact: true }).waitFor();
  const {enabled} = JSON.parse(await readFile(join(builtApp, 'src/content/gallery/guides.json')));
  const guides = page.getByRole('link', {name: 'Ultrasound Guides'});
  assert.equal(await guides.count(), enabled ? 1 : 0);
  if (enabled) {
    page.setDefaultTimeout(25000);
    await guides.click();
    await page.locator('#loading').waitFor({state:'attached'});
    await page.locator('#loading').waitFor({state:'hidden'});
    assert.equal(new URL(page.url()).pathname, '/guides/');
    await page.getByRole('link', {name:'← Anatomy Gallery'}).click();
    await guides.waitFor();
    await page.goto(base + '/guides#late/0/1');
    await page.locator('#loading').waitFor({state:'hidden'});
    await page.locator('#ref').evaluate(img => img.decode());
    assert.equal(page.url(), base + '/guides/#late/0/1');
    assert.equal(await page.locator('#illustration').getAttribute('aria-pressed'), 'true');
    await page.route('**/guides/packs/*.bin', route => route.abort(), {times:1});
    await page.evaluate(async () => { await caches.delete('ultrasound-guides-v1'); });
    await page.reload();
    await page.locator('#retry').waitFor();
    await page.locator('#retry').click();
    await page.locator('#loading').waitFor({state:'hidden'});
    await page.locator('#ref').evaluate(img => img.decode());
    console.log('Verified Gallery entry, return, deep link, missing pack and retry');
  }
  for (const route of ['use-cases/ultrasound', 'use-cases/ultrasound-abdomen/gallbladder',
    'use-cases/ultrasound-development', 'use-cases/ultrasound-assets', 'use-cases/sweep-gallbladder',
    'compare/teaching-target', 'compare/teaching-refinements']) {
    await page.goto(base + '/#/' + route);
    await page.getByRole('heading', {name:enabled ? 'This ultrasound view has retired' : 'View unavailable'}).waitFor();
    if (enabled) assert.equal(await guides.getAttribute('href'), '/guides/?from=gallery');
  }
  assert.equal((await page.request.get(base + '/ultrasound-player/')).status(), 404);
  const studies = await (await page.request.get(base + '/api/gallery/v1/studies')).json();
  assert.ok(!studies.lessons.some(l => /^(sweep-|ultrasound-)/.test(l.id)));
  let captured = false;
  for (const model of models) {
    const family = catalog.families[model.asset] ?? model.asset.replaceAll(':', '-');
    await page.goto(base + '/#/library/' + family + '/' + model.revision + '?file=' + model.sha256);
    await page.getByText(model.sha256, {exact:true}).waitFor();
    const link = page.getByRole('link', {name:'Download exact packed mesh'});
    await check(await link.getAttribute('href'), model);
    assert.equal(await page.locator('a[href*="ultrasound-player"]').count(), 0);
    for (const use of model.workedUses ?? []) {
      if (!use.review) continue;
      const figure = use.review.figure;
      await check(figure.url, figure);
      const image = page.locator('img[src="' + figure.url + '"]').first();
      assert.ok(await image.count());
      if (!captured) {
        await image.locator('xpath=ancestor::details').locator('summary').click();
        await image.scrollIntoViewIfNeeded();
        await image.evaluate(img => img.decode());
        await page.screenshot({path: join(capture, 'library-figure.png')});
        captured = true;
      }
    }
  }
  assert.ok(captured);
  console.log('Verified Library exports', models.length, 'unique resource routes', checked.size);
}
