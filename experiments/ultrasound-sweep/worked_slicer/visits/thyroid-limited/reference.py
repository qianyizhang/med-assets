"""Matte the registered s1127 clavicle shadow and replay the two CT visibility probes."""

import argparse
import json
import os
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_abdomen import axes, contact_point
from build_study import body_surface, checked, volume
from build_thyroid import aperture_profile, neck_surface
from delivery import decode_mesh
from scipy import ndimage
from trimesh import Trimesh
from trimesh.intersections import mesh_plane

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
PILOT = HERE.parent / "thyroid-normal" / "visit.json"
CASES = REPO / "experiments/ultrasound-sweep/cases/organs/cases.json"
FREEZE_SHA256 = "f161b8d662e2f15c53bd543008c836e9b7e03e48444e091b39ed7ce044da84e7"
GLAND = "segmentations/thyroid_gland.nii.gz"
CLAVICLE = "segmentations/clavicula_left.nii.gz"
MASK = "left-clavicle-shadow.raw"
WITNESS = "shadow-witness.json"
PITCH_MM = 78 / 336
MINIMUM_SHIFT_MM = 3
STEP_MM = 0.02
SAVED_FRAME = 12

# Each pose is a separate plane through the left lobe. Parameters are the
# target in voxel coordinates, beam/width references and normal re-seat in mm.
ATTEMPTS = {
    "thyroid-long-limited": {
        "title": "Left lobe · longitudinal attempt",
        "observation": "Follow the visible left lobe down to the clavicular shadow. The lower pole stays obscured.",
        "target": [121, 133, 383],
        "outward": [-0.20, 1, 0.13],
        "marker": [0, 0, 1],
        "seatMm": 0,
        "fieldWidthMm": 43,
    },
    "thyroid-left-lower-retry": {
        "title": "Left inferior pole · angled repeat",
        "observation": "The lower angled approach moves the clavicular shadow. The inferior pole remains obscured.",
        "target": [121, 133, 379],
        "outward": [-0.20, 1, 0.22],
        "marker": [-0.20, 0, 1],
        "seatMm": 0.58,
        "fieldWidthMm": 51,
    },
}


def identity(relative, path):
    raw = path.read_bytes()
    return {
        "path": relative,
        "bytes": len(raw),
        "sha256": sha256(raw).hexdigest(),
        "bundle": "batch",
    }


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def reference_mask(mask, xyz):
    # Interpolate directly on the full label volumes, independent of the
    # cropped runtime sampler and the mesh section rasterizer.
    return ndimage.map_coordinates(mask, xyz, order=1, prefilter=False, output=np.float32) >= 0.5


def mesh_section_mask(mesh, contact, width, beam, voxel_mm, lateral, depth):
    segments = mesh_plane(mesh, np.cross(width, beam), contact) - contact
    endpoints = segments @ np.array([width, beam]).T * voxel_mm
    mask = np.zeros(lateral.shape, dtype=bool)
    for (x0, y0), (x1, y1) in endpoints:
        if y0 == y1:
            continue
        crosses = ((y0 > depth) != (y1 > depth)) & (
            lateral < (x1 - x0) * (depth - y0) / (y1 - y0) + x0
        )
        mask ^= crosses
    return mask


def samples(mask, lateral, depth):
    points = np.argwhere(ndimage.binary_erosion(mask, iterations=2))
    if len(points) < 40:
        raise ValueError("The view lacks a positive control or a stable shadow interior")
    sample_indices = np.linspace(0, len(points) - 1, 40, dtype=int)
    return [
        [round(lateral[row, col], 6), round(depth[row, col], 6)]
        for row, col in points[sample_indices]
    ]


def pose_for(attempt, shell, voxel_mm):
    width, _, beam = axes(attempt["outward"], attempt["marker"]).T
    start = np.array(attempt["target"], dtype=float)
    target = start + np.cross(width, beam) * attempt["seatMm"] / voxel_mm
    contact = contact_point(target, beam, shell)
    return {
        "contact": contact.tolist(),
        "width": width.tolist(),
        "beam": beam.tolist(),
        "fieldWidthMm": attempt["fieldWidthMm"],
        "fieldDepthMm": 78,
    }


