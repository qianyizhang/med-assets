"""Reduce the faired fields with deterministic Blender quadric collapse."""

import json
import struct
import sys
from pathlib import Path

import bpy
import numpy as np

OWNER = Path(__file__).resolve().parent


def reduce(vertices, faces, triangles):
    center = vertices.mean(axis=0)
    mesh = bpy.data.meshes.new("First-trimester surface")
    mesh.from_pydata(vertices - center, [], faces)
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new("Quadric collapse", "DECIMATE")
    modifier.ratio = min(1, triangles / len(faces))
    modifier.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh = obj.data
    mesh.calc_loop_triangles()
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    indices = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", indices)
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return positions.reshape(-1, 3) + center, indices.reshape(-1, 3)


def main():
    output, build = sys.argv[sys.argv.index("--") + 1 :]
    if bpy.app.build_hash.decode() != build:
        raise ValueError(f"Expected Blender build {build}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    config = json.loads((OWNER / "reference.json").read_bytes())
    for part, settings in config["ports"].items():
        with np.load(Path(output) / f"{part}.npz", allow_pickle=False) as source:
            v, f = reduce(source["faired_vertices"], source["faired_faces"], settings["triangles"])
        with (Path(output) / f"{part}.mesh").open("xb") as stream:
            stream.write(struct.pack("<2I", len(v), len(f)))
            stream.write((v / config["millimetresPerUnit"]).astype("<f4").tobytes())
            stream.write(f.astype("<u4").tobytes())
        print(f"{part}: {len(f)} triangles", flush=True)


if __name__ == "__main__":
    main()
