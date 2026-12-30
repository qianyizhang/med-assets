"""Check authored evidence and acquisition math without a browser or an installed player."""

import json
import subprocess
import unittest
from pathlib import Path

from assetkit.ultrasound.cases import FAMILIES, evidence_index

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/ultrasound-sweep"
CASES = STUDY / "cases"
VISITS = ROOT / "lessons/ultrasound-anatomy/visits"


class WorkedSimulationTests(unittest.TestCase):
    def test_case_chapters_bind_evidence_and_account_for_held_acquisitions(self):
        # The offline gate can have LFS pointers. verify_cases.py checks the actual media.
        groups = {family: [] for family in FAMILIES}
        comparisons = []
        for owner in sorted({row[1] for row in FAMILIES.values()}):
            folder = CASES / owner
            for record in json.loads((folder / "cases.json").read_bytes()):
                self.assertEqual(owner, FAMILIES[record["family"]][1])
                groups[record["family"]].append(record)
            comparisons.extend(json.loads((folder / "consumer.json").read_bytes())["consumers"])

        chapters = evidence_index(CASES, groups, FAMILIES)
        self.assertEqual(set(chapters), {p.parent.name for p in VISITS.glob("*/visit.json")})
        self.assertEqual(len(chapters), sum(map(len, groups.values())))
        for family, records in groups.items():
            self.assertEqual({r["kind"] for r in records}, {"normal", "abnormal", "limited"})
            for record in records:
                key = record["id"]
                with self.subTest(case=key):
                    visit = json.loads((VISITS / key / "visit.json").read_bytes())
                    self.assertEqual(visit["owner"], FAMILIES[family][1])
                    rows = chapters[key]
                    ids = [row["id"] for row in rows]
                    self.assertEqual(len(ids), len(set(ids)))
                    held = visit.get("heldChapters", {})
                    registered = visit["record"]["workedSlicer"]["chapters"]
                    self.assertTrue(held.keys() <= set(ids))
                    self.assertEqual(
                        [name for name in ids if name not in held],
                        [row["id"] for row in registered],
                    )
                    for row in rows:
                        self.assertIn(row["viewImage"], {view["image"] for view in record["views"]})
                        self.assertTrue(0 <= row["evidenceFrame"] < row["frames"])
                        self.assertTrue(row["observation"].strip())
        for link in comparisons:
            with self.subTest(companion=link["id"]):
                by_id = {row["id"]: row for row in chapters[link["case"]]}
                chapter = by_id[link["chapter"]]
                if "workedFrame" in link:
                    self.assertEqual(link["workedFrame"], chapter["evidenceFrame"])

    def test_acquisitions_and_measurements(self):
        for script in (
            "cardiac/verify-cycle.mjs",
            "cardiac/measure/verify-measure.mjs",
            "carotid-survey/verify-duplex.mjs",
            "carotid-survey/verify-gate.mjs",
            "carotid-survey/verify-volume.mjs",
            "cases/echo/verify-playable.mjs",
            "cases/organs/test-playable.mjs",
            "cases/pregnancy/verify-playable.mjs",
            "cases/vascular/verify-playable.mjs",
        ):
            with self.subTest(script=script):
                # Route successful probe reports through the test runner's output capture.
                result = subprocess.run(
                    ["node", str(STUDY / script)], cwd=STUDY, stdout=subprocess.PIPE, text=True
                )
                print(result.stdout, end="")
                result.check_returncode()
