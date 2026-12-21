"""Hydrated topology check for a packed mesh used by a live section slicer."""

import struct

from .sweep import validate_mesh


def validate_closed_slicer_mesh(raw: bytes, path: str) -> None:
    """Require a closed manifold in both the stored and exactly welded topology."""
    validate_mesh(raw, path)
    vertex_count, _ = struct.unpack_from("<2I", raw)
    data = memoryview(raw)
    indices_at = 8 + 12 * vertex_count
    points = list(struct.iter_unpack("<3f", data[8:indices_at]))
    welded = {}
    vertex_ids = [welded.setdefault(point, index) for index, point in enumerate(points)]
    links = {}
    for face in struct.iter_unpack("<3I", data[indices_at:]):
        a, b, c = (vertex_ids[index] for index in face)
        ax, ay, az = points[a]
        bx, by, bz = points[b]
        cx, cy, cz = points[c]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        if (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) == (0, 0, 0):
            raise ValueError(f"Degenerate slicer triangle: {path}")
        for vertex, left, right in ((a, b, c), (b, c, a), (c, a, b)):
            fan = links.setdefault(vertex, {})
            if left in fan:
                raise ValueError(f"Nonmanifold or inconsistently wound slicer edge: {path}")
            fan[left] = right

    # Each vertex link must be a single cycle. Edge counts alone miss touching shells.
    for fan in links.values():
        if fan.keys() != set(fan.values()):
            raise ValueError(f"Open or nonmanifold slicer edge: {path}")
        start = next(iter(fan))
        neighbor, size = fan[start], 1
        while neighbor != start:
            neighbor = fan[neighbor]
            size += 1
        if size != len(fan):
            raise ValueError(f"Disconnected slicer vertex fan: {path}")

    # prepareMeshShell consumes the original indices. Its fans cannot be empty
    # or span a seam held together only by coincident positions. Once the welded
    # fans pass, the index map must be one-to-one and every vertex must occur.
    if len(links) != vertex_count:
        referenced = {i for (i,) in struct.iter_unpack("<I", data[indices_at:])}
        if len(referenced) != vertex_count:
            raise ValueError(f"Unreferenced slicer vertex: {path}")
        raise ValueError(f"Split slicer vertex at coincident coordinates: {path}")
