"""Rebuild the s1233 gallbladder cutaway and two authored calculus placements."""

import argparse
import json
import runpy
import struct
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

single_asset = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "src/med_assets/package_declarations.py")
)["single_asset"]

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = REPO / "models/gallbladder_s1233/exports/r01/gallbladder.mesh"
SOURCE_SHA = "81c30eed83a085371ec5ce2468743cf4197fc3d73753e1548203e1c0f61200b8"
# The existing donor is in a 1.5 mm RAS-aligned voxel grid.
GRID = {
    "case": "s1233",
    "shape": [265, 265, 401],
    "rasMmFromVoxel": [
        [1.5, 0.0, 0.0, -215.611328125],
        [0.0, 1.5, 0.0, -37.111328125],
        [0.0, 0.0, 1.5, 41.20000076293945],
        [0.0, 0.0, 0.0, 1.0],
    ],
}
ORIGIN = np.array(GRID["rasMmFromVoxel"])[:3, 3]
SPACING = 1.5
WALL_THICKNESS = 1.25
LUMEN_SEPARATION = 0.26
STONE_CLEARANCE = 0.26
GRAVITY = {"supine": (0, -1, 0), "decubitus": (-1, 0, 0)}
# Fraction along the donor's principal span, from the neck toward the fundus.
STATIONS = {"supine": (0.25, 0.32), "decubitus": (0.47, 0.55)}
PARTS = ("gallbladder-wall", "gallbladder-lumen", "calculus-supine", "calculus-decubitus")


