"""Architecture and acceptance checks for the maintained library."""

import ast
import graphlib
import hashlib
import inspect
import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from assetkit.cli import app
from assetkit.delivery import Consumer
from assetkit.errors import AssetKitError
from assetkit.library import inspect_library, review_preview
from assetkit.readers import read_consumers
from assetkit.registry import AssetRegistry
from assetkit.server import Library
from assetkit.workspace import Workspace
from med_assets.delivery_catalog import DELIVERY_CACHE, DELIVERY_INDEX
from med_assets.derivatives import DISPLAY_DERIVATIVES, AssessmentIdentities

KIT = Path(__file__).resolve().parents[1]


def test_import_direction():
    """Count local imports, too. Imports used only for type hints are not runtime edges."""
    core = set(
        [
            "blobs",
            "declarations",
            "discovery",
            "entities",
            "errors",
            "evidence",
            "models",
            "package_records",
            "registry",
            "recovery",
            "inventory",
            "delivery",
            "curation",
            "vocab",
        ]
    )
    adapters = {"gallery", "body_systems", "ultrasound", "ultrasound_reviews", "sweep_loads"}
    graph: dict[str, set[str]] = {}
    for p in KIT.glob("*.py"):
        if p.stem.startswith("__"):
            continue
        tree = ast.parse(p.read_bytes())
        for stmt in ast.walk(tree):
            if isinstance(stmt, ast.If) and ast.unparse(stmt.test) == "TYPE_CHECKING":
                stmt.body = []
        edges = graph[p.stem] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if node.level == 1 or mod.startswith("assetkit."):
                    edges.add(mod.removeprefix("assetkit.").split(".")[0])
            if isinstance(node, ast.Import):
                edges.update(
                    alias.name.split(".")[1]
                    for alias in node.names
                    if alias.name.startswith("assetkit.")
                )
        if p.stem in core:
            assert edges <= core, (p.stem, edges - core)
        if p.stem == "server":
            assert edges <= {"library", "errors", "blobs", "similarity"}
        if p.stem in adapters:
            assert not (edges & adapters - {"ultrasound"}), (p.stem, edges)
    assert tuple(graphlib.TopologicalSorter(graph).static_order())
    assert "include_legacy_adapters" not in inspect.signature(AssetRegistry.load).parameters
    assert "include_legacy_adapters" not in inspect.signature(Workspace.load).parameters
    assert CliRunner().invoke(app, ["--native-only", "validate"]).exit_code != 0


def fixture(repo: Path) -> Path:
    payload = repo / "models/sample/data.mesh"
    payload.parent.mkdir(parents=True)
    payload.write_bytes(b"abcdefgh")
    pin = {
        "id": "model",
        "localPath": payload.name,
        "bytes": 8,
        "sha256": hashlib.sha256(payload.read_bytes()).hexdigest(),
    }
    meta = {
        "assetId": "anatomy:demo:organ",
        "title": "Example",
        "defaultRevision": "v1",
        "revisions": [{"revisionId": "v1", "status": "maintained", "exports": [pin]}],
    }
    record = payload.with_name("asset.record.json")
    record.write_text(json.dumps({"schemaVersion": 2, "assets": [meta]}))
    lock = repo / "sites/anatomy-gallery/viewer.lock.json"
    lock.parent.mkdir(parents=True)
    lock.write_text('{"resources":[]}')
    return payload


def test_index_refresh_preserves_authoritative_media_identity(tmp_path):
    payload = fixture(tmp_path)
    library = Library(tmp_path)
    item = json.loads(library.snapshot())["items"][0]
    media = item["exports"][0]["url"]
    assert item["default"] == "v1" and item["status"] == "maintained"
    assert library.resource(media)[1] == payload.read_bytes()
    assert (
        json.loads(CliRunner().invoke(app, ["--repo", str(tmp_path), "library"]).stdout)["items"][
            0
        ]["id"]
        == item["id"]
    )
    for route in ("/.git/config", "/../AGENTS.md", "/models/sample/data.mesh"):
        with pytest.raises(FileNotFoundError):
            library.resource(route)
    payload.write_bytes(b"abcdefgh"[::-1])
    with pytest.raises(AssetKitError):
        library.resource(media)
    item = json.loads(library.snapshot(True))["items"][0]
    assert item["exports"][0]["storage"] == "mismatch"
    assert any(f["severity"] == "Issue" for f in item["findings"])
    with pytest.raises(FileNotFoundError):
        library.resource(media)
    with pytest.raises(AssetKitError):
        Workspace.check_contracts(tmp_path)


