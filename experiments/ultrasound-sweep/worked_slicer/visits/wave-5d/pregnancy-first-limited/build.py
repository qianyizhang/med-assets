"""Replay the frozen limited 12-week visit against registered authored anatomy."""

import argparse
import json
import subprocess
from functools import partial
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import numpy as np
import pregnancy_anatomy as native
from delivery import decode_mesh
from fit_abdomen import outer_contact_offsets
from geometry import VOXEL_MM
from prepare_scenes import mesh_bytes
from scipy.ndimage import distance_transform_edt
from skimage.measure import find_contours
from verify_mesh_slicer import contour_error
from worked_slicer.compact import encoded, expand_chapter, load_visit
from worked_slicer.pregnancy_runtime import modules
from worked_slicer.schema import visit_data

from assetkit.recipe_inputs import load_recipe_asset
from assetkit.registry import AssetRegistry, RecordExportRef
from assetkit.ultrasound.runtime import runtime_file
from med_assets.artifacts import verify_bytes
from models.pregnancy_first_limited_ultrasound import rebuild as fit

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3]
REPO = STUDY.parents[1]
VISIT = HERE.name
MANIFEST_SHA = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
RECEIPT_SHA = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
LIMIT_MM = 0.5
PITCH_MM = 0.075
MODEL = "pregnancy_first_limited_ultrasound"
DONOR = "pregnancy_first_ultrasound"
VECTORS = ["contact", "width", "beam"]
NT_PARTS = ("fetus", "nuchal-fluid", "posterior-skin", "amnion-fold")
CHAPTER_PARTS = {
    "plurality": ("uterus", "amniotic-fluid", "placenta", "fetus"),
    "crl": ("fetus", "nasal-bone"),
    "nt-initial": NT_PARTS,
    "nt-repeat": NT_PARTS,
    "first-mmode": ("fetus", "cardiac-region"),
    "axial-head": ("fetus", "calvarium", "falx", "choroid-plexus"),
    "first-abdomen": ("fetus", "stomach"),
    "first-bladder": ("fetus", "fetal-bladder"),
    "first-cord": ("fetus", "umbilical-cord"),
    "first-profile": ("fetus", "calvarium", "nasal-bone"),
    "first-spine": ("fetus", "spinal-echoes"),
    "limb-0": ("fetus", "right-arm"),
    "limb-1": ("fetus", "left-arm"),
    "limb-2": ("fetus", "right-leg"),
    "limb-3": ("fetus", "left-leg"),
    "first-placenta": ("uterus", "amniotic-fluid", "placenta", "cervical-canal"),
}
PARTS = {
    "uterus": (DONOR, "r01", "Uterus and cervix", "muscle", "#d391ac", 0.28),
    "amniotic-fluid": (DONOR, "r01", "Amniotic cavity", "fluid", "#669bdd", 0.24),
    "placenta": (DONOR, "r01", "Posterior placenta", "gland", "#bf91da", 0.72),
    "torso": (DONOR, "r03", "Maternal exterior", None, "#d7aa8e", 0.12),
    "umbilical-cord": (DONOR, "r02", "Umbilical cord", "wall", "#66c5a3", 0.88),
    "fetus": (MODEL, "r01", "Fetal surface", "gland", "#d69d79", 0.78),
    "calvarium": (MODEL, "r01", "Calvarium", "bone", "#edcf97", 0.74),
    "falx": (MODEL, "r01", "Falx", "wall", "#e29f9b", 0.87),
    "choroid-plexus": (MODEL, "r01", "Paired choroid plexuses", "gland", "#ecc877", 0.91),
    "fetal-bladder": (MODEL, "r01", "Fetal bladder", "fluid", "#6dbfbe", 0.86),
    "nasal-bone": (MODEL, "r01", "Nasal bone", "bone", "#f5d197", 0.92),
    "spinal-echoes": (MODEL, "r01", "Spinal echoes", "bone", "#f0d495", 0.92),
    "cardiac-region": (MODEL, "r01", "Cardiac interface", "wall", "#e19883", 0.9),
    "stomach": (MODEL, "r01", "Left-sided stomach", "fluid", "#83badf", 0.85),
    "nuchal-fluid": (MODEL, "r01", "Nuchal fluid", "fluid", "#67b8cb", 0.81),
    "posterior-skin": (MODEL, "r01", "Posterior fetal skin", "wall", "#d87d98", 0.88),
    "amnion-fold": (MODEL, "r01", "Adjacent amnion fold", "wall", "#b8a0db", 0.73),
    "cervical-canal": (MODEL, "r01", "Cervical canal and internal os", "wall", "#e3bd9b", 0.78),
    **{
        key: (MODEL, "r01", key.replace("-", " ").capitalize(), "cortex", "#f4ad85", 0.87)
        for key in fit.LIMBS
    },
}
FIELDS = {
    "uterus": native.uterus,
    "amniotic-fluid": native.amniotic_fluid,
    "placenta": native.placenta,
    "umbilical-cord": native.cord,
    "cardiac-region": fit.heart,
    "stomach": fit.stomach,
    "cervical-canal": fit.cervical_canal,
    **{key: partial(fit.fitted_fetus_part, key) for key in fit.DONORS},
    **{key: partial(fit.limb_field, key) for key in fit.LIMBS},
}


