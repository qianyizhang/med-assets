"""Validate and project the exact authored visits and canonical Worked scope."""

import re
from copy import deepcopy
from pathlib import Path

from med_assets.artifacts import HEX64, repo_file
from med_assets.ultrasound.player import PLAYER_PREFIX, fingerprint

from .compact import load_visit
from .receipts import COMBINED_DECISION as COMBINED_DECISION
from .schema import part_registry, visit_data, visit_parts
from .study_paths import CAMPAIGN
from .visits import check_visit_membership, visit_path

CLOSEOUT = f"{CAMPAIGN}/wave-5b/closeout.json"
COMBINED_WAVE = "5C-5E"
EXPECTED_CHAPTERS = 86
EXPECTED_REGISTERED = 78
EXPECTED_EXCEPTION_USES = 32


def wave_visits(repo, decision, receipt):
    sources = decision["visits"]
    selected = {visit["id"]: visit for visit in receipt["visits"]}
    if len(selected) != len(receipt["visits"]) or selected.keys() != sources.keys():
        raise ValueError("Wave decision must cover the exact independently reviewed visits")
    if decision.get("visitOrder", list(selected)) != list(selected):
        raise ValueError("Wave decision differs from the independently reviewed visit order")
    loaded = {}
    for name, source in sources.items():
        declaration, pin = load_visit(repo_file(repo, source["declaration"]))
        visit = selected[name]
        if (
            source["sha256"] != visit["manifestSha256"]
            or pin != source.get("authoringSha256", source["sha256"])
            or declaration["record"]["id"] != name
            or declaration["baselineManifest"] != decision["baselineManifestSha256"]
            or declaration["workedReceiptSha256"] != decision["baselineWorkedReceiptSha256"]
            or source.get("route", visit["route"]) != visit["route"]
            or visit["heldChapters"] != source["originalPlayback"]
            or declaration.get("proposedExceptions", []) != source["exceptions"]
            or visit["proposedExceptions"] != source["exceptions"]
        ):
            raise ValueError(f"Wave decision differs from the reviewed declaration: {name}")
        loaded[name] = declaration
    registry = part_registry(repo, visit_parts(loaded.values()))
    promoted = []
    for name, visit in selected.items():
        record, _ = visit_data(loaded[name], registry)
        config = record["workedSlicer"]
        row = deepcopy(visit)
        chapters = {chapter["id"]: chapter for chapter in row["chapters"]}
        if (
            len(chapters) != len(row["chapters"])
            or {key: (item["frame"], item["mode"]) for key, item in chapters.items()}
            != {
                item["id"]: (item["evidenceFrame"], item["acquisition"])
                for item in config["chapters"]
            }
            or chapters.keys() & row["heldChapters"].keys()
            or row["heldChapters"].keys() != loaded[name].get("heldChapters", {}).keys()
        ):
            raise ValueError(
                f"Wave chapter dispositions differ from the reviewed declaration: {name}"
            )
        for scope in row.pop("proposedExceptions"):
            for key in scope["chapters"]:
                chapters[key]["exceptions"].append(
                    {
                        **({"part": scope["part"]} if "part" in scope else {}),
                        "category": scope["category"],
                        "decision": decision["decision"],
                        "scope": scope["scope"],
                        "evidence": loaded[name]["evidence"][scope["evidence"]],
                    }
                )
        promoted.append(row)
    return promoted


