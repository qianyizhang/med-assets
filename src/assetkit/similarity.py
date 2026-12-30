"""Pairwise discovery and review. Decisions describe exports and never mutate packages."""

from __future__ import annotations

import fcntl
import hashlib
import json
import re
from dataclasses import dataclass, field
from functools import cached_property
from itertools import combinations
from pathlib import Path
from typing import Annotated, Literal, get_args

from pydantic import Field, model_validator

from med_assets.artifacts import unique_keys
from med_assets.governance import encode_ledger, write_atomic

from .blobs import read_verified, safe_path
from .comparison import (
    READERS,
    Row,
    Sketch,
    compare,
    near_candidate,
    projection_match,
    sketch,
    surface,
)
from .components import boundary_counts
from .errors import AssetKitError
from .maintenance import STRATEGIES, Contract, contracts
from .models import AssetModel

LEDGER = "reviews/asset-similarity/decisions.json"
type Disposition = Literal[
    "Consolidate",
    "Share components",
    "Derivative",
    "Variant",
    "Presentation",
    "Alternative",
    "Retire",
    "Unrelated",
    "Investigate",
]
OPTIONS = get_args(Disposition.__value__)
SOURCE_OPTIONS = ("Share components", "Variant", "Investigate")
STOP = frozenset(
    [
        "anatomy",
        "asset",
        "model",
        "right",
        "left",
        "the",
        "for",
        "from",
        "and",
        "with",
        "its",
        "both",
        "then",
        "this",
        "that",
        "above",
        "between",
        "using",
        "distinguish",
        "identify",
        "trace",
        "locate",
        "compare",
        "same",
        "source",
        "teaching",
        "export",
        "full",
        "static",
        "clinical",
        "display",
        "native",
        "mesh",
        "atlas",
        "visible",
        "study",
        "procedural",
        "shared",
        "original",
        "exterior",
        "context",
        "authored",
        "surface",
        "surfaces",
        "shell",
        "schematic",
        "hra",
        "paired",
        "edition",
        "portable",
        "complete",
        "female",
        "male",
        "ultrasound",
        "illustration",
        "illustrative",
        "frame",
        "reference",
        "view",
        "selected",
        "local",
    ]
)


def words(s: str) -> frozenset[str]:
    return frozenset(t for t in re.findall("[a-z]{3,}", s.lower()) if t not in STOP)


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


class Decision(AssetModel):
    left: str = Field(min_length=1)
    right: str = Field(min_length=1)
    choice: Disposition
    note: str = Field(min_length=1, max_length=1200)
    preferred: str | None = None

    @model_validator(mode="after")
    def check(self):
        if self.left >= self.right or not self.note.strip():
            raise ValueError("Order two distinct keys and add a rationale")
        if self.preferred is not None and self.preferred not in (self.left, self.right):
            raise ValueError("Choose one of these exports")
        if (
            self.choice in ("Consolidate", "Presentation", "Derivative", "Retire")
            and not self.preferred
        ):
            raise ValueError("Identify the export to keep")
        return self


class Submission(Decision):
    token: str = Field(pattern="^[a-f0-9]{64}$")


type Digest = Annotated[str, Field(pattern="^[a-f0-9]{64}$")]


class Review(Decision):
    hashes: tuple[Digest, Digest]
    evidence: str = Field(pattern="^[a-f0-9]{64}$")


class Ledger(AssetModel):
    version: Literal[1]
    decisions: tuple[Review, ...]

    @model_validator(mode="after")
    def unique(self):
        if len({(d.left, d.right) for d in self.decisions}) != len(self.decisions):
            raise ValueError("Repeated export pair")
        return self


def read_reviews(repo: Path) -> dict[tuple[str, str], Review]:
    path = safe_path(repo, LEDGER)
    if not path.exists():
        return {}
    doc = Ledger.model_validate(json.loads(path.read_bytes(), object_pairs_hook=unique_keys))
    return {(r.left, r.right): r for r in doc.decisions}


