"""Maintenance commitments for reviewed pairs, independent of detection heuristics."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, TypeAdapter, model_validator

from med_assets.artifacts import unique_keys

from .blobs import safe_path
from .models import AssetModel
from .package_records import PackageOwners, PackagePaths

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


class Motion(AssetModel):
    """Typed evidence for the static Workshop and animated breathing selection."""

    manifest: str
    selection: str
    compact: str
    organs: dict[str, str] = Field(min_length=1)


class SourceProof(AssetModel):
    """An explicit donor, one pinned owner input, or a verified motion selection."""

    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    records: tuple[SourceField, SourceField] | None = None
    donor: str | None = None
    fitted: bool | None = None
    parts: tuple[str, ...] | None = None
    member: str | None = None
    motion: Motion | None = None
    boundary: tuple[int, int] | None = None

    @model_validator(mode="after")
    def check_source(self):
        if sum(x is not None for x in (self.records, self.donor, self.member, self.motion)) > 1:
            raise ValueError("Conflicting maintenance proofs")
        if self.fitted and not self.donor:
            raise ValueError("A calibrated fit needs an exact donor")
        if self.parts is not None and (
            not self.donor or not self.parts or len(set(self.parts)) != len(self.parts)
        ):
            raise ValueError("Name distinct parts on a specific donor")
        if self.boundary and (min(self.boundary) < 0 or not sum(self.boundary)):
            raise ValueError("Specify the number of matching and opposite faces")
        return self


class Policy(AssetModel):
    """A shared source is a maintenance basis only. The surface test stays independent."""

    source: str = Field(min_length=1)
    relationship: Relationship
    inputs: tuple[str, ...] = Field(min_length=1)
    verification: str = Field(min_length=1)
    projection: Projection | None = None
    source_proof: SourceProof | None = None
    exact_faces: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def check_proof(self):
        if self.exact_faces is not None and self.relationship != "Geometric subset":
            raise ValueError("Exact subset count requires a geometric subset")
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
    """Reviewed comparisons sharing one source and verification contract."""

    exports: tuple[str, ...] = Field(min_length=2)
    # Omit only when every combination is demonstrated. An explicit list
    # prevents a common archive or recipe from inventing extra relationships.
    pairs: tuple[tuple[str, str], ...] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def check_pairs(self):
        if self.pairs and (
            any(a == b for a, b in self.pairs)
            or set(self.exports) != {k for p in self.pairs for k in p}
        ):
            raise ValueError(f"Invalid pair endpoints in {self.source}")
        if pin := self.source_proof:
            paths = [pin.member] if pin.member else []
            if pin.motion:
                paths.extend([pin.motion.manifest, pin.motion.selection, pin.motion.compact])
                if len(self.exports) != 2:
                    raise ValueError("Expected two motion endpoints")
            if not set(paths) <= set(self.inputs):
                raise ValueError("Bind the member or motion records as inputs")
        return self


class Contract(Policy):
    fingerprint: str
    missing: tuple[str, ...] = ()
    proof_error: str | None = None

    def source_problem(self, left: list[str], right: list[str]) -> str | None:
        if (
            self.source_proof
            and not (
                self.source_proof.records
                or self.source_proof.donor
                or self.source_proof.member
                or self.source_proof.motion
            )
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


type Row = dict[str, Any]


def _motion_check(
    repo: Path, motion: Motion, rows: dict[str, Row], group: SourceGroup
) -> str | None:
    """Check the actual three GLBs and six surfaces, never infer a .blend geometry fit."""

    def read(path: str):
        return json.loads(safe_path(repo, path).read_bytes(), object_pairs_hook=unique_keys)

    frames = read(motion.selection)
    compact = read(motion.compact)
    expected = {v["sha256"] for v in (frames["reference"], compact["output"])}
    if (
        len(expected) != 2
        or expected != {rows[k]["sha256"] for k in group.exports}
        or any(rows[k]["format"] != "blend" for k in group.exports)
    ):
        return "Motion endpoints differ from the reviewed scenes"
    if frames["frames"] != [1, 121]:
        return "Motion frame interval changed"
    assets = {a["id"]: a for a in read(motion.manifest)["assets"]}
    selectors = set()
    for organ, key in motion.organs.items():
        source = assets[organ]["staticExport"]
        row = rows[key]
        if row["format"] != "glb" or (row["sha256"], row["bytes"]) != (
            source["sha256"],
            source["bytes"],
        ):
            return "Workshop organ input changed"
        selectors.update(s for p in row["parts"] for s in p["selectors"])
    if len(selectors) != 6 or selectors | {"Authored schematic diaphragm"} != set(
        frames["retainedTriangles"]
    ):
        return "Breathing motion selection changed"
    return None


def _source_error(
    repo: Path, group: SourceGroup, rows: dict[str, Row], hashes: dict[str, str]
) -> str | None:
    pin = group.source_proof
    if not pin:
        return None
    if pin.motion:
        if hashes[pin.motion.manifest] != pin.sha256:
            return "Motion manifest changed"
        return _motion_check(repo, pin.motion, rows, group)
    if pin.donor:
        base = rows[pin.donor]
        if base["sha256"] != pin.sha256:
            return "Donor identity changed"
        if pin.parts and not set(pin.parts) <= {part["label"] for part in base["parts"]}:
            return "Missing named donor part"
        for key in group.exports:
            row = rows[key]
            if key == pin.donor:
                continue
            if not any(
                m["sha256"] == pin.sha256
                and m["bytes"] == base["bytes"]
                and (m.get("key") == pin.donor or m.get("path") == base["path"])
                for m in row["recipeInputs"]
            ):
                return f"Missing exact donor input for {key}"
    if pin.member and (
        hashes[pin.member] != pin.sha256
        or any(
            not any(
                m.get("path") == pin.member and m["sha256"] == pin.sha256
                for m in rows[key]["recipeInputs"]
            )
            for key in group.exports
        )
    ):
        return "Recipe member differs from the reviewed input"
    return None


def _owner_claims(repo: Path, items: list[Row], relevant: set[str]) -> dict[str, Row]:
    """Read the same owned members as the replay recipes, including nested pins."""
    # safe_path returns an absolute owner, including for relative CLI roots.
    repo = repo.resolve()
    catalog = PackageOwners(repo)
    rows = {}
    for a in items:
        targets = [e for e in a["exports"] if e["key"] in relevant]
        if not targets:
            continue
        file = safe_path(repo, a["owner"])
        paths = PackagePaths(repo, file.parent, frozenset(), catalog)
        record = next(
            r
            for r in json.loads(file.read_bytes(), object_pairs_hook=unique_keys)["assets"]
            if r["assetId"] == a["id"]
        )
        by_revision = {v["revisionId"]: v for v in record["revisions"]}
        sources = {s["sourceId"]: s for s in record.get("sources", [])}
        for e in targets:
            claims = []
            for sid in by_revision[e["revision"]].get("sourceIds", []):
                source = sources[sid]
                for m in [source, *source.get("evidence", [])]:
                    if not m.get("sha256") or not m.get("bytes"):
                        continue
                    if ref := m.get("ref"):
                        binding = dict(key=f"{ref['asset']}@{ref['revision']}:{ref['export']}")
                    elif path := m.get("path"):
                        binding = dict(path=paths.member(path))
                    else:
                        continue
                    claims.append(dict(**binding, sha256=m["sha256"], bytes=m["bytes"]))
            rows[e["key"]] = dict(e, recipeInputs=claims)
    return rows


def contracts(repo: Path, items: list[Row] | None = None) -> dict[str, dict[str, Contract]]:
    result: dict[str, dict[str, Contract]] = defaultdict(dict)
    hashes: dict[str, str] = {}
    names = set()
    groups = source_groups(repo)
    relevant = set()
    for g in groups:
        if p := g.source_proof:
            if p.donor or p.member or p.motion:
                relevant.update(g.exports)
            if p.donor:
                relevant.add(p.donor)
            if p.motion:
                relevant.update(p.motion.organs.values())
    rows = _owner_claims(repo, items, relevant) if items and relevant else {}
    for group in groups:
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
        if not error and not missing and items is not None:
            try:
                error = _source_error(repo, group, rows, hashes)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                error = f"Cannot resolve source evidence: {exc}"
        policy = Contract(
            **group.model_dump(exclude={"exports", "pairs"}),
            fingerprint=proof,
            missing=missing,
            proof_error=error,
        )
        for a, b in group.pairs or combinations(group.exports, 2):
            if b in result[a]:
                raise ValueError(f"Repeated maintenance pair: {a}, {b}")
            result[a][b] = result[b][a] = policy
    return result
