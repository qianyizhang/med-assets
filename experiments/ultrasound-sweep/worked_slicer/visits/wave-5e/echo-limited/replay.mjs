import { singlePackageAsset } from '../../../../../../tools/package-record.mjs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {copyFileSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {delimiter, join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {chapters, sample} from '../../../../cases/echo/playable.js';
import {heartFrame} from '../../../../cardiac/heart-geometry.js';
import {bodyPoint} from '../../../../cardiac/torso/registration.js';
import {velocity} from '../../../../cardiac/measure/calculations.js';
import {flowCase} from '../../../../cases/echo/playable-signals.js';
import {bindEchoPhase, makeEchoClock} from '../../../../../../packages/ultrasound-runtime/worked_slicer/echo-phase.js';
import {asClockAnchors, ordinaryBeatSeconds} from '../../../../../../models/cardiac_echo_valves/as-clock.mjs';
import {registeredEchoParts} from '../../../../../../models/cardiac_echo_chambers/motion.mjs';
import {createValveParts} from '../../../../../../models/cardiac_echo_valves/valve-geometry.mjs';
import {aorticCorridor, cwVelocity} from '../../../../../../models/cardiac_echo_valves/flow-corridor.mjs';

const root = fileURLToPath(new URL('../../../../../../', import.meta.url));
const wave = join(root, '.artifacts/wave-5e-bundles');
const out = process.argv[2] ?? join(wave, 'batch-3/bundle/echo-limited');
const writeVisit = process.argv[3] ?? join(out, 'visit.json');
const digest = raw => createHash('sha256').update(raw).digest('hex');
const readJson = path => JSON.parse(readFileSync(path));
const source = readFileSync(join(root, 'experiments/ultrasound-sweep/cases/echo/cases.json'));
const frozenPath = join(wave, 'baseline/saved-echo.json');
const frozen = readJson(frozenPath);
const dispatchPath = join(wave, 'batch-2/independent/stage-3-dispatch.json');
const dispatch = readJson(dispatchPath);
assert.equal(digest(source), frozen.sha256);
assert.equal(digest(readFileSync(frozenPath)), '3b9fa0ff83cef8f71f1762fdf3a299de2c6de2f94e3af352f2363bd53bbb58ba');
const ordinary = JSON.parse(source).find(({id}) => id === 'echo-limited');
const limited = frozen.cases.find(({id}) => id === ordinary.id);
const complete = frozen.cases.find(({id}) => id === 'echo-aortic-stenosis');
const signed = dispatch.cases[limited.id];
const keys = ['id', 'tilt', 'origin', 'right', 'down', 'normal', 'halfAngle', 'depth'];
const planePin = plane => Object.fromEntries(keys.map(key => [key, plane[key]]));
const sections = ['psax-av-section', 'plax-section'];
const signals = ['a5c-doppler-aortic', 'right-parasternal-doppler-aortic'];
assert.deepEqual(limited.acquisitions.map(({id}) => id), [...sections, ...signals]);

const selected = new Map();
function choose(scope, ids) {
  const recordPath = `models/cardiac_echo_${scope}/asset.record.json`;
  const {assetId, revisions, parts} = singlePackageAsset(readJson(join(root, recordPath)));
  for (const id of ids) {
    const exportId = scope === 'valves' && /^aortic-cusp-/.test(id) ? 'as-' + id : id;
    const revision = revisions.find(item => item.exports.some(({id}) => id === exportId));
    const row = revision.exports.find(({id}) => id === exportId);
    const label = parts.find(({partId}) => partId === row.partIds[0]).label;
    const raw = readFileSync(join(root, recordPath, "..", row.localPath));
    assert.equal(raw.length, row.bytes, id);
    assert.equal(digest(raw), row.sha256, id);
    const vertices = raw.readUInt32LE(0), triangles = raw.readUInt32LE(4);
    assert.equal(8 + 12 * (vertices + triangles), raw.length);
    const positions = new Float32Array(raw.buffer, raw.byteOffset + 8, 3 * vertices);
    const indices = new Uint32Array(raw.buffer, raw.byteOffset + 8 + 12 * vertices, 3 * triangles);
    selected.set(id, {id, exportId, path: join(recordPath, "..", row.localPath), triangles, shape: {positions, indices}, bytes: row.bytes, sha256: row.sha256,
      ref: {asset: assetId, revision: revision.revisionId, export: exportId}, label});
  }
}

