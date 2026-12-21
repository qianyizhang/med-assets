"""Only exact reference bytes and supported tissue geometry can be displayed."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from med_assets.ultrasound.protocol_specs import SPECS, ProtocolSpecs
from med_assets.ultrasound.qualification import media
from med_assets.ultrasound.qualification.ledger import digest
from med_assets.ultrasound.qualification.overlay import check_overlay, rubric_digest

SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" width="1536" height="1126"
viewBox="0 0 100 100" preserveAspectRatio="none">
<g data-landmark="wall" data-tissue="Vessel wall">
<path d="M 10 20 L 30 20 L 30 40 Z" fill="#91b6d6"/></g></svg>"""


class QualificationMediaTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name).resolve()
        self.pin = digest(b"panel")
        self.specs = Mock(spec=ProtocolSpecs)
        self.specs.primary.return_value = dict(
            title="Example",
            credit="Fixture",
            license="Test",
            sha256=digest(b"whole figure"),
            selection={"sha256": self.pin},
        )
        self.specs.companions.return_value = []
        self.specs.synthetic_bindings.return_value = []
        self.specs.sources = {"source": {"blobSha256": self.pin}}
        self.row = dict(
            archetype="direct-skin-bmode",
            purpose="Test",
            ask="Find wall",
            landmarks=["wall"],
            mustExclude=[],
            rubric={},
            references={"primaryClinical": "source"},
        )
        self.specs.authored = {"view": self.row}
        self.paths = {}

    def test_cropped_panel_pin_and_credit(self):
        def panel():
            return media.inspect(self.repo, self.repo, self.specs, "view", self.paths)[0]

        self.assertEqual(panel()["state"], "missing")
        image = self.repo / self.pin
        image.write_bytes(b"whole figure")
        self.assertEqual(panel()["state"], "stale")
        self.assertFalse(self.paths)
        image.write_bytes(b"panel")
        with patch.object(media, "decode") as decoder:
            result = panel()
            decoder.assert_called_once_with(b"panel", False)
        self.assertEqual(result["state"], "verified")
        self.assertEqual(result["credit"], "Example · Fixture · Test")
        self.assertEqual(self.paths, {self.pin: image})

    def test_overlay_depends_on_exact_rubric_and_clinical_panel(self):
        self.row["references"]["targetTissueOverlay"] = dict(
            syntheticSha256=digest(b"target"),
            sha256=digest(SVG),
            clinicalSha256=self.pin,
            rubricSha256=rubric_digest(self.row),
        )
        path = self.repo / SPECS / "targets/view.svg"
        path.parent.mkdir(parents=True)
        path.write_bytes(SVG)

        def states():
            items = media.inspect(self.repo, None, self.specs, "view", {})
            return [m["state"] for m in items]

        self.assertEqual(states(), ["offline", "offline", "verified"])
        self.row["ask"] = "Changed"
        self.assertEqual(states()[-1], "invalid")
        self.row["ask"] = "Find wall"
        self.specs.sources["source"]["blobSha256"] = digest(b"replacement")
        self.assertEqual(states()[-1], "invalid")

    def test_reject_mismatched_or_unfilled_regions(self):
        for raw in (
            SVG.replace(b"Vessel wall", b"Muscle"),
            SVG.replace(b"wall", b"lumen", 1),
            SVG.replace(b"M 10 20", b"M 10 1"),
            SVG.replace(b" Z", b""),
            SVG.replace(b"<path ", b'<path id="extra" '),
        ):
            with self.assertRaises(ValueError):
                check_overlay(raw, ["wall"])
        empty = SVG.replace(b"L 30 20 L 30 40", b"L 10 20 L 10 20")
        with self.assertRaisesRegex(ValueError, "Empty tissue"):
            media.raster_support(empty)
