"""Replay late abnormal registered acquisitions, biometry, and physical arterial sites."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import csv
import importlib.util
import json
import math
from hashlib import sha256
from pathlib import Path

import numpy as np
from delivery import decode_mesh
from skimage.measure import find_contours
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from ua_steering import RayBody
from verify_mesh_slicer import contour_error, sampled_segments
from worked_slicer.compact import encoded, load_visit
from worked_slicer.late_runtime import validate as validate_late
from worked_slicer.pregnancy_runtime import check_chapters
from worked_slicer.schema import visit_data

from assetkit.registry import AssetRegistry

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
FIT = "models/pregnancy_late_abnormal_worked/asset.record.json"
ARTERY = "models/pregnancy_late_free_loop_artery/asset.record.json"
NATIVE = "models/pregnancy_late_ultrasound/asset.record.json"
spec = importlib.util.spec_from_file_location(
    "late_abnormal_fit", (REPO / FIT).with_name("rebuild.py")
)
fit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fit)

CASE = "pregnancy-late-abnormal"
BASE = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
RECEIPT = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
PLACENTA = "4b4a175cbd3da5d0e8c2eed6c44a15567213559decc5e0b42d2f6234e3d287e5"
PLACENTA_CSV = "5cff982eac7c54266f12ceccac76a1f9145d313bb1fd5a2ea4683e2f2112a76d"
TOUR = f"/ultrasound-player/worked/tours/pregnancy-late/{CASE}.html"
UNIT = 1.5
LIMIT = 0.5
PITCH = 0.10
NATIVE_PARTS = {
    "fetus": ("r03", "fetus"),
    "amniotic-cavity": ("r01", "amniotic-cavity"),
    "cord": ("r01", "cord"),
    "placenta": ("r04", "placenta"),
    "calvarium": ("r02", "calvarium"),
    "uterus": ("maternal-context-r01", "uterus"),
    "maternal-bladder": ("r05", "maternal-bladder"),
    "cervical-canal": ("r05", "cervical-canal"),
}
STYLE = {
    "amniotic-cavity": ("Amniotic cavity", "fluid", "#91bddd", 0.12),
    "uterus": ("Uterine wall", "muscle", "#d18a9d", 0.46),
    "placenta": ("Anterior placenta · fitted r04", "liver", "#df987c", 0.74),
    "fetus": ("Fetal exterior", "gland", "#dfa19e", 0.56),
    "cord": ("Umbilical cord", "wall", "#b4a4ca", 0.72),
    "maternal-bladder": ("Maternal bladder", "fluid", "#72b8df", 0.64),
    "cervical-canal": ("Cervical canal and internal os", "wall", "#e5b88e", 0.84),
    "calvarium": ("Native calvarium", "bone", "#eedcb3", 0.75),
    # The closed outer contour also fills the intracranial section. Use
    # diffuse soft-tissue echoes inside that volume to avoid a solid bone shadow.
    "head": ("Calvarial outer contour", "gland", "#ecdcb6", 0.78),
    "falx": ("Falx", "wall", "#eedfc5", 0.86),
    "cavum": ("Cavum septi pellucidi", "fluid", "#a6abd3", 0.84),
    "thalami": ("Paired thalami", "nodule", "#dba08d", 0.86),
    "abdomen": ("Outer abdominal skin-line", "gland", "#dda499", 0.66),
    "stomach": ("Left-sided stomach", "fluid", "#6aaeca", 0.78),
    "umbilical-vein": ("Umbilical vein and portal sinus", "lumen", "#b5a6d4", 0.83),
    "femur": ("Ossified right femoral shaft", "bone", "#efdcb1", 0.88),
    "opposite-artery": ("Opposite umbilical arterial lumen", "lumen", "#a2b2d9", 0.7),
    "vein": ("Separate umbilical venous lumen", "lumen", "#8878be", 0.72),
    "artery": ("Sampled umbilical arterial lumen", "lumen", "#75c0be", 0.95),
}
CONTEXT = ("torso", "amniotic-cavity", "uterus", "placenta")
HEAD = ("head", "falx", "cavum", "thalami")
FLOW = ("cord", "opposite-artery", "vein", "artery")
LAYOUT = {
    "presentation": (*CONTEXT, "fetus", "calvarium", "cervical-canal", "maternal-bladder"),
    "late-placenta": (*CONTEXT, "fetus", "cord"),
    "biometry-head": (*CONTEXT, *HEAD),
    "biometry-abdomen": (*CONTEXT, "abdomen", "stomach", "umbilical-vein"),
    "biometry-femur": (*CONTEXT, "fetus", "femur"),
    "interval-growth": (*CONTEXT, *HEAD),
    "ua": (*CONTEXT, "fetus", *FLOW),
    "ua-repeat": (*CONTEXT, "fetus", *FLOW),
}
REQUIRED = {
    "presentation": ("fetus", "cervical-canal", "maternal-bladder"),
    "late-placenta": ("placenta", "amniotic-cavity", "uterus"),
    "biometry-head": HEAD,
    "biometry-abdomen": ("abdomen", "stomach", "umbilical-vein"),
    "biometry-femur": ("femur",),
    "interval-growth": ("head", "thalami"),
    "ua": ("artery", "cord", "placenta", "fetus"),
    "ua-repeat": ("artery", "cord", "placenta", "fetus"),
}


def read(path):
    return json.loads(path.read_bytes())


def digest(raw):
    return sha256(raw).hexdigest()


def load_part(key):
    if key in NATIVE_PARTS:
        record = NATIVE
        revision, name = NATIVE_PARTS[key]
    elif key in {"artery", "opposite-artery", "vein"}:
        record, revision, name = ARTERY, "r01", key
    else:
        record, revision, name = FIT, "r01", key
    owner = load_recipe_asset(REPO / record)
    export = next(
        e
        for r in owner["revisions"]
        if r["revisionId"] == revision
        for e in r["exports"]
        if e["id"] == name
    )
    path = REPO / export["path"]
    raw = path.read_bytes()
    if len(raw) != export["bytes"] or digest(raw) != export["sha256"]:
        raise ValueError(f"Unexpected governed port: {key}")
    if key == "placenta" and export["sha256"] != PLACENTA:
        raise ValueError("The opt-in visit requires exact fitted r04")
    vertices, faces = decode_mesh(raw, path)
    body = Trimesh(vertices * UNIT, faces, process=False)
    label, tissue, color, opacity = STYLE[key]
    part = dict(
        id=key,
        label=label,
        tissue=tissue,
        color=color,
        opacity=opacity,
        displayOnly=False,
        tint=list(bytes.fromhex(color[1:])),
        file=key + ".mesh",
        ref=dict(asset=owner["assetId"], record=record, revision=revision, export=name),
        sha256=export["sha256"],
        bytes=export["bytes"],
    )
    return part, body, path


def coordinates(pose, points):
    origin = np.asarray(pose["contact"]) * UNIT
    return np.einsum("...j,ij->...i", np.asarray(points) - origin, [pose["width"], pose["beam"]])


def cut(body, pose):
    origin = np.asarray(pose["contact"]) * UNIT
    return coordinates(pose, mesh_plane(body, np.cross(pose["width"], pose["beam"]), origin))


def independent_mesh_cut(body, pose):
    # Signed vertex tests and explicit edge interpolation give a second
    # source-space cut implementation for the exact governed r04 shell.
    origin = np.asarray(pose["contact"]) * UNIT
    z = np.einsum("ij,j->i", body.vertices - origin, np.cross(pose["width"], pose["beam"]))
    tris = body.faces[(z[body.faces] < 0).any(axis=1) & (z[body.faces] >= 0).any(axis=1)]
    output = []
    for tri in tris:
        points = []
        for a, b in zip(tri, np.roll(tri, -1), strict=True):
            if (z[a] < 0) == (z[b] < 0):
                continue
            points.append(
                body.vertices[a] + z[a] / (z[a] - z[b]) * (body.vertices[b] - body.vertices[a])
            )
        if len(points) == 2:
            output.append(coordinates(pose, points))
    return output


def reference_field(name, xyz):
    posed = np.asarray(xyz)
    local_fit = np.einsum("ij,i...->j...", fit.AXES, posed - fit.ORIGIN[:, None, None])
    if name == "head":
        return fit.shell_field(local_fit, fit.HEAD, fit.HEAD_AXES, 29, 0)
    if name == "abdomen":
        return fit.shell_field(local_fit, fit.ABDOMEN, fit.ABDOMEN_AXES, 32, 6)
    if name == "femur":
        return fit.femur_field(local_fit)
    if name in fit.HEAD_DONORS:
        return fit.fit_field(
            local_fit, fit.HEAD, fit.HEAD_AXES, fit.NOMINAL_HEAD, name.replace("-", "_")
        )
    if name in fit.ABDOMEN_DONORS:
        return fit.fit_field(
            local_fit, fit.ABDOMEN, fit.ABDOMEN_AXES, fit.NOMINAL_ABDOMEN, name.replace("-", "_")
        )
    native = name.replace("-", "_")
    return fit.LATE.sample(xyz, [native])[native]


def reference_cut(name, pose):
    x = np.arange(-pose["fieldWidthMm"] / 2 - PITCH, pose["fieldWidthMm"] / 2 + PITCH, PITCH)
    y = np.arange(-PITCH, pose["fieldDepthMm"] + PITCH, PITCH)
    xyz = (
        np.asarray(pose["contact"])[:, None, None] * UNIT
        + np.asarray(pose["width"])[:, None, None] * x[None, None, :]
        + np.asarray(pose["beam"])[:, None, None] * y[None, :, None]
    )
    result = []
    for line in find_contours(reference_field(name, xyz), 0):
        xy = line[:, ::-1] * PITCH + [x[0], y[0]]
        result.extend(zip(xy[:-1], xy[1:], strict=True))
    return result


def visible(points, pose, probe):
    if not len(points):
        return np.zeros(0, dtype=bool)
    offset = coordinates(pose, np.asarray(probe["contact"]) * UNIT)
    depth = points[:, 1] - offset[1]
    lateral = points[:, 0] - offset[0]
    return (
        (depth >= 0)
        & (depth <= probe["fieldDepthMm"])
        & (
            np.abs(lateral)
            <= probe["fieldWidthMm"] / 2
            + depth * math.tan(math.radians(probe["sectorHalfAngleDeg"]))
        )
    )


def contour(phase, name, models, pose, probe):
    exact = name in {"placenta", "artery"}
    ref = independent_mesh_cut(models[name], pose) if exact else reference_cut(name, pose)
    target = sampled_segments(ref, pose)
    sampled = sampled_segments(cut(models[name], pose), pose)
    result = contour_error(
        target[visible(target, pose, probe)], sampled[visible(sampled, pose, probe)], LIMIT
    )
    result["reference"] = (
        "exact HRA fit independently cut"
        if name == "placenta"
        else ("exact isolated lumen independently cut" if exact else "continuous authored field")
    )
    return result


def hits(edges, point, direction):
    if not len(edges):
        return np.empty(0)
    shifted = edges - point
    along = np.einsum("...i,i->...", shifted, [-direction[1], direction[0]])
    ok = (along[:, 0] < 0) != (along[:, 1] < 0)
    a, b = shifted[ok].transpose(1, 0, 2)
    sa, sb = along[ok].T
    crossing = a + (b - a) * (sa / (sa - sb))[:, None]
    return np.sort(np.einsum("ij,j->i", crossing, direction))


def fluid_audit(chapter, models):
    pose = chapter["pose"]
    obstacles = ("placenta", "fetus", "uterus", "cord")
    sections = {k: cut(models[k], pose) for k in ("amniotic-cavity", *obstacles)}
    best = None
    for x in np.linspace(-pose["fieldWidthMm"] / 2, pose["fieldWidthMm"] / 2, 2301):
        occupied = {}
        for name, segments in sections.items():
            crossing = hits(segments, [x, 0], [0, 1])
            if len(crossing) % 2:
                raise ValueError(f"An open cut in fluid scope: {name}")
            occupied[name] = list(zip(crossing[::2], crossing[1::2], strict=True))
        clear = occupied["amniotic-cavity"]
        for a, b in [span for name in obstacles for span in occupied[name]]:
            next_spans = []
            for lo, hi in clear:
                if b <= lo or a >= hi:
                    next_spans.append((lo, hi))
                else:
                    next_spans.extend((u, v) for u, v in ((lo, a), (b, hi)) if v > u)
            clear = next_spans
        for a, b in clear:
            if (
                not 1 <= a < b <= pose["fieldDepthMm"] - 1
                or not visible(
                    np.array([[x, a], [x, b]]), pose, chapter["probeTimeline"]["base"]
                ).all()
            ):
                continue
            if not best or b - a > best["lengthMm"]:
                best = dict(
                    lateralMm=float(x), depthSpanMm=[float(a), float(b)], lengthMm=float(b - a)
                )
    if best is None or best["lengthMm"] <= 17.5:
        raise ValueError("The native low-fluid reopening prerequisite has changed")
    exact = fit.LATE.fluid_span_endpoints
    return dict(
        normalStageIndependentSpanMm=float(np.linalg.norm(exact[1] - exact[0])),
        originalCaseValueMm=17.0,
        largestFullyVisibleNativeChord=best,
        sampledRays=2301,
        rayDominantMaternalDirection=pose["beam"],
        parts=list(sections),
    )


def show_whole_head(chapter):
    pose = chapter["pose"]
    original = pose["fieldDepthMm"]
    margin = (104.0 - original) / 2
    for row in chapter["poseTimeline"]["rows"]:
        row[0] = (np.asarray(row[0]) - np.asarray(row[2]) * margin / UNIT).tolist()
    pose["contact"] = chapter["poseTimeline"]["rows"][chapter["evidenceFrame"]][0]
    pose["fieldDepthMm"] = 104.0
    chapter["probeTimeline"]["base"]["fieldDepthMm"] += margin
    return {"originalDepthMm": original, "registeredDepthMm": 104.0, "sameContactAndPlane": True}


def mark_biometry(chapter, legacy, models):
    key = chapter["id"]
    measurement = legacy["measure"]
    pose = chapter["pose"]
    if key == "biometry-femur":
        id_, label, part = "fl", "FL", "femur"
        reference = coordinates(pose, fit.world([measurement["a"], measurement["b"]]))
        a, b = reference
        direction = (b - a) / np.linalg.norm(b - a)
        point = (a + b) / 2
        measure = 55
    else:
        id_, label, part = (
            ("hc", "HC", "head") if key == "biometry-head" else ("ac", "AC", "abdomen")
        )
        keyaxes = fit.HEAD_AXES if id_ == "hc" else fit.ABDOMEN_AXES
        center = np.asarray(measurement["centre"])
        point = coordinates(pose, fit.world(center))
        reference = coordinates(
            pose, fit.world(center + np.array([[-keyaxes[0], 0, 0], [keyaxes[0], 0, 0]]))
        )
        direction = np.array([1.0, 0.0])
        measure = 279 if id_ == "hc" else 239
    options = {"perimeter": True} if key != "biometry-femur" else {"scene": True}
    mark = dict(
        id=id_,
        label=label,
        part=part,
        axis="width",
        atMm=float(point[1]),
        lineMm={"point": point.tolist(), "direction": direction.tolist()},
        **options,
    )
    chapter["marks"] = [mark]
    chapter["measurement"] = f"{label} {measure:.1f} mm"
    spans = hits(cut(models[part], pose), point, direction)
    ends = point + np.array([spans[0], spans[-1]])[:, None] * direction
    error = np.linalg.norm(ends - reference, axis=1)
    result = dict(
        referenceEndpointsMm=reference.tolist(),
        candidateEndpointsMm=ends.tolist(),
        individualEndpointErrorMm=error.tolist(),
        candidateLengthMm=float(np.linalg.norm(ends[1] - ends[0])),
        pass_=bool(np.max(error) <= LIMIT),
    )
    if options.get("perimeter"):
        normal = np.cross(pose["width"], pose["beam"])
        curves = trimesh_perimeter(models[part], normal, np.asarray(pose["contact"]) * UNIT)
        result["candidatePerimeterMm"] = curves
        result["referencePerimeterMm"] = measure
        result["pass_"] &= abs(curves - measure) <= LIMIT
    return {id_: {"pass": result.pop("pass_"), **result}}


def trimesh_perimeter(body, normal, origin):
    edges = mesh_plane(body, normal, origin)
    return float(np.sum(np.linalg.norm(edges[:, 0] - edges[:, 1], axis=1)))


def steer_ua(chapter, site, source):
    definition = source["site"]
    if not site:
        raise ValueError(f"No physically steered gate at {definition}")
    beam, width, point, contact = [
        np.asarray(site[key]) for key in ("beam", "width", "gateRasMm", "contactRasMm")
    ]
    span_y = chapter["pose"]["fieldDepthMm"]
    crop = (point - beam * span_y / 2) / UNIT
    rows = [crop.tolist(), width.tolist(), beam.tolist()]
    probe_rows = [(contact / UNIT).tolist(), width.tolist(), beam.tolist()]
    fields = ["contact", "width", "beam"]
    chapter["pose"].update(dict(zip(fields, rows, strict=True)))
    chapter["poseTimeline"]["rows"] = [rows] * chapter["frames"]
    chapter["probeTimeline"]["base"].update(
        dict(zip(fields, probe_rows, strict=True)), fieldDepthMm=site["visiblePathMm"] + span_y / 2
    )
    chapter["probeTimeline"]["rows"] = [probe_rows] * chapter["frames"]
    chapter["ua"] = dict(
        artery="artery",
        site=definition,
        gateVoxel=(point / UNIT).tolist(),
        centerlineVoxel=(np.asarray(site["centerlineRasMm"]) / UNIT).tolist(),
        lengthMm=1.2,
        frequencyMHz=3.0,
        prfHz=5000,
        cycles=4,
        seconds=1.68,
        psv=source["peak"],
        edv=0,
        interrupted=False,
        excludes=["placenta", "fetus"],
    )
    chapter["measurement"] = f"UA PSV {source['peak']} cm/s · EDV 0 cm/s"
    chapter["observation"] = (
        "Assess four complete cycles at the verified arterial lumen in this cord segment. End-diastolic flow reaches the traced baseline."
    )
    return site


def ua_geometry(chapter, site, ports):
    spec = chapter["ua"]
    gate = np.asarray(spec["gateVoxel"]) * UNIT
    beam = np.asarray(chapter["pose"]["beam"])
    axis = np.cross(chapter["pose"]["width"], beam)
    paper = RayBody(ports["artery"])
    cord = RayBody(ports["cord"])
    fetal = RayBody(ports["fetus"])
    placenta = RayBody(ports["placenta"])
    cavity = RayBody(ports["amniotic-cavity"])
    elsewhere = [RayBody(ports[key]) for key in ("opposite-artery", "vein")]
    tangent = np.asarray(site["centerlineRasMm"])
    tangent = tangent[1] - tangent[0]
    direction = np.degrees(np.arccos(abs(np.dot(tangent / np.linalg.norm(tangent), beam))))
    delta = gate - np.asarray(chapter["pose"]["contact"]) * UNIT
    if abs(np.dot(delta, axis)) > 1e-7 or direction > 60:
        raise ValueError("Registered gate is off plane or too oblique")
    signed = paper.cut(gate, beam)
    distance = float(np.min(np.abs(signed)))
    assert distance > spec["lengthMm"] / 2 + 0.2
    for x in np.linspace(-spec["lengthMm"] / 2, spec["lengthMm"] / 2, 9):
        point = gate + x * beam
        if not all(body.occupied(point) for body in (paper, cord, cavity)) or any(
            body.occupied(point) for body in (fetal, placenta, *elsewhere)
        ):
            raise ValueError("One finite sample is outside the intended extra-placental lumen")
    nyquist = spec["prfHz"] / 2
    shift = (
        2
        * spec["frequencyMHz"]
        * 1e6
        * (spec["psv"] / 100)
        * abs(np.cos(np.radians(direction)))
        / 1540
    )
    if shift >= nyquist:
        raise ValueError("Peak Doppler shift aliases")
    return {
        "site": spec["site"],
        "finiteSamplesInsideLumen": 9,
        "gateCenterRasMm": gate.tolist(),
        "angleDeg": float(direction),
        "gatePlaneErrorMm": abs(float(np.dot(delta, axis))),
        "closestBeamCrossingMm": distance,
        "peakShiftHz": float(shift),
        "nyquistHz": nyquist,
        "nativeClearPathMm": site["visiblePathMm"],
        "cycles": 4,
        "seconds": 1.68,
    }


def poses_at(chapter, index):
    pose = chapter["pose"] | dict(
        zip(chapter["poseTimeline"]["fields"], chapter["poseTimeline"]["rows"][index], strict=True)
    )
    table = chapter["probeTimeline"]
    probe = table["base"] | dict(zip(table["fields"], table["rows"][index], strict=True))
    return pose, probe


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("frozen", type=Path)
    p.add_argument("bundle", type=Path)
    p.add_argument("placenta_csv", type=Path)
    p.add_argument("--visit", default=HERE / "visit.json", type=Path)
    args = p.parse_args()
    normal = read(args.frozen / "abnormal.json")
    if normal["baseline"] != BASE or np.max(np.abs(np.asarray(normal["axes"]) - fit.AXES)) > 1e-8:
        raise ValueError("Late frozen axes or source seal differs")
    poses = read(args.frozen / "abnormal-poses.json")
    raw = args.placenta_csv.read_bytes()
    if digest(raw) != PLACENTA_CSV:
        raise ValueError("The 28-row placenta audit differs")
    changed = list(csv.DictReader(raw.decode().splitlines()))
    if len(changed) != 28:
        raise ValueError("Placenta audit must cover all 28 ordinary chapters")
    selected = {row["chapter"]: row for row in changed if row["unit"] == CASE}
    stage = args.bundle / "abnormal"
    stage.mkdir(parents=True, exist_ok=True)
    steering = read(args.bundle / "ua/steering.json")
    parts, models, ports = {}, {}, {}
    for name in STYLE:
        parts[name], models[name], ports[name] = load_part(name)
    hold = fluid_audit(poses["chapters"]["fluid"], models)
    (stage / "fluid-audit.json").write_bytes(encoded(hold))
    chapters, results = [], {}
    for track in normal["tracks"]:
        legacy = track["chapter"]
        key = legacy["id"]
        if key == "fluid":
            continue
        chapter = poses["chapters"][key]
        chapter.update(parts=list(LAYOUT[key]), requiredParts=list(REQUIRED[key]))
        if key == "interval-growth":
            chapter["measurement"] = "EFW 1294 g at 32 wk · prior 1130 g at 28 wk"
        crop_note = (
            show_whole_head(chapter) if key in ("biometry-head", "interval-growth") else None
        )
        calipers = mark_biometry(chapter, legacy, models) if key.startswith("biometry-") else {}
        signal = None
        if key in ("ua", "ua-repeat"):
            site = "node-6" if key == "ua" else "node-8"
            steer_ua(chapter, steering[site], legacy["signal"] | {"site": site})
            signal = ua_geometry(chapter, steering[site], ports)
        frame = chapter["evidenceFrame"]
        pose, probe = poses_at(chapter, frame)
        source_parts = REQUIRED[key] if signal is None else ("artery", "cord")
        cuts = {name: contour(key, name, models, pose, probe) for name in source_parts}
        adjacent = {}
        for adjacent_frame in [f for f in [frame - 1, frame, frame + 1] if f < chapter["frames"]]:
            op, ac = poses_at(chapter, adjacent_frame)
            adjacent[str(adjacent_frame)] = contour(key, "placenta", models, op, ac)
        okay = all(
            entry["pass"] for entry in [*cuts.values(), *calipers.values(), *adjacent.values()]
        )
        results[key] = {
            "frame": frame,
            "route": f"{TOUR}?chapter={key}&frame={frame}#exam",
            "pass": okay,
            "contours": cuts,
            "calipers": calipers,
            "placentaAdjacentCuts": adjacent,
            "ordinaryPlacentaAudit": selected[key],
            "nativeSkinSeat": poses["contacts"][key],
            "ordinaryLabelSha256": track["labelSha256"],
        }
        if signal:
            results[key]["signal"] = signal
        if crop_note:
            results[key]["displayCropAdjustment"] = crop_note
        chapters.append(chapter)
    evidence = stage / "accuracy.json"
    evidence.write_bytes(
        encoded(
            {
                "pass": all(entry["pass"] for entry in results.values()),
                "limitMm": LIMIT,
                "chapters": results,
                "placentaSourceSha256": PLACENTA,
                "frozenBaseline": BASE,
            }
        )
    )
    if not all(entry["pass"] for entry in results.values()):
        raise SystemExit(f"Saved section failed: {evidence}")
    growth = dict(
        chapter="interval-growth",
        hc=["biometry-head", "hc"],
        ac=["biometry-abdomen", "ac"],
        fl=["biometry-femur", "fl"],
        priorGrams=1130,
    )
    report_hold = (
        "The registered anatomy shows a clear 33.24 mm vertical fluid pocket on the saved plane "
        "and cannot reproduce the original 17 mm result. The full case impression remains on the "
        "ordinary report."
    )
    config = dict(
        mediaRoot=f"wave5d-{CASE}/",
        coordinates=dict(voxelMm=UNIT, rasMmFromVoxel=np.diag([UNIT] * 3 + [1]).tolist()),
        material={"mode": "authored-background"},
        runtimeSource="late-abnormal-registered",
        parts=[poses["torso"], *parts.values()],
        chapters=chapters,
        growth=growth,
        reportRequires=dict(
            chapters=["interval-growth", "ua", "ua-repeat"],
            unavailable=(
                "The registered impression is unavailable until interval growth and both "
                "umbilical artery samples can be verified."
            ),
        ),
        reportHold=report_hold,
    )
    held = {
        "fluid": {
            "reason": "The native surveyed section contains an uninterrupted fluid interval longer than the original 17 mm, so the low-fluid finding cannot be reproduced.",
            "evidence": "fluid-audit",
            "reopen": "Qualify coherent same-case reduced fluid and the survey maximum, with visible tissue boundaries and matched saved B-mode and 3D tips.",
        }
    }
    proposals = [
        {
            "category": "signal-measurement",
            "chapters": ["ua", "ua-repeat"],
            "evidence": "accuracy",
            "decision": "Proposed for morning lead approval",
            "scope": "Four complete modeled pulses with true 0 cm/s EDV at two separately registered free-loop gates, frames 42.",
        }
    ]

    def claim(path, name):
        return {
            "path": f"abnormal/{name}",
            "bundle": "batch",
            "sha256": digest(path.read_bytes()),
            "bytes": path.stat().st_size,
        }

    record = normal["record"]
    views = [
        {
            "title": "Presentation, placenta and held fluid evidence",
            "image": view["image"],
            "caption": "This fluid view remains with the ordinary saved acquisition.",
            "heldChapter": "fluid",
        }
        if view["image"] == "views/late-abnormal-01.svg"
        else view
        for view in record["views"]
    ]
    impression = (
        "Registered biometry estimates fetal weight at 1294 g at 32 weeks, compared with "
        "1130 g at 28 weeks. The two modeled free-loop umbilical artery samples each show "
        "0 cm/s end-diastolic velocity, with peak systolic velocities of 44 and 43 cm/s."
    )
    visit = dict(
        version=2,
        owner="pregnancy",
        familyTitle="Third-trimester growth",
        standaloneSweep="pregnancy-late-presentation",
        baselineManifest=BASE,
        workedReceiptSha256=RECEIPT,
        record=record | {"views": views, "impression": impression, "workedSlicer": config},
        heldChapters=held,
        approvedExceptions={},
        proposedExceptions=proposals,
        modules={},
        media={},
        evidence={
            "accuracy": claim(evidence, "accuracy.json"),
            "fluid-audit": claim(stage / "fluid-audit.json", "fluid-audit.json"),
        },
        verification={
            "accuracy": "accuracy",
            "missingMesh": [
                {"part": "artery", "affected": "ua", "healthy": "presentation"},
                {"part": "artery", "affected": "ua-repeat", "healthy": "presentation"},
                {"part": "head", "affected": "interval-growth", "healthy": "presentation"},
                {"part": "abdomen", "affected": "biometry-abdomen", "healthy": "biometry-femur"},
            ],
        },
    )
    raw = encoded(visit)
    if len(raw) > 250000 or raw.count(b"\n") > 2500:
        raise ValueError("Compact declaration budget exceeded")
    args.visit.write_bytes(raw)
    checked, _ = visit_data(
        load_visit(args.visit)[0], AssetRegistry.load_records(REPO, [FIT, ARTERY, NATIVE])
    )
    check_chapters(checked["workedSlicer"], "pregnancy-late")
    validate_late(checked["workedSlicer"])
    print(f"Qualified {len(results)} original frames and retained one ordinary fluid hold.")


if __name__ == "__main__":
    main()
