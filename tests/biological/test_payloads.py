"""Check hydrated geometric payloads through the portable Bio OS handoff."""

import base64
import json
import math
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from assetkit.bio_os import PREPARED, handoff

ROOT = Path(__file__).resolve().parents[2]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from models.molecular.recipes.packed_surface import packed_surface


def arrays(node):
    if isinstance(node, dict):
        for child in node.values():
            yield from arrays(child)
    elif isinstance(node, list):
        if len(node) in (2, 3) and all(isinstance(x, str) for x in node):
            yield node
        elif node and isinstance(node[0], (dict, list)):
            for child in node:
                yield from arrays(child)


class BiologicalPayloads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        store = TemporaryDirectory()
        cls.addClassCleanup(store.cleanup)
        stage = Path(store.name) / "inputs"
        handoff(ROOT, stage=stage)
        cls.folder = stage / PREPARED

    def test_abdominal_channels(self):
        path = ROOT / "assemblies/s1233-abdomen/asset.record.json"
        parts = json.loads(path.read_bytes())["assets"][0]["parts"]
        channels = json.loads((self.folder / "abdomen.json").read_bytes())
        self.assertEqual({part["partId"].replace("-", "_") for part in parts}, channels.keys())

    def test_3j9m_keeps_author_gaps(self):
        chains = json.loads((self.folder / "3J9M.json").read_bytes())["traces"]
        protein = next(runs for entity, runs in chains if entity == 85)
        self.assertEqual((len(protein), sum(map(len, protein))), (26, 414))
        for entity, runs in chains:
            if entity not in (1, 2, 55):
                for run in runs:
                    for a, b in zip(run, run[1:], strict=False):
                        self.assertLessEqual(math.dist(a, b), 47)

    def test_display_surfaces_repack_without_repairs(self):
        # Verify index bounds, winding, vertex use and area in stored units.
        count = 0
        for path in self.folder.glob("*.json"):
            for data in arrays(json.loads(path.read_bytes())):
                count += 1
                with self.subTest(file=path.name, surface=count):
                    raw, indices, *colors = [base64.b64decode(s, validate=True) for s in data]
                    points = np.frombuffer(raw, "<i2").astype(np.int64).reshape(-1, 3)
                    faces = np.frombuffer(indices, "<u2").reshape(-1, 3)
                    shade = np.frombuffer(colors[0], "u1") if colors else None
                    if shade is not None:
                        self.assertEqual(len(points), len(shade))
                    self.assertEqual(packed_surface(points, faces, shade), data)
        self.assertEqual(count, 62 + 7)


if __name__ == "__main__":
    unittest.main()
