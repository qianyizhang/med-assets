#!/usr/bin/env python3
"""Extract an isolated, pointer-first review tree with optional exact LFS inputs."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from hashlib import file_digest
from pathlib import Path

POINTER = re.compile(
    rb"version https://git-lfs.github.com/spec/v1\noid sha256:([a-f0-9]{64})\nsize (\d+)\n"
)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def matches(path, digest, size):
    if path.resolve() != path or not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest() == digest


def hydrate(repo, tree, lfs, relative):
    name = Path(relative)
    target = tree / name
    if (
        name.is_absolute()
        or ".." in name.parts
        or target.resolve() != target
        or not target.is_file()
    ):
        raise ValueError(f"Expected a regular path in the review tree: {relative}")
    if target.stat().st_size > 160:
        return
    with target.open("rb") as pointer:
        claim = POINTER.fullmatch(pointer.read(160))
    if not claim:
        return
    digest = claim[1].decode()
    size = int(claim[2])
    object_path = lfs / digest[:2] / digest[2:4] / digest
    for source in (object_path, repo / name):
        if matches(source, digest, size):
            target.unlink()
            if sys.platform == "darwin":
                clone = subprocess.run(
                    ["/bin/cp", "-c", source, target],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if clone.returncode != 0:
                    target.unlink(missing_ok=True)
                    shutil.copyfile(source, target)
            else:
                shutil.copyfile(source, target)
            if not matches(target, digest, size):
                raise ValueError(f"Hydrated input changed while copying: {relative}")
            return
    raise ValueError(f"Missing exact local LFS object for {relative}: {digest}")


def materialize(repo, revision, output, hydrate_paths):
    repo = repo.resolve()
    output = output.parent.resolve() / output.name
    if output.exists() or output.is_symlink():
        raise ValueError(f"Choose a fresh review tree: {output}")
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}")
    lfs = Path(
        git(repo, "rev-parse", "--path-format=absolute", "--git-path", "lfs/objects")
    ).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".review-tree-", dir=output.parent) as tmp:
        tree = Path(tmp).resolve() / "tree"
        tree.mkdir()
        # Archive can run LFS smudge filters, even without a checkout.
        env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
        with subprocess.Popen(
            ["git", "-C", str(repo), "archive", commit], stdout=subprocess.PIPE, env=env
        ) as process:
            with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
                archive.extractall(tree, filter="data")
            if process.wait() != 0:
                raise ValueError(f"Git archive failed for {commit}")
        for relative in dict.fromkeys(hydrate_paths):
            hydrate(repo, tree, lfs, relative)
        if output.exists() or output.is_symlink():
            raise ValueError(f"Review tree appeared while materializing: {output}")
        tree.rename(output)
    return commit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("output", type=Path)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--hydrate",
        action="append",
        default=[],
        metavar="PATH",
        help="Hydrate this repository-relative file from exact local bytes.",
    )
    args = parser.parse_args()
    try:
        commit = materialize(
            args.repo.resolve(), args.revision, args.output.absolute(), args.hydrate
        )
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as exc:
        parser.exit(1, f"Review tree failed: {exc}\n")
    print(f"Materialized {commit} at {args.output}")


if __name__ == "__main__":
    main()
