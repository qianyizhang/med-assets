"""Render matched clay and teaching sections from a verified packed replay."""

import argparse
import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

PACKAGE = Path(__file__).resolve().parent
CLAY = (0.66, 0.62, 0.56, 1)
SECTION_COLORS = {
    "right-ovary": (0.68, 0.38, 0.43, 1),
    "right-uterine-tube": (0.68, 0.51, 0.5, 1),
    "tubal-gestational-sac": (0.3, 0.62, 0.68, 1),
    "yolk-sac": (0.88, 0.65, 0.24, 1),
}


def crop_half(mesh, section):
    point, normal = section
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.bisect_plane(
        bm,
        geom=[*bm.verts, *bm.edges, *bm.faces],
        plane_co=point,
        plane_no=normal,
        dist=1e-5,
        clear_outer=True,
    )
    bm.to_mesh(mesh)
    bm.free()


def camera_setup(scene):
    scene.world = bpy.data.worlds.new("Witness background")
    scene.world.color = (0.035, 0.047, 0.059)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 840
    scene.render.resolution_y = 740
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "OBJECT"
    shading.background_type = "WORLD"
    shading.show_cavity = False
    shading.show_shadows = False
    shading.show_object_outline = False
    data = bpy.data.cameras.new("Orthographic witness")
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    data.type = "ORTHO"
    data.clip_start = 0.03
    data.clip_end = 350
    scene.camera = camera
    return camera


def render(scene, camera, mesh_object, output, parts, target, direction, up, span, cut=None):
    forward = Vector(direction).normalized()
    right = Vector(up).cross(forward).normalized()
    vertical = forward.cross(right)
    camera.location = Vector(target) + forward * 180
    camera.rotation_euler = Matrix((right, vertical, forward)).transposed().to_euler()
    camera.data.ortho_scale = span
    elements = []
    for name, points, faces in parts:
        obj = mesh_object(name, points.tolist(), faces.tolist())
        if cut is not None and name != "right-ovary":
            crop_half(obj.data, cut)
        obj.color = SECTION_COLORS.get(name, CLAY) if cut else CLAY
        for face in obj.data.polygons:
            face.use_smooth = True
        elements.append(obj)
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)
    for item in elements:
        mesh = item.data
        bpy.data.objects.remove(item, do_unlink=True)
        bpy.data.meshes.remove(mesh)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--meshes", type=Path, required=True, help="Verified packed replay directory"
    )
    parser.add_argument("--output", type=Path, required=True, help="Fresh witness directory")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.output.mkdir(parents=True)
    helpers = runpy.run_path(str(PACKAGE / "rebuild.py"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source = helpers["SOURCE"]
    if sha256(source.read_bytes()).hexdigest() != helpers["SOURCE_SHA"]:
        raise ValueError("Source atlas identity does not match")
    bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=True)
    imported = helpers["imported_geometry"]
    native = [("right-ovary", *imported(helpers["OVARY_NODE"]))]
    native.extend((node, *imported(node)) for node in helpers["TUBE_NODES"])
    record = single_asset(PACKAGE / "asset.record.json")
    meshes = {}
    for row in record["revisions"][0]["exports"]:
        name = row["id"]
        path = args.meshes / (name + ".mesh")
        if sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Witness input differs from the governed export: {name}")
        points, faces, _ = helpers["checked_mesh"](path, 2 if name.endswith("sac") else 1)[0]
        meshes[name] = name, points, faces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    camera = camera_setup(scene)
    report = json.loads((args.meshes / "geometry.json").read_text())
    anchor = np.array(report["authoredSacCentreRasMm"])
    under_review = list(meshes.values())
    matched = ([-2, 2, -2], (1, 0.12, 0.08), (0, 0, 1), 58)

    def draw(name, parts, view, cut=None):
        render(
            scene,
            camera,
            helpers["mesh_object"],
            args.output / (name + ".png"),
            parts,
            *view,
            cut=cut,
        )

    draw("native-clay-lateral", native, matched)
    draw("adapted-clay-lateral", under_review, matched)
    draw("adapted-clay-oblique", under_review, ([-2, 2, -2], (1, 0.65, 0.28), (0, 0, 1), 58))
    draw("adnexal-cutaway-lateral", under_review, matched, (anchor, (1, 0, 0)))
    draw(
        "sac-section-transverse",
        under_review,
        (anchor + [0, -4, 0], (0, 0, 1), (0, 1, 0), 34),
        (anchor + [0, 0, -0.25], (0, 0, 1)),
    )
    receipt = dict(
        meshes={row["id"]: row["sha256"] for row in record["revisions"][0]["exports"]},
        renders={
            path.name: sha256(path.read_bytes()).hexdigest()
            for path in sorted(args.output.glob("*.png"))
        },
        matchedClay=dict(
            targetMm=matched[0], viewDirection=matched[1], horizontalSpanMm=matched[-1]
        ),
        sections="Open right-lateral and transverse cuts through the packed tube, gestational shell and yolk sac. The ovary retains its full exterior.",
    )
    (args.output / "renders.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
