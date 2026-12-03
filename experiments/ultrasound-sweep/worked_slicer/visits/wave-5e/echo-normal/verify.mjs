import assert from 'node:assert/strict';
import {copyFile, mkdir, readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chapters, sample} from '../../../../cases/echo/playable.js';

const [candidate, bundle] = process.argv.slice(2);
assert.ok(candidate && bundle, 'usage: node verify.mjs E2_CANDIDATE NORMAL_BUNDLE');
const assembled = join(resolve(candidate), 'ultrasound-player/wave5e/cardiac');
const local = (name) => pathToFileURL(join(assembled, name));
globalThis.fetch = async (url) => new Response(await readFile(url), {status: 200});
const geometry = await import(local('heart-geometry.js'));
const visibility = await import(local('chest-visibility.js'));
const ordinary = JSON.parse(await readFile(new URL('../../../../cases/echo/cases.json', import.meta.url)));
const record = ordinary.find(({id}) => id === 'echo-normal');
const authored = new URL('../../../../../../lessons/ultrasound-anatomy/visits/echo-normal/', import.meta.url);
const {colorCells, contains, projectedVelocity, wrapVelocity} = await import(new URL('wave5e-normal-physics.js', authored));
const declared = JSON.parse(await readFile(new URL('visit.json', authored)));
const evidence = JSON.parse(await readFile(join(bundle, 'accuracy.json')));
assert.equal((await geometry.initializeHeartGeometry()).status, 'ready');

const cage = {};
for (const id of ['skin', 'bones', 'cartilage']) {
  const raw = await readFile('models/cardiac_echo_chest/exports/r01/' + id + '.mesh');
  const positions = 3 * raw.readUInt32LE(0);
  const indices = 3 * raw.readUInt32LE(4);
  cage[id] = {
    positions: Float32Array.from({length: positions}, (_, i) => raw.readFloatLE(8 + i * 4)),
    indices: Uint32Array.from({length: indices}, (_, i) => raw.readUInt32LE(8 + (positions + i) * 4)),
  };
}
visibility.installChestVisibility(cage);

// Load the exact owned decorator with its browser factory replaced by a
// no-op entry point. The E2 registered heart and exact cage remain live.
const fixture = join(resolve(bundle), 'decorator-fixture');
await mkdir(fixture, {recursive: true});
await Promise.all(['acquisition.js','wave5e-normal-physics.js'].map((name) =>
  copyFile(new URL(name, authored), join(fixture, name))));
await writeFile(join(fixture, 'wave5e-echo-runtime.js'), 'export function createEchoAcquisition() {}\n');
const {decorateEcho} = await import(pathToFileURL(join(fixture, 'acquisition.js')));
const results = {};
const round = (number) => Math.round(number);
for (const chapter of declared.record.workedSlicer.chapters) {
  const frozen = chapters(record).find(({id}) => id === chapter.id);
  const {phase, plane} = sample(frozen, chapter.evidenceFrame, record);
  const shadow = visibility.colorShadow(plane);
  const scan = (p, options) => {
    const heart = geometry.heartFrame(p, options);
    return {heart, cut: geometry.heartSection(heart, plane)};
  };
  const checkTargets = (points) => {
    const checked = visibility.checkWorldTargets(plane, points);
    return {...checked, available: checked.status === 'clear'};
  };
  assert.ok(checkTargets(chapter.echo.targets).available, chapter.id + ' saved targets');
  const operations = [];
  const ctx = {
    fillRect(...args) { operations.push(args); }, strokeRect(...args) { operations.push(args); },
    stroke() {}, save() {}, restore() {}, beginPath() {}, moveTo() {}, lineTo() {},
  };
  const options = chapter.echo.measure === 'ivc-width' ? {ivcProfile: 'worked', respiratorySeconds: 9} : {};
  const input = {
    ...scan(phase, options), chapter, phase, plane, frame: chapter.evidenceFrame,
    checkTargets, colorShadow: shadow, sampleHeart: scan, ctx, canvas: {width: 396, height: 322}, overlay: true,
  };
  const result = decorateEcho(input);
  if (chapter.echo.mode === 'color') {
    const signal = chapter.echo.signal;
    assert.equal(result.status, 'measured', chapter.id);
    assert.ok(operations.length >= 25, chapter.id);
    operations.length = 0;
    assert.deepEqual(decorateEcho({...input, overlay: false}), result);
    assert.equal(operations.length, 0, chapter.id + ' grayscale contains no color tiles');
    for (const cell of colorCells(signal, phase, plane, input.heart, input.cut, shadow).values()) {
      assert.ok(contains(input.cut.chambers[cell.tissue].lumen, cell.point));
      assert.ok(!contains(input.cut.muscleCuts, cell.point));
      assert.equal(cell.displayed, wrapVelocity(cell.raw, 55));
    }
    const wrongPool = Object.fromEntries(Object.entries(input.cut.chambers).map(([name, shell]) =>
      [name, {...shell, lumen: []}]));
    assert.equal(colorCells(signal, phase, plane, input.heart, {...input.cut, chambers: wrongPool}, shadow).size, 0);
    assert.equal(colorCells(signal, 0, plane, input.heart, input.cut, shadow).size, 0);
    assert.equal(colorCells(signal, phase, plane, input.heart, input.cut, () => true).size, 0);
    results[chapter.id] = {readout: result.readout, ...result.evidence.color};
  } else if (chapter.echo.measure) {
    assert.equal(result.status, 'measured', chapter.id);
    assert.equal(result.readout, chapter.measurement);
    const drop = decorateEcho({...input, checkTargets: () => ({available: false, samples: []})});
    assert.equal(drop.status, 'unavailable');
    if (chapter.echo.measure === 'ivc-width') {
      assert.equal(round(result.calipers.ivc.lengthMm), 7);
      assert.equal(result.calipers.ivc.status, 'measured');
      const reference = evidence.chapters[chapter.id].calipers.ivc.referenceEndpointsMm;
      for (const [i, point] of result.calipers.ivc.endpointsMm.entries()) {
        const error = Math.hypot(...point.map((v, j) => v - reference[i][j]));
        assert.ok(error < 0.5);
      }
    }
    results[chapter.id] = {readout: result.readout, ...result.evidence};
  }
}
assert.equal(projectedVelocity(80, [0,1,0], [1,0,0]), -0);
assert.equal(projectedVelocity(80, [0,1,0], [0,1,0]), -80);
assert.equal(projectedVelocity(80, [0,1,0], [0,-1,0]), 80);
assert.equal(wrapVelocity(80, 55), -30);
assert.equal(wrapVelocity(-80, 55), 30);
await writeFile(join(bundle, 'decorator-tests.json'), JSON.stringify({pass: true, results}, null, 2) + '\n');
console.log(JSON.stringify(results));
