"""Pack the calibrated late-limited skull, shaft, and incomplete abdominal preview."""

import argparse
import math
from pathlib import Path

import numpy as np
import trimesh
from delivery import decode_mesh
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes

from assetkit.recipe_inputs import load_recipe_asset
from med_assets.artifacts import verify_bytes

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
AXES = np.array(
    [
        [-0.9719839623969294, 0.2249962875918818, 0.06799887802776873],
        [0.22444762153114628, 0.9743596207604415, -0.015703331512135058],
        [-0.06978855230032725, -0.0000011999458783846367, -0.997561806589639],
    ]
)
ORIGIN = np.array([0, 39, 135])
HEAD = np.array([0.0, -2.0, 156.0])
ABDOMEN = np.array([0.0, 4.6, 30.8])
HIP = np.array([20.0, 0.0, -28.0])
KNEE = np.array([31.0, 22.0, -79.0])
FEMUR = (HIP + KNEE) / 2
FEMUR_DIRECTION = (KNEE - HIP) / np.linalg.norm(KNEE - HIP)
FEMUR_LENGTH = 61.0
FEMUR_RADIUS = 4.2
DONOR = "models/pregnancy_late_ultrasound"
FITTED = {
    "cavum": ("r05", "head"),
    "falx": ("fetal-tail-r01", "head"),
    "thalami": ("r05", "head"),
    "stomach": ("r05", "abdomen"),
    "umbilical-vein": ("r05", "abdomen"),
}


def radii(circumference, proportion):
    first = circumference / math.pi * proportion / 2
    second = first * 1.2
    for _ in range(16):
        current = math.pi * (
            3 * (first + second) - math.sqrt((3 * first + second) * (first + 3 * second))
        )
        second += (circumference - current) / 3.4
    return np.array([first, second])


REGIONS = {
    "head": (HEAD, radii(286, 0.88), np.array([40.8, 53.2]), 29, 0, 0.96),
    "abdomen": (ABDOMEN, radii(286, 0.97), np.array([44, 44.5]), 21, 6, 0.95),
}


def world(local):
    return np.einsum("...j,ij->...i", local, AXES) + ORIGIN


def local(world_mm):
    return np.einsum("...j,ji->...i", world_mm - ORIGIN, AXES)


def region_radius(point, region):
    centre, axes, _, depth, fixed, _ = REGIONS[region]
    x, y, z = (a - b for a, b in zip(point, centre, strict=True))
    longitudinal = np.maximum(abs(z) - fixed, 0) / (depth - fixed)
    return np.sqrt((x / axes[0]) ** 2 + (y / axes[1]) ** 2 + longitudinal**2)


def region_shell(point, region):
    radial = region_radius(point, region)
    inner = REGIONS[region][-1]
    return np.maximum(radial - 1, inner - radial)


def femur_field(point):
    delta = np.stack(
        np.broadcast_arrays(*[a - b for a, b in zip(point, FEMUR, strict=True)]), axis=-1
    )
    axial = delta @ FEMUR_DIRECTION
    radial = np.linalg.norm(delta - axial[..., None] * FEMUR_DIRECTION, axis=-1)
    return np.maximum(abs(axial) - FEMUR_LENGTH / 2, radial - FEMUR_RADIUS)


