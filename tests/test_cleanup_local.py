"""Verify read-only local hygiene reporting in tools/cleanup_local.py."""

import importlib.util
import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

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
    def test_linked_scratch_root_stops_the_audit(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".artifacts").symlink_to(root, target_is_directory=True)
            with patch.object(cleanup_local, "ROOT", root), patch("sys.stderr") as error:
                with self.assertRaises(SystemExit) as failure:
                    cleanup_local.main(["--json"])
                self.assertEqual(failure.exception.code, 2)
                self.assertIn("linked root", str(error.write.call_args_list))

    def test_recent_nested_bytes_override_old_directory_age(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            trial = root / ".artifacts/trial"
            trial.mkdir(parents=True)
            blob = trial / "blob"
            blob.write_bytes(b"first")
            now = blob.stat().st_mtime
            os.utime(trial, (1, 1))
            report = cleanup_local.collect_report(root, now=now)
            self.assertEqual(report["artifacts"]["agedCount"], 0)
            self.assertEqual(report["artifacts"]["entries"][0]["ageDays"], 0)

    def test_inode_counting_across_entries_roots_and_external_links(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            scratch = root / ".artifacts"
            gallery = root / "sites/anatomy-gallery/.local"
            gallery.mkdir(parents=True)
            scratch.mkdir()
            blob = scratch / "original"
            blob.write_bytes(b"x" * 4096)
            os.link(blob, scratch / "alias")
            report = cleanup_local.collect_report(root, min_age_days=0)
            self.assertEqual(report["artifacts"]["totalBytes"], 4096)
            self.assertEqual(report["artifacts"]["agedBytes"], 4096)
            self.assertEqual(
                report["artifacts"]["estimatedReclaimableBytes"], blob.stat().st_blocks * 512
            )
            os.link(blob, gallery / "retained-copy")
            os.link(blob, root / "outside")
            report = cleanup_local.collect_report(root, min_age_days=0)
            self.assertEqual(report["totalBytes"], 4096)
            for key in ("artifacts", "galleryLocal"):
                self.assertEqual(report[key]["estimatedReclaimableBytes"], 0)
            self.assertEqual((root / "outside").read_bytes(), b"x" * 4096)

    def test_known_references_and_symlink_targets_are_held(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            env = {
                k: v
                for k, v in os.environ.items()
                if k not in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE")
            }
            with patch.dict(os.environ, env, clear=True):
                subprocess.run(["git", "init", "-q"], cwd=root, check=True)
                scratch = root / ".artifacts"
                (scratch / "review").mkdir(parents=True)
                (scratch / "review-old").mkdir()
                (scratch / "review-old/internal").symlink_to("other")
                (scratch / "mounted").mkdir()
                (scratch / "checkout").mkdir()
                (scratch / "checkout/.git").touch()
                (scratch / "rollback").mkdir()
                receipt = root / ".local/ultrasound/recovery/README.md"
                receipt.parent.mkdir(parents=True)
                receipt.write_text("Preserve `.artifacts/rollback/backup.zip`")
                (scratch / "current").symlink_to("mounted", target_is_directory=True)
                (root / "README.md").write_text("[evidence](.artifacts/review/scan.png)\n")
                subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
                report = cleanup_local.collect_report(root, min_age_days=0)
            rows = {r["name"]: r for r in report["artifacts"]["entries"]}
            self.assertEqual(rows["review"]["references"], ["README.md"])
            self.assertFalse(rows["review-old"]["protected"])
            for name in ("review", "current", "mounted", "checkout", "rollback"):
                self.assertTrue(rows[name]["protected"])
            self.assertEqual(report["artifacts"]["agedCount"], 1)
            self.assertTrue((scratch / "current").is_symlink())

    def test_collect_report_classifies_age_and_protected_builds_without_deleting(self):
        with TemporaryDirectory() as tmp:
            repo = Path(tmp)
            now = 1_700_000_000.0

            old_art = repo / ".artifacts/old-trial"
            old_art.mkdir(parents=True)
            (old_art / "blob.bin").write_bytes(b"x" * 2048)
            os.utime(old_art / "blob.bin", (now - 20 * 86400, now - 20 * 86400))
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
