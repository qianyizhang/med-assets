"""Check the original material boundaries and visible spatial relationships."""

import argparse
import json
from pathlib import Path

import numpy as np
from build import (
    LEGACY,
    PARTS,
    UNIT_MM,
    beam_crossings,
    candidate_segments,
    chapter_data,
    crop_mask,
    crop_points,
    crop_pose,
    fitted,
    part_spec,
    read,
)
from PIL import Image
from scipy.spatial import cKDTree
from skimage.measure import find_contours
from trimesh.triangles import closest_point
from verify_mesh_slicer import contour_error


def scanline_mask(segments, x, y):
    if not len(segments):
        return np.zeros((len(y), len(x)), dtype=bool)
    starts, ends = np.moveaxis(np.asarray(segments), 1, 0)
    (ax, ay), (bx, by) = starts.T, ends.T
    mask = np.zeros((len(y), len(x)), dtype=bool)
    for row, depth in enumerate(y):
        intersects = (ay > depth) != (by > depth)
        crossing = ax[intersects] + (bx[intersects] - ax[intersects]) * (
            (depth - ay[intersects]) / (by[intersects] - ay[intersects])
        )
        mask[row] = np.searchsorted(np.sort(crossing), x, side="right") % 2 == 1
    return mask


def line_points(mask, x, y):
    lines = find_contours(mask.astype(float), 0.5)
    if not lines:
        return np.empty((0, 2))
    return np.concatenate(lines)[:, ::-1] * [x[1] - x[0], y[1] - y[0]] + [x[0], y[0]]


def categorical_visit(data, ordinary, destination):
    specs, models = {}, {}
    for key in PARTS:
        specs[key], models[key] = part_spec(key)
    known = data["names"]
    candidate_names = {
        **{key: names[0] for key, names in LEGACY.items()},
        "left-ovary": "ovary",
        "right-ovary": "ovary",
        "tubal-fluid": "tubal sac",
    }
    colors = np.zeros((len(known), 3), dtype=np.uint8)
    for key, name in candidate_names.items():
        colors[known.index(name)] = specs[key]["tint"]
    result = {}
    for row in data["frozen"]:
        chapter = chapter_data(row, models)
        samples = []
        for sample in row["samples"]:
            frame, columns, rows = [sample[key] for key in ("frame", "columns", "rows")]
            pose = crop_pose(row["frames"][frame], row["raster"])
            probe = chapter["probePoses"][frame]
            x = np.arange(columns) * pose["fieldWidthMm"] / columns - pose["fieldWidthMm"] / 2
            y = np.arange(rows) * pose["fieldDepthMm"] / rows
            xx, yy = np.meshgrid(x, y)
            visible = crop_mask(np.column_stack([xx.ravel(), yy.ravel()]), pose, probe).reshape(
                rows, columns
            )
            original_probe = probe | {
                "contact": (np.asarray(row["frames"][frame]["contact"]) / UNIT_MM).tolist()
            }
            original_visible = crop_mask(
                np.column_stack([xx.ravel(), yy.ravel()]), pose, original_probe
            ).reshape(rows, columns)
            old = np.fromfile(ordinary / sample["labelFile"], dtype="uint8").reshape(rows, columns)
            fill = np.zeros_like(old)
            for key in PARTS:
                if key not in chapter["parts"] or key not in candidate_names:
                    continue
                contours = candidate_segments(models[key], pose)
                mask = scanline_mask(contours, x, y)
                fill[mask & visible] = known.index(candidate_names[key])
            parts = {}
            for value in np.union1d(np.unique(fill), np.unique(old)):
                if not value:
                    continue
                name = known[value]
                ref, observed = old == value, fill == value
                overlap = 2 * np.count_nonzero(ref & observed) / (ref.sum() + observed.sum())
                boundary = contour_error(line_points(ref, x, y), line_points(observed, x, y), 0.5)
                parts[name] = {"dice": float(overlap), "boundary": boundary}
            samples.append(
                {
                    "frame": frame,
                    "pixelAgreement": float(np.mean(old == fill)),
                    "tissues": parts,
                    "newAperturePixels": int(np.count_nonzero(visible & ~original_visible)),
                    "lostAperturePixels": int(np.count_nonzero(original_visible & ~visible)),
                    "tissueInLostAperturePixels": int(
                        np.count_nonzero((old != 0) & original_visible & ~visible)
                    ),
                    "tissueInNewAperturePixels": int(
                        np.count_nonzero((fill != 0) & ~original_visible)
                    ),
                }
            )
            if frame == chapter["evidenceFrame"]:
                # Exact frozen samples on the left, replayed categorical sections on the right.
                separator = np.full((rows, 5, 3), 48, dtype=np.uint8)
                pair = np.concatenate([colors[old], separator, colors[fill]], axis=1)
                Image.fromarray(pair).resize(
                    (pair.shape[1] * 2, pair.shape[0] * 2), resample=Image.Resampling.NEAREST
                ).save(destination / f"{chapter['id']}-saved-labels.png")
        result[chapter["id"]] = samples
    return result, models


