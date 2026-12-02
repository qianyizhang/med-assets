import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

const source = resolve(process.argv[2]);
const legacy = await import(pathToFileURL(resolve(source, 'worked/cases/pregnancy/playable.js')));
const model = await import(pathToFileURL(resolve(source, 'worked/cases/pregnancy/playable-model.js')));
const page = readFileSync(resolve(source, 'worked/tours/pregnancy-early/pregnancy-early-limited-sweep.html'), 'utf8');
const record = JSON.parse(page.match(/<script id="record" type="application\/json">([^<]+)<\/script>/u)[1]);
const chapters = legacy.chapters(record).map(chapter => {
  const frames = Array.from({length: chapter.frames}, (_, frame) => {
    const raster = legacy.sampleRaster(chapter, frame);
    const unmasked = chapter.shadow ? legacy.sampleRaster({...chapter, shadow: null}, frame) : raster;
    const sample = model.sampler(chapter.stage, chapter.kind, model.landmarks(chapter.stage, chapter.kind));
    const ovary = sample.ids.ovary, follicles = sample.ids['adnexal follicles'];
    const target = raster.labels.filter(value => value === ovary || value === follicles).length;
    const withoutShadow = unmasked.labels.filter(value => value === ovary || value === follicles).length;
    return {plane: raster.plane, targetPixels: target, unmaskedTargetPixels: withoutShadow};
  });
  return {chapter, raster: legacy.rasterParameters(chapter), frames};
});
process.stdout.write(JSON.stringify({record, chapters}));
