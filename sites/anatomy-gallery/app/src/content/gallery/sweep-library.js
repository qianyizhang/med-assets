import { ratingProfile } from './catalog.js';

// Join the exact native sweep revisions to their existing Library lineage, where available.
export const sweepLesson = (id) => 'sweep-' + id;
export const sweepStop = (tour, stop) => 'use-cases/' + sweepLesson(tour.id) + '/' + stop.id;
export const familyId = (catalog, asset) => catalog.families[asset] ?? asset.replaceAll(':', '-');
export const revisionPath = (catalog, model) => 'library/' + familyId(catalog, model.asset) + '/' + model.revision;
export const exportPath = (catalog, model) => revisionPath(catalog, model) + '?file=' + model.sha256;
export const meshUrl = (model) => (model.workedUses ? '/ultrasound-player/worked/pathology/meshes/' : '/ultrasound-player/geometry/') + model.sha256 + '.mesh';

export function addSweepRevisions(rows, catalog) {
  const families = new Map(rows.map(row => [row.id, row]));
  for (const [key, model] of Object.entries({ ...catalog.assets, ...catalog.workedAssets })) {
    const id = familyId(catalog, model.asset);
    let row = families.get(id);
    if (!row) {
      row = { id, label: model.title, kind: 'Model', purpose: 'Ultrasound anatomy', system: model.group ?? catalog.tours.find(
        tour => tour.exports.includes(key)).group, state: 'Provisional', use: model.workedUses ? 'Worked-exam anatomy companion' : 'Standalone sweep anatomy',
        path: 'library/' + id, formats: ['MESH'], ...ratingProfile(), history: [], fileCount: 0 };
      rows.push(row);
      families.set(id, row);
    }
    if (!row.formats.includes('MESH')) row.formats = [...row.formats, 'MESH'];
    const library = revisionPath(catalog, model);
    let record = row.history.find(item => item.library === library);
    if (!record) {
      record = { revision: model.revision, title: model.title, family: id, library,
        status: 'Provisional · ultrasound anatomy', exports: [], sweepAsset: model.asset };
      row.history.push(record);
    }
    if (record.sweepAsset !== model.asset) throw Error('Conflicting native Library revision: ' + library);
    const file = { name: model.path.split('/').at(-1), path: model.path, bytes: model.bytes,
      sha256: model.sha256, url: meshUrl(model) };
    const review = model.workedUses?.find(use => use.review)?.review;
    if (review) {
      const profile = ratingProfile(['fidelity', 'form', 'readability', 'economy'].map(axis => review.scores[axis]));
      file.workedProfile = { ...profile, ratingLabel: profile.ratingLabel + ' · ' + model.label,
        reviewFigure: { slug: model.reviewSlug, ...review.figure } };
    }
    record.exports.push(file);
    row.fileCount++;
    if (model.workedUses && !row.exactLibrary) {
      row.exactLibrary = library;
      Object.assign(row, file.workedProfile);
    }
  }
  return rows;
}
