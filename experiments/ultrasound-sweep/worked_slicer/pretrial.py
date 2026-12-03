"""Add isolated registered visits to a verified, unchanged Wave 5B player."""

import argparse
import mimetypes
import posixpath
import re
import subprocess
from hashlib import sha256
from html import escape, unescape
from pathlib import Path
from tempfile import TemporaryDirectory

from assetkit.ultrasound.runtime import runtime_file
from assetkit.ultrasound.visits import CAROTID_RATIOS
from med_assets.artifacts import repo_file, source_path, verify_bytes
from ultrasound_worked import read


from . import carotid_runtime, worked_echo_runtime
from .compact import load_visit
from .overlay import (
    PACKAGE,
    PREFIX,
    REPO,
    WORKED_RECEIPT,
    encoded,
    pose_assets,
    render_pages,
    replace_once,
    verify_tree,
    worked_inputs,
)
from .portable import CACHE, PLAYER, materialize_player
from .schema import EXCEPTIONS, bundle_bytes, mesh_bytes, part_registry, visit_data, visit_parts
from .schema import load_visit as load_visit_raw

TAG = 'wave5c-'
VISITS = {'aaa-positive', 'aaa-indeterminate', 'carotid-plaque', 'carotid-normal'}
OVERNIGHT_VISITS = VISITS | {'aaa-negative', 'carotid-limited'}
CONTROLLER = 'case-sweep-slicer.js'
SHARED_MODULES = {
    'wave5c-duplex.js': 'experiments/ultrasound-sweep/carotid-survey/duplex.js',
    'wave5c-doppler.js': (
        'experiments/ultrasound-sweep/worked_slicer/pretrial_visits/carotid-normal/wave5c-doppler.js'
    ),
}


def registered_runtime(*, curved=False, carotid=False):
    """Adapt the shared registered renderer only for the pilot's signal hook."""
    source = runtime_file(REPO, 'worked_slicer/slicer-registered.js').read_text()
    edits = (
        ('createAcquisition(record)', 'createAcquisition(record, { decorateScan } = {})'),
        ('let raster, calipers, status, legends;', 'let raster, calipers, status, legends, signal;'),
        ("status: Object.fromEntries(unavailable.map(id => [id, 'unavailable'])),", (
            "status: Object.fromEntries(unavailable.map(id => [id, 'unavailable'])),\n"
            "        doppler: chapter.doppler && { status: 'unavailable', reason: 'mesh-missing' },"
        )),
        ('ink.putImageData(new ImageData(result.pixels, raster.columns, raster.rows), 0, 0);', (
            'ink.putImageData(new ImageData(result.pixels, raster.columns, raster.rows), 0, 0);\n'
            '      signal = decorateScan?.({ context: ink, plane, result, chapter, frame, overlay });\n'
            '      if (signal?.calipers) calipers = signal.calipers;'
        )),
        ("calipersAvailable = marks.every(({id}) => calipers.get(id).status === 'measured');", (
            'if (signal?.readout !== undefined) value = signal.readout;\n'
            "    calipersAvailable = signal?.available !== false && marks.every(({id}) => calipers.get(id).status === 'measured');"
        )),
        ('status: status && Object.fromEntries(status),', (
            'status: status && Object.fromEntries(status),\n'
            '      ...(chapter.doppler ? { doppler: signal?.evidence } : { extension: signal?.evidence }),'
        )),
        ('calipersAvailable && !chapter.marks.length', 'calipersAvailable && !chapter.marks.length && !chapter.doppler'),
    )
    for original, replacement in edits:
        source = replace_once(source, original, replacement)
    if curved:
        source = replace_once(source, "from '../../mesh-bmode.js'", "from './wave5c-mesh-bmode-curved.js'")
        source = replace_once(source, '    drawSectionCalipers(ink, raster, calipers);', '''    drawSectionCalipers(ink, raster, calipers);
    if (!ct && plane.lensRadiusMm) {
      const radius = plane.lensRadiusMm / raster.pitchMm;
      const center = [raster.origin[0], raster.origin[1] - radius];
      const outer = radius + plane.fieldDepthMm / raster.pitchMm;
      const half = plane.sectorHalfAngleDeg * Math.PI / 180;
      const start = Math.PI / 2 - half, end = Math.PI / 2 + half;
      const sector = new Path2D();
      sector.arc(...center, outer, start, end);
      sector.arc(...center, radius, end, start, true);
      sector.closePath();
      ink.save();
      ink.globalCompositeOperation = 'destination-in';
      ink.fillStyle = 'white';
      ink.fill(sector);
      ink.restore();
      ctx.save();
      ctx.fillStyle = 'black';
      ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
      ctx.restore();
    }''')
    return (carotid_runtime.ratio_runtime(source) if carotid else source).encode()


