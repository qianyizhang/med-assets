import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import test from 'node:test';
import { createGalleryDelivery } from '../src/content/shared/release-delivery.js';
import { compileResources } from '../src/content/shared/release-resources.js';

const expected = Buffer.from('exact fixture bytes');
const sha256 = createHash('sha256').update(expected).digest('hex');
const make = (path, mediaType) => ({ path, mediaType, sha256, bytes: expected.length });
const model = make('models/current.glb', 'model/gltf-binary');
const evidence = { ...make('reviews/witness.webp', 'image/webp'), url: '/review-evidence/' + sha256 + '/witness.webp' };
const receipt = make('reviews/receipt.json', 'application/json');
const archive = make('experiments/film.mp4', 'video/mp4');
const older = { ...make('models/older.glb', 'model/gltf-binary'), name: 'older.glb' };
const publicIndex = { assets: [older] };
const inputs = { publicIndex, localDelivery: { assets: [model], receipts: [receipt] },
  archive: [archive], reviews: { campaign: [{ sources: [], views: [evidence] }] } };

test('a selected release combines pin-verified reads while leaving public listing and write admission independent', async () => {
  const resources = compileResources({ selection: 'candidate', ...inputs });
  const studies = { version: 1, lessons: [{ id: 'fixture' }] };
  const handle = createGalleryDelivery(publicIndex, () => true, { resources, studies });
  const instances = resources.filter(resource => !resource.localOnly);
  assert.equal(instances.length, 3);
  let available = false;
  const bucket = {
    head: async () => available && { size: expected.length, customMetadata: { sha256 } },
    get: async (key, options) => ({ body: options?.range
      ? expected.subarray(options.range.offset, options.range.offset + options.range.length) : expected }),
    put: () => assert.fail('Selected release granted a write'),
  };
  const request = (path, options) => new Request('https://fixture.test' + path, options);
  const fetch = (path, options, env = { BUCKET: bucket }) => handle(request(path, options), env);
  for (const entry of instances) {
    assert.equal((await fetch(entry.url)).status, 503);
    available = true;
    assert.deepEqual(Buffer.from(await (await fetch(entry.url)).arrayBuffer()), expected);
    const head = await fetch(entry.url, { method: 'HEAD' });
    assert.equal(head.headers.get('content-length'), String(expected.length));
    assert.equal(await head.text(), '');
    const range = await fetch(entry.url, { headers: { range: 'bytes=0-3' } });
    assert.equal(range.status, 206);
    assert.deepEqual(Buffer.from(await range.arrayBuffer()), expected.subarray(0, 4));
    assert.equal((await fetch(entry.url, { method: 'PUT' })).status, 405);
    available = false;
  }
  const film = resources.find(resource => resource.localOnly);
  available = true;
  assert.equal((await fetch(film.url)).status, 503);
  assert.equal((await fetch(film.url, undefined, { LOCAL_GALLERY_FILES: bucket })).status, 200);
  assert.equal((await fetch('/assets/' + sha256 + '/excluded.glb')).status, 404);
  assert.deepEqual(await (await fetch('/assets/index.json')).json(), publicIndex);
  assert.deepEqual(await (await fetch('/api/gallery/v1/studies')).json(), studies);
  assert.deepEqual(compileResources({ selection: 'published', ...inputs }), []);
  assert.throws(() => compileResources({ selection: 'candidate', ...inputs,
    localDelivery: { assets: [model], receipts: [{ ...receipt, bytes: undefined }] } }), /verified identity/);
});

test('a worked-exam directory resolves only an indexed, digest-bound index', async () => {
  const directory = '/ultrasound-player/worked/tours/';
  const handle = createGalleryDelivery({ assets: [] }, () => false, { resources: [], studies: {} }, {
    [directory + 'index.html']: { ...make('index.html', 'text/html'), name: 'index.html', inline: true },
  });
  const request = path => new Request('https://fixture.test' + path);
  const env = { BUCKET: {
    head: async key => {
      assert.equal(key, 'assets/sha256/' + sha256);
      return { size: expected.length, customMetadata: { sha256 } };
    },
    get: async () => ({ body: expected }),
  } };
  assert.deepEqual(Buffer.from(await (await handle(request(directory), env)).arrayBuffer()), expected);
  assert.equal((await handle(request(directory), {})).status, 503);
  assert.equal((await handle(request(directory + 'absent/'), env)).status, 404);
});

test('packed aliases share a single member and an out-of-bounds slice fails before storage', async () => {
  const alias = { ...older, name: 'alias.glb' };
  const index = { assets: [older, alias] };
  const readOnly = '/review-evidence/' + sha256 + '/compatibility.glb';
  const packed = {
    routes: { [readOnly]: { ...older, inline: true } },
    members: { [sha256]: { pack: sha256, offset: 0, bytes: older.bytes } },
    packs: { [sha256]: { bytes: older.bytes } },
  };
  const handle = createGalleryDelivery(index, () => true, { studies: {} }, undefined, packed);
  const request = (url, method) => new Request('https://fixture.test' + url, { method });
  const get = async (key, { range }) => {
    assert.equal(key, 'assets/sha256/' + sha256);
    assert.deepEqual(range, { offset: 0, length: expected.length });
    return { size: expected.length, customMetadata: { sha256 }, range, body: expected };
  };
  for (const file of index.assets) {
    const response = await handle(request('/assets/' + sha256 + '/' + file.name), { BUCKET: { get } });
    assert.deepEqual(Buffer.from(await response.arrayBuffer()), expected);
  }
  assert.equal((await handle(request(readOnly, 'PUT'), {})).status, 405);
  packed.members[sha256].offset = 1;
  const deny = () => assert.fail('Invalid member slice reached storage');
  assert.equal((await handle(request(readOnly), { BUCKET: { get: deny, head: deny } })).status, 503);
});

test('the release changelog serves exact Markdown without storage and rejects writes', async () => {
  const changelog = '# Gallery changelog\n\n## v15 · Changelog\n';
  const handle = createGalleryDelivery({ assets: [] }, () => false, { resources: [], changelog });
  const ask = (method, path = '/changelog.md') => handle(new Request('https://fixture.test' + path, { method }), {});
  const get = await ask('GET');
  assert.equal(get.status, 200);
  assert.equal(get.headers.get('content-type'), 'text/markdown; charset=utf-8');
  assert.equal(await get.text(), changelog);
  const head = await ask('HEAD');
  assert.equal(head.status, 200);
  assert.equal(head.headers.get('content-length'), String(Buffer.byteLength(changelog)));
  assert.equal(await head.text(), '');
  assert.equal((await ask('PUT')).status, 405);
  const frozen = createGalleryDelivery({ assets: [] }, () => false, { resources: [] });
  assert.equal(await frozen(new Request('https://fixture.test/changelog.md'), {}), null);
});
