"""Offline archive plan/apply checks with real Git and archive restore in temporary fixtures."""

import contextlib
import hashlib
import io
import json
import os
import sys
import unittest
from email.message import Message
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "transport/tools"), *sys.path]):
    import archive_collection as archive
    import object_library


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class ImportedSourceTests(unittest.TestCase):
    def test_editable_originals_replay_from_the_imported_identity(self):
        from med_assets.gallery_recovery import replay_claim

        originals = archive.parse_import_paths((ROOT / archive.IMPORTS).read_bytes())
        for name, digest in originals.items():
            if name.endswith(".blend"):
                with self.subTest(path=name):
                    claim = replay_claim(ROOT, name)
                    self.assertIn("collection", claim)
                    self.assertEqual(claim["sha256"], digest)


class Reply(io.BytesIO):
    def __init__(self, data, status=200):
        super().__init__(data)
        self.status = status
        self.headers = Message()


class OfflineLibrary:
    def __init__(self):
        self.objects = {}
        self.requests = []
        self.upload_errors = []
        self.download_errors = []
        self.bad_download = False
        self.bad_received_key = False

    def open(self, request, *, timeout):
        parsed = urlsplit(request.full_url)
        assert parsed.netloc == urlsplit(object_library.ORIGIN).netloc
        query = parse_qs(parsed.query)
        headers = {key.lower(): value for key, value in request.header_items()}
        method = request.get_method()
        self.requests.append((method, parsed.path, query, headers))
        assert "origin" not in headers
        if method == "GET":
            assert parsed.path == "/download" and "x-upload-password" not in headers
            if self.download_errors:
                self.error(request, *self.download_errors.pop(0))
            key = query["key"][0]
            if key not in self.objects:
                self.error(request, 404)
            return Reply(b"corrupt" if self.bad_download else self.objects[key])
        assert method == "POST" and parsed.path == "/api/upload"
        assert query["folder"] == ["med-assets/collections"]
        assert headers["x-upload-password"] == "test-only-password"
        assert headers["x-content-sha256"] == sha(request.data)
        assert headers["content-length"] == str(len(request.data))
        assert headers["content-type"] == "application/octet-stream"
        if self.upload_errors:
            self.error(request, *self.upload_errors.pop(0))
        key = "library/med-assets/collections/" + f"{sha(request.data)}--{query['name'][0]}"
        self.objects[key] = request.data
        return Reply(json.dumps({"key": "wrong/key" if self.bad_received_key else key}).encode(), 201)

    def error(self, request, status, kind="application/json", retry_after=None):
        headers = Message()
        headers["Content-Type"] = kind
        if retry_after is not None:
            headers["Retry-After"] = str(retry_after)
        raise HTTPError(request.full_url, status, "simulated error", headers, io.BytesIO())

    @property
    def posts(self):
        return [row for row in self.requests if row[0] == "POST"]


class ArchiveCollectionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name).resolve()
        env = patch.dict(os.environ, {"OBJECT_LIBRARY_UPLOAD_PASSWORD": "test-only-password"})
        env.start()
        self.addCleanup(env.stop)
        for name in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE"):
            os.environ.pop(name, None)
        archive.git(self.repo, "init", "-q")
        self.catalog = self.repo / archive.ARCHIVES
        self.put(".gitignore", b".artifacts/\n")
        self.put(".gitattributes", b"*.lfs filter=lfs -text\n")
        self.put(str(archive.ARCHIVES), b"{}\n")
        for control in archive.DELIVERY_DOCUMENTS:
            self.put(str(control), b'{"assets": []}\n')
        self.put(str(archive.ACQUIRED_REFERENCES), b"{}\n")
        self.put(str(archive.CARDIAC_REFERENCES),
                 b'{"cine": {}, "bse": {"license": "CC BY-NC-ND 4.0"}}\n')
        self.put(str(archive.CAROTID_REFERENCES), b"{}\n")
        self.put(str(archive.ORGANS_REVIEW), b'{"records": [], "evidenceSha256": {}}\n')
        for control in archive.RESEARCH_REFERENCES:
            self.put(str(control), b"{}\n")
        self.put(str(archive.GREAT_VESSEL_SOURCES), b'{"sources": {}}\n')
        self.original_catalog = self.catalog.read_bytes()
        self.put(str(archive.IMPORTS), (sha(b"original") + "  kept/original.txt\n").encode())
        self.put("kept/original.txt", b"original")
        self.put("reviewed.txt", b"Public rights for the test fixture.\n")
        self.put("sources/first.txt", b"alpha" * 90)
        self.put("sources/second.lfs", self.pointer(b"native bytes"))
        self.put("sources/third.txt", b"gamma")
        (self.repo / "sources/second.lfs").write_bytes(b"native bytes")
        self.commit()
        self.files = ["sources/first.txt", "sources/second.lfs", "sources/third.txt"]
        self.output = self.repo / ".artifacts/r2-backup-plans/review-fixture"
        self.fake = OfflineLibrary()
        opener = patch.object(object_library, "build_opener", return_value=self.fake)
        self.opener = opener.start()
        self.addCleanup(opener.stop)
        retained = patch.object(archive, "retained_report", side_effect=self.retained)
        retained.start()
        self.addCleanup(retained.stop)
        self.now, self.delays = 1_000_000, []
        clock = patch.object(object_library.time, "time", side_effect=lambda: self.now)
        sleeper = patch.object(object_library.time, "sleep", side_effect=self.sleep)
        clock.start()
        sleeper.start()
        self.addCleanup(clock.stop)
        self.addCleanup(sleeper.stop)

    def sleep(self, seconds):
        self.delays.append(seconds)
        self.now += seconds

    def put(self, name, raw, *, mode="100644", payload=None):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw if payload is None else payload)
        oid = archive.git(self.repo, "hash-object", "-w", "--stdin", data=raw).decode().strip()
        archive.git(self.repo, "update-index", "--add", "--cacheinfo", mode, oid, name)
        return path

    def commit(self):
        tree = archive.git(self.repo, "write-tree").decode().strip()
        revision = archive.git(
            self.repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit-tree", tree, data=b"archive fixture\n",
        ).decode().strip()
        archive.git(self.repo, "update-ref", "HEAD", revision)

    def pointer(self, raw):
        return f"version https://git-lfs.github.com/spec/v1\noid sha256:{sha(raw)}\nsize {len(raw)}\n".encode()

    def retained(self, root, names, catalog):
        readers = {name: [] for name in names}
        if "sources/first.txt" in readers:
            readers["sources/first.txt"] = [["Example teaching reader", "recipes/example.py"]]
        gaps = []
        from med_assets.collection_members import collection_members
        for key, entry in catalog.items():
            if pin := entry.get("membersManifest"):
                for name in collection_members(root, key, entry):
                    if name in readers:
                        readers[name].append([f"Declared recovery member · {key}", pin["path"]])
            else:
                gaps.append(f"No inventory for {key}")
        return readers, gaps

    def plan(self, *, names=None, size=32, rights="path:reviewed.txt", output=None):
        return archive.make_plan(self.repo, "review-fixture", names if names is not None else self.files,
                                 rights, size, output or self.output)

    def apply(self, plan, *, expected=None):
        return archive.apply_plan(self.repo, self.output / "plan.json", expected or plan["planSha256"])

    def test_deterministic_cli_plan_has_exact_reader_report_and_no_git_or_http_writes(self):
        paths = self.repo / "paths.json"
        paths.write_text(json.dumps({"paths": self.files[::-1]}))
        before = archive.git(self.repo, "ls-files", "--stage", "-z")
        with contextlib.redirect_stdout(io.StringIO()) as console:
            archive.main(["plan", "--dry-run", "--collection", "review-fixture",
                          "--paths-file", str(paths), "--rights-evidence", "path:reviewed.txt",
                          "--out-dir", str(self.output)], root=self.repo)
        first = json.loads((self.output / "plan.json").read_bytes())
        second = self.plan(output=self.repo / ".artifacts/another-report")
        self.assertEqual(first, second)
        self.assertEqual(before, archive.git(self.repo, "ls-files", "--stage", "-z"))
        self.assertEqual(self.catalog.read_bytes(), self.original_catalog)
        self.assertIn(first["planSha256"], console.getvalue())
        self.assertEqual(first["totals"]["lfsFiles"], 1)
        self.assertEqual(first["schemaVersion"], 2)
        self.assertTrue(all("retainedReaders" not in member for member in first["members"]))
        self.assertEqual(first["retainedReport"]["readers"]["sources/first.txt"],
                         [["Example teaching reader", "recipes/example.py"]])
        report = (self.output / "plan.md").read_text()
        self.assertIn("--plan-sha256 " + first["planSha256"], report)
        self.assertIn("Example teaching reader", report)
        self.assertFalse((self.output / "zips").exists())
        self.opener.assert_not_called()

    def test_absolute_scratch_inventory_paths_are_supported(self):
        with TemporaryDirectory() as scratch:
            path = Path(scratch).resolve() / "exact-paths.txt"
            path.write_text("\n".join(self.files) + "\n")
            self.assertEqual(archive.read_inventory(self.repo, path), self.files)

    def test_split_zip_chunks_count_headers_and_fallback_to_deflate(self):
        self.put("sources/large-a.txt", b"a" * 550_000)
        self.put("sources/large-b.txt", b"b" * 550_000)
        self.put("sources/oversized.txt", b"zip-compressible" * 100_000)
        self.commit()
        plan = self.plan(names=["sources/large-a.txt", "sources/large-b.txt", "sources/oversized.txt"], size=1)
        self.assertEqual([row["id"] for row in plan["chunks"]], [f"review-fixture-{n:02d}" for n in range(1, 4)])
        self.assertEqual([row["compression"] for row in plan["chunks"]], ["stored", "stored", "deflate"])
        self.assertTrue(all(row["bytes"] <= archive.MIB for row in plan["chunks"]))
        self.apply(plan)
        with ZipFile(self.output / "zips" / "review-fixture-03.zip") as zipped:
            self.assertEqual(zipped.getinfo("sources/oversized.txt").compress_type, ZIP_DEFLATED)
            self.assertEqual(zipped.read("sources/oversized.txt"), b"zip-compressible" * 100_000)
        self.assertEqual(len(self.fake.posts), 3)
        self.assertEqual(self.delays, [61, 61])

    def test_incompressible_members_above_the_ceiling_are_refused(self):
        import random
        self.put("sources/incompressible.txt", random.Random(17).randbytes(archive.MIB + 50_000))
        self.commit()
        with self.assertRaisesRegex(ValueError, "ZIP byte bound"):
            self.plan(names=["sources/incompressible.txt"], size=1)
        self.assertFalse(self.output.exists())
        self.opener.assert_not_called()

    def test_public_import_requires_original_identity_and_direct_verified_backup(self):
        name, data = "sources/second.lfs", b"native bytes"
        original = sha(data)
        row = {"path": name, "sha256": original, "bytes": len(data)}
        self.put(str(archive.IMPORTS), f"{original}  {name}\n".encode())
        self.commit()
        with self.assertRaisesRegex(ValueError, "immutable import ledger"):
            self.plan(names=[name])
        for changed in ({"sha256": sha(b"another")}, {"bytes": len(data) + 1}, {}):
            self.put(str(archive.PUBLIC_DELIVERY), json.dumps({"assets": [row | changed]}).encode())
            pin = original if changed else sha(b"original import was different")
            self.put(str(archive.IMPORTS), f"{pin}  {name}\n".encode())
            self.commit()
            with self.assertRaisesRegex(ValueError, "immutable import ledger"):
                self.plan(names=[name])
        self.put(str(archive.IMPORTS), f"{original}  {name}\n".encode())
        self.commit()
        self.put(str(archive.backup_stage.LEDGER), b'{"schemaVersion":1,"entries":[]}\n')
        with self.assertRaisesRegex(ValueError, "immutable import ledger"):
            archive.add_to_stage(self.repo, [name], "batch", "source", "note:Public fixture")
        plan = self.plan(names=[name])
        self.assertEqual(plan["members"][0]["sha256"], original)
        self.apply(plan)
        self.assertEqual(len(self.fake.posts), 1)

    def test_rejects_imports_private_localonly_and_unhydrated_lfs(self):
        self.put("sources/private/source.txt", b"private")
        self.put("sources/local.txt", b"local")
        self.put("sources/alias.txt", b"local")
        self.put(str(archive.DELIVERY_INDEX), json.dumps({"assets": [
            {"path": "sources/local.txt", "sha256": sha(b"local"), "localOnly": True}
        ]}).encode())
        self.put("sources/unhydrated.lfs", self.pointer(b"unhydrated-contents"))
        self.put("sources/malformed.lfs", b"ordinary bytes at a path tracked by LFS")
        self.commit()
        for name, error in [
            ("kept/original.txt", "immutable import ledger"),
            ("sources/private/source.txt", "Restricted, private or localOnly"),
            ("sources/local.txt", "Restricted, private or localOnly"),
            ("sources/alias.txt", "match restricted or localOnly"),
            ("sources/unhydrated.lfs", "unhydrated LFS"),
            ("sources/malformed.lfs", "canonical pointer"),
        ]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, error):
                self.plan(names=[name])
        self.opener.assert_not_called()

    def test_denies_cardiac_archive_and_acquired_content_digest_aliases(self):
        archive_name = archive.CARDIAC_REFERENCES.with_name("bse-table1.zip").as_posix()
        bse = b"restricted cardiac archive fixture"
        self.put(archive_name, bse)
        self.put("aliases/copied.zip", bse)
        self.put(str(archive.CARDIAC_REFERENCES), archive.encoded({"cine": {}, "bse": {
            "license": "CC BY-NC-ND 4.0", "archive": "bse-table1.zip", "sha256": sha(bse),
        }}))
        acquired = {"license": "CC BY-NC 4.0", "path": "frame.jpg", "poster": "poster.jpg"}
        aliases = {"sha256": "frame-copy.jpg", "sourceSha256": "source-copy.jpg", "posterSha256": "poster-copy.jpg"}
        for field, name in aliases.items():
            content = f"acquired-{field}".encode()
            acquired[field] = sha(content)
            self.put(f"aliases/{name}", content)
        self.put(str(archive.ACQUIRED_REFERENCES), archive.encoded({"restricted-source": acquired}))
        self.commit()
        with self.assertRaisesRegex(ValueError, "Restricted, private or localOnly"):
            self.plan(names=[archive_name])
        for name in ("copied.zip", *aliases.values()):
            with self.subTest(alias=name), self.assertRaisesRegex(ValueError, "match restricted or localOnly"):
                self.plan(names=[f"aliases/{name}"])
        self.opener.assert_not_called()

    def test_missing_or_edited_rights_controllers_fail_before_transport(self):
        plan = self.plan()
        self.assertIn(str(archive.CARDIAC_REFERENCES), plan["rightsControlsSha256"])
        for name in archive.RIGHTS_CONTROLS:
            path = self.repo / name
            raw = path.read_bytes()
            with self.subTest(controller=name):
                path.unlink()
                with self.assertRaisesRegex(ValueError, "Missing artifact file"):
                    self.apply(plan)
                path.write_bytes(raw + b"\n")
                with self.assertRaisesRegex(ValueError, "rights control differs from HEAD"):
                    self.apply(plan)
                path.write_bytes(raw)
        self.opener.assert_not_called()

    def test_denies_research_carotid_and_directly_bound_review_derivatives_and_aliases(self):
        files = {
            archive.RESEARCH / "acquired/gallbladder-short.webp": b"gallbladder derivative",
            archive.RESEARCH / "acquired/aorta-long.webp": b"aorta derivative",
            archive.CAROTID_REFERENCES.parent / "media/carotid-ica.webp": b"carotid derivative",
            archive.ORGANS_REVIEW.parent / "node-acquired-comparison.webp": b"review derivative",
        }
        self.put(str(archive.RESEARCH / "gallbladder.json"), archive.encoded({"gallbladder-48": {
            "license": "CC BY-NC 4.0", "path": "media/acquired-short.webp",
        }}))
        self.put(str(archive.RESEARCH / "great-vessels.json"), archive.encoded({"aorta-12": {
            "license": "CC BY-NC 4.0", "path": "references/aorta-long.webp", "sha256": sha(b"aorta derivative"),
        }}))
        self.put(str(archive.GREAT_VESSEL_SOURCES), archive.encoded({"sources": {
            "aorta-12": {"mediaSha256": sha(b"original cine")},
        }}))
        self.put("aliases/original-cine.gif", b"original cine")
        self.put(str(archive.CAROTID_REFERENCES), archive.encoded({"carotid-ica": {
            "license": "CC BY-NC 3.0", "path": "carotid-survey/media/carotid-ica.webp",
            "sha256": sha(b"carotid derivative"),
        }}))
        self.put(str(archive.ORGANS_REVIEW), archive.encoded({
            "records": [{"comparison": {"views": [{
                "candidate": "asset-reviews/organs/node-acquired-comparison.webp",
                "source": {"license": "CC BY-NC 4.0", "sha256": sha(b"raw review figure")},
            }]}}],
            "evidenceSha256": {"node-acquired-comparison.webp": sha(b"review derivative")},
        }))
        for path, data in files.items():
            self.put(str(path), data)
            self.put(f"aliases/{path.name}", data)
        self.commit()
        for path in files:
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValueError, "Restricted, private or localOnly"):
                    self.plan(names=[str(path)])
                with self.assertRaisesRegex(ValueError, "match restricted or localOnly"):
                    self.plan(names=[f"aliases/{path.name}"])
        with self.assertRaisesRegex(ValueError, "match restricted or localOnly"):
            self.plan(names=["aliases/original-cine.gif"])
        self.opener.assert_not_called()

    def test_legacy_catalog_cannot_drop_committed_local_only_media_exclusions(self):
        old_path = "old/local-recording.mp4"
        data = b"retained private film fixture"
        check_lines = f"{sha(data)}  {old_path}\n".encode()
        self.put("transport/legacy-checksums.txt", check_lines)
        self.put("aliases/renamed.mp4", data)
        legacy = {"old-collection": {
            "payloads": 1, "mediaBytes": {old_path: len(data)}, "checksumList": {
                "path": "transport/legacy-checksums.txt", "bytes": len(check_lines), "sha256": sha(check_lines),
            },
        }}
        self.put(str(archive.ARCHIVES), archive.encoded(legacy))
        self.commit()
        with self.assertRaisesRegex(ValueError, "match restricted or localOnly"):
            self.plan(names=["aliases/renamed.mp4"])
        legacy["old-collection"].pop("mediaBytes")
        self.catalog.write_bytes(archive.encoded(legacy))
        with self.assertRaisesRegex(ValueError, "catalog entry was changed or removed"):
            self.plan(names=["aliases/renamed.mp4"])
        self.opener.assert_not_called()

    def test_rejects_traversal_links_and_untracked_files(self):
        self.put("sources/link.txt", b"first.txt", mode="120000")
        (self.repo / "sources/link.txt").unlink()
        (self.repo / "sources/link.txt").symlink_to("first.txt")
        (self.repo / "sources/untracked.txt").write_bytes(b"not committed")
        self.commit()
        for name in ("../outside", "sources//first.txt", "sources/link.txt", "sources/untracked.txt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.plan(names=[name])
        self.opener.assert_not_called()

    def test_changed_working_link_and_staged_source_are_refused(self):
        first = self.repo / self.files[0]
        first.unlink()
        first.symlink_to("third.txt")
        with self.assertRaisesRegex(ValueError, "Linked"):
            self.plan()
        first.unlink()
        self.put(self.files[0], b"updated and staged")
        with self.assertRaisesRegex(ValueError, "regular tracked file in HEAD and index"):
            self.plan()
        self.opener.assert_not_called()

    def test_strict_plan_hash_rights_source_and_base_commit_drift(self):
        plan = self.plan()
        with self.assertRaisesRegex(ValueError, "approved SHA-256"):
            self.apply(plan, expected="0" * 64)
        raw = (self.output / "plan.json").read_bytes()
        altered = json.loads(raw)
        altered["totals"]["files"] += 1
        (self.output / "plan.json").write_bytes(archive.encoded(altered))
        with self.assertRaisesRegex(ValueError, "approved SHA-256"):
            self.apply(plan)
        (self.output / "plan.json").write_bytes(raw)
        rights = self.repo / "reviewed.txt"
        original_rights = rights.read_bytes()
        rights.write_text("Different approval.")
        with self.assertRaisesRegex(ValueError, "rights evidence differs"):
            self.apply(plan)
        rights.write_bytes(original_rights)
        source = self.repo / self.files[0]
        original_source = source.read_bytes()
        source.write_bytes(b"x" + original_source[1:])
        with self.assertRaisesRegex(ValueError, "differs from the Git revision"):
            self.apply(plan)
        source.write_bytes(original_source)
        self.put("different-commit.txt", b"unrelated")
        self.commit()
        with self.assertRaisesRegex(ValueError, "HEAD differs"):
            self.apply(plan)
        self.assertEqual(self.catalog.read_bytes(), self.original_catalog)
        self.opener.assert_not_called()

    def test_regenerates_and_refuses_a_rehashed_forged_plan_before_transport(self):
        plan = self.plan()
        altered = dict(plan)
        altered.pop("planSha256")
        altered["chunks"][0]["key"] = "library/other/surprise.zip"
        changed = sha(archive.encoded(altered))
        (self.output / "plan.json").write_bytes(archive.encoded({**altered, "planSha256": changed}))
        with self.assertRaisesRegex(ValueError, "differ from the approved plan"):
            self.apply(plan, expected=changed)
        self.opener.assert_not_called()

    def test_old_plan_requires_fresh_review_before_transport(self):
        old = self.plan()
        old.pop("planSha256")
        old["schemaVersion"] = 1
        changed = sha(archive.encoded(old))
        (self.output / "plan.json").write_bytes(archive.encoded({**old, "planSha256": changed}))
        with self.assertRaisesRegex(ValueError, "Generate a new plan for approval"):
            self.apply(old, expected=changed)
        self.opener.assert_not_called()

    def test_resume_distinguishes_new_outputs_from_existing_readers(self):
        plan = self.plan()
        self.apply(plan)
        catalog = archive.read_json(self.catalog)
        entry = catalog["review-fixture"]
        again = self.plan(output=self.output.parent / "already-backed-up")
        self.assertEqual(again["proposedCatalogEntries"], {})
        self.assertIn(["Declared recovery member · review-fixture", entry["membersManifest"]["path"]],
                      again["retainedReport"]["readers"][self.files[0]])
        result = archive.apply_plan(self.repo, self.output.parent / "already-backed-up/plan.json",
                                    again["planSha256"])
        self.assertEqual(result["chunks"][0]["transfer"], "existing verified object")
        self.assertEqual(len(self.fake.posts), 1)
        before = list(self.fake.requests)
        self.catalog.write_bytes(archive.encoded(plan["proposedCatalogEntries"]))
        with self.assertRaisesRegex(ValueError, "without a pinned member manifest"):
            self.apply(plan)
        moved = {**entry, "membersManifest": {**entry["membersManifest"], "path": "other.json"}}
        self.catalog.write_bytes(archive.encoded({"review-fixture": moved}))
        with self.assertRaisesRegex(ValueError, "Unexpected member manifest path"):
            self.apply(plan)
        self.catalog.write_bytes(archive.encoded({**catalog, "unrelated": {}}))
        with self.assertRaisesRegex(ValueError, "retained readers differ"):
            self.apply(plan)
        self.assertEqual(self.fake.requests, before)

    def test_round_trip_and_idempotency_require_fresh_anonymous_readback(self):
        plan = self.plan()
        first = self.apply(plan)
        self.assertEqual(first["chunks"][0]["restoredFiles"], 3)
        self.assertEqual(first["chunks"][0]["transfer"], "uploaded")
        self.assertEqual(len(self.fake.posts), 1)
        record = json.loads(self.catalog.read_bytes())
        entry = record["review-fixture"]
        pin = entry["membersManifest"]
        self.assertEqual({key: value for key, value in entry.items() if key != "membersManifest"},
                         plan["proposedCatalogEntries"]["review-fixture"])
        self.assertEqual(json.loads((self.output / "apply-receipt.json").read_bytes()), first)
        self.assertTrue((self.output / "apply-receipt.md").is_file())
        zipped = self.output / "zips/review-fixture.zip"
        with ZipFile(zipped) as packed:
            self.assertEqual((self.repo / pin["path"]).read_bytes(), packed.read("members.json"))
        from restore_collection import restore
        bad = {**entry, "membersManifest": {**pin, "sha256": "0" * 64}}
        with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
            restore(bad, self.repo / "refused", zipped)
        self.assertFalse((self.repo / "refused").exists())
        fresh = self.repo / "fresh"
        self.assertEqual(restore(record["review-fixture"], fresh, zipped), 3)
        for name in self.files:
            self.assertEqual((fresh / name).read_bytes(), (self.repo / name).read_bytes())
        del os.environ["OBJECT_LIBRARY_UPLOAD_PASSWORD"]
        second = self.apply(plan)
        self.assertEqual(second["chunks"][0]["transfer"], "existing verified object")
        self.assertEqual(len(self.fake.posts), 1)
        self.assertEqual(json.loads(self.catalog.read_bytes()), record)
        self.assertEqual(self.opener.call_count, 2)
        self.assertIsInstance(self.opener.call_args.args[0], object_library.NoRedirect)
        (self.repo / pin["path"]).write_bytes(b"corrupt member manifest")
        with self.assertRaisesRegex(ValueError, "recorded size or SHA-256"):
            self.apply(plan)

    def test_mixed_plan_mounts_only_bound_images_after_verified_apply(self):
        from med_assets.ultrasound.review_archives import REVIEW_ROOT, ReviewArchives

        package = f"{REVIEW_ROOT}/fixture"
        name = f"{package}/frame.webp"
        raw = b"pinned review image"
        witness = self.put(name, raw)
        review = f"{package}/reviews.json"
        self.put(review, archive.encoded({"evidenceSha256": {"frame.webp": sha(raw)}}))
        sibling = f"{package}/unbound.webp"
        self.put(sibling, b"other image")
        self.commit()
        plan = self.plan(names=[name, sibling, self.files[0]])
        self.assertEqual([chunk.get("role") for chunk in plan["chunks"]], [None, "ultrasound-review"])
        self.apply(plan)
        self.apply(plan)
        with self.assertRaisesRegex(ValueError, "already mounted"):
            self.plan(names=[name])
        witness.unlink()
        mounted = ReviewArchives.read(self.repo)
        self.assertEqual(set(mounted.members), {witness})
        self.assertEqual(mounted.digest(witness, sha(raw)), sha(raw))

        self.put(name, b"changed image")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Review witness differs"):
            self.plan(names=[name])
        self.assertEqual(self.opener.call_count, 2)

    def test_403_and_redirect_fail_without_publishing_catalog_or_receipt(self):
        plan = self.plan()
        for code, kind, message in [
            (403, "application/json", "API denied"),
            (403, "text/html", "edge/client block"),
            (302, "text/html", "HTTP 302"),
        ]:
            with self.subTest(code=code, kind=kind):
                self.fake.upload_errors.append((code, kind))
                with self.assertRaisesRegex(ValueError, message):
                    self.apply(plan)
                self.assertEqual(self.catalog.read_bytes(), self.original_catalog)
                self.assertFalse((self.output / "apply-receipt.json").exists())
        self.assertEqual(len(self.fake.posts), 3)
        self.assertEqual(self.delays, [61, 61])

    def test_retry_after_and_bounded_503_retry(self):
        plan = self.plan()
        self.fake.upload_errors.append((429, "application/json", 800))
        with self.assertRaisesRegex(ValueError, "retry after 800 seconds"):
            self.apply(plan)
        self.assertEqual(self.delays, [])
        self.assertEqual(self.catalog.read_bytes(), self.original_catalog)
        self.fake.upload_errors.extend([(503, "application/json")] * 2)
        self.apply(plan)
        self.assertEqual(self.delays, [800, 61, 61])
        self.assertEqual(len(self.fake.posts), 4)

    def test_503_retry_stops_after_three_attempts(self):
        plan = self.plan()
        self.fake.upload_errors.extend([(503, "application/json")] * 2 + [(503, "application/json", 250)])
        with self.assertRaisesRegex(ValueError, "HTTP 503.*retry after 250 seconds"):
            self.apply(plan)
        self.assertEqual(len(self.fake.posts), 3)
        self.assertEqual(self.catalog.read_bytes(), self.original_catalog)
        self.assertFalse((self.output / "apply-receipt.json").exists())
        self.apply(plan)
        self.assertEqual(self.delays, [61, 61, 250])

    def test_anonymous_readback_reports_retry_after_without_attempting_upload(self):
        plan = self.plan()
        for code, delay in ((429, 310), (503, 205)):
            self.fake.download_errors.append((code, "application/json", delay))
            with self.subTest(code=code), self.assertRaisesRegex(
                    ValueError, f"Anonymous Object Library readback failed.*retry after {delay} seconds"):
                self.apply(plan)
        self.assertEqual(self.fake.posts, [])
        self.assertEqual(self.catalog.read_bytes(), self.original_catalog)

    def test_bad_key_bad_readback_and_failed_fresh_restore_leave_catalog_untouched(self):
        plan = self.plan()
        self.fake.bad_received_key = True
        with self.assertRaisesRegex(ValueError, "outside the approved content identity"):
            self.apply(plan)
        self.fake.bad_received_key = False
        self.fake.bad_download = True
        with self.assertRaisesRegex(ValueError, "expected byte bound|recorded size or SHA-256"):
            self.apply(plan)
        self.fake.bad_download = False
        with (
            patch.object(archive, "restore", side_effect=ValueError("deliberate restore failure")),
            self.assertRaisesRegex(ValueError, "deliberate restore failure"),
        ):
            self.apply(plan)
        self.assertEqual(self.catalog.read_bytes(), self.original_catalog)
        self.assertFalse((self.output / "apply-receipt.json").exists())
        self.assertEqual(len(self.fake.posts), 1)
        result = self.apply(plan)
        self.assertEqual(result["chunks"][0]["transfer"], "existing verified object")


if __name__ == "__main__":
    unittest.main()
