"""Build the atlas-adapted right tubal ectopic teaching geometry."""

import argparse
import json
import struct
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE_ID = "anatomy:hra:ovaries@hra-ovary-tubal-r01:reference"
SOURCE = REPO / "models/ovaries/exports/hra-ovary-tubal-r01/ovary-tubal-context.glb"
SOURCE_SHA = "465a44b18df91ece95a236372a8cbe3e1a0de0207525955290e6b0fa519195d1"
BLENDER_HASH = b"fab76e95306d"
ORIGIN = np.array([60.0, -40.0, 64.0])
OVARY = "right-ovary"
TUBE = "right-uterine-tube"
SAC = "tubal-gestational-sac"
YOLK = "yolk-sac"
PARTS = (OVARY, TUBE, SAC, YOLK)
OVARY_NODE = "VH_F_right_ovary"
TUBE_NODES = (
    "VH_F_ampulla_of_uterine_tube_R",
    "VH_F_isthmus_of_fallopian_tube_R",
)


def mesh_object(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def geometry(mesh):
    mesh.calc_loop_triangles()
    vertices = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    faces = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.vertices.foreach_get("co", vertices)
    mesh.loop_triangles.foreach_get("vertices", faces)
    return vertices.reshape(-1, 3).astype(np.float64), faces.reshape(-1, 3)


def imported_geometry(name):
    obj = bpy.context.scene.objects[name]
    _, faces = geometry(obj.data)
    # The source right ovary imports on Blender's negative X side. After
    # glTF-to-Blender axis conversion, flip X and Y together for RAS.
    points = np.array([obj.matrix_world @ vertex.co for vertex in obj.data.vertices])
    return points * [-1000, -1000, 1000] - ORIGIN, faces


def ampulla_centerline(points):
    levels = np.arange(-17, 17)
    centers = []
    for level in levels:
        neighborhood = points[np.abs(points[:, 2] - level) < 0.42, :2]
        if not len(neighborhood):
            raise ValueError("Source ampulla lacks a sampled cross-section")
        centers.append((neighborhood.min(0) + neighborhood.max(0)) / 2)
    centers = np.array(centers)
    return tuple(np.polynomial.Polynomial.fit(levels, centers[:, axis], 5) for axis in range(2))


def widen_ampulla(points):
    # The isthmus and infundibulum seams are outside the deformation window.
    # Both tube wall surfaces undergo the same smooth transform in each slice.
    centerline = ampulla_centerline(points)
    result = points.copy()
    levels = points[:, 2]
    weight = expansion(levels)
    natural_xy = np.column_stack([center_at(levels) for center_at in centerline])
    result[:, :2] = expanded_centers(levels, centerline)
    result[:, :2] += (points[:, :2] - natural_xy) * (1 + weight[:, None] * 9.5)
    return result, centerline, int(np.count_nonzero(weight))


def expansion(levels):
    phase = (levels + 1) / 13
    return np.where(np.abs(phase) < 1, np.cos(np.pi * phase / 2) ** 2, 0)


def expanded_centers(levels, centerline):
    return np.column_stack([centerline[0](levels), centerline[1](levels) + 8.4 * expansion(levels)])


def tube_surface(meshes, name):
    points, faces = [], []
    offset = 0
    for vertices, triangles in meshes:
        points.append(vertices)
        faces.append(triangles + offset)
        offset += len(vertices)
    obj = mesh_object(name, np.concatenate(points), np.concatenate(faces))
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00001)
    boundaries = [edge for edge in bm.edges if edge.is_boundary]
    medial = [edge for edge in boundaries if edge.verts[0].co.z < 0]
    distal = [edge for edge in boundaries if edge.verts[0].co.z > 0]
    if len(boundaries) != 80 or len(medial) != 40 or len(distal) != 40:
        raise ValueError("Expected two native 20-edge loops at each atlas cut")
    # The cropped ampulla and isthmus have two concentric loops at each end.
    # Join each pair to show a sealed editorial cut rim.
    for rings in (medial, distal):
        bmesh.ops.bridge_loops(bm, edges=rings)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
    bpy.context.view_layer.objects.active = obj
    reduction = obj.modifiers.new("Retain native tube contours", "DECIMATE")
    reduction.ratio = 6500 / len(obj.data.polygons)
    reduction.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=reduction.name)
    return geometry(obj.data)


