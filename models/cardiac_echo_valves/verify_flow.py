"""Independently audit finite aortic flow, clock limits, and calcific visibility."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from verify_geometry import body_for, packed, section


def unit(direction):
    return direction / np.linalg.norm(direction)


def prepare(triangles, direction):
    v = np.asarray(triangles)
    edge1, edge2 = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]
    p = np.cross(direction, edge2)
    determinant = np.einsum("ij,ij->i", edge1, p)
    good = abs(determinant) > 1e-8
    return v[good, 0], edge1[good], edge2[good], p[good], 1 / determinant[good], direction


def hits(mesh, points, upper=1e9):
    v, e1, e2, p, inv, ray = mesh
    answers = []
    for batch in np.array_split(
        np.asarray(points).reshape(-1, 3), max(1, math.ceil(len(points) / 70))
    ):
        slide = batch[:, None, :] - v
        u = (slide * p).sum(axis=2) * inv
        wedge = np.cross(slide, e1)
        w = (wedge * ray).sum(axis=2) * inv
        t = (e2 * wedge).sum(axis=2) * inv
        answers.extend(((u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-7) & (t < upper)).sum(axis=1))
    return np.asarray(answers)


def loaded(state, id):
    body = state["loaded"][id]
    return np.asarray(body["positions"]).reshape(-1, 3)[np.asarray(body["indices"]).reshape(-1, 3)]


def triangles(parts, indices, prefix):
    return np.concatenate(
        [
            np.asarray(part["positions"] if isinstance(part, dict) else part).reshape(-1, 3)[
                indices[id]
            ]
            for id, part in parts.items()
            if id.startswith(prefix)
        ]
    )


def active_corridor(model, tiles, check_direction, stations, open_point, radius):
    steps = np.arange(0, 2 * np.pi, np.pi / 24)
    across = unit(np.cross(check_direction, [1, 0, 0]))
    span = np.cross(check_direction, across)
    disk = np.cos(steps)[:, None] * across + np.sin(steps)[:, None] * span
    endpoints = open_point + stations[:, None] * check_direction
    points = np.concatenate(
        [endpoints[:, None, :], endpoints[:, None, :] + radius[:, None, None] * disk], axis=1
    )
    sample = points.reshape(-1, 3)
    occupancy = {id: hits(tissue, sample) % 2 == 1 for id, tissue in tiles.items()}
    shared_lumen = np.logical_or(occupancy["aorta"], occupancy["lvot"])
    assert shared_lumen.all(), "A finite corridor sample leaves both connected blood volumes"
    assert occupancy["lvot"][:49].all() and occupancy["aorta"][-49:].all()
    overlap = np.reshape(np.logical_and(occupancy["aorta"], occupancy["lvot"]), (-1, 49)).all(
        axis=1
    )
    assert overlap.any(), "The entire corridor must cross shared LVOT/Ao blood"
    bore = np.concatenate([np.zeros((1, 3)), disk * radius[0], disk * radius[0] * 0.5])
    strikes = hits(model, endpoints[0] + bore, stations[-1] - stations[0])
    assert not strikes.any(), "A cusp or deposit intersects the finite inlet orifice"
    return {
        "sampleCount": len(sample),
        "parallelApertureRays": len(bore),
        "lvotSamples": int(occupancy["lvot"].sum()),
        "aortaSamples": int(occupancy["aorta"].sum()),
        "completeOverlapStationsMm": stations[overlap].tolist(),
    }


def beam_intersection(start, beam, center, axis, radius, peak, high_speed_start):
    # Solve each ray's closest approach to the finite central jet cylinder.
    param = np.linalg.lstsq(np.column_stack((beam, -axis)), center - start, rcond=None)[0]
    imaging, jet = start + param[0] * beam, center + param[1] * axis
    distance = float(np.linalg.norm(imaging - jet))
    assert -9 < param[1] < 4 and distance < 0.68 * radius
    non_axial = math.sqrt(1 - float(beam @ axis) ** 2)
    half = math.sqrt(radius**2 - distance**2) / non_axial
    high_speed_station = max(high_speed_start, float(param[1]))
    high_speed_offset = math.hypot(
        distance, non_axial * (high_speed_station - float(param[1])) / abs(float(beam @ axis))
    )
    assert high_speed_offset < 0.68 * radius
    return {
        "beamDepthMm": float(param[0]),
        "jetAxialMm": float(param[1]),
        "closestSeparationMm": distance,
        "beamChordMm": 2 * half,
        "beamEchoMm": imaging.tolist(),
        "towardPositivePeakMps": -peak * float(beam @ axis),
        "acuteAngleDeg": math.degrees(math.acos(abs(float(beam @ axis)))),
        "peakEligibleJetAxialMm": high_speed_station,
        "peakEligibleRadialDistanceMm": high_speed_offset,
    }


def exact_cusp_margin(tissue, center, axis, across, span):
    """Clearance from the finite bore to the projection of every tissue triangle."""
    translated = tissue - center
    axial = translated @ axis
    relevant = (axial.max(axis=1) > -9) & (axial.min(axis=1) < 20)
    planar = translated[relevant] @ np.column_stack((across, span))
    start = planar.reshape(-1, 2)
    end = np.roll(planar, -1, axis=1).reshape(-1, 2)
    delta = end - start
    length2 = np.einsum("ij,ij->i", delta, delta)
    scale = np.clip(-np.einsum("ij,ij->i", start, delta) / np.maximum(length2, 1e-20), 0, 1)
    radial = np.linalg.norm(start + delta * scale[:, None], axis=1).reshape(-1, 3).min(axis=1)
    signed = (start[:, 0] * end[:, 1] - start[:, 1] * end[:, 0]).reshape(-1, 3)
    inside = np.logical_or((signed > 1e-12).all(axis=1), (signed < -1e-12).all(axis=1))
    radial[inside] = 0.0
    outer = 1.15 + 1.05 * np.maximum(0, axial[relevant].max(axis=1) - 4) / 16
    return float((radial - outer).min())


def dense_ejection(
    fixture, index, center, axis, azimuth, span, footprint, stations, radius, gate, direction
):
    """Reimport each counted phase and check both tissue clearance and PW eligibility."""
    window_start, window_end = fixture["asClock"]["registeredEjection"]
    aorta = prepare(loaded(fixture["states"]["0.2"], "aorta-lumen"), direction)
    interval = stations[::4]
    sector = np.linspace(0, 2 * np.pi, 17)[:-1]
    ring = np.cos(sector)[:, None] * azimuth + np.sin(sector)[:, None] * span
    corridor = (
        center
        + interval[:, None, None] * axis
        + np.concatenate(
            [
                np.zeros((len(interval), 1, 3)),
                radius[::4, None, None] * ring,
            ],
            axis=1,
        )
    )
    points = corridor.reshape(-1, 3)
    native_aorta = hits(aorta, points) % 2 == 1
    checked, screens, displacement = {}, {}, []
    previous = None
    for phase, state in fixture["ejectionStates"].items():
        cusp = triangles(state["valve"], index, "as-")
        model = prepare(cusp, axis)
        screens[phase] = bool(not hits(model, footprint, upper=29).any())
        if not window_start <= float(phase) <= window_end:
            continue
        margin = exact_cusp_margin(cusp, center, axis, azimuth, span)
        if previous is not None:
            displacement.append(float(np.linalg.norm(cusp - previous, axis=2).max()))
        previous = cusp
        port = state["lvot"]
        lumen = np.asarray(port["positions"]).reshape(-1, 3)[
            np.asarray(port["indices"]).reshape(-1, 3)
        ]
        lvot = prepare(lumen, direction)
        native_lvot = hits(lvot, points) % 2 == 1
        overlap = np.logical_and(native_aorta, native_lvot).reshape(corridor.shape[:2]).all(axis=1)
        both = np.logical_or(native_aorta, native_lvot)
        actual_pw = hits(lvot, gate) % 2 == 1
        assert screens[phase] and both.all() and overlap.any() and actual_pw.all(), phase
        checked[phase] = {
            "cuspBoreClearanceMm": margin,
            "nativeCorridorSamples": len(both),
            "nativeClearPwSamples": int(actual_pw.sum()),
        }
    span_margin = min(row["cuspBoreClearanceMm"] for row in checked.values())
    maximum_step = max(displacement)
    assert span_margin > 2 * maximum_step, (span_margin, maximum_step)
    assert math.isclose(float(next(iter(checked))), window_start) and math.isclose(
        float(next(reversed(checked))), window_end
    )
    return screens, {
        "registeredOpenPhase": [window_start, window_end],
        "densePhaseStep": 0.00125,
        "samples": checked,
        "minimumBoreClearanceMm": span_margin,
        "largestAdjacentCuspPointMotionMm": maximum_step,
    }


def protected_profile(phases, control, span):
    def interpolate(grid):
        times, speeds = np.asarray(control).T
        indexes = np.clip(np.searchsorted(times, grid), 1, len(times) - 1)
        line = np.clip((grid - times[indexes - 1]) / (times[indexes] - times[indexes - 1]), 0, 1)
        return speeds[indexes - 1] + (speeds[indexes] - speeds[indexes - 1]) * line * line * (
            3 - 2 * line
        )

    start, end = span
    grid = np.arange(6000) / 6000 + 0.5 / 6000
    values = abs(interpolate(start + grid * (end - start)))
    return {
        "vtiCm": float(values.mean() * (end - start) * phases),
        "meanGradientMmHg": float((4 * (values / 100) ** 2).mean()),
        "peakMps": float(values.max() / 100),
    }


def signed_clock(clock, profiles, beams, checked):
    phases, seconds = np.asarray(clock["asClockAnchors"]).T
    legacy_beat = profiles["beatSeconds"]
    assert (
        np.all(np.diff(phases) > 0) and np.all(np.diff(seconds) > 0) and seconds[-1] == legacy_beat
    )
    mapped = {}
    for key in ("cw", "pw"):
        knots = np.asarray(profiles[key])
        physical = knots[:, 0] * legacy_beat
        inverse = np.interp(physical, seconds, phases)
        assert (
            checked["registeredOpenPhase"][0]
            <= inverse[0]
            <= inverse[-1]
            <= checked["registeredOpenPhase"][1]
        )
        round_trip = np.interp(inverse, phases, seconds)
        assert np.allclose(round_trip, physical, atol=1e-12, rtol=0)
        velocity = np.abs(knots[:, 1])
        if key == "cw":
            peak = velocity.max() / 100
            ray_profiles = {
                sample: velocity * row["towardPositivePeakMps"] / peak
                for sample, row in beams.items()
            }
        else:
            ray_profiles = {"a5c-doppler-lvot": -velocity}
        mapped[key] = {
            "endpointsSeconds": physical[[0, -1]].tolist(),
            "anatomicPhaseAtEndpoints": inverse[[0, -1]].tolist(),
            "roundTripMaxSeconds": float(np.abs(round_trip - physical).max()),
            "profiles": {
                id: protected_profile(1, np.column_stack((physical, v)), physical[[0, -1]])
                for id, v in ray_profiles.items()
            },
        }
        peak_stamp = float(physical[velocity.argmax()])
        # The limited recordings explicitly miss the maximum region. A
        # complete-envelope consumer must withhold every derived number.
        if key == "cw":
            lost_in_limited = 0.13 * legacy_beat < peak_stamp < 0.30 * legacy_beat
            assert lost_in_limited
            assert math.isclose(
                physical[-1] - physical[0], clock["asEjectionSeconds"], abs_tol=1e-12
            )
            for id in ray_profiles:
                mapped[key]["profiles"][id]["limitedUnavailable"] = [
                    "peak",
                    "meanGradient",
                    "vti",
                    "ratio",
                    "effectiveArea",
                ]
    return {
        "proposedOnly": True,
        "passDenseGeometryAndClockMath": True,
        "anchorsPhaseSeconds": clock["asClockAnchors"],
        "beatSeconds": legacy_beat,
        "originalAndProposedTwoBeatSeconds": 2 * legacy_beat,
        **mapped,
    }


def lvot_inner_diameter(chapter, state):
    reference = np.asarray(state["diameterRing"])
    center = reference.mean(axis=0)
    normal = np.asarray(chapter["plane"]["normal"])
    origin = np.asarray(chapter["plane"]["origin"])
    assert abs((center - origin) @ normal) < 1e-6
    chord = unit(np.cross(normal, unit(np.cross(reference[0] - center, reference[7] - center))))
    inner = state["loaded"]["lvot-lumen"]
    vessel = Trimesh(
        np.asarray(inner["positions"]).reshape(-1, 3),
        np.asarray(inner["indices"]).reshape(-1, 3),
        process=False,
    )
    segments = mesh_plane(vessel, normal, origin)
    perpendicular = np.cross(chord, normal)
    signed = (segments - center) @ perpendicular
    valid = (signed[:, 0] < 0) != (signed[:, 1] < 0)
    a = signed[valid, 0]
    b = signed[valid, 1]
    crossings = segments[valid, 0] + (
        (a / (a - b))[:, None] * (segments[valid, 1] - segments[valid, 0])
    )
    distances = (crossings - center) @ chord
    lengths = np.array([distances[distances < 0].max(), distances[distances > 0].min()])
    tips = center + lengths[:, None] * chord
    target = np.array([-10.5, 10.5])
    errors = np.abs(lengths - target)
    assert errors.max() <= 0.5 and abs(lengths[1] - lengths[0] - 21) <= 0.5
    return {
        "frame": chapter["evidenceFrame"],
        "requestedOrthogonalDiameterMm": 21,
        "measuredMm": float(lengths[1] - lengths[0]),
        "endpointErrorsMm": errors.tolist(),
        "actualTipsEchoMm": tips.tolist(),
        "referenceTipsEchoMm": (center + target[:, None] * chord).tolist(),
    }


def flow_checks(fixture, saved, index):
    case = next(row for row in saved["cases"] if row["id"] == "echo-aortic-stenosis")
    acq = {chapter["id"]: chapter for chapter in case["acquisitions"]}
    jet = fixture["aorticCorridor"]
    center, endpoint = np.asarray(jet["orifice"]), np.asarray(jet["outlet"])
    axis = unit(endpoint - center)
    assert np.array_equal(axis, jet["axis"]) or np.allclose(axis, jet["axis"], atol=1e-14)
    root = fixture["aorticRoot"]
    difference = center - root["center"]
    eccentric = np.linalg.norm(difference - np.asarray(root["axis"]) * (difference @ root["axis"]))
    assert 1.4 < eccentric < 1.5
    extent = np.arange(-9, 20.005, 0.2)
    radius = 1.15 + 1.05 * np.maximum(0, extent - 4) / 16
    azimuth = unit(np.cross(axis, [1, 0, 0]))
    span = np.cross(axis, azimuth)
    angles = np.arange(48) * 2 * np.pi / 48
    border = 1.15 * (np.cos(angles)[:, None] * azimuth + np.sin(angles)[:, None] * span)
    footprint = center - 9 * axis + np.concatenate([np.zeros((1, 3)), border, border * 0.5])
    direction = unit(np.array([0.51, 0.44, 0.74]))
    evidence = {}
    for key in ["0.18", "0.2"]:
        state = fixture["states"][key]
        tissue = prepare(triangles(state["parts"], index, "as-"), axis)
        vessels = {
            "aorta": prepare(loaded(state, "aorta-lumen"), direction),
            "lvot": prepare(loaded(state, "lvot-lumen"), direction),
        }
        evidence[key] = active_corridor(tissue, vessels, axis, extent, center, radius)
        assert not hits(tissue, footprint, upper=29).any()
    beams = {}
    for key, expected in [
        ("a5c-doppler-aortic", -3.59),
        ("right-parasternal-doppler-aortic", +4.54),
    ]:
        sample = acq[key]
        plane = sample["plane"]
        info = beam_intersection(
            np.asarray(plane["origin"]),
            np.asarray(plane["down"]),
            center,
            axis,
            1.15,
            jet["peak"],
            jet["highSpeedStart"],
        )
        assert abs(info["towardPositivePeakMps"] - expected) < 0.001
        assert info["beamDepthMm"] < plane["depth"]
        beams[key] = {"savedFrame": sample["evidenceFrame"], **info}
    midpoint = fixture["states"]["0.2"]
    pw = acq["a5c-doppler-lvot"]
    pw_axis = np.asarray(pw["plane"]["down"])
    pw_center = np.asarray([14, 105, -18])
    pw_distance = float((pw_center - pw["plane"]["origin"]) @ pw_axis)
    assert np.linalg.norm(pw_center - (pw["plane"]["origin"] + pw_distance * pw_axis)) < 1e-8
    pw_width = unit(np.cross(pw_axis, [1, 0, 0]))
    pw_span = np.cross(pw_axis, pw_width)
    ring_points = np.concatenate(
        [
            np.zeros((1, 3)),
            0.7 * (np.cos(angles)[:, None] * pw_width + np.sin(angles)[:, None] * pw_span),
        ]
    )
    samples = (
        pw_center + np.linspace(-1.1, 1.1, 13)[:, None, None] * pw_axis + ring_points
    ).reshape(-1, 3)
    lvot = prepare(loaded(midpoint, "lvot-lumen"), direction)
    ao = prepare(loaded(midpoint, "aorta-lumen"), direction)
    true_gate = hits(lvot, samples) % 2 == 1
    assert true_gate.all() and not (hits(ao, samples) % 2).any()
    assert not (hits(lvot, samples + [25, 0, 0]) % 2).any()
    assert ((samples - center) @ axis).max() < -9
    # A PW peak has an independent Nyquist ceiling. CW uses the whole line.
    nyquist = 1540 * 6000 / (4 * 2e6)
    assert nyquist > 0.969
    assert abs((np.cross(axis, azimuth)) @ axis) < 1e-15
    closed = fixture["states"]["0.35"]
    closed_tissue = prepare(triangles(closed["parts"], index, "as-"), axis)
    closed_screen = hits(closed_tissue, footprint, upper=29)
    assert closed_screen[0] > 0 and np.any(closed_screen)
    wrong_vessel = prepare(loaded(midpoint, "pulmonary-artery-lumen"), direction)
    assert not (hits(wrong_vessel, [center]) % 2).any()
    availability, coupled = dense_ejection(
        fixture, index, center, axis, azimuth, span, footprint, extent, radius, samples, direction
    )
    supported = [float(phase) for phase, works in availability.items() if works]
    waveform = fixture["profiles"]
    ordinary_cw = protected_profile(waveform["beatSeconds"], waveform["cw"], (0.035, 0.4))
    ordinary_pw = protected_profile(waveform["beatSeconds"], waveform["pw"], (0.055, 0.35))
    ratio = ordinary_pw["vtiCm"] / ordinary_cw["vtiCm"]
    assert round(ordinary_cw["vtiCm"], 1) == 109.4
    assert round(ordinary_cw["meanGradientMmHg"]) == 45
    assert round(ordinary_pw["vtiCm"], 1) == 18.8
    assert round(math.pi * 1.05**2 * ratio, 2) == 0.59
    assert round(ratio, 2) == 0.17
    theoretical_limit = 100 * math.sqrt(45 / 4) * (0.35 - 0.055) * waveform["beatSeconds"]
    assert theoretical_limit < ordinary_cw["vtiCm"]
    return {
        "finitePeakPass": True,
        "fullFrozenClockCWEnvelopePass": False,
        "corridorDirection": axis.tolist(),
        "eccentricOffsetMm": float(eccentric),
        "corridorAtEjectionPhases": evidence,
        "beams": beams,
        "pw": {
            "savedFrame": pw["evidenceFrame"],
            "gateCenterEchoMm": pw_center.tolist(),
            "depthMm": pw_distance,
            "lengthMm": 2.2,
            "radiusMm": 0.7,
            "frequencyMHz": 2,
            "prfHz": 6000,
            "nyquistMps": nyquist,
            "allProximalSamplesInLVOT": int(true_gate.sum()),
        },
        "lvotDiameter": lvot_inner_diameter(acq["plax-diameter"], midpoint),
        "negativeChecks": {
            "closedEsCentralBeamStrikes": int(closed_screen[0]),
            "closedEsStrikingParallelRays": int(np.count_nonzero(closed_screen)),
            "offLumenPW": True,
            "neighborPulmonaryLumen": True,
            "perpendicularVelocityMps": 0,
        },
        "frozenClock": {
            "beatSeconds": waveform["beatSeconds"],
            "anatomicAVOpenPhase": [0.055, 0.35],
            "frozenCWEnvelopePhase": [0.035, 0.4],
            "firstLastDenseFiniteCorridorPhase": [min(supported), max(supported)],
            "finiteCorridorScreen": availability,
            "upperVtiCmAt45MmHgForAnyFullAnatomicEjectionEnvelope": theoretical_limit,
            "durationSecondsIfFullAnatomicWindowRetimed": waveform["beatSeconds"]
            * (0.4 - 0.035)
            / (0.35 - 0.055),
            "durationSecondsIfDenseFiniteWindowRetimed": waveform["beatSeconds"]
            * (0.4 - 0.035)
            / (max(supported) - min(supported)),
            "sourceRetimingAuthorized": False,
        },
        "coupledClockGeometricSupport": coupled,
        "proposedPiecewiseClock": signed_clock(fixture["asClock"], waveform, beams, coupled),
        "ordinaryNumerics": {
            "cw": ordinary_cw,
            "pw": ordinary_pw,
            "dimensionlessRatio": ratio,
            "effectiveAreaCm2": math.pi * 1.05**2 * ratio,
        },
    }


def fill_section(body, plane, center, pitch=0.10, pixels=380):
    edges = section(body, plane)
    image = np.zeros((pixels, pixels), dtype=bool)
    positions = center + (np.arange(pixels)[:, None] - pixels // 2) * pitch
    for row, y in enumerate(positions[:, 1]):
        a = edges[:, 0]
        b = edges[:, 1]
        crossed = (a[:, 1] > y) != (b[:, 1] > y)
        left, right = a[crossed], b[crossed]
        strikes = left[:, 0] + (y - left[:, 1]) * (right[:, 0] - left[:, 0]) / (
            right[:, 1] - left[:, 1]
        )
        image[row] = (positions[:, 0, None] < strikes).sum(axis=1) % 2 == 1
    return image


def grayscale(fixture, index, directory):
    frames = {}
    for name, phase in [("psax-av", "0.2"), ("plax", "0.2"), ("plax", "0.35")]:
        state = fixture["states"][phase]
        plane = fixture["planes"][name]
        project = np.asarray([plane["right"], plane["down"]])
        center = project @ (np.asarray(fixture["aorticRoot"]["center"]) - plane["origin"])
        frame_pair = []
        for variant, prefix in [("mobile normal", "aortic-cusp"), ("restricted", "as-")]:
            labels = np.zeros((380, 380), dtype=np.uint8)
            for id, part in state["parts"].items():
                if id.startswith(prefix):
                    labels[fill_section(body_for(part, index[id]), plane, center)] = (
                        2 if "calcific" in id else 1
                    )
            values = np.asarray([23, 87, 215])[labels]
            scatter = np.random.default_rng(120).normal(0, 4, values.shape)
            image = Image.fromarray(
                np.rint(np.clip(values + scatter, 0, 255)).astype(np.uint8), "L"
            )
            frame_pair.append((variant, image))
            if variant == "restricted":
                calcific, cusp = np.asarray(image)[labels == 2], np.asarray(image)[labels == 1]
                assert len(calcific) > 60 and len(cusp) > 150
                assert float(np.percentile(calcific, 5)) > float(np.percentile(cusp, 95)) + 75
                frames[f"{name}/{phase}"] = {
                    "scaleMmPerPixel": 0.10,
                    "calcificPixels": len(calcific),
                    "cuspPixels": len(cusp),
                    "calcificMedian": float(np.median(calcific)),
                    "cuspMedian": float(np.median(cusp)),
                    "mode": "independent pretrial grayscale section; model intensities",
                }
        panel = Image.new("RGB", (760, 420), "#14181c")
        painter = ImageDraw.Draw(panel)
        for i, (title, image) in enumerate(frame_pair):
            panel.paste(image.convert("RGB"), (i * 380, 40))
            painter.text((i * 380 + 10, 10), f"{name.upper()} {phase} | {title}", fill="white")
        panel.save(directory / f"{name}-{phase}.png", optimize=True)
    return frames


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("fixture", type=Path)
    args.add_argument("frozen", type=Path)
    args.add_argument("exports", type=Path)
    args.add_argument("output", type=Path)
    parsed = args.parse_args()
    parsed.output.mkdir(parents=True, exist_ok=True)
    fixture, saved = (json.loads(path.read_text()) for path in (parsed.fixture, parsed.frozen))
    index = {path.stem: packed(path)[1] for path in parsed.exports.glob("*.mesh")}
    checks = flow_checks(fixture, saved, index)
    checks["grayscale"] = grayscale(fixture, index, parsed.output)
    (parsed.output / "flow.json").write_text(json.dumps(checks, indent=2) + "\n")


if __name__ == "__main__":
    main()
