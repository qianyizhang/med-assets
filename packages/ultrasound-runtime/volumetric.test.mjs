import assert from 'node:assert/strict';
import {test} from 'node:test';
import {
  ContactSurface, cartesian, dot, entryAt, imageDepth, nativeDepth, orient,
  parsePackedMesh, point, polar, seeded,
} from './volumetric/index.js';

const pose = {contact: [0, 0, 0], width: [1, 0, 0], beam: [0, 1, 0],
  fieldWidthMm: 40, fieldDepthMm: 80, valid: true, gelFilmMm: .35};
function close(actual, expected) {
  assert.ok(Math.abs(actual - expected) < 1e-9, `${actual} differs from ${expected}`);
}

test('linear and curved probes preserve polar coordinates and physical aspect after orientation', () => {
  for (const probe of [pose, {...pose, lensRadiusMm: 38, sectorHalfAngleDeg: 36}]) {
    const rotated = orient(probe, {tilt: 19, rock: -31, rotate: 67});
    close(dot(rotated.width, rotated.beam), 0);
    close(dot(rotated.width, rotated.width), 1);
    close(dot(rotated.beam, rotated.beam), 1);
    const {u, d, e} = polar(rotated, point(rotated, -.42, 37, 2.1));
    close(u, -.42);
    close(d, 37);
    close(e, 2.1);
    const [width, top, height, left] = cartesian(rotated);
    close(width / height, 500 / 350);
    close(left, -width / 2);
    assert.ok(probe.lensRadiusMm ? top < 0 : top === 0);
  }
});

test('BVH finds the nearest skin, seats the face and inverts loaded depth', () => {
  const positions = Float32Array.of(-40, 0, -20, 40, 0, -20, 40, 0, 20, -40, 0, 20);
  const indices = Uint32Array.of(0, 1, 2, 0, 2, 3);
  const surface = new ContactSurface([{positions, indices}, {
    attributes: {position: {array: positions.map((value, i) => i % 3 === 1 ? value + 5 : value)}},
    index: {array: indices},
  }]);
  assert.deepEqual(surface.hit([0, -10, 0], [0, 1, 0]).contact, [0, 0, 0]);
  assert.equal(surface.hit([60, -10, 0], [0, 1, 0]), null);
  assert.equal(surface.hit([0, -10, 0], [0, 1, 0], 11).distance, 15);
  const seated = surface.seat(pose);
  assert.equal(seated.seatingMm, 0);
  const loaded = surface.profile({...seated, compression: 3});
  close(loaded.apertureFraction, 1);
  const entry = entryAt(loaded, 0, 0);
  for (const depth of [-4, 0, 7, 19, 40, 80]) {
    close(nativeDepth(imageDepth(depth, entry, loaded.film, loaded.loaded), entry, loaded.film, loaded.loaded), depth);
  }
});

test('packed mesh validation accepts unaligned views and rejects malformed payloads', () => {
  const buffer = new ArrayBuffer(57);
  const view = new DataView(buffer, 1);
  view.setUint32(0, 3, true);
  view.setUint32(4, 1, true);
  view.setFloat32(20, 1, true);
  view.setFloat32(36, 1, true);
  view.setUint32(48, 1, true);
  view.setUint32(52, 2, true);
  assert.deepEqual([...parsePackedMesh(view, 2, [1, 0, 0]).indices], [0, 1, 2]);
  assert.throws(() => parsePackedMesh(new Uint8Array(buffer, 1, 55)), /length/);
  view.setUint32(52, 3, true);
  assert.throws(() => parsePackedMesh(view), /index/);
  view.setFloat32(8, NaN, true);
  assert.throws(() => parsePackedMesh(view), /Nonfinite/);
});

test('scatter seeds produce reproducible, distinct sequences', () => {
  const sample = seed => Array.from({length: 20}, seeded(seed));
  assert.deepEqual(sample(8), sample(8));
  assert.notDeepEqual(sample(8), sample(9));
});
