from __future__ import annotations

import json
import shutil
from hashlib import sha256
from pathlib import Path

import pytest

from assetkit import AssetKitError, AssetRegistry
from assetkit.ultrasound_reviews import (
    ECHO_CASES,
    ECHO_REVIEW_ID,
    LIVER_REVIEW_ID,
    LIVER_TRACK,
    REVIEW_ROOT,
    load_ultrasound_reviews,
)
from med_assets.artifacts import declared_identity
from med_assets.ultrasound import (
    RUBRIC_PATH,
    recipe_hashes,
    validate_reviews,
    worked_breast_recipe_hashes,
)
from med_assets.ultrasound.review_archives import COLLECTIONS

REPO = Path(__file__).resolve().parents[3]
LIVER_RECORD = "models/liver_s1233/asset.record.json"
LIVER_MESH = "models/liver_s1233/exports/r01/liver.mesh"
LIVER_HASH = "27862cad9d34d1d7a7b86a1ce8d92014f5d7db534788c45cb4ef9fd1cce20089"
KIDNEY_FOLDER = f"{REVIEW_ROOT}/kidney-wave-1b"
KIDNEY_RECORD = "models/kidney_right_s1233/asset.record.json"
KIDNEY_MESH = "models/kidney_right_s1233/exports/r01/kidney-right.mesh"
KIDNEY_REVIEW_ID = "ultrasound:case:abdomen-survey:abd-right-kidney:kidney_right"
ECHO_HASH = "80f5885a9577c09534edc72958c58941e6da5c419de85dc430fa0e3a3ff0bf95"
RUBRIC_HASH = "a38e552869511cd5bceacaa5ea4456f4d0530e58e7dce2bc6855587a98b0e684"


def test_worked_breast_recipe_is_scoped_to_the_visit_and_its_exterior(tmp_path: Path) -> None:
    modules = (
        "cases/organs/playable.js",
        "case-scene.js",
        "scene.js",
        "study.css",
        "cases/cases.css",
        "tours/case-sweep.js",
        "tours/case-sweep.css",
        "vendor/build/three.module.js",
        "vendor/build/three.core.js",
    )
    torso = "sweeps/breast/scenes/torso.mesh"
    duct = "sweeps/breast/scenes/lactiferous_ducts.mesh"
    for name in (*modules, torso, duct, "tours/breast/a-sweep.html", "tours/breast/b-sweep.html"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    records = [
        dict(id=slug, family="breast", url=f"tours/breast/{slug}.html") for slug in ("a", "b")
    ]
    sweeps = [dict(id="breast", bodyRegion="Breast", assetRoot="./sweeps/breast/", voxelMm=1.5)]
    original = worked_breast_recipe_hashes(tmp_path, records, sweeps)
    assert original.keys() == {"a", "b"}
    (tmp_path / duct).write_text("new standalone-only display port")
    assert worked_breast_recipe_hashes(tmp_path, records, sweeps) == original
    (tmp_path / "tours/breast/a-sweep.html").write_text("edited visit")
    after_visit = worked_breast_recipe_hashes(tmp_path, records, sweeps)
    assert after_visit["a"] != original["a"] and after_visit["b"] == original["b"]
    (tmp_path / torso).write_text("new fitted exterior source")
    after_torso = worked_breast_recipe_hashes(tmp_path, records, sweeps)
    assert all(after_torso[slug] != after_visit[slug] for slug in after_visit)


@pytest.mark.parametrize("wrong", ["recipe", "mesh", "inheritance", "companion"])
def test_worked_review_rejects_malformed_or_mixed_identity(tmp_path: Path, wrong: str) -> None:
    row: dict[str, object] = dict(
        case="example",
        chapter="saved",
        part="cortex",
        occurrence=2,
        source="case",
        revision=RUBRIC_HASH,
        rubric=RUBRIC_PATH,
        reviewer="lead",
        reviewedOn="2026-11-28",
        task="Locate the outline in the saved view",
        workedRecipeSha256=RUBRIC_HASH,
        workedMeshSha256=RUBRIC_HASH,
    )
    path = tmp_path / "development/asset-reviews/example/reviews.json"
    path.parent.mkdir(parents=True)
    doc = dict(version=1, records=[row], rubricHash=RUBRIC_HASH)
    path.write_text(json.dumps(doc))
    assert validate_reviews(path)["records"] == [row]
    if wrong == "recipe":
        del row["workedRecipeSha256"]
    elif wrong == "mesh":
        row["workedMeshSha256"] = "invalid"
    elif wrong == "inheritance":
        row["additionalUses"] = [{"case": "neighbor", "chapter": "saved"}]
    else:
        row.update(chapterSha256=RUBRIC_HASH, meshSha256=RUBRIC_HASH, occurrence=1)
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="Invalid worked mesh review binding"):
        validate_reviews(path)


