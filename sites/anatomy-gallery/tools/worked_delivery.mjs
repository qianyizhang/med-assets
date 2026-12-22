// Build browser transport from the verified Worked player, keeping the native files intact.
import { readFile } from 'node:fs/promises';
import { gzipSync, gunzipSync } from 'node:zlib';
import { posix } from 'node:path';
import { decodeLanes, MAX_GROUP_BYTES } from '../../../packages/ultrasound-runtime/worked-delivery/reader.js';
import { sha256 } from './gallery_payloads.mjs';

const PLAYER = '/ultrasound-player/';
const ROOT = PLAYER + 'worked/';
const DELIVERY = ROOT + 'mesh-delivery/';
const READERS = ['scene.js', 'cases/echo/wave5e-echo-frame.js'];
const SOURCE = new URL('../../../packages/ultrasound-runtime/worked-delivery/reader.js', import.meta.url);
const identity = body => ({ sha256: sha256(body), bytes: body.length });

function one(text, pattern, path) {
  const matches = [...text.matchAll(pattern)];
  if (matches.length !== 1) throw Error('Missing or ambiguous Worked binding: ' + path);
  return matches[0][1];
}

async function collect(visits, files, read) {
  const sweeps = new Map(), models = new Map();
  for (const { id, route } of visits) {
    const landing = ROOT + route;
    const target = one((await read(landing)).toString(), /data-sweep-url="([^"]+)"/gu, landing);
    const sweep = new URL(target, 'https://gallery.invalid' + landing);
    if (sweep.origin !== 'https://gallery.invalid' || !sweep.pathname.startsWith(ROOT + 'tours/')
        || sweep.search || sweep.hash || sweeps.has(sweep.pathname)) throw Error('Invalid Worked sweep: ' + id);
    const html = (await read(sweep.pathname)).toString();
    const owner = one(html, /data-owner="([\w-]+)"/gu, sweep.pathname);
    const record = JSON.parse(one(html, /<script id="record" type="application\/json">([^<]+)<\/script>/gu, sweep.pathname));
    const { mediaRoot, parts } = record.workedSlicer;
    if (record.id !== id || !/^[\w-]+\/$/u.test(mediaRoot) || !Array.isArray(parts) || !parts.length) {
      throw Error('Invalid Worked slicer declaration: ' + id);
    }
    const root = 'cases/' + owner + '/' + mediaRoot;
    const entries = new Map(), unique = new Set();
    for (const [index, { file, sha256, bytes }] of parts.entries()) {
      const url = ROOT + root + file;
      const claim = files[url];
      if (!/^[\w-]+\.(mesh|raw)$/u.test(file) || unique.has(file) || claim?.localOnly
          || !claim || sha256 !== claim.sha256 || bytes !== claim.bytes || bytes % 4 || !bytes) {
        throw Error('Invalid Worked part: ' + url);
      }
      unique.add(file);
      if (!entries.has(sha256)) entries.set(sha256, []);
      entries.get(sha256).push(index);
      if (!models.has(sha256)) models.set(sha256, { url, bytes, consumers: new Set() });
      models.get(sha256).consumers.add(sweep.pathname);
    }
    sweeps.set(sweep.pathname, { html, entries, groups: [] });
  }
  if (!sweeps.size) throw Error('Missing Worked visits');
  return { sweeps, models };
}

// Group only equal consumer sets. Split in digest order to bound memory for larger visits.
function* partitions(models) {
  const sets = Map.groupBy([...models.keys()].sort(), hash =>
    JSON.stringify([...models.get(hash).consumers].sort()));
  for (const hashes of sets.values()) {
    let group = [], length = 0;
    for (const hash of hashes) {
      const { bytes } = models.get(hash);
      if (bytes > MAX_GROUP_BYTES) throw Error('Oversized Worked member: ' + hash);
      if (length + bytes > MAX_GROUP_BYTES) {
        yield group;
        group = [];
        length = 0;
      }
      group.push(hash);
      length += bytes;
    }
    yield group;
  }
}

