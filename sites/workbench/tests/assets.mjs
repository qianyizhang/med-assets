// Verify the frozen snapshot's evidence and geometry without exercising retired editor controls.
import assert from 'node:assert/strict';

export async function verifyCoverage(page, manifest) {
  const study = new URL('../', page.url());
  const tours = await page.evaluate(() => abdomenTours);
  const cases = manifest.cases;
  const chapters = cases.flatMap((entry) => entry.chapters.map(({ id }) => entry.id + '/' + id));
  assert.deepEqual([cases.length, chapters.length], [32, 410]);
  assert.equal(new Set(chapters).size, chapters.length, 'A chapter was counted more than once.');
  assert.deepEqual(manifest.teachingTours.flatMap(({ caseId }) => caseId ? [caseId] : []).sort(),
    manifest.cases.map(({ id }) => id).sort(), 'Case tours in the teaching chooser diverge from the manifest.');
  assert.equal(Object.keys(manifest.sweepHashes).length, 28);
  const coverage = await page.evaluate(async (entries) => {
    const { caseRows, aaaRows, sweepRows, setTeachingTours } = await import('./assets-data.js');
    const { illustrationFor } = await import('./assets-illustrations.js');
    const { bindingProvenance, setProvenanceInventory } = await import('./assets-provenance.js');
    const manifest = await fetch('./asset-inventory.json').then((response) => response.json());
    setTeachingTours(manifest.teachingTours);
    setProvenanceInventory(manifest);
    const parts = (await Promise.all(entries.filter(({ family }) => family !== 'aaa').map(caseRows))).flat();
    if (entries.some(({ family }) => family === 'aaa')) parts.push(...(await aaaRows(entries)).rows);
    const sweeps = await sweepRows();
    const illustration = (row) => illustrationFor(row);
    const images = await Promise.all([...new Set(parts.filter(({ source }) => source === 'requirement')
      .map((row) => illustration(row)?.src).filter(Boolean))].map(async (src) => {
      const response = await fetch(src);
      return [src, response.ok && response.headers.get('content-type')?.startsWith('image/')];
    }));
    const routes = await Promise.all(entries.map(async (entry) => {
      const response = await fetch(new URL('../' + (manifest.workedRoot || '') + entry.url, location.href));
      const html = new DOMParser().parseFromString(await response.text(), 'text/html');
      if (!response.ok) throw Error('Missing ordinary tour ' + entry.id);
      const steps = [...html.querySelectorAll('.chapters a[data-chapter]')];
      const evidence = [...html.querySelectorAll('#reportEvidence a')].map(link =>
        new URL(link.getAttribute('href'), response.url).searchParams);
      if (steps.length !== evidence.length) throw Error('Missing evidence links for ' + entry.id);
      return [entry.id, steps.map(({dataset}, index) => {
        const frame = evidence[index].get('frame');
        if (!/^\d+$/.test(frame) || evidence[index].get('chapter') !== dataset.chapter ||
            Number(frame) < Number(dataset.start) || Number(frame) > Number(dataset.end)) {
          throw Error('Invalid saved frame for ' + entry.id + '/' + dataset.chapter);
        }
        return [dataset.chapter, Number(frame)];
      })];
    }));
    return { parts: parts.map((row) => ({
      source: row.source, case: row.case, chapter: row.chapter, part: row.part, frame: row.frame, url: row.url,
      status: row.status, reason: row.missingReason, asset: row.assetId, path: row.path,
      referenceKind: row.referenceKind, referenceScope: row.referenceScope, sourceSpace: row.sourceSpace,
      acquisitionNotes: row.acquisitionNotes,
      mesh: row.mesh, digest: row.meshDigest, donor: row.donor, revision: row.assetRevision,
      sourceNode: row.sourceNode, sourceSha256: row.sourceSha256, credit: row.credit, attribution: row.attribution,
      illustration: row.source === 'requirement' ? illustration(row) : null, provenance: bindingProvenance(row),
    })), examples: Object.fromEntries([
      ['adapted', sweeps.find((row) => row.case === 'thyroid-right' && row.part === 'torso')],
      ['same-source', sweeps.find((row) => row.case === 'gallbladder' && row.part === 'gallbladder')],
      ['authored', sweeps.find((row) => row.case === 'pregnancy-early' && row.part === 'embryo')],
      ['exact', parts.find((row) => row.donor?.case === 'gallbladder' && row.donor.part === 'gallbladder') ??
        parts.find((row) => row.donor?.source === 'sweep')],
      ['unresolved', parts.find((row) => row.source === 'requirement')],
    ].map(([key, row]) => [key, bindingProvenance(row)])), sweeps: sweeps.map(({ case: id, part, mesh, meshDigest, assetId }) => [id, part, mesh, meshDigest, assetId]), images, routes };
  }, cases);
  const routes = new Map(coverage.routes);
  for (const entry of cases) {
    // The registered player can replace an ordinary route in place. Its frame
    // numbers then differ from the original case scene's asset review frames.
    const ordinary = new URL(manifest.workedRoot + entry.url, study);
    const expected = entry.chapters.map(({id, evidenceFrame}) => {
      const saved = new URL(manifest.workedAcquisitions.visits[entry.id][id].url, study);
      if (saved.pathname !== ordinary.pathname) return [id, evidenceFrame];
      assert.equal(saved.searchParams.get('chapter'), id);
      assert.match(saved.searchParams.get('frame'), /^\d+$/);
      return [id, Number(saved.searchParams.get('frame'))];
    });
    assert.deepEqual(routes.get(entry.id), expected, 'Saved tour evidence diverged: ' + entry.id);
  }
  const { examples } = coverage;
  for (const [name,sweep,part] of [['adapted','thyroid-right','torso'],['same-source','gallbladder','gallbladder'],['authored','pregnancy-early','embryo']]) {
    const pin = tours.find(t => t.id === sweep).sceneAssets?.[part];
    if (pin) {
      assert.equal(examples[name].kind, 'exact');
      assert.equal(examples[name].revision, pin.asset + '@' + pin.revision + ':' + pin.export);
    } else assert.equal(examples[name].kind, name);
  }
  assert.equal(examples.exact.kind, 'exact');
  assert.match(examples.unresolved.source, /No mesh bound/i);
  const sweepIds = [...new Set(coverage.sweeps.map(([id]) => id))].sort();
  assert.deepEqual(sweepIds, Object.keys(manifest.sweepHashes).sort(), 'Standalone donor coverage diverged.');
  const sweepSources = new Map(coverage.sweeps.map(([id, part, mesh, digest]) => [id + '/' + part, [mesh, digest]]));
  const chapterParts = new Map(chapters.map((chapter) => [chapter, []]));
  const caseRoutes = new Map(cases.map((entry) => [entry.id, new URL((manifest.workedRoot || '') + entry.url, study).pathname]));
  const chapterFrames = new Map(cases.flatMap((entry) => entry.chapters.map((chapter) =>
    [entry.id + '/' + chapter.id, chapter.evidenceFrame])));
  const images = new Map(coverage.images);
  const illustrationByAsset = new Map();
  const brokenIllustrations = new Set();
  const curated = new Set(['required:pancreatic-limited-window']);
  const available = new Set([
    ...coverage.sweeps.map(([, , , , asset]) => asset),
    ...coverage.parts.filter(({ source }) => source !== 'requirement').map(({ asset }) => asset),
  ]);
  const whollyMissing = new Set(coverage.parts.filter(({ source, asset }) => source === 'requirement' && !available.has(asset))
    .map(({ asset }) => asset));
  assert.deepEqual([...whollyMissing].sort(), [...curated].sort(), 'Wholly missing asset identities diverged.');
  for (const row of coverage.parts) {
    const chapter = row.case + '/' + row.chapter;
    assert.ok(chapterParts.has(chapter), 'A row is bound to an unauthored chapter: ' + chapter);
    chapterParts.get(chapter).push(row);
    assert.equal(row.frame, chapterFrames.get(chapter), 'Wrong evidence frame for ' + chapter);
    assert.ok(row.part && row.asset && row.url, 'Incomplete part identity at ' + chapter);
    assert.equal(new URL(row.url, study).pathname, caseRoutes.get(row.case), 'Wrong tour route at ' + chapter);
    if (row.source === 'requirement') {
      assert.equal(row.provenance.kind, 'unresolved');
      assert.ok(['missing', 'rebuild'].includes(row.status) && row.reason?.length > 12, 'Unexplained gap at ' + chapter);
      assert.ok(!row.mesh && !row.path && !row.digest && !row.donor, 'A gap was bound to proxy anatomy at ' + chapter);
      if (curated.has(row.asset) || row.part === 'gallbladder-wall') {
        const key = row.part === 'gallbladder-wall' ? row.asset + '/' + row.part : row.asset;
        const illustration = row.illustration;
        if (!illustration?.src || !illustration.alt || !illustration.caption || !images.get(illustration.src)) {
          brokenIllustrations.add(key);
        } else {
          const prior = illustrationByAsset.get(key);
          assert.ok(!prior || prior === illustration.src, 'One asset ID has multiple illustrations: ' + key);
          illustrationByAsset.set(key, illustration.src);
        }
      }
    } else {
      assert.notEqual(row.provenance.kind, 'unresolved', 'Delivered geometry lacks provenance at ' + chapter);
      assert.match(row.digest ?? '', /^[a-f0-9]{64}$/, 'Reference geometry lacks an exact digest at ' + chapter);
      if (row.referenceKind === 'pathology') {
        const digest = manifest.chapterMeshBindings[row.case][row.chapter][row.part].meshSha256;
        assert.equal(row.provenance.kind, 'authored');
        assert.ok(row.mesh && row.provenance.revision.endsWith(digest), 'Authored part lacks its exact mesh identity.');
      } else if (row.referenceKind === 'retained') {
        assert.ok(row.referenceScope && (row.path || row.mesh) && row.sourceSpace === 'worked:' + row.case,
          'Reported adaptation does not identify the actual worked source at ' + chapter);
      } else {
        assert.ok(row.mesh && row.donor?.url && row.donor?.source && row.donor?.part && (row.donor?.sourceSpace || row.donor?.registration === 'registered-exact'),
          'Incomplete donor provenance at ' + chapter);
      }
      if (row.donor?.source === 'sweep') {
        const donor = sweepSources.get(row.donor.case + '/' + row.donor.part);
        if (manifest.workedRoot && row.mesh.includes('/' + manifest.workedRoot)) {
          const tour = manifest.workedSweeps.find(t => t.id === row.donor.case);
          const path = tour.meshPaths?.[row.donor.part] || tour.assetRoot + 'scenes/' + row.donor.part + '.mesh';
          assert.equal(row.mesh, new URL(manifest.workedRoot + path, study).href);
        } else assert.deepEqual([row.mesh, row.digest], donor,
          'Case did not use the original standalone source geometry at ' + chapter);
      } else if (row.donor?.source === 'gallery') {
        assert.ok(row.revision && row.sourceNode && /^[a-f0-9]{64}$/.test(row.sourceSha256) && row.credit && row.attribution,
          'Gallery donor is missing revision, source node, digest, or attribution at ' + chapter);
      }
    }
  }
  assert.equal(brokenIllustrations.size, 0,
    'Missing or broken illustrations for ' + [...brokenIllustrations].sort().join(', '));
  for (const [chapter, rows] of chapterParts) {
    assert.ok(rows.some((row) => !/^(torso|patient exterior|body envelope)$/i.test(row.part)),
      'No meaningful chapter-specific anatomy or requirement for ' + chapter);
  }
  if (cases.some(({ id }) => id === 'abdomen-limited-pancreas')) {
    const uses = coverage.parts.filter(row => row.asset === 'required:pancreatic-limited-window');
    assert.ok(uses.length && uses.every(row => row.case === 'abdomen-limited-pancreas' && row.status === 'rebuild'),
      'The gas interface requirement is missing or leaked outside the limited pancreatic exam.');
  }
  const retainedCases = new Map([
    ['Anechoic simple cyst', 'breast-retroareolar-cyst'],
    ['Carotid plaque', 'carotid-plaque'],
    ['Omphalocele membrane', 'pregnancy-mid-abnormal'],
    ['Herniated bowel', 'pregnancy-mid-abnormal'],
  ]);
  for (const [part, requiredCase] of retainedCases) {
    if (!cases.some(({ id }) => id === requiredCase)) continue;
    const uses = coverage.parts.filter((row) => row.part === part);
    assert.ok(uses.length && uses.every((row) => row.case === requiredCase && row.referenceKind === 'retained'),
      'Finding was omitted or leaked into an unrelated case: ' + part);
  }
  const retry = coverage.parts.filter(row => row.case === 'pregnancy-early-limited' && row.chapter === 'right-adnexal-repeat');
  assert.ok(retry.some(row => row.acquisitionNotes?.some(note =>
    /repeat|visibility/i.test(note.label) && !note.mesh && !note.assetId)),
    'Repeat evidence was omitted or treated as geometry.');
  console.log(`Verified ${cases.length} visits, ${chapters.length} chapters, ${sweepIds.length} donor sweeps.`);
}
