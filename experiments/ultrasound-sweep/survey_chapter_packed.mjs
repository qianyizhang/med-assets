// Run the pinned scene survey with manifest-verified assets in place of a portable export.
import { closeSync, constants, fstatSync, openSync, readFileSync, readSync, realpathSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { memberSlice } from '../../sites/anatomy-gallery/app/src/content/shared/packed-release.mjs';
import { checkManifest, packFile, sha256 } from '../../transport/tools/gallery_release_files.mjs';

function packedReader(player, manifestDigest, root) {
  const raw = readFileSync(join(player, 'manifest.json'));
  if (sha256(raw) !== manifestDigest) throw Error('Packed scene manifest differs from its pin');
  const release = JSON.parse(raw);
  checkManifest(release);
  return url => {
    if (!url.href.startsWith(root.href) || url.search || url.hash) {
      throw Error('Packed scene route is outside the worked player: ' + url);
    }
    const route = '/ultrasound-player/worked/' + url.href.slice(root.href.length);
    const claim = Object.hasOwn(release.routes, route) && release.routes[route];
    const slice = claim && !claim.localOnly && memberSlice(release, claim);
    if (!slice) throw Error('Missing packed scene route: ' + url);
    const file = packFile(player, slice.sha256);
    if (realpathSync(file) !== file) throw Error('Linked scene pack: ' + file);
    const fd = openSync(file, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
    try {
      if (!fstatSync(fd).isFile()) throw Error('Expected a regular scene pack: ' + file);
      const bytes = Buffer.alloc(claim.bytes);
      for (let offset = 0; offset < bytes.length;) {
        const count = readSync(fd, bytes, offset, bytes.length - offset, slice.offset + offset);
        if (!count) break;
        offset += count;
      }
      if (sha256(bytes) !== claim.sha256) throw Error('Packed scene bytes differ: ' + url);
      return bytes;
    } finally {
      closeSync(fd);
    }
  };
}

const [player, catalog, expectedDigest] = process.argv.slice(2);
if (!player || !catalog || !/^[a-f0-9]{64}$/u.test(expectedDigest ?? '')) {
  throw Error('Expected packed release, worked catalog and independent manifest SHA-256');
}
const packedDirectory = realpathSync(resolve(player));
const virtualPlayer = join(packedDirectory, '.survey-player');
const root = pathToFileURL(virtualPlayer + '/worked/');
const scenes = new URL('./survey_chapter_scenes.mjs', import.meta.url);
const readPacked = packedReader(packedDirectory, expectedDigest, root);

// Supply only the survey runner's file reader and its relative player modules. All other reads
// use Node's ordinary resolver. The virtual player paths are never created on disk.
const fsShim = 'gallery-survey:fs';
const readerKey = 'med-assets.packed-survey.readFileSync';
globalThis[Symbol.for(readerKey)] = (value, encoding) => {
  if (value instanceof URL && value.href.startsWith(root.href)) {
    const bytes = readPacked(value);
    return encoding ? bytes.toString(encoding) : bytes;
  }
  return readFileSync(value, encoding);
};

const hooks = registerHooks({
  resolve(specifier, context, nextResolve) {
    if (specifier === 'node:fs' && context.parentURL === scenes.href) {
      return { url: fsShim, shortCircuit: true };
    }
    if (context.parentURL?.startsWith(root.href)) {
      if (!specifier.startsWith('./') && !specifier.startsWith('../')) {
        throw Error('Expected a relative packed scene module: ' + specifier);
      }
      const url = new URL(specifier, context.parentURL);
      if (!url.href.startsWith(root.href)) throw Error('Packed scene module escaped the player: ' + url);
      return { url: url.href, shortCircuit: true };
    }
    if (context.parentURL === scenes.href && specifier.startsWith(root.href)) {
      return { url: specifier, shortCircuit: true };
    }
    return nextResolve(specifier, context);
  },
  load(url, context, nextLoad) {
    if (url === fsShim) {
      return { format: 'module', source: `export const readFileSync = globalThis[Symbol.for("${readerKey}")];`,
        shortCircuit: true };
    }
    if (url.startsWith(root.href)) {
      return { format: 'module', source: readPacked(new URL(url)), shortCircuit: true };
    }
    return nextLoad(url, context);
  },
});
try {
  process.argv.splice(2, 3, virtualPlayer, catalog);
  await import(scenes);
} finally {
  hooks.deregister();
  delete globalThis[Symbol.for(readerKey)];
}
