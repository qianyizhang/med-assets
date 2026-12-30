"""Keep geometry, file identity, maintenance and review acceptance distinct."""

import hashlib
import json
import runpy
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from typer.testing import CliRunner

from assetkit.blobs import read_verified
from assetkit.cli import app
from assetkit.comparison import compare, near_candidate, sketch, surface
from assetkit.components import NamedSurfaces, boundary_counts, identifiers, packed_parts
from assetkit.library import inspect_library
from assetkit.maintenance import SOURCES, contracts, source_groups
from assetkit.server import Library
from assetkit.similarity import LEDGER, entries, queue, signals
from assetkit.tests.test_similarity import fixture
from med_assets.glb import decode, encode

ROOT = Path(__file__).resolve().parents[3]
POINTS = np.array([[0.0, 0, 0], [1.0, 0, 0], [1.0, 1.0, 0], [0, 1.0, 0]])
SQUARE = POINTS[[[0, 1, 2], [0, 2, 3]]]


def test_identity_precedes_triangle_count_and_ambiguous_names_fail_closed():
    a = NamedSurfaces()
    b = NamedSurfaces()
    for key, movement in (("FJ1001", 0), ("FJ1002", 2)):
        a[key + " Original"] = SQUARE + movement
        b["new " + key] = SQUARE + movement
        b.identify("new " + key, {"source_file_id": key})
    b["extra"] = SQUARE + 4
    g = compare(a, b)
    assert g["shared"] == [("FJ1001 Original", "new FJ1001"), ("FJ1002 Original", "new FJ1002")]
    assert g["relationship"] == "Geometric subset"
    b["copy"] = SQUARE
    b.identify("copy", {"source_file_id": "FJ1001"})
    assert "FJ1001" not in identifiers(b)
    assert compare(a, b)["shared"] == [("FJ1002 Original", "new FJ1002")]


def test_reordered_faces_preserve_orientation_and_multiplicity():
    a = {"Surface": SQUARE}
    g = compare(a, {"Surface": SQUARE[::-1, [1, 2, 0], :]})
    assert g["relationship"] == "Equivalent geometry"
    assert g["differences"][0]["kind"] == "Reordered faces"
    inverted = compare(a, {"Surface": SQUARE[:, ::-1]})
    assert not inverted["faces"]
    assert inverted["differences"][0]["reversedFaces"] == 2
    duplicate = compare({"Surface": SQUARE[[0, 1, 1]]}, {"Surface": SQUARE[[0, 0, 1]]})
    assert not duplicate["faces"]
    other = POINTS[[[0, 1, 3], [1, 2, 3]]]
    flip = compare(a, {"Surface": other})
    assert flip["differences"][0]["kind"] == "Changed triangulation"
    assert flip["differences"][0]["changedFaces"] == 2
    assert not flip["faces"]


def test_exact_corners_win_before_tolerance_without_welding_close_vertices():
    # Both inner points are closer than the tolerance, as in the fetal outflow drafts.
    vertices = np.vstack([POINTS, [0.25, 0.25, 0], [0.25, 0.25, 1e-8]])
    faces = vertices[[[0, 1, 4], [2, 3, 5]]]
    original = {"Surface": faces}
    reordered = faces[::-1, [1, 2, 0]].copy()
    verified = compare(original, {"Surface": reordered})
    assert verified["relationship"] == "Equivalent geometry" and verified["maxError"] == 0
    assert verified["differences"][0]["kind"] == "Reordered faces"
    assert not compare(original, {"Surface": reordered[:, ::-1]})["shared"]
    reordered[0, 1, 2] += 1e-9
    ambiguous = compare(original, {"Surface": reordered})
    assert not ambiguous["shared"]
    assert ambiguous["differences"][0]["kind"] == "Ambiguous vertices"


def test_close_fit_is_a_lead_only():
    a = {"Surface": SQUARE}
    b = {"Surface": SQUARE.copy()}
    b["Surface"][0, 1, 0] -= 0.001
    assert near_candidate(sketch(a), sketch(b))
    g = compare(a, b)
    assert g["relationship"] == "Near-duplicate geometry" and g["result"] == "different"
    assert not g["shared"] and g["nearError"] == pytest.approx(0.001)
    b["Surface"][0, 1, 0] -= 0.005
    assert compare(a, b)["relationship"] == "Unconfirmed"


