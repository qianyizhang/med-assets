"""Retain a verified standalone sweep delivery and assemble its portable Gallery player."""

import argparse
import json
import re
import shutil
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from med_assets.artifacts import repo_file, unique_keys, verify_bytes, verify_payload
from med_assets.ultrasound_publication import GALLERY_MEDIA_LICENSES
from ultrasound_library import worked_library

from assetkit.delivery import DeliveryGraph
from assetkit.registry import AssetRegistry, RecordExportRef

STUDY = 'experiments/ultrasound-sweep'
PACKAGE = 'gallery-discovery'
DISCOVERY_COLLECTIONS = tuple(f'ultrasound-gallery-discovery-{part:02d}' for part in range(1, 6))
PLAYER = ('index.html', 'study.css', 'study.js', 'study-picker.js', 'scene.js', 'probe-steering.js')
PROBE_FILES = ('geometry.json', 'housing.mesh', 'lens.mesh', 'relief.mesh')
NOTICES = (
    'body/anatomy-workshop-r1/docs/licenses/NOTICE.md',
    'body/anatomy-workshop-r1/docs/licenses/TotalSegmentator-v2.0.1-LICENSE.txt',
    'body/anatomy-workshop-r1/docs/licenses/CC-BY-4.0.txt',
    'models/skin/exports/bp3d-envelope-r01/ATTRIBUTION.md',
    'models/breasts_hra/exports/source-candidate-02/ATTRIBUTION.md',
    'models/lymph_node/ATTRIBUTION.md',
    'models/placenta/ATTRIBUTION.md',
    'experiments/ultrasound-sweep/cardiac/CC-BY-SA-3.0.txt',
)


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n').encode()


def script_data(path, variable):
    prefix = f'const {variable} = '
    raw = path.read_text().strip()
    if not raw.startswith(prefix) or not raw.endswith(';'):
        raise ValueError(f'Unexpected assembled data declaration: {path}')
    return json.loads(raw[len(prefix):-1], object_pairs_hook=unique_keys)


def identity(path):
    raw = path.read_bytes()
    return {'sha256': sha256(raw).hexdigest(), 'bytes': len(raw)}


def verified_playback_pack(package, name, claim, collections):
    path = repo_file(package, name, exists=False)
    if not path.exists():
        commands = '\n'.join(
            f'uv run python transport/tools/restore_collection.py {collection}'
            for collection in collections
        )
        raise ValueError(f'Missing Gallery playback pack {name}. Run from the repository root:\n{commands}')
    return verify_payload(path, dict(path=name, **claim))


def inputs(study):
    paths = [*study.glob('*-track*.json'), study / 'pregnancy-stages.json',
             *study.glob('research/*.json'), study / 'carotid-survey/sources.json']
    return {p.relative_to(study).as_posix(): identity(p)['sha256'] for p in sorted(paths)}


def member(archive, name, data):
    info = ZipInfo(name)
    info.compress_type = ZIP_DEFLATED
    archive.writestr(info, data)


def media_names(tour, count):
    for frame in range(count):
        for kind in ('scan', 'section'):
            yield f'media/{kind}-{frame:02}.webp'
            if tour.get('compressionMm'):
                yield f'media/press-{kind}-{frame:02}.webp'
    for stop in tour['keyframes']:
        if stop.get('detail'):
            for kind in ('scan', 'section'):
                yield f'media/detail-{kind}-{stop["frame"]:02}.webp'


