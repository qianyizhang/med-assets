"""Apply the accepted indexed contraction with a native-storage face-area guard."""

import json
import math
import runpy
import struct
import sys
from hashlib import sha256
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
    protected, output = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    rules = INPUTS["reduction"]
    if sha256(protected.read_bytes()).hexdigest() != rules["protectedInputSha256"]:
        raise ValueError("Reduction requires the exact source index and bilateral protection")
    with np.load(protected, allow_pickle=False) as payload:
        points, faces = payload["vertices"], payload["faces"]
        locked, guard = payload["locked"], payload["protectedFaces"]
    # Preserve the metre conversion used by the accepted Blender trial.
    voxel_metres = INPUTS["voxelMm"] / 1000
    stored = points.astype("<f4").astype("f8")
    reduced, collapses = contract(stored * voxel_metres, faces, locked, stored.tolist(), rules)
    if not set(map(tuple, oriented(guard))).issubset(map(tuple, reduced)):
        raise ValueError("The contraction changed a protected oriented triangle")
    used, inverse = np.unique(reduced, return_inverse=True)
    data = (
        struct.pack("<II", len(used), len(reduced))
        + points[used].astype("<f4").tobytes()
        + inverse.astype("<u4").tobytes()
    )
    expected = INPUTS["candidate"]
    if {
        "sha256": sha256(data).hexdigest(),
        "bytes": len(data),
        "triangles": len(reduced),
    } != expected:
        raise ValueError("The packed reduction differs from the reviewed export")
    with output.open("xb") as stream:
        stream.write(data)
    print(json.dumps({"candidate": expected, "collapsesByPass": collapses}, indent=2))


if __name__ == "__main__":
    main()
