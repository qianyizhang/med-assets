"""Freeze an accepted, digest-pinned Worked overlay into the canonical package."""

import argparse
import re
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.artifacts import repo_file, verify_payload
from med_assets.copy_tree import copy_tree
from med_assets.ultrasound import load_catalog
from ultrasound_worked import CLOSEOUT, freeze_playback, read, standalone_files, wave_5b_replay_receipt

from assetkit.registry import AssetRegistry

from .compact import load_visit
from .overlay import (
    PACKAGE,
    PREFIX,
    REPO,
    encoded,
    file_route,
    pinned_routes,
    replace_once,
    verify_tree,
)
from .schema import slug, visit_data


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
    controls = decision.get('verificationControls', {'controls': 324, 'heldControls': 8})
    if (receipt['routesSha256'] != decision['overlayRoutesSha256']
            or receipt['baselineManifestSha256'] != decision['baselineManifestSha256']
            or receipt['workedReceiptSha256'] != decision['baselineWorkedReceiptSha256']
            or proof['status'] != 'passed' or proof['overlayReceiptSha256'] != decision['overlayReceiptSha256']
            or any(proof[key] != value for key, value in controls.items())):
        raise ValueError('The overlay or its cumulative verification differs from the accepted case')
    replaced = {route for route in baseline if baseline[route] != routes.get(route)}
    if (replaced != set(receipt.get('replacedRoutes', ())) or not baseline.keys() <= routes.keys()
            or routes.keys() - baseline.keys() != set(receipt['addedRoutes'])):
        raise ValueError('Accepted route additions or replacements differ from the predecessor seal')
    verify_tree(overlay / 'ultrasound-player', routes)
    return receipt, routes


def wave_visits(repo, decision, receipt):
    sources = decision['visits']
    selected = {visit['id']: visit for visit in receipt['visits']}
    if len(selected) != len(receipt['visits']) or selected.keys() != sources.keys():
        raise ValueError('Wave decision must cover the exact independently reviewed visits')
    if decision.get('visitOrder', list(selected)) != list(selected):
        raise ValueError('Wave decision differs from the independently reviewed visit order')
    loaded = {}
    for name, source in sources.items():
        declaration, pin = load_visit(repo_file(repo, source['declaration']))
        visit = selected[name]
        if (pin != visit['manifestSha256'] or pin != source['sha256']
                or declaration['record']['id'] != name
                or declaration['baselineManifest'] != decision['baselineManifestSha256']
                or declaration['workedReceiptSha256'] != decision['baselineWorkedReceiptSha256']
                or source.get('route', visit['route']) != visit['route']
                or visit['heldChapters'] != source['originalPlayback']
                or declaration.get('proposedExceptions', []) != source['exceptions']
                or visit['proposedExceptions'] != source['exceptions']):
            raise ValueError(f'Wave decision differs from the reviewed declaration: {name}')
        loaded[name] = declaration
    owners = {part['ref']['record'] for entry in loaded.values() for part in entry['record']['workedSlicer']['parts']}
    registry = AssetRegistry.load_records(repo, sorted(owners))
    promoted = []
    for name, visit in selected.items():
        record, _ = visit_data(loaded[name], registry)
        config = record['workedSlicer']
        row = deepcopy(visit)
        chapters = {chapter['id']: chapter for chapter in row['chapters']}
        if (len(chapters) != len(row['chapters'])
                or {key: (item['frame'], item['mode']) for key, item in chapters.items()} != {
                    item['id']: (item['evidenceFrame'], item['acquisition']) for item in config['chapters']
                } or chapters.keys() & row['heldChapters'].keys()
                or row['heldChapters'].keys() != loaded[name].get('heldChapters', {}).keys()):
            raise ValueError(f'Wave chapter dispositions differ from the reviewed declaration: {name}')
        for scope in row.pop('proposedExceptions'):
            for key in scope['chapters']:
                chapters[key]['exceptions'].append({
                    **({'part': scope['part']} if 'part' in scope else {}),
                    'category': scope['category'],
                    'decision': decision['decision'],
                    'scope': scope['scope'],
                    'evidence': loaded[name]['evidence'][scope['evidence']],
                })
        promoted.append(row)
    return promoted


