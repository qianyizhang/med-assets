// Exercise only local servers started by this test. Never accept an existing fork or URL.
import assert from 'node:assert/strict';
import {execFileSync, spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {once} from 'node:events';
import {mkdir, mkdtemp, readFile, realpath, rm} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {createInterface} from 'node:readline';

const site = resolve(import.meta.dirname, '..');
const local = resolve(site, '../../.artifacts');
const data = resolve(process.env.WORKBENCH_DATA || local);
const [option, ...extra] = process.argv.slice(2);
assert.ok(!extra.length && (!option || option === '--preview'), 'Usage: prepared.mjs [--preview]');

async function serve(command, args, check) {
  const proc = spawn(join(site, command), args, {stdio: ['ignore', 'pipe', 'inherit']});
  const lines = createInterface({input: proc.stdout});
  try {
    const [line] = await Promise.race([
      once(lines, 'line', {signal: AbortSignal.timeout(90000)}),
      once(proc, 'exit').then(() => { throw Error(command + ' exited during startup'); }),
    ]);
    assert.match(line, /^http:\/\/127\.0\.0\.1:\d+\/(#\/.*)?$/);
    return await check(line.split('#')[0]);
  } finally {
    lines.close();
    if (proc.pid && proc.exitCode === null && !proc.signalCode) {
      const done = once(proc, 'close');
      proc.kill();
      await done;
    }
  }
}

const digest = bytes => createHash('sha256').update(bytes).digest('hex');
async function edit(url, expected) {
  const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
  const browser = await chromium.launch({executablePath: process.env.MODEL_SURVEY_BROWSER,
    chromiumSandbox: true, args: ['--disable-background-networking', '--use-angle=metal']});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const view = 'carotid-normal--right-cca-gray';
    const report = await (await page.request.get(url + 'api/qualification')).json();
    assert.equal(report.profile, 'preview');
    assert.equal(report.reviewWritable, false);
    assert.deepEqual(report.history, []);
    const row = report.views.find(item => item.viewId === view);
    await page.goto(url + '#/qualification?view=' + view);
    await page.getByRole('link', {name: 'Replay scan', exact: true}).click();
    await page.locator('.volume-scanner[data-drawn=true]').waitFor();
    const scan = async () => digest(Buffer.from(await page.getByLabel('Standard B-mode', {exact: true})
      .evaluate(canvas => canvas.toDataURL('image/png').split(',')[1]), 'base64'));
    const original = await scan();
    assert.equal(original, row.media.find(item => item.kind === 'scan').sha256);
    const save = page.getByRole('button', {name: 'Save candidate', exact: true});
    if (expected) {
      assert.equal(await save.count(), 0);
      assert.equal(original, expected);
      assert.deepEqual(errors, []);
      return;
    }
    await page.getByRole('slider', {name: 'Gain', exact: true}).press('ArrowRight');
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
    const changed = await scan();
    assert.notEqual(changed, original);
    await page.getByRole('combobox', {name: 'Display', exact: true}).selectOption('1');
    await page.getByLabel('Semantic overlay', {exact: true}).waitFor();
    const response = page.waitForResponse(r => r.url() === url + 'api/volumetric/candidate');
    await save.click();
    const result = await response;
    assert.equal(result.status(), 200);
    const submission = result.request().postDataJSON();
    assert.equal(submission.settings.console.mode, 0);
    assert.equal(digest(Buffer.from(submission.image, 'base64')), changed);
    await page.getByText('Candidate saved to this preview.', {exact: true}).waitFor();
    submission.settings.console.gain -= 1;
    const stale = await page.request.post(result.url(), {
      headers: {Origin: new URL(url).origin}, data: submission, maxRedirects: 0,
    });
    assert.equal(stale.status(), 409);
    assert.deepEqual(errors, []);
    return changed;
  } finally {
    await browser.close();
  }
}

async function preview() {
  await mkdir(local, {recursive: true});
  assert.equal(await realpath(local), local);
  const baseline = join(data, 'ultrasound-workbench/0.2.0-candidate.1');
  const ledger = join(baseline, 'captures/captures.ndjson');
  const initial = digest(await readFile(ledger));
  const scratch = await mkdtemp(join(local, 'check-preview-'));
  try {
    const args = ['--inputs', join(data, 'ultrasound-regional-volumes/v03-consolidation/inputs/baseline'),
      '--baseline', baseline, '--preview', join(scratch, 'preview')];
    execFileSync(join(site, 'workbench'), ['qualification', 'fork', ...args], {timeout: 90000});
    const start = ['qualification', 'serve', ...args];
    const changed = await serve('workbench', [...start, '--author'], edit);
    assert.ok(changed);
    await serve('workbench', start, url => edit(url, changed));
    assert.equal(digest(await readFile(ledger)), initial);
    console.log('Verified Standard save, stale selection rejection and read-only preview replay');
  } finally {
    await rm(scratch, {recursive: true});
  }
}

const run = (test, ...urls) => execFileSync(process.execPath, [join(import.meta.dirname, test), ...urls],
  {stdio: 'inherit', timeout: 240000});
await serve('launch.command', ['--no-open'], async baseline => {
  run('qualification.mjs', baseline);
  await serve('launch-v03.command', ['--no-open'], async study => {
    run('selected-settings.mjs', baseline, study);
    run('probe-sweep.mjs', study);
  });
});
if (option) await preview();
