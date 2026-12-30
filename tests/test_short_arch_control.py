"""Check short and extended assignments in pointer-only CI."""

from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from models.pregnancy_mid_ultrasound import owner_inputs


class ShortArchControlTests(unittest.TestCase):
    def test_extended_assembly_reads_only_current_exports(self):
        reads = set()

        def read_mesh(exports, pin):
            path, claim = exports[pin["export"]]
            self.assertEqual(claim["sha256"], pin["sha"])
            reads.add(Path(path))
            # Real assignments, packed headers only. Geometry is checked during replay.
            return struct.pack("<II", 0, claim["triangles"]).ljust(claim["bytes"], b"\0")

        with patch.object(owner_inputs, "_mesh", read_mesh):
            owner_inputs.fitted_surfaces(extended=True)
        self.assertEqual(len(reads), 12)
        self.assertEqual(
            {p.stem for p in reads if p.parent.name == "arch-fit-r01"},
            {"lungs", "trachea", "fetal-airway-lumen", "superior-vena-cava", "thymus"},
        )
        self.assertEqual(
            {p.stem for p in reads if p.parent.name == "arch-fit-r02"},
            {"aortic-outflow", "pulmonary-outflow", "cardiac-blood-space", "fetal-heart-wall"},
        )

    def test_short_replay_rejects_missing_changed_or_mixed_controls(self):
        with self.assertRaisesRegex(ValueError, "Missing short control"):
            owner_inputs.fitted_surfaces(extended=False, short_replay={})
        with self.assertRaisesRegex(ValueError, "size or SHA-256"):
            owner_inputs.fitted_surfaces(extended=False, short_replay={"fetal-heart-wall": b"bad"})
        with self.assertRaisesRegex(ValueError, "only for the short comparison"):
            owner_inputs.fitted_surfaces(extended=True, short_replay={})
