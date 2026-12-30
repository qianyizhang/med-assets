"""Verify that archived ultrasound reviews preserve exact evidence bindings."""

import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.ultrasound import validate_reviews
from med_assets.ultrasound.review_archives import (
    COLLECTIONS,
    REVIEW_CACHE,
    REVIEW_ROOT,
    ReviewArchives,
)


class ReviewArchivesTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name).resolve()
        self.package = self.repo / REVIEW_ROOT / "fixture"
        self.package.mkdir(parents=True)
        self.review = self.package / "reviews.json"
        self.witness = self.package / "witness.webp"
        self.path = self.witness.relative_to(self.repo).as_posix()
        self.raw = b"exact archived witness fixture"
        self.sha = sha256(self.raw).hexdigest()
        self.claim = {"bytes": len(self.raw), "sha256": self.sha, "role": "payload"}
        self.witnesses = {self.path: self.claim}
        self.cache = self.repo / REVIEW_CACHE / self.path
        self.stage = self.repo / "stage"
        self.stage.mkdir()
        self.manifest = self.repo / "transport/example-members.json"
        self.manifest.parent.mkdir()
        self.catalog = self.repo / COLLECTIONS
        self.entry = {
            "file": "example.zip", "sha256": "a" * 64, "bytes": 4096,
            "key": f"library/med-assets/collections/{'a' * 64}--example.zip",
            "payloads": 1, "payloadBytes": len(self.raw), "role": "ultrasound-review",
        }
        self.document = {
            "version": 1,
            "records": [{
                "meshSha256": "a" * 64, "source": "sweep",
                "case": "example", "part": "example", "task": "Example review",
                "revision": "example", "rubric": "example", "reviewer": "reviewer",
                "reviewedOn": "2026-12-02", "comparison": {"candidate": "asset-reviews/fixture/witness.webp"},
            }],
            "evidenceSha256": {self.witness.name: self.sha},
        }
        self.review.write_text(json.dumps(self.document))
        self.write_catalog()

    def write_catalog(self):
        raw = json.dumps(self.witnesses).encode()
        self.manifest.write_bytes(raw)
        self.entry["membersManifest"] = {
            "path": self.manifest.relative_to(self.repo).as_posix(),
            "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
        }
        self.catalog.write_text(json.dumps({"example": self.entry}))

    def read_review(self):
        return validate_reviews(self.review, archives=ReviewArchives.read(self.repo))

    def test_library_figure_preserves_identity_without_hiding_local_changes(self):
        archives = ReviewArchives.read(self.repo)
        identity = self.sha, len(self.raw)
        self.assertEqual(archives.figure_identity(self.path, self.sha), identity)
        with self.assertRaisesRegex(ValueError, "unpinned archived review witness"):
            archives.figure_identity(self.path, "0" * 64)
        self.witness.write_bytes(self.raw)
        self.assertEqual(archives.figure_identity(self.path, self.sha), identity)
        self.witness.write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "Changed Library figure"):
            archives.figure_identity(self.path, self.sha)

    def test_absent_witness_keeps_review_and_cache_recovers_same_route(self):
        archives = ReviewArchives.read(self.repo)
        self.assertEqual(self.read_review(), self.document)
        with self.assertRaisesRegex(ValueError, "Restore archived review collection example"):
            archives.materialize(self.package, self.stage, self.document["evidenceSha256"])
        self.cache.parent.mkdir(parents=True)
        self.cache.write_bytes(self.raw)
        archives.materialize(self.package, self.stage, self.document["evidenceSha256"])
        archives.materialize(self.package, self.stage, self.document["evidenceSha256"])
        self.assertEqual((self.stage / self.witness.name).read_bytes(), self.raw)
        self.assertFalse(self.witness.exists())

    def test_wrong_local_bytes_and_links_cannot_use_archive_fallback(self):
        self.witness.write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "unpinned archived review witness"):
            self.read_review()
        self.witness.write_bytes(b"x" * len(self.raw))
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            self.read_review()
        self.witness.unlink()
        self.witness.symlink_to(self.manifest)
        with self.assertRaisesRegex(ValueError, "Missing or unbound"):
            self.read_review()

    def test_corrupt_cache_and_unhydrated_pointer_cannot_materialize(self):
        archives = ReviewArchives.read(self.repo)
        self.cache.parent.mkdir(parents=True)
        self.cache.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            archives.materialize(self.package, self.stage, self.document["evidenceSha256"])
        self.cache.write_bytes(b"version https://git-lfs.github.com/spec/v1\n")
        with self.assertRaisesRegex(ValueError, "Unhydrated archived review witness"):
            archives.materialize(self.package, self.stage, self.document["evidenceSha256"])
        self.assertFalse((self.stage / self.witness.name).exists())

    def test_member_pin_and_catalog_zip_identity_are_required(self):
        self.manifest.write_text("{}")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.read_review()
        self.entry["key"] = self.entry["key"].replace("a" * 64, "b" * 64)
        self.write_catalog()
        with self.assertRaisesRegex(ValueError, "Invalid recovery collection ZIP identity"):
            self.read_review()
        self.catalog.write_text("{}")
        with self.assertRaisesRegex(ValueError, "unpinned archived review witness"):
            self.read_review()

    def test_valid_archive_name_cannot_override_review_digest(self):
        self.witnesses[self.path]["sha256"] = "b" * 64
        self.write_catalog()
        with self.assertRaisesRegex(ValueError, "unpinned archived review witness"):
            self.read_review()

    def test_catalog_collection_name_cannot_contain_traversal(self):
        name = "../example"
        entry = {**self.entry, "file": name + ".zip",
                 "key": f"library/med-assets/collections/{'a' * 64}--{name}.zip"}
        self.catalog.write_text(json.dumps({name: entry}))
        with self.assertRaisesRegex(ValueError, "Invalid recovery collection ID"):
            self.read_review()

    def test_retired_member_is_not_mounted_even_if_cached(self):
        self.cache.parent.mkdir(parents=True)
        self.cache.write_bytes(self.raw)
        self.review.unlink()
        archives = ReviewArchives.read(self.repo)
        archives.materialize(self.package, self.stage, {})
        self.assertFalse(list(self.stage.iterdir()))

    def test_member_outside_review_scope_is_refused(self):
        self.witnesses = {"another/owner/witness.webp": self.claim}
        self.write_catalog()
        with self.assertRaisesRegex(ValueError, "Outside the archived review image scope"):
            self.read_review()
