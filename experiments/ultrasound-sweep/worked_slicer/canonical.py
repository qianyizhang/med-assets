"""Freeze an accepted, digest-pinned Worked overlay into the canonical package."""

import argparse
import re
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.artifacts import repo_file, verify_payload
from med_assets.copy_tree import copy_tree
from ultrasound_worked import CLOSEOUT, freeze_playback, read

from assetkit.registry import AssetRegistry

from .overlay import PACKAGE, PREFIX, REPO, file_route, pinned_routes, replace_once, verify_tree
from .schema import load_visit, visit_data


def digest(raw):
    return sha256(raw).hexdigest()


def read_pinned(path, expected):
    if digest(path.read_bytes()) != expected:
        raise ValueError(f'Accepted source has a different digest: {path}')
    return read(path)


def accepted_overlay(overlay, release, decision):
    receipt = read_pinned(overlay / 'overlay-receipt.json', decision['overlayReceiptSha256'])
    routes = read_pinned(overlay / 'routes.json', decision['overlayRoutesSha256'])
    proof = read_pinned(overlay / 'verification/verification.json', decision['overlayVerificationSha256'])
    baseline = pinned_routes(release / 'manifest.json', decision['baselineManifestSha256'])
    if (receipt['routesSha256'] != decision['overlayRoutesSha256']
            or receipt['baselineManifestSha256'] != decision['baselineManifestSha256']
            or receipt['workedReceiptSha256'] != decision['baselineWorkedReceiptSha256']
            or proof['status'] != 'passed' or proof['overlayReceiptSha256'] != decision['overlayReceiptSha256']
            or proof['controls'] != 324 or proof['heldControls'] != 8):
        raise ValueError('The overlay or its cumulative verification differs from the accepted case')
    replaced = {route for route in baseline if baseline[route] != routes.get(route)}
    if (replaced != set(receipt['replacedRoutes']) or not baseline.keys() <= routes.keys()
            or routes.keys() - baseline.keys() != set(receipt['addedRoutes'])):
        raise ValueError('Accepted route additions or replacements differ from the Wave 5A seal')
    verify_tree(overlay / 'ultrasound-player', routes)
    return receipt, routes


def registered_acquisitions(repo, decision, receipt, retirements):
    visits = deepcopy(receipt['visits'])
    actual_holds = {visit['id']: sorted(visit['heldChapters']) for visit in visits if visit.get('heldChapters')}
    if (actual_holds != decision['originalPlayback'] or sum(map(len, actual_holds.values())) != 8
            or len(visits) != 11 or sum(len(visit['chapters']) for visit in visits) != 78
            or {visit['id']: visit['manifestSha256'] for visit in visits} != decision['visitManifestSha256']):
        raise ValueError('Canonical chapter dispositions differ from the 86 accepted uses')
    declarations = [load_visit(PACKAGE / 'visits' / visit['id'] / 'visit.json') for visit in visits]
    owner_paths = {part['ref']['record'] for declaration, _ in declarations
                   for part in declaration['record']['workedSlicer']['parts']}
    registry = AssetRegistry.load_records(repo, sorted(owner_paths))
    promoted_count = 0
    for visit, (declaration, revision) in zip(visits, declarations, strict=True):
        if visit['manifestSha256'] != revision:
            raise ValueError(f"Canonical visit inputs differ from the accepted overlay: {visit['id']}")
        record, _ = visit_data(declaration, registry)
        chapters = {chapter['id']: chapter for chapter in visit['chapters']}
        if set(chapters) != {chapter['id'] for chapter in record['workedSlicer']['chapters']}:
            raise ValueError(f"Canonical chapters differ from the accepted visit: {visit['id']}")
        proposals = declaration.get('proposedExceptions', {})
        approved = decision['exceptions'].get(visit['id'], {})
        if approved.keys() != proposals.keys():
            raise ValueError(f"Canonical exceptions differ from the accepted visit: {visit['id']}")
        for name, row in approved.items():
            proposal = proposals[name]
            if any(row[key] != value for key, value in proposal.items()) or not row['geometry'] or not row['scope']:
                raise ValueError(f'Exception changed after proposal: {name}')
            for chapter in row['chapters']:
                chapters[chapter]['exceptions'].append(
                    dict(part=row['part'], category=row['category'], decision=decision['decision'])
                )
                promoted_count += 1
    if promoted_count != 4 or not decision['exceptions'].keys() <= {visit['id'] for visit in visits}:
        raise ValueError('Expected exactly four newly approved chapter-scoped uses')
    return {
        **{key: decision[key] for key in ('baselineManifestSha256', 'overlayReceiptSha256', 'overlayRoutesSha256')},
        'retiredDrawers': retirements,
        'visits': visits,
    }


