import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [bundle] = process.argv.slice(2);
const cpu = resolve(bundle, 'cpu');
const load = file => import(pathToFileURL(resolve(cpu, file)));
const { createScanPlane, prepareMeshShell, scanPixel, pointInSource } = await load('mesh-slicer.js');
const { fieldFromProbe } = await load('worked/tours/pregnancy/wave5d-pregnancy-scan.js');
const { createMeshBModeRenderer } = await load('worked/tours/pregnancy/wave5d-mid-bmode.js');

const render = createMeshBModeRenderer();
const visits = Object.fromEntries(['abnormal', 'normal', 'limited'].map(kind => [
  kind, JSON.parse(readFileSync(resolve(bundle, kind + '.json'))),
]));
const geometry = new Map();
for (const visit of Object.values(visits)) {
  for (const part of visit.parts) {
    if (geometry.has(part.id) || part.displayOnly) continue;
    const source = readFileSync(resolve(cpu, part.file));
    const vertices = source.readUInt32LE(0), faces = source.readUInt32LE(4);
    const points = Float32Array.from({length: vertices * 3}, (_, i) => source.readFloatLE(8 + i * 4));
    const triangles = Uint32Array.from({length: faces * 3}, (_, i) => source.readUInt32LE(8 + vertices * 12 + i * 4));
    const shell = prepareMeshShell(points, triangles);
    assert.equal(shell.status, 'ready', part.id);
    geometry.set(part.id, {...part, shell});
  }
}

function snap(visit, id, frame, { omit = [], replace = {}, overlay = true } = {}) {
  const chapter = visit.chapters.find(item => item.id === id);
  const assign = (base, table) => Object.assign({}, base,
    Object.fromEntries(table.fields.map((key, i) => [key, table.rows[frame][i]])));
  const plane = createScanPlane(assign(chapter.pose, chapter.poseTimeline), 1.5);
  const probe = assign(chapter.probeTimeline.base, chapter.probeTimeline);
  const within = fieldFromProbe(plane, probe);
  const active = new Set(chapter.parts);
  const parts = visit.parts.filter(item => active.has(item.id) && geometry.has(item.id) && !omit.includes(item.id))
    .map(item => replace[item.id] ? {...geometry.get(item.id), shell: geometry.get(replace[item.id]).shell}
      : geometry.get(item.id));
  return {plane, chapter, render: render(plane, parts, chapter.marks, overlay, null, null, {within})};
}

function pixelAt(render, point) {
  const [x, y] = scanPixel(render.raster, point).map(Math.round);
  const {columns, rows} = render.raster;
  if (x < 0 || x >= columns || y < 0 || y >= rows) return null;
  return {x, y, index: y * columns + x};
}

function pixelPartsNear(render, point) {
  const {x, y} = pixelAt(render, point);
  const {columns, rows} = render.raster;
  const names = [];
  for (let i = -1; i <= 1; i += 1) {
    for (let j = -1; j <= 1; j += 1) {
      if (x+i >= 0 && x+i < columns && y+j >= 0 && y+j < rows) names.push(render.partAt((y+j)*columns+x+i));
    }
  }
  return names;
}

function scanRuler(visit, id, mark) {
  const sample = snap(visit, id, 8);
  const reading = sample.render.calipers.get(mark);
  assert.equal(reading.status, 'measured', id + ': ' + (reading.reason ?? ''));
  const reference = visit.accuracy[id].calipers[mark].referenceSceneEndpointsMm;
  const candidate = reading.endpointsMm.map(point => pointInSource(sample.plane, point).map(value => 1.5 * value));
  const aligned = candidate.map((point, i) => Math.hypot(...point.map((value, j) => value-reference[i][j])));
  const reversed = candidate.map((point, i) => Math.hypot(...point.map((value, j) => value-reference[1-i][j])));
  const errors = Math.max(...aligned) <= Math.max(...reversed) ? aligned : reversed;
  assert(Math.max(...errors) <= .5);
  return {lengthMm: reading.lengthMm, physicalMarkerMm: candidate, endpointErrorsMm: errors};
}

