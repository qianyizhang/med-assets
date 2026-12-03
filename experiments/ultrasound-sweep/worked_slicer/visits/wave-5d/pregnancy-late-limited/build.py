"""Replay the limited 32-week study with independent acquisition and withholding checks."""

import argparse
import csv
import json
import math
import subprocess
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import gestational_anatomy as native
import numpy as np
from delivery import decode_mesh
from fit_abdomen import outer_contact_offsets
from geometry import VOXEL_MM
from med_assets.artifacts import verify_bytes
from scipy.ndimage import distance_transform_edt, label
from skimage.measure import find_contours
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from verify_mesh_slicer import contour_error
from worked_slicer.compact import encoded, expand_chapter
from worked_slicer.pregnancy_runtime import check_chapters, modules

from assetkit.registry import AssetRegistry, RecordExportRef
from assetkit.ultrasound.runtime import runtime_file
from models.pregnancy_late_free_loop_artery import rebuild as arterial
from models.pregnancy_late_limited_biometry import rebuild as fit
from models.pregnancy_late_ultrasound import rebuild_placenta as hra

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3]
REPO = STUDY.parents[1]
VISIT = HERE.name
BASELINE = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
RECEIPT = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
PLACENTA = "4b4a175cbd3da5d0e8c2eed6c44a15567213559decc5e0b42d2f6234e3d287e5"
COMPARISON = "5cff982eac7c54266f12ceccac76a1f9145d313bb1fd5a2ea4683e2f2112a76d"
STAGE = native.Gestation("late")
PITCH = 0.12
LIMIT = 0.5
OLD = "pregnancy_late_ultrasound"
NEW = "pregnancy_late_limited_biometry"
VESSELS = "pregnancy_late_free_loop_artery"
AXES = ["contact", "width", "beam"]
GROWTH = dict(
    chapter="interval-growth",
    hc=["biometry-head", "hc"],
    ac=None,
    fl=["biometry-femur", "fl"],
    priorGrams=1205,
)
PORTS = {
    "uterus": (OLD, "maternal-context-r01", "uterus", "Uterus", "muscle", "#d599a5", 0.25),
    "amniotic-cavity": (OLD, "r01", "amniotic-cavity", "Amniotic cavity", "fluid", "#609dc7", 0.18),
    "placenta": (OLD, "r04", "placenta", "Anterior placenta", "gland", "#c891c2", 0.64),
    "fetus": (OLD, "r03", "fetus", "Fetal exterior", "gland", "#d4a587", 0.30),
    "fetus-orientation": (OLD, "r03", "fetus", "Fetal exterior orientation", None, "#d4a587", 0.30),
    "cord": (OLD, "r01", "cord", "Umbilical cord", "wall", "#69bba9", 0.80),
    "calvarium": (OLD, "r02", "calvarium", "Presenting calvarium", "bone", "#edc894", 0.80),
    "cervical-canal": (
        OLD,
        "r05",
        "cervical-canal",
        "Cervical canal and internal os",
        "wall",
        "#f1d1a5",
        0.86,
    ),
    "maternal-bladder": (
        OLD,
        "r05",
        "maternal-bladder",
        "Maternal bladder",
        "fluid",
        "#88bdde",
        0.54,
    ),
    # The registered renderer paints these ports in declaration order.
    "intracranial-tissue": (
        NEW,
        "r01",
        "intracranial-tissue",
        "Intracranial tissue",
        "gland",
        "#c2acb5",
        0.15,
    ),
    "head": (NEW, "r01", "head", "Calvarial outer boundary", "bone", "#e4bc90", 0.68),
    "abdomen": (NEW, "r01", "abdomen", "Abdominal skin profile", "wall", "#d99d8f", 0.69),
    "femur": (NEW, "r01", "femur", "Ossified femoral shaft", "bone", "#f7cf85", 0.91),
    "falx": (NEW, "r01", "falx", "Falx", "wall", "#d894ad", 0.80),
    "cavum": (NEW, "r01", "cavum", "Cavum septi pellucidi", "fluid", "#6cc5db", 0.77),
    "thalami": (NEW, "r01", "thalami", "Paired thalami", "cortex", "#c7acea", 0.75),
    "stomach": (NEW, "r01", "stomach", "Fetal stomach", "fluid", "#75c0dc", 0.82),
    "umbilical-vein": (NEW, "r01", "umbilical-vein", "Umbilical vein", "lumen", "#a290dc", 0.77),
    "artery": (
        VESSELS,
        "r01",
        "artery",
        "Sampled free-loop umbilical artery",
        "cortex",
        "#efa081",
        0.88,
    ),
    "opposite-artery": (
        VESSELS,
        "r01",
        "opposite-artery",
        "Separate umbilical artery",
        "lumen",
        "#caba85",
        0.69,
    ),
    "vein": (VESSELS, "r01", "vein", "Separate free-loop vein", "lumen", "#a48dc7", 0.69),
}
PARTS = {
    "presentation": (
        "uterus",
        "amniotic-cavity",
        "placenta",
        "fetus",
        "calvarium",
        "cervical-canal",
        "maternal-bladder",
    ),
    "late-placenta": ("uterus", "amniotic-cavity", "placenta", "fetus", "cord"),
    "fluid": ("uterus", "amniotic-cavity", "placenta", "fetus", "cord"),
    "biometry-head": (
        "amniotic-cavity",
        "placenta",
        "intracranial-tissue",
        "head",
        "falx",
        "cavum",
        "thalami",
    ),
    "ac-initial": ("amniotic-cavity", "placenta", "fetus", "abdomen", "stomach", "umbilical-vein"),
    "ac-repeat": ("amniotic-cavity", "placenta", "fetus", "abdomen", "stomach", "umbilical-vein"),
    "biometry-femur": ("amniotic-cavity", "placenta", "fetus-orientation", "femur"),
    "interval-growth": (
        "amniotic-cavity",
        "placenta",
        "intracranial-tissue",
        "head",
        "falx",
        "cavum",
        "thalami",
    ),
    "ua": ("amniotic-cavity", "placenta", "fetus", "cord", "vein", "opposite-artery", "artery"),
}


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def claim(path):
    return dict(path=f"limited/{path.name}", bundle="batch", **identity(path.read_bytes()))


