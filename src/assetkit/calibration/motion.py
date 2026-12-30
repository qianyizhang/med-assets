"""A finite set of declared assembly transformations. No connectivity edits."""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import product
from math import cos, isfinite, radians, sin

import numpy as np
from numpy.typing import NDArray

from ..entities import BytePin
from ..occupancy import Point
from .model import Part, _names, point

ZERO: Point = (0.0, 0.0, 0.0)
ONE: Point = (1.0, 1.0, 1.0)
XYZ: tuple[Point, Point, Point] = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def _unit(axis: Point) -> None:
    point(axis)
    if abs(np.linalg.norm(axis) - 1) > 1e-10:
        raise ValueError("Expected a unit axis")


def _rise(t: NDArray) -> NDArray:
    x = np.clip(t, 0, 1)
    return x * x * (3 - 2 * x)


@dataclass(frozen=True)
class Radial:
    center: Point
    full_mm: float
    zero_mm: float

    def __post_init__(self) -> None:
        point(self.center)
        if not 0 <= self.full_mm < self.zero_mm or not isfinite(self.zero_mm):
            raise ValueError("Invalid radial taper")

    def weights(self, v: NDArray) -> NDArray:
        d = np.linalg.norm(v - self.center, axis=1)
        return 1 - _rise((d - self.full_mm) / (self.zero_mm - self.full_mm))

    def slope(self, offset: Point) -> float:
        return 1.5 * float(np.linalg.norm(offset)) / (self.zero_mm - self.full_mm)


@dataclass(frozen=True)
class Axial:
    """Zero, rise, plateau and fall along a unit axis measured from the frame origin."""

    axis: Point
    knots_mm: tuple[float, float, float, float]

    def __post_init__(self) -> None:
        _unit(self.axis)
        a, b, c, d = self.knots_mm
        if not a < b <= c < d or not all(map(isfinite, self.knots_mm)):
            raise ValueError("Invalid axial taper")

    def weights(self, v: NDArray) -> NDArray:
        a, b, c, d = self.knots_mm
        x = v @ self.axis
        return _rise((x - a) / (b - a)) * _rise((d - x) / (d - c))

    def slope(self, offset: Point) -> float:
        a, b, c, d = self.knots_mm
        return 1.5 * abs(float(np.dot(offset, self.axis))) / min(b - a, d - c)


@dataclass(frozen=True)
class Scale:
    minimum: float
    maximum: float
    evidence: str

    def __post_init__(self) -> None:
        if (
            not 0 < self.minimum <= self.maximum
            or not isfinite(self.maximum)
            or not self.evidence.strip()
        ):
            raise ValueError("Each changed axis needs positive scale bounds and source evidence")


@dataclass(frozen=True)
class Motion:
    """Cartesian product of declared options plus identity for each variable.

    Apply scale along the basis rows, then rotate around the world axis at
    pivot, then translate in world coordinates. A taper supports translation
    alone. Nonrigid motion requires independent local stretch limits.
    """

    parts: tuple[str, ...]
    pivot: Point
    offsets: tuple[Point, ...] = ()
    axis: Point | None = None
    degrees: tuple[float, ...] = ()
    factors: tuple[Point, ...] = ()
    bounds: tuple[Scale | None, Scale | None, Scale | None] = (None, None, None)
    basis: tuple[Point, Point, Point] = XYZ
    taper: Radial | Axial | None = None
    stretch: tuple[float, float] | None = None

    def __post_init__(self) -> None:
        _names(self.parts)
        if not all(
            isinstance(v, tuple)
            for v in (self.offsets, self.degrees, self.factors, self.bounds, self.basis)
        ):
            raise ValueError("Declare motion choices as tuples")
        point(self.pivot)
        for v in (*self.offsets, *self.factors, *self.basis):
            point(v)
        b = np.asarray(self.basis, dtype=float)
        if (
            b.shape != (3, 3)
            or not np.allclose(b @ b.T, np.eye(3), atol=1e-10, rtol=0)
            or np.linalg.det(b) <= 0
        ):
            raise ValueError("Expected a proper orthonormal scale basis")
        if bool(self.degrees) != (self.axis is not None) or not all(map(isfinite, self.degrees)):
            raise ValueError("Rotation requires an axis and finite angles")
        if self.axis is not None:
            _unit(self.axis)
        if len(self.bounds) != 3:
            raise ValueError("Expected XYZ scale bounds")
        for factors in self.factors:
            for factor, bound in zip(factors, self.bounds, strict=True):
                if factor != 1 and (
                    not isinstance(bound, Scale) or not bound.minimum <= factor <= bound.maximum
                ):
                    raise ValueError("Unsupported axis or factor outside scale bounds")
        if self.taper is not None and (
            not isinstance(self.taper, Radial | Axial) or self.degrees or self.factors
        ):
            raise ValueError("Only bounded translations support a taper")
        if (self.factors or self.taper is not None) and self.stretch is None:
            raise ValueError("Declare local stretch limits for nonrigid motion")
        if self.stretch is not None:
            lo, hi = self.stretch
            if not 0 < lo <= 1 <= hi or not isfinite(hi):
                raise ValueError("Invalid local stretch limits")

    def _options(self) -> tuple[tuple[Point, ...], tuple[float, ...], tuple[Point, ...]]:
        return (
            tuple(dict.fromkeys((ZERO, *self.offsets))),
            tuple(dict.fromkeys((0.0, *self.degrees))),
            tuple(dict.fromkeys((ONE, *self.factors))),
        )

    def choices(self) -> tuple[Transform, ...]:
        return tuple(
            Transform(self, offset, angle, factors)
            for offset, angle, factors in product(*self._options())
        )


