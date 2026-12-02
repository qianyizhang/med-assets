import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';

const [frozenPath, player] = process.argv.slice(2);
const frozen = JSON.parse(readFileSync(frozenPath));
const stage = 'mid';
const kind = 'abnormal';
const path = resolve(player, 'worked/cases/pregnancy/playable-model.js');
const route = '/ultrasound-player/worked/cases/pregnancy/playable-model.js';
const raw = readFileSync(path);
if (createHash('sha256').update(raw).digest('hex') !== frozen.routes[route].sha256) {
  throw Error('Worked AC reference changed');
}
const { landmarks, sampler } = await import(pathToFileURL(path));
const model = sampler(stage, kind, landmarks(stage, kind));
const track = frozen.tracks.find(row => row.chapter.id === 'biometry-abdomen');
const { centre, radii } = track.chapter.measure;
const tissue = new Map();
const interrupted = [];
for (let i = 0; i < 720; i++) {
  const angle = i * 2 * Math.PI / 720;
  const point = [centre[0] + radii[0] * Math.cos(angle), centre[1] + radii[1] * Math.sin(angle), centre[2]];
  const label = model.names[model.scan(...point)] ?? 'background';
  tissue.set(label, (tissue.get(label) ?? 0) + 1);
  if (['abdominal wall defect', 'sac space', 'sac membrane', 'sac contents'].includes(label)) {
    interrupted.push({angleDeg: i / 2, pointLocalMm: point, label});
  }
}
process.stdout.write(JSON.stringify({frame: track.chapter.evidenceFrame, candidateEllipseLocalMm: {centre, radii},
  points: 720, tissue: Object.fromEntries(tissue), interrupted}, null, 2) + '\n');
