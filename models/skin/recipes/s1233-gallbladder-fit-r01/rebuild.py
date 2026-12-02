"""Replay the exact gallbladder root exterior and its reduced teaching mesh."""

import argparse
import json
import runpy
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_study import AFFINE, CT_SHA, SHAPE, render
from delivery import decode_mesh, read_poses
from display_body import check_contacts, exterior_exports, fitted_surface, load_body_atlas
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def check_sources(case):
    for relative, pin in INPUTS["recipeSources"].items():
        if identity((ROOT / relative).read_bytes()) != pin:
            raise ValueError(f"Recipe source differs from its exact identity: {relative}")
    donors = [
        {"path": item.path, "sha256": item.sha256, "bytes": item.bytes}
        for item in exterior_exports(ROOT)
    ]
    if (
        donors != INPUTS["registeredDonors"]
        or INPUTS["caseCtSha256"] != CT_SHA
        or dict(case="s1233", shape=list(SHAPE), rasMmFromVoxel=AFFINE.tolist())
        != INPUTS["voxelGrid"]
    ):
        raise ValueError("Case or donor registration changed")
    masks = INPUTS["registrationMaskSha256"] | INPUTS["rasterMaskSha256"]
    for name, pin in masks.items():
        if sha256((case / "segmentations" / f"{name}.nii.gz").read_bytes()).hexdigest() != pin:
            raise ValueError(f"Case input identity changed: {name}")


def compare(control, candidate, frames):
    original, _ = decode_mesh(control, "retained torso")
    reduced, faces = decode_mesh(candidate, "candidate torso")
    if any(
        not np.array_equal(bound(original, axis=0), bound(reduced, axis=0))
        for bound in (np.min, np.max)
    ):
        raise ValueError("The reduced torso changed the native bounds")
    budget = INPUTS["budget"]
    if len(candidate) > budget["hardBytes"] or len(faces) > budget["hardTriangles"]:
        raise ValueError("The reduced torso exceeds the hard export budget")
    center, beam = (np.array([frame[field] for frame in frames]) for field in ("contact", "beam"))
    local = check_contacts(reduced, faces, center, beam)
    aperture = runpy.run_path(str(HERE.parent / "s1233-liver-fit-r01/rebuild.py"))["aperture"]
    contact = INPUTS["contact"]
    offsets = contact["probeRayOffsetsMm"]
    old, new = (aperture(mesh, frames, offsets) for mesh in (control, candidate))
    whole = float(np.max(np.abs(new[:, offsets.index(0)])))
    change = float(np.max(np.abs(old - new)))
    if (
        whole > contact["existingCenterContactLimitMm"]
        or change > contact["maximumContactChangeMm"]
    ):
        raise ValueError("The reduced torso changed protected gallbladder contact")
    return identity(candidate) | {"triangles": len(faces)}, {
        "rays": new.size,
        "stockLocalCenterMm": float(local),
        "wholeExteriorFirstHitCenterMm": whole,
        "maxChangeMm": change,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, type=Path, help="Pinned s1233 case directory")
    parser.add_argument("--work", required=True, type=Path, help="Fresh output directory")
    parser.add_argument("--blender", required=True, type=Path, help="Pinned Blender executable")
    args = parser.parse_args()
    check_sources(args.case)
    if INPUTS["tools"]["blenderCommit"] not in subprocess.check_output(
        [str(args.blender), "--version"], text=True
    ):
        raise ValueError("Select the pinned Blender build")
    (args.work / "media").mkdir(parents=True)
    render(args.case, args.work)
    for name, pin in INPUTS["acquisitionFiles"].items():
        if sha256((args.work / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"Gallbladder acquisition identity changed: {name}")
    frames = read_poses(args.work / "sweep.js")
    contacts = np.array([frame["contact"] for frame in frames])
    source = load_body_atlas()
    with np.load(args.work / "torso.npz") as torso, np.load(args.work / "ribs.npz") as ribs:
        vertices, faces = fitted_surface(torso["vertices"], ribs["vertices"], contacts, source)
    packed = mesh_bytes(vertices, faces)
    if identity(packed) != INPUTS["legacy"]:
        raise ValueError("Original gallbladder fit differs from the retained worked geometry")
    control, pose_path, output = (
        args.work / name for name in ("control.mesh", "poses.json", "torso.mesh")
    )
    control.write_bytes(packed)
    pose_path.write_text(json.dumps(frames))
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
            str(control),
            str(pose_path),
            str(output),
        ],
        check=True,
    )
    candidate, contacts = compare(packed, output.read_bytes(), frames)
    if candidate != INPUTS["candidate"]:
        raise ValueError("Reduced torso differs from the exact gallbladder export")
    (args.work / "verification.json").write_text(
        json.dumps(
            {
                "sweep": "gallbladder",
                "control": identity(packed),
                "candidate": candidate,
                "acquisitionFilesVerified": len(INPUTS["acquisitionFiles"]),
                "posesSha256": INPUTS["acquisitionFiles"]["sweep.js"],
                "nativeBoundsMatch": True,
                "contact": contacts,
            },
            indent=2,
        )
        + "\n"
    )
    print(
        f"Verified gallbladder torso {candidate['sha256']} with {contacts['rays']} protected rays"
    )


if __name__ == "__main__":
    main()