def curved_bmode():
    source = runtime_file(REPO, 'mesh-bmode.js').read_text()
    edits = (
        ("from './mesh-slicer.js'", "from '../../mesh-slicer.js'"),
        ('    const halfWidth = plane.fieldWidthMm / 2;', '''    const lens = plane.lensRadiusMm;
    const outer = lens && lens + plane.fieldDepthMm;
    const half = lens && plane.sectorHalfAngleDeg * Math.PI / 180;
    const slope = Math.tan(half);
    const halfWidth = lens ? outer * Math.sin(half) : plane.fieldWidthMm / 2;'''),
        ('        const lateral = (col - origin[0]) * pitchMm;', '''        const lateral = (col - origin[0]) * pitchMm;
        if (lens) {
          const axial = depth + lens;
          const radialSquared = axial * axial + lateral * lateral;
          if (Math.abs(lateral) > axial * slope || radialSquared > outer * outer) continue;
        }'''),
    )
    for original, replacement in edits:
        source = replace_once(source, original, replacement)
    return source.encode()


def pilot_pages(player, declaration, record, *, tag=TAG):
    visit = record['id']
    config = record.get('workedSlicer', {})
    report_ratios = config.get('reportRatios')
    requires = config.get('reportRequires')
    report_hold = config.get('reportHold')
    if report_hold and (not declaration.get('heldChapters') or not requires):
        raise ValueError('An ordinary impression link requires a chapter hold and a gated impression')
    ordinary_reading = report_hold or (tag == worked_echo_runtime.TAG and requires)
    names = {
        f'{visit}.html': f'{tag}{visit}.html',
        f'{visit}-sweep.html': f'{tag}{visit}-sweep.html',
        f'slicer-{visit}.js': f'{tag}slicer-{visit}.js',
        CONTROLLER: tag + CONTROLLER,
    }
    pages = {}
    for name, body in render_pages(player, declaration, record).items():
        directory, file = posixpath.split(name)
        tour = file == f'{visit}.html' and directory.startswith('worked/tours/')
        if ordinary_reading and name == f'worked/cases/{visit}.html':
            # The frozen case reading contains fixed plates and the ordinary impression.
            continue
        if report_ratios and tour:
            body = carotid_runtime.report_page(body, report_ratios)
        if requires and tour:
            original = f'<h2>Impression</h2><p>{escape(record["impression"])}</p>'
            chapters = escape(' '.join(requires['chapters']))
            body = replace_once(body, original.encode(), (
                f'<h2>Impression</h2><p hidden data-impression-chapters="{chapters}">{escape(record["impression"])}</p>'
                f'<p data-impression-unavailable>{escape(requires["unavailable"])}</p>'
            ).encode())
        for previous, pilot in names.items():
            body = body.replace(previous.encode(), pilot.encode())
        if ordinary_reading:
            body = body.replace(f'href="../../cases/{tag}{visit}.html"'.encode(),
                                f'href="../../cases/{visit}.html"'.encode())
            body = body.replace(b'>Worked views and acquired comparisons<',
                                b'>Ordinary worked views and acquired comparisons<')
        if report_hold and tour:
            anchor = f'<p data-impression-unavailable>{escape(requires["unavailable"])}</p>'
            body = replace_once(body, anchor.encode(), (
                f'{anchor}<p data-held-impression>{escape(report_hold)}</p>'
                f'<p><a href="./{visit}.html#impression">Read the ordinary case impression</a></p>'
            ).encode())
            for chapter, hold in declaration['heldChapters'].items():
                href = rf'{re.escape(tag + visit)}\.html\?chapter={re.escape(chapter)}&amp;frame=[0-9]+#exam'
                evidence = rf'(<li><a href="{href}">[^<]+</a>) · [^<]+</li>'
                original, = re.finditer(evidence.encode(), body)
                link = original[1]
                if tag == worked_echo_runtime.TAG:
                    link = replace_once(link, f'{tag}{visit}.html'.encode(), f'{visit}.html'.encode())
                replacement = (f' · <span data-held-evidence="{escape(chapter)}">'
                               f'Ordinary acquisition. {escape(hold["reason"])}</span></li>')
                body = replace_once(body, original[0], link + replacement.encode())
        pages[f'{directory}/{names[file]}'] = body
    if declaration.get('heldChapters'):
        tour = f"worked/tours/{record['family']}/{visit}.html"
        canonical_sweep, = re.findall(rb'data-sweep-url="([^"]+)"', (player / tour).read_bytes())
        canonical_sweep = unescape(canonical_sweep.decode()).encode()
        for name, body in pages.items():
            pages[name] = body.replace(
                f'data-ordinary-sweep="{visit}-ordinary-sweep.html"'.encode(),
                b'data-ordinary-sweep="' + canonical_sweep + b'"',
            )
    return pages


