"""Render matched clay and orthogonal cutaway witnesses of the packed revision."""

import argparse
import json
import runpy
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

PACKAGE = Path(__file__).resolve().parent


def material(name, color, opacity=1.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = 0.78
    shader.inputs["Emission Color"].default_value = (*color, 1.0)
    shader.inputs["Emission Strength"].default_value = emission
    if opacity < 1.0:
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = opacity
        links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
        links.new(shader.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes.get("Material Output").inputs[0])
    return mat


def make_object(scene, name, points, faces, surface, section=None, normal=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    mesh.materials.append(surface)
    if section:
        mesh.materials.append(section)
    for face in mesh.polygons:
        face.use_smooth = True
    if normal is not None:
        cut = bmesh.new()
        cut.from_mesh(mesh)
        bmesh.ops.bisect_plane(
            cut,
            geom=list(cut.verts) + list(cut.edges) + list(cut.faces),
            dist=1e-6,
            plane_co=(0, 0, 0),
            plane_no=normal,
            clear_outer=True,
        )
        # Leave the translucent thyroid envelope open. A thyroid cap would
        # occupy the same plane as the nodule cap and obscure its section.
        if section:
            cap = bmesh.ops.holes_fill(cut, edges=[edge for edge in cut.edges if edge.is_boundary])
            for face in cap["faces"]:
                face.material_index = 1
                face.smooth = False
        cut.to_mesh(mesh)
        cut.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def set_camera(camera, target, direction, up, width):
    front = Vector(direction).normalized()
    right = Vector(up).cross(front).normalized()
    vertical = front.cross(right)
    camera.location = Vector(target) + front * 180.0
    camera.rotation_euler = Matrix((right, vertical, front)).transposed().to_euler()
    camera.data.ortho_scale = width
    camera.data.clip_start = 0.05
    camera.data.clip_end = 280.0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh output directory")
    parser.add_argument(
        "--worked", action="store_true", help="Render the smooth nodule in the r04 gland exterior"
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    recipe = runpy.run_path(str(PACKAGE / "rebuild.py"))
    repo = recipe["REPO"]
    rendering = runpy.run_path(str(repo / "src/med_assets/rendering.py"))
    record = single_asset(PACKAGE / "asset.record.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rendering["configure_scene"](scene)
    scene.render.resolution_x, scene.render.resolution_y = 900, 680
    scene.render.film_transparent = False
    scene.cycles.samples = 20
    scene.cycles.transparent_max_bounces = 10
    background = scene.world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (0.043, 0.056, 0.068, 1.0)
    background.inputs[1].default_value = 0.48

    center = recipe["CENTER"]
    host, nodule, foci = recipe["PARTS"]
    donor = recipe["DONOR"]
    donor_digest = recipe["digest"](donor)
    if donor_digest != recipe["DONOR_SHA"]:
        raise ValueError(f"Witness exterior differs from its exact donor: {donor}")
    points, faces = recipe["read_mesh"](donor)
    packed, identities = {host: (points - center, faces)}, {host: donor_digest}
    revisions = {revision["revisionId"]: revision["exports"] for revision in record["revisions"]}
    exports = revisions["r01"]
    if args.worked:
        nodule = "worked-nodule"
        exports = revisions["worked-r01"]
    for export in exports:
        path = PACKAGE / export["localPath"]
        actual = recipe["digest"](path)
        if actual != export["sha256"]:
            raise ValueError(f"Witness input differs from its record: {path}")
        points, faces = recipe["read_mesh"](path)
        packed[export["id"]] = (points - center, faces)
        identities[export["id"]] = actual

    for name, offset, energy, size in (
        ("Key", (1.5, 1.1, 2.3), 395, 3.0),
        ("Fill", (-2.0, 0.8, 1.4), 180, 2.6),
        ("Reverse", (-0.6, -2.1, 2.3), 300, 2.2),
        ("Low fill", (1.0, -1.8, -2.0), 120, 2.5),
    ):
        rendering["area_light"](scene, Vector((-12.0, -4.0, 0.0)), 24, name, offset, energy, size)

    clay = material("Neutral clay", (0.48, 0.48, 0.48))
    tissue = material("Exterior, illustrative", (0.49, 0.28, 0.29), opacity=0.26)
    lesion = material("Nodule, illustrative", (0.19, 0.41, 0.49), opacity=0.88)
    lesion_cap = material("Nodule section, illustrative", (0.22, 0.45, 0.54), opacity=0.35)
    punctate = material("Foci, illustrative", (0.87, 0.67, 0.27), emission=0.4)
    clay_group = {
        key: make_object(scene, f"{key}-clay", *packed[key], clay) for key in (host, nodule)
    }
    context_group = {
        host: make_object(scene, f"{host}-context", *packed[host], tissue),
        nodule: make_object(
            scene,
            f"{nodule}-context",
            *packed[nodule],
            material("Nodule, translucent", (0.19, 0.41, 0.49), opacity=0.38),
        ),
    }
    if foci in packed:
        context_group[foci] = make_object(scene, f"{foci}-context", *packed[foci], punctate)
    sections = {}
    directions = {"axial": (0, 0, 1), "sagittal": (1, 0, 0)}
    for name, direction in directions.items():
        sections[name] = {
            key: make_object(scene, f"{key}-{name}", *packed[key], surface, cap, direction)
            for key, surface, cap in (
                (host, tissue, None),
                (nodule, lesion, lesion_cap),
                (foci, punctate, punctate),
            )
            if key in packed
        }
    all_objects = list(clay_group.values()) + list(context_group.values())
    all_objects += [obj for group in sections.values() for obj in group.values()]

    overview = ((-11.5, -5.0, 0), (0.36, 1.0, 0.30), (0, 0, 1), 64.0)
    views = [
        ("thyroid-clay-oblique", overview, {host: clay_group[host]}, None),
        ("thyroid-context-oblique", overview, context_group, None),
        (
            "nodule-clay-anterolateral",
            ((0, 0, 0), (1.0, 0.44, 0.25), (0, 0, 1), 25),
            {nodule: clay_group[nodule]},
            None,
        ),
        (
            "nodule-clay-posteromedial",
            ((0, 0, 0), (-1.0, -0.44, -0.25), (0, 0, 1), 25),
            {nodule: clay_group[nodule]},
            None,
        ),
        (
            "nodule-section-axial",
            ((-5.6, -0.8, 0), directions["axial"], (0, 1, 0), 37.0),
            sections["axial"],
            "axial",
        ),
        (
            "nodule-section-sagittal",
            ((0, -0.8, 0), directions["sagittal"], (0, 0, 1), 37.0),
            sections["sagittal"],
            "sagittal",
        ),
    ]
    args.output.mkdir(parents=True)
    images = []
    for name, pose, visible, cut in views:
        set_camera(scene.camera, *pose)
        for obj in all_objects:
            obj.hide_render = obj not in visible.values()
        path = args.output / f"{name}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        images.append(
            {
                "file": path.name,
                "sha256": recipe["digest"](path),
                "visible": list(visible),
                "viewDirectionRas": pose[1],
                "orthographicWidthMm": pose[3],
                "sectionNormalRas": directions[cut] if cut else None,
            }
        )
    receipt = {
        "blenderBuild": bpy.app.build_hash.decode(),
        "meshSha256": identities,
        "sectionOriginRasMm": center.tolist(),
        "images": images,
    }
    (args.output / "renders.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
