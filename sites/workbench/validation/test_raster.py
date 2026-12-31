# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["numpy==2.5.5", "trimesh==5.2.0"]
# ///
"""Native raster checks for the two mesh sampling conventions."""

import unittest

import numpy as np
from raster import Raster
from trimesh.creation import box


class RasterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raster = Raster()
        cube = box(extents=[3, 5, 1])
        cls.mesh = (cube.vertices + [2, 3, 1], cube.faces)

    def test_axes_and_exterior(self):
        mask = self.raster.mask(*self.mesh, 0, 1, [6, 7, 3])
        expected = np.zeros((3, 7, 6), bool)
        expected[1, 1:6, 1:4] = True
        np.testing.assert_array_equal(mask, expected)
        body, skin = self.raster.mask(*self.mesh, 0, [1, 1, 1], [6, 7, 3], surface=True)
        np.testing.assert_array_equal(body, expected)
        expected[1, 2:5, :] = False
        np.testing.assert_array_equal(skin, expected)

    def test_physical_band_only_marks_candidates(self):
        cells = np.zeros((6, 7, 3), bool)
        cells[2, 3, :2] = True
        selected = self.raster.band(*self.mesh, 0.51, cells)
        np.testing.assert_array_equal(selected, cells)
        self.assertFalse(self.raster.band(*self.mesh, 0.49, cells).any())

    def test_reject_malformed_buffers(self):
        for faces in ([[0, 1, 100]], [[-1, 0, 1]], [[0, 1]], [[0.5, 1, 2]]):
            with self.assertRaises(ValueError):
                self.raster.mask(self.mesh[0], faces, 0, 1, [3, 3, 3])
        for dims in ([10, 0, 20], [2**30, 3, 2]):
            with self.assertRaises(ValueError):
                self.raster.mask(*self.mesh, 0, 1, dims)


if __name__ == "__main__":
    unittest.main()
