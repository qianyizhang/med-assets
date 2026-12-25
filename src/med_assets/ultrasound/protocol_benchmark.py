"""Inspect and compare exact Protocol Views locally. No service or approval writes."""

import argparse
import json
from collections import Counter
from pathlib import Path

from med_assets.artifacts import repo_file
from med_assets.contracts import validate

from .ledger import Row, digest, read
from .protocol_history import CARDS, checked, history
from .protocol_media import decode, inspect
from .protocol_specs import SPECS, ProtocolSpecs, read_json

AXES = ("anatomy", "plane", "echogenicity", "acoustics")


def score(review: Row, scope: Row) -> str:
    if review["scope"] != scope or digest(review["scope"]) != digest(scope):
        raise ValueError("Stale review scope. Inspect this capture and its references again.")
    scores = review["scores"]
    if set(scores) != set(AXES):
        raise ValueError("Score all four axes, using null for unassessed")
    values = [scores[key] for key in AXES]
    validate("ReviewScores", values)
    if (
        not all(
            isinstance(review[k], str) and review[k].strip() for k in ("reviewer", "observation")
        )
        or type(review["misleading"]) is not bool
        or not isinstance(review["caps"], list)
        or any(v is not None and type(v) is not int for v in values)
    ):
        raise ValueError("Incomplete review or invalid score type")
    if (
        scope["holds"]
        or review["misleading"]
        or review["caps"]
        or any(v is None or v < 3 for v in values)
    ):
        return "hold"
    return "numeric threshold met · independent review required"


def candidate(study: Path, preset: Row, row: Row, manifest: str, renderer: str) -> Row:
    capture = preset["capture"]
    decode(checked(study, capture["path"], capture["sha256"]))
    registration = preset["registration"]
    saved = registration["reference"]
    primary = saved["primaryClinical"]
    synthetic = saved.get("synthetic")
    if synthetic and (
        primary != row["references"]["primaryClinical"]
        or synthetic
        not in [
            row["references"].get("synthetic"),
            *row["references"].get("alternateSynthetic", []),
        ]
    ):
        raise ValueError(f"Study cue binding differs from catalog: {preset['id']}")
    return {
        "manifestSha256": manifest,
        "renderer": renderer,
        "captureSha256": capture["sha256"],
        "sourceAcquisition": registration["sourceAcquisition"],
        "embeddedPrimary": primary,
        "primaryMatch": (
            "absent"
            if primary is None
            else "same"
            if primary == row["references"]["primaryClinical"]
            else "different"
        ),
        "embeddedRubric": registration.get("rubric") is not None,
        "embeddedTarget": synthetic["sourceId"] if synthetic else None,
    }