def identity(payload):
    return {"sha256": sha256(payload).hexdigest(), "bytes": len(payload)}


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def claim(path):
    return {"path": f"limited/{path.name}", "bundle": "batch", **identity(path.read_bytes())}


def frozen_data(manifest_path, player, receipt_path):
    manifest = manifest_path.read_bytes()
    if identity(manifest)["sha256"] != MANIFEST_SHA:
        raise ValueError("The Worked manifest differs from the independent Wave 5B pin")
    receipt = receipt_path.read_bytes()
    if identity(receipt)["sha256"] != RECEIPT_SHA:
        raise ValueError("The canonical Worked receipt differs from the Wave 5B pin")
    routes = json.loads(manifest)["routes"]
    files = [
        f"worked/tours/pregnancy-first/{VISIT}-sweep.html",
        *(
            str(path.relative_to(player))
            for path in sorted(player.glob("worked/cases/pregnancy/views/first-limited-*.svg"))
        ),
        *(
            str(path.relative_to(player))
            for path in sorted(player.glob("worked/cases/pregnancy/playable*.js"))
        ),
    ]
    sources = {}
    for route in files:
        entry = routes[f"/ultrasound-player/{route}"]
        verify_bytes((player / route).read_bytes(), {"path": route, **entry})
        sources[route] = {key: entry[key] for key in ("sha256", "bytes")}
    raw = subprocess.check_output(["node", HERE / "frozen.mjs", player], cwd=REPO)
    return json.loads(raw), sources


def read_parts():
    parts, paths = {}, {}
    records = [f"models/{row[0]}/asset.record.json" for row in PARTS.values()]
    registry = AssetRegistry.load_records(REPO, sorted(set(records)))
    placements = fit.placements(load_recipe_asset(REPO / f"models/{MODEL}/asset.record.json"))
    for key, (owner, revision, label, tissue, color, opacity) in PARTS.items():
        if key in placements:
            claim, transform, _, _ = placements[key]
            ref = dict(claim["ref"], record=claim["record"])
            source = REPO / claim["path"]
            pin = {name: claim[name] for name in ("sha256", "bytes")}
        else:
            path = f"models/{owner}/asset.record.json"
            asset = load_recipe_asset(REPO / path)["assetId"]
            ref = dict(record=path, asset=asset, revision=revision, export=key)
            _, _, export = registry.require_record_export(RecordExportRef.model_validate(ref))
            source = REPO / export.path
            pin = {"sha256": export.sha256, "bytes": export.bytes}
            verify_bytes(source.read_bytes(), {"path": export.path, **pin})
        parts[key] = dict(
            id=key,
            label=label,
            ref=ref,
            file=f"{key}.mesh",
            displayOnly=tissue is None,
            tissue=tissue,
            color=color,
            opacity=opacity,
            **pin,
        )
        if key == "cardiac-region":
            parts[key]["tint"] = [230, 135, 125]
        if key in placements:
            parts[key]["meshToVoxel"] = transform
        paths[key] = source
    return parts, paths


def project(points, pose):
    delta = np.asarray(points) - VOXEL_MM * np.asarray(pose["contact"])
    return delta @ np.asarray([pose["width"], pose["beam"]]).T


def unproject(x, y, pose):
    return (
        np.asarray(pose["contact"])[:, None, None] * VOXEL_MM
        + np.asarray(pose["width"])[:, None, None] * x
        + np.asarray(pose["beam"])[:, None, None] * y
    )


