"""Refresh the local ultrasound review from an exact packed player and current review owners."""

import argparse
import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

from med_assets.artifacts import verify_bytes
from med_assets.copy_tree import copy_tree
from med_assets.ultrasound_review import RUBRIC_PATH
from survey_chapter_assets import (
    apply_release_dispositions,
    check_release_files,
    inventory,
    metadata_gate,
    standalone_sweeps,
)

from assetkit.sweep_loads import SweepLoadBudgets
from assetkit.ultrasound import read_gallery_references
from sites.workbench.checkpoint import (
    WAVE_LOCK,
    changed_build_inputs,
    committed_checkpoint,
)
from sites.workbench.serve import BUILD_NAME, OUTPUT, staging_server
from sites.workbench.ultrasound.snapshot import (
    SnapshotRelease,
    project_snapshot,
    project_worked_overlay,
)

SITE = Path(__file__).resolve().parent
REPO = SITE.parents[1]
ULTRASOUND = SITE / "ultrasound"
STUDY = REPO / "experiments/ultrasound-sweep"
PLAYER_CACHE = ".player-cache"


class InvalidPortablePlayer(ValueError):
    """The materialized player failed its release preflight."""


def declaration(path):
    prefix = "const abdomenTours = "
    raw = path.read_text().strip()
    if not raw.startswith(prefix) or not raw.endswith(";"):
        raise ValueError(f"Invalid player declaration: {path}")
    return json.loads(raw[len(prefix) : -1])