def ports(torso):
    owner_names = sorted({v[0] for v in PORTS.values()})
    records = {name: f"models/{name}/asset.record.json" for name in owner_names}
    registry = AssetRegistry.load_records(REPO, list(records.values()))
    ids = {k: json.loads((REPO / v).read_bytes())["assetId"] for k, v in records.items()}
    parts, paths = {"torso": torso}, {}
    for key, (owner, revision, port, name, tissue, color, alpha) in PORTS.items():
        ref = dict(record=records[owner], asset=ids[owner], revision=revision, export=port)
        _, _, item = registry.require_record_export(RecordExportRef.model_validate(ref))
        source = REPO / item.path
        check = dict(sha256=item.sha256, bytes=item.bytes)
        verify_bytes(source.read_bytes(), dict(path=item.path, **check))
        parts[key] = dict(
            id=key,
            ref=ref,
            file=f"{key}.mesh",
            label=name,
            tissue=tissue,
            color=color,
            opacity=alpha,
            displayOnly=tissue is None,
            tint=[int(color[i : i + 2], 16) for i in (1, 3, 5)],
            **check,
        )
        paths[key] = source
    if parts["placenta"]["sha256"] != PLACENTA:
        raise ValueError("Expected the exact fitted HRA r04 placenta")
    return parts, paths


def project(points, pose):
    offset = np.asarray(points) - VOXEL_MM * np.asarray(pose["contact"])
    return np.einsum("...j,ij->...i", offset, np.asarray([pose["width"], pose["beam"]]))


def world_points(x, y, pose):
    return (
        VOXEL_MM * np.asarray(pose["contact"])[:, None, None]
        + np.asarray(pose["width"])[:, None, None] * x
        + np.asarray(pose["beam"])[:, None, None] * y
    )


