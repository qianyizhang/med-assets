"""Selection and replay controls with disposable scan bytes."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from med_assets.ultrasound.protocol_specs import ProtocolSpecs
from med_assets.ultrasound.qualification import captures
from med_assets.ultrasound.qualification.ledger import digest

ROOT = Path(__file__).resolve().parents[1]


class CaptureDecoderTest(unittest.TestCase):
    def test_optional_decoder_reports_missing_pillow(self):
        missing = ModuleNotFoundError(name="PIL")
        with (
            patch.object(captures, "import_module", side_effect=missing),
            self.assertRaisesRegex(RuntimeError, "Install Pillow"),
        ):
            captures.pixels(b"no decoder")


class CaptureStoreTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.ledger = self.folder / "captures.ndjson"
        self.ledger.touch()
        fixtures = {
            row["contract"]: row["value"]
            for row in json.loads((ROOT / "packages/contracts/fixtures.json").read_bytes())
            if row["valid"]
        }
        self.settings = fixtures["VolumetricSettings"]
        manifest = fixtures["VolumetricManifest"]
        preset = manifest["presets"][0]
        spec = Mock(spec=ProtocolSpecs)
        row = fixtures["ProtocolViewFamily"]["views"][0]
        self.view = row["id"]
        self.route = row["representative"]
        spec.aliases, spec.legacy = {}, {}
        spec.authored = {self.view: row}
        spec.resolve.return_value = self.view
        spec.primary.return_value = {}
        spec.companions.return_value = []
        spec.landmark_sources.return_value = {}
        self.store = captures.CaptureStore(
            self.folder,
            digest("bundle"),
            manifest["renderer"],
            spec,
            {self.view: preset},
            {preset["regionId"]: manifest["regions"][0]},
        )
        self.expected = digest(captures.binding(spec, self.view, self.route))
        # The offline suite checks the store independently of the optional PNG decoder.
        pixels = patch.object(captures, "pixels", side_effect=digest)
        pixels.start()
        self.addCleanup(pixels.stop)

    def save(self, raw=b"first", previous=None):
        return self.store.save(self.view, self.settings, raw, previous, self.expected)

    def test_only_current_selection_can_be_replaced(self):
        first = self.save()
        self.assertEqual(self.save(), first)
        with self.assertRaisesRegex(ValueError, "Selected capture changed"):
            self.save(b"other")
        second = self.save(b"other", previous=first)
        selection = self.store.selections()[self.route]
        self.assertEqual(selection["id"], second)
        self.assertEqual(len(self.ledger.read_bytes().splitlines()), 2)
        self.assertEqual(self.store.check(selection), "current")
        (self.folder / (selection["scan"] + ".png")).write_bytes(b"changed")
        self.assertEqual(self.store.check(selection), "stale evidence")

    def test_baseline_is_immutable_and_pinned(self):
        self.save()
        self.store.ledger_pin = digest(self.ledger.read_bytes())
        with self.assertRaisesRegex(ValueError, "immutable"):
            self.save()
        self.ledger.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "ledger changed"):
            self.store.selections()

    def test_new_reference_or_renderer_invalidates_capture(self):
        self.save()
        self.store.specs.primary.return_value = {"revision": 2}
        with self.assertRaisesRegex(ValueError, "References or rubric changed"):
            self.save()
        self.store.renderer = digest("changed")
        with self.assertRaisesRegex(ValueError, "mount changed"):
            self.store.selections()

    def test_retired_routes_cannot_issue_captures(self):
        self.store.specs.aliases = {"old": self.view}
        with self.assertRaisesRegex(ValueError, "historical alias"):
            captures.binding(self.store.specs, "old", self.route)
        self.store.specs.authored[self.view]["status"] = "held"
        with self.assertRaisesRegex(ValueError, "No selectable"):
            self.save()
