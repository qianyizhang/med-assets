"""Replay the additional registered left splenic window for the pancreatic tail."""

import json
from pathlib import Path

import numpy as np
from build_abdomen import PINS, ImagingGrid, axes, contact_point, overlay
from build_study import AFFINE, CT_SHA, SHAPE, body_surface, volume
from fit_abdomen import outer_contact_offsets
from geometry import LENS_RADIUS_MM, SECTOR_HALF_ANGLE_DEG
from PIL import Image

TARGET = np.array([110.0, 159.0, 215.0])
OUTWARD = (-.55, -.78, .2)
MARKER = (1, 0, .6)
DEPTH_MM = 155
FIT_LIMIT_MM = .5


def splenic_ray_count(grid, tail, spleen):
    """Count angular bins with splenic tissue in front of the visible tail."""
    angle = np.round(grid.angle * 180 / np.pi).astype(np.int32)
    count = 0
    for degree in np.unique(angle[tail]):
        at = angle == degree
        first = grid.depth[at & spleen]
        last = grid.depth[at & tail]
        if len(first) > 5 and first.min() < last.min():
            count += 1
    return count


def render_tail(source, frozen, fitted, output, palette):
    output.mkdir(parents=True, exist_ok=True)
    if frozen["volumes"]["ct.nii.gz"] != CT_SHA:
        raise ValueError("The native CT differs from the frozen splenic window")
    ct = volume(source / "ct.nii.gz", CT_SHA, "<i2", SHAPE, AFFINE)
    masks = {}
    for name in ("spleen", "pancreas"):
        relative = f"segmentations/{name}.nii.gz"
        if frozen["volumes"][relative] != PINS[name]:
            raise ValueError(f"Frozen mask identity differs in splenic window: {name}")
        masks[name] = volume(source / relative, PINS[name], "u1", SHAPE, AFFINE)
    surface, vertices, faces = body_surface(ct)
    width, _, beam = axes(OUTWARD, MARKER).T
    normal = np.cross(width, beam)
    offsets = np.linspace(-.48, .48, 25)
    contacts = np.array([
        contact_point(TARGET + normal * shift / 1.5, beam, surface) for shift in offsets
    ])
    repeated_beams = np.repeat(beam[None], len(contacts), axis=0)
    errors = {
        "native": outer_contact_offsets(vertices, faces, contacts, repeated_beams),
        "fitted": outer_contact_offsets(*fitted, contacts, repeated_beams),
    }
    if any(not np.isfinite(values).all() or np.abs(values).max() > FIT_LIMIT_MM for values in errors.values()):
        raise ValueError("The new splenic pose does not meet both fitted and native contact")
    grid = ImagingGrid(DEPTH_MM)
    frames, geometry = [], []
    for frame, contact in enumerate(contacts):
        pose = {
            "contact": contact.tolist(), "width": width.tolist(), "beam": beam.tolist(),
            "fieldWidthMm": float(2 * (DEPTH_MM + LENS_RADIUS_MM) * np.sin(np.deg2rad(SECTOR_HALF_ANGLE_DEG))),
            "fieldDepthMm": DEPTH_MM, "lensRadiusMm": LENS_RADIUS_MM, "sectorHalfAngleDeg": SECTOR_HALF_ANGLE_DEG,
        }
        gray, labels = grid.sample(pose, ct, masks)
        coords = grid.coordinates(pose, grid.x, grid.y)
        tail = labels["pancreas"] & (coords[0] < 122)
        prefixed = {
            "scan": f"tail-window/scan-{frame:02}.webp",
            "overlay": f"tail-window/section-{frame:02}.webp",
        }
        rays = splenic_ray_count(grid, tail, labels["spleen"])
        if tail.sum() < 360 or labels["spleen"].sum() < 2800 or rays < 5:
            raise ValueError("The splenic window misses the tail or its splenic foreground")
        Image.fromarray(gray).save(output / Path(prefixed["scan"]).name, quality=90)
        Image.fromarray(overlay(gray, labels, palette)).save(output / Path(prefixed["overlay"]).name, quality=88)
        frames.append({"pose": pose, "source": "s1233-splenic-tail", "frame": frame, **prefixed})
        geometry.append({
            "frame": frame, "tailPixels": int(tail.sum()), "splenicForegroundRayBins": rays,
            "nativeCenterResidualMm": float(errors["native"][frame]),
            "fittedCenterResidualMm": float(errors["fitted"][frame]),
        })
    (output / "tail-reference.json").write_text(json.dumps({"frames": geometry}, indent=2) + "\n")
    return frames
