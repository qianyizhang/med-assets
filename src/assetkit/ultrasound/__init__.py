"""Read exact package references from the ultrasound recipe owners."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from med_assets.artifacts import repo_file, unique_keys

from ..blobs import HEX64, safe_path
from ..errors import AssetKitError
from ..models import AssetModel
from ..package_records import record_assets
from ..registry import Asset, Export, ExportRef, RecordExportRef, VoxelGrid

EXTERIOR_ATLAS_CONFIG = "experiments/ultrasound-sweep/exterior-atlas.json"
GALLERY_REFERENCE_CONFIG = "experiments/ultrasound-sweep/gallery-reference-assets.json"
S1233_CASE_CONFIG = "assemblies/workshop-s1233/inputs.json"
THYROID_TRACK_CONFIG = "experiments/ultrasound-sweep/thyroid-tracks.json"
THYROID_TORSO_SWEEPS = frozenset({"thyroid-left", "thyroid-right"})
CAROTID_TORSO_SWEEPS = frozenset({"carotid-left", "carotid-right"})
ABDOMINAL_TORSO_SWEEPS = frozenset(
    {
        "gallbladder",
        "liver",
        "portal-vein",
        "pancreas",
        "spleen",
        "kidney-left",
        "kidney-right",
        "aorta",
        "ivc",
        "aortic-screening",
    }
)
TORSO_SLOT = "torso"
_AUTHORED_TORSO_EXTERIORS = {
    "hra-breast-right": "hra-breast",
    "hra-right-axilla-teaching": "hra-female-axilla",
    "authored-pregnancy-7-weeks": "authored-lower-abdomen",
    "authored-pregnancy-12-weeks": "authored-lower-abdomen",
    "authored-pregnancy-20-weeks": "authored-gravid-abdomen",
    "authored-pregnancy-32-weeks": "authored-gravid-abdomen",
}


def standalone_mesh_slots(parts: Iterable[str | Mapping[str, str]]) -> tuple[str, ...]:
    """Return every standalone geometry slot while keeping torso outside organ parts."""
    names = tuple(part if isinstance(part, str) else part["id"] for part in parts)
    if TORSO_SLOT in names:
        raise AssetKitError("Duplicate implicit torso in standalone parts")
    if len(set(names)) != len(names):
        raise AssetKitError("Duplicate standalone part")
    return (TORSO_SLOT, *names)


def check_variant_sources(repo: Path, owner_path: str, ref: ExportRef) -> None:
    """Require source IDs on the exact AssetKit revision behind an ultrasound variant."""
    owner = repo_file(repo, owner_path)
    _, assets = record_assets(json.loads(owner.read_bytes(), object_pairs_hook=unique_keys), owner)
    revisions = [
        (asset, revision)
        for asset in assets
        if asset["assetId"] == ref.asset
        for revision in asset.get("revisions", [])
        if revision["revisionId"] == ref.revision
    ]
    identity = f"{ref.asset}@{ref.revision}:{ref.export}"
    if len(revisions) != 1:
        raise AssetKitError(
            f"AssetKit owner must declare one matching variant revision: {identity}"
        )
    asset, revision = revisions[0]
    source_ids = revision.get("sourceIds", [])
    if (
        not isinstance(source_ids, list)
        or not source_ids
        or any(not isinstance(source_id, str) for source_id in source_ids)
        or len(set(source_ids)) != len(source_ids)
        or set(source_ids) - {row["sourceId"] for row in asset.get("sources", [])}
    ):
        raise AssetKitError(f"AssetKit variant lacks declared revision sourceIds: {identity}")


def read_s1233_voxel_grid(repo: Path) -> VoxelGrid:
    source = json.loads(safe_path(repo, S1233_CASE_CONFIG).read_bytes())
    return VoxelGrid.model_validate(
        {key: source[key] for key in ("case", "shape", "rasMmFromVoxel")}
    )


def read_s1127_voxel_grid(repo: Path) -> VoxelGrid:
    source = json.loads(safe_path(repo, THYROID_TRACK_CONFIG).read_bytes())
    grid = VoxelGrid.model_validate(source["nativeVoxelGrid"])
    if grid.case != "s1127" or source["common"]["case"] != grid.case:
        raise AssetKitError("The native thyroid grid must be registered to s1127")
    return grid


def check_sweep_mesh_fit(
    repo: Path,
    asset: Asset,
    export: Export,
    *,
    slot: str,
    case: str | None,
    sweep: str,
    registration: str,
    exterior: str | None,
    scene_mm_per_unit: float | None = None,
) -> None:
    """Check sweep scopes and native torso fit in the sweep's coordinate system."""
    frame = export.frame
    if frame is not None:
        frame.require_voxel_sweep(sweep)
        if frame.slot is not None and frame.slot != slot:
            raise AssetKitError(
                f"{sweep}: voxel placement requires the exact slot {frame.slot!r}, got {slot!r}"
            )
    if slot != TORSO_SLOT:
        if (
            frame is not None
            and frame.convention == "authored-sweep"
            and any(part.id == TORSO_SLOT for part in export.parts)
        ):
            raise AssetKitError(f"{sweep}: an authored torso export belongs in the torso slot")
        if (
            frame is not None
            and frame.voxel_sweep_scope
            and any(part.id == "skin" for part in export.parts)
        ):
            skin = read_exterior_atlas(repo).skin
            if asset.id == skin.asset and asset.source_manifest == skin.record:
                raise AssetKitError(
                    f"{sweep}: a route-fitted skin export belongs in the torso slot"
                )
        return
    authored_exterior = _AUTHORED_TORSO_EXTERIORS.get(case) if case is not None else None
    if authored_exterior is not None:
        # CoordinateFrame already validates the scene units and right-handed RAS axes.
        if (
            registration != "native"
            or exterior != authored_exterior
            or frame is None
            or frame.convention != "authored-sweep"
            or not (
                frame.case == case
                or (
                    frame.case == "hra-female-skin-ras"
                    and (case, sweep)
                    in {
                        ("hra-breast-right", "breast"),
                        ("hra-breast-right", "breast-subareolar"),
                        ("hra-right-axilla-teaching", "axilla"),
                    }
                )
            )
            or frame.sweep not in (None, sweep)
            or isinstance(scene_mm_per_unit, bool)
            or frame.millimetres_per_unit != scene_mm_per_unit
            or export.voxel_grid is not None
        ):
            raise AssetKitError(
                f"{sweep}: torso requires exact native {case} scene coordinates "
                f"at the track scale and the {authored_exterior} exterior"
            )
        if {part.id for part in export.parts} != {TORSO_SLOT}:
            raise AssetKitError(f"{sweep}: torso requires the whole authored torso part")
        if (
            export.format != "mesh"
            or not export.path.endswith(".mesh")
            or export.sha256 is None
            or not HEX64.fullmatch(export.sha256)
            or export.bytes is None
            or export.bytes <= 0
            or export.storage_status not in {"verified", "pointer-match"}
        ):
            raise AssetKitError(f"{sweep}: authored torso requires an exact packed mesh identity")
        return
    if (
        registration != "native"
        or export.frame is None
        or export.frame.convention != "voxel-index"
        or export.frame.units != "voxel"
        or export.voxel_grid is None
        or export.voxel_grid.case != case
    ):
        raise AssetKitError(
            f"{sweep}: torso requires exact native {case or 'case'} voxel coordinates"
        )
    if case == "s1233":
        shared = (
            export.path == "models/skin/exports/s1233-shared-r01/torso.mesh"
            and frozenset(export.frame.voxel_sweep_scope) == ABDOMINAL_TORSO_SWEEPS
            and export.frame.slot == TORSO_SLOT
        )
        if export.frame.sweep is None and not shared:
            raise AssetKitError(f"{sweep}: torso requires a fitted export scoped to that sweep")
        grid = read_s1233_voxel_grid(repo)
    elif case == "s1127":
        scope = frozenset(export.frame.voxel_sweep_scope)
        qualified = (
            (THYROID_TORSO_SWEEPS | CAROTID_TORSO_SWEEPS,)
            if export.path == "models/skin/exports/s1127-shared-r01/torso.mesh"
            else (THYROID_TORSO_SWEEPS, CAROTID_TORSO_SWEEPS)
        )
        if scope not in qualified or sweep not in scope or export.frame.slot != TORSO_SLOT:
            raise AssetKitError(f"{sweep}: s1127 torso requires the exact qualified neck fit scope")
        grid = read_s1127_voxel_grid(repo)
    else:
        raise AssetKitError(f"{sweep}: unsupported native torso subject {case!r}")
    if export.voxel_grid != grid:
        raise AssetKitError(f"{sweep}: torso requires exact native {case} voxel coordinates")
    skin = read_exterior_atlas(repo).skin
    if (
        exterior != "fitted-atlas"
        or (asset.id, asset.source_manifest) != (skin.asset, skin.record)
        or export.format != "mesh"
        or export.variant != "fitted"
        or {part.id for part in export.parts} != {"skin"}
        or export.sha256 is None
        or export.bytes is None
    ):
        raise AssetKitError(f"{sweep}: torso requires the exact fitted skin export")


