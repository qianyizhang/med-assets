"""Exercise the optional scientific reader on disposable boxes. No study or model edits."""

import json
import unittest
from copy import deepcopy
from dataclasses import asdict
from unittest.mock import patch

import manifold3d as md
import numpy as np

from assetkit.anatomy.relationships import compare_relationship
from assetkit.occupancy import Grid, Occupancy
from assetkit.solids import Solid
from med_assets.ultrasound.validation.relationships import RULES

from .occupancy_sections import scan_sections
from .raster import Raster
from .relationship_inventory import changes, inspect_region
from .relationship_measurements import Pair, Role

GRID = Grid("carotid-neck", (11, 8, 6), (1.0, 1.0, 1.0))


def rule(name):
    return next(r for r in RULES if r.name == name)


def slab(lo, hi):
    return md.Manifold.cube((hi - lo, 2.6, 2.6)).translate((lo, 1.7, 1.7))


def fixture(a="right-eca", b="right-jugular"):
    parts = {a: dict(key="a", names=[a]), b: dict(key="b", names=[b])}
    shape = dict(
        solid=dict(pieces=[1], cavities=0),
        native=dict(faces=[1], corners=[1], cells=1),
        crossesGrid=False,
    )
    return dict(
        grid=asdict(GRID),
        cases=dict(base=dict(parts=parts, scans={"view": 25})),
        parts={key: dict(shape, sha256=key) for key in ("a", "b")},
        contacts=[],
    )


class SectionEvidence(unittest.TestCase):
    def test_empty_and_clipped_sections_have_no_components(self):
        scan = dict(
            pose=dict(width=[1, 0, 0], beam=[0, 1, 0], fieldWidthMm=10, fieldDepthMm=10),
            steps=[{}, {}, {}],
            origins=[(0, 0, 2), (0, 0, 8), (10, 0, 2)],
            window=[10, 0, 10, -5],
        )
        left = Solid("test", slab(-3, -1) + slab(1, 3))
        right = Solid("test", slab(9, 11))
        sections = scan_sections(scan, [left, right])
        self.assertEqual([s["components"] for s in sections], [[2, 0], [0, 0], [0, 1]])
        self.assertEqual([s["areas"] for s in sections], [[10.4, 0], [0, 0], [0, 5.2]])
        self.assertEqual([s["shared"] for s in sections], [0, 0, 0])


