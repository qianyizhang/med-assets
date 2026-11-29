"""Reduce the three carved fields and verify the reimported packed surfaces."""

import json
import struct
import sys
from hashlib import sha256
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ORIGIN = np.array((142.0, 122.0, 392.0))
SPACING = 1.5
BUDGETS = {"carotid-bifurcation": 4800, "vessel-lumen": 4350, "carotid-plaque": 1900}


def decode(path):
    raw = path.read_bytes()
    nv, nf = struct.unpack_from("<2I", raw)
    if len(raw) != 8 + 12 * (nv + nf):
        raise ValueError(f"Invalid packed mesh: {path}")
    points = np.frombuffer(raw, "<f4", 3 * nv, 8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", 3 * nf, 8 + 12 * nv).reshape(-1, 3)
    return points.astype(float), faces.astype(int)


def object_mesh(name, vertices, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices.tolist(), [], faces.tolist())
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def reduce(work, name, budget):
    with np.load(work / f"{name}.npz", allow_pickle=False) as dense:
        obj = object_mesh(name, dense["vertices"] - ORIGIN, dense["faces"])
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new("Reduce by curvature", "DECIMATE")
    mod.ratio = budget / len(obj.data.polygons)
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    data = obj.data
    data.calc_loop_triangles()
    vertices = np.empty(3 * len(data.vertices), dtype=np.float32)
    faces = np.empty(3 * len(data.loop_triangles), dtype=np.int32)
    data.vertices.foreach_get("co", vertices)
    data.loop_triangles.foreach_get("vertices", faces)
    destination = work / f"{name}.mesh"
    with destination.open("xb") as stream:
        stream.write(struct.pack("<2I", len(vertices) // 3, len(faces) // 3))
        stream.write((vertices.reshape(-1, 3) + ORIGIN).astype("<f4").tobytes())
        stream.write(faces.astype("<u4").tobytes())
    bpy.data.objects.remove(obj, do_unlink=True)
    return destination


def intersect(a, b):
    """Triangle separating-axis test with a coplanar boundary check."""
    ea = np.roll(a, -1, axis=0) - a
    eb = np.roll(b, -1, axis=0) - b
    na = np.cross(ea[0], ea[1])
    nb = np.cross(eb[0], eb[1])
    axes = np.concatenate(
        (
            np.array((na, nb)),
            np.cross(ea[:, None], eb).reshape(-1, 3),
            np.cross(na, ea),
            np.cross(nb, eb),
        )
    )
    lengths = np.linalg.norm(axes, axis=1)
    axes = axes[lengths > 1e-12] / lengths[lengths > 1e-12, None]
    pa, pb = (a - a[0]) @ axes.T, (b - a[0]) @ axes.T
    return not np.any(
        (pa.max(axis=0) < pb.min(axis=0) - 1e-7) | (pb.max(axis=0) < pa.min(axis=0) - 1e-7)
    )


def components(bm):
    remaining = set(bm.verts)
    count = 0
    while remaining:
        spine = [remaining.pop()]
        count += 1
        while spine:
            vertex = spine.pop()
            neighbors = {edge.other_vert(vertex) for edge in vertex.link_edges} & remaining
            remaining -= neighbors
            spine.extend(neighbors)
    return count


def inspect(path):
    points, faces = decode(path)
    mesh = object_mesh(path.stem, points - ORIGIN, faces)
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    area = np.array([p.calc_area() for p in bm.faces]) * SPACING**2
    tree = BVHTree.FromPolygons((points - ORIGIN).tolist(), faces.tolist(), all_triangles=True)
    face_ids = [frozenset(row) for row in faces.tolist()]
    contacts = [
        (i, j)
        for i, j in sorted(tree.overlap(tree))
        if i < j
        and not (face_ids[i] & face_ids[j])
        and intersect(points[faces[i]], points[faces[j]])
    ]
    report = {
        "sha256": sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
        "triangles": len(faces),
        "vertices": len(points),
        "connectedComponents": components(bm),
        "euler": len(bm.verts) - len(bm.edges) + len(bm.faces),
        "nonManifoldVertices": sum(not v.is_manifold for v in bm.verts),
        "nonManifoldOrInconsistentEdges": sum(
            not e.is_manifold or not e.is_contiguous for e in bm.edges
        ),
        "degenerateFaces": int(np.count_nonzero(area <= 1e-7)),
        "minimumAreaMm2": float(area.min()),
        "signedVolumeMm3": bm.calc_volume(signed=True) * SPACING**3,
        "intersectingNonAdjacentFacePairs": contacts,
        "boundsVoxel": [points.min(axis=0).tolist(), points.max(axis=0).tolist()],
    }
    if (
        not 1500 <= report["triangles"] <= 8000
        or report["connectedComponents"] != 1
        or report["euler"] != 2
        or report["nonManifoldVertices"]
        or report["nonManifoldOrInconsistentEdges"]
        or report["degenerateFaces"]
        or report["signedVolumeMm3"] <= 0
        or contacts
    ):
        raise ValueError(f"Invalid {path.name}: {report}")
    bm.free()
    bpy.data.objects.remove(mesh, do_unlink=True)
    return report, (points - ORIGIN, faces, tree)


def samples(points, faces):
    tris = points[faces]
    return np.vstack((points, tris.mean(axis=1)))


def containment(part, envelope):
    points, faces, tree = part
    wall_points, wall_faces, wall_tree = envelope
    contacts = [
        (i, j)
        for i, j in sorted(tree.overlap(wall_tree))
        if intersect(points[faces[i]], wall_points[wall_faces[j]])
    ]
    tested = samples(points, faces)
    ray = Vector((0.23, 0.45, 0.86)).normalized()
    outside = 0
    for point in tested:
        _, normal, _, _ = wall_tree.ray_cast(Vector(point), ray)
        if normal is None or ray.dot(normal) <= 0:
            outside += 1
    min_gap = min(wall_tree.find_nearest(Vector(p))[3] for p in tested) * SPACING
    if contacts or outside or min_gap < 0.10:
        raise ValueError(
            f"Internal part exits the exterior: {len(contacts)} contacts, {outside} outside, {min_gap} mm clearance"
        )
    return {
        "outsideSamples": outside,
        "intersectionPairs": contacts,
        "checkedVerticesAndFaceCentroids": len(tested),
        "minimumSampledClearanceMm": min_gap,
    }


def partition(plaque, lumen):
    plaque_points, plaque_faces, plaque_tree = plaque
    lumen_points, lumen_faces, lumen_tree = lumen
    contacts = [
        (i, j)
        for i, j in sorted(plaque_tree.overlap(lumen_tree))
        if intersect(plaque_points[plaque_faces[i]], lumen_points[lumen_faces[j]])
    ]
    min_gap = (
        min(
            lumen_tree.find_nearest(Vector(point))[3]
            for point in samples(plaque_points, plaque_faces)
        )
        * SPACING
    )
    if contacts or min_gap <= 0.015:
        raise ValueError(
            f"Plaque and residual lumen collide: {len(contacts)} contacts, {min_gap} mm clearance"
        )
    return {"intersectionPairs": contacts, "minimumSampledClearanceMm": min_gap}


def main():
    output = Path(sys.argv[sys.argv.index("--") + 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows, meshes = {}, {}
    for name, budget in BUDGETS.items():
        path = reduce(output, name, budget)
        rows[name], meshes[name] = inspect(path)
    exterior, lumen, plaque = meshes.values()
    evidence = {
        "exports": rows,
        "containment": {
            "lumenInBifurcation": containment(lumen, exterior),
            "plaqueInBifurcation": containment(plaque, exterior),
            "plaqueToLumen": partition(plaque, lumen),
        },
    }
    (output / "geometry.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