@dataclass(frozen=True)
class Entry:
    asset: str
    title: str
    row: Row
    shape: Sketch | None
    unavailable: str | None
    policies: dict[str, Contract] = field(default_factory=dict)

    @cached_property
    def anatomy(self) -> frozenset[str]:
        return words(
            self.title
            + " "
            + self.row["id"]
            + " "
            + " ".join(p["label"] for p in self.row["parts"])
        )

    @cached_property
    def tasks(self) -> frozenset[str]:
        # Historical acquisition prompts describe scenes, not necessarily the
        # individual mesh. They are visible evidence, not a new discovery signal.
        return words(
            " ".join(r["task"] for r in self.row["reviews"] if r.get("kind") != "ultrasound")
        )

    @cached_property
    def binding(self) -> str:
        e = self.row
        # Exclude checkout locations and presentation URLs. Owner evidence, the
        # decoded frame and indexed readers can change the consolidation decision.
        return digest(
            [
                e["key"],
                e["sha256"],
                e["bytes"],
                e["frame"],
                e["affine"],
                e["status"],
                e["provenance"],
                e["sources"],
                e["upstream"],
                e["parts"],
                e["listed"],
                e["selected"],
                sorted(
                    (u["id"], u["stage"], u["contexts"], u["presets"])
                    if u.get("contexts") or u.get("presets")
                    else (u["id"], u["stage"])
                    for u in e["uses"]
                ),
                sorted(r.get("evidenceId", r["assessment"]) for r in e["reviews"]),
            ]
        )


def entries(
    repo: Path,
    library: Row,
    *,
    screen: bool,
    policies: dict[str, dict[str, Contract]] | None = None,
) -> dict[str, Entry]:
    result = {}
    if policies is None:
        policies = contracts(repo, library["items"])
    path = safe_path(repo, "reviews/asset-similarity/packed-parts.json")
    shells = json.loads(path.read_bytes(), object_pairs_hook=unique_keys) if path.is_file() else {}
    for a in library["items"]:
        if a["kind"] in {"lesson", "diagram"}:
            continue
        for e in a["exports"]:
            if (spec := shells.get(e["key"])) and spec["sha256"] == e["sha256"]:
                e = dict(e, shells=spec["shells"])
            shape = None
            unavailable = None
            if e["storage"] != "verified" or e["format"] not in READERS:
                unavailable = e["storage"] if e["storage"] != "verified" else "No geometry reader"
            elif screen:
                try:
                    shape = sketch(surface(repo, e))
                except (ValueError, AssetKitError, OSError) as err:
                    unavailable = str(err)
            result[e["key"]] = Entry(
                a["id"], a["title"], e, shape, unavailable, policies.get(e["key"], {})
            )
    return result


def signals(a: Entry, b: Entry) -> Row:
    same = a.asset == b.asset
    x, y = a.shape, b.shape
    evidence: Row = {}
    if a.row["sha256"] and a.row["sha256"] == b.row["sha256"]:
        evidence["bytes"] = True
    if x and y:
        if shared_ids := x.components & y.components:
            evidence["components"] = sorted(shared_ids)
        if near_candidate(x, y):
            evidence["close"] = True
        common = len(x.names & y.names)
        if common and common >= min(len(x.names), len(y.names)) * 0.6:
            evidence["nodes"] = common
        if x.faces == y.faces and x.signature == y.signature:
            evidence["shape"] = True
        visual = projection_match(x, y)
        if visual >= 0.90:
            evidence["views"] = round(visual, 3)
    shared = sorted(set(a.row["sources"]) & set(b.row["sources"]))
    if shared:
        evidence["source"] = shared
    common_words = a.anatomy & b.anatomy
    if common_words and (
        len(common_words) >= 2 or len(common_words) == min(len(a.anatomy), len(b.anatomy))
    ):
        evidence["anatomy"] = sorted(common_words)
    if len(a.tasks & b.tasks) >= 3 and (a.tasks & b.tasks) & (a.anatomy | b.anatomy):
        evidence["tasks"] = sorted(a.tasks & b.tasks)
    if same:
        evidence["lineage"] = True
    return evidence


