"""Disposable masks for the report-only echo connection screen."""

import unittest

import numpy as np

from assetkit.occupancy import Grid, Occupancy

from .inspect_heart_paths import Passage, passage


class TestPassage(unittest.TestCase):
    def setUp(self):
        self.grid = Grid("fixture", (9, 5, 3), (1.0, 1.0, 1.0))
        self.a = np.zeros(self.grid.dims[::-1], bool)
        self.b = self.a.copy()
        self.blood = np.ones_like(self.a)
        self.third = self.a.copy()
        self.a[1, 2, 3:5] = True
        self.b[1, 2, 5:7] = True

    def read(self):
        return passage(
            Occupancy.from_mask(self.grid, "a", self.a),
            Occupancy.from_mask(self.grid, "b", self.b),
            self.a.astype(int) + self.b + self.third,
            self.blood,
        )

    def test_touching_cells_without_any_shared_center(self):
        self.assertFalse((self.a & self.b).any())
        self.assertEqual(self.read(), Passage(((1, 2, 3), (1, 2, 5)), True, True))

    def test_diagonal_only(self):
        self.b = np.roll(self.b, 1, axis=1)
        self.assertEqual(self.read(), Passage(((1, 2, 3), (1, 3, 5)), False, True))

    def test_shared_cell_blocked_by_tissue_or_a_third_role(self):
        self.a[1, 2, 5] = True
        seeds = ((1, 2, 3), (1, 2, 6))
        self.assertEqual(self.read(), Passage(seeds, True, True))
        self.blood[1, 2, 5] = False
        self.assertEqual(self.read(), Passage(seeds, False, False))
        self.blood[1, 2, 5] = True
        self.third[1, 2, 5] = True
        self.assertEqual(self.read(), Passage(seeds, False, False))

    def test_ambiguous_or_missing_seed_is_indeterminate(self):
        self.b[:] = self.a
        self.assertIsNone(self.read())
        self.b[:] = False
        self.assertIsNone(self.read())

    def test_unregistered_field_refused(self):
        self.blood = self.blood[:2]
        with self.assertRaisesRegex(ValueError, "common grid"):
            self.read()


if __name__ == "__main__":
    unittest.main()
