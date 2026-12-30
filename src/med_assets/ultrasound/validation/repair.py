"""Compare explicitly scoped relationships and ordered before/trial/return evidence."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Literal

from assetkit.anatomy.relationships import Decision, Measurement, compare_relationship
from med_assets.ultrasound.validation.regression import Frame, compare_sweeps
from med_assets.ultrasound.validation.relationships import Rule


@dataclass(frozen=True)
class Comparison:
    rule: Rule
    case: str
    before: Measurement
    after: Measurement | None
    dependent: frozenset[str]
    native: tuple[Measurement, Measurement | None] | None = None
    lost_host_cells: int = 0

    @property
    def key(self) -> str:
        return self.rule.key(self.case)

    @property
    def unresolved(self) -> bool:
        return (
            self.after is None
            or self.after.violation
            or (self.native is not None and (self.native[1] is None or self.native[1].violation))
        )

    def decision(self) -> Decision:
        decision = compare_relationship(self.rule.kind, self.before, self.after)
        if self.lost_host_cells:
            return Decision("block", decision.reasons + ("protected reference cells outside host",))
        if self.native is None:
            return decision
        old, new = self.native
        other = compare_relationship(self.rule.kind, old, new)
        reasons = decision.reasons + tuple("trial grid: " + s for s in other.reasons)
        if new and new.cells and not self.before.cells:
            return Decision("block", reasons + ("first sampled violation on trial grid",))
        for status in ("block", "unverified"):
            if status in (other.result, decision.result):
                return Decision(status, reasons)
        return Decision("review", reasons + ("changed grid",))


@dataclass(frozen=True)
class Result:
    status: Literal["blocked", "hold", "clear"]
    decisions: dict[str, Decision]
    blockers: tuple[str, ...]
    holds: tuple[str, ...]
    eligible: tuple[str, ...]
    open_groups: tuple[str, ...]
    required: dict[str, int]
    comparisons: tuple[dict, ...]


def _frames(doc, digest: str, label: str, holds: set[str]) -> dict[str, list[Frame]]:
    """Keep a bad capture from suppressing known regressions elsewhere."""
    if (
        not isinstance(doc, dict)
        or doc.get("digest") != digest
        or not isinstance(doc.get("images"), dict)
    ):
        holds.add("missing or mismatched capture: " + label)
        return {}
    result = {}
    for key, items in doc["images"].items():
        try:
            if not isinstance(items, list):
                raise ValueError("Expected ordered frames")
            entries = [Frame(e["frame"], e["scan"], e["map"], e["support"]) for e in items]
            if any(
                not isinstance(e.scan, str) or not isinstance(e.map, str) or e.scan == e.map
                for e in entries
            ):
                raise ValueError("Expected distinct scan and map hashes")
            result[key] = entries
        except (KeyError, TypeError, ValueError, OverflowError):
            holds.add(f"invalid capture: {label}/{key}")
    return result


def _attested(review: object, purpose: str, study: str) -> bool:
    """A reviewer supplies the decision and evidence reference. Never infer it from counts."""
    return (
        isinstance(review, dict)
        and review.get("study") == study
        and review.get("purpose") == purpose
        and review.get("accepted") is True
        and all(
            isinstance(review.get(k), str) and review[k].strip()
            for k in ("reviewer", "evidence", "reason")
        )
    )


def adverse_controls(items, candidate: str, scope: Mapping[str, int]) -> tuple[set[str], set[str]]:
    """Preserve every verified contrary finding, even alongside an incomplete record."""
    blocks: set[str] = set()
    missing: set[str] = set()
    if not isinstance(items, list):
        return blocks, {"invalid adverse observations"}
    for item in items:
        if (
            not isinstance(item, dict)
            or item.get("purpose") not in ("lost-active-feature", "false-identity")
            or not isinstance(item.get("view"), str)
            or item["view"] not in scope
            or not _attested(item, item["purpose"], candidate)
        ):
            missing.add("unbound adverse observation")
        else:
            blocks.add(item["purpose"] + ": " + item["view"])
    return blocks, missing


def evaluate(
    rows: list[Comparison],
    *,
    baseline: str,
    candidate: str,
    claim: set[str],
    scope: Mapping[str, int],
    target_presets: set[str],
    alerts: set[str],
    unverified: set[str],
    evidence: dict | None = None,
) -> Result:
    """Clearance is local to a named case. No promotion or teaching-issue retirement."""
    current = {r.key: r for r in rows}
    if len(rows) != len(current) or not claim <= current.keys():
        raise ValueError("Unknown or duplicate relationship")
    if not target_presets <= scope.keys():
        raise ValueError("Declared target outside the retest scope")
    if any(r.rule.kind not in ("separate", "contain", "attachment", "origin") for r in rows):
        raise ValueError("Only enforced relationships can receive repair credit")
    if any(not current[k].before.violation for k in claim):
        raise ValueError("A clean control cannot be credited as a repair")
    if any(not current[k].dependent <= scope.keys() or not current[k].dependent for k in claim):
        raise ValueError("Missing dependent acquisition in repair scope")
    decisions = {r.key: r.decision() for r in rows}
    proof = evidence if isinstance(evidence, dict) else {}
    blocks, holds = adverse_controls(proof.get("adverse", []), candidate, scope)
    holds.update(unverified)
    if evidence is not None and not isinstance(evidence, dict):
        holds.add("invalid evidence register")
    reviews = proof.get("reviews", {})
    if not isinstance(reviews, dict):
        holds.add("invalid review register")
        reviews = {}
    remaining = set()
    local = {key: set() for key in claim}
    findings: tuple[dict, ...] = ()
    for key, result in decisions.items():
        row = current[key]
        if result.result == "block":
            blocks.add(key)
        elif result.result == "unverified":
            holds.add(key)
        elif result.result == "review":
            alerts = alerts | {key}
        unresolved = row.unresolved
        if key in claim:
            # The one measured plaque exception cannot waive sampled escape or worsening.
            if (
                key == "plaque@carotid-plaque"
                and row.after is not None
                and row.after.cells == 0
                and (row.native is None or (row.native[1] is not None and row.native[1].cells == 0))
                and result.result not in ("block", "unverified")
                and _attested(reviews.get("plaque-surface"), "plaque-surface", candidate)
            ):
                unresolved = False
            if unresolved:
                local[key].add(f"target still open: {key}")
            if not _attested(reviews.get("retest/" + key), "retest/" + key, candidate):
                local[key].add(f"independent retest: {key}")
        if unresolved or (row.before.violation and key not in claim):
            remaining.add(row.rule.work)
    if scope:
        if not proof:
            holds.add("missing ordered captures")
        else:
            sets = [
                _frames(proof.get(k), digest, k, holds)
                for k, digest in (
                    ("control", baseline),
                    ("trial", candidate),
                    ("restored", baseline),
                )
            ]
            comparisons = compare_sweeps(scope, *sets, targets=target_presets)
            findings = tuple(asdict(f) for f in comparisons)
            for row in comparisons:
                if row.status == "unverified":
                    holds.add("capture scope: " + row.subject)
                elif row.evidence["rollback"]:
                    blocks.add("control did not return: " + row.subject)
                elif row.evidence["outside"]:
                    alerts = alerts | {"outside/" + row.subject}
    for key in alerts:
        if not _attested(reviews.get(key), key, candidate):
            holds.add("review: " + key)
    # One unfinished target need not erase credit for another fully evidenced repair.
    # Shared missing evidence, a regression or a pending new finding affects the trial.
    eligible = set() if holds or blocks else {k for k in claim if not local[k]}
    for key in claim - eligible:
        holds.update(local[key])
        remaining.add(current[key].rule.work)
    return Result(
        "blocked" if blocks else "hold" if holds else "clear",
        decisions,
        tuple(sorted(blocks)),
        tuple(sorted(holds)),
        tuple(sorted(eligible)),
        tuple(sorted(remaining)),
        dict(scope),
        findings,
    )
