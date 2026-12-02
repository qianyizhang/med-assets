"""Exercise pointer-first review trees against a local Git and LFS fixture."""

import hashlib
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('materialize_tree', REPO / 'tools/materialize_tree.py')
assert spec and spec.loader
materializer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(materializer)


class MaterializeTreeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.repo = self.root / 'source'
        self.repo.mkdir()
        self.data = b'fixture LFS payload\0' * 15
        digest = hashlib.sha256(self.data).hexdigest()
        self.pointer = (f'version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\n'
                        f'size {len(self.data)}\n').encode()
        self.asset = self.repo / 'asset.bin'
        self.asset.write_bytes(self.pointer)
        self.git('init', '--quiet')
        self.git('add', 'asset.bin')
        self.git('commit', '--quiet', '-m', 'fixture')
        self.object = self.repo / '.git/lfs/objects' / digest[:2] / digest[2:4] / digest
        self.object.parent.mkdir(parents=True)
        self.object.write_bytes(self.data)

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Fixture',
                        '-c', 'user.email=fixture@example.invalid', '-c', 'commit.gpgsign=false',
                        '-c', 'core.hooksPath=/dev/null', *args], check=True)

    def test_default_leaves_pointer_and_hydration_preserves_inputs(self):
        pointers, hydrated = (self.root / name for name in ('pointers', 'hydrated'))
        materializer.materialize(self.repo, 'HEAD', pointers, [])
        materializer.materialize(self.repo, 'HEAD', hydrated, ['asset.bin'])
        self.assertEqual((pointers / 'asset.bin').read_bytes(), self.pointer)
        self.assertEqual((hydrated / 'asset.bin').read_bytes(), self.data)
        self.assertEqual(self.asset.read_bytes(), self.pointer)
        self.assertEqual(self.object.read_bytes(), self.data)

    def test_bad_hydration_never_publishes_the_tree(self):
        output = self.root / 'failed'
        for name in ('../source/asset.bin', str(self.asset)):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'regular path'):
                materializer.materialize(self.repo, 'HEAD', output, [name])
            self.assertFalse(output.exists())
        self.object.write_bytes(b'X' + self.data[1:])
        for missing in (False, True):
            if missing:
                self.object.unlink()
            with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, 'Missing exact local LFS object'):
                materializer.materialize(self.repo, 'HEAD', output, ['asset.bin'])
            self.assertFalse(output.exists())

    def test_failed_mac_clone_with_an_aliased_output_parent(self):
        alias = self.root / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)

        run = subprocess.run
        failed_copies = []

        def fail_clone(command, *args, **kwargs):
            if command[:2] == ['/bin/cp', '-c']:
                failed_copies.append(command[-1])
                command[-1].write_bytes(b'partial copy')
                return subprocess.CompletedProcess(command, 1)
            return run(command, *args, **kwargs)

        with patch.object(materializer.sys, 'platform', 'darwin'), patch.object(
            materializer.subprocess, 'run', side_effect=fail_clone,
        ):
            materializer.materialize(self.repo, 'HEAD', alias / 'hydrated', ['asset.bin'])
        self.assertEqual(len(failed_copies), 1)
        self.assertEqual((self.root / 'hydrated/asset.bin').read_bytes(), self.data)
        self.assertEqual(self.object.read_bytes(), self.data)
