import assert from 'node:assert/strict';
import test from 'node:test';
import { placeExterior, reconstructExterior } from './exterior-binding.js';

const binding = { vertices: 3, faces: 1 };
function fixture() {
  const base = new ArrayBuffer(56);
  new Uint32Array(base, 0, 2).set([3, 1]);
  new Float32Array(base, 8, 9).set([0,0,0, 1,0,0, 0,1,0]);
  new Uint32Array(base, 44).set([0,1,2]);
  const field = new ArrayBuffer(112);
  new Uint8Array(field).set([69,88,84,49]);
  new Uint32Array(field, 4, 3).set([3,3,1]);
  new Uint32Array(field, 16, 3).set([2,0xffffffff,0xffffffff]);
  new DataView(field).setFloat64(28, 0.25, true);
  new Uint32Array(field, 100).set([0,2,0xffffffff]);
  return {base, field};
}

test('reindexes, displaces and restores independent face winding', () => {
  const {base, field} = fixture();
  const mesh = reconstructExterior(base, field, binding);
  assert.deepEqual([...new Float32Array(mesh, 8, 9)], [.25,1,0, 1,0,0, 0,0,0]);
  assert.deepEqual([...new Uint32Array(mesh, 44)], [0,2,1]);
});

test('rejects truncated, mismatched and out-of-range field data', () => {
  const {base, field} = fixture();
  assert.throws(() => reconstructExterior(base, field.slice(0, -4), binding), /dimensions/);
  assert.throws(() => reconstructExterior(base, field, {...binding, faces: 2}), /dimensions/);
  new DataView(field).setUint32(100, 3, true);
  assert.throws(() => reconstructExterior(base, field, binding), /triangle/);
  new DataView(field).setUint32(16, 3, true);
  assert.throws(() => reconstructExterior(base, field, binding), /anchor/);
});

test('places an unmodified topology in another RAS frame without mutating its source', () => {
  const { base } = fixture();
  const placed = placeExterior(base, [0,-1,0,4, 1,0,0,3, 0,0,1,2]);
  assert.deepEqual([...new Float32Array(placed, 8, 9)], [4,3,2, 4,4,2, 3,3,2]);
  assert.deepEqual([...new Uint32Array(placed, 44)], [0,1,2]);
  assert.deepEqual([...new Float32Array(base, 8, 3)], [0,0,0]);
  assert.throws(() => placeExterior(base, [1]), /placement/);
});