def timeline(poses):
    return dict(fields=VECTORS, rows=[[pose[k] for k in VECTORS] for pose in poses])


def build_chapter(legacy, torso):
    source = legacy["chapter"]
    key, saved = source["id"], source["evidenceFrame"]
    if saved != (38 if key == "first-mmode" else 8):
        raise ValueError(f"Frozen evidence frame changed: {key}")
    poses, probes, checks = [], [], []
    raster = legacy["raster"]
    span_x, span_y = raster["spanX"], raster["spanY"]
    for plane in legacy["frames"]:
        contact, target, width, beam, normal = (
            np.asarray(plane[k]) for k in ("contact", "target", "width", "beam", "normal")
        )
        crop = target - beam * span_y / 2
        (shift,) = outer_contact_offsets(*torso, [contact / VOXEL_MM], [beam])
        fitted = contact + beam * shift
        contact_error = abs(outer_contact_offsets(*torso, [fitted / VOXEL_MM], [beam])[0])
        coplanar_error = abs(float((fitted - crop) @ normal))
        if max(contact_error, coplanar_error) > 0.01:
            raise ValueError(f"Physical probe is off the native torso or saved plane: {key}")
        poses.append(
            dict(
                contact=(crop / VOXEL_MM).tolist(),
                width=width.tolist(),
                beam=beam.tolist(),
                fieldWidthMm=span_x,
                fieldDepthMm=span_y,
            )
        )
        probes.append(poses[-1] | {"contact": (fitted / VOXEL_MM).tolist()})
        checks.append(
            dict(
                fitTravelMm=float(shift),
                surfaceErrorMm=float(contact_error),
                coplanarErrorMm=coplanar_error,
                farCropMm=float((target - fitted) @ beam + span_y / 2),
            )
        )
    active = list(CHAPTER_PARTS[key])
    chapter = dict(
        id=key,
        title=source["title"],
        observation=source["observation"],
        viewImage=source["viewImage"],
        acquisition="runtime-slicer",
        frames=source["frames"],
        evidenceFrame=saved,
        parts=[*active, "torso"],
        requiredParts=active,
        marks=[],
        exceptions=[],
        stepMm=0,
        pose=poses[saved],
        poseTimeline=timeline(poses),
        probeTimeline=timeline(probes)
        | {
            "base": probes[saved]
            | dict(
                probe="curved",
                sectorHalfAngleDeg=float(np.rad2deg(np.arctan(raster["tangent"]))),
                fieldWidthMm=2 * raster["halfAperture"],
                fieldDepthMm=max(row["farCropMm"] for row in checks),
            )
        },
    )
    if "measurement" in source:
        chapter["measurement"] = source["measurement"]
    if key.startswith("limb-"):
        side = source["title"].lower()
        chapter["observation"] = (
            f"Trace the {side} from its proximal segment across the joint to the distal contour."
        )
    if shadow := source.get("shadow"):
        chapter["acousticWindow"] = dict(
            targetMm=shadow["target"],
            shiftMm=shadow["shift"],
            halfWidthMm=shadow["width"],
            startMm=-source["span"] * 0.3,
            spread=0.19,
        )
    pose = chapter["pose"]
    if key == "crl":
        rump, crown = project([source["measure"]["b"], source["measure"]["a"]], pose)
        direction = crown - rump
        direction = direction / np.linalg.norm(direction)
        chapter["marks"] = [
            dict(
                id="crl",
                label="CRL",
                part="fetus",
                axis="width",
                atMm=float(rump[1]),
                lineMm=dict(point=rump.tolist(), direction=direction.tolist()),
            )
        ]
        chapter["dating"] = dict(mark="crl", formula="bmus")
        chapter["measurement"] = "CRL 59.0 mm · 87 days (12 wk 3 d)"
    if key == "first-mmode":
        chapter["measurement"] = "150 bpm · 3 cycles in 1.20 s"
        target_depth = project(fit.HEART_CENTRE, pose)[1]
        chapter["mmode"] = dict(
            part="cardiac-region",
            lateralMm=0,
            depthMm=float(target_depth - fit.HEART_RADII[1]),
            cycles=source["signal"]["cycles"],
            seconds=source["signal"]["seconds"],
            amplitudeMm=4.41,
            minMotionMm=-0.18,
            motionScaleMm=8.8,
        )
    return chapter, checks


