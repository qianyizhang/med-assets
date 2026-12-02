import { Readable } from 'node:stream';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { createGalleryDelivery } from '../app/src/content/shared/release-delivery.js';
import { packKey } from '../app/src/content/shared/packed-release.mjs';
import { checkManifest, openRegular, packFile, sha256, verifyPack } from '../../../transport/tools/gallery_release_files.mjs';

const quoted = value => "'" + value.replaceAll("'", "'\\''") + "'";
// A changed inode or file timestamp invalidates the verification cache.
const stamp = stat => [stat.dev, stat.ino, stat.size, stat.mtimeNs, stat.ctimeNs].join(':');

export async function packedPreview(directory, verify = verifyPack, expectedDigest) {
  const raw = await readFile(join(directory, 'manifest.json'));
  const manifestSha256 = sha256(raw);
  if (expectedDigest && manifestSha256 !== expectedDigest) {
    throw Error('Gallery preview manifest differs from its pinned SHA-256.');
  }
  const release = JSON.parse(raw);
  const slices = checkManifest(release);
  if (!release.recovery.html) throw Error('The selected Gallery release has no built HTML.');
  const restore = 'node transport/tools/gallery_release.mjs restore ' + quoted(directory)
    + ' --manifest-sha256 ' + manifestSha256;
  const verified = new Map();

  async function checked(key) {
    const digest = key.split('/').at(-1);
    const pack = Object.hasOwn(release.packs, digest) && release.packs[digest];
    if (!pack || key !== packKey(digest)) return null;
    const file = packFile(directory, digest);
    let handle;
    try {
      handle = await openRegular(file);
      const stat = await handle.stat({ bigint: true });
      if (stat.size !== BigInt(pack.bytes)) throw Error('size differs');
      const current = stamp(stat);
      let cached = verified.get(digest);
      if (cached?.stamp !== current) {
        const pending = verify(file, digest, pack, slices.get(digest)).then(async () => {
          if (stamp(await fileStamp(file)) !== current) throw Error('file changed during verification');
        });
        cached = { stamp: current, pending };
        verified.set(digest, cached);
      }
      try {
        await cached.pending;
      } catch (error) {
        if (verified.get(digest) === cached) verified.delete(digest);
        throw error;
      }
      if (stamp(await handle.stat({ bigint: true })) !== current) throw Error('file changed during verification');
      return { handle, size: pack.bytes, customMetadata: { sha256: digest } };
    } catch (error) {
      await handle?.close();
      console.error('Gallery pack ' + digest + ' unavailable (' + error.message + '). Restore with ' + restore);
      return null;
    }
  }

  async function fileStamp(file) {
    const handle = await openRegular(file);
    try { return await handle.stat({ bigint: true }); } finally { await handle.close(); }
  }

  const bucket = {
    async head(key) {
      const object = await checked(key);
      if (!object) return null;
      const { handle, ...metadata } = object;
      await handle.close();
      return metadata;
    },
    async get(key, { range } = {}) {
      const object = await checked(key);
      if (!object) return null;
      const { handle, ...metadata } = object;
      const { offset, length } = range ?? { offset: 0, length: metadata.size };
      const stream = handle.createReadStream({ start: offset, end: offset + length - 1 });
      return { ...metadata, range, body: Readable.toWeb(stream) };
    },
  };
  async function home(request) {
    const key = packKey(release.recovery.html.sha256);
    const html = request.method === 'GET' ? await bucket.get(key) : await bucket.head(key);
    return new Response(html?.body ?? null, { status: html ? 200 : 503,
      headers: { 'content-type': 'text/html; charset=utf-8' } });
  }
  const serve = createGalleryDelivery(release.publicIndex, async () => false, release, undefined, release);
  return { bucket, home, serve };
}
