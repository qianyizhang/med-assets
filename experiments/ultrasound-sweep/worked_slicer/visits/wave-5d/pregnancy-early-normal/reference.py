"""Evaluate registered cuts against authored fields and frozen saved samples."""

import base64
import json
import math
import subprocess

import numpy as np
import trimesh
from scipy.optimize import brentq
from skimage.measure import find_contours

import build_early_pregnancy as authored
from verify_mesh_slicer import contour_error, endpoint_error, loop_segments

MM = 1.5
LIMIT = .5
PITCH = .075
CANONICAL_LABELS = {
    "bladder": "maternal_bladder", "uterus": "uterus", "gestational-rim": "gestational_rim",
    "gestational-sac": "gestational_sac", "amnion": "amnion", "yolk-sac": "yolk_sac",
    "embryo": "embryo", "cardiac-region": "cardiac_region",
    "left-ovary": "ovary", "right-ovary": "ovary",
    "left-follicles": "adnexal follicles", "right-follicles": "adnexal follicles",
}


def packed_affine(xyz):
    x, y, z = xyz
    return x, y, 1.35 + (z - 1.35) * 1.07


def ovary(xyz, side, follicles=False):
    x = {"left": -39, "right": 39}[side]
    if follicles:
        first = authored.ellipsoid(xyz, (x - 2, -17, -9), (3.4, 2.6, 3.4))
        second = authored.ellipsoid(xyz, (x + 3, -17, -12), (2.1, 2.5, 2.2))
        return np.minimum(first, second)
    return authored.ellipsoid(xyz, (x, -17, -10), (10, 6, 7))


FIELDS = {
    "bladder": authored.maternal_bladder,
    "uterus": authored.uterus,
    "gestational-rim": authored.gestational_rim,
    "gestational-sac": authored.gestational_sac,
    "amnion": authored.amnion,
    "yolk-sac": authored.yolk_sac,
    "embryo": lambda xyz: authored.embryo(packed_affine(xyz)),
    "cardiac-region": lambda xyz: authored.cardiac_region(packed_affine(xyz)),
    "left-ovary": lambda xyz: ovary(xyz, "left"),
    "left-follicles": lambda xyz: ovary(xyz, "left", follicles=True),
    "right-ovary": lambda xyz: ovary(xyz, "right"),
    "right-follicles": lambda xyz: ovary(xyz, "right", follicles=True),
}


def scan_points(points, pose):
    offset = np.asarray(points) - MM * np.asarray(pose["contact"])
    return offset @ np.asarray([pose["width"], pose["beam"]]).T


def source_points(points, pose):
    lateral, depth = np.moveaxis(np.asarray(points), -1, 0)
    return (MM * np.asarray(pose["contact"]) + lateral[..., None] * pose["width"]
            + depth[..., None] * pose["beam"])


def source_loops(field, pose):
    width = pose["fieldWidthMm"]
    depth = pose["fieldDepthMm"]
    columns = np.arange(-width / 2, width / 2 + PITCH, PITCH)
    rows = np.arange(0, depth + PITCH, PITCH)
    xx, yy = np.meshgrid(columns, rows)
    array = field(source_points(np.stack([xx, yy], axis=2), pose).transpose(2, 0, 1))
    return [np.column_stack([columns[0] + line[:, 1] * PITCH, line[:, 0] * PITCH])
            for line in find_contours(array, 0)]


def in_field(points, pose):
    return (np.abs(points[:, 0]) <= pose["fieldWidthMm"] / 2) & (
        (points[:, 1] >= 0) & (points[:, 1] <= pose["fieldDepthMm"])
    )


def runtime_edges(loops, pose):
    segments = []
    for a, b in loop_segments([np.asarray(loop) for loop in loops]):
        segments.append(np.linspace(a, b, max(2, int(np.ceil(np.linalg.norm(a - b) / PITCH))), endpoint=False))
    points = np.concatenate(segments) if segments else np.empty((0, 2))
    return points[in_field(points, pose)]


