"""Stable requirements and fail-closed reduction for mounted and unmounted studies."""

from dataclasses import dataclass

from .ledger import Row


@dataclass(frozen=True)
class Check:
    gate: str
    id: str
    owner: str
    method: str
    action: str


CHECKS = (
    Check(
        "G1",
        "membership",
        "Lessons",
        "Independent visit and scope reconciliation",
        "Repair chapter membership or acquisition class.",
    ),
    Check(
        "G2",
        "purpose",
        "Lessons",
        "Prompt, learner tasks and negative control",
        "Review the intended cues and confounders.",
    ),
    Check(
        "G3",
        "acquired",
        "References",
        "Decode primary and ordered companions",
        "Restore the selected acquired panels and confirm cue support.",
    ),
    Check(
        "G3",
        "acoustics",
        "Reviewer",
        "Acquired evidence only",
        "Review unsupported acoustic cues on the same acquisition.",
    ),
    Check(
        "G4",
        "target",
        "References",
        "Pinned target and material overlay",
        "Restore the stamped image and author the missing overlay.",
    ),
    Check(
        "G4",
        "alignment",
        "Reviewer",
        "Exact stamped target and nonempty regions",
        "Check alignment and rasterized regions on the stamped image.",
    ),
    Check(
        "G5",
        "placement",
        "AssetKit",
        "Named exports, side, stage, role and active chapter",
        "Resolve conflicting or missing placements.",
    ),
    Check(
        "G5",
        "slicing",
        "AssetKit",
        "Topology, registration, quality and aided localization",
        "Verify the selected representation and replay affected uses.",
    ),
    Check(
        "G6",
        "neighbors",
        "Acquisition",
        "Fixed-phase spatial sweep",
        "Replay −1, −0.5, 0, +0.5 and +1 mm at fixed phase for the pilots.",
    ),
    Check(
        "G6",
        "contact",
        "Acquisition",
        "Surface contact and post-draw visibility",
        "Verify contact, exclusions, landmarks and protected measurements.",
    ),
    Check(
        "G7",
        "standard",
        "Renderer",
        "Pinned Standard capture and selected payloads",
        "Save a current Standard acquisition in Workbench.",
    ),
    Check(
        "G7",
        "calibration",
        "Renderer",
        "Source audit and case-specific layer verification",
        "Verify calibration, settings, renderer branches and applicable exceptions.",
    ),
    Check(
        "G8",
        "rubric",
        "Reviewer",
        "All rubric axes, caps and misleading findings",
        "Complete a capture-bound review, including applicable caps.",
    ),
    Check(
        "G8",
        "ruling",
        "Maintainer or named agent",
        "Current explicit approval and prerequisites",
        "Resolve blockers and record a scoped judgment.",
    ),
)
ORDER = ("FAIL", "MISSING", "UNVERIFIED", "PARTIAL", "EXEMPT", "PASS")


def list_checks() -> tuple[Check, ...]:
    return CHECKS


def reduce_gate(results: list[str]) -> str:
    if not results or any(s not in (*ORDER, "NA") for s in results):
        raise ValueError("Empty or invalid gate")
    return next((s for s in ORDER if s in results), "NA")


def evaluate(facts: Row) -> Row:
    view = facts["row"].copy()
    acquired = [m for m in view["media"] if m["kind"] == "clinical"]
    spatial = [m for m in view["media"] if m["kind"] in ("synthetic", "overlay")]

    def pair(items, complete):
        states = {item["state"] for item in items}
        status = (
            "FAIL"
            if states - {"verified", "offline", "missing"}
            else "MISSING"
            if not items or not complete or "missing" in states
            else "UNVERIFIED"
            if "offline" in states
            else "PASS"
        )
        return status, ", ".join(m["label"] + " " + m["state"] for m in items) or "No declaration"

    target = pair(spatial, {i["kind"] for i in spatial} == {"synthetic", "overlay"})
    state = view["selection"]["state"]
    scan = {"current": "PASS", "missing": "MISSING", "stale evidence": "UNVERIFIED"}.get(
        state, "FAIL"
    )
    failure = facts["failure"]
    requirements = facts["requirements"]
    incompatible = [r["landmark"] for r in requirements if r["incompatible"]]
    missing = [r["landmark"] for r in requirements if r["missing"] or r["kind"] == "missing"]
    pose = "No verified spatial sweep for this acquisition."
    if failure:
        pose = (
            failure["evidence"]["reason"]
            + " "
            + str(sum(item["experiment"] == "retained" for item in failure["observations"]))
            + " retained atlas observations"
        )
    results = {
        "membership": (
            "PASS" if facts["chapters"] > 0 else "MISSING",
            f"{facts['chapters']} assigned chapters reconciled with visits.",
        ),
        "purpose": ("PARTIAL" if facts["purpose"] else "MISSING", view["question"]),
        "acquired": pair(acquired, facts["primary"]),
        "acoustics": (
            "PARTIAL" if acquired else "MISSING",
            facts["quality"] + " · " + view["limits"],
        ),
        "target": target,
        "alignment": (
            "PARTIAL" if target[0] == "PASS" else "UNVERIFIED",
            "Review the alignment of the exact stamped target and overlay.",
        ),
        "placement": (
            "FAIL" if incompatible else "MISSING" if missing else "PASS",
            f"{len(requirements)} requirements. Incompatible {', '.join(incompatible) or 'none'}. Missing {', '.join(missing) or 'none'}.",
        ),
        "slicing": ("UNVERIFIED", "Supply does not establish section visibility or recognition."),
        "neighbors": (
            "FAIL" if failure else "MISSING" if state == "missing" else "UNVERIFIED",
            pose,
        ),
        "contact": (
            "UNVERIFIED",
            "Contact, post-draw cues and measurements lack a complete matched proof.",
        ),
        "standard": (scan, "Selected capture · " + state),
        "calibration": (
            "UNVERIFIED",
            facts["exception"] or "Source and calibration audit outstanding.",
        ),
        "rubric": ("MISSING", "No current review. Historical scores excluded."),
        "ruling": ("PARTIAL", "No effective qualification ruling."),
    }
    for key, result in facts.get("verified", {}).items():
        if results[key][0] != "FAIL":
            results[key] = result
    active = view["scope"] == "active"
    view["checks"] = [
        dict(
            gate=c.gate,
            id=c.id,
            status=results[c.id][0] if active else "NA",
            observation=results[c.id][1]
            if active
            else view["hold"] or "Outside active B-mode scope.",
            action="Review the recorded evidence."
            if results[c.id][0] == "PASS" and active
            else c.action,
        )
        for c in CHECKS
    ]
    view["gates"] = {
        g: reduce_gate([r["status"] for r in view["checks"] if r["gate"] == g])
        for g in dict.fromkeys(c.gate for c in CHECKS)
    }
    view["blocker"] = next(
        (g for g, status in view["gates"].items() if status not in ("NA", "PASS", "EXEMPT")), ""
    )
    return view
