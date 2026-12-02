"""Reproduce both reviewed breast fat envelopes from the exact native donor and saved studies."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from breast_anatomy import BreastAnatomy, concatenate, load_reference, mammary_reference, mesh_for
from breast_layers import survey_supine_profile
from delivery import decode_mesh
from med_assets.artifacts import repo_file, verify_bytes, verify_payload
from prepare_scenes import mesh_bytes
from protect import protect

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def retained_inputs(rules):
    archive_claim = rules["archive"]
    path = verify_payload(repo_file(ROOT, archive_claim["path"]), archive_claim)
    with ZipFile(path) as archive:
        raw_poses = verify_bytes(archive.read("poses.json"), rules["poses"])
        torso = rules["torso"]
        packed_torso = verify_bytes(archive.read(torso["path"]), torso)
    poses = json.loads(raw_poses)
    if isinstance(poses, dict):
        poses = poses["poses"]
    if len(poses) != 49:
        raise ValueError("The source acquisition must contain 49 authored poses")
    return poses, decode_mesh(packed_torso, torso["path"])


def original_fat(native, torso, placement):
    if placement == "supine":
        fit = survey_supine_profile(BreastAnatomy({"breast_fat": native, "torso": torso}, {}, None))
        return fit.meshes["breast_fat"]
    if placement == "native":
        return native
    raise ValueError(f"Unknown approved fat placement: {placement}")


def prepare(work):
    for path, expected in INPUTS["recipeSources"].items():
        if identity(repo_file(ROOT, path).read_bytes()) != expected:
            raise ValueError(f"Recipe input changed: {path}")
    donor = INPUTS["nativeFatDonor"]
    verify_payload(repo_file(ROOT, donor["path"]), donor)
    names = tuple(INPUTS["nativeNodeNames"])
    reference = mammary_reference(required_nodes=names)
    document, binary = load_reference(ROOT, reference, names)
    parts = [mesh_for(document, binary, name) for name in names]
    native = concatenate(parts)
    sides = np.repeat([1, -1], [len(body[0]) for body in parts])
    for route, rules in INPUTS["routes"].items():
        poses, torso = retained_inputs(rules)
        stock = mesh_bytes(*original_fat(native, torso, rules["placement"]))
        if identity(stock) != rules["stock"]:
            raise ValueError(f"Native donor/placement does not reproduce the retained {route} fit")
        points, faces = decode_mesh(stock, route)
        locked, protected, original, rim = protect(
            points, faces, sides, poses, rules["fieldWidthMm"], rules["sectorDepthMm"]
        )
        counts = {
            "stockFaces": int(original.sum()),
            "turningOutlineFaces": int(rim.sum()),
            "totalFaces": int(protected.sum()),
            "lockedVertices": int(locked.sum()),
        }
        if counts != rules["protection"]:
            raise ValueError(f"Source-index protection differs from the accepted {route} masks")
        np.savez(
            work / f"{route}-protected.npz",
            points=points,
            faces=faces,
            locked=locked,
            protected=protected,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="Fresh directory for both exports")
    parser.add_argument("--blender", type=Path, required=True, help="Pinned Blender executable")
    args = parser.parse_args()
    if INPUTS["blenderCommit"] not in subprocess.check_output(
        [str(args.blender), "--version"], text=True
    ):
        raise ValueError("Use the pinned Blender executable")
    work = args.work.resolve()
    work.mkdir()
    prepare(work)
    subprocess.run(
        [
            str(args.blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "reduce.py"),
            "--",
            str(work),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
