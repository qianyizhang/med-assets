"""Fit the governed r02 atlas-adapted capsule to the worked bilateral node tasks."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from axilla_anatomy import WINDOW_XZ, load_anatomy
from breast_anatomy import FEMALE_SKIN, AnteriorSurface, mesh_for
from build_abdomen import axes
from delivery import decode_mesh
from display_body import atlas
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DONOR = "models/axilla_ultrasound/exports/r02"
DONOR_HASHES = {
    "axillary-node": "cb3ce959507f0f0f29d5a45b281979fc328ed211972436be697a9311d288264b",
    "fatty-hilum": "92e598fee343923009c8a5ae82cdcef13b78d6c38fdd6dceafdc82bc96bb5967",
}
SKIN_SHA = "0fc377c7a2e7e9644b81d318feda9d0b2c5a38f39bd14e74966f8b6364eb0a78"
RIGHT_LENGTH_MM = 28.27
RIGHT_DEPTH_SCALE = 0.97
RIGHT_BUMP_MM = 1.26
RIGHT_HILUM_LENGTH_SCALE = 0.91
RIGHT_HILUM_DEPTH_SCALE = 0.53
RIGHT_HILUM_OFFSET_MM = (0.9, -0.24, 0.70)
LEFT_HILUM_DEPTH_SCALE = 0.80


def donor(part):
    path = REPO / DONOR / (part + ".mesh")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != DONOR_HASHES[part]:
        raise ValueError(f"Changed governed r02 source: {part}")
    vertices, faces = decode_mesh(raw, str(path))
    return vertices.astype(float), faces.copy()


def left_landmark(skin_path, right_basis):
    doc, binary = atlas(skin_path, SKIN_SHA)
    exterior = AnteriorSurface(*mesh_for(doc, binary, "VH_F_skin"))
    right_x, z = WINDOW_XZ
    x = -right_x
    contact = exterior.contact(x, z)
    dx = (exterior.contact(x + 0.4, z)[1] - exterior.contact(x - 0.4, z)[1]) / 0.8
    dz = (exterior.contact(x, z + 0.4)[1] - exterior.contact(x, z - 0.4)[1]) / 0.8
    outward = [-dx, 1, -dz]
    marker = -(right_basis[:, 0] * [-1, 1, 1])
    basis = axes(outward, marker)
    center = contact + 16.0 / VOXEL_MM * basis[:, 2]
    return contact, center, basis


def fit(skin_path=FEMALE_SKIN):
    anatomy = load_anatomy(skin_path)
    left_contact, left_node, left_basis = left_landmark(skin_path, anatomy.basis)
    outer, outer_faces = donor("axillary-node")
    inner, inner_faces = donor("fatty-hilum")
    local_outer = np.einsum("ij,jk->ik", outer - anatomy.node, anatomy.basis) * VOXEL_MM
    local_inner = np.einsum("ij,jk->ik", inner - anatomy.node, anatomy.basis) * VOXEL_MM

    right_outer = local_outer.copy()
    right_outer[:, 0] *= RIGHT_LENGTH_MM / np.ptp(local_outer[:, 0])
    right_outer[:, 2] *= RIGHT_DEPTH_SCALE
    u, v, w = right_outer.T
    # This smooth anterior deformation leaves the hilar surface and posterior
    # cortex stationary and preserves the donor capsule's spatial variation.
    local_bump = np.exp(-((u - 1.9) / 6.2) ** 2 - (v / 3.1) ** 2)
    anterior = np.clip(-w / 3.8, 0, 1)
    w -= RIGHT_BUMP_MM * local_bump * anterior
    right_inner = local_inner * [RIGHT_HILUM_LENGTH_SCALE, 0.76, RIGHT_HILUM_DEPTH_SCALE]
    right_inner += RIGHT_HILUM_OFFSET_MM

    left_outer = local_outer.copy()
    left_inner = local_inner * [1.04, 1.0, LEFT_HILUM_DEPTH_SCALE]
    left_inner[:, 2] += 0.27

    def world(points, center, basis):
        return (center + np.einsum("ij,kj->ik", points, basis) / VOXEL_MM).astype(np.float32)

    meshes = {
        "right-capsule": (world(right_outer, anatomy.node, anatomy.basis), outer_faces),
        "right-hilum": (world(right_inner, anatomy.node, anatomy.basis), inner_faces),
        "left-capsule": (world(left_outer, left_node, left_basis), outer_faces),
        "left-hilum": (world(left_inner, left_node, left_basis), inner_faces),
    }
    landmarks = {
        "right": {"contact": anatomy.contact.tolist(), "center": anatomy.node.tolist(), "basis": anatomy.basis.tolist()},
        "left": {"contact": left_contact.tolist(), "center": left_node.tolist(), "basis": left_basis.tolist()},
    }
    return meshes, landmarks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skin", type=Path, default=FEMALE_SKIN)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    meshes, landmarks = fit(args.skin)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, (vertices, faces) in meshes.items():
        (args.output / f"{name}.mesh").write_bytes(mesh_bytes(vertices, faces))
    (args.output / "landmarks.json").write_text(json.dumps(landmarks, indent=2) + "\n")


if __name__ == "__main__":
    main()
