/** Verify the exact AAA color-only cross-check through its served chapter. */
import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';

const [origin, output] = process.argv.slice(2);
const {chromium} = await import(process.env.MODEL_SURVEY_PLAYWRIGHT_MODULE ?? 'playwright');
const browser = await chromium.launch({executablePath: process.env.MODEL_SURVEY_BROWSER});
try {
  const page = await browser.newPage({viewport: {width: 1280, height: 800}, deviceScaleFactor: 1});
  const player = origin + '/ultrasound-player/worked/';
  const pageUrl = player + 'tours/aaa/wave5c-aaa-positive-sweep.html?chapter=sac-long-axis&frame=7#exam';
  await page.goto(pageUrl);
  const scan = page.locator('#scan[data-evidence]');
  await scan.waitFor();
  const observation = () => scan.evaluate(canvas => JSON.parse(canvas.dataset.evidence));
  const plain = await observation();
  assert.equal(plain.frame, 7);
  assert.equal(plain.extension.status, 'color');
  assert.equal(plain.extension.coloredPixels, 0);
  await page.locator('#overlay').click();
  await page.waitForFunction(() => JSON.parse(document.querySelector('#scan').dataset.evidence).extension.coloredPixels > 0);
  const color = await observation();
  assert.equal(color.extension.status, 'color');
  assert.equal(color.extension.measurements, null);
  assert.ok(Math.abs(color.extension.angleDeg - 52) < .001);
  assert.ok(color.extension.coloredPixels > 100);

  const colorMask = await page.evaluate(async (root) => {
    const {dopplerDecorator} = await import(root + 'cases/vascular/wave5c-doppler.js');
    const {loadMesh, readAsset} = await import(root + 'scene.js');
    const {createScanPlane, prepareMeshShell, rasterizeSection} = await import(root + 'mesh-slicer.js');
    const {createBModeVolume, createMeshBModeRenderer} = await import(root + 'mesh-bmode.js');
    const record = JSON.parse(document.querySelector('#record').textContent);
    const config = record.workedSlicer;
    const chapter = config.chapters.find(item => item.id === 'sac-long-axis');
    const probe = chapter.colorProbe;
    const plane = createScanPlane(chapter.poses[probe.frame], config.coordinates.voxelMm);
    const media = root + 'cases/vascular/' + config.mediaRoot;
    const parts = await Promise.all(config.parts.filter(part => !part.displayOnly).map(async part => {
      const geometry = await loadMesh(part.label, media + part.file, part.sha256);
      const shell = prepareMeshShell(geometry.attributes.position.array, geometry.index.array);
      return {...part, shell};
    }));
    const bytes = await readAsset(media + config.material.file, 'arrayBuffer');
    const sampleMaterial = createBModeVolume(new Uint8Array(bytes), config.material);
    const result = createMeshBModeRenderer({sampleMaterial})(plane, parts);
    const canvas = document.createElement('canvas');
    canvas.width = result.raster.columns;
    canvas.height = result.raster.rows;
    const context = canvas.getContext('2d');
    context.putImageData(new ImageData(result.pixels, canvas.width, canvas.height), 0, 0);
    const before = context.getImageData(0, 0, canvas.width, canvas.height).data;
    const response = dopplerDecorator()({context, plane, result, chapter: {...chapter, doppler: probe},
                                        frame: probe.frame, overlay: true});
    const after = context.getImageData(0, 0, canvas.width, canvas.height).data;
    const lumen = rasterizeSection(result.sections.get(probe.lumen), result.raster);
    const mural = rasterizeSection(result.sections.get(probe.plaque), result.raster);
    let leaked = 0, changedColor = 0, muralColor = 0;
    for (let pixel = 0; pixel < lumen.length; pixel += 1) {
      const i = pixel * 4;
      if (Math.abs(after[i] - after[i + 2]) <= 27 || (before[i] === after[i] && before[i + 2] === after[i + 2])) {
        continue;
      }
      changedColor += 1;
      if (!lumen[pixel]) leaked += 1;
      if (mural[pixel]) muralColor += 1;
    }
    return {changedColor, leaked, muralColor, evidence: response.evidence};
  }, player);
  assert.ok(colorMask.changedColor > 100);
  assert.equal(colorMask.leaked, 0);
  assert.equal(colorMask.muralColor, 0);
  await page.locator('#keyframe').click();
  await page.waitForFunction(() => JSON.parse(document.querySelector('#scan').dataset.evidence).frame === 14);
  const saved = await observation();
  assert.equal(saved.extension, undefined);
  assert.equal(saved.calipers['ap-long'].status, 'measured');
  assert.ok(Math.abs(saved.calipers['ap-long'].lengthMm - 40.66) < .01);
  const receipt = {plain: plain.extension, color: color.extension, colorMask, savedAp: saved.calipers['ap-long']};
  await writeFile(output, JSON.stringify(receipt, null, 2) + '\n');
  console.log('Verified AAA color-only frame 7, lumen-only fill, and unchanged frame-14 external caliper.');
} finally {
  await browser.close();
}
