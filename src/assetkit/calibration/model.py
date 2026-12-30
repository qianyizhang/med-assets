"""Inputs already decoded and registered by the assembly owner."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import InitVar, dataclass, field
from hashlib import sha256
from math import isfinite
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from ..entities import BytePin, CoordinateFrame
from ..occupancy import Grid, Occupancy, Point


def point(value: Point) -> None:
    if not isinstance(value, tuple) or len(value) != 3 or not all(map(isfinite, value)):
        raise ValueError("Expected a finite XYZ tuple")


def _names(names: tuple[str, ...]) -> None:
    if (
        not isinstance(names, tuple)
        or not names
        or len(set(names)) != len(names)
        or not all(n.strip() for n in names)
    ):
        raise ValueError("Expected distinct nonempty names")


@dataclass(frozen=True)
class Frame:
    id: str
    subject: str
    coordinates: CoordinateFrame

    def __post_init__(self) -> None:
        c = self.coordinates
        if not self.id.strip() or not self.subject.strip() or not (c.evidence or "").strip():
            raise ValueError("Missing frame, subject or registration evidence")
        if c.convention not in ("anatomy-local-mm", "packed-mesh-mm") or c.units != "mm":
            raise ValueError("Register points and directed axes in millimetres before calibration")


@dataclass(frozen=True)
class Source:
    """Check the owner's byte pin once. The decoder owns raw-to-registered correspondence."""

    id: str
    pin: BytePin
    raw: InitVar[bytes]

    def __post_init__(self, raw: bytes) -> None:
        if not self.id.strip() or not raw or BytePin(sha256(raw).hexdigest(), len(raw)) != self.pin:
            raise ValueError("Missing source identity or byte pin mismatch")


@dataclass(frozen=True, eq=False)
class Part:
    """A named surface. Own read-only buffers, preserving float32 packing where supplied."""

    name: str
    frame: Frame
    source: Source
    vertices: NDArray = field(repr=False)
    faces: NDArray = field(repr=False)
    uses: tuple[str, ...] = ()
    geometry: BytePin = field(init=False)

    def __post_init__(self) -> None:
        if not self.name.strip() or not isinstance(self.source, Source):
            raise ValueError("Missing part name or verified source")
        if self.uses:
            _names(self.uses)
        v, f = self.vertices, self.faces
        if any(a.ndim != 2 or not len(a) or a.shape[1] != 3 for a in (v, f)):
            raise ValueError("Expected XYZ points and triangular faces")
        if v.dtype.kind not in "fiu" or not np.isfinite(v).all():
            raise ValueError("Nonfinite or unsupported vertices")
        if f.dtype.kind not in "iu" or f.min() < 0 or f.max() >= len(v):
            raise ValueError("Invalid triangle indices")
        digest = sha256()
        size = 0
        for name, values, dtype in (
            ("vertices", v, "<f4" if v.dtype == np.float32 else "<f8"),
            ("faces", f, "<i8"),
        ):
            raw = values.astype(dtype, copy=False).tobytes()
            header = f"{dtype}:{len(values)}:".encode()
            digest.update(header)
            digest.update(raw)
            size += len(header) + len(raw)
            object.__setattr__(self, name, np.frombuffer(raw, dtype).reshape(-1, 3))
        object.__setattr__(self, "geometry", BytePin(digest.hexdigest(), size))


@dataclass(frozen=True)
class Site:
    """All named surfaces must independently reach a registered location."""

    name: str
    parts: tuple[str, ...]
    point: Point
    tolerance_mm: float


@dataclass(frozen=True)
class Fixed:
    """Protect specified vertex indices in the registered input, including whole end rings."""

    name: str
    part: str
    indices: tuple[int, ...]
    tolerance_mm: float = 0


@dataclass(frozen=True)
class Dimension:
    """A distance between two (part name, vertex index) landmarks."""

    name: str
    start: tuple[str, int]
    end: tuple[str, int]
    minimum_mm: float
    maximum_mm: float


