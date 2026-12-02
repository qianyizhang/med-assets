import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const owner = resolve(process.argv[2]);
const load = path => import(pathToFileURL(resolve(owner, path)));
const {createScanPlane, prepareMeshShell, scanPixel, sectionSpans, sliceMeshShell} = await load('../../mesh-slicer.js');
const {fieldFromProbe, isAcquired, mMode, motionAt} = await load('wave5d-pregnancy-scan.js');
const {createMeshBModeRenderer} = await load('wave5d-mid-bmode.js');
const request = JSON.parse(readFileSync(process.argv[3], 'utf8'));
const meshes = new Map(request.meshes.map(({id, path, sha256, tissue, tint}) => {
  const raw = readFileSync(path);
  assert.equal(createHash('sha256').update(raw).digest('hex'), sha256);
  const buffer = Uint8Array.from(raw).buffer;
  const count = new Uint32Array(buffer, 0, 2)[0];
  const shell = prepareMeshShell(
    new Float32Array(buffer, 8, count * 3), new Uint32Array(buffer, 8 + count * 12),
  );
  assert.equal(shell.status, 'ready', id);
  return [id, {id, tissue, tint, shell}];
}));
const render = createMeshBModeRenderer();
const context = new Proxy({}, {get: (target, key) => target[key] ?? (() => {})});
const poseAt = (chapter, frame) => createScanPlane(chapter.poses[frame], request.mmPerUnit);
const output = {};

function readiness(chapter, frame) {
  const plane = poseAt(chapter, frame);
  const field = fieldFromProbe(plane, chapter.probePoses[frame]);
  const window = isAcquired(plane, chapter.acousticWindow, [0, 0, 0]);
  return {plane, field, within: (x, y) => field(x, y) && window(x, y)};
}

function rasterPoint(result, point) {
  const [x, y] = scanPixel(result.raster, point).map(Math.round);
  const index = y * result.raster.columns + x;
  return {
    gray: result.gray[index], rgb: [...result.pixels.slice(index * 4, index * 4 + 3)],
    acquiredPart: result.partAt(index),
  };
}

function shadowControl(chapter, parts, shadow) {
  const {plane, field, within} = readiness(chapter, chapter.evidenceFrame);
  const gray = render(plane, parts, [], false, null, null, {within});
  const grayHidden = shadow.hiddenSamples.map(sample => rasterPoint(gray, sample));
  const overlay = render(plane, parts, [], true, null, null, {within});
  const overlayHidden = shadow.hiddenSamples.map(sample => rasterPoint(overlay, sample));
  const visible = shadow.visibleSamples.map(sample => rasterPoint(overlay, sample));
  assert.ok(grayHidden.every(p => p.gray === 0 && p.rgb.every(value => value === 0)), chapter.id);
  assert.deepEqual(overlayHidden, grayHidden, chapter.id);
  assert.ok(visible.every(p => p.acquiredPart === 'thorax-fetus'), JSON.stringify(visible));
  assert.ok(visible.some(p => Math.max(...p.rgb) - Math.min(...p.rgb) > 12), JSON.stringify(visible));
  const restored = render(plane, parts, [], true, null, null, {within: field});
  const unmasked = shadow.hiddenSamples.map(sample => rasterPoint(restored, sample));
  assert.ok(unmasked.some(p => p.gray > 0 && p.acquiredPart === shadow.targetPart),
    JSON.stringify({id: chapter.id, target: shadow.targetPart, unmasked}));
  assert.deepEqual(chapter.marks, []);
  return {grayHidden, overlayHidden, visible, unmasked};
}

function signalControl(chapter, parts) {
  const {evidenceFrame: saved, mmode} = chapter;
  const timeline = chapter.poses.map((_, frame) => {
    const {plane, field, within} = readiness(chapter, frame);
    const movement = motionAt(chapter, frame);
    const pixels = render(plane, parts, [], false, null, null, {within, movement, movingPart: mmode.part});
    const result = mMode(context, chapter, frame, pixels, field);
    if (frame === saved && result.readout !== chapter.measurement) {
      const section = pixels.sections.get(mmode.part);
      const windows = sectionSpans(section, 'depth', mmode.lateralMm);
      const at = windows.flat().map(depth => [depth, rasterPoint(pixels, [mmode.lateralMm, depth]), field(mmode.lateralMm, depth)]);
      const pitch = pixels.raster.pitchMm;
      const neighborhood = [-2,-1,0,1,2,3].map(y => [-2,-1,0,1,2].map(x =>
        rasterPoint(pixels, [mmode.lateralMm + x*pitch, windows[0][0] + y*pitch]).acquiredPart));
      throw Error(JSON.stringify({result, mmode, windows, at, neighborhood}));
    }
    return result.evidence;
  });
  const final = timeline[saved];
  assert.deepEqual([final.status, final.cycles, final.seconds, final.bpm], ['measured', 3, 1.25, 144]);
  assert.ok(timeline.slice(10, -1).every(row => row.status === 'collecting'));
  assert.ok(timeline.some(row => row.movementMm < -.15) && timeline.some(row => row.movementMm > 4.3));
  const {plane, field} = readiness(chapter, saved);
  const dark = (x, y) => field(x, y) && Math.abs(x - mmode.lateralMm) > 1;
  const full = render(plane, parts, [], false, null, null, {within: field});
  const shifted = {...chapter, mmode: {...mmode, lateralMm: 23}};
  const wrongDepth = {...chapter, mmode: {...mmode, depthMm: mmode.depthMm - 3}};
  const negative = {
    offHeart: mMode(context, shifted, saved, full, field).evidence,
    wrongDepth: mMode(context, wrongDepth, saved, full, field).evidence,
    dark: mMode(context, chapter, saved,
      render(plane, parts, [], false, null, null, {within: dark}), dark).evidence,
    missing: mMode(context, chapter, saved, render(plane,
      parts.filter(part => part.id !== mmode.part), [], false, null, null, {within: field}), field).evidence,
  };
  assert.ok(Object.values(negative).every(row => row.status === 'unavailable'), JSON.stringify(negative));
  return {saved: final, timeline, negative};
}

for (const chapter of request.chapters) {
  const {id, evidenceFrame: saved, requiredParts} = chapter;
  const parts = requiredParts.map(key => meshes.get(key));
  const cuts = {};
  for (let frame = saved - 2; frame <= Math.min(saved + 2, chapter.frames - 1); frame += 1) {
    const plane = poseAt(chapter, frame);
    cuts[frame] = Object.fromEntries(parts.map(({id: key, shell}) =>
      [key, sliceMeshShell(shell, plane)]));
  }
  output[id] = {cuts};
  if (chapter.mmode) output[id].acquisition = signalControl(chapter, parts);
  if (request.shadows[id]) output[id].acquisition = shadowControl(chapter, parts, request.shadows[id]);
}
process.stdout.write(JSON.stringify(output));
