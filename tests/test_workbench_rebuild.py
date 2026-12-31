"""A rebuild must generate the issued frames without feeding them into Scanner."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]), *sys.path]):
    from sites.workbench import rebuild


class RebuildTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / "source"
        self.dest = self.root / "candidate"
        self.source.mkdir()

    def test_reject_changed_recipe_before_build_or_overwrite(self):
        (self.source / "recipe.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "recipe"):
            rebuild.run(self.source, self.dest)
        self.assertFalse(self.dest.exists())
        for target in [self.source / "new", self.source, self.root]:
            with self.assertRaisesRegex(ValueError, "fresh"):
                rebuild.run(self.source, target)
        self.assertEqual((self.source / "recipe.json").read_bytes(), b"{}")

    def test_empty_slots_and_comparison_images_stay_out_of_renderer(self):
        field, prior, frame = "arm/main.bin", "arm/prior/p.png", "arm/fidelity-captures/p.png"
        fields = {field: {"bytes": 1, "sha256": rebuild.digest(b"x")}}
        claims = dict(fields)
        claims[prior] = {"bytes": 1, "sha256": rebuild.digest(b"y")}
        claims[frame] = {"sha256": None, "bytes": None}
        recipe = {"regions": [{"id": "arm", "payloads": claims}]}
        raw = rebuild.pretty(recipe)
        rebuild.write(self.source, "recipe.json", raw)
        rebuild.write(self.source, "study/" + field, b"x")
        with patch.object(rebuild, "RECIPE", rebuild.digest(raw)):
            self.assertEqual(rebuild.prepare(self.source, self.dest), recipe)
        draft = rebuild.read((self.dest / "study/manifest.json").read_bytes())
        self.assertEqual(draft["regions"][0]["payloads"], fields)
        self.assertFalse(list(self.dest.rglob("*.png")))

    def test_reject_cross_study_incomplete_or_changed_capture(self):
        scans = self.root / "frames"
        scans.mkdir()
        receipt = dict(
            bundle="draft", renderer=rebuild.SELECTION["renderer"], captures={"p": "pin"}
        )
        (scans / "p.png").write_bytes(b"changed")
        with patch.object(rebuild, "RegionalBundle") as bundle:
            bundle.return_value.digest = "draft"
            bundle.return_value.presets = {"p": {}}
            for change, error in [
                ({"bundle": "other"}, "every saved preset"),
                ({"renderer": "other"}, "every saved preset"),
                ({"captures": {}}, "every saved preset"),
                ({}, "Changed browser frame"),
            ]:
                (scans / "browser.json").write_bytes(rebuild.pretty(receipt | change))
                with self.assertRaisesRegex(ValueError, error):
                    rebuild.seal(
                        {"regions": [], "presets": [{"id": "p"}]}, self.source, self.dest, scans
                    )
        self.assertFalse(self.dest.exists())
