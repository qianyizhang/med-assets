"""Report selection must preserve the full evidence context."""

import json
import unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

from med_assets.ultrasound.qualification.ledger import digest
from med_assets.ultrasound.qualification.report import Snapshot, qualify

ROOT = Path(__file__).resolve().parents[1]


class QualificationReportTest(unittest.TestCase):
    def setUp(self):
        row = next(
            item["value"]
            for item in json.loads((ROOT / "packages/contracts/fixtures.json").read_bytes())
            if item["valid"] and item["contract"] == "QualificationView"
        )
        row["aliases"] = ["retired"]
        facts = dict(
            row=row,
            primary=False,
            requirements=[],
            chapters=1,
            proof="",
            quality="fixture",
            purpose=True,
            failure=None,
            exception=None,
        )
        other = deepcopy(facts)
        other["row"].pop("aliases")
        other["row"]["viewId"] = other["row"]["selection"]["viewId"] = "second"
        self.snapshot = Snapshot(
            "checkout", "fixture", (facts, other), digest("example"), (), "", "", []
        )

    def test_filter_preserves_evidence_and_does_not_modify_input(self):
        original = deepcopy(self.snapshot)
        report = qualify(self.snapshot)
        selected = qualify(self.snapshot, view_id="retired")
        self.assertEqual(selected, {**report, "views": report["views"][:1]})
        self.assertEqual(selected, qualify(self.snapshot, view_id="fixture"))
        self.assertEqual(self.snapshot, original)
        for unknown in ("", "unknown"):
            with self.assertRaisesRegex(ValueError, "Unknown view"):
                qualify(self.snapshot, view_id=unknown)

    def test_preview_cannot_enable_decision_writes(self):
        preview = replace(self.snapshot, profile="preview", writable=True, issuance=True)
        report = qualify(preview)
        self.assertFalse(report["reviewWritable"])
        self.assertTrue(
            all("accept" not in p["options"] for p in report["proposals"] if p["gate"] == "G8")
        )

    def test_changed_evidence_invalidates_snapshot(self):
        before = qualify(self.snapshot)
        after = qualify(replace(self.snapshot, identity=digest("different")))
        self.assertNotEqual(before["snapshot"], after["snapshot"])
