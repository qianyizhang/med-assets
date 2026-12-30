"""Scientific checks on synthetic shapes. Pass a report separately to replay the study proof."""

import hashlib
import json
import sys
import unittest
import zlib
from pathlib import Path

import numpy as np
from audit_occupancy import active_meshes, run
from occupancy_fields import Footprints, decode_detail, memberships, overlay
from occupancy_sections import _runs, scan_sections
from trimesh.creation import box

from assetkit.occupancy import Grid, Occupancy, compare, components, contacts
from assetkit.solids import Solid, measure
from sites.workbench.regional_player import SELECTION

GRID = Grid("fixture", (11, 9, 7), (1, 1, 1))


def cube(center):
    shape = box(extents=(2, 2, 2))
    return Solid.from_mesh("fixture", shape.vertices + center, shape.faces)


class SpatialChecks(unittest.TestCase):
    def test_known_intersections(self):
        a = cube(0)
        self.assertEqual(measure(a.body).mm3, 8)
        for offset, volume in [(1, 4), (2, 0), (3, 0)]:
            b = cube([offset, 0, 0])
            self.assertAlmostEqual(measure(a.intersection(b)).mm3, volume)
        backwards = box()
        b = Solid.from_mesh("fixture", backwards.vertices, backwards.faces[:, ::-1])
        self.assertAlmostEqual(measure(a.intersection(b)).mm3, 1)
        with self.assertRaisesRegex(ValueError, "frames"):
            a.intersection(Solid("other", b.body))

    def test_no_silent_closure(self):
        s = box()
        with self.assertRaisesRegex(ValueError, "Open"):
            Solid.from_mesh("A", s.vertices, s.faces[:-1])
        with self.assertRaisesRegex(ValueError, "indices"):
            Solid.from_mesh("A", s.vertices, s.faces + 1)
        with self.assertRaisesRegex(ValueError, "oriented"):
            f = s.faces.copy()
            f[0] = f[0, ::-1]
            Solid.from_mesh("A", s.vertices, f)
        shell = measure(cube(0).body - Solid.from_mesh("fixture", s.vertices, s.faces).body)
        self.assertEqual((shell.mm3, shell.cavities, len(shell.pieces)), (7.0, 1, 1))

    def test_attachments_and_forks(self):
        # A second contact can occur even when both individual parts remain connected.
        body = np.zeros(GRID.dims[::-1], bool)
        cord = body.copy()
        body[3, 4, 2:9] = True
        cord[3, 2, 2:9] = True
        cord[3, 3:5, 2] = True
        self.assertEqual(
            contacts(GRID, {"body": body, "cord": cord})["body", "cord"].check("single-join"),
            "match",
        )
        cord[3, 3:5, 8] = True
        self.assertTrue(components(cord).connected and components(body).connected)
        self.assertEqual(
            contacts(GRID, {"body": body, "cord": cord})["body", "cord"].check("single-join"),
            "review",
        )
        masks = [np.zeros_like(body) for _ in range(3)]
        masks[0][2, 2:5, 1:5] = True
        masks[1][2, 2, 5:9] = True
        masks[2][2, 4, 5:9] = True
        root, left, right = [Occupancy.from_mask(GRID, str(j), a) for j, a in enumerate(masks)]
        for branch in (left, right):
            self.assertEqual(compare(root, branch).shared.cells, 0)
            self.assertTrue(components(root.interface(branch).mask).connected)
        self.assertEqual(left.interface(right).cells, 0)
        self.assertFalse(components((masks[0] | masks[1] | masks[2])[:, :, :0]).connected)

    def test_coincident_and_diagonal_membership(self):
        mask = np.zeros(GRID.dims[::-1], bool)
        mask[0, 0, 0] = mask[1, 1, 1] = True
        self.assertEqual(components(mask).faces, (1, 1))
        self.assertEqual(components(mask).corners, (2,))
        parts = [Occupancy.from_mask(GRID, k, mask) for k in ("one", "two", "three")]
        labels = mask.astype(np.uint8) * 12
        labels[0, 0, 0] = 0
        tags, groups = memberships(GRID, parts, labels)
        self.assertEqual(compare(parts[0], parts[1]).shared.cells, 2)
        self.assertEqual(tags[0, 0, 0], 0)
        self.assertEqual(groups[tags[1, 1, 1]], ("one", "two", "three"))
        self.assertEqual(
            _runs(np.array([[0, 1, 1, 2, 3], [3, 0, 0, 0, 2]])),
            [[0, 1, 2, 1], [0, 3, 1, 2], [0, 4, 1, 3], [1, 0, 1, 3], [1, 4, 1, 2]],
        )

    def test_patch_coordinates_and_detail_priority(self):
        meta = dict(
            dims=[2, 1, 1],
            spacing=[1, 1, 1],
            center=[4, 4, 4],
            origin=[1, 1, 1],
            axes=[[0, 1, 0], [1, 0, 0], [0, 0, 1]],
        )
        labels = np.full(GRID.dims[::-1], 2, np.uint8)
        values = np.array([[[13, 0]]], np.uint8)
        self.assertEqual(overlay(GRID, labels, meta, values, detail=False), 1)
        self.assertEqual(labels[1, 1, 1], 13)
        self.assertEqual(labels[5, 5, 5], 2)
        self.assertEqual(overlay(GRID, labels, meta, values[:, :, ::-1], detail=True), 1)
        self.assertEqual(labels[5, 6, 5], 13)
        self.assertEqual(labels[5, 5, 5], 2)
        detail = dict(
            encoding="rgba-deflate",
            dims=[1, 1, 1],
            sha256=hashlib.sha256(bytes([1, 2, 3, 4])).hexdigest(),
        )
        self.assertEqual(decode_detail(detail, zlib.compress(bytes([1, 2, 3, 4]))).item(), 4)
        for data in [bytes(5), bytes(4), bytes(3)]:
            with self.assertRaises(ValueError):
                decode_detail(detail, zlib.compress(data))

    def test_separate_cases_and_beams(self):
        state = dict(
            skinMeshes=["skin"],
            displayMeshes=[
                dict(role="skin", path="skin"),
                dict(role="base", path="base"),
                dict(role="choice", path="a", patchId="a"),
                dict(role="choice", path="b", patchId="b"),
            ],
        )
        self.assertEqual(
            list(active_meshes(state, state, "b", None)), [("base", "base"), ("choice", "b")]
        )
        counts = np.array([[[0, 1], [0, 2]], [[0, 0], [0, 3]]])
        probe = Footprints([dict(id="v")], [(), ("a", "b")], [counts])
        self.assertEqual(probe.exposure("a", "b")["v"]["center"], [1])
        self.assertEqual(probe.exposure("a", "b")["v"]["sidesOnly"], [2])
        self.assertEqual(probe.exposure("unknown"), {})

    def test_pose_and_existing_output(self):
        scan = dict(
            pose=dict(width=[1, 0, 0], beam=[0, 1, 0], fieldWidthMm=6, fieldDepthMm=8),
            window=[6, 0, 8, -3],
            steps=[{}, {}],
            origins=[[0, -3, 0], [0, -3, 4]],
        )
        sections = scan_sections(scan, [cube(0), cube([1, 0, 0])])
        self.assertEqual([q["shared"] for q in sections], [2, 0])
        with self.assertRaisesRegex(ValueError, "fresh"):
            run(Path.cwd(), Path.cwd())


