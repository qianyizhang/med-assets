"""Synthetic candidate and baseline contracts for routine offline CI. No private study."""

import json
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from assetkit.anatomy.relationships import Measurement, compare_relationship
from med_assets.ultrasound.validation.relationships import RULES, classify
from med_assets.ultrasound.validation.repair import Comparison, evaluate

BASE = Measurement(3.5, 4, 1, 1, 1, "original", frozenset(["v/1/center"]), grid="g")
ZERO = Measurement(0, 0, 0, 0, 0, "empty", grid="g")
RULE = next(r for r in RULES if r.name == "eca-jugular")
ROW = Comparison(RULE, "base", BASE, ZERO, frozenset({"v"}))
REF = "1" * 64
TRIAL = "2" * 64


def receipt(purpose):
    return dict(
        purpose=purpose,
        study=TRIAL,
        accepted=True,
        reviewer="reader",
        evidence="comparison",
        reason="independent replay",
    )


def proof():
    def capture(which, first):
        def frames(id):
            return [dict(frame=1, scan=id * 64, map="b" * 64, support=1)]

        return dict(digest=which, images=dict(v=frames(first), protected=frames("c")))

    return dict(
        control=capture(REF, "a"),
        trial=capture(TRIAL, "d"),
        restored=capture(REF, "a"),
        reviews={"retest/" + ROW.key: receipt("retest/" + ROW.key)},
    )


def run_case(rows, evidence, claim=ROW.key, *, alerts=(), unverified=()):
    return evaluate(
        rows,
        baseline=REF,
        candidate=TRIAL,
        claim=claim if isinstance(claim, set) else ({claim} if claim else set()),
        scope=dict(v=1, protected=1),
        target_presets={"v"},
        alerts=set(alerts),
        unverified=set(unverified),
        evidence=evidence,
    )


