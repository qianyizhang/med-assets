"""Replay the governed 20-week thorax, cardiac trace, and obscured outflow views."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import base64
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import gestational_anatomy as anatomy
import numpy as np
from geometry import VOXEL_MM
from med_assets.artifacts import verify_bytes
from scipy.ndimage import distance_transform_edt
from scipy.optimize import brentq
from skimage.measure import find_contours
from verify_mesh_slicer import contour_error
from worked_slicer.compact import encoded, expand_chapter
from worked_slicer.pregnancy_runtime import check_chapters, modules

from assetkit.registry import AssetRegistry, RecordExportRef
from assetkit.ultrasound.runtime import runtime_file

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parents[2]
STUDY = PACKAGE.parent
REPO = STUDY.parents[1]
KINDS = ("normal", "abnormal", "limited")
OWNER = "models/pregnancy_mid_ultrasound/asset.record.json"
OUTFLOW_OWNER = "models/pregnancy_mid_thorax_outflow/asset.record.json"
BASELINE = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
WORKED_RECEIPT = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
LIMIT_MM = 0.5
PITCH_MM = 0.1
MOTION_SCALE_MM = 8.8
# The central pixel lies just right of the steep ventricular rim. The adjacent sampled ray is 0.1 mm left.
GATE = [-4.1, 1, 43]
STAGE = anatomy.Gestation("mid")
MOVING = "thorax-moving-ventricular-interface"
LANDMARKS = "cardiac-landmarks-r01"
PARTS = {
    "thorax-atlas-heart": ("r02", "heart", "Atlas-adapted heart exterior", None, "#d27e70", 0.18),
    "thorax-fetus": ("r01", "fetus", "Fetal exterior", "gland", "#d69d79", 0.23),
    "thorax-spine": ("r01", "spine", "Spinal ossification centers", "bone", "#efcd8f", 0.72),
    "thorax-lungs": (LANDMARKS, "lungs", "Paired lungs", "gland", "#b69dd6", 0.66),
    "thorax-diaphragm": (LANDMARKS, "diaphragm", "Diaphragm", "wall", "#d49b74", 0.72),
    "thorax-right-atrium": (LANDMARKS, "right-atrium", "Right atrium", "lumen", "#e7b767", 0.81),
    "thorax-left-atrium": (LANDMARKS, "left-atrium", "Left atrium", "lumen", "#b0d374", 0.81),
    "thorax-right-ventricle": (
        LANDMARKS,
        "right-ventricle",
        "Right ventricle",
        "lumen",
        "#65cabe",
        0.81,
    ),
    "thorax-left-ventricle": (
        LANDMARKS,
        "left-ventricle",
        "Left ventricle",
        "lumen",
        "#89c8e1",
        0.81,
    ),
    "thorax-aortic-outflow": (
        LANDMARKS,
        "aortic-outflow",
        "Aortic outflow",
        "lumen",
        "#ee827d",
        0.86,
    ),
    "thorax-pulmonary-outflow": (
        LANDMARKS,
        "pulmonary-outflow",
        "Pulmonary outflow",
        "lumen",
        "#66d9bd",
        0.86,
    ),
    "thorax-superior-vena-cava": (
        LANDMARKS,
        "superior-vena-cava",
        "Superior vena cava",
        "lumen",
        "#c2a7ee",
        0.8,
    ),
    "thorax-trachea": (LANDMARKS, "trachea", "Trachea", "wall", "#e6c884", 0.77),
    MOVING: (LANDMARKS, "left-ventricle", "Moving ventricular interface", "wall", "#e19d8f", 0.86),
}
ACQUISITION_PARTS = {
    "mid-mmode": ("fetus", "moving-ventricular-interface"),
    "chest-diaphragm": ("fetus", "lungs", "diaphragm"),
    "four-chamber": (
        "fetus",
        "spine",
        "atlas-heart",
        "right-atrium",
        "left-atrium",
        "right-ventricle",
        "left-ventricle",
    ),
    "lvot": ("fetus", "atlas-heart", "left-ventricle", "aortic-outflow"),
    "rvot": ("fetus", "atlas-heart", "right-ventricle", "pulmonary-outflow"),
    "3vv": ("fetus", "aortic-outflow", "pulmonary-outflow", "superior-vena-cava"),
    "3vt": ("fetus", "aortic-outflow", "pulmonary-outflow", "superior-vena-cava", "trachea"),
}
VESSEL_CHAPTERS = ("lvot", "rvot", "3vv", "3vt")
TARGET_PARTS = {
    "chest-diaphragm": ("lungs", "diaphragm"),
    "four-chamber": ("right-atrium", "left-atrium", "right-ventricle", "left-ventricle"),
    "lvot": ("left-ventricle", "aortic-outflow"),
    "rvot": ("right-ventricle", "pulmonary-outflow"),
    "3vv": ("aortic-outflow", "pulmonary-outflow", "superior-vena-cava"),
    "3vt": ("aortic-outflow", "pulmonary-outflow", "superior-vena-cava", "trachea"),
}


def identity(payload):
    return dict(sha256=sha256(payload).hexdigest(), bytes=len(payload))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def claim(path):
    return dict(path=f"thorax/{path.name}", bundle="batch", **identity(path.read_bytes()))


def read_parts():
    registry = AssetRegistry.load_records(REPO, [OWNER, OUTFLOW_OWNER])
    parts, paths = {}, {}
    for key, (revision, port, label, tissue, color, opacity) in PARTS.items():
        record = OUTFLOW_OWNER if key == "thorax-pulmonary-outflow" else OWNER
        if record == OUTFLOW_OWNER:
            revision = "r01"
        asset = load_recipe_asset(REPO / record)["assetId"]
        ref = dict(record=record, asset=asset, revision=revision, export=port)
        _, _, exported = registry.require_record_export(RecordExportRef.model_validate(ref))
        path = REPO / exported.path
        pin = dict(sha256=exported.sha256, bytes=exported.bytes)
        verify_bytes(path.read_bytes(), dict(path=exported.path, **pin))
        parts[key] = dict(
            id=key,
            ref=ref,
            label=label,
            displayOnly=tissue is None,
            file=f"{key}.mesh",
            tissue=tissue,
            opacity=opacity,
            color=color,
            **pin,
        )
        if tissue is not None:
            parts[key]["tint"] = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
        paths[key] = path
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


def world_position(local, axes, origin):
    return (axes @ local + origin).tolist()


def native_field(key, points):
    slot = PARTS[key][1].replace("-", "_")
    return STAGE.sample(points, [slot])[slot]


def ventricular_front_y():
    field = anatomy.TEMPLATE_FIELDS["left_ventricle"][0]
    return brentq(lambda y: field((GATE[0], y, GATE[2])), 2.0, 12.0)


def build_chapter(source, base_declaration, kind, axes, origin, parts):
    key, saved = source["id"], source["evidenceFrame"]
    if saved != (38 if key == "mid-mmode" else 8):
        raise ValueError(f"Frozen evidence frame changed: {key}")
    base = key.removesuffix("-repeat")
    active = ["thorax-" + part for part in ACQUISITION_PARTS[base]]
    chapter = base_declaration | dict(
        parts=[*active, "torso"],
        requiredParts=[part for part in active if not parts[part]["displayOnly"]],
    )
    if chapter.get("acousticWindow"):
        chapter["measurement"] = source.get(
            "measurement", "The required profile remains incomplete."
        )
    if key == "four-chamber":
        chapter["observation"] = (
            "Locate the four modeled chambers and the spine. The atlas-adapted exterior gives the leftward apex as a separate orientation cue."
        )
    if key == "mid-mmode":
        gate = world_position([GATE[0], ventricular_front_y(), GATE[2]], axes, origin)
        x, depth = project(gate, chapter["pose"])
        chapter["measurement"] = "144 bpm · 3 cycles in 1.25 s"
        chapter["mmode"] = dict(
            part=MOVING,
            lateralMm=float(x),
            depthMm=float(depth),
            cycles=source["signal"]["cycles"],
            seconds=source["signal"]["seconds"],
            amplitudeMm=4.41,
            minMotionMm=-0.19,
            motionScaleMm=MOTION_SCALE_MM,
        )
    if bool(chapter.get("acousticWindow")) != (kind == "limited" and base in VESSEL_CHAPTERS):
        raise ValueError(f"Unexpected acoustic window for {kind}/{key}")
    return chapter


def projected_sector(x, y, pose, probe):
    delta = VOXEL_MM * (np.asarray(pose["contact"]) - probe["contact"])
    across = x + delta @ probe["width"]
    forward = y + delta @ probe["beam"]
    limit = probe["fieldWidthMm"] / 2 + forward * np.tan(np.deg2rad(probe["sectorHalfAngleDeg"]))
    return (forward >= 0) & (forward <= probe["fieldDepthMm"] + 1e-8) & (np.abs(across) <= limit)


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
    starts, stops = (curve, np.roll(curve, -1, axis=0)) if closed else (curve[:-1], curve[1:])
    return [
        np.linspace(a, b, max(1, int(np.ceil(np.linalg.norm(b - a) / PITCH_MM))), endpoint=False)
        for a, b in zip(starts, stops, strict=True)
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

    def crop(samples, masked):
        cloud = np.concatenate(samples) if samples else np.empty((0, 2))
        a, b = cloud.T
        acquired = (np.abs(a) <= span) & (b >= 0) & (b <= pose["fieldDepthMm"])
        if masked:
            acquired &= projected_sector(a, b, pose, probe) & ~obscured(window, pose, a, b)
        return cloud[acquired]

    for key, actual in sections.items():
        values = native_field(key, points)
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


def samples(mask, x, y, width, depth, gap):
    interior = mask & (y >= 1.0) & (y <= depth - 1.0) & (np.abs(x) <= width / 2 - 1.0)
    distance = distance_transform_edt(np.pad(interior, 1), sampling=(depth / 160, width / 280))[
        1:-1, 1:-1
    ]
    picks = []
    for _ in range(5):
        row, col = np.unravel_index(distance.argmax(), distance.shape)
        if distance[row, col] < gap:
            break
        a, b = x[row, col], y[row, col]
        picks.append([round(float(a), 4), round(float(b), 4)])
        distance[np.hypot(x - a, y - b) < 1.1] = 0
    return picks


def saved_visibility(chapter, track):
    key = chapter["id"]
    base = key.removesuffix("-repeat")
    frame, pose = chapter["evidenceFrame"], chapter["pose"]
    probe = chapter["probePoses"][frame]
    wide, deep = pose["fieldWidthMm"], pose["fieldDepthMm"]
    x, y = np.meshgrid(np.arange(280) * wide / 280 - wide / 2, np.arange(160) * deep / 160)
    points = unproject(x, y, pose)
    x_local = STAGE.local_coordinates(points)[0]
    sector = projected_sector(x, y, pose, probe)
    window = chapter.get("acousticWindow")
    shadow = obscured(window, pose, x, y)
    original = np.frombuffer(base64.b64decode(track["labels"]), dtype=np.uint8)
    names = track["tissueNames"]
    fields = {
        part: (native_field("thorax-" + part, points) < 0) & sector for part in TARGET_PARTS[base]
    }
    if np.any([mask.sum() < 20 for mask in fields.values()]):
        raise ValueError(f"Missing structural positive control in {key}")
    visible = {
        part: dict(
            unmaskedPixels=int(mask.sum()),
            maskedPixels=int((mask & shadow).sum()),
            acquiredPixels=int((mask & ~shadow).sum()),
            frozenAcquiredPixels=int((original == names.index(part.replace("-", "_"))).sum()),
        )
        for part, mask in fields.items()
    }
    proof = dict(frame=frame, tissues=visible, savedLabelSha256=track["labelSha256"])
    if base == "chest-diaphragm":
        proof["pairedLungPixels"] = [
            int(np.count_nonzero(fields["lungs"] & (x_local < 0))),
            int(np.count_nonzero(fields["lungs"] & (x_local > 0))),
        ]
        if min(proof["pairedLungPixels"]) < 100:
            raise ValueError("The saved thoracic crop must expose both lungs")
    if base in ("lvot", "rvot"):
        chamber, outflow = fields.values()
        proof["unmaskedVentricularOutflowOverlapPixels"] = int((chamber & outflow).sum())
    if not window:
        return proof
    targets = sorted(
        visible, key=lambda part: visible[part]["acquiredPixels"] / visible[part]["unmaskedPixels"]
    )
    missing = targets[0]
    if visible[missing]["maskedPixels"] / visible[missing]["unmaskedPixels"] < 0.55:
        raise ValueError(f"The limited window preserves the decisive target in {key}")
    fetal = (native_field("thorax-fetus", points) < 0) & sector
    hidden = samples(fields[missing] & shadow, x, y, wide, deep, 0.35)
    positive = samples(
        fetal & ~shadow & ~np.logical_or.reduce(list(fields.values())), x, y, wide, deep, 0.6
    )
    if not hidden or not positive:
        raise ValueError(f"Missing occulted target or visible field control for {key}/{missing}")
    return proof | dict(
        hiddenSamples=hidden,
        visibleSamples=positive,
        targetPart="thorax-" + missing,
        unavailable="Residual shadow obscures a required structure in this saved acquisition.",
        withholdsCompleteOutflowAssessment=True,
    )


def motion_reference(chapter, acquisition, axes, origin):
    phase = np.linspace(0, 2 * np.pi, 12001)
    motion = MOTION_SCALE_MM * (0.24 * (1 - np.cos(phase)) + 0.055 * np.sin(2 * phase))
    bounds = [float(motion.min()), float(motion.max())]
    local = np.array([GATE[0], ventricular_front_y(), GATE[2]])
    gate = np.asarray(world_position(local, axes, origin))
    beam = np.asarray(chapter["pose"]["beam"])
    heart_clearance = [
        -float(STAGE.sample(gate + value * beam, ["heart"])["heart"]) for value in bounds
    ]
    if min(heart_clearance) <= 0:
        raise ValueError("The signed ventricular interface leaves the native modeled heart")
    runtime = acquisition["timeline"]
    first = int(chapter["frames"] * 0.26)
    expected_phase = np.linspace(0, 6 * np.pi, len(runtime) - first)
    expected_shifts = MOTION_SCALE_MM * (
        0.24 * (1 - np.cos(expected_phase)) + 0.055 * np.sin(2 * expected_phase)
    )
    errors = [
        float(np.linalg.norm(np.asarray(row["position"]) * VOXEL_MM - gate - offset * beam))
        for row, offset in zip(runtime[first:], expected_shifts, strict=True)
    ]
    if max(errors) > LIMIT_MM:
        raise ValueError(
            f"Moving cardiac interface exceeds the independent position tolerance: {max(errors)}"
        )
    return acquisition | dict(
        sourceLocalCoordinateMm=local.tolist(),
        sourceRasMm=gate.tolist(),
        signedMotionMm=bounds,
        signedInterfaceErrorsMm=errors,
        nativeHeartFieldMarginMm=heart_clearance,
        reference="Geometric anterior surface of the governed left ventricle on the frozen central M-line",
    )


def run_runtime(chapters, parts, paths, out, kind, shadows):
    request = dict(
        mmPerUnit=VOXEL_MM,
        chapters=chapters,
        shadows=shadows,
        meshes=[
            dict(
                id=key,
                path=paths[key].relative_to(REPO).as_posix(),
                **{field: parts[key][field] for field in ("sha256", "tissue", "tint")},
            )
            for key in parts
            if not parts[key]["displayOnly"]
        ],
    )
    request_path = out / f"{kind}-runtime-request.json"
    write(request_path, request)
    with TemporaryDirectory(prefix="runtime-", dir=out) as directory:
        root = Path(directory)
        copyfile(runtime_file(REPO, "mesh-slicer.js"), root / "mesh-slicer.js")
        owner = root / "cases/pregnancy"
        owner.mkdir(parents=True)
        for name, code in modules("pregnancy-mid").items():
            (owner / name).write_bytes(code)
        raw = subprocess.check_output(["node", HERE / "runtime.mjs", owner, request_path], cwd=REPO)
    (out / f"{kind}-runtime-cuts.json").write_bytes(raw)
    return json.loads(raw)


def author(frozen_dir, batch):
    out = batch / "thorax"
    out.mkdir(parents=True, exist_ok=True)
    parts, paths = read_parts()
    if identity((STUDY / "gallery-worked/receipt.json").read_bytes())["sha256"] != WORKED_RECEIPT:
        raise ValueError("Canonical Worked receipt differs from the Wave 5B pin")
    for kind in KINDS:
        source_path = frozen_dir / f"{kind}.json"
        frozen_raw = source_path.read_bytes()
        source = json.loads(frozen_raw)
        if source["baseline"] != BASELINE or source["origin"] != [-31, 35, 94]:
            raise ValueError("Wrong frozen pregnancy coordinate frame or release")
        axes, origin = np.asarray(source["axes"]), np.asarray(source["origin"])
        if np.max(np.abs(axes - STAGE.rotation)) > 0.00006:
            raise ValueError("Frozen maternal registration differs from the native anatomy frame")
        owner_tracks = [
            item
            for item in source["tracks"]
            if item["chapter"]["id"].removesuffix("-repeat") in ACQUISITION_PARTS
        ]
        if len(owner_tracks) != (11 if kind == "limited" else 7):
            raise ValueError("Frozen thorax chapter set changed")
        poses_path = frozen_dir / f"{kind}-poses.json"
        poses_raw = poses_path.read_bytes()
        poses = json.loads(poses_raw)
        parts["torso"] = poses["torso"]
        compact, tracks, contacts = [], {}, {}
        for track in owner_tracks:
            key = track["chapter"]["id"]
            chapter = build_chapter(
                track["chapter"], poses["chapters"][key], kind, axes, origin, parts
            )
            compact.append(chapter)
            tracks[chapter["id"]] = track
            contacts[key] = poses["contacts"][key]
        chapters = [expand_chapter(chapter) for chapter in compact]
        check_chapters(
            {"chapters": chapters, "coordinates": {"voxelMm": VOXEL_MM}}, "pregnancy-mid"
        )
        visibility = {
            chapter["id"]: saved_visibility(chapter, tracks[chapter["id"]])
            for chapter in chapters
            if chapter["id"] != "mid-mmode"
        }
        shadows = {key: row for key, row in visibility.items() if "hiddenSamples" in row}
        if kind == "limited":
            for base in VESSEL_CHAPTERS:
                a, b = (
                    tracks[key]["maternalPlanes"][8]["beam"] for key in (base, f"{base}-repeat")
                )
                angle = float(np.rad2deg(np.arccos(np.clip(np.dot(a, b), -1, 1))))
                if angle <= 15:
                    raise ValueError(f"Repeat is not a distinct beam approach: {base}")
                shadows[f"{base}-repeat"]["beamChangeDeg"] = angle
        used_parts = {part for chapter in chapters for part in chapter["parts"]}
        eligible = {key: part for key, part in parts.items() if key in used_parts}
        runtime = run_runtime(chapters, eligible, paths, out, kind, shadows)
        result = {}
        for chapter in chapters:
            key = chapter["id"]
            frame = str(chapter["evidenceFrame"])
            actual = runtime[key]
            adjacent = {
                near: contour_comparison(chapter, int(near), sections)
                for near, sections in actual["cuts"].items()
            }
            entry = dict(
                limitMm=LIMIT_MM,
                contours=adjacent[frame],
                adjacentFrames=adjacent,
                physicalContacts=contacts[key],
                frozenLabelSha256=tracks[key]["labelSha256"],
            )
            if key in visibility:
                entry["visibility"] = visibility[key]
            if key in shadows:
                shadows[key]["runtimeControl"] = actual["acquisition"]
            if key == "mid-mmode":
                entry["mmode"] = motion_reference(chapter, actual["acquisition"], axes, origin)
            result[key] = entry
        accuracy_path = out / f"{kind}-authored-accuracy.json"
        write(
            accuracy_path,
            dict(
                limitMm=LIMIT_MM,
                samplePitchMm=PITCH_MM,
                baselineManifestSha256=BASELINE,
                frozenInput=identity(frozen_raw),
                physicalPoseInput=identity(poses_raw),
                frozenRoutes=source["routes"],
                chapters=result,
                calipers={key: {} for key in result},
            )
            | {"pass": True},
        )
        evidence = {f"thorax-{kind}-accuracy": claim(accuracy_path)}
        proposals = [
            dict(
                category=category,
                chapters=["mid-mmode"],
                decision="proposed",
                scope=scope,
                evidence=f"thorax-{kind}-accuracy",
            )
            for category, scope in (
                (
                    "signal-measurement",
                    "Three complete modeled cycles from the acquired ventricular interface.",
                ),
                (
                    "procedural-motion",
                    "Signed depth motion on the governed left ventricular interface.",
                ),
            )
        ]
        if shadows:
            shadow_path = out / f"{kind}-shadow-witness.json"
            write(shadow_path, dict(chapters=shadows, stage="mid") | {"pass": True})
            evidence[f"thorax-{kind}-shadow"] = claim(shadow_path)
            proposals.append(
                dict(
                    category="acoustic-phenomenon",
                    chapters=list(shadows),
                    decision="proposed",
                    evidence=f"thorax-{kind}-shadow",
                    scope="Four exact outflow and three-vessel windows and their distinct lateral repeat masks.",
                )
            )
        fragment = dict(
            parts=list(eligible.values()),
            chapters=compact,
            accuracy=result,
            heldChapters={},
            proposedExceptions=proposals,
            evidence=evidence,
            shadows=shadows,
            missingMesh=[
                dict(part=MOVING, affected="mid-mmode", healthy="chest-diaphragm"),
                dict(part="thorax-aortic-outflow", affected="lvot", healthy="four-chamber"),
            ],
        )
        (out / f"{kind}.json").write_bytes(encoded(fragment))
        print(f"{kind}: {len(compact)} chapters, {len(shadows)} acoustic controls", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("batch", type=Path)
    args = parser.parse_args()
    author(args.frozen, args.batch)


if __name__ == "__main__":
    main()
