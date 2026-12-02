"""Restore a draft Worked package through the Gallery reader and verify every route."""

import argparse
from pathlib import Path
from shutil import copyfile

from med_assets.copy_tree import copy_tree
from med_assets.ultrasound_worked_catalog import load_catalog
from ultrasound_worked import prepare_worked, read

from .canonical import read_pinned
from .overlay import PREFIX, REPO, encoded, file_route, verify_tree


def restore(prepared, destination, *, baseline_player=None, repo=REPO):
    proof = read(prepared / 'preparation.json')
    expected = read_pinned(prepared / 'routes.json', proof['routesSha256'])
    package = prepared / 'worked-package'
    receipt = read_pinned(package / 'receipt.json', proof['workedReceiptSha256'])
    candidate_catalog = load_catalog(package, receipt)
    additions = candidate_catalog.get('standaloneRoutes', {})
    standalone = {route: claim for route, claim in expected.items()
                  if not route.startswith(PREFIX + 'worked/') and route not in additions}
    destination.mkdir(parents=True)
    player = destination / 'ultrasound-player'
    player.mkdir()
    source = baseline_player or prepared / 'ultrasound-player'
    roots = {file_route(route).split('/')[0] for route in standalone}
    for file in source.iterdir():
        if file.name in roots:
            if file.is_dir():
                copy_tree(file, player / file.name)
            else:
                copyfile(file, player / file.name)
    index = destination / 'routes.json'
    catalog = destination / 'visits.json'
    index.write_bytes(encoded(standalone))
    prepare_worked(repo, player, index, catalog, package=package)
    restored = read(index)
    actual = {file_route(route): (row['sha256'], row['bytes']) for route, row in restored.items()}
    wanted = {file_route(route): (row['sha256'], row['bytes']) for route, row in expected.items()}
    if actual != wanted or read(catalog) != candidate_catalog['visits']:
        raise ValueError('Restored archive emits a different file inventory or Worked visit catalog')
    verify_tree(player, expected)
    index.write_bytes(encoded(expected))
    (destination / 'verification.json').write_bytes(encoded(dict(
        status='passed', routes=len(expected), files=len(actual), routesSha256=proof['routesSha256'],
        workedReceiptSha256=proof['workedReceiptSha256'],
    )))
    print(f'Verified {len(expected)} route claims after canonical Worked restore')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prepared', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--baseline-player', type=Path)
    args = parser.parse_args()
    restore(args.prepared, args.destination, baseline_player=args.baseline_player)


if __name__ == '__main__':
    main()
