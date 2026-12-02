import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const owner = resolve(process.argv[2]);
const load = path => import(pathToFileURL(resolve(owner, path)));
const slicer = await load('../../mesh-slicer.js');
const scan = await load('wave5d-pregnancy-scan.js');
const mode = await load('wave5d-pregnancy-bmode.js');
const {createScanPlane, prepareMeshShell, scanPixel, sliceMeshShell} = slicer;
const {fieldFromProbe, isAcquired, mMode, motionAt, pregnancyCaliper} = scan;
const request = JSON.parse(readFileSync(process.argv[3], 'utf8'));
const meshes = new Map(request.meshes.map(({id, path, sha256, tissue, tint}) => {
  const raw = readFileSync(path);
  assert.equal(createHash('sha256').update(raw).digest('hex'), sha256);
  const buffer = Uint8Array.from(raw).buffer;
  const vertexCount = new Uint32Array(buffer, 0, 2)[0];
  const shell = prepareMeshShell(
    new Float32Array(buffer, 8, vertexCount * 3), new Uint32Array(buffer, 8 + vertexCount * 12),
  );
  assert.equal(shell.status, 'ready', id);
  return [id, {id, tissue, ...(tint && {tint}), shell}];
}));
const noop = () => {};
const context = new Proxy({}, {get: (target, key) => target[key] ?? noop});
const render = mode.createMeshBModeRenderer();
const poseAt = (chapter, frame) => createScanPlane(chapter.poses[frame], request.mmPerUnit);
const result = {};
for (const chapter of request.chapters) {
  const {id, evidenceFrame: saved, requiredParts, marks, mmode} = chapter;
  const parts = requiredParts.map(key => meshes.get(key));
  const cuts = {};
  for (let frame = saved - 2; frame <= Math.min(saved + 2, chapter.frames - 1); frame += 1) {
    const plane = poseAt(chapter, frame);
    cuts[frame] = Object.fromEntries(parts.map(({id: key, shell}) =>
      [key, sliceMeshShell(shell, plane)]));
  }
  const plane = poseAt(chapter, saved);
  const field = fieldFromProbe(plane, chapter.probePoses[saved]);
  const window = isAcquired(plane, chapter.acousticWindow, [0, 0, 0]);
  const within = (x, y) => field(x, y) && window(x, y);
  const calipers = Object.fromEntries(marks.map(mark =>
    [mark.id, pregnancyCaliper(cuts[saved][mark.part], mark, null, within)]));
  if (id === 'crl') {
    assert.equal(calipers.crl.status, 'measured');
    assert.equal(scan.datingFromCaliper(chapter.dating, new Map(Object.entries(calipers))),
      chapter.measurement);
  }
  result[id] = {cuts, calipers};
  if (checkShadow(chapter, result[id], plane, parts, field, within)) continue;
  if (!mmode) continue;
  const captures = chapter.poses.map((pose, frame) => {
    const section = createScanPlane(pose, request.mmPerUnit);
    const aperture = fieldFromProbe(section, chapter.probePoses[frame]);
    const shift = motionAt(chapter, frame);
    const raster = render(section, parts, [], false, null, null, {
      within: aperture, movement: shift, movingPart: mmode.part,
    });
    const signal = mMode(context, chapter, frame, raster, aperture);
    if (frame === saved) assert.equal(signal.readout, chapter.measurement);
    return signal.evidence;
  });
  const complete = captures[saved];
  assert.equal(complete.status, 'measured', JSON.stringify(complete));
  assert.deepEqual([complete.cycles, complete.seconds, complete.bpm], [3, 1.2, 150]);
  assert.ok(captures.slice(10, -1).every(row => row.status === 'collecting'));
  assert.ok(captures.some(row => row.movementMm < -.15) && captures.some(row => row.movementMm > 4.3));
  const dark = (x, y) => field(x, y) && Math.abs(x - mmode.lateralMm) > 1;
  const full = render(plane, parts, [], false, null, null, {within: field});
  const shifted = {...chapter, mmode: {...mmode, lateralMm: 8}};
  const wrongDepth = {...chapter, mmode: {...mmode, depthMm: mmode.depthMm + 1.5}};
  const negative = {
    offHeart: mMode(context, shifted, saved, full, field).evidence,
    wrongDepth: mMode(context, wrongDepth, saved, full, field).evidence,
    dark: mMode(context, chapter, saved,
      render(plane, parts, [], false, null, null, {within: dark}), dark).evidence,
    missing: mMode(context, chapter, saved, render(plane,
      parts.filter(part => part.id !== mmode.part), [], false, null, null, {within: field}), field).evidence,
  };
  assert.ok(Object.values(negative).every(row => row.status === 'unavailable'));
  result[id].acquisition = {saved: complete, timeline: captures, negative};
}
process.stdout.write(JSON.stringify(result));

function checkShadow(chapter, entry, plane, parts, field, within) {
  const shadows = request.shadows[chapter.id];
  if (!shadows) return false;
  assert.deepEqual(entry.calipers, {}, 'Failed NT view must withhold calipers');
  const sample = (raster, point) => {
    const [x, y] = scanPixel(raster.raster, point).map(Math.round);
    const index = y * raster.raster.columns + x;
    return {gray: raster.gray[index], rgb: [...raster.pixels.slice(index * 4, index * 4 + 3)]};
  };
  const limited = render(plane, parts, [], true, null, null, {within});
  const hidden = shadows.hiddenSamples.map(point => sample(limited, point));
  const visible = shadows.visibleSamples.map(point => sample(limited, point));
  assert.ok(hidden.every(({gray, rgb}) => gray === 0 && rgb.every(n => n === 0)), chapter.id);
  assert.ok(visible.every(({gray}) => gray > 8), JSON.stringify(visible));
  assert.ok(visible.some(({rgb}) => Math.max(...rgb) - Math.min(...rgb) > 12), JSON.stringify(visible));
  const control = render(plane, parts, [], true, null, null, {within: field});
  const removedMask = shadows.hiddenSamples.map(point => sample(control, point));
  assert.ok(removedMask.every(({gray}) => gray > 8), JSON.stringify(removedMask));
  entry.acquisition = {hidden, visible, removedMask};
  return true;
}