def ring_surface(axes, depth, fixed, radius):
    angles = np.arange(128) * (2 * np.pi / 128)
    latitude = np.linspace(-np.pi / 2, np.pi / 2, 17)[1:-1]
    levels = (depth - fixed) * radius * np.sin(latitude)
    if fixed:
        levels = np.sort(
            np.r_[
                levels[abs(levels) > 1e-6] + np.sign(levels[abs(levels) > 1e-6]) * fixed,
                -fixed,
                fixed,
            ]
        )
    cross = np.sqrt(radius**2 - (np.maximum(abs(levels) - fixed, 0) / (depth - fixed)) ** 2)
    tip = fixed + radius * (depth - fixed)
    points = [[0.0, 0.0, -tip]]
    faces = []
    previous = None
    for z, width in zip(levels, cross, strict=True):
        keys = np.arange(len(points), len(points) + len(angles))
        following = np.roll(keys, -1)
        points.extend(
            np.column_stack(
                (
                    axes[0] * width * np.cos(angles),
                    axes[1] * width * np.sin(angles),
                    np.full(len(angles), z),
                )
            )
        )
        if previous is None:
            faces.extend(zip(np.zeros(len(keys), dtype=int), following, keys, strict=True))
        else:
            faces.extend(zip(previous, np.roll(previous, -1), following, strict=True))
            faces.extend(zip(previous, following, keys, strict=True))
        previous = keys
    top = len(points)
    points.append([0.0, 0.0, tip])
    faces.extend(zip(previous, np.roll(previous, -1), np.full(len(previous), top), strict=True))
    return np.asarray(points), np.asarray(faces)


def mesh_region(region):
    centre, axes, _, depth, fixed, inner = REGIONS[region]
    joined = []
    for radius in (1, inner):
        points, faces = ring_surface(axes, depth, fixed, radius)
        joined.append(
            trimesh.Trimesh(
                points + centre, faces if radius == 1 else faces[:, ::-1], process=False
            )
        )
    result = trimesh.util.concatenate(joined)
    if not result.is_watertight or not result.is_winding_consistent or result.volume <= 0:
        raise ValueError(f"Closed modeled wall required for {region}")
    return mesh_bytes(world(result.vertices) / VOXEL_MM, result.faces)


def mesh_intracranial_tissue():
    centre, axes, _, depth, fixed, inner_radius = REGIONS["head"]
    points, faces = ring_surface(axes, depth, fixed, inner_radius)
    return mesh_bytes(world(points + centre) / VOXEL_MM, faces)


def mesh_femur():
    rod = trimesh.creation.cylinder(radius=FEMUR_RADIUS, height=FEMUR_LENGTH, sections=128)
    rod.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], FEMUR_DIRECTION))
    return mesh_bytes(world(rod.vertices + FEMUR) / VOXEL_MM, rod.faces)


def fitted_coordinates(points, region, inverse=False):
    centre, axes, native, *_ = REGIONS[region]
    points = np.asarray(points, dtype=np.float64).copy()
    scale = native / axes if inverse else axes / native
    points[..., :2] = centre[:2] + (points[..., :2] - centre[:2]) * scale
    return points


def source_claim(key, owner):
    revision, _ = FITTED[key]
    return next(
        row
        for rev in owner["revisions"]
        if rev["revisionId"] == revision
        for row in rev["exports"]
        if row["id"] == key
    )


def payloads(owner):
    yield "head", mesh_region("head")
    yield "intracranial-tissue", mesh_intracranial_tissue()
    yield "abdomen", mesh_region("abdomen")
    yield "femur", mesh_femur()
    for key, (_, region) in FITTED.items():
        claim = source_claim(key, owner)
        path = REPO / claim["path"]
        points, faces = decode_mesh(verify_bytes(path.read_bytes(), claim), path)
        fitted = fitted_coordinates(local(points.astype(float) * VOXEL_MM), region)
        yield key, mesh_bytes(world(fitted) / VOXEL_MM, faces)


def rebuild(destination, owner, record=None):
    pins = {}
    if record:
        for source in record["sources"]:
            for claim in (source, *source["evidence"]):
                verify_bytes((REPO / claim["path"]).read_bytes(), claim)
        pins = {row["id"]: row for row in record["revisions"][0]["exports"]}
    destination.mkdir(parents=True, exist_ok=True)
    for key, raw in payloads(owner):
        if pins:
            verify_bytes(raw, pins[key])
        (destination / f"{key}.mesh").write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    owner = load_recipe_asset(REPO / DONOR / "asset.record.json")
    rebuild(args.destination, owner, load_recipe_asset(HERE / "asset.record.json"))


if __name__ == "__main__":
    main()