def wave_catalog(legacy, decision, receipt, promoted):
    prior = deepcopy(legacy['registeredAcquisitions'])
    by_id = {row['id']: row for row in promoted}
    if by_id.keys() & {visit['id'] for visit in prior['visits']}:
        raise ValueError('A wave decision overlaps the canonical predecessor visits')
    if not by_id.keys() <= {visit['id'] for visit in legacy['visits']}:
        raise ValueError('A wave decision names a visit missing from the canonical catalog')
    visits = []
    for visit in legacy['visits']:
        if visit['id'] in by_id:
            chosen = by_id[visit['id']]
            if visit['chapters'] != len(chosen['chapters']) + len(chosen['heldChapters']):
                raise ValueError(f"Wave does not account for every saved chapter: {visit['id']}")
            visit = dict(visit, route=chosen['route'].removeprefix(PREFIX + 'worked/'))
        visits.append(visit)
    stages = prior.setdefault('waves', {})
    if decision['wave'] in stages:
        raise ValueError('Wave is already present in the canonical predecessor')
    standalone = {}
    for key, scope in decision['standalone'].items():
        if scope['receipt'] != receipt.get(key):
            raise ValueError(f'Standalone approval differs from the verified overlay: {key}')
        for row in scope['exceptions']:
            for field in row.keys() & {'stations', 'views'}:
                if not set(row[field]) <= set(scope['receipt'][field]):
                    raise ValueError(f'Standalone approval contains an unverified {field}: {key}')
        standalone[key] = dict(scope, decision=decision['decision'])
    stages[decision['wave']] = {
        'decision': decision['decision'], 'overlayReceiptSha256': decision['overlayReceiptSha256'],
        'overlayRoutesSha256': decision['overlayRoutesSha256'],
        'independentReviewSha256': decision['independentReviewSha256'], 'standalone': standalone,
        'taskLimits': decision['taskLimits'],
    }
    prior['visits'].extend(promoted)
    return dict(visits=visits, chapterMeshBindings=legacy['chapterMeshBindings'], registeredAcquisitions=prior)


def edit_wave_pages(player, routes, edits, *, repo=REPO):
    changes = []
    seen = set()
    for edit in edits:
        route = edit['route']
        relative = file_route(route)
        suffix = '.js' if 'source' in edit else '.html'
        if relative in seen or not route.startswith(PREFIX + 'worked/') or not relative.endswith(suffix):
            raise ValueError(f'Expected one scoped edit per Worked route: {route}')
        seen.add(relative)
        claim = routes[route]
        if claim['sha256'] != edit['sha256']:
            raise ValueError(f'Wave page edit differs from its expected source: {route}')
        path = repo_file(player, relative)
        if 'source' in edit:
            raw = repo_file(repo, edit['source']).read_bytes()
            if digest(raw) != edit['sourceSha256']:
                raise ValueError(f'Wave route source differs from its approved polish: {route}')
        else:
            body = path.read_text()
            for original, replacement in edit['replace']:
                body = replace_once(body, original, replacement)
            raw = body.encode()
        path.write_bytes(raw)
        updated = digest(raw)
        for alias in sorted(key for key in routes if file_route(key) == relative):
            routes[alias] = dict(routes[alias], sha256=updated, bytes=len(raw))
            changes.append(dict(route=alias, beforeSha256=claim['sha256'], afterSha256=updated))
    return changes


def check_pack(stage, routes):
    packaged = load_catalog(stage)['objects']
    expected = {file_route(route).removeprefix('worked/'): (row['sha256'], row['bytes'])
                for route, row in routes.items() if route.startswith(PREFIX + 'worked/')}
    actual = {path: (key, row['bytes']) for key, row in packaged.items() for path in row['paths']}
    if actual != expected:
        raise ValueError('Canonical Worked archive does not cover the verified Worked routes')