@dataclass(frozen=True)
class Metric:
    """A deterministic, finite owner measurement such as a maximum thickness error."""

    name: str
    measure: Callable[[Mapping[str, Part]], float]
    unit: str
    minimum: float
    maximum: float


@dataclass(frozen=True)
class Pair:
    """Check forbidden interior, escaped first part, or an attachment inside a fixed box.

    An attachment must retain its original contact in the box. Any crossing
    component counts as off-site. Set protect_only to keep an existing issue
    open while forbidding regressions, including changes to its location.
    For channels sharing one label, require_face_gap adds a strict grid
    constraint even if source intrusion is only being monitored.
    """

    name: str
    first: str
    second: str
    kind: Literal["separate", "contain", "attachment"] = "separate"
    site: tuple[Point, Point] | None = None
    protect_only: bool = False
    require_face_gap: bool = False


type Rule = Site | Fixed | Dimension | Metric | Pair


@dataclass(frozen=True)
class State:
    name: str
    parts: tuple[Part, ...]
    rules: tuple[Rule, ...]
    grid: Grid | None = None
    sample: Callable[[Part, Grid], Occupancy] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.parts, tuple) or not isinstance(self.rules, tuple):
            raise ValueError("Declare state parts and rules as tuples")
        _names((self.name,))
        _names(tuple(p.name for p in self.parts))
        _names(tuple(r.name for r in self.rules))
        frame = self.parts[0].frame
        if not isinstance(frame, Frame) or any(p.frame != frame for p in self.parts):
            raise ValueError("Mixed frames or subjects")
        if (self.grid is None) != (self.sample is None) or (
            self.grid is not None and self.grid.frame != frame.id
        ):
            raise ValueError("Provide both a registered grid and its independent sampler")
        named = {p.name: p for p in self.parts}

        def vertex(name: str, index: int) -> None:
            if (
                name not in named
                or type(index) is not int
                or not 0 <= index < len(named[name].vertices)
            ):
                raise ValueError("Unknown part or vertex index")

        for rule in self.rules:
            if isinstance(rule, Site | Fixed):
                if not isfinite(rule.tolerance_mm) or rule.tolerance_mm < 0:
                    raise ValueError("Expected a nonnegative site tolerance")
                if isinstance(rule, Site):
                    point(rule.point)
                    _names(rule.parts)
                    if not named.keys() >= set(rule.parts):
                        raise ValueError("Missing site member")
                else:
                    if not rule.indices:
                        raise ValueError("Empty fixed site")
                    for index in rule.indices:
                        vertex(rule.part, index)
            elif isinstance(rule, Dimension | Metric):
                if isinstance(rule, Dimension):
                    vertex(*rule.start)
                    vertex(*rule.end)
                    lo, hi = rule.minimum_mm, rule.maximum_mm
                    if lo < 0:
                        raise ValueError("A dimension cannot be negative")
                else:
                    if not rule.unit.strip() or not callable(rule.measure):
                        raise ValueError("Expected a measurement with units")
                    lo, hi = rule.minimum, rule.maximum
                if not isfinite(lo) or not isfinite(hi) or lo > hi:
                    raise ValueError("Invalid measurement bounds")
            elif isinstance(rule, Pair):
                _names((rule.first, rule.second))
                if rule.first not in named or rule.second not in named:
                    raise ValueError("Missing pair member")
                if rule.require_face_gap and rule.kind != "separate":
                    raise ValueError("A face gap is only defined for separate parts")
                if rule.kind not in ("separate", "contain", "attachment") or (
                    (rule.site is not None) != (rule.kind == "attachment")
                ):
                    raise ValueError("Only attachments require a registered site")
                if rule.site is not None:
                    lower, upper = rule.site
                    point(lower)
                    point(upper)
                    if any(a >= b for a, b in zip(lower, upper, strict=True)):
                        raise ValueError("Invalid attachment box")
            else:
                raise ValueError("Unsupported rule")
