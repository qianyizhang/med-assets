"""Read the actual replay declarations through AssetKit's query and verification boundaries."""

import json
from pathlib import Path

import pytest

from assetkit import AssetKitError, Workspace
from assetkit.readers import read_consumers
from assetkit.registry import AssetRegistry

REPO = Path(__file__).resolve().parents[3]


def test_impact_indexes_both_tissue_inputs_without_charging_a_runtime_load() -> None:
    workspace = Workspace.load(REPO)
    clinical = "anatomy:heart:cardiac-atlas@portable-motion-r01:clinical"
    maps = "anatomy:heart:cardiac-atlas-static@static-ed-r01:wall-pbr"
    reader = "recipe:anatomy:heart:cardiac-atlas@portable-motion-r01:tissue"
    for key in (clinical, maps):
        (usage,) = [use for use in workspace.impact(key).consumers if use.consumer_id == reader]
        assert usage.owner_path == "heart/Cardiac_Atlas_Animated/recipes/tissue-r01.json"
        assert all(pin.stage == "recipe" and pin.sha256 for pin in usage.pins)
    assert workspace.bundle(reader).items == ()
    workshop = workspace.impact("anatomy:workshop:s1233-body@r1:heart-detailed")
    assert {
        rev.revision_id
        for rev in workshop.derived_revisions
        if rev.asset_id == "anatomy:heart:opaque-exterior"
    } == {"static-r02"}
    assert workspace.impact("anatomy:workshop:s1233-body@r1:brain").derived_revisions == ()


def fixture(root: Path) -> dict[str, dict]:
    pins = {}
    for name in ("base", "copy"):
        owner = root / "models" / name
        (owner / "recipes").mkdir(parents=True)
        identity = {"sha256": name[0] * 64, "bytes": 24}
        ref = {"asset": f"anatomy:test:{name}", "revision": "r01", "export": "surface"}
        port = {"id": "surface", "localPath": "surface.glb", **identity}
        asset = {"assetId": ref["asset"], "revisions": [{"revisionId": "r01", "exports": [port]}]}
        (owner / "asset.record.json").write_text(
            json.dumps({"schemaVersion": 2, "assets": [asset]})
        )
        pins[name] = {"path": f"models/{name}/surface.glb", "ref": ref, **identity}
    return pins


def recipe(root: Path, source: dict, output: dict, owner: str = "copy") -> None:
    path = root / "models" / owner / "recipes" / "test.json"
    path.write_text(json.dumps({"operation": "normal-i8", "source": source, "output": output}))


def test_portable_recipe_rejects_ambiguous_or_stale_cross_package_inputs(tmp_path: Path) -> None:
    pins = fixture(tmp_path)
    registry = AssetRegistry.discover(tmp_path)
    src = pins["base"]
    recipe(tmp_path, src, pins["copy"])
    (consumer,) = read_consumers(tmp_path, registry=registry).consumers
    assert consumer.pins[0].asset_id == src["ref"]["asset"]
    for bad, error in (
        ({k: v for k, v in src.items() if k != "ref"}, "requires an export ref"),
        ({**src, "sha256": "d" * 64}, "Conflicting byte pin"),
        ({**src, "bytes": 25}, "Conflicting byte pin"),
        ({**src, "path": "models/base/another.glb"}, "Recipe path differs"),
    ):
        recipe(tmp_path, bad, pins["copy"])
        with pytest.raises(AssetKitError, match=error):
            read_consumers(tmp_path, registry=registry)


def test_portable_recipe_rejects_output_owned_elsewhere_and_cycles(tmp_path: Path) -> None:
    pins = fixture(tmp_path)
    registry = AssetRegistry.discover(tmp_path)
    recipe(tmp_path, pins["copy"], pins["base"])
    with pytest.raises(ValueError, match="another package"):
        read_consumers(tmp_path, registry=registry)
    recipe(tmp_path, pins["base"], pins["copy"])
    recipe(tmp_path, pins["copy"], pins["base"], "base")
    with pytest.raises(AssetKitError, match="Cycle in asset sources or portable recipes"):
        read_consumers(tmp_path, registry=registry)


def test_package_alias_requires_its_specific_revision(tmp_path: Path) -> None:
    pins = fixture(tmp_path)
    path = tmp_path / "models/base/asset.record.json"
    document = json.loads(path.read_bytes())
    revisions = document["assets"][0]["revisions"]
    revisions.append({**revisions[0], "revisionId": "r02"})
    path.write_text(json.dumps(document))
    registry = AssetRegistry.discover(tmp_path)
    source = {k: v for k, v in pins["base"].items() if k != "ref"}
    recipe(tmp_path, source, pins["copy"])
    with pytest.raises(AssetKitError, match="exact export ref"):
        read_consumers(tmp_path, registry=registry)
    recipe(tmp_path, pins["base"], pins["copy"])
    (reader,) = read_consumers(tmp_path, registry=registry).consumers
    assert reader.pins[0].revision_id == "r01"


def test_recipe_cannot_depend_on_a_revision_derived_from_it(tmp_path: Path) -> None:
    pins = fixture(tmp_path)
    path = tmp_path / "models/base/asset.record.json"
    document = json.loads(path.read_bytes())
    base = document["assets"][0]
    base["sources"] = [{"sourceId": "copy", "ref": pins["copy"]["ref"]}]
    base["revisions"][0]["sourceIds"] = ["copy"]
    path.write_text(json.dumps(document))
    recipe(tmp_path, pins["base"], pins["copy"])
    with pytest.raises(AssetKitError, match="Cycle in asset sources or portable recipes"):
        read_consumers(tmp_path, registry=AssetRegistry.discover(tmp_path))
