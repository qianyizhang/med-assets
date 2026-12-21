"""Bind a local Review Packet to displayed questions and the affected evidence."""

import fcntl
from pathlib import Path

from .decisions import (
    DECISION_PROFILES,
    PREREQUISITES,
    effective,
    packet,
    qualified,
    record,
    replay,
    scope,
)
from .ledger import Row, digest


def history(path: Path | None) -> list[Row]:
    if not path:
        return []
    with path.open("rb") as stream:
        fcntl.flock(stream, fcntl.LOCK_SH)
        return replay(stream)


def questions(row: Row, requirements: list[Row], parts: list[Row]) -> list[Row]:
    if row["scope"] != "active":
        return []
    selection = row["selection"]
    settings = selection["settings"] or {}
    claims = []
    for gate, status in row["gates"].items():
        checks = [check for check in row["checks"] if check["gate"] == gate]
        pins = {"view": digest(row["viewId"]), "chapter": digest(row["chapter"])}
        if gate == "G5":
            pins["placements"] = digest(requirements)
        elif gate == "G6":
            pins["geometry"] = digest(
                sorted(
                    (p["identity"], p["detail"]) for p in parts if p["role"] == "regional source"
                )
            )
            pins["plane"] = digest(
                {
                    k: settings.get(k)
                    for k in ("pose", "windowMm", "patchId", "variantId", "analytic")
                }
            )
        elif gate == "G8":
            pins.update(
                capture=selection["identity"] or digest(None),
                rubric=selection["binding"],
                references=digest(row["media"]),
                target=digest([selection["target"], selection["overlay"]]),
                review=digest(checks),
                proofs=digest({g: s for g, s in row["gates"].items() if g != "G8"}),
                exceptions=digest(row["referenceDecision"]),
            )
        elif gate in {"G3", "G4"}:
            pins["reference"] = digest(
                [
                    m
                    for m in row["media"]
                    if (
                        m["kind"] == "clinical"
                        if gate == "G3"
                        else m["kind"] in {"synthetic", "overlay"}
                    )
                ]
            )
            pins["scope"] = digest(row["referenceDecision"])
        elif gate == "G7":
            pins["capture"] = selection["identity"] or digest(None)
        else:
            pins["task"] = selection["binding"]
        options = [
            "reject",
            "defer",
            "changes",
            "observation",
            "preference",
            "investigate",
            "reverse",
            "reopen",
        ]
        if status in ("PASS", "PARTIAL") and gate != "G8":
            options.extend(("accept", "confirm"))
        claims.append(
            dict(
                gate=gate,
                claim=row["viewId"],
                evidence=pins,
                question=f"{row['title']} · {gate} · {row['chapter']} · {checks[0]['observation']}",
                recommendation="reject"
                if status == "FAIL"
                else "accept"
                if status == "PASS"
                else "defer",
                options=options,
            )
        )
    for pin in sorted({p["identity"] for p in parts if p["identity"]}):
        claims.append(
            dict(
                gate="G5",
                claim="geometry/" + pin,
                evidence={"part": pin},
                question="Is this exact geometry suitable for all listed uses?",
                recommendation="defer",
                options=[
                    "accept",
                    "confirm",
                    "reject",
                    "defer",
                    "changes",
                    "observation",
                    "reverse",
                    "reopen",
                ],
            )
        )
    return claims


