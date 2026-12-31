"""Explain discoverable retention references for exact repository paths."""

import json
import posixpath
import re
from collections import defaultdict
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit

from med_assets.artifacts import repo_file, source_path, unique_keys
from med_assets.collection_members import collection_members, member_manifest_pin
from med_assets.delivery_catalog import DELIVERY_INDEX, current_paths
from med_assets.derivatives import DISPLAY_DERIVATIVES
from med_assets.recipe_dependencies import recipe_roots, verify_graph
from med_assets.teaching import (
    ASSESSMENTS,
    SELECTIONS,
    CurrentTeaching,
    check_promotion_journal,
    locked_store,
)
from med_assets.teaching_archive import checksum_members
from med_assets.ultrasound import review_images
from med_assets.ultrasound.review_archives import (
    REVIEW_ROOT,
    is_review_archive,
    review_archive_members,
)

from .discovery import declarations
from .workspace import Workspace

GALLERY = "sites/anatomy-gallery"
GALLERY_ASSETS = f"{GALLERY}/app/src/content/assets"
GALLERY_CONTENT = f"{GALLERY}/app/src/content/gallery"
ARCHIVES = "transport/collection-archives.json"
IMPORTS = "sources/imports/asset-manifest.json"
CARDIAC_EXPORTS = PurePosixPath("heart/Cardiac_Atlas/exports/EXPORT_CONTRACT.json")
ACTIVE_STATUS = frozenset({"ready", "wip", "blocked", "deferred"})
LINK = re.compile(r'\]\((<?[^\s)>]+>?)(?:\s+"[^"]*")?\)')
CODE_PATH = re.compile(r"`([\w./ -]+)`")
RIGHTS_NAME = re.compile(r"^(licen[sc]e|copying|notice|attribution|credits)([-_.]|$)", re.I)


def read_json(root, relative):
    return json.loads(repo_file(root, str(relative)).read_bytes(), object_pairs_hook=unique_keys)


def values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from values(child)
    elif isinstance(value, list):
        for child in value:
            yield from values(child)


def local_links(markdown, owner):
    for match in LINK.findall(markdown):
        link = urlsplit(match.strip("<>"))
        if not link.scheme and not link.netloc and link.path and not link.path.startswith("/"):
            yield posixpath.normpath(posixpath.join(owner.parent.as_posix(), unquote(link.path)))


def local_references(markdown, owner):
    yield from local_links(markdown, owner)
    yield from CODE_PATH.findall(markdown)


def declared_files(root, registry, add):
    """Trace checkout declarations even when the payload is an LFS pointer."""
    for asset, revision, export in registry.iter_exports():
        if export.path:
            add(
                export.path,
                f"Registered {revision.status} export · {asset.id}@{revision.id}:{export.id}",
                asset.source_manifest,
            )

    for record in sorted({a.source_manifest for a in registry.assets if a.source_manifest}):
        for asset in read_json(root, record)["assets"]:
            for item in asset.get("artifacts", []):
                if item.get("role") == "inspection":
                    path = PurePosixPath(record).parent / source_path(item["path"])
                    add(
                        str(path),
                        f"Inspection pair · {asset['assetId']}@{item['revisionId']}:{item['exportId']}",
                        record,
                    )

    for path in declarations(
        root, "package-manifest.json", "projection-bindings.json", "README.md"
    ):
        owner = path.relative_to(root)
        if path.name == "README.md":
            body = repo_file(root, owner.as_posix()).read_text()
            for link in local_links(body, owner):
                add(link, "README reference", owner)
        elif path.name == "package-manifest.json":
            for item in read_json(root, owner):
                add(str(owner.parent / source_path(item["file"])), "Package manifest member", owner)
        elif path.with_name("restore-projections.mjs").is_file():
            for item in read_json(root, owner)["files"]:
                svg = owner.parent / source_path(item["file"])
                add(f"{svg}.br", f"Compressed projection for {svg}", owner)

    for path in (root / "lessons/ultrasound-anatomy/visits").glob("*/visit.json"):
        owner = path.relative_to(root)
        for name, module in read_json(root, owner).get("modules", {}).items():
            if "source" in module:
                add(source_path(module["source"]), f"Worked visit module · {name}", owner)


