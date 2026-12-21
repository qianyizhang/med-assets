"""Exercise the authoring report through the CLI."""

import csv
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench import qualification


class ReportTest(unittest.TestCase):
    def report(self, *args):
        out = io.StringIO()
        with (
            patch.object(sys, "argv", ["qualification", "report", *args]),
            redirect_stdout(out),
            redirect_stderr(io.StringIO()),
        ):
            try:
                qualification.main()
            except SystemExit as exc:
                return exc.code, out.getvalue()
        return 0, out.getvalue()

    def test_catalog_and_unknown_gate(self):
        code, data = self.report("--list-checks", "--gate", "G6")
        self.assertEqual(code, 0)
        self.assertEqual({c["id"] for c in json.loads(data)}, {"neighbors", "contact"})
        self.assertEqual(self.report("--gate", "typo", "--list-checks")[0], 2)

    def test_filter_after_evaluation_and_strict_exit(self):
        checks = [
            dict(gate=g, status=s, id=str(i), observation="one, two", action="check")
            for i, (g, s) in enumerate(
                [("G1", "PASS"), ("G1", "EXEMPT"), ("G1", "NA"), ("G2", "UNVERIFIED")]
            )
        ]
        row = dict(
            viewId="demo",
            chapter="one",
            scope="active",
            selection=dict(identity="scan"),
            checks=checks,
        )
        data = dict(snapshot="pin", profile="preview", views=[row])
        args = ["--inputs", ".", "--strict", "--only-blocking"]
        with (
            patch.object(qualification, "assemble", return_value=(None, {})),
            patch.object(qualification, "qualify", return_value=data),
        ):
            code, empty = self.report(*args, "--gate", "G1")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(empty)["views"], [])
            code, text = self.report(*args, "--csv")
            self.assertEqual(code, 1)
            [problem] = csv.DictReader(io.StringIO(text))
            self.assertEqual(
                (problem["snapshot"], problem["capture"], problem["observation"]),
                ("pin", "scan", "one, two"),
            )
            self.assertEqual(problem["status"], "UNVERIFIED")
            self.assertEqual(json.loads(self.report("--inputs", ".")[1]), data)
        self.assertEqual(len(row["checks"]), 4)