def project(
    report: Row,
    history: list[Row],
    *,
    writable: bool,
    proofs: dict[str, str] | None = None,
    issuance: bool = False,
) -> None:
    by_view: dict[str, list[Row]] = {}
    for use in report["uses"]:
        by_view.setdefault(use["view"], []).append(use)
    proposals = {}
    for row in report["views"]:
        parts = by_view.get(row["viewId"], [])
        proof = (proofs or {}).get(row["viewId"])
        pilot = bool(proof and report["profile"] == "baseline")
        claims = questions(row, [p for p in parts if p["kind"] != "derived"], parts)
        for claim in sorted(claims, key=lambda c: c["gate"] == "G8") if pilot else claims:
            gate = claim["gate"]
            main = claim["claim"] == row["viewId"]
            if pilot and main:
                if gate in ("G3", "G4"):
                    claim["evidence"]["task"] = row["selection"]["binding"]
                if gate in ("G5", "G6", "G7", "G8"):
                    claim["evidence"].update(
                        measurements=proof, capture=row["selection"]["identity"]
                    )
                if gate == "G8":
                    prerequisites = {g: s for g, s in row["gates"].items() if g != "G8"}
                    if (
                        issuance
                        and prerequisites == PREREQUISITES
                        and any(
                            c["id"] == "rubric" and c["status"] == "PASS" for c in row["checks"]
                        )
                    ):
                        claim["options"].extend(("accept", "confirm"))
                    claim["evidence"]["proofs"] = digest(prerequisites)
                    claim["evidence"]["prerequisites"] = digest(
                        [c["evidence"] for c in claims if c["gate"] != "G8"]
                    )
                if gate in ("G3", "G4", "G5", "G6", "G7"):
                    claim["question"] = (
                        f"{row['title']} · {gate} · {row['chapter']} · "
                        + " · ".join(c["observation"] for c in row["checks"] if c["gate"] == gate)
                    )
            key = packet(claim)
            decision = effective(history, claim)
            proposals[key] = {**claim, "packet": key, "effective": decision}
            if decision == "rejected":
                gate = claim["gate"]
                row["gates"][gate] = "FAIL"
                row["checks"].append(
                    dict(
                        gate=gate,
                        id="decision-" + key,
                        status="FAIL",
                        observation="Effective rejection · " + claim["claim"],
                        action="Inspect history and correct or reopen the affected claim.",
                    )
                )
                row["blocker"] = min(row["blocker"] or gate, gate)
            elif main and decision == "accepted" and row["gates"][gate] == "PARTIAL":
                promote = gate == "G2" or (pilot and gate in ("G3", "G4", "G5", "G6", "G7"))
                if pilot and gate == "G8":
                    promote = (
                        issuance
                        and qualified(
                            history,
                            claim,
                            {g: s for g, s in row["gates"].items() if g != "G8"},
                            profile=report["profile"],
                        )
                        and any(
                            c["id"] == "rubric" and c["status"] == "PASS" for c in row["checks"]
                        )
                    )
                if promote:
                    for check in row["checks"]:
                        if check["gate"] == gate and check["status"] == "PARTIAL":
                            check["status"] = "PASS"
                            check["action"] = "Inspect the evidence and recorded ruling."
                            if check["id"] == "alignment":
                                check["observation"] = (
                                    "Reviewed the stamped image and its exact tissue regions."
                                )
                            if gate == "G8":
                                check["observation"] = "Qualified for the selected acquisition."
                    row["gates"][gate] = "PASS"
        row["blocker"] = next(
            (g for g, s in row["gates"].items() if s not in ("PASS", "NA", "EXEMPT")), ""
        )
    report["proposals"] = list(proposals.values())
    report["history"] = [
        dict(
            id=e["id"],
            gate=e["gate"],
            claim=e["claim"],
            at=e["at"],
            question=e["question"],
            outcome=e["outcome"],
            source=e["source"],
            reason=e.get("reason", ""),
            prior=e.get("prior", ""),
            decidedBy=e["decidedBy"],
            recordedBy=e["recordedBy"],
            packet=e["packet"],
            evidence=e["evidence"],
            current=any(scope(e) == scope(c) for c in proposals.values()),
        )
        for e in history
    ]
    report["reviewWritable"] = writable
    report["snapshot"] = digest([report["snapshot"], history])


def submit(path: Path, report: Row, submitted: Row) -> int:
    if report["profile"] not in DECISION_PROFILES or not report["reviewWritable"]:
        raise ValueError("Review writes disabled in preview")
    proposals = {p["packet"]: p for p in report["proposals"]}
    events = []
    expected = {}
    if not submitted["answers"] or submitted.get("explicit") is not True:
        raise ValueError("Explicit answers required")
    for index, answer in enumerate(submitted["answers"]):
        if answer["packet"] not in proposals:
            raise ValueError("Unknown or stale review packet")
        proposal = proposals[answer["packet"]]
        event = {k: v for k, v in proposal.items() if k != "effective"}
        uid = answer["id"]
        if uid in expected:
            raise ValueError("Duplicate decision ID in submission")
        expected[uid] = answer["packet"]
        outcome = answer["outcome"]
        if outcome == "recommendation":
            outcome = proposal["recommendation"]
        event.update(
            id=uid,
            version=submitted["version"] + index,
            at=submitted["at"],
            source=submitted["source"],
            decidedBy=submitted["decidedBy"],
            recordedBy=submitted["recordedBy"],
            explicit=True,
            policy=1,
            outcome=outcome,
            reason=answer.get("reason", ""),
            prior=answer.get("prior", ""),
        )
        if (
            event["gate"] == "G8"
            and event["outcome"] in ("accept", "confirm")
            and (report["profile"] != "baseline" or "accept" not in proposal["options"])
        ):
            raise ValueError("G8 issuance is disabled")
        events.append(event)
    return len(record(path, events, expected, profile=report["profile"]))
