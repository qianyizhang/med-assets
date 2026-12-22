"""Reject stale external recovery metadata through normal AssetKit entry points."""

import json
from hashlib import sha256
from pathlib import Path

import pytest
from typer.testing import CliRunner

from assetkit import AssetKitError, AssetRegistry, UnknownTargetResult, Workspace
from assetkit.cli import app
from assetkit.curation import CurationStore, Selection
from assetkit.gallery import ADMISSION, DELIVERY_INDEX
from assetkit.records import load_record
from assetkit.recovery import COLLECTIONS, check_asset_recoveries

OWNER = "models/study"
RECORD = f"{OWNER}/asset.record.json"
SOURCE = f"{OWNER}/exports/old/old.glb"
OUTPUT = f"{OWNER}/exports/current/model.glb"
MEMBERS = "transport/collection-members/example.json"
PAYLOAD = b"fixture archived bytes"
DIGEST = sha256(PAYLOAD).hexdigest()
SIZE = len(PAYLOAD)
CLAIM = {"sha256": DIGEST, "bytes": SIZE}
ZIP_SHA = "a" * 64
GALLERY_ROUTE = f"/assets/{DIGEST}/old.glb"
COLLECTION = {"kind": "collection", "collection": "example", "member": SOURCE}
GALLERY = {"kind": "gallery", "route": GALLERY_ROUTE}


def write(repo: Path, name: str, data: bytes) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_json(repo: Path, name: str, doc: object) -> None:
    write(repo, name, json.dumps(doc).encode())


def collection(repo, *, member=SOURCE, claim=None, files=1, zip_key=None):
    raw = json.dumps({member: {"role": "payload", **(CLAIM if claim is None else claim)}}).encode()
    write(repo, MEMBERS, raw)
    write_json(
        repo,
        COLLECTIONS,
        {
            "example": {
                "file": "example.zip",
                "bytes": 1024,
                "sha256": ZIP_SHA,
                "key": zip_key or f"library/med-assets/collections/{ZIP_SHA}--example.zip",
                "payloads": files,
                "payloadBytes": (CLAIM if claim is None else claim)["bytes"],
                "membersManifest": {
                    "path": MEMBERS,
                    "sha256": sha256(raw).hexdigest(),
                    "bytes": len(raw),
                },
            }
        },
    )


def public_index(repo, *, history=(), path=SOURCE, sha=DIGEST, size=SIZE, delivery_only=False):
    write_json(
        repo,
        DELIVERY_INDEX,
        {
            "assets": [
                {
                    "path": path,
                    "historicalPaths": list(history),
                    "name": "old.glb",
                    "sha256": sha,
                    "bytes": size,
                    "mediaType": "model/gltf-binary",
                    "deliveryOnly": delivery_only,
                }
            ]
        },
    )


def record(repo, locator, *, identity=None, license="CC BY 4.0"):
    write(repo, OUTPUT, b"active export")
    doc = {
        "assetId": "anatomy:fixture:study",
        "sources": [
            {
                "sourceId": "predecessor",
                "path": "exports/old/old.glb",
                "license": license,
                "recovery": locator,
                **(CLAIM if identity is None else identity),
            }
        ],
        "revisions": [
            {
                "revisionId": "current",
                "sourceIds": ["predecessor"],
                "exports": [
                    {
                        "id": "default",
                        "localPath": "exports/current/model.glb",
                        "sha256": sha256(b"active export").hexdigest(),
                        "bytes": 13,
                    }
                ],
            }
        ],
    }
    write_json(repo, RECORD, {"schemaVersion": 2, "assets": [doc]})
    return doc


