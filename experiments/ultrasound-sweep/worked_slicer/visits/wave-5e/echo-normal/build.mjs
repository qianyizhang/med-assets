import { singlePackageAsset } from '../../../../../../tools/package-record.mjs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {bodyPoint} from '../../../../cardiac/torso/registration.js';

const MANIFEST = '18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0';
const RECEIPT = '1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1';
const LIMIT = 0.5;
const ACTIVE = {
  'plax-section': [['LV','LA','Ao','MV','AV'], 'Follow the visible LV inlet, left atrium and aortic root through this long-axis cut.'],
  'rv-outflow-section': [['RVOT','PA','PV'], 'Trace the visible right-ventricular outflow, pulmonary valve and proximal pulmonary artery.'],
  'psax-av-section': [['Ao','AV'], 'Inspect opening at the aortic root at the saved ejection phase.'],
  'psax-mv-section': [['LV','MV'], 'Identify visible portions of the mitral valve and left ventricle in short axis.'],
  'psax-papillary-section': [['LV','papillary'], 'Inspect the visible papillary tissue within the short-axis left ventricle.'],
  'psax-apical-section': [['LV'], 'Identify the visible apical left-ventricular cross-section.'],
  'a4c-section': [['LV','LA','RV','RA','MV','TV'], 'Identify the visible portions of the four chambers and two atrioventricular junctions.'],
  'rv-focused-section': [['RV','TV'], 'Trace the same visible RV endocardium and tricuspid base at end diastole and end systole.'],
  'a5c-section': [['LVOT','Ao','AV'], 'Find the visible outflow tract and aortic root. Inspect the valve as a whole.'],
  'a3c-section': [['LV','LA','LVOT','Ao','MV','AV'], 'Follow the visible LV, left atrium, outflow tract and aortic root in the three-chamber plane.'],
  'subcostal-ivc-section': [['IVC','RA'], 'Place both inner-edge calipers across the same IVC station at expiration and inspiration.'],
  'subcostal-sax-section': [['RVOT','PA','PV'], 'Follow the registered right-ventricular outflow into the pulmonary valve and artery.'],
  'subcostal-aorta-section': [['DescAo'], 'Follow the visible descending aortic lumen in the subcostal plane.'],
  'suprasternal-arch-section': [['Arch'], 'Trace the visible aortic arch from the suprasternal window.'],
  'a4c-color-mitral': [['LA','LV','MV'], 'Inspect directional filling near the open mitral junction in the visible blood pools.'],
  'a5c-color-aortic': [['LVOT','Ao','AV'], 'Inspect the directional systolic color samples in the visible aortic outflow.'],
  'rv-outflow-color-pulmonary': [['RVOT','PA','PV'], 'Inspect the directional systolic color samples in the visible pulmonary outflow.'],
};
const HOLD = {
  'a2c-section': ['Both frozen apical planes have bone or cartilage ahead of required ED and ES contour and disk tips. Nearby same-plane exact skin segments remain obstructed. The LA volume and RA area lack separate qualified contours.',
    'Qualify two distinct cage-clear LV planes with bases, apices and all disk ends acquired at ED and ES. Independently qualify each atrial result.'],
  'subcostal-4c-section': ['The ordinary pericardial example uses an expanded chamber hull and a diagram. The registered data have no apposed layers for a no-effusion survey.',
    'Govern apposed tissue layers and show the complete pericardial relationship in an acquired subcostal and separate parasternal sweep.'],
  'rv-inflow-section': ['At the saved pose, none of the 85 RV interior or 16 tricuspid target rays reaches the intended structure through the cage.',
    'Show the acquired RV inlet and tricuspid tissue together on unobstructed rays at the saved acquisition, or independently review a separately named replacement.'],
  'rv-inflow-color-tricuspid': ['Both candidate directional color cells at the saved filling phase are behind a cage obstacle.',
    'Acquire visible forward color inside the correct blood pool through the open junction with unobstructed rays at the saved pose.'],
  'a4c-doppler-mitral': ['At both filling peaks only 15 of 27 finite gate rays are clear. At early filling, seven finite gate points leave the LV lumen.',
    'Verify a cage-clear finite PW gate and a complete signed, unaliased filling envelope for the original acquisition.'],
  'rv-inflow-doppler-tricuspid': ['All 27 finite gate points leave the RV lumen at the early filling peak. The physical beam projects approximately 16 and 12 cm/s at the two prescribed peak instants.',
    'Verify a finite PW gate completely inside the moving RV blood pool at both filling peaks with the original readout supported by the acquired beam.'],
  'a5c-doppler-lvot': ['The peak finite gate lies inside visible LVOT blood, but the frozen beam projects the prescribed value of 1.02 m/s to about 0.88 m/s.',
    'Support the original peak with a finite cage-clear LVOT gate, complete signed envelope and measured Nyquist qualification.'],
  'a5c-doppler-aortic': ['The frozen beam projects the prescribed peak to about 1.24 m/s. The original 1.31 m/s and mean gradient require a complete qualified envelope.',
    'Prove the original peak and mean gradient from a complete signed synchronized CW trace through an open and visible aperture.'],
  'rv-outflow-doppler-pulmonary': ['The frozen beam projects the prescribed peak to about 0.66 m/s. The original entry reports 0.96 m/s.',
    'Prove the original peak from a complete acquired signed CW return through the moving pulmonary aperture and finite unobstructed blood path.'],
  'rv-focused-doppler-tr': ['The TR envelope is a separate prescribed example. The registered geometry has no independently governed backward jet for the reported peak or gradient.',
    'Govern a backward jet through the tricuspid valve and prove the finite unobstructed path and complete signed envelope before computing the gradient.'],
};
const VESSELS = {LVOT:'lvot', RVOT:'rvot', Ao:'aorta', PA:'pulmonary-artery', IVC:'ivc', Arch:'aortic-arch', DescAo:'descending-aorta'};
const VALVES = {
  MV:['mitral-hinge','mitral-sheet-a','mitral-sheet-b'], TV:['tricuspid-hinge','tricuspid-sheet-a','tricuspid-sheet-b'],
  AV:['aortic-hinge','aortic-cusp-a','aortic-cusp-b','aortic-cusp-c'],
  PV:['pulmonary-hinge','pulmonary-cusp-a','pulmonary-cusp-b','pulmonary-cusp-c'],
};
const portsFor = (name) => VALVES[name] ?? (name === 'papillary'
  ? ['left-anterior-papillary','left-posterior-papillary'] : ['wall','lumen'].map(layer => (VESSELS[name] ?? name.toLowerCase()) + '-' + layer));

