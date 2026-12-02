import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {aorticCorridor, colorVelocity, cwVelocity} from './flow-corridor.mjs';

const [path, evidence] = process.argv.slice(2);
const source = JSON.parse(readFileSync(path));
const fixture = JSON.parse(readFileSync(evidence));
const as = source.cases.find(({id}) => id === 'echo-aortic-stenosis');
const occurs = () => true;
for (const [id, {towardPositivePeakMps: expected, peakEligibleRadialDistanceMm: distance}] of Object.entries(fixture.beams)) {
  const {plane: {origin, down, depth}} = as.acquisitions.find(chapter => chapter.id === id);
  const peak = cwVelocity(origin, down, depth, aorticCorridor.peak, occurs);
  assert(Math.abs(peak - expected) < 1e-9, id);
  assert(distance < .68 * aorticCorridor.radiusAt(0), id);
  assert.equal(cwVelocity(origin, down, depth, aorticCorridor.peak, () => false), undefined, id);
}
const {orifice, axis, peak} = aorticCorridor;
const probeBefore = orifice.map((value, i) => value - axis[i]);
const probeAfter = orifice.map((value, i) => value + axis[i]);
assert(Math.abs(colorVelocity(orifice, probeBefore, peak, occurs) + peak) < 1e-9);
assert(Math.abs(colorVelocity(orifice, probeAfter, peak, occurs) - peak) < 1e-9);
const orthogonal = [0, axis[2], -axis[1]];
const probePerpendicular = orifice.map((value, i) => value - orthogonal[i]);
assert(Math.abs(colorVelocity(orifice, probePerpendicular, peak, occurs)) < 1e-10);
assert.equal(colorVelocity(orifice, probeBefore, peak, () => false), undefined);
assert.equal(colorVelocity(orifice.map((value, i) => value + 25 * axis[i]), probeBefore, peak, occurs), undefined);
console.log('Signed color, projected CW peaks, perpendicular beam, hidden and off-corridor controls passed.');
