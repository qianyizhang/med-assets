"""Reconstruct the same late uterine wall with exact source-facet guards."""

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


def identity(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def mesh_identity(data):
    return identity(data) | {"triangles": unpack_from("<II", data)[1]}


def oriented_face_keys(points, faces):
    # Minimum cyclic rotation allows changed vertex indexing while preserving winding.
    keys = set()
    for corner_coordinates in points[faces].tolist():
        vertices = tuple(tuple(point) for point in corner_coordinates)
        keys.add(min(vertices, vertices[1:] + vertices[:1], vertices[2:] + vertices[:2]))
    return keys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("source_root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    frozen = json.loads(args.plan.read_bytes())
    assert identity(Path(__file__).read_bytes()) == frozen["rebuildScript"]
    for relative, expected in frozen["sourceFiles"].items():
        if identity((args.source_root / relative).read_bytes()) != expected:
            raise ValueError(f"Authored input changed: {relative}")
    model = Gestation("late")
    _, low, high, pitch = model.native_bounds("uterus")
    if pitch != frozen["pitchMm"] or [list(low), list(high)] != frozen["boundsRasMm"]:
        raise ValueError("Authored bounds or resolution changed")
    stock = mesh_bytes(*model.mesh("uterus"))
    if mesh_identity(stock) != frozen["stock"]:
        raise ValueError(f"Authored stock identity changed: {mesh_identity(stock)}")
    points, faces = decode_mesh(stock, "late maternal wall stock")
    guards = frozen["sourceFacetGuards"]
    guard_bytes = (args.plan.parent / guards["file"]).read_bytes()
    if identity(guard_bytes) != guards["identity"]:
        raise ValueError("Frozen source facets changed")
    locked = np.array([int(line) for line in guard_bytes.splitlines()], dtype=int)
    assert len(locked) == guards["count"] and np.array_equal(locked, np.unique(locked))
    assert locked.min() >= 0 and locked.max() < len(faces)
    immutable = np.zeros(len(faces), dtype=bool)
    immutable[locked] = True
    mesh = pymeshlab.MeshSet()
    scale = frozen["millimetresPerSceneUnit"]
    mesh.add_mesh(
        pymeshlab.Mesh(
            vertex_matrix=points.astype(float) * scale,
            face_matrix=faces.astype("int32"),
            f_scalar_array=immutable.astype(float),
        )
    )
    mesh.compute_selection_by_condition_per_face(condselect="fq < 0.5")
    if not np.array_equal(mesh.current_mesh().face_selection_array(), ~immutable):
        raise ValueError("Selected simplification would change protected stock support")
    mesh.meshing_decimation_quadric_edge_collapse(**frozen["selectedQuadricArguments"])
    candidate = mesh.current_mesh()
    payload = mesh_bytes(candidate.vertex_matrix() / scale, candidate.face_matrix())
    trial_points, trial_faces = decode_mesh(payload, "guarded late maternal wall")
    missing = oriented_face_keys(points, faces[locked]) - oriented_face_keys(
        trial_points, trial_faces
    )
    if missing:
        raise ValueError(
            f"{len(missing)} frozen oriented stock faces changed during selection-only simplification"
        )
    if len(trial_faces) != frozen["targetTriangles"]:
        raise ValueError(f"Expected exact target triangles, got {len(trial_faces)}")
    args.output.mkdir(parents=True)
    (args.output / "uterus.mesh").write_bytes(payload)
    print(
        json.dumps(
            {
                "stock": frozen["stock"],
                "candidate": mesh_identity(payload),
                "unchangedStockFaces": len(locked),
                "selectedTarget": frozen["selectedQuadricArguments"]["targetfacenum"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
