"""Replay the normal seven-week worked embryo, cardiac and ovarian surfaces."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh
from delivery import decode_mesh
from prepare_scenes import mesh_bytes

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MM_PER_UNIT = 1.5
EMBRYO_Z_ORIGIN_MM = 1.35
EMBRYO_Z_RATIO = 1.07

# In millimetres in the authored maternal frame. These are the exact ovary
# and follicle fields from the frozen worked pregnancy acquisition.
ADNEXA = {}
for side, x in (("left", -39), ("right", 39)):
    ADNEXA[side + "-ovary"] = [((x, -17, -10), (10, 6, 7))]
    ADNEXA[side + "-follicles"] = [
        ((x - 2, -17, -9), (3.4, 2.6, 3.4)),
        ((x + 3, -17, -12), (2.1, 2.5, 2.2)),
    ]

DONORS = {
    "embryo": REPO / "models/pregnancy_early_ultrasound/exports/r01/embryo.mesh",
    "cardiac-region": REPO
    / "models/pregnancy_early_ultrasound_context/exports/r01/cardiac-region.mesh",
}
HISTORICAL_OUTPUTS = {
    "right-ovary": (23072, "473b2788e985adbe2848627af3fe1d0431b03c7c7487a79a8ddcee1c0bd75229"),
    "right-follicles": (46136, "3963bae56bb9e0dc2baf370daebd09f48080e200eca0edc4d227c91b3d196504"),
}


def calibrated_points(points):
    result = np.array(points, dtype=float, copy=True)
    result[..., 2] = EMBRYO_Z_ORIGIN_MM + (result[..., 2] - EMBRYO_Z_ORIGIN_MM) / EMBRYO_Z_RATIO
    return result


def packed_meshes():
    result = {}
    for part, path in DONORS.items():
        vertices, faces = decode_mesh(path.read_bytes(), path)
        result[part] = mesh_bytes(calibrated_points(vertices * MM_PER_UNIT) / MM_PER_UNIT, faces)
    for part, surfaces in ADNEXA.items():
        meshes = []
        for center, axes in surfaces:
            sphere = trimesh.creation.icosphere(subdivisions=3)
            sphere.vertices = (sphere.vertices * axes + center) / MM_PER_UNIT
            meshes.append(sphere)
        mesh = trimesh.util.concatenate(meshes)
        result[part] = mesh_bytes(mesh.vertices, mesh.faces)
    return result


def verify(path, pin):
    raw = path.read_bytes()
    if len(raw) != pin["bytes"] or sha256(raw).hexdigest() != pin["sha256"]:
        raise ValueError(f"Asset input identity changed: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    for source in record["sources"]:
        verify(REPO / source["path"], source)
    meshes = packed_meshes()
    for pin in record["revisions"][0]["exports"]:
        part = pin["id"]
        mesh = meshes[part]
        if len(mesh) != pin["bytes"] or sha256(mesh).hexdigest() != pin["sha256"]:
            raise ValueError(f"Replay output differs from the registered export: {part}")
    for part, (size, digest) in HISTORICAL_OUTPUTS.items():
        mesh = meshes[part]
        if len(mesh) != size or sha256(mesh).hexdigest() != digest:
            raise ValueError(f"Replay output differs from the historical export: {part}")
    args.output.mkdir(parents=True)
    for part, mesh in meshes.items():
        (args.output / (part + ".mesh")).write_bytes(mesh)


if __name__ == "__main__":
    main()