@pytest.mark.parametrize("locator", [COLLECTION, GALLERY])
def test_source_accepts_offline_pin_and_matching_checkout_bytes(tmp_path, locator, monkeypatch):
    if locator == COLLECTION:
        collection(tmp_path)
    else:
        public_index(tmp_path, path=OUTPUT, history=[SOURCE])
    record(tmp_path, locator)
    monkeypatch.setattr("assetkit.cli.check_teaching", lambda repo: "fixture teaching verified\n")
    cli = CliRunner()
    for cmd in (["validate"], ["review", "check"]):
        result = cli.invoke(app, ["--repo", str(tmp_path), *cmd])
        assert result.exit_code == 0, result.output
    check_asset_recoveries(tmp_path)
    expected = ["recoverable", "verified", "pointer-match"]
    local = [
        None,
        PAYLOAD,
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{DIGEST}\nsize {len(PAYLOAD)}\n".encode(),
    ]
    for raw, status in zip(local, expected, strict=True):
        if raw is not None:
            write(tmp_path, SOURCE, raw)
        owner = load_record(tmp_path, RECORD, strict=False)
        source = next(item for item in owner.inputs if item.path == SOURCE)
        assert (source.sha256, source.bytes, source.status) == (DIGEST, len(PAYLOAD), status)
    write(tmp_path, SOURCE, b"wrong content")
    with pytest.raises(AssetKitError, match="Local recovery source differs"):
        AssetRegistry.load_records(tmp_path, [RECORD])


@pytest.mark.parametrize(
    ("locator", "message"),
    [
        ({**COLLECTION, "collection": "unknown"}, "Unknown recovery collection"),
        (
            {**COLLECTION, "member": "models/other/old.glb"},
            "Missing or mismatched recovery collection member",
        ),
        ({**COLLECTION, "member": "../escape.glb"}, "exact repository-relative file path"),
        ({**COLLECTION, "route": GALLERY_ROUTE}, "Invalid recovery locator"),
        ({**GALLERY, "route": GALLERY_ROUTE + "?alias=bad"}, "Malformed immutable Gallery"),
        (
            {**GALLERY, "route": GALLERY_ROUTE.replace("old.glb", "%2E%2E")},
            "Malformed immutable Gallery",
        ),
        (
            {**GALLERY, "route": GALLERY_ROUTE.replace("old.glb", "no-such.glb")},
            "Unknown or ambiguous",
        ),
        (
            {**GALLERY, "route": GALLERY_ROUTE.replace(DIGEST, ZIP_SHA)},
            "Malformed immutable Gallery",
        ),
        ({"kind": "other", "route": GALLERY_ROUTE}, "Invalid recovery locator"),
    ],
)
def test_bad_locators_fail_even_with_exact_local_payload(tmp_path, locator, message):
    collection(tmp_path)
    public_index(tmp_path)
    record(tmp_path, locator)
    write(tmp_path, SOURCE, PAYLOAD)
    with pytest.raises(AssetKitError, match=message):
        AssetRegistry.load_records(tmp_path, [RECORD])


@pytest.mark.parametrize(
    "identity",
    [
        {},
        {"sha256": DIGEST},
        {"bytes": len(PAYLOAD)},
        {**CLAIM, "bytes": str(len(PAYLOAD))},
        {**CLAIM, "bytes": True},
        {**CLAIM, "sha256": "not-a-digest"},
    ],
)
def test_recovery_requires_exact_identity(tmp_path, identity):
    public_index(tmp_path)
    record(tmp_path, GALLERY, identity=identity)
    with pytest.raises(AssetKitError, match="Invalid source recovery"):
        check_asset_recoveries(tmp_path)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("size", "Missing or mismatched recovery collection member"),
        ("hash", "Missing or mismatched recovery collection member"),
        ("unknown-member", "Missing or mismatched recovery collection member"),
        ("corrupt-manifest", "recorded size or SHA-256"),
        ("missing-manifest", "Missing artifact file"),
        ("unattested", "lacks a pinned member manifest"),
        ("key", "Invalid recovery collection ZIP identity"),
    ],
)
def test_bad_collection_attestations_fail(tmp_path, change, message):
    record(tmp_path, COLLECTION)
    collection(
        tmp_path,
        member=OUTPUT if change == "unknown-member" else SOURCE,
        claim={**CLAIM, "bytes": 9}
        if change == "size"
        else {**CLAIM, "sha256": ZIP_SHA}
        if change == "hash"
        else None,
        zip_key="library/other/path" if change == "key" else None,
    )
    if change == "corrupt-manifest":
        write(tmp_path, MEMBERS, b"{}")
    if change == "missing-manifest":
        (tmp_path / MEMBERS).unlink()
    if change == "unattested":
        doc = json.loads((tmp_path / COLLECTIONS).read_bytes())
        del doc["example"]["membersManifest"]
        write_json(tmp_path, COLLECTIONS, doc)
    with pytest.raises(AssetKitError, match=message):
        check_asset_recoveries(tmp_path)


