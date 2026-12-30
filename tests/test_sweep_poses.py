"""The source pose reader accepts data only, without launching a player."""

import json
import tempfile
import unittest
from pathlib import Path

from med_assets.ultrasound.sweep import FRAME_COUNT, read_poses


class PoseReaderTests(unittest.TestCase):
    def test_preserve_frame_order_and_reject_malformed_declarations(self):
        frames = [
            {"contact": [i, 0, 0], "width": [1, 0, 0], "beam": [0, 1, 0], "degrees": i}
            for i in range(FRAME_COUNT)
        ]
        body = json.dumps(frames)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "poses.js"
            path.write_text(f"const sweep = {body};\n")
            self.assertEqual(read_poses(path), frames)
            duplicate = body.replace('"degrees": 0', '"degrees": 1, "degrees": 0', 1)
            for declaration in (
                f"const other = {body};",
                f"const sweep = {body}",
                f"const sweep = {body}; run();",
                f"const sweep = {duplicate};",
            ):
                with self.subTest(prefix=declaration[:16]):
                    path.write_text(declaration)
                    with self.assertRaises(ValueError):
                        read_poses(path)