def test_rule_and_consumer_registration(tmp_path):
    fixture(tmp_path)
    graph = read_consumers(
        tmp_path,
        readers=(
            lambda repo, registry: [
                Consumer(id="story", kind="lesson-stop", title="Story", owner_path="lesson.json")
            ],
        ),
    )
    assert [c.id for c in graph.consumers] == ["story"]
    assert not inspect_library(tmp_path, rules=())["items"][0]["findings"]


@pytest.mark.parametrize(
    "status,default",
    [("draft", "v1"), ("maintained", None), ("retained", None), ("deprecated", None)],
)
def test_invalid_revision_state(tmp_path, status, default):
    p = fixture(tmp_path).with_name("asset.record.json")
    doc = json.loads(p.read_bytes())
    doc["assets"][0]["defaultRevision"] = default
    doc["assets"][0]["revisions"][0]["status"] = status
    p.write_text(json.dumps(doc))
    with pytest.raises(AssetKitError):
        Workspace.check_contracts(tmp_path)


def test_only_verified_recovery_bytes_fill_a_missing_export(tmp_path):
    payload = fixture(tmp_path)
    record = payload.with_name("asset.record.json")
    data = json.loads(record.read_bytes())
    pin = data["assets"][0]["revisions"][0]["exports"][0]
    digest = pin["sha256"]
    pin["recovery"] = {"kind": "gallery", "route": f"/assets/{digest}/{payload.name}"}
    record.write_text(json.dumps(data))
    entry = {"sha256": digest, "bytes": pin["bytes"], "name": payload.name}
    index = tmp_path / DELIVERY_INDEX
    index.parent.mkdir(parents=True)
    index.write_text(json.dumps({"assets": [entry]}))
    cached = tmp_path / DELIVERY_CACHE / digest
    cached.parent.mkdir(parents=True)
    raw = payload.read_bytes()
    payload.unlink()
    library = Library(tmp_path)

    def export():
        return json.loads(library.snapshot(True))["items"][0]["exports"][0]

    assert "url" not in export()
    cached.write_bytes(raw)
    row = export()
    assert row["storage"] == "verified"
    assert row["path"] == "models/sample/data.mesh"
    assert row["checkoutPath"] == str(cached.relative_to(tmp_path))
    assert library.resource(row["url"])[1] == raw
    cached.write_bytes(raw[::-1])
    with pytest.raises(AssetKitError):
        library.resource(row["url"])
    assert export()["storage"] == "mismatch"
    cached.write_bytes(raw)
    payload.write_bytes(raw[::-1])
    assert "url" not in export()


def test_review_preview_respects_original_and_display_identities(tmp_path):
    def pin(name, data):
        return {"path": name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}

    original = pin("view.png", b"master")
    display = pin("view.webp", b"display")
    record = {"source": original, "output": display, "outputTracked": True, "recipe": "webp"}
    index = tmp_path / DISPLAY_DERIVATIVES
    index.parent.mkdir(parents=True)
    index.write_text(json.dumps({"schemaVersion": 1, "derivatives": [record]}))
    identities = AssessmentIdentities(tmp_path)
    (tmp_path / "view.webp").write_bytes(b"display")
    assert review_preview(tmp_path, original, identities) == display
    assert review_preview(tmp_path, pin("view.png", b"changed"), identities) is None
    cached = tmp_path / DELIVERY_CACHE / original["sha256"]
    cached.parent.mkdir(parents=True)
    cached.write_bytes(b"master")
    assert review_preview(tmp_path, original, identities) == {
        **original,
        "checkoutPath": str(cached.relative_to(tmp_path)),
    }
    cached.write_bytes(b"broken")
    assert review_preview(tmp_path, original, identities) is None
    (tmp_path / "view.png").write_bytes(b"master")
    assert review_preview(tmp_path, original, identities) == original
