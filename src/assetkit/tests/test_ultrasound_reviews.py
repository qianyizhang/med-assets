from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from assetkit import AssetKitError, AssetRegistry
from assetkit.ultrasound_reviews import (
    LIVER_REVIEW_ID,
    REVIEW_ROOT,
    load_ultrasound_reviews,
)
from med_assets.artifacts import declared_identity
from med_assets.ultrasound import (
    RUBRIC_PATH,
    validate_reviews,
)
from med_assets.ultrasound.review_archives import COLLECTIONS

REPO = Path(__file__).resolve().parents[3]
LIVER_RECORD = "models/liver_s1233/asset.record.json"
LIVER_MESH = "models/liver_s1233/exports/r02/liver.mesh"
LIVER_HASH = "711014c7f2fe14381640a98abe46155fa2fec541bab773ab10c9d72370ecb9a1"
KIDNEY_FOLDER = f"{REVIEW_ROOT}/kidney-wave-1b"
KIDNEY_RECORD = "models/kidney_right_s1233/asset.record.json"
KIDNEY_MESH = "models/kidney_right_s1233/exports/r01/kidney-right.mesh"
KIDNEY_REVIEW_ID = "ultrasound:case:abdomen-survey:abd-right-kidney:kidney_right"
RUBRIC_HASH = "a38e552869511cd5bceacaa5ea4456f4d0530e58e7dce2bc6855587a98b0e684"


def test_reads_current_workbench_reviews_without_generated_delivery() -> None:
    registry = AssetRegistry.load_records(REPO, (LIVER_RECORD,))
    by_id = {review.id: review for review in load_ultrasound_reviews(REPO, registry)}
    liver = by_id[LIVER_REVIEW_ID]
    assert liver.id == LIVER_REVIEW_ID
    assert liver.owner_path == f"{REVIEW_ROOT}/adult-standalone-orientation-wave-5a/reviews.json"
    assert liver.binding_owner == liver.owner_path
    assert liver.export_ref is not None
    assert liver.export_ref.record == LIVER_RECORD
    assert liver.export_ref.revision == "r02"
    assert liver.export_ref.export == "liver"
    assert liver.export_path == LIVER_MESH
    assert liver.mesh_sha256 == LIVER_HASH
    assert (liver.case, liver.chapter, liver.part) == ("liver", None, "liver")
    assert liver.score_total == 12 and liver.score_maximum == 16
    assert liver.scores == {"fidelity": 3, "form": 3, "readability": 3, "economy": 3}
    assert "frame 48" in liver.task
    assert liver.rubric == RUBRIC_PATH
    assert load_ultrasound_reviews(REPO, registry, target=LIVER_REVIEW_ID) == (liver,)
    assert liver.rubric_sha256 == RUBRIC_HASH
    assert all("liver-" in image.path for image in liver.images)


def test_discovers_native_mesh_reviews_in_multiple_packages() -> None:
    registry = AssetRegistry.load_records(REPO, (LIVER_RECORD, KIDNEY_RECORD))
    reviews = {review.id: review for review in load_ultrasound_reviews(REPO, registry)}
    chapter_id = "ultrasound:case:abdomen-survey:abd-liver:liver"
    context_id = "ultrasound:sweep:gallbladder:liver"
    context_uses = {f"ultrasound:sweep:{sweep}:liver": sweep for sweep in ("ivc", "portal-vein")}
    renal_uses = {
        "ultrasound:sweep:kidney-right:liver": LIVER_RECORD,
        "ultrasound:sweep:kidney-right:kidney_right": KIDNEY_RECORD,
    }
    companion_uses = {
        f"ultrasound:case:abdomen-renal-obstruction:{chapter}:kidney-cortex-shell"
        for chapter in ("renal-right-hydro", "renal-right-hydro-trans", "renal-right-postvoid")
    }
    assert set(reviews) == {
        KIDNEY_REVIEW_ID,
        LIVER_REVIEW_ID,
        chapter_id,
        context_id,
        *context_uses,
        *renal_uses,
        *companion_uses,
    }
    ref = reviews[chapter_id].export_ref
    assert ref is not None and ref.revision == "r02"
    assert reviews[chapter_id].chapter_sha256
    context = reviews[context_id]
    assert (context.case, context.chapter, context.part) == ("gallbladder", None, "liver")
    ref = context.export_ref
    assert ref is not None and (ref.record, ref.revision, ref.export) == (
        LIVER_RECORD,
        "r02",
        "liver",
    )
    assert context.owner_path == f"{REVIEW_ROOT}/hepatobiliary-context-wave-5a/reviews.json"
    for review_id, sweep in context_uses.items():
        review = reviews[review_id]
        assert (review.case, review.chapter, review.part) == (sweep, None, "liver")
        assert review.export_ref == ref and review.mesh_sha256 == context.mesh_sha256
        assert review.binding_status == context.binding_status
        assert review.owner_path == f"{REVIEW_ROOT}/liver-context-wave-5a/reviews.json"
        assert review.scores == {"fidelity": 3, "form": 3, "readability": 3, "economy": 4}
    for review_id, record_path in renal_uses.items():
        review = reviews[review_id]
        assert review.owner_path == f"{REVIEW_ROOT}/adult-standalone-final-wave-5a/reviews.json"
        assert review.export_ref is not None and review.export_ref.record == record_path
    for review_id in companion_uses:
        review = reviews[review_id]
        assert review.export_ref is not None and review.export_ref.record == KIDNEY_RECORD
        assert review.export_path == KIDNEY_MESH and review.chapter_sha256
    kidney = reviews[KIDNEY_REVIEW_ID]
    package = json.loads((REPO / KIDNEY_FOLDER / "reviews.json").read_text())
    (record,) = package["records"]
    assert kidney.owner_path == f"{KIDNEY_FOLDER}/reviews.json"
    assert kidney.export_ref is not None and kidney.export_ref.record == KIDNEY_RECORD
    assert kidney.export_path == KIDNEY_MESH
    assert kidney.scores == {"fidelity": 4, "form": 3, "readability": 3, "economy": 4}
    assert kidney.score_total == 14 and kidney.score_maximum == 16
    assert kidney.rubric_sha256 == package["rubricHash"]
    assert kidney.mesh_sha256 == record["meshSha256"]
    assert kidney.chapter_sha256 == record["chapterSha256"]
    assert {image.path: image.sha256 for image in kidney.images} == {
        f"{KIDNEY_FOLDER}/{name}": digest for name, digest in package["evidenceSha256"].items()
    }