def wave_catalog(legacy, decision, receipt, promoted):
    prior = deepcopy(legacy["registeredAcquisitions"])
    by_id = {row["id"]: row for row in promoted}
    if by_id.keys() & {visit["id"] for visit in prior["visits"]}:
        raise ValueError("A wave decision overlaps the canonical predecessor visits")
    if not by_id.keys() <= {visit["id"] for visit in legacy["visits"]}:
        raise ValueError("A wave decision names a visit missing from the canonical catalog")
    visits = []
    for visit in legacy["visits"]:
        if visit["id"] in by_id:
            chosen = by_id[visit["id"]]
            if visit["chapters"] != len(chosen["chapters"]) + len(chosen["heldChapters"]):
                raise ValueError(f"Wave does not account for every saved chapter: {visit['id']}")
            visit = dict(visit, route=chosen["route"].removeprefix(PLAYER_PREFIX + "worked/"))
        visits.append(visit)
    stages = prior.setdefault("waves", {})
    if decision["wave"] in stages:
        raise ValueError("Wave is already present in the canonical predecessor")
    standalone = {}
    for key, scope in decision["standalone"].items():
        if scope["receipt"] != receipt.get(key):
            raise ValueError(f"Standalone approval differs from the verified overlay: {key}")
        for row in scope["exceptions"]:
            for field in row.keys() & {"stations", "views"}:
                if not set(row[field]) <= set(scope["receipt"][field]):
                    raise ValueError(f"Standalone approval contains an unverified {field}: {key}")
        standalone[key] = dict(scope, decision=decision["decision"])
    stages[decision["wave"]] = {
        "decision": decision["decision"],
        "overlayReceiptSha256": decision["overlayReceiptSha256"],
        "overlayRoutesSha256": decision["overlayRoutesSha256"],
        "independentReviewSha256": decision["independentReviewSha256"],
        "standalone": standalone,
        "taskLimits": decision["taskLimits"],
    }
    prior["visits"].extend(promoted)
    return dict(
        visits=visits,
        chapterMeshBindings=legacy["chapterMeshBindings"],
        registeredAcquisitions=prior,
    )


def wave_5b_declarations(repo, historical, *, compacted=None):
    """Read current declarations while retaining the separate approved overlay digests."""
    pins = historical if compacted is None else compacted
    if not isinstance(pins, dict) or pins.keys() != historical.keys():
        raise ValueError("Compacted Wave 5B source pins must cover the exact approved visits")
    declarations = {}
    for name, expected in pins.items():
        declaration, digest = load_visit(visit_path(repo, name))
        if digest != expected:
            raise ValueError(f"Accepted Worked declaration changed: {name}")
        declarations[name] = declaration
    return declarations


def registered_acquisitions(repo, decision, receipt, retirements, *, compacted=None):
    visits = deepcopy(receipt["visits"])
    actual_holds = {
        visit["id"]: sorted(visit["heldChapters"]) for visit in visits if visit.get("heldChapters")
    }
    if (
        actual_holds != decision["originalPlayback"]
        or sum(map(len, actual_holds.values())) != 8
        or len(visits) != 11
        or sum(len(visit["chapters"]) for visit in visits) != 78
        or {visit["id"]: visit["manifestSha256"] for visit in visits}
        != decision["visitManifestSha256"]
    ):
        raise ValueError("Canonical chapter dispositions differ from the 86 accepted uses")
    declarations = wave_5b_declarations(repo, decision["visitManifestSha256"], compacted=compacted)
    registry = part_registry(repo, visit_parts(declarations.values()))
    promoted_count = 0
    for visit in visits:
        declaration = declarations[visit["id"]]
        record, _ = visit_data(declaration, registry)
        chapters = {chapter["id"]: chapter for chapter in visit["chapters"]}
        if set(chapters) != {chapter["id"] for chapter in record["workedSlicer"]["chapters"]}:
            raise ValueError(f"Canonical chapters differ from the accepted visit: {visit['id']}")
        proposals = declaration.get("proposedExceptions", {})
        approved = decision["exceptions"].get(visit["id"], {})
        if approved.keys() != proposals.keys():
            raise ValueError(f"Canonical exceptions differ from the accepted visit: {visit['id']}")
        for name, row in approved.items():
            proposal = proposals[name]
            if (
                any(row[key] != value for key, value in proposal.items())
                or not row["geometry"]
                or not row["scope"]
            ):
                raise ValueError(f"Exception changed after proposal: {name}")
            for chapter in row["chapters"]:
                chapters[chapter]["exceptions"].append(
                    dict(part=row["part"], category=row["category"], decision=decision["decision"])
                )
                promoted_count += 1
    if promoted_count != 4 or not decision["exceptions"].keys() <= {
        visit["id"] for visit in visits
    }:
        raise ValueError("Expected exactly four newly approved chapter-scoped uses")
    return {
        **{
            key: decision[key]
            for key in ("baselineManifestSha256", "overlayReceiptSha256", "overlayRoutesSha256")
        },
        "retiredDrawers": retirements,
        "visits": visits,
    }


