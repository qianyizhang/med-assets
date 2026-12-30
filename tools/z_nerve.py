"""Native nerve study selections shared by standalone and multi-study replays."""

import hashlib
import json
import time
from dataclasses import dataclass

from z_anatomy import load_native_surfaces, new_export_directory, pinned_member_hash

SOURCE_SHA = pinned_member_hash()
NERVES = [
    "Median nerve.r",
    "Common palmar digital branches of median nerve.r",
    "Proper palmar digital branches of median nerve.r",
]
CARPALS = [
    n + " bone.r"
    for n in [
        "Scaphoid",
        "Lunate",
        "Triquetrum",
        "Pisiform",
        "Trapezium",
        "Trapezoid",
        "Capitate",
        "Hamate",
    ]
]
METACARPALS = [n + " metacarpal bone.r" for n in ["First", "Second", "Third", "Fourth", "Fifth"]]
DIGITS = ["first", "second", "third", "fourth", "fifth"]
PHALANGES = [
    f"{level} phalanx of {digit} finger of hand.r"
    for level in ["Proximal", "Middle", "Distal"]
    for digit in DIGITS
    if not (level == "Middle" and digit == "first")
]


def check_inputs(source, output):
    if output.exists():
        raise FileExistsError("Output directory must be new")
    with source.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != SOURCE_SHA:
            raise ValueError("Exact pinned Startup.blend required")


@dataclass(frozen=True)
class NerveStudy:
    names: tuple[str, ...]
    nerves: tuple[str, ...]
    title: str
    asset: str
    variant: str
    scope: str
    nerve_role: str
    individual_materials: bool

    def export(self, surfaces, target):
        import bpy

        previous = bpy.context.scene
        scene = bpy.data.scenes.new(self.title)
        bpy.context.window.scene = scene
        materials = {}
        for name in self.names:
            native = surfaces[name]
            mesh = native.mesh
            obj = bpy.data.objects.new(name + ".001", mesh)
            scene.collection.objects.link(obj)
            obj.matrix_world = native.matrix_world
            obj["source_object"] = name
            nerve = name in self.nerves
            obj["role"] = self.nerve_role if nerve else "native skeletal context"
            label = (
                name + " — illustrative display"
                if self.individual_materials
                else ("Illustrative nerve" if nerve else "Illustrative bone")
            )
            if label not in materials:
                material = bpy.data.materials.new(label)
                material.use_nodes = True
                shader = material.node_tree.nodes.get("Principled BSDF")
                shader.inputs["Base Color"].default_value = (
                    (0.60, 0.28, 0.01, 1) if nerve else (0.22, 0.25, 0.28, 1)
                )
                shader.inputs["Roughness"].default_value = 0.8
                materials[label] = material
            mesh.materials.clear()
            mesh.materials.append(materials[label])
            for polygon in mesh.polygons:
                polygon.material_index = 0
        scene["assetId"] = self.asset
        scene["variantId"] = self.variant
        scene["sourceBlendSha256"] = SOURCE_SHA
        scene["license"] = "CC BY-SA 4.0"
        scene["attribution"] = (
            "Z-Anatomy — The libre 3D atlas of anatomy — CC BY-SA 4.0; "
            "BodyParts3D — The Database Center for Life Science — CC BY-SA 2.1 Japan (historical credit)"
        )
        scene["scope"] = self.scope
        try:
            result = bpy.ops.export_scene.gltf(
                filepath=str(target),
                export_format="GLB",
                export_animations=False,
                export_extras=True,
                use_active_scene=True,
            )
            if result != {"FINISHED"}:
                raise RuntimeError(f"Export failed for {target}")
        finally:
            bpy.context.window.scene = previous
            bpy.data.scenes.remove(scene)


WRIST = NerveStudy(
    tuple(NERVES + ["Humerus.r", "Radius.r", "Ulna.r"] + CARPALS + METACARPALS + PHALANGES),
    tuple(NERVES),
    "Right median nerve — skeletal localization",
    "peripheral_nerves_median_wrist_z",
    "native-skeletal-localization-r01-v1",
    (
        "Skeletal localization only. Native source pose and selected nerve groups; illustrative colors. "
        "Soft tissues, palmar cutaneous branch, recurrent/motor branching and complete skin territories omitted. "
        "Unresolved source nerve/flexor overlap screen excludes tendon-layer and carpal-tunnel teaching. "
        "No fused nerve continuity, clinical, physical-scale, motion or browser-runtime approval."
    ),
    "selected median nerve group",
    True,
)
HIP = NerveStudy(
    ("Sciatic nerve.r", "Hip bone.r", "Sacrum", "Femur.r"),
    ("Sciatic nerve.r",),
    "Right sciatic nerve — posterior hip locator",
    "peripheral_nerves_sciatic_hip_z",
    "native-skeletal-locator-r01-v1",
    (
        "Static posterior hip skeletal localization only. Source nerve extents and "
        "native pose retained; illustrative colors. Piriformis/ligaments and other "
        "soft tissues omitted after unresolved source nerve-piriformis overlap. "
        "No complete pelvis, sacral plexus, foramen, distal nerve route, clinical, "
        "physical-scale, motion or browser-runtime validation."
    ),
    "sciatic nerve source extent",
    False,
)


def build_single(study, filename, source, output):
    check_inputs(source, output)
    import bpy

    started = time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with new_export_directory(output) as stage:
        surfaces = load_native_surfaces(source, study.names)
        rows = []
        for name, native in surfaces.items():
            mesh = native.mesh
            mesh.calc_loop_triangles()
            row = dict(
                sourceObject=name,
                sourceType=native.source_type,
                vertices=len(mesh.vertices),
                triangles=len(mesh.loop_triangles),
                matrixWorld=[list(r) for r in native.matrix_world],
            )
            if study.individual_materials:
                row["sourceMaterials"] = [m.name if m else None for m in mesh.materials]
            rows.append(row)
        glb = stage / filename
        study.export(surfaces, glb)
        receipt = dict(
            sourceSha256=SOURCE_SHA,
            artifactSha256=hashlib.sha256(glb.read_bytes()).hexdigest(),
            artifactBytes=glb.stat().st_size,
            objects=rows,
            evaluatedTriangles=sum(r["triangles"] for r in rows),
            buildSeconds=round(time.monotonic() - started, 3),
            scope=study.scope,
        )
        (stage / "source-bindings.json").write_text(json.dumps(receipt, indent=2) + "\n")
        print(json.dumps({k: v for k, v in receipt.items() if k != "objects"}, indent=2))
