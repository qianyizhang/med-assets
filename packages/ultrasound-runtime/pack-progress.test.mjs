import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import test from 'node:test'
import {deflateSync} from 'node:zlib'
import {openPacks} from './regional/packs.ts'

const hash = data => createHash('sha256').update(data).digest('hex')

test('progress counts shared packs once, includes a deferred delta base and separates cache hits', async () => {
  const base = Uint8Array.of(1, 2, 3, 4)
  const delta = Uint8Array.of(4, 4, 4, 4)
  const a = deflateSync(base), b = deflateSync(delta)
  const member = {pack: hash(a), offset: 0, size: 4, length: a.length, codec: 'planar', sha256: hash(base)}
  const variant = {
    ...member, pack: hash(b), length: b.length, codec: 'xor', base: 'base',
    sha256: hash(base.map((n, i) => n ^ delta[i])),
  }
  const raw = new TextEncoder().encode(JSON.stringify({
    version: 1, packs: {[hash(a)]: a.length, [hash(b)]: b.length},
    members: {base: member, first: variant, second: variant},
  }))
  const root = new URL('https://example.invalid/packs/')
  const cache = {
    match: async url => url.endsWith(hash(a) + '.bin') ? new Response(a) : undefined,
    put: async () => {},
  }
  const events = []
  let requests = 0
  const reader = await openPacks(raw, hash(raw), async (key, size, received) => {
    assert.equal(key, hash(b))
    assert.equal(size, b.length)
    requests++
    received(3)
    return b
  }, cache, root)
  reader.watch((...values) => events.push(values))
  await Promise.all([reader.read('first'), reader.read('second')])
  assert.equal(requests, 1)
  assert.deepEqual(events.find(([n]) => n === 3), [3, 0, a.length + b.length])
  assert.deepEqual(events.at(-1), [b.length, a.length, a.length + b.length])
  reader.watch((...values) => events.push(values))
  await reader.read('base')
  assert.deepEqual(events.at(-1), [0, a.length, a.length])
  reader.watch()
  const before = events.length
  await reader.read('base')
  assert.equal(events.length, before)
})
