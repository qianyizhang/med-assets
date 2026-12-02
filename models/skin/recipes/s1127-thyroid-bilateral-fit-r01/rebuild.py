"""Reproduce the approved shared thyroid display and verify both saved probe apertures."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_study import body_surface, volume
from build_thyroid import AFFINE, CASE, CT_SHA, SHAPE, aperture_profile, poses, read_thyroid_tracks
from delivery import decode_mesh
from display_body import load_body_atlas, primitive_stream, ras_from_gltf
from display_neck import crop_bust, fitted_neck, refine
from med_assets.triangle_geometry import edges
from prepare_scenes import mesh_bytes
from scipy.spatial import cKDTree

from assetkit.ultrasound import read_s1127_voxel_grid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def identity(data):
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def verify_inputs(case):
    grid = {"case": CASE, "shape": list(SHAPE), "rasMmFromVoxel": AFFINE.tolist()}
    if read_s1127_voxel_grid(ROOT).model_dump(by_alias=True, mode="json") != grid:
        raise ValueError("Authored thyroid voxel grid differs from the stock build")
    if INPUTS["voxelGrid"] != grid or INPUTS["caseFiles"]["ct.nii.gz"]["sha256"] != CT_SHA:
        raise ValueError("Unexpected thyroid case or affine")
    for directory, claims in (
        (ROOT, INPUTS["recipeSources"]),
        (ROOT, INPUTS["donors"]),
        (case, INPUTS["caseFiles"]),
    ):
        for name, expected in claims.items():
            if identity((directory / name).read_bytes()) != expected:
                raise ValueError(f"Input differs from its pinned identity: {name}")


def saved_frames(shell):
    frames = {}
    for track in read_thyroid_tracks():
        unit = track["id"]
        sequence = list(poses(unit, shell))
        script = ("const sweep = " + json.dumps(sequence, separators=(",", ":")) + ";\n").encode()
        if identity(script) != INPUTS["poses"][unit]:
            raise ValueError(f"Generated poses differ from the retained {unit} acquisition")
        frames[unit] = sequence
    if set(frames) != set(INPUTS["poses"]):
        raise ValueError("The fitted display requires both original thyroid routes")
    return frames


def stock_fit(case, shell, frames):
    all_poses = [frame for route in frames.values() for frame in route]
    contacts = np.array([frame["contact"] for frame in all_poses])
    beams = np.array([frame["beam"] for frame in all_poses])
    body = mesh_bytes(*fitted_neck(case, shell, contacts, beams, shape=SHAPE, affine=AFFINE)[:2])
    if identity(body) != INPUTS["stock"]:
        raise ValueError("Original fit differs from the retained shared thyroid body")
    return body


def protected_mesh(stock, frames, destination):
    # Read stored indices directly so the vertex provenance has the packed types.
    count = int.from_bytes(stock[:4], "little")
    points = np.frombuffer(stock, "<f4", count=3 * count, offset=8).reshape(-1, 3)
    faces = np.frombuffer(stock, "<u4", offset=8 + 12 * count).reshape(-1, 3)
    atlas = load_body_atlas().skin
    primitive = atlas.document["meshes"][0]["primitives"][0]
    raw_points = primitive_stream(atlas.document, atlas.binary, primitive["attributes"]["POSITION"])
    donor_points = ras_from_gltf(raw_points.reshape(-1, 3))
    donor_faces = primitive_stream(atlas.document, atlas.binary, primitive["indices"]).reshape(
        -1, 3
    )
    donor_points, donor_faces = refine(*crop_bust(donor_points, donor_faces))
    if donor_points.shape != points.shape or not np.array_equal(donor_faces, faces):
        raise ValueError("The retained fit and original donor indexing differ")

    rules = INPUTS["reduction"]
    links, counts = edges(faces)
    seam = np.zeros(count, dtype=bool)
    seam[links[counts != 2].ravel()] = True
    _, groups, group_counts = np.unique(points, axis=0, return_inverse=True, return_counts=True)
    seam |= group_counts[groups] > 1
    bounds = ((points == points.min(0)) | (points == points.max(0))).any(axis=1)

    x, y, z = donor_points.T
    shoulder = (abs(x) >= 0.12) & (z >= 1.21) & (z <= 1.425)
    span = np.linspace(
        -INPUTS["fieldWidthMm"] / 2, INPUTS["fieldWidthMm"] / 2, INPUTS["raysPerAperture"]
    )
    span /= INPUTS["voxelMm"]
    rays = np.array(
        [
            np.asarray(frame["contact"]) + np.asarray(frame["width"]) * span[:, None]
            for sequence in frames.values()
            for frame in sequence
        ]
    ).reshape(-1, 3)
    distance, _ = cKDTree(rays).query(points)
    contact = distance * INPUTS["voxelMm"] <= rules["lockApertureRadiusMm"]
    locked = seam | bounds | shoulder | contact
    guard = faces[locked[faces].any(axis=1)]
    locked[guard.ravel()] = True

    slab = rules["protectedDonorRasMetres"]
    band = (
        (abs(x) <= slab["absXMax"])
        & (y >= slab["yMin"])
        & (z >= slab["zMin"])
        & (z <= slab["zMax"])
    )
    touched = donor_faces[band[donor_faces].any(axis=1)]
    locked[touched.ravel()] = True
    guard = np.unique(np.concatenate([guard, touched]), axis=0)
    np.savez(
        destination, vertices=points, faces=faces, locked=locked, protectedFaces=guard, band=band
    )


def verify_contact(stock, candidate, frames, stage=None):
    before_body, after_body = (
        decode_mesh(stock, "retained thyroid body"),
        decode_mesh(candidate, "governed thyroid body"),
    )
    result = {}
    for unit, sequence in frames.items():
        axes = tuple(
            np.array([frame[key] for frame in sequence]) for key in ("contact", "beam", "width")
        )
        width = INPUTS["fieldWidthMm"]
        before, baseline = aperture_profile(before_body, *axes, width)
        after, emitted = aperture_profile(after_body, *axes, width)
        delta = float(np.max(np.abs(before - after)))
        center = float(np.max(np.abs(after[:, after.shape[1] // 2])))
        if delta > INPUTS["maxRayDeltaMm"] or center > INPUTS["maxCenterMm"] or baseline != emitted:
            raise ValueError(f"The governed body changes a published {unit} aperture measurement")
        if round(center, 3) != round(float(np.max(np.abs(before[:, before.shape[1] // 2]))), 3):
            raise ValueError(f"The governed body changes the published {unit} center measurement")
        if stage is not None:
            folder = stage / unit
            verification = json.loads((folder / "verification.json").read_bytes())
            if (
                (folder / "scenes/torso.mesh").read_bytes() != candidate
                or verification["atlasDisplayApertureOffsetsMm"] != emitted
                or verification["surfaceMaxOuterContactErrorMm"] != round(center, 3)
            ):
                raise ValueError(
                    f"Published {unit} stage evidence differs from the emitted body measurement"
                )
        result[unit] = {
            "rays": int(after.size),
            "maxRayDeltaMm": delta,
            "maxCenterMm": center,
            "publishedCenterMm": round(center, 3),
            "publishedProfile": emitted,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path, help="Fresh output directory")
    parser.add_argument("--blender", required=True, type=Path)
    args = parser.parse_args()
    verify_inputs(args.case)
    version = subprocess.check_output([str(args.blender), "--version"], text=True)
    if INPUTS["blenderCommit"] not in version:
        raise ValueError("Select the pinned Blender build")
    args.work.mkdir()
    ct = volume(args.case / "ct.nii.gz", CT_SHA, "<i2", SHAPE, AFFINE)
    shell, _, _ = body_surface(ct)
    frames = saved_frames(shell)
    stock = stock_fit(args.case, shell, frames)
    protected = args.work / "protected.npz"
    protected_mesh(stock, frames, protected)
    candidate = args.work / "torso.mesh"
    subprocess.run(
        [
            str(args.blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "4",
            "--python-exit-code",
            "2",
            "--python",
            str(HERE / "reduce.py"),
            "--",
            str(protected),
            str(candidate),
        ],
        check=True,
    )
    receipt = {"stock": identity(stock), "candidate": identity(candidate.read_bytes())}
    receipt["apertures"] = verify_contact(stock, candidate.read_bytes(), frames)
    (args.work / "verification.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
