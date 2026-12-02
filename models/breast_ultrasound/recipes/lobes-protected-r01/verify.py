"""Compare the exact lobes with held and stock masks and the four saved cuts."""

import argparse
import json
from pathlib import Path

import numpy as np
from build_breast import slice_segments
from delivery import decode_mesh
from med_assets.artifacts import verify_bytes
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent


def raster(triangles, lower, upper):
    bitmap = Image.new("1", tuple((upper - lower).astype(int)))
    draw = ImageDraw.Draw(bitmap)
    for triangle in np.rint(triangles - lower).astype(int).tolist():
        draw.polygon(list(map(tuple, triangle)), fill=1)
    return np.asarray(bitmap)


def views(meshes):
    world = [points[faces].astype(float) * 1.5 for points, faces in meshes]
    results = []
    for azimuth in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        for elevation in (0, np.pi / 6):
            basis = np.array(
                [
                    [-np.sin(azimuth), np.cos(azimuth), 0],
                    [
                        -np.cos(azimuth) * np.sin(elevation),
                        -np.sin(azimuth) * np.sin(elevation),
                        np.cos(elevation),
                    ],
                ]
            )
            projected = [np.einsum("tvi,ji->tvj", triangles, basis) * 12 for triangles in world]
            stock, held, trial = projected
            minimum = [p.min((0, 1)) for p in projected]
            maximum = [p.max((0, 1)) for p in projected]
            lower = np.floor(np.min(minimum, axis=0)) - 4
            upper = np.ceil(np.max(maximum, axis=0)) + 5
            held_mask, final_mask = (raster(p, lower, upper) for p in (held, trial))
            changed = int(np.count_nonzero(held_mask != final_mask))
            # Stock comparison uses the original two-mesh raster origin and outline metric.
            lower = np.floor(np.minimum(minimum[0], minimum[2])) - 4
            upper = np.ceil(np.maximum(maximum[0], maximum[2])) + 5
            outline = []
            for projection in (stock, trial):
                mask = raster(projection, lower, upper)
                outline.append(np.argwhere(mask & ~binary_erosion(mask)))
            a, b = outline
            departure = max(cKDTree(a).query(b)[0].max(), cKDTree(b).query(a)[0].max()) / 4
            results.append(
                {
                    "azimuthDeg": round(np.degrees(azimuth)),
                    "elevationDeg": round(np.degrees(elevation)),
                    "differentSubpixelsVsHeld": changed,
                    "maximumDeparturePxVsStock": float(departure),
                }
            )
    return results


def cut_samples(mesh, pose, spec):
    segments = slice_segments(
        mesh, *(np.asarray(pose[key]) for key in ("contact", "width", "beam"))
    )
    fractions = np.linspace(0, 1, 60)
    samples = segments[:, :1] + np.diff(segments, axis=1) * fractions[None, :, None]
    points = samples.reshape(-1, 2)
    horizontal, depth = points.T
    return points[
        (np.abs(horizontal) <= spec["fieldWidthMm"] / 2)
        & (depth >= 0)
        & (depth <= spec["sectorDepthMm"])
    ]


def topology(points, faces):
    links = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    edges, inverse, count = np.unique(
        np.sort(links, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    winding = np.bincount(inverse, np.where(links[:, 0] < links[:, 1], 1.0, -1.0))
    graph = coo_array((np.ones(len(edges)), edges.T), shape=(len(points), len(points))).tocsr()
    _, labels = connected_components(graph, directed=False)
    vertices = np.bincount(labels)
    edge_count = np.bincount(labels[edges[:, 0]], minlength=len(vertices))
    face_count = np.bincount(labels[faces[:, 0]], minlength=len(vertices))
    a, b, c = points[faces].astype(float).transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    return {
        "components": len(vertices),
        "euler": sorted((vertices - edge_count + face_count).tolist()),
        "degenerateFaces": int(np.count_nonzero(areas < 1e-10)),
        "nonTwoUseEdges": int(np.count_nonzero(count != 2)),
        "nonManifoldEdges": int(np.count_nonzero(count > 2)),
        "inconsistentWindingEdges": int(np.count_nonzero(winding[count == 2])),
    }


def verify(work, route, spec, limits):
    names = (f"{route}-stock.mesh", f"{route}-held.mesh", f"{spec['revision']}/mammary-lobes.mesh")
    stock, held, final = [
        decode_mesh(verify_bytes((work / name).read_bytes(), spec[claim]), name)
        for name, claim in zip(names, ("stock", "held", "candidate"), strict=True)
    ]
    if len(final[1]) > limits["triangles"] or (work / names[-1]).stat().st_size > limits["bytes"]:
        raise ValueError("A reviewed lobe package exceeds its hard budget")
    compared = views((stock, held, final))
    if len(compared) != 24 or any(row["differentSubpixelsVsHeld"] for row in compared):
        raise ValueError(f"Full projected coverage, including holes, changed for {route}")
    departure = max(row["maximumDeparturePxVsStock"] for row in compared)
    if departure != spec["stockOutlineDeparturePx"] or departure > limits["outlinePx"]:
        raise ValueError(f"The stock outline comparison failed for {route}: {departure}")
    poses = json.loads((work / f"{route}-poses.json").read_bytes())
    cuts = {}
    for frame in spec["frames"]:
        a, b = (cut_samples(mesh, poses[frame], spec) for mesh in (stock, final))
        distances = [
            float(cKDTree(source).query(query)[0].max()) for source, query in ((a, b), (b, a))
        ]
        if [len(a), len(b)] != spec["cutCounts"][str(frame)] or max(distances) > limits["cutMm"]:
            raise ValueError(f"The saved cut comparison failed for {route} at {frame}")
        cuts[frame] = {"samples": [len(a), len(b)], "maxByDirectionMm": distances}
    original, reduced = topology(*held), topology(*final)
    if reduced != original or reduced["degenerateFaces"] != 0:
        raise ValueError(f"Retained indexed topology or degeneracy changed for {route}")
    return {"views": compared, "cuts": cuts, "topology": reduced}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--work", type=Path, required=True, help="Existing complete replay from rebuild.py"
    )
    args = parser.parse_args()
    document = json.loads((HERE / "inputs.json").read_bytes())
    results = {
        route: verify(args.work, route, spec, document["limits"])
        for route, spec in document["routes"].items()
    }
    (args.work / "verify.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