@pytest.mark.parametrize("category", ["size", "source-path", "duplicate"])
def test_gallery_requires_exact_unambiguous_existing_public_provenance(tmp_path, category):
    record(tmp_path, GALLERY)
    public_index(
        tmp_path,
        path=OUTPUT if category == "source-path" else SOURCE,
        size=9 if category == "size" else len(PAYLOAD),
    )
    if category == "duplicate":
        doc = json.loads((tmp_path / DELIVERY_INDEX).read_bytes())
        doc["assets"] *= 2
        write_json(tmp_path, DELIVERY_INDEX, doc)
    if category == "source-path":
        check_asset_recoveries(tmp_path)  # A v2 recovery route survives a package move.
        return
    with pytest.raises(AssetKitError, match="public Gallery|published identity"):
        check_asset_recoveries(tmp_path)


@pytest.mark.parametrize("location", ["artifact", "revision", "source-evidence", "recipe-evidence"])
def test_recovery_is_a_direct_source_property_only(tmp_path, location):
    public_index(tmp_path)
    doc = record(tmp_path, GALLERY)
    ext = {"path": SOURCE, **CLAIM, "recovery": GALLERY}
    if location == "artifact":
        doc["artifacts"] = [ext]
    elif location == "revision":
        doc["revisions"][0]["recovery"] = GALLERY
    elif location == "source-evidence":
        doc["sources"][0]["evidence"] = [ext]
    else:
        doc["revisions"][0]["recipeEvidence"] = ext
    write_json(tmp_path, RECORD, {"schemaVersion": 2, "assets": [doc]})
    with pytest.raises(AssetKitError, match="allowed only on an asset record source"):
        AssetRegistry.load_records(tmp_path, [RECORD])


def test_source_recovery_does_not_admit_a_missing_output(tmp_path):
    public_index(tmp_path)
    record(tmp_path, GALLERY)
    (tmp_path / OUTPUT).unlink()
    with pytest.raises(AssetKitError, match=f"Cannot verify {OUTPUT}: missing"):
        load_record(tmp_path, RECORD, strict=False)


def test_nonregular_and_unlicensed_recovery_sources_fail(tmp_path):
    public_index(tmp_path)
    record(tmp_path, GALLERY, license="")
    with pytest.raises(AssetKitError, match="Missing recovery source rights"):
        check_asset_recoveries(tmp_path)
    record(tmp_path, GALLERY)
    (tmp_path / SOURCE).mkdir(parents=True)
    with pytest.raises(AssetKitError, match="not a regular file"):
        check_asset_recoveries(tmp_path)


def test_delivery_only_legacy_path_stays_visible_and_out_of_upload_plans(tmp_path):
    evidence = "reviews/study/retirement.md"
    write(tmp_path, evidence, b"Historical review")
    (tmp_path / OWNER).mkdir(parents=True)
    public_index(tmp_path, delivery_only=True)
    disposition = {"kind": "delivery-only", "evidence": evidence, "reason": "Historical review"}
    admission = {
        "schemaVersion": 2,
        "paths": {
            SOURCE: {
                **CLAIM,
                "entryId": "historical-study",
                "readers": [
                    {"family": "study", "route": "library/study/old", "role": "listed-revision"}
                ],
                "disposition": disposition,
            }
        },
    }
    write_json(tmp_path, ADMISSION, admission)
    workspace = Workspace.load(tmp_path)
    from assetkit.gallery import retained_delivery_glbs

    assert isinstance(workspace.show(SOURCE), UnknownTargetResult)
    assert retained_delivery_glbs(tmp_path)[SOURCE] == (DIGEST, len(PAYLOAD))
    assert not workspace.impact(SOURCE).found
    selection = Selection(
        id="history",
        kind="gallery-selection",
        family_id="study",
        export_path=SOURCE,
        owner_path=evidence,
    )
    assert not CurationStore(selections=(selection,)).plan_r2_sync(
        workspace.registry, workspace.delivery
    )
    native = Workspace.load(tmp_path)
    assert isinstance(native.show(SOURCE), UnknownTargetResult)
    disposition["kind"] = "historical"
    write_json(tmp_path, ADMISSION, admission)
    assert isinstance(Workspace.load(tmp_path).show(SOURCE), UnknownTargetResult)
    disposition["kind"] = "delivery-only"
    write_json(tmp_path, ADMISSION, admission)
    public_index(tmp_path, delivery_only=True, size=1)
    with pytest.raises(AssetKitError, match="differs from the public identity"):
        retained_delivery_glbs(tmp_path)


