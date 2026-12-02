"""Protect the shared ultrasound comparison calculations on small decoded surfaces."""

import unittest

import numpy as np

from med_assets.ultrasound import mesh_measurement


class MeshMeasurementTests(unittest.TestCase):
    def test_cut_intersects_crossing_triangles_and_skips_separated_surface(self):
        triangles = np.array([[[-1.0, 0, 0], [1.0, 0, 0], [0.0, 2, 0]]])
        normal = np.array([1.0, 0, 0])
        np.testing.assert_array_equal(
            mesh_measurement.cut(triangles, np.zeros(3), normal),
            [[[0.0, 0.0, 0.0], [0.0, 2.0, 0.0]]],
        )
        self.assertEqual(mesh_measurement.cut(triangles, normal * 3, normal).shape, (0, 2, 3))

    def test_distance_reports_each_direction_and_maximum_location(self):
        original = np.array([[[0.0, 0, 0], [1.0, 0, 0]]])
        shifted = original + [0, 0, 2]
        for source, target in ((original, shifted), (shifted, original)):
            result = mesh_measurement.compare(source, target)
            self.assertEqual(result["p95Mm"], 2.0)
            self.assertEqual(result["maxMm"], 2.0)
            self.assertEqual(result["samples"], 3)
            self.assertEqual(result["maxLocationRasMm"], source[0, 0].tolist())

    def test_outline_rejects_open_loop(self):
        chain = np.array([[[0.0, 0, 0], [1.0, 0, 0]], [[1.0, 0, 0], [1.0, 1, 0]]])
        with self.assertRaisesRegex(ValueError, "largest section outline is not closed"):
            mesh_measurement.outer_outline(chain)

    def test_turning_mask_detects_displacement(self):
        triangle = np.array([[[0.0, 0, 0], [1.0, 0, 0], [0.0, 2, 0]]])
        identity = mesh_measurement.silhouette(triangle, triangle, 3)
        self.assertEqual(
            identity,
            {
                "views": 24,
                "pixelsPerMm": 3,
                "supersample": 4,
                "maximumDeparturePx": 0.0,
            },
        )
        shifted = mesh_measurement.silhouette(triangle, triangle + [2, 0, 0], 3)
        self.assertGreater(shifted["maximumDeparturePx"], 1.0)
