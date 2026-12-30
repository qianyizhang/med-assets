"""Small registered surfaces. No scanner, scene files, service or private fixtures."""

import subprocess
from dataclasses import replace
from hashlib import sha256
from math import nan
from sys import executable

import numpy as np
import pytest

from assetkit.calibration import (
    Axial,
    Dimension,
    Fixed,
    Frame,
    Metric,
    Motion,
    Pair,
    Part,
    Radial,
    Scale,
    Site,
    Source,
    State,
    calibrate,
    distance_mm,
    surface_contacts,
)
from assetkit.entities import BytePin, CoordinateFrame
from assetkit.occupancy import Grid, Occupancy

ORIGIN = (0.0, 0.0, 0.0)
FRAME = Frame(
    "fixture",
    "one",
    CoordinateFrame(
        convention="anatomy-local-mm",
        units="mm",
        axes=("right-handed", "+X left", "+Y posterior", "+Z superior"),
        evidence="fixture XYZ",
    ),
)
VERTICES = np.array([[0.0, 0, 0], [3, 0, 0], [0, 3, 0]])
FACES = np.array([[0, 1, 2]])


def part(name="plate", xyz=ORIGIN, vertices=VERTICES, faces=FACES, uses=()):
    points = vertices + xyz
    data = points.tobytes() + faces.tobytes()
    pin = BytePin(sha256(data).hexdigest(), len(data))
    return Part(name, FRAME, Source(f"fixture/{name}", pin, data), points, faces, uses)


def test_identity_is_a_true_noop_and_buffers_are_owned():
    a = part()
    points = a.vertices.copy()
    p = replace(a, vertices=points)
    points[:] = nan
    with pytest.raises(ValueError):
        p.vertices.setflags(write=True)
    states = (State("A", (p,), (Site("pin", ("plate",), (1, 1, 0), 0),)),)
    report = calibrate(states, (Motion(("plate",), ORIGIN, offsets=((0, 0, 2),)),))
    assert report.status == "unchanged" and report.result is states
    assert report.selected == 0 and len(report.trials) == 1 and report.options == 2
    assert not report.trials[0].changes
    assert distance_mm(p, (1, 1, 2)) == 2
    assert distance_mm(p, (2, 2, 0)) == pytest.approx(0.5**0.5)
    assert distance_mm(p, (0, -2, 0)) == 2


def test_translation_recovery_repeatability_and_scoped_contradiction():
    states = (
        State(
            "A",
            (part(), part("loose", (0, 0, 2))),
            (Site("join", ("plate", "loose"), (1, 1, 0), 0.05),),
        ),
    )
    motion = Motion(("loose",), ORIGIN, offsets=tuple((0.0, 0.0, float(z)) for z in range(-3, 4)))
    report = calibrate(states, (motion,), max_options=7)
    assert report.options == 7
    assert report.status == "proposed" and report.selected is not None
    assert report.trials == calibrate(states, (motion,)).trials
    assert report.trials[report.selected].transforms[0].offset == (0, 0, -2)
    assert report.result[0].parts[1].geometry == states[0].parts[0].geometry
    assert states[0].parts[1].vertices[0, 2] == 2
    blocked = calibrate(states, (replace(motion, offsets=((0, 0, -1),)),))
    assert blocked.status == "contradiction" and blocked.witnesses and blocked.result is states
    missed = calibrate(states, (replace(motion, offsets=((0, 0, 3),)),))
    assert missed.status == "no-proposal" and missed.result is states and not missed.witnesses
    with pytest.raises(ValueError, match="budget"):
        calibrate(states, (motion,), max_options=2)


def test_a_point_on_a_cap_does_not_locate_the_cap_center():
    # A tangential displacement leaves the target on the surface.
    goal = (1, 1, 0)
    match = Site("surface", ("plate",), goal, 0.05)
    initial = State("A", (part(xyz=(-3, 0, 0)),), (match,))
    options = (Motion(("plate",), ORIGIN, offsets=((2, 0, 0), (3, 0, 0), (4, 0, 0))),)
    surface = calibrate((initial,), options)
    assert surface.selected == 1 and sum(t.feasible for t in surface.trials) == 3
    center = Metric(
        "center",
        lambda parts: float(np.linalg.norm(parts["plate"].vertices.mean(0) - goal)),
        "mm",
        0,
        0.05,
    )
    constrained = calibrate((replace(initial, rules=(match, center)),), options)
    assert constrained.selected == 2 and sum(t.feasible for t in constrained.trials) == 1


