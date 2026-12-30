"""Spatial checks on co-registered binary masks, independent of renderer and file format.

The consumer owns registration, mask generation and anatomical expectations. Array
order is ZYX. Physical coordinates, spacing and dimensions are XYZ in millimetres
and cells respectively. No resampling, dilation, mesh repair or label arbitration.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import combinations, product
from typing import Literal, Self

import numpy as np
from numpy.typing import NDArray

type Point = tuple[float, float, float]
type Index = tuple[int, int, int]
type Mask = NDArray[np.bool_]
type Relation = Literal["separate", "intersect", "single-join", "inside"]


@dataclass(frozen=True)
class Grid:
    """One aligned sampling frame. Origin is the center of cell (0, 0, 0)."""

    frame: str
    dims: Index
    spacing: Point
    origin: Point = (0.0, 0.0, 0.0)

    def __post_init__(self) -> None:
        if (
            not self.frame.strip()
            or len(self.dims) != 3
            or any(type(n) is not int or n < 1 for n in self.dims)
        ):
            raise ValueError("Expected a named frame and three positive grid dimensions")
        if (
            any(len(v) != 3 or not all(map(math.isfinite, v)) for v in (self.origin, self.spacing))
            or min(self.spacing) <= 0
        ):
            raise ValueError("Expected finite XYZ coordinates and positive spacing")

    @property
    def cell_mm3(self) -> float:
        return math.prod(self.spacing)

    def point(self, xyz: Index) -> Point:
        x, y, z = (a + b * i for a, b, i in zip(self.origin, self.spacing, xyz, strict=True))
        return x, y, z


@dataclass(frozen=True)
class Counts:
    """Sizes under face adjacency and under face, edge or corner adjacency."""

    cells: int
    faces: tuple[int, ...]
    corners: tuple[int, ...]

    @property
    def connected(self) -> bool:
        return len(self.faces) == 1

    @property
    def sensitive(self) -> bool:
        return len(self.faces) != len(self.corners)


def components(mask: Mask) -> Counts:
    """Count even single-cell islands. Empty masks never qualify as connected."""
    from scipy import ndimage

    if mask.dtype != np.bool_ or mask.ndim != 3:
        raise ValueError("Expected a boolean ZYX mask")
    count = int(np.count_nonzero(mask))
    if not count:
        return Counts(0, (), ())

    def sizes(rank: int) -> tuple[int, ...]:
        labels, n = ndimage.label(mask, ndimage.generate_binary_structure(3, rank))
        if n == 1:
            return (count,)
        return tuple(sorted(np.bincount(labels.ravel())[1:].tolist(), reverse=True))

    faces = sizes(1)
    return Counts(count, faces, faces if len(faces) == 1 else sizes(3))


@dataclass(frozen=True)
class Neighbors:
    """Counts of pairs at distinct grid centers, with one flat-index face witness."""

    faces: int
    edges: int
    corners: int
    first_face: tuple[int, int] | None


@dataclass(frozen=True, eq=False)
class Occupancy:
    """A named part on one grid. Sparse extents keep large assemblies practical."""

    grid: Grid
    name: str
    start: Index
    mask: Mask

    def __post_init__(self) -> None:
        if not self.name.strip() or self.mask.dtype != np.bool_ or self.mask.ndim != 3:
            raise ValueError("Expected a named, boolean ZYX mask")
        if len(self.start) != 3 or any(
            type(lo) is not int or lo < 0 or lo + size > dim
            for lo, size, dim in zip(self.start, self.mask.shape[::-1], self.grid.dims, strict=True)
        ):
            raise ValueError(f"{self.name} falls outside the declared grid")
        # Own the cropped buffer. A caller may reuse its working mask for the next part.
        owned = self.mask.copy()
        owned.setflags(write=False)
        object.__setattr__(self, "mask", owned)

    @classmethod
    def from_mask(cls, grid: Grid, name: str, mask: Mask) -> Self:
        if mask.shape != grid.dims[::-1] or mask.dtype != np.bool_:
            raise ValueError(f"{name} must be a boolean ZYX mask on {grid.frame}")
        axes = [np.flatnonzero(mask.any(axis=other)) for other in ((0, 1), (0, 2), (1, 2))]
        if not len(axes[0]):
            return cls(grid, name, (0, 0, 0), mask[:0, :0, :0])
        x, y, z = (int(a[0]) for a in axes)
        crop = tuple(slice(int(a[0]), int(a[-1]) + 1) for a in reversed(axes))
        return cls(grid, name, (x, y, z), mask[crop])

    @property
    def cells(self) -> int:
        return int(np.count_nonzero(self.mask))

    @property
    def slices(self) -> tuple[slice, ...]:
        return tuple(
            slice(i, i + n) for i, n in zip(self.start[::-1], self.mask.shape, strict=True)
        )

    def indices(self) -> NDArray[np.intp]:
        """Return flat indices into the original ZYX array."""
        z, y, x = np.nonzero(self.mask)
        u, v, w = self.start
        nx, ny, _ = self.grid.dims
        return x + u + nx * (y + v + ny * (z + w))

    def interface(self, other: Occupancy) -> Occupancy:
        """Cells of this part sharing space or a face with the other.

        A seam between two capped tubes can have a connected interface even
        when no grid center falls inside both. Never use this for penetration.
        """
        from scipy import ndimage

        start = tuple(max(i - 1, 0) for i in other.start)
        stop = tuple(
            min(i + n + 1, d)
            for i, n, d in zip(other.start, other.mask.shape[::-1], other.grid.dims, strict=True)
        )
        padding = [
            (i - lo, hi - i - n)
            for i, n, lo, hi in zip(other.start, other.mask.shape[::-1], start, stop, strict=True)
        ]
        touching = ndimage.binary_dilation(np.pad(other.mask, padding[::-1]))
        return self.shared(
            Occupancy(other.grid, other.name, (start[0], start[1], start[2]), touching)
        )

    def _alignment(self, other: Occupancy, shift: Index) -> tuple[Index, Mask]:
        """Intersect in the first mask's coordinates. Shift is the offset to the second in ZYX."""
        if self.grid != other.grid:
            raise ValueError("Different frames or sampling grids")
        if self.name == other.name:
            raise ValueError("Two distinct part names are required")
        both = [
            (max(a.start, b.start - d), min(a.stop, b.stop - d))
            for a, b, d in zip(self.slices, other.slices, shift, strict=True)
        ]
        if any(lo >= hi for lo, hi in both):
            return (0, 0, 0), self.mask[:0, :0, :0]

        def local(part: Occupancy, delta: Index) -> Mask:
            return part.mask[
                tuple(
                    slice(lo - i + d, hi - i + d)
                    for (lo, hi), i, d in zip(both, part.start[::-1], delta, strict=True)
                )
            ]

        z, y, x = (lo for lo, _ in both)
        return (x, y, z), local(self, (0, 0, 0)) & local(other, shift)

    def shared(self, other: Occupancy) -> Occupancy:
        start, mask = self._alignment(other, (0, 0, 0))
        return Occupancy(self.grid, f"{self.name} & {other.name}", start, mask)

    def neighbors(self, other: Occupancy) -> Neighbors:
        """Find adjacent pairs, even when the two parts share no occupied center.

        Each pair starts in this mask and ends in the other. Coincident centers
        are measured by shared(). Check independent and composited masks separately.
        """
        counts = [0, 0, 0]
        witness = None
        nx, ny, _ = self.grid.dims
        for dz, dy, dx in product((-1, 0, 1), repeat=3):
            rank = abs(dz) + abs(dy) + abs(dx)
            if not rank:
                continue
            (x, y, z), hit = self._alignment(other, (dz, dy, dx))
            count = int(np.count_nonzero(hit))
            counts[rank - 1] += count
            if rank == 1 and count and witness is None:
                i, j, k = np.unravel_index(hit.argmax(), hit.shape)
                first = int(x + k + nx * (y + j + ny * (z + i)))
                witness = (first, first + dx + nx * (dy + ny * dz))
        return Neighbors(counts[0], counts[1], counts[2], witness)


