"""Rebuild a fetal profile, posterior fluid pocket and amnion teaching window."""

import argparse
import json
import math
import runpy
import struct
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]
DONOR_RECORD = REPO / "models/pregnancy_first_ultrasound/asset.record.json"
DONOR_ASSET = "anatomy:authored:pregnancy-first"
DONOR_REVISION = "r01"
DONOR_SHA = {
    "fetus": "f4d9ccac105be229e2dcbf10e19f25f4b0c6b4011be48232b5cacf1e909bb23d",
    "amniotic-fluid": "bc73905abc1a2543bd6a63bfb65aa6634307b28ce442346056709ed787f4b16f",
}
BLENDER_BUILD = b"fab76e95306d"
MILLIMETRES_PER_UNIT = 1.5
NAPE_Z_MM = 22.6


def read_mesh(raw):
    n, f = struct.unpack_from("<2I", raw)
    indices_at = 8 + 12 * n
    if len(raw) != indices_at + 12 * f:
        raise ValueError("Invalid packed mesh length")
    points = np.frombuffer(raw, "<f4", 3 * n, 8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", 3 * f, indices_at).reshape(-1, 3)
    if not np.isfinite(points).all() or not len(faces) or faces.max() >= n:
        raise ValueError("Invalid packed mesh coordinates or indices")
    return points.astype("f8") * MILLIMETRES_PER_UNIT, faces


def mesh_bytes(points, faces):
    vertices = np.asarray(points / MILLIMETRES_PER_UNIT, dtype="<f4")
    triangles = np.asarray(faces, dtype="<u4")
    return (
        struct.pack("<2I", len(vertices), len(triangles)) + vertices.tobytes() + triangles.tobytes()
    )


def donors():
    record = single_asset(DONOR_RECORD)
    if record["assetId"] != DONOR_ASSET:
        raise ValueError("Wrong fetal donor package")
    (revision,) = [row for row in record["revisions"] if row["revisionId"] == DONOR_REVISION]
    frame = revision["frame"]
    if (
        frame["convention"] != "authored-sweep"
        or frame["case"] != "authored-pregnancy-12-weeks"
        or frame["millimetresPerUnit"] != MILLIMETRES_PER_UNIT
        or frame["axes"] != ["right-handed", "+X right", "+Y anterior", "+Z superior"]
    ):
        raise ValueError("Unexpected fetal donor frame")
    paths = {entry["id"]: entry for entry in revision["exports"]}
    answer = {}
    for name, expected in DONOR_SHA.items():
        export = paths[name]
        raw = (DONOR_RECORD.parent / export["localPath"]).read_bytes()
        if export["sha256"] != expected or sha256(raw).hexdigest() != expected:
            raise ValueError(f"Unexpected exact donor export: {name}")
        if len(raw) != export["bytes"]:
            raise ValueError(f"Unexpected donor size: {name}")
        answer[name] = raw
    return answer


def bvh(vertices, faces):
    return BVHTree.FromPolygons(vertices.tolist(), faces.tolist(), all_triangles=True)


def posterior(tree, x, z):
    hit, _, _, _ = tree.ray_cast((x, -80.0, z), (0.0, 1.0, 0.0))
    if hit is None:
        raise ValueError(f"Donor does not cover the requested patch at x={x:g}, z={z:g}")
    return float(hit.y)


def volume(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    return float(np.einsum("ij,ij->", a, np.cross(b, c)) / 6)


def window(tree, radii, layer, *, slices=64, intervals=28):
    """Loft two smoothly tapered material envelopes over the exact donor profile."""
    rx, rz = radii

    def point(theta, phi):
        # Use a spherical parameter in a warped sagittal-window footprint.
        x_unit = math.sin(theta) * math.cos(phi)
        z_unit = math.sin(theta) * math.sin(phi)
        height = math.cos(theta)
        x = rx * x_unit * (1 - 0.13 * z_unit) + 0.27 * z_unit
        z = NAPE_Z_MM + rz * z_unit
        y_profile = posterior(tree, x, z)
        return x, y_profile + layer(height, z_unit), z

    vertices = [point(0, 0)]
    for ring in range(1, intervals):
        vertices.extend(
            point(math.pi * ring / intervals, math.tau * side / slices) for side in range(slices)
        )
    vertices.append(point(math.pi, 0))

    def vertex(ring, side):
        return 1 + (ring - 1) * slices + side % slices

    triangles = []
    for side in range(slices):
        triangles.append((0, vertex(1, side), vertex(1, side + 1)))
        for ring in range(1, intervals - 1):
            a, b = vertex(ring, side), vertex(ring, side + 1)
            c, d = vertex(ring + 1, side), vertex(ring + 1, side + 1)
            triangles.extend(((a, c, b), (b, c, d)))
        triangles.append(
            (vertex(intervals - 1, side + 1), vertex(intervals - 1, side), len(vertices) - 1)
        )

    points = np.asarray(vertices)
    faces = np.asarray(triangles)
    if volume(points, faces) < 0:
        faces = faces[:, ::-1]
    return mesh_bytes(points, faces)


def audit_mesh(name, points, faces):
    edges = [(int(a), int(b)) for tri in faces for a, b in zip(tri, np.roll(tri, -1), strict=True)]
    oriented = Counter(edges)
    unique = {tuple(sorted(edge)) for edge in edges}
    if any(oriented[a, b] != 1 or oriented[b, a] != 1 for a, b in unique):
        raise ValueError(f"{name}: edge winding or closed-manifold check failed")
    neighbours = [set() for _ in points]
    for a, b in unique:
        neighbours[a].add(b)
        neighbours[b].add(a)
    connected = {0}
    pending = [0]
    while pending:
        new = neighbours[pending.pop()] - connected
        connected.update(new)
        pending.extend(new)
    euler = len(points) - len(unique) + len(faces)
    if len(connected) != len(points) or euler != 2 or volume(points, faces) <= 0:
        raise ValueError(f"{name}: expected one connected outward genus-zero shell")
    a, b, c = points[faces].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    if area.min() <= 1e-7:
        raise ValueError(f"{name}: degenerate triangle")
    tree = bvh(points, faces)
    if any(not set(faces[a]).intersection(faces[b]) for a, b in tree.overlap(tree) if a < b):
        raise ValueError(f"{name}: nonadjacent triangles cross")
    return tree, {
        "vertices": len(points),
        "triangles": len(faces),
        "euler": euler,
        "minFaceAreaMm2": float(area.min()),
        "signedVolumeMm3": volume(points, faces),
        "detectedNonadjacentSelfIntersections": 0,
    }


def audit_relationships(parts):
    _, fetus_tree = parts["fetal-profile"]
    fluid = parts["posterior-neck-fluid"]
    amnion = parts["amnion-window"]
    distances = []
    for name, inside in (("posterior-neck-fluid", True), ("amnion-window", False)):
        points, tree = parts[name]
        if tree.overlap(fetus_tree):
            raise ValueError(f"{name}: surface crosses fetal exterior")
        clearances = []
        for point in points:
            nearest, normal, _, distance = fetus_tree.find_nearest(point)
            signed = (point - np.asarray(nearest)).dot(np.asarray(normal))
            if signed == 0 or (signed < 0) != inside:
                raise ValueError(f"{name}: sample is on the wrong side of the fetal exterior")
            clearances.append(distance)
        distances.append(min(clearances))
    if distances[0] < 0.28 or distances[1] < 2.5 or fluid[1].overlap(amnion[1]):
        raise ValueError(
            f"Placement fails separation: fluid/skin {distances[0]:.3f} mm, "
            f"amnion/fetus {distances[1]:.3f} mm"
        )
    return {
        "fluidSkinMinSampledClearanceMm": distances[0],
        "amnionFetusMinSampledClearanceMm": distances[1],
        "crossingMeshPairCount": 0,
    }


def build(output):
    if bpy.app.build_hash != BLENDER_BUILD:
        raise ValueError(f"Use the pinned Blender build {BLENDER_BUILD.decode()}")
    source = donors()
    fetal = bvh(*read_mesh(source["fetus"]))
    cavity = bvh(*read_mesh(source["amniotic-fluid"]))
    payloads = {
        "fetal-profile": source["fetus"],
        # The broad curved pocket follows the nape with a skin clearance that
        # continues through its thin rim. This thickness is illustrative.
        "posterior-neck-fluid": window(
            fetal, (6.1, 7.1), lambda h, z: 1.22 + 1.85 * h**2 + (1.8 + 0.14 * z) * h
        ),
        "amnion-window": window(cavity, (10.1, 11.3), lambda h, _: 0.14 * h),
    }
    report = {"sourceSha256": DONOR_SHA, "exports": {}}
    parts = {}
    for part, raw in payloads.items():
        points, faces = read_mesh(raw)
        tree, result = audit_mesh(part, points, faces)
        parts[part] = points, tree
        report["exports"][part] = {
            "sha256": sha256(raw).hexdigest(),
            "bytes": len(raw),
            **result,
        }
    report["placementMm"] = audit_relationships(parts)
    amnion_points = parts["amnion-window"][0]
    membrane_depth = max(abs(y - posterior(cavity, x, z)) for x, y, z in amnion_points)
    if membrane_depth > 0.15:
        raise ValueError("Amnion window departs from the source cavity boundary")
    report["placementMm"]["amnionMaxPosteriorDonorDepartureMm"] = membrane_depth

    output.mkdir(parents=True)
    for part, raw in payloads.items():
        (output / f"{part}.mesh").write_bytes(raw)
    (output / "geometry.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="fresh replay output")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    build(args.output)


if __name__ == "__main__":
    main()
