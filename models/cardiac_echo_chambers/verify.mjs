import { singlePackageAsset } from '../../tools/package-record.mjs';
import assert from 'node:assert/strict';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {heartFrame, heartSection} from '../../experiments/ultrasound-sweep/cardiac/heart-geometry.js';
import {CARDIAC_VIEWS, directedPlane, probePlane} from '../../experiments/ultrasound-sweep/cardiac/heart-poses.js';
import {largestContour, polygonArea} from '../../experiments/ultrasound-sweep/cardiac/heart-slice.js';
import {diskTrace, diskVolume, fractionalChange} from '../../experiments/ultrasound-sweep/cardiac/measure/calculations.js';
import {chamberTrace} from '../../experiments/ultrasound-sweep/cardiac/measure/sections.js';
import {chapters, sample} from '../../experiments/ultrasound-sweep/cases/echo/playable.js';
import {createScanPlane, prepareMeshShell, sliceMeshShell} from '../../packages/ultrasound-runtime/mesh-slicer.js';
import {annularRings, diameterRing, registeredEchoParts} from './motion.mjs';
import {build, packMesh, sha256} from './rebuild.mjs';

const PHASES = [0, 0.18, 0.35, 0.52];
const NATIVE_NAMES = {
  LV: 'lv', LA: 'la', RV: 'rv', RA: 'ra', LVOT: 'lvot', RVOT: 'rvot',
  Ao: 'aorta', Arch: 'aortic-arch', DescAo: 'descending-aorta', PA: 'pulmonary-artery',
  RPA: 'right-pulmonary-artery', IVC: 'ivc', SVC: 'svc',
};
const BRANCHES = ['brachiocephalic', 'left-common-carotid', 'left-subclavian'];
const MUSCLES = ['left-anterior-papillary', 'left-posterior-papillary', 'right-papillary'];
const DISTANCE_LIMIT_MM = 0.5;
const distance = (a, b) => Math.hypot(...a.map((value, i) => value - b[i]));
const mean = (points) => points[0].map((_, i) => points.reduce((sum, point) => sum + point[i], 0) / points.length);

function unpackMesh(bytes) {
  const n = bytes.readUInt32LE(0) * 3;
  const triangles = bytes.readUInt32LE(4) * 3;
  assert.equal(bytes.length, 8 + 4 * (n + triangles));
  const positions = Float32Array.from({length: n}, (_, i) => bytes.readFloatLE(8 + i * 4));
  const indices = Uint32Array.from({length: triangles}, (_, i) => bytes.readUInt32LE(8 + (n + i) * 4));
  return {positions, indices};
}

function section(parts, plane) {
  // Both slicers include geometric contours outside the acoustic sector for
  // this oracle. Move the crop only, not the plane, to include every loop.
  const shift = 300;
  const scan = createScanPlane({
    contact: plane.world(0, -shift), width: plane.right, beam: plane.down,
    fieldWidthMm: 1200, fieldDepthMm: 900,
  }, 1);
  return (name) => {
    const result = sliceMeshShell(parts.get(name), scan);
    assert.notEqual(result.status, 'unavailable', name + ' ' + result.reason);
    return result.loops.map((loop) => loop.map(([x, y]) => [x, y - shift]));
  };
}

function readyMesh(mesh, name) {
  const prepared = prepareMeshShell(mesh.positions, mesh.indices);
  assert.equal(prepared.status, 'ready', [name, prepared.reason].join(' '));
  assert.equal(prepared.componentCount, 1, name);
  return prepared;
}

const edges = (loops) => loops.flatMap((loop) => loop.map((point, i) => [point, loop[(i + 1) % loop.length]]));

function p95Edges(from, to) {
  if (!from.length || !to.length) return from.length === to.length ? 0 : null;
  const lines = to.map(([[x, y], end]) => {
    const dx = end[0] - x;
    const dy = end[1] - y;
    return [x, y, dx, dy, dx * dx + dy * dy];
  });
  const distances = [];
  for (const [point, next] of from) {
    const steps = Math.max(1, Math.ceil(distance(point, next) / 0.5));
    for (let j = 0; j < steps; j += 1) {
      const x = point[0] + (next[0] - point[0]) * j / steps;
      const y = point[1] + (next[1] - point[1]) * j / steps;
      let closest = Infinity;
      for (const [lx, ly, dx, dy, norm] of lines) {
        const ix = x - lx;
        const iy = y - ly;
        const t = norm ? Math.max(0, Math.min(1, (ix * dx + iy * dy) / norm)) : 0;
        closest = Math.min(closest, (ix - t * dx) ** 2 + (iy - t * dy) ** 2);
      }
      distances.push(Math.sqrt(closest));
    }
  }
  distances.sort((a, b) => a - b);
  return distances[Math.ceil(distances.length * 0.95) - 1];
}

