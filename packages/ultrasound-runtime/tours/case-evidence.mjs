// Derive static report and reading links from the same sampled chapters as playback.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [caseRoot] = process.argv.slice(2);
const visits = JSON.parse(readFileSync(0, 'utf8')),
  output = {};
for (const { owner, record } of visits) {
  const { chapters } = await import(pathToFileURL(resolve(caseRoot, owner, 'playable.js')));
  output[record.id] = chapters(record).map(
    ({ id, title, viewImage, frames, color, evidenceFrame, observation, measurement, reviewMeshes }) => {
      if (!Number.isInteger(evidenceFrame) || evidenceFrame < 0 || evidenceFrame >= frames || !observation)
        throw new Error('Unbound observation in ' + record.id + '/' + id);
      return { id, title, viewImage, frames, color, evidenceFrame, observation, measurement, reviewMeshes };
    },
  );
}
process.stdout.write(JSON.stringify(output));
