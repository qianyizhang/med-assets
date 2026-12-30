"""Selected study dependencies stay reproducible without private installations."""

import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from assetkit import AssetKitError, AssetRegistry
from assetkit.guides import BINDINGS, LEARNER, SELECTION, guide_consumers, match, read_guides
from assetkit.readers import read_consumers
from assetkit.registry import ExportRef

ROOT = Path(__file__).resolve().parents[3]


def test_offline_selected_inputs_and_replay_cost(tmp_path):
    registry = AssetRegistry.discover(ROOT)
    for file in [BINDINGS, LEARNER, SELECTION]:
        (tmp_path / file).parent.mkdir(parents=True)
        shutil.copyfile(ROOT / file, tmp_path / file)
    doc = read_guides(tmp_path)
    assert doc is not None
    assert len(doc.regions) == 9
    assert sum(len(g.targets) for g in doc.regions.values()) == 116
    readers = list(guide_consumers(tmp_path, registry))
    assert len(readers) == 10 and all(not c.runtime_pins for c in readers)
    pins = [p for c in readers for p in c.pins]
    assert all(p.sha256 for p in pins)
    assert len({p.asset_id for p in pins if p.stage == "regional-source"}) == 46
    assert len({p.asset_id for p in pins if p.stage != "upstream"}) == 49
    # The fitted vein no longer has the exact bytes of the capped donor.
    jugular = [
        member
        for group in doc.regions["carotid-neck"].scopes
        for member in group.members
        if member.part == "right-jugular"
    ]
    assert jugular and all(member.ref is None for member in jugular)
    assert Counter(p.revision_id for p in readers[0].pins) == {"cardiac-parts-r02": 4}
    assert {p.asset_id for p in pins if p.stage == "upstream"} >= {
        "anatomy:authored:volumetric-breast-poc",
        "anatomy:authored:breast-axillary-tail-trial",
    }
    assert {
        p.revision_id
        for p in pins
        if p.stage == "display"
        and p.export_id == "ventricular-septum"
        and p.asset_id.endswith(":pregnancy-mid")
    } == {"cardiac-parts-r02"}
    assert any(p.stage == "acquisition" and p.asset_id == "anatomy:s1233:gallbladder" for p in pins)
    assert any(
        m.ref is None for r in doc.regions.values() for group in r.scopes for m in group.members
    )
    (tmp_path / BINDINGS).unlink()
    with pytest.raises(AssetKitError, match="Invalid Guides bindings"):
        list(guide_consumers(tmp_path, registry))


@pytest.mark.parametrize("kind", ["study", "learner", "filling", "identity", "scope"])
def test_fail_closed_on_changed_guides_record(kind, tmp_path):
    for file in [BINDINGS, LEARNER, SELECTION]:
        (tmp_path / file).parent.mkdir(parents=True)
        shutil.copyfile(ROOT / file, tmp_path / file)
    data = json.loads((tmp_path / BINDINGS).read_bytes())
    if kind == "identity":
        data["valves"][0]["sha256"] = "0" * 64
    elif kind == "scope":
        data["regions"]["abdomen-s1233"]["scopes"][0]["presets"].append("unknown")
    else:
        data[kind] = "0" * 64
    (tmp_path / BINDINGS).write_text(json.dumps(data))
    with pytest.raises(AssetKitError, match="bindings|filling|preset"):
        list(guide_consumers(tmp_path, AssetRegistry.discover(ROOT)))


def test_ambiguity_is_not_a_vote_for_the_latest():
    refs = [
        ExportRef(asset="anatomy:sample:body", revision=r, export="torso") for r in ["r01", "r02"]
    ]
    with pytest.raises(AssetKitError, match="Ambiguous"):
        match(refs, "pregnancy-first", "torso")


def test_rebuild_installed_selection():
    source = ROOT / ".local/ultrasound/v1"
    if not source.exists():
        pytest.skip("Private regional study is optional for offline checks")
    subprocess.run([sys.executable, "-m", "sites.workbench.guide_bindings"], cwd=ROOT, check=True)


def test_worked_visit_rejects_mismatched_digest(tmp_path):
    path = Path("lessons/ultrasound-anatomy/visits/pregnancy-early-normal/visit.json")
    copy = tmp_path / path
    copy.parent.mkdir(parents=True)
    visit = json.loads((ROOT / path).read_bytes())

    def change(x):
        if isinstance(x, dict):
            if "ref" in x and "sha256" in x:
                x["sha256"] = "1" * 64
                return True
            return any(change(v) for v in x.values())
        if isinstance(x, list):
            return any(change(v) for v in x)
        return False

    assert change(visit)
    copy.write_text(json.dumps(visit))
    with pytest.raises(AssetKitError, match="Conflicting byte pin"):
        read_consumers(tmp_path, registry=AssetRegistry.discover(ROOT))
