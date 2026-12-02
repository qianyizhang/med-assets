"""Restore verified Gallery inputs and build a fresh candidate or published rehearsal."""

import argparse
import fcntl
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from framework import (
    SITE,
    build_cache,
    cache_path,
    prepare,
    prepare_published,
    read_seed,
    verified_framework_revision,
)
from gallery_runtime import restore_viewer
from med_assets.artifacts import verify_bytes
from med_assets.copy_tree import copy_tree
from restore_snapshot import restore


def present(path):
    return path.exists() or path.is_symlink()


def restore_backup(site, backup, scratch, *, framework=None, seed=None):
    if backup is None:
        raise ValueError('Missing framework or Survey seed. Supply the frozen recovery ZIP with --backup.')
    resource = json.loads((site / 'framework.lock.json').read_text())['backup']
    with backup.open('rb') as handle:
        raw = verify_bytes(handle.read(resource['bytes'] + 1), {**resource, 'path': backup.name})
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if framework is not None:
            bundle = scratch / 'framework.bundle'
            bundle.write_bytes(archive.read('model-survey-backup/framework.bundle'))
            with tempfile.TemporaryDirectory(prefix='gallery-framework-', dir=framework.parent) as temp:
                recovered = Path(temp) / 'framework'
                subprocess.run(['git', 'clone', '--no-checkout', '--quiet', str(bundle), str(recovered)], check=True)
                verified_framework_revision(site, recovered)
                if present(framework):
                    raise ValueError('Framework recovery cache appeared during restore. Retry the build.')
                recovered.rename(framework)
        if seed is not None:
            archived_seed = scratch / 'archived-seed.json'
            archived_seed.write_bytes(archive.read('model-survey-backup/app/src/data.json'))
            restore(archived_seed, seed, site=site)


DEPENDENCY_RECEIPT = '.gallery-dependencies.sha256'


def dependency_digest(tree):
    digest = hashlib.sha256()
    for path in sorted(tree.rglob('*')):
        if path == tree / DEPENDENCY_RECEIPT:
            continue
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            identity = ['link', os.readlink(path)]
        elif stat.S_ISDIR(mode):
            identity = ['directory']
        elif stat.S_ISREG(mode):
            with path.open('rb') as content:
                identity = ['file', mode & 0o111, hashlib.file_digest(content, 'sha256').hexdigest()]
        else:
            raise ValueError(f'Unexpected Gallery dependency entry: {path}')
        digest.update(json.dumps([path.relative_to(tree).as_posix(), *identity]).encode() + b'\n')
    return digest.hexdigest()


def restore_dependencies(seed, installed):
    receipt = seed / DEPENDENCY_RECEIPT
    try:
        if not receipt.is_symlink() and receipt.is_file():
            expected = receipt.read_text().strip()
            copy_tree(seed, installed, symlinks=True)
            if dependency_digest(installed) == expected:
                (installed / DEPENDENCY_RECEIPT).unlink()
                return True
    except (OSError, ValueError):
        # The disposable seed may have been damaged or removed since its last use.
        pass
    if installed.exists():
        shutil.rmtree(installed)
    return False