def pilot_assets(declaration, record, adapter, exports, bundle, baseline, *, overnight=False, tag=TAG):
    owner, config = declaration['owner'], record['workedSlicer']
    root = f'worked/cases/{owner}/'
    media = root + config['mediaRoot']
    assets = {media + name: bundle_bytes(bundle, claim, batch_bundle=bundle)
              for name, claim in declaration['media'].items()}
    for part in config['parts']:
        path = media + part['file']
        if path in assets:
            raise ValueError(f'A pilot mesh overlaps a different declared asset: {path}')
        assets[path] = mesh_bytes(REPO, part, exports[part['id']])
    for chapter in config['chapters']:
        for frame in chapter.get('ct', []):
            for field in ('scan', 'overlay'):
                path = posixpath.normpath(media + frame[field])
                if path not in assets and not (
                    path.startswith(('worked/sweeps/', 'worked/media/')) and PREFIX + path in baseline
                ):
                    raise ValueError(f'Undeclared pilot CT raster: {path}')
    shared_adapter = declaration.get('adapter')
    if shared_adapter:
        if adapter.exists():
            raise ValueError(f'Choose a local or shared adapter for {record["id"]}')
        source = shared_adapter['source']
        available = {
            (PACKAGE / 'pretrial_visits' / visit / 'acquisition.js').relative_to(REPO).as_posix()
            for visit in VISITS
        }
        if source not in available:
            raise ValueError(f'Undeclared shared pilot adapter: {source}')
        adapter_bytes = verify_bytes(repo_file(REPO, source).read_bytes(), dict(path=source, **shared_adapter))
    else:
        adapter_bytes = adapter.read_bytes()
    curved = tag == TAG and overnight and any(chapter['acquisition'] == 'runtime-slicer' and chapter['pose'].get('lensRadiusMm')
                               for chapter in config['chapters'])
    carotid = 'dopplerRatios' in config
    if curved or carotid:
        runtime = carotid_runtime.RUNTIME if carotid else f'{TAG}slicer-curved.js'
        adapter_bytes = replace_once(adapter_bytes, b'wave5c-slicer-registered.js', runtime.encode())
        assets[root + runtime] = registered_runtime(curved=curved, carotid=carotid)
    if curved:
        assets[f'{root}{TAG}mesh-bmode-curved.js'] = curved_bmode()
    if carotid:
        original = (REPO / SHARED_MODULES['wave5c-doppler.js']).read_text()
        assets[root + carotid_runtime.DOPPLER] = carotid_runtime.doppler_runtime(original).encode()
        assets[root + carotid_runtime.CORE] = (REPO / SHARED_MODULES['wave5c-duplex.js']).read_bytes()
        assets[root + carotid_runtime.RATIOS] = (REPO / CAROTID_RATIOS).read_bytes()
        assets['worked/tours/' + carotid_runtime.REPORT] = carotid_runtime.report_bytes()
    if tag == 'wave5d-':
        from . import pregnancy_runtime

        family = record['family']
        scoped_runtime = pregnancy_runtime.registered_filename(family)
        if scoped_runtime != pregnancy_runtime.RUNTIME:
            adapter_bytes = replace_once(adapter_bytes, pregnancy_runtime.RUNTIME.encode(), scoped_runtime.encode())
        assets.update({root + name: content for name, content in pregnancy_runtime.modules(family).items()})
    elif tag == worked_echo_runtime.TAG:
        assets.update({root + name: content for name, content in worked_echo_runtime.modules().items()})
        assets[media + 'poses.json'] = worked_echo_runtime.pose_module(record['id'], config)
    else:
        assets[f'{root}{tag}slicer-registered.js'] = registered_runtime()
    assets[f"{root}{tag}slicer-{record['id']}.js"] = adapter_bytes
    for name, claim in declaration.get('modules', {}).items():
        if not name.startswith(tag) or not name.endswith('.js') or posixpath.basename(name) != name:
            raise ValueError(f'Expected a namespaced pilot module: {name}')
        target = root + name
        if target in assets:
            raise ValueError(f'A pilot module overlaps a declared asset: {target}')
        source = claim.get('source')
        if source is None:
            origin = repo_file(adapter.parent, name)
        elif source == SHARED_MODULES.get(name):
            origin = repo_file(REPO, source)
        else:
            raise ValueError(f'Pilot module has an undeclared shared source: {name}')
        assets[target] = verify_bytes(origin.read_bytes(), dict(path=name, **claim))
    return assets


