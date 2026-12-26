"""Public rebuilds may reuse verified data, never an old frontend or a private tree."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench.delivery import pages
    from sites.workbench.delivery.packs import canonical, digest


class PagesDelivery(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.lock = {"study": "approved"}
        self.package = self.root / "public"
        self.output = self.root / "out"
        self.pack = "packs/" + digest(b"scan") + ".bin"
        self.media = "media/" + digest(b"comparison") + ".png"
        self.data = {
            self.pack: b"scan",
            self.media: b"comparison",
            "release.json": canonical({"candidate": self.lock}),
        }
        for name, raw in self.data.items():
            path = self.package / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(raw)
        self.inventory = {name: digest(raw) for name, raw in self.data.items()}
        self.inventory["index.html"] = digest(b"retired frontend")
        self.pin()

    def pin(self):
        raw = canonical(self.inventory)
        (self.package / "inventory.json").write_bytes(raw)
        self.enterContext(patch.object(pages, "INVENTORY", digest(raw)))

    def test_only_selected_data_survives(self):
        (self.package / "index.html").write_bytes(b"obsolete")
        (self.package / "media" / "private.png").write_bytes(b"not selected")
        self.assertEqual(pages.public_inputs(self.package, self.lock), self.data)
        with self.assertRaisesRegex(ValueError, "approved selection"):
            pages.public_inputs(self.package, {"study": "other"})

    def test_reject_unreviewed_inventory_before_network_or_output(self):
        (self.package / "inventory.json").write_bytes(b"{}")
        with patch.object(pages, "fetch_viewer") as fetch, self.assertRaisesRegex(
            ValueError, "reviewed public inventory"
        ):
            pages.build(self.package, self.output)
        fetch.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_reject_missing_changed_linked_and_unexpected_inputs(self):
        path = self.package / self.pack
        path.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "Changed public input"):
            pages.public_inputs(self.package, self.lock)
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            pages.public_inputs(self.package, self.lock)
        path.symlink_to(self.package / self.media)
        with self.assertRaisesRegex(ValueError, "Linked"):
            pages.public_inputs(self.package, self.lock)
        del self.inventory[self.pack]
        self.inventory["packs/../private.bin"] = digest(b"scan")
        self.pin()
        with self.assertRaisesRegex(ValueError, "Invalid public input"):
            pages.public_inputs(self.package, self.lock)

    def test_never_overwrite_inputs_or_prior_site(self):
        for destination in (self.package, self.package / "build", self.root):
            with self.assertRaisesRegex(ValueError, "fresh output"):
                pages.build(self.package, destination)
