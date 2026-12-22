"""Contract unprotected neck triangles in native stored coordinates."""

import json
import math
import runpy
import struct
import sys
from pathlib import Path

import bmesh
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
# Blender's embedded Python ignores the scientific runner's module path.
geometry = runpy.run_path(str(HERE.parents[3] / "src/med_assets/triangle_geometry.py"))
neighbors, oriented, preserves_faces = (
    geometry[name] for name in ("neighbors", "oriented", "preserves_faces")
)
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def preserves_packed_faces(keep, remove, stored, source_index, face_cosine):
    for face in remove.link_faces:
        if keep in face.verts:
            continue
        # Geometry is checked in Blender metres. Packing retains the source voxel
        # coordinates, so the prospective face must also have area in that space.
        p, q, r = (stored[(keep if v == remove else v)[source_index]] for v in face.verts)
        ax, ay, az = (q[i] - p[i] for i in range(3))
        bx, by, bz = (r[i] - p[i] for i in range(3))
        if ay * bz == az * by and az * bx == ax * bz and ax * by == ay * bx:
            return False
    return preserves_faces(keep, remove, face_cosine)


def contract(positions, triangles, locked, stored, rules):
    """Reuse the navigation trial's ordered manifold contraction with the packed-area guard."""
    mesh = bmesh.new()
    tag = mesh.verts.layers.int.new("source_index")
    vertices = []
    for index, point in enumerate(positions):
        vertex = mesh.verts.new(Vector(point))
        vertex[tag] = index
        vertices.append(vertex)
    for face in triangles:
        mesh.faces.new([vertices[index] for index in face])

    collapses = []
    max_edge = rules["maximumCollapseEdgeMm"] * 0.001
    face_cosine = math.cos(math.radians(rules["maxFaceTurnDeg"]))
    for _ in range(rules["passes"]):
        mesh.normal_update()
        options = []
        for edge in mesh.edges:
            a, b = sorted(edge.verts, key=lambda vertex: vertex[tag])
            if locked[a[tag]] or locked[b[tag]] or not edge.is_manifold:
                continue
            length = edge.calc_length()
            if length <= max_edge:
                options.append((length, a[tag], b[tag], edge, a, b))

        mapping = {}
        occupied = set()
        for _, _, _, edge, a, b in sorted(options):
            if a in occupied or b in occupied:
                continue
            opposite = {
                vertex for face in edge.link_faces for vertex in face.verts if vertex not in (a, b)
            }
            a_neighbors, b_neighbors = neighbors(a), neighbors(b)
            if len(opposite) != 2 or a_neighbors & b_neighbors != opposite:
                continue
            keep, remove = a, b
            if not preserves_packed_faces(keep, remove, stored, tag, face_cosine):
                keep, remove = b, a
                if not preserves_packed_faces(keep, remove, stored, tag, face_cosine):
                    continue
            mapping[remove] = keep
            occupied.update(a_neighbors | b_neighbors | {a, b})
        collapses.append(len(mapping))
        bmesh.ops.weld_verts(mesh, targetmap=mapping)

    result = np.array([[vertex[tag] for vertex in face.verts] for face in mesh.faces])
    mesh.free()
    if len(result) != len(triangles) - 2 * sum(collapses):
        raise ValueError("An edge contraction removed an unexpected number of triangles")
    return oriented(result), collapses


def main():
    source, poses, output = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    raw = source.read_bytes()
    vertex_count, face_count = struct.unpack_from("<II", raw)
    vertices = np.frombuffer(raw, "<f4", 3 * vertex_count, 8).reshape(-1, 3).astype(float)
    faces = np.frombuffer(raw, "<u4", offset=8 + 12 * vertex_count).reshape(-1, 3)
    if len(faces) != face_count:
        raise ValueError("Neck control triangle count differs from its header")
    rules = INPUTS["reduction"]
    points = []
    for frames in json.loads(poses.read_bytes()).values():
        for frame in frames[::3]:
            points.append(frame["contact"])
    guard = ((vertices == vertices.min(0)) | (vertices == vertices.max(0))).any(1)
    for contact in points:
        guard |= ((vertices - np.array(contact)) ** 2).sum(1) < 24**2
    edges, counts = np.unique(
        np.sort(faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1), axis=0, return_counts=True
    )
    guard[edges[counts != 2].ravel()] = True
    guard[faces[guard[faces].any(1)].ravel()] = True
    reduced, passes = contract(vertices * 0.0015, faces, guard, vertices.tolist(), rules)
    used, packed_faces = np.unique(reduced, return_inverse=True)
    raw = (
        struct.pack("<II", len(used), len(reduced))
        + vertices[used].astype("<f4").tobytes()
        + packed_faces.astype("<u4").tobytes()
    )
    output.write_bytes(raw)
    print("triangles", len(reduced), "bytes", len(raw), "collapses", passes)


if __name__ == "__main__":
    main()
