"""Canonical records fill missing pins and verify the exact native export."""

from __future__ import annotations

import hashlib
import json
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from typer.testing import CliRunner

from assetkit import (
    AssetKitError,
    ExportRef,
    PortExpectation,
    apply_record_sync,
    check_port,
    plan_record_sync,
)
from assetkit.cli import app

OWNER = "models/example"
RECORD = f"{OWNER}/asset.record.json"
PAYLOAD = f"{OWNER}/liver.glb"
ASSET = "anatomy:example:liver"
REF = ExportRef(asset=ASSET, revision="r01", export="teaching")
TARGET = f"{ASSET}@r01:teaching"
FRAME = {
    "convention": "glb-y-up-m",
    "units": "m",
    "axes": ["right-handed", "Y-up"],
    "evidence": "frame.md",
}


@pytest.fixture
def package(tmp_path: Path) -> tuple[Path, dict, bytes]:
    owner = tmp_path / OWNER
    owner.mkdir(parents=True)
    (owner / "frame.md").write_text("Unregistered glTF coordinate frame.\n")
    (owner / "recipe.py").write_text("# Replay the pinned source here.\n")
    gltf = {
        "asset": {"version": "2.0"},
        "nodes": [{"name": "Capsule", "mesh": 0}, {"mesh": 0}],
        "meshes": [{"primitives": [{"indices": 0}]}],
        "accessors": [{"count": 3, "componentType": 5123, "type": "SCALAR"}],
    }
    chunk = json.dumps(gltf).encode()
    chunk += b" " * (-len(chunk) % 4)
    raw = struct.pack("<4sIIII", b"glTF", 2, 20 + len(chunk), len(chunk), 0x4E4F534A) + chunk
    (tmp_path / PAYLOAD).write_bytes(raw)
    record = {
        "assetId": ASSET,
        "sources": [
            {"sourceId": "source:example", "license": "CC0", "url": "https://example.com/source"}
        ],
        "parts": [{"partId": "capsule", "selectors": ["Capsule"]}],
        "revisions": [
            {
                "revisionId": "r01",
                "status": "draft",
                "frame": FRAME,
                "recipe": "recipe.py",
                "sourceIds": ["source:example"],
                "exports": [{"id": "teaching", "localPath": "liver.glb", "partIds": ["capsule"]}],
            }
        ],
        "exports": [{"localPath": "liver.glb"}],
        "uses": [],
    }
    (tmp_path / RECORD).write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    return tmp_path, record, raw


def _pin(tmp: Path, record: dict, raw: bytes) -> PortExpectation:
    exp = record["revisions"][0]["exports"][0]
    digest = hashlib.sha256(raw).hexdigest()
    exp.update(sha256=digest, bytes=len(raw), triangles=2)
    record["exports"][0].update(sha256=digest, bytes=len(raw))
    (tmp / RECORD).write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    return PortExpectation(
        ref=REF,
        record=RECORD,
        path=PAYLOAD,
        sha256=digest,
        bytes=len(raw),
        triangles=2,
        selectors=("Capsule",),
    )


