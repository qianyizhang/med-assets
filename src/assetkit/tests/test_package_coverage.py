"""Only explicit package exports enter the registry."""

import hashlib
import json
from pathlib import Path

from assetkit import ShowAssetResult, UnknownTargetResult, Workspace


def test_directory_files_cannot_become_assets(tmp_path: Path):
    parent = "models/study"
    child = f"{parent}/child"
    owned = f"{parent}/owned.glb"
    nested_owned = f"{child}/owned.glb"
    legacy = f"{parent}/retained.glb"
    for path in (owned, nested_owned, legacy):
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"fixture")
    (tmp_path / parent / "linked.glb").symlink_to(tmp_path / nested_owned)

    for owner, name, payload in ((parent, "parent", owned), (child, "child", nested_owned)):
        record = {
            "assetId": f"anatomy:fixture:{name}",
            "sources": [{"sourceId": "base", "title": "fixture"}],
            "revisions": [
                {
                    "revisionId": "r01",
                    "sourceIds": ["base"],
                    "exports": [
                        {
                            "id": "main",
                            "localPath": Path(payload).name,
                            "sha256": hashlib.sha256(b"fixture").hexdigest(),
                            "bytes": 7,
                        }
                    ],
                }
            ],
        }
        (tmp_path / owner / "asset.record.json").write_text(
            json.dumps({"schemaVersion": 2, "assets": [record]})
        )

    workspace = Workspace.load(tmp_path)
    assert isinstance(workspace.show(legacy), UnknownTargetResult)
    files = workspace.find("study").undeclared_files
    assert [row["path"] for row in files] == [legacy]
    assert files[0]["availability"] == "Local"
    assert not workspace.find("unrelated").undeclared_files
    parent_view = workspace.show(parent)
    assert isinstance(parent_view, ShowAssetResult)
    assert parent_view.asset.id == "anatomy:fixture:parent"
    assert workspace.impact(owned).matched_assets == ("anatomy:fixture:parent",)
    assert workspace.impact(nested_owned).matched_assets == ("anatomy:fixture:child",)
    assert isinstance(workspace.show(f"{parent}/linked.glb"), UnknownTargetResult)
    assert workspace.impact(parent).matched_assets == ("anatomy:fixture:parent",)
    assert {item.status for item in workspace.find("study").assets} == {"draft"}


def test_retained_anatomy_paths_do_not_become_packages():
    workspace = Workspace.load(Path(__file__).resolve().parents[3])
    path = "models/liver/exports/metadata-cleanup-r01/liver.glb"
    assert isinstance(workspace.show(path), UnknownTargetResult)
    original_skeleton = "models/skeleton/exports/source-candidate-03/skeleton_source_frame.glb"
    skeleton_view = workspace.show(original_skeleton)
    assert isinstance(skeleton_view, ShowAssetResult)
    assert skeleton_view.asset.source_manifest == "models/skeleton/asset.record.json"
    skeleton_impact = workspace.impact("anatomy:bp3d:skeleton@source-candidate-03:skeleton")
    assert skeleton_impact.matched_export_paths == (original_skeleton,)

    skin_owners = {
        "models/skin/exports/teaching-economy-r01/skin_source_frame.glb": "models/skin/asset.record.json",
        "models/skin/nail-study-r02/nail.glb": "models/skin/nail-study-r02/asset.record.json",
    }
    for path, owner in skin_owners.items():
        view = workspace.show(path)
        assert isinstance(view, ShowAssetResult)
        assert view.asset.source_manifest == owner
        assert workspace.impact(path).matched_export_paths == (path,)

    selected = {selection.export_path: selection for selection in workspace.curation.selections}
    r2_paths = {item.path for item in workspace.plan_r2_sync()}
    expected_defaults = {
        "models/skin/exports/teaching-economy-r01/skin_source_frame.glb",
        "models/skin/nail-study-r02/nail.glb",
        "models/skeleton/exports/teaching-economy-r01/skeleton_source_frame.glb",
    }
    assert expected_defaults <= selected.keys()
    assert expected_defaults <= r2_paths
