"""Rebuild both exact lobe ports from native HRA and the reviewed contraction lists."""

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
from prepare_scenes import mesh_bytes

from med_assets.artifacts import repo_file, verify_bytes, verify_payload

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def prepare(work, inputs):
    for path, claim in inputs["sources"].items():
        verify_payload(repo_file(ROOT, path), {**claim, "path": path})
    donor = inputs["donor"]
    verify_payload(repo_file(ROOT, donor["path"]), donor)
    names = tuple(inputs["nodes"])
    reference = mammary_reference(required_nodes=names)
    if (reference.path, reference.sha256, reference.bytes) != (
        donor["path"],
        donor["sha256"],
        donor["bytes"],
    ):
        raise ValueError("The Gallery mammary selector must resolve the pinned HRA donor")
    document, binary = load_reference(ROOT, reference, names)
    native = concatenate([mesh_for(document, binary, name) for name in names])
    for route, spec in inputs["routes"].items():
        claim = spec["archive"]
        path = verify_payload(repo_file(ROOT, claim["path"]), claim)
        with ZipFile(path) as archive:
            poses = json.loads(verify_bytes(archive.read("poses.json"), spec["poses"]))
            poses = poses["poses"] if isinstance(poses, dict) else poses
            if len(poses) != 49:
                raise ValueError("The original lobe acquisition must contain 49 authored poses")
            stock = spec["stock"]
            verify_bytes(archive.read(f"geometry/{stock['sha256']}.mesh"), stock)
            if spec["placement"] == "supine":
                torso = spec["torso"]
                packed = verify_bytes(archive.read(torso["path"]), torso)
                anatomy = BreastAnatomy(
                    {"mammary_lobes": native, "torso": decode_mesh(packed, torso["path"])}, {}, None
                )
                points, faces = survey_supine_profile(anatomy).meshes["mammary_lobes"]
            elif spec["placement"] == "native":
                points, faces = native
            else:
                raise ValueError(f"Unknown approved placement for {route}")
        raw = verify_bytes(mesh_bytes(points, faces), stock)
        (work / f"{route}-stock.mesh").write_bytes(raw)
        (work / f"{route}-poses.json").write_text(json.dumps(poses) + "\n")
        np.savez(work / f"{route}-stock.npz", points=points, faces=faces)


def normals(triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    return cross / np.linalg.norm(cross, axis=1)[:, None]


def read_stars(points, claim):
    stars = np.array(json.loads(verify_bytes((HERE / claim["path"]).read_bytes(), claim)))
    remove, retain = stars.T
    if (
        len(remove) != 750
        or len(set(remove) | set(retain)) != 1500
        or np.sum(points[remove, 0] < 0) != 375
        or np.any(np.sign(points[remove, 0]) != np.sign(points[retain, 0]))
    ):
        raise ValueError("Expected the exact bilateral set of independent stars")
    return stars


def contract_stars(points, faces, stars):
    remove, retain = stars.T
    mapping = np.arange(len(points))
    mapping[remove] = retain
    changed = mapping[faces]
    keep = np.diff(np.sort(changed, axis=1), axis=1).min(1) != 0
    if np.count_nonzero(~keep) != 2 * len(stars):
        raise ValueError("The accepted stars must remove exactly two faces per contraction")
    kept_faces = changed[keep]
    affected = (faces[keep] != kept_faces).any(1)
    before = normals(points[faces[keep][affected]].astype(float))
    after = normals(points[kept_faces[affected]].astype(float))
    cosine = (before * after).sum(1)
    degrees = float(np.rad2deg(np.arccos(cosine.min())))
    if not np.all(np.isfinite(cosine)) or not degrees < 25:
        raise ValueError("A surviving lobe face exceeds its 25-degree normal guard")
    index, packed_indices = np.unique(kept_faces, return_inverse=True)
    return mesh_bytes(points[index], packed_indices.reshape(-1, 3)), degrees, int(affected.sum())


def apply_stars(packed, route, spec):
    points, faces = decode_mesh(verify_bytes(packed, spec["held"]), route)
    stars = read_stars(points, spec["stars"])
    raw, degrees, affected = contract_stars(points, faces, stars)
    body = verify_bytes(raw, spec["candidate"])
    if len(faces) - 2 * len(stars) != spec["candidate"]["triangles"]:
        raise ValueError(f"Unexpected triangle count for {route}")
    return body, degrees, affected


def replay_controls(blender, work, inputs):
    if inputs["blenderCommit"] not in subprocess.check_output(
        [str(blender), "--version"], text=True
    ):
        raise ValueError("Use the pinned Blender executable")
    work.mkdir()
    prepare(work, inputs)
    subprocess.run(
        [
            str(blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "held.py"),
            "--",
            str(work),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path, required=True, help="Pinned Blender executable")
    parser.add_argument("--work", type=Path, required=True, help="Fresh directory for both exports")
    args = parser.parse_args()
    inputs = json.loads((HERE / "inputs.json").read_bytes())
    work = args.work.resolve()
    replay_controls(args.blender, work, inputs)
    results = {}
    for route, spec in inputs["routes"].items():
        raw, angle, affected = apply_stars((work / f"{route}-held.mesh").read_bytes(), route, spec)
        out = work / spec["revision"]
        out.mkdir()
        (out / "mammary-lobes.mesh").write_bytes(raw)
        results[route] = {
            **identity(raw),
            "triangles": spec["candidate"]["triangles"],
            "heldControlSha256": spec["held"]["sha256"],
            "frozenStarsSha256": spec["stars"]["sha256"],
            "maxChangedSurvivingFaceNormalDegrees": angle,
            "modifiedSurvivingTriangles": affected,
            "contractionsPerSide": 375,
        }
    (work / "rebuild.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
