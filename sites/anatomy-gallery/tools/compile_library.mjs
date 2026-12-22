// Build the Library, study API, and selected resource routes together.
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { compileResources } from '../app/src/content/shared/release-resources.js';
import { checkMembership, compileLibrary } from '../app/src/content/gallery/library-model.js';
import { assetRoute, assetsByPath, HASH } from '../app/src/content/shared/asset-index.mjs';

function candidateReaders(selected, assetkitExports, deliveryIndexes) {
  const files = [];
  const usedAssessments = new Set();
  function add(row, route, role, model) {
    const { path, sha256, bytes, unavailable } = model;
    if (!/\.(glb|blend|stl|mesh)$/i.test(path)) return;
    if (Object.hasOwn(assetkitExports.byPath, path)) {
      const exact = assetkitExports.byPath[path].some(key => {
        const asset = assetkitExports.byRef[key];
        return asset?.path === path && asset.sha256 === sha256 && asset.bytes === bytes;
      });
      if (!exact) throw Error('Library delivery differs from the verified AssetKit export: ' + path);
    }
    for (const index of deliveryIndexes) {
      const delivery = index.get(path);
      if (delivery && (delivery.sha256 !== sha256 || delivery.bytes !== bytes)) {
        throw Error('Library delivery differs from the verified ' +
          (Object.hasOwn(assetkitExports.byPath, path) ? 'AssetKit export: ' : 'retained entry: ') + path);
      }
      if (delivery && unavailable) throw Error('Unavailable Gallery entry has a delivery: ' + path);
    }
    if (assetkitExports.admission[path]?.disposition?.kind === 'delivery-only'
      && deliveryIndexes[0].get(path)?.deliveryOnly !== true) {
      throw Error('Gallery delivery-only entry lacks an exact public delivery: ' + path);
    }
    if (model.url?.startsWith('/assets/') && model.url !== assetRoute(model)) {
      throw Error('Gallery Library export points to a different resource route: ' + path);
    }
    files.push({ path, sha256, bytes, unavailable, reader: { family: row.id, route, role } });
  }
  function bindAssessment(record, model) {
    const id = record.fileAssessments?.[model.path] ?? record.assessment;
    if (selected.assessments[id]?.export.path === model.path) usedAssessments.add(id);
  }
  for (const row of selected.rows) {
    for (const model of row.media ?? []) {
      add(row, row.path, 'family-media', model);
      bindAssessment(row, model);
    }
    for (const record of row.history) {
      for (const model of record.exports) {
        add(row, record.library, row.recommended === record.library ? 'recommended-revision' : 'listed-revision', model);
        bindAssessment(record, model);
      }
    }
  }
  const selections = selected.teaching.campaign.flatMap(id => {
    const { export: model, maintained, taskId } = selected.assessments[id];
    if (!maintained) return [];
    if (!usedAssessments.has(id) || maintained.taskId !== taskId) {
      throw Error('Gallery Library selection has no exact reader assessment: ' + model.path);
    }
    const { path, sha256, bytes } = model;
    return [{ path, sha256, bytes, taskId, familyId: maintained.familyId, collection: maintained.collection }];
  });
  return { files, selections };
}

