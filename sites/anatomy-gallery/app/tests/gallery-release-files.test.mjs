import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmod, mkdtemp, readFile, realpath, rename, rm, stat, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { sealRelease } from '../../tools/pack_gallery.mjs';
import { clonePack, packFile, sha256 } from '../../../../transport/tools/gallery_release_files.mjs';

test('restore and export keep cloned files independent and reject linked packs', async t => {
  const directory = await mkdtemp(join(await realpath(tmpdir()), 'gallery-release-files-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const player = '/ultrasound-player/';
  const html = Buffer.from('<p>fixture</p>');
  const files = [[player + 'index.html', html, 'independent'],
    [player + 'a.txt', Buffer.from('first slice'), 'fixture'],
    [player + 'b.txt', Buffer.from('second slice'), 'fixture']];
  const inputs = new Map();
  const playerFiles = Object.fromEntries(files.map(([url, raw, packOwner]) => {
    const digest = sha256(raw);
    inputs.set(digest, raw);
    return [url, { name: url.split('/').at(-1), sha256: digest, bytes: raw.length,
      mediaType: 'text/html', inline: true, packOwner }];
  }));
  const release = await sealRelease(directory, {
    publicIndex: { assets: [] }, release: { resources: [], studies: {} }, playerFiles, recovery: {},
  }, claim => inputs.get(claim.sha256));
  const hash = sha256(html);
  const pack = packFile(directory, hash);
  release.recovery.html = { sha256: hash, bytes: html.length };
  const manifest = Buffer.from(JSON.stringify(release));
  await writeFile(join(directory, 'manifest.json'), manifest);
  await chmod(pack, 0o444);
  const cli = fileURLToPath(new URL('../../../../transport/tools/gallery_release.mjs', import.meta.url));
  const run = (...args) => spawnSync(process.execPath,
    [cli, ...args, '--manifest-sha256', sha256(manifest)], { encoding: 'utf8' });

  const output = join(directory, 'exported');
  const exported = run('export', directory, '--output', output);
  assert.equal(exported.status, 0, exported.stderr);
  for (const [url, raw] of files) assert.deepEqual(await readFile(join(output, url)), raw);
  await writeFile(join(output, player, 'index.html'), 'modified export');

  const target = join(directory, 'restored');
  const restored = run('restore', target, '--from', directory);
  assert.equal(restored.status, 0, restored.stderr);
  await writeFile(packFile(target, hash), 'modified restore');
  assert.deepEqual(await readFile(pack), html);

  await rename(pack, pack + '.original');
  await symlink(pack + '.original', pack);
  const linked = run('restore', join(directory, 'linked'), '--from', directory);
  assert.equal(linked.status, 1);
  assert.match(linked.stderr, /Linked release file/);
  await assert.rejects(stat(join(directory, 'linked/manifest.json')), { code: 'ENOENT' });
});

test('clonePack falls back to an exclusive copy when macOS cp -c fails across volumes', async t => {
  const directory = await mkdtemp(join(await realpath(tmpdir()), 'gallery-clone-fallback-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const source = join(directory, 'source.pack');
  const target = join(directory, 'target.pack');
  const payload = Buffer.from('pack payload bytes');
  await writeFile(source, payload);
  await clonePack(source, target, {
    clone: async (_cmd, args) => {
      await writeFile(args[2], 'partial');
      const error = new Error('Cross-device link');
      error.code = 'EXDEV';
      throw error;
    },
  });
  assert.deepEqual(await readFile(target), payload);
  await writeFile(target, 'mutated');
  assert.deepEqual(await readFile(source), payload);
});
