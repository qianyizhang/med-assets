"""Regression coverage for scoped economy projections and packed load checks."""

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from typer.testing import CliRunner

from assetkit import AssetKitError, BudgetPolicy, Workspace, sweep_loads
from assetkit.cli import app
from assetkit.sweep_loads import CAMPAIGN_LOCK, RECORD, PackedSweep, SweepLoadBudgets, _fingerprint
from assetkit.ultrasound import TORSO_SLOT

TRACK = "experiments/ultrasound-sweep/pregnancy-tracks.json"
SWEEP = "pregnancy-fetus"
CID = f"ultrasound:sweep:pregnancy-tracks:{SWEEP}"
OTHER = f"{CID}-alternate"
ROLES = (TORSO_SLOT, *(f"organ_{number}" for number in range(13)))
DIGEST = "a" * 64


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def budget(roles: tuple[str, ...]) -> dict:
    return {
        "version": 1,
        "baselineManifestSha256": DIGEST,
        "runtimeSha256": DIGEST,
        "declarationSha256": DIGEST,
        "baselineGeometry": [],
        "routes": {CID: dict.fromkeys(roles, 20)},
    }


def write_economy_fixture(repo: Path, roles: tuple[str, ...], *, grow: int = 0):
    case = "authored-pregnancy-12-weeks"
    exports = []
    for role in roles:
        payload = role.encode().ljust(20 + (grow if role == ROLES[-1] else 0), b" ")
        mesh = repo / "models" / (role + ".mesh")
        mesh.parent.mkdir(parents=True, exist_ok=True)
        mesh.write_bytes(payload)
        export = {
            "id": role,
            "localPath": mesh.name,
            "bytes": len(payload),
            "sha256": sha256(payload).hexdigest(),
            "triangles": 150_001 if role == ROLES[-1] else 2,
        }
        if role == TORSO_SLOT:
            export["partIds"] = [role]
            export["frame"] = {
                "convention": "authored-sweep",
                "units": "scene-unit",
                "axes": ["right-handed", "+X right", "+Y anterior", "+Z superior"],
                "case": case,
                "millimetresPerUnit": 1.5,
                "evidence": "fixture.json",
            }
        exports.append(export)
    write_json(
        repo / "models/asset.record.json",
        {
            "schemaVersion": 2,
            "assets": [
                {
                    "assetId": "fixture",
                    "parts": [{"partId": TORSO_SLOT}],
                    "revisions": [{"revisionId": "r01", "exports": exports}],
                }
            ],
        },
    )
    sweep = {
        "id": SWEEP,
        "case": case,
        "exterior": "authored-lower-abdomen",
        "voxelMm": 1.5,
        "parts": roles[1:],
        "sceneAssets": {
            role: {"asset": "fixture", "revision": "r01", "export": role, "registration": "native"}
            for role in roles
        },
    }
    write_json(repo / TRACK, {"sweeps": [sweep, {**sweep, "id": f"{SWEEP}-alternate"}]})


def authorize(repo: Path, data: object, monkeypatch: pytest.MonkeyPatch) -> None:
    path = repo / RECORD
    write_json(path, data)
    monkeypatch.setattr(sweep_loads, "RECORD_SHA256", sha256(path.read_bytes()).hexdigest())


def test_economy_scoped_cap_and_explicit_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_economy_fixture(tmp_path, ROLES)
    command = ["--repo", str(tmp_path), "--native-only", "economy"]
    run = CliRunner().invoke
    original = run(app, command)
    assert original.exit_code == 0, original.output
    authorize(tmp_path, budget(ROLES), monkeypatch)
    scoped = run(app, command)
    assert scoped.exit_code == 0, scoped.output
    baseline, candidate = map(lambda result: json.loads(result.output), (original, scoped))
    assert baseline["policy"] == candidate["policy"]
    baseline_rows = {row["consumerId"]: row for row in baseline["consumerMetrics"]}
    candidate_rows = {row["consumerId"]: row for row in candidate["consumerMetrics"]}
    assert baseline_rows[OTHER] == candidate_rows[OTHER]
    assert candidate_rows[CID]["loads"] == candidate_rows[CID]["sweepLoadProjection"]["hardLoads"]
    assert candidate_rows[CID]["budgetFlags"] == ["loads-over-soft-cap"]
    assert candidate_rows[CID]["sweepLoadProjection"]["projectedMeshBytes"] == 280
    assert [r for r in candidate["recommendations"] if r["target"] != CID] == [
        r for r in baseline["recommendations"] if r["target"] != CID
    ]
    assert Workspace.load(tmp_path).economy(BudgetPolicy()).to_dict() == baseline


@pytest.mark.parametrize(
    ("change", "exit_code", "expected"),
    [
        ("cap-plus-one", 0, "Consumer loads 15 exports (hard cap 12)"),
        ("role", 2, "Wave 5A planned anatomy roles changed"),
        ("bytes", 2, "(281 > 280)"),
        ("unknown", 2, "Unknown Wave 5A load budget consumer"),
        ("owner", 2, "Wrong Wave 5A load budget consumer kind or owner"),
        ("wildcard", 2, "String should match pattern"),
    ],
)
def test_economy_rejects_expanded_or_unbound_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str, exit_code: int, expected: str
) -> None:
    roles = {
        "cap-plus-one": (*ROLES, "extra"),
        "role": (*ROLES[:-1], "replacement"),
    }.get(change, ROLES)
    write_economy_fixture(tmp_path, roles, grow=1 if change == "bytes" else 0)
    record = budget(ROLES)
    if change in ("unknown", "wildcard"):
        record["routes"][f"{CID}-{'absent' if change == 'unknown' else '*'}"] = record[
            "routes"
        ].pop(CID)
    if change == "owner":
        write_json(
            tmp_path / "consumer.json", {"consumers": [{"id": CID, "kind": "ultrasound-sweep"}]}
        )
    authorize(tmp_path, record, monkeypatch)
    result = CliRunner().invoke(app, ["--repo", str(tmp_path), "--native-only", "economy"])
    assert result.exit_code == exit_code, result.output
    assert expected in result.output


