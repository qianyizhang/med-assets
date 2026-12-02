"""Freeze and restore the distributable worked-exam layer over the standalone player."""

import argparse
import json
import mimetypes
import os
import re
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from typing import cast
from zipfile import ZipFile

from med_assets.artifacts import repo_file, verify_bytes
from med_assets.ultrasound import GALLERY_MEDIA_LICENSES, load_catalog, write_catalog
from med_assets.ultrasound.catalog import verify_worked_files
from ultrasound_discovery import (
    encoded,
    identity,
    member,
    read,
    script_data,
    verified_playback_pack,
)

from assetkit.registry import AssetRegistry

STUDY = 'experiments/ultrasound-sweep'
PACKAGE = f'{STUDY}/gallery-worked'
PREFIX = '/ultrasound-player/'
ARCHIVES = ('exams.zip', 'aaa-acquisitions.zip')
STANDALONE_ARCHIVE = 'standalone-additions.zip'
WORKED_COLLECTION = 'ultrasound-gallery-worked'
CLOSEOUT = 'records/campaigns/ultrasound-refinement/wave-5b/closeout.json'
WAVE_5B_RECEIPT = '1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1'
FREEZER_SOURCES = (
    'sites/anatomy-gallery/tools/ultrasound_worked.py',
    f'{STUDY}/worked_slicer/canonical.py',
)
EXCLUDED = {'development', 'exams'}
MEDIA_TYPES = {
    '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
    '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.svg': 'image/svg+xml',
    '.mesh': 'application/octet-stream', '.raw': 'application/octet-stream',
    '.txt': 'text/plain; charset=utf-8',
}


def installed_wave_5b_receipt(package):
    receipt = package / 'receipt.json'
    if receipt.is_file() and identity(receipt)['sha256'] == WAVE_5B_RECEIPT:
        return read(receipt)
    return None


def wave_5b_replay_receipt(repo, package, *, required=False):
    """Validate the exact legacy receipt against the recorded source checkout."""
    historical = installed_wave_5b_receipt(package)
    if historical is None:
        if required:
            raise ValueError('Legacy replay requires the exact Wave 5B package.')
    elif inputs(repo, package=package) != historical['inputs']:
        raise ValueError('Replay the exact Wave 5B receipt from its recorded source checkout.')
    return historical


def inputs(repo, *, decision=None, package=None):
    study = repo / STUDY
    sources = [
        repo / 'src/med_assets/collection_members.py',
        repo / 'src/med_assets/ultrasound/__init__.py',
        repo / 'src/med_assets/ultrasound/publication.py',
        repo / 'src/med_assets/ultrasound/review.py',
        repo / 'src/med_assets/ultrasound/review_archives.py',
        repo / 'sites/anatomy-gallery/tools/ultrasound_worked.py',
        *(study / name for name in (
            'assemble_tours.py', 'case_library.py', 'exam_sweep.py', 'exam_tours.py',
            'aaa_tours.py', 'aaa_delivery.py', 'survey_exemplars.py', 'pathology_companions.py',
            'asset_qualification.py', 'thyroid_tour.py', 'tour_timeline.py',
            'index.html', 'study.js', 'scene.js', 'case-scene.js', 'study.css',
            'cases/cases.css', 'cardiac/reference/sources.json',
            'cases/acquired/references.json', 'gallery-discovery/receipt.json',
        )),
        *study.glob('cases/*/cases.json'), *study.glob('cases/*/consumer.json'),
        *study.glob('cases/*/playable*.js'), *study.glob('composed-tour/*.*'),
        *study.glob('pathology/*.*'), *study.glob('tours/case-sweep.*'),
        *study.glob('tours/aaa/*.*'), *study.glob('cardiac/heart-*.js'),
        *study.glob('cardiac/measure/*.js'),
    ]
    if (repo / CLOSEOUT).is_file():
        slicer = study / 'worked_slicer'
        sources.extend((
            repo / CLOSEOUT, slicer / 'canonical.py', slicer / 'schema.py',
            slicer / 'overlay.py', slicer / 'slicer-registered.js',
            slicer / 'case-sweep-slicer.js', slicer / 'case-sweep-slicer.css',
            slicer / 'worked-slicer-report.js', study / 'mesh-slicer.js', study / 'mesh-bmode.js',
            *slicer.glob('visits/*/visit.json'), *slicer.glob('visits/*/acquisition.js'),
        ))
    package = package if package is not None else repo / PACKAGE
    installed = package / 'receipt.json'
    if decision is None and installed.is_file():
        decision = read(installed).get('closeoutDecision')
    if decision is not None:
        decision_source = repo_file(repo, relative_path(decision))
        sources.append(decision_source)
        sources.extend(repo_file(repo, relative_path(path)) for path in read(decision_source)['recipeInputs'])
    pins = {p.relative_to(repo).as_posix(): identity(p)['sha256'] for p in sorted(set(sources)) if p.is_file()
            and not p.name.startswith('verify-')}
    historical = installed_wave_5b_receipt(package) if decision is None else None
    if historical is not None:
        # These producer scripts describe the historical seal. Its exact receipt pins
        # their old bytes. Playback sources still have to match the current checkout.
        pins.update({path: historical['inputs'][path] for path in FREEZER_SOURCES})
    return pins