def overnight_visit(path, declaration, *, tag=TAG):
    raw, _ = load_visit_raw(path)
    if raw.get('version') != 2 or path.stat().st_size > 250_000 or len(path.read_bytes().splitlines()) > 2_500:
        raise ValueError(f'Overnight visits require compact version 2 within repository limits: {path}')
    if declaration['approvedExceptions']:
        raise ValueError(f'Lead approvals belong to separate closeout: {path}')
    from case_library import FAMILIES, ROOT, load_cases
    from exam_tours import evidence_index

    record = declaration['record']
    family, visit = record['family'], record['id']
    ordinary, = (case for case in load_cases(ROOT)[family] if case['id'] == visit)
    frozen = evidence_index(ROOT, {family: [ordinary]}, FAMILIES)[visit]
    active = {chapter['id']: chapter['evidenceFrame'] for chapter in record['workedSlicer']['chapters']}
    held = declaration.get('heldChapters', {})
    if active.keys() | held.keys() != {chapter['id'] for chapter in frozen}:
        raise ValueError(f'Active and held chapters must cover the frozen visit: {visit}')
    if tag == TAG and set(active.values()) != {14}:
        raise ValueError(f'Worked vascular chapters must keep the saved frame 14: {visit}')
    if tag != TAG and any(active[row['id']] != row['evidenceFrame'] for row in frozen if row['id'] in active):
        raise ValueError(f'Registered chapters must keep their ordinary saved frame: {visit}')
    if tag == 'wave5d-':
        from .pregnancy_runtime import check_chapters

        check_chapters(record['workedSlicer'], family)
    if tag == worked_echo_runtime.TAG:
        worked_echo_runtime.check_visit(record)
        if held and not record['workedSlicer'].get('reportHold'):
            raise ValueError(f'Worked echo holds need explicit ordinary report evidence: {visit}')
    proposals = declaration.get('proposedExceptions', [])
    if not isinstance(proposals, list) or any(
        row['category'] not in EXCEPTIONS or not row['scope'] or not row['decision'] or not row['chapters']
        or not set(row['chapters']) <= active.keys() or row['evidence'] not in declaration['evidence']
        for row in proposals
    ):
        raise ValueError(f'Proposed exceptions need active chapters, scope and pinned evidence: {visit}')
    if any(not row['reopen'] or row['evidence'] not in declaration['evidence'] for row in held.values()):
        raise ValueError(f'Holds need pinned evidence and a reopen condition: {visit}')
    return {row['id']: row['evidenceFrame'] for row in frozen if row['id'] in held}