class Relationships(unittest.TestCase):
    def test_no_improvement_can_pay_for_another_failure(self):
        for field in (
            dict(mm3=3.51, cells=2),
            dict(mm3=1, cells=5),
            dict(pieces=2),
            dict(groups=2, faces=2),
            dict(site="lost"),
        ):
            with self.subTest(field=field):
                self.assertEqual(
                    compare_relationship("separate", BASE, replace(BASE, **field)).result, "block"
                )
        self.assertEqual(
            compare_relationship("separate", ZERO, replace(ZERO, mm3=0.000001, pieces=1)).result,
            "block",
        )
        self.assertEqual(
            compare_relationship("origin", ZERO, replace(ZERO, site="lost")).result, "block"
        )
        self.assertEqual(compare_relationship("attachment", BASE, BASE).result, "open")
        self.assertEqual(compare_relationship("attachment", BASE, ZERO).result, "resolved")
        self.assertEqual(compare_relationship("contain", ZERO, ZERO).result, "clear")
        self.assertEqual(compare_relationship("pending", BASE, BASE).result, "pending")
        self.assertEqual(compare_relationship("review", BASE, BASE).result, "pending")
        self.assertEqual(
            compare_relationship("separate", BASE, replace(ZERO, location="")).result, "unverified"
        )

    def test_shift_seam_and_view_are_held(self):
        for field in (
            dict(location="moved", mm3=2),
            dict(faces=2),
            dict(site="changed"),
            dict(exposure=frozenset(["other/2/center"])),
        ):
            self.assertEqual(
                compare_relationship("separate", BASE, replace(BASE, **field)).result, "review"
            )
        for item in (None, replace(BASE, available=False), replace(BASE, grid="coarser")):
            self.assertEqual(compare_relationship("attachment", BASE, item).result, "unverified")
        with self.assertRaises(ValueError):
            replace(BASE, mm3=float("nan"))

    def test_partial_clearance_keeps_parent_open(self):
        sibling = replace(ROW, case="carotid-plaque", after=BASE)
        good = run_case([ROW, sibling], proof())
        self.assertEqual(good.eligible, (ROW.key,))
        self.assertEqual(good.open_groups, ("carotid",))
        worse = run_case([ROW, replace(sibling, after=replace(BASE, cells=5))], proof())
        self.assertEqual(worse.status, "blocked")
        self.assertFalse(worse.eligible)
        self.assertEqual(run_case([ROW], proof(), claim=None).open_groups, ("carotid",))
        self.assertEqual(run_case([replace(ROW, after=BASE)], proof()).status, "hold")

    def test_incomplete_or_unverified_cannot_clear(self):
        self.assertEqual(run_case([ROW], None).status, "hold")
        for key in ("control", "trial", "restored"):
            p = proof()
            del p[key]["images"]["protected"]
            self.assertEqual(run_case([ROW], p).status, "hold")
        p = proof()
        p["reviews"]["retest/" + ROW.key]["study"] = REF
        self.assertEqual(run_case([ROW], p).status, "hold")
        p = proof()
        p["trial"]["digest"] = REF
        self.assertEqual(run_case([ROW], p).status, "hold")
        with self.assertRaises(ValueError):
            run_case([replace(ROW, dependent=frozenset({"hidden"}))], proof())
        with self.assertRaises(ValueError):
            run_case([ROW], proof(), "missing@base")

    def test_missing_evidence_never_erases_known_regressions(self):
        p = proof()
        p.pop("trial")
        p["reviews"] = []
        p["adverse"] = [{}, dict(receipt("lost-active-feature"), view="protected")]
        result = run_case([replace(ROW, after=replace(BASE, mm3=4))], p)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(set(result.blockers), {ROW.key, "lost-active-feature: protected"})
        self.assertTrue(result.holds)
        self.assertFalse(result.eligible)
        p = proof()
        p["control"]["images"]["v"][0]["scan"] = list("f" * 64)
        p["restored"]["images"]["protected"][0]["support"] = 0.8
        result = run_case([ROW], p)
        self.assertIn("invalid capture: control/v", result.holds)
        self.assertIn("control did not return: protected", result.blockers)
        self.assertFalse(result.eligible)

    def test_unexpected_pixels_require_review_and_restoration_is_mandatory(self):
        p = proof()
        p["trial"]["images"]["protected"][0]["support"] = 0.9
        self.assertEqual(run_case([ROW], p).status, "hold")
        p["reviews"]["outside/protected"] = receipt("outside/protected")
        self.assertEqual(run_case([ROW], p).status, "clear")
        p["restored"]["images"]["protected"][0]["map"] = "e" * 64
        self.assertEqual(run_case([ROW], p).status, "blocked")
        p = proof()
        p["adverse"] = [dict(receipt("false-identity"), view="v")]
        self.assertEqual(run_case([ROW], p).status, "blocked")

    def test_plaque_is_not_a_universal_epsilon(self):
        tiny = replace(ZERO, mm3=0.000124, pieces=60)
        plaque = replace(
            ROW,
            rule=next(x for x in RULES if x.name == "plaque"),
            case="carotid-plaque",
            before=tiny,
            after=tiny,
        )
        p = proof()
        p["reviews"]["retest/" + plaque.key] = receipt("retest/" + plaque.key)
        self.assertEqual(run_case([plaque], p, plaque.key).status, "hold")
        p["reviews"]["plaque-surface"] = receipt("plaque-surface")
        self.assertEqual(run_case([plaque], p, plaque.key).status, "clear")
        for after in (replace(tiny, mm3=0.000125), replace(tiny, cells=1, faces=1, groups=1)):
            self.assertEqual(
                run_case([replace(plaque, after=after)], p, plaque.key).status, "blocked"
            )
        self.assertEqual(run_case([replace(ROW, before=tiny, after=tiny)], p).status, "hold")

    def test_joint_attempt_can_earn_partial_credit(self):
        other = replace(ROW, case="carotid-plaque", after=BASE)
        result = run_case([ROW, other], proof(), {ROW.key, other.key})
        self.assertEqual(
            (result.status, result.eligible, result.open_groups), ("hold", (ROW.key,), ("carotid",))
        )
        result = run_case([ROW, replace(other, after=ZERO)], proof(), {ROW.key, other.key})
        self.assertEqual((result.status, result.eligible), ("hold", (ROW.key,)))
        self.assertFalse(run_case([ROW], proof(), unverified=["renamed part"]).eligible)
        with self.assertRaises(ValueError):
            run_case([replace(ROW, before=ZERO)], proof())

    def test_resampling_cannot_hide_an_increase(self):
        old = replace(BASE, grid="new-grid", cells=7)
        less = replace(old, cells=6)
        self.assertEqual(replace(ROW, native=(old, less)).decision().result, "review")
        p = proof()
        p["reviews"][ROW.key] = receipt(ROW.key)
        self.assertEqual(run_case([replace(ROW, native=(old, less))], p).status, "hold")
        for row in (
            replace(ROW, native=(old, replace(old, cells=8))),
            replace(ROW, after=replace(BASE, cells=5), native=(old, less)),
            replace(ROW, before=replace(ZERO, mm3=0.000124, pieces=60), native=(old, less)),
        ):
            self.assertEqual(row.decision().result, "block")
        self.assertEqual(replace(ROW, native=(old, None)).decision().result, "unverified")
        self.assertEqual(
            compare_relationship("contain", BASE, replace(BASE, mm3=3.50000001)).result, "block"
        )

    def test_reviews_bind_exact_changed_contact_and_candidate(self):
        key = "region/case/review/duct+cyst"
        p = proof()
        self.assertEqual(run_case([ROW], p, alerts={key}).status, "hold")
        p["reviews"][key] = receipt("wrong")
        self.assertEqual(run_case([ROW], p, alerts={key}).status, "hold")
        p["reviews"][key] = receipt(key)
        self.assertEqual(run_case([ROW], p, alerts={key}).status, "clear")
        p["adverse"] = [dict(receipt("lost-active-feature"), view="protected")]
        self.assertEqual(run_case([ROW], p).status, "blocked")
        for kind in ("pending", "review", "bounded"):
            self.assertEqual(
                compare_relationship(kind, BASE, replace(BASE, mm3=4)).result, "review"
            )

    def test_patch_preserves_the_unrepaired_cases_and_original_tasks(self):
        root = Path(__file__).resolve().parents[1]
        records = root / "records/campaigns"

        def read(path):
            return json.loads(path.read_bytes())

        base = read(records / "ultrasound-relationship-baseline.json")
        current = read(records / "ultrasound-relationship-v1.0.1.json")
        selection = read(root / "packages/ultrasound-runtime/regional/guided-studies.json")
        for field, pin in (("study", "cardiac"), ("catalog", "guideCatalog"), ("filling", "filling")):
            self.assertEqual(current[field], selection[pin])
        self.assertEqual(current["acquisitions"], base["acquisitions"])
        self.assertEqual(current["checks"].keys(), base["checks"].keys())
        repaired = Counter()
        for key, item in current["checks"].items():
            original = base["checks"][key]
            self.assertEqual(item["roles"], original["roles"])
            self.assertEqual(item["rule"], original["rule"])
            if item["work"] in {"great-vessels", "abdominal-organs"}:
                self.assertEqual(item, original)
                continue
            measured = item["baseline"]
            self.assertTrue(measured["available"], key)
            self.assertEqual((measured["cells"], measured["mm3"]), (0, 0), key)
            if original["baseline"]["cells"] or original["baseline"]["mm3"]:
                repaired[item["work"]] += 1
        self.assertEqual(repaired, {
            "arm": 2, "mid-attachment": 2, "carotid": 6, "plaque": 1, "aneurysm": 1,
        })

        live = read(root / "sites/workbench/guides/known-issues.json")
        closed = read(records / "ultrasound-guides-v1.0.1-retests.json")
        self.assertEqual((len(live), len(closed)), (12, 6))
        self.assertFalse(live.keys() & closed.keys())
        self.assertTrue(all(question.strip() for question in closed.values()))
        self.assertIn("echo-normal--rv-inflow-section", live)
        self.assertIn("pregnancy-mid-normal--upper-lip", live)
        self.assertNotIn("pregnancy-mid-normal--right-foot", closed)

    def test_frozen_inventory_and_review_boundaries(self):
        root = Path(__file__).resolve().parents[1]
        doc = json.loads(
            (root / "records/campaigns/ultrasound-relationship-baseline.json").read_bytes()
        )
        rules = {r.name: r for r in RULES}
        self.assertEqual(len(rules), len(RULES))
        self.assertEqual(len(doc["checks"]), 67)
        self.assertEqual(len(doc["acquisitions"]), 9)
        states = [views for region in doc["acquisitions"].values() for views in region.values()]
        self.assertEqual(len(states), 27)
        self.assertEqual(sum(sum(v.values()) for v in states), 3657)
        self.assertEqual(sum(doc["sampling"].values()), 286)
        self.assertEqual(doc["sampling"]["absent"], 3)
        self.assertEqual(doc["uses"]["pending"], 879)
        self.assertEqual(doc["uses"]["review"], 641)
        self.assertEqual(sum(doc["uses"].values()), 1684)
        groups = Counter()
        for id, item in doc["checks"].items():
            rule = rules[id.split("@")[0]]
            self.assertEqual(id, rule.key(item["case"]))
            self.assertEqual(
                (item["region"], item["work"], item["rule"]), (rule.region, rule.work, rule.kind)
            )
            self.assertEqual(classify(rule.region, *item["roles"]), rule.kind)
            self.assertEqual(item["roles"], [rule.first, rule.second])
            self.assertTrue(doc["acquisitions"][item["region"]][item["case"]])
            measurement = item["baseline"]
            if measurement["cells"] or measurement["mm3"]:
                groups[rule.work] += 1
        self.assertEqual(
            groups,
            dict(
                arm=2,
                carotid=6,
                aneurysm=1,
                plaque=1,
                **{"great-vessels": 15, "mid-attachment": 2, "abdominal-organs": 1},
            ),
        )
        self.assertEqual(classify("breast-left-hra", "target", "ducts"), "review")
        self.assertEqual(classify("echo-thorax", "lv-lumen", "lv-wall"), "bounded")
        self.assertEqual(classify("echo-thorax", "lvot-lumen", "la-lumen"), "review")
        self.assertEqual(classify("unknown", "lv-lumen", "lv-wall"), "pending")
        self.assertEqual(classify("pregnancy-mid", "left-ventricle", "mitral-valve-open"), "review")
        self.assertEqual(classify("pregnancy-mid", "ductus-arteriosus", "aortic-outflow"), "review")
        self.assertEqual(
            classify("pregnancy-mid", "superior-vena-cava", "right-pulmonary-branch"), "separate"
        )
        self.assertEqual(sum(v["work"] == "fetal-vessels" for v in doc["checks"].values()), 12)


if __name__ == "__main__":
    unittest.main()
