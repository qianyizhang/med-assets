import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';
const [address, captures] = process.argv.slice(2);
const base = new URL(address);
const doc = await fetch(new URL('development/asset-reviews/organs/reviews.json', base)).then(r=>r.json());
const expected = doc.records.filter(row => row.workedMeshSha256);
const axes = ['fidelity','form','readability','economy'];
assert.equal(new Set(expected.map(r=>r.chapter)).size,14);
assert.equal(expected.length,56);
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE);
const browser = await chromium.launch({
  executablePath:process.env.MODEL_SURVEY_BROWSER,chromiumSandbox:true,
  args:['--enable-unsafe-swiftshader'],
});
await mkdir(captures,{recursive:true});
const bookmark = (record) => new URL('development/assets.html#' +
  ['case',record.case,record.chapter,record.part,record.occurrence].map(encodeURIComponent).join('/'),base);
try {
  const page = await browser.newPage({viewport:{width:1360,height:960},reducedMotion:'reduce'});
  page.setDefaultTimeout(35_000);
  const evidence = page.locator('#evidence');
  await page.goto(bookmark(expected[0]).href);
  for (const record of expected) {
    const url = bookmark(record);
    await page.evaluate(hash=>{ location.hash = hash; }, url.hash);
    await evidence.getByText(record.scoreEvidence.readability,{exact:true}).waitFor();
    const scores = await evidence.locator('dl.scores dd').evaluateAll(nodes=>nodes.map(n=>n.firstChild.textContent));
    assert.deepEqual(scores,axes.map(axis=>record.scores[axis]+'/4'),url.hash);
  }
  console.log('56 scores read from the workbench');
  const viewed = [
    expected.find(r => r.chapter==='breast-cyst-anti' && r.part==='Fibroglandular tail' && r.occurrence===2),
    expected.find(r => r.chapter==='breast-retro-limited-repeat' && r.part==='Pectoral fascia'),
  ];
  for (const record of viewed) {
    assert(record);
    await page.evaluate(hash=>{ location.hash=hash; },bookmark(record).hash);
    await page.locator('#mesh[data-ready]').waitFor();
    const figure = evidence.locator('img[src$="worked-'+record.chapter+'.webp"]');
    await figure.scrollIntoViewIfNeeded();
    assert(await figure.evaluate(async img=>{img.loading='eager';await Promise.race([img.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('Witness decode timed out')),5000))]);return img.naturalWidth>0;}));
    await page.screenshot({path:join(captures,record.chapter+'.png')});
  }
  await page.close();

  const target = expected[0];
  for (const kind of ['recipe','geometry','rubric']) {
    const page = await browser.newPage();
    const pattern = kind==='geometry' ? '**/development/asset-reviews/organs/reviews.json'
      : '**/development/asset-inventory.json';
    await page.route(pattern, async route=>{
      const response = await route.fetch();
      const data = await response.json();
      if (kind==='geometry') {
        const record=data.records.find(r=>r.workedMeshSha256 && r.case===target.case &&
          r.chapter===target.chapter && r.part===target.part && r.occurrence===target.occurrence);
        record.workedMeshSha256='0'.repeat(64);
      } else if (kind==='recipe') {
        data.workedRecipeHashes[target.case]='0'.repeat(64);
      } else {
        data.rubricHash='0'.repeat(64);
      }
      await route.fulfill({response,json:data});
    });
    await page.goto(bookmark(target).href);
    const evidence=page.locator('#evidence');
    await evidence.getByText('This record refers to an earlier geometry recipe.',{exact:true}).waitFor();
    const values=await evidence.locator('dl.scores dd').evaluateAll(nodes=>nodes.map(n=>n.firstChild.textContent));
    assert.deepEqual(values,axes.map(()=> 'Unrated'),kind);
    await page.close();
  }
  console.log('All 56 scoped scores appeared in 14 chapters. Changed recipe, geometry and rubric withheld current scores.');
} finally {
  await browser.close();
}
