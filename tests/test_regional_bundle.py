"""Exercise local Workbench bundle checks without shipping scan data."""

import hashlib
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from med_assets.ultrasound.receipt import anatomy_pins

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench.regional_study import retire_comparisons
    from sites.workbench.volumetric import RegionalBundle


class RegionalBundleTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.examples = {
            item["contract"]: item["value"]
            for item in json.loads((ROOT / "packages/contracts/fixtures.json").read_bytes())
            if item["valid"]
        }
        self.manifest = self.examples["VolumetricManifest"]
        self.region = self.manifest["regions"][0]
        self.preset = self.manifest["presets"][0]
        for name in self.region["payloads"]:
            self.payload(name, b"data")

    def payload(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        self.region["payloads"][name] = dict(
            bytes=len(data), sha256=hashlib.sha256(data).hexdigest()
        )

    def load(self):
        (self.root / "manifest.json").write_text(json.dumps(self.manifest))
        return RegionalBundle(self.root)

    def test_patient_orientation(self):
        for front in ([0, 0, 1], [0, 0, 0], [0, 2, 0]):
            self.region["orientation"]["front"] = front
            with self.assertRaisesRegex(ValueError, "patient orientation"):
                self.load()

    def test_sweep_must_cover_its_region_and_preserve_the_anchor(self):
        sweep = self.region["sweeps"][0]
        self.region["sweeps"] = []
        with self.assertRaisesRegex(ValueError, "probe sweeps"):
            self.load()
        self.region["sweeps"] = [sweep, sweep]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.load()
        self.region["sweeps"] = [sweep]
        sweep["target"] = 3
        with self.assertRaisesRegex(ValueError, "sweep target"):
            self.load()
        sweep["target"] = 1
        sweep["steps"][1]["beam"] = [0, 0, 1]
        with self.assertRaisesRegex(ValueError, "saved pose"):
            self.load()

    def test_probe_sweep_rejects_stalls_jumps_and_off_grid_contacts(self):
        path = self.region["sweeps"][0]
        start = path["steps"][0]
        start["contact"] = [1, 0, 0]
        with self.assertRaisesRegex(ValueError, "outside regional grid"):
            self.load()
        start["contact"] = [0, 0, 0]
        for beam in ([0, 1, 0], [0, 0, 1]):
            start["beam"] = beam
            with self.assertRaisesRegex(ValueError, "Discontinuous"):
                self.load()

    def test_legacy_mount_preserves_manifest(self):
        self.manifest = self.examples["LegacyVolumetricManifest"]
        self.manifest["regions"][0]["payloads"] = self.region["payloads"]
        self.assertEqual(self.load().manifest, self.manifest)
        self.manifest["schemaVersion"] = 2
        with self.assertRaises(ValueError):
            self.load()

    def test_recheck_on_read(self):
        bundle = self.load()
        self.assertEqual(bundle.read("skin.mesh"), b"data")
        (self.root / "skin.mesh").write_bytes(b"edit")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            bundle.read("skin.mesh")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.load()

    def test_reject_unhydrated_and_unlisted_files(self):
        bundle = self.load()
        (self.root / "other.mesh").write_bytes(b"data")
        with self.assertRaises(KeyError):
            bundle.read("other.mesh")
        with self.assertRaises(ValueError):
            bundle.read("../skin.mesh")
        self.payload("skin.mesh", b"version https://git-lfs.github.com/spec/v1\n")
        with self.assertRaisesRegex(ValueError, "LFS pointer"):
            self.load()

    def test_grid_and_inventory(self):
        self.region["dims"][0] = 2
        with self.assertRaisesRegex(ValueError, "volume binding"):
            self.load()
        self.region["dims"][0] = 1
        self.payload("unused.mesh", b"data")
        with self.assertRaisesRegex(ValueError, "inventory"):
            self.load()

    def test_fidelity_frame(self):
        detail = self.examples["AnatomicalDetail"]
        self.region["details"] = [detail]
        self.payload(detail["path"], b"compressed")
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            self.load()
        self.manifest["fidelity"] = 3
        self.load()
        detail["axes"][1] = detail["axes"][0]
        with self.assertRaisesRegex(ValueError, "detail frame"):
            self.load()

    def test_preset_selection_and_pose(self):
        self.preset["variantId"] = "absent"
        with self.assertRaisesRegex(ValueError, "variantId"):
            self.load()
        del self.preset["variantId"]
        self.preset["pose"]["width"] = self.preset["pose"]["beam"]
        with self.assertRaisesRegex(ValueError, "orthonormal"):
            self.load()

    def test_pins_follow_selected_anatomy(self):
        settings = dict(variantId="side", patchId="lesion")
        self.region["variants"] = [
            dict(id="side", volumeStem="side.usvol", skinMeshes=["side.mesh"])
        ]
        self.region["patches"] = [dict(id="lesion", stem="lesion.patch")]
        names = [
            "side.usvol.bin",
            "side.usvol.json",
            "side.mesh",
            "lesion.patch.bin",
            "lesion.patch.json",
        ]
        for name in names:
            self.payload(name, name.encode())
        self.assertEqual(
            anatomy_pins(self.region, settings),
            {name: hashlib.sha256(name.encode()).hexdigest() for name in names},
        )
        self.region["variants"] *= 2
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            anatomy_pins(self.region, settings)


class ReviewRetirementTest(unittest.TestCase):
    def setUp(self):
        self.region = {
            "volumeStem": "live",
            "skinMeshes": ["skin"],
            "displayMeshes": [{"path": "live.mesh"}],
            "variants": [
                {
                    "id": "issued-control",
                    "volumeStem": "old",
                    "skinMeshes": ["skin"],
                    "displayMeshes": [{"path": "shared.mesh"}, {"path": "old.mesh"}],
                },
                {"id": "phase", "volumeStem": "phase", "displayMeshes": [{"path": "shared.mesh"}]},
            ],
            "payloads": dict.fromkeys(
                [
                    "old.bin",
                    "old.json",
                    "old.mesh",
                    "skin",
                    "live.mesh",
                    "shared.mesh",
                    "live.png",
                    "old.png",
                ]
            ),
        }

    def test_retirement_keeps_shared_meshes_and_saved_images(self):
        presets = [
            {"prior": {"path": "live.png"}, "reviewOpening": {"path": "old.png"}},
            {"variantId": "phase", "capture": {"path": "live.png"}},
        ]
        retire_comparisons(self.region, presets)
        self.assertEqual(
            set(self.region["payloads"]), {"live.png", "shared.mesh", "skin", "live.mesh"}
        )
        self.assertEqual([v["id"] for v in self.region["variants"]], ["phase"])
        self.assertEqual(presets, [{}, {"variantId": "phase", "capture": {"path": "live.png"}}])

    def test_a_selected_control_blocks_retirement(self):
        with self.assertRaisesRegex(ValueError, "requires the issued control"):
            retire_comparisons(self.region, [{"variantId": "issued-control"}])
