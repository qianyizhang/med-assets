"""Model ossified shaft detail while preserving Worked biometry endpoints."""

import numpy as np


def profiled_shaft(points, faces):
    """Fit the closed, two-ring Worked cylinder. Preserve its two end planes.

    Inputs use anatomical mm. A restrained bow and an expanded metaphysis taper
    to the ossified ends. Native fetal donors with longitudinal detail pass through.
    """
    center = points.mean(0)
    offset = points - center
    axis = np.linalg.svd(offset, full_matrices=False)[2][0]
    axial = offset @ axis
    length = np.ptp(axial)
    end = axial > (axial.max() + axial.min()) / 2
    if not np.all(np.minimum(abs(axial - axial.min()), abs(axial - axial.max())) < 1e-3):
        return points, faces
    # Ring order fixes the native orientation. RAS anterior fixes bow direction.
    transverse = offset - axial[:, None] * axis
    ring = transverse[end]
    ring = ring[np.linalg.norm(ring, axis=1) > 0.1]
    other = transverse[~end]
    other = other[np.linalg.norm(other, axis=1) > 0.1]
    if len(ring) < 3 or len(other) != len(ring):
        return points, faces
    radii = np.linalg.norm(np.vstack([ring, other]), axis=1)
    if np.ptp(radii) > 1e-3:
        return points, faces
    u = ring[0] / np.linalg.norm(ring[0])
    v = np.cross(axis, u)
    ring = ring[np.argsort(np.arctan2(ring @ v, ring @ u))]
    reference = np.array([0.0, 1.0, 0.0])
    bow = reference - axis * np.dot(reference, axis)
    if np.linalg.norm(bow) <= 1e-6:
        # At the anterior axis, use the least aligned patient axis. The
        # projection is independent of the sign chosen by the SVD.
        reference = np.eye(3)[np.argmin(np.abs(axis))]
        bow = reference - axis * np.dot(reference, axis)
    bow /= np.linalg.norm(bow)
    n = len(ring)
    t = np.linspace(0, 1, 33)
    shoulder = np.exp(-((t - 0.14) / 0.085) ** 2) + np.exp(-((t - 0.86) / 0.085) ** 2)
    end_taper = 1 - 0.66 * (np.exp(-t / 0.037) + np.exp(-(1 - t) / 0.037))
    radius = (0.75 + 0.29 * shoulder) * end_taper
    mid = (
        center
        + (axial.min() + length * t[:, None]) * axis
        + (0.028 * length * np.sin(np.pi * t))[:, None] * bow
    )
    vertices = (mid[:, None, :] + radius[:, None, None] * ring).reshape(-1, 3)
    j = np.arange(n)
    k = (j + 1) % n
    sides = np.concatenate(
        [
            np.concatenate([np.stack([j, k, k + n], 1), np.stack([j, k + n, j + n], 1)]) + i * n
            for i in range(len(t) - 1)
        ]
    )
    last = (len(t) - 1) * n
    caps = np.concatenate(
        [
            np.stack([k, j, np.full(n, len(vertices))], 1),
            np.stack([j + last, k + last, np.full(n, len(vertices) + 1)], 1),
        ]
    )
    return np.vstack([vertices, mid[[0, -1]]]), np.asarray(
        np.vstack([sides, caps]), dtype=np.uint32
    )
