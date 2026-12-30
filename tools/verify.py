#!/usr/bin/env python3
"""Local verification with explicit metadata, payload and dental boundaries. No network."""
import argparse
from contextlib import redirect_stdout
from functools import partial
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import unittest

from assetkit.recovery import check_asset_recoveries
from med_assets.artifacts import parse_pointer, repo_file, unique_keys, verify_payload
from med_assets.repo_hygiene import validate_repo_hygiene

ROOT = Path(__file__).resolve().parents[1]

GALLERY_NODE_TESTS = (
    'sites/anatomy-gallery/app/tests/*.test.mjs',
    'sites/anatomy-gallery/tools/pack_gallery.test.mjs',
    'packages/ultrasound-runtime/*.test.mjs',
)
PAYLOAD_CHECKS = (
    ('tools/restore_textures.py', 'workshop', '--check'),
    ('tools/restore_textures.py', 'cardiac', '--check'),
    ('tests/biological/test_payloads.py',),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def git(root, *args, data=None):
    return subprocess.run(['git', *args], cwd=root, input=data, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def selected_files(root, *patterns):
    """Include present additions and reject omissions of still-indexed family files."""
    indexed = git(root, 'ls-files', '-z', '--',
                  *(f':(glob){pattern}' for pattern in patterns)).split(b'\0')
    files = {root / name.decode() for name in indexed if name}
    files.update(path for pattern in patterns for path in root.glob(pattern))
    for path in sorted(files):
        require(path.is_file(), 'Selected file missing: ' + str(path.relative_to(root)))
    return sorted(files)


def index_entries(root):
    entries = {}
    for row in git(root, 'ls-files', '--stage', '-z').split(b'\0'):
        if row:
            metadata, name = row.split(b'\t', 1)
            mode, oid, stage = metadata.split()
            require(stage == b'0', 'Unmerged index entry: ' + name.decode())
            entries[name] = (mode, oid)
    return entries


def index_pointers(root, entries=None):
    if entries is None:
        entries = index_entries(root)
    names = b'\0'.join(entries) + b'\0'
    attrs = git(root, 'check-attr', '--cached', '-z', '--stdin', 'filter', data=names).split(b'\0')[:-1]
    selected = [attrs[i] for i in range(0, len(attrs), 3) if attrs[i+2] == b'lfs']
    require(selected, 'No tracked LFS pointers found; full checkout required')
    oids = b'\n'.join(entries[name][1] for name in selected) + b'\n'
    sizes = git(root, 'cat-file', '--batch-check', data=oids).splitlines()
    require(len(sizes) == len(selected), 'Incomplete Git object inventory')
    for name, row in zip(selected, sizes):
        fields = row.split()
        require(entries[name][0] == b'100644' and len(fields) == 3
                and fields[1] == b'blob' and int(fields[2]) <= 1024,
                'Expected small regular LFS pointer in Git index: ' + name.decode())
    stream = io.BytesIO(git(root, 'cat-file', '--batch', data=oids))
    pointers = {}
    pointer_sizes = {}
    for name in selected:
        size = int(stream.readline().split()[2])
        data = stream.read(size)
        require(stream.read(1) == b'\n', 'Incomplete Git object read')
        try:
            pointers[name.decode()] = parse_pointer(data)
        except ValueError as error:
            raise ValueError(f'{name.decode()}: {error}') from error
        oid, payload_size = pointers[name.decode()]
        require(pointer_sizes.setdefault(oid, payload_size) == payload_size,
                'Conflicting sizes for identical LFS OID: ' + name.decode())
        path = repo_file(root, name.decode())
        with path.open('rb') as file:
            prefix = file.read(1025)
        if prefix.startswith(b'version ') or b'oid sha256:' in prefix:
            require(parse_pointer(prefix) == pointers[name.decode()], 'Working pointer differs from index: ' + name.decode())
    return pointers


def run_suite(path, stream=None, *, verbose=False):
    require(path.is_file(), 'Required suite missing: ' + str(path))
    original_path = sys.path[:]
    module_name = path.stem
    had_module = module_name in sys.modules
    previous_module = sys.modules.get(module_name)
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location(module_name, path)
        module = importlib.util.module_from_spec(spec)
        # unittest resolves module fixtures through sys.modules.
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        discovered = suite.countTestCases()
        require(discovered > 0, 'Required suite empty: ' + str(path))
        details = io.StringIO()
        runner = unittest.TextTestRunner(stream=stream or (sys.stderr if verbose else details),
                                         verbosity=2)
        try:
            with redirect_stdout(sys.stdout if verbose else details):
                result = runner.run(suite)
            require(result.wasSuccessful() and not result.skipped and not result.expectedFailures,
                    'Required suite failed, skipped or expected-failed: ' + str(path))
            require(result.testsRun == discovered, 'Required suite execution incomplete: ' + str(path))
        except Exception:
            print(details.getvalue(), file=stream or sys.stderr, end='')
            raise
        return result.testsRun
    finally:
        sys.path[:] = original_path
        if had_module:
            sys.modules[module_name] = previous_module
        else:
            sys.modules.pop(module_name, None)


def validate_lfs_policy(root, pointers):
    policy = read_json(root / 'transport/lfs-policy.json')
    require(policy.get('schemaVersion') == 1, 'Unsupported LFS policy schemaVersion')
    max_bytes = policy.get('maxBytes')
    require(type(max_bytes) is int and max_bytes > 0, 'LFS policy maxBytes must be a positive integer')
    bad_exts = {ext.lower() for ext in policy.get('disallowedExtensions', ())}
    require(bad_exts and all(ext.startswith('.') for ext in bad_exts),
            'LFS policy disallowedExtensions must list dotted extensions')
    exempt_zips = policy.get('exemptZipPaths', {})
    exempt_large = policy.get('exemptLargePaths', {})
    require(isinstance(exempt_zips, dict) and isinstance(exempt_large, dict),
            'LFS policy exemptions must be JSON objects')
    for name, (_oid, size) in sorted(pointers.items()):
        ext = Path(name).suffix.lower()
        if ext in bad_exts:
            reason = exempt_zips.get(name)
            require(isinstance(reason, str) and reason.strip(),
                    f'Disallowed LFS archive ({ext}) without transport/lfs-policy.json exemption: {name}')
        if size >= max_bytes:
            row = exempt_large.get(name)
            require(isinstance(row, dict) and isinstance(row.get('reason'), str) and row['reason'].strip()
                    and type(row.get('maxBytes')) is int and size <= row['maxBytes'],
                    f'LFS payload >= {max_bytes} bytes without valid transport/lfs-policy.json exemption: {name} ({size} bytes)')
    for name in sorted(exempt_zips):
        require(name in pointers and Path(name).suffix.lower() in bad_exts,
                f'Stale exemptZipPaths entry in transport/lfs-policy.json: {name}')
    for name in sorted(exempt_large):
        require(name in pointers and pointers[name][1] >= max_bytes,
                f'Stale exemptLargePaths entry in transport/lfs-policy.json: {name}')
    return len(exempt_zips), len(exempt_large)


def run_check(root, *command, verbose=False):
    """Keep stderr live. Replay captured stdout only when the command fails."""
    try:
        subprocess.run(list(command), cwd=root, check=True, stdout=None if verbose else subprocess.PIPE)
    except subprocess.CalledProcessError as error:
        if error.stdout:
            print(error.stdout.decode(errors='replace'), file=sys.stderr, end='')
        raise


def run_gallery_suites(root, *, verbose=False):
    suites = selected_files(root, *GALLERY_NODE_TESTS)
    require(suites, 'No portable Gallery Node test suites found; full checkout required')
    run_check(root, 'node', '--test', *(str(path.relative_to(root)) for path in suites), verbose=verbose)
    return len(suites)


def check_recipe_dependencies(root, *, verbose=False):
    run_check(root, sys.executable, 'tools/verify_recipe_dependencies.py', verbose=verbose)


def check_teaching(root, *, verbose=False):
    run_check(root, sys.executable, '-m', 'assetkit', 'review', 'check', verbose=verbose)


def check_backup_stage(root, *, blobs, verbose=False):
    mode = '--blobs' if blobs else '--metadata-only'
    run_check(root, sys.executable, 'transport/tools/stage_backup.py', 'verify', mode, verbose=verbose)


def check_workbench(root, *, verbose=False):
    run = partial(run_check, root, verbose=verbose)
    run('node', '--test', 'packages/review-deck/build.test.mjs')
    with (root / 'pyproject.toml').open('rb') as config:
        sources = tomllib.load(config)['tool']['ty']['src']['include']
    run('ruff', 'check', *sources)
    run('ruff', 'format', '--check', '--force-exclude', *sources)
    run('ty', 'check')
    run(sys.executable, 'tools/generate_workbench_contracts.py', '--check')
    run('npm', '--offline', 'test', '--workspace', '@med-assets/contracts')
    run('node', '--test', 'sites/workbench/tests/guides.test.mjs',
        'sites/workbench/tests/grip-study/study.test.mjs',
        'sites/workbench/tests/trial-replay.test.mjs',
        'sites/workbench/tests/regional-scan.test.mjs')
    for script in ('workbench:check', 'workbench:build'):
        run('npm', '--offline', 'run', script)
    raster = 'experiments/ultrasound-sweep/volumetric/test_raster.py'
    run('uv', 'run', '--offline', '--script', raster)


def offline(root, *, verbose=False):
    suites = selected_files(root, 'tests/test_*.py')
    require(suites, 'No offline test suites found; full checkout required')
    entries = index_entries(root)
    pointers = index_pointers(root, entries)
    validate_lfs_policy(root, pointers)
    validate_repo_hygiene(root, git, entries, pointers)
    check_backup_stage(root, blobs=False, verbose=verbose)
    check_asset_recoveries(root)
    run_check(root, sys.executable, 'tools/format_governance.py', verbose=verbose)
    run_check(root, sys.executable, '-m', 'assetkit.ultrasound.gallery', verbose=verbose)
    print(f'PASS  {len(pointers)} LFS pointer identities, hygiene, recovery, ledgers and ultrasound Library', flush=True)
    count = sum(run_suite(path, verbose=verbose) for path in suites)
    print(f'PASS  {count} Python tests', flush=True)
    check_workbench(root, verbose=verbose)
    print('PASS  Review deck, lint, types, contracts, Workbench tests and build, native raster', flush=True)
    gallery_suites = run_gallery_suites(root, verbose=verbose)
    print(f'PASS  {gallery_suites} Gallery and runtime Node suites', flush=True)
    check_teaching(root, verbose=verbose)
    check_recipe_dependencies(root, verbose=verbose)
    print('PASS offline: accepted teaching, register, scorecard and recipe graph verified.', flush=True)
    print('Offline phase: no exhaustive payload-byte verification; selected suites may inspect local media. '
          'Dental, replay, visual/anatomy/runtime and remote transport have separate checks.', flush=True)
    return pointers


def payload_integrity(root, pointers, *, verbose=False):
    check_backup_stage(root, blobs=True, verbose=verbose)
    total = 0
    for name, (digest, size) in pointers.items():
        verify_payload(repo_file(root, name), {'path': name, 'sha256': digest, 'bytes': size})
        total += size
    for command in PAYLOAD_CHECKS:
        run_check(root, sys.executable, *command, verbose=verbose)
    print(f'PASS payload-integrity: staged blobs, {len(pointers)} local LFS files / {total} bytes plus Workshop/Cardiac textures and Bio OS model checks. '
          'No dental suite, reconstruction, visual/anatomy/runtime or remote-availability claim.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('offline', 'payload-integrity', 'dental', 'retained'))
    parser.add_argument('paths', nargs='*', help='Exact repository paths for retained')
    parser.add_argument('-v', '--verbose', action='store_true', help='Show passing test and command output')
    args = parser.parse_args()
    if args.mode == 'retained':
        if not args.paths:
            parser.error('retained requires at least one repository path')
        from assetkit.retention import print_explanation
        print_explanation(ROOT, args.paths)
        return
    if args.paths:
        parser.error('Path arguments are only available for retained')
    require(not sys.flags.optimize, 'Do not use Python -O: package checks require assertions')
    if args.mode == 'dental':
        count = run_suite(ROOT / 'tests/dental/test_uff_tomo1b.py', verbose=args.verbose)
        print(f'PASS dental: {count} required tests including actual pinned GLB hash; no source replay or anatomy approval.')
    else:
        pointers = offline(ROOT, verbose=args.verbose)
        if args.mode == 'payload-integrity':
            payload_integrity(ROOT, pointers, verbose=args.verbose)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, ImportError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f'FAIL verification: {type(error).__name__}: {error}', file=sys.stderr)
        sys.exit(1)
