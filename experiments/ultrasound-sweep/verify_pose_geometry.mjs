// Feed the browser's posed vertex buffer to the physical-aperture verifier.
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [root, tourId, slot, meshPath] = process.argv.slice(2);
const { posePositions } = await import(pathToFileURL(resolve(root, 'anatomy-pose.js')));
const catalog = (await readFile(resolve(root,'abdomen-tours.js'),'utf8')).trim();
const tours = JSON.parse(catalog.slice('const abdomenTours = '.length, -1));
const tour = tours.find(row => row.id === tourId);
const binding = tour.sceneAssets[slot];
const mesh = await readFile(meshPath);
const digest = createHash('sha256').update(mesh).digest('hex');
if (digest !== tour.meshSha256[slot]) throw Error('Unexpected mesh digest');
const vertices = mesh.readUInt32LE(0);
const positions = new Float32Array(mesh.buffer, mesh.byteOffset+8, vertices*3);
const json = async name => JSON.parse(await readFile(resolve(root,name),'utf8'));
await posePositions(positions, {pose:binding.pose,ref:binding}, digest,
  await json('anatomy-poses.json'), await json('pose-exports.json'), file=>readFile(resolve(root,file)));
process.stdout.write(Buffer.from(positions.buffer,positions.byteOffset,positions.byteLength));
