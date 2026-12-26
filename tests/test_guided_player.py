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
    from sites.workbench import regional_player
    from sites.workbench.guides import __main__ as guides


class GuideLaunchTest(unittest.TestCase):
    def test_live_check_rejects_stale_pages_assets_and_session_without_serving(self):
        assets = {
            "index.html": b"guide",
            "scanner/index.html": b"scanner",
            "assets/app.js": b"current",
            "api/session": b'{"volumetric":"checked"}',
            "refs/private.jpg": b"excluded",
        }
        live = {
            "/": b"guide",
            "/scanner/": b"scanner",
            "/assets/app.js": b"current",
            "/api/session": assets["api/session"],
        }
        with (
            TemporaryDirectory() as folder,
            patch.object(guides, "mount", return_value=guides.Player(assets, None)),
            patch.object(guides, "serve") as serve,
            patch.object(regional_player, "HTTPConnection") as connection,
            patch.object(
                sys,
                "argv",
                ["guides", "--data", folder, "--build", folder, "--check-live", "--port", "8123"],
            ),
            patch("builtins.print"),
        ):
            for name in ("inputs", "study", "filling", "media"):
                (Path(folder) / name).mkdir()
            (Path(folder) / "index.html").touch()
            client = connection.return_value
            response = client.getresponse.return_value
            response.status = 200
            response.read.side_effect = lambda size: live[client.request.call_args.args[1]][:size]
            guides.main()
            connection.assert_called_with("127.0.0.1", 8123, timeout=5)
            for route in live:
                with (
                    self.subTest(route=route),
                    patch.dict(live, {route: live[route] + b"!"}),
                    self.assertRaisesRegex(SystemExit, "2"),
                    patch("sys.stderr") as error,
                ):
                    guides.main()
                self.assertIn("Live Workbench mismatch", str(error.write.call_args_list))
            response.status = 302
            with self.assertRaisesRegex(ValueError, "HTTP 302"):
                guides.check_live(guides.Player(assets, None), 8123)
            client.request.side_effect = ConnectionRefusedError()
            with self.assertRaisesRegex(ValueError, "Cannot check Workbench"):
                guides.check_live(guides.Player(assets, None), 8123)
            serve.assert_not_called()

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

    def test_illustrations_are_optional_pinned_and_scoped(self):
        with TemporaryDirectory() as folder:
            media = Path(folder)
            self.assertEqual(guides.illustrations(media, "unused"), {})
            image = b"\x89PNG\r\n\x1a\nfixture"
            pin = hashlib.sha256(image).hexdigest()
            manifest = json.dumps({"view": pin}).encode()
            path = media / "illustrations.json"
            path.write_bytes(manifest)
            expected = hashlib.sha256(manifest).hexdigest()
            selection = guides.illustrations(media, expected)
            refs = {"view": {"image": "/refs/view.jpg"}}
            app = Mock(assets={})
            with self.assertRaisesRegex(ValueError, "matching clinical view"):
                guides.mount_illustrations(app, {}, media, selection)
            with self.assertRaisesRegex(ValueError, "Missing artifact file"):
                guides.mount_illustrations(app, refs, media, selection)
            (media / pin).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Changed guide illustration"):
                guides.mount_illustrations(app, refs, media, selection)
            self.assertEqual(app.assets, {})
            (media / pin).write_bytes(image)
            guides.mount_illustrations(app, refs, media, selection)
            self.assertEqual(refs["view"]["image"], "/refs/view.jpg")
            self.assertEqual(refs["view"]["illustration"], "/illustrations/view.png")
            self.assertEqual(app.assets, {"illustrations/view.png": image})
            path.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "Changed guide illustration selection"):
                guides.illustrations(media, expected)

    def test_standalone_mount_cannot_enable_candidate_saves(self):
        with self.assertRaisesRegex(TypeError, "writable"):
            guides.player_assets(ROOT, ROOT, None, writable=True)
