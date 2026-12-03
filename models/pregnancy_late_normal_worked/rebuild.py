"""Replay the normal third-trimester caliper surfaces from the exact 32-week fields."""

import argparse
import math
from hashlib import sha256
from pathlib import Path

import gestational_anatomy as authored
import numpy as np
import trimesh
from delivery import decode_mesh
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LATE = authored.Gestation("late")
NATIVE = REPO / "models/pregnancy_late_ultrasound/exports"
AXES = np.array([[-0.972, 0.225, 0.068], [0.2244, 0.9744, -0.0157], [-0.0698, 0, -0.9976]])
right = AXES[0] / np.linalg.norm(AXES[0])
anterior = AXES[1] - np.sum(AXES[1] * right) * right
anterior /= np.linalg.norm(anterior)
ROTATION = np.array([right, anterior, np.cross(right, anterior)])
CENTRE = np.array([0.0, 39.0, 135.0])
HEAD = np.array([0.0, -2.0, 156.0])
ABDOMEN = np.array([0.0, 4.6, 30.8])
HEAD_NATIVE = np.array([40.8, 53.2])
ABDOMEN_NATIVE = np.array([44.0, 44.5])
HC, AC, FL = 292, 284, 63
DONORS = {
    "cavum": "r05/cavum.mesh",
    "falx": "fetal-tail-r01/falx.mesh",
    "thalami": "r05/thalami.mesh",
    "stomach": "r05/stomach.mesh",
    "umbilical-vein": "r05/umbilical-vein.mesh",
}
HIP, KNEE = np.asarray(LATE.stage.limb_nodes[2][:2], dtype=float)
FEMUR_CENTRE = (HIP + KNEE) / 2
FEMUR_AXIS = (KNEE - HIP) / np.linalg.norm(KNEE - HIP)


def world(points):
    return np.einsum("...j,ij->...i", points, ROTATION) + CENTRE


def local(points):
    return np.einsum("...j,ji->...i", np.asarray(points) - CENTRE, ROTATION)


def radii(circumference, factor):
    a = circumference / math.pi * factor / 2
    b = a * 1.2
    for _ in range(16):
        b += (circumference - math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))) / 3.4
    return np.array([a, b])


def shell_field(xyz, centre, semiaxes, half_depth, fixed_range):
    x, y, z = xyz
    vertical = np.maximum(abs(z - centre[2]) - fixed_range, 0) / (half_depth - fixed_range)
    return np.sqrt((x / semiaxes[0]) ** 2 + ((y - centre[1]) / semiaxes[1]) ** 2 + vertical**2) - 1


def shell(centre, semiaxes, half_depth, fixed_range):
    theta = np.linspace(-np.pi / 2, np.pi / 2, 23)
    z = np.sin(theta) * (half_depth - fixed_range) + np.sign(theta) * fixed_range
    if fixed_range:
        z = np.sort(np.r_[z, -fixed_range, fixed_range])
    radius = np.sqrt(
        np.maximum(0, 1 - (np.maximum(abs(z) - fixed_range, 0) / (half_depth - fixed_range)) ** 2)
    )
    radius[[0, -1]] = 0
    geometry = trimesh.creation.revolve(np.column_stack([radius, z]), sections=192)
    points = geometry.vertices * [*semiaxes, 1] + centre
    return mesh_bytes(world(points) / VOXEL_MM, geometry.faces)


def femur_field(xyz):
    offset = np.stack(
        np.broadcast_arrays(*[v - c for v, c in zip(xyz, FEMUR_CENTRE, strict=True)]), axis=-1
    )
    along = np.sum(offset * FEMUR_AXIS, axis=-1)
    side = np.linalg.norm(offset - along[..., None] * FEMUR_AXIS, axis=-1)
    return np.maximum(abs(along) - FL / 2, side - 4.2)


def fit_donor(path, centre, radii, old):
    vertices, faces = decode_mesh(path.read_bytes(), path)
    points = local(vertices.astype(float) * VOXEL_MM)
    points[:, :2] = centre[:2] + (points[:, :2] - centre[:2]) * radii / old
    return mesh_bytes(world(points) / VOXEL_MM, faces)


def packed_meshes():
    head, abdomen = radii(HC, 0.88), radii(AC, 0.97)
    yield "head", shell(HEAD, head, 29, 0)
    yield "abdomen", shell(ABDOMEN, abdomen, 45, 6)
    shaft = trimesh.creation.cylinder(radius=4.2, height=FL, sections=96)
    shaft.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], FEMUR_AXIS))
    yield "femur", mesh_bytes(world(shaft.vertices + FEMUR_CENTRE) / VOXEL_MM, shaft.faces)
    for part, name in DONORS.items():
        if part in ("cavum", "falx", "thalami"):
            yield part, fit_donor(NATIVE / name, HEAD, head, HEAD_NATIVE)
        else:
            yield part, fit_donor(NATIVE / name, ABDOMEN, abdomen, ABDOMEN_NATIVE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    for pin in record["sources"]:
        data = (REPO / pin["path"]).read_bytes()
        if len(data) != pin["bytes"] or sha256(data).hexdigest() != pin["sha256"]:
            raise ValueError(f"Unexpected normal late source: {pin['path']}")
    meshes = dict(packed_meshes())
    for pin in record["revisions"][0]["exports"]:
        data = meshes[pin["id"]]
        if len(data) != pin["bytes"] or sha256(data).hexdigest() != pin["sha256"]:
            raise ValueError(f"Replay differs from normal late port: {pin['id']}")
    args.output.mkdir(parents=True)
    for part, data in meshes.items():
        (args.output / (part + ".mesh")).write_bytes(data)


if __name__ == "__main__":
    main()
