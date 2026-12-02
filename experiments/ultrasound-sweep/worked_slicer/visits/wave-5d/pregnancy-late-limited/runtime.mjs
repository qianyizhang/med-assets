import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const owner = resolve(process.argv[2]);
const load = path => import(pathToFileURL(resolve(owner, path)));
const {createScanPlane, prepareMeshShell, scanPixel, sliceMeshShell} = await load('../../mesh-slicer.js');
const {fieldFromProbe, isAcquired} = await load('wave5d-pregnancy-scan.js');
const {createMeshBModeRenderer} = await load('wave5d-late-bmode.js');
const {estimateGrowth, showGrowth} = await load('wave5d-late-growth.js');
const {umbilicalSignal} = await load('wave5d-late-ua.js');
const request = JSON.parse(readFileSync(process.argv[3], 'utf8'));
const meshes = new Map(request.meshes.map(({id, path, sha256, tissue, tint}) => {
  const binary = readFileSync(path);
  assert.equal(createHash('sha256').update(binary).digest('hex'), sha256, id);
  const raw = Uint8Array.from(binary).buffer;
  const vertices = new Uint32Array(raw, 0, 2)[0];
  const shell = prepareMeshShell(
    new Float32Array(raw, 8, vertices * 3), new Uint32Array(raw, 8 + vertices * 12),
  );
  assert.equal(shell.status, 'ready', id);
  return [id, {id, tissue, tint, shell}];
}));
const render = createMeshBModeRenderer();
const context = new Proxy({}, {get: (target, key) => target[key] ?? (() => {})});
const planeAt = (chapter, frame) => createScanPlane(chapter.poses[frame], request.mmPerUnit);
const evidence = {};

function windowAt(chapter, frame) {
  const plane = planeAt(chapter, frame);
  const field = fieldFromProbe(plane, chapter.probePoses[frame]);
  const window = isAcquired(plane, chapter.acousticWindow, [0, 0, 0]);
  return {plane, field, within: (x, y) => field(x, y) && window(x, y)};
}

function pixelAt(result, point) {
  const [x, y] = scanPixel(result.raster, point).map(Math.round);
  const index = y * result.raster.columns + x;
  return {gray: result.gray[index], rgb: [...result.pixels.slice(index * 4, index * 4 + 3)],
    tissue: result.partAt(index)};
}

function shadowProbe(chapter, parts, witness) {
  assert.deepEqual(chapter.marks, []);
  const {plane, field, within} = windowAt(chapter, chapter.evidenceFrame);
  const gray = render(plane,parts,[],false,null,null,{within});
  const hidden = witness.hiddenSamples.map(point => pixelAt(gray, point));
  assert.ok(hidden.every(({gray,rgb}) => gray === 0 && rgb.every(value => value === 0)), chapter.id);
  const overlay = render(plane,parts,[],true,null,null,{within});
  const recheck = witness.hiddenSamples.map(point => pixelAt(overlay, point));
  assert.deepEqual(recheck, hidden, chapter.id);
  const visible = witness.visibleSamples.map(point => pixelAt(overlay, point));
  assert.ok(visible.some(({rgb}) => Math.max(...rgb) - Math.min(...rgb) > 12),
    JSON.stringify({chapter: chapter.id, visible}));
  const restored = render(plane,parts,[],true,null,null,{within: field});
  const unmasked = witness.hiddenSamples.map(point => pixelAt(restored, point));
  assert.ok(unmasked.some(({gray,rgb,tissue}) => gray > 0 && rgb.some(value => value > 12)
    && (chapter.id.startsWith('ac-') ? tissue === 'abdomen' : tissue === 'amniotic-cavity')),
    JSON.stringify({chapter: chapter.id, unmasked}));
  return {hidden, visible, unmasked};
}

function cavumContrast(result) {
  const {columns, rows, origin, pitchMm} = result.raster;
  const pixel = (x, y) => {
    const index = y * columns + x;
    return {pointMm: [(x - origin[0]) * pitchMm, (y - origin[1]) * pitchMm],
      gray: result.gray[index], tissue: result.partAt(index)};
  };
  const candidates = [];
  let cavumOwnedPixels = 0;
  for (let y = 0; y < rows; y++) {
    let start = -1;
    for (let x = 0; x < columns; x++) {
      if (result.partAt(y * columns + x) === 'cavum') {
        if (result.gray[y * columns + x] > 0) cavumOwnedPixels++;
        if (start < 0) start = x;
        continue;
      }
      if (start >= 3 && x - start >= 5 && x + 2 < columns) {
        const edge = [pixel(start - 1, y), pixel(x, y)];
        const background = [pixel(start - 3, y), pixel(x + 2, y)];
        const fluid = pixel(Math.floor((x + start - 1) / 2), y);
        const contrast = Math.min(...background.map(point => point.gray - fluid.gray));
        if (edge.concat(background).every(point => point.tissue === 'intracranial-tissue')
          && edge.every(point => point.gray >= fluid.gray + 8) && contrast >= 16) {
          candidates.push({row: y, spanPixels: x - start, edge, background, fluid, contrast});
        }
      }
      start = -1;
    }
  }
  candidates.sort((a,b) => b.spanPixels - a.spanPixels || b.contrast - a.contrast);
  const lines = [];
  for (const candidate of candidates) {
    if (lines.every(line => Math.abs(line.row - candidate.row) >= 2)) lines.push(candidate);
    if (lines.length === 3) break;
  }
  assert.equal(lines.length, 3, 'Saved grayscale must show dark cavum with two acquired tissue boundaries');
  assert.ok(cavumOwnedPixels > 0, 'Cavum must own acquired pixels after tissue compositing');
  return {cavumOwnedPixels, probes: lines, minimumBackgroundContrast: Math.min(...lines.map(line => line.contrast))};
}

