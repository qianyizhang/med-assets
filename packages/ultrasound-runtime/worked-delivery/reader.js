// Each registered sweep maps its two geometry imports to readers using this shared module.
export const MAX_GROUP_BYTES = 8 * 1024 * 1024;
const HASH = /^[a-f0-9]{64}$/u;
const CACHE = 'gallery-worked-mesh-v1';

function requireValid(ok) {
  if (!ok) throw Error('Invalid Worked delivery binding');
}

function size(n, limit) {
  return Number.isSafeInteger(n) && n > 0 && n <= limit;
}

// Invert the three-component integer predictor without interpreting any word as a float.
export function decodeLanes(bytes) {
  requireValid(bytes instanceof Uint8Array && size(bytes.length, MAX_GROUP_BYTES) && bytes.length % 4 === 0);
  const result = new Uint8Array(bytes.length);
  const out = new DataView(result.buffer);
  let start = 0;
  for (let component = 0; component < 3; component++) {
    const count = Math.ceil((bytes.length / 4 - component) / 3);
    let word = 0;
    for (let i = 0; i < count; i++) {
      let code = 0;
      for (let b = 0; b < 4; b++) code |= bytes[start + i + count * b] << (8 * b);
      word = (word + ((code >>> 1) ^ -(code & 1))) >>> 0;
      out.setUint32((3 * i + component) * 4, word, true);
    }
    start += 4 * count;
  }
  return result;
}

async function check(bytes, hash) {
  const sum = await crypto.subtle.digest('SHA-256', bytes);
  if (Array.from(new Uint8Array(sum), b => b.toString(16).padStart(2, '0')).join('') !== hash) {
    throw Error('Worked delivery SHA-256 mismatch');
  }
}

async function exact(stream, length) {
  const out = new Uint8Array(length);
  const reader = stream.getReader();
  let offset = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      if (offset + value.length > length) throw Error('Oversized Worked payload');
      out.set(value, offset);
      offset += value.length;
    }
    if (offset !== length) throw Error('Short Worked payload');
    return out;
  } finally {
    reader.cancel().catch(() => {});
  }
}

async function checked(response, hash, length) {
  // The issued scene reader retries transient failures and withholds unverified data.
  if (response.status === 503) throw new TypeError('Worked delivery temporarily unavailable');
  if (response.status !== 200 || !response.body) throw Error('Worked delivery HTTP ' + response.status);
  const bytes = await exact(response.body, length);
  await check(bytes, hash);
  return bytes;
}

function bindParts({ owner, mediaRoot, parts, groups }) {
  requireValid(/^[\w-]+$/u.test(owner) && /^[\w-]+\/$/u.test(mediaRoot));
  requireValid(Array.isArray(parts) && parts.length && Array.isArray(groups));
  const byFile = new Map(), hashes = new Set();
  for (const [hash, compressed, indices] of groups) {
    requireValid(HASH.test(hash) && !hashes.has(hash) && size(compressed, MAX_GROUP_BYTES));
    hashes.add(hash);
    requireValid(Array.isArray(indices) && indices.length);
    const group = { hash, compressed, length: 0, slices: new Map() };
    for (const i of indices) {
      requireValid(Number.isInteger(i) && i >= 0 && i < parts.length);
      const { file, sha256, bytes } = parts[i];
      const path = 'cases/' + owner + '/' + mediaRoot + file;
      requireValid(/^[\w-]+\.(mesh|raw)$/u.test(file) && !byFile.has(path) && HASH.test(sha256));
      // Two placements can reference the same bytes under different filenames.
      if (!group.slices.has(sha256)) {
        requireValid(size(bytes, MAX_GROUP_BYTES - group.length) && bytes % 4 === 0);
        group.slices.set(sha256, { sha256, start: group.length, end: group.length + bytes });
        group.length += bytes;
      }
      const slice = group.slices.get(sha256);
      requireValid(bytes === slice.end - slice.start);
      byFile.set(path, { group, slice });
    }
  }
  requireValid(byFile.size === parts.length);
  return byFile;
}

async function readGroup(url, group, reload) {
  // Only compressed, content-addressed, verified bytes cross documents. Cache access is optional.
  let cache, packed;
  try {
    cache = await globalThis.caches?.open(CACHE);
    const hit = cache && !reload && await cache.match(url);
    if (hit) packed = await checked(hit, group.hash, group.compressed);
  } catch {
    if (cache) {
      reload = true;
      await cache.delete(url).catch(() => {});
    }
  }
  const miss = !packed;
  if (miss) packed = await checked(await network(url, reload), group.hash, group.compressed);
  const inflated = new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'));
  const bytes = decodeLanes(await exact(inflated, group.length));
  await Promise.all(Array.from(group.slices.values(), s => check(bytes.subarray(s.start, s.end), s.sha256)));
  if (cache && miss) await cache.put(url, new Response(packed)).catch(() => {});
  return bytes;
}

function network(url, reload) {
  return fetch(url, { cache: reload ? 'reload' : 'default', signal: AbortSignal.timeout(15_000) });
}

// Coalesce only within one document. A failed request must be retryable.
function share(pending, key, load, reload = false) {
  if (!pending.has(key)) {
    const promise = load().then(value => {
      if (reload) pending.delete(key);
      return value;
    }, error => {
      pending.delete(key);
      throw error;
    });
    pending.set(key, promise);
  }
  return pending.get(key);
}

// Cancelling one caller must never interrupt another part waiting for the same group.
async function subscribe(request, signal) {
  if (!signal) return request;
  let abort;
  const cancelled = new Promise((_, reject) => {
    abort = () => reject(signal.reason);
    signal.addEventListener('abort', abort, { once: true });
  });
  try {
    return await Promise.race([request, cancelled]);
  } finally {
    signal.removeEventListener('abort', abort);
  }
}

export function createWorkedReader(directory, bindings) {
  const root = new URL('../', directory);
  const table = bindParts(bindings);
  const pending = new Map();
  return async (url, init) => {
    const entry = url.href?.startsWith(root.href) && table.get(url.href.slice(root.href.length));
    if (!entry || (init?.method && init.method !== 'GET')) return fetch(url, init);
    init?.signal?.throwIfAborted();
    const { group, slice } = entry;
    const reload = init?.cache === 'reload';
    const request = share(pending, group.hash + ':' + reload,
      () => readGroup(new URL(group.hash + '.bin', directory), group, reload), reload);
    const bytes = await subscribe(request, init?.signal);
    return new Response(bytes.slice(slice.start, slice.end));
  };
}

// This ES module is shared by both readers for the lifetime of a single sweep document.
let request;
export function requestWorked(url, init) {
  if (!request) {
    const { mediaRoot, parts } = JSON.parse(document.getElementById('record').textContent).workedSlicer;
    const owner = document.querySelector('main[data-owner]').dataset.owner;
    const groups = JSON.parse(document.getElementById('worked-delivery').textContent);
    request = createWorkedReader(new URL('./', import.meta.url), { owner, mediaRoot, parts, groups });
  }
  return request(url, init);
}
