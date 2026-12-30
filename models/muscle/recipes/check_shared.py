"""Check the native Blender corners shared by four regional studies and the atlas."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
from z_anatomy import load_native_surfaces, pinned_member_hash  # noqa: E402

from med_assets.artifacts import repo_file, verify_bytes  # noqa: E402
from med_assets.glb import accessor_view, decode_single_buffer  # noqa: E402

RECIPE = "models/muscle/recipes/teaching-economy-r02.json"


def corners(doc, binary, node):
    """These pinned atlas meshes are already in native glTF world coordinates."""
    if any(k in node for k in ("matrix", "translation", "rotation", "scale", "skin")):
        raise ValueError("Expected the atlas's baked placement")
    (primitive,) = doc["meshes"][node["mesh"]]["primitives"]

    def read(i):
        accessor, view, data = accessor_view(doc, binary, i)
        assert "byteStride" not in view and "sparse" not in accessor
        width = {"VEC3": 3, "SCALAR": 1}[accessor["type"]]
        dtype = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[accessor["componentType"]]
        return np.frombuffer(data, dtype, width * accessor["count"], accessor.get("byteOffset", 0))

    return read(primitive["attributes"]["POSITION"]).reshape(-1, 3)[read(primitive["indices"])]


def verify(source):
    if bpy.app.version[:3] != (4, 3, 2):
        raise ValueError("Use Blender 4.3.2")
    plan = json.loads((ROOT / "reviews/asset-similarity/sources.json").read_bytes())
    groups = [g["projection"] for g in plan if g.get("projection", {}).get("master") == RECIPE]
    names = [part for g in groups for part in g["parts"]]
    assert len(names) == len(set(names)) == 28
    atlas = json.loads((ROOT / RECIPE).read_bytes())["output"]
    doc, data = decode_single_buffer(
        verify_bytes(repo_file(ROOT, atlas["path"]).read_bytes(), atlas)
    )
    nodes = {n["extras"]["source_object_name"]: n for n in doc["nodes"] if "mesh" in n}
    eyes = json.loads(
        (
            ROOT / "sources/datasets/z-anatomy/eye-exterior-courses/source-inventory.json"
        ).read_bytes()
    )
    eye_records = {row["name"]: row for row in eyes["objects"]}
    assert eyes["source"]["sha256"] == pinned_member_hash()
    assert len(set(eye_records).intersection(names)) == 14
    bpy.ops.wm.read_factory_settings(use_empty=True)
    native = load_native_surfaces(source, names)
    for group in groups:
        count = 0
        for name in group["parts"]:
            src = native[name]
            mesh = src.mesh
            mesh.calc_loop_triangles()
            points = np.asarray([tuple(src.matrix_world @ v.co) for v in mesh.vertices], "<f4")
            faces = np.asarray([tuple(f.vertices) for f in mesh.loop_triangles], "<u4")
            if name in eye_records:
                digest = hashlib.sha256(points.tobytes() + faces.tobytes()).hexdigest()
                assert digest == eye_records[name]["worldGeometrySha256"], name
            if name == "Medial head of gastrocnemius.r":
                # Same first-winding rule as the calf selection in the right-leg recipe.
                _, indices = np.unique(np.sort(faces, axis=1), axis=0, return_index=True)
                assert len(indices) == len(faces) - 2
                faces = faces[np.sort(indices)]
            world = points[:, [0, 2, 1]] * [1, 1, -1]
            actual = corners(doc, data, nodes[name])
            if not np.array_equal(world[faces.ravel()], actual):
                raise ValueError(f"Different ordered native triangle corners: {name}")
            count += len(faces)
        print(
            f"PASS {group['name']}: {len(group['parts'])} source parts, {count} exact oriented triangles"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    verify(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]).source.resolve())
