"""Keep the quantized surface while removing collapsed marching-cubes faces."""

import base64

import numpy as np


def _flat(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.flatnonzero(~np.any(np.cross(b - a, c - a), axis=1))


def _check_edges(faces, count):
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    forward = edges[:, 0] * count + edges[:, 1]
    reverse = edges[:, 1] * count + edges[:, 0]
    if len(np.unique(forward)) != len(forward) or not np.array_equal(
        np.sort(forward), np.sort(reverse)
    ):
        raise ValueError("Expected two opposite incidences per edge")


def _split_neighbor(points, faces, row):
    # A, M and B lie on the same segment. Split the triangle across
    # the long edge AB at M. Both replacement faces cover the same patch.
    corners = points[faces[row]]
    steps = np.roll(corners, -1, axis=0) - corners
    start = np.argmax((steps * steps).sum(axis=1))
    a, b, mid = np.roll(faces[row], -start)
    neighbors, cols = np.nonzero((faces == b) & (np.roll(faces, -1, axis=1) == a))
    if len(neighbors) != 1:
        raise ValueError("Collinear face lacks one opposite neighbor")
    opposite = faces[neighbors[0], (cols[0] + 2) % 3]
    faces[row] = (b, mid, opposite)
    faces[neighbors[0]] = (mid, a, opposite)


def packed_surface(points, faces, shade=None):
    """Input positions are already rounded to integer hundredths of the local unit."""
    if not (
        len(points) < 65536
        and np.abs(points).max() <= 32767
        and np.array_equal(points, np.rint(points))
    ):
        raise ValueError("Invalid packed positions")
    if not (0 <= faces.min() <= faces.max() < len(points)):
        raise ValueError("Invalid surface indices")
    points = points.astype(np.int64)
    faces = faces.astype(np.int64)
    _check_edges(faces, len(points))
    # Keep first-occurrence order and carry the same vertex's occlusion.
    _, first, inverse = np.unique(points, axis=0, return_index=True, return_inverse=True)
    order = np.argsort(first)
    keep = first[order]
    vertices = points[keep]
    triangles = np.argsort(order)[inverse.reshape(-1)[faces]]
    distinct = np.all(triangles != np.roll(triangles, -1, axis=1), axis=1)
    triangles = triangles[distinct]
    for row in _flat(vertices, triangles):
        _split_neighbor(vertices, triangles, row)
    _check_edges(triangles, len(vertices))
    if (
        len(faces) - len(triangles) != 2 * (len(points) - len(vertices))
        or len(np.unique(triangles)) != len(vertices)
        or _flat(vertices, triangles).size
    ):
        raise ValueError("Review quantization: changed topology or collapsed triangles")

    arrays = [vertices.astype("<i2"), triangles.astype("<u2")]
    if shade is not None:
        arrays.append(shade[keep])
    return [base64.b64encode(a.tobytes()).decode() for a in arrays]
