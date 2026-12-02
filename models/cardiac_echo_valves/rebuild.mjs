import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createValveParts, aorticRoot } from './valve-geometry.mjs';
import { aorticCorridor } from './flow-corridor.mjs';
import { asClockAnchors, asEjectionSeconds, registeredEjection, ordinaryEjection } from './as-clock.mjs';

const root = resolve(fileURLToPath(new URL('../..', import.meta.url)));
const expectedSources = {
  'experiments/ultrasound-sweep/cardiac/heart-geometry.js': 'fa2c0be77e3d6eff9b651de1dd5875cad6f806a7df0f4442137d11fdec03c89e',
  'experiments/ultrasound-sweep/cardiac/heart-vessels.js': 'd7a4b22c64feec8c04077e511d8b4885721e3eb2c8f8a12aaa5277fd8961f450',
  'experiments/ultrasound-sweep/cardiac/heart-slice.js': '60288db3458e852c39d0b10c88a38a4e51ce3f1af0c8489538faeeaa89aabe19',
  'experiments/ultrasound-sweep/cardiac/heart-poses.js': 'f9145662ea2111d66ced865e526a40d1b70bf9d4f83e608166946e1aaad64ebd',
  'experiments/ultrasound-sweep/cases/echo/playable-signals.js': '0b1b802b1741c480998773cdd5425f580e97cac694505b2851bfbeb61f52eb3d',
  'experiments/ultrasound-sweep/cases/echo/playable.js': 'c6d09ef1e7c2b26bd2b4ab3aa486b31b78574510ff357617e4b115e810408bee',
  'experiments/ultrasound-sweep/cardiac/measure/calculations.js': '6d97650734a283399beebf5d2ae5f37470c71a6d73779b214071775ff20ef61f',
  'experiments/ultrasound-sweep/cardiac/measure/protocol.js': 'f2afd26979a01dbf18ea619070ecb05a633b4914f5f24563e7f7ef4d6bb1a9d9',
};
const sha256 = buffer => createHash('sha256').update(buffer).digest('hex');
for (const [path, expected] of Object.entries(expectedSources)) {
  assert.equal(sha256(readFileSync(join(root, path))), expected, path);
}

const { heartFrame, probePlane } = await import('../../experiments/ultrasound-sweep/cardiac/heart-geometry.js');
const { outletValves } = await import('../../experiments/ultrasound-sweep/cardiac/heart-vessels.js');
const { flowCase, lvotPW } = await import('../../experiments/ultrasound-sweep/cases/echo/playable-signals.js');
const { BEAT_SECONDS } = await import('../../experiments/ultrasound-sweep/cardiac/measure/protocol.js');
const valveParts = createValveParts(heartFrame(0));
const chamberMotion = process.env.CARDIAC_CHAMBER_MOTION
  ? await import(new URL(process.env.CARDIAC_CHAMBER_MOTION, import.meta.url)) : null;

const [exportsPath, witnessPath] = process.argv.slice(2);
if (!exportsPath) throw new Error('Usage: node rebuild.mjs EXPORTS [WITNESS.json]');
mkdirSync(exportsPath, {recursive:true});
const normalReference = valveParts(heartFrame(0));
const asReference = valveParts(heartFrame(0.20), {variant:'aortic-stenosis'});
const referenceFor = Object.fromEntries([
  ...Object.entries(normalReference).map(([id, part]) => [id, {part, phase:0}]),
  ...Object.entries(asReference).filter(([id]) => id.startsWith('as-')).map(([id, part]) => [id, {part, phase:0.20}]),
]);
const claims = {};
function bytes({positions, indices}) {
  const buffer = Buffer.alloc(8 + 4 * (positions.length + indices.length));
  buffer.writeUInt32LE(positions.length / 3, 0);
  buffer.writeUInt32LE(indices.length / 3, 4);
  positions.forEach((value, i) => buffer.writeFloatLE(value, 8 + 4 * i));
  indices.forEach((value, i) => buffer.writeUInt32LE(value, 8 + 4 * (i + positions.length)));
  return buffer;
}

