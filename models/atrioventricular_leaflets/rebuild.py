"""Rebuild the atlas-anchored static AV valve teaching meshes in Blender."""

import argparse
import json
import runpy
import struct
import sys
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DONOR = REPO / "heart/Cardiac_Atlas/exports/Cardiac_Atlas_Clinical_Full_ED.glb"
DONOR_SHA256 = "32802a9a36963c2f8935f632f28ba3602d1ce004919e5e203ff87bbdcb52fa2f"
# The pinned atlas' build_heart.py defines elliptical paths, a 2 mm RAS slope
# across each half-width and a 1.075 mm annulus radius. Reconstruction removes
# the atlas tube's coincident end caps. The fit is checked on the imported GLB.
ANNULI = {
    "mitral": ((-13.75, -3.25, 16.75), (12.00, 9.50)),
    "tricuspid": ((16.25, -1.25, 19.75), (11.75, 10.00)),
}
TUBE_RADIUS = 1.075
HINGE_INSET = 1.26
TUBE_STATIONS = 80
TUBE_SIDES = 16
DONOR_AORTIC_CENTER = np.array([-8.0, -4.25, 25.5])

# Start/stop are RAS angles on the annulus after its elliptical scale.
# Midleaf reach narrows the opening in the larger leaflets. Uneven edge
# relief stays on the atrioventricular free margins, away from the hinges.
LEAFLETS = {
    "mitral-anterior-leaflet": ("mitral", -83, 67, 0.49, 11.2, (0.28,)),
    "mitral-posterior-leaflet": ("mitral", 67, 277, 0.32, 7.0, (0.36, 0.68)),
    "tricuspid-anterior-leaflet": ("tricuspid", -20, 119, 0.44, 10.4, (0.66,)),
    "tricuspid-posterior-leaflet": ("tricuspid", 231, 340, 0.35, 7.7, (0.46,)),
    "tricuspid-septal-leaflet": ("tricuspid", 119, 231, 0.28, 5.8, ()),
}
NAMES = tuple(key + "-annulus" for key in ANNULI) + tuple(LEAFLETS)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def source_geometry():
    if digest(DONOR) != DONOR_SHA256:
        raise ValueError("The hydrated Cardiac Atlas donor does not match its pinned GLB")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(DONOR))
    selected = [
        "Mitral valve | annulus",
        "Tricuspid valve | annulus",
        "Aortic valve | annulus",
        "Mitral valve | leaflet 1",
        "Mitral valve | leaflet 2",
        "Tricuspid valve | leaflet 1",
        "Tricuspid valve | leaflet 2",
        "Tricuspid valve | leaflet 3",
    ]
    meshes = {}
    for name in selected:
        obj = bpy.data.objects[name]
        obj.data.calc_loop_triangles()
        # Blender's glTF reader restores Z-up world metres with +X patient left
        # and +Y posterior. Two sign flips preserve the handedness of RAS.
        points = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
        points *= np.array([-1000.0, -1000.0, 1000.0])
        faces = np.array([t.vertices[:] for t in obj.data.loop_triangles], dtype=np.int32)
        meshes[name] = points, faces
    return meshes


def annulus_path(valve, angle):
    center, (rx, ry) = ANNULI[valve]
    return np.stack((rx * np.cos(angle), ry * np.sin(angle), -2 * np.cos(angle)), axis=-1) + center


def annulus_tube(valve):
    """Use an uninterrupted round tube along the exact atlas centerline."""
    angles = np.linspace(0, 2 * np.pi, TUBE_STATIONS, endpoint=False)
    centers = annulus_path(valve, angles)
    tangents = annulus_path(valve, angles + 0.001) - annulus_path(valve, angles - 0.001)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    vertical = np.tile((0, 0, 1), (TUBE_STATIONS, 1))
    lateral = np.cross(tangents, vertical)
    lateral /= np.linalg.norm(lateral, axis=1)[:, None]
    normal = np.cross(lateral, tangents)
    phi = np.linspace(0, 2 * np.pi, TUBE_SIDES, endpoint=False)[None, :, None]
    offsets = lateral[:, None, :] * np.cos(phi) + normal[:, None, :] * np.sin(phi)
    points = centers[:, None, :] + TUBE_RADIUS * offsets
    faces = []
    for row in range(TUBE_STATIONS):
        following = (row + 1) % TUBE_STATIONS
        for col in range(TUBE_SIDES):
            neighbor = (col + 1) % TUBE_SIDES
            faces.append(
                (
                    row * TUBE_SIDES + col,
                    row * TUBE_SIDES + neighbor,
                    following * TUBE_SIDES + neighbor,
                    following * TUBE_SIDES + col,
                )
            )
    return points.reshape(-1, 3), faces


