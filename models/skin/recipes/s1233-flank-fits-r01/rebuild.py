"""Rebuild one exact s1233 lateral torso fit and verify its protected contacts."""

import argparse
import json
import runpy
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_abdomen import FIT_RIBS, PINS, exterior_inputs, fit_exterior, pose_recipe_sha256, poses
from build_study import AFFINE, CT_SHA, SHAPE, body_surface, volume
from delivery import decode_mesh
from display_body import exterior_exports
from fit_abdomen import CONTACT_TOLERANCE_MM

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def identity(data):
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def check_sources():
    for relative, expected in INPUTS["recipeSources"].items():
        if identity((ROOT / relative).read_bytes()) != expected:
            raise ValueError(f"Recipe source differs from its pinned identity: {relative}")
    donors = [
        {"path": item.path, "sha256": item.sha256, "bytes": item.bytes}
        for item in exterior_exports(ROOT)
    ]
    if (
        donors != INPUTS["registeredDonors"]
        or dict(case="s1233", shape=list(SHAPE), rasMmFromVoxel=AFFINE.tolist())
        != INPUTS["voxelGrid"]
        or INPUTS["caseCtSha256"] != CT_SHA
        or {mask: PINS[mask] for mask in FIT_RIBS} != INPUTS["registrationMaskSha256"]
        or INPUTS["contact"]["existingCenterContactLimitMm"] != CONTACT_TOLERANCE_MM
    ):
        raise ValueError("Case or contact registration source declarations changed")


def comparison(control, candidate, frames, sweep):
    original, _ = decode_mesh(control, "original torso")
    reduced, triangles = decode_mesh(candidate, "reduced torso")
    if any(
        not np.array_equal(bound(original, axis=0), bound(reduced, axis=0))
        for bound in (np.min, np.max)
    ):
        raise ValueError("The reduced torso changed the native mesh bounds")
    budget = INPUTS["budget"]
    if len(triangles) > budget["hardTriangles"] or len(candidate) > budget["hardBytes"]:
        raise ValueError("The reduced torso exceeds the hard export budget")
    accepted = runpy.run_path(str(HERE.parent / "s1233-liver-fit-r01/rebuild.py"))
    aperture = accepted["aperture"]
    contact = INPUTS["contact"]
    offsets = contact["probeRayOffsetsMm"]
    fixed = contact["lateralAxisByRoute"][sweep]
    fixed_frames = [frame | {"beam": fixed["direction"]} for frame in frames]
    checks = {}
    limit = contact["existingCenterContactLimitMm"]
    for label, rays, protected in (
        ("firstHit", frames, True),
        ("fixedLateralAxis", fixed_frames, fixed["protectLocalContact"]),
    ):
        before = aperture(control, rays, offsets)
        after = aperture(candidate, rays, offsets)
        center_index = offsets.index(0)
        control_center = float(np.max(np.abs(before[:, center_index])))
        center = float(np.max(np.abs(after[:, center_index])))
        change = float(np.max(np.abs(after - before)))
        if (control_center <= limit) != protected:
            raise ValueError(f"The retained {label} no longer has its declared contact scope")
        if protected and (center > limit or change > contact["maximumContactChangeMm"]):
            raise ValueError(f"The reduced torso changed protected {label} contact")
        checks[label] = dict(
            rays=after.size,
            maxCenterMm=center,
            maxChangeMm=change,
            protected=protected,
        )
    return identity(candidate) | {"triangles": len(triangles)}, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sweep", required=True, choices=INPUTS["sweeps"])
    parser.add_argument("--case", required=True, type=Path, help="Pinned s1233 case directory")
    parser.add_argument("--work", required=True, type=Path, help="Fresh output directory")
    parser.add_argument("--blender", required=True, type=Path, help="Pinned Blender executable")
    args = parser.parse_args()
    check_sources()
    saved = INPUTS["sweeps"][args.sweep]
    version = subprocess.check_output([str(args.blender), "--version"], text=True)
    if INPUTS["tools"]["blenderCommit"] not in version:
        raise ValueError("Select the pinned Blender build")
    args.work.mkdir()
    ct = volume(args.case / "ct.nii.gz", CT_SHA, "<i2")
    shell, points, faces = body_surface(ct)
    track = {"id": args.sweep, "exterior": "fitted-atlas"}
    frames = list(poses(args.sweep, shell))
    script = ("const sweep = " + json.dumps(frames, separators=(",", ":")) + ";\n").encode()
    if (
        sha256(script).hexdigest() != saved["acquisitionFiles"]["sweep.js"]
        or pose_recipe_sha256(args.sweep) != saved["poseRecipeSha256"]
    ):
        raise ValueError(f"Generated poses differ from their pinned {args.sweep} acquisition")
    source = exterior_inputs(args.case, [track])
    legacy, fit = fit_exterior(track, frames, shell, (points, faces[:, ::-1]), source)
    if fit["armPose"] != saved["armPose"]:
        raise ValueError(f"Stock arm placement changed for the {args.sweep} fit")
    if identity(legacy) != saved["legacy"]:
        raise ValueError(f"Original fit differs from the retained {args.sweep} worked geometry")
    control, pose_path, output = (
        args.work / name for name in ("control.mesh", "poses.json", "torso.mesh")
    )
    control.write_bytes(legacy)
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
            args.sweep,
            str(control),
            str(pose_path),
            str(output),
        ],
        check=True,
    )
    candidate, contacts = comparison(legacy, output.read_bytes(), frames, args.sweep)
    if candidate != saved["candidate"]:
        raise ValueError(f"Reduced fit differs from the exact {args.sweep} export")
    (args.work / "verification.json").write_text(
        json.dumps(
            {
                "sweep": args.sweep,
                "control": identity(legacy),
                "candidate": candidate,
                "posesSha256": sha256(script).hexdigest(),
                "nativeBoundsMatch": True,
                "armPose": fit["armPose"],
                "contact": contacts,
            },
            indent=2,
        )
        + "\n"
    )
    print(
        f"Verified {args.sweep} torso {candidate['sha256']} with {sum(check['rays'] for check in contacts.values() if check['protected'])} protected rays"
    )


if __name__ == "__main__":
    main()
