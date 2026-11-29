"""Weld, fair and reduce the authored surfaces, then verify the packed exports."""

import hashlib
import json
import struct
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

KIDNEY = "kidney-cortex-shell"
COLLECTING = "dilated-collecting-system"
PREVOID = "bladder-prevoid"
POSTVOID = "bladder-postvoid"
BLADDER_PATCHES = (
    "VH_F_fundus_of_urinary_bladder_dome",
    "VH_F_fundus_of_urinary_bladder_base",
    "VH_F_urinary_bladder_neck_smooth_muscle",
    "VH_F_trigone_of_urinary_bladder",
)


def read_mesh(path):
    raw = path.read_bytes()
    vertices, faces = struct.unpack_from("<2I", raw)
    if len(raw) != 8 + 12 * (vertices + faces):
        raise ValueError(f"Unexpected mesh size: {path}")
    points = np.frombuffer(raw, dtype="<f4", count=3 * vertices, offset=8).reshape(-1, 3)
    triangles = np.frombuffer(raw, dtype="<u4", count=3 * faces, offset=8 + 12 * vertices)
    return points.astype(np.float64), triangles.reshape(-1, 3)


def write_mesh(path, points, faces):
    with path.open("xb") as out:
        out.write(struct.pack("<2I", len(points), len(faces)))
        out.write(points.astype("<f4").tobytes())
        out.write(faces.astype("<u4").tobytes())


