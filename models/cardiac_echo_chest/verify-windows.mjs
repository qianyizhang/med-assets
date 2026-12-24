import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {CARDIAC_VIEWS, heartFrame, heartSection, probePlane} from '../../experiments/ultrasound-sweep/cardiac/heart-geometry.js';
import {bmodeCalibration, directedPlane} from '../../experiments/ultrasound-sweep/cardiac/heart-poses.js';
import {bodyDirection, bodyPoint, heartAxes, heartOrigin} from '../../experiments/ultrasound-sweep/cardiac/torso/registration.js';
import {velocity} from '../../experiments/ultrasound-sweep/cardiac/measure/calculations.js';
import {BEAT_SECONDS} from '../../experiments/ultrasound-sweep/cardiac/measure/protocol.js';
import {chapters, sample} from '../../experiments/ultrasound-sweep/cases/echo/playable.js';
import {apical, flowCase} from '../../experiments/ultrasound-sweep/cases/echo/playable-signals.js';

const [baselineDir, signedDir, rebuiltDir, output] = process.argv.slice(2);
assert.ok(baselineDir && signedDir && output, 'usage: node verify-windows.mjs BASELINE SIGNED REBUILT_MESHES RESULT.json');
const root = new URL('../../', import.meta.url);
const readJson = path => JSON.parse(readFileSync(path));
const sha = raw => createHash('sha256').update(raw).digest('hex');
const ports = readJson(new URL('ports.json', import.meta.url));
const body = {originMm: heartOrigin, axes: heartAxes};
const signed = readJson(join(signedDir, 'registration.json'));
const phaseReference = readJson(join(signedDir, 'echo-frame.json'));
const edReference = readJson(join(signedDir, 'reference-cuts.json'));
const frozen = readJson(join(baselineDir, 'saved-echo.json'));
const ordinary = readFileSync(new URL(frozen.source, root));

assert.equal(sha(ordinary), frozen.sha256);
assert.deepEqual(body.originMm, signed.atlasAndTorsoFrames.bodyOrigin);
assert.deepEqual(body.axes, signed.atlasAndTorsoFrames.bodyColumns);
for (const name of ['heart-geometry.js', 'heart-poses.js', 'heart-slice.js', 'heart-vessels.js', 'torso/registration.js']) {
  const path = 'experiments/ultrasound-sweep/cardiac/' + name;
  assert.equal(sha(readFileSync(new URL(path, root))), signed.sourcePins[path], path);
}

const add = (a, b) => a.map((value, i) => value + b[i]);
const subtract = (a, b) => a.map((value, i) => value - b[i]);
const times = (a, scale) => a.map(value => value * scale);
const dot = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const distance = (a, b) => Math.hypot(...subtract(a, b));
const unit = a => times(a, 1 / Math.hypot(...a));
const mean = points => times(points.reduce(add), 1 / points.length);
const max = values => Math.max(0, ...values);
const close = (actual, expected, tolerance, label) => {
  assert.ok(Math.abs(actual - expected) <= tolerance, `${label}: expected ${expected}, got ${actual}`);
};

// Store edges once. Both front- and back-facing triangles are valid contact/ray
// surfaces; no synthetic closure, solid coverage or attenuation is assumed.
function decode(raw, pin) {
  assert.equal(raw.length, pin.bytes, `${pin.ref}: packed byte count`);
  assert.equal(sha(raw), pin.sha256, `${pin.ref}: packed digest`);
  const vertexCount = raw.readUInt32LE(0), faceCount = raw.readUInt32LE(4);
  assert.equal(raw.length, 8 + 12 * (vertexCount + faceCount));
  assert.equal(faceCount, pin.triangles);
  const points = new Float32Array(raw.buffer, raw.byteOffset + 8, vertexCount * 3);
  const indices = new Uint32Array(raw.buffer, raw.byteOffset + 8 + vertexCount * 12, faceCount * 3);
  const triangles = new Float64Array(faceCount * 9);
  const edgeCounts = new Map();
  const lower = [Infinity, Infinity, Infinity], upper = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < points.length; i++) {
    const value = points[i], axis = i % 3;
    assert.ok(Number.isFinite(value));
    lower[axis] = Math.min(lower[axis], value);
    upper[axis] = Math.max(upper[axis], value);
  }
  for (let face = 0; face < faceCount; face++) {
    const ids = indices.subarray(3 * face, 3 * face + 3);
    assert.ok(ids.every(index => index < vertexCount) && new Set(ids).size === 3);
    for (let edge = 0; edge < 3; edge++) {
      const i = ids[edge], j = ids[(edge + 1) % 3];
      const key = Math.min(i, j) * vertexCount + Math.max(i, j);
      edgeCounts.set(key, 1 + (edgeCounts.get(key) ?? 0));
    }
    const a = 3 * ids[0], b = 3 * ids[1], c = 3 * ids[2];
    for (let axis = 0; axis < 3; axis++) {
      triangles[9 * face + axis] = points[a + axis];
      triangles[9 * face + axis + 3] = points[b + axis] - points[a + axis];
      triangles[9 * face + axis + 6] = points[c + axis] - points[a + axis];
    }
  }
  const edgeMultiplicity = Array.from(edgeCounts.values());
  return {triangles, topology: {
    vertexCount, faceCount, boundsBodyMm: [lower, upper],
    boundaryEdges: edgeMultiplicity.filter(count => count === 1).length,
    overSharedEdges: edgeMultiplicity.filter(count => count > 2).length,
  }};
}

