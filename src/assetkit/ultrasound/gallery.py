"""Resolve the governed ultrasound exports and chapter tasks listed by Gallery."""

from hashlib import sha256
from pathlib import Path

from med_assets.artifacts import repo_file, verify_bytes
from med_assets.ultrasound import RUBRIC_PATH, load_catalog, validate_reviews

from ..delivery import ultrasound_sweep_consumers
from ..package_records import record_assets
from ..registry import ExportRef, RecordExportRef
from .receipts import STUDY, discovery_inputs, read

DISCOVERY_PACKAGE = "gallery-discovery"
REVIEW_ROOT = f"{STUDY}/development/asset-reviews"
EARLY_TORSO = "anatomy:authored:pregnancy-first@early-torso-r02:torso"
ISSUED_EARLY_TORSO = "anatomy:authored:pregnancy-early@r02:torso"


def owner_record(repo, asset):
    path = repo_file(repo, asset.source_manifest)
    _, declarations = record_assets(read(path), path)
    (owner,) = (row for row in declarations if row["assetId"] == asset.id)
    return owner


def native_library_entry(repo, asset, revision, export):
    owner = owner_record(repo, asset)
    rev = next(row for row in owner["revisions"] if row["revisionId"] == revision)
    sources = [row for row in owner["sources"] if row["sourceId"] in rev["sourceIds"]]
    return dict(
        asset=asset.id,
        title=asset.title,
        revision=revision,
        port=export.id,
        path=export.path,
        sha256=export.sha256,
        bytes=export.bytes,
        sources=sources,
        status=rev["status"],
    )


def worked_geometry_readers(repo):
    package = repo / STUDY / "gallery-worked"
    if not (package / "catalog.json").exists() and not (package / "receipt.json").exists():
        return {}
    return {
        digest: item["bytes"]
        for digest, item in load_catalog(package)["objects"].items()
        if item.get("standalone") == f"geometry/{digest}.mesh" and item.get("paths")
    }


