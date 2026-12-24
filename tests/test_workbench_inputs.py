"""Exercise the private Workbench directory boundary with disposable files."""

import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from med_assets.artifacts import POINTER_PREFIX
from med_assets.ultrasound.qualification.inputs import OWNER
from med_assets.ultrasound.qualification.ledger import digest, encode

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench import prepare, regional_player


class WorkbenchInputsTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / "source"
        self.output = self.root / "destination"
        self.doc = OWNER / "scope-v2.json"
        (self.source / OWNER).mkdir(parents=True)
        (self.source / self.doc).write_bytes(b"{}")
        (self.source / OWNER / "rulings.ndjson").write_bytes(b"private")
        self.viewer = Path("vendor/build/example.js")
        self.asset = self.source / regional_player.VIEWER / self.viewer
        self.asset.parent.mkdir(parents=True)
        self.asset.write_bytes(b"script")
        lock = self.root / "sites/anatomy-gallery/viewer.lock.json"
        lock.parent.mkdir(parents=True)
        lock.write_bytes(
            encode(
                dict(
                    resources=[
                        dict(path=self.viewer.as_posix(), sha256=digest(b"script"), bytes=6),
                        dict(path="unrelated.js"),
                    ]
                )
            )
        )
        self.enterContext(patch.object(regional_player, "REPO", self.root))
        self.selected = self.enterContext(
            patch.object(prepare, "lesson_files", return_value={self.doc})
        )
        self.check = self.enterContext(patch.object(prepare, "validate_inputs"))

    def test_installs_only_selected_inputs_in_a_new_private_directory(self):
        self.assertEqual(prepare.prepare(self.source, self.output), 2)
        self.selected.assert_called_once_with(self.source, baseline=False)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o700)
        self.assertEqual(
            (self.output / regional_player.VIEWER / self.viewer).read_bytes(), b"script"
        )
        self.assertFalse((self.output / OWNER / "rulings.ndjson").exists())
        (self.source / self.doc).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "new output"):
            prepare.prepare(self.source, self.output)
        self.assertEqual((self.output / self.doc).read_bytes(), b"{}")

    def test_invalid_viewer_or_failed_replay_leaves_no_install(self):
        self.asset.write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            prepare.prepare(self.source, self.output)
        self.assertFalse(self.output.exists())
        self.asset.write_bytes(b"script")
        self.check.side_effect = ValueError("scope changed")
        with self.assertRaisesRegex(ValueError, "scope changed"):
            prepare.prepare(self.source, self.output)
        self.assertFalse(self.output.exists())
        self.assertEqual({p.name for p in self.root.iterdir()}, {"source", "sites"})

    def test_rejects_unresolved_and_linked_files(self):
        p = self.source / self.doc
        p.write_bytes(POINTER_PREFIX + b"v1\n")
        with self.assertRaisesRegex(ValueError, "pointer"):
            prepare.prepare(self.source, self.output)
        p.unlink()
        p.symlink_to("rulings.ndjson")
        with self.assertRaisesRegex(ValueError, "Linked"):
            prepare.prepare(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_a_hardlinked_ledger_before_copy(self):
        ledger = OWNER / "rulings.ndjson"
        os.link(self.source / ledger, self.root / "other.ndjson")
        self.selected.return_value = {ledger}
        with self.assertRaisesRegex(ValueError, "independent"):
            prepare.prepare(self.source, self.output, self.root / "baseline")
        self.assertFalse(self.output.exists())
