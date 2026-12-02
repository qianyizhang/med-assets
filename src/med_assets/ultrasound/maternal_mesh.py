"""Replay a reviewed maternal display mesh from authored stock and its recipe ledger."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

from ..artifacts import repo_file, unique_keys, verify_bytes


def _mesh_identity(payload):
    return {"bytes": len(payload), "sha256": sha256(payload).hexdigest(),
            "triangles": unpack_from("<II", payload)[1]}


def _reduce(stock, scale, settings, decode_mesh, encode_mesh):
    import pymeshlab

    points, faces = decode_mesh(stock, "authored maternal stock")
    mesh = pymeshlab.MeshSet()
    mesh.add_mesh(pymeshlab.Mesh(
        vertex_matrix=points.astype(float) * scale, face_matrix=faces.astype("int32"),
    ))
    mesh.meshing_decimation_quadric_edge_collapse(
        targetfacenum=settings["targetTriangles"],
        qualitythr=settings["qualityThreshold"],
        preservenormal=True,
        preservetopology=True,
        autoclean=True,
    )
    result = mesh.current_mesh()
    return encode_mesh(result.vertex_matrix() / scale, result.face_matrix())


def run(repo, ledger_path, output, *, fields, mesh_for, decode_mesh, encode_mesh):
    if output.exists() or output.is_symlink():
        raise ValueError(f"Output directory already exists: {output}")
    ledger = json.loads(ledger_path.read_bytes(), object_pairs_hook=unique_keys)
    for relative, expected in ledger["sources"].items():
        verify_bytes(repo_file(repo, relative).read_bytes(), {"path": relative, **expected})
    role = ledger["role"]
    _, low, high, pitch = fields[role]
    expected = ledger["stock"]
    if pitch != expected["pitchMm"] or [list(low), list(high)] != expected["boundsRasMm"]:
        raise ValueError(f"Authored extraction frame changed: {role}")
    original = encode_mesh(*mesh_for(role))
    if _mesh_identity(original) != expected["identity"]:
        raise ValueError(f"Authored stock bytes changed: {role}")
    payload = _reduce(original, ledger["millimetresPerSceneUnit"],
                      ledger["reduction"], decode_mesh, encode_mesh)
    actual = _mesh_identity(payload)
    if actual != ledger["display"]["identity"]:
        raise ValueError(f"Display bytes differ for {role}: {actual}")
    export = Path(ledger["display"]["path"]).name
    output.mkdir(parents=True)
    (output / export).write_bytes(payload)
    print(export, actual)


def main(repo, ledger_path, *, fields, mesh_for, decode_mesh, encode_mesh):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh output directory")
    args = parser.parse_args()
    run(repo, ledger_path, args.output, fields=fields, mesh_for=mesh_for,
        decode_mesh=decode_mesh, encode_mesh=encode_mesh)