def discovery_metadata(repo, registry, admission, worked_selections):
    study = repo / STUDY
    package = study / DISCOVERY_PACKAGE
    receipt = read(package / "receipt.json")
    verify_bytes(
        (package / "catalog.json").read_bytes(), dict(path="catalog.json", **receipt["catalog"])
    )
    catalog = read(package / "catalog.json")
    if discovery_inputs(study) != receipt["inputs"]:
        raise ValueError(
            "Sweep or reference declarations changed. Refresh the Gallery discovery package."
        )
    consumers = {c.id.rsplit(":", 1)[-1]: c for c in ultrasound_sweep_consumers(repo, registry)}
    tours, refs = catalog["tours"], catalog["references"]
    if (
        set(consumers) != set(receipt["packs"])
        or len(tours) != len(consumers)
        or {t["id"] for t in tours} != set(consumers)
    ):
        raise ValueError("Gallery sweep coverage differs from the native catalog.")
    assets, links = {}, []
    for tour in tours:
        slug = tour["id"]
        pins = {}
        for pin in consumers[slug].pins:
            if pin.requirement_id is None:
                raise ValueError(f"Missing native sweep requirement: {slug}")
            pins[pin.requirement_id.removeprefix("part:")] = (
                pin.asset_id,
                pin.revision_id,
                pin.export_id,
            )
        if pins != {
            k: (v["asset"], v["revision"], v["export"]) for k, v in tour["sceneAssets"].items()
        }:
            raise ValueError(f"Stale native sweep bindings: {slug}")
        uses = []
        for slot, (aid, rid, eid) in pins.items():
            asset, _, export = registry.resolve_export(aid, rid, eid)
            if export.sha256 != tour["meshSha256"][slot]:
                raise ValueError(f"Assembled slot differs from its exact export: {slug}/{slot}")
            key = f"{aid}@{rid}:{eid}"
            if key == EARLY_TORSO:
                # The seven-week track keeps its issued Library address and attribution.
                # Its qualified export now shares the first-pregnancy package's mesh.
                issued = registry.get("anatomy:authored:pregnancy-early")
                owner = owner_record(repo, issued)
                (source,) = (
                    row
                    for row in owner["sources"]
                    if row["sourceId"] == "source:authored:gestational-model-early"
                )
                assets[ISSUED_EARLY_TORSO] = {
                    "asset": issued.id,
                    "title": issued.title,
                    "revision": "r02",
                    "port": "torso",
                    "path": export.path,
                    "sha256": export.sha256,
                    "bytes": export.bytes,
                    "sources": [source],
                    "status": "provisional",
                }
                uses.append(ISSUED_EARLY_TORSO)
                continue
            uses.append(key)
            if key in assets:
                continue
            assets[key] = native_library_entry(repo, asset, rid, export)
        stops = [
            dict(
                id=f"frame-{k['frame']}",
                frame=k["frame"],
                label=k["label"],
                reference=k["referenceId"],
            )
            for k in tour["keyframes"]
        ]
        group = tour.get("bodyRegion", "Abdomen")
        if tour.get("pregnancyStage"):
            group += " · " + tour["pregnancyStage"]["age"]
        links.append(
            dict(
                id=slug,
                title=tour["title"],
                group=group,
                stops=stops,
                exports=uses,
                note=tour["sourceNote"],
                landmarks=tour["landmarks"],
            )
        )
    native = [
        (path, row, ExportRef.model_validate(row["ref"]))
        for path, row in admission.items()
        if row.get("ref")
    ]
    families = {}
    for _, row, ref in native:
        readers = [reader["family"] for reader in row["readers"]]
        native_family = ref.asset.replace(":", "-")
        families[ref.asset] = native_family if native_family in readers else readers[0]
    aliases = {ref.key: path for path, _, ref in native}
    active = {digest for tour in tours for digest in tour["meshSha256"].values()}
    already_archived = catalog.get("retainedGeometry", {})
    worked_readers = worked_geometry_readers(repo)
    # Prior Library revisions stay discoverable while an exact Worked alias retains them.
    for path, row, ref in native:
        digest = row["sha256"]
        if digest in active or digest in already_archived or digest not in worked_readers:
            continue
        asset, _, export = registry.resolve_export(ref.asset, ref.revision, ref.export)
        if export.format != "mesh" or (export.sha256, export.bytes) != (
            digest,
            worked_readers[digest],
        ):
            raise ValueError(
                f"Retained native Library revision differs from its Worked reader: {path}"
            )
        assets[ref.key] = native_library_entry(repo, asset, ref.revision, export) | {
            "group": "Ultrasound"
        }
    worked = worked_library(repo, registry, study, worked_selections)
    for key, entry in (*assets.items(), *worked.items()):
        entry["path"] = aliases.get(key, entry["path"])
    return dict(
        tours=links,
        assets=assets,
        workedAssets=worked,
        references=refs,
        heldTours=catalog["heldTours"],
        families=families,
    )


