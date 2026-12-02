import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const folder = resolve(process.argv[2]);
const { chapters, planeAt, rasterParameters, sampleRaster, sampledTrace } = await import(
  pathToFileURL(`${folder}/playable.js`)
);
const { volumeFor, softNames, landmarks, sampler } = await import(pathToFileURL(`${folder}/playable-model.js`));
const record = JSON.parse(readFileSync(process.argv[3])).find(row => row.id === 'pregnancy-first-normal');
const tissueNames = [null, ...volumeFor('first').names, ...softNames];
const interpret = sampler('first', 'normal', landmarks('first', 'normal'));
const digest = data => createHash('sha256').update(data).digest('hex');

const tracks = chapters(record).map(chapter => {
  const frame = chapter.evidenceFrame;
  const raster = sampleRaster(chapter, frame);
  const signal = chapter.signal && {
    sample: tissueNames[interpret.scan(...raster.plane.target)],
    normalizedDepth: Array.from({ length: 301 }, (_, i) => sampledTrace(chapter, i / 300)),
  };
  return {
    chapter,
    planes: Array.from({ length: chapter.frames }, (_, i) => planeAt(chapter, i)),
    raster: rasterParameters(chapter),
    labels: Buffer.from(raster.labels).toString('base64'),
    labelSha256: digest(raster.labels),
    grayscaleSha256: digest(raster.pixels),
    columns: raster.columns,
    rows: raster.rows,
    ...(signal && { signal }),
  };
});
process.stdout.write(JSON.stringify({ record, tissueNames, tracks }));
