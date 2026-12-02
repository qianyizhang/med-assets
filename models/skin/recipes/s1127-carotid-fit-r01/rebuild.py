"""Replay the exact bilateral carotid fit, poses and reviewed packed contraction."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import build_carotid as carotid
import numpy as np
from delivery import decode_mesh
from protect import lock_apertures, verify_apertures

from assetkit.ultrasound import read_s1127_voxel_grid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def identity(data):
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def verify_inputs(case):
    grid = {
        "case": carotid.CASE,
        "shape": list(carotid.SHAPE),
        "rasMmFromVoxel": carotid.AFFINE.tolist(),
    }
    if read_s1127_voxel_grid(ROOT).to_dict() != grid or INPUTS["voxelGrid"] != grid:
        raise ValueError("Carotid acquisition uses a different native voxel grid")
    for directory, claims in (
        (ROOT, INPUTS["recipeSources"]),
        (ROOT, INPUTS["donors"]),
        (case, INPUTS["caseFiles"]),
    ):
        for name, expected in claims.items():
            if identity((directory / name).read_bytes()) != expected:
                raise ValueError(f"Input differs from its pinned identity: {name}")


def fitted_control(case):
    tracks = carotid.read_tracks()
    ct, masks, obstruction = carotid.load_inputs(case)
    shell, _, _ = carotid.body_surface(ct)
    native = carotid.neck_surface(shell)
    query = carotid.anterior_query_mesh(native)

    def path(track, exterior=None):
        mask = masks[track["organ"]]
        return carotid.raw_poses(
            track, carotid.centerline(mask), shell, query, ct, mask, obstruction, exterior
        )

    anchors = [frame for track in tracks for frame, _ in path(track)]
    contacts = np.asarray([frame["contact"] for frame in anchors])
    beams = np.asarray([frame["beam"] for frame in anchors])
    vertices, faces, _ = carotid.fitted_neck(
        case,
        shell,
        contacts,
        beams,
        shape=carotid.SHAPE,
        affine=carotid.AFFINE,
        conformer=carotid.conform_neck,
    )
    exterior = carotid.refine_contact_skin(vertices, faces, contacts.mean(0), radius=41)
    exterior = carotid.refine_contact_skin(*exterior, np.array([159, 157, 404]), radius=12)
    stock = carotid.mesh_bytes(*exterior)
    if identity(stock) != INPUTS["stock"]:
        raise ValueError("The full source fit differs from the retained carotid torso")
    display_query = carotid.anterior_query_mesh(exterior)
    frames = {}
    for track in tracks:
        route = track["id"]
        sequence = [
            carotid.match_aperture(frame, native, exterior, track["fieldWidthMm"])[0]
            for frame, _ in path(track, display_query)
        ]
        script = ("const sweep = " + json.dumps(sequence, separators=(",", ":")) + ";\n").encode()
        if identity(script) != INPUTS["poses"][route]:
            raise ValueError(f"The full fitted source changed the authored {route} poses")
        frames[route] = sequence
    if set(frames) != set(INPUTS["poses"]):
        raise ValueError("Expected both reviewed carotid pose sets")
    return stock, frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    verify_inputs(args.case)
    build = subprocess.check_output([str(args.blender), "--version"], text=True)
    if INPUTS["blenderCommit"] not in build:
        raise ValueError("Use the exact pinned Blender build")
    args.work.mkdir()
    stock, frames = fitted_control(args.case)
    stock_path = args.work / "source-torso.mesh"
    stock_path.write_bytes(stock)
    points, faces = decode_mesh(stock, stock_path)
    frozen = args.work / "protected.npz"
    baseline = lock_apertures(points.astype("f8"), faces, frames, INPUTS["reduction"], frozen)
    output = args.work / "torso.mesh"
    subprocess.run(
        [
            str(args.blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "4",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "reduce.py"),
            "--",
            str(frozen),
            str(output),
        ],
        check=True,
    )
    candidate = output.read_bytes()
    new_points, new_faces = decode_mesh(candidate, output)
    budgets = INPUTS["budget"]
    if (
        len(new_faces) > budgets["hardTriangles"]
        or len(candidate) > budgets["hardBytes"]
        or any(
            not np.array_equal(bound(points, axis=0), bound(new_points, axis=0))
            for bound in (np.min, np.max)
        )
    ):
        raise ValueError("The candidate exceeds the native bounds or hard export budget")
    rays = verify_apertures(
        (new_points.astype("f8"), new_faces),
        frames,
        baseline,
        INPUTS["maxPackedRayDeltaMm"],
        INPUTS["maximumDeformedErrorMm"],
    )
    (args.work / "verification.json").write_text(
        json.dumps(
            {
                "stock": identity(stock),
                "candidate": INPUTS["candidate"],
                "nativeBoundsMatch": True,
                "poses": INPUTS["poses"],
                "apertures": rays,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
