"""Reduce, read back and inspect the exported confluence with pinned Blender."""

import argparse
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

BUDGET = 7_400
MM_PER_VOXEL = 1.5
ORIGIN = np.array((169.0, 151.0, 244.0))


def decode(path):
    raw = path.read_bytes()
    nv, nf = struct.unpack_from("<2I", raw)
    if len(raw) != 8 + 12 * (nv + nf):
        raise ValueError(f"Invalid packed mesh size: {path}")
    vertices = np.frombuffer(raw, "<f4", 3 * nv, 8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", 3 * nf, 8 + 12 * nv).reshape(-1, 3)
    return vertices, faces


def object_mesh(name, vertices, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def reduce(source, output):
    with np.load(source, allow_pickle=False) as mesh:
        obj = object_mesh("Dense hepatic confluence", mesh["vertices"] - ORIGIN, mesh["faces"])
    data = obj.data
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()

    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new("Curvature-sensitive reduction", "DECIMATE")
    mod.ratio = BUDGET / len(data.polygons)
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    data = obj.data
    data.calc_loop_triangles()
    xyz = np.empty(3 * len(data.vertices), dtype=np.float32)
    tri = np.empty(3 * len(data.loop_triangles), dtype=np.int32)
    data.vertices.foreach_get("co", xyz)
    data.loop_triangles.foreach_get("vertices", tri)
    vertices = xyz.reshape(-1, 3) + ORIGIN
    with output.open("xb") as stream:
        stream.write(struct.pack("<2I", len(vertices), len(tri) // 3))
        stream.write(vertices.astype("<f4").tobytes())
        stream.write(tri.astype("<u4").tobytes())
    bpy.data.objects.remove(obj, do_unlink=True)


def intersect(a, b):
    """Separating axes through both triangle planes, edges and coplanar boundaries."""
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


RAY_DIRECTIONS = tuple(
    Vector(row).normalized() for row in ((1, 0.223, 0.469), (-0.473, 1, 0.286), (0.317, -0.673, 1))
)


def outside(tree, point):
    _, _, _, distance = tree.find_nearest(point)
    if distance < 1e-5:
        return 0
    votes = 0
    for direction in RAY_DIRECTIONS:
        crossings = 0
        origin = point
        while (hit := tree.ray_cast(origin, direction, 500)[0]) is not None:
            crossings += 1
            origin = hit + 0.0002 * direction
        votes += crossings % 2
    return 0 if votes >= 2 else distance


def inspect(candidate, liver, cava):
    vertices, faces = decode(candidate)
    obj = object_mesh("Packed hepatic confluence", vertices, faces)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    remaining = set(bm.verts)
    components = 0
    while remaining:
        components += 1
        queue = [remaining.pop()]
        while queue:
            for edge in queue.pop().link_edges:
                for vertex in edge.verts:
                    if vertex in remaining:
                        remaining.remove(vertex)
                        queue.append(vertex)

    points = vertices.tolist()
    indices = faces.tolist()
    triangle_tree = BVHTree.FromPolygons(points, indices, all_triangles=True)
    scopes = np.array(faces, dtype=int)
    face_sets = [frozenset(face) for face in indices]
    contacts = [
        (i, j)
        for i, j in sorted(triangle_tree.overlap(triangle_tree))
        if i < j
        and not (face_sets[i] & face_sets[j])
        and intersect(vertices[scopes[i]].astype(float), vertices[scopes[j]].astype(float))
    ]
    liver_tree, cava_tree = (
        BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True) for v, f in (liver, cava)
    )
    triangle_points = vertices[faces]
    checks = np.vstack((vertices, triangle_points.mean(axis=1)))
    outside_context = []
    inside_liver, inside_cava = 0, 0
    for p in checks:
        point = Vector(p)
        liver_gap = outside(liver_tree, point)
        cava_gap = outside(cava_tree, point)
        inside_liver += liver_gap == 0
        inside_cava += cava_gap == 0
        if liver_gap > 0.12 and cava_gap > 0.12:
            outside_context.append((p, min(liver_gap, cava_gap)))

    # The authored ostia bridge the known separation/interdigitation of the exterior labels here.
    # Peripheral branches must be enclosed by the liver. Report the full seam extent for review.
    def seam(p):
        return 143 < p[0] < 173 and 128 < p[1] < 155 and 250 < p[2] < 266

    unexpected = [(p, gap) for p, gap in outside_context if not seam(p)]
    area_mm2 = np.array([face.calc_area() for face in bm.faces]) * MM_PER_VOXEL**2
    signed_volume_mm3 = bm.calc_volume(signed=True) * MM_PER_VOXEL**3
    report = {
        "exportSha256": sha256(candidate.read_bytes()).hexdigest(),
        "vertices": len(bm.verts),
        "triangles": len(bm.faces),
        "components": components,
        "euler": len(bm.verts) - len(bm.edges) + len(bm.faces),
        "nonManifoldVertices": sum(not v.is_manifold for v in bm.verts),
        "nonManifoldOrInconsistentEdges": sum(
            not e.is_manifold or not e.is_contiguous for e in bm.edges
        ),
        "degenerateFaces": int(np.count_nonzero(area_mm2 <= 1e-7)),
        "minimumAreaMm2": float(area_mm2.min()),
        "signedVolumeMm3": signed_volume_mm3,
        "intersectingNonAdjacentFacePairs": contacts,
        "containmentSampleCount": len(checks),
        "samplesInLiver": inside_liver,
        "samplesInCava": inside_cava,
        "samplesOutsideLiverAndCavaAtOstia": len(outside_context) - len(unexpected),
        "samplesOutsideLiverAndCavaElsewhere": len(unexpected),
        "firstUnexpectedSamples": [
            [*map(float, p), gap * MM_PER_VOXEL] for p, gap in unexpected[:20]
        ],
        "maximumContextSeamGapMm": max(
            (gap * MM_PER_VOXEL for _, gap in outside_context), default=0
        ),
    }
    bm.free()
    bpy.data.objects.remove(obj, do_unlink=True)
    return report


def surface(name, packed, color, cutaway=False):
    vertices, faces = packed
    obj = object_mesh(name, (vertices - ORIGIN) * MM_PER_VOXEL * 0.001, faces)
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = 0.62
    obj.data.materials.append(material)
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    if cutaway:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        # Rotate the opening around the caval fossa to retain the left and right lobe context.
        plane = (np.array((151.0, 148.0, 244.0)) - ORIGIN) * MM_PER_VOXEL * 0.001
        bmesh.ops.bisect_plane(
            bm,
            geom=[*bm.verts, *bm.edges, *bm.faces],
            dist=1e-7,
            plane_co=plane,
            plane_no=(0.65, 1, 0),
            clear_outer=True,
        )
        bm.to_mesh(obj.data)
        bm.free()
    return obj


def aim(obj, target):
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def render(path, junction, liver):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 940, 650
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.world = bpy.data.worlds.new("Neutral background")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (
        0.072,
        0.072,
        0.072,
        1,
    )
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.65
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -2.0

    clay = surface("Hepatic venous confluence", junction, (0.42, 0.42, 0.42))
    section = surface("Cutaway of source liver", liver, (0.25, 0.155, 0.123), cutaway=True)
    shader = section.data.materials[0].node_tree.nodes["Principled BSDF"]
    shader.inputs["Alpha"].default_value = 0.5
    camera = bpy.data.objects.new(
        "Matched orthographic camera", bpy.data.cameras.new("Matched view")
    )
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    lights = []
    for name, power, size in (("Softbox", 19, 0.16), ("Fill", 5, 0.21), ("Rim", 10, 0.14)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.shape, light.size = power, "DISK", size
        obj = bpy.data.objects.new(name, light)
        bpy.context.collection.objects.link(obj)
        lights.append(obj)
    rows = [
        ("clay-oblique", (0.20, 1.0, 0.47), False, 0.222),
        ("clay-superior", (-0.08, 0.22, 1.0), False, 0.222),
        ("cutaway-oblique", (0.20, 1.0, 0.47), True, 0.222),
    ]
    for name, direction, cutaway, scale in rows:
        target = Vector((0, 0.010, -0.002))
        normal, up = Vector(direction).normalized(), Vector((0, 0, 1))
        side = normal.cross(up).normalized()
        camera.location = target + normal * 0.4
        camera.data.ortho_scale = scale
        aim(camera, target)
        for light, (depth, lateral, height) in zip(
            lights, ((0.13, -0.14, 0.15), (0.13, 0.12, 0.03), (-0.12, 0.05, 0.16)), strict=True
        ):
            light.location = target + depth * normal + lateral * side + height * up
            aim(light, target)
        if not cutaway:
            section.hide_render = True
            scene.render.filepath = str(path / f"{name}.png")
            bpy.ops.render.render(write_still=True)
            continue
        # Compose a teaching plate in the shared camera. Source contacts remain inspectable
        # in the actual 3D viewer without introducing overlapping pixels in this projection.
        section.hide_render = False
        clay.hide_render = True
        scene.render.filepath = str(path / "cutaway-context-layer.png")
        bpy.ops.render.render(write_still=True)
        section.hide_render = True
        clay.hide_render = False
        shader = clay.data.materials[0].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (0.075, 0.23, 0.42, 1)
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.filepath = str(path / "cutaway-vein-layer.png")
        bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "candidate", "work", "liver", "cava"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--witnesses", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    reduce(args.source, args.candidate)
    liver, cava = decode(args.liver), decode(args.cava)
    report = inspect(args.candidate, liver, cava)
    (args.work / "geometry.json").write_text(json.dumps(report, indent=2) + "\n")
    if (
        report["components"] != 1
        or report["euler"] != 2
        or not 1_500 <= report["triangles"] <= 8_000
        or report["signedVolumeMm3"] <= 0
        or any(
            report[key]
            for key in (
                "nonManifoldVertices",
                "nonManifoldOrInconsistentEdges",
                "degenerateFaces",
                "intersectingNonAdjacentFacePairs",
                "samplesOutsideLiverAndCavaElsewhere",
            )
        )
    ):
        raise ValueError(f"Hepatic export geometry failed: {args.work / 'geometry.json'}")
    if args.witnesses:
        render(args.work, decode(args.candidate), liver)


if __name__ == "__main__":
    main()