def test_maintenance_cli_reopens_recipe_drift_and_rejects_stale_save(tmp_path):
    paths = fixture(tmp_path)
    for path in paths:
        record = path.with_name("asset.record.json")
        data = json.loads(record.read_text())
        asset = data["assets"][0]
        asset["defaultRevision"] = "v1"
        asset["revisions"][0]["status"] = "maintained"
        record.write_text(json.dumps(data))
    lib = Library(tmp_path)
    a, b = sorted(entries(tmp_path, inspect_library(tmp_path), screen=False))
    path = tmp_path / SOURCES
    path.parent.mkdir(parents=True)
    recipe = tmp_path / "recipe.py"
    recipe.write_text("original")
    group = dict(
        exports=[a, b],
        source="fixture",
        inputs=["recipe.py"],
        relationship="Duplicate file",
        verification="Rebuild",
    )
    path.write_text(json.dumps([group]))
    command = ["--repo", str(tmp_path), "similar", "--maintenance", "--verify"]
    invoke = CliRunner()
    initial = invoke.invoke(app, command)
    assert initial.exit_code == 1, initial.output
    row = json.loads(initial.stdout)["pairs"][0]
    assert row["fileRelation"] == "Duplicate file" and row["problems"] == ["Open"]
    plan = json.loads(lib.snapshot())["plan"]
    assert plan["registered"] == 1 and plan["issues"][0]["problems"] == ["Open"]
    assert plan["sources"][0]["title"] == "fixture"
    for action in ("audit", "library"):
        projected = invoke.invoke(app, ["--repo", str(tmp_path), action])
        assert projected.exit_code == 0, projected.output
        assert json.loads(projected.stdout)["plan"] == plan
    msg = dict(left=a, right=b, token=row["token"], choice="Derivative", note="Keep both")
    with pytest.raises(ValueError, match="Identify"):
        lib.decide(json.dumps(msg).encode())
    msg["preferred"] = a
    lib.decide(json.dumps(msg).encode())
    # A successful save invalidates the warm dashboard, without a manual refresh.
    fresh = json.loads(lib.snapshot())["plan"]
    assert not fresh["issues"]
    assert fresh["sources"][0]["pairs"][0]["choice"] == "Derivative"
    result = invoke.invoke(app, command)
    assert result.exit_code == 0, result.output
    current = json.loads(result.stdout)["pairs"][0]
    assert current["state"] == "Derivative" and not current["problems"]
    before = (tmp_path / LEDGER).read_bytes()
    recipe.write_text("changed")
    with pytest.raises(ValueError, match="Stale"):
        lib.decide(json.dumps({**msg, "token": current["token"]}).encode())
    assert (tmp_path / LEDGER).read_bytes() == before
    changed = invoke.invoke(app, command)
    assert changed.exit_code == 1 and json.loads(changed.stdout)["pairs"][0]["state"] == "Reopened"
    assert json.loads(lib.snapshot(True))["plan"]["issues"][0]["problems"] == ["Reopened"]
    recipe.unlink()
    missing = json.loads(invoke.invoke(app, command).stdout)["pairs"][0]
    assert "Missing maintenance input" in missing["problems"]
    assert (
        "Missing maintenance input"
        in json.loads(lib.snapshot(True))["plan"]["issues"][0]["problems"]
    )
    with pytest.raises(ValueError, match="Missing maintenance"):
        lib.decide(json.dumps({**msg, "token": missing["token"]}).encode())
    absent = dict(group, exports=[k.replace("fixture:", "former:") for k in (a, b)])
    path.write_text(json.dumps([group, absent]))
    now = json.loads(lib.snapshot(True))["plan"]
    assert now["registered"] == 2
    assert any(p["problems"] == ["Missing export"] for p in now["issues"])
    path.write_text(json.dumps([group, group]))
    with pytest.raises(ValueError, match="Repeated maintenance pair"):
        contracts(tmp_path)


