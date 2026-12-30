"""Exercise the external Film Studio selection in a checkout without its sibling."""

import gzip
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from assetkit.bio_os import LOCK, SELECTION, bio_os_consumers, handoff, selection
from assetkit.errors import AssetKitError
from assetkit.library import inspection_views
from assetkit.records import load_record
from assetkit.registry import AssetRegistry

ROOT = Path(__file__).resolve().parents[3]


def test_refresh_dependencies():
    # These five readers are reviewed separately from the prepared copies.
    # A synchronized but incomplete lock must not hide an upstream user.
    registry = AssetRegistry.discover(ROOT)
    _, entries = selection(ROOT, registry)
    actual = {}
    for row in entries:
        if row.stage == "recipe":
            actual.setdefault(row.target, set()).add(row.ref.asset)
    assert actual == {
        "journeys/source/assets/pack-heart.mjs": {"anatomy:heart:cardiac-atlas"},
        "journeys/source/rbc/prepare-torso.mjs": {
            "anatomy:bp3d:skin",
            "anatomy:bp3d:skeleton",
            "anatomy:bp3d:femoral-marrow-cutaway",
        },
        "scripts/extract_anatomy.py": {
            "anatomy:bp3d:small-intestine",
            "anatomy:hra:pancreas",
            "anatomy:s1233:stomach",
        },
        "scripts/prepare_atlas.py": {
            "anatomy:bp3d:brain-exterior",
            "anatomy:bp3d:skin",
            "assembly:pdb:expression",
            "assembly:s1233:metabolic-abdomen",
        },
        "collections/what-is-life/crystal/pack-reader.mjs": {"assembly:pdb:expression"},
    }


def test_current_packages_and_owner_coverage():
    registry = AssetRegistry.discover(ROOT)
    consumers = list(bio_os_consumers(ROOT, registry))
    direct = {
        (pin.asset_id, pin.revision_id, pin.export_id)
        for consumer in consumers
        for pin in consumer.pins
        if pin.stage == "display"
    }
    assert {
        "assembly:s1233:metabolic-abdomen",
        "anatomy:authored:mitochondrion",
        "anatomy:pdb:6zpo",
        "anatomy:pdb:6fkf",
    } <= {asset for asset, _, _ in direct}
    _, entries = selection(ROOT, registry)
    display = {
        (row.ref.asset, row.ref.revision, row.target, row.sha256, row.bytes)
        for row in entries
        if row.stage == "display"
    }
    adopted = set()
    for owner in ("models/molecular", "models/cell_forms", "assemblies/s1233-abdomen"):
        record = load_record(ROOT, f"{owner}/asset.record.json", strict=True)
        for asset in record.doc["assets"]:
            for use in asset.get("uses", []):
                if use["consumerId"].startswith("bio-os:") and use["status"] in {
                    "provisional",
                    "qualified",
                }:
                    adopted.add(
                        (
                            asset["assetId"],
                            use["revisionId"],
                            use["consumerId"].removeprefix("bio-os:"),
                            use["sha256"],
                            use["bytes"],
                        )
                    )
    assert display == adopted


@pytest.fixture
def example(tmp_path):
    package = Path("models/cell_forms")
    shutil.copytree(ROOT / package, tmp_path / package)
    source = json.loads((ROOT / SELECTION).read_bytes())
    item = next(row for row in source["inputs"] if row["target"].endswith("/mitochondrion.mjs"))
    path = tmp_path / SELECTION
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"schemaVersion": 1, "inputs": [item]}))
    return tmp_path, item


@pytest.mark.parametrize("damage", ["none", "truncated", "missing-pin", "decoded-hash", "length"])
def test_gzip_handoff_checks_both_identities(example, damage):
    repo, item = example
    package = repo / "models/cell_forms"
    record = package / "asset.record.json"
    doc = json.loads(record.read_bytes())
    asset = doc["assets"][0]
    export = asset["revisions"][0]["exports"][0]
    payload = b'{"name":"model"}'
    archive = gzip.compress(payload, mtime=0)
    if damage == "truncated":
        archive = archive[:-1]
    pins = {"sha256": hashlib.sha256(archive).hexdigest(), "bytes": len(archive)}
    file = "exports/r01/sample.json.gz"
    (package / file).write_bytes(archive)
    export.update(localPath=file, format="json.gz", **pins)
    asset["artifacts"] = []
    asset["uses"] = []
    record.write_text(json.dumps(doc))
    item.update(target="journeys/source/assets/prepared/sample.json", **pins)
    if damage != "missing-pin":
        item["unpacked"] = {
            "sha256": "0" * 64 if damage == "decoded-hash" else hashlib.sha256(payload).hexdigest(),
            "bytes": len(payload) - int(damage == "length"),
        }
    (repo / SELECTION).write_text(json.dumps({"schemaVersion": 1, "inputs": [item]}))
    stage = repo / "stage"
    if damage == "none":
        assert handoff(repo, stage=stage) == 1
        assert (stage / item["target"]).read_bytes() == payload
    else:
        with pytest.raises(AssetKitError, match="compressed model|unpacked Bio OS"):
            handoff(repo, stage=stage)
        assert not stage.exists()


