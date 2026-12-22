"""Recover original names across real Git LFS retirements against a fake remote."""

import contextlib
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from test_archive_collection import OfflineLibrary, archive, object_library, sha

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "transport/tools"), *sys.path]):
    import backup_stage
    import stage_backup


class InterruptedLibrary(OfflineLibrary):
    def __init__(self):
        super().__init__()
        self.interrupt = True
        self.during_get = None

    def open(self, request, *, timeout):
        if request.get_method() == "GET":
            if self.during_get:
                self.during_get()
            if self.objects and self.interrupt:
                self.interrupt = False
                self.download_errors.append((503,))
        return super().open(request, timeout=timeout)


class BackupStageTests(unittest.TestCase):
    files = {
        "sources/backup-stage-fixture/first.mesh": b"shared synthetic bytes",
        "sources/backup-stage-fixture/second.mesh": b"shared synthetic bytes",
        "sources/backup-stage-fixture/third.mesh": b"another synthetic object",
    }
    license = "sources/backup-stage-fixture/LICENSE.txt"
    alias = "sources/backup-stage-fixture/alias.mesh"
    private = "sources/backup-stage-fixture/private/source.mesh"
    leftover = "sources/backup-stage-fixture/retained.mesh"

    def git(self, *args, **kwargs):
        return archive.git(self.repo, *args, **kwargs)

    def put(self, name, data):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def commit(self, message, *paths):
        self.git("add", "--", *paths)
        self.git("-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "-c", "user.name=Fixture",
                 "-c", "user.email=fixture@example.invalid", "commit", "-qm", message)
        return self.git("rev-parse", "HEAD").decode().strip()

    def stage_cli(self, *args, root=None):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            stage_backup.main(args, root=root or self.repo)
        return out.getvalue()

    def refuses(self, trigger, expected):
        before = list(self.fake.requests)
        with contextlib.redirect_stderr(io.StringIO()) as error, self.assertRaises(SystemExit) as status:
            trigger()
        self.assertEqual(status.exception.code, 1)
        self.assertIn(expected, error.getvalue())
        self.assertEqual(self.fake.requests, before)

    def add(self, *paths, batch="fixture-first", rights="note:Fixture bytes are public.", reason="Fixture retirement"):
        selectors = [piece for name in paths for piece in ("--path", name)]
        return self.stage_cli("add", "--batch", batch, "--reason", reason, "--rights-evidence", rights, *selectors)

    def setup_repo(self):
        temporary = TemporaryDirectory(prefix="backup-stage-e2e-")
        self.addCleanup(temporary.cleanup)
        scratch = Path(temporary.name).resolve()
        self.repo = scratch / "repo"
        env = patch.dict(os.environ, {"GIT_LFS_SKIP_SMUDGE": "1",
                                      "OBJECT_LIBRARY_UPLOAD_PASSWORD": "test-only-password"})
        env.start()
        self.addCleanup(env.stop)
        for name in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE"):
            os.environ.pop(name, None)
        archive.git(scratch, "clone", "--quiet", "--shared", "--no-checkout", "--no-tags", str(ROOT), str(self.repo))
        self.git("remote", "remove", "origin")
        self.git("checkout", "--quiet", "HEAD")
        self.git("lfs", "install", "--local", "--skip-repo", "--skip-smudge")
        changes = [backup_stage.LEDGER, ".gitattributes"]
        self.put(backup_stage.LEDGER, b'{"schemaVersion":1,"entries":[]}\n')
        with (self.repo / ".gitattributes").open("ab") as attributes:
            attributes.write(b"\n/sources/backup-stage-fixture/*.mesh filter=lfs diff=lfs merge=lfs -text\n")
        for name in ("tools/verify.py", "transport/tools/archive_collection.py", "transport/tools/backup_stage.py",
                     "transport/tools/stage_backup.py", "transport/tools/object_library.py",
                     "transport/tools/restore_collection.py", ".gitignore"):
            shutil.copyfile(ROOT / name, self.repo / name)
            changes.append(name)
        for name, raw in self.files.items():
            self.put(name, raw)
        self.put(self.license, b"Public redistribution of all synthetic fixture files is permitted.\n")
        self.put(self.alias, b"restricted bytes under a different name")
        self.put(self.private, b"private bytes")
        self.put(self.leftover, b"outside the approved plan")
        control = self.repo / archive.PUBLIC_DELIVERY
        catalog = archive.read_json(control)
        first = next(iter(self.files))
        catalog["assets"].extend((
            {"path": first, "sha256": sha(self.files[first]), "bytes": len(self.files[first]), "name": "first.mesh"},
            {"path": "separate-local-only.mesh", "sha256": sha((self.repo / self.alias).read_bytes()),
             "bytes": (self.repo / self.alias).stat().st_size, "name": "local.mesh", "localOnly": True},
        ))
        control.write_bytes(archive.encoded(catalog))
        self.first_commit = self.commit("fixture: hydrated LFS controls", *changes, *self.files, self.license,
                                        self.alias, self.private, self.leftover, str(archive.PUBLIC_DELIVERY))
        for name, raw in self.files.items():
            pointer = self.git("show", f"HEAD:{name}")
            self.assertEqual(archive.parse_pointer(pointer), (sha(raw), len(raw)))
        self.ledger = self.repo / backup_stage.LEDGER
        self.catalog = self.repo / archive.ARCHIVES
        self.fake = InterruptedLibrary()
        opener = patch.object(object_library, "build_opener", return_value=self.fake)
        opener.start()
        self.addCleanup(opener.stop)
        return scratch

    def test_flush_uses_the_rights_record_at_each_source_commit(self):
        self.setup_repo()
        first = next(iter(self.files))
        current = archive.ORGANS_REVIEW
        original = current.with_name("reviews.json")
        current_bytes = (self.repo / current).read_bytes()
        self.git("rm", "--quiet", "--", str(current))
        missing = self.commit("fixture: no rights record", first)
        self.put(original, archive.encoded({"records": [{"comparison": {"source": {
            "license": "CC BY-NC 4.0", "sha256": sha(self.files[first]),
        }}}]}))
        restricted = self.commit("fixture: restricted comparison under original name", str(original))
        self.put(original, current_bytes)
        allowed = self.commit("fixture: allowed source before rename", str(original))
        self.put(current, current_bytes)
        ambiguous = self.commit("fixture: conflicting rights records", str(current))
        self.git("rm", "--quiet", "--", str(original))
        self.commit("fixture: current findings only", first)
        self.add(first)
        self.git("rm", "--quiet", "--", first)
        document = archive.read_json(self.ledger)
        for commit, message in [(missing, "exactly one organ rights record"),
                                (ambiguous, "exactly one organ rights record"),
                                (restricted, "restricted or localOnly content at the source commit")]:
            with self.subTest(commit=commit):
                document["entries"][0]["sourceCommit"] = commit
                self.ledger.write_bytes(archive.encoded(document))
                self.commit("fixture: pin historical source", backup_stage.LEDGER)
                self.refuses(lambda: self.stage_cli("plan-flush", "--collection", "fixture-rights"), message)
        document["entries"][0]["sourceCommit"] = allowed
        self.ledger.write_bytes(archive.encoded(document))
        self.commit("fixture: approved source before rename", backup_stage.LEDGER)
        self.assertIn("Dry-run plan", self.stage_cli("plan-flush", "--collection", "fixture-rights"))
        self.assertEqual(self.fake.requests, [])

    def test_apply_restores_aliases_after_two_committed_retirements_and_resumes(self):
        scratch = self.setup_repo()
        first, second, third = self.files
        protected = (self.repo / archive.IMPORTS).read_text().splitlines()[0].split("  ", 1)[1]
        self.refuses(lambda: self.add(protected), "immutable import ledger")
        self.refuses(lambda: self.add(self.private), "Restricted, private or localOnly")
        self.refuses(lambda: self.add(self.alias), "match restricted or localOnly")
        pointer = self.git("show", f"HEAD:{first}")
        self.put(first, pointer)
        self.refuses(lambda: self.add(first), "unhydrated LFS pointer")
        self.put(first, b"x" * len(self.files[first]))
        self.refuses(lambda: self.add(first), "differs from the Git revision")
        self.put(first, self.files[first])
        with patch.object(backup_stage, "clone_file", return_value=False) as fallback:
            self.add(first)
        fallback.assert_called_once()
        first_ledger = self.ledger.read_bytes()
        self.add(first)
        self.assertEqual(self.ledger.read_bytes(), first_ledger)
        self.refuses(lambda: self.add(first, reason="Different reason"), "Conflicting backup-stage entry")
        self.refuses(lambda: self.stage_cli("plan-flush", "--collection", "fixture-flush"), "Commit staged-source removals")
        self.git("rm", "--quiet", "--", first)
        second_commit = self.commit("fixture: retire the first path", backup_stage.LEDGER)

        rights = "path:" + self.license
        path_list = scratch / "paths.json"
        path_list.write_text(json.dumps([third, second]))
        self.stage_cli("add", "--batch", "fixture-second", "--reason", "Fixture retirement", "--rights-evidence", rights,
                       "--paths-file", str(path_list))
        self.assertEqual(len(list((self.repo / backup_stage.BLOBS).iterdir())), 2)
        self.assertIn("3 original paths, 2 distinct blobs", self.stage_cli("list"))
        self.assertIn("Gallery delivery index: 1 paths", self.stage_cli("list"))
        self.assertIn("Non-Gallery-R2: 2 paths", self.stage_cli("list"))
        self.git("rm", "--quiet", "--", second, third)
        closeout = self.commit("fixture: retire the two remaining paths", backup_stage.LEDGER)
        self.assertEqual(self.git("ls-files", "--", *self.files), b"")
        self.assertEqual(self.git("ls-tree", "HEAD", "--", *self.files), b"")
        self.assertTrue(all(not (self.repo / name).exists() for name in self.files))
        self.stage_cli("verify", "--blobs")

        clean = scratch / "clean"
        archive.git(scratch, "clone", "--quiet", "--depth=1", self.repo.as_uri(), str(clean))
        self.assertFalse((clean / backup_stage.BLOBS).exists())
        self.assertEqual(archive.git(clean, "rev-list", "--count", "HEAD"), b"1\n")
        for flag, status in (("--metadata-only", 0), ("--blobs", 1)):
            checked = subprocess.run([sys.executable, "transport/tools/stage_backup.py", "verify", flag],
                                     cwd=clean, capture_output=True, text=True, check=False)
            self.assertEqual(checked.returncode, status, checked.stderr)
            if status:
                self.assertIn("Missing artifact file", checked.stderr)

        complete = self.ledger.read_bytes()
        partial = json.loads(complete)
        partial["entries"].pop()
        self.ledger.write_bytes(archive.encoded(partial))

        def plan_flush():
            return self.stage_cli("plan-flush", "--collection", "fixture-flush")

        self.refuses(plan_flush, "committed backup-stage ledger")
        self.git("add", "--", backup_stage.LEDGER)
        self.ledger.write_bytes(complete)
        self.refuses(plan_flush, "committed backup-stage ledger")
        self.git("add", "--", backup_stage.LEDGER)

        planned = plan_flush()
        output = self.repo / archive.PLAN_ROOT / "fixture-flush"
        plan = archive.read_json(output / "plan.json")
        self.assertIn(plan["planSha256"], planned)
        self.assertEqual(plan["sourceMode"], "backup-stage")
        self.assertEqual(plan["baseCommit"], closeout)
        self.assertEqual(plan["backupStageSha256"], sha(self.ledger.read_bytes()))
        self.assertEqual([row["sourceCommit"] for row in plan["members"]],
                         [self.first_commit, second_commit, second_commit])
        self.assertEqual([row["path"] for row in plan["members"]], sorted(self.files))
        self.assertTrue(plan["members"][0]["inDeliveryIndex"])
        self.assertEqual([row["rights"]["kind"] for row in plan["members"]], ["note", "file", "file"])
        command = next(line for line in (output / "plan.md").read_text().splitlines()
                       if line.startswith("uv run python transport/tools/archive_collection.py apply"))
        def apply():
            archive.main(shlex.split(command)[4:], root=self.repo)

        ledger_bytes = self.ledger.read_bytes()
        catalog_bytes = self.catalog.read_bytes()
        catalog_without_manifest = archive.read_json(self.catalog) | plan["proposedCatalogEntries"]
        self.catalog.write_bytes(archive.encoded(catalog_without_manifest))
        self.refuses(apply, "without a pinned member manifest")
        self.catalog.write_bytes(catalog_bytes)
        self.ledger.write_bytes(ledger_bytes + b"\n")
        self.refuses(apply, "ledger differs from the approved")
        drift = json.loads(ledger_bytes)
        drift["entries"][0]["sourceCommit"] = closeout
        self.ledger.write_bytes(archive.encoded(drift))
        self.refuses(lambda: self.stage_cli("plan-flush", "--collection", "fixture-flush"), "historical Git LFS pointer")
        drift["entries"][0]["path"] = protected
        drift["entries"].sort(key=lambda row: row["path"])
        self.ledger.write_bytes(archive.encoded(drift))
        self.refuses(lambda: self.stage_cli("verify", "--metadata-only"), "immutable import ledger")
        self.ledger.write_bytes(ledger_bytes)
        evidence = (self.repo / self.license).read_bytes()
        self.put(self.license, b"Changed evidence\n")
        self.refuses(apply, "rights evidence differs from the staged identity")
        self.put(self.license, evidence)
        alias_blob = self.repo / backup_stage.BLOBS / sha(self.files[first])
        alias_blob.unlink()
        self.refuses(apply, "Missing artifact file")
        alias_blob.write_bytes(b"x" * len(self.files[first]))
        self.refuses(apply, "differs from its recorded size or SHA-256")
        alias_blob.write_bytes(self.files[first])

        self.fake.during_get = lambda: self.refuses(lambda: self.add(self.leftover), "Another collection apply")
        before = self.catalog.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()) as error, self.assertRaises(SystemExit):
            apply()
        self.assertIn("Anonymous Object Library readback failed", error.getvalue())
        self.assertEqual(self.catalog.read_bytes(), before)
        self.assertEqual(self.ledger.read_bytes(), ledger_bytes)
        self.assertEqual(len(self.fake.posts), 1)

        self.fake.during_get = None
        with (patch.object(backup_stage, "write", side_effect=OSError("interrupted before stage clear")),
              contextlib.redirect_stderr(io.StringIO()) as error, self.assertRaises(SystemExit)):
            apply()
        self.assertIn("interrupted before stage clear", error.getvalue())
        self.assertEqual(self.ledger.read_bytes(), ledger_bytes)
        row = archive.read_json(self.catalog)["fixture-flush"]
        pin = row["membersManifest"]
        manifest = archive.read_json(self.repo / pin["path"])
        self.assertEqual(set(manifest), self.files.keys())
        self.assertEqual(sha((self.repo / pin["path"]).read_bytes()), pin["sha256"])
        self.assertEqual([manifest[name]["attribution"]["kind"] for name in self.files], ["note", "file", "file"])

        apply()
        self.assertEqual(len(self.fake.posts), 1)
        self.assertEqual(archive.read_json(self.ledger), {"schemaVersion": 1, "entries": []})
        self.assertEqual(archive.read_json(output / "apply-receipt.json")["chunks"][0]["restoredFiles"], 3)
        restored = scratch / "fresh-restore"
        self.assertEqual(archive.restore(row, restored, output / "zips" / row["file"], repo=self.repo), 3)
        files = {path.relative_to(restored).as_posix(): (path.stat().st_size, sha(path.read_bytes()))
                 for path in restored.rglob("*") if path.is_file()}
        self.assertEqual(files, {name: (len(raw), sha(raw)) for name, raw in self.files.items()})
        print(f"Staged recovery fixture: source commits {self.first_commit} / {second_commit}; closeout {closeout}; "
              f"plan {plan['planSha256']}; 3 original paths, 2 verified blobs, 1 fake POST, {files}")


if __name__ == "__main__":
    unittest.main()