function selectSurfaces(read) {
  return Object.fromEntries(Object.entries(ports.assets).map(([name, pin]) => [name, decode(read(new URL(pin.path, root)), pin)]));
}

function firstHit(origin, direction, {triangles}) {
  const [ox, oy, oz] = origin, [dx, dy, dz] = direction;
  let nearest = Infinity, face = -1;
  for (let i = 0; i < triangles.length; i += 9) {
    const ax = triangles[i], ay = triangles[i + 1], az = triangles[i + 2];
    const bx = triangles[i + 3], by = triangles[i + 4], bz = triangles[i + 5];
    const cx = triangles[i + 6], cy = triangles[i + 7], cz = triangles[i + 8];
    const px = dy * cz - dz * cy, py = dz * cx - dx * cz, pz = dx * cy - dy * cx;
    const det = bx * px + by * py + bz * pz;
    if (Math.abs(det) < 1e-8) continue;
    const tx = ox - ax, ty = oy - ay, tz = oz - az;
    const u = (tx * px + ty * py + tz * pz) / det;
    if (u < 0 || u > 1) continue;
    const qx = ty * bz - tz * by, qy = tz * bx - tx * bz, qz = tx * by - ty * bx;
    const v = (dx * qx + dy * qy + dz * qz) / det;
    if (v < 0 || u + v > 1) continue;
    const hit = (cx * qx + cy * qy + cz * qz) / det;
    if (hit > 1e-7 && hit < nearest) {
      nearest = hit;
      face = i / 9;
    }
  }
  return face === -1 ? null : {distanceMm: nearest, face};
}

const surfaces = selectSurfaces(readFileSync);
const controls = {};
for (const [name, pin] of Object.entries(ports.assets)) {
  const file = new URL(pin.path, root).href;
  assert.throws(() => selectSurfaces(path => {
    if (path.href === file) throw new Error('missing selected surface');
    return readFileSync(path);
  }), /missing selected surface/);
  assert.throws(() => selectSurfaces(path => {
    const raw = readFileSync(path);
    if (path.href === file) raw[8] ^= 1;
    return raw;
  }), /packed digest/);
  assert.deepEqual(readFileSync(join(rebuiltDir, name + '.mesh')), readFileSync(new URL(pin.path, root)));
  controls[name] = {missingRejected: true, sameSizeWrongBytesRejected: true, exactRecovery: true};
}

function anteriorSeat(point) {
  const top = [point[0], point[1], 450];
  const hit = firstHit(top, [0, 0, -1], surfaces.skin);
  return hit && {face: hit.face, heightFromSkinMm: point[2] - (top[2] - hit.distanceMm)};
}

function castCage(origin, ray, maxDepthMm) {
  const intersections = ['bones', 'cartilage'].map(part => {
    const hit = firstHit(origin, ray, surfaces[part]);
    return hit && {...hit, part};
  }).filter(Boolean);
  const hit = intersections.sort((a, b) => a.distanceMm - b.distanceMm)[0] ?? null;
  return {firstHit: hit, clearToLimit: !hit || hit.distanceMm > maxDepthMm};
}

const planeKeys = ['id', 'tilt', 'origin', 'right', 'down', 'normal', 'halfAngle', 'depth'];
const planeRecord = plane => Object.fromEntries(planeKeys.map(key => [key, plane[key]]));
const handedness = dot(cross(body.axes[0], body.axes[1]), body.axes[2]);
close(handedness, -1, 2e-8, 'handedness');