@dataclass(frozen=True)
class Contact:
    first: int
    second: int
    shared: Counts

    def check(self, relation: Relation) -> Literal["match", "review", "sensitive", "unavailable"]:
        """Apply one explicit expectation. A sampled join requires shared cells."""
        if relation not in ("separate", "intersect", "single-join", "inside"):
            raise ValueError(f"Unknown spatial relationship: {relation}")
        if not self.first or not self.second:
            return "unavailable"
        if relation == "single-join" and self.shared.sensitive and len(self.shared.corners) == 1:
            return "sensitive"
        match = {
            "separate": self.shared.cells == 0,
            "intersect": self.shared.cells > 0,
            "single-join": self.shared.connected,
            "inside": self.shared.cells == self.first,
        }
        return "match" if match[relation] else "review"


def compare(first: Occupancy, second: Occupancy) -> Contact:
    return Contact(first.cells, second.cells, components(first.shared(second).mask))


def contacts(grid: Grid, masks: Mapping[str, Mask]) -> dict[tuple[str, str], Contact]:
    """All unordered pairs, including disjoint ones, in stable lexical order."""
    parts = [Occupancy.from_mask(grid, key, masks[key]) for key in sorted(masks)]
    return {(a.name, b.name): compare(a, b) for a, b in combinations(parts, 2)}
