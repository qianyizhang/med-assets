import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {distalCcaCalipers} from './caliper-record.js';
import {duplexStations, duplexSample} from './duplex.js';
import {colorMask, colorPixels, colorStation, gatePlacement, sampleGate} from './gate.js';

const stations = duplexStations(JSON.parse(readFileSync(new URL('protocol.json', import.meta.url))));
const view = {
  widthPx: 80, heightPx: 80, mmPerPx: .25, centerPx: [40, 0],
  width: [1, 0, 0], beam: [0, 1, 0], contact: [0, 0, 0],
};
const gate = {
  centerPx: [40, 40], diameterMm: 6, wallPoints: [[0, 7, 0], [0, 13, 0]],
  beamDirection: [.5, Math.sqrt(.75), 0], flowDirection: [1, 0, 0],
};
const station = stations.find(row => row.side === 'left' && row.segment === 'cca-dist');
const bulb = {side: 'left', segment: 'bulb'};
assert.equal(colorStation(bulb, stations), station);
assert.equal(colorStation({...bulb, segment: 'eca'}, stations), null);
assert.equal(sampleGate({...gate, steeringSupported: false}), null);
const sample = sampleGate(gate, {offset: -.5, prfHz: 6500});
assert.ok(Math.abs(sample.angleDeg - 60) < 1e-8);
assert.equal(sample.gate.radiusFraction, .5);
assert.equal(duplexSample(station, sample).status, 'measured');
assert.equal(gatePlacement(view, gate, -.5).y, 34);
assert.equal(gatePlacement(view, gate, .5).y, 46);
assert.equal(gatePlacement(view, {...gate, beamDirection: view.width}).outside, true);
const measured = {...station, gate, views: {longitudinal: view}};
assert.equal(distalCcaCalipers(measured, view).lengthMm, 6);
assert.equal(distalCcaCalipers({...measured, gate: {...gate, diameterMm: 7}}, view), null);

// Two separate vessels are visible. Only the component at the gate may receive color.
const data = new Uint8ClampedArray(5 * 5 * 4);
for (let y = 0; y < 5; y++) {
  for (const x of [1, 3]) data.set([255, 0, 0, 255], (5 * y + x) * 4);
}
const mask = colorMask({width: 5, height: 5, data}, [1, 2]);
const pixels = colorPixels(mask, station, sample, .166);
assert.ok(pixels[11 * 4 + 3] > 0);
assert.equal(pixels[13 * 4 + 3], 0);
assert.equal(data[13 * 4], 255);
