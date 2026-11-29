"""Rebuild the 20-week modeled scene ports from the authored zero surfaces."""

import argparse
from pathlib import Path

import numpy as np
import pymeshlab
from geometry import VOXEL_MM
from gestational_anatomy import MATERNAL_PARTS, TEMPLATE_FIELDS, Gestation
from prepare_scenes import mesh_bytes
from skimage.measure import marching_cubes

# Native sample step in mm, target triangles, dense fairing passes, and face quality penalty.
PORTS = {
    "fetus": (0.60, 8000, 0, 0.3),
    "calvarium": (0.34, 8000, 2, 0.3),
    "heart": (0.32, 3500, 2, 0.3),
    "spine": (0.25, 8000, 0, 0.6),
    "placenta": (0.55, 8000, 0, 0.3),
    "femur": (0.30, 3000, 2, 0.3),
}


def reference(model, name, step):
    """Sample the authored field in its own grid, then apply the native pose."""
    field, low, high, _ = model.native_bounds(name)
    axes = [np.arange(a, b + step, step, dtype=np.float32) for a, b in zip(low, high, strict=True)]
    values = np.empty(tuple(len(axis) for axis in axes), dtype=np.float32)
    for start in range(0, len(axes[0]), 12):
        slab = [axes[0][start : start + 12], *axes[1:]]
        values[start : start + 12] = field(np.meshgrid(*slab, indexing="ij", sparse=True))
    if any(np.min(np.take(values, [0, -1], axis=axis)) <= 0 for axis in range(3)):
        raise ValueError(f"{name}: authored surface reaches the extraction bounds")
    vertices, faces, _, _ = marching_cubes(
        values, 0, spacing=(step,) * 3, gradient_direction="ascent", allow_degenerate=False
    )
    vertices += low
    if name in TEMPLATE_FIELDS:
        vertices = np.column_stack(model.forward_template(vertices.T))
    if name not in MATERNAL_PARTS:
        vertices = np.einsum("ij,vj->vi", model.rotation, vertices) + model.stage.centre
    # The field is negative inside. Reverse ascent traversal for outward material winding.
    return vertices.astype(float), faces[:, ::-1]


def detail_weights(model, name, vertices):
    """Spend more of the face budget at the digit tips, face, and placental rim."""
    if name not in {"fetus", "placenta"}:
        return {}
    x, y, z = model.local_coordinates(vertices.T)
    if name == "fetus":
        detail = np.maximum.reduce(
            [
                np.exp(
                    -(((np.abs(x) - 26) / 14) ** 4) - ((y - 35) / 11) ** 4 - ((z - 53) / 12) ** 4
                ),
                np.exp(
                    -(((np.abs(x) - 20) / 14) ** 4) - ((y - 34) / 10) ** 4 - ((z + 1) / 13) ** 4
                ),
                0.25 * np.exp(-((x / 14) ** 4) - ((y - 30) / 9) ** 4 - ((z - 98) / 11) ** 4),
            ]
        )
    else:
        cx, cz = model.stage.placenta_site_xz
        rx, _, rz = model.stage.placental_extent
        radial = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2
        detail = np.exp(-(((radial - 0.99) / 0.17) ** 2))
    return {"v_scalar_array": 1 + 3 * detail}


def reduce(model, name, vertices, faces, target, passes, quality):
    mesh = pymeshlab.MeshSet()
    weights = detail_weights(model, name, vertices)
    mesh.add_mesh(pymeshlab.Mesh(vertex_matrix=vertices, face_matrix=faces, **weights))
    if passes:
        mesh.apply_coord_taubin_smoothing(lambda_=0.5, mu=-0.53, stepsmoothnum=passes)
    mesh.meshing_decimation_quadric_edge_collapse(
        targetfacenum=target,
        qualitythr=quality,
        preservenormal=True,
        preservetopology=True,
        planarquadric=bool(passes),
        planarweight=0.001,
        qualityweight=bool(weights),
        autoclean=True,
    )
    candidate = mesh.current_mesh()
    return candidate.vertex_matrix(), candidate.face_matrix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--only", choices=PORTS, action="append")
    parser.add_argument(
        "--reference", action="store_true", help="Save the dense field surfaces for assessment"
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    model = Gestation("mid")
    for name in args.only or PORTS:
        step, target, passes, quality = PORTS[name]
        vertices, faces = reference(model, name, step)
        if args.reference:
            np.savez(args.output / f"{name}-field.npz", vertices=vertices, faces=faces)
        points, triangles = reduce(model, name, vertices, faces, target, passes, quality)
        (args.output / f"{name}.mesh").write_bytes(mesh_bytes(points / VOXEL_MM, triangles))
        print(f"{name}: {len(faces):,} dense triangles → {len(triangles):,} packed", flush=True)


if __name__ == "__main__":
    main()