def read_mesh(path):
    raw = path.read_bytes()
    npoints, nfaces = struct.unpack_from("<2I", raw)
    if len(raw) != 8 + 12 * (npoints + nfaces) or not npoints or not nfaces:
        raise ValueError(f"Incomplete packed mesh: {path}")
    xyz = np.frombuffer(raw, "<f4", count=3 * npoints, offset=8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", offset=8 + 12 * npoints).reshape(-1, 3)
    if not np.isfinite(xyz).all() or faces.max() >= npoints:
        raise ValueError(f"Invalid packed mesh: {path}")
    return xyz.astype(float) * SPACING + ORIGIN, faces.astype(int)


def write_mesh(path, points, faces):
    with path.open("xb") as stream:
        stream.write(struct.pack("<2I", len(points), len(faces)))
        stream.write(((points - ORIGIN) / SPACING).astype("<f4").tobytes())
        stream.write(faces.astype("<u4").tobytes())


def weld_source(points, faces):
    # The exact packed donor has a sub-micrometre near-coincident cluster.
    # Collapse only numerical splits before extrusion changes their normals.
    mesh = bmesh.new()
    vertices = [mesh.verts.new(point) for point in points]
    for face in faces:
        mesh.faces.new([vertices[index] for index in face])
    bmesh.ops.remove_doubles(mesh, verts=vertices, dist=0.001)
    mesh.verts.index_update()
    positions = np.array([tuple(vertex.co) for vertex in mesh.verts])
    triangles = np.array([[vertex.index for vertex in face.verts] for face in mesh.faces])
    mesh.free()
    return positions, triangles


def cross_normals(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.cross(b - a, c - a)


def unit(vector):
    return vector / np.linalg.norm(vector)


def face_tree(points, faces):
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


def interior_surfaces(points, faces, tree):
    normals = np.zeros_like(points)
    crosses = cross_normals(points, faces)
    for column in faces.T:
        np.add.at(normals, column, crosses)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    edges = np.unique(
        np.sort(np.concatenate((faces[:, :2], faces[:, 1:], faces[:, ::2])), axis=1), axis=0
    )
    a, b = edges.T
    for _ in range(3):
        weighted = normals * 3.0
        np.add.at(weighted, a, normals[b])
        np.add.at(weighted, b, normals[a])
        normals = weighted / np.linalg.norm(weighted, axis=1)[:, None]
    opposite = []
    for point, normal in zip(points, normals, strict=True):
        hit, _, _, _ = tree.ray_cast(point - 0.025 * normal, -normal)
        if hit is None:
            raise ValueError("An inward donor normal failed to reach the opposite surface")
        opposite.append(np.linalg.norm(point - hit))
    # Limit the inset where the donor narrows so the thin tip remains connected.
    thickness = np.minimum(WALL_THICKNESS, 0.22 * np.array(opposite))
    inside = points - normals * thickness[:, None]
    lumen = points - normals * (thickness + LUMEN_SEPARATION)[:, None]
    return inside, lumen


def longitudinal_frame(points):
    center = points.mean(axis=0)
    _, _, axes = np.linalg.svd(points - center, full_matrices=False)
    axis = axes[0]
    # In this donor the fundus lies toward the patient's right and anterior.
    return center, axis * np.sign(axis[0])


def window_field(points, center, longitudinal):
    local = points - center
    superior = np.array((0.0, 0.0, 1.0))
    section = unit(superior - longitudinal * (superior @ longitudinal))
    along = local @ longitudinal
    # A section normal almost along superior opens the broad body. The rising
    # end profile leaves both poles continuous as the opening approaches them.
    sections = local @ section - 0.2 - 14.0 * (along / np.max(np.abs(along))) ** 6
    sections[np.abs(sections) < 0.16] = 0
    return sections, section


def cutaway(outer, inner, faces, field):
    outer = list(outer)
    inner = list(inner)
    clipped_faces = []
    edge_cuts = {}

    for face in faces:
        polygon = []
        for start, end in zip(face, np.roll(face, -1), strict=True):
            a, b = field[start], field[end]
            if a <= 0:
                polygon.append(start)
            if a * b < 0:
                edge = tuple(sorted((start, end)))
                if edge not in edge_cuts:
                    amount = a / (a - b)
                    edge_cuts[edge] = len(outer)
                    outer.append(outer[start] + amount * (outer[end] - outer[start]))
                    inner.append(inner[start] + amount * (inner[end] - inner[start]))
                polygon.append(edge_cuts[edge])
        clipped_faces.extend(
            (polygon[0], a, b) for a, b in zip(polygon[1:-1], polygon[2:], strict=True)
        )

    used, mapped = np.unique(clipped_faces, return_inverse=True)
    triangles = mapped.reshape(-1, 3)
    counts = Counter(tuple(sorted((a, b))) for face in triangles for a, b in directed_edges(face))
    rim = [
        (a, b)
        for face in triangles
        for a, b in directed_edges(face)
        if counts[tuple(sorted((a, b)))] == 1
    ]
    boundary = dict(rim)
    if not boundary or {a for a, _ in rim} != {b for _, b in rim} or len(boundary) != len(rim):
        raise ValueError("The authored opening needs an unbranched rim")
    start = next(iter(boundary))
    end = boundary[start]
    loop_length = 1
    while end != start and loop_length <= len(rim):
        end = boundary[end]
        loop_length += 1
    if end != start or loop_length != len(rim):
        raise ValueError("The authored opening needs one simple rim loop")

    offset = len(used)
    bridges = [
        triangle for a, b in rim for triangle in ((b, a, a + offset), (b, a + offset, b + offset))
    ]
    vertices = np.concatenate((np.array(outer)[used], np.array(inner)[used]))
    wall = np.concatenate((triangles, triangles[:, ::-1] + offset, bridges))
    return vertices, wall, loop_length


def directed_edges(face):
    a, b, c = map(int, face)
    return (a, b), (b, c), (c, a)


def stone_form():
    longitude = 44
    latitude = 23
    phi = np.arange(longitude) * (2 * np.pi / longitude)
    rings = []
    for i in range(1, latitude):
        theta = i * np.pi / latitude
        xy = np.column_stack((np.cos(phi), np.sin(phi))) * np.sin(theta)
        rings.extend(np.column_stack((xy, np.full(longitude, np.cos(theta)))))
    directions = np.array([(0, 0, 1), *rings, (0, 0, -1)])
    x, y, z = directions.T
    # An eccentric stone with fused lobes, shallow depressions and broad
    # fracture-like facets softened at their transitions.
    radii = 4.65 * (
        1
        + 0.095 * x
        - 0.07 * y
        + 0.16 * x * y
        + 0.13 * (x**3 - 3 * x * y**2)
        + 0.11 * (3 * z * x**2 - z**3)
        + 0.025 * np.sin(9 * x + 4 * y) * np.cos(5 * z)
    )
    directions *= (1.05, 0.91, 0.86)
    planes = [
        ((0.25, -0.66, 0.71), 3.34),
        ((0.69, 0.62, 0.36), 3.94),
        ((-0.89, 0.33, -0.20), 3.40),
        ((-0.27, -0.39, -0.88), 3.00),
    ]
    for normal, depth in planes:
        limit = depth / np.maximum(directions @ unit(np.array(normal)), 0.06)
        radii = -np.logaddexp(-8 * radii, -8 * limit) / 8
    points = directions * radii[:, None]
    faces = []
    last = len(points) - 1
    for i in range(longitude):
        nxt = (i + 1) % longitude
        faces.append((0, 1 + i, 1 + nxt))
        for j in range(latitude - 2):
            a = 1 + j * longitude
            faces.extend(
                (
                    (a + i, a + longitude + i, a + longitude + nxt),
                    (a + i, a + longitude + nxt, a + nxt),
                )
            )
        faces.append((last, last - longitude + nxt, last - longitude + i))
    return points, np.array(faces)


def signed_clearance(tree, point):
    hit, normal, _, distance = tree.find_nearest(point)
    within = np.dot(point - hit, normal) < 0
    return distance if within else -distance


def seat_stone(lumen, tree, shape, direction, longitudinal, interval):
    # Search only for a rigid-body placement. No wall or stone shape changes
    # between postures. Radial shell intersections receive a separate check.
    axes = [np.arange(lo, hi + 0.4, 1.0) for lo, hi in zip(lumen.min(0), lumen.max(0), strict=True)]
    lattice = np.column_stack([axis.ravel() for axis in np.meshgrid(*axes, indexing="ij")])
    lo, hi = interval
    along = lattice @ longitudinal
    lattice = lattice[(lo <= along) & (along <= hi)]
    order = np.argsort(-(lattice @ direction), kind="stable")
    radius = np.linalg.norm(shape, axis=1)
    outer_samples = np.argsort(-radius, kind="stable")
    sample_shape = shape[outer_samples]
    center = next(
        point
        for point in lattice[order]
        if signed_clearance(tree, point) >= radius.min() + STONE_CLEARANCE
        and all(signed_clearance(tree, q) >= STONE_CLEARANCE for q in point + sample_shape)
    )
    # Move the selected seat to the dependent surface with measured clearance.
    for step in (0.5, 0.25, 0.125, 0.0625):
        trial = center + step * direction
        if all(signed_clearance(tree, q) >= STONE_CLEARANCE for q in trial + sample_shape):
            center = trial
    return center


def check(points, faces, part):
    areas = np.linalg.norm(cross_normals(points, faces), axis=1) * 0.5
    neighbors = Counter(edge for face in faces for edge in directed_edges(face))
    bad_edges = [edge for edge, n in neighbors.items() if n != 1 or neighbors[edge[::-1]] != 1]
    euler = len(points) - len(neighbors) // 2 + len(faces)
    visited = {int(faces[0, 0])}
    incident = {index: set() for index in range(len(points))}
    for a, b in neighbors:
        incident[a].add(b)
    queue = list(visited)
    for point in queue:
        new = incident[point] - visited
        visited.update(new)
        queue.extend(new)
    a, b, c = (points[faces] - points.mean(axis=0)).transpose(1, 0, 2)
    volume = float(np.einsum("ij,ij->", a, np.cross(b, c)) / 6)
    tree = face_tree(points, faces)
    members = [set(face) for face in faces]
    hits = sum(i < j and not (members[i] & members[j]) for i, j in tree.overlap(tree))
    # Shared edges and vertices are legitimate contacts. Shrinking each face
    # about its center reveals overlapping interiors between incident faces.
    corners = (points - points.mean(axis=0))[faces]
    shrunk = corners * 0.9999 + corners.mean(axis=1, keepdims=True) * 0.0001
    probe = face_tree(shrunk.reshape(-1, 3), np.arange(shrunk.size // 3).reshape(-1, 3))
    incident_hits = sum(i < j and bool(members[i] & members[j]) for i, j in probe.overlap(probe))
    if (
        hits
        or incident_hits
        or bad_edges
        or len(visited) != len(points)
        or euler != 2
        or volume <= 0
        or areas.min() <= 1e-5
        or not 1500 <= len(faces) <= 8000
    ):
        raise ValueError(
            f"{part}: invalid topology (intersections={hits + incident_hits}, directed edges={len(bad_edges)}, "
            f"connected vertices={len(visited)}/{len(points)}, Euler={euler}, "
            f"signed volume={volume}, minimum triangle area={areas.min()})"
        )
    return tree, {
        "triangles": len(faces),
        "vertices": len(points),
        "euler": euler,
        "signedVolumeMm3": volume,
        "minTriangleAreaMm2": float(areas.min()),
        "nonIncidentIntersections": hits,
        "incidentInteriorIntersections": incident_hits,
        "degenerateFaces": 0,
        "boundaryEdges": 0,
        "components": 1,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh output directory")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if bpy.app.build_hash != b"fab76e95306d":
        parser.error("Use Blender 5.2.3 LTS Release Candidate (fab76e95306d)")
    if sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("The hydrated governed s1233 donor differs from its recipe pin")
    owner = single_asset(SOURCE.parents[2] / "asset.record.json")
    (source,) = [
        row
        for rev in owner["revisions"]
        if rev["revisionId"] == "r01"
        for row in rev["exports"]
        if row["id"] == "gallbladder"
    ]
    if source["voxelGrid"] != GRID or source["sha256"] != SOURCE_SHA:
        raise ValueError("The s1233 donor pack/grid differs from its governed record")

    source_points, source_faces = read_mesh(SOURCE)
    donor, faces = weld_source(source_points, source_faces)
    donor_tree = face_tree(donor, faces)
    inside, lumen = interior_surfaces(donor, faces, donor_tree)
    host_center, longitudinal = longitudinal_frame(donor)
    field, view = window_field(donor, host_center, longitudinal)
    wall, wall_faces, rim_vertices = cutaway(donor, inside, faces, field)
    lumen_tree = face_tree(lumen, faces)
    stone, stone_faces = stone_form()
    rotated = stone @ np.array(
        ((0.50, -0.8660254037844386, 0), (0.8660254037844386, 0.50, 0), (0, 0, 1))
    )
    projected = donor @ longitudinal
    seats = {}
    for state, shape in (("supine", stone), ("decubitus", rotated)):
        interval = projected.min() + np.array(STATIONS[state]) * np.ptp(projected)
        seats[state] = seat_stone(
            lumen, lumen_tree, shape, np.array(GRAVITY[state]), longitudinal, interval
        )
    supine, rolled = seats.values()
    if np.linalg.norm(supine - rolled) < 7:
        raise ValueError(f"Dependent positions must be visibly distinct: {supine} / {rolled}")
    parts = dict(
        zip(
            PARTS,
            (
                (wall, wall_faces),
                (lumen, faces),
                (stone + supine, stone_faces),
                (rotated + rolled, stone_faces),
            ),
            strict=True,
        )
    )

    args.output.mkdir(parents=True)
    receipt = {
        "donorSha256": SOURCE_SHA,
        "voxelGrid": GRID,
        "windowDirectionRas": view.tolist(),
        "rimVertices": rim_vertices,
        "donorVerticesWelded": len(source_points) - len(donor),
        "exports": {},
    }
    trees = {}
    for part, (points, triangles) in parts.items():
        output = args.output / f"{part}.mesh"
        write_mesh(output, points, triangles)
        decoded = read_mesh(output)
        tree, stats = check(*decoded, part)
        trees[part] = tree
        receipt["exports"][part] = {
            "sha256": sha256(output.read_bytes()).hexdigest(),
            "bytes": output.stat().st_size,
            **stats,
        }
    wall_tree, lumen_tree = (trees[part] for part in PARTS[:2])
    if donor_tree.overlap(lumen_tree):
        raise ValueError("The lumen crosses the governed exterior reference")
    if wall_tree.overlap(lumen_tree):
        raise ValueError("The lumen crosses the cutaway wall")
    clearance = min(
        wall_tree.find_nearest(p)[3] for p in read_mesh(args.output / f"{PARTS[1]}.mesh")[0]
    )
    receipt["wallToLumenVertexClearanceMm"] = clearance
    receipt["motionDistanceMm"] = float(np.linalg.norm(supine - rolled))
    for part, center, gravity in zip(PARTS[2:], (supine, rolled), GRAVITY.values(), strict=True):
        points, _ = read_mesh(args.output / f"{part}.mesh")
        nearest = min(signed_clearance(lumen_tree, p) for p in points)
        if wall_tree.overlap(trees[part]) or lumen_tree.overlap(trees[part]) or nearest < 0.15:
            raise ValueError(f"{part} crosses its host or lacks lumen clearance: {nearest}")
        receipt["exports"][part].update(
            centerRasMm=center.tolist(),
            gravityRas=gravity,
            stationFractionFromNeck=float(
                (center @ longitudinal - projected.min()) / np.ptp(projected)
            ),
            minimumLumenVertexClearanceMm=nearest,
        )
    record = single_asset(HERE / "asset.record.json")
    for export in record["revisions"][0]["exports"]:
        replay = receipt["exports"][export["id"]]
        if any(replay[key] != export[key] for key in ("sha256", "bytes", "triangles")):
            raise ValueError(f"Replayed bytes differ from the owner record: {export['id']}")
    (args.output / "geometry.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
