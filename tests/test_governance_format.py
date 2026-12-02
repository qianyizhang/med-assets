"""Check the governance writer, exact format gate and interrupted writes."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from med_assets import governance
from med_assets.teaching import PROMOTION_JOURNAL

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "tools"), *sys.path]):
    from format_governance import LEDGERS, format_ledgers


class GovernanceFormatTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name).resolve()
        rows = [{"z": "Kept first", "a": [{"y": 2, "b": True}, "視図\n"]}, {"z": "Kept second"}]
        self.values = {}
        for name, field in LEDGERS.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            entries = {"z": rows[0], "a": rows[1]} if field == "paths" else rows
            self.values[path] = {"schemaVersion": 1, field: entries}
            path.write_text(json.dumps(self.values[path], indent=2))

    def test_preserves_array_order_and_formats_each_record_on_one_line(self):
        with self.assertRaisesRegex(ValueError, "Non-canonical governance ledger"):
            format_ledgers(self.repo)
        format_ledgers(self.repo, write=True)
        format_ledgers(self.repo)
        for path, expected in self.values.items():
            raw = path.read_text()
            self.assertEqual(json.loads(raw), expected)
            records = [line for line in raw.splitlines() if line.startswith("    ")]
            self.assertEqual(len(records), 2)
            if "paths" in expected:
                self.assertTrue(records[0].lstrip().startswith('"a":'))
            else:
                self.assertIn("Kept first", records[0])
                self.assertIn('"a":[{"b":true,"y":2}', records[0])
            self.assertTrue(raw.endswith("}\n"))
        after = {path: path.read_bytes() for path in self.values}
        format_ledgers(self.repo, write=True)
        self.assertEqual({path: path.read_bytes() for path in self.values}, after)

    def test_duplicate_key_blocks_writes_before_the_first_replacement(self):
        last = list(self.values)[-1]
        last.write_text('{"paths": {}, "paths": {}}')
        before = {path: path.read_bytes() for path in self.values}
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            format_ledgers(self.repo, write=True)
        self.assertEqual({path: path.read_bytes() for path in self.values}, before)

    def test_interrupted_atomic_replace_leaves_the_previous_ledger_intact(self):
        first = next(iter(self.values))
        before = first.read_bytes()
        with patch.object(governance.os, "replace", side_effect=OSError("interrupted replacement")):
            with self.assertRaisesRegex(OSError, "interrupted replacement"):
                format_ledgers(self.repo, write=True)
        self.assertEqual(first.read_bytes(), before)
        self.assertEqual(list(first.parent.glob(".governance-stage-*")), [])
        format_ledgers(self.repo, write=True)
        format_ledgers(self.repo)

    def test_formatter_refuses_an_interrupted_teaching_promotion(self):
        journal = self.repo / PROMOTION_JOURNAL
        journal.write_text("{}")
        before = {path: path.read_bytes() for path in self.values}
        with self.assertRaisesRegex(ValueError, "Interrupted teaching promotion"):
            format_ledgers(self.repo, write=True)
        self.assertEqual({path: path.read_bytes() for path in self.values}, before)
        self.assertEqual(journal.read_text(), "{}")
