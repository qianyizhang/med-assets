import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [visitPath, scratch, output] = process.argv.slice(2);
const load = path => import(pathToFileURL(resolve(scratch, path)));
const { createScanPlane, prepareMeshShell, scanPixel, sectionSpans } = await load('mesh-slicer.js');
const { fieldFromProbe, motionAt, mMode, pregnancyCaliper } = await load('worked/tours/pregnancy/wave5d-pregnancy-scan.js');
const { nuchalMeasurement } = await load('worked/tours/pregnancy/wave5d-first-nuchal.js');
const { createMeshBModeRenderer } = await load('worked/tours/pregnancy/wave5d-pregnancy-bmode.js');
const config = JSON.parse(readFileSync(visitPath)).record.workedSlicer;
const bodies = new Map(config.parts.filter(part => !part.displayOnly).map(part => {
  const raw = readFileSync(resolve(scratch, part.file));
  const vertices = raw.readUInt32LE(0), triangles = raw.readUInt32LE(4);
  const p = Float32Array.from({length: vertices * 3}, (_, index) => raw.readFloatLE(8 + index * 4));
  const f = Uint32Array.from({length: triangles * 3}, (_, index) => raw.readUInt32LE(8 + vertices * 12 + index * 4));
  const shell = prepareMeshShell(p, f);
  assert.equal(shell.status, 'ready', part.id);
  return [part.id, {...part, shell}];
}));

const chapter = id => config.chapters.find(item => item.id === id);
const framePose = (base, {fields, rows}, frame) => ({
  ...base, ...Object.fromEntries(fields.map((key, i) => [key, rows[frame][i]])),
});
const mode = createMeshBModeRenderer();
const noop = () => {};
const context = Object.fromEntries(['save', 'restore', 'beginPath', 'moveTo', 'lineTo', 'stroke',
  'fillRect', 'fillText', 'strokeRect'].map(name => [name, noop]));
function sample(ch, frame, missing = [], visible = () => true, motion = motionAt(ch, frame)) {
  const plane = createScanPlane(framePose(ch.pose, ch.poseTimeline, frame), config.coordinates.voxelMm);
  const withinProbe = fieldFromProbe(plane, framePose(ch.probeTimeline.base, ch.probeTimeline, frame));
  const within = (x, y) => withinProbe(x, y) && visible(x, y);
  const parts = ch.parts.filter(id => !missing.includes(id) && bodies.has(id)).map(id => bodies.get(id));
  const result = mode(plane, parts, ch.marks, true, null, null, {within, movement: motion, movingPart: ch.mmode?.part});
  return {result, within};
}

const heart = chapter('first-mmode');
const first = Math.floor(heart.frames * .26);
const cardiac = [];
for (let frame = first; frame < heart.frames; frame += 1) {
  const {result, within} = sample(heart, frame);
  const signal = mMode(context, heart, frame, result, within);
  assert.equal(signal.evidence.status, frame === heart.evidenceFrame ? 'measured' : 'collecting', String(frame));
  cardiac.push({frame, ...signal.evidence});
}
const final = cardiac.at(-1);
assert.deepEqual([final.cycles, final.seconds, final.bpm], [3, 1.2, 150]);

// Analytic extrema of the authored harmonic after pinning its zero at the
// saved frame. Check continuous extrema in addition to the discrete sweep.
const phase = (.24 - Math.sqrt(.24 ** 2 + 8 * .11 ** 2)) / .44;
const size = Math.sqrt(1 - phase ** 2) * (.24 - .11 * phase);
const bounds = [.24 - size, .24 + size].map(value => value * heart.mmode.motionScaleMm);
assert(bounds[0] < 0 && bounds[1] > 0);
const extrema = bounds.map(movement => {
  const {result, within} = sample(heart, heart.evidenceFrame, [], () => true, movement);
  const front = sectionSpans(result.sections.get(heart.mmode.part), 'depth', heart.mmode.lateralMm)[0][0];
  const fetalSpan = sectionSpans(result.sections.get('fetus'), 'depth', heart.mmode.lateralMm);
  assert(Math.abs(front - heart.mmode.depthMm - movement) < 1e-5);
  assert(fetalSpan.some(([start, stop]) => front > start && front < stop));
  assert(within(heart.mmode.lateralMm, front));
  return {movementMm: movement, interfaceDepthMm: front, fetalSpan};
});

const negatives = {};
for (const [name, definition, missing, visible] of [
  ['off-heart', {...heart, mmode: {...heart.mmode, lateralMm: 12}}, [], () => true],
  ['wrong-depth', {...heart, mmode: {...heart.mmode, depthMm: 2}}, [], () => true],
  ['missing-interface', heart, [heart.mmode.part], () => true],
  ['dark-interface', heart, [], (_, y) => y < heart.mmode.depthMm - 2],
  ['clipped-motion', heart, [], (_, y) => y < heart.mmode.depthMm + .5],
]) {
  const {result, within} = sample(definition, heart.evidenceFrame, missing, visible);
  const evidence = mMode(context, definition, heart.evidenceFrame, result, within).evidence;
  assert.equal(evidence.status, 'unavailable', name);
  negatives[name] = evidence;
}

