"""Qualification checks report evidence state without issuing a decision."""

import unittest

from med_assets.ultrasound.qualification.checks import evaluate, reduce_gate


def media(kind, state="verified"):
    return dict(label=kind, kind=kind, state=state)


class QualificationChecksTest(unittest.TestCase):
    def setUp(self):
        self.row = dict(
            question="Locate the wall",
            limits="Fixture only",
            scope="active",
            selection={"state": "current"},
            media=[media("clinical"), media("synthetic"), media("overlay")],
        )
        self.facts = dict(
            row=self.row,
            chapters=1,
            primary=True,
            purpose=True,
            requirements=[],
            quality="fixture",
            failure=None,
            exception=None,
        )

    def test_gate_priority_is_independent_of_order(self):
        states = ["FAIL", "MISSING", "UNVERIFIED", "PARTIAL", "EXEMPT", "PASS", "NA"]
        for i, expected in enumerate(states):
            self.assertEqual(reduce_gate(states[i:]), expected)
            self.assertEqual(reduce_gate(states[i:][::-1]), expected)
        for invalid in ([], ["PASS", "unknown"]):
            with self.assertRaises(ValueError):
                reduce_gate(invalid)

    def test_first_blocker_and_no_implicit_approval(self):
        report = evaluate(self.facts)
        self.assertEqual(report["blocker"], "G2")
        self.assertEqual(report["gates"]["G8"], "MISSING")
        self.assertNotIn("checks", self.row)
        self.facts["chapters"] = 0
        self.assertEqual(evaluate(self.facts)["blocker"], "G1")

    def test_clinical_source_needs_present_verified_media(self):
        for state, expected in [
            (None, "MISSING"),
            ("offline", "UNVERIFIED"),
            ("stale", "FAIL"),
            ("unknown", "FAIL"),
            ("verified", "PARTIAL"),
        ]:
            with self.subTest(state=state):
                self.row["media"] = [media("clinical", state)] if state else []
                self.assertEqual(evaluate(self.facts)["gates"]["G3"], expected)

    def test_matching_target_and_overlay_required(self):
        self.row["media"] = [media("synthetic")]
        self.assertEqual(evaluate(self.facts)["gates"]["G4"], "MISSING")
        self.row["media"].append(media("overlay"))
        self.assertEqual(evaluate(self.facts)["gates"]["G4"], "PARTIAL")
        self.row["media"].append(media("synthetic", "invalid"))
        self.assertEqual(evaluate(self.facts)["gates"]["G4"], "FAIL")

    def test_verified_measurement_cannot_erase_an_explicit_failure(self):
        self.facts["failure"] = dict(evidence={"reason": "Missed wall"}, observations=[])
        self.facts["verified"] = {"neighbors": ("PASS", "Repeat measurement")}
        self.assertEqual(evaluate(self.facts)["gates"]["G6"], "FAIL")

    def test_held_view_has_no_active_gates(self):
        self.row.update(scope="held", hold="Unresolved registration")
        report = evaluate(self.facts)
        self.assertEqual(set(report["gates"].values()), {"NA"})
        self.assertEqual(report["blocker"], "")
        self.assertTrue(all(c["observation"] == self.row["hold"] for c in report["checks"]))