def check_expected_scope(metadata, routes, decision):
    registered = metadata['registeredAcquisitions']['visits']
    standalone = decision['standalone']
    scope = dict(
        catalogVisits=len(metadata['visits']), playerRoutes=len(routes),
        registeredChapters=sum(len(row['chapters']) for row in registered),
        ordinaryChapters=sum(len(row.get('heldChapters', ())) for row in registered),
        duplexStations=len(standalone.get('duplex', {}).get('receipt', {}).get('stations', ())),
        cardiacViews=len(standalone.get('cardiac', {}).get('receipt', {}).get('views', ())),
    )
    if decision['expected'] != scope:
        raise ValueError(f'Prepared catalog scope differs from the lead decision: {scope}')


def prepare_wave(overlay, release, baseline_package, output, decision_path, review_path, *, repo=REPO):
    if output.exists() or output.is_symlink():
        raise ValueError('Choose a fresh canonical replay directory.')
    decision_file = repo_file(repo, decision_path)
    decision = read(decision_file)
    if decision['schemaVersion'] != 2 or decision['authority'] not in ('prepare', 'reseal'):
        raise ValueError('Use a version 2 per-wave decision authorizing preparation or reseal')
    read_pinned(review_path, decision['independentReviewSha256'])
    receipt, routes = accepted_overlay(overlay, release, decision)
    if receipt['routeNamespace'] != decision['routeNamespace']:
        raise ValueError('Wave namespace differs from its approved scope')
    parent = read_pinned(baseline_package / 'receipt.json', decision['baselineWorkedReceiptSha256'])
    verify_payload(baseline_package / 'catalog.json', dict(path='catalog.json', **parent['catalog']))
    if parent['catalog']['sha256'] != decision['baselineWorkedCatalogSha256']:
        raise ValueError('Predecessor catalog pin differs from its accepted receipt.')
    legacy = load_catalog(baseline_package, parent)
    if 'compactedPredecessorVisitSha256' in decision:
        approved = read(repo_file(repo, CLOSEOUT))
        wave_5b_declarations(repo, approved['visitManifestSha256'],
                             compacted=decision['compactedPredecessorVisitSha256'])
    metadata = wave_catalog(legacy, decision, receipt, wave_visits(repo, decision, receipt))
    if 'expected' in decision:
        check_expected_scope(metadata, routes, decision)
    if 'standaloneRoutesSha256' in decision:
        standalone = routes.keys() - {route for route in routes if route.startswith(PREFIX + 'worked/')}
        baseline = pinned_routes(release / 'manifest.json', decision['baselineManifestSha256'])
        names = (standalone - baseline.keys()) | legacy.get('standaloneRoutes', {}).keys()
        metadata['standaloneRoutes'] = {route: routes[route] for route in sorted(names)}
        standalone_files(metadata['standaloneRoutes'], decision)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.canonical-replay-', dir=output.parent) as work:
        stage = Path(work) / 'replay'
        player = stage / 'ultrasound-player'
        copy_tree(overlay / 'ultrasound-player', player)
        changes = edit_wave_pages(player, routes, decision['pageEdits'], repo=repo)
        verify_tree(player, routes)
        pack = stage / 'worked-package'
        freeze_playback(repo, player / 'worked', player, pack, metadata, decision=decision_path)
        check_pack(pack, routes)
        (stage / 'routes.json').write_bytes(encoded(routes))
        (stage / 'preparation.json').write_bytes(encoded(dict(
            wave=decision['wave'], authority=decision['authority'], changes=changes,
            decisionSha256=digest(decision_file.read_bytes()), routesSha256=digest((stage / 'routes.json').read_bytes()),
            workedReceiptSha256=digest((pack / 'receipt.json').read_bytes()),
        )))
        if output.exists() or output.is_symlink():
            raise ValueError('Output appeared while preparing the canonical replay.')
        stage.rename(output)