def assemble(release, pin, declarations, bundle, output, *, cache=CACHE, portable=None, clean_export=False,
             overnight=False, tag=TAG):
    if output.exists() or output.is_symlink():
        raise ValueError(f'Choose a fresh additive overlay output: {output}')
    visits = [(path, *load_visit(path)) for path in declarations]
    ids = {visit['record']['id'] for _, visit, _ in visits}
    if tag == TAG:
        eligible = ids <= (OVERNIGHT_VISITS if overnight else VISITS)
    elif tag == worked_echo_runtime.TAG:
        eligible = overnight and ids <= worked_echo_runtime.CASES and all(
            visit['owner'] == 'echo'
            and visit['record']['family'] == 'echo'
            and visit['record']['workedSlicer']['mediaRoot'] == f"{tag}{visit['record']['id']}/"
            for _, visit, _ in visits
        )
    else:
        eligible = tag == 'wave5d-' and overnight and all(
            visit['record']['family'].startswith('pregnancy-')
            and visit['record']['workedSlicer']['mediaRoot'] == f"{tag}{visit['record']['id']}/"
            for _, visit, _ in visits
        )
    if not visits or not eligible or len(ids) != len(visits):
        raise ValueError(f'Select distinct visits owned by {tag}')
    worked_digest = sha256(WORKED_RECEIPT.read_bytes()).hexdigest()
    if worked_inputs(REPO) != read(WORKED_RECEIPT)['inputs']:
        raise ValueError('Canonical Worked input fingerprints differ from the frozen receipt')
    for _, visit, _ in visits:
        if (visit['baselineManifest'] != pin or visit['workedReceiptSha256'] != worked_digest
                or (visit.get('heldChapters') and not overnight)):
            raise ValueError('Pilot scope or baseline differs from the accepted Wave 5B seal')
        for claim in visit['evidence'].values():
            bundle_bytes(bundle, claim, batch_bundle=bundle)

    registry = part_registry(REPO, visit_parts(visit for _, visit, _ in visits))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.vascular-pilot-', dir=output.parent) as directory:
        stage = Path(directory) / 'pilot'
        baseline = materialize_player(release, pin, stage, cache=cache, portable=portable, clean_export=clean_export)
        player = stage / PLAYER
        controller = replace_once(runtime_file(REPO, f'worked_slicer/{CONTROLLER}').read_bytes(), b"record.id + '.html'",
                                  f"'{tag}' + record.id + '.html'".encode())
        if overnight:
            controller = replace_once(controller, b'url.search = location.search;',
                                      b'for (const [key, value] of params) url.searchParams.set(key, value);')
        assets = {f'worked/tours/{tag}{CONTROLLER}': controller}
        for name, raw in pose_assets(REPO, registry, visits, Path(directory)).items():
            existing = baseline.get(PREFIX + name)
            if existing is None:
                assets[name] = raw
            else:
                verify_bytes(raw, {**existing, 'path': name})
        coverage = []
        for path, declaration, digest in visits:
            held_frames = overnight_visit(path, declaration, tag=tag) if overnight else {}
            record, exports = visit_data(declaration, registry)
            if overnight and record['family'] == 'carotid':
                carotid_runtime.configure_report(record)
            pages = pilot_pages(player, declaration, record, tag=tag)
            additions = pilot_assets(declaration, record, path.with_name('acquisition.js'), exports, bundle, baseline,
                                     overnight=overnight, tag=tag)
            for name, raw in (pages | additions).items():
                if assets.setdefault(name, raw) != raw:
                    raise ValueError(f'Conflicting pilot payload: {name}')
            visit, family = record['id'], record['family']
            visit_route = f'{PREFIX}worked/tours/{family}/{visit}.html'
            item = {
                'id': visit, 'manifestSha256': digest, 'route': f'{PREFIX}worked/tours/{family}/{tag}{visit}.html',
                'chapters': [{'id': chapter['id'], 'frame': chapter['evidenceFrame']}
                             for chapter in record['workedSlicer']['chapters']],
            }
            if overnight:
                item['title'] = record['title']
                item['chapters'] = [
                    dict(entry, title=chapter['title'], mode=chapter['acquisition'], exceptions=[])
                    for entry, chapter in zip(item['chapters'], record['workedSlicer']['chapters'], strict=True)
                ]
                item['proposedExceptions'] = declaration.get('proposedExceptions', [])
                item['heldChapters'] = {
                    chapter: dict(hold, route=f'{visit_route}?chapter={chapter}&frame={held_frames[chapter]}')
                    for chapter, hold in declaration.get('heldChapters', {}).items()
                }
            coverage.append(item)

        routes = dict(baseline)
        for name, raw in sorted(assets.items()):
            route = PREFIX + name
            entry = player / source_path(name)
            if route in baseline or entry.exists():
                raise ValueError(f'Pilot attempted to replace a frozen route: {route}')
            entry.parent.mkdir(parents=True, exist_ok=True)
            entry.write_bytes(raw)
            routes[route] = {
                'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'name': entry.name,
                'mediaType': mimetypes.guess_type(name)[0] or 'application/octet-stream',
                'immutable': False, 'inline': True,
            }
        verify_tree(player, routes)
        raw = encoded(routes)
        (stage / 'routes.json').write_bytes(raw)
        receipt = {
            'version': 1, 'baselineManifestSha256': pin, 'workedReceiptSha256': worked_digest,
            'routesSha256': sha256(raw).hexdigest(), 'visits': coverage,
            'addedRoutes': sorted(routes.keys() - baseline.keys()), 'unchangedRoutes': len(baseline),
        }
        if overnight:
            receipt['routeNamespace'] = tag
        receipt_name = 'overlay-receipt.json' if overnight else 'pilot-receipt.json'
        (stage / receipt_name).write_bytes(encoded(receipt))
        if output.exists() or output.is_symlink():
            raise ValueError(f'Output appeared while assembling: {output}')
        stage.rename(output)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--visit', type=Path, action='append', required=True)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--overnight', action='store_true', help='Assemble complete opt-in Worked visits')
    parser.add_argument('--namespace', choices=(TAG, 'wave5d-', worked_echo_runtime.TAG), default=TAG)
    parser.add_argument('--cache', type=Path, default=CACHE)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--portable', type=Path)
    source.add_argument('--clean-export', action='store_true')
    args = parser.parse_args()
    try:
        receipt = assemble(args.release, args.manifest_sha256, args.visit, args.bundle, args.output,
                           cache=args.cache.absolute(), portable=args.portable, clean_export=args.clean_export,
                           overnight=args.overnight, tag=args.namespace)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Additive overlay assembly failed: {error}\n')
    print(f"Verified {receipt['unchangedRoutes']} baseline routes and {len(receipt['addedRoutes'])} pilot routes")


if __name__ == '__main__':
    main()
