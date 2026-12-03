"""Assemble explicitly selected worked-slicer visits over a verified Gallery player."""

import argparse
import json
import mimetypes
import posixpath
import re
import subprocess
from copy import deepcopy
from hashlib import sha256
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from ultrasound_worked import inputs as worked_inputs

from assetkit.ultrasound.poses import prepare_pose_exports
from assetkit.ultrasound.runtime import runtime_file
from med_assets.artifacts import repo_file, source_path, unique_keys, verify_payload
from med_assets.copy_tree import copy_tree
from med_assets.ultrasound.player import read_player_declaration

from .compact import load_visit
from .schema import bundle_bytes, mesh_bytes, part_registry, player_record, visit_data, visit_parts

PACKAGE = Path(__file__).resolve().parent
STUDY = PACKAGE.parent
REPO = STUDY.parents[1]
PREFIX = '/ultrasound-player/'
WORKED_RECEIPT = STUDY / 'gallery-worked/receipt.json'


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()


def pose_assets(repo, registry, declarations, scratch):
    """Stage the renderer import and any data needed by posed parts."""
    assets = {'worked/anatomy-pose.js': runtime_file(repo, 'anatomy-pose.js').read_bytes()}
    if any('pose' in part for part in visit_parts(data for _, data, _ in declarations)):
        support = scratch / 'pose-inputs'
        (support / 'geometry').mkdir(parents=True)
        prepare_pose_exports(repo, registry, support, [])
        assets['worked/anatomy-poses.json'] = runtime_file(repo, 'anatomy-poses.json').read_bytes()
        for file in support.rglob('*'):
            if file.is_file():
                assets['worked/' + file.relative_to(support).as_posix()] = file.read_bytes()
    return assets


def file_route(route):
    relative = unquote(route.removeprefix(PREFIX))
    return source_path(relative + 'index.html' if route.endswith('/') else relative)


def pinned_routes(manifest, digest):
    raw = manifest.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Gallery player manifest differs from its independent SHA-256')
    release = json.loads(raw, object_pairs_hook=unique_keys)
    if release['version'] != 1:
        raise ValueError('Unsupported Gallery player manifest version')
    return {route: claim for route, claim in release['routes'].items()
            if route.startswith(PREFIX) and not claim.get('localOnly')}


def verify_tree(player, routes):
    files = {}
    for route, claim in routes.items():
        path = file_route(route)
        identity = (claim['sha256'], claim['bytes'])
        if files.setdefault(path, identity) != identity:
            raise ValueError(f'Conflicting Gallery route aliases: {route}')
    actual = set()
    for entry in player.rglob('*'):
        if entry.is_symlink():
            raise ValueError(f'Linked player file: {entry}')
        if entry.is_file():
            actual.add(entry.relative_to(player).as_posix())
    if actual != files.keys():
        raise ValueError(f'Player route membership differs: {sorted(actual ^ files.keys())[:5]}')
    for name, (digest, size) in files.items():
        verify_payload(repo_file(player, name), {'path': name, 'sha256': digest, 'bytes': size})


def replace_once(document, original, replacement):
    if document.count(original) != 1:
        raise ValueError(f'Frozen Worked page contract differs at {original!r}')
    return document.replace(original, replacement, 1)


def selected_pages(visit, family):
    return {f'worked/tours/{family}/{visit}.html', f'worked/tours/{family}/{visit}-sweep.html',
            f'worked/cases/{visit}.html'}


def preserve_held_panels(course, original, held):
    for chapter, row in held.items():
        pattern = re.compile(r'<section class="chapter" id="' + re.escape(chapter) + r'"[^>]*>.*?</section>',
                             re.DOTALL)
        original_panel, = pattern.findall(original)
        generated_panel, = pattern.findall(course)
        note = f'<p data-held-acquisition>Original acquisition. {escape(row["reason"])}</p>'
        course = replace_once(course, generated_panel, original_panel.removesuffix('</section>') + note + '</section>')
    return course


