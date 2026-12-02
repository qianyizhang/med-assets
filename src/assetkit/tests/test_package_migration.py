"""Exercise the explicit package migration plan and its failure boundary."""

import json
from hashlib import sha256
from pathlib import Path

import pytest
from typer.testing import CliRunner

from assetkit.cli import app
from assetkit.package_migration import preview_package_migration
from assetkit.registry import AssetRegistry, ExportRef


def record(repo, relative, asset_id, payload, **extra):
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "assetId": asset_id,
                "owner": str(Path(relative).parent),
                "revisions": [
                    {
                        "revisionId": "r01",
                        "exports": [
                            {"id": "mesh", "path": payload, "sha256": "a" * 64, "bytes": 42}
                        ],
                    }
                ],
            }
            | extra
        )
    )
    return path


def test_preview_combines_owners_deterministically_and_repeats_empty(tmp_path):
    target = "assembly/asset.record.json"
    left = "assembly/left/asset.record.json"
    right = "assembly/right/asset.record.json"
    paths = [
        record(tmp_path, left, "anatomy:test:left", "assembly/out/left.glb"),
        record(tmp_path, right, "anatomy:test:right", "assembly/out/right.glb"),
    ]
    mapping = {
        "packages": [
            {
                "target": target,
                "records": [right, left],
                "assetIds": ["anatomy:test:left", "anatomy:test:right"],
            }
        ]
    }
    before = [p.read_bytes() for p in paths]
    first = preview_package_migration(tmp_path, mapping)
    mapping["packages"][0]["records"].reverse()
    assert not first["issues"] and first == preview_package_migration(tmp_path, mapping)
    assert [p.read_bytes() for p in paths] == before
    result = first["writes"][target]
    mapping["packages"][0]["resultSha256"] = sha256(
        json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    (tmp_path / target).write_text(json.dumps(result))
    for path in paths:
        path.unlink()
    assert preview_package_migration(tmp_path, mapping) == {
        "issues": [],
        "inputs": {},
        "writes": {},
        "retires": {},
    }
    ref = ExportRef(asset="anatomy:test:left", revision="r01", export="mesh")
    local_path = AssetRegistry.discover(tmp_path).require_export(ref).local_path
    assert local_path == tmp_path.resolve() / "assembly/out/left.glb"
    result["assets"][0]["revisions"][0]["exports"][0]["bytes"] += 1
    (tmp_path / target).write_text(json.dumps(result))
    assert preview_package_migration(tmp_path, mapping)["issues"]


def test_preview_reports_all_unknown_fields_and_ambiguous_ownership(tmp_path):
    source = "assembly/left/asset.record.json"
    target = "assembly/asset.record.json"
    record(
        tmp_path,
        source,
        "anatomy:test:left",
        "assembly/nested/left.glb",
        unmappedOne=True,
        sources=[{"sourceId": "input", "unmappedTwo": "file"}],
    )
    record(
        tmp_path,
        "assembly/nested/asset.record.json",
        "anatomy:test:nested",
        "assembly/nested/right.glb",
    )
    record(tmp_path, "other/asset.record.json", "anatomy:test:left", "other/right.glb")
    mapping = {"packages": [{"target": target, "records": [source]}]}
    path = tmp_path / "mapping.json"
    path.write_text(json.dumps(mapping))
    result = CliRunner().invoke(app, ["--repo", str(tmp_path), "migration-preview", str(path)])
    assert result.exit_code == 2
    report = json.loads(result.stdout)
    issues = report["issues"]
    assert any("Ambiguous owner for anatomy:test:left" in issue for issue in issues)
    assert any("Ambiguous owner for assembly/nested/left.glb" in issue for issue in issues)
    assert any(issue.endswith(".unmappedOne") for issue in issues)
    assert any(issue.endswith(".unmappedTwo") for issue in issues)
    assert report["writes"] == report["retires"] == {}
    assert not (tmp_path / target).exists()


def test_preview_refuses_unsafe_proposed_export(tmp_path):
    source = "assembly/left/asset.record.json"
    record(tmp_path, source, "anatomy:test:left", "assembly/link/left.glb")
    (tmp_path / "assembly/link").symlink_to(tmp_path)
    mapping = {"packages": [{"target": "assembly/asset.record.json", "records": [source]}]}
    report = preview_package_migration(tmp_path, mapping)
    assert report["issues"] and report["writes"] == report["retires"] == {}


@pytest.mark.parametrize(
    "change", ["bad-recovery", "incomplete-export", "excluded-target", "shared-package-owner"]
)
def test_preview_refuses_undiscoverable_proposals(tmp_path, change):
    source = "assembly/left/asset.record.json"
    target = "assembly/asset.record.json"
    path = record(tmp_path, source, "anatomy:test:left", "assembly/left.glb")
    doc = json.loads(path.read_bytes())
    mapping = {"packages": [{"target": target, "records": [source]}]}
    if change == "bad-recovery":
        doc["sources"] = [{"sourceId": "original", "bytes": 9, "sha256": "a" * 64}]
        mapping["sourceRecoveries"] = {
            "original": {"kind": "collection", "member": "missing-owner"}
        }
    elif change == "incomplete-export":
        doc["revisions"][0]["exports"][0].pop("sha256")
    elif change == "excluded-target":
        mapping["packages"][0]["target"] = ".artifacts/assembly/asset.record.json"
        doc["revisions"][0]["exports"][0]["path"] = ".artifacts/assembly/left.glb"
    else:
        record(tmp_path, "other/asset.record.json", "anatomy:test:right", "other/data/right.glb")
        mapping["sharedOwners"] = ["other/data"]
        doc["sources"] = [{"sourceId": "original", "path": "other/data/right.glb"}]
    path.write_text(json.dumps(doc))
    report = preview_package_migration(tmp_path, mapping)
    assert report["issues"] and not report["writes"] and not report["retires"]


def test_unused_mapping_entries_block_both_initial_and_repeat_previews(tmp_path):
    target = "package/asset.record.json"
    path = record(tmp_path, target, "anatomy:test:left", "package/file")
    group = {"target": target, "records": [target]}
    mapping = {"packages": [group]}
    result = preview_package_migration(tmp_path, mapping)["writes"][target]
    group["resultSha256"] = sha256(
        json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    mapping.update(
        sourceRecoveries={
            "typo": {"kind": "collection", "collection": "existing", "member": "old"}
        },
        sourceRefs={
            "unused/old": {"asset": "anatomy:test:left", "revision": "r01", "export": "mesh"}
        },
        evidenceRepins={"unused/readme": {"before": "a" * 64, "after": "b" * 64}},
    )
    for installed in (False, True):
        if installed:
            path.write_text(json.dumps(result))
        report = preview_package_migration(tmp_path, mapping)
        assert report["writes"] == report["retires"] == {}
        assert report["issues"] == [
            "Unmapped evidenceRepins entry: unused/readme",
            "Unmapped sourceRecoveries entry: typo",
            "Unmapped sourceRefs entry: unused/old",
        ]


def test_source_evidence_repin_preserves_size_and_requires_reviewed_bytes(tmp_path):
    target = "package/asset.record.json"
    evidence = "reviews/current.txt"
    original = b"prior instructions"
    current = b"fresh instructions"
    before = sha256(original).hexdigest()
    after = sha256(current).hexdigest()
    record(
        tmp_path,
        target,
        "anatomy:test:left",
        "package/file",
        sources=[
            {
                "sourceId": "base",
                "evidence": [{"path": evidence, "sha256": before, "bytes": len(original)}],
            }
        ],
    )
    path = tmp_path / evidence
    path.parent.mkdir()
    path.write_bytes(current)
    group = {"target": target, "records": [target]}
    mapping = {
        "packages": [group],
        "sharedOwners": ["reviews"],
        "evidenceRepins": {evidence: {"before": before, "after": after}},
    }
    report = preview_package_migration(tmp_path, mapping)
    assert not report["issues"]
    result = report["writes"][target]
    assert result["assets"][0]["sources"][0]["evidence"] == [
        {
            "path": {"owner": "reviews", "member": "current.txt"},
            "sha256": after,
            "bytes": len(current),
        }
    ]
    path.write_bytes(original)
    rejected = preview_package_migration(tmp_path, mapping)
    assert rejected["issues"] and not rejected["writes"]


def test_preview_moves_part_evidence_and_preserves_owned_artifact_boundary(tmp_path):
    target = "package/asset.record.json"
    source = record(
        tmp_path,
        target,
        "anatomy:test:left",
        "package/mesh",
        parts=[{"partId": "wall", "sourcePath": "reviews/shape.txt"}],
        artifacts=[{"path": "package/witness.json"}],
    )
    mapping = {"packages": [{"target": target, "records": [target]}], "sharedOwners": ["reviews"]}
    report = preview_package_migration(tmp_path, mapping)
    assert not report["issues"]
    (asset,) = report["writes"][target]["assets"]
    assert asset["parts"][0]["sourcePath"] == {"owner": "reviews", "member": "shape.txt"}
    assert asset["artifacts"][0]["path"] == "witness.json"
    document = json.loads(source.read_bytes())
    document["artifacts"][0]["path"] = "reviews/shape.txt"
    source.write_text(json.dumps(document))
    rejected = preview_package_migration(tmp_path, mapping)
    assert "outside proposed owner" in rejected["issues"][0]
    assert rejected["writes"] == {}