def position(points, pose):
    x, y = np.asarray(points).T
    return (
        VOXEL_MM * np.asarray(pose["contact"])
        + x[..., None] * pose["width"]
        + y[..., None] * pose["beam"]
    )


def field(key, world):
    if key in ("artery", "opposite-artery", "vein", "placenta"):
        raise ValueError(f"{key} requires its dense geometry reference")
    if key == "intracranial-tissue":
        points = np.moveaxis(fit.local(np.moveaxis(world, 0, -1)), -1, 0)
        return fit.region_radius(points, "head") - fit.REGIONS["head"][-1]
    if key in fit.REGIONS or key == "femur" or key in fit.FITTED:
        source = fit.local(np.moveaxis(world, 0, -1))
        points = np.moveaxis(source, -1, 0)
        if key in fit.REGIONS:
            return fit.region_shell(points, key)
        if key == "femur":
            return fit.femur_field(points)
        slot = key.replace("-", "_")
        _, region = fit.FITTED[key]
        from_source = fit.world(fit.fitted_coordinates(source, region, inverse=True))
        return STAGE.sample(np.moveaxis(from_source, -1, 0), [slot])[slot]
    slot = key.replace("-", "_")
    return STAGE.sample(world, [slot])[slot]


def acquired(x, y, pose, probe):
    delta = VOXEL_MM * (np.asarray(pose["contact"]) - probe["contact"])
    across = x + np.dot(delta, probe["width"])
    forward = y + np.dot(delta, probe["beam"])
    limit = probe["fieldWidthMm"] / 2 + forward * np.tan(np.deg2rad(probe["sectorHalfAngleDeg"]))
    return (forward >= 0) & (forward <= probe["fieldDepthMm"] + 1e-8) & (abs(across) <= limit)


def shadowed(x, y, pose, window):
    if window is None:
        return np.zeros(np.shape(x), dtype=bool)
    delta = VOXEL_MM * np.asarray(pose["contact"]) - window["targetMm"]
    lateral = x + np.dot(delta, pose["width"]) - window["shiftMm"]
    depth = y + np.dot(delta, pose["beam"])
    return (depth > window["startMm"]) & (
        abs(lateral) < window["halfWidthMm"] + np.maximum(0, depth) * window["spread"]
    )


def widen_head_crop(chapter):
    # The nominal crop cuts the modeled AP ellipse. Keep its center and axes and include the full contour.
    depth = 112.0
    pose, timeline, physical = chapter["pose"], chapter["poseTimeline"], chapter["probeTimeline"]
    shift = (depth - pose["fieldDepthMm"]) / 2
    rows = [
        [(np.asarray(point) - shift / VOXEL_MM * np.asarray(beam)).tolist(), width, beam]
        for point, width, beam in timeline["rows"]
    ]
    chapter["pose"] = pose | {"contact": rows[chapter["evidenceFrame"]][0], "fieldDepthMm": depth}
    chapter["poseTimeline"] = timeline | {"rows": rows}
    chapter["probeTimeline"] = physical | {
        "base": physical["base"] | {"fieldDepthMm": physical["base"]["fieldDepthMm"] + shift}
    }


def mark(chapter, track):
    pos = chapter["pose"]
    source = track["chapter"]
    if chapter["id"] == "biometry-head":
        formula = source["measure"]
        if (
            not np.allclose(formula["radii"], fit.REGIONS["head"][1])
            or formula["label"] != "HC 286 mm"
        ):
            raise ValueError("The original head target or calibration changed")
        local = np.array(formula["centre"])
        a = project(fit.world(local), pos)
        direction = [1.0, 0.0]
        chapter["marks"] = [
            dict(
                id="hc",
                label="HC",
                part="head",
                axis="width",
                atMm=float(a[1]),
                lineMm=dict(point=a.tolist(), direction=direction),
                perimeter=True,
            )
        ]
        chapter["measurement"] = "HC 286.0 mm"
        left, right = [a + sign * formula["radii"][0] * np.asarray(direction) for sign in (-1, 1)]
        return dict(id="hc", endpoints=[left.tolist(), right.tolist()], circumferenceMm=286)
    if chapter["id"] == "biometry-femur":
        formula = source["measure"]
        a, b = project(fit.world(np.array([formula["a"], formula["b"]])), pos)
        direction = (b - a) / np.linalg.norm(b - a)
        chapter["marks"] = [
            dict(
                id="fl",
                label="FL",
                part="femur",
                axis="width",
                atMm=float(a[1]),
                lineMm=dict(point=a.tolist(), direction=direction.tolist()),
            )
        ]
        chapter["measurement"] = "FL 61.0 mm"
        return dict(id="fl", endpoints=[a.tolist(), b.tolist()])
    return None


