"""Author packed fetal biometry ports from the exact r01 measurement geometry."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/ultrasound-sweep"))

from biometry_shape import profiled_shaft  # noqa: E402
from delivery import decode_mesh  # noqa: E402
from prepare_scenes import mesh_bytes  # noqa: E402


def skull_and_brain(outer, faces, mm_per_unit):
    """Keep the exact outer table and inset the inner table in the principal axes."""
    points = outer.astype(float) * mm_per_unit
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    axes = np.linalg.svd(points - center, full_matrices=False)[2]
    local = (points - center) @ axes.T
    radii = np.ptp(local, axis=0) / 2
    thickness = np.clip(0.037 * min(radii), 0.7, 1.7)
    inner = ((local * (1 - thickness / radii)) @ axes + center) / mm_per_unit
    shell = mesh_bytes(
        np.vstack([outer, inner]), np.vstack([faces, faces[:, ::-1] + len(outer)])
    )
    return shell, mesh_bytes(inner, faces)


def checked_input(root, pin):
    path = root / pin["path"]
    data = path.read_bytes()
    if len(data) != pin["bytes"] or hashlib.sha256(data).hexdigest() != pin["sha256"]:
        raise ValueError(f"Source differs from the pinned r01 export: {path}")
    return decode_mesh(data, path)


def rebuild(inputs, output):
    recipe = json.loads(inputs.read_text())
    mm_per_unit = recipe["millimetresPerUnit"]
    output.mkdir(exist_ok=True, parents=True)
    for part in recipe["parts"]:
        points, faces = checked_input(inputs.parent, part["source"])
        if part["kind"] == "femur":
            vertices, indices = profiled_shaft(points.astype(float) * mm_per_unit, faces)
            if vertices.shape == points.shape:
                raise ValueError(f"Expected a two-ring femoral cylinder: {part['source']['path']}")
            payloads = [mesh_bytes(vertices / mm_per_unit, indices)]
        else:
            payloads = skull_and_brain(points, faces, mm_per_unit)
        for name, payload in zip(part["outputs"], payloads, strict=True):
            with (output / f"{name}.mesh").open("xb") as target:
                target.write(payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rebuild(args.inputs, args.output)
