"""Validate the canonical Worked seals and reconcile the frozen Wave 5B gap rows."""

import argparse
import csv
import json
import re
import subprocess
from collections import Counter, defaultdict
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

import survey_chapter_assets as survey

from assetkit.sweep_loads import SweepLoadBudgets

from .schema import mesh_bytes, part_registry, player_record, visit_data, visit_parts

PACKAGE = Path(__file__).resolve().parent
DECISION = survey.CAMPAIGN / "wave-5b/closeout.json"
COMBINED_DECISION = survey.CAMPAIGN / "wave-5-closeout.json"
COMBINED_WAVE = "5C-5E"
SCOPE = PACKAGE / "inventory_scope.json"
EXPECTED_CHAPTERS = 86
EXPECTED_REGISTERED = 78
EXPECTED_ROWS = 2023
EXPECTED_EXCEPTION_USES = 32
DISPOSITION_FIELDS = (
    "baseline_occurrences",
    "disposition",
    "registered_part_ids",
    "registered_export_refs",
    "registered_mesh_sha256",
    "reason",
    "evidence",
)
KEY_FIELDS = ("unit", "chapter", "role", "part")


def checked_json(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Stale or mismatched SHA-256: {path}")
    return json.loads(raw, object_pairs_hook=survey.unique_keys)


def receipt_inputs(decision, path):
    receipt = checked_json(path / "overlay-receipt.json", decision["overlayReceiptSha256"])
    routes = checked_json(path / "routes.json", decision["overlayRoutesSha256"])
    verification = checked_json(path / "verification/verification.json", decision["overlayVerificationSha256"])
    if (receipt["baselineManifestSha256"], receipt["routesSha256"], receipt["workedReceiptSha256"]) != (
        decision["baselineManifestSha256"], decision["overlayRoutesSha256"], decision["baselineWorkedReceiptSha256"],
    ):
        raise ValueError("Accepted overlay does not match the closeout decision")
    controls = decision.get("verificationControls", {"controls": 324, "heldControls": 8})
    if (verification["status"] != "passed" or verification["overlayReceiptSha256"] != decision["overlayReceiptSha256"]
            or any(verification[key] != value for key, value in controls.items())):
        raise ValueError("Accepted overlay verification does not cover the saved and control dispositions")
    return receipt, routes


def declaration_files():
    return {path.parent.name: path for path in (PACKAGE / "visits").glob("*/visit.json")}


def declared_visit(declaration, digest):
    record = declaration["record"]
    visit = record["id"]
    approved = declaration["approvedExceptions"]
    result = {
        "id": visit, "title": record["title"], "manifestSha256": digest,
        "route": f"{survey.PLAYER_PREFIX}worked/tours/{record['family']}/{visit}.html",
        "chapters": [{
            "id": chapter["id"], "title": chapter["title"],
            "mode": chapter["acquisition"], "frame": chapter["evidenceFrame"],
            "exceptions": [
                {field: approved[id_][field] for field in ("part", "category", "decision")}
                for id_ in chapter["exceptions"]
            ],
        } for chapter in record["workedSlicer"]["chapters"]],
    }
    if holds := declaration.get("heldChapters"):
        result["heldChapters"] = holds
    return result


def checked_catalog_scope(catalog, registry, decision, *, overlay_receipt=None, compacted=None):
    from .canonical import registered_acquisitions, wave_5b_declarations

    accepted = {row["id"]: row["manifestSha256"] for row in overlay_receipt["visits"]} if overlay_receipt else {}
    pinned = decision["visitManifestSha256"]
    if accepted and pinned != accepted:
        raise ValueError("Closeout visit pins differ from the accepted overlay receipt")
    paths = declaration_files()
    survey.check_membership("Accepted Worked declarations", pinned, paths)
    sources = wave_5b_declarations(survey.ROOT, pinned, compacted=compacted)
    parts = list(visit_parts(sources.values()))
    if any(not isinstance(part["ref"], dict) or "record" not in part["ref"] for part in parts):
        registry = part_registry(survey.ROOT, parts)
    visits = []
    checked = {}
    for id_, declaration in sorted(sources.items()):
        if (declaration["baselineManifest"], declaration["workedReceiptSha256"]) != (
            decision["baselineManifestSha256"], decision["baselineWorkedReceiptSha256"],
        ):
            raise ValueError(f"Accepted Worked declaration changed: {id_}")
        record, exports = visit_data(declaration, registry)
        if record["id"] != id_:
            raise ValueError(f"Worked visit owner differs from its directory: {id_}")
        visits.append(declared_visit(declaration, pinned[id_]))
        checked[id_] = declaration, record, exports

    if overlay_receipt and visits != overlay_receipt["visits"]:
        raise ValueError("Checked-in declarations differ from the accepted overlay chapter scopes")
    scope = catalog["registeredAcquisitions"]
    retired = scope["retiredDrawers"]
    if [(r["visit"], r["chapter"]) for r in retired] != [
        (r["visit"], r["chapter"]) for r in decision["retiredDrawers"]
    ]:
        raise ValueError("Canonical drawer scopes differ from the closeout decision")
    visit_routes = {v["id"]: v["route"] for v in visits}
    for row in retired:
        if row["route"] != visit_routes[row["visit"]] or any(
            not survey.HEX64.fullmatch(row[k]) for k in ("beforeSha256", "afterSha256")
        ):
            raise ValueError(f"Invalid retired drawer route identity: {row}")
    expected = registered_acquisitions(survey.ROOT, decision, {"visits": visits}, retired, compacted=compacted)
    if scope != expected:
        raise ValueError("Canonical Worked catalog differs from the exact approved visits and dispositions")
    if (sum(len(v["chapters"]) for v in visits) != EXPECTED_REGISTERED
            or sum(len(v.get("heldChapters", {})) + len(v["chapters"]) for v in visits) != EXPECTED_CHAPTERS
            or sum(len(c["exceptions"]) for v in scope["visits"] for c in v["chapters"]) != EXPECTED_EXCEPTION_USES):
        raise ValueError("Canonical Worked chapter or approved exception-use count differs")
    return checked


def predecessor_metadata(catalog, decision):
    """Recover the metadata of the Wave 5B seal from the additive catalog."""
    scope = catalog["registeredAcquisitions"]
    promoted = decision["visits"]
    visits = [
        dict(visit, route=Path(visit["route"]).with_name(f"{visit['id']}.html").as_posix())
        if visit["id"] in promoted else visit
        for visit in catalog["visits"]
    ]
    legacy_scope = {key: value for key, value in scope.items() if key not in {"waves", "visits"}}
    legacy_scope["visits"] = [visit for visit in scope["visits"] if visit["id"] not in promoted]
    legacy = dict(visits=visits, chapterMeshBindings=catalog["chapterMeshBindings"],
                  registeredAcquisitions=legacy_scope)
    if survey.fingerprint(legacy) != decision["baselineWorkedMetadataSha256"]:
        raise ValueError("The retained Wave 5B catalog metadata changed")
    return legacy


def combined_receipt(decision):
    """Project the independently approved overlay metadata from the tracked inputs."""
    from .compact import load_visit as load_compact

    sources = decision["visits"]
    order = decision["visitOrder"]
    if len(order) != len(sources) or set(order) != sources.keys():
        raise ValueError("Combined decision must order each approved visit exactly once")
    visits = []
    for name in order:
        source = sources[name]
        declaration, digest = load_compact(survey.repo_file(survey.ROOT, source["declaration"]))
        visit = declared_visit(declaration, digest)
        route = source["route"]
        directory, _, filename = visit["route"].rpartition("/")
        tag, separator, suffix = route.removeprefix(directory + "/").partition(filename)
        if not separator or suffix or tag not in {"wave5c-", "wave5d-", "wave5e-"}:
            raise ValueError(f"Combined Worked visit has an invalid registered route: {route}")
        holds = declaration.get("heldChapters", {})
        approved = source["originalPlayback"]
        if holds != {key: {field: value for field, value in row.items() if field != "route"}
                     for key, row in approved.items()}:
            raise ValueError(f"Combined ordinary-playback decision differs from its declaration: {name}")
        for chapter, row in approved.items():
            if not re.fullmatch(re.escape(f"{visit['route']}?chapter={chapter}&frame=") + r"[0-9]+", row["route"]):
                raise ValueError(f"Invalid combined ordinary-playback route: {name}/{chapter}")
        visits.append(dict(visit, route=route, routeNamespace=tag, heldChapters=approved,
                           proposedExceptions=declaration.get("proposedExceptions", [])))
    return {"visits": visits, **{key: scope["receipt"] for key, scope in decision["standalone"].items()}}


def checked_combined_scope(catalog, registry, legacy_decision, decision, *, overlay_receipt=None):
    from .canonical import wave_catalog, wave_visits

    if decision["schemaVersion"] != 2 or decision["wave"] != COMBINED_WAVE or decision["authority"] != "reseal":
        raise ValueError("Combined canonical Worked catalog requires the Wave 5C–5E reseal decision")
    legacy = predecessor_metadata(catalog, decision)
    checked_catalog_scope(legacy, registry, legacy_decision,
                          compacted=decision.get("compactedPredecessorVisitSha256"))
    projected = combined_receipt(decision)
    if overlay_receipt is not None and any(overlay_receipt[key] != rows for key, rows in projected.items()):
        raise ValueError("Combined closeout decisions differ from the accepted cumulative overlay")
    expected = wave_catalog(legacy, decision, projected, wave_visits(survey.ROOT, decision, projected))
    if any(catalog[key] != expected[key] for key in ("visits", "chapterMeshBindings", "registeredAcquisitions")):
        raise ValueError("Combined Worked catalog differs from the exact approved visits and dispositions")
    scope = catalog["registeredAcquisitions"]
    visits = scope["visits"]
    if (len(visits), sum(len(visit["chapters"]) for visit in visits),
            sum(len(visit.get("heldChapters", {})) for visit in visits)) != (32, 388, 22):
        raise ValueError("Expected 32 combined visits, 388 registered chapters and 22 ordinary-playback holds")
    standalone = scope["waves"][COMBINED_WAVE]["standalone"]
    if (len(standalone["duplex"]["receipt"]["stations"]), len(standalone["cardiac"]["receipt"]["views"])) != (18, 17):
        raise ValueError("Expected 18 standalone duplex stations and 17 standalone cardiac views")
    return scope


def check_routes(old, new, retired):
    before = {url: (row["sha256"], row["bytes"]) for url, row in old.items()}
    after = {url: (row["sha256"], row["bytes"]) for url, row in new.items()}
    survey.check_membership("Canonical player routes", before, after)
    changes = {url for url in before if before[url] != after[url]}
    retirements = defaultdict(list)
    for row in retired:
        retirements[row["route"]].append(row)
    survey.check_membership("Reviewed drawer route changes", retirements, changes)
    for url, trail in retirements.items():
        expected = before[url][0]
        for row in trail:
            if row["beforeSha256"] != expected or row["afterSha256"] == expected:
                raise ValueError(f"Retired drawer route transition differs: {url}/{row['chapter']}")
            expected = row["afterSha256"]
        if expected != after[url][0]:
            raise ValueError(f"Retired drawer route differs from approved bytes: {url}")
    return len(before)


def check_removed_drawers(player, overlay, original_routes, retired, decisions):
    staged = {}
    for row, decision in zip(retired, decisions, strict=True):
        path = survey.source_path(row["route"].removeprefix(survey.PLAYER_PREFIX))
        if path not in staged:
            raw = (overlay / "ultrasound-player" / path).read_bytes()
            staged[path] = survey.verify_bytes(raw, {"path": path, **original_routes[row["route"]]}).decode()
        before = staged[path]
        panel, = re.findall(
            r'<section class="chapter" id="' + re.escape(row["chapter"]) + r'"[^>]*>.*?</section>', before, re.DOTALL,
        )
        drawers = re.findall(r'<details class="ct-exemplar(?: pathology-exemplar)?">.*?</details>', panel, re.DOTALL)
        drawer, = [item for item in drawers if sha256(item.encode()).hexdigest() == decision["drawerSha256"]]
        staged[path] = before.replace(panel, panel.replace(drawer, "", 1), 1)
        if sha256(staged[path].encode()).hexdigest() != row["afterSha256"]:
            raise ValueError(f"Canonical content changed beyond the approved drawer: {row['chapter']}")
    for path, html in staged.items():
        if player.read(path) != html.encode():
            raise ValueError(f"Packed drawer retirement content differs: {path}")


def registered_scene(player, declaration, record, exports):
    visit, family = record["id"], record["family"]
    owner = declaration["owner"]
    config = record["workedSlicer"]
    acquisition = player.read(f"worked/tours/{family}/{visit}-sweep.html").decode()
    match = re.search(r'<script[^>]*id="record"[^>]*>([\s\S]*?)</script>', acquisition)
    if match is None or json.loads(match[1], object_pairs_hook=survey.unique_keys) != player_record(record):
        raise ValueError(f"Packed Worked acquisition record differs: {visit}")
    adapter = f"slicer-{visit}.js"
    if f'data-slicer-adapter="../cases/{owner}/{adapter}"' not in acquisition:
        raise ValueError(f"Packed Worked acquisition adapter is absent: {visit}")
    if player.read(f"worked/cases/{owner}/{adapter}") != (
        PACKAGE / "visits" / visit / "acquisition.js"
    ).read_bytes():
        raise ValueError(f"Packed Worked acquisition adapter differs: {visit}")

    media_root = f"worked/cases/{owner}/" + config["mediaRoot"]
    parts = {part["id"]: part for part in config["parts"]}
    for part in parts.values():
        if player.read(media_root + part["file"]) != mesh_bytes(survey.ROOT, part, exports[part["id"]]):
            raise ValueError(f"Packed Worked mesh differs from the hydrated AssetKit export: {visit}/{part['id']}")
    chapters = {chapter["id"]: chapter for chapter in config["chapters"]}
    return {key: {part: parts[part] for part in chapter.get("parts", parts)} for key, chapter in chapters.items()}


def rules_for(scope, target_keys):
    applicable = set(target_keys)
    overrides = {}
    for row in scope["overrides"]:
        for visit in row["visits"]:
            for chapter in row["chapters"]:
                key = (visit, chapter, "primary-3d", row["part"])
                if key in overrides or key not in applicable:
                    raise ValueError(f"Duplicate or unknown Worked scope override: {key}")
                overrides[key] = row
    return overrides


def resolve_row(row, active, held, scope, override):
    visit, chapter, role, part = (row[key] for key in KEY_FIELDS)
    family = visit.split("-")[0]
    policy = scope["families"][family]
    binding = policy["bindings"].get(part)
    unbound = policy["unbound"].get(part)
    if not binding and not unbound:
        raise ValueError(f"Unclassified historical Worked role and part: {visit}/{chapter}/{role}/{part}")
    outcome = dict(
        zip(KEY_FIELDS, (visit, chapter, role, part), strict=True),
        baseline_occurrences=row["occurrences"], registered_part_ids="",
        registered_export_refs="", registered_mesh_sha256="", evidence=policy["evidence"],
    )
    if held is not None:
        return outcome | {"disposition": "original-playback-hold", "reason": held["reason"], "evidence": held["evidence"]}
    if override and "retained" in override:
        return outcome | {"disposition": "task-hold" if override["hold"] else "retained-legacy-gap",
                          "reason": override["retained"]}
    if override:
        binding = override["binding"]
    if binding:
        matched = [active[id_] for id_ in binding["parts"] if id_ in active]
        if matched:
            return outcome | {
                "disposition": "registered-orientation-only" if binding.get("orientationOnly") else "registered-primary",
                "registered_part_ids": "|".join(item["id"] for item in matched),
                "registered_export_refs": "|".join(survey.ref_key(item["ref"]) for item in matched),
                "registered_mesh_sha256": "|".join(item["sha256"] for item in matched),
                "reason": binding["reason"],
            }
        if override:
            raise ValueError(f"Scoped primary binding is absent: {visit}/{chapter}/{part}")
    if part in scope["heldNames"].get(family, []):
        return outcome | {"disposition": "task-hold", "reason": unbound}
    return outcome | {
        "disposition": "retained-legacy-gap",
        "reason": unbound or "The replacement chapter uses a narrower pose scene. This legacy scene part has no active primary binding.",
    }


def reconcile(baseline, checked, scenes, scope):
    targets = {
        tuple(row[key] for key in KEY_FIELDS): row
        for row in baseline.values()
        if row["surface"] == "worked" and row["target_wave"] == "5B"
        and row["assetkit_relation"] == "unmigrated-gap"
    }
    expected = {(visit, chapter) for visit, active in scenes.items()
                for chapter in active.keys() | checked[visit][0].get("heldChapters", {}).keys()}
    actual = {(visit, chapter) for visit, chapter, _, _ in targets}
    if len(targets) != EXPECTED_ROWS or len(actual) != EXPECTED_CHAPTERS:
        raise ValueError(f"Unexpected historical Worked gap inventory: {len(targets)} rows, {len(actual)} chapters")
    survey.check_membership("Historical Worked chapters", expected, actual)
    overrides = rules_for(scope, targets)
    result = []
    for key, row in sorted(targets.items()):
        visit, chapter, role, _ = key
        if role != "primary-3d":
            raise ValueError(f"Unrecognized historical Worked gap role: {key}")
        result.append(resolve_row(
            row, scenes[visit].get(chapter, {}), checked[visit][0].get("heldChapters", {}).get(chapter),
            scope, overrides.get(key),
        ))
    return result


def gate(release, digest, baseline_path, baseline_worked, approved_overlay, output, *, worked_package=None):
    manifest = release / "manifest.json"
    player = survey.PackedPlayer(release, manifest, digest)
    decision = survey.read_json(DECISION)
    accepted, before_routes = receipt_inputs(decision, approved_overlay)
    lock = survey.read_json(survey.CAMPAIGN / "wave-5-metadata.json")
    budgets = SweepLoadBudgets.read(survey.ROOT, required=True)
    registry, worked, _, metadata = survey.metadata_gate(
        lock, None, hydrated=True, load_budgets=budgets, canonical_worked=True,
        worked_package=worked_package,
    )
    old_worked = checked_json(baseline_worked / "catalog.json", decision["baselineWorkedCatalogSha256"])
    old_receipt = checked_json(baseline_worked / "receipt.json", decision["baselineWorkedReceiptSha256"])
    if any(old_worked[key] != worked[key] for key in ("visits", "chapterMeshBindings")):
        raise ValueError("Canonical Worked legacy visit or companion mesh bindings changed")
    old_inputs = old_receipt["inputs"].copy()
    old_inputs.pop(f"{survey.STUDY_PATH}/gallery-discovery/receipt.json")
    if sha256(json.dumps(old_inputs, sort_keys=True).encode()).hexdigest() != lock["workedInputsSha256"]:
        raise ValueError("Retained Worked source inventory differs from the historical Wave 5A freeze")
    verified_files = survey.check_release_files(
        player, manifest, digest, worked, lock["standaloneReleaseFilesSha256"], load_budgets=budgets,
    )
    if any(metadata[field] for field in ("structuralGaps", "pendingExceptions", "pinnedUsesNeedingTaskReview")):
        raise ValueError("A previously closed Wave 5A standalone slot drifted")
    after_routes = {url: claim for url, claim in player.release["routes"].items()
                    if url.startswith(survey.PLAYER_PREFIX) and not claim.get("localOnly")}
    retired = worked["registeredAcquisitions"]["retiredDrawers"]
    route_count = check_routes(before_routes, after_routes, retired)
    check_removed_drawers(player, approved_overlay, before_routes, retired, decision["retiredDrawers"])
    checked = checked_catalog_scope(worked, registry, decision, overlay_receipt=accepted)
    scenes = {visit: registered_scene(player, *row) for visit, row in checked.items()}
    baseline = survey.retained_inventory(baseline_path)
    rows = reconcile(baseline, checked, scenes, survey.read_json(SCOPE))
    ledger = StringIO(newline="")
    writer = csv.DictWriter(ledger, fieldnames=KEY_FIELDS + DISPOSITION_FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    raw = ledger.getvalue().encode()
    by_visit = defaultdict(Counter)
    for row in rows:
        by_visit[row["unit"]][row["disposition"]] += 1
    catalog = worked["registeredAcquisitions"]
    report = {
        "schemaVersion": 1,
        "galleryManifestSha256": digest,
        "baselineManifestSha256": decision["baselineManifestSha256"],
        "baselineInventorySha256": sha256(baseline_path.read_bytes()).hexdigest(),
        "baselineInventoryRows": len(baseline),
        "baselineWorkedGapRows": len(rows),
        "byDisposition": Counter(row["disposition"] for row in rows),
        "byVisit": dict(by_visit),
        "verifiedPlayerFiles": verified_files,
        "verifiedPlayerRoutes": route_count,
        "verifiedRegisteredMeshUses": sum(len(parts) for visit in scenes.values() for parts in visit.values()),
        "standaloneSlotsClosed": metadata["pinned"] + len(metadata["approvedExceptions"]),
        "registeredChapters": EXPECTED_REGISTERED,
        "heldChapters": EXPECTED_CHAPTERS - EXPECTED_REGISTERED,
        "approvedExceptionUses": EXPECTED_EXCEPTION_USES,
        "taskLimits": decision["taskLimits"],
        "retiredDrawers": catalog["retiredDrawers"],
        "scopeSha256": sha256(SCOPE.read_bytes()).hexdigest(),
        "reconciliationSha256": sha256(raw).hexdigest(),
        "reconciliationBytes": len(raw),
    }
    output.mkdir(parents=True, exist_ok=False)
    (output / "worked-gap-reconciliation.csv").write_bytes(raw)
    (output / "receipt.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))


def checked_combined_routes(player, overlay, routes, edits):
    from .canonical import edit_wave_pages
    from .overlay import file_route

    with TemporaryDirectory(prefix="worked-closeout-edits-") as temporary:
        scratch = Path(temporary)
        for edit in edits:
            relative = file_route(edit["route"])
            source = survey.repo_file(overlay / "ultrasound-player", relative)
            raw = survey.verify_bytes(source.read_bytes(), {"path": relative, **routes[edit["route"]]})
            target = scratch / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        transitions = edit_wave_pages(scratch, routes, edits)
    actual = {url: claim for url, claim in player.release["routes"].items()
              if url.startswith(survey.PLAYER_PREFIX) and not claim.get("localOnly")}
    survey.check_membership("Combined canonical player routes", routes, actual)
    for url, expected in routes.items():
        if any(expected[key] != actual[url][key] for key in ("sha256", "bytes")):
            raise ValueError(f"Combined canonical route differs from the approved overlay and edits: {url}")
    return transitions


def combined_gate(release, digest, baseline_path, baseline_worked, approved_overlay, output, *, worked_package):
    manifest = release / "manifest.json"
    player = survey.PackedPlayer(release, manifest, digest)
    decision = survey.read_json(COMBINED_DECISION)
    accepted, routes = receipt_inputs(decision, approved_overlay)
    lock = survey.read_json(survey.CAMPAIGN / "wave-5-metadata.json")
    budgets = SweepLoadBudgets.read(survey.ROOT, required=True)
    registry, worked, _, metadata = survey.metadata_gate(
        lock, None, hydrated=True, load_budgets=budgets, canonical_worked=True, worked_package=worked_package,
    )
    legacy = checked_json(baseline_worked / "catalog.json", decision["baselineWorkedCatalogSha256"])
    checked_json(baseline_worked / "receipt.json", decision["baselineWorkedReceiptSha256"])
    if any(legacy[key] != value for key, value in predecessor_metadata(worked, decision).items()):
        raise ValueError("Combined catalog differs from the retained Wave 5B seal")
    scope = checked_combined_scope(worked, registry, survey.read_json(DECISION), decision, overlay_receipt=accepted)
    files = survey.check_release_files(
        player, manifest, digest, worked, lock["standaloneReleaseFilesSha256"], load_budgets=budgets,
    )
    if any(metadata[field] for field in ("structuralGaps", "pendingExceptions", "pinnedUsesNeedingTaskReview")):
        raise ValueError("A previously closed Wave 5A standalone slot drifted")
    transitions = checked_combined_routes(player, approved_overlay, routes, decision["pageEdits"])
    baseline = survey.retained_inventory(baseline_path)
    visits = scope["visits"]
    standalone = scope["waves"][COMBINED_WAVE]["standalone"]
    report = {
        "schemaVersion": 2,
        "wave": COMBINED_WAVE,
        "galleryManifestSha256": digest,
        "baselineManifestSha256": decision["baselineManifestSha256"],
        "baselineInventorySha256": sha256(baseline_path.read_bytes()).hexdigest(),
        "baselineInventoryRows": len(baseline),
        "verifiedPlayerFiles": files,
        "verifiedPlayerRoutes": len(routes),
        "registeredVisits": len(visits),
        "registeredChapters": sum(len(visit["chapters"]) for visit in visits),
        "heldChapters": sum(len(visit.get("heldChapters", {})) for visit in visits),
        "approvedExceptionUses": sum(len(chapter["exceptions"]) for visit in visits for chapter in visit["chapters"]),
        "standaloneDuplexStations": len(standalone["duplex"]["receipt"]["stations"]),
        "standaloneCardiacViews": len(standalone["cardiac"]["receipt"]["views"]),
        "pageEdits": transitions,
    }
    output.mkdir(parents=True, exist_ok=False)
    (output / "receipt.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))


def cli(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--baseline-worked", required=True, type=Path)
    parser.add_argument("--approved-overlay", required=True, type=Path)
    parser.add_argument("--worked-package", type=Path, help="Verify a selected canonical Worked package")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        package = args.worked_package or survey.STUDY / "gallery-worked"
        decision = survey.read_json(package / "receipt.json").get("closeoutDecision")
        validate = combined_gate if decision == COMBINED_DECISION.relative_to(survey.ROOT).as_posix() else gate
        validate(args.release.resolve(), args.manifest_sha256, args.baseline, args.baseline_worked,
                 args.approved_overlay, args.output, worked_package=package)
    except (ValueError, KeyError, OSError, TypeError, csv.Error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Canonical Worked gate failed: {exc}\n")