def hybrid_tour(original):
    script = replace_once(original, 'const chapterParam =', (
        'const heldChapters = new Set(container.dataset.heldChapters.split(" "));\n'
        'const ordinarySweep = new URL(container.dataset.ordinarySweep, location.href);\n'
        'const chapterParam ='
    ))
    script = replace_once(script, "section.sourceSweep ? '../../index.html' : sweepURL", (
        "section.sourceSweep ? '../../index.html' : heldChapters.has(section.id) ? ordinarySweep : sweepURL"
    ))
    return replace_once(script, "section.sourceSweep ?? (casePlayer ? 'worked-case' : section.sweep)", (
        "section.sourceSweep ?? (heldChapters.has(section.id) ? 'ordinary-case' : casePlayer ? 'worked-case' : section.sweep)"
    ))


def render_pages(player, declaration, record):
    # The ordinary page writers remain covered by the frozen Worked input receipt.
    from case_library import FAMILIES, ROOT, case_page, link, load_cases
    from exam_sweep import sweep_page
    from exam_tours import evidence_index, evidence_url, exam_page

    visit, family = record['id'], record['family']
    owner, title = declaration['owner'], declaration['familyTitle']
    if FAMILIES[family][1] != owner:
        raise ValueError(f'Visit owner differs from the frozen Worked case: {visit}')
    related = load_cases(ROOT)[family]
    frozen_record = next((case for case in related if case['id'] == visit), None)
    if frozen_record is None:
        raise ValueError(f'Unknown frozen Worked visit: {visit}')

    chapters = record['workedSlicer']['chapters']
    held = declaration.get('heldChapters', {})
    timeline = chapters
    if held:
        ordinary = evidence_index(ROOT, {family: [frozen_record]}, FAMILIES)[visit]
        selected = {chapter['id']: chapter for chapter in chapters}
        if {chapter['id'] for chapter in ordinary} != selected.keys() | held.keys():
            raise ValueError(f'Active and held chapters must cover the frozen visit: {visit}')
        timeline = [selected.get(chapter['id'], chapter) for chapter in ordinary]
    course = exam_page(record, title, timeline)
    if held:
        original = (player / f'worked/tours/{family}/{visit}.html').read_text()
        course = preserve_held_panels(course, original, held)
        course = replace_once(course, '../../composed-tour/tour.js', '../../composed-tour/worked-slicer-tour.js')
        course = replace_once(course, 'data-case-player>', (
            f'data-case-player data-held-chapters="{" ".join(held)}" data-ordinary-sweep="{visit}-ordinary-sweep.html">'
        ))
    summary = record['workedSlicer'].get('reportSummary')
    if summary:
        impression = escape(record['impression'])
        required = ' '.join(summary['requires'])
        unavailable = escape(summary['unavailable'])
        course = replace_once(course, f'<h2>Impression</h2><p>{impression}</p>', (
            f'<h2>Impression</h2><p data-impression-chapters="{required}">{impression}</p>'
            f'<p data-impression-unavailable hidden>{unavailable}</p>'
        ))
    for chapter in chapters:
        if chapter.get('measurement') or chapter.get('requiredParts'):
            href = escape(evidence_url(visit + '.html', chapter))
            label = f'<li><a href="{href}">{escape(chapter["title"])}</a> · '
            measurement = escape(chapter.get('measurement') or chapter['observation'])
            course = replace_once(course, label + measurement, label + (
                f'<span data-measurement="{chapter["id"]}">{measurement}</span>'
            ))
    course = replace_once(course, '</body>',
                          f'<script src="../worked-slicer-report.js" data-visit="{visit}"></script></body>')

    sweep = sweep_page(player_record(record), owner, title)
    sweep = replace_once(sweep, '<script type="module" src="../case-sweep.js"></script>',
                         '<link rel="stylesheet" href="../case-sweep-slicer.css">\n'
                         '  <script type="module" src="../case-sweep-slicer.js"></script>')
    sweep = replace_once(sweep, f'<main data-owner="{owner}">',
                         f'<main data-owner="{owner}" data-slicer-adapter="../cases/{owner}/slicer-{visit}.js">')
    if held:
        sweep = replace_once(sweep, f'data-slicer-adapter="../cases/{owner}/slicer-{visit}.js">', (
            f'data-slicer-adapter="../cases/{owner}/slicer-{visit}.js" '
            f'data-held-chapters="{" ".join(held)}" data-ordinary-sweep="{visit}-ordinary-sweep.html">'
        ))
    readout = '<output id="value" for="position"></output>'
    sweep = replace_once(sweep, readout, '')
    sweep = replace_once(sweep, 'id="scan" width="800" height="440" aria-label="Modeled ultrasound acquisition"></canvas>',
                         'id="scan" width="800" height="440" aria-label="Ultrasound acquisition"></canvas>' + readout)
    sweep = replace_once(sweep, '<h3>Modeled ultrasound</h3>', '<h3>Ultrasound section</h3>')

    reading = deepcopy(record)
    images = {view['image']: view['plateImage'] for view in reading['views'] if 'plateImage' in view}
    for view in reading['views']:
        view['image'] = images.get(view['image'], view['image'])
    linked = [dict(chapter, viewImage=images.get(chapter['viewImage'], chapter['viewImage'])) for chapter in timeline]
    refs = read_player_declaration(player / 'worked/references.js', 'abdomenReferences')
    reading_link = link('../index.html?sweep=' + declaration['standaloneSweep'],
                        'Open the anatomy sweep and acquired comparisons')
    reading_html = case_page(reading, related, owner, reading_link, None, refs, linked)
    return {
        f'worked/tours/{family}/{visit}.html': course.encode(),
        f'worked/tours/{family}/{visit}-sweep.html': sweep.encode(),
        f'worked/cases/{visit}.html': reading_html.encode(),
    }


