"""Assemble read-only qualification inputs from a catalog and optional capture store."""

from collections import defaultdict
from pathlib import Path

from assetkit.ultrasound.anatomy import anatomy
from med_assets.artifacts import repo_file
from med_assets.ultrasound.modeled_acquisition import modeled_acquisition
from med_assets.ultrasound.protocol_specs import LESSON, SPECS, ProtocolSpecs

from .captures import CaptureStore, binding
from .checks import list_checks
from .ledger import Row, digest, encode, read
from .media import inspect
from .proofs import load_proofs, verify
from .report import Snapshot
from .review import history


def uses(graph: Row) -> tuple[Row, ...]:
    output = []

    def use(row: Row, key: str, local: str, role: str, detail: Row):
        export = graph["exports"].get(key, {})
        output.append(
            dict(
                view=row["view"],
                chapter=row["chapter"],
                landmark=row.get("landmark", ""),
                kind=row.get("kind", "derived"),
                limit=row.get("limit", ""),
                local=local,
                exportKey=key,
                concept=export.get("concept", ""),
                side=export.get("side", ""),
                stage=export.get("stage", ""),
                role=role,
                condition=export.get("variant", ""),
                identity=export.get("sha256", row.get("sha256", "")),
                origin=str(export.get("provenance") or "Unresolved"),
                detail=encode(
                    {
                        **detail,
                        "selectors": export.get("selectors", []),
                        "parts": export.get("parts", []),
                        "frame": export.get("frame"),
                    }
                ).decode(),
            )
        )

    for row in graph["requirements"]:
        if not row["placements"] and not row["missing"]:
            use(row, "", "", "No placement", {})
        for local in row["missing"]:
            use(row, "", local, "Missing", {})
        for placement in row["placements"]:
            part = graph["placements"][placement]
            role = (
                "Incompatible"
                if part["local"] in row["incompatible"]
                else "Display only"
                if part["displayOnly"]
                else "Worked"
            )
            use(row, part["export"], part["local"], role, part)
    for row in graph["derived"]:
        use(
            row,
            row["export"],
            row["local"],
            row["role"],
            {k: row.get(k) for k in ("variant", "patch", "region")},
        )
    return tuple(output)