def test_strict_validate_blocks_unrecoverable_exports_and_retired_reader_pins(package) -> None:
    repo, record, raw = package
    expected = _pin(repo, record, raw)
    args = ["--repo", str(repo), "validate", "--strict"]
    runner = CliRunner()
    payload = repo / PAYLOAD
    assert runner.invoke(app, args).exit_code == 0

    payload.unlink()
    missing = runner.invoke(app, args)
    assert missing.exit_code == 2
    assert f"Export {TARGET} at {PAYLOAD}: missing" in missing.output
    payload.write_bytes(b"wrong")
    mismatch = runner.invoke(app, args)
    assert mismatch.exit_code == 2
    assert f"Expected SHA-256 {expected.sha256}, {expected.bytes} bytes" in mismatch.output
    pointer = (
        "version https://git-lfs.github.com/spec/v1\n"
        f"oid sha256:{expected.sha256}\nsize {expected.bytes}\n"
    )
    payload.write_text(pointer.replace("size", "bad"))
    assert "invalid-pointer" in runner.invoke(app, args).output
    payload.write_text(pointer)
    assert runner.invoke(app, args).exit_code == 0

    reader_pin = REF.to_dict() | {"revision": "retired"}
    consumer = {"consumers": [{"id": "reader", "pins": [reader_pin]}]}
    (repo / "consumer.json").write_text(json.dumps(consumer))
    broken = runner.invoke(app, args)
    assert broken.exit_code == 2
    assert (
        f"Consumer 'reader' (consumer.json) pin references unknown export {ASSET}@retired:teaching"
        in broken.output
    )
    reader_pin.update(revision="r01", parts=["unknown"])
    (repo / "consumer.json").write_text(json.dumps(consumer))
    broken_part = runner.invoke(app, args)
    assert broken_part.exit_code == 2
    assert "pin requests unknown parts ['unknown']" in broken_part.output


def test_strict_validate_checks_governed_release_and_geometry_variant(package) -> None:
    repo, record, raw = package
    _pin(repo, record, raw)
    base = record["revisions"][0]
    record["defaultRevision"] = "r01"
    base.update(status="maintained", releaseVersion="1.0.0")
    candidate = {
        **base,
        "revisionId": "r02",
        "releaseVersion": "2.0.0",
        "geometryVariant": {
            "ref": REF.to_dict(),
            "affectedParts": ["capsule"],
            "teachingGap": "The task requires a different capsule shape.",
        },
    }
    record["revisions"].append(candidate)

    def validate():
        (repo / RECORD).write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
        return CliRunner().invoke(app, ["--repo", str(repo), "validate", "--strict"])

    assert "require a retention reason" in validate().output
    candidate["retentionReason"] = "A separate lesson pins this revision."
    assert validate().exit_code == 0
    candidate["status"] = "activ"
    assert "Invalid revision status" in validate().output
    candidate["status"] = "maintained"
    candidate["releaseVersion"] = "02.0.0"
    assert "release_version" in validate().output
    candidate["releaseVersion"] = "1.0.0"
    assert "Duplicate release 1.0.0" in validate().output
    candidate["releaseVersion"] = "2.0.0"
    candidate["geometryVariant"]["affectedParts"] = ["unknown"]
    assert "Unknown affected parts" in validate().output


def test_scoped_packed_whole_part_keeps_its_glb_selector_contract(package) -> None:
    tmp, record, glb = package
    record["parts"][0]["partId"] = "skin"
    record["revisions"][0]["exports"][0]["partIds"] = ["skin"]
    glb_pin = _pin(tmp, record, glb)
    path = f"{OWNER}/torso.mesh"
    raw = struct.pack("<2I9f3I", 3, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 2)
    (tmp / path).write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    part_ids = ["skin"]
    torso = dict(
        id="torso",
        localPath=Path(path).name,
        format="mesh",
        partIds=part_ids,
        triangles=1,
        sha256=digest,
        bytes=len(raw),
        voxelGrid=dict(
            case="s1233",
            shape=[8, 8, 8],
            rasMmFromVoxel=[[1.5, 0, 0, 0], [0, 1.5, 0, 0], [0, 0, 1.5, 0], [0, 0, 0, 1]],
        ),
    )
    record["revisions"].append(
        dict(
            revisionId="liver-fit-r01",
            status="draft",
            frame=dict(convention="voxel-index", units="voxel", sweep="liver"),
            recipe="recipe.py",
            sourceIds=["source:example"],
            exports=[torso],
        )
    )
    (tmp / RECORD).write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    packed_pin = PortExpectation(
        ref=ExportRef(asset=ASSET, revision="liver-fit-r01", export="torso"),
        record=RECORD,
        path=path,
        sha256=digest,
        bytes=len(raw),
        triangles=1,
    )
    packed = check_port(tmp, packed_pin)
    assert packed.mesh is not None and packed.mesh.triangles == 1
    assert [(part.id, part.selectors) for part in packed.export.parts] == [("skin", ())]
    with pytest.raises(AssetKitError, match="Missing required selectors"):
        check_port(tmp, packed_pin.model_copy(update={"selectors": ("Capsule",)}))
    assert check_port(tmp, glb_pin).export.parts[0].selectors == ("Capsule",)
    with pytest.raises(AssetKitError, match="Missing required selectors"):
        check_port(tmp, glb_pin.model_copy(update={"selectors": ("wrong",)}))
    record["parts"].append(dict(partId="context"))
    part_ids.append("context")
    (tmp / RECORD).write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    with pytest.raises(AssetKitError, match="declare exactly one whole part"):
        check_port(tmp, packed_pin)


