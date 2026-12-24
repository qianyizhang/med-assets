"""A failed private restore must leave unrelated files and the destination alone."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]), *sys.path]):
    from sites.workbench import recovery


class RecoveryTest(unittest.TestCase):
    def test_digest_unsafe_members_and_partial_installs(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            archive, target = root / "input.zip", root / "v1"
            with ZipFile(archive, "x") as data:
                data.writestr("study/test", b"test")
                data.writestr("../escaped", b"bad")
            with self.assertRaisesRegex(ValueError, "digest"):
                recovery.restore(archive, "0" * 64, target)
            with self.assertRaisesRegex(ValueError, "relative"):
                recovery.restore(archive, recovery.checksum(archive), target)
            self.assertFalse(target.exists())
            self.assertFalse((root / "escaped").exists())
            target.mkdir()
            with self.assertRaisesRegex(ValueError, "new directory"):
                recovery.restore(archive, recovery.checksum(archive), target)
