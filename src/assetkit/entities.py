"""Supply / authoring context: AssetRegistry, Asset aggregates, and per-part Provenance."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import Field, FiniteFloat, PositiveInt, model_validator

from .blobs import HEX64
from .errors import AssetKitError
from .models import AssetModel
from .recovery import (
    CollectionRecovery,
    GalleryRecovery,
    RecoveryLocator,
)

ASSET_KINDS = frozenset({"model", "assembly", "diagram", "rig", "generator", "detail"})
REVISION_STATUSES = frozenset({"draft", "maintained", "retained", "retired"})
REGISTRATION_STATES = frozenset(
    {"native", "registered", "fitted", "illustrative", "synthetic", "unknown"}
)
RELEASE_VERSION = r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$"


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
    "molecular-local",
    "illustrative-local",
    "anatomy-local-mm",
    "unverified-frame",
]

# File encodings (for example integer tenths of an angstrom) are documented by
# the linked recipe. These frames describe decoded points, never a patient fit.
LOCAL_UNITS = {
    "molecular-local": {"angstrom", "nm", "per-part"},
    "illustrative-local": {"scene-unit"},
    "anatomy-local-mm": {"mm"},
}

AUTHORED_SWEEP_AXES = ("right-handed", "+X right", "+Y anterior", "+Z superior")


class BlenderToGlb(AssetModel):
    """Uniform physical scale and the standard Blender-to-glTF world-axis mapping."""

    metres_per_unit: float = Field(gt=0, allow_inf_nan=False, strict=True)
    axes: tuple[Literal["+X"], Literal["+Z"], Literal["-Y"]]


def _directed_axes(axes: tuple[str, ...]) -> bool:
    return (
        len(axes) == 4
        and axes[0] in {"right-handed", "left-handed"}
        and all(
            axis.startswith(f"+{name} ") and axis[3:].strip()
            for axis, name in zip(axes[1:], "XYZ", strict=True)
        )
    )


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
        if self.convention in LOCAL_UNITS and (
            self.units not in LOCAL_UNITS[self.convention]
            or not (self.evidence and self.evidence.strip())
            or not _directed_axes(self.axes)
        ):
            raise ValueError("Local geometry needs units, three directed axes and frame evidence")
        if self.convention == "blender-z-up-bu":
            if self.units != "BU" or self.blender_to_glb is None:
                raise ValueError(
                    "A Blender-unit frame needs BU units and a Blender-to-GLB transform"
                )
        elif self.blender_to_glb is not None:
            raise ValueError("The Blender-to-GLB transform belongs to a blender-z-up-bu frame")
        if self.convention == "packed-mesh-mm" and (
            self.units != "mm" or not _directed_axes(self.axes)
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


class GeometryVariant(AssetModel):
    """An asset admission's exact base and the named parts it changes."""

    ref: ExportRef
    affected_parts: tuple[str, ...] = Field(min_length=1)
    teaching_gap: str

    @model_validator(mode="after")
    def validate_scope(self) -> Self:
        if not self.teaching_gap.strip():
            raise ValueError("A geometry variant requires a teaching gap")
        if len(set(self.affected_parts)) != len(self.affected_parts):
            raise ValueError("Geometry variant affected parts must be unique")
        return self


class Revision(AssetModel):
    """An immutable iteration of an Asset."""

    id: str
    status: str = "draft"
    recipe: str | None = None
    provenance: Provenance = Field(default_factory=Provenance)
    capabilities: tuple[str, ...] = ()
    exports: tuple[Export, ...] = ()
    frame: CoordinateFrame | None = None
    release_version: str | None = Field(default=None, pattern=RELEASE_VERSION)
    retention_reason: str | None = None
    geometry_variant: GeometryVariant | None = None
    source_refs: tuple[ExportRef, ...] = ()

    @property
    def upstream(self) -> tuple[ExportRef, ...]:
        return self.source_refs + ((self.geometry_variant.ref,) if self.geometry_variant else ())

    def validate_invariants(self, asset_id: str) -> None:
        if not self.id.strip():
            raise AssetKitError(f"Revision requires non-empty id in asset '{asset_id}'")
        if self.status not in REVISION_STATUSES:
            raise AssetKitError(f"Invalid revision status '{self.status}' in {asset_id}@{self.id}")
        if self.release_version is not None and not self.exports:
            raise AssetKitError(
                f"Release {self.release_version} has no exports in {asset_id}@{self.id}"
            )
        if self.retention_reason is not None and not self.retention_reason.strip():
            raise AssetKitError(f"Empty retention reason in {asset_id}@{self.id}")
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
    default_revision: str | None = None

    @property
    def status(self) -> str:
        states = {r.status for r in self.revisions}
        return next((s for s in ("maintained", "draft", "retained") if s in states), "retired")

    package_schema: int | None = Field(default=None, exclude=True)

    def validate_invariants(self) -> None:
        if not self.id.strip() or not self.owner_dir.strip():
            raise AssetKitError(f"Asset requires non-empty id and owner_dir: {self}")
        if self.kind not in ASSET_KINDS:
            raise AssetKitError(f"Invalid asset kind '{self.kind}' on '{self.id}'")
        seen: set[str] = set()
        releases: set[str] = set()
        for rev in self.revisions:
            if rev.id in seen:
                raise AssetKitError(f"Duplicate revision '{rev.id}' on asset '{self.id}'")
            seen.add(rev.id)
            rev.validate_invariants(self.id)
            if rev.release_version is not None:
                if rev.release_version in releases:
                    raise AssetKitError(
                        f"Duplicate release {rev.release_version} on asset '{self.id}'"
                    )
                releases.add(rev.release_version)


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


def _byte_pin(context: str, sha256: Any, size: Any) -> BytePin:
    try:
        return BytePin(sha256, size)
    except AssetKitError as exc:
        raise AssetKitError(f"{exc} for {context}") from exc


def ref_byte_pin(row: dict[str, Any], context: str) -> BytePin | None:
    """Parse an optional input pin. A supplied identity must include both fields."""
    if "sha256" in row or "bytes" in row:
        return _byte_pin(context, row.get("sha256"), row.get("bytes"))
    return None
