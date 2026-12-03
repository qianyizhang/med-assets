"""Sculpt a fusiform AAA and posterior mural thrombus on the governed s1233 screening trunk."""

import argparse
import hashlib
import json
import runpy
import struct
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = REPO / "models/aorta/exports/ultrasound-r01/aorta-screening.mesh"
SOURCE_SHA = "b86b0ddf676f06fdec365a92d569eaaec2947cb4dbb3fefd26f0e47faa7fed6d"
ORIGIN_MM = np.array([-215.611328125, -37.111328125, 41.20000076293945])
VOXEL_MM = 1.5
NAMES = ("aaa-outer-wall", "aaa-lumen", "mural-thrombus")
Z_LEVELS = np.r_[
    np.linspace(149, 156, 5)[:-1], np.linspace(156, 203, 35), np.linspace(203, 224, 10)[1:]
]
ANGLES = np.linspace(0, 2 * np.pi, 144, endpoint=False)
THROMBUS_STEPS = 22
ANGLE_STEPS = 40


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_mesh(path):
    data = path.read_bytes()
    count, faces = struct.unpack_from("<II", data)
    if len(data) != 8 + 12 * (count + faces):
        raise ValueError(f"Invalid packed mesh: {path}")
    points = np.frombuffer(data, "<f4", 3 * count, 8).reshape(-1, 3).astype(float)
    indices = np.frombuffer(data, "<u4", 3 * faces, 8 + 12 * count).reshape(-1, 3)
    return points * VOXEL_MM + ORIGIN_MM, indices


def segments(triangles, axis, plane):
    """Return exact straight segments from the packed triangle/plane intersections."""
    delta = triangles[:, :, axis] - plane
    mask = (delta.min(axis=1) < 0) & (delta.max(axis=1) >= 0)
    cuts = triangles[mask]
    start = delta[mask]
    end = np.roll(start, -1, axis=1)
    crossing = (start < 0) != (end < 0)
    a = cuts[crossing]
    b = np.roll(cuts, -1, axis=1)[crossing]
    t = start[crossing] / (start[crossing] - end[crossing])
    return (a + t[:, None] * (b - a)).reshape(-1, 2, 3)


