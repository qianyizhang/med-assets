"""Render exact packed AAA surfaces in matched clay and measure their section contours."""

import argparse
import json
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

HERE = Path(__file__).resolve().parent


def create_mesh(scene, name, coordinates, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(coordinates.tolist(), [], faces.tolist())
    data.update()
    for polygon in data.polygons:
        polygon.use_smooth = True
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    data.materials.append(material)
    return obj


def render_clay(output, source, candidate, rendering):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rendering["configure_scene"](scene)
    scene.cycles.samples = 24
    scene.render.resolution_x = 650
    scene.render.resolution_y = 650
    gray = bpy.data.materials.new("Matte neutral clay")
    gray.use_nodes = True
    bsdf = gray.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.54, 0.54, 0.54, 1)
    bsdf.inputs["Roughness"].default_value = 0.83
    normal, changed = (
        create_mesh(scene, name, positions, indices, gray)
        for name, (positions, indices) in [("normal", source), ("sac", candidate)]
    )
    both = np.vstack((source[0], candidate[0]))
    # Keep the same trunk height, crop and camera for source and sac.
    bounds = np.array([both.min(0), both.max(0)])
    bounds[:, 2] = (candidate[0][:, 2].min() - 3, candidate[0][:, 2].max() + 3)
    center = Vector(bounds.mean(0))
    scene.camera.data.ortho_scale = 145
    scene.camera.data.clip_end = 1000
    scene.render.film_transparent = False
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.067, 0.08, 0.093, 1)
    witnesses = []
    for view, shift in [("anterior", (0, 1, 0.06)), ("lateral-oblique", (1, 0.31, 0.07))]:
        direction = Vector(shift).normalized()
        scene.camera.location = center + direction * 500
        scene.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
        lights = [
            rendering["area_light"](scene, center, 120, name, offset, energy, size)
            for name, offset, energy, size in [
                ("Broad key", (1.0, 1.25, 1.80), 360, 2.4),
                ("Fill", (1.75, -0.76, -0.20), 160, 2.7),
                ("Lower fill", (0.7, 1.4, -1.48), 106, 2.8),
                ("Rim", (-0.68, -1.00, 0.91), 205, 1.8),
            ]
        ]
        for obj in (normal, changed):
            normal.hide_render, changed.hide_render = normal != obj, changed != obj
            destination = output / f"{obj.name}-clay-{view}.png"
            scene.render.filepath = str(destination)
            bpy.ops.render.render(write_still=True)
            witnesses.append(
                dict(
                    file=destination.name,
                    sha256=rendering["sha256"](destination),
                    view=view,
                    geometry=obj.name,
                )
            )
        for lamp in lights:
            bpy.data.lights.remove(lamp.data, do_unlink=True)
    return witnesses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh evidence directory")
    parser.add_argument("--mesh-dir", type=Path, default=HERE / "exports/r01")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    recipe = runpy.run_path(str(HERE / "rebuild.py"))
    rendering = runpy.run_path(str(HERE.parents[1] / "src/med_assets/rendering.py"))
    source_path = recipe["SOURCE"]
    if recipe["sha"](source_path) != recipe["SOURCE_SHA"]:
        raise ValueError("The governed s1233 donor differs from its pin")
    source = recipe["read_mesh"](source_path)
    exports = single_asset(HERE / "asset.record.json")["revisions"][0]["exports"]
    meshes = {}
    evidence = {"sourceSha256": recipe["SOURCE_SHA"], "meshSha256": {}, "sections": {}}
    for entry in exports:
        name = entry["id"]
        path = args.mesh_dir / f"{name}.mesh"
        if recipe["sha"](path) != entry["sha256"]:
            raise ValueError(f"Witness input differs from its exact record: {name}")
        evidence["meshSha256"][name] = entry["sha256"]
        meshes[name] = recipe["read_mesh"](path)
    wall = meshes["aaa-outer-wall"]
    section_z = 178.7 * recipe["VOXEL_MM"] + recipe["ORIGIN_MM"][2]
    wall_points = wall[0]
    low, high = wall_points[:, 2].min(), wall_points[:, 2].max()
    end_x = [wall_points[wall_points[:, 2] == z, 0].mean() for z in (low, high)]
    slope = (end_x[1] - end_x[0]) / (high - low)
    for name, axis, level, shear in [
        ("transverse", 2, section_z, 0),
        ("longitudinal", 0, end_x[0], slope),
    ]:
        evidence["sections"][name] = {
            "axis": axis,
            "levelMm": level,
            "xShearPerZ": shear,
            "shearOriginZMm": low,
            "parts": {},
        }
        for part, (vertices, faces) in {"normal-donor": source, **meshes}.items():
            points = vertices.copy()
            points[:, 0] -= shear * (points[:, 2] - low)
            contour = recipe["segments"](points[faces], axis, level)
            evidence["sections"][name]["parts"][part] = np.round(
                np.delete(contour, axis, axis=2), 6
            ).tolist()
    args.output.mkdir(parents=True)
    evidence["renders"] = render_clay(args.output, source, wall, rendering)
    (args.output / "witness.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