function checkCandidateAdmission(observed, bindings, resolveExport) {
  const checked = new Map();
  const entryIds = new Set();
  const routes = readers => new Set(readers.map(({ family, route, role }) => JSON.stringify([family, route, role])));
  const exact = (left, right) => left?.sha256 === right.sha256 && left?.bytes === right.bytes;
  for (const file of observed.files) {
    const row = Object.hasOwn(bindings.admission, file.path) && bindings.admission[file.path];
    if (!row) throw Error('Missing Gallery Library admission: ' + file.path);
    if (typeof row.sha256 !== 'string' || !HASH.test(row.sha256)
      || !Number.isSafeInteger(row.bytes) || row.bytes <= 0
      || !exact(row, file) || row.unavailable !== file.unavailable) {
      throw Error('Compiled Gallery Library identity or availability differs: ' + file.path);
    }
    if (!checked.has(file.path)) checked.set(file.path, []);
    checked.get(file.path).push(file.reader);
  }
  for (const [path, row] of Object.entries(bindings.admission)) {
    const actual = routes(checked.get(path) ?? []);
    const expected = routes(row.readers);
    if (!actual.size || expected.size !== row.readers.length
      || expected.size !== actual.size || [...expected].some(key => !actual.has(key))) {
      throw Error('Compiled Gallery Library reader routes or roles differ: ' + path);
    }
    if (row.ref) {
      const asset = resolveExport(row.ref, bindings);
      if (asset.path !== path || !exact(asset, row) || Object.hasOwn(row, 'entryId')
        || Object.hasOwn(row, 'disposition') || Object.hasOwn(row, 'unavailable')) {
        throw Error('Gallery package binding differs from admission: ' + path);
      }
    } else {
      if (typeof row.entryId !== 'string' || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(row.entryId)
        || !['replay-only', 'historical', 'frozen', 'unavailable', 'delivery-only'].includes(row.disposition?.kind)
        || typeof row.disposition.reason !== 'string' || !row.disposition.reason.trim()
        || typeof row.disposition.evidence !== 'string' || !row.disposition.evidence.trim()
        || Boolean(row.unavailable) !== (row.disposition.kind === 'unavailable')
        || entryIds.has(row.entryId) || Object.hasOwn(bindings.byPath, path)) {
        throw Error('Gallery retained binding differs from admission: ' + path);
      }
      entryIds.add(row.entryId);
    }
  }
  const checkedSelections = new Set();
  for (const selection of observed.selections) {
    const { path, taskId, familyId, collection } = selection;
    const expected = Object.hasOwn(bindings.selections, path) && bindings.selections[path];
    if (!expected || expected.path !== path || expected.taskId !== taskId || expected.familyId !== familyId
      || expected.collection !== collection || !exact(expected, selection) || checkedSelections.has(path)
      || resolveExport(expected.ref, bindings) !== resolveExport(bindings.admission[path]?.ref, bindings)) {
      throw Error('Compiled Gallery selection differs from its maintained task: ' + path);
    }
    checkedSelections.add(path);
  }
  if (checkedSelections.size !== Object.keys(bindings.selections).length) {
    throw Error('Compiled Gallery is missing maintained selections.');
  }
}

async function planCandidateAdmission(observed, offline) {
  const { execFileSync } = await import('node:child_process');
  execFileSync('uv', ['run', ...(offline ? ['--offline'] : []), 'python', '-m', 'assetkit.gallery', '--plan'], {
    cwd: fileURLToPath(new URL('../../../', import.meta.url)),
    input: JSON.stringify(observed),
    stdio: ['pipe', 'inherit', 'inherit'],
  });
}

