"""Bind Worked browser evidence to exact additive routes and native references."""

import argparse
import json
from hashlib import sha256
from math import dist
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .compact import load_visit
from .overlay import PREFIX, encoded, pinned_routes, verify_tree
from .schema import bundle_bytes

CONTROLS = (
    ('abdomen/abdomen-survey', 'abd-liver', 12),
    ('pregnancy-early/pregnancy-early-normal', 'ta-orientation', 8),
    ('echo/echo-normal', 'plax-section', 27),
)
PREGNANCY_CONTROLS = (
    ('abdomen/abdomen-survey', 'abd-liver', 12),
    ('carotid/carotid-normal', 'right-proximal-cca', 14),
    ('echo/echo-normal', 'plax-section', 27),
)
AUTHORED_ACCURACY = ('authoredAccuracy', 'authored-accuracy.json')


def accuracy_item(receipt):
    return ('ctAccuracy', 'ct-accuracy.json') if receipt['routeNamespace'] == 'wave5c-' else AUTHORED_ACCURACY


def read(path):
    return json.loads(path.read_bytes())


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def candidate(overlay, release):
    receipt_path = overlay / 'overlay-receipt.json'
    receipt = read(receipt_path)
    routes_path = overlay / 'routes.json'
    routes = read(routes_path)
    pin = receipt['baselineManifestSha256']
    canonical = pinned_routes(release / 'manifest.json', pin)
    if (fingerprint(routes_path) != receipt['routesSha256']
            or len(canonical) != receipt['unchangedRoutes']
            or any(routes.get(route) != claim for route, claim in canonical.items())
            or set(receipt['addedRoutes']) != routes.keys() - canonical.keys()):
        raise ValueError('Candidate routes differ from the additive overlay receipt')
    verify_tree(overlay / 'ultrasound-player', routes)
    return receipt, routes


def saved_hold(hold):
    url = urlsplit(hold['route'])
    query = parse_qs(url.query)
    return url.path, query['chapter'][0], int(query['frame'][0])


def control_request(receipt, profile_path, output):
    controls = CONTROLS if receipt['routeNamespace'] == 'wave5c-' else PREGNANCY_CONTROLS
    chapters = {
        f'{PREFIX}worked/tours/{tour}.html': [dict(id=chapter, frame=frame)]
        for tour, chapter, frame in controls
    }
    for visit in receipt['visits']:
        for hold in visit['heldChapters'].values():
            route, chapter, frame = saved_hold(hold)
            chapters.setdefault(route, []).append(dict(id=chapter, frame=frame))
    browser = read(profile_path)['browser']
    if browser['viewport'] != [1280, 800] or browser['dpr'] != 1 or browser['version'] != '153.0.8010.12':
        raise ValueError('Expected the pinned Wave 5 browser profile')
    output.write_bytes(encoded(dict(baselineManifestSha256=receipt['baselineManifestSha256'], browser=browser,
                                    tours=list(chapters), chapters=chapters,
                                    chapterCount=sum(map(len, chapters.values())))))


