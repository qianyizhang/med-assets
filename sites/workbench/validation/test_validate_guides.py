"""Run manually with the assembly audit's scientific dependencies. No release gates."""

import unittest
from dataclasses import replace

import numpy as np

from assetkit.anatomy import Part, Rule, identify, inspect_assembly
from assetkit.occupancy import Grid, Occupancy
from med_assets.ultrasound.validation import Cut, Task, validate
from med_assets.ultrasound.validation.regression import Frame, compare_sweeps
from med_assets.ultrasound.validation.triage import assembly_reviews, route

GRID = Grid("fixture", (6, 1, 1), (1.0, 1.0, 1.0))


def part(name, *xs, pieces=1):
    mask = np.zeros((1, 1, 6), bool)
    mask[0, 0, list(xs)] = True
    return Part(Occupancy.from_mask(GRID, name, mask), pieces)


class ReportTests(unittest.TestCase):
    def test_retired_retests_stay_available_without_reopening_the_issue(self):
        from .validate_guides import TASKS, historical_retests

        live = {key: {"retest": "Trace the landmark"} for key in TASKS}
        key = next(iter(live))
        retired = {key: "Compare both cuts"}
        with self.assertRaisesRegex(ValueError, "Reconcile"):
            historical_retests(live, retired)
        del live[key]
        self.assertEqual(historical_retests(live, retired)[key], "Compare both cuts")
        for missing in ({}, {key: ""}, {"unknown": "Wrong preset"}):
            with self.assertRaises(ValueError):
                historical_retests(live, missing)

    def test_independent_masks_and_source_only_contact(self):
        a = part("a", 0, 1)
        b = part("b", 2, 3)
        rule: list[Rule] = [("a", "b", "separate")]
        self.assertEqual(inspect_assembly({"a": a, "b": b}, rule)[-1].status, "clear")
        for moved in (part("a", 1, 2), replace(a, intersections_mm3={"b": 0.2})):
            self.assertEqual(inspect_assembly({"a": moved, "b": b}, rule)[-1].status, "flag")
        self.assertEqual(inspect_assembly({"a": a}, rule)[-1].status, "unverified")
        other = replace(b, support=replace(b.support, grid=replace(GRID, frame="other")))
        with self.assertRaisesRegex(ValueError, "Mixed"):
            inspect_assembly({"a": a, "b": other}, rule)

    def test_resolution_loss_and_split(self):
        for expected, case in [
            ("stable", part("a", 1, 2)),
            ("split", part("a", 1, 4)),
            ("fewer", part("a", 1, 2, pieces=2)),
            ("dropout", part("a")),
        ]:
            result = inspect_assembly({"a": case}, [])[0]
            self.assertEqual(result.evidence["change"], expected)
            self.assertEqual(result.status, "clear" if expected == "stable" else "flag")

    def test_identity_and_unavailable_evidence(self):
        a = np.array([[True, True, False]])
        b = np.array([[False, True, True]])
        row = identify("a", {"a": a, "b": b}, ["b"])
        self.assertEqual(row.status, "flag")
        self.assertEqual(row.evidence["exclusive"], 1)
        self.assertEqual(identify("a", {"a": a}, ["b"]).status, "unverified")
        with self.assertRaisesRegex(ValueError, "aligned"):
            identify("a", {"a": a, "b": b.T}, ["b"])

    def test_full_plane_crop_contact_and_paths(self):
        target = np.array([[False, False], [True, True]])
        full = np.ones_like(target)
        air = np.array([[True, False], [False, False]])
        window = np.array([[False, False], [True, False]])
        cut = Cut(1, {"a": target}, full, ~full, 3, 3)
        task = Task(("a",), outlines=("a",))
        changed = Cut(2, cut.masks, window, air, 2, 3)
        missing = replace(changed, frame=3, masks={})
        empty = replace(cut, frame=4, masks={"a": ~full})
        result = validate(task, {"a": part("a", 0, 1)}, [cut, changed, missing, empty])
        self.assertTrue(all(x.status == "clear" for x in result[1]))
        self.assertEqual([x.status for x in result[2]], ["flag", "flag", "flag"])
        self.assertEqual(result[2][-1].evidence, dict(blocked=1, total=1, rays=1, interrupted=1))
        self.assertEqual(result[3][-2].status, "unverified")
        self.assertEqual(result[4][-2].status, "flag")
        self.assertEqual(result[4][-1].status, "unverified")
        with self.assertRaisesRegex(ValueError, "Misaligned"):
            validate(task, {}, [replace(cut, air=air[:1])])

    def test_trace_break_and_legitimate_join(self):
        a = part("a", 0, 1, 2)
        b = part("b", 2, 3, 4)
        m = np.array([[True, False, True]])
        cut = Cut(1, {"a": m}, np.ones_like(m), np.zeros_like(m), 1, 1)
        result = validate(
            Task(("a",), rules=(("a", "b", "single-join"),), groups=(("a", 1),)),
            {"a": a, "b": b},
            [cut],
        )
        self.assertEqual(result[0][-1].status, "clear")
        self.assertEqual(result[1][1].evidence["groups"], 2)
        self.assertEqual(result[1][1].status, "flag")

    def test_rollback_reach_and_incomplete_comparison(self):
        x = Frame(1, "a" * 64, "b" * 64, 1)
        y = replace(x, map="c" * 64)
        base = {"a": [x], "b": [x]}
        trial = {"a": [y], "b": [y]}
        scope = {"a": 1, "b": 1}
        result = compare_sweeps(scope, base, trial, base, targets={"a"})
        self.assertEqual([r.status for r in result], ["clear", "flag"])
        self.assertEqual(result[1].evidence["outside"], 1)
        result = compare_sweeps(scope, base, trial, {"a": [y]}, targets={"a"})
        self.assertEqual(result[0].evidence["rollback"], 1)
        self.assertEqual(result[1].status, "unverified")
        self.assertEqual(
            compare_sweeps(scope, base, {"a": [replace(x, frame=2)]}, base, targets=set())[
                0
            ].status,
            "unverified",
        )
        with self.assertRaisesRegex(ValueError, "SHA"):
            replace(x, scan="bad")


