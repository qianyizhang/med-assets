import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

const source = resolve(process.argv[2]);
const legacy = await import(pathToFileURL(resolve(source, 'worked/cases/pregnancy/playable.js')));
const model = await import(pathToFileURL(resolve(source, 'worked/cases/pregnancy/playable-model.js')));
const page = readFileSync(resolve(source, 'worked/tours/pregnancy-first/pregnancy-first-limited-sweep.html'), 'utf8');
const record = JSON.parse(page.match(/<script id="record" type="application\/json">([^<]+)<\/script>/u)[1]);
const sampler = model.sampler('first', 'limited', model.landmarks('first', 'limited'));
const chapters = legacy.chapters(record).map(chapter => {
  const frame = chapter.evidenceFrame;
  const saved = legacy.sampleRaster(chapter, frame);
  const unmasked = chapter.shadow ? legacy.sampleRaster({...chapter, shadow: null}, frame) : saved;
  const view = raster => Object.fromEntries((chapter.labels ?? []).map(name =>
    [name, raster.labels.filter(id => id === sampler.ids[name]).length]));
  return {
    chapter,
    raster: legacy.rasterParameters(chapter),
    frames: Array.from({length: chapter.frames}, (_, i) => legacy.planeAt(chapter, i)),
    frozenVisiblePixels: view(saved),
    frozenUnmaskedPixels: view(unmasked),
    savedTargetTissue: sampler.names[sampler.scan(...saved.plane.target)],
  };
});
process.stdout.write(JSON.stringify({record, chapters}));