def prepare(overlay, receipt, bundle, paths, control_path):
    frozen = read(control_path)
    if (frozen['baselineManifestSha256'] != receipt['baselineManifestSha256']
            or frozen['routeIndexSha256'] != receipt['routesSha256']):
        raise ValueError('Browser controls belong to another candidate')
    controls = {(row['route'], row['id'], row['frame']): row for row in frozen['controls']}
    active = {visit['id']: {ch['id']: ch['frame'] for ch in visit['chapters']} for visit in receipt['visits']}
    declared = {}
    for path in paths:
        visit, digest = load_visit(path)
        declared[visit['record']['id']] = (visit, digest)
    if declared.keys() != active.keys() or len(declared) != len(paths):
        raise ValueError('Verification requires every declared visit exactly once')

    visits, held = [], []
    proof = overlay / 'verification'
    proof.mkdir()
    for coverage in receipt['visits']:
        key = coverage['id']
        visit, digest = declared[key]
        if digest != coverage['manifestSha256']:
            raise ValueError(f'Visit changed after assembly: {key}')
        config = visit['record']['workedSlicer']
        settings = visit['verification']
        native_bytes = bundle_bytes(bundle, visit['evidence'][settings['accuracy']], batch_bundle=bundle)
        native = json.loads(native_bytes)
        if native['pass'] is not True or native['chapters'].keys() != active[key].keys():
            raise ValueError(f'Native evidence failed or omitted active chapters: {key}')
        visit_proof = proof / key
        visit_proof.mkdir()
        (_, accuracy_file) = accuracy_item(receipt)
        (visit_proof / accuracy_file).write_bytes(native_bytes)

        media = f'{PREFIX}worked/cases/{visit["owner"]}/' + config['mediaRoot']
        source = media.removesuffix(config['mediaRoot'])
        tag = receipt['routeNamespace']
        cuts, shadows = {}, {}
        if (shadow_key := settings.get('fullShadow')) is not None:
            shadow = json.loads(bundle_bytes(bundle, visit['evidence'][shadow_key], batch_bundle=bundle))
        if (authored_shadow := settings.get('shadow')) is not None:
            mask = json.loads(bundle_bytes(bundle, visit['evidence'][authored_shadow], batch_bundle=bundle))
            if any(row['id'] not in mask['chapters'] for row in config['chapters'] if row.get('acousticWindow')):
                raise ValueError(f'Authored acoustic windows need measured control samples: {key}')
        else:
            mask = {'chapters': {}}
        for chapter in config['chapters']:
            chapter_id, frame = chapter['id'], active[key][chapter['id']]
            oracle = native['chapters'][chapter_id]
            limit = oracle.get('limitMm', native.get('limitMm'))
            if receipt['routeNamespace'] != 'wave5c-' and limit != 0.5:
                raise ValueError(f'Authored cuts require a 0.5 mm limit: {key}/{chapter_id}')
            calipers = dict(native.get('calipers', {}).get(chapter_id, {}))
            if 'calipers' in oracle:
                for mark, measured in oracle['calipers'].items():
                    points = measured['referenceEndpointsMm']
                    if measured['pass'] is not True or len(points) != 2:
                        raise ValueError(f'Authored caliper endpoints failed: {key}/{chapter_id}/{mark}')
                    calipers[mark] = dict(endpointsMm=points, lengthMm=dist(*points))
                    if 'referencePerimeterMm' in measured:
                        calipers[mark]['perimeterMm'] = measured['referencePerimeterMm']
                    if 'referenceSceneEndpointsMm' in measured:
                        calipers[mark]['sceneEndpointsMm'] = measured['referenceSceneEndpointsMm']
            if calipers.keys() != {mark['id'] for mark in chapter['marks']}:
                raise ValueError(f'Accuracy evidence must cover the exact saved calipers: {key}/{chapter_id}')
            for mark in chapter['marks']:
                reference = calipers[mark['id']]
                if mark.get('perimeter') and 'perimeterMm' not in reference:
                    raise ValueError(f'Circumference needs an independent loop length: {key}/{chapter_id}/{mark["id"]}')
                if mark.get('scene') and 'sceneEndpointsMm' not in reference:
                    coordinates = config['coordinates']
                    pose = chapter['pose']
                    reference['sceneEndpointsMm'] = [
                        [coordinates['rasMmFromVoxel'][i][3] + coordinates['voxelMm'] * pose['contact'][i]
                         + x * pose['width'][i] + y * pose['beam'][i] for i in range(3)]
                        for x, y in reference['endpointsMm']
                    ]
            cuts[chapter_id] = dict(calipers=calipers, sections={}, toleranceMm=limit)
            if shadow_key is not None and chapter_id in shadow['frames']:
                shadows[chapter_id] = dict(pose=chapter['pose'], fullShadow=True,
                                           hiddenSamples=shadow['frames'][chapter_id][frame]['hiddenSamplesMm'],
                                           visibleSamples=[])
            if chapter.get('acousticWindow') and chapter_id in mask['chapters']:
                shadows[chapter_id] = dict(mask['chapters'][chapter_id], pose=chapter['pose'])
        parts = {part['id']: part['file'] for part in config['parts']}
        fallback = []
        samples = list(settings['missingMesh'])
        if key == 'carotid-plaque' and {'right-distal-cca', 'left-distal-cca'} <= active[key].keys():
            denominator = next(chapter for chapter in config['chapters'] if chapter['id'] == 'right-distal-cca')
            samples.append(dict(affected='right-distal-cca', healthy='left-distal-cca', part=denominator['doppler']['lumen']))
        for sample in samples:
            healthy = sample.get('healthyVisit', key)
            fallback.append(dict(sample, mesh=parts[sample['part']], frame=active[key][sample['affected']],
                                 healthyFrame=active[healthy][sample['healthy']]))
        if not fallback:
            raise ValueError(f'Missing mesh retry oracle: {key}')
        titles = {chapter['id']: chapter['title'] for chapter in config['chapters']}
        chapters = [dict(chapter, title=titles[chapter['id']]) for chapter in coverage['chapters']]
        runtime = f'{tag}slicer-registered.js'
        if tag == 'wave5d-':
            from .pregnancy_runtime import registered_filename

            runtime = registered_filename(visit['record']['family'])
        if tag == 'wave5e-':
            from .worked_echo_runtime import RUNTIME

            runtime = RUNTIME
        visits.append(dict(coverage, chapters=chapters, cuts=cuts, mediaRoute=media, fallback=fallback,
                           shadows={'chapters': shadows}, runtimeRoutes=[
                               f'{source}{tag}slicer-{key}.js', f'{source}{runtime}',
                               f'{PREFIX}worked/tours/{tag}case-sweep-slicer.js',
                           ]))
        for hold in coverage['heldChapters'].values():
            capture = controls.pop(saved_hold(hold))
            row = dict(capture, route=coverage['route'], first=False, held=True)
            if tag == 'wave5e-':
                row['ordinaryRoute'] = capture['route']
            held.append(row)
    if not controls:
        raise ValueError('At least one independently captured unselected chapter is required')
    request = dict(browser=frozen['browser'], visits=visits, controls=list(controls.values()),
                   heldControls=held, addedRoutes=receipt['addedRoutes'])
    (proof / 'request.json').write_bytes(encoded(request))


