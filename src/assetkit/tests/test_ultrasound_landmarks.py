"""Resolve the shipped carotid visit against the real registry without a private catalog."""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from assetkit.registry import AssetRegistry
from assetkit.ultrasound.anatomy import anatomy
from assetkit.ultrasound.compact import load_visit
from med_assets.ultrasound.protocol_specs import LESSON, ProtocolSpecs

ROOT = Path(__file__).resolve().parents[3]
VIEW = "carotid-normal--right-cca-gray"
ROUTE = "carotid-normal/right-cca-gray"
VISIT = LESSON / "visits/carotid-normal/visit.json"


@pytest.fixture(scope="module")
def registry() -> AssetRegistry:
    return AssetRegistry.load(ROOT)


@pytest.fixture
def catalog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, registry: AssetRegistry) -> Mock:
    visit, _ = load_visit(ROOT / VISIT)
    config = visit["record"]["workedSlicer"]
    chapter = next(c for c in config["chapters"] if c["id"] == "right-cca-gray")
    # Make the opposite side available to distinguish a mismatch from a missing part.
    chapter["parts"].append("left-cca")
    config["chapters"] = [chapter]
    path = tmp_path / VISIT
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(visit))
    monkeypatch.setattr(AssetRegistry, "load", lambda repo: registry)
    specs = Mock(spec=ProtocolSpecs)
    specs.resolve.return_value = VIEW
    specs.legacy = {}
    specs.authored = specs.views = {
        VIEW: dict(
            status="active",
            archetype="direct-skin-bmode",
            rubric={"archetype": "grayscale-bmode"},
            representative=ROUTE,
            governs=[ROUTE],
            landmarks=["artery"],
        )
    }
    specs.landmark_sources.return_value = {"artery": dict(kind="part", parts=["right-cca"])}
    return specs


def test_placement_selects_pinned_export_and_reverse_use(tmp_path: Path, catalog: Mock) -> None:
    graph = anatomy(tmp_path, catalog)
    (requirement,) = graph["requirements"]
    (placement,) = requirement["placements"]
    key = graph["placements"][placement]["export"]
    export = graph["exports"][key]
    assert (export["side"], export["concept"]) == ("right", "common-carotid")
    assert graph["uses"][key] == [VIEW]
    assert not requirement["missing"] and not requirement["incompatible"]
    preset = dict(
        regionId="neck", registration={"regionalSourceParts": {"artery": export["sha256"]}}
    )
    registered = anatomy(tmp_path, catalog, {VIEW: preset})
    assert any(r["role"] == "regional source" and r["export"] == key for r in registered["derived"])


def test_missing_and_wrong_side_are_distinct(tmp_path: Path, catalog: Mock) -> None:
    catalog.landmark_sources.return_value["artery"]["parts"] = ["left-cca", "absent"]
    (row,) = anatomy(tmp_path, catalog)["requirements"]
    assert row["missing"] == ["absent"]
    assert row["incompatible"] == ["left-cca"]


def test_reject_duplicate_chapters_and_incomplete_landmarks(tmp_path: Path, catalog: Mock) -> None:
    catalog.authored[VIEW]["governs"].append(ROUTE)
    with pytest.raises(ValueError, match="Chapter inventory"):
        anatomy(tmp_path, catalog)
    catalog.authored[VIEW]["governs"].pop()
    catalog.landmark_sources.return_value = {}
    with pytest.raises(ValueError, match="Incomplete landmarks"):
        anatomy(tmp_path, catalog)
