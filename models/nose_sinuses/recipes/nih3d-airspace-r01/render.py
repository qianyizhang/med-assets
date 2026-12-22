"""Render the retained nasal cast views after a clean GLB import."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument("--candidate", type=Path, required=True)
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
candidate, output = args.candidate, args.out
digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
if digest != "3d8c4d56e09d72ae369c697d2bb9435cc3792f9dbe225e7d456ff58174a577be":
    raise ValueError("Nasal cast hash mismatch")
output.mkdir(parents=True)
rows = []
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(candidate))
vs = [
    o.matrix_world @ v.co
    for o in bpy.context.scene.objects
    if o.type == "MESH"
    for v in o.data.vertices
]
lo = Vector([min(v[i] for v in vs) for i in range(3)])
hi = Vector([max(v[i] for v in vs) for i in range(3)])
t = (lo + hi) / 2
s = max(hi - lo)
f = s / 0.15
m = bpy.data.materials.new("Neutral diagnostic")
m.use_nodes = True
b = m.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.42, 0.38, 0.33, 1)
b.inputs["Roughness"].default_value = 0.8
for o in bpy.context.scene.objects:
    if o.type == "MESH":
        o.data.materials.clear()
        o.data.materials.append(m)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 24
sc.cycles.use_denoising = False
sc.render.resolution_x = 1000
sc.render.resolution_y = 1000
sc.render.resolution_percentage = 100
sc.world.color = (0.1, 0.1, 0.1)
sc.view_settings.view_transform = "AgX"
for di, power in [((-0.6, -0.7, 0.8), 14), ((0.5, -0.3, 0.1), 7), ((0, 0.5, 0.5), 10)]:
    bpy.ops.object.light_add(type="AREA", location=t + Vector(di) * f)
    q = bpy.context.object
    q.data.energy = power * f * f
    q.data.shape = "DISK"
    q.data.size = 0.4 * f
    q.rotation_euler = (t - q.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.camera_add()
cam = bpy.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = s * 1.18
cam.data.clip_end = s * 100
sc.camera = cam
views = [("plusY", (0, 1, 0)), ("oblique", (0.7, -1, 0.3))]
for name, d in views:
    cam.location = t + Vector(d).normalized() * s * 3
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    fn = f"candidate-{name}.png"
    sc.render.filepath = str(output / fn)
    bpy.ops.render.render(write_still=True)
    rows.append(
        {
            "file": fn,
            "input_sha256": digest,
            "camera": list(cam.location),
            "target": list(t),
            "ortho_scale": cam.data.ortho_scale,
            "scope": "source-coordinate view; independent display fit; no anatomical axis or physical scale claim",
            "png_sha256": hashlib.sha256((output / fn).read_bytes()).hexdigest(),
        }
    )
(output / "bindings.json").write_text(json.dumps(rows, indent=2) + "\n")