def test_native_millimetre_mesh_has_explicit_frame_and_whole_part(package) -> None:
    repo, record, _ = package
    path = f"{OWNER}/lumen.mesh"
    raw = struct.pack("<2I9f3I", 3, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 2)
    (repo / path).write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    identity = dict(localPath=Path(path).name, sha256=digest, bytes=len(raw))
    frame = {
        "convention": "packed-mesh-mm",
        "units": "mm",
        "axes": ["left-handed", "+X patient left", "+Y apex to base", "+Z posterior"],
        "evidence": FRAME["evidence"],
    }
    revision = record["revisions"][0]
    revision["frame"] = frame
    export = dict(id="teaching", format="mesh", partIds=["capsule"], triangles=1, **identity)
    revision["exports"] = [export]
    record["exports"] = [identity]
    manifest = repo / RECORD
    manifest.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    pin = PortExpectation(
        ref=REF, record=RECORD, path=path, sha256=digest, bytes=len(raw), triangles=1
    )
    checked = check_port(repo, pin)
    assert checked.mesh is not None and checked.mesh.triangles == 1
    assert checked.export.parts[0].selectors == ()
    assert checked.export.frame is not None and checked.export.frame.axes == tuple(frame["axes"])
    with pytest.raises(ValueError, match="Open or nonmanifold slicer edge"):
        check_port(repo, pin, closed_slicer=True)

    revision["frame"] = frame | {"units": "m"}
    manifest.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    with pytest.raises(AssetKitError, match="Invalid coordinate frame"):
        check_port(repo, pin)

    revision["frame"] = frame
    export["partIds"] = []
    manifest.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    with pytest.raises(AssetKitError, match="exactly one whole part"):
        check_port(repo, pin)


@pytest.mark.parametrize(
    "variant,problem",
    [
        ("tetrahedron", None),
        ("touching", "Disconnected slicer vertex fan"),
        ("unused", "Unreferenced slicer vertex"),
        ("split", "Split slicer vertex"),
    ],
)
def test_closed_slicer_requires_one_fan_at_each_stored_and_welded_vertex(
    package, variant, problem
) -> None:
    repo, record, _ = package
    path = f"{OWNER}/lumen.mesh"
    positions = (0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1)
    faces = (0, 2, 1, 0, 1, 3, 1, 2, 3, 2, 0, 3)
    if variant == "touching":
        positions += tuple(-value for value in positions)
        faces += tuple(index + 4 for index in faces)
    elif variant == "unused":
        positions += (2, 3, 4)
    elif variant == "split":
        positions += positions[:3]
        faces = (4, *faces[1:])
    raw = struct.pack(
        f"<2I{len(positions)}f{len(faces)}I",
        len(positions) // 3,
        len(faces) // 3,
        *positions,
        *faces,
    )
    (repo / path).write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    identity = dict(localPath=Path(path).name, sha256=digest, bytes=len(raw))
    revision = record["revisions"][0]
    revision["frame"] = {
        "convention": "packed-mesh-mm",
        "units": "mm",
        "axes": ["left-handed", "+X patient left", "+Y apex to base", "+Z posterior"],
        "evidence": FRAME["evidence"],
    }
    revision["exports"] = [dict(id="teaching", partIds=["capsule"], **identity)]
    record["exports"] = [identity]
    (repo / RECORD).write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    pin = PortExpectation(ref=REF, record=RECORD, path=path, sha256=digest, bytes=len(raw))
    if problem:
        assert check_port(repo, pin).closed_slicer_mesh is None
        with pytest.raises(ValueError, match=problem):
            check_port(repo, pin, closed_slicer=True)
    else:
        assert check_port(repo, pin, closed_slicer=True).closed_slicer_mesh
        (repo / path).write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {len(raw)}\n"
        )
        with pytest.raises(AssetKitError, match="requires hydrated packed mesh bytes"):
            check_port(repo, pin, allow_lfs_pointer=True, closed_slicer=True)