function auditPlane(plane, aimEcho) {
  const contact = bodyPoint(plane.origin);
  const right = bodyDirection(plane.right), down = bodyDirection(plane.down);
  const normal = bodyDirection(plane.normal), outward = times(down, -1);
  const probeZ = cross(right, outward);
  const calibration = bmodeCalibration(plane);
  const aimDepthMm = distance(aimEcho, plane.origin);
  close(distance(aimEcho, plane.world(0, aimDepthMm)), 0, 1e-8, plane.id + ' beam hits aim');
  const seat = anteriorSeat(contact);
  assert.ok(seat && Math.abs(seat.heightFromSkinMm) < 1, plane.id + ' skin center');
  const lensRay = firstHit(subtract(contact, down), down, surfaces.skin);
  assert.ok(lensRay && Math.abs(lensRay.distanceMm - 1) < 1, plane.id + ' beam enters skin at lens');
  const beamSeat = {face: lensRay.face, signedDistanceMm: lensRay.distanceMm - 1};
  const centerRay = castCage(contact, down, aimDepthMm);
  centerRay.clearToFanDepth = !centerRay.firstHit || centerRay.firstHit.distanceMm > plane.depth;
  const rayAt = angle => unit(add(times(right, Math.sin(angle)), times(down, Math.cos(angle))));
  const fanSamples = [-0.9, -0.5, 0.5, 0.9].map(fraction => {
    const ray = rayAt(plane.halfAngle * fraction);
    return {fraction, ...castCage(contact, ray, aimDepthMm)};
  });
  const markerOffset = add(add(times(right, 10.2 * 1.06), times(outward, 11.1 * 1.26)), times(probeZ, 1.1 * 1.06));
  close(dot(markerOffset, right), 10.2 * 1.06, 1e-6, plane.id + ' image-right marker');
  // Axial perimeter samples of the first enlarged lens row, not a coupled contact patch.
  const lensRow = add(contact, times(outward, 0.6 * 1.26));
  const sampledLensRim = [times(right, -7.8 * 1.06), times(right, 7.8 * 1.06),
    times(probeZ, -5.4 * 1.06), times(probeZ, 5.4 * 1.06)].map(offset => {
    const pointBodyMm = add(lensRow, offset);
    return {pointBodyMm, ...anteriorSeat(pointBodyMm)};
  });
  const fanArcBodyMm = [-1, 0, 1].map(fraction => {
    const angle = plane.halfAngle * fraction;
    return bodyPoint(plane.world(plane.depth * Math.sin(angle), plane.depth * Math.cos(angle)));
  });
  const roundTripErrorMm = max(fanArcBodyMm.map((point, i) => {
    const relative = subtract(point, contact);
    const angle = (i - 1) * plane.halfAngle;
    return distance([dot(relative, right), dot(relative, down), dot(relative, normal)],
      [plane.depth * Math.sin(angle), plane.depth * Math.cos(angle), 0]);
  }));
  assert.ok(roundTripErrorMm < 1e-5, plane.id + ' registered fan');
  close(distance(cross(right, down), times(normal, -1)), 0, 2e-8, plane.id + ' reflected fan winding');
  const rolls = [-28, 0, 28].map(roll => {
    const rotated = directedPlane(roll, plane.id, {
      origin: plane.origin, target: aimEcho, right: plane.right, depth: plane.depth,
      halfAngle: plane.halfAngle * 180 / Math.PI,
    });
    close(distance(bodyPoint(rotated.world(0, 0)), contact), 0, 1e-8, 'roll must not move contact');
    close(distance(bodyDirection(rotated.down), down), 0, 1e-8, 'roll must not move beam');
    close(dot(bodyDirection(rotated.right), right), Math.cos(roll * Math.PI / 180), 2e-8, 'signed roll magnitude');
    close(dot(bodyDirection(rotated.right), normal), Math.sin(roll * Math.PI / 180), 2e-8, 'signed roll direction');
    return {roll, rightEcho: rotated.right, normalEcho: rotated.normal};
  });
  return {
    plane: planeRecord(plane), aimEchoMm: aimEcho, aimBodyMm: bodyPoint(aimEcho), aimDepthMm,
    contactBodyMm: contact, rightBody: right, beamBody: down, normalBody: normal,
    markerBodyMm: add(contact, markerOffset), fanArcBodyMm, roundTripErrorMm,
    calibration, seat, beamSeat, central: centerRay, fanSamples, sampledLensRim, rolls,
  };
}