def steer(chapter, entry, site, torso):
    gate = np.asarray(entry["gateRasMm"])
    width, beam = (np.asarray(entry[k]) for k in ("width", "beam"))
    contact = np.asarray(entry["contactRasMm"])
    seat_error = float(abs(outer_contact_offsets(*torso, [contact / VOXEL_MM], [beam])[0]))
    tangent = np.diff(entry["centerlineRasMm"], axis=0)[0]
    cosine = abs(np.dot(tangent, beam)) / np.linalg.norm(tangent)
    angle = float(np.rad2deg(np.arccos(cosine)))
    if seat_error > 0.02 or abs(angle - entry["angleDeg"]) > 0.001 or angle > 60:
        raise ValueError(f"Shared {site} does not seat or meet the acoustic angle contract")
    # The measurement gate stays centered as the probe settles into the recording plane.
    scan_width = chapter["pose"]["fieldWidthMm"]
    scan_depth = chapter["pose"]["fieldDepthMm"]
    half_depth = scan_depth / 2
    poses, probes, recording = [], [], math.floor(chapter["frames"] * 0.26)
    for frame in range(chapter["frames"]):
        turn = np.deg2rad(1.8) * max(0, 1 - frame / recording)
        tilt = beam * np.cos(turn) + width * np.sin(turn)
        across = width * np.cos(turn) - beam * np.sin(turn)
        crop = gate - tilt * half_depth
        if frame < recording:
            nominal = (gate - tilt * entry["visiblePathMm"]) / VOXEL_MM
            shift = outer_contact_offsets(*torso, [nominal], [tilt])[0]
            seated = nominal + shift * tilt / VOXEL_MM
        else:
            seated = contact / VOXEL_MM
        poses.append(
            dict(
                contact=(crop / VOXEL_MM).tolist(),
                width=across.tolist(),
                beam=tilt.tolist(),
                fieldWidthMm=scan_width,
                fieldDepthMm=scan_depth,
            )
        )
        probes.append(poses[-1] | {"contact": seated.tolist()})
    stored = chapter["evidenceFrame"]
    chapter["pose"] = poses[stored]
    chapter["poseTimeline"] = dict(fields=AXES, rows=[[frame[k] for k in AXES] for frame in poses])
    probe = chapter["probeTimeline"]["base"]
    far = max(
        float(np.dot(gate - np.asarray(frame["contact"]) * VOXEL_MM, frame["beam"]))
        for frame in probes
    )
    chapter["probeTimeline"] = dict(
        fields=AXES,
        rows=[[frame[k] for k in AXES] for frame in probes],
        base=probes[stored]
        | dict(
            probe="curved",
            sectorHalfAngleDeg=probe["sectorHalfAngleDeg"],
            fieldWidthMm=probe["fieldWidthMm"],
            fieldDepthMm=far + half_depth,
        ),
    )
    chapter["ua"] = dict(
        artery="artery",
        site=site,
        gateVoxel=(gate / VOXEL_MM).tolist(),
        centerlineVoxel=(np.asarray(entry["centerlineRasMm"]) / VOXEL_MM).tolist(),
        lengthMm=1.2,
        frequencyMHz=3.5,
        prfHz=5000,
        cycles=4,
        seconds=1.68,
        psv=42,
        edv=16,
        interrupted=True,
        excludes=["placenta", "fetus"],
    )
    chapter["measurement"] = "UA Doppler unavailable · interrupted envelope"
    chapter["observation"] = (
        "The free-loop gate reaches a separate arterial lumen. Gaps in the envelope prevent reliable end-diastolic classification."
    )
    return dict(
        site=site,
        angleDeg=angle,
        gateRasMm=gate.tolist(),
        contactResidualMm=seat_error,
        originalBeamChangeDeg=entry["angleChangeFromOriginalDeg"],
    )


