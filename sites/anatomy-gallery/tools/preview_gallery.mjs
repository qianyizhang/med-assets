// Read-only loopback preview of the built Site. Serve only manifest-bound bytes.
import http from 'node:http';
import { readFile, realpath, stat } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { createPayloadReader, sha256 } from './gallery_payloads.mjs';

const site = fileURLToPath(new URL('../', import.meta.url));
const repo = await realpath(path.resolve(site, '../..'));
const project = await realpath(path.resolve(process.argv[2] || path.join(site, '.local/gallery-candidate')));
async function exists(file) {
  try { await stat(file); return true; }
  catch (error) { if (error.code === 'ENOENT') return false; throw error; }
}
const packedDirectory = await exists(path.join(project, 'manifest.json')) ? project : path.join(project, 'release');
const manifestPin = process.env.MODEL_SURVEY_MANIFEST_SHA256;
const packed = await exists(path.join(packedDirectory, 'manifest.json'))
  ? await (await import('./packed_gallery_preview.mjs')).packedPreview(packedDirectory, undefined, manifestPin) : null;
if (manifestPin && !packed) throw Error('Pinned Gallery preview requires a packed release.');
const html = packed ? null : await readFile(path.join(project, 'dist/index.html'));
const content = path.join(packedDirectory === project && path.basename(project) === 'release'
  ? path.dirname(project) : project, 'src/content');
const projectJson = async (name) => JSON.parse(await readFile(path.join(content, name), 'utf8'));
const hasProject = await exists(path.join(content, 'assets/gallery-release.json'));
const release = hasProject ? await projectJson('assets/gallery-release.json') : { resources: [] };
const manifest = packed ? { assets: [] } : await projectJson('assets/delivery-index.json');
const serve = packed?.serve ?? await legacyHandler();
async function legacyHandler() {
  const playerFiles = await playerIndex();
  if (await exists(path.join(content, 'shared/release-delivery.js'))) {
    const { createGalleryDelivery } = await import(pathToFileURL(path.join(content, 'shared/release-delivery.js')));
    return createGalleryDelivery(manifest, async () => false, release, playerFiles);
  }
  const { createAssetDelivery } = await import(pathToFileURL(path.join(content, 'shared/r2-assets.js')));
  return createAssetDelivery(manifest, async () => false);
}
const port = Number(process.argv[3] || 8858);
const readPayload = await createPayloadReader(repo, packed ? undefined : release.previewSnapshotSha256);

async function playerIndex() {
  try { return await projectJson('assets/ultrasound-player.json'); }
  catch (error) { if (error.code === 'ENOENT') return {}; throw error; }
}

const indexed = new Map();
const optional = new Map();
for (const asset of [...manifest.assets, ...release.resources]) {
  const map = asset.localOnly ? optional : indexed;
  if (!map.has(asset.sha256)) map.set(asset.sha256, []);
  map.get(asset.sha256).push(asset);
}

// Rehearse candidate object storage from the exact bytes in this build's dist.
const playerByHash = new Map();
if (!packed) {
  for (const [url, file] of Object.entries(await playerIndex())) {
    if (!url.startsWith('/ultrasound-player/')) throw Error('Unexpected player asset route');
    playerByHash.set(file.sha256, { url, bytes: file.bytes });
  }
}

async function payload(key, index) {
  const hash = key.split('/').at(-1);
  const built = index === indexed && playerByHash.get(hash);
  if (built) {
    const root = path.join(project, 'dist/ultrasound-player');
    const file = path.join(project, 'dist', built.url);
    if (file.startsWith(root + path.sep) && await realpath(file) === file) {
      const raw = await readFile(file);
      if (raw.length === built.bytes && sha256(raw) === hash) return raw;
    }
    return null;
  }
  const entries = index.get(hash);
  if (!entries) return null;
  return readPayload(entries, { allowLfs: release.selection === 'published', allowCache: index === indexed });
}

// Reuse verified bytes only within one request so HEAD and range reads agree.
function readOnlyBucket(index) {
  const reads = new Map();
  function read(key) {
    if (!reads.has(key)) reads.set(key, payload(key, index));
    return reads.get(key);
  }
  return {
    async head(key) {
      const data = await read(key);
      return data && { size: data.length, customMetadata: { sha256: key.split('/').at(-1) } };
    },
    async get(key, options) {
      const data = await read(key);
      const r = options?.range;
      return data && { body: r ? data.subarray(r.offset, r.offset + r.length) : data };
    },
  };
}

const server = http.createServer(async (req, res) => {
  try {
    if (!['GET', 'HEAD', 'OPTIONS'].includes(req.method)) return res.writeHead(405).end();
    const request = new Request('http://127.0.0.1:' + server.address().port + req.url, {
      method: req.method, headers: req.headers,
    });
    const pathname = new URL(request.url).pathname;
    let response = await serve(request, {
      BUCKET: packed?.bucket ?? readOnlyBucket(indexed), LOCAL_GALLERY_FILES: readOnlyBucket(optional),
    });
    if (!response) {
      const home = ['/', '/index.html'].includes(pathname);
      response = home && packed ? await packed.home(request) : new Response(home && req.method === 'GET' ? html : null, {
        status: home ? 200 : 404, headers: { 'content-type': 'text/html; charset=utf-8' },
      });
    }
    // A tab can leave while a pack is being verified. Release its slice before starting a pipe.
    if (res.destroyed) {
      await response.body?.cancel();
      return;
    }
    res.writeHead(response.status, Object.fromEntries(response.headers));
    if (response.body) await pipeline(Readable.fromWeb(response.body), res);
    else res.end();
  } catch (error) {
    if (!res.destroyed) {
      console.error(error.message);
      if (res.headersSent) res.destroy(error);
      else res.writeHead(500).end();
    }
  }
}).listen(port, '127.0.0.1', () =>
  console.log('Gallery preview: http://127.0.0.1:' + server.address().port + '/'));
