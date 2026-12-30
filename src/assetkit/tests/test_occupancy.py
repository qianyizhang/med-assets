"""Core registration, ownership, sparse indexing and interpretation without a study install."""

import numpy as np
import pytest

from assetkit.occupancy import Contact, Counts, Grid, Occupancy

GRID = Grid("specimen A", (7, 9, 11), (0.3, 0.5, 2.0), (-1, 0, 10))


def test_cropped_occupancy_owns_its_data():
    mask = np.zeros((11, 9, 7), bool)
    mask[2, 3, 4] = mask[8, 4, 5] = True
    part = Occupancy.from_mask(GRID, "nerve", mask)
    assert part.start == (4, 3, 2)
    assert GRID.point(part.start) == pytest.approx((0.2, 1.5, 14))
    assert GRID.cell_mm3 == pytest.approx(0.3)
    assert part.mask.shape == (7, 2, 2)
    np.testing.assert_array_equal(part.indices(), np.flatnonzero(mask))
    mask[:] = False
    assert part.cells == 2
    with pytest.raises(ValueError):
        part.mask[:] = False


def test_shared_indices_match_full_boolean_operation():
    rng = np.random.default_rng(35)
    for threshold in (1, 0.995, 0.94, 0.5, 0):
        a, b = rng.random((2, 11, 9, 7)) > threshold
        first = Occupancy.from_mask(GRID, "a", a)
        second = Occupancy.from_mask(GRID, "b", b)
        for left, right in ((first, second), (second, first)):
            shared = left.shared(right)
            assert shared.grid == GRID
            np.testing.assert_array_equal(shared.indices(), np.flatnonzero(a & b))


def test_reject_misalignment_and_implicit_conversion():
    mask = np.ones((11, 9, 7), bool)
    with pytest.raises(ValueError, match="ZYX"):
        Occupancy.from_mask(GRID, "wrong order", mask.T)
    with pytest.raises(ValueError, match="boolean"):
        Occupancy.from_mask(GRID, "material", mask.astype(np.uint8))  # ty: ignore[invalid-argument-type]
    with pytest.raises(ValueError, match="outside"):
        Occupancy(GRID, "shifted", (1, 0, 0), mask)
    first = Occupancy.from_mask(GRID, "a", mask)
    with pytest.raises(ValueError, match="distinct"):
        first.shared(first)
    for grid in (
        Grid("specimen B", GRID.dims, GRID.spacing, GRID.origin),
        Grid(GRID.frame, GRID.dims, GRID.spacing),
        Grid(GRID.frame, GRID.dims, (0.4, 0.5, 2), GRID.origin),
    ):
        with pytest.raises(ValueError, match="frames"):
            first.shared(Occupancy.from_mask(grid, "b", mask))
    for spacing in [(1, 1, 0), (1, float("inf"), 1), (-1, 1, 1)]:
        with pytest.raises(ValueError, match="spacing"):
            Grid("specimen", GRID.dims, spacing)


def test_directional_containment_and_ambiguous_joins():
    included = Contact(3, 12, Counts(3, (2, 1), (3,)))
    assert included.check("inside") == "match"
    assert Contact(12, 3, included.shared).check("inside") == "review"
    assert included.check("intersect") == "match"
    assert included.check("single-join") == "sensitive"
    assert included.check("separate") == "review"
    empty = Counts(0, (), ())
    assert not empty.connected
    assert Contact(5, 10, empty).check("separate") == "match"
    assert Contact(0, 10, empty).check("separate") == "unavailable"
    with pytest.raises(ValueError, match="Unknown"):
        included.check("automatic")  # ty: ignore[invalid-argument-type]