def priority(a: Entry, b: Entry, s: Row) -> int:
    # Ordering only. Each observation is shown on its own.
    return (
        1000 * ("bytes" in s)
        + 200 * ("shape" in s)
        + min(100, s.get("nodes", 0))
        + 60 * ("views" in s)
        + 30 * ("tasks" in s)
        + 10 * ("source" in s)
        + 380
        * bool(
            a.row["selected"]
            and b.row["selected"]
            and a.asset != b.asset
            and ("shape" in s or "nodes" in s)
        )
        + 20 * (a.asset != b.asset)
    )


def binding(a: Entry, b: Entry) -> str:
    policy = a.policies.get(b.row["key"])
    return digest([a.binding, b.binding, policy.to_dict()] if policy else [a.binding, b.binding])


def pair(a: Entry, b: Entry, s: Row, previous: Review | None) -> Row:
    policy = a.policies.get(b.row["key"])
    problem = policy.source_problem(a.row["sources"], b.row["sources"]) if policy else None
    fingerprint = binding(a, b)
    state = "Open"
    if previous:
        state = (
            "Reopened"
            if problem
            or any(e.row["storage"] in {"mismatch", "invalid-pointer"} for e in (a, b))
            or previous.evidence != fingerprint
            or previous.hashes != (a.row["sha256"], b.row["sha256"])
            else previous.choice
        )
    return dict(
        left=a.row["key"],
        right=b.row["key"],
        signals=s,
        maintenance=policy.to_dict() if policy else None,
        sourceProblem=problem,
        maintained=all(e.row["status"] == "maintained" for e in (a, b)),
        fileRelation=file_relation(a, b),
        state=state,
        shortlist=bool(
            previous
            or policy
            or "components" in s
            or "close" in s
            or "bytes" in s
            or "shape" in s
            or ("nodes" in s and ("views" in s or s["nodes"] >= 3))
            or "tasks" in s
            and "anatomy" in s
        ),
        token=digest([fingerprint, previous.to_dict() if previous else None]),
        review=previous.to_dict() if previous else None,
    )


def file_relation(a: Entry, b: Entry) -> str:
    if not a.row["sha256"] or not b.row["sha256"]:
        return "Unknown"
    if a.row["sha256"] != b.row["sha256"]:
        return "Distinct files"
    return "Shared file" if a.row["path"] == b.row["path"] else "Duplicate file"


def geometry(repo: Path, a: Entry, b: Entry) -> Row:
    left, right = surface(repo, a.row), surface(repo, b.row)
    result = compare(left, right)
    contract = a.policies.get(b.row["key"])
    if contract and contract.source_proof and contract.source_proof.boundary:
        if set(left) != {"Surface"} or set(right) != {"Surface"}:
            raise ValueError("Expected one packed boundary per export")
        result["boundary"] = boundary_counts(left["Surface"], right["Surface"])
    return result


