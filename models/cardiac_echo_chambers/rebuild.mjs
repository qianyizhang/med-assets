import {createHash} from 'node:crypto';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {heartFrame} from '../../experiments/ultrasound-sweep/cardiac/heart-geometry.js';
import {registeredEchoParts} from './motion.mjs';

const root = resolve(import.meta.dirname, '../..');
const sourceHashes = {
  'cardiac/heart-geometry.js': 'fa2c0be77e3d6eff9b651de1dd5875cad6f806a7df0f4442137d11fdec03c89e',
  'cardiac/heart-vessels.js': 'd7a4b22c64feec8c04077e511d8b4885721e3eb2c8f8a12aaa5277fd8961f450',
  'cardiac/heart-poses.js': 'f9145662ea2111d66ced865e526a40d1b70bf9d4f83e608166946e1aaad64ebd',
  'cardiac/heart-slice.js': '60288db3458e852c39d0b10c88a38a4e51ce3f1af0c8489538faeeaa89aabe19',
  'cardiac/measure/calculations.js': '6d97650734a283399beebf5d2ae5f37470c71a6d73779b214071775ff20ef61f',
  'cardiac/measure/sections.js': 'f8274438fff6058874b5cb63bdde305e7cd1326302226d8db4230b7b50075a5b',
  'cases/echo/playable.js': 'c6d09ef1e7c2b26bd2b4ab3aa486b31b78574510ff357617e4b115e810408bee',
};

export const sha256 = (bytes) => createHash('sha256').update(bytes).digest('hex');
const proof = (path, bytes) => ({path, sha256: sha256(bytes), bytes: bytes.length});

export function packMesh({positions, indices}) {
  const bytes = Buffer.allocUnsafe(8 + 4 * (positions.length + indices.length));
  bytes.writeUInt32LE(positions.length / 3, 0);
  bytes.writeUInt32LE(indices.length / 3, 4);
  positions.forEach((value, i) => bytes.writeFloatLE(value, 8 + i * 4));
  indices.forEach((value, i) => bytes.writeUInt32LE(value, 8 + (positions.length + i) * 4));
  return bytes;
}

function sourcePins() {
  const frozen = Object.entries(sourceHashes).map(([name, sha]) => {
    const path = 'experiments/ultrasound-sweep/' + name;
    const evidence = proof({owner: 'experiments/ultrasound-sweep', member: name}, readFileSync(join(root, path)));
    if (evidence.sha256 !== sha) throw new Error('Frozen authored source changed: ' + path);
    return {title: name, sourceType: 'frozen authored source', ...evidence};
  });
  const runtime = {
    title: 'Portable mesh motion interface',
    sourceType: 'registered authored export adapter',
    ...proof('motion.mjs', readFileSync(join(import.meta.dirname, 'motion.mjs'))),
  };
  return [...frozen, runtime].map((row, index) => ({
    sourceId: 'source:authored:cardiac-echo-chambers-' + index,
    subject: 'project-authored echo heart model',
    license: 'Project-authored teaching geometry. No separate public reuse license is declared.',
    ...row,
  }));
}

export function build(destination) {
  const sources = sourcePins();
  const parts = registeredEchoParts(heartFrame(0));
  const exports = [];
  const layout = {};
  mkdirSync(join(destination, 'exports/r01'), {recursive: true});
  for (const [id, mesh] of parts) {
    const path = 'exports/r01/' + id + '.mesh';
    const bytes = packMesh(mesh);
    writeFileSync(join(destination, path), bytes);
    exports.push({
      id, format: 'mesh', partIds: [id], triangles: mesh.indices.length / 3,
      sha256: sha256(bytes), bytes: bytes.length, localPath: path,
    });
    layout[id] = {
      vertices: mesh.positions.length / 3,
      lateralTriangleCount: mesh.lateralTriangleCount,
      capTriangleCount: mesh.indices.length / 3 - mesh.lateralTriangleCount,
      indicesSha256: sha256(bytes.subarray(8 + mesh.positions.length * 4)),
      portableReference: id.startsWith('ivc-') ? {phase: 0, ivcProfile: 'native-static'} : {phase: 0},
    };
  }
  writeFileSync(join(destination, 'exports/r01/pose.json'), JSON.stringify({parts: layout}, null, 2) + '\n');
  const recipeEvidence = proof('rebuild.mjs', readFileSync(join(import.meta.dirname, 'rebuild.mjs')));
  const record = {
    assetId: 'anatomy:authored:cardiac-echo-chambers',
    title: 'Registered echo chamber walls, lumens and major vessels',
    kind: 'model',
    status: 'provisional',
    concepts: [],
    sources,
    parts: [...parts.keys()].map((partId) => ({partId, label: partId.replaceAll('-', ' '), registration: 'native'})),
    revisions: [{
      revisionId: 'r01',
      status: 'provisional',
      recipe: 'rebuild.mjs',
      recipeEvidence,
      sourceIds: sources.map(({sourceId}) => sourceId),
      partIds: [...parts.keys()],
      frame: {
        convention: 'packed-mesh-mm',
        units: 'mm',
        axes: ['left-handed', '+X patient left', '+Y apex to base', '+Z posterior'],
        evidence: 'README.md',
      },
      exports,
      qualifications: [],
    }],
    exports: exports.map(({localPath, sha256, bytes, triangles}) => ({sha256, bytes, triangles, localPath})),
    artifacts: [],
    uses: [],
    retirement: null,
    unresolved: [
      'Echo-normal subcostal-4c frame 27 holds the pericardial assertion on ordinary playback. No two apposed pericardial layers exist in the source anatomy.',
    ],
  };
  writeFileSync(join(destination, 'asset.record.json'), JSON.stringify({schemaVersion: 2, assets: [record]}, null, 2) + '\n');
}

if (process.argv[1] && resolve(process.argv[1]) === resolve(import.meta.filename)) {
  const destination = process.argv[2];
  if (!destination || process.argv.length !== 3) {
    throw new Error('Usage: node rebuild.mjs <destination>');
  }
  build(resolve(destination));
}
