"""Exercise guarded, private forks with disposable scans."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from med_assets.ultrasound.qualification.ledger import digest

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench import preview


class PreviewTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.target = self.root / ".artifacts" / "draft"
        self.source = self.root / "installed"
        self.source.mkdir()
        self.ledger = self.source / preview.LEDGER
        self.ledger.write_bytes(b"baseline")
        self.store = Mock(root=self.source, ledger_pin=digest(b"baseline"))
        raw = b"png"
        self.scan = self.source / (digest(raw) + ".png")
        self.scan.write_bytes(raw)
        self.store.selections.return_value = {"one": {"scan": digest(raw)}}
        self.store.check.return_value = "current"

    def test_independent_copy_and_no_overwrite(self):
        preview.fork(self.store, self.target)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o700)
        for source in (self.ledger, self.scan):
            dest = self.target / source.name
            self.assertEqual(dest.read_bytes(), source.read_bytes())
            self.assertFalse(dest.samefile(source))
        with self.assertRaisesRegex(ValueError, "new directory"):
            preview.fork(self.store, self.target)

    def test_stale_selection_does_not_install(self):
        self.store.check.return_value = "stale evidence"
        with self.assertRaisesRegex(ValueError, "stale"):
            preview.fork(self.store, self.target)
        self.assertFalse(self.target.exists())

    def test_reject_changed_or_linked_ledger(self):
        preview.fork(self.store, self.target)
        path = self.target / preview.LEDGER
        path.write_bytes(b"altered")
        with self.assertRaisesRegex(ValueError, "does not start"):
            preview.open_preview(self.store, self.root, self.target)
        (self.root / "link").hardlink_to(path)
        with self.assertRaisesRegex(ValueError, "independent"):
            preview.open_preview(self.store, self.root, self.target)

    def test_reject_protected_roots_and_links(self):
        inputs = self.target.parent / "inputs"
        inputs.mkdir(parents=True)
        link = self.target.parent / "link"
        link.symlink_to(self.source, target_is_directory=True)
        for path in (
            self.source,
            self.target.parent,
            self.target.parent / "ultrasound-workbench" / "other",
            inputs / "draft",
            link / "preview",
        ):
            with self.subTest(path=path), self.assertRaises(ValueError):
                preview.preview_path(self.root, path, inputs, self.source)
