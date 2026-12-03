"""Evaluate the shared runtime pose when an acquisition recipe needs posed coordinates."""

import numpy as np
from scipy.spatial.transform import Rotation

from assetkit.registry import ExportRef
from assetkit.ultrasound.poses import pose_definitions, qualified_pose
from med_assets.artifacts import repo_file, verify_payload


def posed_vertices(registry, part, vertices):
    if "pose" not in part:
        return vertices
    repo = registry.repository_root
    table = pose_definitions(repo)
    ref = ExportRef(**{key: part["ref"][key] for key in ("asset", "revision", "export")})
    channels = qualified_pose(registry, table, ref, part["pose"], part["sha256"])
    profile = table[part["pose"]]
    moved = vertices.astype(float).copy()
    if profile["operation"] == "supine":
        x, y, z = vertices.astype(float).T
        cx, cz = profile["centerXZ"]
        rx, rz = profile["radiusXZ"]
        power = profile["exponent"]
        base, fx, fz, origin = profile["fascia"]
        regional = np.exp(-((x - cx) / rx) ** power - ((z - cz) / rz) ** power)
        moved[:, 1] -= profile["flattening"] * regional * np.maximum(y - (base + fx*x*x + fz*(z-origin)**2), 0)
    elif profile["operation"] == "weighted-rotation":
        pin = channels[profile["channel"]]
        data = verify_payload(repo_file(repo, pin["path"]), pin).read_bytes()
        weights = np.frombuffer(data, "uint8").astype(float) / 255
        if len(weights) != len(vertices):
            raise ValueError("Invalid pose channel vertex count")
        pivot = np.asarray(profile["pivot"])
        rotations = np.deg2rad(profile["rotationVectorDegrees"]) * weights[:, None]
        moved = Rotation.from_rotvec(rotations).apply(moved - pivot) + pivot
    else:
        raise ValueError(f"Unknown anatomy pose operation: {profile['operation']}")
    return moved.astype('<f4').astype(float)