class ProtectedSites(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raster = Raster()

    def role(self, body, name, grid=GRID):
        mesh = body.to_mesh64()
        mask = self.raster.mask(
            mesh.vert_properties[:, :3],
            mesh.tri_verts,
            np.asarray(grid.origin),
            np.asarray(grid.spacing),
            grid.dims,
        )
        return Role(Solid(grid.frame, body), Occupancy.from_mask(grid, name, mask))

    def test_main_site_cannot_be_replaced_by_a_larger_remote_attachment(self):
        host = self.role(slab(0.4, 9.2), "host")
        main = slab(0.5, 2.4)
        remote = slab(5.6, 8.4)

        def pair(body):
            return Pair(rule("late-insertion"), self.role(body, "cord"), host)

        original = pair(main)
        anchor = original.anchor(self.raster)

        def read(body):
            return pair(body).measure(anchor, frozenset())

        gold = read(main)
        self.assertFalse(gold.violation)
        for body in (main + remote, remote):
            candidate = read(body)
            self.assertEqual(compare_relationship("attachment", gold, candidate).result, "block")
            self.assertGreater(candidate.cells, 0)
        self.assertEqual(read(remote).site, "lost")
        self.assertEqual(read(slab(0.55, 2.45)).site, "changed")
        # A positive remote sliver entirely between native cell centers still counts.
        off_grid = read(main + slab(6.15, 6.25))
        self.assertEqual((off_grid.cells, off_grid.pieces), (0, 1))
        self.assertEqual(compare_relationship("attachment", gold, off_grid).result, "block")

    def test_an_origin_can_become_a_seam_but_not_a_gap(self):
        parent = self.role(slab(0.5, 2.5), "trunk")

        def fork(start):
            return Pair(rule("origin-eca"), parent, self.role(slab(start, 4.4), "branch"))

        anchor = fork(2.4).anchor(self.raster)

        def read(x):
            return fork(x).measure(anchor, frozenset())

        self.assertEqual(read(2.4).site, "intact")
        self.assertEqual(compare_relationship("origin", read(2.4), read(2.5)).result, "review")
        self.assertEqual(compare_relationship("origin", read(2.4), read(2.6)).result, "block")

    def test_containment_uses_the_inner_solid_minus_the_host(self):
        host = self.role(slab(0.7, 4.2), "host")

        def check(x):
            return Pair(rule("plaque"), self.role(slab(1.5, x), "plaque"), host).measure(
                None, frozenset()
            )

        self.assertFalse(check(4.1).violation)
        leak = check(4.3)
        self.assertGreater(leak.mm3, 0)
        self.assertEqual(leak.cells, 0)
        self.assertGreater(check(5.2).cells, 0)

    def test_resample_control_and_trial_independently_on_both_grids(self):
        before = fixture()
        after = deepcopy(before)
        after["grid"]["origin"] = (0.5, 0.0, 0.0)
        after["parts"]["a"]["sha256"] = "moved"

        def load(study, grid, raster, key, name):
            if key == "b":
                return self.role(slab(2.4, 5.7), name, grid)
            return self.role(slab(0.8, 2.65 if study == "gold" else 2.35), name, grid)

        with patch("sites.workbench.validation.relationship_inventory.part", side_effect=load):
            [(row, *_)] = inspect_region("gold", "trial", GRID.frame, before, after, self.raster)
        self.assertGreater(row.before.mm3, 0)
        self.assertEqual(row.before.cells, 0)
        self.assertGreater(row.native[0].cells, 0)
        self.assertEqual(row.native[1].cells, 0)
        self.assertFalse(row.unresolved)
        self.assertEqual(row.decision().result, "review")

    def test_shrinking_both_plaques_and_hosts_cannot_hide_previous_cells(self):
        before = fixture("posterior-plaque", "right-ica")
        after = deepcopy(before)
        for p in after["parts"].values():
            p["sha256"] += "smaller"

        def load(study, grid, raster, key, name):
            end = 5.3 if study == "gold" else 3.3
            body = slab(1.2, end) if key == "a" else slab(0.8, end + 0.2)
            return self.role(body, name, grid)

        with patch("sites.workbench.validation.relationship_inventory.part", side_effect=load):
            [(row, *_)] = inspect_region("gold", "trial", GRID.frame, before, after, self.raster)
        self.assertFalse(row.after.violation)
        self.assertGreater(row.lost_host_cells, 0)
        self.assertEqual(row.decision().result, "block")

    def test_shifted_inclusion_requires_review_even_if_still_contained(self):
        before = fixture("worked-nodule", "thyroid")
        after = deepcopy(before)
        after["parts"]["a"]["sha256"] = "moved"
        alerts, missing = changes("thyroid-neck", "base", before, after)
        self.assertIn("thyroid-neck/base/footprint/worked-nodule", alerts)
        self.assertFalse(missing)

    def test_serialized_reference_and_live_measurements_agree(self):
        actual = fixture("ducts", "target")
        actual["contacts"] = [
            dict(
                roles=["ducts", "target"],
                uses={"base": {}},
                solid={},
                native=dict(faces=(1,), corners=(1,)),
                boundsMm=None,
                section=None,
                parts=["a", "b"],
            )
        ]
        frozen = json.loads(json.dumps(actual))
        self.assertEqual(changes("breast-left-hra", "base", frozen, actual), (set(), set()))
        actual["grid"]["spacing"] = (0.5, 1.0, 1.0)
        self.assertIn(
            "breast-left-hra/base/changed-grid",
            changes("breast-left-hra", "base", frozen, actual)[0],
        )

    def test_renames_pending_additions_and_newly_exposed_parts(self):
        before = fixture("ducts", "target")
        after = deepcopy(before)

        def review():
            return changes("breast-left-hra", "base", before, after)

        self.assertEqual(review(), (set(), set()))
        after["cases"]["base"]["parts"]["target"]["names"] = ["replacement"]
        self.assertTrue(review()[1])
        after = deepcopy(before)
        after["cases"]["base"]["parts"]["target"]["exposure"] = {"new": {}}
        self.assertIn("breast-left-hra/base/new-view/target", review()[0])
        after["contacts"].append(
            dict(
                roles=["ducts", "target"],
                uses={"base": {}},
                solid={},
                native={},
                boundsMm=None,
                section=None,
                parts=["a", "b"],
            )
        )
        self.assertIn("breast-left-hra/base/review/ducts+target", review()[0])
        self.assertIn("other/base/pending/ducts+target", changes("other", "base", before, after)[0])
        after["contacts"][0]["roles"] = ["fat", "target"]
        self.assertIn("breast-left-hra/base/pending/fat+target", review()[0])


if __name__ == "__main__":
    unittest.main()
