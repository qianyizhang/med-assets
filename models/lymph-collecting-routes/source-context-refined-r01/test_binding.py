"""Check accepted inputs and reject independent changes to plates and projections."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class Guards(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in (
            "check_binding.py",
            "projection.json",
            "projection-binding.json",
            "comparison-en.png",
            "comparison-zh.png",
        ):
            shutil.copyfile(ROOT / name, self.root / name)
        self.checker = str(self.root / "check_binding.py")

    def reject(self, path, mutate):
        file = self.root / path
        data = json.loads(file.read_bytes())
        mutate(data)
        file.write_text(json.dumps(data))
        self.assert_rejected()

    def assert_rejected(self):
        result = subprocess.run([sys.executable, self.checker], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"AssertionError", result.stderr)

    def test_accepted_plates(self):
        subprocess.run([sys.executable, self.checker], check=True)

    def test_no_optimized_assertions(self):
        result = subprocess.run([sys.executable, "-O", self.checker], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"optimized Python", result.stderr)

    def test_reject_changed_pin(self):
        self.reject(
            "projection-binding.json", lambda b: b["input_plate_sha256"].update(en="0" * 64)
        )

    def test_reject_changed_projection(self):
        def change_vertex(data):
            objects = data["views"]["overview"]["objects"]
            objects["Thoracic duct — left venous angle"]["vertices"][0][0] += 0.001

        self.reject("projection.json", change_vertex)

    def test_reject_changed_cap(self):
        def change_cap(data):
            data["views"]["detail"]["camera"]["anchors"]["lower"][0] += 0.001

        self.reject("projection.json", change_cap)

    def test_reject_changed_plate(self):
        with (self.root / "comparison-zh.png").open("ab") as stream:
            stream.write(b"x")
        self.assert_rejected()


if __name__ == "__main__":
    unittest.main()