const p95Between = (from, to) => p95Edges(edges(from), edges(to));
const subtract = (a, b) => a.map((x, i) => x - b[i]);
const determinant = (a, b) => a[0] * b[1] - a[1] * b[0];

function occupied(loops, [x, y]) {
  return loops.some((loop) => {
    let inside = false;
    for (let i = 0, j = loop.length - 1; i < loop.length; j = i++) {
      const [ax, ay] = loop[i];
      const [bx, by] = loop[j];
      if ((ay > y) !== (by > y) && x < ax + (bx - ax) * (y - ay) / (by - ay)) inside = !inside;
    }
    return inside;
  });
}

function exposedUnionEdges(loops) {
  // A pair of analytical AV caps shares one rim. The actual acoustic
  // fluid-to-tissue boundary is the union of occupied blood regions, with
  // interior or coincident interfaces suppressed on both sides.
  const all = edges(loops);
  return all.flatMap(([a, b]) => {
    const dir = subtract(b, a);
    const length = Math.hypot(...dir);
    if (length < 1e-5) return [];
    const splits = [0, 1];
    for (const [p, q] of all) {
      const across = subtract(q, p);
      const cross = determinant(dir, across);
      if (Math.abs(cross) < 1e-8) continue;
      const delta = subtract(p, a);
      const t = determinant(delta, across) / cross;
      const u = determinant(delta, dir) / cross;
      if (t > 0 && t < 1 && u >= 0 && u <= 1) splits.push(t);
    }
    splits.sort((x, y) => x - y);
    const point = (t) => a.map((x, i) => x + t * dir[i]);
    return splits.slice(1).flatMap((end, i) => {
      const start = splits[i];
      if ((end - start) * length < 1e-5) return [];
      const [x, y] = point((start + end) * 0.5);
      const ox = 0.002 * dir[1] / length;
      const oy = -0.002 * dir[0] / length;
      return occupied(loops, [x + ox, y + oy]) === occupied(loops, [x - ox, y - oy])
        ? [] : [[point(start), point(end)]];
    });
  });
}

function compareSection(cut, reference) {
  const valid = (loops) => loops.filter((loop) => polygonArea(loop) > 0.00001);
  const results = {};
  function compare(id, attempt, source) {
    const a = valid(attempt);
    const b = valid(source);
    if (a.length || b.length) {
      results[id] = {sourceToPackedMm: p95Between(b, a), packedToSourceMm: p95Between(a, b)};
    }
  }
  for (const [label, port] of Object.entries(NATIVE_NAMES)) {
    for (const layer of ['wall', 'lumen']) {
      const name = port + '-' + layer;
      compare(name, cut(name), reference.chambers[label][layer]);
    }
  }
  for (const layer of ['wall', 'lumen']) {
    compare('arch-branches-' + layer, BRANCHES.flatMap((name) => cut(name + '-' + layer)),
      reference.chambers['Arch branches'][layer]);
  }
  compare('papillary-muscles', MUSCLES.flatMap(cut), reference.muscleCuts);
  const exceedsLimit = (part) => Object.values(results[part] ?? {}).some((value) => value === null || value > DISTANCE_LIMIT_MM);
  if (exceedsLimit('rv-lumen') || exceedsLimit('ra-lumen')) {
    const packed = exposedUnionEdges(valid(['rv-lumen', 'ra-lumen'].flatMap(cut)));
    const frozen = exposedUnionEdges(valid([...reference.chambers.RV.lumen, ...reference.chambers.RA.lumen]));
    results['right-heart-exposed-lumen'] = {
      sourceToPackedMm: p95Edges(frozen, packed), packedToSourceMm: p95Edges(packed, frozen),
    };
  }
  return results;
}

function ringIntersections(ring, plane) {
  const hits = [];
  for (let i = 0; i < ring.length; i += 1) {
    const a = ring[i];
    const b = ring[(i + 1) % ring.length];
    const da = plane.distance(a);
    const db = plane.distance(b);
    if (Math.abs(da) < 1e-8) hits.push(plane.section(a));
    if (da * db < 0) hits.push(plane.section(a.map((v, j) => v + (b[j] - v) * da / (da - db))));
  }
  return hits;
}

function chamberAnnulus(mesh, chamber) {
  const {positions} = mesh;
  const start = chamber.endsWith('V') ? positions.length - 132 : 0;
  return Array.from({length: 44}, (_, i) => Array.from(positions.subarray(start + i * 3, start + i * 3 + 3)));
}