const proof = {lesion: {}, rulers: {}, missingPorts: {}};
for (const id of ['insertion', 'omphalocele-sagittal']) {
  const chapter = visits.abnormal.accuracy[id];
  proof.lesion[id] = chapter.fourAnchors.map(({frame, labels}) => {
    const sample = snap(visits.abnormal, id, frame);
    return {frame, labels: Object.fromEntries(Object.entries(labels).map(([id, expected]) => {
      const exact = sample.render.partAt(pixelAt(sample.render, expected.cropPointMm).index);
      const nearby = pixelPartsNear(sample.render, expected.cropPointMm);
      assert(nearby.includes('wall-' + id), [sample.chapter.id, frame, id, nearby.join(', ')].join('/'));
      return [id, {originalPixel: expected.pixel, exact, nearbyLabel: true}];
    }))};
  });
  const overlay = snap(visits.abnormal, id, 8).render;
  const {columns, rows} = overlay.raster;
  writeFileSync(resolve(bundle, id + '-overlay.rgba'), overlay.pixels);
  const gray = snap(visits.abnormal, id, 8, {overlay: false}).render;
  writeFileSync(resolve(bundle, id + '-gray.rgba'), gray.pixels);
  proof.lesion[id + '-witnessDimensions'] = [columns, rows];
}
proof.rulers.neck = scanRuler(visits.abnormal, 'insertion', 'wall-neck');
for (const [kind, visit] of Object.entries(visits)) proof.rulers[kind] = scanRuler(visit, 'fluid', 'dvp');
const originalLine = structuredClone(visits.normal);
const [legacyMark] = originalLine.chapters.find(ch => ch.id === 'fluid').marks;
legacyMark.lineMm.point[0] = 0;
legacyMark.atMm = 0;
const oldResult = snap(originalLine, 'fluid', 8).render.calipers.get('dvp');
assert(oldResult.status === 'unavailable' || oldResult.lengthMm < 40);
proof.originalCenterRayNegative = oldResult;
for (const [kind, visit] of Object.entries(visits)) {
  const current = snap(visit, 'fluid', 8).render;
  writeFileSync(resolve(bundle, kind + '-fluid-overlay.rgba'), current.pixels);
}
const wrongRim = snap(visits.abnormal, 'insertion', 8, { replace: {'wall-wall-rim': 'wall-fetus'} });
assert.equal(wrongRim.render.calipers.get('wall-neck').status, 'unavailable');
proof.intactWallNegative = wrongRim.render.calipers.get('wall-neck');
for (const [visit, id, part, frame] of [[visits.abnormal, 'insertion', 'wall-membrane', 8],
  [visits.abnormal, 'omphalocele-sagittal', 'wall-bowel', 8], [visits.normal, 'fluid', 'wall-amniotic-cavity', 8]]) {
  const current = snap(visit, id, frame, {omit: [part]});
  assert(current.chapter.requiredParts.includes(part));
  assert.equal(current.render.sections.has(part), false);
  proof.missingPorts[id + '/' + part] = 'required section omitted';
}
const os = snap(visits.normal, 'mid-cervix', 8);
const expected = JSON.parse(readFileSync(resolve(bundle, 'relationships.json'))).fluidAndCervix;
assert(pixelPartsNear(os.render, expected.cervicalOsCropProjectionMm).includes('wall-cervical-canal'));
proof.visibleCervicalOs = expected.cervicalOsCropProjectionMm;
const control = snap(visits.normal, 'insertion', 8).render;
assert(control.sections.has('wall-native-cord'));
assert(!control.sections.has('wall-membrane') && !control.sections.has('wall-bowel'));
proof.normalControl = 'intact wall and native cord';
writeFileSync(resolve(bundle, 'cpu-playback.json'), JSON.stringify(proof, null, 2) + '\n');
