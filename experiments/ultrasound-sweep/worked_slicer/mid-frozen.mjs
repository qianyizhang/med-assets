import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [manifestPath, root, kind, stage = 'mid'] = process.argv.slice(2);
const player = resolve(root);
const prefix = '/ultrasound-player/';
const scope = 'worked/cases/pregnancy/';
if (!['mid','late'].includes(stage)) throw Error('Expected the mid or late pregnancy stage');
const visit = `pregnancy-${stage}-${kind}`;
const manifest = readFileSync(manifestPath);
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const baseline = '18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0';
if (digest(manifest) !== baseline) throw Error('Expected the exact Wave 5B Gallery release');
const checked = {};
function routeBytes(route, claim) {
  const bytes = readFileSync(join(player, route.slice(prefix.length)));
  if (bytes.length !== claim.bytes || digest(bytes) !== claim.sha256) throw Error(`Frozen route differs: ${route}`);
  checked[route] = {bytes: claim.bytes, sha256: claim.sha256};
  return bytes;
}
const {routes} = JSON.parse(manifest);
for (const [route, claim] of Object.entries(routes)) {
  if (route.startsWith(prefix + scope + 'playable') && route.endsWith('.js')) routeBytes(route, claim);
}
const tour = `${prefix}worked/tours/pregnancy-${stage}/${visit}.html`;
routeBytes(tour, routes[tour]);
const sweep = tour.replace(/\.html$/, '-sweep.html');
const text = routeBytes(sweep, routes[sweep]).toString();
const record = JSON.parse(text.match(/<script\b[^>]*\bid="record"[^>]*>(.*?)<\/script>/s)[1]);
if (record.id !== visit) throw Error('Frozen tour record does not match the selected visit');

const mod = file => import(pathToFileURL(join(player, scope, file)));
const { chapters, planeAt, rasterParameters, sampleRaster } = await mod('playable.js');
const { volumeFor, softNames, add, sub, mul, dot, unit, cross } = await mod('playable-model.js');
const volume = volumeFor(stage);
const [right, anterior] = volume.axes;
const r = unit(right);
const a = unit(sub(anterior, mul(r, dot(anterior, r))));
const axes = [r, a, cross(r, a)];
const origin = volume.maternalCentre;
const vector = value => axes.map(row => dot(row, value));
const point = value => add(vector(value), origin);
const tracks = chapters(record).map(chapter => {
  const observed = sampleRaster(chapter, chapter.evidenceFrame);
  const planes = Array.from({length: chapter.frames}, (_, frame) => planeAt(chapter, frame));
  return {
    chapter, raster: rasterParameters(chapter), planes,
    maternalPlanes: planes.map(({target,contact,beam,width}) => ({target:point(target), contact:point(contact),
      beam:vector(beam), width:vector(width)})),
    tissueNames: [null, ...volume.names, ...softNames],
    labels: Buffer.from(observed.labels).toString('base64'),
    labelSha256: digest(observed.labels), grayscaleSha256: digest(observed.pixels),
    columns: observed.columns, rows: observed.rows,
  };
});
process.stdout.write(JSON.stringify({baseline, routes: checked, record, axes, origin, tracks}));
