"""The declaration-only registry can bind export identity outside a checkout."""

import json
import shutil
import subprocess
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

from assetkit.discovery import declarations
from assetkit.errors import AssetKitError
from assetkit.recovery import check_asset_recoveries
from assetkit.registry import AssetRegistry, BytePin, ExportRef

REPO = Path(__file__).resolve().parents[3]
THYROID_PACKAGE = Path("models/thyroid_s1127")
THYROID_REF = ExportRef(asset="anatomy:s1127:thyroid", revision="r04", export="thyroid")
THYROID_PIN = BytePin("ae8733964ac06a2e1eab11cd1198e15d2e6375e88716db493909fcd5826b3da5", 106232)
RECORD = "asset.record.json"


def package(asset_id="anatomy:test:mesh"):
    return {
        "schemaVersion": 2,
        "assets": [
            {
                "assetId": asset_id,
                "revisions": [
                    {
                        "revisionId": "r01",
                        "exports": [
                            {"id": "mesh", "localPath": "mesh.glb", "sha256": "a" * 64, "bytes": 42}
                        ],
                    }
                ],
            }
        ],
    }


def write_record(root, owner, document):
    path = root / owner / RECORD
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document))
    return path


def test_registry_import_is_independent():
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import sys
from assetkit.registry import AssetRegistry, BytePin, ExportRef, ResolvedExport
assert not sys.modules.keys() & {
    'assetkit.' + name for name in ('gallery', 'curation', 'delivery', 'workspace', 'build')
}
import assetkit
assert BytePin is assetkit.BytePin
assert ResolvedExport is assetkit.ResolvedExport
assert 'RecoveryLocator' in dir(assetkit)
assert assetkit.RecoveryLocator is not None
""",
        ],
        check=True,
    )


def test_git_free_discovery_walks_once_and_skips_exclusions(tmp_path, monkeypatch):
    for path in declarations(REPO, RECORD):
        target = tmp_path / path.relative_to(REPO)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    for folder in (
        ".git",
        ".venv",
        ".artifacts",
        ".local",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "node_modules",
        "__pycache__",
        "src",
        "tests",
        "fixtures",
        "__fixtures__",
        "build",
        "dist",
        "out",
    ):
        write_record(tmp_path, folder + "/nested", {"invalid": True})
    assert not (tmp_path / ".git/HEAD").exists()
    (tmp_path / "linked-dir").symlink_to(REPO / THYROID_PACKAGE, target_is_directory=True)
    (tmp_path / "linked-record").mkdir()
    (tmp_path / "linked-record" / RECORD).symlink_to(REPO / THYROID_PACKAGE / RECORD)

    original = AssetRegistry.discover(REPO)
    walked = []
    walk = Path.walk

    def count_walk(path, **kwargs):
        walked.append(path)
        return walk(path, **kwargs)

    monkeypatch.setattr(Path, "walk", count_walk)
    assert AssetRegistry.discover(tmp_path).to_dict() == original.to_dict()
    assert walked == [tmp_path.resolve()]
    assert AssetRegistry.discover(REPO / "src/assetkit/pilot").get("anatomy:fixture:liver-hra")


def test_thyroid_resolution_without_gallery_or_payloads(tmp_path):
    write_record(tmp_path, ".", json.loads((REPO / THYROID_PACKAGE / RECORD).read_bytes()))
    resolved = AssetRegistry.discover(tmp_path).require_export(THYROID_REF, expected=THYROID_PIN)
    assert resolved.local_path is not None
    assert resolved.local_path == tmp_path.resolve() / "exports/r04/thyroid_gland.mesh"
    assert not resolved.local_path.exists()
    assert resolved.frame is not None and resolved.frame.convention == "voxel-index"
    assert resolved.voxel_grid is not None and resolved.voxel_grid.case == "s1127"
    assert resolved.provenance.registration == "native"


def test_downstream_catalogs_are_never_read_as_native_manifests(tmp_path):
    for root in ("lessons", "reviews", "sites", "transport"):
        folder = tmp_path / root / "sample"
        folder.mkdir(parents=True)
        (folder / "assets.json").write_text("not an AssetKit declaration")
    # A package can still be authored anywhere, including below a lesson.
    write_record(tmp_path, "lessons/sample/local-package", package())
    assert AssetRegistry.discover(tmp_path).counts()["assets"] == 1


@pytest.mark.parametrize("use_ref", [False, True])
def test_v2_record_binds_existing_portable_recipe_without_rewriting_its_pins(tmp_path, use_ref):
    from assetkit.records import load_record

    document = package()
    asset = document["assets"][0]
    revision = asset["revisions"][0]
    pin = {"sha256": sha256(b"mesh").hexdigest(), "bytes": 4}
    asset["sources"] = [{"sourceId": "original", "path": "input.glb", **pin}]
    revision.update(recipe="recipe.json", sourceIds=["original"])
    revision["exports"][0].update(pin)
    owner = write_record(tmp_path, "package", document).parent
    for member in ("mesh.glb", "input.glb"):
        (owner / member).write_bytes(b"mesh")
    source_file = "package/input.glb"
    if use_ref:
        upstream = package("anatomy:test:input")
        upstream["assets"][0]["revisions"][0]["exports"][0].update(pin)
        provider = write_record(tmp_path, "provider", upstream).parent
        (provider / "mesh.glb").write_bytes(b"mesh")
        source_file = "provider/mesh.glb"
        asset["sources"][0].pop("path")
        asset["sources"][0]["ref"] = {
            "asset": "anatomy:test:input",
            "revision": "r01",
            "export": "mesh",
        }
        write_record(tmp_path, "package", document)
    recipe = {
        "operation": "normal-i8",
        "source": {"path": source_file, **pin},
        "output": {"path": "package/mesh.glb", **pin},
    }
    (owner / "recipe.json").write_text(json.dumps(recipe))
    record = load_record(tmp_path, "package/asset.record.json", strict=False)
    assert [item.path for item in record.recipe_inputs] == [
        "package/recipe.json",
        source_file,
        "package/mesh.glb",
    ]


@pytest.mark.parametrize(
    "document",
    [
        {"schemaVersion": 2},
        {"schemaVersion": 2, "assets": []},
        {"schemaVersion": 2, "assetId": "anatomy:test:mesh"},
        package() | {"assetId": "anatomy:test:mesh"},
    ],
)
def test_v2_requires_nonempty_asset_array(tmp_path, document):
    write_record(tmp_path, "package", document)
    with pytest.raises(AssetKitError, match="requires nonempty assets"):
        AssetRegistry.discover(tmp_path)


def test_v2_recovery_cannot_be_declared_on_the_package_envelope(tmp_path):
    write_record(tmp_path, "package", package() | {"recovery": None})
    for read in (AssetRegistry.discover, AssetRegistry.load, check_asset_recoveries):
        with pytest.raises(AssetKitError, match="Recovery belongs on a source or export"):
            read(tmp_path)


@pytest.mark.parametrize(
    ("pin", "message"),
    [
        ({"sha256": "b" * 64, "bytes": 42}, "Conflicting byte pin"),
        ({"sha256": "a" * 64, "bytes": 43}, "Conflicting byte pin"),
        ({"sha256": "a" * 64}, "Malformed byte pin"),
    ],
)
def test_v2_source_reference_checks_the_input_pin(tmp_path, pin, message):
    use = package("anatomy:test:consumer")
    ref = {"asset": "anatomy:test:mesh", "revision": "r01", "export": "mesh"}
    use["assets"][0]["sources"] = [{"sourceId": "input", "ref": ref} | pin]
    write_record(tmp_path, "a-use", use)
    write_record(tmp_path, "z-owner", package())
    with pytest.raises(AssetKitError, match=message):
        AssetRegistry.discover(tmp_path)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("no-locator", "Missing locator for anatomy:test:mesh@r01:mesh"),
        ("sha256", "Malformed byte pin"),
        ("bytes", "Malformed byte pin"),
        ("duplicate-rev", "Duplicate revision 'r01'"),
        ("duplicate-export", "Duplicate export id anatomy:test:mesh@r01:mesh"),
    ],
)
def test_rejects_bad_export_declarations(tmp_path, change, message):
    document = package()
    revs = document["assets"][0]["revisions"]
    exports = revs[0]["exports"]
    if change == "no-locator":
        exports[0].pop("localPath")
    elif change == "duplicate-rev":
        revs.append(deepcopy(revs[0]))
    elif change == "duplicate-export":
        exports.append(deepcopy(exports[0]))
    else:
        exports[0][change] = False
    write_record(tmp_path, "package", document)
    with pytest.raises(AssetKitError, match=message):
        AssetRegistry.discover(tmp_path)


def test_duplicate_asset_lists_both_owners(tmp_path):
    for owner in ("one", "two"):
        write_record(tmp_path, owner, package())
    with pytest.raises(AssetKitError, match="one/asset.record.json.*two/asset.record.json"):
        AssetRegistry.discover(tmp_path)


def test_exact_lookup_reports_ref_and_conflicting_pins(tmp_path):
    write_record(tmp_path, "package", package())
    registry = AssetRegistry.discover(tmp_path)
    ref = ExportRef(asset="anatomy:test:mesh", revision="r01", export="mesh")
    with pytest.raises(AssetKitError, match=f"Unknown declared export: {ref.key}-unknown"):
        registry.require_export(ref.model_copy(update={"export": "mesh-unknown"}))
    with pytest.raises(AssetKitError, match=f"{ref.key}.*bytes=99.*bytes=42"):
        registry.require_export(ref, expected=BytePin("b" * 64, 99))


def test_cross_package_references_bind_after_all_owners_are_registered(tmp_path):
    ref = {"asset": "anatomy:test:upstream", "revision": "r01", "export": "mesh"}
    use = package()
    use["assets"][0]["sources"] = [{"sourceId": "upstream", "ref": ref}]
    use["assets"].append(package("anatomy:test:second")["assets"][0])
    write_record(tmp_path, "a-use", use)
    for invalid in (
        "anatomy:test:upstream@r01:mesh",
        ref | {"record": "z-owner/asset.record.json"},
    ):
        use["assets"][0]["sources"][0]["ref"] = invalid
        write_record(tmp_path, "a-use", use)
        with pytest.raises(AssetKitError, match="Invalid export reference"):
            AssetRegistry.discover(tmp_path)
    use["assets"][0]["sources"][0]["ref"] = ref
    write_record(tmp_path, "a-use", use)
    with pytest.raises(
        AssetKitError, match="Unresolved export reference anatomy:test:upstream@r01:mesh"
    ):
        AssetRegistry.discover(tmp_path)
    write_record(tmp_path, "z-owner", package("anatomy:test:upstream"))
    assert AssetRegistry.discover(tmp_path).counts()["assets"] == 3


@pytest.mark.parametrize("bad", ["/outside.glb", "../outside.glb", "link.glb", "nested/mesh.glb"])
def test_rejects_unsafe_export_and_ancillary_paths(tmp_path, bad):
    doc = package()
    owner = write_record(tmp_path, "package", doc).parent
    write_record(tmp_path, "package/nested", package("anatomy:test:child"))
    (owner / "link.glb").symlink_to(tmp_path / "outside.glb")
    doc["assets"][0]["artifacts"] = [{"path": bad}]
    with pytest.raises(AssetKitError, match="Unsafe package path"):
        write_record(tmp_path, "package", doc)
        AssetRegistry.discover(tmp_path)
    doc["assets"][0].pop("artifacts")
    doc["assets"][0]["revisions"][0]["exports"][0]["localPath"] = bad
    with pytest.raises(AssetKitError, match="Unsafe package path"):
        write_record(tmp_path, "package", doc)
        AssetRegistry.discover(tmp_path)


@pytest.mark.parametrize("envelope", [{"schemaVersion": 1}, {}, {"schemaVersion": True}])
def test_active_readers_reject_unversioned_and_v1_declarations(tmp_path, envelope):
    from assetkit.build import plan_record_sync

    document = package()["assets"][0] | envelope
    target = "package/asset.record.json"
    write_record(tmp_path, "package", document)
    for read in (
        lambda: AssetRegistry.discover(tmp_path),
        lambda: AssetRegistry.load_records(tmp_path, [target]),
        lambda: plan_record_sync(tmp_path, target),
        lambda: check_asset_recoveries(tmp_path),
    ):
        with pytest.raises(AssetKitError, match="schemaVersion"):
            read()


def test_discovery_checks_recovery_shape_without_opening_catalogs(tmp_path):
    document = package()
    asset = document["assets"][0]
    rev = asset["revisions"][0]
    rev["frame"] = {"convention": "glb-y-up-m"}
    rev["provenance"] = {"source": "test review", "registration": "registered"}
    asset["parts"] = [
        {
            "partId": "test",
            "selectors": ["author-node"],
            "provenance": {"source": "part review", "registration": "native"},
        }
    ]
    export = rev["exports"][0]
    export.pop("localPath")
    export.update(
        {
            "recovery": {
                "kind": "collection",
                "collection": "sample-archive",
                "member": "era/mesh.glb",
            },
            "frame": {"convention": "blender-z-up-m"},
            "partIds": ["test"],
        }
    )
    write_record(tmp_path, "package", document)
    ref = ExportRef(asset=asset["assetId"], revision="r01", export="mesh")
    resolved = AssetRegistry.discover(tmp_path).require_export(ref)
    assert resolved.local_path is None and resolved.recovery is not None
    assert resolved.frame is not None and resolved.frame.convention == "blender-z-up-m"
    assert resolved.voxel_grid is None
    assert resolved.provenance.source == "test review"
    (part,) = resolved.parts
    assert part.selectors == ("author-node",)
    assert part.provenance is not None and part.provenance.source == "part review"
    with pytest.raises(AssetKitError, match="Missing artifact file"):
        AssetRegistry.load_records(tmp_path, ["package/asset.record.json"])

    export["recovery"]["member"] = "../outside.glb"
    write_record(tmp_path, "package", document)
    with pytest.raises(AssetKitError, match="Invalid recovery locator"):
        AssetRegistry.discover(tmp_path)


@pytest.mark.parametrize("placement", ["artifact", "invented-owner"])
def test_explicit_file_owner_only_applies_to_shared_inputs_and_evidence(tmp_path, placement):
    document = package()
    asset = document["assets"][0]
    external = {"owner": "shared", "member": "data/file"}
    if placement == "artifact":
        asset["artifacts"] = [{"path": external}]
    else:
        write_record(tmp_path, "shared", package("anatomy:test:upstream"))
        asset["sources"] = [
            {"sourceId": "input", "path": {"owner": "shared/data", "member": "file"}}
        ]
    write_record(tmp_path, "consumer", document)
    with pytest.raises(AssetKitError):
        AssetRegistry.discover(tmp_path)


def test_asset_scoped_evidence_follows_provider_and_rejects_nested_members(tmp_path):
    provider = write_record(tmp_path, "old-provider", package("anatomy:test:provider")).parent
    consumer = package()
    ref = {"asset": "anatomy:test:provider", "member": "credit.txt"}
    rev = consumer["assets"][0]["revisions"][0]
    rev["frame"] = {"convention": "blender-z-up-m", "evidence": ref}
    path = write_record(tmp_path, "consumer", consumer)
    (provider / "credit.txt").write_text("Attribution")
    moved = tmp_path / "relocated"
    provider.rename(moved)
    registry = AssetRegistry.discover(tmp_path)
    result = registry.require_export(
        ExportRef(asset="anatomy:test:mesh", revision="r01", export="mesh")
    )
    assert result.frame is not None and result.frame.evidence == "relocated/credit.txt"
    write_record(tmp_path, "relocated/child", package("anatomy:test:child"))
    for value in (
        {"asset": "anatomy:test:missing", "member": "credit.txt"},
        {"asset": "anatomy:test:provider", "member": "../consumer/asset.record.json"},
        {"asset": "anatomy:test:provider", "member": "child/details.txt"},
    ):
        rev["frame"]["evidence"] = value
        path.write_text(json.dumps(consumer))
        with pytest.raises(AssetKitError):
            AssetRegistry.discover(tmp_path)