async function build(project, selection, previewSnapshotSha256, mode = '--offline', planInputs) {
  if (!['candidate', 'published'].includes(selection)) throw Error('Select candidate or published.');
  const candidate = selection === 'candidate';
  if (planInputs && !candidate) throw Error('The Gallery admission plan applies to the candidate.');
  const gallery = resolve(project, 'src/content/gallery');
  const read = async (file) => JSON.parse(await readFile(join(gallery, file), 'utf8'));
  const readTeaching = async (file) => JSON.parse(await readFile(
    join(planInputs ?? join(gallery, 'teaching-inputs'), file), 'utf8'));
  const { libraryRows, resolveExport, selectLessonFiles } = await import(pathToFileURL(join(gallery, candidate ? 'library-compiler.js' : 'library-data.js')));
  const { studies } = await import(pathToFileURL(join(gallery, 'catalog.js')));
  const reviewInput = await readFile(join(planInputs ?? join(gallery, 'teaching-inputs'), 'teaching-assessments.json'));
  const rawReview = JSON.parse(reviewInput);
  const publicIndex = await read('../assets/delivery-index.json');
  const byPath = assetsByPath(publicIndex);
  const review = candidate ? { ...rawReview, assessments: rawReview.assessments.map(assessment => ({
    ...assessment,
    views: assessment.views.map(view => {
      const asset = byPath.get(view.path);
      if (!asset) throw Error('Missing assessed view delivery: ' + view.path);
      return { ...view, url: assetRoute(asset) };
    }),
  })) } : rawReview;
  const frozenSurvey = candidate ? undefined : await read('../../data.json');
  const assetkitExports = candidate ? await readTeaching('assetkit-exports.json') : undefined;
  if (candidate) {
    const maps = ['byRef', 'byPath', 'admission', 'selections'];
    if (assetkitExports?.schemaVersion !== 2 || !maps.every(key => assetkitExports[key]
      && typeof assetkitExports[key] === 'object' && !Array.isArray(assetkitExports[key]))) {
      throw Error('Missing Gallery bindings or unsupported AssetKit export catalog.');
    }
    const digest = createHash('sha256').update(reviewInput);
    if (!planInputs || Object.keys(assetkitExports.selections).length) {
      for (const row of rawReview.campaign.filter(row => row.maintained)) {
        const pin = assetkitExports.selections[row.export.path]?.assessmentSha256;
        if (typeof pin !== 'string' || !HASH.test(pin)) {
          throw Error('Missing maintained assessment pin: ' + row.export.path);
        }
        digest.update(Buffer.from(pin, 'hex'));
      }
    }
    if (digest.digest('hex') !== assetkitExports.reviewBindingSha256) {
      throw Error('Gallery assessments differ from the prepared bindings.');
    }
  }
  const localDelivery = candidate ? await read('../assets/local-delivery.json') : undefined;
  const rows = candidate
    ? libraryRows(review, { assetkitExports })
    : libraryRows(frozenSurvey, review, { localPreview: false });
  const resources = compileResources({
    selection, publicIndex, reviews: review,
    ...(candidate && { localDelivery, archive: await readTeaching('image26-media.json') }),
  });
  let studyCatalog = studies;
  if (candidate) {
    const discovery = await readTeaching('ultrasound-discovery.json');
    const { addSweepRevisions, sweepLesson } = await import(pathToFileURL(join(gallery, 'sweep-library.js')));
    addSweepRevisions(rows, discovery);
    studyCatalog = { ...studies, lessons: [...studies.lessons, ...discovery.tours.map(tour => ({
      id: sweepLesson(tour.id), title: tour.title, stops: tour.stops.map(stop => stop.id),
    }))] };
  }
  const selected = compileLibrary(rows, candidate ? review : undefined);
  if (candidate) {
    selected.lessonFiles = selectLessonFiles(review.campaign);
    checkMembership(selected, publicIndex, resources);
    const observed = candidateReaders(selected, assetkitExports, [byPath, assetsByPath(localDelivery)]);
    if (planInputs) await planCandidateAdmission(observed, mode === '--offline');
    else checkCandidateAdmission(observed, assetkitExports, resolveExport);
  }
  if (planInputs) return;
  // Planning describes the historical Survey, using the corresponding family links.
  const planning = (candidate ? libraryRows(undefined, { localPreview: false, assetkitExports }) : libraryRows(frozenSurvey))
    .map(({ id, label, path }) => ({ id, label, path }));
  await writeFile(join(gallery, 'selected-library.json'), JSON.stringify({ candidate, ...selected, planning }));
  const changelog = candidate ? await readFile(new URL('../changelog.md', import.meta.url), 'utf8') : undefined;
  await writeFile(join(gallery, '../assets/gallery-release.json'),
    JSON.stringify({ selection, studies: studyCatalog, previewSnapshotSha256, resources, changelog }));
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  await build(...process.argv.slice(2));
}
