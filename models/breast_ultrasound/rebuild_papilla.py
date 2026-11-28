"""Replay the focused papilla from the HRA surfaces and saved acquisition recipe."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
from breast_anatomy import boundary_edges, load_anatomy
from breast_compression import refine_contact_skin
from breast_nipple import focused_anatomy
from build_breast import frames_from_windows, read_breast_tracks
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes
from rebuild import component_labels, concatenate, current, meshset, submesh
from scipy.spatial.distance import cdist

ROUTE = "breast-subareolar"
PRIOR_SHA256 = "b25ec1737486a143029536d379b2854bb11695f5671d9a8b813e2d3542dba37d"


def prior_mesh(skin):
    track = next(track for track in read_breast_tracks() if track["id"] == ROUTE)
    anatomy = focused_anatomy(load_anatomy(skin))
    frames = frames_from_windows(anatomy, ROUTE, track["fieldWidthMm"])
    contacts = np.asarray([frame["contact"] for frame in frames])
    center = contacts.mean(axis=0)
    radius = float(np.linalg.norm(contacts - center, axis=1).max()) + 29
    points, faces = refine_contact_skin(*anatomy.meshes["nipple"], center, radius=radius)
    payload = mesh_bytes(points, faces)
    if sha256(payload).hexdigest() != PRIOR_SHA256:
        raise ValueError("The focused papilla no longer reproduces the frozen baseline")
    return np.ascontiguousarray(points.astype("<f4").astype(float) * VOXEL_MM), faces


def directed_rim(faces):
    successors = dict(boundary_edges(faces).tolist())
    if not successors:
        raise ValueError("Expected an open papilla sheet")
    ring = [min(successors)]
    while (following := successors.pop(ring[-1])) != ring[0]:
        ring.append(following)
    if successors:
        raise ValueError("Expected one simple rim on the open papilla sheet")
    return np.asarray(ring)


def connect_rims(points, outer, inner):
    """Construct an oriented seam with minimum squared bridge lengths."""
    start = cdist(points[outer], points[inner]).argmin()
    i, j = np.unravel_index(start, (len(outer), len(inner)))
    outer = np.roll(outer, -i)
    inner = np.roll(inner[::-1], j - len(inner) + 1)
    outer = np.r_[outer, outer[0]]
    inner = np.r_[inner, inner[0]]
    lengths = cdist(points[outer], points[inner])
    cost = np.full(lengths.shape, np.inf)
    step_outer = np.zeros(lengths.shape, dtype=bool)
    cost[0, 0] = 0
    for i in range(len(outer)):
        for j in range(len(inner)):
            if i == j == 0:
                continue
            advance_outer = cost[i - 1, j] if i else np.inf
            advance_inner = cost[i, j - 1] if j else np.inf
            step_outer[i, j] = advance_outer <= advance_inner
            cost[i, j] = min(advance_outer, advance_inner) + lengths[i, j] ** 2
    i, j = len(outer) - 1, len(inner) - 1
    seam = []
    while i or j:
        if step_outer[i, j]:
            seam.append((outer[i], outer[i - 1], inner[j]))
            i -= 1
        else:
            seam.append((outer[i], inner[j - 1], inner[j]))
            j -= 1
    return np.asarray(seam)


def shell(points, faces, side):
    chosen = (points[faces, 0] * side > 0).all(axis=1)
    vertices, triangles = submesh(points, faces, chosen)
    vertices, indices = np.unique(vertices, axis=0, return_inverse=True)
    triangles = indices[triangles]
    if side > 0:
        if len(boundary_edges(triangles)):
            raise ValueError("The right papilla should already have its authored base")
        return vertices, triangles
    groups = component_labels(vertices, triangles)
    if len(np.unique(groups)) != 2:
        raise ValueError("Expected two open sheets on the left papilla")
    rims = [directed_rim(triangles[groups[triangles[:, 0]] == index]) for index in (0, 1)]
    return vertices, np.concatenate((triangles, connect_rims(vertices, *rims)))


def reduce_shell(vertices, faces, target):
    meshes = meshset(vertices, faces)
    meshes.meshing_decimation_quadric_edge_collapse(
        targetfacenum=target,
        qualitythr=0.3,
        preservenormal=True,
        preservetopology=True,
        planarquadric=True,
        optimalplacement=False,
    )
    return current(meshes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path, help="Pinned HRA female skin v1.3 GLB")
    parser.add_argument("output", type=Path)
    parser.add_argument("--references", action="store_true")
    args = parser.parse_args()
    source = prior_mesh(args.skin)
    right, left = (shell(*source, side) for side in (1, -1))
    vertices, faces = concatenate((reduce_shell(*right, 6400), reduce_shell(*left, 1600)))
    args.output.mkdir(parents=True)
    (args.output / "nipple.mesh").write_bytes(mesh_bytes(vertices / VOXEL_MM, faces))
    if args.references:
        for kind, (points, triangles) in (
            ("case", source),
            ("dense", concatenate((right, left))),
        ):
            np.savez(args.output / f"nipple-{kind}.npz", vertices=points, faces=triangles)


if __name__ == "__main__":
    main()
