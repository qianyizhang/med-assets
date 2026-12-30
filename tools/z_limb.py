"""Build regional studies from a single evaluation of each selected Z-Anatomy member."""

import argparse
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import bpy
from z_anatomy import load_native_surfaces, new_export_directory, pinned_member_hash


@dataclass(frozen=True)
class Finish:
    name: str
    rgb: tuple[float, float, float]
    roughness: float = 0.7
    alpha: float = 1.0


@dataclass(frozen=True)
class Study:
    filename: str
    title: str
    parts: tuple[tuple[str, Finish], ...]
    joint_region: str = ""

    @property
    def names(self):
        return tuple(name for name, _ in self.parts)


BONE = Finish("Bone | illustrative ivory", (0.44, 0.40, 0.32))
LIGAMENT = Finish("Ligament | illustrative cream", (0.52, 0.40, 0.18))
CAPSULE = Finish("Capsule | illustrative transparency", (0.16, 0.34, 0.40), alpha=0.08)
LABRUM = Finish("Meniscus or labrum | illustrative blue", (0.08, 0.28, 0.34))
FAT = Finish("Infrapatellar fat pad | illustrative yellow", (0.60, 0.34, 0.05))
JOINT_ROLES = {
    FAT: "fat",
    BONE: "bone",
    LIGAMENT: "ligament",
    CAPSULE: "capsule",
    LABRUM: "fibrocartilage",
}


@dataclass(frozen=True)
class Selection:
    filename: str
    names: tuple[str, ...]
    export: Callable


def material(finish):
    result = bpy.data.materials.new(finish.name)
    result.use_nodes = True
    result.diffuse_color = (*finish.rgb, finish.alpha)
    surface = result.node_tree.nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (*finish.rgb, 1)
    surface.inputs["Roughness"].default_value = finish.roughness
    surface.inputs["Alpha"].default_value = finish.alpha
    if finish.alpha < 1:
        result.surface_render_method = "BLENDED"
    return result


def export_study(study, surfaces, output, source_hash):
    if isinstance(study, Selection):
        study.export(surfaces, output / study.filename)
        return
    scene = bpy.context.scene
    if not study.joint_region:
        scene["source"] = "Z-Anatomy / BodyParts3D"
        scene["license"] = "CC BY-SA 4.0; retain historical BodyParts3D CC BY-SA 2.1 Japan credit"
        scene["scope"] = study.title
    objects = []
    finishes = {}
    for name, finish in study.parts:
        if finish not in finishes:
            finishes[finish] = material(finish)
        native = surfaces[name]
        mesh = native.mesh
        if study.joint_region:
            # Joint editions tessellate in baked native world coordinates.
            mesh = mesh.copy()
            mesh.name = name + " evaluated"
            mesh.transform(native.matrix_world)
            if study.joint_region == "knee":
                for attr in ("sharp_edge", "sharp_face", "custom_normal"):
                    if attr in mesh.attributes:
                        mesh.attributes.remove(mesh.attributes[attr])
                for polygon in mesh.polygons:
                    polygon.use_smooth = True
            mesh.update()
        mesh.materials.clear()
        mesh.materials.append(finishes[finish])
        suffix = " candidate" if study.joint_region else ""
        obj = bpy.data.objects.new(name + suffix, mesh)
        bpy.context.collection.objects.link(obj)
        if study.joint_region:
            obj["source_object_name"] = name
            obj["component_role"] = JOINT_ROLES[finish]
            obj["anatomy_id"] = "joints"
            obj["asset_id"] = f"regional_{study.joint_region}_r01"
            obj["view_role"] = "context" if finish == BONE else "surface"
            obj["source_frame"] = "Z-Anatomy native evaluated world; not BP3D registered"
        else:
            obj.matrix_world = native.matrix_world
            obj["source_object"] = name
            obj["source_sha256"] = source_hash
        objects.append(obj)
    destination = output / study.filename
    result = bpy.ops.export_scene.gltf(
        filepath=str(destination),
        export_format="GLB",
        export_animations=False,
        export_extras=True,
        export_cameras=False,
        export_lights=False,
        export_texcoords=not study.joint_region,
    )
    if result != {"FINISHED"} or not destination.is_file():
        raise RuntimeError(f"GLB export did not finish: {study.filename}")
    for obj in objects:
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if study.joint_region:
            bpy.data.meshes.remove(mesh)
    for finish in finishes.values():
        bpy.data.materials.remove(finish)


def build(studies, source, output, *, edit=None):
    with new_export_directory(output) as exports:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        names = tuple(dict.fromkeys(name for study in studies for name in study.names))
        surfaces = load_native_surfaces(source, names, edit=edit)
        source_hash = pinned_member_hash()
        for study in studies:
            export_study(study, surfaces, exports, source_hash)


def main(studies):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    build(studies, args.source, args.out)