def install_dependencies(project, cache, *, offline):
    command = ['npm', 'ci', '--no-audit', '--no-fund', *(['--offline'] if offline else [])]
    if cache is None:
        subprocess.run(command, cwd=project, check=True)
        return

    toolchain = subprocess.check_output(['node', '-p',
        'JSON.stringify([process.version,process.platform,process.arch])'], cwd=project)
    npm_version = subprocess.check_output(['npm', '--version'], cwd=project)
    identity = hashlib.sha256(toolchain + npm_version)
    for name in ('package.json', 'package-lock.json', '.npmrc'):
        contents = project / name
        if contents.is_file():
            identity.update(name.encode() + hashlib.sha256(contents.read_bytes()).digest())
    cache = cache_path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    installed = project / 'node_modules'
    seed = cache / identity.hexdigest()
    descriptor = os.open(cache, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        if seed.is_symlink():
            raise ValueError('Linked Gallery dependency cache.')
        if seed.is_dir():
            # Vite can write into node_modules. Verify the exact private copy the build will use.
            if restore_dependencies(seed, installed):
                return
            try:
                shutil.rmtree(seed)
            except FileNotFoundError:
                pass
        elif seed.exists():
            seed.unlink()
        subprocess.run(command, cwd=project, check=True)
        if not installed.is_dir():
            return
        with tempfile.TemporaryDirectory(prefix='.install-', dir=cache) as temporary:
            staged = Path(temporary) / 'node_modules'
            copy_tree(installed, staged, symlinks=True)
            (staged / DEPENDENCY_RECEIPT).write_text(dependency_digest(staged) + '\n')
            staged.rename(seed)
    finally:
        os.close(descriptor)


def bootstrap(site, output, *, selection, source=None, seed_input=None,
              viewer_inputs=None, backup=None, offline=False, clean_build=False, exterior_pilot=None):
    if exterior_pilot and selection != 'candidate':
        raise ValueError('The exterior pilot requires candidate selection.')
    if present(output):
        raise ValueError('Output already exists; choose a fresh build directory.')
    if selection == 'published' and source is None:
        raise ValueError('Published rehearsal needs --source pointing to the exact Site Git checkout.')

    output.parent.mkdir(parents=True, exist_ok=True)
    cache = site / '.local/bootstrap'
    with tempfile.TemporaryDirectory(prefix='gallery-build-', dir=output.parent) as temporary:
        scratch = Path(temporary)
        source_recovery = None
        if source is None:
            source = site / '.local/publication'
            if not present(source):
                source = cache / 'framework'
                if not present(source):
                    source_recovery = source
        seed_recovery = None
        if seed_input is None:
            seed = site / 'app/src/data.json'
            if not present(seed):
                seed = cache / 'data.json'
                if not present(seed):
                    seed_recovery = seed
        else:
            seed = scratch / 'data.json'
            restore(seed_input, seed, site=site)
        if source_recovery is not None or seed_recovery is not None:
            cache.mkdir(parents=True, exist_ok=True)
            restore_backup(site, backup, scratch, framework=source_recovery, seed=seed_recovery)

        project = scratch / 'app'
        if selection == 'published':
            prepare_published(site, source, project, seed_path=seed)
        else:
            inputs = site / '.local/recovery/viewer-inputs' if viewer_inputs is None else viewer_inputs
            if not present(inputs):
                if offline:
                    raise ValueError('Missing pinned viewer inputs in offline mode. Run without --offline to restore them.')
                # Resolve local prerequisites before downloading viewer inputs.
                verified_framework_revision(site, source)
                reference = json.loads((site / 'snapshot-reference.json').read_text())
                read_seed(site, reference, seed)
                restore_viewer(site, inputs)
            prepare(site, source, project, inputs, seed_path=seed, offline=offline, use_pack_cache=not clean_build, exterior_pilot=exterior_pilot)

        dependency_cache = None if clean_build else build_cache(site) / 'npm'
        install_dependencies(project, dependency_cache, offline=offline)
        subprocess.run(['npm', 'run', 'build'], cwd=project, check=True)
        if not (project / 'dist/index.html').is_file():
            raise ValueError('Gallery build did not produce dist/index.html.')
        if selection == 'candidate':
            subprocess.run(['node', str(site / 'tools/pack_gallery.mjs'), str(project), '--finish'],
                           check=True)
        if present(output):
            raise ValueError('Output was created meanwhile; refusing to replace it.')
        project.rename(output)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', choices=('candidate', 'published'), default='candidate')
    parser.add_argument('--output', type=Path, required=True, help='Fresh directory for the built app')
    parser.add_argument('--source', type=Path, help='Local Git repository holding the pinned framework or exact publication')
    parser.add_argument('--viewer-inputs', type=Path, help='Pinned viewer input directory for the candidate')
    parser.add_argument('--seed', type=Path, help='Verified source seed or immutable snapshot')
    parser.add_argument('--backup', type=Path, help='Frozen ZIP from framework.lock.json for missing framework or seed')
    parser.add_argument('--offline', action='store_true', help='Use verified local inputs and populated npm and uv caches')
    parser.add_argument('--clean-build', action='store_true', help='Run an independent seal and npm ci.')
    parser.add_argument('--exterior-pilot', type=Path, metavar='FIELDS', help='Build RGC-007 using the replayed exterior fields')
    args = parser.parse_args()
    if args.selection == 'published' and args.viewer_inputs is not None:
        parser.error('--viewer-inputs applies to the candidate build.')
    try:
        result = bootstrap(SITE, args.output, selection=args.selection, source=args.source,
                           seed_input=args.seed, viewer_inputs=args.viewer_inputs, backup=args.backup,
                           offline=args.offline, clean_build=args.clean_build, exterior_pilot=args.exterior_pilot)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        parser.exit(1, f'Gallery bootstrap failed: {error}\n')
    print(f'Built Anatomy Gallery {args.selection}: {result}')
