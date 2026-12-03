"""Rebuild the authored right carotid fork and focal plaque from the s1127 neck crop."""

import argparse
import json
import os
import shutil
import struct
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DONOR_RECORD = REPO / "models/carotid_right_s1127/asset.record.json"
DONOR_SHA = "5b4f14f95cabc4e5049e642eba979e0fea32971541eec4ff13dcfe6814835862"
BLENDER_VERSION = "fab76e95306d"
PARTS = ("carotid-bifurcation", "vessel-lumen", "carotid-plaque")
FIRST_CUT = 378.6
LAST_CUT = 408.35
TRANSITION = (390.0, 396.25)
# The finer sampling controls reconstruction detail. The source resolution stays 1.5 mm.
STEP = 0.13
SPACING = 1.5


def decode(path):
    raw = path.read_bytes()
    nv, nf = struct.unpack_from("<2I", raw)
    if not nv or not nf or len(raw) != 8 + 12 * (nv + nf):
        raise ValueError(f"Invalid packed mesh: {path}")
    points = np.frombuffer(raw, "<f4", 3 * nv, 8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", 3 * nf, 8 + 12 * nv).reshape(-1, 3)
    if not np.isfinite(points).all() or faces.max() >= nv:
        raise ValueError(f"Invalid vertices or indices: {path}")
    return points.astype(float), faces.astype(int)


def section(points, faces, z):
    """Intersect the real mesh with a transverse voxel plane away from vertex levels."""
    triangles = points[faces]
    levels = triangles[:, :, 2]
    faces_cut = triangles[(levels.min(axis=1) < z) & (levels.max(axis=1) > z)]
    next_vertex = np.roll(faces_cut, -1, axis=1)
    crossing = (faces_cut[:, :, 2] < z) != (next_vertex[:, :, 2] < z)
    start, end = faces_cut[crossing], next_vertex[crossing]
    fraction = (z - start[:, 2]) / (end[:, 2] - start[:, 2])
    return (start[:, :2] + (end - start)[:, :2] * fraction[:, None]).reshape(-1, 2, 2)


def section_field(lines, x, y):
    """Signed distance to the exact donor slice, with sign from crossing parity."""
    signed_square = np.full((len(x), y.shape[1]), np.inf)
    inside = np.zeros_like(signed_square, dtype=bool)
    for (ax, ay), (bx, by) in lines:
        dx, dy = bx - ax, by - ay
        length_sq = dx * dx + dy * dy
        if length_sq > 1e-14:
            fraction = np.clip(((x - ax) * dx + (y - ay) * dy) / length_sq, 0, 1)
            np.minimum(
                signed_square,
                (x - ax - dx * fraction) ** 2 + (y - ay - dy * fraction) ** 2,
                out=signed_square,
            )
        if dy:
            inside ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * dx / dy)
    return np.where(inside, -np.sqrt(signed_square), np.sqrt(signed_square))


def contours(points, faces, z):
    """Join section segments into closed loops at sub-micrometre precision."""
    links = {}
    for start, end in np.round(section(points, faces, z), 7):
        a, b = tuple(start), tuple(end)
        links.setdefault(a, set()).add(b)
        links.setdefault(b, set()).add(a)
    if any(len(neighbors) != 2 for neighbors in links.values()):
        raise ValueError(f"Open or branching mesh contours at z={z}")
    loops = []
    while links:
        start = min(links)
        ring = [start]
        current = min(links.pop(start))
        while current != start:
            following = (links.pop(current) - {ring[-1]}).pop()
            ring.append(current)
            current = following
        loops.append(np.asarray(ring))
    return loops


def teaching_sections(output):
    meshes = {part: decode(output / f"{part}.mesh") for part in PARTS}
    rows = []
    for level, expected in ((382.0, (1, 1, 0)), (400.9, (2, 2, 1)), (406.4, (2, 2, 0))):
        areas = {}
        for part, mesh in meshes.items():
            areas[part] = []
            for ring in contours(*mesh, level):
                x, y = ring.T
                signed_twice_area = np.sum(x * np.roll(y, -1) - y * np.roll(x, -1))
                areas[part].append(round(abs(float(signed_twice_area)) * SPACING**2 / 2, 4))
        if tuple(map(len, areas.values())) != expected:
            raise ValueError(f"Unexpected branch or lesion contours at z={level}: {areas}")
        rows.append({"zVoxel": level, "sectionAreasMm2": areas})
    return rows


def smooth_min(a, b, width):
    weight = np.maximum(width - np.abs(a - b), 0) / width
    return np.minimum(a, b) - width * weight**3 / 6


