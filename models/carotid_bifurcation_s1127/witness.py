"""Render matched neutral clay and cutaway views from the exact packed exports."""

import argparse
import json
import runpy
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def surface(name, color):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    face = material.node_tree.nodes.get("Principled BSDF")
    face.inputs["Base Color"].default_value = (*color, 1)
    face.inputs["Roughness"].default_value = 0.82
    return material


def clay_mesh(name, path, decode, material):
    points, faces = decode(path)
    # Orient and frame evidence in relative physical RAS millimetres.
    points = (points - np.array((143, 120, 392))) * 1.5
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def cut_foreground(obj, direction):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    plane = Vector((0.55, 0.83, 0.045)).normalized()
    bmesh.ops.bisect_plane(
        bm,
        geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        dist=0.0001,
        plane_co=plane * 0.40,
        plane_no=plane,
        clear_outer=True,
    )
    if not bm.faces or not any(edge.is_boundary for edge in bm.edges) or direction.dot(plane) < 0.8:
        raise ValueError("The cutaway must open toward the front camera")
    bm.to_mesh(obj.data)
    bm.free()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.output.mkdir(parents=True)
    rendering = runpy.run_path(str(REPO / "src/med_assets/rendering.py"))
    decode = runpy.run_path(str(HERE / "blender_recipe.py"))["decode"]
    sha = rendering["sha256"]
    # Blender uses its own Python. Resolve the source ref in the installed repository environment.
    record = json.loads(
        subprocess.check_output(
            [
                "uv",
                "run",
                "--offline",
                "python",
                "-m",
                "assetkit.recipe_inputs",
                str(HERE / "asset.record.json"),
            ],
            cwd=REPO,
        )
    )
    donor = record["sources"][0]
    if sha(REPO / donor["path"]) != donor["sha256"]:
        raise ValueError("The neck source differs from the pin")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rendering["configure_scene"](scene)
    scene.cycles.samples = 32
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.65
    scene.render.resolution_x = 700
    scene.render.resolution_y = 740
    scene.render.film_transparent = False
    background = scene.world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (0.038, 0.046, 0.063, 1)
    background.inputs[1].default_value = 0.40
    for name, offset, energy, size in (
        ("Key", (-0.55, 0.85, 1.1), 54, 1.60),
        ("Fill", (1.55, 0.40, 0.20), 16, 1.80),
        ("Reverse", (0.20, -1.10, 0.82), 35, 1.55),
        ("Low", (-0.65, -0.45, -0.75), 9, 1.40),
    ):
        rendering["area_light"](scene, Vector((0, 0, 0)), 42, name, offset, energy, size)

    clay = surface("Neutral clay", (0.52, 0.52, 0.52))
    colors = {
        "carotid-bifurcation": surface("Vessel exterior", (0.33, 0.15, 0.115)),
        "vessel-lumen": surface("Residual lumen", (0.15, 0.36, 0.50)),
        "carotid-plaque": surface("Plaque", (0.87, 0.55, 0.18)),
    }
    objects = {"donor": clay_mesh("Donor", REPO / donor["path"], decode, clay)}
    checked = {}
    for export in record["revisions"][0]["exports"]:
        path = REPO / export["path"]
        part = export["id"]
        digest = checked[part] = sha(path)
        if digest != export["sha256"]:
            raise ValueError(f"Packed witness input changed: {part}")
        objects[part] = clay_mesh(part, path, decode, colors[part])
    original = objects["carotid-bifurcation"]
    opened = original.copy()
    opened.data = original.data.copy()
    opened.name = "Cutaway of carotid-bifurcation"
    scene.collection.objects.link(opened)
    objects["open-carotid"] = opened
    directions = {
        "oblique": Vector((0.8, 1.0, 0.40)).normalized(),
        "posterior": Vector((-0.51, -0.85, 0.29)).normalized(),
        "cutaway": Vector((0.55, 0.83, 0.045)).normalized(),
    }
    cut_foreground(opened, directions["cutaway"])
    overview = Vector((0, 0, -3.5))
    exports = (
        ("donor-clay-oblique", "oblique", ("donor",), overview, 62),
        ("bifurcation-clay-oblique", "oblique", ("carotid-bifurcation",), overview, 62),
        ("bifurcation-clay-posterior", "posterior", ("carotid-bifurcation",), overview, 62),
        (
            "carotid-cutaway",
            "cutaway",
            ("open-carotid", "vessel-lumen", "carotid-plaque"),
            Vector((0, 0, 2)),
            51,
        ),
        (
            "carotid-plaque-detail",
            "cutaway",
            ("open-carotid", "vessel-lumen", "carotid-plaque"),
            Vector((0, 0, 12)),
            29,
        ),
    )
    receipts = []
    for name, view, visible, center, scale in exports:
        for part, obj in objects.items():
            obj.hide_render = part not in visible
        original.data.materials.clear()
        original.data.materials.append(clay)
        direction = directions[view]
        scene.camera.location = center + direction * 180
        scene.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
        scene.camera.data.ortho_scale = scale
        destination = args.output / f"{name}.png"
        scene.render.filepath = str(destination)
        bpy.ops.render.render(write_still=True)
        receipts.append(
            dict(
                file=destination.name,
                sha256=sha(destination),
                meshParts=list(visible),
                cameraRas=list(direction),
                orthographicScaleMm=scale,
            )
        )
    (args.output / "renders.json").write_text(
        json.dumps(
            dict(
                blender=bpy.app.version_string,
                donorSha256=donor["sha256"],
                meshSha256=checked,
                renders=receipts,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