// Predict each 32-bit word from the preceding triple. Zigzag deltas and separate byte planes.
function encodeLanes(raw) {
  const encoded = Buffer.alloc(raw.length);
  let start = 0;
  for (let component = 0; component < 3; component++) {
    const count = Math.ceil((raw.length / 4 - component) / 3);
    let previous = 0;
    for (let i = 0; i < count; i++) {
      const word = raw.readUInt32LE((3 * i + component) * 4);
      const delta = (word - previous) | 0;
      const code = (delta << 1) ^ (delta >> 31);
      for (let b = 0; b < 4; b++) encoded[start + i + count * b] = code >>> (8 * b);
      previous = word;
    }
    start += 4 * count;
  }
  return encoded;
}

export async function buildWorkedDelivery(visits, files, readFileBytes) {
  const bodies = new Map(), claims = {}, originals = {};
  if (Object.keys(files).some(url => url.startsWith(DELIVERY))) throw Error('Reserved Worked delivery route');
  async function read(url) {
    const claim = files[url];
    if (!claim || claim.localOnly) throw Error('Missing Worked source: ' + url);
    const raw = await readFileBytes(url);
    if (raw.length !== claim.bytes || sha256(raw) !== claim.sha256) throw Error('Changed Worked source: ' + url);
    return raw;
  }
  function add(body, base, extension, mediaType) {
    const pin = identity(body);
    const url = base + pin.sha256 + extension;
    if (Object.hasOwn(files, url)) throw Error('Conflicting Worked delivery path: ' + url);
    bodies.set(url, body);
    claims[url] = { ...pin, mediaType, name: posix.basename(url), inline: true, immutable: true };
    return url;
  }

  const { sweeps, models } = await collect(visits, files, read);
  for (const hashes of partitions(models)) {
    const raw = Buffer.concat(await Promise.all(hashes.map(hash => read(models.get(hash).url))));
    const compressed = gzipSync(encodeLanes(raw), { level: 6 });
    if (compressed.length > MAX_GROUP_BYTES || !raw.equals(decodeLanes(gunzipSync(compressed)))) {
      throw Error('Worked group failed round trip: ' + hashes[0]);
    }
    const url = add(compressed, DELIVERY, '.bin', 'application/octet-stream');
    for (const path of models.get(hashes[0]).consumers) {
      const { groups, entries } = sweeps.get(path);
      groups.push([claims[url].sha256, compressed.length, hashes.flatMap(hash => entries.get(hash))]);
    }
  }

  // Put the adapters beside their sources so all relative imports and assets resolve as issued.
  const script = 'text/javascript; charset=utf-8';
  const reader = add(await readFile(SOURCE), DELIVERY, '.mjs', script);
  const replacements = new Map();
  for (const path of READERS) {
    const url = ROOT + path;
    const relative = posix.relative(posix.dirname(url), reader);
    const header = 'import { requestWorked as fetch } from "' + (relative.startsWith('.') ? '' : './') + relative + '";\n';
    const body = Buffer.concat([Buffer.from(header), await read(url)]);
    replacements.set(url, add(body, url.slice(0, -'js'.length), '.delivery.mjs', script));
  }
  // A document-local import map keeps the original readers and all other players untouched.
  for (const [path, { html, groups }] of sweeps) {
    const local = url => posix.relative(posix.dirname(path), url);
    const imports = Object.fromEntries([...replacements].map(([from, to]) => [local(from), local(to)]));
    const tag = '<script type="importmap">' + JSON.stringify({ imports }) + '</script>\n  ' +
      '<script type="application/json" id="worked-delivery">' + JSON.stringify(groups) + '</script>\n  ';
    if (!html.includes('<script ') || html.includes('type="importmap"') || html.includes('id="worked-delivery"')) {
      throw Error('Unexpected Worked sweep module layout: ' + path);
    }
    originals[path] = files[path];
    const body = Buffer.from(html.replace('<script ', tag + '<script '));
    bodies.set(path, body);
    claims[path] = { ...files[path], ...identity(body) };
  }
  const pins = { issuedSweepsSha256: fingerprint(originals), deliverySha256: fingerprint(claims) };
  return { claims, bodies, pins };
}

// Same player-relative [digest, bytes] fingerprint as med_assets.ultrasound.player.
function fingerprint(files) {
  const pins = Object.keys(files).sort().map(url =>
    [url.slice(PLAYER.length), [files[url].sha256, files[url].bytes]]);
  return sha256(JSON.stringify(Object.fromEntries(pins)));
}
