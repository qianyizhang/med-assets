import assert from 'node:assert/strict';
import { sha256 as hash } from './assertions.mjs';
import { readFile } from 'node:fs/promises';
import { readCaptions } from '../../app/src/content/gallery/archive-captions.js';

const repo = new URL('../../../../', import.meta.url);
const image26 = 'experiments/dental-image26/';
const image26Page = '/#/archive/dental-image26';
const retiredTreatments = '/#/archive/dental-video-treatments';
const retiredAssets = {
  'comparison.mp4': 'fbb9a10b148b402d228de6073a97ceefaaf53724a881ce79c9113d1456636a9f',
  'hyperframes.mp4': '101901f76e91e0e73efdfcead0dd43ef5b647a59e44332b216e86609ee0f2013',
  'manimgl.mp4': 'd56277636ff853be73f3dfce6d2865c6cec28c6d155767dab2f800e539844c52',
  'remotion.mp4': '1ac075f29da07a749f44a054e977c1d56019328090f00096c88a3df91cad9cd2',
  'storyboard.jpg': 'd56f4cdaa135011f59adeb6d005e113d10291c9e080a69f2cc5bf52e5da10265',
};

async function checkFilms(page, dest, dir) {
  const collections = JSON.parse(await readFile(new URL('transport/collection-archives.json', repo), 'utf8'));
  const members = await readFile(new URL(collections['teaching-media'].checksumList.path, repo), 'utf8');
  const paths = new Map(members.trim().split('\n').map((entry) => entry.split('  ').reverse()));
  const image26Ids = [...paths].filter(([path]) => path.startsWith(image26) && path.endsWith('.mp4')).map(([path, sha256]) => ({
    file: path.slice(image26.length), sha256,
    id: path.includes('/films/') ? path.split('/').at(-1).replace('.mp4', '') : 'combined',
  }));
  assert.equal(image26Ids.length, 6);
  const video = page.locator('video');
  const metadata = () => page.waitForFunction(() => {
    const player = document.querySelector('video');
    return player?.readyState >= 1 && Number.isFinite(player.duration) && player.videoWidth > 0;
  });
  await page.getByRole('link', { name: /Dental Image 2.6 stories/ }).click();
  await metadata();
  assert.equal(new URL(page.url()).hash, image26Page.slice(1));
  for (const { file, sha256, id } of image26Ids) {
    const name = file.split('/').at(-1);
    const route = '/assets/' + sha256 + '/' + name;
    await page.goto(dest + image26Page + '/' + id);
    await metadata();
    assert.equal(await video.getAttribute('src'), route);
    const range = await page.request.get(dest + route, { headers: { range: 'bytes=0-31' } });
    assert.equal(range.status(), 206);
    assert.match(range.headers()['content-range'], /^bytes 0-31\/\d+$/);
    assert.equal(hash(await (await page.request.get(dest + route)).body()), sha256);
    const seek = await video.evaluate(async (player) => {
      player.muted = true;
      await player.play();
      player.pause();
      const target = player.duration * 0.4;
      const sought = new Promise((resolve) => player.addEventListener('seeked', resolve, { once: true }));
      player.currentTime = target;
      await sought;
      player.textTracks[0].mode = 'hidden';
      return player.currentTime;
    });
    assert.ok(seek > 5, name);
    await page.waitForFunction(() => document.querySelector('video').textTracks[0].cues?.length > 0);
    const srt = image26 + file.replace('.mp4', '.srt');
    const expected = readCaptions(await readFile(new URL(srt, repo), 'utf8'));
    const actual = await video.evaluate((player) => [...player.textTracks[0].cues].map(({ startTime, endTime, text }) =>
      ({ start: Math.round(startTime * 1000), end: Math.round(endTime * 1000), text })));
    assert.deepEqual(actual, expected, name);
    if (['combined', '05-implant'].includes(id)) {
      await page.screenshot({ path: dir + 'film-' + id + '.png', fullPage: true });
    }
  }
  const url = await video.getAttribute('src');
  await page.route('**' + url, (request) => request.fulfill({ status: 503 }));
  await page.reload();
  await page.getByText(/retained video is unavailable/).waitFor();
  await page.getByText('Narration transcript', { exact: true }).press('Enter');
  assert.ok(await page.getByRole('link', { name: /Original scripts and prompts/ }).isVisible());
  await page.screenshot({ path: dir + 'film-unavailable.png', fullPage: true });
  await page.unroute('**' + url);
  await page.getByRole('button', { name: 'Retry video' }).press('Enter');
  await metadata();
  console.log('PASS six exact Image 2.6 films, native playback, seek/range, timed captions, discovery, unavailable media and retry.');
}

async function checkRetiredTreatments(page, dest) {
  await page.getByRole('link', { name: '← Experiments & Archive' }).click();
  await page.getByRole('heading', { name: 'Experiments & Archive', exact: true }).waitFor();
  assert.equal(await page.locator('a[href^="' + retiredTreatments.slice(1) + '"]').count(), 0);
  assert.ok(await page.getByRole('link', { name: /Dental shot studies/ }).isVisible());
  for (const suffix of ['', '/hyperframes', '/remotion', '/manimgl', '/comparison']) {
    await page.goto(dest + retiredTreatments + suffix);
    await page.getByRole('heading', { name: 'View unavailable', exact: true }).waitFor();
    assert.equal(await page.locator('video').count(), 0);
  }
  const index = await (await page.request.get(dest + '/assets/index.json')).json();
  for (const [name, sha256] of Object.entries(retiredAssets)) {
    assert.ok(!index.assets.some((asset) => asset.name === name && asset.sha256 === sha256), name);
    const url = dest + '/assets/' + sha256 + '/' + name;
    for (const method of ['GET', 'HEAD']) {
      const response = await page.request.fetch(url, { method });
      assert.equal(response.status(), 404, method + ' ' + url);
    }
  }
  console.log('PASS retired dental treatment bookmarks and exact download addresses are unavailable.');
}

export async function checkArchive(page, dest, dir) {
  await page.goto(dest + '/#/use-cases');
  await page.getByRole('link', { name: 'Experiments & Archive →' }).press('Enter');
  await page.getByRole('heading', { name: 'Experiments & Archive', exact: true }).waitFor();
  for (const path of ['kidney-outline-trial', 'planning', 'planning/coverage', 'planning/gaps']) {
    const fragment = '#/archive/' + path;
    assert.equal(await page.locator('a[href="' + fragment + '"]').count(), 0);
    await page.goto(dest + '/' + fragment);
    await page.getByRole('heading', { name: 'View unavailable' }).waitFor();
    await page.goBack();
    await page.getByRole('heading', { name: 'Experiments & Archive', exact: true }).waitFor();
  }
  await checkFilms(page, dest, dir);
  await checkRetiredTreatments(page, dest);
}