def assemble(
    repo: Path, inputs: Path, store: CaptureStore | None = None, media: Path | None = None
) -> tuple[Snapshot, dict[str, Path]]:
    """Use this checkout's registered exports with an explicit local lesson catalog.

    The issued store keeps its original routes. Resolve the live view set independently
    and recheck every binding before exposing a selected scan.
    """
    specs = ProtocolSpecs(inputs)
    root = inputs / LESSON / "qualification"

    def document(name: str) -> Row:
        return read(repo_file(root, name).read_bytes())

    failure = document("carotid-neighbors.json")
    repeat = document("regional-sweep-v1.json")
    scopes = document("reference-scopes-v1.json")["views"]
    groups = document("scope-v2.json")
    exceptions = {
        e["viewId"]: e
        for e in read(repo_file(inputs / SPECS, "exemptions.json").read_bytes())["exemptions"]
    }
    if media and not media.is_dir():
        raise ValueError("Invalid reference media root")
    graph = anatomy(repo, specs, store.presets if store else None)
    reverse = uses(graph)
    assigned = defaultdict(list)
    for requirement in graph["requirements"]:
        assigned[requirement["view"]].append(requirement)
    selected = store.selections() if store else {}
    views: list[Row] = []
    paths: dict[str, Path] = {}
    proofs = load_proofs(inputs, store, paths) if store else {}
    reviews = document("pilot-reviews-v02.json") if proofs else {}
    history_path = repo_file(root, "rulings.ndjson") if proofs else None
    if history_path and history_path.stat().st_nlink != 1:
        raise ValueError("Ruling history must be an independent file")
    issuance = False
    if proofs and store and store.candidate:
        adoption = document("adoption.json")
        raw = repo_file(root, "candidate-v02.json").read_bytes()
        if (
            read(raw) != store.candidate
            or digest(raw) != adoption["manifestSha256"]
            or store.ledger_pin != adoption["capturesSha256"]
            or store.candidate["version"] != adoption["version"]
        ):
            raise ValueError("Different baseline adoption")
        issuance = adoption.get("qualificationEnabled") is True
    for view, row in specs.authored.items():
        acquisition = modeled_acquisition(specs, view)
        chapter = acquisition.chapter_ref if acquisition else row["representative"]
        scope = binding(specs, view, chapter)
        capture = selected.get(chapter) if acquisition else None
        state = store.check(capture) if store and capture else "missing"
        current = capture or {}
        if current and current["binding"] != scope:
            state = "stale evidence"
        selection = dict(
            viewId=view,
            chapter=chapter,
            binding=digest(scope),
            identity=current.get("id"),
            target=current.get("binding", scope)["target"],
            overlay=current.get("binding", scope)["overlay"],
            settings=current.get("settings"),
            state=state,
        )
        cohort = "deferred" if row["archetype"] != "direct-skin-bmode" else row["status"]
        matched = (
            view == failure["viewId"]
            and current.get("bundle") in {failure["bundle"], repeat["bundle"]}
            and current.get("renderer") == failure["renderer"]
            and {
                k: v for k, v in current.get("settings", {}).items() if k not in ("seed", "console")
            }
            == {k: v for k, v in failure["settings"].items() if k not in ("seed", "console")}
        )
        refs = inspect(inputs, media, specs, view, paths)
        if state == "current" and store:
            paths[current["scan"]] = store.root / (current["scan"] + ".png")
            refs.append(
                dict(
                    label="Standard",
                    kind="scan",
                    sha256=current["scan"],
                    state="verified",
                    credit="Simulated acquisition",
                )
            )
            labels = repeat["overlays"].get(view)
            if (
                labels
                and media
                and labels["scan"] == current["scan"]
                and current["bundle"] in (repeat["bundle"], repeat["sealedControl"])
            ):
                pin = labels["labels"]
                path = repo_file(media, pin, exists=False)
                if path.is_file() and digest(path.read_bytes()) == pin:
                    paths[pin] = path
                    refs.append(
                        dict(
                            label="Simulated tissue overlay",
                            kind="labels",
                            sha256=pin,
                            state="verified",
                            credit="Regional material labels",
                        )
                    )
        checks = {}
        if view in proofs and store and state == "current":
            uses_here = [p for p in reverse if p["view"] == view and p["chapter"] == chapter]
            checks = verify(store, view, current, proofs[view], uses_here)
            pin = proofs[view]["frame"]["files"]["overlay.png"]
            refs.append(
                dict(
                    label="Simulated tissue overlay",
                    kind="labels",
                    sha256=pin,
                    state="verified",
                    credit="Registered material labels",
                )
            )
            review = reviews.get(view, {})
            if (
                review.get("capture") == current["id"]
                and review.get("media") == digest(refs)
                and review.get("measurements") == digest(proofs[view])
                and review.get("mode") == "Standard"
            ):
                scores = review["scores"]
                valid = (
                    set(scores) == {"anatomy", "plane", "echogenicity", "acoustics"}
                    and all(type(v) is int and 3 <= v <= 4 for v in scores.values())
                    and review["misleading"] is False
                    and not review["caps"]
                    and review["observation"].strip()
                    and review["reviewer"].strip()
                )
                checks["rubric"] = (
                    "PASS" if valid else "FAIL",
                    review["reviewer"]
                    + " · "
                    + ", ".join(f"{k} {v}" for k, v in scores.items())
                    + " · "
                    + review["observation"]
                    + " · "
                    + digest(review),
                )
                checks["ruling"] = (
                    "PARTIAL",
                    "Pending explicit acceptance."
                    if issuance
                    else "Maintainer gate · baseline adoption and G8 decisions pending.",
                )
        grading = (row.get("rubric") or {}).get("provingChecks", {})
        held = " ".join(
            dict.fromkeys(
                graph["holds"][route] for route in row["governs"] if route in graph["holds"]
            )
        )
        exception = exceptions.get(view, {})
        reference = scopes.get(view, {})
        summary = dict(
            modeledAcquisition=acquisition.chapter_ref if acquisition else None,
            viewId=view,
            title=row["title"],
            chapter=chapter,
            scope=cohort,
            question=row["ask"],
            hold=held,
            selection=selection,
            media=refs,
            limits=row["references"]["limits"],
            referenceDecision=encode(reference).decode() if reference else "",
        )
        if "aliases" in row:
            summary["aliases"] = row["aliases"]
        views.append(
            dict(
                row=summary,
                verified=checks,
                proof=digest(proofs[view]) if checks and view in proofs else "",
                requirements=assigned[view],
                primary=bool(row["references"]["primaryClinical"]),
                chapters=len(row["governs"]),
                quality=row["references"]["quality"],
                failure=failure if matched else None,
                purpose=bool(
                    row["ask"]
                    and row["purpose"]
                    and grading.get("negativeControl") in row["mustExclude"]
                    and grading["unlabeledTask"]
                    and grading["aidedTask"]
                ),
                exception=(exception["status"] + " · " + exception["reason"]) if exception else "",
            )
        )
    for group in ("active", "held", "deferred"):
        actual = sorted(item["row"]["viewId"] for item in views if item["row"]["scope"] == group)
        if actual != sorted(groups[group]):
            raise ValueError(f"Inconsistent {group} scope: {set(actual) ^ set(groups[group])}")
    profile = ("baseline" if store.ledger_pin else "preview") if store else "checkout"
    bundle = store.bundle if store else ""
    renderer = store.renderer if store else ""
    identity = digest(
        [profile, views, bundle, renderer, reverse, repeat, [str(c) for c in list_checks()]]
    )
    revision = store.candidate["version"] if store and store.candidate else profile
    return Snapshot(
        profile,
        revision,
        tuple(views),
        identity,
        reverse,
        bundle,
        renderer,
        history(history_path),
        issuance=issuance,
    ), paths
