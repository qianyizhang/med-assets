"""Check both left node assemblies against the unposed skin and tissue donors.

Run with Blender's Python using --background --python verify.py -- EXPORTS.
The six AssetKit closed-slicer checks independently qualify packed topology.
"""

import itertools
import json
import struct
import sys
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def geometry(path):
    raw = path.read_bytes()
    nv, nf = struct.unpack_from("<II", raw)
    points = [
        tuple(c * 1.5 for c in point) for point in struct.iter_unpack("<fff", raw[8 : 8 + nv * 12])
    ]
    faces = list(struct.iter_unpack("<III", raw[8 + nv * 12 :]))
    assert len(faces) == nf
    return points, faces, BVHTree.FromPolygons(points, faces, all_triangles=True)


def intersections(left, right):
    return len(left[2].overlap(right[2]))


def surface_distance(left, right):
    return min(right[2].find_nearest(v)[3] for v in left[0])


def ray_inside(point, tree, direction):
    """A ray starting inside a closed surface crosses it an odd number of times."""
    count = 0
    while True:
        hit, _, _, _ = tree.ray_cast(point, direction)
        if hit is None:
            return count % 2 == 1
        count += 1
        point = hit + direction * 0.0001


def closed_surface_samples(inner, outer):
    directions = [
        Vector(d).normalized() for d in ((1, 0.37, 0.61), (0.23, 1, 0.53), (0.79, 0.29, 1))
    ]
    bounds = [(min(axis), max(axis)) for axis in zip(*outer[0], strict=True)]
    inside = 0
    for vertex in inner[0]:
        if all(low <= value <= high for value, (low, high) in zip(vertex, bounds, strict=True)):
            # Three oblique rays resolve grazing triangle edges or vertices.
            inside += sum(ray_inside(Vector(vertex), outer[2], d) for d in directions) >= 2
    return inside, surface_distance(inner, outer)


def enclosed(inner, outer):
    inside, clearance = closed_surface_samples(inner, outer)
    return {
        "intersectingFaces": intersections(inner, outer),
        "sampledClearanceMm": clearance,
        "outsideVertices": len(inner[0]) - inside,
    }


def disjoint(first, second):
    inside_first, clearance_first = closed_surface_samples(first, second)
    inside_second, clearance_second = closed_surface_samples(second, first)
    return {
        "intersectingFaces": intersections(first, second),
        "sampledClearanceMm": min(clearance_first, clearance_second),
        "nestedVertices": inside_first + inside_second,
    }


def verify(exports):
    inputs = json.loads((HERE / "inputs.json").read_text())
    donors = {
        key: geometry(REPO / inputs[key]["path"])
        for key in ("torso", "pectoralis", "wall", "capsule", "hilum")
    }
    new = {path.stem: geometry(path) for path in sorted(exports.glob("*.mesh"))}
    if len(new) != 6:
        raise ValueError(f"Expected six trial meshes under {exports}")
    self_hits = {}
    for name, (_, faces, tree) in new.items():
        self_hits[name] = sum(
            i < j and not set(faces[i]).intersection(faces[j]) for i, j in tree.overlap(tree)
        )
    skin = {
        name: enclosed(part, donors["torso"])
        for name, part in (
            new | {"normal-capsule": donors["capsule"], "normal-hilum": donors["hilum"]}
        ).items()
    }
    contacts = {}
    common = {name: part for name, part in new.items() if "abnormal" not in name}
    hilar = {}
    for key, capsule, hilum in (
        ("abnormal", new["left-abnormal-capsule"], new["left-abnormal-hilum"]),
        ("normal", donors["capsule"], donors["hilum"]),
    ):
        hilar[key] = enclosed(hilum, capsule)
        for (a, first), (b, second) in itertools.combinations({**common, key: capsule}.items(), 2):
            contacts[f"{a}/{b}"] = disjoint(first, second)
    for key in ("pectoralis", "wall"):
        gland = new["left-extended-gland"]
        contacts[f"left-extended-gland/{key}"] = {
            "intersectingFaces": intersections(gland, donors[key]),
            "sampledClearanceMm": min(
                surface_distance(gland, donors[key]), surface_distance(donors[key], gland)
            ),
        }
    result = {"selfIntersections": self_hits, "skin": skin, "pairs": contacts, "hilum": hilar}
    print(json.dumps(result, indent=2), flush=True)
    if any(self_hits.values()) or any(
        v["intersectingFaces"]
        or v["sampledClearanceMm"] <= 0
        or v.get("outsideVertices", 0)
        or v.get("nestedVertices", 0)
        for v in (skin | contacts | hilar).values()
    ):
        raise ValueError("Geometry is not strictly separated or contained")


if __name__ == "__main__":
    verify(Path(sys.argv[sys.argv.index("--") + 1]))
