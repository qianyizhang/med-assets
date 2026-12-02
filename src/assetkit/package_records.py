"""Record shape and paths shared by declaration and repository readers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from med_assets.artifacts import source_path

from .blobs import safe_path
from .errors import AssetKitError

RECORD = "asset.record.json"
ASSET_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*:[a-z0-9]+(?:-[a-z0-9]+)*:[a-z0-9]+(?:-[a-z0-9]+)*")
_LOCAL_FIELDS = {
    "path",
    "localPath",
    "sourcePath",
    "exportPath",
    "recipe",
    "evidence",
    "transformEvidence",
}


def record_assets(document: object, context: Path | str) -> tuple[int, list[dict[str, Any]]]:
    if (
        not isinstance(document, dict)
        or type(version := document.get("schemaVersion", 1)) is not int
    ):
        raise AssetKitError(f"Expected an AssetKit package record in {context}")
    if version == 1:
        assets = [document]
    elif version == 2:
        assets = document.get("assets")
        if "assetId" in document or not isinstance(assets, list) or not assets:
            raise AssetKitError(
                f"Schema v2 requires nonempty assets and forbids top-level assetId in {context}"
            )
    else:
        raise AssetKitError(f"Unsupported package schema version {version} in {context}")
    for asset in assets:
        asset_id = asset.get("assetId") if isinstance(asset, dict) else None
        if not isinstance(asset_id, str) or not asset_id.strip():
            raise AssetKitError(f"Missing assetId in package record: {context}")
    return version, assets


@dataclass(frozen=True)
class PackagePaths:
    repo: Path
    owner: Path
    owners: frozenset[Path]

    def relative(self, value: object) -> str:
        try:
            if not isinstance(value, str):
                raise ValueError("Expected a package-relative file path")
            relative = source_path(value)
            if re.match(r"^[a-zA-Z]:", relative):
                raise ValueError("Drive-qualified package path")
            path = self.owner / relative
            repo_relative = path.relative_to(self.repo).as_posix()
            safe_path(self.repo, repo_relative)
            self.check_owner(path)
        except (ValueError, RuntimeError, OSError) as exc:
            raise AssetKitError(f"Unsafe package path {value!r} in {self.owner}: {exc}") from exc
        return repo_relative

    def check_owner(self, path: Path) -> None:
        if not path.is_relative_to(self.owner) or path == self.owner:
            raise AssetKitError(f"Path {path} is outside its owner {self.owner}")
        for parent in (path, *path.parents):
            if parent == self.owner:
                break
            if parent in self.owners or (
                (record := parent / RECORD).is_file() and not record.is_symlink()
            ):
                raise AssetKitError(f"Path {path} belongs to nested package {parent}")

    def validate(self, value: object, *, path_field: bool = False) -> None:
        """Check local file claims while leaving recovery and export locators intact."""
        if isinstance(value, dict):
            for key, child in value.items():
                if key not in {"ref", "sourceRef", "exportRef", "recovery"}:
                    self.validate(child, path_field=key in _LOCAL_FIELDS)
        elif isinstance(value, list):
            for child in value:
                self.validate(child, path_field=path_field)
        elif path_field and value is not None:
            self.relative(value)