def test_sync_applies_reviewed_token_once_even_with_concurrent_writers(package) -> None:
    tmp, _, raw = package
    manifest = tmp / RECORD
    original = manifest.read_bytes()
    consumer_path = tmp / "lesson/consumer.json"
    consumer_path.parent.mkdir()
    consumer_path.write_text(
        json.dumps({"consumers": [{"id": "lesson:data", "pins": [REF.to_dict()]}]})
    )
    cli = CliRunner()
    args = ["--repo", str(tmp), "sync", RECORD]
    dry = cli.invoke(app, args)
    assert dry.exit_code == 0, dry.output
    plan = json.loads(dry.output)
    assert plan["recordSha256"] == hashlib.sha256(original).hexdigest()
    updates = plan["updatedExports"]
    assert updates[0]["changes"]["triangles"] == {"before": None, "after": 2}
    assert updates[1]["changes"]["bytes"]["after"] == len(raw)
    reader = plan["affectedReaders"][0]["consumers"][0]
    assert reader["ownerPath"] == "lesson/consumer.json"
    assert reader["pins"][0]["exportId"] == REF.export
    assert manifest.read_bytes() == original

    token = plan["planToken"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(apply_record_sync, tmp, RECORD, token) for _ in range(2)]
        assert sorted(future.result().applied for future in futures) == [False, True]
    written = manifest.read_bytes()
    assert written != original
    repeated = cli.invoke(app, [*args, "--apply", "--expect-plan", token])
    assert repeated.exit_code == 0, repeated.output
    assert json.loads(repeated.output)["updatedExports"] == []
    assert manifest.read_bytes() == written


@pytest.mark.parametrize(
    "changed", ["manifest", "payload", "recipe", "removed-payload", "frame-evidence"]
)
def test_stale_plan_preserves_original_record(package, changed: str) -> None:
    tmp, _, _ = package
    plan = plan_record_sync(tmp, RECORD)
    assert plan.plan_token is not None
    manifest = tmp / RECORD
    match changed:
        case "manifest":
            manifest.write_bytes(manifest.read_bytes() + b"\n")
        case "payload":
            (tmp / PAYLOAD).write_bytes(b"replacement")
        case "recipe":
            (tmp / OWNER / "recipe.py").write_text("# Different input.\n")
        case "removed-payload":
            (tmp / PAYLOAD).unlink()
        case "frame-evidence":
            (tmp / OWNER / "frame.md").write_text("Different frame documentation.\n")
    before = manifest.read_bytes()
    with pytest.raises(AssetKitError, match="Stale sync plan"):
        apply_record_sync(tmp, RECORD, plan.plan_token)
    assert manifest.read_bytes() == before


@pytest.mark.parametrize("field", ["sha256", "bytes", "triangles"])
def test_sync_rejects_disagreeing_declarations(package, field: str) -> None:
    tmp, record, raw = package
    _pin(tmp, record, raw)
    record["exports"][0][field] = "f" * 64 if field == "sha256" else 1000
    manifest = tmp / RECORD
    manifest.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    before = manifest.read_bytes()
    with pytest.raises(AssetKitError, match="Inconsistent duplicate export declaration"):
        plan_record_sync(tmp, RECORD)
    assert manifest.read_bytes() == before