def relative_path(value):
    path = PurePosixPath(value)
    if (path.as_posix() != value or path.is_absolute() or '..' in path.parts
            or not re.fullmatch(r'[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*', value)):
        raise ValueError(f'Invalid worked-exam path: {value!r}')
    return value


def media_type(name):
    if name.endswith('/LICENSE'):
        return 'text/plain; charset=utf-8'
    suffix = PurePosixPath(name).suffix
    result = MEDIA_TYPES.get(suffix)
    return result or mimetypes.types_map.get(suffix, 'application/octet-stream')


def verify_curated_study(repo, assembled):
    refs = script_data(assembled / 'references.js', 'abdomenReferences')
    restricted = [row for row in refs.values() if row['license'] not in GALLERY_MEDIA_LICENSES]
    if not restricted or any('path' in row or 'poster' in row for row in restricted):
        raise ValueError('Build the citation-only Gallery worked selection before freezing.')
    if (assembled / 'cardiac/reference/bse').exists() or (assembled / 'cardiac/index.html').exists():
        raise ValueError('The separate cardiac acquisition library does not belong in worked exams.')
    known = read(repo / STUDY / 'cases/acquired/references.json')
    allowed = {row[key] for row in known.values() if row['license'] in GALLERY_MEDIA_LICENSES
               for key in ('path', 'poster') if key in row}
    acquired = assembled / 'cases/acquired'
    actual = {path.relative_to(acquired).as_posix() for path in acquired.rglob('*') if path.is_file()}
    if actual != allowed:
        raise ValueError('Worked case media differs from the licensed local selection.')


def visits(assembled, inventory):
    rows = []
    for case in inventory['cases']:
        info = case['record']
        route = relative_path(case['url'])
        if not (assembled / route).is_file():
            raise ValueError(f'Missing worked exam {route}')
        rows.append(dict(id=case['id'], title=case['title'], family=case['familyTitle'],
                         kind=info['kind'], route=route, chapters=len(case['chapters'])))
    if (len(rows) != 32 or len({row['id'] for row in rows}) != 32
            or sum(row['chapters'] for row in rows) != 410
            or len({row['family'] for row in rows}) != 10):
        raise ValueError('Expected 32 worked exams, 410 chapters and ten families.')
    return rows


def freeze(repo, assembled, standalone, destination):
    if (repo / CLOSEOUT).is_file():
        raise ValueError('Use the canonical Worked rebuild in gallery-worked/README.md.')
    verify_curated_study(repo, assembled)
    inventory = read(assembled / 'development/asset-inventory.json')
    rows = visits(assembled, inventory)
    chapter_bindings = {
        case: {chapter: {part: binding['chapterSha256'] for part, binding in parts.items()}
               for chapter, parts in chapters.items()}
        for case, chapters in inventory['chapterMeshBindings'].items()
    }
    freeze_playback(repo, assembled, standalone, destination, dict(visits=rows, chapterMeshBindings=chapter_bindings))