def normalized_distance(body, center, radius):
    triangles = (body.triangles * UNIT_MM - center) / radius
    nearest = closest_point(triangles, np.zeros((len(triangles), 3)))
    return float(np.min(np.linalg.norm(nearest, axis=1)))


def separation(data, bodies):
    ovary, wall = [bodies[key] for key in ("right-ovary", "tubal-wall")]
    axis = fitted.SEPARATION_AXIS
    gap = (
        np.einsum("ix,x->i", wall.vertices, axis).min()
        - np.einsum("ix,x->i", ovary.vertices, axis).max()
    ) * UNIT_MM
    tube = bodies["right-tube"]
    tube_to_ovary = normalized_distance(tube, fitted.RIGHT, fitted.OVARY_RADII)
    tube_to_sac = normalized_distance(tube, fitted.TUBAL, fitted.TUBAL_OUTER)
    yolk_shell = bodies["ectopic-yolk"]
    yolk_inside = np.max(
        np.linalg.norm((yolk_shell.vertices * UNIT_MM - fitted.TUBAL) / fitted.TUBAL_INNER, axis=1)
    )
    assert gap > 0.5 and tube_to_ovary > 1 and tube_to_sac > 1 and yolk_inside < 1
    cut_gaps = {}
    for row in data["frozen"]:
        chapter = chapter_data(row, bodies)
        key = chapter["id"]
        if key not in ("right-adnexa", "tubal-measure"):
            continue
        views = []
        for index in (7, 8, 9):
            pose = crop_pose(row["frames"][index], row["raster"])
            probe = chapter["probePoses"][index]
            groups = {
                part: crop_points(candidate_segments(bodies[part], pose), pose, probe)
                for part in ("right-ovary", "tubal-wall", "tubal-fluid", "ectopic-yolk")
            }
            assert min(map(len, groups.values())) > 0
            near = cKDTree(groups["tubal-wall"]).query(groups["right-ovary"])[0].min()
            assert near >= gap - 0.01
            views.append(
                {
                    "frame": index,
                    "gapMm": float(near),
                    "samples": {part: len(points) for part, points in groups.items()},
                }
            )
        cut_gaps[key] = views
    return {
        "globalSeparatingPlaneGapMm": float(gap),
        "tubeClosestNormalizedOvaryRadius": tube_to_ovary,
        "tubeClosestNormalizedSacRadius": tube_to_sac,
        "yolkMaxNormalizedTubalLumenRadius": float(yolk_inside),
        "savedAndAdjacentCuts": cut_gaps,
    }


def exterior_contact(data, bodies):
    row = next(row for row in data["frozen"] if row["chapter"]["id"] == "ta-orientation")
    body = bodies["torso"]
    results = []
    for original, pose in zip(row["frames"], chapter_data(row, bodies)["probePoses"], strict=True):
        fitted_contact = np.asarray(pose["contact"]) * UNIT_MM
        hits = beam_crossings(body, fitted_contact, pose["beam"], pose["width"])
        error = float(np.min(np.abs(hits)))
        shift = fitted_contact - original["contact"]
        plane_error = abs(float(np.dot(shift, original["normal"])))
        assert error < 1e-5 and plane_error < 1e-8
        results.append(
            {
                "seatShiftMm": float(np.linalg.norm(shift)),
                "surfaceErrorMm": error,
                "planeErrorMm": plane_error,
            }
        )
    return results


def vaginal_contact(data, bodies):
    results = {}
    for row in data["frozen"]:
        if not row["chapter"].get("vaginal"):
            continue
        poses = chapter_data(row, bodies)["probePoses"]
        frame_rows = []
        for original, registered in zip(row["frames"], poses, strict=True):
            contact = np.asarray(registered["contact"]) * UNIT_MM
            hits = beam_crossings(
                bodies["uterus"], contact, registered["beam"], registered["width"]
            )
            assert np.count_nonzero(hits > 0) % 2 == 0
            change = np.linalg.norm(contact - original["contact"])
            plane_shift = abs(np.dot(contact - original["contact"], original["normal"]))
            assert plane_shift < 1e-8
            near = np.min(np.abs(hits)) if len(hits) else None
            frame_rows.append(
                {
                    "seatShiftMm": float(change),
                    "planeShiftMm": float(plane_shift),
                    "nearestCervicalIntersectionMm": None if near is None else float(near),
                }
            )
        results[row["chapter"]["id"]] = frame_rows
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    ordinary = args.bundle / "ordinary"
    data = read(ordinary / "frozen.json")
    categorical, models = categorical_visit(data, ordinary, args.bundle)
    proof = {
        "categoricalMaterial": categorical,
        "spatialSeparation": separation(data, models),
        "externalProbeContact": exterior_contact(data, models),
        "vaginalProbeContact": vaginal_contact(data, models),
    }
    (args.bundle / "fit-proof.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    main()
