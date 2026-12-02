"""Exercise the Wave 5 mesh preflight through the survey command."""

import json
import struct
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

SURVEY = Path(__file__).resolve().parents[1] / "survey_chapter_assets.py"
POINTS = (0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1)
FACES = (0, 2, 1, 0, 1, 3, 1, 2, 3, 2, 0, 3)


def identity(path):
    body = path.read_bytes()
    return {"sha256": sha256(body).hexdigest(), "bytes": len(body)}


class TestMeshPreflight(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.mesh = self.folder / "target.mesh"
        self.mesh.write_bytes(struct.pack("<2I12f12I", 4, 4, *POINTS, *FACES))
        self.on = self.capture("on.png", 64)
        self.off = self.capture("off.png", 0)
        self.view = {
            "route": "sweep",
            "frame": "12",
            "meshes": {"target": identity(self.mesh)},
            "cameras": {"axial": {"default": self.on, "optIn": self.on}},
            "hiddenRoleProbes": {
                "target": {"axial": {"opaque": self.on, "optIn": self.off}},
                "control": {"axial": self.off},
            },
        }
        self.use = {
            "sweep": "sweep",
            "part": "target",
            "frame": 12,
            "cameras": ["axial"],
            "mesh": self.mesh.name,
            "mmPerUnit": 1.5,
            "budget": "small-subpart",
            "mode": "optIn",
            "control": {"part": "control", "frame": 12, "camera": "axial"},
            "topology": {"components": 1, "euler": 2, "openEdges": 0},
        }

    def capture(self, name, value):
        path = self.folder / name
        Image.new("RGB", (4, 3), (value, 0, 0)).save(path)
        return {"file": name, **identity(path)}

    def invoke(self):
        receipt = self.folder / "receipt.json"
        receipt.write_text(
            json.dumps(
                {
                    "candidate": {"sha256": "a" * 64, "bytes": 42},
                    "views": {"sweep-12": self.view},
                }
            )
        )
        plan = self.folder / "plan.json"
        plan.write_text(
            json.dumps(
                {
                    "schemaVersion": 1,
                    "visibility": {"path": receipt.name, **identity(receipt)},
                    "uses": [self.use],
                }
            )
        )
        return subprocess.run(
            [sys.executable, str(SURVEY), "mesh-preflight", str(plan)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_named_opt_in_passes_and_default_holds(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        (use,) = json.loads(result.stdout)["uses"]
        self.assertEqual(use["decision"], "fast-path")
        self.assertEqual(use["mesh"]["triangles"], 4)
        self.assertEqual(use["visibility"]["changedPixels"], {"axial": {"default": 0, "optIn": 12}})

        self.use["economyTarget"] = 4
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["uses"][0]["decision"], "lighter-trial")

        self.use["mode"] = "default"
        result = self.invoke()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["uses"][0]["blockers"], ["target-invisible"])

    def test_failed_control_and_degenerate_face_are_reported(self):
        self.view["hiddenRoleProbes"]["control"]["axial"] = self.on
        self.mesh.write_bytes(struct.pack("<2I12f12I", 4, 4, *POINTS, 0, 0, *FACES[2:]))
        self.view["meshes"]["target"] = identity(self.mesh)
        result = self.invoke()
        self.assertEqual(result.returncode, 1, result.stderr)
        (use,) = json.loads(result.stdout)["uses"]
        self.assertEqual(use["blockers"], ["positive-control-invisible", "topology"])
        self.assertEqual(
            use["topologyDifferences"]["degenerateTriangles"], {"actual": 1, "expected": 0}
        )

    def test_wrong_mesh_and_changed_png_are_rejected(self):
        raw = self.mesh.read_bytes()
        self.mesh.write_bytes(raw[:-1] + b"\x01")
        result = self.invoke()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("target.mesh", result.stderr)
        self.assertIn("SHA-256", result.stderr)
        self.mesh.write_bytes(raw)

        self.capture(self.off["file"], 1)
        result = self.invoke()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("off.png", result.stderr)
        self.assertIn("SHA-256", result.stderr)
