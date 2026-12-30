"""Idiomatic pytest suite for AssetKit's 6 bounded contexts."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import sys
from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from assetkit import (
    Adoption,
    Asset,
    AssetKitError,
    AssetRegistry,
    BudgetPolicy,
    BuildSpec,
    Concept,
    ConceptEdge,
    ConceptGraph,
    Consumer,
    CurationStore,
    DeliveryGraph,
    Export,
    Part,
    Pin,
    Provenance,
    Qualification,
    Requirement,
    Review,
    Revision,
    Selection,
    ShowAssetResult,
    UnknownTargetResult,
    Workspace,
    inspect_mesh,
    plan_build,
    run_build,
    sync_manifest,
    verify,
)
from assetkit.blobs import read_verified
from assetkit.cli import app
from assetkit.entities import AUTHORED_SWEEP_AXES
from assetkit.readers import read_consumers
from assetkit.registry import ExportRef, VoxelGrid


def _make_minimal_glb(node_name: str = "LiverMesh", triangles: int = 2) -> bytes:
    """Construct a valid minimal GLB v2 binary with 1 mesh and known triangle count."""
    doc = {
        "asset": {"version": "2.0"},
        "nodes": [{"name": node_name, "mesh": 0}],
        "meshes": [{"primitives": [{"mode": 4, "indices": 0}]}],
        "accessors": [{"count": triangles * 3, "componentType": 5123, "type": "SCALAR"}],
    }
    json_bytes = json.dumps(doc).encode("utf-8")
    json_bytes += b" " * ((4 - (len(json_bytes) % 4)) % 4)
    total_len = 12 + 8 + len(json_bytes)
    header = struct.pack("<4sII", b"glTF", 2, total_len)
    chunk_header = struct.pack("<II", len(json_bytes), 0x4E4F534A)
    return header + chunk_header + json_bytes


class _FakeRunner:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.commands: list[tuple[str, ...]] = []

    def run(self, repo: Path, spec: BuildSpec) -> tuple[int, str, str]:
        self.commands.append(spec.command)
        for out in spec.expected_outputs:
            target = repo / out
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(self.payload)
        return 0, "built ok", ""


def test_vocab_polyhierarchy_and_cycle_rejection() -> None:
    graph = ConceptGraph(
        concepts=(
            Concept(id="skeletal-system", label="Skeletal system"),
            Concept(id="vertebral-column", label="Vertebral column"),
            Concept(id="L3-vertebra", label="L3 vertebra"),
            Concept(id="bone-marrow", label="Bone marrow"),
            Concept(id="blood-cell", label="Blood cell"),
            Concept(id="immune-response", label="Immune response"),
        ),
        edges=(
            ConceptEdge(subject="vertebral-column", predicate="part_of", object="skeletal-system"),
            ConceptEdge(subject="L3-vertebra", predicate="part_of", object="vertebral-column"),
            ConceptEdge(subject="bone-marrow", predicate="located_in", object="L3-vertebra"),
            ConceptEdge(subject="bone-marrow", predicate="produces", object="blood-cell"),
            ConceptEdge(
                subject="bone-marrow", predicate="participates_in", object="immune-response"
            ),
        ),
    )
    graph.validate()
    assert graph.ancestors("L3-vertebra") == {"vertebral-column", "skeletal-system"}
    assert graph.expand(("skeletal-system",)) == {
        "skeletal-system",
        "vertebral-column",
        "L3-vertebra",
    }
    assert len(graph.related("bone-marrow", "produces")) == 1

    cyclic = ConceptGraph(
        concepts=(Concept(id="a", label="A"), Concept(id="b", label="B")),
        edges=(
            ConceptEdge(subject="a", predicate="part_of", object="b"),
            ConceptEdge(subject="b", predicate="part_of", object="a"),
        ),
    )
    with pytest.raises(AssetKitError, match="Cycle"):
        cyclic.validate()


def test_hybrid_registry_delivery_bundle_and_resolution() -> None:
    liver = Asset(
        id="liver-s1233",
        title="Liver (s1233 + pathology layers)",
        kind="model",
        owner_dir="models/liver",
        concepts=("liver",),
        revisions=(
            Revision(
                id="r03",
                status="maintained",
                provenance=Provenance(
                    source="TotalSegmentator",
                    subject="s1233",
                    license="CC-BY-4.0",
                    registration="native",
                ),
                exports=(
                    Export(
                        id="surface",
                        path="models/liver/exports/r03/liver-surface.glb",
                        format="glb",
                        bytes=300_000,
                        triangles=12_000,
                        parts=(
                            Part(
                                id="outer-surface",
                                label="Liver exterior",
                                selectors=("liver",),
                                concepts=("liver",),
                                bytes=300_000,
                            ),
                        ),
                    ),
                    Export(
                        id="lesion-overlay",
                        path="models/liver/exports/r03/liver-lesion-01.glb",
                        format="glb",
                        variant="focal-lesion",
                        bytes=80_000,
                        triangles=2_500,
                        parts=(
                            Part(
                                id="focal-lesion",
                                label="Hyperechoic focal lesion",
                                selectors=("focal-lesion",),
                                concepts=("focal-lesion",),
                                bytes=80_000,
                                provenance=Provenance(
                                    source="authored-pathology-v1",
                                    subject="synthetic",
                                    registration="illustrative",
                                    limits=("Illustrative mass placement for ultrasound",),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )
    vocab = ConceptGraph(
        concepts=(
            Concept(id="liver", label="Liver"),
            Concept(id="focal-lesion", label="Focal lesion"),
        )
    )
    registry = AssetRegistry(assets=(liver,))
    delivery = DeliveryGraph(
        consumers=(
            Consumer(
                id="us:abdomen:focal-lesion",
                title="Abdominal focal lesion sweep",
                kind="ultrasound-sweep",
                owner_path="experiments/ultrasound-sweep/consumer.json",
                requirements=(
                    Requirement(
                        id="req-liver",
                        description="Liver parenchyma",
                        status="satisfied",
                        concepts=("liver",),
                        subject="s1233",
                    ),
                    Requirement(
                        id="req-lesion",
                        description="Focal lesion overlay",
                        status="satisfied",
                        concepts=("focal-lesion",),
                        variant="focal-lesion",
                    ),
                    Requirement(
                        id="req-caval",
                        description="Hepatic vein IVC junction",
                        status="open-gap",
                        concepts=("hepatic-vein",),
                        subject="s1233",
                    ),
                ),
                pins=(
                    Pin(
                        asset_id="liver-s1233",
                        revision_id="r03",
                        export_id="surface",
                        requirement_id="req-liver",
                        parts=("outer-surface",),
                        registration="native",
                    ),
                    Pin(
                        asset_id="liver-s1233",
                        revision_id="r03",
                        export_id="lesion-overlay",
                        requirement_id="req-lesion",
                        parts=("focal-lesion",),
                        registration="illustrative",
                    ),
                ),
            ),
        )
    )
    curation = CurationStore()
    assert registry.validate(vocab) == []
    assert delivery.validate(registry) == []

    bundle = delivery.bundle_for("us:abdomen:focal-lesion", registry)
    assert len(bundle.items) == 2
    assert bundle.total_bytes == 380_000
    assert len(bundle.open_gaps) == 1
    assert len(delivery.open_gaps("us:")) == 1

    resolved = delivery.resolve("us:abdomen:focal-lesion", registry, vocab, curation, "req-lesion")
    cand = resolved.requirements[0].concept_candidates[0]
    assert cand.registration == "illustrative"
    assert cand.subject == "synthetic"
    assert cand.qualified is False


def test_delivery_economy_detects_bloat_and_low_utilization() -> None:
    bloated = Asset(
        id="liver-monolith",
        title="Liver Monolith",
        kind="model",
        owner_dir="models/liver",
        revisions=(
            Revision(
                id="r01",
                status="maintained",
                exports=(
                    Export(
                        id="everything",
                        path="models/liver/everything.glb",
                        format="glb",
                        bytes=5_000_000,
                        triangles=180_000,
                        parts=(
                            Part(id="outer", label="Outer", bytes=500_000),
                            Part(id="portal", label="Portal", bytes=1_500_000),
                            Part(id="hepatic", label="Hepatic", bytes=1_500_000),
                            Part(id="biliary", label="Biliary", bytes=1_500_000),
                        ),
                    ),
                ),
            ),
        ),
    )
    registry = AssetRegistry(assets=(bloated,))
    delivery = DeliveryGraph(
        consumers=(
            Consumer(
                id="body-systems:liver-overview",
                title="Body Systems Liver Overview",
                kind="lesson-stop",
                owner_path="lessons/body-systems/consumer.json",
                pins=(
                    Pin(
                        asset_id="liver-monolith",
                        revision_id="r01",
                        export_id="everything",
                        parts=("outer",),
                    ),
                ),
            ),
        )
    )
    report = delivery.economy(registry, BudgetPolicy())
    m = report.consumer_metrics[0]
    assert m.loads == 1
    assert m.part_utilization == 0.25
    assert m.byte_utilization == 0.1
    assert "low-part-utilization" in m.budget_flags
    assert "low-byte-utilization" in m.budget_flags
    actions = {r.action for r in report.recommendations}
    assert {"split-export", "over-budget"} <= actions


def test_build_runner_and_sync_manifest_end_to_end(tmp_path: Path) -> None:
    (tmp_path / "models/liver/recipes").mkdir(parents=True)
    (tmp_path / "models/liver/recipes/build.py").write_text("import bpy\n", encoding="utf-8")
    glb_bytes = _make_minimal_glb("Liver_Outer", triangles=16)
    record = "models/liver/asset.record.json"
    (tmp_path / record).write_text(
        json.dumps(
            {
                "schemaVersion": 2,
                "assets": [
                    {
                        "assetId": "anatomy:fixture:liver",
                        "revisions": [
                            {
                                "revisionId": "r03",
                                "recipe": "recipes/build.py",
                                "exports": [
                                    {
                                        "id": "mesh",
                                        "localPath": "exports/r03/liver.glb",
                                        "bytes": len(glb_bytes),
                                        "sha256": hashlib.sha256(glb_bytes).hexdigest(),
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        )
    )
    ws = Workspace.load(tmp_path)
    spec = plan_build(tmp_path, ws.registry, "anatomy:fixture:liver", "r03")
    assert spec.command[0] == "blender"

    dry = run_build(tmp_path, spec, apply=False)
    assert dry.status == "planned"

    glb_bytes = _make_minimal_glb("Liver_Outer", triangles=16)
    runner = _FakeRunner(glb_bytes)
    built = run_build(tmp_path, spec, apply=True, runner=runner)
    assert built.status == "built"
    assert built.verified_outputs[0].triangles == 16

    # A recipe may exit normally without writing the declared output.
    no_output = spec.model_copy(
        update={"command": (sys.executable, "-c", "pass"), "expected_outputs": ("missing.glb",)}
    )
    incomplete = run_build(tmp_path, no_output, apply=True)
    assert incomplete.status == "failed"
    assert incomplete.verified_outputs[0].status == "missing"

    reloaded = Workspace.load(tmp_path, inspect_glbs=True)
    exp = reloaded.registry.assets[0].revisions[0].exports[0]
    assert exp.sha256 == hashlib.sha256(glb_bytes).hexdigest()
    assert exp.triangles == 16
    assert exp.storage_status == "verified"


def test_blobs_lfs_glb_and_curation_projections(tmp_path: Path) -> None:
    (tmp_path / "models/joints/exports").mkdir(parents=True)
    glb_bytes = _make_minimal_glb("Humerus.r", triangles=12)
    (tmp_path / "models/joints/exports/elbow.glb").write_bytes(glb_bytes)
    knee_sha = "a" * 64
    (tmp_path / "models/joints/exports/knee.glb").write_bytes(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{knee_sha}\nsize 4096\n".encode()
    )
    stats = inspect_mesh(tmp_path, "models/joints/exports/elbow.glb")
    assert stats is not None
    assert stats.triangles == 12
    assert verify(tmp_path, "models/joints/exports/knee.glb", knee_sha, 4096).status == (
        "pointer-match"
    )

    liver_sha = "b" * 64
    registry = AssetRegistry(
        assets=(
            Asset(
                id="liver",
                title="Liver",
                kind="model",
                owner_dir="models/liver",
                revisions=(
                    Revision(
                        id="r02",
                        status="maintained",
                        exports=(
                            Export(
                                id="mesh",
                                path="models/liver/liver.glb",
                                format="glb",
                                sha256=liver_sha,
                            ),
                        ),
                    ),
                ),
            ),
        )
    )
    delivery = DeliveryGraph(
        consumers=(
            Consumer(
                id="lesson:digestive",
                title="Digestive",
                kind="lesson-stop",
                owner_path="lessons/digestive/consumer.json",
                pins=(Pin(asset_id="liver", revision_id="r02", export_id="mesh"),),
            ),
        )
    )
    review_only = CurationStore(
        reviews=(
            Review(
                id="rev-1",
                export_path="models/liver/liver.glb",
                task_id="t1",
                task="Locate liver",
                status="accepted",
                owner_path="reviews/r1.json",
                sha256=liver_sha,
            ),
        ),
        selections=(
            Selection(
                id="sel-1",
                kind="teaching-default",
                export_path="models/liver/liver.glb",
                owner_path="docs/selections.json",
            ),
        ),
    )
    # Missing digest never matches; accepted assessment alone is evidence, not qualification.
    assert review_only.qualification_for("models/liver/liver.glb", None).statuses == ()
    assert review_only.qualification_for("models/liver/liver.glb", liver_sha).statuses == (
        "accepted",
    )
    assert review_only.qualification_for("models/liver/liver.glb", liver_sha).qualified is False

    curation = CurationStore(
        reviews=review_only.reviews,
        selections=review_only.selections,
        qualifications=(
            Qualification(
                id="qual-1",
                asset_id="liver",
                revision_id="r02",
                scope="task",
                decision="qualified",
                owner_path="models/liver/asset.record.json",
                export_path="models/liver/liver.glb",
                sha256=liver_sha,
                task_id="t1",
            ),
        ),
    )
    imp = delivery.impact("liver", registry, curation)
    assert imp.found is True
    assert len(imp.consumers) == 1
    assert len(imp.reviews) == 1
    assert len(imp.qualifications) == 1
    assert len(imp.selections) == 1

    gallery = curation.compile_gallery(registry, delivery)
    exp_out = gallery.assets[0].revisions[0].exports[0]
    assert exp_out.qualified is True
    assert exp_out.review_statuses == ("accepted",)
    assert exp_out.qualification_decisions == ("qualified",)
    r2_items = curation.plan_r2_sync(registry, delivery)
    assert [i.path for i in r2_items] == ["models/liver/liver.glb"]


def test_cardiac_atlas_parity_and_unknown_target() -> None:
    repo = Path(__file__).resolve().parents[3]
    ws = Workspace.load(repo)

    # show(), impact(), and compile_gallery() agree on owner-declared Cardiac Atlas identity.
    shown = ws.show("anatomy:heart:cardiac-atlas")
    assert isinstance(shown, ShowAssetResult)
    assert shown.found is True
    assert shown.asset.id == "anatomy:heart:cardiac-atlas"
    assert shown.asset.source_manifest == "heart/Cardiac_Atlas_Animated/asset.record.json"
    assert {revision.id for revision in shown.revisions} == {
        "shared-source-r01",
        "portable-motion-r01",
        "wall-motion-r01",
        "native-r01",
    }
    rev = next(revision for revision in shown.revisions if revision.id == "shared-source-r01")
    assert rev.status == "maintained"
    # Unset None fields are omitted from serialized dicts (no null noise).
    assert "recipe" not in rev.to_dict()
    assert "spatial" not in rev.provenance.to_dict()

    export_paths = {e.path for e in rev.exports}
    assert export_paths == {
        "heart/Cardiac_Atlas_Animated/exports/shared-source-r01/cardiac-static-ed.glb",
        "heart/Cardiac_Atlas_Animated/exports/shared-source-r01/ventricular-wall-motion.glb",
    }
    assert len({part.id for exp in rev.exports for part in exp.parts}) == 5
    for exp in rev.exports:
        assert exp.storage_status in {"verified", "pointer-match"}
        assert exp.qualification.qualified is False
        assert exp.qualification.statuses == ("accepted",)
        assert exp.qualification.adoption_statuses == ("provisional",)
        assert exp.parts[0].provenance is not None
        assert exp.parts[0].provenance.spatial is not None
        assert exp.parts[0].provenance.spatial.source_frame == (
            "Cardiac_Atlas_Animated_Source.blend/native"
        )

    assert len(shown.tasks) == 2
    exports_by_path = {export.path: export for export in rev.exports}
    assert {task.export_path for task in shown.tasks} == export_paths
    for task in shown.tasks:
        assert task.sha256 == exports_by_path[task.export_path].sha256
        assert task.adoption_status == "provisional"
        assert task.qualified is False
        assert len(task.assessments) == 1
        assert task.assessments[0].status == "accepted"

    for task in shown.tasks:
        effect = ws.impact(task.export_path)
        assert [use.use_id for use in effect.adoptions] == [task.use_id]
        assert {r.export_path for r in effect.reviews} == {task.export_path}

    imp = ws.impact("anatomy:heart:cardiac-atlas")
    assert imp.found is True
    assert imp.matched_assets == ("anatomy:heart:cardiac-atlas",)
    assert set(imp.matched_export_paths) == export_paths | {
        "heart/Cardiac_Atlas_Animated/Cardiac_Atlas_Animated_Source.blend",
        "heart/Cardiac_Atlas_Animated/Heart_Clinical_Animated.glb",
        "heart/Cardiac_Atlas_Animated/Heart_Cutaway_Animated.glb",
        "heart/Cardiac_Atlas_Animated/Heart_Tissue_Animated.glb",
        "heart/Cardiac_Atlas_Animated/exports/wall-motion-r01/ventricular-wall-motion.glb",
    }
    assert len(imp.adoptions) == 2
    shared_reviews = [review for review in imp.reviews if review.export_path in export_paths]
    assert len(shared_reviews) == 2
    assert len(imp.selections) == 2
    assert {s.review_id for s in imp.selections} == {r.id for r in shared_reviews}

    gallery = ws.compile_gallery()
    cardiac_entries = [a for a in gallery.assets if a.owner_dir == "heart/Cardiac_Atlas_Animated"]
    assert [(a.id, a.status) for a in cardiac_entries] == [
        ("anatomy:heart:cardiac-atlas", "maintained")
    ]
    gallery_exports = next(
        revision.exports
        for revision in cardiac_entries[0].revisions
        if revision.id == "shared-source-r01"
    )
    assert {e.path for e in gallery_exports} == export_paths
    assert all(e.qualified is False for e in gallery_exports)
    assert all(e.review_statuses == ("accepted",) for e in gallery_exports)
    assert all(e.adoption_statuses == ("provisional",) for e in gallery_exports)

    found = ws.find("cardiac-atlas")
    assert any(a.id == "anatomy:heart:cardiac-atlas" for a in found.assets)

    # Unknown target returns explicit unknown-target result.
    unknown_show = ws.show("anatomy:heart:does-not-exist")
    assert isinstance(unknown_show, UnknownTargetResult)
    assert unknown_show.to_dict() == {
        "target": "anatomy:heart:does-not-exist",
        "found": False,
        "status": "unknown-target",
    }
    unknown_imp = ws.impact("anatomy:heart:does-not-exist")
    assert unknown_imp.found is False
    assert unknown_imp.status == "unknown-target"
    assert unknown_imp.matched_export_paths == ()


def test_typer_cli_pilot_validate_and_error_exit() -> None:
    pilot = Path(__file__).resolve().parents[1] / "pilot"
    runner = CliRunner()
    res = runner.invoke(app, ["--repo", str(pilot), "validate"])
    assert res.exit_code == 0, res.output
    payload = json.loads(res.output)
    assert payload["status"] == "ok"
    assert payload["counts"]["assets"] == 2

    shown = runner.invoke(app, ["--repo", str(pilot), "show", "anatomy:fixture:liver-s1233"])
    assert shown.exit_code == 0, shown.output
    assert json.loads(shown.output)["found"] is True

    found = runner.invoke(app, ["--repo", str(pilot), "find", "liver"])
    assert found.exit_code == 0, found.output
    assert len(json.loads(found.output)["assets"]) >= 1

    bad = runner.invoke(app, ["--repo", str(pilot), "bundle", "nonexistent"])
    assert bad.exit_code == 2


def test_qualification_is_bound_to_digest_owner_and_use() -> None:
    path, digest = "shared.glb", "a" * 64
    use = Adoption(
        use_id="a",
        consumer_id="lesson-a",
        asset_id="heart",
        revision_id="r1",
        export_path=path,
        owner_path="record",
        status="qualified",
        sha256=digest,
        requirement_ids=("locate",),
        part_ids=("arch",),
    )
    decision = Qualification(
        id="q",
        asset_id="heart",
        revision_id="r1",
        owner_path="record",
        scope="teaching",
        decision="qualified",
        export_path=path,
        sha256=digest,
        use_id="a",
        part_ids=("arch",),
    )
    curation = CurationStore(qualifications=(decision,), adoptions=(use,))

    def check(store, consumer="lesson-a", **updates):
        args = dict(
            asset_id="heart",
            revision_id="r1",
            task_id="locate",
            part_id="arch",
            consumer_id=consumer,
        )
        return store.qualification_for(path, digest, **(args | updates)).qualified

    assert check(curation)
    assert not check(curation, consumer="lesson-b")
    assert not check(curation, revision_id="r2")
    assert not check(curation, task_id="animate")
    assert not check(curation, part_id="wall")
    absent = CurationStore(
        qualifications=(decision.model_copy(update={"sha256": None}),), adoptions=(use,)
    )
    assert not check(absent)


def test_economy_and_bundle_agree_on_repeated_export() -> None:
    ws = Workspace.load(Path(__file__).resolve().parents[1] / "pilot")
    sweep = next(c for c in ws.delivery.consumers if c.kind == "ultrasound-sweep")
    vessels = sweep.pins[1]
    graph = DeliveryGraph(
        consumers=(
            sweep.model_copy(
                update={
                    "pins": (
                        vessels.model_copy(update={"parts": ()}),
                        vessels.model_copy(update={"parts": ("portal-vein",)}),
                    )
                }
            ),
        )
    )
    bundle = graph.bundle_for(sweep.id, ws.registry)
    economy = graph.economy(ws.registry)
    metric = economy.consumer_metrics[0]
    assert bundle.total_bytes == metric.total_bytes == 680000
    assert metric.loads == 1
    assert metric.byte_utilization == metric.part_utilization == 1
    assert json.loads(economy.to_json()) == economy.to_dict()


def test_build_cli_returns_failure_receipt(tmp_path: Path) -> None:
    manifest = {
        "schemaVersion": 2,
        "assets": [
            {
                "assetId": "anatomy:fixture:demo",
                "revisions": [
                    {
                        "revisionId": "r1",
                        "recipe": "build.py",
                        "exports": [
                            {"id": "mesh", "localPath": "mesh.glb", "sha256": "0" * 64, "bytes": 10}
                        ],
                    }
                ],
            }
        ],
    }
    (tmp_path / "asset.record.json").write_text(json.dumps(manifest))
    recipe = tmp_path / "build.py"
    runner = CliRunner()
    for code in (0, 3):
        recipe.write_text(f"raise SystemExit({code})")
        result = runner.invoke(
            app, ["--repo", str(tmp_path), "build", "anatomy:fixture:demo", "r1", "--apply"]
        )
        assert result.exit_code == 1
        receipt = json.loads(result.output)
        assert receipt["status"] == "failed"
        assert receipt["returncode"] == code


def test_liver_sweep_indexes_the_governed_export_and_checks_its_grid() -> None:
    repo = Path(__file__).resolve().parents[3]
    ws = Workspace.load(repo)
    ref = ExportRef(asset="anatomy:s1233:liver-window", revision="r01", export="liver")
    source = json.loads((repo / "assemblies/workshop-s1233/inputs.json").read_text())
    grid = VoxelGrid.model_validate(
        {key: source[key] for key in ("case", "shape", "rasMmFromVoxel")}
    )
    export = ws.registry.require_voxel_export(ref, grid)
    assert export.frame is not None and export.frame.convention == "voxel-index"
    assert export.frame.units == "voxel"
    assert export.storage_status in {"verified", "pointer-match"}
    assert plan_build(repo, ws.registry, ref.asset, ref.revision).expected_outputs == (export.path,)

    wrong_origin = grid.to_dict()
    wrong_origin["rasMmFromVoxel"][0][3] += 1.5
    with pytest.raises(AssetKitError, match="Incompatible voxel grid"):
        ws.registry.require_voxel_export(ref, VoxelGrid.model_validate(wrong_origin))

    impact = ws.impact(f"{ref.asset}@{ref.revision}:{ref.export}")
    assert {use.consumer_id for use in impact.consumers} == {
        "gallery:candidate:library/anatomy-s1233-liver-window/r01",
    }
    assert not impact.adoptions

    native_ws = Workspace.load(repo)
    native_impact = native_ws.impact(f"{ref.asset}@{ref.revision}:{ref.export}")
    assert native_impact.consumers == impact.consumers
    renal = native_ws.impact("anatomy:s1233:liver-window@right-renal-r01:liver")
    assert {use.consumer_id for use in renal.consumers} == {
        "gallery:candidate:library/anatomy-s1233-liver-window/right-renal-r01",
        "ultrasound:sweep:abdomen-tracks:kidney-right",
        "guides:abdomen-s1233",
        "visit:abdomen-limited-pancreas",
        "visit:abdomen-survey",
    }
    current = native_ws.impact("anatomy:s1233:liver-window@r02:liver")
    assert {use.owner_path for use in current.consumers} == {
        "sites/anatomy-gallery/library-admission.json",
        "experiments/ultrasound-sweep/abdomen-tracks.json",
        "experiments/ultrasound-sweep/cases/organs/consumer.json",
        "reviews/ultrasound/guide-bindings.json",
        "lessons/ultrasound-anatomy/visits/abdomen-biliary-stone/visit.json",
        "lessons/ultrasound-anatomy/visits/abdomen-limited-pancreas/visit.json",
        "lessons/ultrasound-anatomy/visits/abdomen-survey/visit.json",
    }
    resolved = native_ws.registry.resolve_export(ref.asset, ref.revision, ref.export)
    assert resolved is not None
    assert resolved[1].provenance.license == "CC BY 4.0; retain the Workshop label-source notices"
    assert resolved[1].provenance.registration == "native"

    no_grid_registry = AssetRegistry(
        assets=(
            Asset(
                id="demo:no-grid",
                title="No Grid",
                kind="model",
                owner_dir="models/demo",
                revisions=(
                    Revision(
                        id="r01",
                        exports=(Export(id="mesh", path="models/demo/mesh.glb", format="glb"),),
                    ),
                ),
            ),
        )
    )
    with pytest.raises(AssetKitError, match="Missing voxel grid"):
        no_grid_registry.require_voxel_export(
            ExportRef(asset="demo:no-grid", revision="r01", export="mesh"), grid
        )

    assert ws.registry.get("lungLeft") is None
    with pytest.raises(AssetKitError, match="Expected an asset.record.json"):
        sync_manifest(repo, "lessons/one-breath/assets.json")


def test_liver_rebuild_replaces_matching_lfs_pointer_and_rejects_drift(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[3]
    spec = importlib.util.spec_from_file_location(
        "liver_s1233_rebuild", repo / "models/liver_s1233/rebuild.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    raw = b"rebuilt liver mesh bytes"
    digest = hashlib.sha256(raw).hexdigest()

    # Fresh destination receives exact bytes.
    cand1 = tmp_path / "cand1.mesh"
    cand1.write_bytes(raw)
    dest = tmp_path / "liver.mesh"
    module.place_verified_output(cand1, dest, raw, digest)
    assert dest.read_bytes() == raw

    # Identical hydrated destination succeeds idempotently.
    cand2 = tmp_path / "cand2.mesh"
    cand2.write_bytes(raw)
    module.place_verified_output(cand2, dest, raw, digest)
    assert dest.read_bytes() == raw

    # Matching LFS pointer is replaced in-place with hydrated bytes.
    dest.write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {len(raw)}\n"
    )
    cand3 = tmp_path / "cand3.mesh"
    cand3.write_bytes(raw)
    module.place_verified_output(cand3, dest, raw, digest)
    assert dest.read_bytes() == raw

    # Mismatched LFS pointer or differing bytes are rejected without clobbering.
    bad_pointer = (
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{'0' * 64}\nsize {len(raw)}\n"
    )
    dest.write_text(bad_pointer)
    cand4 = tmp_path / "cand4.mesh"
    cand4.write_bytes(raw)
    with pytest.raises(ValueError, match="Existing output differs"):
        module.place_verified_output(cand4, dest, raw, digest)
    assert dest.read_text() == bad_pointer

    dest.write_bytes(b"other content")
    with pytest.raises(ValueError, match="Existing output differs"):
        module.place_verified_output(cand4, dest, raw, digest)
    assert dest.read_bytes() == b"other content"


def test_read_verified_rejects_missing_lfs_and_changed_bytes(tmp_path: Path) -> None:
    data = b"mesh payload"
    digest = hashlib.sha256(data).hexdigest()
    file = tmp_path / "liver.mesh"
    with pytest.raises(AssetKitError, match="Missing export bytes"):
        read_verified(tmp_path, file.name, digest, len(data))
    file.write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {len(data)}\n"
    )
    with pytest.raises(AssetKitError, match="needs LFS hydration"):
        read_verified(tmp_path, file.name, digest, len(data))
    file.write_bytes(b"x" + data[1:])
    with pytest.raises(AssetKitError, match="SHA-256 mismatch"):
        read_verified(tmp_path, file.name, digest, len(data))
    file.write_bytes(data)
    assert read_verified(tmp_path, file.name, digest, len(data)) == data


def test_cardiac_editable_exports_preserve_native_scene_scale() -> None:
    repo = Path(__file__).resolve().parents[3]
    registry = AssetRegistry.load_records(
        repo,
        [
            "heart/Cardiac_Atlas/asset.record.json",
            "heart/Cardiac_Atlas_Animated/asset.record.json",
        ],
    )
    units = json.loads((repo / "heart/Cardiac_Atlas/geometry_spec.json").read_bytes())["units"]
    native = []
    for _, _, export in registry.iter_exports():
        frame = export.frame
        assert frame is not None
        if export.format == "blend":
            native.append(export.path)
            assert (frame.convention, frame.units) == ("blender-z-up-bu", "BU")
            assert frame.blender_to_glb is not None
            assert frame.blender_to_glb.metres_per_unit == units["blender_scene_scale_length_m"]
            assert frame.blender_to_glb.axes == ("+X", "+Z", "-Y")
        elif export.format == "glb":
            assert (frame.convention, frame.units) == ("glb-y-up-m", "m")
            assert frame.blender_to_glb is None
    assert len(native) == 2


@pytest.mark.parametrize(
    ("manifest", "sweep_id", "part"),
    [
        ("abdomen-tracks.json", "aorta", "aorta"),
        ("aortic-screening-track.json", "aortic-screening", "aorta"),
        ("thyroid-tracks.json", "thyroid-right", "trachea"),
        ("carotid-tracks.json", "carotid-left", "common_carotid_artery_left"),
        ("breast-track.json", "breast", "fibroglandular_zone"),
        ("axilla-track.json", "axilla", "axillary_node"),
        ("early-pregnancy-track.json", "pregnancy-early", "embryo"),
        ("pregnancy-tracks.json", "pregnancy-placenta", "placenta"),
        ("gestational-tracks.json", "pregnancy-mid-heart", "heart"),
        ("gestational-tracks.json", "pregnancy-late-cord", "cord"),
    ],
)
def test_native_sweep_ports_are_indexed(
    tmp_path: Path, manifest: str, sweep_id: str, part: str
) -> None:
    study = Path("experiments/ultrasound-sweep")
    doc = json.loads((Path(__file__).resolve().parents[3] / study / manifest).read_text())
    track = next(s for s in doc.get("sweeps", doc.get("tracks", [doc])) if s["id"] == sweep_id)
    for key in ("sweeps", "tracks"):
        if key in doc:
            doc[key] = [track]
    track["sceneAssets"] = {
        part: {
            "asset": "anatomy:fixture:part",
            "revision": "r01",
            "export": part,
            "registration": "native",
        }
    }
    target = tmp_path / study / manifest
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(doc))
    graph = read_consumers(tmp_path)
    consumer = graph.get(f"ultrasound:sweep:{target.stem}:{sweep_id}")
    assert consumer is not None
    consumer.validate_invariants()
    assert consumer.owner_path == (study / manifest).as_posix()
    assert sum(r.id == "part:torso" for r in consumer.requirements) == 1
    assert consumer.pins[0].requirement_id == f"part:{part}"
    assert consumer.pins[0].registration == "native"
    defaults = doc.get("common", doc.get("shared", {}))
    stage = doc.get("stages", {}).get(track.get("pregnancyStage"), {})
    assert (
        next(r for r in consumer.requirements if r.id == f"part:{part}").subject
        == (defaults | stage | track)["case"]
    )


def test_authored_sweep_reads_only_the_pinned_mesh_in_its_native_frame(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    relative = Path("experiments/ultrasound-sweep/scene_assets.py")
    spec = importlib.util.spec_from_file_location(
        "scene_assets", Path(__file__).resolve().parents[3] / relative
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "HERE", (tmp_path / relative).parent)

    owner = tmp_path / "models" / "modeled"
    owner.mkdir(parents=True)
    payload = owner / "shell.mesh"
    raw = struct.pack("<2I9f3I", 3, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 2)
    payload.write_bytes(raw)
    identity = dict(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
    frame = dict(
        convention="authored-sweep",
        units="scene-unit",
        axes=AUTHORED_SWEEP_AXES,
        case="modeled",
        sweep="example",
        millimetresPerUnit=1.5,
    )
    asset_id = "anatomy:authored:example"
    (owner / "asset.record.json").write_text(
        json.dumps(
            {
                "schemaVersion": 2,
                "assets": [
                    dict(
                        assetId=asset_id,
                        title="Example",
                        kind="model",
                        parts=[dict(partId="outer-shell", label="Outer shell")],
                        revisions=[
                            dict(
                                revisionId="r01",
                                frame=frame,
                                exports=[
                                    dict(
                                        id="outer-shell",
                                        localPath="shell.mesh",
                                        partIds=["outer-shell"],
                                        **identity,
                                    )
                                ],
                            )
                        ],
                    )
                ],
            }
        )
    )
    raw_ref = dict(asset=asset_id, revision="r01", export="outer-shell", registration="native")
    track = dict(
        id="example",
        case="modeled",
        voxelMm=1.5,
        parts=[dict(id="outer_shell")],
        sceneAssets={"outer_shell": raw_ref},
    )
    assert module.scene_assets(track) == {"outer_shell": raw}
    for changed in ({"id": "other"}, {"case": "other"}, {"voxelMm": 1.0}):
        with pytest.raises(ValueError, match="incompatible with the native frame or slot"):
            module.scene_assets(track | changed)
    with pytest.raises(ValueError, match="incompatible with the native frame or slot"):
        module.scene_assets(track | dict(parts=[dict(id="inner")], sceneAssets={"inner": raw_ref}))

    staged = tmp_path / "scenes"
    staged.mkdir()
    (staged / "outer_shell.mesh").write_bytes(raw)
    assert module.scene_assets(track, staged) == {"outer_shell": raw}
    (staged / "outer_shell.mesh").write_bytes(raw[:-1] + b"x")
    with pytest.raises(AssetKitError, match="size or SHA-256 mismatch"):
        module.scene_assets(track, staged)
    payload.write_bytes(raw[:-1])
    with pytest.raises(AssetKitError, match="size or SHA-256 mismatch"):
        module.scene_assets(track)


def test_standalone_sweep_pins() -> None:
    repo = Path(__file__).resolve().parents[3]
    native = {c.id: c for c in read_consumers(repo).consumers if c.kind == "ultrasound-sweep"}
    assert len(native) == 28
    assert all(
        c.pins and all(p.registration == "native" and p.stage == "replay" for p in c.pins)
        for c in native.values()
    )


def test_replaying_a_track_does_not_exempt_a_runtime_consumer_with_the_same_id() -> None:
    ws = Workspace.load(Path(__file__).resolve().parents[3])
    sweep = ws.delivery.get("ultrasound:sweep:gestational-tracks:pregnancy-mid-brain")
    assert sweep is not None
    assert not ws.bundle(sweep.id).items
    assert next(m for m in ws.economy().consumer_metrics if m.consumer_id == sweep.id).loads == 0

    pins = tuple(pin.model_copy(update={"stage": None}) for pin in sweep.pins)
    runtime = sweep.model_copy(update={"pins": pins})
    active = replace(ws, delivery=DeliveryGraph(consumers=(runtime,)))
    report = active.economy()
    (metric,) = report.consumer_metrics
    assert metric.loads == len(active.bundle(sweep.id).items) == 17
    assert "loads-over-hard-cap" in metric.budget_flags
    (finding,) = (r for r in report.recommendations if r.target == sweep.id)
    assert finding.severity == "hard"
    assert finding.metrics == {"loads": 17, "hardCap": 12}


def test_authored_torso_pin_uses_its_native_scene_frame(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    study = Path("experiments/ultrasound-sweep")
    spec = importlib.util.spec_from_file_location(
        "scene_assets", Path(__file__).resolve().parents[3] / study / "scene_assets.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "HERE", tmp_path / study)

    owner = tmp_path / "models/modeled"
    owner.mkdir(parents=True)
    payload = owner / "torso.mesh"
    raw = struct.pack("<2I9f3I", 3, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 2)
    payload.write_bytes(raw)
    case, sweep = "authored-pregnancy-20-weeks", "pregnancy-mid-placenta"
    frame = dict(
        convention="authored-sweep",
        units="scene-unit",
        axes=AUTHORED_SWEEP_AXES,
        case=case,
        sweep=sweep,
        millimetresPerUnit=1.5,
    )
    pin = dict(
        asset="anatomy:authored:example", revision="r01", export="torso", registration="native"
    )
    export = dict(
        id="torso",
        localPath="torso.mesh",
        partIds=["torso"],
        sha256=hashlib.sha256(raw).hexdigest(),
        bytes=len(raw),
    )
    record = dict(
        assetId=pin["asset"],
        title="Example",
        parts=[
            dict(partId="torso", label="Torso", selectors=["torso-node"]),
            dict(partId="placenta", label="Placenta"),
        ],
        revisions=[dict(revisionId=pin["revision"], frame=frame, exports=[export])],
    )
    record_path = owner / "asset.record.json"
    record_path.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    track = dict(
        id=sweep,
        case=case,
        exterior="authored-gravid-abdomen",
        voxelMm=1.5,
        parts=[dict(id="placenta")],
        sceneAssets={"torso": pin},
    )
    manifest = tmp_path / study / "gestational-tracks.json"
    manifest.parent.mkdir(parents=True)

    def graph(config):
        # The reader sees the merged track. DeliveryGraph must also use inherited stage scale.
        defaults = {key: config[key] for key in ("case", "exterior", "voxelMm")}
        local = {key: val for key, val in config.items() if key not in defaults}
        manifest.write_text(
            json.dumps(dict(stages={"mid": defaults}, tracks=[local | {"pregnancyStage": "mid"}]))
        )
        return read_consumers(tmp_path)

    consumer = graph(track).get(f"ultrasound:sweep:gestational-tracks:{sweep}")
    assert consumer is not None
    assert consumer.pins[0].requirement_id == "part:torso"
    assert module.scene_assets(track) == {"torso": raw}
    for change, error in (
        ({"case": "authored-pregnancy-32-weeks"}, "exact native"),
        ({"case": "unknown-case"}, "exact native"),
        ({"id": "pregnancy-mid-heart"}, "exact native"),
        ({"exterior": "fitted-atlas"}, "authored-gravid-abdomen"),
        ({"voxelMm": 1.0}, "track scale"),
        ({"sceneAssets": {"placenta": pin}}, "belongs in the torso slot"),
        (
            {"sceneAssets": {"torso": pin | {"registration": "illustrative"}}},
            "native",
        ),
    ):
        config = track | change
        with pytest.raises(AssetKitError, match=error):
            graph(config)
        with pytest.raises(ValueError, match=error):
            module.scene_assets(config)

    resolved = AssetRegistry.load(tmp_path).resolve_export(
        pin["asset"], pin["revision"], pin["export"]
    )
    assert resolved is not None and resolved[2].parts[0].selectors == ()
    for invalid_parts in (["placenta"], ["torso", "undeclared"]):
        export["partIds"] = invalid_parts
        record_path.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
        with pytest.raises(AssetKitError, match="whole authored torso part"):
            graph(track)
        with pytest.raises(AssetKitError, match="whole authored torso part"):
            module.scene_assets(track)
    export["partIds"] = ["torso"]
    record_path.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))

    frame["millimetresPerUnit"] = 1.0
    record_path.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    for read in (graph, module.scene_assets):
        with pytest.raises(AssetKitError, match="track scale"):
            read(track | {"voxelMm": True})
    frame["millimetresPerUnit"] = 1.5
    record_path.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))

    staged = tmp_path / "staged"
    staged.mkdir()
    (staged / "torso.mesh").write_bytes(raw)
    assert module.scene_assets(track, staged) == {"torso": raw}
    (staged / "torso.mesh").write_bytes(raw[:-1] + b"x")
    with pytest.raises(AssetKitError, match="size or SHA-256 mismatch"):
        module.scene_assets(track, staged)
    payload.write_bytes(raw[:-1] + b"x")
    with pytest.raises(AssetKitError, match="exact packed mesh identity"):
        graph(track)
    with pytest.raises(AssetKitError, match="exact packed mesh identity"):
        module.scene_assets(track)


def test_fitted_torso_pin_uses_its_exact_standalone_route_and_grid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = Path(__file__).resolve().parents[3]
    study = Path("experiments/ultrasound-sweep")
    relative = study / "scene_assets.py"
    spec = importlib.util.spec_from_file_location("scene_assets", repo / relative)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "HERE", (tmp_path / study))

    case_path = Path("assemblies/workshop-s1233/inputs.json")
    case_doc = json.loads((repo / case_path).read_bytes())
    grid = {field: case_doc[field] for field in ("case", "shape", "rasMmFromVoxel")}
    for path in (study / "exterior-atlas.json", case_path):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((repo / path).read_bytes())
    owner = tmp_path / "models/skin"
    owner.mkdir(parents=True)
    raw = struct.pack("<2I9f3I", 3, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 2)
    (owner / "torso.mesh").write_bytes(raw)
    frame = dict(convention="voxel-index", units="voxel", sweep="liver")
    affine: list[list[float]] = grid["rasMmFromVoxel"]
    digest = hashlib.sha256(raw).hexdigest()
    export = dict(
        id="torso",
        variant="fitted",
        format="mesh",
        localPath="torso.mesh",
        partIds=["skin"],
        voxelGrid=grid | {"case": "s1233"},
        sha256=digest,
        bytes=len(raw),
        triangles=1,
    )
    identity = dict(
        asset="anatomy:bp3d:skin", revision="liver-fit-r01", export="torso", registration="native"
    )
    record = dict(
        assetId=identity["asset"],
        title="Skin",
        kind="model",
        parts=[dict(partId="skin", label="Skin", selectors=["FJ2810 skin"])],
        revisions=[
            dict(
                revisionId=identity["revision"],
                status="draft",
                frame=frame,
                exports=[export],
            )
        ],
    )
    record_file = owner / "asset.record.json"
    record_file.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    track = dict(
        id="liver",
        title="Liver",
        case="s1233",
        exterior="fitted-atlas",
        parts=[dict(id="liver")],
        sceneAssets={"torso": identity},
    )
    manifest = tmp_path / study / "fixture-tracks.json"
    manifest.write_text(json.dumps({"sweeps": [track]}))
    graph = read_consumers(tmp_path)
    consumer = graph.get("ultrasound:sweep:fixture-tracks:liver")
    assert consumer is not None
    assert [requirement.id for requirement in consumer.requirements] == ["part:torso", "part:liver"]
    assert consumer.pins[0].requirement_id == "part:torso"
    assert module.scene_assets(track) == {"torso": raw}

    registry = AssetRegistry.load(tmp_path)
    fitted_ref = ExportRef(
        asset=identity["asset"], revision=identity["revision"], export=identity["export"]
    )
    case_grid = VoxelGrid.model_validate(grid)
    assert registry.require_voxel_export(fitted_ref, case_grid, sweep="liver").sha256 == digest
    for other_sweep in (None, "kidney-right"):
        with pytest.raises(AssetKitError, match="scoped to that sweep"):
            registry.require_voxel_export(fitted_ref, case_grid, sweep=other_sweep)

    wrong_route = track | {"id": "kidney-right"}
    manifest.write_text(json.dumps({"sweeps": [wrong_route]}))
    with pytest.raises(AssetKitError, match="scoped to that sweep"):
        read_consumers(tmp_path)
    with pytest.raises(AssetKitError, match="scoped to that sweep"):
        module.scene_assets(wrong_route)
    with pytest.raises(AssetKitError, match="Duplicate implicit torso"):
        module.scene_assets(track | {"parts": [dict(id="torso")]})

    assert module.scene_assets(track | {"sceneAssets": {}}) == {}
    with pytest.raises(ValueError, match="outside authored raster parts"):
        module.scene_assets(track | {"rasterSceneAssets": ["torso"]})
    with pytest.raises(AssetKitError, match="Duplicate implicit torso"):
        module.scene_assets(track | {"sceneAssets": {}, "parts": [dict(id="torso")]})
    for route, reason in (
        ("liver", "belongs in the torso slot"),
        ("kidney-right", "scoped to that sweep"),
    ):
        mislabeled = track | {"id": route, "sceneAssets": {"liver": identity}}
        manifest.write_text(json.dumps({"sweeps": [mislabeled]}))
        with pytest.raises(AssetKitError, match=reason):
            module.scene_assets(mislabeled)
        with pytest.raises(AssetKitError, match=reason):
            read_consumers(tmp_path)

    staged = tmp_path / "staged"
    staged.mkdir()
    (staged / "torso.mesh").write_bytes(raw)
    assert module.scene_assets(track, staged) == {"torso": raw}
    (staged / "torso.mesh").write_bytes(raw[:-1] + b"x")
    with pytest.raises(AssetKitError, match="size or SHA-256 mismatch"):
        module.scene_assets(track, staged)

    frame["units"] = "mm"
    record_file.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    with pytest.raises(AssetKitError, match="exact native s1233 voxel coordinates"):
        module.scene_assets(track)
    frame["units"] = "voxel"
    affine[0][3] += 1.5
    record_file.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    with pytest.raises(AssetKitError, match="exact native s1233 voxel coordinates"):
        module.scene_assets(track)
    record_file.unlink()
    with pytest.raises(ValueError, match="Missing AssetKit torso export"):
        module.scene_assets(track)


def test_legacy_sweeps_and_reviewed_stops_are_not_projected(tmp_path: Path) -> None:
    path = tmp_path / "experiments/ultrasound-sweep/test-tracks.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"sweeps": [{"id": "old", "parts": ["example"]}]}))
    stops = tmp_path / "lessons/body-systems/reviewed-stops.json"
    stops.parent.mkdir(parents=True)
    stops.write_text(
        json.dumps({"stops": [{"system": "demo", "detail": "stop", "action": "Inspect"}]})
    )
    assert not Workspace.load(tmp_path).delivery.consumers


def test_voxel_port_can_require_an_exact_slot_in_the_same_sweep(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = Path(__file__).resolve().parents[3]
    study = Path("experiments/ultrasound-sweep")
    spec = importlib.util.spec_from_file_location("scene_assets", repo / study / "scene_assets.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "HERE", tmp_path / study)
    (tmp_path / study).mkdir(parents=True)
    case_path = Path("assemblies/workshop-s1233/inputs.json")
    (tmp_path / case_path).parent.mkdir(parents=True)
    case = (repo / case_path).read_bytes()
    (tmp_path / case_path).write_bytes(case)
    grid = {key: json.loads(case)[key] for key in ("case", "shape", "rasMmFromVoxel")}
    frame = dict(convention="voxel-index", units="voxel", sweep="aortic-screening")
    owner = Path("models/iliac")
    (tmp_path / owner).mkdir(parents=True)
    sides = ("left", "right")
    slots = [f"iliac_artery_{side}" for side in sides]
    content, ports, refs = {}, [], {}
    for index, (side, slot) in enumerate(zip(sides, slots, strict=True)):
        part = slot.replace("_", "-")
        path = owner / f"{side}.mesh"
        raw = struct.pack("<2I9f3I", 3, 1, index, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 2)
        (tmp_path / path).write_bytes(raw)
        content[slot] = raw
        ports.append(
            dict(
                id=side,
                localPath=path.name,
                partIds=[part],
                format="mesh",
                voxelGrid=grid,
                frame=frame | {"slot": slot},
                sha256=hashlib.sha256(raw).hexdigest(),
                bytes=len(raw),
            )
        )
        refs[slot] = dict(
            asset="anatomy:test:iliac", revision="r01", export=side, registration="native"
        )
    record = tmp_path / owner / "asset.record.json"
    doc = dict(
        assetId="anatomy:test:iliac",
        title="Iliac",
        kind="model",
        parts=[dict(partId=slot.replace("_", "-"), label=slot) for slot in slots],
        revisions=[dict(revisionId="r01", frame=frame, exports=ports)],
    )
    record.write_text(json.dumps({"schemaVersion": 2, "assets": [doc]}))
    track = dict(
        id="aortic-screening", title="Screening", case="s1233", parts=slots, sceneAssets=refs
    )
    track_path = tmp_path / study / "fixture-tracks.json"
    track_path.write_text(json.dumps(dict(sweeps=[track])))
    assert module.scene_assets(track) == content
    assert read_consumers(tmp_path).get("ultrasound:sweep:fixture-tracks:aortic-screening")
    a, b = slots
    swapped = track | {"sceneAssets": {a: refs[b], b: refs[a]}}
    track_path.write_text(json.dumps(dict(sweeps=[swapped])))
    for port in ports:
        (tmp_path / owner / port["localPath"]).write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{port['sha256']}\nsize {port['bytes']}\n"
        )
    with pytest.raises(AssetKitError, match="requires the exact slot 'iliac_artery_right'"):
        read_consumers(tmp_path)
    with pytest.raises(AssetKitError, match="requires the exact slot 'iliac_artery_right'"):
        module.scene_assets(swapped)
    for slot, port in zip(slots, ports, strict=True):
        (tmp_path / owner / port["localPath"]).write_bytes(content[slot])
        del port["frame"]["slot"]
    record.write_text(json.dumps({"schemaVersion": 2, "assets": [doc]}))
    assert module.scene_assets(swapped) == {a: content[b], b: content[a]}


def test_legacy_workshop_manifest_does_not_register_an_asset(tmp_path: Path) -> None:
    manifest = tmp_path / "body/anatomy-workshop-r1/body-3d-delivery/manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"assets": [{"id": "liver", "file": "liver.glb"}]}))
    assert not AssetRegistry.load(tmp_path).assets
