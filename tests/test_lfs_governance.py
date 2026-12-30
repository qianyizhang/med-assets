"""Verify Model A Git LFS policy enforcement and failure paths."""
import importlib.util
import json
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


verify = load_tool("verify")


def write_policy(root, policy):
    target = root / "transport/lfs-policy.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(policy, indent=2) + "\n")


class LfsPolicyTests(unittest.TestCase):
    def test_repository_lfs_pointers_satisfy_policy(self):
        pointers = verify.index_pointers(ROOT)
        zips, large = verify.validate_lfs_policy(ROOT, pointers)
        self.assertEqual(zips, 0)
        self.assertGreaterEqual(large, 1)
        with self.assertRaisesRegex(ValueError, "Disallowed LFS archive"):
            verify.validate_lfs_policy(ROOT, {**pointers, "example.zip": ("a" * 64, 500)})

    def test_rejects_unexempted_zip_in_lfs(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_policy(
                root,
                {
                    "schemaVersion": 1,
                    "maxBytes": 1000,
                    "disallowedExtensions": [".zip"],
                    "exemptZipPaths": {},
                    "exemptLargePaths": {},
                },
            )
            with self.assertRaisesRegex(ValueError, "Disallowed LFS archive"):
                verify.validate_lfs_policy(root, {"experiments/pack.zip": ("a" * 64, 500)})

    def test_rejects_unexempted_large_file_in_lfs(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_policy(
                root,
                {
                    "schemaVersion": 1,
                    "maxBytes": 1000,
                    "disallowedExtensions": [".zip"],
                    "exemptZipPaths": {},
                    "exemptLargePaths": {},
                },
            )
            with self.assertRaisesRegex(ValueError, "LFS payload >= 1000 bytes"):
                verify.validate_lfs_policy(root, {"models/big/export.glb": ("a" * 64, 1500)})

    def test_rejects_exempted_large_file_growth(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_policy(
                root,
                {
                    "schemaVersion": 1,
                    "maxBytes": 1000,
                    "disallowedExtensions": [".zip"],
                    "exemptZipPaths": {},
                    "exemptLargePaths": {
                        "models/big/export.glb": {"maxBytes": 1500, "reason": "Legacy active export."}
                    },
                },
            )
            with self.assertRaisesRegex(ValueError, "LFS payload >= 1000 bytes"):
                verify.validate_lfs_policy(root, {"models/big/export.glb": ("a" * 64, 1501)})

    def test_rejects_stale_exemptions(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_policy(
                root,
                {
                    "schemaVersion": 1,
                    "maxBytes": 1000,
                    "disallowedExtensions": [".zip"],
                    "exemptZipPaths": {"retired/old.zip": "Retired archive."},
                    "exemptLargePaths": {},
                },
            )
            self.assertEqual(
                verify.validate_lfs_policy(root, {"retired/old.zip": ("a" * 64, 500)}),
                (1, 0),
            )
            with self.assertRaisesRegex(ValueError, "Stale exemptZipPaths"):
                verify.validate_lfs_policy(root, {})

            write_policy(
                root,
                {
                    "schemaVersion": 1,
                    "maxBytes": 1000,
                    "disallowedExtensions": [".zip"],
                    "exemptZipPaths": {},
                    "exemptLargePaths": {
                        "models/shrunk.glb": {"maxBytes": 2000, "reason": "No longer >= maxBytes."}
                    },
                },
            )
            with self.assertRaisesRegex(ValueError, "Stale exemptLargePaths"):
                verify.validate_lfs_policy(root, {"models/shrunk.glb": ("a" * 64, 500)})


if __name__ == "__main__":
    unittest.main()