function traceEndpoints(meshes, phase, view, chamber) {
  const plane = probePlane(0, view);
  const name = chamber.toLowerCase() + '-lumen';
  const base = mean(ringIntersections(chamberAnnulus(meshes.get(name), chamber), plane));
  const candidate = diskTrace(largestContour(section(meshes, plane)(name)), base);
  const reference = chamberTrace(phase, view, chamber);
  assert.ok(candidate && reference, view + ' ' + chamber);
  const endpoints = {
    baseMm: distance(candidate.base, reference.base),
    apexMm: distance(candidate.tip, reference.tip),
    allDiskEndpointsMm: candidate.segments.map((line, i) =>
      line.map((point, j) => distance(point, reference.segments[i][j]))),
  };
  return {candidate, reference, endpoints};
}

function diameterEndpoints(loops, endpoints) {
  const [a, b] = endpoints;
  const ax = b[0] - a[0];
  const ay = b[1] - a[1];
  const length = Math.hypot(ax, ay);
  const points = [];
  for (const loop of loops) {
    for (let i = 0; i < loop.length; i += 1) {
      const p = loop[i];
      const q = loop[(i + 1) % loop.length];
      const signed = (x) => (x[0] - a[0]) * ay - (x[1] - a[1]) * ax;
      const da = signed(p);
      const db = signed(q);
      if (da > 0 !== db > 0) points.push(p.map((v, j) => v + (q[j] - v) * da / (da - db)));
    }
  }
  if (points.length < 2) return {lengthMm: null, errorsMm: [null, null], endpoints: []};
  const result = endpoints.map((point) => points.reduce((closest, p) =>
    distance(p, point) < distance(closest, point) ? p : closest));
  return {lengthMm: distance(...result), sourceLengthMm: length, errorsMm: result.map((p, i) => distance(p, endpoints[i])),
    endpoints: result, sourceEndpoints: endpoints};
}

function checkDiameter(meshes, plane, name, ring) {
  const ref = ringIntersections(ring, plane);
  assert.equal(ref.length, 2, name);
  return diameterEndpoints(section(meshes, plane)(name), ref);
}

const out = process.argv[2];
if (!out || process.argv.length !== 3) throw new Error('Usage: node verify.mjs <output-directory>');
const output = resolve(out);
const replay = join(output, 'replay');
mkdirSync(output, {recursive: true});
build(replay);
const original = import.meta.dirname;
const record = singlePackageAsset(JSON.parse(readFileSync(join(original, 'asset.record.json'))));
assert.deepEqual(readFileSync(join(original, 'asset.record.json')), readFileSync(join(replay, 'asset.record.json')));
assert.deepEqual(readFileSync(join(original, 'exports/r01/pose.json')), readFileSync(join(replay, 'exports/r01/pose.json')));
const rests = new Map(record.revisions[0].exports.map(({id, sha256: digest}) => {
  const rel = 'exports/r01/' + id + '.mesh';
  const bytes = readFileSync(join(original, rel));
  assert.equal(sha256(bytes), digest);
  assert.deepEqual(bytes, readFileSync(join(replay, rel)), id);
  return [id, unpackMesh(bytes)];
}));

function readyParts(frame, options) {
  return new Map([...registeredEchoParts(frame, options)].map(([id, part]) => {
    const base = rests.get(id);
    if (part.positions.length !== base.positions.length || part.indices.some((v, i) => v !== base.indices[i])) {
      throw new Error('Lost phase correspondence: ' + id);
    }
    return [id, readyMesh(part, id)];
  }));
}