def copy_file(root: Path, relative: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO / relative, path)
    return path


def test_mesh_review_rejects_an_unmatched_digest_even_when_revision_matches(tmp_path: Path) -> None:
    copy_file(tmp_path, KIDNEY_RECORD)
    copy_file(tmp_path, KIDNEY_MESH)
    # Discover a new package by location alone. Its witnesses are local to that package.
    folder = tmp_path / f"{REVIEW_ROOT}/new-campaign"
    folder.mkdir(parents=True)
    path = folder / "reviews.json"
    package = json.loads(
        (REPO / KIDNEY_FOLDER / "reviews.json")
        .read_text()
        .replace("asset-reviews/kidney-wave-1b/", "asset-reviews/new-campaign/")
    )
    for name in package["evidenceSha256"]:
        raw = f"local witness for {name}".encode()
        (folder / name).write_bytes(raw)
        package["evidenceSha256"][name] = hashlib.sha256(raw).hexdigest()
    path.write_text(json.dumps(package))
    registry = AssetRegistry.load_records(tmp_path, (KIDNEY_RECORD,))
    (review,) = load_ultrasound_reviews(tmp_path, registry)
    assert review.owner_path == f"{REVIEW_ROOT}/new-campaign/reviews.json"

    package["records"][0]["meshSha256"] = "0" * 64
    path.write_text(json.dumps(package))
    assert load_ultrasound_reviews(tmp_path, registry) == ()


def test_liver_requires_an_exact_governed_mesh_and_accepts_pointer_identity(tmp_path: Path) -> None:
    root = tmp_path
    from assetkit.discovery import manifests

    for declaration in manifests(REPO, "asset.record.json"):
        copy_file(root, str(declaration.relative_to(REPO)))
    folder = f"{REVIEW_ROOT}/adult-standalone-orientation-wave-5a"
    copy_file(root, f"{folder}/reviews.json")
    digest, length = declared_identity(REPO, LIVER_MESH)
    blob = root / LIVER_MESH
    blob.parent.mkdir(parents=True, exist_ok=True)
    blob.write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {length}\n"
    )
    registry = AssetRegistry.load_records(root, (LIVER_RECORD,))
    archived = f"{folder}/liver-view-1.webp"
    assert not (root / archived).exists()
    with pytest.raises(AssetKitError, match="Missing or unpinned archived review witness"):
        load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID)

    collection = "gallery-replay-and-wave5a-06"
    entry = json.loads((REPO / COLLECTIONS).read_bytes())[collection]
    manifest = copy_file(root, entry["membersManifest"]["path"])
    (root / COLLECTIONS).write_text(json.dumps({collection: entry}))
    (result,) = load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID)
    assert result.binding_status == "recorded" and result.mesh_sha256 == LIVER_HASH
    images = {image.path: image.sha256 for image in result.images}
    assert images[archived] == json.loads(manifest.read_bytes())[archived]["sha256"]
    (root / LIVER_MESH).write_bytes(b"different mesh")
    assert load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID) == ()
    (root / archived).write_bytes(b"different reviewed image")
    with pytest.raises(AssetKitError, match="unpinned archived review witness"):
        load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID)


def test_malformed_workbench_witness_remains_a_missing_image_error(tmp_path: Path) -> None:
    path = tmp_path / "asset-reviews/pilot/reviews.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "records": [
                    {
                        "source": "sweep",
                        "meshSha256": "a" * 64,
                        "case": "fixture",
                        "part": "rim",
                        "task": "Trace the rim",
                        "revision": "fixture",
                        "rubric": "fixture",
                        "reviewer": "fixture",
                        "reviewedOn": "fixture",
                        "comparison": {"candidate": "asset-reviews/pilot/missing.webp"},
                    }
                ],
            }
        )
    )
    with pytest.raises(ValueError, match="Missing or unbound asset review image"):
        validate_reviews(path)


def test_aorta_chapter_reviews_follow_the_selected_port() -> None:
    registry = AssetRegistry.load_records(REPO, ("models/aorta/asset.record.json",))
    reviews = load_ultrasound_reviews(REPO, registry)
    cases = {
        (review.case, review.chapter): review
        for review in reviews
        if review.export_ref and review.chapter_sha256
    }
    abdominal = cases["abdomen-survey", "aorta-long"]
    screening = cases["aaa-negative", "mid-aorta"]
    assert abdominal.export_ref is not None and abdominal.export_ref.export == "aorta-abdomen"
    assert screening.export_ref is not None and screening.export_ref.export == "aorta-screening"
    assert abdominal.mesh_sha256 != screening.mesh_sha256
    assert abdominal.chapter_sha256 != screening.chapter_sha256
