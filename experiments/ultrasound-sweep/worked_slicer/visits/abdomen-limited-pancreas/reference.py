"""Replay two native s1233 bowel gas windows against independent pancreas samples."""

import json
import runpy
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_abdomen import PINS
from build_study import AFFINE, CT_SHA, SHAPE, body_surface, volume
from build_thyroid import aperture_profile
from delivery import decode_mesh
from scipy import ndimage
from trimesh import Trimesh
from trimesh.intersections import mesh_plane

from assetkit.registry import AssetRegistry, RecordExportRef

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SURVEY = runpy.run_path(str(HERE.parent / "abdomen-survey/reference.py"))
MASK_NAME = "s1233-bowel-gas.raw"
FRAME_COUNT = 25
SAVED = 12
STEP_MM = .004

# Probe locations are in native voxels. The replay confirms both centers
# intersect the independently sampled native and fitted surface.
ATTEMPTS = {
    "abd-pancreas-limited": {
        "contact": [153.37664641221374, 225.84937502683766, 199.1535734144977],
        "width": [-0.6813269892546303, -0.13167901741980617, .7200376171316157],
        "beam": [-0.023531649332045886, -0.9792371856694533, -0.20134745014993852],
    },
    "pancreas-retry": {
        "contact": [158.65380024835474, 225.07998100734318, 212.69587880445113],
        "width": [-0.7830235954029361, -0.16383718953741702, .6000261864008432],
        "beam": [-0.061665649382185356, -0.9394835161486553, -0.3369986210227468],
    },
}


def pin_pose(pose):
    return dict(pose, fieldWidthMm=134, fieldDepthMm=155, probeWidthMm=58)


def section_mask(mesh, contact, width, beam, lateral, depth):
    segments = mesh_plane(mesh, np.cross(width, beam), contact) - contact
    points = segments @ np.array([width, beam]).T * 1.5
    mask = np.zeros(lateral.shape, dtype=bool)
    for (x0, y0), (x1, y1) in points:
        if y0 != y1:
            crosses = ((y0 > depth) != (y1 > depth)) & (
                lateral < (x1 - x0) * (depth - y0) / (y1 - y0) + x0
            )
            mask ^= crosses
    return mask


def collect_samples(mask, lateral, depth, count):
    pool = np.argwhere(ndimage.binary_erosion(mask, iterations=1))
    if len(pool) < count:
        raise ValueError("The pancreas window lacks stable positive or negative samples")
    return [
        [round(float(lateral[row, column]), 6), round(float(depth[row, column]), 6)]
        for row, column in pool[np.linspace(0, len(pool) - 1, count, dtype=int)]
    ]


def volume_mask(source, frozen, name):
    path = f"segmentations/{name}.nii.gz"
    if frozen["volumes"][path] != PINS[name]:
        raise ValueError(f"Unexpected frozen {name} mask identity")
    return volume(source / path, PINS[name], "u1", SHAPE, AFFINE)


def build_inputs(frozen, output):
    source = SURVEY["case_path"](frozen)
    if frozen["volumes"]["ct.nii.gz"] != CT_SHA:
        raise ValueError("Unexpected frozen s1233 CT identity")
    ct = volume(source / "ct.nii.gz", CT_SHA, "<i2", SHAPE, AFFINE)
    pancreas = volume_mask(source, frozen, "pancreas")
    gut = np.zeros(SHAPE, dtype=bool)
    for name in ("stomach", "small_bowel", "colon"):
        gut |= volume_mask(source, frozen, name) > 0
    gas = ((ct < -510) & gut).astype("u1")
    active = np.asarray(np.nonzero(gas))
    lower = np.maximum(active.min(axis=1) - 1, 0)
    upper = np.minimum(active.max(axis=1) + 2, SHAPE)
    crop = gas[tuple(slice(a, b) for a, b in zip(lower, upper, strict=True))]
    raw = crop.tobytes(order="F")
    (output / MASK_NAME).write_bytes(raw)
    return {
        "mask": {"file": MASK_NAME, "origin": lower.tolist(), "shape": list(crop.shape)},
        "maskSha256": sha256(raw).hexdigest(),
    }, pancreas, gas, body_surface(ct)[1:]


