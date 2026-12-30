"""Compare the same ordered cuts across a control, trial and independent return capture."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from string import hexdigits

from assetkit.anatomy import Finding


@dataclass(frozen=True)
class Frame:
    frame: int
    scan: str
    map: str
    support: float

    def __post_init__(self) -> None:
        if type(self.frame) is not int or self.frame < 1:
            raise ValueError("Expected a one-based frame index")
        if any(len(h) != 64 or set(h) - set(hexdigits.lower()) for h in (self.scan, self.map)):
            raise ValueError("Expected lowercase scan and tissue SHA-256")
        if (
            isinstance(self.support, bool)
            or not isfinite(self.support)
            or not 0 <= self.support <= 1
        ):
            raise ValueError("Invalid aperture support")


type Captures = Mapping[str, Sequence[Frame]]


def compare_sweeps(
    expected: Mapping[str, int],
    control: Captures,
    trial: Captures,
    restored: Captures,
    *,
    targets: set[str],
) -> list[Finding]:
    """The caller declares the full dependent set and intended changes before comparison."""
    if not expected or not targets <= expected.keys() or any(n < 1 for n in expected.values()):
        raise ValueError("Invalid comparison scope")
    result = []
    for key in sorted(set(expected) | set(control) | set(trial) | set(restored)):
        sets = [s.get(key, ()) for s in (control, trial, restored)]
        if key not in expected or any(
            [f.frame for f in seq] != list(range(1, expected[key] + 1)) for seq in sets
        ):
            result.append(
                Finding(
                    "regression",
                    key,
                    "unverified",
                    dict(reason="missing, extra or unordered capture"),
                )
            )
            continue
        before, after, rollback = sets
        changed = [x.frame for x, y in zip(before, after, strict=True) if x != y]
        drift = [x.frame for x, y in zip(before, rollback, strict=True) if x != y]
        unexpected = len(changed) if key not in targets else 0
        result.append(
            Finding(
                "regression",
                key,
                "flag" if drift or unexpected else "clear",
                dict(
                    frames=len(before),
                    changed=len(changed),
                    outside=unexpected,
                    rollback=len(drift),
                    changedFrames=",".join(map(str, changed)),
                    rollbackFrames=",".join(map(str, drift)),
                ),
            )
        )
    return result
