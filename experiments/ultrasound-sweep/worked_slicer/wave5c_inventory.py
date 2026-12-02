"""Reconcile the retained Wave 5C inventory against the prepared canonical player."""

import argparse
import csv
from collections import Counter
from pathlib import Path

import survey_chapter_assets as survey
from med_assets.artifacts import repo_file, verify_payload
from ultrasound_discovery import identity

from assetkit.registry import AssetRegistry, RecordExportRef

from .canonical import read_pinned
from .compact import load_visit
from .overlay import PREFIX, REPO, encoded, file_route, verify_tree
from .schema import mesh_bytes, visit_data

WORKED = "worked"
DUPLEX = "carotid-duplex"
SURFACES = {WORKED: 1605, DUPLEX: 432}
LEDGER_FIELDS = (
    "surface",
    "unit",
    "chapter",
    "role",
    "part",
    "baseline_occurrences",
    "disposition",
    "export_refs",
    "sha256",
    "reason",
    "evidence",
)
AAA = {
    "lumen": ("aaa-lumen", "aorta", "iliac-left", "iliac-right"),
    "wall": ("aaa-outer-wall", "aorta"),
    "mural": ("mural-thrombus",),
    "vein": ("ivc",),
    "vertebrae": ("vertebrae",),
    "torso": ("torso",),
}
CAROTID = {"CCA": "cca", "ICA": "ica", "ECA": "eca", "IJV": "jugular", "VA": "vertebral"}


def worked_parts(name, label):
    if name.startswith("aaa-"):
        return AAA[label]
    if label == "Patient exterior":
        return ("skin-display",)
    if label == "Carotid plaque":
        return ("posterior-plaque",)
    side, vessel, *lumen = label.split()
    key = side.lower() + "-" + CAROTID[vessel]
    if name == "carotid-plaque" and key == "right-ica":
        return ("residual-lumen", key) if lumen else ("right-ica-wall", key)
    return (key,)


def worked_row(row, visit, saved, scene):
    chapter, label = row["chapter"], row["part"]
    if chapter in visit["heldChapters"]:
        hold = visit["heldChapters"][chapter]
        return "ordinary-playback-hold", (), hold["reason"], hold["route"]
    frame = saved[chapter]
    evidence = (
        visit["route"] + "?chapter=" + chapter + "&frame=" + str(frame["evidenceFrame"]) + "#exam"
    )
    mapped = [scene[key] for key in worked_parts(visit["id"], label) if key in scene]
    if visit["id"].startswith("aaa-") and label in {"wall", "lumen"}:
        mapped = [part for part in mapped if part["tissue"] == label]
    if visit["id"].startswith("carotid-"):
        mapped = mapped[:1]
    if not mapped:
        return (
            "retained-legacy-gap",
            (),
            "The historical role has no explicit binding in this saved acquisition.",
            evidence,
        )
    required = set(frame.get("requiredParts", []))
    if frame.get("shadow") and required & {part["id"] for part in mapped}:
        status = "registered-shadow"
        reason = (
            "The governed target supports the modeled shadow and withheld result at this frame."
        )
    elif any(part["id"] in required and not part["displayOnly"] for part in mapped):
        status = "registered-section-input" if row["role"] == "section-input" else "registered-primary"
        reason = "The named parts are required by the registered saved acquisition."
    else:
        status = "registered-context"
        reason = "The named parts supply scene context for the saved acquisition."
    if visit["id"].startswith("carotid-") and not label.endswith(" lumen") and mapped[0]["tissue"] == "lumen":
        reason += " The vessel outline uses the same governed lumen mesh."
    return status, mapped, reason, evidence


def duplex_row(row, station, root, routes, bindings, witnesses):
    name, role, part = row["unit"], row["role"], row["part"]
    side, segment = station["side"], station["segment"].split("-")[0]
    evidence = root + "?side=" + side
    if role == "reconstruction" and part == side + " stitched lumen":
        route = root + "data/scenes/" + side + "-stitched.mesh"
        return (
            "registered-reconstruction",
            (routes[route],),
            "Verified tracked-section reconstruction with its own scope.",
            route,
        )
    if role == "primary-3d" and part == "skin":
        route = root + "data/scenes/skin.mesh"
        return (
            "registered-context",
            (bindings[route],),
            "The skin supplies contact and orientation.",
            evidence,
        )
    if role != "section-input":
        raise ValueError(f"Unknown duplex row role: {name}/{role}/{part}")
    key = part if part.startswith(("left-", "right-")) else side + "-" + part
    route = root + "data/scenes/" + key + ".mesh"
    bound = bindings[route]
    held_subclavian = {
        "right-subclavian": {"right-clavicle", "right-first-rib", "right-scalene"},
        "left-subclavian": {"left-clavicle"},
    }
    if part.endswith("-temporal-bone") or part in held_subclavian.get(name, set()):
        return (
            "task-hold",
            (bound,),
            "The recorded named station views cannot localize this landmark.",
            evidence,
        )
    artery = part.removeprefix(side + "-")
    if artery == segment or segment == "bulb" and artery in {"cca", "ica", "eca"}:
        return (
            "registered-section-input",
            (bound,),
            "Governed source for the named artery or bifurcation.",
            evidence,
        )
    views = [
        item
        for item in witnesses.get(part, {}).get("namedViews", [])
        if item["id"].split("/")[0] == name and item["pixels"] > 0
    ]
    if views:
        return (
            "registered-section-input",
            (bound,),
            "Positive section intersection in a named saved station view.",
            root + "data/" + views[0]["path"],
        )
    return (
        "registered-context",
        (bound,),
        "Pinned section context with no positive visibility witness for this station.",
        evidence,
    )


