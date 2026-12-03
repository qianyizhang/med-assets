import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {createScanPlane, prepareMeshShell, sectionCaliper, sliceMeshShell} from '../../packages/ultrasound-runtime/mesh-slicer.js';

const request = JSON.parse(await readFile(process.argv[2], 'utf8'));
const meshes = new Map();
for (const {id, path, sha256, meshToVoxel} of request.meshes) {
  const raw = await readFile(path);
  const digest = createHash('sha256').update(raw).digest('hex');
  if (digest !== sha256) throw new Error('Unexpected mesh identity: ' + path);
  const vertices = raw.readUInt32LE(0), triangles = raw.readUInt32LE(4);
  if (raw.length !== 8 + 12 * (vertices + triangles)) throw new Error('Invalid packed mesh: ' + path);
  const buffer = Uint8Array.from(raw).buffer;
  const positions = new Float32Array(buffer, 8, vertices * 3);
  if (meshToVoxel) {
    for (let i = 0; i < positions.length; i += 3) {
      const [x, y, z] = positions.subarray(i, i + 3);
      positions.set(meshToVoxel.slice(0, 3).map(([a, b, c, d]) => a*x + b*y + c*z + d), i);
    }
  }
  const shell = prepareMeshShell(positions, new Uint32Array(buffer, 8 + vertices * 12, triangles * 3));
  meshes.set(id, shell);
}
const result = {};
for (const {id, pose, marks, parts} of request.chapters) {
  const plane = createScanPlane(pose, request.mmPerUnit);
  const sections = Object.fromEntries(parts.map(part => [part, sliceMeshShell(meshes.get(part), plane)]));
  const calipers = Object.fromEntries(marks.map(mark => [
    mark.id, sectionCaliper(sections[mark.part], mark, sections[mark.innerPart]),
  ]));
  result[id] = {sections, calipers};
}
process.stdout.write(JSON.stringify(result));