def test_uniform_scale_keeps_its_explicit_pivot():
    bound = Scale(1.1, 1.5, "independent fixture dimensions")
    state = State(
        "A",
        (part(xyz=(10, 5, 8)),),
        (
            Fixed("pivot", "plate", (0,)),
            Dimension("width", ("plate", 0), ("plate", 1), 4.5, 4.5),
        ),
    )
    motion = Motion(
        ("plate",),
        (10, 5, 8),
        factors=((1.5, 1.5, 1.5),),
        bounds=(bound, bound, bound),
        stretch=(1, 1.5),
    )
    report = calibrate((state,), (motion,))
    assert report.status == "proposed"
    np.testing.assert_array_equal(report.result[0].parts[0].vertices, VERTICES * 1.5 + (10, 5, 8))


def test_fewer_affected_uses_precedes_shorter_motion():
    state = State(
        "A",
        (part("a", uses=("one",)), part("b", (1, 0, 0), uses=("one", "two"))),
        (Dimension("span", ("a", 0), ("b", 0), 2, 2),),
    )
    report = calibrate(
        (state,),
        (
            Motion(("a",), ORIGIN, offsets=((3, 0, 0),)),
            Motion(("b",), ORIGIN, offsets=((1, 0, 0),)),
        ),
    )
    assert report.selected is not None
    chosen = report.trials[report.selected]
    assert chosen.rank[:3] == (1, 1, 3) and chosen.affected_uses == ("one",)
    assert any(t.feasible and t.rank[:3] == (2, 1, 1) for t in report.trials)


def test_linked_rotation_and_protected_state_cannot_trade():
    rules = (
        Site("target", ("plate",), (-2, 0, 0), 1e-8),
        Fixed("pivot", "plate", (0,)),
        Dimension("thickness", ("plate", 1), ("lining", 1), 1, 1),
    )
    a = State("A", (part(), part("lining", (0, 0, 1))), rules)
    pose = Motion(("plate", "lining"), ORIGIN, axis=(0, 0, 1), degrees=(15.0, 45.0, 90.0, 120.0))
    proposed = calibrate((a,), (pose,))
    assert proposed.selected is not None
    win = proposed.trials[proposed.selected]
    assert win.transforms[0].degrees == 90 and len(win.changes) == 2
    b = State("B", a.parts, (Fixed("rest", "lining", (1,)),))
    blocked = calibrate((a, b), (pose,))
    assert blocked.status == "no-proposal" and blocked.result[0] is a
    assert any(
        t.checks[0].result == "pass" and t.checks[-1].result == "reject" for t in blocked.trials
    )


