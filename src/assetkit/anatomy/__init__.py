"""Report spatial evidence for named parts. Registration and expectations belong to the caller."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from assetkit.occupancy import Mask, Occupancy, Relation, compare, components

type Status = Literal["clear", "flag", "unverified"]
type Rule = tuple[str, str, Relation]


@dataclass(frozen=True)
class Finding:
    check: Literal["occupancy", "sampling", "identity", "plane", "path", "regression"]
    subject: str
    status: Status
    evidence: dict[str, int | float | str]


@dataclass(frozen=True)
class Part:
    support: Occupancy
    # Number of filled source pieces, excluding cavity shells.
    pieces: int
    # Optional signed-solid evidence for pairs on the same frame.
    intersections_mm3: Mapping[str, float] = field(default_factory=dict)


def inspect_assembly(parts: Mapping[str, Part], rules: Sequence[Rule]) -> list[Finding]:
    """Compare registered solids to independently rasterized supports before material assignment."""
    findings = []
    if len({part.support.grid for part in parts.values()}) > 1:
        raise ValueError("Mixed assembly grids")
    for name, part in parts.items():
        if name != part.support.name or part.pieces < 1:
            raise ValueError("Expected a named, nonempty source solid")
        c = components(part.support.mask)
        n = len(c.corners)
        # Count changes alone cannot distinguish lost pieces from mergers.
        change = (
            "dropout"
            if not n
            else "fewer"
            if n < part.pieces
            else "split"
            if n > part.pieces
            else "adjacency-sensitive"
            if c.sensitive
            else "stable"
        )
        findings.append(
            Finding(
                "sampling",
                name,
                "clear" if change == "stable" else "flag",
                dict(
                    source=part.pieces,
                    native26=n,
                    native6=len(c.faces),
                    cells=c.cells,
                    excessCells=sum(c.corners[part.pieces :]),
                    change=change,
                ),
            )
        )
    for a, b, relation in rules:
        key = f"{a} {relation} {b}"
        if a not in parts or b not in parts:
            findings.append(Finding("occupancy", key, "unverified", dict(reason="missing part")))
            continue
        pair = compare(parts[a].support, parts[b].support)
        outcome = pair.check(relation)
        source = parts[a].intersections_mm3.get(b)
        reverse = parts[b].intersections_mm3.get(a)
        if source is None:
            source = reverse
        elif reverse is not None and source != reverse:
            raise ValueError("Conflicting intersection measurements")
        evidence: dict[str, int | float | str] = dict(
            shared=pair.shared.cells,
            joins6=len(pair.shared.faces),
            joins26=len(pair.shared.corners),
            sampled=outcome,
        )
        if source is not None:
            if not np.isfinite(source) or source < 0:
                raise ValueError("Invalid source intersection")
            evidence["intersectionMm3"] = source
            if (relation == "separate" and source > 0) or (
                relation in ("intersect", "single-join") and source == 0
            ):
                outcome = "review"
        findings.append(
            Finding(
                "occupancy",
                key,
                "clear"
                if outcome == "match"
                else "unverified"
                if outcome == "unavailable"
                else "flag",
                evidence,
            )
        )
    return findings


def identify(target: str, masks: Mapping[str, Mask], rivals: Sequence[str]) -> Finding:
    """Report competing memberships at corresponding samples, regardless of material ID."""
    if not rivals or target in rivals:
        raise ValueError("Expected distinct competing identities")
    if any(k not in masks for k in (target, *rivals)):
        return Finding("identity", target, "unverified", dict(reason="missing mask"))
    selected = masks[target]
    shared = np.zeros_like(selected, dtype=bool)
    for key in (target, *rivals):
        if masks[key].shape != selected.shape or masks[key].dtype != np.bool_:
            raise ValueError("Expected aligned Boolean identity masks")
        if key != target:
            shared |= masks[key]
    n = int(selected.sum())
    ambiguous = int((selected & shared).sum())
    return Finding(
        "identity",
        target,
        "unverified" if not n else "flag" if ambiguous else "clear",
        dict(samples=n, ambiguous=ambiguous, exclusive=n - ambiguous, rivals=", ".join(rivals)),
    )
