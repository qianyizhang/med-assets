// Verify, restore or inventory an immutable Gallery release.
import { createWriteStream } from 'node:fs';
import { copyFile, link, lstat, mkdir, mkdtemp, open, realpath, rename, rm } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { Readable, Transform } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { parseArgs } from 'node:util';
import { HASH } from '../../sites/anatomy-gallery/app/src/content/shared/asset-index.mjs';
import { packKey } from '../../sites/anatomy-gallery/app/src/content/shared/packed-release.mjs';
import { checkManifest, clonePack, openRegular, packFile, sha256, verifyPack } from './gallery_release_files.mjs';

const ENDPOINT = 'https://r2-object-library.landy123007.chatgpt.site/download';
const PREFIX = 'library/med-assets/gallery';
const archiveManifestKey = digest => PREFIX + '/manifests/' + digest + '.json';
const archivePackKey = digest => PREFIX + '/packs/' + packKey(digest);
const MAX_MANIFEST = 16 * 1024 * 1024;
const usage = `Usage:
  node transport/tools/gallery_release.mjs verify RELEASE --manifest-sha256 SHA256
  node transport/tools/gallery_release.mjs inventory RELEASE --manifest-sha256 SHA256
  node transport/tools/gallery_release.mjs stage-plan RELEASE --manifest-sha256 SHA256
  node transport/tools/gallery_release.mjs restore RELEASE --manifest-sha256 SHA256 [--from VERIFIED_RELEASE]`;

async function ensureDirectory(directory) {
  await mkdir(directory, { recursive: true });
  if (await realpath(directory) !== directory) throw Error('Linked release directory: ' + directory);
}

async function download(key, output, limit) {
  const url = new URL(ENDPOINT);
  url.searchParams.set('key', key);
  const response = await fetch(url, { redirect: 'error', signal: AbortSignal.timeout(180_000),
    headers: { 'Accept-Encoding': 'identity' } });
  if (!response.ok || !response.body || ![null, 'identity'].includes(response.headers.get('content-encoding'))) {
    throw Error('Object Library download failed for ' + key + ' (HTTP ' + response.status + ')');
  }
  let count = 0;
  await pipeline(Readable.fromWeb(response.body), new Transform({
    transform(chunk, encoding, done) {
      count += chunk.length;
      if (count > limit) done(Error('Download exceeds its pinned bound: ' + key));
      else done(null, chunk);
    },
  }), createWriteStream(output, { flags: 'wx' }));
}

async function readPinned(file, digest) {
  const handle = await openRegular(file);
  try {
    if ((await handle.stat()).size > MAX_MANIFEST) throw Error('Gallery release manifest exceeds its size bound.');
    const raw = await handle.readFile();
    if (sha256(raw) !== digest) throw Error('Release manifest differs from --manifest-sha256.');
    const release = JSON.parse(raw);
    const slices = checkManifest(release);
    if (!release.recovery.html) throw Error('Restore a complete release with built HTML.');
    return { release, slices };
  } finally {
    await handle.close();
  }
}

async function syncFile(file) {
  const handle = await open(file, 'r+');
  try { await handle.sync(); } finally { await handle.close(); }
}

async function exists(file) {
  try { await lstat(file); return true; }
  catch (error) {
    if (error.code === 'ENOENT') return false;
    throw error;
  }
}

async function copyWholePack(source, target, bytes) {
  const handle = await openRegular(source);
  try {
    if ((await handle.stat()).size !== bytes) throw Error('Source pack size differs: ' + source);
    await clonePack(source, target);
    // Keep the permissions of the previous fresh byte copy, including for a read-only backup.
    const copy = await openRegular(target);
    try { await copy.chmod(0o666 & ~process.umask()); } finally { await copy.close(); }
  } finally {
    await handle.close();
  }
}

