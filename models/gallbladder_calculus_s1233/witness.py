"""Render matched clay and teaching cutaways from the exact packed gallbladder meshes."""

import argparse
import json
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

HERE = Path(__file__).resolve().parent


def material(name, color, opacity=1.0, roughness=0.78):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    face = nodes.get("Principled BSDF")
    face.inputs["Base Color"].default_value = (*color, 1)
    face.inputs["Roughness"].default_value = roughness
    if opacity < 1:
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = opacity
        links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
        links.new(face.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes.get("Material Output").inputs[0])
    return material


def object_mesh(scene, name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def render(scene, objects, paths, poses, styles):
    rows = []
    for name, pose, materials in styles:
        scene.camera.location, rotation, scale = poses[pose]
        scene.camera.rotation_euler = rotation.to_euler()
        scene.camera.data.ortho_scale = scale
        for key, obj in objects.items():
            obj.hide_render = key not in materials
            if key in materials:
                obj.data.materials.clear()
                obj.data.materials.append(materials[key])
        destination = paths["output"] / f"{name}.png"
        scene.render.filepath = str(destination)
        bpy.ops.render.render(write_still=True)
        rows.append(
            {
                "image": destination.name,
                "sha256": paths["sha"](destination),
                "visible": list(materials),
                "camera": pose,
                "orthoScaleMm": scale,
            }
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh render directory")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    recipe = runpy.run_path(str(HERE / "rebuild.py"))
    rendering = runpy.run_path(str(HERE.parents[1] / "src/med_assets/rendering.py"))
    digest = rendering["sha256"]
    record = single_asset(HERE / "asset.record.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rendering["configure_scene"](scene)
    scene.cycles.samples = 32
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.threads = 4
    scene.render.resolution_x = 850
    scene.render.resolution_y = 535
    scene.render.film_transparent = False
    background = scene.world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (0.04, 0.058, 0.065, 1)
    background.inputs[1].default_value = 0.42

    source = recipe["SOURCE"]
    if digest(source) != recipe["SOURCE_SHA"]:
        raise ValueError("The governed s1233 donor differs from its pin")
    host, host_faces = recipe["read_mesh"](source)
    center = (host.min(0) + host.max(0)) * 0.5
    span = max(np.ptp(host, axis=0))
    objects = {"donor": object_mesh(scene, "donor", host - center, host_faces)}
    ids = {}
    for export in record["revisions"][0]["exports"]:
        path = HERE / export["localPath"]
        if digest(path) != export["sha256"]:
            raise ValueError(f"Witness input differs from the owner record: {path}")
        key = export["id"]
        ids[key] = export["sha256"]
        points, faces = recipe["read_mesh"](path)
        objects[key] = object_mesh(scene, key, points - center, faces)

    width = Vector(recipe["longitudinal_frame"](host)[1].tolist())
    directions = {
        "section": (0.08, 0.24, 1.00),
        "reverse": (0.35, -0.38, -0.85),
        "side": (0.72, -0.63, 0.46),
    }
    poses = {}
    neighbor_radius = 1.16 * max(np.linalg.norm(p - center) for p in host)
    for name, direction in directions.items():
        front = Vector(direction).normalized()
        right = (width - front * width.dot(front)).normalized()
        up = front.cross(right)
        rotation = Matrix((right, up, front)).transposed()
        poses[name] = front * (span * 4), rotation, neighbor_radius * 2
    scene.camera.data.clip_start = 0.05
    scene.camera.data.clip_end = span * 15
    for name, offset, energy, size in (
        ("Key", (-0.85, -0.48, 2.2), 147, 1.65),
        ("Fill", (1.60, 0.22, 1.05), 42, 2.2),
        ("Side", (0.20, -1.45, 0.48), 43, 1.35),
        ("Reverse", (-0.45, 0.70, -2.2), 104, 1.7),
    ):
        rendering["area_light"](scene, Vector((0, 0, 0)), span, name, offset, energy, size)

    clay = material("Neutral clay", (0.53, 0.53, 0.53))
    wall = material("Wall", (0.28, 0.42, 0.31))
    lumen = material("Lumen", (0.13, 0.44, 0.48), opacity=0.19, roughness=0.86)
    stone = material("Stone", (0.83, 0.56, 0.29))
    args.output.mkdir(parents=True)
    styles = [
        ("source-clay-reverse", "reverse", {"donor": clay}),
        ("wall-clay-reverse", "reverse", {"gallbladder-wall": clay}),
        ("wall-clay-section", "section", {"gallbladder-wall": clay}),
        (
            "supine-cutaway",
            "section",
            {"gallbladder-wall": wall, "gallbladder-lumen": lumen, "calculus-supine": stone},
        ),
        (
            "decubitus-cutaway",
            "section",
            {"gallbladder-wall": wall, "gallbladder-lumen": lumen, "calculus-decubitus": stone},
        ),
        (
            "decubitus-side",
            "side",
            {"gallbladder-wall": wall, "gallbladder-lumen": lumen, "calculus-decubitus": stone},
        ),
    ]
    rows = render(scene, objects, {"output": args.output, "sha": digest}, poses, styles)
    receipt = {
        "blender": bpy.app.version_string,
        "donorSha256": recipe["SOURCE_SHA"],
        "meshSha256": ids,
        "directionsRas": directions,
        "renders": rows,
    }
    (args.output / "renders.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