def cavity_shell(center, axes, inner_scale, rings, sides):
    """Closed inner and outer boundaries of one fluid-containing shell."""
    phi = np.arange(1, rings) * np.pi / rings
    theta = np.arange(sides) * 2 * np.pi / sides
    p, t = np.meshgrid(phi, theta, indexing="ij")
    directions = np.stack([np.sin(p) * np.cos(t), np.sin(p) * np.sin(t), np.cos(p)], axis=-1)
    lobulation = (
        1 + 0.028 * np.sin(3 * t + 1.4 * p) * np.sin(p) ** 2 + 0.033 * np.sin(p) ** 2 * np.cos(t)
    )
    unit = np.concatenate(
        ([[0, 0, 1]], (directions * lobulation[..., None]).reshape(-1, 3), [[0, 0, -1]])
    )
    faces = [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)]
    for row in range(rings - 2):
        for column in range(sides):
            a, b = 1 + row * sides + column, 1 + row * sides + (column + 1) % sides
            faces.extend([(a, a + sides, b), (b, a + sides, b + sides)])
    last = 1 + (rings - 2) * sides
    faces.extend((len(unit) - 1, last + (i + 1) % sides, last + i) for i in range(sides))
    faces = np.array(faces)
    scaled = unit * np.array(axes)
    return np.concatenate([center + scaled, center + inner_scale * scaled]), np.vstack(
        [faces, faces[:, ::-1] + len(unit)]
    )


def transport_shell(relative_center, axes, inner_scale, rings, sides, centerline):
    points, faces = cavity_shell(relative_center, axes, inner_scale, rings, sides)
    points[:, :2] += expanded_centers(points[:, 2], centerline)
    return points, faces


def volume(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    return float(np.einsum("ij,ij->", a, np.cross(b, c)).sum() / 6)


def pack(path, points, faces):
    if volume(points, faces) < 0:
        faces = faces[:, ::-1]
    points = points.astype("<f4")
    faces = faces.astype("<u4")
    path.write_bytes(
        struct.pack("<2I", len(points), len(faces)) + points.tobytes() + faces.tobytes()
    )


def checked_mesh(path, expected_components):
    raw = path.read_bytes()
    vertex_count, face_count = struct.unpack_from("<2I", raw)
    points = np.frombuffer(raw, "<f4", vertex_count * 3, offset=8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", face_count * 3, offset=8 + vertex_count * 12).reshape(-1, 3)
    if not np.isfinite(points).all() or faces.max() >= len(points):
        raise ValueError(f"Invalid packed mesh: {path.name}")
    a, b, c = points[faces].transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    if areas.min() < 1e-7 or volume(points, faces) <= 0:
        raise ValueError(f"Degenerate or inward mesh: {path.name}")

    edges = Counter()
    neighbors = [set() for _ in points]
    for face in faces:
        for i in range(3):
            u, v = (int(face[j]) for j in (i, (i + 1) % 3))
            edges[u, v] += 1
            neighbors[u].add(v)
            neighbors[v].add(u)
    if any(n != 1 or edges[v, u] != 1 for (u, v), n in edges.items()):
        raise ValueError(f"Nonmanifold edge or inconsistent winding: {path.name}")

    remaining = set(range(len(points)))
    components = 0
    while remaining:
        components += 1
        queue = [remaining.pop()]
        while queue:
            here = queue.pop()
            for index in neighbors[here] & remaining:
                remaining.remove(index)
                queue.append(index)
    if components != expected_components:
        raise ValueError(f"Unexpected connected components: {path.name}")

    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)
    crosses = sum(i < j and not set(faces[i]) & set(faces[j]) for i, j in tree.overlap(tree))
    if crosses:
        raise ValueError(f"{crosses} non-adjacent triangle crossings: {path.name}")
    # Shrinking each face a fraction about its barycentre removes the shared
    # edges and vertices while retaining any crossings of face interiors.
    triangles = points[faces]
    inset = triangles * 0.9998 + triangles.mean(1, keepdims=True) * 0.0002
    interior = BVHTree.FromPolygons(
        inset.reshape(-1, 3).tolist(),
        np.arange(inset.size // 3).reshape(-1, 3).tolist(),
        all_triangles=True,
    )
    interior_crosses = sum(i < j for i, j in interior.overlap(interior))
    if interior_crosses:
        raise ValueError(f"{interior_crosses} crossing triangle interiors: {path.name}")
    info = dict(
        sha256=sha256(raw).hexdigest(),
        bytes=len(raw),
        vertices=len(points),
        triangles=len(faces),
        connectedComponents=components,
        boundaryEdges=0,
        crossingPairs=crosses,
        interiorCrossings=interior_crosses,
        eulerCharacteristic=len(points) - len(edges) // 2 + len(faces),
        minimumTriangleAreaMm2=float(areas.min()),
        boundsRasMm=[points.min(0).tolist(), points.max(0).tolist()],
    )
    return (points, faces, tree), info


def surface_distances(points, tree, *, outside=True):
    distances = []
    for array in points:
        point = Vector(array)
        near, normal, _, distance = tree.find_nearest(point)
        side = (point - near).dot(normal)
        distances.append(distance if (side > 0) == outside else -distance)
    return distances


def sampled_points(mesh):
    points, faces, _ = mesh
    triangles = points[faces]
    return np.vstack(
        [points, triangles.mean(1), (triangles + np.roll(triangles, 1, axis=1)).reshape(-1, 3) / 2]
    )


def check_relationships(geometry):
    for i, left in enumerate(PARTS):
        for right in PARTS[i + 1 :]:
            if geometry[left][2].overlap(geometry[right][2]):
                raise ValueError(f"Mesh crossings between {left} and {right}")
    # The signed distance to the ovary proves separation, beyond overlap alone.
    separation = min(surface_distances(sampled_points(geometry[SAC]), geometry[OVARY][2]))
    if separation < 2:
        raise ValueError(f"The gestational sac must be extraovarian: {separation:.2f} mm")
    # In the tube's wall mesh, outside includes the hollow interior. Check the
    # sac against its inner wall and verify its centre is deep inside the tube
    # envelope in orthogonal sections by casting both ways in X and Y.
    sac_points = sampled_points(geometry[SAC])
    clearance = min(surface_distances(sac_points, geometry[TUBE][2]))
    if clearance < 0.2:
        raise ValueError(f"The gestational sac must clear the tube wall: {clearance:.2f} mm")
    center = Vector((geometry[SAC][0].max(0) + geometry[SAC][0].min(0)) / 2)
    distances = [
        geometry[TUBE][2].ray_cast(center, direction)[3]
        for direction in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))
    ]
    if any(distance is None or not 2 < distance < 14 for distance in distances):
        raise ValueError(f"Tubal inner-wall position check failed: {distances}")
    yolk_clearance = min(surface_distances(sampled_points(geometry[YOLK]), geometry[SAC][2]))
    if yolk_clearance < 0.2:
        raise ValueError(
            f"The yolk sac must clear the inner gestational boundary: {yolk_clearance:.2f} mm"
        )
    return dict(
        gestationalSacToOvarySampledClearanceMm=separation,
        gestationalSacToTubeWallSampledClearanceMm=clearance,
        gestationalSacCentreRadialHitsMm=distances,
        yolkSacToGestationalWallSampledClearanceMm=yolk_clearance,
        allPartCrossingPairs=0,
    )


