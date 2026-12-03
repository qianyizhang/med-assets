"""Record shape and paths shared by declaration and repository readers."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from med_assets.artifacts import source_path, unique_keys

from .blobs import safe_path
from .discovery import manifests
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
    "evidencePath",
}


def _package_path(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Expected a package-relative file path")
    relative = source_path(value)
    if re.match(r"^[a-zA-Z]:", relative):
        raise ValueError("Drive-qualified package path")
    return relative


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
        if "recovery" in document:
            raise AssetKitError(
                f"Recovery belongs on a source or export, outside the package envelope in {context}"
            )
    else:
        raise AssetKitError(f"Unsupported package schema version {version} in {context}")
    for asset in assets:
        asset_id = asset.get("assetId") if isinstance(asset, dict) else None
        if not isinstance(asset_id, str) or not asset_id.strip():
            raise AssetKitError(f"Missing assetId in package record: {context}")
    return version, assets


@dataclass(frozen=True)
class PackageOwners:
    """Locate assets in the supplied tree, including untracked package declarations."""

    repo: Path
    records: tuple[Path, ...] | None = None

    @cached_property
    def directories(self) -> dict[str, Path]:
        result = {}
        files = self.records if self.records is not None else manifests(self.repo, RECORD)
        for record in files:
            document = json.loads(record.read_bytes(), object_pairs_hook=unique_keys)
            _, assets = record_assets(document, record)
            for asset in assets:
                key = asset["assetId"]
                if key in result:
                    raise AssetKitError(
                        f"Duplicate asset {key} in {result[key] / RECORD} and {record}"
                    )
                result[key] = record.parent
        return result


@dataclass(frozen=True)
class PackagePaths:
    repo: Path
    owner: Path
    owners: frozenset[Path]
    catalog: PackageOwners | None = None

    @cached_property
    def asset_owners(self) -> PackageOwners:
        return self.catalog or PackageOwners(self.repo)

    def member(self, value: object) -> str:
        """Resolve an owned member or a file named within another explicit owner."""
        if not isinstance(value, dict):
            return self.relative(value)
        if set(value) == {"asset", "member"}:
            asset = value["asset"]
            if not isinstance(asset, str) or asset not in self.asset_owners.directories:
                raise AssetKitError(f"Unknown ancillary file owner {asset!r}")
            owner = self.asset_owners.directories[asset]
            return PackagePaths(self.repo, owner, self.owners, self.catalog).relative(
                value["member"]
            )
        if set(value) != {"owner", "member"}:
            raise AssetKitError(f"Expected owner and member in file locator: {value!r}")
        try:
            root = safe_path(self.repo, _package_path(value["owner"]))
        except (ValueError, RuntimeError, OSError) as exc:
            raise AssetKitError(f"Unsafe file locator owner {value['owner']!r}: {exc}") from exc
        for parent in (root, *root.parents):
            if parent in self.owners or (parent / RECORD).is_file():
                raise AssetKitError(f"Shared file locator enters governed package {parent}")
            if parent == self.repo:
                break
        return PackagePaths(self.repo, root, self.owners).relative(value["member"])

    def relative(self, value: object) -> str:
        try:
            relative = _package_path(value)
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

    def validate(
        self, value: object, *, field: str | None = None, parent: str | None = None
    ) -> None:
        """Check local file claims while leaving recovery and export locators intact."""
        if field in {"path", "sourcePath"} or field == "evidence" and not isinstance(value, list):
            if value is None:
                return
            shared_part_source = field == "sourcePath" and parent == "parts"
            if (
                shared_part_source
                or field == "evidence"
                or parent
                in {
                    "sources",
                    "evidence",
                    "recipeEvidence",
                }
            ):
                self.member(value)
            else:
                self.relative(value)
        elif field in _LOCAL_FIELDS - {"path", "evidence"} and value is not None:
            self.relative(value)
        elif isinstance(value, dict):
            for key, child in value.items():
                if key not in {"ref", "sourceRef", "exportRef", "recovery"}:
                    self.validate(child, field=key, parent=field or parent)
        elif isinstance(value, list):
            for child in value:
                self.validate(child, parent=field or parent)

    def frame(self, value: dict[str, Any]) -> dict[str, Any]:
        """Keep owned frame evidence relative and project shared evidence for existing readers."""
        evidence = value.get("evidence")
        return value | {"evidence": self.member(evidence)} if isinstance(evidence, dict) else value