def test_v2_teaching_archive_source_needs_exact_member_size(tmp_path):
    checksums = f"{DIGEST}  {SOURCE}\n".encode()
    write(tmp_path, "transport/teaching-sha256.txt", checksums)
    teaching = {
        "file": "old-teaching.zip",
        "bytes": 1024,
        "sha256": ZIP_SHA,
        "key": "library/med-assets/teaching/archive--old-teaching.zip",
        "payloads": 1,
        "checksumList": {
            "path": "transport/teaching-sha256.txt",
            "sha256": sha256(checksums).hexdigest(),
            "bytes": len(checksums),
        },
    }
    locator = {"kind": "collection", "collection": "teaching-media", "member": SOURCE}
    asset = record(tmp_path, locator)
    asset["sources"][0].pop("path")
    export = asset["revisions"][0]["exports"][0]
    export.update(
        localPath="exports/current/model.glb", bytes=13, sha256=sha256(b"active export").hexdigest()
    )
    write_json(tmp_path, RECORD, {"schemaVersion": 2, "assets": [asset]})
    assert AssetRegistry.discover(tmp_path).get(asset["assetId"])
    write_json(tmp_path, COLLECTIONS, {"teaching-media": teaching})
    with pytest.raises(AssetKitError, match="Missing archived member byte count"):
        check_asset_recoveries(tmp_path)
    teaching["mediaBytes"] = {SOURCE: SIZE}
    write_json(tmp_path, COLLECTIONS, {"teaching-media": teaching})
    with pytest.raises(AssetKitError, match="local-only"):
        check_asset_recoveries(tmp_path)
    teaching["recoveryMemberBytes"] = teaching.pop("mediaBytes")
    write_json(tmp_path, COLLECTIONS, {"teaching-media": teaching})
    inputs = load_record(tmp_path, RECORD, strict=False).inputs
    assert [(r.path, r.status) for r in inputs] == [(OUTPUT, "verified"), (SOURCE, "recoverable")]
    teaching["recoveryMemberBytes"] = {SOURCE: SIZE + 1}
    write_json(tmp_path, COLLECTIONS, {"teaching-media": teaching})
    with pytest.raises(AssetKitError, match="Missing or mismatched recovery"):
        check_asset_recoveries(tmp_path)


def test_sync_observes_reference_to_recovery_only_export(tmp_path):
    from assetkit.build import plan_record_sync

    collection(tmp_path)
    provider = {
        "assetId": "anatomy:test:provider",
        "revisions": [
            {
                "revisionId": "r01",
                "exports": [{"id": "mesh", "recovery": COLLECTION, **CLAIM}],
            }
        ],
    }
    write_json(tmp_path, "provider/asset.record.json", {"schemaVersion": 2, "assets": [provider]})
    consumer = {
        "assetId": "anatomy:test:consumer",
        "sources": [
            {
                "sourceId": "input",
                "ref": {"asset": provider["assetId"], "revision": "r01", "export": "mesh"},
                **CLAIM,
            }
        ],
        "revisions": [
            {
                "revisionId": "r01",
                "sourceIds": ["input"],
                "exports": [{"id": "copy", "localPath": "copy.bin", **CLAIM}],
            }
        ],
    }
    write(tmp_path, "consumer/copy.bin", PAYLOAD)
    target = "consumer/asset.record.json"
    write_json(tmp_path, target, {"schemaVersion": 2, "assets": [consumer]})
    plan = plan_record_sync(tmp_path, target)
    assert [(r.path, r.sha256, r.bytes) for r in plan.inputs if r.status == "recoverable"] == [
        (SOURCE, DIGEST, SIZE)
    ]
    collection(tmp_path, claim={**CLAIM, "bytes": SIZE + 1})
    with pytest.raises(AssetKitError, match="mismatched recovery"):
        plan_record_sync(tmp_path, target)


