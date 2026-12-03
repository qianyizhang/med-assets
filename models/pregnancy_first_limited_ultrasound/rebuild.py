"""Fit the 12-week first-trimester source anatomy to the limited visit."""

import argparse
from pathlib import Path

import numpy as np
import pymeshlab
import trimesh
from delivery import decode_mesh
from geometry import VOXEL_MM
from pregnancy_anatomy import (
    FIELDS,
    LIMB_COORDS,
    LIMB_RADII,
    ellipsoid,
    smooth_union,
    tapered_segment,
)
from prepare_scenes import mesh_bytes
from skimage.measure import marching_cubes
from worked_slicer.first_trimester_placement import place_ellipsoid

from assetkit.recipe_inputs import load_recipe_asset
from med_assets.artifacts import verify_bytes

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCALE = 59 / 63
BASE_Z = np.array([-40.0, -16.125481469910067, -9.0, 40.0, 49.44107111116423, 60.0])
FITTED_Z = SCALE * np.array([-40.0, -15.6, -9.0, 40.0, 47.4, 60.0])
DONORS = {
    "fetus": ("r01", "fetus"),
    "calvarium": ("calvarium-r01", "calvarium"),
    "falx": ("fetal-detail-surfaces-r01", "falx"),
    "choroid-plexus": ("choroid-plexus-r01", "choroid-plexus"),
    "fetal-bladder": ("fetal-landmarks-r01", "fetal-bladder"),
    "nasal-bone": ("fetal-detail-surfaces-r01", "nasal-bone"),
    "spinal-echoes": ("fetal-detail-surfaces-r01", "spinal-echoes"),
}
SOURCE_SLOTS = {
    "choroid-plexus": "choroid_plexus",
    "fetal-bladder": "fetal_bladder",
    "nasal-bone": "nasal_bone",
    "spinal-echoes": "spinal_echoes",
}
HEART_CENTRE = (0, -1.2, 11.7 * SCALE)
HEART_RADII = (3.75, 3.4, 3.65)
STOMACH_CENTRE = (-3.3, 3.8, -2.9 * SCALE)
STOMACH_RADII = (2.9, 2.8, 3.6)
NT_Y = -10.9
NT_Z = 21.5 * SCALE
LIMBS = ("right-arm", "left-arm", "right-leg", "left-leg")
OS = (0, 1.0, -36.36)
CANAL_END = (0, -14, -53)


def fit_xyz(points):
    result = np.array(points, dtype=np.float64, copy=True)
    result[:, 2] = np.interp(result[:, 2], BASE_Z, FITTED_Z)
    return result


def native_coordinates(xyz):
    x, y, z = xyz
    return x, y, np.interp(z, FITTED_Z, BASE_Z)


def fitted_fetus_part(key, xyz):
    slot = SOURCE_SLOTS.get(key, key)
    return FIELDS[slot][0](native_coordinates(xyz))


def heart(xyz):
    return ellipsoid(xyz, HEART_CENTRE, HEART_RADII)


def stomach(xyz):
    return ellipsoid(xyz, STOMACH_CENTRE, STOMACH_RADII)


def cervical_canal(xyz):
    return tapered_segment(xyz, OS, CANAL_END, 1.05, 1.35)


def nuchal_fields(xyz):
    """Keep the frozen case's subcutaneous band, posterior skin and oblique amnion separate."""
    x, y, z = xyz
    oval = 1 - (x / 6) ** 2 - ((z - NT_Z) / 7) ** 2
    taper = np.sqrt(np.maximum(0, oval))
    outer = NT_Y - 1.5 * taper
    margin = -oval
    return {
        "nuchal-fluid": np.maximum.reduce(np.broadcast_arrays(outer - y, y - NT_Y, margin)),
        "posterior-skin": np.maximum(margin, np.abs(y - outer + 0.22) - 0.25),
        "amnion-fold": np.maximum(margin, np.abs(y - outer + 1.5 + 0.4 * x) - 0.32),
    }