const restricted = ['aortic-hinge', ...['a', 'b', 'c'].flatMap(letter => ['aortic-cusp-' + letter, 'as-calcific-' + letter])];
const cups = restricted.filter(id => id !== 'aortic-hinge');
const avInput = ['aorta', 'lvot'];
const group = names => names.flatMap(name => [name + '-wall', name + '-lumen']);
const chest = ['skin', 'bones', 'cartilage'];
const mitigation = ['mitral-hinge', 'mitral-sheet-a', 'mitral-sheet-b'];
const regions = [...avInput, 'lv', 'la', 'rv', 'ra', 'rvot', 'pulmonary-artery'];
choose('chest', chest);
choose('chambers', group(regions));
choose('valves', [...restricted, ...mitigation]);

const match = (point, normal, origin) => point.reduce((total, value, i) => total + (value - origin[i]) * normal[i], 0);
const minus = (a, b) => a.map((value, i) => value - b[i]);
const plus = (a, b) => a.map((value, i) => value + b[i]);
const scale = (a, by) => a.map(value => value * by);
const inner = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const point = (positions, i) => Array.from(positions.slice(i * 3, 3 + i * 3));
const norm = a => Math.hypot(...a);
const distance = (a, b) => norm(minus(a, b));
const trianglePoints = ({positions, indices}, offset) => [0, 1, 2].map(i => point(positions, indices[offset + i]));

function sectionSegments({positions, indices}, plane) {
  const segments = [];
  for (let i = 0; i < indices.length; i += 3) {
    const triangle = trianglePoints({positions, indices}, i);
    const offsets = triangle.map(vertex => match(vertex, plane.normal, plane.origin));
    const crossing = [];
    for (const [j, from] of triangle.entries()) {
      const k = (j + 1) % 3;
      if (offsets[j] * offsets[k] < 0) {
        crossing.push(plus(from, scale(minus(triangle[k], from), offsets[j] / (offsets[j] - offsets[k]))));
      }
    }
    if (crossing.length === 2) segments.push(crossing);
  }
  return segments;
}

function nearestSegment(point, segments) {
  return Math.min(...segments.map(([a, b]) => {
    const edge = minus(b, a), lengthSquared = inner(edge, edge);
    const t = lengthSquared ? Math.min(1, Math.max(0, inner(minus(point, a), edge) / lengthSquared)) : 0;
    return distance(point, plus(a, scale(edge, t)));
  }));
}

function contourAccuracy(actual, expected, plane) {
  const a = sectionSegments(actual, plane), b = sectionSegments(expected, plane);
  assert.equal(Boolean(a.length), Boolean(b.length), 'cut appeared or vanished');
  const distances = (a.length ? a.flat().map(point => nearestSegment(point, b))
    .concat(b.flat().map(point => nearestSegment(point, a))) : [0]).sort((x, y) => x - y);
  const p95Mm = distances[Math.ceil(.95 * distances.length) - 1];
  assert.ok(p95Mm <= .5, 'motion contour exceeds 0.5 mm');
  return {segments: a, evidence: {actualSegments: a.length, referenceSegments: b.length, p95Mm, maxMm: distances.at(-1)}};
}

function triangleRay(start, ray, a, e1, e2) {
  const h = cross(ray, e2), det = inner(e1, h);
  if (Math.abs(det) < 1e-8) return Infinity;
  const offset = minus(start, a), u = inner(offset, h) / det;
  if (u < 0 || u > 1) return Infinity;
  const q = cross(offset, e1), v = inner(ray, q) / det;
  if (v < 0 || u + v > 1) return Infinity;
  return inner(e2, q) / det;
}