def projected_sector(x, y, pose, probe):
    delta = VOXEL_MM * (np.asarray(pose["contact"]) - probe["contact"])
    across = x + delta @ probe["width"]
    forward = y + delta @ probe["beam"]
    limit = probe["fieldWidthMm"] / 2 + forward * np.tan(np.deg2rad(probe["sectorHalfAngleDeg"]))
    return (forward >= 0) & (forward <= probe["fieldDepthMm"] + 1e-9) & (np.abs(across) <= limit)


def obscured(window, pose, x, y):
    if window is None:
        return np.zeros(np.shape(x), dtype=bool)
    delta = VOXEL_MM * np.asarray(pose["contact"]) - window["targetMm"]
    across = x + delta @ pose["width"] - window["shiftMm"]
    depth = y + delta @ pose["beam"]
    return (depth > window["startMm"]) & (
        np.abs(across) < window["halfWidthMm"] + np.maximum(0, depth) * window["spread"]
    )


def sample_curve(curve, closed=False):
    ends = np.roll(curve, -1, axis=0) if closed else curve[1:]
    starts = curve if closed else curve[:-1]
    return [
        np.linspace(a, b, max(1, int(np.ceil(np.linalg.norm(b - a) / PITCH_MM))), endpoint=False)
        for a, b in zip(starts, ends, strict=True)
    ]


def contour_comparison(chapter, frame, sections):
    pose, probe = chapter["poses"][frame], chapter["probePoses"][frame]
    window = chapter.get("acousticWindow")
    span = pose["fieldWidthMm"] / 2
    cols = np.arange(-span - 2, span + 2, PITCH_MM)
    rows = np.arange(-2, pose["fieldDepthMm"] + 2, PITCH_MM)
    x, y = np.meshgrid(cols, rows)
    points = unproject(x, y, pose)
    results = {}
    nuchal = fit.nuchal_fields(points) if window else {}

    def crop(samples, masked):
        cloud = np.concatenate(samples) if samples else np.empty((0, 2))
        a, b = cloud.T
        acquired = (np.abs(a) <= span) & (b >= 0) & (b <= pose["fieldDepthMm"])
        if masked:
            acquired &= projected_sector(a, b, pose, probe) & ~obscured(window, pose, a, b)
        return cloud[acquired]

    for key, actual in sections.items():
        values = nuchal[key] if key in nuchal else FIELDS[key](points)
        curves = [
            curve[:, ::-1] * PITCH_MM + [cols[0], rows[0]] for curve in find_contours(values, 0)
        ]
        ref = [edge for curve in curves for edge in sample_curve(curve)]
        mesh = [edge for curve in actual["loops"] for edge in sample_curve(np.asarray(curve), True)]
        raw = contour_error(crop(ref, False), crop(mesh, False), LIMIT_MM)
        visible = contour_error(crop(ref, True), crop(mesh, True), LIMIT_MM)
        results[key] = raw | {"visibleContour": visible, "runtimeStatus": actual["status"]}
        if actual["status"] == "unavailable" or not raw["pass"] or not visible["pass"]:
            raise ValueError(f"{chapter['id']}/{frame} {key}: {results[key]}")
    return results


