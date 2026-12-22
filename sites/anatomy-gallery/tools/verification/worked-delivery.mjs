import assert from 'node:assert/strict';
import { writeFile } from 'node:fs/promises';
import { join } from 'node:path';

// Run on the packed player. The Gallery harness blocks other origins and disables the HTTP cache.
export async function checkWorkedDelivery({ browser, base, capture, routes, prefix, sweeps }) {
  const directory = prefix + 'mesh-delivery/';
  const packets = Object.keys(routes).filter(p => p.startsWith(directory) && p.endsWith('.bin'));
  assert.ok(packets.length > 0, 'Missing grouped Worked geometry');
  const page = await browser.newPage();
  const seen = new Set(), requests = [], visits = [];
  page.on('request', req => requests.push(new URL(req.url()).pathname));
  try {
    for (const [id, sweep] of sweeps) {
      requests.length = 0;
      await page.goto(sweep);
      await page.locator('#pose[data-scene-ready]').waitFor();
      assert.equal(await page.locator('#poseNotice').count(), 0);
      const { groups, paths, chapter } = await page.evaluate(() => {
        const read = key => JSON.parse(document.getElementById(key).textContent);
        const { mediaRoot, parts, chapters } = read('record').workedSlicer;
        const root = 'cases/' + document.querySelector('main[data-owner]').dataset.owner + '/' + mediaRoot;
        return { groups: read('worked-delivery'), paths: parts.map(p => root + p.file), chapter: chapters[0].id };
      });
      const expected = [];
      for (const [hash, bytes] of groups) {
        const path = directory + hash + '.bin';
        assert.equal(routes[path].sha256, hash);
        assert.equal(routes[path].bytes, bytes);
        assert.equal(routes[path].immutable, true);
        if (!seen.has(path)) expected.push(path);
        seen.add(path);
      }
      const downloads = requests.filter(p => p.startsWith(directory) && p.endsWith('.bin'));
      assert.deepEqual(downloads.sort(), expected.sort(), id);
      assert.deepEqual(paths.filter(p => requests.includes(prefix + p)), [], id + ' raw requests');
      visits.push({ id, chapter, parts: paths.length, groups: groups.length, downloads: downloads.length });
    }
    assert.deepEqual([...seen].sort(), packets.sort());
    await checkRecovery(page, sweeps.get('aaa-negative'), base + directory, prefix);
    const bytes = packets.reduce((n, p) => n + routes[p].bytes, 0);
    const result = { bytes, groups: seen.size, corruptReplacementRejected: true, recovered: true, visits };
    await writeFile(join(capture, 'worked-delivery.json'), JSON.stringify(result, null, 2) + '\n');
    console.log('PASS grouped Worked geometry:', visits.length, 'visits,', seen.size, 'downloads, verified recovery.');
  } finally {
    await page.close();
  }
}

async function checkRecovery(page, sweep, directory, prefix) {
  const target = new URL(sweep);
  target.searchParams.set('chapter', 'proximal-aorta');
  target.searchParams.set('frame', '0');
  await page.goto(target.href);
  const ready = page.locator('#pose[data-scene-ready]');
  const notice = page.locator('#poseNotice');
  const scan = () => page.locator('#scan').evaluate(async canvas => {
    const data = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height);
    const hash = await crypto.subtle.digest('SHA-256', data.data);
    return { hash: [...new Uint8Array(hash)], evidence: JSON.parse(canvas.dataset.evidence) };
  });
  await ready.waitFor();
  const initial = await scan();
  assert.equal(initial.evidence.source, 's1233-registered-aaa');
  const { parts, groups, root } = await page.evaluate(() => {
    const read = id => JSON.parse(document.getElementById(id).textContent);
    const { mediaRoot, parts } = read('record').workedSlicer;
    return { parts, groups: read('worked-delivery'), root: 'cases/vascular/' + mediaRoot };
  });
  const direct = [];
  page.on('request', request => {
    const path = new URL(request.url()).pathname;
    if (parts.some(part => prefix + root + part.file === path)) direct.push(path);
  });
  for (const id of ['iliac-left', 'aorta']) {
    const index = parts.findIndex(part => part.id === id);
    const [hash, bytes] = groups.find(([, , members]) => members.includes(index));
    const packet = directory + hash + '.bin';
    await page.evaluate(async url => {
      const cache = await caches.open('gallery-worked-mesh-v1');
      const good = await cache.match(url);
      const damaged = new Uint8Array(await good.arrayBuffer());
      damaged[0] ^= 1;
      await cache.put(url, new Response(damaged));
    }, packet);
    // Both the cached bytes and the server's replacement are wrong.
    let attempts = 0;
    await page.route(packet, route => {
      attempts++;
      return route.fulfill({ status: 200, body: Buffer.alloc(bytes) });
    });
    await page.goto(target.href);
    await notice.filter({ hasText: 'Unavailable anatomy:' }).waitFor();
    await ready.waitFor();
    assert.ok(attempts > 0);
    assert.equal(await page.evaluate(async url => Boolean(await caches.match(url)), packet), false);
    const degraded = await scan();
    if (id === 'aorta') assert.equal(degraded.evidence.status.aorta, 'unavailable');
    else assert.deepEqual(degraded, initial);
    await page.unroute(packet);
    await Promise.all([
      page.waitForEvent('domcontentloaded'),
      notice.getByRole('button', { name: 'Retry missing anatomy' }).click(),
    ]);
    await ready.waitFor();
    assert.equal(await notice.count(), 0);
    assert.deepEqual(await scan(), initial);
    assert.equal(await page.evaluate(async url => Boolean(await caches.match(url)), packet), true);
    assert.deepEqual(direct, []);
  }
}
