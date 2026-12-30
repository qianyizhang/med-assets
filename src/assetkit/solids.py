"""Measure closed triangle solids in a documented common millimetre frame.

This optional scientific reader never guesses transforms, welds edges, fills holes or
changes an export. Nested, oppositely wound shells subtract volume. A boundary
shell count is not a count of independent filled parts.
"""

from __future__ import annotations

from dataclasses import dataclass

import manifold3d as md
import numpy as np
from numpy.typing import NDArray

from .occupancy import Point


@dataclass(frozen=True)
class Volume:
    mm3: float
    pieces: tuple[float, ...]
    cavities: int


def measure(body: md.Manifold) -> Volume:
    if body.status() != md.Error.NoError:
        raise ValueError(f"Solid operation failed: {body.status()}")
    signed = [piece.volume() for piece in body.decompose()]
    return Volume(
        body.volume(),
        tuple(sorted((v for v in signed if v > 0), reverse=True)),
        sum(v < 0 for v in signed),
    )


@dataclass(frozen=True)
class Solid:
    """Use from_mesh with registered XYZ vertices, not viewer or voxel coordinates."""

    frame: str
    body: md.Manifold

    @classmethod
    def from_mesh(cls, frame: str, vertices: NDArray, faces: NDArray) -> Solid:
        if not frame.strip():
            raise ValueError("Missing registration frame")
        if (
            vertices.ndim != 2
            or vertices.shape[1] != 3
            or not vertices.size
            or vertices.dtype.kind not in "fiu"
            or not np.isfinite(vertices).all()
        ):
            raise ValueError("Expected finite millimetre XYZ vertices")
        if (
            faces.ndim != 2
            or faces.shape[1] != 3
            or not faces.size
            or faces.dtype.kind not in "iu"
            or faces.min() < 0
            or faces.max() >= len(vertices)
        ):
            raise ValueError("Invalid triangle indices")
        # Reject open surfaces and nonmanifold edges even if a library could close
        # a seam or join coincident points. Preserve inner shell orientations.
        edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]).astype(
            np.int64
        )
        ids = edges.min(axis=1) * len(vertices) + edges.max(axis=1)
        _, counts = np.unique(ids, return_counts=True)
        if not np.all(counts == 2):
            raise ValueError("Open surface or nonmanifold edges")
        points = np.array(vertices, dtype=np.float64, order="C", copy=True)
        indices = np.array(faces, dtype=np.uint64, order="C", copy=True)
        a, b, c = (points[indices[:, i]] - points[0] for i in range(3))
        if np.einsum("ij,ij->", a, np.cross(b, c)) < 0:
            indices = indices[:, ::-1].copy()
        body = md.Manifold(md.Mesh64(points, indices))
        if body.status() != md.Error.NoError or body.volume() <= 0:
            raise ValueError(f"No closed, oriented volume ({body.status()})")
        return cls(frame, body)

    def intersection(self, other: Solid) -> md.Manifold:
        """Positive-volume contact only. Tangency is not penetration."""
        if self.frame != other.frame:
            raise ValueError("Different registration frames")
        a, b = self.body.bounding_box(), other.body.bounding_box()
        if any(a[i + 3] <= b[i] or b[i + 3] <= a[i] for i in range(3)):
            return md.Manifold()
        shared = self.body ^ other.body
        if shared.status() != md.Error.NoError:
            raise ValueError(f"Intersection unavailable ({shared.status()})")
        return shared

    def section(self, origin: Point, axes: NDArray, level: float = 0) -> md.CrossSection:
        """Slice at a signed distance along axis 3, with axes 1 and 2 in the plane."""
        if (
            axes.shape != (3, 3)
            or not np.allclose(axes @ axes.T, np.eye(3), atol=1e-6)
            or not np.isfinite((*origin, level)).all()
        ):
            raise ValueError("Invalid orthonormal section frame")
        transform = np.column_stack((axes, -axes @ origin))
        return self.body.transform(transform).slice(level)
