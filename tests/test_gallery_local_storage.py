"""Verify private npm cache clones and recovery using synthetic packages."""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / 'sites/anatomy-gallery/tools'
spec = importlib.util.spec_from_file_location('gallery_bootstrap', TOOLS / 'bootstrap.py')
assert spec and spec.loader
bootstrap = importlib.util.module_from_spec(spec)
with patch.object(sys, 'path', [str(TOOLS), *sys.path]):
    spec.loader.exec_module(bootstrap)


class GalleryLocalStorageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.cache = self.root / 'cache'
        self.installs = 0

    def project(self, name):
        project = self.root / name
        project.mkdir()
        (project / 'package-lock.json').write_text('{}')
        return project

    def npm(self, command, *, cwd, check):
        self.assertEqual(command, ['npm', 'ci', '--no-audit', '--no-fund', '--offline'])
        self.installs += 1
        package = cwd / 'node_modules/fixture'
        package.mkdir(parents=True)
        (package / 'index.js').write_text('export {};')
        (package.parent / 'entry').symlink_to('fixture/index.js')

    def install(self, project, cache):
        # Keep actual file copies and symlinks. Only npm and its version probe are substituted.
        original = subprocess.run

        def run(command, *args, **kwargs):
            if command[:2] == ['npm', 'ci']:
                return self.npm(command, **kwargs)
            return original(command, *args, **kwargs)

        with (
            patch.object(bootstrap.subprocess, 'check_output', side_effect=[b'node platform', b'npm version']),
            patch.object(bootstrap.subprocess, 'run', side_effect=run),
        ):
            bootstrap.install_dependencies(project, cache, offline=True)

    def test_build_clone_is_private_and_corrupt_or_missing_seed_reinstalls(self):
        one = self.project('one')
        self.install(one, self.cache)
        seed, = self.cache.iterdir()
        package = seed / 'fixture/index.js'
        (one / 'node_modules/fixture/index.js').write_text('local edit')
        two = self.project('two')
        self.install(two, self.cache)
        self.assertEqual(package.read_text(), 'export {};')
        self.assertEqual((two / 'node_modules/entry').readlink().as_posix(), 'fixture/index.js')
        self.assertEqual((two / 'node_modules/entry').read_text(), 'export {};')
        self.assertEqual(self.installs, 1)

        package.write_text('corrupted')
        self.install(self.project('three'), self.cache)
        self.assertEqual(package.read_text(), 'export {};')
        shutil.rmtree(seed)
        self.install(self.project('four'), self.cache)
        self.assertEqual(package.read_text(), 'export {};')
        self.assertEqual(self.installs, 3)

    def test_seed_that_disappears_during_copy_reinstalls(self):
        self.install(self.project('one'), self.cache)
        seed, = self.cache.iterdir()
        copy = bootstrap.copy_tree

        def disappear(source, output, **options):
            if source == seed:
                shutil.rmtree(seed)
                output.mkdir()
                raise FileNotFoundError(seed)
            copy(source, output, **options)

        with patch.object(bootstrap, 'copy_tree', side_effect=disappear):
            two = self.project('two')
            self.install(two, self.cache)
        self.assertEqual((two / 'node_modules/entry').read_text(), 'export {};')
        self.assertEqual(self.installs, 2)

    def test_linked_cache_root_and_seed_are_refused(self):
        self.install(self.project('one'), self.cache)
        root_alias = self.root / 'linked'
        root_alias.symlink_to(self.cache, target_is_directory=True)
        if sys.platform == 'darwin' and self.root.is_relative_to('/private/var'):
            self.assertEqual(bootstrap.cache_path(Path('/') / self.cache.relative_to('/private')), self.cache)
            root_alias = Path('/') / root_alias.relative_to('/private')
        with self.assertRaisesRegex(ValueError, 'Linked Gallery build cache'):
            self.install(self.project('two'), root_alias)
        seed, = self.cache.iterdir()
        elsewhere = self.root / 'elsewhere'
        seed.rename(elsewhere)
        seed.symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Linked Gallery dependency cache'):
            self.install(self.project('three'), self.cache)

    def test_cross_volume_fallback_clears_partial_clone(self):
        source = self.root / 'source'
        source.mkdir()
        (source / 'artifact').write_text('complete')
        (source / 'link').symlink_to('artifact')
        output = self.root / 'output'

        def fail_clone(command, **kwargs):
            self.assertEqual(command[:2], ['/bin/cp', '-cRP'])
            output.mkdir()
            (output / 'partial').touch()
            return subprocess.CompletedProcess(command, 1)

        with patch.object(bootstrap.sys, 'platform', 'darwin'), patch.object(
            bootstrap.subprocess, 'run', side_effect=fail_clone,
        ):
            bootstrap.copy_tree(source, output, symlinks=True)
        self.assertFalse((output / 'partial').exists())
        self.assertEqual((output / 'link').read_text(), 'complete')
        self.assertTrue((output / 'link').is_symlink())

    def test_clean_bootstrap_bypasses_both_caches(self):
        site = self.project('site')
        seed = site / 'app/src/data.json'
        seed.parent.mkdir(parents=True)
        seed.touch()
        viewer = self.project('viewer')
        output = self.root / 'output'

        def prepare(site, source, project, viewer, **options):
            self.assertFalse(options['use_pack_cache'])
            (project / 'dist').mkdir(parents=True)
            (project / 'dist/index.html').touch()

        with (
            patch.object(bootstrap, 'prepare', side_effect=prepare),
            patch.object(bootstrap, 'build_cache', side_effect=AssertionError('cache opened')),
            patch.object(bootstrap, 'install_dependencies') as install,
            patch.object(bootstrap.subprocess, 'run'),
        ):
            bootstrap.bootstrap(site, output, selection='candidate', source=site, viewer_inputs=viewer,
                                offline=True, clean_build=True)
        self.assertIsNone(install.call_args.args[1])
        self.assertTrue((output / 'dist/index.html').is_file())
