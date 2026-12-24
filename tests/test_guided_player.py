"""Test the data boundary without a preinstalled study or an existing server."""

import hashlib
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench.guides import __main__ as guides


class GuideLaunchTest(unittest.TestCase):
    def test_check_resolves_prepared_directories_without_serving(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for name in ("inputs", "study", "filling", "media", "build"):
                (root / name).mkdir()
            (root / "build/index.html").touch()
            app = Mock(assets={"api/session": b'{"volumetric":"checked"}'})
            with (
                patch.object(guides, "mount", return_value=app) as mount,
                patch.object(guides, "serve") as serve,
                patch.object(
                    sys,
                    "argv",
                    ["guides", "--build", str(root / "build"), "--data", str(root), "--check"],
                ),
                patch("builtins.print"),
            ):
                guides.main()
            serve.assert_not_called()
            mount.assert_called_once_with(
                *(root / name for name in ("build", "inputs", "study", "filling", "media"))
            )

    def test_empty_checkout_names_missing_inputs(self):
        with (
            TemporaryDirectory() as folder,
            patch.object(sys, "argv", ["guides", "--data", folder, "--check"]),
            patch.object(guides, "serve") as serve,
            patch("sys.stderr") as error,
            self.assertRaises(SystemExit) as failure,
        ):
            guides.main()
        self.assertEqual(failure.exception.code, 2)
        self.assertIn("Missing inputs directory", str(error.write.call_args_list))
        serve.assert_not_called()

    def test_clinical_reference_subset_is_pinned_independently_of_unused_sources(self):
        selected = {"clinical": {"kind": "clinical", "credit": "owner"}}
        pin = hashlib.sha256(
            json.dumps(selected, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        presets = [{"registration": {"reference": {"primaryClinical": "clinical"}}}]
        with TemporaryDirectory() as folder:
            catalog = Path(folder) / "references.json"
            catalog.write_text(json.dumps({"sources": {**selected, "unused": {}}}))
            self.assertEqual(guides.selected_sources(presets, catalog, pin), selected)
            selected["clinical"]["credit"] = "changed"
            catalog.write_text(json.dumps({"sources": selected}))
            with self.assertRaisesRegex(ValueError, "Changed guide reference catalog"):
                guides.selected_sources(presets, catalog, pin)
            catalog.write_text('{"sources": {}}')
            with self.assertRaisesRegex(ValueError, "Missing clinical reference"):
                guides.selected_sources(presets, catalog, pin)

    def test_standalone_mount_cannot_enable_candidate_saves(self):
        with self.assertRaisesRegex(ValueError, "read-only"):
            guides.player_assets(ROOT, ROOT, None, writable=True)