def leaflet_surface(name):
    valve, start, stop, reach, depth, notches = LEAFLETS[name]
    span = np.linspace(0, 1, 37)
    t = np.linspace(0, 1, 18)
    # A total four-degree gap makes the adjacent commissures selectable.
    angles = np.radians(start + 2 + (stop - start - 4) * span)
    attach = annulus_path(valve, angles)
    center, _ = ANNULI[valve]
    normal_to_ring = attach[:, :2] - center[:2]
    radial_length = np.linalg.norm(normal_to_ring, axis=1)
    normal_to_ring /= radial_length[:, None]
    width = (0.25 + 0.75 * np.sin(np.pi * span) ** 0.86) * (1 + 0.09 * (span - 0.5))
    edge_relief = sum(
        (np.exp(-(((span - notch) / 0.062) ** 2)) for notch in notches), start=np.zeros_like(span)
    )
    hinge_xy = attach[:, :2] - HINGE_INSET * normal_to_ring
    # Broad proximal curvature progresses into a shorter bend at the free rim.
    reach_mm = (radial_length - HINGE_INSET) * reach * width
    pull = t[:, None] * reach_mm[None, :] - t[:, None] ** 3 * 0.34 * edge_relief[None, :]
    distal = depth * t[:, None] ** 1.18 * width[None, :] + 0.56 * np.sin(
        np.pi * t[:, None]
    ) * np.sin(np.pi * span[None, :])
    xy = hinge_xy[None, :, :] - pull[:, :, None] * normal_to_ring
    points = np.concatenate((xy, (attach[None, :, 2] - distal)[:, :, None]), axis=-1)
    rows, cols = points.shape[:2]
    faces = [
        (row * cols + col, row * cols + col + 1, (row + 1) * cols + col + 1, (row + 1) * cols + col)
        for row in range(rows - 1)
        for col in range(cols - 1)
    ]
    hinge = np.column_stack((hinge_xy, attach[:, 2]))
    return points.reshape(-1, 3), faces, hinge