def test_source_only_checks_both_owner_records_and_blocks_substitution(tmp_path):
    paths = fixture(tmp_path)
    pin = "8" * 64
    records = []
    for i, path in enumerate(paths):
        record = path.with_name("asset.record.json")
        data = json.loads(record.read_text())
        asset = data["assets"][0]
        asset["defaultRevision"] = "v1"
        revision = asset["revisions"][0]
        revision["status"] = "maintained"
        if i:
            changed = bytearray(path.read_bytes())
            np.frombuffer(changed, dtype="<f4", count=9, offset=8)[3] = 2
            path.write_bytes(changed)
            revision["exports"][0]["sha256"] = hashlib.sha256(changed).hexdigest()
        record.write_text(json.dumps(data))
        source_path = f"owner-{i}.json"
        (tmp_path / source_path).write_text(json.dumps({"member": {"sha256": pin}}))
        records.append({"path": source_path, "field": "member.sha256"})
    a, b = sorted(entries(tmp_path, inspect_library(tmp_path), screen=False))
    path = tmp_path / SOURCES
    path.parent.mkdir(parents=True)
    group: dict[str, object] = dict(
        exports=[a, b],
        source="Two case fits",
        inputs=[r["path"] for r in records],
        relationship="Shared source",
        verification="Check both fitted cases",
    )
    path.write_text(json.dumps([group]))
    with pytest.raises(ValueError, match="source proof"):
        contracts(tmp_path)
    group["sourceProof"] = {"sha256": pin, "records": records}
    path.write_text(json.dumps([group]))
    runner = CliRunner()
    command = ["--repo", str(tmp_path), "similar", "--maintenance", "--verify"]
    initial = runner.invoke(app, command)
    assert initial.exit_code == 1
    row = json.loads(initial.stdout)["pairs"][0]
    assert row["check"]["relationship"] == "Unconfirmed"
    lib = Library(tmp_path)
    message = dict(left=a, right=b, token=row["token"], note="Preserve the two case fits")
    for choice in ("Presentation", "Derivative", "Consolidate", "Retire"):
        with pytest.raises(ValueError, match="cannot authorize"):
            lib.decide(json.dumps(dict(**message, choice=choice, preferred=a)).encode())
    assert not (tmp_path / LEDGER).exists()
    lib.decide(json.dumps(dict(**message, choice="Variant")).encode())
    result = runner.invoke(app, command)
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["sourceOnly"] == 1
    previous = (tmp_path / LEDGER).read_bytes()
    for value in ('{"member":{"sha256":"wrong"}}', '{"member":{}}', "not JSON"):
        (tmp_path / records[1]["path"]).write_text(value)
        changed = runner.invoke(app, command)
        assert changed.exit_code == 1
        reopened = json.loads(changed.stdout)["pairs"][0]
        assert reopened["state"] == "Reopened" and "disagree" in reopened["sourceProblem"]
        message["token"] = reopened["token"]
        with pytest.raises(ValueError, match="disagree"):
            lib.decide(json.dumps(dict(**message, choice="Variant")).encode())
    assert (tmp_path / LEDGER).read_bytes() == previous
    group["sourceProof"] = {"sha256": pin}
    path.write_text(json.dumps([group]))
    unlisted = runner.invoke(app, command)
    assert unlisted.exit_code == 1
    assert "no longer declare" in json.loads(unlisted.stdout)["pairs"][0]["sourceProblem"]


