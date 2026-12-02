"""Compare triangle crossings on every saved section plane of the pilot."""

import argparse
from pathlib import Path

import numpy as np

from delivery import read_poses
from verify_breast_contact import MAX_RESIDUAL_MM, load_packed_mesh, load_routes


def crossings(mesh, pose):
    vertices, triangles = mesh
    normal = np.cross(pose["width"], pose["beam"])
    signed = (vertices - pose["contact"]) @ normal
    side = signed[triangles] >= 0
    cut = triangles[side.any(axis=1) & ~side.all(axis=1)]
    start = cut.ravel()
    end = np.roll(cut, -1, axis=1).ravel()
    crosses = (signed[start] >= 0) != (signed[end] >= 0)
    a, b = start[crosses], end[crosses]
    fraction = signed[a] / (signed[a] - signed[b])
    return vertices[a] + fraction[:, None] * (vertices[b] - vertices[a])


def verify(baseline, decoded):
    for tour in load_routes(baseline):
        if tour["id"] not in MAX_RESIDUAL_MM:
            continue
        poses = read_poses(baseline / tour["assetRoot"] / "sweep.js")
        if len(poses) != 49:
            raise ValueError(f"Missing saved poses: {tour['id']}")
        count = 0
        for part, path in tour["meshPaths"].items():
            old = load_packed_mesh(baseline / path)
            new = load_packed_mesh(decoded / path)
            for index, pose in enumerate(poses):
                expected = crossings(old, pose)
                if not np.array_equal(expected, crossings(new, pose)):
                    raise ValueError(f"Section mismatch: {tour['id']} {part} frame {index}")
                count += len(expected)
        print(tour["id"], "49 saved planes;", count, "matching edge crossings")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("decoded", type=Path)
    args = parser.parse_args()
    verify(args.baseline, args.decoded)
