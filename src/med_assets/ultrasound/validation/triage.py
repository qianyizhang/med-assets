"""Route observations to a report. No threshold here decides teaching acceptance."""

from collections.abc import Mapping, Sequence
from dataclasses import asdict
from typing import Any

from assetkit.anatomy import Finding

from . import Task

# Exploratory workload settings, expressed as percentages of the relevant denominator.
ISLAND_PERCENT = 1
INTERRUPTION_PERCENT = 10
APERTURE_LOSS_PERCENT = 10


def settings() -> dict[str, int]:
    """Record the exploratory cutoffs used for this run."""
    return dict(
        maxSatellitePercent=ISLAND_PERCENT,
        minInterruptedRayPercent=INTERRUPTION_PERCENT,
        minApertureLossPercent=APERTURE_LOSS_PERCENT,
    )


def _reason(task: Task, item: Finding, present: set[str]) -> str | None:
    """Return a diagnostic reason, or None to keep a flagged observation in review."""
    name = item.subject
    e = item.evidence
    if item.check == "plane" and name == "aperture":
        n = int(e["elements"])
        if 100 * (n - int(e["supported"])) < APERTURE_LOSS_PERCENT * n:
            return "partial support below review threshold"
        return None
    if item.check == "identity":
        return None
    if name in task.context or name not in task.targets:
        return "supporting part"
    if item.check == "sampling":
        if e["change"] == "adjacency-sensitive":
            return "stable with diagonal contact"
        if e["change"] == "split" and 100 * int(e["excessCells"]) <= ISLAND_PERCENT * int(
            e["cells"]
        ):
            return "small satellite groups"
    if item.check == "plane":
        if (
            name in task.alternatives
            and not e["displayed"]
            and len(present.intersection(task.alternatives)) >= task.minimum
        ):
            return "collective landmark present"
        if (
            not e["clipped"]
            and "groups" in e
            and int(e["groups"]) > int(e["expected"])
            and 100 * int(e["excessSamples"]) <= ISLAND_PERCENT * int(e["displayed"])
        ):
            return "small satellite groups"
    if item.check == "path":
        if name in task.shadows:
            return "intended shadow"
        if task.map_only:
            return "map localization"
        if 100 * int(e["interrupted"]) < INTERRUPTION_PERCENT * int(e["rays"]):
            return "few interrupted approach rays"
    return None


def route(task: Task, findings: Mapping[int, Sequence[Finding]]) -> dict[int, list[dict[str, Any]]]:
    """Retain every raw status and denominator, including unavailable checks."""
    result = {}
    for position, rows in findings.items():
        present = {f.subject for f in rows if f.check == "plane" and f.evidence.get("displayed")}
        group = []
        for item in rows:
            row = asdict(item)
            row["review"] = item.status
            if item.status == "flag":
                if item.check == "occupancy":
                    row["review"] = "assembly"
                elif reason := _reason(task, item, present):
                    row.update(review="diagnostic", reason=reason)
            group.append(row)
        result[position] = group
    return result


def assembly_reviews(cases: Mapping[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Group once per registered region and volume variant, then by exact part pair.

    Different patches may reuse the same two surfaces. A changed mesh pair always
    gets its own observation. Preserve patch and preset associations for replay.
    """
    groups: dict[tuple[str, str | None], dict] = {}
    for key, case in cases.items():
        for f in case["findings"][0]:
            if f["review"] != "assembly":
                continue
            region, variant = case["region"], case["variant"]
            pairs = groups.setdefault((region, variant), {})
            pins = case["pairPins"][f["subject"]]
            ident = (f["subject"], *pins)
            row = pairs.setdefault(
                ident, dict(subject=f["subject"], pins=pins, evidence=f["evidence"], presets={})
            )
            if row["evidence"] != f["evidence"]:
                raise ValueError("Inconsistent observations for a shared assembly pair")
            row["presets"][key] = case["patch"]
    return [
        dict(region=region, variant=variant, relationships=list(pairs.values()))
        for (region, variant), pairs in groups.items()
    ]
