"""Keep acquisition routes stable when authored Protocol Views are consolidated."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.ultrasound.modeled_acquisition import modeled_acquisition
from med_assets.ultrasound.protocol_specs import SPECS, ProtocolSpecs, require_rubric_versions
from med_assets.ultrasound.qualification.inputs import OWNER, lesson_files
from med_assets.ultrasound.qualification.proofs import VERIFIER_ROOT, VERIFIER_SOURCES

ROOT = Path(__file__).resolve().parents[1]


class ProtocolAcquisitionsTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        (self.repo / SPECS).mkdir(parents=True)
        examples = {
            item["contract"]: item["value"]
            for item in json.loads((ROOT / "packages/contracts/fixtures.json").read_bytes())
            if item["valid"]
        }
        self.overlay = examples["TargetTissueOverlay"]
        self.index = examples["ProtocolViewIndex"]
        self.family = examples["ProtocolViewFamily"]
        self.row = self.family["views"][0]
        self.view = self.row["id"]
        self.catalog = examples["ReferenceCatalog"]
        self.refs = self.row["references"]
        del self.refs["clinicalCompanions"], self.refs["synthetic"]
        self.row["governs"].extend(self.family["comparison"]["cases"])
        self.other = self.row["governs"][-1]

    def write(self, name, data):
        (self.repo / SPECS / f"{name}.json").write_text(json.dumps(data))

    def load(self, v02=False):
        self.write("index", self.index)
        self.write("breast", self.family)
        self.write("references", self.catalog)
        return ProtocolSpecs(self.repo, v02=v02)

    def test_select_only_declared_catalogs_and_targets(self):
        self.refs["targetTissueOverlay"] = self.overlay
        self.index["referenceCatalogs"] = ["panels"]
        self.write("panels", self.catalog)
        self.write("retired", {"history": "irrelevant"})
        self.load()
        paths = lesson_files(self.repo, baseline=False)
        self.assertEqual(
            {p.relative_to(SPECS).as_posix() for p in paths if p.is_relative_to(SPECS)},
            {
                "index.json",
                "breast.json",
                "panels.json",
                "exemptions.json",
                f"targets/{self.view}.svg",
            },
        )
        self.assertFalse(any(p.name in {"rulings.ndjson", "adoption.json"} for p in paths))
        self.assertFalse(any(p.is_relative_to(VERIFIER_ROOT) for p in paths))

    def test_baseline_adds_only_issued_inputs(self):
        self.load()
        self.write("v02-index", self.index)
        current = lesson_files(self.repo, baseline=False)
        issued = lesson_files(self.repo, baseline=True)
        self.assertEqual(
            issued - current,
            {
                SPECS / "v02-index.json",
                *(VERIFIER_ROOT / name for name in VERIFIER_SOURCES),
                *(
                    OWNER / name
                    for name in (
                        "scope-v1.json",
                        "candidate-v02.json",
                        "adoption.json",
                        "pilot-reviews-v02.json",
                        "rulings.ndjson",
                    )
                ),
            },
        )

    def test_linked_catalog_cannot_be_selected(self):
        self.index["referenceCatalogs"] = ["panels"]
        (self.repo / SPECS / "panels.json").symlink_to("references.json")
        with self.assertRaisesRegex(ValueError, "Linked artifact"):
            self.load()

    def test_representative_and_explicit_repeat(self):
        specs = self.load()
        first = modeled_acquisition(specs, self.view)
        repeat = modeled_acquisition(specs, self.view, self.other)
        self.assertEqual(first.chapter_ref, self.row["representative"])
        self.assertEqual(repeat.chapter_ref, self.other)
        self.assertNotEqual(first, repeat)
        with self.assertRaisesRegex(ValueError, "Unknown chapter"):
            modeled_acquisition(specs, self.view, "other/visit")

    def test_held_and_chart_views_are_not_acquisitions(self):
        self.row["status"] = "held"
        self.assertIsNone(modeled_acquisition(self.load(), self.view))
        self.row.update(status="active", archetype="composite-chart")
        self.assertIsNone(modeled_acquisition(self.load(), self.view))

    def test_alias_keeps_original_station(self):
        old = dict(self.row, id="old-view", representative=self.other, governs=[self.other])
        self.write("v02-breast", dict(family="breast", views=[old]))
        self.write("v02-index", dict(self.index, viewOrder=[self.view, old["id"]]))
        self.row["aliases"] = [old["id"]]
        specs = self.load()
        self.assertIn(SPECS / "v02-breast.json", lesson_files(self.repo, baseline=False))
        replay = modeled_acquisition(specs, old["id"])
        self.assertEqual((replay.view_id, replay.chapter_ref), (self.view, self.other))
        del self.row["aliases"]
        issued = modeled_acquisition(self.load(v02=True), old["id"])
        self.assertEqual((issued.view_id, issued.chapter_ref), (old["id"], self.other))
        with self.assertRaisesRegex(ValueError, "no live alias"):
            self.load()

    def test_reject_changed_reference(self):
        self.catalog["sources"][self.refs["primaryClinical"]]["blobSha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "Source digest"):
            self.load()

    def test_landmarks_resolve_only_for_selected_chapter(self):
        with self.assertRaisesRegex(ValueError, "Missing landmark"):
            self.load().landmark_sources(self.view, self.other)
        self.row["landmarkSources"] = {"wall": dict(kind="part", parts=["wall-a"])}
        self.row["chapterSources"] = {self.other: {"replace": {"wall-a": "wall-b"}}}
        specs = self.load()
        first = specs.landmark_sources(self.view, self.row["representative"])
        other = specs.landmark_sources(self.view, self.other)
        self.assertEqual(first["wall"]["parts"], ["wall-a"])
        self.assertEqual(other["wall"]["parts"], ["wall-b"])
        self.row["chapterSources"][self.other]["replace"] = {"absent": "wall-b"}
        with self.assertRaisesRegex(ValueError, "Unused landmark"):
            self.load().landmark_sources(self.view, self.other)

    def test_regrading_requires_new_rubric(self):
        previous = {self.view: deepcopy(self.row)}
        self.row["representative"] = self.other
        with self.assertRaisesRegex(ValueError, "Raise the rubric"):
            require_rubric_versions(previous, self.load())
        self.row["rubric"]["version"] += 1
        require_rubric_versions(previous, self.load())
