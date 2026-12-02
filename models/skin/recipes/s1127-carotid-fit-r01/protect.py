"""Recover and protect source triangles for the exact authored lens fields."""

import numpy as np
from geometry import VOXEL_MM
from med_assets.triangle_geometry import edges
from verify_breast_contact import deform_skin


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
        assert np.isfinite(minima).all()
        close = mask & (np.abs(depth - minima[:, None]) < 1.0e-9)
        selected.extend(mapping[keep][np.unique(np.nonzero(close)[1])])
        outputs.append(minima)
    return np.unique(selected), np.asarray(outputs)


def aperture(mesh, frame, shape, deform):
    nx, ny = shape
    width = frame["contactRig"]["faceWidthMm"]
    x = np.linspace(-width / 2, width / 2, nx)
    y = np.linspace(-3.0, 3.0, ny)
    if deform:
        mesh = deform_skin(mesh, frame, 0)
    return hit_faces(*mesh, frame, x, y)


def lock_apertures(points, faces, frames, rules, output):
    hit_triangles = set()
    rays = {}
    for route, samples in frames.items():
        for deformation, size in ((False, (65, 21)), (True, (35, 15))):
            label = (route, deformation)
            profiles = []
            for frame in samples:
                found, profile = aperture((points, faces), frame, size, deformation)
                hit_triangles.update(found)
                profiles.append(profile)
            rays[label] = np.asarray(profiles)
    contact = np.zeros(len(points), dtype=bool)
    contact[faces[list(hit_triangles)].ravel()] = True
    band = rules["jawBandNative"]
    x, y, z = points.T
    jaw = (
        (x >= band["x"][0])
        & (x <= band["x"][1])
        & (y >= band["yMin"])
        & (z >= band["z"][0])
        & (z <= band["z"][1])
    )
    links, count = edges(faces)
    seams = np.zeros(len(points), dtype=bool)
    seams[links[count != 2].ravel()] = True
    extrema = ((points == points.min(0)) | (points == points.max(0))).any(axis=1)
    protected = np.flatnonzero((contact | jaw | seams | extrema)[faces].any(axis=1))
    if len(protected) != rules["protectedFaces"]:
        raise ValueError("The stock face sets differ from the protected bilateral aperture")
    locked = np.zeros(len(points), dtype=bool)
    locked[faces[protected].ravel()] = True
    np.savez(output, vertices=points, faces=faces, locked=locked, protectedFaceIds=protected)
    return rays


def verify_apertures(mesh, frames, baseline, max_delta, center_limit):
    result = {}
    for route, samples in frames.items():
        rows = {}
        for deformation, size in ((False, (65, 21)), (True, (35, 15))):
            profiles = np.asarray(
                [aperture(mesh, frame, size, deformation)[1] for frame in samples]
            )
            change = float(np.max(np.abs(profiles - baseline[route, deformation])))
            peak = float(np.max(np.abs(profiles)))
            if change > max_delta or (deformation and peak > center_limit):
                raise ValueError(f"The packed {route} mesh changes the protected lens aperture")
            rows["deformed" if deformation else "undeformed"] = {
                "rays": int(profiles.size),
                "maximumChangeMm": change,
                "maximumAbsoluteMm": peak,
            }
        result[route] = rows
    return result