def test_pilot_reads_existing_workbench_reviews_without_generated_delivery() -> None:
    registry = AssetRegistry.load_records(REPO, (LIVER_RECORD,))
    by_id = {review.id: review for review in load_ultrasound_reviews(REPO, registry)}
    liver, echo = by_id[LIVER_REVIEW_ID], by_id[ECHO_REVIEW_ID]
    assert liver.id == LIVER_REVIEW_ID
    assert liver.owner_path == f"{REVIEW_ROOT}/originals/reviews.json"
    assert liver.binding_owner == liver.owner_path
    assert liver.export_ref is not None
    assert liver.export_ref.record == LIVER_RECORD
    assert liver.export_ref.revision == "r01"
    assert liver.export_ref.export == "liver"
    assert liver.export_path == LIVER_MESH
    assert liver.mesh_sha256 == LIVER_HASH
    assert (liver.case, liver.chapter, liver.part) == ("liver", None, "liver")
    assert liver.score_total == 14 and liver.score_maximum == 16
    assert liver.scores == {"fidelity": 3, "form": 3, "readability": 4, "economy": 4}
    assert "0.66 mm" in liver.score_evidence["fidelity"]
    assert "broad right lobe" in liver.task
    assert liver.reviewer == "Codex · agent assessment"
    assert liver.reviewed_on == "2026-11-26"
    assert liver.rubric == f"{RUBRIC_PATH} @ 964ad706"
    assert liver.rubric_sha256 == RUBRIC_HASH
    assert all("liver-" in image.path for image in liver.images)
    assert liver.recipe_sha256 is None

    assert echo.id == ECHO_REVIEW_ID
    assert echo.owner_path == f"{REVIEW_ROOT}/echo/reviews.json"
    assert echo.binding_owner == ECHO_CASES
    assert (echo.case, echo.chapter, echo.part) == (
        "echo-aortic-stenosis",
        "psax-av-section",
        "Aortic valve cusp 1",
    )
    assert echo.binding_status == "recorded"
    assert echo.recipe_sha256 == ECHO_HASH
    assert echo.export_ref is echo.export_path is echo.mesh_sha256 is None
    assert echo.score_total == 15 and echo.score_maximum == 16
    assert "Trace the free edge" in echo.task and "216 triangles" in echo.score_evidence["economy"]
    assert echo.reviewer == "Codex agent review" and echo.reviewed_on == "2026-11-26"
    assert echo.rubric == RUBRIC_PATH and echo.rubric_sha256 == RUBRIC_HASH
    assert "modeled leaflet" in echo.limits[0] and "without assigning clinical" in echo.limits[0]
    assert "stated task" in echo.scope
    assert {Path(image.path).name for image in echo.images} >= {
        "candidate-oblique.webp",
        "candidate-closed.webp",
    }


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
        ECHO_REVIEW_ID,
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
    shutil.copytree(REPO / KIDNEY_FOLDER, folder)
    path = folder / "reviews.json"
    package = json.loads(
        path.read_text().replace("asset-reviews/kidney-wave-1b/", "asset-reviews/new-campaign/")
    )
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
    for relative in (LIVER_TRACK, RUBRIC_PATH):
        copy_file(root, relative)
    folder = f"{REVIEW_ROOT}/originals"
    shutil.copytree(REPO / folder, root / folder)
    witness = f"{folder}/liver-native-oblique.webp"
    for relative in (LIVER_MESH, witness):
        digest, length = declared_identity(REPO, relative)
        blob = root / relative
        blob.parent.mkdir(parents=True, exist_ok=True)
        blob.write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {length}\n"
        )
    registry = AssetRegistry.load_records(root, (LIVER_RECORD,))
    archived = f"{folder}/liver-trial-reverse.webp"
    assert not (root / archived).exists()
    with pytest.raises(AssetKitError, match="Missing or unpinned archived review witness"):
        load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID)

    collection = "ultrasound-development-originals-trials"
    entry = json.loads((REPO / COLLECTIONS).read_bytes())[collection]
    manifest = copy_file(root, entry["membersManifest"]["path"])
    (root / COLLECTIONS).write_text(json.dumps({collection: entry}))
    (result,) = load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID)
    assert result.binding_status == "recorded" and result.mesh_sha256 == LIVER_HASH
    images = {image.path: image.sha256 for image in result.images}
    assert images[archived] == json.loads(manifest.read_bytes())[archived]["sha256"]
    track_path = root / LIVER_TRACK
    text = track_path.read_text()
    track_path.write_text(text.replace("anatomy:s1233:liver-window", "anatomy:hra:liver"))
    assert load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID) == ()
    track_path.write_text(text)
    (root / LIVER_MESH).write_bytes(b"different mesh")
    assert load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID) == ()
    (root / witness).write_bytes(b"different reviewed image")
    with pytest.raises(AssetKitError, match="review evidence identity mismatch"):
        load_ultrasound_reviews(root, registry, target=LIVER_REVIEW_ID)
    assert load_ultrasound_reviews(root, registry, target=ECHO_REVIEW_ID) == ()


