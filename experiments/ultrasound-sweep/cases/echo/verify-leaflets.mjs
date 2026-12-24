// Check the three animated cusps in the ordinary Worked player.
import assert from 'node:assert/strict';

const root = process.argv[2];
assert.ok(root, 'Supply the Worked player root URL.');
const { chromium } = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({
  executablePath: process.env.MODEL_SURVEY_BROWSER, chromiumSandbox: true, args: ['--enable-unsafe-swiftshader'],
});

try {
  const page = await browser.newPage();
  const route = new URL('tours/echo/echo-aortic-stenosis-sweep.html?chapter=psax-av-section&frame=24', root);
  await page.goto(route.href);
  await page.locator('canvas#pose[data-scene-ready]').waitFor();
  const result = await page.evaluate(async () => {
    const [{ createCaseModel }, acquisition] = await Promise.all([
      import('../../cases/echo/playable-scene.js'), import('../../cases/echo/playable.js'),
    ]);
    const record = JSON.parse(document.querySelector('#record').textContent);
    const chapter = acquisition.chapters(record).find(({ id }) => id === 'psax-av-section');
    const n = chapter.evidenceFrame;
    const source = acquisition.sample(chapter, n, record);
    const model = await createCaseModel(record, chapter);
    model.update(chapter, n);
    const cusp = (root, name) => root.getObjectByName('Aortic valve cusp ' + name);
    const sourceParts = source.frame.details.filter(({ name, material }) => name === 'AV' && material === 'leaflet');
    const candidateParts = [1, 2, 3].map((name) => cusp(model.anatomy, name)).filter(Boolean);
    if (candidateParts.length !== 3) throw Error('Expected three independent source cusps.');

    const sourceError = (mesh, rows) => {
      const coordinates = mesh.geometry.attributes.position.array;
      return Math.max(...rows.flat(2).map((value, i) => Math.abs(value - coordinates[i])));
    };
    const metrics = candidateParts.map((mesh, i) => {
      const positions = mesh.geometry.attributes.position;
      const triangles = mesh.geometry.index.array;
      const edgeCounts = new Map();
      for (let j = 0; j < triangles.length; j += 3) {
        for (const [a, b] of [[triangles[j], triangles[j+1]], [triangles[j+1], triangles[j+2]], [triangles[j+2], triangles[j]]]) {
          const key = [a, b].sort((left, right) => left - right).join('/');
          edgeCounts.set(key, (edgeCounts.get(key) ?? 0) + 1);
          if (a % 19 === 0 && b % 19 === 18 || b % 19 === 0 && a % 19 === 18) {
            throw Error('A triangle crosses the open commissural boundary.');
          }
        }
      }
      return { name: mesh.name, vertices: positions.count, triangles: triangles.length / 3,
        boundaryEdges: [...edgeCounts.values()].filter((count) => count === 1).length,
        nonmanifoldEdges: [...edgeCounts.values()].filter((count) => count > 2).length,
        sourceErrorMm: sourceError(mesh, sourceParts[i].rings) };
    });

    const witness = candidateParts[0];
    const exact = witness.geometry.clone();
    const closed = acquisition.sample(chapter, 0, record);
    model.update(chapter, 0);
    const closedErrorMm = sourceError(witness, closed.frame.details.filter(({ name }) => name === 'AV')[0].rings);
    const closedGeometry = witness.geometry.clone();
    const openPoints = exact.attributes.position.array;
    const closedPoints = closedGeometry.attributes.position.array;
    let motionMm = 0;
    for (let i = 0; i < openPoints.length; i += 3) {
      motionMm = Math.max(motionMm,
        Math.hypot(openPoints[i] - closedPoints[i], openPoints[i+1] - closedPoints[i+1], openPoints[i+2] - closedPoints[i+2]));
    }
    model.update(chapter, n);

    return {metrics, motionMm, closedErrorMm};
  });
  for (const cusp of result.metrics) {
    assert.equal(cusp.vertices, 133);
    assert.equal(cusp.triangles, 216);
    assert.equal(cusp.boundaryEdges, 48);
    assert.equal(cusp.nonmanifoldEdges, 0);
    assert.ok(cusp.sourceErrorMm < .00001);
  }
  assert.ok(result.motionMm > .1 && result.closedErrorMm < .00001, 'Leaflet deformation is not bound to acquisition phase');
  console.log('PASS three aortic cusps, open boundaries, source agreement and phase motion.');
} finally {
  await browser.close();
}
