"""Protect native contour neighborhoods while simplifying the prospective Q11 surface."""
from hashlib import sha256
from pathlib import Path
import struct
import sys

import bpy
import numpy as np


def main():
    source, out = map(Path, sys.argv[sys.argv.index("--") + 1:])
    assert bpy.app.version == (5, 2, 3), bpy.app.version_string
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with np.load(source, allow_pickle=False) as mesh:
        positions, faces, affine, weights = [mesh[name] for name in ("vertices", "faces", "affine", "weights")]
        target = int(mesh["triangles"])
    center = positions.mean(axis=0)
    model = bpy.data.meshes.new("Q11 right renal liver")
    model.from_pydata(positions - center, [], faces)
    model.update()
    obj = bpy.data.objects.new("Q11 right renal liver", model)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    group = obj.vertex_groups.new(name="Simplification allowed")
    for index, weight in enumerate(weights):
        group.add([index], 1 - float(weight), "REPLACE")
    decimate = obj.modifiers.new("Weighted collapse outside protected bands", "DECIMATE")
    decimate.ratio = target / len(faces)
    decimate.vertex_group = group.name
    decimate.vertex_group_factor = 100
    decimate.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=decimate.name)
    result = obj.data
    result.calc_loop_triangles()
    vertices = np.empty(3 * len(result.vertices), dtype=np.float32)
    result.vertices.foreach_get("co", vertices)
    indices = np.empty(3 * len(result.loop_triangles), dtype=np.int32)
    result.loop_triangles.foreach_get("vertices", indices)
    inverse = np.linalg.inv(affine)
    voxel = (vertices.reshape(-1, 3) + center) @ inverse[:3, :3].T + inverse[:3, 3]
    packed = struct.pack("<2I", len(voxel), len(indices) // 3) + voxel.astype("<f4").tobytes() + indices.astype("<u4").tobytes()
    with out.open("xb") as stream:
        stream.write(packed)
    print(f"Q11 {sha256(packed).hexdigest()}, {len(packed)} bytes, {len(indices) // 3} triangles.", flush=True)


if __name__ == "__main__":
    main()

