"""Check authored evidence and acquisition math without a browser or an installed player."""

import json
from hashlib import sha256
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from med_assets.ultrasound.catalog import frozen_geometry
from assetkit.ultrasound.cases import FAMILIES, evidence_index, finding_comparisons, load_cases

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/ultrasound-sweep"
CASES = STUDY / "cases"
VISITS = ROOT / "lessons/ultrasound-anatomy/visits"


class WorkedSimulationTests(unittest.TestCase):
    def test_case_chapters_bind_evidence_and_account_for_held_acquisitions(self):
        groups = load_cases(CASES)
        self.assertEqual(sum(len(c["views"]) for group in groups.values() for c in group), 163)
        self.assertEqual(len(finding_comparisons(CASES, groups)), 12)
        comparisons = []
        for owner in sorted({row[1] for row in FAMILIES.values()}):
            folder = CASES / owner
            comparisons.extend(json.loads((folder / "consumer.json").read_bytes())["consumers"])

        chapters = evidence_index(CASES, groups, FAMILIES)
        self.assertEqual(len(chapters), 32)
        self.assertEqual(sum(map(len, chapters.values())), 410)
        # Include observation text, view IDs and frame selections from the frozen baseline.
        encoded = json.dumps(chapters, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(
            sha256(encoded.encode()).hexdigest(),
            "c22990a0e8ea933b4f17f13a330ea01103754da062b39129c8d48ac482bd7ea2",
        )
        held_count = 0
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
                    held_count += len(held)
                    self.assertTrue(held.keys() <= set(ids))
                    self.assertEqual(
                        [name for name in ids if name not in held],
                        [row["id"] for row in registered],
                    )
                    self.assertEqual(
                        {row["viewImage"] for row in rows}, {view["image"] for view in record["views"]}
                    )
                    for row in rows:
                        self.assertTrue(0 <= row["evidenceFrame"] < row["frames"])
                        self.assertTrue(row["observation"].strip())
        self.assertEqual(held_count, 22)
        for link in comparisons:
            with self.subTest(companion=link["id"]):
                by_id = {row["id"]: row for row in chapters[link["case"]]}
                chapter = by_id[link["chapter"]]
                if "workedFrame" in link:
                    self.assertEqual(link["workedFrame"], chapter["evidenceFrame"])

    def test_cases_reject_unbound_views_and_changed_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name in ("echo", "organs", "pregnancy", "vascular"):
                (root / name).mkdir()
                shutil.copy(CASES / name / "cases.json", root / name)
            for asset in CASES.glob("*/*-cutaway.*"):
                shutil.copy(asset, root / asset.relative_to(CASES))
            shutil.copytree(CASES / "acquired", root / "acquired")
            records = root / "echo/cases.json"
            original = records.read_text()
            for edit, error in (
                (lambda cases: cases.append(cases[0]), "Invalid case identity"),
                (lambda cases: cases.pop(), "Missing case pathway"),
                (lambda cases: cases[0].update(sources=[]), "Missing worked case evidence"),
                (lambda cases: cases[0]["views"].append(cases[0]["views"][0]), "Invalid case view"),
            ):
                cases = json.loads(original)
                edit(cases)
                records.write_text(json.dumps(cases))
                with self.assertRaisesRegex(ValueError, error):
                    load_cases(root)
            records.write_text(original)
            groups = load_cases(root)
            art = root / "vascular/aaa-transverse-cutaway.webp"
            art.write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "Invalid case illustration"):
                load_cases(root)
            manifest = root / "acquired/references.json"
            refs = json.loads(manifest.read_text())
            finding_comparisons(root, groups)
            ref = next(iter(refs.values()))
            (manifest.parent / ref["path"]).write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "image identity"):
                finding_comparisons(root, groups)
            ref["afterView"] = "unrelated"
            manifest.write_text(json.dumps(refs))
            with self.assertRaisesRegex(ValueError, "no matching case view"):
                finding_comparisons(root, groups)

    def test_frozen_geometry_keeps_original_routes_and_rejects_edits(self):
        geometry = frozen_geometry(STUDY / "gallery-worked")
        self.assertEqual(len(geometry), 469)
        self.assertEqual(sum(len(row["paths"]) for row in geometry.values()), 875)
        for name in ("torso", "vertebrae"):
            alias = f"worked/sweeps/aortic-screening/scenes/{name}.mesh"
            self.assertEqual(sum(alias in row["paths"] for row in geometry.values()), 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "geometry.json"
            raw = (STUDY / "gallery-worked/geometry.json").read_bytes()
            path.write_bytes(raw.replace(b"torso.mesh", b"wrong.mesh", 1))
            with self.assertRaises(ValueError):
                frozen_geometry(path.parent)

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
