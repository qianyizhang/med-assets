"""Find package-owned declarations without descending into excluded directory trees."""

from pathlib import Path

SKIP_DIRS = frozenset(
    {
        ".git",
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

# These owners use assets.json for downstream catalogs. Their packages still use
# asset.record.json, which can be discovered in any non-excluded directory.
_CATALOG_ROOTS = frozenset({"lessons", "reviews", "sites", "transport"})


def declarations(repo: Path, *names: str) -> list[Path]:
    """Walk once, applying exclusions below the supplied root."""
    matches = []
    for directory, subdirs, files in repo.walk(follow_symlinks=False):
        subdirs[:] = [child for child in subdirs if child not in SKIP_DIRS]
        matches.extend(
            directory / name
            for name in names
            if name in files
            and not (directory / name).is_symlink()
            and not (
                name == "assets.json"
                and (directory / name).relative_to(repo).parts[0] in _CATALOG_ROOTS
            )
        )
    return sorted(matches)


def manifests(repo: Path, name: str) -> list[Path]:
    return declarations(repo, name)