const obstacles = ['bones', 'cartilage'].flatMap(part => {
  const {shape} = selected.get(part);
  return Array.from({length: shape.indices.length / 3}, (_, i) => {
    const [a, b, c] = trianglePoints(shape, 3 * i);
    return {part, face: i, a, e1: minus(b, a), e2: minus(c, a)};
  });
});

function cageRay(origin, target) {
  const start = bodyPoint(origin), delta = minus(bodyPoint(target), start);
  const targetDepthMm = norm(delta), ray = scale(delta, 1 / targetDepthMm);
  let limit = targetDepthMm - .05, hit;
  for (const {part, face, a, e1, e2} of obstacles) {
    const cageMm = triangleRay(start, ray, a, e1, e2);
    if (cageMm > .001 && cageMm < limit) {
      limit = cageMm;
      hit = {part, face, cageMm, targetDepthMm};
    }
  }
  return hit ?? null;
}

function visibleSegments(segments, plane) {
  const probes = segments.map(([a, b]) => scale(plus(a, b), .5)).filter(target => {
    const [x, y] = plane.section(target);
    return y > 5 && Math.hypot(x, y) <= plane.depth && Math.abs(Math.atan2(x, y)) < plane.halfAngle;
  });
  const stride = Math.max(1, Math.round(probes.length / 12));
  const sampled = probes.filter((_, i) => i % stride === 0);
  const clear = sampled.filter(target => !cageRay(plane.origin, target));
  return {sampled: sampled.length, clear: clear.length, witnessesEchoMm: clear.slice(0, 5)};
}

const valve = createValveParts(heartFrame(0));
const asAt = phase => valve(heartFrame(phase), {variant: 'aortic-stenosis'});
const normalAt = phase => valve(heartFrame(phase));
const rest = asAt(.20);
const motion = Object.fromEntries(cups.map(id => {
  const {shape, exportId} = selected.get(id);
  return [id, bindEchoPhase(shape, rest[exportId])];
}));

const comparison = readJson(join(wave, 'pretrial/valves/geometry.json'));
const corridorEvidence = readJson(join(wave, 'pretrial/valves/flow.json'));
const scopeClock = makeEchoClock(asClockAnchors);
const gapSeconds = [.1274, .294];
const exportedBeats = 2;
const waveformPhase = time => time / ordinaryBeatSeconds;
const measureShoulders = (chapter, plane) => {
  const matching = complete.acquisitions.find(row => row.id === chapter.id);
  assert.deepEqual(planePin(plane), matching.plane);
  const matchedGeometry = corridorEvidence.beams[chapter.id];
  assert.ok(matchedGeometry.beamChordMm > 3);
  assert.equal(cageRay(plane.origin, matchedGeometry.beamEchoMm), null);
  const checks = [];
  for (const seconds of [.08, .115, .31, .36]) {
    const expectedAmplitude = Math.abs(velocity(flowCase, waveformPhase(seconds))) / 454 * aorticCorridor.peak;
    const mechanicalPhase = scopeClock.phaseAt(seconds);
    assert.ok(expectedAmplitude > 0 && mechanicalPhase > .09 && mechanicalPhase < .265);
    const velocityMps = cwVelocity(plane.origin, plane.down, plane.depth, expectedAmplitude, target => !cageRay(plane.origin, target));
    assert.equal(Math.sign(velocityMps), Math.sign(matchedGeometry.towardPositivePeakMps));
    checks.push({seconds, mechanicalPhase, signedShoulderMps: velocityMps});
  }
  const expectedPeakSeconds = .205 * ordinaryBeatSeconds;
  assert.ok(expectedPeakSeconds > gapSeconds[0] && expectedPeakSeconds < gapSeconds[1]);
  assert.ok(corridorEvidence.proposedPiecewiseClock.passDenseGeometryAndClockMath);
  assert.ok(corridorEvidence.coupledClockGeometricSupport.minimumBoreClearanceMm > 0);
  return {gapSeconds, expectedPeakSeconds, beatSeconds: ordinaryBeatSeconds, displayBeats: exportedBeats, acquiredBeats: 1,
    finiteChordMm: matchedGeometry.beamChordMm, sampledPathEchoMm: matchedGeometry.beamEchoMm,
    beamSign: Math.sign(matchedGeometry.towardPositivePeakMps), shoulderChecks: checks, measurements: null};
};