def declared_visit(declaration, digest):
    record = declaration["record"]
    visit = record["id"]
    approved = declaration["approvedExceptions"]
    result = {
        "id": visit,
        "title": record["title"],
        "manifestSha256": digest,
        "route": f"{PLAYER_PREFIX}worked/tours/{record['family']}/{visit}.html",
        "chapters": [
            {
                "id": chapter["id"],
                "title": chapter["title"],
                "mode": chapter["acquisition"],
                "frame": chapter["evidenceFrame"],
                "exceptions": [
                    {field: approved[id_][field] for field in ("part", "category", "decision")}
                    for id_ in chapter["exceptions"]
                ],
            }
            for chapter in record["workedSlicer"]["chapters"]
        ],
    }
    if holds := declaration.get("heldChapters"):
        result["heldChapters"] = holds
    return result


def checked_catalog_scope(
    repo, catalog, registry, decision, *, overlay_receipt=None, compacted=None
):
    accepted = (
        {row["id"]: row["manifestSha256"] for row in overlay_receipt["visits"]}
        if overlay_receipt
        else {}
    )
    pinned = decision["visitManifestSha256"]
    if accepted and pinned != accepted:
        raise ValueError("Closeout visit pins differ from the accepted overlay receipt")
    sources = wave_5b_declarations(repo, pinned, compacted=compacted)
    parts = list(visit_parts(sources.values()))
    if any(not isinstance(part["ref"], dict) or "record" not in part["ref"] for part in parts):
        registry = part_registry(repo, parts)
    visits = []
    checked = {}
    for id_, declaration in sorted(sources.items()):
        if (declaration["baselineManifest"], declaration["workedReceiptSha256"]) != (
            decision["baselineManifestSha256"],
            decision["baselineWorkedReceiptSha256"],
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
            not HEX64.fullmatch(row[k]) for k in ("beforeSha256", "afterSha256")
        ):
            raise ValueError(f"Invalid retired drawer route identity: {row}")
    expected = registered_acquisitions(
        repo, decision, {"visits": visits}, retired, compacted=compacted
    )
    if scope != expected:
        raise ValueError(
            "Canonical Worked catalog differs from the exact approved visits and dispositions"
        )
    if (
        sum(len(v["chapters"]) for v in visits) != EXPECTED_REGISTERED
        or sum(len(v.get("heldChapters", {})) + len(v["chapters"]) for v in visits)
        != EXPECTED_CHAPTERS
        or sum(len(c["exceptions"]) for v in scope["visits"] for c in v["chapters"])
        != EXPECTED_EXCEPTION_USES
    ):
        raise ValueError("Canonical Worked chapter or approved exception-use count differs")
    return checked


def predecessor_metadata(catalog, decision):
    """Recover the metadata of the Wave 5B seal from the additive catalog."""
    scope = catalog["registeredAcquisitions"]
    promoted = decision["visits"]
    visits = [
        dict(visit, route=Path(visit["route"]).with_name(f"{visit['id']}.html").as_posix())
        if visit["id"] in promoted
        else visit
        for visit in catalog["visits"]
    ]
    legacy_scope = {key: value for key, value in scope.items() if key not in {"waves", "visits"}}
    legacy_scope["visits"] = [visit for visit in scope["visits"] if visit["id"] not in promoted]
    legacy = dict(
        visits=visits,
        chapterMeshBindings=catalog["chapterMeshBindings"],
        registeredAcquisitions=legacy_scope,
    )
    if fingerprint(legacy) != decision["baselineWorkedMetadataSha256"]:
        raise ValueError("The retained Wave 5B catalog metadata changed")
    return legacy


