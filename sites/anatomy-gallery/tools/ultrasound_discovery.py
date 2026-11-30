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
from assetkit.registry import AssetRegistry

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


def freeze_into(repo, assembled, destination):
    """Snapshot generated playback data. Player code and governed files keep their owners."""
    study = repo / STUDY
    tours = script_data(assembled / 'abdomen-tours.js', 'abdomenTours')
    refs = script_data(assembled / 'references.js', 'abdomenReferences')
    inventory = read(assembled / 'development/asset-inventory.json')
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
    (destination / 'catalog.json').write_bytes(encoded(dict(tours=tours, references=refs, heldTours=held)))
    (destination / 'receipt.json').write_text(json.dumps(dict(inputs=inputs(study), packs=packs,
        catalog=identity(destination / 'catalog.json')), indent=2) + '\n')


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
            owner = read(repo_file(repo, asset.source_manifest))
            revision = next(r for r in owner['revisions'] if r['revisionId'] == rid)
            sources = [s for s in owner['sources'] if s['sourceId'] in revision['sourceIds']]
            assets[key] = dict(asset=aid, title=asset.title, revision=rid, port=eid, path=export.path,
                sha256=export.sha256, bytes=export.bytes, sources=sources, status=revision['status'])
        stops = [dict(id=f'frame-{k["frame"]}', frame=k['frame'], label=k['label'], reference=k['referenceId'])
                 for k in tour['keyframes']]
        group = tour.get('bodyRegion', 'Abdomen')
        if tour.get('pregnancyStage'):
            group += ' · ' + tour['pregnancyStage']['age']
        links.append(dict(id=slug, title=tour['title'], group=group, stops=stops, exports=uses,
                          note=tour['sourceNote'], landmarks=tour['landmarks']))
    families = {row['ref']['asset']: row['readers'][0]['family'] for row in
                read(repo / 'sites/anatomy-gallery/library-admission.json')['paths'].values() if row.get('ref')}
    declarations = read(repo / 'sites/anatomy-gallery/app/src/content/gallery/library-packages.json')
    worked = worked_library(repo, registry, study, declarations['workedAnatomy'])
    return dict(tours=links, assets=assets, workedAssets=worked, references=refs, heldTours=catalog['heldTours'], families=families)


def prepare_discovery(repo, viewer, public, route_index):
    study = repo / STUDY
    package = study / PACKAGE
    receipt = read(package / 'receipt.json')
    catalog = read(package / 'catalog.json')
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
    native = {exp.sha256: exp for _, _, exp in registry.iter_exports() if exp.format == 'mesh'}
    mesh_uses = {}
    for tour in tours:
        for digest in tour['meshSha256'].values():
            mesh_uses.setdefault(digest, set()).add(tour['id'])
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
            for digest in tour['meshSha256'].values():
                if not re.fullmatch('[a-f0-9]{64}', digest):
                    raise ValueError(f'Invalid mesh identity: {slug}/{digest}')
                if digest in used_meshes:
                    continue
                used_meshes.add(digest)
                if digest in native:
                    exp = native[digest]
                    raw = verify_bytes(repo_file(repo, exp.path).read_bytes(), dict(path=exp.path, sha256=digest, bytes=exp.bytes))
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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Freeze the standalone portion of a verified assembled study into a fresh directory.')
    parser.add_argument('assembled', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    freeze(Path(__file__).resolve().parents[3], args.assembled, args.destination)
