// The checked campaign supplies the explicit pair, including retained controls.
import { execFileSync } from 'node:child_process';
import { dirname, relative, resolve } from 'node:path';
import { mkdirSync } from 'node:fs';
import { writeDeck } from '../../../packages/review-deck/build.mjs';

const root = resolve(import.meta.dirname, '../../..');
const output = resolve(root, '.artifacts/teaching-review/index.html');
const rows = JSON.parse(execFileSync('uv', ['run', '--offline', 'python', '-c', `
import json, sys
from pathlib import Path
sys.path.insert(0, 'sites/anatomy-gallery/tools')
from gallery_runtime import prepare_campaign_reviews
root = Path.cwd()
index = root / 'sites/anatomy-gallery/app/src/content/assets/delivery-index.json'
print(json.dumps(prepare_campaign_reviews(root, index)))
`], { cwd: root, maxBuffer: 32 * 1024 * 1024 }));

const views = [];
const scopes = [];
for (const [kind, name] of [['target', 'Teaching targets'], ['refinement', 'Refinements']]) {
  const ids = [], reopened = [], maintained = [];
  for (const row of rows) {
    const review = row[kind];
    if (!review) continue;
    const id = kind + '-' + row.export.sha256;
    ids.push(id);
    if (row.maintained) maintained.push(id);
    if (review.reviewedAxes) reopened.push(id);
    function image(side, label) {
      const file = row.views.find(v => v.path === review[side]);
      if (!file) throw Error('Missing ' + side + ' image for ' + id);
      return { id: side, label, src: relative(dirname(output), resolve(root, file.path)), sha256: file.sha256 };
    }
    const same = review.before === review.after;
    const before = image('before', 'Starting view');
    const after = image('after', same ? 'Retained view' : 'Reviewed view');
    const details = [{ title: 'Export', body: row.export.path + ' · ' + row.export.sha256 }];
    for (const [key, title] of [['beforeScores', 'Starting scores'], ['reviewedScores', 'Review scores'],
      ['decision', 'Decision'], ['status', 'Status'], ['exemptions', 'Exceptions'], ['reviewedAxes', 'Reopened axes']]) {
      if (review[key]) details.push({title, body: typeof review[key] === 'string' ? review[key] : JSON.stringify(review[key])});
    }
    views.push({ id, group: name, title: review.family, question: row.task, details,
      check: review.taskCheck || review.finding || row.task,
      limit: review.limits || (same ? 'The original view was retained.' : 'Review is limited to the recorded teaching task.'),
      variants: same ? [after] : [{...after, control: 'before'}, before],
      references: [{ ...before, credit: row.evaluator + ' · ' + row.date }],
      missing: 'No independent target was supplied for this comparison.' });
  }
  scopes.push({ name, ids });
  if (kind === 'target') scopes.push({ name: 'Maintained targets', ids: maintained }, {name: 'Reopened', ids: reopened});
}
mkdirSync(dirname(output), {recursive: true});
writeDeck({ id: 'teaching-review', title: 'Teaching comparisons', views, scopes,
  labels: {scan: 'Reviewed', clinical: 'Starting view'} }, output, { root });
console.log(output, scopes.map(s => [s.name, s.ids.length]));
