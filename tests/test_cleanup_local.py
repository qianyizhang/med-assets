"""Verify read-only local hygiene reporting in tools/cleanup_local.py."""
import importlib.util
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def load_tool(name: str):
    path = ROOT / "tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"tool_{name}", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cleanup_local = load_tool("cleanup_local")


class CleanupLocalTests(unittest.TestCase):
    def test_collect_report_classifies_age_and_protected_builds_without_deleting(self):
        with TemporaryDirectory() as tmp:
            repo = Path(tmp)
            now = 1_700_000_000.0

            old_art = repo / ".artifacts/old-trial"
            old_art.mkdir(parents=True)
            (old_art / "blob.bin").write_bytes(b"x" * 2048)
            os.utime(old_art, (now - 20 * 86400, now - 20 * 86400))

            new_art = repo / ".artifacts/recent-trial"
            new_art.mkdir(parents=True)
            (new_art / "blob.bin").write_bytes(b"y" * 512)
            os.utime(new_art, (now - 2 * 86400, now - 2 * 86400))

            recovery_cache = repo / ".artifacts/recovery-cache"
            recovery_cache.mkdir()
            os.utime(recovery_cache, (now - 20 * 86400, now - 20 * 86400))
            (repo / "sites/anatomy-gallery/.local/recovery").mkdir(parents=True)

            keep_build = repo / "sites/anatomy-gallery/.local/app"
            keep_build.mkdir(parents=True)
            (keep_build / "bundle.js").write_bytes(b"a" * 1024)

            old_build = repo / "sites/anatomy-gallery/.local/superseded"
            old_build.mkdir(parents=True)
            (old_build / "bundle.js").write_bytes(b"b" * 4096)

            report = cleanup_local.collect_report(repo, min_age_days=14.0, now=now)
            self.assertEqual(report["mode"], "dry-run")
            self.assertEqual(report["artifacts"]["count"], 3)
            self.assertEqual(report["artifacts"]["totalBytes"], 2560)
            self.assertEqual(report["artifacts"]["agedCount"], 1)
            self.assertEqual(report["artifacts"]["agedBytes"], 2048)

            self.assertEqual(report["galleryLocal"]["count"], 3)
            self.assertEqual(report["galleryLocal"]["unprotectedCount"], 1)
            self.assertEqual(report["galleryLocal"]["unprotectedBytes"], 4096)

            text = cleanup_local.render_text(report, top=5)
            self.assertIn(".artifacts/old-trial", text)
            self.assertIn("sites/anatomy-gallery/.local/superseded", text)
            self.assertTrue((old_art / "blob.bin").exists())
            self.assertTrue((old_build / "bundle.js").exists())


if __name__ == "__main__":
    unittest.main()
