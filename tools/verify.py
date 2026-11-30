#!/usr/bin/env python3
"""Local verification with explicit metadata, payload and dental boundaries. No network."""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests/review_records'))
sys.path.insert(0, str(ROOT / 'transport/tools'))
sys.path.insert(0, str(ROOT / 'lib'))
from validate_record import reference, validate, validate_structure
from lfs_transport import load_manifest
from med_assets.artifacts import parse_pointer, unique_keys, verify_payload

IMPORT_RECORDS = Path('sources/imports')
SNAPSHOT_SHA256 = '903eb7bc1c456e75b9eb3b1246a038f7134046d7c0964b1ebcc9ecfe25c0b821'
IMPORT_MANIFEST_SHA256 = '48953d622e4ea3730185c90452bd3125b14935fa654541f0636e5f69c031cc30'
FOUNDATION_PATTERNS = ('reviews/*/2026-10-23-metadata-cleanup-r01/record.json',
                       'reviews/*/2026-10-23-hra-*/record.json')
GALLERY_NODE_TESTS = 'sites/anatomy-gallery/app/tests/*.test.mjs'
# Existing package-specific assertions remain authoritative; no schema migration.
PAYLOAD_CHECKS = (
    ('tools/restore_textures.py', 'workshop', '--check'),
    ('tools/restore_textures.py', 'cardiac', '--check'),
    ('tests/bp3d_glands/verify_bounded_receipt.py',),
    ('assemblies/bladder-pancreas/recipes/verify_bounded_receipt.py',),
    ('tests/thyroid_vagina/verify_receipt.py', '--strict'),
    ('tests/bp3d-head-studies/verify_bounded.py',),
    ('tests/bp3d-body-studies/verify_bounded.py',),
    ('tests/bp3d_bowels/verify_bounded.py',),
    ('tools/verify_source_package.py', 'joints'),
    ('tools/verify_source_package.py', 'muscle'),
    ('tools/verify_source_package.py', 'breasts_hra'),
    ('tests/hra_lung/verify_bounded.py',),
    ('tests/z_small_studies/verify_bounded.py',),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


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


def index_pointers(root):
    entries = {}
    for row in git(root, 'ls-files', '--stage', '-z').split(b'\0'):
        if row:
            metadata, name = row.split(b'\t', 1)
            mode, oid, stage = metadata.split()
            require(stage == b'0', 'Unmerged index entry: ' + name.decode())
            entries[name] = (mode, oid)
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
    for name in selected:
        size = int(stream.readline().split()[2])
        data = stream.read(size)
        require(stream.read(1) == b'\n', 'Incomplete Git object read')
        try:
            pointers[name.decode()] = parse_pointer(data)
        except ValueError as error:
            raise ValueError(f'{name.decode()}: {error}') from error
        path, _ = reference(root, {'file': name.decode(), 'sha256': pointers[name.decode()][0]})
        with path.open('rb') as file:
            prefix = file.read(1025)
        if prefix.startswith(b'version ') or b'oid sha256:' in prefix:
            require(parse_pointer(prefix) == pointers[name.decode()], 'Working pointer differs from index: ' + name.decode())
    return pointers


def current_import_checks(root, pointers):
    records = root / IMPORT_RECORDS
    snapshot = records / 'SHA256SUMS'
    require(sha256(snapshot) == SNAPSHOT_SHA256, 'Historical SHA256SUMS changed; preserve import snapshot')
    expected = {}
    for line in snapshot.read_text().splitlines():
        digest, name = line.split('  ', 1)
        require(name not in expected, 'Duplicate imported path')
        expected[name] = digest
    require(len(expected) == 591, 'Import snapshot must contain 591 paths')
    manifest_path = records / 'asset-manifest.json'
    require(sha256(manifest_path) == IMPORT_MANIFEST_SHA256,
            'Historical asset manifest changed; preserve import evidence')
    sizes = {}
    for bundle in read_json(manifest_path)['bundles']:
        for entry in bundle['files']:
            name, digest, size = entry['path'], entry['sha256'], entry['bytes']
            require(name in expected and expected[name] == digest and type(size) is int and size >= 0,
                    'Import manifest/snapshot mismatch: ' + name)
            require(name not in sizes or sizes[name] == size, 'Conflicting import size: ' + name)
            sizes[name] = size
    require(set(sizes) == set(expected), 'Import manifest/snapshot paths differ')
    overrides = read_json(records / 'current-import-overrides.json')
    for name, row in overrides.items():
        require(name in expected and row['importSha256'] == expected[name], 'Override must bind original import hash: ' + name)
        require(re.fullmatch(r'[0-9a-f]{7,40}', row['changeCommit']) and row['reason'].strip(), 'Override requires change provenance')
        require(row['currentSha256'] != expected[name], 'Redundant import override: ' + name)
        expected[name] = row['currentSha256']
        if name in pointers:
            size = row.get('currentBytes')
            require(type(size) is int and size >= 0, 'LFS import override requires currentBytes: ' + name)
            sizes[name] = size
    tracked = {name.decode() for name in git(root, 'ls-files', '-z').split(b'\0') if name}
    retained = expected.keys() & tracked
    for name in sorted(retained):
        digest = expected[name]
        check_reference(root, pointers, {'file': name, 'sha256': digest})
        if name in pointers:
            require(pointers[name][1] == sizes[name], 'LFS pointer size/import mismatch: ' + name)
    return len(retained), len(retained & overrides.keys())


def check_reference(root, pointers, entry):
    path, digest = reference(root, entry)
    require(path.is_file(), 'Missing reference: ' + entry['file'])
    if entry['file'] in pointers:
        require(pointers[entry['file']][0] == digest, 'LFS pointer OID/reference mismatch: ' + entry['file'])
    else:
        require(sha256(path) == digest, 'Current file SHA-256 mismatch: ' + entry['file'])
    return digest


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


def validate_transport_manifests(root, pointers):
    manifests = selected_files(root, 'transport/manifests/*.json')
    sizes = {}
    for path in manifests:
        for obj in load_manifest(root, path.stem)['objects']:
            oid, size = obj['sha256'], obj['bytes']
            require(oid not in sizes or sizes[oid] == size, 'Conflicting transport manifest sizes: ' + oid)
            sizes[oid] = size
    pointer_sizes = {}
    for name, (oid, size) in pointers.items():
        require(oid not in pointer_sizes or pointer_sizes[oid] == size,
                'Conflicting sizes for identical LFS OID: ' + name)
        pointer_sizes[oid] = size
        if oid in sizes:
            require(sizes[oid] == size, 'LFS pointer size/transport mismatch: ' + name)
    return len(manifests)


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


def foundation_records(root):
    return selected_files(root, *FOUNDATION_PATTERNS)


def run_gallery_suites(root):
    suites = selected_files(root, GALLERY_NODE_TESTS)
    require(suites, 'No portable Gallery Node test suites found; full checkout required')
    subprocess.run(['node', '--test', *(str(path.relative_to(root)) for path in suites)], cwd=root, check=True)
    return len(suites)


def check_recipe_dependencies(root):
    subprocess.run([sys.executable, 'tools/verify_recipe_dependencies.py'], cwd=root, check=True)


def check_teaching(root):
    subprocess.run([sys.executable, 'tools/maintained_teaching.py', '--check'], cwd=root, check=True)


def offline(root):
    suites = selected_files(root, 'tests/test_*.py', 'tests/review_records/test_*.py')
    require(suites, 'No offline test suites found; full checkout required')
    pointers = index_pointers(root)
    validate_lfs_policy(root, pointers)
    imported, updates = current_import_checks(root, pointers)
    count = sum(run_suite(path) for path in suites)
    gallery_suites = run_gallery_suites(root)
    check_teaching(root)
    check_recipe_dependencies(root)
    manifest_count = validate_transport_manifests(root, pointers)  # No transport call.
    records = foundation_records(root)
    for path in records:
        try:
            validate_structure(read_json(path), lambda entry: check_reference(root, pointers, entry))
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(f'{path.relative_to(root)}: {error}') from error
    print(f'PASS offline: {count} Python tests; {gallery_suites} Gallery Node suites; accepted teaching, maintained register and scorecard; '
          f'{manifest_count} transport manifests; {len(records)} foundation records; '
          f'{imported} import references ({updates} documented updates); {len(pointers)} LFS pointer identities.', flush=True)
    print('Offline phase: no exhaustive payload-byte verification; selected suites may inspect local media. '
          'Dental dependencies/payload suite, package payload checks, '
          'replay, visual/anatomy/runtime and remote transport are outside this phase.', flush=True)
    return pointers, records


def payload_integrity(root, pointers, records):
    total = 0
    for name, (digest, size) in pointers.items():
        path, _ = reference(root, {'file': name, 'sha256': digest})
        verify_payload(path, {'path': name, 'sha256': digest, 'bytes': size})
        total += size
    for path in records:
        validate(read_json(path), root)  # Existing strict byte validator, unchanged contract.
    print('Running retained package checks. Their historical status fields do not establish fresh '
          'remote availability or quality approval.', flush=True)
    for command in PAYLOAD_CHECKS:
        subprocess.run([sys.executable, *command], cwd=root, check=True)
    print(f'PASS payload-integrity: {len(pointers)} local LFS files / {total} bytes, '
          f'{len(records)} foundation records, {len(PAYLOAD_CHECKS)} package checks. '
          'No dental suite, reconstruction, visual/anatomy/runtime or remote-availability claim.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('offline', 'payload-integrity', 'dental', 'retained'))
    parser.add_argument('paths', nargs='*', help='Exact repository paths for retained')
    args = parser.parse_args()
    if args.mode == 'retained':
        if not args.paths:
            parser.error('retained requires at least one repository path')
        from retention import print_explanation
        print_explanation(ROOT, args.paths)
        return
    if args.paths:
        parser.error('Path arguments are only available for retained')
    require(not sys.flags.optimize, 'Do not use Python -O: package checks require assertions')
    if args.mode == 'dental':
        count = run_suite(ROOT / 'tests/dental/test_uff_tomo1b.py')
        print(f'PASS dental: {count} required tests including actual pinned GLB hash; no source replay or anatomy approval.')
    else:
        pointers, records = offline(ROOT)
        if args.mode == 'payload-integrity':
            payload_integrity(ROOT, pointers, records)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, ImportError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f'FAIL verification: {type(error).__name__}: {error}', file=sys.stderr)
        sys.exit(1)
