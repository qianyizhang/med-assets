"""The two Mac launchers must never silently switch studies."""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench import launch


class LaunchTest(unittest.TestCase):
    def test_check_does_not_listen_or_open_a_browser(self):
        app = Mock(assets={"api/session": b'{"volumetric":"checked"}'})
        with (
            patch.object(launch, "prepare", return_value=(app, "#/qualification")) as prepare,
            patch.object(launch, "serve") as serve,
            patch.object(sys, "argv", ["launch", "--check", "--data", str(ROOT)]),
            patch("builtins.print"),
        ):
            launch.main()
        prepare.assert_called_once_with(ROOT, False)
        serve.assert_not_called()

    def test_explicit_preview_port(self):
        app = Mock()
        with (
            patch.object(launch, "prepare", return_value=(app, "#/volumetric")),
            patch.object(launch, "serve") as serve,
            patch.object(sys, "argv", ["launch", "--combined", "--no-open", "--port", "58026"]),
        ):
            launch.main()
        serve.assert_called_once_with(app, 58026, route="#/volumetric", open_browser=False)
        with (
            patch.object(launch, "prepare") as prepare,
            patch.object(sys, "argv", ["launch", "--port", "65536"]),
            patch("sys.stderr"),
            self.assertRaises(SystemExit),
        ):
            launch.main()
        prepare.assert_not_called()

    def test_unregistered_study_is_rejected_before_opening(self):
        with (
            patch.object(launch, "RegionalBundle", return_value=Mock(digest="wrong")),
            patch.object(launch, "open_baseline") as baseline,
            self.assertRaisesRegex(ValueError, "registered combined"),
        ):
            launch.prepare(ROOT, True)
        baseline.assert_not_called()

    def test_combined_opens_four_chambers_without_baseline_proofs(self):
        pin = launch.read((ROOT / "sites/workbench/app/src/guided-studies.json").read_bytes())[
            "combined"
        ]
        volume = Mock(digest=pin, presets={launch.CHAMBER: {}})
        with (
            patch.object(launch, "RegionalBundle", return_value=volume),
            patch.object(launch, "assemble", return_value=(object(), {})) as assemble,
            patch.object(launch, "qualify", return_value={}),
            patch.object(launch.Workbench, "mount"),
        ):
            _, route = launch.prepare(ROOT, True)
        self.assertEqual(route, "#/volumetric?view=pregnancy-mid-normal--four-chamber")
        self.assertEqual(assemble.call_args.args[1], ROOT / "scanner/inputs")
        self.assertEqual(assemble.call_args.args[2:], (None, None))
