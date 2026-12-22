"""Render checked task selections in matched 640-pixel views."""

import hashlib
from pathlib import Path

import bpy
from mathutils import Vector

TISSUE = ("Yao_follicles", "Yao_paracortex", "Yao_medulla_of_lymph_node")
DOME = "Authored schematic diaphragm"
LIVER = "Liver | source surface"
LV = "LV | complete wall"
AORTA = "Aorta | root, ascending, arch and descending"
COLORS = {
    TISSUE[0]: (.89, .69, .23, 1),
    TISSUE[1]: (.59, .36, .53, 1),
    TISSUE[2]: (.40, .64, .79, 1),
    DOME: (.87, .69, .44, 1),
    LIVER: (.54, .28, .25, 1),
    LV: (.68, .30, .31, 1),
    AORTA: (.64, .51, .41, 1),
}
SIZE = 640
NEUTRAL = (.56, .54, .49, 1)


def identity(file):
    return {"sha256": hashlib.sha256(file.read_bytes()).hexdigest(), "bytes": file.stat().st_size}


def opening(asset):
    path = Path(asset["path"]).resolve()
    if identity(path) != {key: asset[key] for key in ("bytes", "sha256")}:
        raise ValueError(f"Wrong export revision: {path}")
    if path.suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False)
    scene = bpy.context.scene
    meshes = {obj.name: obj for obj in scene.objects if obj.type == "MESH"}
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.show_cavity = False
    shading.show_shadows = False
    shading.color_type = "OBJECT"
    shading.show_specular_highlight = True
    camera = bpy.data.objects.new("Review camera", bpy.data.cameras.new("Review camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    camera.data.clip_start = .00001
    camera.data.clip_end = 8
    for name, mesh in meshes.items():
        mesh.color = COLORS.get(name, (.77, .59, .60, 1) if name.startswith("Lung ") else NEUTRAL)
    return scene, camera, meshes


def take(folder, scene, camera, meshes, label, shown, target, direction, scale):
    for name, mesh in meshes.items():
        mesh.hide_render = name not in shown
    if not set(shown) <= meshes.keys():
        raise ValueError(f"Missing selected meshes: {set(shown) - meshes.keys()}")
    camera.location = Vector(target) + Vector(direction).normalized() * scale * 3
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = scale
    shot = folder / f"{label}.png"
    scene.render.filepath = str(shot.resolve())
    bpy.ops.render.render(write_still=True)
    return {
        "file": shot.name, **identity(shot), "frame": scene.frame_current, "visibleNodes": sorted(shown),
        "cameraM": list(camera.location), "targetM": list(target), "orthoScaleM": scale,
    }


def frame_points(points, direction):
    rotation = Vector(direction).to_track_quat("Z", "Y")
    projected = [rotation.inverted() @ position for position in points]
    lower = Vector([min(point[i] for point in projected) for i in range(3)])
    upper = Vector([max(point[i] for point in projected) for i in range(3)])
    target = rotation @ ((lower + upper) / 2)
    scale = max((upper - lower)[:2]) * 1.15
    return target, scale