def worked_library(repo, registry, study, selections):
    catalog = load_catalog(study / "gallery-worked")
    visits = {visit["id"]: visit for visit in catalog["visits"]}
    bindings = catalog["chapterMeshBindings"]
    consumers = {}
    for path in sorted((study / "cases").glob("*/consumer.json")):
        for row in read(path)["consumers"]:
            if row.get("presentation") == "pathology-companion":
                consumers[row["case"], row["chapter"]] = row

    rubric = sha256((repo / RUBRIC_PATH).read_bytes()).hexdigest()
    assets = {}
    for slug, revisions in selections.items():
        folder = repo_file(repo, f"{REVIEW_ROOT}/{slug}/gallery-card.json").parent
        card = read(folder / "gallery-card.json")
        package = validate_reviews(folder / "reviews.json", allow_lfs_pointers=True)
        path = repo_file(repo, card["exportRef"]["record"])
        _, declarations = record_assets(read(path), path)
        (owner,) = (row for row in declarations if row["assetId"] == card["exportRef"]["asset"])
        if package["rubricHash"] != rubric or card["slug"] != slug:
            raise ValueError(f"Outdated Library review or wrong card: {slug}")
        scores = {(r["case"], r["chapter"], r["revision"]): r for r in package["records"]}
        if len(scores) != len(package["records"]):
            raise ValueError(f"Duplicate worked Library assessment: {slug}")
        companions = {
            ref.key: ref
            for ref in map(RecordExportRef.model_validate, card.get("companionExports", ()))
        }
        for revision in revisions:
            (rev,) = (r for r in owner["revisions"] if r["revisionId"] == revision)
            sources = [s for s in owner["sources"] if s["sourceId"] in rev["sourceIds"]]
            refs = {
                port["id"]: RecordExportRef.model_validate(
                    {**card["exportRef"], "revision": revision, "export": port["id"]}
                )
                for port in rev["exports"]
            }
            for port, source in card.get("sharedLibraryExports", {}).get(revision, {}).items():
                if port in refs or source not in companions:
                    raise ValueError(
                        f"Invalid shared worked Library companion: {slug}/{revision}:{port}"
                    )
                refs[port] = companions[source]
            for port, ref in refs.items():
                _, _, export = registry.require_record_export(ref)
                key = f"{owner['assetId']}@{revision}:{port}"
                if key in assets or export.format != "mesh":
                    raise ValueError(f"Conflicting worked Library selection: {key}")
                mesh = f"pathology/meshes/{export.sha256}.mesh"
                obj = catalog["objects"].get(export.sha256, {})
                if obj.get("bytes") != export.bytes or mesh not in obj.get("paths", []):
                    raise ValueError(
                        f"Worked player does not deliver the exact Library mesh: {key}"
                    )
                uses = []
                for (case, chapter), consumer in consumers.items():
                    pins = [
                        pin
                        for pin in consumer["pins"]
                        if (pin["asset"], pin["revision"], pin["export"])
                        == (ref.asset, ref.revision, ref.export)
                        and (port == ref.export or pin["requirement"] == f"part:{port}")
                    ]
                    if not pins:
                        continue
                    (pin,) = pins
                    part = pin["requirement"].removeprefix("part:")
                    identity = bindings.get(case, {}).get(chapter, {}).get(part)
                    if (
                        not identity
                        or pin["record"] != ref.record
                        or pin["sha256"] != export.sha256
                    ):
                        raise ValueError(
                            f"Invalid worked Library consumer pin: {key} in {case}/{chapter}"
                        )
                    visit = visits[case]
                    use = dict(
                        case=case,
                        chapter=chapter,
                        title=consumer["title"],
                        visit=visit["title"],
                        group=visit["family"],
                        label=consumer["scene"]["parts"][part]["label"],
                        url=f"/ultrasound-player/worked/{visit['route']}?chapter={chapter}&frame={consumer['workedFrame']}#exam",
                    )
                    if review := scores.get((case, chapter, ref.key)):
                        if (
                            review["part"] != part
                            or review["meshSha256"] != export.sha256
                            or review["chapterSha256"] != identity
                        ):
                            raise ValueError(
                                f"Stale worked Library assessment: {key} in {case}/{chapter}"
                            )
                        use["review"] = {
                            k: review[k]
                            for k in (
                                "reviewer",
                                "reviewedOn",
                                "task",
                                "note",
                                "scores",
                                "scoreEvidence",
                            )
                        }
                        figure = review["comparison"]
                        use["review"]["figure"] = dict(
                            file=Path(figure["candidate"]).name,
                            label=figure["label"],
                            caption=figure["candidateLabel"],
                        )
                    uses.append(use)
                if not uses:
                    raise ValueError(f"Worked Library export has no chapter reader: {key}")
                assets[key] = dict(
                    asset=owner["assetId"],
                    title=owner["title"],
                    revision=revision,
                    port=port,
                    path=export.path,
                    sha256=export.sha256,
                    bytes=export.bytes,
                    sources=sources,
                    status=rev["status"],
                    label=uses[0]["label"],
                    workedUses=uses,
                    reviewSlug=slug,
                    group=uses[0]["group"],
                )
    return assets
