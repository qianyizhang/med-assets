"""Rebuild the modeled mid-trimester thalami with protected medial contours."""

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

HERE = Path(__file__).resolve().parent


def identity(body):
    return {"sha256": sha256(body).hexdigest(), "bytes": len(body)}


def mesh_identity(body):
    return identity(body) | {"triangles": unpack_from("<II", body)[1]}


def oriented_faces(points, faces):
    result = set()
    for coordinates in points[faces].tolist():
        tri = tuple(map(tuple, coordinates))
        result.add(min(tri, tri[1:] + tri[:1], tri[2:] + tri[:2]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path, help="Repository with the pinned authored fields")
    parser.add_argument("output", type=Path, help="Fresh export directory")
    args = parser.parse_args()
    plan = json.loads((HERE / "inputs.json").read_bytes())
    for relative, expected in plan["sources"].items():
        payload = (args.source_root / relative).read_bytes()
        if identity(payload) != expected:
            raise ValueError(f"Authored input changed: {relative}")
    stock = mesh_bytes(*Gestation("mid").mesh("thalami"))
    if mesh_identity(stock) != plan["stock"]:
        raise ValueError("Authored stock thalami do not match")
    points, faces = decode_mesh(stock, "authored thalami")
    guards = plan["protectedFaces"]
    guard_bytes = (HERE / guards["path"]).read_bytes()
    if identity(guard_bytes) != guards["identity"]:
        raise ValueError("Protected face identity changed")
    indices = np.array([int(line) for line in guard_bytes.splitlines()], dtype=int)
    if len(indices) != guards["count"] or not np.array_equal(indices, np.unique(indices)):
        raise ValueError("Protected face indices must be unique and sorted")
    protected = np.zeros(len(faces), dtype=bool)
    protected[indices] = True
    scale = plan["sceneUnitMm"]
    mesh = pymeshlab.MeshSet()
    mesh.add_mesh(
        pymeshlab.Mesh(
            vertex_matrix=points.astype(float) * scale,
            face_matrix=faces.astype(np.int32),
            f_scalar_array=protected.astype(float),
        )
    )
    mesh.compute_selection_by_condition_per_face(condselect="fq < 0.5")
    if not np.array_equal(mesh.current_mesh().face_selection_array(), ~protected):
        raise ValueError("Decimation selection differs from the protected face contract")
    mesh.meshing_decimation_quadric_edge_collapse(**plan["quadricArguments"])
    reduced = mesh.current_mesh()
    body = mesh_bytes(reduced.vertex_matrix() / scale, reduced.face_matrix())
    trial_points, trial_faces = decode_mesh(body, "guarded thalami")
    if len(trial_faces) != plan["targetTriangles"]:
        raise ValueError(f"Expected {plan['targetTriangles']} triangles, got {len(trial_faces)}")
    missing = oriented_faces(points, faces[indices]) - oriented_faces(trial_points, trial_faces)
    if missing:
        raise ValueError(f"Decimation changed {len(missing)} protected oriented source faces")
    observed = mesh_identity(body)
    if "candidate" in plan and observed != plan["candidate"]:
        raise ValueError(f"Exact candidate identity differs: {observed}")
    args.output.mkdir(parents=True)
    (args.output / "thalami.mesh").write_bytes(body)
    print(
        json.dumps(
            {"stock": plan["stock"], "candidate": observed, "protectedFaces": len(indices)},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