def wave_5b_declarations(repo, historical, *, compacted=None):
    """Read current declarations while retaining the separate approved overlay digests."""
    pins = historical if compacted is None else compacted
    if not isinstance(pins, dict) or pins.keys() != historical.keys():
        raise ValueError('Compacted Wave 5B source pins must cover the exact approved visits')
    folder = PACKAGE.relative_to(REPO).as_posix()
    declarations = {}
    for name, expected in pins.items():
        path = repo_file(repo, f'{folder}/visits/{slug(name)}/visit.json')
        declaration, digest = load_visit(path)
        if digest != expected:
            raise ValueError(f'Accepted Worked declaration changed: {name}')
        declarations[name] = declaration
    return declarations


def registered_acquisitions(repo, decision, receipt, retirements, *, compacted=None):
    visits = deepcopy(receipt['visits'])
    actual_holds = {visit['id']: sorted(visit['heldChapters']) for visit in visits if visit.get('heldChapters')}
    if (actual_holds != decision['originalPlayback'] or sum(map(len, actual_holds.values())) != 8
            or len(visits) != 11 or sum(len(visit['chapters']) for visit in visits) != 78
            or {visit['id']: visit['manifestSha256'] for visit in visits} != decision['visitManifestSha256']):
        raise ValueError('Canonical chapter dispositions differ from the 86 accepted uses')
    declarations = wave_5b_declarations(repo, decision['visitManifestSha256'], compacted=compacted)
    owner_paths = {part['ref']['record'] for declaration in declarations.values()
                   for part in declaration['record']['workedSlicer']['parts']}
    registry = AssetRegistry.load_records(repo, sorted(owner_paths))
    promoted_count = 0
    for visit in visits:
        declaration = declarations[visit['id']]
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


def freeze(overlay, release, baseline_package, output, *, repo=REPO, historical_package=None):
    if output.exists() or output.is_symlink():
        raise ValueError('Choose a fresh canonical Worked package directory.')
    if historical_package is not None:
        wave_5b_replay_receipt(repo, historical_package, required=True)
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
        freeze_playback(repo, player / 'worked', player, stage, metadata, historical_package=historical_package)
        check_pack(stage, routes)
        if output.exists() or output.is_symlink():
            raise ValueError('Output appeared while freezing the canonical Worked package.')
        stage.rename(output)
    return metadata['registeredAcquisitions']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('overlay', type=Path, help='Accepted cumulative overlay with verification')
    parser.add_argument('release', type=Path, help='Pinned predecessor packed release')
    parser.add_argument('baseline_package', type=Path, help='Retained predecessor Worked package')
    parser.add_argument('output', type=Path, help='Fresh local output')
    parser.add_argument('--decision', help='Repository-relative per-wave preparation decision')
    parser.add_argument('--review', type=Path, help='Independent wave review bound by the decision')
    parser.add_argument('--legacy-wave-5b-package', type=Path, help='Retained Wave 5B pack for exact legacy replay')
    args = parser.parse_args()
    if bool(args.decision) != bool(args.review):
        parser.error('--decision and --review must be supplied together')
    if args.decision and args.legacy_wave_5b_package:
        parser.error('--legacy-wave-5b-package is for the legacy Wave 5B replay')
    try:
        if args.decision:
            prepare_wave(args.overlay, args.release, args.baseline_package, args.output, args.decision, args.review)
            print(f'Prepared canonical replay in {args.output}')
            return
        result = freeze(args.overlay, args.release, args.baseline_package, args.output,
                        historical_package=args.legacy_wave_5b_package)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'Canonical Worked freeze failed: {error}\n')
    print(f"Froze {len(result['visits'])} canonical Worked visits with {len(result['retiredDrawers'])} retired drawers")


if __name__ == '__main__':
    main()
