"""Independent evidence for named sites, dimensions, solids and native sampling."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from hashlib import sha256
from math import isfinite
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

import numpy as np
from numpy.typing import NDArray

from ..anatomy.relationships import Measurement, compare_relationship
from ..occupancy import Occupancy, Point, components
from .model import Dimension, Fixed, Metric, Pair, Part, Rule, Site, State

if TYPE_CHECKING:
    from ..solids import Solid


@dataclass(frozen=True)
class Check:
    state: str
    rule: str
    result: Literal["pass", "reject", "review", "unverified"]
    values: tuple[tuple[str, float, str], ...]
    reasons: tuple[str, ...] = ()
    relationship: Measurement | None = None
    site: str = ""


def distance_mm(part: Part, location: Point) -> float:
    """Nearest surface distance, including triangle interiors and open boundaries."""
    a, b, c = (part.vertices[part.faces].astype(float) - location).transpose(1, 0, 2)

    def dot(x: NDArray, y: NDArray) -> NDArray:
        return np.einsum("ij,ij->i", x, y)

    n = np.cross(b - a, c - a)
    area = dot(n, n)
    inside = area > 0
    if not inside.any():
        raise ValueError("No nondegenerate triangles")
    best = np.inf
    for x, y in ((a, b), (b, c), (c, a)):
        edge = y - x
        inside &= dot(n, np.cross(x, y)) >= 0
        length = dot(edge, edge)
        t = np.divide(-dot(x, edge), length, out=np.zeros_like(length), where=length > 0)
        q = x + np.clip(t, 0, 1)[:, None] * edge
        best = min(best, float(dot(q, q).min()))
    if inside.any():
        best = min(best, float(np.min(dot(a, n)[inside] ** 2 / area[inside])))
    return float(np.sqrt(best))


def _identity(points: NDArray) -> str:
    # Independent of the order returned by solid decomposition.
    return sha256(points[np.lexsort(points.T)].astype("<f8").tobytes()).hexdigest()


def _solid_contact(a: Solid, b: Solid, rule: Pair) -> tuple[float, int, str, float, str]:
    from ..solids import measure

    hit = a.body - b.body if rule.kind == "contain" else a.intersection(b)
    value = measure(hit)
    if rule.site is None:
        location = _identity(hit.to_mesh64().vert_properties[:, :3]) if value.pieces else ""
        return value.mm3, len(value.pieces), location, 0, ""
    lower, upper = rule.site
    allowed, outside = [], []
    for piece in hit.decompose():
        box = piece.bounding_box()
        inside = np.all(np.asarray(box[:3]) >= lower) and np.all(np.asarray(box[3:]) <= upper)
        signature = _identity(piece.to_mesh64().vert_properties[:, :3])
        (allowed if inside else outside).append((signature, piece.volume()))
    return (
        sum(v for _, v in outside),
        sum(v > 0 for _, v in outside),
        repr(sorted(h for h, _ in outside)),
        sum(v for _, v in allowed),
        repr(sorted(h for h, _ in allowed)) if allowed else "",
    )


def _sample_contact(a: Occupancy, b: Occupancy, rule: Pair) -> tuple[int, int, int, str, int, str]:
    if not a.cells or not b.cells:
        raise ValueError("Empty sampled part")
    shared = a.shared(b)
    indices = shared.indices()
    if rule.kind == "contain":
        indices = np.setdiff1d(a.indices(), indices, assume_unique=True)
    site = np.empty(0, dtype=np.intp)
    if rule.site is not None:
        lower, upper = rule.site
        xyz = np.stack(np.unravel_index(indices, a.grid.dims[::-1])[::-1], axis=1)
        points = xyz * a.grid.spacing + a.grid.origin
        inside = np.all((points >= lower) & (points <= upper), axis=1)
        site, indices = indices[inside], indices[~inside]
    mask = np.zeros_like(a.mask)
    for_axis = np.unravel_index(indices, a.grid.dims[::-1])
    mask[tuple(v - i for v, i in zip(for_axis, a.start[::-1], strict=True))] = True
    counts = components(mask)
    return (
        counts.cells,
        len(counts.corners),
        len(counts.faces),
        sha256(indices.astype("<i8").tobytes()).hexdigest(),
        len(site),
        sha256(site.astype("<i8").tobytes()).hexdigest(),
    )


class Evidence:
    """Keep the original state cached, discarding changed geometry after each trial."""

    def __init__(self, state: State, base: Evidence | None = None):
        self.state = state
        self.original = {p.name: p for p in state.parts}
        self.solids: dict[Part, Solid] = {} if base is None else base.solids.copy()
        self.masks: dict[Part, Occupancy] = {} if base is None else base.masks.copy()

    def solid(self, p: Part) -> Solid:
        from ..solids import Solid

        if p not in self.solids:
            self.solids[p] = Solid.from_mesh(p.frame.id, p.vertices, p.faces)
        return self.solids[p]

    def mask(self, p: Part) -> Occupancy:
        grid, sample = self.state.grid, self.state.sample
        if grid is None or sample is None:
            raise ValueError("Missing registered grid or sampler")
        if p not in self.masks:
            mask = sample(p, grid)
            if not isinstance(mask, Occupancy) or mask.name != p.name or mask.grid != grid:
                raise ValueError("Sampler returned a different part or grid")
            self.masks[p] = mask
        return self.masks[p]

    def pair(self, rule: Pair, a: Part, b: Part, previous: Check | None) -> Check:
        state = self.state
        name = rule.name
        values: list[tuple[str, float, str]] = []
        gaps = []
        mm3, pieces, source, site_volume, surface = 0.0, 0, "", 0.0, ""
        cells, groups, faces, indices, site_count, footprint = 0, 0, 0, "", 0, ""
        try:
            mm3, pieces, source, site_volume, surface = _solid_contact(
                self.solid(a), self.solid(b), rule
            )
            values.extend((("forbidden", mm3, "mm³"), ("components", pieces, "pieces")))
            if rule.site:
                values.append(("site", site_volume, "mm³"))
        except (ValueError, ImportError) as exc:
            gaps.append(f"surface: {exc}")
        neighbors = None
        if rule.require_face_gap and state.grid is None:
            gaps.append("sampling: face gap requires a registered grid")
        if state.grid is not None:
            try:
                cells, groups, faces, indices, site_count, footprint = _sample_contact(
                    self.mask(a), self.mask(b), rule
                )
                values.extend(
                    (
                        ("forbidden", cells, "cells"),
                        ("26-neighbor", groups, "groups"),
                        ("6-neighbor", faces, "groups"),
                    )
                )
                if rule.site:
                    values.append(("site", site_count, "cells"))
                if rule.kind == "separate" and not cells:
                    neighbors = self.mask(a).neighbors(self.mask(b))
                    values.extend(
                        (
                            ("face", neighbors.faces, "pairs"),
                            ("edge", neighbors.edges, "pairs"),
                            ("corner", neighbors.corners, "pairs"),
                        )
                    )
            except (ValueError, ImportError) as exc:
                gaps.append(f"sampling: {exc}")
        if gaps:
            return Check(state.name, name, "unverified", tuple(values), tuple(gaps))
        # An unsampled surface is its own measurement domain. Do not emit cell
        # values for it or compare it to a sampled state.
        measurement = Measurement(
            mm3,
            cells,
            pieces,
            groups,
            faces,
            f"{source}.{indices}",
            grid=repr(state.grid) if state.grid else "surface-only",
        )
        site = f"{surface}.{footprint}"
        if rule.site and not surface:
            measurement = replace(measurement, site="lost")
        elif rule.site and previous and previous.site != site:
            measurement = replace(measurement, site="changed")
        ref = previous.relationship if previous else measurement
        if ref is None:
            return Check(state.name, name, "unverified", tuple(values), ("missing reference",))
        decision = compare_relationship(rule.kind, ref, measurement)
        result: Literal["pass", "reject", "review", "unverified"] = "pass"
        if decision.result in ("review", "unverified"):
            result = "review" if decision.result == "review" else "unverified"
        elif decision.result == "block" or (decision.result == "open" and not rule.protect_only):
            result = "reject"
        reasons = decision.reasons
        if neighbors is not None and neighbors.first_face is not None:
            reasons += (f"adjacent cells {neighbors.first_face} share a face",)
        if rule.require_face_gap and (cells or (neighbors and neighbors.faces)):
            result = "reject"
            reasons += ("required face gap missing",)
        return Check(state.name, name, result, tuple(values), reasons, measurement, site)

    def check(self, rule: Rule, parts: Mapping[str, Part], previous: Check | None) -> Check:
        try:
            if isinstance(rule, Pair):
                return self.pair(rule, parts[rule.first], parts[rule.second], previous)
            if isinstance(rule, Site):
                values = tuple((n, distance_mm(parts[n], rule.point), "mm") for n in rule.parts)
                lo, hi = 0, rule.tolerance_mm
            elif isinstance(rule, Fixed):
                i = np.asarray(rule.indices)
                delta = parts[rule.part].vertices[i] - self.original[rule.part].vertices[i]
                values = ((rule.part, float(np.linalg.norm(delta, axis=1).max()), "mm"),)
                lo, hi = 0, rule.tolerance_mm
            elif isinstance(rule, Dimension):
                a, b = (parts[n].vertices[i].astype(float) for n, i in (rule.start, rule.end))
                values = (("distance", float(np.linalg.norm(a - b)), "mm"),)
                lo, hi = rule.minimum_mm, rule.maximum_mm
            elif isinstance(rule, Metric):
                values = (
                    (rule.name, float(rule.measure(MappingProxyType(dict(parts)))), rule.unit),
                )
                lo, hi = rule.minimum, rule.maximum
            else:
                raise ValueError("Unsupported rule")
            if not all(isfinite(v) for _, v, _ in values):
                raise ValueError("Nonfinite measurement")
            reasons = tuple(
                f"{n} outside [{lo:g}, {hi:g}] {u}" for n, v, u in values if not lo <= v <= hi
            )
            return Check(
                self.state.name, rule.name, "reject" if reasons else "pass", values, reasons
            )
        except (ValueError, ImportError) as exc:
            return Check(self.state.name, rule.name, "unverified", (), (str(exc),))