def combined_receipt(repo, decision):
    """Project the independently approved overlay metadata from the tracked inputs."""
    sources = decision["visits"]
    order = decision["visitOrder"]
    if len(order) != len(sources) or set(order) != sources.keys():
        raise ValueError("Combined decision must order each approved visit exactly once")
    visits = []
    for name in order:
        source = sources[name]
        declaration, digest = load_visit(repo_file(repo, source["declaration"]))
        if digest != source.get("authoringSha256", source["sha256"]):
            raise ValueError(f"Changed authored Worked declaration: {name}")
        visit = declared_visit(declaration, source["sha256"])
        route = source["route"]
        directory, _, filename = visit["route"].rpartition("/")
        tag, separator, suffix = route.removeprefix(directory + "/").partition(filename)
        if not separator or suffix or tag not in {"wave5c-", "wave5d-", "wave5e-"}:
            raise ValueError(f"Combined Worked visit has an invalid registered route: {route}")
        holds = declaration.get("heldChapters", {})
        approved = source["originalPlayback"]
        if holds != {
            key: {field: value for field, value in row.items() if field != "route"}
            for key, row in approved.items()
        }:
            raise ValueError(
                f"Combined ordinary-playback decision differs from its declaration: {name}"
            )
        for chapter, row in approved.items():
            if not re.fullmatch(
                re.escape(f"{visit['route']}?chapter={chapter}&frame=") + r"[0-9]+", row["route"]
            ):
                raise ValueError(f"Invalid combined ordinary-playback route: {name}/{chapter}")
        visits.append(
            dict(
                visit,
                route=route,
                routeNamespace=tag,
                heldChapters=approved,
                proposedExceptions=declaration.get("proposedExceptions", []),
            )
        )
    return {
        "visits": visits,
        **{key: scope["receipt"] for key, scope in decision["standalone"].items()},
    }


def checked_combined_scope(
    repo, catalog, registry, legacy_decision, decision, *, overlay_receipt=None
):
    if (
        decision["schemaVersion"] != 2
        or decision["wave"] != COMBINED_WAVE
        or decision["authority"] != "reseal"
    ):
        raise ValueError(
            "Combined canonical Worked catalog requires the Wave 5C–5E reseal decision"
        )
    check_visit_membership(
        repo, legacy_decision["visitManifestSha256"].keys() | decision["visits"].keys()
    )
    legacy = predecessor_metadata(catalog, decision)
    checked_catalog_scope(
        repo,
        legacy,
        registry,
        legacy_decision,
        compacted=decision.get("compactedPredecessorVisitSha256"),
    )
    projected = combined_receipt(repo, decision)
    if overlay_receipt is not None and any(
        overlay_receipt[key] != rows for key, rows in projected.items()
    ):
        raise ValueError("Combined closeout decisions differ from the accepted cumulative overlay")
    expected = wave_catalog(legacy, decision, projected, wave_visits(repo, decision, projected))
    if any(
        catalog[key] != expected[key]
        for key in ("visits", "chapterMeshBindings", "registeredAcquisitions")
    ):
        raise ValueError(
            "Combined Worked catalog differs from the exact approved visits and dispositions"
        )
    scope = catalog["registeredAcquisitions"]
    visits = scope["visits"]
    if (
        len(visits),
        sum(len(visit["chapters"]) for visit in visits),
        sum(len(visit.get("heldChapters", {})) for visit in visits),
    ) != (32, 388, 22):
        raise ValueError(
            "Expected 32 combined visits, 388 registered chapters and 22 ordinary-playback holds"
        )
    standalone = scope["waves"][COMBINED_WAVE]["standalone"]
    if (
        len(standalone["duplex"]["receipt"]["stations"]),
        len(standalone["cardiac"]["receipt"]["views"]),
    ) != (18, 17):
        raise ValueError("Expected 18 standalone duplex stations and 17 standalone cardiac views")
    return scope
