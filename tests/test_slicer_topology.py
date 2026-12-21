"""A section slicer needs one closed fan per vertex in both index spaces."""

import struct
import unittest

from med_assets.ultrasound.slicer_topology import validate_closed_slicer_mesh

POINTS = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
FACES = [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)]


def check(points=POINTS, faces=FACES):
    raw = struct.pack("<2I", len(points), len(faces))
    raw += b"".join(struct.pack("<3f", *p) for p in points)
    raw += b"".join(struct.pack("<3I", *f) for f in faces)
    validate_closed_slicer_mesh(raw, "fixture.mesh")


class SlicerTopologyTest(unittest.TestCase):
    def test_closed_surface(self):
        check()

    def test_open_reversed_and_degenerate_triangles(self):
        with self.assertRaisesRegex(ValueError, "Open"):
            check(faces=FACES[:-1])
        with self.assertRaisesRegex(ValueError, "inconsistently wound"):
            check(faces=[FACES[0][::-1], *FACES[1:]])
        with self.assertRaisesRegex(ValueError, "Degenerate"):
            check(points=POINTS[:3] + [(2, 0, 0)])

    def test_indexed_seam_and_unused_vertex(self):
        with self.assertRaisesRegex(ValueError, "Split slicer vertex"):
            check(POINTS + [POINTS[0]], [(4, 2, 1), *FACES[1:]])
        with self.assertRaisesRegex(ValueError, "Unreferenced"):
            check(points=POINTS + [(2, 2, 2)])

    def test_two_closed_shells_touching_at_one_vertex(self):
        points = POINTS + [(-1, 0, 0), (0, -1, 0), (0, 0, -1)]
        other = [tuple(i + 3 if i else 0 for i in face) for face in FACES]
        with self.assertRaisesRegex(ValueError, "Disconnected"):
            check(points, FACES + other)
