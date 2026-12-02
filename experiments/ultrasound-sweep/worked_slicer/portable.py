"""Materialize an exact Gallery player using a digest-keyed portable cache."""

import argparse
import fcntl
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.copy_tree import copy_tree

from .overlay import REPO, pinned_routes, verify_tree

CACHE = REPO / '.artifacts/worked-slicer-players'
PLAYER = 'ultrasound-player'


def export_player(release, digest, output):
    subprocess.run(
        ['node', str(REPO / 'transport/tools/gallery_release.mjs'), 'export', str(release),
         '--manifest-sha256', digest, '--output', str(output)],
        check=True,
    )


def copy_player(source, output, routes):
    if source.is_symlink() or not source.is_dir():
        raise ValueError(f'Expected a regular portable player directory: {source}')
    verify_tree(source, routes)
    output.mkdir()
    copy_tree(source, output / PLAYER, symlinks=True)


def materialize_player(release, digest, output, *, cache=CACHE, portable=None, clean_export=False):
    """Prepare a fresh portable tree and return its verified baseline routes."""
    if output.exists() or output.is_symlink():
        raise ValueError(f'Choose a fresh portable output: {output}')
    if clean_export and portable is not None:
        raise ValueError('Use either a clean export or an explicit portable player.')
    routes = pinned_routes(release / 'manifest.json', digest)
    output.parent.mkdir(parents=True, exist_ok=True)
    if clean_export:
        export_player(release, digest, output)
    elif portable is not None:
        copy_player(portable, output, routes)
    else:
        cache.mkdir(parents=True, exist_ok=True)
        entry = cache / digest
        if cache != cache.resolve() or entry.is_symlink() or (entry.exists() and not entry.is_dir()):
            raise ValueError(f'Expected a regular portable cache directory: {entry}')
        with (cache / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            seed = entry / PLAYER
            try:
                copy_player(seed, output, routes)
            except (OSError, ValueError):
                if output.exists():
                    raise
                with TemporaryDirectory(prefix='.player-seed-', dir=cache) as directory:
                    stage = Path(directory) / 'export'
                    export_player(release, digest, stage)
                    verify_tree(stage / PLAYER, routes)
                    if entry.exists():
                        entry.rename(Path(directory) / 'unusable')
                    stage.rename(entry)
                copy_player(seed, output, routes)
    verify_tree(output / PLAYER, routes)
    return routes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--cache', type=Path, default=CACHE, help='Digest-keyed local cache directory')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--portable', type=Path, help='Use this exact portable ultrasound-player directory')
    source.add_argument('--clean-export', action='store_true', help='Export from the packed release with no cache reads')
    args = parser.parse_args()
    try:
        routes = materialize_player(args.release, args.manifest_sha256, args.output, cache=args.cache.absolute(),
                                    portable=args.portable, clean_export=args.clean_export)
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError, TypeError) as error:
        parser.exit(1, f'Portable player preparation failed: {error}\n')
    print(f'Verified {len(routes)} Gallery player routes')


if __name__ == '__main__':
    main()
