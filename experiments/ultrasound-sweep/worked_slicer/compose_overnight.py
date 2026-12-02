"""Extend a verified opt-in overlay with a disjoint verified overnight stage."""

import argparse
import re
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from med_assets.copy_tree import copy_tree

from .compose_wave5c import verified_overlay
from .overlay import encoded, file_route, verify_tree
from .portable import PLAYER
from .verify_wave5c import fingerprint


def compose(previous, incoming, release, stage_id, output):
    if output.exists() or output.is_symlink():
        raise ValueError('Choose a fresh cumulative overlay output')
    if not re.fullmatch(r'5[de]-[1-4]', stage_id):
        raise ValueError('Use an exact overnight stage ID')
    receipt, routes, proof = verified_overlay(previous, release)
    next_receipt, next_routes, next_proof = verified_overlay(incoming, release)
    pins = ('baselineManifestSha256', 'workedReceiptSha256', 'unchangedRoutes')
    namespace = f'wave{stage_id[:2]}-'
    if (next_receipt['routeNamespace'] != namespace or receipt['routeNamespace'] > namespace
            or any(receipt[key] != next_receipt[key] for key in pins)
            or stage_id in receipt.get('stages', {}) or proof['visits'].keys() & next_proof['visits'].keys()
            or not next_receipt['visits'] or 'duplex' in next_receipt):
        raise ValueError('The incoming stage must extend the same seal with distinct, verified visits')
    if any(routes[route] != next_routes[route] for route in routes.keys() & next_routes.keys()):
        raise ValueError('An incoming stage changes a previously verified route')
    new_routes = next_routes.keys() - routes.keys()

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.compose-overnight-', dir=output.parent) as temporary:
        stage = Path(temporary) / 'overlay'
        copy_tree(previous, stage, symlinks=True)
        for relative in sorted({file_route(route) for route in new_routes}):
            target = stage / PLAYER / relative
            if target.exists() or target.is_symlink():
                raise ValueError(f'Incoming route unexpectedly aliases an existing file: {relative}')
            target.parent.mkdir(parents=True, exist_ok=True)
            copyfile(incoming / PLAYER / relative, target)
        routes.update(next_routes)
        verify_tree(stage / PLAYER, routes)
        raw = encoded(routes)
        (stage / 'routes.json').write_bytes(raw)

        proof_dir = stage / 'verification'
        components = proof_dir / 'stages' / stage_id
        components.mkdir(parents=True)
        copyfile(previous / 'overlay-receipt.json', components / 'previous-overlay.json')
        copyfile(proof_dir / 'verification.json', components / 'previous-verification.json')
        copyfile(incoming / 'overlay-receipt.json', components / 'incoming-overlay.json')
        copyfile(incoming / 'verification/verification.json', components / 'incoming-verification.json')
        for visit in next_proof['visits']:
            copy_tree(incoming / 'verification' / visit, proof_dir / visit)
        copyfile(incoming / 'verification/browser.json', components / 'browser.json')

        stage_pins = {
            'overlaySha256': fingerprint(components / 'incoming-overlay.json'),
            'verificationSha256': fingerprint(components / 'incoming-verification.json'),
            'previousOverlaySha256': fingerprint(components / 'previous-overlay.json'),
            'previousVerificationSha256': fingerprint(components / 'previous-verification.json'),
        }
        receipt['visits'] = [dict(visit, routeNamespace=visit.get('routeNamespace', receipt['routeNamespace']))
                             for visit in receipt['visits']]
        receipt['visits'].extend(dict(visit, routeNamespace=namespace) for visit in next_receipt['visits'])
        receipt['routeNamespace'] = namespace
        receipt['routesSha256'] = sha256(raw).hexdigest()
        receipt['addedRoutes'] = sorted(set(receipt['addedRoutes']) | set(next_receipt['addedRoutes']))
        receipt.setdefault('stages', {})[stage_id] = stage_pins
        (stage / 'overlay-receipt.json').write_bytes(encoded(receipt))
        proof.update(overlayReceiptSha256=fingerprint(stage / 'overlay-receipt.json'),
                     visits=proof['visits'] | next_proof['visits'],
                     controls=max(proof['controls'], next_proof['controls']),
                     heldControls=proof['heldControls'] + next_proof['heldControls'], stages=receipt['stages'])
        (proof_dir / 'verification.json').write_bytes(encoded(proof))
        if output.exists() or output.is_symlink():
            raise ValueError('Output appeared while composing the overlay')
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path)
    parser.add_argument('incoming', type=Path)
    parser.add_argument('--release', required=True, type=Path)
    parser.add_argument('--stage', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    compose(args.previous, args.incoming, args.release, args.stage, args.output)


if __name__ == '__main__':
    main()