def test_sync_never_replaces_a_pin_and_rejects_unpinned_lfs(package) -> None:
    tmp, record, raw = package
    expected = _pin(tmp, record, raw)
    path = tmp / PAYLOAD
    path.write_bytes(raw + b"changed")
    before = (tmp / RECORD).read_bytes()
    with pytest.raises(AssetKitError, match="Conflicting SHA-256 or byte count"):
        plan_record_sync(tmp, RECORD)
    assert (tmp / RECORD).read_bytes() == before

    path.write_text(
        "version https://git-lfs.github.com/spec/v1\n"
        f"oid sha256:{expected.sha256}\nsize {expected.bytes}\n"
    )
    assert plan_record_sync(tmp, RECORD).updated_exports == ()
    for row in (record["exports"][0], record["revisions"][0]["exports"][0]):
        del row["bytes"]
    (tmp / RECORD).write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    with pytest.raises(AssetKitError, match="Hydrated bytes required"):
        plan_record_sync(tmp, RECORD)


def test_port_rejects_synthetic_selector_wrong_frame_and_bad_independent_pin(package) -> None:
    tmp, record, raw = package
    expected = _pin(tmp, record, raw)
    result = check_port(tmp, expected)
    assert result.mesh is not None and result.mesh.node_names == ("Capsule",)
    assert result.export.frame is not None and result.export.frame.convention == "glb-y-up-m"

    different_pin = expected.model_copy(update={"bytes": 10})
    with pytest.raises(AssetKitError, match="independent pin"):
        check_port(tmp, different_pin)

    record["parts"][0]["selectors"].append("node_1")
    _pin(tmp, record, raw)
    with pytest.raises(AssetKitError, match="Missing or ambiguous selectors"):
        check_port(tmp, expected)

    record["parts"][0]["selectors"] = ["Capsule"]
    record["revisions"][0]["frame"] = {"convention": "unverified-frame"}
    _pin(tmp, record, raw)
    with pytest.raises(AssetKitError, match="missing frame evidence"):
        check_port(tmp, expected)

    record["unresolved"] = ["Missing evidence for r01 source orientation."]
    record["revisions"][0]["frame"]["unresolved"] = record["unresolved"][0]
    _pin(tmp, record, raw)
    frame = check_port(tmp, expected).export.frame
    assert frame is not None and frame.convention == "unverified-frame"


def test_check_port_rejects_a_malformed_pointer(package) -> None:
    tmp, record, raw = package
    expected = _pin(tmp, record, raw)
    path = tmp / PAYLOAD
    pointer = (
        "version https://git-lfs.github.com/spec/v1\n"
        f"oid sha256:{expected.sha256}\nsize {expected.bytes}\n"
    )
    path.write_text(pointer)
    assert check_port(tmp, expected, allow_lfs_pointer=True).identity.status == "pointer-match"
    with pytest.raises(AssetKitError, match="Hydrated bytes required"):
        check_port(tmp, expected)
    path.write_text(pointer + "unexpected trailing bytes\n")
    with pytest.raises(AssetKitError, match="invalid-pointer"):
        check_port(tmp, expected, allow_lfs_pointer=True)