def test_maintenance_ledger_and_measured_components(monkeypatch):
    monkeypatch.chdir(ROOT)
    index = entries(Path("."), inspect_library(ROOT), screen=False)
    plan = queue(ROOT, index, maintenance=True)
    assert not plan["unresolved"], [
        (p["left"], p["right"], p["problems"]) for p in plan["pairs"] if p["problems"]
    ]
    counts = Counter(p["maintenance"]["relationship"] for p in plan["pairs"])
    assert counts == {
        "Equivalent geometry": 2,
        "Geometric subset": 12,
        "Partial overlap": 19,
        "Near-duplicate geometry": 4,
        "Shared source": 107,
    }
    assert plan["sourceOnly"] == 107
    assert len(plan["pairs"]) == 144
    fits = [p for p in plan["pairs"] if p["maintenance"].get("sourceProof", {}).get("fitted")]
    assert len(fits) == 84
    donors = {p["maintenance"]["sourceProof"]["donor"] for p in fits}
    assert len(donors) == 19
    assert len({p[k] for p in fits for k in ("left", "right")} - donors) == 51
    assert (
        sum(p["maintenance"]["sourceProof"]["donor"] in {p["left"], p["right"]} for p in fits) == 40
    )
    if not all(
        index[k].row["storage"] == "verified"
        for p in plan["pairs"]
        for k in (p["left"], p["right"])
    ):
        pytest.skip("Hydrate the maintained subset to repeat geometry checks")
    checked = queue(ROOT, index, maintenance=True, verify=True)
    assert checked["unresolved"] == 0
    rows = checked["pairs"]
    assert sorted(p["check"]["faces"] for p in rows if p["maintenance"].get("exactFaces")) == [
        3408,
        3408,
        5448,
    ]
    assert sorted(p["check"]["boundary"] for p in rows if p["check"].get("boundary")) == [
        [0, 3840],
        [4324, 4325],
    ]
    (motion,) = [p for p in rows if p["maintenance"].get("sourceProof", {}).get("motion")]
    assert motion["check"]["relationship"] == "Unavailable" and not motion["problems"]
    teeth = next(p for p in rows if "teeth-gums@" in p["right"])["check"]
    assert teeth["shared"] == 26
    assert [d["kind"] for d in teeth["differences"]] == ["Reversed winding", "Different topology"]
    assert teeth["differences"][0]["reversedFaces"] == 4
    ulnae = [d for p in rows for d in p["check"]["differences"] if d["a"].startswith("Ulna.r")]
    assert len(ulnae) == 2 and all(
        d["changedFaces"] == 4 and d["matchedFaces"] == 900 for d in ulnae
    )
    assert sum(p["fileRelation"] == "Shared file" for p in rows) == 1
    regional = {
        p["maintenance"]["projection"]["name"]: p
        for p in rows
        if p["maintenance"].get("projection", {}).get("space") == "native-world"
    }
    for name, (count, faces) in {
        "jaw-muscles": (6, 12544),
        "cuff-muscles": (4, 9072),
        "calf-muscles": (4, 22519),
    }.items():
        item = regional[name]
        assert item["check"]["shared"] == count and item["check"]["faces"] == faces
        assert item["state"] == "Share components"
    eye = regional["eye-muscles"]
    falx = next(
        p
        for p in rows
        if p["left"].endswith(":limited-falx") and p["right"].endswith(":normal-falx")
    )
    assert len(eye["maintenance"]["projection"]["parts"]) == 14
    assert eye["state"] == "Share components" and falx["state"] == "Variant"
    for case in (eye, falx):
        assert case["maintenance"]["relationship"] == "Shared source"
        assert case["check"]["relationship"] == "Unconfirmed"
        assert not case["check"]["shared"] and case["check"]["nearError"] is None
    left, right = (surface(ROOT, index[falx[k]].row) for k in ("left", "right"))
    fit = compare(left, right)
    a, b = left["Surface"], right["Surface"]
    separation = np.linalg.norm(a - (b * fit["scale"] + fit["offset"]), axis=2).max()
    assert separation / fit["span"] == pytest.approx(0.002136715)
    assert np.linalg.norm(a - b, axis=2).max() * 1.5 == pytest.approx(0.14781236)
    # Re-discovery must be independent of decisions and maintenance membership.
    subset = {k for p in rows for k in (p["left"], p["right"])}
    library = {
        "items": [
            {**a, "exports": [e for e in a["exports"] if e["key"] in subset]}
            for a in inspect_library(ROOT)["items"]
        ]
    }
    measured = entries(ROOT, library, screen=True)
    for p in rows:
        proof = p["maintenance"].get("sourceProof", {})
        # Explicit source contracts can cover weak leads without changing
        # geometry thresholds or turning a recipe into a shape signal.
        if proof and "records" not in proof and not p["maintenance"].get("projection"):
            assert not p["sourceProblem"] and proof["sha256"]
            continue
        observed = signals(measured[p["left"]], measured[p["right"]])
        assert set(observed) & {"components", "close", "bytes", "shape"}, p["left"]