function flow(chapter, parts) {
  const source = chapter.ua;
  const start = Math.floor(chapter.frames * .26);
  const timeline = chapter.poses.map((_, frame) => {
    const {plane, within} = windowAt(chapter, frame);
    const raster = render(plane,parts,[],false,null,null,{within});
    return umbilicalSignal(context,chapter,frame,plane,raster,within);
  });
  const saved = timeline[chapter.evidenceFrame];
  assert.equal(saved.readout,chapter.measurement);
  assert.ok(timeline.slice(start).every(({evidence,available}) => !available &&
    evidence.reason === 'interrupted-envelope' && evidence.status === 'unavailable' &&
    evidence.angleDeg <= 60 && evidence.gate.planeErrorMm <= 1e-4 &&
    !('psv' in evidence) && !('edv' in evidence)));
  const frame = chapter.evidenceFrame;
  const {plane,field} = windowAt(chapter,frame);
  const raster = render(plane,parts,[],false,null,null,{within:field});
  const altered = (extra) => umbilicalSignal(context,
    {...chapter,ua:{...source,...extra}},frame,plane,raster,field).evidence;
  const dotShift = (point, vector, n) => point.map((value,i) => value + vector[i] * n);
  const negatives = {
    offPlane: altered({gateVoxel:dotShift(source.gateVoxel,plane.normal,1)}),
    noLumen: altered({artery:'missing'}),
    wrongAngle: altered({centerlineVoxel:[source.gateVoxel,dotShift(source.gateVoxel,plane.width,1)]}),
    aliased: altered({prfHz:100}),
    outsideArtery: altered({gateVoxel:dotShift(source.gateVoxel,plane.width,2.8)}),
  };
  for (const [key,row] of Object.entries(negatives)) {
    assert.equal(row.status,'unavailable',key);
    assert.notEqual(row.reason,'interrupted-envelope',key);
  }
  const dark = (x,y) => field(x,y) && Math.abs(x) > 1;
  const masked = render(plane,parts,[],false,null,null,{within:dark});
  negatives.obscured = umbilicalSignal(context,chapter,frame,plane,masked,dark).evidence;
  assert.equal(negatives.obscured.reason,'arterial-gate-obscured');
  return {saved:saved.evidence, timeline:timeline.map(row => row.evidence), negatives};
}

for (const chapter of request.chapters) {
  const {id,evidenceFrame:saved} = chapter;
  // Match the production renderer: filter configured parts without reordering them.
  const parts = [...meshes.values()].filter(part => chapter.parts.includes(part.id));
  const cuts = {};
  for (let frame = saved - 1; frame <= Math.min(saved + 1, chapter.frames - 1); frame += 1) {
    const plane = planeAt(chapter, frame);
    cuts[frame] = Object.fromEntries(parts.map(({id:key,shell}) => [key,sliceMeshShell(shell,plane)]));
  }
  const {plane,within} = windowAt(chapter,saved);
  const raster = render(plane,parts,chapter.marks,false,null,null,{within});
  const calipers = Object.fromEntries(raster.calipers);
  for (const mark of chapter.marks) {
    const measured = calipers[mark.id];
    assert.equal(measured.status,'measured',JSON.stringify({id,measured}));
    assert.equal(`${mark.label} ${(measured.perimeterMm ?? measured.lengthMm).toFixed(1)} mm`,
      chapter.measurement,id);
  }
  evidence[id] = {cuts,calipers};
  if (id === 'biometry-head') evidence[id].grayCavum = cavumContrast(raster);
  if (request.shadows[id]) evidence[id].shadow = shadowProbe(chapter,parts,request.shadows[id]);
  if (chapter.ua) evidence[id].extension = flow(chapter,parts);
  if (request.growth.chapter === id) {
    const {readout,evidence:chart} = showGrowth(context,raster.raster,estimateGrowth(request.growth,entry => {
      if (!entry) return null;
      const [key,mark] = entry;
      const row = evidence[key]?.calipers?.[mark];
      return row?.perimeterMm ?? row?.lengthMm ?? null;
    }));
    assert.equal(readout,chapter.measurement);
    assert.ok(chart.inputsMm.hc && chart.inputsMm.fl);
    assert.equal(chart.inputsMm.ac,null);
    assert.equal(chart.currentGrams,null);
    assert.equal(chart.priorGrams,1205);
    evidence[id].extension = chart;
  }
}
process.stdout.write(JSON.stringify(evidence));
