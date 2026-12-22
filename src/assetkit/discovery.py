"""Find package-owned declarations without descending into excluded directory trees."""

from pathlib import Path

SKIP_DIRS = frozenset(
    {
        ".git",
        ".cache",
        ".venv",
        ".artifacts",
        ".local",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "node_modules",
        "__pycache__",
        "src",
        "tests",
        "fixtures",
        "__fixtures__",
        "build",
        "dist",
        "out",
    }
)


def declarations(repo: Path, *names: str) -> list[Path]:
    """Walk once, applying exclusions below the supplied root."""
    matches = []
    for directory, subdirs, files in repo.walk(follow_symlinks=False):
        subdirs[:] = [child for child in subdirs if child not in SKIP_DIRS]
        matches.extend(
            directory / name
            for name in names
            if name in files and not (directory / name).is_symlink()
        )
    return sorted(matches)


def manifests(repo: Path, name: str) -> list[Path]:
    return declarations(repo, name)
