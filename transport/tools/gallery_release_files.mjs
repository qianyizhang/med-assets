import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import { constants } from 'node:fs';
import { copyFile, open, realpath, readFile, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { promisify } from 'node:util';
import { HASH, assetsByRoute } from '../../sites/anatomy-gallery/app/src/content/shared/asset-index.mjs';
import { memberSlice, packKey } from '../../sites/anatomy-gallery/app/src/content/shared/packed-release.mjs';

export const readJson = async file => JSON.parse(await readFile(file, 'utf8'));
export const packFile = (directory, digest) => join(directory, 'packs', packKey(digest));
export const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');

const run = promisify(execFile);

export async function clonePack(source, target, { clone = run } = {}) {
  // Callers use a fresh path in a private staging directory. On macOS request an APFS
  // clone explicitly, falling back to an exclusive file copy across volumes or mounts.
  if (process.platform === 'darwin') {
    try {
      await clone('/bin/cp', ['-c', source, target]);
      return;
    } catch {
      await rm(target, { force: true });
    }
  }
  await copyFile(source, target, constants.COPYFILE_FICLONE | constants.COPYFILE_EXCL);
}

export function routeParts(route) {
  if (typeof route !== 'string' || !route.startsWith('/') || /[\\?#]/u.test(route)
    || new URL(route, 'https://gallery.invalid').pathname !== route) throw Error('Unsafe Gallery route: ' + route);
  return route.slice(1).replace(/\/$/u, '').split('/').map(part => {
    const decoded = decodeURIComponent(part);
    if (!decoded || decoded === '.' || decoded === '..' || /[\\/:\x00-\x1f\x7f]/u.test(decoded)) {
      throw Error('Unsafe Gallery route: ' + route);
    }
    return decoded;
  });
}

export function checkManifest(manifest) {
  if (manifest.version !== 1) throw Error('Unsupported Gallery release manifest version.');
  if (manifest.changelog !== undefined && (typeof manifest.changelog !== 'string' || !manifest.changelog.trim())) {
    throw Error('Invalid Gallery changelog.');
  }
  const indexed = assetsByRoute(manifest.publicIndex);
  const used = new Set();
  for (const [url, asset] of Object.entries(manifest.routes)) {
    routeParts(url);
    if (!HASH.test(asset.sha256) || !Number.isSafeInteger(asset.bytes) || asset.bytes < 1
      || typeof asset.name !== 'string' || !asset.name || /[\x00-\x1f\x7f"/\\]/u.test(asset.name)
      || typeof asset.mediaType !== 'string' || !asset.mediaType || /[\x00-\x1f\x7f]/u.test(asset.mediaType)
      || asset.indexed !== (indexed.has(url) || undefined)) throw Error('Invalid release route: ' + url);
    if (asset.localOnly) {
      if (Object.hasOwn(manifest.members, asset.sha256)) throw Error('Local-only route has a public member: ' + url);
      continue;
    }
    if (!memberSlice(manifest, asset)) throw Error('Invalid member slice: ' + url);
    used.add(asset.sha256);
  }
  for (const [url, asset] of indexed) {
    const route = manifest.routes[url];
    const slice = route && memberSlice(manifest, route);
    if (!slice || route.sha256 !== asset.sha256 || route.bytes !== asset.bytes || route.mediaType !== asset.mediaType
      || slice.sha256 !== asset.sha256 || slice.bytes !== asset.bytes || slice.offset !== 0) {
      throw Error('Indexed asset is missing its one-member pack: ' + url);
    }
  }
  const slices = new Map();
  for (const [digest, member] of Object.entries(manifest.members)) {
    if (!used.has(digest)) throw Error('Unrouted Gallery member: ' + digest);
    if (!slices.has(member.pack)) slices.set(member.pack, []);
    slices.get(member.pack).push([digest, member]);
  }
  const guides = manifest.recovery.guides;
  if (guides) {
    const files = Object.entries(manifest.routes).filter(([url]) => url.startsWith('/guides/'));
    if (!HASH.test(guides.inventorySha256) || manifest.routes['/guides/inventory.json']?.sha256 !== guides.inventorySha256
        || !manifest.routes['/guides/index.html'] || files.length !== guides.files)
      throw Error('Incomplete Guides recovery mapping');
    const inventory = Object.fromEntries(files.filter(([url]) => url !== '/guides/inventory.json')
      .map(([url, asset]) => [url.slice('/guides/'.length), asset.sha256])
      .sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0));
    if (sha256(JSON.stringify(inventory)) !== guides.inventorySha256)
      throw Error('Guides routes differ from the original inventory');
    for (const [url, asset] of files) {
      const part = memberSlice(manifest, asset);
      if (!part || part.offset || part.sha256 !== asset.sha256 || part.bytes !== asset.bytes)
        throw Error('Expected a standalone Guides object: ' + url);
    }
  }
  const html = manifest.recovery.html;
  if (html && (!HASH.test(html.sha256) || html.bytes !== manifest.packs[html.sha256]?.bytes)) {
    throw Error('Gallery HTML recovery pack does not match.');
  }
  for (const [digest, pack] of Object.entries(manifest.packs)) {
    if (!HASH.test(digest) || !Number.isSafeInteger(pack.bytes) || pack.bytes < 1) throw Error('Invalid pack: ' + digest);
    const group = slices.get(digest);
    if (!group && digest === html?.sha256) continue;
    let end = 0;
    for (const [, member] of (group ?? []).sort(([, a], [, b]) => a.offset - b.offset)) {
      if (member.offset !== end) throw Error('Overlapping or non-contiguous slices: ' + digest);
      end += member.bytes;
    }
    if (end !== pack.bytes || (group.length === 1 && group[0][0] !== digest)) {
      throw Error('Pack does not contain its declared members: ' + digest);
    }
  }
  return slices;
}

export async function openRegular(file) {
  if (await realpath(file) !== file) throw Error('Linked release file: ' + file);
  const handle = await open(file, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
  try {
    if (!(await handle.stat()).isFile()) throw Error('Expected a regular file: ' + file);
    return handle;
  } catch (error) {
    await handle.close();
    throw error;
  }
}

export async function verifyPack(file, digest, pack, slices) {
  const handle = await openRegular(file);
  try {
    if ((await handle.stat()).size !== pack.bytes) throw Error('Pack size differs: ' + digest);
    const full = createHash('sha256');
    const ranges = slices ?? [[digest, { offset: 0, bytes: pack.bytes }]];
    const buffer = Buffer.allocUnsafe(Math.min(pack.bytes, 1024 * 1024));
    for (const [expected, range] of ranges) {
      const hash = createHash('sha256');
      let length = 0;
      while (length < range.bytes) {
        const { bytesRead } = await handle.read(buffer, 0,
          Math.min(buffer.length, range.bytes - length), range.offset + length);
        if (!bytesRead) break;
        const bytes = buffer.subarray(0, bytesRead);
        hash.update(bytes);
        full.update(bytes);
        length += bytesRead;
      }
      if (length !== range.bytes || hash.digest('hex') !== expected) {
        throw Error('Pack member size or checksum differs: ' + digest + ' / ' + expected);
      }
    }
    if (full.digest('hex') !== digest) throw Error('Pack checksum differs: ' + digest);
  } finally {
    await handle.close();
  }
}
