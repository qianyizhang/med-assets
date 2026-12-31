// Capture the saved acquisition for every preset in a read-only pre-capture volume.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {serve} from './loopback.mjs';

const args = process.argv.slice(2);
if (args[0] === '--data') {
  const [, data, output] = args;
  await serve('workbench', [
    'scanner', '--data', data, '--study', join(data, 'study'),
    '--build', join(data, 'builds'), '--no-open', '--port', '0',
  ], url => capture(url, output));
} else {
  await capture(...args);
}

async function capture(url, output) {
  const origin = new URL(url);
  assert.equal(origin.protocol, 'http:');
  assert.equal(origin.hostname, '127.0.0.1');
  const response = await fetch(new URL('/api/session', origin), {redirect:'error'});
  assert.ok(response.ok);
  const session = await response.json();
  const manifest = await fetch(new URL('/api/volumetric', origin), {redirect:'error'});
  assert.ok(manifest.ok);
  const bytes = Buffer.from(await manifest.arrayBuffer());
  assert.equal(createHash('sha256').update(bytes).digest('hex'), session.volumetric);
  const volume = JSON.parse(bytes);
  assert.equal(session.writable, false);
  assert.equal(session.player, volume.renderer);
  assert.equal(volume.fidelity, 3);
  assert.ok([1, 2].includes(volume.schemaVersion));
  assert.ok(volume.presets.every(p => (volume.schemaVersion === 2 || p.prior) && !p.capture && !p.finding));
  const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
  await mkdir(output, {mode:0o700});
  const browser = await chromium.launch({
    executablePath:process.env.MODEL_SURVEY_BROWSER, chromiumSandbox:true,
    args:['--enable-unsafe-swiftshader','--use-angle=metal'],
  });
  try {
    const page = await browser.newPage({reducedMotion:'reduce',viewport:{width:1360,height:900}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', msg => { if (msg.type()==='error') errors.push(msg.text()); });
    const captures = {};
    for (const item of volume.presets) {
      assert.match(item.id, /^[a-z0-9-]+$/);
      const params = new URLSearchParams({region:item.regionId,view:item.id});
      await page.goto(new URL('/scanner/#/volumetric?' + params, origin).href, {waitUntil:'domcontentloaded'});
      const scanner = page.locator(`.volume-scanner[data-preset="${item.id}"][data-drawn=true]`);
      await scanner.waitFor({timeout:25000});
      assert.equal(await scanner.getAttribute('data-patch'), item.patchId ?? 'off');
      assert.equal(await scanner.getAttribute('data-phase'), String(item.phase));
      if (volume.schemaVersion === 2) {
        const saved = scanner.getByRole('button', {name:'Saved preset', exact:true});
        await saved.click();
        await scanner.waitFor({timeout:25000});
        assert.equal(await saved.getAttribute('aria-pressed'), 'true');
      }
      const png = await scanner.getByLabel('Standard B-mode', {exact:true}).evaluate(
        canvas => canvas.toDataURL('image/png').split(',')[1]);
      const data = Buffer.from(png, 'base64');
      await writeFile(join(output, item.id + '.png'), data, {flag:'wx'});
      captures[item.id] = createHash('sha256').update(data).digest('hex');
      if (Object.keys(captures).length % 20 === 0) console.log('Captured', Object.keys(captures).length);
    }
    assert.deepEqual(errors, []);
    const receipt = {browser:browser.version(), bundle:session.volumetric, renderer:session.player, captures};
    await writeFile(join(output, 'browser.json'), JSON.stringify(receipt), {flag:'wx'});
    console.log('Captured all', volume.presets.length, 'presets');
  } finally {
    await browser.close();
  }
}
