"""Independent native section and endpoint replay for the s1233 survey stations."""

import json
import os
import subprocess
from pathlib import Path

import numpy as np
from build_abdomen import PINS
from build_study import AFFINE, SHAPE, volume
from scipy import ndimage
from skimage.measure import find_contours
from verify_mesh_slicer import contour_error, loop_segments

from assetkit.registry import AssetRegistry, RecordExportRef

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2]
REPO = STUDY.parents[1]
PITCH = 0.125
LIMIT = 1.5
NATIVE_LABELS = {
    "liver": "liver",
    "gallbladder": "gallbladder",
    "pancreas": "pancreas",
    "spleen": "spleen",
    "kidney-left": "kidney_left",
    "kidney-right": "kidney_right",
    "aorta": "aorta",
    "ivc": "inferior_vena_cava",
}


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def case_path(frozen):
    source = frozen.get("sourceCase", REPO.parent / "tb3/runs/br004-v1/source/s1233")
    return Path(os.environ.get("S1233_CASE", source))


def sample(mask, pose, lateral, depth):
    contact, width, beam = (np.asarray(pose[key]) for key in ("contact", "width", "beam"))
    xyz = contact[:, None, None] + (
        width[:, None, None] * lateral + beam[:, None, None] * depth
    ) / 1.5
    return ndimage.map_coordinates(mask, xyz, order=1, prefilter=False, output=np.float32)


def in_field(points, pose):
    lateral, depth = np.asarray(points).T
    if "lensRadiusMm" not in pose:
        return (
            (np.abs(lateral) <= pose["fieldWidthMm"] / 2)
            & (depth >= 0)
            & (depth <= pose["fieldDepthMm"])
        )
    radius = pose["lensRadiusMm"]
    distance = np.hypot(lateral, depth + radius) - radius
    angle = np.abs(np.arctan2(lateral, depth + radius))
    pitch = max(.41, pose["fieldDepthMm"] / 329)
    return (
        (distance >= 0)
        & (distance <= pose["fieldDepthMm"])
        & (angle <= np.deg2rad(pose["sectorHalfAngleDeg"]))
        & (lateral >= -250 * pitch)
        & (lateral <= 249 * pitch)
        & (depth >= -12 * pitch)
        & (depth <= 337 * pitch)
    )


def section_points(mask, pose):
    half = pose["fieldWidthMm"] / 2 + 3
    lateral = np.arange(-half, half, PITCH)
    depth = np.arange(-10, pose["fieldDepthMm"] + 8, PITCH)
    values = sample(mask, pose, *np.meshgrid(lateral, depth))
    contours = [
        row[:, ::-1] * PITCH + [lateral[0], depth[0]] for row in find_contours(values, .5)
    ]
    if not contours:
        return np.empty((0, 2))
    points = np.concatenate(contours)
    return points[in_field(points, pose)]


def mesh_points(cut, pose):
    segments = loop_segments(cut.get("loops", []))
    if not segments:
        return np.empty((0, 2))
    points = np.concatenate([
        np.linspace(a, b, max(1, int(np.ceil(np.linalg.norm(b - a) / PITCH))), endpoint=False)
        for a, b in segments
    ])
    return points[in_field(points, pose)]


def chord(mask, pose, mark):
    width = mark["axis"] == "width"
    bound = pose["fieldWidthMm"] / 2 if width else pose["fieldDepthMm"]
    start = -bound if width else -10
    along = np.arange(start, bound + 10, .04)
    fixed = np.full_like(along, mark["atMm"])
    lateral, depth = (along, fixed) if width else (fixed, along)
    values = sample(mask, pose, lateral.reshape(1, -1), depth.reshape(1, -1))[0]
    spans = np.flatnonzero(np.diff(values >= .5, prepend=False, append=False)).reshape(-1, 2)
    if not len(spans):
        raise ValueError(f"No independent CT chord for {mark['id']}")
    lo, hi = max(spans, key=lambda ends: ends[1] - ends[0])
    if lo == 0 or hi == len(along):
        raise ValueError(f"Independent CT chord clipped for {mark['id']}")
    ends = []
    for a, b in [(lo - 1, lo), (hi - 1, hi)]:
        ends.append(float(along[a] + .04 * (.5 - values[a]) / (values[b] - values[a])))
    return [[x, mark["atMm"]] if width else [mark["atMm"], x] for x in ends]