def build(source, work):
    if bpy.app.build_hash != BLENDER_HASH:
        raise ValueError("Replay requires pinned Blender 5.2.3 LTS RC fab76e95306d")
    raw = source.read_bytes()
    if len(raw) != 681552 or sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Exact HRA ovary/tubal context is missing or its bytes changed")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=True)
    original_tube = [imported_geometry(name) for name in TUBE_NODES]
    ampulla, centerline, deformed_count = widen_ampulla(original_tube[0][0])
    center = [*expanded_centers(np.array([-1.0]), centerline)[0], -1.0]
    candidate = {
        OVARY: imported_geometry(OVARY_NODE),
        TUBE: tube_surface([(ampulla, original_tube[0][1]), *original_tube[1:]], TUBE),
        SAC: transport_shell((0, 0, -1), (2.65, 2.35, 4.55), 0.82, 24, 40, centerline),
        YOLK: transport_shell((0.2, 0.15, -1.25), (1.37, 1.27, 1.46), 0.74, 18, 28, centerline),
    }
    geometry, stats = {}, {}
    for part in PARTS:
        path = work / (part + ".mesh")
        pack(path, *candidate[part])
        geometry[part], stats[part] = checked_mesh(
            path, expected_components=2 if part in (SAC, YOLK) else 1
        )
    report = dict(
        blender=bpy.app.version_string,
        source=SOURCE_ID,
        sourceSha256=SOURCE_SHA,
        sourceRasOriginMm=ORIGIN.tolist(),
        movedAmpullaVertices=deformed_count,
        authoredSacCentreRasMm=center,
        meshes=stats,
        relationships=check_relationships(geometry),
    )
    (work / "geometry.json").write_text(json.dumps(report, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh replay output directory")
    parser.add_argument("--source", type=Path, default=SOURCE, help="Exact hydrated atlas GLB")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.output.exists():
        parser.error("Choose a fresh output directory.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as directory:
        stage = Path(directory) / "export"
        stage.mkdir()
        build(args.source.resolve(), stage)
        stage.rename(args.output)
    print(f"Verified packed teaching meshes: {args.output}")


if __name__ == "__main__":
    main()