const nuchal = chapter('nt');
const {result, within} = sample(nuchal, nuchal.evidenceFrame);
const [mark] = nuchal.marks;
const paths = Object.fromEntries(
  ['nuchal-fluid', 'posterior-skin', 'amnion'].map(part => [part, sectionSpans(result.sections.get(part), 'depth', 0)]),
);
const edges = pregnancyCaliper(result.sections.get(mark.part), mark, null, within);
assert(Math.abs(edges.lengthMm - 4.5) < .005);
assert(paths['nuchal-fluid'][0][1] + .1 < paths['posterior-skin'][0][1]);
assert(paths['posterior-skin'][0][1] + .4 < paths.amnion[0][0]);

const nuchalStatus = nuchalMeasurement(nuchal, nuchal.marks, result, within, [0, 0, 0]);
assert.equal(nuchalStatus.evidence.status, 'measured');
assert(nuchalStatus.evidence.clearanceMm > 3);

function checkNuchal(label, definition = nuchal, missing = []) {
  const {result, within} = sample(definition, nuchal.evidenceFrame, missing);
  const test = nuchalMeasurement(definition, definition.marks, result, within, [0, 0, 0]);
  assert.equal(test.evidence.status, 'unavailable', label);
  assert.equal(result.calipers.get('nt').status, 'unavailable', label);
  return test.evidence;
}

function withShift(key, displacement, check) {
  const original = bodies.get(key);
  const {positions, indices} = original.shell;
  const moved = positions.map((position, index) => position + displacement[index % 3] / config.coordinates.voxelMm);
  const shell = prepareMeshShell(moved, indices);
  bodies.set(key, {...original, shell});
  try {return check();}
  finally {bodies.set(key, original);}
}

const limbChecks = {};
for (const [index, part] of ['right-arm', 'left-arm', 'right-leg', 'left-leg'].entries()) {
  const section = chapter(`limb-${index}`);
  const {result} = sample(section, section.evidenceFrame);
  assert(section.requiredParts.includes(part));
  assert.equal(result.sections.get(part).status, 'section');
  const shown = result.gray.reduce((count, _, i) => count + Number(result.partAt(i) === part), 0);
  assert(shown > 100, part);
  limbChecks[part] = {savedFrame: section.evidenceFrame, visiblePixels: shown};
}
const placental = chapter('first-placenta');
const placentalResult = sample(placental, placental.evidenceFrame).result;
const canal = placentalResult.sections.get('cervical-canal');
assert.equal(canal.status, 'section');
const offset = [0, 1.0, -36.36].map((value, axis) => value - placental.pose.contact[axis] * config.coordinates.voxelMm);
const project = axis => axis.reduce((sum, value, index) => sum + value * offset[index], 0);
const os = [project(placental.pose.width), project(placental.pose.beam)];
const [column, line] = scanPixel(placentalResult.raster, os).map(Math.round);
const {columns} = placentalResult.raster;
assert.equal(placentalResult.partAt(line * columns + column), 'cervical-canal');
assert(placentalResult.gray[line * columns + column] > 8);
const internalOs = {savedFrame: placental.evidenceFrame, cropPointMm: os, pixel: [column, line]};

const angle = Math.PI / 12;
const oblique = structuredClone(nuchal);
for (const field of ['poseTimeline', 'probeTimeline']) {
  oblique[field].rows[nuchal.evidenceFrame][1] = [Math.sin(angle), 0, Math.cos(angle)];
}
const nuchalNegatives = {
  missingAmnion: checkNuchal('missing amnion', nuchal, ['amnion']),
  missingSkin: checkNuchal('missing skin', nuchal, ['posterior-skin']),
  loadedOffPlane: withShift('amnion', [20, 0, 0], () => checkNuchal('loaded amnion off the saved plane')),
  loadedFartherAway: withShift('amnion', [0, -1.7, 0], () => checkNuchal('loaded amnion too far from skin')),
  loadedTooClose: withShift('amnion', [0, 3.05, 0], () => checkNuchal('loaded amnion too close to skin')),
  misplacedSkin: withShift('posterior-skin', [0, -1, 0], () => checkNuchal('loaded skin displaced from fluid')),
  oblique: checkNuchal('oblique NT', oblique),
};
writeFileSync(output, JSON.stringify({pass: true, cardiac, extrema, negatives, limbs: limbChecks, internalOs,
  nuchal: {paths, edges, status: nuchalStatus.evidence, negatives: nuchalNegatives, frame: nuchal.evidenceFrame}},
  null, 2) + '\n');