def test_supplied_echo_delivery_recomputes_the_recipe_before_verifying(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    cases = copy_file(repo, ECHO_CASES)
    owner = f"{REVIEW_ROOT}/echo"
    shutil.copytree(REPO / owner, repo / owner)
    delivery = tmp_path / "delivery"
    rubric = delivery / "development/asset-rubric.md"
    rubric.parent.mkdir(parents=True)
    shutil.copyfile(REPO / RUBRIC_PATH, rubric)
    scene = delivery / "case-scene.js"
    scene.write_text("export const scene = 'fixture';")
    (delivery / "scene.js").write_text("export const common = 'fixture';")
    case = next(row for row in json.loads(cases.read_text()) if row["id"] == "echo-aortic-stenosis")
    manifest_cases = [
        {
            "id": case["id"],
            "family": "echo",
            "owner": "echo",
            "record": case,
            "chapters": [{"id": "psax-av-section"}],
        }
    ]
    manifest = {
        "version": 1,
        "cases": manifest_cases,
        "rubricHash": sha256(rubric.read_bytes()).hexdigest(),
        "recipeHashes": recipe_hashes(delivery, {"echo"}, manifest_cases, rubric=rubric),
    }
    index = delivery / "development/asset-inventory.json"
    index.write_text(json.dumps(manifest))
    review_path = repo / owner / "reviews.json"
    review = json.loads(review_path.read_text())
    review["recipeHash"] = manifest["recipeHashes"]["echo"]
    review_path.write_text(json.dumps(review))
    registry = AssetRegistry()
    (echo,) = load_ultrasound_reviews(repo, registry, delivery=delivery, target=ECHO_REVIEW_ID)
    assert echo.binding_status == "verified" and echo.export_ref is None
    manifest_cases[0]["chapters"][0]["id"] = "different-chapter"
    index.write_text(json.dumps(manifest))
    with pytest.raises(AssetKitError, match="lacks the reviewed echo case and chapter"):
        load_ultrasound_reviews(repo, registry, delivery=delivery, target=ECHO_REVIEW_ID)
    manifest_cases[0]["chapters"][0]["id"] = "psax-av-section"
    case["id"] = "different-cardiac-episode"
    index.write_text(json.dumps(manifest))
    with pytest.raises(AssetKitError, match="lacks the reviewed echo case and chapter"):
        load_ultrasound_reviews(repo, registry, delivery=delivery, target=ECHO_REVIEW_ID)
    case["id"] = "echo-aortic-stenosis"
    index.write_text(json.dumps(manifest))
    scene.write_text("export const scene = 'another';")
    with pytest.raises(AssetKitError, match="differs from the reviewed echo recipe"):
        load_ultrasound_reviews(repo, registry, delivery=delivery, target=ECHO_REVIEW_ID)
    (recorded,) = load_ultrasound_reviews(repo, registry, target=ECHO_REVIEW_ID)
    assert recorded.binding_status == "recorded"


def test_malformed_workbench_witness_remains_a_missing_image_error(tmp_path: Path) -> None:
    path = tmp_path / "asset-reviews/pilot/reviews.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "records": [
                    {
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