def explain(root, paths, *, archive_catalog=None):
    """Trace retained uses against the checkout or a planner's input catalog."""
    wanted = dict.fromkeys(source_path(path) for path in paths)
    matches = defaultdict(set)
    gaps = []

    def add(path, reason, owner):
        if path in wanted:
            matches[path].add((reason, str(owner)))

    workspace = Workspace.load(root)
    declared_files(root, workspace.registry, add)
    for path in wanted:
        impact = workspace.impact(path)
        if path not in impact.matched_export_paths:
            continue
        if impact.archive_matches:
            add(
                path,
                "Frozen playback byte match",
                "experiments/ultrasound-sweep/gallery-worked/geometry.json",
            )
        for rev in impact.derived_revisions:
            add(path, f"Source for {rev.asset_id}@{rev.revision_id}", rev.record)
        for reader in impact.consumers:
            add(path, f"AssetKit 3D dependency · {reader.consumer_id}", reader.owner_path)
        for adoption in impact.adoptions:
            add(
                path,
                f"AssetKit adoption ({adoption.status}) · {adoption.consumer_id}",
                adoption.owner_path,
            )

    with locked_store(root):
        check_promotion_journal(root)
        current = CurrentTeaching(root)

        def add_checkout_reference(path, reason, owner):
            add(path, reason, owner)
            if path in current.retained_files:
                add(current.retained_files[path], reason, owner)

        for issued, checkout in current.retained_files.items():
            add(checkout, f"Retained assessment file for {issued}", ASSESSMENTS)
        maintained = {
            (selection.path, selection.task_id): selection for selection, _ in current.selected()
        }
        for path, task in current.entries:
            accepted = current.resolve(path, task)
            owner = accepted.owner.relative_to(root)
            add_checkout_reference(path, f"Accepted teaching task {task}", owner)
            add(str(owner), f"Accepted review for {path} · {task}", ASSESSMENTS)
            base = current.entries[path, task]["base"]["path"]
            add(base, f"Pinned base review for {path} · {task}", ASSESSMENTS)
            if (selection := maintained.get((path, task))) is not None:
                add_checkout_reference(
                    path, f"Maintained selection · {selection.family} · {task}", SELECTIONS
                )
                add(
                    selection.shared_owner,
                    f"Shared family provenance · {selection.family}",
                    SELECTIONS,
                )
            for fields, reason in (
                (("sources", "views"), "Teaching provenance or evidence"),
                (("target", "refinement"), "Teaching comparison or refinement"),
            ):
                for field in fields:
                    for reference in values(accepted.row.get(field)):
                        add_checkout_reference(
                            reference.split("#", 1)[0], f"{reason} · {path} · {task}", owner
                        )

        for output, record in current.identities.displays.items():
            master = record["source"]["path"]
            add(master, f"Display master for {output}", DISPLAY_DERIVATIVES)
            add(output, f"Declared display derivative of {master}", DISPLAY_DERIVATIVES)

    def add_assets(catalog, reason, owner):
        for asset in catalog["assets"]:
            route = f"/assets/{asset['sha256']}/{asset['name']}"
            for path in current_paths(asset):
                add_checkout_reference(path, f"{reason} {route}", owner)
            for path in asset.get("historicalPaths", []):
                add(path, f"{reason} historical source for {route}", owner)
        for receipt in catalog.get("receipts", []):
            add(receipt["path"], "Candidate Gallery review receipt", owner)

    for manifest, label in (
        (DELIVERY_INDEX, "Current public Gallery declaration"),
        (f"{GALLERY_ASSETS}/local-delivery.json", "Candidate Gallery read declaration"),
    ):
        add_assets(read_json(root, manifest), label, manifest)

    for name in ("library-packages.json", "static-reviews.json"):
        owner = f"{GALLERY_CONTENT}/{name}"
        for reference in values(read_json(root, owner)):
            add(reference, "Named Library or comparison reference", owner)

    roots = recipe_roots(root)
    graph = verify_graph(root, roots)
    for path in wanted:
        if path in roots:
            add(
                path,
                "Maintained recipe entry point or declared input",
                "tools/verify_recipe_dependencies.py",
            )
        elif path in graph or any(
            path.startswith(entry + "/") and (root / entry).is_dir() for entry in roots
        ):
            add(path, "Dependency of a maintained recipe", "tools/verify_recipe_dependencies.py")

    for bundle in read_json(root, IMPORTS)["bundles"]:
        for entry in bundle["files"]:
            add(entry["path"], f"Imported provenance · {bundle['archive']}", IMPORTS)
    for name, digest in read_json(root, CARDIAC_EXPORTS)["sha256"].items():
        path = (CARDIAC_EXPORTS.parent / name).as_posix()
        add(path, f"Exact Cardiac Atlas export · SHA-256 {digest}", CARDIAC_EXPORTS)
        if name.endswith(".json"):
            packed = path + ".gz"
            add(path, f"Cardiac recovery backing path · {packed}", CARDIAC_EXPORTS)
            add(
                packed,
                f"Cardiac recovery backing for {path} · SHA-256 {digest} after expansion",
                CARDIAC_EXPORTS,
            )
    for path in wanted:
        candidate = root / path
        if candidate.resolve() != candidate:
            add(
                path,
                "Linked path · inspect its resolved target before any change",
                "local checkout",
            )
        elif candidate.is_file() and RIGHTS_NAME.match(PurePosixPath(path).name):
            add(path, "License or attribution record", PurePosixPath(path).parent)

    for path in sorted((root / "records/work-items/items").glob("*.md")):
        owner = path.relative_to(root)
        body = repo_file(root, owner.as_posix()).read_text()
        frontmatter = body.split("---", 2)
        status = (
            re.search(r"^work_status: (\w+)$", frontmatter[1], re.M)
            if len(frontmatter) == 3
            else None
        )
        if status and status[1] in ACTIVE_STATUS:
            for reference in local_references(body, owner):
                add(reference, f"Open work item ({status[1]})", owner)

    if any(path.startswith(REVIEW_ROOT + "/") for path in wanted):
        development = PurePosixPath(REVIEW_ROOT).parent
        for path in sorted((root / REVIEW_ROOT).glob("*/reviews.json")):
            owner = path.relative_to(root)
            for record in read_json(root, owner)["records"]:
                for image in review_images(record):
                    add(
                        (development / source_path(image)).as_posix(),
                        "Workbench comparison witness",
                        owner,
                    )

    if archive_catalog is None:
        archive_catalog = read_json(root, ARCHIVES)
    for archive, record in archive_catalog.items():
        if "checksumList" in record:
            checksums = record["checksumList"]["path"]
            add(checksums, f"Archive membership checksums · {archive}", ARCHIVES)
            for path in checksum_members(root, record):
                add(path, f"Declared recovery member · {archive}", checksums)
            for path in record.get("mediaBytes", {}):
                add(path, "Private film recovery", ARCHIVES)
        elif is_review_archive(record):
            claims = review_archive_members(root, archive, record)
            manifest = member_manifest_pin(record)["path"]
            add(manifest, f"Archive review manifest · {archive}", ARCHIVES)
            for claim in claims.values():
                add(claim["path"], f"Declared recovery member · {archive}", manifest)
        elif "membersManifest" in record:
            manifest = record["membersManifest"]["path"]
            add(manifest, f"Archive member manifest · {archive}", ARCHIVES)
            for path in collection_members(root, archive, record):
                add(path, f"Declared recovery member · {archive}", manifest)
        else:
            gaps.append(
                f"{archive} lists members inside its ZIP. That member list was not inspected."
            )

    return {path: sorted(matches[path]) for path in wanted}, gaps


def print_explanation(root, paths):
    records, gaps = explain(root, paths)
    for path, reasons in records.items():
        print(path)
        for reason, owner in reasons:
            print(f"  {reason} ({owner})")
        if not reasons:
            print("  No reference found in the inspected sources.")
    for gap in gaps:
        print(f"  Coverage gap: {gap}")
    print(
        "External consumers, dynamic references and archive availability need separate checks. "
        "An empty result does not establish that a path can be deleted."
    )