def freeze(repo, assembled, destination):
    if destination.exists() or destination.is_symlink():
        raise ValueError('Choose a fresh discovery package directory.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / 'package'
        stage.mkdir()
        freeze_into(repo, assembled, stage)
        stage.rename(destination)


def refresh_retained_geometry(repo, study, tours, inventory):
    package = study / PACKAGE
    catalog_path = repo_file(package, 'catalog.json', exists=False)
    if not catalog_path.is_file() and not (package / 'receipt.json').exists():
        return {}, {}
    receipt = read(repo_file(package, 'receipt.json'))
    verify_bytes(catalog_path.read_bytes(), dict(path='catalog.json', **receipt['catalog']))
    catalog = read(catalog_path)
    sweep_ids = {tour['id'] for tour in tours}
    current = {digest for slug in sweep_ids for digest in inventory['sweepHashes'][slug].values()}
    registry = AssetRegistry.load(repo, include_legacy_adapters=False)
    native = [exp for _, _, exp in registry.iter_exports() if exp.format == 'mesh']
    backing = retained_worked_geometry(
        repo, catalog, receipt['packs'], current, native=native, refreshing=True,
    )
    retained = {digest: claim for digest, claim in backing.items() if claim[0] is not None}
    if missing := {owner for owner, _ in retained.values()} - sweep_ids:
        raise ValueError(f'Missing owning sweeps for retained discovery geometry: {sorted(missing)}')
    return retained, receipt['packs']


def freeze_into(repo, assembled, destination):
    """Snapshot generated playback data. Player code and governed files keep their owners."""
    study = repo / STUDY
    tours = script_data(assembled / 'abdomen-tours.js', 'abdomenTours')
    refs = script_data(assembled / 'references.js', 'abdomenReferences')
    inventory = read(assembled / 'development/asset-inventory.json')
    retained, previous_packs = refresh_retained_geometry(repo, study, tours, inventory)
    registry = AssetRegistry.load(repo, include_legacy_adapters=False)
    native = {exp.sha256: exp.path for _, _, exp in registry.iter_exports() if exp.format == 'mesh'}
    packs, context = {}, set()
    for tour in tours:
        slug = tour['id']
        if not re.fullmatch('[a-z0-9-]+', slug) or slug in packs:
            raise ValueError(f'Invalid sweep ID: {slug}')
        root = assembled if slug == 'gallbladder' else assembled / 'sweeps' / slug
        poses = script_data(root / 'sweep.js', 'sweep')
        if len(poses) != 49:
            raise ValueError(f'Unexpected pose count: {slug}')
        hashes = inventory['sweepHashes'][slug]
        with ZipFile(destination / f'{slug}.zip', 'x') as archive:
            member(archive, 'poses.json', encoded(poses))
            if slug == 'gallbladder':
                for name in PROBE_FILES:
                    member(archive, 'scenes/' + name, repo_file(root, 'scenes/' + name).read_bytes())
            for name in media_names(tour, len(poses)):
                member(archive, name, repo_file(root, name).read_bytes())
            for slot, digest in hashes.items():
                source = tour.get('meshPaths', {}).get(slot) or str((root / 'scenes' / f'{slot}.mesh').relative_to(assembled))
                raw = repo_file(assembled, source).read_bytes()
                if sha256(raw).hexdigest() != digest:
                    raise ValueError(f'Assembled mesh differs from inventory: {slug}/{slot}')
                if digest not in native and digest not in context:
                    member(archive, f'geometry/{digest}.mesh', raw)
                    context.add(digest)
            retained_here = [(digest, size) for digest, (owner, size) in retained.items() if owner == slug]
            if retained_here:
                package = study / PACKAGE
                path = verified_playback_pack(package, f'{slug}.zip', previous_packs[slug], DISCOVERY_COLLECTIONS)
                with ZipFile(path) as previous:
                    for digest, size in retained_here:
                        name, raw = retained_geometry_member(previous, slug, digest, size)
                        member(archive, name, raw)
        if retained_here:
            # A former slot can move in ZIP order while every delivered member stays identical.
            fresh = destination / f'{slug}.zip'
            with ZipFile(path) as previous, ZipFile(fresh) as rebuilt:
                names = set(previous.namelist())
                unchanged = (len(names) == len(previous.infolist()) == len(rebuilt.infolist())
                             and names == set(rebuilt.namelist())
                             and all(previous.read(name) == rebuilt.read(name) for name in names))
            if unchanged:
                shutil.copyfile(path, fresh)
        packs[slug] = identity(destination / f'{slug}.zip')
        tour['meshPaths'] = {slot: f'geometry/{digest}.mesh' for slot, digest in hashes.items()}
        tour['meshSha256'] = hashes
        tour.pop('workedSceneMeshes', None)
        tour.pop('combinedExam', None)
    # The two original gallbladder derivatives were generated with the sweep. Other
    # distributable comparison plates already have tracked, hydrated source files.
    for key, ref in refs.items():
        path = ref.pop('path')
        if ref['license'] not in GALLERY_MEDIA_LICENSES:
            ref['disposition'] = 'Source only · ' + ref['license']
            continue
        source = repo_file(assembled, path)
        claim = identity(source)
        if ref.get('sha256', claim['sha256']) != claim['sha256']:
            raise ValueError(f'Acquired comparison changed: {key}')
        if key == 'gallbladder-12':
            target = destination / 'gallbladder-long.webp'
            shutil.copyfile(source, target)
            relative = f'{PACKAGE}/{target.name}'
        else:
            relative = path if path.startswith('carotid-survey/') else 'research/acquired/' + Path(path).name
        verify_bytes(repo_file(study, relative).read_bytes() if key != 'gallbladder-12' else source.read_bytes(),
                     {**claim, 'path': relative})
        ref.update(path=f'references/{key}.webp', ownerPath=relative, **claim)
    held = [{k: row[k] for k in ('id', 'title', 'url')} for row in inventory['teachingTours']]
    catalog = dict(tours=tours, references=refs, heldTours=held)
    if retained:
        catalog['retainedGeometry'] = {digest: owner for digest, (owner, _) in retained.items()}
    (destination / 'catalog.json').write_bytes(encoded(catalog))
    (destination / 'receipt.json').write_text(json.dumps(dict(inputs=inputs(study), packs=packs,
        catalog=identity(destination / 'catalog.json')), indent=2) + '\n')


def native_library_entry(repo, asset, revision, export):
    owner = read(repo_file(repo, asset.source_manifest))
    rev = next(row for row in owner['revisions'] if row['revisionId'] == revision)
    sources = [row for row in owner['sources'] if row['sourceId'] in rev['sourceIds']]
    return dict(asset=asset.id, title=asset.title, revision=revision, port=export.id, path=export.path,
                sha256=export.sha256, bytes=export.bytes, sources=sources, status=rev['status'])


def discovery_metadata(repo):
    study = repo / STUDY
    package = study / PACKAGE
    receipt = read(package / 'receipt.json')
    verify_bytes((package / 'catalog.json').read_bytes(), dict(path='catalog.json', **receipt['catalog']))
    catalog = read(package / 'catalog.json')
    if inputs(study) != receipt['inputs']:
        raise ValueError('Sweep or reference declarations changed. Refresh the Gallery discovery package.')
    registry = AssetRegistry.load(repo, include_legacy_adapters=False)
    graph = DeliveryGraph.load(repo, include_legacy_adapters=False, registry=registry)
    consumers = {c.id.rsplit(':', 1)[-1]: c for c in graph.consumers if c.kind == 'ultrasound-sweep'}
    tours, refs = catalog['tours'], catalog['references']
    if set(consumers) != set(receipt['packs']) or len(tours) != len(consumers) or {t['id'] for t in tours} != set(consumers):
        raise ValueError('Gallery sweep coverage differs from the native catalog.')
    assets, links = {}, []
    for tour in tours:
        slug = tour['id']
        pins = {pin.requirement_id.removeprefix('part:'): (pin.asset_id, pin.revision_id, pin.export_id)
                for pin in consumers[slug].pins}
        if pins != {k: (v['asset'], v['revision'], v['export']) for k, v in tour['sceneAssets'].items()}:
            raise ValueError(f'Stale native sweep bindings: {slug}')
        uses = []
        for slot, (aid, rid, eid) in pins.items():
            asset, _, export = registry.resolve_export(aid, rid, eid)
            if export.sha256 != tour['meshSha256'][slot]:
                raise ValueError(f'Assembled slot differs from its exact export: {slug}/{slot}')
            key = f'{aid}@{rid}:{eid}'
            uses.append(key)
            if key in assets:
                continue
            assets[key] = native_library_entry(repo, asset, rid, export)
        stops = [dict(id=f'frame-{k["frame"]}', frame=k['frame'], label=k['label'], reference=k['referenceId'])
                 for k in tour['keyframes']]
        group = tour.get('bodyRegion', 'Abdomen')
        if tour.get('pregnancyStage'):
            group += ' · ' + tour['pregnancyStage']['age']
        links.append(dict(id=slug, title=tour['title'], group=group, stops=stops, exports=uses,
                          note=tour['sourceNote'], landmarks=tour['landmarks']))
    admission = read(repo / 'sites/anatomy-gallery/library-admission.json')['paths']
    families = {row['ref']['asset']: row['readers'][0]['family'] for row in admission.values() if row.get('ref')}
    active = {digest for tour in tours for digest in tour['meshSha256'].values()}
    already_archived = catalog.get('retainedGeometry', {})
    worked_readers = worked_geometry_readers(repo)
    # Prior Library revisions stay discoverable while an exact Worked alias retains them.
    for path, row in admission.items():
        digest = row['sha256']
        if not row.get('ref') or digest in active or digest in already_archived or digest not in worked_readers:
            continue
        ref = RecordExportRef.model_validate(row['ref'])
        asset, _, export = registry.require_record_export(ref)
        if export.format != 'mesh' or (export.path, export.sha256, export.bytes) != (path, digest, worked_readers[digest]):
            raise ValueError(f'Retained native Library revision differs from its Worked reader: {path}')
        key = f'{ref.asset}@{ref.revision}:{ref.export}'
        assets[key] = native_library_entry(repo, asset, ref.revision, export) | {'group': 'Ultrasound'}
    declarations = read(repo / 'sites/anatomy-gallery/app/src/content/gallery/library-packages.json')
    worked = worked_library(repo, registry, study, declarations['workedAnatomy'])
    return dict(tours=links, assets=assets, workedAssets=worked, references=refs, heldTours=catalog['heldTours'], families=families)


def previous_geometry_owner(package, tours, packs, digest, size):
    """Locate the one verified prior sweep pack that supplied a former active slot."""
    name = f'geometry/{digest}.mesh'
    owners = []
    for tour in tours:
        if digest not in tour['meshSha256'].values():
            continue
        slug = tour['id']
        if slug not in packs:
            raise ValueError(f'Missing prior sweep pack claim for {slug}')
        path = verified_playback_pack(package, f'{slug}.zip', packs[slug], DISCOVERY_COLLECTIONS)
        with ZipFile(path) as archive:
            if name in archive.namelist():
                retained_geometry_member(archive, slug, digest, size)
                owners.append(slug)
    if len(owners) != 1:
        raise ValueError(f'Expected one prior owning sweep pack for {digest}, found {owners}')
    return owners[0]


def native_geometry_bytes(repo, export):
    return verify_bytes(
        repo_file(repo, export.path).read_bytes(),
        dict(path=export.path, sha256=export.sha256, bytes=export.bytes),
    )


def worked_geometry_readers(repo):
    package = repo / STUDY / 'gallery-worked'
    if not (package / 'catalog.json').exists() and not (package / 'receipt.json').exists():
        return {}
    receipt = read(repo_file(package, 'receipt.json'))
    catalog_path = repo_file(package, 'catalog.json')
    verify_bytes(catalog_path.read_bytes(), dict(path='catalog.json', **receipt['catalog']))
    return {
        digest: item['bytes'] for digest, item in read(catalog_path)['objects'].items()
        if item.get('standalone') == f'geometry/{digest}.mesh' and item.get('paths')
    }


def retained_worked_geometry(repo, catalog, packs, current_digests, *, native=(), refreshing=False):
    """Resolve missing exact Worked readers from archived or native geometry."""
    retained = catalog.get('retainedGeometry', {})
    if not isinstance(retained, dict):
        raise ValueError('Invalid retained discovery geometry declaration.')
    readers = worked_geometry_readers(repo)
    members = {}
    for digest, owner in retained.items():
        if (not re.fullmatch('[a-f0-9]{64}', digest) or not isinstance(owner, str)
                or owner not in packs):
            raise ValueError(f'Invalid retained discovery geometry owner: {digest}')
        if digest in current_digests or digest not in readers:
            if refreshing:
                continue
            raise ValueError(f'Retained discovery geometry already active or missing exact worked reader: {digest}')
        members[digest] = (owner, readers[digest])
    missing = readers.keys() - current_digests - members.keys()
    for digest in sorted(missing):
        exports = [export for export in native if export.sha256 == digest]
        if not exports:
            continue
        if len({(export.path, export.bytes) for export in exports}) != 1:
            raise ValueError(f'Conflicting native geometry backing for Worked reader: {digest}')
        export = exports[0]
        if export.bytes != readers[digest]:
            raise ValueError(f'Native geometry size differs for Worked reader: {digest}')
        native_geometry_bytes(repo, export)
        members[digest] = (None, readers[digest])
    missing -= members.keys()
    if missing and not refreshing:
        raise ValueError(f'Missing retained discovery geometry for worked readers: {sorted(missing)}')
    for digest in sorted(missing):
        owner = previous_geometry_owner(repo / STUDY / PACKAGE, catalog['tours'], packs, digest, readers[digest])
        members[digest] = (owner, readers[digest])
    return members


def retained_geometry_member(archive, slug, digest, size):
    name = f'geometry/{digest}.mesh'
    if archive.namelist().count(name) > 1:
        raise ValueError(f'Duplicate retained discovery geometry in {slug}: {digest}')
    try:
        raw = archive.read(name)
    except KeyError as error:
        raise ValueError(f'Retained discovery geometry missing from {slug}: {digest}') from error
    return name, verify_bytes(raw, dict(path=name, sha256=digest, bytes=size))


def prepare_discovery(repo, viewer, public, route_index):
    study = repo / STUDY
    package = study / PACKAGE
    receipt = read(package / 'receipt.json')
    catalog_path = repo_file(package, 'catalog.json')
    verify_bytes(catalog_path.read_bytes(), dict(path='catalog.json', **receipt['catalog']))
    catalog = read(catalog_path)
    tours, refs = catalog['tours'], catalog['references']
    registry = AssetRegistry.load(repo, include_legacy_adapters=False)
    public.mkdir(parents=True)
    (public / 'geometry').mkdir()
    (public / 'credits.txt').write_text('\n\n'.join(
        name + '\n\n' + repo_file(repo, name).read_text() for name in NOTICES))
    for name in PLAYER:
        shutil.copyfile(study / name, public / name)
    for item in read(repo / 'sites/anatomy-gallery/viewer.lock.json')['resources']:
        name = item['path']
        if name.startswith('vendor/examples/'):
            continue
        target = public / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(verify_bytes(repo_file(viewer, name).read_bytes(), item))
    native_exports = [exp for _, _, exp in registry.iter_exports() if exp.format == 'mesh']
    native = {exp.sha256: exp for exp in native_exports}
    mesh_uses = {}
    for tour in tours:
        for digest in tour['meshSha256'].values():
            mesh_uses.setdefault(digest, set()).add(tour['id'])
    sweep_packs = receipt['packs'].keys() & {tour['id'] for tour in tours}
    retained = retained_worked_geometry(repo, catalog, sweep_packs, mesh_uses, native=native_exports)
    for digest, (owner, _) in retained.items():
        if owner is None:
            (public / 'geometry' / f'{digest}.mesh').write_bytes(
                native_geometry_bytes(repo, native[digest]),
            )
    used_meshes = set()
    for tour in tours:
        slug = tour['id']
        if not re.fullmatch('[a-z0-9-]+', slug):
            raise ValueError(f'Invalid sweep ID: {slug}')
        root = public if slug == 'gallbladder' else public / 'sweeps' / slug
        root.mkdir(parents=True, exist_ok=True)
        path = verified_playback_pack(package, f'{slug}.zip', receipt['packs'][slug], DISCOVERY_COLLECTIONS)
        with ZipFile(path) as archive:
            if slug == 'gallbladder':
                (public / 'scenes').mkdir()
                for name in PROBE_FILES:
                    (public / 'scenes' / name).write_bytes(archive.read('scenes/' + name))
            poses = json.loads(archive.read('poses.json'))
            (root / 'sweep.js').write_bytes(b'const sweep = ' + encoded(poses).rstrip() + b';\n')
            (root / 'media').mkdir()
            for name in media_names(tour, len(poses)):
                (root / name).write_bytes(archive.read(name))
            for digest, (owner, size) in retained.items():
                if owner == slug:
                    name, raw = retained_geometry_member(archive, slug, digest, size)
                    (public / name).write_bytes(raw)
            for digest in tour['meshSha256'].values():
                if not re.fullmatch('[a-f0-9]{64}', digest):
                    raise ValueError(f'Invalid mesh identity: {slug}/{digest}')
                if digest in used_meshes:
                    continue
                used_meshes.add(digest)
                if digest in native:
                    raw = native_geometry_bytes(repo, native[digest])
                else:
                    raw = archive.read(f'geometry/{digest}.mesh')
                if sha256(raw).hexdigest() != digest:
                    raise ValueError(f'Geometry identity mismatch: {slug}/{digest}')
                (public / 'geometry' / f'{digest}.mesh').write_bytes(raw)
    (public / 'references').mkdir()
    for ref in refs.values():
        if 'ownerPath' in ref:
            raw = verify_bytes(repo_file(study, ref['ownerPath']).read_bytes(), ref)
            repo_file(public, ref['path'], exists=False).write_bytes(raw)
    for name, variable, rows in [('abdomen-tours.js', 'abdomenTours', tours), ('references.js', 'abdomenReferences', refs)]:
        (public / name).write_bytes(f'const {variable} = '.encode() + encoded(rows).rstrip() + b';\n')

    types = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css',
             '.webp': 'image/webp', '.mesh': 'application/octet-stream', '.json': 'application/json',
             '.txt': 'text/plain', '': 'text/plain'}
    routes = {}
    for file in sorted(p for p in public.rglob('*') if p.is_file()):
        url = '/ultrasound-player/' + file.relative_to(public).as_posix()
        geometry = file.parent == public / 'geometry'
        row = dict(**identity(file), mediaType=types[file.suffix], name=file.name,
                   immutable=geometry, inline=True)
        if geometry:
            if file.stem in retained:
                owner = retained[file.stem][0]
                row['packOwner'] = 'independent' if owner is None else f'player/sweeps/{owner}'
            else:
                owners = mesh_uses[file.stem]
                row['packOwner'] = ('independent' if file.stem in native else
                                    f'player/sweeps/{next(iter(owners))}' if len(owners) == 1
                                    else 'player/shared-geometry')
        elif file.parent == public / 'scenes':
            row['packOwner'] = 'player/shared-geometry'
        elif file == public / 'sweep.js':
            row['packOwner'] = 'player/sweeps/gallbladder'
        routes[url] = row
    route_index.write_bytes(encoded(routes))


