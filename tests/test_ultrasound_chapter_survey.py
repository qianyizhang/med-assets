"""Regression checks for the Wave 5 chapter inventory."""

import importlib.util
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

STUDY = Path(__file__).resolve().parents[1] / "experiments/ultrasound-sweep"
spec = importlib.util.spec_from_file_location("chapter_survey", STUDY / "survey_chapter_assets.py")
assert spec and spec.loader
survey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey)


class ChapterSurveyTests(unittest.TestCase):
    def test_missing_sweep_part_or_pin_in_delivered_catalog(self):
        expected = json.loads((STUDY / "gallery-discovery/catalog.json").read_bytes())["tours"]
        with TemporaryDirectory() as tmp:
            player = Path(tmp)
            catalog = player / "abdomen-tours.js"

            def write(tours):
                catalog.write_text(f"const abdomenTours = {json.dumps(tours)};\n")

            write(expected)
            self.assertEqual(survey.standalone_sweeps(player), expected)
            missing_part = deepcopy(expected)
            missing_part[0]["parts"].pop()
            missing_pin = deepcopy(expected)
            missing_pin[0]["sceneAssets"].popitem()
            for tours in (expected[1:], missing_part, missing_pin):
                write(tours)
                with self.assertRaisesRegex(ValueError, "standalone sweep catalog differs"):
                    survey.inventory(player)

    def test_structural_section_gap_blocks_only_its_worked_visit(self):
        def row(unit, role, relation):
            return dict(
                surface="worked", unit=unit, chapter="scan", role=role, assetkit_relation=relation
            )

        section = row("abnormal", "section-input", "unmigrated-gap")
        rows = [
            row("normal", "primary-3d", "canonical"),
            row("normal", "section-input", "exception"),
            row("abnormal", "primary-3d", "canonical"),
            section,
            row("comparison-only", "companion", "companion-only"),
        ]
        self.assertEqual(survey.fully_pinned_worked_chapters(rows), 1)
        section["assetkit_relation"] = "variant"
        self.assertEqual(survey.fully_pinned_worked_chapters(rows), 2)
