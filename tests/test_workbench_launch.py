"""Verify that Scanner cannot silently switch away from the Guides selection."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench import launch, regional_player


class ScannerTest(unittest.TestCase):
    def test_quiet_player_keeps_rejections_and_server_errors(self):
        handler = object.__new__(regional_player.PlayerHandler)
        handler.requestline = "GET /api/session HTTP/1.1"
        with patch.object(handler, "log_message") as log, patch.dict(os.environ):
            os.environ.pop("WORKBENCH_LOG_REQUESTS", None)
            handler.log_request(200)
            log.assert_called_once()
            log.reset_mock()
            os.environ["WORKBENCH_LOG_REQUESTS"] = "errors"
            handler.log_request(200)
            log.assert_not_called()
            for code in (403, 404, 409, 500):
                handler.log_request(code)
                log.assert_called_once()
                log.reset_mock()
            os.environ["WORKBENCH_LOG_REQUESTS"] = "all"
            handler.log_request(200)
            log.assert_called_once()

    def test_wrong_default_study_rejected(self):
        with (
            patch.object(regional_player, "RegionalBundle", return_value=Mock(digest="other")),
            self.assertRaisesRegex(ValueError, "registered"),
        ):
            launch.prepare(ROOT)

    def test_launch_uses_only_selected_study_and_viewer(self):
        volume = Mock(presets={launch.CHAMBER: {}})
        with (
            patch.object(launch, "selected_study", return_value=volume) as selected,
            patch.object(launch, "player_assets", return_value={}) as assets,
        ):
            app, route = launch.prepare(ROOT)
        self.assertIs(app.volume, volume)
        selected.assert_called_once_with(ROOT / "study")
        assets.assert_called_once_with(launch.APP_DIST, ROOT / "inputs" / launch.VIEWER, volume)
        self.assertEqual(route, "scanner/#/volumetric?view=" + launch.CHAMBER)

    def test_experiment_is_explicit_and_read_only(self):
        with (
            patch.object(launch, "RegionalBundle", return_value=Mock(presets={})) as bundle,
            patch.object(launch, "player_assets", return_value={}),
            patch.object(launch, "selected_study") as selected,
        ):
            app, route = launch.prepare(ROOT, ROOT / "experiment")
        self.assertIs(app.volume, bundle.return_value)
        self.assertEqual(route, "scanner/#/volumetric")
        selected.assert_not_called()

    def test_check_and_invalid_port_never_serve(self):
        with (
            patch.object(launch, "prepare", return_value=(Mock(), "#/volumetric")) as prepare,
            patch.object(launch, "serve") as serve,
            patch.object(sys, "argv", ["launch", "--check", "--data", str(ROOT)]),
            patch("builtins.print"),
        ):
            launch.main()
            prepare.assert_called_once_with(ROOT, None, launch.APP_DIST)
            with (
                patch.object(sys, "argv", ["launch", "--port", "65536"]),
                patch("sys.stderr") as errors,
                self.assertRaises(SystemExit),
            ):
                launch.main()
            self.assertIn("Port must be between 0 and 65535", str(errors.write.call_args_list))
            serve.assert_not_called()
