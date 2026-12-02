"""Refresh the local ultrasound review from an exact packed player and current review owners."""

import argparse
import fcntl
import json
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from assemble_tours import reference_sources
from asset_qualification import HERE, write_asset_inventory
from case_library import FAMILIES, ROOT, load_cases
from exam_tours import evidence_index
from gallery_reference_sources import write_gallery_donors
from med_assets.artifacts import verify_bytes
from med_assets.ultrasound_review import RUBRIC_PATH
from survey_chapter_assets import (
    WAVES,
    apply_release_dispositions,
    check_release_files,
    fully_pinned_worked_chapters,
    inventory,
    metadata_gate,
    scene_file,
    standalone_sweeps,
)
from survey_exemplars import configure

from assetkit.sweep_loads import SweepLoadBudgets
from assetkit.ultrasound import read_gallery_references
from sites.workbench.checkpoint import (
    WAVE_LOCK,
    changed_build_inputs,
    committed_checkpoint,
)
from sites.workbench.serve import OUTPUT, staging_server
from sites.workbench.ultrasound.snapshot import (
    project_assets,
    project_coverage,
    project_review,
)

SITE = Path(__file__).resolve().parent
REPO = SITE.parents[1]
ULTRASOUND = SITE / "ultrasound"


def declaration(path):
    prefix = "const abdomenTours = "
    raw = path.read_text().strip()
    if not raw.startswith(prefix) or not raw.endswith(";"):
        raise ValueError(f"Invalid player declaration: {path}")
    return json.loads(raw[len(prefix) : -1])


def governed_exports(tours, hashes, registry, documents):
    exports = {}
    for tour in tours:
        for part, pin in tour.get("sceneAssets", {}).items():
            key = f"{pin['asset']}@{pin['revision']}:{pin['export']}"
            resolved = registry.resolve_export(pin["asset"], pin["revision"], pin["export"])
            if not resolved or resolved[2].sha256 != hashes[tour["id"]].get(part):
                raise ValueError(f"{tour['id']}/{part}: delivered geometry differs from {key}")
            if key in exports:
                continue
            asset, revision, export = resolved
            path = asset.source_manifest
            if path not in documents:
                documents[path] = json.loads((HERE.parents[1] / path).read_text())
            native = next(r for r in documents[path]["revisions"] if r["revisionId"] == revision.id)
            frame = export.frame or revision.frame
            exports[key] = dict(
                asset=asset.id,
                title=asset.title,
                record=path,
                revision=revision.id,
                export=export.id,
                sha256=export.sha256,
                bytes=export.bytes,
                triangles=export.triangles,
                sourceIds=native.get("sourceIds", []),
                license=revision.provenance.license,
                frame=frame.to_dict() if frame else None,
            )
    return exports


def sweep_hashes(root, tours):
    return {
        t["id"]: {
            part: sha256(scene_file(root, t, part).read_bytes()).hexdigest()
            for part in ["torso", *(p["id"] for p in t["parts"])]
        }
        for t in tours
    }


def local_references(player):
    # Development has local rights-cleared comparisons which public playback omits.
    refs, files, _ = reference_sources(
        [
            "thyroid.json",
            "carotid.json",
            "breast.json",
            "axilla.json",
            "early-pregnancy.json",
            "pregnancy.json",
            "gestational.json",
            "aortic-screening.json",
        ]
    )
    for name, path in files.items():
        target = player / "development" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    for ref in refs.values():
        if ref["path"] in files:
            ref["path"] = "development/" + ref["path"]
    for key in ("gallbladder-12", "gallbladder-48"):
        ref = refs[key]
        target = player / "worked" / ref["path"]
        if not target.is_file():
            target = player / "development/references" / (key + ".webp")
            raw = (HERE / "research/acquired/gallbladder-short.webp").read_bytes()
            verify_bytes(
                raw,
                dict(
                    path="gallbladder-short.webp",
                    bytes=65476,
                    sha256="74cf4ccefe89fbe4d93f998fdd0f7aff6620515d96dcf9e40a7fc66a57ce1c60",
                ),
            )
            if key != "gallbladder-48":
                raise ValueError("Missing long-axis comparison in Worked playback")
            target.write_bytes(raw)
        ref["path"] = target.relative_to(player).as_posix()
        if not target.is_file():
            raise ValueError("Missing acquired reference: " + key)
    (player / "development/references.js").write_text(
        "const abdomenReferences = " + json.dumps(refs) + ";"
    )
    page = player / "development/index.html"
    page.write_text(page.read_text().replace('src="../references.js"', 'src="references.js"'))


