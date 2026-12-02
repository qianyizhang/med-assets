"""Exercise forward-only repository limits against staged files."""

import json
import os
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import verify  # noqa: E402


class RepositoryHygieneTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.git(self.root, 'init', '-q')
        self.policy = {
            'schemaVersion': 1,
            'legacyText': {}, 'legacySvg': {}, 'legacyRecordsPython': [],
            'legacyReviewPng': {}, 'legacyJpeg': {},
        }
        self.track('.gitattributes', b'*.glb filter=lfs\n')
        self.track('fixture.glb', self.pointer())

    @staticmethod
    def git(root, *args, data=None):
        env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        return subprocess.run(['git', *args], cwd=root, env=env, input=data,
                              capture_output=True, check=True).stdout

    @staticmethod
    def pointer(size=500, payload=b'payload'):
        digest = sha256(payload).hexdigest()
        return f'version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {size}\n'.encode()

    def track(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        oid = self.git(self.root, 'hash-object', '-w', '--stdin', data=data).strip().decode()
        self.git(self.root, 'update-index', '--add', '--cacheinfo', '100644', oid, name)
        return oid

    def check(self):
        self.track('transport/repo-hygiene.json', json.dumps(self.policy).encode())
        # Run from the fixture index, even when an outer test uses an alternate index.
        with patch.object(verify, 'git', self.git):
            entries = verify.index_entries(self.root)
            pointers = verify.index_pointers(self.root, entries)
        verify.validate_repo_hygiene(self.root, self.git, entries, pointers)

    def test_inclusive_thresholds_and_index_bytes(self):
        self.track('data.json', b' ' * 250_000)
        self.track('lines.csv', b'0\n' * 2_500)
        (self.root / 'lines.csv').write_bytes(b'0\n' * 2_501)
        self.check()

    def test_new_text_fails_each_limit(self):
        for raw in (b' ' * 250_001, b'\n' * 2_500 + b'z'):
            with self.subTest(size=len(raw)), self.assertRaisesRegex(ValueError, 'text data over'):
                self.track('new.json', raw)
                self.check()

    def test_text_exemption_must_shrink_and_cannot_grow(self):
        name = 'legacy.txt'
        self.policy['legacyText'][name] = {'maxBytes': 251_000, 'maxLines': 2_500}
        self.track(name, b' ' * 251_000)
        self.check()
        self.track(name, b' ' * 251_001)
        with self.assertRaisesRegex(ValueError, 'Legacy limit exceeded'):
            self.check()
        self.track(name, b' ' * 250_999)
        with self.assertRaisesRegex(ValueError, 'Tighten the legacy limit'):
            self.check()
        self.policy['legacyText'][name]['maxBytes'] = 250_999
        self.check()
        self.track(name, b' ' * 250_000)
        with self.assertRaisesRegex(ValueError, 'Stale legacy entry'):
            self.check()

    def test_oversized_svg_and_new_record_script_are_rejected(self):
        self.track('new.svg', b' ' * 250_001)
        with self.assertRaisesRegex(ValueError, 'plain-Git SVG'):
            self.check()
        self.track('new.svg', b'<svg/>')
        self.track('records/new.py', b'pass\n')
        with self.assertRaisesRegex(ValueError, 'new Python under records/'):
            self.check()

    def test_new_review_png_is_rejected_even_when_lfs(self):
        self.track('.gitattributes', b'*.glb filter=lfs\n*.png filter=lfs\n')
        name = 'reviews/new/reference.png'
        self.track(name, self.pointer())
        with self.assertRaisesRegex(ValueError, 'review PNG'):
            self.check()
        self.policy['legacyReviewPng'][name] = 500
        self.check()
        self.track(name, self.pointer(501, b'png'))
        with self.assertRaisesRegex(ValueError, 'Legacy limit exceeded'):
            self.check()

    def test_plain_jpeg_needs_exact_legacy_blob_or_lfs(self):
        name = 'legacy.jpg'
        self.policy['legacyJpeg'][name] = self.track(name, b'old JPEG')
        self.check()
        self.track(name, b'new bytes')
        with self.assertRaisesRegex(ValueError, 'Legacy indexed bytes changed'):
            self.check()
        self.track(name, b'old JPEG')
        self.track('new.JPEG', b'new JPEG')
        with self.assertRaisesRegex(ValueError, 'plain-Git JPEG'):
            self.check()
        self.track('.gitattributes', (ROOT / '.gitattributes').read_bytes())
        self.track(name, self.pointer())
        self.track('new.JPEG', self.pointer())
        del self.policy['legacyJpeg'][name]
        self.check()

    def test_jpeg_attributes_preserve_existing_paths_and_select_new_paths(self):
        self.track('.gitattributes', (ROOT / '.gitattributes').read_bytes())
        old = 'reviews/body-systems/2026-11-20-surface-quality/comparison.jpg'
        actual = self.git(self.root, 'check-attr', '--cached', 'filter', '--', old, 'new.jpg', 'new.JPEG')
        self.assertEqual(actual.splitlines(), [
            f'{old}: filter: unspecified'.encode(), b'new.jpg: filter: lfs', b'new.JPEG: filter: lfs',
        ])

    def test_missing_policy_fails_closed(self):
        with patch.object(verify, 'git', self.git):
            entries = verify.index_entries(self.root)
        with self.assertRaisesRegex(ValueError, 'Missing repository hygiene policy'):
            verify.validate_repo_hygiene(self.root, self.git, entries, {})
