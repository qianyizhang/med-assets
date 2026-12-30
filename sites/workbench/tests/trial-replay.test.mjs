import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { checkPlan } from './trial-replay.mjs'

function fixture(kind = 'slide', target = 1) {
  const path = { id: 'demo', kind, steps: [{}, {}, {}], target }
  const bytes = Buffer.from(JSON.stringify({
    schemaVersion: 2,
    regions: [{ sweeps: [path] }],
    presets: [{ id: path.id }],
  }))
  const digest = createHash('sha256').update(bytes).digest('hex')
  const frames = path.steps.map(() => ({ scan: '1'.repeat(64), map: '2'.repeat(64) }))
  return { bytes, proof: { digest, images: { demo: frames } }, path }
}

test('a trial requires all three witnesses on the exact study before opening a browser', () => {
  for (const kind of ['slide', 'fan']) {
    const { bytes, proof, path } = fixture(kind)
    assert.deepEqual(checkPlan(bytes, proof), [path])
    assert.throws(() => checkPlan(Buffer.concat([bytes, Buffer.from(' ')]), proof), /manifest/)
    proof.images.demo.pop()
    assert.throws(() => checkPlan(bytes, proof), /Incomplete frames/)
    delete proof.images.demo
    assert.throws(() => checkPlan(bytes, proof), /preset evidence/)
  }
})

test('reject an endpoint, a registered path and a grayscale image standing in for a map', () => {
  for (const target of [0, 2]) {
    const { bytes, proof } = fixture('slide', target)
    assert.throws(() => checkPlan(bytes, proof), /neighbors/)
  }
  const registered = fixture('registered')
  assert.throws(() => checkPlan(registered.bytes, registered.proof), /registered path/)
  const { bytes, proof } = fixture()
  const center = proof.images.demo[1]
  center.map = center.scan
  assert.throws(() => checkPlan(bytes, proof), /Map repeats/)
  center.map = 'bad'
  assert.throws(() => checkPlan(bytes, proof))
})
