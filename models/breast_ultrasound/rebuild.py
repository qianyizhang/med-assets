"""Replay the Wave 3A breast display ports from the pinned HRA acquisition geometry."""

import argparse
import hashlib
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import point_cloud_utils as pcu
import pymeshlab as ml
from breast_anatomy import boundary_edges, load_anatomy
from breast_layers import layered_stroma, survey_supine_profile
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]


def meshset(vertices, faces):
    mesh = ml.MeshSet()
    mesh.add_mesh(ml.Mesh(vertices.astype(np.float64), faces.astype(np.int32)))
    return mesh


def current(mesh):
    surface = mesh.current_mesh()
    return surface.vertex_matrix(), surface.face_matrix()


def concatenate(surfaces):
    vertices, faces, base = [], [], 0
    for points, triangles in surfaces:
        vertices.append(points)
        faces.append(triangles + base)
        base += len(points)
    return np.concatenate(vertices), np.concatenate(faces)


def component_labels(vertices, faces):
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    graph = coo_array((np.ones(len(edges)), tuple(edges.T)), shape=(len(vertices), len(vertices)))
    return connected_components(graph, directed=False)[1]


def submesh(vertices, faces, mask):
    used, indices = np.unique(faces[mask], return_inverse=True)
    return vertices[used], indices.reshape(-1, 3).astype(np.int32)


def simplify(vertices, faces, target):
    mesh = meshset(vertices, faces)
    mesh.meshing_decimation_quadric_edge_collapse(
        targetfacenum=target,
        qualitythr=0.5,
        preservenormal=True,
        preservetopology=True,
        planarquadric=True,
    )
    return current(mesh)


def closed_rim(front_faces):
    successors = dict(boundary_edges(front_faces).tolist())
    first = next(iter(successors))
    ring = [first]
    while (following := successors.pop(ring[-1])) != first:
        ring.append(following)
    if successors:
        raise ValueError("The mantle reference must have one paired rim")
    return np.asarray(ring)


def loft_strip(first, second):
    start_next = np.roll(first, -1)
    end_next = np.roll(second, -1)
    return np.concatenate(
        (
            np.column_stack((first, second, start_next)),
            np.column_stack((start_next, second, end_next)),
        )
    )


def fair_mantle_rim(vertices, faces):
    """Round the authored heightfield's stepped rim while preserving its paired surfaces."""
    count = len(vertices) // 2
    front, back = vertices[:count].copy(), vertices[count:].copy()
    if not np.array_equal(front[:, [0, 2]], back[:, [0, 2]]):
        raise ValueError("The mantle reference lost its paired front and back grid")
    forward = faces[faces.max(axis=1) < count]
    backward = faces[faces.min(axis=1) >= count]
    ring = closed_rim(forward)
    xz = front[ring][:, [0, 2]]
    fair = gaussian_filter1d(xz, 1.5, axis=0, mode="wrap")
    delta = fair - xz
    travel = np.linalg.norm(delta, axis=1)
    fair = xz + delta * np.minimum(1, 0.75 / np.maximum(travel, 1e-10))[:, None]

    tangent = np.roll(fair, -1, axis=0) - np.roll(fair, 1, axis=0)
    outward = np.column_stack((tangent[:, 1], -tangent[:, 0]))
    x, z = fair.T
    winding = np.sign(np.sum(x * np.roll(z, -1) - z * np.roll(x, -1)))
    outward *= winding / np.linalg.norm(outward, axis=1)[:, None]
    anterior = gaussian_filter1d(front[ring, 1], 0.32, mode="wrap")
    posterior = gaussian_filter1d(back[ring, 1], 0.32, mode="wrap")
    radius = np.minimum((anterior - posterior) * 0.35, 0.8)
    inner_rim = fair - outward * radius[:, None]
    front[np.ix_(ring, [0, 2])] = inner_rim
    back[np.ix_(ring, [0, 2])] = inner_rim
    front[ring, 1] = anterior
    back[ring, 1] = posterior

    points = [front, back]
    triangles = [forward, backward]
    offset = 2 * count
    previous = ring
    angles = np.linspace(0, np.pi / 2, 5)[1:]
    for height, orientation, arc in ((anterior, -1, angles), (posterior, 1, angles[::-1])):
        for angle in arc:
            x, z = (fair - outward * ((1 - np.sin(angle)) * radius)[:, None]).T
            y = height + orientation * radius * (1 - np.cos(angle))
            points.append(np.column_stack((x, y, z)))
            current_ring = offset + np.arange(len(ring))
            triangles.append(loft_strip(previous, current_ring))
            offset += len(ring)
            previous = current_ring
    triangles.append(loft_strip(previous, ring + count))
    return np.concatenate(points), np.concatenate(triangles)


