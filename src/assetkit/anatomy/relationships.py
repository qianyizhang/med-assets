"""Compare one registered relationship at a time. No cross-case scoring or approval."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

type RuleKind = Literal[
    "separate", "contain", "attachment", "origin", "bounded", "review", "pending"
]
type Outcome = Literal["block", "unverified", "review", "pending", "open", "clear", "resolved"]


@dataclass(frozen=True)
class Measurement:
    """For enforced rules quantify the prohibited portion only.

    For separation this is shared interior. For containment it is escaped
    volume. For a required attachment it excludes the registered primary site.
    Keys for exposure identify the exact acquisition, position and beam band.
    """

    mm3: float
    cells: int
    pieces: int
    groups: int
    faces: int
    location: str
    exposure: frozenset[str] = frozenset()
    site: Literal["intact", "lost", "changed"] = "intact"
    grid: str = ""
    available: bool = True

    def __post_init__(self):
        if (
            type(self.mm3) not in (int, float)
            or not math.isfinite(self.mm3)
            or self.mm3 < 0
            or any(
                type(v) is not int or v < 0
                for v in (self.cells, self.pieces, self.groups, self.faces)
            )
        ):
            raise ValueError("Invalid relationship measurements")
        if (
            self.site not in ("intact", "lost", "changed")
            or not self.groups <= self.faces <= self.cells
        ):
            raise ValueError("Invalid join or adjacency evidence")
        if bool(self.cells) != bool(self.groups):
            raise ValueError("Missing sampled group count")

    @property
    def violation(self) -> bool:
        return bool(self.mm3 or self.cells or self.pieces or self.site == "lost")


@dataclass(frozen=True)
class Decision:
    result: Outcome
    reasons: tuple[str, ...]


def compare_relationship(
    kind: RuleKind, reference: Measurement, candidate: Measurement | None
) -> Decision:
    """Compare observations made on the same lattice, in a caller-established frame."""
    if kind not in ("separate", "contain", "attachment", "origin", "bounded", "review", "pending"):
        raise ValueError(f"Unknown relationship {kind}")
    if candidate is None or not candidate.available or not reference.available:
        return Decision("unverified", ("missing part, support or source evidence",))
    if not reference.grid or candidate.grid != reference.grid:
        return Decision("unverified", ("repeat sampling on the reference grid",))

    if not reference.location or not candidate.location:
        return Decision("unverified", ("missing registered location",))
    changed = []
    if candidate.location != reference.location:
        changed.append("changed contact location or extent")
    if candidate.exposure - reference.exposure:
        changed.append("new exposure")
    if candidate.site == "changed":
        changed.append("seam, footprint or attachment changed")
    if kind in ("bounded", "review", "pending"):
        if candidate != reference and not changed:
            changed.append("changed membership or sampling")
        if not changed and kind != "bounded":
            return Decision("pending", ("original review outstanding",))
        return Decision("review" if changed else "clear", tuple(changed))

    stops = []
    if candidate.site == "lost":
        stops.append("required site lost")
    if candidate.mm3 > reference.mm3:
        stops.append("increased source violation")
    if candidate.cells > reference.cells:
        stops.append("increased shared or escaped cells")
    if candidate.pieces > reference.pieces:
        stops.append("additional forbidden source component")
    if candidate.groups > reference.groups:
        # A diagonal-only difference is a review signal, not proof of another join.
        if candidate.faces == reference.faces and candidate.pieces == reference.pieces:
            changed.append("adjacency-sensitive split")
        else:
            stops.append("additional sampled contact")
    if stops:
        return Decision("block", tuple(stops + changed))
    if candidate.faces != reference.faces and candidate.groups == reference.groups:
        changed.append("face adjacency changed")
    if not candidate.violation and reference.violation:
        # Removal itself moves the boundary to the empty set.
        changed = [reason for reason in changed if reason != "changed contact location or extent"]
    if changed:
        return Decision("review", tuple(changed))
    if candidate.violation:
        return Decision("open", ("existing violation remains",))
    return Decision("resolved" if reference.violation else "clear", ())
