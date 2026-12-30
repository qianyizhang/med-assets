"""Check source propagation, scoped float tolerances and staged failure paths."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import bpy
import numpy as np
import z_limb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

EDIT_METRES = 0.0001


def streams(data):
    from med_assets.glb import decode_single_buffer

    doc, binary = decode_single_buffer(data)

    def read(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        assert "byteStride" not in v and "sparse" not in a
        dtype = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
        width = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[a["type"]]
        return np.frombuffer(
            binary, dtype, a["count"] * width, v.get("byteOffset", 0) + a.get("byteOffset", 0)
        ).reshape((-1, width))

    arrays = []
    for mesh in doc["meshes"]:
        for part in mesh["primitives"]:
            indices = read(part["indices"]).ravel()
            for name, index in sorted(part["attributes"].items()):
                arrays.append((mesh["name"], name, read(index)[indices]))
    return doc, arrays


def check_delivery(path, candidate):
    """Preserve all assessed bytes. Cross-platform knee and wrist replays allow float drift."""
    baseline = path.read_bytes()
    if baseline == candidate:
        return "exact bytes"
    if path.name not in {"knee_z_native.glb", "right-median-wrist.glb"}:
        raise AssertionError(f"Changed delivery: {path}")
    original, expected = streams(baseline)
    actual, found = streams(candidate)
    for key in ("nodes", "scenes", "scene", "meshes", "materials", "animations", "extensionsUsed"):
        assert original.get(key) == actual.get(key), (path, key)
    assert len(original["accessors"]) == len(actual["accessors"])
    for a, b in zip(original["accessors"], actual["accessors"], strict=True):
        assert (a["type"], a["componentType"], a["count"]) == (
            b["type"],
            b["componentType"],
            b["count"],
        )
    max_error = {}
    for (mesh, name, a), (other, attr, b) in zip(expected, found, strict=True):
        assert (mesh, name, a.shape) == (other, attr, b.shape)
        # Compare every oriented corner. A changed winding or diagonal must fail.
        error = float(np.max(np.linalg.norm(a - b, axis=1)))
        assert error <= {"POSITION": 1e-7, "NORMAL": 3e-4}.get(name, 0), (mesh, name, error)
        max_error[name] = max(error, max_error.get(name, 0))
    return f"maximum corner differences {max_error}"


def clean_import(path, expected):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=str(path))
    if result != {"FINISHED"}:
        raise ValueError(f"GLB import did not finish: {path}")
    bpy.context.view_layer.update()
    meshes = {}
    for obj in bpy.context.scene.objects:
        assert obj.type == "MESH", obj.name
        name = obj.get("source_object") or obj.get("source_object_name") or obj.name
        mesh = obj.data
        mesh.calc_loop_triangles()
        meshes[name] = (
            tuple(obj.matrix_world @ vertex.co for vertex in mesh.vertices),
            tuple(tuple(face.vertices) for face in mesh.loop_triangles),
            tuple(tuple(normal.vector) for normal in mesh.corner_normals),
        )
    assert meshes.keys() == expected, path
    return meshes


def verify(studies, active, bones, source):
    with TemporaryDirectory(prefix="limb-verification-") as scratch:
        run(studies, active, bones, source.resolve(), Path(scratch))


def run(studies, active, bones, source, work):
    def build(source, output, **kwargs):
        z_limb.build(studies, source, output, **kwargs)

    def edit_bones(objects):
        for name in bones:
            obj = objects[name]
            obj.data.vertices[obj.data.polygons[0].vertices[0]].co.x += EDIT_METRES
            obj.data.update()

    rejected = work / "rejected"
    wrong_source = work / "wrong.blend"
    wrong_source.write_bytes(b"Not the pinned atlas")
    try:
        build(wrong_source, rejected)
    except ValueError as error:
        assert "hash mismatch" in str(error).lower(), error
    else:
        raise AssertionError("Wrong source was accepted")
    assert not rejected.exists()

    reference = work / "reference"
    export_study = z_limb.export_study

    def fail_second(study, *args):
        if study is studies[1]:
            raise RuntimeError("Injected export failure")
        export_study(study, *args)

    with patch.object(z_limb, "export_study", side_effect=fail_second):
        try:
            build(source, reference)
        except RuntimeError as error:
            assert str(error) == "Injected export failure", error
        else:
            raise AssertionError("Failed export was accepted")
    assert not reference.exists() and not list(work.glob(".atlas-export-*"))

    build(source, reference)
    try:
        build(source, reference)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Existing output directory was overwritten")

    edited = work / "edited"
    build(source, edited, edit=edit_bones)
    for study, relative in zip(studies, active, strict=True):
        path = ROOT / relative
        export = reference / study.filename
        agreement = check_delivery(path, export.read_bytes())
        expected = set(study.names)
        before = clean_import(export, expected)
        after = clean_import(edited / study.filename, expected)
        for name, original in before.items():
            changed = after[name]
            if name not in bones:
                assert original == changed, (relative, name)
                continue
            before_vertices, before_faces, _ = original
            after_vertices, after_faces, _ = changed
            assert before_faces == after_faces, relative
            movement = [
                b - a for a, b in zip(before_vertices, after_vertices, strict=True) if a != b
            ]
            assert len(movement) == 1, (relative, name, len(movement))
            (displacement,) = movement
            assert abs(displacement.x - EDIT_METRES) < 5e-7, relative
            assert abs(displacement.y) + abs(displacement.z) < 5e-7, relative
        print(
            f"PASS: {relative}, {len(before)} meshes, edited {sorted(expected & bones)}, {agreement}"
        )
