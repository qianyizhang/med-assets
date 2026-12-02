import assert from 'node:assert/strict';
import test from 'node:test';
import {createBModeVolume, createMeshBModeRenderer} from './mesh-bmode.js';
import {
  createScanPlane, linearRaster, rasterizeSection, scanPixel, sectionCaliper, prepareMeshShell,
  sliceMeshParts, sliceMeshShell,
} from './mesh-slicer.js';

const positions = [
  -1, 1, -1,  1, 1, -1,  1, 3, -1,  -1, 3, -1,
  -1, 1,  1,  1, 1,  1,  1, 3,  1,  -1, 3,  1,
];
const indices = [
  0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7,
  0, 1, 5, 0, 5, 4, 2, 3, 7, 2, 7, 6,
  1, 2, 6, 1, 6, 5, 3, 0, 4, 3, 4, 7,
];
const shell = prepareMeshShell(positions, indices);
const makePlane = (extra = {}, mmPerUnit = 1) => createScanPlane({
  contact: [0, 0, 0], width: [1, 0, 0], beam: [0, 1, 0], fieldWidthMm: 6, fieldDepthMm: 8, ...extra,
}, mmPerUnit);

test('requires a closed manifold and separates unavailable meshes, negative sections and pose-only surfaces', () => {
  const open = prepareMeshShell(positions, indices.slice(3));
  assert.equal(open.reason, 'open-shell');
  assert.equal(prepareMeshShell(positions, indices.concat(indices.slice(0, 3))).reason, 'non-manifold-edge');
  assert.equal(prepareMeshShell(positions, [0, 1, 99]).reason, 'invalid-triangle');
  assert.equal(prepareMeshShell([0, 0, 0, 1, 0, 0, 2, 0, 0], [0, 1, 2]).reason, 'degenerate-triangle');
  const tetraVertices = [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, -1, 0, 0, 0, -1, 0, 0, 0, -1];
  const tetraFaces = [0, 2, 1, 0, 1, 3, 0, 3, 2, 1, 2, 3, 0, 5, 4, 0, 4, 6, 0, 6, 5, 4, 5, 6];
  assert.equal(prepareMeshShell(tetraVertices, tetraFaces).reason, 'non-manifold-vertex');
  assert.equal(shell.status, 'ready');
  const results = sliceMeshParts([
    {id: 'closed', shell}, {id: 'open', shell: open}, {id: 'missing'},
    {id: 'torso', shell: open, role: 'pose-only'},
  ], makePlane({contact: [0, 0, 5]}));
  assert.equal(results.get('open').status, 'unavailable');
  assert.equal(results.get('missing').reason, 'mesh-missing');
  assert.equal(results.get('closed').status, 'empty');
  assert.equal(results.has('torso'), false);
});

test('exact and near grazing cases close, oblique lengths stay in millimetres', () => {
  const width = [Math.SQRT1_2, 0, Math.SQRT1_2];
  assert.throws(() => makePlane({width: [1, 1, 0]}), RangeError);
  const plane = makePlane({width}, 1.5);
  const oblique = sliceMeshShell(shell, plane);
  assert.equal(oblique.status, 'section');
  assert.equal(oblique.loops.length, 1);
  assert.equal(sectionCaliper(oblique, {axis: 'depth', atMm: 0}).lengthMm, 3);
  assert.ok(Math.abs(sectionCaliper(oblique, {axis: 'width', atMm: 3}).lengthMm - 3 * Math.SQRT2) < 1e-12);
  assert.equal(sliceMeshShell(shell, makePlane({contact: [0, 0, 1]})).status, 'empty');
  assert.equal(sliceMeshShell(shell, makePlane({contact: [0, 0, 1 - 1e-6]})).status, 'section');
  assert.equal(sliceMeshShell(shell, makePlane({contact: [0, 0, 2], width})).status, 'empty');
  const nearCorner = sliceMeshShell(shell, makePlane({contact: [0, 0, 2 - 1e-6], width}));
  assert.equal(nearCorner.status, 'section');
});

test('nested masks preserve both tissue identities and the active field masks the crop', () => {
  const inner = prepareMeshShell(positions.map((value, i) => i % 3 === 1 ? (value - 2) * .45 + 2 : value * .45), indices);
  const plane = makePlane();
  const raster = linearRaster(plane, 160, 100);
  const center = scanPixel(raster, [0, 2]).map(Math.round);
  const [x, y] = center;
  for (const source of [shell, inner]) {
    const mask = rasterizeSection(sliceMeshShell(source, plane), raster);
    assert.equal(mask[y * raster.columns + x], 1);
    assert.equal(mask[y * raster.columns], 0);
  }
  const render = createMeshBModeRenderer({columns: 160, rows: 100});
  const parts = [
    {id: 'cortex', shell, tissue: 'cortex'}, {id: 'hilum', shell: inner, tissue: 'hilum'},
    {id: 'missing', tissue: 'lumen'},
  ];
  const first = render(plane, parts, [{id: 'short', part: 'cortex', axis: 'depth', atMm: 0}]);
  const gray = first.gray.slice();
  const second = render(plane, parts, [], true);
  assert.deepEqual(second.gray, gray);
  assert.equal(first.calipers.get('short').lengthMm, 2);
  assert.equal(second.status.get('cortex'), 'section');
  assert.equal(second.status.get('hilum'), 'section');
  assert.equal(second.status.get('missing'), 'unavailable');
  const i = y * raster.columns + x;
  assert.ok(gray[i] > gray[i + 8]);
  assert.ok(second.pixels[4 * i] > second.pixels[4 * i + 1]);
});

