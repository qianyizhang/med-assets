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


def test_contact_counts_do_not_wrap_across_rows_or_relabel_overlap():
    a = np.zeros(GRID.dims[::-1], bool)
    b = np.zeros_like(a)
    a[0, 0, 6] = True
    b[0, 1, 0] = True  # Consecutive flat indices, six cells apart on X.
    b[0, 0, 6] = b[0, 0, 5] = b[1, 1, 6] = b[1, 1, 5] = True
    x, y = (Occupancy.from_mask(GRID, name, mask) for name, mask in [("x", a), ("y", b)])
    seen = x.neighbors(y)
    assert (seen.faces, seen.edges, seen.corners) == (1, 1, 1)
    assert seen.first_face == (6, 5)
    assert y.neighbors(x).first_face == (5, 6)
    assert x.shared(y).cells == 1
    with pytest.raises(ValueError):
        x.neighbors(x)


def test_cropped_neighbor_pairs_match_coordinate_differences():
    rng = np.random.default_rng(78)
    for density in (0, 0.025, 0.25):
        a, b = rng.random((2, *GRID.dims[::-1])) < density
        x = Occupancy.from_mask(GRID, "x", a)
        y = Occupancy.from_mask(GRID, "y", b)
        offsets = abs(np.argwhere(a)[:, None] - np.argwhere(b)[None])
        ranks = offsets.sum(axis=2)[np.all(offsets <= 1, axis=2)]
        seen = x.neighbors(y)
        assert (seen.faces, seen.edges, seen.corners) == tuple(np.bincount(ranks, minlength=4)[1:])
        if seen.first_face is not None:
            i, j = seen.first_face
            assert a.flat[i] and b.flat[j]
            p, q = np.array(np.unravel_index([i, j], a.shape)).T
            assert abs(p - q).sum() == 1
        else:
            assert seen.faces == 0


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
