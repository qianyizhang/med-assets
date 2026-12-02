"""Replay the selected stock-preserving feet reduction for the mid-limb sweep."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

import numpy as np
import pymeshlab
from delivery import decode_mesh
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes


def identity(body):
    return {"sha256": sha256(body).hexdigest(), "bytes": len(body)}


def mesh_identity(body):
    vertices, triangles = unpack_from("<II", body)
    return identity(body) | {"vertices": vertices, "triangles": triangles}


def directed_keys(points, faces):
    """Keep exact oriented triangles independent of their storage order."""
    result = set()
    for triangle in points[faces].tolist():
        vertices = tuple(map(tuple, triangle))
        first = min(range(3), key=vertices.__getitem__)
        result.add(vertices[first:] + vertices[:first])
    return result


def replay(repo, plan_file, output):
    plan = json.loads(plan_file.read_bytes())
    for name, expected in plan["sources"].items():
        if identity((repo / name).read_bytes()) != expected:
            raise ValueError(f"Authored source changed: {name}")
    model = Gestation(plan["stage"])
    slot = plan["slot"]
    _, low, high, pitch = model.native_bounds(slot)
    if {"boundsMm": [list(map(float, low)), list(map(float, high))], "pitchMm": pitch} != plan[
        "sampling"
    ]:
        raise ValueError("Authored feet sampling changed")
    stock = mesh_bytes(*model.mesh(slot))
    if mesh_identity(stock) != plan["stock"]:
        raise ValueError("Authored feet export differs from exact stock")
    native, faces = decode_mesh(stock, slot)
    guard = plan["guardFaces"]
    data = (plan_file.parent / guard["name"]).read_bytes()
    if identity(data) != {key: guard[key] for key in ("bytes", "sha256")}:
        raise ValueError("Protected contour guard changed")
    locked = np.array([int(index) for index in data.splitlines()])
    if len(locked) != guard["count"] or not np.array_equal(locked, np.unique(locked)):
        raise ValueError("Invalid protected contour face list")
    immutable = np.zeros(len(faces), dtype=bool)
    immutable[locked] = True
    scale = plan["mmPerUnit"]
    mesh = pymeshlab.MeshSet()
    mesh.add_mesh(
        pymeshlab.Mesh(
            vertex_matrix=native.astype(float) * scale,
            face_matrix=faces.astype(np.int32),
            f_scalar_array=immutable.astype(float),
        )
    )
    mesh.compute_selection_by_condition_per_face(condselect="fq < 0.5")
    if not np.array_equal(mesh.current_mesh().face_selection_array(), ~immutable):
        raise ValueError("Selected reduction would include protected faces")
    mesh.meshing_decimation_quadric_edge_collapse(**plan["quadric"])
    reduced = mesh.current_mesh()
    body = mesh_bytes(reduced.vertex_matrix() / scale, reduced.face_matrix())
    candidate, indices = decode_mesh(body, slot)
    keys = directed_keys(native, faces[locked])
    missing = len(keys - directed_keys(candidate, indices))
    receipt = {
        "stock": mesh_identity(stock),
        "candidate": mesh_identity(body),
        "guard": guard,
        "unchangedStockFaces": int(guard["count"] - missing),
        "expectedTarget": plan["targetTriangles"],
        "matchesFrozenIdentity": "candidate" not in plan
        or mesh_identity(body) == plan["candidate"],
    }
    if not receipt["matchesFrozenIdentity"]:
        raise ValueError("Protected feet candidate differs from pinned identity")
    output.mkdir(parents=True)
    (output / "feet.mesh").write_bytes(body)
    (output / "construction.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt), flush=True)


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--repo", type=Path, default=here.parents[3])
    args = parser.parse_args()
    replay(args.repo, here / "plan.json", args.output)


if __name__ == "__main__":
    main()