def rasterized_labels(track, chapter, sections, names):
    """Compose sections in the renderer's tissue order on the frozen pixel grid."""
    rows, columns = track["rows"], track["columns"]
    pose = chapter["pose"]
    width, depth = pose["fieldWidthMm"], pose["fieldDepthMm"]
    xs = width * (np.arange(columns) / columns - .5)
    ys = depth * np.arange(rows) / rows
    labels = np.zeros((rows, columns), dtype=np.uint8)
    for part in chapter["parts"]:
        if part not in sections or not sections[part]["loops"]:
            continue
        segments = np.asarray(loop_segments([np.asarray(loop) for loop in sections[part]["loops"]]))
        a, b = segments[:, 0], segments[:, 1]
        for row, y in enumerate(ys):
            scanlines = (a[:, 1] > y) != (b[:, 1] > y)
            aa, bb = a[scanlines], b[scanlines]
            cross = np.sort(aa[:, 0] + (y - aa[:, 1]) * (bb[:, 0] - aa[:, 0]) / (bb[:, 1] - aa[:, 1]))
            labels[row, np.searchsorted(cross, xs) % 2 == 1] = names.index(CANONICAL_LABELS[part])
    world = source_points(np.stack(np.meshgrid(xs, ys), axis=-1), pose)
    probe = chapter["probePoses"][chapter["evidenceFrame"]]
    offset = world - MM * np.asarray(probe["contact"])
    across = np.sum(offset * probe["width"], axis=2)
    along = np.sum(offset * probe["beam"], axis=2)
    tangent = np.tan(np.radians(probe["sectorHalfAngleDeg"]))
    visible = (along >= 0) & (along <= probe["fieldDepthMm"]) & (abs(across) <= probe["fieldWidthMm"] / 2 + along * tangent)
    return np.where(visible, labels, 0)


def frozen_comparison(track, chapter, sections, names):
    rows, columns = track["rows"], track["columns"]
    raster = track["raster"]
    original = np.frombuffer(base64.b64decode(track["labels"]), dtype=np.uint8).reshape(rows, columns)
    candidate = rasterized_labels(track, chapter, sections, names)
    result = {}

    def boundaries(mask):
        lines = [np.column_stack([raster["spanX"] * (line[:, 1] / columns - .5),
                                  raster["spanY"] * line[:, 0] / rows]) for line in find_contours(mask, .5)]
        return np.concatenate(lines) if lines else np.empty((0, 2))

    for part in sections:
        ids = [names.index(CANONICAL_LABELS[part])]
        if part == "embryo":
            ids.append(names.index("cardiac_region"))
        a, b = np.isin(original, ids), np.isin(candidate, ids)
        total = int(a.sum() + b.sum())
        result[part] = {"ordinaryPixels": int(a.sum()), "registeredPixels": int(b.sum()),
                        "dice": int(2 * np.count_nonzero(a & b)) / total if total else None,
                        "contourP95Mm": contour_error(boundaries(a), boundaries(b), LIMIT)["p95Mm"]}
    return result


def chord_roots(field, pose, lateral):
    probes = np.linspace(0, pose["fieldDepthMm"], 2_001)
    direction = np.asarray(pose["beam"])
    base = source_points([lateral, 0], pose)
    signed = field((base + probes[:, None] * direction).T)
    intervals = np.flatnonzero((signed[:-1] <= 0) != (signed[1:] <= 0))
    return [brentq(lambda depth: field(base + depth * direction), probes[index], probes[index + 1])
            for index in intervals]


def signal_configuration(track, pose):
    base = track["chapter"]
    lateral = float(scan_points(base["target"], pose)[0])
    near, _ = chord_roots(FIELDS["cardiac-region"], pose, lateral)
    scale = base["signal"]
    motion_scale = 3.2
    trace = np.asarray(track["signal"]["normalizedDepth"])
    amplitude = np.ceil(max((trace - trace[-1]) * motion_scale) * 100) / 100
    return {"part": "cardiac-region", "lateralMm": lateral, "depthMm": near, "amplitudeMm": float(amplitude),
            "motionScaleMm": motion_scale, "cycles": scale["cycles"], "seconds": scale["seconds"]}


def endpoints_on_mesh(section, mark):
    line = mark["lineMm"]
    point, direction = np.asarray(line["point"]), np.asarray(line["direction"])
    advance = []
    for a, b in loop_segments([np.asarray(loop) for loop in section["loops"]]):
        edge = b - a
        matrix = np.column_stack([direction, -edge])
        if abs(np.linalg.det(matrix)) > 1e-12:
            distance, between = np.linalg.solve(matrix, a - point)
            if 0 <= between < 1:
                advance.append(distance)
    if len(advance) != 2:
        return {"status": "unavailable", "reason": "CRL line does not cross one embryo chord"}
    advance.sort()
    return {"status": "measured", "endpointsMm": [list(point + value * direction) for value in advance],
            "lengthMm": float(np.diff(advance)[0])}


