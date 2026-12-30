"""Maintenance commitments for reviewed pairs, independent of detection heuristics."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Literal

from pydantic import Field, TypeAdapter, model_validator

from med_assets.artifacts import unique_keys

from .blobs import safe_path
from .models import AssetModel

SOURCES = "reviews/asset-similarity/sources.json"
type Relationship = Literal[
    "Duplicate file",
    "Equivalent geometry",
    "Geometric subset",
    "Partial overlap",
    "Near-duplicate geometry",
    "Shared source",
]


STRATEGIES = {
    "Shared source": "Change the shared input once. Rebuild and check each distinct output. Source identity alone cannot authorize substitution.",
    "Duplicate file": "Check readers, licenses and recovery before moving both paths to one payload.",
    "Equivalent geometry": "Keep one editable source. Generate separate encodings or presentations when the task needs them.",
    "Geometric subset": "Select parts in an already loaded scene. Preserve a focused export for a separate lesson or lower loading cost.",
    "Partial overlap": "Share only the matching named parts. Keep each assembly’s own selection, placement and appearance.",
    "Near-duplicate geometry": "Check pose, calibration, regression and case differences. Fit a shared source before creating a new variant.",
}


class Projection(AssetModel):
    """Position source and named parts shared by otherwise distinct GLB layouts."""

    name: str = Field(pattern=r"^[a-z-]+$")
    master: str = Field(min_length=1)
    parts: tuple[str, ...] = Field(min_length=1)
    space: Literal["native-world"] | None = None


class SourceField(AssetModel):
    """Location of the external source digest in an owner's JSON evidence."""

    path: str = Field(min_length=1)
    field: str = Field(pattern=r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*$")

    def read(self, repo: Path) -> str | None:
        raw = safe_path(repo, self.path).read_bytes()
        try:
            value = json.loads(raw, object_pairs_hook=unique_keys)
        except ValueError:
            return None
        for key in self.field.split("."):
            if not isinstance(value, dict) or key not in value:
                return None
            value = value[key]
        return value if isinstance(value, str) else None


class SourceProof(AssetModel):
    """A common declared source hash, or the same member pinned by both owners."""

    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    records: tuple[SourceField, SourceField] | None = None


class Policy(AssetModel):
    """A shared source is a maintenance basis only. The surface test stays independent."""

    source: str = Field(min_length=1)
    relationship: Relationship
    inputs: tuple[str, ...] = Field(min_length=1)
    verification: str = Field(min_length=1)
    projection: Projection | None = None
    source_proof: SourceProof | None = None

    @model_validator(mode="after")
    def check_proof(self):
        if (self.relationship == "Shared source") != (self.source_proof is not None):
            raise ValueError("Only shared-source decisions require a source proof")
        if self.source_proof and (records := self.source_proof.records):
            paths = {r.path for r in records}
            if len(paths) != 2 or not paths.issubset(self.inputs):
                raise ValueError("Pin two distinct owner records in the maintenance inputs")
        return self

    @property
    def expected_measurement(self) -> str:
        return "Unconfirmed" if self.source_proof else self.relationship


class SourceGroup(Policy):
    """Each pair within a group shares the same source and verification contract."""

    exports: tuple[str, ...] = Field(min_length=2)


class Contract(Policy):
    fingerprint: str
    missing: tuple[str, ...] = ()
    proof_error: str | None = None

    def source_problem(self, left: list[str], right: list[str]) -> str | None:
        if (
            self.source_proof
            and not self.source_proof.records
            and self.source_proof.sha256 not in set(left).intersection(right)
        ):
            return "The two exports no longer declare the pinned source"
        return self.proof_error


def source_groups(repo: Path) -> list[SourceGroup]:
    path = safe_path(repo, SOURCES)
    if not path.exists():
        return []
    return TypeAdapter(list[SourceGroup]).validate_python(
        json.loads(path.read_bytes(), object_pairs_hook=unique_keys)
    )


def contracts(repo: Path) -> dict[str, dict[str, Contract]]:
    result: dict[str, dict[str, Contract]] = defaultdict(dict)
    hashes: dict[str, str] = {}
    names = set()
    for group in source_groups(repo):
        if len(set(group.exports)) != len(group.exports):
            raise ValueError(f"Repeated maintenance export in {group.source}")
        if part := group.projection:
            if part.name in names or len(set(part.parts)) != len(part.parts):
                raise ValueError(f"Repeated projection or part in {part.name}")
            names.add(part.name)
            if part.master not in group.exports and part.master not in group.inputs:
                raise ValueError(f"Unknown master in {part.name}")
        for item in group.inputs:
            if item not in hashes:
                try:
                    with safe_path(repo, item).open("rb") as file:
                        hashes[item] = hashlib.file_digest(file, "sha256").hexdigest()
                except FileNotFoundError:
                    hashes[item] = ""
        proof = hashlib.sha256(json.dumps([hashes[k] for k in group.inputs]).encode()).hexdigest()
        missing = tuple(k for k in group.inputs if not hashes[k])
        error = None
        if (
            not missing
            and (pin := group.source_proof)
            and pin.records
            and any(record.read(repo) != pin.sha256 for record in pin.records)
        ):
            error = "Owner records disagree with the pinned source"
        policy = Contract(
            **group.model_dump(exclude={"exports"}),
            fingerprint=proof,
            missing=missing,
            proof_error=error,
        )
        for a, b in combinations(group.exports, 2):
            if b in result[a]:
                raise ValueError(f"Repeated maintenance pair: {a}, {b}")
            result[a][b] = result[b][a] = policy
    return result
