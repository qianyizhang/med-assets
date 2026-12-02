"""Indexed triangle topology and screening for nonincident intersections."""

import numpy as np
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree


def connectivity(edges):
    return connected_components(
        coo_array(
            (np.ones(len(edges)), (edges[:, 0], edges[:, 1])),
            shape=(int(edges.max()) + 1,) * 2,
        ).tocsr(),
        directed=False,
    )


def self_intersections(vertices, faces):
    """Test nonincident pairs using triangle separating axes after sphere and AABB culling."""
    triangles = vertices[faces]
    centers = triangles.mean(axis=1)
    radii = np.linalg.norm(triangles - centers[:, None, :], axis=2).max(axis=1)
    largest_radius = radii.max()
    low, high = triangles.min(axis=1), triangles.max(axis=1)
    tree = cKDTree(centers)
    count = 0
    # Bound memory even when a long triangle puts many faces in the search radius.
    for start in range(0, len(faces), 32):
        stop = min(start + 32, len(faces))
        neighbors = tree.query_ball_point(
            centers[start:stop], radii[start:stop] + largest_radius + 1e-8
        )
        for left, candidates in enumerate(neighbors, start):
            right = np.asarray(candidates, dtype=np.intp)
            right = right[right > left]
            overlaps = (
                np.maximum(low[left], low[right]) <= np.minimum(high[left], high[right]) + 1e-8
            ).all(axis=1)
            right = right[overlaps]
            incident = (faces[left, :, None] == faces[right, None, :]).any(axis=(1, 2))
            right = right[~incident]
            if right.size:
                count += overlap_count(
                    np.broadcast_to(triangles[left], (len(right), 3, 3)), triangles[right]
                )
    return count


def overlap_count(a, b):
    """Count intersecting pairs of triangles by separating-axis tests."""
    edge_a, edge_b = np.roll(a, -1, axis=1) - a, np.roll(b, -1, axis=1) - b
    normal_a = np.cross(edge_a[:, 0], edge_a[:, 1])
    normal_b = np.cross(edge_b[:, 0], edge_b[:, 1])
    axes = np.concatenate(
        (
            normal_a[:, None, :],
            normal_b[:, None, :],
            np.cross(edge_a[:, :, None], edge_b[:, None, :]).reshape(-1, 9, 3),
            np.cross(normal_a[:, None, :], edge_a),
            np.cross(normal_b[:, None, :], edge_b),
        ),
        axis=1,
    )
    tolerance = 1e-8 * np.linalg.norm(axes, axis=2)
    proj_a = np.einsum("pvc,pac->pav", a - a[:, :1], axes)
    proj_b = np.einsum("pvc,pac->pav", b - a[:, :1], axes)
    separated = (proj_a.max(axis=2) < proj_b.min(axis=2) - tolerance) | (
        proj_b.max(axis=2) < proj_a.min(axis=2) - tolerance
    )
    return int((~separated.any(axis=1)).sum())


def topology(vertices, faces):
    directed = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    edges, ix, counts = np.unique(
        np.sort(directed, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    direction = np.bincount(ix, weights=np.where(directed[:, 0] < directed[:, 1], 1, -1))
    a, b, c = vertices[faces].transpose(1, 0, 2)
    return dict(
        components=connectivity(edges)[0],
        euler=len(vertices) - len(edges) + len(faces),
        openEdges=int(np.sum(counts == 1)),
        nonmanifoldEdges=int(np.sum(counts > 2)),
        misorientedSharedEdges=int(np.sum((counts == 2) & (direction != 0))),
        degenerateTriangles=int(np.sum(np.linalg.norm(np.cross(b - a, c - a), axis=1) < 1e-12)),
        signedVolumeMm3=float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6),
        intersectingNonincidentPairs=self_intersections(vertices, faces),
    )