def runtime_cuts(chapters, paths, parts, study, repo, output):
    wanted = {part for row in chapters for part in row["parts"] if not parts[part]["displayOnly"]}
    request = {
        "mmPerUnit": MM,
        "meshes": [
            {"id": part, "path": paths[part].relative_to(repo).as_posix(), "sha256": parts[part]["sha256"]}
            | ({"meshToVoxel": parts[part]["meshToVoxel"]} if "meshToVoxel" in parts[part] else {})
            for part in sorted(wanted)
        ],
        "chapters": [{"id": item["id"], "pose": item["pose"], "marks": [],
                      "parts": [part for part in item["parts"] if part in wanted]} for item in chapters],
    }
    output.write_text(json.dumps(request, indent=2) + "\n")
    return json.loads(subprocess.check_output(["node", study / "mesh-slicer-cuts.mjs", output], cwd=repo))


def check_caliper(track, chapter, sections):
    base = track["chapter"]["measure"]
    expected_world = [base[key] for key in ("b", "a")]
    expected = scan_points(expected_world, chapter["pose"])
    observed = endpoints_on_mesh(sections["embryo"], chapter["marks"][0])
    result = endpoint_error(expected.tolist(), observed, LIMIT, chapter["pose"])
    projected = source_points(expected, chapter["pose"])
    restored_error = np.linalg.norm(projected - expected_world, axis=1)
    field_residual = np.abs(FIELDS["embryo"](np.asarray(expected_world).T))
    result.update({"ordinaryEndpointsRasMm": expected_world, "ordinaryLengthMm": float(np.linalg.norm(np.diff(expected, axis=0))),
                   "sourcePlaneErrorsMm": restored_error.tolist(), "authoredFieldResidualMm": field_residual.tolist(),
                   "candidateLengthMm": observed.get("lengthMm"), "candidateEndpointsMm": observed.get("endpointsMm")})
    result["pass"] = bool(result["pass"] and max(restored_error) <= LIMIT and max(field_residual) <= LIMIT)
    length = observed.get("lengthMm")
    if length is not None:
        days = math.floor(8.052 * math.sqrt(length) + 23.73 + .5)
        weeks, remainder = divmod(days, 7)
        result["candidateDatingDays"] = days
        chapter["measurement"] = f"CRL {length:.1f} mm · {days} days ({weeks} wk {remainder} d)"
        result["pass"] &= days == 49 and round(length, 1) == 10.0
    return result


def check_signal(track, chapter, sections, meshes):
    signal, pose = chapter["mmode"], chapter["pose"]
    lateral = signal["lateralMm"]
    reference = chord_roots(FIELDS[signal["part"]], pose, lateral)
    negative_lateral = lateral + 4
    negative = chord_roots(FIELDS[signal["part"]], pose, negative_lateral)
    heart = sections[signal["part"]]
    line = {"lineMm": {"point": [lateral, 0], "direction": [0, 1]}}
    sampled = endpoints_on_mesh(heart, line)
    missed = endpoints_on_mesh(heart, {"lineMm": {"point": [negative_lateral, 0], "direction": [0, 1]}})
    if sampled.get("endpointsMm") and len(reference) == 2:
        got = np.asarray(sampled["endpointsMm"])[:, 1]
        errors = np.abs(got - reference).tolist()
    else:
        errors = []
    trace = np.asarray(track["signal"]["normalizedDepth"])
    absolute_motion = (trace - .51) * signal["motionScaleMm"]
    displacement = absolute_motion - absolute_motion[-1]
    vertices = meshes[signal["part"]][0] * MM
    beam = np.asarray(pose["beam"])
    coupling = max(float(np.max(FIELDS["embryo"]((vertices + offset * beam).T))) for offset in displacement)
    nearby_depths = np.asarray(reference)[:, None] + displacement
    probe = chapter["probePoses"][chapter["evidenceFrame"]]
    points = source_points(np.stack([np.full_like(nearby_depths, lateral), nearby_depths], axis=-1), pose)
    offset = points - MM * np.asarray(probe["contact"])
    inward = np.sum(offset * probe["beam"], axis=2)
    across = np.sum(offset * probe["width"], axis=2)
    aperture = probe["fieldWidthMm"] / 2 + inward * np.tan(np.radians(probe["sectorHalfAngleDeg"])) - abs(across)
    visible = bool(np.all((nearby_depths >= 0) & (nearby_depths <= pose["fieldDepthMm"]) & (inward >= 0)
                          & (inward <= probe["fieldDepthMm"]) & (aperture > 0)))
    bpm = signal["cycles"] * 60 / signal["seconds"]
    readout = f"{bpm:.0f} bpm · {signal['cycles']} cycles in {signal['seconds']} s"
    chapter["measurement"] = readout
    return {"frozenSample": track["signal"]["sample"], "sourceChordMm": reference,
            "candidateChordMm": sampled.get("endpointsMm"), "endpointErrorsMm": errors,
            "motionSource": "Frozen authored harmonics re-zeroed at the saved phase and applied along the registered beam",
            "ordinaryAbsoluteSavedOffsetMm": float(absolute_motion[-1]),
            "registeredExcursionMm": [float(displacement.min()), float(displacement.max())],
            "maximumEmbryoFieldValueMm": coupling, "minimumApertureMarginMm": float(aperture.min()),
            "entireTraceInsideCropAndAperture": visible, "motionPhaseSamples": len(displacement),
            "motionAmplitudeMm": signal["amplitudeMm"], "cycles": signal["cycles"],
            "seconds": signal["seconds"], "bpm": bpm, "negativeLateralMm": negative_lateral,
            "negativeRuntimeStatus": missed["status"],
            "pass": bool(errors and max(errors) <= LIMIT and not negative and missed["status"] == "unavailable"
                         and coupling < 0 and visible and bpm == 144 and track["signal"]["sample"] == "cardiac_region")}