def _observed(
    repo: Path, index: dict[str, Entry], a: Entry, b: Entry, contract: Contract, fit: Row
) -> str | None:
    """Return a reason to withhold a plan decision, keeping surface evidence separate."""
    pin = contract.source_proof
    if pin and pin.motion:
        for key in [*pin.motion.organs.values(), a.row["key"], b.row["key"]]:
            if key not in index or index[key].row["storage"] != "verified":
                return "Missing verified motion input or scene"
        return None
    actual = fit.get("relationship", "Unavailable")
    if file_relation(a, b) == "Duplicate file" and all(
        e.row["storage"] == "verified" for e in (a, b)
    ):
        actual = "Duplicate file"
    if actual != contract.expected_measurement:
        return f"Observed {actual}"
    if contract.exact_faces and not (
        fit["faces"] == contract.exact_faces
        and fit["maxError"] == 0
        and fit["scale"] == 1
        and fit["offset"] == [0, 0, 0]
    ):
        return "Expected exact oriented faces in the native frame"
    if pin and pin.fitted and pin.donor:

        def indices(key: str):
            row = index[key].row
            if row["format"] != "mesh" or row["storage"] != "verified":
                raise ValueError("Unverified fitted mesh")
            data = read_verified(
                repo, row.get("checkoutPath", row["path"]), row["sha256"], row["bytes"]
            )
            v = int.from_bytes(data[:4], "little")
            n = int.from_bytes(data[4:8], "little")
            if not v or not n or len(data) != 8 + 12 * (v + n):
                raise ValueError("Invalid fitted geometry")
            return data[:8], data[8 + 12 * v :]

        try:
            donor = indices(pin.donor)
            if any(indices(e.row["key"]) != donor for e in (a, b)):
                return "Fitted topology differs from donor"
        except (ValueError, OSError, KeyError) as exc:
            return f"Cannot check fitted topology: {exc}"
    if pin and pin.boundary and fit.get("boundary") != list(pin.boundary):
        return "Shared boundary winding or face count changed"
    return None


def _problems(row: Row) -> list[str]:
    """Use the same metadata checks on the local dashboard and in CLI verification."""
    problems = []
    if row["state"] in {"Open", "Reopened", "Investigate"}:
        problems.append(row["state"])
    if policy := row.get("maintenance"):
        if policy["missing"]:
            problems.append("Missing maintenance input")
        if row["sourceProblem"]:
            problems.append(row["sourceProblem"])
        if policy.get("sourceProof") and row["state"] not in (*SOURCE_OPTIONS, "Open", "Reopened"):
            problems.append("A shared source cannot authorize substitution")
        if not row["maintained"]:
            problems.append("Lifecycle changed")
    return problems


def _review_status(
    planned: set[tuple[str, str]], index: dict[str, Entry], reviews: dict[tuple[str, str], Review]
) -> Row:
    """Project registered checks without warming or simulating a geometry survey."""
    groups: dict[str, list[Row]] = {}
    consolidations = []
    issues = []
    for left, right in sorted(reviews.keys() | planned):
        previous = reviews.get((left, right))
        if left not in index or right not in index:
            issues.append(dict(left=left, right=right, problems=["Missing export"]))
            continue
        row = pair(index[left], index[right], {}, previous)
        problems = _problems(row)
        if problems:
            issues.append(dict(left=left, right=right, problems=problems))
        if previous and row["state"] == "Consolidate":
            consolidations.append(
                dict(left=left, right=right, preferred=previous.preferred, reason=previous.note)
            )
        if plan := row["maintenance"]:
            groups.setdefault(plan["source"], []).append(
                dict(
                    left=left,
                    right=right,
                    choice=row["state"],
                    problems=problems,
                    verification=plan["verification"],
                    relationship=plan["relationship"],
                    donor=plan.get("sourceProof", {}).get("donor"),
                    organs=plan.get("sourceProof", {}).get("motion", {}).get("organs"),
                    fitted=bool(plan.get("sourceProof", {}).get("fitted")),
                )
            )
    return dict(
        sources=[dict(title=k, pairs=v) for k, v in sorted(groups.items())],
        issues=issues,
        registered=len(planned),
        consolidations=consolidations,
    )