def test_archived_library_model_requires_its_exact_member_and_restore(tmp_path: Path) -> None:
    from med_assets.derivatives import AssessmentIdentities
    from med_assets.gallery_recovery import replay_input
    from med_assets.recipe_dependencies import verify_graph

    collection(tmp_path)
    claim = dict(CLAIM, path=SOURCE)
    row = dict(CLAIM, disposition={"kind": "historical", "collection": "example"})
    write_json(tmp_path, ADMISSION, {"paths": {SOURCE: row}})
    assert SOURCE in verify_graph(tmp_path, [SOURCE])
    assert AssessmentIdentities(tmp_path).check(claim) == (DIGEST, SIZE)
    with pytest.raises(ValueError, match="Restore example"):
        replay_input(tmp_path, claim)
    with pytest.raises(ValueError, match="differs from the replay pin"):
        replay_input(tmp_path, dict(claim, bytes=SIZE + 1))
    collection(tmp_path, member="models/other.glb")
    with pytest.raises(ValueError, match="Archive differs"):
        verify_graph(tmp_path, [SOURCE])
    collection(tmp_path)
    write(tmp_path, MEMBERS, b"{}")
    with pytest.raises(ValueError, match="differs from its recorded size or SHA-256"):
        AssessmentIdentities(tmp_path).check(claim)
    collection(tmp_path)
    write(tmp_path, SOURCE, b"corrupt")
    with pytest.raises(ValueError, match="Identity mismatch"):
        AssessmentIdentities(tmp_path).check(claim)
    write(tmp_path, SOURCE, PAYLOAD)
    assert replay_input(tmp_path, claim).read_bytes() == PAYLOAD


def test_editable_package_replay_requires_a_bound_collection(tmp_path: Path) -> None:
    from med_assets.derivatives import AssessmentIdentities
    from med_assets.gallery_recovery import gallery_claim, replay_input
    from med_assets.recipe_dependencies import verify_graph

    name = f"{OWNER}/studio.blend"
    pin = dict(CLAIM, path=name)
    locator = dict(COLLECTION, member=name)
    collection(tmp_path, member=name)
    doc = record(tmp_path, locator)
    doc["sources"][0]["path"] = "studio.blend"
    write_json(tmp_path, RECORD, {"schemaVersion": 2, "assets": [doc]})
    with pytest.raises(ValueError, match="Missing maintained recipe input"):
        verify_graph(tmp_path, [name])
    export = dict(CLAIM, localPath="studio.blend", id="rig", recovery=locator)
    doc["revisions"][0]["exports"].append(export)
    write_json(tmp_path, RECORD, {"schemaVersion": 2, "assets": [doc]})
    check_asset_recoveries(tmp_path)
    assert gallery_claim(tmp_path, name) is None
    assert name in verify_graph(tmp_path, [name])
    assert AssessmentIdentities(tmp_path).check(pin) == (DIGEST, SIZE)
    with pytest.raises(ValueError, match="Restore example"):
        replay_input(tmp_path, pin)
    collection(tmp_path, member="models/unrelated.blend")
    with pytest.raises(ValueError, match="Archive differs"):
        verify_graph(tmp_path, [name])
    collection(tmp_path, member=name)
    write(tmp_path, name, PAYLOAD)
    assert replay_input(tmp_path, pin).read_bytes() == PAYLOAD
