"""Wave 0 acceptance for the real HRA liver package and its existing readers."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from assetkit import AssetKitError, Workspace, inspect_mesh, verify
from assetkit.cli import app
from assetkit.curation import Review
from assetkit.records import load_record
from assetkit.registry import ExportRef, VoxelGrid
from assetkit.ultrasound_reviews import ECHO_REVIEW_ID, LIVER_REVIEW_ID, UltrasoundReview
from med_assets.teaching import ASSESSMENTS, SELECTIONS, CurrentTeaching

REPO = Path(__file__).resolve().parents[3]
ASSET = "anatomy:hra:liver"
KEY = f"{ASSET}@r02:teaching-economy"
RECORD = "models/liver/asset.record.json"
RECIPE = "models/liver/recipes/teaching-economy-r02.json"
SOURCE = "models/liver/exports/hra-female-v1.10-r02/liver.glb"
EXPORT = "models/liver/exports/teaching-economy-r02/liver.glb"
REPLAY = "assemblies/liver-spleen/recipes/README.md"
ASSESSMENT_OWNER = "reviews/teaching-assessments/reopen-economy/decisions.json"
DIGEST = "5978654a1e5b8ac608735dde82434e3fe67c1e1883930c4fa1b60d53fe85dd7d"
ASSESSMENT_DIGEST = "e134036837b6e3664a5f3fe10f5ad529261a9414d7022869b118b3ab5f784e54"
SIZE = 595_352
EXPORT_PIN = {"path": EXPORT, "sha256": DIGEST, "bytes": SIZE}
TRIANGLES = 41_470
SELECTORS = (
    "VH_F_capsule_of_the_liver",
    "VH_F_bare_area_of_liver",
    "VH_F_coronary_ligament_of_liver",
    "VH_F_falciform_ligament",
    "VH_F_triangular_ligament_of_liver",
    "VH_F_ligamentum_venosum",
    "VH_F_round_ligament_of_liver",
    "VH_F_hepataduodenal_ligament",
)


def _check_port(repo: Path, key: str = KEY, *, allow_pointer: bool = True) -> Result:
    options = [
        "--repo",
        str(repo),
        "check-port",
        key,
        "--record",
        RECORD,
        "--path",
        EXPORT,
        "--sha256",
        DIGEST,
        "--bytes",
        str(SIZE),
        "--triangles",
        str(TRIANGLES),
    ]
    if allow_pointer:
        options.append("--allow-lfs-pointer")
    for selector in SELECTORS:
        options.extend(("--selector", selector))
    return CliRunner().invoke(app, options)


def test_native_owner_exact_export_and_source_replay_pin() -> None:
    result = CliRunner().invoke(app, ["--repo", str(REPO), "show", KEY])
    assert result.exit_code == 0, result.output
    shown = json.loads(result.output)
    assert shown["found"] is True
    assert shown["asset"]["id"] == ASSET
    assert shown["asset"]["sourceManifest"] == RECORD
    assert shown["asset"]["status"] == "maintained"
    assert not shown["tasks"]
    assert not shown["qualifications"]
    (review,) = shown["reviews"]
    assert review["kind"] == "gallery-assessment"
    assert review["id"] == ASSESSMENT_DIGEST
    assert review["ownerPath"] == ASSESSMENT_OWNER
    assert review["reviewer"] == "Codex · campaign lead review"
    assert review["assessedAt"] == "2026-11-22"
    assert review["rubric"] == {
        "path": "docs/guides/asset-quality.md",
        "sha256": "2e91264ce7c05b6906a8f113f2e0fc888c4765cd3a6d0d6c8a26b6a420900abb",
        "revision": "9e6e490fd67468985e2e8a8298995c730e2f55e5",
    }
    assert review["scores"] == {"axis1": 4, "axis2": 3, "axis3": 3, "axis4": 4}
    assert review["scoreTotal"] == 14 and all(axis["observation"] for axis in review["axes"])
    assert review["target"]["status"] == "passed"
    assert review["evidence"]["teachingView"] in {v["path"] for v in review["evidence"]["views"]}
    (selection,) = shown["selections"]
    assert (selection["exportPath"], selection["taskId"], selection["reviewId"]) == (
        EXPORT,
        "liver",
        ASSESSMENT_DIGEST,
    )
    (revision,) = shown["revisions"]
    assert revision["id"] == "r02"
    assert revision["status"] == "maintained"
    assert revision["provenance"]["source"] == SOURCE
    assert revision["provenance"]["subject"] == "HRA female v1.10 reference atlas"
    assert revision["provenance"]["license"] == "CC-BY-4.0"
    assert revision["provenance"]["registration"] == "native"
    assert "s1233" in " ".join(shown["asset"]["unresolved"])
    assert revision["recipe"] == RECIPE
    (export,) = revision["exports"]
    assert export["id"] == "teaching-economy"
    assert {field: export[field] for field in EXPORT_PIN} == EXPORT_PIN
    assert export["storageStatus"] in {"verified", "pointer-match"}
    assert export["triangles"] == TRIANGLES
    assert export["qualification"]["reviewIds"] == [ASSESSMENT_DIGEST]
    assert export["qualification"]["qualified"] is False
    assert revision["frame"] == export["frame"]
    assert export["frame"]["convention"] == "glb-y-up-m"
    assert export["frame"]["units"] == "m"
    assert export["frame"]["axes"] == ["right-handed", "Y-up"]
    assert {s for part in export["parts"] for s in part["selectors"]} == set(SELECTORS)

    recipe = json.loads((REPO / RECIPE).read_text())
    (record,) = json.loads((REPO / RECORD).read_text())["assets"]
    (source,) = record["sources"]
    assert (Path(RECORD).parent / source["path"]).as_posix() == recipe["source"]["path"]
    assert (source["sha256"], source["bytes"]) == (
        recipe["source"]["sha256"],
        recipe["source"]["bytes"],
    )
    assert recipe["source"]["path"] == SOURCE
    assert recipe["output"] == EXPORT_PIN
    source_identity = next(
        item for item in load_record(REPO, RECORD, strict=True).recipe_inputs if item.path == SOURCE
    )
    assert (source_identity.sha256, source_identity.bytes) == (source["sha256"], source["bytes"])
    assert source_identity.status in {"verified", "pointer-match", "recoverable"}
    replay = record["revisions"][0]["recipeEvidence"]
    assert (Path(replay["path"]["owner"]) / replay["path"]["member"]).as_posix() == REPLAY
    assert verify(REPO, REPLAY, replay["sha256"]).status == "verified"

    checked = _check_port(REPO)
    assert checked.exit_code == 0, checked.output
    receipt = json.loads(checked.output)
    assert receipt["found"] is True
    assert receipt["record"] == RECORD
    assert receipt["identity"]["status"] == export["storageStatus"]
    if export["storageStatus"] == "verified":
        assert receipt["mesh"]["triangles"] == TRIANGLES
        assert set(receipt["mesh"]["nodeTriangles"]) == set(SELECTORS)
    else:
        assert "mesh" not in receipt


def test_owned_selection_round_trip_and_s1233_placement_rejection() -> None:
    current = CurrentTeaching(REPO)
    selection, assessment = next((s, a) for s, a in current.selected() if s.path == EXPORT)
    assert selection.task_id == assessment.task_id == "liver"
    assert selection.assessment_sha256 == assessment.sha256 == ASSESSMENT_DIGEST
    assert assessment.owner.relative_to(REPO).as_posix() == ASSESSMENT_OWNER
    assert assessment.row["export"] == EXPORT_PIN
    assert assessment.row["task"] == (
        "Find the posterior bare area relative to the anterior surface of the HRA liver."
    )
    assert assessment.row["target"]["status"] == "passed"

    ws = Workspace.load(REPO)
    impact = ws.impact(KEY)
    assert impact.found
    assert impact.matched_assets == (ASSET,)
    assert impact.matched_export_paths == (EXPORT,)
    (gallery,) = impact.consumers
    assert gallery.consumer_id == "gallery:candidate:library/liver/teaching-economy-r02"
    assert gallery.owner_path == "sites/anatomy-gallery/library-admission.json"
    (pin,) = gallery.pins
    assert (pin.asset_id, pin.revision_id, pin.export_id) == (ASSET, "r02", "teaching-economy")
    assert (pin.record, pin.sha256, pin.stage) == (RECORD, DIGEST, "catalog")
    assert not ws.bundle(gallery.consumer_id).items
    assert not impact.adoptions
    assert not impact.qualifications
    (indexed_selection,) = impact.selections
    assert indexed_selection.owner_path == SELECTIONS
    assert indexed_selection.export_path == EXPORT
    assert indexed_selection.task_id == selection.task_id
    assert indexed_selection.review_id == assessment.sha256
    (review,) = impact.reviews
    assert isinstance(review, Review)
    assert review.id == assessment.sha256
    assert review.sha256 == DIGEST
    native = Workspace.load(REPO)
    native_impact = native.impact(KEY)
    assert native_impact.reviews == impact.reviews
    assert native_impact.selections == impact.selections
    assert not native.impact(SOURCE).reviews
    assert not native.impact(SOURCE).selections

    s1233 = ws.impact("anatomy:s1233:liver-window@r01:liver")
    assert gallery.consumer_id not in {consumer.consumer_id for consumer in s1233.consumers}
    current = ws.impact("anatomy:s1233:liver-window@r02:liver")
    sweeps = {
        item.consumer_id: item.owner_path
        for item in current.consumers
        if item.consumer_id.startswith("ultrasound:sweep:")
    }
    assert sweeps == {
        "ultrasound:sweep:abdomen-tracks:liver": "experiments/ultrasound-sweep/abdomen-tracks.json",
        "ultrasound:sweep:abdomen-tracks:gallbladder": "experiments/ultrasound-sweep/abdomen-tracks.json",
        "ultrasound:sweep:abdomen-tracks:ivc": "experiments/ultrasound-sweep/abdomen-tracks.json",
        "ultrasound:sweep:abdomen-tracks:portal-vein": "experiments/ultrasound-sweep/abdomen-tracks.json",
    }
    assert not s1233.reviews
    (sweep_review,) = (item for item in current.reviews if item.id == LIVER_REVIEW_ID)
    assert isinstance(sweep_review, UltrasoundReview)
    assert (
        sweep_review.id == LIVER_REVIEW_ID
        and sweep_review.export_path in current.matched_export_paths
    )
    assert sweep_review.id != ASSESSMENT_DIGEST
    assert not s1233.selections
    grid_source = json.loads((REPO / "assemblies/workshop-s1233/inputs.json").read_text())
    grid = VoxelGrid.model_validate(
        {field: grid_source[field] for field in ("case", "shape", "rasMmFromVoxel")}
    )
    with pytest.raises(AssetKitError, match="Incompatible coordinate convention"):
        ws.registry.require_voxel_export(
            ExportRef(asset=ASSET, revision="r02", export="teaching-economy"), grid
        )


def test_native_show_can_find_recipe_bound_echo_review_by_key() -> None:
    result = CliRunner().invoke(app, ["--repo", str(REPO), "show", ECHO_REVIEW_ID])
    assert result.exit_code == 0, result.output
    shown = json.loads(result.output)
    assert shown["kind"] == "review" and shown["found"]
    review = shown["review"]
    assert review["id"] == ECHO_REVIEW_ID
    assert review["kind"] == "recipe" and review["bindingStatus"] == "recorded"
    assert review["case"] == "echo-aortic-stenosis" and review["chapter"] == "psax-av-section"
    assert "exportRef" not in review and "exportPath" not in review


def test_hydrated_replay_matches_exact_export(tmp_path: Path) -> None:
    recipe = json.loads((REPO / RECIPE).read_text())
    source = recipe["source"]
    source_identity = next(
        item for item in load_record(REPO, RECORD, strict=True).recipe_inputs if item.path == SOURCE
    )
    if source_identity.status == "recoverable":
        pytest.skip(f"Restore the archived HRA input for geometry replay: {source['path']}")
    identities = (
        verify(REPO, SOURCE, source["sha256"], source["bytes"]),
        verify(REPO, EXPORT, DIGEST, SIZE),
    )
    statuses = {identity.status for identity in identities}
    assert statuses <= {"verified", "pointer-match"}
    if "pointer-match" in statuses:
        pytest.skip("Hydrated HRA GLBs are required for geometry inspection and replay")

    output = tmp_path / "replay"
    result = subprocess.run(
        [sys.executable, "tools/rebuild_asset.py", RECIPE, str(output)],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert (output / "liver.glb").read_bytes() == (REPO / EXPORT).read_bytes()
    mesh = inspect_mesh(output, "liver.glb")
    assert mesh is not None
    assert mesh.triangles == TRIANGLES
    assert set(mesh.node_triangles) == set(SELECTORS)


@pytest.mark.parametrize("replacement", [{"path": SOURCE}, {"assessmentSha256": "a" * 64}])
def test_owned_register_rejects_wrong_assessment_pin(replacement: dict[str, str]) -> None:
    register = json.loads((REPO / SELECTIONS).read_text())
    catalog = json.loads((REPO / ASSESSMENTS).read_text())
    selected = next(
        row
        for collection in register["collections"]
        for family in collection["families"]
        for row in family["exports"]
        if row["ref"]["asset"] == "anatomy:hra:liver"
    )
    selected.update(replacement)
    with pytest.raises(
        ValueError, match="Invalid maintained export reference|Stale maintained assessment pin"
    ):
        current = CurrentTeaching(REPO, register=register, catalog=catalog)
        list(current.selected())


def test_checked_in_record_sync_is_already_current() -> None:
    record = REPO / RECORD
    before = record.read_bytes()
    result = CliRunner().invoke(app, ["--repo", str(REPO), "sync", RECORD])
    assert result.exit_code == 0, result.output
    sync = json.loads(result.output)
    assert not sync["applied"]
    assert not sync["updatedExports"]
    assert record.read_bytes() == before


@pytest.fixture
def hra_copy(tmp_path: Path) -> Path:
    shutil.copytree(REPO / "models/liver", tmp_path / "models/liver")
    catalog = "transport/collection-archives.json"
    owner = json.loads((REPO / RECORD).read_text())["assets"][0]
    collection = owner["sources"][0]["recovery"]["collection"]
    for relative in (
        catalog,
        json.loads((REPO / catalog).read_text())[collection]["membersManifest"]["path"],
        REPLAY,
        "sources/datasets/hra/united-female-v1.10/external-source.json",
    ):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / relative, target)
    return tmp_path


def test_pointer_corroborates_identity_without_hydrated_acceptance(hra_copy: Path) -> None:
    (hra_copy / EXPORT).write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{DIGEST}\nsize {SIZE}\n"
    )
    offline = _check_port(hra_copy)
    assert offline.exit_code == 0, offline.output
    receipt = json.loads(offline.output)
    assert receipt["identity"]["status"] == "pointer-match"
    assert "mesh" not in receipt
    hydrated = _check_port(hra_copy, allow_pointer=False)
    assert hydrated.exit_code == 2, hydrated.output
    assert "Hydrated bytes required" in hydrated.output


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("missing-record", "Missing canonical owner record"),
        ("wrong-export", "Native owner does not match"),
        ("wrong-selector", "Missing required selectors"),
        ("missing-payload", "missing"),
        ("changed-payload", "Conflicting SHA-256 or byte count"),
        ("missing-replay", REPLAY),
    ],
)
def test_check_port_rejects_drift(hra_copy: Path, change: str, message: str) -> None:
    record = hra_copy / RECORD
    export = hra_copy / EXPORT
    key = KEY
    if change == "missing-record":
        record.unlink()
    elif change == "wrong-export":
        key = f"{ASSET}@r02:hra-female-v1-10"
    elif change == "wrong-selector":
        changed = json.loads(record.read_text())
        (asset,) = changed["assets"]
        bare_area = next(part for part in asset["parts"] if part["partId"] == "bare-area")
        bare_area["selectors"] = ["Liver"]
        record.write_text(json.dumps(changed))
    elif change == "missing-payload":
        export.unlink()
    elif change == "changed-payload":
        export.write_bytes(b"changed payload")
    elif change == "missing-replay":
        (hra_copy / REPLAY).unlink()

    result = _check_port(hra_copy, key)
    assert result.exit_code == 2, result.output
    assert message in result.output
    if change == "changed-payload":
        assert DIGEST in result.output
        assert hashlib.sha256(export.read_bytes()).hexdigest() in result.output
