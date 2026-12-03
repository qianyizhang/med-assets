"""Reconcile historical Wave 5D and 5E gap rows against a pinned combined replay."""

import argparse
import csv
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

import survey_chapter_assets as survey
from med_assets.artifacts import repo_file, verify_payload
from med_assets.ultrasound import load_catalog
from ultrasound_discovery import identity

from .canonical import digest, read_pinned
from .compact import load_visit
from .historical_scope import ECHO_3D, pregnancy_parts, standalone_parts
from .overlay import PREFIX, REPO, encoded, file_route
from assetkit.registry import AssetRegistry, RecordExportRef

from .schema import mesh_bytes, part_registry, player_record, visit_data, visit_parts

WAVE_SURFACES = {"5D": {"worked": 2160}, "5E": {"worked": 851, "cardiac": 629}}
WORKED_SCOPE = {"5D": (12, 195, 2), "5E": (3, 27, 10)}
WAVE_5C_RECEIPT = "775f7e36f735e8ebcc50f9011faeda1bb5b60882af06a1fb071316f89b7a67eb"
ACOUSTIC_HOLDS = {
    "a4c/lateral",
    "psax-av/rvot",
    "rv-outflow/pulmonary",
}
KEY_FIELDS = ("surface", "family", "unit", "chapter", "role", "part")
FIELDS = (
    *KEY_FIELDS,
    "baseline_occurrences",
    "disposition",
    "part_ids",
    "export_refs",
    "sha256",
    "mesh_routes",
    "reason",
    "evidence",
)


@dataclass(frozen=True)
class WorkedScene:
    wave: str
    visit: dict
    chapters: dict
    holds: dict
    parts: dict


def route_bytes(player, routes, route):
    if not route.startswith(PREFIX):
        raise ValueError(f"Expected a local ultrasound route: {route}")
    path = repo_file(player, file_route(route))
    claim = routes[route]
    raw = path.read_bytes()
    if (digest(raw), len(raw)) != (claim["sha256"], claim["bytes"]):
        raise ValueError(f"Replay payload differs from the indexed route: {route}")
    return raw


def profile_sources(repo, decision):
    declarations = {}
    for visit, source in decision["visits"].items():
        relative = Path(source["declaration"])
        wave = Path(source["route"]).name.split("-", 1)[0].removeprefix("wave").upper()
        if wave in WORKED_SCOPE:
            decl, pin = load_visit(repo_file(repo, relative.as_posix()))
            if decl["record"]["id"] != visit or pin != source["sha256"]:
                raise ValueError(f"Historical visit differs from the approved declaration: {visit}")
            declarations[visit] = (wave, decl)
    return declarations


def check_embedded_record(player, routes, visit, record):
    route = visit["route"].removesuffix(".html") + "-sweep.html"
    raw = route_bytes(player, routes, route)
    match = re.search(rb'<script[^>]*id="record"[^>]*>([\s\S]*?)</script>', raw)
    if match is None:
        raise ValueError(f"Missing saved acquisition record: {route}")
    if visit["id"] == "echo-normal":
        for part in record["workedSlicer"]["parts"]:
            if part["id"] in {"bones", "cartilage"}:
                part["label"] = part["id"].capitalize()
    if json.loads(match[1], object_pairs_hook=survey.unique_keys) != player_record(record):
        raise ValueError(f"Embedded acquisition differs from the governed declaration: {route}")


