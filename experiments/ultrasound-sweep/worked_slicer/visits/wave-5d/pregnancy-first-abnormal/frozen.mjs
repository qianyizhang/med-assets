import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [portable, recordPath, output] = process.argv.slice(2);
const owner = resolve(portable, 'worked/cases/pregnancy');
const load = name => import(pathToFileURL(resolve(owner, name)));
const { chapters, planeAt, rasterParameters, sampleRaster } = await load('playable.js');
const { landmarks, patientEnvelope, sampler } = await load('playable-model.js');
const record = JSON.parse(readFileSync(recordPath)).find(row => row.id === 'pregnancy-first-abnormal');
const model = sampler('first', 'abnormal', landmarks('first', 'abnormal'));
const digest = data => createHash('sha256').update(data).digest('hex');

mkdirSync(output, { recursive: true });
const frozen = chapters(record).map(chapter => {
  const frames = Array.from({ length: chapter.frames }, (_, frame) => planeAt(chapter, frame));
  const samples = [chapter.evidenceFrame - 1, chapter.evidenceFrame, chapter.evidenceFrame + 1].filter(frame => frame < chapter.frames).map(frame => {
    const raster = sampleRaster(chapter, frame);
    const counts = {};
    for (const label of raster.labels) {
      const name = model.names[label];
      counts[name] = (counts[name] ?? 0) + 1;
    }
    assert.equal(counts.gestational_sac, undefined);
    assert.equal(counts.embryo, undefined);
    const labelFile = `${chapter.id}-${frame}.raw`;
    writeFileSync(resolve(output, labelFile), raster.labels);
    return {
      frame, columns: raster.columns, rows: raster.rows, counts, labelFile,
      labelSha256: digest(raster.labels), grayscaleSha256: digest(raster.pixels),
    };
  });
  return { chapter, raster: rasterParameters(chapter), frames, samples };
});
writeFileSync(resolve(output, 'frozen.json'), JSON.stringify({
  record, patient: patientEnvelope('first'), names: model.names,
  landmarks: landmarks('first', 'abnormal'), frozen,
}, null, 2) + '\n');
