"""Cross-surface totals must describe the same exports that inspection opens."""

from collections import Counter
from pathlib import Path

import pytest

from assetkit.library import inspect_library, maintenance
from assetkit.lifecycle import AUDIT, apply_audit, scope_digest
from assetkit.portfolio import ANATOMY, classify
from assetkit.workspace import Workspace

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def library():
    return inspect_library(ROOT)


def test_lifecycle_anatomy_and_product_membership(library):
    items = {a["id"]: a for a in library["items"]}
    assert all(a["anatomy"] for a in items.values())
    import json

    configured = json.loads((ROOT / ANATOMY).read_bytes())
    assert not set(sum(configured.values(), [])) - items.keys()
    declared = [a for a in items.values() if a["status"]]
    maintained = [a for a in declared if a["status"] == "maintained"]
    assert len(maintained) == 170
    assert Counter(e["status"] for a in maintained for e in a["exports"]) == {
        "maintained": 514,
        "draft": 93,
        "retained": 56,
    }
    assert (
        sum(
            e["status"] == "maintained" and e["revision"] != a["default"]
            for a in maintained
            for e in a["exports"]
        )
        == 88
    )
    assert (
        sum(e["status"] == "maintained" for e in items["anatomy:authored:pregnancy-mid"]["exports"])
        == 41
    )
    reference = items["anatomy:pdb:6zpo"]
    assert reference["anatomy"] == ["Molecular structures"]
    synthase = reference["exports"][0]
    assert any(u["product"] == "bio-os" and u["stage"] == "display" for u in synthase["uses"])
    assert not synthase["selected"]
    if synthase["inspection"]:
        assert synthase["inspection"]["exportSha256"] == synthase["sha256"]
    aorta = items["anatomy:s1233:aorta"]
    assert aorta["anatomy"] == ["Cardiovascular"]
    assert {u["product"] for e in aorta["exports"] for u in e["uses"]} >= {
        "guides",
        "gallery",
        "exams",
        "replay",
    }
    assert any(e["registerId"] and e["selected"] for e in aorta["exports"])
    assert any(
        len(e["uses"]) for e in items["anatomy:authored:breast-axillary-tail-trial"]["exports"]
    )
    assert all(a["status"] is None for a in items.values() if a["kind"] in {"lesson", "diagram"})
    assert not any(r["path"].startswith("diagrams/") for r in library["unregistered"])
    assert sum(len(a.get("sources", [])) for a in items.values()) == 10
    assert len(library["regions"]) == 9


def test_review_ownership_and_reader_bindings(library):
    rows = [e for a in library["items"] for e in a["exports"]]
    reviews = [r for e in rows for r in e["reviews"]]
    assert Counter(r["kind"] for r in reviews) == {"teaching": 110, "ultrasound": 331}
    assert Counter(r["outcome"] for r in reviews if r["selected"]) == {
        "At target": 75,
        "Exemption": 6,
    }
    assert len({e["registerId"] for e in rows if e.get("registerId")}) == 77
    assert all(r["exemptions"] for r in reviews if r.get("outcome") == "Exemption")
    assert all(
        not r["selected"] and r["scope"] and r["rubric"]["sha256"]
        for r in reviews
        if r["kind"] == "ultrasound"
    )
    assert not any(f["kind"] == "Assessment" for a in library["items"] for f in a["findings"])
    a = next(a for a in library["items"] if a["id"] == "anatomy:s1233:liver-window")
    e = next(e for e in a["exports"] if e["revision"] == "r02")
    assert any(r["kind"] == "ultrasound" for r in e["reviews"])
    uses = [u for u in e["uses"] if u["product"] == "guides"]
    assert any(u["presets"] and u["stage"] == "regional-source" for u in uses)
    assert (
        sum(any(f["kind"] == "Documentation" for f in a["findings"]) for a in library["items"]) == 0
    )


def test_unknown_anatomy_and_real_review_issue(tmp_path):
    sample = {
        "id": "anatomy:test:model",
        "status": "maintained",
        "kind": "model",
        "guides": ["readme"],
        "exports": [
            {
                "status": "maintained",
                "key": "test",
                "format": "mesh",
                "uses": [],
                "selected": True,
                "reviews": [
                    {
                        "selected": True,
                        "outcome": "Open",
                        "status": "accepted",
                        "task": "Orient",
                        "owner": "record",
                    }
                ],
            }
        ],
    }
    classify(tmp_path, [sample])
    assert sample["anatomy"] == [] and sample["collection"] == "Unclassified"
    assert [f["kind"] for f in maintenance(sample)] == ["Assessment"]
    sample["exports"][0]["reviews"][0].update(outcome="Exemption", status="blocked")
    assert [f["kind"] for f in maintenance(sample)] == ["Assessment"]