const held = {
  case: 'echo-normal', chapter: 'subcostal-4c-section', evidenceFrame: 27, phase: 0.35,
  finding: 'No pericardial effusion in the worked survey.',
  blocker: 'The frozen renderer strokes an expanded chamber convex hull and supplies a separate schematic illustration. The native model has no pair of apposed pericardial tissue layers.',
  reopen: 'Govern two physical source-linked pericardial layers and prove their uninterrupted appearance, without an interposed fluid stripe, on the saved subcostal frame and a separate parasternal sweep.',
};
const neutral = [];
const byPhase = new Map();
for (const phase of PHASES) {
  const frame = heartFrame(phase);
  const meshes = readyParts(frame);
  byPhase.set(phase, meshes);
  const destination = join(output, 'phase-' + phase);
  mkdirSync(destination, {recursive: true});
  for (const [id, mesh] of meshes) writeFileSync(join(destination, id + '.mesh'), packMesh(mesh));
  for (const view of Object.keys(CARDIAC_VIEWS)) {
    const plane = probePlane(0, view);
    neutral.push({phase, view, contours: compareSection(section(meshes, plane), heartSection(frame, plane))});
  }
}
const cases = JSON.parse(readFileSync(new URL('../../experiments/ultrasound-sweep/cases/echo/cases.json', import.meta.url)));
const worked = cases.flatMap((record) => chapters(record).map((chapter) => {
  const n = chapter.evidenceFrame;
  const {cut, plane, phase} = sample(chapter, n, record);
  const frame = heartFrame(phase);
  const options = record.kind === 'normal' ? {} : {lvotDiameterMm: 21};
  if (chapter.view === 'subcostal-ivc') Object.assign(options, {ivcProfile: 'worked', respiratorySeconds: n * 0.3});
  const meshes = readyParts(frame, options);
  const row = {
    case: record.id, chapter: chapter.id, frame: n, phase,
    contours: compareSection(section(meshes, plane), cut),
  };
  if (chapter.mode === 'diameter') {
    row.diameter = checkDiameter(meshes, plane, 'lvot-lumen', diameterRing(frame, 'LVOT', 21));
  }
  return row;
}));
const biplane = [0, 0.35].map((phase) => {
  const traces = ['a4c', 'a2c'].map((view) => traceEndpoints(byPhase.get(phase), phase, view, 'LV'));
  return {
    phase,
    packedMl: diskVolume(...traces.map(({candidate}) => candidate)),
    frozenMl: diskVolume(...traces.map(({reference}) => reference)),
    endpoints: traces.map(({endpoints}) => endpoints),
  };
});
const ef = fractionalChange(...biplane.map(({packedMl}) => packedMl));
const rv = [0, 0.35].map((phase) => {
  const traces = traceEndpoints(byPhase.get(phase), phase, 'rv-focused', 'RV');
  return {phase, packedAreaCm2: polygonArea(traces.candidate.poly) / 100,
    frozenAreaCm2: polygonArea(traces.reference.poly) / 100, endpoints: traces.endpoints};
});
const fac = fractionalChange(...rv.map(({packedAreaCm2}) => packedAreaCm2));

const fixedHeart = [];
const fixedRespiration = [];
const ivcCaliperFit = [];
for (const ivcProfile of ['worked', 'standalone']) {
  for (const respiratorySeconds of [0, 1.5, 3, 4.5, 6]) {
    const frame = heartFrame(0.35);
    const settings = {ivcProfile, respiratorySeconds};
    const diam = ivcProfile === 'worked' ? 12 + 5 * Math.cos(Math.PI * respiratorySeconds / 3)
      : 18 - 11 * Math.sin(Math.PI * respiratorySeconds / 6) ** 4;
    const ring = diameterRing(frame, 'IVC', diam);
    const center = mean(ring);
    const plane = directedPlane(0, 'subcostal-ivc', {...CARDIAC_VIEWS['subcostal-ivc'], target: center});
    const meshes = readyParts(frame, settings);
    const expected = byPhase.get(0.35).get('lv-lumen').positions;
    assert.deepEqual(meshes.get('lv-lumen').positions, expected);
    const acquired = checkDiameter(meshes, plane, 'ivc-lumen', ring);
    const rings = frame.vessels.IVC.lumen[0];
    const row = Math.floor(rings.length / 2);
    const tangent = subtract(mean(rings[row + 1]), mean(rings[row - 1]));
    const signed = acquired.endpoints.map((point) => plane.world(...point));
    const chord = subtract(signed[1], signed[0]);
    const cosine = chord.reduce((dot, v, i) => dot + v * tangent[i], 0) / (Math.hypot(...chord) * Math.hypot(...tangent));
    const wall = checkDiameter(meshes, plane, 'ivc-wall', diameterRing(frame, 'IVC', diam + 2.8));
    const contactDistanceMm = distance(center, mean(rings.at(-1)));
    ivcCaliperFit.push({profile: ivcProfile, respiratorySeconds, walls: wall.endpoints,
      angleToVesselCenterlineDeg: Math.acos(Math.max(-1, Math.min(1, cosine))) * 180 / Math.PI,
      sampleUpstreamOfLastCavaCenterMm: contactDistanceMm,
      bothWallsDistinct: wall.lengthMm > acquired.lengthMm + 2.5});
    fixedHeart.push({profile: ivcProfile, respiratorySeconds, nominalDiameterMm: diam,
      ...acquired});
  }
  const parts = PHASES.map((phase) => readyParts(heartFrame(phase), {ivcProfile, respiratorySeconds: 3}));
  assert.ok(parts.slice(1).every((p) => p.get('ivc-lumen').positions.every((v, i) => v === parts[0].get('ivc-lumen').positions[i])));
  assert.ok(parts[2].get('lv-lumen').positions.some((v, i) => v !== parts[0].get('lv-lumen').positions[i]));
  fixedRespiration.push({profile: ivcProfile, respiratorySeconds: 3, phases: PHASES, ivcFixed: true, lvMoves: true});
}

