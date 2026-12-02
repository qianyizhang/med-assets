"""Search uninterrupted actual-cavity chords in the immutable saved DVP plane."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from build import KINDS, UNIT, crop_segments, project, read, reference_field, scan_intersections
from build import part as read_part
from scipy.optimize import brentq

PITCH_MM = 0.025
DISPLAY_MARGIN_MM = 1.0
ANTERIOR_EXTENSION_MM = 3.0


def occupied(segments, lateral):
    if not len(segments):
        return []
    along = scan_intersections(segments, [lateral, 0], [0, 1])
    if len(along) % 2:
        raise ValueError("Cross-section mesh supplied an open sagittal boundary")
    return list(zip(along[::2], along[1::2], strict=True))


def subtract(allowed, blocked):
    for start, end in sorted(blocked):
        output = []
        for lo, hi in allowed:
            if hi <= start or lo >= end:
                output.append((lo, hi))
                continue
            if lo < start:
                output.append((lo, start))
            if end < hi:
                output.append((end, hi))
        allowed = output
    return allowed


def on_screen(pose, probe, lateral):
    ox, oy = project(pose, np.asarray(probe["contact"]) * UNIT)
    tangent = math.tan(math.radians(probe["sectorHalfAngleDeg"]))
    first = oy + max(0, (abs(lateral - ox) - probe["fieldWidthMm"] / 2) / tangent)
    last = oy + probe["fieldDepthMm"]
    return max(first, 0), min(last, pose["fieldDepthMm"])


def spatial(pose, lateral, span):
    center = np.asarray(pose["contact"]) * UNIT + lateral * np.asarray(pose["width"])
    return (center + np.asarray(span)[:, None] * np.asarray(pose["beam"])).tolist()


def independent_boundaries(pose, lateral, span, selections):
    # Re-evaluate continuous source fields independently of the packed
    # triangle scan. Check both roots and the complete interval between them.
    def constraint(depth):
        xyz = np.asarray(spatial(pose, lateral, np.atleast_1d(depth))).T
        signed = [reference_field("amniotic-cavity", xyz)]
        signed.extend(-reference_field(key, xyz) for key in selections)
        return np.maximum.reduce(signed)

    start, end = span
    neighborhood = 0.50
    boundaries = [
        start - neighborhood,
        start + neighborhood,
        end - neighborhood,
        end + neighborhood,
    ]
    values = constraint(boundaries)
    if not (values[0] > 0 > values[1] and values[2] < 0 < values[3]):
        return None
    roots = [
        brentq(lambda depth: float(constraint(depth)[0]), a, b)
        for a, b in (boundaries[:2], boundaries[2:])
    ]
    if roots[1] - roots[0] < 45 or np.max(constraint(np.linspace(*roots, 1201)[1:-1])) >= 0:
        return None
    return {
        "referenceDepthSpanMm": roots,
        "referenceRasEndpointsMm": spatial(pose, lateral, roots),
        "individualEndpointErrorMm": np.abs(np.asarray(roots) - span).tolist(),
    }


def neighboring_support(cuts, selections, pose, probe, lateral, midpoint):
    pixel = pose["fieldDepthMm"] / 336
    witnesses = []
    for neighbor in (lateral - pixel, lateral + pixel):
        exclusions = [span for part in selections for span in occupied(cuts[part], neighbor)]
        free = subtract(occupied(cuts["amniotic-cavity"], neighbor), exclusions)
        bounds = next(((start, end) for start, end in free if start < midpoint < end), None)
        if bounds is None:
            return None
        lo, hi = on_screen(pose, probe, neighbor)
        margin = min(bounds[0] - lo, hi - bounds[1])
        if bounds[1] - bounds[0] < 45 or margin < DISPLAY_MARGIN_MM:
            return None
        reference = independent_boundaries(pose, neighbor, bounds, selections)
        if reference is None:
            return None
        witnesses.append(
            {
                "lateralMm": float(neighbor),
                "depthSpanMm": list(bounds),
                "lengthMm": bounds[1] - bounds[0],
                "nearestCropBoundaryMm": margin,
                **reference,
            }
        )
    return witnesses


def audit(frozen, model_bodies, *, widened=0.0):
    result = {}
    for kind in KINDS:
        pose_chapter = read(frozen / f"{kind}-poses.json")["chapters"]["fluid"]
        pose = dict(pose_chapter["pose"])
        probe = pose_chapter["probeTimeline"]["base"]
        pose["contact"] = (
            np.asarray(pose["contact"]) - np.asarray(pose["beam"]) * widened / UNIT
        ).tolist()
        pose["fieldDepthMm"] += widened
        affected = kind == "abnormal"
        selections = [
            "uterus",
            "placenta",
            "open-fetus" if affected else "fetus",
            "altered-cord" if affected else "native-cord",
        ]
        if affected:
            selections.extend(["bowel", "membrane", "wall-rim"])
        cuts = {
            key: crop_segments(model_bodies[key], pose) for key in ["amniotic-cavity", *selections]
        }
        half = pose["fieldWidthMm"] / 2
        best, partial, inset, eligible = None, None, None, None
        saved = {}
        lines = np.arange(-half, half + PITCH_MM / 2, PITCH_MM)
        lines = lines[np.abs(lines) <= half + 1e-10]
        for lateral in lines:
            # Avoid an arbitrary nearly-zero lateral value at the exact saved ray.
            if abs(lateral) < 1e-8:
                lateral = 0.0
            blocked_by = {name: occupied(cuts[name], lateral) for name in selections}
            original = occupied(cuts["amniotic-cavity"], lateral)
            free = subtract(
                original, [segment for segments in blocked_by.values() for segment in segments]
            )
            min_y, max_y = on_screen(pose, probe, lateral)
            if lateral == 0:
                saved = {
                    "cavityDepthSpansMm": original,
                    "blockedDepthSpansMm": blocked_by,
                    "actualClearDepthSpansMm": free,
                    "imageDepthWindowMm": [min_y, max_y],
                }
            for start, end in free:
                a, b = max(start, min_y), min(end, max_y)
                if b <= a:
                    continue
                record = {
                    "lateralMm": float(lateral),
                    "depthSpanMm": [float(a), float(b)],
                    "lengthMm": float(b - a),
                    "rasEndpointsMm": spatial(pose, lateral, [a, b]),
                }
                if not partial or record["lengthMm"] > partial["lengthMm"]:
                    partial = record
                if (
                    min_y <= start
                    and end <= max_y
                    and (not best or record["lengthMm"] > best["lengthMm"])
                ):
                    best = record
                if (
                    min_y + DISPLAY_MARGIN_MM <= start
                    and end <= max_y - DISPLAY_MARGIN_MM
                    and (not inset or record["lengthMm"] > inset["lengthMm"])
                ):
                    inset = record
                if (
                    min_y + DISPLAY_MARGIN_MM <= start
                    and end <= max_y - DISPLAY_MARGIN_MM
                    and record["lengthMm"] >= 45
                    and (not eligible or record["lengthMm"] > eligible["lengthMm"])
                ):
                    reference = independent_boundaries(
                        pose, float(lateral), [float(start), float(end)], selections
                    )
                    if reference:
                        neighbors = neighboring_support(
                            cuts, selections, pose, probe, lateral, (start + end) / 2
                        )
                        if neighbors:
                            eligible = (
                                record
                                | reference
                                | {
                                    "nearestCropBoundaryMm": min(start - min_y, max_y - end),
                                    "onePixelNeighborWitnesses": neighbors,
                                }
                            )
        result[kind] = {
            "frame": 8,
            "widthMm": pose["fieldWidthMm"],
            "spacingMm": PITCH_MM,
            "testedRays": len(lines),
            "unobscuredFullChord": best,
            "largestFullChordWithOneMmDisplayMargin": inset,
            "qualifiedNativeChord": eligible,
            "largestVisiblePartialChord": partial,
            "originalCenterRay": saved,
            "parts": ["amniotic-cavity", *selections],
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    bodies = {
        name: read_part(name)[1]
        for name in (
            "amniotic-cavity",
            "uterus",
            "placenta",
            "open-fetus",
            "fetus",
            "altered-cord",
            "native-cord",
            "bowel",
            "membrane",
            "wall-rim",
        )
    }
    evidence = audit(args.frozen, bodies)
    widened = audit(args.frozen, bodies, widened=ANTERIOR_EXTENSION_MM)
    args.output.write_text(
        json.dumps({"originalCrop": evidence, "threeMmAnteriorExtension": widened}, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