def prepare_fetal_exterior_control(repo, public, route_index):
    """Extend the standalone renderer after the frozen Worked aliases are bound."""
    renderer = public / 'scene.js'
    source = renderer.read_text()
    edits = (
        ('    sector.scale.z = (imagingDepth - pressed) / dimensions.sectorDepthMm;\n',
         '    sector.scale.z = (imagingDepth - pressed) / dimensions.sectorDepthMm;\n'
         '    cavityBoundary?.update();\n'),
        ('  setFrame(0);\n  return {',
         '  const detachFetalExteriorControl = mountFetalExteriorControl(canvas, config,\n'
         '    internal.children.find((mesh) => mesh.isMesh && mesh.geometry === meshes.fetus), view.invalidate);\n'
         '  const cavityBoundary = mountCavityBoundaryControl(canvas, config, meshes.amniotic_cavity,\n'
         '    sector, internal, view.invalidate);\n'
         '  setFrame(0);\n'
         '  return {'),
        ('    dispose() {\n      view.dispose();',
         '    dispose() {\n      detachFetalExteriorControl?.();\n'
         '      cavityBoundary?.dispose();\n      view.dispose();'),
    )
    for original, replacement in edits:
        if source.count(original) != 1:
            raise ValueError('Standalone visibility controls no longer match the sweep renderer.')
        source = source.replace(original, replacement, 1)
    controls = [repo_file(repo / STUDY / PACKAGE, name).read_text()
                for name in ('fetal-exterior-control.js', 'cavity-boundary-control.js')]
    # Worked uses a hard link to the verified renderer. Replace only the standalone path.
    standalone = renderer.with_name('scene.standalone.js')
    standalone.write_text('\n'.join([source, *controls]))
    standalone.replace(renderer)
    routes = read(route_index)
    routes['/ultrasound-player/scene.js'].update(identity(renderer))
    route_index.write_bytes(encoded(routes))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Freeze the standalone portion of a verified assembled study into a fresh directory.')
    parser.add_argument('assembled', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    freeze(Path(__file__).resolve().parents[3], args.assembled, args.destination)
