"""Identify the first-hit faces of the registered CT skin at saved probe samples."""

import numpy as np

VOXEL_MM = 1.5


def hit_faces(points, faces, frame, lateral, elevation):
    c, w, b = (np.asarray(frame[key]) for key in ("contact", "width", "beam"))
    local = np.einsum("ij,kj->ik", points - c, np.stack([w, np.cross(b, w), b])) * VOXEL_MM
    triangles = local[faces]
    low, high = triangles.min(1), triangles.max(1)
    inside = (low[:, 0] <= lateral[-1] + 1e-8) & (high[:, 0] >= lateral[0] - 1e-8)
    mapping = np.flatnonzero(inside)
    tri, lows, highs = triangles[inside], low[inside], high[inside]
    a, b, c = tri.transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    selected = []
    outputs = []
    for row in elevation:
        keep = (lows[:, 1] <= row + 1e-8) & (highs[:, 1] >= row - 1e-8) & (abs(det) > 1e-10)
        sx = lateral[:, None] - a[keep, 0]
        sy = row - a[keep, 1]
        wu = (sx * v[keep, 1] - sy * v[keep, 0]) / det[keep]
        wv = (sy * u[keep, 0] - sx * u[keep, 1]) / det[keep]
        mask = (wu >= -1e-8) & (wv >= -1e-8) & (wu + wv <= 1 + 1e-8)
        depth = a[keep, 2] + wu * u[keep, 2] + wv * v[keep, 2]
        minima = np.min(depth, axis=1, where=mask, initial=np.inf)
        if not np.isfinite(minima).all():
            raise ValueError("Probe aperture misses the fitted exterior")
        close = mask & (np.abs(depth - minima[:, None]) < 1.0e-9)
        selected.extend(mapping[keep][np.unique(np.nonzero(close)[1])])
        outputs.append(minima)
    return np.unique(selected), np.asarray(outputs)