def cross2(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def source_profiles(triangles):
    centers = []
    radii = []
    direction = np.column_stack((np.cos(ANGLES), np.sin(ANGLES)))[:, None, :]
    for z in Z_LEVELS:
        contour = segments(triangles, 2, z * VOXEL_MM + ORIGIN_MM[2])[..., :2]
        a, b = contour.transpose(1, 0, 2)
        edges = b - a
        center = np.average((a + b) / 2, weights=np.linalg.norm(edges, axis=1), axis=0)
        divisor = cross2(direction, edges)
        safe = np.where(abs(divisor) > 1e-9, divisor, np.nan)
        distance = cross2(a - center, edges) / safe
        position = cross2(a - center, direction) / safe
        valid = (position >= -1e-9) & (position <= 1 + 1e-9) & (distance > 0)
        if not valid.any(axis=1).all():
            raise ValueError(f"Source trunk does not enclose the radial origin at voxel z={z}")
        radii.append(np.where(valid, distance, np.inf).min(axis=1))
        centers.append(center)
    # Light fairing suppresses the donor tessellation without replacing its sectional profile.
    centers = fair(np.asarray(centers), 0)
    radii = fair(fair(np.asarray(radii), 0), 1)
    return centers, radii


def fair(array, axis):
    if axis == 0:
        padded = np.pad(array, ((2, 2), (0, 0)), mode="edge")
        return sum(w * padded[i : i + len(array)] for i, w in enumerate((1, 4, 6, 4, 1))) / 16
    return (
        sum(
            w * np.roll(array, step, axis=1)
            for step, w in zip(range(-2, 3), (1, 4, 6, 4, 1), strict=True)
        )
        / 16
    )


def bulge(z, start, stop, skew):
    t = np.clip((z - start) / (stop - start), 0, 1)
    return (4 * t * (1 - t)) ** 2.5 * (1 + skew * (1 - 2 * t))


def rings(centers, profiles):
    angular = np.r_[
        np.linspace(-1, 1, THROMBUS_STEPS + 1), np.zeros(ANGLE_STEPS - THROMBUS_STEPS - 1)
    ]
    outer = []
    cavity = []
    lumen = []
    for z, donor, donor_r in zip(Z_LEVELS, centers, profiles, strict=True):
        sw = bulge(z, 153, 208, 0.17)
        mt = bulge(z, 156, 203, 0.14)
        rear = 1.53 * np.pi + 0.09 * np.sin((z - 172) / 16)
        half_width = 1.57 + 0.18 * mt
        theta = np.r_[
            rear + half_width * angular[: THROMBUS_STEPS + 1],
            np.linspace(
                rear + half_width, rear + 2 * np.pi - half_width, ANGLE_STEPS - THROMBUS_STEPS + 1
            )[1:-1],
        ]
        angle = np.column_stack((np.cos(theta), np.sin(theta)))
        original_radius = np.interp(theta, ANGLES, donor_r, period=2 * np.pi)
        expansion = sw * (12.7 + 1.30 * np.cos(2 * theta - 0.46) + 0.55 * np.cos(3 * theta + 0.9))
        center = donor + sw * np.array([0.65 + 0.52 * mt, 8.5])
        outer_radius = original_radius + expansion
        cavity_radius = outer_radius - (1.45 + 0.50 * sw + 0.20 * sw * np.cos(theta + 1.0))
        scallop = (
            1
            + 0.08 * angular[: THROMBUS_STEPS + 1]
            + 0.047 * np.sin(3.2 * theta[: THROMBUS_STEPS + 1] + z / 8)
        )
        crescent = (
            0.79
            * cavity_radius[: THROMBUS_STEPS + 1]
            * mt
            * np.clip(np.cos(np.pi * angular[: THROMBUS_STEPS + 1] / 2), 0, 1) ** 1.75
            * scallop
        )
        crescent[[0, -1]] = 0
        lumen_radius = cavity_radius.copy()
        lumen_radius[: THROMBUS_STEPS + 1] -= crescent
        if lumen_radius.min() < 1.5:
            raise ValueError(f"Residual lumen folds through its radial origin at voxel z={z}")

        height = np.full(ANGLE_STEPS, z * VOXEL_MM + ORIGIN_MM[2])
        for profile, radius in (
            (outer, outer_radius),
            (cavity, cavity_radius),
            (lumen, lumen_radius),
        ):
            profile.append(np.column_stack((center + radius[:, None] * angle, height)))
    return np.asarray(outer), np.asarray(cavity), np.asarray(lumen)


class Surface:
    """Assemble tiled surfaces with shared vertices along the material interfaces."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.vertex_ids = {}

    def grid(self, points, *, reverse=False, periodic=True, station_offset=0):
        ids = np.empty(points.shape[:2], dtype=np.int32)
        for index in np.ndindex(ids.shape):
            point = tuple(points[index])
            if point not in self.vertex_ids:
                self.vertex_ids[point] = len(self.vertices)
                self.vertices.append(point)
            ids[index] = self.vertex_ids[point]
        rows, cols = ids.shape
        for row in range(rows - 1):
            for col in range(cols if periodic else cols - 1):
                nxt = (col + 1) % cols
                a, b = ids[row, col], ids[row, nxt]
                c, d = ids[row + 1, col], ids[row + 1, nxt]
                parity = (row + station_offset + col) % 2
                triangles = ((a, b, c), (b, d, c)) if parity else ((a, b, d), (a, d, c))
                for face in triangles:
                    if len(set(face)) == 3:
                        self.faces.append(face[::-1] if reverse else face)

    def mesh(self):
        return np.asarray(self.vertices), np.asarray(self.faces)


def sculpt(donor):
    outer, cavity, lumen = rings(*source_profiles(donor))
    wall = Surface()
    wall.grid(outer)
    wall.grid(cavity, reverse=True)
    wall.grid(np.array([cavity[0], outer[0]]))
    wall.grid(np.array([cavity[-1], outer[-1]]), reverse=True)
    channel = Surface()
    channel.grid(lumen)
    for end in (0, -1):
        end_ring = lumen[end]
        cap_center = np.broadcast_to(end_ring.mean(0), end_ring.shape)
        channel.grid(np.array([cap_center, end_ring]), reverse=end == -1)
    clot = Surface()
    region = np.flatnonzero((Z_LEVELS >= 156) & (Z_LEVELS <= 203))
    clot.grid(cavity[region, : THROMBUS_STEPS + 1], periodic=False, station_offset=region[0])
    clot.grid(
        lumen[region, : THROMBUS_STEPS + 1], reverse=True, periodic=False, station_offset=region[0]
    )
    return {
        name: surface.mesh() for name, surface in zip(NAMES, (wall, channel, clot), strict=True)
    }


def write_mesh(path, points, faces):
    points = ((points - ORIGIN_MM) / VOXEL_MM).astype("<f4")
    with path.open("xb") as handle:
        handle.write(struct.pack("<II", len(points), len(faces)))
        handle.write(points.tobytes())
        handle.write(faces.astype("<u4").tobytes())


def tree(points, faces):
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


def check_mesh(points, faces, surface):
    a, b, c = points[faces].transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    edges = np.column_stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()))
    undirected, inverse, counts = np.unique(
        np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    direction_sum = np.bincount(inverse, (edges[:, 1] > edges[:, 0]) * 2 - 1)
    if areas.min() < 1e-6 or not (counts == 2).all() or not (direction_sum == 0).all():
        raise ValueError(f"Open, inconsistently oriented, or degenerate surface: {surface}")
    neighbors = [set() for _ in points]
    for v1, v2 in undirected:
        neighbors[v1].add(v2)
        neighbors[v2].add(v1)
    visited = set()
    pending = {0}
    while pending:
        vertex = pending.pop()
        visited.add(vertex)
        pending.update(neighbors[vertex] - visited)
    if len(visited) != len(points):
        raise ValueError(f"Disconnected surface: {surface}")
    volume = np.einsum("ij,ij->", a, np.cross(b, c)) / 6
    bvh = tree(points, faces)
    intersections = sum(
        left < right and not set(faces[left]).intersection(faces[right])
        for left, right in bvh.overlap(bvh)
    )
    if intersections or volume <= 0 or not 1500 <= len(faces) <= 8000:
        raise ValueError(
            f"Invalid surface {surface}, volume={volume:.4f}, intersections={intersections}, triangles={len(faces)}"
        )
    return dict(
        vertices=len(points),
        triangles=len(faces),
        euler=len(points) - len(undirected) + len(faces),
        minimumFaceAreaMm2=float(areas.min()),
        volumeMm3=float(volume),
        components=1,
        nonadjacentIntersections=intersections,
    )


def check_interfaces(meshes):
    """Contact triangles share packed vertices. Other intersecting pairs are a defect."""
    from itertools import combinations

    results = {}
    for left, right in combinations(meshes, 2):
        a, fa = meshes[left]
        b, fb = meshes[right]
        overlap = tree(a, fa).overlap(tree(b, fb))
        unshared = sum(
            not set(map(tuple, a[fa[i]])).intersection(map(tuple, b[fb[j]])) for i, j in overlap
        )
        if unshared:
            raise ValueError(
                f"Unshared interpenetration between {left} and {right}: {unshared} pairs"
            )
        results[f"{left}/{right}"] = dict(
            contactTrianglePairs=len(overlap), unsharedIntersections=unshared
        )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path, help="Fresh output directory")
    parser.add_argument(
        "--trial", action="store_true", help="Build a candidate before recording export identities"
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if bpy.app.version != (5, 2, 3) or bpy.app.build_hash != b"fab76e95306d":
        raise ValueError(
            f"Expected Blender 5.2.3 LTS RC fab76e95306d, got {bpy.app.version} {bpy.app.build_hash}"
        )
    if sha(SOURCE) != SOURCE_SHA:
        raise ValueError("The governed aorta-screening export differs from its pinned identity")
    donor, faces = read_mesh(SOURCE)
    args.work.mkdir(parents=True)
    meshes = {}
    receipt = {"sourceSha256": SOURCE_SHA, "blender": bpy.app.version_string, "exports": {}}
    for name, (points, indices) in sculpt(donor[faces]).items():
        path = args.work / f"{name}.mesh"
        write_mesh(path, points, indices)
        meshes[name] = read_mesh(path)
        receipt["exports"][name] = {
            "sha256": sha(path),
            "bytes": path.stat().st_size,
            **check_mesh(*meshes[name], name),
        }
        print(name, receipt["exports"][name], flush=True)
    receipt["pairedInterfaces"] = check_interfaces(meshes)
    if not args.trial:
        expected = single_asset(HERE / "asset.record.json")["revisions"][0]["exports"]
        for row in expected:
            actual = receipt["exports"][row["id"]]
            if any(actual[field] != row[field] for field in ("sha256", "bytes", "triangles")):
                raise ValueError(f"Replayed {row['id']} differs from its pinned identity")
    (args.work / "geometry.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
