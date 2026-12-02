"""Resolve selected worked anatomy to exact native exports and their served chapter tasks."""

from hashlib import sha256
from pathlib import Path

from med_assets.artifacts import repo_file
from med_assets.ultrasound import RUBRIC_PATH, load_catalog, validate_reviews
from ultrasound_progress import REVIEW_ROOT
from ultrasound_progress import read_json as read

from assetkit.package_records import record_assets
from assetkit.registry import RecordExportRef


def worked_library(repo, registry, study, selections):
    catalog = load_catalog(study / 'gallery-worked')
    visits = {visit['id']: visit for visit in catalog['visits']}
    bindings = catalog['chapterMeshBindings']
    consumers = {}
    for path in sorted((study / 'cases').glob('*/consumer.json')):
        for row in read(path)['consumers']:
            if row.get('presentation') == 'pathology-companion':
                consumers[row['case'], row['chapter']] = row

    rubric = sha256((repo / RUBRIC_PATH).read_bytes()).hexdigest()
    assets = {}
    for slug, revisions in selections.items():
        folder = repo_file(repo, f'{REVIEW_ROOT}/{slug}/gallery-card.json').parent
        card = read(folder / 'gallery-card.json')
        package = validate_reviews(folder / 'reviews.json', allow_lfs_pointers=True)
        path = repo_file(repo, card['exportRef']['record'])
        _, declarations = record_assets(read(path), path)
        owner, = (row for row in declarations if row['assetId'] == card['exportRef']['asset'])
        if package['rubricHash'] != rubric or card['slug'] != slug:
            raise ValueError(f'Outdated Library review or wrong card: {slug}')
        scores = {(r['case'], r['chapter'], r['revision']): r for r in package['records']}
        if len(scores) != len(package['records']):
            raise ValueError(f'Duplicate worked Library assessment: {slug}')
        for revision in revisions:
            rev, = (r for r in owner['revisions'] if r['revisionId'] == revision)
            sources = [s for s in owner['sources'] if s['sourceId'] in rev['sourceIds']]
            for port in rev['exports']:
                ref = RecordExportRef.model_validate({**card['exportRef'], 'revision': revision, 'export': port['id']})
                asset, _, export = registry.require_record_export(ref)
                key = f'{asset.id}@{revision}:{export.id}'
                if asset.id != owner['assetId'] or key in assets or export.format != 'mesh':
                    raise ValueError(f'Conflicting worked Library selection: {key}')
                mesh = f'pathology/meshes/{export.sha256}.mesh'
                obj = catalog['objects'].get(export.sha256, {})
                if obj.get('bytes') != export.bytes or mesh not in obj.get('paths', []):
                    raise ValueError(f'Worked player does not deliver the exact Library mesh: {key}')
                uses = []
                for (case, chapter), consumer in consumers.items():
                    pins = [pin for pin in consumer['pins'] if (pin['asset'], pin['revision'], pin['export'])
                            == (ref.asset, ref.revision, ref.export)]
                    if not pins:
                        continue
                    pin, = pins
                    part = pin['requirement'].removeprefix('part:')
                    identity = bindings.get(case, {}).get(chapter, {}).get(part)
                    if not identity or pin['record'] != ref.record or pin['sha256'] != export.sha256:
                        raise ValueError(f'Invalid worked Library consumer pin: {key} in {case}/{chapter}')
                    visit = visits[case]
                    use = dict(case=case, chapter=chapter, title=consumer['title'], visit=visit['title'],
                               group=visit['family'], label=consumer['scene']['parts'][part]['label'],
                               url=f"/ultrasound-player/worked/{visit['route']}?chapter={chapter}&frame={consumer['workedFrame']}#exam")
                    if review := scores.get((case, chapter, key)):
                        if (review['part'] != part or review['meshSha256'] != export.sha256
                                or review['chapterSha256'] != identity):
                            raise ValueError(f'Stale worked Library assessment: {key} in {case}/{chapter}')
                        use['review'] = {k: review[k] for k in ('reviewer','reviewedOn','task','note','scores','scoreEvidence')}
                        figure = review['comparison']
                        use['review']['figure'] = dict(file=Path(figure['candidate']).name, label=figure['label'],
                                                       caption=figure['candidateLabel'])
                    uses.append(use)
                if not uses:
                    raise ValueError(f'Worked Library export has no chapter reader: {key}')
                assets[key] = dict(asset=asset.id, title=asset.title, revision=revision, port=export.id,
                                   path=export.path, sha256=export.sha256, bytes=export.bytes, sources=sources,
                                   status=rev['status'], label=uses[0]['label'], workedUses=uses,
                                   reviewSlug=slug, group=uses[0]['group'])
    return assets
