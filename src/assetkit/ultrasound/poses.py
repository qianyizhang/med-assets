"""Resolve a part's anatomical pose against an independently qualified export."""

import json
import math
from pathlib import Path

from assetkit.registry import AssetRegistry, ExportRef
from assetkit.ultrasound.runtime import runtime_file
from med_assets.artifacts import unique_keys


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
