"""Build the authored hepatic confluence in the governed s1233 voxel-index grid."""

import argparse
import os
import shutil
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from skimage.measure import marching_cubes

from assetkit.blobs import read_verified
from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STEM = "hepatic-veins-caval-junction"
GRID_STEP = 0.3  # Voxel units (0.45 mm).
CAVAL_CUTS = (240.0, 270.15)
BLENDER_HASH = "fab76e95306d"

# Centrelines and radii in s1233 voxels. Radius profiles taper independently of course.
# RAS x increases to the patient's right, y anteriorly, and z superiorly.
COMMON = (
    (151, 138.5, 260.6, 4.15),
    (151.7, 145.5, 260, 3.85),
    (152.7, 150.4, 257.8, 3.55),
    (152.8, 154.2, 256.7, 3.05),
)
RIGHT = (
    (157, 137.5, 258, 4.7),
    (165, 141.6, 257.5, 4.45),
    (177, 147, 255.9, 3.55),
    (187, 152.4, 252.5, 3.00),
    (198, 155.4, 245.2, 2.25),
    (206, 151.5, 234.2, 1.55),
    (211.2, 144.5, 222, 1.08),
    (212.2, 140.1, 215.2, 0.62),
)
RIGHT_POSTERIOR = (
    RIGHT[3],
    (195, 146.1, 249.8, 1.85),
    (203.7, 137.2, 244.9, 1.43),
    (211.9, 128.0, 237.1, 0.98),
    (218.0, 123.1, 231.5, 0.58),
)
MIDDLE = (
    COMMON[-1],
    (159, 159.2, 254.3, 2.65),
    (166, 165.8, 249.1, 2.40),
    (170.9, 171.7, 241.8, 1.95),
    (173.8, 176.4, 232.4, 1.42),
    (174.9, 180.6, 221.5, 0.85),
    (174.6, 182.5, 216.5, 0.54),
)
MIDDLE_RIGHT = (
    MIDDLE[3],
    (178.2, 174.0, 240.3, 1.32),
    (185.5, 178.6, 235.7, 0.95),
    (191.9, 180.1, 230.0, 0.58),
)
LEFT = (
    COMMON[-2],
    (146.0, 156.8, 256.7, 2.65),
    (138.5, 164.0, 253.3, 2.22),
    (130.9, 173.1, 248.2, 1.77),
    (125.2, 180.1, 243.5, 1.16),
    (121.1, 185.1, 238.1, 0.58),
)
LEFT_MEDIAL = (
    LEFT[3],
    (132.5, 179.9, 244.8, 1.22),
    (134.6, 186.0, 239.4, 0.83),
    (135.7, 189.1, 234.7, 0.54),
)
PATHS = (COMMON, RIGHT, RIGHT_POSTERIOR, MIDDLE, MIDDLE_RIGHT, LEFT, LEFT_MEDIAL)


def read_mesh(raw):
    nv, nf = np.frombuffer(raw, "<u4", count=2)
    vertices = np.frombuffer(raw, "<f4", int(nv) * 3, 8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", int(nf) * 3, 8 + int(nv) * 12).reshape(-1, 3)
    return vertices.astype(float), faces


def verified_sources(record):
    grid = record["revisions"][0]["exports"][0]["voxelGrid"]
    payloads = []
    for row in record["sources"]:
        asset, revision_export = row["sourceId"].split("@")
        revision, export = revision_export.split(":")
        owner = load_recipe_asset(ROOT / row["record"])
        (selected,) = (
            item
            for rev in owner["revisions"]
            if rev["revisionId"] == revision
            for item in rev["exports"]
            if item["id"] == export
        )
        keys = ("path", "sha256", "bytes")
        if (
            owner["assetId"] != asset
            or any(selected[key] != row[key] for key in keys)
            or selected["voxelGrid"] != grid
        ):
            raise ValueError(f"Native source identity or case grid changed for {row['sourceId']}")
        payloads.append(read_verified(ROOT, *(row[key] for key in keys)))
    return payloads


def smooth_min(a, b, blend):
    """Rounded union restricted to an overlap band of the signed fields."""
    overlap = np.maximum(blend - np.abs(a - b), 0)
    return np.minimum(a, b) - overlap * overlap / (4 * blend)


def axial_segments(triangles, z):
    low = np.min(triangles[:, :, 2], axis=1)
    high = np.max(triangles[:, :, 2], axis=1)
    section = triangles[(low <= z) & (z < high)]
    below = section[:, :, 2] <= z
    rows, edges = np.where(below != np.roll(below, -1, axis=1))
    a, b = section[rows, edges], section[rows, (edges + 1) % 3]
    t = ((z - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]
    return (a[:, :2] + t * (b[:, :2] - a[:, :2])).reshape(-1, 2, 2)


def section_distance(x, y, segments):
    """Even–odd signed distance to the actual axial cross-section contour."""
    ds = np.full(np.broadcast_shapes(x.shape, y.shape), np.inf)
    inside = np.zeros(ds.shape, dtype=bool)
    for a, b in segments:
        dx, dy = b - a
        length2 = dx * dx + dy * dy
        if length2 < 1e-14:
            continue
        px, py = x - a[0], y - a[1]
        t = np.clip((px * dx + py * dy) / length2, 0, 1)
        ds = np.minimum(ds, (px - t * dx) ** 2 + (py - t * dy) ** 2)
        if dy:
            inside ^= ((a[1] > y) != (b[1] > y)) & (px < py * dx / dy)
    return np.where(inside, -1, 1) * np.sqrt(ds)


def source_caval_field(axes, triangles):
    """Retain the source cross-section profile and give both ends intentional planar caps."""
    x, y, z = axes
    field = np.full((len(x), len(y), len(z)), 8, dtype=np.float32)
    band = x > 130
    band &= x < 175
    ap = (y > 117) & (y < 151)
    z0, z1 = CAVAL_CUTS
    for i, level in enumerate(z):
        if z0 - 4 <= level <= z1 + 4:
            segments = axial_segments(triangles, np.clip(level, z0, z1))
            distance = section_distance(x[band, None], y[None, ap], segments)
            section = field[:, :, i]
            section[np.ix_(band, ap)] = np.maximum(distance, max(z0 - level, level - z1))
    return field


def axis_sampling(path):
    knots = np.array(path)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(knots[:, :3], axis=0), axis=1))]
    parameter = np.linspace(0, lengths[-1], 1 + int(np.ceil(lengths[-1] / 0.52)))
    xyz = CubicSpline(lengths, knots[:, :3], bc_type="natural")(parameter)
    radius = PchipInterpolator(lengths, knots[:, 3])(parameter)
    return np.column_stack((xyz, radius))


