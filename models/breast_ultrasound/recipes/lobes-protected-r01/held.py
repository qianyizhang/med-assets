"""Replay the exact one-pass 0.18 mm control in the pinned Blender runtime."""

import argparse
import json
import runpy
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def components(points, faces):
    parents = list(range(len(points)))

    def find(index):
        while index != parents[index]:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for face in faces:
        a, b, c = map(find, face)
        parents[max(a, b)] = min(a, b)
        a = find(a)
        parents[max(a, c)] = min(a, c)
    labels = np.fromiter((find(i) for i in range(len(points))), dtype=int, count=len(points))
    return np.bincount(labels)[labels]


def protected_vertices(points, faces, spec, poses):
    face_edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    edges, counts = np.unique(np.sort(face_edges, axis=1), axis=0, return_counts=True)
    guarded = np.zeros(len(points), dtype=bool)
    guarded[edges[counts != 2].ravel()] = True
    guarded |= components(points, faces) <= 32
    for side in (-1, 1):
        selected = points[:, 0] * side > 0
        half = points[selected]
        guarded[selected] |= ((half == half.min(0)) | (half == half.max(0))).any(1)
    for frame in spec["frames"]:
        pose = poses[frame]
        offset = (points - pose["contact"]) * 1.5
        width, beam = np.asarray(pose["width"]), np.asarray(pose["beam"])
        lateral, depth, normal = np.einsum(
            "ij,kj->ki", offset, [width, beam, np.cross(width, beam)]
        )
        guarded |= (
            (abs(lateral) <= spec["fieldWidthMm"] / 2 + 1)
            & (depth >= -1)
            & (depth <= spec["sectorDepthMm"] + 1)
            & (abs(normal) <= 0.8)
        )
    locked_faces = guarded[faces].any(axis=1)
    guarded[faces[locked_faces].ravel()] = True
    return guarded, locked_faces


def build_control(source, spec, poses, simplify, oriented):
    packed, faces = source["points"].astype("<f4"), source["faces"]
    points, inverse = np.unique(packed, axis=0, return_inverse=True)
    mapped = inverse[faces]
    if not np.array_equal(points[mapped], packed[faces]):
        raise ValueError("Index compaction changed lobe coordinates")
    collapsed = (np.diff(np.sort(mapped, axis=1), axis=1) == 0).any(axis=1)
    a, b, c = packed[faces[collapsed]].astype(float).transpose(1, 0, 2)
    if np.any(np.cross(b - a, c - a) != 0):
        raise ValueError("Index compaction would remove part of the surface")
    mapped = mapped[~collapsed]
    _, unique = np.unique(np.sort(mapped, axis=1), axis=0, return_index=True)
    facets = mapped[np.sort(unique)]
    guarded, locked_faces = protected_vertices(points, facets, spec, poses)
    chosen, passes = simplify(points.astype(float) * 0.0015, facets, guarded)
    if set(map(tuple, oriented(facets[locked_faces]))) - set(map(tuple, chosen)):
        raise ValueError("The one-pass reduction changed frozen lobe facets")
    if passes != [spec["heldContractions"]]:
        raise ValueError("The one-pass reduction differs from its reviewed control")
    selected, reindex = np.unique(chosen, return_inverse=True)
    return (
        struct.pack("<2I", len(selected), len(chosen))
        + points[selected].astype("<f4").tobytes()
        + reindex.astype("<u4").tobytes()
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    inputs = json.loads((HERE / "inputs.json").read_bytes())
    shared = runpy.run_path(str(ROOT / inputs["heldReducer"]))
    simplify = shared["simplify"]
    simplify.__globals__.update(PASSES=1, MAX_EDGE_METRES=0.00018)
    for route, spec in inputs["routes"].items():
        poses = json.loads((args.work / f"{route}-poses.json").read_bytes())
        with np.load(args.work / f"{route}-stock.npz") as source:
            raw = build_control(source, spec, poses, simplify, shared["oriented"])
        with (args.work / f"{route}-held.mesh").open("xb") as output:
            output.write(raw)


if __name__ == "__main__":
    main()