def shadow_samples(chapter, frame):
    pose, probe = chapter["poses"][frame], chapter["probePoses"][frame]
    wide, deep = pose["fieldWidthMm"], pose["fieldDepthMm"]
    x, y = np.meshgrid(np.arange(280) * wide / 280 - wide / 2, np.arange(160) * deep / 160)
    points = unproject(x, y, pose)
    window = chapter["acousticWindow"]
    shadow = obscured(window, pose, x, y)
    sector = projected_sector(x, y, pose, probe)
    nuchal = fit.nuchal_fields(points)
    fetus = (FIELDS["fetus"](points) < 0) & (nuchal["nuchal-fluid"] > 0) & sector
    shade_counts = {
        key: dict(
            unmasked=int(np.count_nonzero((values < 0) & sector)),
            hidden=int(np.count_nonzero((values < 0) & sector & shadow)),
        )
        for key, values in nuchal.items()
    }

    def examples(mask):
        # Leave physical margin for display resampling at the crop and shadow boundaries.
        interior = mask & (y >= 1) & (y <= deep - 1) & (np.abs(x) <= wide / 2 - 1)
        distance = distance_transform_edt(np.pad(interior, 1), sampling=(deep / 160, wide / 280))[
            1:-1, 1:-1
        ]
        samples = []
        for _ in range(5):
            row, col = np.unravel_index(distance.argmax(), distance.shape)
            if distance[row, col] < 0.55:
                raise ValueError(f"No separated interior fetal tissue control for {chapter['id']}")
            sample_x, sample_y = x[row, col], y[row, col]
            samples.append([round(float(sample_x), 4), round(float(sample_y), 4)])
            distance[np.hypot(x - sample_x, y - sample_y) < 1.2] = 0
        return samples

    angle = float(np.rad2deg(np.arctan2(pose["width"][0], pose["width"][2])))
    if abs(angle) < 20 or shade_counts["posterior-skin"]["hidden"] <= 0:
        raise ValueError(f"Saved NT failure is not supported: {chapter['id']} {shade_counts}")
    # The central nuchal line is unavailable even before angular eligibility is considered.
    locus = VOXEL_MM * np.asarray(pose["contact"]) + deep / 2 * np.asarray(pose["beam"])
    lateral, _, height = locus
    taper = np.sqrt(1 - (lateral / 6) ** 2 - ((height - fit.NT_Z) / 7) ** 2)
    outer = fit.NT_Y - 1.5 * taper
    skin = (lateral, outer - 0.47, height)
    amnion = (lateral, outer - 1.5 - 0.4 * lateral + 0.32, height)
    boundary_points = project([skin, amnion], pose)
    hidden_boundaries = obscured(window, pose, *boundary_points.T)
    gap_mm = skin[1] - amnion[1]
    if not np.all(hidden_boundaries) or (gap_mm > 0) != (chapter["id"] == "nt-initial"):
        raise ValueError(f"Unqualified posterior skin and amnion separation: {chapter['id']}")
    return dict(
        frame=frame,
        angleFromSagittalDeg=angle,
        focalSkinAmnionGapMm=float(gap_mm),
        focalBoundaryPointsMm=boundary_points.tolist(),
        focalBoundariesHidden=hidden_boundaries.tolist(),
        hiddenSamples=examples(fetus & shadow),
        visibleSamples=examples(fetus & ~shadow),
        analyticTissuePixels=shade_counts,
        unavailable="The saved section is oblique and the acoustic window masks the local skin/amnion interface.",
    )


def check_signal(chapter, acquisition):
    phase = np.linspace(0, 2 * np.pi, 12001)
    motion = 8.8 * (0.24 * (1 - np.cos(phase)) + 0.055 * np.sin(2 * phase))
    bounds = [float(motion.min()), float(motion.max())]
    gate = np.asarray(fit.HEART_CENTRE) + [0, fit.HEART_RADII[1], 0]
    beam = np.asarray(chapter["pose"]["beam"])
    fetal_margin = [float(-FIELDS["fetus"](gate + delta * beam)) for delta in bounds]
    if min(fetal_margin) <= 0:
        raise ValueError("The moving cardiac interface leaves the fitted fetal silhouette")
    runtime = acquisition["timeline"]
    first = int(chapter["frames"] * 0.26)
    expected_phase = np.linspace(0, 6 * np.pi, len(runtime) - first)
    displacement = 8.8 * (0.24 * (1 - np.cos(expected_phase)) + 0.055 * np.sin(2 * expected_phase))
    signed_errors = []
    for row, offset in zip(runtime[first:], displacement, strict=True):
        expected = gate + offset * beam
        candidate = VOXEL_MM * np.asarray(row["position"])
        signed_errors.append(float(np.linalg.norm(candidate - expected)))
    if max(signed_errors) > LIMIT_MM:
        raise ValueError(f"Signed cardiac gate position exceeds tolerance: {max(signed_errors)}")
    return acquisition | dict(
        referenceSignedMotionMm=bounds,
        signedInterfaceErrorsMm=signed_errors,
        authoredFetalFieldMarginMm=fetal_margin,
    )


def check_attachments():
    insertion, placental_tip = native.CORD_POINTS[[0, -1]]
    fetal_depth = float(-FIELDS["fetus"](insertion))
    placental_depth = float(-native.placenta(placental_tip))
    os_gap = float(abs(native.cavity(fit.OS)))
    if min(fetal_depth, placental_depth) <= 0 or os_gap > LIMIT_MM:
        raise ValueError(
            "Fetal cord, placental cord or cervical os does not reach its model boundary"
        )
    return dict(
        cordFetalAnchorMm=insertion.tolist(),
        cordPlacentalAnchorMm=placental_tip.tolist(),
        fetalCordFieldDepthMm=fetal_depth,
        placentalCordFieldDepthMm=placental_depth,
        internalOsMm=list(fit.OS),
        internalOsCavityFieldGapMm=os_gap,
    )