const chapterDeclarations = [], accuracy = {}, temporal = {};
const casePlanes = new Map();
const phases = [0, .18, .20, .35, .52];
for (const [i, chapter] of chapters(ordinary).entries()) {
  const saved = limited.acquisitions[i];
  const {plane, phase} = sample(chapter, chapter.evidenceFrame, ordinary);
  assert.equal(saved.id, chapter.id);
  assert.equal(saved.viewImage, chapter.viewImage);
  assert.ok(ordinary.views.some(view => view.image === saved.viewImage), saved.id + ' has no source view image');
  assert.equal(saved.evidenceFrame, chapter.evidenceFrame);
  assert.equal(signed[chapter.id].savedFrame, chapter.evidenceFrame);
  assert.equal(signed[chapter.id].mechanicalPhase, phase);
  assert.deepEqual(planePin(plane), saved.plane);
  casePlanes.set(chapter.id, plane);
  const pose = {contact: plane.origin, width: plane.right, beam: plane.down,
    fieldDepthMm: plane.depth, fieldWidthMm: 2 * plane.depth * Math.tan(plane.halfAngle)};
  const isSignal = saved.mode === 'doppler';
  const base = chapter.id === 'psax-av-section' ? group(['aorta', 'rvot']) : group(avInput);
  const necessary = [...base, ...restricted];
  const context = chapter.id === 'plax-section' ? [...group(['lv', 'la', 'rvot']), ...mitigation]
    : chapter.view === 'a5c' ? group(['lv', 'la', 'rv', 'ra'])
      : chapter.view === 'psax-av' ? group(['ra', 'pulmonary-artery']) : group(['la', 'rvot']);
  const parts = [...new Set([...chest, ...necessary, ...context])];
  const native = {view: chapter.view, mode: chapter.mode, signal: chapter.signal};
  const observation = chapter.id === 'psax-av-section'
    ? 'At mid ejection, follow the smaller eccentric opening and the visible calcific leaflet tissue. The modeled valve structure does not establish hemodynamic severity.'
    : chapter.id === 'plax-section'
      ? 'At end systole, follow the contiguous LV outflow and thickened, apposed aortic valve tissue. Review the linked short-axis ejection view for the restricted opening.'
      : 'The sampled shoulders are separated by a gap at expected peak ejection. This alignment cannot supply a valid peak, mean gradient or valve VTI.';
  chapterDeclarations.push({id: chapter.id, title: chapter.title, viewImage: saved.viewImage, frames: chapter.frames, evidenceFrame: chapter.evidenceFrame,
    acquisition: 'runtime-slicer', pose, stepMm: 0, echo: native, marks: [], parts, requiredParts: necessary,
    exceptions: [], observation, measurement: saved.measurement});
  const cut = {}, viewPhases = {};
  for (const at of [...new Set([phase, ...phases])]) {
    const variant = asAt(at);
    const results = Object.fromEntries(cups.map(id => {
      const ref = variant[selected.get(id).exportId];
      const {segments, evidence} = contourAccuracy(motion[id](ref), ref, plane);
      if (at === phase) cut[id] = {...evidence, ...visibleSegments(segments, plane)};
      return [id, evidence];
    }));
    viewPhases[at] = results;
  }
  accuracy[chapter.id] = {savedFrame: chapter.evidenceFrame, phase, plane: planePin(plane),
    contourP95Mm: Math.max(...Object.values(viewPhases).flatMap(rows => Object.values(rows).map(row => row.p95Mm))),
    cut, phases: viewPhases};
  if (isSignal) temporal[chapter.id] = measureShoulders(chapter, plane);
  else {
    assert.ok(cups.filter(id => id.startsWith('aortic-')).some(id => cut[id].clear > 0), chapter.id + ' lacks an unoccluded valve section');
    assert.ok(cups.filter(id => id.startsWith('as-calcific')).some(id => cut[id].clear > 0), chapter.id + ' lacks unoccluded calcific contrast');
  }
}

