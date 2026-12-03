"""Replay the abdominal and maternal slices of the three 20-week worked visits."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import base64
import importlib.util
import json
import math
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
from skimage.measure import find_contours
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from verify_mesh_slicer import contour_error, sampled_segments
from worked_slicer.compact import encoded

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3]
REPO = STUDY.parents[1]
FIT = "models/pregnancy_mid_wall_worked/asset.record.json"
NATIVE = "models/pregnancy_mid_ultrasound/asset.record.json"
spec = importlib.util.spec_from_file_location(
    "mid_wall_model", (REPO / FIT).with_name("rebuild.py")
)
fit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fit)
ANCHORS = HERE / "anchors.json"
PREFIX = "/ultrasound-player/worked/tours/pregnancy-mid/"
BASE = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
UNIT = 1.5
LIMIT = 0.5
PITCH = 0.10
KINDS = ("normal", "abnormal", "limited")
COMMON = ("torso", "amniotic-cavity", "uterus", "placenta", "fetus")
LESION = (
    "open-fetus",
    "sac-fluid",
    "neck-opening",
    "wall-rim",
    "membrane",
    "bowel",
    "altered-cord",
)
CHAPTERS = {
    "mid-overview": ("fetus", "placenta", "amniotic-cavity"),
    "kidneys": ("kidneys", "renal-pelves"),
    "bladder": ("fetal-bladder", "umbilical-arteries"),
    "insertion": ("fetus", "native-cord"),
    "mid-placenta": ("placenta", "uterus"),
    "mid-cervix": ("cervical-canal", "uterus"),
    "placental-insertion": ("native-cord", "placenta"),
    "fluid": ("amniotic-cavity", "uterus", "placenta", "fetus", "native-cord"),
}
NATIVE_EXPORTS = {
    "amniotic-cavity": ("r06", "amniotic-cavity"),
    "uterus": ("r06", "uterus"),
    "placenta": ("r01", "placenta"),
    "fetus": ("r01", "fetus"),
    "kidneys": ("r04", "kidneys"),
    "renal-pelves": ("r04", "renal-pelves"),
    "stomach": ("r04", "stomach"),
    "umbilical-vein": ("r04", "umbilical-vein"),
    "fetal-bladder": ("fetal-tail-r01", "fetal-bladder"),
    "umbilical-arteries": ("r04", "umbilical-arteries"),
    "cervical-canal": ("r03", "cervical-canal"),
    "maternal-bladder": ("r06", "maternal-bladder"),
}
STYLE = {
    "amniotic-cavity": ("Amniotic cavity", "fluid", "#86b5db", 0.12),
    "uterus": ("Uterine wall", "muscle", "#be838a", 0.41),
    "placenta": ("Posterior placenta", "liver", "#d29574", 0.65),
    "fetus": ("Fetal surface", "gland", "#e1a099", 0.60),
    "kidneys": ("Kidneys", "renal-parenchyma", "#d095ac", 0.87),
    "renal-pelves": ("Renal collecting systems", "fluid", "#83c2df", 0.85),
    "stomach": ("Fetal stomach", "fluid", "#82b4d8", 0.77),
    "umbilical-vein": ("Umbilical vein", "lumen", "#9eadd7", 0.73),
    "fetal-bladder": ("Fetal bladder", "fluid", "#7eabdc", 0.79),
    "umbilical-arteries": ("Paired umbilical arteries", "wall", "#da8d77", 0.85),
    "cervical-canal": ("Cervical canal and internal os", "wall", "#e3bd9b", 0.83),
    "maternal-bladder": ("Maternal bladder", "fluid", "#7cafd1", 0.55),
    "open-fetus": ("Fetal exterior with open ventral wall", "gland", "#dfa299", 0.60),
    "sac-fluid": ("Sac space", "fluid", "#79b9d4", 0.08),
    "neck-opening": ("Open neck fluid echo", "fluid", "#6dc8dc", 0.0),
    "wall-rim": ("Abdominal wall rim", "wall", "#ebaa92", 0.85),
    "membrane": ("Omphalocele membrane", "wall", "#ee92b7", 0.45),
    "bowel": ("Herniated bowel", "gland", "#e8d064", 0.95),
    "altered-cord": ("Cord attached to sac apex", "wall", "#c48ad9", 0.82),
    "native-cord": ("Umbilical cord", "wall", "#c48ad9", 0.82),
}
ASSIGNED_FIELDS = {
    "membrane": fit.membrane,
    "bowel": fit.bowel,
    "altered-cord": fit.altered_cord,
    "wall-rim": fit.rim,
    "open-fetus": fit.open_fetus,
    "neck-opening": fit.open_neck,
    "sac-fluid": fit.sac_fluid,
}
ANCHOR_PART = {
    "sac contents": "bowel",
    "sac membrane": "membrane",
    "cord": "altered-cord",
    "abdominal wall defect": "neck-opening",
}


def read(path):
    return json.loads(path.read_bytes())


def digest(raw):
    return sha256(raw).hexdigest()


def part(key):
    path, revision, name = (
        (NATIVE, *NATIVE_EXPORTS[key]) if key in NATIVE_EXPORTS else (FIT, "r01", key)
    )
    owner = load_recipe_asset(REPO / path)
    row = next(
        e
        for r in owner["revisions"]
        if r["revisionId"] == revision
        for e in r["exports"]
        if e["id"] == name
    )
    raw = (REPO / row["path"]).read_bytes()
    if len(raw) != row["bytes"] or digest(raw) != row["sha256"]:
        raise ValueError(f"Exact port differs: {key}")
    n, m = struct.unpack_from("<II", raw)
    points = np.frombuffer(raw, "<f4", n * 3, 8).reshape(-1, 3).astype(float) * UNIT
    faces = np.frombuffer(raw, "<u4", m * 3, 8 + n * 12).reshape(-1, 3)
    body = Trimesh(points, faces, process=False)
    label, tissue, color, opacity = STYLE[key]
    spec = dict(
        id="wall-" + key,
        label=label,
        ref=dict(asset=owner["assetId"], record=path, revision=revision, export=name),
        file="wall-" + key + ".mesh",
        sha256=row["sha256"],
        bytes=row["bytes"],
        displayOnly=False,
        tissue=tissue,
        color=color,
        opacity=opacity,
        tint=list(bytes.fromhex(color[1:])),
    )
    return spec, body


def project(pose, points):
    origin = np.asarray(pose["contact"]) * UNIT
    return np.einsum("...j,ij->...i", np.asarray(points) - origin, [pose["width"], pose["beam"]])


def crop_segments(body, pose):
    origin = np.asarray(pose["contact"]) * UNIT
    edges = mesh_plane(body, np.cross(pose["width"], pose["beam"]), origin)
    return project(pose, edges)


def scan_intersections(edges, point, direction):
    normal = np.array([-direction[1], direction[0]])
    shifted = edges - point
    signed = np.einsum("...j,j->...", shifted, normal)
    crosses = (signed[:, 0] > 0) != (signed[:, 1] > 0)
    a, b = shifted[crosses].transpose(1, 0, 2)
    inward, outward = signed[crosses].T
    intersection = a + (b - a) * (inward / (inward - outward))[:, None]
    return np.sort(np.einsum("ij,j->i", intersection, direction))


def mask_contains(edges, point):
    if not len(edges):
        return False
    scan = scan_intersections(edges, point, [1.0, 0.0])
    return bool(np.count_nonzero(scan > 0) % 2)


def nearest_distance(edges, point):
    if not len(edges):
        return math.inf
    a, b = np.asarray(edges).transpose(1, 0, 2)
    delta = b - a
    position = np.einsum("ij,ij->i", point - a, delta) / np.maximum(
        np.einsum("ij,ij->i", delta, delta), 1e-10
    )
    return float(
        np.min(np.linalg.norm(a + np.clip(position, 0, 1)[:, None] * delta - point, axis=1))
    )


def reference_field(name, xyz):
    if name in ASSIGNED_FIELDS:
        return ASSIGNED_FIELDS[name](fit.GESTATION.local_coordinates(xyz))
    if name == "native-cord":
        return fit.GESTATION.cord(xyz)
    key = name.replace("-", "_")
    return fit.GESTATION.sample(xyz, [key])[key]


def reference_cut(name, pose):
    sx, sy = [pose[key] for key in ("fieldWidthMm", "fieldDepthMm")]
    x = np.arange(-sx / 2 - PITCH, sx / 2 + PITCH, PITCH)
    y = np.arange(-PITCH, sy + PITCH, PITCH)
    xyz = (
        np.asarray(pose["contact"])[:, None, None] * UNIT
        + np.asarray(pose["width"])[:, None, None] * x[None, None, :]
        + np.asarray(pose["beam"])[:, None, None] * y[None, :, None]
    )
    values = reference_field(name, xyz)
    segments = []
    for line in find_contours(values, 0):
        points = line[:, ::-1] * PITCH + [x[0], y[0]]
        segments.extend(zip(points[:-1], points[1:], strict=True))
    return segments


def visible(points, pose, probe):
    offset = project(pose, np.asarray(probe["contact"]) * UNIT)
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


def contour(name, pose, probe, model, require_section=True):
    expected = sampled_segments(reference_cut(name, pose), pose)
    actual = sampled_segments(crop_segments(model, pose), pose)
    response = contour_error(
        expected[visible(expected, pose, probe)], actual[visible(actual, pose, probe)], LIMIT
    )
    response["pass"] = response["pass"] and (
        not require_section or response["candidateSamples"] > 0
    )
    return response


def names(kind, key):
    required = CHAPTERS.get(key, ())
    if key == "fluid":
        if kind == "abnormal":
            required = (
                "amniotic-cavity",
                "uterus",
                "placenta",
                "open-fetus",
                "wall-rim",
                "membrane",
                "bowel",
                "altered-cord",
            )
        return ("torso", *required), required
    if kind == "abnormal" and key == "mid-overview":
        return ("torso", "amniotic-cavity", "uterus", "placenta", *LESION), (
            "open-fetus",
            "amniotic-cavity",
            "placenta",
        )
    if kind == "abnormal" and key in ("insertion", "omphalocele-sagittal"):
        return ("torso", "amniotic-cavity", "uterus", *LESION), LESION
    if key == "placental-insertion" and kind == "abnormal":
        required = ("altered-cord", "placenta")
    additions = {
        "kidneys": ("kidneys", "renal-pelves", "stomach", "umbilical-vein"),
        "bladder": ("fetal-bladder", "umbilical-arteries"),
        "mid-cervix": ("maternal-bladder", "cervical-canal"),
    }.get(key, tuple(name for name in required if name not in COMMON))
    return (*COMMON, *additions), required


def add_measure(chapter, legacy, kind, pocket, required):
    if "measure" not in legacy:
        return None
    key = chapter["id"]
    if key == "fluid":
        from dvp_audit import ANTERIOR_EXTENSION_MM

        # Reveal the genuine near interface without moving the probe or plane.
        for row in chapter["poseTimeline"]["rows"]:
            row[0] = (
                np.asarray(row[0]) - np.asarray(row[2]) * ANTERIOR_EXTENSION_MM / UNIT
            ).tolist()
        pose = chapter["pose"]
        pose["contact"] = chapter["poseTimeline"]["rows"][chapter["evidenceFrame"]][0]
        pose["fieldDepthMm"] += ANTERIOR_EXTENSION_MM
        reference = np.asarray(pocket["referenceRasEndpointsMm"])
        a, b = project(pose, reference)
        center = (a + b) / 2
        chapter.update(
            title="Vertical fluid pocket · selected line",
            observation="Follow the visible fetal boundary through the clear vertical fluid interval to the far uterine interface in this saved plane.",
            measurement=f"Vertical fluid pocket {pocket['lengthMm']:.1f} mm",
        )
        chapter["marks"] = [
            dict(
                id="dvp",
                label="Vertical fluid pocket",
                axis="depth",
                atMm=float(center[0]),
                part="wall-amniotic-cavity",
                scene=True,
                clearOf=["wall-" + key for key in required if key != "amniotic-cavity"],
                lineMm={"point": center.tolist(), "direction": [0.0, 1.0]},
            )
        ]
        return reference
    if key != "insertion" or kind != "abnormal":
        raise ValueError(f"Unexpected measurement in {key}")
    reference = fit.maternal([legacy["measure"][i] for i in ("a", "b")])
    a, b = project(chapter["pose"], reference)
    direction = (b - a) / np.linalg.norm(b - a)
    center = (a + b) / 2
    chapter["measurement"] = "Wall neck 15.0 mm"
    chapter["marks"] = [
        dict(
            id="wall-neck",
            label="Wall neck",
            axis="width",
            atMm=float(center[1]),
            part="wall-wall-rim",
            scene=True,
            gap=True,
            gapTissues=[
                "wall-amniotic-cavity",
                "wall-bowel",
                "wall-neck-opening",
                "wall-sac-fluid",
            ],
            lineMm={"point": center.tolist(), "direction": direction.tolist()},
        )
    ]
    return reference


def measures(chapter, reference, bodies):
    if reference is None:
        return {}
    (mark,) = chapter["marks"]
    center, direction = [np.asarray(mark["lineMm"][key]) for key in ("point", "direction")]
    pose = chapter["pose"]
    body = bodies[mark["part"].removeprefix("wall-")]
    crossings = scan_intersections(crop_segments(body, pose), center, direction)
    if mark.get("gap"):
        bounds = [crossings[crossings < 0][-1], crossings[crossings > 0][0]]
    else:
        from dvp_audit import occupied, subtract

        edges = [
            crop_segments(bodies[part.removeprefix("wall-")], pose) for part in mark["clearOf"]
        ]
        free = subtract(
            occupied(crop_segments(body, pose), center[0]),
            [block for seg in edges for block in occupied(seg, center[0])],
        )
        a, b = next(span for span in free if span[0] < center[1] < span[1])
        bounds = [a - center[1], b - center[1]]
    endpoints = center + np.asarray(bounds)[:, None] * direction
    expected = project(pose, reference)
    error = np.linalg.norm(endpoints - expected, axis=1)
    reconstruct = (
        np.asarray(pose["contact"]) * UNIT
        + endpoints[:, 0, None] * np.asarray(pose["width"])
        + endpoints[:, 1, None] * np.asarray(pose["beam"])
    )
    return {
        mark["id"]: dict(
            pass_=bool(
                np.max(error) <= LIMIT
                and visible(endpoints, pose, chapter["probeTimeline"]["base"]).all()
            ),
            candidateEndpointsMm=endpoints.tolist(),
            referenceEndpointsMm=expected.tolist(),
            candidateLengthMm=float(np.linalg.norm(endpoints[1] - endpoints[0])),
            individualEndpointErrorMm=error.tolist(),
            referenceSceneEndpointsMm=reference.tolist(),
            candidateSceneEndpointsMm=reconstruct.tolist(),
        )
    }


def anchors_for(track, chapter, bodies, anchors):
    result = []
    cols, rows = track["columns"], track["rows"]
    labels = np.frombuffer(base64.b64decode(track["labels"]), dtype="uint8").reshape(rows, cols)
    for source in anchors:
        frame = source["frame"]
        pose = chapter["pose"] | dict(
            zip(
                chapter["poseTimeline"]["fields"],
                chapter["poseTimeline"]["rows"][frame],
                strict=True,
            )
        )
        frame_result = {}
        for mark in source["anchors"]:
            name = ANCHOR_PART[mark["name"]]
            x, y = mark["x"], mark["y"]
            if frame == chapter["evidenceFrame"] and labels[y, x] != mark["id"]:
                raise ValueError(f"Frozen material anchor changed: {name}")
            point = np.array(
                [(x / cols - 0.5) * pose["fieldWidthMm"], y / rows * pose["fieldDepthMm"]]
            )
            candidate = crop_segments(bodies[name], pose)
            inside = mask_contains(candidate, point)
            distance = 0.0 if inside else nearest_distance(candidate, point)
            frame_result[name] = {
                "pixel": [x, y],
                "cropPointMm": point.tolist(),
                "exactLabelHit": inside,
                "distanceToTissueMm": distance,
                "pass": distance <= LIMIT,
            }
        result.append({"frame": frame, "labels": frame_result})
    return result


def build_slice(kind, frame_root, bundle, specs, bodies, anchor_data, pocket_audit):
    saved = read(frame_root / f"{kind}.json")
    positions = read(frame_root / f"{kind}-poses.json")
    if saved["baseline"] != BASE or np.max(np.abs(np.asarray(saved["axes"]) - fit.ROTATION)) > 1e-9:
        raise ValueError("Frozen maternal registration changed")
    chapters, accuracy, held, active_parts = [], {}, {}, {"torso": positions["torso"]}
    for track in saved["tracks"]:
        legacy = track["chapter"]
        key = legacy["id"]
        if key not in CHAPTERS and key != "omphalocele-sagittal":
            continue
        chapter = positions["chapters"][key]
        alternate = pocket_audit["threeMmAnteriorExtension"][kind]["qualifiedNativeChord"]
        if key == "fluid" and alternate is None:
            held[key] = {
                "reason": "The original saved fluid line crosses modeled tissue, and no alternate eligible span in its plane passed the exact source and visibility checks.",
                "evidence": "mid-accuracy",
                "reopen": "Verify a continuous same-case vertical span in the saved plane with visible native tissue interfaces and linked B-mode and 3D endpoints.",
            }
            continue
        active, required = names(kind, key)
        chapter["parts"] = [n if n == "torso" else "wall-" + n for n in active]
        chapter["requiredParts"] = ["wall-" + n for n in required]
        reference = add_measure(chapter, legacy, kind, alternate, required)
        cuts = {
            n: contour(
                n,
                chapter["pose"],
                chapter["probeTimeline"]["base"],
                bodies[n],
                require_section=key != "fluid"
                or n in {"amniotic-cavity", "uterus", "open-fetus", "fetus"},
            )
            for n in required
        }
        calipers = {
            k: {"pass": v.pop("pass_"), **v}
            for k, v in measures(chapter, reference, bodies).items()
        }
        report = dict(
            frame=chapter["evidenceFrame"],
            route=f"{PREFIX}pregnancy-mid-{kind}.html?chapter={key}&frame=8#exam",
            contours=cuts,
            calipers=calipers,
            contacts=positions["contacts"][key],
            originalTissueSha256=track["labelSha256"],
            originalGrayscaleSha256=track["grayscaleSha256"],
        )
        if key in anchor_data and kind == "abnormal":
            report["fourAnchors"] = anchors_for(track, chapter, bodies, anchor_data[key])
        if key == "fluid":
            report["nativePocketRepair"] = {
                "selectedLine": alternate,
                "originalCaseValueMm": 45.0,
                "anteriorCropExtensionMm": 3.0,
            }
        report["pass"] = (
            all(item["pass"] for item in cuts.values())
            and all(item["pass"] for item in calipers.values())
            and all(
                item["pass"]
                for frame in report.get("fourAnchors", [])
                for item in frame["labels"].values()
            )
        )
        chapters.append(chapter)
        accuracy[key] = report
        for key_ in active:
            if key_ != "torso":
                active_parts[key_] = specs[key_]
    if len(chapters) + len(held) != (9 if kind == "abnormal" else 8):
        raise ValueError(f"Incomplete assigned chapters: {kind}")
    out = bundle / f"{kind}.json"
    missing = (
        [{"part": "wall-amniotic-cavity", "affected": "fluid", "healthy": "mid-cervix"}]
        if not held
        else []
    )
    if kind == "abnormal":
        missing.extend(
            [
                {"part": "wall-membrane", "affected": "insertion", "healthy": "kidneys"},
                {"part": "wall-bowel", "affected": "omphalocele-sagittal", "healthy": "bladder"},
                {
                    "part": "wall-altered-cord",
                    "affected": "placental-insertion",
                    "healthy": "mid-placenta",
                },
            ]
        )
    out.write_bytes(
        encoded(
            dict(
                parts=list(active_parts.values()),
                chapters=chapters,
                accuracy=accuracy,
                heldChapters=held,
                proposedExceptions=[],
                missingMesh=missing,
            )
        )
    )
    failed = [key for key, row in accuracy.items() if not row["pass"]]
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    bundle = args.output / "wall"
    bundle.mkdir(parents=True, exist_ok=True)
    anchor_source = read(ANCHORS)
    if anchor_source["originalBaseline"] != BASE:
        raise ValueError("Component anchors belong to a different baseline")
    anchor_data = anchor_source["views"]
    specs, bodies = {}, {}
    for name in STYLE:
        specs[name], bodies[name] = part(name)
    pocket_audit = read(bundle / "dvp-audit.json")
    failures = {
        kind: build_slice(kind, args.frozen, bundle, specs, bodies, anchor_data, pocket_audit)
        for kind in KINDS
    }
    print(json.dumps(failures, indent=2))
    if any(failures.values()):
        raise SystemExit("One or more independent saved cut gates failed.")


if __name__ == "__main__":
    main()