def test_native_projection_preserves_both_eye_scenes_and_rejects_frame_drift():
    owner = next(
        g for g in source_groups(ROOT) if g.projection and g.projection.name == "eye-muscles"
    )
    index = entries(ROOT, inspect_library(ROOT), screen=False)
    rows = [index[k].row for k in owner.exports]
    if any(e["storage"] != "verified" for e in rows):
        pytest.skip("Hydrate the eye and muscle exports for the native projection check")
    eye, atlas = (
        read_verified(ROOT, e.get("checkoutPath", e["path"]), e["sha256"], e["bytes"]) for e in rows
    )
    spec = owner.projection
    assert spec
    # The compact atlas preserves the original position streams. Exercise both
    # scenes in CI even when the authoring master is held in external recovery.
    tool = runpy.run_path(str(ROOT / "tools/rebuild_shared_parts.py"))
    layout, project = tool["Layout"], tool["project"]
    tool["check"](spec, atlas, {"eye.glb": eye})
    native = layout(atlas, spec)
    doc, data = decode(eye)
    right, left = doc["scenes"]
    assert doc["scene"] == 0 and len(right["nodes"]) == len(left["nodes"]) == 10
    assert set(right["nodes"]).isdisjoint(left["nodes"])
    part = next(name for name in spec.parts if name.endswith(".l"))
    item = next(doc["nodes"][i] for i in left["nodes"] if doc["nodes"][i]["name"] == part)
    assert np.linalg.det(layout(eye, spec).frames[part][:3, :3]) < 0
    item["matrix"][12] += 0.0001
    with pytest.raises(ValueError, match="Native placement changed"):
        project(native, native, encode(doc, data), spec)
    left["nodes"].append(right["nodes"][0])
    with pytest.raises(ValueError, match="Repeated node"):
        layout(encode(doc, data), spec)


def test_dentition_retains_native_placement_and_the_failed_contact_control():
    """A passing replay must preserve the evidence limiting this set to an overview."""
    group = next(
        g for g in source_groups(ROOT) if g.projection and g.projection.name == "dentition"
    )
    docs = {
        Path(k).stem: json.loads((ROOT / k).read_bytes())
        for k in group.inputs
        if k.startswith("reviews/teeth_gums/")
    }
    index = entries(ROOT, inspect_library(ROOT), screen=False)
    skeleton, study = (index[key].row for key in group.exports)
    report, frame = docs["contacts"], docs["identity-frame-check"]
    assert report["source_sha256"] == frame["source_glb_sha256"] == study["sha256"]
    contact_path = next(ROOT / k for k in group.inputs if k.endswith("/contacts.json"))
    for proof in (docs["intersection-witnesses"], docs["gap-corroboration"]):
        assert proof["source_sha256"] == study["sha256"]
        assert (
            proof["contacts_json_sha256"] == hashlib.sha256(contact_path.read_bytes()).hexdigest()
        )
    gaps = {tuple(p["pair"]): p["minimum_mm"] for p in docs["gap-corroboration"]["pairs"]}
    crossings = docs["intersection-witnesses"]["witnesses"]
    assert len(gaps) == 4 and min(gaps.values()) > 0
    assert len(crossings) == 22
    distances = {tuple(w["pair"]): 0 for w in crossings} | gaps
    assert len(distances) == 26
    assert distances == {
        tuple(p["pair"]): p["minimum_triangle_surface_distance_mm"]
        for p in report["adjacent_pairs"]
    }
    if any(row["storage"] != "verified" for row in (skeleton, study)):
        pytest.skip("Hydrate the dental and skeletal exports to repeat the native geometry checks")

    teeth = {}
    for row in (skeleton, study):
        parts = surface(ROOT, row)
        ids = identifiers(parts)
        for mesh in report["meshes"]:
            fdi = mesh["fdi"]
            triangles = parts[ids[mesh["source_object"]]]
            bounds = np.array([triangles.min((0, 1)), triangles.max((0, 1))])
            np.testing.assert_allclose(bounds * 1000, mesh["bounds_mm"], atol=1e-9, rtol=0)
            a, b, c = triangles.transpose(1, 0, 2)
            weights = np.linalg.norm(np.cross(b - a, c - a), axis=1)
            center = np.average(triangles.mean(1), weights=weights, axis=0)
            # The skeleton's right upper second molar has a distinct triangulation.
            tolerance = 2e-9 if row is skeleton and fdi == "17" else 1e-12
            assert np.linalg.norm(center - frame["centroids_source_m"][fdi]) < tolerance
            teeth[fdi] = triangles * 1000
    assert len(teeth) == 28
    # Replay each strict crossing in the dental layout, using its own ordered faces.
    for w in crossings:
        edge, face = (teeth[k][i] for k, i in zip(w["pair"], w["triangle_indices"], strict=True))
        if w["direction"] == "second_to_first":
            edge, face = face, edge
        i = w["edge_index"]
        start, end = edge[i], edge[(i + 1) % 3]
        normal = np.cross(face[1] - face[0], face[2] - face[0])
        assert ((start - face[0]) @ normal) * ((end - face[0]) @ normal) < 0
        assert 0 < w["segment_fraction"] < 1 and min(w["triangle_barycentric"]) > 0
        assert sum(w["triangle_barycentric"]) == pytest.approx(1)
        hit = start + w["segment_fraction"] * (end - start)
        np.testing.assert_allclose(hit, w["triangle_barycentric"] @ face, atol=1e-9, rtol=0)
        np.testing.assert_allclose(hit, w["point_glb_xyz_mm"], atol=1e-9, rtol=0)