def remove_drawers(player, decisions, visits, routes):
    chapters = {visit['id']: (visit['route'], {chapter['id'] for chapter in visit['chapters']}) for visit in visits}
    retired = []
    seen = set()
    for row in decisions:
        route, active = chapters[row['visit']]
        chapter = row['chapter']
        if chapter not in active or (route, chapter) in seen:
            raise ValueError(f'Invalid or repeated drawer retirement: {chapter}')
        seen.add((route, chapter))
        path = repo_file(player, file_route(route))
        raw = path.read_bytes()
        document = raw.decode()
        pattern = r'<section class="chapter" id="' + re.escape(chapter) + r'"[^>]*>.*?</section>'
        panel, = re.findall(pattern, document, flags=re.DOTALL)
        drawers = re.findall(r'<details class="ct-exemplar(?: pathology-exemplar)?">.*?</details>', panel, re.DOTALL)
        drawer, = [candidate for candidate in drawers if digest(candidate.encode()) == row['drawerSha256']]
        body = replace_once(document, panel, replace_once(panel, drawer, '')).encode()
        path.write_bytes(body)
        retired.append(dict(visit=row['visit'], chapter=chapter, route=route,
                            beforeSha256=digest(raw), afterSha256=digest(body)))
        routes[route] = {**routes[route], 'bytes': len(body), 'sha256': digest(body)}
    return retired


def freeze(overlay, release, baseline_package, output, *, repo=REPO):
    if output.exists() or output.is_symlink():
        raise ValueError('Choose a fresh canonical Worked package directory.')
    decision = read(repo / CLOSEOUT)
    if decision['schemaVersion'] != 1:
        raise ValueError('Unsupported canonical Worked decision version')
    receipt, routes = accepted_overlay(overlay, release, decision)
    baseline_receipt = read_pinned(baseline_package / 'receipt.json', decision['baselineWorkedReceiptSha256'])
    verify_payload(baseline_package / 'catalog.json', dict(path='catalog.json', **baseline_receipt['catalog']))
    legacy = read_pinned(baseline_package / 'catalog.json', decision['baselineWorkedCatalogSha256'])
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.canonical-worked-', dir=output.parent) as work:
        work = Path(work)
        player = work / 'ultrasound-player'
        copy_tree(overlay / 'ultrasound-player', player)
        retired = remove_drawers(player, decision['retiredDrawers'], receipt['visits'], routes)
        verify_tree(player, routes)
        metadata = {key: legacy[key] for key in ('visits', 'chapterMeshBindings')}
        metadata['registeredAcquisitions'] = registered_acquisitions(repo, decision, receipt, retired)
        stage = work / 'package'
        freeze_playback(repo, player / 'worked', player, stage, metadata)
        packaged = read(stage / 'catalog.json')['objects']
        expected = {file_route(route).removeprefix('worked/'): (row['sha256'], row['bytes'])
                    for route, row in routes.items() if route.startswith(PREFIX + 'worked/')}
        actual = {path: (key, row['bytes']) for key, row in packaged.items() for path in row['paths']}
        if actual != expected:
            raise ValueError('Canonical Worked archive does not cover the verified Worked routes')
        if output.exists() or output.is_symlink():
            raise ValueError('Output appeared while freezing the canonical Worked package.')
        stage.rename(output)
    return metadata['registeredAcquisitions']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('overlay', type=Path, help='Accepted cumulative overlay with verification')
    parser.add_argument('release', type=Path, help='Pinned Wave 5A release')
    parser.add_argument('baseline_package', type=Path, help='Retained Wave 5A Worked package')
    parser.add_argument('output', type=Path, help='Fresh canonical Worked package')
    args = parser.parse_args()
    try:
        result = freeze(args.overlay, args.release, args.baseline_package, args.output)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'Canonical Worked freeze failed: {error}\n')
    print(f"Froze {len(result['visits'])} canonical Worked visits with {len(result['retiredDrawers'])} retired drawers")


if __name__ == '__main__':
    main()
