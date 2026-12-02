"""Failure paths for the Wave 5B canonical inventory gate."""

import importlib
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

STUDY = Path(__file__).resolve().parents[1] / "experiments/ultrasound-sweep"
sys.path.insert(0, str(STUDY))
try:
    inventory = importlib.import_module("worked_slicer.inventory")
finally:
    sys.path.pop(0)


class WorkedInventoryTests(unittest.TestCase):
    def test_original_playback_and_task_holds_cannot_inherit_a_mesh(self):
        scope = inventory.survey.read_json(inventory.SCOPE)
        row = {
            "unit": "breast-supplemental-screening", "chapter": "breast-screen-left-0",
            "role": "primary-3d", "part": "Fibroglandular tail", "occurrences": "1",
        }
        active = {"survey-lobes": {"id": "survey-lobes"}}
        key = tuple(row[field] for field in inventory.KEY_FIELDS)
        override = inventory.rules_for(scope | {"overrides": [
            r for r in scope["overrides"] if r["part"] == row["part"]
        ]}, [key, ("breast-supplemental-screening", "breast-screen-right-0", "primary-3d", row["part"])])[key]
        held = inventory.resolve_row(row, active, None, scope, override)
        self.assertEqual(held["disposition"], "task-hold")
        self.assertEqual(held["registered_export_refs"], "")
        whole = inventory.resolve_row(row, active, {"reason": "original exercise", "evidence": "decision"}, scope, override)
        self.assertEqual(whole["disposition"], "original-playback-hold")
        with self.assertRaisesRegex(ValueError, "Unclassified historical Worked"):
            inventory.resolve_row(row | {"part": "Unknown anatomy"}, active, None, scope, None)

    def test_unmatched_legacy_context_cannot_inherit_nearby_anatomy(self):
        scope = inventory.survey.read_json(inventory.SCOPE)
        row = {
            "unit": "abdomen-survey", "chapter": "abd-gb", "role": "primary-3d",
            "part": "Gallbladder lumen", "occurrences": "1",
        }
        actual = inventory.resolve_row(row, {"gallbladder": {"id": "gallbladder"}}, None, scope, None)
        self.assertEqual(actual["disposition"], "retained-legacy-gap")
        self.assertEqual(actual["registered_part_ids"], "")

    def test_route_membership_and_multiple_ordered_retirements(self):
        retired_route = "/ultrasound-player/worked/tours/thyroid/thyroid-nodule.html"
        unchanged_route = "/ultrasound-player/abdomen-tours.js"
        before = {retired_route: {"sha256": "before", "bytes": 10}, unchanged_route: {"sha256": "same", "bytes": 2}}
        after = before | {retired_route: {"sha256": "after", "bytes": 6}}
        transitions = [
            {"route": retired_route, "chapter": "first", "beforeSha256": "before", "afterSha256": "once"},
            {"route": retired_route, "chapter": "second", "beforeSha256": "once", "afterSha256": "after"},
        ]
        self.assertEqual(inventory.check_routes(before, after, transitions), 2)
        with self.assertRaisesRegex(ValueError, "retirement|transition"):
            inventory.check_routes(before, after, transitions[::-1])
        with self.assertRaisesRegex(ValueError, "Canonical player routes"):
            inventory.check_routes(before, {retired_route: after[retired_route]}, transitions)
        with self.assertRaisesRegex(ValueError, "Reviewed drawer route changes"):
            inventory.check_routes(before, after | {unchanged_route: {"sha256": "drift", "bytes": 2}}, transitions)

    def test_drawer_proof_rejects_other_changes_in_the_same_page(self):
        drawer = '<details class="ct-exemplar">Old reference</details>'
        path = "worked/tours/thyroid/thyroid-nodule.html"
        route = "/ultrasound-player/" + path
        before = f'<section class="chapter" id="thyroid-axial-superior"><p>Saved view</p>{drawer}</section>'.encode()
        after = before.replace(drawer.encode(), b"")
        alias = {route: {"sha256": sha256(before).hexdigest(), "bytes": len(before)}}
        decision = [{"drawerSha256": sha256(drawer.encode()).hexdigest()}]
        row = {"route": route, "chapter": "thyroid-axial-superior", "afterSha256": sha256(after).hexdigest()}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "ultrasound-player" / path
            source.parent.mkdir(parents=True)
            source.write_bytes(before)
            inventory.check_removed_drawers(SimpleNamespace(read=lambda _: after), root, alias, [row], decision)
            altered = after.replace(b"Saved view", b"Unapproved rewrite")
            with self.assertRaisesRegex(ValueError, "content changed"):
                inventory.check_removed_drawers(
                    SimpleNamespace(read=lambda _: altered), root, alias,
                    [row | {"afterSha256": sha256(altered).hexdigest()}], decision,
                )


if __name__ == "__main__":
    unittest.main()