def standalone_files(routes, decision):
    namespaces = set(decision['standaloneReleaseFilesSha256'])
    fingerprint = sha256(json.dumps(routes, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if fingerprint != decision['standaloneRoutesSha256']:
        raise ValueError('Standalone additions differ from the approved route index.')
    files = {}
    for url, claim in routes.items():
        name = url.removeprefix(PREFIX)
        if not url.startswith(PREFIX) or name.split('/')[0] not in namespaces:
            raise ValueError(f'Standalone addition outside its approved namespace: {url}')
        if not name.endswith('/'):
            files[relative_path(name)] = claim
    for url, claim in routes.items():
        if url.endswith('/') and files.get(url.removeprefix(PREFIX) + 'index.html') != claim:
            raise ValueError(f'Standalone directory does not match its index: {url}')
    return files


def archive_standalone(repo, standalone, staged, decision, routes):
    document = read(repo_file(repo, relative_path(decision)))
    with ZipFile(staged / STANDALONE_ARCHIVE, 'x') as archive:
        for name, claim in sorted(standalone_files(routes, document).items()):
            raw = verify_bytes(repo_file(standalone, name).read_bytes(), dict(path=name, **claim))
            member(archive, name, raw)


def restore_standalone(standalone, routes, archive, declarations, decision):
    files = standalone_files(declarations, decision)
    if set(archive.namelist()) != files.keys() or len(archive.namelist()) != len(files):
        raise ValueError('Standalone archive member set differs from its approved route index.')
    if routes.keys() & declarations.keys():
        raise ValueError('Standalone additions overlap the existing player.')
    for name, claim in files.items():
        if archive.getinfo(name).file_size != claim['bytes']:
            raise ValueError(f'Standalone archive member size differs: {name}')
        raw = verify_bytes(archive.read(name), dict(path=name, **claim))
        target = standalone / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
        routes[PREFIX + name] = claim


def freeze_playback(repo, assembled, standalone, destination, metadata, *, decision=None, historical_package=None):
    if destination.exists() or destination.is_symlink():
        raise ValueError('Choose a fresh worked-exam package directory.')
    existing = {}
    for path in sorted(standalone.rglob('*')):
        relative = path.relative_to(standalone)
        if relative.parts[0] != 'worked' and path.is_file():
            existing[identity(path)['sha256']] = relative.as_posix()
    package = historical_package if historical_package is not None else repo / PACKAGE
    historical = (wave_5b_replay_receipt(repo, package, required=historical_package is not None)
                  if decision is None else None)
    if decision is not None and historical_package is not None:
        raise ValueError('Legacy replay requires the exact Wave 5B package.')
    if historical is None:
        registry = AssetRegistry.load(repo, include_legacy_adapters=False)
        native = {exp.sha256: exp.path for _, _, exp in registry.iter_exports() if exp.format == 'mesh'}
    else:
        # Later AssetKit exports must not change the archive layout of the old seal.
        catalog_path = repo_file(package, 'catalog.json')
        verify_bytes(catalog_path.read_bytes(), dict(path='catalog.json', **historical['catalog']))
        native = {digest: row['native'] for digest, row in read(catalog_path)['objects'].items()
                  if 'native' in row}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary, ExitStack() as stack:
        staged = Path(temporary) / 'pkg'
        staged.mkdir()
        archives = {name: stack.enter_context(ZipFile(staged / name, 'x')) for name in ARCHIVES}
        objects = {}
        for path in sorted(assembled.rglob('*')):
            if not path.is_file():
                continue
            relative = relative_path(path.relative_to(assembled).as_posix())
            if relative.split('/')[0] in EXCLUDED:
                continue
            raw = repo_file(assembled, relative).read_bytes()
            digest = sha256(raw).hexdigest()
            if digest not in objects:
                if digest in existing:
                    backing = {'standalone': existing[digest]}
                elif digest in native:
                    backing = {'native': native[digest]}
                else:
                    archive = ARCHIVES[1] if relative.startswith('tours/aaa/assets/') else ARCHIVES[0]
                    member(archives[archive], relative, raw)
                    backing = {'archive': archive, 'entry': relative}
                objects[digest] = dict(bytes=len(raw), paths=[], **backing)
            cast(list[str], objects[digest]['paths']).append(relative)
        stack.close()
        catalog = {'visits': metadata['visits'], 'objects': objects, **metadata}
        archive_names = ARCHIVES
        if 'standaloneRoutes' in metadata:
            if decision is None:
                raise ValueError('Standalone additions require an explicit closeout decision.')
            archive_standalone(repo, standalone, staged, decision, metadata['standaloneRoutes'])
            write_catalog(staged, catalog)
            archive_names = (*ARCHIVES, STANDALONE_ARCHIVE)
        else:
            (staged / 'catalog.json').write_bytes(encoded(catalog))
        receipt = dict(
            version=1, inputs=inputs(repo, decision=decision, package=historical_package),
            catalog=identity(staged / 'catalog.json'),
            archives={name: identity(staged / name) for name in archive_names},
        )
        if decision is not None:
            receipt['closeoutDecision'] = decision
        (staged / 'receipt.json').write_bytes(encoded(receipt))
        staged.rename(destination)


def prepare_worked(repo, standalone, route_index, visit_catalog, *, package=None):
    package = package if package is not None else repo / PACKAGE
    receipt = read(package / 'receipt.json')
    decision = receipt.get('closeoutDecision')
    if receipt['version'] != 1 or receipt['inputs'] != inputs(repo, decision=decision, package=package):
        raise ValueError('Worked-exam inputs changed. Rebuild and freeze the portable exams.')
    catalog = load_catalog(package, receipt)
    archive_names = set(ARCHIVES)
    if 'standaloneRoutes' in catalog:
        if decision is None:
            raise ValueError('Standalone additions require an explicit closeout decision.')
        archive_names.add(STANDALONE_ARCHIVE)
    if receipt['archives'].keys() != archive_names:
        raise ValueError('Worked archive set differs from its catalog scope.')
    routes = read(route_index)
    archives = {}
    try:
        for name, claim in receipt['archives'].items():
            if 'registeredAcquisitions' in catalog and not (package / name).is_file():
                raise ValueError(f'Missing canonical Worked pack {name}. Rebuild with gallery-worked/README.md.')
            path = verified_playback_pack(package, name, claim, (WORKED_COLLECTION,))
            archives[name] = ZipFile(path)
        if STANDALONE_ARCHIVE in archives:
            document = read(repo_file(repo, relative_path(decision)))
            with archives.pop(STANDALONE_ARCHIVE) as archive:
                restore_standalone(standalone, routes, archive, catalog['standaloneRoutes'], document)
        remaining = {name: set(archive.namelist()) for name, archive in archives.items()}
        if any(len(remaining[name]) != len(archive.namelist()) for name, archive in archives.items()):
            raise ValueError('Duplicate worked archive member.')
        for digest, item in catalog['objects'].items():
            claim = dict(sha256=digest, bytes=item['bytes'], path=digest)
            if 'standalone' in item:
                origin = repo_file(standalone, relative_path(item['standalone']))
                raw = origin.read_bytes()
            elif 'native' in item:
                origin = None
                raw = repo_file(repo, relative_path(item['native'])).read_bytes()
            else:
                origin = None
                archive, entry = item['archive'], relative_path(item['entry'])
                remaining[archive].remove(entry)
                if archives[archive].getinfo(entry).file_size != item['bytes']:
                    raise ValueError(f'Worked archive member size differs: {entry}')
                raw = archives[archive].read(entry)
            verify_bytes(raw, claim)
            for name in item['paths']:
                relative = 'worked/' + relative_path(name)
                url = PREFIX + relative
                if url in routes:
                    raise ValueError(f'Duplicate worked-exam route: {url}')
                target = standalone / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                if origin is None:
                    target.write_bytes(raw)
                    origin = target
                else:
                    os.link(origin, target)
                routes[url] = dict(sha256=digest, bytes=item['bytes'], mediaType=media_type(name),
                                   name=target.name, immutable=name.startswith('pathology/meshes/'), inline=True)
        if any(remaining.values()):
            raise ValueError('Worked archive contains undeclared files.')
        verify_worked_files(catalog, {
            url.removeprefix(PREFIX): claim for url, claim in routes.items()
            if url.startswith(PREFIX + 'worked/') and not url.endswith('/')
        })
        for visit in catalog['visits']:
            if PREFIX + 'worked/' + relative_path(visit['route']) not in routes:
                raise ValueError(f"Worked-exam route missing from delivery: {visit['id']}")
    finally:
        for archive in archives.values():
            archive.close()
    route_index.write_bytes(encoded(routes))
    visit_catalog.write_bytes(encoded(catalog['visits']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assembled', type=Path, help='Study assembled with --gallery-worked')
    parser.add_argument('standalone', type=Path, help='Verified Gallery standalone player tree')
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    freeze(Path(__file__).resolve().parents[3], args.assembled, args.standalone, args.destination)