def test_portable_recipe_binds_both_declared_pins_and_rechecks_source_on_apply(package) -> None:
    tmp, record, raw = package
    original = b"original source bytes"
    source = {
        "path": f"{OWNER}/source.glb",
        "sha256": hashlib.sha256(original).hexdigest(),
        "bytes": len(original),
    }
    source_file = tmp / source["path"]
    source_file.write_bytes(original)
    record["sources"][0].update(source | {"path": "source.glb"})
    record["revisions"][0]["recipe"] = "recipe.json"
    recipe_file = tmp / OWNER / "recipe.json"
    recipe = {
        "operation": "normal-i8",
        "source": source,
        "output": {"path": PAYLOAD, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)},
    }
    recipe_file.write_text(json.dumps(recipe))
    manifest = tmp / RECORD
    manifest.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    before = manifest.read_bytes()

    plan = plan_record_sync(tmp, RECORD)
    assert plan.plan_token is not None
    source_file.write_bytes(b"mutated source bytes")
    with pytest.raises(AssetKitError, match="Stale sync plan"):
        apply_record_sync(tmp, RECORD, plan.plan_token)
    assert manifest.read_bytes() == before

    source_file.write_bytes(original)
    expected = _pin(tmp, record, raw)
    source_file.write_text(
        "version https://git-lfs.github.com/spec/v1\n"
        f"oid sha256:{source['sha256']}\nsize {source['bytes']}\n"
    )
    with pytest.raises(AssetKitError, match="Hydrated bytes required for recipe input"):
        check_port(tmp, expected)
    assert check_port(tmp, expected, allow_lfs_pointer=True).found
    source_file.write_bytes(original)

    sibling = f"{OWNER}/sibling.glb"
    (tmp / sibling).write_bytes(original)
    recipe["source"]["path"] = sibling
    recipe_file.write_text(json.dumps(recipe))
    with pytest.raises(AssetKitError, match="Portable recipe source differs"):
        check_port(tmp, expected)

    recipe["source"]["path"] = f"{OWNER}/source.glb"
    recipe["output"]["path"] = sibling
    recipe_file.write_text(json.dumps(recipe))
    with pytest.raises(AssetKitError, match="Portable recipe output differs"):
        check_port(tmp, expected)


def test_port_rejects_false_source_and_coordinate_evidence(package) -> None:
    tmp, record, raw = package
    source = record["sources"][0]
    source["license"] = True
    expected = _pin(tmp, record, raw)
    with pytest.raises(AssetKitError, match="invalid rights declaration"):
        check_port(tmp, expected)
    source["license"] = "CC0"
    del source["url"]
    _pin(tmp, record, raw)
    with pytest.raises(AssetKitError, match="Missing source locator"):
        check_port(tmp, expected)
    source["doi"] = "10.example/annotated-recipe"
    record["revisions"][0]["frame"] = {**FRAME, "axes": ["left-handed", "Z-up"]}
    _pin(tmp, record, raw)
    with pytest.raises(AssetKitError, match="Axes contradict"):
        check_port(tmp, expected)


def test_atomic_replace_failure_preserves_record_and_cleans_temporary_file(
    package, monkeypatch: pytest.MonkeyPatch
) -> None:
    tmp, _, _ = package
    manifest = tmp / RECORD
    original = manifest.read_bytes()
    files = set(manifest.parent.iterdir())
    plan = plan_record_sync(tmp, RECORD)
    assert plan.plan_token is not None

    def fail_replace(*args) -> None:
        raise OSError("simulated rename failure")

    monkeypatch.setattr("assetkit.build.os.replace", fail_replace)
    with pytest.raises(OSError, match="simulated rename failure"):
        apply_record_sync(tmp, RECORD, plan.plan_token)
    assert manifest.read_bytes() == original
    assert set(manifest.parent.iterdir()) == files


