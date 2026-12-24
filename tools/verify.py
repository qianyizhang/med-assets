#!/usr/bin/env python3
"""Local verification with explicit metadata, payload and dental boundaries. No network."""
import argparse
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
    'sites/anatomy-gallery/tools/worked_delivery.test.mjs',
    'packages/ultrasound-runtime/mesh-slicer.test.mjs',
    'packages/ultrasound-runtime/volumetric.test.mjs',
    'packages/ultrasound-runtime/fidelity-codec.test.mjs',
)
PAYLOAD_CHECKS = (
    ('tools/restore_textures.py', 'workshop', '--check'),
    ('tools/restore_textures.py', 'cardiac', '--check'),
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


def run_suite(path, stream=None):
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
        result = unittest.TextTestRunner(stream=stream or sys.stderr, verbosity=1).run(suite)
        require(result.wasSuccessful() and not result.skipped and not result.expectedFailures,
                'Required suite failed, skipped or expected-failed: ' + str(path))
        require(result.testsRun == discovered, 'Required suite execution incomplete: ' + str(path))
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


def run_gallery_suites(root):
    suites = selected_files(root, *GALLERY_NODE_TESTS)
    require(suites, 'No portable Gallery Node test suites found; full checkout required')
    subprocess.run(['node', '--test', *(str(path.relative_to(root)) for path in suites)], cwd=root, check=True)
    return len(suites)


def check_recipe_dependencies(root):
    subprocess.run([sys.executable, 'tools/verify_recipe_dependencies.py'], cwd=root, check=True)


def check_teaching(root):
    subprocess.run([sys.executable, '-m', 'assetkit', 'review', 'check'], cwd=root, check=True)


def check_backup_stage(root, *, blobs):
    mode = '--blobs' if blobs else '--metadata-only'
    subprocess.run([sys.executable, 'transport/tools/stage_backup.py', 'verify', mode], cwd=root, check=True)


def check_workbench(root):
    subprocess.run(['node', '--test', 'packages/review-deck/build.test.mjs'], cwd=root, check=True)
    with (root / 'pyproject.toml').open('rb') as config:
        sources = tomllib.load(config)['tool']['ty']['src']['include']
    subprocess.run(['ruff', 'check', *sources], cwd=root, check=True)
    subprocess.run(['ruff', 'format', '--check', '--force-exclude', *sources], cwd=root, check=True)
    subprocess.run(['ty', 'check'], cwd=root, check=True)
    subprocess.run([sys.executable, 'tools/generate_workbench_contracts.py', '--check'], cwd=root, check=True)
    subprocess.run(['npm', '--offline', 'test', '--workspace', '@med-assets/contracts'], cwd=root, check=True)
    subprocess.run(['node', '--test', 'sites/workbench/tests/guides.test.mjs',
                    'sites/workbench/tests/regional-scan.test.mjs'], cwd=root, check=True)
    for script in ('workbench:check', 'workbench:build', 'guides:build'):
        subprocess.run(['npm', '--offline', 'run', script], cwd=root, check=True)
    raster = 'experiments/ultrasound-sweep/volumetric/test_raster.py'
    subprocess.run(['uv', 'run', '--offline', '--script', raster], cwd=root, check=True)


def offline(root):
    suites = selected_files(root, 'tests/test_*.py')
    require(suites, 'No offline test suites found; full checkout required')
    entries = index_entries(root)
    pointers = index_pointers(root, entries)
    validate_lfs_policy(root, pointers)
    validate_repo_hygiene(root, git, entries, pointers)
    check_backup_stage(root, blobs=False)
    check_asset_recoveries(root)
    subprocess.run([sys.executable, 'tools/format_governance.py'], cwd=root, check=True)
    command = [sys.executable, '-m', 'assetkit.ultrasound.chapter_survey', '--repo', str(root), 'gate-metadata']
    metadata = 'Wave 5A metadata'
    if (root / 'records/campaigns/ultrasound-refinement/wave-5b/closeout.json').is_file():
        command.append('--canonical-worked')
        metadata += ' and canonical Worked metadata'
    subprocess.run(command, cwd=root, check=True)
    count = sum(run_suite(path) for path in suites)
    check_workbench(root)
    gallery_suites = run_gallery_suites(root)
    check_teaching(root)
    check_recipe_dependencies(root)
    print(f'PASS offline: {count} Python tests; {gallery_suites} Gallery Node suites; review deck, Workbench type check and build, regional scan, guide catalog and build, native raster tests; accepted teaching, '
          f'maintained register and scorecard; maintained recipe graph; AssetKit source recovery; {metadata}; '
          f'backup-stage ledger; {len(pointers)} LFS pointer identities and indexed repository hygiene.',
          flush=True)
    print('Offline phase: no exhaustive payload-byte verification; selected suites may inspect local media. '
          'Dental, replay, visual/anatomy/runtime and remote transport have separate checks.', flush=True)
    return pointers


def payload_integrity(root, pointers):
    check_backup_stage(root, blobs=True)
    total = 0
    for name, (digest, size) in pointers.items():
        verify_payload(repo_file(root, name), {'path': name, 'sha256': digest, 'bytes': size})
        total += size
    for command in PAYLOAD_CHECKS:
        subprocess.run([sys.executable, *command], cwd=root, check=True)
    print(f'PASS payload-integrity: staged blobs, {len(pointers)} local LFS files / {total} bytes and Workshop/Cardiac texture checks. '
          'No dental suite, reconstruction, visual/anatomy/runtime or remote-availability claim.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('offline', 'payload-integrity', 'dental', 'retained'))
    parser.add_argument('paths', nargs='*', help='Exact repository paths for retained')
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
        count = run_suite(ROOT / 'tests/dental/test_uff_tomo1b.py')
        print(f'PASS dental: {count} required tests including actual pinned GLB hash; no source replay or anatomy approval.')
    else:
        pointers = offline(ROOT)
        if args.mode == 'payload-integrity':
            payload_integrity(ROOT, pointers)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, ImportError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f'FAIL verification: {type(error).__name__}: {error}', file=sys.stderr)
        sys.exit(1)