def native_masks(frozen, names):
    source = case_path(frozen)
    return {
        key: volume(source / "segmentations" / f"{name}.nii.gz", PINS[name], "u1", SHAPE, AFFINE)
        for key in names
        for name in [NATIVE_LABELS[key]]
    }


def cut_request(visit, output):
    config = visit["record"]["workedSlicer"]
    verification = visit["verification"]["nativeChecks"]
    by_id = {row["id"]: row for row in config["parts"]}
    meshes = []
    wanted = {part for check in verification.values() for part in check["parts"]}
    records = {by_id[part]["ref"]["record"] for part in wanted}
    registry = AssetRegistry.load_records(REPO, sorted(records))
    for part in sorted(wanted):
        row = by_id[part]
        ref = RecordExportRef.model_validate(row["ref"])
        _, _, asset = registry.require_record_export(ref)
        if (asset.sha256, asset.bytes) != (row["sha256"], row["bytes"]):
            raise ValueError(f"Native source changed for {part}")
        meshes.append({"id": part, "path": str(asset.path), "sha256": asset.sha256})
    chapters = [
        {"id": c["id"], "pose": c["pose"], "marks": c["marks"], "parts": verification[c["id"]]["parts"]}
        for c in config["chapters"]
    ]
    request = {"mmPerUnit": 1.5, "meshes": meshes, "chapters": chapters}
    path = output / "survey-cuts-request.json"
    path.write_bytes(json_bytes(request))
    command = ["node", str(STUDY / "mesh-slicer-cuts.mjs"), str(path)]
    return json.loads(subprocess.check_output(command, cwd=REPO))


def compute_visit(visit, frozen, output):
    config = visit["record"]["workedSlicer"]
    if (config["coordinates"]["rasMmFromVoxel"] != AFFINE.tolist()
            or config["coordinates"]["shape"] != list(SHAPE)
            or config["coordinates"]["voxelMm"] != 1.5):
        raise ValueError("Survey visit left the independent s1233 frame")
    output.mkdir(parents=True, exist_ok=True)
    native = visit["verification"]["nativeChecks"]
    cuts = cut_request(visit, output)
    labels = native_masks(frozen, {part for check in native.values() for part in check["parts"]})
    table = {}
    for chapter in config["chapters"]:
        key = chapter["id"]
        pose = chapter["pose"]
        rule = native[key]
        actual = cuts[key]
        checks = {"contours": {}, "calipers": {}}
        for part, section in actual["sections"].items():
            reference = section_points(labels[part], pose)
            result = contour_error(reference, mesh_points(section, pose), LIMIT)
            scope = rule.get("orientationOnly", {}).get(part)
            result.update(scope=scope or "contour", limitMm=LIMIT)
            if scope:
                result["scopePass"] = len(reference) > 60 and section["status"] == "section"
            else:
                result["scopePass"] = result["pass"] and len(reference) > 60
            checks["contours"][part] = result
        for mark in chapter["marks"]:
            reading = actual["calipers"][mark["id"]]
            reference = chord(labels[mark["part"]], pose, mark)
            candidate = reading.get("endpointsMm")
            errors = np.linalg.norm(np.asarray(candidate) - reference, axis=1).tolist() if candidate else []
            passed = (
                bool(errors) and max(errors) <= LIMIT and in_field(reference, pose).all()
                and in_field(candidate, pose).all()
            )
            checks["calipers"][mark["id"]] = {
                "referenceEndpointsMm": reference, "candidateEndpointsMm": candidate,
                "endpointErrorsMm": errors, "limitMm": LIMIT, "pass": bool(passed),
            }
        checks["pass"] = all(item["scopePass"] for item in checks["contours"].values()) and all(
            item["pass"] for item in checks["calipers"].values()
        )
        table[key] = checks
    witness = {"pass": all(row["pass"] for row in table.values()), "chapters": table, "cuts": cuts}
    return witness


def run_gate(visit, frozen_path, reference_path, output):
    """Rebuild the reference before exposing renderer expectations."""
    frozen = json.loads(frozen_path.read_bytes())
    witness = compute_visit(visit, frozen, output)
    witness_raw = json_bytes(witness)
    (output / "abdomen-accuracy.json").write_bytes(witness_raw)
    if witness_raw != reference_path.read_bytes():
        raise ValueError("Survey CT reference differs from the independently pinned replay")
    if not witness["pass"]:
        raise ValueError("Survey native contour or endpoint gate failed")
    return {"cuts": witness["cuts"]}
