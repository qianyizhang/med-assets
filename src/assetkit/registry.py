"""Supply / authoring context: AssetRegistry, Asset aggregates, and per-part Provenance."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any, Self

from .blobs import normalize_path, safe_path
from .declarations import read_records
from .discovery import declarations
from .entities import (
    ASSET_KINDS,
    REGISTRATION_STATES,
    REVISION_STATUSES,
    Asset,
    BlenderToGlb,
    BytePin,
    CoordinateFrame,
    Export,
    ExportRef,
    GeometryVariant,
    Part,
    Provenance,
    RecordExportRef,
    ResolvedExport,
    Revision,
    RigChannel,
    SpatialFrame,
    VoxelGrid,
    _byte_pin,
    ref_byte_pin,
    scoped_whole_packed_export,
)
from .errors import AssetKitError
from .package_records import RECORD, PackageOwners, PackagePaths
from .vocab import ConceptGraph

__all__ = [
    "AssetRegistry",
    "ExportRef",
    "RecordExportRef",
    "VoxelGrid",
    "BlenderToGlb",
    "CoordinateFrame",
    "scoped_whole_packed_export",
    "SpatialFrame",
    "Provenance",
    "Part",
    "RigChannel",
    "Export",
    "GeometryVariant",
    "Revision",
    "Asset",
    "BytePin",
    "ResolvedExport",
    "ref_byte_pin",
    "ASSET_KINDS",
    "REVISION_STATUSES",
    "REGISTRATION_STATES",
]


@dataclass(frozen=True)
class AssetRegistry:
    """Owns all maintained Assets, Revisions, Exports, and Parts."""

    assets: tuple[Asset, ...] = ()
    _root: Path | None = field(default=None, repr=False, compare=False)
    _owners: frozenset[Path] = field(default_factory=frozenset, repr=False, compare=False)

    @classmethod
    def discover(
        cls, repo: Path, *, pending_record: tuple[str, dict[str, Any]] | None = None
    ) -> Self:
        """Read declared exports and locator shapes independently of delivery and payloads."""
        return cls._read(repo, declaration_only=True, pending_record=pending_record)

    @classmethod
    def load(
        cls,
        repo: Path,
        *,
        inspect_glbs: bool = False,
        pending_record: tuple[str, dict[str, Any]] | None = None,
        strict_exports: bool = False,
    ) -> Self:
        return cls._read(
            repo,
            declaration_only=False,
            inspect_glbs=inspect_glbs,
            pending_record=pending_record,
            strict_exports=strict_exports,
        )

    @classmethod
    def _read(
        cls,
        repo: Path,
        *,
        declaration_only: bool,
        inspect_glbs: bool = False,
        pending_record: tuple[str, dict[str, Any]] | None = None,
        strict_exports: bool = False,
    ) -> Self:
        root = repo.resolve()
        files = declarations(root, RECORD)
        owners = frozenset(path.parent for path in files)
        records, dependencies = read_records(
            root,
            files,
            owners,
            pending_record=pending_record,
            catalog=PackageOwners(root, tuple(files)),
            inspect_glbs=inspect_glbs,
            declaration_only=declaration_only,
            strict_exports=strict_exports,
        )
        registry = cls(tuple(records), root, owners)
        registry.validate()
        registry._require_inputs(dependencies)
        registry._require_variant_parts()
        return registry

    def _require_inputs(
        self, dependencies: Iterable[tuple[ExportRef, BytePin | None, str]]
    ) -> None:
        for ref, expected, context in dependencies:
            try:
                self.require_export(ref, expected=expected)
            except AssetKitError as exc:
                raise AssetKitError(
                    f"Unresolved export reference {ref.key} in {context}: {exc}"
                ) from exc

    def _require_variant_parts(self) -> None:
        for asset in self.assets:
            for revision in asset.revisions:
                variant = revision.geometry_variant
                if variant is None:
                    continue
                context = f"{asset.id}@{revision.id}"
                base = self.require_export(variant.ref)
                if (variant.ref.asset, variant.ref.revision) == (asset.id, revision.id):
                    raise AssetKitError(f"Geometry variant {context} refers to itself as its base")
                missing = set(variant.affected_parts) - {part.id for part in base.parts}
                if missing:
                    raise AssetKitError(
                        f"Unknown affected parts on {variant.ref.key} for {context}: "
                        + ", ".join(sorted(missing))
                    )

    @classmethod
    def load_records(cls, repo: Path, paths: Iterable[str]) -> Self:
        """Read selected records, using declaration discovery for cross-package inputs."""
        paths = tuple(dict.fromkeys(paths))
        records = tuple(safe_path(repo, path) for path in paths)
        if any(path.name != RECORD for path in records):
            raise AssetKitError("Expected package-owned asset.record.json paths")
        owners = frozenset(path.parent for path in records)
        assets, dependencies = read_records(
            repo.resolve(), records, owners, inspect_glbs=False, observe_payloads=False
        )
        registry = cls(tuple(assets), repo.resolve(), owners)
        registry.validate()
        if dependencies:
            cls.discover(repo)._require_inputs(dependencies)
        return registry

    @cached_property
    def _assets_by_id(self) -> dict[str, Asset]:
        assets: dict[str, Asset] = {}
        for asset in self.assets:
            if previous := assets.get(asset.id):
                raise AssetKitError(
                    f"Duplicate asset id {asset.id!r}: {previous.source_manifest} and {asset.source_manifest}"
                )
            assets[asset.id] = asset
        return assets

    @cached_property
    def _exports_by_key(self) -> dict[tuple[str, str, str], tuple[Asset, Revision, Export]]:
        exports: dict[tuple[str, str, str], tuple[Asset, Revision, Export]] = {}
        for asset, revision, export in self.iter_exports():
            key = asset.id, revision.id, export.id
            if key in exports:
                raise AssetKitError(f"Duplicate export id {asset.id}@{revision.id}:{export.id}")
            exports[key] = asset, revision, export
        return exports

    def validate(self, vocab: ConceptGraph | None = None) -> list[str]:
        warnings: list[str] = []
        known_concepts = vocab.ids if vocab is not None else set()
        for asset in self._assets_by_id.values():
            asset.validate_invariants()
            if known_concepts:
                for cid in asset.concepts:
                    if cid not in known_concepts:
                        warnings.append(f"Asset '{asset.id}' references undeclared concept '{cid}'")
        return warnings

    def validate_maintenance(self, selected_paths: set[str]) -> None:
        """Require a named reason for each additional maintained revision in a lineage."""
        for asset in self.assets:
            if asset.package_schema != 2:
                continue
            maintained = {r.id for r in asset.revisions if r.status == "maintained"}
            if (maintained and asset.default_revision not in maintained) or (
                not maintained and asset.default_revision is not None
            ):
                raise AssetKitError(
                    f"{asset.id} requires exactly one maintained defaultRevision when maintained"
                )
            for rev in asset.revisions:
                if (
                    rev.status == "retained"
                    or (rev.status == "maintained" and rev.id != asset.default_revision)
                ) and not rev.retention_reason:
                    raise AssetKitError(
                        f"Additional maintained or retained revisions require a retention reason: {asset.id}@{rev.id}"
                    )
                if rev.status != "maintained" and any(
                    e.path in selected_paths for e in rev.exports
                ):
                    raise AssetKitError(
                        f"Teaching selection must be maintained: {asset.id}@{rev.id}"
                    )

    def get(self, asset_id: str) -> Asset | None:
        return self._assets_by_id.get(asset_id)

    def resolve_export(
        self, asset_id: str, revision_id: str, export_id: str
    ) -> tuple[Asset, Revision, Export] | None:
        return self._exports_by_key.get((asset_id, revision_id, export_id))

    @property
    def repository_root(self) -> Path:
        if self._root is None:
            raise AssetKitError("Registry has no repository root")
        return self._root

    def require_export(self, ref: ExportRef, *, expected: BytePin | None = None) -> ResolvedExport:
        """Bind an exact consumer pin to a declared export without opening payload bytes."""
        resolved = self.resolve_export(ref.asset, ref.revision, ref.export)
        if resolved is None or resolved[0].source_manifest is None:
            raise AssetKitError(f"Unknown declared export: {ref.key}")
        asset, revision, export = resolved
        if export.sha256 is None or export.bytes is None:
            raise AssetKitError(
                f"Incomplete byte pin for {ref.key}: {export.sha256!r}, {export.bytes!r}"
            )
        pin = _byte_pin(ref.key, export.sha256, export.bytes)
        if expected is not None and expected != pin:
            raise AssetKitError(
                f"Conflicting byte pin for {ref.key}: expected {expected}, declared {pin}"
            )
        local_path = None
        if export.path:
            root = self._root
            if root is None:
                raise AssetKitError(f"Missing package root for {ref.key}")
            try:
                local_path = safe_path(root, export.path)
                PackagePaths(root, root / asset.owner_dir, self._owners).check_owner(local_path)
            except (ValueError, RuntimeError, OSError) as exc:
                raise AssetKitError(f"Unsupported package layout for {ref.key}: {exc}") from exc
        if local_path is None and export.recovery is None:
            raise AssetKitError(f"Missing locator for {ref.key}")
        return ResolvedExport(
            ref,
            pin,
            local_path,
            export.recovery,
            export.frame or revision.frame,
            export.voxel_grid,
            export.parts,
            revision.provenance,
        )

    def require_record_export(self, ref: RecordExportRef) -> tuple[Asset, Revision, Export]:
        """Resolve an export and require the package record named by its reader."""
        key = f"{ref.asset}@{ref.revision}:{ref.export}"
        resolved = self.resolve_export(ref.asset, ref.revision, ref.export)
        if resolved is None:
            raise AssetKitError(f"Unknown package export: {key}")
        if resolved[0].source_manifest != normalize_path(ref.record):
            raise AssetKitError(f"Package export {key} is outside its declared record {ref.record}")
        return resolved

    def require_voxel_export(
        self, ref: ExportRef, grid: VoxelGrid, *, sweep: str | None = None
    ) -> Export:
        """Resolve a pinned export that can be placed directly on the requested grid."""
        key = f"{ref.asset}@{ref.revision}:{ref.export}"
        resolved = self.resolve_export(ref.asset, ref.revision, ref.export)
        if resolved is None:
            raise AssetKitError(f"Unknown scene export: {key}")
        export = resolved[2]
        if export.frame is not None and export.frame.convention != "voxel-index":
            raise AssetKitError(f"Incompatible coordinate convention for voxel placement: {key}")
        if export.frame is not None:
            export.frame.require_voxel_sweep(sweep)
        if export.voxel_grid is None:
            raise AssetKitError(f"Missing voxel grid for {key}")
        if export.voxel_grid != grid:
            raise AssetKitError(
                f"Incompatible voxel grid for {key}: expected {grid.to_dict()}, "
                f"got {export.voxel_grid.to_dict()}"
            )
        return export

    def iter_exports(self) -> tuple[tuple[Asset, Revision, Export], ...]:
        return tuple(
            (asset, rev, exp)
            for asset in self.assets
            for rev in asset.revisions
            for exp in rev.exports
        )

    def match_target(self, target: str) -> tuple[set[str], set[str]]:
        """Return (matched_asset_ids, matched_export_paths) for an asset id, key, or path."""
        matched_assets: set[str] = set()
        matched_paths: set[str] = set()
        for asset in self.assets:
            if target in {asset.id, asset.owner_dir}:
                matched_assets.add(asset.id)
            for rev in asset.revisions:
                for exp in rev.exports:
                    export_key = f"{asset.id}@{rev.id}:{exp.id}"
                    if target in {asset.id, asset.owner_dir, export_key, exp.path}:
                        matched_assets.add(asset.id)
                        matched_paths.add(exp.path)
        return matched_assets, matched_paths

    def counts(self) -> dict[str, int]:
        return {
            "assets": len(self.assets),
            "revisions": sum(len(a.revisions) for a in self.assets),
            "exports": sum(len(r.exports) for a in self.assets for r in a.revisions),
            "parts": sum(len(e.parts) for a in self.assets for r in a.revisions for e in r.exports),
        }

    def to_dict(self) -> list[dict[str, Any]]:
        return [a.to_dict() for a in self.assets]