def proof(path: Path):
    """Study-specific regression fixture, never a property required of a future repair."""
    data = json.loads(path.read_bytes())
    regions = data["regions"]
    if data["study"] != SELECTION["cardiac"] or len(regions) != 9 or len(data["stops"]) != 123:
        raise ValueError("Wrong study or incomplete coverage")

    def contact(region, a, b):
        [match] = [q for q in regions[region]["contacts"] if set(q["roles"]) == {a, b}]
        return match

    def positions(pair):
        return sum(
            len(v["center"]) + len(v["sidesOnly"])
            for case in pair["uses"].values()
            for v in case["exposure"].values()
        )

    arm = contact("pregnancy-first", "right-arm", "umbilical-cord")
    artery = contact("carotid-neck", "right-eca", "right-jugular")
    first = regions["pregnancy-first"]
    neck = regions["carotid-neck"]
    assert (arm["native"]["cells"], positions(arm), round(arm["solid"]["mm3"], 2)) == (
        25,
        19,
        35.77,
    )
    assert arm["uses"]["base"]["materials"] == {"23": 25}
    assert contact("pregnancy-first", "fetus", "umbilical-cord")["native"]["corners"] == [25, 10]
    assert contact("pregnancy-first", "placenta", "umbilical-cord")["native"]["cells"] == 45
    assert first["example"]["cuts"][12]["components"][0] == 2
    assert (artery["native"]["cells"], positions(artery), round(artery["solid"]["mm3"], 2)) == (
        986,
        97,
        225.68,
    )
    assert artery["uses"]["base"]["materials"] == {"12": 986}
    assert neck["example"]["cuts"][12]["shared"] == 0
    assert all(q["interface"]["cells"] > 0 for q in neck["cases"]["base"]["interfaces"])
    plaque = contact("carotid-neck", "posterior-plaque", "right-ica")
    assert list(plaque["uses"]) == ["carotid-plaque"] and plaque["native"]["cells"] == 362
    assert regions["breast-left-hra"]["cases"]["breast-cyst"]["overrides"]["breast-cyst"] == 1251
    base = [case for r in regions.values() for key, case in r["cases"].items() if key != "filling"]
    assert len(base) == 26 and sum(len(q["presets"]) for q in base) == 116
    assert sum(sum(q["scans"].values()) for q in base) == 2941
    print("Reproduced #04 and #17, intended controls, case isolation and all nine regions")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--report":
        if not __debug__:
            raise ValueError("Report proof requires assertions")
        proof(Path(sys.argv[2]))
    else:
        unittest.main()