def mesh_object(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def object_geometry(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    faces = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.vertices.foreach_get("co", points)
    mesh.loop_triangles.foreach_get("vertices", faces)
    return points.reshape(-1, 3).astype(np.float64), faces.reshape(-1, 3)


def apply_modifier(obj, modifier):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def remove_object(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def outward(points, faces):
    a, b, c = (points[faces] - points.mean(0)).transpose(1, 0, 2)
    signed_volume = np.einsum("ij,ij->", a, np.cross(b, c)).sum() / 6
    return (faces if signed_volume > 0 else faces[:, ::-1]), abs(signed_volume)


def reduce_mesh(name, points, faces, budget):
    center = points.mean(0)
    obj = mesh_object(name, points - center, faces)
    reduce = obj.modifiers.new("Curvature-sensitive reduction", "DECIMATE")
    reduce.ratio = budget / len(faces)
    reduce.use_collapse_triangulate = True
    apply_modifier(obj, reduce)
    positions, triangles = object_geometry(obj)
    remove_object(obj)
    positions += center
    return positions, outward(positions, triangles)[0]


def transform(points, affine):
    return points @ affine[:3, :3].T + affine[:3, 3]


def atlas_bladder(bladder):
    bpy.ops.import_scene.gltf(filepath=str(bladder), merge_vertices=True)
    parts = [bpy.data.objects[name] for name in BLADDER_PATCHES]
    neck = np.array([parts[2].matrix_world @ vertex.co for vertex in parts[2].data.vertices])
    origin = (neck.min(0) + neck.max(0)) / 2
    # glTF Y-up coordinates import as Blender Z-up. The donor's right
    # ureter lies at negative Blender X, and its trigone is posterior +Y.
    world = np.array([obj.matrix_world @ v.co for obj in parts for v in obj.data.vertices])
    surfaces = (world - origin) * [-1000, -1000, 1000]
    bm = bmesh.new()
    points = [bm.verts.new(point) for point in np.unique(surfaces, axis=0)]
    # A solid envelope bridges the unknown-fill seam and ureteral openings.
    # Fair the envelope before sculpting both fill states around one neck.
    hull = bmesh.ops.convex_hull(bm, input=points, use_existing_faces=False)
    bmesh.ops.delete(bm, geom=hull["geom_unused"], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = mesh_object("Reconstructed atlas bladder", [], [])
    bm.to_mesh(obj.data)
    bm.free()
    for source in parts:
        remove_object(source)
    # Voxel remeshing regularizes the hull triangles before broad fairing.
    remesh = obj.modifiers.new("Regularize filled atlas seam", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.58
    remesh.use_remove_disconnected = False
    apply_modifier(obj, remesh)
    fair = obj.modifiers.new("Fair the joined atlas surface", "SMOOTH")
    fair.factor = 1.2
    fair.iterations = 18
    apply_modifier(obj, fair)
    positions, faces = object_geometry(obj)
    remove_object(obj)
    return positions, outward(positions, faces)[0]


def ease(values):
    t = np.clip(values, 0, 1)
    return t**2 * (3 - 2 * t)


def bladder_shapes(points):
    x, y, z = points.T
    # Expansion increases away from the neck. The base stays near its donor
    # orientation while the anterior/superior body changes more visibly.
    above_neck = ease((z - 1) / 32)
    anterior = ease((y + 2) / 32)
    body = above_neck + (1 - above_neck) * 0.28 * anterior
    pre = np.column_stack(
        (
            x * (1 + 0.46 * body) - 1.3 * body,
            y * (1 + 0.34 * body) - 6 * above_neck,
            z * (1 + 0.65 * above_neck) + 7 * above_neck * np.exp(-(((y - 25) / 24) ** 2)),
        )
    )
    # Flatten the body after voiding. A shallow asymmetric dome fold suggests
    # slack tissue without introducing sharp edges or near-touching walls.
    dome_fold = np.exp(-(((x + 6) / 13) ** 2) - ((y - 25) / 20) ** 2) * above_neck
    post = np.column_stack(
        (
            x * (1 - 0.24 * body),
            y * (1 - 0.31 * body),
            z * (1 - 0.43 * above_neck) - 1.45 * dome_fold,
        )
    )
    return pre, post


def compact_checks(path, affine):
    points, faces = read_mesh(path)
    points = transform(points, affine)
    if (
        not np.isfinite(points).all()
        or faces.max() >= len(points)
        or not 1500 <= len(faces) <= 8000
    ):
        raise ValueError(f"Invalid mesh or out-of-budget triangle count: {path.name}")
    triangles = points[faces]
    a, b, c = triangles.transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    if areas.min() < 1e-6 or not np.array_equal(faces, outward(points, faces)[0]):
        raise ValueError(f"Degenerate or inward-oriented triangle surface: {path.name}")
    obj = mesh_object(path.stem, points, faces)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if (
        any(not edge.is_manifold or not edge.is_contiguous for edge in bm.edges)
        or len(bm.verts) - len(bm.edges) + len(bm.faces) != 2
    ):
        raise ValueError(f"Expected an oriented manifold without holes or handles: {path.name}")
    bm.verts.ensure_lookup_table()
    to_visit = [bm.verts[0]]
    visited = {to_visit[0]}
    for vertex in to_visit:
        for edge in vertex.link_edges:
            other = edge.other_vert(vertex)
            if other not in visited:
                visited.add(other)
                to_visit.append(other)
    if len(visited) != len(bm.verts):
        raise ValueError(f"Unexpected disconnected shell: {path.name}")
    tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
    self_hits = [
        (a, b) for a, b in tree.overlap(tree) if a < b and not set(faces[a]).intersection(faces[b])
    ]
    if self_hits:
        raise ValueError(f"Found {len(self_hits)} non-adjacent triangle crossings: {path.name}")
    # Inset each triangle independently. Interior crossings at a shared vertex
    # remain detectable after removing the trivial contacts between neighbors.
    centered = triangles - points.mean(0)
    inset = centered * 0.9998 + centered.mean(1, keepdims=True) * 0.0002
    inset_tree = BVHTree.FromPolygons(
        inset.reshape(-1, 3), np.arange(inset.size // 3).reshape(-1, 3), all_triangles=True
    )
    if any(left < right for left, right in inset_tree.overlap(inset_tree)):
        raise ValueError(f"Found crossing triangle interiors: {path.name}")
    bm.free()
    remove_object(obj)
    raw = path.read_bytes()
    return (points, faces, tree), {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "vertices": len(points),
        "triangles": len(faces),
        "components": 1,
        "boundaryEdges": 0,
        "eulerCharacteristic": 2,
        "nonAdjacentCrossings": 0,
        "insetTriangleCrossings": 0,
        "minimumTriangleAreaMm2": float(areas.min()),
        "volumeMm3": outward(points, faces)[1],
        "rasBoundsMm": [points.min(0).tolist(), points.max(0).tolist()],
    }


def renal_clearance(cortex, collecting):
    _, _, cortex_tree = cortex
    points, faces, lumen_tree = collecting
    if cortex_tree.overlap(lumen_tree):
        raise ValueError("The collecting system crosses the exact cortex exterior")
    a, b, c = points[faces].transpose(1, 0, 2)
    samples = np.concatenate((points, (a + b) / 2, (b + c) / 2, (c + a) / 2, (a + b + c) / 3))
    distances = []
    for sample in samples:
        point = Vector(sample)
        near, normal, _, distance = cortex_tree.find_nearest(point)
        distances.append(distance if (point - near).dot(normal) < 0 else -distance)
    if min(distances) < 1.0:
        raise ValueError(
            f"The collecting system must clear the exterior by at least 1 mm at the sampled points; got {min(distances):.3f}"
        )
    return {
        "sampleCount": len(distances),
        "minimumSampledClearanceMm": min(distances),
        "surfaceCrossings": 0,
    }


def cut_object(obj, location, normal):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(
        bm,
        geom=[*bm.verts, *bm.edges, *bm.faces],
        dist=1e-5,
        plane_co=location,
        plane_no=normal,
        clear_outer=True,
    )
    bm.to_mesh(obj.data)
    bm.free()


def render_witnesses(work, geometry):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 620
    scene.render.resolution_y = 620
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studiolight_rotate_z = 0.35
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.background_type = "WORLD"
    scene.world = bpy.data.worlds.new("Witness background")
    scene.world.color = (0.055, 0.055, 0.055)
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.display.shading.show_object_outline = False
    data = bpy.data.cameras.new("Orthographic witness")
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    data.type = "ORTHO"
    data.clip_end = 100
    scene.camera = camera
    clay = (0.64, 0.62, 0.59, 1)
    collecting_color = (0.28, 0.52, 0.56, 1)

    def draw(name, part_names, target, span, view_direction, cut=None, accent=False):
        direction = Vector(view_direction).normalized()
        origin = Vector(target)
        camera.location = direction * 18
        camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
        data.ortho_scale = span / 15
        objects = []
        for part in part_names:
            points, faces, _ = geometry[part]
            obj = mesh_object(part, (points - target) / 15, faces)
            obj.color = collecting_color if part == COLLECTING and accent else clay
            if cut is not None and part != COLLECTING:
                normal, cut_at = cut
                cut_object(obj, (Vector(cut_at) - origin) / 15, normal)
            for face in obj.data.polygons:
                face.use_smooth = True
            objects.append(obj)
        scene.render.filepath = str(work / (name + ".png"))
        bpy.ops.render.render(write_still=True)
        for obj in objects:
            remove_object(obj)

    renal_pts = geometry[KIDNEY][0]
    renal_target = (renal_pts.min(0) + renal_pts.max(0)) / 2
    draw("renal-exterior-clay", [KIDNEY], renal_target, 113, (1, 0.12, 0.06))
    draw("renal-exterior-oblique-clay", [KIDNEY], renal_target, 113, (-0.48, 0.85, 0.24))
    draw(
        "renal-collecting-cutaway",
        [KIDNEY, COLLECTING],
        renal_target,
        113,
        (1, 0.12, 0.06),
        ((1, 0.08, 0), (78.4, 160, 291)),
        accent=True,
    )
    draw("renal-collecting-clay", [COLLECTING], renal_target, 113, (0.78, -0.64, 0.08))

    bladder_pts = geometry[PREVOID][0]
    bladder_target = (bladder_pts.min(0) + bladder_pts.max(0)) / 2
    for name in (PREVOID, POSTVOID):
        draw(name + "-clay", [name], bladder_target, 118, (0.56, 1, 0.30))
        draw(
            name + "-section",
            [name],
            bladder_target,
            118,
            (1, 0.12, 0.07),
            ((1, 0, 0), (0, 20, 20)),
        )


def main():
    kidney, bladder, field, work = map(Path, sys.argv[sys.argv.index("--") + 1 : -1])
    witnesses = bool(int(sys.argv[-1]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (work / (KIDNEY + ".mesh")).write_bytes(kidney.read_bytes())
    with np.load(field, allow_pickle=False) as surface:
        affine = surface["affine"]
        positions, faces = reduce_mesh(COLLECTING, surface["vertices"], surface["faces"], 5800)
    write_mesh(work / (COLLECTING + ".mesh"), transform(positions, np.linalg.inv(affine)), faces)

    positions, faces = atlas_bladder(bladder)
    for name, state in zip((PREVOID, POSTVOID), bladder_shapes(positions), strict=True):
        write_mesh(work / (name + ".mesh"), *reduce_mesh(name, state, faces, 5200))
    geometry, report = {}, {}
    for name in (KIDNEY, COLLECTING, PREVOID, POSTVOID):
        matrix = affine if name in (KIDNEY, COLLECTING) else np.eye(4)
        geometry[name], report[name] = compact_checks(work / (name + ".mesh"), matrix)
    clearance = renal_clearance(geometry[KIDNEY], geometry[COLLECTING])
    bladder_volume_ratio = report[POSTVOID]["volumeMm3"] / report[PREVOID]["volumeMm3"]
    if not 0 < bladder_volume_ratio < 0.25:
        raise ValueError(
            f"Expected a distinct reduction in bladder volume, got {bladder_volume_ratio:.3f}"
        )
    result = {
        "exports": report,
        "renalClearance": clearance,
        "bladderShapeVolumeRatio": bladder_volume_ratio,
    }
    (work / "geometry.json").write_text(json.dumps(result, indent=2) + "\n")
    if witnesses:
        render_witnesses(work, geometry)


if __name__ == "__main__":
    main()
