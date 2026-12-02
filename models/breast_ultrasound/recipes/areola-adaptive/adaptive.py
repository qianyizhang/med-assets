"""Refine native source triangles on edges affected by the saved contact deformation."""

import numpy as np
from breast_compression import smoothstep
from geometry import VOXEL_MM
from scipy.ndimage import map_coordinates

EDGE_CORNERS = [0, 1, 1, 2, 2, 0]
SPLIT_PATTERNS = (
    ((0, 1, 2),),
    ((0, 3, 2), (3, 1, 2)),
    ((1, 4, 0), (4, 2, 0)),
    ((0, 3, 2), (3, 4, 2), (3, 1, 4)),
    ((2, 5, 1), (5, 0, 1)),
    ((2, 5, 1), (5, 3, 1), (5, 0, 3)),
    ((1, 4, 0), (4, 5, 0), (4, 2, 5)),
    ((0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5)),
)


def displacement(points, pose, pressure):
    """Evaluate the saved viewer's numerical displacement field in millimetres."""
    rig = pose["contactRig"]
    width = np.asarray(pose["width"])
    beam = np.asarray(pose["beam"])
    width = width / np.linalg.norm(width)
    beam = beam / np.linalg.norm(beam)
    elevation = np.cross(beam, width)
    elevation /= np.linalg.norm(elevation)
    width = np.cross(elevation, beam)
    local = np.einsum("ij,kj->ik", (points - pose["contact"]) * VOXEL_MM, [width, elevation, beam])
    lateral, elev, depth = local.T
    x = np.asarray(rig["lateralMm"])
    y = np.asarray(rig["elevationMm"])
    sample_index = np.array([(elev - y[0]) / (y[1] - y[0]), (lateral - x[0]) / (x[1] - x[0])])
    skin = map_coordinates(
        np.asarray(rig["surfaceMm"], dtype=np.float32),
        sample_index,
        order=1,
        mode="nearest",
        prefilter=False,
    )
    half = np.array([rig["faceWidthMm"], rig["faceElevationMm"]]) / 2
    feather = 1 - smoothstep((np.abs(local[:, :2]) - half) / rig["featherMm"])
    shallow = 1 - smoothstep(np.maximum(0, depth - skin) / rig["settleDepthMm"])
    return np.maximum(0, pressure - skin) * feather.prod(axis=1) * shallow


def selected_edges(points, edges, nearby, poses, pressures, tolerance):
    # Match seams at packed precision so both copies receive each split, retaining source normals.
    _, geometry = np.unique(points.astype("<f4"), axis=0, return_inverse=True)
    _, coincident_edges = np.unique(np.sort(geometry[edges], axis=1), axis=0, return_inverse=True)
    original = points.astype("<f4")
    endpoints = edges[nearby]
    midpoints = points[endpoints].mean(1).astype("<f4")
    difference = np.zeros(len(nearby))
    for pose in poses:
        for pressure in pressures:
            linear = displacement(original, pose, pressure)[endpoints].mean(1)
            curved = displacement(midpoints, pose, pressure)
            difference = np.maximum(difference, np.abs(curved - linear))
    chosen = coincident_edges[nearby[difference > tolerance]]
    return np.flatnonzero(np.isin(coincident_edges, chosen))


def refine(points, faces, poses, center, radius, pressures, tolerance):
    selected_counts = []
    for _ in range(2):
        face_edges = faces[:, EDGE_CORNERS].reshape(-1, 2)
        edges, index = np.unique(np.sort(face_edges, axis=1), axis=0, return_inverse=True)
        lookup = index.reshape(-1, 3)
        in_contact = np.linalg.norm(points[faces].mean(1) - center, axis=1) < radius
        nearby = np.unique(lookup[in_contact])
        selected = selected_edges(points, edges, nearby, poses, pressures, tolerance)
        selected_counts.append(len(selected))
        midpoints = np.full(len(edges), -1)
        midpoints[selected] = np.arange(len(selected)) + len(points)
        face_midpoints = midpoints[lookup]
        modes = (face_midpoints >= 0) @ np.array([1, 2, 4])
        indices = np.column_stack((faces, face_midpoints))
        faces = np.concatenate(
            [
                indices[modes == mode][:, pattern].reshape(-1, 3)
                for mode, pattern in enumerate(SPLIT_PATTERNS)
            ]
        )
        points = np.vstack((points, points[edges[selected]].mean(1)))
    return points, faces, selected_counts
