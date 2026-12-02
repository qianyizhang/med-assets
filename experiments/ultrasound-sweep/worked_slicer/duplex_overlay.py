"""Add independently pinned bilateral duplex playback beside the accepted AAA overlay."""

import argparse
import json
import mimetypes
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from assetkit.blobs import read_verified
from assetkit.registry import AssetRegistry, RecordExportRef
from med_assets.artifacts import repo_file
from med_assets.copy_tree import copy_tree
from survey_delivery import SOURCE, acquisition_recipe_sha256

from .overlay import PREFIX, REPO, encoded, replace_once, verify_tree
from .portable import PLAYER
from .verify_wave5c import candidate, fingerprint, read

NAMESPACE = PREFIX + 'wave5c/'
EXAM = NAMESPACE + 'carotid-survey/'
GEOMETRY = 'carotid-survey/data/protocol-geometry.json'
MEASURED_MESHES = {
    f'carotid-survey/data/scenes/{side}-stitched.mesh'
    for side in ('left', 'right')
}
CHECKS = {'survey', 'volume', 'spectral', 'browser', 'volume-browser', 'served-bytes', 'station-timing'}


def load_stage(directory, index_path, index_sha256):
    if fingerprint(index_path) != index_sha256:
        raise ValueError('Duplex stage index differs from its independently pinned identity')
    index = read(index_path)
    if set(index) != {path.relative_to(directory).as_posix() for path in directory.rglob('*') if path.is_file()}:
        raise ValueError('Duplex stage file membership differs from the verified stage')
    files = {}
    for relative, digest in index.items():
        body = repo_file(directory, relative).read_bytes()
        if sha256(body).hexdigest() != digest:
            raise ValueError(f'Duplex stage bytes changed: {relative}')
        files[relative] = body
    return files


def resolve_meshes(files, binding_paths):
    refs = {}
    for path in binding_paths:
        inputs = read(path)
        if inputs.keys() & refs.keys():
            raise ValueError('A duplex mesh route has multiple AssetKit bindings')
        refs.update({name: RecordExportRef.model_validate(ref) for name, ref in inputs.items()})
    if refs.keys() != {name for name in files if name.endswith('.mesh')} - MEASURED_MESHES:
        raise ValueError('Every source-anatomy mesh needs exactly one AssetKit binding')
    registry = AssetRegistry.load_records(REPO, sorted({ref.record for ref in refs.values()}))
    claims = {}
    for route, ref in sorted(refs.items()):
        _, revision, port = registry.require_record_export(ref)
        frame = port.frame or revision.frame
        if (frame is None or frame.convention != 'authored-sweep' or frame.case != 'z-anatomy-duplex'
                or frame.sweep != 'carotid-survey' or frame.millimetres_per_unit != 1.0):
            raise ValueError(f'Duplex source mesh is outside the native atlas frame: {route}')
        if files[route] != read_verified(REPO, port.path, port.sha256, port.bytes):
            raise ValueError(f'Duplex source mesh differs from AssetKit: {route}')
        claims[NAMESPACE + route] = dict(ref=ref.model_dump(), sha256=port.sha256, bytes=port.bytes)
    return claims


def link_to_worked_player(files):
    index = 'carotid-survey/index.html'
    for old, new in (
        (b'../tours/index.html', b'../../worked/tours/index.html'),
        (b'../cases/index.html', b'../../worked/cases/index.html'),
        (b'../index.html?sweep=', b'../../index.html?sweep='),
    ):
        files[index] = replace_once(files[index], old, new)
    script = 'carotid-survey/survey.js'
    files[script] = replace_once(files[script], b'../index.html?sweep=', b'../../index.html?sweep=')


