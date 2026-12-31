"""Geometry witnesses for the private audit. Sections are diagnostic XY cuts, not scanner images."""

from __future__ import annotations

import numpy as np
from manifold3d import CrossSection, FillRule

from assetkit.occupancy import Occupancy
from assetkit.solids import Solid


def image_field(pose, window):
    width, top, height, left = window
    bounds = CrossSection.square((width, height)).translate((left, top))
    depth = pose["fieldDepthMm"]
    if radius := pose.get("lensRadiusMm", 0):
        angle = np.deg2rad(pose["sectorHalfAngleDeg"])
        theta = np.linspace(-angle, angle, 401)
        unit = np.column_stack([np.sin(theta), np.cos(theta)])
        ring = np.vstack([(depth + radius) * unit, radius * unit[::-1]]) - [0, radius]
        field = CrossSection([ring], FillRule.EvenOdd)
    else:
        aperture = pose["fieldWidthMm"]
        field = CrossSection.square((aperture, depth)).translate((-aperture / 2, 0))
    return bounds ^ field


def scan_sections(scan, layers: list[Solid]) -> list[dict]:
    """Zero-thickness reference in source space, separate from ray exposure."""
    result = []
    for step, origin in zip(scan["steps"], scan["origins"], strict=True):
        pose = {**scan["pose"], **step}
        width, beam = pose["width"], pose["beam"]
        axes = np.array([width, beam, np.cross(width, beam)])
        window = scan["window"] or step["windowMm"]
        field = image_field(pose, window)
        a, b = (s.section(origin, axes) ^ field for s in layers)
        result.append(
            dict(
                areas=[round(a.area(), 5), round(b.area(), 5)],
                # An empty clipped section can decompose into one empty polygon.
                components=[sum(piece.area() > 0 for piece in cut.decompose()) for cut in (a, b)],
                shared=round((a ^ b).area(), 5),
            )
        )
    return result


def _paths(polygon):
    return [np.round(points, 4).tolist() for points in polygon.to_polygons()]


def _runs(cells):
    """One run for every contiguous block of the same source membership."""
    padded = np.pad(cells, ((0, 0), (1, 1)))
    y, x = np.nonzero(padded[:, 1:] != padded[:, :-1])
    if not y.size:
        return []
    values = padded[y[:-1], x[:-1] + 1]
    return np.column_stack((y[:-1], x[:-1], x[1:] - x[:-1], values))[values != 0].tolist()


def witness(subject: Occupancy, source: Solid, layers: list[tuple[Occupancy, Solid]]) -> dict:
    """Prefer the native Z plane with the most occupied cells.

    For subcell features without any native hits, sample seven interior cuts
    of the largest positive solid. Show the nearest native plane separately.
    """
    grid = subject.grid
    origin = np.array(grid.origin)
    pitch = np.array(grid.spacing)
    if subject.cells:
        z = int(subject.mask.sum(axis=(1, 2)).argmax()) + subject.start[2]
        level = grid.origin[2] + z * grid.spacing[2]
    else:
        primary = max(source.body.decompose(), key=lambda p: p.volume())
        bounds = primary.bounding_box()
        levels = np.linspace(bounds[2], bounds[5], 9)[1:-1]
        level = float(max(levels, key=lambda value: primary.slice(value).area()))
        z = int(np.floor((level - grid.origin[2]) / grid.spacing[2] + 0.5))
    cut = source.body.slice(level)
    b = source.body.bounding_box()
    low, high = (
        (np.array([b[0], b[1]]), np.array([b[3], b[4]]))
        if cut.is_empty()
        else np.array(cut.bounds()).reshape(2, 2)
    )
    # Size the field in physical units. Keep enough context to identify both boundaries.
    middle = 0.5 * (low + high)
    width = max(10 * max(grid.spacing[:2]), 1.9 * float(max(high - low)))
    lo = np.floor((middle - width * 0.5 - origin[:2]) / pitch[:2]).astype(int)
    hi = np.ceil((middle + width * 0.5 - origin[:2]) / pitch[:2]).astype(int)
    lower = origin[:2] + (lo - 0.5) * pitch[:2]
    span = pitch[:2] * (hi - lo + 1)
    cols, rows = (hi - lo + 1).tolist()
    cells = np.zeros((rows, cols), dtype=np.uint8)
    paths = []
    for index, (occupied, solid) in enumerate(layers):
        poly = solid.body.slice(level)
        paths.append(_paths(poly))
        x, y, k = occupied.start
        nz, ny, nx = occupied.mask.shape
        if not (k <= z < k + nz):
            continue
        i, j = max(x, lo[0]), max(y, lo[1])
        end_i, end_j = min(hi[0] + 1, x + nx), min(hi[1] + 1, y + ny)
        if i >= end_i or j >= end_j:
            continue
        cells[j - lo[1] : end_j - lo[1], i - lo[0] : end_i - lo[0]] |= (
            occupied.mask[z - k, j - y : end_j - y, i - x : end_i - x].astype(np.uint8) << index
        )
    return dict(
        planeMm=round(level, 5),
        sampleMm=round(float(origin[2] + z * pitch[2]), 5),
        box=np.round([*lower, *span], 5).tolist(),
        areaMm2=round(cut.area(), 6),
        source=paths,
        shared=_paths(cut) if len(paths) > 1 else [],
        dims=[cols, rows],
        runs=_runs(cells),
        outsideGrid=bool(z < 0 or z >= grid.dims[2]),
        inGrid=[
            max(0, -int(lo[0])),
            max(0, -int(lo[1])),
            min(cols, grid.dims[0] - int(lo[0])),
            min(rows, grid.dims[1] - int(lo[1])),
        ],
    )