def test_scale_alone_move_alone_and_supported_combination():
    state = State(
        "A",
        (part(),),
        (
            Dimension("length", ("plate", 0), ("plate", 1), 6, 6),
            Dimension("width", ("plate", 0), ("plate", 2), 3, 3),
            Site("seat", ("plate",), (0, 0, 1), 1e-7),
        ),
    )
    bound = Scale(1.2, 2.0, "fixture measurement")
    motion = Motion(
        ("plate",),
        ORIGIN,
        offsets=((0, 0, 1),),
        factors=((2, 2, 2), (2, 1, 1)),
        bounds=(bound, bound, bound),
        stretch=(0.5, 2),
    )
    report = calibrate((state,), (motion,))
    assert len(report.trials) == 6 and report.selected is not None
    assert sum(t.feasible for t in report.trials) == 1
    fit = report.trials[report.selected].transforms[0]
    assert fit.factors == (2, 1, 1) and fit.offset == (0, 0, 1)
    rotated = replace(
        motion,
        factors=((1, 2, 1),),
        bounds=(None, bound, None),
        basis=((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    )
    assert calibrate((state,), (rotated,)).status == "proposed"
    strained = calibrate((state,), (replace(motion, stretch=(0.7, 1.7)),))
    assert strained.status == "no-proposal" and any(t.errors for t in strained.trials)
    with pytest.raises(ValueError, match="Unsupported"):
        replace(motion, bounds=(bound, None, None))
    with pytest.raises(ValueError, match="Unsupported"):
        replace(motion, factors=((2.1, 1, 1),))
    with pytest.raises(ValueError, match="evidence"):
        Scale(0.8, 1.2, "")


@pytest.mark.parametrize("taper", [Axial((1, 0, 0), (-4, -1, 0, 3)), Radial(ORIGIN, 0, 3)])
def test_taper_preserves_fixed_end_and_rejects_inversion(taper):
    state = State(
        "A", (part(),), (Fixed("end", "plate", (1,)), Site("seat", ("plate",), (0, 0, 1), 0))
    )
    motion = Motion(
        ("plate",), ORIGIN, offsets=((0, 0, 1), (3, 0, 0)), taper=taper, stretch=(0.5, 1.8)
    )
    report = calibrate((state,), (motion,))
    assert report.status == "proposed" and report.result[0].parts[0].vertices[1, 2] == 0
    assert "inversion" in report.trials[2].errors[0]
    with pytest.raises(ValueError, match="taper"):
        replace(motion, axis=(0, 1, 0), degrees=(10.0,))


def test_invalid_declarations_and_unavailable_measurement():
    p = part()
    with pytest.raises(ValueError, match="pin"):
        Source("bad", p.source.pin, b"wrong")
    with pytest.raises(ValueError, match="millimetres"):
        Frame(
            "fixture",
            "one",
            CoordinateFrame(convention="blender-z-up-m", units="m", evidence="metres"),
        )
    r = Metric("unknown", lambda _parts: nan, "mm", 0, 1)
    with pytest.raises(ValueError, match="subjects"):
        State("A", (p, replace(part("b"), frame=replace(FRAME, subject="two"))), (r,))
    with pytest.raises(ValueError, match="Nonfinite"):
        replace(p, vertices=VERTICES * nan)
    with pytest.raises(ValueError, match="Missing pair"):
        State("A", (p,), (Pair("gap", "plate", "lost"),))
    with pytest.raises(ValueError, match="Invalid triangle"):
        replace(p, faces=np.array([[0, 1, -1]]))
    state = State("A", (p,), (r,))
    assert calibrate((state,)).status == "unverified"
    with pytest.raises(ValueError, match="Incomplete"):
        calibrate((state, State("B", (p, part("b")), (r,))), (Motion(("plate", "b"), ORIGIN),))
    with pytest.raises(ValueError, match="Overlapping"):
        calibrate((state,), (Motion(("plate",), ORIGIN),) * 2)


def test_plain_package_and_cli_keep_optional_readers_lazy():
    subprocess.run(
        [
            executable,
            "-B",
            "-c",
            "import sys, assetkit, assetkit.cli; assert not {'numpy','manifold3d','scipy'} & sys.modules.keys()",
        ],
        check=True,
    )


def box(name, xyz=ORIGIN, size=2.0):
    v = np.array([[x, y, z] for z in (0, size) for y in (0, size) for x in (0, size)])
    f = np.array(
        [
            [0, 2, 3],
            [0, 3, 1],
            [4, 5, 7],
            [4, 7, 6],
            [0, 1, 5],
            [0, 5, 4],
            [2, 6, 7],
            [2, 7, 3],
            [0, 4, 6],
            [0, 6, 2],
            [1, 3, 7],
            [1, 7, 5],
        ]
    )
    return part(name, xyz, v, f)


GRID = Grid(FRAME.id, (12, 6, 6), (1.0, 1.0, 1.0), (0.5, 0.5, 0.5))


def sample(p, grid):
    # Independent cell-center oracle for axis-aligned boxes only.
    xyz = np.indices(grid.dims[::-1])[::-1].transpose(1, 2, 3, 0) * grid.spacing + grid.origin
    return Occupancy.from_mask(
        grid, p.name, np.all((xyz >= p.vertices.min(0)) & (xyz < p.vertices.max(0)), axis=3)
    )


def test_open_surface_and_bad_sampler_cannot_pass():
    state = State(
        "A",
        (part(), box("b")),
        (Pair("gap", "plate", "b"),),
        GRID,
        lambda p, g: Occupancy.from_mask(g, "wrong", np.ones(g.dims[::-1], bool)),
    )
    report = calibrate((state,))
    assert report.status == "unverified"
    assert len(report.trials[0].checks[0].reasons) == 2


def test_clear_solids_can_still_form_a_sampled_bridge():
    pytest.importorskip("manifold3d")
    pytest.importorskip("scipy")
    # A 0.1 mm source gap leaves two columns of face neighbors on this grid.
    parts = (box("a"), box("b", (2.1, 0, 0)))
    pair = Pair("separate", "a", "b")
    state = State("A", parts, (pair,), GRID, sample)
    baseline = calibrate((state,))
    assert baseline.status == "unchanged"
    check = baseline.trials[0].checks[0]
    assert ("face", 4, "pairs") in check.values
    assert check.relationship and check.relationship.cells == check.relationship.mm3 == 0
    assert any("share a face" in r for r in check.reasons)
    strict = replace(state, rules=(replace(pair, require_face_gap=True),))
    motion = Motion(("b",), ORIGIN, offsets=((1, 0, 0), (0.5, 0, 0)))
    result = calibrate((strict,), (motion,))
    assert result.status == "proposed" and result.selected == 2
    assert ("face", 0, "pairs") in result.trials[2].checks[0].values
    assert calibrate((replace(strict, grid=None, sample=None),)).status == "unverified"
    with pytest.raises(ValueError, match="face gap"):
        replace(state, rules=(replace(pair, kind="contain", require_face_gap=True),))


def test_open_crossing_and_coplanar_contact_are_separate_from_occupancy():
    a = part()
    b = part("edge", vertices=np.array([[1, 1, -1], [1, 1, 1], [1, 3, 1]]))
    opts = np.geterr()
    assert next(surface_contacts(a, b)) == (0, 0)
    assert np.geterr() == opts
    assert list(surface_contacts(b, a)) == [(0, 0)]
    assert list(surface_contacts(a, part("touch", (3, 0, 0)))) == [(0, 0)]
    assert list(surface_contacts(a, part("overlap", (1, 1, 0)))) == [(0, 0)]
    # Bounding boxes overlap even though the triangles do not.
    assert not list(surface_contacts(a, part("gap", (2, 2, 0))))
    assert not list(surface_contacts(a, part("above", (0, 0, 1e-6))))
    assert not list(surface_contacts(box("outer"), box("inner", (0.5, 0.5, 0.5), 1)))


def test_surface_metric_can_veto_a_seemingly_feasible_fit():
    edge = part("edge", vertices=np.array([[1, 1, 1], [1, 1, 3], [1, 3, 3]]))
    rule = Metric(
        "open surfaces",
        lambda m: sum(1 for _ in surface_contacts(m["plate"], m["edge"])),
        "pairs",
        0,
        0,
    )
    state = State("A", (part(), edge), (Site("seat", ("plate",), (0, 0, 2), 0), rule))
    report = calibrate((state,), (Motion(("plate",), ORIGIN, offsets=((0, 0, 2),)),))
    assert report.status == "no-proposal"
    assert [c.result for c in report.trials[1].checks] == ["pass", "reject"]
    with pytest.raises(ValueError, match="registered"):
        list(surface_contacts(part(), replace(edge, frame=replace(FRAME, subject="b"))))
    with pytest.raises(ValueError, match="Degenerate"):
        list(surface_contacts(edge, part(vertices=np.zeros((3, 3)))))


def test_closed_contact_and_containment_are_independent_of_sampling():
    pytest.importorskip("manifold3d")
    pytest.importorskip("scipy")
    parts = (box("outer", size=5), box("inner", (1, 1, 1)), box("neighbor", (2.9, 1, 1)))
    rules = (Pair("inside", "inner", "outer", "contain"), Pair("no overlap", "inner", "neighbor"))
    state = State("A", parts, rules, GRID, sample)
    motion = Motion(("inner",), ORIGIN, offsets=((-2, 0, 0), (-0.25, 0, 0), (-0.5, 0, 0)))
    report = calibrate((state,), (motion,))
    assert report.status == "proposed"
    assert report.selected == 2
    hit = report.trials[0].checks[1].relationship
    assert hit and hit.mm3 == pytest.approx(0.4) and hit.cells == 0
    escaped = report.trials[1].checks[0].relationship
    assert escaped and escaped.mm3 == pytest.approx(4.0) and escaped.cells == 0
    assert report.trials[1].checks[1].result == "pass"


def test_smaller_total_contact_must_not_worsen_sibling_or_change_preserved_site():
    pytest.importorskip("manifold3d")
    pytest.importorskip("scipy")
    parts = (box("a"), box("b", (1, 0, 0)), box("c", (3.75, 0, 0)))
    rules = (Pair("target", "a", "b"), Pair("sibling", "b", "c", protect_only=True))
    state = State("A", parts, rules, GRID, sample)
    motion = Motion(("b",), ORIGIN, offsets=((1, 0, 0),))
    report = calibrate((state,), (motion,))
    assert report.status == "no-proposal"
    assert [c.result for c in report.trials[1].checks] == ["pass", "reject"]
    attach = Pair("join", "a", "b", "attachment", ((-1, -1, -1), (3, 3, 3)))
    state = State("B", parts, (attach, Site("target", ("b",), (3.5, 1, 1), 0)), GRID, sample)
    report = calibrate((state,), (replace(motion, offsets=((0.5, 0, 0), (1.5, 0, 0))),))
    assert report.status == "no-proposal"
    assert [t.checks[0].result for t in report.trials] == ["pass", "review", "reject"]
