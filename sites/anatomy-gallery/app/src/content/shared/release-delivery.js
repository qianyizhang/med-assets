import { createAssetDelivery, readAsset } from './asset-delivery.js';
import { memberSlice } from './packed-release.mjs';

const headers = {
  'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store',
  'access-control-allow-origin': '*', 'x-content-type-options': 'nosniff',
};

export function createGalleryDelivery(publicIndex, ownerCanEdit, release, packed) {
  const readPublic = packed
    ? (request, bucket, asset) => readAsset(request, bucket, asset, memberSlice(packed, asset), true)
    : readAsset;
  const serveAsset = createAssetDelivery(publicIndex, ownerCanEdit, readPublic);
  const resources = packed ? new Map(Object.entries(packed.routes))
    : new Map(release.resources.map(resource => [resource.url, resource]));
  const changelog = typeof release.changelog === 'string' ? new TextEncoder().encode(release.changelog) : null;
  return (request, env) => {
    const url = new URL(request.url);
    if (url.pathname === '/changelog.md' && changelog) {
      const metadata = { ...headers, allow: 'GET, HEAD' };
      if (!['GET', 'HEAD'].includes(request.method)) {
        return Response.json({ error: 'Read only.' }, { status: 405, headers: metadata });
      }
      return new Response(request.method === 'HEAD' ? null : changelog, { headers: {
        ...metadata, 'content-type': 'text/markdown; charset=utf-8', 'content-length': String(changelog.byteLength),
      } });
    }
    if (url.pathname === '/rubric' || url.pathname === '/api/gallery/v1/studies') {
      if (!['GET', 'HEAD'].includes(request.method)) {
        return Response.json({ error: 'Read only.' }, { status: 405, headers });
      }
      if (url.pathname === '/rubric') return Response.redirect(new URL('/#/rubric', url), 302);
      return new Response(request.method === 'HEAD' ? null : JSON.stringify(release.studies), { headers });
    }
    const guides = resources.has('/guides/index.html');
    if (guides && url.pathname === '/guides') {
      url.pathname += '/';
      return Response.redirect(url, 308);
    }
    const entry = guides && (url.pathname === '/guides/' || url.pathname === '/guides/index.html');
    const resource = resources.get(entry ? '/guides/index.html' : url.pathname);
    if (!resource && url.pathname.startsWith('/guides/')) return new Response(null, {status:404});
    if (!resource || resource.indexed) return serveAsset(request, env);
    if (url.search && !(entry && url.search === '?from=gallery')) {
      return Response.json({ error: 'Asset query parameters are not supported.' }, { status: 400, headers });
    }
    return resource.localOnly
      ? readAsset(request, env.LOCAL_GALLERY_FILES, resource)
      : readPublic(request, env.BUCKET, resource);
  };
}