async function restore(directory, digest, source) {
  await ensureDirectory(directory);
  const target = join(directory, 'manifest.json');
  const scratch = await mkdtemp(join(directory, '.restore-'));
  try {
    const hasManifest = await exists(target);
    const pinned = hasManifest ? target : join(scratch, 'manifest.json');
    if (!hasManifest) {
      if (source) await copyFile(join(source, 'manifest.json'), pinned);
      else await download(archiveManifestKey(digest), pinned, MAX_MANIFEST);
    }
    const { release, slices } = await readPinned(pinned, digest);
    await ensureDirectory(dirname(packFile(directory, digest)));
    for (const [hash, pack] of Object.entries(release.packs)) {
      const file = packFile(directory, hash);
      try {
        await verifyPack(file, hash, pack, slices.get(hash));
        continue;
      } catch {
        // A corrupt regular file may be replaced only with the same verified content identity.
        if (await exists(file)) {
          const handle = await openRegular(file);
          await handle.close();
        }
      }
      const staged = join(scratch, hash);
      if (source) {
        await copyWholePack(packFile(source, hash), staged, pack.bytes);
      } else await download(archivePackKey(hash), staged, pack.bytes);
      await verifyPack(staged, hash, pack, slices.get(hash));
      await syncFile(staged);
      await rename(staged, file);
    }
    if (!hasManifest) {
      await syncFile(pinned);
      // An interrupted restore retains completed packs and can resume with the same pin.
      try { await link(pinned, target); }
      catch (error) {
        if (error.code !== 'EEXIST') throw error;
        await readPinned(target, digest);
      }
    }
  } finally {
    await rm(scratch, { recursive: true, force: true });
  }
}

function inventory(release, digest, slices) {
  const backup = Object.entries(release.packs).map(([sha256, pack]) => ({
    key: archivePackKey(sha256), source: 'packs/' + packKey(sha256), sha256, ...pack,
  }));
  return {
    version: 1, manifestSha256: digest, routes: Object.keys(release.routes).length,
    publicMembers: Object.keys(release.members).length,
    memberBytes: Object.values(release.members).reduce((sum, member) => sum + member.bytes, 0),
    deployment: [...slices.keys()].sort().map(sha256 => ({
      key: packKey(sha256), source: 'packs/' + packKey(sha256), sha256,
      bytes: release.packs[sha256].bytes, customMetadata: { sha256 },
    })),
    backup: [
      { key: archiveManifestKey(digest), source: 'manifest.json', sha256: digest },
      ...backup,
    ],
  };
}

async function main() {
  const { positionals: [command, target, ...extra], values } = parseArgs({
    allowPositionals: true,
    options: { 'manifest-sha256': { type: 'string' }, from: { type: 'string' } },
  });
  const digest = values['manifest-sha256'];
  if (!['verify', 'inventory', 'stage-plan', 'restore'].includes(command) || !target || extra.length
    || !HASH.test(digest ?? '') || (values.from && command !== 'restore')) throw Error(usage);
  const directory = resolve(target);
  if (command === 'restore') {
    await restore(directory, digest, values.from && await realpath(values.from));
  } else {
    const manifest = join(directory, 'manifest.json');
    const { release, slices } = await readPinned(manifest, digest);
    for (const [hash, pack] of Object.entries(release.packs)) {
      await verifyPack(packFile(directory, hash), hash, pack, slices.get(hash));
    }
    const plan = inventory(release, digest, slices);
    if (command === 'inventory') {
      plan.backup[0].bytes = (await lstat(manifest)).size;
      console.log(JSON.stringify(plan, null, 2));
      return;
    }
    if (command === 'stage-plan') {
      const transfer = plan.deployment.map(({ source, customMetadata, ...pack }) => ({
        ...pack, mediaType: 'application/octet-stream', allowWrite: true, file: join(directory, source),
      }));
      const targets = Object.fromEntries(transfer.map(pack => [pack.key, [pack.bytes, pack.allowWrite]]));
      console.log(JSON.stringify({ manifestSha256: digest, transfer, targets }, null, 2));
      return;
    }
  }
  console.log(command + ' complete for Gallery release ' + digest);
}

await main().catch(error => { console.error(error.message); process.exitCode = 1; });
