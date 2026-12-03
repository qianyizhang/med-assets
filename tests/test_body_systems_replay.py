"""Check Body Systems replay identities and failure paths using isolated fixtures."""

import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from med_assets.body_systems_replay import DISPLAY_SIZE, verify_colon_audit, verify_scene_receipt

LESSON = Path(__file__).resolve().parents[1] / "lessons/body-systems"
sys.path.insert(0, str(LESSON))
try:
    import export_gallery
    import gallery_plan
finally:
    sys.path.pop(0)


class BodySystemsReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.folder = self.root / "renders" / "test"
        self.folder.mkdir(parents=True)
        self.input = self.root / "model.glb"
        self.input.write_bytes(b"synthetic geometry")
        digest = sha256(self.input.read_bytes()).hexdigest()
        self.geo = {"path": self.input.name, "sha256": digest}
        self.job = {
            "id": "test",
            "inputs": [self.geo],
            "views": [
                {
                    "id": "assembly",
                    "frame": 4,
                    "include": ["organ"],
                    "front": [0, -1, 0],
                    "bounds": [[0, 0, 0], [1, 2, 3]],
                }
            ],
        }
        self.images = []
        camera = 3**-0.5
        for angle, direction in (("iso", [camera, -camera, camera]), ("ortho", [0, -1, 0])):
            name = f"assembly-{angle}.png"
            b = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + pack(">II", *DISPLAY_SIZE) + angle.encode()
            (self.folder / name).write_bytes(b)
            self.images.append(
                {
                    "file": name,
                    "sha256": sha256(b).hexdigest(),
                    "direction": direction,
                    "camera": [
                        center + 15 * axis
                        for center, axis in zip((0.5, 1, 1.5), direction, strict=True)
                    ],
                }
            )
        self.record = {
            "id": "test",
            "inputs": [self.geo],
            "blender": "fixture",
            "transforms": "source world transforms; no display placement edits",
            "views": [
                {
                    "id": "assembly",
                    "frame": 4,
                    "visible": ["organ"],
                    "bounds": [[0, 0, 0], [1, 2, 3]],
                    "orthographicScale": 1.25,
                    "images": self.images,
                    "legend": [{"label": "Organ", "color": "#000000"}],
                }
            ],
        }

    def test_receipt_checks_ordered_cameras_bounds_parts_and_payloads(self):
        verify_scene_receipt(self.folder, self.job, self.record)
        cases = (
            ({"frame": 5}, "Pose frame differs"),
            ({"visible": ["other"]}, "Visible geometry differs"),
            ({"bounds": [[0, 0, 0], [1, 4, 3]]}, "Geometry or pose bounds differ"),
            ({"images": self.images[::-1]}, "Expected two ordered"),
            (
                {"images": [self.images[0] | {"direction": [0, -1, 0]}, self.images[1]]},
                "View orientation differs",
            ),
            ({"images": [self.images[0] | {"camera": [1, 2, 3]}, self.images[1]]}, "geometry fit"),
        )
        for edits, error in cases:
            changed = self.record | {"views": [self.record["views"][0] | edits]}
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                verify_scene_receipt(self.folder, self.job, changed)
        path = self.folder / self.images[0]["file"]
        path.write_bytes(path.read_bytes() + b"tampered")
        with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
            verify_scene_receipt(self.folder, self.job, self.record)
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing artifact file"):
            verify_scene_receipt(self.folder, self.job, self.record)

    def test_receipt_rejects_lateral_camera_drift(self):
        iso, ortho = self.images

        def shifted(frame, x, y):
            a, b, c = frame["camera"]
            return frame | {"camera": [a + x, b + y, c]}

        def rendered(iso, ortho):
            return self.record | {"views": [self.record["views"][0] | {"images": [iso, ortho]}]}

        drift = rendered(iso, shifted(ortho, 10_000, 0))
        with self.assertRaisesRegex(ValueError, "off-center.*assembly-ortho.png"):
            verify_scene_receipt(self.folder, self.job, drift)
        drift = rendered(shifted(iso, 10_000, 10_000), ortho)
        with self.assertRaisesRegex(ValueError, "off-center.*assembly-iso.png"):
            verify_scene_receipt(self.folder, self.job, drift)

        offset = rendered(shifted(iso, 0.1, 0.1), ortho)
        verify_scene_receipt(self.folder, self.job, offset)
        original = self.job["views"][0]
        fixed = self.job | {"views": [original | {"cameraBounds": original["bounds"]}]}
        with self.assertRaisesRegex(ValueError, "off-center.*assembly-iso.png"):
            verify_scene_receipt(self.folder, fixed, offset)

    def workshop_fixture(self):
        folder = self.root / "workshop"
        folder.mkdir()
        config = self.root / "config.json"
        config.write_text('{"assemblies": {}}')
        audit = folder / "mask-audit.json"
        audit.write_text(
            json.dumps(
                {
                    "parts": {
                        "colon": {
                            "components6": 3,
                            "voxels": 161648,
                            "componentVoxelCounts6": [122899, 38714, 35],
                            "largestComponentsMinimumVoxelCentreMm": 24.602,
                        }
                    }
                }
            )
        )
        receipt = folder / "assemblies.json"
        receipt.write_text(
            json.dumps(
                {
                    "configSha256": sha256(config.read_bytes()).hexdigest(),
                    "maskAuditSha256": sha256(audit.read_bytes()).hexdigest(),
                }
            )
        )
        return folder, config, receipt, audit

    def test_workshop_checks_original_mask_audit(self):
        folder, config, _, audit = self.workshop_fixture()
        self.assertEqual(list(gallery_plan.workshop_scenes(folder, config)), [])
        audit.unlink()
        with self.assertRaisesRegex(FileNotFoundError, "mask-audit.json"):
            list(gallery_plan.workshop_scenes(folder, config))

    def test_colon_replay_rejects_inconsistent_counts(self):
        _, _, _, path = self.workshop_fixture()
        audit = json.loads(path.read_bytes())
        verify_colon_audit(audit)
        audit["parts"]["colon"]["componentVoxelCounts6"].pop()
        with self.assertRaisesRegex(ValueError, "Invalid colon component measurements"):
            verify_colon_audit(audit)

    def test_export_reconstructs_missing_plate_files_and_keeps_historical_pins(self):
        workshop, config, workshop_receipt, workshop_audit = self.workshop_fixture()

        def identity(path):
            return SimpleNamespace(
                path=path.relative_to(self.root).as_posix(),
                sha256=sha256(path.read_bytes()).hexdigest(),
            )

        # Fresh receipts have their own exact PNG bytes, independent of the original capture.
        receipt = self.folder / "renders.json"
        receipt.write_text(json.dumps(self.record))
        original_frames = [
            SimpleNamespace(file=frame["file"], sha256="0" * 64) for frame in self.images
        ]
        pin = SimpleNamespace(**self.geo, workshop=None, bytes=self.input.stat().st_size)
        issued = b"expected WebP bytes"
        paths = [
            f"lessons/body-systems/display/test-{angle}.webp"
            for angle in ("assembly-iso", "assembly-ortho")
        ]
        index = self.root / export_gallery.DISPLAY_INDEX
        index.parent.mkdir(parents=True)
        index.write_text(
            json.dumps(
                [
                    {
                        "id": "system",
                        "plates": [
                            {
                                "id": "plate",
                                "kind": "assembly",
                                "scale": "Matched camera width · 125.0 cm in model units",
                                "legend": [["Organ", "#000000"]],
                                "frames": [
                                    {"path": name, "sourceSha256": "0" * 64} for name in paths
                                ],
                            }
                        ],
                    }
                ]
            )
        )
        stops = self.root / export_gallery.REVIEWED_STOPS
        stops.write_text(json.dumps({"displayIndexSha256": identity(index).sha256}))
        delivery = self.root / export_gallery.DELIVERY
        delivery.parent.mkdir(parents=True)
        delivery.write_text(
            json.dumps(
                {
                    "assets": [
                        {
                            "path": name,
                            "mediaType": "image/webp",
                            "bytes": len(issued),
                            "sha256": sha256(issued).hexdigest(),
                        }
                        for name in paths
                    ]
                }
            )
        )
        binds = SimpleNamespace(
            display_index_sha256=identity(index).sha256,
            inputs=[pin],
            workshop=SimpleNamespace(
                config=identity(config),
                receipt=identity(workshop_receipt),
                mask_audit=identity(workshop_audit),
            ),
            scenes={
                "test": SimpleNamespace(
                    inputs=[pin], receipt=identity(receipt), views={"assembly": original_frames}
                )
            },
            plates=[
                SimpleNamespace(
                    system="system", kind="assembly", id="plate", scene="test", view="assembly"
                )
            ],
        )
        with (
            patch.object(export_gallery, "REPO", self.root),
            patch.object(export_gallery, "WORKSHOP_CONFIG", config),
            patch.object(export_gallery, "core_scenes", return_value=[self.job]),
            patch.object(export_gallery, "workshop_scenes", return_value=()),
            patch.object(export_gallery, "read_body_systems", return_value=(binds, ())),
            patch.object(export_gallery, "encode_display_frame", return_value=issued) as encode,
        ):
            with self.assertRaisesRegex(ValueError, "original PNGs differ"):
                export_gallery.export()
            for old_frame, fresh in zip(original_frames, self.images, strict=True):
                old_frame.sha256 = fresh["sha256"]
            export_gallery.export()
            for old_frame in original_frames:
                old_frame.sha256 = "0" * 64
            out = self.root / "export"
            export_gallery.export(self.folder.parent, workshop, out)
            self.assertEqual((out / "index.json").read_bytes(), index.read_bytes())
            self.assertEqual((out / "reviewed-stops.json").read_bytes(), stops.read_bytes())
            for name in paths:
                self.assertEqual((out / Path(name).name).read_bytes(), issued)
            proof = json.loads((out / "replay-evidence.json").read_bytes())
            self.assertEqual(proof["frames"][paths[0]]["png"]["sha256"], self.images[0]["sha256"])
            self.assertEqual(proof["frames"][paths[0]]["originalPngSha256"], "0" * 64)
            with self.assertRaisesRegex(ValueError, "fresh Body Systems export directory"):
                export_gallery.export(self.folder.parent, workshop, out)

            encode.side_effect = [issued, b"not the approved WebP"]
            invalid = self.root / "invalid"
            with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
                export_gallery.export(self.folder.parent, workshop, invalid)
            self.assertFalse(invalid.exists())

            self.input.write_bytes(b"tampered geometry")
            with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
                export_gallery.export(self.folder.parent, workshop, invalid)
            self.assertFalse(invalid.exists())


if __name__ == "__main__":
    unittest.main()