const nominal = Object.fromEntries(Object.entries(CARDIAC_VIEWS).map(([id, view]) => {
  const plane = probePlane(0, id), reference = phaseReference.windows[id];
  assert.deepEqual(plane.origin, reference.originEcho);
  assert.deepEqual(plane.right, reference.right);
  assert.deepEqual(plane.down, reference.beam);
  assert.deepEqual(plane.normal, reference.normal);
  assert.equal(plane.halfAngle, reference.halfAngle);
  assert.equal(plane.depth, reference.depth);
  const result = auditPlane(plane, view.target);
  assert.ok(result.central.clearToLimit, id + ' nominal central ray blocked');
  return [id, result];
}));

const sites = {
  mitral: [21, 99, -4], tricuspid: [-19, 97, -6], aortic: [10, 117, -22],
  lvot: [14, 105, -18], pulmonary: [-10, 119, -42], tr: [-19, 97, -6],
};

function aimFor(chapter, frame) {
  const site = chapter.mode === 'diameter' ? 'LVOT' : chapter.view === 'subcostal-ivc' ? 'IVC' : null;
  if (site) {
    const rings = frame.vessels[site].lumen[0];
    return mean(rings[Math.floor(rings.length * (site === 'IVC' ? 0.5 : 0.78))]);
  }
  return chapter.mode === 'doppler' ? sites[chapter.signal] : CARDIAC_VIEWS[chapter.view].target;
}

const worked = {};
for (const record of JSON.parse(ordinary)) {
  const reference = frozen.cases.find(entry => entry.id === record.id);
  const rows = chapters(record);
  assert.equal(rows.length, reference.acquisitions.length);
  worked[record.id] = Object.fromEntries(rows.map((chapter, index) => {
    const exact = reference.acquisitions[index];
    const {plane, phase, frame, cut, settling} = sample(chapter, chapter.evidenceFrame, record);
    assert.equal(chapter.id, exact.id);
    assert.equal(chapter.evidenceFrame, exact.evidenceFrame);
    assert.equal(chapter.frames, exact.frames);
    assert.equal(phase, exact.officialModelPhase);
    assert.equal(settling, 0);
    assert.deepEqual(planeRecord(plane), exact.plane, record.id + '/' + chapter.id);
    return [chapter.id, {
      evidenceFrame: exact.evidenceFrame, frames: exact.frames, phase, mode: exact.mode, signal: exact.signal,
      ...auditPlane(plane, aimFor(chapter, frame)), cut: summarizeCut(cut, plane),
    }];
  }));
}

function area(points) {
  return Math.abs(points.reduce((sum, [x, y], i) => {
    const [nextX, nextY] = points[(i + 1) % points.length];
    return sum + x * nextY - y * nextX;
  }, 0)) / 2;
}

function summarizeCut(cut, plane) {
  const inFan = ([x, y]) => y > 5 && Math.hypot(x, y) < plane.depth && Math.abs(x) < Math.tan(plane.halfAngle) * y;
  const pathStats = paths => ({
    sections: paths.length,
    visibleSections: paths.filter(points => points.some(inFan)).length,
    fullyVisibleSections: paths.filter(points => points.length && points.every(inFan)).length,
    totalAreaMm2: paths.reduce((sum, path) => sum + area(path), 0),
  });
  return {
    lumens: Object.fromEntries(Object.entries(cut.chambers).filter(([, {lumen}]) => lumen.length)
      .map(([name, {lumen}]) => [name, pathStats(lumen)])),
    valveCuts: cut.valveCuts.map(({name, points}) => ({name, samples: points.length, visibleSamples: points.filter(inFan).length})),
    muscleCuts: pathStats(cut.muscleCuts),
  };
}

function gapMeasurements(frame) {
  return Object.fromEntries(['MV', 'TV', 'AV', 'PV'].map(name => {
    const tips = frame.details.filter(detail => detail.name === name).map(({rings}) => {
      const edge = rings.at(-1);
      return edge[Math.floor(edge.length / 2)];
    });
    return [name, {tipsEchoMm: tips, referenceTipGapMm: distance(tips[0], tips[1])}];
  }));
}

