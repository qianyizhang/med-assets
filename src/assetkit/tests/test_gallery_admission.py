"""Candidate Gallery compiler and native reverse reader acceptance."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import mimetypes
import shutil
import subprocess
from copy import deepcopy
from pathlib import Path
from urllib.parse import quote

import pytest

from assetkit import AssetKitError, Review, Workspace
from assetkit import gallery as gate
from assetkit.ultrasound import gallery as library
from med_assets.teaching import CurrentTeaching

REPO = Path(__file__).resolve().parents[3]
SITE = REPO / "sites/anatomy-gallery"
ADIPOSE = "models/adipose-context/r01/selected-source-pads.glb"
FIRST_FORK = "models/bronchial_tree/exports/first-fork-fairing-r15/bronchial-first-fork.glb"
LIVER = "models/liver/exports/teaching-economy-r02/liver.glb"
LIVER_SOURCE = "models/liver/exports/hra-female-v1.10-r02/liver.glb"
LIVER_ROUTE = "library/liver/teaching-economy-r02"
TERMINAL = "lessons/one-breath/terminal-study-r02/terminal-airspaces.glb"
DENTAL_TOOL = "dental-review/cotton-tweezers-r04/cotton-tweezers.glb"
FITTED_HEART = "body/3d/assets/motion/heart_animated_clinical.glb"
FDI31 = "reviews/swirendo_fdi31/2026-10-27-interface-locked/media/A_1_31_T2_SEG_na__layered.glb"


def _read(path: Path):
    return json.loads(path.read_text())


def test_delivery_only_admission_requires_the_exact_public_entry(monkeypatch: pytest.MonkeyPatch):
    document = _read(REPO / gate.DELIVERY_INDEX)
    asset = next(row for row in document["assets"] if row.get("path") == FDI31)
    asset["bytes"] -= 1
    original = gate._document
    monkeypatch.setattr(
        gate,
        "_document",
        lambda repo, name: document if name == gate.DELIVERY_INDEX else original(repo, name),
    )
    with pytest.raises(AssetKitError, match="delivery-only file lacks an exact public entry"):
        gate._check_dispositions(REPO, gate.read_library_admission(REPO))


def test_gallery_admission_indexes_exact_catalog_routes_without_runtime_weight() -> None:
    workspace = Workspace.load(REPO, include_legacy_adapters=False)
    admission = gate.read_library_admission(REPO, workspace.registry)
    current = CurrentTeaching(REPO)
    assert all(admission.paths[selection.path].ref for selection, _ in current.selected())
    for path, kind in (
        (LIVER_SOURCE, "replay-only"),
        (DENTAL_TOOL, "unavailable"),
        (FITTED_HEART, "unavailable"),
    ):
        disposition = admission.paths[path].disposition
        assert disposition and disposition.kind == kind

    readers = {
        reader.consumer_id
        for reader in workspace.impact("anatomy:hra:liver@r02:teaching-economy").consumers
    }
    assert readers == {f"gallery:candidate:{LIVER_ROUTE}"}
    assert workspace.impact(LIVER_SOURCE).status == "unknown-target"
    reader_id = "gallery:candidate:library/terminal-airspaces-r02"
    terminal = admission.paths[TERMINAL]
    assert terminal.ref
    export = workspace.registry.require_export(terminal.ref)
    assert (
        export.local_path == REPO / "lessons/one-breath/terminal-airspaces/terminal-airspaces.glb"
    )
    assert not (REPO / TERMINAL).exists()
    impact = workspace.impact(terminal.ref.key)
    (selection,) = impact.selections
    (review,) = impact.reviews
    assert isinstance(review, Review)
    assert review.id == selection.review_id == current.selections[TERMINAL].assessment_sha256
    assert (
        review.export_path
        == selection.export_path
        == export.local_path.relative_to(REPO).as_posix()
    )
    assert review.evidence
    issued_readme = str(Path(TERMINAL).with_name("README.md"))
    assert any(
        source.get("path") == issued_readme
        and source.get("checkoutPath") == current.retained_files[issued_readme]
        for source in review.evidence.sources
    )
    readers = impact.consumers
    assert [(r.consumer_id, r.pins[0].record) for r in readers] == [
        (reader_id, "lessons/one-breath/terminal-airspaces/asset.record.json")
    ]
    catalog = [row for row in workspace.delivery.consumers if row.owner_path == gate.ADMISSION]
    assert len(catalog) == len(
        {reader.route for row in admission.paths.values() if row.ref for reader in row.readers}
    )
    assert all(pin.stage == "catalog" for row in catalog for pin in row.pins)
    assert all(workspace.bundle(row.id).total_bytes == 0 for row in catalog)


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("remove", "Missing Gallery Library admission"),
        ("ref", "Gallery package ref differs"),
        ("historical", "requires an exact package ref"),
        ("replay", "differs from its package source"),
        ("unavailable", "identity or availability differs"),
        ("selection", "differs from its maintained task"),
    ],
)
def test_gallery_compiler_gate_rejects_false_claims(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
    message: str,
) -> None:
    path = REPO / gate.ADMISSION
    document = _read(path)
    paths = document["paths"]
    files = [
        {
            "path": item,
            "reader": reader,
            "sha256": row["sha256"],
            "bytes": row["bytes"],
            "unavailable": row.get("unavailable"),
        }
        for item, row in paths.items()
        for reader in row["readers"]
    ]
    selections = [
        {
            **assessment.row["export"],
            "taskId": selection.task_id,
            "familyId": selection.family_id,
            "collection": selection.collection,
        }
        for selection, assessment in CurrentTeaching(REPO).selected()
    ]
    if mutation == "remove":
        del paths[LIVER]
    elif mutation == "ref":
        paths[LIVER]["ref"] = paths.pop(TERMINAL)["ref"]
    elif mutation == "historical":
        paths[LIVER]["disposition"] = paths[LIVER_SOURCE]["disposition"]
        paths[LIVER]["entryId"] = "incorrect-retained-liver"
        del paths[LIVER]["ref"]
    elif mutation == "replay":
        paths[LIVER_SOURCE]["disposition"]["evidence"] = "models/diaphragm/asset.record.json"
    elif mutation == "unavailable":
        next(file for file in files if file["path"] == FITTED_HEART)["unavailable"] = None
    elif mutation == "selection":
        next(row for row in selections if row["path"] == LIVER)["taskId"] = (
            "terminal-airspace-study"
        )
    original = gate._document
    monkeypatch.setattr(
        gate,
        "_document",
        lambda repo, name: document if name == gate.ADMISSION else original(repo, name),
    )
    compiled = gate.CompiledLibrary.model_validate({"files": files, "selections": selections})
    with pytest.raises(AssetKitError, match=message):
        gate.check_compiled_library(REPO, compiled)


@pytest.mark.parametrize("broken", ["missing", "invalid-pointer", "mismatch"])
def test_native_catalog_checks_payloads_without_blocking_unrelated_exports(
    tmp_path: Path, broken: str
) -> None:
    payload = b"test native asset"
    digest = hashlib.sha256(payload).hexdigest()
    package = tmp_path / "models/demo"
    package.mkdir(parents=True)
    record = "models/demo/asset.record.json"
    valid_path = "models/demo/valid.glb"
    broken_path = "models/demo/broken.glb"
    (tmp_path / valid_path).write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {len(payload)}\n"
    )
    if broken == "invalid-pointer":
        (tmp_path / broken_path).write_text("version https://git-lfs.github.com/spec/v1\ninvalid")
    elif broken == "mismatch":
        (tmp_path / broken_path).write_bytes(payload + b"!")
    (tmp_path / record).write_text(
        json.dumps(
            {
                "schemaVersion": 2,
                "assets": [
                    {
                        "assetId": "anatomy:fixture:demo",
                        "revisions": [
                            {
                                "revisionId": "r01",
                                "exports": [
                                    {
                                        "id": name,
                                        "localPath": Path(path).name,
                                        "sha256": digest,
                                        "bytes": len(payload),
                                    }
                                    for name, path in (
                                        ("valid", valid_path),
                                        ("broken", broken_path),
                                    )
                                ],
                            }
                        ],
                    }
                ],
            }
        )
    )
    catalog = gate.export_native_catalog(tmp_path)
    (key,) = catalog["byPath"][valid_path]
    assert catalog["byRef"][key]["sha256"] == digest
    assert catalog["byPath"][broken_path] == []
    assert len(catalog["byRef"]) == 1

    admission = gate.LibraryAdmission.model_validate(
        {
            "schemaVersion": 2,
            "paths": {
                broken_path: {
                    "sha256": digest,
                    "bytes": len(payload),
                    "readers": [
                        {"family": "demo", "route": "library/demo", "role": "family-media"}
                    ],
                    "ref": {**catalog["byRef"][key]["ref"], "export": "broken"},
                }
            },
        }
    )
    admission_path = tmp_path / gate.ADMISSION
    admission_path.parent.mkdir(parents=True)
    admission_path.write_text(admission.to_json())
    compiled = gate.CompiledLibrary.model_validate(
        {
            "files": [
                {
                    "path": broken_path,
                    "sha256": digest,
                    "bytes": len(payload),
                    "reader": {"family": "demo", "route": "library/demo", "role": "family-media"},
                }
            ],
            "selections": [],
        }
    )
    with pytest.raises(AssetKitError, match=f"Gallery native export storage is {broken}"):
        gate.check_compiled_library(tmp_path, compiled)


def _stage_compiler_inputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    tools = SITE / "tools"
    monkeypatch.syspath_prepend(str(REPO))
    monkeypatch.syspath_prepend(str(tools))
    spec = importlib.util.spec_from_file_location("gallery_runtime", tools / "gallery_runtime.py")
    assert spec is not None and spec.loader is not None
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)

    def pointer_safe_campaign(repo: Path, _index: Path) -> list[dict]:
        # The review store verifies declared LFS identities in shallow CI. The normal
        # bootstrap additionally verifies hydrated image bytes before writing these URLs.
        current = CurrentTeaching(repo)
        campaign = []
        for accepted in current.gallery():
            row = {**accepted.row, **accepted.attribution, "taskId": accepted.task_id}
            row["views"] = [
                {
                    **view,
                    "mediaType": mimetypes.guess_type(view["path"])[0],
                    "url": f"/review-evidence/{view['sha256']}/{quote(Path(view['path']).name)}",
                }
                for view in row["views"]
            ]
            if selection := current.selections.get(row["export"]["path"]):
                maintained = {
                    "collection": selection.collection,
                    "family": selection.family,
                    "familyId": selection.family_id,
                    "taskId": selection.task_id,
                }
                if selection.shared_owner:
                    maintained.update(label=selection.label, sharedOwner=selection.shared_owner)
                row["maintained"] = maintained
                row["assessmentSha256"] = accepted.sha256
            campaign.append(row)
        return campaign

    monkeypatch.setattr(runtime, "prepare_campaign_reviews", pointer_safe_campaign)
    project = tmp_path / "project"
    content = project / "src/content"
    shutil.copytree(SITE / "app/src/content", content)
    runtime.prepare_library_inputs(
        REPO,
        content / "assets/delivery-index.json",
        content / "gallery/teaching-inputs",
    )
    stale = _read(REPO / gate.ADMISSION)
    stale["paths"][ADIPOSE]["sha256"] = "0" * 64
    read_document = gate._document
    with monkeypatch.context() as planning:
        planning.setattr(
            gate,
            "_document",
            lambda repo, name: stale if name == gate.ADMISSION else read_document(repo, name),
        )
        # Planning must reach the compiler before checking the proposed pins.
        runtime.prepare_library_inputs(
            REPO, content / "assets/delivery-index.json", tmp_path / "plan-inputs", planning=True
        )
    return project


def test_real_compiler_requires_fresh_admission_and_plans_new_revision_route(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = shutil.which("node")
    if not node or not shutil.which("uv"):
        pytest.skip("Candidate compiler needs Node 24 and uv")
    project = _stage_compiler_inputs(tmp_path, monkeypatch)
    content = project / "src/content/gallery"
    command = [
        node,
        str(SITE / "tools/compile_library.mjs"),
        str(project),
        "candidate",
        "test",
        "--offline",
    ]

    def compile_candidate(*args: str):
        return subprocess.run([*command, *args], cwd=REPO, capture_output=True, text=True)

    before = (REPO / gate.ADMISSION).read_bytes()
    result = compile_candidate()
    assert result.returncode == 0, result.stderr
    compiled = content / "selected-library.json"
    previous = compiled.read_bytes()
    current = _read(compiled)
    liver = next(row for row in current["rows"] if row["id"] == "liver")
    assert liver["recommended"] == LIVER_ROUTE
    assert any(
        item["path"] == FITTED_HEART and item["unavailable"]
        for row in current["rows"]
        for version in row["history"]
        for item in version["exports"]
    )

    editions = content / "library-editions.json"
    original_editions = editions.read_bytes()
    declarations = _read(editions)
    new_route = "library/liver/refreshed-edition"
    declarations[LIVER] = new_route
    editions.write_text(json.dumps(declarations))
    result = compile_candidate()
    assert result.returncode != 0
    assert "Compiled Gallery Library reader routes or roles differ" in result.stderr
    assert compiled.read_bytes() == previous

    result = compile_candidate(str(tmp_path / "plan-inputs"))
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    prior_paths = json.loads(before)["paths"]
    assert plan["paths"][LIVER]["ref"] == prior_paths[LIVER]["ref"]
    assert {reader["route"] for reader in plan["paths"][LIVER]["readers"]} == {new_route}
    assert plan["paths"][LIVER_SOURCE]["disposition"] == prior_paths[LIVER_SOURCE]["disposition"]
    assert (REPO / gate.ADMISSION).read_bytes() == before
    assert compiled.read_bytes() == previous

    editions.write_bytes(original_editions)
    packages = content / "library-packages.json"
    original_packages = _read(packages)
    adipose_ref = prior_paths[ADIPOSE]["ref"]
    projection = content / "teaching-inputs/assetkit-exports.json"
    original_projection = projection.read_bytes()
    staged = json.loads(original_projection)
    staged["selections"][LIVER]["assessmentSha256"] = "0" * 64
    projection.write_text(json.dumps(staged))
    result = compile_candidate()
    assert result.returncode != 0
    assert "Gallery assessments differ from the prepared bindings" in result.stderr
    assert compiled.read_bytes() == previous

    # Distinct declared exports may share the locator and the bytes. The explicit
    # media selection must still match the identity admitted for this alias.
    staged = json.loads(original_projection)
    (admitted_key,) = staged["byPath"][ADIPOSE]
    sibling = {**adipose_ref, "export": "sibling"}
    sibling_key = f"{sibling['asset']}@{sibling['revision']}:{sibling['export']}"
    staged["byRef"][sibling_key] = {**staged["byRef"][admitted_key], "ref": sibling}
    staged["byPath"][ADIPOSE].append(sibling_key)
    projection.write_text(json.dumps(staged))
    declarations = deepcopy(original_packages)
    next(row for row in declarations["packages"] if row["id"] == "adipose-context")["media"][0] = {
        "ref": sibling
    }
    packages.write_text(json.dumps(declarations))
    result = compile_candidate()
    assert result.returncode != 0
    assert "Gallery media ref differs from the admitted export" in result.stderr
    assert compiled.read_bytes() == previous
    projection.write_bytes(original_projection)
    packages.write_text(json.dumps(original_packages))
    cases = [
        (
            {"ref": {**adipose_ref, "export": "unknown"}},
            "Unknown or unverified Gallery native export",
        ),
        ({"ref": adipose_ref, "bytes": None}, "Gallery media requires a ref or entry ID"),
        (
            {
                "path": ADIPOSE,
                **{field: prior_paths[ADIPOSE][field] for field in ("sha256", "bytes")},
            },
            "Gallery media requires a ref or entry ID",
        ),
        (
            {"ref": prior_paths[LIVER]["ref"]},
            "Compiled Gallery Library reader routes or roles differ",
        ),
    ]
    for entry, error in cases:
        declarations = deepcopy(original_packages)
        row = next(item for item in declarations["packages"] if item["id"] == "adipose-context")
        row["media"][0] = entry
        packages.write_text(json.dumps(declarations))
        result = compile_candidate()
        assert result.returncode != 0
        assert error in result.stderr
        assert compiled.read_bytes() == previous

    declarations = deepcopy(original_packages)
    row = next(item for item in declarations["packages"] if item["id"] == "liver")
    retained_id = prior_paths[LIVER_SOURCE]["entryId"]
    next(item for item in row["media"] if item.get("entryId") == retained_id)["entryId"] += "-wrong"
    packages.write_text(json.dumps(declarations))
    result = compile_candidate(str(content / "teaching-inputs"))
    assert result.returncode != 0
    assert "Unknown retained Gallery entry" in result.stderr
    assert compiled.read_bytes() == previous

    packages.write_text(json.dumps(original_packages))
    for filename, path in (("delivery-index.json", ADIPOSE), ("local-delivery.json", FIRST_FORK)):
        index = content.parent / "assets" / filename
        original = index.read_bytes()
        catalog = json.loads(original)
        next(item for item in catalog["assets"] if item.get("path") == path)["sha256"] = "f" * 64
        index.write_text(json.dumps(catalog))
        result = compile_candidate()
        assert result.returncode != 0
        assert (
            f"Library delivery differs from the verified AssetKit export: {path}" in result.stderr
        )
        assert compiled.read_bytes() == previous
        if filename == "delivery-index.json":
            declarations = deepcopy(original_packages)
            row = next(row for row in declarations["packages"] if row["id"] == "adipose-context")
            row["media"] = []
            row["revisions"] = [{"exports": [path]}]
            packages.write_text(json.dumps(declarations))
            result = compile_candidate()
            assert result.returncode != 0
            assert (
                f"Library delivery differs from the verified AssetKit export: {path}"
                in result.stderr
            )
            assert compiled.read_bytes() == previous
            packages.write_text(json.dumps(original_packages))
        index.write_bytes(original)


def test_worked_library_checks_native_exports_and_rejects_stale_chapter_reviews(monkeypatch):
    selections = _read(SITE / "app/src/content/gallery/library-packages.json")["workedAnatomy"]
    registry = Workspace.load(REPO, include_legacy_adapters=False).registry
    study = REPO / "experiments/ultrasound-sweep"
    models = library.worked_library(REPO, registry, study, selections)
    admitted = gate.read_library_admission(REPO, registry).paths
    assert len({m["asset"] for m in models.values()}) == 9
    assert len({(m["asset"], m["revision"]) for m in models.values()}) == 11
    assert len(models) == 33
    shared = {
        "anatomy:authored:nuchal-translucency@r01:fetal-profile": "anatomy:authored:pregnancy-first@r01:fetus",
        "anatomy:authored:s1233-renal-obstruction@renal-r01:kidney-cortex-shell": "anatomy:s1233:kidney-right@r01:kidney-right",
        "anatomy:authored:s1127-thyroid-nodule@r01:thyroid-lobe-shell": "anatomy:s1127:thyroid@r04:thyroid",
    }
    for key, model in models.items():
        assert model["workedUses"]
        assert any(use.get("review") for use in model["workedUses"])
        path = admitted[model["path"]]
        assert path.ref and path.ref.key == shared.get(key, key)
        assert path.sha256 == model["sha256"] and path.bytes == model["bytes"]
        assert any(reader.route.endswith("/" + model["revision"]) for reader in path.readers)
        assert all(
            use["url"].startswith("/ultrasound-player/worked/tours/") for use in model["workedUses"]
        )

    validate = library.validate_reviews

    def stale(path, **options):
        doc = validate(path, **options)
        doc["records"][0]["chapterSha256"] = "0" * 64
        return doc

    monkeypatch.setattr(library, "validate_reviews", stale)
    with pytest.raises(ValueError, match="Stale worked Library assessment"):
        library.worked_library(
            REPO, registry, study, {"atrioventricular-leaflets-wave-4b": ["r01"]}
        )