def make_object(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], faces)
    if mesh.validate(verbose=False):
        raise ValueError(f"{name}: unexpected face correction during Blender import")
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_arrays(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    points = np.array([v.co[:] for v in mesh.vertices], dtype="<f4")
    triangles = np.array([face.vertices[:] for face in mesh.loop_triangles], dtype="<u4")
    evaluated.to_mesh_clear()
    p = points[triangles].astype(float)
    signed = np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6
    if signed < 0:
        triangles = triangles[:, (0, 2, 1)]
    return points, triangles


def read_packed(path):
    data = path.read_bytes()
    nv, nf = struct.unpack_from("<II", data)
    if len(data) != 8 + 12 * (nv + nf):
        raise ValueError(f"Invalid packed mesh: {path}")
    vertices = np.frombuffer(data, "<f4", 3 * nv, 8).reshape(-1, 3)
    triangles = np.frombuffer(data, "<u4", 3 * nf, 8 + 12 * nv).reshape(-1, 3)
    return vertices, triangles


def triangle_tree(points, faces):
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


def audit_mesh(name, points, faces):
    if not np.isfinite(points).all() or faces.max() >= len(points):
        raise ValueError(f"{name}: invalid mesh values")
    edge_counts = Counter()
    oriented = set()
    neighbors = [set() for _ in points]
    for a, b, c in faces.tolist():
        for u, v in [(a, b), (b, c), (c, a)]:
            edge_counts[tuple(sorted((u, v)))] += 1
            oriented.add((u, v))
            neighbors[u].add(v)
            neighbors[v].add(u)
    reached = {0}
    next_items = [0]
    while next_items:
        for neighbor in neighbors[next_items.pop()] - reached:
            reached.add(neighbor)
            next_items.append(neighbor)
    euler = len(points) - len(edge_counts) + len(faces)
    p = points[faces].astype(float)
    areas = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
    volume = np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6
    expected = 0 if name.endswith("-annulus") else 2
    if (
        min(areas) < 1e-7
        or volume <= 0
        or set(edge_counts.values()) != {2}
        or len(oriented) != 2 * len(edge_counts)
        or len(reached) != len(points)
        or euler != expected
    ):
        raise ValueError(
            f"{name}: bad geometry (area={min(areas)}, volume={volume}, "
            f"incidence={Counter(edge_counts.values())}, Euler={euler} expected {expected})"
        )
    tree = triangle_tree(points, faces)
    vertex_sets = list(map(set, faces.tolist()))
    crossings = sum(
        1 for a, b in tree.overlap(tree) if a < b and not vertex_sets[a] & vertex_sets[b]
    )
    if crossings:
        raise ValueError(f"{name}: {crossings} nonadjacent triangle intersections")
    return tree, {
        "vertices": len(points),
        "triangles": len(faces),
        "connectedComponents": 1,
        "euler": euler,
        "nonManifoldEdges": 0,
        "nonAdjacentIntersections": 0,
        "minimumFaceAreaMm2": float(min(areas)),
        "signedVolumeMm3": float(volume),
    }


def directed_distance(points, tree):
    return np.array([tree.find_nearest(tuple(point))[3] for point in points])


def build(work):
    source = source_geometry()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    work.mkdir(parents=True, exist_ok=False)
    objects = {}
    hinges = {}
    for valve in ANNULI:
        name = valve + "-annulus"
        objects[name] = make_object(name, *annulus_tube(valve))
    for name in LEAFLETS:
        points, faces, hinges[name] = leaflet_surface(name)
        obj = make_object(name, points, faces)
        solid = obj.modifiers.new("Tissue thickness", "SOLIDIFY")
        solid.thickness = 0.30
        solid.offset = 0
        solid.use_even_offset = True
        objects[name] = obj

    report = {"sourceSha256": DONOR_SHA256, "units": "mm", "parts": {}, "pairs": {}}
    trees = {}
    for name, obj in objects.items():
        vertices, faces = mesh_arrays(obj)
        path = work / (name + ".mesh")
        path.write_bytes(
            struct.pack("<II", len(vertices), len(faces)) + vertices.tobytes() + faces.tobytes()
        )
        trees[name], part = audit_mesh(name, *read_packed(path))
        report["parts"][name] = part | {"sha256": digest(path), "bytes": path.stat().st_size}
        if name.endswith("-annulus"):
            valve = name.split("-")[0]
            donor = source[valve.title() + " valve | annulus"]
            # Both original cap fans use the same vertex at the tube centerline.
            # That vertex is inside the continuous teaching annulus, so compare
            # boundary vertices separately and report the removed seam center.
            cap_center = annulus_path(valve, np.pi)
            cap = np.linalg.norm(donor[0] - cap_center, axis=1) < 0.002
            if not cap.any():
                raise ValueError(f"{name}: source seam center missing")
            forward = directed_distance(donor[0][~cap], trees[name])
            backward = directed_distance(vertices, triangle_tree(*donor))
            worst = max(forward.max(), backward.max())
            if worst > 0.40:
                raise ValueError(f"{name}: donor annulus discrepancy {worst:.3f} mm")
            report["parts"][name]["maxSampledDonorDeviationMm"] = float(worst)
            report["parts"][name]["excludedCoincidentCapVertices"] = int(cap.sum())
    for name, points in hinges.items():
        nearest = directed_distance(points, trees[LEAFLETS[name][0] + "-annulus"])
        worst = nearest.max()
        if worst > 0.48:
            raise ValueError(f"{name}: hinge loss, {worst:.3f} mm from annulus")
        report["parts"][name]["maxSampledHingeClearanceMm"] = float(worst)
    for left, right in combinations(trees, 2):
        pairs = len(trees[left].overlap(trees[right]))
        if pairs:
            raise ValueError(f"{left}/{right}: {pairs} intersecting triangle pairs")
        report["pairs"][left + "/" + right] = 0
    source_aorta = source["Aortic valve | annulus"][0]
    distance = np.linalg.norm((source_aorta.min(0) + source_aorta.max(0)) / 2 - DONOR_AORTIC_CENTER)
    if distance > 0.2:
        raise ValueError("Source aortic landmark moved")
    report["sourceAorticAnnulusCenterMm"] = DONOR_AORTIC_CENTER.tolist()
    (work / "geometry.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="Fresh output directory")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    report = build(args.work.resolve())
    record_path = HERE / "asset.record.json"
    if record_path.is_file():
        expected = {
            row["id"]: row["sha256"] for row in single_asset(record_path)["revisions"][0]["exports"]
        }
        if expected != {name: row["sha256"] for name, row in report["parts"].items()}:
            raise ValueError("Replay differs from the committed valve port identities")
    print(
        "Verified seven AV valve meshes,",
        sum(p["triangles"] for p in report["parts"].values()),
        "triangles",
    )


if __name__ == "__main__":
    main()
