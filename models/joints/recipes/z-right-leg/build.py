"""Build the knee, posterior hip and Achilles selections of the same right leg."""

import bpy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
import z_limb
from z_limb import BONE, CAPSULE, FAT, LABRUM, LIGAMENT, Study
from z_nerve import HIP


CALF = (
    "Calcaneal tendon.r",
    "Soleus muscle.r",
    "Medial head of gastrocnemius.r",
    "Lateral head of gastrocnemius.r",
    "Calcaneus.r",
    "Tibia.r",
    "Fibula.r",
    "Talus.r",
)


def calf(surfaces, target):
    # Preserve the diagnostic edition's local triangulation before baking placement.
    for name in CALF:
        native = surfaces[name]
        source = native.mesh
        source.calc_loop_triangles()
        mesh = bpy.data.meshes.new(name + " diagnostic")
        faces = {}
        for triangle in source.loop_triangles:
            face = tuple(triangle.vertices)
            key = tuple(sorted(face))
            # Two pairs of opposed source faces share the same vertices.
            # Keep the first winding deterministically before GLB transport.
            faces.setdefault(key, face)
        mesh.from_pydata(
            [tuple(native.matrix_world @ v.co) for v in source.vertices], [], list(faces.values())
        )
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj["source_object_name"] = name
        obj["source_frame"] = "Z-Anatomy native evaluated world"
        obj["study_scope"] = "right Achilles contextual study; no validated attachment"
        role = (
            "tendon"
            if "tendon" in name
            else "muscle"
            if "muscle" in name or "gastrocnemius" in name
            else "bone"
        )
        obj["role"] = role
        color = {
            "tendon": (0.85, 0.65, 0.2),
            "muscle": (0.5, 0.14, 0.12),
            "bone": (0.55, 0.59, 0.62),
        }
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*color[role], 1)
        mesh.materials.append(material)
        for polygon in mesh.polygons:
            polygon.use_smooth = True
        obj.select_set(True)
    if bpy.ops.export_scene.gltf(
        filepath=str(target), export_format="GLB", use_selection=True, export_extras=True
    ) != {"FINISHED"}:
        raise RuntimeError("Calf export failed")


STUDIES = (
    Study(
        "knee_z_native.glb",
        "Right knee",
        (
            ("Anterior cruciate ligament.r", LIGAMENT),
            ("Anterior meniscotibial ligament (Lateral meniscus).r", LIGAMENT),
            ("Anterior meniscotibial ligament (Medial meniscus).r", LIGAMENT),
            ("Arcuate popliteal ligament.r", LIGAMENT),
            ("Articular capsule of knee joint.r", CAPSULE),
            ("Deep part of tibial collateral ligament.r", LIGAMENT),
            ("Fibular collateral ligament.r", LIGAMENT),
            ("Infrapatellar fat pad.r", FAT),
            ("Lateral meniscus.r", LABRUM),
            ("Medial meniscus.r", LABRUM),
            ("Meniscopatellar ligament.r", LIGAMENT),
            ("Oblique popliteal ligament.r", LIGAMENT),
            ("Popliteofibular ligament.r", LIGAMENT),
            ("Posterior cruciate ligament.r", LIGAMENT),
            ("Posterior meniscotibial ligament (Lateral meniscus).r", LIGAMENT),
            ("Posterior meniscotibial ligament (Medial meniscus).r", LIGAMENT),
            ("Superficial part of tibial collateral ligament.r", LIGAMENT),
            ("Transverse ligament of knee.r", LIGAMENT),
            ("Femur.r", BONE),
            ("Tibia.r", BONE),
            ("Fibula.r", BONE),
            ("Patella.r", BONE),
        ),
        "knee",
    ),
    z_limb.Selection("achilles-right-context.glb", CALF, calf),
    z_limb.Selection("right-sciatic-hip.glb", HIP.names, HIP.export),
)


if __name__ == "__main__":
    z_limb.main(STUDIES)
