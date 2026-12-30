"""Triangle contact witnesses, including open parts that cannot be solids."""

from collections.abc import Iterator

import numpy as np
from numpy.typing import NDArray

from .model import Part


@np.errstate(over="raise", invalid="raise")
def _triangles(part: Part) -> NDArray:
    triangles = part.vertices[part.faces].astype(float)
    a, b, c = triangles.transpose(1, 0, 2)
    if np.any(np.linalg.norm(np.cross(b - a, c - a), axis=1) == 0):
        raise ValueError(f"Degenerate triangle in {part.name}")
    return triangles


@np.errstate(over="raise", invalid="raise")
def _touching(a: NDArray, b: NDArray) -> NDArray:
    """Separating axes for paired triangles, including in-plane axes on a shared plane."""
    origin = a[:, :1]
    a, b = a - origin, b - origin
    ea, eb = (np.roll(t, -1, axis=1) - t for t in (a, b))
    na, nb = (np.cross(e[:, 0], e[:, 1]) for e in (ea, eb))
    touching = np.ones(len(a), dtype=bool)

    def check(axis: NDArray) -> None:
        x = np.einsum("ijk,ik->ij", a, axis)
        y = np.einsum("ijk,ik->ij", b, axis)
        # Keep a possible contact at floating-point roundoff. Zero-length
        # axes from parallel edges do not separate two triangles.
        gap = np.maximum(x.min(1) - y.max(1), y.min(1) - x.max(1))
        scale = np.maximum(np.abs(x).max(1), np.abs(y).max(1))
        touching[:] &= gap <= 32 * np.finfo(float).eps * scale

    check(na)
    check(nb)
    for i in range(3):
        check(np.cross(na, ea[:, i]))
        check(np.cross(nb, eb[:, i]))
        for j in range(3):
            check(np.cross(ea[:, i], eb[:, j]))
    return touching


def surface_contacts(first: Part, second: Part) -> Iterator[tuple[int, int]]:
    """Yield touching triangle indices on two registered surfaces in input order.

    Tangencies and coplanar overlap count. This does not measure enclosed
    volume, containment, or self-intersections. Use Pair for solid interiors.
    """
    if first.frame != second.frame or first.name == second.name:
        raise ValueError("Expected distinct parts in one registered frame")
    a, b = _triangles(first), _triangles(second)
    low, high = b.min(1), b.max(1)
    candidates = np.flatnonzero(((low <= a.max((0, 1))) & (high >= a.min((0, 1)))).all(1))
    if not len(candidates):
        return
    low, high = low[candidates], high[candidates]
    # Bound both the box comparison and the narrow phase independently.
    step = max(1, min(256, 262144 // len(candidates)))
    for start in range(0, len(a), step):
        block = a[start : start + step]
        near = np.ones((len(block), len(candidates)), dtype=bool)
        for dim in range(3):
            near &= block[:, :, dim].min(1)[:, None] <= high[:, dim]
            near &= block[:, :, dim].max(1)[:, None] >= low[:, dim]
        ii, jj = np.nonzero(near)
        for j in range(0, len(ii), 4096):
            left = ii[j : j + 4096] + start
            right = candidates[jj[j : j + 4096]]
            hits = _touching(a[left], b[right])
            for x, y in zip(left[hits], right[hits], strict=True):
                yield int(x), int(y)
