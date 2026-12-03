"""Validate opt-in visit declarations and resolve their exact local and AssetKit inputs."""

import json
import math
import re
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from assetkit.blobs import read_verified
from assetkit.registry import AssetRegistry, BytePin, ExportRef
from med_assets.artifacts import (
    HEX64,
    claim_identity,
    repo_file,
    source_path,
    unique_keys,
    verify_bytes,
)

from .issued_refs import ISSUED_OWNERS, ISSUED_POSITIONS
from .poses import pose_definitions, qualified_pose

MODES = {"ct-raster", "runtime-slicer"}
EXCEPTIONS = {"diffuse-interface", "acoustic-phenomenon", "signal-measurement", "procedural-motion"}
ACCURACY_FILES = (
    ("ctAccuracy", "ct-accuracy.json"),
    ("nodeAccuracy", "nodes-accuracy.json"),
    ("noduleAccuracy", "nodule-accuracy.json"),
    ("abdomenAccuracy", "abdomen-accuracy.json"),
    ("breastAccuracy", "breast-accuracy.json"),
    ("shadowAccuracy", "shadow-witness.json"),
    ("reusedAccuracy", "reused-accuracy.json"),
)


def slug(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
        raise ValueError(f"Expected a visit, part or chapter identifier: {value!r}")
    return value


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def index(rows):
    result = {}
    for row in rows:
        key = slug(row["id"])
        if key in result:
            raise ValueError(f"Duplicate declaration: {key}")
        result[key] = row
    return result


def check_pose(pose):
    for key in ("contact", "width", "beam"):
        if len(pose[key]) != 3 or not all(map(finite, pose[key])):
            raise ValueError(f"Invalid acquisition pose vector: {key}")
    if any(not finite(pose[key]) or pose[key] <= 0 for key in ("fieldWidthMm", "fieldDepthMm")):
        raise ValueError("Acquisition field dimensions must be positive millimetres")
    if ("lensRadiusMm" in pose) != ("sectorHalfAngleDeg" in pose) or (
        "lensRadiusMm" in pose
        and (
            not finite(pose["lensRadiusMm"])
            or pose["lensRadiusMm"] <= 0
            or not finite(pose["sectorHalfAngleDeg"])
            or not 0 < pose["sectorHalfAngleDeg"] < 90
        )
    ):
        raise ValueError("Curved acquisition needs a lens radius and sector half-angle")
    if "probeWidthMm" in pose and (not finite(pose["probeWidthMm"]) or pose["probeWidthMm"] <= 0):
        raise ValueError("Probe width must be positive millimetres")


def part_registry(repo, parts):
    """Index exports once for the authored visit set."""
    return AssetRegistry.discover(repo)


def visit_parts(declarations):
    return (part for entry in declarations for part in entry["record"]["workedSlicer"]["parts"])


def binding_path(registry, part, coordinates, *, visit, sweep):
    raw = part["ref"]
    context = f"{visit}/{part['id']}"
    ref = ExportRef.from_json(raw, context=context)
    export = registry.require_export(ref, expected=BytePin(part["sha256"], part["bytes"]))
    if "pose" in part:
        qualified_pose(
            registry, pose_definitions(registry.repository_root), ref, part["pose"], part["sha256"]
        )
    grid = export.voxel_grid
    if export.local_path is None:
        raise ValueError(f"Worked playback requires a local mesh for {ref.key}")
    if not coordinates.get("meshUnits"):
        return export.local_path
    # The migrated lesson consumes native voxel indices directly in its named case.
    identity = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    if (
        export.frame is None
        or export.frame.convention != "voxel-index"
        or export.frame.units not in (None, "voxel")
        or grid is None
        or coordinates.get("meshUnits") != f"{grid.case} native voxel indices"
        or part.get("meshToVoxel", identity) != identity
        or grid.shape != tuple(coordinates["shape"])
        or grid.ras_mm_from_voxel != tuple(map(tuple, coordinates["rasMmFromVoxel"]))
        or any(
            not math.isclose(
                math.hypot(*(row[axis] for row in grid.ras_mm_from_voxel[:3])),
                coordinates["voxelMm"],
                abs_tol=1e-6,
            )
            for axis in range(3)
        )
    ):
        raise ValueError(f"Incompatible voxel placement for {ref.key} in {context}")
    # Wave 5B Batch 1 approved this native-grid neighbor in these three
    # Worked acquisitions. Its standalone carotid slot has a separate scope.
    reviewed_neighbor = (
        visit in {"thyroid-normal", "thyroid-nodule", "thyroid-limited"}
        and part["id"] == "internal-jugular-right"
        and ref.key == "anatomy:s1127:internal-jugular-right@r01:internal-jugular-vein-right"
        and export.pin.sha256 == "3b75ca26d2fa1434ec08626e668ae6add45d8e5bea0e48e32b04d6df825b3e4d"
        and sweep == "thyroid-right"
        and export.frame.voxel_sweep_scope == ("carotid-right",)
    )
    if not reviewed_neighbor:
        export.frame.require_voxel_sweep(sweep)
    return export.local_path


def player_record(record):
    """Reproduce the issued HTML field order independently of the package checkout."""
    layout = ISSUED_POSITIONS.get(record["id"])
    if layout is None:
        return record
    default, overrides = layout
    result = deepcopy(record)
    for part in result["workedSlicer"]["parts"]:
        ref = part["ref"]
        alias = ISSUED_OWNERS.get(ref["asset"])
        if alias is not None and "record" not in ref:
            fields = list(ref.items())
            fields.insert(overrides.get(part["id"], default), ("record", alias))
            part["ref"] = dict(fields)
    return result


def visit_data(declaration, registry):
    if declaration["version"] != 1 or not all(
        HEX64.fullmatch(declaration[key])
        for key in (
            "baselineManifest",
            "workedReceiptSha256",
        )
    ):
        raise ValueError("Expected a version 1 visit and an exact Gallery manifest pin")
    slug(declaration["owner"])
    slug(declaration["standaloneSweep"])
    record = deepcopy(declaration["record"])
    slug(record["id"])
    slug(record["family"])
    config = record["workedSlicer"]
    if config["mediaRoot"] != slug(config["mediaRoot"].removesuffix("/")) + "/":
        raise ValueError("Expected one local media directory")
    coordinates = config["coordinates"]
    if not finite(coordinates["voxelMm"]) or coordinates["voxelMm"] <= 0:
        raise ValueError("Expected positive acquisition voxel spacing")
    affine = coordinates["rasMmFromVoxel"]
    if len(affine) != 4 or any(len(row) != 4 or not all(map(finite, row)) for row in affine):
        raise ValueError("Expected a 4 by 4 voxel-to-RAS affine")

    parts = index(config["parts"])
    exports = {}
    if not parts:
        raise ValueError("A visit needs at least one registered mesh")
    for part_id, part in parts.items():
        if (
            type(part["displayOnly"]) is not bool
            or part["displayOnly"] != (part["tissue"] is None)
            or not finite(part["opacity"])
            or not 0 <= part["opacity"] <= 1
        ):
            raise ValueError(f"Invalid tissue, opacity or pose-only assignment: {part_id}")
        exports[part_id] = binding_path(
            registry,
            part,
            coordinates,
            visit=record["id"],
            sweep=declaration["standaloneSweep"],
        )
        source_path(part["file"])
        if "meshToVoxel" in part:
            affine = part["meshToVoxel"]
            if (
                len(affine) != 4
                or any(len(row) != 4 or not all(map(finite, row)) for row in affine)
                or affine[3] != [0, 0, 0, 1]
            ):
                raise ValueError(f"Expected a finite affine mesh placement: {part_id}")
            axes = list(zip(*[row[:3] for row in affine[:3]], strict=True))
            lengths = [math.hypot(*axis) for axis in axes]
            if not any(
                all(math.isclose(length, scale, abs_tol=1e-6) for length in lengths)
                for scale in (1, 1 / coordinates["voxelMm"])
            ) or any(
                abs(sum(a * b for a, b in zip(axes[i], axes[j], strict=True))) > 1e-6
                for i, j in ((0, 1), (0, 2), (1, 2))
            ):
                raise ValueError(
                    f"Mesh placement must be rigid with native unit conversion: {part_id}"
                )

    material = config["material"]
    authored_background = material == {"mode": "authored-background"}
    if "mode" in material and not authored_background:
        raise ValueError("Unknown modeled acquisition background")
    used_media = set() if authored_background else {material["file"]}
    claims = declaration["media"]
    for name, claim in {**claims, **declaration["evidence"]}.items():
        source_path(name)
        source_path(claim["path"])
        claim_identity(claim)
        if claim.get("bundle", "pilot") not in ("pilot", "batch"):
            raise ValueError(f"Unknown input bundle: {name}")
    if not authored_background and claim_identity(claims[material["file"]]) != claim_identity(
        {"path": material["file"], **material}
    ):
        raise ValueError("Material data must match its pinned media")

    chapters = index(config["chapters"])
    for key, hold in declaration.get("heldChapters", {}).items():
        if slug(key) in chapters or not hold["reason"] or not hold["evidence"]:
            raise ValueError(
                f"Held chapter needs an independent reason and no active acquisition: {key}"
            )
    summary = config.get("reportSummary")
    if summary and (
        not summary["unavailable"]
        or not summary["requires"]
        or any(key not in chapters or not chapters[key]["marks"] for key in summary["requires"])
    ):
        raise ValueError(
            "Report summary must name saved calipers and describe its unavailable state"
        )
    approvals = declaration["approvedExceptions"]
    if not chapters or any(
        row["category"] not in EXCEPTIONS
        or not row["decision"]
        or not row["chapters"]
        or not set(row["chapters"]) <= chapters.keys()
        for row in approvals.values()
    ):
        raise ValueError("Invalid scoped exception decision or empty visit")
    for key, chapter in chapters.items():
        mode = chapter["acquisition"]
        frames, saved = chapter["frames"], chapter["evidenceFrame"]
        if (
            mode not in MODES
            or type(frames) is not int
            or type(saved) is not int
            or not 0 <= saved < frames
        ):
            raise ValueError(f"Invalid acquisition mode or saved frame: {key}")
        check_pose(chapter["pose"])
        if "poses" in chapter:
            poses = chapter["poses"]
            if mode != "runtime-slicer" or len(poses) != frames or poses[saved] != chapter["pose"]:
                raise ValueError(f"Pose timeline differs from the saved acquisition: {key}")
            for pose in poses:
                check_pose(pose)
        active = chapter.get("parts", list(parts))
        if not active or len(active) != len(set(active)) or not set(active) <= parts.keys():
            raise ValueError(f"Invalid active mesh selection: {key}")
        if any(
            part not in active or parts[part]["displayOnly"]
            for part in chapter.get("requiredParts", [])
        ):
            raise ValueError(f"Required scan geometry must be active and sliceable: {key}")
        if "shadowPart" in chapter:
            shadow_part = chapter["shadowPart"]
            if (
                mode != "runtime-slicer"
                or shadow_part not in active
                or parts[shadow_part]["displayOnly"]
                or "lensRadiusMm" in chapter["pose"]
                or "shadow" in chapter
            ):
                raise ValueError(
                    f"Calculated shadow requires one active closed shell in a linear field: {key}"
                )
        if "shadow" in chapter:
            shadow = chapter["shadow"]
            shape, origin = shadow["shape"], shadow["origin"]
            if (
                mode != "runtime-slicer"
                or chapter["marks"]
                or len(shape) != 3
                or any(type(size) is not int or size <= 1 for size in shape)
                or len(origin) != 3
                or not all(map(finite, origin))
                or math.prod(shape) != claims[shadow["file"]]["bytes"]
            ):
                raise ValueError(f"Invalid registered shadow volume: {key}")
            used_media.add(shadow["file"])
        for mark in index(chapter["marks"]).values():
            if mark["part"] not in active or parts[mark["part"]]["displayOnly"]:
                raise ValueError(f"Caliper references a missing or pose-only shell: {mark['id']}")
            if mark["axis"] not in ("depth", "width") or not finite(mark["atMm"]):
                raise ValueError(f"Invalid caliper line: {mark['id']}")
            if "span" in mark and (mark["span"] != "anterior" or mark["axis"] != "depth"):
                raise ValueError(f"Anterior wall caliper requires a depth line: {mark['id']}")
            if "innerPart" in mark and (
                mark["axis"] != "depth"
                or mark["innerPart"] == mark["part"]
                or mark["innerPart"] not in active
                or parts[mark["innerPart"]]["displayOnly"]
            ):
                raise ValueError(
                    f"Cortical caliper requires distinct active closed shells: {mark['id']}"
                )
        if set(chapter["exceptions"]) != {
            name for name, row in approvals.items() if key in row["chapters"]
        }:
            raise ValueError(f"Undeclared chapter exception: {key}")
        if mode == "ct-raster":
            ct = chapter["ct"]
            if len(ct["order"]) != frames or any(
                type(i) is not int or not 0 <= i < len(ct["frames"]) for i in ct["order"]
            ):
                raise ValueError(f"CT frame list differs from the timeline: {key}")
            chapter["ct"] = [{**ct["frames"][i], "legend": ct["legend"]} for i in ct["order"]]
            if chapter["ct"][saved]["pose"] != chapter["pose"]:
                raise ValueError(f"CT pose differs from the saved frame: {key}")
            for frame in ct["frames"]:
                check_pose(frame["pose"])
                used_media.update(
                    frame[field] for field in ("scan", "overlay") if frame[field] in claims
                )
        elif "ct" in chapter or not finite(chapter["stepMm"]) or chapter["stepMm"] < 0:
            raise ValueError(f"Invalid runtime slicing step: {key}")

    media_root = config["mediaRoot"]
    used_media.update(
        view["plateImage"].removeprefix(media_root)
        for view in record["views"]
        if "plateImage" in view
    )
    if used_media != claims.keys():
        raise ValueError(
            f"Declared and used local media differ: {sorted(used_media ^ claims.keys())}"
        )
    return record, exports


def load_visit(path):
    raw = path.read_bytes()
    return json.loads(raw, object_pairs_hook=unique_keys), sha256(raw).hexdigest()


def bundle_bytes(bundle, claim, *, batch_bundle=None):
    if claim.get("bundle", "pilot") == "batch":
        if batch_bundle is None:
            raise ValueError(f"Missing batch input bundle for {claim['path']}")
        bundle = batch_bundle
    if not bundle.is_dir():
        raise ValueError(f"Missing local trial input bundle: {bundle}")
    path = repo_file(bundle, claim["path"])
    return verify_bytes(path.read_bytes(), claim)


def mesh_bytes(repo, part, exported_path):
    path = Path(exported_path)
    if path.is_absolute():
        path = path.relative_to(repo.resolve())
    return read_verified(repo, path.as_posix(), part["sha256"], part["bytes"])
