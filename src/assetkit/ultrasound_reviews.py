"""Read exact mesh and recipe reviews from the ultrasound workbench."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Any

from med_assets.artifacts import repo_file, unique_keys
from med_assets.ultrasound import (
    AXES,
    MAX_AXIS_SCORE,
    recipe_hashes,
    review_images,
    validate_reviews,
)
from med_assets.ultrasound.review_archives import ReviewArchives

from .blobs import HEX64, safe_path, verify
from .errors import AssetKitError
from .evidence import ReviewImage
from .evidence import UltrasoundReview as UltrasoundReview
from .registry import RecordExportRef

if TYPE_CHECKING:
    from .registry import Asset, AssetRegistry, Export, Revision

SWEEP_ROOT = "experiments/ultrasound-sweep"
REVIEW_ROOT = f"{SWEEP_ROOT}/development/asset-reviews"
ECHO_CASES = f"{SWEEP_ROOT}/cases/echo/cases.json"
LIVER_REVIEW_ID = "ultrasound:sweep:liver:liver"
ECHO_REVIEW_ID = "ultrasound:case:echo-aortic-stenosis:psax-av-section:aortic-valve-cusp-1"


def _read_json(path: Path) -> Any:
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def _select(records, source: str, case: str, chapter: str | None, part: str):
    matches = [
        record
        for record in records
        if (record.get("source"), record.get("case"), record.get("chapter"), record.get("part"))
        == (source, case, chapter, part)
    ]
    if len(matches) > 1:
        raise AssetKitError(f"Ambiguous ultrasound review for {case} / {chapter} / {part}")
    return matches[0] if matches else None


def _review_fields(repo: Path, path: Path, package, record) -> dict[str, Any]:
    scores = record.get("scores", {})
    score_evidence = record.get("scoreEvidence", {})
    complete = scores.keys() == AXES and all(value is not None for value in scores.values())
    images = tuple(
        ReviewImage(
            path=(path.parents[2] / image).relative_to(repo).as_posix(),
            sha256=package["evidenceSha256"][
                (path.parents[2] / image).relative_to(path.parent).as_posix()
            ],
        )
        for image in review_images(record)
    )
    return dict(
        owner_path=path.relative_to(repo).as_posix(),
        case=record["case"],
        chapter=record.get("chapter"),
        part=record["part"],
        task=record["task"],
        reviewer=record["reviewer"],
        reviewed_on=record["reviewedOn"],
        reviewed_revision=record["revision"],
        rubric=record["rubric"],
        rubric_sha256=package["rubricHash"],
        scores=scores,
        score_evidence=score_evidence,
        score_total=sum(scores.values()) if complete else None,
        score_maximum=len(AXES) * MAX_AXIS_SCORE if complete else None,
        scope="Retained ultrasound workbench evidence for the stated task.",
        limits=(record["note"],) if record.get("note") else (),
        images=images,
    )


def _mesh_review_id(record) -> str:
    return ":".join(
        field
        for field in (
            "ultrasound",
            record["source"],
            record["case"],
            record.get("chapter"),
            record["part"],
        )
        if field
    )


def _mesh_review(
    repo: Path, path: Path, package, record, match: tuple[Asset, Revision, Export]
) -> UltrasoundReview | None:
    asset, revision, export = match
    mesh_hash = record["meshSha256"]
    owner = asset.source_manifest
    if owner is None or export.bytes is None:
        return None
    ref = RecordExportRef(asset=asset.id, revision=revision.id, export=export.id, record=owner)
    export_key = f"{ref.asset}@{ref.revision}:{ref.export}"
    if "@" in record["revision"] and record["revision"] != export_key:
        return None
    review_id = _mesh_review_id(record)
    binding_owner = path.relative_to(repo).as_posix()
    blob = verify(repo, export.path, mesh_hash, export.bytes)
    if blob.status not in ("verified", "pointer-match"):
        return None
    return UltrasoundReview(
        **_review_fields(repo, path, package, record),
        id=review_id,
        kind="mesh",
        binding_status="verified" if blob.status == "verified" else "recorded",
        binding_owner=binding_owner,
        export_ref=ref,
        export_path=export.path,
        mesh_sha256=mesh_hash,
        chapter_sha256=record.get("chapterSha256"),
    )


def _verify_echo_delivery(delivery: Path, package, record) -> None:
    manifest = _read_json(repo_file(delivery, "development/asset-inventory.json"))
    rubric = repo_file(delivery, "development/asset-rubric.md")
    if (
        manifest.get("version") != 1
        or manifest.get("rubricHash") != package["rubricHash"]
        or sha256(rubric.read_bytes()).hexdigest() != package["rubricHash"]
    ):
        raise AssetKitError("Supplied ultrasound delivery has a different workbench rubric")
    rows = [row for row in manifest["cases"] if row.get("owner") == "echo"]
    matches = [
        row
        for row in rows
        if row.get("id") == record["case"]
        and row.get("family") == "echo"
        and row["record"].get("id") == record["case"]
        and row["record"].get("family") == "echo"
    ]
    if len(matches) != 1 or not any(
        chapter["id"] == record["chapter"] for chapter in matches[0]["chapters"]
    ):
        raise AssetKitError("Supplied ultrasound delivery lacks the reviewed echo case and chapter")
    digest = recipe_hashes(delivery, {"echo"}, rows, rubric=rubric)["echo"]
    if digest != package["recipeHash"] or manifest["recipeHashes"].get("echo") != digest:
        raise AssetKitError("Supplied ultrasound delivery differs from the reviewed echo recipe")


def _echo_review(repo: Path, path: Path, package, delivery: Path | None) -> UltrasoundReview | None:
    record = _select(
        package["records"], "case", "echo-aortic-stenosis", "psax-av-section", "Aortic valve cusp 1"
    )
    if record is None:
        return None
    cases = safe_path(repo, ECHO_CASES)
    if not cases.is_file() or not any(
        row.get("id") == record["case"] and row.get("family") == "echo" for row in _read_json(cases)
    ):
        return None
    if delivery is not None:
        _verify_echo_delivery(delivery, package, record)
    return UltrasoundReview(
        **_review_fields(repo, path, package, record),
        id=ECHO_REVIEW_ID,
        kind="recipe",
        binding_status="verified" if delivery is not None else "recorded",
        binding_owner=ECHO_CASES,
        recipe_sha256=package["recipeHash"],
    )


def load_ultrasound_reviews(
    repo: Path,
    registry: AssetRegistry,
    *,
    delivery: Path | None = None,
    target: str | None = None,
    exports: Iterable[tuple[Asset, Revision, Export]] | None = None,
) -> tuple[UltrasoundReview, ...]:
    """Project exact evidence, optionally restricted to the exports being inspected."""
    repo = repo.resolve()
    by_digest = defaultdict(list)
    if target != ECHO_REVIEW_ID:
        for asset, revision, export in registry.iter_exports() if exports is None else exports:
            owner = asset.source_manifest
            if (
                owner
                and Path(owner).name == "asset.record.json"
                and export.format == "mesh"
                and export.sha256
            ):
                by_digest[export.sha256].append((asset, revision, export))

    include_echo = exports is None and target in (None, ECHO_REVIEW_ID)
    if not by_digest and not include_echo:
        return ()
    root = safe_path(repo, REVIEW_ROOT)
    echo_path = root / "echo/reviews.json"
    paths = sorted(root.glob("*/reviews.json")) if by_digest else []
    if include_echo and not by_digest and echo_path.is_file():
        paths.append(echo_path)

    try:
        archives = ReviewArchives.read(repo)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise AssetKitError(f"Invalid ultrasound review archive metadata: {exc}") from exc
    reviews = []
    echo = None
    for path in paths:
        relative = path.relative_to(repo).as_posix()
        path = safe_path(repo, relative)
        try:
            read_echo = path == echo_path and include_echo
            if not read_echo and not any(
                record.get("meshSha256") in by_digest
                and (target is None or _mesh_review_id(record) == target)
                for record in _read_json(path)["records"]
            ):
                continue
            package = validate_reviews(path, allow_lfs_pointers=True, archives=archives)
            if not HEX64.fullmatch(package["rubricHash"]):
                raise ValueError("Invalid workbench rubric identity")
            for record in package["records"]:
                meshes = by_digest.get(record.get("meshSha256"), ())
                if not meshes or (target is not None and _mesh_review_id(record) != target):
                    continue
                for match in meshes:
                    review = _mesh_review(repo, path, package, record, match)
                    if review is not None:
                        reviews.append(review)
            if read_echo:
                if not HEX64.fullmatch(package["recipeHash"]):
                    raise ValueError("Invalid workbench recipe identity")
                echo = _echo_review(repo, path, package, delivery)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            raise AssetKitError(f"Invalid ultrasound workbench review {relative}: {exc}") from exc
    if echo is not None:
        reviews.append(echo)
    return tuple(reviews)
