"""Fit the 60 mm case's spinal centers anterior to its nuchal pocket, in RAS mm."""

import numpy as np
import trimesh
from scipy.sparse import csr_matrix, diags


def smoothstep(ratio):
    x = np.clip(ratio, 0, 1)
    return x * x * (3 - 2 * x)


def refine(points, triangles):
    """Fair each disconnected center independently. Limit motion near short edges."""
    count = len(points)
    indices = triangles.astype(np.int64).ravel()
    end = np.roll(triangles, -1, axis=1).ravel()
    neighbors = csr_matrix((np.ones(len(indices)), (indices, end)), shape=(count, count))
    degree = np.diff(neighbors.indptr)
    average = diags(1.0 / degree) @ neighbors
    edges = np.linalg.norm(points[indices] - points[end], axis=1)
    shortest = np.full(count, np.inf)
    np.minimum.at(shortest, indices, edges)
    median = np.median(edges)
    weight = smoothstep(shortest / (0.35 * median))

    vertices = points.copy()
    for _ in range(3):
        for rate in (0.48, -0.44):
            vertices += rate * (average @ vertices - vertices)
    shift = vertices - points
    limit = min(0.32, 0.32 * round(float(median), 3)) * weight
    norm = np.maximum(1e-20, np.linalg.norm(shift, axis=1))
    vertices = points + shift * np.minimum(1, limit / norm)[:, None]

    # One blended Loop step with two opposite vertices per edge.
    keys = np.minimum(indices, end) * count + np.maximum(indices, end)
    keys, inv, incidence = np.unique(keys, return_inverse=True, return_counts=True)
    if not np.all(incidence == 2):
        raise ValueError("Need closed centers for subdivision")
    i, j = divmod(keys, count)
    mid = (vertices[i] + vertices[j]) * 0.5
    opposite = np.zeros_like(mid)
    np.add.at(opposite, inv, vertices[np.roll(triangles, 1, axis=1).ravel()])
    blend = 0.56 * weight
    mid += (opposite - 2 * mid) * (0.125 * np.minimum(blend[i], blend[j]))[:, None]
    vertices += (
        (average @ vertices - vertices)
        * np.where(degree == 3, 0.5625, 0.375)[:, None]
        * blend[:, None]
    )
    a, b, c = triangles.T
    x, y, z = (inv.reshape(-1, 3) + count).T
    faces = np.vstack(
        [np.column_stack(block) for block in [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]]
    )
    return trimesh.Trimesh(np.vstack([vertices, mid]), faces, process=False)


def build(inputs, _library):
    points, faces = inputs["spinal-echoes"]
    base = trimesh.Trimesh(points, faces, process=False)
    result = refine(base.vertices, base.faces)
    # Compensate rounding loss before the placement correction.
    if abs(result.volume - base.volume) > base.volume * 0.003:
        normals = np.zeros_like(result.vertices)
        np.add.at(normals, result.faces, result.triangles_cross[:, None, :])
        normals /= np.maximum(1e-18, np.linalg.norm(normals, axis=1))[:, None]
        trial = trimesh.Trimesh(result.vertices + 0.01 * normals, result.faces, process=False)
        delta = 0.01 * (base.volume - result.volume) / (trial.volume - result.volume)
        result.vertices += np.clip(delta, -0.22, 0.22) * normals
    if result.body_count != base.body_count or result.euler_number != base.euler_number:
        raise ValueError("Spinal centers changed topology")
    vertices = result.vertices.astype("<f4").astype(float)
    nuchal_z = 21.5 * 60 / 63
    vertices[:, 1] += 1.86 * smoothstep((vertices[:, 2] - nuchal_z + 11) / 3.7)
    return vertices, result.faces


if __name__ == "__main__":
    from fidelity.gestation_pilot import verify_recipe

    verify_recipe("pregnancy-first")