def mesh_quality(meshes):
    result = {}
    for key in ("embryo", "cardiac-region", "left-ovary", "left-follicles", "right-ovary", "right-follicles"):
        vertices, indices = meshes[key]
        mesh = trimesh.Trimesh(vertices=vertices * MM, faces=indices, process=False)
        components = len(mesh.split(only_watertight=False))
        expected = 2 if key.endswith("follicles") else 1
        result[key] = {"triangles": len(indices), "watertight": bool(mesh.is_watertight), "components": components,
                       "consistentWinding": bool(mesh.is_winding_consistent),
                       "pass": bool(mesh.is_watertight and mesh.is_winding_consistent and components == expected)}
    return result


def verify(frozen, candidates, cuts, meshes):
    results, holds, calipers = {}, {}, {}
    quality = mesh_quality(meshes)
    for track, (chapter, fits) in zip(frozen["tracks"], candidates, strict=True):
        key, pose = chapter["id"], chapter["pose"]
        sections = cuts[key]["sections"]
        compare = {}
        for part, section in sections.items():
            contours = source_loops(FIELDS[part], pose)
            points = np.concatenate(contours) if contours else np.empty((0, 2))
            observed = runtime_edges(section["loops"], pose)
            compare[part] = contour_error(points[in_field(points, pose)], observed, LIMIT)
        old = frozen_comparison(track, chapter, sections, frozen["tissueNames"])
        row = {"frame": chapter["evidenceFrame"], "limitMm": LIMIT, "contours": compare, "calipers": {},
               "frozenRaster": {"graySha256": track["grayscaleSha256"], "labelSha256": track["labelSha256"],
                                "compare": old}, "probeFit": fits, "pass": True}
        for part, contour in compare.items():
            if not contour["pass"] or (part in chapter["requiredParts"] and not contour["referenceSamples"]):
                row["pass"] = False
            if part in quality and not quality[part]["pass"]:
                row["pass"] = False
        if chapter["marks"]:
            caliper = check_caliper(track, chapter, sections)
            row["calipers"] = {"crl": caliper}
            calipers[key] = {"crl": {"endpointsMm": caliper["candidateEndpointsMm"], "lengthMm": caliper["candidateLengthMm"]}}
            row["pass"] &= caliper["pass"]
        if "mmode" in chapter:
            row["mmode"] = check_signal(track, chapter, sections, meshes)
            row["pass"] &= row["mmode"]["pass"]
        results[key] = row
        if not row["pass"]:
            failed = [part for part, result in compare.items() if not result["pass"] or (
                part in chapter["requiredParts"] and not result["referenceSamples"])]
            holds[key] = {
                "frame": row["frame"], "evidence": "normal-accuracy",
                "reason": f"The saved authored contour, caliper or required signal failed qualification ({', '.join(failed) or 'measurement'}).",
                "reopen": "Recheck the failed geometry or sampled evidence against the exact saved plane and meet each 0.5 mm gate.",
            }
    active = {key: row for key, row in results.items() if key not in holds}
    receipt = {"version": 1, "pass": bool(active) and all(row["pass"] for row in active.values()),
               "meshQuality": quality, "chapters": active, "calipers": calipers, "heldChapters": holds}
    if holds:
        receipt["heldEvidence"] = {key: results[key] for key in holds}
    return receipt, holds