def replay_case(frozen, source, pilot, output):
    coordinates = frozen["coordinateSystem"]
    shape, affine = tuple(coordinates["shape"]), np.array(coordinates["rasMmFromVoxel"])
    voxel_mm = coordinates["voxelMm"]

    def read_volume(name, dtype="u1"):
        return volume(source / name, frozen["volumes"][name], dtype, shape, affine)

    gland = read_volume(GLAND)
    clavicle = read_volume(CLAVICLE)
    ct = read_volume("ct.nii.gz", "<i2")
    shell = body_surface(ct)[0]
    native = neck_surface(shell)
    governed = {
        (entry["asset"], entry["revision"], entry["export"]): entry for entry in frozen["meshes"]
    }
    parts = {part["id"]: part for part in pilot["record"]["workedSlicer"]["parts"]}

    def mesh(part):
        claim = parts[part]
        ref = claim["ref"]
        entry = governed[ref["asset"], ref["revision"], ref["export"]]
        if claim["sha256"] != entry["sha256"]:
            raise ValueError(f"Pilot and frozen mesh identities differ: {part}")
        return decode_mesh(checked(REPO / entry["path"], entry["sha256"]), entry["path"])

    display = mesh("torso")
    vertices, faces = mesh("thyroid")
    thyroid = Trimesh(vertices=vertices, faces=faces, process=False)
    if not thyroid.is_watertight:
        raise ValueError("The registered r04 thyroid must be a closed shell")

    material = pilot["record"]["workedSlicer"]["material"]
    roi = tuple(
        slice(start, start + size)
        for start, size in zip(material["origin"], material["shape"], strict=True)
    )
    mask = clavicle[roi]
    (output / MASK).write_bytes(mask.tobytes(order="F"))
    conf = {"file": MASK, "origin": material["origin"], "shape": material["shape"]}
    lateral, depth = np.meshgrid(
        (np.arange(500) - 249.5) * PITCH_MM, (np.arange(350) - 6.5) * PITCH_MM
    )

    chapters = {}
    for key, attempt in ATTEMPTS.items():
        pose = pose_for(attempt, shell, voxel_mm)
        start, width, beam = (np.array(pose[item]) for item in ("contact", "width", "beam"))
        normal = np.cross(width, beam)
        field = (np.abs(lateral) <= pose["fieldWidthMm"] / 2) & (depth >= 0) & (depth <= 78)
        info = {"pose": pose, "frames": []}
        for frame in range(25):
            center = start + normal * (frame - SAVED_FRAME) * STEP_MM / voxel_mm
            xyz = (
                center[:, None, None]
                + (width[:, None, None] * lateral + beam[:, None, None] * depth) / voxel_mm
            )
            sampled = reference_mask(clavicle, xyz)
            valid_material = np.logical_and.reduce(
                [
                    (lower <= data) & (data < lower + size - 1)
                    for data, lower, size in zip(xyz, conf["origin"], conf["shape"], strict=True)
                ]
            )
            bone = sampled & field & (depth > 4)
            shadow = np.maximum.accumulate(bone & valid_material, axis=0) & ~bone & field
            left = reference_mask(gland, xyz) & field & (xyz[0] < 131.5)
            lower_pole = left & (xyz[2] <= 378)
            visible = left & (xyz[2] >= 388) & ~shadow
            native_offsets, _ = aperture_profile(
                native, center[None, :], beam[None, :], width[None, :], pose["fieldWidthMm"]
            )
            display_offsets, _ = aperture_profile(
                display, center[None, :], beam[None, :], width[None, :], pose["fieldWidthMm"]
            )
            fit = (
                float(native_offsets[0, 8]),
                float(display_offsets[0, 8]),
                float(native_offsets.min()),
            )
            if not np.isfinite(native_offsets).all() or not np.isfinite(display_offsets).all():
                raise ValueError(
                    f"{key} at frame {frame}: probe footprint leaves the native or fitted exterior"
                )
            if max(abs(fit[0]), abs(fit[1])) > 0.5 or fit[2] < -5:
                raise ValueError(f"{key} at frame {frame}: invalid probe contact {fit}")
            if (
                not lower_pole.any()
                or np.any(lower_pole & ~shadow)
                or not np.all(valid_material[left])
                or np.count_nonzero(visible) < 400
            ):
                raise ValueError(
                    f"{key} at frame {frame}: inferior pole or visible tissue coverage fails "
                    f"({lower_pole.sum()} inferior pixels, {(lower_pole & ~shadow).sum()} exposed)"
                )
            info["frames"].append(
                {
                    "frame": frame,
                    "inferiorPolePixels": int(lower_pole.sum()),
                    "visibleSuperiorPixels": int(visible.sum()),
                    "nativeCenterMm": round(fit[0], 6),
                    "fittedCenterMm": round(fit[1], 6),
                    "nativeApertureMinimumMm": round(fit[2], 6),
                }
            )
            if frame != SAVED_FRAME:
                continue

            governed_section = mesh_section_mask(
                thyroid, center, width, beam, voxel_mm, lateral, depth
            )
            hidden = lower_pole & governed_section & shadow
            positive = visible & governed_section
            line = np.argmin(abs(depth[:, 0] - 45))
            visible_line = lateral[line, shadow[line]]
            info.update(
                {
                    "shadowCenterMm": round(float(np.median(visible_line)), 6),
                    "shadowExtentMm": [
                        round(float(visible_line.min()), 6),
                        round(float(visible_line.max()), 6),
                    ],
                    "shadowDepthMm": round(float(depth[line, 0]), 6),
                    "hiddenSamples": samples(hidden, lateral, depth),
                    "visibleSamples": samples(positive, lateral, depth),
                }
            )
        chapters[key] = info

    first, retry = chapters.values()
    shift = abs(first["shadowCenterMm"] - retry["shadowCenterMm"])
    if shift < MINIMUM_SHIFT_MM or retry["pose"]["contact"][2] >= first["pose"]["contact"][2]:
        raise ValueError(
            f"Retry needs a lower contact and a distinct shadow projection ({shift:.2f} mm)"
        )
    witness = {
        "chapters": chapters,
        "minimumShiftMm": MINIMUM_SHIFT_MM,
        "observedShiftMm": round(shift, 6),
        "sourceInputs": {name: frozen["volumes"][name] for name in (GLAND, CLAVICLE, "ct.nii.gz")},
        "sourceGrid": coordinates,
        "report": {
            "contains": [
                "Left inferior pole obscured on both attempts.",
                "Left lobe length and a TI-RADS score for the reported target remain unassigned.",
            ],
            "omittedMeasurements": list(ATTEMPTS),
        },
    }
    (output / WITNESS).write_text(encode(witness))
    return conf, witness