const beamAngleDeg = Math.acos(inner(accuracy[signals[0]].plane.down, accuracy[signals[1]].plane.down)) * 180 / Math.PI;
const contactSeparationMm = distance(accuracy[signals[0]].plane.origin, accuracy[signals[1]].plane.origin);
assert.ok(beamAngleDeg > 110 && contactSeparationMm > 150);
const referenceAperture = comparison.apertures[.20];
assert.ok(referenceAperture.restricted.areaMm2 < .25 * referenceAperture.normal.areaMm2);
const ejectionNormal = normalAt(.20);
const ejectionAs = asAt(.20);
assert.notDeepEqual(ejectionNormal['aortic-cusp-a'].positions, ejectionAs['as-aortic-cusp-a'].positions);

mkdirSync(out, {recursive: true});

async function verifyAdapter() {
  const testRoot = join(out, 'callback-probe');
  mkdirSync(testRoot, {recursive: true});
  const sources = {
    'acquisition.js': new URL('../../../../../../lessons/ultrasound-anatomy/visits/echo-limited/acquisition.js', import.meta.url),
    'wave5e-as-signal.js': new URL('../../../../../../lessons/ultrasound-anatomy/visits/echo-aortic-stenosis/wave5e-as-signal.js', import.meta.url),
    'wave5e-echo-phase.js': new URL('../../../../../../packages/ultrasound-runtime/worked_slicer/echo-phase.js', import.meta.url),
    'wave5e-as-clock.mjs': join(root, 'models/cardiac_echo_valves/as-clock.mjs'),
    'wave5e-flow-corridor.mjs': join(root, 'models/cardiac_echo_valves/flow-corridor.mjs'),
  };
  for (const [file, path] of Object.entries(sources)) copyFileSync(path, join(testRoot, file));
  // The test adapter exposes the production decorator without a DOM. It does
  // not generate the cut, set its status, or implement the CW signal.
  writeFileSync(join(testRoot, 'wave5e-echo-runtime.js'), 'export const createEchoAcquisition = (_, decorate) => decorate;\n');
  const {createAcquisition} = await import(pathToFileURL(join(testRoot, 'acquisition.js')));
  const rest = registeredEchoParts(heartFrame(0));
  const lumenIds = ['lvot-lumen', 'aorta-lumen'];
  const moveVessels = lumenIds.map(id => [id, bindEchoPhase(selected.get(id).shape, rest.get(id))]);
  const frameCache = new Map();
  function heartAt(phase) {
    if (frameCache.has(phase)) return frameCache.get(phase);
    const native = heartFrame(phase);
    const vessels = registeredEchoParts(native, {lvotDiameterMm: 21});
    const variant = valve(native, {variant: 'aortic-stenosis'});
    const parts = new Map(moveVessels.map(([id, move]) => [id, move(vessels.get(id))]));
    for (const id of cups) parts.set(id, motion[id](variant[selected.get(id).exportId]));
    const frame = {geometryRevision: 1, parts};
    frameCache.set(phase, frame);
    return frame;
  }
  function context() {
    let path;
    return {
      paths: [], texts: [], strokeStyle: '',
      scale() {}, save() {}, restore() {}, rect() {}, clip() {}, fillRect() {},
      beginPath() { path = []; },
      moveTo(x, y) { path.push({method: 'move', x, y}); },
      lineTo(x, y) { path.push({method: 'line', x, y}); },
      stroke() { this.paths.push({style: this.strokeStyle, points: path}); },
      fillText(value) { this.texts.push(value); },
    };
  }
  const scan = createAcquisition(ordinary);
  const result = {};
  for (const chapter of chapterDeclarations) {
    const plane = casePlanes.get(chapter.id), ctx = context();
    const checkTargets = (targets, steered = plane) => {
      const samples = targets.map(target => cageRay(steered.origin, target)).filter(Boolean);
      return {available: !samples.length, status: samples.length ? 'blocked' : 'clear',
        blocked: samples.length, samples, reason: samples.length ? 'cage-obstructed' : undefined};
    };
    const phase = accuracy[chapter.id].phase;
    const frame = heartAt(phase);
    const local = id => sectionSegments(frame.parts.get(id), plane).map(segment => segment.map(plane.section));
    const cut = {
      calcificCuts: cups.filter(id => id.startsWith('as-calcific')).flatMap(local),
      valveCuts: cups.filter(id => id.startsWith('aortic-')).flatMap(local).map(points => ({name: 'AV', points})),
    };
    const at = {chapter, canvas: {width: 800, height: 410}, ctx, plane, savedPlane: plane, cut, phase,
      frame: chapter.evidenceFrame, heart: frame, timeSeconds: duration, heartAt, checkTargets};
    const response = scan(at);
    if (signals.includes(chapter.id)) {
      assert.equal(response.status, 'interrupted', JSON.stringify(response.evidence));
      assert.equal(response.readout, chapter.measurement);
      assert.equal(response.evidence.measurements, null);
      const profile = ctx.paths.filter(path => path.style === '#ecba71');
      assert.equal(profile.length, 1);
      const {points} = profile[0];
      const probeX = seconds => 445 + (772 - 445) * seconds / duration;
      const start = probeX(ordinaryBeatSeconds + gapSeconds[0]);
      const end = probeX(ordinaryBeatSeconds + gapSeconds[1]);
      assert.ok(points.every(({x}) => x > probeX(ordinaryBeatSeconds)));
      assert.ok(points.some(({x}) => x < start) && points.some(({x}) => x > end));
      assert.ok(!points.some(({x}) => start + 1e-6 < x && x < end - 1e-6));
      assert.equal(points.find(({x}) => x >= end - 1e-6).method, 'move');
      const settling = context();
      const early = scan({...at, frame: 9, timeSeconds: ordinaryBeatSeconds / 2, ctx: settling});
      assert.equal(early.status, 'acquiring');
      assert.equal(settling.paths.filter(path => path.style === '#ecba71').length, 0);
      const blocked = scan({...at, heart: {geometryRevision: 2}, checkTargets: () => ({
        available: false, status: 'blocked', reason: 'cage-obstructed', blocked: 1,
      }), ctx: context()});
      assert.equal(blocked.status, 'unavailable');
      assert.equal(blocked.evidence.reason, 'cage-obstructed');
      const recovered = scan({...at, ctx: context()});
      assert.deepEqual(recovered, response);
      result[chapter.id] = {status: response.status, readout: response.readout, ...response.evidence,
        separatedDrawnBeats: profile.length, settlingWithheld: true, sameFrameRecovery: true, blockedSupportWithheld: true};
    } else {
      assert.equal(response.status, 'measured');
      const blocked = scan({...at, ctx: context(), checkTargets: () => ({available: false, reason: 'cage-obstructed'})});
      assert.equal(blocked.status, 'unavailable');
      result[chapter.id] = {...response.evidence, blockedSupportWithheld: true};
    }
  }
  return result;
}

