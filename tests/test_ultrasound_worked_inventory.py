"""Failure paths for the canonical Worked inventory gate."""

import importlib
import json
import sys
import unittest
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from med_assets.ultrasound.player import parse_player_declaration

STUDY = Path(__file__).resolve().parents[1] / "experiments/ultrasound-sweep"
GALLERY_TOOLS = STUDY.parents[1] / "sites/anatomy-gallery/tools"
sys.path[:0] = [str(GALLERY_TOOLS), str(STUDY)]
try:
    inventory = importlib.import_module("worked_slicer.inventory")
    gallery = importlib.import_module("ultrasound_worked")
finally:
    del sys.path[:2]


class WorkedInventoryTests(unittest.TestCase):
    def test_player_declaration_requires_one_json_value_with_unique_keys(self):
        def parse(raw):
            return parse_player_declaration(raw, "abdomenTours", source="abdomen-tours.js")

        self.assertEqual(parse(b'const abdomenTours = [{"id":"test"}];\n'), [{"id": "test"}])
        with self.assertRaisesRegex(ValueError, "Invalid player declaration"):
            parse(b"let abdomenTours = [];")
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            parse(b'const abdomenTours = [{"id":"test","id":"other"}];')
        with self.assertRaises(ValueError):
            parse(b"const abdomenTours = []; run();")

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

    def test_combined_standalone_routes_require_exact_reviewed_aliases_and_legacy_files(self):
        survey = inventory.survey
        prefix = survey.PLAYER_PREFIX
        paths = ("abdomen-tours.js", "wave5c/carotid-survey/index.html", "wave5e/cardiac/index.html")
        contents = {path: path.encode() for path in paths}
        claims = {path: {"sha256": sha256(body).hexdigest(), "bytes": len(body)} for path, body in contents.items()}
        approved = {
            prefix + route: claims[path]
            for path in paths[1:]
            for route in (path, path.removesuffix("index.html"))
        }
        standalone_files = {path: [claim["sha256"], claim["bytes"]] for path, claim in claims.items()}
        routes = {prefix + paths[0]: claims[paths[0]], **approved}
        legacy_pin = survey.fingerprint({paths[0]: standalone_files[paths[0]]})
        decision = {
            "standaloneRoutesSha256": survey.fingerprint(approved),
            "standaloneReleaseFilesSha256": {
                path.split("/", 1)[0]: survey.fingerprint({path: standalone_files[path]}) for path in paths[1:]
            },
        }
        worked = {"objects": {}, "registeredAcquisitions": {"waves": {inventory.COMBINED_WAVE: {}}},
                  "standaloneRoutes": approved}
        duplex_alias = prefix + paths[1].removesuffix("index.html")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            player = root / "player"
            for path, body in contents.items():
                target = player / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(body)
            approval = root / "decision.json"
            approval.write_text(json.dumps(decision))
            manifest = root / "manifest.json"
            with patch.object(inventory, "COMBINED_DECISION", approval):
                for actual, expected, error in (
                    (routes, legacy_pin, ""),
                    (routes | {prefix + "wave5c/unreviewed/": claims[paths[1]]}, legacy_pin, "Combined standalone release routes"),
                    (routes | {duplex_alias: claims[paths[2]]}, legacy_pin, "Combined standalone release claims"),
                    (routes, "0" * 64, "Standalone render inputs differ"),
                ):
                    raw = json.dumps({"version": 1, "routes": actual}).encode()
                    manifest.write_bytes(raw)
                    digest = sha256(raw).hexdigest()
                    if error:
                        with self.assertRaisesRegex(ValueError, error):
                            survey.check_release_files(player, manifest, digest, worked, expected)
                    else:
                        self.assertEqual(survey.check_release_files(player, manifest, digest, worked, expected), 3)

                raw = json.dumps({"version": 1, "routes": routes}).encode()
                manifest.write_bytes(raw)
                digest = sha256(raw).hexdigest()
                archive_bytes = BytesIO()
                with ZipFile(archive_bytes, "w") as archive:
                    for path in paths[1:]:
                        archive.writestr(path, contents[path])
                with ZipFile(archive_bytes) as archive:
                    restored = root / "gallery-restored"
                    restore_routes = {}
                    gallery.restore_standalone(restored, restore_routes, archive, approved, decision)
                    self.assertEqual(restore_routes, {prefix + path: claims[path] for path in paths[1:]})
                    for path in paths[1:]:
                        self.assertEqual((restored / path).read_bytes(), contents[path])

                    changed_pin = {**claims[paths[1]], "sha256": "0" * 64}
                    for changed, error in (
                        (approved | {duplex_alias: changed_pin, prefix + paths[1]: changed_pin},
                         "files differ from the approved wave5c checkpoint"),
                        (approved | {prefix + "other/index.html": changed_pin},
                         "outside its approved namespace"),
                        (approved | {duplex_alias: {**claims[paths[1]], "inline": False}},
                         "directory does not match its index"),
                    ):
                        # A new route digest still has to satisfy the independent checks.
                        resealed = decision | {"standaloneRoutesSha256": survey.fingerprint(changed)}
                        approval.write_text(json.dumps(resealed))
                        with self.subTest(error=error):
                            target = root / "rejected"
                            with self.assertRaisesRegex(ValueError, error):
                                gallery.restore_standalone(target, {}, archive, changed, resealed)
                            self.assertFalse(target.exists())
                            with self.assertRaisesRegex(ValueError, error):
                                survey.check_release_files(
                                    player, manifest, digest, worked | {"standaloneRoutes": changed}, legacy_pin
                                )


if __name__ == "__main__":
    unittest.main()
