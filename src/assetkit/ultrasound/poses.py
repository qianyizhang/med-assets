"""Resolve a part's anatomical pose against an independently qualified export."""

import json
import math
import struct
from pathlib import Path

from assetkit.registry import AssetRegistry, ExportRef
from assetkit.ultrasound.runtime import runtime_file
from med_assets.artifacts import repo_file, unique_keys, verify_payload


def _vector(values, length):
    return (
        isinstance(values, list)
        and len(values) == length
        and all(type(v) in (int, float) and math.isfinite(v) for v in values)
    )


def pose_definitions(repo: Path) -> dict:
    path = runtime_file(repo, "anatomy-poses.json")
    definitions = json.loads(path.read_bytes(), object_pairs_hook=unique_keys)
    for name, profile in definitions.items():
        valid = (
            profile.get("frame") == "hra-female-skin-ras"
            and profile.get("millimetresPerUnit") == 1.5
        )
        if profile.get("operation") == "supine":
            valid = valid and (
                _vector(profile.get("centerXZ"), 2)
                and _vector(profile.get("radiusXZ"), 2)
                and min(profile["radiusXZ"]) > 0
                and _vector(profile.get("fascia"), 4)
                and type(profile.get("exponent")) is int
                and profile["exponent"] > 0
                and profile["exponent"] % 2 == 0
                and type(profile.get("flattening")) in (float, int)
                and 0 <= profile["flattening"] < 1
                and "channel" not in profile
            )
        elif profile.get("operation") == "weighted-rotation":
            valid = valid and (
                _vector(profile.get("pivot"), 3)
                and _vector(profile.get("rotationVectorDegrees"), 3)
                and any(profile["rotationVectorDegrees"])
                and bool(profile.get("channel"))
            )
        else:
            valid = False
        if not valid:
            raise ValueError(f"Invalid anatomy pose definition: {name}")
    return definitions


def qualified_pose(
    registry: AssetRegistry, definitions: dict, ref: ExportRef, pose: str, digest: str
):
    if not isinstance(pose, str) or pose not in definitions:
        raise ValueError(f"Unknown anatomy pose {pose!r} for {ref.key}")
    resolved = registry.resolve_export(ref.asset, ref.revision, ref.export)
    if not resolved:
        raise ValueError(f"Missing anatomy export {ref.key}")
    _, revision, mesh = resolved
    if mesh.format != "mesh" or mesh.sha256 != digest or pose not in (mesh.qualified_poses or {}):
        raise ValueError(f"Unqualified anatomy pose {pose} for {ref.key}")
    channels = (mesh.qualified_poses or {})[pose]
    definition = definitions[pose]
    required = {definition["channel"]} if "channel" in definition else set()
    if channels.keys() != required:
        raise ValueError(f"Incorrect channels for {ref.key}/{pose}")
    result = {}
    for name, channel in channels.items():
        source = next((item for item in revision.exports if item.id == channel.export), None)
        if (
            channel.mesh_sha256 != mesh.sha256
            or source is None
            or source.format != "u8"
            or source.role != "rig-channel"
            or not source.sha256
            or not source.bytes
            or not source.path
            or mesh.triangles is None
            or mesh.bytes != 8 + 12 * (mesh.triangles + source.bytes)
        ):
            raise ValueError(f"Invalid rig channel {ref.key}/{pose}/{name}")
        result[name] = dict(
            meshSha256=digest,
            sha256=source.sha256,
            bytes=source.bytes,
            encoding=channel.encoding,
            path=source.path,
        )
    return result


def prepare_pose_exports(
    repo: Path, registry: AssetRegistry, destination: Path, tours: list
) -> None:
    qualified = [
        (asset, rev, exp) for asset, rev, exp in registry.iter_exports() if exp.qualified_poses
    ]
    if not qualified and not any(
        "pose" in use for tour in tours for use in tour.get("sceneAssets", {}).values()
    ):
        return
    definitions = pose_definitions(repo)
    bindings = {}
    for asset, revision, export in qualified:
        ref = ExportRef(asset=asset.id, revision=revision.id, export=export.id)
        poses = {}
        for pose in export.qualified_poses or {}:
            channels = qualified_pose(registry, definitions, ref, pose, export.sha256 or "")
            for pin in channels.values():
                source = pin.pop("path")
                payload = verify_payload(repo_file(repo, source), dict(pin, path=source))
                (destination / "geometry" / (pin["sha256"] + ".u8")).write_bytes(
                    payload.read_bytes()
                )
            poses[pose] = channels
        bindings[ref.key] = dict(meshSha256=export.sha256, poses=poses)
    for tour in tours:
        for slot, use in tour.get("sceneAssets", {}).items():
            if "pose" in use:
                ref = ExportRef(**{k: use[k] for k in ("asset", "revision", "export")})
                qualified_pose(registry, definitions, ref, use["pose"], tour["meshSha256"][slot])
    (destination / "pose-exports.json").write_text(
        json.dumps(bindings, separators=(",", ":")) + "\n"
    )


