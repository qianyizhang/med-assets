import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, readFile, realpath, rename, rm, stat, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import test from 'node:test';
import { sealRelease } from './pack_gallery.mjs';
import { createPayloadReader } from './gallery_payloads.mjs';
import { sha256, checkManifest, packFile } from '../../../transport/tools/gallery_release_files.mjs';
import { memberSlice } from '../app/src/content/shared/packed-release.mjs';

const declaration = (bytes, name) => ({ sha256: sha256(bytes), bytes: bytes.length,
  name, mediaType: name.endsWith('.webp') ? 'image/webp'
    : name.endsWith('.glb') ? 'model/gltf-binary' : 'text/html', inline: true });
const player = '/fixtures/';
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
  const resources = [];
  for (const [url, bytes, packOwner] of files) {
    const claim = { ...declaration(bytes, url.split('/').at(-1)), packOwner };
    raw.set(claim.sha256, bytes);
    resources.push({ ...claim, url });
  }
  const release = await sealRelease(directory, {
    publicIndex: { assets: [] }, release: { resources, studies: {} }, recovery: {},
    ...overrides,
  }, ({ sha256 }) => raw.get(sha256));
  return { directory, release };
}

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

test('route hazards, unresolved bytes and mixed access declarations prevent sealing', async t => {
  const bytes = Buffer.from('fixture');
  const url = frameUrl(0);
  const file = declaration(bytes, 'fixture.webp');
  await assert.rejects(build(t, [[player + '%2e%2e/escape', bytes]]), /Unsafe Gallery route/);
  await assert.rejects(build(t, [], { release: {resources:[{ ...file, url }], studies:{}} }), /Unresolved public Gallery members/);
  await assert.rejects(build(t, [[url, bytes]], {
    release: { resources: [{ ...file, url }, { ...file, url: '/private.webp', localOnly: true }], studies: {} },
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
    [sweepMeta, Buffer.from('sweep data'), 'player/sweeps/fixed']];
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
  const html = release.routes[player + 'index.html'];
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

test('Guides recovery binds the SDK inventory, original pack bodies and exact paths', async t => {
  const root = await mkdtemp(join(await realpath(tmpdir()), 'gallery-guides-'));
  t.after(() => rm(root, {recursive:true,force:true}));
  const {guidesPackage} = await import('./guides.mjs');
  await writeFile(join(root, 'release.json'), '{"version":1}');
  await assert.rejects(guidesPackage(root, 'a'.repeat(64)), /Private rehearsal/);
  const page = Buffer.from('entry'), pack = Buffer.from('SDK pack');
  const inventory = Buffer.from(JSON.stringify({'index.html':sha256(page), 'packs/example.bin':sha256(pack)}));
  const input = new Map([['index.html',page],['packs/example.bin',pack],['inventory.json',inventory]]);
  const resources = Array.from(input, ([name, raw]) => ({ ...declaration(raw, name.split('/').at(-1)),
    url:'/guides/' + name, packOwner:'independent' }));
  const recovery = {guides:{inventorySha256:sha256(inventory),files:input.size}};
  const result = await sealRelease(root, {publicIndex:{assets:[]},release:{resources},recovery},
    entry => input.get(entry.url.slice('/guides/'.length)));
  assert.deepEqual(await readFile(packFile(root,sha256(pack))),pack);
  const routes = result.routes;
  routes['/guides/other.bin'] = routes['/guides/packs/example.bin'];
  delete routes['/guides/packs/example.bin'];
  assert.throws(() => checkManifest(result), /differ from the original inventory/);
});
