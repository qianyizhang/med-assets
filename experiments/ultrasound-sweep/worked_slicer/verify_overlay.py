"""Reproduce the approved accuracy, browser, recovery and timing gates for an overlay."""

import argparse
import json
import runpy
import subprocess
from hashlib import sha256
from pathlib import Path

from med_assets.artifacts import HEX64, repo_file, source_path

from .overlay import (
    PACKAGE,
    PREFIX,
    REPO,
    WORKED_RECEIPT,
    encoded,
    pinned_routes,
    selected_pages,
    verify_tree,
)
from .compact import load_visit

from assetkit.ultrasound.visits import visit_path
from .schema import ACCURACY_FILES, bundle_bytes, slug


def evidence(bundle, visit, name, *, batch_bundle=None):
    return json.loads(bundle_bytes(bundle, visit['evidence'][name], batch_bundle=batch_bundle))


def reference_file(bundle, batch_bundle, visit, name):
    claim = visit['evidence'][name]
    bundle_bytes(bundle, claim, batch_bundle=batch_bundle)
    root = batch_bundle if claim.get('bundle') == 'batch' else bundle
    return repo_file(root, claim['path'])


def control_families(repo=REPO):
    families = {}
    for catalog in sorted((repo / 'experiments/ultrasound-sweep/cases').glob('*/cases.json')):
        for case in json.loads(catalog.read_bytes()):
            families[case['id']] = case['family']
    return families


def visit_accuracy(proof_dir):
    receipts = {}
    for key, filename in ACCURACY_FILES:
        path = proof_dir / filename
        if path.is_file():
            receipts[key] = sha256(path.read_bytes()).hexdigest()
    if not receipts:
        raise ValueError(f'Missing native accuracy receipt in {proof_dir}')
    return receipts


def run_accuracy(bundle, visit, output):
    from verify_mesh_slicer import digest, run_gate

    settings = visit['verification']
    frozen = repo_file(bundle, visit['evidence']['freeze']['path'])
    bundle_bytes(bundle, visit['evidence']['freeze'])
    gates = []
    frames = None
    placement = None
    references = None
    if 'ctFrames' in settings:
        frames = bundle / source_path(settings['ctFrames'])
        gates.append(('ct', 1.5, 'ctCuts'))
    if 'nodePlacement' in settings:
        placement = repo_file(REPO, settings['nodePlacement'])
        references = bundle / source_path(settings['nodeReferences'])
        approved = evidence(bundle, visit, 'nodeAccuracy')
        if digest(placement) != approved['placementSha256']:
            raise ValueError('Authored placement differs from the independent accuracy receipt')
        if digest(placement.with_name('asset.record.json')) != approved['candidateNodeRecordSha256']:
            raise ValueError('Authored AssetKit record differs from the independent accuracy receipt')
        for name, expected in approved['independentReferences'].items():
            if digest(repo_file(references, name)) != expected:
                raise ValueError(f'Authored independent reference differs: {name}')
        gates.append(('nodes', 0.5, 'nodeCuts'))
    if not gates:
        raise ValueError('Visit verification must declare at least one native accuracy gate')

    recorded = {chapter['id']: chapter for chapter in visit['record']['workedSlicer']['chapters']}
    cuts = {}
    for mode, maximum, key in gates:
        result = run_gate(mode, frozen, frames, output, placement, references)
        if not result['pass'] or result['limitMm'] != maximum:
            raise ValueError(f'{mode} contour or caliper accuracy failed')
        native = json.loads((output / f'{mode}-request.json').read_bytes())
        for chapter in native['chapters']:
            declared = recorded[chapter['id']]
            if any(chapter['pose'][key] != declared['pose'][key]
                   for key in ('contact', 'width', 'beam', 'fieldWidthMm', 'fieldDepthMm')):
                raise ValueError(f'Overlay and native accuracy poses differ: {chapter["id"]}')
            for mark, expected in zip(declared['marks'], chapter['marks'], strict=True):
                if {key: value for key, value in mark.items() if key != 'label'} != expected:
                    raise ValueError(f'Overlay and native caliper line differ: {mark["id"]}')
        actual = json.loads((output / f'{mode}-runtime-cuts.json').read_bytes())
        if actual != evidence(bundle, visit, key):
            raise ValueError(f'{mode} runtime cuts differ from the approved reference replay')
        cuts.update(actual)
    return cuts