def checked_worked(repo, decision, catalog, player, routes):
    sources = profile_sources(repo, decision)
    promoted = catalog["registeredAcquisitions"]["visits"]
    visits = survey.index_rows(promoted, lambda row: row["id"], "canonical Worked visit")
    scenes, verified_routes = {}, set()
    registry = part_registry(repo, visit_parts(declaration for _, declaration in sources.values()))
    for name, (wave, declaration) in sources.items():
        visit = visits[name]
        if visit["manifestSha256"] != decision["visits"][name]["sha256"]:
            raise ValueError(f"Canonical declaration pin differs: {name}")
        config = declaration["record"]["workedSlicer"]
        record, exports = visit_data(declaration, registry)
        check_embedded_record(player, routes, visit, record)
        route_bytes(player, routes, visit["route"])
        prefix = f"{PREFIX}worked/cases/{declaration['owner']}/{config['mediaRoot']}"
        parts = {}
        for part in config["parts"]:
            id_ = part["id"]
            route = prefix + part["file"]
            if route_bytes(player, routes, route) != mesh_bytes(repo, part, exports[id_]):
                raise ValueError(
                    f"Replay Worked mesh differs from its governed export: {name}/{id_}"
                )
            parts[id_] = dict(part, route=route)
            verified_routes.add(route)
        chapters = survey.index_rows(
            config["chapters"], lambda row: row["id"], "declared Worked chapter"
        )
        if {row["id"]: (row["frame"], row["mode"]) for row in visit["chapters"]} != {
            id_: (chapter["evidenceFrame"], chapter["acquisition"])
            for id_, chapter in chapters.items()
        }:
            raise ValueError(f"Canonical saved acquisition scopes differ: {name}")
        holds = visit["heldChapters"]
        declared_holds = {
            key: {field: value for field, value in hold.items() if field != "route"}
            for key, hold in holds.items()
        }
        if (
            holds != decision["visits"][name]["originalPlayback"]
            or declared_holds != declaration.get("heldChapters", {})
            or holds.keys() & chapters.keys()
        ):
            raise ValueError(f"Canonical saved chapter holds differ: {name}")
        for id_, hold in holds.items():
            link = urlsplit(hold["route"])
            query = parse_qs(link.query)
            frame = hold.get("frame", hold.get("evidenceFrame"))
            frames = query.get("frame", [])
            if (
                query.get("chapter") != [id_]
                or len(frames) != 1
                or not frames[0].isdecimal()
                or frame is not None
                and frames[0] != str(frame)
            ):
                raise ValueError(f"Ordinary chapter hold lost its exact saved frame: {name}/{id_}")
            route_bytes(player, routes, link.path)
        scenes[name] = WorkedScene(wave, visit, chapters, holds, parts)
    for wave, expected in WORKED_SCOPE.items():
        selected = [scene for scene in scenes.values() if scene.wave == wave]
        actual = (
            len(selected),
            sum(len(scene.chapters) for scene in selected),
            sum(len(scene.holds) for scene in selected),
        )
        if actual != expected:
            raise ValueError(f"Canonical {wave} historical chapter scope differs: {actual}")
    return scenes, len(verified_routes)


def cardiac_limits(browser):
    measurements = browser["measurements"]
    biplane = measurements["biplaneAcquisition"]
    if (biplane["status"], biplane["reason"]) != ("unavailable", "cage-obstructed"):
        raise ValueError("Standalone acquired biplane hold changed")
    label, *_, ef = measurements["volume"].splitlines()
    if (label, ef) != ("Geometric practice", "EF 58%"):
        raise ValueError("Standalone biplane practice label changed")
    signals = measurements["dependentSignals"]
    blocked = {name for name, signal in signals.items() if signal["status"] == "unavailable"}
    if blocked != ACOUSTIC_HOLDS or any(
        signals[name]["reason"] != "cage-obstructed" or signals[name]["ink"]["waveformPixels"]
        for name in blocked
    ):
        raise ValueError("Standalone obstructed trace holds changed")
    return {
        "biplane": {
            "acquired": biplane["status"],
            "reason": biplane["reason"],
            "geometricPracticeEF": "58%",
        },
        "obstructedSignals": sorted(blocked),
    }


