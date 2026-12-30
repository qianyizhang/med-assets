"""Independent replay evidence and explicit decisions on provisional use."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from med_assets.artifacts import unique_keys
from med_assets.ultrasound.catalog import load_catalog

from .blobs import safe_path, verify
from .models import AssetModel

type Row = dict[str, Any]
ARCHIVE = "experiments/ultrasound-sweep/gallery-worked"
AUDIT = "reviews/ultrasound/lifecycle.json"


class DraftReview(AssetModel):
    reason: str = Field(min_length=1)
    evidence: str = Field(min_length=1)
    recheck: str = Field(min_length=1)
    scope_sha256: str = Field(pattern="^[a-f0-9]{64}$")
    evidence_sha256: str = Field(pattern="^[a-f0-9]{64}$")


class Promotion(AssetModel):
    left: str
    right: str
    reason: str = Field(min_length=1)


class Decisions(AssetModel):
    version: Literal[1]
    reviewed_on: str
    drafts: dict[str, DraftReview]
    on_promotion: tuple[Promotion, ...]


def replay_index(repo: Path) -> dict[tuple[str, int], tuple[str, ...]]:
    """Match bytes in the sealed player without claiming the player loads a specific key."""
    if not (repo / ARCHIVE / "receipt.json").exists():
        return {}
    catalog = load_catalog(repo / ARCHIVE)
    matches: dict[tuple[str, int], set[str]] = defaultdict(set)
    for digest, row in catalog["objects"].items():
        matches[digest, row["bytes"]].update(f"worked/{path}" for path in row["paths"])
    for route, row in catalog["standaloneRoutes"].items():
        matches[row["sha256"], row["bytes"]].add(route)
    return {key: tuple(sorted(paths)) for key, paths in matches.items()}


def scope_digest(exports: list[Row]) -> str:
    """Reopen only a changed revision, even when other parts of the study move."""
    evidence = sorted(
        (
            e["key"],
            e["sha256"],
            e["status"],
            sorted(
                (u["id"], u["stage"], u["contexts"], u["presets"])
                for u in e["uses"]
                if u.get("product") == "guides"
            ),
        )
        for e in exports
    )
    return hashlib.sha256(json.dumps(evidence, separators=(",", ":")).encode()).hexdigest()


def apply_audit(repo: Path, items: list[Row]) -> list[Row]:
    path = safe_path(repo, AUDIT)
    if not path.exists():
        return []
    record = Decisions.model_validate(json.loads(path.read_bytes(), object_pairs_hook=unique_keys))
    by_revision: dict[str, list[Row]] = defaultdict(list)
    by_key = {}
    for a in items:
        for e in a["exports"]:
            by_key[e["key"]] = e
            by_revision[f"{a['id']}@{e['revision']}"].append(e)
    for key, decision in record.drafts.items():
        rows = by_revision.get(key, [])
        if (
            rows
            and scope_digest(rows) == decision.scope_sha256
            and all(e["status"] == "draft" for e in rows)
            and verify(repo, decision.evidence, decision.evidence_sha256).status == "verified"
        ):
            for e in rows:
                e["draftReview"] = dict(
                    reason=decision.reason,
                    evidence=decision.evidence,
                    recheck=decision.recheck,
                    date=record.reviewed_on,
                )
        elif rows and rows[0]["status"] == "draft":
            rows[0]["changedReview"] = decision.evidence
    checks = []
    for case in record.on_promotion:
        endpoints = [by_key.get(case.left), by_key.get(case.right)]
        state = (
            "Missing export"
            if not all(endpoints)
            else (
                "Review now"
                if all(e and e.get("status") == "maintained" for e in endpoints)
                else "On promotion"
            )
        )
        checks.append(dict(**case.to_dict(), state=state))
    return checks