@dataclass(frozen=True)
class Change:
    state: str
    part: str
    before: BytePin
    after: BytePin
    moved: int
    peak_mm: float
    min_stretch: float
    max_stretch: float


def _strain(before: NDArray, after: NDArray, rotation: NDArray) -> tuple[float, float]:
    # Compare normals after removing the intended rotation. Principal stretches
    # use a 2-D orthonormal basis per input triangle, so shear cannot hide in
    # edge-only length tests.
    def edges(tris: NDArray) -> tuple[NDArray, NDArray, NDArray]:
        a, b, c = tris.transpose(1, 0, 2)
        u, v = b - a, c - a
        return u, v, np.cross(u, v)

    u, v, n = edges(before)
    p, q, m = edges(after)
    if np.any(np.sum((n @ rotation.T) * m, axis=1) <= 0):
        raise ValueError("Collapsed, inverted or folded face")
    length = np.linalg.norm(u, axis=1, keepdims=True)
    along = np.sum(u * v, axis=1, keepdims=True) / length
    height = np.linalg.norm(n, axis=1, keepdims=True) / length
    x = p / length
    y = (q - along * x) / height
    singular = np.linalg.svd(np.stack((x, y), axis=1), compute_uv=False)
    return float(singular.min()), float(singular.max())


@dataclass(frozen=True)
class Transform:
    motion: Motion
    offset: Point
    degrees: float
    factors: Point

    @property
    def identity(self) -> bool:
        return self.offset == ZERO and self.degrees == 0 and self.factors == ONE

    def _apply(self, state: str, part: Part) -> tuple[Part, Change | None]:
        if self.identity:
            return part, None
        m = self.motion
        v = part.vertices.astype(float, copy=False)
        rotation = np.eye(3)
        if m.taper is not None:
            # det(I + offset ⊗ grad(weight)) = 1 + grad(weight) · offset.
            # The maximum slope of the cubic smoothstep is 1.5.
            if m.taper.slope(self.offset) >= 1:
                raise ValueError("Taper risks local inversion or collapse")
            w = v + m.taper.weights(v)[:, None] * self.offset
        elif self.degrees == 0 and self.factors == ONE:
            w = v + self.offset
        else:
            if self.degrees and m.axis is not None:
                x, y, z = m.axis
                skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
                theta = radians(self.degrees)
                rotation += sin(theta) * skew + (1 - cos(theta)) * (skew @ skew)
            basis = np.asarray(m.basis)
            scale = (basis.T * self.factors) @ basis if self.factors != ONE else np.eye(3)
            w = (v - m.pivot) @ (rotation @ scale).T + m.pivot + self.offset
        new = replace(part, vertices=w.astype(part.vertices.dtype))
        d = np.linalg.norm(new.vertices - v, axis=1)
        if not d.any():
            return part, None
        lo, hi = _strain(v[part.faces], new.vertices.astype(float)[part.faces], rotation)
        if m.stretch and (lo < m.stretch[0] - 1e-10 or hi > m.stretch[1] + 1e-10):
            raise ValueError(f"Local stretch outside bounds ({lo:.6g}, {hi:.6g})")
        return new, Change(
            state,
            part.name,
            part.geometry,
            new.geometry,
            int(np.count_nonzero(d)),
            float(d.max()),
            lo,
            hi,
        )