def benchmark(root: Path, study: Path | None, view: str | None, issued: bool = False) -> Row:
    inputs = root / "replay/inputs"
    media = root / "replay/baseline/media"
    current = ProtocolSpecs(inputs)
    original = ProtocolSpecs(inputs, v02=True)
    records = history(root)
    exemptions = read_json(repo_file(inputs, str(SPECS / "exemptions.json")))
    for exception in exemptions["exemptions"]:
        validate("HistoricalException", exception)
    selected = original if issued else current
    if view and view not in selected.views:
        if view in current.aliases:
            raise ValueError("Historical ID. Use --issued to inspect its original definition.")
        raise ValueError(f"Unknown Protocol View: {view}")

    # Check both editions, including references absent from the regional installation.
    paths: dict[str, Path] = {}
    bound = {}
    for specs in (current, original):
        for key in specs.views:
            rows = inspect(inputs, media, specs, key, paths)
            for item in rows:
                if item["state"] != "verified":
                    raise ValueError(f"{key}: {item['label']} is {item['state']}")
            bound[specs.v02, key] = rows
    sources = {}
    for source in selected.sources.values():
        pin = source["blobSha256"]
        if pin not in paths:
            # Supplemental clinical sources belong to the private benchmark,
            # independent of which learner installation happens to be present.
            folder = (
                media if repo_file(media, pin, exists=False).exists() else root / "benchmark/media"
            )
            decode(checked(folder, pin, pin))
            paths[pin] = folder / pin
        sources[pin] = source["kind"]

    scans: dict[str, Row] = {}
    captures: dict[str, str] = {}
    if study:
        raw = repo_file(study, "manifest.json").read_bytes()
        document = read(raw)
        validate("VolumetricManifest", document)
        manifest = digest(raw)
        for p in document["presets"]:
            key = p["id"]
            if key in scans:
                raise ValueError(f"Duplicate preset: {key}")
            row = selected.authored.get(key) or original.authored.get(key)
            if not row:
                raise ValueError(f"Unknown study view: {key}")
            scans[key] = candidate(study, p, row, manifest, document["renderer"])
            captures[key] = str(repo_file(study, p["capture"]["path"]))

    if not view:
        return {
            "authored": len(current.views),
            "issued": len(original.views),
            "rubrics": sum(bool(r["rubric"]) for r in current.authored.values()),
            "held": sum(r["status"] == "held" for r in current.authored.values()),
            "withoutPrimary": [
                k for k, r in current.authored.items() if not r["references"]["primaryClinical"]
            ],
            "verifiedBlobs": Counter(sources.values()),
            "sources": Counter(s["kind"] for s in selected.sources.values()),
            "scorecards": {rev: sum(rev in r for r in records.values()) for rev in CARDS.values()},
            "rulings": sum(len(r.get("rulings", [])) for r in records.values()),
            "pilots": sum("pilot" in r for r in records.values()),
            "priorCaptures": sum(len(r.get("captures", {})) for r in records.values()),
            "presets": len(scans),
            "embeddedRubrics": sum(s["embeddedRubric"] for s in scans.values()),
            "embeddedTargets": sum(bool(s["embeddedTarget"]) for s in scans.values()),
            "primaryMatch": Counter(s["primaryMatch"] for s in scans.values()),
            "viewIds": list(selected.views),
        }

    row = selected.authored[view]
    refs = row["references"]
    scan = scans.get(view)
    items = bound[issued, view]
    targets = selected.synthetic_bindings(view)
    holds = []
    if row["status"] != "active" or row["archetype"] != "direct-skin-bmode":
        holds.append("outside active direct-skin B-mode cohort")
    if not row["rubric"] or not refs["primaryClinical"] or refs["quality"] != "strong":
        holds.append("incomplete rubric or limited reference support")
    if not scan or scan["primaryMatch"] != "same":
        holds.append("missing scan or unmatched embedded primary")
    scope = {
        "view": view,
        "guidelineSha256": digest(selected.families[selected.views[view]["family"]]),
        "edition": "v0.2" if issued else "authored",
        "chapter": row["representative"],
        "viewSha256": digest(row),
        "rubricVersion": (row["rubric"] or {}).get("version"),
        "sourcesSha256": digest(
            [
                selected.primary(view),
                selected.companions(view),
                *[selected.sources[t["sourceId"]] for t in targets],
            ]
        ),
        "mediaSha256": [item["sha256"] for item in items],
        "candidate": scan,
        "holds": holds,
    }
    embedded = scan["embeddedPrimary"] if scan else None
    return {
        "embeddedPrimaryPath": str(paths[selected.sources[embedded]["blobSha256"]])
        if embedded
        else None,
        "scope": scope,
        "capture": captures.get(view),
        "definition": row,
        "guideline": selected.families[selected.views[view]["family"]],
        "primary": selected.primary(view),
        "companions": selected.companions(view),
        "syntheticTargets": [selected.sources[t["sourceId"]] for t in targets],
        "media": [dict(item, path=str(paths[item["sha256"]])) for item in items],
        "historicalOnly": records.get(view, {}),
        "historicalExemptions": [e for e in exemptions["exemptions"] if e["viewId"] == view],
        "reviewTemplate": {
            "scope": scope,
            "scores": dict.fromkeys(AXES),
            "reviewer": "",
            "observation": "",
            "caps": [],
            "misleading": None,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local/ultrasound"))
    parser.add_argument("--study", type=Path)
    parser.add_argument("--view")
    parser.add_argument("--issued", action="store_true", help="Use the issued v0.2 catalog")
    parser.add_argument("--review", type=Path, help="Check a new, scoped local rating")
    args = parser.parse_args()
    if args.review and not (args.view and args.study):
        parser.error("--review needs --view and --study")
    try:
        result = benchmark(args.root, args.study, args.view, args.issued)
        if args.review:
            result = {
                "scope": result["scope"],
                "result": score(read_json(args.review), result["scope"]),
            }
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