def run_runtime(chapters, parts, paths, out, shadows):
    meshes = []
    for part, row in parts.items():
        if row["displayOnly"]:
            continue
        path, digest = paths[part], row["sha256"]
        if "meshToVoxel" in row:
            # The offline contour oracle reads a diagnostic copy in placed scene coordinates.
            # The player applies the matrix directly to the verified donor.
            raw = verify_bytes(path.read_bytes(), {"path": str(path), **row})
            points, faces = decode_mesh(raw, path)
            matrix = np.asarray(row["meshToVoxel"])
            placed = points.astype(float) @ matrix[:3, :3].T + matrix[:3, 3]
            data = mesh_bytes(placed, faces)
            path = out / f"cpu-placed-{part}.mesh"
            path.write_bytes(data)
            digest = sha256(data).hexdigest()
        meshes.append(
            dict(id=part, path=str(path), sha256=digest, tissue=row["tissue"], tint=row.get("tint"))
        )
    request = dict(
        mmPerUnit=VOXEL_MM,
        meshes=meshes,
        chapters=chapters,
        shadows=shadows,
    )
    write(out / "runtime-request.json", request)
    with TemporaryDirectory(prefix="limited-runtime-", dir=out) as directory:
        root = Path(directory)
        copyfile(runtime_file(REPO, "mesh-slicer.js"), root / "mesh-slicer.js")
        owner = root / "cases/pregnancy"
        owner.mkdir(parents=True)
        for name, code in modules().items():
            (owner / name).write_bytes(code)
        raw = subprocess.check_output(
            ["node", HERE / "runtime.mjs", owner, out / "runtime-request.json"], cwd=REPO
        )
    (out / "runtime-cuts.json").write_bytes(raw)
    return json.loads(raw)


