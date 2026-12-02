/** Exercise the emitted Worked carotid signal module against changed and missing gate inputs. */
import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const location = name => pathToFileURL(resolve(process.argv[2], name));
const {dopplerDecorator} = await import(location('wave5c-worked-doppler.js'));
const {carotidRatios} = await import(location('wave5c-carotid-ratios.js'));
const empty = () => {};
const context = {canvas: {width: 80, height: 60}, save: empty, restore: empty,
  strokeRect: empty, beginPath: empty, moveTo: empty, lineTo: empty, stroke: empty,
  fillRect: empty, fillText: empty, drawImage: empty};
globalThis.document = {createElement() {
  const canvas = {getContext: () => ({canvas, createImageData: (width, height) =>
    ({data: new Uint8ClampedArray(width * height * 4)}), putImageData: empty})};
  return canvas;
}};

const plane = {contact: [0, 0, 0], width: [1, 0, 0], beam: [0, 1, 0], normal: [0, 0, 1],
  mmPerUnit: 1, fieldWidthMm: 20, fieldDepthMm: 15};
const raster = {columns: 80, rows: 60, pitchMm: .25, origin: [40, 0]};
const gray = new Uint8Array(raster.columns * raster.rows).fill(60);
const section = (left, right, shallow, deep) => ({status: 'section', plane,
  loops: [[ [left, shallow], [right, shallow], [right, deep], [left, deep] ]]});
const lumen = section(-3, 3, 8, 14);
const geometry = {raster, gray, sections: new Map([['lumen', lumen]])};
const angle = degrees => [[0, 0, 0], [Math.sin(degrees * Math.PI / 180), Math.cos(degrees * Math.PI / 180), 0]];
const chapter = {id: 'right-distal-cca', frames: 29, doppler: {
  lumen: 'lumen', gateVoxel: [0, 11, 0], centerlineVoxel: angle(58), frequencyMHz: 5, prfHz: 18000,
  lengthMm: 2, colorHalfSizeMm: [5, 5], station: {side: 'right', segment: 'cca-dist',
    physiologicalDirection: 'cranial', waveform: [[0, 16], [.175, 72], [.27, 44], [.62, 27], [1, 16]]},
}};
const decorated = dopplerDecorator();
const replay = (result = geometry, doppler) => decorated({context, plane, result,
  chapter: doppler ? {...chapter, doppler: {...chapter.doppler, ...doppler}} : chapter,
  frame: 5, overlay: true}).evidence;

const first = replay();
assert.equal(first.status, 'measured');
assert.ok(first.coloredPixels > 0);
assert.equal(replay({...geometry, sections: new Map()}).status, 'unavailable', 'missing active lumen at the same pose');
assert.deepEqual(replay(), first, 'same-pose geometry restored');
const dark = gray.slice();
dark[(41 * raster.columns) + 40] = 0;
assert.match(replay({...geometry, gray: dark}).reason, /obscured/, 'shadow between the old three sample positions');
assert.deepEqual(replay(), first, 'same-pose visibility restored');
assert.match(replay(geometry, {gateVoxel: [0, 11, .01]}).reason, /outside lumen/);
assert.match(replay(geometry, {gateVoxel: [0, 8.9, 0]}).reason, /outside lumen/);
const plaque = new Map(geometry.sections).set('plaque', section(-1, 1, 10, 10.5));
assert.match(replay({...geometry, sections: plaque}, {plaque: 'plaque'}).reason, /outside lumen/);
assert.equal(replay(geometry, {centerlineVoxel: angle(61)}).measurements, null);
const color = replay(geometry, {centerlineVoxel: angle(70), colorOnly: true});
assert.equal(color.status, 'color');
assert.equal(color.measurements, null);
assert.ok(color.coloredPixels > 0);
assert.equal(replay(geometry, {prfHz: 1000}).status, 'aliased');
assert.equal(replay(geometry, {prfHz: 1000}).measurements, null);
assert.notEqual(replay(geometry, {centerlineVoxel: angle(122)}).direction, first.direction);

const plans = {right: {cca: 'cca', ica: ['before', 'jet', 'beyond']}};
const reading = (segment, psvCmS, side = 'right', visit = 'carotid-plaque') =>
  ({visit, side, segment, status: 'measured', measurements: {psvCmS, edvCmS: 20}});
const readings = {beyond: reading('ica-beyond', 122), cca: reading('cca-dist', 72),
  jet: reading('ica-jet', 207), before: reading('ica-before', 94)};
const ratios = samples => carotidRatios('carotid-plaque', plans, samples).right;
assert.deepEqual(ratios(readings), {value: 207 / 72, cca: 'cca', strongestIca: 'jet'});
assert.equal(ratios({...readings, jet: reading('ica-jet', 207, 'left')}), null);
assert.equal(ratios({...readings, cca: reading('cca-dist', 72, 'right', 'carotid-normal')}), null);
assert.equal(ratios({...readings, beyond: {...readings.beyond, status: 'unavailable'}}), null);
assert.equal(ratios({...readings, before: reading('eca', 94)}), null);
console.log('Worked Doppler geometry, full visibility, restoration, angle, alias, polarity and scoped ratio probes passed.');
