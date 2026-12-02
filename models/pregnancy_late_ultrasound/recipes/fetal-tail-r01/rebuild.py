"""Replay a fetal tail display variant from its exact authored sweep inputs."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

import numpy as np
from delivery import decode_mesh
from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes

from models.pregnancy_mid_ultrasound.rebuild import reduce

HERE = Path(__file__).resolve().parent


def identity(data):
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def mesh_identity(data):
    vertices, triangles = unpack_from("<II", data)
    return identity(data) | {"vertices": vertices, "triangles": triangles}


def clean_bladder_indices(vertices, faces, expected):
    # The exact native extraction contains coincident positions. Removing the
    # resulting repeated-index faces preserves every nonzero-area triangle.
    unique, inverse = np.unique(vertices, axis=0, return_inverse=True)
    indexed = inverse[faces]
    collapsed = (np.diff(np.sort(indexed, axis=1), axis=1) == 0).any(axis=1)
    observed = [len(vertices) - len(unique), int(collapsed.sum())]
    if observed != expected:
        raise ValueError(f"Unexpected coincident bladder geometry: {observed}")
    return unique, indexed[~collapsed]


def replay(repo, plan, output):
    for path, expected in plan["sources"].items():
        if identity((repo / path).read_bytes()) != expected:
            raise ValueError(f"Source identity changed: {path}")
    model = Gestation(plan["stage"])
    bodies = {}
    for row in plan["exports"]:
        slot = row["slot"]
        _, low, high, pitch = model.native_bounds(slot)
        bounds = [list(map(float, low)), list(map(float, high))]
        if {"boundsMm": bounds, "pitchMm": pitch} != row["sampling"]:
            raise ValueError(f"Authored sampling changed: {slot}")
        raw = mesh_bytes(*model.mesh(slot))
        if mesh_identity(raw) != row["stock"]:
            raise ValueError(f"Authored packed stock differs: {slot}")
        vertices, faces = decode_mesh(raw, slot)
        if "cleanup" in row:
            vertices, faces = clean_bladder_indices(vertices, faces, row["cleanup"])
        vertices, faces = reduce(
            model,
            slot,
            vertices.astype(float) * plan["mmPerUnit"],
            faces,
            row["targetTriangles"],
            0,
            0.3,
        )
        payload = mesh_bytes(vertices / plan["mmPerUnit"], faces)
        measured = mesh_identity(payload)
        if "candidate" in row and measured != row["candidate"]:
            raise ValueError(f"Candidate packed identity differs: {slot}")
        bodies[Path(row["path"]).name] = payload
        print(f"{slot}: {measured}", flush=True)
    output.mkdir(parents=True)
    for name, payload in bodies.items():
        (output / name).write_bytes(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh output directory")
    args = parser.parse_args()
    replay(HERE.parents[3], json.loads((HERE / "inputs.json").read_bytes()), args.output)


if __name__ == "__main__":
    main()