PLACEMENT_LIMIT_MM = 0.0001


def packed_mesh(path):
    raw = path.read_bytes()
    if len(raw) < 8:
        raise ValueError(f"Incomplete packed mesh: {path}")
    vertices, faces = struct.unpack_from("<2I", raw)
    split = 8 + 12 * vertices
    if not vertices or not faces or len(raw) != split + 12 * faces:
        raise ValueError(f"Invalid packed mesh size: {path}")
    data = memoryview(raw)
    return vertices, faces, data[8:split], data[split:]


def oriented_faces(data, vertices):
    faces = []
    for a, b, c in struct.iter_unpack("<3I", data):
        if max(a, b, c) >= vertices or len({a, b, c}) != 3:
            raise ValueError("Invalid packed face indices")
        faces.append(min((a, b, c), (b, c, a), (c, a, b)))
    return sorted(faces)


def verify_placement(old_mesh, new_mesh, before, after, coordinates, registry):
    """Compare a placed donor with the frozen surface in the same physical frame."""

    def normalized(binding):
        return {key: value for key, value in binding["ref"].items() if key != "record"}

    part_id = before["id"]
    if (
        after["file"] != before["file"]
        or "meshToVoxel" in before
        or "pose" in before
        or "pose" in after
        or "meshToVoxel" not in after
    ):
        raise ValueError(f"Expected a placed donor at the unchanged Worked alias: {part_id}")
    old_ref = ExportRef.from_json(normalized(before), context=part_id)
    donor_ref = ExportRef.from_json(normalized(after), context=part_id)
    if part_id.startswith("right-"):
        donor = old_ref.model_copy(update={"export": part_id.replace("right-", "left-", 1)})
    else:
        donor = ExportRef(
            asset="anatomy:authored:pregnancy-first-normal-worked",
            revision="r01",
            export="stomach" if part_id == "stomach" else "model-heart",
        )
    if donor != donor_ref:
        raise ValueError(f"Unexpected placement donor: {part_id}")

    frame = registry.require_export(donor_ref).frame
    voxel_mm = coordinates["voxelMm"]
    if (
        frame is None
        or frame.convention != "authored-sweep"
        or frame.millimetres_per_unit != voxel_mm
        or any(
            row[:3] != [voxel_mm if i == j else 0 for j in range(3)]
            for i, row in enumerate(coordinates["rasMmFromVoxel"][:3])
        )
    ):
        raise ValueError(f"Expected matching authored RAS scene units: {part_id}")
    matrix = after["meshToVoxel"]
    rows = [row[:3] for row in matrix[:3]]
    a, b, c = rows
    determinant = sum(a[i] * (b[i - 2] * c[i - 1] - b[i - 1] * c[i - 2]) for i in range(3))
    if not math.isclose(determinant, 1, rel_tol=0, abs_tol=1e-6):
        raise ValueError(f"Worked placement must preserve physical size and handedness: {part_id}")

    old_v, old_f, old_points, old_faces = packed_mesh(old_mesh)
    new_v, new_f, new_points, new_faces = packed_mesh(new_mesh)
    if (old_v, old_f) != (new_v, new_f) or oriented_faces(old_faces, old_v) != oriented_faces(
        new_faces, new_v
    ):
        raise ValueError(f"Worked placement changes indexed topology or winding: {part_id}")
    for old, new in zip(
        struct.iter_unpack("<3f", old_points), struct.iter_unpack("<3f", new_points), strict=True
    ):
        placed = [sum(row[i] * new[i] for i in range(3)) + row[3] for row in matrix[:3]]
        distance = math.dist(old, placed) * voxel_mm
        if not math.isfinite(distance) or distance > PLACEMENT_LIMIT_MM:
            raise ValueError(
                f"Worked placement misses the frozen surface by {distance:.6g} mm: {part_id}"
            )