def reused_cuts(visit, pilot, pilot_cuts):
    primary = pilot['record']['workedSlicer']
    current = visit['record']['workedSlicer']
    reference = {chapter['id']: chapter for chapter in primary['chapters']}
    parts = {part['id']: part for part in current['parts']}
    if (current['coordinates'] != primary['coordinates'] or current['material'] != primary['material']
            or any(parts.get(part['id']) != part for part in primary['parts'])):
        raise ValueError('Reused acquisitions differ from the pilot scene or material')
    cuts = {}
    for chapter in current['chapters']:
        name = chapter.get('referenceChapter')
        if name is None:
            continue
        expected = reference[name]
        if any(chapter[key] != expected[key] for key in ('pose', 'marks', 'evidenceFrame')):
            raise ValueError(f'Reused acquisition pose or calipers differ: {chapter["id"]}')
        if chapter['acquisition'] == 'ct-raster' and chapter['ct'] != expected.get('ct'):
            raise ValueError(f'Reused CT raster frames differ: {chapter["id"]}')
        cuts[chapter['id']] = {field: dict(rows) for field, rows in pilot_cuts[name].items()}
    return cuts


def prepare_request(bundle, visit_paths, receipt, proofs, *, batch_bundle=None, regional=None):
    declared = {visit['id']: visit for visit in receipt['visits']}
    families = control_families()
    actual = {}
    loaded = [load_visit(path) for path in visit_paths]
    pilot_id = 'thyroid-normal'
    pilot = next((visit for visit, _ in loaded if visit['record']['id'] == pilot_id), None)
    needs_pilot = any('referenceChapter' in chapter for visit, _ in loaded
                      for chapter in visit['record']['workedSlicer']['chapters'])
    pilot_cuts = None
    has_pilot = pilot is not None
    if pilot is None:
        pilot, _ = load_visit(visit_path(REPO, pilot_id))
    if has_pilot or needs_pilot:
        pilot_proof = proofs / pilot_id
        pilot_proof.mkdir()
        pilot_cuts = run_accuracy(bundle, pilot, pilot_proof)

    for visit, digest in loaded:
        record = visit['record']
        key = slug(record['id'])
        coverage = declared[key]
        if coverage['manifestSha256'] != digest or key in actual:
            raise ValueError(f'Overlay visit declaration differs from the receipt: {key}')
        if (visit['baselineManifest'] != receipt['baselineManifestSha256']
                or visit['workedReceiptSha256'] != receipt['workedReceiptSha256']):
            raise ValueError(f'Overlay release or Worked receipt differs from the declaration: {key}')
        proof = proofs / key
        settings = visit['verification']
        shadows = None
        cysts = None
        if key == pilot_id:
            cuts = pilot_cuts
        elif needs_pilot and any('referenceChapter' in chapter for chapter in record['workedSlicer']['chapters']):
            proof.mkdir()
            cuts = reused_cuts(visit, pilot, pilot_cuts)
            (proof / 'reused-accuracy.json').write_bytes(encoded({
                'referenceVisit': pilot_id, 'receipts': visit_accuracy(pilot_proof),
                'chapters': {chapter['id']: chapter['referenceChapter']
                             for chapter in record['workedSlicer']['chapters'] if chapter['id'] in cuts},
            }))
            if 'noduleReference' in settings:
                reference = reference_file(bundle, batch_bundle, visit, settings['noduleReference'])
                run_gate = runpy.run_path(str(PACKAGE / 'visits/thyroid-nodule/reference.py'))['run_gate']
                frozen = reference_file(bundle, batch_bundle, visit, 'freeze')
                nodule = run_gate(visit, frozen, proof, reference_path=reference)
                for chapter, result in nodule.items():
                    current = cuts.setdefault(chapter, {'sections': {}, 'calipers': {}})
                    for field in ('sections', 'calipers'):
                        current[field].update(result[field])
            if 'shadow' in settings:
                reference = reference_file(bundle, batch_bundle, visit, settings['shadow'])
                run_gate = runpy.run_path(str(PACKAGE / 'visits/thyroid-limited/reference.py'))['run_gate']
                frozen = reference_file(bundle, batch_bundle, visit, 'freeze')
                shadows = run_gate(visit, frozen, reference, proof)
                for chapter in shadows['chapters']:
                    cuts[chapter] = {'calipers': {}, 'sections': {}}
        elif 'abdomenReference' in settings or 'breastReference' in settings:
            proof.mkdir()
            key_name = 'abdomenReference' if 'abdomenReference' in settings else 'breastReference'
            reference = reference_file(bundle, batch_bundle, visit, settings[key_name])
            run_gate = runpy.run_path(str(PACKAGE / 'visits' / key / 'reference.py'))['run_gate']
            frozen = reference_file(bundle, batch_bundle, visit, 'freeze')
            result = run_gate(visit, frozen, reference, proof)
            cuts, shadows, cysts = result['cuts'], result.get('shadows'), result.get('cysts')
        else:
            proof.mkdir()
            cuts = run_accuracy(bundle, visit, proof)
        config = record['workedSlicer']
        covered = {chapter['id']: chapter['frame'] for chapter in coverage['chapters']}
        if covered.keys() != cuts.keys():
            raise ValueError(f'Accuracy gate did not cover every declared chapter: {key}')
        actual[key] = {
            **coverage, 'cuts': cuts,
            'shadows': shadows,
            'cysts': cysts,
            'mediaRoute': f'/ultrasound-player/worked/cases/{visit["owner"]}/' + config['mediaRoot'],
            'fallback': [dict(sample, frame=covered[sample['affected']], healthyFrame=next(
                chapter['frame'] for chapter in declared[sample.get('healthyVisit', key)]['chapters']
                if chapter['id'] == sample['healthy']
            )) for sample in settings['missingMesh']],
        }
    browser_baseline = evidence(bundle, pilot, 'browserBaseline')['visits']
    matrix = evidence(bundle, pilot, 'controlChapters')['cases']
    controls, held_controls = [], []
    for control, chapters in matrix.items():
        visit = declared.get(control)
        held = visit.get('heldChapters', {}) if visit else {}
        for i, chapter in enumerate(chapters):
            id_ = chapter['id']
            if visit and id_ not in held:
                continue
            expected = browser_baseline[control][id_]
            route = f'{PREFIX}worked/tours/{families[control]}/{control}.html'
            row = dict(route=route, id=id_, frame=expected['frame'], scanSha256=expected['scanSha256'], first=i == 0)
            if visit:
                held_controls.append(row | {'first': id_ == next(iter(held)), 'held': True})
            else:
                controls.append(row)
    if any(families[key] == 'breast' for key in declared) and regional is None:
        raise ValueError('Breast and axilla verification requires the pinned regional controls')
    if regional is not None:
        controls = regional['controls']
    if actual.keys() != declared.keys() or not controls:
        raise ValueError('Verification requires every selected visit and a pinned browser control set')
    if len(held_controls) != sum(len(visit.get('heldChapters', {})) for visit in declared.values()):
        raise ValueError('Each held chapter needs an independently pinned ordinary playback control')
    browser = evidence(bundle, pilot, 'freeze')['browser']
    if regional is not None and regional['browser'] != browser:
        raise ValueError('Regional controls use a different browser profile')
    return {'browser': browser, 'visits': list(actual.values()),
            'controls': controls, 'heldControls': held_controls}


