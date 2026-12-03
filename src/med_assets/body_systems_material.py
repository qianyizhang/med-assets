"""The shared Blender material used in Body Systems teaching renders."""

import bpy


def material(group):
    name = "Gallery · " + group["label"]
    stored = bpy.data.materials.get(name)
    if stored is not None:
        return stored
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    rgb = [int(group["color"][i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [channel / 12.92 if channel < 0.04045 else ((channel + .055) / 1.055) ** 2.4
              for channel in rgb]
    shader = result.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*linear, 1)
    shader.inputs["Roughness"].default_value = 0.78
    shader.inputs["Alpha"].default_value = group["alpha"]
    return result
