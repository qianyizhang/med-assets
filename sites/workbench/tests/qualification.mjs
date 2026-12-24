// Replay the mounted baseline in memory. No saves, screenshots or ruling requests.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';

const url = new URL(process.argv[2]);
assert.equal(url.protocol, 'http:');
assert.equal(url.hostname, '127.0.0.1');
const read = async path => {
  const response = await fetch(new URL(path, url), {redirect: 'error'});
  assert.equal(response.status, 200, path);
  return Buffer.from(await response.arrayBuffer());
};
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const session = JSON.parse(await read('/api/session'));
assert.equal(session.mode, 'qualification');
assert.equal(session.writable, false);
assert.equal((await fetch(new URL('/api/export', url))).status, 404);
const report = JSON.parse(await read('/api/qualification'));
assert.equal(report.reviewWritable, false);
const pilots = report.views.filter(row => row.gates.G8 === 'PASS');
assert.ok(pilots.length, 'Mount a baseline with accepted pilot scans using --baseline');

const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER, chromiumSandbox: true, args: ['--use-angle=metal'],
});
try {
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  page.setDefaultTimeout(15000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  for (const {viewId, selection, media} of pilots) {
    const scan = media.find(item => item.kind === 'scan');
    assert.equal(scan?.state, 'verified', viewId);
    assert.match(scan.sha256, /^[a-f0-9]{64}$/);
    assert.equal(digest(await read('/selected/' + scan.sha256)), scan.sha256, viewId);

    await page.goto(new URL('/#/qualification?view=' + encodeURIComponent(viewId), url).href);
    const inspector = page.locator('.q-page[data-snapshot]');
    assert.equal(await inspector.getAttribute('data-snapshot'), report.snapshot);
    await inspector.getByText('Evidence and settings', {exact: true}).click();
    const details = await inspector.locator('details[open] pre').first().innerText();
    assert.deepEqual(JSON.parse(details), selection);

    await inspector.getByRole('link', {name: 'Replay scan', exact: true}).click();
    const scanner = page.locator('.volume-scanner[data-drawn=true]');
    assert.equal(await scanner.getAttribute('data-preset'), viewId);
    const png = await scanner.getByLabel('Standard B-mode', {exact: true}).evaluate(
      canvas => canvas.toDataURL('image/png').split(',')[1]);
    assert.equal(digest(Buffer.from(png, 'base64')), scan.sha256, viewId);
  }
  assert.deepEqual(errors, []);
  console.log('Verified saved baseline scans:', pilots.length);
} finally {
  await browser.close();
}
