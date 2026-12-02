"""Freeze the exact native half-label cuts and B5 inputs before fitting."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import runpy
import sys

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from build_abdomen import PINS
from build_study import AFFINE, SHAPE, volume
from delivery import read_poses
from geometry import LENS_RADIUS_MM, SECTOR_HALF_ANGLE_DEG

HERE = Path(__file__).resolve().parent
ARTIFACTS = HERE.parents[1]
B5 = ARTIFACTS / "ultrasound-wave5-b5-production"
LEGACY = ARTIFACTS / "ultrasound-wave5-liver-context-review"
PLAYER = B5 / "portable/ultrasound-player"
SEAL = "a4727974c9488375771af95489f22f356db658e793721b8a99848a0ff0d60b64"
PREFIX = "/ultrasound-player/"
FIT_PARAMS = {
    "protectionFullRadiusMm": 2.25,
    "protectionFadeRadiusMm": 6.0,
    "kidneyBlending": "preserve local donor support at the two sector bands and verify the separate upper-40-percent renal band",
    "baseGaussianSigmaMm": [1.4, 1.4, 1.65],
    "nominalOccupancyContour": 0.475,
    "meshTriangleTarget": 42000,
    "componentP95MaximumMm": 3.0,
    "minimumMeaningfulContourLengthMm": 1.5,
    "maximumLengthErrorMm": 10.0,
    "allowedRelativeLengthError": 0.15,
}


def legacy():
    sys.path.append(str(LEGACY))
    return runpy.run_path(str(LEGACY / "measure-context.py"))


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def check_routes(routes, path):
    raw = (PLAYER / path).read_bytes()
    assert identity(raw) == {key: routes[PREFIX + path][key] for key in ("bytes", "sha256")}, path
    return raw


def read_b5():
    manifest = (B5 / "packed/release/manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == SEAL
    routes = json.loads(manifest)["routes"]
    declaration = check_routes(routes, "abdomen-tours.js")
    tours = json.loads(declaration.decode().strip().removeprefix("const abdomenTours = ").removesuffix(";"))
    tour = next(row for row in tours if row["id"] == "kidney-right")
    assert tour["meshSha256"]["liver"] == "27862cad9d34d1d7a7b86a1ce8d92014f5d7db534788c45cb4ef9fd1cce20089"
    assert tour["meshSha256"]["kidney_right"] == "1b6ac9eed1ae01c2fdff12d203dd82b00dea06f76ffe379be71468eaa7681208"
    assert [stop["frame"] for stop in tour["keyframes"]] == [12, 48]
    return routes, tour


def _clip_segment(segment, uv, depth):
    a, b = uv
    d = b - a
    aq = float(d @ d)
    if aq < 1e-20:
        return []
    half_tan = math.tan(math.radians(SECTOR_HALF_ANGLE_DEG))
    cuts = [0.0, 1.0]
    for sx in (-1, 1):
        dt = sx * d[0] - half_tan * d[1]
        if abs(dt) > 1e-14:
            cuts.append((half_tan * a[1] - sx * a[0]) / dt)
    for radius in (LENS_RADIUS_MM, LENS_RADIUS_MM + depth):
        bq = float(2 * (a @ d))
        discriminant = bq**2 - 4 * aq * (float(a @ a) - radius**2)
        if discriminant > 0:
            cuts.extend((-bq + sign * math.sqrt(discriminant)) / (2 * aq) for sign in (-1, 1))
    knots = sorted(t for t in cuts if 0 <= t <= 1)
    result = []
    for start, end in zip(knots[:-1], knots[1:]):
        if end - start < 1e-10:
            continue
        x, y = a + d * ((start + end) / 2)
        r = math.hypot(x, y)
        if LENS_RADIUS_MM <= r <= LENS_RADIUS_MM + depth and abs(x) <= half_tan * y:
            direction = segment[1] - segment[0]
            result.append(np.stack((segment[0] + start * direction, segment[0] + end * direction)))
    return result


def components(helper, surface, pose, depth):
    geo = helper["GEO"]
    center = geo["ras"](np.array(pose["contact"]))
    width, beam = (np.array(pose[key]) for key in ("width", "beam"))
    cut = geo["cut"](surface, center, np.cross(width, beam))
    relative = cut - center
    uv = np.stack((relative @ width, relative @ beam + LENS_RADIUS_MM), axis=-1)
    clipped = [piece for seg, dims in zip(cut, uv, strict=True) for piece in _clip_segment(seg, dims, depth)]
    if not clipped:
        return []
    clipped = np.asarray(clipped)
    points, indices = np.unique(clipped.reshape(-1, 3).round(7), axis=0, return_inverse=True)
    edges = indices.reshape(-1, 2)
    adjacency = coo_matrix((np.ones(len(edges)), edges.T), shape=(len(points), len(points)))
    _, labels = connected_components(adjacency, directed=False)
    combined = sorted((clipped[labels[edges[:, 0]] == label] for label in np.unique(labels)), key=lambda blob: -float(lengths(blob).sum()))
    return combined


def lengths(segments):
    return np.linalg.norm(segments[:, 1] - segments[:, 0], axis=1)


def samples(segments, step=0.375):
    counts = np.maximum(1, np.ceil(lengths(segments) / step).astype(int))
    return np.concatenate([p0 + ((np.arange(n) + 0.5) / n)[:, None] * (p1 - p0)
                           for (p0, p1), n in zip(segments, counts, strict=True)])


def describe(segments):
    pts = np.asarray(segments).reshape(-1, 3)
    return {"lengthMm": float(lengths(segments).sum()), "boundsRasMm": [pts.min(0).tolist(), pts.max(0).tolist()],
            "centroidRasMm": np.average(np.mean(segments, axis=1), axis=0, weights=lengths(segments)).tolist(),
            "segmentCount": len(segments), "segmentsRasMm": np.asarray(segments).tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    args = parser.parse_args()
    helper = legacy()
    routes, tour = read_b5()
    pose_path = tour["assetRoot"] + "sweep.js"
    checked_poses = check_routes(routes, pose_path)
    poses = read_poses(PLAYER / pose_path)
    mask_path = args.case / "segmentations/liver.nii.gz"
    liver_mask = volume(mask_path, PINS["liver"], "u1")
    ids, count = ndimage.label(liver_mask)
    component_sizes = np.sort(np.bincount(ids.ravel())[1:])[::-1]
    source_v, source_f = helper["source_half_label"](mask_path)
    stock_v, stock_f = helper["decoded"](PLAYER / tour["meshPaths"]["liver"], tour["meshSha256"]["liver"])
    cuts = {}
    for frame in (12, 48):
        source = source_v[source_f]
        raw = components(helper, source, poses[frame], tour["sectorDepthMm"])
        stock = stock_v[stock_f]
        stock_components = components(helper, stock, poses[frame], tour["sectorDepthMm"])
        cuts[str(frame)] = {
            "pose": poses[frame],
            "native": [describe(group) for group in raw],
            "stock": [describe(group) for group in stock_components],
            "historicMetric": helper["compare_sections"](
                helper["sector_cut"](source, poses[frame], tour["sectorDepthMm"]),
                helper["sector_cut"](stock, poses[frame], tour["sectorDepthMm"]),
            ),
        }
    report = {
        "baseSeal": SEAL, "posePath": pose_path, "pose": identity(checked_poses), "tour": tour,
        "liverMask": identity(mask_path.read_bytes()), "renalMaskSha256": PINS["kidney_right"],
        "affine": AFFINE.tolist(), "gridShape": list(SHAPE),
        "mask6ConnectedComponents": int(count), "maskComponentVoxels": component_sizes.tolist(),
        "nativeHalfLabel": {"vertices": len(source_v), "triangles": len(source_f),
                            "sha256": sha256(source_v.astype("<f8").tobytes() + source_f.astype("<u4").tobytes()).hexdigest()},
        "legacyFreeze": identity((LEGACY / "frozen.json").read_bytes()), "fitParameters": FIT_PARAMS,
        "frameSections": cuts,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

