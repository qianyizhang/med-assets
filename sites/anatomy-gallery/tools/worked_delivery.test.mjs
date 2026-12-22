import assert from 'node:assert/strict';
import test from 'node:test';
import { createWorkedReader, MAX_GROUP_BYTES } from '../../../packages/ultrasound-runtime/worked-delivery/reader.js';
import { sha256 } from './gallery_payloads.mjs';
import { buildWorkedDelivery } from './worked_delivery.mjs';

const root = '/ultrasound-player/worked/';
const origin = 'https://gallery.invalid';
const directory = new URL(root + 'mesh-delivery/', origin);
const sweep = 'tours/a-sweep.html';
const model = file => new URL(root + 'cases/echo/a/' + file, origin);
const shared = Buffer.from('ffffffff000000800000c07fffffffff0000807f', 'hex');
const claim = body => ({ bytes: body.length, sha256: sha256(body) });
const read = async response => Buffer.from(await (await response).arrayBuffer());

function inputs() {
  const files = {}, source = new Map(), visits = [];
  function put(path, data) {
    const body = Buffer.from(data);
    source.set(root + path, body);
    files[root + path] = claim(body);
  }
  for (const name of ['scene.js', 'cases/echo/wave5e-echo-frame.js']) {
    put(name, 'export const request = url => fetch(url);\n');
  }
  for (const id of ['a', 'b']) {
    const route = 'tours/' + id + '.html';
    visits.push({ id, route });
    put(route, '<div data-sweep-url="' + id + '-sweep.html"></div>');
    const parts = [];
    function part(file, content) {
      put('cases/echo/' + id + '/' + file, content);
      parts.push({ file, ...claim(content) });
    }
    part('one.mesh', shared);
    part('chest.raw', Buffer.from([3, 2, 1, 0]));
    if (id === 'a') {
      part('two.mesh', shared);
      part('other.mesh', Buffer.alloc(4));
    }
    const record = { id, workedSlicer: { mediaRoot: id + '/', parts } };
    put('tours/' + id + '-sweep.html', '<main data-owner="echo"><script id="record" type="application/json">' +
      JSON.stringify(record) + '</script></main>');
  }
  return { source, visits, files, build: () => buildWorkedDelivery(visits, files, url => source.get(url)) };
}

async function fixture(t) {
  const { bodies } = await inputs().build();
  const tables = [...bodies].filter(([url]) => url.endsWith('.html')).map(([, body]) => {
    const html = body.toString();
    const script = id => JSON.parse(html.match(new RegExp('id="' + id + '"[^>]*>([^<]+)'))[1]);
    return { owner: 'echo', ...script('record').workedSlicer, groups: script('worked-delivery') };
  });
  const table = tables.find(({ mediaRoot }) => mediaRoot === 'a/');
  const calls = [], saved = new Map();
  const cache = {
    async match(url) { return saved.get(url.href)?.clone(); },
    async put(url, response) { saved.set(url.href, response); },
    async delete(url) { saved.delete(url.href); },
  };
  const original = globalThis.caches;
  t.after(() => { if (original) globalThis.caches = original; else delete globalThis.caches; });
  globalThis.caches = { async open() { return cache; } };
  const serve = {
    handle(url) { return new Response(bodies.get(url.pathname) ?? 'passthrough'); },
  };
  t.mock.method(globalThis, 'fetch', async (url, init) => {
    calls.push([url.pathname, init?.cache]);
    return serve.handle(url);
  });
  const open = (bindings = table) => createWorkedReader(directory, bindings);
  return { open, table, tables, bodies, calls, saved, serve };
}

test('only equal consumer sets share a group, preserving raw parts and aliased bytes', async t => {
  const { open, calls, tables, table, bodies } = await fixture(t);
  const second = tables.find(other => other !== table);
  assert.equal(second.groups.length, 1);
  assert.equal(table.groups.length, 2);
  assert.ok(table.groups.some(([id]) => id === second.groups[0][0]));
  assert.equal([...bodies.keys()].filter(url => url.endsWith('.bin')).length, 2);
  const fetchPart = open();
  const [first, duplicate, chest] = await Promise.all(['one.mesh', 'two.mesh', 'chest.raw']
    .map(file => read(fetchPart(model(file)))));
  assert.deepEqual(first, shared);
  assert.deepEqual(chest, Buffer.from([3, 2, 1, 0]));
  first.fill(0);
  assert.deepEqual(duplicate, shared);
  assert.equal(calls.length, 1); // Only the group for the requested parts.
  assert.deepEqual(await read(open()(model('one.mesh'))), shared);
  assert.equal(calls.length, 1); // New document, verified cache hit.
  assert.equal((await read(fetchPart(model('material.raw')))).toString(), 'passthrough');
  const foreign = new URL('https://other.invalid' + model('one.mesh').pathname);
  assert.equal((await read(fetchPart(foreign))).toString(), 'passthrough');

});