const annuli = PHASES.map((phase) => {
  const frame = heartFrame(phase);
  const mateError = (a, b) => Math.max(...a.map((p, i) => distance(p, b[i])));
  const {mitral, tricuspid, aortic, pulmonary} = annularRings(frame);
  return {phase, mitralCenter: mitral.center, tricuspidCenter: tricuspid.center, aorticCenter: aortic.center,
    pulmonaryCenter: pulmonary.center, mitralMateMaxMm: mateError(mitral.rings[0], frame.chambers.LA.lumen[0]),
    tricuspidMateMaxMm: mateError(tricuspid.rings[0], frame.chambers.RA.lumen[0])};
});

const lateral = (ring, plane) => ringIntersections(ring, plane).reduce((a, b) => a[0] < b[0] ? a : b);
const focused = probePlane(0, 'rv-focused');
const hingeAt = (mesh) => lateral(chamberAnnulus(mesh.get('rv-lumen'), 'RV'), focused);
const edHinge = hingeAt(byPhase.get(0));
const esHinge = hingeAt(byPhase.get(0.35));
const tapseMm = distance(edHinge, esHinge);
const tapseLine = subtract(esHinge, edHinge);
const tapse = [];
// Try repeatable live phases as well as the four saved checkpoints.
for (let i = 0; i <= 100; i += 1) {
  const phase = i / 100;
  const frame = heartFrame(phase);
  const meshes = readyParts(frame, {ivcProfile: 'worked', respiratorySeconds: phase * 0.98});
  const packed = hingeAt(meshes);
  const source = lateral(annularRings(frame).tricuspid.rings[0], focused);
  const crossTrackMm = Math.abs(determinant(subtract(packed, edHinge), tapseLine)) / tapseMm;
  tapse.push({phase, lateralHingeMm: packed, errorMm: distance(packed, source), crossTrackMm});
}

const outside = (values) => Object.values(values).some((value) => value === null || value > DISTANCE_LIMIT_MM);
const analyticalCapDifferences = [];
const inaccurate = [];
for (const {contours, ...query} of [...neutral, ...worked]) {
  for (const [part, values] of Object.entries(contours)) {
    if (!outside(values)) continue;
    const rightHeart = contours['right-heart-exposed-lumen'];
    const difference = {...query, part, ...values};
    if (['rv-lumen', 'ra-lumen'].includes(part) && rightHeart && !outside(rightHeart)) {
      analyticalCapDifferences.push({...difference, exposedUnion: rightHeart});
    } else {
      inaccurate.push(difference);
    }
  }
}
const endpointPeak = (endpoints) => Math.max(endpoints.baseMm, endpoints.apexMm, ...endpoints.allDiskEndpointsMm.flat());
const maxima = {
  lvEndpointMm: Math.max(...biplane.flatMap(({endpoints}) => endpoints.map(endpointPeak))),
  rvEndpointMm: Math.max(...rv.map(({endpoints}) => endpointPeak(endpoints))),
  ivcEndpointMm: Math.max(...fixedHeart.flatMap(({errorsMm}) => errorsMm)),
  lvotEndpointMm: Math.max(...worked.filter(({diameter}) => diameter).flatMap(({diameter}) => diameter.errorsMm)),
  tapseEndpointMm: Math.max(...tapse.map(({errorMm}) => errorMm)),
};
const pass = !inaccurate.length && Object.values(maxima).every((v) => v <= DISTANCE_LIMIT_MM)
  && ef.toFixed(0) === '58' && fac.toFixed(0) === '54'
  && ivcCaliperFit.every(({angleToVesselCenterlineDeg, bothWallsDistinct}) => bothWallsDistinct
    && Math.abs(angleToVesselCenterlineDeg - 90) < 1);
writeFileSync(join(output, 'evidence.json'), JSON.stringify({
  pass, portablePorts: rests.size, phases: PHASES, neutral, worked, held, inaccurate, analyticalCapDifferences, maxima,
  biplane, ef, rv, fac, fixedHeart, fixedRespiration, ivcCaliperFit, annuli, tapse: {excursionMm: tapseMm, phases: tapse},
}, null, 2) + '\n');
console.log(JSON.stringify({pass, neutralCuts: neutral.length, workedCuts: worked.length, inaccurate, maxima, ef, fac}));
if (!pass) process.exitCode = 1;
