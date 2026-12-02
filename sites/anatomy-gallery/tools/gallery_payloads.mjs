// Resolve exact source bytes for assembly, local-only media and frozen rehearsals.
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { readFile, realpath } from 'node:fs/promises';
import { gunzipSync } from 'node:zlib';
import path from 'node:path';
import { readRetainedProjection } from '../../../reviews/trachea/2026-10-29-open-airway-r06/restore-projections.mjs';

export const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');

export async function createPayloadReader(repo, previewSnapshotSha256, checkoutPaths = {}) {
  async function repoFile(relative) {
    if (/[\\:\x00-\x1f\x7f]/u.test(relative) || relative.split('/').some(part => ['', '.', '..'].includes(part))) {
      throw Error('Unsafe Gallery source path: ' + relative);
    }
    try {
      const expected = path.join(repo, relative);
      if (!expected.startsWith(repo + path.sep) || await realpath(expected) !== expected) return null;
      return await readFile(expected);
    } catch (error) {
      if (['ENOENT', 'EACCES', 'EPERM', 'EISDIR'].includes(error.code)) return null;
      throw error;
    }
  }

  const previews = new Map();
  let seed = {};
  if (previewSnapshotSha256) {
    const expected = previewSnapshotSha256;
    if (!/^[a-f0-9]{64}$/u.test(expected)) throw Error('Invalid preview snapshot identity.');
    const raw = await repoFile('sites/anatomy-gallery/.local/recovery/previews/snapshot.' + expected + '.json');
    if (raw) {
      if (sha256(raw) !== expected) throw Error('Original preview seed identity differs.');
      seed = JSON.parse(raw);
    }
  }
  for (const p of Object.values(seed.previewGallery ?? {})) {
    for (const image of [p.thumb, p.image]) {
      if (image?.startsWith('data:image/webp;base64,')) {
        const bytes = Buffer.from(image.split(',')[1], 'base64');
        previews.set(sha256(bytes), bytes);
      }
    }
  }

  async function trackedPayload(asset) {
    for (const p of [...(asset.paths ?? [asset.path]), ...(asset.historicalPaths ?? [])]) {
      if (!p) continue;
      const relative = Object.hasOwn(checkoutPaths, p) ? checkoutPaths[p] : p;
      const bytes = await repoFile(relative);
      if (bytes?.length === asset.bytes && sha256(bytes) === asset.sha256) return bytes;
      const projection = await readRetainedProjection(p, asset);
      if (projection) return projection;
      if (/^heart\/Cardiac_Atlas\/exports\/anatomy_(meshes|details)\.json$/u.test(p)) {
        const packed = await repoFile(p + '.gz');
        if (packed) {
          const original = gunzipSync(packed, { maxOutputLength: asset.bytes });
          if (original.length === asset.bytes && sha256(original) === asset.sha256) return original;
        }
      }
    }
    // Published indexes can name an older copy of a shared repository font.
    if (asset.mediaType === 'font/ttf' && /^DejaVuSans(?:-Bold)?\.ttf$/u.test(asset.name)) {
      const font = await repoFile('sources/fonts/dejavu/' + asset.name);
      if (font?.length === asset.bytes && sha256(font) === asset.sha256) return font;
    }
    return null;
  }

  // A retained public address may outlive the working-tree path of its LFS payload.
  let lfsDirectory;
  async function publishedLfsBytes(asset) {
    if (!/^[a-f0-9]{64}$/u.test(asset.sha256)) return null;
    if (lfsDirectory === undefined) {
      try {
        const env = execFileSync('git', ['lfs', 'env'], { cwd: repo, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
        lfsDirectory = /^LocalMediaDir=(.+)$/mu.exec(env)?.[1] || null;
      } catch { lfsDirectory = null; }
    }
    if (!lfsDirectory) return null;
    const hash = asset.sha256;
    const file = path.join(lfsDirectory, hash.slice(0, 2), hash.slice(2, 4), hash);
    try {
      if (await realpath(file) !== file) return null;
      const bytes = await readFile(file);
      return bytes.length === asset.bytes && sha256(bytes) === hash ? bytes : null;
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      return null;
    }
  }

  return async (entries, { allowLfs = false, allowCache = allowLfs } = {}) => {
    const first = entries[0];
    if ((allowCache || first.deliveryOnly === true) && /^[a-f0-9]{64}$/u.test(first.sha256)) {
      const bytes = await repoFile('sites/anatomy-gallery/.local/recovery/delivery/' + first.sha256);
      if (bytes?.length === first.bytes && sha256(bytes) === first.sha256) return bytes;
    }
    const image = previews.get(first.sha256);
    if (image?.length === first.bytes) return image;
    for (const entry of entries) {
      const bytes = await trackedPayload(entry);
      if (bytes) return bytes;
    }
    return allowLfs ? publishedLfsBytes(first) : null;
  };
}