const parse = (path) => JSON.parse(readFileSync(path, 'utf8'));
const write = (path, value) => writeFileSync(path, JSON.stringify(value, null, 2) + '\n');
const sha = (data) => createHash('sha256').update(data).digest('hex');
function claim(path, name) {
  const raw = readFileSync(path);
  return {path: 'echo-normal/' + name, bundle: 'batch', sha256: sha(raw), bytes: raw.length};
}
function modulePin(name) {
  const raw = readFileSync(new URL('../../../../../../lessons/ultrasound-anatomy/visits/echo-normal/' + name, import.meta.url));
  return {sha256: sha(raw), bytes: raw.length};
}
function ports() {
  return ['chambers','valves','chest'].flatMap((family) => {
    const owner = 'models/cardiac_echo_' + family + '/asset.record.json';
    const data = singlePackageAsset(parse(owner));
    const [revision] = data.revisions;
    const exterior = family === 'chest';
    return revision.exports.filter(({id}) => !id.startsWith('as-')).map(({id, sha256, bytes}) => ({
      id, label: id.replaceAll('-', ' '), file: id + '.mesh',
      ref: {asset: data.assetId, revision: revision.revisionId, export: id},
      sha256, bytes, tissue: exterior ? null : 'gland', displayOnly: exterior,
      ...(id === 'skin' && {skin: true}), color: exterior ? '#aaa39a' : '#a95257', opacity: exterior ? .32 : .75,
    }));
  });
}

function edges(paths, closed) {
  return paths.flatMap((path) => path.slice(0, closed ? path.length : -1).map(([x,y], i) => {
    const [u,v] = path[(i + 1) % path.length];
    return [x, y, u - x, v - y, (u - x) ** 2 + (v - y) ** 2];
  }));
}
function p95(first, second) {
  if (!first.length || !second.length) return first.length === second.length ? 0 : null;
  const distances = [];
  for (const [x, y, dx, dy, n] of first) {
    const steps = Math.max(1, Math.ceil(Math.sqrt(n) / .45));
    for (let i = 0; i < steps; i += 1) {
      const u = x + dx * i / steps;
      const v = y + dy * i / steps;
      let best = Infinity;
      for (const [a, b, ex, ey, norm] of second) {
        const rx = u - a;
        const ry = v - b;
        const t = norm ? Math.max(0, Math.min(1, (rx * ex + ry * ey) / norm)) : 0;
        best = Math.min(best, (rx - t * ex) ** 2 + (ry - t * ey) ** 2);
      }
      distances.push(Math.sqrt(best));
    }
  }
  distances.sort((a, b) => a - b);
  return distances[Math.ceil(distances.length * .95) - 1];
}
function compare(a, b, closed) {
  const first = edges(a, closed);
  const second = edges(b, closed);
  const referenceToPackedMm = p95(first, second);
  const packedToReferenceMm = p95(second, first);
  const pass = [referenceToPackedMm, packedToReferenceMm].every((v) => v !== null && v <= LIMIT);
  return {referenceToPackedMm, packedToReferenceMm, pass};
}
function contours(labels, {ordinaryCut, registeredCut}) {
  const pair = [ordinaryCut, registeredCut];
  return Object.fromEntries(labels.flatMap((id) => {
    if (id === 'papillary') return [[id, compare(...pair.map((cut) => cut.muscleCuts), true)]];
    if (VALVES[id]) return [[id, compare(...pair.map((cut) => cut.valveCuts.filter((row) => row.name === id).map((row) => row.points)), false)]];
    return ['wall','lumen'].map((surface) => [id + '/' + surface, compare(...pair.map((cut) => cut.chambers[id][surface]), true)]);
  }));
}
const dist = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));
function pairs(a, b) {
  const tests = [b, b.toReversed()].map((ref) => a.map((p, i) => dist(p, ref[i])));
  return Math.max(...tests[0]) <= Math.max(...tests[1]) ? tests[0] : tests[1];
}

