"""Render matched views and a sagittal section from the exact packed exports."""

import argparse
import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

PACKAGE = Path(__file__).resolve().parent


def material(name, rgb, opacity=1.0):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    nodes = result.node_tree.nodes
    links = result.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = 0.72
    if opacity < 1:
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = opacity
        links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
        links.new(shader.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes.get("Material Output").inputs[0])
    return result


def model(scene, name, points, faces, surface, *, cut_x=None, cap=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    mesh.materials.append(surface)
    for face in mesh.polygons:
        face.use_smooth = True
    if cut_x is not None:
        mesh.materials.append(cap)
        section = bmesh.new()
        section.from_mesh(mesh)
        bmesh.ops.bisect_plane(
            section,
            geom=[*section.verts, *section.edges, *section.faces],
            dist=1e-6,
            plane_co=(cut_x, 0, 0),
            plane_no=(1, 0, 0),
            clear_outer=True,
        )
        caps = bmesh.ops.holes_fill(
            section, edges=[edge for edge in section.edges if edge.is_boundary]
        )
        for face in caps["faces"]:
            face.material_index = 1
            face.smooth = False
        section.to_mesh(mesh)
        section.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path, help="fresh witness output directory")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    recipe = runpy.run_path(str(PACKAGE / "rebuild.py"))
    rendering = runpy.run_path(str(recipe["REPO"] / "src/med_assets/rendering.py"))
    record = single_asset(PACKAGE / "asset.record.json")
    (exported,) = record["revisions"]
    donor = recipe["donors"]()["fetus"]
    parts = {"fetal-profile": recipe["read_mesh"](donor)}
    identities = {"fetal-profile": sha256(donor).hexdigest()}
    for entry in exported["exports"]:
        name = entry["id"]
        raw = (args.replay / f"{name}.mesh").read_bytes()
        digest = sha256(raw).hexdigest()
        if digest != entry["sha256"] or len(raw) != entry["bytes"]:
            raise ValueError(f"Unexpected packed mesh identity: {name}")
        parts[name] = recipe["read_mesh"](raw)
        identities[name] = digest

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rendering["configure_scene"](scene)
    scene.render.resolution_x, scene.render.resolution_y = 960, 760
    scene.render.film_transparent = False
    scene.cycles.samples = 16
    scene.cycles.transparent_max_bounces = 10
    background = scene.world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (0.035, 0.053, 0.063, 1.0)
    background.inputs[1].default_value = 0.55
    center = Vector((0, -3, 15))
    for name, offset, power in (
        ("Key", (1.3, 1.4, 2.9), 570),
        ("Fill", (-1.6, -1.6, 1.2), 290),
        ("Rim", (1.8, -2.7, 1.3), 360),
    ):
        rendering["area_light"](scene, center, 58, name, offset, power, 2.7)

    fetus, fluid, amnion = parts
    clay = model(scene, fetus, *parts[fetus], material("Neutral clay", (0.62, 0.62, 0.62)))
    rgb = {
        fetus: (0.78, 0.55, 0.43),
        fluid: (0.54, 0.13, 0.012),
        amnion: (0.16, 0.58, 0.64),
    }
    opacity = {fetus: 0.28, fluid: 1.0, amnion: 0.43}
    full = {
        name: model(scene, name, *mesh, material(name, rgb[name], opacity[name]))
        for name, mesh in parts.items()
    }
    # A display-only 0.01 mm depth bias lets the coloured fluid's cap read
    # over the cut flesh face. Both use the packed common maternal midline.
    cuts = {
        name: model(
            scene,
            name + " section",
            *mesh,
            material(name + " cut exterior", rgb[name]),
            cut_x=-0.01 if name == fetus else 0,
            cap=material(name + " cut face", rgb[name]),
        )
        for name, mesh in parts.items()
    }
    objects = [clay, *full.values(), *cuts.values()]
    args.output.mkdir(parents=True)
    views = [
        ("fetal-profile-clay", (0, -3, 14), (1, 0, 0), 100, [clay]),
        ("fetal-profile-context", (0, -3, 14), (1, 0, 0), 100, full.values()),
        ("posterior-window-oblique", (0, -6, 23), (1, -0.35, 0.10), 72, full.values()),
        ("midsagittal-neck-section", (0, -2, 24), (1, 0, 0), 72, cuts.values()),
    ]
    rendered = []
    for slug, target, direction, width, subset in views:
        for obj in objects:
            obj.hide_render = obj not in subset
        front = Vector(direction).normalized()
        camera = scene.camera
        camera.location = Vector(target) + front * 180
        camera.rotation_euler = (-front).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = width
        camera.data.clip_end = 350
        path = args.output / (slug + ".png")
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        rendered.append(
            {
                "file": path.name,
                "sha256": sha256(path.read_bytes()).hexdigest(),
                "viewDirectionRas": direction,
                "targetMm": target,
                "orthographicWidthMm": width,
            }
        )
    receipt = {
        "blenderBuild": bpy.app.build_hash.decode(),
        "meshSha256": identities,
        "section": {"axis": "maternal RAS x", "midlineMm": 0, "fetalCapDepthBiasMm": -0.01},
        "images": rendered,
    }
    (args.output / "renders.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