def make_declaration(pilot, shadow_config, witness, output):
    result = deepcopy(pilot)
    config = pilot["record"]["workedSlicer"]
    normal = {row["id"]: row for row in config["chapters"]}
    record = next(case for case in json.loads(CASES.read_text()) if case["id"] == "thyroid-limited")
    record["workedSlicer"] = {**config, "chapters": []}
    record["summary"] = (
        "Review the transverse gland and right long axis, then repeat the left lower-pole view "
        "with a lower angled approach."
    )
    record["limitations"] = (
        "Fictional teaching visit. The measured gland views use s1127 CT-derived rasters. "
        "The left-long attempts model acoustic shadow behind the registered left clavicle. "
        "The transverse measurements describe the visible mid gland."
    )
    chapters = record["workedSlicer"]["chapters"]
    for key in (
        "thyroid-axial",
        "thyroid-right-long",
        *ATTEMPTS,
        "thyroid-node",
        "thyroid-node-left",
        "thyroid-node-central",
    ):
        if key in ATTEMPTS:
            attempt = ATTEMPTS[key]
            chapters.append(
                {
                    "id": key,
                    "title": attempt["title"],
                    "viewImage": "images/thyroid-long-limited.svg",
                    "frames": 25,
                    "evidenceFrame": SAVED_FRAME,
                    "observation": attempt["observation"],
                    "measurement": "",
                    "marks": [],
                    "pose": witness["chapters"][key]["pose"],
                    "stepMm": STEP_MM,
                    "acquisition": "runtime-slicer",
                    "shadow": shadow_config,
                }
            )
        else:
            chapters.append({**deepcopy(normal[key]), "referenceChapter": key})
    for chapter in chapters:
        chapter["exceptions"] = []
    record["views"] = [
        *deepcopy(pilot["record"]["views"][:2]),
        record["views"][2],
        deepcopy(pilot["record"]["views"][3]),
    ]

    record["views"][2]["caption"] = (
        "Schematic of the limited window. Open the two saved s1127 acquisitions to compare the "
        "shadow positions. Neither attempt supports a full-length measurement."
    )

    result["record"] = record
    result["provenance"] = {
        "record": "records/campaigns/ultrasound-refinement/wave-5b/README.md",
        "sharedPilot": pilot["provenance"],
    }
    result["approvedExceptions"] = {}
    result["proposedExceptions"] = {
        "strap-muscle": {
            "part": "Strap muscle",
            "category": "diffuse-interface",
            "chapters": [entry["id"] for entry in chapters],
            "evidence": "freeze",
        },
        "left-clavicle-shadow": {
            "part": "Left clavicle shadow",
            "category": "acoustic-phenomenon",
            "chapters": list(ATTEMPTS),
            "evidence": "shadowWitness",
        },
    }
    for name in ("thyroid-left-long/scan-48.webp", "thyroid-left-long/section-48.webp"):
        del result["media"][name]
    result["media"][MASK] = identity("limited/" + MASK, output / MASK)
    result["evidence"]["shadowWitness"] = identity("limited/" + WITNESS, output / WITNESS)
    result["verification"] = {
        "shadow": "shadowWitness",
        "missingMesh": [
            {"mesh": "thyroid.mesh", "affected": "thyroid-right-long", "healthy": "thyroid-node"}
        ],
    }
    return result