test('a physical endpoint off the acquired field remains unavailable and is auditable', () => {
  const plane = makePlane({fieldWidthMm: 1.8});
  const result = sectionCaliper(sliceMeshShell(shell, plane), {axis: 'width', atMm: 2});
  assert.deepEqual(result, {status: 'unavailable', reason: 'outside-field', outsideFieldEndpointsMm: [[-1, 2], [1, 2]]});
});

test('an anterior wall caliper selects the first depth interval', () => {
  const far = positions.map((value, i) => i % 3 === 1 ? 4 + (value - 1) * 1.5 : value);
  const combined = prepareMeshShell([...positions, ...far], [...indices, ...indices.map(i => i + 8)]);
  const section = sliceMeshShell(combined, makePlane());
  const mark = {axis: 'depth', atMm: 0};
  assert.deepEqual(sectionCaliper(section, mark).endpointsMm, [[0, 4], [0, 7]]);
  assert.deepEqual(sectionCaliper(section, {...mark, span: 'anterior'}).endpointsMm, [[0, 1], [0, 3]]);
});

test('a cortical caliper stops on the enclosed hilar shell', () => {
  const innerShell = prepareMeshShell(positions.map((value, i) => i % 3 === 1
    ? 2 + (value - 2) * .5 : value * .5), indices);
  const plane = makePlane();
  const outer = sliceMeshShell(shell, plane);
  const inner = sliceMeshShell(innerShell, plane);
  const mark = {axis: 'depth', atMm: 0, innerPart: 'hilum'};
  assert.deepEqual(sectionCaliper(outer, mark, inner).endpointsMm, [[0, 1], [0, 1.5]]);
  assert.equal(sectionCaliper(outer, mark).status, 'unavailable');
  assert.equal(sectionCaliper(outer, mark, outer).reason, 'inner-shell-not-enclosed-on-caliper');
});

test('a cyst transmits more signal to its posterior ray than a fluid control', () => {
  const render = createMeshBModeRenderer({columns: 180, rows: 150, sampleMaterial: () => 80});
  const plane = makePlane();
  const cyst = render(plane, [{id: 'cyst', shell, tissue: 'simple-cyst'}]);
  const raster = cyst.raster;
  const offset = (x, y) => {
    const [col, row] = scanPixel(raster, [x, y]).map(Math.round);
    return row * raster.columns + col;
  };
  assert.ok(cyst.gray[offset(0, 2)] <= 12);
  const enhanced = cyst.gray[offset(0, 5)];
  const lateral = cyst.gray[offset(2, 5)];
  const control = render(plane, [{id: 'fluid', shell, tissue: 'fluid'}]);
  assert.ok(enhanced > control.gray[offset(0, 5)]);
  assert.equal(lateral, control.gray[offset(2, 5)]);
});

test('the cast shadow suppresses posterior tissue in grayscale and overlay', () => {
  const posterior = prepareMeshShell(positions.map((value, i) => i % 3 === 1 ? value + 4 : value), indices);
  const parts = [{id: 'tissue', shell: posterior, tissue: 'liver'}, {id: 'stone', shell, tissue: 'calculus'}];
  const render = createMeshBModeRenderer({columns: 160, rows: 100});
  const plane = makePlane();
  const read = (result, [x, y]) => {
    const [col, row] = scanPixel(result.raster, [x, y]).map(Math.round);
    const offset = (row * result.raster.columns + col) * 4;
    return [...result.pixels.slice(offset, offset + 3)];
  };
  const clear = read(render(plane, parts, [], true), [0, 6]);
  assert.ok(Math.max(...clear) > 35);
  assert.deepEqual(read(render(plane, parts, [], false, null, 'stone'), [0, 6]), [0, 0, 0]);
  assert.deepEqual(read(render(plane, parts, [], true, null, 'stone'), [0, 6]), [0, 0, 0]);
});