def capture_motion(player, previous, digest, url):
    clips = player / "development/clips"
    old = previous / "development/clips"
    receipt = old / "receipt.json"
    recipe = sha256((ULTRASOUND / "capture_motion.mjs").read_bytes()).hexdigest()
    ids = [tour["id"] for tour in standalone_sweeps(player)]
    names = [f"{key}.{ext}" for key in ids for ext in ("mp4", "webp")]
    if receipt.is_file():
        record = json.loads(receipt.read_text())
        if (
            record.get("manifest") == digest
            and record.get("recipe") == recipe
            and set(record["files"]) == set(names)
        ):
            clips.mkdir()
            for name in names:
                raw = (old / name).read_bytes()
                if sha256(raw).hexdigest() != record["files"][name]:
                    raise ValueError("Corrupt retained motion capture: " + name)
                (clips / name).write_bytes(raw)
            shutil.copyfile(receipt, clips / "receipt.json")
            return
    subprocess.run(
        ["node", str(ULTRASOUND / "capture_motion.mjs"), url + "index.html", str(clips)], check=True
    )
    identities = {name: sha256((clips / name).read_bytes()).hexdigest() for name in names}
    (clips / "receipt.json").write_text(
        json.dumps(dict(manifest=digest, recipe=recipe, files=identities))
    )


def annotate_gallery_donor_refs(player):
    """Attach Development's native export identity to each emitted donor row."""
    refs = {
        donor.runtime_case: donor.ref.model_dump(by_alias=True)
        for donor in read_gallery_references(REPO).donors
    }
    path = player / "development/gallery-donors.json"
    rows = json.loads(path.read_text())
    for index, row in enumerate(rows):
        enriched = {}
        for key, value in row.items():
            enriched[key] = value
            if key == "assetRevision":
                enriched["exportRef"] = refs[row["case"]]
        rows[index] = enriched
    path.write_text(json.dumps(rows, indent=2) + "\n")
    return {ref["record"] for ref in refs.values()}


def assemble(player, release, release_identity):
    checkpoint = committed_checkpoint(REPO)
    raw_lock = (REPO / WAVE_LOCK).read_bytes()
    if sha256(raw_lock).hexdigest() != checkpoint["sha256"]:
        raise ValueError("Wave 5 checkpoint has uncommitted changes")
    lock = json.loads(raw_lock)
    registry, catalog, pinned, gate = metadata_gate(lock, None, hydrated=True)
    check_release_files(
        player,
        release / "manifest.json",
        release_identity,
        catalog,
        lock["standaloneReleaseFilesSha256"],
        load_budgets=SweepLoadBudgets.read(REPO, required=True),
    )
    tours = standalone_sweeps(player)
    worked = player / "worked"
    worked_tours = declaration(worked / "abdomen-tours.js")
    grouped = load_cases(ROOT)
    evidence = evidence_index(ROOT, grouped, FAMILIES)
    configure(worked, worked_tours, evidence)
    shutil.copytree(ULTRASOUND / "frontend", player / "development")
    shutil.copytree(
        HERE / "development/illustrations",
        player / "development/illustrations",
        ignore=shutil.ignore_patterns("*.md"),
    )
    local_references(player)
    write_gallery_donors(player)
    asset_inputs = annotate_gallery_donor_refs(player)
    revision = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], cwd=REPO, text=True
    ).strip()
    write_asset_inventory(worked, grouped, FAMILIES, evidence, worked_tours)
    generated = worked / "development"
    target = player / "development"
    for name in ("asset-reviews", "asset-rubric.md"):
        (generated / name).rename(target / name)
    manifest = json.loads((generated / "asset-inventory.json").read_text())
    shutil.rmtree(generated)
    documents = {}
    exports = governed_exports(worked_tours, manifest["sweepHashes"], registry, documents)
    frozen_hashes = manifest["sweepHashes"]
    manifest["sweepHashes"] = sweep_hashes(player, tours)
    # Identify a shared source slot across the two players only when its exact body agrees.
    active = {tour["id"]: tour for tour in tours}
    for tour in worked_tours:
        for part, pin in active[tour["id"]].get("sceneAssets", {}).items():
            if frozen_hashes[tour["id"]].get(part) == manifest["sweepHashes"][tour["id"]][part]:
                tour.setdefault("matchedStandaloneExports", {})[part] = pin
    exports.update(governed_exports(tours, manifest["sweepHashes"], registry, documents))
    rows, _ = inventory(player, registry=registry)
    apply_release_dispositions(rows, pinned, lock, gate)
    visits = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row["surface"] == "worked":
            visits[row["unit"]][row["chapter"]].append(row)
    manifest["workedCoverage"] = {
        visit: {
            chapter: dict(
                primary=sum(
                    bool(r["assetkit_ref"]) and r["assetkit_relation"] != "unmigrated-gap"
                    for r in parts
                    if r["role"] == "primary-3d"
                ),
                companion=sum(r["assetkit_relation"] == "companion-only" for r in parts),
                fullyPinned=bool(fully_pinned_worked_chapters(parts)),
                gaps=sum(
                    r["assetkit_relation"] == "unmigrated-gap"
                    for r in parts
                    if r["role"] in ("primary-3d", "section-input")
                ),
            )
            for chapter, parts in chapters.items()
        }
        for visit, chapters in visits.items()
    }
    routes = json.loads((release / "manifest.json").read_text())["routes"]
    release_files = {
        path.removeprefix("/ultrasound-player/"): identity for path, identity in routes.items()
    }
    review = project_review(player, tours, manifest, release_files)
    manifest["reviewSnapshot"] = review
    manifest["coverage"] = project_coverage(rows, manifest["cases"], gate, WAVES)
    manifest["declaredAssets"], catalog_inputs = project_assets(
        rows, manifest["cases"], review, registry, REPO, target
    )
    asset_inputs.update(catalog_inputs, (export["record"] for export in exports.values()))
    modified_inputs = changed_build_inputs(REPO, asset_inputs | {RUBRIC_PATH})
    manifest.update(
        workedRoot="worked/",
        workedSweeps=worked_tours,
        exports=exports,
        exceptions=gate["approvedExceptions"],
        preview=dict(
            revision=revision,
            modified=bool(modified_inputs),
            modifiedInputs=modified_inputs,
            manifestSha256=release_identity,
            checkpoint=checkpoint,
        ),
    )
    (target / "asset-inventory.json").write_text(json.dumps(manifest, separators=(",", ":")) + "\n")
    expected = catalog["chapterMeshBindings"]
    bound = {
        case: {
            chapter: {part: row["chapterSha256"] for part, row in parts.items()}
            for chapter, parts in chapters.items()
        }
        for case, chapters in manifest["chapterMeshBindings"].items()
    }
    if expected != bound:
        raise ValueError("Worked chapter fingerprints differ from the frozen Gallery catalog")
    return manifest