def dense_references():
    config = hra.load_config()
    vertices, faces = hra.source_shell(config["source"])
    p, f = hra.place_shell(vertices, faces, STAGE, config)
    result = {"placenta": Trimesh(p, f, process=False)}
    paths = arterial.paths()
    for key, (offset, radius) in arterial.OFFSETS.items():
        side = 1.35 if key == "vein" else 0
        result[key] = arterial.envelope(
            lambda t, offset=offset, side=side: paths(t, offset, side), radius
        )
    return result


def sample_segments(lines):
    blocks = [
        np.linspace(a, b, max(1, int(np.ceil(np.linalg.norm(b - a) / PITCH))), endpoint=False)
        for a, b in lines
    ]
    return np.concatenate(blocks) if blocks else np.empty((0, 2))


def compare(chapter, frame, sections, dense):
    pose, probe = chapter["poses"][frame], chapter["probePoses"][frame]
    window = chapter.get("acousticWindow")
    half = pose["fieldWidthMm"] / 2
    xx = np.arange(-half - 2, half + 2, PITCH)
    yy = np.arange(-2, pose["fieldDepthMm"] + 2, PITCH)
    x, y = np.meshgrid(xx, yy)
    world = world_points(x, y, pose)

    def clip(points, mask):
        a, b = points.T
        use = (abs(a) <= half) & (b >= 0) & (b <= pose["fieldDepthMm"])
        if mask:
            use &= acquired(a, b, pose, probe) & ~shadowed(a, b, pose, window)
        return points[use]

    result = {}
    for key, cut in sections.items():
        if key in dense:
            centre = np.asarray(pose["contact"]) * VOXEL_MM
            normal = np.cross(pose["width"], pose["beam"])
            lines = project(mesh_plane(dense[key], normal, centre), pose)
        else:
            values = field(key, world)
            curves = [curve[:, ::-1] * PITCH + [xx[0], yy[0]] for curve in find_contours(values, 0)]
            lines = [edge for curve in curves for edge in zip(curve[:-1], curve[1:], strict=True)]
        reference = sample_segments(lines)
        observed = sample_segments(
            [
                edge
                for loop in cut["loops"]
                for edge in zip(np.asarray(loop), np.roll(loop, -1, axis=0), strict=True)
            ]
        )
        raw = contour_error(clip(reference, False), clip(observed, False), LIMIT)
        visible = contour_error(clip(reference, True), clip(observed, True), LIMIT)
        if cut["status"] == "unavailable" or not raw["pass"] or not visible["pass"]:
            raise ValueError(f"{chapter['id']}/{frame} {key} raw={raw} visible={visible}")
        result[key] = raw | {"visibleContour": visible, "runtimeStatus": cut["status"]}
    return result


def samples(mask, x, y, width, depth):
    mask = mask & (y >= 1.0) & (y <= depth - 1.0) & (abs(x) <= width / 2 - 1.0)
    ranked = distance_transform_edt(np.pad(mask, 1), sampling=(depth / 160, width / 280))[
        1:-1, 1:-1
    ]
    points = []
    for _ in range(5):
        row, col = np.unravel_index(ranked.argmax(), ranked.shape)
        if ranked[row, col] < 0.65:
            break
        a, b = x[row, col], y[row, col]
        points.append([round(float(a), 4), round(float(b), 4)])
        ranked[np.hypot(x - a, y - b) < 1.5] = 0
    if not points:
        raise ValueError("No interior tissue control")
    return points