def load_regional_controls(path, digest, baseline, manifest_sha256):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Regional controls differ from their independent SHA-256')
    document = json.loads(raw)
    if (document['version'] != 1 or document['baselineManifestSha256'] != manifest_sha256
            or document['routeIndexSha256'] != sha256(encoded(baseline)).hexdigest()):
        raise ValueError('Regional controls belong to a different sealed player')
    routes = {f'{PREFIX}worked/tours/{family}/{case}.html' for case, family in control_families().items()
              if family not in ('thyroid', 'abdomen', 'breast')}
    rows = document['controls']
    if (len(rows) != 324 or len({(row['route'], row['id']) for row in rows}) != 324
            or {row['route'] for row in rows} != routes
            or {row['route'] for row in rows if row['first']} != routes
            or sum(row['first'] for row in rows) != len(routes)
            or any(slug(row['id']) != row['id'] or type(row['frame']) is not int or row['frame'] < 0
                   or type(row['first']) is not bool
                   or not HEX64.fullmatch(row['scanSha256']) for row in rows)):
        raise ValueError('Regional controls must cover all 324 saved vascular, pregnancy and echo chapters')
    return document


def verify(overlay, release, bundle, visit_paths, *, batch_bundle=None, regional_path=None, regional_sha256=None):
    raw = (overlay / 'overlay-receipt.json').read_bytes()
    receipt = json.loads(raw)
    index = (overlay / 'routes.json').read_bytes()
    if sha256(index).hexdigest() != receipt['routesSha256']:
        raise ValueError('Overlay route index differs from its receipt')
    if sha256(WORKED_RECEIPT.read_bytes()).hexdigest() != receipt['workedReceiptSha256']:
        raise ValueError('Frozen Worked receipt differs from the overlay receipt')
    baseline = pinned_routes(release / 'manifest.json', receipt['baselineManifestSha256'])
    regional = None if regional_path is None else load_regional_controls(
        regional_path, regional_sha256, baseline, receipt['baselineManifestSha256'],
    )
    routes = json.loads(index)
    changed = {route for route in baseline if baseline[route] != routes.get(route)}
    selected = set()
    for path in visit_paths:
        visit, _ = load_visit(path)
        key, family = visit['record']['id'], visit['record']['family']
        selected.update(PREFIX + page for page in selected_pages(key, family))
        if visit.get('heldChapters'):
            base = f'{PREFIX}worked/tours/{family}/{key}'
            for field in ('bytes', 'sha256'):
                if baseline[base + '-sweep.html'][field] != routes[base + '-ordinary-sweep.html'][field]:
                    raise ValueError(f'Held acquisition differs from its frozen player: {key}')
    if (changed != selected or changed != set(receipt['replacedRoutes'])
            or set(routes) - set(baseline) != set(receipt['addedRoutes'])):
        raise ValueError('Overlay route changes differ from its receipt')
    verify_tree(overlay / 'ultrasound-player', routes)

    proofs = overlay / 'verification'
    proofs.mkdir()
    request = proofs / 'request.json'
    request.write_bytes(encoded(prepare_request(bundle, visit_paths, receipt, proofs,
                                                 batch_bundle=batch_bundle, regional=regional)))
    subprocess.run(['node', str(PACKAGE / 'verify_playback.mjs'), str(overlay), str(request), str(proofs)], check=True)
    browser = (proofs / 'browser.json').read_bytes()
    checked = json.loads(browser)
    report = {
        'version': 1, 'status': 'passed', 'overlayReceiptSha256': sha256(raw).hexdigest(),
        'controls': len(checked['controls']), 'heldControls': len(checked['heldControls']),
        'browserSha256': sha256(browser).hexdigest(),
        'visits': {key: {
            **visit_accuracy(proofs / key),
            'timings': [{field: row[field] for field in ('id', 'p50', 'p95', 'max')} for row in run['timing']],
        } for key, run in checked['visits'].items()},
    }
    if regional is not None:
        report['regionalControlsSha256'] = regional_sha256
    (proofs / 'verification.json').write_bytes(encoded(report))
    print(f"Verified native accuracy, saved playback, recovery and timing with {report['controls']} control chapters")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('overlay', type=Path)
    parser.add_argument('--release', required=True, type=Path)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--batch-bundle', type=Path)
    parser.add_argument('--regional-controls', type=Path)
    parser.add_argument('--regional-controls-sha256')
    parser.add_argument('--visit', action='append', required=True, type=Path)
    args = parser.parse_args()
    try:
        verify(args.overlay.resolve(), args.release.resolve(), args.bundle.resolve(), args.visit,
               batch_bundle=args.batch_bundle, regional_path=args.regional_controls,
               regional_sha256=args.regional_controls_sha256)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Worked-slicer verification failed: {error}\n')


if __name__ == '__main__':
    main()