class SweepSceneAssetRef(ExportRef):
    """An exact export with its registration in the sweep scene."""

    registration: str = "unknown"
    pose: str | None = None


class ExteriorAtlas(AssetModel):
    schema_version: Literal[1]
    skin: RecordExportRef
    skeleton: RecordExportRef

    def inputs(self) -> Iterable[RecordExportRef]:
        return self.skin, self.skeleton


def read_exterior_atlas(repo: Path) -> ExteriorAtlas:
    """Read the configuration shared by the index and the geometry recipes."""
    return ExteriorAtlas.model_validate_json(safe_path(repo, EXTERIOR_ATLAS_CONFIG).read_bytes())


class GalleryDonor(AssetModel):
    slot: str = Field(pattern=r"^[a-z0-9][a-z0-9_]*$")
    edition: str = Field(pattern=r"^[a-z0-9][a-z0-9.-]*$")
    ref: RecordExportRef
    label: str
    space: str
    credit: str
    attribution: str
    guide: str | None = None
    nodes: dict[str, tuple[str, str]]

    @property
    def runtime_case(self) -> str:
        return f"{self.slot}-{self.edition}"


class GalleryReferences(AssetModel):
    schema_version: Literal[1]
    donors: tuple[GalleryDonor, ...]

    @model_validator(mode="after")
    def _unique_slots(self) -> GalleryReferences:
        slots = {donor.slot for donor in self.donors}
        if len(slots) != len(self.donors):
            raise ValueError("Expected one entry per Gallery donor slot")
        return self

    def mammary(self) -> GalleryDonor:
        for donor in self.donors:
            if donor.slot == "breasts_hra":
                return donor
        raise AssetKitError("Missing breasts_hra Gallery donor for the breast acquisition recipe")


def read_gallery_references(repo: Path) -> GalleryReferences:
    return GalleryReferences.model_validate_json(
        safe_path(repo, GALLERY_REFERENCE_CONFIG).read_bytes()
    )