def checked_cardiac(repo, player, routes, scope, proof, browser_path):
    root = scope["route"]
    if (proof["status"], proof["route"], set(proof["views"])) != (
        "passed",
        root,
        set(scope["views"]),
    ):
        raise ValueError("Accepted standalone cardiac proof does not match the approved views")
    browser = read_pinned(browser_path, proof["functionalSha256"])
    windows = browser["windows"]
    if (browser["entry"], browser["routesSha256"], browser["dispatchSha256"], set(windows)) != (
        root,
        proof["routesSha256"],
        scope["dispatchSha256"],
        set(scope["views"]),
    ):
        raise ValueError("Standalone cardiac window evidence differs from the accepted proof")
    for route, sha in browser["served"].items():
        if route.startswith(root) and routes[route]["sha256"] != sha:
            raise ValueError(
                f"Standalone cardiac replay differs from its browser evidence: {route}"
            )
    path = "registered/geometry-bindings.json"
    raw = route_bytes(player, routes, root + path)
    if digest(raw) != scope["governedMeshesSha256"]:
        raise ValueError("Standalone cardiac binding table differs from the approved geometry")
    table = json.loads(raw, object_pairs_hook=survey.unique_keys)
    claims = {**table["parts"], **table["chest"]}
    registry = AssetRegistry.load_records(
        repo, sorted({p["ref"]["record"] for p in claims.values()})
    )
    parts = {}
    for id_, claim in claims.items():
        route = root + ("" if id_ in table["chest"] else "registered/") + claim["file"]
        _, _, export = registry.require_record_export(RecordExportRef.model_validate(claim["ref"]))
        if not export.path or (export.sha256, export.bytes) != (claim["sha256"], claim["bytes"]):
            raise ValueError(
                f"Standalone cardiac mesh is not bound to an exact governed export: {id_}"
            )
        if route_bytes(player, routes, route) != mesh_bytes(repo, claim, export.path):
            raise ValueError(f"Standalone cardiac mesh differs from its governed export: {id_}")
        parts[id_] = dict(claim, id=id_, route=route)
    route_bytes(player, routes, root)
    return windows, parts, cardiac_limits(browser)


def disposition(row, status, parts, reason, evidence):
    return {key: row[key] for key in KEY_FIELDS} | {
        "baseline_occurrences": row["occurrences"],
        "disposition": status,
        "part_ids": "|".join(part["id"] for part in parts),
        "export_refs": "|".join(survey.ref_key(part["ref"]) for part in parts),
        "sha256": "|".join(part["sha256"] for part in parts),
        "mesh_routes": "|".join(part["route"] for part in parts),
        "reason": reason,
        "evidence": evidence,
    }


def worked_row(row, scene):
    visit = scene.visit
    chapter_id, label, role = row["chapter"], row["part"], row["role"]
    if role not in ({"primary-3d", "section-input"} if scene.wave == "5D" else {"primary-3d"}):
        raise ValueError(f"Unexpected historical Worked role: {visit['id']}/{chapter_id}/{role}")
    if chapter_id in scene.holds:
        hold = scene.holds[chapter_id]
        return disposition(
            row, "ordinary-playback-hold", (), hold["reason"], hold["route"] + "#exam"
        )
    chapter = scene.chapters[chapter_id]
    section = role == "section-input"
    active = chapter.get("parts", scene.parts)
    if not section:
        active = chapter.get("displayParts", active)
    ids = (
        pregnancy_parts(label, role, visit["id"], chapter_id)
        if scene.wave == "5D"
        else (ECHO_3D[label],)
    )
    matched = [scene.parts[id_] for id_ in ids if id_ in active]
    target = set(chapter["requiredParts"]) & {
        part["id"] for part in matched if not part["displayOnly"]
    }
    evidence = f"{visit['route']}?chapter={chapter_id}&frame={chapter['evidenceFrame']}#exam"
    if not matched:
        return disposition(
            row,
            "retained-legacy-gap",
            (),
            "No mapped part serves this saved acquisition.",
            evidence,
        )
    if target and chapter.get("acousticWindow"):
        return disposition(
            row,
            "registered-limited-window",
            matched,
            "The mapped parts supply the modeled limited window and carry no unobstructed finding.",
            evidence,
        )
    if target:
        status = "registered-section-input" if section else "registered-primary"
        return disposition(
            row,
            status,
            matched,
            "The saved acquisition requires named geometry from the mapped parts.",
            evidence,
        )
    return disposition(
        row,
        "registered-context",
        matched,
        "The mapped parts supply registered scene context without a required target claim.",
        evidence,
    )