const phases = {};
const cutSamples = {};
const cases = {ED: 0, ejectionEarly: 0.18, ejectionSaved: 0.20, ES: 0.35, earlyFilling: 0.52, cycleEnd: 1};
const frames = Object.fromEntries(Object.entries(cases).map(([key, phase]) => [key, heartFrame(phase)]));
assert.deepEqual(frames.ED, frames.cycleEnd);
for (const [key, phase] of Object.entries(cases)) {
  const frame = frames[key], gaps = gapMeasurements(frame);
  const baseline = phaseReference.phases[phase];
  if (baseline) {
    assert.deepEqual(frame.motion, baseline.motion);
    for (const [name, value] of Object.entries(gaps)) close(value.referenceTipGapMm, baseline.gaps[name], 1e-9, name);
  }
  phases[key] = {phase, timeSeconds: phase * BEAT_SECONDS, stage: frame.motion.stage.key, gaps, windows: {}};
  for (const id of Object.keys(nominal)) {
    const plane = probePlane(0, id), cut = heartSection(frame, plane);
    phases[key].windows[id] = summarizeCut(cut, plane);
    cutSamples[id] ??= {};
    cutSamples[id][key] = cut;
    const phasePin = phaseReference.windows[id].phases[phase];
    if (phasePin) {
      const selectedAreas = Object.fromEntries(Object.entries(cut.chambers)
        .map(([name, {lumen}]) => [name, max(lumen.map(area))]).filter(([, value]) => value > 0.001));
      assert.deepEqual(Object.keys(selectedAreas), Object.keys(phasePin.maxLumenAreaMm2));
      for (const [name, value] of Object.entries(selectedAreas)) {
        close(value, phasePin.maxLumenAreaMm2[name], 1e-9, id + '/' + key + '/' + name);
      }
      assert.deepEqual([...new Set(cut.valveCuts.map(({name}) => name))], phasePin.valves);
      assert.equal(cut.muscleCuts.length, phasePin.maxMuscleCutCount);
    }
    if (key !== 'ED') continue;
    const exact = Object.fromEntries(Object.entries(cut.chambers)
      .map(([name, item]) => [name, item.lumen.toSorted((a, b) => area(b) - area(a))]));
    for (const item of cut.valveCuts) (exact[item.name] ??= []).push(item.points);
    assert.deepEqual(exact, edReference[id], id + ' independently frozen ED contour order and signed coordinates');
  }
}

const lv = key => phases[key].windows.a4c.lumens.LV.totalAreaMm2;
assert.ok(lv('ED') > lv('ejectionEarly') && lv('ejectionEarly') > lv('ES'));
assert.ok(lv('ES') < lv('earlyFilling') && lv('earlyFilling') < lv('ED'));
close(lv('ED'), 3268, 1, 'ED LV area');
close(lv('ES'), 1870, 1, 'ES LV area');
close(lv('earlyFilling'), 2404, 1, 'filling LV area');
for (const name of ['AV', 'PV']) {
  assert.ok(phases.ejectionEarly.gaps[name].referenceTipGapMm > 14);
  assert.ok(phases.ejectionSaved.gaps[name].referenceTipGapMm > 14);
  assert.ok(phases.ED.gaps[name].referenceTipGapMm < 1e-8 && phases.earlyFilling.gaps[name].referenceTipGapMm < 1e-8);
}
for (const name of ['MV', 'TV']) {
  assert.ok(phases.ED.gaps[name].referenceTipGapMm < 1e-8 && phases.ES.gaps[name].referenceTipGapMm < 1e-8);
  assert.ok(phases.earlyFilling.gaps[name].referenceTipGapMm > 22);
}
const rotated = heartSection(frames.ED, probePlane(28, 'a4c'));
assert.notDeepEqual(rotated.chambers.LV.lumen, cutSamples.a4c.ED.chambers.LV.lumen);