def branch_field(axes, points):
    field = np.full(tuple(map(len, axes)), 8, dtype=np.float32)
    for a, b in zip(points[:-1], points[1:], strict=True):
        va, vb = a[:3], b[:3]
        width = max(a[3], b[3]) + 2.4
        bounds = [
            slice(grid.searchsorted(lo - width), grid.searchsorted(hi + width, side="right"))
            for grid, lo, hi in zip(axes, np.minimum(va, vb), np.maximum(va, vb), strict=True)
        ]
        x, y, z = np.ix_(*(axis[index] for axis, index in zip(axes, bounds, strict=True)))
        px, py, pz = x - va[0], y - va[1], z - va[2]
        dx, dy, dz = vb - va
        t = np.clip((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz), 0, 1)
        d2 = (px - t * dx) ** 2 + (py - t * dy) ** 2 + (pz - t * dz) ** 2
        distance = np.sqrt(d2) - (a[3] + t * (b[3] - a[3]))
        section = field[tuple(bounds)]
        np.minimum(section, distance, out=section)
    return field


def build_field(cava):
    start = np.array((114.113, 117.113, 209.113))
    stop = (225, 196, 275)
    axes = tuple(np.arange(lo, hi, GRID_STEP) for lo, hi in zip(start, stop, strict=True))
    vertices, faces = cava
    field = source_caval_field(axes, vertices[faces])
    for path, blend in zip(PATHS, (2.35, 2.25, 1.28, 1.67, 1.12, 1.58, 1.02), strict=True):
        field = smooth_min(field, branch_field(axes, axis_sampling(path)), blend)
    vertices, faces, _, _ = marching_cubes(
        field, level=0, spacing=(GRID_STEP,) * 3, allow_degenerate=False
    )
    return vertices + start, faces


def start_build(output, blender, witnesses, install):
    record = load_recipe_asset(HERE / "asset.record.json")
    sources = verified_sources(record)
    version = subprocess.run([blender, "--version"], check=True, capture_output=True, text=True)
    if BLENDER_HASH not in version.stdout:
        raise ValueError(
            f"Need Blender build {BLENDER_HASH}. Observed {version.stdout.splitlines()[0]}"
        )
    output.mkdir(parents=True, exist_ok=False)
    input_mesh = output / "unreduced.npz"
    vertices, faces = build_field(read_mesh(sources[1]))
    np.savez(input_mesh, vertices=vertices, faces=faces)
    candidate = output / f"{STEM}.mesh"
    arguments = [
        str(input_mesh),
        str(candidate),
        str(output),
        *(str(ROOT / x["path"]) for x in record["sources"]),
    ]
    if witnesses:
        arguments.append("--witnesses")
    subprocess.run(
        [
            blender,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "blender_recipe.py"),
            "--",
            *arguments,
        ],
        check=True,
    )
    if witnesses:
        from PIL import Image

        with (
            Image.open(output / "cutaway-context-layer.png") as context,
            Image.open(output / "cutaway-vein-layer.png") as veins,
        ):
            Image.alpha_composite(context.convert("RGBA"), veins.convert("RGBA")).save(
                output / "cutaway-oblique.png"
            )
    raw = candidate.read_bytes()
    (expected,) = record["revisions"][0]["exports"]
    observed = sha256(raw).hexdigest(), len(raw)
    if observed != (expected["sha256"], expected["bytes"]):
        raise ValueError(f"Exact export identity differs: {observed}")
    print(f"{candidate}: {observed[0]}, {observed[1]} bytes")
    if install:
        target = ROOT / expected["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
            temporary.write(raw)
        staging = Path(temporary.name)
        try:
            staging.replace(target)
        finally:
            staging.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--blender", default=os.environ.get("BLENDER") or shutil.which("blender"))
    parser.add_argument("--witnesses", action="store_true")
    parser.add_argument(
        "--apply", action="store_true", help="Install a verified replay at its governed path."
    )
    args = parser.parse_args()
    if args.blender is None:
        parser.error("Set BLENDER or pass --blender with the pinned build.")
    if args.output is not None:
        start_build(args.output.resolve(), args.blender, args.witnesses, args.apply)
    else:
        if args.witnesses:
            parser.error("Give witness images a location with --output.")
        scratch = ROOT / ".artifacts/us-wave4a/hepatic-veins"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as work:
            start_build(Path(work) / "replay", args.blender, witnesses=False, install=True)


if __name__ == "__main__":
    main()