def test_inspection_requires_one_declared_view_per_exact_export(example):
    repo, _ = example
    owner = "models/cell_forms"
    asset = json.loads((repo / owner / "asset.record.json").read_bytes())["assets"][0]
    card = asset["artifacts"][0]
    key = card["revisionId"], card["exportId"]
    # A partial checkout may have just an LFS pointer.
    image = repo / owner / card["path"]
    if image.stat().st_size == card["bytes"]:
        assert inspection_views(repo, owner, asset)[key]["caption"] == card["caption"]
    image.write_bytes(b"corrupt")
    assert not inspection_views(repo, owner, asset)
    image.unlink()
    assert not inspection_views(repo, owner, asset)
    asset["artifacts"].append(dict(card))
    with pytest.raises(ValueError, match="Stale or ambiguous"):
        inspection_views(repo, owner, asset)
    asset["artifacts"].pop()
    card["exportSha256"] = "0" * 64
    with pytest.raises(ValueError, match="Stale or ambiguous"):
        inspection_views(repo, owner, asset)


def test_staged_and_checked_separately(example):
    repo, item = example
    stage = repo / "new"
    assert handoff(repo, stage=stage) == 1
    assert (stage / LOCK).read_bytes() == (repo / SELECTION).read_bytes()
    assert handoff(repo, check=stage) == 1
    copy = stage / item["target"]
    data = copy.read_bytes()
    copy.write_bytes(bytes([data[0] ^ 1]) + data[1:])
    with pytest.raises(AssetKitError, match="Stale or missing"):
        handoff(repo, check=stage)
    with pytest.raises(FileExistsError):
        handoff(repo, stage=stage)
    assert copy.read_bytes() != data
    copy.unlink()
    copy.symlink_to(repo / "models/cell_forms/exports/r01/mitochondrion.mjs")
    with pytest.raises(AssetKitError, match="Symlink|escapes"):
        handoff(repo, check=stage)


@pytest.mark.parametrize(
    "problem", ["hash", "size", "escape", "unknown", "duplicate", "payload", "null"]
)
def test_broken_binding_cannot_create_a_stage(example, problem):
    repo, item = example
    inputs = [item]
    if problem == "hash":
        item["sha256"] = "0" * 64
    elif problem == "size":
        item["bytes"] += 1
    elif problem == "escape":
        item["target"] = "journeys/source/../../../unowned.mjs"
    elif problem == "unknown":
        item["ref"]["revision"] = "missing"
    elif problem == "duplicate":
        inputs.append(item)
    elif problem == "null":
        item["unpacked"] = None
    else:
        (repo / "models/cell_forms/exports/r01/mitochondrion.mjs").write_text("changed")
    (repo / SELECTION).write_text(json.dumps({"schemaVersion": 1, "inputs": inputs}))
    stage = repo / "new"
    with pytest.raises(AssetKitError):
        handoff(repo, stage=stage)
    assert not stage.exists()


@pytest.mark.parametrize(
    "target", ["journeys/source/build.mjs", "journeys/source/package.json", "scripts/another.mjs"]
)
def test_stage_rejects_writes_outside_prepared(example, target):
    repo, item = example
    item["target"] = target
    (repo / SELECTION).write_text(json.dumps({"schemaVersion": 1, "inputs": [item]}))
    with pytest.raises(AssetKitError, match="prepared file"):
        handoff(repo)


def test_schematic_axes_cannot_silently_claim_metres(example):
    repo, _ = example
    path = repo / "models/cell_forms/asset.record.json"
    data = json.loads(path.read_bytes())
    data["assets"][0]["revisions"][0]["frame"]["units"] = "m"
    path.write_text(json.dumps(data))
    with pytest.raises(AssetKitError, match="Invalid coordinate frame"):
        load_record(repo, path.relative_to(repo).as_posix(), strict=True)