def refresh(release, digest, output):
    output.mkdir(parents=True, exist_ok=True)
    current = output / "current"
    if current.exists() and not current.is_symlink():
        raise ValueError(f"Expected a managed preview link at {current}")
    stage = Path(tempfile.mkdtemp(prefix="build-", dir=output))
    try:
        exported = stage / "portable"
        subprocess.run(
            [
                "node",
                str(REPO / "transport/tools/gallery_release.mjs"),
                "export",
                str(release),
                "--manifest-sha256",
                digest,
                "--output",
                str(exported),
            ],
            check=True,
        )
        player = exported / "ultrasound-player"
        manifest = assemble(player, release, digest)
        # configure() reconstructs chapter declarations. Confirm every served Worked byte
        # still belongs to this release before replacing the link used by the server.
        routes = json.loads((release / "manifest.json").read_text())["routes"]
        for route, identity in routes.items():
            if route.startswith("/ultrasound-player/worked/"):
                file = exported / route.lstrip("/")
                if route.endswith("/"):
                    file = file / "index.html"
                if sha256(file.read_bytes()).hexdigest() != identity["sha256"]:
                    raise ValueError(f"Worked playback changed: {route}")
        (stage / "source.json").write_text(
            json.dumps(
                dict(
                    release=str(release),
                    manifestSha256=digest,
                    revision=manifest["preview"]["revision"],
                    modifiedInputs=manifest["preview"]["modifiedInputs"],
                    checkpoint=manifest["preview"]["checkpoint"],
                )
            )
        )
        with staging_server(output, player) as url:
            capture_motion(player, current, digest, url)
            for test in ("review.mjs", "playback.mjs"):
                subprocess.run(["node", str(SITE / "tests" / test), url], check=True)
        link = stage / "next"
        link.symlink_to(player.relative_to(output))
        os.replace(link, current)
    except BaseException:
        shutil.rmtree(stage)
        raise
    print(f"Ready at {current}. {len(manifest['reviews'])} review packages. Player {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", nargs="?", type=Path, help="Packed Gallery release directory")
    parser.add_argument("--manifest-sha256", help="Expected packed manifest identity")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "refresh.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.release is None and args.manifest_sha256 is None:
            receipt = (args.output / "current").resolve().parents[1] / "source.json"
            if not receipt.is_file():
                parser.error(
                    "First refresh needs RELEASE and --manifest-sha256 from its verified receipt"
                )
            saved = json.loads(receipt.read_text())
            refresh(Path(saved["release"]), saved["manifestSha256"], args.output.resolve())
        elif args.release and args.manifest_sha256:
            refresh(args.release.resolve(), args.manifest_sha256, args.output.resolve())
        else:
            parser.error("Supply both RELEASE and --manifest-sha256 to select a new player")