test('volume background is trilinear in native coordinates and a strong interface casts a shadow', () => {
  const sample = createBModeVolume(Uint8Array.of(0, 1, 2, 3, 4, 5, 6, 7),
    {shape: [2, 2, 2], origin: [10, 20, 30], offsetHu: 0, stepHu: 2});
  assert.equal(sample(10.5, 20.5, 30.5), 7);
  assert.ok(Number.isNaN(sample(9, 20, 30)));
  const render = createMeshBModeRenderer({columns: 160, rows: 100, sampleMaterial: (x, y) => x > 0 && y > 4 && y < 6 ? 1000 : 75});
  const plane = makePlane({fieldDepthMm: 14});
  const {raster, gray} = render(plane, []);
  const mean = (x, start, end) => {
    let sum = 0;
    for (let i = start; i < end; i += 1) {
      const [col, row] = scanPixel(raster, [x, i]).map(Math.round);
      sum += gray[col + raster.columns * row];
    }
    return sum / (end - start);
  };
  assert.ok(mean(1.5, 8, 13) < mean(-1.5, 8, 13) * .78);
});

test('disconnected components on opposite sides cannot create a false coplanar section', () => {
  const below = positions.map((value, i) => i % 3 === 2 ? value - 1 : value);
  const above = positions.map((value, i) => i % 3 === 2 ? value + 1 : value);
  const combined = prepareMeshShell([...below, ...above], [...indices, ...indices.map(i => i + 8)]);
  assert.equal(sliceMeshShell(combined, makePlane()).status, 'empty');
});

test('overlay partitions give the earlier source label priority without adding echoes', () => {
  const render = createMeshBModeRenderer({columns: 160, rows: 100});
  const parts = [{id: 'gland', shell, tissue: 'thyroid', overlayPartitions: [
    {sourceX: [-.5, .5], tint: [0, 255, 0]}, {sourceX: [-1, 1], tint: [255, 0, 0]},
  ]}];
  const plane = makePlane();
  const gray = render(plane, parts).gray.slice();
  const colored = render(plane, parts, [], true);
  assert.deepEqual(colored.gray, gray);
  const pixel = p => {
    const [x, y] = scanPixel(colored.raster, p).map(Math.round);
    return colored.pixels.slice((y * colored.raster.columns + x) * 4, (y * colored.raster.columns + x) * 4 + 3);
  };
  assert.ok(pixel([0, 2])[1] > pixel([0, 2])[0]);
  assert.ok(pixel([.75, 2])[0] > pixel([.75, 2])[1]);
});

test('runtime honors open partition bounds from the serialized measurement request', () => {
  const plane = makePlane();
  const marks = JSON.parse('[{"id":"right","part":"thyroid","axis":"width","atMm":2,"sourceX":[0.5,null]},{"id":"left","part":"thyroid","axis":"width","atMm":2,"sourceX":[null,0.5]}]');
  const result = createMeshBModeRenderer({columns: 100, rows: 100})(
    plane, [{id: 'thyroid', tissue: 'thyroid', shell}], marks,
  );
  assert.deepEqual(result.calipers.get('right').endpointsMm, [[.5, 2], [1, 2]]);
  assert.deepEqual(result.calipers.get('left').endpointsMm, [[-1, 2], [.5, 2]]);
});

test('a grazing section between pixel centers stays distinct from a true finite-field miss', () => {
  const tiny = prepareMeshShell(positions.map((v, i) => i % 3 === 0 ? .001 * v : v), indices);
  const make = (shell, plane) => createMeshBModeRenderer({columns: 100, rows: 100})(
    plane, [{id: 'node', tissue: 'cortex', shell}], [{id: 'g', part: 'node', axis: 'depth', atMm: 0}],
  );
  const hit = make(tiny, makePlane());
  assert.equal(hit.status.get('node'), 'section');
  assert.equal(hit.calipers.get('g').lengthMm, 2);
  assert.ok(!rasterizeSection(hit.sections.get('node'), hit.raster).some(Boolean));
  const touch = make(shell, makePlane({contact: [4, 0, 0]}));
  assert.equal(touch.status.get('node'), 'empty');
  assert.equal(touch.sections.get('node').status, 'empty');
  assert.equal(touch.calipers.get('g').status, 'unavailable');
  const enclosing = make(shell, makePlane({contact: [0, 1.5, 0], fieldDepthMm: 1, fieldWidthMm: 1}));
  assert.equal(enclosing.status.get('node'), 'section');
  const crossing = make(shell, makePlane({contact: [0, 1.5, 0], fieldDepthMm: 1}));
  assert.equal(crossing.status.get('node'), 'section');
});

test('missing native CT samples stay black in grayscale and overlay', () => {
  const renderer = createMeshBModeRenderer({columns: 100, rows: 100, sampleMaterial: x => x < 0 ? NaN : 80});
  for (const overlay of [false, true]) {
    const frame = renderer(makePlane(), [{id: 'gland', tissue: 'thyroid', shell}], [], overlay);
    const pixelAt = x => {
      const [col, row] = scanPixel(frame.raster, [x, 2]).map(Math.round);
      const start = 4 * (row * frame.raster.columns + col);
      return Array.from(frame.pixels.slice(start, start + 4));
    };
    assert.deepEqual(pixelAt(-.5), [0, 0, 0, 255]);
    assert.ok(pixelAt(.5)[0] > 0);
  }
});
