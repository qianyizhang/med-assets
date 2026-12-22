"""Tests for AssetKit inventory footprint and duplication analysis."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from assetkit import (
    Asset,
    AssetRegistry,
    Consumer,
    CoordinateFrame,
    DeliveryGraph,
    Export,
    Part,
    Pin,
    Provenance,
    Revision,
    build_inventory,
    format_inventory_report,
)
from assetkit.cli import app

REPO = Path(__file__).resolve().parents[3]


def _authored_frame(case: str, sweep: str) -> CoordinateFrame:
    return CoordinateFrame(
        convention="authored-sweep",
        units="scene-unit",
        axes=("right-handed", "+X right", "+Y anterior", "+Z superior"),
        case=case,
        sweep=sweep,
        millimetres_per_unit=1.0,
    )


def _sample_registry_and_delivery() -> tuple[AssetRegistry, DeliveryGraph]:
    exact_sha = "a" * 64
    torso_survey_sha = "b" * 64
    torso_focused_sha = "c" * 64
    torso_axilla_sha = "d" * 64
    skin_r1_sha = "e" * 64
    skin_r2_sha = "f" * 64
    generic_sha_1 = "1" * 64
    generic_sha_2 = "2" * 64
    blend_sha_1 = "3" * 64
    blend_sha_2 = "4" * 64

    breast = Asset(
        id="anatomy:authored:breast",
        title="Breast ultrasound",
        kind="model",
        owner_dir="models/breast",
        concepts=("breast",),
        revisions=(
            Revision(
                id="torso-survey-r01",
                status="maintained",
                provenance=Provenance(source="HRA female skin v1.3", subject="hra-female"),
                frame=_authored_frame("hra-breast", "breast"),
                exports=(
                    Export(
                        id="torso",
                        path="models/breast/exports/torso-survey-r01/torso.mesh",
                        format="mesh",
                        sha256=torso_survey_sha,
                        bytes=2_600_000,
                        parts=(Part(id="torso", label="Torso"),),
                    ),
                    Export(
                        id="torso-source",
                        path="models/breast/exports/torso-survey-r01/torso.blend",
                        format="blend",
                        sha256=blend_sha_1,
                        bytes=500_000,
                    ),
                ),
            ),
            Revision(
                id="torso-focused-r01",
                status="maintained",
                provenance=Provenance(source="HRA female skin v1.3", subject="hra-female"),
                frame=_authored_frame("hra-breast", "breast-subareolar"),
                exports=(
                    Export(
                        id="torso",
                        path="models/breast/exports/torso-focused-r01/torso.mesh",
                        format="mesh",
                        sha256=torso_focused_sha,
                        bytes=2_700_000,
                        parts=(Part(id="torso", label="Torso"),),
                    ),
                    Export(
                        id="torso-source",
                        path="models/breast/exports/torso-focused-r01/torso.blend",
                        format="blend",
                        sha256=blend_sha_2,
                        bytes=510_000,
                    ),
                ),
            ),
            Revision(
                id="ovary-copy-r01",
                status="maintained",
                exports=(
                    Export(
                        id="donor-shell",
                        path="models/breast/exports/ovary-copy-r01/donor.mesh",
                        format="mesh",
                        sha256=exact_sha,
                        bytes=100_000,
                    ),
                ),
            ),
        ),
    )

    axilla = Asset(
        id="anatomy:authored:axilla",
        title="Axilla ultrasound",
        kind="model",
        owner_dir="models/axilla",
        revisions=(
            Revision(
                id="torso-r01",
                status="maintained",
                provenance=Provenance(source="HRA female skin v1.3", subject="hra-female"),
                frame=_authored_frame("hra-axilla", "axilla"),
                exports=(
                    Export(
                        id="torso",
                        path="models/axilla/exports/torso-r01/torso.mesh",
                        format="mesh",
                        sha256=torso_axilla_sha,
                        bytes=2_500_000,
                        parts=(Part(id="torso", label="Torso"),),
                    ),
                    Export(
                        id="donor-copy",
                        path="models/axilla/exports/torso-r01/donor-copy.mesh",
                        format="mesh",
                        sha256=exact_sha,
                        bytes=100_000,
                    ),
                ),
            ),
        ),
    )

    skin = Asset(
        id="anatomy:bp3d:skin",
        title="BP3D skin",
        kind="model",
        owner_dir="models/skin",
        revisions=(
            Revision(
                id="r01",
                status="draft",
                exports=(
                    Export(
                        id="envelope",
                        path="models/skin/exports/r01/skin.glb",
                        format="glb",
                        sha256=skin_r1_sha,
                        bytes=4_000_000,
                        parts=(Part(id="skin", label="Skin"),),
                    ),
                ),
            ),
            Revision(
                id="r02",
                status="maintained",
                exports=(
                    Export(
                        id="envelope",
                        path="models/skin/exports/r02/skin.glb",
                        format="glb",
                        sha256=skin_r2_sha,
                        bytes=3_000_000,
                        parts=(Part(id="skin", label="Skin"),),
                    ),
                ),
            ),
        ),
    )

    # Generic teaching exports with no specific part or concept should not form a noisy cluster.
    generic_a = Asset(
        id="anatomy:misc:alpha",
        title="Alpha",
        kind="model",
        owner_dir="models/alpha",
        revisions=(
            Revision(
                id="r01",
                exports=(
                    Export(
                        id="teaching",
                        path="models/alpha/exports/r01/teaching.glb",
                        format="glb",
                        sha256=generic_sha_1,
                        bytes=900_000,
                    ),
                ),
            ),
        ),
    )
    generic_b = Asset(
        id="anatomy:misc:beta",
        title="Beta",
        kind="model",
        owner_dir="models/beta",
        revisions=(
            Revision(
                id="r01",
                exports=(
                    Export(
                        id="teaching",
                        path="models/beta/exports/r01/teaching.glb",
                        format="glb",
                        sha256=generic_sha_2,
                        bytes=900_000,
                    ),
                ),
            ),
        ),
    )

    registry = AssetRegistry(assets=(breast, axilla, skin, generic_a, generic_b))
    delivery = DeliveryGraph(
        consumers=(
            Consumer(
                id="ultrasound:sweep:breast",
                title="Breast sweep",
                kind="ultrasound-sweep",
                owner_path="experiments/ultrasound-sweep/README.md",
                pins=(
                    Pin(
                        asset_id="anatomy:authored:breast",
                        revision_id="torso-survey-r01",
                        export_id="torso",
                    ),
                    Pin(
                        asset_id="anatomy:bp3d:skin",
                        revision_id="r02",
                        export_id="envelope",
                    ),
                ),
            ),
            Consumer(
                id="ultrasound:sweep:breast-subareolar",
                title="Breast subareolar",
                kind="ultrasound-sweep",
                owner_path="experiments/ultrasound-sweep/README.md",
                pins=(
                    Pin(
                        asset_id="anatomy:authored:breast",
                        revision_id="torso-focused-r01",
                        export_id="torso",
                    ),
                ),
            ),
        )
    )
    return registry, delivery


def test_inventory_detects_exact_and_near_duplicates() -> None:
    registry, delivery = _sample_registry_and_delivery()
    report = build_inventory(registry, delivery)

    assert report.summary.assets == 5
    assert report.summary.exact_duplicate_groups == 1
    assert report.summary.exact_duplicate_redundant_bytes == 100_000
    assert report.exact_duplicates[0].export_count == 2

    cluster_map = {c.key: c for c in report.near_duplicates}
    assert set(cluster_map) == {"torso", "skin"}

    torso = cluster_map["torso"]
    assert torso.export_count == 3
    assert torso.unique_hashes == 3
    assert torso.active_exports == 2
    assert torso.asset_count == 2
    assert torso.total_bytes == 7_800_000
    assert torso.checkout_bytes == 0  # Unverified in-memory declarations.
    assert torso.donors == ("HRA female skin v1.3",)
    assert torso.frames == ("authored-sweep",)

    skin = cluster_map["skin"]
    assert skin.export_count == 2
    assert skin.active_exports == 1
    assert skin.asset_count == 1


def test_inventory_filters_cross_asset_min_bytes_and_query() -> None:
    registry, delivery = _sample_registry_and_delivery()

    cross = build_inventory(registry, delivery, cross_asset_only=True)
    assert [c.key for c in cross.near_duplicates] == ["torso"]

    big = build_inventory(registry, delivery, min_cluster_bytes=7_500_000)
    assert [c.key for c in big.near_duplicates] == ["torso"]

    filtered = build_inventory(registry, delivery, query="breast")
    assert filtered.summary.assets == 1
    assert [c.key for c in filtered.near_duplicates] == ["torso"]
    assert filtered.near_duplicates[0].export_count == 2


def test_format_inventory_report_modes() -> None:
    registry, delivery = _sample_registry_and_delivery()
    report = build_inventory(registry, delivery)

    full = format_inventory_report(report, limit=5)
    assert "AssetKit Inventory" in full
    assert "Exact Hash Duplicates" in full
    assert "Near-Duplicate Mesh Clusters" in full
    assert "Heaviest Assets" in full
    assert "Multi-Revision Assets" in full
    assert "2/3" in full

    dupes_only = format_inventory_report(report, dupes_only=True, verbose=True)
    assert "Heaviest Assets" not in dupes_only
    assert "[torso]" in dupes_only
    assert "torso-focused-r01:torso" in dupes_only


def test_cli_inventory_live_repo_json() -> None:
    json_result = CliRunner().invoke(
        app, ["--repo", str(REPO), "inventory", "--cross-asset", "--json"]
    )
    assert json_result.exit_code == 0, json_result.output
    payload = json.loads(json_result.output)
    assert payload["summary"]["assets"] > 0
    assert any(c["key"] == "torso" for c in payload["nearDuplicates"])
    assert all(c["assetCount"] >= 2 for c in payload["nearDuplicates"])


def test_inventory_separates_aliases_pointers_recovery_and_missing_inputs() -> None:
    from assetkit.recovery import GalleryRecovery

    def export(name: str, size: int, status: str, *, recovery: bool = False) -> Export:
        digest = name[0] * 64
        return Export(
            id=name,
            path=f"models/test/{name}.glb",
            format="glb",
            sha256=digest,
            bytes=size,
            storage_status=status,
            recovery=GalleryRecovery(kind="gallery", route=f"/assets/{digest}/{name}.glb")
            if recovery
            else None,
        )

    original = export("a", 11, "verified")
    retained = (
        export("b", 17, "pointer-match"),
        export("c", 23, "missing", recovery=True),
        export("d", 29, "missing"),
        export("e", 31, "mismatch", recovery=True),
    )
    asset = Asset(
        id="anatomy:test",
        title="Test",
        kind="model",
        owner_dir="models/test",
        revisions=(
            Revision(id="first", status="maintained", exports=(original,)),
            Revision(id="alias", status="maintained", exports=(original,)),
            Revision(id="comparison", status="retained", exports=retained),
        ),
    )
    registry = AssetRegistry(assets=(asset,))
    report = build_inventory(registry, DeliveryGraph())
    summary = report.summary
    assert summary.exports == 6 and not report.exact_duplicates
    assert summary.footprint.paths == 5
    assert summary.total_bytes == summary.footprint.declared_bytes == 122
    assert summary.footprint.unique_hash_bytes == 111
    assert summary.footprint.hydrated_bytes == 11
    assert summary.footprint.pointer_bytes == 17
    assert summary.footprint.recovery_only_bytes == 23
    assert summary.footprint.unverified_bytes == 60
    assert summary.by_storage == {"hydrated": 2, "pointer": 1, "recovery-only": 1, "unverified": 2}
    assert summary.footprint.checkout_bytes == 28
    assert summary.footprint.to_dict()["checkoutBytes"] == 28
    assert report.heaviest_assets[0].checkout_bytes == 28
    assert summary.footprint_by_lifecycle["maintained"].exports == 2
    control = build_inventory(registry, DeliveryGraph(), lifecycle="retained")
    assert control.summary.footprint == summary.footprint_by_lifecycle["retained"]
    assert control.summary.by_lifecycle == {"retained": 1}
    assert control.heaviest_assets[0].checkout_bytes == 17
    assert "Recovery only" in format_inventory_report(control)


def test_inventory_filters_by_revision_and_counts_only_matching_readers() -> None:
    registry, delivery = _sample_registry_and_delivery()
    filtered = build_inventory(registry, delivery, lifecycle="maintained", query="ovary-copy-r01")
    assert filtered.summary.exports == 1
    assert filtered.heaviest_assets[0].consumer_count == 0
    assert build_inventory(registry, delivery, lifecycle="draft").summary.exports == 3
    assert build_inventory(registry, delivery, lifecycle="retired").summary.exports == 0


def test_cli_inventory_rejects_unknown_lifecycle() -> None:
    result = CliRunner().invoke(app, ["--repo", str(REPO), "inventory", "--lifecycle", "stale"])
    assert result.exit_code == 2
    assert "Unknown lifecycle" in result.output
