"""Propose bounded, reversible changes to registered assemblies. No file I/O."""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import product
from math import dist, prod
from typing import Literal

import numpy as np

from .checks import Check, Evidence, distance_mm
from .model import Dimension, Fixed, Frame, Metric, Pair, Part, Site, Source, State, _names
from .motion import ZERO, Axial, Change, Motion, Radial, Scale, Transform
from .surfaces import surface_contacts

__all__ = [
    "Axial",
    "Change",
    "Check",
    "Dimension",
    "Fixed",
    "Frame",
    "Metric",
    "Motion",
    "Pair",
    "Part",
    "Radial",
    "Report",
    "Scale",
    "Site",
    "Source",
    "State",
    "Transform",
    "Trial",
    "calibrate",
    "distance_mm",
    "surface_contacts",
]


@dataclass(frozen=True)
class Trial:
    transforms: tuple[Transform, ...]
    changes: tuple[Change, ...]
    checks: tuple[Check, ...]
    affected_uses: tuple[str, ...]
    errors: tuple[str, ...] = ()

    @property
    def feasible(self) -> bool:
        return not self.errors and all(c.result == "pass" for c in self.checks)

    @property
    def rank(self) -> tuple[int, int, float, float]:
        return (
            len(self.affected_uses),
            len({c.part for c in self.changes}),
            max((c.peak_mm for c in self.changes), default=0.0),
            max((max(c.max_stretch - 1, 1 - c.min_stretch) for c in self.changes), default=0.0),
        )


@dataclass(frozen=True)
class Report:
    status: Literal["unchanged", "proposed", "unverified", "no-proposal", "contradiction"]
    original: tuple[State, ...]
    result: tuple[State, ...]
    motions: tuple[Motion, ...]
    trials: tuple[Trial, ...]
    selected: int | None
    options: int
    witnesses: tuple[str, ...] = ()


def _contradictions(
    states: tuple[State, ...], control: Trial, groups: dict[str, Motion]
) -> tuple[str, ...]:
    # A rigid translation cannot reduce distance to a fixed point by more
    # than its length. Do not infer impossibility from a failed search.
    witnesses = []
    for (state, rule), check in zip(
        ((s, r) for s in states for r in s.rules), control.checks, strict=True
    ):
        if not isinstance(rule, Site):
            continue
        for name, gap, _unit in check.values:
            motion = groups.get(name)
            if motion and (motion.degrees or motion.factors or motion.taper is not None):
                continue
            limit = max((dist(ZERO, t) for t in motion.offsets), default=0.0) if motion else 0.0
            vertices = next(p.vertices for p in state.parts if p.name == name)
            # Allow for packing the translated coordinates in the source dtype.
            rounding = 2 * np.finfo(vertices.dtype).eps * (float(np.abs(vertices).max()) + limit)
            if gap > limit + rule.tolerance_mm + rounding:
                witnesses.append(
                    f"{state.name}/{rule.name}/{name}: {gap:g} mm exceeds travel {limit:g} mm plus tolerance {rule.tolerance_mm:g} mm"
                )
    return tuple(witnesses)


def calibrate(
    states: tuple[State, ...], motions: tuple[Motion, ...] = (), *, max_options: int = 4096
) -> Report:
    """Search declared transforms jointly. Ties retain declaration order.

    Invalid declarations raise ValueError. Missing measurements prevent a
    proposal. Callers own the rule set and all downstream interpretation.
    """
    _names(tuple(s.name for s in states))
    if any(s.parts[0].frame != states[0].parts[0].frame for s in states):
        raise ValueError("All states must share one registered subject and frame")
    members = [{p.name for p in s.parts} for s in states]
    groups: dict[str, Motion] = {}
    for motion in motions:
        linked = set(motion.parts)
        if linked & groups.keys() or not any(linked <= names for names in members):
            raise ValueError("Overlapping or absent motion group")
        if any(linked & names and not linked <= names for names in members):
            raise ValueError("Incomplete linked group in a state")
        groups.update(dict.fromkeys(linked, motion))
    options = prod(len(axis) for motion in motions for axis in motion._options())
    if type(max_options) is not int or options > max_options:
        raise ValueError("Declared search exceeds option budget")
    choices = tuple(m.choices() for m in motions)
    trials: list[Trial] = []
    references: dict[tuple[str, str], Check] = {}
    original = tuple(Evidence(s) for s in states)
    best = None
    result = states
    for steps in product(*choices):
        transforms = tuple(t for t in steps if not t.identity)
        by_part = {name: t for t in transforms for name in t.motion.parts}
        changes, checks, errors, candidate = [], [], [], []
        uses = set()
        for state, base in zip(states, original, strict=True):
            parts = base.original.copy()
            failed = False
            for part in state.parts:
                if part.name not in by_part:
                    continue
                try:
                    with np.errstate(over="raise", invalid="raise", divide="raise"):
                        updated, change = by_part[part.name]._apply(state.name, part)
                except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
                    errors.append(f"{state.name}/{part.name}: {exc}")
                    failed = True
                    continue
                if change is not None:
                    parts[part.name] = updated
                    changes.append(change)
                    uses.update(part.uses or (state.name,))
            if failed:
                continue
            evidence = Evidence(state, base) if trials else base
            for rule in state.rules:
                previous = references[state.name, rule.name] if trials else None
                checks.append(evidence.check(rule, parts, previous))
            candidate.append(replace(state, parts=tuple(parts.values())))
        trial = Trial(transforms, tuple(changes), tuple(checks), tuple(sorted(uses)), tuple(errors))
        trials.append(trial)
        if not transforms:
            references = {(c.state, c.rule): c for c in checks}
            if trial.feasible:
                return Report("unchanged", states, states, motions, (trial,), 0, options)
            if any(c.result == "unverified" for c in checks):
                return Report("unverified", states, states, motions, (trial,), None, options)
            witnesses = _contradictions(states, trial, groups)
            if witnesses:
                return Report(
                    "contradiction", states, states, motions, (trial,), None, options, witnesses
                )
        if trial.feasible and (best is None or trial.rank < trials[best].rank):
            best = len(trials) - 1
            result = tuple(candidate)
    if best is not None:
        return Report("proposed", states, result, motions, tuple(trials), best, options)
    missing = any(c.result == "unverified" for t in trials for c in t.checks)
    return Report(
        "unverified" if missing else "no-proposal",
        states,
        states,
        motions,
        tuple(trials),
        None,
        options,
    )