for (const [id, {part, phase}] of Object.entries(referenceFor)) {
  const payload = bytes(part);
  writeFileSync(join(exportsPath, id + '.mesh'), payload);
  claims[id] = {referencePhase:phase, sha256:sha256(payload), bytes:payload.length, triangles:part.indices.length / 3};
}

const phases = [0, 0.055, 0.096, 0.12, 0.18, 0.2, 0.25, 0.3, 0.35, 0.43, 0.52, 0.65, 0.8, 0.92, 1, 2];
const states = {};
for (const phase of phases) {
  const frame = heartFrame(phase);
  const moving = valveParts(frame);
  const restricted = valveParts(frame, {variant:'aortic-stenosis'});
  const parts = {...moving, ...Object.fromEntries(Object.entries(restricted).filter(([id]) => id.startsWith('as-')))};
  for (const [id, part] of Object.entries(parts)) {
    assert.deepEqual(part.indices, referenceFor[id].part.indices, id + '/' + phase + ' index correspondence');
    assert(part.positions.every(Number.isFinite), id + '/' + phase + ' finite geometry');
    if (phase === 1 || phase === 2) {
      assert.deepEqual(part.positions, valveParts(heartFrame(0), {variant:id.startsWith('as-') ? 'aortic-stenosis' : 'normal'})[id].positions);
    }
  }
  if (witnessPath) {
    const serialize = ({positions, indices, ...rest}) => ({positions:Array.from(positions), ...rest});
    const sourceRestricted = outletValves({...frame.motion, aorticOpen:frame.motion.aorticOpen * 0.22})
      .filter(detail => detail.name === 'AV');
    states[phase] = {
      motion:frame.motion, parts:Object.fromEntries(Object.entries(parts).map(([id, part]) => [id, serialize(part)])),
      sourceLeaflets:frame.details.filter(detail => detail.material === 'leaflet'), sourceRestricted,
      annuli:{mitral:frame.chambers.LV.lumen.at(-1), tricuspid:frame.chambers.RV.lumen.at(-1)},
      lumen:Object.fromEntries(['LVOT','Ao','RVOT','PA'].map(id => [id, frame.vessels[id].lumen[0]])),
      diameterRing:chamberMotion?.diameterRing(frame, 'LVOT', 21),
      loaded: Object.fromEntries(
        [...(chamberMotion?.registeredEchoParts(frame,{lvotDiameterMm:21}) ?? [])]
          .filter(([id]) => ['lvot-lumen','aorta-lumen','rvot-lumen','pulmonary-artery-lumen'].includes(id))
          .map(([id, {positions,indices,lateralTriangleCount}]) => [id, {positions:Array.from(positions),
            indices:Array.from(indices), lateralTriangleCount}])
      ),
    };
  }
}

if (witnessPath) {
  const views = ['plax','psax-av','psax-mv','a4c','a5c','rv-inflow','rv-outflow','subcostal-sax'];
  const serialize = ({positions}) => Array.from(positions);
  const ejectionStates = Object.fromEntries(Array.from({length: 241}, (_, index) => {
    const phase = index * .00125 + .05;
    const parts = valveParts(heartFrame(phase), {variant:'aortic-stenosis'});
    const chamber = chamberMotion?.registeredEchoParts(heartFrame(phase), {lvotDiameterMm:21});
    return [phase.toFixed(5), {
      valve:Object.fromEntries(Object.entries(parts).filter(([id]) => id.startsWith('as-'))
        .map(([id, part]) => [id, serialize(part)])),
      lvot:chamber && {positions:serialize(chamber.get('lvot-lumen')), indices:Array.from(chamber.get('lvot-lumen').indices)},
    }];
  }));
  const witness = {
    claims, aorticRoot, aorticCorridor, states, ejectionStates,
    asClock:{asClockAnchors, asEjectionSeconds, registeredEjection, ordinaryEjection},
    profiles:{beatSeconds:BEAT_SECONDS, cw:flowCase.knots, pw:lvotPW.knots},
    planes:Object.fromEntries(views.map(id => [id, probePlane(0,id)])),
  };
  writeFileSync(witnessPath, JSON.stringify(witness) + '\n');
}
process.stdout.write(JSON.stringify(claims, null, 2) + '\n');
