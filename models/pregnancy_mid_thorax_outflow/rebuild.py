"""Pack the exact 20-week pulmonary envelope with denser samples at grazing sections."""

import argparse
from pathlib import Path

import gestational_anatomy as native
import numpy as np
import pymeshlab
import trimesh
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes
from skimage.measure import marching_cubes

from assetkit.recipe_inputs import load_recipe_asset
from med_assets.artifacts import verify_bytes

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PITCH_MM = 0.12
TRIANGLES = 6500


def payload():
    model = native.Gestation("mid")
    field, lower, upper, _ = model.native_bounds("pulmonary_outflow")
    grid = [np.arange(a, b + PITCH_MM, PITCH_MM) for a, b in zip(lower, upper, strict=True)]
    samples = field(np.meshgrid(*grid, indexing="ij", sparse=True))
    if any(np.min(np.take(samples, [0, -1], axis=axis)) <= 0 for axis in range(3)):
        raise ValueError("Pulmonary outflow exceeds the authored extraction bounds")
    points, triangles, _, _ = marching_cubes(
        samples, 0, spacing=(PITCH_MM,) * 3, gradient_direction="descent", allow_degenerate=False
    )
    glf = pymeshlab.MeshSet()
    glf.add_mesh(pymeshlab.Mesh(vertex_matrix=points + lower, face_matrix=triangles))
    glf.meshing_decimation_quadric_edge_collapse(
        targetfacenum=TRIANGLES,
        qualitythr=0.4,
        preservenormal=True,
        preservetopology=True,
        autoclean=True,
    )
    result = glf.current_mesh()
    points, triangles = result.vertex_matrix(), result.face_matrix()
    mesh = trimesh.Trimesh(points, triangles, process=False)
    if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
        raise ValueError("Expected a closed, outward-wound pulmonary model")
    world = (
        np.column_stack(model.forward_template(points.T)) @ model.rotation.T + model.stage.centre
    )
    return mesh_bytes(world / VOXEL_MM, triangles)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    for source in record["sources"]:
        for claim in (source, *source["evidence"]):
            verify_bytes((REPO / claim["path"]).read_bytes(), claim)
    data = verify_bytes(payload(), record["revisions"][0]["exports"][0])
    args.destination.mkdir(parents=True, exist_ok=True)
    (args.destination / "pulmonary-outflow.mesh").write_bytes(data)


if __name__ == "__main__":
    main()
