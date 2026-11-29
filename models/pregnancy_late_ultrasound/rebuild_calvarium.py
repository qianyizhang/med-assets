"""Rebuild the late-stage calvarial port and its exact authored field controls."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pymeshlab
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]
PITCH_MM = 0.30
SIGMA_MM = 0.19
TRIANGLES = 8000


def reference():
    """Extract controls in fetal template coordinates, then apply the late pose."""
    model = Gestation("late")
    field, lo, hi, _ = model.native_bounds("calvarium")
    axes = [
        np.arange(a, b + PITCH_MM, PITCH_MM, dtype=np.float32) for a, b in zip(lo, hi, strict=True)
    ]
    values = field(np.meshgrid(*axes, indexing="ij", sparse=True))
    if any(np.min(np.take(values, [0, -1], axis=axis)) <= 0 for axis in range(3)):
        raise ValueError("Calvarial surface crosses the authored field bounds")

    def extract(sample):
        vertices, faces, _, _ = marching_cubes(
            sample,
            0,
            spacing=(PITCH_MM,) * 3,
            gradient_direction="ascent",
            allow_degenerate=False,
        )
        posed = np.column_stack(model.forward_template((vertices.astype(float) + lo).T))
        posed = np.einsum("ij,vj->vi", model.rotation, posed) + model.stage.centre
        a, b, c = posed[faces].transpose(1, 0, 2)
        if np.einsum("ij,ij->", a, np.cross(b, c)) < 0:
            faces = faces[:, ::-1]
        return posed, faces

    return extract(values), extract(gaussian_filter(values, SIGMA_MM / PITCH_MM))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    config = json.loads((OWNER / "reference.json").read_bytes())
    for entry in config["sourceFiles"]:
        source = REPO / entry["path"]
        if sha256(source.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"The authored reference changed: {source}")
    (rv, rf), (vertices, faces) = reference()
    mesh = pymeshlab.MeshSet()
    mesh.add_mesh(
        pymeshlab.Mesh(
            vertex_matrix=vertices,
            face_matrix=faces.astype(np.int32),
            v_scalar_array=np.ones(len(vertices)),
        )
    )
    mesh.meshing_decimation_quadric_edge_collapse(
        targetfacenum=TRIANGLES,
        qualitythr=0.3,
        preservenormal=True,
        preservetopology=True,
        planarquadric=False,
        planarweight=0.001,
        qualityweight=False,
        autoclean=True,
    )
    candidate = mesh.current_mesh()
    args.output.mkdir(parents=True)
    (args.output / "calvarium.mesh").write_bytes(
        mesh_bytes(
            candidate.vertex_matrix() / config["millimetresPerUnit"], candidate.face_matrix()
        )
    )
    np.savez(
        args.output / "calvarium.npz",
        reference_vertices=rv,
        reference_faces=rf,
        faired_vertices=vertices,
        faired_faces=faces,
    )


if __name__ == "__main__":
    main()
