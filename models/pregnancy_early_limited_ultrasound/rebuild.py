"""Replay the empty uterine cavity and bilateral adnexa in native maternal RAS."""

import argparse
from pathlib import Path

import numpy as np
import pymeshlab
import trimesh
from build_early_pregnancy import uterine_corpus
from geometry import VOXEL_MM
from pregnancy_anatomy import ellipsoid, smooth_union, tapered_segment
from prepare_scenes import mesh_bytes
from skimage.measure import marching_cubes

from assetkit.recipe_inputs import load_recipe_asset
from med_assets.artifacts import verify_bytes

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CAVITY_CENTRE = np.array([0, -18, -13])
CAVITY_RADII = (11.5, 1.05, 25)
ANGLE = np.arctan2(0.446, 0.895)
CAVITY_AXES = np.array(
    [[1, 0, 0], [0, np.cos(ANGLE), np.sin(ANGLE)], [0, -np.sin(ANGLE), np.cos(ANGLE)]]
)
VAGINAL_CENTRE = (0, -42, -84)
VAGINAL_RADII = (20, 7, 12)
OVARY_RADII = (10, 6, 7)
FOLLICLES = (((-2, 0, 1), (3.4, 2.6, 3.4)), ((3, 0, -2), (2.1, 2.5, 2.2)))
OVARIES = {"left": np.array([-39, -17, -10]), "right": np.array([39, -17, -10])}
HISTORICAL_OUTPUTS = {
    "right-ovary": (23072, "473b2788e985adbe2848627af3fe1d0431b03c7c7487a79a8ddcee1c0bd75229"),
    "right-follicles": (46136, "3963bae56bb9e0dc2baf370daebd09f48080e200eca0edc4d227c91b3d196504"),
}


def cavity(xyz):
    local = tuple(
        sum(
            weight * (axis - offset)
            for axis, offset, weight in zip(xyz, CAVITY_CENTRE, row, strict=True)
        )
        for row in CAVITY_AXES.T
    )
    return ellipsoid(local, (0, 0, 0), CAVITY_RADII)


def vaginal_canal(xyz):
    return ellipsoid(xyz, VAGINAL_CENTRE, VAGINAL_RADII)


def uterus_without_sac(xyz):
    cervix = tapered_segment(xyz, (0, -33, -38), (0, -35, -61), 12, 9.5)
    exterior = smooth_union(uterine_corpus(xyz), cervix, 6)
    return np.maximum(exterior, -cavity(xyz))


def ovary(side, xyz):
    return ellipsoid(xyz, OVARIES[side], OVARY_RADII)


def follicles(side, xyz):
    return np.minimum.reduce(
        [ellipsoid(xyz, OVARIES[side] + offset, radii) for offset, radii in FOLLICLES]
    )


def sampled_uterus():
    pitch = 0.5
    start = (-40, -49, -73)
    stop = (40, 17, 31)
    axes = [np.arange(a, b + pitch, pitch) for a, b in zip(start, stop, strict=True)]
    field = uterus_without_sac(np.meshgrid(*axes, indexing="ij", sparse=True))
    if any(np.min(np.take(field, [0, -1], axis=i)) <= 0 for i in range(3)):
        raise ValueError("Uterine surface crosses the mesh bounds")
    vertices, faces, _, _ = marching_cubes(
        field, 0, spacing=(pitch,) * 3, gradient_direction="descent", allow_degenerate=False
    )
    meshes = pymeshlab.MeshSet()
    meshes.add_mesh(pymeshlab.Mesh(vertex_matrix=vertices + start, face_matrix=faces))
    meshes.meshing_decimation_quadric_edge_collapse(
        targetfacenum=8500, preservenormal=True, preservetopology=True, autoclean=True
    )
    uterus = meshes.current_mesh()
    return trimesh.Trimesh(uterus.vertex_matrix(), uterus.face_matrix(), process=False)


def ellipsoid_mesh(centre, radii, axes=None):
    mesh = trimesh.creation.icosphere(subdivisions=3)
    vertices = mesh.vertices * radii
    mesh.vertices = (vertices if axes is None else vertices @ axes.T) + centre
    return mesh


def parts():
    yield "uterus", sampled_uterus()
    yield "empty-cavity", ellipsoid_mesh(CAVITY_CENTRE, CAVITY_RADII, CAVITY_AXES)
    yield "vaginal-canal", ellipsoid_mesh(VAGINAL_CENTRE, VAGINAL_RADII)
    for side, centre in OVARIES.items():
        yield f"{side}-ovary", ellipsoid_mesh(centre, OVARY_RADII)
        yield (
            f"{side}-follicles",
            trimesh.util.concatenate(
                [ellipsoid_mesh(centre + offset, radii) for offset, radii in FOLLICLES]
            ),
        )


def build(destination, record=None):
    if record is None:
        record = load_recipe_asset(HERE / "asset.record.json")
    for source in record["sources"]:
        for claim in [source, *source.get("evidence", [])]:
            verify_bytes((REPO / claim["path"]).read_bytes(), claim)
    pins = {export["id"]: export for export in record["revisions"][0]["exports"]}
    pins.update({source["ref"]["export"]: source for source in record["sources"] if "ref" in source})
    pins.update({
        name: {"path": f"{name}.mesh", "bytes": size, "sha256": digest}
        for name, (size, digest) in HISTORICAL_OUTPUTS.items()
    })
    payloads = {}
    for name, mesh in parts():
        if name not in pins:
            raise ValueError(f"Unexpected or repeated generated anatomy: {name}")
        if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
            raise ValueError(f"Expected closed, consistently wound anatomy: {name}")
        payload = mesh_bytes(mesh.vertices / VOXEL_MM, mesh.faces)
        payloads[name] = verify_bytes(payload, pins.pop(name))
    if pins:
        raise ValueError(f"Missing pinned anatomy: {sorted(pins)}")

    destination.mkdir(parents=True, exist_ok=True)
    for name, payload in payloads.items():
        (destination / f"{name}.mesh").write_bytes(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.destination)


if __name__ == "__main__":
    main()
