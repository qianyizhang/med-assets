"""Evaluate an acquisition snapshot and project decisions before filtering by view."""

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from med_assets.contracts import validate
from med_assets.contracts.generated import QualificationReport

from .checks import evaluate
from .decisions import DECISION_PROFILES
from .ledger import Row, digest
from .review import project


@dataclass(frozen=True)
class Snapshot:
    profile: str
    revision: str
    views: tuple[Row, ...]
    identity: str
    uses: tuple[Row, ...]
    bundle: str
    renderer: str
    decisions: list[Row]
    writable: bool = False
    issuance: bool = False


def qualify(snapshot: Snapshot, *, view_id: str | None = None) -> QualificationReport:
    views = [evaluate(facts) for facts in snapshot.views]

    # Expose rule changes even when the same observations happen to reduce identically.
    rules = digest({p.name: digest(p.read_bytes()) for p in Path(__file__).parent.glob("*.py")})
    report: Row = dict(
        version=1,
        profile=snapshot.profile,
        snapshot=digest([snapshot.identity, rules, views]),
        views=views,
        uses=list(snapshot.uses),
        bundle=snapshot.bundle,
        renderer=snapshot.renderer,
        revision=f"{snapshot.revision} · {rules[:12]}",
    )
    project(
        report,
        snapshot.decisions,
        writable=snapshot.writable and snapshot.profile in DECISION_PROFILES,
        issuance=snapshot.issuance and snapshot.profile == "baseline",
        proofs={item["row"]["viewId"]: item["proof"] for item in snapshot.views if item["proof"]},
    )
    if view_id is not None:
        report["views"] = [
            row for row in views if row["viewId"] == view_id or view_id in row.get("aliases", [])
        ]
        if not report["views"]:
            raise ValueError("Unknown view")
    validate("QualificationReport", report)
    return cast(QualificationReport, report)
