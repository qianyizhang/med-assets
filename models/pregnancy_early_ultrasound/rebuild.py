"""Build registered display ports from the seven-week modeled field."""

import argparse
from pathlib import Path

import numpy as np
import pymeshlab
from build_early_pregnancy import FIELDS
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes
from skimage.measure import marching_cubes

# Native sample step in mm and final triangle count.
PORTS = {
    "uterus": (0.35, 7000),
    "gestational-sac": (0.14, 3000),
    "yolk-sac": (0.055, 1800),
    "amnion": (0.08, 4200),
    "embryo": (0.07, 3000),
}


def reference(name, step):
    field, low, high, _ = FIELDS[name.replace("-", "_")]
    axes = [np.arange(a, b + step, step, dtype=np.float32) for a, b in zip(low, high, strict=True)]
    values = np.empty(tuple(len(axis) for axis in axes), dtype=np.float32)
    for start in range(0, len(axes[0]), 16):
        slab = [axes[0][start : start + 16], *axes[1:]]
        values[start : start + 16] = field(np.meshgrid(*slab, indexing="ij", sparse=True))
    if any(np.min(np.take(values, [0, -1], axis=axis)) <= 0 for axis in range(3)):
        raise ValueError(f"{name}: authored surface reaches the extraction bounds")
    xyz, faces, _, _ = marching_cubes(
        values, 0, spacing=(step,) * 3, gradient_direction="descent", allow_degenerate=False
    )
    return xyz + low, faces


def reduce(name, points, faces, target):
    meshes = pymeshlab.MeshSet()
    meshes.add_mesh(pymeshlab.Mesh(vertex_matrix=points, face_matrix=faces))
    # The uterine corpus is broad. Keep more triangles on its shallow surfaces
    # than on the rounded embryo and thin concentric walls.
    if name == "uterus":
        meshes.apply_coord_taubin_smoothing(stepsmoothnum=2, lambda_=0.5, mu=-0.53)
    meshes.meshing_decimation_quadric_edge_collapse(
        targetfacenum=target,
        qualitythr=0.3,
        preservenormal=True,
        preservetopology=True,
        planarquadric=name == "uterus",
        planarweight=0.001,
        autoclean=True,
    )
    result = meshes.current_mesh()
    return result.vertex_matrix(), result.face_matrix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", action="store_true")
    parser.add_argument("--only", choices=PORTS, action="append")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    for name in args.only or PORTS:
        step, target = PORTS[name]
        xyz, faces = reference(name, step)
        if args.reference:
            np.savez(args.output / f"{name}-field.npz", vertices=xyz, faces=faces)
        points, triangles = reduce(name, xyz, faces, target)
        (args.output / f"{name}.mesh").write_bytes(mesh_bytes(points / VOXEL_MM, triangles))
        print(f"{name}: {len(faces):,} dense triangles → {len(triangles):,} packed", flush=True)


if __name__ == "__main__":
    main()