def fluid_failure(chapter):
    pose = chapter["pose"]
    rays = []
    step = 0.05
    y = np.arange(0, pose["fieldDepthMm"], step)
    for x in (-6, -3, 0, 3, 6):
        p = position(np.column_stack((np.full_like(y, x), y)), pose).T
        fields = STAGE.sample(p, ["amniotic_cavity", "fetus", "cord"])
        free = (fields["amniotic_cavity"] < 0) & (fields["fetus"] > 0) & (fields["cord"] > 0)
        spans, count = label(free)
        for n in range(1, count + 1):
            interval = y[spans == n]
            if len(interval) < 2:
                continue
            bounds = [float(interval[0]), float(interval[-1])]
            hidden = shadowed(x, np.asarray(bounds), pose, chapter["acousticWindow"]).tolist()
            clipped = [interval[0] == y[0], interval[-1] == y[-1]]
            rays.append(
                dict(
                    lateralMm=x,
                    nativeIntervalMm=bounds,
                    hiddenInterfaces=hidden,
                    clippedByCrop=[bool(item) for item in clipped],
                )
            )
    if not rays or any(not any(row["hiddenInterfaces"] + row["clippedByCrop"]) for row in rays):
        raise ValueError(f"An eligible visible fluid span contradicts {chapter['id']}")
    return rays


def failure_witness(chapter):
    key, pose = chapter["id"], chapter["pose"]
    frame = chapter["evidenceFrame"]
    probe = chapter["probePoses"][frame]
    w, d = pose["fieldWidthMm"], pose["fieldDepthMm"]
    x, y = np.meshgrid(np.arange(280) * w / 280 - w / 2, np.arange(160) * d / 160)
    world = world_points(x, y, pose)
    eligible = acquired(x, y, pose, probe)
    obscure = shadowed(x, y, pose, chapter["acousticWindow"])
    fetal = (field("fetus", world) < 0) & eligible
    if key.startswith("ac-"):
        center, radii, *_ = fit.REGIONS["abdomen"]
        angles = np.linspace(0, 2 * np.pi, 2048, endpoint=False)
        endpoints = fit.world(
            center
            + np.column_stack(
                (radii[0] * np.cos(angles), radii[1] * np.sin(angles), np.zeros(len(angles)))
            )
        )
        outline = project(endpoints, pose)
        a, b = outline.T
        coverage = shadowed(a, b, pose, chapter["acousticWindow"])
        if not 0.1 < float(coverage.mean()) < 0.7:
            raise ValueError(
                f"Saved abdominal shadow does not visibly truncate the circumference: {key}"
            )
        details = dict(occultedCircumferenceFraction=float(coverage.mean()))
        target = (field("abdomen", world) < 0) & eligible
        visible = (
            fetal & ~target & (field("stomach", world) > 0) & (field("umbilical-vein", world) > 0)
        )
    else:
        details = dict(nativeVerticalRays=fluid_failure(chapter))
        target = (
            (field("amniotic-cavity", world) < 0)
            & (field("fetus", world) > 0)
            & (field("cord", world) > 0)
            & eligible
        )
        visible = fetal
    return dict(
        frame=frame,
        hiddenSamples=samples(target & obscure, x, y, w, d),
        visibleSamples=samples(visible & ~obscure, x, y, w, d),
        **details,
    )


def collect_runtime(chapters, parts, paths, shadow, out):
    request = dict(
        mmPerUnit=VOXEL_MM,
        chapters=chapters,
        shadows=shadow,
        growth=GROWTH,
        meshes=[
            dict(
                id=k,
                path=paths[k].relative_to(REPO).as_posix(),
                **{name: row[name] for name in ("sha256", "tint", "tissue")},
            )
            for k, row in parts.items()
            if not row["displayOnly"]
        ],
    )
    path = out / "runtime-request.json"
    write(path, request)
    with TemporaryDirectory(prefix="limited-runtime-", dir=out) as directory:
        root = Path(directory)
        copyfile(runtime_file(REPO, "mesh-slicer.js"), root / "mesh-slicer.js")
        owner = root / "cases/pregnancy"
        owner.mkdir(parents=True)
        for file, raw in modules("pregnancy-late").items():
            (owner / file).write_bytes(raw)
        raw = subprocess.check_output(["node", HERE / "runtime.mjs", owner, path], cwd=REPO)
    (out / "runtime-cuts.json").write_bytes(raw)
    return json.loads(raw)