def local_references(player):
    from assemble_tours import reference_sources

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
            raw = (STUDY / "research/acquired/gallbladder-short.webp").read_bytes()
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
    from asset_qualification import write_asset_inventory
    from case_library import FAMILIES, ROOT, load_cases
    from exam_tours import evidence_index
    from gallery_reference_sources import write_gallery_donors
    from survey_exemplars import configure

    checkpoint = committed_checkpoint(REPO)
    raw_lock = (REPO / WAVE_LOCK).read_bytes()
    if sha256(raw_lock).hexdigest() != checkpoint["sha256"]:
        raise ValueError("Wave 5 checkpoint has uncommitted changes")
    lock = json.loads(raw_lock)
    worked = player / "worked"
    canonical_worked = (worked / "composed-tour/worked-slicer-tour.js").is_file()
    budgets = SweepLoadBudgets.read(REPO, required=True)
    registry, catalog, pinned, gate = metadata_gate(
        lock, None, hydrated=True, load_budgets=budgets, canonical_worked=canonical_worked,
    )
    try:
        check_release_files(
            player,
            release / "manifest.json",
            release_identity,
            catalog,
            lock["standaloneReleaseFilesSha256"],
            load_budgets=budgets,
        )
    except (OSError, ValueError) as error:
        raise InvalidPortablePlayer(str(error)) from error
    tours = standalone_sweeps(player)
    worked_tours = declaration(worked / "abdomen-tours.js")
    grouped = load_cases(ROOT)
    evidence = evidence_index(ROOT, grouped, FAMILIES)
    configure(worked, worked_tours, evidence)
    shutil.copytree(ULTRASOUND / "frontend", player / "development")
    shutil.copytree(
        STUDY / "development/illustrations",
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
    draft = json.loads((generated / "asset-inventory.json").read_text())
    shutil.rmtree(generated)
    rows, _ = inventory(player, registry=registry)
    apply_release_dispositions(rows, pinned, lock, gate)
    routes = json.loads((release / "manifest.json").read_text())["routes"]
    manifest, snapshot_inputs = project_snapshot(
        REPO,
        player,
        draft=draft,
        worked_tours=worked_tours,
        standalone_tours=tours,
        rows=rows,
        release=SnapshotRelease(
            registry=registry,
            catalog=catalog,
            gate=gate,
            routes=routes,
            canonical_worked=canonical_worked,
        ),
    )
    modified_inputs = changed_build_inputs(REPO, asset_inputs | snapshot_inputs | {RUBRIC_PATH})
    manifest["preview"] = dict(
        revision=revision,
        modified=bool(modified_inputs),
        modifiedInputs=modified_inputs,
        manifestSha256=release_identity,
        checkpoint=checkpoint,
    )
    return manifest


def prune_builds(output, current, previous):
    """Retain the current player, its immediate rollback and explicitly linked builds."""
    entries = list(output.iterdir())
    retained = {current, previous}
    for entry in entries:
        if entry.name == PLAYER_CACHE:
            continue
        if entry.is_symlink():
            links = (entry,)
        elif entry.is_dir() and not BUILD_NAME.fullmatch(entry.name):
            links = (path for path in entry.rglob("*") if path.is_symlink())
        else:
            continue
        for link in links:
            target = link.resolve()
            if target.is_relative_to(output) and target != output:
                retained.add(output / target.relative_to(output).parts[0])

    for entry in entries:
        if (
            entry not in retained
            and BUILD_NAME.fullmatch(entry.name)
            and not entry.is_symlink()
            and (entry / "source.json").is_file()
            and (entry / "portable/ultrasound-player").is_dir()
        ):
            shutil.rmtree(entry)


def gallery_player(release, digest, destination=None):
    command = "verify" if destination is None else "export"
    args = ["node", str(REPO / "transport/tools/gallery_release.mjs"), command,
            str(release), "--manifest-sha256", digest]
    if destination is not None:
        args.extend(["--output", str(destination)])
    subprocess.run(args, check=True)


def clone_cached_player(source, exported):
    if not source.is_dir() or source.is_symlink():
        raise InvalidPortablePlayer("Missing or linked cached Gallery player")
    try:
        copy_tree(source, exported, symlinks=True)
    except (OSError, subprocess.CalledProcessError) as error:
        raise InvalidPortablePlayer(str(error)) from error
    if any(path.is_symlink() for path in exported.rglob("*")):
        raise InvalidPortablePlayer("Linked file in the cached Gallery player")


def prepare_player(release, digest, stage, cache):
    exported = stage / "portable"
    player = exported / "ultrasound-player"
    if cache is None:
        gallery_player(release, digest, exported)
        return assemble(player, release, digest)

    stamp = cache / "manifest-sha256"
    try:
        cached_digest = stamp.read_text().strip() if stamp.is_file() and not stamp.is_symlink() else None
    except (OSError, UnicodeError):
        cached_digest = None
    if cached_digest == digest:
        gallery_player(release, digest)
        try:
            clone_cached_player(cache / "portable", exported)
            return assemble(player, release, digest)
        except InvalidPortablePlayer as error:
            print(f"Re-exporting the Gallery player after cache reuse failed: {error}", file=sys.stderr)
            if exported.exists():
                shutil.rmtree(exported)

    seed = stage / "player-seed"
    seed.mkdir()
    gallery_player(release, digest, seed / "portable")
    (seed / "manifest-sha256").write_text(digest + "\n")
    copy_tree(seed / "portable", exported, symlinks=True)
    return assemble(player, release, digest)


def refresh(release, digest, output, *, worked_overlay=None):
    output.mkdir(parents=True, exist_ok=True)
    current = output / "current"
    if current.exists() and not current.is_symlink():
        raise ValueError(f"Expected a managed preview link at {current}")
    previous = current.resolve().parent.parent if current.is_symlink() else None
    stage = Path(tempfile.mkdtemp(prefix="build-", dir=output))
    exported = stage / "portable"
    player = exported / "ultrasound-player"
    cache_path = output / PLAYER_CACHE
    cache = cache_path if sys.platform == "darwin" and not cache_path.is_symlink() and (
        not cache_path.exists() or cache_path.is_dir()
    ) else None
    try:
        overlay = project_worked_overlay(worked_overlay, digest) if worked_overlay is not None else None
        manifest = prepare_player(release, digest, stage, cache)
        if overlay is not None:
            manifest["workedOverlay"] = overlay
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
        (player / "development/asset-inventory.json").write_text(
            json.dumps(manifest, separators=(",", ":")) + "\n"
        )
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
        seed = stage / "player-seed"
        if cache is not None and seed.is_dir():
            if cache.exists():
                retired = stage / "retired-player-seed"
                cache.rename(retired)
                shutil.rmtree(retired)
            seed.rename(cache)
        os.replace(link, current)
    except BaseException:
        if current.resolve() != player:
            shutil.rmtree(stage)
        raise
    # The CLI holds refresh.lock across publication and pruning, excluding other stages.
    try:
        prune_builds(output, stage, previous)
    except (OSError, RuntimeError) as exc:
        print(f"Workbench refreshed, but superseded builds could not be pruned: {exc}", file=sys.stderr)
    print(f"Ready at {current}. {len(manifest['reviews'])} review packages. Player {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", nargs="?", type=Path, help="Packed Gallery release directory")
    parser.add_argument("--manifest-sha256", help="Expected packed manifest identity")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--worked-overlay", type=Path, help="Opt-in Worked overlay receipt for Coverage")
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
            refresh(Path(saved["release"]), saved["manifestSha256"], args.output.resolve(),
                    worked_overlay=args.worked_overlay)
        elif args.release and args.manifest_sha256:
            refresh(args.release.resolve(), args.manifest_sha256, args.output.resolve(),
                    worked_overlay=args.worked_overlay)
        else:
            parser.error("Supply both RELEASE and --manifest-sha256 to select a new player")
