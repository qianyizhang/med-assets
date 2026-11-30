import { assetsByRoute, HASH } from './asset-index.mjs';
import { packKey } from './packed-release.mjs';
const headers = { 'access-control-allow-origin': '*', 'x-content-type-options': 'nosniff' };

function reply(value, status = 200, extra = {}) {
  return new Response(JSON.stringify(value), { status, headers: {
    ...headers, 'content-type': 'application/json; charset=utf-8',
    'cache-control': 'no-store', ...extra,
  } });
}

export function createAssetDelivery(manifest, ownerCanEdit, read = readAsset) {
  const entries = assetsByRoute(manifest);
  async function mayUpload(request, env) {
    const origin = request.headers.get('origin');
    if (origin && origin !== new URL(request.url).origin) return false;
    if (await ownerCanEdit(request, env)) return true;
    const token = request.headers.get('x-asset-upload-token');
    const expected = env.ASSET_UPLOAD_TOKEN_SHA256;
    const expiry = Date.parse(env.ASSET_UPLOAD_TOKEN_EXPIRES_AT);
    if (!token || token.length > 256 || !HASH.test(expected ?? '')
      || !Number.isFinite(expiry) || Date.now() >= expiry) return false;
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(token));
    return Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('') === expected;
  }
  return async function assetResponse(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith('/assets/')) return null;
    if (url.search) return reply({ error: 'Asset query parameters are not supported.' }, 400);
    if (url.pathname === '/assets/index.json') {
      if (!['GET', 'HEAD'].includes(request.method)) return reply({ error: 'Read only.' }, 405);
      const response = reply(manifest);
      return request.method === 'HEAD' ? new Response(null, response) : response;
    }
    const asset = entries.get(url.pathname);
    if (!asset) return reply({ error: 'Unknown published asset.' }, 404);
    const key = packKey(asset.sha256);
    if (request.method === 'PUT') {
      if (!(await mayUpload(request, env))) return reply({ error: 'Owner upload authorization is required.' }, 403);
      if (request.headers.get('content-length') !== String(asset.bytes)
        || !['identity', null].includes(request.headers.get('content-encoding')) || !request.body) {
        return reply({ error: 'Asset size or encoding does not match.' }, 400);
      }
      try {
        const existing = await env.BUCKET.head(key);
        if (existing) {
          if (existing.size !== asset.bytes || existing.customMetadata?.sha256 !== asset.sha256) {
            return reply({ error: 'Existing immutable object conflicts with the published asset.' }, 409);
          }
          return reply({ sha256: asset.sha256, bytes: asset.bytes, reused: true });
        }
        // R2 checks the streamed SHA-256 before storing; no whole-file Worker buffer.
        const result = await env.BUCKET.put(key, request.body, {
          sha256: asset.sha256, onlyIf: { etagDoesNotMatch: '*' },
          httpMetadata: { contentType: asset.mediaType }, customMetadata: { sha256: asset.sha256 },
        });
        if (!result || result.size !== asset.bytes) return reply({ error: 'Asset upload did not complete.' }, 409);
        return reply({ sha256: asset.sha256, bytes: result.size });
      } catch { return reply({ error: 'Asset upload failed integrity or storage validation.' }, 400); }
    }
    return read(request, env.BUCKET, asset);
  };
}

export async function readAsset(request, bucket, asset, storage = { ...asset, offset: 0 }, packed = false) {
  function unavailable(error) {
    const response = reply({ error }, 503);
    return request.method === 'HEAD' ? new Response(null, response) : response;
  }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(request.method)) return reply({ error: 'Method not allowed.' }, 405);
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: {
    ...headers, 'access-control-allow-methods': 'GET, HEAD, OPTIONS',
    'access-control-allow-headers': 'Range',
  } });
  try {
    const missing = () => unavailable('Published asset is unavailable.');
    if (!storage || !bucket) return missing();
    const key = packKey(storage.sha256);
    const matches = object => object?.size === storage.bytes && object.customMetadata?.sha256 === storage.sha256;
    // Packed GET validates the metadata returned with the exact range it streams.
    const available = async () => matches(await bucket.head(key));
    if (!packed && !await available()) return missing();
    const responseHeaders = { ...headers, 'content-type': asset.mediaType,
      'content-length': String(asset.bytes), etag: `"${asset.sha256}"`,
      'cache-control': asset.immutable === false ? 'no-store' : 'public, max-age=31536000, immutable',
      'accept-ranges': 'bytes',
      'access-control-expose-headers': 'Content-Length, Content-Range, ETag',
      ...(asset.sandbox ? { 'content-security-policy': "default-src 'none'; sandbox" } : {}),
      ...(asset.mediaType.startsWith('application/') && !asset.inline ? { 'content-disposition': `attachment; filename="${asset.name}"` } : {}),
    };
    if (request.headers.get('if-none-match') === responseHeaders.etag) {
      if (packed && !await available()) return missing();
      delete responseHeaders['content-length'];
      return new Response(null, { status: 304, headers: responseHeaders });
    }
    if (request.method === 'HEAD') {
      return packed && !await available() ? missing() : new Response(null, { headers: responseHeaders });
    }
    let range;
    if (request.headers.has('range')) {
      const match = /^bytes=(\d+)-(\d*)$/u.exec(request.headers.get('range'));
      const offset = match ? Number(match[1]) : NaN;
      const end = match?.[2] ? Number(match[2]) : asset.bytes - 1;
      if (!Number.isSafeInteger(offset) || !Number.isSafeInteger(end) || offset > end || offset >= asset.bytes) {
        if (packed && !await available()) return missing();
        return reply({ error: 'Unsupported byte range.' }, 416, { 'content-range': `bytes */${asset.bytes}` });
      }
      range = { offset, length: Math.min(end, asset.bytes - 1) - offset + 1 };
      responseHeaders['content-length'] = String(range.length);
      responseHeaders['content-range'] = `bytes ${offset}-${offset + range.length - 1}/${asset.bytes}`;
    }
    const requested = packed
      ? { offset: storage.offset + (range?.offset ?? 0), length: range?.length ?? asset.bytes }
      : range;
    const object = await bucket.get(key, requested ? { range: requested } : undefined);
    if (!object?.body) return missing();
    if (packed) {
      const actual = object.range ?? { offset: 0, length: object.size };
      if (!matches(object) || actual.offset !== requested.offset || actual.length !== requested.length) {
        await object.body.cancel();
        return missing();
      }
    }
    return new Response(object.body, { status: range ? 206 : 200, headers: responseHeaders });
  } catch { return unavailable('Asset storage is unavailable.'); }
}