def reconcile(prepared, baseline, decision_path, overlay, sections, output, *, repo=REPO):
    decision = survey.read_json(repo_file(repo, decision_path))
    evidence = decision["inventoryEvidence"]
    proof = survey.read_json(prepared / "preparation.json")
    if proof["wave"] != "5C" or identity(repo / decision_path)["sha256"] != proof["decisionSha256"]:
        raise ValueError("Expected the exact prepared Wave 5C decision")
    routes = read_pinned(prepared / "routes.json", proof["routesSha256"])
    package = prepared / "worked-package"
    receipt = read_pinned(package / "receipt.json", proof["workedReceiptSha256"])
    player = prepared / "ultrasound-player"
    verify_tree(player, routes)
    baseline_rows = survey.retained_inventory(baseline)
    rows = [
        row
        for row in baseline_rows.values()
        if row["target_wave"] == "5C" and row["assetkit_relation"] == "unmigrated-gap"
    ]
    if Counter(row["surface"] for row in rows) != SURFACES:
        raise ValueError("Expected all 2,037 retained Wave 5C rows")
    bound = read_pinned(
        overlay / "verification/duplex-bindings.json", evidence["duplexBindingsSha256"]
    )
    witnesses = read_pinned(sections, evidence["sectionWitnessesSha256"])
    declarations = {
        name: load_visit(repo_file(repo, row["declaration"]))[0]
        for name, row in decision["visits"].items()
    }
    catalog = read_pinned(package / "catalog.json", receipt["catalog"]["sha256"])
    visits = {
        row["id"]: row
        for row in catalog["registeredAcquisitions"]["visits"]
        if row["id"] in declarations
    }
    parts = [
        part
        for declaration in declarations.values()
        for part in declaration["record"]["workedSlicer"]["parts"]
    ]
    owners = {row["ref"]["record"] for row in [*bound.values(), *parts]}
    registry = AssetRegistry.load_records(repo, sorted(owners))
    saved, scenes = {}, {}
    for name, decl in declarations.items():
        record, exports = visit_data(decl, registry)
        config = record["workedSlicer"]
        active = {part["id"]: part for part in config["parts"]}
        saved[name] = {row["id"]: row for row in config["chapters"]}
        scenes[name] = {
            key: {part: active[part] for part in chapter.get("parts", active)}
            for key, chapter in saved[name].items()
        }
        for part in active.values():
            route = f"{PREFIX}worked/cases/{decl['owner']}/{config['mediaRoot']}{part['file']}"
            if repo_file(player, file_route(route)).read_bytes() != mesh_bytes(
                repo, part, exports[part["id"]]
            ):
                raise ValueError(
                    f"Prepared Worked mesh differs from its governed export: {name}/{part['id']}"
                )
    for route, claim in bound.items():
        _, _, export = registry.require_record_export(RecordExportRef.model_validate(claim["ref"]))
        if export.sha256 != claim["sha256"] or export.bytes != claim["bytes"] or not export.path:
            raise ValueError(f"Unresolved duplex AssetKit binding: {route}")
        verify_payload(
            repo_file(repo, export.path),
            dict(path=export.path, bytes=claim["bytes"], sha256=claim["sha256"]),
        )
        if (routes[route]["sha256"], routes[route]["bytes"]) != (claim["sha256"], claim["bytes"]):
            raise ValueError(f"Prepared duplex route differs from its governed export: {route}")
    duplex = decision["standalone"]["duplex"]["receipt"]
    root = duplex["route"]
    geometry = survey.read_json(repo_file(player, file_route(root + "data/protocol-geometry.json")))
    stations = {row["id"]: row for row in geometry["stations"] if row["available"]}
    if stations.keys() != set(duplex["stations"]) or stations.keys() != {
        row["unit"] for row in rows if row["surface"] == DUPLEX
    }:
        raise ValueError("Historical and prepared duplex stations differ")
    expected = {
        (name, key)
        for name, visit in visits.items()
        for key in saved[name].keys() | visit["heldChapters"].keys()
    }
    if expected != {(row["unit"], row["chapter"]) for row in rows if row["surface"] == WORKED}:
        raise ValueError("Historical and prepared Worked chapters differ")
    output.mkdir(parents=True, exist_ok=False)
    ledger = output / "gap-reconciliation.csv"
    result = Counter()
    with ledger.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(LEDGER_FIELDS)
        for row in sorted(rows, key=lambda item: tuple(item[key] for key in LEDGER_FIELDS[:5])):
            surface, name, chapter = (row[key] for key in LEDGER_FIELDS[:3])
            if surface == WORKED:
                resolved = worked_row(row, visits[name], saved[name], scenes[name].get(chapter, {}))
            else:
                resolved = duplex_row(row, stations[name], root, routes, bound, witnesses)
            status, matches, reason, evidence_path = resolved
            result[status] += 1
            refs = "|".join(survey.ref_key(item["ref"]) for item in matches if "ref" in item)
            digests = "|".join(item["sha256"] for item in matches)
            writer.writerow(
                [
                    *(row[key] for key in LEDGER_FIELDS[:5]),
                    row["occurrences"],
                    status,
                    refs,
                    digests,
                    reason,
                    evidence_path,
                ]
            )
    (output / "receipt.json").write_bytes(
        encoded(
            dict(
                wave="5C",
                rows=len(rows),
                surfaces=SURFACES,
                dispositions=dict(result),
                baseline=identity(baseline),
                ledger=identity(ledger),
                decisionSha256=proof["decisionSha256"],
                routesSha256=proof["routesSha256"],
            )
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("decision")
    parser.add_argument("overlay", type=Path)
    parser.add_argument("sections", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reconcile(args.prepared, args.baseline, args.decision, args.overlay, args.sections, args.output)


if __name__ == "__main__":
    main()
