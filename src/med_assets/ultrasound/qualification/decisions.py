"""Cooperative local ruling history. A digest detects drift, not authorship."""

import fcntl
import os
from datetime import datetime
from pathlib import Path

from med_assets.artifacts import HEX64

from .ledger import Row, digest, encode, read

DECISION_PROFILES = frozenset({"checkout", "baseline"})
OUTCOMES = {
    "accept",
    "reject",
    "defer",
    "changes",
    "preference",
    "observation",
    "investigate",
    "confirm",
    "reverse",
    "reopen",
}
CORRECTIONS = {"confirm", "reverse", "reopen"}
PREREQUISITES = {f"G{i}": "PASS" for i in range(1, 8)}
G8 = {
    "view",
    "chapter",
    "capture",
    "rubric",
    "references",
    "target",
    "review",
    "proofs",
    "exceptions",
}


def require_text(row: Row, *fields: str):
    for field in fields:
        if not isinstance(row.get(field), str) or not row[field].strip():
            raise ValueError(f"Missing {field}")


def validate_choice(event: Row, history: list[Row]):
    require_text(event, "id", "at", "source", "claim", "question", "outcome", "gate")
    if datetime.fromisoformat(event["at"]).tzinfo is None:
        raise ValueError("Decision time needs timezone")
    if event["source"] not in {"chat", "workbench", "form", "cli"} or event["policy"] != 1:
        raise ValueError("Invalid ruling source or policy")
    for actor in (event["decidedBy"], event["recordedBy"]):
        require_text(actor, "id", "name", "kind")
        if actor["kind"] not in {"human", "agent"} or (actor["kind"] == "human") != (
            actor["id"] == "maintainer"
        ):
            raise ValueError("Unknown actor kind or maintainer")
    outcome = event["outcome"]
    pins = event["evidence"]
    if (
        event["gate"] not in {f"G{i}" for i in range(1, 9)}
        or not pins
        or not all(HEX64.fullmatch(pin) for pin in pins.values())
    ):
        raise ValueError("Missing evidence pins")
    if event["gate"] == "G8" and not pins.keys() >= G8:
        raise ValueError("Incomplete G8 scope")
    if outcome not in OUTCOMES or outcome not in event["options"] or event["explicit"] is not True:
        raise ValueError("No explicit choice for this question")
    if event["packet"] != packet(event):
        raise ValueError("Changed question, options or evidence")
    if outcome in CORRECTIONS or event.get("prior"):
        require_text(event, "prior", "reason")
        original = next((e for e in history if e["id"] == event["prior"]), None)
        if not original or scope(original) != scope(event):
            raise ValueError("Correction requires the original claim and evidence")
        if outcome in {"reverse", "reopen"} and event["decidedBy"]["kind"] != "human":
            raise ValueError("Only the maintainer can reverse or reopen")
        # Only a linked, reasoned acceptance can resolve another actor's open
        # request. Rejections and reversals retain their own correction rules.
        resolves_request = (
            event["decidedBy"]["kind"] == "human"
            and outcome == "accept"
            and original["outcome"] in {"defer", "changes"}
        )
        if outcome == "reopen":
            if original["outcome"] != "reverse" or any(
                e.get("prior") == original["id"] and e["outcome"] == "reopen" for e in history
            ):
                raise ValueError("No active reversal")
        elif original["outcome"] == "reverse":
            raise ValueError("Explicit reopening required")
        elif outcome == "confirm" and original["outcome"] != "accept":
            raise ValueError("Confirm an acceptance")
        elif (
            outcome not in CORRECTIONS
            and event["decidedBy"]["id"] != original["decidedBy"]["id"]
            and not resolves_request
        ):
            raise ValueError("Cannot rewrite another decision maker's judgment")


def packet(event: Row) -> str:
    return digest(
        {
            k: event[k]
            for k in ("gate", "claim", "evidence", "question", "options", "recommendation")
        }
    )


def scope(event: Row) -> str:
    return digest([event["gate"], event["claim"], event["evidence"]])


def replay(stream) -> list[Row]:
    stream.seek(0)
    history: list[Row] = []
    for line in stream:
        row = read(line)
        event = row["decision"]
        if row["sha256"] != digest(event) or event["version"] != len(history):
            raise ValueError("Decision history changed")
        if any(e["id"] == event["id"] for e in history):
            raise ValueError("Repeated decision ID")
        validate_choice(event, history)
        history.append(event)
    return history


def record(
    path: Path, events: list[Row], expected: dict[str, str], *, profile: str = "checkout"
) -> list[Row]:
    """Append explicit replies to the displayed questions under one lock."""
    if profile not in DECISION_PROFILES or not events:
        raise ValueError("Preview or empty submission cannot issue decisions")
    with path.open("a+b") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        history = replay(stream)
        pending = []
        for event in events:
            previous = next((row for row in history if row["id"] == event["id"]), None)
            if previous:
                if previous != event:
                    raise ValueError("Conflicting reuse of decision ID")
                continue
            if len(history) != event["version"] or expected.get(event["id"]) != packet(event):
                raise ValueError("Stale decision version or packet")
            validate_choice(event, history)
            history.append(event)
            pending.append(encode({"decision": event, "sha256": digest(event)}) + b"\n")
        stream.write(b"".join(pending))
        stream.flush()
        os.fsync(stream.fileno())
        return history


def effective(history: list[Row], claim: Row) -> str:
    rows = [row for row in history if scope(row) == scope(claim)]
    open_reversals = set()
    votes = {}
    for row in rows:
        result = row["outcome"]
        if result == "reverse":
            open_reversals.add(row["id"])
        elif result == "reopen":
            open_reversals.remove(row["prior"])
            votes.clear()
        elif result in {"accept", "confirm", "reject", "changes", "defer"}:
            if row.get("prior") and result != "confirm":
                votes.pop(row["prior"], None)
            votes[row["id"]] = result
    if open_reversals or "reject" in votes.values():
        return "rejected"
    # A deferral supplies no judgment. An outstanding change request does.
    if "changes" in votes.values() or not {"accept", "confirm"}.intersection(votes.values()):
        return "pending"
    return "accepted"


def qualified(history: list[Row], claim: Row, proofs: dict[str, str], *, profile: str) -> bool:
    return (
        profile in DECISION_PROFILES
        and claim["gate"] == "G8"
        and proofs == PREREQUISITES
        and digest(proofs) == claim["evidence"]["proofs"]
        and effective(history, claim) == "accepted"
    )
