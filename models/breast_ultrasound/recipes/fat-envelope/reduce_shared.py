"""Replay original survey contraction decisions outside the protected focused cut."""

import json
from hashlib import sha256
from pathlib import Path
import runpy
import struct
import sys
from types import SimpleNamespace

import bmesh
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
REDUCER = ROOT / "models/skin/recipes/navigation-trial/build.py"
METHOD = runpy.run_path(str(REDUCER))
PINS = json.loads(Path(__file__).with_name("inputs.json").read_bytes())


def reference_mapping(points, faces, locked):
    mapping = []
    original = METHOD["simplify"]

    def record(mesh, *, targetmap):
        tag = mesh.verts.layers.int["source_index"]
        mapping.append([(remove[tag], keep[tag]) for remove, keep in targetmap.items()])
        return bmesh.ops.weld_verts(mesh, targetmap=targetmap)

    globals_ = original.__globals__
    original_bmesh = globals_["bmesh"]
    globals_["PASSES"] = PINS["passes"]
    # Intercept only the reducer's weld call. The mesh objects and every
    # selection decision still come from the pinned original algorithm.
    globals_["bmesh"] = SimpleNamespace(new=bmesh.new, ops=SimpleNamespace(weld_verts=record))
    try:
        result, _ = original(points, faces, locked)
    finally:
        globals_["bmesh"] = original_bmesh
    return mapping, result


def replay(points, faces, locks, passes):
    mesh = bmesh.new()
    tag = mesh.verts.layers.int.new("source_index")
    vertices = {}
    for index, point in enumerate(points):
        vertex = mesh.verts.new(Vector(point))
        vertex[tag] = index
        vertices[index] = vertex
    for face in faces:
        mesh.faces.new([vertices[i] for i in face])
    accepted = []
    for baseline in passes:
        mesh.normal_update()
        mapping = {}
        occupied = set()
        for removed, kept in baseline:
            if locks[removed] or locks[kept]:
                continue
            remove, keep = vertices.get(removed), vertices.get(kept)
            if remove is None or keep is None or remove in occupied or keep in occupied:
                continue
            edge = mesh.edges.get((remove, keep))
            if edge is None or not edge.is_manifold:
                continue
            adjacent = {vertex for face in edge.link_faces for vertex in face.verts
                        if vertex not in (remove, keep)}
            remove_neighbors = METHOD["neighbors"](remove)
            keep_neighbors = METHOD["neighbors"](keep)
            if len(adjacent) != 2 or remove_neighbors & keep_neighbors != adjacent:
                continue
            if not METHOD["preserves_faces"](keep, remove, METHOD["MIN_FACE_COSINE"]):
                continue
            mapping[remove] = keep
            occupied.update(remove_neighbors | keep_neighbors | {remove, keep})
        accepted.append(len(mapping))
        for remove in mapping:
            del vertices[remove[tag]]
        bmesh.ops.weld_verts(mesh, targetmap=mapping)
    triangles = np.array([[vertex[tag] for vertex in face.verts] for face in mesh.faces])
    mesh.free()
    assert len(triangles) == len(faces) - 2 * sum(accepted)
    return METHOD["oriented"](triangles), accepted


def packed(points, selected):
    used, relabel = np.unique(selected, return_inverse=True)
    return (struct.pack("<2I", len(used), len(selected))
            + points[used].astype("<f4").tobytes() + relabel.astype("<u4").tobytes())


def identity(raw, faces):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "triangles": len(faces)}


def reduce_shared(work):
    with np.load(work / "breast-protected.npz", allow_pickle=False) as data:
        survey, faces, survey_locks = (data[key] for key in ("points", "faces", "locked"))
    metric = survey.astype(float) * .0015
    decisions, control = reference_mapping(metric, faces, survey_locks)
    if identity(packed(survey, control), control) != PINS["routes"]["breast"]["candidate"]:
        raise ValueError("Original survey contraction did not reproduce the issued mesh")
    confirmation, applied = replay(metric, faces, survey_locks, decisions)
    if (not np.array_equal(confirmation, control) or sum(applied) != sum(map(len, decisions))):
        raise ValueError("Replaying the original survey decisions changed its geometry")

    with np.load(work / "native-protected.npz", allow_pickle=False) as data:
        native, locks, protected = (data[key] for key in ("points", "locked", "protected"))
    selected, applied = replay(metric, faces, locks, decisions)
    original = METHOD["oriented"](faces[protected])
    if not set(map(tuple, original)).issubset(set(map(tuple, selected))):
        raise ValueError("Contraction changed a protected section or outline")
    raw = packed(native, selected)
    measured = identity(raw, selected)
    expected = json.loads(Path(__file__).with_name("shared-inputs.json").read_bytes())
    if measured != expected["candidate"]:
        raise ValueError(f"Shared breast-fat envelope changed: {measured}")
    (work / "breast-fat.mesh").write_bytes(raw)
    receipt = measured | {
        "sourceFaces": len(faces), "protectedFaces": int(protected.sum()),
        "originalSurveyDecisions": list(map(len, decisions)), "appliedDecisions": applied,
    }
    (work / "shared-reduction.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    reduce_shared(Path(sys.argv[sys.argv.index("--") + 1]))