def limb_field(key, xyz):
    index = LIMBS.index(key)
    coords, radii = LIMB_COORDS[index], LIMB_RADII[index]
    native = native_coordinates(xyz)
    a = tapered_segment(native, coords[0], coords[1], radii[0], radii[1])
    b = tapered_segment(native, coords[1], coords[2], radii[1], radii[2])
    c = tapered_segment(native, coords[2], coords[3], radii[2], radii[3])
    return smooth_union(smooth_union(a, b, 1.5), c, 1.5)


def placements(record):
    return {
        key: place_ellipsoid(REPO, record, donor, center, radii)
        for key, donor, center, radii in (
            ("cardiac-region", "model-heart", HEART_CENTRE, HEART_RADII),
            ("stomach", "stomach", STOMACH_CENTRE, STOMACH_RADII),
        )
    }


def field_mesh(field, lo, hi, pitch, budget):
    axes = [np.arange(a, b + pitch, pitch) for a, b in zip(lo, hi, strict=True)]
    values = field(np.meshgrid(*axes, indexing="ij", sparse=True))
    if any(np.min(np.take(values, [0, -1], axis=i)) <= 0 for i in range(3)):
        raise ValueError("Authored surface crosses its mesh bounds")
    vertices, faces, _, _ = marching_cubes(
        values, 0.0, spacing=(pitch,) * 3, gradient_direction="descent", allow_degenerate=False
    )
    if len(faces) <= budget:
        return vertices + lo, faces
    meshes = pymeshlab.MeshSet()
    meshes.add_mesh(pymeshlab.Mesh(vertex_matrix=vertices + lo, face_matrix=faces))
    meshes.meshing_decimation_quadric_edge_collapse(
        targetfacenum=budget, preservenormal=True, preservetopology=True, autoclean=True
    )
    result = meshes.current_mesh()
    return result.vertex_matrix(), result.face_matrix()


def outputs(owner):
    for key, (revision, port) in DONORS.items():
        candidate = next(r for r in owner["revisions"] if r["revisionId"] == revision)
        claim = next(e for e in candidate["exports"] if e["id"] == port)
        source = REPO / claim["path"]
        points, faces = decode_mesh(verify_bytes(source.read_bytes(), claim), source)
        yield key, fit_xyz(points * VOXEL_MM), faces
    for name in ("nuchal-fluid", "posterior-skin", "amnion-fold"):
        yield (
            name,
            *field_mesh(
                lambda xyz, name=name: nuchal_fields(xyz)[name],
                (-6.5, -18.5, 12.6),
                (6.5, -8.5, 27.8),
                0.09,
                2700,
            ),
        )
    for key, coords in zip(LIMBS, LIMB_COORDS, strict=True):
        points = fit_xyz(coords)
        lo, hi = points.min(axis=0) - 6, points.max(axis=0) + 6
        yield key, *field_mesh(lambda xyz, key=key: limb_field(key, xyz), lo, hi, 0.26, 2200)
    yield "cervical-canal", *field_mesh(cervical_canal, (-2, -16, -55), (2, 3, -34), 0.18, 1200)


def build(destination, owner, record=None):
    pins = {}
    if record:
        for source in record["sources"]:
            for claim in (source, *source.get("evidence", [])):
                verify_bytes((REPO / claim["path"]).read_bytes(), claim)
        pins = {row["id"]: row for row in record["revisions"][0]["exports"]}
        placements(record)
    destination.mkdir(parents=True, exist_ok=True)
    for key, points, faces in outputs(owner):
        mesh = trimesh.Trimesh(points, faces, process=False)
        if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
            raise ValueError(f"Expected consistently wound, closed anatomy: {key}")
        data = mesh_bytes(points / VOXEL_MM, faces)
        if pins:
            verify_bytes(data, pins[key])
        (destination / f"{key}.mesh").write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    owner = load_recipe_asset(HERE.parent / "pregnancy_first_ultrasound/asset.record.json")
    build(args.destination, owner, load_recipe_asset(HERE / "asset.record.json"))


if __name__ == "__main__":
    main()
