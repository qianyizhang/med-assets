"""Make an independent copy of a local tree."""

import shutil
import subprocess
import sys
from pathlib import Path


def copy_tree(source: Path, target: Path, *, symlinks: bool = False) -> None:
    """Copy into a fresh path, sharing file blocks when macOS can clone them."""
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise NotADirectoryError(source)
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    if sys.platform == "darwin":
        # cp falls back to copying across volumes and on filesystems without cloning.
        flags = "-cRP" if symlinks else "-cRL"
        result = subprocess.run(["/bin/cp", flags, source, target.absolute()], capture_output=True)
        if result.returncode == 0:
            return
        if target.is_symlink():
            target.unlink()
        elif target.exists():
            shutil.rmtree(target)
    shutil.copytree(source, target, symlinks=symlinks)