const [bundle, freeze, output = join(bundle, 'visit.json')] = process.argv.slice(2);
const frozen = parse(freeze).cases.find(({id}) => id === 'echo-normal');
const source = parse('experiments/ultrasound-sweep/cases/echo/cases.json').find(({id}) => id === 'echo-normal');
const geometry = parse(join(bundle, 'audit-meshes.json'));
const physics = parse(join(bundle, 'physics.json')).chapters;
const parts = ports();
const active = [];
const heldChapters = {};
const chapters = {};
for (const row of frozen.acquisitions) {
  const {id, evidenceFrame, frames, title, viewImage} = row;
  if (HOLD[id]) {
    const [reason, reopen] = HOLD[id];
    heldChapters[id] = {evidenceFrame, reason, reopen,
      evidence: id === 'a2c-section' ? 'apical-contact-proof' : 'normal-physics'};
    continue;
  }
  const [labels, observation] = ACTIVE[id];
  const witness = geometry[id];
  const ray = physics[id];
  const groups = row.mode === 'color' ? ['color'] : labels;
  const checked = groups.flatMap((group) => {
    assert.ok(ray.groups[group].clear >= 2, id + ' ' + group);
    return ray.groups[group].examples.slice(0, 2);
  });
  const proof = {frame: evidenceFrame, phase: row.officialModelPhase, limitMm: LIMIT,
    contours: contours(labels, witness), visibleTargets: checked};
  const echo = {view: row.view, mode: row.mode, signal: row.signal, requiresChest: true,
    structures: labels, targets: checked};
  const saved = witness.poses[evidenceFrame];
  const marks = [];
  let measurement;
  if (id === 'rv-focused-section') {
    echo.measure = 'rv-fac';
    measurement = 'RV fractional area change 54%';
    proof.fac = {raySamples: [ray.groups['FAC-0'], ray.groups['FAC-1']],
      endpointErrorsMm: witness.fac.flatMap((actual, index) => {
        const expected = witness.facReference[index];
        return [dist(actual.base, expected.base), dist(actual.apex, expected.apex), ...pairs(actual.annulus, expected.annulus)];
      })};
  }
  if (id === 'subcostal-ivc-section') {
    echo.measure = 'ivc-width';
    measurement = 'IVC 17 → 7 mm · 59% collapse';
    proof.ivc = witness.ivc.map((actual, index) => ({widthMm: actual.widthMm,
      separateEndpointErrorsMm: pairs(actual.tips, witness.ivcReference[index].tips)}));
    const reference = witness.ivcReference[1];
    proof.calipers = {ivc: {pass: proof.ivc.every(({separateEndpointErrorsMm}) =>
      separateEndpointErrorsMm.every((error) => error <= LIMIT)),
      referenceEndpointsMm: reference.tips, referenceLengthMm: reference.widthMm,
      referenceSceneEndpointsMm: reference.worldTips.map((point) => {
        const [left, cranial, anterior] = bodyPoint(point);
        return [-left, anterior, cranial];
      })}};
    marks.push({id: 'ivc', part: 'ivc-lumen', axis: 'width', atMm: 77.6277, scene: true});
  }
  if (row.mode === 'color') {
    const color = ray.groups.color;
    proof.color = {positiveVisibleCells: color.clear, blockedCells: color.blocked, visibleSigns: color.visibleSigns};
  }
  proof.pass = Object.values(proof.contours).every(({pass}) => pass)
    && (proof.fac?.endpointErrorsMm ?? []).every((v) => v <= LIMIT)
    && (proof.ivc ?? []).every(({separateEndpointErrorsMm}) => separateEndpointErrorsMm.every((v) => v <= LIMIT));
  if (!proof.pass) console.error(id, JSON.stringify(proof));
  chapters[id] = proof;
  active.push({id, title, observation, viewImage, frames, evidenceFrame, acquisition: 'runtime-slicer',
    stepMm: 0, pose: saved, poseTimeline: {fields: ['width','beam'], rows: witness.poses.map((pose) => [pose.width,pose.beam])},
    parts: parts.map((part) => part.id), requiredParts: [...new Set(labels.flatMap(portsFor))], marks, exceptions: [], echo,
    ...(measurement && {measurement})});
}
const accuracy = {version: 1, pass: Object.values(chapters).every(({pass}) => pass), limitMm: LIMIT,
  chapters, baselineManifest: MANIFEST, workedReceiptSha256: RECEIPT};
