"""Private comparison gate. Never update the selection, rewrite a baseline or publish a verdict."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import zlib
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from assetkit.guides import read_guides
from med_assets.artifacts import unique_keys
from med_assets.ultrasound.validation.repair import evaluate
from sites.workbench.guides.__main__ import filling_assets
from sites.workbench.regional_player import REPO, SELECTION, selected_study
from sites.workbench.volumetric import RegionalBundle

from .audit_occupancy import active_meshes, audit_region, configurations, digest, owners
from .occupancy_fields import catalog
from .raster import Raster
from .relationship_inventory import (
    changes,
    checksum,
    delta,
    freeze,
    inspect_region,
    inventory,
    sampling,
    scans,
)

FROZEN = REPO / "records/campaigns/ultrasound-relationship-v1.0.1.json"


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")


def table(path, rows):
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(
            {k: " ".join(v) if isinstance(v, list) else v for k, v in row.items()} for row in rows
        )


def inputs(study, region, companion):
    """Hash only co-mounted anatomy. Inactive patches and other variants stay isolated."""
    common = {
        k: region.get(k) for k in ("dims", "origin", "spacing", "fine", "gland", "orientation")
    }
    payloads = region["payloads"]
    result = {}
    for name, state, patch, presets, fill in configurations(study, region, companion):
        paths = [path for _, path in active_meshes(region, state, patch, fill)]
        paths.extend(state.get("skinMeshes", region["skinMeshes"]))
        stems = [state["volumeStem"]]
        lesion = None
        if patch:
            lesion = next(p for p in region["patches"] if p["id"] == patch)
            stems.append(lesion["stem"])
        paths.extend(stem + ext for stem in stems for ext in (".bin", ".json"))
        details = state.get("details", [])
        paths.extend(d["path"] for d in details)
        paths = [p for p in paths if not p.startswith("filling/")]
        result[name] = checksum(
            [
                common,
                lesion,
                details,
                list(active_meshes(region, state, patch, fill)),
                [payloads[p] for p in paths],
                sorted(p["id"] for p in presets),
            ]
        )
    return result


def candidates(gold, trial, audit, guide, companion, binding, raster, claims):
    """Recheck changed regions and trace impacted cases to every saved position."""
    if gold.regions.keys() != trial.regions.keys() or gold.presets.keys() != trial.presets.keys():
        raise ValueError("Regional or preset inventory differs")
    for k in ("schemaVersion", "renderer", "fidelity"):
        if gold.manifest.get(k) != trial.manifest.get(k):
            raise ValueError(f"Unsupported change to {k}")
    required = {}
    alerts = set()
    missing = set()
    comparisons = []
    independent = []
    changed_cases = []
    for key, base in audit["regions"].items():
        selected = gold.regions[key]
        proposed = trial.regions[key]
        old = inputs(gold, selected, companion)
        new = inputs(trial, proposed, companion)
        if old.keys() != new.keys():
            raise ValueError(f"Changed case inventory in {key}")
        changed = {name for name in old if old[name] != new[name]}
        affected = set(changed)
        for name in changed:
            changed_cases.append(f"{key}/{name}")
        old_sweeps = {s["id"]: s for s in selected["sweeps"]}
        new_sweeps = {s["id"]: s for s in proposed["sweeps"]}
        for state, c in base["cases"].items():
            for p in c["presets"]:
                before, after = gold.presets[p], trial.presets[p]
                if any(before.get(x) != after.get(x) for x in ("regionId", "variantId", "patchId")):
                    raise ValueError("Changed preset assembly: " + p)
                if before != after or old_sweeps[p] != new_sweeps[p]:
                    affected.add(state)
        region = base
        if affected:
            refs = defaultdict(lambda: None, owners(binding, key))
            region = audit_region(trial, proposed, raster, companion, refs, guide)
            for state in base["cases"]:
                if scans(region, state) != scans(base, state):
                    raise ValueError(f"Changed acquisition lengths in {key}/{state}")
                notices, unavailable = changes(key, state, base, region)
                alerts.update(notices)
                missing.update(unavailable)
                if notices or unavailable:
                    affected.add(state)
        lines = list(inspect_region(gold, trial, key, base, region, raster))
        comparisons.extend(lines)
        for row, _, _, _ in lines:
            if row.key in claims:
                affected.add(row.case)
                # A repair to a shared fork must protect its plaque control, even when
                # the intended target is a single preset. Distinct variants are keyed
                # by their own geometry and checked when the source is shared.
                gold_case = base["cases"][row.case]
                names = (row.rule.first, row.rule.second)
                for sibling, case in base["cases"].items():
                    if case["stem"] == gold_case["stem"] or all(
                        case["parts"].get(n, {}).get("key") == gold_case["parts"][n]["key"]
                        for n in names
                    ):
                        affected.add(sibling)
        for state in affected:
            required.update(scans(base, state))
        if affected:
            independent.append(
                dict(
                    region=key,
                    states=sorted(affected),
                    grid=region["grid"],
                    examples=region.get("example"),
                )
            )
    return comparisons, required, alerts, missing, changed_cases, independent


def compare(root, audit_path, output, trial_path, claims, targets, evidence_path, protect):
    expected = read(FROZEN)
    raw = audit_path.read_bytes()
    if digest(raw) != expected["audit"]:
        raise ValueError("Use the exact registered occupancy report")
    audit = json.loads(raw, object_pairs_hook=unique_keys)
    gold = selected_study(root / "study")
    guide = catalog(gold)
    binding = read_guides(REPO)
    if (
        not binding
        or binding.study != gold.digest
        or audit["study"] != gold.digest
        or guide["catalog"] != audit["catalog"]
        or audit["catalog"] != SELECTION["guideCatalog"]
    ):
        raise ValueError("Unverified regional sources or Guide catalog")
    assets = filling_assets(root / "filling")
    companion = (json.loads(assets["api/filling"]), assets)
    if trial_path:
        if (trial_path / "manifest.json").is_file():
            trial = RegionalBundle(trial_path)
        else:
            trial = RegionalBundle(trial_path / "study")
            filling_assets(trial_path / "filling")
    elif claims or targets or evidence_path or protect:
        raise ValueError("A repair claim or proof requires a private candidate")
    else:
        trial = gold
    uses = [row for key, r in audit["regions"].items() for row in inventory(key, r)]
    lines, scope, alerts, missing, changed, examples = candidates(
        gold, trial, audit, guide, companion, binding, Raster(), claims
    )
    all_views = {
        name: n
        for r in audit["regions"].values()
        for case in r["cases"]
        for name, n in scans(r, case).items()
    }
    if protect & targets or not protect <= all_views.keys():
        raise ValueError("Use distinct, registered control acquisitions")
    scope.update({v: all_views[v] for v in protect})
    control = freeze(digest(raw), audit, lines, uses)
    if control != expected:
        raise ValueError(
            "Frozen relationship baseline differs. Inspect input and measurement drift."
        )
    evidence = None
    proof_digest = None
    if evidence_path:
        try:
            evidence = read(evidence_path)
            proof_digest = checksum(evidence)
        except (OSError, ValueError) as exc:
            missing.add(f"unreadable evidence: {exc}")
            evidence = None
    comparisons = [row for row, *_ in lines]
    result = evaluate(
        comparisons,
        baseline=gold.digest,
        candidate=trial.digest,
        claim=claims,
        scope=scope,
        target_presets=targets,
        alerts=alerts,
        unverified=missing,
        evidence=evidence,
    )
    info = dict(
        version=1,
        study=gold.digest,
        candidate=trial.digest,
        baseline=checksum(control),
        claims=sorted(claims),
        targets=sorted(targets),
        changed=sorted(changed),
        reviews=sorted(alerts),
        protected=sorted(protect),
        outcome=asdict(result),
        measurements=dict(delta(lines)),
        changedRegions=examples,
        proof=proof_digest,
    )
    write(output / "decision.json", info)
    table(output / "contacts.csv", uses)
    table(output / "sampling.csv", list(sampling(audit)))
    table(
        output / "baseline.csv",
        [
            dict(
                key=key,
                work=item["work"],
                case=item["case"],
                region=item["region"],
                relation=item["rule"],
                roles=item["roles"],
                open=old.before.violation,
                violationMm3=item["baseline"]["mm3"],
                violationCells=old.before.cells,
                pieces=old.before.pieces,
                groups=old.before.groups,
                sharedCells=item["sharedCells"],
                pairSamplePositions=item["positions"],
                dependent=sorted(old.dependent),
            )
            for old in sorted(comparisons, key=lambda c: c.key)
            for key, item in [(old.key, control["checks"][old.key])]
        ],
    )
    print(
        result.status,
        len(lines),
        "checks,",
        len(result.open_groups),
        "open groups,",
        len(result.blockers),
        "blocks,",
        len(result.holds),
        "holds",
    )
    return {"blocked": 1, "hold": 2, "clear": 0}[result.status]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, help="Registered v1 directory")
    p.add_argument("audit", type=Path, help="Pinned control audit.json")
    p.add_argument("output", type=Path, help="New private folder outside the supplied packages")
    p.add_argument(
        "--candidate",
        type=Path,
        help="Restored private v1 folder, or study/ using the unchanged registered filling control",
    )
    p.add_argument(
        "--claim", action="append", default=[], help="One relationship@case per requested repair"
    )
    p.add_argument(
        "--target", action="append", default=[], help="One intended acquisition per argument"
    )
    p.add_argument(
        "--protect",
        action="append",
        default=[],
        help="Additional registered control acquisition, for example the abnormal NT case",
    )
    p.add_argument(
        "--evidence", type=Path, help="Ordered grayscale, map, aperture and review records"
    )
    args = p.parse_args()
    if (
        args.output.is_symlink()
        or args.output.exists()
        or any(
            directory and args.output.resolve().is_relative_to(directory.resolve())
            for directory in (args.root, args.candidate)
        )
    ):
        p.error("Use a fresh directory outside the input packages")
    args.output.mkdir(mode=0o700, parents=True)
    try:
        return compare(
            args.root,
            args.audit,
            args.output,
            args.candidate,
            set(args.claim),
            set(args.target),
            args.evidence,
            set(args.protect),
        )
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        StopIteration,
        AttributeError,
        IndexError,
        subprocess.CalledProcessError,
        zlib.error,
    ) as e:
        write(args.output / "decision.json", dict(outcome=dict(status="hold", holds=[str(e)])))
        print("hold", e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
