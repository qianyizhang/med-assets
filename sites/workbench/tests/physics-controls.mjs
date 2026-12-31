// Record paired controls from the sealed scanner in a new private directory.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import cardiac from '../../../packages/ultrasound-runtime/regional/cardiac.json' with {type:'json'};
import combined from '../../../packages/ultrasound-runtime/regional/consolidated.json' with {type:'json'};

const [url, out, ...flags] = process.argv.slice(2);
assert.deepEqual(flags, flags.length ? ['--cardiac'] : []);
assert.equal(new URL(url).protocol, 'http:');
assert.equal(new URL(url).hostname, '127.0.0.1');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
async function get(path) {
  const response = await fetch(new URL(path,url), {redirect:'error'});
  assert.ok(response.ok);
  return Buffer.from(await response.arrayBuffer());
}
const session = JSON.parse(await get('/api/session'));
const manifest = await get('/api/volumetric');
assert.equal(session.writable,false);
assert.equal(session.volumetric, flags.length ? cardiac.bundle : combined.bundle);
assert.equal(hash(manifest),session.volumetric);
const volume = JSON.parse(manifest);
assert.equal(volume.renderer,session.player);
const views = new Map([...volume.presets,...volume.exploratory].map(p => [p.id,p]));
const controls = {};
const rv = 'echo-normal--rv-inflow-section';
const blocked = 'rv-inflow-obstruction-control';
const ids = [
  'breast-cyst-radial','breast-retroareolar-cyst--breast-cyst-anti',
  ...['long','short','opposite'].map(side => 'breast-axillary-node--axillary-node-'+side),
  'thyroid-normal--thyroid-node','thyroid-nodule-trans','thyroid-normal--thyroid-node-central',
  'abdomen-survey--abd-right-kidney','abdomen-renal-obstruction--renal-right-hydro',rv,blocked,
];
const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
await mkdir(out,{mode:0o700});
const browser = await chromium.launch({executablePath:process.env.MODEL_SURVEY_BROWSER,
  chromiumSandbox:true,args:['--use-angle=metal']});
try {
  const page = await browser.newPage({viewport:{width:1360,height:900}});
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  for (const id of ids) {
    const item = views.get(id);
    const route = new URLSearchParams({region:item.regionId,view:id});
    await page.goto(new URL('/scanner/#/volumetric?'+route,url).href);
    const scanner = page.locator(`.volume-scanner[data-preset="${id}"][data-drawn=true]`);
    const patch = page.getByLabel('Lesion / Patch',{exact:true});
    const capture = async (value, arm) => {
      if (value !== undefined) await patch.selectOption(value);
      await scanner.waitFor({timeout:25000});
      assert.equal(await scanner.getAttribute('data-patch'),value ?? item.patchId ?? 'off');
      // The selector updates before the scanner's next animation-frame draw.
      await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
      const png = await scanner.getByLabel('Standard B-mode',{exact:true}).evaluate(
        canvas => canvas.toDataURL('image/png').split(',')[1]);
      const bytes = Buffer.from(png,'base64');
      if (arm) await writeFile(join(out,id+'-'+arm+'.png'),bytes,{flag:'wx'});
      return {sha256:hash(bytes)};
    };
    const initial = await capture(undefined,'bound');
    if (item.capture) assert.equal(initial.sha256,item.capture.sha256,id);
    const off = await capture('off','off');
    const restored = await capture(item.patchId ?? 'off');
    const offAgain = await capture('off');
    assert.equal(initial.sha256 !== off.sha256,Boolean(item.patchId),id);
    assert.deepEqual(restored,initial,id);
    assert.deepEqual(offAgain,off,id);
    controls[id] = {initial,off,restored,offAgain};
  }
  assert.notEqual(controls[rv].initial.sha256,controls[blocked].initial.sha256);
  assert.deepEqual(errors,[]);
  const receipt = {bundle:session.volumetric,renderer:session.player,browser:browser.version(),controls,errors};
  await writeFile(join(out,'browser.json'),JSON.stringify(receipt),{flag:'wx'});
  console.log('Verified paired controls',ids.length);
} finally { await browser.close(); }