const duration = exportedBeats * ordinaryBeatSeconds;
const integrated = await verifyAdapter();
function claim(file, content) {
  const raw = Buffer.from(JSON.stringify(content, null, 2) + '\n');
  writeFileSync(join(out, file), raw);
  return {path: 'echo-limited/' + file, bundle: 'batch', sha256: digest(raw), bytes: raw.length};
}
const evidence = {
  authoredAccuracy: claim('accuracy.json', {pass: true, limitMm: .5, chapters: accuracy,
    calipers: Object.fromEntries(chapterDeclarations.map(row => [row.id, {}])),
    reference: {savedSha256: digest(readFileSync(frozenPath)), dispatchSha256: digest(readFileSync(dispatchPath)),
      normalAreaMm2: referenceAperture.normal.areaMm2, restrictedAreaMm2: referenceAperture.restricted.areaMm2,
      scope: 'Independent swept triangle cuts of the signed eccentric variant. PLAX f27 shows apposition and thickening; ejection opening is read in PSAX f24.'}}),
  interruptedSignal: claim('interrupted-signal.json', {pass: true, beatSeconds: ordinaryBeatSeconds,
    phases: [[0, 0], [.09, .0343], [.265, .392], [.35, .4312], [.52, .5096], [1, .98]],
    contactSeparationMm, beamAngleDeg, chapters: temporal, callback: integrated, reference: 'pretrial/valves/flow.json',
    thresholds: {gapEndSeconds: gapSeconds[1], gapStartSeconds: gapSeconds[0]},
    measurements: null}),
};
const partFields = ['id', 'label', 'file', 'ref', 'sha256', 'bytes', 'tissue', 'displayOnly', 'color', 'opacity'];
const rgb = {skin: '#c3977c', bones: '#dbcbb0', cartilage: '#b8b19b'};
const selectedRows = [...selected.values()].map(({id,label,ref,sha256,bytes}) => [
  id, label, id + '.mesh', ref, sha256, bytes, chest.includes(id) ? null : id,
  chest.includes(id), rgb[id] ?? (id.startsWith('as-calcific') ? '#f4ddb3' : '#b06d65'), chest.includes(id) ? .48 : .95,
]);
const reportRequires = {chapters: [...sections, ...signals],
  unavailable: 'The registered limited impression is unavailable until the valve views and both interrupted acquisitions can be shown.'};
