// Recover exact historical PNGs from a verified Gallery release for offline assembly.
import { link, mkdir, mkdtemp, realpath, rm } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { assetRoute, HASH } from '../app/src/content/shared/asset-index.mjs';
import {
  checkManifest, clonePack, openRegular, packFile, readJson, sha256, verifyPack,
} from '../../../transport/tools/gallery_release_files.mjs';

const SITE = dirname(dirname(fileURLToPath(import.meta.url)));
const REPO = resolve(SITE, '../..');

export async function restoreDisplayMasters(release, digest, { repo = REPO } = {}) {
  if (!HASH.test(digest)) throw Error('Use the exact Gallery release manifest SHA-256.');
  release = await realpath(release);
  const manifestHandle = await openRegular(join(release, 'manifest.json'));
  const raw = await manifestHandle.readFile().finally(() => manifestHandle.close());
  if (sha256(raw) !== digest) throw Error('Gallery release manifest SHA-256 differs.');
  const manifest = JSON.parse(raw);
  checkManifest(manifest);

  const site = join(repo, 'sites/anatomy-gallery');
  const { derivatives } = await readJson(join(repo, 'sources/display-derivatives.json'));
  const { assets } = await readJson(join(site, 'app/src/content/assets/delivery-index.json'));
  const bySource = new Map();
  for (const asset of assets) {
    for (const source of asset.paths ?? (asset.path ? [asset.path] : [])) bySource.set(source, asset);
  }
  const wanted = derivatives.filter(({ outputTracked }) => outputTracked === true).map(({ source }) => {
    const asset = bySource.get(source.path);
    if (!asset || asset.mediaType !== 'image/png' || asset.sha256 !== source.sha256 || asset.bytes !== source.bytes) {
      throw Error('Original PNG differs from its Gallery delivery: ' + source.path);
    }
    const route = manifest.routes[assetRoute(asset)];
    const member = manifest.members[asset.sha256];
    if (!route?.indexed || route.sha256 !== asset.sha256 || route.bytes !== asset.bytes
      || route.mediaType !== asset.mediaType || member?.pack !== asset.sha256 || member.offset !== 0) {
      throw Error('Exact original PNG is missing from the verified release: ' + source.path);
    }
    return source;
  });

  const cache = join(site, '.local/recovery/delivery');
  await mkdir(cache, { recursive: true });
  if (await realpath(cache) !== cache) throw Error('Linked Gallery recovery cache: ' + cache);
  const staging = await mkdtemp(join(cache, '.restore-'));
  try {
    for (const { sha256: hash, bytes } of new Map(wanted.map((source) => [source.sha256, source])).values()) {
      const destination = join(cache, hash);
      try {
        await verifyPack(destination, hash, { bytes });
        continue;
      } catch (error) {
        if (error.code !== 'ENOENT') throw error;
      }
      const source = packFile(release, hash);
      await verifyPack(source, hash, { bytes });
      const staged = join(staging, hash);
      await clonePack(source, staged);
      await verifyPack(staged, hash, { bytes });
      try {
        await link(staged, destination);
      } catch (error) {
        if (error.code !== 'EEXIST') throw error;
        await verifyPack(destination, hash, { bytes });
      }
    }
  } finally {
    await rm(staging, { recursive: true, force: true });
  }
  return wanted.length;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [release, digest] = process.argv.slice(2);
  if (process.argv.length !== 4) {
    console.error('Usage: node restore_display_masters.mjs VERIFIED_RELEASE MANIFEST_SHA256');
    process.exitCode = 2;
  } else {
    try {
      const count = await restoreDisplayMasters(release, digest);
      console.log(`Verified ${count} original PNGs in the Gallery delivery cache.`);
    } catch (error) {
      console.error(error.message);
      process.exitCode = 1;
    }
  }
}