def repair_duct_contacts(vertices, faces):
    """Make a local exterior union of source shells whose tips intersect."""
    mesh = meshset(vertices, faces)
    mesh.compute_selection_by_self_intersections_per_face()
    contacts = mesh.current_mesh().face_selection_array()
    labels = component_labels(vertices, faces)
    overlapping = np.unique(labels[faces[contacts, 0]])
    if len(overlapping) != 13:
        raise ValueError(f"Expected 13 overlapping terminal shells, found {len(overlapping)}")
    affected = np.isin(labels, overlapping)
    untouched = submesh(vertices, faces, ~affected[faces[:, 0]])

    # Evaluate each watertight input shell separately. Taking the minimum of
    # their signed distances removes buried contact faces inside the envelope.
    step = 0.10
    points = vertices[affected]
    low = np.floor(points.min(0) / step).astype(int) - 4
    high = np.ceil(points.max(0) / step).astype(int) + 4
    axes = [np.arange(a, b + 1, dtype=float) * step for a, b in zip(low, high, strict=True)]
    shape = tuple(len(axis) for axis in axes)
    coordinates = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    union = np.full(len(coordinates), step * 2)
    for group in overlapping:
        points, triangles = submesh(vertices, faces, labels[faces[:, 0]] == group)
        nearby = np.all(
            (coordinates >= points.min(0) - step * 3) & (coordinates <= points.max(0) + step * 3),
            axis=1,
        )
        distance, _, _ = pcu.signed_distance_to_mesh(coordinates[nearby], points, triangles)
        union[nearby] = np.minimum(union[nearby], np.clip(distance, -step * 2, step * 2))

    field = gaussian_filter(union.reshape(shape), 0.68)
    points, triangles, _, _ = marching_cubes(
        field,
        0,
        spacing=(step,) * 3,
        gradient_direction="descent",
        allow_degenerate=False,
    )
    return untouched, (points + low * step, triangles)


def duct_candidate(vertices, faces):
    dense, reduced = [], []
    for side in (1, -1):
        hemisphere = submesh(vertices, faces, (vertices[faces, 0] * side > 0).all(1))
        preserved, repaired = repair_duct_contacts(*hemisphere)
        dense.extend((preserved, repaired))
        reduced.extend((simplify(*preserved, 3680), simplify(*repaired, 320)))
    return concatenate(dense), concatenate(reduced)


def case_reference(source, skin):
    """Reproduce the old native-space display sources before changing geometry."""
    for entry in source["scripts"]:
        file = REPO / entry["path"]
        if hashlib.sha256(file.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Authored input has changed: {entry['path']}")
    native = load_anatomy(skin)
    meshes = {**native.meshes, "fibroglandular_zone": layered_stroma(native)}
    survey = survey_supine_profile(replace(native, meshes=meshes))
    surfaces = {
        "fibroglandular-zone": survey.meshes["fibroglandular_zone"],
        "lactiferous-ducts-survey": survey.meshes["lactiferous_ducts"],
        "lactiferous-ducts-focused": native.meshes["lactiferous_ducts"],
    }
    output = {}
    for name, (vertices, faces) in surfaces.items():
        # The old delivery stores float32 coordinates. Rebuild against those
        # exact coordinates so QA can directly compare the preserved payload.
        raw = mesh_bytes(vertices, faces)
        expected = source["ports"][name]["previousSha256"]
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"High-resolution case reference differs for {name}")
        output[name] = (vertices.astype("<f4").astype(float) * VOXEL_MM, faces.astype(np.int32))
    return output


def build(source, skin):
    for name, (vertices, faces) in case_reference(source, skin).items():
        if name == "fibroglandular-zone":
            shaped = fair_mantle_rim(vertices, faces)
            reduced = simplify(*shaped, 5200)
        else:
            shaped, reduced = duct_candidate(vertices, faces)
        yield name, (vertices, faces), shaped, reduced


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path, help="Pinned HRA female skin v1.3 GLB")
    parser.add_argument("output", type=Path, help="Fresh local output directory")
    parser.add_argument("--references", action="store_true", help="Keep comparison surfaces as NPZ")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    source = json.loads((OWNER / "reference.json").read_bytes())
    for name, case, shaped, (vertices, faces) in build(source, args.skin):
        (args.output / f"{name}.mesh").write_bytes(mesh_bytes(vertices / VOXEL_MM, faces))
        if args.references:
            for label, (points, triangles) in (("case", case), ("dense", shaped)):
                np.savez(args.output / f"{name}-{label}.npz", vertices=points, faces=triangles)


if __name__ == "__main__":
    main()
