"""Verify shared lobe cuts, topology, and full projected coverage at 24 views per route."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from delivery import decode_mesh
from rebuild_shared import FOCUSED, ROOT, SURVEY, load_inputs, posed
from scipy.ndimage import binary_erosion, label
from scipy.spatial import cKDTree
from verify import cut_samples, raster, topology

from med_assets.artifacts import repo_file, verify_bytes, verify_payload


def openings(mask):
    regions, count = label(~mask, structure=np.ones((3, 3), dtype=int))
    return regions, set(range(1, count + 1)) - {regions[0, 0]}


def same_openings(baseline, candidate):
    """Require one overlapping background component per interior opening in each mask."""
    first, old = openings(baseline)
    second, new = openings(candidate)
    if len(old) != len(new):
        return False
    common = (first != 0) & (second != 0)
    pairs = np.unique(np.column_stack((first[common], second[common])), axis=0)
    matched = [(a, b) for a, b in pairs if a in old and b in new]
    return (
        len(matched) == len(old)
        and {a for a, _ in matched} == old
        and {b for _, b in matched} == new
    )


def bidirectional(first, second):
    return [
        float(cKDTree(source).query(query)[0].max())
        for source, query in ((first, second), (second, first))
    ]


def compare_views(stock, issued, candidate):
    world = [points[faces].astype(float) * 1.5 for points, faces in (stock, issued, candidate)]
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
            lower = np.floor(np.min([p.min((0, 1)) for p in projected], axis=0)) - 4
            upper = np.ceil(np.max([p.max((0, 1)) for p in projected], axis=0)) + 5
            masks = [raster(projection, lower, upper) for projection in projected]
            outline = [np.argwhere(mask & ~binary_erosion(mask)) for mask in masks]
            yield {
                "azimuthDeg": round(np.degrees(azimuth)),
                "elevationDeg": round(np.degrees(elevation)),
                "maximumDeparturePxVsStock": max(bidirectional(outline[0], outline[2])) / 4,
                "maximumDeparturePxVsIssued": max(bidirectional(outline[1], outline[2])) / 4,
                "differentSubpixelsVsIssued": int(np.count_nonzero(masks[1] != masks[2])),
                "openingsMatchStockAndIssued": all(
                    same_openings(mask, masks[2]) for mask in masks[:2]
                ),
            }


def unpack(path, pin):
    return decode_mesh(verify_bytes(path.read_bytes(), pin), str(path))


def assess(work, shared, legacy, candidate):
    controls = work / "controls"
    limits = legacy["limits"]
    results = {}
    focused = legacy["routes"][FOCUSED]
    focused_issued = unpack(controls / f"{FOCUSED}-issued.mesh", focused["candidate"])
    for route, spec in legacy["routes"].items():
        trial = posed(candidate, route)
        stock = unpack(controls / f"{route}-stock.mesh", spec["stock"])
        issued = unpack(controls / f"{route}-issued.mesh", spec["candidate"])
        control_topology = topology(*issued)
        if topology(*trial) != control_topology:
            raise ValueError(f"The issued lobe topology changed on {route}")
        views = list(compare_views(stock, issued, trial))
        if len(views) != 24 or any(
            max(row["maximumDeparturePxVsStock"], row["maximumDeparturePxVsIssued"])
            > limits["outlinePx"]
            or not row["openingsMatchStockAndIssued"]
            for row in views
        ):
            raise ValueError(f"A frozen lobe outline or opening changed on {route}")
        archive = spec["archive"]
        with ZipFile(verify_payload(repo_file(ROOT, archive["path"]), archive)) as bundle:
            poses = json.loads(verify_bytes(bundle.read("poses.json"), spec["poses"]))
        poses = poses["poses"] if isinstance(poses, dict) else poses
        cuts = {}
        for frame in spec["frames"]:
            samples = [cut_samples(mesh, poses[frame], spec) for mesh in (stock, trial)]
            distances = bidirectional(*samples)
            if max(distances) > limits["cutMm"]:
                raise ValueError(f"The saved lobe cut changed on {route} at frame {frame}")
            cuts[str(frame)] = {
                "samples": [len(sample) for sample in samples],
                "maxByDirectionMm": distances,
            }
        if route == SURVEY:
            frame = shared["negativeControlFrame"]
            control = cut_samples(posed(focused_issued, route), poses[frame], spec)
            baseline = cut_samples(stock, poses[frame], spec)
            distances = bidirectional(baseline, control)
            if max(distances) <= limits["cutMm"]:
                raise ValueError("The known unprotected survey cut unexpectedly passed")
            cuts[str(frame)]["unprotectedControlMaxMm"] = max(distances)
        results[route] = {"topology": control_topology, "cuts": cuts, "views": views}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="Complete shared lobe replay")
    args = parser.parse_args()
    shared, legacy = load_inputs()
    pin = shared["candidate"]
    candidate = unpack(args.work / "mammary-lobes.mesh", pin)
    if len(candidate[1]) != pin["triangles"] or len(candidate[1]) > legacy["limits"]["triangles"]:
        raise ValueError("The shared lobe candidate exceeds the reviewed triangle budget")
    results = assess(args.work, shared, legacy, candidate)
    (args.work / "verify.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
