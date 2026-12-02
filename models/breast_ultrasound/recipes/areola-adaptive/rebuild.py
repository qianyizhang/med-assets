"""Rebuild both reviewed areola exports from pinned HRA triangles and saved contact fields."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from adaptive import refine
from breast_anatomy import BreastAnatomy, concatenate, load_reference, mammary_reference, mesh_for
from breast_compression import refine_contact_skin
from breast_layers import survey_supine_profile
from delivery import decode_mesh
from med_assets.artifacts import repo_file, verify_bytes, verify_payload
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def retained_inputs(spec):
    claim = spec["archive"]
    path = verify_payload(repo_file(ROOT, claim["path"]), claim)
    with ZipFile(path) as archive:
        poses = json.loads(verify_bytes(archive.read("poses.json"), spec["poses"]))
        poses = poses["poses"] if isinstance(poses, dict) else poses
        stock = spec["stock"]
        verify_bytes(archive.read(f"geometry/{stock['sha256']}.mesh"), stock)
        torso = spec.get("torso")
        if torso is not None:
            torso = decode_mesh(verify_bytes(archive.read(torso["path"]), torso), torso["path"])
    if len(poses) != 49:
        raise ValueError("The source acquisition must contain 49 authored poses")
    return poses, torso


def rebuild(work, inputs):
    for path, claim in inputs["sources"].items():
        verify_payload(repo_file(ROOT, path), claim)
    donor = inputs["donor"]
    verify_payload(repo_file(ROOT, donor["path"]), donor)
    names = tuple(inputs["nodes"])
    reference = mammary_reference(required_nodes=names)
    document, binary = load_reference(ROOT, reference, names)
    native = concatenate([mesh_for(document, binary, name) for name in names])
    results = {}
    for route, spec in inputs["routes"].items():
        poses, torso = retained_inputs(spec)
        if spec["placement"] == "supine":
            anatomy = BreastAnatomy({"areola": native, "torso": torso}, {}, None)
            points, faces = survey_supine_profile(anatomy).meshes["areola"]
        elif spec["placement"] == "native":
            points, faces = native
        else:
            raise ValueError(f"Unknown approved placement for {route}")
        contacts = np.asarray([pose["contact"] for pose in poses])
        center = contacts.mean(0)
        radius = np.linalg.norm(contacts - center, axis=1).max() + 29
        stock = mesh_bytes(*refine_contact_skin(points, faces, center, radius=radius))
        if identity(stock) != spec["stock"]:
            raise ValueError(
                f"The native donor, archived poses and fit no longer reproduce stock for {route}"
            )
        vertices, triangles, selected = refine(
            points, faces, poses, center, radius, spec["pressuresMm"], inputs["edgeToleranceMm"]
        )
        raw = mesh_bytes(vertices, triangles)
        output = {**identity(raw), "triangles": len(triangles), "selectedEdges": selected}
        if output != spec["candidate"]:
            raise ValueError(f"The accepted packed mesh failed exact replay for {route}: {output}")
        parent = work / spec["revision"]
        parent.mkdir()
        (parent / "areola.mesh").write_bytes(raw)
        results[route] = {"stock": identity(stock), "replayed": output}
    (work / "rebuild.json").write_text(json.dumps(results, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="Fresh directory for both exports")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir()
    rebuild(work, json.loads((HERE / "inputs.json").read_bytes()))


if __name__ == "__main__":
    main()