def apply_visit(player, baseline, bundle, repo, manifest, digest, adapter, registry, batch_bundle):
    record, exports = visit_data(manifest, registry)
    visit, family, owner = record['id'], record['family'], manifest['owner']
    config = record['workedSlicer']
    media_root = f'worked/cases/{owner}/' + config['mediaRoot']
    assets = {media_root + path: bundle_bytes(bundle, claim, batch_bundle=batch_bundle)
              for path, claim in manifest['media'].items()}
    for part in config['parts']:
        target = media_root + part['file']
        if target in assets:
            raise ValueError(f'Duplicate visit asset: {target}')
        assets[target] = mesh_bytes(repo, part, exports[part['id']])
    for chapter in config['chapters']:
        for frame in chapter.get('ct', []):
            for field in ('scan', 'overlay'):
                target = posixpath.normpath(media_root + frame[field])
                if target not in assets and not (
                    target.startswith(('worked/sweeps/', 'worked/media/')) and PREFIX + target in baseline
                ):
                    raise ValueError(f'Undeclared CT raster: {target}')
    assets[f'worked/cases/{owner}/slicer-{visit}.js'] = adapter.read_bytes()
    if manifest.get('heldChapters'):
        directory = f'worked/tours/{family}'
        assets[f'{directory}/{visit}-ordinary-sweep.html'] = (player / f'{directory}/{visit}-sweep.html').read_bytes()
        assets['worked/composed-tour/worked-slicer-tour.js'] = hybrid_tour(
            (player / 'worked/composed-tour/tour.js').read_text(),
        ).encode()
    pages = render_pages(player, manifest, record)
    if pages.keys() != selected_pages(visit, family) or not all(PREFIX + name in baseline for name in pages):
        raise ValueError(f'The selected visit does not own all overlay page replacements: {visit}')
    coverage = {
        'id': visit, 'title': record['title'], 'manifestSha256': digest,
        'route': PREFIX + f'worked/tours/{family}/{visit}.html',
        'chapters': [{
            'id': c['id'], 'title': c['title'], 'mode': c['acquisition'], 'frame': c['evidenceFrame'],
            'exceptions': [{key: manifest['approvedExceptions'][name][key] for key in ('part', 'category', 'decision')}
                           for name in c['exceptions']],
        } for c in config['chapters']],
    }
    if manifest.get('heldChapters'):
        coverage['heldChapters'] = manifest['heldChapters']
    return pages, assets, coverage