def queue(
    repo: Path,
    index: dict[str, Entry],
    *,
    verify: bool = False,
    maintenance: bool = False,
    cache: dict[tuple[str, str], Row] | None = None,
) -> Row:
    records = read_reviews(repo)
    rows = []
    if maintenance and (missing := contracts(repo).keys() - index.keys()):
        raise ValueError(f"Unknown maintenance exports: {sorted(missing)}")
    planned = (
        (left, right)
        for left in sorted(index)
        for right in sorted(index[left].policies)
        if left < right
    )
    for left, right in planned if maintenance else combinations(sorted(index), 2):
        a, b = index[left], index[right]
        s = signals(a, b)
        prior = records.get((left, right))
        geometric = right in a.policies or bool(
            s.keys() & {"shape", "bytes", "views", "nodes", "components", "close"}
        )
        semantic = "tasks" in s or (
            "anatomy" in s
            and a.asset != b.asset
            and (a.row["selected"] and b.row["selected"] or a.row["id"] == b.row["id"])
        )
        source = "source" in s and (a.asset != b.asset or a.row["id"] == b.row["id"])
        if not prior and not (geometric or semantic or source):
            continue
        if (
            not prior
            and not geometric
            and not (a.row["selected"] or b.row["selected"] or a.row["id"] == b.row["id"])
        ):
            continue
        rows.append((priority(a, b, s), pair(a, b, s, prior)))
    rows.sort(key=lambda x: (x[1]["state"] != "Reopened", -x[0]))
    if cache is None:
        cache = {}
    for _, candidate in rows:
        key = candidate["left"], candidate["right"]
        if verify and candidate["shortlist"] and key not in cache:
            try:
                fit = geometry(repo, index[key[0]], index[key[1]])
            except (AssetKitError, ValueError, OSError) as exc:
                fit = {"unavailable": str(exc)}
            cache[key] = dict(
                result=fit.get("result", "unavailable"),
                relationship=fit.get("relationship", "Unavailable"),
                unavailable=fit.get("unavailable"),
                nearError=fit.get("nearError"),
                shared=len(fit.get("shared", [])),
                differences=fit.get("differences", []),
                faces=fit.get("faces"),
                maxError=fit.get("maxError"),
                scale=fit.get("scale"),
                offset=fit.get("offset"),
                boundary=fit.get("boundary"),
            )
        if key in cache:
            candidate["check"] = cache[key]
    findings = [row for _, row in rows]
    if maintenance:
        for row in findings:
            policy = index[row["left"]].policies[row["right"]]
            problems = _problems(row)
            if verify and (
                problem := _observed(
                    repo, index, index[row["left"]], index[row["right"]], policy, row["check"]
                )
            ):
                problems.append(problem)
            row["problems"] = problems
        unresolved = sum(bool(p["problems"]) for p in findings)
        return dict(
            pairs=findings,
            sourceOnly=sum("sourceProof" in p["maintenance"] for p in findings),
            verified=verify and bool(findings) and not unresolved,
            unresolved=unresolved,
        )
    return dict(
        pairs=findings,
        options=OPTIONS,
        scanned=len(index),
        measured=sum(bool(a.shape) for a in index.values()),
        unavailable={k: a.unavailable for k, a in index.items() if a.unavailable},
        orphaned=[r.to_dict() for k, r in records.items() if not set(k) <= index.keys()],
    )


def detail(repo: Path, index: dict[str, Entry], left: str, right: str) -> Row:
    left, right = sorted((left, right))
    if left == right or not {left, right} <= index.keys():
        raise ValueError("Choose two known exports")
    a, b = index[left], index[right]
    out = pair(a, b, signals(a, b), read_reviews(repo).get((left, right)))
    if (out["maintenance"] or {}).get("sourceProof"):
        out["options"] = SOURCE_OPTIONS
    out["exports"] = [
        dict(
            key=e.row["key"],
            status=e.row["status"],
            path=e.row["path"],
            sha256=e.row["sha256"],
            bytes=e.row["bytes"],
            source=e.row["provenance"].get("source"),
            uses=e.row["uses"],
            tasks=[r["task"] for r in e.row["reviews"]],
            selected=e.row["selected"],
            listed=e.row["listed"],
        )
        for e in (a, b)
    ]
    out["canSave"] = (
        all(e.row["storage"] == "verified" for e in (a, b))
        and not (out["maintenance"] or {}).get("missing")
        and not out["sourceProblem"]
    )
    try:
        out["geometry"] = geometry(repo, a, b)
        label = (
            out["fileRelation"]
            if out["fileRelation"] == "Duplicate file"
            else out["geometry"]["relationship"]
        )
        if (out["maintenance"] or {}).get("sourceProof") and label == "Unconfirmed":
            label = "Shared source"
        out["strategy"] = STRATEGIES.get(label)
    except (AssetKitError, ValueError, OSError) as exc:
        out["unavailable"] = str(exc)
        if ((out["maintenance"] or {}).get("sourceProof") or {}).get("motion"):
            out["strategy"] = STRATEGIES["Shared source"]
            out["unavailable"] = (
                "Blender motion is checked by its owner replay. No static surface match is claimed."
            )
    return out


