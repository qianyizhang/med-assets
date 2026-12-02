"""Build a native maternal display mesh from its exact authored stock."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

import pymeshlab
from build_early_pregnancy import FIELDS, mesh_for
from delivery import decode_mesh
from prepare_scenes import mesh_bytes


def identity(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def mesh_identity(data):
    return identity(data) | {"triangles": unpack_from("<II", data)[1]}


def reduce(stock, scale, target, quality):
    points, faces = decode_mesh(stock, "authored maternal stock")
    mesh = pymeshlab.MeshSet()
    mesh.add_mesh(
        pymeshlab.Mesh(
            vertex_matrix=points.astype(float) * scale, face_matrix=faces.astype("int32")
        )
    )
    mesh.meshing_decimation_quadric_edge_collapse(
        targetfacenum=target,
        qualitythr=quality,
        preservenormal=True,
        preservetopology=True,
        autoclean=True,
    )
    candidate = mesh.current_mesh()
    return mesh_bytes(candidate.vertex_matrix() / scale, candidate.face_matrix())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh output directory")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    root = here.parents[3]
    ledger = json.loads((here / "inputs.json").read_bytes())
    for relative, expected in ledger["sources"].items():
        if identity((root / relative).read_bytes()) != expected:
            raise ValueError(f"Source identity changed: {relative}")
    role = ledger["role"]
    _, low, high, pitch = FIELDS[role]
    original = mesh_bytes(*mesh_for(role))
    expected = ledger["stock"]
    if pitch != expected["pitchMm"] or [list(low), list(high)] != expected["boundsRasMm"]:
        raise ValueError(f"Authored extraction frame changed: {role}")
    if mesh_identity(original) != expected["identity"]:
        raise ValueError(f"Authored stock bytes changed: {role}")
    reduction = ledger["reduction"]
    payload = reduce(
        original,
        ledger["millimetresPerSceneUnit"],
        reduction["targetTriangles"],
        reduction["qualityThreshold"],
    )
    actual = mesh_identity(payload)
    if actual != ledger["display"]["identity"]:
        raise ValueError(f"Display bytes differ for {role}: {actual}")
    args.output.mkdir(parents=True)
    export = Path(ledger["display"]["path"]).name
    (args.output / export).write_bytes(payload)
    print(export, actual)


if __name__ == "__main__":
    main()