def cardiac_row(row, root, windows, parts):
    view = row["unit"]
    if row["role"] != "primary-3d":
        raise ValueError(f"Unexpected historical cardiac role: {view}/{row['role']}")
    group, ids = standalone_parts(row["part"])
    if len(ids) != int(row["occurrences"]):
        raise ValueError(f"Standalone cardiac occurrence count changed: {view}/{row['part']}")
    matched = [parts[id_] for id_ in ids]
    evidence = root + "?view=" + view
    if group and group in windows[view]["observed"]:
        return disposition(
            row,
            "registered-section-input",
            matched,
            "The named anatomy has a positive saved-window section witness. These ports bind its scene geometry.",
            evidence,
        )
    return disposition(
        row,
        "registered-context",
        matched,
        "The registered shared heart or chest scene provides context for this window.",
        evidence,
    )


def reused_5c(directory, baseline):
    receipt = read_pinned(directory / "receipt.json", WAVE_5C_RECEIPT)
    verify_payload(
        directory / "gap-reconciliation.csv",
        dict(
            path="gap-reconciliation.csv",
            **receipt["ledger"],
        ),
    )
    if receipt["baseline"] != baseline or receipt["rows"] != 2037:
        raise ValueError(
            "Accepted Wave 5C reconciliation belongs to a different historical inventory"
        )
    return {
        field: receipt[field]
        for field in ("rows", "surfaces", "dispositions", "ledger", "routesSha256")
    } | {
        "receiptSha256": WAVE_5C_RECEIPT,
    }


def write_ledger(output, name, rows):
    path = output / f"wave-{name.lower()}-gap-reconciliation.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: tuple(row[key] for key in KEY_FIELDS)))
    return identity(path)


def historical_rows(baseline, scenes, windows, cardiac_parts, cardiac_root, output):
    waves = {}
    for wave, expected in WAVE_SURFACES.items():
        target = [row for row in baseline.values() if row["target_wave"] == wave]
        rows = [row for row in target if row["assetkit_relation"] == "unmigrated-gap"]
        if Counter(row["surface"] for row in rows) != expected:
            raise ValueError(f"Historical {wave} gap denominators differ from the original survey")
        expected_chapters = {
            (name, id_)
            for name, scene in scenes.items()
            if scene.wave == wave
            for id_ in scene.chapters.keys() | scene.holds.keys()
        }
        survey.check_membership(
            f"Historical {wave} Worked chapters",
            expected_chapters,
            {(row["unit"], row["chapter"]) for row in rows if row["surface"] == "worked"},
        )
        if "cardiac" in expected:
            survey.check_membership(
                "Historical cardiac windows",
                windows,
                {row["unit"] for row in rows if row["surface"] == "cardiac"},
            )
        dispositions = [
            worked_row(row, scenes[row["unit"]])
            if row["surface"] == "worked"
            else cardiac_row(row, cardiac_root, windows, cardiac_parts)
            for row in rows
        ]
        waves[wave] = {
            "rows": len(rows),
            "surfaces": expected,
            "bySurface": {
                surface: Counter(
                    row["disposition"] for row in dispositions if row["surface"] == surface
                )
                for surface in expected
            },
            "otherHistoricalRelations": Counter(
                row["assetkit_relation"]
                for row in target
                if row["assetkit_relation"] != "unmigrated-gap"
            ),
            "ledger": write_ledger(output, wave, dispositions),
        }
    return waves