def save(repo: Path, index: dict[str, Entry], submission: Submission) -> Review:
    key = (submission.left, submission.right)
    if not set(key) <= index.keys():
        raise ValueError("Asset removed")
    a, b = (index[k] for k in key)
    if any(r.row["storage"] != "verified" for r in (a, b)):
        raise ValueError("Both exact files must be verified before recording a decision")
    target = safe_path(repo, LEDGER)
    target.parent.mkdir(parents=True, exist_ok=True)
    # A directory lock survives atomic replacement of the ledger.
    import os

    fd = os.open(target.parent, os.O_DIRECTORY | os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        records = read_reviews(repo)
        if submission.token != pair(a, b, {}, records.get(key))["token"]:
            raise ValueError("Stale review. Refresh and inspect the changed pair.")
        if contract := a.policies.get(key[1]):
            if contract.missing:
                raise ValueError("Missing maintenance input. Restore it before reviewing the pair.")
            if problem := contract.source_problem(a.row["sources"], b.row["sources"]):
                raise ValueError(problem)
            if submission.choice != "Investigate":
                if contract.source_proof and (
                    submission.choice not in SOURCE_OPTIONS or submission.preferred
                ):
                    raise ValueError("A shared source cannot authorize substitution")
                motion = contract.source_proof and contract.source_proof.motion
                fit = (
                    {}
                    if motion or file_relation(a, b) == "Duplicate file"
                    else geometry(repo, a, b)
                )
                if problem := _observed(repo, index, a, b, contract, fit):
                    raise ValueError(
                        f"Geometry relationship changed. Review the maintenance contract first. {problem}"
                    )
        record = Review(
            **submission.model_dump(exclude={"token"}),
            hashes=(a.row["sha256"], b.row["sha256"]),
            evidence=binding(a, b),
        )
        records[key] = record
        ledger = Ledger(version=1, decisions=tuple(records[k] for k in sorted(records)))
        write_atomic(target, encode_ledger(ledger.to_dict(), "decisions"))
        return record
    finally:
        os.close(fd)


def add_plan(repo: Path, library: Row, *, presentations: bool) -> None:
    """Include every registered pair, even if both endpoints have disappeared."""
    reviews = read_reviews(repo)
    policies = contracts(repo, library["items"])
    planned = {(a, b) for a, edges in policies.items() for b in edges if a < b}
    index = entries(repo, library, screen=False, policies=policies)
    library["plan"] = _review_status(planned, index, reviews)
    if not presentations:
        return
    # Only the local viewer needs geometry for strict subset presets.
    for (left, right), review in reviews.items():
        if review.choice != "Presentation" or left not in index or right not in index:
            continue
        a, b = index[left], index[right]
        if pair(a, b, {}, review)["state"] != "Presentation":
            continue
        fit = detail(repo, index, left, right).get("geometry")
        if not fit or fit["result"] != "subset":
            continue
        source, other, position = (a, b, 0) if review.preferred == left else (b, a, 1)
        unmatched = fit["onlyB"] if position == 0 else fit["onlyA"]
        if unmatched:
            continue
        source.row.setdefault("presentations", []).append(
            dict(
                label=other.row["id"].replace("-", " ").capitalize(),
                title=other.title,
                export=other.row["key"],
                objects=[nodes[position] for nodes in fit["shared"]],
            )
        )
