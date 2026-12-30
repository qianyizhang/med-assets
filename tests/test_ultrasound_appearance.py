"""Synthetic registered teaching frames without assets, a renderer or optional SciPy."""

import unittest

import numpy as np

from med_assets.ultrasound.validation import Task
from med_assets.ultrasound.validation.appearance import Settings, observe, transitions


def box(x, width=10):
    mask = np.zeros((32, 64), dtype=bool)
    mask[8:24, x : x + width] = True
    return mask


VISIBLE = np.ones((32, 64), dtype=bool)
COMPETITION = Task(("vessel",), rivals=(("vessel", "other"),))


def scan(key, target, rival):
    image = np.full(VISIBLE.shape, 120, dtype=np.uint8)
    image[target] = 90
    image[rival] = 20
    return observe(key, COMPETITION, image, VISIBLE, {"vessel": target, "other": rival})


class AppearanceTests(unittest.TestCase):
    def test_core_does_not_supply_the_outer_boundary(self):
        node = box(12, 16)
        core = np.zeros_like(node)
        core[12:20, 16:24] = True
        image = np.full(node.shape, 92, dtype=np.uint8)
        image[core] = 220
        m = {"node": node, "center": core}
        s = observe("node", Task(("node", "center")), image, VISIBLE, m)
        self.assertTrue(s.boundaries["node"].weak)
        self.assertFalse(s.boundaries["center"].weak)
        self.assertEqual(s.boundaries["center"].contrast, 128)
        self.assertEqual(s.boundaries["node"].contrast, 0)

    def test_no_fabricated_edge_from_frame_or_fan(self):
        sector = box(0)
        image = np.where(sector, 255, 0).astype(np.uint8)
        z = observe("c", Task(("t",)), image, sector, {"t": sector})
        self.assertIsNone(z.boundaries["t"].weak)
        self.assertEqual(z.boundaries["t"].outer_samples, 0)
        self.assertEqual(z.boundaries["t"].inner_samples, 0)

    def test_weak_boundary_depends_on_local_variation(self):
        t = box(18)
        image = np.where(t, 97, 100).astype(np.uint8)
        args = ("test", Task(("t",)), image, VISIBLE, {"t": t})
        self.assertFalse(observe(*args).boundaries["t"].weak)
        image[::2] += 16
        self.assertTrue(observe(*args).boundaries["t"].weak)
        self.assertFalse(observe(*args, Settings(contrast_levels=2)).boundaries["t"].weak)

    def test_rival_visible_separate_touching_and_overlapping(self):
        separate = scan("1", box(7), box(26)).rivals[0]
        self.assertTrue(separate.dominant)
        self.assertEqual(separate.separation_px, 19)
        self.assertEqual(separate.shared + separate.adjacent, 0)
        self.assertGreater(scan("2", box(7), box(18)).rivals[0].adjacent, 0)
        self.assertEqual(scan("3", box(7), box(15)).rivals[0].shared, 32)

    def test_unknown_rival_and_absent_rival_are_different(self):
        obs = observe("1", COMPETITION, VISIBLE.astype("u1"), VISIBLE, {"vessel": box(7)})
        self.assertEqual(obs.missing, ("other",))
        self.assertEqual(obs.rivals, ())
        absent = scan("2", box(7), box(7, 0))
        self.assertEqual(absent.missing, ())
        self.assertIsNone(absent.rivals[0].dominant)
        self.assertIsNone(absent.rivals[0].separation_px)
        self.assertFalse(transitions(COMPETITION, obs, absent))

    def test_moving_rival_and_rank_reversal_are_distinct_from_loss(self):
        before = scan("a", box(5, 12), box(40, 8))
        after = scan("b", box(39, 8), box(6, 12))
        self.assertEqual(
            [s.reason for s in transitions(COMPETITION, before, after)],
            ["area order reversed", "rival closer to previous target"],
        )
        missing = scan("c", box(20, 0), box(6, 12))
        self.assertEqual(transitions(COMPETITION, after, missing)[0].reason, "target lost")
        with self.assertRaises(ValueError):
            transitions(COMPETITION, after, after)

    def test_a_group_can_change_members_without_disappearing(self):
        task = Task(("vessel", "other"), alternatives=("vessel", "other"))
        a = scan("a", box(1), box(8, 0))
        b = scan("b", box(2, 0), box(8))
        c = scan("c", box(2, 0), box(8, 0))
        self.assertFalse(transitions(task, a, b))
        self.assertEqual(transitions(task, b, c)[0].reason, "group lost")

    def test_invalid_exposures_and_configuration(self):
        for masks in ({"t": VISIBLE[:, :-1]}, {"t": VISIBLE.astype("u1")}):
            with self.assertRaises(ValueError):
                observe("a", Task(("t",)), VISIBLE.astype("u1"), VISIBLE, masks)
        with self.assertRaises(ValueError):
            observe("b", COMPETITION, VISIBLE.astype("u1"), ~VISIBLE, {})
        with self.assertRaises(ValueError):
            Settings(rival_ratio=float("nan"))
        with self.assertRaises(ValueError):
            Settings(band_px=0)