def author(manifest, player, batch, receipt_path, visit_path):
    out = batch / "limited"
    out.mkdir(parents=True, exist_ok=True)
    frozen, sources = frozen_data(manifest, player, receipt_path)
    parts, paths = read_parts()
    torso = decode_mesh(paths["torso"].read_bytes(), paths["torso"])
    compact, contacts, shadows = [], {}, {}
    for legacy in frozen["chapters"]:
        chapter, fit_checks = build_chapter(legacy, torso)
        compact.append(chapter)
        contacts[chapter["id"]] = fit_checks
        if chapter.get("acousticWindow"):
            shadows[chapter["id"]] = shadow_samples(
                expand_chapter(chapter), chapter["evidenceFrame"]
            ) | {
                "ordinaryVisiblePixels": legacy["frozenVisiblePixels"],
                "ordinaryUnmaskedPixels": legacy["frozenUnmaskedPixels"],
            }
        if "mmode" in chapter and legacy["savedTargetTissue"] != "model heart":
            raise ValueError("Frozen M-line target misses the cardiac tissue")
    if tuple(chapter["id"] for chapter in compact) != tuple(CHAPTER_PARTS):
        raise ValueError("Frozen limited-pregnancy timeline changed")
    angles = [entry["angleFromSagittalDeg"] for entry in shadows.values()]
    if len(angles) != 2 or angles[0] * angles[1] >= 0:
        raise ValueError("Repeat NT plane does not provide a distinct opposite oblique acquisition")
    expanded = [expand_chapter(chapter) for chapter in compact]
    runtime = run_runtime(expanded, parts, paths, out, shadows)
    result = {}
    for chapter in expanded:
        key, frame = chapter["id"], chapter["evidenceFrame"]
        actual = runtime[key]
        adjacent = {
            near: contour_comparison(chapter, int(near), sections)
            for near, sections in actual["cuts"].items()
        }
        entry = dict(contours=adjacent[str(frame)], adjacentFrames=adjacent)
        if key == "crl":
            expected = frozen["chapters"][1]["chapter"]["measure"]
            endpoints = project([expected["b"], expected["a"]], chapter["pose"])
            measured = actual["calipers"]["crl"]
            errors = np.linalg.norm(np.asarray(measured["endpointsMm"]) - endpoints, axis=1)
            days = int(np.floor(8.052 * np.sqrt(1.037 * measured["lengthMm"]) + 23.73 + 0.5))
            if any(errors > LIMIT_MM) or days != 87 or round(measured["lengthMm"], 1) != 59:
                raise ValueError(f"CRL endpoints/date changed: {errors} {days} {measured}")
            entry["calipers"] = dict(
                crl={
                    "pass": True,
                    "referenceEndpointsMm": endpoints.tolist(),
                    "candidateEndpointsMm": measured["endpointsMm"],
                    "errorsMm": errors.tolist(),
                    "lengthMm": measured["lengthMm"],
                    "datingDays": days,
                }
            )
        if key == "first-mmode":
            entry["mmode"] = check_signal(chapter, actual["acquisition"])
        result[key] = entry
    evidence = {
        "authoredAccuracy": out / "authored-accuracy.json",
        "failed-nt-window": out / "shadow-witness.json",
    }
    write(
        evidence["authoredAccuracy"],
        dict(
            limitMm=LIMIT_MM,
            samplePitchMm=PITCH_MM,
            baselineManifestSha256=MANIFEST_SHA,
            frozenSources=sources,
            chapters=result,
            probeContact=contacts,
            attachments=check_attachments(),
            calipers={chapter["id"]: {} for chapter in compact},
        )
        | {"pass": True},
    )
    for key, value in shadows.items():
        value["runtimeControl"] = runtime[key]["acquisition"]
    write(evidence["failed-nt-window"], {"pass": True, "chapters": shadows})
    record = frozen["record"]
    record["workedSlicer"] = dict(
        coordinates=dict(
            rasMmFromVoxel=[[1.5, 0, 0, 0], [0, 1.5, 0, 0], [0, 0, 1.5, 0], [0, 0, 0, 1]],
            voxelMm=VOXEL_MM,
        ),
        runtimeSource="pregnancy-first-limited-authored",
        mediaRoot=f"wave5d-{VISIT}/",
        material={"mode": "authored-background"},
        parts=[
            dict(p, ref={key: value for key, value in p["ref"].items() if key != "record"})
            for p in parts.values()
        ],
        chapters=compact,
        reportRequires=dict(
            chapters=["crl", "nt-initial", "nt-repeat", "first-mmode"],
            unavailable="The saved dating, nuchal acquisition or cardiac evidence is unavailable.",
        ),
    )
    declaration = dict(
        version=2,
        owner="pregnancy",
        familyTitle="First trimester",
        standaloneSweep="pregnancy-fetus",
        baselineManifest=MANIFEST_SHA,
        workedReceiptSha256=RECEIPT_SHA,
        record=record,
        media={},
        approvedExceptions={},
        evidence={key: claim(path) for key, path in evidence.items()},
        proposedExceptions=[
            dict(
                category="acoustic-phenomenon",
                chapters=list(shadows),
                evidence="failed-nt-window",
                decision="proposed",
                scope="Two source-preserved, opposite oblique NT shadow windows.",
            ),
            dict(
                category="signal-measurement",
                chapters=["first-mmode"],
                evidence="authoredAccuracy",
                decision="proposed",
                scope="Three modeled cycles in 1.20 seconds at the registered cardiac interface.",
            ),
            dict(
                category="procedural-motion",
                chapters=["first-mmode"],
                evidence="authoredAccuracy",
                decision="proposed",
                scope="Signed harmonic translation of the visible fetal cardiac interface.",
            ),
        ],
        verification=dict(
            accuracy="authoredAccuracy",
            shadow="failed-nt-window",
            missingMesh=[
                dict(part="cardiac-region", affected="first-mmode", healthy="crl"),
                dict(part="amnion-fold", affected="nt-repeat", healthy="crl"),
            ],
        ),
    )
    payload = encoded(declaration)
    if len(payload) > 250_000 or len(payload.splitlines()) > 2500:
        raise ValueError("Compact declaration exceeds the Wave 5D budget")
    visit_path.write_bytes(payload)
    owners = sorted({p["ref"]["record"] for p in parts.values()})
    visit_data(load_visit(visit_path)[0], AssetRegistry.load_records(REPO, owners))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("player", type=Path)
    parser.add_argument("batch", type=Path)
    parser.add_argument(
        "--worked-receipt", type=Path, default=STUDY / "gallery-worked/receipt.json"
    )
    parser.add_argument("--visit", type=Path, default=HERE / "visit.json")
    args = parser.parse_args()
    author(args.manifest, args.player, args.batch, args.worked_receipt, args.visit)


if __name__ == "__main__":
    main()
