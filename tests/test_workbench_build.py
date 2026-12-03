"""Check Workbench publication and rollback retention with a disposable player."""

import json
import subprocess
import sys
import unittest
from contextlib import nullcontext
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from assetkit.registry import AssetRegistry
from assetkit.ultrasound.chapter_survey import require_out_of_wave_input
from assetkit.ultrasound.runtime import RUNTIME_PACKAGE

REPO = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(REPO), *sys.path]):
    from sites.workbench import build
    from sites.workbench.ultrasound.snapshot import SnapshotRelease, _governed_exports, project_snapshot


class WorkbenchBuildTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        self.output = root / "output"
        self.output.mkdir()
        self.release = root / "release"
        self.release.mkdir()
        (self.release / "manifest.json").write_text('{"routes": {}}')
        self.previous = self.make_build("build-previous")
        self.old = self.make_build("build-old")
        self.current = self.output / "current"
        self.current.symlink_to("build-previous/portable/ultrasound-player")
        self.verification = self.output / "verification"
        self.verification.mkdir()
        self.linked = self.make_build("build-linked")
        (self.verification / "fixture").symlink_to("../build-linked/portable/ultrasound-player")
        self.commands = []

    def test_governed_export_reads_v2_revision_sources(self):
        record = "models/thyroid_s1127/asset.record.json"
        registry = AssetRegistry.load_records(REPO, [record])
        asset, revision, export = registry.resolve_export("anatomy:s1127:thyroid", "r04", "thyroid")
        pin = {"asset": asset.id, "revision": revision.id, "export": export.id}
        tour = {"id": "fixture", "sceneAssets": {"thyroid": pin}}
        documents = {}
        (result,) = _governed_exports(
            REPO, [tour], {"fixture": {"thyroid": export.sha256}}, registry, documents,
        ).values()
        declaration = json.loads((REPO / record).read_bytes())["assets"][0]
        native = next(row for row in declaration["revisions"] if row["revisionId"] == revision.id)
        self.assertEqual(result["sourceIds"], native["sourceIds"])
        self.assertTrue(result["sourceIds"])
        self.assertEqual(result["record"], record)

    def test_checkpoint_lists_local_runtime_and_visit_changes(self):
        repo = self.output.parent / "source"
        repo.mkdir()

        def git(*args):
            subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

        git("init")
        runtime = "packages/ultrasound-runtime/scene.js"
        visit = "lessons/ultrasound-anatomy/visits/fixture/visit.json"
        for relative in (runtime, visit, "unrelated.txt"):
            path = repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("initial")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "Initial")

        new_module = "packages/ultrasound-runtime/probe-steering.js"
        for relative in (runtime, visit, new_module, "unrelated.txt"):
            (repo / relative).write_text("changed")
        git("add", visit)
        self.assertEqual(build.changed_build_inputs(repo, set()), sorted((runtime, visit, new_module)))

    def test_checkpoint_verifies_relocated_runtime_with_the_issued_pins(self):
        lock = json.loads((REPO / build.WAVE_LOCK).read_bytes())["outOfWave"]
        repo = self.output.parent / "source"
        package = repo / RUNTIME_PACKAGE
        package.mkdir(parents=True)
        for name in ("probe-steering.js", "study-picker.js", "survey_chapter_scenes.mjs"):
            runtime = (REPO / RUNTIME_PACKAGE / name).read_bytes()
            (package / name).write_bytes(runtime)
            require_out_of_wave_input(repo, name, lock[name])

        name = "survey_chapter_scenes.mjs"
        runner = package / name
        current_import = b"from '../../experiments/ultrasound-sweep/cardiac/heart-geometry.js';"
        historical_import = b"from './cardiac/heart-geometry.js';"
        raw = runner.read_bytes()
        self.assertEqual(raw.count(current_import), 1)
        self.assertEqual(sha256(raw.replace(current_import, historical_import)).hexdigest(), lock[name])
        with self.assertRaisesRegex(ValueError, "Unknown historical digest"):
            require_out_of_wave_input(repo, name, "0" * 64)
        runner.write_bytes(raw + b"\n")
        with self.assertRaisesRegex(ValueError, "Stale or mismatched digest"):
            require_out_of_wave_input(repo, name, lock[name])
        runner.unlink()
        with self.assertRaisesRegex(ValueError, "Missing artifact file"):
            require_out_of_wave_input(repo, name, lock[name])

    def test_saved_playback_frames_do_not_replace_review_frames(self):
        ordinary = "tours/abdomen/visit.html"
        cases = [
            {
                "id": "visit",
                "owner": "aaa",
                "url": ordinary,
                "chapters": [
                    {"id": "registered", "evidenceFrame": 18},
                    {"id": "held", "evidenceFrame": 35},
                ],
            }
        ]
        route = f"/ultrasound-player/worked/{ordinary}"
        visit = {
            "id": "visit",
            "route": route,
            "chapters": [{"id": "registered", "frame": 12}],
            "heldChapters": {"held": {}},
        }
        legacy_catalog = {
            "visits": [{"id": "visit", "route": ordinary}],
            "registeredAcquisitions": {"visits": [visit]},
        }
        player = self.release / "ultrasound-player"
        (player / "scenes").mkdir(parents=True)
        (player / "scenes/geometry.json").write_text("{}")
        draft = {"cases": cases, "sweepHashes": {}, "reviews": [], "chapterMeshBindings": {}}
        before = deepcopy(draft)
        gate = {"approvedExceptions": [], "pendingExceptions": [], "pinnedUsesNeedingTaskReview": []}
        probe_claims = {
            f"/ultrasound-player/scenes/{name}.mesh": {"sha256": "fixture"}
            for name in ("lens", "housing", "relief")
        }

        def project(catalog, routes):
            release = SnapshotRelease(
                AssetRegistry(), {"chapterMeshBindings": {}} | catalog, gate,
                dict.fromkeys(routes) | probe_claims, canonical_worked=True,
            )
            inventory, _ = project_snapshot(
                self.release, player, draft=draft, worked_tours=[], standalone_tours=[],
                rows=[], release=release,
            )
            return inventory

        legacy = project(legacy_catalog, {route})["workedAcquisitions"]
        self.assertEqual(
            legacy,
            {
                "visits": {
                    "visit": {
                        "registered": {
                            "url": f"worked/{ordinary}?chapter=registered&frame=12#exam",
                            "held": False,
                        },
                        "held": {
                            "url": f"worked/{ordinary}?chapter=held&frame=35#exam",
                            "held": True,
                        },
                    }
                },
                "standalone": {},
            },
        )

        promoted = "tours/abdomen/wave5e-visit.html"
        visit["route"] = f"/ultrasound-player/worked/{promoted}"
        visit["heldChapters"]["held"]["route"] = route + "?chapter=held&frame=21"
        duplex = "/ultrasound-player/wave5c/carotid-survey/"
        cardiac = "/ultrasound-player/wave5e/cardiac/"
        waves = {
            "5C-5E": {
                "standalone": {
                    "duplex": {"receipt": {"route": duplex}},
                    "cardiac": {"receipt": {"route": cardiac}},
                }
            }
        }
        catalog = {
            "visits": [{"id": "visit", "route": promoted}],
            "registeredAcquisitions": {"visits": [visit], "waves": waves},
        }
        routes = {route, visit["route"], duplex, cardiac}
        combined = project(catalog, routes)["workedAcquisitions"]
        self.assertEqual(
            combined,
            {
                "visits": {
                    "visit": {
                        "registered": {
                            "url": f"worked/{promoted}?chapter=registered&frame=12#exam",
                            "held": False,
                        },
                        "held": {
                            "url": f"worked/{ordinary}?chapter=held&frame=21#exam",
                            "held": True,
                        },
                    }
                },
                "standalone": {"duplex": "wave5c/carotid-survey/", "cardiac": "wave5e/cardiac/"},
            },
        )
        self.assertEqual(draft, before)
        with self.assertRaisesRegex(ValueError, "Worked chapter fingerprints differ"):
            project(catalog | {"chapterMeshBindings": {"visit": {"registered": {}}}}, routes)
        with self.assertRaisesRegex(ValueError, "Invalid canonical standalone playback: cardiac"):
            project(catalog, routes - {cardiac})
        with self.assertRaisesRegex(ValueError, "Invalid canonical Worked playback"):
            project(catalog, routes - {route})
        visit["heldChapters"]["held"]["route"] = route + "?chapter=registered&frame=21"
        with self.assertRaisesRegex(ValueError, "Invalid ordinary Worked playback: visit/held"):
            project(catalog, routes)
        visit["heldChapters"] = {}
        with self.assertRaisesRegex(ValueError, "Canonical Worked chapters differ"):
            project(catalog, routes)

    def make_build(self, name):
        directory = self.output / name
        (directory / "portable/ultrasound-player").mkdir(parents=True)
        (directory / "source.json").write_text("{}")
        return directory

    def refresh(self, *, fail=False, snapshot_error=None, digest="seal", worked_overlay=None):
        manifest = {"reviews": [], "preview": {"revision": "fixture", "modifiedInputs": [], "checkpoint": {}}}
        original_run = build.subprocess.run

        def run(command, **kwargs):
            if command[0] == "/bin/cp":
                return original_run(command, **kwargs)
            if command[2] == "export":
                player = Path(command[-1]) / "ultrasound-player"
                player.mkdir(parents=True)
                (player / "index.html").write_text("pristine")
                self.commands.append("export")
            elif command[2] == "verify":
                self.commands.append("verify")
            elif fail:
                raise OSError("Browser verification failed")

        def assemble(player, *_):
            index = player / "index.html"
            if index.read_text() != "pristine":
                raise build.InvalidPortablePlayer("Corrupt fixture")
            if snapshot_error is not None:
                raise snapshot_error
            index.write_text("Workbench changes")
            (player / "development").mkdir()
            return manifest

        with (
            patch.object(build, "sys", SimpleNamespace(platform="darwin", stderr=sys.stderr)),
            patch.object(build.subprocess, "run", side_effect=run),
            patch.object(build, "assemble", side_effect=assemble),
            patch.object(build, "staging_server", return_value=nullcontext("http://test/")),
            patch.object(build, "capture_motion"),
        ):
            build.refresh(self.release, digest, self.output, worked_overlay=worked_overlay)

    def test_verified_refresh_keeps_previous_and_linked_builds(self):
        unowned = self.output / "build-unowned"
        unowned.mkdir()
        self.refresh()
        selected = self.current.resolve().parent.parent
        self.assertTrue((selected / "source.json").is_file())
        self.assertTrue(self.previous.is_dir())
        self.assertTrue(self.linked.is_dir())
        self.assertTrue(self.verification.is_dir())
        self.assertTrue(unowned.is_dir())
        self.assertFalse(self.old.exists())

        self.refresh()
        self.assertNotEqual(self.current.resolve().parent.parent, selected)
        self.assertTrue(selected.is_dir())
        self.assertFalse(self.previous.exists())
        self.assertEqual(self.commands, ["export", "verify"])

    def test_failed_refresh_leaves_current_and_older_builds(self):
        before = sorted(self.output.iterdir())
        with self.assertRaisesRegex(OSError, "Browser verification failed"):
            self.refresh(fail=True)
        self.assertEqual(sorted(self.output.iterdir()), before)
        self.assertEqual(self.current.resolve().parent.parent, self.previous)

    def test_missing_and_invalid_gallery_releases_leave_current_available(self):
        before = set(self.output.iterdir())
        for release in (self.release.with_name("missing"), self.release):
            with self.subTest(release=release), self.assertRaises(subprocess.CalledProcessError):
                build.refresh(release, "0" * 64, self.output)
            self.assertEqual(self.current.resolve().parent.parent, self.previous)
            self.assertEqual(set(self.output.iterdir()), before)

    def test_snapshot_failure_preserves_current_and_verified_cache(self):
        self.refresh()
        current = self.current.readlink()
        before = sorted(self.output.iterdir())
        cache = self.output / build.PLAYER_CACHE
        cached_player = cache / "portable/ultrasound-player/index.html"
        with self.assertRaisesRegex(ValueError, "Worked chapter fingerprints differ"):
            self.refresh(snapshot_error=ValueError("Worked chapter fingerprints differ"))
        self.assertEqual(self.current.readlink(), current)
        self.assertEqual(sorted(self.output.iterdir()), before)
        self.assertEqual(cached_player.read_text(), "pristine")
        self.assertEqual((cache / "manifest-sha256").read_text().strip(), "seal")
        self.assertEqual(self.commands, ["export", "verify"])

    def test_corrupt_cache_is_replaced_and_new_manifest_gets_a_fresh_seed(self):
        self.refresh()
        cache = self.output / build.PLAYER_CACHE
        seed = cache / "portable/ultrasound-player/index.html"
        self.assertEqual(seed.read_text(), "pristine")
        seed.write_text("corrupt")

        self.refresh()
        self.assertEqual(self.commands, ["export", "verify", "export"])
        self.assertEqual(seed.read_text(), "pristine")
        self.assertEqual((self.current / "index.html").read_text(), "Workbench changes")

        self.refresh(digest="next seal")
        self.assertEqual(self.commands[-1], "export")
        self.assertEqual((cache / "manifest-sha256").read_text().strip(), "next seal")

    def test_overlay_is_explicit_and_rejects_foreign_receipts(self):
        overlay = self.output.parent / "overlay"
        overlay.mkdir()
        routes = b"{}"
        (overlay / "routes.json").write_bytes(routes)
        receipt = overlay / "overlay-receipt.json"
        route = "/ultrasound-player/worked/tours/thyroid/thyroid-normal.html"
        receipt.write_text(json.dumps({
            "version": 1, "baselineManifestSha256": "seal", "routesSha256": sha256(routes).hexdigest(),
            "replacedRoutes": [route], "visits": [{
                "id": "thyroid-normal", "title": "Thyroid", "route": route, "chapters": [{
                    "id": "saved", "title": "Saved view", "frame": 12, "mode": "ct-raster", "exceptions": [],
                }],
            }],
        }))
        inventory = self.current / "development/asset-inventory.json"
        self.refresh()
        self.assertNotIn("workedOverlay", json.loads(inventory.read_bytes()))
        self.refresh(worked_overlay=receipt)
        coverage = json.loads(inventory.read_bytes())["workedOverlay"]
        self.assertEqual(coverage["status"], "Assembled")
        self.assertEqual(coverage["visits"][0]["chapters"][0]["url"],
                         f"http://127.0.0.1:8875{route}?chapter=saved&frame=12#exam")
        before = self.current.readlink()
        commands = list(self.commands)
        with self.assertRaisesRegex(ValueError, "different Gallery release"):
            self.refresh(digest="other", worked_overlay=receipt)
        self.assertEqual(self.current.readlink(), before)
        self.assertEqual(self.commands, commands)

        proof_dir = overlay / "verification/thyroid-normal"
        proof_dir.mkdir(parents=True)
        ct_bytes = b'{"pass":true}'
        (proof_dir / "ct-accuracy.json").write_bytes(ct_bytes)
        (overlay / "verification/verification.json").write_text(json.dumps({
            "version": 1, "status": "passed",
            "overlayReceiptSha256": sha256(receipt.read_bytes()).hexdigest(),
            "controls": 80,
            "visits": {"thyroid-normal": {"ctAccuracy": sha256(ct_bytes).hexdigest(), "timings": []}},
        }))
        self.refresh(worked_overlay=receipt)
        verified = json.loads(inventory.read_bytes())["workedOverlay"]
        self.assertEqual(verified["status"], "Verified")
        self.assertEqual(list(verified["visits"][0]["evidence"]), ["ctAccuracy"])
        (overlay / "verification/verification.json").write_text(json.dumps({
            "version": 1, "status": "passed",
            "overlayReceiptSha256": sha256(receipt.read_bytes()).hexdigest(),
            "controls": 80,
            "visits": {"thyroid-normal": {"timings": []}},
        }))
        with self.assertRaisesRegex(ValueError, "Missing Worked overlay accuracy receipt"):
            self.refresh(worked_overlay=receipt)
