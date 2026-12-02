"""Combine verified disjoint Wave 5C Worked selections while retaining duplex playback."""

import argparse
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from med_assets.copy_tree import copy_tree

from .overlay import encoded, file_route, verify_tree
from .portable import PLAYER
from .verify_wave5c import candidate, fingerprint, read


def verified_overlay(root, release):
    receipt, routes = candidate(root, release)
    path = root / 'verification/verification.json'
    proof = read(path)
    if proof['status'] != 'passed' or proof['overlayReceiptSha256'] != fingerprint(root / 'overlay-receipt.json'):
        raise ValueError(f'Overlay needs its own verification: {root}')
    if proof['visits'].keys() != {row['id'] for row in receipt['visits']}:
        raise ValueError(f'Verification does not cover its exact visits: {root}')
    return receipt, routes, proof


def compose(previous, incoming, release, output):
    if output.exists() or output.is_symlink():
        raise ValueError('Choose a fresh cumulative Worked output')
    receipt, routes, proof = verified_overlay(previous, release)
    addition, incoming_routes, added_proof = verified_overlay(incoming, release)
    pins = ['routeNamespace', 'baselineManifestSha256', 'workedReceiptSha256', 'unchangedRoutes']
    if (any(receipt[key] != addition[key] for key in pins) or 'duplex' not in receipt or 'duplex' in addition
            or proof['visits'].keys() & added_proof['visits'].keys()):
        raise ValueError('The incoming Worked visits must extend the same frozen duplex overlay')
    if any(routes[route] != incoming_routes[route] for route in routes.keys() & incoming_routes.keys()):
        raise ValueError('The incoming overlay changes a verified route')
    new_routes = incoming_routes.keys() - routes.keys()

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.compose-worked-', dir=output.parent) as temporary:
        stage = Path(temporary) / 'candidate'
        copy_tree(previous, stage, symlinks=True)
        for relative in {file_route(route) for route in new_routes}:
            target = stage / PLAYER / relative
            if target.exists() or target.is_symlink():
                raise ValueError(f'New route unexpectedly aliases an existing file: {relative}')
            target.parent.mkdir(parents=True, exist_ok=True)
            copyfile(incoming / PLAYER / relative, target)
        routes.update(incoming_routes)
        verify_tree(stage / PLAYER, routes)
        raw = encoded(routes)
        (stage / 'routes.json').write_bytes(raw)

        proof_dir = stage / 'verification'
        (proof_dir / 'verification.json').rename(proof_dir / 'duplex-and-aaa-verification.json')
        for visit in added_proof['visits']:
            copy_tree(incoming / 'verification' / visit, proof_dir / visit)
        copyfile(incoming / 'verification/browser.json', proof_dir / 'worked-carotid-browser.json')
        copyfile(incoming / 'verification/verification.json', proof_dir / 'worked-carotid-verification.json')

        receipt['visits'].extend(addition['visits'])
        receipt['routesSha256'] = sha256(raw).hexdigest()
        receipt['addedRoutes'] = sorted(set(receipt['addedRoutes']) | set(addition['addedRoutes']))
        receipt['workedCarotid'] = dict(overlaySha256=fingerprint(incoming / 'overlay-receipt.json'),
                                       verificationSha256=fingerprint(incoming / 'verification/verification.json'))
        (stage / 'overlay-receipt.json').write_bytes(encoded(receipt))
        proof.update(overlayReceiptSha256=fingerprint(stage / 'overlay-receipt.json'),
                     visits=proof['visits'] | added_proof['visits'], controls=max(proof['controls'], added_proof['controls']),
                     heldControls=proof['heldControls'] + added_proof['heldControls'],
                     workedCarotid=receipt['workedCarotid'])
        (proof_dir / 'verification.json').write_bytes(encoded(proof))
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path)
    parser.add_argument('incoming', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--release', type=Path, required=True)
    args = parser.parse_args()
    compose(args.previous, args.incoming, args.release, args.output)


if __name__ == '__main__':
    main()
