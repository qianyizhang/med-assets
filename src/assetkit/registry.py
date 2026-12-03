"""Supply / authoring context: AssetRegistry, Asset aggregates, and per-part Provenance."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import Field, FiniteFloat, PositiveInt, model_validator

from med_assets.artifacts import unique_keys

from .blobs import HEX64, inspect_mesh, normalize_path, safe_path, verify
from .discovery import SKIP_DIRS, declarations
from .errors import AssetKitError
from .models import AssetModel
from .package_records import RECORD, PackageOwners, PackagePaths, record_assets
from .recovery import (
    CollectionRecovery,
    GalleryRecovery,
    RecoveryLocator,
    parse_recovery,
    record_recoveries,
)
from .vocab import ConceptGraph

ASSET_KINDS = frozenset({"model", "assembly", "diagram", "rig", "generator", "detail"})
REVISION_STATUSES = frozenset({"provisional", "active", "deprecated", "retired"})
REGISTRATION_STATES = frozenset(
    {"native", "registered", "fitted", "illustrative", "synthetic", "unknown"}
)
MODEL_EXTS = frozenset({".glb", ".gltf", ".blend", ".svg", ".obj", ".stl"})
MANIFEST_VERSION = 1


class ExportRef(AssetModel):
    """An exact export identity declared by a downstream owner."""

    asset: str
    revision: str
    export: str

    @property
    def key(self) -> str:
        return f"{self.asset}@{self.revision}:{self.export}"

    @classmethod
    def from_json(cls, value: object, *, context: str) -> Self:
        try:
            ref = cls.model_validate(value)
            if not all(field.strip() for field in (ref.asset, ref.revision, ref.export)):
                raise ValueError("Export reference IDs must be nonempty")
            return ref
        except ValueError as exc:
            raise AssetKitError(f"Invalid export reference {value!r} in {context}: {exc}") from exc


class RecordExportRef(ExportRef):
    """An exact export reference with its package record for targeted reads."""

    record: str


class VoxelGrid(AssetModel):
    """Voxel-index coordinates with a case-bound affine into RAS millimetres."""

    case: str
    shape: tuple[PositiveInt, PositiveInt, PositiveInt]
    ras_mm_from_voxel: tuple[
        tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat],
        tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat],
        tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat],
        tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat],
    ]


FrameConvention = Literal[
    "glb-y-up-m",
    "voxel-index",
    "authored-sweep",
    "packed-mesh-mm",
    "blender-z-up-m",
    "blender-z-up-bu",
    "tool-probe-m",
    "unverified-frame",
]

AUTHORED_SWEEP_AXES = ("right-handed", "+X right", "+Y anterior", "+Z superior")


class BlenderToGlb(AssetModel):
    """Uniform physical scale and the standard Blender-to-glTF world-axis mapping."""

    metres_per_unit: float = Field(gt=0, allow_inf_nan=False, strict=True)
    axes: tuple[Literal["+X"], Literal["+Z"], Literal["-Y"]]


class CoordinateFrame(AssetModel):
    """Stored coordinates and placement. A sweep scope leaves the case affine unchanged."""

    convention: FrameConvention
    units: str | None = None
    axes: tuple[str, ...] = ()
    evidence: str | None = None
    unresolved: str | None = None
    blender_to_glb: BlenderToGlb | None = None
    case: str | None = None
    sweep: str | None = None
    sweeps: tuple[str, ...] | None = Field(default=None, min_length=2)
    slot: str | None = Field(default=None, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    millimetres_per_unit: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)

    @model_validator(mode="after")
    def _check_convention(self) -> CoordinateFrame:
        if self.convention == "blender-z-up-bu":
            if self.units != "BU" or self.blender_to_glb is None:
                raise ValueError(
                    "A Blender-unit frame needs BU units and a Blender-to-GLB transform"
                )
        elif self.blender_to_glb is not None:
            raise ValueError("The Blender-to-GLB transform belongs to a blender-z-up-bu frame")
        if self.convention == "packed-mesh-mm" and (
            self.units != "mm"
            or len(self.axes) != 4
            or self.axes[0] not in {"right-handed", "left-handed"}
            or any(
                not axis.startswith(f"+{name} ") or not axis[3:].strip()
                for axis, name in zip(self.axes[1:], "XYZ", strict=True)
            )
        ):
            raise ValueError(
                "A packed millimetre mesh needs a handedness and three positive axis directions"
            )
        if self.convention == "authored-sweep":
            if self.units != "scene-unit" or self.axes != AUTHORED_SWEEP_AXES:
                raise ValueError(
                    "An authored sweep frame needs scene units and right-handed RAS axes"
                )
            if not self.case or not self.case.strip() or self.millimetres_per_unit is None:
                raise ValueError("An authored sweep frame needs a case and millimetres per unit")
            if self.sweep is not None and not self.sweep.strip():
                raise ValueError("An authored sweep placement needs a non-empty route")
        else:
            if self.case is not None or self.millimetres_per_unit is not None:
                raise ValueError("Case and scale belong to an authored sweep frame")
            if self.sweep is not None and (
                self.convention != "voxel-index" or not self.sweep.strip()
            ):
                raise ValueError("A voxel-index sweep fit needs an exact non-empty route")
        if self.sweeps is not None and (
            self.convention != "voxel-index"
            or self.sweep is not None
            or len(set(self.sweeps)) != len(self.sweeps)
            or any(not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) for name in self.sweeps)
        ):
            raise ValueError("A voxel sweep list needs distinct route IDs and no singular route")
        if self.slot is not None and not self.voxel_sweep_scope:
            raise ValueError("An exact voxel slot needs a scoped voxel-index sweep frame")
        return self

    @property
    def voxel_sweep_scope(self) -> tuple[str, ...]:
        if self.convention != "voxel-index":
            return ()
        return self.sweeps or ((self.sweep,) if self.sweep is not None else ())

    def require_voxel_sweep(self, sweep: str | None) -> None:
        allowed = self.voxel_sweep_scope
        if allowed and sweep not in allowed:
            expected = repr(self.sweep) if self.sweep is not None else repr(allowed)
            raise AssetKitError(
                f"Voxel placement requires an export scoped to that sweep: expected {expected}, got {sweep!r}"
            )


def scoped_whole_packed_export(
    path: str, frame: CoordinateFrame | None, part_ids: Sequence[str]
) -> bool:
    """Select an anonymous packed mesh by its explicitly declared whole part."""
    if frame is None:
        return False
    if frame.convention == "packed-mesh-mm":
        if not path.endswith(".mesh") or len(part_ids) != 1:
            raise AssetKitError(
                f"A packed millimetre export needs a .mesh file and exactly one whole part: {path}"
            )
        return True
    if not path.endswith(".mesh"):
        return False
    if frame.convention == "authored-sweep" and "torso" in part_ids:
        if len(part_ids) != 1:
            raise AssetKitError(
                f"An authored torso mesh must declare one whole authored torso part: {path}"
            )
        return True
    if not frame.voxel_sweep_scope:
        return False
    if len(part_ids) != 1:
        raise AssetKitError(f"Route-fitted packed mesh must declare exactly one whole part: {path}")
    return True


class SpatialFrame(AssetModel):
    """Coordinate system, units, axes, and source-to-export transform metadata."""

    units: str | None = None
    axes: tuple[str, ...] = ()
    laterality: str | None = None
    source_frame: str | None = None
    frame: str | None = None
    transform: tuple[float, ...] | None = None
    transform_evidence: str | None = None

    def validate_invariants(self, context: str) -> None:
        if self.transform is not None and len(self.transform) != 16:
            raise AssetKitError(f"Transform matrix must have 16 values in {context}")


class Provenance(AssetModel):
    """Source, subject, spatial frame, and registration honesty record."""

    source: str | None = None
    subject: str | None = None
    license: str | None = None
    registration: str = "unknown"
    registration_note: str | None = None
    spatial: SpatialFrame | None = None
    derived_from: str | None = None
    limits: tuple[str, ...] = ()

    def validate_invariants(self, context: str) -> None:
        if self.registration not in REGISTRATION_STATES:
            raise AssetKitError(f"Invalid registration '{self.registration}' in {context}")
        if self.spatial is not None:
            self.spatial.validate_invariants(context)


class Part(AssetModel):
    """An addressable sub-structure inside an Export."""

    id: str
    label: str
    selectors: tuple[str, ...] = ()
    concepts: tuple[str, ...] = ()
    kind: str = "mesh-node"
    selectable: bool = True
    context_only: bool = False
    bytes: int | None = None
    triangles: int | None = None
    provenance: Provenance | None = None

    def validate_invariants(self, context: str) -> None:
        if not self.id.strip():
            raise AssetKitError(f"Part requires non-empty id in {context}")
        if self.selectable and self.context_only:
            raise AssetKitError(
                f"Part '{self.id}' in {context} cannot be both selectable and context_only"
            )
        if self.bytes is not None and self.bytes < 0:
            raise AssetKitError(f"Negative bytes on part '{self.id}' in {context}")
        if self.triangles is not None and self.triangles < 0:
            raise AssetKitError(f"Negative triangles on part '{self.id}' in {context}")
        if self.provenance is not None:
            self.provenance.validate_invariants(f"{context}:part:{self.id}")


class RigChannel(AssetModel):
    """An auxiliary export in the same revision, indexed by mesh vertex order."""

    export: str = Field(min_length=1)
    mesh_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    encoding: Literal["uint8-normalized"]


class Export(AssetModel):
    """A concrete deliverable payload produced by a Revision."""

    id: str
    path: str
    format: str
    role: str = "teaching-mesh"
    variant: str = "normal"
    sha256: str | None = None
    bytes: int | None = None
    triangles: int | None = None
    storage_status: str = "unverified"
    parts: tuple[Part, ...] = ()
    voxel_grid: VoxelGrid | None = None
    frame: CoordinateFrame | None = None
    recovery: CollectionRecovery | GalleryRecovery | None = None

    qualified_poses: dict[str, dict[str, RigChannel]] | None = None

    def validate_invariants(self, context: str) -> None:
        if not self.id.strip() or not (self.path.strip() or self.recovery is not None):
            raise AssetKitError(f"Export requires an id and a locator in {context}")
        if self.bytes is not None and self.bytes < 0:
            raise AssetKitError(f"Negative export bytes on '{self.id}' in {context}")
        if self.triangles is not None and self.triangles < 0:
            raise AssetKitError(f"Negative export triangles on '{self.id}' in {context}")
        seen: set[str] = set()
        for part in self.parts:
            if part.id in seen:
                raise AssetKitError(f"Duplicate part id '{part.id}' in {context}:{self.id}")
            seen.add(part.id)
            part.validate_invariants(f"{context}:{self.id}")


class Revision(AssetModel):
    """An immutable iteration of an Asset."""

    id: str
    status: str = "provisional"
    recipe: str | None = None
    provenance: Provenance = Field(default_factory=Provenance)
    capabilities: tuple[str, ...] = ()
    exports: tuple[Export, ...] = ()
    frame: CoordinateFrame | None = None

    def validate_invariants(self, asset_id: str) -> None:
        if not self.id.strip():
            raise AssetKitError(f"Revision requires non-empty id in asset '{asset_id}'")
        if self.status not in REVISION_STATUSES:
            raise AssetKitError(f"Invalid revision status '{self.status}' in {asset_id}@{self.id}")
        self.provenance.validate_invariants(f"{asset_id}@{self.id}")
        seen: set[str] = set()
        for exp in self.exports:
            if exp.id in seen:
                raise AssetKitError(f"Duplicate export id '{exp.id}' in {asset_id}@{self.id}")
            seen.add(exp.id)
            exp.validate_invariants(f"{asset_id}@{self.id}")


class Asset(AssetModel):
    """An independently maintained reusable work (authoring unit)."""

    id: str
    title: str
    kind: str
    owner_dir: str
    families: tuple[str, ...] = ()
    concepts: tuple[str, ...] = ()
    revisions: tuple[Revision, ...] = ()
    source_manifest: str | None = None
    unresolved: tuple[str, ...] = ()
    status: str | None = None
    package_schema: int | None = Field(default=None, exclude=True)

    def validate_invariants(self) -> None:
        if not self.id.strip() or not self.owner_dir.strip():
            raise AssetKitError(f"Asset requires non-empty id and owner_dir: {self}")
        if self.kind not in ASSET_KINDS:
            raise AssetKitError(f"Invalid asset kind '{self.kind}' on '{self.id}'")
        seen: set[str] = set()
        for rev in self.revisions:
            if rev.id in seen:
                raise AssetKitError(f"Duplicate revision '{rev.id}' on asset '{self.id}'")
            seen.add(rev.id)
            rev.validate_invariants(self.id)


@dataclass(frozen=True)
class BytePin:
    sha256: str
    bytes: int

    def __post_init__(self) -> None:
        if (
            not isinstance(self.sha256, str)
            or not HEX64.fullmatch(self.sha256)
            or type(self.bytes) is not int
            or self.bytes < 0
        ):
            raise AssetKitError(f"Malformed byte pin: {self!r}")


@dataclass(frozen=True)
class ResolvedExport:
    ref: ExportRef
    pin: BytePin
    local_path: Path | None
    recovery: RecoveryLocator | None
    frame: CoordinateFrame | None
    voxel_grid: VoxelGrid | None
    parts: tuple[Part, ...]
    provenance: Provenance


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
        include_legacy_adapters: bool = True,
        inspect_glbs: bool = False,
        pending_record: tuple[str, dict[str, Any]] | None = None,
    ) -> Self:
        return cls._read(
            repo,
            declaration_only=False,
            inspect_glbs=inspect_glbs,
            include_legacy_adapters=include_legacy_adapters,
            pending_record=pending_record,
        )

    @classmethod
    def _read(
        cls,
        repo: Path,
        *,
        declaration_only: bool,
        inspect_glbs: bool = False,
        include_legacy_adapters: bool = False,
        pending_record: tuple[str, dict[str, Any]] | None = None,
    ) -> Self:
        root = repo.resolve()
        files = declarations(root, "assets.json", RECORD)
        owners = frozenset(path.parent for path in files if path.name == RECORD)
        assets, manifest_dirs = _load_native_assets(
            root,
            (p for p in files if p.name == "assets.json"),
            inspect_glbs=inspect_glbs,
            declaration_only=declaration_only,
        )
        records, dependencies = _load_asset_records(
            root,
            (p for p in files if p.name == RECORD),
            owners,
            pending_record=pending_record,
            catalog=PackageOwners(root, tuple(p for p in files if p.name == RECORD)),
            inspect_glbs=inspect_glbs,
            declaration_only=declaration_only,
        )
        assets.extend(records)
        registry = cls(tuple(assets), root, owners)
        registry.validate()
        registry._require_inputs(dependencies)
        if include_legacy_adapters:
            export_paths = {
                export.path
                for asset in assets
                for revision in asset.revisions
                for export in revision.exports
            }
            assets.extend(
                _project_directory_packages(
                    root,
                    manifest_dirs,
                    {a.id for a in assets},
                    export_paths,
                    inspect_glbs=inspect_glbs,
                )
            )
        return cls(tuple(assets), root, owners)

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

    @classmethod
    def load_records(cls, repo: Path, paths: Iterable[str]) -> Self:
        """Read selected records, using declaration discovery for cross-package inputs."""
        paths = tuple(dict.fromkeys(paths))
        records = tuple(safe_path(repo, path) for path in paths)
        if any(path.name != RECORD for path in records):
            raise AssetKitError("Expected package-owned asset.record.json paths")
        owners = frozenset(path.parent for path in records)
        assets, dependencies = _load_asset_records(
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


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AssetKitError(f"Invalid JSON in {path}: {exc}") from exc


def _rel(repo: Path, path: Path) -> str:
    return path.resolve().relative_to(repo.resolve()).as_posix()


def _build_spatial(
    *,
    units: str | None = None,
    axes: tuple[str, ...] = (),
    laterality: str | None = None,
    source_frame: str | None = None,
    frame: str | None = None,
    transform: tuple[float, ...] | None = None,
    transform_evidence: str | None = None,
) -> SpatialFrame | None:
    if not any((units, axes, laterality, source_frame, frame, transform, transform_evidence)):
        return None
    return SpatialFrame(
        units=units,
        axes=axes,
        laterality=laterality,
        source_frame=source_frame,
        frame=frame,
        transform=transform,
        transform_evidence=transform_evidence,
    )


def _parse_provenance(data: dict[str, Any] | None) -> Provenance:
    if not data:
        return Provenance()
    frame = data.get("spatial") or data
    transform = frame.get("transform")
    spatial = _build_spatial(
        units=frame.get("units"),
        axes=tuple(frame.get("axes", ())),
        laterality=frame.get("laterality"),
        source_frame=frame.get("sourceFrame") or frame.get("source_frame"),
        frame=frame.get("frame"),
        transform=tuple(float(v) for v in transform) if transform is not None else None,
        transform_evidence=frame.get("transformEvidence") or frame.get("transform_evidence"),
    )
    return Provenance(
        source=data.get("source"),
        subject=data.get("subject"),
        license=data.get("license"),
        registration=data.get("registration", "unknown"),
        registration_note=data.get("registrationNote") or data.get("registration_note"),
        spatial=spatial,
        derived_from=data.get("derivedFrom") or data.get("derived_from"),
        limits=tuple(data.get("limits", ())),
    )


def _load_native_assets(
    repo: Path,
    paths: Iterable[Path],
    *,
    inspect_glbs: bool,
    declaration_only: bool,
) -> tuple[list[Asset], set[str]]:
    assets: list[Asset] = []
    covered_dirs: set[str] = set()
    for manifest in paths:
        doc = _read_json(manifest)
        if not isinstance(doc, dict) or doc.get("schemaVersion") != MANIFEST_VERSION:
            continue
        if not isinstance(doc.get("assets"), list):
            raise AssetKitError(f"Expected an assets array in {manifest}")
        owner_dir = _rel(repo, manifest.parent)
        covered_dirs.add(owner_dir)
        for row in doc["assets"]:
            revs: list[Revision] = []
            for rev_row in row.get("revisions", []):
                exports: list[Export] = []
                for exp_row in rev_row.get("exports", []):
                    raw_path = exp_row["path"]
                    repo_relative = (
                        (repo / raw_path).is_relative_to(manifest.parent)
                        if declaration_only
                        else (repo / raw_path).exists()
                    )
                    full_rel = normalize_path(
                        raw_path if repo_relative else f"{owner_dir}/{raw_path}"
                    )
                    context = f"{row['id']}@{rev_row['id']}:{exp_row['id']}"
                    chk = None
                    if declaration_only:
                        _validate_legacy_pin(exp_row, context)
                        safe_path(repo, full_rel)
                    else:
                        chk = verify(repo, full_rel, exp_row.get("sha256"), exp_row.get("bytes"))
                    tris = exp_row.get("triangles")
                    node_tris: dict[str, int] = {}
                    if (
                        inspect_glbs
                        and full_rel.endswith(".glb")
                        and chk is not None
                        and chk.status in {"verified", "hydrated"}
                    ):
                        stats = inspect_mesh(repo, full_rel)
                        if stats is not None:
                            tris = tris if tris is not None else stats.triangles
                            node_tris = stats.node_triangles
                    parts: list[Part] = []
                    for part_row in exp_row.get("parts", []):
                        selectors = tuple(part_row.get("selectors", ()))
                        if not selectors and part_row.get("selector"):
                            selectors = (part_row["selector"],)
                        part_tris = part_row.get("triangles")
                        if part_tris is None and node_tris:
                            for sel in selectors:
                                if sel in node_tris:
                                    part_tris = node_tris[sel]
                                    break
                        parts.append(
                            Part(
                                id=part_row["id"],
                                label=part_row.get("label", part_row["id"]),
                                selectors=selectors,
                                concepts=tuple(part_row.get("concepts", ())),
                                kind=part_row.get("kind", "mesh-node"),
                                selectable=part_row.get("selectable", True),
                                context_only=part_row.get(
                                    "contextOnly", part_row.get("context_only", False)
                                ),
                                bytes=part_row.get("bytes"),
                                triangles=part_tris,
                                provenance=_parse_provenance(part_row.get("provenance"))
                                if part_row.get("provenance")
                                else None,
                            )
                        )
                    exports.append(
                        Export(
                            id=exp_row["id"],
                            path=full_rel,
                            format=exp_row.get(
                                "format", Path(full_rel).suffix.lstrip(".") or "bin"
                            ),
                            role=exp_row.get("role", "teaching-mesh"),
                            variant=exp_row.get("variant", "normal"),
                            sha256=exp_row.get("sha256") or (chk.sha256 if chk else None),
                            bytes=exp_row.get("bytes")
                            if exp_row.get("bytes") is not None
                            else (chk.bytes if chk else None),
                            triangles=tris,
                            storage_status=chk.status if chk else "unverified",
                            parts=tuple(parts),
                        )
                    )
                revs.append(
                    Revision(
                        id=rev_row["id"],
                        status=rev_row.get("status", "provisional"),
                        recipe=rev_row.get("recipe"),
                        provenance=_parse_provenance(
                            rev_row.get("provenance") or rev_row.get("spatial")
                        ),
                        capabilities=tuple(rev_row.get("capabilities", ())),
                        exports=tuple(exports),
                    )
                )
            assets.append(
                Asset(
                    id=row["id"],
                    title=row.get("title", row["id"]),
                    kind=row.get("kind", "model"),
                    owner_dir=owner_dir,
                    families=tuple(row.get("families", ())),
                    concepts=tuple(row.get("concepts", ())),
                    revisions=tuple(revs),
                    source_manifest=_rel(repo, manifest),
                )
            )
    return assets, covered_dirs


def _byte_pin(context: str, sha256: Any, size: Any) -> BytePin:
    try:
        return BytePin(sha256, size)
    except AssetKitError as exc:
        raise AssetKitError(f"{exc} for {context}") from exc


def _validate_legacy_pin(row: dict[str, Any], context: str) -> None:
    # Legacy declarations may omit pin fields until registration. Validate any supplied values.
    _byte_pin(context, row.get("sha256", "0" * 64), row.get("bytes", 0))


def ref_byte_pin(row: dict[str, Any], context: str) -> BytePin | None:
    """Parse an optional input pin. A supplied identity must include both fields."""
    if "sha256" in row or "bytes" in row:
        return _byte_pin(context, row.get("sha256"), row.get("bytes"))
    return None


def _declared_refs(value: object, context: str) -> Iterable[tuple[ExportRef, BytePin | None]]:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {"ref", "sourceRef", "exportRef"}:
                ref = ExportRef.from_json(child, context=context)
                yield ref, ref_byte_pin(value, f"{ref.key} in {context}")
            elif key != "recovery":
                yield from _declared_refs(child, context)
    elif isinstance(value, list):
        for child in value:
            yield from _declared_refs(child, context)


def _load_asset_records(
    repo: Path,
    record_paths: Iterable[Path],
    owners: frozenset[Path],
    *,
    inspect_glbs: bool,
    declaration_only: bool = False,
    observe_payloads: bool = True,
    catalog: PackageOwners | None = None,
    pending_record: tuple[str, dict[str, Any]] | None = None,
) -> tuple[list[Asset], list[tuple[ExportRef, BytePin | None, str]]]:
    assets: list[Asset] = []
    dependencies: list[tuple[ExportRef, BytePin | None, str]] = []
    catalog = catalog or PackageOwners(repo)
    for record_path in record_paths:
        owner = _rel(repo, record_path)
        try:
            document = (
                pending_record[1]
                if pending_record and pending_record[0] == owner
                else json.loads(record_path.read_bytes(), object_pairs_hook=unique_keys)
            )
            _, rows = record_assets(document, owner)
            paths = PackagePaths(repo, record_path.parent, owners, catalog)
            paths.validate(document)
            dependencies.extend((ref, pin, owner) for ref, pin in _declared_refs(document, owner))
            for row in rows:
                record_recoveries(repo, row, owner, paths=paths, declaration_only=declaration_only)
                assets.append(
                    _record_asset(
                        repo,
                        record_path,
                        row,
                        paths,
                        observe_payloads=observe_payloads and not declaration_only,
                        inspect_glbs=inspect_glbs,
                    )
                )
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise AssetKitError(f"Invalid declaration {owner}: {exc}") from exc
    return assets, dependencies


def _record_asset(
    repo: Path,
    record_path: Path,
    doc: dict[str, Any],
    paths: PackagePaths,
    *,
    observe_payloads: bool,
    inspect_glbs: bool,
) -> Asset:
    owner_dir = _rel(repo, record_path.parent)
    asset_id = doc["assetId"]
    raw_kind = str(doc.get("kind", "model"))
    kind = raw_kind if raw_kind in ASSET_KINDS else "model"

    concepts = tuple(
        str(c["conceptId"])
        for c in doc.get("concepts", [])
        if isinstance(c, dict) and c.get("conceptId")
    )
    sources_by_id: dict[str, dict[str, Any]] = {
        str(s["sourceId"]): s
        for s in doc.get("sources", [])
        if isinstance(s, dict) and s.get("sourceId")
    }
    parts_by_id: dict[str, dict[str, Any]] = {
        str(p["partId"]): p for p in doc.get("parts", []) if isinstance(p, dict) and p.get("partId")
    }

    def frame_from(value: object) -> CoordinateFrame | None:
        if not isinstance(value, dict):
            return None
        return CoordinateFrame.model_validate(paths.frame(value))

    revisions: list[Revision] = []
    for rev_row in doc.get("revisions", []):
        if not isinstance(rev_row, dict) or not rev_row.get("revisionId"):
            continue
        rev_id = str(rev_row["revisionId"])
        rev_status = str(rev_row.get("status", "provisional"))
        if rev_status not in REVISION_STATUSES:
            rev_status = "provisional"

        src_ids = [str(s) for s in rev_row.get("sourceIds", []) if isinstance(s, str)]
        primary_src = sources_by_id.get(src_ids[0]) if src_ids else None
        limits: list[str] = []
        for sid in src_ids:
            src = sources_by_id.get(sid)
            if src:
                limits.extend(str(x) for x in src.get("limitations", []) if isinstance(x, str))

        rev_part_regs = {
            parts_by_id[str(pid)].get("registration")
            for pid in rev_row.get("partIds", [])
            if str(pid) in parts_by_id
        }
        valid_regs = {r for r in rev_part_regs if r in REGISTRATION_STATES}
        rev_reg = (
            next(iter(valid_regs))
            if len(rev_part_regs) == 1 and len(valid_regs) == 1
            else "unknown"
        )

        source = primary_src.get("path") or primary_src.get("title") if primary_src else None
        if primary_src:
            if "ref" in primary_src:
                source = ExportRef.from_json(primary_src["ref"], context=asset_id).key
            elif "path" in primary_src:
                source = paths.member(primary_src["path"])
        rev_prov = Provenance(
            source=source,
            subject=primary_src.get("subject") if primary_src is not None else None,
            license=(
                str(primary_src["license"])
                if primary_src is not None and primary_src.get("license")
                else None
            ),
            registration=rev_reg,
            limits=tuple(limits),
        )

        exports: list[Export] = []
        rev_frame = rev_row.get("frame")
        seen_eids: set[str] = set()
        for exp_row in rev_row.get("exports", []):
            if not isinstance(exp_row, dict):
                raise AssetKitError(f"Expected an export object in {asset_id}@{rev_id}")
            eid = exp_row.get("id")
            context = f"{asset_id}@{rev_id}:{eid}"
            recovery = None
            if "path" in exp_row:
                raise AssetKitError(f"Use localPath for v2 export {context}")
            exp_path = paths.relative(exp_row["localPath"]) if "localPath" in exp_row else ""
            if not isinstance(eid, str) or not eid.strip():
                raise AssetKitError(f"Missing export id in {context}")
            if "recovery" in exp_row:
                pin = _byte_pin(context, exp_row.get("sha256"), exp_row.get("bytes"))
                recovery = parse_recovery(exp_row["recovery"], context, sha256=pin.sha256)
            if not (exp_path or recovery):
                raise AssetKitError(f"Missing locator for {context}")
            if eid in seen_eids:
                raise AssetKitError(f"Duplicate export id {context}")
            seen_eids.add(eid)
            _byte_pin(context, exp_row.get("sha256"), exp_row.get("bytes"))
            chk = (
                verify(repo, exp_path, exp_row.get("sha256"), exp_row.get("bytes"))
                if observe_payloads and exp_path
                else None
            )
            tris = exp_row.get("triangles")
            node_tris: dict[str, int] = {}
            if (
                inspect_glbs
                and exp_path.endswith(".glb")
                and chk is not None
                and chk.status in {"verified", "hydrated"}
            ):
                stats = inspect_mesh(repo, exp_path)
                if stats is not None:
                    tris = tris if tris is not None else stats.triangles
                    node_tris = stats.node_triangles

            frame = frame_from(exp_row.get("frame", rev_frame))
            part_ids = exp_row.get("partIds", [])
            whole_packed = bool(exp_path) and scoped_whole_packed_export(exp_path, frame, part_ids)
            exp_parts: list[Part] = []
            for pid in part_ids:
                prow = parts_by_id.get(str(pid))
                if prow is None:
                    continue
                selectors = (
                    ()
                    if whole_packed
                    else tuple(str(s) for s in prow.get("selectors", []) if isinstance(s, str))
                )
                part_tris = None
                if node_tris:
                    for sel in selectors:
                        if sel in node_tris:
                            part_tris = node_tris[sel]
                            break
                raw_reg = prow.get("registration")
                reg_state = raw_reg if raw_reg in REGISTRATION_STATES else "unknown"
                reg_note = (
                    str(raw_reg)
                    if isinstance(raw_reg, str) and raw_reg not in REGISTRATION_STATES
                    else None
                )
                exp_parts.append(
                    Part(
                        id=str(prow["partId"]),
                        label=str(prow.get("label", prow["partId"])),
                        selectors=selectors,
                        concepts=tuple(
                            str(c) for c in prow.get("conceptIds", []) if isinstance(c, str)
                        ),
                        triangles=part_tris,
                        provenance=_parse_provenance(prow["provenance"])
                        if "provenance" in prow
                        else Provenance(
                            source=ExportRef.from_json(prow["sourceRef"], context=asset_id).key
                            if "sourceRef" in prow
                            else paths.member(prow["sourcePath"])
                            if prow.get("sourcePath")
                            else prow.get("sourcePath"),
                            registration=reg_state,
                            registration_note=reg_note,
                            spatial=_build_spatial(
                                source_frame=prow.get("sourceFrame"),
                                frame=prow.get("frame"),
                                transform_evidence=prow.get("transformEvidence"),
                            ),
                        ),
                    )
                )

            exports.append(
                Export(
                    id=eid,
                    path=exp_path,
                    format=str(exp_row.get("format") or Path(exp_path).suffix.lstrip(".") or "bin"),
                    role=str(exp_row.get("role", "teaching-mesh")),
                    variant=str(exp_row.get("variant", "normal")),
                    sha256=exp_row.get("sha256"),
                    bytes=exp_row.get("bytes"),
                    triangles=tris,
                    storage_status=chk.status if chk is not None else "unverified",
                    parts=tuple(exp_parts),
                    voxel_grid=VoxelGrid.model_validate(exp_row["voxelGrid"])
                    if exp_row.get("voxelGrid") is not None
                    else None,
                    frame=frame,
                    recovery=recovery,
                    qualified_poses=exp_row.get("qualifiedPoses"),
                )
            )

        revisions.append(
            Revision(
                id=rev_id,
                status=rev_status,
                recipe=paths.relative(rev_row["recipe"])
                if rev_row.get("recipe")
                else rev_row.get("recipe"),
                provenance=_parse_provenance(rev_row["provenance"])
                if "provenance" in rev_row
                else rev_prov,
                exports=tuple(exports),
                frame=frame_from(rev_frame),
            )
        )

    return Asset(
        id=asset_id,
        title=str(doc.get("title", asset_id)),
        kind=kind,
        owner_dir=owner_dir,
        concepts=concepts,
        revisions=tuple(revisions),
        source_manifest=_rel(repo, record_path),
        unresolved=tuple(str(u) for u in doc.get("unresolved", []) if isinstance(u, str)),
        status=doc.get("status"),
        package_schema=2,
    )


def _project_directory_packages(
    repo: Path,
    manifest_dirs: set[str],
    existing_ids: set[str],
    export_paths: set[str],
    *,
    inspect_glbs: bool,
) -> list[Asset]:
    from .gallery import retained_delivery_glbs

    delivery_only = retained_delivery_glbs(repo)
    kind_map = {
        "models": "model",
        "assemblies": "assembly",
        "diagrams": "diagram",
        "heart": "model",
    }
    assets: list[Asset] = []
    for root_name, kind in kind_map.items():
        root = repo / root_name
        if not root.is_dir():
            continue
        for pkg in sorted(
            p
            for p in root.iterdir()
            if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")
        ):
            owner_dir = _rel(repo, pkg)
            if owner_dir in manifest_dirs:
                continue
            files = {
                f
                for f in pkg.rglob("*")
                if f.suffix.lower() in MODEL_EXTS
                and not f.is_symlink()
                and f.is_file()
                and not any(part in SKIP_DIRS for part in f.relative_to(repo).parts)
                and f.relative_to(repo).as_posix() not in export_paths
            }
            files.update(
                repo / path
                for path in delivery_only
                if path.startswith(owner_dir + "/") and path not in export_paths
            )
            if not files:
                continue
            by_rev: dict[str, list[Path]] = {}
            for f in sorted(files):
                rel_in_pkg = f.relative_to(pkg).parts
                if len(rel_in_pkg) >= 3 and rel_in_pkg[0] == "exports":
                    rev_id = rel_in_pkg[1]
                elif len(rel_in_pkg) >= 2:
                    rev_id = rel_in_pkg[0]
                else:
                    rev_id = "unversioned"
                by_rev.setdefault(rev_id, []).append(f)

            revisions: list[Revision] = []
            for rev_id, rev_files in sorted(by_rev.items()):
                exports: list[Export] = []
                seen_eids: set[str] = set()
                for f in rev_files:
                    rel_path = _rel(repo, f)
                    eid = f.name if f.name not in seen_eids else f.relative_to(pkg).as_posix()
                    seen_eids.add(eid)
                    remote = delivery_only.get(rel_path)
                    chk = verify(repo, rel_path, *(remote or (None, None)))
                    if remote and chk.status not in {"missing", "verified", "pointer-match"}:
                        raise AssetKitError(
                            f"Local delivery-only GLB differs from the public identity: {rel_path}"
                        )
                    digest, size = chk.sha256, chk.bytes
                    storage = chk.status
                    role = "editable-master" if f.suffix.lower() == ".blend" else "teaching-mesh"
                    if remote is not None:
                        role = "delivery-only"
                        if chk.status == "missing":
                            digest, size = remote
                            storage = "delivery-only"
                    tris = None
                    if (
                        inspect_glbs
                        and f.suffix.lower() == ".glb"
                        and chk.status in {"hydrated", "verified"}
                    ):
                        stats = inspect_mesh(repo, rel_path)
                        if stats is not None:
                            tris = stats.triangles
                    exports.append(
                        Export(
                            id=eid,
                            path=rel_path,
                            format=f.suffix.lower().lstrip("."),
                            role=role,
                            sha256=digest,
                            bytes=size,
                            triangles=tris,
                            storage_status=storage,
                        )
                    )
                revisions.append(Revision(id=rev_id, status="provisional", exports=tuple(exports)))

            slug = pkg.name if pkg.name not in existing_ids else f"{root_name}-{pkg.name}"
            existing_ids.add(slug)
            assets.append(
                Asset(
                    id=slug,
                    title=pkg.name.replace("_", " ").replace("-", " ").title(),
                    kind=kind,
                    owner_dir=owner_dir,
                    revisions=tuple(revisions),
                    status="legacy-candidate",
                )
            )
    return assets
