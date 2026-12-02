"""Rebuild the exact s1233 liver exterior fit, reduction and contact receipt."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_abdomen import FIT_RIBS, PINS, exterior_inputs, fit_exterior, poses
from build_study import AFFINE, CT_SHA, SHAPE, body_surface, volume
from delivery import decode_mesh
from display_body import exterior_exports
from fit_abdomen import outer_contact_offsets
from geometry import VOXEL_MM

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def aperture(mesh, frames, offsets):
    vertices, faces = decode_mesh(mesh, "liver torso")
    contact, width, beam = (
        np.array([f[key] for f in frames]) for key in ("contact", "width", "beam")
    )
    return np.column_stack(
        [
            outer_contact_offsets(vertices, faces, contact + width * (offset / VOXEL_MM), beam)
            for offset in offsets
        ]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True, help="Pinned s1233 case directory")
    parser.add_argument("--work", type=Path, required=True, help="Fresh output directory")
    parser.add_argument("--blender", type=Path, required=True, help="Pinned Blender binary")
    args = parser.parse_args()
    donors = [
        {"path": item.path, "sha256": item.sha256, "bytes": item.bytes}
        for item in exterior_exports(ROOT)
    ]
    observed = {"case": "s1233", "shape": list(SHAPE), "rasMmFromVoxel": AFFINE.tolist()}
    if (
        donors != INPUTS["registeredDonors"]
        or observed != INPUTS["voxelGrid"]
        or INPUTS["caseCtSha256"] != CT_SHA
        or {key: PINS[key] for key in FIT_RIBS} != INPUTS["registrationMaskSha256"]
    ):
        raise ValueError("Case or registration source declarations changed")
    version = subprocess.check_output([str(args.blender), "--version"], text=True)
    if INPUTS["tools"]["blenderCommit"] not in version:
        raise ValueError("Select the pinned Blender build")
    args.work.mkdir()
    ct = volume(args.case / "ct.nii.gz", CT_SHA, "<i2")
    shell, points, faces = body_surface(ct)
    track = {"id": "liver", "exterior": "fitted-atlas"}
    frames = list(poses("liver", shell))
    pose_raw = ("const sweep = " + json.dumps(frames, separators=(",", ":")) + ";\n").encode()
    if sha256(pose_raw).hexdigest() != INPUTS["acquisitionFiles"]["sweep.js"]:
        raise ValueError("Generated liver poses differ from the protected acquisition")
    source = exterior_inputs(args.case, [track])
    legacy, _ = fit_exterior(track, frames, shell, (points, faces[:, ::-1]), source)
    if sha256(legacy).hexdigest() != INPUTS["retainedControlSha256"]:
        raise ValueError("Original fitted mesh differs from the retained worked geometry")
    control, data, output = (
        args.work / name for name in ("control.mesh", "poses.json", "torso.mesh")
    )
    control.write_bytes(legacy)
    data.write_text(json.dumps(frames))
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
            str(data),
            str(output),
        ],
        check=True,
    )
    raw = output.read_bytes()
    _, triangles = decode_mesh(raw, output)
    expected = INPUTS["trial"]
    if (sha256(raw).hexdigest(), len(raw), len(triangles)) != (
        expected["sha256"],
        expected["bytes"],
        expected["triangles"],
    ):
        raise ValueError("Rebuilt reduction differs from the registered mesh")
    contact = INPUTS["contact"]
    rays = contact["probeRayOffsetsMm"]
    before, after = (aperture(mesh, frames, rays) for mesh in (legacy, raw))
    center = float(np.max(np.abs(after[:, rays.index(0)])))
    change = float(np.max(np.abs(after - before)))
    if (
        center > contact["existingCenterContactLimitMm"]
        or change > contact["maximumContactChangeMm"]
    ):
        raise ValueError("Rebuilt skin changes the protected probe contact")
    (args.work / "verification.json").write_text(
        json.dumps(
            {
                "candidate": expected,
                "posesSha256": sha256(pose_raw).hexdigest(),
                "rayCount": after.size,
                "maxFirstContactMm": center,
                "maxContactChangeMm": change,
            },
            indent=2,
        )
        + "\n"
    )
    print(f"Verified exact liver torso {expected['sha256']} with {after.size} protected rays")


if __name__ == "__main__":
    main()
