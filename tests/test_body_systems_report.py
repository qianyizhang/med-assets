"""Verify recovery when the optional same-case restore is interrupted."""

from contextlib import redirect_stderr
from functools import partial
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from med_assets.governance import encode_ledger

SURVEY = Path(__file__).resolve().parents[1] / "sites/body-systems-survey"
sys.path.insert(0, str(SURVEY))
try:
    import export_gallery
    import gallery_plan
    import report
finally:
    sys.path.pop(0)


class SameCaseRecovery(unittest.TestCase):
    def test_changed_display_export_keeps_the_delivery_ledger_canonical(self):
        with TemporaryDirectory() as directory:
            repo = Path(directory).resolve()
            gallery, source = repo / "survey", repo / "recipe"
            display = repo / "lessons/body-systems/display"
            manifest = repo / "sites/anatomy-gallery/app/src/content/assets/delivery-index.json"
            scene = gallery / "example"
            for path in (scene, source, display, manifest.parent):
                path.mkdir(parents=True)
            (source / "systems.json").write_text(json.dumps([
                {"id": "example", "name": "Example", "function": "Support", "sources": [],
                 "study": {"owner": "models/example"}},
            ]))
            revision = "a" * 40
            (source / "revision.txt").write_text(revision)
            (gallery / "index.html").write_text(
                '<section class="system" id="example"><span class="status">Reviewed</span>'
                '<p class="verdict">Verdict</p><details class="asset-detail"><p>Detail</p></details>'
                '<div class="gap"><p>Limit</p></div><figure data-plate="detail">'
                '<figcaption><strong>Matched images</strong></figcaption><div>'
                '<a class="view"><img src="example/front.png"><span>Front</span></a>'
                '<a class="view"><img src="example/back.png"><span>Back</span></a>'
                '</div></figure></section>'
            )
            receipt, frames, old_plates = [], [], []
            for view in ("front", "back"):
                png = f"approved {view} input".encode()
                sha = sha256(png).hexdigest()
                (scene / f"{view}.png").write_bytes(png)
                receipt.append({"file": f"{view}.png", "sha256": sha})
                target = display / f"example-{view}.webp"
                webp = f"approved {view} display".encode()
                target.write_bytes(webp)
                relative = target.relative_to(repo).as_posix()
                frames.append({"path": relative, "sourceSha256": sha})
                old_plates.append({"path": relative, "name": target.name, "sha256": sha256(webp).hexdigest(),
                                   "bytes": len(webp), "paths": [relative], "mediaType": "image/webp",
                                   "source": "previous revision"})
            (scene / "renders.json").write_text(json.dumps({"views": [{"images": receipt}]}))
            display_index = display / "index.json"
            display_index.write_text(json.dumps([{"plates": [{"frames": frames}]}]))
            replay = display / "replay-bindings.json"
            replay.write_text("{}")
            unrelated = {"name": "kept", "sha256": "f" * 64, "bytes": 1}
            prior = {"schemaVersion": 1, "assets": [old_plates[0], unrelated, old_plates[1]]}
            manifest.write_text(encode_ledger(prior, "assets"))
            with patch.multiple(export_gallery, REPO=repo, SOURCE=source, GALLERY=gallery, DISPLAY=display,
                                DISPLAY_INDEX=display_index, REPLAY_BINDINGS=replay,
                                replay_bindings=lambda _: "{}"):
                export_gallery.export()
            raw = manifest.read_text()
            actual = json.loads(raw)
            self.assertEqual(raw, encode_ledger(actual, "assets"))
            self.assertEqual(actual["assets"][1], unrelated)
            for entry, original in zip(actual["assets"][::2], old_plates, strict=True):
                self.assertEqual(entry["sha256"], original["sha256"])
                self.assertEqual(entry["source"], f"https://github.com/qianyizhang/med-assets/tree/{revision}/models/example")

    def test_interrupted_restore_disables_optional_gallery_and_viewer_plates(self):
        with TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "assemblies.json").write_text(json.dumps({
                "configSha256": report.digest(gallery_plan.WORKSHOP_CONFIG),
            }))
            log = io.StringIO()
            with (
                patch.object(report, "WORKSHOP_ASSEMBLIES", folder),
                patch.object(report, "workshop_scenes", partial(gallery_plan.workshop_scenes, folder)),
                redirect_stderr(log),
            ):
                jobs, plates, warning, audit = report.workshop_presentation()
            self.assertEqual(jobs, [])
            self.assertEqual(plates, {})
            self.assertIsNone(audit)
            self.assertIn("fallbacks", warning)
            self.assertIn("mask-audit.json", log.getvalue())

    def test_colon_copy_reads_measurements_and_rejects_inconsistent_counts(self):
        colon = {
            "components6": 3,
            "voxels": 161648,
            "componentVoxelCounts6": [122899, 38714, 35],
            "largestComponentsMinimumVoxelCentreMm": 24.602,
        }
        audit = {"parts": {"colon": colon}}
        self.assertIn("122,899, 38,714, 35 voxels", report.colon_gap_copy(audit))
        self.assertIn("24.602 mm", report.colon_gap_copy(audit))
        colon["componentVoxelCounts6"].pop()
        with self.assertRaisesRegex(ValueError, "Invalid colon component measurements"):
            report.colon_gap_copy(audit)

    def test_exporter_retains_an_approved_display_across_encoder_changes(self):
        with TemporaryDirectory() as temporary:
            target = Path(temporary) / "plate.webp"
            exact = b"approved bytes"
            approved = (sha256(exact).hexdigest(), len(exact))
            target.write_bytes(exact)
            with patch.object(export_gallery, "encode_webp", return_value=b"different bytes") as encode:
                self.assertEqual(export_gallery.display_bytes(target, target, approved), exact)
                encode.assert_not_called()
                target.write_bytes(b"altered bytes!")
                with self.assertRaisesRegex(ValueError, "did not reproduce the approved"):
                    export_gallery.display_bytes(target, target, approved)
                self.assertEqual(target.read_bytes(), b"altered bytes!")
            with patch.object(export_gallery, "encode_webp", return_value=exact):
                self.assertEqual(export_gallery.display_bytes(target, target, approved), exact)
