"""Shared clean import and orthographic framing for matched teaching views."""

import hashlib
import re
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path.cwd()
NEUTRAL = (0.51, 0.43, 0.38)
SIZE = 640


def identity(path):
    data = path.read_bytes()
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def open_model(row):
    path = ROOT / row["path"]
    if identity(path) != {key: row[key] for key in ("sha256", "bytes")}:
        raise ValueError(f"Wrong bytes for {path}")
    if path.suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path))
        scene = bpy.context.scene
        meshes = [o for o in bpy.context.view_layer.objects if o.type == "MESH" and o.visible_get()]
        for obj in scene.objects:
            obj.hide_render = obj not in meshes
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False)
        scene = bpy.context.scene
        meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    if not meshes:
        raise ValueError(f"No meshes in {path}")
    return scene, meshes


def configure(scene):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.studiolight_rotate_z = 0.0
    shading.show_cavity = False
    shading.show_shadows = False
    shading.show_specular_highlight = True
    shading.background_type = "WORLD"
    scene.world = bpy.data.worlds.new("Review backdrop")
    scene.world.color = (0.035, .035, .035)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    camera = bpy.data.objects.new("TAQ review camera", bpy.data.cameras.new("TAQ review camera"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    scene.camera = camera
    return camera


def frame_camera(camera, framed, direction):
    points = [obj.matrix_world @ Vector(point) for obj in framed for point in obj.bound_box]
    rotation = Vector(direction).to_track_quat("Z", "Y")
    projected = [rotation.inverted() @ point for point in points]
    lower = Vector([min(point[i] for point in projected) for i in range(3)])
    upper = Vector([max(point[i] for point in projected) for i in range(3)])
    span = max(upper - lower)
    camera.location = rotation @ ((lower + upper) / 2 + Vector((0, 0, 3 * span)))
    camera.rotation_mode = "QUATERNION"
    camera.rotation_quaternion = rotation
    camera.data.clip_start = max(.00001, span * .0001)
    camera.data.clip_end = span * 12
    camera.data.ortho_scale = max((upper - lower)[:2]) * 1.13


def shot(scene, camera, meshes, direction, path, palette, visible=None, fixed=False):
    if not fixed:
        frame_camera(camera, meshes, direction)
    shown = meshes if visible is None else visible
    for obj in meshes:
        obj.hide_render = obj not in shown
    shading = scene.display.shading
    shading.color_type = "MATERIAL" if palette else "SINGLE"
    shading.single_color = NEUTRAL
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return {
        "file": path.name,
        **identity(path),
        "direction": direction,
        "camera": list(camera.location),
        "orthoScale": camera.data.ortho_scale,
        "palette": palette,
        "visible": sorted(obj.name for obj in shown),
    }


def camera_views(row, scene, objects, folder, side, bindings):
    camera = configure(scene)
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    result = []
    for index, view in enumerate(row["views"]):
        visible = [o for n, o in objects.items()
                   if not view.get("visible") or re.search(view["visible"], n, re.I)]
        framed = [o for n, o in objects.items()
                  if re.search(view["focus"], n, re.I)] if view.get("focus") else visible
        if not framed:
            raise ValueError(f"No matched focus for {row['name']} {view}")
        direction = view["direction"]
        if bindings is None:
            frame_camera(camera, framed, direction)
            camera.data.ortho_scale *= view.get("zoom", 1.)
            if "offset" in view:
                camera.location += Vector(view["offset"])
        else:
            binding = bindings[index]
            camera.location = binding["location"]
            camera.rotation_mode = "QUATERNION"
            camera.rotation_quaternion = binding["rotation"]
            camera.data.clip_start = binding["clip"][0]
            camera.data.clip_end = binding["clip"][1]
            camera.data.ortho_scale = binding["ortho"]
        output = folder / f"{side}-{index}.png"
        info = shot(scene, camera, list(objects.values()), direction, output,
                             view.get("palette", True), visible, fixed=True)
        result.append({"file": output.name, "sha256": info["sha256"], "camera": direction,
                       "location": list(camera.location), "rotation": list(camera.rotation_quaternion),
                       "clip": [camera.data.clip_start, camera.data.clip_end],
                       "ortho": camera.data.ortho_scale})
    return result