class TriageTests(unittest.TestCase):
    def test_island_mass_and_adjacency(self):
        task = Task(("a",))
        grid = Grid("x", (105, 2, 1), (1.0, 1.0, 1.0))

        def classify(mask, pieces=1):
            a = Part(Occupancy.from_mask(grid, "a", mask), pieces)
            return route(task, {0: inspect_assembly({"a": a}, [])})[0][0]

        mask = np.zeros((1, 2, 105), bool)
        mask[0, 0, :99] = True
        mask[0, 0, 103] = True
        self.assertEqual(classify(mask)["review"], "diagnostic")
        mask[0, 0, 104] = True
        self.assertEqual(classify(mask)["review"], "flag")
        mask[0, 0, 103:] = False
        mask[0, 1, 99] = True
        self.assertEqual(classify(mask)["review"], "diagnostic")
        self.assertEqual(classify(mask, 2)["review"], "flag")
        self.assertEqual(classify(np.zeros_like(mask))["review"], "flag")

    def test_context_and_collective_landmark(self):
        m = np.ones((2, 4), bool)
        masks = {"a": m, "b": ~m, "c": ~m}
        cut = Cut(1, masks, m, ~m, 4, 4)
        task = Task(("a", "b", "c"), context=("c",), alternatives=("a", "b"))

        def planes(t):
            result = route(t, validate(t, {}, [cut]))
            return {x["subject"]: x["review"] for x in result[1] if x["check"] == "plane"}

        self.assertEqual(planes(task)["b"], "diagnostic")
        self.assertEqual(planes(task)["c"], "diagnostic")
        self.assertEqual(planes(replace(task, minimum=2))["b"], "flag")
        self.assertEqual(planes(replace(task, context=()))["c"], "flag")
        with self.assertRaises(ValueError):
            validate(replace(task, minimum=3), {}, [cut])

    def test_distinguish_shadow_from_obstruction(self):
        target = np.ones((3, 20), bool)
        target[0] = False
        air = np.zeros_like(target)
        air[2, :] = True  # Air behind the first target sample.
        air[0, 0] = True
        cut = Cut(1, {"a": target}, np.ones_like(air), air, 19, 20)
        task = Task(("a",))

        def check(t, station):
            return route(t, validate(t, {}, [station]))[1]

        aperture, _, path = check(task, cut)
        self.assertEqual(aperture["review"], "diagnostic")
        self.assertEqual(path["evidence"]["interrupted"], 1)
        self.assertEqual(path["review"], "diagnostic")
        air[0, 1] = True
        aperture, _, path = check(task, replace(cut, supported=18))
        self.assertEqual(aperture["review"], "flag")
        self.assertEqual(path["review"], "flag")
        for t in (replace(task, shadows=("a",)), replace(task, map_only=True)):
            self.assertEqual(check(t, cut)[2]["review"], "diagnostic")
            self.assertEqual(check(t, replace(cut, masks={"a": ~cut.window}))[1]["review"], "flag")

    def test_zero_targets_and_fragmented_traces(self):
        mask = np.ones((1, 101), bool)
        mask[0, 99] = False
        cut = Cut(1, {"a": mask}, np.ones_like(mask), np.zeros_like(mask), 1, 1)

        def result(expected):
            t = Task(("a",), groups=(("a", expected),))
            return route(t, validate(t, {}, [cut]))[1][1]["review"]

        self.assertEqual(result(1), "diagnostic")
        self.assertEqual(result(3), "flag")
        mask[0, 98] = False
        self.assertEqual(result(1), "flag")
        mask[:] = False
        self.assertEqual(result(1), "flag")

    def test_assembly_groups_by_geometry_and_registration(self):
        task = Task(("a",), rules=(("a", "b", "separate"),))
        rows = route(
            task, {0: inspect_assembly({"a": part("a", 0), "b": part("b", 0)}, task.rules)}
        )
        self.assertEqual(rows[0][-1]["review"], "assembly")
        case = dict(
            region="r",
            variant=None,
            patch=None,
            pairPins={"a separate b": ["1", "2"]},
            findings=rows,
        )
        cases = {
            "first": case,
            "second": dict(case, patch="p"),
            "third": dict(case, variant="v"),
            "fourth": dict(case, pairPins={"a separate b": ["1", "3"]}),
        }
        reviews = assembly_reviews(cases)
        self.assertEqual(len(reviews), 2)
        self.assertEqual(len(reviews[0]["relationships"]), 2)
        self.assertEqual(reviews[0]["relationships"][0]["presets"], {"first": None, "second": "p"})


if __name__ == "__main__":
    unittest.main()
