"""Compare original and half-face silhouettes using the companion camera at teaching size."""

import argparse
import json
import struct
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion
from scipy.spatial import cKDTree

# CSS pixels for a desktop companion, supersampled for subpixel contour comparisons.
WIDTH, HEIGHT, SAMPLE = 1200, 360, 2
VIEWS = {
    "oblique": ([0.8, 1, 0.52], [0, 0, 1]),
    "coronal": ([0, 1, 0], [0, 0, 1]),
    "sagittal": ([1, 0, 0], [0, 0, 1]),
    "superior": ([0, 0, 1], [0, 1, 0]),
    "axial": ([0, 0, -1], [0, 1, 0]),
}


@lru_cache(maxsize=128)
def mesh(path, expected=None):
    raw = path.read_bytes()
    if expected and sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected original mesh: {path}")
    nv, nf = struct.unpack_from("<II", raw)
    p = np.frombuffer(raw, "<f4", count=nv * 3, offset=8).reshape(nv, 3)
    f = np.frombuffer(raw, "<u4", offset=8 + 12 * nv).reshape(nf, 3)
    return p, f


def camera(view, low, high, margin):
    direction, up = np.array(VIEWS[view], dtype=float)
    direction /= np.linalg.norm(direction)
    right = np.cross(up, direction)
    right /= np.linalg.norm(right)
    basis = np.array([right, -np.cross(direction, right)])
    extent = (high - low) * margin
    px_per_unit = min(np.array([WIDTH, HEIGHT]) / (2 * (abs(basis) @ extent)))
    return basis, px_per_unit


def mask(points, faces, center, basis, scale):
    screen = (
        np.einsum("ij,kj->ik", points - center, basis) * scale + [WIDTH / 2, HEIGHT / 2]
    ) * SAMPLE
    image = Image.new("1", (WIDTH * SAMPLE, HEIGHT * SAMPLE))
    draw = ImageDraw.Draw(image)
    for vertices in np.rint(screen[faces]).astype(int).reshape(-1, 6).tolist():
        draw.polygon(vertices, fill=1)
    return np.asarray(image)


def contour(region):
    return np.column_stack(np.where(region ^ binary_erosion(region)))


def measure(a, b):
    ca, cb = contour(a), contour(b)
    if not len(ca) or not len(cb):
        raise ValueError("Empty projected part at the selected teaching view")
    distances = [cKDTree(y).query(x)[0] for x, y in [(ca, cb), (cb, ca)]]
    side = int(distances[1].max() > distances[0].max())
    point = (ca, cb)[side][distances[side].argmax()]
    return dict(
        worstContourPx=round(float(distances[side].max() / SAMPLE), 2),
        worstPixelXY=(point[::-1] / SAMPLE).tolist(),
        changedAreaPct=round(float((a ^ b).sum() * 100 / (a | b).sum()), 3),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trials", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[4]
    args.destination.mkdir(parents=True, exist_ok=True)
    entries = {}
    cache = {}
    for path in sorted((repo / "experiments/ultrasound-sweep/cases").glob("*/consumer.json")):
        for row in json.loads(path.read_text())["consumers"]:
            if row.get("presentation") != "pathology-companion":
                continue
            scene = row["scene"]
            sources = {}
            for pin in row["pins"]:
                record = json.loads((repo / pin["record"]).read_text())
                rev = next(r for r in record["revisions"] if r["revisionId"] == pin["revision"])
                export = next(e for e in rev["exports"] if e["id"] == pin["export"])
                sources[pin["requirement"].removeprefix("part:")] = (export, repo / export["path"])
            target = scene.get("focusPart")
            framed = [
                mesh(p, e["sha256"])[0]
                for k, (e, p) in sources.items()
                if not target or k == target
            ]
            points = np.vstack(framed)
            low, high = points.min(0), points.max(0)
            # All members of these scenes share the same isotropic axis-aligned frame.
            center = (low + high) / 2
            for part, (export, original) in sources.items():
                digest = export["sha256"]
                points, faces = mesh(original, digest)
                lighter = args.trials / f"{digest}.mesh"
                trial_points, trial_faces = mesh(lighter)
                entry = entries.setdefault(
                    digest,
                    dict(
                        part=part,
                        original=export["path"],
                        sha256=digest,
                        faces=len(faces),
                        bytes=original.stat().st_size,
                        trialFaces=len(trial_faces),
                        trialBytes=lighter.stat().st_size,
                        trialSha256=sha256(lighter.read_bytes()).hexdigest(),
                        views=[],
                    ),
                )
                primary = scene["initialView"]
                for view in [primary, "oblique" if primary != "oblique" else "coronal"]:
                    basis, scale = camera(view, low, high, 1.15 if target else 0.56)
                    key = (digest, view, tuple(center), scale)
                    if key not in cache:
                        a = mask(points, faces, center, basis, scale)
                        b = mask(trial_points, trial_faces, center, basis, scale)
                        result = measure(a, b)
                        image = np.zeros((*a.shape, 3), dtype=np.uint8)
                        image[a & b] = [160, 160, 160]
                        image[a & ~b] = [255, 118, 70]
                        image[b & ~a] = [35, 190, 255]
                        filename = f"{len(cache):03d}-{part}-{view}.png"
                        Image.fromarray(image).resize(
                            (WIDTH, HEIGHT), Image.Resampling.LANCZOS
                        ).save(args.destination / filename)
                        cache[key] = dict(**result, overlay=filename)
                    entry["views"].append(
                        dict(case=row["case"], chapter=row["chapter"], view=view, **cache[key])
                    )
    (args.destination / "trials.json").write_text(
        json.dumps(list(entries.values()), indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