def test_voxel_mesh_sync_fills_and_checks_triangles(package) -> None:
    repo, record, _ = package
    revision = record["revisions"][0]
    revision["frame"] = {"convention": "voxel-index", "units": "voxel"}
    path = f"{OWNER}/liver.mesh"
    export = revision["exports"][0]
    export.update(
        localPath=Path(path).name,
        voxelGrid={
            "case": "test",
            "shape": [3, 3, 3],
            "rasMmFromVoxel": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
        },
    )
    record["exports"] = [{"localPath": Path(path).name}]
    raw = struct.pack("<2I9f3I", 3, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 2)
    payload = repo / path
    payload.write_bytes(raw)
    owner = repo / RECORD
    owner.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    plan = plan_record_sync(repo, RECORD)
    assert plan.updated_exports[0].changes["triangles"] == {"before": None, "after": 1}
    assert plan.plan_token is not None
    apply_record_sync(repo, RECORD, plan.plan_token)
    (stored,) = json.loads(owner.read_bytes())["assets"]
    assert stored["revisions"][0]["exports"][0]["triangles"] == 1
    assert not plan_record_sync(repo, RECORD).updated_exports

    stored["exports"][0]["triangles"] = 999
    del stored["revisions"][0]["exports"][0]["triangles"]
    owner.write_text(json.dumps({"schemaVersion": 2, "assets": [stored]}))
    before = owner.read_bytes()
    with pytest.raises(AssetKitError, match="Conflicting triangle count"):
        plan_record_sync(repo, RECORD)
    with pytest.raises(AssetKitError, match="Conflicting triangle count"):
        apply_record_sync(repo, RECORD, plan.plan_token)
    assert owner.read_bytes() == before

    del stored["exports"][0]["triangles"]
    owner.write_text(json.dumps({"schemaVersion": 2, "assets": [stored]}))
    payload.write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{hashlib.sha256(raw).hexdigest()}\nsize {len(raw)}\n"
    )
    assert not plan_record_sync(repo, RECORD).updated_exports


@pytest.mark.parametrize(
    "bad",
    [
        {"units": "m"},
        {"blenderToGlb": None},
        {"blenderToGlb": {"metresPerUnit": 0, "axes": ["+X", "+Z", "-Y"]}},
        {"blenderToGlb": {"metresPerUnit": 0.025, "axes": ["+X", "-Z", "+Y"]}},
        {"convention": "glb-y-up-m", "units": "m"},
    ],
)
def test_sync_rejects_inconsistent_native_scene_conversion(package, bad) -> None:
    repo, record, _ = package
    record["revisions"][0]["frame"] = {
        **FRAME,
        "convention": "blender-z-up-bu",
        "units": "BU",
        "axes": ["right-handed", "Z-up"],
        "blenderToGlb": {"metresPerUnit": 0.025, "axes": ["+X", "+Z", "-Y"]},
        **bad,
    }
    path = repo / RECORD
    path.write_text(json.dumps({"schemaVersion": 2, "assets": [record]}))
    before = path.read_bytes()
    with pytest.raises(AssetKitError, match="Invalid coordinate frame"):
        plan_record_sync(repo, RECORD)
    assert path.read_bytes() == before


def test_first_sync_can_bind_another_package_before_writing_its_own_pin(package):
    tmp, asset, raw = package
    provider = tmp / "provider"
    provider.mkdir()
    (provider / "original.glb").write_bytes(raw)
    ref = dict(asset="anatomy:test:original", revision="first", export="source")
    (provider / "asset.record.json").write_text(
        json.dumps(
            {
                "schemaVersion": 2,
                "assets": [
                    {
                        "assetId": ref["asset"],
                        "revisions": [
                            {
                                "revisionId": ref["revision"],
                                "exports": [
                                    {
                                        "id": ref["export"],
                                        "localPath": "original.glb",
                                        "sha256": hashlib.sha256(raw).hexdigest(),
                                        "bytes": len(raw),
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        )
    )
    asset["sources"][0]["ref"] = ref
    target = tmp / RECORD
    target.write_text(json.dumps({"schemaVersion": 2, "assets": [asset]}))
    before = target.read_bytes()
    plan = plan_record_sync(tmp, RECORD)
    assert target.read_bytes() == before and plan.updated_exports and plan.plan_token
    assert apply_record_sync(tmp, RECORD, plan.plan_token).applied
    assert not plan_record_sync(tmp, RECORD).updated_exports
