"""Sculpt the authored thyroid nodule in the governed s1127 r04 voxel frame."""

import argparse
import json
import runpy
import struct
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

PACKAGE = Path(__file__).resolve().parent
REPO = PACKAGE.parents[1]
DONOR = REPO / "models/thyroid_s1127/exports/r04/thyroid_gland.mesh"
DONOR_SHA = "ae8733964ac06a2e1eab11cd1198e15d2e6375e88716db493909fcd5826b3da5"
GRID = {
    "case": "s1127",
    "shape": [275, 275, 409],
    "rasMmFromVoxel": [
        [1.5, 0.0, 0.0, -191.59765625],
        [0.0, 1.5, 0.0, -35.09765625],
        [0.0, 0.0, 1.5, -311.0],
        [0.0, 0.0, 0.0, 1.0],
    ],
}
ORIGIN = np.array(GRID["rasMmFromVoxel"])[:3, 3]
SPACING = 1.5
PARTS = ("thyroid-lobe-shell", "tr5-nodule", "echogenic-foci")
# Near the right lobe's thickest mid-gland section, in physical RAS millimetres.
CENTER = np.array((20.2, 162.5, 267.3))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_mesh(path):
    raw = path.read_bytes()
    vertices, triangles = struct.unpack_from("<2I", raw)
    if not vertices or not triangles or len(raw) != 8 + 12 * (vertices + triangles):
        raise ValueError(f"Invalid packed mesh size: {path}")
    points = np.frombuffer(raw, "<f4", count=3 * vertices, offset=8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", offset=8 + 12 * vertices).reshape(-1, 3)
    if not np.isfinite(points).all() or faces.max() >= vertices:
        raise ValueError(f"Invalid packed mesh values: {path}")
    return points.astype(float) * SPACING + ORIGIN, faces.astype(int)


def write_mesh(path, points, faces):
    with path.open("xb") as stream:
        stream.write(struct.pack("<2I", len(points), len(faces)))
        stream.write(((points - ORIGIN) / SPACING).astype("<f4").tobytes())
        stream.write(faces.astype("<u4").tobytes())


def directions_and_faces(subdivisions):
    mesh = bmesh.new()
    bmesh.ops.create_icosphere(mesh, subdivisions=subdivisions, radius=1.0)
    mesh.verts.index_update()
    points = np.array([tuple(vertex.co) for vertex in mesh.verts])
    faces = np.array([[vertex.index for vertex in face.verts] for face in mesh.faces])
    mesh.free()
    return points / np.linalg.norm(points, axis=1)[:, None], faces


def projection(points, direction):
    unit = np.array(direction) / np.linalg.norm(direction)
    return np.clip(points @ unit, -1.0, 1.0)


def nodule_form():
    unit, faces = directions_and_faces(5)
    # Irregular lobes merge into the broad surface. Angular support limits the
    # sharper, short spicules to portions of the margin and leaves smooth faces.
    radial = np.ones(len(unit))
    for direction, angular_width, height in (
        ((-0.6, 0.6, 0.4), 0.29, 0.16),
        ((0.8, -0.4, 0.5), 0.33, 0.18),
        ((0.0, -0.4, -1.0), 0.39, 0.12),
        ((-0.7, 0.1, -0.5), 0.25, 0.20),
        ((0.5, 0.6, -0.6), 0.27, 0.14),
        ((-0.25, 0.97, -0.04), 0.22, 0.12),
        ((0.24, -0.73, -0.68), 0.23, -0.17),
        ((0.9, 0.1, 0.2), 0.29, -0.12),
        ((-0.6, 0.72, -0.31), 0.20, -0.15),
        ((0.04, 0.68, 0.74), 0.20, -0.13),
        ((-0.94, -0.46, 0.07), 0.115, 0.29),
        ((0.74, 0.65, 0.13), 0.12, 0.23),
        ((0.18, -0.95, 0.28), 0.128, 0.19),
        ((-0.18, 0.96, 0.35), 0.11, 0.20),
        ((0.66, -0.18, 0.93), 0.13, 0.18),
        ((-0.69, 0.12, -0.85), 0.105, 0.23),
        ((0.45, 0.52, -0.83), 0.13, 0.19),
        ((0.06, -0.88, -0.49), 0.11, 0.22),
    ):
        angle = np.arccos(projection(unit, direction))
        radial += height * np.exp(-0.5 * (angle / angular_width) ** 2)
    x, y, z = unit.T
    radial += 0.027 * np.sin(5 * x + 1.7 * z) * np.sin(3.5 * y - 4 * z)
    points = unit * radial[:, None] * (3.55, 5.05, 6.35)
    # Offset the superior shoulder and introduce a gentle AP tilt.
    points[:, 0] += 0.63 * z + 0.21 * (z**2 - 0.35)
    points[:, 1] += 0.53 * z - 0.37 * x * z
    return CENTER + points, faces


def foci_form():
    unit, faces = directions_and_faces(3)
    clouds = []
    for index, (x, y, z, radius) in enumerate(
        (
            (-1.42, -1.93, -0.40, 0.46),
            (-0.42, -0.58, 0.38, 0.51),
            (0.24, 1.02, -1.02, 0.38),
            (1.25, 2.06, -0.31, 0.45),
            (-0.28, 0.67, 2.24, 0.39),
            (0.46, -1.40, 3.47, 0.32),
            (0.66, -1.37, -2.42, 0.43),
        )
    ):
        u, v, w = unit.T
        surface = 1 + 0.14 * np.sin(4.5 * u + index) * np.cos(5.5 * v - 1.9 * w)
        aspect = (1.0, 0.82 + 0.04 * index, 0.76 + 0.03 * index)
        clouds.append(CENTER + (x, y, z) + unit * surface[:, None] * radius * aspect)
    return np.vstack(clouds), np.vstack([faces + i * len(unit) for i in range(len(clouds))])


def tree_for(points, faces):
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


def check_topology(points, faces, expected_components):
    a, b, c = (points[faces] - points.mean(0)).transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) * 0.5
    edges = Counter((int(a), int(b)) for u, v, w in faces for a, b in ((u, v), (v, w), (w, u)))
    inconsistent = sum(value != 1 or edges[b, a] != 1 for (a, b), value in edges.items())
    if not 1500 <= len(faces) <= 8000 or areas.min() <= 1e-7 or inconsistent:
        raise ValueError(
            f"Invalid face budget, areas or manifold edges: {len(faces)}, {areas.min()}, {inconsistent}"
        )
    neighbors = [set() for _ in points]
    for start, end in edges:
        neighbors[start].add(end)
    untouched = set(range(len(points)))
    components = np.full(len(points), -1)
    counts = []
    while untouched:
        first = min(untouched)
        queue = [first]
        untouched.remove(first)
        for current in queue:
            next_vertices = neighbors[current] & untouched
            untouched.difference_update(next_vertices)
            queue.extend(next_vertices)
        components[queue] = len(counts)
        counts.append(len(queue))
    face_component = components[faces[:, 0]]
    contributions = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    volumes = np.bincount(face_component, weights=contributions)
    eulers = np.array(counts) - np.bincount(components[[start for start, _ in edges]]) // 2
    eulers += np.bincount(face_component)
    if len(counts) != expected_components or not (eulers == 2).all() or not (volumes > 0).all():
        raise ValueError(
            f"Unexpected shell components, winding or genus: {counts}, {eulers}, {volumes}"
        )
    tree = tree_for(points, faces)
    members = [set(face) for face in faces]
    intersections = sum(i < j and not members[i] & members[j] for i, j in tree.overlap(tree))
    # Test incident face interiors separately, excluding their legitimate shared edges.
    triangles = (points - points.mean(0))[faces]
    shrink = triangles * 0.9999 + triangles.mean(1)[:, None] * 0.0001
    shrunk = tree_for(shrink.reshape(-1, 3), np.arange(shrink.size // 3).reshape(-1, 3))
    incident = sum(i < j and bool(members[i] & members[j]) for i, j in shrunk.overlap(shrunk))
    if intersections or incident:
        raise ValueError(
            f"Intersecting triangles: {intersections} non-incident, {incident} incident"
        )
    return tree, {
        "triangles": len(faces),
        "vertices": len(points),
        "components": len(counts),
        "eulerPerComponent": eulers.tolist(),
        "signedVolumeMm3PerComponent": volumes.tolist(),
        "minimumTriangleAreaMm2": float(areas.min()),
        "degenerateFaces": 0,
        "boundaryEdges": 0,
        "nonIncidentIntersections": intersections,
        "incidentInteriorIntersections": incident,
    }


def clearance(outer, inner, inner_points, minimum):
    if outer.overlap(inner):
        raise ValueError("The two packed surfaces intersect")
    distances = []
    for point in inner_points:
        hit, normal, _, distance = outer.find_nearest(point)
        if np.dot(point - hit, normal) >= 0:
            raise ValueError(f"A packed inner vertex lies outside its host: {point}")
        distances.append(distance)
    measured = min(distances)
    if measured < minimum:
        raise ValueError(f"Containment margin is {measured:.2f} mm, needs {minimum:.2f} mm")
    return measured


def section_span(points, faces, axis):
    edges = points[faces[:, [0, 1, 1, 2, 2, 0]]].reshape(-1, 2, 3)
    field = edges[:, :, axis] - CENTER[axis]
    across = field[:, 0] * field[:, 1] < 0
    a, b = edges[across].transpose(1, 0, 2)
    da, db = field[across].T
    cuts = a + (b - a) * (da / (da - db))[:, None]
    on_plane = points[points[:, axis] == CENTER[axis]]
    span = np.ptp(np.concatenate((cuts, on_plane)), axis=0)
    span[axis] = 0
    return span


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh output directory")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if bpy.app.build_hash != b"fab76e95306d":
        parser.error("Use Blender 5.2.3 LTS Release Candidate (fab76e95306d)")
    donor_record = single_asset(DONOR.parents[2] / "asset.record.json")
    (donor_row,) = [
        item
        for rev in donor_record["revisions"]
        if rev["revisionId"] == "r04"
        for item in rev["exports"]
        if item["id"] == "thyroid"
    ]
    if (
        digest(DONOR) != DONOR_SHA
        or donor_row["sha256"] != DONOR_SHA
        or donor_row["voxelGrid"] != GRID
    ):
        raise ValueError(
            "The hydrated s1127 r04 donor or its governed grid differs from the recipe"
        )

    args.output.mkdir(parents=True)
    (args.output / f"{PARTS[0]}.mesh").write_bytes(DONOR.read_bytes())
    for part, (points, faces) in zip(PARTS[1:], (nodule_form(), foci_form()), strict=True):
        write_mesh(args.output / f"{part}.mesh", points, faces)
    receipt = {
        "blenderBuild": bpy.app.build_hash.decode(),
        "donorSha256": DONOR_SHA,
        "voxelGrid": GRID,
        "noduleReferenceCenterRasMm": CENTER.tolist(),
        "exports": {},
    }
    trees, meshes = {}, {}
    for part, components in zip(PARTS, (1, 1, 7), strict=True):
        path = args.output / f"{part}.mesh"
        meshes[part] = read_mesh(path)
        trees[part], topology = check_topology(*meshes[part], components)
        receipt["exports"][part] = {
            "sha256": digest(path),
            "bytes": path.stat().st_size,
            **topology,
        }
    host, nodule, foci = PARTS
    spaces = {
        "noduleWithinRightLobe": clearance(trees[host], trees[nodule], meshes[nodule][0], 0.85),
        "fociWithinNodule": clearance(trees[nodule], trees[foci], meshes[foci][0], 0.45),
    }
    if meshes[nodule][0][:, 0].min() < 12:
        raise ValueError("The nodule leaves the right-lobe placement region")
    axial = section_span(*meshes[nodule], axis=2)
    sagittal = section_span(*meshes[nodule], axis=0)
    ratio = float(axial[1] / axial[0])
    if ratio < 1.20:
        raise ValueError(
            f"The central transverse section is insufficiently taller than wide: {ratio:.2f}"
        )
    receipt.update(
        minimumVertexClearanceMm=spaces,
        noduleTransverseSectionRasSpansMm=axial.tolist(),
        noduleLongitudinalSectionRasSpansMm=sagittal.tolist(),
        noduleTransverseApWidthRatio=ratio,
    )
    (args.output / "geometry.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
