"""Read sealed comparisons without recomputing campaign gates or transferring verdicts."""

from pathlib import Path

from med_assets.artifacts import repo_file
from med_assets.contracts import validate

from .ledger import Row, digest, read
from .protocol_specs import LESSON, read_json

CARDS = {"before": "06ed6246", "committed": "66b76d6b"}


def checked(root: Path, name: str, pin: str) -> bytes:
    raw = repo_file(root, name).read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Changed benchmark file: {name}")
    return raw


def rulings(raw: bytes) -> list[Row]:
    events = []
    for version, line in enumerate(raw.splitlines()):
        item = read(line)
        event = item["decision"]
        validate("QualificationEvent", event)
        fields = ("gate", "claim", "evidence", "question", "options", "recommendation")
        if (
            event["version"] != version
            or item["sha256"] != digest(event)
            or event["packet"] != digest({k: event[k] for k in fields})
            or event["outcome"] not in event["options"]
            or event["evidence"]["view"] != digest(event["claim"])
        ):
            raise ValueError(f"Invalid historical ruling at version {version}")
        events.append(event)
    return events


def pilot_evidence(baseline: Path, manifest: Row, frozen: Row, pilots: Row) -> Row:
    """Verify the archived comparisons using their renderer, controls and media order."""
    files = manifest["files"]
    frames = read(checked(baseline, "matched/receipt.json", files["matched/receipt.json"]))[
        "frames"
    ]
    measurements = read(
        checked(baseline, "pilot-measurements.json", files["pilot-measurements.json"])
    )
    comparisons = {}
    for key, pilot in pilots.items():
        original = frozen[key]
        controls = {name: frames[name] for name in original["controls"]}
        proof = measurements[key] | {
            "frame": controls[key + "_center"],
            "source": original["source"],
            "verifier": manifest["verifier"],
            "controlsPin": digest(controls),
        }
        if digest(proof) != pilot["measurements"] or digest(original["media"]) != pilot["media"]:
            raise ValueError(f"Changed historical comparison: {key}")
        paths = {}
        for name, frame in controls.items():
            paths[name] = {}
            for ext, pin in frame["files"].items():
                file = f"matched/{name}.{ext}" + (".gz" if ext == "labels" else "")
                checked(baseline, file, pin)
                paths[name][ext] = str(baseline / file)
        comparisons[key] = {"measurements": proof, "media": original["media"], "controls": paths}
    return comparisons


def history(root: Path) -> dict[str, Row]:
    archive = root / "benchmark"
    source = root / "replay/inputs" / LESSON / "qualification"
    baseline = root / "replay/baseline"
    pins = read_json(repo_file(archive, "history.json"))

    def document(name: str) -> Row:
        return read(checked(source, name, pins[name]))

    records: dict[str, Row] = {}
    for name, revision in CARDS.items():
        file = f"{name}.json"
        card = read(checked(archive, file, pins[file]))
        if card["cohort"] != "direct-skin-bmode":
            raise ValueError("Unexpected historical scorecard cohort")
        for row in card["views"]:
            record = records.setdefault(row["viewId"], {})
            if revision in record:
                raise ValueError("Duplicate historical scorecard row")
            record[revision] = row

    scopes = document("reference-scopes-v1.json")
    for edition in ("views", "issuedV02"):
        for key, scope in scopes[edition].items():
            validate("Exemption", scope)
            records.setdefault(key, {}).setdefault("referenceScopes", {})[edition] = scope

    adoption = document("adoption.json")
    manifest = read(checked(baseline, "manifest.json", adoption["manifestSha256"]))
    for name, pin in manifest["files"].items():
        if name not in {
            "matched/receipt.json",
            "pilot-measurements.json",
            "captures/captures.ndjson",
        }:
            checked(baseline, name, pin)
    if manifest["files"]["captures/captures.ndjson"] != adoption["capturesSha256"]:
        raise ValueError("Historical capture ledger differs from adoption")
    ledger = checked(baseline, "captures/captures.ndjson", adoption["capturesSha256"])
    for line in ledger.splitlines():
        entry = read(line)
        receipt = entry["receipt"]
        key = receipt["binding"]["viewId"]
        if digest(receipt) != entry["id"]:
            raise ValueError(f"Historical receipt mismatch: {key}")
        name = f"captures/{receipt['scan']}.png"
        checked(baseline, name, receipt["scan"])
        records.setdefault(key, {}).setdefault("captures", {})[entry["id"]] = {
            "path": str(baseline / name),
            "receipt": receipt,
        }

    pilots = document("pilot-reviews-v02.json")
    frozen = read(checked(archive, "pilot-evidence.json", pins["pilot-evidence.json"]))
    comparisons = pilot_evidence(baseline, manifest, frozen, pilots)
    for event in rulings(checked(source, "rulings.ndjson", pins["rulings.ndjson"])):
        key = event["claim"]
        record = records.setdefault(key, {})
        record.setdefault("rulings", []).append(event)
        if event["gate"] != "G8":
            continue
        pilot = pilots[key]
        binding = record["captures"][pilot["capture"]]["receipt"]["binding"]
        expected = {
            "chapter": digest(binding["chapter"]),
            "rubric": digest(binding),
            "capture": pilot["capture"],
            "references": pilot["media"],
            "measurements": pilot["measurements"],
        }
        if not expected.items() <= event["evidence"].items():
            raise ValueError(f"Historical pilot scope mismatch: {key}")
        record["pilot"] = pilot
        record["comparison"] = comparisons[key]
    if pilots.keys() != {k for k, v in records.items() if "pilot" in v}:
        raise ValueError("Unbound pilot review")
    return records