def test_gallery_roles_do_not_define_support_or_create_extra_pins(library):
    rows = [e for a in library["items"] for e in a["exports"] if e.get("status")]
    admitted = [e for e in rows if any(u["product"] == "gallery" for u in e["uses"])]
    assert len(admitted) == 297
    recommended = [
        e
        for e in admitted
        if any(
            u["product"] == "gallery" and "recommended-revision" in u["contexts"] for u in e["uses"]
        )
    ]
    assert Counter(e["status"] for e in recommended) == {"maintained": 70, "retained": 3}
    example = next(
        e for e in recommended if e["key"].startswith("anatomy:kuczynski:trabecular-reference@")
    )
    (pin,) = [u for u in example["uses"] if u["product"] == "gallery"]
    assert pin["stage"] == "catalog"
    assert set(pin["contexts"]) == {"recommended-revision", "family-media"}


def test_playback_matches_and_reviewed_holds(library):
    rows = [e for x in library["items"] for e in x["exports"] if e.get("status")]
    held = [e for e in rows if e["status"] == "draft"]
    assert len(held) == 102 and all(e.get("draftReview") for e in held)
    assert len(library["promotion"]) == 3 and all(
        c["state"] == "On promotion" for c in library["promotion"]
    )
    assert {
        e["id"]
        for e in held
        if e["key"].startswith("anatomy:authored:pregnancy-mid-biometry-worked@r02:")
    } == {"normal-femur", "normal-calvarium", "normal-intracranial-tissue"}
    direct = [
        e
        for e in held
        if any(
            u["product"] == "guides" and u["stage"] in {"regional-source", "display", "contact"}
            for u in e["uses"]
        )
    ]
    assert len(direct) == 54
    assert not any(
        f["kind"] in {"Lifecycle", "Usage"} for x in library["items"] for f in x["findings"]
    )
    assert (
        len([e for e in rows if e["status"] == "maintained" and not e["uses"] and e["archive"]])
        == 23
    )
    ws = Workspace.load(ROOT)
    old = "anatomy:s1233:liver-window@r01:liver"
    assert "worked/sweeps/portal-vein/scenes/liver.mesh" in ws.impact(old).archive_matches[old]
    base = ws.impact("anatomy:authored:pregnancy-late@r01:fetus")
    assert any(r.revision_id == "r03" for r in base.derived_revisions)


def test_review_reopens_after_changes_and_promotion(tmp_path):
    import hashlib
    import json

    path = tmp_path / AUDIT
    path.parent.mkdir(parents=True)
    guide = tmp_path / "README.md"
    guide.write_text("provisional")
    e = dict(
        key="asset@v1:body", revision="v1", status="draft", uses=[], sha256="a" * 64, reviews=[]
    )
    sample = dict(
        id="asset", owner="record", kind="model", guides=["README.md"], status="draft", exports=[e]
    )
    second = dict(
        id="other", exports=[dict(key="other@v1:item", revision="v1", status="maintained")]
    )
    binding = dict(
        evidence="README.md",
        evidenceSha256=hashlib.sha256(guide.read_bytes()).hexdigest(),
        scopeSha256=scope_digest([e]),
        reason="Draft control",
        recheck="Check contact",
    )
    watch = dict(left=e["key"], right="other@v1:item", reason="Check contact")
    path.write_text(
        json.dumps(
            dict(
                version=1,
                reviewedOn="2026-12-27",
                drafts={"asset@v1": binding},
                onPromotion=[watch],
            )
        )
    )
    assert apply_audit(tmp_path, [sample, second])[0]["state"] == "On promotion"
    assert "draftReview" in e
    del e["draftReview"]
    guide.write_text("changed")
    apply_audit(tmp_path, [sample, second])
    assert "draftReview" not in e and [f["kind"] for f in maintenance(sample)] == ["Lifecycle"]
    e["status"] = "maintained"
    assert apply_audit(tmp_path, [sample, second])[0]["state"] == "Review now"
    assert apply_audit(tmp_path, [sample])[0]["state"] == "Missing export"