def test_campaign_economy_requires_the_exact_approved_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_economy_fixture(tmp_path, ROLES)
    write_json(tmp_path / CAMPAIGN_LOCK, {})
    expected = budget(ROLES)
    authorize(tmp_path, expected, monkeypatch)
    cli = CliRunner()
    args = ["--repo", str(tmp_path), "--native-only", "economy"]
    assert cli.invoke(app, args).exit_code == 0
    wrong = deepcopy(expected)
    wrong["routes"][CID][TORSO_SLOT] += 500
    write_json(tmp_path / RECORD, wrong)
    result = cli.invoke(app, args)
    assert result.exit_code == 2
    assert "differs from its approved SHA-256" in result.output
    (tmp_path / RECORD).unlink()
    result = cli.invoke(app, args)
    assert result.exit_code == 2
    assert "Missing artifact file" in result.output


@pytest.mark.parametrize("successor", [0, 1, 2])
def test_release_rechecks_roles_paths_bytes_and_loading_input(successor, monkeypatch) -> None:
    meshes = {role: sha256(role.encode()).hexdigest() for role in ROLES}
    paths = {role: f"geometry/{digest}.mesh" for role, digest in meshes.items()}
    asset_root = f"sweeps/{SWEEP}/"
    tour: PackedSweep = {
        "id": SWEEP,
        "assetRoot": asset_root,
        "parts": [{"id": role} for role in ROLES[1:]],
        "meshPaths": paths,
        "meshSha256": meshes,
        "sceneAssets": {},
    }
    runtime: dict[str, dict[str, object]] = {
        path: {"sha256": DIGEST}
        for path in ("index.html", "", "study-picker.js", f"{asset_root}sweep.js")
    }
    runtime["abdomen-tours.js"] = {"name": "abdomen-tours.js"}
    record = budget(ROLES)
    record["runtimeSha256"] = _fingerprint(runtime)
    record["declarationSha256"] = _fingerprint(
        [{"id": SWEEP, "assetRoot": asset_root, "parts": tour["parts"]}]
    )
    record["baselineGeometry"] = list(meshes.values())
    budgets = SweepLoadBudgets.model_validate(record)
    routes = runtime | {
        path: {
            "sha256": meshes[role],
            "bytes": 20,
            "immutable": True,
            "name": f"{meshes[role]}.mesh",
            "mediaType": "application/octet-stream",
        }
        for role, path in paths.items()
    }
    if successor:
        # Only the exact runtime may change. All the geometry checks below still apply.
        first = {"anatomy-pose.js": {"sha256": DIGEST}}
        second = first | {"pose-exports.json": {"sha256": DIGEST}}
        monkeypatch.setitem(
            sweep_loads.POSE_RUNTIME_SUCCESSORS,
            budgets.runtime_sha256,
            (_fingerprint(runtime | first), _fingerprint(runtime | second)),
        )
        for route, claim in (first if successor == 1 else second).items():
            routes[route] = dict(claim)
    budgets.verify_release([tour], routes)
    if successor == 2:
        changed_pose = routes | {"pose-exports.json": {"sha256": "f" * 64}}
        with pytest.raises(AssetKitError, match="Unreviewed Wave 5A standalone runtime"):
            budgets.verify_release([tour], changed_pose)
    for change, message in (
        ("roles", "Unreviewed Wave 5A standalone declaration"),
        ("path", "Invalid packed Wave 5A anatomy mesh"),
        ("count", "Unreviewed Wave 5A standalone declaration"),
        ("bytes", "anatomy mesh bytes grew"),
        ("picker", "Unreviewed Wave 5A standalone runtime"),
        ("pose-alias", "Unreviewed Wave 5A standalone declaration"),
        ("entrypoint", "entrypoint differs from the verified index"),
        ("unbound-mesh", "Unbound new Wave 5A geometry routes"),
    ):
        tested_tour, tested_routes = deepcopy((tour, routes))
        if change == "roles":
            tested_tour["parts"][-1]["id"] = "replacement"
        if change == "path":
            tested_tour["meshPaths"][TORSO_SLOT] = "outside.mesh"
        if change == "count":
            tested_tour["parts"].pop()
        if change == "bytes":
            tested_routes[paths[TORSO_SLOT]]["bytes"] = 21
        if change == "picker":
            tested_routes["study-picker.js"]["sha256"] = "f" * 64
        if change == "pose-alias":
            tested_tour["assetRoot"] = "worked/"
        if change == "entrypoint":
            tested_routes[""] = {"sha256": "f" * 64}
        if change == "unbound-mesh":
            tested_routes[f"geometry/{DIGEST}.mesh"] = {
                **routes[paths[TORSO_SLOT]],
                "sha256": DIGEST,
                "name": f"{DIGEST}.mesh",
            }
        with pytest.raises(AssetKitError, match=message):
            budgets.verify_release([tested_tour], tested_routes)
