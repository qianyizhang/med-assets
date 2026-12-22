"""Read exact mesh reviews from the ultrasound workbench."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from med_assets.artifacts import unique_keys
from med_assets.ultrasound import (
    AXES,
    MAX_AXIS_SCORE,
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
LIVER_REVIEW_ID = "ultrasound:sweep:liver:liver"


def _read_json(path: Path) -> Any:
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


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


def load_ultrasound_reviews(
    repo: Path,
    registry: AssetRegistry,
    *,
    target: str | None = None,
    exports: Iterable[tuple[Asset, Revision, Export]] | None = None,
) -> tuple[UltrasoundReview, ...]:
    """Project exact evidence, optionally restricted to the exports being inspected."""
    repo = repo.resolve()
    by_digest = defaultdict(list)
    for asset, revision, export in registry.iter_exports() if exports is None else exports:
        owner = asset.source_manifest
        if (
            owner
            and Path(owner).name == "asset.record.json"
            and export.format == "mesh"
            and export.sha256
        ):
            by_digest[export.sha256].append((asset, revision, export))

    if not by_digest:
        return ()
    root = safe_path(repo, REVIEW_ROOT)
    try:
        archives = ReviewArchives.read(repo)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise AssetKitError(f"Invalid ultrasound review archive metadata: {exc}") from exc
    reviews = []
    for path in sorted(root.glob("*/reviews.json")):
        relative = path.relative_to(repo).as_posix()
        path = safe_path(repo, relative)
        try:
            if not any(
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
        except (ValueError, OSError, KeyError, TypeError) as exc:
            raise AssetKitError(f"Invalid ultrasound workbench review {relative}: {exc}") from exc
    return tuple(reviews)
