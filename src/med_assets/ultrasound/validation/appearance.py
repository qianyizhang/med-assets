"""Report visible boundary and identity risks on registered grayscale frames.

Supply native images and independent, already projected part masks. Masks may
overlap. Never derive them from intensity or a winning tissue label. These
measurements are development screens, not evidence that anyone read a scan.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from math import dist, sqrt

import numpy as np
from numpy.typing import NDArray

from . import Task

type Mask = NDArray[np.bool_]


@dataclass(frozen=True)
class Settings:
    band_px: int = 3
    minimum_samples: int = 8
    contrast_levels: float = 10
    rival_ratio: float = 1.5

    def __post_init__(self) -> None:
        if any(type(n) is not int or n < 1 for n in (self.band_px, self.minimum_samples)):
            raise ValueError("Expected positive band width and minimum sample count")
        if not (0 < self.contrast_levels <= 255 and 1 <= self.rival_ratio < float("inf")):
            raise ValueError("Invalid appearance thresholds")


@dataclass(frozen=True)
class Boundary:
    pixels: int
    center: tuple[float, float] | None
    inner_samples: int
    outer_samples: int
    contrast: float | None = None
    spread: float | None = None
    weak: bool | None = None

    @property
    def prominence(self) -> float | None:
        return None if self.contrast is None else abs(self.contrast) * sqrt(self.pixels)


@dataclass(frozen=True)
class Rival:
    target: str
    other: str
    shared: int
    adjacent: int
    separation_px: float | None
    dominant: bool | None


@dataclass(frozen=True)
class Observation:
    key: str
    shape: tuple[int, int]
    boundaries: Mapping[str, Boundary]
    rivals: tuple[Rival, ...]
    missing: tuple[str, ...]


def _expand(mask: Mask, width: int) -> Mask:
    # A square band in display pixels. Padding is never measured as anatomy.
    result = mask
    for axis in (0, 1):
        padding = [(0, 0), (0, 0)]
        padding[axis] = (width, width)
        padded = np.pad(result, padding)
        windows = np.lib.stride_tricks.sliding_window_view(padded, 2 * width + 1, axis=axis)
        result = windows.any(axis=-1)
    return result


def _measure(
    image: NDArray[np.uint8], valid: Mask, mask: Mask, outer: Mask, settings: Settings
) -> Boundary:
    y, x = np.nonzero(mask)
    center = (float(x.mean()), float(y.mean())) if len(y) else None
    inner = mask & _expand(valid & ~mask, settings.band_px)
    sizes = (len(x), center, int(inner.sum()), int(outer.sum()))
    if min(sizes[2], sizes[3]) < settings.minimum_samples:
        return Boundary(*sizes)
    a, b = (np.percentile(image[m], (25, 50, 75)) for m in (inner, outer))
    contrast = float(a[1] - b[1])
    spread = float(max(a[2] - a[0], b[2] - b[0]))
    weak = contrast == 0 or (abs(contrast) < settings.contrast_levels and abs(contrast) < spread)
    return Boundary(*sizes, contrast, spread, weak)


def observe(
    key: str,
    task: Task,
    image: NDArray[np.uint8],
    valid: Mask,
    masks: Mapping[str, Mask],
    settings: Settings = Settings(),
) -> Observation:
    """Screen each declared role independently at teaching size.

    An absent mask key means unknown. An empty mask means the registered
    part is outside the valid image. Neither supplies a contrast estimate.
    Context and map-only tasks remain distinguishable to the caller.
    """
    if not key.strip() or image.dtype != np.uint8 or image.ndim != 2 or not image.size:
        raise ValueError("Expected a named, nonempty 8-bit grayscale image")
    if any(m.shape != image.shape or m.dtype != np.bool_ for m in (valid, *masks.values())):
        raise ValueError("Expected aligned Boolean display masks")
    if settings.band_px >= min(image.shape) or not valid.any():
        raise ValueError("Insufficient display support")
    missing = tuple(sorted(task.names - masks.keys()))
    visible = {k: masks[k] & valid for k in sorted(task.names - set(missing))}
    measured = {}
    rivals = []
    bands = {}
    for name, m in visible.items():
        outer = valid & ~m & _expand(m, settings.band_px)
        measured[name] = _measure(image, valid, m, outer, settings)
        bands[name] = outer
    for a, b in task.rivals:
        if a not in measured or b not in measured:
            continue
        left, right = measured[a], measured[b]
        distance = None
        if left.center is not None and right.center is not None:
            distance = dist(left.center, right.center)
        x, y = left.prominence, right.prominence
        dominant = None if x is None or y is None else y > 0 and y >= x * settings.rival_ratio
        rivals.append(
            Rival(
                a,
                b,
                int((visible[a] & visible[b]).sum()),
                int((bands[a] & visible[b]).sum()),
                distance,
                dominant,
            )
        )
    return Observation(key, image.shape, measured, tuple(rivals), missing)


@dataclass(frozen=True)
class Transition:
    target: str
    other: str | None
    reason: str


def transitions(task: Task, before: Observation, after: Observation) -> list[Transition]:
    """Compare ordered adjacent sections or phases in the same presentation.

    Compare in both directions for a reversible sweep. The caller establishes
    case, scale and orientation correspondence and reports missing evidence.
    """
    if before.key == after.key or before.shape != after.shape:
        raise ValueError("Expected different exposures with matching display dimensions")
    a, b = before.boundaries, after.boundaries
    alerts = []
    required = set(task.targets) - set(task.context) - set(task.alternatives)
    for name in sorted(required & a.keys() & b.keys()):
        if a[name].pixels and not b[name].pixels:
            alerts.append(Transition(name, None, "target lost"))
    if task.alternatives and set(task.alternatives) <= a.keys() & b.keys():
        counts = [sum(bool(side[n].pixels) for n in task.alternatives) for side in (a, b)]
        if counts[1] < task.minimum <= counts[0]:
            alerts.append(Transition(" / ".join(task.alternatives), None, "group lost"))
    for name, other in task.rivals:
        if not {name, other} <= a.keys() & b.keys():
            continue
        u, v, x, y = a[name], a[other], b[name], b[other]
        if u.center is None or v.center is None or x.center is None or y.center is None:
            continue
        if (u.pixels - v.pixels) * (x.pixels - y.pixels) < 0:
            alerts.append(Transition(name, other, "area order reversed"))
        if dist(u.center, y.center) < dist(u.center, x.center):
            alerts.append(Transition(name, other, "rival closer to previous target"))
    return alerts
