"""Rebuild the authored right upper-outer mantle in the original supine breast frame."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import RegularGridInterpolator

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "experiments/ultrasound-sweep"))

DIRECTION = np.array([0.55, 0.83516465])
DIRECTION /= np.linalg.norm(DIRECTION)
CROSS = np.array([-DIRECTION[1], DIRECTION[0]])
ORIGIN = np.array([74.0, 300.0])


def anterior_grid(vertices, faces):
    """Rasterize the most anterior native triangle at each x/z location."""
    xs, zs = np.arange(30.0, 125, 0.5), np.arange(215.0, 372, 0.5)
    grid = np.full((len(xs), len(zs)), -np.inf)
    for tri in vertices[faces]:
        a, b, c = tri[:, [0, 2]]
        u, v = b - a, c - a
        determinant = u[0] * v[1] - u[1] * v[0]
        if abs(determinant) < 1e-8:
            continue
        x0, x1 = xs.searchsorted([min(a[0], b[0], c[0]), max(a[0], b[0], c[0])], side="left")
        z0, z1 = zs.searchsorted([min(a[1], b[1], c[1]), max(a[1], b[1], c[1])], side="left")
        if x1 == x0 or z1 == z0:
            continue
        dx, dz = xs[x0:x1, None] - a[0], zs[None, z0:z1] - a[1]
        s, t = (dx * v[1] - dz * v[0]) / determinant, (u[0] * dz - u[1] * dx) / determinant
        hit = (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1 + 1e-8)
        height = tri[0, 1] + s * (tri[1, 1] - tri[0, 1]) + t * (tri[2, 1] - tri[0, 1])
        cell = grid[x0:x1, z0:z1]
        np.maximum(cell, np.where(hit, height, -np.inf), out=cell)
    grid[~np.isfinite(grid)] = np.nan
    return RegularGridInterpolator((xs, zs), grid, bounds_error=False, fill_value=np.nan)


def extension(vertices, faces, skin):
    """Extrude the native upper-outer region along the skin while preserving the remaining mantle."""
    xz = vertices[:, [0, 2]]
    along, across = (xz - ORIGIN) @ DIRECTION, (xz - ORIGIN) @ CROSS
    w = np.clip((along + 5) / 19, 0, 1)
    w = w * w * (3 - 2 * w) * np.exp(-((across / 10) ** 2) / 2)
    moved = vertices.copy()
    moved[:, [0, 2]] += (34 * w)[:, None] * DIRECTION
    active = w > 1e-9
    # Translate the section through depth by the local skin slope. A mild taper
    # brings the distal gland closer to the surface without crossing it.
    before, after = skin(xz[active]), skin(moved[active][:, [0, 2]])
    if not np.isfinite([before, after]).all():
        raise ValueError("Extension leaves the available torso surface")
    depth = before - vertices[active, 1]
    moved[active, 1] = after - depth * (1 - 0.30 * w[active])
    data = (
        np.asarray([len(moved), len(faces)], "<u4").tobytes()
        + moved.astype("<f4").tobytes()
        + faces.astype("<u4").tobytes()
    )
    return data


def mesh(pin):
    raw = (REPO / pin["path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin["sha256"] or len(raw) != pin["bytes"]:
        raise ValueError(f"Anatomy source changed at {pin['path']}")
    vertices, faces = np.frombuffer(raw, "<u4", 2)
    return (
        np.frombuffer(raw, "<f4", 3 * int(vertices), 8).reshape(-1, 3).astype(float),
        np.frombuffer(raw, "<u4", 3 * int(faces), 8 + 12 * int(vertices)).reshape(-1, 3),
    )


def rebuild(out):
    from anatomy_pose import posed_vertices

    from assetkit.registry import AssetRegistry

    inputs = json.loads((HERE / "inputs.json").read_text())
    registry = AssetRegistry.load_records(REPO, ["models/breast_ultrasound/asset.record.json"])
    torso = inputs["torso"]
    rest, triangles = mesh(torso)
    posed = posed_vertices(registry, {**torso, "pose": "breast-supine-r01"}, rest)
    if hashlib.sha256(posed.astype("<f4").tobytes()).hexdigest() != torso["posedVerticesSha256"]:
        raise ValueError("Supine pose changed")
    data = extension(*mesh(inputs["mantle"]), anterior_grid(posed, triangles))
    out.mkdir(parents=True, exist_ok=True)
    with (out / "extended-survey-mantle.mesh").open("xb") as f:
        f.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    rebuild(parser.parse_args().output)
