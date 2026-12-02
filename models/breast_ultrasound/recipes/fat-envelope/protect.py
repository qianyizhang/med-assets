"""Build the reviewed source-index locks for each exact breast fat placement."""

import numpy as np
from med_assets.triangle_geometry import edges
from PIL import Image, ImageDraw
from scipy import ndimage


def saved_fields(points, poses, field_width_mm, depth_mm):
    """Return source points and triangles that support the two saved sections."""
    vertex_masks = {}
    crossings = []
    for number in (12, 48):
        pose = poses[number]
        offset = (points - pose["contact"]) * 1.5
        width, beam = pose["width"], pose["beam"]
        normal = np.cross(width, beam)
        lateral, depth = (np.einsum("ij,j->i", offset, axis) for axis in (width, beam))
        vertex_masks[str(number)] = (
            (np.abs(lateral) <= field_width_mm / 2 + 1)
            & (depth >= -1)
            & (depth <= depth_mm + 1)
            & (np.abs(np.einsum("ij,j->i", offset, normal)) <= 0.8)
        )
        axes = np.array([width, beam, normal])
        projected = np.einsum("vi,ji->vj", (points.astype(float) - pose["contact"]) * 1.5, axes)
        crossings.append(projected)
    return vertex_masks, crossings


def projected_ribbon(points, faces):
    """Keep source triangles painting the supersampled one-pixel inner and outer rim."""
    xyz = points.astype(float) * 1.5
    keep = np.zeros(len(faces), dtype=bool)
    for angle in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        side = np.array([-np.sin(angle), np.cos(angle), 0])
        for elevation in (0, np.pi / 6):
            up = np.array(
                [
                    -np.cos(angle) * np.sin(elevation),
                    -np.sin(angle) * np.sin(elevation),
                    np.cos(elevation),
                ]
            )
            projection = np.einsum("vi,ji->vj", xyz, [side, up]) * 12
            origin = np.floor(projection.min(0)) - 4
            boundary = np.ceil(projection.max(0)) + 5
            triangles = np.rint(projection - origin).astype(int)[faces]
            raster = Image.new("1", tuple((boundary - origin).astype(int)))
            draw = ImageDraw.Draw(raster)
            for triangle in triangles.tolist():
                draw.polygon([tuple(point) for point in triangle], fill=1)
            pixels = np.asarray(raster)
            outline = pixels & ~ndimage.binary_erosion(pixels)
            rim = ndimage.binary_dilation(outline, structure=np.ones((3, 3), dtype=bool))
            xmin, ymin = triangles.min(1).T
            xmax, ymax = triangles.max(1).T
            integral = np.pad(rim, ((1, 0), (1, 0))).cumsum(0, dtype="i4").cumsum(1, dtype="i4")
            overlap = (
                integral[ymax + 1, xmax + 1]
                - integral[ymin, xmax + 1]
                - integral[ymax + 1, xmin]
                + integral[ymin, xmin]
            )
            for i in np.flatnonzero((overlap > 0) & ~keep):
                start = np.array([xmin[i], ymin[i]])
                local = Image.new("1", (xmax[i] - xmin[i] + 1, ymax[i] - ymin[i] + 1))
                ImageDraw.Draw(local).polygon(list(map(tuple, triangles[i] - start)), fill=1)
                keep[i] = (
                    np.asarray(local) & rim[ymin[i] : ymax[i] + 1, xmin[i] : xmax[i] + 1]
                ).any()
    return keep


def protect(points, faces, sides, poses, field_width_mm, depth_mm):
    saved, crossings = saved_fields(points, poses, field_width_mm, depth_mm)
    extrema = np.zeros(len(points), dtype=bool)
    for side in (1, -1):
        belongs = sides == side
        positions = points[belongs]
        extrema[belongs] = ((positions == positions.min(0)) | (positions == positions.max(0))).any(
            axis=1
        )
    links, counts = edges(faces)
    seams = np.zeros(len(points), dtype=bool)
    seams[links[counts != 2].ravel()] = True
    _, group, frequency = np.unique(points, axis=0, return_inverse=True, return_counts=True)
    seams |= frequency[group] > 1
    locked = np.logical_or.reduce([*saved.values(), extrema, seams])
    original = locked[faces].any(axis=1)
    locked[faces[original].ravel()] = True

    rim = projected_ribbon(points, faces)
    guarded = original | rim
    lower = [-field_width_mm / 2 - 1, -1, -0.8]
    upper = [field_width_mm / 2 + 1, depth_mm + 1, 0.8]
    for projection in crossings:
        corners = projection[faces]
        guarded |= ((corners.max(1) >= lower) & (corners.min(1) <= upper)).all(1)
    locked[faces[guarded].ravel()] = True
    return locked, guarded, original, rim