const declaration = {
  version: 2,
  baselineManifest: '18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0',
  workedReceiptSha256: '1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1',
  owner: 'echo',
  standaloneSweep: 'cardiac-a4c',
  familyTitle: 'Adult echocardiography',
  record: {...ordinary,
    impression: 'The modeled aortic valve opens incompletely. Both CW attempts lose the expected peak. Hemodynamic severity is indeterminate. These acquisitions provide no reportable maximum velocity, mean gradient, valve VTI or continuity area.',
    limitations: 'This modeled case preserves discrete losses from two physical probe positions. Visible shoulders do not supply quantitative severity or a peak. The valve shape is a registered teaching variant.',
    workedSlicer: {
      mediaRoot: 'wave5e-echo-limited/', runtimeSource: 'registered-echo',
      coordinates: {voxelMm: 1, rasMmFromVoxel: [[1,0,0,0], [0,1,0,0], [0,0,1,0], [0,0,0,1]]},
      material: {mode: 'authored-background'},
      partTable: {fields: partFields, rows: selectedRows},
      chapters: chapterDeclarations, reportRequires,
    }},
  media: {},
  evidence,
  approvedExceptions: {},
  proposedExceptions: [
    {part: 'aortic-cusp-a', category: 'procedural-motion', chapters: [...sections, ...signals],
      evidence: 'authoredAccuracy', decision: 'proposed',
      scope: 'Registered eccentric restricted anatomy from loaded exact cusp and calcific surfaces in the shared mechanical clock.'},
    {part: 'aorta-lumen', category: 'signal-measurement', chapters: signals,
      evidence: 'interruptedSignal', decision: 'proposed',
      scope: 'Separately registered two-window shoulder return around the original source gap. Withhold all derived findings.'},
  ],
  verification: {accuracy: 'authoredAccuracy',
    missingMesh: [{part: 'lvot-lumen', affected: 'a5c-doppler-aortic', healthy: 'psax-av-section'}]},
};

const format = spawnSync(process.env.PYTHON ?? join(root, '.venv/bin/python'),
  ['-c', 'import json,sys; from worked_slicer.compact import encoded; sys.stdout.buffer.write(encoded(json.load(sys.stdin)))'], {
    cwd: root, input: JSON.stringify(declaration), maxBuffer: 5_000_000,
    env: {...process.env, PYTHONPATH: [join(root, 'experiments/ultrasound-sweep'), process.env.PYTHONPATH].filter(Boolean).join(delimiter)},
  });
assert.equal(format.status, 0, String(format.stderr));
writeFileSync(writeVisit, format.stdout);
console.log(`echo-limited: ${chapterDeclarations.length} exact saved chapters, ${format.stdout.length} bytes, ${digest(format.stdout)}`);