def read_comparison(batch):
    path = batch.parent / "pre-dispatch/late-placenta-baseline-28.csv"
    if identity(path.read_bytes())["sha256"] != COMPARISON:
        raise ValueError("The mandatory 28-row placental comparison changed")
    with path.open(newline="") as source:
        rows = list(csv.DictReader(source))
    limited = [row for row in rows if row["unit"] == VISIT]
    if len(rows) != 28 or len(limited) != 11:
        raise ValueError("Incomplete late placenta comparison")
    return limited


def author(batch):
    source = batch / "frozen"
    frozen_raw, pose_raw = [
        (source / f"limited{suffix}.json").read_bytes() for suffix in ("", "-poses")
    ]
    frozen, incoming = json.loads(frozen_raw), json.loads(pose_raw)
    steering = json.loads((batch / "ua/steering.json").read_bytes())
    out = batch / "limited"
    out.mkdir(parents=True, exist_ok=True)
    if (
        frozen["baseline"] != BASELINE
        or not np.array_equal(frozen["axes"], fit.AXES)
        or not np.array_equal(frozen["origin"], fit.ORIGIN)
        or identity((STUDY / "gallery-worked/receipt.json").read_bytes())["sha256"] != RECEIPT
    ):
        raise ValueError("The frozen Wave 5B release or late native frame changed")
    parts, paths = ports(incoming["torso"])
    torso_path = REPO / "models/pregnancy_late_ultrasound/exports/r06/torso.mesh"
    torso = decode_mesh(torso_path.read_bytes(), torso_path)
    expected, contact, compact = {}, {}, []
    for track in frozen["tracks"]:
        src = track["chapter"]
        key = src["id"]
        if src["evidenceFrame"] != (42 if key.startswith("ua") else 8):
            raise ValueError(f"Changed frozen chapter frame: {key}")
        use = PARTS.get(key, PARTS.get(key.removesuffix("-repeat")))
        if use is None:
            raise ValueError(f"No visible chapter anatomy binding for {key}")
        chapter = incoming["chapters"][key] | dict(
            parts=[*use, "torso"],
            requiredParts=[part for part in use if not parts[part]["displayOnly"]],
        )
        if key == "biometry-head":
            widen_head_crop(chapter)
        if scope := mark(chapter, track):
            expected[key] = scope
        if key == "interval-growth":
            chapter["measurement"] = "Current EFW unavailable · prior 1205 g at 28 wk"
        if key.startswith("ua"):
            site = "node-8" if key.endswith("-repeat") else "node-6"
            contact[key] = steer(chapter, steering[site], site, torso)
        elif "acousticWindow" in chapter:
            chapter["measurement"] = (
                "Abdominal circumference unavailable."
                if key.startswith("ac-")
                else "Deepest vertical pocket unavailable."
            )
        compact.append(chapter)
    chapters = [expand_chapter(chapter) for chapter in compact]
    config = dict(
        coordinates=dict(
            voxelMm=VOXEL_MM,
            rasMmFromVoxel=[[1.5, 0, 0, 0], [0, 1.5, 0, 0], [0, 0, 1.5, 0], [0, 0, 0, 1]],
        ),
        growth=GROWTH,
        material={"mode": "authored-background"},
        mediaRoot="wave5d-pregnancy-late-limited/",
        runtimeSource="pregnancy-late-limited-authored",
        parts=list(parts.values()),
        chapters=compact,
        reportRequires=dict(
            chapters=["biometry-head", "biometry-femur", "ac-repeat", "fluid-repeat"],
            unavailable="Parts of this modeled study are unavailable. Current growth, fluid and placental resistance remain unresolved.",
        ),
    )
    check_chapters(config | {"chapters": chapters}, "pregnancy-late")
    shadows = {ch["id"]: failure_witness(ch) for ch in chapters if ch.get("acousticWindow")}
    results = collect_runtime(chapters, parts, paths, shadows, out)
    dense = dense_references()
    evidence = {}
    for chapter in chapters:
        key, saved = chapter["id"], str(chapter["evidenceFrame"])
        measured = results[key]
        cuts = {
            f: compare(chapter, int(f), sections, dense) for f, sections in measured["cuts"].items()
        }
        entry = dict(contours=cuts[saved], adjacentFrames=cuts, limitMm=LIMIT)
        if key in expected:
            ref = expected[key]
            actual = measured["calipers"][ref["id"]]
            endpoints = np.asarray(ref["endpoints"])
            errors = np.linalg.norm(np.asarray(actual["endpointsMm"]) - endpoints, axis=1)
            measurement_check = dict(
                referenceEndpointsMm=ref["endpoints"],
                candidateEndpointsMm=actual["endpointsMm"],
                lengthMm=actual["lengthMm"],
                errorsMm=errors.tolist(),
            )
            if "circumferenceMm" in ref:
                measurement_check.update(
                    referencePerimeterMm=ref["circumferenceMm"],
                    candidatePerimeterMm=actual["perimeterMm"],
                )
                if abs(actual["perimeterMm"] - ref["circumferenceMm"]) > LIMIT:
                    raise ValueError("Independent HC perimeter disagrees with runtime")
            if max(errors) > LIMIT:
                raise ValueError(f"{key} endpoints exceed tolerance: {errors}")
            entry["calipers"] = {ref["id"]: measurement_check | {"pass": True}}
        if "grayCavum" in measured:
            entry["grayCavum"] = measured["grayCavum"]
        if "extension" in measured:
            entry["acquisition"] = measured["extension"]
        if key in shadows:
            shadows[key]["runtimeControl"] = measured["shadow"]
            entry["withheld"] = chapter["measurement"]
        evidence[key] = entry
    evidence_path = out / "authored-accuracy.json"
    write(
        evidence_path,
        dict(
            limitMm=LIMIT,
            samplePitchMm=PITCH,
            baselineManifestSha256=BASELINE,
            frozenInput=identity(frozen_raw),
            physicalPoseInput=identity(pose_raw),
            placentalComparison=read_comparison(batch),
            uaSteering=contact,
            chapters=evidence,
            calipers={key: {} for key in evidence},
        )
        | {"pass": True},
    )
    shadow_path = out / "shadow-witness.json"
    write(shadow_path, {"pass": True, "chapters": shadows})
    record = frozen["record"] | {"workedSlicer": config}
    declaration = dict(
        version=2,
        owner="pregnancy",
        familyTitle="Third-trimester growth",
        standaloneSweep="pregnancy-late-biometry",
        baselineManifest=BASELINE,
        workedReceiptSha256=RECEIPT,
        record=record,
        media={},
        approvedExceptions={},
        evidence={"authoredAccuracy": claim(evidence_path), "shadow": claim(shadow_path)},
        proposedExceptions=[
            dict(
                category="acoustic-phenomenon",
                chapters=list(shadows),
                evidence="shadow",
                decision="proposed",
                scope="Both original and repeat abdominal and maternal-vertical fluid limitations.",
            ),
            dict(
                category="signal-measurement",
                chapters=["ua", "ua-repeat"],
                evidence="authoredAccuracy",
                decision="proposed",
                scope="Separate valid free-loop gates with interrupted model traces, withheld PSV, EDV and classification.",
            ),
        ],
        verification=dict(
            accuracy="authoredAccuracy",
            shadow="shadow",
            missingMesh=[
                dict(part="head", affected="biometry-head", healthy="biometry-femur"),
                dict(part="artery", affected="ua-repeat", healthy="biometry-head"),
            ],
        ),
    )
    raw = encoded(declaration)
    if len(raw) > 250_000 or len(raw.splitlines()) > 2500:
        raise ValueError("Compact late declaration exceeds distribution limit")
    (HERE / "visit.json").write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    args = parser.parse_args()
    author(args.batch)


if __name__ == "__main__":
    main()
