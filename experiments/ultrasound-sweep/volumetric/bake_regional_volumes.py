"""Packed surface I/O used by the registered regional recipes."""

import numpy as np


def unpack(raw, path):
    if len(raw) < 8:
        raise ValueError(f"Incomplete mesh {path}")
    vertices, faces = map(int, np.frombuffer(raw, "<u4", 2))
    if not vertices or not faces or len(raw) != 8 + 12 * (vertices + faces):
        raise ValueError(f"Unhydrated or invalid mesh {path}")
    points = np.frombuffer(raw, "<f4", vertices * 3, 8).reshape(-1, 3)
    indices = np.frombuffer(raw, "<u4", faces * 3, 8 + vertices * 12).reshape(-1, 3)
    if not np.isfinite(points).all() or indices.max() >= vertices:
        raise ValueError(f"Malformed vertices or indices: {path}")
    return points, indices


def packed(points, faces):
    return (
        np.array([len(points), len(faces)], "<u4").tobytes()
        + np.asarray(points, "<f4").tobytes()
        + np.asarray(faces, "<u4").tobytes()
    )