def smooth_max(a, b, width):
    return -smooth_min(-a, -b, width)


def loft(x, y, row, angle):
    """Elliptic cross-section with a gentle broad asymmetry, in voxel units."""
    cx, cy, width, depth = row
    dx, dy = x - cx, y - cy
    major = (dx * np.cos(angle) + dy * np.sin(angle)) / width
    minor = (-dx * np.sin(angle) + dy * np.cos(angle)) / depth
    azimuth = np.arctan2(minor, major)
    return (np.hypot(major, minor) - 1 - 0.025 * np.cos(3 * azimuth + 0.75)) * min(width, depth)


def branches(anchor):
    # Stations give x/y offsets and section semiaxes. X is right, Y anterior.
    # The posterior-lateral ICA flares at the bulb before tapering. The anterior-
    # medial ECA leaves the common channel as a narrower, independently curving branch.
    levels = (389.0, 392.0, 395.0, 398.0, 401.0, 404.0, 407.0, 410.0)
    ica = (
        (1.35, 0.08, 2.85, 2.77),
        (0, 0, 3.02, 3.05),
        (-0.12, 0.10, 3.35, 3.33),
        (0.79, -1.10, 3.54, 3.33),
        (2.16, -2.44, 3.32, 3.15),
        (3.18, -3.42, 2.68, 2.60),
        (3.54, -3.55, 2.38, 2.32),
        (3.33, -3.01, 2.28, 2.21),
    )
    eca = (
        (0.7, -0.1, 1.25, 1.2),
        (-0.45, 0.55, 1.36, 1.36),
        (-1.27, 1.08, 1.77, 1.70),
        (-2.60, 2.05, 2.02, 1.92),
        (-4.05, 3.15, 1.89, 1.80),
        (-4.82, 4.14, 1.71, 1.61),
        (-5.02, 4.72, 1.61, 1.54),
        (-4.67, 4.96, 1.54, 1.45),
    )
    offset = np.array((*anchor, 0.0, 0.0))
    return (PchipInterpolator(levels, np.asarray(route) + offset) for route in (ica, eca))


def plaque_field(x, y, z, ica):
    """Shape the off-axis plaque in the curving ICA frame, then trim it to the wall."""
    dx, dy = x - ica[0], y - ica[1]
    radial = 0.60 * dx - 0.80 * dy
    tangent = 0.80 * dx + 0.60 * dy
    along = (z - 400.25) / 5.05
    side = (tangent - 0.27 * along - 0.23 * np.sin(2 * along)) / 2.02
    depth = (radial - 2.28 - 0.18 * along) / 2.32
    angle = np.arctan2(side, along)
    lobes = 0.12 * np.cos(3 * angle + 0.45) + 0.038 * np.sin(5 * angle - 0.55)
    # Taper polar lobulation at the wall-facing and lumen-facing domes.
    lobes *= np.minimum(side**2 + along**2, 1)
    return (np.sqrt(along**2 + side**2 + depth**2) - 1 - lobes) * 2.02


def fields(donor, output):
    points, faces = decode(donor)
    # The last trunk-only anchoring plane is taken directly from the donor contour.
    anchor = np.mean(section(points, faces, 392.0).reshape(-1, 2), axis=0)
    ica_route, eca_route = branches(anchor)
    axes = [np.arange(lo, hi, STEP) for lo, hi in ((132.043, 153), (109.037, 132), (377.019, 410))]
    x, y = axes[0][:, None], axes[1][None, :]
    volumes = np.empty((3, *(len(axis) for axis in axes)), dtype=np.float32)
    for index, z in enumerate(axes[2]):
        ica_station = ica_route(z)
        ica = loft(x, y, ica_station, -0.40 + 0.027 * (z - 396))
        eca = loft(x, y, eca_route(z), 0.50 - 0.027 * (z - 396))
        exterior = smooth_min(ica, eca, 1.58)
        if z < TRANSITION[1]:
            donor_distance = section_field(section(points, faces, z), x, y)
            fraction = np.clip((z - TRANSITION[0]) / (TRANSITION[1] - TRANSITION[0]), 0, 1)
            mix = fraction**3 * (10 + fraction * (-15 + 6 * fraction))
            exterior = donor_distance * (1 - mix) + exterior * mix
        exterior = smooth_max(exterior, max(FIRST_CUT - z, z - LAST_CUT), 0.33)
        lesion = plaque_field(x, y, z, ica_station)
        lumen = smooth_max(exterior + 0.52, -lesion + 0.095, 0.17)
        plaque = smooth_max(lesion, exterior + 0.25, 0.29)
        volumes[:, :, :, index] = exterior, lumen, plaque

    for part, volume in zip(PARTS, volumes, strict=True):
        if any(
            (side <= 0).any() for axis in range(3) for side in np.moveaxis(volume, axis, 0)[[0, -1]]
        ):
            raise ValueError(f"Field truncates {part}")
        vertices, triangles, _, _ = marching_cubes(volume, 0, allow_degenerate=False)
        vertices = vertices * STEP + np.array([axis[0] for axis in axes])
        np.savez(output / f"{part}.npz", vertices=vertices, faces=triangles)
    return anchor, ica_route, eca_route


