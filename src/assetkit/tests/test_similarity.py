"""Discovery, reproducible presentation evidence and the only review write path."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from typer.testing import CliRunner

from assetkit.cli import app
from assetkit.comparison import compare, sketch
from assetkit.server import Library
from assetkit.similarity import (
    LEDGER,
    detail,
    entries,
    read_reviews,
    signals,
)
from med_assets.governance import encode_ledger

ROOT = Path(__file__).resolve().parents[3]
A = "anatomy:heart:cardiac-atlas@shared-source-r01:cardiac-static-ed"
B = "anatomy:heart:opaque-exterior@static-r02:exterior"


def test_fit_preserves_one_placement_and_rejects_a_distorted_neighbor():
    tri = np.array([[[0.0, 0, 0], [1.0, 0, 0], [0, 1.0, 0]]])
    a = {"a": tri, "b": tri + 3, "c": tri + 8}
    b = {k: v * 2 + 4 for k, v in a.items() if k != "c"}
    fit = compare(a, b)
    assert fit["result"] == "subset" and fit["scale"] == 0.5 and fit["onlyA"] == ["c"]
    b["b"][0, 1, 1] += 0.1
    assert compare(a, b)["faces"] == 1
    assert compare({"a": tri}, {"other": tri * 2 + 7})["result"] == "same"
    with pytest.raises(ValueError, match="Zero extent"):
        sketch({"flat": np.zeros((1, 3, 3))})


def fixture(repo: Path):
    paths = []
    for i in range(2):
        folder = repo / f"models/fixture-{i}"
        folder.mkdir(parents=True)
        raw = (
            np.array([3, 1], dtype="<u4").tobytes()
            + np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype="<f4").tobytes()
            + np.array([0, 1, 2], dtype="<u4").tobytes()
        )
        (folder / "sample.mesh").write_bytes(raw)
        pin = dict(
            localPath="sample.mesh",
            id="sample",
            bytes=len(raw),
            sha256=hashlib.sha256(raw).hexdigest(),
        )
        row = dict(
            assetId=f"anatomy:fixture:organ-{i}", revisions=[dict(revisionId="v1", exports=[pin])]
        )
        (folder / "asset.record.json").write_text(json.dumps(dict(schemaVersion=2, assets=[row])))
        paths.append(folder / "sample.mesh")
    lock = repo / "sites/anatomy-gallery/viewer.lock.json"
    lock.parent.mkdir(parents=True)
    lock.write_text('{"resources":[]}')
    return paths


def test_decision_is_explicit_and_stale_writes_cannot_overwrite(tmp_path, monkeypatch):
    paths = fixture(tmp_path)
    monkeypatch.chdir(tmp_path)
    lib = Library(Path("."))
    # Like the real CLI, initialize with a relative root. All future requests
    # must use that checkout even if the caller's working directory changes.
    monkeypatch.chdir(tmp_path.parent)
    report = json.loads(lib.similar({}))
    (pair,) = report["pairs"]
    assert pair["signals"]["bytes"] and pair["state"] == "Open"
    assert not (tmp_path / LEDGER).exists()
    msg = {k: pair[k] for k in ("left", "right", "token")}
    with pytest.raises(ValueError):
        lib.decide(json.dumps(dict(**msg, choice="Retire", note="test")).encode())
    req = json.dumps(
        dict(**msg, choice="Consolidate", preferred=pair["left"], note="Compare before migration")
    ).encode()
    assert json.loads(lib.decide(req))["choice"] == "Consolidate"
    assert paths[0].read_bytes() == paths[1].read_bytes()
    original = (tmp_path / LEDGER).read_bytes()
    assert original == encode_ledger(json.loads(original), "decisions").encode()
    with pytest.raises(ValueError, match="Stale"):
        lib.decide(req)
    (reviewed,) = json.loads(Library(tmp_path).similar({}))["pairs"]
    assert reviewed["state"] == "Consolidate"
    p = paths[1]
    raw = p.read_bytes()[:-4] + bytes(4)
    p.write_bytes(raw)
    record = p.with_name("asset.record.json")
    record.write_text(
        record.read_text().replace(
            hashlib.sha256(paths[0].read_bytes()).hexdigest(), hashlib.sha256(raw).hexdigest()
        )
    )
    (changed,) = json.loads(Library(tmp_path).similar({}))["pairs"]
    assert changed["state"] == "Reopened"
    with pytest.raises(ValueError, match="Stale"):
        lib.decide(req.replace(msg["token"].encode(), reviewed["token"].encode()))
    assert original == (tmp_path / LEDGER).read_bytes()
    record.unlink()
    assert len(json.loads(Library(tmp_path).similar({}))["orphaned"]) == 1


def test_cli_surfaces_unavailable_and_rejects_invalid_pair(tmp_path):
    paths = fixture(tmp_path)
    paths[0].unlink()
    run = CliRunner()
    args = ["--repo", str(tmp_path), "similar"]
    result = run.invoke(app, args)
    queue_doc = json.loads(result.stdout)
    assert queue_doc["measured"] == 1
    assert run.invoke(app, [*args, "unknown", "other"]).exit_code == 2
    p = queue_doc["pairs"][0]
    result = run.invoke(app, [*args, p["right"], p["left"]])
    row = json.loads(result.stdout)
    assert not row["canSave"] and "geometry" not in row
    assert "unavailable" in row


def test_heart_presentation_matches_the_owner_visibility_rule():
    data = json.loads(Library(ROOT).snapshot())
    data["items"] = [a for a in data["items"] if a["id"] in {A.split("@")[0], B.split("@")[0]}]
    index = entries(ROOT, data, screen=True)
    locked = read_reviews(ROOT)
    assert (A, B) in locked
    if index[A].shape is None or index[B].shape is None:
        assert all(e.row["storage"] == "pointer-match" for e in [index[A], index[B]] if not e.shape)
        pytest.skip("Heart comparisons require hydrated GLBs")
    s = signals(index[A], index[B])
    assert s["nodes"] == 124 and "tasks" in s
    case = detail(ROOT, index, A, B)
    assert case["geometry"]["result"] == "subset"
    g = case["geometry"]
    assert g["faces"] == 152216 and not g["onlyB"]
    hidden = json.loads((ROOT / "heart/exterior-presentation/visibility-spec.json").read_bytes())
    assert sorted(hidden["opaque_exterior_hidden_names"]) == g["onlyA"]
    assert g["scale"] == pytest.approx(1 / 0.9467541, rel=1e-6)
    if case["state"] == "Presentation" and case["review"]["preferred"] == A:
        preset = next(p for p in index[A].row["presentations"] if p["export"] == B)
        assert set(preset["objects"]) == {x for x, _ in g["shared"]}


def test_check_shortlist_and_record_through_cli(tmp_path):
    fixture(tmp_path)
    invoke = CliRunner()
    commands = ["--repo", str(tmp_path)]
    result = invoke.invoke(app, [*commands, "similar", "--verify"])
    assert result.exit_code == 0
    (pair,) = json.loads(result.stdout)["pairs"]
    assert pair["check"]["result"] == "same" and pair["check"]["faces"] == 1
    assert not (tmp_path / LEDGER).exists()
    record = {k: pair[k] for k in ("left", "right", "token")}
    request = tmp_path / "review.json"
    request.write_text(
        json.dumps(dict(**record, choice="Investigate", note="Unresolved material difference."))
    )
    assert invoke.invoke(app, [*commands, "curate", str(request)]).exit_code == 0
    assert invoke.invoke(app, [*commands, "curate", str(request)]).exit_code == 2
    assert (
        json.loads(invoke.invoke(app, [*commands, "similar"]).stdout)["pairs"][0]["state"]
        == "Investigate"
    )


def test_before_registration_identify_owner_and_check_polish(tmp_path):
    paths = fixture(tmp_path)
    draft = tmp_path / "draft.mesh"
    draft.write_bytes(paths[0].read_bytes())
    invoke = CliRunner()
    args = ["--repo", str(tmp_path), "reuse", draft.name]
    result = invoke.invoke(app, args)
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    first = report["matches"][0]
    assert first["sameBytes"] and first["owner"] == "models/fixture-0/asset.record.json"
    assert first["candidateContained"] and first["matchedTriangles"] == 1
    edited = bytearray(draft.read_bytes())
    edited[20:24] = np.float32(1.1).tobytes()
    draft.write_bytes(edited)
    changed = invoke.invoke(app, [*args, "--base", first["key"]])
    assert changed.exit_code == 0, changed.output
    item = json.loads(changed.stdout)["matches"][0]
    assert item["key"] == first["key"] and not item["sameBytes"] and item["geometry"] == "different"
    assert invoke.invoke(app, [*args, "--base", "unknown"]).exit_code == 2
    draft.write_bytes(b"invalid")
    assert invoke.invoke(app, args).exit_code == 2
    draft.unlink()
    assert invoke.invoke(app, args).exit_code == 2
    assert not (tmp_path / LEDGER).exists()