def test_parotid_alias_and_component_winding_are_strict():
    parts = NamedSurfaces()
    parts["left"] = SQUARE
    parts.identify("left", {"source_file_id": "Parotid_gland.l"})
    assert identifiers(parts) == {"Parotid gland.l": "left"}
    parts["collision"] = SQUARE.copy()
    parts.identify("collision", {"source_object_name": "Parotid gland.l"})
    assert not identifiers(parts)
    parts["not an alias"] = SQUARE + 1
    parts.identify("not an alias", {"source_file_id": "Any_gland.l"})
    assert identifiers(parts) == {"Any_gland.l": "not an alias"}
    points = np.vstack([POINTS, POINTS + 3])
    faces = np.array([[0, 1, 2], [4, 5, 6], [0, 2, 3]])
    surfaces = packed_parts(points, faces, {"outer": 2, "inner": 1})
    assert surfaces.face_indices == {"outer": [0, 2], "inner": [1]}
    assert boundary_counts(surfaces["outer"], SQUARE[:, ::-1]) == [0, 2]
    with pytest.raises(ValueError, match="Ambiguous"):
        packed_parts(points, faces[:2], {"outer": 1, "inner": 1})
    faces[1, 0] = 0
    with pytest.raises(ValueError, match="connectivity"):
        packed_parts(points, faces, {"outer": 2, "inner": 1})


def test_only_explicit_fits_in_a_group_are_covered(tmp_path):
    path = tmp_path / SOURCES
    path.parent.mkdir(parents=True)
    (tmp_path / "recipe").write_text("fixed")
    group = dict(
        exports=["a", "b", "c"],
        pairs=[["a", "b"], ["a", "c"]],
        relationship="Shared source",
        source="One donor",
        verification="Check",
        inputs=["recipe"],
        sourceProof=dict(sha256="9" * 64, donor="a", fitted=True),
    )
    path.write_text(json.dumps([group]))
    plan = contracts(tmp_path)
    assert set(plan["a"]) == {"b", "c"} and "b" not in plan["c"]
    group["pairs"] = [["a", "b"], ["a", "c"], ["b", "a"]]
    path.write_text(json.dumps([group]))
    with pytest.raises(ValueError, match="Repeated maintenance pair"):
        contracts(tmp_path)
    group["pairs"] = [["a", "c"], ["a", "unlisted"]]
    path.write_text(json.dumps([group]))
    with pytest.raises(ValueError, match="Invalid pair endpoints"):
        contracts(tmp_path)


def test_verified_source_cannot_be_replaced_by_matching_container(tmp_path):
    fixture(tmp_path)
    library = inspect_library(tmp_path)
    a, b = sorted(entries(tmp_path, library, screen=False))
    path = tmp_path / SOURCES
    path.parent.mkdir(parents=True)
    pin = library["items"][0]["exports"][0]["sha256"]
    (tmp_path / "recipe").write_text("fixed")
    # Two exports with the same bytes are insufficient evidence of a recipe link.
    group = dict(
        exports=[a, b],
        relationship="Shared source",
        source="Donor",
        verification="Check",
        inputs=["recipe"],
        sourceProof=dict(sha256=pin, donor=a),
    )
    path.write_text(json.dumps([group]))
    command = ["--repo", str(tmp_path), "similar", "--maintenance"]
    result = CliRunner().invoke(app, command)
    assert (
        result.exit_code == 1
        and "Missing exact donor" in json.loads(result.stdout)["pairs"][0]["sourceProblem"]
    )
    group["sourceProof"] = dict(sha256="1" * 64, donor=a)
    path.write_text(json.dumps([group]))
    changed = CliRunner().invoke(app, command)
    assert changed.exit_code == 1 and "Donor identity changed" in changed.stdout