test('only registered sweep pages select the adapters, leaving the issued JS intact for review', async () => {
  const { build, source, visits } = inputs();
  const { bodies, pins } = await build();
  visits.reverse();
  assert.deepEqual((await build()).pins, pins);
  const page = root + sweep;
  const html = bodies.get(page).toString();
  const { imports } = JSON.parse(html.match(/<script type="importmap">([^<]+)/u)[1]);
  assert.equal(Object.keys(imports).length, 2);
  for (const [from, to] of Object.entries(imports)) {
    const original = new URL(from, origin + page).pathname;
    const adapter = new URL(to, origin + page).pathname;
    assert.equal(bodies.has(original), false);
    assert.equal(new URL('./', origin + adapter).href, new URL('./', origin + original).href);
    assert.deepEqual(bodies.get(adapter).subarray(-source.get(original).length), source.get(original));
  }
  for (const [path, body] of source) {
    if (!path.endsWith('-sweep.html')) assert.equal(bodies.has(path), false);
    else assert.equal(htmlWithoutDelivery(bodies.get(path).toString()), body.toString());
  }
});

function htmlWithoutDelivery(html) {
  return html.replace(/<script type="importmap">[^<]+<\/script>\s+<script type="application\/json" id="worked-delivery">[^<]+<\/script>\s+/u, '');
}

test('reject ambiguous or stale bindings and any input in the reserved namespace', async () => {
  const { files, build, source } = inputs();
  const path = model('one.mesh').pathname;
  const raw = source.get(path);
  source.set(path, Buffer.alloc(raw.length));
  await assert.rejects(build, /Changed Worked source/);
  files[path] = claim(source.get(path));
  await assert.rejects(build, /Invalid Worked part/);
  files[directory.pathname + 'bad.bin'] = claim(raw);
  await assert.rejects(build, /Reserved Worked delivery route/);
  const other = inputs();
  other.visits.push(other.visits[0]);
  await assert.rejects(other.build, /Invalid Worked sweep/);
});

test('a corrupt cached group is evicted and a bad network response cannot poison a retry', async t => {
  const { open, serve, saved, calls } = await fixture(t);
  const url = model('one.mesh'), good = serve.handle;
  await read(open()(url));
  const [key] = saved.keys();
  const n = (await saved.get(key).clone().arrayBuffer()).byteLength;
  saved.set(key, new Response(Buffer.alloc(n)));
  const request = open();
  serve.handle = u => u.pathname.endsWith('.bin') ? new Response(Buffer.alloc(n)) : good(u);
  await assert.rejects(request(url), /SHA-256 mismatch/);
  assert.equal(saved.size, 0);
  assert.equal(calls.at(-1)[1], 'reload');
  serve.handle = good;
  assert.deepEqual(await read(request(url)), shared);
  assert.equal(saved.size, 1);
  await read(request(url, { cache: 'reload' }));
  await read(request(url, { cache: 'reload' }));
  assert.equal(calls.filter(([path, cache]) => path.endsWith('.bin') && cache === 'reload').length, 3);
});

test('blocked storage, transient errors and a cancelled subscriber do not break another reader', async t => {
  const { open, serve, calls } = await fixture(t);
  globalThis.caches.open = async () => { throw Error('storage denied'); };
  const request = open(), good = serve.handle;
  serve.handle = () => new Response('', { status: 503 });
  await assert.rejects(request(model('one.mesh')), TypeError);
  serve.handle = good;
  const controller = new AbortController();
  const one = request(model('one.mesh'), { signal: controller.signal });
  const two = request(model('two.mesh'));
  controller.abort();
  await assert.rejects(one, { name: 'AbortError' });
  assert.deepEqual(await read(two), shared);
  assert.equal(calls.filter(([path]) => path.endsWith('.bin')).length, 2); // 503 followed by one shared request.
});

test('short or oversized responses, invalid manifests and wrong decoded identities fail closed', async t => {
  const { open, table, serve, calls } = await fixture(t);
  const good = serve.handle, url = model('one.mesh');
  serve.handle = () => new Response('x');
  await assert.rejects(open()(url), /Short Worked/);
  serve.handle = () => new Response(Buffer.alloc(5000));
  await assert.rejects(open()(url), /Oversized Worked/);
  serve.handle = good;
  const other = table.parts.find(part => part.file === 'chest.raw');
  other.sha256 = '0'.repeat(64);
  await assert.rejects(open()(url), /SHA-256 mismatch/); // Even an unrequested slice must verify.
  other.bytes += 4;
  await assert.rejects(open()(url), /Short Worked/);
  other.bytes = MAX_GROUP_BYTES + 4;
  assert.throws(() => open(), /Invalid Worked delivery binding/);
  assert.equal(calls.some(([path]) => path.endsWith('.mesh')), false);
});
