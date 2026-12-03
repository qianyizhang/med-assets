"""Build the exact renal and bladder teaching surfaces in a fresh directory."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
KIDNEY = HERE.parent / "kidney_right_s1233"
BLADDER = HERE.parent / "bladder"
KIDNEY_SOURCE = "anatomy:s1233:kidney-right@r01:kidney-right"
BLADDER_SOURCE = "anatomy:hra:bladder@pelvic-base-r01:reference"
STEP_MM = 0.4
# Each sample holds right, anterior, superior and radius in millimetres in
# the governed kidney grid's RAS frame. Curved paths join in the renal sinus.
# Expanded terminal cups are kept short and asymmetric in three groups.
RENAL_PATHS = (
    # Intrarenal pelvis, narrowing medially and inferiorly toward the hilum.
    [(75.5, 152, 282.5, 1.9), (79, 153, 285, 3.9), (82.5, 155, 289, 6.5), (82.5, 153.5, 294, 5.7)],
    # Upper infundibulum and superior terminal calyx.
    [
        (82.5, 153.5, 292, 5.1),
        (83, 149, 299, 4.6),
        (82, 139, 306, 3.3),
        (75, 131, 310, 2.8),
        (67, 131, 315, 3.1),
        (62, 133, 319, 4.7),
    ],
    # Oblique upper minor cup off the same superior branch.
    [(82, 139, 305, 3.2), (81, 142, 309, 2.4), (77, 149, 313, 3.8)],
    # Midzone cups split from the lateral face of the pelvis.
    [(83.5, 156, 290.5, 4.3), (88, 158.5, 291.5, 2.8), (91, 164, 291, 4.1)],
    [(83.5, 153, 289, 4.2), (87, 150, 287, 2.8), (87, 143.5, 287, 4.0)],
    # Inferior infundibulum and two terminal cups following the pole's tilt.
    [
        (83.5, 157, 287, 5.0),
        (85, 163, 281, 4.6),
        (83, 172, 273, 3.2),
        (80, 182, 265, 2.9),
        (75, 189, 259.5, 4.6),
    ],
    [(84.5, 165, 280, 4.2), (81, 165, 275, 3.0), (77.5, 162, 269.5, 4.4)],
)


def read_json(path):
    return json.loads(path.read_text())


def pinned_export(owner, revision, export_id):
    doc = load_recipe_asset(owner / "asset.record.json")
    (selected,) = [item for item in doc["revisions"] if item["revisionId"] == revision]
    (export,) = [row for row in selected["exports"] if row["id"] == export_id]
    return export


def checked_source(pin, claim):
    if any(pin[key] != claim[key] for key in ("path", "sha256", "bytes")):
        raise ValueError(f"The governed upstream export no longer matches {claim['sourceId']}")
    source = REPO / pin["path"]
    raw = source.read_bytes()
    if len(raw) != pin["bytes"] or hashlib.sha256(raw).hexdigest() != pin["sha256"]:
        raise ValueError(f"Hydrate the exact governed source bytes at {source}")
    return source


def sampled_path(control):
    control = np.asarray(control, dtype=np.float64)
    points = control[:, :3]
    arc = np.r_[0, np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
    times = np.linspace(0, arc[-1], int(np.ceil(arc[-1] / 0.9)) + 1)
    centers = CubicSpline(arc, points, bc_type="natural")(times)
    radii = PchipInterpolator(arc, control[:, 3])(times)
    return centers, radii


def collecting_surface():
    paths = [sampled_path(points) for points in RENAL_PATHS]
    centers = np.concatenate([points for points, _ in paths])
    rmax = max(radii.max() for _, radii in paths)
    lower = np.floor(centers.min(0) - rmax - 5)
    upper = np.ceil(centers.max(0) + rmax + 5)
    shape = np.ceil((upper - lower) / STEP_MM).astype(int) + 1
    field = np.full(shape, -4, dtype=np.float32)
    for points, radii in paths:
        for start, end, r0, r1 in zip(points[:-1], points[1:], radii[:-1], radii[1:], strict=True):
            delta = end - start
            # Subdivide the curved, variable-radius tube into overlapping short
            # segments so a join can be filleted in field space.
            reach = max(r0, r1) + 4
            first = np.floor((np.minimum(start, end) - reach - lower) / STEP_MM).astype(int)
            last = np.ceil((np.maximum(start, end) + reach - lower) / STEP_MM).astype(int)
            first, last = np.maximum(first, 0), np.minimum(last + 1, shape)
            region = tuple(slice(a, b) for a, b in zip(first, last, strict=True))
            axes = np.ogrid[region]
            offsets = [
                axis * STEP_MM + lo - point
                for axis, lo, point in zip(axes, lower, start, strict=True)
            ]
            along = np.clip(
                sum(offset * v for offset, v in zip(offsets, delta, strict=True))
                / delta.dot(delta),
                0,
                1,
            )
            distance = np.sqrt(
                sum((offset - along * v) ** 2 for offset, v in zip(offsets, delta, strict=True))
            )
            np.maximum(field[region], r0 + along * (r1 - r0) - distance, out=field[region])
    filleted = gaussian_filter(field, sigma=1.0 / STEP_MM)
    points, faces, _, _ = marching_cubes(
        filleted, 0, spacing=(STEP_MM,) * 3, allow_degenerate=False
    )
    return points + lower, faces


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="Fresh replay directory")
    parser.add_argument("--blender", type=Path, required=True, help="Blender 5.2.3 LTS RC")
    parser.add_argument(
        "--witnesses", action="store_true", help="Render a matched clean-reimport witness set"
    )
    args = parser.parse_args()

    record = load_recipe_asset(HERE / "asset.record.json")
    sources = {row["sourceId"]: row for row in record["sources"]}
    kidney_pin = pinned_export(KIDNEY, "r01", "kidney-right")
    bladder_pin = pinned_export(BLADDER, "pelvic-base-r01", "reference")
    kidney = checked_source(kidney_pin, sources[KIDNEY_SOURCE])
    bladder = checked_source(bladder_pin, sources[BLADDER_SOURCE])
    args.work.mkdir(parents=True)
    work = args.work.resolve()
    vertices, faces = collecting_surface()
    surface = work / "collecting-field.npz"
    affine = np.asarray(kidney_pin["voxelGrid"]["rasMmFromVoxel"])
    np.savez(surface, vertices=vertices, faces=faces, affine=affine)
    subprocess.run(
        [
            str(args.blender.resolve()),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "4",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "sculpt_blender.py"),
            "--",
            str(kidney),
            str(bladder),
            str(surface),
            str(work),
            str(int(args.witnesses)),
        ],
        check=True,
    )
    rows = read_json(work / "geometry.json")["exports"]
    pins = {row["id"]: row for rev in record["revisions"] for row in rev["exports"]}
    pins["kidney-cortex-shell"] = kidney_pin
    for part, digest in rows.items():
        for key in ("sha256", "bytes", "triangles"):
            if pins[part][key] != digest[key]:
                raise ValueError(f"{part} replay differs from the package {key}")
        print(f"{digest['sha256']}  {digest['bytes']} bytes  {work / (part + '.mesh')}")


if __name__ == "__main__":
    main()