def assemble(previous, release, directory, stage_index, stage_sha256, bindings, output):
    if output.exists() or output.is_symlink():
        raise ValueError('Choose a fresh cumulative duplex output')
    receipt, routes = candidate(previous, release)
    previous_proof = previous / 'verification/verification.json'
    proof = read(previous_proof)
    if proof['status'] != 'passed' or proof['overlayReceiptSha256'] != fingerprint(previous / 'overlay-receipt.json'):
        raise ValueError('The predecessor must be a verified AAA overlay')
    if 'duplex' in receipt:
        raise ValueError('Expected the accepted AAA overlay before duplex assembly')
    files = load_stage(directory, stage_index, stage_sha256)
    geometry = json.loads(files[GEOMETRY])
    stations = [row['id'] for row in geometry['stations'] if row['available']]
    if (geometry['acquisitionRecipeSha256'] != acquisition_recipe_sha256(SOURCE)
            or geometry['units'] != 'mm' or geometry['orientation'] != 'RAS' or len(set(stations)) != 18):
        raise ValueError('Duplex requires all 18 verified atlas-native stations')
    governed = encoded(resolve_meshes(files, bindings))
    link_to_worked_player(files)

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.duplex-overlay-', dir=output.parent) as temporary:
        stage = Path(temporary) / 'candidate'
        copy_tree(previous, stage, symlinks=True)
        additions = {}
        for relative, raw in sorted(files.items()):
            route = NAMESPACE + relative
            target = stage / PLAYER / route.removeprefix(PREFIX)
            if route in routes or target.exists():
                raise ValueError(f'Duplex would replace a verified route: {route}')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            additions[route] = dict(name=target.name, bytes=len(raw), sha256=sha256(raw).hexdigest(),
                                    mediaType=mimetypes.guess_type(relative)[0] or 'application/octet-stream',
                                    immutable=False, inline=True)
        additions[EXAM] = additions[EXAM + 'index.html']
        routes.update(additions)
        verify_tree(stage / PLAYER, routes)
        route_bytes = encoded(routes)
        (stage / 'routes.json').write_bytes(route_bytes)
        receipt['routesSha256'] = sha256(route_bytes).hexdigest()
        receipt['addedRoutes'] = sorted(set(receipt['addedRoutes']) | additions.keys())
        receipt['duplex'] = dict(route=EXAM, stations=stations, stageSha256=stage_sha256,
                                 predecessorSha256=fingerprint(previous / 'overlay-receipt.json'),
                                 governedMeshesSha256=sha256(governed).hexdigest(),
                                 trackedSectionRoutes=sorted(NAMESPACE + name for name in MEASURED_MESHES))
        (stage / 'overlay-receipt.json').write_bytes(encoded(receipt))
        verification = stage / 'verification'
        (verification / 'duplex-bindings.json').write_bytes(governed)
        (verification / 'verification.json').rename(verification / 'aaa-verification.json')
        stage.rename(output)
    return len(additions)


def finish(overlay, release, report_path):
    receipt, _ = candidate(overlay, release)
    verification = overlay / 'verification'
    aaa = read(verification / 'aaa-verification.json')
    report = read(report_path)
    if (report['routesSha256'] != receipt['routesSha256'] or set(report['checks']) != CHECKS
            or any(row['status'] != 'passed' for row in report['checks'].values())
            or set(report['stations']) != set(receipt['duplex']['stations'])
            or aaa['overlayReceiptSha256'] != receipt['duplex']['predecessorSha256']
            or fingerprint(verification / 'duplex-bindings.json') != receipt['duplex']['governedMeshesSha256']):
        raise ValueError('Duplex verification has incomplete or mismatched evidence')
    proof = dict(aaa, overlayReceiptSha256=fingerprint(overlay / 'overlay-receipt.json'),
                 duplex=dict(route=EXAM, stations=len(report['stations']), reportSha256=fingerprint(report_path)))
    (verification / 'duplex-verification.json').write_bytes(report_path.read_bytes())
    (verification / 'verification.json').write_bytes(encoded(proof))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--release', type=Path, required=True)
    commands = parser.add_subparsers(dest='command', required=True)
    build = commands.add_parser('assemble')
    build.add_argument('--previous', type=Path, required=True)
    build.add_argument('--stage', type=Path, required=True)
    build.add_argument('--stage-index', type=Path, required=True)
    build.add_argument('--stage-sha256', required=True)
    build.add_argument('--bindings', type=Path, action='append', required=True)
    completed = commands.add_parser('finish')
    completed.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'assemble':
        additions = assemble(args.previous, args.release, args.stage, args.stage_index,
                             args.stage_sha256, args.bindings, args.output)
        print(f'Added {additions} isolated duplex routes to the verified AAA player')
    else:
        finish(args.output, args.release, args.report)


if __name__ == '__main__':
    main()
