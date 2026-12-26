"""Failure-path checks for the verification boundary; synthetic fixtures only."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import verify
from format_governance import LEDGERS
from med_assets.governance import encode_ledger


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.real_git = verify.git
        git_patch = patch.object(verify, 'git', side_effect=self.fixture_git)
        git_patch.start()
        self.addCleanup(git_patch.stop)
        verify.git(self.root, 'init', '-q')
        self.data = b'synthetic payload, not a model'
        self.digest = hashlib.sha256(self.data).hexdigest()
        self.pointer = (f'version https://git-lfs.github.com/spec/v1\noid sha256:{self.digest}\n'
                        f'size {len(self.data)}\n').encode()

    def fixture_git(self, root, *args, data=None):
        if Path(root).resolve().is_relative_to(self.root.resolve()):
            env = dict(os.environ)
            env.pop('GIT_INDEX_FILE', None)
            return subprocess.run(['git', *args], cwd=root, env=env, input=data,
                                  check=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE).stdout
        return self.real_git(root, *args, data=data)

    def track(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        oid = verify.git(self.root, 'hash-object', '-w', '--stdin', data=data).decode().strip()
        verify.git(self.root, 'update-index', '--add', '--cacheinfo', '100644', oid, name)
        return path

    def offline_checkout(self):
        self.indexed_fixture(self.pointer)
        self.track('tests/test_survivor.py', b'import unittest\n'
                   b'class Survivor(unittest.TestCase):\n def test_pass(self): pass\n')
        self.track('sites/anatomy-gallery/app/tests/survivor.test.mjs',
                   b'import test from "node:test"; test("survivor", () => {});\n')
        self.track('transport/lfs-policy.json', json.dumps({
            'schemaVersion': 1, 'maxBytes': 15728640, 'disallowedExtensions': ['.zip'],
            'exemptZipPaths': {}, 'exemptLargePaths': {},
        }).encode())
        self.track('transport/repo-hygiene.json', json.dumps({
            'schemaVersion': 1, 'legacyText': {}, 'legacySvg': {},
            'legacyRecordsPython': [], 'legacyReviewPng': {}, 'legacyJpeg': {},
        }).encode())

    def assert_retirement(self, name, data, check):
        path = self.track(name, data)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            check()
            path.unlink()
            with self.assertRaisesRegex(ValueError, 'Selected file missing'):
                check()
            verify.git(self.root, 'update-index', '--remove', '--', name)
            check()

    def test_offline_suite_omission_fails_but_staged_retirement_passes(self):
        self.offline_checkout()
        self.track('tools/format_governance.py', (ROOT / 'tools/format_governance.py').read_bytes())
        for name, field in LEDGERS.items():
            entries = {} if field == 'paths' else []
            self.track(name, encode_ledger({'schemaVersion': 1, field: entries}, field).encode())
        run = subprocess.run

        def run_fixture(command, **kwargs):
            if command[:2] == [sys.executable, '-m']:
                self.assertEqual(command, [
                    sys.executable, '-m', 'assetkit.ultrasound.gallery',
                ])
                self.assertEqual(kwargs['cwd'], self.root)
                self.assertTrue(kwargs['check'])
                return subprocess.CompletedProcess(command, 0)
            return run(command, **kwargs)

        with (patch.object(verify, 'check_teaching'), patch.object(verify, 'check_recipe_dependencies'),
              patch.object(verify, 'run_gallery_suites'), patch.object(verify, 'check_workbench'),
              patch.object(verify.subprocess, 'run', side_effect=run_fixture)):
            self.assert_retirement('tests/test_retired.py',
                                   b'import unittest\nclass Retired(unittest.TestCase):\n def test_pass(self): pass\n',
                                   lambda: verify.offline(self.root))

    def test_offline_rejects_an_unknown_source_recovery(self):
        self.offline_checkout()
        self.track('transport/collection-archives.json', b'{}')
        self.track('models/fixture/asset.record.json', json.dumps({
            'schemaVersion': 2, 'assets': [{'assetId': 'anatomy:fixture:model', 'sources': [{
                'sourceId': 'prior',
                'path': 'old.glb',
                'sha256': self.digest,
                'bytes': len(self.data),
                'license': 'CC BY 4.0',
                'recovery': {
                    'kind': 'collection',
                    'collection': 'unknown',
                    'member': 'models/fixture/old.glb',
                },
            }]}],
        }).encode())
        with self.assertRaisesRegex(ValueError, 'Unknown recovery collection'):
            verify.offline(self.root)

    def test_gallery_suite_omission_fails_but_staged_retirement_passes(self):
        self.offline_checkout()
        self.assert_retirement('sites/anatomy-gallery/app/tests/retired.test.mjs',
                               b'import test from "node:test"; test("retired", () => {});\n',
                               lambda: verify.run_gallery_suites(self.root))

    def test_new_runtime_suite_can_block_offline_verification(self):
        self.offline_checkout()
        path = self.root / 'packages/ultrasound-runtime/new.test.mjs'
        path.parent.mkdir(parents=True)
        path.write_text('throw Error("runtime regression")\n')
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), self.assertRaises(subprocess.CalledProcessError):
            verify.run_gallery_suites(self.root)
        self.assertIn('runtime regression', errors.getvalue())
        path.write_text('import test from "node:test"; test("new", () => {});\n')
        self.assertEqual(verify.run_gallery_suites(self.root), 2)

    def test_compact_python_suite_replays_failures_and_verbose_shows_success(self):
        path = self.fixture_suite('class Required(unittest.TestCase):\n'
                                  ' def test_report(self): print("receipt")\n')
        for verbose in (False, True):
            output = io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                self.assertEqual(verify.run_suite(path, verbose=verbose), 1)
            self.assertEqual('receipt' in output.getvalue(), verbose)
            self.assertEqual('Ran 1 test' in output.getvalue(), verbose)
        for action, detail in [('self.fail("broken")', 'broken'),
                               ('self.skipTest("no fixture")', 'no fixture')]:
            path = self.fixture_suite('class Required(unittest.TestCase):\n'
                                      f' def test_failure(self): print("evidence"); {action}\n')
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors), self.assertRaises(ValueError):
                verify.run_suite(path)
            for expected in ['test_failure', 'evidence', detail]:
                self.assertIn(expected, errors.getvalue())

    def test_pointer_requires_complete_canonical_fields(self):
        self.assertEqual(verify.parse_pointer(self.pointer), (self.digest, len(self.data)))
        for bad in (self.pointer.replace(b'sha256:', b'sha1:'), self.pointer + b'extra\n',
                    self.pointer.replace(b'size ', b'size -'), self.pointer[:-1],
                    self.pointer.replace(self.digest.encode(), b'0'*63)):
            with self.subTest(pointer=bad), self.assertRaises(ValueError):
                verify.parse_pointer(bad)

    def indexed_fixture(self, data):
        self.track('transport/backup-stage.json', b'{"schemaVersion":1,"entries":[]}')
        for script in ('archive_collection', 'backup_stage', 'object_library', 'r2_migration', 'restore_collection', 'stage_backup'):
            name = f'transport/tools/{script}.py'
            self.track(name, (ROOT / name).read_bytes())
        # Write synthetic Git objects directly: no LFS fetch, clean filter or credentials.
        for name, content in (('.gitattributes', b'*.glb filter=lfs -text\n'), ('asset.glb', data)):
            (self.root / name).write_bytes(content)
            oid = verify.git(self.root, 'hash-object', '-w', '--stdin', data=content).decode().strip()
            verify.git(self.root, 'update-index', '--add', '--cacheinfo', '100644', oid, name)

    def test_valid_pointer_checkout_needs_no_payload(self):
        self.indexed_fixture(self.pointer)
        self.assertEqual(verify.index_pointers(self.root), {'asset.glb': (self.digest, len(self.data))})

    def test_malformed_index_pointer_fails(self):
        self.indexed_fixture(self.pointer.replace(b'size ', b'missing-size '))
        with self.assertRaisesRegex(ValueError, 'Malformed LFS pointer'):
            verify.index_pointers(self.root)

    def test_changed_working_pointer_fails(self):
        self.indexed_fixture(self.pointer)
        (self.root / 'asset.glb').write_bytes(self.pointer.replace(self.digest.encode(), b'0'*64))
        with self.assertRaisesRegex(ValueError, 'Working pointer differs'):
            verify.index_pointers(self.root)

    def test_linked_payload_is_rejected_in_both_modes(self):
        self.indexed_fixture(self.pointer)
        asset = self.root / 'asset.glb'
        copy = asset.with_name('other.bin')
        asset.rename(copy)
        asset.symlink_to(copy)
        with self.assertRaisesRegex(ValueError, 'Linked artifact path'):
            verify.index_pointers(self.root)
        with self.assertRaisesRegex(ValueError, 'Linked artifact path'):
            verify.payload_integrity(self.root, {'asset.glb': (self.digest, len(self.data))})

    def test_pointer_identity_is_not_payload_integrity(self):
        self.indexed_fixture(self.pointer)
        pointers = {'asset.glb': (self.digest, len(self.data))}
        with self.assertRaisesRegex(ValueError, 'Unresolved LFS pointer'):
            verify.payload_integrity(self.root, pointers)

    def test_payload_corruption_fails_after_good_bytes_pass(self):
        self.indexed_fixture(self.pointer)
        path = self.root / 'asset.glb'
        path.write_bytes(self.data)
        pointers = {'asset.glb': (self.digest, len(self.data))}
        with patch.object(verify, 'PAYLOAD_CHECKS', ()), contextlib.redirect_stdout(io.StringIO()):
            verify.payload_integrity(self.root, pointers)
        path.write_bytes(b'X' + self.data[1:])  # Same length, wrong hash.
        with self.assertRaisesRegex(ValueError, 'File differs from its recorded size or SHA-256'):
            verify.payload_integrity(self.root, pointers)

    def test_same_oid_with_conflicting_pointer_sizes_fails(self):
        self.track('.gitattributes', b'*.glb filter=lfs -text\n')
        self.track('a.glb', self.pointer)
        self.track('b.glb', self.pointer.replace(
            f'size {len(self.data)}'.encode(), f'size {len(self.data) + 1}'.encode()))
        with self.assertRaisesRegex(ValueError, 'Conflicting sizes for identical LFS OID'):
            verify.index_pointers(self.root)

    def fixture_suite(self, body):
        path = self.root / 'test_required.py'
        path.write_text('import unittest\n' + body)
        return path

    def run_fixture(self, body):
        return verify.run_suite(self.fixture_suite(body), stream=io.StringIO())

    def test_missing_required_suite_fails(self):
        with self.assertRaisesRegex(ValueError, 'Required suite missing'):
            verify.run_suite(self.root / 'missing.py', stream=io.StringIO())

    def test_empty_required_suite_fails(self):
        with self.assertRaisesRegex(ValueError, 'suite empty'):
            self.run_fixture('')

    def test_missing_required_dependency_fails(self):
        with self.assertRaises(ModuleNotFoundError):
            self.run_fixture('import nonexistent_med_assets_dependency_fixture\n')

    def test_skipped_required_suite_fails(self):
        with self.assertRaisesRegex(ValueError, 'failed, skipped or expected-failed'):
            self.run_fixture('class Required(unittest.TestCase):\n @unittest.skip("missing dependency")\n def test_required(self): pass\n')

    def test_expected_failure_does_not_count_as_pass(self):
        with self.assertRaisesRegex(ValueError, 'failed, skipped or expected-failed'):
            self.run_fixture('class Required(unittest.TestCase):\n @unittest.expectedFailure\n def test_required(self): self.fail("required behavior")\n')

    def test_required_assertion_failure_fails(self):
        with self.assertRaisesRegex(ValueError, 'failed, skipped or expected-failed'):
            self.run_fixture('class Required(unittest.TestCase):\n def test_required(self): self.fail("broken")\n')

    def test_module_setup_failure_fails(self):
        with self.assertRaisesRegex(ValueError, 'failed, skipped or expected-failed'):
            self.run_fixture('def setUpModule(): raise RuntimeError("required setup unavailable")\n'
                             'class Required(unittest.TestCase):\n def test_required(self): pass\n')

    def test_module_teardown_failure_fails(self):
        with self.assertRaisesRegex(ValueError, 'failed, skipped or expected-failed'):
            self.run_fixture('def tearDownModule(): raise RuntimeError("required cleanup failed")\n'
                             'class Required(unittest.TestCase):\n def test_required(self): pass\n')

    def test_early_stopped_suite_fails(self):
        with self.assertRaisesRegex(ValueError, 'execution incomplete'):
            self.run_fixture('class Required(unittest.TestCase):\n'
                             ' def test_a(self): self._outcome.result.stop()\n'
                             ' def test_b(self): self.fail("must execute")\n')

    def test_complete_required_suite_passes(self):
        self.assertEqual(self.run_fixture('class Required(unittest.TestCase):\n def test_required(self): self.assertEqual(2 + 2, 4)\n'), 1)


if __name__ == '__main__':
    unittest.main()
