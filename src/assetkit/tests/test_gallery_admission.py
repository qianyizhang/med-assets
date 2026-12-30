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
from med_assets.teaching import ASSESSMENTS, SELECTIONS, CurrentTeaching, assessment_digest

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
    workspace = Workspace.load(REPO)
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
    tmp_path: Path,
    mutation: str,
    message: str,
) -> None:
    def write(name: str, raw: bytes) -> dict:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    def document(name: str, value: dict) -> None:
        write(name, json.dumps(value).encode())

    def pin(claim: dict) -> dict:
        return {key: claim[key] for key in ("bytes", "sha256")}

    package = "models/demo"
    record = f"{package}/asset.record.json"
    asset = "anatomy:fixture:demo"
    revision = "r01"
    export = write(f"{package}/model.glb", b"reviewed export")
    sibling = write(f"{package}/sibling.glb", b"other export")
    source = write(f"{package}/source.glb", b"replay input")
    view = write("reviews/capture.jpg", b"reviewed view")
    unavailable = f"{package}/retired.glb"
    document(
        record,
        {
            "schemaVersion": 2,
            "assets": [
                {
                    "assetId": asset,
                    "sources": [{"sourceId": "original", "path": "source.glb", **pin(source)}],
                    "revisions": [
                        {
                            "revisionId": revision,
                            "sourceIds": ["original"],
                            "exports": [
                                {"id": name, "localPath": Path(item["path"]).name, **pin(item)}
                                for name, item in (("model", export), ("sibling", sibling))
                            ],
                        }
                    ],
                }
            ],
        },
    )
    assessment = {
        "export": export,
        "task": "Trace the visible branch.",
        "views": [view],
        "sources": [{"path": view["path"]}],
        "axes": [{"score": 3, "observation": "The branch is visible."}] * 4,
    }
    task = "trace-branch"
    owner = "reviews/fixture.json"
    attribution = {"date": "2026-11-22", "evaluator": "Reviewer", "rubric": {"revision": "fixture"}}
    digest = assessment_digest(
        {"owner": owner, "attribution": attribution, "assessment": assessment, "taskId": task}
    )
    document(owner, {"schemaVersion": 1, **attribution, "assessments": [assessment]})
    document(
        ASSESSMENTS,
        {
            "schemaVersion": 1,
            "attributions": {},
            "assessments": [
                {
                    "path": export["path"],
                    "taskId": task,
                    "sha256": digest,
                    "base": {"path": owner, "sha256": assessment_digest(assessment)},
                }
            ],
        },
    )
    document(
        SELECTIONS,
        {
            "schemaVersion": 1,
            "families": {"demo": {"label": "Demo"}},
            "collections": [
                {
                    "id": "demo",
                    "label": "Demo",
                    "families": [
                        {
                            "id": "demo",
                            "exports": [
                                {
                                    "ref": {
                                        "asset": asset,
                                        "revision": revision,
                                        "export": "model",
                                    },
                                    **pin(export),
                                    "taskId": task,
                                    "assessmentSha256": digest,
                                }
                            ],
                        }
                    ],
                }
            ],
        },
    )
    document(gate.DELIVERY_INDEX, {"assets": []})
    reader = {"family": "demo", "route": "library/demo", "role": "family-media"}
    replay = {"kind": "replay-only", "evidence": record, "reason": "Required for rebuild"}
    paths = {
        export["path"]: {
            **pin(export),
            "readers": [reader],
            "ref": {"asset": asset, "revision": revision, "export": "model"},
        },
        source["path"]: {
            **pin(source),
            "readers": [reader],
            "entryId": "replay",
            "disposition": replay,
        },
        unavailable: {
            **pin(sibling),
            "readers": [reader],
            "entryId": "retired",
            "unavailable": "Retired",
            "disposition": {"kind": "unavailable", "evidence": owner, "reason": "Retired"},
        },
    }
    files = {
        name: {"path": name, "reader": reader, **pin(row), "unavailable": row.get("unavailable")}
        for name, row in paths.items()
    }
    selection = {**export, "familyId": "demo", "collection": "Demo", "taskId": task}

    def check() -> None:
        document(gate.ADMISSION, {"schemaVersion": 2, "paths": paths})
        compiled = gate.CompiledLibrary.model_validate(
            {"files": list(files.values()), "selections": [selection]}
        )
        gate.check_compiled_library(tmp_path, compiled)

    check()
    if mutation == "remove":
        del paths[export["path"]]
    elif mutation == "ref":
        paths[export["path"]]["ref"] = {"asset": asset, "revision": revision, "export": "sibling"}
    elif mutation == "historical":
        row = paths[export["path"]]
        del row["ref"]
        row.update(entryId="historical", disposition={**replay, "kind": "historical"})
    elif mutation == "replay":
        paths[source["path"]]["sha256"] = files[source["path"]]["sha256"] = "0" * 64
    elif mutation == "unavailable":
        files[unavailable]["unavailable"] = None
    elif mutation == "selection":
        selection["taskId"] = "different-task"
    with pytest.raises(AssetKitError, match=message):
        check()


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
    # The package uses a native ref to the exact replay baseline. The issued
    # source still exposes the original path to Gallery clients.
    issued = _read(content / "gallery/teaching-inputs/ultrasound-library.json")
    corrected = issued["assets"]["anatomy:authored:pregnancy-late@r03:fetus"]
    baseline = next(
        s for s in corrected["sources"] if s["sourceId"] == "source:gestation:late-fetus-r01"
    )
    assert baseline["path"] == "models/pregnancy_late_ultrasound/exports/r01/fetus.mesh"
    assert "ref" not in baseline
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
    registry = Workspace.load(REPO).registry
    admitted = gate.read_library_admission(REPO, registry).paths
    admission = {p: row.to_dict() for p, row in admitted.items()}
    models = library.library_metadata(REPO, registry, admission)["workedAssets"]
    assert len({m["asset"] for m in models.values()}) == 9
    assert len({(m["asset"], m["revision"]) for m in models.values()}) == 11
    assert len(models) == 33
    assert sum(len(m["workedUses"]) for m in models.values()) == 80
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
        assert all("url" not in use for use in model["workedUses"])
        for use in model["workedUses"]:
            figure = use["review"]["figure"]
            assert figure["url"].startswith(f"/review-evidence/{figure['sha256']}/")
    assert len(library.library_metadata(REPO, registry, admission)["assets"]) == 126
    with pytest.raises(ValueError, match="Changed Library geometry"):
        path = next(iter(models.values()))["path"]
        library.library_metadata(
            REPO, registry, {**admission, path: {**admission[path], "sha256": "0" * 64}}
        )

    validate = library.validate_reviews

    def stale(path, **options):
        doc = validate(path, **options)
        doc["records"][0]["chapterSha256"] = "0" * 64
        return doc

    monkeypatch.setattr(library, "validate_reviews", stale)
    with pytest.raises(ValueError, match="Stale worked Library assessment"):
        library.library_metadata(REPO, registry, admission)