def assemble(release, manifest_sha256, visit_paths, bundle, output, *, portable=None, repo=REPO, batch_bundle=None):
    if output.exists() or output.is_symlink():
        raise ValueError(f'Choose a fresh worked-slicer output: {output}')
    declarations = [(path, *load_visit(path)) for path in visit_paths]
    if not declarations or len({data['record']['id'] for _, data, _ in declarations}) != len(declarations):
        raise ValueError('Select at least one visit and declare every visit only once')
    for _, data, _ in declarations:
        if data['baselineManifest'] != manifest_sha256:
            raise ValueError('Visit was approved against a different Gallery release')
        for claim in (*data['media'].values(), *data['evidence'].values()):
            bundle_bytes(bundle, claim, batch_bundle=batch_bundle)

    receipt_bytes = WORKED_RECEIPT.read_bytes()
    receipt_digest = sha256(receipt_bytes).hexdigest()
    if (any(data['workedReceiptSha256'] != receipt_digest for _, data, _ in declarations)
            or worked_inputs(repo) != json.loads(receipt_bytes)['inputs']):
        raise ValueError('Frozen Worked input fingerprints have drifted')
    baseline = pinned_routes(release / 'manifest.json', manifest_sha256)
    registry = part_registry(repo, visit_parts(data for _, data, _ in declarations))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.worked-slicer-', dir=output.parent) as scratch:
        stage = Path(scratch).resolve() / 'overlay'
        player = stage / 'ultrasound-player'
        if portable is None:
            subprocess.run(['node', str(repo / 'transport/tools/gallery_release.mjs'), 'export', str(release),
                            '--manifest-sha256', manifest_sha256, '--output', str(stage)], check=True)
        else:
            if portable.is_symlink() or not portable.is_dir():
                raise ValueError(f'Expected a verified portable ultrasound-player directory: {portable}')
            stage.mkdir()
            copy_tree(portable, player, symlinks=True)
        verify_tree(player, baseline)
        additions = {f'worked/{name}': runtime_file(repo, name).read_bytes()
                     for name in ('mesh-slicer.js', 'mesh-bmode.js')}
        additions.update(pose_assets(repo, registry, declarations, Path(scratch)))
        for name in ('case-sweep-slicer.js', 'case-sweep-slicer.css', 'worked-slicer-report.js'):
            additions[f'worked/tours/{name}'] = runtime_file(repo, f'worked_slicer/{name}').read_bytes()
        renderer = runtime_file(repo, 'worked_slicer/slicer-registered.js').read_bytes()
        for owner in {data['owner'] for _, data, _ in declarations}:
            additions[f'worked/cases/{owner}/slicer-registered.js'] = renderer
        replacements = {}
        visits = []
        for path, data, digest in declarations:
            pages, assets, coverage = apply_visit(player, baseline, bundle, repo, data, digest,
                                                 path.with_name('acquisition.js'), registry, batch_bundle)
            if replacements.keys() & pages.keys():
                raise ValueError('Selected visits collide on overlay page routes')
            for name, raw in assets.items():
                if additions.setdefault(name, raw) != raw:
                    raise ValueError(f'Conflicting shared overlay payload: {name}')
            replacements.update(pages)
            visits.append(coverage)

        routes = dict(baseline)
        for name, raw in sorted((additions | replacements).items()):
            route = PREFIX + name
            if (route in baseline) != (name in replacements) or (player / name).exists() != (name in replacements):
                raise ValueError(f'Unexpected overlay route overlap: {route}')
            target = player / source_path(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            routes[route] = {
                'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'name': target.name,
                'mediaType': mimetypes.guess_type(name)[0] or 'application/octet-stream',
                'immutable': False, 'inline': True,
            }
        verify_tree(player, routes)
        index = encoded(routes)
        (stage / 'routes.json').write_bytes(index)
        receipt = {
            'version': 1, 'baselineManifestSha256': manifest_sha256,
            'workedReceiptSha256': receipt_digest,
            'routesSha256': sha256(index).hexdigest(), 'visits': sorted(visits, key=lambda row: row['id']),
            'unchangedRoutes': len(baseline) - len(replacements),
            'replacedRoutes': sorted(PREFIX + name for name in replacements),
            'addedRoutes': sorted(PREFIX + name for name in additions),
        }
        (stage / 'overlay-receipt.json').write_bytes(encoded(receipt))
        if output.exists() or output.is_symlink():
            raise ValueError(f'Output appeared while assembling: {output}')
        stage.rename(output)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--visit', action='append', required=True, type=Path)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--batch-bundle', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--portable', type=Path, help='Use a previously exported ultrasound-player directory')
    args = parser.parse_args()
    try:
        receipt = assemble(args.release.resolve(), args.manifest_sha256, args.visit,
                           args.bundle.resolve(), args.output, portable=args.portable, batch_bundle=args.batch_bundle)
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError, TypeError) as error:
        parser.exit(1, f'Worked-slicer overlay failed: {error}\n')
    print(f"Assembled {len(receipt['visits'])} opt-in visit(s). Route index {receipt['routesSha256']}")


if __name__ == '__main__':
    main()