def run_gate(visit, frozen_path, witness_path, output):
    """Reproduce the registered mask and authored visibility assertions."""
    frozen = json.loads(checked(frozen_path, FREEZE_SHA256))
    source = Path(os.environ.get("S1127_CASE", frozen["sourceCase"]))
    pilot = json.loads(PILOT.read_text())
    config, witness = replay_case(frozen, source, pilot, output)
    candidate = make_declaration(pilot, config, witness, output)
    if (output / WITNESS).read_bytes() != witness_path.read_bytes():
        raise ValueError("Replayed shadow witness differs from the pinned reference")
    if candidate["media"][MASK] != visit["media"][MASK]:
        raise ValueError("Replayed left-clavicle crop differs from the declaration")
    selected = {row["id"]: row for row in visit["record"]["workedSlicer"]["chapters"]}
    for key, info in witness["chapters"].items():
        declaration = selected[key]
        if (
            declaration["pose"] != info["pose"]
            or declaration["shadow"] != config
            or declaration["marks"]
            or declaration.get("measurement")
            or declaration["evidenceFrame"] != SAVED_FRAME
            or declaration["stepMm"] != STEP_MM
            or declaration["frames"] != len(info["frames"])
        ):
            raise ValueError(f"Replayed limited-window acquisition differs: {key}")
    if candidate["evidence"]["shadowWitness"] != visit["evidence"]["shadowWitness"]:
        raise ValueError("Replayed shadow witness identity differs from the declaration")
    return witness


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, required=True, help="s1127 source case with pinned CT and masks"
    )
    parser.add_argument(
        "--freeze", type=Path, required=True, help="Frozen normal pilot input receipt"
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="Fresh directory for shadow probes and visit"
    )
    options = parser.parse_args()
    pilot = json.loads(PILOT.read_text())
    frozen = json.loads(checked(options.freeze, FREEZE_SHA256))
    options.output.mkdir(parents=True)
    config, witness = replay_case(frozen, options.source, pilot, options.output)
    declaration = make_declaration(pilot, config, witness, options.output)
    (options.output / "visit.json").write_text(encode(declaration))
    print(
        f"Verified two native shadow attempts. Shadow shifted {witness['observedShiftMm']:.2f} mm at frame 12."
    )


if __name__ == "__main__":
    main()
