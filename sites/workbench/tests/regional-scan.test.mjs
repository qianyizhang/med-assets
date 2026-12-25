import assert from 'node:assert/strict'
import test from 'node:test'
import { FidelityEngine } from '../../../packages/ultrasound-runtime/volumetric/fidelity/engine.js'
import { drawScan, installRegion } from '../../../packages/ultrasound-runtime/regional/regional-scan.ts'
import { releaseBuffers } from '../../../packages/ultrasound-runtime/regional/upload.ts'

test('releasing uploaded fields detaches complete private buffers and preserves metadata and subviews', () => {
  const data = Uint8Array.of(1, 2, 3, 4)
  const alias = data.slice()
  const volume = { data, meta: { id: 'any-region' } }
  const saved = { ...volume }
  const partial = alias.subarray(1)
  const shared = new Uint8Array(new SharedArrayBuffer(8))
  const fields = [volume, saved, {data: partial}, {data: shared}]
  releaseBuffers(fields)
  assert.equal(saved.data.byteLength, 0)
  assert.equal(volume.meta.id, 'any-region')
  assert.equal(shared.byteLength, 8)
  assert.deepEqual([...partial], [2,3,4])
  assert.doesNotThrow(() => releaseBuffers(fields))
})

const region = { fine: true, patches: [{ id: 'stone', center: [1, 2, 3], size: [3, 4, 5] }] }
const settings = {
  pose: { contact: [1, 2, 3], width: [1, 0, 0], beam: [0, 1, 0], seatingMm: 2 },
  patchId: 'stone', seed: 75, console: { mode: 0 }, windowMm: [10, 2, 8, -5],
}

test('saved contact keeps seating, manual motion and steering recompute it', () => {
  const engine = Object.assign(Object.create(FidelityEngine.prototype), {
    setSeed(seed) { this.seed = seed },
    draw(id, pose, controls, lesion, options) {
      assert.equal(this.seed, 75)
      assert.equal(id, 'exam')
      assert.equal(controls.mode, 0)
      assert.deepEqual(options.windowMm, settings.windowMm)
      assert.equal(options.fine, true)
      assert.deepEqual(lesion, { type: 5, patchId: 'stone', center: [1, 2, 3], size: [3, 4, 5] })
      return pose
    },
  })
  assert.equal(drawScan(engine, 'exam', region, { ...settings, interruptedReceiver: true }).seated.seatingMm, 2)
  assert.equal(engine.interruptedReceiver, true)
  assert.equal(drawScan(engine, 'exam', region, settings, { tilt: 2 }).seated.seatingMm, undefined)
  assert.equal(engine.interruptedReceiver, false)
  assert.equal(drawScan(engine, 'exam', region, settings, undefined, true).seated.seatingMm, undefined)
  assert.equal(settings.pose.seatingMm, 2)
  assert.throws(() => drawScan(engine, 'exam', region, { ...settings, patchId: 'missing' }), /Unknown regional patch/)
})

test('only fidelity studies install detail layers', () => {
  const assets = { body: {}, skins: [], patches: {}, details: [{}] }
  const baseline = { install(...args) { assert.deepEqual(args, ['x', assets.body, null, assets.skins, assets.patches]) } }
  const fidelity = Object.assign(Object.create(FidelityEngine.prototype), {
    installDetails(...args) { assert.deepEqual(args, ['x', assets.body, assets.skins, assets.patches, assets.details]) },
  })
  installRegion(baseline, 'x', assets)
  installRegion(fidelity, 'x', assets)
})
