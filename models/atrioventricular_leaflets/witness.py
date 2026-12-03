"""Render matched Cardiac Atlas and clean packed valve meshes with exact sections."""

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
REPO = HERE.parents[1]
RENDER = runpy.run_path(str(REPO / "src/med_assets/rendering.py"))
BUILD = runpy.run_path(str(HERE / "rebuild.py"))
PALETTE = {
    "annulus": (0.27, 0.31, 0.42),
    "anterior": (0.23, 0.55, 0.74),
    "posterior": (0.79, 0.51, 0.25),
    "septal": (0.41, 0.66, 0.45),
}


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = 0.64
    return mat


def section_segments(points, faces, level):
    triangles = points[faces].astype(float)
    signs = triangles[..., 1] - level
    selected = (signs.min(axis=1) < 0) & (signs.max(axis=1) >= 0)
    edges_a = triangles[selected]
    edges_b = np.roll(edges_a, -1, axis=1)
    level_a = signs[selected]
    level_b = np.roll(level_a, -1, axis=1)
    crosses = (level_a < 0) != (level_b < 0)
    first, last = edges_a[crosses], edges_b[crosses]
    scale = level_a[crosses] / (level_a[crosses] - level_b[crosses])
    pairs = (first + scale[:, None] * (last - first)).reshape(-1, 2, 3)
    return np.round(pairs[..., (0, 2)], 6).tolist()


def render(output, source, candidate, focus, name, direction, scale, group):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    RENDER["configure_scene"](scene)
    scene.cycles.samples = 24
    scene.render.film_transparent = False
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.085, 0.1, 0.125, 1)
    scene.render.resolution_x, scene.render.resolution_y = 820, 630
    clay = material("matte neutral clay", (0.56, 0.56, 0.56))
    colors = {key: material(key, color) for key, color in PALETTE.items()}
    original = []
    updated = []
    for geometries, items in [(source, original), (candidate, updated)]:
        for part, geometry in geometries.items():
            obj = BUILD["make_object"](part, *geometry)
            for polygon in obj.data.polygons:
                polygon.use_smooth = True
            kind = next((key for key in colors if key in part), "annulus")
            obj.data.materials.append(colors[kind] if group == "color" else clay)
            items.append(obj)

    center = Vector(focus)
    camera = scene.camera
    direction = Vector(direction).normalized()
    camera.location = center + direction * 140
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = scale
    camera.data.clip_end = 400
    for label, offset, energy, size in [
        ("upper light", (0.7, 1.3, 2.0), 520, 2.45),
        ("fill", (-1.5, 0.2, 1.1), 245, 2.2),
        ("edge light", (0.4, -1.4, 0.9), 170, 2.1),
    ]:
        RENDER["area_light"](scene, center, scale, label, offset, energy, size)
    captures = []
    for prefix, shown in [("atlas", original), ("teaching", updated)]:
        if not shown:
            continue
        for obj in original + updated:
            obj.hide_render = obj not in shown
        file = output / f"{name}-{prefix}.png"
        scene.render.filepath = str(file)
        bpy.ops.render.render(write_still=True)
        captures.append(
            dict(file=file.name, sha256=RENDER["sha256"](file), view=list(direction), scaleMm=scale)
        )
    return captures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    meshes = {}
    raw = BUILD["source_geometry"]()
    ports = single_asset(HERE / "asset.record.json")["revisions"][0]["exports"]
    evidence = {
        "sourceSha256": BUILD["DONOR_SHA256"],
        "meshSha256": {port["id"]: port["sha256"] for port in ports},
        "renders": [],
        "sections": {},
    }
    for port in ports:
        path = HERE / port["localPath"]
        if BUILD["digest"](path) != port["sha256"]:
            raise ValueError(f"Render mesh diverges from its exact port: {path}")
        meshes[port["id"]] = BUILD["read_packed"](path)
    for valve, (origin, _) in BUILD["ANNULI"].items():
        atlas = {part: mesh for part, mesh in raw.items() if part.startswith(valve.title())}
        parts = {part: mesh for part, mesh in meshes.items() if part.startswith(valve)}
        # Directions keep the atrial orientation and retain the same crop across
        # the atlas/teaching renders for each valve.
        evidence["renders"].extend(
            render(out, atlas, parts, origin, f"{valve}-atrial", (0, 0.12, 1), 34, "clay")
        )
        evidence["renders"].extend(
            render(
                out,
                {},
                parts,
                (origin[0], origin[1], origin[2] - 4),
                f"{valve}-oblique",
                (0.55, 0.62, 0.56),
                34,
                "color",
            )
        )
        evidence["sections"][valve] = {
            "anteriorLevelMm": origin[1],
            "coordinates": "RAS right / superior",
            "contours": {name: section_segments(*mesh, origin[1]) for name, mesh in parts.items()},
        }
    (out / "witness.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