def reconcile(
    prepared,
    preparation_sha,
    baseline,
    decision_path,
    overlay,
    browser,
    wave_5c,
    output,
    *,
    repo=REPO,
):
    decision_file = repo_file(repo, decision_path)
    decision = survey.read_json(decision_file)
    proof = read_pinned(prepared / "preparation.json", preparation_sha)
    decision_sha = identity(decision_file)["sha256"]
    if (proof["wave"], proof["decisionSha256"]) != ("5C-5E", decision_sha):
        raise ValueError("Expected the exact prepared Wave 5C–5E decision")
    routes = read_pinned(prepared / "routes.json", proof["routesSha256"])
    if len(routes) != 9901:
        raise ValueError("Expected all 9,901 combined canonical route claims")
    receipt = read_pinned(prepared / "worked-package/receipt.json", proof["workedReceiptSha256"])
    catalog = load_catalog(prepared / "worked-package", receipt)
    overlay_receipt = read_pinned(
        overlay / "overlay-receipt.json", decision["overlayReceiptSha256"]
    )
    overlay_proof = read_pinned(
        overlay / "verification/verification.json", decision["overlayVerificationSha256"]
    )
    cardiac_scope = decision["standalone"]["cardiac"]["receipt"]
    if overlay_receipt["cardiac"] != cardiac_scope:
        raise ValueError("Standalone cardiac decision differs from the accepted overlay")
    cardiac_proof = read_pinned(
        overlay / "verification/cardiac-verification.json", overlay_proof["cardiac"]["reportSha256"]
    )
    baseline_rows = survey.retained_inventory(baseline)
    baseline_identity = identity(baseline)
    kept_5c = reused_5c(wave_5c, baseline_identity)
    player = prepared / "ultrasound-player"
    scenes, worked_routes = checked_worked(repo, decision, catalog, player, routes)
    windows, cardiac_parts, limits = checked_cardiac(
        repo, player, routes, cardiac_scope, cardiac_proof, browser
    )
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a fresh historical reconciliation directory.")
    report = {
        "schemaVersion": 1,
        "survey": identity(survey.CAMPAIGN / "wave-5-survey.json"),
        "baseline": baseline_identity,
        "candidate": {
            "preparationSha256": preparation_sha,
            "decisionSha256": decision_sha,
            "routesSha256": proof["routesSha256"],
            "routeCount": len(routes),
            "workedReceiptSha256": proof["workedReceiptSha256"],
            "workedCatalogSha256": receipt["catalog"]["sha256"],
        },
        "workedMeshRoutesVerified": worked_routes,
        "cardiacMeshRoutesVerified": len(cardiac_parts),
        "cardiacFunctionalSha256": cardiac_proof["functionalSha256"],
        "cardiacTaskLimits": limits,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".historical-", dir=output.parent) as directory:
        stage = Path(directory) / "result"
        stage.mkdir()
        waves = historical_rows(
            baseline_rows, scenes, windows, cardiac_parts, cardiac_scope["route"], stage
        )
        report["waves"] = {"5C": kept_5c, **waves}
        (stage / "receipt.json").write_bytes(encoded(report))
        if output.exists() or output.is_symlink():
            raise ValueError("Output appeared while reconciling historical rows.")
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path)
    parser.add_argument("preparation_sha256")
    parser.add_argument("baseline_inventory", type=Path)
    parser.add_argument("decision")
    parser.add_argument("overlay", type=Path)
    parser.add_argument("cardiac_browser", type=Path)
    parser.add_argument("wave_5c_inventory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reconcile(
        args.prepared,
        args.preparation_sha256,
        args.baseline_inventory,
        args.decision,
        args.overlay,
        args.cardiac_browser,
        args.wave_5c_inventory,
        args.output,
    )


if __name__ == "__main__":
    main()