def sampled(lines, step=0.06):
    return np.concatenate(
        [
            np.linspace(start, end, max(2, int(np.linalg.norm(end - start) / step) + 1))
            for start, end in lines
        ]
    )


def source_deviation(donor, exterior):
    source = decode(donor)
    built = decode(exterior)
    matches = []
    for level in (379.25, 382.0, 386.0, 389.5):
        old, new = (sampled(section(*mesh, level)) for mesh in (source, built))
        distance = (
            np.concatenate((cKDTree(old).query(new)[0], cKDTree(new).query(old)[0])) * SPACING
        )
        matches.append(
            {
                "zVoxel": level,
                "p95Mm": float(np.quantile(distance, 0.95)),
                "maxMm": float(distance.max()),
            }
        )
    if max(row["maxMm"] for row in matches) > 0.30:
        raise ValueError(f"The retained CCA departed from the donor section tolerance: {matches}")
    return matches


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def replay(output, blender, apply):
    source_record = load_recipe_asset(DONOR_RECORD)
    source = next(row for row in source_record["revisions"][0]["exports"] if row["id"] == "neck")
    donor = REPO / source["path"]
    if (
        source["sha256"] != DONOR_SHA
        or sha(donor) != DONOR_SHA
        or donor.stat().st_size != source["bytes"]
    ):
        raise ValueError("The pinned s1127 right neck donor changed or its mesh is not hydrated")
    exports = load_recipe_asset(HERE / "asset.record.json")["revisions"][0]["exports"]
    if tuple(row["id"] for row in exports) != PARTS or any(
        row["voxelGrid"] != source["voxelGrid"] or row["partIds"] != [row["id"]] for row in exports
    ):
        raise ValueError(
            "The teaching exports must identify each part and retain the donor voxel grid"
        )
    version = subprocess.run(
        [blender, "--version"], check=True, capture_output=True, text=True
    ).stdout
    if BLENDER_VERSION not in version:
        raise ValueError(f"Use Blender 5.2.3 {BLENDER_VERSION}; got {version.splitlines()[0]}")
    anchor, ica, eca = fields(donor, output)
    subprocess.run(
        [
            blender,
            "--background",
            "--factory-startup",
            "--threads",
            "1",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "blender_recipe.py"),
            "--",
            str(output),
        ],
        check=True,
    )
    checks = json.loads((output / "geometry.json").read_text())
    checks.update(
        donorSha256=DONOR_SHA,
        voxelGrid=source["voxelGrid"],
        retainedSections=source_deviation(donor, output / f"{PARTS[0]}.mesh"),
        teachingSections=teaching_sections(output),
        anchorVoxel=[*anchor, 392.0],
        witnessIcaCenterVoxel=[*ica(400.9)[:2], 400.9],
        witnessEcaCenterVoxel=[*eca(400.9)[:2], 400.9],
    )
    (output / "geometry.json").write_text(json.dumps(checks, indent=2) + "\n")
    for row in exports:
        mesh = output / f"{row['id']}.mesh"
        if sha(mesh) != row["sha256"] or mesh.stat().st_size != row["bytes"]:
            raise ValueError(f"Replay differs from the pinned owner bytes: {mesh}")
    if apply:
        target = HERE / "exports/r01"
        target.mkdir(parents=True, exist_ok=True)
        for part in PARTS:
            shutil.copyfile(output / f"{part}.mesh", target / f"{part}.mesh")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Fresh output directory")
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    parser.add_argument("--apply", action="store_true", help="Install the verified outputs")
    args = parser.parse_args()
    if args.output:
        output = args.output.resolve()
        output.mkdir(parents=True)
        replay(output, args.blender, args.apply)
    else:
        scratch = REPO / ".artifacts/us-wave4a/carotid"
        scratch.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="replay-", dir=scratch) as work:
            replay(Path(work), args.blender, True)


if __name__ == "__main__":
    main()
