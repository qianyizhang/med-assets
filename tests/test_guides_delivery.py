"""The production decoder must recover a new pack without any installed study."""

import json
import struct
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from sites.workbench.delivery.__main__ import build
    from sites.workbench.delivery.portable import model_notices
    from sites.workbench.delivery.packs import Member, PackWriter, canonical, digest

VERIFY = ROOT / "sites/workbench/delivery/verify.mjs"


class PortableGuides(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def sample(self, name, previous=None, value=0):
        root = self.root / name
        root.mkdir()
        writer = PackWriter(root / "packs", previous)
        base = Member("region/base", bytes(range(value, 16 + value)), "planar")
        mesh = struct.pack("<II9f3I", 3, 1, *range(9), 2, 0, 1)
        writer.add_pack([base, Member("skin", mesh, "mesh")])
        writer.add_pack([Member("variation", bytes(range(3, 19)), "xor", base)])
        writer.add_pack([Member("settings", b"{}")])
        self.seal(root, writer.manifest())
        return root, writer

    def seal(self, root, raw):
        (root / "index.html").write_text(f'<meta name="guides-release" content="{digest(raw)}">')
        (root / "release.json").write_bytes(raw)

    def verify(self, root, error=None):
        result = subprocess.run(["node", str(VERIFY), str(root)], capture_output=True, text=True)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_model_credits_match_the_predecessor_player(self):
        # The v1.0 release retains the complete model notice bundle from Gallery 0.3.
        self.assertEqual(
            digest(model_notices()),
            "857de434a3d79a9515b15b49a2e963dd54df370343570d381eaf8e98f40265c1",
        )

    def test_missing_shared_license_cannot_fall_back_to_the_issued_label(self):
        from sites.workbench.delivery import portable

        for name in portable.MODEL_NOTICES:
            path = self.root / portable.NOTICE_LABELS.get(name, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"notice")
        with patch.object(portable, "REPO", self.root), self.assertRaisesRegex(
            ValueError, r"Missing artifact file: .*sources/licenses/CC-BY-SA-3\.0\.txt"
        ):
            model_notices()

    def test_round_trip_and_reuse(self):
        root, writer = self.sample("one")
        self.verify(root)
        replay, second = self.sample("two", root)
        self.assertEqual(writer.manifest(), second.manifest())
        self.assertEqual(second.reused, 3)
        self.verify(replay)
        changed, third = self.sample("three", root, value=1)
        self.assertEqual(third.reused, 1)
        self.verify(changed)

    def test_fail_closed(self):
        root, writer = self.sample("one")
        index = json.loads(writer.manifest())
        index["members"]["skin"]["offset"] = -1
        self.seal(root, canonical(index))
        self.verify(root, "Invalid pack member")
        index = json.loads(writer.manifest())
        index["members"]["variation"]["base"] = "variation"
        self.seal(root, canonical(index))
        self.verify(root, "Invalid delta base")
        index = json.loads(writer.manifest())
        index["members"]["skin"]["sha256"] = "0" * 64
        self.seal(root, canonical(index))
        self.verify(root, "integrity check failed")
        self.seal(root, writer.manifest())
        (root / "release.json").write_bytes(b"{}")
        self.verify(root, "integrity check failed")
        self.seal(root, writer.manifest())
        path = next((root / "packs").glob("*.bin"))
        path.write_bytes(bytes(path.stat().st_size))
        self.verify(root, "integrity check failed")
        with self.assertRaisesRegex(ValueError, "Changed prior pack"):
            self.sample("two", root)

    def test_reject_unverified_viewer_before_vite(self):
        data = self.root / "study"
        viewer = data / "inputs/.local/viewer-inputs/vendor/build"
        viewer.mkdir(parents=True)
        for module in ("three.core.js", "three.module.js"):
            (viewer / module).write_bytes(b"unverified")
        with patch("subprocess.run") as compiler, self.assertRaises(ValueError):
            build(data, self.root / "out")
        compiler.assert_not_called()
        self.assertFalse((self.root / "out").exists())

    def test_invalid_inputs(self):
        writer = PackWriter(self.root / "packs")
        with self.assertRaisesRegex(ValueError, "Duplicate member"):
            writer.add_pack([Member("a", b"a")] * 2)
        with self.assertRaisesRegex(ValueError, "relative"):
            writer.add_pack([Member("../a", b"a")])
        with self.assertRaisesRegex(ValueError, "mesh"):
            writer.add_pack([Member("skin", b"bad", "mesh")])
        with self.assertRaisesRegex(ValueError, "matching base"):
            writer.add_pack([Member("variation", b"bad", "xor")])
        with self.assertRaisesRegex(ValueError, "fresh"):
            build(self.root, self.root)

    def test_lesson_inventory_rejects_missing_extra_and_replaced_files(self):
        root, _ = self.sample("release")
        script = root / "lesson.js"
        script.write_text("approved")

        def seal():
            raw = canonical(
                {
                    p.relative_to(root).as_posix(): digest(p.read_bytes())
                    for p in root.rglob("*")
                    if p.is_file() and p.name != "inventory.json"
                }
            )
            (root / "inventory.json").write_bytes(raw)
            return digest(raw)

        command = ["node", str(VERIFY), str(root), "--expect", seal()]

        def passed():
            return subprocess.run(command, capture_output=True).returncode == 0

        self.assertTrue(passed())
        leaked = root / "private.png"
        leaked.write_bytes(b"extra")
        self.assertFalse(passed())
        leaked.unlink()
        script.unlink()
        self.assertFalse(passed())
        script.write_text("replaced")
        self.assertFalse(passed())
        seal()
        self.assertFalse(passed())

    def test_candidate_inputs_are_pinned(self):
        from sites.workbench.delivery import candidate

        candidate.pinned_inputs()
        plan = candidate.read(candidate.PLAN)
        copy = self.root / "selection.json"
        with patch.object(candidate, "PLAN", copy):
            for key in ("credits", "stops", "pins"):
                copy.write_bytes(canonical({**plan, key: {}}))
                with self.assertRaisesRegex(ValueError, "Changed candidate selection"):
                    candidate.pinned_inputs()
        with (
            patch.object(candidate, "ISSUES", copy),
            self.assertRaisesRegex(ValueError, "Changed candidate issues"),
        ):
            candidate.pinned_inputs()

    def test_private_metadata_is_omitted_by_the_learner_projection(self):
        from med_assets.contracts import validate
        from sites.workbench.delivery.candidate import field_metadata, learner_study

        private = dict(
            schemaVersion=2,
            renderer="a" * 64,
            generatorRevision="f" * 40,
            regions=[],
            presets=[],
            exploratory=[{"id": "private"}],
        )
        cleaned = json.loads(learner_study(private))
        self.assertNotIn("exploratory", cleaned)
        self.assertNotIn("generatorRevision", cleaned)
        with self.assertRaises(ValueError):
            validate("GuideStudy", private)
        field = field_metadata(canonical({"dims": [1, 2, 3], "source": {"file": "private"}}))
        self.assertEqual(json.loads(field), {"dims": [1, 2, 3]})
