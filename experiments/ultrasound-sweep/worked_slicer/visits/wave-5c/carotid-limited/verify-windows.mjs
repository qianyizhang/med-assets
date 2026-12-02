/** Verify the exact packed runtime with and without the registered mandibular return. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [player, declaration, proof, output] = process.argv.slice(2);
const { record } = JSON.parse(await readFile(declaration));
const oracle = JSON.parse(await readFile(proof));
const root = name => resolve(player, 'worked', name);
const imports = name => import(pathToFileURL(root(name)));
const { createScanPlane, prepareMeshShell, scanPixel } = await imports('mesh-slicer.js');
const { createBModeVolume, createMeshBModeRenderer } = await imports('mesh-bmode.js');
const { dopplerDecorator } = await imports('cases/vascular/wave5c-worked-doppler.js');
const { carotidRatios } = await imports('cases/vascular/wave5c-carotid-ratios.js');
const config = record.workedSlicer;
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const media = filename => root('cases/vascular/' + config.mediaRoot + filename);

const parts = {};
for (const part of config.parts.filter(source => !source.displayOnly)) {
  const raw = await readFile(media(part.file));
  assert.equal(hash(raw), part.sha256, part.id);
  const count = raw.readUInt32LE(0), size = raw.readUInt32LE(4);
  const positions = Float32Array.from({length: count * 3}, (_, i) =>
    raw.readFloatLE(8 + i * 4) * part.meshToVoxel[i % 3][i % 3]);
  const indices = Uint32Array.from({length: size * 3}, (_, i) => raw.readUInt32LE(8 + count * 12 + i * 4));
  const shell = prepareMeshShell(positions, indices);
  assert.equal(shell.status, 'ready', part.id);
  parts[part.id] = {...part, shell};
}
const raw = await readFile(media(oracle.barrier.file));
assert.equal(hash(raw), oracle.barrier.sha256);
const barrier = createBModeVolume(raw, {...oracle.barrier, offsetHu: 0, stepHu: 1});

const noop = () => {};
const canvas = {width: 500, height: 350};
const context = {canvas, save: noop, restore: noop, strokeRect: noop, fillRect: noop,
  fillText: noop, beginPath: noop, moveTo: noop, lineTo: noop, stroke: noop, drawImage: noop};
globalThis.document = {createElement() {
  const layer = {getContext: () => ({canvas: layer, createImageData: (width, height) =>
    ({data: new Uint8ClampedArray(width * height * 4)}), putImageData: noop})};
  return layer;
}};
const decorate = dopplerDecorator();
const render = createMeshBModeRenderer();
const signals = {}, windows = {}, measured = {};
const dot = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);
const probe = (result, plane, point) => {
  const delta = point.map((coordinate, i) => coordinate - plane.contact[i] * plane.mmPerUnit);
  assert.ok(Math.abs(dot(delta, plane.normal)) < 1e-5);
  const [col, row] = scanPixel(result.raster, [dot(delta, plane.width), dot(delta, plane.beam)]).map(Math.round);
  const index = row * result.raster.columns + col;
  return {signal: result.gray[index], rgb: Array.from(result.pixels.slice(index * 4, index * 4 + 3))};
};

for (const chapter of config.chapters.filter(entry => entry.doppler)) {
  const {station, colorOnly, expectedUnavailable} = chapter.doppler;
  const active = chapter.parts.flatMap(id => parts[id] ? [parts[id]] : []);
  const frame = chapter.evidenceFrame;
  const current = createScanPlane(chapter.pose, config.coordinates.voxelMm);
  const runtime = (plane, cut, shadow, overlay) => {
    const result = render(plane, cut, [], overlay, shadow);
    const signal = decorate({context, plane, result, chapter, frame, overlay}).evidence;
    return {signal, result};
  };
  const {signal} = runtime(current, active, chapter.shadow && barrier, true);
  signals[chapter.id] = {visit: record.id, side: station.side, segment: station.segment, ...signal};
  if (!expectedUnavailable) {
    assert.equal(signal.status, colorOnly ? 'color' : 'measured', chapter.id);
    assert.ok(signal.coloredPixels > 0, chapter.id);
    if (colorOnly) assert.equal(signal.measurements, null, chapter.id);
    else {
      const peak = Math.max(...station.waveform.map(([, velocity]) => velocity));
      assert.ok(Math.abs(signal.measurements.psvCmS - peak) < 0.0001, chapter.id);
      assert.ok(Math.abs(signal.measurements.edvCmS - station.waveform[0][1]) < 0.0001, chapter.id);
    }
    measured[chapter.id] = signal;
    continue;
  }
  assert.ok(chapter.shadow);
  const frames = chapter.poseTimeline.rows.map(values => ({...chapter.pose,
    ...Object.fromEntries(chapter.poseTimeline.fields.map((field, i) => [field, values[i]]))}));
  const evidence = oracle.chapters[chapter.id];
  let probes = 0;
  for (const [index, pose] of frames.entries()) {
    const plane = createScanPlane(pose, config.coordinates.voxelMm);
    for (const overlay of [false, true]) {
      const {signal: reading, result} = runtime(plane, active, barrier, overlay);
      assert.equal(reading.status, 'unavailable', `${chapter.id}/${index}/${overlay}`);
      assert.match(reading.reason, /Gate is obscured/);
      assert.equal(reading.measurements, null);
      assert.equal(reading.coloredPixels, 0);
      for (const point of evidence.frames[index].hiddenSamplesMm) {
        const {signal: gray, rgb} = probe(result, plane, point);
        assert.equal(gray, 0, chapter.id);
        assert.deepEqual(rgb, [0, 0, 0], chapter.id);
        probes++;
      }
    }
  }
  const unblocked = runtime(current, active, undefined, true);
  assert.equal(unblocked.signal.status, 'measured', chapter.id);
  assert.ok(unblocked.signal.coloredPixels > 0, chapter.id);
  assert.ok(probe(unblocked.result, current, oracle.gatedTargetMm).signal > 0);
  const missing = runtime(current, active.filter(part => part.id !== chapter.doppler.lumen), barrier, true);
  assert.equal(missing.signal.status, 'unavailable', chapter.id);
  assert.match(missing.signal.reason, /Lumen section unavailable/);
  const restored = runtime(current, active, barrier, true);
  assert.equal(restored.signal.status, 'unavailable', chapter.id);
  assert.match(restored.signal.reason, /Gate is obscured/);
  windows[chapter.id] = {frames: frames.length, probes, blocked: signal, samePoseBarrierRemoved: unblocked.signal,
    missingLumen: missing.signal, restored: restored.signal};
}

const ratios = carotidRatios(record.id, config.dopplerRatios, signals);
assert.equal(ratios.left, null);
assert.ok(Math.abs(ratios.right.value - 84 / 72) < 0.0001);
await writeFile(output, JSON.stringify({windows, measured, ratios}, null, 2) + '\n');
console.log('Native left distal shadow, both same-pose visibility controls, saved signal modes and ratio passed.');
