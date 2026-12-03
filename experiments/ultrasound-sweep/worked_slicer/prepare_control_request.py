"""Verify the portable Wave 5A tree and select the ordinary regional control routes."""

import argparse
import json
from pathlib import Path

from .overlay import PREFIX, REPO, STUDY, encoded, pinned_routes, verify_tree
from .compact import load_visit
from .schema import bundle_bytes

from assetkit.ultrasound.visits import visit_path


def prepare(portable, release, digest, pilot_bundle, output):
    routes = pinned_routes(release / 'manifest.json', digest)
    verify_tree(portable / 'ultrasound-player', routes)
    tours = []
    for owner in ('vascular', 'pregnancy', 'echo'):
        for case in json.loads((STUDY / 'cases' / owner / 'cases.json').read_bytes()):
            route = f"{PREFIX}worked/tours/{case['family']}/{case['id']}.html"
            if route not in routes or route in tours:
                raise ValueError(f'Expected one sealed control tour: {route}')
            tours.append(route)
    if len(tours) != 21:
        raise ValueError('Expected all 21 ordinary vascular, pregnancy and echo tours')
    pilot, _ = load_visit(visit_path(REPO, 'thyroid-normal'))
    freeze = json.loads(bundle_bytes(pilot_bundle, pilot['evidence']['freeze']))
    index = portable / 'routes.json'
    raw = encoded(routes)
    if index.exists() and index.read_bytes() != raw:
        raise ValueError('Portable route index differs from the sealed player')
    index.write_bytes(raw)
    with output.open('xb') as stream:
        stream.write(encoded(dict(browser=freeze['browser'], tours=tours, chapterCount=324,
                                  baselineManifestSha256=digest)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('portable', type=Path)
    parser.add_argument('--release', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--pilot-bundle', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    prepare(args.portable, args.release, args.manifest_sha256, args.pilot_bundle, args.output)


if __name__ == '__main__':
    main()