def check_windows(visit, frozen, output):
    output.mkdir(parents=True, exist_ok=True)
    witness, pancreas, gas, native = build_inputs(frozen, output)
    mask_pin = visit["media"][MASK_NAME]
    if (witness["maskSha256"], (output / MASK_NAME).stat().st_size) != (mask_pin["sha256"], mask_pin["bytes"]):
        raise ValueError("The registered gas mask differs from the served media pin")
    config = visit["record"]["workedSlicer"]
    declarations = {row["id"]: row for row in config["chapters"]}
    ids = set(declarations[next(iter(ATTEMPTS))]["parts"])
    verified = {}
    for part in config["parts"]:
        if part["id"] not in ids or part["id"] not in {"pancreas", "torso-pancreas"}:
            continue
        ref = RecordExportRef.model_validate(part["ref"])
        registry = AssetRegistry.load_records(REPO, [ref.record])
        _, _, asset = registry.require_record_export(ref)
        raw = (REPO / asset.path).read_bytes()
        if (sha256(raw).hexdigest(), len(raw)) != (part["sha256"], part["bytes"]):
            raise ValueError(f"Limited pancreas source changed for {part['id']}")
        verified[part["id"]] = decode_mesh(raw, part["id"])
    exterior = Trimesh(*verified["pancreas"], process=False)
    if not exterior.is_watertight:
        raise ValueError("The r02 pancreas must be a closed acquisition shell")
    display = verified["torso-pancreas"]

    chapters = {}
    for key, declared_pose in ATTEMPTS.items():
        chapter = declarations[key]
        pose = pin_pose(declared_pose)
        if (chapter["pose"] != pose or chapter["shadow"] != witness["mask"] or chapter["marks"]
                or chapter["frames"] != FRAME_COUNT or chapter["stepMm"] != STEP_MM):
            raise ValueError(f"{key}: rendered window differs from the independent acquisition")
        contact, width, beam = (np.asarray(pose[name]) for name in ("contact", "width", "beam"))
        normal = np.cross(width, beam)
        pitch = pose["fieldDepthMm"] / 336
        col, row = np.arange(500), np.arange(350)
        lateral, depth = np.meshgrid((col - 249.5) * pitch, (row - 6.5) * pitch)
        field = (np.abs(lateral) <= pose["fieldWidthMm"] / 2) & (depth >= 0) & (depth <= 155)
        probes = {"pose": pose, "frames": []}
        contacts = np.array([
            contact + (frame - SAVED) * STEP_MM * normal / 1.5 for frame in range(FRAME_COUNT)
        ])
        widths = np.repeat(width[None, :], FRAME_COUNT, axis=0)
        beams = np.repeat(beam[None, :], FRAME_COUNT, axis=0)
        residuals = {
            "native": aperture_profile(native, contacts, beams, widths, pose["probeWidthMm"])[0],
            "display": aperture_profile(display, contacts, beams, widths, pose["probeWidthMm"])[0],
        }
        if any(not np.isfinite(row).all() or np.abs(row[:, 8]).max() > .5 for row in residuals.values()):
            raise ValueError(f"{key}: probe center is not seated against both source and display surfaces")
        for frame, center in enumerate(contacts):
            world = center[:, None, None] + (
                width[:, None, None] * lateral + beam[:, None, None] * depth
            ) / 1.5

            def binary(mask, source_points):
                return ndimage.map_coordinates(mask, source_points, order=1, output=np.float32, prefilter=False) >= .5

            interfaces = binary(gas, world) & field
            blocked = np.maximum.accumulate(interfaces, axis=0) & field
            gland = binary(pancreas, world) & field
            modeled = section_mask(exterior, center, width, beam, lateral, depth) & field
            # The conservative RAS-x groups leave the neck transition outside
            # the head and body probes. They are not anatomical label exports.
            head = gland & modeled & (world[0] > 145) & ~blocked
            body = gland & (world[0] <= 141) & (world[0] > 122)
            tail = gland & (world[0] <= 122)
            background_target = modeled & (world[0] <= 141)
            leaked = (body | tail | background_target) & ~blocked
            if head.sum() < 200 or min(body.sum(), tail.sum()) < 20 or leaked.any():
                raise ValueError(
                    f"{key}/{frame}: visible head or fully obscured pancreas failed "
                    f"(head {head.sum()}, body {body.sum()}, tail {tail.sum()}, leaked {leaked.sum()})"
                )
            probes["frames"].append({
                "frame": frame, "visibleHeadPixels": int(head.sum()),
                "hiddenBodyPixels": int(body.sum()), "hiddenInFieldTailPixels": int(tail.sum()),
                "nativeCenterResidualMm": float(residuals["native"][frame, 8]),
                "fittedCenterResidualMm": float(residuals["display"][frame, 8]),
            })
            if frame == SAVED:
                mask_at_depth = blocked[np.abs(depth[:, 0] - 110).argmin()]
                probes.update(
                    shadowCenterMm=float(lateral[0, mask_at_depth].mean()),
                    visibleSamples=collect_samples(head, lateral, depth, 40),
                    hiddenSamples=collect_samples(body & ~interfaces, lateral, depth, 30)
                    + collect_samples(tail & ~interfaces, lateral, depth, 8),
                )
        chapters[key] = probes
    shift = abs(chapters["pancreas-retry"]["shadowCenterMm"] - chapters["abd-pancreas-limited"]["shadowCenterMm"])
    if shift < 3:
        raise ValueError("The projected bowel gas window did not shift by 3 mm")
    return {
        **witness, "pass": True, "chapters": chapters, "shiftAt110DepthMm": shift,
        "report": {
            "contains": ["The visualized head is unremarkable.", "The body and tail remain obscured."],
            "omittedMeasurements": list(ATTEMPTS),
        },
    }


def run_gate(visit, frozen_path, reference_path, output):
    """Verify the pinned native and optical evidence before playing the limited visit."""
    frozen = json.loads(frozen_path.read_bytes())
    witness = SURVEY["compute_visit"](visit, frozen, output)
    shadow = check_windows(visit, frozen, output)
    witness["shadows"] = shadow
    raw = SURVEY["json_bytes"](witness)
    (output / "abdomen-accuracy.json").write_bytes(raw)
    if raw != reference_path.read_bytes():
        raise ValueError("Limited pancreas reference differs from the pinned native proof")
    if not witness["pass"]:
        raise ValueError("Limited visit native contour or endpoint gate failed")
    return {"cuts": witness["cuts"], "shadows": shadow}
