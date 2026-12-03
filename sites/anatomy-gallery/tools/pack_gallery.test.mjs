import assert from 'node:assert/strict';
import { mkdir, mkdtemp, readFile, realpath, rename, rm, stat, writeFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import test from 'node:test';
import { PACK_LIMIT, sealRelease } from './pack_gallery.mjs';
import { createPayloadReader } from './gallery_payloads.mjs';
import { sha256, checkManifest, packFile } from '../../../transport/tools/gallery_release_files.mjs';
import { memberSlice } from '../app/src/content/shared/packed-release.mjs';

const declaration = (bytes, name) => ({ sha256: sha256(bytes), bytes: bytes.length,
  name, mediaType: name.endsWith('.webp') ? 'image/webp'
    : name.endsWith('.glb') ? 'model/gltf-binary' : 'text/html', inline: true });
const player = '/ultrasound-player/';
const frameUrl = n => player + 'sweeps/fixed/media/scan-' + String(n).padStart(2, '0') + '.webp';

test('package moves preserve the issued claim while the packer reads exact current bytes', async t => {
  const root = await mkdtemp(join(await realpath(tmpdir()), 'gallery-relocated-fixture-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  const raw = Buffer.from('verified GLB payload');
  const issued = 'lessons/issued/cutaway.glb';
  const local = 'lessons/current/cutaway.glb';
  await mkdir(dirname(join(root, local)), { recursive: true });
  await writeFile(join(root, local), raw);
  const claim = { ...declaration(raw, 'cutaway.glb'), path: issued };
  const read = await createPayloadReader(root, undefined, { [issued]: local });
  assert.deepEqual(await read([claim]), raw);
  assert.equal(await read([{ ...claim, sha256: '0'.repeat(64) }]), null);
});

async function build(t, files, overrides = {}) {
  const directory = await mkdtemp(join(await realpath(tmpdir()), 'gallery-pack-fixture-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const raw = new Map();
  const playerFiles = {}, resources = [];
  for (const [url, bytes, packOwner] of files) {
    const claim = { ...declaration(bytes, url.split('/').at(-1)), packOwner };
    raw.set(claim.sha256, bytes);
    if (url.startsWith(player)) playerFiles[url] = claim;
    else resources.push({ ...claim, url });
  }
  const release = await sealRelease(directory, {
    publicIndex: { assets: [] }, release: { resources, studies: {} }, recovery: {}, playerFiles,
    ...overrides,
  }, ({ sha256 }) => raw.get(sha256));
  return { directory, release };
}

const survey = name => fileURLToPath(new URL(`../../../packages/ultrasound-runtime/${name}.mjs`, import.meta.url));

async function surveyFixture(t, { missing = false, moduleImport = './data.js' } = {}) {
  const route = 'tours/example/visit.html';
  const files = {
    'abdomen-tours.js': 'const abdomenTours = [{id: "fixture"}];',
    [route]: '<section class="chapter" id="saved"><div><h2>Saved section</h2><p>Example</p>',
    'tours/example/visit-sweep.html': '<body data-owner="demo"><script id="record">{}</script>',
    'cases/demo/playable.js': `import ${JSON.stringify(moduleImport)}; export const chapters = () => [{id: "saved", evidenceFrame: 12, marks: [{}]}];`,
    'cases/demo/playable-scene.js': `export const createCaseModel = () => ({update() {}, anatomy: {
      visible: true, isMesh: true, name: 'Fixture', geometry: {attributes: {position: {count: 3}}}, children: []}});`,
    'cases/demo/data.js': 'export {};',
  };
  if (missing) delete files[route];
  const { directory, release } = await build(t, Object.entries(files).map(([name, raw]) =>
    [player + 'worked/' + name, Buffer.from(raw), 'fixture']));
  const portable = join(directory, 'portable');
  for (const [name, raw] of Object.entries(files)) {
    const path = join(portable, 'worked', name);
    await mkdir(dirname(path), { recursive: true });
    await writeFile(path, raw);
  }
  const catalog = join(directory, 'catalog.json');
  await writeFile(catalog, JSON.stringify({ visits: [{ id: 'fixture', route, chapters: 1 }] }));
  const manifest = JSON.stringify(release);
  await writeFile(join(directory, 'manifest.json'), manifest);
  const pin = sha256(manifest);
  const packed = (digest = pin) => spawnSync(process.execPath,
    [survey('survey_chapter_packed'), directory, catalog, digest], { encoding: 'utf8' });
  return { directory, release, route, packed, catalog, portable };
}

test('packed chapter survey matches equivalent portable playback', async t => {
  const { packed, catalog, portable } = await surveyFixture(t);
  const fromPortable = spawnSync(process.execPath, [survey('survey_chapter_scenes'), portable, catalog], { encoding: 'utf8' });
  const fromPack = packed();
  assert.equal(fromPortable.status, 0, fromPortable.stderr);
  assert.equal(fromPack.status, 0, fromPack.stderr);
  assert.equal(fromPack.stdout, fromPortable.stdout);
  assert.deepEqual(JSON.parse(fromPack.stdout).worked[0].chapters[0].parts, { Fixture: 1 });
});

test('packed chapter survey rejects wrong pins, missing routes and tampered bytes', async t => {
  const { directory, release, route, packed } = await surveyFixture(t);
  const rejects = (result, message) => {
    assert.equal(result.status, 1, result.stdout);
    assert.match(result.stderr, message);
  };
  rejects(packed('0'.repeat(64)), /manifest differs from its pin/);
  const missing = await surveyFixture(t, { missing: true });
  rejects(missing.packed(), /Missing packed scene route/);
  const missingDependency = await surveyFixture(t, { moduleImport: './missing.js' });
  rejects(missingDependency.packed(), /Missing packed scene route: .*cases\/demo\/missing\.js/);
  const slice = memberSlice(release, release.routes[player + 'worked/' + route]);
  const file = packFile(directory, slice.sha256);
  const raw = await readFile(file);
  raw[slice.offset] ^= 1;
  await writeFile(file, raw);
  rejects(packed(), /Packed scene bytes differ/);
});

test('packed chapter survey refuses nonrelative and out-of-player module imports', async t => {
  for (const [moduleImport, message] of [
    ['node:path', /Expected a relative packed scene module/],
    ['../../../outside.js', /Packed scene module escaped the player/],
  ]) {
    const fixture = await surveyFixture(t, { moduleImport });
    const result = fixture.packed();
    assert.equal(result.status, 1, result.stdout);
    assert.match(result.stderr, message);
  }
});

test('a frame edit changes one owning pack and preserves the previous release', async t => {
  const index = Buffer.from('<p>Offline sweep</p>');
  const frames = [[frameUrl(0), Buffer.from('alpha')], [frameUrl(1), Buffer.from('bravo')]];
  const files = [...frames, [player + 'index.html', index], [player + 'worked/index.html', index]];
  const before = await build(t, files);
  const same = await build(t, [...files].reverse());
  assert.deepEqual(same.release, before.release);
  const after = await build(t, [[frameUrl(0), Buffer.from('gamma')], ...files.slice(1)]);
  const old = memberSlice(before.release, before.release.routes[frameUrl(0)]);
  const fresh = memberSlice(after.release, after.release.routes[frameUrl(0)]);
  assert.deepEqual(Object.keys(before.release.packs).filter(key => !after.release.packs[key]), [old.sha256]);
  assert.deepEqual(Object.keys(after.release.packs).filter(key => !before.release.packs[key]), [fresh.sha256]);
  assert.equal((await readFile(packFile(before.directory, old.sha256))).toString(), 'alphabravo');
  assert.equal((await readFile(packFile(after.directory, fresh.sha256))).toString(), 'gammabravo');
  assert.equal(fresh.bytes, 10);
  assert.deepEqual(before.release.routes[player], before.release.routes[player + 'worked/']);
});

test('shared cache reuses exact packs without sharing mutable files between builds', async t => {
  const cache = await mkdtemp(join(await realpath(tmpdir()), 'gallery-pack-cache-'));
  t.after(() => rm(cache, { recursive: true, force: true }));
  const url = frameUrl(0);
  const original = Buffer.from('two independent pack members');
  const files = [[url, original], [frameUrl(1), Buffer.from('sibling')]];
  const [first, second] = await Promise.all([build(t, files, { cache }), build(t, files, { cache })]);
  const warm = await build(t, files, { cache });
  const cold = await build(t, files);
  assert.deepEqual(first.release, second.release);
  assert.deepEqual(warm.release, cold.release);
  const digest = warm.release.members[warm.release.routes[url].sha256].pack;
  const cached = join(cache, digest + '.pack');
  const file = packFile(warm.directory, digest);
  assert.notEqual((await stat(file)).ino, (await stat(cached)).ino);
  await writeFile(file, 'negative test changed a build');
  assert.deepEqual(await readFile(cached), await readFile(packFile(first.directory, digest)));
  await writeFile(cached, 'corrupt cache');
  const repaired = await build(t, files, { cache });
  assert.deepEqual(repaired.release, cold.release);
  assert.deepEqual(await readFile(cached), await readFile(packFile(cold.directory, digest)));
});

test('an overflowing frame-number window cannot shift later windows', async t => {
  const frame = (number, bytes) => [frameUrl(number), Buffer.alloc(bytes, number + 1)];
  const files = [
    frame(0, PACK_LIMIT / 2), frame(20, PACK_LIMIT / 2), frame(32, 4), frame(64, 6),
    frame(96, PACK_LIMIT + 1),
  ];
  const before = (await build(t, files)).release;
  const after = (await build(t, [frame(0, PACK_LIMIT / 2 + 1), ...files.slice(1)])).release;
  const at = (release, n) => memberSlice(release, release.routes[frameUrl(n)]);
  for (const n of [32, 64, 96]) assert.deepEqual(at(before, n), at(after, n));
  assert.equal(at(before, 0).bytes, PACK_LIMIT);
  assert.notEqual(at(before, 0).sha256, at(after, 0).sha256);
  assert.notEqual(at(after, 0).sha256, at(after, 20).sha256);
  assert.equal(at(after, 96).sha256, before.routes[frameUrl(96)].sha256);
});

test('route hazards, unresolved bytes and mixed access declarations prevent sealing', async t => {
  const bytes = Buffer.from('fixture');
  const url = frameUrl(0);
  const file = declaration(bytes, 'fixture.webp');
  await assert.rejects(build(t, [[player + '%2e%2e/escape', bytes]]), /Unsafe Gallery route/);
  await assert.rejects(build(t, [], { playerFiles: { [url]: file } }), /Unresolved public Gallery members/);
  await assert.rejects(build(t, [[url, bytes]], {
    release: { resources: [{ ...file, url: '/private.webp', localOnly: true }], studies: {} },
  }), /Conflicting public and local-only/);
  const { release } = await build(t, [[url, bytes]]);
  release.members[file.sha256].offset = 1;
  assert.throws(() => checkManifest(release), /Invalid member slice/);
});

test('a sub-8 MiB geometry edit leaves unrelated geometry packs unchanged', async t => {
  const modelURL = bytes => '/assets/' + sha256(bytes) + '/independent-r01.glb';
  const other = player + 'geometry/another-model-r03.glb';
  const alias = player + 'worked/pathology/meshes/independent-r01.mesh';
  const sweep = player + 'geometry/sweep.mesh';
  const raw = Buffer.alloc(6 * 1024 * 1024, 1);
  const another = Buffer.alloc(5 * 1024 * 1024, 2);
  const sweepMeta = player + 'sweeps/fixed/sweep.js';
  const stable = [[other, another], [sweep, Buffer.from('sweep geometry'), 'player/sweeps/fixed'],
    [sweepMeta, Buffer.from('sweep data')]];
  const before = (await build(t, [[modelURL(raw), raw], [alias, raw], ...stable])).release;
  const changed = Buffer.from(raw);
  changed[100] = 3;
  const after = (await build(t, [[modelURL(changed), changed], [alias, changed], ...stable])).release;
  const newKeys = Object.keys(after.packs).filter(key => !before.packs[key]);
  assert.deepEqual(newKeys, [sha256(changed)]);
  assert.deepEqual(after.packs[newKeys[0]], { bytes: changed.length });
  assert.deepEqual(memberSlice(before, before.routes[other]), memberSlice(after, after.routes[other]));
  assert.deepEqual(memberSlice(after, after.routes[modelURL(changed)]), memberSlice(after, after.routes[alias]));
  assert.equal(memberSlice(after, after.routes[sweep]).sha256, memberSlice(after, after.routes[sweepMeta]).sha256);
});

test('preview reuses verified packs and invalidates its cache after same-length corruption and restore', async t => {
  const { packedPreview } = await import('./packed_gallery_preview.mjs');
  const { verifyPack } = await import('../../../transport/tools/gallery_release_files.mjs');
  const url = frameUrl(0);
  const raw = Buffer.from('0123456789');
  const sibling = Buffer.from('abcdefghij');
  const { directory, release } = await build(t, [[url, raw], [frameUrl(1), sibling]]);
  const digest = release.members[release.routes[url].sha256].pack;
  const file = packFile(directory, digest);
  const original = Buffer.concat([raw, sibling]);
  release.recovery.html = { sha256: digest, bytes: original.length };
  await writeFile(join(directory, 'manifest.json'), JSON.stringify(release));
  let verifications = 0;
  const preview = await packedPreview(directory, (...args) => {
    verifications += 1;
    return verifyPack(...args);
  });
  async function request() {
    const response = await preview.serve(new Request('http://127.0.0.1' + url,
      { headers: { Range: 'bytes=3-5' } }), { BUCKET: preview.bucket });
    return [response.status, await response.text()];
  }
  assert.deepEqual(await request(), [206, '345']);
  assert.deepEqual(await request(), [206, '345']);
  assert.equal(verifications, 1);
  await writeFile(file, Buffer.concat([raw, Buffer.from('012corrupt')]));
  assert.equal((await request())[0], 503);
  assert.equal(verifications, 2);
  await writeFile(file, original);
  assert.deepEqual(await request(), [206, '345']);
  assert.deepEqual(await request(), [206, '345']);
  assert.equal(verifications, 3);
});

test('an interrupted local restore can resume without replacing the previously verified pack', async t => {
  const files = [[player + 'index.html', Buffer.from('<p>fixture</p>')],
    [frameUrl(0), Buffer.from('fixture frame')]];
  const { directory, release } = await build(t, files);
  const html = release.routes[player];
  release.recovery.html = { sha256: html.sha256, bytes: html.bytes };
  const manifest = Buffer.from(JSON.stringify(release));
  await writeFile(join(directory, 'manifest.json'), manifest);
  const [first, last] = Object.keys(release.packs);
  const backupPack = packFile(directory, last);
  await rename(backupPack, backupPack + '.missing');
  const target = join(directory, 'restored');
  const cli = fileURLToPath(new URL('../../../transport/tools/gallery_release.mjs', import.meta.url));
  const restore = () => spawnSync(process.execPath, [cli, 'restore', target,
    '--manifest-sha256', sha256(manifest), '--from', directory], { encoding: 'utf8' });
  assert.equal(restore().status, 1);
  await assert.rejects(stat(join(target, 'manifest.json')), { code: 'ENOENT' });
  const existing = await stat(packFile(target, first));
  await rename(backupPack + '.missing', backupPack);
  const completed = restore();
  assert.equal(completed.status, 0, completed.stderr);
  assert.equal((await stat(packFile(target, first))).ino, existing.ino);
  assert.deepEqual(await readFile(join(target, 'manifest.json')), manifest);
});