write(join(bundle, 'accuracy.json'), accuracy);
const ids = new Set();
const record = {...source, title: 'Registered cardiac anatomy and right-heart measurements',
  summary: 'Modeled Worked echo. Follow the registered anatomy, signed color and acquired right-heart measurements.',
  impression: 'RV fractional area change is 54%. The IVC narrows from 17 to 7 mm through modeled respiration, a 59% collapse.',
  limitations: 'Readouts depend on acquisition of the RV and IVC. The separate ordinary chapters retain the published illustrations and their measurements.',
  views: active.filter(({viewImage}) => !ids.has(viewImage) && ids.add(viewImage)).map(({title, observation, viewImage}) =>
    ({title, image: viewImage, caption: observation})),
  workedSlicer: {
    coordinates: {voxelMm: 1, rasMmFromVoxel: [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]},
    runtimeSource: 'registered-echo', mediaRoot: 'wave5e-echo-normal/', material: {mode: 'authored-background'},
    parts, chapters: active,
    reportRequires: {chapters: ['rv-focused-section','subcostal-ivc-section'],
      unavailable: 'The registered impression is unavailable until RV and IVC evidence can be verified.'},
    reportHold: 'The original LV, atrial, pericardial and spectral findings remain in the held ordinary acquisitions.',
  },
};
const declaration = {version: 2, owner: 'echo', familyTitle: 'Cardiac ultrasound', standaloneSweep: 'cardiac',
  baselineManifest: MANIFEST, workedReceiptSha256: RECEIPT, record, approvedExceptions: {}, heldChapters, media: {},
  modules: {'wave5e-normal-physics.js': modulePin('wave5e-normal-physics.js')},
  proposedExceptions: [{category: 'signal-measurement',
    chapters: active.filter(({echo}) => echo.mode === 'color').map(({id}) => id),
    evidence: 'normal-physics', decision: 'Proposed for lead review',
    scope: 'Signed modeled color within acquired blood and the qualified fan in the three named saved acquisitions.'}],
  evidence: {
    'normal-accuracy': claim(join(bundle, 'accuracy.json'), 'accuracy.json'),
    'normal-physics': claim(join(bundle, 'physics.json'), 'physics.json'),
    'apical-contact-proof': claim(join(bundle, 'apical-contact-proof.json'), 'apical-contact-proof.json'),
  },
  verification: {accuracy: 'normal-accuracy', missingMesh: [
    {part: 'rv-lumen', affected: 'rv-focused-section', healthy: 'suprasternal-arch-section'},
    {part: 'ivc-lumen', affected: 'subcostal-ivc-section', healthy: 'psax-av-section'},
    {part: 'mitral-sheet-a', affected: 'a4c-color-mitral', healthy: 'suprasternal-arch-section'},
  ]},
};
const compact = new Map();
const encoded = JSON.stringify(declaration, (key, value) => {
  if (Array.isArray(value) && ['parts','requiredParts','rows','targets'].includes(key)) {
    const token = 'COMPACT-VALUE-' + compact.size;
    const multiline = key === 'rows' || (key === 'parts' && typeof value[0] === 'object');
    const joined = multiline ? '[\n              ' + value.map((row) => JSON.stringify(row)).join(',\n              ') + '\n            ]'
      : JSON.stringify(value);
    compact.set(token, joined);
    return token;
  }
  return value;
}, 2).replace(/"COMPACT-VALUE-\d+"/g, (token) => compact.get(JSON.parse(token))) + '\n';
assert.deepEqual(JSON.parse(encoded), declaration);
assert.ok(Buffer.byteLength(encoded) <= 250000 && encoded.split('\n').length <= 2500);
writeFileSync(output, encoded);
console.log(JSON.stringify({active: active.length, holds: Object.keys(heldChapters).length,
  pass: accuracy.pass, bytes: Buffer.byteLength(encoded), lines: encoded.split('\n').length, digest: sha(encoded)}));
if (!accuracy.pass) process.exitCode = 2;
