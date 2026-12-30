"""Report-only evidence for one teaching task, independent of scanner storage and rendering."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from assetkit.anatomy import Finding, Part, Rule, identify, inspect_assembly
from assetkit.occupancy import Mask, components


@dataclass(frozen=True)
class Task:
    targets: tuple[str, ...]
    rules: tuple[Rule, ...] = ()
    rivals: tuple[tuple[str, str], ...] = ()
    outlines: tuple[str, ...] = ()
    groups: tuple[tuple[str, int], ...] = ()
    detail: tuple[str, ...] = ()
    # Keep measuring contextual parts. Only named objectives drive the review queue.
    context: tuple[str, ...] = ()
    # For a collective landmark, how many distinct masks must be present on one cut?
    alternatives: tuple[str, ...] = ()
    minimum: int = 1
    shadows: tuple[str, ...] = ()
    map_only: bool = False

    @property
    def names(self) -> set[str]:
        return (
            set(self.targets)
            | {x for a, b, _ in self.rules for x in (a, b)}
            | {x for pair in self.rivals for x in pair}
        )


@dataclass(frozen=True)
class Cut:
    """Samples ordered by increasing depth along each column, on a common central plane."""

    frame: int
    masks: Mapping[str, Mask]
    window: Mask
    air: Mask
    supported: int
    elements: int


def _inspect(task: Task, cut: Cut) -> list[Finding]:
    if cut.frame < 1 or cut.elements < 1 or not 0 <= cut.supported <= cut.elements:
        raise ValueError("Invalid cut or aperture support")
    if (
        cut.window.ndim != 2
        or not cut.window.size
        or any(
            m.dtype != np.bool_ or m.shape != cut.window.shape
            for m in (cut.window, cut.air, *cut.masks.values())
        )
    ):
        raise ValueError("Misaligned scan samples")
    findings = [
        Finding(
            "plane",
            "aperture",
            "clear" if cut.supported == cut.elements else "flag",
            dict(supported=cut.supported, elements=cut.elements),
        )
    ]
    # Obstruction can begin outside a zoomed display. Follow the entire path first.
    shadow = np.logical_or.accumulate(cut.air, axis=0)
    visible = {key: m & cut.window for key, m in cut.masks.items()}
    counts = dict(task.groups)
    for key in task.targets:
        if key not in visible:
            for family in ("plane", "path"):
                findings.append(
                    Finding(family, key, "unverified", dict(reason="missing target mask"))
                )
            continue
        samples = int(cut.masks[key].sum())
        inside = int(visible[key].sum())
        blocked = int((shadow & visible[key]).sum())
        # Count each beam column once. An interruption behind the first target
        # interface cannot prevent that interface from being reached.
        rays = int(visible[key].any(axis=0).sum())
        reached = int((visible[key] & ~shadow).any(axis=0).sum())
        clipped = key in task.outlines and inside < samples
        evidence: dict[str, int | float | str] = dict(
            full=samples, displayed=inside, clipped=int(clipped)
        )
        mismatch = False
        if key in counts:
            groups = components(visible[key][None, :, :]).corners
            evidence.update(
                groups=len(groups),
                expected=counts[key],
                largest=groups[0] if groups else 0,
                excessSamples=sum(groups[counts[key] :]),
            )
            mismatch = len(groups) != counts[key]
        findings.append(
            Finding(
                "plane", key, "flag" if not inside or clipped or mismatch else "clear", evidence
            )
        )
        findings.append(
            Finding(
                "path",
                key,
                "unverified" if not inside else "flag" if blocked else "clear",
                dict(blocked=blocked, total=inside, rays=rays, interrupted=rays - reached),
            )
        )
    for name in sorted({a for a, _ in task.rivals}):
        findings.append(identify(name, visible, [b for a, b in task.rivals if a == name]))
    return findings


def validate(
    task: Task, parts: Mapping[str, Part], cuts: Sequence[Cut]
) -> dict[int, list[Finding]]:
    """Key 0 holds assembly evidence. Each positive key is a one-based acquisition position."""
    if (
        not task.targets
        or len(set(task.targets)) != len(task.targets)
        or len(dict(task.groups)) != len(task.groups)
        or any(count < 1 for _, count in task.groups)
        or any(name not in task.targets for name, _ in task.rivals)
        or not set(task.context + task.alternatives + task.shadows) <= set(task.targets)
        or not set(task.targets) - set(task.context)
        or set(task.context) & set(task.alternatives)
        or len(set(task.alternatives)) != len(task.alternatives)
        or not 1 <= task.minimum <= (len(task.alternatives) or 1)
        or not set(task.outlines) <= set(task.targets)
        or not set(dict(task.groups)) <= set(task.targets)
        or not set(task.detail) <= set(task.targets)
        or not cuts
        or len({c.frame for c in cuts}) != len(cuts)
    ):
        raise ValueError("Expected targets, known outlines and unique cuts")
    assembly = inspect_assembly(parts, task.rules)
    for role in sorted(task.names - parts.keys() - set(task.detail)):
        assembly.append(
            Finding("sampling", role, "unverified", dict(reason="missing source solid"))
        )
    return {0: assembly, **{cut.frame: _inspect(task, cut) for cut in cuts}}