const valveSignalBench = {};
const limited = worked['echo-limited'];
const complete = worked['echo-aortic-stenosis'];
for (const [id, signal, readout] of [
  ['a5c-doppler-aortic', apical, 'Envelope incomplete'],
  ['right-parasternal-doppler-aortic', flowCase, 'Peak and gradient withheld'],
]) {
  // This is a control for the ordinary illustrative waveform and dropout rule.
  // Finite-flow corridor and screen trace go through separate pretrial gates.
  assert.deepEqual(limited[id].plane, complete[id].plane);
  assert.equal(limited[id].evidenceFrame, 38);
  const ordinarySamples = Array.from({length: 321}, (_, i) => {
    const phase = (i / 160) % 1;
    return {phase, value: velocity(signal, phase), dropped: phase > 0.13 && phase < 0.3};
  });
  const absolutePeak = max(ordinarySamples.map(point => Math.abs(point.value)));
  const renderedPeak = max(ordinarySamples.filter(point => !point.dropped).map(point => Math.abs(point.value)));
  const peakIsDropped = ordinarySamples.filter(point => Math.abs(point.value) === absolutePeak).every(point => point.dropped);
  const frozenAttempt = frozen.cases.find(entry => entry.kind === 'limited').acquisitions.find(chapter => chapter.id === id);
  assert.ok(peakIsDropped && renderedPeak < absolutePeak);
  assert.equal(frozenAttempt.measurement, readout);
  assert.match(frozen.cases.find(entry => entry.kind === 'limited').impression, /No reportable maximum velocity, mean gradient or continuity valve area/);
  valveSignalBench[id] = {
    frame: limited[id].evidenceFrame, centralClearToAim: limited[id].central.clearToLimit,
    sharesCompleteBeam: true, peakIsDropped, withheldPhase: [0.13, 0.30], removedSamples: ordinarySamples.filter(point => point.dropped).length,
    unmaskedBenchPeakCmPerSecond: absolutePeak, survivingBenchMaxCmPerSecond: renderedPeak,
    acquisitionReadout: readout, quantitativeReadoutsSupported: [],
  };
}

const workedRows = Object.entries(worked).flatMap(([record, rows]) =>
  Object.entries(rows).map(([chapter, evidence]) => ({record, chapter, ...evidence})));
const nominalRows = Object.entries(nominal).map(([chapter, evidence]) => ({record: 'nominal', chapter, ...evidence}));
const allRows = [...nominalRows, ...workedRows];
assert.equal(nominalRows.length, 17);
assert.equal(workedRows.length, 37);
const distinctWorkedWindows = new Set(workedRows.map(({plane}) => plane.id));
assert.equal(distinctWorkedWindows.size, 18);
assert.ok(distinctWorkedWindows.has('right-parasternal'));
const centerObstructions = workedRows.filter(row => !row.central.clearToLimit).map(row => ({
  record: row.record, chapter: row.chapter, frame: row.evidenceFrame, targetMm: row.aimDepthMm, hit: row.central.firstHit,
}));
const seatEdges = allRows.filter(row => row.sampledLensRim.some(rim => Math.abs(rim.heightFromSkinMm) > 1));
const offAxisObstructions = allRows.filter(row => row.fanSamples.some(ray => !ray.clearToLimit));
assert.ok(offAxisObstructions.length > 0, 'bone obstruction positive control');

const result = {
  sourceCaseSha256: frozen.sha256, ordinarySourceCommit: signed.sourceCommit,
  referenceSha256: {
    saved: sha(readFileSync(join(baselineDir, 'saved-echo.json'))),
    registration: sha(readFileSync(join(signedDir, 'registration.json'))),
    phase: sha(readFileSync(join(signedDir, 'echo-frame.json'))),
    edCuts: sha(readFileSync(join(signedDir, 'reference-cuts.json'))),
  },
  selectedPorts: ports.assets,
  body, handedness, controls, nominal, worked, phases, valveSignalBench,
  topology: Object.fromEntries(Object.entries(surfaces).map(([id, surface]) => [id, surface.topology])),
  summary: {
    nominal: nominalRows.length, distinctWorkedWindows: distinctWorkedWindows.size, savedWorkedRows: workedRows.length,
    maxCenterSeatResidualMm: max(allRows.map(row => Math.abs(row.seat.heightFromSkinMm))),
    maxBeamSeatResidualMm: max(allRows.map(row => Math.abs(row.beamSeat.signedDistanceMm))),
    distinctSkinSeatFaces: new Set(allRows.map(row => row.seat.face)).size,
    maxArcRoundTripErrorMm: max(allRows.map(row => row.roundTripErrorMm)),
    dopplerClearToDepthRows: workedRows.filter(row => row.mode === 'doppler' && row.central.clearToFanDepth).length,
    centerObstructions, offAxisObstructionRows: offAxisObstructions.length, lensRimExceeds1MmRows: seatEdges.length,
    limits: [
      'The skin test casts along anterior BodyParts3D Z to the exact center and diagnoses four lens-rim positions.',
      'Off-axis rays sample four positions at equal aim distance. Neither field attenuation nor complete footprint coupling is modeled.',
      'Open native crops are contact and obstacle surfaces. They do not imply closed tissue or organ-to-skin registration.',
      'The limited CW bench is an ordinary authored dropout control. It does not provide reconstructed hemodynamic quantities.',
    ],
  },
};
writeFileSync(output, JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify(result.summary, null, 2));
