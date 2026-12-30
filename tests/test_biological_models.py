"""Regressions for the molecular admission. No browser or raw PDB download."""

import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from assetkit.errors import AssetKitError

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from models.molecular import rebuild as replay
    from models.molecular.rebuild import check_groups
    from models.molecular.recipes.packed_surface import packed_surface

MOLECULES = ROOT / "models/molecular/exports/r01"


def decode(triple):
    xyz, faces, *colors = [base64.b64decode(s, validate=True) for s in triple]
    return (
        np.frombuffer(xyz, "<i2").reshape(-1, 3).astype(np.int64),
        np.frombuffer(faces, "<u2").reshape(-1, 3).astype(np.int64),
        np.frombuffer(colors[0], "u1") if colors else None,
    )


class MolecularModels(unittest.TestCase):
    def test_restore_keeps_the_atlas_input_and_never_falls_back_to_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            deposits = Path(tmp)
            with patch.object(replay, "read_verified", return_value=b"") as read, patch.object(
                replay.gzip, "decompress", return_value=b""
            ):
                replay.verify_inputs(deposits)
            reads = {(p, name) for (p, name, *_), _ in read.call_args_list if p != replay.HERE}
            self.assertEqual({name for p, name in reads if p == replay.SOURCE}, {"2DN1.pdb"})
            self.assertEqual(len({name for p, name in reads if p == deposits}), 34)
            with self.assertRaisesRegex(AssetKitError, "Missing export bytes"):
                replay.rebuild(deposits / "out", True, deposits)
            self.assertFalse((deposits / "out").exists())

    def test_rotor_keeps_the_shaft_and_ring_together(self):
        specs = json.loads((MOLECULES / "synthase.json").read_bytes())
        for code, spec in specs.items():
            chains = json.loads((MOLECULES / f"{code}.json").read_bytes())["traces"]
            ids = [n for n, runs in chains if runs]
            check_groups(code, spec, ids)
            for changed in (
                {"rotor": [8]},
                {"rotor": [n for n in spec["rotor"] if n != 8]},
                {"rotor": [*spec["rotor"], spec["head"][0]]},
                {"head": list(reversed(spec["head"]))},
                {"inhibitor": 999},
            ):
                with self.subTest(code=code, changed=changed), self.assertRaises(ValueError):
                    check_groups(code, spec | changed, ids)

    def test_collinear_or_collapsed_quantized_triangle(self):
        # Split a tetrahedron face around a point rounded onto AB or onto A.
        base = [[0, 0, 0], [4, 0, 0], [0, 4, 0], [0, 0, 4]]
        faces = np.array([[0, 2, 1], [0, 1, 4], [1, 3, 4], [3, 0, 4], [1, 2, 3], [2, 0, 3]])
        shade = np.array([11, 12, 13, 14, 99], dtype=np.uint8)
        for x, count in [(2, 5), (0, 4)]:
            xyz = np.array([*base, [x, 0, 0]])
            points, triangles, colors = decode(packed_surface(xyz, faces, shade))
            self.assertEqual(len(triangles), 2 * count - 4)
            np.testing.assert_array_equal(points, xyz[:count])
            np.testing.assert_array_equal(colors, shade[:count])
            a, b, c = points[triangles].transpose(1, 0, 2)
            self.assertEqual(int((a * np.cross(b, c)).sum()), 64)
        with self.assertRaisesRegex(ValueError, "opposite incidences"):
            packed_surface(np.array([*base, [2, 0, 0]]), faces[1:])


if __name__ == "__main__":
    unittest.main()