def finish(overlay, receipt, routes):
    proof = overlay / 'verification'
    request_file = proof / 'request.json'
    request, browser = read(request_file), read(proof / 'browser.json')
    if receipt['routeNamespace'] == 'wave5e-' and (
        browser.get('routesSha256') != receipt['routesSha256']
        or browser.get('requestSha256') != fingerprint(request_file)
    ):
        raise ValueError('Worked echo functional and timing proof must bind to one exact request and route index')
    if (browser['chromium'] != request['browser']['version']
            or browser['visits'].keys() != {visit['id'] for visit in receipt['visits']}
            or browser['controls'] != request['controls'] or browser['heldControls'] != request['heldControls']
            or any(browser['servedRoutes'].get(route) != routes[route]['sha256'] for route in receipt['addedRoutes'])):
        raise ValueError('Browser proof differs from the verification request')
    visits = {}
    accuracy_key, accuracy_file = accuracy_item(receipt)
    for visit in receipt['visits']:
        key = visit['id']
        checked = browser['visits'][key]
        expected = {chapter['id'] for chapter in visit['chapters']}
        timing = checked['timing']
        if (checked['saved'].keys() != expected or not checked['fallback']
                or {row['id'] for row in timing} != expected
                or any(not (0 <= row['p95'] <= 16 and row['p95'] <= row['max'] <= 33) for row in timing)
                or any(not timing_mode_pass(row['timings'], overlay) for row in timing for overlay in (True, False))):
            raise ValueError(f'Incomplete or failing saved playback evidence: {key}')
        visits[key] = {accuracy_key: fingerprint(proof / key / accuracy_file), 'timings': [
            {field: row[field] for field in ('id', 'p50', 'p95', 'max')} for row in timing
        ]}
    report = dict(version=1, status='passed', overlayReceiptSha256=fingerprint(overlay / 'overlay-receipt.json'),
                  browserSha256=fingerprint(proof / 'browser.json'), controls=len(browser['controls']),
                  heldControls=len(browser['heldControls']), visits=visits)
    (proof / 'verification.json').write_bytes(encoded(report))


def timing_mode_pass(timings, overlay):
    samples = sorted(sample['elapsed'] for sample in timings if sample['overlay'] is overlay)
    return bool(samples) and samples[0] >= 0 and samples[(95 * len(samples) + 99) // 100 - 1] <= 16 and samples[-1] <= 33


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('overlay', type=Path)
    parser.add_argument('--release', required=True, type=Path)
    commands = parser.add_subparsers(dest='command', required=True)
    controls = commands.add_parser('controls')
    controls.add_argument('--profile', required=True, type=Path)
    controls.add_argument('--output', required=True, type=Path)
    preparation = commands.add_parser('prepare')
    preparation.add_argument('--bundle', required=True, type=Path)
    preparation.add_argument('--visit', action='append', required=True, type=Path)
    preparation.add_argument('--controls', required=True, type=Path)
    commands.add_parser('finish')
    args = parser.parse_args()
    receipt, routes = candidate(args.overlay, args.release)
    if args.command == 'controls':
        control_request(receipt, args.profile, args.output)
    elif args.command == 'prepare':
        prepare(args.overlay, receipt, args.bundle, args.visit, args.controls)
    else:
        finish(args.overlay, receipt, routes)


if __name__ == '__main__':
    main()
